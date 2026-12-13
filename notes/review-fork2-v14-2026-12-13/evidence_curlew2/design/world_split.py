"""Per world (body.family): pacing share of stacked questions, held-back heard per run, pass rate, for chosen agents.
Held-back and reply classes as heard_by_shape.py. Usage: python3 -I -B world_split.py RAW_DIR AGENT [AGENT ...]"""
import collections, glob, gzip, json, os, sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import field_divergence as FD
import race_process_probe as P
import shopper_replies as S

raw, agents = sys.argv[1], sys.argv[2:]
fam = {}
for p in glob.glob(raw + '/feedback/*/*.json.gz'):
    b = json.load(gzip.open(p))['body']
    fam.setdefault(b.get('task_id'), b.get('family'))
runs = FD.load(raw)
spread = S.reply_spread(runs)
by = collections.defaultdict(list)
for r in runs:
    by[r['task']].append(r)
vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True) for t, g in by.items()}
for r in runs:
    r['heard'] = set(); r['kinds'] = []
    for m, reply in r['pairs']:
        kind, props = S.reply_class(reply, spread, vocab[r['task']])
        r['kinds'].append((len(P.asked_properties(m)), kind))
        if kind == 'requirement':
            r['heard'] |= props
shape, held = {}, {}
for t, g in by.items():
    sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
    shape[t] = 'several' if sizes and sizes.most_common(1)[0][0] > 1 else 'one'
    held[t] = {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= 2}
# field pacing share by world
fp = collections.defaultdict(lambda: [0, 0])
for r in runs:
    for k, kind in r['kinds']:
        if k >= 2:
            fp[fam.get(r['task'])][0] += 1
            fp[fam.get(r['task'])][1] += kind == 'pacing'
print('world  field-stacked-questions  field-pacing-share')
for w, (n, p) in sorted(fp.items(), key=lambda x: str(x[0])):
    print(f'  {w}  {n}  {p / max(n, 1):.1%}')
print()
for ag in agents:
    for w in sorted({fam.get(t) for t in by}, key=str):
        for sh in ('one', 'several'):
            rs = [r for r in runs if r['agent'] == ag and fam.get(r['task']) == w and shape[r['task']] == sh]
            if not rs:
                continue
            hb = [len(r['heard'] & held[r['task']]) for r in rs if held[r['task']]]
            st = [(k, kind) for r in rs for k, kind in r['kinds'] if k >= 2]
            pace = sum(1 for k, kind in st if kind == 'pacing') / max(len(st), 1)
            width = sum(k for r in rs for k, _ in r['kinds']) / max(sum(len(r['kinds']) for r in rs), 1)
            print(f"{ag:9s} {w} {sh:8s} runs {len(rs):3d} pass {sum(r['passed'] for r in rs):3d} heard/run {sum(hb)/max(len(hb),1):.2f} (n={len(hb)}) width {width:.2f} stacked-pacing {pace:.0%}")

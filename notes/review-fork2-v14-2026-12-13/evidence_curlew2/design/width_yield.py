"""Reply class by question width and by whether the question is the run's last message, per agent and task shape.
Pacing worlds = worlds whose field pacing share of stacked questions exceeds 2%.
Usage: python3 -I -B width_yield.py RAW_DIR AGENT [AGENT ...]"""
import collections, glob, gzip, json, sys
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
shape = {}
for t, g in by.items():
    sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
    shape[t] = 'several' if sizes and sizes.most_common(1)[0][0] > 1 else 'one'
fp = collections.defaultdict(lambda: [0, 0])
for r in runs:
    for m, reply in r['pairs']:
        if len(P.asked_properties(m)) >= 2:
            fp[fam.get(r['task'])][0] += 1
            fp[fam.get(r['task'])][1] += S.reply_class(reply, spread, vocab[r['task']])[0] == 'pacing'
pacing_world = {w for w, (n, p) in fp.items() if p / max(n, 1) > 0.02}
def bucket(k):
    return '0-1' if k <= 1 else '2' if k == 2 else '3' if k == 3 else '4-5' if k <= 5 else '6+'
tab = collections.defaultdict(collections.Counter)
for r in runs:
    if r['agent'] not in agents:
        continue
    qs = [(m, rep) for m, rep in r['pairs'] if P.asked_properties(m)]
    for i, (m, rep) in enumerate(qs):
        k = len(P.asked_properties(m))
        kind = S.reply_class(rep, spread, vocab[r['task']])[0]
        pw = 'pacing-world' if fam.get(r['task']) in pacing_world else 'calm-world'
        pos = 'last' if i == len(qs) - 1 else 'earlier'
        tab[(r['agent'], pw, pos, bucket(k))][kind] += 1
print('pacing worlds:', sorted(pacing_world))
for key in sorted(tab):
    c = tab[key]; n = sum(c.values())
    print(f"{key[0]:8s} {key[1]:12s} {key[2]:7s} width {key[3]:4s} n={n:4d}  requirement {c['requirement']/n:4.0%}  pacing {c['pacing']/n:4.0%}  other {(n-c['requirement']-c['pacing'])/n:4.0%}")

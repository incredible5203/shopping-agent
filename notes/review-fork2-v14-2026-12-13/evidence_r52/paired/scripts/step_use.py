"""Steps used against the task's step cap (cap estimated as the field's maximum step_count on the task), train vs
sasu_v8: mean steps, paired per-task difference, runs at the cap, runs within 3 steps of it, and calls left after the
first end-time refusal. Usage: step_use.py RAW"""
import collections, glob, gzip, json, math, os, sys
raw = sys.argv[1]
sel = json.load(open(raw + '/race-selection.json'))['agents']
rows = []
for a in sel:
    doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
    for g in doc['body']['generated_results']:
        for it in g['items']['items']:
            eid = it['episode_result_id']
            ps = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
            if not ps: continue
            b = json.load(gzip.open(ps[0]))['body']
            calls = [cc for s in b['interaction'] for cc in s.get('calls') or []]
            ref = next((i for i, cc in enumerate(calls) if isinstance(cc.get('observation'), dict) and 'refusal' in cc['observation']), None)
            rows.append({'agent': a['agent_name'], 'fam': it['family'][:6], 'task': b['task_id'], 'steps': b.get('step_count') or 0,
                         'passed': bool(b.get('passed')), 'term': b.get('termination_code'), 'refusal_at': ref, 'ncalls': len(calls)})
cap = collections.defaultdict(int)
for r in rows: cap[r['task']] = max(cap[r['task']], r['steps'])
print(f'== {os.path.basename(os.path.dirname(raw.rstrip("/")))}')
for name in ('train', 'sasu_v8', 'Curlew2'):
    g = [r for r in rows if r['agent'] == name]
    if not g: continue
    at = sum(r['steps'] >= cap[r['task']] for r in g)
    near = sum(r['steps'] >= cap[r['task']] - 3 for r in g)
    share = sum(r['steps'] / cap[r['task']] for r in g) / len(g)
    print(f'   {name:8s} runs {len(g)} mean steps {sum(r["steps"] for r in g) / len(g):5.1f}  mean share of cap {share:5.1%}  at cap {at}  within 3 of cap {near}'
          f'  (at cap and failed {sum(r["steps"] >= cap[r["task"]] and not r["passed"] for r in g)})')
    for f in sorted({r['fam'] for r in g}):
        gg = [r for r in g if r['fam'] == f]
        print(f'      {f} mean steps {sum(r["steps"] for r in gg) / len(gg):5.1f} share of cap {sum(r["steps"] / cap[r["task"]] for r in gg) / len(gg):5.1%} within 3 of cap {sum(r["steps"] >= cap[r["task"]] - 3 for r in gg)}')
    left = collections.Counter(min(r['ncalls'] - 1 - r['refusal_at'], 5) for r in g if r['refusal_at'] is not None)
    print(f'      calls after the first end-time refusal (5 = 5+): {dict(sorted(left.items()))}')
by = collections.defaultdict(dict)
for r in rows:
    if r['agent'] in ('train', 'sasu_v8'):
        by[r['task']].setdefault(r['agent'], []).append(r['steps'])
d = [sum(v['train']) / len(v['train']) - sum(v['sasu_v8']) / len(v['sasu_v8']) for v in by.values() if 'train' in v and 'sasu_v8' in v]
hi, lo = sum(x > 0 for x in d), sum(x < 0 for x in d)
p = min(1, 2 * sum(math.comb(hi + lo, i) for i in range(min(hi, lo) + 1)) / 2 ** (hi + lo))
print(f'   paired per task steps train - sasu: mean {sum(d) / len(d):+.2f} over {len(d)} tasks; train more {hi}, fewer {lo}, sign-p {p:.3f}')

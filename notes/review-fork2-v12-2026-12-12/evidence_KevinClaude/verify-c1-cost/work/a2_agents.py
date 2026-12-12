import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-cost/work')
from common import *
for race in (49, 50, 51):
    D = load(race)
    print(f'== race {race}')
    agents = sorted({r['agent'] for r in D['runs']})
    rows = []
    for a in agents:
        rs = [r for r in D['runs'] if r['agent'] == a]
        sev = [r for r in rs if D['shape'][r['task']] > 1]
        one = [r for r in rs if D['shape'][r['task']] <= 1]
        w = [x for r in sev for x in r['widths'] if x]
        single_share_q = sum(x == 1 for x in w) / len(w) if w else float('nan')
        cls = collections.Counter(classify(r) for r in sev)
        p1 = sum(r['passed'] for r in one) / len(one); ps = sum(r['passed'] for r in sev) / len(sev)
        rows.append((a, D['scores'][a], single_share_q, cls['single'], cls['stacked'], cls['mixed'], cls[None], p1, ps, len(one), len(sev)))
    rows.sort(key=lambda x: -x[2] if x[2] == x[2] else 0)
    print('   agent              score  1-prop share(q, several)  runs single/stacked/mixed/none  pass one-item  pass several')
    for a, sc, sh, s, k, m, n, p1, ps, n1, ns in rows:
        print(f'   {a[:18]:18s} {sc:.4f}  {sh:6.2f}   {s:4d}/{k:4d}/{m:3d}/{n:3d}   {p1*100:5.1f}% (n={n1})  {ps*100:5.1f}% (n={ns})')

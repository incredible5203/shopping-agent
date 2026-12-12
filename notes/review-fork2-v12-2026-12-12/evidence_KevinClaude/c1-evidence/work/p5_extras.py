"""Extras behind the summary: (a) no field run stacks right after a pacing reply; (b) pass counts by task shape;
(c) pooled exact tests for the never-asked excess; (d) race-51 first-question comparison without Meridian;
(e) race-51 family-minus-train by validator (Crucible, outage validator 5E2L)."""
import collections, math, pickle, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work')
import labels as L
import statlib as st
from p2_adaptive import first_width, compare
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/'
D = {race: pickle.load(open(f'{W}race{race}.pkl', 'rb')) for race in (49, 50, 51)}
print('(a) property question right after a pacing reply')
for race, d in D.items():
    n = k = 0
    for r in d['runs']:
        prev = None
        for x in r['msgs']:
            w = len(x['asked'])
            if w and prev == 'pacing' and d['shape'][r['task']] > 1:
                n += 1; k += w == 1
            prev = L.cls(x)
    print(f'   race {race}: single {k}/{n} (several-item tasks)')
print('(b) passes by task shape')
for race, d in D.items():
    for a in ('train', 'sasu_v8', 'Star'):
        rs = [r for r in d['runs'] if r['agent'] == a]
        if rs:
            one = [r for r in rs if d['shape'][r['task']] <= 1]; sev = [r for r in rs if d['shape'][r['task']] > 1]
            print(f'   race {race} {a:8s} one-item {sum(r["passed"] for r in one)}/{len(one)}  several {sum(r["passed"] for r in sev)}/{len(sev)}')
def b2(k, n):
    lo = min(k, n - k); return min(1.0, 2 * sum(math.comb(n, i) for i in range(lo + 1)) / 2 ** n)
print('(c) pooled exact tests, races 50+51: never-asked runs 41 vs 28 p=%.3f; tasks 15 vs 4 p=%.4f; all dialogue runs 60 vs 53 p=%.3f; tasks 17 vs 11 p=%.3f'
      % (b2(28, 69), b2(4, 19), b2(53, 113), b2(11, 28)))
print('(d)')
d = D[51]
compare(51, d, lambda r: first_width(r) >= 2, lambda r: first_width(r) == 1, 'first stacked vs first single, without Meridian',
        agents_ok={r['agent'] for r in d['runs']} - {'Meridian'})
print('(e) race 51, source-rule family minus train, by validator')
fs = collections.defaultdict(lambda: [0, 0])
for r in d['runs']:
    if d['shape'][r['task']] > 1 and first_width(r):
        fs[r['agent']][0] += 1; fs[r['agent']][1] += first_width(r) == 1
fam = {a for a, (n, k) in fs.items() if k / n <= 0.05}
by = collections.defaultdict(list)
for r in d['runs']:
    by[r['task']].append(r)
for vf, tv in (('5CAQ', '5CAQ'), ('', '5E2L')):
    out = {'several': [], 'one': []}
    for t, g in by.items():
        A = [r for r in g if r['agent'] in fam and r['validator'].startswith(vf)]
        B = [r for r in g if r['agent'] == 'train' and r['validator'].startswith(tv)]
        if A and B:
            out['several' if d['shape'][t] > 1 else 'one'].append(st.mean(float(r['passed']) for r in A) - st.mean(float(r['passed']) for r in B))
    s, o = out['several'], out['one']
    vs, vo = st.sd(s) ** 2 / len(s), st.sd(o) ** 2 / len(o)
    se = math.sqrt(vs + vo); df = (vs + vo) ** 2 / (vs ** 2 / (len(s) - 1) + vo ** 2 / (len(o) - 1)); q = st.t_quant(0.975, df)
    dd = st.mean(s) - st.mean(o)
    print(f'   family[{vf or "all"}] - train[{tv}] passed: several {st.mean(s):+.3f}, one-item {st.mean(o):+.3f}; DiD {dd:+.3f} [{dd-q*se:+.3f},{dd+q*se:+.3f}] p={st.t_sf2(abs(dd/se), df):.3f}')

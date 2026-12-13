"""Noise of the pre-registered race measures G1-1, G1-2, G1-4 (G1-3 is a count that is 0 for the source).

Statistics, agent X against reference Y on a set of runs (all runs, or the shared validator):
  G1-1  unused(X) - unused(Y): runs with fewer accepted messages than the task's most in the field (Kevin's definition)
        threshold: <= +2
  G1-2  (pq(X) - pq(Y)) / pq(Y), pq = property questions (failure_mechanisms.asked non-empty)      threshold: >= -2%
  G1-4  sum over tasks of (mean held-back heard per run of X - same of Y), corrected and frozen classifier
        threshold: |.| <= 3
References:
  (1) sasu_v8 against itself across its two validators (90 runs against 90, tasks paired);
  (2) every sasu-like field agent (property-question count within 3% of sasu_v8's and no choose-gate messages)
      against sasu_v8, all runs, and on their shared validator when there is one;
  (3) train against sasu_v8, with a task bootstrap (2,000) of the statistic.
Null spread for an agent with the source's dialogue, from (1): for G1-4 the 2-v-2 task-paired sum has variance
sum_t (A_t - B_t)^2 / 2 (A, B = sasu's two runs); for G1-1 on 180 runs each the count difference has variance
sum_t (A_t - B_t)^2 (2 runs per task per agent; per-run variance (A-B)^2/2). For G1-2 the same with pq per run.
Usage: python3 -I -B noise.py PKL TAG"""
import sys, pickle, collections, os, random, math
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ann

runs, by, budget = ann.annotate(pickle.load(open(sys.argv[1], 'rb')))
TAG = sys.argv[2]
most = {t: max(r['n'] for r in g) for t, g in by.items()}
for r in runs:
    r['unused'] = int(r['n'] < most[r['task']])
agents = sorted({r['agent'] for r in runs})
A = {a: [r for r in runs if r['agent'] == a] for a in agents}
vals = {a: sorted({r['validator'] for r in A[a]}) for a in agents}


def stats(X, Y):
    """X, Y lists of runs (same task set ideally)."""
    u = sum(r['unused'] for r in X) - sum(r['unused'] for r in Y)
    px, py = sum(r['nq_f'] for r in X), sum(r['nq_f'] for r in Y)
    g2 = (px - py) / py if py else float('nan')
    bx, byy = collections.defaultdict(list), collections.defaultdict(list)
    for r in X: bx[r['task']].append(r)
    for r in Y: byy[r['task']].append(r)
    hc = hf = 0.0
    for t in set(bx) & set(byy):
        hc += sum(r['hc'] for r in bx[t]) / len(bx[t]) - sum(r['hc'] for r in byy[t]) / len(byy[t])
        hf += sum(r['hf'] for r in bx[t]) / len(bx[t]) - sum(r['hf'] for r in byy[t]) / len(byy[t])
    return dict(G1_1=u, n1=(sum(r['unused'] for r in X), sum(r['unused'] for r in Y)), G1_2=g2, pq=(px, py), G1_4c=hc, G1_4f=hf, runs=(len(X), len(Y)))


def fmt(s):
    return (f"G1-1 {s['G1_1']:+d} ({s['n1'][0]} vs {s['n1'][1]})  G1-2 {100 * s['G1_2']:+.1f}% ({s['pq'][0]} vs {s['pq'][1]})  "
            f"G1-4 corrected {s['G1_4c']:+.1f} frozen {s['G1_4f']:+.1f}  [runs {s['runs'][0]} v {s['runs'][1]}]")


def verdict(s):
    return ('pass' if s['G1_1'] <= 2 else 'FAIL', 'pass' if s['G1_2'] >= -0.02 else 'FAIL',
            'pass' if abs(s['G1_4c']) <= 3 else 'FAIL', 'pass' if abs(s['G1_4f']) <= 3 else 'FAIL')


print(f'===== {TAG}')
sv = vals['sasu_v8']
print('validators: train', vals.get('train'), 'sasu_v8', sv)
# (1) sasu against itself
a_runs = [r for r in A['sasu_v8'] if r['validator'] == sv[0]]
b_runs = [r for r in A['sasu_v8'] if r['validator'] == sv[1]]
s1 = stats(a_runs, b_runs)
print(f'(1) sasu_v8 {sv[0]} vs {sv[1]} (90 v 90):', fmt(s1))
pa = {r['task']: r for r in a_runs}; pb = {r['task']: r for r in b_runs}
common = sorted(set(pa) & set(pb))
var_u = sum((pa[t]['unused'] - pb[t]['unused']) ** 2 for t in common)          # 180 v 180 count difference variance
var_pq = sum((pa[t]['nq_f'] - pb[t]['nq_f']) ** 2 for t in common)
pq_s = sum(r['nq_f'] for r in A['sasu_v8'])
var_hc = sum((pa[t]['hc'] - pb[t]['hc']) ** 2 for t in common) / 2             # 2 v 2 task-paired sum variance
var_hf = sum((pa[t]['hf'] - pb[t]['hf']) ** 2 for t in common) / 2
print(f'    null SD for a source-dialogue agent, all runs: G1-1 {math.sqrt(var_u):.2f} runs; G1-2 {100 * math.sqrt(var_pq) / pq_s:.2f}% ; '
      f'G1-4 corrected {math.sqrt(var_hc):.2f}, frozen {math.sqrt(var_hf):.2f} points')
print(f'    on one shared validator (90 v 90, 1 v 1 per task): G1-1 {math.sqrt(var_u / 2):.2f}; G1-2 {100 * math.sqrt(var_pq / 2) / (pq_s / 2):.2f}%; '
      f'G1-4 corrected {math.sqrt(var_hc * 2):.2f}, frozen {math.sqrt(var_hf * 2):.2f}')
# (2) sasu-like field agents against sasu_v8
print('(2) sasu-like field agents against sasu_v8 (all runs; shared validator if any)')
fails = collections.Counter(); n2 = 0
fails_sv = collections.Counter(); n2sv = 0
rows = []
for a in agents:
    if a in ('sasu_v8', 'train'):
        continue
    pq = sum(r['nq_f'] for r in A[a])
    if abs(pq - pq_s) / pq_s > 0.03 or any(r['pre_np'] for r in A[a]):
        continue
    s = stats(A[a], A['sasu_v8'])
    v = verdict(s)
    n2 += 1
    for i, k in enumerate(('G1-1', 'G1-2', 'G1-4c', 'G1-4f')):
        fails[k] += v[i] == 'FAIL'
    shared = sorted(set(vals[a]) & set(sv))
    extra = ''
    if shared:
        ss = stats([r for r in A[a] if r['validator'] == shared[0]], [r for r in A['sasu_v8'] if r['validator'] == shared[0]])
        vv = verdict(ss)
        n2sv += 1
        for i, k in enumerate(('G1-1', 'G1-2', 'G1-4c', 'G1-4f')):
            fails_sv[k] += vv[i] == 'FAIL'
        extra = f" | shared {shared[0]}: {fmt(ss)} {'/'.join(vv)}"
    rows.append((a, s))
    print(f'    {a:22s} {fmt(s)} {"/".join(v)}{extra}')
print(f'    failing share, all runs ({n2} agents): ' + ', '.join(f'{k} {fails[k]}/{n2}' for k in ('G1-1', 'G1-2', 'G1-4c', 'G1-4f')))
print(f'    failing share, shared validator ({n2sv} agents): ' + ', '.join(f'{k} {fails_sv[k]}/{n2sv}' for k in ('G1-1', 'G1-2', 'G1-4c', 'G1-4f')))
sd = lambda xs: (sum((x - sum(xs) / len(xs)) ** 2 for x in xs) / (len(xs) - 1)) ** 0.5 if len(xs) > 1 else float('nan')
print(f"    spread across these agents (SD): G1-1 {sd([s['G1_1'] for _, s in rows]):.2f}; G1-2 {100 * sd([s['G1_2'] for _, s in rows]):.2f}%; "
      f"G1-4 corrected {sd([s['G1_4c'] for _, s in rows]):.2f}, frozen {sd([s['G1_4f'] for _, s in rows]):.2f}")
# (3) train against sasu_v8
if 'train' in A:
    s = stats(A['train'], A['sasu_v8'])
    print(f'(3) train vs sasu_v8, all runs: {fmt(s)} {"/".join(verdict(s))}')
    shared = sorted(set(vals['train']) & set(sv))
    for v in shared:
        ss = stats([r for r in A['train'] if r['validator'] == v], [r for r in A['sasu_v8'] if r['validator'] == v])
        print(f'    shared validator {v}: {fmt(ss)} {"/".join(verdict(ss))}')
    random.seed(11)
    tasks = sorted(by)
    tb = {t: [r for r in by[t] if r['agent'] == 'train'] for t in tasks}
    sb = {t: [r for r in by[t] if r['agent'] == 'sasu_v8'] for t in tasks}
    bs = collections.defaultdict(list)
    for _ in range(2000):
        samp = [random.choice(tasks) for _ in tasks]
        X = [dict(r, task=(t, i)) for i, t in enumerate(samp) for r in tb[t]]; Y = [dict(r, task=(t, i)) for i, t in enumerate(samp) for r in sb[t]]
        st = stats(X, Y)
        for k in ('G1_1', 'G1_2', 'G1_4c', 'G1_4f'):
            bs[k].append(st[k])
    for k in bs:
        xs = sorted(bs[k])
        thr = {'G1_1': lambda v: v <= 2, 'G1_2': lambda v: v >= -0.02, 'G1_4c': lambda v: abs(v) <= 3, 'G1_4f': lambda v: abs(v) <= 3}[k]
        print(f'    task bootstrap 90% {k}: {xs[100]:+.3f} .. {xs[1899]:+.3f}; share of resamples meeting the threshold {sum(map(thr, xs)) / len(xs):.2f}')

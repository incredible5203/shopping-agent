"""D2 cost: lost-slot runs (fewer property questions than every REF run of the task), held points missed vs REF mean,
passes vs REF mean; runs with a pre-cart non-property message; full-budget-only comparison; pacing -> next message.
Usage: python3 -I -B d2_cost.py PKL A REF"""
import sys, pickle, collections, math
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue-order-verify')
import vcls
from vq import parse_q
def sign_p(k, n):
    if n == 0: return 1.0
    m = min(k, n - k)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(m + 1)) / 2 ** n)
runs = [r for r in pickle.load(open(sys.argv[1], 'rb')) if not r.get('missing')]
A, REF = sys.argv[2], sys.argv[3]
sp, by, vocab, cnt = vcls.annotate(runs)
nq = lambda r: sum(1 for m in r['msgs'] if m['q'])
fw = lambda r: r['writes'][0][0] if r['writes'] else 10 ** 6
pre_np = lambda r: any((not m['q']) and m['step'] < fw(r) for m in r['msgs'])
miss = lambda r: len(r['held'] - r['heard'])
budget = {}
for t, g in by.items():
    c = collections.Counter(len(r['msgs']) for r in g)
    budget[t] = c.most_common(1)[0][0] if c.most_common(1)[0][0] >= max(k for k, v in c.items() if v >= 3) else max(k for k, v in c.items() if v >= 3)
lost = []
for t, g in by.items():
    a = [r for r in g if r['agent'] == A]; b = [r for r in g if r['agent'] == REF]
    if not a or not b: continue
    for r in a:
        if nq(r) < min(nq(x) for x in b): lost.append((r, b))
def summary(rows, label):
    n = len(rows); p = sum(r['passed'] for r, _ in rows); pr = sum(sum(x['passed'] for x in b) / len(b) for _, b in rows)
    m = sum(miss(r) for r, _ in rows); mr = sum(sum(miss(x) for x in b) / len(b) for _, b in rows)
    better = sum(1 for r, b in rows if r['passed'] > sum(x['passed'] for x in b) / len(b))
    worse = sum(1 for r, b in rows if r['passed'] < sum(x['passed'] for x in b) / len(b))
    print(f'{label}: runs {n}; {A} passes {p} vs {REF} mean {pr:.1f} (runs better {better}, worse {worse}); held missed {m} vs {REF} mean {mr:.1f}')
summary(lost, 'lost-slot runs')
summary([(r, b) for r, b in lost if pre_np(r)], '  of which pre-cart NP message')
summary([(r, b) for r, b in lost if not any(not m['q'] for m in r['msgs'])], '  of which fewer messages, no NP')
chooser = []
for t, g in by.items():
    b = [r for r in g if r['agent'] == REF]
    for r in g:
        if r['agent'] == A and pre_np(r) and b: chooser.append((r, b))
summary(chooser, 'all runs with a pre-cart NP message')
# full budget: runs whose property questions == the task's message budget
full = lambda r: nq(r) >= budget[r['task']]
d_all = d_full = 0.0; hi = lo = hi_f = lo_f = 0; nt = ntf = 0
pd = 0.0
for t, g in by.items():
    a = [r for r in g if r['agent'] == A]; b = [r for r in g if r['agent'] == REF]
    if not a or not b: continue
    h = lambda R: sum(len(r['heard'] & r['held']) for r in R) / len(R)
    d = h(a) - h(b); d_all += d; hi += d > 0; lo += d < 0; nt += 1
    af = [r for r in a if full(r)]; bf = [r for r in b if full(r)]
    if af and bf:
        d = h(af) - h(bf); d_full += d; hi_f += d > 0; lo_f += d < 0; ntf += 1
print(f'held heard per run, task-paired, summed: all runs {d_all:+.1f} over {nt} tasks ({hi}/{lo}, p={sign_p(hi, hi+lo):.3f}); '
      f'full-budget runs only {d_full:+.1f} over {ntf} tasks ({hi_f}/{lo_f}, p={sign_p(hi_f, hi_f+lo_f):.3f})')
# pacing reply to a question whose first label is held -> next message kind
for ag in (A, REF, 'Curlew2'):
    c = collections.Counter()
    for r in runs:
        if r['agent'] != ag: continue
        ms = r['msgs']
        for i, m in enumerate(ms):
            if m['q'] and m['cls'] == 'pacing' and m['q'][0][0] in r['held']:
                nxt = ms[i + 1] if i + 1 < len(ms) else None
                if nxt is None: c['no next message'] += 1
                elif not nxt['q']: c['next = NP message'] += 1
                elif nxt['q'][0][0] == m['q'][0][0]: c['next = re-ask first label'] += 1
                else: c['next = other question'] += 1
    print(f'pacing on held-first question, next message ({ag}): {dict(c)}')

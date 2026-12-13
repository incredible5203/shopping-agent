"""D2 verification: property questions per run, train vs sasu_v8, task-paired; lost slots; NP timing.
Usage: python3 -I -B d2_slots.py PKL A REF"""
import sys, pickle, collections, math
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue-order-verify')
from vq import parse_q
runs = pickle.load(open(sys.argv[1], 'rb'))
A, REF = sys.argv[2], sys.argv[3]
def sign_p(k, n):
    if n == 0: return 1.0
    m = min(k, n - k)
    p = sum(math.comb(n, i) for i in range(0, m + 1)) / 2 ** n
    return min(1.0, 2 * p)
by = collections.defaultdict(list)
for r in runs:
    by[r['task']].append(r)
budget = {t: max(len(r['msgs']) for r in g) for t, g in by.items()}
print('message budget (max msgs any agent) by world:', collections.Counter((g[0]['world'][:6], budget[t]) for t, g in by.items()))
nq = lambda r: sum(1 for m in r['msgs'] if parse_q(m['text']))
fw = lambda r: r['writes'][0][0] if r['writes'] else 10**6
def np_kind(r):
    out = []
    for m in r['msgs']:
        if not parse_q(m['text']):
            out.append('pre' if m['step'] < fw(r) else 'post')
    return out
for ag in (A, REF):
    R = [r for r in runs if r['agent'] == ag]
    c = collections.Counter()
    for r in R:
        for k in np_kind(r): c[k] += 1
        c['runs_full'] += len(r['msgs']) == budget[r['task']]
        c['msgs'] += len(r['msgs']); c['nq'] += nq(r)
    print(ag, dict(c))
rows = []; rev = []
hi = lo = eq = 0; diff = 0.0; hi5 = lo5 = 0; diff5 = 0.0; n5 = 0
for t, g in sorted(by.items()):
    a = [r for r in g if r['agent'] == A]; b = [r for r in g if r['agent'] == REF]
    if not a or not b: continue
    for r in a:
        if nq(r) < min(nq(x) for x in b): rows.append((t, r, b))
    for r in b:
        if nq(r) < min(nq(x) for x in a): rev.append((t, r, a))
    d = sum(nq(r) for r in a) / len(a) - sum(nq(r) for r in b) / len(b)
    diff += d; hi += d > 0; lo += d < 0; eq += d == 0
    sa = [r for r in a if r['validator'] == '5FRa6j']; sb = [r for r in b if r['validator'] == '5FRa6j']
    if sa and sb:
        d5 = nq(sa[0]) - nq(sb[0]); diff5 += d5; hi5 += d5 > 0; lo5 += d5 < 0; n5 += 1
print(f'task-paired mean nq diff summed over tasks: {diff:+.1f}  tasks A higher {hi} lower {lo} equal {eq}  sign p={sign_p(hi, hi+lo):.4f}')
print(f'5FRa6j paired nq diff summed: {diff5:+.0f} over {n5} tasks: A higher {hi5} lower {lo5}  sign p={sign_p(hi5, hi5+lo5):.4f}')
print(f'{A} runs with fewer property questions than every {REF} run of the task: {len(rows)}; reverse: {len(rev)}')
kinds = collections.Counter()
for t, r, b in rows:
    k = np_kind(r)
    kind = ('NP ' + '+'.join(k)) if k else 'fewer msgs'
    kinds[kind] += 1
    twin = [x for x in by[t] if x['agent'] == A and x is not r][0]
    print(f"  {r['world'][:6]} {t} {r['validator']} {'P' if r['passed'] else '.'} msgs={len(r['msgs'])}/{budget[t]} nq={nq(r)} kind={kind:12s} fc={r['fc']} | twin {twin['validator']} {'P' if twin['passed'] else '.'} msgs={len(twin['msgs'])} nq={nq(twin)} | {REF}: " +
          ' '.join(f"{x['validator']}{'P' if x['passed'] else '.'}msgs={len(x['msgs'])}nq={nq(x)}" for x in b))
print(kinds)
print('passes on these runs', sum(r['passed'] for _, r, _ in rows), 'ref mean passes', round(sum(sum(x['passed'] for x in b) / len(b) for _, _, b in rows), 2))
print('reverse rows:')
for t, r, a in rev:
    print(f"  {r['world'][:6]} {t} {r['validator']} {'P' if r['passed'] else '.'} msgs={len(r['msgs'])} nq={nq(r)} NP={np_kind(r)}")

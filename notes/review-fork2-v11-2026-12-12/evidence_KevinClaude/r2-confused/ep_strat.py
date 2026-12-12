"""Episode-level strata by confused-reply count (race 50 multi-item; replicates round-1 confused.py layout with the template rule).
Episode-level and post-treatment: shown only to correct round-1 numbers."""
import pickle, collections, math
HERE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-confused/'
IC = pickle.load(open(HERE + 'itemcount.pkl', 'rb'))
rows, hs = pickle.load(open(HERE + 'rows50.pkl', 'rb'))
E = pickle.load(open(HERE + 'e50.pkl', 'rb'))
conf = collections.Counter((r['agent'], r['task'], r['run']) for r in rows if r['kind'] == 'confused')
st = collections.defaultdict(lambda: [0, 0])
for e in E:
    if e['agent'] not in ('train', 'sasu_v8') or (IC[50][e['task']] or 1) < 2: continue
    k = conf[(e['agent'], e['task'], e['run'])]
    st[(e['agent'], k)][0] += e['passed']; st[(e['agent'], k)][1] += 1
for k in range(4):
    print(f'confused={k}: train {st[("train",k)][0]}/{st[("train",k)][1]}  sasu {st[("sasu_v8",k)][0]}/{st[("sasu_v8",k)][1]}')
a = [sum(st[('train', k)][i] for k in (1, 2)) for i in (0, 1)]; b = [sum(st[('sasu_v8', k)][i] for k in (1, 2)) for i in (0, 1)]
def fisher(a, b, c, d):
    n = a + b + c + d; r1 = a + b; c1 = a + c
    pr = lambda k: math.comb(r1, k) * math.comb(n - r1, c1 - k) / math.comb(n, c1)
    p0 = pr(a); lo = max(0, c1 - (n - r1)); hi = min(r1, c1)
    return sum(pr(k) for k in range(lo, hi + 1) if pr(k) <= p0 * (1 + 1e-9))
print('stratum 1-2 confused: train', a, 'sasu', b, 'Fisher (episode-level, anti-conservative)', round(fisher(a[0], a[1] - a[0], b[0], b[1] - b[0]), 4))
print('race49 None-item tasks persona?', [(t, t in {r["task"] for r in pickle.load(open(HERE + "rows49.pkl", "rb"))[0] if r["kind"] == "confused"}) for t, v in IC[49].items() if v is None])
# field pass rates by stratum (excluding train, sasu, cruz)
CT = {r['task'] for r in rows if r['kind'] == 'confused'}
c = collections.Counter()
for e in E:
    if e['agent'] in ('train', 'sasu_v8', 'cruz'): continue
    g = 'persona' if e['task'] in CT else ('multi' if (IC[50][e['task']] or 1) >= 2 else 'single')
    c[g] += e['passed']; c[g + 'n'] += 1
print('race50 field pass rates (11 agents):', {g: f'{c[g]}/{c[g+"n"]} = {c[g]/c[g+"n"]:.3f}' for g in ('persona', 'multi', 'single')})

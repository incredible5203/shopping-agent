"""D3: held points never listed per run, task-paired train vs sasu_v8 (all runs / full-budget runs), heard and passes;
by world. Usage: python3 -I -B d3_never.py PKL"""
import sys, pickle, collections, math
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue-order-verify')
import vcls
def sign_p(k, n):
    if n == 0: return 1.0
    m = min(k, n - k)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(m + 1)) / 2 ** n)
runs = [r for r in pickle.load(open(sys.argv[1], 'rb')) if not r.get('missing')]
sp, by, vocab, cnt = vcls.annotate(runs)
nq = lambda r: sum(1 for m in r['msgs'] if m['q'])
budget = {}
for t, g in by.items():
    c = collections.Counter(len(r['msgs']) for r in g)
    budget[t] = c.most_common(1)[0][0]
listed = lambda r: {p for m in r['msgs'] if m['q'] for p in m['q'][0]}
never = lambda r: len(r['held'] - listed(r))
heard = lambda r: len(r['held'] & r['heard'])
def paired(scope, full_only, f):
    d = 0.0; hi = lo = n = 0
    for t, g in by.items():
        if scope != 'all' and not g[0]['world'].startswith(scope): continue
        a = [r for r in g if r['agent'] == 'train' and (not full_only or nq(r) >= budget[t])]
        b = [r for r in g if r['agent'] == 'sasu_v8' and (not full_only or nq(r) >= budget[t])]
        if not a or not b: continue
        x = sum(f(r) for r in a) / len(a) - sum(f(r) for r in b) / len(b)
        d += x; hi += x > 0; lo += x < 0; n += 1
    return f'{d:+.1f} over {n} tasks (train higher {hi}, lower {lo}, p={sign_p(hi, hi+lo):.3f})'
for scope in ('all', 'w-8e8a', 'w-0a1d', 'w-b8a5', 'w-2112', 'w-fd20', 'w-9cae', 'w-4b2b', 'w-6000', 'w-7962'):
    if scope != 'all' and not any(r['world'].startswith(scope) for r in runs): continue
    for full in (False, True):
        print(f"{scope:6s} {'full-budget' if full else 'all runs   '}: never-listed {paired(scope, full, never)} | heard {paired(scope, full, heard)} | passes {paired(scope, full, lambda r: r['passed'])}")

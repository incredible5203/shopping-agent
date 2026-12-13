# Run-to-run variance of the 30-task subject-shopper replica, from the recorded runs (capped episodes excluded).
import json, itertools, random, math, collections
res = json.load(open('/tmp/claude-1001/s/316611170844/scratchpad/v15wf/smoke/out/outcomes.json'))['replica']
VERS = ['v10a', 'v10b', 'v10c', 'v11', 'v12', 'v13', 'v14', 'v15']
EARLY = ['v0', 'v6', 'v8', 'v9']
tasks = sorted(res['v15'])
def ok(v, t, unj=False):
    c = res[v].get(t, {}).get('cat')
    if c is None:
        return None
    return c == 'correct' or (unj and c == 'unjudged')
def binom_two_sided(k, n):
    # sign test: P(X<=min(k,n-k)) * 2
    m = min(k, n - k)
    p = sum(math.comb(n, i) for i in range(m + 1)) / 2 ** n
    return min(1.0, 2 * p)
for unj in (False, True):
    print('==== unjudged counted as', 'CORRECT' if unj else 'NOT correct (judge convention)')
    for v in EARLY + VERS:
        vals = [ok(v, t, unj) for t in tasks]
        n = sum(x is not None for x in vals)
        print('  %-5s correct %2d of %2d judged-or-not episodes' % (v, sum(bool(x) for x in vals), n))
    # per-task p over v10-v15 runs
    p = {}
    for t in tasks:
        vals = [ok(v, t, unj) for v in VERS if ok(v, t, unj) is not None]
        p[t] = (sum(vals), len(vals))
    print('  per-task correct share over v10-v15 runs (k/n):')
    for t in tasks:
        k, n = p[t]
        if k != n:
            print('     %s %d/%d  flip prob between two runs 2p(1-p) = %.2f' % (t, k, n, 2 * (k / n) * (1 - k / n)))
    exp_disc = sum(2 * (k / n) * (1 - k / n) for k, n in p.values())
    var_total = sum((k / n) * (1 - k / n) for k, n in p.values())
    print('  expected discordant tasks between two independent runs: %.2f; SD of a run total: %.2f' % (exp_disc, math.sqrt(var_total)))
    # observed discordance for every pair of runs among v10-v15 with full 30 judged
    print('  observed pairwise discordance (tasks present in both):')
    pairs = []
    for a, b in itertools.combinations(VERS, 2):
        common = [t for t in tasks if ok(a, t, unj) is not None and ok(b, t, unj) is not None]
        ao = sum(1 for t in common if ok(a, t, unj) and not ok(b, t, unj))
        bo = sum(1 for t in common if ok(b, t, unj) and not ok(a, t, unj))
        pairs.append((a, b, len(common), ao, bo))
        print('     %-5s vs %-5s n=%2d  %s-only %d  %s-only %d  discordant %d  sign-test p=%.3f' % (a, b, len(common), a, ao, b, bo, ao + bo, binom_two_sided(ao, ao + bo) if ao + bo else 1.0))
    disc = [ao + bo for a, b, n, ao, bo in pairs]
    print('  pairwise discordance: mean %.2f, min %d, max %d over %d pairs' % (sum(disc) / len(disc), min(disc), max(disc), len(disc)))
    # simulation: totals difference distribution under per-task p (independent runs)
    random.seed(1)
    diffs = collections.Counter()
    N = 200000
    for _ in range(N):
        d = 0
        for k, n in p.values():
            q = k / n
            d += (random.random() < q) - (random.random() < q)
        diffs[d] += 1
    tail = sum(c for d, c in diffs.items() if abs(d) >= 3) / N
    print('  simulated P(|run A total - run B total| >= 3) under shared per-task rates: %.3f' % tail)
    tail2 = sum(c for d, c in diffs.items() if abs(d) >= 2) / N
    print('  simulated P(|diff| >= 2): %.3f' % tail2)

# Task-level comparison of first-item agreement (several-item tasks): within-sasu (1 pair) vs cross (train x sasu pairs).
import json, itertools, collections, random, math
res = json.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/li5/first_item.json'))
shapes = json.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/li5/shapes.json'))
for race in ('r50', 'r51'):
    diffs = []
    rows = []
    for t, d in res[race].items():
        if shapes[race][t] != 'several':
            continue
        keys = {k: v[1] for k, v in d.items() if v[1] is not None and k != 'train|5E2LP6En'}
        s = [v for k, v in keys.items() if k.startswith('sasu_v8|')]
        tr = [v for k, v in keys.items() if k.startswith('train|')]
        if len(s) < 2 or not tr:
            continue
        within = float(s[0] == s[1])
        cross = sum(a == b for a in tr for b in s) / (len(tr) * len(s))
        diffs.append(cross - within)
        rows.append((t, within, cross))
    n = len(diffs)
    mean = sum(diffs) / n
    sd = math.sqrt(sum((x - mean) ** 2 for x in diffs) / (n - 1))
    pos = sum(x > 0 for x in diffs); neg = sum(x < 0 for x in diffs)
    # sign test (two-sided)
    k = min(pos, neg); m = pos + neg
    p_sign = min(1.0, 2 * sum(math.comb(m, i) for i in range(k + 1)) / 2 ** m) if m else 1.0
    print(f'{race}: tasks {n}, mean(cross - within_sasu) {mean:+.3f} (SE {sd / math.sqrt(n):.3f}), tasks cross>within {pos}, cross<within {neg}, sign-test p {p_sign:.3f}')
    print('   within-sasu agree', sum(r[1] for r in rows), '/', n, '; mean cross', round(sum(r[2] for r in rows) / n, 3))

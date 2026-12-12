import sys, pickle, collections, random
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F1')
import shopper_replies as S
import race_process_probe as P
from pacing_pool import POOL
random.seed(11)
def boot(d, k):
    m = sum(x[k] for x in d) / len(d)
    bs = sorted(sum(random.choice(d)[k] for _ in d) / len(d) for _ in range(3000))
    return m, bs[int(.025 * len(bs))], bs[int(.975 * len(bs))]
for race in ('race49', 'race50', 'race51'):
    runs = pickle.load(open(race + '.pkl', 'rb'))
    pool = set(POOL[race])
    by = collections.defaultdict(list)
    for r in runs: by[r['task']].append(r)
    spread = S.reply_spread(runs)
    vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True) for t, g in by.items()}
    for r in runs:
        r['heard'] = set()
        for _, rep in r['pairs']:
            k, props = S.reply_class(rep, spread, vocab[r['task']])
            if k == 'requirement': r['heard'] |= props
        widths = [len(P.asked_properties(m)) for m, _ in r['pairs']]
        widths = [w for w in widths if w]
        r['share1'] = (sum(w == 1 for w in widths) / len(widths)) if widths else None
        r['first_w'] = widths[0] if widths else None
        r['paced'] = any(S.key(rep) in pool for _, rep in r['pairs'])
    print('====', race)
    for mode in ('share (tool definition)', 'first question width'):
        d = []; comp = collections.Counter(); pacedS = [0, 0]; pacedK = [0, 0]
        for t, g in by.items():
            sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
            if not sizes or sizes.most_common(1)[0][0] <= 1: continue
            held = {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= 2}
            if not held: continue
            if mode.startswith('share'):
                s = [r for r in g if r['share1'] is not None and r['share1'] >= 2/3]
                k = [r for r in g if r['share1'] is not None and r['share1'] <= 1/3]
            else:
                s = [r for r in g if r['first_w'] == 1]
                k = [r for r in g if r['first_w'] is not None and r['first_w'] >= 2]
            if not (s and k): continue
            f = lambda rs: (sum(len(r['heard'] & held) / len(held) for r in rs) / len(rs), sum(r['passed'] for r in rs) / len(rs))
            a, b = f(s), f(k)
            d.append((a[0] - b[0], a[1] - b[1]))
            pacedS[0] += sum(r['paced'] for r in s); pacedS[1] += len(s)
            pacedK[0] += sum(r['paced'] for r in k); pacedK[1] += len(k)
        h = boot(d, 0); p = boot(d, 1)
        print(f'  {mode:26s}: tasks {len(d)}, single runs {pacedS[1]} (paced {pacedS[0]/pacedS[1]:.0%}), stacked runs {pacedK[1]} (paced {pacedK[0]/pacedK[1]:.0%}); heard {h[0]:+.1%} [{h[1]:+.1%},{h[2]:+.1%}]; passed {p[0]:+.1%} [{p[1]:+.1%},{p[2]:+.1%}]')

import sys, pickle, collections, random
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F1')
import shopper_replies as S
import race_process_probe as P
from pacing_pool import POOL
random.seed(5)
def boot(d, k):
    d = [x for x in d if x[k] is not None]
    m = sum(x[k] for x in d) / len(d)
    bs = sorted(sum(random.choice(d)[k] for _ in d) / len(d) for _ in range(3000))
    return m, bs[int(.025 * len(bs))], bs[int(.975 * len(bs))], len(d)
ALL = []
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
        r['first_w'] = widths[0] if widths else None
        r['paced'] = any(S.key(rep) in pool for _, rep in r['pairs'])
    rows = []
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        if not sizes or sizes.most_common(1)[0][0] <= 1: continue
        held = {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= 2}
        if not held: continue
        s = [r for r in g if r['first_w'] == 1]
        kp = [r for r in g if r['first_w'] is not None and r['first_w'] >= 2 and r['paced']]
        ku = [r for r in g if r['first_w'] is not None and r['first_w'] >= 2 and not r['paced']]
        if not s or not (kp or ku): continue
        f = lambda rs: (sum(len(r['heard'] & held) / len(held) for r in rs) / len(rs), sum(r['passed'] for r in rs) / len(rs)) if rs else (None, None)
        a, bp, bu = f(s), f(kp), f(ku)
        rows.append({'race': race, 'task': t,
                     'hu': None if bu[0] is None else bu[0] - a[0], 'pu': None if bu[1] is None else bu[1] - a[1],
                     'hp': None if bp[0] is None else bp[0] - a[0], 'pp': None if bp[1] is None else bp[1] - a[1],
                     'pi': len(kp) / (len(kp) + len(ku))})
    ALL += rows
    def show(rows, label):
        tu = [(r['hu'], r['pu']) for r in rows if r['hu'] is not None]
        tp = [(r['hp'], r['pp']) for r in rows if r['hp'] is not None]
        hu, pu, hp, pp = boot(tu, 0), boot(tu, 1), boot(tp, 0), boot(tp, 1)
        pi = sum(r['pi'] for r in rows) / len(rows)
        print(f'  {label}: stacked-first UNPACED minus single-first: heard {hu[0]:+.1%} [{hu[1]:+.1%},{hu[2]:+.1%}] passed {pu[0]:+.1%} [{pu[1]:+.1%},{pu[2]:+.1%}] (tasks {hu[3]})')
        print(f'  {" " * len(label)}  stacked-first PACED   minus single-first: heard {hp[0]:+.1%} [{hp[1]:+.1%},{hp[2]:+.1%}] passed {pp[0]:+.1%} [{pp[1]:+.1%},{pp[2]:+.1%}] (tasks {hp[3]})')
        for nm, u, p in (('heard', hu[0], hp[0]), ('passed', pu[0], pp[0])):
            if u > 0 and p < 0:
                print(f'  {" " * len(label)}  implied break-even pacing share ({nm}): {u / (u - p):.0%}; mean pacing share of stacked-first runs per task {pi:.0%}')
            else:
                print(f'  {" " * len(label)}  ({nm}: no break-even, unpaced {u:+.1%}, paced {p:+.1%}); mean pacing share {pi:.0%}')
    print('====', race)
    show(rows, race)
print('==== pooled 49-51')
show(ALL, 'pooled')

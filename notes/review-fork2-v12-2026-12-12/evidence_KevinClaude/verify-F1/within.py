import sys, pickle, collections, random
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F1')
import shopper_replies as S
import race_process_probe as P
from pacing_pool import POOL
random.seed(7)

def load(race):
    runs = pickle.load(open(race + '.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in runs: by[r['task']].append(r)
    spread = S.reply_spread(runs)
    vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True) for t, g in by.items()}
    pool = set(POOL[race])
    for r in runs:
        r['heard'] = set()
        for _, rep in r['pairs']:
            k, props = S.reply_class(rep, spread, vocab[r['task']])
            if k == 'requirement': r['heard'] |= props
        widths = [len(P.asked_properties(m)) for m, _ in r['pairs']]
        widths = [w for w in widths if w]
        r['share1'] = (sum(w == 1 for w in widths) / len(widths)) if widths else None
        r['paced'] = any(S.key(rep) in pool for _, rep in r['pairs'])
        r['paced_stacked'] = any(S.key(rep) in pool and len(P.asked_properties(m)) >= 2 for m, rep in r['pairs'])
    return runs, by

def task_rows(by):
    rows = []
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        if not sizes or sizes.most_common(1)[0][0] <= 1: continue
        held = {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= 2}
        if not held: continue
        single = [r for r in g if r['share1'] is not None and r['share1'] >= 2/3]
        stacked = [r for r in g if r['share1'] is not None and r['share1'] <= 1/3]
        if single and stacked:
            rows.append((t, held, single, stacked, g))
    return rows

def rates(rs, held):
    return (sum(len(r['heard'] & held) / len(held) for r in rs) / len(rs), sum(r['passed'] for r in rs) / len(rs))

def summarize(rows, label):
    d = [(rates(s, h)[0] - rates(k, h)[0], rates(s, h)[1] - rates(k, h)[1]) for t, h, s, k, g in rows]
    if not d:
        print(f'  {label}: no tasks'); return
    mh = sum(x[0] for x in d) / len(d); mp = sum(x[1] for x in d) / len(d)
    bs = []
    for _ in range(4000):
        smp = [random.choice(d) for _ in d]
        bs.append((sum(x[0] for x in smp) / len(smp), sum(x[1] for x in smp) / len(smp)))
    bh = sorted(b[0] for b in bs); bp = sorted(b[1] for b in bs)
    lo, hi = int(0.025 * len(bs)), int(0.975 * len(bs))
    ns = sum(len(s) for _, _, s, _, _ in rows); nk = sum(len(k) for _, _, _, k, _ in rows)
    pos = sum(1 for x in d if x[1] > 0); neg = sum(1 for x in d if x[1] < 0)
    print(f'  {label}: tasks {len(d)} (single runs {ns}, stacked {nk}); heard {mh:+.1%} [95% {bh[lo]:+.1%},{bh[hi]:+.1%}]; passed {mp:+.1%} [95% {bp[lo]:+.1%},{bp[hi]:+.1%}]; tasks single>stacked {pos}, <{neg}')

for race in ('race49', 'race50', 'race51'):
    runs, by = load(race)
    rows = task_rows(by)
    print(f'==== {race}')
    summarize(rows, 'all (reproduces width_within_task)')
    # composition of the single group
    comp = collections.Counter(r['agent'] for _, _, s, _, _ in rows for r in s)
    compk = collections.Counter(r['agent'] for _, _, _, k, _ in rows for r in k)
    print('  single group agents:', comp.most_common(6))
    print('  stacked group agents:', compk.most_common(6))
    # split tasks by pacing among stacked runs on the task
    pr = []
    for t, h, s, k, g in rows:
        pr.append(sum(r['paced_stacked'] for r in k) / len(k))
    med = sorted(pr)[len(pr) // 2]
    hi_rows = [row for row, p in zip(rows, pr) if p > med]
    lo_rows = [row for row, p in zip(rows, pr) if p <= med]
    print(f'  stacked runs paced share by task: median {med:.0%}, mean {sum(pr)/len(pr):.0%}')
    summarize(hi_rows, f'tasks with stacked-run pacing > median')
    summarize(lo_rows, f'tasks with stacked-run pacing <= median')
    # within task, stacked runs: paced vs not paced
    d = []
    for t, h, s, k, g in rows:
        a = [r for r in k if r['paced_stacked']]; b = [r for r in k if not r['paced_stacked']]
        if a and b:
            d.append((rates(a, h)[0] - rates(b, h)[0], rates(a, h)[1] - rates(b, h)[1], len(a), len(b)))
    if d:
        print(f'  stacked runs, paced minus not paced (same task): tasks {len(d)} heard {sum(x[0] for x in d)/len(d):+.1%} passed {sum(x[1] for x in d)/len(d):+.1%} (runs {sum(x[2] for x in d)} vs {sum(x[3] for x in d)})')
    # single runs vs stacked runs that were NOT paced, and vs stacked paced
    for lab, pick in (('unpaced stacked', lambda r: not r['paced_stacked']), ('paced stacked', lambda r: r['paced_stacked'])):
        sub = []
        for t, h, s, k, g in rows:
            kk = [r for r in k if pick(r)]
            if kk: sub.append((t, h, s, kk, g))
        summarize(sub, f'single minus {lab}')

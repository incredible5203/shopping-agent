"""Mixed-world profile of races 49-52: what each world asks, and where train and its source stand against the leaders.

Reads the per-run pickles of build_runs.py. For each race:
1. world features (task shapes, message budget, step limits, share of first finishing calls refused with a note,
   pool-reply share, tasks nobody passed);
2. passes per world for train, sasu_v8, the race's leaders (the five harvested agents with the most passes, train
   excluded) and the best harvested agent;
3. the gap train - sasu_v8 and sasu_v8 - leaders, in runs per 180, split by world and task shape;
4. failure categories per 180 runs for the three groups;
5. mechanism measures per group.

usage: python3 -I -B conditions.py DATA_DIR
"""
import collections
import pickle
import statistics
import sys

D = sys.argv[1]
RACES = (49, 50, 51, 52)


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else float('nan')


def rate(rs, f):
    rs = list(rs)
    return sum(1 for r in rs if f(r)) / len(rs) if rs else float('nan')


for race in RACES:
    runs = pickle.load(open(f'{D}/runs{race}.pkl', 'rb'))
    agents = collections.defaultdict(list)
    for r in runs:
        agents[r['agent']].append(r)
    total = {a: sum(r['passed'] for r in rs) for a, rs in agents.items()}
    leaders = [a for a, _ in sorted(total.items(), key=lambda kv: -kv[1]) if a != 'train'][:5]
    best = leaders[0]
    worlds = sorted({r['world'] for r in runs})
    by_task = collections.defaultdict(list)
    for r in runs:
        by_task[r['task']].append(r)
    print(f'\n################ race {race}: harvested agents {len(agents)}; leaders {[(a, total[a]) for a in leaders]};'
          f" train {total.get('train')}, sasu_v8 {total.get('sasu_v8')}")

    print('\n== 1. world features ==')
    for w in worlds:
        ws = [r for r in runs if r['world'] == w]
        tasks = sorted({r['task'] for r in ws})
        shape = collections.Counter(by_task[t][0]['shape'] for t in tasks)
        items = collections.Counter(by_task[t][0]['items'] for t in tasks)
        limits = [by_task[t][0]['limit'] for t in tasks]
        wall = sum(1 for t in tasks if not any(r['passed'] for r in by_task[t]))
        held = sum(1 for t in tasks if by_task[t][0]['held_spread'])
        ended = [r for r in ws if r['first_end_step']]
        pool = collections.Counter()
        norm = lambda t: ' '.join(''.join(c if c.isalpha() or c == ' ' else ' ' for c in (t or '').lower()).split())
        texts = collections.defaultdict(set)
        for r in ws:
            for m in r['msgs']:
                texts[norm(m['reply'])].add(r['task'])
        n_msgs = sum(len(r['msgs']) for r in ws)
        n_pool = sum(1 for r in ws for m in r['msgs'] if len(texts[norm(m['reply'])]) >= 5)
        print(f"   {w[:8]} tasks {len(tasks)} one/several {shape['one']}/{shape['several']} items {dict(sorted(items.items()))}"
              f" msg budget {ws[0]['budget']} step limit median {statistics.median(limits):.0f} (min {min(limits)}, max {max(limits)})"
              f" tasks with a held-back property {held} wall tasks {wall}"
              f" first finish refused with a note {rate(ended, lambda r: r['first_end_note']):.0%}"
              f" pool replies {n_pool / max(n_msgs, 1):.0%} field pass {rate(ws, lambda r: r['passed']):.0%}")

    print('\n== 2. passes per world (of 60 runs) ==')
    print('   world      train  sasu  leaders(mean)  best(' + best + ')  field-max')
    for w in worlds:
        def p(a):
            return sum(r['passed'] for r in agents.get(a, []) if r['world'] == w)
        fmax = max(p(a) for a in agents)
        print(f"   {w[:8]}   {p('train') if 'train' in agents else '-':>5}  {p('sasu_v8'):>4}  {mean(p(a) for a in leaders):>10.1f}  {p(best):>8}  {fmax:>8}")

    if 'train' not in agents:
        print('   (train did not race)')
    print('\n== 3. gaps in runs per 180, by world and shape ==')
    print('   world      shape    tasks  train-sasu  sasu-leaders  train-leaders')
    share = lambda a, t: mean(r['passed'] for r in by_task[t] if r['agent'] == a)
    lead_share = lambda t: mean(r['passed'] for r in by_task[t] if r['agent'] in leaders)
    tot = collections.Counter()
    for w in worlds:
        for sh in ('one', 'several'):
            ts = [t for t in by_task if by_task[t][0]['world'] == w and by_task[t][0]['shape'] == sh]
            if not ts:
                continue
            ts_v = 2 * sum(share('sasu_v8', t) - lead_share(t) for t in ts)
            if 'train' in agents:
                tr_s = 2 * sum(share('train', t) - share('sasu_v8', t) for t in ts)
                tr_l = 2 * sum(share('train', t) - lead_share(t) for t in ts)
            else:
                tr_s = tr_l = float('nan')
            tot['ts', sh] += tr_s; tot['sl', sh] += ts_v; tot['tl', sh] += tr_l
            print(f'   {w[:8]}   {sh:8s} {len(ts):>4}  {tr_s:>+9.1f}  {ts_v:>+11.1f}  {tr_l:>+12.1f}')
    for sh in ('one', 'several'):
        print(f"   ALL        {sh:8s}       {tot['ts', sh]:>+9.1f}  {tot['sl', sh]:>+11.1f}  {tot['tl', sh]:>+12.1f}")

    print('\n== 4. outcome classes per 180 runs ==')
    groups = {'train': ['train'] if 'train' in agents else [], 'sasu_v8': ['sasu_v8'], 'leaders': leaders}
    cats = ['passed', 'process_requirement_missed', 'request_not_met', 'not_the_best_option', 'needs_not_found', 'changes_missed', 'did_not_finish']
    print('   group      ' + '  '.join(c[:14].rjust(14) for c in cats) + '   declined  wrong-decline')
    for g, members in groups.items():
        rs = [r for a in members for r in agents[a]]
        if not rs:
            continue
        k = 180 / len(rs)
        c = collections.Counter('passed' if r['passed'] else (r['category'] or 'other') for r in rs)
        dec = sum(r['term'] == 'declined' for r in rs)
        wrong = sum(r['term'] == 'declined' and not r['passed'] and r['task_passers'] > 0 for r in rs)
        print(f'   {g:10s} ' + '  '.join(f'{c[x] * k:14.1f}' for x in cats) + f'   {dec * k:8.1f}  {wrong * k:8.1f}')

    print('\n== 5. mechanism measures per group (per run unless stated) ==')
    print('   group      world     msgs/budget  prop-questions  held-heard-share  steps  first-finish at (limit - x)  no-order-runs/180  cart-writes')
    for g, members in groups.items():
        for w in worlds + ['ALL']:
            rs = [r for a in members for r in agents[a] if w == 'ALL' or r['world'] == w]
            if not rs:
                continue
            heldn = sum(len(r['held_spread']) for r in rs)
            heard = sum(len(r['held_spread'] & r['heard_spread']) for r in rs)
            fin = [r['limit'] - r['first_end_step'] for r in rs if r['first_end_step']]
            noorder = sum(r['term'] not in ('placed_order', 'declined') for r in rs)
            print(f"   {g:10s} {w[:8]:8s}  {mean(r['n'] for r in rs):.2f}/{rs[0]['budget'] if w != 'ALL' else '-'}"
                  f"      {mean(r['nq'] for r in rs):.2f}          {heard / max(heldn, 1):.0%}             {mean(r['steps'] for r in rs):5.1f}"
                  f"  median {statistics.median(fin) if fin else float('nan'):.0f}                   {noorder * 180 / len(rs):.1f}             {mean(r['cart_writes'] for r in rs):.1f}")

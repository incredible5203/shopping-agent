"""When an agent declined a race task of several items that others passed: were the listings it lacked in reach?

For finding F3 of the v18 review (f3-root-cause.md). The public bodies carry every call and reply. For each run
that declined a task of three items or more which some agent passed, the passing cart nearest to the run's last
cart is taken (most lines shared, then most lines opened, then most shown), and each line of it that the run did
not hold is placed: opened by the run, shown to it in a result and not opened, or never shown.

"Early" is a decline with under 70% of the task's step limit used; the limit is the largest step count any run
reached on the task. Carts and listings come from racedata.py of the briefing's folder (fork_2's cart reader).
A task's size is the commonest cart size of the runs that passed it, else of the runs that ordered.

usage: python3 -I -B race_decline_reach.py HARVEST_RAW CACHE_DIR RACE AGENT [AGENT ...]
"""
import collections
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'fork2-phase1-phase2-wesley-2026-12-13', 'scripts'))
import racedata as R  # noqa: E402

raw, cache, race, agents = sys.argv[1].rstrip('/'), sys.argv[2], int(sys.argv[3]), sys.argv[4:]
R.H, R.RACES = '', {race: raw}
runs, _, _ = R.load(race, cache)
by = collections.defaultdict(list)
for r in runs:
    by[r['task']].append(r)
size, limit = {}, {}
for t, rs in by.items():
    won = collections.Counter(len(r['final']) for r in rs if r['passed'] and r['final'])
    placed = collections.Counter(len(r['final']) for r in rs if r['term'] == 'placed_order' and r['final'])
    size[t] = won.most_common(1)[0][0] if won else placed.most_common(1)[0][0] if placed else 0
    limit[t] = max(r['steps'] for r in rs)
big = [t for t in by if size[t] >= 3]
print(f'race {race}: {len(big)} tasks of three items or more; {sum(any(r["passed"] for r in by[t]) for t in big)} of them passed by some agent')
for agent in agents:
    c, held, lacked = collections.Counter(), collections.Counter(), collections.Counter()
    rows = []
    for t in big:
        passing = [set(r['final']) for r in by[t] if r['passed'] and r['final']]
        for r in by[t]:
            if r['agent'] != agent or r['term'] != 'declined':
                continue
            early = r['steps'] < 0.7 * limit[t]
            c['declined'] += 1
            c['declined early'] += early
            if not passing:
                c['on a task no agent passed'] += 1
                continue
            c['on a task some agent passed'] += 1
            c['early, on a task some agent passed'] += early
            cart, opened, shown = set(r['final']), set(r['opened']), set(r['shown'])
            best = max(passing, key=lambda p: (len(p & cart), len(p & opened), len(p & shown)))
            states = ['opened' if i in opened else 'shown, not opened' if i in shown else 'never shown' for i in sorted(best - cart)]
            worst = 'never shown' if 'never shown' in states else 'shown, not opened' if 'shown, not opened' in states else 'opened' if states else 'none lacking'
            for key in ('all', 'early') if early else ('all',):
                held[key, 'lines held'] += len(best & cart)
                held[key, 'lines'] += len(best)
                lacked[key, worst] += 1
                for s in states:
                    lacked[key, 'line: ' + s] += 1
            rows.append((t, size[t], r['steps'], limit[t], early, len(best & cart), len(best), states))
    print(f"\n{agent}: declined {c['declined']} runs on these tasks ({c['declined early']} early); {c['on a task no agent passed']} on tasks no agent passed, {c['on a task some agent passed']} on tasks some agent passed ({c['early, on a task some agent passed']} early)")
    for key, label in (('all', 'declines on tasks some agent passed'), ('early', 'the early ones among them')):
        print(f"   {label}: lines of the nearest passing cart held {held[key, 'lines held']} of {held[key, 'lines']}; lines lacking: opened {lacked[key, 'line: opened']}, shown and not opened {lacked[key, 'line: shown, not opened']}, never shown {lacked[key, 'line: never shown']};"
              f" runs by the worst lacking line: opened {lacked[key, 'opened']}, shown and not opened {lacked[key, 'shown, not opened']}, never shown {lacked[key, 'never shown']}")
    for t, n, steps, lim, early, h, total, states in sorted(rows):
        print(f"      {t} {n} items, {steps}/{lim} steps{' (early)' if early else ''}: held {h} of {total}; lacking: {', '.join(states) or 'none'}")

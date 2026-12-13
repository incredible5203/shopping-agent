"""Does the fork's hearing gap against its source sit where the spend guard moves the plan to the light model?

The plan call chooses the properties the agent asks the shopper about. ceiling_reach.py estimates from the
guard's own arithmetic that the plan stays on the heavy model on tasks of one or two items and moves to the light
model on tasks of four or more items and on three-item tasks with long step limits. If that is what costs the
fork its hearing on several-item tasks, the gap train minus sasu_v8 in the share of held-back properties heard
should be near zero on one- and two-item tasks and open on the tasks the guard moves.

usage: python3 -I -B hearing_by_plan_model.py <dir with runs5x.pkl>
"""
import collections
import os
import pickle
import sys

CEILING, RATE, OUT, MARGIN, STEP = 0.0377, 1e-06, 0.012, 1.25, 0.00015
BASE, PER, BEFORE, USED = 5154, 1830, 0.0018, 5        # from ceiling_reach.py (recorded runs)


def moved(items, limit, scale=1.0):
    return BEFORE + ((BASE + PER * (items - 1)) * scale * RATE + OUT) * MARGIN + (limit - USED - 2 * (items - 1)) * STEP > CEILING


rows = []
for race in (50, 51, 52):
    rows += pickle.load(open(os.path.join(sys.argv[1], f'runs{race}.pkl'), 'rb'))
LEAD = {'emerald', 'Pinnacle', 'XING', 'MINATO', 'Star', 'Cooooool', 'sk8', 'Curlew2', 'kittiwake2'}


def cell(rs):
    held = sum(len(r['held_spread']) for r in rs)
    heard = sum(len(r['held_spread'] & r['heard_spread']) for r in rs)
    return held, heard, sum(r['passed'] for r in rs), sum(r['category'] == 'declined' or r.get('term') == 'declined' for r in rs), len(rs)


def line(label, sel):
    out = [f'   {label:34s}']
    stats = {}
    for who in ('train', 'sasu_v8', 'leaders'):
        rs = [r for r in sel if (r['agent'] in LEAD if who == 'leaders' else r['agent'] == who)]
        agents = len({(r['agent'], r['race']) for r in rs}) / 1.0
        races = len({r['race'] for r in rs}) or 1
        held, heard, passed, declined, n = cell(rs)
        per = (agents / races) if who == 'leaders' else 1.0
        stats[who] = (heard / held if held else float('nan'), passed / per, n / per)
        out.append(f"{who}: heard {heard / held if held else float('nan'):4.0%} of {held / per:5.0f}, passed {passed / per:5.1f} of {n / per:4.0f}")
    out.append(f"| train - sasu: heard {100 * (stats['train'][0] - stats['sasu_v8'][0]):+5.1f} pts, passed {stats['train'][1] - stats['sasu_v8'][1]:+5.1f}")
    print('   '.join(out))


print('== races 50-52 pooled; tasks split by the guard estimate for the plan call (prompt size as recorded, 1.0x) ==')
for n in (1, 2, 3, 4):
    sel = [r for r in rows if (r['items'] == n if n < 4 else r['items'] >= 4)]
    for mv in (False, True):
        s2 = [r for r in sel if r['limit'] and moved(r['items'], r['limit']) == mv]
        if s2:
            line(f"{n}{'+' if n == 4 else ''} items, plan {'LIGHT (moved)' if mv else 'heavy'} ({len({(r['race'], r['task']) for r in s2})} tasks)", s2)
print()
for mv in (False, True):
    s2 = [r for r in rows if r['items'] >= 2 and r['limit'] and moved(r['items'], r['limit']) == mv]
    line(f"several items, plan {'LIGHT (moved)' if mv else 'heavy'} ({len({(r['race'], r['task']) for r in s2})} tasks)", s2)
print('\n== per race ==')
for race in (50, 51, 52):
    for mv in (False, True):
        s2 = [r for r in rows if r['race'] == race and r['items'] >= 2 and r['limit'] and moved(r['items'], r['limit']) == mv]
        line(f"race {race} several, plan {'LIGHT' if mv else 'heavy'} ({len({r['task'] for r in s2})} tasks)", s2)

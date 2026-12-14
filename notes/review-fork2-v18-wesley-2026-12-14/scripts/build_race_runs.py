"""Per-run records of a harvested race, cached as one pickle per race (runs<race>.pkl).

The same reading as build_runs.py of the v17 review (fork_2's role-free reader, analysis/tools/g1_race_measures.py:
load, derive_finish, annotate; imported read-only, no bytecode), with the races given on the command line, so that
a race harvested later can be read too. Adds per run: the final cart size, the first finishing call, whether a
finishing call carried a store note; and per task: the shape (one item or several), the step limit and the known
held-back properties.

usage: python3 -I -B build_race_runs.py OUT_DIR RACE=RAW_DIR [RACE=RAW_DIR ...]
"""
import collections
import os
import pickle
import sys

sys.dont_write_bytecode = True
TOOLS = '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools'
sys.path.insert(0, TOOLS)
import g1_race_measures as G  # noqa: E402

H = ""
RACES = dict((int(a.split("=")[0]), a.split("=", 1)[1]) for a in sys.argv[2:])
out = sys.argv[1]
os.makedirs(out, exist_ok=True)

for race, sub in RACES.items():
    runs = G.load(H + sub)
    G.derive_finish(runs)
    by = G.annotate(runs)
    for r in runs:
        r['race'] = race
        ends = r['ends']
        first_end = ends[0][:2] if ends else None
        buys = [e for e in ends if e[2] == 'buy']
        last_buy = buys[-1][:2] if buys else None
        cart_before = [c for c in r['carts'] if last_buy is None or c[:2] < last_buy]
        r['final_cart'] = dict(cart_before[-1][2]) if cart_before else {}
        r['final_lines'] = len(r['final_cart'])
        r['first_end_step'] = first_end[0] + 1 if first_end else None
        r['end_note'] = any(e[3] for e in ends)
        r['first_end_note'] = bool(ends and ends[0][3])
        r['n_ends'] = len(ends)
        r['cart_writes'] = len(r['carts'])
    shape = {}
    for t, g in by.items():
        sizes = collections.Counter(r['final_lines'] for r in g if r['passed'] and r['term'] == 'placed_order' and r['final_lines'])
        src = 'passing'
        if not sizes:
            sizes = collections.Counter(r['final_lines'] for r in g if r['term'] == 'placed_order' and r['final_lines'])
            src = 'all orders'
        n = sizes.most_common(1)[0][0] if sizes else 0
        shape[t] = (n, src)
        for r in g:
            r['items'] = n
            r['shape'] = 'one' if n <= 1 else 'several'
            r['shape_src'] = src
            r['task_passers'] = sum(x['passed'] for x in g)
            r['task_runs'] = len(g)
            r['decline_correct'] = any(x['passed'] and x['term'] == 'declined' for x in g)
    pickle.dump(runs, open(os.path.join(out, f'runs{race}.pkl'), 'wb'))
    agents = sorted({r['agent'] for r in runs})
    print(f'race {race}: runs {len(runs)}, agents {len(agents)}, tasks {len(by)},'
          f" shapes {dict(collections.Counter('one' if shape[t][0] <= 1 else 'several' for t in by))},"
          f" decline-correct tasks {len({r['task'] for r in runs if r['decline_correct']})}")

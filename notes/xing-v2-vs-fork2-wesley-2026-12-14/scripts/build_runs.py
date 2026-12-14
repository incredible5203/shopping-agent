"""Per-run records of harvested race bodies, one pickle per race, for the XING v2 comparison.

Like ../review-fork2-v17-wesley-2026-12-13/scripts/build_runs.py, with two differences: a race may be read from
several harvest folders (the team's harvest and a per-agent harvest made for this study), and the run keeps each
question with its reply, the calls of every step and the listing ids of the final cart.

usage: python3 -I -B build_runs.py OUT_DIR RACE=RAW[,RAW...] [RACE=RAW...]
"""
import collections
import gzip
import json
import os
import pickle
import sys

sys.dont_write_bytecode = True
TOOLS = '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools'
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import readers  # noqa: E402,F401  (one more cart-write form)
import g1_race_measures as G  # noqa: E402

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
for spec in sys.argv[2:]:
    race, raws = spec.split('=', 1)
    race = int(race)
    runs, seen = [], set()
    for raw in raws.split(','):
        got = G.load(raw)
        for r in got:
            key = (r['agent'], r['task'], r['validator'])
            if key in seen:
                continue
            seen.add(key)
            runs.append(r)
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
    for t, g in by.items():
        sizes = collections.Counter(r['final_lines'] for r in g if r['passed'] and r['term'] == 'placed_order' and r['final_lines'])
        src = 'passing'
        if not sizes:
            sizes = collections.Counter(r['final_lines'] for r in g if r['term'] == 'placed_order' and r['final_lines'])
            src = 'all orders'
        n = sizes.most_common(1)[0][0] if sizes else 0
        for r in g:
            r['items'] = n
            r['shape'] = 'one' if n <= 1 else 'several'
            r['shape_src'] = src
            r['task_passers'] = sum(x['passed'] for x in g)
            r['task_runs'] = len(g)
            r['decline_correct'] = any(x['passed'] and x['term'] == 'declined' for x in g)
    pickle.dump(runs, open(os.path.join(out, f'runs{race}.pkl'), 'wb'))
    agents = collections.Counter(r['agent'] for r in runs)
    print(f'race {race}: runs {len(runs)}, agents {len(agents)}, tasks {len(by)}, worlds {sorted({r["world"][:8] for r in runs})},'
          f" one-item tasks {sum(1 for t, g in by.items() if g[0]['shape'] == 'one')},"
          f" agents short of 180 runs: {dict((a, n) for a, n in agents.items() if n != 180)}")

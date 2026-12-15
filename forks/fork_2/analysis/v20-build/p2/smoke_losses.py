"""The goals v19's smoke passed and v20's did not (P2): whether any v20 change acted in the episode (A, B, C events,
a `starved` entry, or a loop call F let through that v19 would have refused), and where the two traces first part.

Usage (from forks/fork_2):  python3 -I -B analysis/v20-build/p2/smoke_losses.py
"""
import glob
import json
import sys

sys.dont_write_bytecode = True
LINE = 0.04886
LOST = [('run80-f2v19-subject-replica', 'run82-f2v20-subject-replica', 't-6d9462687c'),
        ('run81-f2v19-basket4-subject', 'run83-f2v20-basket4-subject', 't-b47de9595e')]


def load(run, task):
    path = [p for p in glob.glob(f'eval/{run}/events/*.json') if task in p][0]
    ev = json.load(open(path))
    return [e for e in (ev if isinstance(ev, list) else ev.get('events', [])) if isinstance(e, dict)]


strip = lambda e: {k: v for k, v in e.items() if k != 'at'}
for old, new, task in LOST:
    x, y = load(old, task), load(new, task)
    acts = [e.get('kind') for e in y if e.get('kind') in ('end_counts_fixed', 'end_faults', 'proven_order', 'proven_order_held', 'gate_code_asks', 'starved')]
    let = sum(1 for e in y if e.get('kind') == 'loop_guess' and e['cost'] + e.get('full', 0) > LINE >= e['cost'] + e['f'])
    xs = [e for e in x if e.get('kind') != 'calls']
    ys = [e for e in y if e.get('kind') not in ('calls', 'loop_guess')]
    i = next((i for i, (p, q) in enumerate(zip(xs, ys)) if strip(p) != strip(q)), min(len(xs), len(ys)))
    print(f'== {task}: v20 change events {acts}; loop calls F let through {let}; first parting at event {i} ({xs[i].get("kind")})')
    print(f'   v19 {str(strip(xs[i]))[:240]}')
    print(f'   v20 {str(strip(ys[i]))[:240]}')

"""G1-1..G1-4 for every agent of a race, frozen and corrected definitions, plus the 'task's most' variant.
G1-1: runs leaving a message unused (a) fewer accepted messages than the task's most in the field [Kevin, checks_misc block 4];
      (b) fewer than the world's budget.
G1-2: property questions (frozen: failure_mechanisms.asked non-empty) summed over runs.
G1-3: property-free messages before the first cart write (count of messages, and runs).
G1-4: held-back heard per run (corrected and frozen classifier), summed over runs.
Usage: python3 -I -B measures.py PKL [PKL ...]"""
import sys, pickle, collections, os
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ann
for pkl in sys.argv[1:]:
    runs, by, budget = ann.annotate(pickle.load(open(pkl, 'rb')))
    most = {t: max(r['n'] for r in g) for t, g in by.items()}
    print('=====', os.path.basename(pkl), 'budgets', budget)
    agents = sorted({r['agent'] for r in runs})
    print(f"{'agent':22s} runs  G1-1a G1-1b  G1-2(q_frozen) q_loose  G1-3msgs runs  heard_c heard_f  passed  post_np")
    for a in agents:
        g = [r for r in runs if r['agent'] == a]
        print(f"{a:22s} {len(g):4d}  {sum(r['n'] < most[r['task']] for r in g):5d} {sum(r['n'] < r['budget'] for r in g):5d}  {sum(r['nq_f'] for r in g):14d} {sum(r['nq_l'] for r in g):7d}  {sum(len(r['pre_np']) for r in g):8d} {sum(bool(r['pre_np']) for r in g):4d}  {sum(r['hc'] for r in g):7d} {sum(r['hf'] for r in g):7d}  {sum(r['passed'] for r in g):6d}  {sum(len(r['post_np']) for r in g):6d}")

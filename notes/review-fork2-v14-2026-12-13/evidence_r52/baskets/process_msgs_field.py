"""For tasks where train or sasu_v8 sent a non-question message (process / explanation), how many field runs sent
one and how many of each group passed; plus the messages of the field's passers. Usage: process_msgs_field.py runs52.pkl TASK..."""
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import heldpairs as HP
runs, by, tasks = HP.runs, HP.by, HP.tasks
for t in sys.argv[2:]:
    g = by[t]
    w = [r for r in g if any(not HP.ordered_props(x[1]) or 'doug' in x[1].lower() or 'walk you through' in x[1].lower() or 'ingredient' in x[1].lower() for x in r['replies'])]
    wo = [r for r in g if r not in w]
    print(f"== {t} shape {tasks[t]['shape']}: runs sending a non-question/process message {len(w)} (passed {sum(r['passed'] for r in w)}); without {len(wo)} (passed {sum(r['passed'] for r in wo)})")
    for r in w:
        for x in r['replies']:
            if not HP.ordered_props(x[1]) or 'doug' in x[1].lower() or 'ingredient' in x[1].lower():
                print(f"   {r['agent'][:14]:14s} {'PASS' if r['passed'] else 'fail'} {x[1][:120]} -> {x[3]}: {x[2][:80]}")

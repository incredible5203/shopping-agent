"""Cart / message / end events with shopper notes (mid-episode changes) for given (task, agent, validator-prefix).
Usage: notes_seq.py runs52.pkl TASK:AGENT:VAL ..."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
D, runs, by, tasks = C.load(sys.argv[1])
for spec in sys.argv[2:]:
    t, a, v = spec.split(':')
    for r in by[t]:
        if r['agent'] != a or not r['validator'].startswith(v):
            continue
        print(f"== {t} {a} {v} {'PASS' if r['passed'] else 'fail'} {r['category']} accepted {sorted(tasks[t]['accepted'])[:6]}")
        for e in r['events']:
            if e[2] in ('cart', 'view', 'end', 'msg') or e[9]:
                print(f"   {e[0]} {e[1]} {e[2]} cart={e[5] if e[5] is not None else ''} refusal={e[10]} notes={[n[:110] for n in e[9]]}")

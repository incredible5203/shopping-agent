import sys; sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/cw/beh")
"""List one-item tasks with world notes where Curlew2 and sasu_v8 differ, with the note text, both agents' outcomes,
heard sets and post-note actions.
Usage: python3 -I -B evtasks.py RUNS.pkl"""
import collections, json
from common import *
from events import first_event
runs, by_task, vocab, spread, held, shape, accepted = prepare(sys.argv[1])
for t, g in sorted(by_task.items()):
    if shape[t] != 'one': continue
    C = [r for r in g if r['agent'] == 'Curlew2']; Sa = [r for r in g if r['agent'] == 'sasu_v8']
    if sum(r['passed'] for r in C) == sum(r['passed'] for r in Sa): continue
    if not any(first_event(r) for r in C + Sa): continue
    print('=' * 100); print(t, 'held', sorted(held[t]), 'C', sum(r['passed'] for r in C), 'S', sum(r['passed'] for r in Sa))
    for r in C + Sa:
        e = first_event(r)
        after = [x for x in r['calls'][e[0] + 1:]] if e else []
        acts = ' '.join(x[0] for x in after)
        print(f"  {r['agent']:8s} {r['category']:27s} heard={sorted(r['heard'])} order={sorted(r['order'])}")
        if e:
            print(f"      note on {e[3]} ({e[1]}): {' | '.join(e[2])[:200]}")
            print(f"      after: {acts[:200]}")

import sys; sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/cw/beh")
"""Dialogue-only view (questions, reply classes, heard, order, outcome) of the three agents on given tasks.
Usage: python3 -I -B dlg.py RUNS.pkl TASK [TASK ...]"""
from common import *
path, tasks = sys.argv[1], sys.argv[2:]
runs, by_task, vocab, spread, held, shape, accepted = prepare(path)
for t in tasks:
    print('=' * 110)
    print(t, shape[t], 'held', sorted(held[t]), 'accepted', sorted(accepted[t]), 'field pass', f"{sum(r['passed'] for r in by_task[t])}/{len(by_task[t])}")
    for a in AG:
        for r in by_task[t]:
            if r['agent'] != a: continue
            first_msg = next((i for i, c in enumerate(r['calls']) if c[0] == 'message'), None)
            ns = sum(1 for c in r['calls'][:first_msg] if c[0] == 'search') if first_msg is not None else None
            print(f"-- {a} [{r['validator'][:6]}] {r['category']} {r['termination']} steps={r['steps']} searches={r['roles'].get('search',0)} (before 1st msg {ns}) order={sorted(r['order'])} {'ACCEPTED' if r['order'] & accepted[t] else ''} heard={sorted(r['heard'])}")
            for (m, rep), k in zip(r['pairs'], r['classes']):
                print(f"     > {m[:200]}")
                print(f"       [{k}] {rep[:150]}")

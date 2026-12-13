import sys; sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/cw/beh")
"""First world note per run: kind (event_probe.kind_of) and pass rate, Curlew2 against sasu_v8, with task-paired counts.
Usage: python3 -I -B note_kind.py PKL ..."""
import collections
from common import prepare
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import event_probe as E
for path in sys.argv[1:]:
    runs, by_task, *_ = prepare(path)
    first = {}
    for r in runs:
        for c in r['calls'] or []:
            n = E.notes_of(c[3])
            if n:
                first[id(r)] = E.kind_of(n).split('+')[0]
                break
    print('==', path)
    for kind in ('price', 'stock', 'budget', 'requirement', 'other'):
        row = []
        for a in ('Curlew2', 'sasu_v8'):
            g = [r for r in runs if r['agent'] == a and first.get(id(r)) == kind]
            row.append(f"{a} {sum(r['passed'] for r in g)}/{len(g)} declined {sum(not r['placed'] for r in g)}")
        more = fewer = 0
        for t, g in by_task.items():
            A = [r for r in g if r['agent'] == 'Curlew2' and first.get(id(r)) == kind]
            B = [r for r in g if r['agent'] == 'sasu_v8' and first.get(id(r)) == kind]
            if A and B:
                x = sum(r['passed'] for r in A) / len(A) - sum(r['passed'] for r in B) / len(B)
                more += x > 0; fewer += x < 0
        print(f'  {kind:11s} ' + ' | '.join(row) + f' | tasks Curlew2 higher {more} lower {fewer}')

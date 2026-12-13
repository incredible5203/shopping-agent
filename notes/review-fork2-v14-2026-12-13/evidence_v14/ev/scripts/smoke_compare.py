"""Task-by-task: v12 (run64), v13 (run66), v14 as run (run68), v14 rerun (run70); baskets run65/67/69/71."""
import sys
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v14wf/ev/scripts')
import smoke_audit as S
for runs in ((64, 66, 68, 70), (65, 67, 69, 71)):
    tabs = {k: {r['task']: r for r in S.summary(k)} for k in runs}
    tasks = sorted(tabs[runs[1]])
    print('task'.ljust(60), *[f'run{k}'.ljust(16) for k in runs])
    for t in tasks:
        cells = []
        for k in runs:
            r = tabs[k].get(t)
            if not r:
                cells.append('-'.ljust(16)); continue
            c = r['cat'] if r['parts'] is None else f"{r['cat'][:4]}:{sum(p == 'correct' for p in r['parts'])}/4"
            c += f" cap{r['capped']}" if r['capped'] else ''
            cells.append(c.ljust(16))
        v13 = tabs[runs[1]][t]; v14 = tabs[runs[2]].get(t)
        flag = ''
        if v14 and v13['cat'] != v14['cat']:
            flag = '  <-- differs'
        print(t[:60].ljust(60), *cells, flag)
    print()

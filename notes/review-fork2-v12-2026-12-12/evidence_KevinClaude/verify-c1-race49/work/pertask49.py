import sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-race49/work')
import verify as V, stats as st
runs, by, shape, held = V.prep(49)
rows = []
for t, g in by.items():
    if shape[t] <= 1 or not held[t]:
        continue
    S = [r for r in g if V.width_class(r) == 'single']
    K = [r for r in g if V.width_class(r) == 'stacked']
    if S and K:
        ps, pk = st.mean(r['passed'] for r in S), st.mean(r['passed'] for r in K)
        src = sum(1 for r in S if V.first_width(r) >= 2)
        rows.append((ps - pk, t, len(S), sum(r['passed'] for r in S), len(K), sum(r['passed'] for r in K), src))
rows.sort(reverse=True)
for d, t, ns, ps, nk, pk, src in rows:
    if d != 0:
        print(f'{t}  single {ps}/{ns} (first-stacked in single: {src})  stacked {pk}/{nk}  diff {100*d:+.1f}')
print('zero-difference tasks:', sum(1 for r in rows if r[0] == 0), 'of', len(rows))
print('mean without the largest positive task:', round(100 * st.mean([r[0] for r in rows[1:]]), 1))
print('tasks with no pass in either group:', sum(1 for r in rows if r[3] == 0 and r[5] == 0))

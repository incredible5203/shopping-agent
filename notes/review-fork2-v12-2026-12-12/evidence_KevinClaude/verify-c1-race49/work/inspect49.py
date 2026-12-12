import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-race49/work')
import verify as V
import compose as C
runs, by, shape, held = V.prep(49)
for t, g in by.items():
    if shape[t] <= 1 or not held[t]:
        continue
    S = [r for r in g if V.width_class(r) == 'single']
    K = [r for r in g if V.width_class(r) == 'stacked']
    if not (S and K):
        continue
    for r in S:
        fw = V.first_width(r)
        paced = any(x[1] == 'pacing' for x in r['seq'])
        if fw >= 2 and not C.first_single_after_pacing(r):
            print('FIRST-STACKED NOT-PACED-BEFORE-SINGLE', r['agent'], t, 'pattern', C.pattern(r))
            for w, kind, props, m, reply in r['seq'][:3]:
                print(f'     [w={w} {kind}] Q: {m[:110]!r}\n        A: {reply[:140]!r}')
        if fw == 1 and paced:
            idx = [i for i, x in enumerate(r['seq']) if x[1] == 'pacing']
            print('FIRST-SINGLE PACED', r['agent'], t, 'pattern', C.pattern(r))
            for i in idx[:1]:
                w, kind, props, m, reply = r['seq'][i]
                print(f'     [msg {i+1} w={w} {kind}] Q: {m[:110]!r}\n        A: {reply[:140]!r}')

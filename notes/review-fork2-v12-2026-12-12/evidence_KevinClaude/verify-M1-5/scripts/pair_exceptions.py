import pickle, collections
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-5/cache'
def shape_of(g):
    c = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
    return c.most_common(1)[0][0] if c else 0
race = 51
runs = pickle.load(open(f'{C}/cls{race}_s5.pkl', 'rb'))
by = collections.defaultdict(list)
for r in runs: by[r['task']].append(r)
for t, g in by.items():
    if shape_of(g) <= 1: continue
    cnt = collections.Counter(pc for r in g for pc in {(p, c) for p, c in r['req'] if c})
    K = {pc for pc, n in cnt.items() if n >= 2}
    if not K: continue
    for r in g:
        got = {(p, c) for p, c in r['req']}
        nocat = {p for p, c in r['req'] if c is None}
        miss = [pc for pc in K if not (pc in got or pc[0] in nocat)]
        if miss and r['passed']:
            print(t, r['agent'], 'known', dict(cnt.most_common()), '\n    missing', miss, '\n    got', got)

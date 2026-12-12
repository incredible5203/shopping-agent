"""Robustness: (category, property) points instead of properties. Known pair = (prop, cat) with a category, stated in
>= 2 runs; a run hears it if it got (prop, cat) or (prop, no category)."""
import pickle, collections
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-5/cache'
def shape_of(g):
    c = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
    return c.most_common(1)[0][0] if c else 0
for race in (49, 50, 51):
    runs = pickle.load(open(f'{C}/cls{race}_s5.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in runs: by[r['task']].append(r)
    W = collections.defaultdict(lambda: [0, 0]); tw = tn = 0; multi = 0
    for t, g in by.items():
        if shape_of(g) <= 1: continue
        cnt = collections.Counter(pc for r in g for pc in {(p, c) for p, c in r['req'] if c})
        K = {pc for pc, n in cnt.items() if n >= 2}
        if not K: continue
        multi += len({c for p, c in K}) > 1
        allr = []
        for r in g:
            got = {(p, c) for p, c in r['req']}
            nocat = {p for p, c in r['req'] if c is None}
            h = sum(1 for p, c in K if (p, c) in got or p in nocat)
            k = 'all' if h == len(K) else ('none' if h == 0 else 'some')
            W[k][0] += 1; W[k][1] += r['passed']
            if k == 'all': allr.append(r)
        if allr:
            tw += 1; tn += not any(r['passed'] for r in allr)
    print(f'race {race} pairs: none {W["none"][1]}/{W["none"][0]}, some {W["some"][1]}/{W["some"][0]}, all {W["all"][1]}/{W["all"][0]} '
          f'({W["all"][1] / W["all"][0]:.1%}); tasks with a heard-all run {tw}, none passed {tn}; tasks whose known pairs span 2+ items {multi}')

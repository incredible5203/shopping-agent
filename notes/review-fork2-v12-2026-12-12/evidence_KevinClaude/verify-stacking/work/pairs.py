import pickle, collections, sys
sys.path.insert(0, '.')
from firstq import compare, show, prep
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/'
for race in (49, 50, 51):
    runs, S, by, reqtask = prep(race)
    theirs = pickle.load(open(f'{W}race{race}.pkl', 'rb'))
    sev = [t for t in by if S[t] > 1]
    held = [t for t in sev if theirs['held'].get(t)]
    fs = collections.defaultdict(lambda: [0, 0])
    for r in runs:
        if S[r['task']] > 1 and r['fw']:
            fs[r['agent']][0] += 1; fs[r['agent']][1] += r['fw'] == 1
    single = sorted(a for a, (n, k) in fs.items() if k / n >= 0.95)
    fam = {a for a, (n, k) in fs.items() if k / n <= 0.05}
    print(f'== race {race}: single-first agents {single}; adaptive family {len(fam)}; mixed {sorted(set(fs) - fam - set(single))}')
    for b in single:
        if b == 'cruz': continue
        for tn, ts in (('held', held), ('all several', sev)):
            show(f'family vs {b} ({tn})', compare(by, ts, lambda r: r['agent'] in fam, lambda r, b=b: r['agent'] == b))

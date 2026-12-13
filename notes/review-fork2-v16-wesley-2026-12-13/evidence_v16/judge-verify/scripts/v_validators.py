import sys, pickle, collections
sys.dont_write_bytecode = True
for race in (50, 51, 52):
    runs = pickle.load(open(f'/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge-verify/cache/r{race}.pkl', 'rb'))
    v = collections.defaultdict(collections.Counter)
    for r in runs: v[r['agent']][r['val']] += 1
    print(f'== race {race}')
    for a in sorted(v, key=str.lower): print(f'   {a:22s} {dict(v[a])}')

"""Independent cache of races 49-51 via the repo loader (field_divergence.load); keeps only what this check needs."""
import pickle, sys, time
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import field_divergence as FD
RAWS = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
        51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
OUT = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-7/cache'
for race, raw in RAWS.items():
    t = time.time()
    runs = FD.load(raw)
    slim = [{'agent': r['agent'], 'task': r['task'], 'validator': r['validator'], 'passed': r['passed'], 'placed': r['placed'],
             'norder': len(r['order']), 'pairs': r['pairs'], 'category': r['category']} for r in runs]
    pickle.dump(slim, open(f'{OUT}/r{race}.pkl', 'wb'))
    print(race, len(slim), f'{time.time() - t:.0f}s', flush=True)

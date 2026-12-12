"""Independent load of the three race harvests via the repo's field_divergence loader (read-only).
Keeps per run: agent, task, validator, passed, placed, order size, pairs (message, reply). Pickled to my cache."""
import pickle, sys, time
TOOLS = '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools'
sys.path.insert(0, TOOLS)
import field_divergence as FD  # noqa
RAWS = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
        51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
OUT = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-4/cache'
for race in [int(a) for a in sys.argv[1:]] or RAWS:
    t = time.time()
    runs = FD.load(RAWS[race])
    slim = [{'agent': r['agent'], 'task': r['task'], 'validator': r['validator'], 'passed': r['passed'],
             'placed': r['placed'], 'order': r['order'], 'pairs': r['pairs'], 'category': r['category']} for r in runs]
    pickle.dump(slim, open(f'{OUT}/runs{race}.pkl', 'wb'))
    print(race, len(slim), f'{time.time() - t:.0f}s', flush=True)

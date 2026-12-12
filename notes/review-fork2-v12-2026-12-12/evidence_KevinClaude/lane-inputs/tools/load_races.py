# Load races 50 and 51 with the repository's own read-only loader (field_divergence.load) and cache them.
# Nothing downloaded is executed: the harvest is JSON read with json/gzip.
import sys, pickle, time
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import field_divergence as FD
RAWS = {'r49': '/work/_tensor/oro/harvest/race49-2026-12-10/raw',
        'r50': '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
        'r51': '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
for name in sys.argv[1:]:
    t = time.time()
    runs = FD.load(RAWS[name])
    for r in runs:
        r['seen'] = len(r['seen']); r['opened'] = sorted(r['opened']); r['carted'] = sorted(r['carted']); r['order'] = sorted(r['order'])
    pickle.dump(runs, open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/cache/{name}.pkl', 'wb'))
    print(name, len(runs), round(time.time() - t, 1), 's')

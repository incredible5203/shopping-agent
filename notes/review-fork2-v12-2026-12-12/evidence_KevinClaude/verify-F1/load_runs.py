import sys, pickle, time
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import field_divergence as FD
raw, out = sys.argv[1], sys.argv[2]
t = time.time()
runs = FD.load(raw)
for r in runs:
    r['seen'] = r['opened'] = r['carted'] = None
pickle.dump(runs, open(out, 'wb'))
print(raw, len(runs), f'{time.time()-t:.0f}s')

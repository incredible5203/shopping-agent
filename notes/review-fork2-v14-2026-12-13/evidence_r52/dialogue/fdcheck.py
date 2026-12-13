import sys, pickle, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import field_divergence as FD
raw='/work/_tensor/oro/harvest/race52-2026-12-13/raw2'
fd = FD.load(raw)
runs = pickle.load(open('r52.pkl','rb'))
assert len(fd)==len(runs)
bad=0
for a,b in zip(fd,runs):
    if a['task']!=b['task'] or a['agent']!=b['agent']: bad+=1
    b['order']=sorted(a['order']); b['placed']=a['placed']
print('mismatch',bad)
pickle.dump(runs, open('r52o.pkl','wb'))
c=collections.Counter((r['world'][:6], len(r['order'])) for r in runs if r['passed'])
print(sorted(c.items()))

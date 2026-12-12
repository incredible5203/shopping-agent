import sys; sys.dont_write_bytecode=True
import os, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reveals as R
race=int(sys.argv[1])
voc=pickle.load(open(f'voc{race}.pkl','rb'))
rep,rtask,gen=pickle.load(open(f'replies{race}.pkl','rb'))
rows=[(t,r)+R.mask(r,voc[t]) for r in rep if r not in gen for t in rtask[r]]
ind=R.induce([x[2] for x in rows if x[2]])
tm=collections.Counter(ind[x[2]][0:3:2] for x in rows if x[2] in ind)
for k,v in sorted(tm.items(), key=lambda kv:-kv[1]):
    if v<5: print(v, repr(k[0]), '<V>', repr(k[1]))

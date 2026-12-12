import sys; sys.dont_write_bytecode=True
import os, pickle, collections, json, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E, reveals as R
race=int(sys.argv[1])
eps=pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/rc3-data/eps{race}.pkl','rb'))
ver=E.Version('v11')
voc=R.task_vocab(ver, eps)
pickle.dump(voc,open(f'voc{race}.pkl','wb'))
rep,rtask,gen=pickle.load(open(f'replies{race}.pkl','rb'))
rows=[]
for r,n in rep.items():
    if r in gen: continue
    for t in rtask[r]:
        m,p,item=R.mask(r, voc[t])
        rows.append((t,r,m,p,item))
ind=R.induce([x[2] for x in rows if x[2]])
tmpl=collections.Counter()
res=[]
for t,r,m,p,item in rows:
    if not m: res.append((t,r,None,None,None,None)); continue
    pre,val,suf=ind.get(m,(None,None,None))
    tmpl[(pre,suf)]+=1
    res.append((t,r,p,item,val,(pre,suf)))
pickle.dump(res,open(f'reveal_rows{race}.pkl','wb'))
print('rows',len(rows),'no prop',sum(1 for x in res if x[2] is None),'templates',len(tmpl))
for k,v in tmpl.most_common(): print(v,repr(k[0]),'<V>',repr(k[1]))

import sys; sys.path.insert(0,"/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify")
from vcommon import *
import re
D,R,by,T,info=load()
def key(t): return re.sub(r'\s+',' ',str(t).strip().lower())
sp=collections.defaultdict(set); cnt=collections.Counter()
for r in R:
    for s,m,rep,nt in r['msgs']:
        sp[key(rep)].add(r['task']); cnt[key(rep)]+=1
gen=[(k,len(v),cnt[k]) for k,v in sp.items() if len(v)>=5]
print('distinct replies',len(sp),'generic(>=5 tasks)',len(gen),'generic uses',sum(c for _,_,c in gen),'all uses',sum(cnt.values()))
for k,n,c in sorted(gen,key=lambda x:-x[2]): print(c,n,'|',k)

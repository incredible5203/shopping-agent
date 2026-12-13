import sys; sys.path.insert(0,"/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify")
from vcommon import *
import re, random
D,R,by,T,info=load()
def key(t): return re.sub(r'\s+',' ',str(t).strip().lower())
sp=collections.defaultdict(set)
for r in R:
    for s,m,rep,nt in r['msgs']: sp[key(rep)].add(r['task'])
ng=collections.Counter()
for r in R:
    for s,m,rep,nt in r['msgs']:
        if len(sp[key(rep)])<5: ng[(r['family'][:6],key(rep))]+=1
print(len(ng))
random.seed(1)
items=list(ng.items()); random.shuffle(items)
for (f,k),c in items[:70]: print(f,c,'|',k[:220])
# also: nongeneric spread distribution
print(collections.Counter(len(sp[k]) for (f,k) in ng))

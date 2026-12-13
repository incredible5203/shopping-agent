import sys; sys.path.insert(0,"/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify")
from vcommon import *
import re
D,R,by,T,info=load()
PH=re.compile(r"nothing short of|nothing but|no less than|no more than|only|must|at least|at most|firm|pinned|settled|exactly",re.I)
c=collections.Counter(); ex=collections.defaultdict(list)
for r in R:
    for s,tl,a,ids in r['srch']:
        q=' '.join(str(v) for v in a.values() if isinstance(v,str))
        m=PH.search(q)
        if m:
            c[(r['agent'],m.group(0).lower())]+=1
            ex[r['agent']].append((r['task'],r['val'],s,q[:80]))
for ag in ('train','sasu_v8','Curlew2'):
    print(ag,{k[1]:v for k,v in c.items() if k[0]==ag})
    runs=sorted({(t,v) for t,v,s,q in ex[ag]})
    print('   runs',len(runs),ex[ag][:12])
print('field agents with "nothing short of" in a query:',sorted({k[0] for k in c if k[1]=='nothing short of'}))

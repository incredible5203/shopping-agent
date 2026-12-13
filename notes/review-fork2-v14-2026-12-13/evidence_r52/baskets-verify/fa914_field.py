import sys; sys.path.insert(0,"/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify")
from vcommon import *
import re
D,R,by,T,info=load()
Q=re.compile(r"\b(what|which)\b.*\b(would you like|do you want|prefer|should)\b",re.I)
t='t-fa91401549'
c=collections.Counter()
for r in by[t]:
    nonq=[m for s,m,rep,nt in r['msgs'] if not Q.search(m)]
    expl=[m for m in nonq if re.search(r'walk you through|i chose|choice|chose|explain|because',m,re.I)]
    c[(bool(nonq),r['passed'])]+=1
    if nonq: print(r['agent'],r['val'],r['passed'],len(r['msgs']),[m[:120] for m in nonq])
print('non-question msg sent, passed -> runs',dict(c))
# t-b09edfb4aa train re-ask
for r in by['t-b09edfb4aa']:
    if r['agent'] in ('train','sasu_v8'):
        print('==',r['agent'],r['val'],r['passed'],T['t-b09edfb4aa']['shape'])
        for s,m,rep,nt in r['msgs']: print('   ',s,m[:110],'->',rep[:80])

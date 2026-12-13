"""Compare fork_2 shopper_replies.py classes with the hand-labelled race-52 pools (vhear.py) over all field replies."""
import sys; sys.dont_write_bytecode=True
sys.path.insert(0,"/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify")
sys.path.insert(1,'/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import shopper_replies as S
from vhear import *
D,R,by,T,info,held=build()
spread=S.reply_spread([{'task':r['task'],'pairs':[(x['msg'],x['rep']) for x in r['rep']]} for r in R])
cm=collections.Counter()
for r in R:
    for x in r['rep']:
        if x['cls']=='error': continue
        k,_=S.reply_class(x['rep'],spread,[])
        cm[(x['cls'],k)]+=1
for k,v in sorted(cm.items(),key=lambda z:-z[1]): print(v,k)
tot=collections.Counter(); 
for (a,b),v in cm.items(): tot[a]+=v
print('hand pacing replies',tot['pacing'],'of which fork_2 classifier calls pacing',cm[('pacing','pacing')])

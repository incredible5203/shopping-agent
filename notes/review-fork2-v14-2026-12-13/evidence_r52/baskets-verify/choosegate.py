"""Choose-gate signature: a shopper message at the step right before the run's first cart write (the fork's
gate('choose') runs inside set_cart/run_cart/call_reply when the cart is empty, so its message lands just before the write)."""
import sys; sys.path.insert(0,"/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify")
from vcommon import *
import math
D,R,by,T,info=load()
lim={t:max(len(r['msgs']) for r in g) for t,g in by.items()}
def sig(r):
    w=[s for s,k,c,a in r['seq'] if k in ('w','err')]
    if not w: return None
    m=[x for x in r['msgs'] if x[0]==w[0]-1]
    return m[0] if m else None
tab=collections.Counter(); rows=[]
for ag in ('train','sasu_v8','Curlew2'):
    for r in R:
        if r['agent']!=ag: continue
        x=sig(r)
        if x:
            tab[ag]+=1
            if ag in('train','sasu_v8'): rows.append((ag,r['task'],r['family'][:6],r['val'],'sh',T[r['task']]['shape'],'pass',int(r['passed']),'field',T[r['task']]['npass'],'msgs',len(r['msgs']),'/',lim[r['task']],'step',x[0],x[1][:110],'->',x[2][:60]))
print('runs with a message right before the first cart write:',dict(tab))
for x in rows: print(' ',*x)
# paired by task on tasks where train has the signature
tasks=sorted({x[1] for x in rows if x[0]=='train'})
tp=sp=0
for t in tasks:
    g=by[t]; a=sum(r['passed'] for r in g if r['agent']=='train'); b=sum(r['passed'] for r in g if r['agent']=='sasu_v8')
    tp+=a; sp+=b; print('  task',t,T[t]['family'][:6],'train',a,'sasu',b,'field',T[t]['npass'])
print('tasks',len(tasks),'passes train',tp,'sasu',sp)

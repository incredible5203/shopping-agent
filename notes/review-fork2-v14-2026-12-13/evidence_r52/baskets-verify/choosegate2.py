"""Fork-only choose gate signature in race 52: a message naming no attribute key of the task's item categories (property-free),
sent before the first cart write. Train vs sasu_v8 vs Curlew2, and paired passes on those tasks."""
import sys; sys.path.insert(0,"/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify")
from vhear import *
D,R,by,T,info,held=build()
PQ=re.compile(r"^\s*(?:sorry[^?]*?[.?]\s*)?(?:what|which) [a-z0-9 ,&/'-]+? (?:would you like|do you want|should)\b",re.I)
rows=collections.defaultdict(list)
for r in R:
    if r['agent'] not in ('train','sasu_v8','Curlew2'): continue
    w=[s for s,k,c,a in r['seq'] if k in ('w','err')]
    first=w[0] if w else 10**6
    for x in r['rep']:
        if x['step']<first and not PQ.search(x['msg']) and not x['rep'].startswith('ERROR'):
            rows[r['agent']].append((r['task'],r['family'][:6],r['val'],int(r['passed']),x['step'],first,x['msg'][:100],'->',x['cls']))
for ag in rows:
    print(ag,'property-free pre-cart messages',len(rows[ag]),'runs',len({(a,c) for a,b,c,*_ in rows[ag]}))
    for x in rows[ag]: print('   ',*x)
tasks=sorted({x[0] for x in rows['train']})
tp=sp=0
for t in tasks:
    a=sum(r['passed'] for r in by[t] if r['agent']=='train'); b=sum(r['passed'] for r in by[t] if r['agent']=='sasu_v8'); tp+=a; sp+=b
    print('  ',t,T[t]['family'][:6],'field',T[t]['npass'],'train',a,'sasu',b)
print('train-signature tasks',len(tasks),'passes train',tp,'sasu',sp)

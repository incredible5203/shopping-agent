import sys; sys.path.insert(0,"/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify")
from vhear import *
D,R,by,T,info,held=build()
for t in sorted(T):
    if T[t]['shape']!=1 or not T[t]['family'].startswith('w-8e8a'): continue
    if not any(r['passed'] for r in by[t] if r['agent']=='sasu_v8'): continue
    for r in by[t]:
        if r['agent']!='train' or r['passed']: continue
        acc=T[t]['acc']
        print('==',t,r['val'],r['cat'],'field',T[t]['npass'],'held',sorted(held[t]),'heard',sorted(r['heard']),'notes',[(s,n[:70]) for s,tl,n in r['notes']])
        for x in r['rep']: print('     msg',x['step'],x['msg'][:80],'->',x['cls'],x['rep'][:60])
        print('     carts',[(s,{p:('A' if p in acc else '-') for p in c}) for s,k,c,a in r['seq']])
        print('     sasu',[(x['val'],x['passed']) for x in by[t] if x['agent']=='sasu_v8'])

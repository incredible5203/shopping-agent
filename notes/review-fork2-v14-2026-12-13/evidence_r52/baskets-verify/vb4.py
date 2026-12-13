import sys; sys.path.insert(0,"/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify")
from vhear import *
D,R,by,T,info,held=build()
for t in ('t-2cd7980d57','t-ad22e006f7'):
    acc=T[t]['acc']
    print(t,'shape',T[t]['shape'],'field',T[t]['npass'],'held',sorted(held[t]),'acc',[(p,cat_of(info,T[t]['family'],p)) for p in sorted(acc)])
    for r in by[t]:
        if r['agent'] not in ('train','sasu_v8'): continue
        opened=set(); seen=set()
        for s,tl,ids,got in r['opens']: opened|=set(got)
        for s,tl,a,ids in r['srch']: seen|=set(ids)
        print(' ==',r['agent'],r['val'],r['passed'],r['cat'],'heard',sorted(r['heard']))
        for x in r['rep']: print('     msg',x['step'],x['msg'][:90],'->',x['cls'],x['rep'][:70])
        print('     final',{p:(cat_of(info,r['family'],p),'A' if p in acc else '-') for p in r['final']})
        print('     accepted seen',sorted(acc&seen),'opened',sorted(acc&opened))

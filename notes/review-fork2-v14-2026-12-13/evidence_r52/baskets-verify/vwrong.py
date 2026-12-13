import sys; sys.path.insert(0,"/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify")
from vhear import *
D,R,by,T,info,held=build()
for ag in ('train','sasu_v8'):
    c=collections.Counter(); det=[]
    for r in R:
        if r['agent']!=ag or r['passed'] or not r['family'].startswith('w-8e8a') or T[r['task']]['shape']<2: continue
        t=T[r['task']]; acc=t['acc']
        acc_cats={cat_of(info,r['family'],p) for p in acc}
        heard_cats={c0 for c0,p in r['heard'] if (c0,p) in held[r['task']]}
        held_cats={c0 for c0,p in held[r['task']]}
        for p in r['final']:
            if p in acc: continue
            ct=cat_of(info,r['family'],p)
            c['wrong lines']+=1
            if ct in heard_cats: c['item held pair heard']+=1; det.append((r['task'],r['val'],ct,p))
            elif ct in held_cats: c['item has held pair, unheard']+=1
            else: c['item has no held pair']+=1
            if ct not in acc_cats: c['line category not a task item']+=1
        c['runs']+=1
    print(ag,dict(c),det)

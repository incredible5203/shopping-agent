import sys; sys.path.insert(0,"/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify")
from vcommon import *
D,R,by,T,info=load()
def price(fam,p):
    d=info.get((fam,p),{})
    for k in ('item_amount','price','fee'):
        try: return float(d[k])
        except Exception: pass
for ag in ('train','sasu_v8','Curlew2'):
    n=0; ex=[]
    for r in R:
        if r['agent']!=ag: continue
        w=[(s,c) for s,k,c,a in r['seq'] if k=='w']
        for (s0,c0),(s1,c1) in zip(w,w[1:]):
            if s1!=s0+1: continue
            rem=set(c0)-set(c1); add=set(c1)-set(c0)
            for p in rem:
                for q in add:
                    if cat_of(info,r['family'],p)==cat_of(info,r['family'],q) and price(r['family'],q) is not None and price(r['family'],p) is not None and price(r['family'],q)<price(r['family'],p):
                        n+=1; ex.append((r['task'],r['family'][:6],r['val'],s1,p,price(r['family'],p),'->',q,price(r['family'],q),'pass',int(r['passed'])))
    print(ag,'same-item cheaper replacement on the next step after a cart write:',n)
    for x in ex: print('   ',*x)

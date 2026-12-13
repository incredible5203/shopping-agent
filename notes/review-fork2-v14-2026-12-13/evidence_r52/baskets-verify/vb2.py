import sys; sys.path.insert(0,"/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify")
from vhear import *
from math import comb
def sp(a,b):
    n=a+b;k=min(a,b); return min(1,2*sum(comb(n,i) for i in range(k+1))/2**n) if n else 1
D,R,by,T,info,held=build()
def cat(r,p): return cat_of(info,r['family'],p)
sev=lambda t:T[t]['shape']>1
# B2: train failed several-item runs on tasks sasu passed
rows=[]
for t in sorted(T):
    if not sev(t): continue
    if not any(r['passed'] for r in by[t] if r['agent']=='sasu_v8'): continue
    for r in by[t]:
        if r['agent']!='train' or r['passed']: continue
        miss=sorted(held[t]-r['heard']); fin=r['final']; acc=T[t]['acc']
        lines=[(cat(r,p),p in acc) for p in fin]
        rows.append((t,r['family'][:6],r['val'],r['cat'],r['term'],'shape',T[t]['shape'],'final',len(fin),'acc lines',sum(a for _,a in lines),'unheard',miss))
print('train failed several-item runs on tasks sasu passed:',len(rows))
for x in rows: print('  ',*x)
# paired sign tests
def paired(fam,shape_test,val=None):
    a=b=0
    for t in T:
        if not shape_test(t) or (fam and not T[t]['family'].startswith(fam)): continue
        if val:
            tr=[r['passed'] for r in by[t] if r['agent']=='train' and r['val']==val]; sv=[r['passed'] for r in by[t] if r['agent']=='sasu_v8' and r['val']==val]
            if tr and sv:
                a+= tr[0] and not sv[0]; b+= sv[0] and not tr[0]
        else:
            tp=sum(r['passed'] for r in by[t] if r['agent']=='train'); spp=sum(r['passed'] for r in by[t] if r['agent']=='sasu_v8')
            a+=tp>spp; b+=spp>tp
    return a,b,round(sp(a,b),3)
for nm,st in (('several',lambda t:T[t]['shape']>1),('one',lambda t:T[t]['shape']==1),('all',lambda t:True)):
    for fam in ('w-8e8a','w-0a1d','w-b8a5',None):
        print(nm,fam or 'all','5FRa6j only-train/only-sasu',paired(fam,st,'5FRa6j'),' task totals ahead/behind',paired(fam,st))

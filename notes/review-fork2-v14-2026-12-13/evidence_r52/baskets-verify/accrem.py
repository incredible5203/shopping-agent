import sys; sys.path.insert(0,"/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify")
from vcommon import *
D,R,by,T,info=load()
def cat(r,p): return cat_of(info,r['family'],p) or '?'
for r in R:
    if r['agent'] not in ('train','sasu_v8','Curlew2'): continue
    t=T[r['task']]
    if t['shape']<2: continue
    acc=t['acc']; prev={}
    writes=[x for x in r['seq'] if x[1]=='w']
    ev=[]
    for s,k,c,a in writes:
        rem=set(prev)-set(c); add=set(c)-set(prev)
        for p in rem:
            if p in acc and not any(cat(r,q)==cat(r,p) for q in add): ev.append((s,p,cat(r,p)))
        prev=c
    if ev:
        print(r['agent'],r['task'],r['family'][:6],r['val'],'passed',r['passed'],r['cat'],'shape',t['shape'],'removed-accepted',ev)
        fin=r['final']
        print('    final',{p:(cat(r,p),p in acc) for p in fin})
        for s,k,c,a in writes: print('      w',s,{p:(cat(r,p)[:14],'A' if p in acc else '-') for p in c})

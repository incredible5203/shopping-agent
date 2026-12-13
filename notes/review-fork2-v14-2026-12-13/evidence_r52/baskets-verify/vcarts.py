import sys; sys.path.insert(0,"/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify")
from vcommon import *
D,R,by,T,info=load()
def cat(r,p): return cat_of(info,r['family'],p) or '?'
A=['train','sasu_v8','Curlew2']
stats=collections.defaultdict(collections.Counter)
churn=collections.defaultdict(list)
for r in R:
    if r['agent'] not in A: continue
    t=T[r['task']]
    if t['shape']<2: continue
    acc=t['acc']; prev={}; k=(r['agent'],r['family'][:6]); kall=(r['agent'],'all')
    lost_acc=[]  # accepted pids removed and replaced by non-accepted same cat
    writes=[x for x in r['seq'] if x[1]=='w']
    for i,(s,kind,c,args) in enumerate(writes):
        for kk in (k,kall):
            stats[kk]['writes']+=1
            if i>0 and len(c)<len(prev): stats[kk]['shrink']+=1
            if i>0 and writes[i-1][0]==s-1: stats[kk]['b2b']+=1
        rem=set(prev)-set(c); add=set(c)-set(prev)
        for p in rem:
            for q in add:
                if cat(r,p)==cat(r,q):
                    for kk in (k,kall):
                        stats[kk]['swap']+=1
                        if p in acc and q not in acc: stats[kk]['acc->non']+=1
                        if p not in acc and q in acc: stats[kk]['non->acc']+=1
                    if p in acc and q not in acc: lost_acc.append((s,p,q))
        for p in rem:
            if p in acc and not any(cat(r,q)==cat(r,p) for q in add):
                for kk in (k,kall): stats[kk]['acc_removed_noreplace']+=1
        prev=c
    for kk in (k,kall): stats[kk]['runs']+=1; stats[kk]['pass']+=r['passed']
    # ever had accepted pid that is absent in final, same cat item in final not accepted
    fin=r['final']
    ever=set().union(*[set(x[2]) for x in writes]) if writes else set()
    churned=[p for p in ever&acc if p not in fin and any(cat(r,q)==cat(r,p) and q not in acc for q in fin)]
    if churned and not r['passed']: churn[r['agent']].append((r['task'],r['family'][:6],r['val'],churned,lost_acc,r['cat']))
for k in sorted(stats): print(k,dict(stats[k]))
for a in A:
    print(a,'failed runs with accepted line later replaced by non-accepted same item:',len(churn[a]))
    for x in churn[a]: print('   ',x)

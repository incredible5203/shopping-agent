import sys; sys.path.insert(0,"/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify")
from vcommon import *
import math,re
D,R,by,T,info=load()
lim={t:max(len(r['msgs']) for r in g) for t,g in by.items()}
Q=re.compile(r"\b(what|which)\b.*\b(would you like|do you want|prefer|should)\b|\bany (preference|particular)\b|\bdo you have a preference\b",re.I)
def kinds(r):
    w=[s for s,k,c,a in r['seq'] if k=='w']
    first=w[0] if w else 10**6; last=w[-1] if w else 10**6
    pre=sum(1 for s,m,rep,nt in r['msgs'] if s<first); post=sum(1 for s,m,rep,nt in r['msgs'] if s>last)
    nq=sum(1 for s,m,rep,nt in r['msgs'] if Q.search(m))
    return pre,post,nq
tab=collections.defaultdict(collections.Counter)
for r in R:
    if r['agent'] not in ('train','sasu_v8','Curlew2'): continue
    pre,post,nq=kinds(r)
    for k in [(r['agent'],'all'),(r['agent'],r['family'][:6])]:
        c=tab[k]; c['runs']+=1; c['msgs']+=len(r['msgs']); c['pre-cart msgs']+=pre; c['post-last-cart msgs']+=post; c['runs with post msg']+=post>0
        c['property questions']+=nq; c['non-question msgs']+=len(r['msgs'])-nq; c['runs with non-question']+=(len(r['msgs'])-nq)>0
for k in sorted(tab): print(k,dict(tab[k]))
# paired: per task, mean pre-cart messages train vs sasu
a=b=0
for t,g in by.items():
    tr=[kinds(r)[0] for r in g if r['agent']=='train']; sv=[kinds(r)[0] for r in g if r['agent']=='sasu_v8']
    if sum(tr)>sum(sv): a+=1
    elif sum(sv)>sum(tr): b+=1
n=a+b; k=min(a,b)
print('tasks where train sent more pre-cart msgs',a,'fewer',b,'sign p',round(min(1,2*sum(math.comb(n,i) for i in range(k+1))/2**n),3))
a=b=0
for t,g in by.items():
    tr=[kinds(r)[2] for r in g if r['agent']=='train']; sv=[kinds(r)[2] for r in g if r['agent']=='sasu_v8']
    if sum(tr)>sum(sv): a+=1
    elif sum(sv)>sum(tr): b+=1
n=a+b; k=min(a,b)
print('tasks where train sent more property questions',a,'fewer',b,'sign p',round(min(1,2*sum(math.comb(n,i) for i in range(k+1))/2**n),3))

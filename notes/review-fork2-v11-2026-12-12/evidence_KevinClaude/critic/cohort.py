import pickle,collections,math
d=pickle.load(open('../rc4-alt/r50.pkl','rb')); recs=d['recs']; items=d['items']
P=collections.defaultdict(lambda: collections.defaultdict(int))
for r in recs: P[r['agent']][r['task']]+=r['passed']
coh=['sasu_v8','ORO8','WinWinWin','Tidewater']
def binom2(k,n):
    from math import comb
    p=sum(comb(n,i) for i in range(0,min(k,n-k)+1))/2**n*2
    return min(1,p)
for band,cond in [('multi',lambda n:n>=2),('single',lambda n:n==1)]:
    ts=[t for t in items if cond(items[t])]
    for who in ['train','Star','MINATO']:
        better=worse=0; diff=0.0
        for t in ts:
            m=sum(P[a][t] for a in coh)/len(coh)
            dlt=P[who][t]-m; diff+=dlt
            if dlt>0: better+=1
            elif dlt<0: worse+=1
        print(band,who,'vs cohort mean: tasks better',better,'worse',worse,'sum diff %.2f'%diff,'sign p %.3f'%binom2(better,better+worse))
    print(band,'cohort totals',{a:sum(P[a][t] for t in ts) for a in coh+['train','Star']})
# run concordance
for a in coh+['train']:
    rs=[r for r in recs if r['agent']==a]
    byt=collections.defaultdict(list)
    for r in rs: byt[r['task']].append(r['passed'])
    print(a,'tasks with same outcome both runs',sum(1 for v in byt.values() if len(v)==2 and v[0]==v[1]),'/',len(byt))

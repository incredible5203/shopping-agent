import pickle,collections,math
def sign_p(a,b):
    n=a+b; k=min(a,b)
    return min(1.0,2*sum(math.comb(n,i) for i in range(k+1))/2**n) if n else 1.0
for f in ['m_race50.pkl','m_race51.pkl','m_race52.pkl']:
    R=pickle.load(open(f,'rb'))
    by=collections.defaultdict(list)
    for r in R: by[r['task']].append(r)
    lim={t:max(len(r['msgs']) for r in g) for t,g in by.items()}
    # validate with budget errors
    bad=[(r['task'],len(r['msgs']),lim[r['task']]) for r in R if r['budget_err'] and len(r['msgs'])!=lim[r['task']]]
    nerr=sum(1 for r in R if r['budget_err'])
    # second-highest check: how many tasks where only one run reached the max
    reach=collections.Counter(sum(len(r['msgs'])==lim[t] for r in g) for t,g in by.items())
    print('=====',f,'tasks',len(by),'limit dist',collections.Counter(lim.values()),'budget-err runs',nerr,'inconsistent',bad[:5])
    print('   runs reaching the max per task (dist, low = proxy fragile):',sorted(reach.items())[:6])
    npass={t:sum(r['passed'] for r in g) for t,g in by.items()}
    for ag in ['train','sasu_v8','Curlew2']:
        mine=[r for r in R if r['agent']==ag]
        if not mine: continue
        un=[r for r in mine if len(r['msgs'])<lim[r['task']]]
        unp=[r for r in un if npass[r['task']]>0]
        print(f'  {ag}: runs {len(mine)} with unused msg {len(un)} (placed {sum(r["term"]=="placed_order" for r in un)}, declined {sum(r["term"]=="declined" for r in un)}, passed {sum(r["passed"] for r in un)}); on passable tasks {len(unp)} passed {sum(r["passed"] for r in unp)}; zero-msg runs {sum(1 for r in mine if not r["msgs"])}')
    # paired by task: train vs sasu unused count
    tm=sm=0; tp=sp=0; rows=[]
    for t,g in by.items():
        tr=[r for r in g if r['agent']=='train']; sv=[r for r in g if r['agent']=='sasu_v8']
        if not tr or not sv: continue
        a=sum(len(r['msgs'])<lim[t] for r in tr); b=sum(len(r['msgs'])<lim[t] for r in sv)
        if a>b: tm+=1; rows.append((t,g[0]['family'][:6],'train more unused',a,b,'pass',sum(r['passed'] for r in tr),sum(r['passed'] for r in sv),'lim',lim[t],[len(r['msgs']) for r in tr],[len(r['msgs']) for r in sv]))
        elif b>a: sm+=1; rows.append((t,g[0]['family'][:6],'sasu more unused',a,b,'pass',sum(r['passed'] for r in tr),sum(r['passed'] for r in sv),'lim',lim[t],[len(r['msgs']) for r in tr],[len(r['msgs']) for r in sv]))
    if any(r['agent']=='train' for r in R):
        print(f'  tasks train more unused {tm} vs sasu more {sm}, sign p={sign_p(tm,sm):.3f}')
        tpt=sum(x[6] for x in rows if x[2]=='train more unused'); spt=sum(x[7] for x in rows if x[2]=='train more unused')
        print(f'  on train-more-unused tasks: passes train {tpt} vs sasu {spt}')
        for x in rows: print('    ',x)

import pickle,collections,re,sys
Q=re.compile(r"^\s*(?:sorry[^.?]*[.?]\s*)?(?:what|which|how would|how should|how do|could you tell me|do you have|is there|are there|any )",re.I)
for f in ['m_race50.pkl','m_race51.pkl','m_race52.pkl']:
    R=pickle.load(open(f,'rb'))
    by=collections.defaultdict(list)
    for r in R: by[r['task']].append(r)
    print('=====',f)
    for ag in ('train','sasu_v8'):
        mine=[r for r in R if r['agent']==ag]
        w=[r for r in mine if any(not Q.search(m) for s,m,rep,t in r['msgs'])]
        print(f'  {ag}: runs with a non-question message {len(w)} passed {sum(r["passed"] for r in w)}; total msgs {sum(len(r["msgs"]) for r in mine)}')
        for r in w[:14]: print('     ',r['task'],r['family'][:6],r['val'],int(r['passed']),[m[:90] for s,m,rep,t in r['msgs'] if not Q.search(m)])
    a=b=0; tp=sp=0
    for t,g in by.items():
        tr=[r for r in g if r['agent']=='train']; sv=[r for r in g if r['agent']=='sasu_v8']
        if not tr or not sv: continue
        x=sum(any(not Q.search(m) for s,m,rep,tt in r['msgs']) for r in tr); y=sum(any(not Q.search(m) for s,m,rep,tt in r['msgs']) for r in sv)
        if x>y: a+=1; tp+=sum(r['passed'] for r in tr); sp+=sum(r['passed'] for r in sv)
        elif y>x: b+=1
    print(f'  tasks train more non-question runs {a}, sasu more {b}; passes on train-more tasks train {tp} vs sasu {sp}')

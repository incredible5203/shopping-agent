import pickle,sys,collections
for f in sys.argv[1:]:
    runs=pickle.load(open(f,'rb'))
    print('==',f)
    v=collections.defaultdict(lambda:[0,0]); va=collections.defaultdict(set)
    for r in runs:
        v[r['validator'][:6]][0]+=r['passed']; v[r['validator'][:6]][1]+=1; va[r['validator'][:6]].add(r['agent'])
    for k,(p,n) in sorted(v.items()): print('  validator',k,f'{p}/{n} = {p/n:.3f}', 'agents',len(va[k]))
    for a in ('Curlew2','sasu_v8','train'):
        c=collections.defaultdict(lambda:[0,0])
        for r in runs:
            if r['agent']==a: c[r['validator'][:6]][0]+=r['passed']; c[r['validator'][:6]][1]+=1
        print('  ',a,{k:f'{p}/{n}' for k,(p,n) in c.items()})
    # agreement between an agent's two runs on a task
    for a in ('Curlew2','sasu_v8','train'):
        bt=collections.defaultdict(list)
        for r in runs:
            if r['agent']==a: bt[r['task']].append(r['passed'])
        agree=sum(1 for x in bt.values() if len(set(x))==1)
        print('   two-run agreement',a,f'{agree}/{len(bt)}')

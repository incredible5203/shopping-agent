import pickle,sys,collections,random
runs=pickle.load(open(sys.argv[1],'rb'))
task=sys.argv[2] if len(sys.argv)>2 else None
for r in runs:
    if r['agent'] in ('Curlew2','sasu_v8','train') and (task is None or r['task']==task):
        print('##',r['agent'],r['task'],r['validator'][:6],r['passed'],r['category'],r['termination'],'steps',r['steps'])
        for m,rep in r['pairs']: print('   >',m[:250]); print('   <',rep[:250])

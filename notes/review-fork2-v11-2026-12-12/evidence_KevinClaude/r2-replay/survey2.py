import pickle, collections, json, re, sys
race=int(sys.argv[1])
eps=pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/rc3-data/eps{race}.pkl','rb'))
rep=collections.Counter(); rtask=collections.defaultdict(set)
for e in eps:
    b=e['body']
    if not b: continue
    for s in b['interaction']:
        r=s.get('shopper_message')
        if r: rep[r]+=1; rtask[r].add(b['task_id'])
# replies used across >=3 tasks are generic (pacing/no-pref/confused)
generic={r for r in rep if len(rtask[r])>=3}
spec=[r for r in rep if r not in generic]
print('generic',len(generic),'specific',len(spec))
pickle.dump((rep,{k:sorted(v) for k,v in rtask.items()},generic),open(f'replies{race}.pkl','wb'))
for r in sorted(spec)[:int(sys.argv[2]) if len(sys.argv)>2 else 400]: print(len(rtask[r]),rep[r],'|',r[:260])

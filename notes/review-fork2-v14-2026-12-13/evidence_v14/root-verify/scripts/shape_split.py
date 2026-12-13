"""train vs sasu passes by task shape (mode of placed-order line counts over all field runs), all validators and shared validator."""
import sys, pickle, collections
sys.path.insert(0,'/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay'); sys.dont_write_bytecode=True
import engine51 as E
race=int(sys.argv[1]); eps=pickle.load(open(sys.argv[2],'rb'))
sizes=collections.defaultdict(collections.Counter)
for e in eps:
    b=e['body']
    if not b or b['termination_code']!='placed_order': continue
    calls=E.calls_of(b); k=E.final_buy(calls)
    if k is None: continue
    n=len([i for i,q in E.cart_at(calls,k).items() if q])
    if n: sizes[b['task_id']][n]+=1
shape={t:('one' if c.most_common(1)[0][0]<2 else 'several') for t,c in sizes.items()}
print('race',race,'task shapes',collections.Counter(shape.values()), 'no placed order', 90-len(shape))
vals={a:{e['val'][:8] for e in eps if e['agent']==a} for a in ('train','sasu_v8')}
shared=vals['train']&vals['sasu_v8']
for scope in ('all',)+tuple(shared):
    c=collections.Counter()
    for e in eps:
        if e['agent'] not in ('train','sasu_v8') or not e['body']: continue
        if scope!='all' and e['val'][:8]!=scope: continue
        c[(e['agent'],shape.get(e['body']['task_id'],'unknown'),'n')]+=1
        c[(e['agent'],shape.get(e['body']['task_id'],'unknown'),'pass')]+=bool(e['body']['passed'])
    print(' scope',scope, {f'{a}/{s}':f"{c[(a,s,'pass')]}/{c[(a,s,'n')]}" for a in ('train','sasu_v8') for s in ('one','several','unknown')})

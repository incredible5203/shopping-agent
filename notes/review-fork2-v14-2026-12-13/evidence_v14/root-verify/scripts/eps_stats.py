"""From my own eps<RACE>.pkl (load.py on the public harvest): failure categories field-wide, termination codes for train/sasu,
decline-correct tasks (a passed run with no placed order), several-item tasks (mode of passed order sizes >= 2)."""
import sys, pickle, collections
sys.path.insert(0,'/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay'); sys.dont_write_bytecode=True
import engine51 as E
race=int(sys.argv[1]); eps=pickle.load(open(sys.argv[2],'rb'))
cat=collections.Counter(); term=collections.defaultdict(collections.Counter); dec_ok=set(); sizes=collections.defaultdict(collections.Counter)
for e in eps:
    b=e['body']
    if not b: continue
    cat['passed' if b['passed'] else (b.get('failure_category') or 'none')]+=1
    term[e['agent']][b['termination_code']]+=1
    if b['passed'] and b['termination_code']!='placed_order': dec_ok.add(b['task_id'])
    if b['passed'] and b['termination_code']=='placed_order':
        calls=E.calls_of(b); k=E.final_buy(calls)
        if k is not None: sizes[b['task_id']][len([i for i,q in E.cart_at(calls,k).items() if q])]+=1
tot=sum(cat.values())
print('race',race,'field runs',tot,{k:f'{v} ({100*v/tot:.0f}%)' for k,v in cat.most_common()})
for a in ('train','sasu_v8'): print('  ',a,dict(term[a]), 'not placed_order:', sum(v for k,v in term[a].items() if k!='placed_order'))
print('  decline-correct tasks', sorted(dec_ok))
sev=sum(1 for t,c in sizes.items() if c.most_common(1)[0][0]>=2)
print('  tasks with a passed order', len(sizes), ' several-item among them (mode of passed order sizes >=2)', sev)

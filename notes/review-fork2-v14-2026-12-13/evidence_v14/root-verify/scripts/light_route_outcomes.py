"""Tasks predicted to take v14's light plan route (reviewer's model: chars 5226+1796*(items-1), cost-before 0.0017,
5 steps used, step limit ~ max observed step count; constants read from agent.py as text) and train vs sasu passes there."""
import sys, pickle, collections
sys.path.insert(0,'/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay'); sys.dont_write_bytecode=True
import engine51 as E
IN_H, OUT_H, MARGIN, ROOM, CEIL = 1e-06, 0.012, 1.25, 0.00015, min(0.8*2/30-0.0067, 0.8*5/90-0.0067)
def heavy_ok(items, left, used=5):
    chars=5226+1796*(items-1); return 0.0017+(chars*IN_H+OUT_H)*MARGIN+max(0,left-used)*ROOM <= CEIL
race=int(sys.argv[1]); eps=pickle.load(open(sys.argv[2],'rb'))
sizes=collections.defaultdict(collections.Counter); L=collections.defaultdict(int)
for e in eps:
    b=e['body']
    if not b: continue
    L[b['task_id']]=max(L[b['task_id']], b['step_count'] or 0)
    if b['termination_code']!='placed_order': continue
    calls=E.calls_of(b); k=E.final_buy(calls)
    if k is None: continue
    n=len([i for i,q in E.cart_at(calls,k).items() if q])
    if n: sizes[b['task_id']][n]+=1
route={t:('LIGHT' if not heavy_ok(sizes[t].most_common(1)[0][0] if sizes[t] else 1, L[t]) else 'heavy') for t in L}
c=collections.Counter(); diff=collections.Counter()
P=collections.defaultdict(lambda: collections.Counter())
for e in eps:
    if e['agent'] in ('train','sasu_v8') and e['body']: P[e['agent']][e['body']['task_id']]+=bool(e['body']['passed'])
for t,r in route.items():
    c[(r,'tasks')]+=1; c[(r,'train')]+=P['train'][t]; c[(r,'sasu')]+=P['sasu_v8'][t]
    diff[(r, 'train better' if P['train'][t]>P['sasu_v8'][t] else 'train worse' if P['train'][t]<P['sasu_v8'][t] else 'same')]+=1
print('race',race, dict(c)); print('   ', dict(diff))

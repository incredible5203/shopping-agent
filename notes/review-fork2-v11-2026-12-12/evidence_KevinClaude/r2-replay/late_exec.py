"""Execute v8/v11's late_ruled_decline branch (agent_v8.py:13654-13663 / agent_v11.py:14149-14158 logic) at left=1 on real
final-checkout states: stuck=ruled_lines(read=True); if stuck: order_proven('late ruled decline') else nothing; then decline_now.
At left=1 no model gate is reachable (gate_steps=2), so the offline run is faithful. Store holds the episode's prices."""
import sys; sys.dont_write_bytecode=True
import os, json, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E, harness as H
V={n:E.Version(n) for n in ('v8','v11')}
R=[json.loads(l) for l in open('replay_all.jsonl')]
EPS={r:{e['eid']:e for e in pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/rc3-data/eps{r}.pkl','rb'))} for r in (49,50)}
def run(ver, e, k, items, cart, left, upto_step=None):
    calls=E.calls_of(e['body'])
    ep,store=E.build(ver,calls,k,items)
    store.listings={i:{'price':ep.price_of(i) or 0} for i in ep.rows}
    store.cart=dict(cart)
    ep.max_steps=ep.step+left if hasattr(ep,'step') else None
    E.set_cart(ep,cart,0)
    try: ep.max_steps=ep.step+left
    except Exception: pass
    stuck=ep.ruled_lines(read=True)
    out={'left':ep.left(),'stuck':[s[0] for s in stuck]}
    if stuck and 1<=ep.left()<=max(ep.limits.hold_steps, ep.tail()+2):
        ok=E.safe(ep.order_proven,'late ruled decline')
        out['order_proven']=ok
        if ok is not True:
            ep.decline_now(ep.roles.get('refuse'))
        out['env_calls']=list(store.calls); out['ended']=store.ended
        out['trace']=[t.get('kind') for t in ep.trace if isinstance(t,dict) and 'proven' in str(t.get('kind'))]
    return out
res=collections.Counter(); rows=[]
for r in R:
    if r['ver'] not in V or not r['res'].get('late_branch'): continue
    e=EPS[r['race']][r['eid']]; calls=E.calls_of(e['body']); k=E.final_buy(calls)
    items=[(s.lower(),s,q,m) for s,q,m in r['items']]
    o=run(V[r['ver']],e,k,items,r['cart'],1)
    end=o.get('ended')
    res[(r['rs'],r['ver'],'declined' if end and end[0]=='declined' else str(end)[:40])]+=1
    rows.append((r['rs'],r['ver'],r['race'],r['task'],r['agent'],r['run'],o))
for k,v in sorted(res.items()): print(k,v)
pickle.dump(rows,open('late_exec.pkl','wb'))
# train run0 on t-2b39 (race 50): its real final checkout at step 36
e=[x for x in EPS[50].values() if x['task']=='t-2b39ddf3c1' and x['agent']=='train' and x['run']==0][0]
calls=E.calls_of(e['body']); k=E.final_buy(calls)
print('train run0 t-2b39: final buy at call',k,'step',calls[k]['step'],'cart',E.cart_at(calls,k))
for vn,ver in V.items():
    for need in (['closure: buckle'],[]):
        o=run(ver,e,k,[("women's flats and heels","Women's Flats and Heels",1,need)],E.cart_at(calls,k),1)
        print('  ',vn,need,json.dumps(o))

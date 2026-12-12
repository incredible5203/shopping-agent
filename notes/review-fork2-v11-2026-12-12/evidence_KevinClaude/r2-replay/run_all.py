"""Replay every field-accepted order (passed placed_order episodes of all harvested agents, races 49 and 50) through
v0, v8 and v11's purchase gates, at the episode's own final-checkout state, under RS1 (revealed) and RS2 (+search-inferred)."""
import sys; sys.dont_write_bytecode=True
import os, pickle, json, collections, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E
OUT=sys.argv[1] if len(sys.argv)>1 else 'replay_all.jsonl'
V={n:E.Version(n) for n in ('v0','v8','v11')}
fo=open(OUT,'w'); t0=time.time(); n=0; skipped=collections.Counter()
for race in (50,49):
    eps=pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/rc3-data/eps{race}.pkl','rb'))
    NE=pickle.load(open(f'needs{race}.pkl','rb'))
    for e in eps:
        b=e['body']
        if not b or not b['passed'] or b['termination_code']!='placed_order': continue
        calls=E.calls_of(b); k=E.final_buy(calls)
        if k is None: skipped['no successful buy call found']+=1; continue
        cart=E.cart_at(calls,k)
        if not cart: skipped['empty cart rebuilt']+=1; continue
        keys,ep0=E.keys_for(V['v11'],calls,k)
        secs={l:(E.section_of(ep0,l) or '') for l in cart}
        order=[]; 
        for l in cart:
            if secs[l] not in order: order.append(secs[l])
        owners={l:order.index(secs[l])+1 for l in cart}
        T=NE[b['task_id']]
        for rs in ('RS1','RS2'):
            items=[(s.lower(), s, sum(q for l,q in cart.items() if secs[l]==s), list(T[rs].get(s.lower(),[]))) for s in order]
            for vn,ver in V.items():
                ep,_=E.build(ver,calls,k,items,keys=keys)
                E.set_cart(ep,cart,calls[k]['step']-1)
                r=E.evaluate(ep,cart,owners)
                rec={'race':race,'task':b['task_id'],'agent':e['agent'],'run':e['run'],'eid':e['eid'],'rs':rs,'ver':vn,'cart':cart,
                     'items':[(i[1],i[2],i[3]) for i in items],'owners':owners,'step':calls[k]['step'],'res':r}
                fo.write(json.dumps(rec,default=str)+'\n'); n+=1
print('records',n,'skipped',dict(skipped),'secs',round(time.time()-t0))

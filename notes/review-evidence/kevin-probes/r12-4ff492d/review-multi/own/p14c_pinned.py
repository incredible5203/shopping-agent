"""Kevin p14 shape (relate model does not answer record_binding) with ORO_MINER_MODEL_PIN set: repair failure re-raises."""
import sys, os, copy
sys.path.insert(0,'/work/_tensor/oro/private/oro/notes/review-evidence/wesley-probes/round7-5447b8e/multi')
os.environ.setdefault('ORO_PRIVATE_ROOT','/work/_tensor/oro/private/oro')
os.environ['PROBE_AGENT']='/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent.py'
import h7 as h
Q='Buy one widget within 100 credits.'
def c(): return h.contract(items=[h.item('1','widget')], budget={'value':100,'unit':'credits','quote':'within 100 credits'})
def mutate(role,newpath,which='detail'):
    cc=c()
    for a in cc['actions']:
        if a['role']==which: a['records'][role]=newpath
    return cc
# a store where ONE listing lacks the stock field (others fine) -> hole on an otherwise valid route
for agent in ('/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent.py','/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent_v1.py'):
    for pin in ('', 'anthropic/claude-haiku-5.5'):
        for label,cc,world in [("detail stock ['stock']",mutate('stock',['stock']),None),
                               ("exact paths, one search row lacks in_stock",c(),'drop')]:
            prods=[h.product('a','Widget A',30),h.product('b','Widget B',35)]
            w=h.World(prods,Q)
            if world=='drop':
                orig=w.search
                def s(q,orig=orig):
                    out=orig(q); out['results'][1].pop('in_stock',None); return out
                w.search=s
            r=h.run(agent,w,cc,fake_clock=True,watchdog=30,env={'ORO_MINER_MODEL_PIN':pin} if pin else None)
            ev=[e.get('event') for e in r.events if 'record' in str(e.get('event'))]
            ep=[(e.get('outcome'),e.get('error_class')) for e in r.events if e.get('event')=='episode']
            print(f"{os.path.basename(agent):12s} pin={pin or '-':28s} {label:42s} fin={w.finished} buys={w.purchases} steps={len(w.calls)} infer={len(r.proxy.requests)} ev={ev} episode={ep} stop={h.stops(r)[-1:]} esc={r.error}")

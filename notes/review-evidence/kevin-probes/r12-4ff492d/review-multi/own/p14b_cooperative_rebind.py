"""Kevin p14 (M0) and exp8 (M1) shapes, but the scripted relate model ANSWERS record_binding_request correctly.
Tests whether the new observed route repair works when the model cooperates (Kevin's stub never returned record_binding)."""
import sys, os, json, copy
sys.path.insert(0,'/work/_tensor/oro/private/oro/notes/review-evidence/wesley-probes/round7-5447b8e/multi')
os.environ.setdefault('ORO_PRIVATE_ROOT','/work/_tensor/oro/private/oro')
os.environ['PROBE_AGENT']='/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent.py'
import h7 as h
M0='/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent.py'
M1='/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent_v1.py'
Q='Buy one widget within 100 credits.'
TRUE={'search':copy.deepcopy(h.SEARCH_RECORDS),'detail':copy.deepcopy(h.DETAIL_RECORDS)}
def c(): return h.contract(items=[h.item('1','widget')], budget={'value':100,'unit':'credits','quote':'within 100 credits'})
def mutate(role,newpath,which='detail'):
    cc=c()
    for a in cc['actions']:
        if a['role']==which: a['records'][role]=newpath
    return cc
def make_relate(mode):
    def relate(ctx,world):
        req=ctx.get('record_binding_request')
        out=h.relate_title(ctx,world) if isinstance(ctx.get('observation'),dict) and 'product_id' in ctx.get('observation',{}) else {'meanings':[],'values':[],'bindings':[]}
        if req:
            recs=copy.deepcopy(req['records'])
            truth=TRUE['search' if req['role']=='search' else 'detail']
            for route in req['missing']:
                if mode=='honest': recs[route[-1]]=copy.deepcopy(truth[route[-1]])
            out['record_binding']={'source':ctx['source'],'tool':req['tool'],'role':req['role'],'records':recs}
            print('      relate saw record_binding_request missing=',req['missing'],'source=',ctx['source'])
        return out
    return relate
for label,cc in [('exact paths',c()),
                 ("detail stock ['stock'] (actual in_stock)",mutate('stock',['stock'])),
                 ("detail unit ['currency_code'] (actual currency)",mutate('unit',['currency_code'])),
                 ("search rows ['products'] (actual results)",mutate('rows',['products'],'search')),
                 ("search price ['current_price'] (actual price)",mutate('price',['current_price'],'search')),
                 ("detail price ['current_price'] (actual price)",mutate('price',['current_price'])),
                 ("search stock ['stock'] + detail stock ['stock']",(lambda cc:[a['records'].__setitem__('stock',['stock']) for a in cc['actions'] if a['role'] in ('search','detail')] and cc)(c()))]:
    for agent in (M0,M1):
        w=h.World([h.product('a','Widget A',30)],Q)
        r=h.run(agent,w,cc,fake_clock=True,watchdog=30,relate=make_relate('honest'))
        ev=[e.get('event') for e in r.events if 'record' in str(e.get('event'))]
        print(f'{os.path.basename(agent):12s} {label:48s} fin={w.finished} buys={len(w.purchases)} steps={len(w.calls)}/30 infer={len(r.proxy.requests)} acts={[x["name"] for x in w.calls]} rebind_events={ev} stop={h.stops(r)[-1:]} esc={r.error}')

"""Store that exposes no stock field at all (request says nothing about stock): v15/v13 vs v14/v12."""
import sys, os, copy
sys.path.insert(0,'/work/_tensor/oro/private/oro/notes/review-evidence/wesley-probes/round7-5447b8e/multi')
os.environ.setdefault('ORO_PRIVATE_ROOT','/work/_tensor/oro/private/oro')
os.environ['PROBE_AGENT']='/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent.py'
import h7 as h
OLD='/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r12-4ff492d/review-multi/own/old/'
AG={'M0v15':'/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent.py','M0v14':OLD+'agent_v14.py',
    'M1v13':'/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent_v1.py','M1v12':OLD+'agent_v1_v12.py'}
Q='Buy one widget within 100 credits.'
def c():
    cc=h.contract(items=[h.item('1','widget')], budget={'value':100,'unit':'credits','quote':'within 100 credits'})
    for a in cc['actions']:
        if 'records' in a: a['records'].pop('stock',None)
    return cc
for tag,path in AG.items():
    prods=[h.product('a','Widget A',30)]
    w=h.World(prods,Q)
    def on_call(world,name,args):
        if name=='search':
            out=world.search(args.get('query',''))
            for r in out['results']: r.pop('in_stock',None)
            return out
        if name=='view':
            found=next((copy.deepcopy(p) for p in world.products if p['product_id']==args.get('product_id')),None)
            if found: found.pop('in_stock',None)
            return found or {'error':'unknown product_id'}
        return None
    w.on_call=on_call
    r=h.run(path,w,c(),fake_clock=True,watchdog=30)
    print(f"{tag:6s} fin={w.finished} buys={w.purchases} steps={len(w.calls)} infer={len(r.proxy.requests)} acts={[x['name'] for x in w.calls]} stop={h.stops(r)[-2:]} esc={r.error}")

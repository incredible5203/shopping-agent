"""Purchase returns an ordinary error observation (did not run, per miner-guide contract) with steps left."""
from base import *
Q='Buy one widget within 100 credits.'
def c(): return h.contract(items=[h.item('1','widget')], budget={'value':100,'unit':'credits','quote':'within 100 credits'})
for obs in [{'error':'Product a is out of stock.'},{'error':'Product a is out of stock.','recoverable':True},{'status':'rejected','reason':'out of stock'}]:
    w=h.World([h.product('a','Widget A',30),h.product('b','Widget B',40)],Q)
    state={'n':0}
    def on_call(world,tool,args,obs=obs):
        if tool=='buy' and args.get('product_id')=='a':
            world.products[0]['in_stock']=False
            return copy.deepcopy(obs)
        return None
    w.on_call=on_call
    r=run(w,c())
    print(f'buy-a observation={obs!s:60s} fin={w.finished} final_buys={w.purchases} steps={len(w.calls)}/30 stop={h.stops(r)[-1:]}')

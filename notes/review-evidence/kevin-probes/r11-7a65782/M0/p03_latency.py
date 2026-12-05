"""Slow-but-successful inference: does the agent still finish within its 270 s deadline?"""
from base import *
Q='Buy the cheapest widget within 100 credits. Ask for my approval before buying.'
def c():
    return h.contract(items=[h.item('1','widget')], budget={'value':100,'unit':'credits','quote':'within 100 credits'},
        objective={'mode':'lexicographic','scope':'item','criteria':[{'field':'@price','direction':'min'}],'quote':'the cheapest widget'},
        duties=[h.approval_duty('Ask for my approval before buying')])
prods=[h.product(f'p{i}',f'Widget {i}',30+i) for i in range(6)]
for secs in (5,10,15,20,25,30,40):
    w=h.World(copy.deepcopy(prods),Q)
    r=run(w,c(),infer_seconds=secs)
    print(f'infer={secs:2d}s fin={w.finished} buys={w.purchases} steps={len(w.calls)} infer_calls={len(r.proxy.requests)} purposes={r.proxy.purposes} simulated={r.simulated:.0f}s stop={h.stops(r)[-1:]}')

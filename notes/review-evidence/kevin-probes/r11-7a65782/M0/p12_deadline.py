"""Slow (but successful, under-timeout) inference: when the 270 s internal deadline nears, does the agent
spend its remaining time on the purchase it has already verified, or stop?"""
from base import *
Q='Buy one widget within 100 credits. Ask for my approval before buying.'
def c(): return h.contract(items=[h.item('1','widget')], budget={'value':100,'unit':'credits','quote':'within 100 credits'}, duties=[h.approval_duty('Ask for my approval before buying')])
for secs in (20,30,35,40,44):
    w=h.World([h.product(f'p{i}',f'Widget {i}',30+i) for i in range(4)],Q)
    r=run(w,c(),infer_seconds=secs)
    calls=r.proxy.clock.get('calls',[]) if r.proxy.clock else []
    print(f'infer={secs}s fin={w.finished} buys={w.purchases} steps={len(w.calls)} acts={[x["name"] for x in w.calls]} infer_calls={len(r.proxy.requests)} purposes={r.proxy.purposes} t_end={r.simulated:.0f}s stop={h.stops(r)[-1:]} timeouts_used={[round(l) for _,_,l in calls]}')

"""Env transport loss after the env executed the step: retry must reuse the same step (replay)."""
from base import *
from types import SimpleNamespace
Q='Buy one widget within 100 credits. Ask for my approval before buying.'
def c(): return h.contract(items=[h.item('1','widget')], budget={'value':100,'unit':'credits','quote':'within 100 credits'}, duties=[h.approval_duty('Ask for my approval before buying')])
for lost in ([4],[4,4]):
    w=h.World([h.product('a','Widget A',30)],Q)
    r=None
    orig=h.Proxy.post_verbose
    state={'lost':list(lost),'envelopes':[]}
    def pv(self,path,*,json_data):
        if path=='/environment/call':
            state['envelopes'].append(json_data['step'])
            res=self.world.respond(copy.deepcopy(json_data))
            if state['lost'] and json_data['step']==state['lost'][0]:
                state['lost'].pop(0)
                return SimpleNamespace(data=None,error={'kind':'network','status':None,'body':'timeout'})
            return SimpleNamespace(data=res,error=None)
        return orig(self,path,json_data=json_data)
    h.Proxy.post_verbose=pv
    r=run(w,c())
    h.Proxy.post_verbose=orig
    print(f'lost responses at steps {lost}: fin={w.finished} buys={w.purchases} env_calls_sent={state["envelopes"]} executed={len(w.calls)} episode={[(e.get("outcome"),e.get("error_class")) for e in r.events if e.get("event")=="episode"]}')

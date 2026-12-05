"""A transient failure (both bounded attempts) of the re-binding 'relate' inference in choose_acquisition
escapes as ValueError and ends the episode, although another fully verified offer exists.
(The equivalent relate inside available_detail is wrapped in try/except.)"""
from base import *
Q='Buy one red widget within 100 credits.'
def c():
    return h.contract(items=[h.item('1','widget')], budget={'value':100,'unit':'credits','quote':'within 100 credits'},
        predicates=[{'key':'red','item':'1','field':'colour','op':'eq','value':'red','unit':'','hard':True,'quote':'red widget'}])
for fail in (False,True):
    w=h.World([h.product('a','Widget A',30,color='red'),h.product('b','Widget B',40,colour='red')],Q)
    seen={'a':set()}
    def reject(n,payload,proxy,fail=fail):
        if proxy.purpose(payload)!='relate': return NotImplemented
        pid=json.loads(payload['messages'][-1]['content']).get('observation',{}).get('product_id')
        if pid=='a': seen['a'].add(n)
        if fail and pid=='a' and n!=min(seen['a']):   # first relate for a succeeds; the re-binding relate (both attempts) fails
            return {'model':payload['model'],'choices':[{'finish_reason':'stop','message':{'content':'not json'}}],'usage':{'cost':0.001}}
        return NotImplemented
    r=run(w,c(),reject=reject)
    print(f'rebinding relate fails={fail!s:5s} fin={w.finished} buys={w.purchases} steps={len(w.calls)} episode={[(e.get("outcome"),e.get("error_class")) for e in r.events if e.get("event")=="episode"]}')

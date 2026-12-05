from base import *
Q='Buy one red widget within 100 credits.'
def c():
    return h.contract(items=[h.item('1','widget')], budget={'value':100,'unit':'credits','quote':'within 100 credits'},
        predicates=[{'key':'red','item':'1','field':'colour','op':'eq','value':'red','unit':'','hard':True,'quote':'red widget'}])
w=h.World([h.product('a','Widget A',30,color='red'),h.product('b','Widget B',40,colour='red')],Q)
seq=[];cnt={'n':0}
def reject(n,payload,proxy):
    if proxy.purpose(payload)=='relate':
        cnt['n']+=1
        ctx=json.loads(payload['messages'][-1]['content']); seq.append((cnt['n'],len(w.calls),ctx.get('source'),ctx.get('observation',{}).get('product_id'),payload['model']))
        if cnt['n'] in (2,3):
            return {'model':payload['model'],'choices':[{'finish_reason':'stop','message':{'content':'not json'}}],'usage':{'cost':0.001}}
    return NotImplemented
r=run(w,c(),reject=reject)
print(seq); print([x['name']+str(x['args']) for x in w.calls])
for e in r.events:
    if e['event'] in ('interpretation_unresolved','blocked','episode','local_action_error'): print(e)

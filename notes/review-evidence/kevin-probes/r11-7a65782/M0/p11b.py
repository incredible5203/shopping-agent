from base import *
Q='Buy one red widget within 100 credits.'
def c():
    return h.contract(items=[h.item('1','widget')], budget={'value':100,'unit':'credits','quote':'within 100 credits'},
        predicates=[{'key':'red','item':'1','field':'colour','op':'eq','value':'red','unit':'','hard':True,'quote':'red widget'}])
w=h.World([h.product('a','Widget A',30,color='red'),h.product('b','Widget B',40,colour='red')],Q)
seq=[]
def reject(n,payload,proxy):
    if proxy.purpose(payload)=='relate':
        ctx=json.loads(payload['messages'][-1]['content']); seq.append((len(w.calls),ctx.get('source'),ctx.get('observation',{}).get('product_id')))
    return NotImplemented
r=run(w,c(),reject=reject)
print(seq, [x['name']+str(x['args']) for x in w.calls])

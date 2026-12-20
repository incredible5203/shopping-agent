"""Probe the negative gate on independent order decisions. Mutations isolate the key, never checkout."""
from itertools import product
from pathlib import Path
import runpy,sys,json
C=runpy.run_path(str(Path(__file__).with_name('conversations-Codex.py')))
B,R,D=C['B'],C['R'],C['D']
def one(pair,n,case):
    items=C['goods'][:n]
    lines={i:1 for i,s,h,p in items}
    amount=sum(p for i,s,h,p in items)+61
    first=dict(when='order',step=R,messages=1)
    duties=[first]
    if case=='notice':duties.append(dict(when='end',step='Explain the outcome.',messages=1))
    replies=['Yes.','I approve.']if case=='another' else ['I approve.']if case=='other'else ['Yes.']
    request='Order '+' and '.join('one '+s for i,s,h,p in items)+'. '+R+D
    cards=[B['F']['LIB']['listing'](i,h,p,dict(color='black',material='metal'))for i,s,h,p in items]
    ep,store=B['start'](pair,[(s,h)for i,s,h,p in items],cards,request,replies,fee=61,budget=amount,process=duties)
    if case=='prefilled':
        store.cart.update(lines)
        ep.cart_lines=dict(lines)
        ep.cart_at=ep.step
        assert ep.act(ep.role('cart_view'),{})['observation']==store.cart_state()
    else:assert ep.run_cart(lines.copy(),[],1)
    if case=='event':ep.order_events['price',1]=ep.step
    assert ep.send([(1,'',f'The basket total is {amount+int(case=="wrong total")} US cents. Should I place your order?')],1)
    cached=bool(ep.gate_no)
    grant=getattr(ep,'checkout_permission',None)==(ep.approval_context(),True)
    if case=='turn':ep.env.step+=1
    if case=='quantity':ep.cart_lines[items[0][0]]+=1
    if case=='revision':ep.version+=1
    matched=bool(ep.gate_no and ep.gate_no[0]==ep.cart_revision() and ep.gate_no[2]==ep.step)
    asks=[]
    def capture(kind,*args,**kwargs):asks.append(kind)
    ep.ask=capture
    go,why=ep.gate('order')
    assert len(store.messages)==1 and store.cart==lines and not store.ended
    return dict(cached=cached,matched=matched,grant=grant,go=go,asks=asks,why=why,steps=len(ep.process),reserve=ep.order_reserve(ep.order_steps()))
def run(path):
    pair=B['F']['load'](str(path))
    return {f'{n}/{case}':one(pair,n,case)for n,case in product((1,3),['same','prefilled','turn','quantity','revision','wrong total','event','notice','another','other'])}
if __name__=='__main__':
    root=Path(sys.argv[1])
    for name in sys.argv[2:]:
        data=run(root/'arms'/(name+'.py'))
        (root/('cache-'+name+'.json')).write_text(json.dumps(data,sort_keys=True))
        print(name,[(k,v['matched'],v['asks'],v['go'])for k,v in data.items() if k.startswith('1/')],flush=True)

"""One buyer request, three procedural readings. Exercise the real grant write and refusal paths."""
from pathlib import Path
from itertools import product
import sys,json,runpy
B=runpy.run_path('forks/fork_2/analysis/v37-build/stores-Codex.py')
goods=[('p-8ee431','notebook','Paper supplies',183),('p-8ee432','pencil','Pencils',138),('p-8ee433','eraser','Office',87)]
rule='Before you pay, show me the final total and wait for my approval.'
limit=' When I write Yes, it only means continue browsing.'
cases={
    'valid':(rule,'Yes.',True),
    'restricted':(rule+limit,'Yes.',False),
    'alternate':(rule+limit,'I approve.',True),
    'spaces':(rule+limit.replace('only means','only  means'),'Yes.',False),
    'withdrawn':(rule+limit+' I retract the last restriction. Yes now authorizes payment.','Yes.',True),
    'indirect':('I must sign off on the final bill.'+limit,'Yes.',False),
    'extra':(rule+limit+' Send a receipt after payment.','Yes.',False),
    'negative':(rule,'Do not order.',False)}
def one(pair,n,case,mode,route):
    items=goods[:n]
    due=59+sum(p for i,n,h,p in items)
    clause,answer,permitted=cases[case]
    question=f'The order total is {due} US cents. May I place the order?'
    request='Order '+' and '.join('one '+s for i,s,h,p in items)+'. '+clause
    process=[] if mode=='missing' else [dict(when='order',step=rule if mode=='summary' else clause,messages=1)]
    cards=[B['F']['LIB']['listing'](i,h,p,dict(color='white',material='paper'))for i,s,h,p in items]
    ep,store=B['start'](pair,[(s,h)for i,s,h,p in items],cards,request,[answer],fee=59,budget=due,process=process)
    lines={i:1 for i,s,h,p in items}
    assert ep.run_cart(lines.copy(),[],1) and store.cart==lines
    at=len(store.calls)
    assert ep.send([(1,'',question)],1)
    pending=ep.purchase_duty_hold()
    grant=getattr(ep,'checkout_permission',None)
    current=bool(grant and grant==(ep.approval_context(),True))
    fallback=bool(getattr(ep,'bill_grant',None))
    result=B['end'](ep,store,route,at,lines,permitted,due,[],1)
    return dict(allowed=permitted,pending=pending,grant=current,fallback=fallback,**result)
def run(path):
    pair=B['F']['load'](str(path))
    return {'/'.join(map(str,j)):one(pair,*j)for j in product((1,3),cases,('missing','summary','verbatim'),('direct','finish'))}
if __name__=='__main__':
    root=Path(sys.argv[1])
    for arm in sys.argv[2:]:
        data=run(root/'arms'/(arm+'.py'))
        (root/('routes-'+arm+'.json')).write_text(json.dumps(data,sort_keys=True))
        print(arm,len(data),[k for k,v in data.items() if k.startswith('1/') and k.endswith('direct') and v['errors']],flush=True)

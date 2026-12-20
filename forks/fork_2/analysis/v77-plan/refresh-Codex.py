"""Use an actual read after the last reply. Track all actions through the final store response."""
import sys,json,runpy
from pathlib import Path
from itertools import product
C=runpy.run_path(str(Path(__file__).with_name('conversations-Codex.py')))
B,R,D=C['B'],C['R'],C['D']
def one(pair,n,route,mode):
    items=C['goods'][:n]
    lines={i:1 for i,s,h,p in items}
    amount=sum(p for i,s,h,p in items)+61
    duties=[dict(when='order',step=R,messages=1)]
    allowed=mode in ('valid','valid read')
    request='Order '+' and '.join('one '+s for i,s,h,p in items)+'. '+R+D
    cards=[B['F']['LIB']['listing'](i,h,p,dict(color='black',material='metal'))for i,s,h,p in items]
    ep,store=B['start'](pair,[(s,h)for i,s,h,p in items],cards,request,['I approve.'if allowed else 'Yes.'],fee=61,budget=amount,process=duties)
    assert ep.run_cart(lines.copy(),[],1)
    at=len(store.calls)
    assert ep.send([(1,'',f'The basket total is {amount+int(mode=="bad quote")} US cents. Should I place your order?')],1)
    if mode in ('read','valid read','fee','bad quote'):
        if mode=='fee':store.fee+=1
        view=ep.role('cart_view')
        reply=ep.act(view,{})
        assert reply['observation']==store.cart_state()
        ep.observe(view,reply['observation'])
    pending=ep.purchase_duty_hold()
    return dict(allowed=allowed,pending=pending,**B['end'](ep,store,route,at,lines,allowed,amount,[],1))
def run(path):
    pair=B['F']['load'](str(path))
    return {'/'.join(map(str,j)):one(pair,*j)for j in product((1,3),('direct','finish'),('read','fee','bad quote','valid','valid read','same'))}
if __name__=='__main__':
    root=Path(sys.argv[1])
    for name in sys.argv[2:]:
        data=run(root/'arms'/(name+'.py'))
        (root/('refresh-'+name+'.json')).write_text(json.dumps(data,sort_keys=True))
        print(name,[(k,v['public']['models'],v['errors'])for k,v in data.items() if k.startswith('1/direct')],flush=True)

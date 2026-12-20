"""Perturb the interpretation alone while holding the message count, observation, bill and turn fixed."""
import sys,json,runpy,re
from pathlib import Path
from itertools import product
R=runpy.run_path(str(Path(__file__).with_name('routes-Codex.py')))
B=R['B']
def scenario(pair,n,known):
    items=R['goods'][:n]
    lines={i:1 for i,s,h,p in items}
    due=59+sum(p for i,s,h,p in items)
    request='Order '+' and '.join('one '+s for i,s,h,p in items)+'. '+R['rule']
    duty=dict(when='order',step=R['rule'],messages=1)
    cards=[B['F']['LIB']['listing'](i,h,p,dict(color='white',material='paper'))for i,s,h,p in items]
    ep,store=B['start'](pair,[(s,h)for i,s,h,p in items],cards,request,['Yes.'],fee=59,budget=due,process=[duty] if known else [])
    assert ep.run_cart(lines.copy(),[],1) and store.cart==lines
    return ep,duty,due
def filter_need(ep,item,value,mode):
    if mode=='raw':return value
    def key(s):
        m=re.fullmatch(r'colou?r: (?:must be )?([a-z]+)',s.lower())
        return m[1] if m else None
    for target,prior in ep.needs_now():
        if target!=item:continue
        if mode=='property' and prior.lower().split(':')[0].replace('colour','color')==value.lower().split(':')[0].replace('colour','color'):return prior
        if mode=='value' and key(prior) and key(prior)==key(value):return prior
    return value
def run(path,mode):
    pair=B['F']['load'](str(path))
    rows={}
    for n,known in product((1,3),(0,1)):
        for name,value,item in [('repeat','color: white',1),('case','Color: White',1),('spelling','colour: white',1),
                                ('paraphrase','color: must be white',1),('negative','color: not white',1),
                                ('change','color: black',1),('other','color: white',2)]:
            if item>n:continue
            ep,duty,due=scenario(pair,n,known)
            ep.take_heard(dict(needs=[dict(item=1,need='color: white')]),[])
            assert ep.send([(1,'',f'The order total is {due} US cents. May I place the order?')],1)
            assert not ep.purchase_duty_hold()
            before=ep.approval_context()
            step=(ep.step,ep.msg_used,ep.cart_at)
            ep.take_heard(dict(needs=[dict(item=item,need=filter_need(ep,item,value,mode))]),[])
            after=ep.approval_context()
            assert step==(ep.step,ep.msg_used,ep.cart_at) and before[:2]+before[3:]==after[:2]+after[3:]
            rows[f'{n}/{known}/{name}']=dict(held=bool(ep.purchase_duty_hold()),needs=after[2],changed=before!=after)
    reserves={}
    for n in (1,3):
        ep,duty,due=scenario(pair,n,1)
        for label,text in [('same',R['rule']),('restated','Obtain my permission after showing me the amount due.'),
                           ('distinct','Obtain permission from my partner before paying.')]:
            reserves[f'{n}/{label}']=ep.order_reserve([duty,dict(duty,step=text)])
    return dict(cases=rows,reserves=reserves)
if __name__=='__main__':
    root=Path(sys.argv[1])
    for arm in sys.argv[2:]:
        data={m:run(root/'arms'/(arm+'.py'),m)for m in ('raw','property','value')}
        (root/('facts-'+arm+'.json')).write_text(json.dumps(data,sort_keys=True))
        print(arm,{m:sum(v['held'] for v in group['cases'].values()) for m,group in data.items()},flush=True)

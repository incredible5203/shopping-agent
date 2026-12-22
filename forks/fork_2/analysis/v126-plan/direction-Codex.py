"""Independent seller oracle for absolute changes, explicit deltas and contradictory views."""
from pathlib import Path
from copy import deepcopy
from collections import Counter
import json,sys,runpy
K=Path(__file__).resolve().parent
S=runpy.run_path(str(K.parent/'v119-architecture/sellers-Codex.py'))
A,E=S['A'],S['E']
def cases():
    rows={}
    def add(mode,have,want,source,view):
        key='/'.join(map(str,(mode,have,want,source,view)))
        assert key not in rows
        rows[key]=[mode,have,want,source,view]
    for have in (0,1,3):
        for want in (0,1,2,4):
            for src in ('right','wrong','off','revived','retired','told','changed','shipping','sparse'):
                for view in ('fresh','absent','stale'):add('set',have,want,src,view)
    for mode in ('ADD','Add','add','REMOVE','Remove','remove'):
        for have in (1,3):
            for src in ('right','wrong','told','retired','off','revived','changed','sparse'):
                for view in ('absent','reverse'):add(mode,have,1,src,view)
    for mode in ('set','decrement'):
        for view in ('partial','duplicate','other','bool','mismatch','nested','sentinel','fee','fresh','relative','missing','alias','summary','newword'):
            for have,want in ((0,1),(3,1),(1,3)):
                if mode=='decrement'and have<want:continue
                if mode=='set'and view=='fresh'and want==1:continue
                for src in ('right','wrong','told'):add(mode,have,want,src,view)
    return rows
def visit(pair,c):
    m,client=pair
    mode,have,want,source,view=c
    absolute=mode in ('set','decrement')
    class Store(A['Pressroom']):
        def respond(self,body):
            def convert(d):
                if isinstance(d,dict):
                    if 'operation'in d:
                        assert d['operation']==mode
                        d['operation']=mode.lower()
                    if mode=='decrement'and 'item_id'in d and 'quantity'in d:d['quantity']=have-want
                    for v in d.values():convert(v)
                elif isinstance(d,list):
                    for v in d:convert(v)
            copy=deepcopy(body)
            convert(copy)
            return super().respond(copy)
    shop=Store(dict(next(iter(S['deck'].values())),mode='set'if absolute else'delta',answers=[],ending='split',reject=False))
    A['FIX']['install'](client,shop,model=lambda *_:(_ for _ in ()).throw(AssertionError('unexpected inference')))
    i=next(iter(shop.items))
    if have:shop.cart={i:have}
    text='Change this humidifier line as requested. For increases require material: steel.'
    tools=deepcopy(shop.tools)
    op=shop.roles['cart']
    fn=next(t['function']for t in tools if t['function']['name']==op)
    if not absolute:
        enum=['add','remove']
        if mode.isupper():enum=[v.upper()for v in enum]
        elif mode.istitle():enum=[v.title()for v in enum]
        fn['parameters']['properties']['operation']['enum']=enum[::-1]if view=='reverse'else enum
    elif mode=='decrement':fn['description']='Remove the specified quantity from this line.'
    elif view=='relative':fn['description']='Set the quantity by adding this adjustment.'
    elif view=='newword':fn['description']='Set absolute quantity for an item'
    elif view=='missing':fn.pop('description',None)
    elif view=='alias':fn['parameters']['properties']['other']={'type':'string'}
    s=m.Loom(dict(environment=dict(policy_view=dict(query=text,tools=tools,max_steps=20),binding={})))
    s.env.gap=0
    s.price_key,s.stock_key='price','in_stock'
    s.roles=shop.roles
    s.items=[m.Item('humidifier','Pumps',1,['material: steel'])]
    if source=='retired':s.items[0].dropped=['material: steel']
    if source=='told':
        s.items[0].musts=[]
        s.items[0].told=['material: steel']
    material='steel'if source in ('right','off','revived','shipping')else'plastic'
    r=dict(shop.items[i],attributes=dict(material=material,color='black'),in_stock=source!='off')
    if source=='shipping':r['shipping']={'material':'plastic'}
    shop.items[i]=deepcopy(r)
    if source=='revived':
        s.absorb(m._restore(dict(r,in_stock=False)))
        r.pop('in_stock')
    elif source=='changed':s.absorb(m._restore(dict(r,attributes=dict(material='steel'))))
    elif source=='sparse':r.pop('attributes')
    s.absorb(m._restore(r))
    if absolute and view!='absent':
        body=deepcopy(s.act(s.role('cart_view'),{})['observation'])
        s.cart_seen_at=s.step
        s.cart_lines=dict(shop.cart)
        s.cart_view=body
        if view=='stale':s.cart_at=s.step+1
        if view=='sentinel':s.cart_seen_at=s.cart_at=-1
        if view=='partial':body.update(lines=[],partial=True)
        if view=='duplicate':body['lines']*=2
        if view=='other':body['lines'].append(dict(item_id='unrelated',quantity=3))
        if view=='bool':body['lines']=[dict(item_id=i,quantity=True)]
        if view=='mismatch':s.cart_lines={i:7}
        if view=='nested':body['lines']=[dict(line=dict(item_id=i,quantity=have))]
        if view=='fee':body.update(shipping=dict(quantity=3))
        if view=='summary':body.pop('lines',None)
    args=dict(item_id=i,quantity=want)
    if not absolute:args['operation']=mode
    growth=want>have if mode=='set'else mode.lower()=='add'
    allowed=not growth or (material=='steel'or source=='retired')and source!='off'
    snapshot=deepcopy(dict(args=args,tool=fn,view=s.cart_view,local=s.cart_lines,seller=shop.cart,at=s.cart_at,seen=s.cart_seen_at,
             attr=s.observed_attrs.get(i),stored=s.record(i),stock=s.stock_key,moves=s.cart_moves(op,args),active=s.items[0].musts+s.items[0].told,
             dropped=s.items[0].dropped,proof=s.review_requirement(i,1,'material: steel',{},0),hold=getattr(s,'edit_hold',None),step=s.step))
    s.act(op,args)
    did=any(x['role']=='cart'for x in shop.actions)
    if not did:assert snapshot['seller']==shop.cart
    return dict(correct=did==allowed,dispatched=did,expected=allowed,growth=growth,before=snapshot,
                seller=shop.cart,actions=shop.actions,step=s.step,hold=s.edit_hold,local=s.cart_lines)
def main(q,z,*arms):
    inputs=cases()
    rows={}
    meta=json.loads((q/'meta.json').read_bytes())
    summary={}
    for arm in ('base',*arms):
        path=q/f'arms/{arm}.py'
        assert E['sha'](path.read_bytes())==meta[arm]['sha256']
        pair=A['FIX']['load'](str(path))
        data=rows[arm]={}
        by=summary[arm]={}
        for key,c in inputs.items():
            w=json.loads(E['pack'](visit(pair,c)))
            ref=rows['base'].get(key,w)
            assert w['before']==ref['before']
            if arm=='base'or ref!=w:data[key]=w
            if arm=='share':assert ref==w,key
            for tag in ('all','op/'+c[0],'src/'+c[3],'view/'+c[4],'grows/'+str(w['growth'])):
                by.setdefault(tag,Counter()).update(n=1,correct=int(w['correct']),lost=int(ref['correct']and not w['correct']),
                   gain=int(not ref['correct']and w['correct']),changed=int(ref!=w),more=int(w['step']>ref['step']),
                   wrong=int(w['dispatched']and not w['expected']),blocked=int(not w['dispatched']and w['expected']))
        print(arm,by['all'],flush=True)
    E['save'](z,'direction',dict(inputs=inputs,rows=rows),dict(programs=meta,by=summary))
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])

"""Vary the timing of the correction. Reproduce the seed and use actual quantity calls."""
from collections import Counter
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy27 import ARM,v
sys.path.insert(0,str(v.HERE.parent/'v22-plan'))
from rank22 import api,LOW,HIGH

def seed(a,kind,n,allowed):
    q,w=api['seed'](a,require=False,steps=10,messages=0)
    q.cart_lines={}
    q.cart_touched=False
    q.max_steps=n
    q.request=q.view['query']='Buy one from category "mugs" with "finish" exactly "matte". Buy the cheapest eligible mug.'
    if kind=='cap':
        q.budget=10
        q.brief.update(budget=10,budget_scope='total')
    def item(sku):
        facts=dict(shape='round',lid='none')
        fresh=reads.count(sku)>=(3 if kind=='delayed' else 2 if kind=='later' else 1)
        if sku==HIGH or kind=='verified' or fresh and allowed and kind!='blank':facts['finish']='matte'
        elif kind not in ('omitted','blank'):facts['finish']='satin'
        return dict(sku=sku,title='Mug',category='mugs',price=9 if sku==LOW else 12,stock=0 if kind=='gone' and sku==HIGH else 3,properties=facts)
    raw=w.respond
    reads=[]
    cart={}
    def answer(path,body):
        response=raw(path,body)
        act=body.get('action') or {}
        if act.get('name')=='inspect':
            sku=act['args']['sku']
            response.data['observation']=item(sku)
            reads.append(sku)
        if act.get('name')=='set_quantity':
            k=act['args']['sku']
            n=act['args']['qty']
            if n:cart[k]=n
            else:cart.pop(k,None)
            response.data['observation']=dict(ok=True,cart=[dict(sku=k,qty=n) for k,n in cart.items()])
        return response
    w.respond=answer
    def read(sku):
        data=q.act('inspect',dict(sku=sku))
        assert data
        q.observe('inspect',data['observation'])
    read(LOW)
    read(HIGH)
    def conflict():return q.field_conflict(LOW,(True,False))
    def eligible():
        return (q.named_rows.get(HIGH)==('mugs','matte') and q.states_needs(HIGH,1)
                and (not q.budget or q.price_of(HIGH)<=q.budget) and not q.process)
    return q,w,cart,reads,read,conflict,eligible

def one(a,kind,n,allowed,mode):
    q,w,cart,reads,read,conflict,eligible=seed(a,kind,n,allowed)
    before=conflict()
    sent=q.act('set_quantity',dict(sku=LOW,qty=1))
    if sent and kind in ('late','after_edit') and q.left()>=2:read(LOW)
    if mode!='control' and sent and conflict() and eligible() and q.left()>=3:
        if mode in ('one','two') and q.left()>=4:read(LOW)
        if mode=='two' and q.left()>=4 and conflict():read(LOW)
        if (conflict() and eligible() and q.left()>=3 and (mode=='blind' or
                reads.count(LOW)>=1+{'one':1,'two':2}[mode] and q.named_rows[LOW][1])):
            left=q.act('set_quantity',dict(sku=LOW,qty=0))
            if left and not cart:q.act('set_quantity',dict(sku=HIGH,qty=1))
    q.act('checkout',{})
    if not q.finished and q.left():q.act('decline',{})
    bought=w.wire[-1][0]=='checkout'
    correct=LOW if allowed else HIGH if kind not in ('cap','gone') else None
    assert q.finished and not w.model and len(w.wire)<=n
    valid=bought and cart=={correct:1}
    return dict(valid=valid,wrong=bought and not valid,done=q.finished,first=before,cart=cart,correct=correct,wire=w.wire,reads=len(reads))

def run():
    data={}
    old=v.c.read(v.HERE.parent/'v24-plan/out/switch24.json')['base']['rows']
    for code,mode in [('base','control'),(ARM,'control'),(ARM,'blind'),(ARM,'one'),(ARM,'two')]:
        a=api['load'](v.write(code))
        a.time=api['Clock']()
        totals=Counter()
        rows={}
        if code=='base' and mode=='control':base=rows
        for kind in ('conflict','omitted','blank','late','after_edit','later','delayed','verified','cap','gone'):
            for n in (4,7,9):
                for allowed in ((True,) if kind=='verified' else (True,False) if kind in ('omitted','blank','late','after_edit','later','delayed') else (False,)):
                    k=f'{kind}/{n}/{allowed}'
                    r=rows[k]=one(a,kind,n,allowed,mode)
                    b=base[k]
                    if mode=='control' and k in old:assert old[k]['wire']==r['wire'] and old[k]['valid']==r['valid'],k
                    totals.update(n=1,valid=r['valid'],wrong=r['wrong'],done=r['done'],changed=r['wire']!=b['wire'],
                        lost=b['valid'] and not r['valid'],added=r['wrong'] and not b['wrong'],gained=not b['valid'] and r['valid'],
                        reads=r['reads']-b['reads'],actions=len(r['wire'])-len(b['wire']))
        data[code if mode=='control' else mode]=dict(rows=rows,totals=totals,sha256=a.source_digest)
    assert data['base']['rows']==data[ARM]['rows']
    return data

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))

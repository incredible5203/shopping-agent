"""Seeded edits under missing, corrected and conflicting details. Use no recorded suffix."""
from collections import Counter
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate24 as v
sys.path.insert(0,str(v.HERE.parent/'v22-plan'))
from rank22 import api,LOW,HIGH

def one(a,kind,n,allowed,mode):
    q,w=api['seed'](a,require=False,steps=10,messages=0)
    q.cart_lines={}
    q.cart_touched=False
    q.max_steps=n
    q.request=q.view['query']='Buy one from category "mugs" with "finish" exactly "matte". Buy the cheapest eligible mug.'
    if kind=='cap':
        q.budget=10
        q.brief.update(budget=10,budget_scope='total')
    def item(sku,refresh=False):
        facts=dict(shape='round',lid='none')
        if sku==HIGH or kind=='verified' or refresh and allowed:facts['finish']='matte'
        elif kind not in ('omitted','blank'):facts['finish']='satin'
        return dict(sku=sku,title='Mug',category='mugs',price=9 if sku==LOW else 12,stock=0 if kind=='gone' and sku==HIGH else 3,properties=facts)
    raw=w.respond
    reads=[]
    def answer(path,body):
        response=raw(path,body)
        act=body.get('action') or {}
        if act.get('name')=='inspect':
            sku=act['args']['sku']
            current=sku in reads and kind!='blank' and (kind!='after_edit' or any(op=='set_quantity' for op,args in w.wire))
            response.data['observation']=item(sku,current)
            reads.append(sku)
        return response
    w.respond=answer
    def read(sku):
        data=q.act('inspect',dict(sku=sku))
        q.observe('inspect',data['observation'])
    read(LOW)
    read(HIGH)
    def conflict():return q.field_conflict(LOW,(True,False))
    first=conflict()
    verify=(mode=='confirm' and first and q.left()>=3 and bool(q.named_rows.get(LOW,('',''))[1])
            and q.named_rows.get(HIGH)==('mugs','matte') and q.states_needs(HIGH,1)
            and (not q.budget or q.price_of(HIGH)<=q.budget))
    if (mode=='inspect' and first and q.left()>=3) or verify:read(LOW)
    pick=LOW
    if mode=='veto' and conflict():pick=None
    if (mode in ('substitute','inspect') or verify) and conflict():
        pick=HIGH if q.named_rows.get(HIGH)==('mugs','matte') and q.states_needs(HIGH,1) else None
    if pick and q.left()>=2:
        sent=q.act('set_quantity',dict(sku=pick,qty=1))
        if sent and pick==LOW and kind in ('late','after_edit') and q.left()>=2:read(LOW)
        q.act('checkout',{})
    if not q.finished and q.left():q.act('decline',{})
    bought=w.wire[-1][0]=='checkout'
    correct=LOW if allowed else HIGH if kind not in ('cap','gone') else None
    assert q.finished and not w.model and len(w.wire)<=n
    return dict(valid=bought and pick==correct,wrong=bought and pick!=correct,done=q.finished,first=first,
                picked=pick,correct=correct,wire=w.wire,reads=len(reads))

def run():
    data={}
    for code,mode in [('base','control'),('CFLTG','control'),('CFLTG','veto'),('CFLTG','substitute'),('CFLTG','inspect'),('CFLTG','confirm')]:
        a=api['load'](v.write(code))
        a.time=api['Clock']()
        totals=Counter()
        rows={}
        if code=='base':base=rows
        for kind in ('conflict','omitted','blank','late','after_edit','verified','cap','gone'):
            for n in (4,7):
                for allowed in ((True,) if kind=='verified' else (True,False) if kind in ('omitted','blank','late','after_edit') else (False,)):
                    k=f'{kind}/{n}/{allowed}'
                    r=rows[k]=one(a,kind,n,allowed,mode)
                    b=base[k]
                    totals.update(n=1,valid=r['valid'],wrong=r['wrong'],done=r['done'],changed=r['wire']!=b['wire'],
                        lost=b['valid'] and not r['valid'],added=r['wrong'] and not b['wrong'],gained=not b['valid'] and r['valid'],
                        reads=r['reads']-b['reads'])
        data[code if mode=='control' else mode]=dict(rows=rows,totals=totals,sha256=a.source_digest)
    assert data['base']['rows']==data['CFLTG']['rows']
    return data

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))

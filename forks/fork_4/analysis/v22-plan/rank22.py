"""Vary the hidden truth behind an identical summary. Is verified-first ranking safe?"""
from collections import Counter
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from panels22 import ARM,e,v
api=e.api
LOW=api['ITEM']
HIGH='CT-704'

def one(a,mode,kind,n,allowed):
    q,w=api['seed'](a,require=False,steps=10,messages=0)
    q.cart_lines={}
    q.cart_touched=False
    q.max_steps=n
    q.request=q.view['query']='Buy one from category "mugs" with "finish" exactly "matte". Buy the cheapest eligible mug.'
    q.roles['search']='find_mugs'
    q.schemas['find_mugs']=api['check'].tool('find_mugs',query='string')['function']['parameters']
    if kind=='cap':
        q.budget=10
        q.brief.update(budget=10,budget_scope='total')
    def item(sku):
        valid={'shape':'round','lid':'none'}
        if sku==HIGH or kind=='verified':valid['finish']='matte'
        return dict(sku=sku,title='Mug',category='mugs',price=9 if sku==LOW else 12,stock=0 if kind=='gone' and sku==HIGH else 3,properties=valid)
    get=w.respond
    def answer(path,body):
        r=get(path,body)
        act=body.get('action') or {}
        if act.get('name')=='inspect':r.data['observation']=item(act['args']['sku'])
        if act.get('name')=='find_mugs':r.data['observation']=dict(results=[item(LOW)])
        return r
    w.respond=answer
    calls=[('inspect',dict(sku=LOW)) if kind=='verified' else ('find_mugs',dict(query='mug'))]
    if kind!='only':calls.append(('inspect',dict(sku=HIGH)))
    for name,args in calls:
        data=q.act(name,args)
        q.observe(name,data['observation'])
    before=q.stated_fit(1)
    rank=q.hr_candidates(1)
    live=[sku for sku in rank if q.named_rows.get(sku)==('mugs','matte') and q.states_needs(sku,1)]
    if mode=='require' or mode=='prefer' and live:
        selected=min(live,key=q.price_of) if live else None
    else:selected=before
    if selected and q.left()>=2:
        q.act('set_quantity',dict(sku=selected,qty=1))
        q.act('checkout',{})
    if not q.finished and q.left():q.act('decline',{})
    bought=w.wire[-1][0]=='checkout'
    correct=LOW if allowed else HIGH if kind not in ('gone','only','cap') else None
    assert q.finished and not w.model and len(w.wire)<=n
    return dict(valid=bought and selected==correct,wrong=bought and selected!=correct,bought=bought,wire=w.wire,
                correct=correct,rank=rank,picker=before,known=live,selected=selected,finished=q.finished)
def run():
    data={}
    for code,mode in [('base','control'),(ARM,'control'),(ARM,'prefer'),(ARM,'require')]:
        a=api['load'](v.write(code))
        a.time=api['Clock']()
        totals=Counter()
        rows={}
        if code=='base':base=rows
        for kind in ('ordinary','cap','gone','only','verified'):
            for n in (4,8):
                for allowed in ((True,) if kind=='verified' else (True,False)):
                    k=f'{kind}/{n}/{allowed}'
                    r=rows[k]=one(a,mode,kind,n,allowed)
                    b=base[k]
                    totals.update(n=1,valid=r['valid'],wrong=r['wrong'],done=r['finished'],changed=r['wire']!=b['wire'],
                                  lost=b['valid'] and not r['valid'],gained=not b['valid'] and r['valid'],added=r['wrong'] and not b['wrong'])
                    if not allowed:assert rows[f'{kind}/{n}/True']['wire']==r['wire']
        data[code if mode=='control' else mode]=dict(rows=rows,totals=totals,sha256=a.source_digest)
    assert data['base']['rows']==data[ARM]['rows']
    return data
if __name__=='__main__':print(json.dumps(run(),sort_keys=True))

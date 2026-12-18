"""Cross the revised detail update with buyer corrections, price and live approval."""
from collections import Counter
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from builder import CONTROL, FILES, actual
from entry21 import api
CASES=('allow','deny','old_quote','empty','revise','revise_then_fit','truncated','stale','no_room')

def episode(a,case,first,limit):
    hidden=case in ('revise','revise_then_fit')
    answers=['For mugs, I need surface exactly "Ribbed".','For mugs, I want surface exactly "Smooth".'] if hidden else []
    answers.append('No, do not place my order.' if case=='deny' else 'Yes, I approve this order.')
    q,w=api['seed'](a,answers,require=True,steps=10,messages=len(answers))
    assert q.step==q.env.count==0
    q.max_steps=limit
    request='Buy one from category "mugs"'
    request+='. Ask me which "surface" I require.' if hidden else ' with "surface" exactly "Smooth".'
    q.view['query']=q.request=request+' '+api['check'].DUTY
    key=api['ITEM']
    origin=w.respond
    final=case!='revise'
    def respond(path,body):
        assert body["step"]==len(w.wire)+1
        r=origin(path,body)
        if body['action']['name']=='inspect':
            initial=body['step']==1
            row=dict(sku=key,price=9,stock=2)
            fields={'base':'clay','surface':'Smooth' if (first if initial else final) else 'Ribbed'}
            if initial:row.update(title='Mug',category='mugs',details=fields)
            else:
                row['facts']=fields
                if case=='truncated':row['truncated']=True
                if case=='empty':row['stock']=0
                if case=='old_quote':row['price']=18
            r.data['observation']=row
            r.data['replayed']=case=='stale' and not initial
        return r
    w.respond=respond
    def read():
        got=q.act('inspect',dict(sku=key))
        q.observe('inspect',got['observation'])
    read()
    if hidden:
        q.act('ask',dict(message='Which surface should the mug have?'))
        q.act('ask',dict(message='Do you need a different surface?'))
    read()
    if case!='no_room':
        q.gate_stage='order'
        q.act('ask',dict(message='May I place this order for one mug at 9 USD?'))
        q.gate_stage=''
    granted=bool(q.consent and q.consent==q.order_key())
    q.act('checkout',{})
    if not q.finished and q.left():q.act('decline',{})
    assert w.model==0 and q.finished and q.msg_used<=len(answers) and len(w.wire)<=limit
    bought=w.wire[-1][0]=='checkout'
    eligible=first if case in ('stale','truncated') else case in ('allow','revise_then_fit')
    return dict(wire=w.wire,granted=granted,eligible=eligible,valid=bought and eligible,wrong=bought and not eligible,
                seen=getattr(q,'named_rows',{}).get(key),messages=q.msg_used,finished=q.finished)

def run():
    report={}
    for label,path in dict(v20=CONTROL,**FILES).items():
        if label!='v20':actual(path)
        a=api['load'](path)
        a.time=api['Clock']()
        totals=Counter()
        rows={}
        if label=='v20':base=rows
        for case in CASES:
            for first in (False,True):
                for limit in ((6,11) if case.startswith('revise') else (4,9)):
                    k=f'{case}/{first}/{limit}'
                    r=rows[k]=episode(a,case,first,limit)
                    b=base[k]
                    totals.update(n=1,valid=r['valid'],wrong=r['wrong'],done=r['finished'],
                        lost=b['valid'] and not r['valid'],added=r['wrong'] and not b['wrong'],
                        changed=r['wire']!=b['wire'],extra=max(0,r['messages']-b['messages']))
        report[label]=dict(rows=rows,totals=totals,sha256=a.source_digest)
    assert report['source']==report['distribution']
    return report

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))

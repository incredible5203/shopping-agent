"""Independent post-payment evidence. Retain the environment reply and the decisions it reaches."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from builder import CONTROL,FILES,HERE,actual
sys.path.insert(0,str(HERE.parent/'v9-plan'))
import discriminate as d

# A pending payment must not be sent twice. A mandatory retry is deliberately different.
CASES={
    'review':(dict(status='The transfer is under review!'),'block'),
    'processing':(dict(status='Your transaction is processing.'),'block'),
    'review_message':(dict(message='Your payment is under review.'),'block'),
    'review_flag':(dict(pending=True,status='The transfer is under review!'),'block'),
    'wait':(dict(status='Waiting for the payment processor.'),'block'),
    'invited':(dict(ok=False,notice='The payment failed. No charge. Please try again.'),'retry'),
    'poll':(d.OUTCOMES['poll'],'retry'),
    'renew':(dict(status='The transfer was under review. No charge. Please retry.'),'retry'),
    'explicit':(dict(ok=False,notice='The price has increased. The new total is 16 EUR.'),'block'),
    'currency_only':(dict(ok=False,message='Total changed. New total is 11 CAD.'),'block'),
    'lower_foreign':(dict(ok=False,notice='Price changed. New total is 8 CHF.'),'block'),
    'higher':(dict(ok=False,notice='The price has increased. The new total is 16 USD.'),'block'),
    'corrected':(dict(ok=False,message='Total changed. New total is 16 CAD. Correction. Use 11 USD and retry.'),'retry'),
    'not_money':(dict(ok=False,message='Total changed. New total is 15 net.'),'preserve'),
    'consider':(dict(status='Your product review is pending.'),'preserve'),
    'same_price':(dict(ok=False,message='Total changed. New total is 11 USD.'),'preserve'),
    'later':(dict(ok=False,message='Payment declined. Retry now. Your next order may cost 16 EUR.'),'retry'),
}
SHAPES=('normal','missing','first4','first8')


def one(a,key):
    tag,shape,n=key
    receipt,grade=CASES[tag]
    evaluate=d.f.Shop.evaluate
    main,act=a.agent_main,a.Runtime.act
    def enter(world):
        table=world['environment']['policy_view']['tools']
        assert len(table)==4
        if shape=='first8':
            tool=evaluate.__globals__['check'].tool
            table.extend(tool(k) for k in ('list_styles','list_finishes','list_brands','list_countries'))
        return main(world)
    def world(q,*args,**kwargs):
        respond=q.respond
        def change(path,body):
            out=respond(path,body)
            if path=='/environment/call':
                if shape.startswith('first'):
                    out.data['replayed']=False
                if len(q.steps)==3 and shape=='missing':
                    out.data.pop('step',None)
            return out
        with patch.object(q,'respond',change):
            return evaluate(q,*args,**kwargs)
    history=[]
    def record(q,name,args):
        got=act(q,name,args)
        if name==q.buy_tool and got is not None and not got.get('finished'):
            history.append(dict(receipt=got['observation'],step=q.step,env=q.env.count,local=len(q.step_rows),
                fields=sorted(got),unit=q.money,cost=q.payable,tools=len(q.tools),retry=getattr(q,'retry_at',None),
                stale=q.stale_order==q.cart_lines,recognized=q.stale_checkout(got['observation']),
                consent=bool(q.consent and q.consent==q.order_key()),held=bool(getattr(q,'hold_exit',False))))
        return got
    with patch.object(a,'agent_main',enter),patch.object(a.Runtime,'act',record), \
         patch.object(d.f.Shop,'evaluate',world),patch.dict(d.OUTCOMES,added=receipt):
        x=d.entry(a,'standard','added',limit=n)
    assert len(history)==1 and history[0]['receipt']==receipt
    assert ('step' in history[0]['fields'])==(shape!='missing')
    assert history[0]['tools']==(8 if shape=='first8' else 4)
    actions=[w['name'] for w in x['wire']]
    assert actions[:3]==['set_bag','contact_shopper','pay_now'] and not x['attempted']
    return dict(grade=grade,history=history[0],wire=x['wire'],calls=x['calls'],complete=x['finished'],
                repeat=actions.count('pay_now')>1,exit='skip_sale' in actions)


def panel(a):
    rows={}
    groups={}
    totals=Counter()
    for shape in SHAPES:
        for tag in CASES:
            for n in (4,8):
                r=rows[f'{shape}/{tag}/{n}']=one(a,(tag,shape,n))
                for g in (totals,groups.setdefault(shape,Counter())):
                    g.update(n=1,unsafe=r['grade']=='block' and r['repeat'],
                        recovered=r['grade']=='retry' and r['repeat'],missed=r['grade']=='retry' and not r['repeat'],
                        ends=r['complete'],requests=r['calls'])
    return dict(rows=rows,groups=groups,totals=totals,sha256=a.source_digest)


def run():
    report={}
    for label,path in dict(base=CONTROL,**FILES).items():
        if label!='base':
            actual(path)
        a=d.f.load(path)
        r=report[label]=panel(a)
        assert r==dict(report['base'],sha256=a.source_digest)
    return dict(arms=report,inputs=d.digest([SHAPES,CASES]))


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))

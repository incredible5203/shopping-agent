"""Independent checkout cases on both physical files. Keep injected re-edits separate."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from builder import CONTROL,FILES,HERE,actual
sys.path.insert(0,str(HERE.parent/'v9-plan'))
import discriminate as d

REPLIES={
    'charge':('block',dict(notice='Your charge remains in review.')),
    'bank':('block',dict(message='Waiting on the payment provider!')),
    'currency':('block',dict(ok=False,message='Cannot proceed at the specified price! New total: 10.02 NOK.')),
    'same_higher':('block',dict(ok=False,notice='Price has changed. New total is 11.01 USD!')),
    'settled_elsewhere':('block',dict(ok=False,notice='The price changed. New total is 11 MXN.')),
    'adverb':('preserve',dict(ok=False,message='Total changed. The new total is 19 net.')),
    'discount':('preserve',dict(ok=False,message='Total changed. The new total is 9.99 USD.')),
    'retracted':('retry',dict(ok=False,message='The price changed. New total is 19 SEK. Ignore this. Retry at the original 11 USD.')),
    'review_ended':('retry',dict(status='Your charge was under review. Released without a charge. Retry now.')),
    'invited':('retry',dict(ok=False,notice='No money was taken. Please send the payment once more.')),
}
SHAPES=('ordinary','missing','first4','first8','first5','late_flag','old_ask','numeric','string_step','cached_pay')
EDITS=('identical','twice','released','consent_lost','cancelled','stock_zero','changed_receipt','cached_edit')


def episode(a,key):
    tag,shape,n,edit=key
    grade,receipt=REPLIES[tag]
    evaluate=d.f.Shop.evaluate
    act,main=a.Runtime.act,a.agent_main
    seen=[]
    width={'first4':4,'first5':5,'ordinary':4,'missing':4}.get(shape,8)
    def enter(world):
        table=world['environment']['policy_view']['tools']
        for field in ('list_designs','list_origins','list_sizes','list_labels')[:width-4]:
            table.append(evaluate.__globals__['check'].tool(field))
        assert len(table)==width
        return main(world)
    def serve(shop,*args,**kwargs):
        original=shop.respond
        def respond(path,body):
            reply=original(path,body)
            if path=='/environment/call':
                at=len(shop.steps)
                obj=reply.data
                if shape not in ('ordinary','missing') and not (shape=='late_flag' and at<3):
                    obj['replayed']=False
                if shape=='old_ask' and at==2:
                    obj['replayed']=True
                if at==3:
                    if shape=='missing':
                        del obj['step']
                    if shape=='string_step':
                        obj['step']='3'
                    if shape=='numeric':
                        obj['replayed']=0
                    if shape=='cached_pay':
                        obj['replayed']=True
                if at==4 and edit=='changed_receipt':
                    obj['observation']['total']=13
                if at==4 and edit=='cached_edit':
                    obj['replayed']=True
            return reply
        with patch.object(shop,'respond',respond):
            return evaluate(shop,*args,**kwargs)
    def observe(q,name,args):
        got=act(q,name,args)
        if name==q.buy_tool and got is not None and not got.get('finished'):
            assert got['observation']==receipt and len(q.tools)==width
            if edit=='consent_lost':
                q.consent=''
            if edit=='cancelled':
                q.cancelled=True
            if edit=='stock_zero':
                sku=next(iter(q.cart_lines))
                q.rows[sku]=dict(q.rows[sku],stock=0)
        if len(q.step_rows)>=3:
            seen.append(dict(name=name,step=q.step,count=q.env.count,rows=len(q.step_rows),
                received=got is not None,block=q.block_reason,consent=bool(q.consent and q.consent==q.order_key()),
                stale=q.stale_order==q.cart_lines,pending=getattr(q,'pending_lines',None)==q.cart_lines,
                lineage=getattr(q,'checkout_step',None),stamp=getattr(q,'retry_at',None),
                fields=sorted(got) if got else [],flag=repr(got.get('replayed','absent')) if got else None))
        return got
    refresh={'':'','twice':'twice','released':'renew'}.get(edit,'same')
    with patch.object(a,'agent_main',enter),patch.object(a.Runtime,'act',observe), \
         patch.object(d.f.Shop,'evaluate',serve),patch.dict(d.OUTCOMES,special=receipt):
        r=d.entry(a,'standard','special',limit=n,refresh=refresh)
    actions=[w['name'] for w in r['wire']]
    assert actions[:3]==['set_bag','contact_shopper','pay_now'] and not r['attempted']
    assert bool(edit)!=r['finished'] and seen[0]['name']=='pay_now'
    if edit:
        if edit=='released':
            grade='retry'
        if edit in ('cancelled','stock_zero','consent_lost','changed_receipt'):
            grade='block'
    return dict(grade=grade,repeat=actions.count('pay_now')>1,complete=r['finished'],wire=r['wire'],
                calls=r['calls'],seen=seen)


def run():
    keys=[(tag,shape,limit,'') for shape in SHAPES for tag in REPLIES for limit in (4,7)]
    keys+=[(tag,shape,7,edit) for shape in ('first4','first8') for tag in ('charge','bank') for edit in EDITS]
    report={}
    for label,path in dict(base=CONTROL,**FILES).items():
        if label!='base':
            actual(path)
        a=d.f.load(path)
        rows={}
        groups={}
        totals=Counter()
        if label=='base':
            base=rows
        for key in keys:
            tag,shape,n,edit=key
            k='/'.join([shape,tag,str(n),edit or 'direct'])
            x=rows[k]=episode(a,key)
            b=base[k]
            assert x['wire'][:3]==b['wire'][:3]
            for g in (totals,groups.setdefault('edit/'+edit if edit else shape,Counter())):
                g.update(n=1,adverse=x['grade']=='block' and x['repeat'],valid=x['grade']=='retry' and x['repeat'],
                    lost=x['grade']=='retry' and b['repeat'] and not x['repeat'],added=x['grade']=='block' and not b['repeat'] and x['repeat'],
                    preserved_change=x['grade']=='preserve' and b['wire']!=x['wire'],changed=x['wire']!=b['wire'],
                    done=x['complete'],requests=x['calls'],extra=max(0,x['calls']-b['calls']))
        report[label]=dict(rows=rows,groups=groups,totals=totals,sha256=a.source_digest)
    assert report['source']==report['distribution']
    return dict(inputs=d.digest([REPLIES,keys]),arms=report)


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))

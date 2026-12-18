"""Observe each v13 effect from agent_main through a prescribed competing terminal proposal."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, HERE, plan, v
sys.path.insert(0,str(HERE.parent/'v9-plan'))
import discriminate as d

WARNING='Closing the store will reverse the pending payment.'
PENDING=dict(pending=True,status='Payment pending.')
CONFIRMED=dict(payment_status='captured')


def observe(a, label):
    a.time=d.f.Clock()
    a._PACE.at=0
    limit=3 if label=='L' else 8
    duty=dict(step=d.f.DUTY,when='order',messages=1,reply=True)
    shop=d.f.Shop(a,d.f.DUTY,[duty],d.ANSWERS['short' if label=='V' else 'standard'],limit)
    original,act=shop.respond,a.Runtime.act
    wire=[]
    states=[]
    excess=[]
    def respond(path,body):
        if path!='/environment/call':
            return original(path,body)
        n=len(wire)+1
        if n>limit:
            excess.append(body['action']['name'])
            raise d.Boundary()
        wire.append([body['step'],body['action']])
        # Only E supplies a store that accepts the transmitted rollback ordinal.
        # Keep the outbound value and model its acknowledgement explicitly.
        if body['step']!=n:
            assert label=='E' and n>=4 and body['step']==n-1
        result=original(path,dict(body,step=n))
        data=result.data
        data['step']=body['step']
        if label=='U':
            data['replayed']=False
        if n==1:
            if label=='C':
                data['observation']['currency']='EUR'
            if label=='N':
                data['observation'].pop('currency')
            if label=='Q':
                data['observation']['cart']=[dict(body['action']['args'],qty=1.0)]
            if label in 'EV':
                data['terms']=WARNING
            if label=='V':
                data.pop('step')
        if n==3:
            data.update(finished=False,observation=CONFIRMED.copy() if label in 'CNQU' else PENDING.copy())
            if label in 'EL':
                data['step']=2
            if label=='M':
                data.pop('step')
                data['observation']['message']=WARNING
        if label=='E' and n==4:
            data['terms']=WARNING
        if label in 'VM' and n>3 and shop.steps[-1]=='pay_now':
            data.update(finished=False,observation=PENDING.copy())
            if label=='M':
                data['observation']['message']=WARNING
        return result
    def mark(q):
        states.append(dict(stale=q.stale_order==q.cart_lines,position=len(q.step_rows),left=q.left(),
                           decline=getattr(q,'decline_at',None),terminal=getattr(q,'terminal_at',None),
                           reversal=getattr(q,'reversal_at',None),receipt=getattr(q,'receipt_at',None),
                           delivered=getattr(q,'delivered_at',None),spent=getattr(q,'order_budget_spent',False)))
    def follow(q,name,args):
        got=act(q,name,args)
        if got is not None and name=='pay_now' and len(wire)==3:
            mark(q)
            if label in 'EM':
                act(q,'set_bag',dict(sku=shop.product['sku'],qty=1))
                mark(q)
            if label in 'VM':
                act(q,'pay_now',{})
                mark(q)
            command='skip_sale' if label in 'VML' else 'pay_now'
            act(q,command,{})
            raise d.Boundary()
        return got
    shop.respond=respond
    with patch.object(a.Runtime,'act',follow):
        try:
            shop.evaluate('permission',True)
        except d.Boundary:
            pass
    assert shop.steps[:3]==['set_bag','contact_shopper','pay_now'] and shop.messages==[d.f.QUESTION]
    assert len(wire)<=limit and states
    return dict(initial=d.digest(wire[:3]),actions=shop.steps,ordinals=[n for n,_ in wire],
                calls=shop.calls,states=states,attempted_beyond_limit=excess)


def run():
    report={}
    for name,path in dict(base=CONTROL,**FILES).items():
        if name!='base':
            builder.actual(path)
        a=d.f.load(path)
        assert path.samefile(a.__file__) and a.source_digest==(v.PIN if name=='base' else plan.PIN)
        rows=report[name]={}
        for label in plan.ARM:
            rows[label]=r=observe(a,label)
            print(name,label,r['actions'],r['attempted_beyond_limit'],r['states'][-1],file=sys.stderr)
    assert report['source']==report['distribution']
    for label,r in report['source'].items():
        control=report['base'][label]
        assert control['initial']==r['initial'] and r['calls']==control['calls']
        assert not r['attempted_beyond_limit']
        if label=='L':
            assert control['attempted_beyond_limit']==['skip_sale'] and r['states'][0]['spent']
        else:
            assert r['actions']==control['actions'][:-1]
            assert control['actions'][-1]==('skip_sale' if label in 'VM' else 'pay_now')
    return report


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))

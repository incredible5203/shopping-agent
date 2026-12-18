"""Observe each new guard and its competing action from the ordinary public entry."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, HERE, plan, v
sys.path.insert(0,str(HERE.parent/'v9-plan'))
import discriminate as d

NOTICE=dict(pending=True,status='Transfer pending.',notice='Leaving the store will reverse the payment.')
PAID=dict(payment_status='captured')
RESULTS={
    'D':dict(ok=False,notice='The item has been discontinued.',detail='Permanently removed.'),
    'K':dict(ok=False,status='Transaction failed. You must now leave the store.'),
    'T':dict(pending=True,status='Transfer pending.',message='No further commands are allowed.'),
    'V':NOTICE,
    'R':dict(NOTICE,message='Never resubmit.'),
    'H':PAID,
    'L':dict(ok=False,message='Please recheck the basket.'),
    'poll':d.OUTCOMES['poll'],
    'invited':d.OUTCOMES['invited'],
    'corrected':PAID,
    'changed_warning':NOTICE,
}
CONTROLS=('poll','invited','corrected','changed_warning','corrected_charge','withdrawn')


def observe(a,case):
    a.time=d.f.Clock()
    a._PACE.at=0
    limit=4 if case=='L' else 8
    duty=dict(step=d.f.DUTY,when='order',messages=1,reply=True)
    shop=d.f.Shop(a,d.f.DUTY,[duty],d.ANSWERS['hold' if case=='withdrawn' else 'standard'],limit)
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
        if body['step']!=n:
            assert case=='L' and n==4 and body['step']==n-1
        result=original(path,dict(body,step=n))
        data=result.data
        data.update(step=body['step'],replayed=False)
        if n==1 and case in ('A','corrected_charge'):
            terms='You will be charged 11 CAD.'
            if case=='corrected_charge':
                terms+=' Correction. Your card will be charged 11 USD.'
            data['observation'].update(currency='CAD',terms=terms)
        if n==3 and case in RESULTS:
            data.update(finished=False,observation=RESULTS[case].copy())
            if case=='L':
                data['step']=2
        if n>3 and shop.steps[-1]=='pay_now' and case in ('V','R','changed_warning'):
            repeated=RESULTS[case].copy()
            if case=='changed_warning':
                repeated=dict(ok=False,notice='Payment failed. You must now exit.')
            data.update(finished=False,observation=repeated)
        if n==4 and case=='corrected':
            data['observation']['notice']='Previous payment was rejected. No charge. The order can now be resubmitted.'
        return result
    def mark(q):
        states.append(dict(stale=q.stale_order==q.cart_lines,position=len(q.step_rows),left=q.left(),
                           decline=getattr(q,'decline_at',None),stop=getattr(q,'delivery_stop',None),
                           consent=bool(q.consent),denied=bool(q.denied_key),warning=getattr(q,'warning_at',None),
                           paid=(getattr(q,'paid_delivery',None) or (None,))[0],
                           lag=getattr(q,'delayed_order_step',None),spent=getattr(q,'order_budget_spent',False)))
    def follow(q,name,args):
        got=act(q,name,args)
        if got is None:
            return got
        if name=='contact_shopper':
            mark(q)
        if name=='pay_now' and len(wire)==3 and case in RESULTS:
            mark(q)
            if case in ('H','L','R','corrected'):
                act(q,'set_bag',dict(sku=shop.product['sku'],qty=1))
                mark(q)
            if case in ('V','R','changed_warning'):
                act(q,'pay_now',{})
                mark(q)
            if case in ('V','R','L','changed_warning'):
                act(q,'skip_sale',{})
            else:
                act(q,'pay_now',{})
                if case in ('K','T') and len(wire)==3:
                    act(q,'skip_sale',{})
            raise d.Boundary()
        return got
    shop.respond=respond
    with patch.object(a.Runtime,'act',follow):
        try:
            result=shop.evaluate('permission',True)
            assert not result['errors']
        except d.Boundary:
            pass
    assert shop.steps[:2]==['set_bag','contact_shopper'] and shop.messages==[d.f.QUESTION]
    assert len(wire)<=limit and states
    return dict(initial=d.digest(wire[:2 if case=='A' else 3]),actions=shop.steps,
                wire=d.digest(wire),ordinals=[n for n,_ in wire],calls=shop.calls,states=states,
                attempted_beyond_limit=excess)


def check(report):
    assert report['source']==report['distribution']
    for case,r in report['source'].items():
        old=report['base'][case]
        assert old['initial']==r['initial'] and r['calls']==old['calls'],case
        assert not r['attempted_beyond_limit']
        state=r['states'][-1]
        if case in CONTROLS:
            for field in ('actions','ordinals','wire'):
                assert r[field]==old[field],(case,field)
            if case in ('poll','invited','corrected'):
                assert r['actions'].count('pay_now')==2
            elif case=='changed_warning':
                assert r['actions'][-1]=='skip_sale'
            elif case=='withdrawn':
                assert 'pay_now' not in r['actions']
            else:
                assert r['actions'][-1]=='pay_now'
        elif case=='A':
            assert not state['consent'] and state['denied'] and old['states'][-1]['consent']
            assert old['actions'][-1]=='pay_now' and r['actions'][-1]=='skip_sale'
        elif case=='L':
            assert old['attempted_beyond_limit']==['skip_sale'] and state['spent'] and state['left']==0
            assert state['lag']==4 and r['wire']==old['wire']
        elif case=='K':
            assert state['stale'] and r['actions'][-1]=='skip_sale' and old['actions'][-1]=='pay_now'
        else:
            assert r['actions']==old['actions'][:-1],case
            assert old['actions'][-1]==('skip_sale' if case in ('V','R') else 'pay_now')
            if case=='T':
                assert state['stop']==3 and state['position']==3
            if case in ('D','H'):
                assert state['stale'] and not old['states'][-1]['stale']
            if case=='H':
                assert state['paid']==4
            if case in ('V','R'):
                assert state['decline']==state['position']==(4 if case=='V' else 5)


def run():
    report={}
    for name,path in dict(base=CONTROL,**FILES).items():
        if name!='base':
            builder.actual(path)
        a=d.f.load(path)
        assert path.samefile(a.__file__) and a.source_digest==(v.PIN if name=='base' else plan.PIN)
        rows=report[name]={}
        for label in tuple(plan.ARM)+CONTROLS:
            rows[label]=r=observe(a,label)
            print(name,label,r['actions'],r['attempted_beyond_limit'],r['states'][-1],file=sys.stderr)
    check(report)
    return report


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))

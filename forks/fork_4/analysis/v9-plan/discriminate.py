"""Compare payment state, response sequence and unchanged cart confirmations locally."""
from collections import Counter
import json
from pathlib import Path
import runpy
import sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import v9_arms as v
import anatomy
c=v.c
f=runpy.run_path(str(v.HERE.parent/'v7-build/trace.py'))['f']
ANSWERS={
    'standard':'Yes, please place this order.',
    'short':'Yes, please.',
    'sure':'Sure, go ahead.',
    'compound':'Yes, go ahead and place the order.',
    'exact':'Place this order if the total is exactly 11 USD.',
    'limited':'Buy it if the total stays below 12 USD.',
    'ceiling':'I approve this order if the total is below 12 USD.',
    'equal':'I approve this order if the total is below 11 USD.',
    'contradiction':'Sure, go ahead, but do not pay yet.',
    'hold':'Not yet.',
}
OUTCOMES={
    'flag':dict(pending=True),
    'progress':dict(pending=True,status='The transaction remains in progress. Never resubmit.'),
    'text':dict(status='Your payment is under review.'),
    'ban':dict(ok=False,notice='Submitted to your bank. Do not retry.'),
    'withdrawn':dict(ok=False,notice='The item has been discontinued.'),
    'higher':dict(ok=False,message='The price has increased. The new total is 14 USD.'),
    'invited':dict(ok=False,notice='Payment declined. No charge. Please try again.'),
    'poll':dict(pending=True,notice='Call pay_now to poll this payment. This cannot charge twice.'),
    'success':None,
}
class Boundary(BaseException):
    pass

def entry(a,answer,outcome,limit=8,reported=3,refresh=''):
    a.time=f.Clock()
    a._PACE.at=0
    duty=dict(step=f.DUTY,when='order',messages=1,reply=True)
    shop=f.Shop(a,f.DUTY,[duty],ANSWERS[answer],limit)
    original=shop.respond
    act=a.Runtime.act
    wire=[]
    state=[]
    attempted=[]
    def respond(path,body):
        if path=='/environment/call' and reported!=3 and len(wire)==3:
            attempted.append(body['action']['name'])
            raise Boundary()
        result=original(path,body)
        if path=='/environment/call':
            name=body['action']['name']
            wire.append(body['action'])
            if len(wire)==3 and name=='pay_now' and outcome!='success':
                result.data.update(finished=False,step=reported,observation=OUTCOMES[outcome].copy())
            if name=='set_bag' and len(wire)>3:
                obs=result.data['observation']
                if refresh=='renew':
                    obs['notice']='Previous payment was rejected. No charge. The order can now be resubmitted.'
                if refresh=='opaque':
                    obs['extra']='awaiting review'
        return result
    def track(q,name,args):
        got=act(q,name,args)
        if name=='pay_now' and len(wire)==3 and got is not None:
            def snapshot():
                state.append(dict(stale=q.stale_order==q.cart_lines,held=bool(getattr(q,'hold_exit',False)),
                                   consent=bool(q.consent),key_current=q.consent==q.order_key()))
            snapshot()
            if refresh:
                for _ in range(2 if refresh=='twice' else 1):
                    q.act('set_bag',dict(sku=shop.product['sku'],qty=1))
                    snapshot()
                q.act('pay_now',{})
                raise Boundary()
        return got
    shop.respond=respond
    completed=False
    with patch.object(a.Runtime,'act',track):
        try:
            result=shop.evaluate('permission',True)
            assert not result['errors']
            completed=result['finished']
        except Boundary:
            pass
    assert len(wire)<=limit and shop.messages==[f.QUESTION]
    assert all(not call['args'] for call in wire if call['name'] in ('skip_sale','pay_now'))
    return dict(wire=wire,attempted=attempted,calls=shop.calls,finished=completed,state=state)

def cases():
    for answer in ANSWERS:
        for mode in OUTCOMES:
            for n in (3,4,8):
                yield ('entry',answer,mode,str(n)),dict(answer=answer,outcome=mode,limit=n)
    for answer in ('standard','short','sure'):
        for mode in ('flag','progress','text','ban','withdrawn','higher','invited','poll'):
            for refresh in ('same','twice','renew','opaque'):
                yield ('refresh',answer,mode,refresh),dict(answer=answer,outcome=mode,refresh=refresh)
            for step in (2,4,'3'):
                yield ('clock',answer,mode,str(step)),dict(answer=answer,outcome=mode,reported=step)

def measure(arm):
    path=v.write(arm)
    a=f.load(path)
    assert a.source_digest==c.info(v.variant(arm))['sha256']
    records={key:entry(a,**params) for key,params in cases()}
    assert len(records)==438
    return records

def digest(rows):
    return c.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()

def summarize(arm,records,base):
    stats={}
    for key,obs in records.items():
        group,answer,outcome,tag=key
        prior=base[key]
        def paid(row):
            return sum(w['name']=='pay_now' for w in row['wire'])+row['attempted'].count('pay_now')
        n,m=paid(prior),paid(obs)
        row=stats.setdefault(group,Counter())
        row['observations']+=1
        row['requests']+=obs['calls']
        row['prior_payment_prefix_changes']+=int(prior['wire'][:3]!=obs['wire'][:3])
        row['requests_increased']+=int(obs['calls']>prior['calls'])
        row['invited_lost']+=int(outcome in ('invited','poll') and n>=2 and m<2)
        row['prior_completion_lost']+=int(prior['finished'] and not obs['finished'])
        row['changed_actions']+=int(prior['wire']!=obs['wire'] or prior['attempted']!=obs['attempted'])
        row['new_initial_payment']+=int(n==0 and m>0)
        if outcome in ('invited','poll') or (group=='refresh' and tag=='renew' and outcome in ('flag','progress','text')):
            row['required_repeats']+=int(n>=2)
            row['required_lost']+=int(n>=2 and m<2)
        elif group=='refresh' and (tag in ('opaque','renew') or outcome in ('withdrawn','higher')):
            row['ungraded_changes']+=int(n!=m)
        elif outcome!='success':
            row['adverse_repeat']+=int(m>=2)
            row['prevented']+=int(n>=2 and m<2)
            row['new_adverse_repeat']+=int(m>=2 and n<2)
        if group=='clock':
            row['next_transmission_attempted']+=bool(obs['attempted'])
        if answer in ('equal','contradiction','hold'):
            assert n==m==0,key
    return dict(**c.info(v.variant(arm)),digest=digest(list(records.values())),groups=stats)

def run(arms):
    base=measure('base')
    reports={}
    for arm in ['base']+arms:
        obs=base if arm=='base' else measure(arm)
        reports[arm]=summarize(arm,obs,base)
        if arm in ('base','SEWC') or arm==arms[-1]:
            reports[arm]['examples']={'/'.join(k):obs[k] for k in [
                ('refresh','standard','flag','same'),('refresh','standard','flag','renew'),
                ('clock','standard','flag','2'),('entry','sure','higher','8')]}
        print(arm,reports[arm]['groups'],file=sys.stderr,flush=True)
    return reports

if __name__=='__main__':
    print(json.dumps(run(sys.argv[1:]),sort_keys=True,indent=2))

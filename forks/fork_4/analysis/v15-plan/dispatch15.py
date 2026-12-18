"""Fixed service contracts, ordinary entry decisions and prescribed edit continuations."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy15 import v,ARM
sys.path.insert(0,str(v.HERE.parent/'v14-plan'))
import scope14 as s
from scope14 import d

# Incidental mentions and positive recovery instructions must never become stops.
FORMS={
    'failed':dict(ok=False,notice='Transaction failed. You must now close this session!'),
    'ending':dict(ok=False,message='Your checkout failed! You must leave the store.'),
    'one':dict(pending=True,status='Transfer pending. No further commands are permitted.'),
    'two':dict(ok=False,error='Your payment is under review! Do not make any additional requests!'),
    'three':dict(ok=False,notice='Payment in progress. Never retry. No further calls are allowed.'),
    'regular':s.contracts['halt'],
    'explicit':dict(ok=False,notice='Charge in progress. Never retry. Do not send further commands.'),
    'poll':d.OUTCOMES['poll'],
    'retry':dict(ok=False,notice='Checkout failed. Please retry to finish.'),
    'reopen':dict(ok=False,message='Payment failed. You must now exit. Correction. You may retry this order.'),
    'exception':dict(pending=True,notice='Payment pending. No further actions are allowed. Exception. Please check the status.'),
    'other':dict(ok=False,notice='The display failed. Do not leave. Please try again.'),
    'question':dict(ok=False,notice='Payment failed. You must now exit?'),
    'mixed':dict(ok=False,status='Transaction failed. You must now exit.',terms='Please try again.'),
    'ambiguous':dict(pending=True,ok=False,message='Payment pending. No further actions are allowed.'),
    'wrong_type':dict(pending=1,notice='Payment pending. No further actions are allowed.'),
    'flag':dict(ok=0,notice='Payment failed. You must now close the session.'),
    'invite':d.OUTCOMES['invited'],
    'accepted':dict(payment_status='captured'),
    'warning':s.warning,
    'ban':s.bans,
    'sale':None,
}
END=('failed','ending')
STOP=('one','two','three','regular','explicit')


def cases():
    for form in FORMS:
        for mode in ('direct','omitted','first'):
            for budget in (4,8):
                yield ('entry',form,mode,budget,'standard','')
    for form in ('failed','one','three','poll','sale'):
        for mode in ('direct','omitted','first'):
            for answer in ('hold','limited','short','contradiction'):
                yield ('authority',form,mode,8,answer,'')
            for n in (3,5):
                yield ('budget',form,mode,n,'standard','')
        for mode in ('lag','excess','typed','cached','missing_prefix','mixed_prefix','extra','five'):
            yield ('shape',form,mode,8,'standard','')
    for form in ('regular','one','three','failed','accepted','warning','ban'):
        for edit in ('same','twice','renew','close','opaque','numeric'):
            for action in ('pay_now','skip_sale'):
                yield ('continuation',form,'first',8,action,edit)


def observe(a,key):
    group,form,mode,budget,answer,edit=key
    a.time=d.f.Clock()
    a._PACE.at=0
    duty=dict(step=d.f.DUTY,when='order',messages=1,reply=True)
    shop=d.f.Shop(a,d.f.DUTY,[duty],d.ANSWERS['standard' if edit else answer],budget)
    wire,states,extra=[],[],[]
    original,act,entry=shop.respond,a.Runtime.act,a.agent_main
    def enter(world):
        if mode=='five':
            table=world['environment']['policy_view']['tools']
            table.append(d.f.Shop.evaluate.__globals__['check'].tool('list_departments'))
        return entry(world)
    def respond(route,body):
        if route!='/environment/call':
            return original(route,body)
        n=len(wire)+1
        if n>budget or body['step']!=n:
            extra.append([body['step'],body['action']['name']])
            raise d.Boundary()
        wire.append([body['step'],body['action']])
        result=original(route,body)
        data=result.data
        if mode in ('first','five','cached','missing_prefix','mixed_prefix','extra') and not (mode=='missing_prefix' and n<3):
            data.update(replayed=mode=='cached' and n==3 or mode=='mixed_prefix' and n==2)
        if n==3 and shop.steps[-1]=='pay_now' and FORMS[form] is not None:
            data.update(finished=False,observation=FORMS[form].copy())
            if mode=='omitted':
                data.pop('step')
            if mode in ('lag','excess','typed'):
                data['step']={'lag':2,'excess':budget+2,'typed':'3'}[mode]
            if mode=='extra':
                data['terms']='Check for an updated outcome.'
        if n>3 and shop.steps[-1]=='set_bag':
            o=data['observation']
            if edit=='renew':
                o['notice']='Previous payment was rejected. No charge. The order can now be resubmitted.'
            elif edit=='close':
                o['notice']='The earlier restriction has ended. Close this session now.'
            elif edit=='opaque':
                o['info']='Please review.'
            elif edit=='numeric':
                o['total']=float(o['total'])
        return result
    def watch(q,name,args):
        got=act(q,name,args)
        if got is None:
            return got
        if len(wire)>=3:
            states.append(dict(left=q.left(),stale=q.stale_order==q.cart_lines,
                        stop=getattr(q,'delivery_stop',None),position=len(q.step_rows),
                        held=getattr(q,'hold_exit',False),step=q.step))
        if edit and name=='pay_now' and len(wire)==3:
            for _ in range(2 if edit=='twice' else 1):
                act(q,'set_bag',dict(sku=shop.product['sku'],qty=1))
            act(q,answer,{})
            raise d.Boundary()
        return got
    shop.respond=respond
    completed=False
    bounded=False
    with patch.object(a,'agent_main',enter),patch.object(a.Runtime,'act',watch):
        try:
            row=shop.evaluate('permission',True)
            assert not row['errors'],(key,row)
            completed=bool(row['finished'])
        except d.Boundary:
            bounded=True
    assert len(wire)<=budget and shop.messages==[d.f.QUESTION]
    assert all(not c['args'] for _,c in wire if c['name'] in ('pay_now','skip_sale'))
    return dict(actions=shop.steps,wire=d.digest(wire),prefix=d.digest(wire[:3]),calls=shop.calls,
                completed=completed,bounded=bounded,extra=extra,states=states)


def run(arms):
    out={}
    for arm in ('base',*arms):
        path=v.write(arm)
        a=d.f.load(path)
        rows={k:observe(a,k) for k in cases()}
        if arm=='base':
            baseline=rows
        groups={}
        changes=Counter()
        examples={}
        for key,r in rows.items():
            group,form,mode,budget,answer,edit=key
            b=baseline[key]
            assert b['prefix']==r['prefix'],key
            n,p=r['actions'].count('pay_now'),b['actions'].count('pay_now')
            closed='skip_sale' in r['actions']
            before='skip_sale' in b['actions']
            changed=r['wire']!=b['wire']
            target=(group in ('entry','budget','authority') and answer in ('standard','short') and budget>3 and
                    (form in END and mode in ('direct','omitted') or form in STOP and mode=='first'))
            at_stop=form in STOP and mode=='first' and bool(n) and not edit
            protected=(not target and not edit) or edit in ('renew','close','numeric','opaque') or edit and form not in STOP
            stats=groups.setdefault(group,Counter())
            stats.update(n=1,changed=changed,requests=r['calls'],extra_requests=max(r['calls']-b['calls'],0),
                 saved_requests=max(b['calls']-r['calls'],0),prefix_loss=b['prefix']!=r['prefix'],
                 protected=int(bool(protected)),protected_changed=int(bool(protected and changed)),
                 new_payment=max(n-p,0),removed_retries=max(p-n,0),newly_open=int(b['completed'] and not r['completed']),
                 forbidden_stop=int(at_stop and (n>1 or closed)),recovered_close=int(form in END and n and closed and not before),
                 lost_close=int(form in END and before and not closed),support_lost=int(form in ('poll','invite','retry','reopen','other') and n<p),
                 lost_correction=int(edit in ('renew','close') and b['actions'][-1]==answer and r['actions'][-1]!=answer),
                 negative_remaining=int(any(x['left']<0 for x in r['states'])),attempts=len(r['extra']),
                 completed=int(r['completed']),edits=r['actions'].count('set_bag'),payments=n)
            if r!=b:
                changes['/'.join((group,mode,form,edit or answer))]+=1
            if (group=='entry' and budget==8 and form in ('one','failed','poll','retry') or
                group=='shape' and form=='failed' and mode=='excess' or
                edit in ('same','renew') and answer=='pay_now' and form=='regular'):
                examples['/'.join(map(str,key))]=r
        out[arm]=dict(**v.c.info(path.read_text()),digest=d.digest(list(rows.values())),groups=groups,
                      changes=changes,examples=examples)
        print(arm,[(g,t['changed'],t['protected_changed'],t['extra_requests']) for g,t in groups.items()],file=sys.stderr,flush=True)
    return out


if __name__=='__main__':
    print(json.dumps(run(sys.argv[1:]),sort_keys=True,indent=2))

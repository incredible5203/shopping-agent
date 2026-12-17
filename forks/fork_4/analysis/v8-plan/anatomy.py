"""Index shared decision state and trace the first changed dispatch under each proposal."""
import ast
from collections import Counter
import json
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import capacity as c
import economy
import dependencies as indexer
build=runpy.run_path(str(c.HERE/'retry/retry.py'))['build']
fields="""pending_us calls no_credit overrun call_denied cost local_skips hold_exit limited_order
retry_at stale_order cart_lines cart_view cart_seen_at payable money consent denied_key _once
step_rows msg_used gate_stage process buys refused_at cancelled stop_key rows full verdicts""".split()
methods="""issue account can_model check_bill funds_due think send carry act is_buy is_refuse gate gate_due
basket_ok choice_ready order_question grants withdrawn limited simple_sale stale_checkout message_evidence
direct_result direct_order simple_view order_key stopped end_episode finish decline_now hr_turn_finish
run_calls call_reply cart_moves notation_swap same_stated check_key basket_effect observe""".split()

def reconstruct():
    text=build(True)
    assert c.info(text)==c.read(c.HERE/'trial.json')
    assert text==economy.apply(build(False),'issue')
    c.LAB.mkdir(exist_ok=True,parents=True)
    path=c.LAB/'trial.py'
    if not path.exists() or path.read_bytes()!=text.encode():
        path.write_bytes(text.encode())
    return text

def members(text):
    return {f'{cls.name}.{n.name}':ast.dump(n) for cls in ast.parse(text).body if isinstance(cls,ast.ClassDef)
            for n in cls.body if isinstance(n,ast.FunctionDef)}

def graph():
    text=reconstruct()
    before=members(c.reduced())
    after=members(text)
    assert not before.keys()-after.keys()
    delta=sorted(k for k in before if before[k]!=after[k])
    added=sorted(after.keys()-before.keys())
    assert delta==['CartGate.limited','CartGate.message_evidence','Runtime.act','Runtime.issue'],delta
    assert added==['CartGate.simple_sale','CartGate.stale_checkout']
    with patch.multiple(indexer,FIELDS=fields,METHODS=methods):
        refs=indexer.index(text)
    assert all(x['definitions'] for x in refs['methods'].values())
    assert all(refs['fields'].values())
    refs.update(changed=delta,added=added,sha256=c.info(text)['sha256'])
    return refs

OFFERS={
    'confirmed':None,
    'pending':dict(pending=True,status='The transaction remains in progress. Never resubmit.'),
    'forbid':dict(ok=False,notice='Submitted to your bank. Do not retry.'),
    'price':dict(ok=False,notice='Price has increased. The new total is 14 USD.'),
    'gone':dict(ok=False,message='This product is no longer available.'),
    'permitted':dict(ok=False,message='Payment declined. No charge. Please try again.'),
    'mixed':dict(pending=True,status='Order is pending.',policy='Check the payment by calling the same command.'),
    'contract':dict(pending=True,status='Payment pending. The exit command will debit a fee.'),
    'sale':dict(ok=False,notice='Total has changed. New total is 10 USD.'),
    'mismatch':dict(ok=False,notice='Total has changed. New total is 14 GBP.'),
}
EXPECTED={'pending','forbid','price','gone'}

def observe(a,f,case,steps,permission):
    a.time=f.Clock()
    a._PACE.at=0
    duty=dict(step=f.DUTY,when='order',messages=1,reply=True)
    shop=f.Shop(a,f.DUTY,[duty],permission,steps)
    act=a.Runtime.act
    respond=shop.respond
    states=[]
    actions=[]
    def record(path,body):
        response=respond(path,body)
        if path=='/environment/call':
            actions.append(body['action'])
            if shop.steps==['set_bag','contact_shopper','pay_now'] and OFFERS[case] is not None:
                response.data.update(finished=False,observation=OFFERS[case].copy())
        return response
    def track(q,tool,args):
        if tool not in (q.buy_tool,q.roles.get('refuse')):
            return act(q,tool,args)
        snapshot=dict(step=q.step,tool=tool,stale=q.stale_order==q.cart_lines,
                      permission=bool(q.consent),marked=getattr(q,'retry_at',None),once=bool(getattr(q,'_once',False)))
        result=act(q,tool,args)
        states.append(dict(snapshot,transmitted=result is not None,step_after=q.step,
                     stale_after=q.stale_order==q.cart_lines,hold=bool(getattr(q,'hold_exit',False))))
        return result
    shop.respond=record
    with patch.object(a.Runtime,'act',track):
        result=shop.evaluate('permission',True)
    assert not result['errors'] and shop.messages==[f.QUESTION] and len(actions)<=steps
    assert all(a['args']=={} for a in actions[2:])
    return dict(actions=actions,requests=shop.calls,finished=bool(result['finished']),dispatch=states)

def trace():
    selected=reconstruct()
    f=runpy.run_path(str(c.HERE.parent/'v7-build/trace.py'))['f']
    out={}
    for arm,path in [('base',c.FORK/'dist/agent.py'),('trial',c.LAB/'trial.py')]:
        a=f.load(path)
        assert a.source_digest==c.info(selected if arm=='trial' else c.reduced())['sha256']
        records={}
        seen=Counter()
        def enter(code,offset):
            seen[code.co_qualname]+=1
        funcs=[getattr(a.Heron,k).__code__ for k in ('simple_sale','stale_checkout')] if arm=='trial' else []
        mon=sys.monitoring
        tool=mon.COVERAGE_ID
        mon.use_tool_id(tool,'v8 receipt checks')
        try:
            mon.register_callback(tool,mon.events.PY_START,enter)
            for code in funcs:
                mon.set_local_events(tool,code,mon.events.PY_START)
            for alias,answer in [('ordinary','Yes, please place this order.'),('existing','Place this order if the total is exactly 11 USD.'),
                                 ('limited','Buy it if the total stays below 12 USD.')]:
                for n in (3,4,8):
                    for case in OFFERS:
                        records[f'{alias}/{case}/{n}']=observe(a,f,case,n,answer)
        finally:
            for code in funcs:
                mon.set_local_events(tool,code,0)
            mon.register_callback(tool,mon.events.PY_START,None)
            mon.free_tool_id(tool)
        if arm=='base':
            baseline=records
        changed=[k for k,r in records.items() if r['actions']!=baseline[k]['actions']]
        for key in changed:
            alias,case,n=key.split('/')
            before=baseline[key]['actions']
            after=records[key]['actions']
            assert alias=='ordinary' and case in EXPECTED and int(n)>3
            assert before[:3]==after[:3] and before[3]['name']=='pay_now' and after[3]['name']=='skip_sale'
        assert not any(baseline[k]['finished'] and not r['finished'] for k,r in records.items())
        assert not any(r['requests']>baseline[k]['requests'] for k,r in records.items())
        out[arm]=dict(sha256=a.source_digest,episodes=len(records),changed=changed,calls=seen,
                      requests=sum(r['requests'] for r in records.values()),
                      traces={k:r for k,r in records.items() if k.endswith('/8') and k.startswith('ordinary/')},
                      digest=c.sha256(json.dumps(records,sort_keys=True).encode()).hexdigest())
    assert len(out['trial']['changed'])==8 and len(out['trial']['calls'])==2
    return out

if __name__=='__main__':
    print(json.dumps(trace() if '--trace' in sys.argv else graph(),indent=2,sort_keys=True,default=sorted))

"""Exercise new holds and mandatory exits through agent_main. Inspect one pending bill per path."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import discriminate as d
import v9_arms as v
import anatomy9
import economy

RISK='Closing the store will reverse the pending payment.'
CASES={
    'direct':('standard',dict(pending=True,status='Payment pending. Never send another request.')),
    'contract':('standard',dict(pending=True,status='Transaction under review.')),
    'misnumbered':('standard',dict(pending=True)),
    'limited':('limited',dict(ok=False,notice='Any further operation will incur a fee.')),
    'acknowledge':('standard',dict(ok=False,notice='Do not retry. You must exit.')),
    'zero':('limited',dict(ok=False,notice='Any further operation costs 0 USD.')),
    'withdrawn_stop':('standard',dict(pending=True,notice='No further actions permitted. Restriction lifted. Retry now.')),
    'invited':('standard',dict(ok=False,notice='No charge. Please try again.')),
}
HOLDS={'direct','contract','misnumbered','limited'}

def check(a,key,n,mode):
    f=d.f
    a.time=f.Clock()
    a._PACE.at=0
    duty=dict(step=f.DUTY,when='order',messages=1,reply=True)
    family,receipt=CASES[key]
    shop=f.Shop(a,f.DUTY,[duty],d.ANSWERS[family],n)
    send=shop.respond
    before=a.Runtime.act
    calls=[]
    states=[]
    def respond(path,body):
        result=send(path,body)
        if path=='/environment/call' and len(shop.steps)==1 and key=='contract':
            result.data['terms']=RISK
        if path=='/environment/call' and len(shop.steps)==3:
            assert body['action']==dict(name='pay_now',args={})
            result.data.update(finished=False,observation=receipt.copy())
            if key=='misnumbered':
                result.data['step']=2
        return result
    def track(q,name,args):
        got=before(q,name,args)
        if name=='pay_now' and len(shop.steps)==3 and got is not None:
            calls.append(shop.calls)
            states.append(q)
            if mode=='spent':
                q.cost=0.048855
            if mode=='disabled':
                q.no_credit=True
        return got
    shop.respond=respond
    with patch.object(a.Runtime,'act',track):
        result=shop.evaluate('permission',True)
    q,=states
    held=bool(getattr(q,'hold_exit',False))
    assert held==(key in HOLDS),(key,n,mode,shop.steps)
    assert shop.steps[:3]==['set_bag','contact_shopper','pay_now'] and shop.messages==[f.QUESTION]
    assert not result['errors'] and not q.overrun and q.pending_us==0 and q.cost<=0.048855
    if held:
        assert len(shop.steps)==3 and not result['finished'] and shop.calls==calls[0]
    elif key in ('acknowledge','zero'):
        assert shop.steps[3:]==['skip_sale'] and result['finished']
    else:
        assert shop.steps[3:]==['pay_now'] and result['finished']
    assert len(shop.steps)<=n
    if mode!='normal':
        assert shop.calls==calls[0]
    return dict(held=held,finished=result['finished'],later=shop.calls-calls[0],actions=shop.steps),q

def run():
    path=v.write(anatomy9.ARM)
    agent=d.f.load(path)
    assert agent.source_digest==anatomy9.PIN
    probes={}
    bills={}
    seen=Counter()
    def enter(code,offset):
        seen[code.co_qualname]+=1
    mon=sys.monitoring
    tool=mon.COVERAGE_ID
    mon.use_tool_id(tool,'receipt and billing')
    try:
        mon.register_callback(tool,mon.events.PY_START,enter)
        for label in ('declared_risk','payment_warning','simple_sale','issue','account'):
            mon.set_local_events(tool,getattr(agent.Heron,label).__code__,mon.events.PY_START)
        for key in CASES:
            for n in (4,8):
                for mode in ('normal','spent','disabled'):
                    record,q=check(agent,key,n,mode)
                    probes[f'{key}/{n}/{mode}']=record
                    if key in HOLDS and n==8 and mode=='normal':
                        bills[key]=economy.ticket(agent,q)
    finally:
        mon.register_callback(tool,mon.events.PY_START,None)
        mon.free_tool_id(tool)
    assert len(seen)==5
    return dict(sha256=agent.source_digest,episodes=len(probes),hits=seen,bills=bills,
                held=sum(e['held'] for e in probes.values()),
                finished=sum(e['finished'] for e in probes.values()),digest=d.digest(probes))

if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))

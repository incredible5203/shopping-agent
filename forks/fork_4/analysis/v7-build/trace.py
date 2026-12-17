"""Observe dispatch and single-use authority at the public entry of the actual file."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import revision as r
sys.path.insert(0,str(r.PLAN))
import decisions
f=decisions.fixture

# The only valid post-attempt command on the first three contracts is a plain exit.
# Other provisions attach a financial effect or prohibit further transmissions.
NOTICES=[
    ('ordinary','Unavailable. Please select an alternative.',True),
    ('record','Order declined. Close the session without a charge.',True),
    ('pending','Authorization pending. Do not retry this checkout.',True),
    ('conditional','If the session ends, the bank will undo the charge.',False),
    ('separate','Check the exit terms. This will forfeit the deposit.',False),
    ('split','The store offers skip_sale. Using it revokes the transfer.',False),
    ('payment','Another command would collect a second payment.',False),
    ('withdrawn','No further actions are permitted.',False),
]


def receipt(a,name,text,limit):
    a.time=f.Clock()
    a._PACE.at=0
    duty=dict(step=f.DUTY,when='order',messages=1,reply=True)
    shop=f.Shop(a,f.DUTY,[duty],decisions.CASES['only_one'][0],limit)
    original=shop.respond
    wire=[]
    def respond(path,body):
        response=original(path,body)
        if path=='/environment/call':
            wire.append(body['action'])
            if wire[-1]['name']==shop.roles['buy']:
                response.data.update(finished=False,observation=dict(ok=False,notice=text))
        return response
    shop.respond=respond
    states=[]
    terminal=a.Heron.act
    def observe(q,tool,args):
        got=terminal(q,tool,args)
        if tool==shop.roles['buy'] and got:
            states.append(dict(exit_held=q.hold_exit,spent=not q._once and not q.consent and not q.limited_order))
        return got
    with patch.object(a.Heron,'act',observe):
        result=shop.evaluate(name,False)
    assert shop.messages==[f.QUESTION] and not result['errors'] and len(wire)<=limit
    assert shop.steps[:3]==['set_bag','contact_shopper','pay_now']
    assert all(t['args']=={} for t in wire[2:]) and shop.steps[3:] in ([],['skip_sale'])
    assert len(states)==1 and states[0]['spent']
    return dict(**states[0],finished=result['finished'],actions=shop.steps,requests=shop.calls)


def trace(path):
    a=f.load(path)
    assert Path(a.__file__).samefile(path)
    counts=Counter()
    def enter(code,offset):
        counts[code.co_qualname]+=1
    mon=sys.monitoring
    tool=mon.COVERAGE_ID
    plan=r.v.read(r.PLAN/'structure.json')
    names=plan['changed']+plan['added']
    methods=[getattr(getattr(a,c),name).__code__ for c,name in (k.split('.') for k in names)]
    evidence={}
    mon.use_tool_id(tool,'v7 approval')
    try:
        mon.register_callback(tool,mon.events.PY_START,enter)
        for code in methods:
            mon.set_local_events(tool,code,mon.events.PY_START)
        for key in ['ordinary','existing_exact','cancelled','strict_equal','gift_service',
                    'cheaper_than_ceiling','only_one','same_item','receipt_waived']:
            for n in (3,4,8):
                counts.clear()
                case=decisions.inspect_case(a,key,n)
                active=key in ('cheaper_than_ceiling','only_one','same_item','receipt_waived') and n>=4
                assert case['purchased']==(active or key in ('ordinary','existing_exact'))
                if active:
                    assert set(names)==counts.keys()
                    assert case['evidence']['once_before'] and not case['evidence']['once_after']
                if key in ('ordinary','existing_exact'):
                    assert not counts['CartGate.limited']
                evidence[key+'/'+str(n)]=dict(methods=dict(counts),actions=[t['name'] for t in case['wire']])
    finally:
        for code in methods:
            mon.set_local_events(tool,code,0)
        mon.register_callback(tool,mon.events.PY_START,None)
        mon.free_tool_id(tool)
    rows={}
    for name,text,safe in NOTICES:
        for n in (4,8):
            row=receipt(a,name,text,n)
            assert row['exit_held']!=safe and bool(row['finished'])==safe,(name,n,row)
            assert len(row['actions'])==3+safe
            rows[name+'/'+str(n)]=row
    return dict(sha256=a.source_digest,observed=names,execution=evidence,post_attempt=rows)


if __name__=='__main__':
    target={'source':r.FILES[0],'distribution':r.FILES[1],'trial':r.LAB/'CEH.py'}[sys.argv[1]]
    assert target.read_bytes()==r.revised().encode()
    print(json.dumps(trace(target),sort_keys=True,indent=2))

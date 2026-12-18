"""Trace six paths through agent_main using the public synthetic store fixture."""
from pathlib import Path
import json
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, HERE, plan, v
sys.path.insert(0,str(HERE.parent/'v10-plan'))
import probes as p

d=p.d
WARNING='Closing the store will reverse the pending payment.'
RECEIPTS={
    'P': dict(payment_status='captured'),
    'D': dict(ok=False,error='The product is discontinued.',detail='Permanently removed.'),
    'H': dict(pending=True,status='Payment pending.'),
    'U': dict(pending=True,status='Payment pending. Do not send further commands.'),
    'B': dict(pending=True,status='Payment pending. Do not retry. Do not exit.'),
    'R': dict(pending=True,status='Payment pending.',message=WARNING),
}
# Lines are pinned to this build. Each group includes the new effect, not just
# a condition evaluated during ordinary dispatch.
LINES={'P':{2218},'D':{10123},'H':{2173,2177,2178},'U':{2224,10127,10165},
       'B':{10168},'R':{10174,2228}}


def observe(a, label):
    evaluate=d.f.Shop.evaluate
    def instrument(shop,*args):
        reply=shop.respond
        def respond(path,body):
            result=reply(path,body)
            if path=='/environment/call':
                n=len(shop.steps)
                if label=='U' and n==1:
                    result.data.pop('step')
                if label=='H' and n in (1,4):
                    result.data['terms']=WARNING
                if n==3 and label!='U':
                    result.data.pop('step')
                if label=='R' and n==4 and body['action']['name']=='pay_now':
                    result.data.update(finished=False,observation=RECEIPTS['R'].copy())
            return result
        with patch.object(shop,'respond',respond):
            return evaluate(shop,*args)
    with patch.object(d.f.Shop,'evaluate',instrument),patch.dict(d.OUTCOMES,RECEIPTS):
        return d.entry(a,'standard',label,refresh='same' if label=='H' else '')


def measure(path):
    if path!=CONTROL:
        builder.actual(path)
    agent=d.f.load(path)
    assert agent.source_digest==(v.PIN if path==CONTROL else plan.PIN)
    assert path.samefile(agent.__file__)
    methods=[agent.Runtime.act,agent.CartGate.payment_warning]
    if path!=CONTROL:
        methods.append(agent.CartGate.current_warning)
    m=sys.monitoring
    token=m.COVERAGE_ID
    seen=set()
    out={}
    m.use_tool_id(token,'v12 execution')
    try:
        m.register_callback(token,m.events.LINE,lambda code,line:seen.add(line))
        for method in methods:
            m.set_local_events(token,method.__code__,m.events.LINE)
        for label in RECEIPTS:
            seen.clear()
            row=observe(agent,label)
            assert not row['attempted']
            lines=sorted(seen & LINES[label]) if path!=CONTROL else []
            out[label]=dict(actions=[w['name'] for w in row['wire']],finished=row['finished'],
                            requests=row['calls'],lines=lines,wire_digest=d.digest(row['wire']),
                            initial_digest=d.digest(row['wire'][:3]))
            print(path.name,label,out[label]['actions'],lines,file=sys.stderr,flush=True)
    finally:
        for method in methods:
            m.set_local_events(token,method.__code__,0)
        m.register_callback(token,m.events.LINE,None)
        m.free_tool_id(token)
    return dict(sha256=agent.source_digest,episodes=out)


def run():
    data={name:measure(file) for name,file in dict(base=CONTROL,**FILES).items()}
    assert data['source']==data['distribution']
    for label,record in data['source']['episodes'].items():
        old=data['base']['episodes'][label]
        assert set(record['lines'])==LINES[label],label
        assert record['initial_digest']==old['initial_digest']
        assert record['requests']<=old['requests']
        assert record['actions']!=old['actions']
    return data


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))

"""Run frozen-plan controls and independent store tests with no external requests."""
from collections import Counter
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
sys.path.insert(0,str(HERE.parent/'v2-plan'))
import decision, challenge, pathways, episodes, observations, check, study
from variants2 import p
from episodes import FROZEN
from decision import PICK, BASE
sys.path.insert(0,str(HERE))

def load(path):
    assert path.parent==FORK and not path.is_symlink() and path.name in ('agent_v2.py','agent.py')
    raw=path.read_bytes()
    assert len(raw)<900000
    a=ModuleType("candidate")
    exec(compile(raw,"<candidate>","exec"),vars(a))
    a.time=SimpleNamespace(monotonic=lambda:0.,sleep=lambda t:None)
    a.random=SimpleNamespace(random=lambda:.5)
    assert {a.LIGHT,a.HEAVY,a.SPARE} <= set(read('allowlist')['models'])
    return a

def read(name):
    return json.loads((HERE/(name+'.json')).read_bytes())

def normalized(o):
    return json.loads(json.dumps(o,allow_nan=False))

def expected(data,tab,key,variant=BASE):
    return next(t['result'] for t in data[tab][key] if variant in t['variants'])

def single_reads(a,case):
    q=p.initial(a,remaining=12)
    wire=[]
    def record(path,body):
        assert path=='/environment/call' and 'actions' not in body
        wire.append([body['step'],1])
        return p.result(dict(step=body['step'],finished=False,observation=body['action']['args']))
    p.Proxy.target=record
    seen=[]
    for key in ('one','two'):
        seen.append(q.act('view',{'key':key})['observation'])
        if case=='stop-after-first':
            break
    return dict(wire=wire,read=seen,step=q.step,kept=0)

def legacy(a):
    target=read('../v2-plan/decision')['regression']
    rows={}
    for label,base in FROZEN['planned'].items():
        group,key=label.split('/')
        if label=='role/group':
            # Exercise the former mixed group through the real driver. The removed queue has no public API.
            q=p.initial(a,remaining=12)
            q.process.clear()
            q.roles.update(buy='resolve',refuse='resolve')
            q.brief.update(buy_args={'take':True},refuse_args={'take':False})
            add_tools(q,[p.tool('view'),p.tool('resolve',take='boolean')])
            sent=[]
            def handler(path,request):
                assert path=='/environment/call' and 'actions' not in request
                sent.append(request['action'])
                return p.result(dict(step=request['step'],finished=False,observation={'sku':p.ARTICLE}))
            p.Proxy.target=handler
            calls=[new_call('view',{}),new_call('resolve',{'take':True})]
            q.run_calls(calls)
            assert [x['name'] for x in sent]==base['actions']==['view'],sent
            rows[label]=dict(actions=['view'],sent=sent,steps=q.step,finished=q.finished)
            continue
        row=check.trials.run(a,group,key)
        row.pop('reservations',None)
        prior=target['planned_deltas'].get(label,{}).get('result',base)
        assert normalized(row)==prior,(label,row,prior)
        rows[label]=row
    assert check.extra(a)==FROZEN['challenges']
    assert check.compare_charge_dimensions(a)==FROZEN['dimension_stress']
    # The original last resource probe invoked the retired speculative read interface.
    transport=p.transport
    try:
        p.transport=lambda candidate: single_reads(candidate,'unsupported')
        additional=normalized(check.boundaries(a))
    finally:
        p.transport=transport
    for name,value in additional.items():
        if name!='read-batch':
            assert value==FROZEN['additional'][name],(name,value)
    assert len(rows)==92 and len(additional)==34
    return dict(planned=len(rows),resource_records=len(additional),counterexamples=len(FROZEN['challenges']),
                adapted={'role/group':rows['role/group'],'read-batch':additional['read-batch']},
                dimensions=FROZEN['dimension_stress'])

def new_call(name,args):
    return dict(id=name,type='function',function=dict(name=name,arguments=json.dumps(args)))

def add_tools(q,tools):
    q.tools.extend(tools)
    for t in tools:
        fn=t['function']
        q.schemas[fn['name']]=fn['parameters']

def probe_paths(a):
    data=read('../v2-plan/challenge')
    paths={}
    changes=[]
    for k in data['paths']:
        group,case=k.split('/')
        func=single_reads if group=='batch' else getattr(pathways,group)
        actual=normalized(func(a,case))
        old=expected(data,'paths',k)
        if actual!=old:
            assert group=='contact' and case.startswith('end-') and not old['finished'] and not actual['ok']
            assert dict(actual,ok=True)==old
            changes.append(k)
        paths[k]=actual
    further=normalized(challenge.coverage(a))
    assert further=={k:expected(data,'challenge',k) for k in data['challenge']}
    final=read('../v2-plan/decision')
    for key in final['intent']:
        pressure,kind=key.split('/')
        trial=decision.intent(a,kind,pressure=='hot')
        assert normalized(trial)==expected(final,'intent',key,PICK),key
    for key in final['write']:
        assert decision.unchanged(a,key)==expected(final,'write',key,PICK),key
    return dict(paths=len(paths),follow_up=len(further),intent=len(final['intent']),writes=len(final['write']),
                earlier_holds=changes,transport={k:v for k,v in paths.items() if k.startswith(('batch/','transport/'))})

def whole_runs(a):
    data=read('../v2-plan/challenge')
    runs=normalized(episodes.episodes(a))
    for k,row in runs.items():
        ref=expected(data,'episodes',k)
        if k in ('ending-failed','ending-missing'):
            assert not row['end'] and dict(row,holds=ref['holds'])==ref
        else:
            assert row==ref,(k,row,ref)
        assert row['paid']+row['unknown']<=48855
    assert len(runs)==68 and study.aggregate(runs)==read('../v2-plan/decision')['summary']
    return runs

def changes(raw):
    def methods(data):
        return {cls.name+'.'+fn.name:ast.dump(fn) for cls in ast.parse(data).body if isinstance(cls,ast.ClassDef)
                for fn in cls.body if isinstance(fn,ast.FunctionDef)}
    old,new=methods((FORK/'agent_v1.py').read_bytes()),methods(raw)
    return {k for k in new if old.get(k)!=new[k]}

def record(func,a,changed):
    visited=set()
    def trace(frame,event,arg):
        if event=='call' and frame.f_code.co_filename=='<candidate>':
            visited.add(frame.f_code.co_qualname)
    sys.setprofile(trace)
    try:
        output=func(a)
    finally:
        sys.setprofile(None)
    return dict(result=output,methods=sorted(changed & visited))

def validate(path):
    import stores
    raw=path.read_bytes()
    changed=changes(raw)
    a=load(path)
    out=dict(sha256=sha256(raw).hexdigest(),changed=sorted(changed))
    for key,func in (('episodes',whole_runs),('new_stores',stores.complete),('readers',stores.readers),
                     ('planned_paths',probe_paths),('legacy',legacy),('extra',stores.additional)):
        out[key]=record(func,a,changed)
    control=check.load(FORK/'agent_v1.py')
    out['v1_multiple']={case:stores.mixed(control,case,baseline=True) for case in out['new_stores']['result']['multiple']}
    assert out['v1_multiple']['valid']['vetoes']==['missing item']
    covered=set().union(*(set(out[k]['methods']) for k in ('episodes','new_stores','readers')))
    out['missing_from_entrypoint']=sorted(changed-covered)
    assert not out['missing_from_entrypoint'],out['missing_from_entrypoint']
    return out

if __name__=='__main__':
    assert __debug__
    src=FORK/('agent_v2.py' if '--frozen' in sys.argv else 'agent.py')
    print(json.dumps(validate(src),sort_keys=True,indent=1,allow_nan=False))

"""Replay old schedules and independently scripted stores on release-pinned code."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from variants27 import *
import cases27,swap27,trace19
from concurrent.futures import ProcessPoolExecutor,as_completed
from types import ModuleType,SimpleNamespace
t=b.t
c=t.c
NEW=(*cases27.PANELS,'swap27','order27')
BASE='OVDSPH'
FINAL='OVDSPHZY'
FIRST='OVDSP'
PRIOR='OVD'

@lru_cache(None)
def pinned():
    build=b.read('../../agent_v26.json')['build_commit']
    code=source()
    for n in ('agent.py','dist/agent.py'):assert b.git(build,FORK/n)==code.encode()
    assert b.source('agent_v26.py')==code
    return dict(sha256=SHA,bytes=len(code.encode()),build=build)

def comparison(arm):
    comp=c.language.base.plan.compare10
    with patch.object(comp.t,'trial',variant),patch.object(comp,'FINAL',arm),patch.object(
        comp.o,'pin',pinned),patch.object(comp.o,'SOURCE',variant('v26').encode()),patch.object(
        comp.o,'SHA',SHA),patch.object(comp.o,'read',lambda _:b.read('audit.json')):
        return comp.compare()

def get(arm,k):return read('data/'+arm+'/'+k+'.json.xz')
def old(k):return runs.expected(k) if k in runs.GROUPS else get('v26',k)
def clean(d,k):return t.clean(d,'events' if k=='paths26' else k)
def history(d,arm):
    with patch.object(t,'identity',identity):return t.history(d,arm)

def visits(a):
    specs=[
        ('entry','edge/0/0/one'),('entry','edge/1/1/pair'),('menu','below/0/1/one'),
        ('entry','above/1/0/pair'),('menu','approval/1/1/pair'),('entry','mixed/0/1/one'),
        ('uncertain','empty/0/1/pair'),('uncertain','duplicate/1/0/one'),
        ('required','no-price/1/0/pair'),('required','quoted/0/0/one'),
        ('required','omitted/1/1/pair'),('required','free/0/0/one')]
    cases={g+'/'+k:(lambda g=g,k=k:cases27.one(a,g,k)) for g,k in specs}
    for k in ('normal/0/1','approval/1/0','unavailable/1/1','failed-drop/0/0'):
        cases['swap27/'+k]=lambda k=k:swap27.one(a,k)
    return cases

def sequence(code,trace,arm):
    a=ex.load(code)
    fns=visits(a)
    if trace:
        watched=set(get(arm,'compare')['changed'])
        with patch.object(trace19,'WATCH',watched):
            d={k:trace19.trace(fn,'agent_main') for k,fn in fns.items()}
        assert set().union(*(row['events'] for row in d.values()))==watched
        return d
    alone={k:visits(ex.load(code))[k]() for k in fns}
    names=list(fns)
    orders=dict(grouped=names,reverse=names[::-1],interleaved=[n for pair in zip(names[:8],names[8:]) for n in pair],
                uneven=names[4:7]*4+names[7:10]+names[:4]+names[10:])
    totals={}
    for name,order in orders.items():
        steps=micro=0
        for key in order:
            row=fns[key]()
            assert row==alone[key],(name,key)
            steps+=row['steps']
            micro+=row['paid']
        totals[name]=dict(order=order,steps=steps,micro=micro)
    return dict(alone=alone,plans=totals)

@lru_cache(2)
def compiled(code):return compile(code.encode(),'<plan>','exec',dont_inherit=True)
def fresh(code):
    a=ModuleType('simulation')
    exec(compiled(code),vars(a))
    a.time=SimpleNamespace(monotonic=lambda:0.,sleep=lambda t:None)
    a.random=SimpleNamespace(random=lambda:.5)
    return a

def test(arm,k):
    code=variant(arm)
    if k=='compare':return comparison(arm)
    if k=='history':return runs.test(code,k)
    with patch.object(ex,'load',fresh):
        if k in ('paths27','order27'):return sequence(code,k=='paths27',arm)
        if k=='swap27':return swap27.run(ex.load(code))
        if k in NEW:return cases27.run(ex.load(code),k)
        return runs.test(code,k)

def task(job):
    arm,k,record=job
    pinned()
    data=normalize(test(arm,k))
    path='data/'+arm+'/'+k+'.json.xz'
    check(path,data,record)
    if k=='history':
        history(data,arm)
        status='mapped'
    elif arm=='v26' or k in ('compare','paths27'):status='control'
    elif k in NEW and not (HERE/'data/v26'/(k+'.json.xz')).exists():status='new'
    else:status='same' if clean(data,k)==clean(old(k),k) else 'changed'
    return arm,k,sha(encode(data).encode())[:12],status

SCOPE={'SPH':'swap27 replacement repairs repeat','PH':'swap27','O':'entry menu uncertain reserve together consent pages', 'o':'entry uncertain', 'w':'entry menu uncertain consent',
       'V':'entry menu reserve consent','v':'menu consent','OV':'entry menu uncertain reserve together consent',
       'D':'required access ceilings together total joint', 'd':'required entry access',
       'S':'swap27 replacement repairs repeat', 'P':'swap27 replacement repairs repeat', 'SP':'swap27 replacement repairs repeat',
       'p':'swap27','Sq':'swap27', 'OS':'entry swap27', 'VD':'menu required', 'OD':'entry required', 'DP':'swap27 required',
       'OVD':'entry menu uncertain required swap27 reserve together consent access ceilings total joint pages'}
def run(args,record):
    jobs=[]
    for arm in args:
        if arm=='scoped':
            jobs.extend((a,k,record) for a,line in SCOPE.items() for k in line.split())
        else:
            keys=NEW if arm=='v26' else [*runs.order(),*NEW] if arm in (FIRST,BASE,FINAL) else []
            assert keys
            jobs.extend((arm,k,record) for k in keys)
    with ProcessPoolExecutor(max_workers=6) as pool:
        for j in as_completed([pool.submit(task,job) for job in jobs]):print(*j.result(),flush=True)
    for arm in (FIRST,BASE,FINAL):
        if arm in args:print(*task((arm,'paths27',record)),flush=True)

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    args=sys.argv[1:]
    record='--record' in args
    args=[x for x in args if x!='--record']
    if args[0]=='only':
        for k in args[2:]:print(*task((args[1],k,record)),flush=True)
    else:run(args,record)

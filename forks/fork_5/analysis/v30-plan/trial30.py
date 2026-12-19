"""Replay old schedules and independently scripted stores on release-pinned code."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from variants30 import *
import stores30,twins29,limits29,evidence29,billing29,units29,stores29,evidence28,fee28,cases28,money28,cases27,swap27,quotes27,cart27,trace19
from concurrent.futures import ProcessPoolExecutor,as_completed
from types import ModuleType,SimpleNamespace
t=b.t
c=t.c
PREVIOUS=(*runs.GROUPS,*runs.EXTRA)
PANELS=(*stores30.CASES,'billing30','caps30','lag30')
NEW=(*PANELS,'order30')
FINAL='ABRNUFGZSH'

@lru_cache(None)
def pinned():
    build=b.read('../../agent_v29.json')['build_commit']
    code=source()
    for n in ('agent.py','dist/agent.py'):assert b.git(build,FORK/n)==code.encode()
    assert b.source('agent_v29.py')==code
    return dict(sha256=SHA,bytes=len(code.encode()),build=build)

def comparison(arm):
    comp=c.language.base.plan.compare10
    with patch.object(comp.t,'trial',variant),patch.object(comp,'FINAL',arm),patch.object(
        comp.o,'pin',pinned),patch.object(comp.o,'SOURCE',variant('v29').encode()),patch.object(
        comp.o,'SHA',SHA),patch.object(comp.o,'read',lambda _:b.read('audit.json')):
        return comp.compare()

def get(arm,k):return read('data/'+arm+'/'+k+'.json.xz')
def old(k):return runs.expected(k) if k in PREVIOUS else get('v29',k)
def clean(d,k):return t.clean(d,'events' if k=='paths28' else k)
def history(d,arm):
    with patch.object(t,'identity',identity):return t.history(d,arm)

def one(a,g,k):return stores30.one(a,g,k)
def visits(a):
    rows={
      'edge30':('plain/0/1/pair','silent/1/0/one','single/0/0/one','consent/1/0/pair'),
      'gap30':('short/0/1/pair','consent/1/1/one','drift/0/1/pair'),
      'review30':('refused/1/1/pair','consent/0/0/one'),
      'billing30':('handling/0/0/pair','card/1/0/one','clean/0/0/pair','zero/1/1/one'),
      'caps30':('each/1/0','quoted/1/1','amount/0/0')}
    return {g+'/'+k:(lambda g=g,k=k:one(a,g,k)) for g,keys in rows.items() for k in keys}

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
        if k in ('paths30','order30'):return sequence(code,k=='paths30',arm)
        if k in NEW:return stores30.run(ex.load(code),k)
        if k=='evidence29':
            return {g+'/'+key:dict(outcome=v['result'],actions=v['actions'],events=events)
                for g,keys in evidence29.CASES.items() for key in keys
                for v,events in [evidence29.inspect_case(fresh(code),g,key)]}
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
    elif arm=='v29' or k in ('compare','paths30'):status='control'
    elif k in NEW and not (HERE/'data/v29'/(k+'.json.xz')).exists():status='new'
    else:status='same' if clean(data,k)==clean(old(k),k) else 'changed'
    return arm,k,sha(encode(data).encode())[:12],status

SCOPE={
 'A':'edge30 short29 entry menu reserve consent',
 'B':'edge30 gap30 reserve review28 short29',
 'AB':'edge30 gap30 short29 entry menu reserve consent review28',
 'R':'review30 gap30 restart29 short29 review28',
 'BR':'review30 gap30 short29 restart29',
 'r':'review30 gap30 restart29',
 'N':'review30 gap30 restart29 continuation29',
 'RN':'review30 gap30 restart29 continuation29',
 'ABRN':'edge30 review30 gap30 short29 restart29 continuation29 border28 review28',
 'U':'caps30 units29 money28 swap27 quotes27 total',
 'u':'caps30 units29 money28',
 'F':'billing30 billing29 fee28',
 'f':'billing30 billing29 fee28',
 'G':'billing30 billing29 fee28',
 'FG':'billing30 billing29 fee28 required',
 'Z':'billing30 billing29 fee28 required lag30',
 'S':'billing30 billing29 fee28 required lag30',
 's':'billing30 billing29 fee28 required lag30',
 'FGZS':'billing30 billing29 fee28 required lag30 delay revisions ceilings',
}
def run(args,record):
    jobs=[]
    for arm in args:
        if arm=='scoped':
            jobs.extend((a,k,record) for a,line in SCOPE.items() for k in line.split())
        else:
            keys=NEW if arm=='v29' else [*runs.order(),*runs.EXTRA,*NEW]
            assert keys
            jobs.extend((arm,k,record) for k in keys)
    with ProcessPoolExecutor(max_workers=6) as pool:
        for j in as_completed([pool.submit(task,job) for job in jobs]):print(*j.result(),flush=True)
    for arm in args:
        if arm not in ('scoped','v29'):print(*task((arm,'paths30',record)),flush=True)

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    args=sys.argv[1:]
    record='--record' in args
    args=[x for x in args if x!='--record']
    if args[0]=='only':
        for k in args[2:]:print(*task((args[1],k,record)),flush=True)
    else:run(args,record)

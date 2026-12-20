"""Replay old schedules and independently scripted stores on release-pinned code."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from variants38 import *
import stores38,stores37,stores36,extra37,contrast37,evidence37
import stores35,stores34,evidence34,stores33,evidence33,stores32,evidence32,stores31,evidence31,stores30,stress30,evidence30,twins29,limits29,evidence29,billing29,units29,stores29,evidence28,fee28,cases28,money28,cases27,swap27,quotes27,cart27,trace19
from concurrent.futures import ProcessPoolExecutor,as_completed
from types import ModuleType,SimpleNamespace
t=b.t
c=t.c
PREVIOUS=(*runs.GROUPS,*runs.EXTRA)
PANELS=tuple(stores38.CASES)
NEW=(*PANELS,'order38')
FINAL='XWPG'

@lru_cache(None)
def pinned():
    build=b.read('../../agent_v37.json')['build_commit']
    code=source()
    for n in ('agent.py','dist/agent.py'):assert b.git(build,FORK/n)==code.encode()
    assert b.source('agent_v37.py')==code
    return dict(sha256=SHA,bytes=len(code.encode()),build=build)

def comparison(arm):
    comp=c.language.base.plan.compare10
    with patch.object(comp.t,'trial',variant),patch.object(comp,'FINAL',arm),patch.object(
        comp.o,'pin',pinned),patch.object(comp.o,'SOURCE',variant('v37').encode()),patch.object(
        comp.o,'SHA',SHA),patch.object(comp.o,'read',lambda _:b.read('audit.json')):
        return comp.compare()

def get(arm,k):return read('data/'+arm+'/'+k+'.json.xz')
def old(k):return runs.expected(k) if k in PREVIOUS else get('v37',k)
def clean(d,k):return t.clean(d,'events' if k=='paths28' else k)
def history(d,arm):
    with patch.object(t,'identity',identity):return t.history(d,arm)

def one(a,g,k):return stores38.one(a,g,k)
def visits(a):
    rows=stores38.VISITS
    return {g+'/'+k:(lambda g=g,k=k:one(a,g,k)) for g,keys in rows.items() for k in keys}

def sequence(code,trace,arm):
    a=ex.load(code)
    fns=visits(a)
    if trace:
        watched=set(get(arm,'compare')['changed'])
        with patch.object(trace19,'WATCH',watched|{a.Loom.turn_open.__qualname__}):
            d={k:trace19.trace(fn,'agent_main') for k,fn in fns.items()}
        for row in d.values():row['events'].pop(a.Loom.turn_open.__qualname__)
        assert set().union(*(row['events'] for row in d.values()))==watched
        return d
    alone={k:visits(ex.load(code))[k]() for k in fns}
    names=list(fns)
    orders=dict(grouped=names,reverse=names[::-1],interleaved=[n for pair in zip(names[:len(names)//2],names[len(names)//2:]) for n in pair],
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
    if k=='evidence37':
        # Independently replay the non-instrumented candidate for the original cases.
        # The release's expected trace must still be compared separately in retained().
        def cases(_,g):
            obj=fresh(code)
            return {key:normalize(stores37.one(obj,g,key)) for key in evidence37.CASES[g]}
        with patch.object(evidence37,'get',cases):return runs.test(code,k)
    with patch.object(ex,'load',fresh):
        if k in ('paths38','order38'):return sequence(code,k=='paths38',arm)
        if k in NEW:return stores38.run(ex.load(code),k)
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
    elif arm=='v37' or k in ('compare','paths38'):status='control'
    elif k in NEW and not (HERE/'data/v37'/(k+'.json.xz')).exists():status='new'
    else:status='same' if clean(data,k)==clean(old(k),k) else 'changed'
    return arm,k,sha(encode(data).encode())[:12],status

ALL=' '.join(PANELS)
SCOPE={'X':ALL,'W':ALL,'P':ALL,'G':ALL,'WP':ALL,'WG':ALL,'PG':ALL,
       'M':'names38 limits38','B':'limits38','D':'prices38 limits38','Z':'stock38 limits38'}
def run(args,record):
    jobs=[]
    for arm in args:
        if arm=='scoped':
            jobs.extend((a,k,record) for a,line in SCOPE.items() for k in line.split())
        else:
            keys=NEW if arm=='v37' else [*runs.order(),*runs.EXTRA,*NEW]
            assert keys
            jobs.extend((arm,k,record) for k in keys)
    pinned()
    room()
    with ProcessPoolExecutor(max_workers=7) as pool:
        for j in as_completed([pool.submit(task,job) for job in jobs]):print(*j.result(),flush=True)
    for arm in args:
        if arm not in ('scoped','v37'):print(*task((arm,'paths38',record)),flush=True)

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    args=sys.argv[1:]
    record='--record' in args
    args=[x for x in args if x!='--record']
    if args[0]=='only':
        for k in args[2:]:print(*task((args[1],k,record)),flush=True)
    else:run(args,record)

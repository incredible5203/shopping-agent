"""Replay old schedules and independently scripted stores on release-pinned code."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from variants26 import *
import cases26,trace19
from concurrent.futures import ProcessPoolExecutor,as_completed
from types import ModuleType,SimpleNamespace
t=b.t
c=t.c
NEW=(*cases26.PANELS,'order26')
FINAL='ABMRT'
PRIOR='ABMR'

@lru_cache(None)
def pinned():
    build=b.read('../../agent_v25.json')['build_commit']
    code=source()
    for n in ('agent.py','dist/agent.py'):assert b.git(build,FORK/n)==code.encode()
    assert b.source('agent_v25.py')==code
    return dict(sha256=SHA,bytes=len(code.encode()),build=build)

def comparison(arm):
    comp=c.language.base.plan.compare10
    with patch.object(comp.t,'trial',variant),patch.object(comp,'FINAL',arm),patch.object(
        comp.o,'pin',pinned),patch.object(comp.o,'SOURCE',variant('v25').encode()),patch.object(
        comp.o,'SHA',SHA),patch.object(comp.o,'read',lambda _:b.read('audit.json')):
        return comp.compare()

def get(arm,k):return read('data/'+arm+'/'+k+'.json.xz')
def old(k):return runs.expected(k) if k in runs.GROUPS else get('v25',k)
def clean(d,k):return t.clean(d,'events' if k=='paths25' else k)
def history(d,arm):
    with patch.object(t,'identity',identity):return t.history(d,arm)

def visits(a):
    spec=[('clauses','fields'),('clauses','example'),('clauses','choice'),('reserve','seven'),
          ('reserve','approval'),('reserve','high'),('access','absent'),('access','denied'),
          ('ceilings','wrong-brief'),('ceilings','outside'),('together','seven'),('together','exact')]
    return {g+'-'+k:(lambda g=g,label=f'{k}/{j%2}/'+('one' if j%3==0 else 'pair'):cases26.one(a,g,label))
            for j,(g,k) in enumerate(spec)}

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
    orders=dict(grouped=names,reverse=names[::-1],interleaved=[n for pair in zip(names[:6],names[6:]) for n in pair],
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
        if k in ('paths26','order26'):return sequence(code,k=='paths26',arm)
        if k in NEW:return cases26.run(ex.load(code),k)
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
    elif arm=='v25' or k in ('compare','paths26'):status='control'
    elif k in NEW and not (HERE/'data/v25'/(k+'.json.xz')).exists():status='new'
    else:status='same' if clean(data,k)==clean(old(k),k) else 'changed'
    return arm,k,sha(encode(data).encode())[:12],status

SCOPE={'A':'clauses together joint intent','B':'ceilings together total','M':'access together total joint',
       'R':'reserve together pages intent schema joint one consent','K':'delay joint total revisions','a':'clauses intent','b':'ceilings',
       'm':'access schema','r':'reserve pages consent','T':'reserve consent pages','RT':'reserve consent','AB':'together','AM':'together joint','AR':'together reserve joint',
       'BM':'ceilings access together','BR':'together','MR':'access together joint','AMR':'together','BMR':'together'}

def run(args,record):
    jobs=[]
    for arm in args:
        if arm=='scoped':
            jobs.extend((a,k,record) for a,line in SCOPE.items() for k in line.split())
        else:
            keys=NEW if arm=='v25' else [*runs.order(),*NEW] if arm in (PRIOR,FINAL) else []
            assert keys
            jobs.extend((arm,k,record) for k in keys)
    with ProcessPoolExecutor(max_workers=4) as pool:
        for j in as_completed([pool.submit(task,job) for job in jobs]):print(*j.result(),flush=True)
    for arm in (PRIOR,FINAL):
        if arm in args:print(*task((arm,'paths26',record)),flush=True)

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    args=sys.argv[1:]
    record='--record' in args
    args=[x for x in args if x!='--record']
    if args[0]=='only':
        for k in args[2:]:print(*task((args[1],k,record)),flush=True)
    else:run(args,record)

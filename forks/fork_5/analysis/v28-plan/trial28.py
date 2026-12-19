"""Replay old schedules and independently scripted stores on release-pinned code."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from variants28 import *
import fee28,cases28,money28,cases27,swap27,quotes27,cart27,trace19
from concurrent.futures import ProcessPoolExecutor,as_completed
from types import ModuleType,SimpleNamespace
t=b.t
c=t.c
PREVIOUS=(*runs.GROUPS,*runs.EXTRA)
NEW=(*cases28.BATCH,'money28','fee28','order28')
FINAL='ABRTFGCDL'

@lru_cache(None)
def pinned():
    build=b.read('../../agent_v27.json')['build_commit']
    code=source()
    for n in ('agent.py','dist/agent.py'):assert b.git(build,FORK/n)==code.encode()
    assert b.source('agent_v27.py')==code
    return dict(sha256=SHA,bytes=len(code.encode()),build=build)

def comparison(arm):
    comp=c.language.base.plan.compare10
    with patch.object(comp.t,'trial',variant),patch.object(comp,'FINAL',arm),patch.object(
        comp.o,'pin',pinned),patch.object(comp.o,'SOURCE',variant('v27').encode()),patch.object(
        comp.o,'SHA',SHA),patch.object(comp.o,'read',lambda _:b.read('audit.json')):
        return comp.compare()

def get(arm,k):return read('data/'+arm+'/'+k+'.json.xz')
def old(k):return runs.expected(k) if k in PREVIOUS else get('v27',k)
def clean(d,k):return t.clean(d,'events' if k=='paths27' else k)
def history(d,arm):
    with patch.object(t,'identity',identity):return t.history(d,arm)

def visits(a):
    specs=[('review28','yes/0/0/one'),('review28','no/1/1/pair'),('review28','sorted/1/0/pair'),
           ('review28','empty/0/1/one'),('rank28','cheaper/1/0/one'),('rank28','stock/1/1/pair'),
           ('border28','empty/0/1/pair'),('border28','enough/0/0/one')]
    cases={g+'/'+k:(lambda g=g,k=k:cases28.one(a,g,k)) for g,k in specs}
    for k in ('printed/0/0','style/0/1','fee/1/0','default/1/1'):
        cases['money28/'+k]=lambda k=k:money28.one(a,k)
    for k in ('additional/0/1/one','normal/0/0/pair'):
        cases['fee28/'+k]=lambda k=k:fee28.one(a,'fee28',k)
    for k in ('quoted/0/0/pair','no-price/1/0/one'):
        cases['required/'+k]=lambda k=k:cases27.one(a,'required',k)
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
        if k in ('paths28','order28'):return sequence(code,k=='paths28',arm)
        if k=='fee28':return fee28.run(ex.load(code),k)
        if k=='money28':return money28.run(ex.load(code))
        if k in NEW:return cases28.run(ex.load(code),k)
        if k=='cart27':
            a=fresh(code)
            rows={}
            for name in old(k):
                g,key=name.split('/',1)
                row,events=cart27.inspect_case(a,g,key)
                assert row==normalize(cases27.one(fresh(code),g,key))
                rows[name]=dict(outcome=row['result'],cart=row['cart'],writes=events)
            return rows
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
    elif arm=='v27' or k in ('compare','paths28'):status='control'
    elif k in NEW and not (HERE/'data/v27'/(k+'.json.xz')).exists():status='new'
    else:status='same' if clean(data,k)==clean(old(k),k) else 'changed'
    return arm,k,sha(encode(data).encode())[:12],status

SCOPE={
 'T':'rank28 border28 entry','RT':'rank28 border28 review28 entry pages','ABRT':'review28 border28 entry rank28 consent',
 'G':'fee28 required access','FG':'fee28 required access ceilings together','FGD':'fee28 required access total joint',
 'F':'fee28 required access ceilings together pages','f':'fee28 required access',
 'FD':'fee28 required access total joint','D':'required access ceilings together joint total delay revisions fee28',
 'A':'entry menu review28 consent','B':'entry review28 consent','AB':'entry menu review28 consent reserve',
 'R':'entry rank28 review28','r':'entry rank28 pages reserve','j':'entry rank28',
 'E':'border28 reserve consent','RE':'border28 rank28 reserve','ABR':'entry menu review28 consent rank28',
 'd':'required access consent together joint',
 'C':'money28 quotes27 swap27','c':'money28 quotes27 swap27','L':'money28 quotes27 swap27',
 'l':'money28 quotes27 swap27','CL':'money28 quotes27 swap27 replacement repairs repeat',
 'ABRE':'entry review28 rank28 border28 consent reserve required','ABRED':'review28 border28 required access consent',
}
def run(args,record):
    jobs=[]
    for arm in args:
        if arm=='scoped':
            jobs.extend((a,k,record) for a,line in SCOPE.items() for k in line.split())
        else:
            keys=NEW if arm=='v27' else [*runs.order(),*runs.EXTRA,*NEW]
            assert keys
            jobs.extend((arm,k,record) for k in keys)
    with ProcessPoolExecutor(max_workers=6) as pool:
        for j in as_completed([pool.submit(task,job) for job in jobs]):print(*j.result(),flush=True)
    for arm in args:
        if arm not in ('scoped','v27'):print(*task((arm,'paths28',record)),flush=True)

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    args=sys.argv[1:]
    record='--record' in args
    args=[x for x in args if x!='--record']
    if args[0]=='only':
        for k in args[2:]:print(*task((args[1],k,record)),flush=True)
    else:run(args,record)

"""Replay old schedules and independently scripted stores on release-pinned code."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from variants29 import *
import billing29,units29,stores29,evidence28,fee28,cases28,money28,cases27,swap27,quotes27,cart27,trace19
from concurrent.futures import ProcessPoolExecutor,as_completed
from types import ModuleType,SimpleNamespace
t=b.t
c=t.c
PREVIOUS=(*runs.GROUPS,*runs.EXTRA)
PANELS=(*stores29.CASES,'billing29','units29')
NEW=(*PANELS,'order29')
FINAL='ABUQFGRS'

@lru_cache(None)
def pinned():
    build=b.read('../../agent_v28.json')['build_commit']
    code=source()
    for n in ('agent.py','dist/agent.py'):assert b.git(build,FORK/n)==code.encode()
    assert b.source('agent_v28.py')==code
    return dict(sha256=SHA,bytes=len(code.encode()),build=build)

def comparison(arm):
    comp=c.language.base.plan.compare10
    with patch.object(comp.t,'trial',variant),patch.object(comp,'FINAL',arm),patch.object(
        comp.o,'pin',pinned),patch.object(comp.o,'SOURCE',variant('v28').encode()),patch.object(
        comp.o,'SHA',SHA),patch.object(comp.o,'read',lambda _:b.read('audit.json')):
        return comp.compare()

def get(arm,k):return read('data/'+arm+'/'+k+'.json.xz')
def old(k):return runs.expected(k) if k in PREVIOUS else get('v28',k)
def clean(d,k):return t.clean(d,'events' if k=='paths28' else k)
def history(d,arm):
    with patch.object(t,'identity',identity):return t.history(d,arm)

def one(a,g,k):
    if g=='units29':return units29.one(a,k)
    if g=='billing29':return billing29.one(a,g,k)
    return stores29.one(a,g,k)
def visits(a):
    rows={
      'short29':('two/0/1/pair','silent/1/0/one','single/0/0/one','mixed/1/0/pair'),
      'restart29':('transient/0/1/pair','permanent/1/1/one','drift/0/1/pair'),
      'continuation29':('blank/1/1/pair','unknown/0/0/one'),
      'billing29':('service/0/0/pair','forbidden/1/0/one','clean/0/0/pair','processing/1/1/one'),
      'units29':('eur/1/0','quoted/1/1','agrees/0/0')}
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
        if k in ('paths29','order29'):return sequence(code,k=='paths29',arm)
        if k=='units29':return units29.run(ex.load(code))
        if k=='billing29':return billing29.run(ex.load(code),k)
        if k in NEW:return stores29.run(ex.load(code),k)
        if k=='evidence28':
            return {g+'/'+key:dict(result=v['result'],actions=v['actions'],events=events)
                for g,keys in evidence28.CASES.items() for key in keys
                for v,events in [evidence28.one(fresh(code),g,key)]}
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
    elif arm=='v28' or k in ('compare','paths29'):status='control'
    elif k in NEW and not (HERE/'data/v28'/(k+'.json.xz')).exists():status='new'
    else:status='same' if clean(data,k)==clean(old(k),k) else 'changed'
    return arm,k,sha(encode(data).encode())[:12],status

SCOPE={
 'A':'short29 entry menu reserve consent',
 'B':'short29 entry menu rank28',
 'AB':'short29 entry menu reserve rank28 consent review28',
 'U':'units29 money28 swap27 quotes27 total',
 'u':'units29 money28',
 'Q':'units29 money28 swap27 quotes27',
 'UQ':'units29 money28 swap27 quotes27 replacement repairs',
 'F':'billing29 fee28 required ceilings',
 'f':'billing29 fee28 required',
 'G':'billing29 fee28 required',
 'FG':'billing29 fee28 required access total ceilings',
 'R':'restart29 continuation29 border28 rank28 pages',
 'E':'restart29 continuation29 border28',
 'e':'restart29 continuation29 border28',
 'S':'billing29 fee28 required revisions delay',
 's':'billing29 fee28 required revisions delay',
 'FGS':'billing29 fee28 required delay revisions access ceilings',
 'ABR':'restart29 continuation29 short29 border28 entry reserve',
 'RS':'restart29 billing29 short29',
}
def run(args,record):
    jobs=[]
    for arm in args:
        if arm=='scoped':
            jobs.extend((a,k,record) for a,line in SCOPE.items() for k in line.split())
        else:
            keys=NEW if arm=='v28' else [*runs.order(),*runs.EXTRA,*NEW]
            assert keys
            jobs.extend((arm,k,record) for k in keys)
    with ProcessPoolExecutor(max_workers=6) as pool:
        for j in as_completed([pool.submit(task,job) for job in jobs]):print(*j.result(),flush=True)
    for arm in args:
        if arm not in ('scoped','v28'):print(*task((arm,'paths29',record)),flush=True)

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    args=sys.argv[1:]
    record='--record' in args
    args=[x for x in args if x!='--record']
    if args[0]=='only':
        for k in args[2:]:print(*task((args[1],k,record)),flush=True)
    else:run(args,record)

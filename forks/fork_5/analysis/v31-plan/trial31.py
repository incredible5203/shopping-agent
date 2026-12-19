"""Replay old schedules and independently scripted stores on release-pinned code."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from variants31 import *
import stores31,stores30,stress30,evidence30,twins29,limits29,evidence29,billing29,units29,stores29,evidence28,fee28,cases28,money28,cases27,swap27,quotes27,cart27,trace19
from concurrent.futures import ProcessPoolExecutor,as_completed
from types import ModuleType,SimpleNamespace
t=b.t
c=t.c
PREVIOUS=(*runs.GROUPS,*runs.EXTRA)
PANELS=tuple(stores31.CASES)
NEW=(*PANELS,'order31')
FINAL='DOGVK'

@lru_cache(None)
def pinned():
    build=b.read('../../agent_v30.json')['build_commit']
    code=source()
    for n in ('agent.py','dist/agent.py'):assert b.git(build,FORK/n)==code.encode()
    assert b.source('agent_v30.py')==code
    return dict(sha256=SHA,bytes=len(code.encode()),build=build)

def comparison(arm):
    comp=c.language.base.plan.compare10
    with patch.object(comp.t,'trial',variant),patch.object(comp,'FINAL',arm),patch.object(
        comp.o,'pin',pinned),patch.object(comp.o,'SOURCE',variant('v30').encode()),patch.object(
        comp.o,'SHA',SHA),patch.object(comp.o,'read',lambda _:b.read('audit.json')):
        return comp.compare()

def get(arm,k):return read('data/'+arm+'/'+k+'.json.xz')
def old(k):return runs.expected(k) if k in PREVIOUS else get('v30',k)
def clean(d,k):return t.clean(d,'events' if k=='paths28' else k)
def history(d,arm):
    with patch.object(t,'identity',identity):return t.history(d,arm)

def one(a,g,k):return stores31.one(a,g,k)
def visits(a):
    rows={
      'span31':('open/8/1/0/pair','yes/6/0/1/one','no/7/0/0/pair','cancel/9/1/0/one'),
      'signal31':('blank/6/yes/0/one','count/6/yes/1/one','space/9/open/0/pair','duplicate/9/yes/1/pair'),
      'quote31':('club/1/9/pair','other/1/1/one','both/0/9/pair','assembly/1/1/one'),
      'charge31':('service/0/1/one','lookup/0/1/pair','fee/1/1/one','free/0/9/pair')}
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
        if k in ('paths31','order31'):return sequence(code,k=='paths31',arm)
        if k in NEW:return stores31.run(ex.load(code),k)
        if k=='evidence30':
            return {g+'/'+key:dict(outcome=v['result'],actions=v['actions'],events=events)
                for g,keys in evidence30.CASES.items() for key in keys
                for v,events in [evidence30.inspect_case(fresh(code),g,key)]}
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
    elif arm=='v30' or k in ('compare','paths31'):status='control'
    elif k in NEW and not (HERE/'data/v30'/(k+'.json.xz')).exists():status='new'
    else:status='same' if clean(data,k)==clean(old(k),k) else 'changed'
    return arm,k,sha(encode(data).encode())[:12],status

SCOPE={
 'K':'charge31 quote31 billing30 fee28',
 'GK':'charge31 quote31 billing30 fee28 required',
 'L':'span31 signal31 gap30 continuation29 review30 limits29',
 'P':'span31 signal31 review30 limits29',
 'LP':'span31 signal31 review30 limits29 gap30',
 'D':'quote31 billing30 billing29 fee28',
 'd':'quote31 billing30',
 'O':'quote31 billing30',
 'DO':'quote31 billing30 lag30',
 'F':'charge31 quote31 edge30 short29',
 'f':'charge31 quote31 billing30',
 'Z':'signal31 billing30 billing29 required',
 'V':'charge31 quote31 billing30 edge30',
 'G':'charge31 quote31 billing30 billing29',
 'g':'charge31 quote31 billing30',
 'T':'charge31 quote31 billing30 billing29',
 'C':'charge31 quote31 billing30 billing29 fee28 required lag30',
 'DOC':'quote31 charge31 billing30 fee28'
}
def run(args,record):
    jobs=[]
    for arm in args:
        if arm=='scoped':
            jobs.extend((a,k,record) for a,line in SCOPE.items() for k in line.split())
        else:
            keys=NEW if arm=='v30' else [*runs.order(),*runs.EXTRA,*NEW]
            assert keys
            jobs.extend((arm,k,record) for k in keys)
    with ProcessPoolExecutor(max_workers=8) as pool:
        for j in as_completed([pool.submit(task,job) for job in jobs]):print(*j.result(),flush=True)
    for arm in args:
        if arm not in ('scoped','v30'):print(*task((arm,'paths31',record)),flush=True)

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    args=sys.argv[1:]
    record='--record' in args
    args=[x for x in args if x!='--record']
    if args[0]=='only':
        for k in args[2:]:print(*task((args[1],k,record)),flush=True)
    else:run(args,record)

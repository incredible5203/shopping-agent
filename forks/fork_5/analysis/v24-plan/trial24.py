"""Replay old schedules and independently scripted stores on release-pinned code."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from variants24 import *
import cases24,trace19
from concurrent.futures import ProcessPoolExecutor,as_completed
from types import ModuleType,SimpleNamespace
t=b.t
c=t.c
NEW=(*cases24.POP,'receipt','order24')
FINAL='BOSR'

@lru_cache(None)
def pinned():
    build=b.read('../../agent_v23.json')['build_commit']
    code=source()
    for n in ('agent.py','dist/agent.py'):assert b.git(build,FORK/n)==code.encode()
    assert b.source('agent_v23.py')==code
    return dict(sha256=SHA,bytes=len(code.encode()),build=build)

def comparison(arm):
    comp=c.language.base.plan.compare10
    with patch.object(comp.t,'trial',variant),patch.object(comp,'FINAL',arm),patch.object(
        comp.o,'pin',pinned),patch.object(comp.o,'SOURCE',variant('v23').encode()),patch.object(
        comp.o,'SHA',SHA),patch.object(comp.o,'read',lambda _:b.read('audit.json')):
        return comp.compare()

def get(arm,k):return read('data/'+arm+'/'+k+'.json.xz')
def old(k):return runs.expected(k) if k in runs.GROUPS else get('v23',k)
def clean(d,k):return t.clean(d,'events' if k=='paths23' else k)
def history(d,arm):
    with patch.object(t,'identity',identity):return t.history(d,arm)

def visits(a):
    spec={'forbid':('charge','forbid/1/pair'),'free':('one','free/0/one'),'permit':('charge','approved/0/one'),
          'absent':('one','ambiguous/0/pair'),'answer':('facts','answer/0/pair'),'conflict':('facts','clash/1/one'),
          'late':('delay','7/0/one'),'limit':('charge','short/1/one')}
    result={k:(lambda x=x:cases24.page(a,*x)) for k,x in spec.items()}
    for key in ('wrong-id','normal','linked','partial'):
        result[key]=lambda key=key:cases24.receipt(a,key+'/combined/whole')
    return result

def sequence(code,trace):
    a=ex.load(code)
    fns=visits(a)
    if trace:
        watched=set(get(FINAL,'compare')['changed'])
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
        if k in ('paths24','order24'):return sequence(code,k=='paths24')
        if k in NEW:return cases24.run(ex.load(code),k)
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
    elif arm=='v23' or k in ('compare','paths24'):status='control'
    elif k in NEW and not (HERE/'data/v23'/(k+'.json.xz')).exists():status='new'
    else:status='same' if clean(data,k)==clean(old(k),k) else 'changed'
    return arm,k,sha(encode(data).encode())[:12],status

SCOPE={'B':'charge one pages','O':'facts one pages','S':'one pages','R':'receipt replacement repairs repeat',
       'K':'delay charge','d':'charge','r':'charge','w':'charge','b':'charge','a':'facts','f':'facts','s':'one','u':'receipt',
       'BS':'charge one','OS':'facts one','BO':'charge facts','BOS':'charge facts one delay receipt'}
def run(args,record):
    jobs=[]
    for arm in args:
        if arm=='scoped':
            jobs.extend((a,k,record) for a,line in SCOPE.items() for k in line.split())
        else:
            keys=NEW if arm=='v23' else [*runs.order(),*NEW] if arm==FINAL else []
            assert keys
            jobs.extend((arm,k,record) for k in keys)
    with ProcessPoolExecutor(max_workers=5) as pool:
        for j in as_completed([pool.submit(task,job) for job in jobs]):print(*j.result(),flush=True)
    if FINAL in args:print(*task((FINAL,'paths24',record)),flush=True)

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    args=sys.argv[1:]
    record='--record' in args
    args=[x for x in args if x!='--record']
    if args[0]=='only':
        for k in args[2:]:print(*task((args[1],k,record)),flush=True)
    else:run(args,record)

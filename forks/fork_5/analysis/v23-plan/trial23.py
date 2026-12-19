"""Paired, in-memory store trials based on the verified fork_5 v22 source."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core23 import *
import trace22,cross22,mixed20,money23,prices22,exercise5
from concurrent.futures import ProcessPoolExecutor,as_completed
from importlib import import_module

t=b.t
c=t.t.c
METHODS=dict(M='money23',R='replace23',P='pages23',F='terms23',G='terms23',E='pages23',D='pages23')
NEW=dict(money='money23',replacement='replace23',pages='pages23',terms='terms23')

@lru_cache(None)
def pinned():
    build=b.read('../../agent_v22.json')['build_commit']
    code=b.source('agent_v22.py')
    assert all(b.source(n)==code for n in b.SOURCES)
    for n in ('agent.py','dist/agent.py'):assert b.git(build,FORK/n)==code.encode()
    return dict(sha256=SHA,bytes=len(code.encode()),build=build)

@lru_cache(None)
def variant(arm):
    pinned()
    if arm=='v22':return b.source('agent_v22.py')
    code=room()
    for ch in arm:
        code=import_module(METHODS[ch]).apply(code,*dict(F=['proof'],G=['guarded'],E=['evidence'],D=['direction']).get(ch,[]))
        assert len(code.encode())<900000
    compile(code,'<trial>','exec')
    return code

def identity(arm):
    raw=variant(arm).encode()
    return dict(sha256=sha(raw),bytes=len(raw))

def comparison(arm):
    comp=c.language.base.plan.compare10
    with patch.object(comp.t,'trial',variant),patch.object(comp,'FINAL',arm),patch.object(
        comp.o,'pin',pinned),patch.object(comp.o,'SOURCE',variant('v22').encode()),patch.object(
        comp.o,'SHA',SHA),patch.object(comp.o,'read',lambda _:b.read('audit.json')):
        return comp.compare()

def test(code,k):
    if k in NEW:return import_module(NEW[k]).run(code)
    if k=='witness':
        with patch.object(trace22,'variant',lambda _:code):return trace22.witnesses(b.FINAL)
    if k=='notice':return exercise5.d.run(ex.load(code),'end/one-step')
    if k=='paid_changes':return t.reader22.panel(code,list(runs.expected(k)))
    if k=='overlap':return t.shelves22.overlap(code)
    if k=='repairs':return cross22.repairs(code)
    if k=='repeat':return cross22.repairs(code,cross22.Repeat)
    if k=='surcharge':return t.reader22.extra(code)
    if k=='full':return mixed20.run(code)
    return t.test(code,k)

def get(arm,k):return read('data/'+arm+'/'+k+'.json.xz')
def old(k):return runs.expected(k) if k in runs.GROUPS else get('v22',k)
def clean(d,k):return t.clean(d,'events' if k=='witness' else k)
def history(d,arm):
    with patch.object(t,'identity',identity):return t.history(d,arm)

def schedule():
    front='history compare readers locks combined stress refresh fees contact sequence articles discover duration'.split()
    keys=front+[k for k in (*NEW,*runs.GROUPS) if k not in front]
    assert len(set(keys))==len(keys)==80+len(NEW)
    return keys
def task(job):
    arm,k,record=job
    code=variant(arm)
    d=normalize(comparison(arm) if k=='compare' else test(code,k))
    path='data/'+arm+'/'+k+'.json.xz'
    check(path,d,record)
    if k=='history':
        history(d,arm)
        status='mapped'
    elif arm=='v22' or k=='compare':status='control'
    elif k in NEW and not (HERE/'data/v22'/(k+'.json.xz')).exists():status='new'
    else:status='same' if clean(d,k)==clean(old(k),k) else 'changed'
    return arm,k,sha(encode(d).encode())[:12],status

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    args=sys.argv[1:]
    record=args[:1]==['--record']
    if record:args=args[1:]
    arm=args[0]
    keys=schedule() if args[1:]==['all'] else NEW if args[1:]==['new'] else args[1:]
    print(arm,identity(arm),flush=True)
    with ProcessPoolExecutor(max_workers=5) as pool:
        for j in as_completed([pool.submit(task,(arm,k,record)) for k in keys]):print(*j.result(),flush=True)

"""Paired, reversible candidate trials on actual v20 bytes."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from gap21 import *
import fee21,conditional21,mixed21,catalog21,locks21
import products20,refresh20,fee20,mixed20,trace20,exercise20,trial20,history19,spectrum20
from ablate21 import save,read,study,verdict
from functools import lru_cache
import json,subprocess
from concurrent.futures import ProcessPoolExecutor,as_completed

@lru_cache(None)
def pinned():
    build=json.loads((FORK/'agent_v20.json').read_bytes())['build_commit']
    code=b.source('agent_v20.py')
    assert all(b.source(n)==code for n in b.SOURCES)
    for n in ('agent.py','dist/agent.py'):assert b.git(build,FORK/n)==code.encode()
    return dict(sha256=SHA,bytes=len(code.encode()),build=build)

@lru_cache(None)
def variant(arm):
    pinned()
    if arm=='v20':return b.source('agent_v20.py')
    code=room()
    methods=dict(M=mixed21.apply,C=catalog21.apply,T=lambda src:catalog21.apply(src,'known'),F=fee21.apply,A=conditional21.apply,
                 L=locks21.apply,O=lambda src:locks21.apply(src,'observed'))
    for letter in arm:
        code=methods[letter](code)
        assert len(code.encode())<900000
    compile(code,'<trial>','exec')
    return code

def identity(arm):
    data=variant(arm).encode()
    return dict(bytes=len(data),sha256=sha(data))
def comparison(arm):
    comp=c.language.base.plan.compare10
    with patch.object(comp.t,'trial',variant),patch.object(comp,'FINAL',arm),patch.object(
        comp.o,'pin',pinned),patch.object(comp.o,'SOURCE',variant('v20').encode()),patch.object(
        comp.o,'SHA',SHA),patch.object(comp.o,'read',lambda _:b.read('audit.json')):
        return comp.compare()

def test(code,k):
    if k=='late':return trace20.replies(code)
    if k=='spectrum':return spectrum20.forms(ex.load(code))
    if k=='mixed':
        return {key:{field:v[field] for field in ('input','result','actions','expected','cart','evidence')}
                for key,v in mixed20.run(code).items()}
    new=dict(condition=conditional21.run,cost=fee21.run,owners=mixed21.run,inventory=catalog21.run,locks=locks21.run,stresslocks=locks21.adverse,suppliers=catalog21.signals,placeholders=catalog21.placeholders)
    if k in new:return new[k](code)
    if k=='trace':
        with patch.object(trace20,'variant',lambda _:code):return trace20.events(trace20.FINAL)
    with patch.object(trial20,'variant',lambda _:code):
        return trial20.endpoint(trace20.FINAL,k)

def old(k):
    if k in exercise20.GROUPS:return exercise20.expected(k)
    return read('data/v20/'+k+'.json.xz')

def strip(obj,k):
    d=c.deepcopy(obj)
    if k=='controls':
        for v in d.values():
            for e in v['events']:e.pop('line',None)
    if k in ('trace','traces','proof'):
        for v in d.values():
            for e in v['events'].values():e.pop('lines',None)
    return d

def check_history(d,arm):
    current=identity(arm)['sha256']
    for k in c.tests.saved('history')['matched']:assert d[k]['digest']==history19.strict(k,current),k
    assert d['tail']['digests']['previous']==history19.previous(current)
    return c.language.verify15.earlier(c.deepcopy(d))

def task(args):
    arm,k,record=args
    code=variant(arm)
    value=normalize(comparison(arm) if k=='compare' else test(code,k))
    path='data/'+arm+'/'+k+'.json.xz'
    if record:save(path,value)
    assert read(path)==value
    if k=='history':
        check_history(value,arm)
        status='mapped'
    elif arm=='v20' or k=='compare':status='control'
    elif k not in exercise20.GROUPS and not (HERE/'data/v20'/(k+'.json.xz')).exists():status='new'
    else:status='same' if strip(value,k)==strip(old(k),k) else 'changed'
    return arm,k,sha(encode(value).encode())[:12],status

NEW=('condition','cost','owners','inventory','locks','stresslocks','suppliers','placeholders')
def schedule():
    first='history compare locks combined stress refresh fees cost products owners bill'.split()
    return first+[k for k in (*exercise20.GROUPS,*NEW) if k not in first]

if __name__=='__main__':
    args=sys.argv[1:]
    assert __debug__ and Path.cwd()==ROOT
    record=args[:1]==['--record']
    if record:args=args[1:]
    arms=args[0].split(',')
    keys=schedule() if args[1:]==['all'] else args[1:]
    jobs=[]
    for arm in arms:
        print(arm,identity(arm),flush=True)
        jobs.extend((arm,k,record) for k in keys)
    with ProcessPoolExecutor(max_workers=5) as pool:
        for j in as_completed([pool.submit(task,a) for a in jobs]):print(*j.result(),flush=True)

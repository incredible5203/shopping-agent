"""Compare changes to the immutable v21 release across independent task formats."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core22 import *
from measure22 import read,save,check
import reserve22, reader22, items22, shelves22, prices22
import pressure21,contact21,sequence21,history19,trial20
from concurrent.futures import ProcessPoolExecutor,as_completed
from functools import lru_cache

@lru_cache(None)
def pinned():
    build=b.read('../../agent_v21.json')['build_commit']
    code=b.source('agent_v21.py')
    assert all(b.source(n)==code for n in b.SOURCES)
    for n in ('agent.py','dist/agent.py'):assert b.git(build,FORK/n)==code.encode()
    return dict(sha256=SHA,bytes=len(code.encode()),build=build)

@lru_cache(None)
def variant(arm):
    pinned()
    if arm=='v21':return b.source('agent_v21.py')
    code=room()
    methods=dict(N=lambda src:signatures(src)[0],T=lambda src:shelves22.apply(src,'retain'),S=shelves22.apply,I=items22.apply,F=lambda src:reader22.apply(src,'waived'),
                 B=reader22.apply,A=prices22.apply,R=reserve22.apply,L=lambda src:reserve22.apply(src,"simple"))
    for letter in arm:
        code=methods[letter](code)
        assert len(code.encode())<900000
    compile(code,'<trial>','exec')
    return code

def identity(arm):
    raw=variant(arm).encode()
    return dict(sha256=sha(raw),bytes=len(raw))

def comparison(arm):
    comp=t.c.language.base.plan.compare10
    with patch.object(comp.t,'trial',variant),patch.object(comp,'FINAL',arm),patch.object(
        comp.o,'pin',pinned),patch.object(comp.o,'SOURCE',variant('v21').encode()),patch.object(
        comp.o,'SHA',SHA),patch.object(comp.o,'read',lambda _:b.read('audit.json')):
        return comp.compare()

def test(code,k):
    fresh=dict(pressure=pressure21.run,contact=contact21.run,sequence=sequence21.schedule,prices=prices22.run,
               duration=reserve22.run,readers=reader22.run,articles=items22.run,discover=shelves22.run,
               revision=shelves22.revisions)
    if k in fresh:return fresh[k](code)
    if k=='events':
        with patch.object(sequence21,'variant',lambda _:code):return sequence21.traces(b.FINAL)
    return t.test(code,'prices' if k=='formerprices' else k)

def old(k):
    if k=='formerprices':return runs.expected('prices')
    if k in runs.GROUPS and k not in NEW:return runs.expected(k)
    return get('v21',k)
def get(arm,k):return read('data/'+arm+'/'+k+'.json.xz')
def clean(v,k):return t.strip(v,'trace' if k=='events' else k)
def history(d,arm):
    with patch.object(t,'identity',identity):
        checks=t.check_history(d,arm)
        assert checks==t.c.tests.saved('history')['checks']
        return checks

NEW=('prices','duration','readers','articles','discover','revision')
def schedule():
    front='history compare readers locks combined stress refresh fees contact sequence articles discover duration'.split()
    prior=['formerprices' if k=='prices' else k for k in runs.GROUPS]
    keys=front+[k for k in (*prior,*NEW) if k not in front]
    assert len(set(keys))==len(keys)==72
    return keys

def task(job):
    arm,k,record=job
    code=variant(arm)
    d=normalize(comparison(arm) if k=='compare' else test(code,k))
    path='data/'+arm+'/'+k+'.json.xz'
    check(path,d,record)
    if k=='history' and arm=='TIFAL':
        assert d['independent']==dict(file='lab3.py',fn='load',line=17,reason='',unmatched=True)
        status='over limit with the injected historical negative control'
    elif k=='history' and arm in ('SIFAR','TIFAR'):
        assert d['tail']['unmatched'] and d['tail']['reason']=="('fresh', ['end/one-step'])"
        status='failed one-step control'
    elif k=='history':
        history(d,arm)
        status='mapped'
    elif arm=='v21' or k=='compare':status='control'
    elif k in NEW and not (HERE/'data/v21'/(k+'.json.xz')).exists():status='new'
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

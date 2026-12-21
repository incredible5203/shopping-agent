"""Fresh visits in alternate order and a digest check of each control and changed visit."""
from pathlib import Path
from multiprocessing import get_context
from collections import Counter
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
A=J.parent
B=A/'v102-build'
P=A/'v103-plan'
I=runpy.run_path(str(J/'implement-Codex.py'))
V=runpy.run_path(str(A/'v97-build/physical-Codex.py'))
adapt,D,X,R,K,L,U,Z,sha,read,pack=[V[k]for k in ('adapt','D','X','R','K','L','U','Z','sha','read','pack')]
ref=read(B/'physical-Codex.json')
screen=read(P/'screen-scoped-Codex.json')
delta=D['unpack'](P/'screen-scoped-Codex.json.xz')
def run(n):return replay(n)
def physical(q):
    global replay
    extra=V['B']['decks']()|dict(limits=(R['visit'],L['cases']()),fees=(K['visit'],K['cases']()))
    V['load'].__globals__['G']=I
    replay=adapt(V['replay'],('pair97.py','rights103.py'),('keys[::2]+keys[1::2][::-1]','keys[1::2]+keys[::2][::-1]'))
    replay.__globals__.update(q=q,extra=extra,doc=screen)
    result={}
    if '--resume'in sys.argv:
        for n in ref['panels']:
            f=q/('result-'+n+'.json')
            if f.is_file():result[n]=read(f)
    order=sorted(ref['panels'].keys()-result.keys(),key=lambda n:(-ref['panels'][n]['visits'],n))
    with get_context('fork').Pool(4,maxtasksperchild=5)as pool:result.update(pool.imap_unordered(run,order))
    assert all(result.values()),[n for n in result if not result[n]]
    counts=Counter()
    for n,r in result.items():
        prev=ref['panels'][n]
        assert prev['observed']==screen['results'][n]['baseline']
        assert r['observed']==screen['results'][n]['observed']
        if n not in delta:assert r==prev
        else:assert r['inputs']==prev['inputs']and r['visits']==prev['visits']
        if n in D['panels']:counts.update(r['outcomes'])
    expected=read(P/'verified-Codex.json')['stores']['primary']
    assert counts==expected
    print(counts,flush=True)
    guards=adapt(Z['study'],('terms96','rights103'),(V['G']['BASE'],I['PIN']))(q)
    assert guards==ref['guards']
    (q/'physical.json').write_text(json.dumps(dict(panels=result,primary=counts,guards=guards),indent=1,sort_keys=True)+'\n')
def mix(q):
    raw=adapt(U['run'],("'base95','terms96'","'base102','rights103'"))(q)
    prior=D['unpack'](B/'mix-Codex.json.xz')['observed']
    assert len(prior)==1097 and prior.keys()==raw['observed'].keys()
    for name,(b,t) in raw['observed'].items():
        n,k=name.split('/',1)
        assert b==prior[name][1]
        assert t==(sha(pack(delta[n][k][2]))if k in delta.get(n,{})else b)
    assert len(set(raw['schedules']))==1
    assert len(raw['measurements'])==3291 and all(r[4][-1]>=r[3][-1]>=0 for r in raw['measurements'])
    (q/'mix.json.xz').write_bytes(lzma.compress(pack(raw),preset=3))
    print(adapt(U['summarize'],('base95','base102'),('terms96','rights103'))(raw))
if __name__=='__main__':
    q=Path(sys.argv[1])
    assert sha((q/'arms/base102.py').read_bytes())==I['BASE']
    assert sha((q/'arms/rights103.py').read_bytes())==I['PIN'] and screen['program']['sha256']==I['PIN']
    (mix if '--mix'in sys.argv else physical)(q)

"""Fresh stores in another order, per-turn comparisons and refusal perturbations."""
from pathlib import Path
from multiprocessing import get_context
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
B=J.parent/'v97-build'
I=runpy.run_path(str(J/'implement-Codex.py'))
V=runpy.run_path(str(B/'physical-Codex.py'))
adapt,D,X,R,K,L,U,Z,P,sha,read,pack=[V[k]for k in ('adapt','D','X','R','K','L','U','Z','P','sha','read','pack')]
def run(n):
    return replay(n)
def physical(q):
    global replay
    extra=V['B']['decks']()|dict(limits=(R['visit'],L['cases']()),fees=(K['visit'],K['cases']()))
    V['load'].__globals__['G']=I
    replay=adapt(V['replay'],('pair97.py','wait98.py'),('keys[::2]+keys[1::2][::-1]','keys[1::2]+keys[::2][::-1]'))
    replay.__globals__.update(q=q,extra=extra)
    ref=read(B/'physical-Codex.json')
    result={}
    if '--resume'in sys.argv:
        for n in ref['panels']:
            f=q/('result-'+n+'.json')
            if f.is_file():result[n]=read(f)
    order=sorted(ref['panels'].keys()-result.keys(),key=lambda n:(-ref['panels'][n]['visits'],n))
    with get_context('fork').Pool(4,maxtasksperchild=4)as pool:result.update(pool.imap_unordered(run,order))
    assert all(result.values()),[n for n in result if not result[n]]
    report=V['verify'](result)
    report['guards']=adapt(Z['study'],('terms96','wait98'),(V['G']['BASE'],I['PIN']))(q)
    assert report==ref
    (q/'physical.json').write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
    print(report['primary'])
def mix(q):
    raw=adapt(U['run'],("'base95','terms96'","'base97','wait98'"))(q)
    prior=D['unpack'](B/'mix-Codex.json.xz')['observed']
    assert len(prior)==1097 and raw['observed']=={k:[t,t]for k,(b,t)in prior.items()}
    assert len(set(raw['schedules']))==1
    assert len(raw['measurements'])==3291 and all(r[3][-1]==r[4][-1]>=0 for r in raw['measurements'])
    (q/'mix.json.xz').write_bytes(lzma.compress(pack(raw),preset=3))
    print(adapt(U['summarize'],('base95','base97'),('terms96','wait98'))(raw))
if __name__=='__main__':
    q=Path(sys.argv[1])
    assert sha((q/'arms/base97.py').read_bytes())==I['BASE']
    assert sha((q/'arms/wait98.py').read_bytes())==I['PIN']
    (mix if '--mix'in sys.argv else physical)(q)

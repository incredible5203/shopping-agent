"""Re-run the selected behavior with the original input generators and time-of-action expectations."""
from pathlib import Path
from multiprocessing import get_context
import runpy,sys,json,time,subprocess
J=Path(__file__).resolve().parent
P=J.parent/'v106-plan/recheck'
I=runpy.run_path(str(J/'implement-Codex.py'))
read,sha=I['read'],I['sha']
X=runpy.run_path(str(P/'interrupt-Codex.py'))
H,D,G,pack=[X[k] for k in ('H','D','G','pack')]
def expected():
    return dict(program=I['META'],archives={n:read(P/(n+'-Codex.json'))['archive']for n in ('interrupt','limits','full-scoped','screen-scoped','products')},
        sellers=read(P/'sellers-Codex.json'),prior=read(P/'prior-Codex.json'),additional=read(P/'verified-Codex.json')['observations'])
def focused(job):return prior['run'](job)
def replay(job):
    n,arm=job
    cs,baseline,delta=decks[n]
    path=root/f'arms/{arm}.py'
    pair=H['load'](str(path))
    ms=[]
    for k,c in sorted(cs.items(),reverse=arm!='scoped'):
        start=time.process_time_ns()
        t=H['visit'](G['R']['visit'],pair,c)
        ms.append((time.process_time_ns()-start)/1000000)
        expected=delta.get(k,baseline[k])if arm=='scoped'else baseline[k]
        assert t==expected,(n,arm,k,{x:[t[x],expected[x]] for x in t if t[x]!=expected[x]})
        if arm=='scoped':
            assert not G['timing'](c,t)[1]
            assert t['result']['paid']==c['expected']['paid']
            assert t['result']['receipt']==c['expected']['receipt']
    print(n,arm,len(ms),flush=True)
    return n,arm,dict(cpu=sum(ms)/1000,median_ms=sorted(ms)[len(ms)//2],p95_ms=sorted(ms)[int(.95*len(ms))],visits=len(ms))
def run(q):
    global prior,decks,root
    root=q/'contracts'
    (root/'arms').mkdir(parents=True,exist_ok=True)
    b=(I['F']/'agent_v105.py').read_bytes()
    arms=dict(scoped=(q/'arms/basket106.py').read_bytes(),base105=b,rename=I['replace_names'](b,I['aliases']))
    assert sha(arms['scoped'])==I['PIN']and sha(b)==I['BASE']
    (root/'arms/scoped.py').write_bytes(arms['scoped'])
    (root/'meta.json').write_text(json.dumps(dict(scoped=I['META'])))
    doc=expected()
    prior=runpy.run_path(str(P/'prior-Codex.py'))
    decks={n:prior['source'](n)for n in doc['prior']['results']}
    prior['run'].__globals__.update(decks=decks,path=root/'arms/scoped.py')
    with get_context('fork').Pool(3) as pool:
        for n,i,r in pool.imap_unordered(focused,doc['prior']['orders']):assert r==doc['prior']['results'][n]
    for n,h in doc['archives'].items():assert sha((P/(n+'-Codex.json.xz')).read_bytes())==h
    cases=X['cases']()
    times={}
    decks={}
    for n,cs in [('interrupt',cases),('limits',runpy.run_path(str(P/'limits-Codex.py'))['controls']())]:
        d=D['unpack'](P/(n+'-Codex.json.xz'))
        assert cs==d['inputs']
        decks[n]=(cs,d['base'],d['delta']['scoped'])
    for arm,raw in arms.items():(root/f'arms/{arm}.py').write_bytes(raw)
    with get_context('fork').Pool(3) as pool:
        for n,arm,row in pool.imap_unordered(replay,[(n,a)for n in decks for a in arms]):
            if n=='interrupt':times[arm]=row
    (q/'effort.json').write_text(json.dumps(times,sort_keys=True,indent=1)+'\n')
    subprocess.run([sys.executable,'-IB',str(P/'previous-Codex.py'),'sellers',str(root)],check=True)
    (root/'verified.json').write_text(json.dumps(doc,sort_keys=True))
if __name__=='__main__':run(Path(sys.argv[1]))

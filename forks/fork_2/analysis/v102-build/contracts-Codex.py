"""Interleave all focused and second-correction cases, then recheck the original auxiliary contracts."""
from pathlib import Path
from itertools import zip_longest
import runpy,sys,time,json
J=Path(__file__).resolve().parent
P=J.parent/'v102-plan'
I=runpy.run_path(str(J/'implement-Codex.py'))
read,sha=I['read'],I['sha']
def run(q):
    root=q/'contracts'
    root.mkdir(exist_ok=True)
    source=q/'arms/scope102.py'
    t=runpy.run_path(str(P/'trials-Codex.py'))
    t['build'](root,I['F']/'agent_v101.py')
    target=root/'arms/combined.py'
    assert sha(source.read_bytes())==I['PIN'] and source.read_bytes()==target.read_bytes()
    target.write_bytes(source.read_bytes())
    X=runpy.run_path(str(P/'contrast-Codex.py'))
    H,D=X['H'],X['D']
    d=D['unpack'](P/'contrast-Codex.json.xz')
    scoped=runpy.run_path(str(P/'separate-Codex.py'))
    m,cs=scoped['deck']()
    e=D['unpack'](P/'separate-Codex.json.xz')
    assert e['cases']==json.loads(X['pack'](cs))
    groups=X['decks']()
    batches=[[(n,k,m,c)for k,(m,c)in g.items()]for n,g in groups.items()]

    batches.append([('separate',k,m,c)for k,c in cs.items()])
    mixed=[x for batch in zip_longest(*batches)for x in batch if x]
    assert len(mixed)==2409
    times={}
    for arm in ('combined','base101','rename'):
        pair=H['load'](str(root/f'arms/{arm}.py'))
        st=time.process_time()
        start=time.monotonic()
        ms=[]
        for n,k,m,c in reversed(mixed):
            t0=time.perf_counter_ns()
            obs=X['visit'](m,pair,c)
            ms.append((time.perf_counter_ns()-t0)/1000000)
            if n=='separate':
                ref=e['base101'if arm=='rename'else arm][k]
            else:
                assert c==d['inputs'][n][k]
                ref=d['changes'][arm][n].get(k,d['base'][n][k])
            assert obs==ref,(n,k,arm)
        times[arm]=dict(cpu=time.process_time()-st,seconds=time.monotonic()-start,median_ms=sorted(ms)[1204],p95_ms=sorted(ms)[2288],visits=len(ms))
        print(arm,times[arm],flush=True)
    (q/'effort.json').write_text(json.dumps(times,sort_keys=True,indent=1)+'\n')
    follow=runpy.run_path(str(P/'follow-Codex.py'))
    raw,r=follow['check'](root)
    assert raw==(P/'follow-Codex.json.xz').read_bytes()and r==read(P/'follow-Codex.json')
    (root/'follow-Codex.json').write_text(json.dumps(r,sort_keys=True))
    body=(P/'preserve-Codex.py').read_text().replace("(J/'preserved-Codex.json')","(q/'preserved-Codex.json')")
    # Bind the original fixture paths to the study and redirect only its report.
    g=dict(__file__=str(P/'preserve-Codex.py'),__name__='study')
    exec(compile(body,'auxiliary','exec'),g)
    g['run'](root)
    assert read(root/'preserved-Codex.json')==read(P/'preserved-Codex.json')
if __name__=='__main__':run(Path(sys.argv[1]))

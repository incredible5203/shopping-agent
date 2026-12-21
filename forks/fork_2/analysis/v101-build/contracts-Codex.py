"""Interleave all focused and second-correction cases, then recheck the original auxiliary contracts."""
from pathlib import Path
from itertools import zip_longest
import runpy,sys,time,json
J=Path(__file__).resolve().parent
P=J.parent/'v101-plan'
I=runpy.run_path(str(J/'implement-Codex.py'))
read,sha=I['read'],I['sha']
def run(q):
    root=q/'contracts'
    root.mkdir(exist_ok=True)
    source=q/'arms/renew101.py'
    t=runpy.run_path(str(P/'trials-Codex.py'))
    t['build'](root,I['F']/'agent_v100.py')
    target=root/'arms/combined.py'
    assert sha(source.read_bytes())==I['PIN'] and source.read_bytes()==target.read_bytes()
    target.write_bytes(source.read_bytes())
    X=runpy.run_path(str(P/'contrast-Codex.py'))
    H,D=X['H'],X['D']
    d=D['unpack'](P/'contrast-Codex.json.xz')
    e=D['unpack'](P/'continuity-Codex.json.xz')
    groups=X['decks']()
    batches=[[(n,k,m,c)for k,(m,c)in g.items()]for n,g in groups.items()]
    lamp=H['get']('lamps')[0]
    batches.append([('later101',k,lamp,c)for k,c in e['cases'].items()])
    mixed=[x for batch in zip_longest(*batches)for x in batch if x]
    assert len(mixed)==1262
    times={}
    for arm in ('combined','base100','rename'):
        pair=H['load'](str(root/f'arms/{arm}.py'))
        st=time.process_time()
        start=time.monotonic()
        ms=[]
        for n,k,m,c in reversed(mixed):
            t0=time.perf_counter_ns()
            obs=X['visit'](m,pair,c)
            ms.append((time.perf_counter_ns()-t0)/1000000)
            if n=='later101':
                ref=e['observations']['base100'if arm=='rename'else arm][k]
            else:
                assert c==d['inputs'][n][k]
                ref=d['changes'][arm][n].get(k,d['base'][n][k])
            assert obs==ref,(n,k,arm)
        times[arm]=dict(cpu=time.process_time()-st,seconds=time.monotonic()-start,median_ms=sorted(ms)[631],p95_ms=sorted(ms)[1198],visits=len(ms))
        print(arm,times[arm],flush=True)
    (q/'effort.json').write_text(json.dumps(times,sort_keys=True,indent=1)+'\n')
    body=(P/'preserve-Codex.py').read_text().replace("(J/'preserved-Codex.json')","(q/'preserved-Codex.json')")
    # Bind the original fixture paths to the study and redirect only its report.
    g=dict(__file__=str(P/'preserve-Codex.py'),__name__='study')
    exec(compile(body,'auxiliary','exec'),g)
    g['run'](root)
    assert read(root/'preserved-Codex.json')==read(P/'preserved-Codex.json')
if __name__=='__main__':run(Path(sys.argv[1]))

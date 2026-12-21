"""Replay the three source controls and verify new buyer and seller contracts from the plan."""
from pathlib import Path
from itertools import zip_longest
import runpy,sys,time,json,lzma,inspect
J=Path(__file__).resolve().parent
P=J.parent/'v104-plan'
I=runpy.run_path(str(J/'implement-Codex.py'))
read,sha=I['read'],I['sha']
def expected():
    return dict(program=I['META'],archives={n:read(P/(n+'-Codex.json'))['archive']for n in ('renewed','recheck','revised','snapshot')},
                visits=dict(focus=1756,fees=768,revision=240,observations=384))
def run(q):
    root=q/'contracts/phase3'
    (root/'arms').mkdir(parents=True,exist_ok=True)
    source=(q/'arms/buyer104.py').read_bytes()
    base=(I['F']/'agent_v103.py').read_bytes()
    controls=dict(renew=source,base103=base,rename=I['replace_names'](base,dict(_dump='_d',_fact_block='_g')))
    meta=read(P/'renewed-Codex.json')['programs']
    meta['rename']=read(P/'contrast-Codex.json')['programs']['rename']
    for a,data in controls.items():
        assert sha(data)==meta[a]['sha256']
        (root/f'arms/{a}.py').write_bytes(data)
    (root/'meta.json').write_text(json.dumps({a:meta[a]for a in ('base103','renew')}))
    X=runpy.run_path(str(P/'contrast-Codex.py'))
    H,D=X['H'],X['D']
    d=D['unpack'](P/'renewed-Codex.json.xz')
    groups=X['decks']()
    batches=[[(n,k,m,c)for k,(m,c)in g.items()]for n,g in groups.items()]
    mixed=[x for batch in zip_longest(*batches)for x in batch if x]
    assert len(mixed)==1756
    times={}
    for arm in controls:
        pair=H['load'](str(root/f'arms/{arm}.py'))
        st=time.process_time()
        start=time.monotonic()
        ms=[]
        for n,k,m,c in reversed(mixed):
            t0=time.perf_counter_ns()
            obs=X['visit'](m,pair,c)
            ms.append((time.perf_counter_ns()-t0)/1000000)
            assert c==d['inputs'][n][k]
            ref=d['changes']['base103'if arm=='rename'else arm][n].get(k,d['base'][n][k])
            assert obs==ref,(n,k,arm)
        times[arm]=dict(cpu=time.process_time()-st,seconds=time.monotonic()-start,median_ms=sorted(ms)[878],p95_ms=sorted(ms)[1668],visits=len(ms))
        print(arm,times[arm],flush=True)
    (q/'effort.json').write_text(json.dumps(times,sort_keys=True,indent=1)+'\n')
    doc=expected()
    for n,h in doc['archives'].items():
        assert sha((P/(n+'-Codex.json.xz')).read_bytes())==h
    for script,fn,archive in [('shipping','study','recheck'),('reprice','run','revised'),('snapshot','study','snapshot')]:
        code=(P/(script+'-Codex.py')).read_text()
        body=code[code.index('def '+fn+'('):]
        if script=='shipping':
            body=body[:body.index('    assert data[')]+"    return dict(cases=cases,rows=data)\n"
        else:body=body.split('if __name__')[0]
        scope=dict(X,J=P)
        exec(compile(body,script+'-seller','exec'),scope)
        rows=scope[fn](root)
        target=D['unpack'](P/(archive+'-Codex.json.xz'))
        for key,g in rows.items():
            if key=='cases':assert g==target[key]
            else:
                assert set(g)=={'renew','base103'}
                for a,t in g.items():assert t==target[key][a],(script,a)
        print(archive,len(rows['cases']),flush=True)
    (root.parent/'verified.json').write_text(json.dumps(doc,sort_keys=True))
if __name__=='__main__':run(Path(sys.argv[1]))

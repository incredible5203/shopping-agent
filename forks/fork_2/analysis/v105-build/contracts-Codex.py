"""Re-run the selected and rejected interpretations with the numbered buyer and seller inputs."""
from pathlib import Path
from itertools import zip_longest
import runpy,sys,json,time
J=Path(__file__).resolve().parent
P=J.parent/'v105-plan'
I=runpy.run_path(str(J/'implement-Codex.py'))
read,sha=I['read'],I['sha']
def expected():
    return dict(program=I['META'],archives={n:read(P/(n+'-Codex.json'))['archive']for n in ('contrast','buyer','full-scoped','screen-scoped')},
        sellers=read(P/'sellers-Codex.json'),visits=dict(focus=1267,buyer=624,fees=768,revision=240,observations=384))
def run(q):
    root=q/'contracts'
    (root/'arms').mkdir(parents=True,exist_ok=True)
    b=(I['F']/'agent_v104.py').read_bytes()
    arms=dict(scoped=(q/'arms/hold105.py').read_bytes(),base104=b,
        rename=I['replace_names'](b,dict(_plain_words='_o',_roots='_q',_text_words='_t')))
    meta=read(P/'contrast-Codex.json')['programs']
    for n,raw in arms.items():
        assert sha(raw)==meta[n]['sha256']
        (root/f'arms/{n}.py').write_bytes(raw)
    (root/'meta.json').write_text(json.dumps({a:meta[a]for a in arms}))
    X=runpy.run_path(str(P/'contrast-Codex.py'))
    H,D=X['H'],X['D']
    d=D['unpack'](P/'contrast-Codex.json.xz')
    groups=X['decks']()
    batches=[[(n,k,m,c)for k,(m,c)in g.items()]for n,g in groups.items()]
    mixed=[x for batch in zip_longest(*batches)for x in batch if x]
    assert len(mixed)==1267
    times={}
    for arm in arms:
        pair=H['load'](str(root/f'arms/{arm}.py'))
        st=time.process_time()
        ms=[]
        for n,k,m,c in reversed(mixed):
            t0=time.process_time_ns()
            obs=H['visit'](m,pair,c)
            ms.append((time.process_time_ns()-t0)/1000000)
            assert c==d['inputs'][n][k]
            assert obs==d['changes'][arm][n].get(k,d['base'][n][k]),(n,k,arm)
        times[arm]=dict(cpu=time.process_time()-st,median_ms=sorted(ms)[633],p95_ms=sorted(ms)[1203],visits=len(ms))
        print(arm,times[arm],flush=True)
    (q/'effort.json').write_text(json.dumps(times,sort_keys=True,indent=1)+'\n')
    doc=expected()
    for n,h in doc['archives'].items():assert sha((P/(n+'-Codex.json.xz')).read_bytes())==h
    buyer=D['unpack'](P/'buyer-Codex.json.xz')
    m,cs=runpy.run_path(str(P/'buyer-Codex.py'))['cases']()
    assert len(cs)==624 and cs==buyer['cases']
    pair=H['load'](str(root/'arms/scoped.py'))
    for k,c in reversed(list(cs.items())):
        obs=H['visit'](m,pair,c)
        assert obs==buyer['rows']['scoped'][k]
        assert all(obs['result'][key]==v for key,v in c['expected'].items())
    assert runpy.run_path(str(P/'sellers-Codex.py'))['run'](root)==doc['sellers']
    (root/'verified.json').write_text(json.dumps(doc,sort_keys=True))
if __name__=='__main__':run(Path(sys.argv[1]))

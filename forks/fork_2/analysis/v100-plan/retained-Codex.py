"""Preserve all literal intervals and verify previously crossed timing and quotation cases."""
from pathlib import Path
from collections import Counter
import runpy,lzma,json,sys,subprocess
from multiprocessing import get_context
J=Path(__file__).resolve().parent
A=J.parent
P=A/'v98-plan'
B=A/'v98-build'
X=runpy.run_path(str(P/'interactions-Codex.py'))
D,sha,pack,read,H,G=[X[k]for k in ('D','sha','pack','read','H','G')]
def run(n):
    pair=H['load'](str(path))
    t=Counter()
    changed={}
    for k,(m,c)in groups[n].items():
        assert c==old['inputs'][n][k]
        b=old['observed']['joint'].get(n,{}).get(k,old['observed']['base97'][n][k])
        b=updates[n].get(k,b)
        r=H['visit'](m,pair,c)
        if b!=r:changed[k]=r
        t.update(X['X']['evaluate'](c,b,r))
        x,y=G['timing'](c,b)
        w,p=G['timing'](c,r)
        assert w<=x and p<=y
    return n,t,changed
if __name__=='__main__':
    q,arm=Path(sys.argv[1]),sys.argv[2]
    path=q/f'arms/{arm}.py'
    meta=read(q/'meta.json')[arm]
    assert sha(path.read_bytes())==meta['sha256']
    work=q/f'check-{arm}'
    (work/'arms').mkdir(parents=True,exist_ok=True)
    for n,f in [('window',path),('wait98',path),('base96',A.parent/'agent_v96.py')]:
        (work/f'arms/{n}.py').write_bytes(f.read_bytes())
    V=runpy.run_path(str(B/'interval-Codex.py'))
    V['I']['PIN']=meta['sha256']
    V['check'](work)
    intervals=read(work/'interval.json')
    assert intervals==dict(read(B/'interval-Codex.json'),program=meta['sha256'])
    subprocess.run([sys.executable,'-IB',str(A/'v97-plan/challenge-Codex.py'),str(work),'--window'],check=True)
    assert (work/'challenge-joint.json.xz').read_bytes()==(A/'v97-plan/challenge-joint-Codex.json.xz').read_bytes()
    groups=X['decks']()
    old=D['unpack'](P/'interactions-Codex.json.xz')
    updates=D['unpack'](A/'v99-plan/retained-carry-Codex.json.xz')
    stats,changes={},{}
    with get_context('fork').Pool(2)as pool:
        for n,t,d in pool.imap_unordered(run,groups):
            stats[n]=t
            changes[n]=d
            print(n,t)
    raw=lzma.compress(pack(changes),preset=3)
    (J/f'retained-{arm}-Codex.json.xz').write_bytes(raw)
    report=dict(program=meta,archive=sha(raw),stats=stats,intervals=intervals,probe=read(work/'challenge-joint.json'))
    (J/f'retained-{arm}-Codex.json').write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
    assert all(not any(t[k]for k in ('lost','new','contacts','extra','exhausted','local'))for t in stats.values())

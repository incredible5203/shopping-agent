"""Measure both orders on the same visits, retaining exact expectations and process CPU."""
from pathlib import Path
import runpy,time,sys,json
J=Path(__file__).resolve().parent
X=runpy.run_path(str(J.parent/'contrast-Codex.py'))
read,sha,H,D=[X[k]for k in ('read','sha','H','D')]
def run(q):
    data=D['unpack'](J.parent/'contrast-Codex.json.xz')
    groups=X['decks']()
    deck=[(n,k,m,c)for n,g in groups.items()for k,(m,c)in g.items()]
    assert len(deck)==1522
    rows=[]
    for i,arm in enumerate(('base105','scoped','scoped','base105')):
        path=q/f'arms/{arm}.py'
        meta=read(q/'meta.json')[arm]
        assert sha(path.read_bytes())==meta['sha256']
        pair=H['load'](str(path))
        samples=[]
        start=time.process_time()
        for n,k,m,c in (deck if i<2 else reversed(deck)):
            begin=time.process_time_ns()
            t=H['visit'](m,pair,c)
            samples.append((time.process_time_ns()-begin)/1000000)
            assert t==data['changes']['inscribed' if arm=='scoped' else arm][n].get(k,data['base'][n][k])
        rows.append(dict(arm=arm,program=meta,visits=len(deck),seconds=time.process_time()-start,
                         median_ms=sorted(samples)[len(deck)//2],p95_ms=sorted(samples)[len(deck)*95//100]))
        print(arm,rows[-1]['seconds'],flush=True)
    return rows
if __name__=='__main__':
    dst=J/'cpu-Codex.json'
    if len(sys.argv)>1:dst.write_text(json.dumps(run(Path(sys.argv[1])),indent=1,sort_keys=True)+'\n')
    results=read(dst)
    assert [r['arm']for r in results]==['base105','scoped','scoped','base105']
    for r in results:
        assert r['program']==read(J/'interrupt-Codex.json')['programs'][r['arm']]
        assert r['visits']==1522 and 0<r['median_ms']<=r['p95_ms']

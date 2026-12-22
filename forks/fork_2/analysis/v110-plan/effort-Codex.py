"""Interleave both sources on all five product groups. Keep timings separate from actuator counts."""
from pathlib import Path
import runpy,lzma,json,sys,time,statistics
from multiprocessing import get_context
J=Path(__file__).resolve().parent
R=runpy.run_path(str(J/'revisions-Codex.py'))
load,api,pack,sha,read=[R[k]for k in ('load','api','pack','sha','read')]
def measure(i):
    pairs={}
    for arm in ('base109','bundle'):
        path=J.parent.parent/'agent_v109.py' if arm=='base109' else q/f'arms/{arm}.py'
        assert sha(path.read_bytes())==d['programs'][arm]['sha256']
        pairs[arm]=api('office')['FIX']['load'](str(path))
    out=[]
    for j,(n,k) in enumerate(R['order'](groups,i)):
        row={}
        for arm in list(pairs)[::(-1 if (i+j)%2 else 1)]:
            c=groups[n][k]
            visit=api(n)['visit']
            start=time.process_time_ns()
            t=visit(pairs[arm],c)
            row[arm]=time.process_time_ns()-start
            ref=d['delta'][arm][n].get(k,d['base'][n][k])
            assert sha(pack(json.loads(pack(t))))==ref['digest'],(n,k,arm)
        out.append([n,k,row['base109'],row['bundle']])
    return out
def stats(blob):
    results=json.loads(lzma.decompress(blob))
    samples={}
    for i,rows in enumerate(results):
        assert [(n,k)for n,k,b,t in rows]==R['order'](groups,i)
        for n,k,b,t in rows:
            x=d['base'][n][k]
            y=d['delta']['bundle'][n].get(k,x)
            for tag in ('all','more'if y['attempts']>x['attempts']else 'others',str(i)):
                samples.setdefault(tag,[]).append((b,t))
    out={}
    for tag,pairs in samples.items():
        delta=[(t-b)/1e6 for b,t in pairs]
        out[tag]=dict(n=len(pairs),ms_before=statistics.median(x/1e6 for x,y in pairs),
            ms_after=statistics.median(y/1e6 for x,y in pairs),median_delta_ms=statistics.median(delta),
            p95_delta_ms=sorted(delta)[int(.95*len(delta))])
    return dict(archive=sha(blob),cpu=out)
if __name__=='__main__':
    d=load(J/'combined-Codex.json.xz')
    groups=R['U']['groups']()
    assert groups==d['inputs']
    dst=J/'effort-Codex.json.xz'
    if len(sys.argv)>1:
        q=Path(sys.argv[1])
        with get_context('fork').Pool(3) as pool:
            blob=lzma.compress(pack(pool.map(measure,range(3))),preset=2)
        r=stats(blob)
        dst.write_bytes(blob)
        dst.with_suffix('').write_text(json.dumps(r,sort_keys=True,indent=1)+'\n')
    assert stats(dst.read_bytes())==read(dst.with_suffix(''))

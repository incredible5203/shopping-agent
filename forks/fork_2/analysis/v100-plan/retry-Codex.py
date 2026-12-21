"""Revisit an internal retry difference without normalizing away any seller action."""
from pathlib import Path
import runpy,lzma,json,time,sys
J=Path(__file__).resolve().parent
W=runpy.run_path(str(J/'contrast-Codex.py'))
H,D,pack,sha,read=[W[k]for k in ('H','D','pack','sha','read')]
def exercise(q):
    meta=read(q/'meta.json')
    path=q/meta['reply']['sha256']/'paper.xz'
    record=D['unpack'](path)if path.exists()else {}
    for k,item in D['unpack'](J/'retry-Codex.json.xz').items():
        record.setdefault(k,(None,item['before'],item['observed']))
    m,cs=H['get']('paper')
    samples={}
    for k,(c,b,t)in record.items():
        assert b['actions']==t['actions']and b['result']==t['result']and b['contacts']==t['contacts']
        assert dict(b,attempts=t['attempts'])==t
        assert c is None or c==json.loads(pack(cs[k]))
        sample=samples[k]=dict(before=b,observed=t,repeat=[])
        for arm in ('base99','reply','reply','base99'):
            file=q/f'arms/{arm}.py'
            assert sha(file.read_bytes())==meta[arm]['sha256']
            pair=H['load'](str(file))
            for i in range(5):
                started=time.monotonic()
                r=H['visit'](m,pair,cs[k])
                elapsed=round(time.monotonic()-started,6)
                assert dict(r,attempts=b['attempts'])==b
                sample['repeat'].append([arm,elapsed,len(r['attempts']),sha(pack(r))])
    raw=lzma.compress(pack(samples),preset=3)
    (J/'retry-Codex.json.xz').write_bytes(raw)
    result=dict(archive=sha(raw),programs={a:meta[a]for a in ('base99','reply')},visits={k:v['repeat']for k,v in samples.items()})
    (J/'retry-Codex.json').write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    print([(k,[r[2]for r in v['repeat']])for k,v in samples.items()])
if __name__=='__main__':exercise(Path(sys.argv[1]))

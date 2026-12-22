"""Expose speculative first edits and lost orders without changing the existing free-delivery oracle."""
from pathlib import Path
from collections import Counter
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
P=J.parent/'v104-plan'
X=runpy.run_path(str(J/'experiment-Codex.py'))
read,sha,pack,D=[X[k]for k in ('read','sha','pack','D')]
def measure(q):
    src=(P/'shipping-Codex.py').read_text()
    scope=dict(__file__=str(P/'shipping-Codex.py'))
    exec(compile(src[:src.index('    assert data[')]+'    return dict(cases=cases,rows=data)\n','shipping-controls','exec'),scope)
    t=q/'fees'
    (t/'arms').mkdir(parents=True,exist_ok=True)
    meta=read(q/'meta.json')
    names=['base106','fee','joint','combined']
    for n in names:(t/f'arms/{n}.py').write_bytes((q/f'arms/{n}.py').read_bytes())
    (t/'meta.json').write_bytes(pack({n:meta[n]for n in names}))
    d=scope['study'](t)
    prior=D['unpack'](P/'recheck-Codex.json.xz')
    assert d['cases']==prior['cases']and d['rows']['base106']==prior['rows']['renew']
    return lzma.compress(pack(d),preset=3)
def report(raw):
    d=json.loads(lzma.decompress(raw))
    out={}
    for arm,rows in d['rows'].items():
        groups=out[arm]={}
        for k,r in rows.items():
            c=d['cases'][k]
            b=d['rows']['base106'][k]
            stats=X['evaluate'](c,b,r)
            stats.update(omitted_buy=int(bool(b['result']['paid']and not r['result']['paid'])))
            for key in ('all',('held'if c['initial']else'empty')+'/'+k.split('/',2)[0]+'/'+c['proof']):
                groups.setdefault(key,Counter()).update(stats)
    return dict(archive=sha(raw),groups=out)
if __name__=='__main__':
    dst=J/'fees-Codex.json.xz'
    if len(sys.argv)>1:
        dst.write_bytes(measure(Path(sys.argv[1])))
        dst.with_suffix('').write_text(json.dumps(report(dst.read_bytes()),indent=1,sort_keys=True)+'\n')
    doc=report(dst.read_bytes())
    assert doc==read(dst.with_suffix(''))
    for a,g in doc['groups'].items():print(a,g['all'])

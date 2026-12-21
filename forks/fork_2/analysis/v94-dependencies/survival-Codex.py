"""Fresh product, declared-text, cart and equivalence observations versus the reconstructed v93 rows."""
from pathlib import Path
import json,lzma,sys,runpy
from multiprocessing import get_context
J=Path(__file__).resolve().parent
P=J.parent/'v90-plan'
T=runpy.run_path(str(J/'trials-Codex.py'))
A=runpy.run_path(str(P/'other-Codex.py'))
W=runpy.run_path(str(P/'change-wait-Codex.py'))
C=runpy.run_path(str(P/'cart-cross-Codex.py'))
s=T['build']('linked94')
pack,sha=A['pack'],A['sha']
def controls(file):
    archive=P/(file+'-Codex.json.xz')
    assert sha(archive.read_bytes())==json.loads(archive.with_suffix('').read_bytes())['archive']
    return A['unpack'](archive)
def observe(job):
    q,name=job
    if name=='cart':
        rows=C['run']((q,'linked94',s))
        return {name:rows}
    if name=='products':
        fn=W['generate']
        fn.__globals__['PIN']=sha(s.encode())
        return fn(q,q/'arms/linked94.py')
    fn=A['execute']
    fn.__globals__.update(arm='linked94',T=T)
    delta=fn((q,name))
    return {name:A['panel'](name)[1]|delta}
def compare(q):
    old=controls('other')
    reference={n:A['panel'](n)[1]|old[n]for n in A['names']}
    _,prev=W['baselines'](P)
    changes=controls('change-wait')
    assert not reference.keys()&prev.keys()
    reference.update({n:v|changes[n]for n,v in prev.items()})
    reference['cart']=controls('cart-cross')['wait']
    saved=A['unpack'](J.parent/'v93-plan/survival-Codex.json.xz')
    assert saved.keys()==reference.keys()
    reference={k:r|saved[k]for k,r in reference.items()}
    archive=q/'survival-Codex.json.xz'
    if q!=J:
        assert (q/'arms/linked94.py').read_text()==s
        with get_context('fork').Pool(3,maxtasksperchild=1)as pool:
            groups=pool.map(observe,[(q,n)for n in (*A['names'],'cart','products')],chunksize=1)
        data={k:v for m in groups for k,v in m.items()}
        assert data.keys()==reference.keys()
        delta={}
        for name,base in reference.items():
            rows=json.loads(pack(data[name]))
            assert rows.keys()==base.keys()
            delta[name]={k:r for k,r in rows.items()if r!=base[k]}
        archive.write_bytes(lzma.compress(pack(delta)))
    delta=A['unpack'](archive)
    assert delta.keys()==reference.keys()
    summary=dict(archive=sha(archive.read_bytes()),source=sha(s.encode()),panels={})
    for n,b in reference.items():
        rows=b|delta[n]
        fields=sorted({f for k,r in delta[n].items()for f in r if r[f]!=b[k][f]})
        print(n,len(b),len(delta[n]),fields,flush=True)
        summary['panels'][n]=dict(total=len(b),changed=len(delta[n]),fields=fields,previous=sha(pack(b)),current=sha(pack(rows)))
    dest=q/'survival-Codex.json'
    if q==J:assert json.loads(dest.read_bytes())==summary
    else:dest.write_text(json.dumps(summary,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':compare(Path(sys.argv[1]).resolve())

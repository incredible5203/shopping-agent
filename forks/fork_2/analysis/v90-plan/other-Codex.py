"""Measure the integrated trial on the previously adopted wording and cart boundary tests."""
from pathlib import Path
from collections import Counter
import json,lzma,runpy,sys,multiprocessing
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
A,B=[J.parent/f'v{i}-plan'for i in (88,89)]
P=runpy.run_path(str(B/'pairs-Codex.py'))
L=runpy.run_path(str(B/'closure-Codex.py'))
pack,sha=P['pack'],P['sha']
def unpack(path):return json.loads(lzma.decompress(path.read_bytes()))
arm='wait90'
names=('pairs','closure','transfer','protected')
def panel(name):
    if name=='pairs':
        return P['R']['contracts'](),unpack(A/'equivalence-Codex.json.xz')['terms88']|unpack(B/'pairs-Codex.json.xz')['joint89'],None
    if name=='closure':return L['cases'](),unpack(B/'closure-Codex.json.xz')['joint89'],L['H']
    u=runpy.run_path(str(A/f'{name}-Codex.py'))
    return u['cases'](),unpack(A/f'{name}-Codex.json.xz')['terms88']|unpack(B/f'{name}-joint-Codex.json.xz')['joint89'],u['R'if name=='transfer'else'g']
def execute(args):
    q,name=args
    path=q/f'arms/{arm}.py'
    assert path.read_text()==T['build'](arm)
    cs,prev,g=panel(name)
    if name=='pairs':
        fn=P['R']['execute']
        fn.__globals__.update(T=T,sample=lambda *args:True)
        fn((q,arm))
        rows=json.loads((q/f'equiv-{arm}.json').read_bytes())
    else:
        pair=g['FIX']['load'](str(path))
        rows=json.loads(pack({k:g['visit'](pair,c)for k,c in cs.items()}))
    assert rows.keys()==prev.keys()==cs.keys()
    return {k:x for k,x in rows.items()if x!=prev[k]}
def compare(q):
    f=q/'other-Codex.json.xz'
    if q!=J and len(sys.argv)==2:
        with multiprocessing.get_context('fork').Pool(3,maxtasksperchild=1)as pool:
            changes=pool.map(execute,[(q,n)for n in names])
        f.write_bytes(lzma.compress(pack(dict(zip(names,changes)))))
    changes=unpack(f)
    result=dict(program=T['meta'](T['build'](arm)),archive=sha(f.read_bytes()),panels={})
    for name in names:
        cs,prev,g=panel(name)
        rows=prev|changes[name]
        assert rows.keys()==prev.keys()==cs.keys()
        def errors(k,r):return g['errors'](cs[k],r)if name=='closure'else r['errors']
        totals=Counter()
        for k,r in rows.items():
            b=prev[k]
            x,y=errors(k,b),errors(k,r)
            assert set(y)<=set(x),(k,x,y)
            gain=bool(x)and not y
            for field in ('contacts','questions','local_inference','prompts','unavailable'):
                if field in r:assert r[field]==b[field],k
            key='resources' if name=='protected' else 'effort'
            assert all(v<=b[key][f]for f,v in r[key].items()if f!='declined'),k
            if not gain:
                assert all(r[f]==b[f]for f in r if f not in ('states','stages')),k
            totals.update(total=1,before=int(not x),after=int(not y),gained=int(gain),changed=int(r!=b))
        print(name,totals)
        result['panels'][name]=dict(totals=totals,inputs=sha(pack(cs)),sha256=sha(pack(rows)))
    dest=q/'other-Codex.json'
    if q==J:assert json.loads(dest.read_bytes())==result
    else:dest.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':compare(Path(sys.argv[1]).resolve())

"""Rescore unabridged earlier revision and equivalence visits with their original buyer contracts."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy,multiprocessing
J=Path(__file__).resolve().parent
A=J.parent
M=runpy.run_path(str(A/'v89-plan/revision-Codex.py'))
pack,sha=M['pack'],M['sha']
def read(p):return json.loads(p.read_bytes())
def load(p):return json.loads(lzma.decompress(p.read_bytes()))
def sample(args):
    q,name,n,orders=args
    path=q/f'arms/{name}.py'
    if n!='pairs':return n,M['sample'](path,n,orders)
    E=runpy.run_path(str(A/'v88-plan/equivalence-Codex.py'))
    fn=E['execute']
    fn.__globals__.update(T=dict(build=lambda label:path.read_text()),sample=lambda *_:True)
    fn((q,name))
    return n,read(q/f'equiv-{name}.json')
def evaluate(q,name):
    p=A/'v90-plan'
    v=A/'v103-build'
    old=read(v/'survival-Codex.json')
    assert sha((v/'survival-Codex.json.xz').read_bytes())==old['archive']
    base=load(v/'survival-Codex.json.xz')
    raw=load(p/'change-Codex.json.xz')
    diff=load(p/'change-wait-Codex.json.xz')
    prev=load(A/'v93-plan/survival-Codex.json.xz')
    meta=read(q/'meta.json')[name]
    assert sha((q/f'arms/{name}.py').read_bytes())==meta['sha256']
    panels=('continuation','lighting','fresh','museum','pairs')
    # The fixture iterates the original item map when preparing linked goods.
    # A sorted archive is suitable for checking equality but loses that insertion order.
    specs=runpy.run_path(str(p/'change-Codex.py'))['contracts']()
    assert json.loads(pack(specs))==raw['cases']
    with multiprocessing.Pool(3) as pool:
        trials=dict(pool.map(sample,[(q,name,n,specs.get(n))for n in panels]))
    deltas,groups={},{}
    for n,t in trials.items():
        if n=='pairs':
            b=load(A/'v88-plan/equivalence-Codex.json.xz')['terms88']|load(A/'v89-plan/pairs-Codex.json.xz')['joint89']|load(p/'other-Codex.json.xz')[n]|prev[n]
        else:b=raw['rows']['v89'][n]|diff[n]|prev[n]
        b.update(base[n])
        assert t.keys()==b.keys() and sha(pack(b))==old['panels'][n]['current']
        stats=Counter()
        deltas[n]={k:y for k,y in t.items()if y!=b[k]}
        for k,x in b.items():
            y=t[k]
            def errors(z):
                return set(z['errors'] if n=='pairs'else M['R']['R']['errors'](raw['cases'][n][k],z))
            left,right=errors(x),errors(y)
            assert right<=left and x['contacts']==y['contacts'],(n,k,left,right)
            if not left:assert x['result']==y['result'],(n,k)
            for field in ('cost','models','steps','reads','edits','requests','contacts'):
                assert y['effort'].get(field,0)<=x['effort'].get(field,0),(n,k,field)
            stats.update(total=1,correct=not right,previous=not left,gained=bool(left and not right),lost=bool(right and not left),
                         new=bool(right-left),changed=x!=y,result=x['result']!=y['result'])
        groups[n]=dict(stats=stats,control=sha(pack(b)),observed=sha(pack(t)))
        print(n,stats,flush=True)
    data=lzma.compress(pack(deltas),preset=3)
    report=dict(program=meta,panels=groups,archive=sha(data))
    return report,data
if __name__=='__main__':
    q=Path(sys.argv[1])
    final=q.name=='phase3'
    report,data=evaluate(q,'renew' if final else 'solid')
    target=J/('products-Codex.json'if final else'legacy-Codex.json')
    delta=target.with_suffix('.json.xz')
    if '--capture'in sys.argv:
        delta.write_bytes(data)
        target.write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
    assert read(target)==report and delta.read_bytes()==data

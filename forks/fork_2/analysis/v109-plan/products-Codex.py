"""Rescore every legacy product history and reconcile changes against the quantity experiment."""
from pathlib import Path
import runpy,lzma,sys,json
J=Path(__file__).resolve().parent
A=J.parent
from types import ModuleType
path=A/'v107-plan/legacy-Codex.py'
module=ModuleType('v109_earlier_products')
sys.modules[module.__name__]=module
V=vars(module)
V['__file__']=str(path)
exec(compile(path.read_text(),str(path),'exec'),V)
read,sha,pack=[V[k]for k in ('read','sha','pack')]
def score(t,raw):
    n=t['arm']
    doc=t['report']
    baseline=read(J/'legacy-ready-Codex.json')
    assert sha(raw)==doc['archive']
    rows=json.loads(lzma.decompress(raw))
    changes=json.loads(lzma.decompress((J/'quantity-Codex.json.xz').read_bytes()))['results']['pairs']
    assert set(k for k,r in rows.items()if r)=={'pairs'}
    expected={k:r['arms']['ready-numbers'] for k,r in changes.items()if r['arms']['ready']!=r['arms']['ready-numbers']}
    prior={}
    for file,key in [('v88-plan/equivalence','terms88'),('v89-plan/pairs','joint89'),('v90-plan/other','pairs'),('v93-plan/survival','pairs'),('v106-build/survival','pairs')]:
        prior.update(V['load'](A/(file+'-Codex.json.xz'))[key])
    assert sha(pack(prior))==baseline['panels']['pairs']['observed']
    assert expected.keys()<=rows['pairs'].keys()and len(expected)==240
    other=set(rows['pairs'])-expected.keys()
    assert len(other)==280
    for k in other:
        r=rows['pairs'][k]
        assert k.startswith('spoken/') and r!=prior[k]and dict(r,states=prior[k]['states'])==prior[k]
    for k,x in expected.items():
        t=rows['pairs'][k]
        assert not t['errors']and all(t[v]==x[v]for v in ('result','contacts','effort'))
    for key,r in doc['panels'].items():
        old=baseline['panels'][key]
        assert r['control']==old['observed']
        if key!='pairs':assert r==old
        else:
            assert r['stats']['correct']==old['stats']['correct']+240
            assert r['stats']['gained']==240 and r['stats']['new']==r['stats']['lost']==0
    print(n,doc['panels']['pairs']['stats'])
if __name__=='__main__':
    dst=J/'products-Codex.json'
    if len(sys.argv)>1:
        root=Path(sys.argv[1])
        rows=read(dst) if '--extend'in sys.argv else {}
        for arm in (('scale','words') if '--extend'in sys.argv else ('complete','numbers','scale','words')):
            result,raw=V['evaluate'](root,arm)
            rows[arm]=dict(arm=arm,program=read(root/'meta.json')[arm],report=result)
            score(rows[arm],raw)
            (J/f'products-{arm}-Codex.json.xz').write_bytes(raw)
        dst.write_text(json.dumps(rows,sort_keys=True,indent=1)+'\n')
    doc=read(dst)
    for n,r in doc.items():score(r,(J/f'products-{n}-Codex.json.xz').read_bytes())
    for n,r in doc.items():
        assert r['report']['program']==r['program']
        assert r['report']==dict(doc['complete']['report'],program=r['program'])

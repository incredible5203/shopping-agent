"""Compare every changed product state history against a fresh frozen visit and the full quantity sweep."""
from pathlib import Path
from collections import Counter
import runpy,lzma,json,sys
K=Path(__file__).resolve().parent
R=runpy.run_path(str(K.parent/'v88-plan/equivalence-Codex.py'))
E=runpy.run_path(str(K/'panels-Codex.py'))
pack,sha=R['pack'],R['sha']
def main(q,out):
    inputs=R['contracts']()
    old=json.loads((K.parent/'v118-build/products-Codex.json').read_bytes())['panels']['pairs']
    before={}
    for path,index in [('v88-plan/equivalence','terms88'),('v89-plan/pairs','joint89'),('v90-plan/other','pairs'),
                       ('v93-plan/survival','pairs'),('v110-build/survival','pairs'),('v118-build/products','pairs')]:
        before.update(json.loads(lzma.open(K.parent/(path+'-Codex.json.xz')).read())[index])
    assert sha(pack(before))==old['observed']
    after=before|E['raw'](q/'products-Codex.json.xz')['pairs']
    assert sha(pack(after))==json.loads((q/'products-Codex.json').read_bytes())['panels']['pairs']['observed']
    keys=sorted(k for k in before if before[k]!=after[k])
    assert len(keys)==96
    rows={};fields=Counter()
    for arm,expect in [('base',before),('selected',after)]:
        path=q/f'arms/{arm}.py'
        assert sha(path.read_bytes())==json.loads((q/'meta.json').read_bytes())[arm]['sha256']
        pair=R['R']['FIX']['load'](str(path))
        for k in keys:
            v=json.loads(pack(R['R']['visit'](pair,inputs[k])))
            assert sha(pack(v['states']))==expect[k]['states']
            assert sha(pack(v['actions']))==expect[k]['actions']
            assert sha(pack(v['attempts']))==expect[k]['proposals']
            assert sha(pack(v['local_inference']))==expect[k]['prompts']
            assert v['result']==expect[k]['result']and v['effort']==expect[k]['effort']
            rows.setdefault(k,{})[arm]=v
    for k,d in rows.items():
        a,b=d['base'],d['selected']
        assert dict(a,states=b['states'])==b
        assert len(a['states'])==len(b['states'])
        for x,y in zip(a['states'],b['states']):
            fields.update((key,repr(x.get(key)),repr(y.get(key)))for key in set(x)|set(y)if x.get(key)!=y.get(key))
    print(fields,flush=True)
    E['save'](out,'states',dict(rows=rows),dict(changes=[[*k,v]for k,v in sorted(fields.items())]))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))

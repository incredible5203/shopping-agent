"""Cross the four compact payment/edit variants with each earlier dialogue contract."""
from pathlib import Path
from hashlib import sha256
from multiprocessing import get_context
from collections import Counter
import json,lzma,sys,runpy
J=Path(__file__).parent
C=runpy.run_path(str(J/'customers-Codex.py'))
A=C['A']
def run(job):return A['run_arm'](job)
def main(evidence,programs,out):
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
    out.mkdir(exist_ok=True,parents=True)
    names=('slim','pay','edit','together')
    assert all((programs/f'{b}.py').read_text()==C['T']['patch']((programs/f'{a}.py').read_text())for a,b in (('slim','pay'),('edit','together')))
    results=dict(programs={a:sha256((programs/f'{a}.py').read_bytes()).hexdigest()for a in names},suites={})
    changed={}
    for suite in ('dialogue','weaving','fresh','numbers'):
        source=evidence/(suite+'-Codex.json.xz')
        raw=source.read_bytes()
        assert sha256(raw).hexdigest()==json.loads((evidence/(suite+'-Codex.json')).read_bytes())['archive']
        data=json.loads(lzma.decompress(raw))
        # Restore the original order of requested lines. Canonical archives sort mapping
        # keys while run_cart deliberately follows the buyer's insertion order.
        if suite=='dialogue':specs=C['H']['fixture']()
        elif suite=='weaving':specs=A['make_specs']()
        else:
            fresh=runpy.run_path(str(J/'delivery-shop-Codex.py'))['make'](A)
            if suite=='fresh':specs=fresh
            else:
                specs={}
                for k,s in fresh.items():
                    if '/mixed/' not in k:continue
                    specs['words/'+k]=s
                    specs['digits/'+k]=dict(s,request=s['request'].replace('six rivets','6 rivets'))
        assert json.loads(json.dumps(specs))==data['specs']
        jobs=[(a,programs/f'{a}.py',specs)for a in names]
        with get_context('fork').Pool(4)as pool:arms=dict(zip(names,pool.map(run,jobs),strict=True))
        before=data['rows']['base']
        result=results['suites'][suite]={}
        for a,v in arms.items():
            v=json.loads(json.dumps(v))
            ref=data['rows']['joint' if a in ('pay','together') else 'base']
            diff={k:r for k,r in v.items()if r!=ref[k]}
            if diff:changed[suite+'-'+a]=diff
            c=A['comparison'](before,v,specs)
            d=A['comparison'](ref,v,specs)
            actual=Counter()
            for k,row in v.items():
                actual.update(row['resources'])
                actual['passes']+=int(not row['errors'])
                actual['forbidden']+=int('unauthorized charge'in row['errors'])
                actual['wrong_edits']+=int('unauthorized edit'in row['errors'])
                actual['valid_orders']+=int(row['end']=='buy' and not row['errors'])
            result[a]=dict(total=len(v),totals=actual,changed_from_reference=len(diff),versus_base=c,versus_paired=d)
            print(suite,a,actual['passes'],len(diff),{k:t['count']for k,t in c.items()},flush=True)
    packed=lzma.compress(json.dumps(changed,sort_keys=True,separators=(',',':')).encode())
    results['archive']=sha256(packed).hexdigest()
    (out/'cross-payment-Codex.json.xz').write_bytes(packed)
    (out/'cross-payment-Codex.json').write_text(json.dumps(results,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))

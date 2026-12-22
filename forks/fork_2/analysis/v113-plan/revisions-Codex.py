"""Independent arm versus frozen v112. Compare complete per-visit observations, including successful controls."""
from pathlib import Path
from collections import Counter
import runpy,sys,json,lzma
K=Path(__file__).resolve().parent
R=runpy.run_path(str(K.parent/'v111-plan/revisions-Codex.py'))
load,sha,pack=[R[k]for k in ('load','sha','pack')]
def run(q,out,arm):
    path=q/f'arms/{arm}.py'
    meta=json.loads((q/'meta.json').read_bytes())[arm]
    assert sha(path.read_bytes())==meta['sha256']
    prior=load(K.parent/'v112-build/combined-Codex.json.xz')
    groups=R['U']['groups']()
    assert groups==prior['inputs']
    changes={};by={};stats=Counter()
    pair=R['api']('office')['FIX']['load'](str(path))
    for n,k in R['order'](groups,1):
        case=groups[n][k]
        old=prior['delta']['selected'][n].get(k,prior['base'][n][k])
        obs=json.loads(pack(R['api'](n)['visit'](pair,case)))
        new=R['profile'](n,case,obs)
        if old!=new:changes.setdefault(n,{})[k]=new
        a,b=old['errors'],new['errors']
        counts=Counter(n=1,correct=int(not b),gained=int(a and not b or 0),lost=int(not a and bool(b)),
            charge=int('unauthorized payment'in b),miss=int('missed order'in b),changed=int(old!=new),
            new_charge=int('unauthorized payment'in b and 'unauthorized payment'not in a),
            extra_actions=int(len(new['actions'])>len(old['actions'])),new_contacts=int(old['contacts']!=new['contacts']))
        stats.update(counts)
        by.setdefault(n+'/'+k.split('/')[0],Counter()).update(counts)
    data=lzma.compress(pack(changes),preset=3)
    p=out/f'{arm}-revisions-Codex.json'
    p.with_suffix('.json.xz').write_bytes(data)
    p.write_text(json.dumps(dict(program=meta,archive=sha(data),stats=stats,by=by),sort_keys=True,indent=1)+'\n')
    print(arm,stats,flush=True)
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])

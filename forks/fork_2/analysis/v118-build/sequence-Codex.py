"""Preserve original order for exact replay. Reverse requested lines independently and compare physical effects."""
from pathlib import Path
from collections import Counter
import json,sys,runpy
K=Path(__file__).resolve().relative_to(Path.cwd()).parent
U=runpy.run_path(str(K/'focus-Codex.py'))
R=U['R']
def check(source):
    api,g=R['E']['aqua'](runpy.run_path(str(U['P']/'late-Codex.py'))['cases'])
    frozen=U['original']('late',U['D'])
    assert g==frozen['inputs']
    paths=dict(base=K.parents[1]/'agent_v117.py',selected=source)
    assert U['sha'](source.read_bytes())==U['I']['PIN']
    rows={};totals={}
    for arm,path in paths.items():
        pair=api['FIX']['load'](str(path))
        observed={}
        counts=Counter()
        for key,c in g.items():
            if c['shape']!='linked':continue
            reverse=dict(c,targets=dict(reversed(list(c['targets'].items()))))
            assert list(reverse['targets'])!=list(c['targets'])
            actual=json.loads(U['pack'](api['visit'](pair,reverse)))
            ref=frozen['rows'][arm]['foil/'+key]['visit']
            assert actual['effort']==ref['effort'] and actual['contacts']==ref['contacts']
            a,r=actual['result'].copy(),ref['result'].copy()
            changed=a['accepted']!=r['accepted']
            for field in ('writes','accepted'):
                assert sorted(map(U['pack'],a.pop(field)))==sorted(map(U['pack'],r.pop(field)))
            assert a==r and a['end'],key
            observed[key]=actual
            counts.update(n=1,different_sequence=int(changed),orders=int(bool(a['charge'])),edits=len(actual['result']['accepted']))
        totals[arm]=counts
        rows[arm]=U['sha'](U['pack'](observed))
    return dict(observations=rows,totals=totals)
if __name__=='__main__':
    data=check(Path(sys.argv[1]))
    p=K/'sequence-Codex.json'
    if '--capture'in sys.argv:p.write_text(json.dumps(data,sort_keys=True,indent=1)+'\n')
    assert data==json.loads(p.read_bytes())
    print(data['totals'])

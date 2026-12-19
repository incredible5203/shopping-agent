"""Audit permission and receipt boundaries separately from ordinary order outcomes."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial23 import *
import terms23,replace23

def run(arm):
    code=variant(arm)
    permissions=terms23.permissions(code)
    stress=replace23.stress(code)
    for lane in replace23.LANES:
        same,hidden,visible=(stress[lane+'/'+k] for k in ('normal','hidden-mutation','both'))
        assert {k:v for k,v in same.items() if k not in ('bill','cart','result')}=={
            k:v for k,v in hidden.items() if k not in ('bill','cart','result')}
        if arm!='v22':
            assert same['result']=='correct' and hidden['result']=='wrong'
            assert visible['terminal']!=['pay']
    assert len(permissions)==45
    if arm!='v22':
        for k,r in permissions.items():
            assert bool(r['attempt'] and r['attempt'][0]['called'])==k.endswith('/valid')
            if not k.endswith('/valid'):assert not any(v['called'] for v in r['attempt']),k
    return normalize(dict(permissions=permissions,stress=stress))

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    for arm in sys.argv[1:]:
        if arm=='--record':continue
        output=run(arm)
        check('data/'+arm+'/extended.json.xz',output,'--record' in sys.argv)
        print(arm,Counter(v['result'] for v in output['stress'].values()),len(output['permissions']),flush=True)

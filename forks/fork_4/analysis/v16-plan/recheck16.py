"""Reapply stable panels to the same pinned candidate in separate Python processes."""
import json
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy16 import v, ARM, PIN
sys.path.insert(0,str(v.HERE.parent/'v13-plan'))
import anatomy13


def run(test, paid):
    assert v.c.info(v.variant(ARM))['sha256']==PIN
    with patch.multiple(anatomy13,ARM=ARM,PIN=PIN,v=v):
        import carried
        if test=='prior':
            p=runpy.run_path(str(carried.previous/'legacy.py'))['probes']
            with patch.object(p,'v',v):
                return p.run(['PV','AV','PAV','E',ARM])
        if test=='intersections':
            import intersections
            with patch.object(intersections.p,'v',v):
                return intersections.run(['PV','AV','PAV','E',ARM])
        if test=='timing':
            source=(carried.previous/'timing.py').read_text().replace('v11','v15').replace('from anatomy12','from anatomy16')
            source=source.replace("v.c.FORK/'agent_v15.py'","v.write('base')")
            api=dict(__file__=str(carried.previous/'timing.py'),__name__='v16_timing')
            exec(compile(source,'timing.py','exec'),api)
            return api['run']()
        if test=='interface':
            import interface13 as obs
            result=dict(interface=obs.contract(),arms={})
            for arm in ('base',ARM):
                path=v.write(arm)
                rows=obs.matrix(path)
                result['arms'][arm]=dict(**v.c.info(path.read_text()),digest=obs.d.digest(list(rows.values())),
                   n=len(rows),historical=obs.recorded(path,paid))
            return result
        if test=='authority':
            import authority as au
            result={}
            for arm in ('base',ARM):
                path=v.write(arm)
                a=au.f.load(path)
                rows=au.money(a)
                if arm=='base':
                    baseline=rows
                deltas=[]
                for key,r in rows.items():
                    b=baseline[key]
                    if r!=b:
                        assert r['before']==b['before']
                        deltas.append(dict(key=key,old=b['paid'],new=r['paid'],requests=r['requests']-b['requests']))
                result[arm]=dict(**v.c.info(path.read_text()),gaps=au.gaps(a),n=len(rows),
                                 digest=au.d.digest(list(rows.values())),changes=deltas)
            return result
        return carried.run(test,paid)


if __name__=='__main__':
    print(json.dumps(run(sys.argv[1],Path(sys.argv[2]).resolve()),sort_keys=True,indent=2))

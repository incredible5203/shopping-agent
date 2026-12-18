"""Reapply existing dispatch, billing, history, price, stock and timing comparisons."""
import json
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy13 import ARM,PIN,v
previous=v.HERE.parent/'v12-plan'
sys.path.insert(0,str(previous))


def run(test,paid):
    assert v.c.info(v.variant(ARM))['sha256']==PIN
    if test in ('prior','replay'):
        api=runpy.run_path(str(previous/'legacy.py'))
        if test=='prior':
            p=api['probes']
            with patch.object(p,'v',v):
                return p.run(['CNQ','EL','VM',ARM])
        method=api['repeat']
        with patch.dict(method.__globals__,ARM=ARM,PIN=PIN,v=v):
            return method()
    if test=='timing':
        source=(previous/'timing.py').read_text().replace('v11','v12').replace('from anatomy12','from anatomy13')
        api=dict(__file__=str(previous/'timing.py'),__name__='v13_timing')
        exec(compile(source,'timing.py','exec'),api)
        return api['run']()
    if test=='reach':
        method=runpy.run_path(str(previous/'reach.py'))['audit']
        with patch.dict(method.__globals__,v=v):
            return method(v.write(ARM),paid)
    assert test in ('supply','reversal')
    method=runpy.run_path(str(previous/(test+'.py')))['run']
    with patch.dict(method.__globals__,v=v,ARM=ARM):
        return method(paid)


if __name__=='__main__':
    print(json.dumps(run(sys.argv[1],Path(sys.argv[2]).resolve() if len(sys.argv)>2 else None),
                     sort_keys=True,indent=2))

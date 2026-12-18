"""Separate identical wire histories from changed internal accessor calls."""
from pathlib import Path
import sys,json,runpy
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate22 as v

def run(name,paid):
    api=runpy.run_path(str(v.HERE.parent/'v7-plan/prefixes.py'))
    h,legacy=api['history'],api['old']
    path=v.write(name)
    before=v.c.read(v.HERE.parent/'v6-build/out/distribution.json')['history']
    with patch.object(legacy,'write',lambda d,key:path),patch.dict(legacy.DEPTH,{'F':legacy.DEPTH['L']}):
        now=h.run(paid,v.LAB,['F7'])['F7']
    assert all(now[k]==value for k,value in before.items() if k not in ('sha256','reach'))
    diff={k:[a,now['reach'].get(k)] for k,a in before['reach'].items() if now['reach'].get(k)!=a}
    return dict(variant=name,sha256=now['sha256'],counts=diff,unchanged_history=now['digest'],
                exact=now['exact'],credited=now['credited'])

if __name__=='__main__':print(json.dumps(run(sys.argv[1],Path(sys.argv[2]).resolve()),sort_keys=True,indent=2))

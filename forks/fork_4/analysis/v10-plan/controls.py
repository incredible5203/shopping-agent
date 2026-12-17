"""Run retained panels, replay boundaries and static checks against the disposable v10 file."""
import json
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate10 as v
sys.path.insert(0,str(v.HERE.parent/'v9-plan'))
import preserve9 as previous

def run(arm,task,paid):
    path=v.write(arm)
    info=v.c.info(path.read_text())
    if task=='scan':
        api=runpy.run_path(str(v.HERE.parent/'v9-plan/scan.py'))
        with patch.dict(api['run'].__globals__,v=v):
            result=api['run'](arm)
        assert result['ok'] and result['artifact_sha256']==info['sha256']
        (v.LAB/(arm+'-scan.json')).write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
        return
    with patch.object(previous,'v',v):
        previous.run(arm,task,paid)
    assert v.c.info(path.read_text())==info

if __name__=='__main__':
    run(sys.argv[1],sys.argv[2],Path(sys.argv[3]).resolve() if len(sys.argv)>3 else None)

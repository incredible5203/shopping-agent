"""Reuse the unchanged v12 controls and the retained matrix loader."""
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate22 as v
prior=v.HERE.parent/'v12-plan'
sys.path.insert(0,str(prior))


def run(arm,task,paid):
    if task=='trace':
        # The old trace driver interprets W as its v9 simple_view experiment.
        # Use a neutral name and require exact equality of every original trace.
        test=runpy.run_path(str(prior/'controls.py'))['run']
        write=v.write
        label='trace-'+v.c.info(v.variant(arm))['sha256']
        with patch.dict(test.__globals__,v=v),patch.object(v,'write',lambda key:write(arm if key==label else key)):
            test(label,task,paid)
        import json
        report=(v.LAB/label/'source/source/trace.json').read_bytes()
        data=json.loads(report)
        assert not data['result']['extra_reader_counts'] and data['sha256']==v.c.info(v.variant(arm))['sha256']
        target=v.LAB/arm/'source/source/trace.json'
        target.parent.mkdir(exist_ok=True,parents=True)
        target.write_bytes(report)
    elif task=='matrix':
        import matrix12
        with patch.object(matrix12.controls,'v',v),patch.object(runpy,'run_path',matrix12.load):
            matrix12.controls.run(arm,task,paid)
    else:
        test=runpy.run_path(str(prior/'controls.py'))['run']
        with patch.dict(test.__globals__,v=v):
            test(arm,task,paid)


if __name__=='__main__':
    run(sys.argv[1],sys.argv[2],Path(sys.argv[3]).resolve() if len(sys.argv)>3 else None)

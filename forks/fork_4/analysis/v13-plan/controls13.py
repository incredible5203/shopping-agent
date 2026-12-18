"""Use the unmodified earlier tests with a v13 file under the disposable lab."""
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate13 as v
prior=v.HERE.parent/'v12-plan'
sys.path.insert(0,str(prior))


def run(arm,task,paid):
    if task=='matrix':
        import matrix12
        with patch.object(matrix12.controls,'v',v),patch.object(runpy,'run_path',matrix12.load):
            matrix12.controls.run(arm,task,paid)
    else:
        test=runpy.run_path(str(prior/'controls.py'))['run']
        with patch.dict(test.__globals__,v=v):
            test(arm,task,paid)


if __name__=='__main__':
    run(sys.argv[1],sys.argv[2],Path(sys.argv[3]).resolve() if len(sys.argv)>3 else None)

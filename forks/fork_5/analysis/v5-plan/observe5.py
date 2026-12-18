"""Read-only pins, whole-program dependencies and retrospective action indicators."""
import json, sys, subprocess
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'v4-plan')]
import observe4 as earlier
from observe4 import o
from observe4 import FORK,ROOT,encode,sha
BUILD='6202a7bd5a2733ea32cb86e6c119d5d99eb710b7'
FREEZE='fc7e777e808e1b0dd4200a24e8e4cc474f3b9c34'
SHA='165d7baed5da53d2a1d6aa52505abf5404c690a675d65f081f6edd473fe8fce2'
SOURCE=(FORK/'agent_v4.py').read_bytes()

def read(name):
    return json.loads((HERE/name).read_bytes())

def pin():
    assert len(SOURCE)==817058 and sha(SOURCE)==SHA
    record=read('../../agent_v4.json')
    assert record['build_commit']==BUILD and record['artifact']['sha256']==SHA and record['gates']['ok']
    for name in ('agent_v4.py','agent.py','dist/agent.py','agent_v4.json','analysis/v4/checks.json','analysis/v4/raw.json'):
        path=FORK/name
        data=path.read_bytes()
        assert not path.is_symlink() and (name.endswith('.json') or data==SOURCE)
        rev=FREEZE if name.startswith('agent_v4') else BUILD
        assert subprocess.check_output(['git','show',rev+':'+str(path.relative_to(ROOT))],cwd=ROOT)==data
    return dict(build=BUILD,freeze=FREEZE,bytes=len(SOURCE),sha256=SHA)

def dependencies():
    with patch.object(o,'SOURCE',SOURCE),patch.object(o,'pin',pin):
        return o.dependencies()

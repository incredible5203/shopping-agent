"""Read-only pins, whole-program dependencies and retrospective action indicators."""
import json, sys, subprocess
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'v5-plan')]
import observe5 as earlier
from observe5 import o
from observe5 import FORK,ROOT,encode,sha
BUILD='d66f521a97c90edaada6ce50bf31035fa23a8954'
FREEZE='183bc0bf73ee13d7aaae581cd7f32befa2720031'
SHA='2db9f1e14fa37b78d51eff21e834889f2232fd70769132fb1fc317b9bce199e7'
SOURCE=(FORK/'agent_v7.py').read_bytes()

def read(name):
    return json.loads((HERE/name).read_bytes())

def pin():
    assert len(SOURCE)==842685 and sha(SOURCE)==SHA
    record=read('../../agent_v7.json')
    assert record['build_commit']==BUILD and record['artifact']['sha256']==SHA and record['gates']['ok']
    for name in ('agent_v7.py','agent.py','dist/agent.py','agent_v7.json','analysis/v7/additional.json','analysis/v7/checks.json','analysis/v7/panel.json','analysis/v7/preserved.json','analysis/v7/audit.json'):
        path=FORK/name
        data=path.read_bytes()
        assert not path.is_symlink() and (name.endswith('.json') or data==SOURCE)
        rev=FREEZE if name.startswith('agent_v7') else BUILD
        assert subprocess.check_output(['git','show',rev+':'+str(path.relative_to(ROOT))],cwd=ROOT)==data
    return dict(build=BUILD,freeze=FREEZE,bytes=len(SOURCE),sha256=SHA)

def dependencies():
    with patch.object(o,'SOURCE',SOURCE),patch.object(o,'pin',pin):
        return o.dependencies()

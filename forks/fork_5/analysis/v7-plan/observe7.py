"""Read-only pins, whole-program dependencies and retrospective action indicators."""
import json, sys, subprocess
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'v5-plan')]
import observe5 as earlier
from observe5 import o
from observe5 import FORK,ROOT,encode,sha
BUILD='a4253b7130dc7fef1e64c98ec44afe2cf51858c3'
FREEZE='7150854686c5200c8691588e312b4c1218a8aefa'
SHA='575bbf8472335a2af0293a102944f2a4d66488eb178ec1a3db1d7ff7a87e11f1'
SOURCE=(FORK/'agent_v6.py').read_bytes()

def read(name):
    return json.loads((HERE/name).read_bytes())

def pin():
    assert len(SOURCE)==832294 and sha(SOURCE)==SHA
    record=read('../../agent_v6.json')
    assert record['build_commit']==BUILD and record['artifact']['sha256']==SHA and record['gates']['ok']
    for name in ('agent_v6.py','agent.py','dist/agent.py','agent_v6.json','analysis/v6/checks.json','analysis/v6/panel.json','analysis/v6/preserved.json','analysis/v6/audit.json'):
        path=FORK/name
        data=path.read_bytes()
        assert not path.is_symlink() and (name.endswith('.json') or data==SOURCE)
        rev=FREEZE if name.startswith('agent_v6') else BUILD
        assert subprocess.check_output(['git','show',rev+':'+str(path.relative_to(ROOT))],cwd=ROOT)==data
    return dict(build=BUILD,freeze=FREEZE,bytes=len(SOURCE),sha256=SHA)

def dependencies():
    with patch.object(o,'SOURCE',SOURCE),patch.object(o,'pin',pin):
        return o.dependencies()

"""Read-only pins, whole-program dependencies and retrospective action indicators."""
import json, sys, subprocess
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'v5-plan')]
import observe5 as earlier
from observe5 import o
from observe5 import FORK,ROOT,encode,sha
BUILD='e06a49a4c5a6b610617bcf89f940683a4f4c9988'
FREEZE='affe745c606b7edd88b121c19c3b5df689879a2b'
SHA='b0ec388ab84ecdeeb64386d80e57acf8da4c7717783bd5697dc2c95c91615b5d'
SOURCE=(FORK/'agent_v5.py').read_bytes()

def read(name):
    return json.loads((HERE/name).read_bytes())

def pin():
    assert len(SOURCE)==821091 and sha(SOURCE)==SHA
    record=read('../../agent_v5.json')
    assert record['build_commit']==BUILD and record['artifact']['sha256']==SHA and record['gates']['ok']
    for name in ('agent_v5.py','agent.py','dist/agent.py','agent_v5.json','analysis/v5/checks.json','analysis/v5/raw.json'):
        path=FORK/name
        data=path.read_bytes()
        assert not path.is_symlink() and (name.endswith('.json') or data==SOURCE)
        rev=FREEZE if name.startswith('agent_v5') else BUILD
        assert subprocess.check_output(['git','show',rev+':'+str(path.relative_to(ROOT))],cwd=ROOT)==data
    return dict(build=BUILD,freeze=FREEZE,bytes=len(SOURCE),sha256=SHA)

def dependencies():
    with patch.object(o,'SOURCE',SOURCE),patch.object(o,'pin',pin):
        return o.dependencies()

"""Pin working copies, immutable v8 bytes, decision inputs and last known evidence."""
import json,sys,subprocess
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'v8-plan'))
import observe8 as predecessor
from observe8 import FORK,ROOT,encode,sha
BUILD='fcb2d0b1ebec0bdb2ffa6782bd31d6b9bd6963b9'
FREEZE='5ffd0a09c65b92e11e793eebc2273bc6d4f7f299'
SHA='a606f7568c9fac7fa21a077067a3531e44aaa109a16533c462b034038acd161e'
SOURCE=(FORK/'agent_v8.py').read_bytes()

def read(name):return json.loads((HERE/name).read_bytes())
def pin():
    assert len(SOURCE)==848776 and sha(SOURCE)==SHA
    record=read('../../agent_v8.json')
    assert record['build_commit']==BUILD and record['artifact']['sha256']==SHA and record['gates']['ok']
    for name in ('agent_v8.py','agent.py','dist/agent.py','agent_v8.json','analysis/v8/checks.json','analysis/v8/additional.json',
                 'analysis/v8/panel.json','analysis/v8/preserved.json','analysis/v8/audit.json','analysis/v8/gates.json'):
        path=FORK/name
        data=path.read_bytes()
        assert not path.is_symlink() and (name.endswith('.json') or data==SOURCE)
        rev=FREEZE if name.startswith('agent_v8') else BUILD
        assert subprocess.check_output(['git','show',rev+':'+str(path.relative_to(ROOT))],cwd=ROOT)==data
    return dict(build=BUILD,freeze=FREEZE,bytes=len(SOURCE),sha256=SHA)
def dependencies():
    with patch.object(predecessor.o,'SOURCE',SOURCE),patch.object(predecessor.o,'pin',pin):
        return predecessor.o.dependencies()

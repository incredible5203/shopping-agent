"""Pin v9 inputs and reproduce the whole-source dependency inventory."""
import sys,json,subprocess
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'v9'),str(HERE.parent/'v9-plan')]
import observe9 as old
from observe9 import FORK,ROOT,encode,sha
BUILD='5b7937aaa2f98c709e53c17d155bb7fbfdbcf513'
FREEZE='99ea234ef238fe4dfa5dc696a92f34415a6b856f'
SHA='0d517997b66e372b8e01c858816b23aa5a2b58791c8d0a88f9077befcf08c654'
SOURCE=(FORK/'agent_v9.py').read_bytes()

def read(name):return json.loads((HERE/name).read_bytes())
def pin():
    assert len(SOURCE)==849561 and sha(SOURCE)==SHA
    record=read('../../agent_v9.json')
    assert record['build_commit']==BUILD and record['artifact']['sha256']==SHA and record['gates']['ok']
    for name in ('agent_v9.py','agent.py','dist/agent.py','agent_v9.json','analysis/v9/checks.json','analysis/v9/additional.json',
                 'analysis/v9/panel.json','analysis/v9/preserved.json','analysis/v9/restored.json','analysis/v9/audit.json','analysis/v9/gates.json'):
        path=FORK/name
        data=path.read_bytes()
        assert not path.is_symlink() and (name.endswith('.json') or data==SOURCE)
        rev=FREEZE if name.startswith('agent_v9') else BUILD
        assert subprocess.check_output(['git','show',rev+':'+str(path.relative_to(ROOT))],cwd=ROOT)==data
    return dict(build=BUILD,freeze=FREEZE,bytes=len(SOURCE),sha256=SHA)
def dependencies():
    with patch.object(old.predecessor.o,'SOURCE',SOURCE),patch.object(old.predecessor.o,'pin',pin):
        return old.predecessor.o.dependencies()

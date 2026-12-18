"""Load only frozen fork bytes and the local, scripted stores."""
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'v11'))
import exercise11 as check
from exercise11 import baseline as base

FORK = HERE.parents[1]
BUILD = 'bf2f03d599712c78cd681a3db5f99db3e5ef89da'
FREEZE = '0888bc6b374c8ea691e05ea678020658ab5d0edb'
SHA = '3dbcb459399a711f731e736d8b5aca4a39d209f490002487d5a825bd45fa627a'
CONTROL = (FORK/'agent_v11.py').read_bytes()

def pin():
    assert len(CONTROL) == 858816 and base.sha(CONTROL) == SHA
    for name in ('agent_v11.py', 'agent_v11.json', 'agent.py', 'dist/agent.py',
                 'analysis/v11/audit.json', 'analysis/v11/gates.json', 'analysis/v11/README.md',
                 'analysis/v11-plan/events.csv', 'analysis/v11-plan/contacts.csv',
                 'analysis/v11-plan/state.csv', 'analysis/v11-plan/questions.csv',
                 'analysis/v10-paid/evidence.json.xz'):
        path = FORK/name
        data = path.read_bytes()
        assert not path.is_symlink()
        assert data == subprocess.check_output(['git', 'show', FREEZE+':./'+name], cwd=FORK)
        if name.endswith('.py'):
            assert data == CONTROL
    record = json.loads((FORK/'agent_v11.json').read_bytes())
    assert record['build_commit']==BUILD and record['artifact']['sha256']==SHA and record['gates']['ok']
    prior = base.read('../v10-paid/results.json')
    assert prior['evidence_sha256'] == base.sha(data) and prior['overall']['v10']['passed'] == 279
    return dict(build=BUILD, freeze=FREEZE, sha256=SHA, size=len(CONTROL), prior=prior['evidence_sha256'])

def inventory():
    target = base.obs.old.predecessor.o
    with patch.object(target,'SOURCE',CONTROL), patch.object(target,'pin',pin):
        return target.dependencies()

if __name__ == '__main__':
    assert __debug__
    data = inventory()
    print(data['control'], list(data))
    (HERE/'dependencies.json').write_text(base.encode(data))

"""Apply the shared builder and reachable-source audit to the working tree."""
import ast
import json
import sys
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
ROOT = FORK.parents[1]
sys.path[:0] = [str(HERE.parent/'v9'), str(HERE.parent/'v1')]
import gate9
import audit

PREVIOUS = '3dbcb459399a711f731e736d8b5aca4a39d209f490002487d5a825bd45fa627a'
SHA = 'c6fb1f4a1736df9ee4b3a1426c406647f1aa4fbc087bdd6b945bf1de2fc57901'
SIZE = 861743

def source(name):
    target = FORK/name
    data = target.read_bytes()
    assert not target.is_symlink() and len(data) == SIZE < 900000 and audit.digest(data) == SHA
    return data.decode('utf-8')

def delta():
    def index(text):
        nodes, used, _ = audit.reachable(ast.parse(text))
        return {k: ast.dump(v) for k, v in nodes.items()}, used
    prev = (FORK/'agent_v11.py').read_bytes()
    assert audit.digest(prev) == PREVIOUS
    old, used = index(prev)
    new, current = index(source('agent.py'))
    changed = {k for k in new if new[k] != old.get(k)}
    assert old.keys() == used and new.keys() == current and old.keys() <= current
    assert current - used == {'CartGate.approval_barred'}
    assert changed == set(json.loads((HERE.parent/'v12-plan/inventory.json').read_bytes())['changed'])
    return dict(reference=PREVIOUS, changed=sorted(changed), unreachable=sorted(changed-current))

def compare():
    source('agent.py')
    report = audit.inspect()
    assert report['sha256'] == SHA and report['bytes'] == SIZE
    report['since_v11'] = delta()
    assert not any(report[k] for k in ('new_matches','unparsed','changes_unreachable','newly_dead'))
    return report

if __name__ == '__main__':
    assert __debug__ and Path.cwd() == ROOT
    assert sys.argv[1:] in (['gates'], ['audit'])
    source('agent.py')
    if sys.argv[1] == 'gates':
        gate9.b.DIST.write_bytes(gate9.b.SOURCE.read_bytes())
        with patch.object(gate9, 'HERE', HERE):
            gate9.build()
    else:
        print(json.dumps(compare(), sort_keys=True, indent=1))

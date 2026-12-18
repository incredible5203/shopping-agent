"""Measure the selected changes, then run the shared builder and the live peer audit."""
import ast
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
ROOT = FORK.parents[1]
PLAN = '89cd146c7e02ed863f37252fac269dce04d65590'
PREVIOUS = 'c6fb1f4a1736df9ee4b3a1426c406647f1aa4fbc087bdd6b945bf1de2fc57901'
TRIAL = '149c503b93f9149a78204382722f9a7b5cb1a8953996ec882788d616ca6439ce'
SHA = '10e8446d2eab65b2ac18cd942e949a9884d69b1f73780951f25c14532809b5a4'
SIZE = 866701
SOURCES = ('agent.py', 'dist/agent.py', 'agent_v13.py')
sys.path[:0] = [str(HERE), str(HERE.parent/'v12'), str(HERE.parent/'v13-plan')]
from build12 import audit, gate9
from variants13 import FINAL, variant, ex, read
from exclusion13 import amend

def source(name):
    assert name in SOURCES
    target = FORK/name
    data = target.read_bytes()
    assert not target.is_symlink() and len(data) == SIZE < 900000 and audit.digest(data) == SHA
    return data.decode('utf-8')

def stages():
    info = read('inventory.json')
    assert info['sha256'] == TRIAL and info['trial'] == FINAL and info['bytes'] == 866093
    sizes = {}
    for step in ('v12', 'UHZ', 'UHZV', 'UHZVC', 'UHZVCA', 'UHZVCAD', 'UHZVCADLJ',
                 'UHZVCADLJNM', 'UHZVCADLJNMR', FINAL):
        code = variant(step)
        raw = code.encode()
        assert len(raw) < 900000
        compile(code, '<measurement>', 'exec')
        sizes[step] = dict(bytes=len(raw), sha256=audit.digest(raw))
    assert sizes['v12']['sha256'] == PREVIOUS and sizes[FINAL]['sha256'] == TRIAL
    revised = amend(variant(FINAL)).encode()
    assert len(revised) == SIZE < 900000 and audit.digest(revised) == SHA
    sizes['guarded'] = dict(bytes=SIZE,sha256=SHA)
    return sizes

def delta():
    def index(text):
        nodes, used, _ = audit.reachable(ast.parse(text))
        assert nodes.keys() == used
        return {k: ast.dump(v) for k, v in nodes.items()}
    prev = (FORK/'agent_v12.py').read_bytes()
    assert audit.digest(prev) == PREVIOUS
    old, new = index(prev), index(source('agent.py'))
    assert old.keys() == new.keys() and len(new) == 1126
    changed = sorted(k for k in new if new[k] != old[k])
    assert changed == read('inventory.json')['changed'] and len(changed) == 6
    return dict(reference=PREVIOUS, changed=changed, unreachable=[])

def static(code):
    b = gate9.b
    b.use_line('fork_5')
    tree = ast.parse(code)
    assert not b.security(tree)+b.dunder_strings(tree)+b.identities(code)+b.explanatory_text(code)
    assert not b.new_identity(tree)[0]
    a = ex.load(code)
    models = json.loads((HERE/'allowlist.json').read_bytes())['models']
    assert {a.LIGHT, a.HEAVY, a.SPARE} <= set(models)
    assert a._Limits().spend_hard == .048855
    return dict(models=sorted({a.LIGHT, a.HEAVY, a.SPARE}), available=len(models),
                stages=stages(), changed=delta()['changed'])

def compare():
    source('agent.py')
    report = audit.inspect()
    assert report['sha256'] == SHA and report['bytes'] == SIZE
    report['since_v12'] = delta()
    assert not any(report[k] for k in ('new_matches','unparsed','changes_unreachable','newly_dead'))
    return report

if __name__ == '__main__':
    assert __debug__ and Path.cwd() == ROOT
    assert sys.argv[1:] in (['gates'], ['audit'], ['source'])
    code = source('agent.py')
    if sys.argv[1] == 'source':
        print(json.dumps(static(code), sort_keys=True, indent=1))
    elif sys.argv[1] == 'gates':
        assert static(code) == json.loads((HERE/'source.json').read_bytes())
        dist = gate9.b.DIST
        assert not dist.is_symlink() and audit.digest(dist.read_bytes()) in (SHA, PREVIOUS, TRIAL)
        dist.write_bytes(code.encode())
        with patch.object(gate9, 'HERE', HERE):
            gate9.build()
        assert source('dist/agent.py') == code
    else:
        print(json.dumps(compare(), sort_keys=True, indent=1))

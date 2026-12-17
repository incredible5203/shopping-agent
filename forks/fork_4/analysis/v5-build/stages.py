"""Reconstruct the committed working source from the approved stages. Read-only."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent / 'v5-plan'
sys.path.insert(0, str(PLAN))
import variants as v

APPROVAL = '86a1e4eb25b0e0df02379ae4bce5ba95e0c5784c'
INITIAL_SOURCE = '01999c8944fb175493beb517a07e368070a9d4a4'
INITIAL = '08154105cdf8a0831bd8f777e3ffddccee7b7d9b206e78f0211e2dae241e3b8c'
SOURCE = 'a137b575d638f86e2f3afd4dbabe9a57ae05f619'
PIN = '36e58fd653f5e3041bc779b36a9594e7069855d37af775e252f959481f683e3e'
FORK = v.FORK
FILES = (FORK/'agent.py', FORK/'dist/agent.py')
read, digest = v.read, v.digest


FIELD = "obs=={'delivered':True}"
RULE = FIELD + " and obs['delivered'] is True"


def replace(text, rule=RULE):
    assert text.count(FIELD) == 1
    return text.replace(FIELD, rule)


def committed(commit, path):
    return subprocess.check_output(['git', 'show', commit + ':' + str(path.relative_to(v.ROOT))], cwd=v.ROOT)


def functions(text):
    return {f'{cls.name}.{fn.name}': ast.dump(fn) for cls in ast.parse(text).body
            if isinstance(cls, ast.ClassDef) for fn in cls.body if isinstance(fn, ast.FunctionDef)}


def reconstruct():
    assert __debug__
    for path in [PLAN/p for p in ('variants.py', 'notice.py', 'persistence.py', 'panels.json',
                                  'approval/trial.py', 'integrated.json', 'history.json', 'closing.json')]:
        assert committed(APPROVAL, path) == path.read_bytes(), path
    for path in FILES:
        assert committed(APPROVAL, path) == v.control().encode()
    for name in ('agent_v0', 'agent_v1', 'agent_v2'):
        for ext in ('.py', '.json'):
            path = FORK / (name+ext)
            assert path.read_bytes() == committed(APPROVAL, path)
    gate = FORK/'dist/gate-v2.json'
    assert gate.read_bytes() == committed(APPROVAL, gate)
    rows = read(PLAN/'panels.json')['arms']
    stages = {}
    for key in ('v4', 'L', 'LW', 'LWG', 'LWGV'):
        target = rows[key]
        text = v.trial(key)
        raw = text.encode()
        compile(raw, key, 'exec')
        assert len(raw) == target['bytes'] < 900000
        assert sha256(raw).hexdigest() == target['sha256']
        record = dict(bytes=len(raw), usable=899999-len(raw), sha256=target['sha256'])
        if key != 'v4':
            before = v.trial(key[1:] or 'v4')
            counts = target['neutral']['counts']
            assert len(counts) == 18 and sum(counts.values()) == (281 if key == 'LWGV' else 280)
            assert v.e.space.prove(before, text, counts)
            record.update(expanded_equal=True, unshared_bytes=len(before.encode()), counts=counts)
        stages[key] = record
    assert stages['LWGV']['sha256'] == INITIAL and len(before.encode()) == 902235
    assert committed(INITIAL_SOURCE, FILES[0]) == raw
    assert stages == read(HERE/'initial/stages.json')['stages']
    clean = replace(before)
    final = replace(text)
    assert v.e.space.prove(clean, final, counts)
    raw = final.encode()
    compile(raw, 'strict', 'exec')
    assert len(raw) == 899995 and sha256(raw).hexdigest() == PIN
    stages['strict'] = dict(bytes=len(raw), usable=899999-len(raw), sha256=PIN, expanded_equal=True,
                            counts=counts, unshared_bytes=len(clean.encode()))
    assert committed(SOURCE, FILES[0]) == raw
    for path in FILES:
        assert raw == path.read_bytes(), path
    old, new = functions(v.control()), functions(clean)
    assert old.keys() == new.keys()
    changes = sorted(k for k in old if old[k] != new[k])
    assert changes == ['CartGate.message_evidence', 'CartGate.stopped', 'CatalogNotes._state',
                       'HrCore.check_duties', 'Runtime.act']
    return dict(plan=APPROVAL, source=SOURCE, original=v.BUILD, stages=stages,
                unshared_methods_changed=changes, frozen_files_preserved=True)


if __name__ == '__main__':
    print(json.dumps(reconstruct(), indent=2, sort_keys=True))

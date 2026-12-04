"""Bind the final SINGLE source gate to immutable input bytes and result files."""
import ast
import hashlib
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MODULES = ['test_single_r5_remediation', 'test_single_r4_remediation',
           'test_single_r3_remediation', 'test_single_r2_remediation',
           'test_single_six_remediation', 'test_single_alternate_contracts',
           'test_single_precision_v2', 'test_single_v2_remediation',
           'test_single_semantic_update', 'test_single_round4_remediation',
           'test_r3_recorded_tf6', 'test_specialist_candidate_parity',
           'test_independent_family_contracts', 'round4_cart_world', 'r3_tf6_world']
FILES = [ROOT/'implementations/single_precision'/name for name in ['agent.py', 'alternate.py']]
FILES += [ROOT/'tests'/f'{name}.py' for name in MODULES]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inputs():
    return {str(p.relative_to(ROOT)): {'sha256': sha(p), 'bytes': p.stat().st_size} for p in FILES}


def policies():
    out = {}
    for path in FILES[:2]:
        tree = ast.parse(path.read_bytes())
        old = ast.parse(subprocess.check_output(['git', 'show', '142e6c7:'+str(path.relative_to(ROOT))], cwd=ROOT))
        a = ast.dump(next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'InferenceModelPolicy'), include_attributes=False)
        b = ast.dump(next(n for n in old.body if isinstance(n, ast.ClassDef) and n.name == 'InferenceModelPolicy'), include_attributes=False)
        assert a == b
        assert path.stat().st_size < 900000
        out[str(path.relative_to(ROOT))] = {'policy_ast_unchanged': True, 'syntax_valid': True, 'strict_size_limit': True}
    return out


if sys.argv[1:] == ['start']:
    assert not (HERE/'source-inventory.json').exists()
    (HERE/'source-inventory.json').write_text(json.dumps({
        'created_utc': datetime.now(timezone.utc).isoformat(), 'inputs': inputs(),
        'policy_checks': policies(), 'environment': {'PYTHONDONTWRITEBYTECODE': '1',
        'PYTHONPATH': '/tmp/oro-private-test-deps', 'ORO_PARITY_ARTIFACTS': '0'}}, indent=2)+'\n')
    print('Recorded final gate inputs and unchanged inference policy ASTs.')
elif sys.argv[1:] == ['finish']:
    inventory = json.loads((HERE/'source-inventory.json').read_text())
    assert inventory['inputs'] == inputs()
    policies()
    xml = ET.parse(HERE/'final-family-source.xml').getroot()
    cases = xml.findall('.//testcase')
    assert not xml.findall('.//failure') and not xml.findall('.//error') and not xml.findall('.//skipped')
    result = {'status': 'passed', 'tests': len(cases), 'failures': 0, 'errors': 0,
              'skipped': 0, 'inputs_unchanged_during_gate': True,
              'source_inventory_sha256': sha(HERE/'source-inventory.json'),
              'stdout_sha256': sha(HERE/'final-family-source.out'),
              'junit_sha256': sha(HERE/'final-family-source.xml')}
    (HERE/'final-source-result.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))
else:
    raise SystemExit('Specify start or finish.')

"""Bind a final offline SINGLE source gate to immutable input/output hashes."""
import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
label = sys.argv[1]
TESTS = ['tests/test_single_r6_remediation.py', 'tests/test_single_r5_remediation.py',
 'tests/test_single_r4_remediation.py', 'tests/test_single_r3_remediation.py',
 'tests/test_single_r2_remediation.py', 'tests/test_single_six_remediation.py',
 'tests/test_single_alternate_contracts.py', 'tests/test_single_precision_v2.py',
 'tests/test_single_v2_remediation.py', 'tests/test_single_semantic_update.py',
 'tests/test_single_round4_remediation.py', 'tests/test_r3_recorded_tf6.py',
 'tests/test_specialist_candidate_parity.py', 'tests/test_independent_family_contracts.py']
SOURCES = ['implementations/single_precision/agent.py', 'implementations/single_precision/alternate.py']
def identity(path):
    data = path.read_bytes()
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
def policy(data):
    node = next(n for n in ast.parse(data).body if isinstance(n, ast.ClassDef) and n.name == 'InferenceModelPolicy')
    return hashlib.sha256(ast.dump(node, include_attributes=False).encode()).hexdigest()
inputs = {name: identity(ROOT/name) for name in SOURCES+TESTS}
policies = {}
for name in SOURCES:
    old = subprocess.check_output(['git', 'show', 'cdfa78b:'+name], cwd=ROOT)
    current = (ROOT/name).read_bytes()
    policies[name] = {'baseline': policy(old), 'current': policy(current), 'unchanged': policy(old) == policy(current)}
assert all(p['unchanged'] for p in policies.values())
stdout = HERE/(label+'.out'); junit = HERE/(label+'.xml'); manifest = HERE/(label+'.json')
assert not any(p.exists() for p in (stdout, junit, manifest))
command = [sys.executable, '-m', 'pytest', '-q', *TESTS, '-k', 'not multi_optimizer and not mixed_adaptive', '--tb=short', '--junitxml='+str(junit), '-o', 'junit_family=legacy']
env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONPATH='/tmp/oro-private-test-deps', ORO_PARITY_ARTIFACTS='0')
with stdout.open('wb') as output:
    result = subprocess.run(command, cwd=ROOT, env=env, stdout=output, stderr=subprocess.STDOUT)
after = {name: identity(ROOT/name) for name in inputs}
record = {'scope': 'Source-only actual-entrypoint offline family/parity gate; no builds or paid inference', 'baseline': 'cdfa78b', 'command': command, 'environment': {k: env[k] for k in ('PYTHONDONTWRITEBYTECODE', 'PYTHONPATH', 'ORO_PARITY_ARTIFACTS')}, 'inputs_before': inputs, 'inputs_after': after, 'stable_inputs': inputs == after, 'policy_ast': policies, 'returncode': result.returncode, 'stdout': identity(stdout), 'junit': identity(junit) if junit.exists() else None}
if junit.exists():
    tree = ET.parse(junit)
    record['suites'] = [dict(node.attrib) for node in tree.getroot().iter('testsuite')]
record['runner'] = identity(Path(__file__))
manifest.write_text(json.dumps(record, indent=2)+'\n')
assert inputs == after
print(json.dumps({k: record[k] for k in ('returncode', 'stable_inputs', 'suites', 'policy_ast')}, indent=2))
sys.exit(result.returncode)

"""Seal the literal-unit follow-up without rewriting its historical checkpoint."""
import ast
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LABEL = 'source-literal-unit-final'


def identity(path):
    body = path.read_bytes()
    return {'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}


def load(name):
    return json.loads((HERE / name).read_text())


old_seal = load('seal.json')
snapshots = load('literal-unit-before/manifest.json')
readme_snapshots = load('literal-unit-before/readme-manifest.json')
assert identity(HERE / 'seal.json')['sha256'] == snapshots['seal_sha256']
replaced_paths = {}
for manifest in (snapshots, readme_snapshots):
    for path, entry in manifest['files'].items():
        assert entry['original'] == old_seal['files'][path]
        assert identity(ROOT / entry['snapshot']) == entry['original']
        replaced_paths[path] = entry['snapshot']
assert len(replaced_paths) == 5
for path, entry in old_seal['files'].items():
    witness = ROOT / replaced_paths.get(path, path)
    assert identity(witness) == entry, path

freeze = load(LABEL + '-freeze.json')
result = load(LABEL + '-result.json')
invocation = load(LABEL + '-invocation.json')
assert invocation['environment'] == {
    'PYTHONPATH': '/tmp/oro-private-test-deps',
    'PYTHONDONTWRITEBYTECODE': '1',
    'ORO_PARITY_ARTIFACTS': '0',
}
assert result['exit_code'] == 0 and result['inputs_unchanged']
assert result['junit'] == {'tests': 3859, 'failures': 0, 'errors': 0, 'skipped': 0}
assert freeze['inputs'] == invocation['inputs'] == result['inputs_after']
assert len(freeze['inputs']) == 20
assert freeze['protected_paths_checked'] == 119
assert freeze['model_policy_asts_unchanged'] is True
assert freeze['tests'] == result['junit'] and freeze['mode'] == 'source'
assert freeze['result'] == identity(HERE / (LABEL + '-result.json'))
assert all(identity(ROOT / path) == entry for path, entry in freeze['inputs'].items())
assert all(identity(HERE / (LABEL + name)) == entry for name, entry in result['outputs'].items())

counts = {}
for node in ET.parse(HERE / (LABEL + '.xml')).iter('testcase'):
    module = node.get('classname', '')
    counts[module] = counts.get(module, 0) + 1
assert counts['tests.test_single_r8_remediation'] == 684
assert counts['tests.test_specialist_candidate_parity'] == 210
assert counts['tests.test_r3_recorded_tf6'] == 6

sources = {
    slot: identity(ROOT / 'implementations/single_precision' / filename)
    for slot, filename in [('primary', 'agent.py'), ('alternate', 'alternate.py')]
}
replay = load('completion-literal-unit-final.json')
assert replay['episodes'] == 96 and replay['sources_unchanged']
assert replay['source_identities'] == sources
for slot in sources:
    summary = replay['summary'][slot]
    assert summary['direct_one']['purchases'] == 2
    assert summary['binary_fresh_yes']['purchases'] == 12
    assert summary['natural_fresh_no']['purchases'] == 2
    assert summary['replacement_yes']['purchases'] == 6
    assert summary['replacement_no']['purchases'] == 0
before = load('literal-unit-before.json')['rows']
after = load('literal-unit-final-after.json')['rows']
assert len(before) == len(after) == 2
for row in before:
    assert len(row['purchases']) == 1
    original_path = row['source']
    if original_path not in replaced_paths:
        original_path = next(path for path, snapshot in replaced_paths.items()
                             if snapshot == row['source'])
    assert {key: row[key] for key in ('bytes', 'sha256')} == old_seal['files'][original_path]
for row in after:
    assert row['purchases'] == []
    assert {key: row[key] for key in ('bytes', 'sha256')} == identity(ROOT / row['source'])

output = HERE / 'literal-unit-seal.json'
assert not output.exists(), output
files = sorted(path for path in HERE.rglob('*')
               if path.is_file() and '__pycache__' not in path.parts)
files += [HERE.parent / 'single.md', ROOT / 'tests/test_single_r8_remediation.py']
files += [ROOT / 'implementations/single_precision' / name
          for name in ['agent.py', 'alternate.py', 'README.md', 'ALTERNATE.md']]
assert len(files) == len(set(files))
for path in files:
    if path.suffix == '.py':
        ast.parse(path.read_text())
    if path.suffix == '.json':
        json.loads(path.read_text())
record = {
    'status': 'passed_source_validation',
    'gate': LABEL,
    'mode': 'source',
    'tests': result['junit'],
    'new_r8_tests': 684,
    'replay_episodes': 96,
    'source_inputs': freeze['inputs'],
    'protected_paths_checked': freeze['protected_paths_checked'],
    'unchanged_model_policy_asts': True,
    'historical_seal': {
        'path': str((HERE / 'seal.json').relative_to(ROOT)),
        **identity(HERE / 'seal.json'),
        'bound_files_authenticated': len(old_seal['files']),
        'authorized_replacements_authenticated_by_snapshots': replaced_paths,
    },
    'files': {str(path.relative_to(ROOT)): identity(path) for path in files},
    'scope': 'Bounded offline source-family evidence. No currency ontology or conversion; '
             'unproved financial roles/units remain unresolved. Root committed-input build '
             'and complete artifact gate remain required.',
}
with output.open('x') as stream:
    json.dump(record, stream, indent=2)
    stream.write('\n')
assert all(identity(ROOT / path) == entry for path, entry in record['files'].items())
print(json.dumps({
    'status': 'pass', 'tests': result['junit'], 'new_r8_tests': 684,
    'replay_episodes': 96, 'bound_files': len(files),
    'historical_seal_files_authenticated': len(old_seal['files']),
    'protected_paths_checked': 119,
}, indent=2))

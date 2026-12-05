"""Verify final SINGLE source results without modifying historical inputs."""
import ast
import hashlib
import json
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
START = '6afd2bf'


def identity(path):
    body = path.read_bytes()
    return {'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}

freeze = json.loads((HERE/'source-freeze-v3.json').read_text())
assert all(identity(ROOT/path) == entry for path, entry in freeze.items()), 'Source freeze changed'
replay = json.loads((HERE/'source-entrypoints-final3.json').read_text())
assert replay['identities'] == {path: record for path, record in freeze.items() if path.startswith('implementations/')}
assert replay['summary']['episodes'] == 164
assert all(row['exception'] is None for row in replay['records'])
xml = ET.parse(HERE/'source-final-v3.xml')
attrs = [element.attrib for element in xml.iter('testsuite')]
assert attrs and all(int(row.get(key, 0)) == 0 for row in attrs for key in ('failures', 'errors', 'skipped'))
for path in freeze:
    ast.parse((ROOT/path).read_text())
for path in ('implementations/single_precision/agent.py', 'implementations/single_precision/alternate.py'):
    source = (ROOT/path).read_text()
    assert len(source.encode()) < 900000
    sets = [ast.literal_eval(node) for node in ast.walk(ast.parse(source)) if isinstance(node, ast.Set) and all(isinstance(v, ast.Constant) and isinstance(v.value, str) for v in node.elts)]
    assert not any(len(node) == 42 and {'feelings', 'matter', 'indifferent', 'neutral', 'easy'} <= node for node in sets)
# Preserve old behavior tests and immutable SINGLE bases/controls/reviews.
paths = subprocess.run(['git', 'ls-tree', '-r', '--name-only', START], cwd=ROOT, check=True, capture_output=True, text=True).stdout.splitlines()
protected = [path for path in paths if path.startswith(('miners/01_single_precision/baselines/', 'miners/01_single_precision/controls/', 'notes/wesley-six-candidate-r7-assessment')) or path.startswith('tests/test_single') or path == 'miners/01_single_precision/REVIEW_Wesley_six_candidates_r7.md']
for path in protected:
    original = subprocess.run(['git', 'show', START+':'+path], cwd=ROOT, check=True, capture_output=True).stdout
    assert (ROOT/path).read_bytes() == original, path
out = HERE/'verification.json'
assert not out.exists(), out
out.write_text(json.dumps({'starting_checkpoint': START, 'candidate_freeze': freeze,
    'protected_paths_checked': len(protected), 'source_test_suites': attrs,
    'published_entrypoint_episodes': replay['summary']['episodes'], 'old_word_set_removed': True,
    'scope': 'Offline SINGLE source-family validation; root delivery gate covers committed builds and all six artifacts.'}, indent=2)+'\n')
print(json.dumps({'status': 'pass', 'protected_paths_checked': len(protected), 'source_tests': sum(int(row['tests']) for row in attrs), 'entrypoint_episodes': replay['summary']['episodes']}, indent=2))

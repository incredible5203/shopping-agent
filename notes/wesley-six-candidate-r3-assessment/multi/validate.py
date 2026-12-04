"""Bind replay/control parity to immutable Git targets without executing archives."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
replay = json.loads((OUT / 'replay.json').read_text())
controls = json.loads((OUT / 'controls.json').read_text())


def signature(path):
    raw = path.read_bytes()
    return {'path': str(path.relative_to(ROOT)), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def normalize(text):
    return re.sub(r'(?:total_cpu|cpu)=[0-9.]+s', 'cpu=<timing>', text.replace('[alternate.py]', '[agent_v1.py]'))


pairs = []
for source in replay['records']:
    if source['mode'] != 'source':
        continue
    artifact = next(r for r in replay['records'] if r['mode'] == 'artifact' and r['probe']['path'] == source['probe']['path'])
    pairs.append({'probe': source['probe']['path'], 'source_returncode': source['returncode'], 'artifact_returncode': artifact['returncode'],
                  'stdout_equal_after_target_name_and_cpu_normalization': normalize((ROOT / source['stdout']['path']).read_text()) == normalize((ROOT / artifact['stdout']['path']).read_text())})
control_pairs = []
for family, source_index, artifact_index in [('M0', 0, 2), ('M1', 1, 3)]:
    left = {r['case']: r for r in controls['records'] if r['target'] == controls['targets'][source_index]['path']}
    right = {r['case']: r for r in controls['records'] if r['target'] == controls['targets'][artifact_index]['path']}
    for case, source in left.items():
        keys = ('finished', 'purchases', 'messages', 'replies', 'actions', 'steps', 'inference_calls', 'models', 'hung', 'escaped_error')
        control_pairs.append({'family': family, 'case': case, 'equal': all(source[k] == right[case][k] for k in keys)})
bindings = []
for target in controls['targets']:
    commit = 'd017022438be9dd40bcf8b6ae7ce965fa1774b50' if target['path'].startswith('implementations/') else 'e139b4b'
    original = subprocess.check_output(['git', 'cat-file', 'blob', commit + ':' + target['path']], cwd=ROOT)
    bindings.append({**target, 'git_commit': subprocess.check_output(['git', 'rev-parse', commit], cwd=ROOT).decode().strip(),
                     'matches_git_witness': len(original) == target['bytes'] and hashlib.sha256(original).hexdigest() == target['sha256']})
unchanged = all(signature(ROOT / item['path']) == item for item in replay['published_inputs'])
record = {'targets': bindings, 'published_input_count': len(replay['published_inputs']), 'published_inputs_unchanged': unchanged,
          'replay_processes': len(replay['records']), 'nonzero_processes': sum(r['returncode'] != 0 for r in replay['records']),
          'replay_pairs': pairs, 'control_execution_count': len(controls['records']), 'control_pairs': control_pairs,
          'control_parity_all': all(r['equal'] for r in control_pairs), 'hung_controls': sum(r['hung'] for r in controls['records']),
          'escaped_controls': sum(r['escaped_error'] is not None for r in controls['records']),
          'scripts': [signature(OUT / name) for name in ('replay.py', 'controls.py', 'validate.py')],
          'scope': 'Output parity excludes only target display names and CPU timings. A diagnostic process returning zero is not a correctness pass.'}
(OUT / 'validation.json').write_text(json.dumps(record, indent=2) + '\n')
print(json.dumps({'replay_pairs': len(pairs), 'replay_parity_all': all(r['stdout_equal_after_target_name_and_cpu_normalization'] for r in pairs),
                  'control_executions': len(controls['records']), 'control_parity_all': record['control_parity_all'],
                  'all_git_witnesses': all(r['matches_git_witness'] for r in bindings), 'published_inputs_unchanged': unchanged}))

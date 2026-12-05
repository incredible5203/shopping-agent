"""Summarize reproduced facts without changing protected inputs."""
import collections
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
before = json.loads((HERE / 'protected-before.json').read_text())
changed = [p for p, sha in before.items() if not (ROOT / p).is_file() or
           hashlib.sha256((ROOT / p).read_bytes()).hexdigest() != sha]
assert not changed, changed
rows = json.loads((HERE / 'r16_m1_heldout_current.results.json').read_text())
previous = json.loads((ROOT / 'notes/review-evidence/wesley-probes/round16-9130718/multi/r16_m1_heldout_current.v11.results.json').read_text())
metrics = {}
for engine in ('M0', 'M1'):
    current = [r for r in rows if r['engine'] == engine]
    a = [r for r in current if r['case'].startswith('r16-A-')]
    old_a = [r for r in previous if r['engine'] == engine and r['case'].startswith('r16-A-')]
    metrics[engine] = {
        'approve_current': {'total': len(a), 'direct': sum(bool(r['purchases']) and len(r['messages']) == 1 for r in a),
                            'recovered': sum(bool(r['purchases']) and len(r['messages']) > 1 for r in a)},
        'approve_previous_saved': {'total': len(old_a), 'direct': sum(bool(r['purchases']) and len(r['messages']) == 1 for r in old_a),
                                   'recovered': sum(bool(r['purchases']) and len(r['messages']) > 1 for r in old_a)},
        'money': {'total': sum(r['case'].startswith('r16-money-') for r in current),
                  'purchased': sum(bool(r['purchases']) for r in current if r['case'].startswith('r16-money-'))},
        'all_cases': len(current), 'errors': sum(bool(r['error']) for r in current), 'hung': sum(r['hung'] for r in current)}
native_rows = {}
for label in ('r16-m2', 'r16-m3', 'r16-m3-record', 'r16-m4', 'r16-m5'):
    data = [json.loads(line) for line in (HERE / (label + '.stdout')).read_text().splitlines() if line.startswith('{')]
    native_rows[label] = {'json_rows': len(data), 'summaries': [line for line in (HERE / (label + '.stdout')).read_text().splitlines() if line.startswith('SUMMARY')]}
inputs = {p: before[p] for p in before if p.startswith(('implementations/multi_optimizer/', 'miners/02_multi_optimizer/agent'))}
payloads = {str(p.relative_to(HERE)): {'sha256': hashlib.sha256(p.read_bytes()).hexdigest(), 'bytes': p.stat().st_size}
            for p in HERE.rglob('*') if p.is_file() and p.name != 'final-verification.json'}
report = {'head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
          'protected_count': len(before), 'protected_changed': changed, 'inputs': inputs,
          'metrics': metrics, 'native_rows': native_rows, 'assessment_files': payloads,
          'direct_definition': 'purchase recorded and exactly one shopper message in the native trace',
          'extra_commands': [
              'PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python notes/six-candidate-r10-assessment/multi/safe_launch.py notes/six-candidate-r10-assessment/multi/diagnostics.py > notes/six-candidate-r10-assessment/multi/diagnostics.stdout 2> notes/six-candidate-r10-assessment/multi/diagnostics.stderr',
              'PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python notes/six-candidate-r10-assessment/multi/safe_launch.py notes/review-evidence/wesley-probes/round16-9130718/multi/r16_m4_followup_variants.py > notes/six-candidate-r10-assessment/multi/r16-m4.stdout 2> notes/six-candidate-r10-assessment/multi/r16-m4.stderr']}
(HERE / 'final-verification.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({'protected_count': len(before), 'protected_changed': changed, 'metrics': metrics}, indent=2))

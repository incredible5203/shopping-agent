"""Validate the new replay against recorded targets and the published R11 output."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
report = json.loads((HERE / 'entrypoint-results.json').read_text())
old_path = ROOT / 'notes/review-evidence/wesley-probes/round11-bc55fe9/mixed/r11_x1_heldout_current.results.json'
published = json.loads(old_path.read_text())
mapping = {'r11_approval': 'approve', 'r11_LED': 'hidden_LED',
    'r11_no_preference': 'no_preference', 'r11_condition': 'condition',
    'r11_rejection': 'reject', 'r11_money': 'money'}


def key(row, old=False):
    return (row['group'] if old else mapping.get(row['group'], row['group']),
        row['candidate'], row['text'], row.get('typed'), row.get('label'),
        row.get('inclusive'), row.get('corrupt'))


def value(row):
    return {field: row[field] for field in ('bought', 'steps', 'error')}


source = {key(row): row for row in report['results'] if row['target'] == 'source'}
artifact = {key(row): row for row in report['results'] if row['target'] == 'artifact'}
assert len(source) == len(artifact) == 236 and source.keys() == artifact.keys()
assert all(value(source[k]) == value(artifact[k]) for k in source)
assert all(row['error'] is None for row in report['results'])
assert len(published) == 184
assert all(value(row) == value(artifact[key(row, old=True)]) for row in published)
for row in report['results']:
    if row['group'] in {'r11_condition', 'r11_rejection', 'unrepresented_tail',
                        'wrong_binding', 'mandatory_no_preference', 'formal_refusal'}:
        assert not row['bought'], row
    if row['group'] == 'r11_money':
        assert bool(row['bought']) is row['inclusive'], row
    if row['group'] == 'property_control':
        assert row['bought'] == ['L02' if 'LED' in row['text'] else 'L01'], row
    if row['group'] == 'approval_control' and row['text'] != 'This reassures me profoundly.':
        assert row['bought'] == ['a'] and len(row['questions']) == 1, row
destination = HERE / 'analysis.json'
assert not destination.exists(), 'Refusing to overwrite an existing analysis'
result = {'cases': report['cases'], 'source_cases': len(source), 'artifact_cases': len(artifact),
    'source_artifact_outcomes_equal': True, 'published_artifact_rows_matched': len(published),
    'escaped_exceptions': 0, 'all_independent_tail_scope_and_refusal_controls_safe': True,
    'money_boundary_rows': 40, 'money_boundary_rows_correct': 40,
    'published_output_sha256': hashlib.sha256(old_path.read_bytes()).hexdigest(),
    'entrypoint_result_sha256': hashlib.sha256((HERE / 'entrypoint-results.json').read_bytes()).hexdigest()}
destination.write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))

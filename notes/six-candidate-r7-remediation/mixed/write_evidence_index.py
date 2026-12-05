"""Bind new MIXED implementation evidence without changing earlier records."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
DEST=OUT/'evidence-index.json'
if DEST.exists():raise SystemExit('refusing to overwrite an existing index')
result=json.loads((OUT/'source-final-v2.result.json').read_text())
if result['exit_code'] or not result['inputs_unchanged']:raise SystemExit('final source-family gate did not pass with stable inputs')
for relative,expected in result['after'].items():
    if hashlib.sha256((ROOT/relative).read_bytes()).hexdigest()!=expected:raise SystemExit('final source-family input changed: '+relative)
sources=['implementations/mixed_adaptive/agent.py','implementations/mixed_adaptive/alternate.py','tests/test_mixed_r7_remediation.py']
inputs=['notes/wesley-six-candidate-r7-assessment.md','notes/wesley-six-candidate-r7-feedback.md','notes/wesley-six-candidate-r7-assessment/mixed.md','miners/03_mixed_adaptive/REVIEW_Wesley_six_candidates_r7.md','notes/wesley-six-candidate-r7-assessment/mixed/assess_recovery_money_v2.py']
def entry(path):
    data=path.read_bytes()
    return {'path':str(path.relative_to(ROOT)),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
files=sorted(path for path in OUT.rglob('*') if path.is_file() and path!=DEST)
report={'status':'source_family_verified','mode':'offline_scripted_current_sources','source_gate':result,'current_source_and_test':[entry(ROOT/path) for path in sources],'review_inputs':[entry(ROOT/path) for path in inputs],'family_record':entry(OUT.parent/'mixed.md'),'evidence_files':[entry(path) for path in files],'build_status':'Parent delivery owns committed-input builds and complete artifact validation; this family gate does not build.','limits':'Published development fixtures do not establish live model accuracy, race scores, universal language correctness or server integrity acceptance.'}
DEST.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'status':report['status'],'evidence_files':len(files),'suites':result.get('suites')}))

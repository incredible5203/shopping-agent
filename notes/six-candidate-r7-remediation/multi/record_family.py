"""Bind final source-only family evidence, without rewriting historical records."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
OUT=HERE/'evidence-index.json'
if OUT.exists():raise SystemExit('Refusing to overwrite an existing evidence index')

def digest(path):
    value=path.read_bytes()
    return {'bytes':len(value),'sha256':hashlib.sha256(value).hexdigest()}

def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT)
checkpoint=git('rev-parse','6afd2bf^{commit}').decode().strip()
paths=[ROOT/'implementations/multi_optimizer'/name for name in ('agent.py','alternate.py')]
inputs={str(path.relative_to(ROOT)):digest(path) for path in paths}
identities=[]
for path in paths:
    tree=ast.parse(path.read_text())
    identities.append(next(ast.literal_eval(node.value) for node in tree.body if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='IMPLEMENTATION_ID' for t in node.targets)))
    assert digest(path)['bytes']<900000
assert identities==['multi_optimizer.constraint_table.v10','multi_optimizer.basket_frontier.v8']
trace=json.loads((HERE/'delivery-source-traces.json').read_text())
assert trace['inputs_before']==trace['inputs_after']==inputs
adjuncts=json.loads((HERE/'delivery-open-adjuncts.out').read_text())
assert len(adjuncts)==6 and all(bool(row['purchases']) is ('calmly' in row['first']) for row in adjuncts)
assert trace['episodes']==184 and all(not row['purchases'] and not row['error'] and not row['hung'] for row in trace['rows'])
reports={}
for name,expected in [('delivery-family-gate',2729),('delivery-parity-gate',210),('closed-acknowledgement-gate',None)]:
    tree=ET.parse(HERE/(name+'.xml'));suites=list(tree.iter('testsuite'))
    counts={key:sum(int(suite.get(key,'0')) for suite in suites) for key in ('tests','failures','errors','skipped')}
    assert counts['tests']>0 and not any(counts[key] for key in ('failures','errors','skipped')),counts
    if expected is not None:assert counts['tests']==expected,counts
    reports[name]=counts
prefixes=('tests/test_multi','notes/wesley-six-candidate-r7-assessment','notes/wesley-six-candidate-r7-feedback.md','miners/02_multi_optimizer/baselines/','miners/02_multi_optimizer/controls/','miners/02_multi_optimizer/REVIEW_Wesley_six_candidates_r7.md',*[f'notes/review-evidence/wesley-probes/round{n}-{c}/' for n,c in [(10,'06c1461'),(11,'bc55fe9'),(12,'6a2e845'),(13,'ec62c34')]])
protected={}
for name in git('ls-tree','-r','--name-only',checkpoint).decode().splitlines():
    if not name.startswith(prefixes):continue
    original=git('show',checkpoint+':'+name);current=(ROOT/name).read_bytes()
    assert original==current,'Historical input changed: '+name
    protected[name]={'bytes':len(original),'sha256':hashlib.sha256(original).hexdigest()}
frozen=json.loads((HERE/'delivery-inputs.json').read_text())['inputs']
assert frozen=={name:digest(ROOT/name) for name in frozen},'Source or test bytes changed during the final family gate'
for path in HERE.glob('*.py'):ast.parse(path.read_text())
ast.parse((ROOT/'tests/test_multi_r7_remediation.py').read_text())
index={'status':'source family repaired and independently regression checked; generated delivery requires root gate','review_checkpoint':checkpoint,'scope':'offline own current source entrypoints; no build, winner execution, external inference or submission','identities':identities,'source_inputs':inputs,'final_r7_test':digest(ROOT/'tests/test_multi_r7_remediation.py'),'final_r7_cases':912,'reports':reports,'entrypoint_traces':184,'protected_original_count':len(protected),'protected_originals':protected,'limits':'Published development corpus; finite checks do not prove universal language interpretation or live ranking.'}
files=sorted([path for path in HERE.rglob('*') if path.is_file() and path!=OUT]+[HERE.parent/'multi.md',ROOT/'tests/test_multi_r7_remediation.py'])
index['evidence_files']={str(path.relative_to(ROOT)):digest(path) for path in files}
assert inputs=={str(path.relative_to(ROOT)):digest(path) for path in paths}
OUT.write_text(json.dumps(index,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({'identities':identities,'source_inputs':inputs,'reports':reports,'entrypoint_traces':184,'protected_original_count':len(protected)},indent=2))

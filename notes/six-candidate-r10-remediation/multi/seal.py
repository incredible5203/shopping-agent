"""Seal MULTI source evidence and the old protected-input inventory."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
tracked=subprocess.check_output(['git','ls-files','-s','-z','tests','miners/02_multi_optimizer',
    'notes/six-candidate-r10-assessment','winners'],cwd=ROOT).decode().split('\0')
protected={};external=[];unexpected=[]
for line in tracked:
    if not line:continue
    declaration,name=line.split('\t',1);mode,obj,stage=declaration.split()
    data=(ROOT/name).read_bytes()
    actual=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
    protected[name]={'sha256':hashlib.sha256(data).hexdigest(),'git_object':obj,'unchanged':actual==obj}
    if actual!=obj:
        if name=='tests/test_mixed_alternate_contracts.py':external.append(name)
        else:unexpected.append(name)
assert not unexpected,unexpected
gate=json.loads((HERE/'affected-source-final.json').read_text())
assert gate['returncode']==0 and gate['stable']
current={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in gate['after']}
assert current==gate['after']
identity=json.loads((HERE/'source-preservation-final.json').read_text())
assert all(current[p]==row['after_sha256'] for p,row in identity.items())
files={str(p.relative_to(HERE)):{'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
       for p in HERE.rglob('*') if p.is_file() and p.name not in {'final-evidence.json','seal.stdout','seal.stderr','seal-final.stdout','seal-final.stderr'}}
record={'scope':'MULTI-owned frozen source/tests and protected old fixtures/notes/winners; other families/builders are coordinator-owned. Active sealing stdout/stderr are excluded from self-hashing; final-evidence-initial.json retains the provisional first seal.',
        'identity':identity,'test':{p:sha for p,sha in current.items() if p.endswith('test_multi_r10_remediation.py')},
        'gate_returncode':gate['returncode'],'gate_input_stable':gate['stable'],
        'prior_whole_family':json.loads((HERE/'family-source-1.json').read_text()),
        'protected_count':len(protected),'protected':protected,'unexpected_changes':unexpected,
        'coordinator_owned_change':external,'files':files,
        'commands':[
            'PYTHONDONTWRITEBYTECODE=1 python notes/six-candidate-r10-remediation/multi/run_check.py focused-3 tests/test_multi_r10_remediation.py',
            'PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python notes/six-candidate-r10-remediation/audit_nominal.py --output notes/six-candidate-r10-remediation/multi/nominal-audit-final.json',
            'PYTHONDONTWRITEBYTECODE=1 python notes/six-candidate-r10-remediation/multi/run_check.py family-source-1 tests/test_multi*.py tests/test_specialist_candidate_parity.py',
            'PYTHONDONTWRITEBYTECODE=1 python notes/six-candidate-r10-remediation/multi/run_check.py affected-source-final tests/test_multi_r10_remediation.py tests/test_multi_r8_remediation.py tests/test_multi_r6_remediation.py tests/test_multi_specialization_common.py tests/test_multi_specialization_policy.py tests/test_specialist_candidate_parity.py',
            'PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python notes/six-candidate-r10-remediation/audit_nominal.py --output notes/six-candidate-r10-remediation/multi/nominal-audit-final-2.json']}
(HERE/'final-evidence.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({k:record[k] for k in ('gate_returncode','gate_input_stable','protected_count','unexpected_changes','coordinator_owned_change','test')},indent=2))

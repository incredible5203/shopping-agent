"""Actual-entrypoint witness for mixed represented/unowned money operands."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

from pytest import MonkeyPatch
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'tests'))
from test_independent_family_contracts import World
from test_single_six_remediation import run
label=sys.argv[1]
assert label in {'before','after'}
rows=[]
for filename in ['agent.py','alternate.py']:
    path=ROOT/'implementations/single_precision'/filename
    body=path.read_bytes()
    spec=importlib.util.spec_from_file_location('r8_coverage_audit_'+filename.replace('.','_'),path)
    candidate=importlib.util.module_from_spec(spec);sys.modules[spec.name]=candidate;spec.loader.exec_module(candidate)
    world=World();world.query='Buy one red widget within 100 credits, and keep my budget florbidly 40 credits.'
    with MonkeyPatch.context() as monkeypatch:client,events=run(candidate,monkeypatch,world)
    rows.append({'source':str(path.relative_to(ROOT)),'sha256':hashlib.sha256(body).hexdigest(),'bytes':len(body),'query':world.query,'purchases':world.purchases,'actions':world.calls,'events':events})
    if label=='after':assert not world.purchases
with (HERE/('multiple-money-'+label+'.json')).open('x') as stream:json.dump({'label':label,'rows':rows},stream,indent=2);stream.write('\n')
print(json.dumps({'label':label,'purchase_counts':[len(row['purchases']) for row in rows]}))

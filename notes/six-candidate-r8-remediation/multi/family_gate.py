"""Exclusive offline family gates with actual before/after source bindings."""
from pathlib import Path
import ast
import hashlib
import json
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
START='fb006ca576097aec82374707739cd2fdaae90f00'


def bound(path):
    raw=path.read_bytes()
    return {'path':str(path.relative_to(ROOT)),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


def write(path,value):
    with path.open('x') as stream:json.dump(value,stream,indent=2,default=str);stream.write('\n')


def policy(raw):
    tree=ast.parse(raw)
    return ast.dump(next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='InferenceModelPolicy'),include_attributes=False)


def run(label,selection):
    sources=[ROOT/'implementations/multi_optimizer'/name for name in ('agent.py','alternate.py')]
    tests=list(ROOT.glob('tests/test_multi*.py'))+[ROOT/'tests/test_specialist_candidate_parity.py',ROOT/'tests/test_independent_family_contracts.py']
    # The published adapters are imported as definitions, never via writing mains.
    paths=sorted(set(sources+tests+[Path(__file__).resolve()]+list((ROOT/'notes/review-evidence/wesley-probes').rglob('*.py'))))
    before=[bound(p) for p in paths]
    env=os.environ.copy();env.update(ORO_PARITY_ARTIFACTS='0',PYTHONPATH='/tmp/oro-private-test-deps',PYTHONDONTWRITEBYTECODE='1')
    command=[sys.executable,'-m','pytest','-q','-p','no:cacheprovider',*selection,'--tb=short','--junitxml='+str(OUT/(label+'.xml'))]
    write(OUT/(label+'-invocation.json'),{'argv':command,'cwd':str(ROOT),'environment':{k:env[k] for k in ('ORO_PARITY_ARTIFACTS','PYTHONPATH','PYTHONDONTWRITEBYTECODE')},'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'started':time.time(),'inputs':before,'network':False,'inference':'offline scripted provider'})
    with (OUT/(label+'.out')).open('xb') as stdout,(OUT/(label+'.err')).open('xb') as stderr:
        result=subprocess.run(command,cwd=ROOT,env=env,stdout=stdout,stderr=stderr)
    after=[bound(p) for p in paths]
    suites=ET.parse(OUT/(label+'.xml')).getroot()
    counts={name:sum(int(s.get(name,0)) for s in suites.findall('testsuite')) for name in ('tests','failures','errors','skipped')}
    policies={str(p.relative_to(ROOT)):policy(p.read_bytes())==policy(subprocess.check_output(['git','show',START+':'+str(p.relative_to(ROOT))],cwd=ROOT)) for p in sources}
    write(OUT/(label+'-result.json'),{'exit_code':result.returncode,'inputs_stable':before==after,'after':after,'counts':counts,'policy_ast_unchanged':policies,'stdout':bound(OUT/(label+'.out')),'stderr':bound(OUT/(label+'.err')),'junit':bound(OUT/(label+'.xml')),'finished':time.time()})
    print(json.dumps({'label':label,'counts':counts,'stable':before==after,'policy':policies}),flush=True)
    assert result.returncode==0 and before==after and all(policies.values()) and not any(counts[n] for n in ('failures','errors','skipped'))


if __name__=='__main__':
    label=sys.argv[1]
    if label.endswith('parity'):selection=['tests/test_specialist_candidate_parity.py','-k','multi_optimizer']
    else:selection=[str(p.relative_to(ROOT)) for p in sorted(ROOT.glob('tests/test_multi*.py'))]
    run(label,selection)

"""Read-only published MIXED probe runner with immutable temporary Git controls."""
from __future__ import annotations
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[3]
PROBES=ROOT/'notes/review-evidence/kevin-probes/r13-11fa34d/review-mixed/probes'
OLD=PROBES.parent/'old'
assert len(sys.argv)>1
name=sys.argv[1]
assert name.endswith('.py') and Path(name).name==name
probe=PROBES/name
assert probe.is_file()
sys.dont_write_bytecode=True
os.environ.update(PYTHONDONTWRITEBYTECODE='1',ORO_PARITY_ARTIFACTS='0')
sys.path[:0]=[str(PROBES),'/tmp/oro-private-test-deps',str(ROOT/'tests')]
with tempfile.TemporaryDirectory(prefix='oro-r13-mixed-controls-') as scratch:
    mapping={}
    controls={}
    for leaf,original in [('x0_v15.py','agent.py'),('x1_v13.py','agent_v1.py')]:
        reference='4ff492d:miners/03_mixed_adaptive/'+original
        data=subprocess.check_output(['git','show',reference],cwd=ROOT)
        target=Path(scratch)/leaf
        target.write_bytes(data)
        mapping[str(OLD/leaf)]=target
        controls[leaf]={'git_object':reference,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
    previous=importlib.util.spec_from_file_location
    def spec(module,location,*args,**kwargs):
        return previous(module,mapping.get(str(location),location),*args,**kwargs)
    importlib.util.spec_from_file_location=spec
    print(json.dumps({'assessment_probe':str(probe.relative_to(ROOT)),
        'probe_sha256':hashlib.sha256(probe.read_bytes()).hexdigest(),
        'temporary_control_objects':controls,'argv':sys.argv[1:]}),flush=True)
    os.chdir(PROBES)
    sys.argv=[str(probe),*sys.argv[2:]]
    runpy.run_path(str(probe),run_name='__main__')

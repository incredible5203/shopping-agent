"""Freeze and validate MIXED source bytes without any build or live inference."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
LABEL=sys.argv[1] if len(sys.argv)>1 else 'source-final'
if not LABEL.replace('-','').isalnum():raise SystemExit('invalid output label')
outputs=[OUT/(LABEL+suffix) for suffix in ('.before.json','.out','.err','.xml','.result.json')]
if any(path.exists() for path in outputs):raise SystemExit('refusing to overwrite an earlier run')
paths=[ROOT/'implementations/mixed_adaptive'/name for name in ('agent.py','alternate.py')]
paths+=sorted((ROOT/'tests').glob('*mixed*.py'))
def hashes():return {str(path.relative_to(ROOT)):hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
before=hashes();outputs[0].write_text(json.dumps(before,indent=2)+'\n')
args=[sys.executable,'-m','pytest','-q',*[str(path.relative_to(ROOT)) for path in paths[2:]],'--junitxml='+str(outputs[3])]
env={**os.environ,'PYTHONPATH':'/tmp/oro-private-test-deps','PYTHONDONTWRITEBYTECODE':'1','ORO_PARITY_ARTIFACTS':'0'}
with outputs[1].open('w') as stdout,outputs[2].open('w') as stderr:
    process=subprocess.run(args,cwd=ROOT,env=env,stdout=stdout,stderr=stderr)
after=hashes();result={'command':args,'environment':{key:env[key] for key in ('PYTHONPATH','PYTHONDONTWRITEBYTECODE','ORO_PARITY_ARTIFACTS')},'exit_code':process.returncode,'inputs_unchanged':before==after,'before':before,'after':after}
if outputs[3].exists():
    tree=ET.parse(outputs[3]);result['suites']=[dict(node.attrib) for node in tree.getroot().iter('testsuite')]
outputs[4].write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({key:value for key,value in result.items() if key not in {'before','after'}}))
raise SystemExit(process.returncode or (0 if before==after else 2))

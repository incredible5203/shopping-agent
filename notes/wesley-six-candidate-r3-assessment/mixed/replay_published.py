"""Read-only replay of inspected round-eight mixed probes into NEW evidence."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PROBES = ROOT / 'notes/review-evidence/wesley-probes/round8-e139b4b/mixed'
SCRIPTS = [p for p in sorted(PROBES.glob('*.py')) if p.name not in {'common7.py', 'x0world.py', 'x1world.py', 'tf6world.py'}]
READ_FILES = [*PROBES.glob('*'), ROOT/'AGENTS.md',
              ROOT/'miners/03_mixed_adaptive/REVIEW_Wesley_six_candidates_r3.md',
              ROOT/'notes/wesley-six-candidate-r2-feedback-reply.md',
              ROOT/'implementations/mixed_adaptive/agent.py',
              ROOT/'implementations/mixed_adaptive/alternate.py',
              ROOT/'miners/03_mixed_adaptive/agent.py',
              ROOT/'miners/03_mixed_adaptive/agent_v1.py']


def bound(path):
    raw=path.read_bytes()
    return {'path':str(path.relative_to(ROOT)), 'bytes':len(raw),
            'sha256':hashlib.sha256(raw).hexdigest()}


def main():
    before=[bound(p) for p in READ_FILES if p.is_file()]
    environment={**os.environ,'PYTHONDONTWRITEBYTECODE':'1',
                 'ORO_PRIVATE_ROOT':str(ROOT),'PYTHONPATH':'/tmp/oro-private-test-deps'}
    rows=[]
    for path in SCRIPTS:
        out=HERE/(path.stem+'.replay.out');err=HERE/(path.stem+'.replay.err')
        with out.open('x') as stdout, err.open('x') as stderr:
            try:
                result=subprocess.run([sys.executable,str(path)],cwd=ROOT,env=environment,
                                      stdout=stdout,stderr=stderr,timeout=90,check=False)
                status=result.returncode
            except subprocess.TimeoutExpired:
                status='timeout90'
        rows.append({'script':bound(path),'returncode':status,'stdout':bound(out),'stderr':bound(err)})
        print(path.name,status,flush=True)
    after=[bound(ROOT/row['path']) for row in before]
    result={'scope':'Inspected scripted offline probes; historical own implementations may be extracted to temporary directories. No archived winner execution or live calls.',
            'before':before,'after':after,'original_files_unchanged':before==after,'replays':rows}
    with (HERE/'published-replay.json').open('x') as stream:json.dump(result,stream,indent=2)


if __name__=='__main__':main()

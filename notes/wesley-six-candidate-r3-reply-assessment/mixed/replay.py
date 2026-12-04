"""Replay the inspected round-nine mixed script without modifying its inputs."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PROBES=ROOT/'notes/review-evidence/wesley-probes'
SCRIPT=PROBES/'round9-30333ee/r9_mixed_checks.py'
SAVED=SCRIPT.with_suffix('.out')
FILES=[SCRIPT,SAVED,ROOT/'notes/wesley-six-candidate-r3-feedback-reply.md',
       ROOT/'miners/03_mixed_adaptive/REVIEW_Wesley_six_candidates_r3.md',
       ROOT/'notes/wesley-six-candidate-r3-assessment/mixed.md',
       *[PROBES/'round8-e139b4b/mixed'/name for name in ['common7.py','x0world.py','x1world.py','p7_x1_residual.py']],
       ROOT/'implementations/mixed_adaptive/agent.py',ROOT/'implementations/mixed_adaptive/alternate.py',
       ROOT/'miners/03_mixed_adaptive/agent.py',ROOT/'miners/03_mixed_adaptive/agent_v1.py']


def bound(path):
    raw=path.read_bytes()
    return {'path':str(path.relative_to(ROOT)),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


def main():
    before=[bound(path) for path in FILES]
    stdout=HERE/'r9_mixed_checks.replay.out';stderr=HERE/'r9_mixed_checks.replay.err'
    with stdout.open('x') as out,stderr.open('x') as err:
        result=subprocess.run([sys.executable,str(SCRIPT)],cwd=ROOT,
                              env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':'/tmp/oro-private-test-deps','ORO_PRIVATE_ROOT':str(ROOT)},
                              stdout=out,stderr=err,timeout=60,check=False)
    after=[bound(path) for path in FILES]
    record={'review_reply_commit':'ee82453eb4b86c36dcb7b139f75b8849d912195e',
            'assessed_checkpoint':'30333ee','source_input_commit':'d017022438be9dd40bcf8b6ae7ce965fa1774b50',
            'delivery_commit':'e139b4bb889d2a2290db93bb754aa7813c0db810',
            'scope':'Only the unchanged inspected round-nine script, using scripted proxies. No broad old replay, source/test/build edit, archived winner execution or live call.',
            'returncode':result.returncode,'before':before,'after':after,'original_files_unchanged':before==after,
            'saved_stdout':bound(SAVED),'replayed_stdout':bound(stdout),'replayed_stderr':bound(stderr),
            'stdout_matches_saved_bytes':stdout.read_bytes()==SAVED.read_bytes()}
    with (HERE/'replay.json').open('x') as out:json.dump(record,out,indent=2)
    print(json.dumps({key:value for key,value in record.items() if key not in {'before','after'}}))


if __name__=='__main__':main()

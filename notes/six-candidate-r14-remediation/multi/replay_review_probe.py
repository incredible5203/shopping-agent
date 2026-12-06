"""Read-only bounded replay adapter for inspected standalone R14 probes.

Each invocation writes stdout only. Historical probe/output paths are untouched.
Immutable private controls use canonical filenames required by response helpers.
"""
import argparse
import hashlib
import importlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[3]
PROBES=ROOT/'notes/review-evidence/kevin-probes/r14-5963aa9/review-multi'
SAFE={'p1_money_fresh.py','p2_basket_total.py','p3_money_answers.py',
      'p5_justification_fresh.py','p6_tool_desc_fresh.py','p7_preposed_fresh.py',
      'p8_enthusiastic_approval.py','p8b_withdrawal_answers.py','p11b_thousands_answers.py'}


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser();parser.add_argument('probe',choices=sorted(SAFE))
    args=parser.parse_args();probe=PROBES/args.probe
    sys.path.insert(0,str(PROBES));sys.path.insert(0,str(ROOT/'tests'))
    rc=importlib.import_module('rc')
    current=[('M0v18',ROOT/'implementations/multi_optimizer/agent.py'),
             ('M1v16',ROOT/'implementations/multi_optimizer/alternate.py')]
    before={str(p.relative_to(ROOT)):sha(p) for _,p in current}
    with tempfile.TemporaryDirectory(prefix='oro-r14-multi-private-control-') as tmp:
        controls=[]
        for label,filename,native in [('M0v17','agent.py','agent.py'),('M1v15','alternate.py','agent_v1.py')]:
            raw=subprocess.check_output(['git','show','a6615fa:implementations/multi_optimizer/'+filename],cwd=ROOT)
            target=Path(tmp)/label/native;target.parent.mkdir();target.write_bytes(raw)
            controls.append((label,target))
        print('REPLAY_BINDING '+json.dumps({'probe':str(probe.relative_to(ROOT)),'probe_sha256':sha(probe),
            'control_commit':'a6615fa','current':before,
            'controls':{label:{'native_filename':p.name,'sha256':sha(p)} for label,p in controls},
            'scope':'offline scripted native private controls; no archived winners, restores or old output writes'},sort_keys=True),flush=True)
        rc.CUR=current;rc.ALL=[current[0],controls[0],current[1],controls[1]]
        rc.M0=current[0][1];rc.M1=current[1][1];rc.M0old=controls[0][1];rc.M1old=controls[1][1]
        sys.argv=[str(probe),'--old'];runpy.run_path(str(probe),run_name='__main__')
    after={str(p.relative_to(ROOT)):sha(p) for _,p in current}
    print('REPLAY_PRESERVATION '+json.dumps({'before':before,'after':after,'stable':before==after},sort_keys=True),flush=True)


if __name__=='__main__':main()

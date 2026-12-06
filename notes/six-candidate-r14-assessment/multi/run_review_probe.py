"""Read-only published fresh-probe replay with immutable Git control exports.

Never restores an agent or writes into the reviewer directory. The caller
redirects stdout/stderr to NEW assessment evidence files.
"""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[3]
PROBES=ROOT/'notes/review-evidence/kevin-probes/r14-5963aa9/review-multi'


def main():
    name,*flags=sys.argv[1:]
    assert name in {'p1_money_fresh','p2_basket_total','p3_money_answers','p4_dimension_fresh','p5_justification_fresh','p6_tool_desc_fresh','p6b_noapproval','p7_preposed_fresh','p8_enthusiastic_approval','p8b_withdrawal_answers','p11_thousands','p11b_thousands_answers','p12_a7_represented','p13_lowest_total','p14_unresolved_trigger_decline','p15_m1_event_scope'}
    assert all(f in ('--old','--q','--control-only') for f in flags)
    sys.path.insert(0,str(PROBES))
    import rc
    with tempfile.TemporaryDirectory(prefix='oro-r14-multi-immutable-') as temporary:
        controls=[]
        for label,filename,export in [('M0v16','agent.py','agent.py'),('M1v14','alternate.py','agent_v1.py')]:
            path='implementations/multi_optimizer/'+filename
            raw=subprocess.check_output(['git','show','11fa34d:'+path],cwd=ROOT)
            target=Path(temporary)/label/export;target.parent.mkdir();target.write_bytes(raw);controls.append((label,target))
        rc.M0old=controls[0][1];rc.M1old=controls[1][1]
        rc.ALL=controls if '--control-only' in flags else [rc.CUR[0],controls[0],rc.CUR[1],controls[1]]
        if '--control-only' in flags:flags=[f for f in flags if f!='--control-only']+['--old']
        print(json.dumps({'probe':str(PROBES/(name+'.py')),'probe_sha256':hashlib.sha256((PROBES/(name+'.py')).read_bytes()).hexdigest(),'flags':flags,'targets':{label:{'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':path.stat().st_size} for label,path in (rc.ALL if '--old' in flags else rc.CUR)}}),flush=True)
        sys.argv=[str(PROBES/(name+'.py')),*flags]
        runpy.run_path(str(PROBES/(name+'.py')),run_name='__main__')


if __name__=='__main__':main()

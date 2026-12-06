"""Offline replay of inspected R13 published probes, current targets only."""
import argparse
import concurrent.futures
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
PROBES=ROOT/'notes/review-evidence/kevin-probes/r13-11fa34d/review-multi'
NAMES=['m1_money_fresh','d1_dimension_compile','d3_dimension_noq','j1_justification','tf6_trigger','n1_preposed_fresh','e3_message_desc_fresh','w4_withdrawal_len','d2_envelopes_fresh','n3_no_i_need','f1_fence_order','j2_tf6_reason','m2_money_s27','c1_cart_reads']

def bindings():
    paths=[ROOT/'AGENTS.md',ROOT/'miners/02_multi_optimizer/REVIEW_Kevin_six_candidates_r13.md']
    paths+=list(PROBES.rglob('*'))
    paths+=list((ROOT/'tests').glob('*.py'))
    paths+=[ROOT/'notes/review-evidence/wesley-probes/round7-5447b8e/multi/h7.py',ROOT/'notes/review-evidence/kevin-probes/r12-4ff492d/review-multi/fork_b/tf6_public.py',ROOT/'notes/review-evidence/kevin-probes/r12-4ff492d/review-multi/fork_a/a2_realistic.py',ROOT/'notes/review-evidence/kevin-probes/r12-4ff492d/review-multi/fork_a/common.py']
    paths+=list((ROOT/'implementations/multi_optimizer').glob('*.py'))+list((ROOT/'miners/02_multi_optimizer').glob('agent*.py'))
    return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(set(paths)) if p.is_file()}

def run_one(name):
    command=[sys.executable,'-B',str(Path(__file__)),name]
    stdout,stderr=HERE/(name+'.stdout'),HERE/(name+'.stderr')
    assert not stdout.exists() and not stderr.exists()
    started=time.monotonic()
    with stdout.open('xb') as out,stderr.open('xb') as err:
        result=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':'/tmp/oro-private-test-deps','ORO_PARITY_ARTIFACTS':'0'},timeout=180)
    return {'command':command,'returncode':result.returncode,'seconds':time.monotonic()-started,'stdout_sha256':hashlib.sha256(stdout.read_bytes()).hexdigest(),'stderr_sha256':hashlib.sha256(stderr.read_bytes()).hexdigest()}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('name',choices=NAMES+['batch']);args=parser.parse_args()
    if args.name=='batch':
        output=HERE/'published-current-replay.json';assert not output.exists()
        before=bindings()
        (HERE/'bindings-before.json').write_text(json.dumps(before,indent=2)+'\n')
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:results=dict(zip(NAMES,pool.map(run_one,NAMES)))
        after=bindings()
        output.write_text(json.dumps({'mode':'published scripts unchanged; ALL restricted to current artifacts, old comparisons excluded','before':before,'after':after,'preserved':before==after,'results':results},indent=2)+'\n')
        print(json.dumps({'preserved':before==after,'returncodes':{k:v['returncode'] for k,v in results.items()}}))
    else:
        sys.path.insert(0,str(PROBES))
        if args.name not in {'n3_no_i_need','tf6_trigger','c1_cart_reads','j2_tf6_reason'}:
            spec=importlib.util.spec_from_file_location('common',PROBES/'common.py');common=importlib.util.module_from_spec(spec);sys.modules['common']=common;spec.loader.exec_module(common)
            common.ALL=[('M0v16',common.M0),('M1v14',common.M1)]
        runpy.run_path(str(PROBES/(args.name+'.py')),run_name='__main__')

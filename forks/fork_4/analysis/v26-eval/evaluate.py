"""One paid evaluation of frozen fork_4 v26 on the unchanged f4v20 simulation schedule."""
from hashlib import sha256
import argparse
import json
import lzma
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
SIM=ROOT/'notes/race52-57-simulation-Codex'
PIN='e5b523bf23afe4cea7d70ff92ae6b5a61da71b8e75876df026ed46387978a6ec'
ARTIFACT='forks/fork_4/agent_v26.py'
LABEL='f4v26'
PINS={LABEL:(ARTIFACT,PIN)}
BATCHES={'pilot':(0,6,6,1),'main':(6,540,54,14)}
INPUTS={
    '../../tests/r20_replica_world.py':'413bc4669624c682ac9b14212307eba45a2ed6c4d1298959cd6e4dfaa5c1f58a',
    '../../tests/r16_live_worlds.py':'d84962352226fde6bfb671971735cfc59746de659496a6b539270fa8c1eae023',
    'run.py':'364d917e7b93880339b20a63416f314925ff8ad498120dda0d8f92409d2a86bf',
    'shop.py':'e31ee833948869032e5a317babf576d73cd3af84fba4846c4290c88495999e8a',
    'build.py':'7525abfc3e83c44167cb259f01b778554fa059d364cf0e6e8606834f7842a178',
    'audit.py':'5f265ab328e52e4b796f1fba75e899d206d652c229f2b0dcc9bb0289015b08c7',
    'evidence.json.xz':'b3c9103b5ac73bf1d9e7c6e6b6d31d9576a525d2d80b26512451080f506cf461',
    'cases.jsonl.xz':'82eb731cea3c1adeec18930407ceb5affc9163088430095f1a896e256bf21629',
    '../submissions/r18-paid-eval-2026-12-08/paid_eval.py':'1c6bb605e076c0404ca55ff5ac415cc5db258a2ff0855c374647b9ea11b32a95'}
assert __debug__ and all(sha256((SIM/f).read_bytes()).hexdigest()==v for f,v in INPUTS.items())
sys.path.insert(0,str(SIM))
import run as runner
import audit as audit
assert runner.ROOT==ROOT and runner.pe.OPENROUTER=='https://openrouter.ai/api/v1/chat/completions'
assert sha256(Path(runner.pe.__file__).read_bytes()).hexdigest()==INPUTS['../submissions/r18-paid-eval-2026-12-08/paid_eval.py']

def git(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT)

def pin():
    rev=git('log','--diff-filter=A','-1','--format=%H','--',ARTIFACT).decode().strip()
    assert len(rev)==40
    for name in (ARTIFACT,ARTIFACT[:-3]+'.json','forks/fork_4/dist/gate-v26.json'):
        assert git('show',rev+':'+name)==(ROOT/name).read_bytes()
    g=json.loads((ROOT/'forks/fork_4/dist/gate-v26.json').read_bytes())
    assert g['ok'] and g['artifact_sha256']==PIN
    assert (ROOT/ARTIFACT).stat().st_size==896722
    runner.REVISION=audit.REVISION=rev
    runner.PINS=audit.PINS=PINS
    runner.stage()
    return rev

def prior():
    all_data=json.loads(lzma.decompress((SIM/'evidence.json.xz').read_bytes()))
    records={}
    for batch in all_data.values():
        reference,digest=batch['plan']['pins']['f4v20']
        assert reference=='forks/fork_4/agent_v20.py' and sha256((ROOT/reference).read_bytes()).hexdigest()==digest
        for record in batch['records']:
            r=record['result']
            if r['label']!='f4v20':continue
            assert r['task'] not in records
            records[r['task']]=record
    panel=runner.schedule()
    assert len(records)==len(panel)==540
    for c in panel:
        row=records[c['task']]['result']
        assert row.get('wording','observed')==c['wording']
        assert all(row[k]==c[k] for k in ('race','family','mode'))
    assert sum(r['result']['passed'] for r in records.values())==360
    return records

def rehearse():
    # Validate routing, the original cohort, the local proxy and the simulation without any paid call.
    path=ROOT/'forks/fork_4/dist/agent.py'
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==PIN and raw==(ROOT/'forks/fork_4/agent.py').read_bytes()
    prior()
    with tempfile.TemporaryDirectory() as work:
        d=Path(work)
        (d/'actions').mkdir()
        budget=runner.pe.Budget(1,160)
        code=compile(raw,str(path),'exec',dont_inherit=True)
        for case in runner.schedule()[:6]:
            row=runner.run_one(LABEL,code,case,d,budget,None)
            assert not row['error'] and row['charged']==0 and row['calls']>0
        assert budget.spent==0 and not budget.refused
        print('540 paired inputs, six offline episodes, zero spend',budget.calls)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=['rehearse','dry',*BATCHES])
    parser.add_argument('location',nargs='?',type=Path)
    parser.add_argument('--key-file',type=Path)
    args=parser.parse_args()
    if args.stage=='rehearse':return rehearse()
    paid=args.stage in BATCHES
    if not args.location or paid!=bool(args.key_file):parser.error('Supply a run directory and a key file only for paid stages.')
    folder=args.location.resolve()
    assert ROOT not in folder.parents and folder!=ROOT
    folder.mkdir(exist_ok=True,mode=0o700,parents=True)
    name=args.stage
    if (folder/name).exists():raise SystemExit('Existing stage. Refusing to duplicate episodes.')
    begin,stop,workers,cap=BATCHES.get(name,BATCHES['pilot'])
    rev=pin()
    prior()
    if name=='main':
        d=folder/'pilot'
        plan=audit.read(d/'plan.json')
        settled=audit.read(d/'settled.json')
        pilot=audit.lines(d/'episodes.jsonl')
        assert len(pilot)==6 and {x['task'] for x in pilot}==set(plan['tasks']) and plan['commit']==rev
        assert not settled['refused'] and settled['total']<=plan['cap']==1
        assert all(not x['error'] and not x['crashes'] for x in pilot)
        assert any(row.get('status')==200 and row.get('cost_reported') for row in audit.lines(d/'calls.jsonl'))
    argv=['run.py',str(folder/name),'--start',str(begin),'--stop',str(stop),'--workers',str(workers),'--cap',str(cap)]
    if paid:
        assert sum(x[3] for x in BATCHES.values())==15
        argv.extend(['--paid','--key-file',str(args.key_file)])
    with patch.object(sys,'argv',argv):
        runner.main()

if __name__=='__main__':main()

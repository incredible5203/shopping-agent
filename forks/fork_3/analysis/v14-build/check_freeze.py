"""Verify retained bytes, build ledger and independent decisions without running the agent."""
from hashlib import sha256
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
SNAPSHOT=FORK/'candidates/v14'
PIN='4e6e2dd5d153eb65bddfef064586c4a4f7a69a95a6e5c9cd8e57e4e6dbb29b63'
read=lambda p: json.loads(p.read_bytes())


def check():
    record=read(SNAPSHOT/'record.json')
    payload=(SNAPSHOT/'agent.py').read_bytes()
    assert __debug__ and sha256(payload).hexdigest()==PIN==record['sha256']
    assert len(payload)==record['bytes']==899149<900000
    compile(payload.decode('utf-8'),'agent.py','exec')
    assert record['completed_version_record'] is None and not record['submissions']
    assert record['release_status_at_designation']=='on hold' and not record['paid_runs_for_this_artifact']
    for path,expected in record['evidence'].items():
        assert sha256((FORK/path).read_bytes()).hexdigest()==expected,path
    assert (HERE/'out/build.txt').read_text().splitlines()[-1]==f'R {len(payload)} {PIN}'
    gate=read(HERE/'out/gate/gate.json')
    assert gate['ok'] and gate['artifact_sha256']==PIN and gate['artifact_bytes']==len(payload)
    for name in ('extras','inheritance'):
        assert (HERE/'out/gate'/(name+'.txt')).read_text().strip().endswith('PASS')
    assert 'added or changed but never reached: 0 []' in (HERE/'out/gate/source.txt').read_text()
    summary=read(HERE/'out/summary.json')
    assert summary['sha256']==PIN and summary['release']=='HOLD'
    assert summary['history']['ordinary']['retained']==441
    assert read(HERE/'audit/summary.json')['candidate']==PIN
    assert read(HERE/'out/interfaces.json')['engine_sha256']['v14_final']==PIN
    assert read(HERE/'out/methods.json')['missing']==[]
    print('Local snapshot verified',len(payload),PIN,'release HOLD')


if __name__=='__main__':
    check()

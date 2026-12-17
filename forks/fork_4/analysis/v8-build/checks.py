"""Exercise each committed-source or generated build path through the existing offline checks."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
PLAN=HERE.parent/'v8-plan'
sys.path.insert(0,str(PLAN))
import preserve as p
from capacity import FORK, read, info, git

BASE='962eb37062706cadd3dc4506469c8bdef97c99c6'
SOURCE='b32ebe23801326409039d9f8a505e4facd3e85bf'
PIN='8ae0961b2a748142b5e4e01f35da8ea02c08a3129d6a930beecd5d27b574826f'
LAB=Path('/tmp/oro-f4-v1/v8-build')
FILES={'source':FORK/'agent.py','distribution':FORK/'dist/agent.py'}

def target(label):
    path=FILES[label]
    raw=path.read_bytes()
    assert __debug__ and info(raw.decode('utf-8'))==dict(bytes=828657,sha256=PIN,usable=71342)
    assert raw==git(SOURCE,'agent.py') and sha256(raw).hexdigest()==read(PLAN/'trial.json')['sha256']
    return path,raw

def trace(label):
    path,raw=target(label)
    result=runpy.run_path(str(p.PREV/'trace.py'))['trace'](path)
    prior=read(p.PREV/'out/trace-source.json')
    prior['sha256']=PIN
    saved=0
    for name,row in result['post_attempt'].items():
        old=prior['post_attempt'][name]
        if old['exit_held']:
            assert row['requests']<=old['requests']
            saved+=old['requests']-row['requests']
            old['requests']=row['requests']
    assert saved==30 and result==prior and raw==path.read_bytes()
    summary=dict(methods=result['observed'],cases=len(result['execution']),
                 post_attempt=len(result['post_attempt']),equivalent=True,held_requests_saved=saved)
    record=dict(file=label,test='trace',sha256=PIN,result=summary)
    dest=LAB/label/label
    dest.mkdir(exist_ok=True,parents=True)
    (dest/'trace.json').write_text(json.dumps(record,sort_keys=True,indent=2)+'\n')

def collect(label):
    result=p.collect(label)
    expected=read(PLAN/'out/trial.json')['checks']
    for name,row in result['checks'].items():
        if name=='limits':
            assert not row['needs_review'] and row['median_ms']<=20 and row['results']==expected[name]['results']
        else:
            assert row==expected[name],name
    return result

def run(label,op,paid):
    path,raw=target(label)
    with patch.object(p,'target',target),patch.object(p.c,'LAB',LAB):
        if op=='static':
            normalize=runpy.run_path(str(p.PREV/'collect.py'))['originality']
            with patch.object(p.r,'PIN',PIN):
                record=normalize(json.load(sys.stdin))
        elif op=='history':
            import history8
            observed=history8.review(path,paid,'trial')
            old=history8.decisions(FORK/'agent_v7.py')
            observed['decisions']=history8.compare(path,old)
            assert json.loads(json.dumps(observed))==read(PLAN/'history.json')['trial']
            record={k:observed[k] for k in ('sha256','summary','confirmed_before_stop','decisions')}
        elif op=='collect':
            record=collect(label)
        elif op=='trace':
            return trace(label)
        else:
            assert op in p.TESTS
            return p.exercise(label,op,paid)
    assert path.read_bytes()==raw
    print(json.dumps(record,sort_keys=True,indent=2))

if __name__=='__main__':
    run(sys.argv[1],sys.argv[2],Path(sys.argv[3]).resolve() if len(sys.argv)>3 else None)

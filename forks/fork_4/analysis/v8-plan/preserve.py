"""Run the v7 checks in isolated interpreters with the actual selected treatment."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import capacity as c
PREV=c.HERE.parent/'v7-build'
sys.path.insert(0,str(PREV))
import revision as r

TESTS=('panels','prefixes','interactions','decisions','limits','matrix','trace')
FILES={'source':c.FORK/'agent.py','distribution':c.FORK/'dist/agent.py',
       'control':c.FORK/'agent_v7.py','trial':c.LAB/'trial.py'}

def target(label):
    path=FILES[label]
    raw=path.read_bytes()
    assert __debug__ and len(raw)<900000 and raw.decode().encode()==raw
    if label=='trial':
        assert sha256(raw).hexdigest()==c.read(c.HERE/'trial.json')['sha256']
    elif label=='control':
        assert raw==c.control().encode()
    else:
        assert raw==c.reduced().encode()
    return path,raw

def exercise(label,op,paid):
    path,raw=target(label)
    name='distribution' if label=='distribution' else 'source'
    folder=c.LAB/label
    folder.mkdir(parents=True,exist_ok=True)
    pin=sha256(raw).hexdigest()
    api=runpy.run_path(str(PREV/'check.py'))
    if op=='trace':
        result=runpy.run_path(str(PREV/'trace.py'))['trace'](path)
        prior=dict(c.read(PREV/'out/trace-source.json'),sha256=pin)
        delta=0
        if label=='trial':
            for k,case in result['post_attempt'].items():
                old=prior['post_attempt'][k]
                if old['exit_held']:
                    assert case['requests']<=old['requests']
                    delta+=old['requests']-case['requests']
                    old['requests']=case['requests']
        assert result==prior
        data=dict(file=name,test=op,sha256=pin,result=dict(methods=result['observed'],
                  cases=len(result['execution']),post_attempt=len(result['post_attempt']),
                  equivalent=True,held_requests_saved=delta))
        (folder/name).mkdir(exist_ok=True)
        (folder/name/'trace.json').write_text(json.dumps(data,sort_keys=True,indent=2)+'\n')
    else:
        make=r.revised
        def select(arm=r.ARM):
            return raw.decode() if arm==r.ARM else make(arm)
        with patch.dict(api['run'].__globals__,LAB=folder),patch.multiple(r,FILES=(path,path),revised=select):
            api['run'](name,op,paid)
    assert raw==path.read_bytes()

def collect(label):
    path,raw=target(label)
    pin=sha256(raw).hexdigest()
    name='distribution' if label=='distribution' else 'source'
    out={}
    base=c.read(PREV/'out/source.json')
    for test in TESTS:
        item=c.read(c.LAB/label/name/(test+'.json'))
        assert item['file']==name and item['sha256']==pin and item['test']==test
        row=item['result']
        if test=='trace':
            assert row['equivalent']
        elif test=='limits':
            assert row['results']==base[test]['results'] and not row['needs_review'] and row['sha256']==pin
        else:
            assert row['equal_except_verified_file_identity']
            old=base[test]
            if test=='prefixes':
                assert row['history']==dict(old['history'],sha256=pin)
                assert row['digest']==old['digest'] and row['builder']==old['builder']
            elif test=='panels':
                for key in ('groups','digest','totals','unchanged_extra','unchanged_suites','remaining_vs_v0'):
                    assert row[key]==old[key]
            else:
                assert row['variants']==old['variants']
        out[test]=row
    return dict(label=label,**c.info(raw.decode()),checks=out)

if __name__=='__main__':
    label,op=sys.argv[1:3]
    if op=='static':
        _,raw=target(label)
        normalize=runpy.run_path(str(PREV/'collect.py'))['originality']
        with patch.object(r,'PIN',sha256(raw).hexdigest()):
            print(json.dumps(normalize(json.load(sys.stdin)),sort_keys=True,indent=2))
    elif op=='collect':
        print(json.dumps(collect(label),sort_keys=True,indent=2))
    else:
        assert op in TESTS
        exercise(label,op,Path(sys.argv[3]).resolve() if len(sys.argv)>3 else None)

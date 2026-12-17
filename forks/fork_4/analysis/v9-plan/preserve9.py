"""Run the v8 offline controls on a named disposable v9 candidate."""
import json
import runpy
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v8-build')]
import v9_arms as v
import checks as b

def run(arm,op,paid):
    path=v.write(arm)
    raw=path.read_bytes()
    identity=v.c.info(raw.decode())
    assert identity['usable']>=0
    pin=identity['sha256']
    def target(label):
        assert label=='source' and path.read_bytes()==raw
        return path,raw
    folder=v.LAB/arm
    folder.mkdir(exist_ok=True,parents=True)
    with patch.multiple(b,LAB=folder,PIN=pin),patch.object(b,'target',target),patch.object(b.p,'target',target),patch.object(v.c,'LAB',folder):
        if op=='trace':
            trace=runpy.run_path(str(b.p.PREV/'trace.py'))['trace']
            before=trace(v.write('base'))
            after=trace(path)
            assert before['sha256']==v.PIN and after['sha256']==pin
            assert after['post_attempt']==before['post_attempt']
            added={}
            for key,case in after['execution'].items():
                prior=before['execution'][key]
                assert case['actions']==prior['actions']
                if case!=prior:
                    assert key in ('ordinary/4','ordinary/8') and 'W' in arm
                    counts=prior['methods'].copy()
                    counts['CartGate.simple_view']=1
                    counts['CartGate.direct_result']+=int(bool(set('RDG') & set(arm)))+int('U' in arm)
                    assert dict(prior,methods=counts)==case
                    added[key]=counts
            assert set(after['execution'])==set(before['execution'])
            assert len(added)==(2 if 'W' in arm else 0)
            result=dict(equivalent=True,extra_reader_counts=added,
                        post_attempt=len(after['post_attempt']),cases=len(after['execution']))
            dest=folder/'source/source'
            dest.mkdir(exist_ok=True,parents=True)
            data=dict(file='source',test='trace',sha256=pin,result=result)
            (dest/'trace.json').write_text(json.dumps(data,sort_keys=True,indent=2)+'\n')
        elif op=='history':
            import history8
            observed=history8.review(path,paid,'trial')
            old=history8.decisions(b.FORK/'agent_v7.py')
            observed['decisions']=history8.compare(path,old)
            assert json.loads(json.dumps(observed))==dict(b.read(b.PLAN/'history.json')['trial'],**identity)
            data={k:observed[k] for k in ('sha256','summary','confirmed_before_stop','decisions')}
        elif op=='collect':
            data=b.p.collect('source')
            data['label']=arm
            previous=b.read(b.HERE/'out/source.json')['checks']
            checks=data['checks']
            for name in ('panels','prefixes','matrix','interactions','decisions'):
                assert checks[name]['equal_except_verified_file_identity']
            for name in ('interactions','matrix'):
                for key,value in previous[name]['selected'].items():
                    if key not in identity:
                        assert checks[name]['selected'][key]==value
            assert checks['decisions']['selected']==previous['decisions']['selected']
            assert checks['trace']['equivalent'] and checks['trace']['cases']==27
            assert checks['trace']['post_attempt']==16
        else:
            return b.run('source',op,paid)
    print(json.dumps(data,sort_keys=True,indent=2))

if __name__=='__main__':
    run(sys.argv[1],sys.argv[2],Path(sys.argv[3]).resolve() if len(sys.argv)>3 else None)

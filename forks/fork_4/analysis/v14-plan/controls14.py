"""Reuse earlier controls with a pinned call-count comparison for charge evidence."""
import json
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate14 as v
prior=v.HERE.parent/'v12-plan'
sys.path.insert(0,str(prior))


def trace14(arm):
    sys.path.insert(0,str(v.HERE.parent/'v9-plan'))
    import preserve9 as p
    trace=runpy.run_path(str(p.b.p.PREV/'trace.py'))['trace']
    baseline=trace(v.write('base'))
    assert baseline['sha256']==v.PIN
    assert 'A' in arm
    for label in ('A',arm):
        trial=trace(v.write(label))
        pin=v.c.info(v.variant(label))['sha256']
        assert trial['sha256']==pin and trial['post_attempt']==baseline['post_attempt']
        assert trial['execution'].keys()==baseline['execution'].keys()
        extra={}
        for key,case in baseline['execution'].items():
            if key in ('ordinary/3','ordinary/4','ordinary/8'):
                counts=case['methods'].copy()
                counts['CartGate.simple_view']=counts.get('CartGate.simple_view',0)+1
                case=dict(case,methods=counts)
                extra[key]=counts
            assert trial['execution'][key]==case,key
        assert len(extra)==3
    result=dict(equivalent=True,extra_reader_counts=extra,
                post_attempt=len(trial['post_attempt']),cases=len(trial['execution']))
    dest=v.LAB/arm/'source/source'
    dest.mkdir(exist_ok=True,parents=True)
    data=dict(file='source',test='trace',sha256=pin,result=result)
    (dest/'trace.json').write_text(json.dumps(data,sort_keys=True,indent=2)+'\n')
    print(json.dumps(data,sort_keys=True,indent=2))


def run(arm,task,paid):
    if task=='trace' and 'A' in arm:
        return trace14(arm)
    if task=='matrix':
        import matrix12
        with patch.object(matrix12.controls,'v',v),patch.object(runpy,'run_path',matrix12.load):
            matrix12.controls.run(arm,task,paid)
    else:
        test=runpy.run_path(str(prior/'controls.py'))['run']
        with patch.dict(test.__globals__,v=v):
            test(arm,task,paid)


if __name__=='__main__':
    run(sys.argv[1],sys.argv[2],Path(sys.argv[3]).resolve() if len(sys.argv)>3 else None)

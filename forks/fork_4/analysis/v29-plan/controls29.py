"""Reuse the unchanged v12 controls and the retained matrix loader."""
from pathlib import Path
import runpy,json
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate29 as v
prior=v.HERE.parent/'v12-plan'
sys.path.insert(0,str(prior))


def stable_peer(path):
    from hashlib import sha256
    import build
    for _ in range(4):
        before=sha256(path.read_bytes()).digest()
        result=build.features(path)
        if sha256(path.read_bytes()).digest()==before:return before,result
        print('Recomputing a changing peer',path,file=sys.stderr,flush=True)
    raise AssertionError(path)

def save_scan(arm):
    """Normalize only the ephemeral filename after the shared gate has written its report."""
    report=v.c.read(v.LAB/(arm+'-gate.json'))
    assert report['ok'] and report['artifact_sha256']==v.c.info(v.variant(arm))['sha256']
    assert report['artifact'].startswith('forks/fork_4/analysis/v29-plan/tmp')
    assert all(report[k]==len(v.variant(arm).encode()) for k in ('artifact_bytes','source_bytes'))
    assert (v.LAB/(arm+'.py')).read_text()==v.variant(arm)
    assert (v.c.FORK/'agent.py').read_bytes()==(v.c.FORK/'dist/agent.py').read_bytes()==v.base().encode()
    del report['artifact']
    report.update(disposable=True,arm=arm)
    (v.LAB/(arm+'-scan.json')).write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
    return report


def run(arm,task,paid):
    if task=='scan':
        api=runpy.run_path(str(v.HERE.parent/'v9-plan/scan.py'))
        with patch.dict(api['run'].__globals__,v=v),patch.object(api['prior'],'fingerprint',stable_peer):
            data=api['run'](arm)
        assert data['ok'] and data['artifact_sha256']==v.c.info(v.variant(arm))['sha256']
        saved=save_scan(arm)
        assert saved==data
        return
    if task=='trace':
        # The old trace driver interprets W as its v9 simple_view experiment.
        # Use a neutral name and require exact equality of every original trace.
        test=runpy.run_path(str(prior/'controls.py'))['run']
        write=v.write
        label='trace-'+v.c.info(v.variant(arm))['sha256']
        with patch.dict(test.__globals__,v=v),patch.object(v,'write',lambda key:write(arm if key==label else key)):
            test(label,task,paid)
        report=(v.LAB/label/'source/source/trace.json').read_bytes()
        data=json.loads(report)
        assert not data['result']['extra_reader_counts'] and data['sha256']==v.c.info(v.variant(arm))['sha256']
        target=v.LAB/arm/'source/source/trace.json'
        target.parent.mkdir(exist_ok=True,parents=True)
        target.write_bytes(report)
    elif task=='matrix':
        import matrix12
        with patch.object(matrix12.controls,'v',v),patch.object(runpy,'run_path',matrix12.load):
            matrix12.controls.run(arm,task,paid)
    else:
        test=runpy.run_path(str(prior/'controls.py'))['run']
        with patch.dict(test.__globals__,v=v):
            test(arm,task,paid)


if __name__=='__main__':
    run(sys.argv[1],sys.argv[2],Path(sys.argv[3]).resolve() if len(sys.argv)>3 else None)

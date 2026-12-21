"""Match integrated experiments to every recorded row of their isolated edit counterpart."""
from pathlib import Path
from hashlib import sha256
import runpy,sys,json
J=Path(__file__).parent
S=runpy.run_path(str(J/'score-edits-Codex.py'))
digest=lambda rows:sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def compare(q,arms):
    data=S['unpack'](J/'edits-Codex.json.xz')
    result={}
    for name in arms:
        refname='current' if name in ('current','slim','pay')else 'patch'
        buf=(q/f'arms/{name}.py').read_bytes()
        arm=result[name]=dict(reference=refname,sha256=sha256(buf).hexdigest(),bytes=len(buf),matched=0,panels={})
        for panel in S['panels']:
            d=data[panel]
            ref=d['current']|d[refname]
            rows=S['read'](q/f'{panel}-{name}.json')
            issues=[k for k in ref if ref[k]!=rows.get(k)]
            assert set(rows)==set(ref)and not issues,(name,panel,len(issues),issues[:4])
            arm['matched']+=len(rows)
            arm['panels'][panel]=dict(rows=len(rows),sha256=digest(rows))
        assert arm['matched']==1410
        print(name,arm['matched'],'matched',refname,flush=True)
    return result
if __name__=='__main__':
    assert __debug__ and sys.flags.isolated
    if sys.argv[1:] == ['--archive']:
        data=S['unpack'](J/'edits-Codex.json.xz')
        records=S['read'](J/'integrated-edits-Codex.json')
        assert set(records)=={'slim','pay','edit','together'}
        for name,arm in records.items():
            ref='current' if name in ('slim','pay')else 'patch'
            assert arm['reference']==ref and arm['matched']==1410
            assert set(arm['panels'])==set(S['panels'])
            for panel,row in arm['panels'].items():
                rows=data[panel]['current']|data[panel][ref]
                assert row==dict(rows=len(rows),sha256=digest(rows))
        print('Four integrated edit comparisons verified')
    else:
        q=Path(sys.argv[1])
        result=compare(q,sys.argv[2:])
        if set(result)=={'slim','pay','edit','together'}:
            (q/'integrated-edits-Codex.json').write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')

"""Measure whether a second waiver can clear an empty hold without permission."""
from pathlib import Path
import sys,runpy,json,lzma
J=Path(__file__).parent
H=runpy.run_path(str(J/'ceiling-check-Codex.py'))
R=H['H']
panels=('words','speech','controls','schedule','novel','envelope','authority')
def main(q,v,mode):
    f=q/'ceiling-repeat-Codex.json.xz'
    s=R['sources'](v,['repeat'])['repeat'].encode()
    report=dict(bytes=len(s),sha256=R['sha'](s),panels={})
    changes={}if mode=='build'else H['R']['unpack'](f)
    for name in panels:
        archive=q/f'ceiling-{name}-Codex.json.xz'
        inputs=R['norm'](R['specs'](name))
        d=H['R']['unpack'](archive)
        summary=H['read'](archive.with_suffix(''))
        assert summary['archive']==R['sha'](archive.read_bytes())
        assert summary['inputs']==R['sha'](R['pack'](inputs))
        a=d.get('base')or H['reference'](name,inputs)
        patch=a|d['delta']['patch']
        if mode=='build':
            current=H['read'](q/f'{name}-repeat.json')
            changes[name]={k:r for k,r in current.items()if r!=patch[k]}
        rows=patch|changes[name]
        assert rows.keys()==inputs.keys()
        if mode=='build':assert current==rows
        data=report['panels'][name]=dict(v89=H['score'](name,a,rows,inputs)['total'],over_patch=H['score'](name,patch,rows,inputs))
        print(name,data['v89']['correct'],data['over_patch']['gains'],data['over_patch']['losses'],len(data['over_patch']['exceptions']),flush=True)
    assert changes.keys()==set(panels)
    if mode=='build':f.write_bytes(lzma.compress(R['pack'](changes),preset=2))
    report['archive']=R['sha'](f.read_bytes())
    if mode=='build':f.with_suffix('').write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
    else:assert mode=='verify' and report==H['read'](f.with_suffix(''))
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])

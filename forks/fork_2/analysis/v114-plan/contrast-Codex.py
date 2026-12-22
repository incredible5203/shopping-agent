"""Trace all differences in the narrower authorization trial, using the same full profile oracle."""
from pathlib import Path
import runpy,lzma,json,sys
K=Path(__file__).resolve().parent
C=runpy.run_path(str(K/'causes-Codex.py'))
R=C['R']
load,pack,sha=[C[k] for k in ('load','pack','sha')]
def main(q,out):
    old=load(K.parent/'v113-build/combined-Codex.json.xz')
    changes=load(K/'selected-revisions-Codex.json.xz')
    a=R['api']('office')['FIX']['load']
    groups=R['U']['groups']()
    assert groups==old['inputs']
    rows={}
    for arm in ('base','selected'):
        path=q/f'arms/{arm}.py'
        assert sha(path.read_bytes())==json.loads((q/'meta.json').read_bytes())[arm]['sha256']
        pair=a(str(path));events=C['watch'](pair)
        for group,cases in changes.items():
            for key,trial in cases.items():
                case=groups[group][key]
                prev=old['delta']['selected'][group].get(key,old['base'][group][key])
                events.clear()
                visit=json.loads(pack(R['api'](group)['visit'](pair,case)))
                record=R['profile'](group,case,visit)
                expected=prev if arm=='base'else trial
                assert record==expected,(arm,group,key,[(k,record[k],expected[k])for k in record if record[k]!=expected[k]])
                rows.setdefault(group+'/'+key,{})[arm]=dict(events=list(events),profile=record,visit=visit)
    assert len(rows)==280
    b=lzma.compress(pack(rows),preset=3)
    (out/'contrast-Codex.json.xz').write_bytes(b)
    (out/'contrast-Codex.json').write_text(json.dumps(dict(archive=sha(b),count=len(rows)),sort_keys=True,indent=1)+'\n')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))

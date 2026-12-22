"""Preserve actual contact, preparation and cancellation evidence in all literal intervals."""
from pathlib import Path
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
B=J.parent/'v97-build'
I=runpy.run_path(str(J/'implement-Codex.py'))
R=runpy.run_path(str(B/'interval-Codex.py'))
M,pack,sha=[R[k]for k in ('M','pack','sha')]
def check(q):
    p=q/'arms/bundle110.py'
    assert sha(p.read_bytes())==I['PIN']
    pair=M['FIX']['load'](str(p))
    raw=(B/'interval-Codex.json.xz').read_bytes()
    assert sha(raw)==I['read'](B/'interval-Codex.json')['archive']
    old=json.loads(lzma.decompress(raw))
    cases=dict(R['cases']())
    assert json.loads(pack(cases))==old['cases']
    out={}
    for k,c in sorted(cases.items(),reverse=True):
        t=M['visit'](pair,c)
        faults=M['issues'](c,t)
        assert not faults and not t['result']['paid']and t['contacts']==c['prompts']
        out[k]=[faults,t['result'],len(t['actions']),sha(pack(t))]
    assert len(out)==216 and json.loads(pack(out))==old['rows']['pair97']
    (q/'interval.json').write_bytes(pack(dict(program=I['PIN'],visits=len(out),observed=sha(pack(out)))))
    print('Literal intervals',len(out))
if __name__=='__main__':check(Path(sys.argv[1]))

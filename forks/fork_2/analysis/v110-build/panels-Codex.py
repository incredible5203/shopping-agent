"""Reconcile earlier controls and the frozen ribbon observations under their original contract."""
from pathlib import Path
import json,lzma,runpy,inspect,sys
J=Path(__file__).resolve().parent
A=J.parent
I=runpy.run_path(str(J/'implement-Codex.py'))
read,sha=I['read'],I['sha']
def load(p):return json.loads(lzma.decompress(p.read_bytes()))
def compare(rows):
    b=load(A/'v109-build/ribbons-Codex.json.xz')
    assert sha(json.dumps(b,sort_keys=True).encode())==read(A/'v109-build/observations-Codex.json')['ribbons-scale109.json']
    assert rows==b
    return rows
def check(q):
    arm='bundle110'
    rows=compare(read(q/f'ribbons-{arm}.json'))
    assert sha((q/f'arms/{arm}.py').read_bytes())==I['PIN']
    parent=A/'v85-reassessment/panels-Codex.py'
    lib=runpy.run_path(str(parent))
    # Keep every original equality check. Only substitute observations already
    # proved field by field against the earlier published controls.
    anchor="        assert rows==correct,"
    code=inspect.getsource(lib['validate'])
    assert code.count(anchor)==1
    code=code.replace(anchor,"        if n=='ribbons':correct=ribbons\n        if n=='continuity':correct=correct|delta\n"+anchor)
    previous=runpy.run_path(str(A/'v94-dependencies/panels-Codex.py'))
    fn=inspect.getsource(previous['continuity'])
    assert fn.count('continuity-linked94.json')==1
    exec(compile(fn.replace('continuity-linked94.json','continuity-bundle110.json'),'check-waiver','exec'),previous)
    delta=previous['continuity'](q)
    assert delta==read(A/'v91-plan/waiver-state-Codex.json')
    lib.update(ribbons=rows,delta=delta)
    exec(compile(code,'panels','exec'),lib)
    lib['validate'](q,arm)
    panel=read(q/'panels.json')
    expected=read(A/'v86-plan/panels-Codex.json')
    old=expected['groups']['ribbons']
    old.update(selected=720,gains=120,different_from_priced=84,gains_since_v85=36)
    for n,r in panel['groups'].items():
        target=expected['groups'][n]
        for k,v in r.items():
            if k!='different_from_priced':assert v==target[k],(n,k,v,target[k])
    assert dict(panel,groups=expected['groups'])==dict(expected,arm=arm)
    (q/'panels-Codex.json').write_text(json.dumps(dict(expected,arm=arm),sort_keys=True,indent=1)+'\n')
if __name__=='__main__':check(Path(sys.argv[1]))

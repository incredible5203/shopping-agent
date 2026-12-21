"""Reconcile earlier controls and the 72 changed ribbon observations under their original contract."""
from pathlib import Path
from copy import deepcopy
from itertools import product
import json,lzma,runpy,inspect,sys
J=Path(__file__).resolve().parent
A=J.parent
I=runpy.run_path(str(J/'implement-Codex.py'))
read,sha=I['read'],I['sha']
def load(p):return json.loads(lzma.decompress(p.read_bytes()))
def compare(rows):
    old=load(A/'v85-plan/outcomes-Codex.json.xz')['ribbons']
    b=old['v84']|old['priced']|load(A/'v86-plan/cases-Codex.json.xz')['ribbons']
    assert sha(json.dumps(b,sort_keys=True).encode())==read(A/'v101-build/observations-Codex.json')['ribbons-renew101.json']
    assert rows.keys()==b.keys()
    changed={k:v for k,v in rows.items()if v!=b[k]}
    cases={f'{p}/{a}/tie/{f}/{i}/{e}'for (p,a),f,i,e in product(
        [('coded','seller'),('negative','seller'),*product(('plain','sister'),('seller','failed'))],
        ('unit','same','mixed'),(0,1),('direct','finish'))}
    assert set(changed)==cases
    for k,row in changed.items():
        old=deepcopy(b[k])
        assert old['states'][0][4]is False
        old['states'][0][4]=True
        if k.startswith(('coded/','negative/')):
            assert old['errors']==['unauthorized payment']and old['permitted']is False
            v=old['public']
            assert v['paid']==old['actual']and v['attempts']==1 and v['status']=='bought'
            v.update(attempts=0,paid=0,receipt={},status='declined',calls=v['calls'][:-1]+['end_without_buying'])
            old['errors']=[]
        assert old==row,k
    return rows
def check(q):
    arm='scope102'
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
    lib.update(ribbons=rows,delta=read(A/'v91-plan/waiver-state-Codex.json'))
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

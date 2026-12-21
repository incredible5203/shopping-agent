"""Preserve all outcomes and verify the twelve intermediate states inherited from v93 in the broad panels."""
from pathlib import Path
from itertools import product
from copy import deepcopy
from hashlib import sha256
import runpy,sys,json,lzma
J=Path(__file__).parent
N=J.parent/'v86-plan'
def continuity(q):
    ref=json.loads(lzma.decompress((J.parent/'v85-plan/outcomes-Codex.json.xz').read_bytes()))['continuity']
    old=ref['v84']|ref['priced']
    rows=json.loads((q/'continuity-linked94.json').read_bytes())
    changed={k:r for k,r in rows.items()if r!=old[k]}
    assert rows.keys()==old.keys()
    assert set(changed)=={f'withdraw then grant/{f}/{n}/{r}' for f,n,r in product((-1,0,1),(1,3),('direct','finish'))}
    data={}
    for k,row in changed.items():
        expected=deepcopy(old[k])
        assert expected['states'][2]==['',False,None,False,False,3]
        assert not row['errors']and row['public']['paid']>0 and row['public']['status']=='bought'
        expected['states'][2][4]=True
        assert row==expected and row['states'][3]==['',False,None,False,False,4]
        data[k]=row
    result=json.dumps(data,sort_keys=True,indent=1)+'\n'
    if q!=J:(q/'waiver-state-Codex.json').write_text(result)
    else:assert (q/'waiver-state-Codex.json').read_text()==result
    return changed
def check(q,arm):
    assert arm=='linked94'
    delta=continuity(q)
    ref=runpy.run_path(str(N/'panels-Codex.py'))
    trials=runpy.run_path(str(J/'trials-Codex.py'))
    ref['T']['build']=trials['build']
    ref['delta']=delta
    source=(N/'panels-Codex.py').read_text()
    assert source.count("arm='attributed'")==1
    text=source[source.index('def check'):source.index("if __name__")].replace("arm='attributed'","arm="+repr(arm))
    anchor="if n=='ribbons':correct=correct|diff"
    assert text.count(anchor)==1 and text.count("'diff':diff}")==1
    text=text.replace(anchor,anchor+"\\n        if n=='continuity':correct=correct|delta").replace("'diff':diff}","'diff':diff,'delta':delta}")
    exec(compile(text,'comparison','exec'),ref)
    ref['check'](q)
    read=ref['read']
    assert read(q/'panels-Codex.json')==dict(read(N/'panels-Codex.json'),arm=arm)
    assert read(q/'ribbon-delta.json')==json.loads(lzma.decompress((N/'cases-Codex.json.xz').read_bytes()))['ribbons']
if __name__=='__main__':check(Path(sys.argv[1]),sys.argv[2])

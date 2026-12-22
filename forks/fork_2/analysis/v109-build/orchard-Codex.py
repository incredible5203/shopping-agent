"""The archive contains both spellings and the tested quantity-map treatment."""
from pathlib import Path
from collections import Counter
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
A=J.parent
I=runpy.run_path(str(J/'implement-Codex.py'))
read,sha=I['read'],I['sha']
S=runpy.run_path(str(A/'v87-plan/spelling-Codex.py'))
R=S['R']
def unpack(path):return json.loads(lzma.decompress(path.read_bytes()))
def digest(rows):return sha(json.dumps(rows,sort_keys=True).encode())
def compare(q=None):
    old=read(A/'v94-plan/retention-shops.json')
    ref=unpack(A/'v87-plan/spelling-Codex.json.xz')
    tree=unpack(A/'v86-build/orchard-Codex.json.xz')['rows']['v86']
    prior=ref['rows']['together']
    assert digest(tree)==old['orchard']['sha256']and digest(prior)==old['spelling']['sha256']
    expected={k:prior[k.replace('word/','digit/')]for k in prior}
    assert expected==ref['rows']['both']
    if q is not None:
        original=R["contracts"]()
        spelling=S["contracts"]()
        for path,pin,rows in [(I['F']/'agent_v108.py',I['BASE'],prior),(q/'arms/scale109.py',I['PIN'],expected)]:
            assert sha(path.read_bytes())==pin
            pair=R['FIX']['load'](str(path))
            for cs,baseline in [(original,tree),(spelling,rows)]:
                observed={k:R['visit'](pair,c)for k,c in cs.items()}
                assert json.loads(json.dumps(observed))==baseline,(path,len(cs),len(baseline))
    result=Counter()
    for k,x in prior.items():
        t=expected[k]
        a,b=set(x['errors']),set(t['errors'])
        assert b<=a and (not a or not b or a==b)
        if b==a:assert t==x or dict(t,stages=x['stages'])==x
        assert t['questions']==x['questions'] if 'questions'in t else True
        assert all(v<=x['effort'][f]for f,v in t['effort'].items())
        result.update(n=1,changed=t!=x,before=not a,correct=not b,prevented='unauthorized payment'in a-b,
            edits='unauthorized edit'in a-b,charges='unauthorized payment'in b,missed='missed order'in b)
    assert result==dict(n=560,changed=280,before=360,correct=480,prevented=80,edits=40,charges=40,missed=40)
    return dict(control=I['BASE'],program=I['PIN'],orchard=old['orchard'],spelling=result,before=digest(prior),after=digest(expected))
if __name__=='__main__':
    q=Path(sys.argv[1])
    v=compare(q)
    print(v)
    (q/'retention-shops.json').write_text(json.dumps(v,sort_keys=True,indent=1)+'\n')

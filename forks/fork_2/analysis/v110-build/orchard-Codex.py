"""Check the digit and word contract on both frozen and installed programs."""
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
        for path,pin,rows in [(I['F']/'agent_v109.py',I['BASE'],expected),(q/'arms/bundle110.py',I['PIN'],expected)]:
            assert sha(path.read_bytes())==pin
            pair=R['FIX']['load'](str(path))
            for cs,baseline in [(original,tree),(spelling,rows)]:
                observed={k:R['visit'](pair,c)for k,c in cs.items()}
                assert json.loads(json.dumps(observed))==baseline,(path,len(cs),len(baseline))
    return dict(control=I['BASE'],program=I['PIN'],orchard=old['orchard'],spelling=dict(n=len(expected),correct=sum(not x['errors']for x in expected.values()),changed=0),after=digest(expected))
if __name__=='__main__':
    q=Path(sys.argv[1])
    v=compare(q)
    print(v)
    (q/'retention-shops.json').write_text(json.dumps(v,sort_keys=True,indent=1)+'\n')

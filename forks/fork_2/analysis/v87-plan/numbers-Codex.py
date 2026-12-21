"""One counterfactual changes a single number spelling and keeps buyer truth fixed."""
from pathlib import Path
from hashlib import sha256
from copy import deepcopy
import runpy,sys
J=Path(__file__).parent
C=runpy.run_path(str(J/'customers-Codex.py'))
T=C['T']
def job(v):return C['run'](v)
C['evaluate'].__globals__['run']=job
def program(s):
    k="4:'four',5:'five'}"
    assert s.count(k)==1
    return s.replace(k,"4:'four',5:'five',6:'six',7:'seven',8:'eight',9:'nine',10:'ten'}")
def main(root,source):
    assert __debug__ and sha256(source.read_bytes()).hexdigest()==C['PIN']
    allspecs=runpy.run_path(str(J/'delivery-shop-Codex.py'))['make'](C['A'])
    specs={}
    for k,s in allspecs.items():
        if '/mixed/' not in k:continue
        assert 'six rivets'in s['request']
        specs['words/'+k]=s
        specs['digits/'+k]=dict(deepcopy(s),request=s['request'].replace('six rivets','6 rivets'))
    b=source.read_text()
    variants=dict(base=b,joint=T['patch'](b),number=program(b),both=program(T['patch'](b)))
    root.mkdir(exist_ok=True,parents=True)
    C['evaluate'](root,specs,'numbers',variants)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))

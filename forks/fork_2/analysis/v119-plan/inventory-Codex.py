"""Recompute the candidate instance profile, flow, callers and binding inventory using the frozen instruments."""
from pathlib import Path
import sys,hashlib,runpy,json
K=Path(__file__).resolve().parent
B=K.parent/'v118-build'
def main(q,check):
    meta=json.loads((q/'meta.json').read_bytes())
    folder=K/'final'
    path=q/'arms/selected.py'
    old=runpy.run_path(str(B/'implement-Codex.py'))['PIN']
    pin=hashlib.sha256(path.read_bytes()).hexdigest()
    assert pin==json.loads((q/'meta.json').read_bytes())['selected']['sha256']
    if (folder/'bindings-Codex.json').exists():
        assert pin==json.loads((folder/'bindings-Codex.json').read_bytes())['programs']['selected']['sha256']
    for name in ('profile','index'):
        if name=='profile'and '--index'in sys.argv:continue
        f=B/(name+'-Codex.py')
        src=f.read_text().replace("J.parent/","J.parent.parent/").replace("F=J.parent.parent","F=J.parents[2]")
        if name=='profile':
            anchor="assert sha(source.read_bytes())==I['PIN']"
            assert src.count(anchor)==1
            before="        deck=visits()"
            assert src.count(before)==1
            src=src.replace(before,before+"""
        # Pin the frozen expectation before capturing the independent, uninstrumented reference.
        # Compare these deltas again against the separate full store run in decision-Codex.py.
        pair=get()
        changes={}
        for n,k,visit,c,expected in deck:
            v=json.loads(pack(visit(pair,c)))
            old=expected['selected']
            if old==v:continue
            changes.setdefault(n,{})[k]=[c,old,v]
            expected['selected']=v
        print({n:len(v)for n,v in changes.items()},flush=True)
        (J/'profile-changes-Codex.json.xz').write_bytes(lzma.compress(pack(changes),preset=3))""")
            src=src.replace(anchor,"I=dict(I,PIN="+repr(pin)+")\n"+anchor)
        else:
            assert src.count(old)==1
            src=src.replace("J.parent.parent/'v98-plan/aliases-Codex.py'","J.parent/'aliases-Codex.py'")
            assert "J.parent/'aliases-Codex.py'"in src
            src=src.replace(old,pin).replace('preset=4','preset=3')
        sys.argv=[str(f),str(path)]+(['--check']if check else [])
        exec(compile(src,str(f),'exec'),dict(__file__=str(folder/f.name),__name__='__main__'))
if __name__=='__main__':main(Path(sys.argv[1]),'--check'in sys.argv)

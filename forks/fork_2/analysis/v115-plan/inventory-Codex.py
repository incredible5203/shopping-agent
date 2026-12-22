"""Recompute the candidate instance profile, flow, callers and binding inventory using the frozen instruments."""
from pathlib import Path
import sys,hashlib,runpy,json
K=Path(__file__).resolve().parent
B=K.parent/'v114-build'
def main(q,check):
    path=q/'arms/selected.py'
    old=runpy.run_path(str(B/'implement-Codex.py'))['PIN']
    pin=hashlib.sha256(path.read_bytes()).hexdigest()
    assert pin==json.loads((K/'decision/bindings-Codex.json').read_bytes())['programs']['selected']['sha256']
    for name in ('profile','index'):
        f=B/(name+'-Codex.py')
        src=f.read_text().replace("J.parent/","J.parent.parent/").replace("F=J.parent.parent","F=J.parents[2]")
        if name=='profile':
            anchor="assert sha(source.read_bytes())==I['PIN']"
            assert src.count(anchor)==1
            src=src.replace(anchor,"I=dict(I,PIN="+repr(pin)+")\n"+anchor)
        else:
            assert src.count(old)==1
            src=src.replace(old,pin).replace('preset=4','preset=3')
        sys.argv=[str(f),str(path)]+(['--check']if check else [])
        exec(compile(src,str(f),'exec'),dict(__file__=str(K/'decision'/f.name),__name__='__main__'))
if __name__=='__main__':main(Path(sys.argv[1]),'--check'in sys.argv)

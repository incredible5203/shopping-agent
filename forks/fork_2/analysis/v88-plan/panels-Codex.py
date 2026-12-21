"""Reconcile against the accepted v86 results with no extra differences authorized."""
from pathlib import Path
import runpy,sys,json,lzma
J=Path(__file__).parent
N=J.parent/'v86-plan'
def check(q,arm):
    assert arm in ('paired88','terms88','final88')
    ref=runpy.run_path(str(N/'panels-Codex.py'))
    trials=runpy.run_path(str(J/'trials-Codex.py'))
    ref['T']['build']=trials['build']
    source=(N/'panels-Codex.py').read_text()
    assert source.count("arm='attributed'")==1
    exec(compile(source[source.index('def check'):source.index("if __name__")].replace("arm='attributed'","arm="+repr(arm)),'comparison','exec'),ref)
    ref['check'](q)
    read=ref['read']
    assert read(q/'panels-Codex.json')==dict(read(N/'panels-Codex.json'),arm=arm)
    assert read(q/'ribbon-delta.json')==json.loads(lzma.decompress((N/'cases-Codex.json.xz').read_bytes()))['ribbons']
if __name__=='__main__':check(Path(sys.argv[1]),sys.argv[2])

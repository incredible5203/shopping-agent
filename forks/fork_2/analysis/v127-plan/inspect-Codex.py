"""Compare an added seller read, a strict veto, and the two together at the existing fixture boundary."""
from pathlib import Path
import runpy,sys
K=Path(__file__).resolve().parent
A=K.parent
T=runpy.run_path(str(A/'v121-plan/replay-Codex.py'))['T']
def main(q,z):
    edits=[
        ("title='air'if fresh else'conditions'","title='inspect-air'if fresh else'inspect-conditions'"),
        ("arm='joined'if mode=='lookup'else mode","arm='base'"),
        ("if ident not in s.full and s.left()>3:","if mode!='veto'and ident not in s.full and s.left()>3:"),
        ("if not all(s.need_holds(ident,x,True)for x in needs):return None","if mode!='read'and not all(s.need_holds(ident,x,True)for x in needs):return None"),
        ("if mode=='lookup':cls.act=lookup","if mode!='base':cls.act=lookup"),
        ("if old and mode=='base':assert v==old[key],key","assert not old or key in old"),
        ("programs={a:meta['joined'if a=='lookup'else a]for a in rows}","programs={'base':meta['base']}")]
    env=T['adapt'](A/'v119-plan/conditions-Codex.py',edits)
    for fresh in (False,True):
        for rev in (False,True):env['study'](q,z,['read','veto','lookup'],fresh,rev)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))

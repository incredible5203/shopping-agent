"""Respect a closing quote before a new buyer sentence. Never treat quoted words as a new sentence."""
from pathlib import Path
import runpy,sys
K=Path(__file__).resolve().parent
A=runpy.run_path(str(K/'approved-Codex.py'))
T=A['T']
def build(q,r):
    base,share=[(q/f'arms/{n}.py').read_text()for n in ('base','share')]
    assert T['V']['sha'](base.encode())==T['PIN']and T['compact'](base)==share
    def confirm(terms):
        return T['once'](A['change'](share,terms),'(^|[.!?] )(now )?',r'(^|[.!?]["”]? )(now )?')
    reply=confirm(True)
    money=A['D']['money']
    result=T['write'](r,dict(base=base,share=share,hold=confirm(False),terms=A['S']['classify'](share,'terms'),
                             reply=reply,exact=money(share,'exact'),combined=money(reply,'exact')))
    assert result['combined']['room']>=0
    return result
if __name__=='__main__':build(*map(Path,sys.argv[1:]))

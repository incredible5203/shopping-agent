"""Narrow postponement to adverse clauses. A fresh personal decision can follow reported speech."""
from pathlib import Path
import runpy,sys
K=Path(__file__).resolve().parent
A=runpy.run_path(str(K/'approved-Codex.py'))
T=A['T']
def classify(share,terms):
    s=A['change'](share,terms)
    for a,b in [
        ('(^|[.!?] )(now )?',r'(^|[.!?]["”]? |, but )(now )?'),
        ('have |only |am |might |never |will |','have (not|yet|a question)|only |am (not|still|deciding)|might |never |will |may |'),
        ('not |no |just |this is |we may |hold on','not |no (?!problem)|just |this is |we may |hold on|give me '),
        (r'(the|my) \w+ (said|approves|wants|should) ',r'(the|my|our) \w+ (said|approves|wants|should)\b'),
        (r'|^my \w+ approves$',r'|\bundecided\b')]:
        s=T['once'](s,a,b)
    return s
def build(q,r):
    base,share=[(q/f'arms/{n}.py').read_text()for n in ('base','share')]
    assert T['V']['sha'](base.encode())==T['PIN']and T['compact'](base)==share
    reply=classify(share,True)
    money=A['D']['money']
    result=T['write'](r,dict(base=base,share=share,hold=classify(share,False),terms=A['S']['classify'](share,'terms'),
                             reply=reply,exact=money(share,'exact'),combined=money(reply,'exact')))
    assert result['combined']['room']>=0
    return result
if __name__=='__main__':build(*map(Path,sys.argv[1:]))

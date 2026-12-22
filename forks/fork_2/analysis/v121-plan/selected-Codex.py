"""Retain only demonstrated hesitation and acknowledgment responses. A permitted preparation still releases edits."""
from pathlib import Path
import runpy,sys
J=Path(__file__).resolve().parent
D=runpy.run_path(str(J/'decision-Codex.py'))
T=D['T']
arms=dict(base=[],previous=D['arms']['selected'],strict=D['arms']['strict'],selected=D['arms']['strict']+['defer'])
def edit(s,names):
    s=D['edit'](s,names)
    if 'defer'in names:
        a="paused and ban=='stop'and fm(r'i (?:am (?:still )?deciding|decline|object)|"
        assert s.count(a)==1
        s=s.replace(a,a+'i see|let me think|')
    return s
T['build'].__globals__.update(edit=edit,arms=arms)
if __name__=='__main__':T['build'](Path(sys.argv[1]))

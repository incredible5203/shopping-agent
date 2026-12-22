"""Keep a direction not to cancel separate from both price and payment authority."""
from pathlib import Path
import runpy,sys
J=Path(__file__).resolve().parent
Q=runpy.run_path(str(J/'choice-Codex.py'))
T=Q['T']
prior=Q['arms']['selected']
arms=dict(Q['arms'],previous=prior,repriced=prior+['adjacent'],selected=prior+['preserve'])
def edit(s,names):
    s=Q['edit'](s,names)
    if 'preserve'in names or 'adjacent'in names:
        a='if negated:self.pay_term=lim'
        assert s.count(a)==1
        if 'preserve'in names:
            s=s.replace(a,a+';self.mandate=ban')
        else:
            s=s.replace('negated=src and tp and not(ev or self.process)','negated=recent and src and tp and not(ev or self.process)')
    return s
T['build'].__globals__.update(arms=arms,edit=edit)
if __name__=='__main__':Q['R']['main'](Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],sys.argv[4:])

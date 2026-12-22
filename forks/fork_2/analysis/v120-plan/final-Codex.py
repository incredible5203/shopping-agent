"""Reopen the combined source after observing the interaction of delayed literal text and repricing."""
from pathlib import Path
import runpy,sys
J=Path(__file__).resolve().parent
R=runpy.run_path(str(J/'revised-Codex.py'))
T=R['T']
prior=R['arms']['selected']
arms=dict(base=[],arrival=['arrival'],interval=['interval'],guarded=['interval','arrival'],repriced=prior+['arrival'],
          strict=['strict'],denial=['denial'],dialogue=R['arms']['dialogue']+['arrival','strict','denial'],
          polarity=['polarity'],selected=prior+['arrival','strict','denial'])
def edit(s,names):
    s=R['edit'](s,names)
    lines=[T['point']]
    if 'arrival'in names:
        lines.append('            if eligible and lim and not self.pay_term and fm(er,msg):self.pay_term=lim')
    if 'strict'in names:
        lines.append("""            if eligible and lim and not self.pay_term and (m:=fm(yc,msg)):
                self.pay_term=min(lim,(int(m[2]),m[1]in('under',LES)),key=lambda z:(z[0],not z[1]));self.term_turn=tn""")
    if 'denial'in names:
        lines.append("""            if eligible and ban=='hold'and fm(r'i never (?:said yes|approved|agreed)',msg):self.mandate=ban;self.pay_term=lim""")
    s=s.replace(lines[0],'\n'.join(lines))
    return s
T['build'].__globals__.update(arms=arms,edit=edit)
if __name__=='__main__':R['main'](Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],sys.argv[4:])

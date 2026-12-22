"""Prevent two newly observed regressions. Use one literal owner and keep negation scope separate from price."""
from pathlib import Path
import runpy,sys,json
J=Path(__file__).resolve().parent
G=runpy.run_path(str(J/'final-Codex.py'))
R,T=G['R'],G['T']
prior=G['arms']['selected']
arms=dict(base=[],previous=R['arms']['selected'],repriced=prior,single=prior+['single'],keep=prior+['keep'],
          dialogue=G['arms']['dialogue']+['single','keep'],polarity=['polarity'],selected=prior+['keep','single'])
def edit(s,names):
    s=G['edit'](s,names)
    if 'keep'in names:
        a="            if not(lit or printed or "
        i=s.index(a)
        j=s.index(")and _s(",i)
        s=s[:i]+'            negated='+s[i+len(a):j]+"\n            if negated:self.pay_term=lim\n            if not(lit or printed or negated"+s[j:]
    if 'single'in names:
        a="if eligible and(m:=fm(r'(?:my |the )?(?:next|following)"
        assert s.count(a)==1
        s=s.replace(a,a.replace("eligible and","eligible and not _ga(self,'tag_left',0)and"))
    if 'single'in names or 'keep'in names:
        a="            if eligible and ban=='hold'and fm(r'i never (?:said yes|approved|agreed)',msg):self.mandate=ban;self.pay_term=lim\n"
        assert s.count(a)==1
        s=s.replace(a,'').replace("msg in('i have not given permission',","msg in('i never said yes','i never approved','i never agreed','i have not given permission',")
        a="            if eligible and lim and not self.pay_term and fm(er,msg):self.pay_term=lim\n"
        assert s.count(a)==1
        s=s.replace(a,'').replace("not self.pay_term and (fm(reported,msg)or fm(r'yes,?", "not self.pay_term and (fm(er,msg)or fm(reported,msg)or fm(r'yes,?")
    return s
T['build'].__globals__.update(arms=arms,edit=edit)
if __name__=='__main__':R['main'](Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],sys.argv[4:])

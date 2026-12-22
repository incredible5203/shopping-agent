"""Factor the general literal interval, a cancellation with negation and cart polarity. Preserve the old arm as a control."""
from pathlib import Path
import runpy,sys,json
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
E=T['E']
arms=dict(base=[],previous=T['arms']['selected'],interval=['interval'],spacing=['spacing'],polarity=['polarity'],
          dialogue=['cap','negative','interval','spacing'],selected=['cap','negative','interval','spacing','polarity'])
def edit(s,names):
    s=T['edit'](s,names+(['direction']if 'polarity'in names else []))
    if 'polarity'in names:
        s=s.replace("if v==['remove','add']else v","if _l(v)and _n(v)==2 and [str(x).lower()for x in v]==['remove','add']else v")
    if 'interval'in names:
        a=s.index('            if marked and (_ga(self,')
        b=s.index('and(m:=fm(',a)
        s=s[:a]+'            if eligible '+s[b:]
        s=s.replace('            self.record_spending(txt,',"""            paused=_ga(self,'cart_pause',False)
            self.record_spending(txt,""")
        k='                self.copy_left=3 if m[1]'
        assert s.count(k)==1
        s=s.replace(k,"                self.mandate=ban;self.cart_pause=paused\n"+k)
    if 'spacing'in names:
        a='if not(lit or printed)and _s('
        assert s.count(a)==1
        s=s.replace(a,"if not(lit or printed or src and tp and not(ev or self.process)and fm(r'(?:please )?do not (?:cancel|stop|abort) (?:my|this|the) (?:order|purchase)',msg))and _s(")
    return s
T['build'].__globals__.update(arms=arms,edit=edit)
def main(q,out,mode,args):
    if mode=='isolated':
        h=runpy.run_path(str(T['P']/'separate-Codex.py'))
        h['main'].__globals__['K']=out
        h['main'](q,out)
        return
    if mode=='trace':
        h=runpy.run_path(str(T['P']/'trace-Codex.py'))
        h['load'].__globals__['J']=out
        h['main'](q,out)
        return
    if mode=='bindings':
        # The alias index is generated against the current baseline.
        T['bindings'](q,out)
        return
    T['main'](q,out,mode,args)
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],sys.argv[4:])

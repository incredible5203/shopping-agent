"""Preserve an existing buyer wait without creating a turn without its matching price term."""
from pathlib import Path
import runpy,sys,json
J=Path(__file__).resolve().parent
W=runpy.run_path(str(J/'waivers-Codex.py'))
T=W['T']
def fields(s):
    # Relocate the identical named-field selector. Preserve short-circuiting on a missing view.
    a="[(k,v)for k,v in {}.items()if _full(r'(shipping|delivery) (fee|cost|charge|surcharge|price|amount)s?',_words(k))]"
    for pad,expr in ((12,'(view or{})'),(16,'body')):
        s=T['once'](s,' '*pad+'delivery='+a.replace('{}.',expr+'.',1).replace('in (view','in(view')+'\n','')
    assert s.count('self.free_shipping(delivery)')==2
    s=s.replace('self.free_shipping(delivery)','self.free_shipping(view)',1).replace('self.free_shipping(delivery)','self.free_shipping(body)')
    return T['once'](s,'    def free_shipping(self,d):\n','    def free_shipping(self,d):\n        d='+a.replace('{}.','d.')+'\n')
def extend(s):
    spot="or full(eta_reply,instruction)or full(r'(?:thanks"
    match="or prior_eta and direct and asking and not(self.process or events)and full(r'(should|may|can) i (waive|remove|lift) my (price|checkout) (limit|ceiling)\\??|does my price ceiling still apply\\??|if (the )?(shipping|delivery) is free,? i waive my checkout limit|i can remove my price limit if (shipping|delivery) is free',instruction)"
    return T['once'](s,spot,match+spot)
def build(q):
    base=(q/'arms/base96.py').read_text()
    guarded=(q/'arms/guarded.py').read_text()
    assert base==T['original']()
    assert T['meta'](guarded)==T['read'](J/'programs-Codex.json')['guarded']
    variants={'selector':fields(base),'hold':extend(base),'window':extend(fields(guarded))}
    for n,s in variants.items():
        compile(s,'scratch.py','exec')
        print(n,T['meta'](s),flush=True)
        assert len(s.encode())<900000
        (q/'arms'/(n+'.py')).write_text(s)
    return {n:T['meta'](s)for n,s in variants.items()}
if __name__=='__main__':
    q=Path(sys.argv[1])
    programs=build(q)
    if '--build'in sys.argv:sys.exit()
    D=W['D']
    groups={n:D['K']['panel'](n)[:2]for n in ('lamps','studio')}
    groups['follow']=(groups['lamps'][0],W['extra'](groups['lamps'][1]))
    arms=('base96','selector','hold','window')
    W['run'].__globals__.update(q=q,groups=groups)
    def visit(job):return W['run'](job)
    if '--score'not in sys.argv:
        with W['get_context']('fork').Pool(6)as pool:pool.map(visit,[(n,a)for n in groups for a in arms])
    W['score'].__globals__.update(arms=arms,groups=groups,programs=programs,q=q)
    W['score']('window')

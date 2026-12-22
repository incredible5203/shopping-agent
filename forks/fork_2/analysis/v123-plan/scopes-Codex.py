"""Compare a release list and a suspension rule on top of identical price semantics."""
from pathlib import Path
import runpy,sys,json
K=Path(__file__).resolve().parent
T=runpy.run_path(str(K/'trials-Codex.py'))
R=T['R']
once=T['once']
def extend(v):
    a=r'approve([.,] | and )((please|you may) pay( now)?|authorize payment)|approve'
    b=r'approve(([.,!] | and )((please|you may) pay( now)?|authorize (payment|checkout)))?'
    v=once(v,a,b)
    return once(v,"(yes,?|you can) go ahead|i (?:approve","(yes,?|you can) go ahead|(please wait[.,] )?i (?:approve")
def scoped(v,deny):
    head="if eligible and waiting(tn)and _ga(self,'swap_at',(0,None))[1]==self.cart_at and "
    line=next(l for l in v.splitlines()if head in l)
    old=line.split(head)[1].split(':self.pay_term')[0]
    denial=r'''(msg.endswith('?')or fm(r'i (will approve .+|do not authorize payment|approve but (please )?wait)',msg))'''
    if deny:
        return once(v,line,line.replace(old,'('+old+'or '+denial+')'))
    return once(v,line,line.replace(old,r"""not(pay or fm(yc,msg)or fm(r'(yes,?|you can) go ahead|(please wait[.,] )?i approve([.,!] | and )((please|you may) pay( now)?|authorize (payment|checkout))|i (waive|withdraw) .+',msg))"""))
def build(q):
    m=json.loads((q/'meta.json').read_text())
    v=(q/'arms/combined.py').read_text()
    assert R['sha'](v.encode())==m['combined']['sha256']
    for name,b in [('release',scoped(extend(v),False)),('defer',scoped(extend(v),True))]:
        b=b.encode()
        compile(b,name,'exec')
        (q/'arms'/(name+'.py')).write_bytes(b)
        m[name]=dict(bytes=len(b),room=899999-len(b),sha256=R['sha'](b))
        print(name,m[name])
    (q/'meta.json').write_text(json.dumps(m,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':build(Path(sys.argv[1]))

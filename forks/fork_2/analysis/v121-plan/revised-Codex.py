"""A new grant can release the specific cancellation for this response only. Preserve the earlier refusal for future replies."""
from pathlib import Path
import runpy,sys
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
allfix=T['allfix']
arms=dict(base=[],previous=allfix,lifetime=allfix+['lifetime'],counter=allfix+['counter'],selected=allfix+['lifetime','counter'])
def edit(s,names):
    s=T['edit'](s,names)
    def one(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    if 'lifetime'in names:
        one("if pay:self.cancelled_order='';self.pay_term=prior[2]","if pay:self.renewed=tn;self.pay_term=prior[2]")
        one("        if self.cancelled_order:\n            return self.cancelled_order","        if self.cancelled_order and _ga(self,'renewed',-1)!=self.msg_used:\n            return self.cancelled_order")
    if 'counter'in names:
        one("if src and tp and _ga(self,'resumed_at',0):","if src and tp and _ga(self,'resumed_at',0)>0:")
    return s
T['build'].__globals__.update(edit=edit,arms=arms)
if __name__=='__main__':T['build'](Path(sys.argv[1]))

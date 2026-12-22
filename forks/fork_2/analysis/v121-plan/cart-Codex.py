"""Compare a strict post-grant edit stamp with the preparation stamp alone."""
from pathlib import Path
import runpy,sys
D=runpy.run_path(str(Path(__file__).with_name('selected-Codex.py')))
T=D['T']
arms=dict(base=[],previous=D['arms']['selected'],selected=D['arms']['selected']+['stamp'])
def edit(s,names):
    s=D['edit'](s,names)
    if 'stamp'in names:
        for old,new in (('self.renewed=tn;','self.renewed=tn,self.cart_at;'),
                        ("_ga(self,'renewed',-1)!=self.msg_used","_ga(self,'renewed',-1)!=(self.msg_used,self.cart_at)")):
            assert s.count(old)==1
            s=s.replace(old,new)
    return s
T['build'].__globals__.update(edit=edit,arms=arms)
if __name__=='__main__':T['build'](Path(sys.argv[1]))

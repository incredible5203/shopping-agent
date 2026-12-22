"""Exclude an explicit property clause even when a partial brief makes needs_now empty."""
from pathlib import Path
import runpy,sys
D=runpy.run_path(str(Path(__file__).with_name('protected-Codex.py')))
T=D['T']
arms=dict(base=[],previous=D['arms']['selected'],strict=D['arms']['previous'],selected=D['arms']['selected']+['clause'])
def edit(s,names):
    s=D['edit'](s,names)
    if 'clause'in names:
        a="and not self.needs_now():self.renewed=tn;"
        assert s.count(a)==1
        s=s.replace(a,"and':'not in req "+a)
    return s
T['build'].__globals__.update(edit=edit,arms=arms)
if __name__=='__main__':T['build'](Path(sys.argv[1]))

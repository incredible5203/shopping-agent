"""Stop a new payment exception from carrying a separate unproved product obligation."""
from pathlib import Path
import runpy,sys
D=runpy.run_path(str(Path(__file__).with_name('selected-Codex.py')))
T=D['T']
arms=dict(base=[],previous=D['arms']['selected'],strict=D['arms']['strict'],selected=D['arms']['selected']+['requirements'])
def edit(s,names):
    s=D['edit'](s,names)
    if 'requirements'in names:
        a="if pay and msg!='go ahead':self.renewed=tn;"
        assert s.count(a)==1
        s=s.replace(a,a.replace(':self.renewed',' and not self.needs_now():self.renewed'))
    return s
T['build'].__globals__.update(edit=edit,arms=arms)
if __name__=='__main__':T['build'](Path(sys.argv[1]))

"""Reapply the exact previous cancellation, renewal and prefilled-shop contracts."""
from pathlib import Path
import runpy,sys,json
B=Path('forks/fork_2/analysis/v86-plan')
if __name__=='__main__':
    assert __debug__ and sys.flags.isolated
    out=Path(sys.argv[1])
    name=sys.argv[2]
    arms=sys.argv[3:]
    if name=='prior':
        m=runpy.run_path(str(B/'repeat-stop-Codex.py'))
        for a in arms:m['check'](out,a)
    else:
        script='after-freeze-Codex.py'if name=='wax'else ('shop'if name=='stop'else name)+'-stop-Codex.py'
        m=runpy.run_path(str(B/script))
        app=m if name=='stop'else m['M']
        for a in arms:
            app['run'](out,a,name)

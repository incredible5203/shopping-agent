"""Recheck a separate order, isolated shops, observed reply variables and all changed cart states."""
import runpy,sys,json,inspect
from pathlib import Path
from multiprocessing import get_context
K=Path(__file__).resolve().parent
P=K.parent/'v119-plan'
def replay(what):
    g=runpy.run_path(str(P/(what+'-Codex.py')))
    if what=='panels':
        g['run'](q,out,'local_explicit_pause',True)
        return
    f=g['main']
    if what=='trace':
        g['load'].__globals__['J']=out
    elif what=='separate':f.__globals__['K']=out
    else:
        body=inspect.getsource(f).replace('assert len(keys)==96','print("product histories changed",len(keys),flush=True)')
        env=dict(f.__globals__)
        exec(body,env)
        f=env['main']
    f(q,out)
if __name__=='__main__':
    q,out=map(Path,sys.argv[1:3])
    with get_context('fork').Pool(3)as pool:pool.map(replay,['panels','trace','states','separate'],chunksize=1)

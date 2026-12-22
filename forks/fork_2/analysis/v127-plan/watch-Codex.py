"""Re-enter the real agent with frozen order oracles and compare monitored and unmonitored visits."""
from pathlib import Path
import runpy,sys,zipfile
A=Path(__file__).resolve().parent.parent
N=runpy.run_path(str(A/'v126-plan/evidence-Codex.py'))
W=runpy.run_path(str(A/'v124-plan/watch-Codex.py'))
if __name__=='__main__':
    with zipfile.ZipFile(N['archive'])as z:d=N['rows'](z,'final/orders')
    check=d['rows']['base']|d['rows']['combined']
    W['main'].__globals__['X']=dict(W['X'],original=lambda _:dict(inputs=d['inputs'],rows=dict(combined=check)))
    W['main'](Path(sys.argv[1]),Path(sys.argv[2]),'combined','proof')

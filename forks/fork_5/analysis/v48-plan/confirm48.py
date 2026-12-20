"""Replay all old baskets, observer checks and dense comparisons on the combined proposal."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from new48 import *
import probes47,history47
def confirm(g):
    d=worker((FINAL,g,False))
    assert d==packed('old.json.xz')['HKF'][g]
    return {k:digest(d[k]['record'] if k in d else x) for k,x in controls()[g].items()}
def extra():
    m=driver.fresh(trial(FINAL))
    effort=[{k:str(v) for k,v in probes47.measure(m,'NGJL',n,s).items()} for n in (6,12,13,24,48)
               for s in ('lower','same','split','all known','eligible')]
    with (G/'probes.csv').open() as f:assert effort==[r for r in csv.DictReader(f) if r['arm']=='NGJL']
    with patch.object(history47,'trial',trial):obs=history47.replay(FINAL,'evidence37')
    assert obs==old.packed('history.json.xz')['evidence37']['NGJL']
    return dict(observer=obs,effort=effort)
if __name__=='__main__':
    controls()
    with ProcessPoolExecutor(4) as pool:
        out=dict(zip(ALL,pool.map(confirm,ALL)))
    write('confirmed.json.xz',dict(source=sha(trial(FINAL).encode()),groups=out,**extra()))

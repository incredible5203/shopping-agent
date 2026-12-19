"""Probe stopping after an unresolved search. Keep controls for recoverable delays."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial27 import *
from variants24 import shorten

def probe(key):
    arm,g=key
    code=shorten(variant(BASE)) if arm=='K' else variant(BASE+arm)
    with patch.object(sys.modules['trial27'],'variant',lambda _:code):
        d=normalize(test(arm,g))
    check('ending/'+arm+'/'+g+'.json.xz',d,'--record' in sys.argv)
    result=Counter(b.decision.status(r) for r in d.values())
    print(arm,g,dict(result),sum(v['steps'] for v in d.values()),sum(v['paid'] for v in d.values()),
          sum(bool(v.get('cart')) and not v.get('actual') for v in d.values()),flush=True)
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT and sys.argv[1:] in ([],['--record'])
    pinned()
    tasks=[(a,g) for a in ('Y','K','Z','ZY') for g in ('revisions','delay','entry','uncertain','required')]
    with ProcessPoolExecutor(max_workers=3) as pool:list(pool.map(probe,tasks))

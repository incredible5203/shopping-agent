"""Preserve original actions and every measured field on the hard and transfer panels."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial41 import *
rel.planning()
sys.path.insert(0,str(J))
import cart40 as previous
old=previous.old
def run(job):
    def compare(x,y):assert x==y
    with patch.object(old,'source',trial),patch.object(old.v,'stable',compare):
        return old.run(job)
if __name__=='__main__':
    assert __debug__ and Path.cwd()==rel.ROOT
    wanted=packed('../v40-plan/cart.json.xz')
    pairs=list(itertools.product(('B','Y'),old.GROUPS))
    with ProcessPoolExecutor(4) as pool:
        result={}
        for (arm,k),data in zip(pairs,pool.map(run,pairs)):
            assert data==wanted['B/'+k],(arm,k)
            result[arm+'/'+k]=dict(records=len(data),sha256=sha(json.dumps(data,sort_keys=True).encode()))
    write('cart.json',result)

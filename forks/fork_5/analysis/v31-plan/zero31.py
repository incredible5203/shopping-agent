"""Cross the zero-price contract with both stable and changing continuations."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial31 import *

class Zero(stores31.Market):
    def __init__(self,a,g,key):
        super().__init__(a,g,key)
        self.contract['description']='Search products. Additional pages cost 0.00 GBP.'
        self.input_before=sha(encode(normalize([self.view,self.brief])).encode())

def run(arm):
    a=fresh(variant(arm))
    keys=[key for key in stores31.labels('signal31') if key.split('/')[0] not in ('unknown','zero')]
    with patch.object(stores31,'Market',Zero):
        return {key:normalize(one(a,'signal31',key)) for key in keys}
def execute(arm):
    pinned()
    data=run(arm)
    check(f'cross/zero-{arm}.json.xz',data,'--record' in sys.argv)
    return arm,Counter(v['result'] for v in data.values())
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT and sys.argv[1:] in ([],['--record'])
    with ProcessPoolExecutor(max_workers=3) as pool:
        for j in as_completed([pool.submit(execute,a) for a in ('v30','Z',FINAL)]):print(*j.result(),flush=True)

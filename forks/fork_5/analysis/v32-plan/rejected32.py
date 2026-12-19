"""Reproduce the failed injected comparison without changing its test or accepting it."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial32 import *

def replay(k):
    arm='PQLRSD'
    data=normalize(test(arm,k))
    check('data/'+arm+'/'+k+'.json.xz',data)
    if k=='history':
        assert data['independent']==dict(file='lab3.py',fn='load',line=17,reason='',unmatched=True)
        try:history(data,arm)
        except AssertionError as error:assert error.args==(['independent'],)
        else:raise AssertionError('The negative control was expected to fail')
    return k
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    pinned()
    keys=[*runs.order(),*runs.EXTRA,*NEW]
    assert len(keys)==168
    with ProcessPoolExecutor(max_workers=8) as pool:
        for k in pool.map(replay,keys):print(k,flush=True)

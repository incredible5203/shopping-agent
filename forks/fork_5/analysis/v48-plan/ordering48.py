"""Retain the strict trial mismatch and test whether the first two requests alone explain it."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial48 import *
from routes47 import ex38
from copy import deepcopy
KEY='separate/wrong-qty'
def reverse(d):
    z=deepcopy(d)
    m=z[KEY]['models']
    m[0],m[1]=m[1],m[0]
    return z
def replay():
    raw=ex38.normalize(ex38.expected('shops'))
    assert ex38.digest('shops',raw)['digest']=='307161e11b8c8dc42481d0b09fc5b77f7809821f11718474df29f9932e00745e'
    assert ex38.digest('shops',reverse(raw))['digest']=='7072b45e8035e03a03105ad2c3ff1091b23e0fb501b5d3415752de12454eb1e9'
    d={}
    for arm in ('B','HKF','HKFYO'):
        x=ex38.normalize(ex38.test(trial(arm),'shops'))
        assert x==raw or reverse(x)==raw
        d[arm]=x
        print(arm,ex38.digest('shops',x),flush=True)
    return d
if __name__=='__main__':write('ordering.json.xz',replay())

"""Reconstruct the original 137 shopping states and intercept any outbound question."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from variants14 import *
import projection13
ARMS=['v13','A','L','PSWA']
def project(arms):
    old=read('../v13-plan/projection.json')
    control=(FORK/'agent_v12.py').read_text()
    with patch.object(projection13,'variant',lambda k:control if k=='v12' else variant(k)):
        result=projection13.run(['v12',*arms])
    for k,r in result.items():
        assert r['outcome']['v13']==old[k]['outcome'][prev.FINAL]
        assert all(v['literal']==v['generic'] for v in r['outcome'].values())
    for arm in arms:
        print(arm,Counter(r['outcome'][arm]['literal'] for r in result.values()),flush=True)
    return result
if __name__=='__main__':
    assert __debug__
    data=project(ARMS)
    write('projection.json',data)
    for k,r in data.items():
        if r['outcome']['A']!=r['outcome']['v13']:print(r['message'][:160])

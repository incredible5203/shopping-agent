"""Audit a newly generated candidate against the immutable v76 controls and all action counters."""
from pathlib import Path
import runpy,sys,json
P=Path(__file__).parent
A=P.parent
V=runpy.run_path(str(A/'v76-plan/verify-Codex.py'))
read=V['read']
def check(q,arm):
    folder='retained-'+arm
    r=V['retained'](q,folder,arm)
    prior=read(A/'v76-build/validation-Codex.json')['retained']['directrule']
    assert r['normalized_results']==prior['normalized_results']
    assert r['compared']>=prior['compared']
    assert r['source']==read(q/'sources.json')['trials'][arm]
    assert (q/folder/'arms'/(arm+'.py')).read_bytes()==(q/'arms'/(arm+'.py')).read_bytes()
    assert r['historical']==prior['historical']and r['current']==prior['current']==49
    return r
if __name__=='__main__':print(json.dumps(check(Path(sys.argv[1]),sys.argv[2]),sort_keys=True,indent=1))

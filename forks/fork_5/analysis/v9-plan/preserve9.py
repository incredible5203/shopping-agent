"""Run the frozen entrypoint, side-effect and earlier controls on the selected string."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base9 import *
import trial9 as t

def run(code):
    sha=o.sha(code.encode())
    with patch.object(x,'source',lambda _:code),patch.object(x,'SHA',sha):
        path=o.FORK/'agent_v8.py'
        checks=x.checks(path)
        extra=ext.run(x.load(path),sha)
        prior_runs=x.preserved(path)
    original=o.read('../v8/checks.json')
    for key in ('matched_records','states','notices','limits','summary'):
        assert d.e.normalized(checks[key])==original[key],key
    more=o.read('../v8/additional.json')
    more['sha256']=sha
    assert more==d.e.normalized(extra)
    return dict(control=o.pin(),trial=sha,stores=len(checks['matched_records']),extra=len(more['stores']),
                records=prior.digest(checks['matched_records']),restored=prior_runs)
if __name__=='__main__':
    assert __debug__
    print(o.encode(run(t.trial(t.FINAL))),end='')

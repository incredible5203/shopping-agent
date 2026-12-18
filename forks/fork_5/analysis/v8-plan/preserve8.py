"""Re-run existing entrypoint, approval, role, public-client and archive checks on trial bytes."""
import sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base8 import o,d,x,prior,add
import trial8 as t

def run(code):
    raw=code.encode()
    sha=o.sha(raw)
    with patch.object(x,'source',lambda path:raw):
        path=x.preserve7.Memory(code)
        checks=x.checks(path)
        more=add.run(x.load(path),sha)
        old=x.preserved(path)
    ref=o.read('../v7/checks.json')
    for k in ('matched_records','boundaries','restored','summary'):
        assert d.e.normalized(checks[k])==ref[k],k
    extra=o.read('../v7/additional.json')
    extra['sha256']=sha
    assert d.e.normalized(more)==extra
    return dict(control=o.pin(),trial=sha,stores=len(checks['matched_records']),additional=len(more['stores']),
                advice=len(more['edits']),boundaries=len(checks['boundaries']),restored=len(checks['restored']),
                store_records=prior.digest(checks['matched_records']),extra_records=prior.digest(more),preserved=old)

if __name__=='__main__':
    assert __debug__
    print(o.encode(run(t.trial(t.FINAL))),end='')

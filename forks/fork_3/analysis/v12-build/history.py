"""Use the pinned historical readers, forwarding allocation data for the detached trace."""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import runpy
import time

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent/'v11-build'


def eligible(source):
    data = source.read_bytes()
    assert __debug__ and len(data)<900000
    pin = sha256(data).hexdigest()
    gate = source.parent/'gate'
    check = json.loads((gate/'gate.json').read_bytes())
    assert check['ok'] and check['artifact_sha256']==pin and check['artifact_bytes']==len(data)
    for name in ('extras','inheritance'):
        assert (gate/(name+'.txt')).read_text().strip().endswith('PASS')
    assert 'added or changed but never reached: 0 []' in (gate/'source.txt').read_text()
    return pin


if __name__=='__main__':
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('source',type=Path)
    arg.add_argument('stages',nargs='+',choices=['replay','suite','archived','audit','trace'])
    arg.add_argument('--jobs',type=int,default=5)
    arg.add_argument('--await-comparison',action='store_true')
    a = arg.parse_args()
    if a.await_comparison:
        end = time.monotonic()+900
        log = a.source.parent/'gate/source.txt'
        while not log.exists() or 'added or changed but never reached: 0 []' not in log.read_text():
            if time.monotonic()>end:
                raise TimeoutError(log)
            time.sleep(3)
    pin = eligible(a.source)
    run = runpy.run_path(str(OLD/'history.py'))['run']
    run.__globals__['HERE'] = ROOT
    run(a.source,a.stages,a.jobs)
    assert eligible(a.source)==pin

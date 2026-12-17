"""Measure entry to changed module functions and methods on repeat public checkout runs."""
import json
from hashlib import sha256
from pathlib import Path
import runpy
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent/'v11-build'
routines = runpy.run_path(str(OLD/'call_check.py'))['routines']


def main(neutral, source):
    pin = sha256(source.read_bytes()).hexdigest()
    assert sha256(neutral.read_bytes()).hexdigest()=='4f60fa484f3be0f5bf50a5632f10e71eb68b4076c2e22cb342dfa52951139ad5'
    baseline = routines(neutral.read_bytes())
    changed = {n for n,body in routines(source.read_bytes()).items() if baseline.get(n)!=body}
    monitor = sys.monitoring
    hits = {}
    def observe(code,offset):
        name = code.co_qualname
        if code.co_filename==str(source) and name in changed:
            hits.setdefault(name,dict(line=code.co_firstlineno,first=label))
        return monitor.DISABLE
    monitor.use_tool_id(4,'checkout entry')
    monitor.register_callback(4,monitor.events.PY_START,observe)
    monitor.set_events(4,monitor.events.PY_START)
    try:
        for label in ('checks','limits_checks','consent_checks'):
            for key in ('src.agent.proxy_client','src.agent','src'):
                sys.modules.pop(key,None)
            actual = runpy.run_path(str(ROOT/(label+'.py')))['run'](source,pin)
            expected = json.loads((source.parent/(label+'.json')).read_bytes())
            assert json.loads(json.dumps(actual))==expected,label
        label = 'shared'
        checks = runpy.run_path(str(OLD/'shared_checks.py'))
        m = checks['load'](source)[0]
        assert len(list(checks['operations'](m)))==94
        label = 'controller examples'
        runpy.run_path(str(OLD/'call_check.py'))['direct'](m)
    finally:
        monitor.set_events(4,0)
        monitor.free_tool_id(4)
    assert sha256(source.read_bytes()).hexdigest()==pin
    print(json.dumps(dict(sha256=pin,changed=len(changed),observed=len(hits),first_entries=hits,
                          identical_reports=['checks','limits_checks','consent_checks'],
                          missing=sorted(changed-hits.keys())),indent=2))


if __name__=='__main__':
    assert __debug__
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir=work
        main(*[Path(name).resolve() for name in sys.argv[1:]])

"""Measure runtime entries to changed top-level functions and methods on local mock stores."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys
import tempfile

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'v12-build'
helper=runpy.run_path(str(HERE.parent/'v11-build/call_check.py'))
routines=helper['routines']


def main(neutral,source):
    pin=sha256(source.read_bytes()).hexdigest()
    assert sha256(neutral.read_bytes()).hexdigest()==runpy.run_path(str(HERE/'build.py'))['NEUTRAL']
    before=routines(neutral.read_bytes())
    changed={k for k,v in routines(source.read_bytes()).items() if before.get(k)!=v}
    mon=sys.monitoring
    seen={}
    def watch(code,offset):
        name=code.co_qualname
        if code.co_filename==str(source) and name in changed:
            seen.setdefault(name,dict(line=code.co_firstlineno,first=label))
        return mon.DISABLE
    mon.use_tool_id(4,'local entries')
    mon.register_callback(4,mon.events.PY_START,watch)
    mon.set_events(4,mon.events.PY_START)
    trials={'checks':OLD/'checks.py','limits_checks':OLD/'limits_checks.py','consent_checks':OLD/'consent_checks.py',
            'decisions':HERE/'decisions.py','facts':HERE/'facts/check.py','endings':HERE/'endings/check.py'}
    try:
        for label,script in trials.items():
            for key in ('src.agent.proxy_client','src.agent','src'):
                sys.modules.pop(key,None)
            actual=runpy.run_path(str(script))['run'](source,pin)
            expected=json.loads((source.parent/(label+'.json')).read_bytes())
            assert json.loads(json.dumps(actual))==expected,label
        label='model and client checks'
        checks=runpy.run_path(str(HERE.parent/'v11-build/shared_checks.py'))
        m=checks['load'](source)[0]
        assert len(list(checks['operations'](m)))==94
        helper['direct'](m)
        label='independent store'
        sys.path.insert(0,str(HERE/'independent'))
        import compare
        for case in compare.CASES:
            compare.shop=compare.Shop(case)
            assert compare.shop.result(compare.load(source,pin))['ok']
    finally:
        mon.set_events(4,0)
        mon.free_tool_id(4)
    assert sha256(source.read_bytes()).hexdigest()==pin
    print(json.dumps(dict(sha256=pin,changed=len(changed),observed=len(seen),first_entries=seen,
                          identical_reports=list(trials),missing=sorted(changed-seen.keys())),indent=2))


if __name__=='__main__':
    assert __debug__
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir=work
        main(*[Path(name).resolve() for name in sys.argv[1:]])

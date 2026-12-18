"""Reapply unchanged physical-file tests, and rerun the v12 purchase loss experiments."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, HERE, plan, v


def selection(label, paid):
    path = FILES[label]
    raw = builder.actual(path).encode()
    report = {}
    seen = []
    def select(arm):
        seen.append(arm)
        return {'base':CONTROL,plan.ARM:path}[arm]
    with tempfile.TemporaryDirectory(dir=v.LAB.parent) as tmp, \
            patch.object(v,'LAB',Path(tmp)),patch.object(v,'write',select):
        for name in ('supply','reversal'):
            seen.clear()
            records = runpy.run_path(str(v.HERE/(name+'.py')))['run'](paid)
            assert plan.ARM in seen and 'base' in seen
            saved = v.HERE/'out'/(name+'.json')
            assert json.loads(json.dumps(records))==v.c.read(saved),name
            report[name] = sha256(saved.read_bytes()).hexdigest()
    assert path.read_bytes()==raw and CONTROL.read_bytes()==v.base().encode()
    return dict(path=str(path.relative_to(v.c.ROOT)), control=v.PIN, sha256=plan.PIN, matched=report)


def run(test, *args):
    if test=='selection':
        return selection(*args)
    assert test in ('execution','receipts','legacy','timing')
    # The earlier runners obtain the specific plan, control and both paths from
    # their builder import. Bind them to this module's builder before execution.
    api = runpy.run_path(str(HERE.parent/'v11-build'/(test+'.py')))
    assert api['builder'] is builder and api['FILES'] is FILES
    return api['run'](*args)


if __name__=='__main__':
    args = (sys.argv[2],Path(sys.argv[3]).resolve()) if len(sys.argv)>2 else ()
    print(json.dumps(run(sys.argv[1],*args),sort_keys=True,indent=2))

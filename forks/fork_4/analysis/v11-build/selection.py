"""Confirm the recorded inventory, ranking and choice decisions on a physical build path."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, plan, v


def run(label, paid):
    path = FILES[label]
    raw = builder.actual(path).encode()
    calls = []
    generate = v.write
    result = {}
    with tempfile.TemporaryDirectory(dir=v.LAB.parent) as tmp:
        def choose(arm):
            calls.append(arm)
            if arm=='base':
                return CONTROL
            if arm==plan.ARM:
                return path
            return generate(arm,Path(tmp))
        with patch.object(v,'LAB',Path(tmp)),patch.object(v,'write',choose),patch.object(
                sys,'argv',['selection.py','reversals',str(paid)]):
            selection = runpy.run_path(str(v.HERE/'selection.py'))
            inventory = runpy.run_path(str(v.HERE/'inventory.py'))
            for name in ('rank','wording','reversals','inventory'):
                calls.clear()
                records = inventory['run'](paid) if name=='inventory' else selection[name]()
                assert plan.ARM in calls and 'base' in calls
                saved = v.HERE/'out'/(name+'.json')
                assert json.loads(json.dumps(records))==v.c.read(saved),name
                result[name] = sha256(saved.read_bytes()).hexdigest()
    assert path.read_bytes()==raw and CONTROL.read_bytes()==v.base().encode()
    return dict(path=str(path.relative_to(v.c.ROOT)), control=v.PIN, sha256=plan.PIN, matched=result)


if __name__=='__main__':
    print(json.dumps(run(sys.argv[1],Path(sys.argv[2]).resolve()),sort_keys=True,indent=2))

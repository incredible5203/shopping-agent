"""Rerun the selected planning controls against each real file with fixed inputs and grades."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, HERE, plan, v
import importlib

CORE=('prior','intersections','interface','replay','reversal','timing','authority')
ADJACENT=('choice16','stock16','answers16','entry16','displays16')
LEGACY=('payment','challenge','choices','shortages')
EXPERIMENTS=('shop17','groups17','width17','customer17','sequence17','follow17','schedule17')
CHECKS=CORE+ADJACENT+LEGACY+EXPERIMENTS+('paths17','scope17')


def measure(op,paid):
    if op=='scope17':
        import scope17
        return scope17.scope()
    if op in EXPERIMENTS:
        sys.path.insert(0,str(HERE.parent/"v16-plan"))
        return importlib.import_module(op).run()
    if op in LEGACY:
        import kept17
        return kept17.run(op)
    if op in ADJACENT:
        import adjacent17
        return adjacent17.run(op,paid)
    if op=='paths17':
        import paths17
        return dict(paths17.measure(v.write(plan.ARM),paid),base=v.PIN,trial=plan.PIN)
    import recheck17
    return recheck17.run(op,paid)


def run(label,op,paid):
    path=FILES[label]
    raw=builder.actual(path).encode()
    assert op in CHECKS
    calls=Counter()
    write=v.write
    def select(arm,folder=None):
        # Reservation trials play against a separate, deliberately altered control.
        if folder is not None:
            return write(arm,folder=folder)
        calls[arm]+=1
        if arm==plan.ARM:
            return path
        if arm=='base':
            return CONTROL
        return write(arm)
    with tempfile.TemporaryDirectory(dir=v.LAB.parent) as tmp, \
            patch.object(v,'LAB',Path(tmp)),patch.object(v,'write',select):
        result=measure(op,paid)
    reference=v.c.read(v.HERE/'out'/(op+'.json'))
    assert calls[plan.ARM]>0
    assert path.read_bytes()==raw and CONTROL.read_bytes()==v.base().encode()
    report=dict(file=str(path.relative_to(v.c.ROOT)), control=v.PIN,sha256=plan.PIN,
                selected_lookups=calls[plan.ARM],panel=op)
    if op=='timing':
        for key in ('baseline','sha256','digests','cases'):
            assert result[key]==reference[key]
        assert not result['needs_review']
        report['result']=result
    else:
        if json.loads(json.dumps(result))!=reference:
            (builder.LAB/(op+'-'+label+'-difference.json')).write_text(json.dumps(result,sort_keys=True,indent=2))
            raise AssertionError(op)
        report['result_sha256']=sha256(json.dumps(result,sort_keys=True).encode()).hexdigest()
    return report


if __name__=='__main__':
    print(json.dumps(run(sys.argv[1],sys.argv[2],Path(sys.argv[3]).resolve()),sort_keys=True,indent=2))

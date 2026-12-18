"""Bind the planning measurements to a physical build, keeping the original grading."""
from collections import Counter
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
import recheck15

CHECKS=('prior','intersections','interface','replay','supply','reversal','timing','authority',
        'paths15','scope15','choice15','closure15','reserve15')


def measure(op,paid):
    if op=='scope15':
        import scope15
        return scope15.scope()
    if op=='closure15':
        import closure15
        return closure15.run()
    if op=='reserve15':
        import reserve15
        return reserve15.run()
    if op=='choice15':
        import choice15
        return choice15.run(paid,[plan.ARM,'reserve','last','facts','currency'])
    if op=='paths15':
        import paths15
        return dict(paths15.measure(v.write(plan.ARM),paid),base=v.PIN,trial=plan.PIN)
    return recheck15.run(op,paid)


def run(label,op,paid):
    path=FILES[label]
    raw=builder.actual(path).encode()
    if op in ('legacy','receipts'):
        api=runpy.run_path(str(HERE.parent/'v11-build'/(op+'.py')))
        assert api['builder'] is builder
        return api['run']()
    assert op in CHECKS
    calls=Counter()
    write=v.write
    def select(arm):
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
        assert json.loads(json.dumps(result))==reference,op
        report['result_sha256']=sha256(json.dumps(result,sort_keys=True).encode()).hexdigest()
    return report


if __name__=='__main__':
    print(json.dumps(run(sys.argv[1],sys.argv[2],Path(sys.argv[3]).resolve()),sort_keys=True,indent=2))

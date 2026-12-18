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
import recheck14

CHECKS=('prior','intersections','interface','replay','supply','reversal','timing','authority',
        'reach14','scope14','choice14','coverage')


def expected(op):
    if op=='coverage':
        return v.c.read(HERE.parent/'v13-build/out/coverage.json')
    data=v.c.read(v.HERE/'out'/(op+'.json'))
    return data['base']['panels'] if op=='choice14' else data


def measure(op,paid):
    if op=='scope14':
        import scope14
        return scope14.run()
    if op=='choice14':
        import choice14
        rows=choice14.tests(v.write(plan.ARM))
        return choice14.compare(rows,rows)
    if op=='reach14':
        import reach14
        return {arm:reach14.audit(arm,paid) for arm in ('base',plan.ARM)}
    if op=='coverage':
        prior=runpy.run_path(str(HERE.parent/'v13-build/coverage13.py'))
        assert prior['builder'] is builder
        return prior['measure'](v.write(plan.ARM),paid)
    return recheck14.run(op,paid)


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
    reference=expected(op)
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

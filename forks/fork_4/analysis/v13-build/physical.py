"""Reapply the planning checks to actual v13 paths, with v12 as the frozen control."""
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
import anatomy13
import final13


def run(label, op, paid):
    path=FILES[label]
    raw=builder.actual(path).encode()
    if op in ('legacy','receipts'):
        api=runpy.run_path(str(HERE.parent/'v11-build'/(op+'.py')))
        assert api['builder'] is builder
        return api['run']()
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
        if op in ('supply','reversal'):
            # Compare the real file to the planned core, keeping the three-field
            # control histories and all rejected stock and price alternatives.
            result=final13.run(op,paid)
            old=v.c.read(v.HERE/'out'/(op+'.json'))
            core=old.pop(anatomy13.ARM)
            old[plan.ARM]=dict(core,**v.c.info(raw.decode()))
            assert json.loads(json.dumps(result))==old
        else:
            result=final13.run(op,paid)
            old=v.c.read(v.HERE/'out'/('final-'+op+'.json'))
            if op=='timing':
                for key in ('baseline','sha256','digests','cases'):
                    assert result[key]==old[key]
                assert not result['needs_review']
            else:
                assert json.loads(json.dumps(result))==old,op
    assert calls[plan.ARM]>=2
    assert path.read_bytes()==raw and CONTROL.read_bytes()==v.base().encode()
    report=dict(file=str(path.relative_to(v.c.ROOT)), control=v.PIN, sha256=plan.PIN,
                selected_lookups=calls[plan.ARM], panel=op)
    if op=='timing':
        report['result']=result
    else:
        report['result_sha256']=sha256(json.dumps(result,sort_keys=True).encode()).hexdigest()
    return report


if __name__=='__main__':
    print(json.dumps(run(sys.argv[1],sys.argv[2],Path(sys.argv[3]).resolve()),sort_keys=True,indent=2))

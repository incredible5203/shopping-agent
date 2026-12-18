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
import recheck16

CHECKS=('prior','intersections','interface','replay','reversal','timing','authority',
        'paths16','scope16','choice16','stock16','answers16','entry16','displays16',
        'payment','challenge','choices','shortages')


def project(op,result):
    if op=='choice16':
        return {k:result[k] for k in ('base',plan.ARM)}
    if op in ('displays16','answers16'):
        return dict(inputs=result['inputs'],arms=project('choice16',result['arms']))
    return result


def measure(op,paid):
    if op=='scope16':
        import scope16
        return scope16.scope()
    if op in ('stock16','entry16'):
        import importlib
        return importlib.import_module(op).run()
    if op in ('payment','challenge','choices','shortages'):
        import retained16
        return retained16.run(op)
    if op=='choice16':
        import choice16
        return choice16.run(paid,[plan.ARM])
    if op in ('displays16','answers16'):
        import displays16 as h
        with patch.object(sys,'argv',[op,plan.ARM]):
            if op=='answers16':
                import answers16 as q
                with patch.dict(h.CASES,{k:(q.PROPOSAL,True,x) for k,x in q.ANSWERS.items()},clear=True):
                    return h.run()
            return h.run()
    if op=='paths16':
        import paths16
        return dict(paths16.measure(v.write(plan.ARM),paid),base=v.PIN,trial=plan.PIN)
    return recheck16.run(op,paid)


def run(label,op,paid):
    path=FILES[label]
    raw=builder.actual(path).encode()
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
    reference=project(op,v.c.read(v.HERE/'out'/(op+'.json')))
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

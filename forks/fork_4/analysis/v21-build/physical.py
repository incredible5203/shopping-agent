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
ADJACENT=('choice16','stock16','entry16')
LEGACY=('payment','challenge','choices','shortages')
REPEATED=('shop17','groups17','width17')
FROZEN=('dialogue','inventory','endings')
ENTRY=('fields21','entry21','source21','permission21','duty21','shadow21')
STORE=('checkout','display','extended')
CHECKS=CORE+ADJACENT+LEGACY+REPEATED+FROZEN+ENTRY+STORE+('paths21','scope21','reach21','overlap21')


def adapted(name,before,after):
    file=v.HERE/(name+'.py')
    src=v.swap(file.read_text(),before,after)
    env=dict(__file__=str(file),__name__='v21_physical')
    exec(compile(src,str(file),'exec'),env)
    return env


def measure(op,paid):
    if op in FROZEN+REPEATED:
        sys.path.insert(0,str(HERE.parent/'v16-plan'))
    if op=='scope21':
        import scope21
        return scope21.scope()
    if op in REPEATED:
        import repeat21
        return repeat21.repeat(op)
    if op in FROZEN:
        # The old experiment identified each file by its stem. Both built files
        # are named agent.py. Recover the arm using the exact path in the input map.
        old=adapted('repeat21','v.variant(path.stem)',
                    'v.variant(next(k for k,file in files.items() if file==path))')
        return old['physical'](op)

    if op in STORE:
        import legacy21
        return legacy21.run(op)
    if op in ENTRY or op=='overlap21':
        if op in ('duty21','shadow21'):
            # The simulation imports its own catalog builder by bare module name.
            sys.modules.pop('build',None)
        return importlib.import_module(op).run()
    if op in LEGACY:
        import kept21
        return kept21.run(op)
    if op in ADJACENT:
        import adjacent21
        return adjacent21.run(op,paid)
    if op=='paths21':
        import paths21
        return dict(paths21.measure(v.write(plan.ARM),paid),base=v.PIN,trial=plan.PIN)
    if op=='reach21':
        import reach21
        return dict(reach21.measure(v.write(plan.ARM),paid),base=v.PIN,trial=plan.PIN)
    import recheck21
    return recheck21.run(op,paid)


def run(label,op,paid):
    path=FILES[label]
    raw=builder.actual(path).encode()
    assert op in CHECKS
    calls=Counter()
    write=v.write
    def select(arm,folder=None):
        if folder is not None:
            return write(arm,folder=folder)
        calls[arm]+=1
        if arm==plan.ARM:
            return path
        if arm=='base':
            return CONTROL
        return write(arm)
    with builder.implementation(), tempfile.TemporaryDirectory(dir=v.LAB.parent) as tmp, \
            patch.object(v,'LAB',Path(tmp)),patch.object(v,'write',select):
        result=measure(op,paid)
    reference=builder.expected(op)
    assert calls[plan.ARM]>0
    assert path.read_bytes()==raw and CONTROL.read_bytes()==v.base().encode()
    report=dict(file=str(path.relative_to(v.c.ROOT)), control=v.PIN,sha256=sha256(raw).hexdigest(),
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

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
REPEATED=('shop17','groups17','width17','customer17','sequence17','follow17')
FROZEN=('dialogue','inventory','endings')
APPLICATION=('schedule18','terms18','notice18','claims18','shipping18')
CHECKS=CORE+ADJACENT+LEGACY+REPEATED+FROZEN+APPLICATION+('paths18','scope18','reach18')


def adapted(name,before,after):
    file=v.HERE/(name+'.py')
    src=v.swap(file.read_text(),before,after)
    env=dict(__file__=str(file),__name__='v18_physical')
    exec(compile(src,str(file),'exec'),env)
    return env


def measure(op,paid):
    if op in APPLICATION+FROZEN+REPEATED:
        sys.path.insert(0,str(HERE.parent/'v16-plan'))
    if op=='scope18':
        import scope18
        return scope18.scope()
    if op in REPEATED:
        import repeat18
        return repeat18.repeat(op)
    if op in FROZEN:
        # The old experiment identified each file by its stem. Both built files
        # are named agent.py. Recover the arm using the exact path in the input map.
        old=adapted('repeat18','v.variant(path.stem)',
                    'v.variant(next(k for k,file in files.items() if file==path))')
        return old['physical'](op)
    if op in ('claims18','shipping18'):
        # Substitute file selection only. Alternate trials still run on temporary files.
        raw='source' if op=='claims18' else 'raw'
        start='        path.write_text('+raw+')'
        replacement=("        if arm in ('base',ARM):\n"
                     "            path=v.write(arm)\n"
                     "            assert path.read_text()=="+raw+"\n"
                     "        else:\n    "+start)
        return adapted(op,start,replacement)['run']()
    if op in APPLICATION:
        return importlib.import_module(op).run()
    if op in LEGACY:
        import kept18
        return kept18.run(op)
    if op in ADJACENT:
        import adjacent18
        return adjacent18.run(op,paid)
    if op=='paths18':
        import paths18
        return dict(paths18.measure(v.write(plan.ARM),paid),base=v.PIN,trial=plan.PIN)
    if op=='reach18':
        import reach18
        return dict(reach18.measure(v.write(plan.ARM),paid),trace=reach18.compare(),base=v.PIN,trial=plan.PIN)
    import recheck18
    return recheck18.run(op,paid)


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

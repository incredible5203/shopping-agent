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
REPEATED=('shop17','groups17','width17','customer17','sequence17','follow17')
FROZEN=('dialogue','inventory','endings')
APPLICATION=('terms18','notice18','claims18','shipping18','variation','answers16','displays16')
NEW=('catalog19','chain19','receipt19','contact19','delivery19','eight19','retry19','broad19','shopper','closing')
CHECKS=CORE+ADJACENT+LEGACY+REPEATED+FROZEN+APPLICATION+NEW+('paths19','scope19','reach19')


def adapted(name,before,after):
    file=v.HERE/(name+'.py')
    src=v.swap(file.read_text(),before,after)
    env=dict(__file__=str(file),__name__='v19_physical')
    exec(compile(src,str(file),'exec'),env)
    return env


def measure(op,paid):
    if op in APPLICATION+FROZEN+REPEATED+('delivery19','eight19','receipt19'):
        sys.path.insert(0,str(HERE.parent/'v16-plan'))
    if op=='scope19':
        import scope19
        return scope19.scope()
    if op in REPEATED:
        import repeat19
        return repeat19.repeat(op)
    if op in FROZEN:
        # The old experiment identified each file by its stem. Both built files
        # are named agent.py. Recover the arm using the exact path in the input map.
        old=adapted('repeat19','v.variant(path.stem)',
                    'v.variant(next(k for k,file in files.items() if file==path))')
        return old['physical'](op)
    if op in APPLICATION:
        import compare19
        return (compare19.replay if op in compare19.TRIALS else compare19.schedule)(op)
    if op in ('shopper','closing'):
        import revisit19
        return revisit19.run(op)
    if op=='receipt19':
        import receipt19
        return receipt19.run(['base','N','D','DU','DV','DUV','I','DUVI',plan.ARM,plan.ARM+'SP'])
    if op=='broad19':
        import broad19
        return {k:broad19.run(k,paid) for k in (plan.ARM,plan.ARM+'SP','wide')}
    if op=='retry19':
        old=adapted(op,"path=v.write('base',folder=v.LAB/('retry-'+kind))",
                    "path=v.write(ARM) if kind=='base' else v.write('base',folder=v.LAB/('retry-'+kind))")
        return old['run']()
    if op in NEW:
        return importlib.import_module(op).run()
    if op in LEGACY:
        import kept19
        return kept19.run(op)
    if op in ADJACENT:
        import adjacent19
        return adjacent19.run(op,paid)
    if op=='paths19':
        import paths19
        return dict(paths19.measure(v.write(plan.ARM),paid),base=v.PIN,trial=plan.PIN)
    if op=='reach19':
        import reach19
        return dict(reach19.measure(v.write(plan.ARM),paid),base=v.PIN,trial=plan.PIN)
    import recheck19
    return recheck19.run(op,paid)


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

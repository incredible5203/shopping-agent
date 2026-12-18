"""Replay each approved v29 panel on a physical file, including the original negative controls."""
from collections import Counter
from functools import cache
from hashlib import sha256
from pathlib import Path
import json,sys,tempfile
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, LAB, plan, v
EXTRA='coverage accepted carts paths preserve challenge prefix earlier events anatomy post empty scope contract-opening contract-answer contract-cart'.split()
FOCUS='joint cross payment new-end approval fabric new-authority checkout new-settle new-fabric build-duties groups fresh-confirmation fresh-ending fresh-settlement fresh-fibers fresh-statements'.split()

@cache
def matrix():
    return builder.expected('matrix85')['jobs']

def jobs():
    return [*EXTRA,'chain','denial','recovery',*('chosen-'+s for s in FOCUS),*matrix()]

def reference(name):
    if name in matrix():return matrix()[name]
    return builder.expected(name)

def digest(data):
    return sha256(json.dumps(data,sort_keys=True,default=sorted).encode()).hexdigest()

def perform(name,paid,select,text,path):
    if name.startswith('chosen-'):
        # The legacy groups driver chooses its shop module from the original argument position.
        with patch.object(sys,'argv',[str(v.HERE/'study29.py'),name[7:],plan.ARM]):
            import study29
            return study29.run(name[7:],[plan.ARM])
    if name in ('chain','denial','recovery'):
        from importlib import import_module
        return import_module(name+'29').run()
    if name in EXTRA or name=='timing':
        import retained29
        with patch.object(sys,'argv',[str(v.HERE/'retained29.py'),name,str(paid)]):
            return retained29.run(name,paid)
    if name.startswith('kept-'):
        # The older loader uses its input file stem as a second source lookup.
        sys.path.insert(0,str(plan.LAST))
        import carry28
        old=carry28.old.v
        make,previous=old.write,old.variant
        def measured(code,folder=None):
            if code==plan.ARM:
                old.variant(code)
                return select(code)
            return make(code,folder)
        def named(code):
            return text(plan.ARM) if code==path.stem else previous(code)
        with patch.multiple(old,write=measured,variant=named):return plan.one(name,paid)
    return plan.one(name,paid)

def run(label,name,paid):
    path=FILES[label]
    raw=builder.actual(path).encode()
    sys.modules.pop('build',None)
    sys.modules.pop('builder',None)
    sys.path[:]=[str(v.HERE),str(v.HERE.parent/'v8-plan'),str(v.HERE.parent/'v6-plan')]+[d for d in sys.path if not d.startswith(str(v.c.ROOT))]
    hits=Counter()
    write,variant=v.write,v.variant
    def select(arm,folder=None):
        if arm==plan.ARM:
            hits['physical']+=1
            if name=='coverage':witness.touch()
            return path
        if arm=='base':
            hits['control']+=1
            return CONTROL
        return write(arm,folder)
    def text(arm):
        if arm==plan.ARM:
            hits['text']+=1
            return path.read_text()
        return variant(arm)
    LAB.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=LAB) as tmp,patch.multiple(v,LAB=Path(tmp),variant=text,write=select):
        witness=Path(tmp)/'selected'
        result=perform(name,paid,select,text,path)
        if name=='coverage':
            assert witness.exists()
            hits['worker']=1
    assert hits['physical'] or hits['worker'] or name=='anatomy' and hits['text'],(name,hits)
    assert raw==path.read_bytes() and CONTROL.read_bytes()==v.base().encode()
    report=dict(file=str(path.relative_to(v.c.ROOT)),control=v.PIN,sha256=sha256(raw).hexdigest(),
                panel=name,lookups=hits)
    if name=='timing':
        original=builder.expected('timing')
        for k in ('baseline','sha256','digests','cases'):assert result[k]==original[k]
        assert not result['needs_review']
        report['result']=result
    else:
        observed=digest(result)
        expected=digest(reference(name))
        if observed!=expected:
            (LAB/(name+'-'+label+'-difference.json')).write_text(json.dumps(result,sort_keys=True,default=sorted))
            raise AssertionError((name,observed,expected))
        report['result_sha256']=observed
    return report

if __name__=='__main__':
    print(json.dumps(run(sys.argv[1],sys.argv[2],Path(sys.argv[3]).resolve()),sort_keys=True,indent=2))

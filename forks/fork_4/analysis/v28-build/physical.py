"""Exercise each real v28 file in its own interpreter and require the complete selected result."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys,json,tempfile
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, LAB, plan, v
EXTRA='coverage accepted carts paths preserve challenge prefix earlier events anatomy cross denial post empty scope new-authority new-end new-settle new-fabric groups fibers orders context approvals fabrics'.split()
CONTRACT=('contract-opening','contract-answer','contract-cart')

def jobs(paid=None):
    for name in (*EXTRA,*CONTRACT,*builder.expected('final-panels85')['jobs']):
        yield name,None

def reference(name):
    if name in EXTRA:return builder.expected('final-'+name)
    if name in CONTRACT:return builder.expected(name)
    return builder.expected('final-panels85')['jobs'][name]

def digest(data):
    return sha256(json.dumps(data,sort_keys=True,default=sorted).encode()).hexdigest()

def run(label,name,paid):
    path=FILES[label]
    raw=builder.actual(path).encode()
    sys.modules.pop('build',None)
    sys.modules.pop('builder',None)
    sys.path[:]=[str(v.HERE),str(v.HERE.parent/'v8-plan'),str(v.HERE.parent/'v6-plan')]+[d for d in sys.path if not d.startswith(str(v.c.ROOT))]
    hits=Counter()
    write,variant=v.write,v.variant
    def select(arm,folder=None):
        if arm==plan.SELECT:
            hits['physical']+=1
            if name=='coverage':witness.touch()
            return path
        if arm=='base':
            hits['control']+=1
            return CONTROL
        return write(arm,folder)
    def text(arm):
        if arm==plan.SELECT:
            hits['text']+=1
            return path.read_text()
        return variant(arm)
    with tempfile.TemporaryDirectory(dir=LAB) as tmp,patch.object(v,'LAB',Path(tmp)), \
            patch.object(v,'variant',text),patch.object(v,'write',select), \
            patch.multiple(plan.anatomy,ARM=plan.SELECT,PIN=plan.TARGET):
        witness=Path(tmp)/'selected'
        if name in CONTRACT:
            import contract28
            result=contract28.run(['P','X','Y','VPYFR',plan.SELECT],name.split('-')[1])
        elif name in EXTRA or name=='timing':
            # The group harness chooses its shop module from the original CLI position.
            with patch.object(sys,'argv',[str(v.HERE/'final28.py'),name,str(paid)]):
                result=plan.run(name,paid)
        else:
            import repeat28
            if name.startswith('kept-'):
                import carry28
                assert carry28.ARM==plan.SELECT and carry28.PIN==builder.PIN
                old=carry28.old.v
                make,previous=old.write,old.variant
                def measured(code,folder=None):
                    if code==plan.SELECT:
                        old.variant(code)
                        return select(code)
                    return make(code,folder)
                def named(code):
                    return text(plan.SELECT) if code==path.stem else previous(code)
                with patch.multiple(old,write=measured,variant=named):
                    result=repeat28.one(name,paid)
            else:
                result=repeat28.one(name,paid)
        if name=='coverage':
            assert witness.exists()
            hits['worker']=1
    assert hits['physical'] or hits['worker'] or name=='anatomy' and hits['text'],(name,hits)
    assert raw==path.read_bytes() and CONTROL.read_bytes()==v.base().encode()
    report=dict(file=str(path.relative_to(v.c.ROOT)),control=v.PIN,sha256=sha256(raw).hexdigest(),
                panel=name,lookups=hits)
    if name=='timing':
        original=builder.expected('final-timing')['result']
        for k in ('baseline','sha256','digests','cases'):
            assert result['result'][k]==original[k]
        assert not result['result']['needs_review']
        report['result']=result['result']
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

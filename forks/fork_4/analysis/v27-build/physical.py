"""Reproduce the 103 split comparisons plus three targeted controls on each real file."""
from collections import Counter
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import runpy,sys,tempfile
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, LAB, plan, v
EXTRA=('visible27','slots27','empty27')

def jobs(paid):
    for name in (*builder.expected('split27')['jobs'],*EXTRA):
        yield name,None

def reference(name):
    if name in EXTRA:
        return sha256(json.dumps(builder.expected(name),sort_keys=True).encode()).hexdigest()
    return builder.expected('split27')['jobs'][name]['sha256']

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
            if name=='coverage27':witness.touch()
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
    buf=StringIO()
    with tempfile.TemporaryDirectory(dir=LAB) as tmp,patch.object(v,'LAB',Path(tmp)), \
            patch.object(v,'variant',text),patch.object(v,'write',select),redirect_stdout(buf):
        witness=Path(tmp)/'selected'
        if name.startswith('kept-'):
            # Preserve the old driver and its controls. Route its final arm through
            # the physical input even when the older loader uses the file stem.
            plan.audit.ARM,plan.audit.PIN=plan.SELECT,plan.TARGET
            import carry27
            assert carry27.ARM==plan.SELECT and carry27.PIN==builder.PIN
            old=carry27.old.v
            make=old.write
            def measured(code,folder=None):
                if code==plan.SELECT:
                    old.variant(code)
                    return select(code)
                return make(code,folder)
            previous=old.variant
            def named(code):
                # repeat22 checks the supplied path by its stem, which is now agent.
                return text(plan.SELECT) if code==path.stem else previous(code)
            with patch.multiple(old,write=measured,variant=named):
                plan.one(name,paid)
        elif name in EXTRA:
            runpy.run_path(str(v.HERE/(name+'.py')),run_name='__main__')
        else:
            plan.one(name,paid)
        if name=='coverage27':
            assert witness.exists()
            hits['worker']=1
    assert hits['physical'] or hits['worker'] or name=='anatomy27' and hits['text'],(name,hits)
    assert raw==path.read_bytes() and CONTROL.read_bytes()==v.base().encode()
    result=json.loads(buf.getvalue())
    report=dict(file=str(path.relative_to(v.c.ROOT)),control=v.PIN,sha256=sha256(raw).hexdigest(),
                panel=name,lookups=hits)
    if name=='carry27':
        previous=builder.expected('split27')['jobs'][name]['difference']['result']
        for k in ('baseline','sha256','digests','cases'):
            assert result['result'][k]==previous[k]
        assert not result['result']['needs_review']
        report['result']=result['result']
    else:
        digest=sha256(json.dumps(result,sort_keys=True).encode()).hexdigest()
        if digest!=reference(name):
            (LAB/(name+'-'+label+'-difference.json')).write_text(buf.getvalue())
            raise AssertionError((name,digest,reference(name)))
        report['result_sha256']=digest
    return report

if __name__=='__main__':
    print(json.dumps(run(sys.argv[1],sys.argv[2],Path(sys.argv[3]).resolve()),sort_keys=True,indent=2))

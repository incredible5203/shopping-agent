"""Run one original planning panel against a physical file and the frozen v23 control."""
from collections import Counter
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, LAB, plan, v
import batch24

def jobs(paid):
    yield from batch24.tasks(paid)
    from selected24 import UNITS
    for name,codes in UNITS.items():
        yield 'selected-'+name,['probe24',name,*codes.split(),plan.ARM]
    yield 'buyer',['safety24','reply','F','L','FG','LG','FLG',plan.ARM]
    for k in ('price','shade'):
        yield 'extra-'+k,['more24',k]
    for k in ('edit24','switch24','width24'):
        yield k,[k]


def run(label,name,paid):
    path=FILES[label]
    raw=builder.actual(path).encode()
    script,*args=dict(jobs(str(paid)))[name]
    source=v.HERE/(script+'.py')
    body=source.read_text()
    if name=='anatomy24':
        # Running the planning file as __main__ binds its own literal pin.
        body=v.swap(body,plan.PIN,builder.PIN)
    if script=='carry24':
        # The older driver generates other arms in its own directory. Keep that
        # layout for the controls and open the measured file by its real path.
        body=v.swap(body,'    raw=old.v.variant',"""    previous_write=old.v.write
    def from_disk(code,folder=None):
        if code==ARM:
            used.append(code)
            return v.write(code)
        return previous_write(code,folder)
    raw=old.v.variant""")
        body=v.swap(body,'patch.multiple(old.v,variant=inject,','patch.multiple(old.v,write=from_disk,variant=inject,')
        body=v.swap(body,'        if code==ARM:\n            used.append(code)\n            return v.variant(code)',
                    '        if code in (ARM,"agent"):\n            used.append(code)\n            return v.variant(ARM)')
    # Reproduce the planning script's own import order. Several historical
    # runners have a local module named build or builder.
    sys.modules.pop('build',None)
    sys.modules.pop('builder',None)
    sys.path[:]=[str(v.HERE),str(v.HERE.parent/'v8-plan'),str(v.HERE.parent/'v6-plan')]+[d for d in sys.path if not d.startswith(str(v.c.ROOT))]
    hits=Counter()
    write,variant=v.write,v.variant
    def select(arm,folder=None):
        if arm==plan.ARM:
            hits['physical']+=1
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
    buf=StringIO()
    with patch.object(plan,'PIN',builder.PIN),tempfile.TemporaryDirectory(dir=LAB) as tmp, patch.object(v,'LAB',Path(tmp)), \
            patch.object(v,'variant',text),patch.object(v,'write',select), \
            patch.object(sys,'argv',[str(source),*args]),redirect_stdout(buf):
        exec(compile(body,str(source),'exec'),dict(__name__='__main__',__file__=str(source)))
    assert hits['physical'] or name=='anatomy24' and hits['text'],(name,hits)
    assert raw==path.read_bytes() and CONTROL.read_bytes()==v.base().encode()
    result=json.loads(buf.getvalue())
    if name=='anatomy24':
        # The new read in field_halt shifts the remaining line numbers.
        with builder.implementation():
            reference=json.loads(json.dumps(plan.graph(),default=sorted))
    else:
        reference=builder.expected(name)
    report=dict(file=str(path.relative_to(v.c.ROOT)),control=v.PIN,sha256=sha256(raw).hexdigest(),
                panel=name,lookups=hits)
    if name=='kept-timing':
        reference,result=reference['result'],result['result']
        for k in ('baseline','sha256','digests','cases'):
            assert result[k]==reference[k]
        assert not result['needs_review']
        report['result']=result
    else:
        if result!=reference:
            (LAB/(name+'-'+label+'-difference.json')).write_text(buf.getvalue())
            raise AssertionError(name)
        report['result_sha256']=sha256(json.dumps(result,sort_keys=True).encode()).hexdigest()
    return report


if __name__=='__main__':
    print(json.dumps(run(sys.argv[1],sys.argv[2],Path(sys.argv[3]).resolve()),sort_keys=True,indent=2))

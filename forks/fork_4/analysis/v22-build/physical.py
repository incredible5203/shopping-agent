"""Run one original planning panel against a physical file and the frozen v21 control."""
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
import measure22


def run(label,name,paid):
    path=FILES[label]
    raw=builder.actual(path).encode()
    script,*args=dict(measure22.jobs(str(paid)))[name]
    source=v.HERE/(script+'.py')
    body=source.read_text()
    if script=='repeat22':
        body=v.swap(body,'v.variant(path.stem)','v.variant(next(k for k,file in files.items() if file==path))')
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
    with tempfile.TemporaryDirectory(dir=LAB) as tmp, patch.object(v,'LAB',Path(tmp)), \
            patch.object(v,'variant',text),patch.object(v,'write',select), \
            patch.object(sys,'argv',[str(source),*args]),redirect_stdout(buf):
        exec(compile(body,str(source),'exec'),dict(__name__='__main__',__file__=str(source)))
    assert hits['physical'] or name=='anatomy22' and hits['text'],(name,hits)
    assert raw==path.read_bytes() and CONTROL.read_bytes()==v.base().encode()
    result=json.loads(buf.getvalue())
    reference=builder.expected(name)
    report=dict(file=str(path.relative_to(v.c.ROOT)),control=v.PIN,sha256=sha256(raw).hexdigest(),
                panel=name,lookups=hits)
    if name=='timing':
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

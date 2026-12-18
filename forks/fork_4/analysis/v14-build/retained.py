"""Run retained suites and the selected mechanism on each physical v14 file."""
from contextlib import redirect_stdout
from functools import partial
from io import StringIO
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, HERE, plan, v
import controls14

LAB=v.LAB.parent/'v14-build'/'retained'


def measure(path,selected,file):
    if file.stem==selected:
        assert path.read_bytes()==file.read_bytes()
        file=path
    return evaluate(file)


def run(label,op,paid):
    path=FILES[label]
    raw=builder.actual(path).encode()
    calls=[]
    write=v.write
    def select(arm):
        calls.append(arm)
        if arm==plan.ARM:
            return path
        if arm=='base':
            return CONTROL
        assert op=='trace' and arm=='A'
        return write(arm)
    capture=StringIO()
    with patch.object(v,'write',select),patch.object(v,'LAB',LAB/label),redirect_stdout(capture):
        if op=='matrix':
            global evaluate
            import matrix12
            evaluate=matrix12.evaluate
            arm=matrix12.controls.previous.b.p.r.ARM
            with patch.object(matrix12,'evaluate',partial(measure,path,arm)):
                controls14.run(plan.ARM,op,paid)
        else:
            controls14.run(plan.ARM,op,paid)
    # The outer controls pin the file before the inner retained harness loads it.
    assert calls==(['base','A',plan.ARM] if op=='trace' else [plan.ARM,plan.ARM]),calls
    assert path.read_bytes()==raw and CONTROL.read_bytes()==v.base().encode()
    if op not in ('collect','history','static'):
        return
    record=json.loads(capture.getvalue())
    assert record['sha256']==plan.PIN
    if op=='collect':
        expected=v.c.read(v.HERE/'out'/(plan.ARM+'.json'))
        times=record['checks']['limits']
        assert times['median_ms']<=20 and not times['needs_review']
        assert times['results']==expected['checks']['limits']['results']
        expected['checks']['limits']=times
        assert record==expected
        record['label']=label
    elif op=='history':
        assert record==v.c.read(v.HERE/'out'/('history-'+plan.ARM+'.json'))
    else:
        assert record['static_checks_pass']
    print(json.dumps(record,sort_keys=True,indent=2))


if __name__=='__main__':
    run(sys.argv[1],sys.argv[2],Path(sys.argv[3]).resolve() if len(sys.argv)>3 else None)

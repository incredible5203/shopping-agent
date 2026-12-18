"""Run retained suites and the selected mechanism on each physical v28 file."""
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
import controls28

LAB=v.LAB.parent/'v28-build'/'retained'


def measure(path,selected,file):
    if file.stem==selected:
        assert path.read_bytes()==file.read_bytes()
        file=path
    return evaluate(file)


def run(label,op,paid):
    path=FILES[label]
    raw=builder.actual(path).encode()
    calls=[]
    def select(arm):
        calls.append(arm)
        if arm==plan.SELECT:
            return path
        if arm=='base':
            return CONTROL
        raise AssertionError(arm)
    capture=StringIO()
    with patch.object(v,'write',select),patch.object(v,'LAB',LAB/label),redirect_stdout(capture):
        if op=='matrix':
            global evaluate
            import matrix12
            evaluate=matrix12.evaluate
            arm=matrix12.controls.previous.b.p.r.ARM
            with patch.object(matrix12,'evaluate',partial(measure,path,arm)):
                controls28.run(plan.SELECT,op,paid)
        else:
            controls28.run(plan.SELECT,op,paid)
    # The outer controls pin the file before the inner retained harness loads it.
    assert calls==([plan.SELECT,plan.SELECT,"base"] if op=='trace' else [plan.SELECT,plan.SELECT]),calls
    assert path.read_bytes()==raw and CONTROL.read_bytes()==v.base().encode()
    if op in ('history','static'):
        data=json.loads(capture.getvalue())
    else:
        data=v.c.read(LAB/label/plan.SELECT/'source/source'/(op+'.json'))
    assert data['sha256']==builder.PIN
    if op=='static':
        assert data['static_checks_pass']
    else:
        expected=builder.expected('final-'+op)
        if op=='limits':
            times=data['result']
            assert times['median_ms']<=20 and not times['needs_review']
            assert times['results']==expected['result']['results']
        else:
            if op in ('panels','matrix','interactions','decisions'):
                assert data['result']['equal_except_verified_file_identity']
            assert data==expected,op
    return data


if __name__=='__main__':
    label,op=sys.argv[1:3]
    data=run(label,op,Path(sys.argv[3]).resolve() if len(sys.argv)>3 else None)
    (HERE/'out'/(op+'-'+label+'.json')).write_text(json.dumps(data,sort_keys=True,indent=2)+'\n')

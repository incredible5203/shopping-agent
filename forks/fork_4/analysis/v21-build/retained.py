"""Run retained suites and the selected mechanism on each physical v21 file."""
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
import controls21

LAB=v.LAB.parent/'v21-build'/'retained'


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
        if arm==plan.ARM:
            return path
        if arm=='base':
            return CONTROL
        raise AssertionError(arm)
    capture=StringIO()
    with builder.implementation(),patch.object(v,'write',select),patch.object(v,'LAB',LAB/label),redirect_stdout(capture):
        if op=='matrix':
            global evaluate
            import matrix12
            evaluate=matrix12.evaluate
            arm=matrix12.controls.previous.b.p.r.ARM
            with patch.object(matrix12,'evaluate',partial(measure,path,arm)):
                controls21.run(plan.ARM,op,paid)
        else:
            controls21.run(plan.ARM,op,paid)
    # The outer controls pin the file before the inner retained harness loads it.
    assert calls==([plan.ARM,plan.ARM,"base"] if op=='trace' else [plan.ARM,plan.ARM]),calls
    assert path.read_bytes()==raw and CONTROL.read_bytes()==v.base().encode()
    if op not in ('collect','history','static'):
        return
    record=json.loads(capture.getvalue())
    assert record['sha256']==builder.PIN
    if op=='collect':
        expected=builder.expected(plan.ARM)
        times=record['checks']['limits']
        assert times['median_ms']<=20 and not times['needs_review']
        assert times['results']==expected['checks']['limits']['results']
        expected['checks']['limits']=times
        # The inner comparator first checks each full result against the retained
        # fixtures, then hashes that result including the physical file identity.
        for key in ('panels','prefixes','matrix','interactions','decisions'):
            item=record['checks'][key]
            assert item['equal_except_verified_file_identity']
            expected['checks'][key]['comparison_digest']=item['comparison_digest']
        assert record==expected
        record['label']=label
    elif op=='history':
        assert record==builder.expected('history-'+plan.ARM)
    else:
        assert record['static_checks_pass']
    print(json.dumps(record,sort_keys=True,indent=2))


if __name__=='__main__':
    run(sys.argv[1],sys.argv[2],Path(sys.argv[3]).resolve() if len(sys.argv)>3 else None)

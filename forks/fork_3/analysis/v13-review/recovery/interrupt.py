"""Cross an actual strict improvement with the store rejecting one cart edit."""
import json
from pathlib import Path
import runpy

probe = runpy.run_path(str(Path(__file__).with_name('probe.py')))


def run():
    f = probe['load']()
    rows = []
    for c in probe['cases']():
        if c['panel']!='objective' or c['cap']!=11 or c['variant']!='better':
            continue
        for refused in (1,2):
            case = dict(c, refused=refused)
            results = {}
            for arm in ('native','strict_gain'):
                wire, _ = probe['exercise'](f,case,arm)
                assert wire == probe['exercise'](f,case,arm,preview=True)[0]
                results[arm] = wire
            rows.append(dict(pick=c['pick'],reverse=c['reverse'],refused=refused,**results))
    assert len(rows)==12
    return dict(v13=probe['PIN'],rows=rows)


if __name__ == '__main__':
    data = run()
    print(json.dumps(data,indent=2))

"""Fresh script for each request. Preserve the accepted v11 control schedules."""
import contextlib
import io
import sys
import lzma
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from unittest.mock import patch
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from control12 import base, check, HERE
from trial12 import variant

SELECTED = 'RJHWTLBUEPI'
def panel(pair):
    arm,lane = pair
    with patch.object(check.panel11, 'trial', lambda _:variant(arm)),contextlib.redirect_stdout(io.StringIO()):
        _,_,rows=check.panel11.group((check.FINAL,lane))
    print(arm,lane,dict(Counter(r['result'] for r in rows.values())),flush=True)
    return lane,arm,check.d.e.normalized(rows)

def run():
    data=base.read('panel.json.xz')
    out={lane:{'v11':rows[check.FINAL]} for lane,rows in data.items()}
    tasks=[(SELECTED,lane) for lane in out]
    tasks.extend((arm,lane) for arm,lane in (
        ('G','standard'),('R','standard'),('RJ','standard'),('V','ignore-guide'),
        ('W','ignore-guide'),('RJWTB','ignore-guide'),('RJWTB','standard'),
        ('RJWTB','literal'),('EP','literal'),('RJWTBEP','literal'),('RJHWTBU','standard'),('EPI','literal')))
    with ProcessPoolExecutor(max_workers=4) as pool:
        for lane,arm,rows in pool.map(panel,tasks):
            assert rows.keys()==out[lane]['v11'].keys()
            out[lane][arm]=rows
    return out

if __name__=='__main__':
    assert __debug__
    (HERE/'panels.json.xz').write_bytes(lzma.compress(base.encode(run()).encode(),preset=4))

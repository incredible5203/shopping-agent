"""Re-run the unchanged strict history comparisons. Preserve all rejections."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from concurrent.futures import ProcessPoolExecutor
from unittest.mock import patch
from control12 import base, check, HERE
from trial12 import variant

def history(pair):
    arm,k = pair
    code=variant(arm)
    digest=base.sha(code.encode())
    with patch.object(check.ex.build,'source',lambda _:code),patch.object(check.ex.build,'SHA',digest):
        try:
            actual=check.ex.exercise(k,'agent.py')
            if k=='additional':
                expected=dict(base.read('../v10/additional.json'),sha256=digest)
                assert check.d.e.normalized(actual)==expected
        except AssertionError as error:
            import traceback
            frames=traceback.extract_tb(error.__traceback__)
            reason=[Path(f.filename).name+':'+str(f.lineno) for f in frames[1:]]
            message=str(error)
            # The historical comparator lists unequal sections by iterating a set.
            if k=='edges' and error.args and isinstance(error.args[0],tuple):
                suite, sections=error.args[0]
                message=str((suite,sorted(sections)))
            result=dict(matched=False,location=reason,error=message[:250])
        else:
            result=dict(matched=True,digest=base.prior.digest(actual))
    print(arm,k,result,flush=True)
    return k,result

def run(arm):
    with ProcessPoolExecutor(max_workers=4) as pool:
        return dict(pool.map(history,[(arm,k) for k in check.ex.SUITES if k!='terms']))

if __name__=='__main__':
    assert __debug__
    for arm in sys.argv[1:]:
        data=run(arm)
        (HERE/('history-'+arm+'.json')).write_text(base.encode(data))

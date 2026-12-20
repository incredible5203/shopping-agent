"""Isolate the 89-byte addition in the original v12 comparison."""
from pathlib import Path
import sys, traceback
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bounded import HERE, base, trial
sys.path.insert(0,str(HERE.parents[1]/'v12'))
import independent
if __name__=='__main__':
    assert __debug__
    for arm in ('B','W','K'):
        s=trial(arm)
        independent.check.load(s)
        try:
            independent.mixed_offer(s)
        except AssertionError as exc:
            last=traceback.extract_tb(exc.__traceback__)[-1]
            print(arm,len(s.encode()),'comparison failed',last.name,last.lineno,last.line)
            assert arm=='W' and last.name=='load' and 'len(raw)<900000' in last.line.replace(' ','')
        else:
            assert arm!='W'
            print(arm,len(s.encode()),'comparison passed')

"""Fast checks of named seams before the full store matrix. Writes no evidence."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from variants24 import *
import pages23 as p,replace23 as r

def log(arm):
    code=variant(arm)
    print(arm,identity(arm),flush=True)
    a=ex.load(code)
    for mode in ('forbidden','permitted','paid','paid-note','disputed','single','short','question','missing','switch','unknown','zero'):
        for two in (False,True):
            x=p.one(a,p.PAIRS[0],mode,two)
            print(arm,mode,int(two),int(x['correct']),x['actual'],x['expected'],x['fees'],x['terminal'],x['requests'],x['shape'],flush=True)
    for k in ('wrong-id','normal','compound','rich','alternative','both','discount','linked'):
        x=r.one(a,'separate/'+k)
        print(arm,k,x['result'],x['terminal'],x['requests'],flush=True)
if __name__=='__main__':
    for arm in sys.argv[1:]:log(arm)

"""A new contact can expose a previously correct purchase to a wrong nonempty interpretation."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial42 import *
import cost42 as c
def designs():
    return itertools.product(('lowest','second'),(0,1,2,4),('conflict','blank'),(14,19,30),(4,15))
if __name__=='__main__':
    c.f.t,c.f.reader,c.f.store=setup(Path(sys.argv[1]))
    data={}
    for a in ('B','G','W','GW','C'):
        m=c.f.store.load(a)
        data[a]=[c.one(m,*case) for case in designs()]
        print(a,Counter((x['target'],x['fault'],x['grade'],y['grade']) for x,y in zip(data['B'],data[a])),flush=True)
    write('conflict.json.xz',data)

"""Only module reuse varies. Episodes receive new environments and state."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import turns41 as turns
from trial41 import *

def replay(directory):
    turns.scope,turns.store=setup(directory)
    turns.h=turns.scope.h
    patterns=[('reader',1,'plain',0,'empty first'),('transfer',4,'separate',0,'empty first'),
              ('core',2,'first',1,'good'),('duty reader',0,'correction',0,'empty first'),
              ('direction',3,'last',1,'good'),('other need',3,'plain',1,'good'),
              ('missing under pressure',3,'polite',0,'empty first'),('new replies',5,'only',0,'empty first')]
    designs=list(turns.designs())
    ids=[next(i for i,d in enumerate(designs) if (d[0],d[1],d[2] if d[0]=="duty reader" else d[4],d[3],d[6])==spec) for spec in patterns]
    out=[]
    for arm in ('B','Y'):
        for visit,order in [('isolated',ids),('forward',ids),('reverse',ids[::-1]),
                  ('blocked',[x for i in ids for x in [i,i]]),('interleaved',(ids[::2]+ids[1::2])*2)]:
            if visit!='isolated':mod=turns.store.load(arm)
            for pos,i in enumerate(order):
                if visit=='isolated':mod=turns.store.load(arm)
                item=turns.scenario(mod,designs[i])
                out.append(dict(arm=arm,visit=visit,position=pos,case=i,digest=sha(json.dumps(item,sort_keys=True).encode())))
    return out
if __name__=='__main__':
    data=replay(Path(sys.argv[1]))
    write('visits.csv',table(data))
    print(len(data))

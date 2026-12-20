"""Record the actual visible choices and a fixed false interpretation on stores of different depth."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from orders46 import *
def design():
    return itertools.product(('lowest','second'),(0,1,2,4),('conflict','blank'),(12,14,16,19,30),(4,15))
def measure(m,a,c):
    target,cue,fault,steps,latency=c
    calls=[]
    real=m.Loom.hear_answer
    def hear(o,num,labels,*args):
        choices=[(m._fact_block(r) or {}).get('pattern') for r in o.full.values()]
        calls.append(dict(choices=choices,labels=labels[:],left=o.left()))
        return real(o,num,labels,*args)
    with patch.object(m.Loom,'hear_answer',hear):
        x=cost42.one(m,*c)
    assert calls
    return dict(arm=a,target=target,cue=cue,fault=fault,steps=steps,latency=latency,
        contacts=x['contacts'],left=calls[0]['left'],distinct=len(set(calls[0]['choices'])),visible=calls[0]['choices'],
        question=x['first'],first=x['answer1'],retry=x['second'],second=x['answer2'],
        stored=[s for r in x['events'] for s in r.get('active',[])],end=x['end'],amount=x['amount'],
        grade=x['grade'],calls=x['calls'],micro=x['micro'],actions=x['actions'])
def series(a):
    m=f.store.load(a)
    out=[measure(m,a,c) for c in design()]
    print(a,len(out),sum(x['grade'] for x in out),flush=True)
    return out
if __name__=='__main__':
    setup_env(Path(sys.argv[1]))
    with ProcessPoolExecutor(3) as pool:
        out=[r for part in pool.map(series,('B','CREDPJHA','CREDPJHAV')) for r in part]
    if '--record' in sys.argv:write('limited.csv',table(out))
    assert table(out)==(HERE/'limited.csv').read_text()

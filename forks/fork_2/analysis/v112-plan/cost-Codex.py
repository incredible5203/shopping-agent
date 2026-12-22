"""Count fact projections exactly. CPU observations are descriptive, with no network or wall-time gate."""
from pathlib import Path
import runpy,sys,json,time,statistics
K=Path(__file__).resolve().parent
M=runpy.run_path(str(K.parent/'v111-plan/race61/measure-Codex.py'))
def measure(m,size,mode):
    s=M['shop'](m)
    s.id_key='id'
    def row(i,v):return dict(id='p-'+str(100000000000+i),aisle='frames',price=414,traits=dict(width=f'{v} mm',color='blue'))
    for i in range(size):s.absorb(row(i,i+1))
    assert len(s.full)==size
    s.record_words('keys');s.unit_sizes()
    count=0
    glob=m.Loom.absorb.__globals__
    saved=glob['_facts']
    def instrument(x):
        nonlocal count
        count+=1
        return saved(x)
    glob['_facts']=instrument
    start=time.process_time_ns()
    hit=bad=0
    try:
        for i in range(60):
            v=1 if mode in ('same','unread')else 1+i//10 if mode=='occasional'else 2+i
            last=s.unit_cache[1]
            s.absorb(row(0,v))
            if mode!='unread':
                s.record_words('keys')
                values=s.unit_sizes()['mm']
                hit+=s.unit_cache[1]is not last
                bad+=values[0]!=v
    finally:
        elapsed=time.process_time_ns()-start
        glob['_facts']=saved
    return dict(rebuilds=hit,wrong=bad,projections=count),elapsed
if __name__=='__main__':
    q,out=map(Path,sys.argv[1:])
    arms={n:M['load'](q,n) for n in ('base','paired','selected')}
    summary={}
    for size in (1,64,256):
        for mode in ('unread','same','occasional','constant'):
            trials={}
            for i in range(5):
                for name in (list(arms)if i%2==0 else list(reversed(arms))):
                    obs,t=measure(arms[name],size,mode)
                    group=trials.setdefault(name,dict(ops=obs,times=[]))
                    assert obs==group['ops']
                    group['times'].append(t)
            entry=summary[f'{size}/{mode}']={k:dict(**v['ops'],median_cpu_us=round(statistics.median(v['times'])/1000))for k,v in trials.items()}
            assert not entry['selected']['wrong'] and not entry['paired']['wrong']
            print(size,mode,entry,flush=True)
    (out/'cost-Codex.json').write_text(json.dumps(summary,indent=1,sort_keys=True)+'\n')

"""Measure paired local work and recheck all results and the remaining ending step."""
from pathlib import Path
from statistics import median
import json,sys,runpy,lzma,time
J=Path(__file__).resolve().parent
R=runpy.run_path(str(J/'trace-Codex.py'))
D=R['G']
arms=R['names']
def measure(q):
    pairs={n:D['pair'](R['B']['W'],q,n)for n in arms}
    tasks=[(dict(visit=visit),c,expected,n,k)for n,k,visit,c,expected in R['sample']()]
    for a in arms:
        for i in [0,len(tasks)//2,-1]:tasks[i][0]['visit'](pairs[a],tasks[i][1])
    out={a:[]for a in arms}
    for order,sequence in enumerate((tasks,tasks[::-1])):
        for j,(m,c,expected,group,key)in enumerate(sequence):
            cycle=arms[j%3:]+arms[:j%3]
            for a in cycle if not order else cycle[::-1]:
                start=time.perf_counter_ns()
                tick=time.process_time_ns()
                row=m['visit'](pairs[a],c)
                cpu=time.process_time_ns()-tick
                wall=time.perf_counter_ns()-start
                assert json.loads(D['pack'](row))==expected[a],(a,group,key)
                left=c['limit']-len(row['actions'])
                assert left>=0 and row['actions'][-1]['role']in ('buy','refuse')
                out[a].append([order,group,key,wall,cpu,left])
    return out
def summarize(out):
    result={}
    for arm,values in out.items():
        stats=dict(rows=len(values),min_remaining=min(row[-1]for row in values))
        for title,pos in (('wall',3),('cpu',4)):
            ts=sorted(row[pos]for row in values)
            stats[title+'_ms']={k:round(value/1e6,4)for k,value in dict(median=median(ts),p95=ts[95*len(ts)//100],maximum=max(ts)).items()}
        assert stats['wall_ms']['maximum']<1000
        result[arm]=stats
    for a,b,c in zip(*(out[n]for n in arms),strict=True):
        assert a[:3]==b[:3]==c[:3]and a[5]<=b[5]<=c[5]
    return result
if __name__=='__main__':
    q=Path(sys.argv[1]).resolve()
    f=q/'timing-Codex.json.xz'
    if q!=J:f.write_bytes(lzma.compress(D['pack'](measure(q))))
    result=dict(stats=summarize(D['unpack'](f)),archive=D['sha'](f.read_bytes()))
    dest=f.with_suffix('')
    if q==J:assert json.loads(dest.read_bytes())==result
    else:dest.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    print(result)

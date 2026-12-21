"""Measure paired local work and recheck all results and the remaining ending step."""
from pathlib import Path
from statistics import median
import json,sys,runpy,lzma,time
J=Path(__file__).resolve().parent
P=J.parent/'v92-plan'
D=runpy.run_path(str(P/'dialogue-Codex.py'))
L=runpy.run_path(str(J/'lamps-Codex.py'))
arms=('base91','terms92')
def measure(q):
    pairs={n:L['load'](q,n)for n in arms}
    tasks=[]
    for group in ('studio','paper','wording','currency'):
        m,cs=D['cases'](group)
        data=D['unpack'](P/f'dialogue-{group}-Codex.json.xz')
        base=D['control'](group)or data['base']
        by={a:base|data['delta'][a]for a in arms}
        for k in sorted(cs)[::17]:tasks.append((m,cs[k],{a:by[a][k]for a in arms},group,k))
    for a in arms:
        for i in [0,len(tasks)//2,-1]:tasks[i][0]['visit'](pairs[a],tasks[i][1])
    out={a:[]for a in arms}
    for order,sequence in enumerate((tasks,tasks[::-1])):
        for j,(m,c,expected,group,key)in enumerate(sequence):
            for a in arms if (j+order)%2==0 else arms[::-1]:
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
    assert [r[:3]+r[5:]for r in out['terms92']]==[r[:3]+r[5:]for r in out['base91']]or all(a[:3]==b[:3]and a[5]>=b[5]for a,b in zip(out['terms92'],out['base91'],strict=True))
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

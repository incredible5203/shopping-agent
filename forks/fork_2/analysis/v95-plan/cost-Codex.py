"""Rotate order, time local CPU and wall work, and compare the unmodified physical records."""
from pathlib import Path
from statistics import median
import time,sys,runpy,json,lzma
J=Path(__file__).resolve().parent
D=runpy.run_path(str(J/'decision-Codex.py'))
T=D['T']
def measure(q):
    arms=['base94','bound95']
    mods=[D['pair'](q,a)for a in arms]
    archive=D['unpack'](J/'decision-Codex.json.xz')
    tasks=[]
    for n in ('interaction','loop-ties','turns','ceilings','scheduled','replies','nursery','conditions','between','water','currency','holdout'):
        m,cs,b=D['reference'](n)
        changed=archive[n]['bound95']
        for k in sorted(set(sorted(cs)[::61])|set(sorted(changed)[::31])):
            tasks.append((n,k,m,cs[k],b[k],changed.get(k,b[k])))
    for p in (0,-1):
        for mod in mods:tasks[p][2](mod,tasks[p][3])
    data=[]
    for i,seq in enumerate((tasks,tasks[::-1])):
        for j,(n,k,m,c,b,t)in enumerate(seq):
            r=[i,n,k,None,None]
            for a in ((0,1)if j%2==0 else (1,0)):
                start=time.perf_counter_ns()
                cpu=time.process_time_ns()
                obs=m(mods[a],c)
                r[3+a]=[time.process_time_ns()-cpu,time.perf_counter_ns()-start,c['limit']-len(obs['actions'])]
                assert json.loads(D['pack'](obs))==(b,t)[a]
            data.append(r)
    return data
def stats(data):
    out={}
    for group in sorted({v[1]for v in data}|{'all'}):
        rows=[v for v in data if group=='all'or v[1]==group]
        assert all(0<=v[3][-1]<=v[4][-1]for v in rows)
        tab=out[group]=dict(rows=len(rows),min_remaining=min(v[4][-1]for v in rows))
        for i,k in enumerate(('cpu','wall')):
            delta=[(v[4][i]-v[3][i])/1e6 for v in rows]
            tab[k+'_paired_median_ms']=round(median(delta),4)
            for p,name in ((3,'base94'),(4,'bound95')):
                values=sorted(v[p][i]/1e6 for v in rows)
                tab[name+'_'+k+'_ms']=[round(median(values),4),round(values[len(values)*95//100],4),round(values[-1],4)]
    return out
if __name__=='__main__':
    f=J/'cost-Codex.json.xz'
    if sys.argv[1]!='--check':f.write_bytes(lzma.compress(D['pack'](measure(Path(sys.argv[1]))),preset=3))
    record=dict(archive=D['sha'](f.read_bytes()),results=stats(D['unpack'](f)))
    if sys.argv[1]!='--check':f.with_suffix('').write_text(json.dumps(record,indent=1,sort_keys=True)+'\n')
    assert T['read'](f.with_suffix(''))==record
    print(record['results']['all'])

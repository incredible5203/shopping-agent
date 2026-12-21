"""Repeat the slow path with GC callbacks and counterbalanced execution order."""
from pathlib import Path
import gc,sys,json,runpy,lzma,time
J=Path(__file__).resolve().parent
S=runpy.run_path(str(J/'timing-Codex.py'))
D=S['D']
def collect(q,reverse):
    # Keep the original warming sequence, source and case order fixed.
    src=(J/'timing-Codex.py').read_text()
    raw=src[src.index('def measure'):src.index('def summarize')]
    assert raw.count('row=m[')==1
    raw=raw.replace('                start=time.perf_counter_ns()',"""                events.clear()
                start=time.perf_counter_ns()""").replace('wall,cpu,left])','wall,cpu,left,list(events)])')
    if reverse:raw=raw.replace('(j+order)%2==0','(j+order)%2==1')
    events=[]
    env=dict(S,events=events)
    exec(compile(raw,'timed','exec'),env)
    def watch(stage,info):
        if stage=='start':events.append([info['generation'],time.perf_counter_ns(),0])
        elif events and not events[-1][2]:events[-1][2]=time.perf_counter_ns()-events[-1][1]
    gc.callbacks.append(watch)
    try:return env['measure'](q)
    finally:gc.callbacks.remove(watch)
def summary(d):
    result={}
    for order,arms in d.items():
        stats=S['summarize']({n:[r[:6]for r in z]for n,z in arms.items()})
        for n,z in arms.items():
            assert len(z)==1072
            i=max(range(len(z)),key=lambda i:z[i][3])
            stats[n].update(peak=i,full=[i for i,r in enumerate(z)if any(e[0]==2 for e in r[6])],
                peak_gc_ms=round(sum(e[2]for e in z[i][6])/1e6,4),
                max_without_full_ms=round(max(r[3]for r in z if not any(e[0]==2 for e in r[6]))/1e6,4))
        result[order]=stats
    return result
if __name__=='__main__':
    q=Path(sys.argv[1]).resolve()
    if len(sys.argv)>2:
        key=sys.argv[2]
        assert q!=J and key in ('original','flipped')
        (q/f'{key}-gc.json').write_bytes(D['pack'](collect(q,key=='flipped')))
    else:
        f=q/'latency-Codex.json.xz'
        if q!=J:f.write_bytes(lzma.compress(D['pack']({k:json.loads((q/f'{k}-gc.json').read_bytes())for k in ('original','flipped')})))
        report=dict(archive=D['sha'](f.read_bytes()),orders=summary(D['unpack'](f)))
        dest=f.with_suffix('')
        if q==J:assert json.loads(dest.read_bytes())==report
        else:dest.write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
        for k,r in report['orders'].items():
            for n,m in r.items():print(k,n,m['peak'],m['wall_ms']['maximum'],m['full'],m['peak_gc_ms'],m['max_without_full_ms'])

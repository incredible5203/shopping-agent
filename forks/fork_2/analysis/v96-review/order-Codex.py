"""Interleave seller histories and verify complete observations under three schedules."""
from pathlib import Path
from statistics import median
from itertools import zip_longest
from collections import Counter
import json, lzma, runpy, sys, time

A = Path(__file__).resolve().parent
G = runpy.run_path(str(A / 'combined-Codex.py'))
O = runpy.run_path(str(G['J'] / 'order-Codex.py'))
H, sha, pack = [G[k] for k in ('H','sha','pack')]

def samples():
    groups = O['groups']()
    for name,g in G['decks']().items():
        if name == 'recovery':
            continue
        keys = set(sorted(g)[::23])
        for attr in ('script','shape','route','ending','mode','policy'):
            for value in {c.get(attr) for m,c in g.values()}:
                keys.add(next(k for k in sorted(g) if g[k][1].get(attr)==value))
        groups.append([('trial-'+name,k,*g[k]) for k in sorted(keys)])
    return groups

def run(q, trial):
    groups = samples()
    mixed = [v for row in zip_longest(*groups) for v in row if v]
    reference = {}
    timings = []
    for order,deck in enumerate(([v for g in groups for v in g],mixed,mixed[::-1])):
        programs = [H['load'](str(q/'arms'/(arm+'.py'))) for arm in ('base96','window',trial)]
        observed = {}
        for i,(name,k,m,c) in enumerate(deck):
            labels = [None]*3
            times = [None]*3
            flags = [None]*3
            for j in range(3):
                n = (j+i+order)%3
                start = time.process_time_ns()
                row = H['visit'](m,programs[n],c)
                times[n] = time.process_time_ns()-start
                labels[n] = sha(pack(row))
                flags[n] = [sorted(G['errors'](c,row)),c['limit']-len(row['actions']),len(row['attempts'])]
                assert flags[n][1] >= 0
            observed[name+'/'+k] = [labels,flags]
            timings.append([order,name,k,*times])
        if order:
            assert observed==reference
        else:
            reference=observed
        print(order,len(deck),sha(pack(observed)),flush=True)
    return dict(observed=reference,timings=timings)

def describe(data):
    obs, times = data['observed'],data['timings']
    assert len(times)==len(obs)*3
    for ix in range(3):
        assert {n+'/'+k for i,n,k,*_ in times if i==ix} == obs.keys()
    def summarize(items):
        t = [c-a for i,n,k,a,b,c in items]
        return dict(median_ms=round(median(t)/1e6,4),p95_ms=round(sorted(t)[len(t)*95//100]/1e6,4))
    return dict(groups=len({n for i,n,k,*_ in times}),cases=len(obs),runs=3*len(times),digest=sha(pack(obs)),
                cpu_delta=summarize(times),per_schedule=[summarize([r for r in times if r[0]==i]) for i in range(3)],
                changed=sum(h[0]!=h[2] for h,d in obs.values()),gains=sum(bool(d[0][0]) and not d[2][0] for h,d in obs.values()),
                lost=sum(not d[0][0] and bool(d[2][0]) for h,d in obs.values()),
                extra=sum(d[0][1]>d[2][1] for h,d in obs.values()))

if __name__ == '__main__':
    arm = 'pair' if '--pair' in sys.argv else 'combined'
    tag = 'order-pair' if arm=='pair' else 'order'
    args = [v for v in sys.argv[1:] if v!='--pair']
    if args:
        q = Path(args[0])
        data = run(q,arm)
        arc = lzma.compress(pack(data),preset=3)
        (q/(tag+'.json.xz')).write_bytes(arc)
        report = dict(archive=sha(arc),results=describe(data))
        (q/(tag+'.json')).write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
    else:
        arc = (A/(tag+'-Codex.json.xz')).read_bytes()
        report = dict(archive=sha(arc),results=describe(json.loads(lzma.decompress(arc))))
        assert report == G['read'](A/(tag+'-Codex.json'))
    print(report)

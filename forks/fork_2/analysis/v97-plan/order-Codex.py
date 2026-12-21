"""Paired schedule check with a fresh seller and all affected sparse and tight controls."""
from pathlib import Path
from statistics import median
from itertools import zip_longest
from collections import Counter
import runpy,lzma,sys,time,json
J=Path(__file__).resolve().parent
W=runpy.run_path(str(J/'recovery-Codex.py'))
Q=W['Q']
D,pack,sha=Q['D'],Q['pack'],Q['sha']
R=Q['R']
def groups():
    extra=R['B']['decks']()|dict(limits=(R['R']['visit'],R['L']['cases']()),fees=(R['K']['visit'],R['K']['cases']()))
    extra['recovery']=W['visit'],W['cases']()
    out=[]
    for n in list(extra)+list(D['panels'])+['beacon']:
        if n in extra:m,cs=extra[n]
        elif n=='beacon':m,cs=R['X']['L']['visit'],R['X']['L']['cases']()
        elif n in ('interaction','loop-ties','turns'):m,cs=D['E']['panel'](n)
        else:m,cs,_=D['K']['panel'](n)
        keys=set(sorted(cs)[::157])
        if n in ('stress','extension'):keys.update(k for k in cs if cs[k]['policy'] in ('conflicting','fee_bool'))
        if n=='recovery':keys.update(sorted(cs)[::5])
        out.append([(n,k,m,cs[k])for k in sorted(keys)])
    return out
def run(root):
    decks=groups()
    mixed=[t for row in zip_longest(*decks)for t in row if t]
    controls={}
    samples=[]
    for ix,deck in enumerate(([t for row in decks for t in row],mixed,mixed[::-1])):
        pair=[Q['load'](str(root/f'arms/{arm}.py')) for arm in ('base96','window' if '--window' in sys.argv else 'guarded')]
        result={}
        for i,(n,k,m,c)in enumerate(deck):
            times=[None,None]
            r=[None,None]
            for a in ((0,1)if (ix+i)%2 else (1,0)):
                cpu=time.process_time_ns()
                r[a]=D['M']['visit'](m,pair[a],c)
                times[a]=time.process_time_ns()-cpu
            b,t=r
            flags=Q['summarize'](c,b,t)
            assert not any(flags[x]for x in ('lost','new','contacts','writes','extra','local'))
            assert c['limit']>=len(b['actions'])>=len(t['actions'])
            result[n+'/'+k]=[sha(pack(v))for v in r]+[flags['gains'],flags['unfinished']]
            samples.append([ix,n,k,*times])
        if ix:assert result==controls
        else:controls=result
        print(ix,len(result),sha(pack(result)),flush=True)
    return dict(observed=controls,timing=samples)
def summarize(data):
    obs,samples=data['observed'],data['timing']
    assert len(samples)==len(obs)*3 and len({n for ix,n,*_ in samples})==29
    for i in range(3):assert {n+'/'+k for ix,n,k,*_ in samples if ix==i}==obs.keys()
    return dict(rows=len(obs),groups=29,paired=len(samples),gains=sum(v[2]for v in obs.values()),unfinished=sum(v[3]for v in obs.values()),
        cpu_median_delta_ms=round(median([(b-a)/1e6 for ix,n,k,a,b in samples]),4),digest=sha(pack(obs)))
if __name__=='__main__':
    data=run(Path(sys.argv[1]))
    f=J/('order-joint-Codex.json.xz' if '--window' in sys.argv else 'order-Codex.json.xz')
    f.write_bytes(lzma.compress(pack(data),preset=3))
    doc=dict(archive=sha(f.read_bytes()),results=summarize(data))
    f.with_suffix('').write_text(json.dumps(doc,sort_keys=True,indent=1)+'\n')
    print(doc['results'])

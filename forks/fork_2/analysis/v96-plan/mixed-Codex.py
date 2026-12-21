"""One loaded program per schedule. Check episode isolation and paired local costs across 28 panels."""
from pathlib import Path
import runpy,lzma,json,sys,time
from collections import Counter
from itertools import zip_longest
from statistics import median
J=Path(__file__).resolve().parent
Q=runpy.run_path(str(J/'decision-Codex.py'))
L,R,S,D,B,X,T,pack,sha,read,K=[Q[k]for k in ('L','R','S','D','B','X','T','pack','sha','read','K')]
def populate():
    groups=[]
    for n,(m,cs)in (B['decks']()|dict(limits=(R['visit'],L['cases']()),fees=(K['visit'],K['cases']()))).items():
        keys=sorted(set(sorted(cs)[::27])|{next(k for k in sorted(cs)if cs[k]['policy']==tag)for tag in {c['policy']for c in cs.values()}})
        groups.append([(n,k,m,cs[k])for k in keys])
    beacon=X['L']
    for n in D['panels']+['beacon']:
        if n=='beacon':m,cs=beacon['visit'],beacon['cases']()
        elif n in ('interaction','loop-ties','turns'):m,cs=D['E']['panel'](n)
        else:m,cs,_=D['K']['panel'](n)
        keys=set(sorted(cs)[::89])
        for tag in {c['script']for c in cs.values()}:keys.add(next(k for k in sorted(cs)if cs[k]['script']==tag))
        groups.append([(n,k,m,cs[k])for k in sorted(keys)])
    return groups
def run(q):
    groups=populate()
    ordered=[t for group in groups for t in group]
    mixed=[t for group in zip_longest(*groups)for t in group if t]
    assert len(ordered)==len(mixed)
    schedules=[]
    data=[]
    for index,deck in enumerate((ordered,mixed,mixed[::-1])):
        mods=[R['N']['H']['FIX']['load'](str(q/f'arms/{n}.py'))for n in ('base95','terms96')]
        out={}
        for j,(g,k,m,c)in enumerate(deck):
            hashes=[None,None]
            sample=[index,g,k,None,None]
            for i in ((0,1)if (index+j)%2==0 else (1,0)):
                t0=time.perf_counter_ns()
                cpu=time.process_time_ns()
                v=D['M']['visit'](m,mods[i],c)
                sample[3+i]=[time.process_time_ns()-cpu,time.perf_counter_ns()-t0,c['limit']-len(v['actions'])]
                hashes[i]=sha(pack(v))
            key=g+'/'+k
            assert key not in out
            out[key]=hashes
            data.append(sample)
        schedules.append(sha(pack(out)))
        print(index,len(deck),schedules[-1],flush=True)
    return dict(observed=out,schedules=schedules,measurements=data)
def summarize(raw):
    assert len(set(raw['schedules']))==1 and raw['schedules'][0]==sha(pack(raw['observed']))
    d=raw['measurements']
    counts=Counter(r[1]for r in d if r[0]==0)
    assert len(counts)==28 and len(d)==3*len(raw['observed'])
    assert all(0<=r[3][-1]<=r[4][-1]for r in d)
    stats={}
    for i,k in enumerate(('cpu','wall')):
        stats[k+'_paired_median_ms']=round(median([(r[4][i]-r[3][i])/1e6 for r in d]),4)
        for t,n in ((3,'base95'),(4,'terms96')):
            values=sorted(r[t][i]/1e6 for r in d)
            stats[n+'_'+k+'_ms']=[round(median(values),4),round(values[len(d)*95//100],4),round(max(values),4)]
    return dict(rows=sum(counts.values()),groups=counts,schedules=raw['schedules'],paired=len(d),timing=stats,minimum_remaining=min(r[4][-1]for r in d))
if __name__=='__main__':
    q=Path(sys.argv[1])
    f=J/'mixed-Codex.json.xz'
    check='--check'in sys.argv
    if not check:
        assert (q/'arms/base95.py').read_bytes()==T['raw']
        assert sha((q/'arms/terms96.py').read_bytes())=='16b4c48a49e1fadce7a26a3dead9fc279f00f7ea3f2fd8d1026baad2103de740'
        f.write_bytes(lzma.compress(pack(run(q)),preset=3))
    doc=dict(archive=sha(f.read_bytes()),results=summarize(D['unpack'](f)))
    if not check:f.with_suffix('').write_text(json.dumps(doc,sort_keys=True,indent=1)+'\n')
    assert read(f.with_suffix(''))==doc
    print(doc['results']['timing'])

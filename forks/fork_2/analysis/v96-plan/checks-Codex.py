"""Repeat interventions on named receipts and re-evaluate all 22 v95 panels with the combined proposal."""
from pathlib import Path
import runpy,sys,lzma,json
from collections import Counter
from multiprocessing import get_context
J=Path(__file__).resolve().parent
S=runpy.run_path(str(J/'study-Codex.py'))
T,R,D,A,B,read,sha,pack=[S[i]for i in ('T','R','D','A','B','read','sha','pack')]
L=runpy.run_path(str(B/'beacon-Codex.py'))
P=A/'v95-plan'
def program(q,n):
    p=q/'arms'/(n+'.py')
    assert T['meta'](p.read_text())==read(J/'revised-Codex.json')[n]
    return p
def load(q,n):return R['N']['H']['FIX']['load'](str(program(q,n)))
def control(n):
    if n=='beacon':return L['visit'],L['cases'](),D['unpack'](B/'beacon-Codex.json.xz')['proof95']
    m,cs,b=D['reference'](n)
    return m,cs,b|before[n]['bound95']|modified.get(n,{})
def work(job):
    n,a=job
    if n in S['arms']:
        S['run'].__globals__.update(q=q,program=program)
        S['run'](job)
        return
    m,cs,b=control(n)
    mod=load(q,a)
    changes={}
    for k in sorted(cs,reverse=True):
        t=D['M']['visit'](m,mod,cs[k])
        if t!=b[k]:changes[k]=t
    (q/(n+'-'+a+'.xz')).write_bytes(lzma.compress(pack(changes),preset=2))
    print(n,a,len(cs),len(changes),flush=True)
def score(n,d):
    m,cs,b=control(n)
    assert b.keys()==cs.keys()and d.keys()<=b.keys()
    stats=Counter()
    for k,c in cs.items():
        t=d.get(k,b[k])
        stats.update(D['G']['count'](c,b[k],t))
    return dict(control=sha(pack(b)),inputs=sha(pack(cs)),candidate=sha(pack(b|d)),stats=stats)
extra=dict(stress=['named','joint','joined'],outdoor=['fresh','joined'],cards=['fresh','joined'])
def save(name,data,summary):
    f=J/(name+'-Codex.json.xz')
    if not check:f.write_bytes(lzma.compress(pack(data),preset=3))
    assert data==D['unpack'](f)
    rec=dict(archive=sha(f.read_bytes()),results=summary)
    if not check:f.with_suffix('').write_text(json.dumps(rec,sort_keys=True,indent=1)+'\n')
    assert read(f.with_suffix(''))==rec
if __name__=='__main__':
    q=Path(sys.argv[1])
    check='--check'in sys.argv
    targets=list(D['panels'])+['beacon']
    if '--focus'in sys.argv:
        jobs=[(n,v)for n,arms in extra.items()for v in arms]
        if not check and '--score'not in sys.argv:
            with get_context('fork').Pool(5)as pool:list(pool.imap_unordered(work,jobs))
        summary={}
        data=D['unpack'](J/'second-Codex.json.xz')if check else {}
        for n,arms in extra.items():
            b=D['unpack'](J/(n+'-Codex.json.xz'))['base95']
            d=dict(base95=b,short=b)
            for a in arms:
                if not check:data.setdefault(n,{})[a]={k:t for k,t in D['unpack'](q/(n+'-'+a+'.xz')).items()if t!=b[k]}
                d[a]=b|data[n][a]
            s=S['summary'](n,d)
            summary[n]={a:s[a]for a in arms}
            for a in arms:print(n,a,dict(s[a]['all']),flush=True)
        save('second',data,summary)
    else:
        modified=D['unpack'](B/'changes-Codex.json.xz')
        before=D['unpack'](P/'decision-Codex.json.xz')
        if not check and '--score'not in sys.argv:
            with get_context('fork').Pool(7,maxtasksperchild=4)as pool:
                list(pool.imap_unordered(work,[(n,'joined')for n in targets]))
        data=D['unpack'](J/'panels-Codex.json.xz')if check else {n:D['unpack'](q/(n+'-joined.xz'))for n in targets}
        summary={n:score(n,data[n])for n in targets}
        save('panels',data,summary)
        print(sum((Counter(s['stats'])for s in summary.values()),Counter()))

"""Validate the restricted choice on the entire primary suite and the independent stores."""
from pathlib import Path
from multiprocessing import get_context
from collections import Counter
import runpy,sys,json,lzma
J=Path(__file__).resolve().parent
X=runpy.run_path(str(J/'checks-Codex.py'))
T,R,D,A,B,P,S,read,sha,pack=[X[i]for i in ('T','R','D','A','B','P','S','read','sha','pack')]
choice='guard96'
def program(q,n):
    p=q/'arms'/(n+'.py')
    assert T['meta'](p.read_text())==read(J/'candidates-Codex.json')[n]
    return p
def init():
    X['control'].__globals__.update(before=D['unpack'](P/'decision-Codex.json.xz'),modified=D['unpack'](B/'changes-Codex.json.xz'))
def run(n):
    if n in ('outdoor','cards'):
        S['run'].__globals__.update(q=q,program=program)
        S['run']((n,choice))
        return
    m,cs,b=X['control'](n)
    mod=R['N']['H']['FIX']['load'](str(program(q,choice)))
    diff={}
    for k,c in cs.items():
        t=D['M']['visit'](m,mod,c)
        if b[k]!=t:diff[k]=t
    for k in sorted(cs)[::-103]:assert D['M']['visit'](m,mod,cs[k])==diff.get(k,b[k])
    (q/(n+'-'+choice+'.xz')).write_bytes(lzma.compress(pack(diff),preset=2))
    print(n,len(cs),len(diff),flush=True)
def summary(n,d):
    if n in ('outdoor','cards'):
        b=D['unpack'](J/(n+'-Codex.json.xz'))['base95']
        return S['summary'](n,{'base95':b,'short':b,choice:d})[choice]
    m,cs,b=X['control'](n)
    assert d.keys()<=b.keys()==cs.keys()
    stats=Counter()
    trigger={}
    for k,c in cs.items():
        t=d.get(k,b[k])
        z=D['G']['count'](c,b[k],t)
        stats.update(z)
        if t!=b[k]:
            trigger.setdefault(c['script'],Counter()).update(z)
    return dict(control=sha(pack(b)),inputs=sha(pack(cs)),candidate=sha(pack(b|d)),stats=stats,scripts=trigger)
if __name__=='__main__':
    q=Path(sys.argv[1])
    check='--check'in sys.argv
    targets=list(D['panels'])+['beacon','outdoor','cards']
    init()
    if not check and '--score'not in sys.argv:
        with get_context('fork').Pool(7,maxtasksperchild=5)as pool:
            list(pool.imap_unordered(run,sorted(targets,key=lambda n:n not in ('paper','outdoor','between','water','field'))))
    f=J/'full-Codex.json.xz'
    if not check:
        data={n:D['unpack'](q/(n+'-'+choice+'.xz'))for n in targets}
        f.write_bytes(lzma.compress(pack(data),preset=3))
    data=D['unpack'](f)
    results={n:summary(n,data[n])for n in targets}
    totals=Counter()
    for n in D['panels']:totals.update(results[n]['stats'])
    doc=dict(program=read(J/'candidates-Codex.json')[choice],archive=sha(f.read_bytes()),primary=totals,results=results)
    if not check:f.with_suffix('').write_text(json.dumps(doc,sort_keys=True,indent=1)+'\n')
    assert read(f.with_suffix(''))==doc
    print(totals,flush=True)

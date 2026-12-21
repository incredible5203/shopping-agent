"""Paired fee, disclosure and ending interventions. Test exact v95 before scoring alternatives."""
from pathlib import Path
from collections import Counter
from multiprocessing import get_context
import json,lzma,sys,runpy
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
R,D,A,read,sha,pack=[T[i]for i in ('R','D','A','read','sha','pack')]
B=A/'v95-build'
W=runpy.run_path(str(A/'v59-plan/outdoor-Codex.py'))
cards=runpy.run_path(str(B/'cards-Codex.py'))
def program(q,n):
    p=q/'arms'/(n+'.py')
    assert T['meta'](p.read_text())==read(J/'sources-Codex.json')[n]
    return p
def run(job):
    shop,n=job
    path=program(q,n)
    if shop=='outdoor':d=W['run'](path,True)
    elif shop=='cards':
        mod=cards['W']['F']['load'](str(path))
        d={'/'.join(map(str,v)):cards['W']['play'](mod,*v)for v in cards['examples']()}
    else:
        mod=R['N']['H']['FIX']['load'](str(path))
        d={k:D['M']['visit'](R['visit'],mod,c)for k,c in reversed(list(R['cases']().items()))}
    (q/(shop+'-'+n+'.xz')).write_bytes(lzma.compress(pack(d),preset=2))
    print(shop,n,len(d),flush=True)
def metrics(cs,rows,b):
    assert cs.keys()==rows.keys()==b.keys()
    stats={}
    for k,t in rows.items():
        c=cs[k]
        old=b[k]
        x,y=[set(R['G']['M']['faults'](c,v))for v in (old,t)]
        assert t['contacts']==old['contacts'] and t['result']['writes']==old['result']['writes']
        assert t['result']['paid']in (0,c['due'])
        counts=dict(n=1,correct=int(not y),gains=int(bool(x)and not y),lost=int(not x and bool(y)),new=int(bool(y-x)),
              charges=int(bool(t['result']['paid']and not c['expected']['paid'])),valid=int(bool(t['result']['paid']and not y)),
              unfinished=int(not t['result']['end']),extra=int(len(t['actions'])>len(old['actions'])),
              attempts=len(t['attempts']),steps=len(t['actions']),local=int(t['effort']['requests']>old['effort']['requests']))
        for g in ('all',c['policy'],c['route'],c['shape']):stats.setdefault(g,Counter()).update(counts)
    return stats
def summary(shop,d):
    b=d['base95']
    assert b==d['short']
    if shop=='stress':
        assert b==D['unpack'](A/'v95-plan/residual-Codex.json.xz')['bound95']
        return {n:metrics(R['cases'](),v,b)for n,v in d.items()}
    if shop=='outdoor':assert W['H'](b)==read(B/'outdoor-Codex.json')['chosen']['digest']
    else:assert b==D['unpack'](B/'cards-Codex.json.xz')['proof95']
    out={}
    for n,r in d.items():
        assert b.keys()==r.keys()
        s=W['compare'](r,b)
        assert all(t['cart']==b[k]['cart']for k,t in r.items())
        out[n]=dict(all=s['by']['total'],flags=s['flags'],changed=sorted(s['changes']))
    return out
arms=dict(stress='base95 short hold quote deny fee both all',outdoor='base95 short loop reason end all',cards='base95 short loop reason end all')
if __name__=='__main__':
    q=Path(sys.argv[1])
    shops=sys.argv[2:]or list(arms)
    check='--check'in shops
    if check:shops=list(arms)
    if not check and '--score'not in shops:
        with get_context('fork').Pool(7,maxtasksperchild=2)as pool:
            list(pool.imap_unordered(run,[(g,n)for g in shops for n in arms[g].split()]))
    if '--score'in shops:shops.remove('--score')
    for g in shops:
        dest=J/(g+'-Codex.json.xz')
        if not check:
            rows={n:D['unpack'](q/(g+'-'+n+'.xz'))for n in arms[g].split()}
            stored={n:{k:t for k,t in r.items()if n=='base95'or t!=rows['base95'][k]}for n,r in rows.items()}
            dest.write_bytes(lzma.compress(pack(stored),preset=4))
        data=D['unpack'](dest)
        d={n:data['base95']|r for n,r in data.items()}
        s=summary(g,d)
        doc=dict(archive=sha(dest.read_bytes()),results=s)
        if not check:dest.with_suffix('').write_text(json.dumps(doc,sort_keys=True,indent=1)+'\n')
        assert read(dest.with_suffix(''))==doc
        for n,v in s.items():print(g,n,dict(v['all']),flush=True)

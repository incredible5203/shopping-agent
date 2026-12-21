"""Paired physical effects, local effort, write authority and controls in the dependency study."""
from pathlib import Path
from collections import Counter
import runpy,sys,json,lzma
from multiprocessing import get_context
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
M=T['H']['M']
P=T['P']
pack,sha,unpack=M['pack'],M['sha'],M['unpack']
panels=M['panels']+['holdout']
def cases(n):
    if n=='holdout':
        h=T['H']['H']
        d=unpack(P/'holdout-Codex.json.xz')
        return h['W'],h['cases'](),d['base93'],d['scope94']
    m,cs,b=M['cases'](n)
    data=unpack(P/f'matrix-{n}-Codex.json.xz')
    b=b or data['control']
    return m,cs,b,b|data['delta']['scope94']
def pair(m,q,arm):
    path=T['F']/'agent_v93.py'if arm=='base93'else q/f'arms/{arm}.py'
    assert path.read_text()==T['build'](arm)
    return (m if 'FIX'in m else m['H'])['FIX']['load'](str(path))
def count(c,a,r):
    x,y=[M['faults'](c,z)for z in (a,r)]
    p,r0=r['result'],a['result']
    assert len(r['actions'])==r['effort']['steps']<=c['limit'] and r['actions'][-1]['role']==p['end']
    assert not r['effort']['cost']and not r['effort']['models']
    assert r['actions'][-1]['after']==p['cart']
    return Counter(n=1,correct=int(not y),gains=int(bool(x)and not y),lost=int(not x and bool(y)),new=int(bool(y-x)),
        charges=int(bool(p['paid'])and not c['expected']['paid']),forbidden=int(bool(p['writes'])and not c['expected']['writes']),
        missed=int(not p['paid']and bool(c['expected']['paid'])),valid=int(bool(p['paid'])and not y),
        contacts=int(r['contacts']!=a['contacts']),local=int(r['local']!=a['local']),extra=int(any(v>a['effort'][f]for f,v in r['effort'].items())),
        harmful=int(any(v!=r0[f]and v!=c['expected'][f]for f,v in p.items())),
        sent=int(sum(t['role']=='buy'for t in r['actions'])>sum(t['role']=='buy'for t in a['actions'])),steps=len(r['actions']),attempts=len(r.get('attempts',[])),changed=int(a!=r))
def evaluate(job):
    n,q,arm=job
    m,cs,orig,b=cases(n)
    module=pair(m,q,arm)
    delta={}
    for k,c in cs.items():
        row=json.loads(pack(m['visit'](module,c)))
        if row!=b[k]:delta[k]=row
    for k in sorted(cs)[::-103]:
        assert json.loads(pack(m['visit'](module,cs[k])))==delta.get(k,b[k])
    print(n,arm,len(cs),len(delta),flush=True)
    (q/f'orders-{n}-{arm}.xz').write_bytes(lzma.compress(pack(delta),preset=2))
def report(q):
    f=q/'orders-Codex.json.xz'
    arms=['alias','linked94']
    if q!=J:
        data={n:{a:unpack(q/f'orders-{n}-{a}.xz')for a in arms}for n in panels}
        f.write_bytes(lzma.compress(pack(data),preset=3))
    data=unpack(f)
    summary={}
    for n in panels:
        m,cs,orig,b=cases(n)
        assert orig.keys()==cs.keys()==b.keys()
        assert not data[n]['alias'] and data[n]['linked94'].keys()<=cs.keys()
        groups=summary[n]=dict(inputs=sha(pack(cs)),baseline=sha(pack(b)),arms={})
        for arm in ('base93','scope94','linked94'):
            stats=groups['arms'][arm]={}
            compare=b if arm=='linked94'else orig
            rows=(b|data[n]['linked94'])if arm=='linked94'else b if arm=='scope94'else orig
            for k,c in cs.items():
                r=rows[k]
                counters=count(c,compare[k],r)
                for key in ('all','route/'+c['route'],'script/'+c['script'],'shape/'+c.get('shape',c.get('profile','other'))):
                    stats.setdefault(key,Counter()).update(counters)
            if arm=='linked94':print(n,stats['all'],flush=True)
    result=dict(sha256=sha(f.read_bytes()),panels=summary)
    dest=q/'orders-Codex.json'
    if q==J:assert json.loads(dest.read_bytes())==result
    else:dest.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':
    q=Path(sys.argv[1]).resolve()
    if q!=J and len(sys.argv)==2:
        with get_context('fork').Pool(6,maxtasksperchild=1)as pool:
            pool.map(evaluate,[(n,q,a)for n in panels for a in ('alias','linked94')],chunksize=1)
    report(q)

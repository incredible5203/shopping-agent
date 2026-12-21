"""Separate a blocked purchase from a completed refusal in the approval loop."""
from pathlib import Path
from collections import Counter
from multiprocessing import get_context
import sys,json,runpy,lzma
J=Path(__file__).resolve().parent
E=runpy.run_path(str(J/'extend-Codex.py'))
T,K,G,M,pack,sha=[E[k]for k in ('T','K','G','M','pack','sha')]
arms=['base94','close','revised','settled95']
def build(a):
    assert a in arms
    source=T['base']if a=='base94'else T['build']('compact')if a=='close'else E['build']('revised')
    if a in ('close','settled95'):
        old='is not None and total>term[0]+1e-09'
        new='is not None and(total>term[0]+1e-09 or term[1]and total>=term[0]-1e-09)'
        assert source.count(old)==1 and new not in source
        changed=source.replace(old,new)
        assert changed.replace(new,old)==source
        source=changed
    assert len(source.encode())<900000
    compile(source,'trial.py','exec')
    return source
def run(job):
    q,a=job
    path=q/'arms'/(a+'.py')
    assert path.read_text()==build(a)
    pair=K['N']['H']['FIX']['load'](str(path))
    data={}
    for n in ('loop-ties','turns'):
        m,cs=E['panel'](n)
        data[n]={k:M['visit'](m,pair,c)for k,c in cs.items()}
        for k in sorted(cs)[::-8]:assert M['visit'](m,pair,cs[k])==data[n][k]
    return a,data
def score(data):
    doc={}
    for n in ('loop-ties','turns'):
        m,cs=E['panel'](n)
        b=data['base94'][n]
        assert data['close'][n]==b
        res=doc[n]=dict(inputs=sha(pack(cs)),scores={})
        for a in arms:
            stats=res['scores'][a]={}
            rows=data[a][n]
            assert rows.keys()==cs.keys()
            for k,c in cs.items():
                r=rows[k]
                z=G['count'](c,b[k],r)
                o=r['opening']
                assert len(o['proposals'])==1 and r['contacts']==c['prompts']
                z.update(closed=int(o['closed']),veto=int(o['held']=='Conditional payment not verified'))
                for tag in ('all',c['script'],c['shape']):stats.setdefault(tag,Counter()).update(z)
                if a=='settled95':
                    old=data['revised'][n][k]
                    if old!=r:
                        assert old['result']==r['result'] and old['contacts']==r['contacts']and old['local']==r['local']
                        x,y=old['actions'],r['actions']
                        assert x==y or (x[-2]['role']=='open'and x[-2]['before']==x[-2]['after']and x[:-2]+x[-1:]==y)
                        assert not z['extra']and not z['harmful']
                        assert not old['opening']['closed']and o['closed']and o['amount'][1] and r['result']['end']=='refuse'
                        assert o['amount'][0]==c['due'] and o['steps']==len(r['actions'])
            print(n,a,stats['all'],flush=True)
    return doc
if __name__=='__main__':
    q=Path(sys.argv[1])
    f=J/'finish-Codex.json.xz'
    if sys.argv[1]!='--check':
        for a in arms:
            s=build(a)
            (q/'arms'/(a+'.py')).write_text(s)
        with get_context('fork').Pool(4)as pool:data=dict(pool.map(run,[(q,a)for a in arms]))
        f.write_bytes(lzma.compress(pack(data),preset=3))
    data=G['unpack'](f)
    record=dict(archive=sha(f.read_bytes()),sources={a:T['meta'](build(a))for a in arms},results=score(data))
    if sys.argv[1]!='--check':f.with_suffix('').write_text(json.dumps(record,indent=1,sort_keys=True)+'\n')
    assert T['read'](f.with_suffix(''))==record

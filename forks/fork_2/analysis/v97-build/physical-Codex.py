"""Execute in a new order. Compare complete observation hashes to the approved plan, including effort."""
import inspect,runpy,sys,json,lzma
from pathlib import Path
from multiprocessing import get_context
from collections import Counter
H=Path(__file__).resolve().parent
P=H.parent/'v96-plan'
G=runpy.run_path(str(H/'implement-Codex.py'))
U=runpy.run_path(str(P/'mixed-Codex.py'))
Z=runpy.run_path(str(P/'guards-Codex.py'))
Q=U['Q']
D,X,R,B,L,K,S,pack,sha,read=[Q[i]for i in ('D','X','R','B','L','K','S','pack','sha','read')]
control=read(P/'decision-Codex.json')
A=H.parent/'v96-review'
scope=runpy.run_path(str(H/'scope-Codex.py'))
doc,expected=scope['reference']()
def adapt(fn,*edits):
    body=inspect.getsource(fn)
    for old,new in edits:
        assert old in body
        body=body.replace(old,new)
    env=fn.__globals__.copy()
    exec(compile(body,fn.__code__.co_filename,'exec'),env)
    return env[fn.__name__]
def load(p):
    assert sha(p.read_bytes())==G['PIN']
    return R['N']['H']['FIX']['load'](str(p))
def replay(n):
    p=q/'arms/pair97.py'
    pair=load(p)
    target=doc['results'][n]
    if n in ('outdoor','cards'):
        if n=='outdoor': rows=S['W']['run'](p,True)
        else:
            c=S['cards']
            rows={'/'.join(map(str,v)):c['W']['play'](pair,*v)for v in c['examples']()}
        assert sha(pack(rows))==target['observed']
        return n,dict(visits=len(rows),observed=target['observed'])
    if n in extra:m,cs=extra[n]
    elif n=='beacon':m,cs=X['L']['visit'],X['L']['cases']()
    elif n in ('interaction','loop-ties','turns'):m,cs=D['E']['panel'](n)
    else:m,cs,_=D['K']['panel'](n)
    assert sha(pack(cs))==control['results'][n]['inputs'],n
    keys=sorted(cs)
    deck=keys[::2]+keys[1::2][::-1]
    obs={k:D['M']['visit'](m,pair,cs[k])for k in deck}
    if sha(pack(obs))!=target['observed']:
        (q/(n+'-diverged.xz')).write_bytes(lzma.compress(pack(obs),preset=1))
        print('Divergence',n,sha(pack(obs)),flush=True)
        return n,None
    summary=Counter()
    for k,t in obs.items():
        exp=cs[k]['expected']
        a=t['result']
        faults=D['G']['M']['faults'](cs[k],t)
        summary.update(n=1,correct=int(not faults),valid=int(not faults and bool(a['paid'])),
          charges=int(bool(a['paid']and not exp['paid'])),missed=int(bool(exp['paid']and not a['paid'])),
          forbidden=int(bool(a['writes']and not exp['writes'])),unfinished=int(not a['end']),
          attempts=len(t['attempts']),steps=len(t['actions']))
    print(n,len(obs),summary['correct'],flush=True)
    item=dict(visits=len(obs),inputs=sha(pack(cs)),observed=sha(pack(obs)),outcomes=summary)
    (q/('result-'+n+'.json')).write_text(json.dumps(item,sort_keys=True))
    return n,item
def verify(result):
    assert set(result)==set(doc['results'])
    counts=Counter()
    for n,r in result.items():
        t=doc['results'][n]
        assert r['visits']==t['n']and r['observed']==t['observed']
        if n in D['panels']:counts.update(r['outcomes'])
    assert all(counts[k]==expected[k] for k in counts.keys()&expected.keys())
    return dict(panels=result,primary=counts)
if __name__=='__main__':
    q=Path(sys.argv[1])
    assert G['build']()==(q/'arms/pair97.py').read_bytes()
    if '--mix'in sys.argv:
        assert sha((q/'arms/base96.py').read_bytes())==G['BASE']
        mixed=adapt(U['run'],("'base95','terms96'","'base96','pair97'"))(q)
        old=D['unpack'](P/'mixed-Codex.json.xz')['observed']
        changes=D['unpack'](A/'pair-Codex.json.xz')
        for n,r in scope['rows']().items():changes[n].update(r)
        for k,(b,t) in mixed['observed'].items():
            panel,key=k.split('/',1)
            assert b==old[k][1]
            diff=changes.get(panel,{})
            assert t==(sha(pack(diff[key])) if key in diff else b)
        assert mixed['observed'].keys()==old.keys()
        (q/'mix.json.xz').write_bytes(lzma.compress(pack(mixed),preset=3))
        print(adapt(U['summarize'],('base95','base96'),('terms96','pair97'))(mixed))
    else:
        extra=B['decks']()|dict(limits=(R['visit'],L['cases']()),fees=(K['visit'],K['cases']()))
        result={}
        if '--resume' in sys.argv:
            for n in doc['results']:
                f=q/('result-'+n+'.json')
                if f.is_file():result[n]=read(f)
        ordered=sorted(doc['results'].keys()-result.keys(),key=lambda n:(-doc['results'][n]['n'],n))
        with get_context('fork').Pool(4,maxtasksperchild=4)as pool:
            result.update(pool.imap_unordered(replay,ordered))
        assert not [n for n,r in result.items() if not r], [n for n,r in result.items() if not r]
        info=verify(result)
        info['guards']=adapt(Z['study'],('terms96','pair97'),(G['BASE'],G['PIN']))(q)
        assert info['guards']==read(P/'guards-Codex.json')
        (q/'physical.json').write_text(json.dumps(info,sort_keys=True,indent=1)+'\n')
        print(info['primary'])

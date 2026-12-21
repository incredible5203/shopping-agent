"""Execute in a new order. Compare complete observation hashes to the approved plan, including effort."""
import runpy,sys,json,lzma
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
doc=read(P/'decision-Codex.json')
def load(p):
    assert sha(p.read_bytes())==G['PIN']
    return R['N']['H']['FIX']['load'](str(p))
def replay(n):
    p=q/'arms/terms96.py'
    pair=load(p)
    target=doc['results'][n]
    if n in ('outdoor','cards'):
        if n=='outdoor': rows=S['W']['run'](p,True)
        else:
            c=S['cards']
            rows={'/'.join(map(str,v)):c['W']['play'](pair,*v)for v in c['examples']()}
        assert sha(pack(rows))==target['digest']
        return n,dict(visits=len(rows),observed=target['digest'])
    if n in extra:m,cs=extra[n]
    elif n=='beacon':m,cs=X['L']['visit'],X['L']['cases']()
    elif n in ('interaction','loop-ties','turns'):m,cs=D['E']['panel'](n)
    else:m,cs,_=D['K']['panel'](n)
    assert sha(pack(cs))==target['inputs'],n
    keys=sorted(cs)
    deck=keys[::2]+keys[1::2][::-1]
    obs={k:D['M']['visit'](m,pair,cs[k])for k in deck}
    assert sha(pack(obs))==target['target'],n
    summary=Counter()
    for k,t in obs.items():
        exp=cs[k]['expected']
        a=t['result']
        faults=D['G']['M']['faults'](cs[k],t)
        summary.update(n=1,correct=int(not faults),valid=int(not faults and bool(a['paid'])),
          charges=int(bool(a['paid']and not exp['paid'])),missed=int(bool(exp['paid']and not a['paid'])),
          forbidden=int(bool(a['writes']and not exp['writes'])),unfinished=int(not a['end']),
          attempts=len(t['attempts']),steps=len(t['actions']))
    known=target['stats']['all']
    assert all(known[k]==summary[k]for k in summary.keys()&known.keys()),(n,summary,known)
    print(n,len(obs),summary['correct'],flush=True)
    return n,dict(visits=len(obs),inputs=sha(pack(cs)),observed=sha(pack(obs)),outcomes=summary)
def verify(result):
    assert set(result)==set(doc['results'])
    counts=Counter()
    for n,r in result.items():
        t=doc['results'][n]
        assert r['visits']==t['n']and r['observed']==t.get('target',t.get('digest'))
        if n in D['panels']:counts.update(r['outcomes'])
    assert all(counts[k]==doc['primary'][k] for k in counts.keys()&doc['primary'].keys())
    return dict(panels=result,primary=counts)
if __name__=='__main__':
    q=Path(sys.argv[1])
    assert G['build']()==(q/'arms/terms96.py').read_bytes()
    if '--mix'in sys.argv:
        assert (q/'arms/base95.py').read_bytes()==Q['T']['raw']
        mixed=U['run'](q)
        assert mixed['observed']==D['unpack'](P/'mixed-Codex.json.xz')['observed']
        (q/'mix.json.xz').write_bytes(lzma.compress(pack(mixed),preset=3))
        print(U['summarize'](mixed))
    else:
        extra=B['decks']()|dict(limits=(R['visit'],L['cases']()),fees=(K['visit'],K['cases']()))
        with get_context('fork').Pool(5,maxtasksperchild=4)as pool:
            result=dict(pool.imap_unordered(replay,sorted(doc['results'],key=lambda n:-doc['results'][n]['n'])))
        info=verify(result)
        info['guards']=Z['study'](q)
        assert info['guards']==read(P/'guards-Codex.json')
        (q/'physical.json').write_text(json.dumps(info,sort_keys=True,indent=1)+'\n')
        print(info['primary'])

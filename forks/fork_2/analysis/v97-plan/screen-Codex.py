"""Paired physical effects on the original 30 groups. The baseline hash must match the v96 build."""
from pathlib import Path
from collections import Counter
from multiprocessing import get_context
import sys,json,runpy,lzma
J=Path(__file__).resolve().parent
Q=runpy.run_path(str(J/'quantity-Codex.py'))
R=Q['R']
X,R0,S,D,B,L,K,pack,sha,read=[R[i] for i in ('X','R','S','D','B','L','K','pack','sha','read')]
P=Q['P']
arm='window' if '--window' in sys.argv else 'guarded'
name='joint' if arm=='window' else 'screen'
def work(n):
    path=q/'arms'/(arm+'.py')
    pair=Q['load'](str(path))
    target=R['doc']['results'][n]
    if n in ('outdoor','cards'):
        if n=='outdoor':obs=S['W']['run'](path,True)
        else:
            c=S['cards']
            obs={'/'.join(map(str,v)):c['W']['play'](pair,*v)for v in c['examples']()}
    else:
        if n in extra:m,cs=extra[n]
        elif n=='beacon':m,cs=X['L']['visit'],X['L']['cases']()
        elif n in ('interaction','loop-ties','turns'):m,cs=D['E']['panel'](n)
        else:m,cs,_=D['K']['panel'](n)
        assert sha(pack(cs))==target['inputs']
        obs={k:D['M']['visit'](m,pair,cs[k])for k in sorted(cs)}
    result=dict(n=len(obs),observed=sha(pack(obs)),baseline=target.get('target',target.get('digest')))
    diff={}
    if result['observed']!=result['baseline']:
        if n in ('stress','extension'):
            previous=D['unpack'](P/'limits-Codex.json.xz')[n]
            b=previous['base95']|previous['guard96']
        else:
            assert n in D['panels']+['beacon'],n
            X['control'].__globals__.update(before=D['unpack'](P.parent/'v95-plan/decision-Codex.json.xz'),
                modified=D['unpack'](P.parent/'v95-build/changes-Codex.json.xz'))
            b=X['control'](n)[2]|D['unpack'](P/'full-Codex.json.xz')[n]
        assert sha(pack(b))==result['baseline'] and b.keys()==obs.keys()
        total=Counter()
        for k,r in obs.items():
            if b[k]==r:continue
            diff[k]=r
            total.update(Q['summarize'](cs[k],b[k],r))
        result['changes']=total
    print(n,result['n'],len(diff),result.get('changes',''),flush=True)
    (q/(name+'-'+n+'.xz')).write_bytes(lzma.compress(pack(diff),preset=1))
    (q/(name+'-'+n+'.json')).write_text(json.dumps(result,sort_keys=True))
    return n,result
def collect(q,rows):
    data={n:D['unpack'](q/(name+'-'+n+'.xz')) for n,v in rows.items() if v.get('changes')}
    archive=lzma.compress(pack(data),preset=3)
    (q/(name+'.json.xz')).write_bytes(archive)
    doc=dict(program=Q['T']['meta']((q/'arms'/(arm+'.py')).read_text()),archive=sha(archive),results=rows)
    (q/(name+'.json')).write_text(json.dumps(doc,sort_keys=True,indent=1)+'\n')
    print(sum(r['n'] for r in rows.values()),list(data),flush=True)
if __name__=='__main__':
    q=Path(sys.argv[1])
    extra=B['decks']()|dict(limits=(R0['visit'],L['cases']()),fees=(K['visit'],K['cases']()))
    order=sorted(R['doc']['results'],key=lambda n:-R['doc']['results'][n]['n'])
    if '--score'not in sys.argv:
        with get_context('fork').Pool(6,maxtasksperchild=4)as workers:rows=dict(workers.imap_unordered(work,order))
    else:rows={n:read(q/(name+'-'+n+'.json'))for n in order}
    collect(q,rows)

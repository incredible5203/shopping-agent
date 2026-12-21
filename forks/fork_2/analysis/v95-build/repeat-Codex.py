"""Replay ordered physical visits and all component interventions against each archived result."""
import json,sys,runpy
from pathlib import Path
from multiprocessing import get_context
from functools import lru_cache
J=Path(__file__).resolve().parent
P=J.parent/'v95-plan'
D=runpy.run_path(str(P/'decision-Codex.py'))
L,E,T,G,M,pack,sha=[D[k]for k in ('L','E','T','G','M','pack','sha')]
R=runpy.run_path(str(P/'residual-Codex.py'))
read=lambda n:G['unpack'](P/(n+'-Codex.json.xz'))
@lru_cache(None)
def source(a):
    if a in ('split','shared','bound95','base94'):return D['build'](a)
    if a in L['arms']:return L['build'](a)
    if a in E['arms']:return E['build'](a)
    return T['build'](a)
def play(job):
    n,arms=job
    if n=='residual':
        m,cs,b=R['visit'],R['cases'](),debt['base94']
    else:m,cs,b=D['reference'](n)
    result={}
    for a in arms:
        p=q/'arms'/(a+'.py')
        assert p.read_text()==source(a)
        mod=K['N']['H']['FIX']['load'](str(p))
        if n=='residual':expect=debt[a]if a!='split'else b
        elif a in ('bound95','shared'):expect=b|final[n][a]
        elif a in ('settled95','close'):expect=end[a][n]
        elif a in ('split','base94'):expect=b
        elif a in extra[n]:expect=b|extra[n][a]
        elif n=='turns':expect=turns[a]
        else:expect=b|initial[n][a]
        assert cs.keys()==expect.keys()
        for k,c in cs.items():assert M['visit'](m,mod,c)==expect[k],(n,a,k)
        result[a]=sha(pack(expect))
        print(n,a,len(cs),flush=True)
    row=dict(n=len(cs),inputs=sha(pack(cs)),arms=result)
    (q/(n+'-'+arms[0]+'.check')).write_text(json.dumps(row,sort_keys=True))
    return n,row
if __name__=='__main__':
    q=Path(sys.argv[1])
    K=D['K']
    final,extra,initial,end,turns,debt=map(read,('decision','extensions','outcomes','finish','turns','residual'))
    jobs=[]
    for n in list(final)+['residual']:
        arms={'base94','bound95','split'}
        if n!='residual':
            arms.update(final[n])
            if n in M['primary']:arms.update(initial[n])
            arms.update(extra[n])
            if n=='turns':arms.update(turns)
            if n in end['base94']:arms.update(end)
        for a in sorted(arms):
            p=q/'arms'/(a+'.py')
            if not p.exists():p.write_text(source(a))
            assert p.read_text()==source(a)
        jobs.append((n,sorted(arms)))
    data={}
    pending=[]
    for n,g in jobs:
        for a in g:
            record=q/(n+'-'+a+'.check')
            if not record.exists():
                pending.append((n,[a]))
                continue
            r=json.loads(record.read_bytes())
            assert list(r['arms'])==[a]
            data.setdefault(n,dict(r,arms={}))['arms'].update(r['arms'])
    print('Remaining',len(pending),flush=True)
    with get_context('fork').Pool(7,maxtasksperchild=6)as pool:
        for n,r in pool.imap_unordered(play,pending,chunksize=1):
            data.setdefault(n,dict(r,arms={}))['arms'].update(r['arms'])
    for n,g in jobs:assert sorted(data[n]['arms'])==g
    assert sum(r['n']for r in data.values())==35216
    (q/'repeat.json').write_text(json.dumps(data,sort_keys=True,indent=1)+'\n')

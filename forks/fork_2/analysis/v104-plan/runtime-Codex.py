"""Interleave paired visits, alternating which source is evaluated first."""
from pathlib import Path
from statistics import median
import json,sys,runpy,time
J=Path(__file__).resolve().parent
C=runpy.run_path(str(J/'contrast-Codex.py'))
read,sha,pack,H,D,visit=[C[n]for n in ('read','sha','pack','H','D','visit')]
def run(q):
    arms=['base103','renew']if q.name=='phase3'else ['base103','solid']
    cases=C['decks']()
    d=D['unpack'](J/('renewed-Codex.json.xz'if q.name=='phase3'else 'refined-Codex.json.xz'))
    meta=read(q/'meta.json')
    pairs={}
    for a in arms:
        p=q/f'arms/{a}.py'
        assert sha(p.read_bytes())==meta[a]['sha256']
        pairs[a]=H['load'](str(p))
    order=sorted(((n,k)for n,g in cases.items()for k in g),key=lambda x:sha(pack(x)))
    durations=[]
    for i,(n,k)in enumerate(order):
        m,c=cases[n][k]
        values={}
        for a in (arms if i%2 else arms[::-1]):
            start=time.process_time_ns()
            t=visit(m,pairs[a],c)
            values[a]=time.process_time_ns()-start
            assert t==d['changes'][a][n].get(k,d['base'][n][k]),(n,k,a)
        durations.append([n,k,values['base103'],values[arms[1]]])
    return dict(programs={a:meta[a]for a in arms},paired_ns=durations)
def summary(r):
    rows=r['paired_ns']
    a,b=([x[i]for x in rows]for i in [2,3])
    return dict(visits=len(rows),median_delta_ns=median(y-x for x,y in zip(a,b)),
                total_ns=[sum(a),sum(b)],median_ns=[median(a),median(b)])
if __name__=='__main__':
    dest=J/('cpu-Codex.json'if '--final'in sys.argv else'runtime-Codex.json')
    if len(sys.argv)>1 and not sys.argv[1].startswith('--'):
        r=run(Path(sys.argv[1]))
        r['summary']=summary(r)
        if '--capture'in sys.argv:dest.write_text(json.dumps(r,sort_keys=True,indent=1)+'\n')
        print(r['summary'])
    else:
        r=read(dest)
        assert r['summary']==summary(r)and len({tuple(x[:2])for x in r['paired_ns']})==1756
        print(r['summary'])

"""Replay both authority proposals and the frozen control in mixed order against exact isolated records."""
from pathlib import Path
from itertools import zip_longest
from multiprocessing import get_context
from collections import Counter
import runpy,sys,json
A=Path(__file__).resolve().parent
B=runpy.run_path(str(A/'followup-Codex.py'))
H,D,pack,sha=[B[k]for k in ('H','D','pack','sha')]
def pick():
    groups=[]
    for name,cases in [('protected',H['sample']()),('adverse',B['fresh']())]:
        doc=H['read'](A/(name+'-Codex.json'))
        assert doc['inputs']==sha(pack({k:c for k,(m,c)in cases.items()}))
        path=A/(name+'-Codex.json.xz')
        assert doc['archive']==sha(path.read_bytes())
        raw=D['unpack'](path)
        for group in sorted({k.split('/')[0] for k in cases}):
            keys=sorted(k for k in cases if k.startswith(group+'/'))
            sample=set(keys[::13])
            for axis in ('script','shape','route','ending','mode'):
                for value in {cases[k][1][axis] for k in keys}:
                    sample.add(next(k for k in keys if cases[k][1][axis]==value))
            groups.append([(name+'/'+k,*cases[k],{a:sha(pack(raw[a].get(k,raw['base95'][k])))for a in arms})for k in sorted(sample)])
    return [t for row in zip_longest(*groups) for t in row if t]
def run(job):
    arm,back=job
    pair=H['load'](str(q/(arm+'.py')))
    results={}
    for key,m,c,expected in (reversed(order) if back else order):
        observed=H['visit'](m,pair,c)
        digest=sha(pack(observed))
        assert digest==expected[arm],(arm,key)
        results[key]=digest
    return arm,back,sha(pack(results))
if __name__=='__main__':
    q=Path(sys.argv[1])
    arms=('base95','bounded','phrases')
    meta=B['materialize'](q,arms)
    order=pick()
    with get_context('fork').Pool(4)as workers:
        observed={(a,b):h for a,b,h in workers.map(run,[(a,b)for a in arms for b in (False,True)])}
    assert all(observed[a,False]==observed[a,True]for a in arms)
    groups=Counter('/'.join(k.split('/')[:2])for k,*_ in order)
    report=dict(counts=groups,visits=len(order),replays=len(order)*len(arms)*2,programs=meta,
                schedule=sha(pack([k for k,*_ in order])),results={a:observed[a,False]for a in arms})
    dest=A/'schedules-Codex.json'
    if '--generate'in sys.argv:dest.write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
    assert H['read'](dest)==report
    print(report['visits'],report['replays'],groups)

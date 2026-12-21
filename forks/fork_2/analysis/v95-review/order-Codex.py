"""Confirm frozen observations under interleaved and reverse store schedules."""
from pathlib import Path
from itertools import zip_longest
from multiprocessing import get_context
from collections import Counter
import runpy,lzma,json,sys

HERE=Path(__file__).resolve().parent
A=runpy.run_path(str(HERE/'recheck-Codex.py'))
F,Q,D,sha,pack=[A[k] for k in ('F','Q','D','sha','pack')]

def execute(job):
    version,reverse=job
    path=F/('agent_'+version+'.py')
    assert sha(path.read_bytes())==A['pins'][version]
    pair=Q['load'](str(path))
    schedule=list(reversed(ordered)) if reverse else ordered
    records={}
    for group,key in schedule:
        _,m,cs=decks[group]
        row=D['M']['visit'](m,pair,cs[key])
        assert row==baseline[group][version][key],(version,group,key)
        records[group+'/'+key]=sha(pack(row))
    return version,reverse,sha(pack(records))

if __name__=='__main__':
    assert sys.version_info[:2]==(3,12) and sys.flags.isolated and __debug__
    decks=A['panels']()
    A['reference'].__globals__['decks']=decks
    raw=(HERE/'recheck-Codex.json.xz').read_bytes()
    assert sha(raw)==json.loads((HERE/'recheck-Codex.json').read_bytes())['archive']
    diff=json.loads(lzma.decompress(raw))
    samples=[]
    baseline={}
    for g,(_,_,cs) in decks.items():
        current,_=A['reference'](g)
        baseline[g]={'v96':current,'v95':current|diff[g]}
        keys=set(sorted(cs)[::17])
        # Include every answer type, seller history, shape and route in this study.
        for axis in ('script','policy','shape','route'):
            for value in {c.get(axis) for c in cs.values()}:
                keys.add(next(k for k in sorted(cs) if cs[k].get(axis)==value))
        samples.append([(g,k) for k in sorted(keys)])
    ordered=[key for batch in zip_longest(*samples) for key in batch if key]
    with get_context('fork').Pool(4) as pool:
        results={(v,r):h for v,r,h in pool.map(execute,[(v,r) for v in A['pins'] for r in (False,True)])}
    for v in A['pins']:assert results[v,True]==results[v,False]
    report=dict(counts=Counter(g for g,k in ordered),rows=len(ordered),runs=4,
                schedule=sha(pack(ordered)),observations={v:results[v,False] for v in A['pins']})
    path=HERE/'order-Codex.json'
    if sys.argv[1:]==['--regenerate']:path.write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
    assert json.loads(path.read_bytes())==report
    print(report)

"""Reproduce the disposable comparisons and preserve each distinct outcome."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import json
from hashlib import sha256
from copy import deepcopy
from collections import Counter
import evidence
from evidence import HERE
from variants2 import module,source,p,check
from episodes import episodes,FROZEN
from pathways import paths

CORE='BRHMLWECQ'
FLAGS=('','N','B','R','H','BR','RH','BRH','M','G','F','L','K','FL','A','W','C','WC','D','E','WE','P','Q','LQ','Y','Z','WZ',CORE,CORE+'Z')

def fold(table):
    index={}
    for variant,rows in table.items():
        for k,r in rows.items():
            current=index.setdefault(k,[])
            old=next((x for x in current if x['result']==r),None)
            if old:
                old['variants'].append(variant)
            else:
                current.append(dict(variants=[variant],result=r))
    return index

def aggregate(rows):
    original=[rows[k] for k in FROZEN['paired']]
    return dict(calls=sum(r['calls'] for r in original),paid=sum(r['paid'] for r in original),
                contacts=sum(len(r['contacts']) for r in original),steps=sum(r['steps'] for r in original),
                outcomes=dict(Counter(r['outcome'] for r in original)),
                end=dict(Counter(str(r['end']) for r in original)),
                changed_actions=[k for k in FROZEN['paired'] if [t[1] for t in rows[k]['wire']]!=FROZEN['episodes']['cases'][k]['sent']])

def regression(a):
    rows={}
    for case,base in FROZEN["planned"].items():
        group,key=case.split("/")
        r=check.trials.run(a,group,key)
        r.pop('reservations',None)
        if r!=base:
            rows[case]=dict(result=r,old_verdict=check.trials.verdict(r))
    more=check.extra(a)
    assert more==FROZEN['challenges']
    assert check.compare_charge_dimensions(a)==FROZEN['dimension_stress']
    # Preserve the old expectation separately. The new one-action case is in pathways.batch.
    original=p.transport
    try:
        try:
            transport=original(a)
        except AssertionError:
            transport='original batch expectation differs'
        p.transport=lambda candidate: transport
        extra=json.loads(json.dumps(check.boundaries(a)))
    finally:
        p.transport=original
    assert set(extra)==set(FROZEN["additional"])
    changes={k:r for k,r in extra.items() if FROZEN["additional"][k]!=r}
    return dict(planned_deltas=rows,additional_deltas=changes,challenges_equal=len(more),same_dimensions=True)

def experiment():
    ev,ep,summary,sources,baseline={},{},{},{},{}
    for flags in FLAGS:
        name=flags or 'v1'
        a=module(flags)
        raw=source(flags).encode()
        sources[name]=dict(bytes=len(raw),sha256=sha256(raw).hexdigest())
        if flags in ('',CORE,CORE+'Z','A','W','M','L','BRH'):
            baseline[name]=regression(a)
        if flags in ('N','G'):
            if flags=='N':
                ev[name]={k+'/'+i:v for k,m in paths(a).items() if k=='transport' for i,v in m.items()}
            else:
                from episodes import episode
                ep[name]={k:episode(a,k) for k in ('roles-duplicate','roles-unrelated','roles-opaque','roles-separate')}
            continue
        ev[name]={k+'/'+i:v for k,m in paths(a).items() for i,v in m.items()}
        ep[name]=episodes(a)
        summary[name]=aggregate(ep[name])
    return dict(sources=sources,summary=summary,regression=baseline,paths=fold(ev),episodes=fold(ep))

if __name__=="__main__":
    assert __debug__
    evidence.pin()
    result=experiment()
    print(json.dumps(result,sort_keys=True,indent=1,allow_nan=False))

"""Reconcile public interview proxies and compare observed message use and world difficulty."""
from collections import Counter
import io
import json
from hashlib import sha256
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from races import CACHE, Records, verdict

def count(n):
    path,pin=CACHE[n]
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==pin
    rows=Records(io.BytesIO(raw)).load()
    own=[x for x in rows if x['agent']=='Hero']
    assert len(own)==180
    worlds={}
    by_result={}
    for world in sorted({x['world'] for x in rows}):
        field=[x for x in rows if x['world']==world]
        limit=max(len(x['msgs']) for x in field)
        assert all(x['budget']==limit for x in field)
        correct=Counter(x['agent'] for x in field if x['passed'])
        worlds[world]=dict(attempts=len(field),passes=sum(correct.values()),versions=len(set(x['agent'] for x in field)),
                           highest_pass_count=max(correct.values()),hero_passes=correct['Hero'],observed_max_messages=limit)
    for reason in sorted(set(verdict(x) for x in own)):
        selected=[x for x in own if verdict(x)==reason]
        by_result[reason]={}
        for term in sorted({x['term'] for x in selected}):
            batch=[x for x in selected if x['term']==term]
            by_result[reason][term]=dict(attempts=len(batch),
                used_observed_maximum=sum(len(x['msgs'])==x['budget'] for x in batch),
                zero_messages=sum(not x['msgs'] for x in batch))
    return dict(by_verdict=by_result,worlds=worlds)

if __name__=='__main__':
    assert __debug__
    print(json.dumps({n:count(n) for n in CACHE},indent=2,sort_keys=True))

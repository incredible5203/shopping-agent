"""Falsify an empty-cart shortcut with identical public histories and later corrections."""
from pathlib import Path
from collections import Counter
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from split27 import v,SELECT,ARM
from post27 import seed,api,LOW,HIGH

def run():
    data={}
    for code in ('base',SELECT,ARM):
        a=api['load'](v.write(code))
        a.time=api['Clock']()
        totals={}
        rows={}
        for extra in range(3):
            counts=Counter()
            for kind in ('omitted','later','delayed','blank'):
                for n in (4,6,9):
                    for corrected in (False,True):
                        q,w,cart,reads,read,conflict,eligible=seed(a,kind,n,corrected)
                        assert not cart and conflict() and eligible()
                        for _ in range(extra):
                            if q.left()>2:read(LOW)
                        if q.left()>=2 and len(reads)==2+extra:
                            if q.named_rows[LOW][1]=='matte':item=LOW
                            elif conflict() and eligible():item=HIGH
                            else:item=None
                            if item:q.act('set_quantity',dict(sku=item,qty=1))
                        if cart:q.act('checkout',{})
                        if not q.finished and q.left():q.act('decline',{})
                        assert q.finished and len(w.wire)<=n and not w.model
                        bought=w.wire[-1][0]=='checkout'
                        valid=bought and cart=={(LOW if corrected else HIGH):1}
                        k=f'{extra}/{kind}/{n}/{corrected}'
                        rows[k]=dict(wire=w.wire,valid=valid,wrong=bought and not valid,chosen=cart)
                        counts.update(n=1,bought=bought,wrong=bought and not valid,valid=valid,declined=not bought)
            totals[extra]=counts
        data[code]=dict(sha256=a.source_digest,rows=rows,totals=totals)
    assert all(r['rows']==rows for r in data.values())
    return dict(pins={k:r['sha256'] for k,r in data.items()},rows=rows,totals=totals)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True))

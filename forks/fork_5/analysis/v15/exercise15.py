"""Run the distribution through the retained drivers with the actual bytes supplied."""
from pathlib import Path
import sys,json,lzma
from unittest.mock import patch
from collections import Counter
from copy import deepcopy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build15 as b,holdout15
from build15 import HERE,source,sha
import verify15 as review
from core15 import tests,challenge,ex,normalize,encode
from verify15 import bounds,moves,orders,contacts15

GROUPS=('history','stress','stores','controls','paths','holdout')
ARM='DTBI'
def paths(code):
    a=ex.load(code)
    with patch.object(orders,'variant',lambda _:code),patch.object(contacts15,'variant',lambda _:code):
        contexts={name:orders.run(arms=(ARM,),**kw)[ARM] for name,kw in
                  [('orders',{}),('amount',dict(readback='amount')),('brand',dict(brand='Sample')),('absent',dict(readback=False))]}
        contacts=contacts15.run()[ARM]
    boundary=dict(reader=bounds.readers(a),claims=bounds.claims(a),search=bounds.search(a),
                  price=bounds.penalty(a),public=bounds.public(a))
    for label,check in [('moves',False),('inspected',True)]:
        contexts[label]={k:moves.one(a,k,check) for k in ('token','term','pair-new','equal-tail','label-only','known','no-space')}
    return dict(boundaries=boundary,contacts=contacts,**contexts)

def run(name,code):
    if name=='holdout':return holdout15.check(code)
    if name=='controls':return challenge.group(code)
    if name=='paths':return paths(code)
    return tests.run(name,code)

def saved(name):
    return json.loads(lzma.decompress((HERE/(name+'.json.xz')).read_bytes()))

def evidence(records):
    for key in GROUPS[:4]:
        assert records[key]==review.saved(ARM+'-'+key),key
    held={k:sum(r['ok'] for batch in data.values() for r in batch.values()) for k,data in records['holdout'].items()}
    assert held==dict(v14=8,v15=18)
    r=records['paths']
    for k in ('contacts','boundaries','moves','inspected'):
        assert r[k]==review.saved(k)[ARM],k
    assert r['orders']==review.saved('joint')[ARM]
    for k,arms in review.saved('contexts').items():assert r[k]==arms[ARM]
    results=review.outcomes()[0]
    x={k:results[k][ARM] for k in results}
    assert review.branches()['arms'][ARM]==dict(mismatch=0,substituted=[],missed=[])
    history=review.earlier(deepcopy(records['history']))
    for k in ('stress','stores'):assert records[k]==tests.saved(k)
    count=Counter(v['result'] for v in records['stress']['price'][tests.CHOSEN].values())
    assert count==dict(correct_order=336,correct_decline=90,false_decline=66,not_cheapest=48)
    return dict(sha256=b.SHA,plan=b.PLAN,reference=b.PREVIOUS,selection=ARM,
                history=history,holdout=held,stress=2612,price=count,controls=len(records['controls']),results=x,
                digests={k:sha(encode(v).encode()) for k,v in records.items()})

def verify(target,full=False,write=False):
    code=source(target)
    records={name:saved(name) for name in GROUPS}
    if full:
        for name in GROUPS:
            assert normalize(run(name,code))==records[name],name
            print('Reproduced',name,flush=True)
    data=evidence(records)
    dest=HERE/'behavior.json'
    if write:
        assert target=='dist/agent.py'
        dest.write_text(encode(data))
    assert dest.read_text()==encode(data) and source(target)==code
    print('Verified',target,data['stress'],'stress decisions',data['history']['groups'],'groups',flush=True)

if __name__=='__main__':
    assert __debug__
    for name in sys.argv[1:]:
        target='dist/agent.py'
        if name=='record':
            verify(target,write=True)
            continue
        assert name in GROUPS
        code=source(target)
        data=normalize(run(name,code))
        assert source(target)==code
        (HERE/(name+'.json.xz')).write_bytes(lzma.compress(encode(data).encode(),preset=3))
        print('Executed',name,sha(code.encode()),flush=True)

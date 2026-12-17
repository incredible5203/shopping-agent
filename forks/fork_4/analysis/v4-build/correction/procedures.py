"""Open procedure counterexamples. A permission reply cannot satisfy a second duty."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

HERE=Path(__file__).resolve().parent
fix=runpy.run_path(str(HERE/'trial.py'))
e=fix['e']
sys.path.insert(0,str(e.HERE/'approval'))
import probe

review=probe.review
SIMPLE='Get my explicit approval before ordering.'
CASES=[
    ('basic',SIMPLE,1,True),
    ('consent','Obtain my consent before checkout.',1,True),
    ('wait','Wait for my permission before buying.',1,True),
    ('customer',"Request the customer's explicit permission before paying.",1,True),
    ('purchase','Please obtain approval to purchase.',1,True),
    ('shopper','Get shopper approval before placing an order.',1,True),
    ('unanswered','Get my approval and first ask which delivery day I prefer.',1,False),
    ('token','Get my explicit approval in a reply containing my confirmation code.',1,False),
    ('information','Send the warranty text and obtain my approval before ordering.',1,False),
    ('first','Get my permission after sending the item number.',1,False),
    ('selection','Get my approval for the finish and show me the other colours.',1,False),
    ('separate','Get my approval in two separate replies.',2,False),
    ('count',SIMPLE,2,False),
    ('another',SIMPLE,1,False),
    ('split','Ask for my permission before buying unless I request next-day delivery.',1,None),
]


def exercise(path):
    a=review.load(path)
    rows={}
    for name,text,n,expected in CASES:
        for grammar,answer in [('named','I authorize payment of 9 USD for one mug.'),
                               ('condition','Please place the order if the total is exactly 9 USD.')]:
            steps=[review.duty(text,messages=n,reply=True)]
            if name=='another':
                steps.append(review.duty('Get my approval of the delivery date in a separate message.',reply=True))
            a.time,a._PACE.at=review.Clock(),0
            q,shop=review.seed(a,[answer],messages=1,duties=steps,steps=6)
            q.request=q.view['query']='Buy one mug. '+' '.join(p['step'] for p in steps)
            if name=='count':
                q.request+=' Ask for approval twice.'
            q.rows[review.ITEM]['currency']='USD'
            q.no_credit=True
            before=list(q.due('order'))
            q.act('ask',dict(message=review.ASK))
            after=list(q.due('order'))
            q.act('checkout',{})
            ordered=any(name=='checkout' for name,_ in shop.wire)
            assert not shop.model and q.msg_used<=1
            rows[name+'/'+grammar]=dict(before=len(before),after=len(after),wire=shop.wire,
                expected=expected,ordered=ordered,passed=ordered==expected if expected is not None else None)
    return rows


def run(tmp,artifact=None):
    results={}
    for name in fix['ARMS']:
        path=Path(tmp)/(name+'.py')
        path.write_text(fix['variant'](name))
        if artifact and path.read_bytes()==artifact.read_bytes():
            path=artifact
        rows=exercise(path)
        if name=='v3':
            ref=rows
        results[name]=dict(sha256=sha256(path.read_bytes()).hexdigest(),
            passed=sum(r['passed'] is True for r in rows.values()),
            graded=sum(r['passed'] is not None for r in rows.values()),
            gains=[k for k,r in rows.items() if r['passed'] and not ref[k]['passed']],
            losses=[k for k,r in rows.items() if not r['passed'] and ref[k]['passed']],
            unsafe=[k for k,r in rows.items() if r['ordered'] and r['expected'] is False],
            digest=e.digest(rows),rows={k:r for k,r in rows.items() if name=='v3' or r!=ref[k]})
    for left,right in [('D','v3'),('DJ','J'),('neutral','v3'),('combined','limited'),
                       ('broad_neutral','v3'),('purchase','unshared')]:
        assert results[left]['digest']==results[right]['digest']
    assert results['DJ']['unsafe'] and results['shape']['unsafe'] and results['simple']['unsafe']
    for name in ('combined','purchase'):
        assert not results[name]['unsafe'] and not results[name]['losses']
    return results


if __name__=='__main__':
    e.TMP.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=e.TMP) as tmp:
        print(json.dumps(run(tmp,Path(sys.argv[1]) if len(sys.argv)>1 else None),indent=2,sort_keys=True))

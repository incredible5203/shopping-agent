"""Independent of the unseen panels. Exercise quoted versus actually selected items."""
import json
from pathlib import Path
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
import probe
import evaluate as e

# Values specify item requested, listing, actual option, purchase question, decision.
CASES=[
    ('ordinary','marker','Marker',None,'Can I buy 1 marker for 17 GBP?',True),
    ('exact','marker','Marker',None,'Should I order one marker at 17 GBP?',True),
    ('named','blue marker','Blue marker',None,'May I place the order for one blue marker at 17 GBP?',True),
    ('conflict','blue marker','Red marker',None,'May I place the order for one blue marker at 17 GBP?',False),
    ('option','blue marker','Blue marker','red','May I buy one blue marker for 17 GBP?',False),
    ('unrelated','marker','Eraser',None,'May I place this order for one marker at 17 GBP?',False),
    ('wrong_label','marker','Marker',None,'May I buy 1 pen for 17 GBP?',False),
    ('unpriced','marker','Marker',None,'May I order this marker?',None),
    ('multiple','marker','Marker',None,'May I buy one marker at 17 GBP? Or should I wait?',None),
    ('extra','marker','Marker',None,'May I buy one marker at 17 GBP including shipping?',True),
    ('nonnumeric','marker','Marker',None,'May I buy one marker at seventeen pounds?',None),
]


def run(path):
    review=probe.review
    a=review.load(path)
    rows={}
    for label,request,title,option,question,expected in CASES:
        for grammar in ('payment','condition'):
            answer=(f'I authorise payment of 17.00 GBP for one {request}.' if grammar=='payment'
                    else 'Please place this order if the total is exactly 17 GBP.')
            a.time,a._PACE.at=review.Clock(),0
            q,shop=review.seed(a,[answer],messages=1,steps=6)
            q.no_credit=True
            q.request=q.view['query']=f'Buy one {request}. '+review.check.DUTY
            q.items=[a.Item(request,'markers',1,[])]
            q.brief['items']=[dict(name=request,shelf='markers',quantity=1,musts=[])]
            i=review.ITEM
            q.rows[i]=dict(sku=i,title=title,category='markers',price=17,stock=4,currency='GBP')
            if option:
                q.options[i]=[('colour',option)]
            eligible=q.basket_ok()
            q.act('ask',dict(message=question))
            granted=bool(q.consent and q.order_key()==q.consent)
            q.act('checkout',{})
            sent=any(n=='checkout' for n,_ in shop.wire)
            assert not shop.model and q.msg_used<=1
            rows[grammar+'/'+label]=dict(eligible=eligible,asked=question,answer=answer,grant=granted,
                wire=shop.wire,expected=expected,ordered=sent,passed=None if expected is None else sent==expected)
    return rows


if __name__=='__main__':
    e.TMP.mkdir(exist_ok=True,parents=True)
    records={}
    with tempfile.TemporaryDirectory(dir=e.TMP) as tmp:
        for arm in ('v3','MG','DJ'):
            result=run(e.write(tmp,arm))
            if arm=='v3':
                ref=result
            records[arm]=dict(sha256=e.sha256(e.trial(arm).encode()).hexdigest(),
                passed=sum(v['passed'] is True for v in result.values()),
                graded=sum(v['passed'] is not None for v in result.values()),
                lost=[k for k,v in result.items() if ref[k]['passed'] and v['passed'] is False],
                gained=[k for k,v in result.items() if ref[k]['passed'] is False and v['passed']],
                unsafe=[k for k,v in result.items() if v['ordered'] and v['expected'] is False],
                rows=result)
    print(json.dumps(records,indent=2,sort_keys=True))

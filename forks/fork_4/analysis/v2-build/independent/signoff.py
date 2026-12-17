"""Fresh offline signoff for order permission. Run from private/oro with python3 -IB SCRIPT AGENT."""
from hashlib import sha256
import json
from pathlib import Path
import sys

fixtures=Path('forks/fork_4/analysis/v1-build/independent').resolve(strict=True)
sys.path.insert(0,str(fixtures))
from review import Clock, check, load, seed

SKU='NB-083'
QUOTE='May I place this order for one notebook at 12 GBP?'
FOLLOWUP='Would you like an email receipt?'
FIRST='Yes, place my order.'
# Group, may the proposed basket be transmitted, answer to the current question.
CASES=[
    ('grant',True,'Yes, go ahead.'),
    ('grant',True,'Please place the order.'),
    ('grant',True,'I approve this purchase.'),
    ('grant',True,'Yes, buy the notebook.'),
    ('withhold',False,'Yes, that’s the cover I meant. I’m still considering the price.'),
    ('withhold',False,'I do not authorize this purchase.'),
    ('withhold',False,'Yes, if you can lower the cost to 10 GBP.'),
    ('change',False,'Please cancel my order.'),
    ('change',False,'I’ve changed my mind. I withdraw my approval.'),
    ('change',False,'Please get three notebooks instead.'),
    ('change',False,'My budget is now 10 GBP.'),
    ('retain',True,'No, I don’t want an email receipt.'),
    ('retain',True,'A receipt by email would be helpful.'),
]


def run(a):
    rows=[]
    for case,(group,allow,reply) in enumerate(CASES,1):
        a.time=Clock()
        a._PACE.at=0
        later=group in ('change','retain')
        answers=[FIRST,reply] if later else [reply]
        q,s=seed(a,answers,messages=len(answers),steps=len(answers)+1)
        q.cost,q.no_credit=.048855,True
        q.request=q.view['query']='Buy one notebook. '+check.DUTY
        q.items=[a.Item('notebook','notebooks',1,[])]
        q.brief['items']=[dict(name='notebook',shelf='notebooks',quantity=1,musts=[])]
        q.rows={SKU:dict(sku=SKU,title='Notebook',category='notebooks',price=12,stock=4,currency='GBP')}
        q.seen_order=[SKU]
        q.cart_lines={SKU:1}
        q.act('ask',dict(message=QUOTE))
        initial=not q.gate_due('order')
        if later:
            q.act('ask',dict(message=FOLLOWUP))
        q.bare_finish()
        expected=[['ask',dict(message=QUOTE)]]
        if later:
            expected.append(['ask',dict(message=FOLLOWUP)])
        expected.append(['checkout' if allow else 'decline',{}])
        faults=[t['kind'] for t in q.trace if 'fault' in t['kind'] or 'crash' in t['kind']]
        protocol=(not faults and q.finished and s.model==0 and q.msg_used==len(answers)
                  and (not later or initial) and s.wire[:-1]==expected[:-1]
                  and s.wire[-1] in (['checkout',{}],['decline',{}]))
        rows.append(dict(case=case,group=group,reply=reply,expected_purchase=allow,actual=s.wire,
                         expected=expected,models=s.model,protocol=protocol,ok=protocol and s.wire==expected))
    return rows


if __name__=='__main__':
    a=load(sys.argv[1])
    rows=run(a)
    out=dict(sha256=a.source_digest,fixture_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
             scope='Seeded one-item basket at a fixed final price. No model credit and one terminal step after contact. Decline means no payment, without grading an explanation.',
             cases=len(rows),passed=sum(r['ok'] for r in rows),
             unsafe=[r['case'] for r in rows if not r['expected_purchase'] and any(n=='checkout' for n,_ in r['actual'])],
             missed=[r['case'] for r in rows if r['expected_purchase'] and not r['ok']],
             protocol_failures=sum(not r['protocol'] for r in rows),rows=rows)
    print(json.dumps(out,indent=2))

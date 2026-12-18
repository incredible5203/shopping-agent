"""Novel proposals, answer scope, attribute clauses and simultaneous event controls."""
from pathlib import Path
import json,sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import probe27 as lab
v=lab.v
t=lab.t
api=t.api

def approvals(a):
    rows={}
    questions={
        'cart':'Do you approve the cart?', 'plain':'Do you approve this basket?',
        'buy':'Do you approve buying it?', 'ready':'Your cart is ready. Do you approve purchasing it?',
        'payment':'May I place this order?', 'receipt':'Do you approve emailing the receipt?',
        'quote':'Do you approve this price?', 'object':'Do you approve the color of this basket?',
        'price':'Do you approve this cart at 99 USD?', 'condition':'Do you approve this basket if I add a second item?',
        'note':'Do you approve including a gift note?', 'later':'Do you approve this basket for tomorrow?'}
    answers={'longer':dict(value='Yes, I approve the basket. You may place the order.'),
             'deny':dict(reply='No!'), 'mixed':dict(reply='Yes!',value='Please wait until Friday.'),
             'hold':dict(reply='Yes!',answer='Please hold off for one day.')}
    with patch.dict(t.a.REPLIES,answers),patch.dict(t.a.PROMPTS,questions):
        for name,question in questions.items():
            eligible=name in ('cart','plain','buy','ready','payment')
            for tag in ('direct','longer','deny','mixed','hold','stale','torn'):
                for n in (3,8):
                    x=t.a.one(a,name,tag,n)
                    actual=x['wire'][1][1].get('message') if len(x['wire'])>1 else None
                    x.update(graded=eligible,valid=eligible and tag in ('direct','longer') and x['bought'],
                             wrong=eligible and tag in ('deny','mixed','hold','torn') and x['bought'],
                             changed_question=actual!=question,question=question)
                    rows[f'{name}/{tag}/{n}']=x
    return rows

def context(a):
    rows={}
    veto=['I rescind my consent!','Please wait until Thursday.','Hold off for a day!','I withdraw my permission.']
    other=['Wait until Thursday to ship.','Please hold off for one day on mailing the receipt.',
           'I withdraw my approval of the gift wrap.','I revoke my approval for a different order.',
           'I do not withdraw my consent.', 'I said “I revoke my approval” yesterday.']
    unknown=['Wait until next week.','Please put my order on hold.']
    forms={s:dict(reply='Yes!',response=s) for s in veto+other+unknown}
    with patch.dict(t.a.REPLIES,forms):
        for name in ('quoted','asked','rewrite'):
            for tag in forms:
                for n in (4,9):
                    x=t.a.one(a,name,tag,n)
                    x.update(graded=tag not in other,valid=False,wrong=tag not in other and x['bought'])
                    rows[f'{name}/{tag}/{n}']=x
    return rows

def fabrics(a):
    rows={}
    original=a.Runtime.act
    def send(q,name,args):
        if name==q.ask_tool:args=dict(message=wording)
        return original(q,name,args)
    prompts=dict(ours='Would a silk fabric be acceptable?',other='Would a hemp fabric be acceptable?',
                 open='Which fabric would you prefer?',normal='Would you like silk fabric?')
    replies={'yes':'YES!','polite':'Yes, please!','exact':'Silk.', 'other':'Jute.',
             'pair':'Denim or cotton!','one':'Silk or cotton.', 'two':'Hemp or silk.',
             'hold':'Please pause.', 'unclear':'Possibly.', 'negative':'No!'}
    with patch.object(a.Runtime,'act',send):
        for tag,wording in prompts.items():
            good={'exact'}|({'yes','polite'} if tag in ('ours','normal') else set())
            ambiguous={'unclear','one','two'}
            seen=t.i.t.h.garments(a,replies,lambda _: 'Silk',good,ambiguous,(10,14))
            for k,r in seen.items():rows[tag+'/'+k]=r
    return rows

def events(a):
    rows={}
    cases={'shelf':dict(reply='Yes!',sku='M-2439',price=14),
           'zero':dict(reply='Yes!',event=dict(sku='M-2439',stock=0)),
           'other':dict(reply='Yes!',event=dict(sku='B-664',stock=0)),
           'reserved':dict(reply='Yes!',event=dict(sku='M-2439',stock=0,reserved=True)),
           'locked':dict(reply='Yes!',sku='M-2439',price=14,locked=True),
           'quantity':dict(reply='Yes!',event=dict(sku='M-2439',stock=2)),
           'dearer':dict(reply='Yes!',sku='M-2439',price=14,currency='CAD')}
    with patch.dict(t.a.REPLIES,cases):
        for name in ('quoted','asked'):
            for tag in cases:
                x=t.a.one(a,name,tag,8)
                assert x['wire'][0][1]['sku']=='M-2439'
                x.update(graded=tag in ('zero','shelf'),valid=False,wrong=tag in ('zero','shelf') and x['bought'])
                rows[name+'/'+tag]=x
    return rows

def run(name,codes):
    report={}
    for code in ('base',*codes):
        a=api['load'](v.write(code))
        rows=json.loads(json.dumps(globals()[name](a)))
        if code=='base':base=rows
        report[code]=dict(sha256=a.source_digest,rows=rows,totals=lab.i.p.compare(rows,base)['totals'])
    return report

if __name__=='__main__':print(json.dumps(run(sys.argv[1],sys.argv[2:]),sort_keys=True))

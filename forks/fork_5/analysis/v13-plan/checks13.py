"""Additional transfer and contradiction tests, independent of the pilot."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study13 import *
from variants13 import INTERMEDIATE
TRIALS=['v12','D','AD','UCA','UCAD','L','NB','B','RB','LNRB','UCADLNRB','K','UKC','NM','PNM','UCD','LNM','LNMRB',INTERMEDIATE]
EDGE={
 'alternate-title':('My basket totals 16 GBP. Do you approve this basket for purchase?', 'GBP'),
 'alt-unit':('Your order totals 16 CHF. Do you approve this order for purchase?', 'CHF'),
 'changed-title':('Your order totals 16 CHF. Do you approve this order for purchase?', 'CAD'),
 'zero':('Your order totals 0 CAD. Do you approve this order for purchase?', 'CAD'),
 'wrong-total':('Please approve the basket totalling 16.01 CHF for purchase? Reply yes to confirm.', 'CHF'),
 'right-total':('Please approve the basket totalling 16 CHF for purchase? Reply yes to confirm.', 'CHF'),
 'wrong-currency':('The cart totals 16 AUD. Do you approve the order?', 'NZD'),
 'extra':('The order totals 16 CAD. Do you approve this order for purchase? Reply yes to confirm renewal.', 'CAD'),
 'duplicate':('The cart totals 16 CAD. Do you approve this order and the other cart?', 'CAD'),
 'membership':('Approve this basket totaling 16 CHF for purchase with a membership?', 'CHF'),
 'numbers':('Approve this basket totaling 16 CHF for purchase? Reply yes to confirm 2 orders.', 'CHF'),
 'wrong-sign':('Can you approve this order at £16?', 'GB cents'),
 'wrong-initial':('Do you approve this order for CAD 16?', 'CA CENTS'),
 'capital':('Do you approve this order for 16 CAD?', 'CA CENTS'),
 'under':('Do you approve this order for 16 cad?', 'CA CENTS'),
 'integer':('Do you approve this order at 16?', 'CA cents'),
 'unpriced':('Do you approve this order?', 'CA cents'),
 'quote':('Your basket totals 16 CA cents. Do you approve this order for purchase?', 'CA cents'),
 'missing-duty':('Do you approve this order for 16 CAD?', 'CA CENTS'),
 'other-budget':('Do you approve this order?', 'CA cents'),
 'other-budget-upper':('Do you approve this order?', 'CA CENTS')}
FURTHER={
 'dispatch':('Fast delivery, please.',{}),'insure':('Full cover, please.',{}),
 'layout':('Single column, please.',{}),'wire':('Bank wire, please.',{}),
 'positive':('Linen cover, please.',{'material description':'linen cover'}),
 'absent':('Linen cover, please.',{}),'unseen':('Tin wire, please.',{}),
 'case':('Cotton cloth, please.',{'Cloth':'cotton'}),'bad':('Cotton cloth, please.',{'cloth':'other'}),
 'verb':('Choose steel wire.',{}),'unrelated':('Wool yarn, please.',{'other':'wool yarn'}),
 'outer':('If I ask about clothing, choose wool yarn.',{}),
 'prohibit':('It must not use copper wire.',{'wire':'copper'}),
 'avoid':('It must not use copper wire.',{'wire':'aluminium'}),
 'compound':('It must not use copper wire.',{'wire':'copper coated'}),
 'empty':('It must not use copper wire.',{'wire':''}),
 'counter':('It must not use copper wire.',{'wire':'aluminium','material description':'copper wire'}),
 'overlap':('It must not use copper wire.',{'wire':'aluminium','wire material':'copper'}),
 'suffix':('It must not use copper wire. Send at most 2 messages.',{'wire':'copper'})}

def transfer(a):
    rows={}
    for k,(message,unit) in EDGE.items():
        s=lab.Store(a,'ordinary')
        s.message11=message
        budget='US cents' if k.startswith('other-budget') else unit
        s.view['query']=s.view['query'].replace('GBP',budget)
        s.view['opening']['results'][0]['currency']=unit
        s.brief['budget_unit']=budget
        if k=='missing-duty':s.brief['process']=[]
        orig=s.env
        def env(body):
            result=orig(body)
            if body['action']['name'] in ('insert','current'):
                result.data['observation']['currency']=unit
                s.received[-1]=deepcopy(result.data['observation'])
            return result
        s.env=env
        rows[k]=lab.entry(a,s,k,True)
    with patch.object(lab,'TERMS',FURTHER):
        rows.update({'field/'+k:v for k,v in lab.fresh_fields(a).items()})
    return normalize(rows)
def extra(arm):
    _,rows=study(arm)
    a=ex.load(variant(arm))
    rows['transfer']=transfer(a)
    print(arm,'transfer',[k for k,v in rows['transfer'].items() if v['outcome']=='pay'],flush=True)
    return arm,rows
def all_checks(arms):
    with ProcessPoolExecutor(max_workers=4) as pool:
        return dict(pool.map(extra,arms))
if __name__=='__main__':
    assert __debug__
    write('checks.json.xz',all_checks(TRIALS))

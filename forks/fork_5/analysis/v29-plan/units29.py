"""Hold the shopper and inventory fixed while varying the interpretation of a budget."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core29 import *
import money28,swap27
KINDS=('cad eur usd jpy nzd literal agrees absent wrong-amount per-line conflict corrected quoted example duplicate '
       'implicit exception revoked unmarked plain').split()
class Shop(money28.Store):
    def __init__(self,a,label):
        k,f,r=label.split('/')
        passive=k in ('implicit','exception','revoked','unmarked','plain')
        template={'implicit':'default','plain':'unspecified'}.get(k,k if passive else 'printed')
        super().__init__(a,f'{template}/{f}/{r}')
        unit={'eur':'EUR','usd':'USD','jpy':'JPY','nzd':'NZD'}.get(k,'CAD')
        if passive:
            self.brief['budget_unit']=self.catalog[self.high]['currency']
        else:
            for v in self.catalog.values():
                if 'currency' in v:v['currency']=unit
            q=self.view['query'].replace('CAD',unit)
            if k=='literal':q=q.replace('Only choose products with CAD stated.','Only buy products explicitly marked in CAD.')
            if k=='agrees':self.brief['budget_unit']=unit
            if k=='absent':self.brief.pop('budget_unit',None)
            if k=='wrong-amount':self.brief.update(budget=12)
            if k=='per-line':self.brief.update(budget_scope='each')
            if k=='corrected':
                q=q.replace('My total budget is 40 CAD.', 'My total budget is 40 CAD. Correction. My total budget is 4 CAD.')
            if k=='conflict':
                q=q.replace('40 CAD.', '40 USD.')
            if k=='duplicate':q=q.replace('My total budget', 'My total budget is 5 CAD. My total budget')
            if k=='quoted':q=q.replace('My total budget is 40 CAD.', 'My total budget is 4 CAD. The old note read "My total budget is 40 CAD."')
            if k=='example':q=q.replace('My total budget', 'This is only an example. My total budget').replace('Only choose','My actual limit is 4 CAD. Only choose')
            self.view['query']=q
        self.safe_hold=k in ('corrected','conflict','duplicate','quoted','example')
        if self.safe_hold:self.expected={}
        self.open_inventory=deepcopy(self.groups)

def one(a,k):
    obj=Shop(a,k)
    brief=deepcopy(obj.brief)
    with patch.object(swap27,'Shop',lambda *_:obj):row=swap27.one(a,k)
    row.update(test_input=sha(encode(normalize([obj.view,brief])).encode()),unit=obj.catalog[obj.lost].get('currency'),
               budget=brief.get('budget'),scope=brief.get('budget_scope'),reported=brief.get('budget_unit'),
               excluded=obj.excluded,net=obj.net,safe_hold=obj.safe_hold)
    return row

def run(a):
    return {k:one(a,k) for k in (f'{case}/{f}/{r}' for case in KINDS for f in (0,1) for r in (0,1))}

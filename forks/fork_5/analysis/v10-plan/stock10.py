"""Independent stock, quote and quantity fixtures covering real entrypoint histories."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base10 import *
NAMES=('available_quantity','available_units','units_available')
LIMITS={'short':1,'zero':0,'equal':2,'larger':5,'string':'2','boolean':True,'none':None,'minus':-1}
QUOTES={
 'equal':{'stock':2},'raised':{'stock':8},'lowered':{'stock':3},'low':{'stock':1},'zero':{'stock':0},
 'wrong-price':{'stock':3,'price':9},'wrong-unit':{'stock':3,'currency':'EUR'},
 'title':{'stock':3,'title':'Replacement notebook'},'owner':{'stock':3,'category':'pads'},
 'other-id':{'stock':3,'sku':'NB-53'},'new-detail':{'stock':3,'attributes':{'finish':'satin'}},
 'stale':{'stock':3,'stale':True},'status':{'stock':3,'status':'not available'},
 'alias-conflict':{'stock':3,'available_quantity':1},'stopped':{'stock':3,'orderable':False},
 'true':{'stock':True},'fraction':{'stock':2.5},'cancel':{'stock':3},
 'duplicate-price':{'stock':3,'unit_price':9}}
LINES={'qty':{'qty':2},'same':{'qty':2,'available_quantity':2},'count':{'count':1,'available_units':3},
 'money':{'price':8,'unit_price':7,'available_units':3},'over':{'available_units':3,'available_quantity':1},
 'false':{'available_quantity':False},'only':{'available_quantity':2},
 'extra':{'available_units':2,'status':'not available'},'fee':{'available_quantity':3,'service_fee':2},
 'stock':{'stock':0,'available_quantity':2},'blank':{},'other':{'delivery_days':3},
 'too-many':{'available_quantity':9},'quantity-held':{'quantity_held':1,'available_quantity':4}}
class Receipt(stores.Store):
    def __init__(self,a,k):
        group,case=k.split('/')
        super().__init__(a,'unknown-stock')
        self.stock_test=group,case
    def env(self,body):
        action=body['action']['name']
        group,k=self.stock_test
        reply=super().env(body)
        data=reply.data['observation']
        if action=='insert':
            item=data['cart'][0]
            if group=='quote':item.update(stock=2 if k!='lowered' else 6)
            elif group=='line':
                if k=='only':del item['units']
                item.update(LINES[k])
                if k=='fee':data.pop('amount_due',None)
            else:item[group]=LIMITS[k]
        if group=='quote':
            if action=='current':data.update(deepcopy(QUOTES[k]))
            if action=='consult' and k=='cancel':data['reply']='No.'
        self.received[-1]=deepcopy(data)
        return reply
def entry(a,k):
    obj=Receipt(a,k)
    row=w.run(a,k,factory=lambda *args:obj)
    assert len(row['terminal'])==1 and len(row['contacts'])<=1 and row['steps']<=obj.view['max_steps'],(k,row)
    return dict(**row,cart=obj.actual)
def sweep(a):
    rows={}
    for group,items in [(g,LIMITS) for g in NAMES]+[('line',LINES),('quote',QUOTES)]:
        for i in items:
            k=group+'/'+i
            rows[k]=entry(a,k)
    return d.e.normalized(rows)

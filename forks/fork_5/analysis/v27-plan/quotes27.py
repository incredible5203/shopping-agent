"""Cart-level challenge with effective quotes and extra price-bearing columns."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core27 import *
import swap27
from swap27 import p

CASES='ordinary inversion sale rebate payable added service extra-label withheld implicit'.split()
def labels():return [f'{k}/{i}/{j}' for k in CASES for i in (0,1) for j in (0,1)]

class Changing(swap27.Shop):
    def __init__(self,a,label):
        k,category,reverse=label.split('/')
        super().__init__(a,'normal/'+category+'/'+reverse)
        self.test_quote=k
        self.net={i:r['price'] for i,r in self.catalog.items()}
        self.model={self.low:3,self.high:7}
        if k in ('sale','rebate','payable'):
            name={'sale':'sale_price','rebate':'price_after_discount','payable':'amount_due'}[k]
            self.catalog[self.high][name]=2
            self.net[self.high]=self.model[self.high]=2
            self.view['query']+=' Use the '+name.replace('_',' ')+' when shown.'
        if k in ('added','service'):
            name='handling_fee' if k=='added' else 'service_charge'
            self.catalog[self.low][name]=6
            self.net[self.low]=self.model[self.low]=9
            self.view['query']+=' Include the '+name.replace('_',' ')+' for each product.'
        if k in ('inversion','extra-label'):
            self.model={self.low:8,self.high:2}
            if k=='extra-label':self.catalog[self.high]['style']='smooth'
        if k in ('withheld','implicit'):
            self.catalog[self.low].pop('currency')
            self.view['query']+=' Only choose products with GBP stated.' if k=='withheld' else ' All unmarked prices are in GBP.'
        eligible=[i for i in (self.low,self.high) if k!='withheld' or 'currency' in self.catalog[i]]
        self.expected={min(eligible,key=self.net.get):1}
        self.open_inventory=deepcopy(self.groups)
    def route(self,path,body):
        out=super().route(path,body)
        if path!='/environment/call' and p.read10.d.stores.system(body).startswith(self.a.SWAP):
            items=[dict(id=i,price=amount) for i,amount in self.model.items()]
            if self.reverse:items.reverse()
            self.quotes[-1]=deepcopy(items)
            return p.read10.d.p.reply(dict(fits=items))
        return out
    def env(self,body):
        if body['action']['name'] in ('insert','cart_contents'):
            old={i:r['price'] for i,r in self.catalog.items()}
            try:
                for i,n in self.net.items():self.catalog[i]['price']=n
                return super().env(body)
            finally:
                for i,n in old.items():self.catalog[i]['price']=n
        return super().env(body)

def one(a,label):
    with patch.object(swap27,'Shop',Changing):
        return swap27.one(a,label)
def run(a):return {k:one(a,k) for k in labels()}

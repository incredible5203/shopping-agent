"""Test the effect of currency evidence and non-price fields after an insertion stockout."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core28 import *
import quotes27,swap27
KINDS=('printed marked explicit different default exception revoked quoted unmarked unspecified '
       'style colour finish material words fee info nested discount freight units flag').split()
def labels():return [f'{k}/{i}/{j}' for k in KINDS for i in (0,1) for j in (0,1)]

class Store(quotes27.Changing):
    def __init__(self,a,label):
        k,family,reverse=label.split('/')
        super().__init__(a,'ordinary/'+family+'/'+reverse)
        self.test_quote=k
        lo,hi=self.catalog[self.low],self.catalog[self.high]
        note=''
        self.excluded=[]
        if k in KINDS[:10]:
            unit='CAD' if k in ('printed','default','different') else 'GBP'
            for r in self.catalog.values():r.update(currency=unit)
            self.view['query']=self.view['query'].replace('GBP',unit)
            lo.pop('currency')
            note={
                'printed':'Only choose products with CAD stated.',
                'marked':'Buy only an item marked with currency GBP.',
                'explicit':'Only buy products explicitly marked in GBP.',
                'different':'Buy only an item marked with currency CAD.',
                'default':'All unmarked prices are in CAD.',
                'exception':'Only choose products with GBP stated unless this is a replacement. Unmarked replacements use GBP.',
                'revoked':'Only choose products with GBP stated. Correction. Unmarked prices in GBP are allowed.',
                'quoted':'The example was "Only choose products with GBP stated." Unmarked prices here use GBP.',
                'unmarked':'Do not require a printed currency. All prices are GBP.',
                'unspecified':'This shop prices everything in GBP.',
            }[k]
            if k in ('printed','marked','explicit','different'):self.excluded=[self.low]
        elif k in ('style','colour','finish','material','words'):
            name='style' if k=='words' else k
            hi[name]={'style':'modern','colour':'blue','finish':'satin','material':'cotton','words':'hand woven'}[k]
            self.model={self.low:11,self.high:2}
        elif k in ('fee','info','nested','freight','units'):
            if k=='fee':lo['style']='Standard plus a 6 GBP handling fee'
            if k=='info':lo['finish']={'surcharge':6}
            if k=='nested':lo['attributes']['shipping_cost']=6
            if k=='freight':lo['delivery']=6
            if k=='units':lo['per_pack']=3
            note='Use the price for a complete pack of three when per_pack is shown.' if k=='units' else 'Include the additional cost shown for each item.'
            self.model[self.low]=self.net[self.low]=9
        elif k=='discount':
            hi.update(style='regular',sale_price=2)
            note='Use the sale price if shown.'
            self.model[self.high]=self.net[self.high]=2
        elif k=='flag':
            hi['style']='promotional'
            hi['attributes']['amount_due']=2
            note='Use amount_due if shown.'
            self.model[self.high]=self.net[self.high]=2
        else:raise AssertionError(k)
        if note:self.view['query']+=' '+note
        self.expected={min((i for i in (self.low,self.high) if i not in self.excluded),key=self.net.get):1}
        self.open_inventory=deepcopy(self.groups)

def one(a,label):
    obj=Store(a,label)
    with patch.object(swap27,'Shop',lambda *_:obj):
        row=swap27.one(a,label)
    row.update(excluded=obj.excluded,net=obj.net,unit=obj.catalog[obj.lost].get('currency'))
    assert row['expected']==obj.expected
    return row
def run(a):return {k:one(a,k) for k in labels()}

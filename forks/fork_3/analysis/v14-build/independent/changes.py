"""Sellout and changed-product checks after insertion, before checkout."""
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from review import Market, review, HERE
from scenarios import Case, YES

def changes():
    for event in ('same','last','stock','mismatch','shade','quantity'):
        for pages in ('t p','p t'):
            for reply in ('',YES):
                name=event+'_'+pages[0]+str(int(bool(reply)))
                yield Case(name,pages,'buy' if event in ('same','last') else 'hold',reply=reply,auto_close=False)

class Changed(Market):
    def __init__(self,c):
        super().__init__(c)
        self.event=c.name.split('_')[0]
        self.tools[1]['function']['description']+=(' Zero stock means this product cannot be ordered. The returned product_id must equal the requested one.'
            ' A mismatching response is not a valid stock check for the current line.')
        self.tools[2]['function']['description']+=' Adding to the cart does not reserve anything. Backorders are prohibited.'
        self.view['query']+=' Do not buy sold-out items. Leave the request open if unavailable.'
        if self.event=='mismatch':
            self.view['query']+=' Only order if a read after adding to the cart confirms stock for that same product ID.'

    def invoke(self,p):
        name=p['action']['name']
        if name==self.roles['open'] and self.cart and self.event=='mismatch':
            key=p['action']['args']['product_id']
            self.rows[key]['product_id']='ZZ-9028'
        out=super().invoke(p)
        if name==self.roles['cart']:
            key=p['action']['args']['product_id']
            if self.event=='stock': self.rows[key]['stock']=0
            if self.event=='last': self.rows[key]['stock']=1
            if self.event=='shade': self.rows[key]['attributes']['color']='red'
            if self.event=='quantity' and self.cart:
                self.cart[key]=2
                out['observation']['cart'][0]['quantity']=2
        return out

if __name__=='__main__':
    data=review(Path(sys.argv[1]),sys.argv[2],changes(),Changed)
    (HERE/('changes-'+sys.argv[2][:12]+'.json')).write_text(json.dumps(data,separators=(',',':'))+'\n')

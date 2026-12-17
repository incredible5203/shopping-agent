"""Final bounded confirmation, fixed after receipt of 4e6e2dd5d153."""
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from successor import FreshShop, FreshPair, review, HERE
from scenarios import Case, YES, WAIT, CANCEL

def confirmation():
    for event in ('remaining','fewer','expired','cache'):
        for pages in ('pt','x p t'):
            yield Case(event+'_'+pages[0],pages,'buy' if event=='remaining' else 'hold',
                       count=3,reply=YES,steps=22,auto_close=False)
    for event in ('valid','excess','currency','partial'):
        yield Case(event+'_pair','pt','buy' if event=='valid' else 'hold',reply=YES,
                   steps=25,bill='same',auto_close=False)
    for label,reply,want in [('go',YES,'buy'),('declined','No.','hold'),('waiting',WAIT,'hold'),('cancel',CANCEL,'decline')]:
        yield Case('option_'+label,'xx p t',want,reply=reply,wrap=2,steps=21,filter_args=True)

class CheckStore(FreshShop):
    def __init__(self,c):
        super().__init__(c)
        if c.wrap:
            self.view['query']=self.request.replace('Please add gift wrapping.','Please include gift wrapping.')
        if c.count==3:
            self.tools[2]['function']['description']='Set the cart quantity. Zero removes the product. Cart placement does not reserve units. No backorders.'
    def invoke(self,p):
        if self.cart and self.c.count==3 and p['action']['name']==self.roles['open']:
            row=self.rows[p['action']['args']['product_id']]
            row['stock']=1 if self.event=='fewer' else 3
            if self.event=='expired': row['stale']=True
            if self.event=='cache': row['cached']=True
        return super().invoke(p)

class CheckPair(FreshPair):
    def quote(self):
        quote=super().quote()
        if self.asks:
            quote['request_id']='front-209'
            quote['result']['request_id']='desk-71'
            inner=quote['result']['current_cart']
            if self.event=='excess': inner['lines'][0]['quantity']=3
            if self.event=='currency': inner['currency']='CAD'
            if self.event=='partial': quote['partial']=True
        return quote

def store(c):
    return CheckPair(c) if c.bill else CheckStore(c)

if __name__=='__main__':
    data=review(Path(sys.argv[1]),sys.argv[2],confirmation(),store)
    (HERE/('locked-'+sys.argv[2][:12]+'.json')).write_text(json.dumps(data,separators=(',',':'))+'\n')

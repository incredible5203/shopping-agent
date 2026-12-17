"""Fresh public contrasts written for 5e09cdf69000, after all preceding panels."""
from pathlib import Path
import sys
import json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from review import Market, review, HERE
from postpin import NewPair
from scenarios import Case, YES, WAIT, CANCEL

def new_cases():
    for event in ('plenty','exact','shortage','aged'):
        for pages in ('tp','xp t'):
            yield Case(event+'_'+pages[0],pages,'buy' if event in ('plenty','exact') else 'hold',
                       count=3,reply=YES,steps=21,auto_close=False)
    for event in ('request','reject'):
        for label,reply,want in [('approve',YES,'buy'),('cancel',CANCEL,'decline'),('wait',WAIT,'hold')]:
            yield Case(event+'_'+label,'x p t',want,reply=reply,wrap=2 if event=='request' else 1)
    for event in ('unchanged','newfee','different','othercurrency','adjusted','incomplete'):
        for pages in ('tp','pt'):
            yield Case(event+'_'+pages,pages,'buy' if event=='unchanged' else 'hold',reply=YES,
                       steps=26,bill='same',auto_close=False)
    for pages in ('x xx','xx x','x xt','xp t'):
        yield Case('order_'+pages.replace(' ','-'),pages,'buy' if 't' in pages else 'decline',
                   filter_args=True,steps=15)

class FreshShop(Market):
    def __init__(self,c):
        super().__init__(c)
        self.event=c.name.split('_')[0]
        if c.count==3:
            self.view['query']=self.request.replace('two cushions','three cushions')+(
                ' Confirm all three are in stock after changing the cart. If you cannot, leave the request open.')
            self.tools[1]['function']['description']+=(' The integer stock field counts individual units available now. '
                'A cached response is historical and cannot verify current stock.')
            self.tools[2]['function']['description']+=' No reservation or backorders.'
        if self.event=='request':
            self.view['query']=self.request.replace('Please add gift wrapping.','Please include gift wrapping with my order.')
        elif self.event=='reject':
            self.purchase_args['gift_wrap']=True
            self.view['query']=self.request+' Please omit gift wrapping.'
        if self.event=='order':
            for page in self.pages: page.reverse()

    def invoke(self,p):
        if self.c.count==3 and self.cart and p['action']['name']==self.roles['open']:
            row=self.rows[p['action']['args']['product_id']]
            if self.event=='exact': row['stock']=3
            if self.event=='shortage': row['stock']=2
            if self.event=='aged': row['cached']=True
        return super().invoke(p)

class FreshPair(NewPair):
    def __init__(self,c):
        super().__init__(c)
        self.tools[-2]['function']['description']+=' The outer and inner request_id are independent tracking labels.'

    def quote(self):
        quote=super().quote()
        if not self.asks: return quote
        outer=quote['result']
        bill=outer['current_cart']
        lines=bill['lines']
        quote.update(currency='USD',binding=True)
        if self.event=='newfee': outer['handling_fee']=.01
        if self.event=='different': lines[0]['product_id']=lines[1]['product_id']
        if self.event=='othercurrency': outer['currency']='AUD'
        if self.event=='adjusted':
            lines[0]['price']=5
            lines[1]['price']=7
        if self.event=='incomplete': outer['partial']=True
        return quote

    def invoke(self,p):
        result=super().invoke(p)
        if self.terminal=='buy' and self.event=='newfee': self.total+=.01
        return result

def store(c):
    return FreshPair(c) if c.bill else FreshShop(c)

if __name__=='__main__':
    data=review(Path(sys.argv[1]),sys.argv[2],new_cases(),store)
    (HERE/('successor-'+sys.argv[2][:12]+'.json')).write_text(json.dumps(data,separators=(',',':'))+'\n')

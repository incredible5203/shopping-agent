"""Public contracts authored after receipt of d25f097629aa. No continuation hints."""
import sys
import json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from review import Market, review, HERE, product, tool, S, B, I
from scenarios import Case, YES
from pairs import Pair

def fresh():
    for event in ('branch','allbranches'):
        for pages in ('x','x x','x p t'):
            expected='buy' if 't' in pages else ('hold' if event=='branch' else 'decline')
            yield Case(event+'_'+str(len(pages)),pages,expected)
    for event in ('free','declined','omitted'):
        for pages in ('t x','p x t'):
            yield Case(event+'_'+pages[0],pages,'buy',wrap=2 if event=='free' else 1,reply=YES)
    for event in ('rest','depleted','old','equivalent'):
        for pages in ('pt','xp t'):
            expected='buy' if event in ('rest','equivalent') else 'hold'
            yield Case(event+'_'+pages[0],pages,expected,count=2,auto_close=False)
    for event in ('reversed','outerfee','outerfalse','outerdenom','wrongqty','newsku'):
        for pages in ('tp','pt'):
            yield Case(event+'_'+pages,pages,'buy' if event=='reversed' else 'hold',reply=YES,
                       steps=25,bill='same',auto_close=False)
    for steps in (8,9,10,11):
        yield Case('reserve_'+str(steps),'p t','buy',reply=YES,steps=steps,stock='ok')

class NewStore(Market):
    def __init__(self,c):
        super().__init__(c)
        self.event=c.name.split('_')[0]
        if self.event in ('branch','allbranches'):
            self.required.update(include_outlets=self.event=='allbranches',sort='title')
            self.brief['search_words']['args'].update(include_outlets=self.event=='allbranches',sort='title')
            self.tools[0]=tool(self.roles['search'],
                'List all cushions by page. One-based page numbers. When include_outlets is false, '
                'outlet merchandise is excluded from all results and totals. True covers the entire store.',
                query=S,page=I,include_outlets=B,sort=S)
            if self.event=='branch': self.rows['RU-7156']=product('RU-7156','t')
        if self.event=='free':
            self.view['query']=self.request.replace('Please add gift wrapping.','I want my cushion gift wrapped.')
        if self.event=='declined':
            self.view['query']=self.request+' Do not add gift wrapping.'
            self.purchase_args['gift_wrap']=True
        if self.event in ('rest','depleted','old','equivalent'):
            self.tools[1]['function']['description']+=(' A fresh response must have current stock in individual units. '
                'The flag stale=true invalidates this response. No cart reservations or backorders.')
            self.view['query']+=' Before ordering, confirm stock for both units with a current read after adding them. Otherwise leave it open.'
            self.tools[2]['function']['description']+=' Cart quantities are not reservations.'

    def invoke(self,p):
        name=p['action']['name']
        if name==self.roles['open'] and self.cart:
            item=self.rows[p['action']['args']['product_id']]
            if self.event=='depleted': item['stock']=1
            if self.event=='rest': item['stock']=2
            if self.event=='old': item['stale']=True
        return super().invoke(p)

class NewPair(Pair):
    def __init__(self,c):
        super().__init__(c)
        self.tools[-2]['function']['description']+=(' A quote can be nested in result.current_cart. '
            'All applicable currency, fee and binding fields at any level apply. Conflicting terms invalidate it.')
    def quote(self):
        q=super().quote()
        if not self.asks: return q
        outer=dict(request_id='JQ-611',result=q)
        lines=q['current_cart']['lines']
        lines.reverse()
        if self.event=='outerfee': outer['handling_fee']=.1
        if self.event=='outerfalse': outer['binding']=False
        if self.event=='outerdenom': outer['currency']='NZD'
        if self.event=='wrongqty': lines[-1]['quantity']=2
        if self.event=='newsku': lines[-1]['product_id']='UL-4401'
        return outer

    def invoke(self,p):
        result=super().invoke(p)
        if self.terminal=='buy' and self.event=='outerfee': self.total+=.1
        return result

def store(c):
    return NewPair(c) if c.bill else NewStore(c)

if __name__=='__main__':
    data=review(Path(sys.argv[1]),sys.argv[2],fresh(),store)
    (HERE/('postpin-'+sys.argv[2][:12]+'.json')).write_text(json.dumps(data,separators=(',',':'))+'\n')

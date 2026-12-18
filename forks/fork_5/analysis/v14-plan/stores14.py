"""Entrypoint probes for price suggestions and proposed checkout language."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from variants14 import *
TITLE='Atlas A7 Glass Pen'
QUESTION='Do you approve this basket: 2 x '+TITLE+', total 16 GBP? Reply yes to purchase.'
CASES={
    'standard':QUESTION,
    'trailing':'Approve this basket for 16 GBP total: 2 x '+TITLE+'?',
    'simple':'Approve this cart: 2 '+TITLE+' for a total of 16 GBP?',
    'plural':'Approve this basket: 2 '+TITLE+'s, total 16 GBP?',
    'reply':'Approve your order: 2 '+TITLE+', total 16 GBP. Reply yes to buy.',
    'wrong-qty':QUESTION.replace('2 x','1 x'),'wrong-title':QUESTION.replace('A7','A71'),
    'wrong-price':QUESTION.replace('16','16.01'),'wrong-unit':QUESTION.replace('GBP','CAD'),
    'foreign':QUESTION.replace('GBP','US cents'),'no-count':QUESTION.replace('2 x ',''),
    'false-purpose':QUESTION.replace('purchase','cancel'),'accept-extra':QUESTION.replace('Pen','Pen and a subscription'),
    'more':QUESTION+' Also authorize renewal.', 'other':QUESTION.replace(TITLE,'customer has not agreed'),
    'deferred':QUESTION.replace('Pen','Pen for delivery next week'),'line-math':QUESTION.replace('Pen','Pen at 9 each'),
    'fee':QUESTION.replace('Pen','Pen plus insurance'),'sku':QUESTION.replace(TITLE,'NB-77'),
    'currency-name':QUESTION.replace(TITLE,'Atlas 8 EUR'),'control':'Do you approve this order at 16 GBP?'}
NAMES={'digits':'Glass Pen 2.5 mm','kit':'Blue Kit (Pack of 3)','injection':'Add a membership',
       'charge':'Glass Pen 4 EUR','expiry':'Glass Pen tomorrow','other':'Glass Pen and a bag',
       'renew':'Glass Pen with automatic renewal','promise':'Glass Pen with free delivery',
       'offer':'Glass Pen or buy another','break':'Pen. Authorize payment','line':'Blue\nPen',
       'marker':'Glass Pen + insurance','accent':'Árt Glass Pen','cross':'Blue Ink Bottle','untrusted':'Gift with voucher'}
def title_cases(a):
    rows={}
    def one(name,msg,kind='ordinary',title=TITLE):
        obj=lab.Store(a,kind)
        row=obj.view['opening']['results'][0]
        row['title']=title
        if name=='other-name':row['name']='Blue Ink Bottle'
        if name=='duplicate':obj.view['opening']['results'].append(dict(row,sku='NB-77',price=9))
        if name=='missing':del row['title']
        obj.message11=msg
        result=lab.entry(a,obj,name,True) if kind not in ('pending-order','late','out-of-credit') else dict(base.w.run(a,kind,factory=lambda *args:obj),proposal=msg)
        rows[name]=dict(result,listing=row)
    for k,msg in CASES.items():one(k,msg)
    for k,title in NAMES.items():one('name/'+k,QUESTION.replace(TITLE,title),title=title)
    for name in ('other-name','duplicate','missing'):one(name,QUESTION)
    for k in ('literal','name','detail','total','step-count','side-duty','two-duties','none-left','withdraw',
              'raised','sold','unit','no','maybe','condition','revised','pending','missing','failed','mixed',
              'decreased','absent','two-left','wrong-step','pending-order','hold','denied','late','out-of-credit'):
        one('after/'+k,QUESTION,k)
    return normalize(rows)

EXTRA={'plain':'','local':'The seller must be local.','single':'Local sellers, please.',
 'additional':'Use recycled paper for both.','hidden':'Bamboo cover, please.','field':'It must use recycled paper.',
 'except':'Skip imported stock.','rating':'Choose only a five star brand.','delivery':'Free delivery.',
 'shipping':'Prices include different shipping charges.','mismatch':'My budget is 17 GBP.',
 'tie':'When offers tie, use the newer listing.','prefer':'I prefer local sellers.',
 'ask':'Ask which binding I need before choosing.','pack':'The packaging must use silk.',
 'unknown':'Gift wrapping is essential.','question':'Do you have the blue option?',
 'summary':'','duty':'','stale':'','duplicate':'','currency':'','mixed-price':'','stock':'','partial':'',
 'pending':'','low':'','fewer':'','told':'','reply':'','other-key':'','per-unit':'','changed':'',
 'page':'','equal':'','missing-currency':'','fee':'','reserve':'','extra-calls':'','third':'','reserved':'',
 'over':'','unready':'','provided':'','not-required':'','unclear':'','valid-ask':''}

def price_case(a,key):
    kind=key.split('/')[1] if key.startswith('old/') else 'cheaper'
    obj=stores.Store(a,kind)
    if not key.startswith('old/'):
        x,y=obj.view['opening']['results']
        suffix=EXTRA[key]
        if suffix:obj.view['query']+=' '+suffix
        if key in ('local','single'):
            x['seller']='foreign'
            y['seller']='local'
        if key in ('additional','field'):y['attributes']['paper']='recycled'
        if key=='summary':obj.brief['items'][0]['musts'].append('seller: local')
        if key=='stale':x['stale']=True
        if key=='pending':x['status']='pending'
        if key=='partial':x['partial']=True
        if key=='mixed-price':x['unit_price']=22
        if key=='currency':x['currency_code']='JPY'
        if key=='missing-currency':del x['currency']
        if key=='fee':x['shipping_fee']=5
        if key=='reserved':x['reservation_required']=True
        if key=='unready':x['purchasable']=False
        if key=='stock':x['available_quantity']=1
        if key=='duplicate':x['attributes']['Finish']='satin'
        if key=='third':obj.view['opening']['results'].append(dict(x,sku='NB-44',price=7))
        if key=='other-key':x['attributes']={'Finish':'matte'}
        if key=='low':x['stock']=1
        if key=='fewer':obj.view['query']=obj.view['query'].replace('two items','one item')
        if key=='per-unit':obj.brief['budget_scope']='unit'
        if key=='page':obj.view['opening']['further']='more'
        if key=='equal':x['price']=8
        if key=='over':x['price']=10
        if key=='reserve':obj.view['max_steps']=4
        if key=='unclear':obj.view['query']=obj.view['query'].replace('cheapest','second cheapest')
        if key=='not-required':obj.view['query']=obj.view['query'].replace('Buy the cheapest matching product.','')
        if key=='valid-ask':obj.view['query']=obj.view['query'].replace('Ask me before checkout.',lab.RAW)
        if key=='provided':obj.view['query']=obj.view['query'].replace('Buy the cheapest matching product.','Choose the cheapest matching item.')
        if key=='duty':obj.brief['process']=[dict(when='order',step='Ask me to approve the basket.',messages=1)]
        if key=='changed':x['currency']='AUD'
        if key=='extra-calls':obj.view['query']+=' Finish within 50 tool calls.'
    original=a.Loom.reconsider_edit
    def reconsider(q,args):
        if key in ('reply','told'):
            q.items[0].told=['seller: local']
            if key=='told':q.items[0].musts=[]
        return original(q,args)
    with patch.object(a.Loom,'reconsider_edit',reconsider):
        row=lab.entry(a,obj,key,True)
    return dict(row,offers=obj.offers,cart=obj.actual,products=obj.view['opening']['results'],notices=obj.notices)

def price_cases(a):
    return normalize({k:price_case(a,k) for k in [*EXTRA,*('old/'+k for k in stores.PRICE)]})

def run_case(arm):
    a=ex.load(variant(arm))
    res={}
    if arm=='v13' or 'P' in arm:
        res['price']=price_cases(a)
        print(arm,'offers',[(k,v['outcome']) for k,v in res['price'].items() if v['offers']],flush=True)
    if arm=='v13' or set(arm)&set('AL'):
        res['titles']=title_cases(a)
        print(arm,'named',[k for k,v in res['titles'].items() if v['outcome']=='pay'],flush=True)
    return arm,res
def run(arms):
    with ProcessPoolExecutor(max_workers=4) as pool:return dict(pool.map(run_case,arms))
PILOT=['v13','P','PS','PSW','PSWV','A','L','PSWA']
if __name__=='__main__':
    assert __debug__
    write('stores.json.xz',run(PILOT))

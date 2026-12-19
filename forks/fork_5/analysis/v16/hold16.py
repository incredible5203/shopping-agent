"""First-run interfaces for the fixed build, with separate permission and availability checks."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build16 as b
from core16 import orders15,ex,base,stores,patch,normalize
import study16

def purchase(a,tag):
    reply,x,y,parsed,target=('Satin violet.','violet','satin violet','satin violet',[2])
    brand='Atelier Thirty'
    if tag in ('bare','singleton'):
        reply,x,y,parsed,target='Lilac','lilac','coral','lilac',[1]
    if tag in ('reverse','negative','list','correction','exact','alternate'):
        brand='J'
        reply,x,y,parsed,target={
            'negative':('Please avoid lilac!','lilac','lilac','lilac',[]),
            'reverse':('No satin violet.','coral','satin violet','satin violet',[1]),
            'list':('Avoid coral or violet.','coral','violet','avoid coral or violet',[]),
            'correction':('No, coral.','coral','violet','coral',[1]),
            'exact':('Satin violet.','violet','satin violet','satin violet',[2]),
            'alternate':('Coral or violet.','coral','violet','coral or violet',[1,2])
        }[tag]
    def change(rows):
        if tag=='shelf':rows[1]['aisle_name']='Wallets'
        if tag=='stock':rows[1]['stock_ok']=False
        if tag=='budget':rows[1]['price']=27
        if tag=='rank':rows[0]['facts']['finish']='satin violet'
    if tag=='rank':target=[1]
    if tag in ('budget','stock','shelf','deny'):target=[]
    key='deny' if tag=='deny' else 'held'
    respond=orders15.h.Shop.respond
    def envelope(shop,body):
        r=respond(shop,body)
        if body['action']['name']=='contact_customer' and shop.messages==1 and tag=='bare':
            r['observation']=reply
        return r
    with patch.object(orders15.h.Shop,'respond',envelope),patch.dict(orders15.CASES,{key:(reply,x,y,target)}):
        return study16.episode(a,key,True,brand,'full',parsed,change=change)

def edit(a,tag):
    obj=stores.Store(a,'other-property')
    first,last=obj.view['opening']['results']
    first['attributes']['finish']='matte'
    last['attributes']['finish']='satin'
    first['attributes']['origin']='west' if tag!='match' else 'EAST'
    last['attributes']['origin']='east'
    original=a.Loom.reconsider_edit
    def inject(q,args):
        q.items[0].musts=[]
        q.items[0].told=['origin: east']
        if tag=='withdrawn':q.items[0].dropped=['origin: east']
        return original(q,args)
    with patch.object(a.Loom,'reconsider_edit',inject):
        r=base.w.run(a,tag,factory=lambda *args:obj)
    assert len(r['terminal'])==1 and r['paid']+r['unknown']<=48855
    return dict(actions=r['actions'],ending=r['outcome'],offers=obj.offers,correct=(r['outcome']=='pay')==(tag!='conflict'))

def run(code):
    a=ex.load(code)
    items={k:purchase(a,k) for k in ('bare','singleton','rank','stock','shelf','deny','budget','reverse','negative',
                                    'list','correction','exact','alternate','recover')}
    return normalize(dict(purchase=items,edit={k:edit(a,k) for k in ('conflict','match','withdrawn')}))

def check(code):
    groups={'v15':run(b.plan.SOURCE.decode()),'v16':run(code)}
    scores={}
    for arm,data in groups.items():
        scores[arm]={k:sum(r['correct'] for r in rows.values()) for k,rows in data.items()}
    for k,rows in groups['v16'].items():
        for label,r in rows.items():
            assert not groups['v15'][k][label]['correct'] or r['correct'],(k,label)
            if k=='purchase':assert not r['actual'] or r['correct'],label
    assert all(r['correct'] for r in groups['v16']['edit'].values())
    return dict(scores=scores,results=groups)

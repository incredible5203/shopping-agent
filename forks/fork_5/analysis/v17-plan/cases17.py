"""Independent reply, envelope and inventory controls using the purchase driver."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core17 import *

def episode(code,name,case,brand='Q',duty=True,mode='value',read='full',change=None):
    a=code
    raw,x,y,parsed,eligible=case
    evidence={}
    respond=orders15.h.Shop.respond
    def transport(shop,body):
        r=respond(shop,body)
        if body['action']['name']=='contact_customer' and shop.messages==1:
            if mode=='bare':obj=raw
            elif mode=='multiple':obj=dict(value=raw,status='unavailable')
            elif mode=='nested':obj=dict(result=dict(answer=raw))
            else:obj={mode:raw}
            r['observation']=obj
            evidence['observation']=obj
        return r
    init=orders15.p.setup
    def setup(agent,c):
        q=init(agent,c)
        original=q.stated_fit
        def select(n,*args,**kwargs):
            result=original(n,*args,**kwargs)
            evidence.setdefault('selection',[]).append(dict(question=q.first_choice,kept=q.needs_now(),result=result,
                field=q.category_key(),list=q.named_ids(n),stock={k:q.buyable(k) for k in q.rows},
                costs={k:q.price_of(k) for k in q.rows}))
            return result
        q.stated_fit=select
        return q
    def mutate(rows):
        if change=='stock':rows[1]['stock_ok']=False
        if change=='expensive':rows[1]['price']=21
        if change=='shelf':rows[1]['aisle_name']='Cases'
        if change=='conflict':rows[1]['department']='Cases'
        if change=='alias':
            for row in rows:row['product_category']=row.pop('aisle_name')
        if change=='cheap':rows[1]['price']=4
        if change=='mixed':rows[1]['facts']['Finish']='ambiguous'
        if change=='other':
            for row in rows:row['facts']['pattern']=row['facts'].pop('finish')
        if change=='single':
            for row in rows:row['facts'].pop('weight')
    key='deny' if name=='denied' else 'test'
    with patch.object(orders15.h.Shop,'respond',transport),patch.object(orders15.p,'setup',setup),patch.dict(
            orders15.CASES,{key:(raw,x,y,eligible)}):
        r=study16.episode(a,key,duty,brand,read,parsed,change=mutate)
    r['evidence']=evidence
    return r

def modifiers(a):
    rows={}
    cases={
      'shade':('Dark amber.','amber','dark amber','amber',[2]),
      'first':('Deep maroon.','deep maroon','maroon','maroon',[1]),
      'suffix':('Steel blue.','steel','steel blue','steel',[2]),
      'size':('XL matte.','matte','XL matte','matte',[2]),
      'absent':('Dark amber.','amber','white','amber',[]),
      'negative':('No amber.','amber','amber','amber',[]),
      'polite':('Amber please.','amber','pink','amber',[1]),
      'lead':('Please amber.','amber','pink','amber',[1]),
      'exact':('Exactly amber.','amber','pink','amber',[1]),
      'loose':('Amber only.','amber','pink','amber',[1]),
      'alternatives':('Amber or pink.','amber','pink','amber or pink',[1,2]),
      'confirmed':('Dark amber.','amber','dark amber','dark amber',[2]),
      'reversed':('Smoked oak.','oak smoked','smoked oak','smoked oak',[2]),
      'mixture':('Only dark amber.','dark amber / blue','dark amber','dark amber',[2]),
      'code':('Model 50.','model','Model 50','model',[2]),
      'repeated':('Light green.','green','light green','green',[2]),
      'retracted':('No, amber.','amber','pink','amber',[1]),
      'other':('No amber, only grey.','amber','grey','amber',[2])}
    for brand,duty in itertools.product(('Q','International'),(True,False)):
        for name,case in cases.items():
            rows[f'{brand}/{int(duty)}/{name}']=episode(a,name,case,brand,duty)
    return rows

def envelopes(a):
    rows={}
    for mode in ('bare','value','answer','reply','status','error','reason','multiple','nested'):
        valid=mode in ('bare','value','answer','reply')
        for where in ('first','late','absent'):
            x,y={'first':('lilac','coral'),'late':('coral','lilac'),'absent':('coral','green')}[where]
            target=[1 if where=='first' else 2] if valid and where!='absent' else []
            rows[mode+'/'+where]=episode(a,where,('Lilac',x,y,'lilac',target),'International',mode=mode)
    for token in ('unknown','denied','failed','error','none','ok','yes','no','any','cancel','unavailable','success'):
        rows['status-text/'+token]=episode(a,token,(token,token,'violet',token,[]),'International')
    return rows

def alternatives(a):
    cases={
      'explicit':('No amber, only grey.','amber','grey','amber',[2]),
      'in-order':('No amber, only grey.','grey','amber','amber',[1]),
      'parsed':('No amber, only grey.','amber','grey','no amber, only grey',[2]),
      'positive':('No amber, only grey.','amber','grey','grey',[2]),
      'negative':('No amber.','amber','grey','no amber',[2]),
      'omitted':('No amber.','amber','grey','amber',[2]),
      'mixed':('No amber.','amber','grey and amber','no amber',[]),
      'part':('No amber.','amber','amber-grey','no amber',[]),
      'compound':('No amber, only grey.','amber','dark grey','amber',[]),
      'wrong':('No amber, only grey.','amber','coral','amber',[]),
      'both':('No amber or grey.','amber','grey','amber',[]),
      'avoid':('Avoid amber or grey.','amber','grey','avoid amber or grey',[]),
      'zero':('No amber, only grey.','amber','unknown','amber',[]),
      'conflict':('No amber, only amber.','amber','grey','amber',[])}
    return {f'{brand}/{name}':episode(a,name,case,brand) for name,case in cases.items() for brand in ('Q','International')}

def barriers(a):
    rows={}
    for lane,(text,parsed,x,y) in {'word':('Violet','violet','red','violet'),
               'shade':('Dark amber.','amber','amber','dark amber'),
               'corrected':('No red, only violet.','red','red','violet')}.items():
        for change in ('stock','expensive','shelf','conflict','alias','cheap','denied','missing-read','other'):
            for brand in ('Q','International'):
                eligible=[2] if change in ('alias','cheap') else []
                rows[f'{lane}/{change}/{brand}']=episode(a,change,(text,x,y,parsed,eligible),brand,
                     read=False if change=='missing-read' else 'full',change=change)
    return rows

def run(code):
    a=ex.load(code)
    return normalize({f.__name__:f(a) for f in (modifiers,envelopes,alternatives,barriers)})

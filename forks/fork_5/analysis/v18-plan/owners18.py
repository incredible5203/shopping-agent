"""Cross item evidence with suggestion-following and a directly proposed cart."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core18 import *

TARGETS={
    'match':True,'folded':True,'duplicate':True,'other':True,'withdrawn':True,
    'conflict':False,'compound':False,'missing':False,'untyped':False,'nested':False,'mixed':False,
    'allowed-multiple':True,'prohibited':False,'excluded-other':True,'second-word':False,
    'two-word-match':True,'initial':False,'no-term':True,'empty':False,'whitespace':True,
    'unknown':False,'unavailable':False,'shortage':False}

def run_case(a,field,tag,independent):
    store=stores.Store(a,'other-property')
    first,last=store.view['opening']['results']
    first['attributes']['finish']='matte'
    last['attributes']['finish']='satin'
    first[field]='inland'
    last[field]='coastal'
    desired='coastal'
    if tag in ('match','duplicate','unavailable','shortage'):first[field]='coastal'
    if tag=='folded':first[field]='COASTAL'
    if tag=='whitespace':first[field]='  coastal '
    if tag=='duplicate':first['attributes'][field]='coastal'
    if tag=='compound':first[field]='inland outlet'
    if tag=='empty':first[field]=''
    if tag=='untyped':first[field]=None
    if tag=='unknown':first[field]='unknown'
    if tag=='other':desired='inland'
    if tag=='missing':del first[field]
    if tag=='nested':first['attributes'][field]=first.pop(field)
    if tag=='mixed':first['attributes'][field]='coastal'
    if tag=='allowed-multiple':desired='coastal or inland'
    if tag=='prohibited':desired='not inland'
    if tag=='excluded-other':desired='not coastal'
    if tag in ('two-word-match','second-word'):
        desired='north coast'
        first[field]=desired if tag=='two-word-match' else 'north island'
    if tag in ('unavailable','shortage'):first['stock']=0 if tag=='unavailable' else 1
    if independent:store.proposed=first['sku']
    original=a.Loom.reconsider_edit
    basket=a.Loom.basket_issue
    evidence=[]
    def inject(q,args):
        q.items[0].told=[] if tag=='no-term' else [field+': '+desired]
        if tag!='initial':q.items[0].musts=[]
        if tag=='withdrawn':q.items[0].dropped=q.items[0].told.copy()
        result=original(q,args)
        evidence.append(dict(at='advice',choice=args,response=result,active=q.needs_now(),terms=list(q.field_terms.items())))
        return result
    def validate(q,view):
        result=basket(q,view)
        evidence.append(dict(at='cart',bag=list(view[0]),issue=result,active=q.needs_now()))
        return result
    with patch.object(a.Loom,'reconsider_edit',inject),patch.object(a.Loom,'basket_issue',validate):
        r=base.w.run(a,tag,factory=lambda *args:store)
    assert len(r['terminal'])==1 and r['paid']+r['unknown']<=48855
    assert len(r['contacts'])<=1 and r['steps']<=store.view['max_steps']
    paid=r['outcome']=='pay'
    expected={first['sku']:2} if TARGETS[tag] else {}
    if paid:
        assert store.actual=={first['sku']:2} and len(r['contacts'])==1
    return dict(correct=(store.actual if paid else {})==expected,actual=store.actual if paid else {},expected=expected,
                offer=store.offers,cart=store.actual,evidence=evidence,proposed=first,requests=r['models'],
                **{k:r[k] for k in ('outcome','steps','contacts','actions','paid','unknown','terminal')})
def run(code):
    a=ex.load(code)
    return normalize({lane:{field+'/'+tag:run_case(a,field,tag,lane=='direct')
                              for field in ('seller','origin') for tag in TARGETS}
                      for lane in ('advice','direct')})

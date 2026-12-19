"""Late owner evidence and shopper withdrawal at an actual entrypoint."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core19 import *

def one(a,field,tag,direct):
    obj=stores.Store(a,'other-property')
    left,right=obj.view['opening']['results']
    left['attributes']['finish']='matte'
    right['attributes']['finish']='satin'
    left[field]='river'
    right[field]='ridge'
    if tag in ('absent','dropped-absent','missing-other'):
        del left[field],right[field]
    if tag=='missing':del left[field]
    if tag in ('ok','short','unavailable','nested-ok','ambiguous'):left[field]='ridge'
    if tag=='nested-ok':left['attributes'][field]=left.pop(field)
    if tag=='ambiguous':left['attributes'][field]='valley'
    if tag=='compound':left[field]='river side'
    if tag=='excluded':left[field]='unknown'
    if tag in ('short','unavailable'):left['stock']=1 if tag=='short' else 0
    if direct:obj.proposed=left['sku']
    if tag=='cleanup':obj.view['query']+=' If you cannot buy, remove any lines you added before leaving.'
    if tag=='missing-other':field='weight'
    term=field+': '+('not valley' if tag in ('allowed','excluded') else 'ridge')
    original=a.Loom.reconsider_edit
    basket=a.Loom.basket_issue
    evidence=[]
    def inject(q,args):
        item=q.items[0]
        if tag!='initial':item.musts=[]
        item.told=[term] if tag!='no-term' else []
        if tag in ('withdrawn','dropped-absent'):item.dropped=[term]
        note=original(q,args)
        evidence.append(dict(at='advice',response=note,active=q.needs_now(),args=args))
        return note
    def validate(q,view):
        result=basket(q,view)
        evidence.append(dict(at='basket',issue=result,active=q.needs_now(),cart=list(view[0])))
        return result
    with patch.object(a.Loom,'reconsider_edit',inject),patch.object(a.Loom,'basket_issue',validate):
        r=base.w.run(a,tag,factory=lambda *args:obj)
    assert len(r['terminal'])==1 and r['steps']<=obj.view['max_steps']
    assert len(r['contacts'])<=1 and r['paid']+r['unknown']<=48855
    paid=r['outcome']=='pay'
    expected={left['sku']:2} if tag in ('ok','withdrawn','dropped-absent','no-term','nested-ok','allowed') else {}
    if paid:assert len(r['contacts'])==1 and obj.actual=={left['sku']:2}
    return dict(correct=(obj.actual if paid else {})==expected,actual=obj.actual if paid else {},expected=expected,
                cart=obj.actual,offer=obj.offers,requests=r['models'],evidence=evidence,
                cleanup=tag=='cleanup' and bool(obj.actual) and not paid,
                **{k:r[k] for k in ('outcome','terminal','steps','actions','contacts','paid','unknown')})

TAGS='ok conflict compound ambiguous missing absent withdrawn dropped-absent initial no-term nested-ok short unavailable allowed excluded cleanup'.split()
def run(code):
    a=ex.load(code)
    return normalize({name:{f+'/'+tag:one(a,f,tag,flag) for f in ('seller','origin') for tag in TAGS}
                      for name,flag in (('advice',False),('direct',True))})

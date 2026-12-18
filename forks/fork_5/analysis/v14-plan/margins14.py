"""Measure both enabling changes under the last offer guard. Challenge ranking on a third offer."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from settle14 import *
ARMS=['PSQEG','PSQIEG','PSQDEG']
def marginal():
    with patch.object(price14,'variant',guarded):return price14.run({'price':ARMS},workers=3)
def one(a,k):
    obj=stores.Store(a,'cheaper')
    obj.view['tools']=[t for t in obj.view['tools'] if t['function']['name']!='current']
    x,y=obj.view['opening']['results']
    if k=='spaced':x['title']='Notebook plus 4 EUR'
    if k=='reversed':x['title']='Notebook GBP 4 extra'
    if k=='ambiguous':x['title']='Notebook with insurance'
    if k=='advert':x['about_text']='An extra 4 GBP will be applied.'
    if k=='facts':x['attributes']['shipping_fee']=4
    if k=='mixed':x['attributes']['available_quantity']=1
    if k=='two-labels':x['attributes']['finish']='satin'
    if k.startswith('third/'):
        z=dict(x,sku='NB-99',price=5)
        if k=='third/title':z['title']='Notebook PRO204'
        if k=='third/unknown':z['warranty_period']='2 years'
        if k=='third/lower':z['price']=6
        if k=='third/sold':z['stock']=0
        if k=='third/more':z['price']=10
        obj.view['opening']['results'].append(z)
    r=base.w.run(a,k,factory=lambda *args:obj)
    assert len(r['terminal'])==1 and len(r['contacts'])<=1 and r['paid']+r['unknown']<=48855
    return dict(r,offers=obj.offers,cart=obj.actual,products=obj.view['opening']['results'])
def ranks():
    data={}
    for arm in ['v13',CANDIDATE]:
        a=ex.load(guarded(arm))
        data[arm]={k:one(a,k) for k in ('spaced','reversed','ambiguous','advert','facts','mixed','two-labels',
                                         'third/title','third/unknown','third/lower','third/sold','third/more')}
        print(arm,[(k,v['offers'],v['outcome']) for k,v in data[arm].items()],flush=True)
    return normalize(data)
def run():
    return dict(controls=ranks(),effects=marginal())
if __name__=='__main__':
    assert __debug__
    write('margins.json.xz',run())

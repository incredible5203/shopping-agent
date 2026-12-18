"""Last crossed controls with mixed key order, unit disagreement and settlement boundaries."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from checks13 import *
from variants13 import FINAL, STRICT, PREFINAL
ARMS=['v12','V','UVC','LJ','LJNMRB',INTERMEDIATE,STRICT,FINAL]

BUDGET={
 'bad-credits':('store tokens','shop points','shop points'),
 'bad-minor':('CA cents','US cents','US cents'),
 'bad-code':('GBP','EUR','EUR'),
 'bad-major':('US dollars','US cents','US cents'),
 'good-code':('CHF','CHF','CHF'),
 'good-minor':('AU cents','AU cents','AU cents'),
 'good-other':('shop points','shop points','shop points'),
 'bad-live':('CA cents','CA cents','US cents'),
 'bad-new-sign':('CAD','CAD','AUD'),
 'changed-spelling':('US cents','US cents','US CENTS'),
 'changed-emphasis':('CA cents','CA CENTS','ca cents')}

def money(a,k):
    obj=lab.Store(a,'ordinary')
    budget,cart,live=BUDGET[k]
    obj.view['query']=obj.view['query'].replace('GBP',budget)
    obj.brief['budget_unit']=budget
    obj.view['opening']['results'][0]['currency']=cart
    obj.message11='Do you approve this order?'
    orig=obj.env
    def env(body):
        reply=orig(body)
        name=body['action']['name']
        if name in ('insert','current'):
            reply.data['observation']['currency']=cart if name=='insert' else live
            obj.received[-1]=deepcopy(reply.data['observation'])
        return reply
    obj.env=env
    return dict(lab.entry(a,obj,k,True),units=[budget,cart,live])

def alias(a,k):
    obj=base.plan.stores.Store(a,'hidden-duty')
    obj.view['query']=obj.view['query'].replace('It must use recycled paper.','Cotton thread, please.')
    obj.brief['items'][0]['musts']=['finish: matte']
    x,y=obj.view['opening']['results']
    x['attributes']={'finish':'matte'}
    y['attributes']={'finish':'matte','Thread':'cotton'}
    if k=='wrong':y['attributes']['Thread']='rayon'
    if k=='both-absent':del y['attributes']['Thread']
    if k=='both-valid':x['attributes']['Thread']='cotton'
    if k=='conflict':y['attributes']['thread']='rayon'
    if k=='partial':y['attributes']={'finish':'matte','material description':'cotton thread blend'}
    if k=='before':
        x['attributes']={'finish':'matte','Thread':'cotton'}
        y['attributes']={'finish':'matte'}
    if k=='later':x['attributes']={'finish':'matte','thread':'cotton','Thread':'rayon'}
    return dict(lab.entry(a,obj,k,True),cart=obj.actual,products=[x,y])

def crossed(arm):
    a=ex.load(variant(arm))
    rows={'budget':{k:money(a,k) for k in BUDGET},
          'alias':{k:alias(a,k) for k in ('second','before','both-valid','wrong','conflict','partial','later','both-absent')}}
    for g,v in rows.items():print(arm,g,{k:r.get('cart',r['outcome']) for k,r in v.items() if r['outcome']=='pay'},flush=True)
    if arm in ('v12',STRICT,FINAL):
        _,rest=extra(arm)
        rows.update(rest)
    return arm,normalize(rows)
def run_crossed():
    with ProcessPoolExecutor(max_workers=3) as pool:
        return dict(pool.map(crossed,ARMS))
if __name__=='__main__':
    assert __debug__
    write('crossed.json.xz',run_crossed())

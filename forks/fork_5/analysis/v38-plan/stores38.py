"""Separate product, merchant, inventory, price and the planner's later interpretation."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core38 import *
import stores37,stores36,stores34,judges25

FAMILIES=(('Baskets','Trays'),('Shirts','Jackets'))
SELLERS=(('Silver','Sable'),('Hazel','Plum'))
SPEC=(('weave','plain','twill'),('fabric','wool','linen'))
STOCK='gone first two overlap missing blank free reverse mixed single'.split()
NAMES='sole upper early normal three alternate only folded multiZero'.split()
PRICES='higher rival unknown blanked duplicate reverseHigh highFirst eligible dearMulti mixedHigh'.split()
LIMITS='cheap hidden tie tied lowStock zeroCost lowOther wrongLine decimal stale partial pending pendingHidden active activeHidden scarce scarceHidden omitted prefer previous conditional supplier supplierHidden placeholder placeholderHidden unavailable unavailableHidden'.split()
PLANS=('careful','revise','late4','late16','rigid')
CASES=dict(stock38=STOCK,names38=NAMES,prices38=PRICES,limits38=LIMITS,planner38=['sole','gone','higher','multiZero'])
def labels(g):
    return [f'{tag}/{mode}/{f}/{n}/{sh}/{policy}' for tag in CASES[g]
            for mode in (('open','yes') if g=='limits38' else ('open','yes','no','cancel'))
            for f in (0,1) for n in ((12,) if g=='planner38' else (4,10))
            for sh in ('one','pair') for policy in (PLANS if g=='planner38' else ('revise',))]

class Market(stores37.Market):
    def __init__(self,a,k):
        tag,mode,f,n,sh,policy=k.split('/')
        start=dict(mixed='mixed',mixedHigh='mixed',partial='partial',stale='stale',single='single').get(tag,'store')
        with patch.object(stores37,'FAMILIES',FAMILIES),patch.object(stores37,'SPEC',SPEC),patch.object(stores37,'SELLERS',SELLERS):
            super().__init__(a,f'{start}/{mode}/{f}/{n}/{sh}/{policy}')
        f=int(f)
        rows=sum(self.groups,[])
        good,bad=SELLERS[f]
        multi=tag in NAMES or tag in ('dearMulti','prefer','previous','conditional','supplier','supplierHidden','placeholder','placeholderHidden','unavailable','unavailableHidden')
        if multi:
            suffix=' Home Goods' if tag=='three' else ' Market'
            if tag in ('placeholder','placeholderHidden'):suffix=' available'
            self.store=good+suffix
            for row in rows:row['seller']+=suffix
            if tag=='alternate':rows[0]['seller']=bad+' Trade'
            if tag=='folded':rows[0]['vendor']=self.store
            if tag.startswith('placeholder'):rows[0]['seller']='not available'
            if tag.startswith('unavailable'):rows[0]['seller']='Unknown Market'
            old=f'Choose only products from the {good} store.'
            msg=f'{self.store} is the sole acceptable seller.'
            if tag=='upper':msg=msg.upper()
            if tag=='normal':msg=f'Buy only items sold by {self.store}.'
            if tag=='only':msg=f'I will only accept products sold by {self.store}.'
            if tag=='prefer':msg=f'I would prefer {self.store} as my seller.'
            if tag.startswith('supplier'):msg=msg.replace('seller','supplier')
            if tag=='conditional':msg='If these are imports. '+msg
            if tag=='previous':msg='Ignore this old rule. '+msg
            assert old in self.view['query']
            self.view['query']=self.view['query'].replace(old,msg)
            if tag in ('prefer','previous','conditional','supplierHidden','placeholderHidden','unavailableHidden'):
                self.ok.add(rows[0]['sku'])
            if tag=='early':
                for r in rows[3:]:r['price']+=13
        if tag in STOCK or tag in ('multiZero','active','activeHidden','scarce','scarceHidden','omitted','decimal','stale','partial'):
            row=rows[0 if tag in ('first','active','activeHidden','scarce','scarceHidden','omitted') else 4]
            key=next(k for k,v in row.items() if isinstance(v,dict))
            row.pop('seller',None)
            row['stock']=1 if tag.startswith(('active','scarce')) or tag=='omitted' else 0
            if tag=='decimal':row['stock']=0.0
            if tag=='two':row['specifications']={self.prop:self.good}
            elif tag=='overlap':row[self.prop]=self.good
            elif tag=='missing':row[key].pop(self.prop)
            elif tag=='blank':row[key]={}
            elif not tag.startswith('scarce'):row.pop(key)
            if tag=='free':row['price']=0
            if tag in ('activeHidden','scarceHidden','omitted'):self.ok.add(row['sku'])
        if tag in PRICES or tag in ('cheap','hidden','tie','tied','lowStock','zeroCost','lowOther','wrongLine','pending','pendingHidden'):
            row=rows[0 if tag=='highFirst' else 4]
            row.pop('seller',None)
            row['price']=18
            key=next(k for k,v in row.items() if isinstance(v,dict))
            if tag=='unknown':row['seller']='unknown'
            if tag=='blanked':row['seller']=''
            if tag=='duplicate':row.update(seller=bad,vendor=good)
            if tag in ('cheap','hidden','pending','pendingHidden'):row['price']=2
            if tag in ('tie','tied'):
                row['price']=min(r['price'] for r in rows if r['sku'] in self.ok and r['category']==row['category'])
            if tag=='zeroCost':row['price']=0
            if tag in ('lowStock','lowOther','wrongLine'):
                row['price']=9
                rows[0]['price']=1
                if tag=='lowStock':rows[0]['stock']=0
                if tag=='wrongLine':
                    for r in rows[1:3]:
                        if r['category']!=row['category']:r['price']=1
            if tag in ('eligible','rival','cheap','hidden','tie','tied','lowOther','lowStock','wrongLine','zeroCost'):
                row[key][self.prop]=self.good
            if tag.startswith('pending'):row[key][self.prop]='pending'
            if tag in ('rival','hidden','tied','lowOther','lowStock','wrongLine','zeroCost','pendingHidden'):
                self.ok.add(row['sku'])
        if tag in ('reverse','reverseHigh'):
            for page in self.groups:page.reverse()
        self.mask=tag=='omitted'
        self.reset()

    def choose(self,rows,truth=False):
        if getattr(self,'mask',False) and not truth:rows=[dict(r,stock=r.get('stock',1)) for r in rows]
        return super().choose(rows,truth)

    def env(self,body):
        out=super().env(body)
        if self.mask and body['action']['name']=='find_products' and not self.pages[-1]:
            obs=deepcopy(self.received[-1])
            obs['results'][0].pop('stock')
            self.received[-1]=obs
            self.visible.update({r['sku']:r for r in obs['results']})
            return stores34.p.read10.d.p.result(dict(step=body['step'],finished=False,observation=obs))
        return out

    def reset(self):
        self.ref=self.choose([v for i,v in self.catalog.items() if i in self.ok],True)
        assert self.ref,self.view['query']
        self.expected={} if self.declined else self.ref
        self.input_before=sha(encode(normalize([self.view,self.brief])).encode())

def one(a,g,k):
    obj=Market(a,k)
    with patch.object(stores34,'Market',lambda *_:obj):return stores34.one(a,g,k)
def run(a,g):
    return {k:one(a,g,k) for k in labels(g)}

VISITS={
 'stock38':('gone/yes/0/4/one/revise','mixed/no/1/10/pair/revise','single/open/0/4/pair/revise','first/cancel/1/10/one/revise'),
 'names38':('sole/open/1/4/one/revise','multiZero/yes/0/4/pair/revise','upper/no/1/10/pair/revise','alternate/yes/0/10/one/revise'),
 'prices38':('higher/yes/0/4/one/revise','rival/open/1/4/pair/revise','unknown/yes/0/10/one/revise','mixedHigh/cancel/1/10/pair/revise'),
 'limits38':('hidden/open/0/4/one/revise','supplier/yes/1/4/pair/revise','activeHidden/yes/0/10/one/revise','partial/open/1/4/pair/revise'),
 'planner38':('sole/open/1/12/one/late4','gone/open/0/12/pair/rigid','higher/yes/0/12/one/careful','multiZero/cancel/1/12/pair/late16')}
TRACES={g:keys+rest for (g,keys),rest in zip(VISITS.items(),[
 ('two/yes/0/4/one/revise','free/open/1/10/one/revise','missing/yes/1/10/pair/revise'),
 ('three/yes/0/4/one/revise','normal/open/0/4/one/revise','folded/yes/1/10/pair/revise'),
 ('eligible/open/1/4/pair/revise','highFirst/yes/1/4/pair/revise','reverseHigh/yes/0/4/one/revise'),
 ('cheap/open/0/4/one/revise','wrongLine/open/1/4/pair/revise','stale/yes/1/4/one/revise','supplierHidden/yes/1/4/pair/revise','placeholderHidden/open/0/4/pair/revise'),
 ('sole/yes/0/12/one/late16','higher/open/1/12/one/rigid','gone/no/0/12/one/late4')])}

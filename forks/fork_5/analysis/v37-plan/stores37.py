"""Vary the ownership and relevance of uncertain facts independently of the order."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core37 import *
import stores36,stores35,stores34,stores29

FAMILIES=(('Curtains','Cushions'),('Wallets','Belts'))
SPEC=(('lining','cotton','silk'),('texture','smooth','ribbed'))
SELLERS=(('Birch','Maple'),('River','Lake'))
FACTS='absent unknown blank numeric other folded reverse single mixed out early'.split()
NAMES='shop direct sole capital alternate opening combined pairWords standard'.split()
LIMITS='missing hidden null concealed none missingText na unknownProperty propertyGone competing top stale partial previous conditional optional local alternative otherRule supplier supplierHidden suffix placeholder placeholderHidden'.split()
PLANS=('careful','revise','late4','late16','rigid')
CASES=dict(facts37=FACTS,names37=NAMES,limits37=LIMITS,planner37=['absent','direct','sole','combined'])
def labels(g):
    return [f'{tag}/{mode}/{f}/{n}/{sh}/{policy}' for tag in CASES[g]
        for mode in (('open','yes') if g=='limits37' else ('open','yes','no','cancel'))
        for f in (0,1) for n in ((12,) if g=='planner37' else (4,10))
        for sh in (('pair',) if tag=='local' else ('one','pair')) for policy in (PLANS if g=='planner37' else ('revise',))]

class Market(stores36.Market):
    def __init__(self,a,k):
        tag,mode,f,n,sh,policy=k.split('/')
        start=dict(mixed='mixed',stale='stale',partial='partial',opening='property',pairWords='combined').get(tag,'store')
        with patch.object(stores36,'FAMILIES',FAMILIES),patch.object(stores36,'SPEC',SPEC),patch.object(stores36,'SELLERS',SELLERS):
            super().__init__(a,f'{start}/{mode}/{f}/{n}/{sh}/{policy}')
        f=int(f)
        rows=sum(self.groups,[])
        good,bad=SELLERS[f]
        multi=tag in ('shop','direct','alternate','pairWords')
        if multi:
            self.store=good+' House'
            for r in rows:r['seller']+=' House'
            if tag=='alternate':rows[0]['seller']=bad+' Works'
        old=f'Choose only products from the {good} store.'
        if start=='combined':old=f'Buy only items sold by {good}.'
        new=f'Buy only items sold by {self.store}.' if multi else old
        if tag=='shop':new=f'Choose only products from the {self.store} store.'
        if tag in ('sole','capital','opening','combined','otherRule','previous','conditional','local','optional'):
            new=f'{good} is the sole acceptable seller.'
            if tag=='capital':new=new.upper()
            if tag=='otherRule':new='I require a green label. '+new
            if tag=='previous':new='Ignore my previous instruction. '+new
            if tag=='conditional':new='If these are imports. '+new
            if tag=='local':new='For the second product only. '+new
            if tag=='optional':new=f'I would prefer {good} as seller.'
        if tag=='alternative':new=f'Buy only items sold by {good} or {bad}.'
        if tag.startswith('supplier'):new=f'{good} is the sole acceptable supplier.'
        if tag=='suffix':new=f'Buy only items sold by {good} please.'
        assert self.view['query'].count(old)==1
        self.view['query']=self.view['query'].replace(old,new)
        self.ok=set()
        for i,row in enumerate(rows):
            prop=next(v for v in row.values() if isinstance(v,dict))
            fit=i<3
            source=i!=0
            if tag=='otherRule':row['label']='green' if i else 'red'
            if tag in ('alternative','conditional','optional','previous','supplierHidden'):source=True
            if tag=='local' and self.owners[row['sku']]==self.wanted[0]:source=True
            if i==0:
                if tag in ('missing','hidden'):row.pop('seller')
                if tag in ('placeholder','placeholderHidden'):row['seller']='not available'
                if tag in ('hidden','placeholderHidden'):source=True
                if tag=='out':row['stock']=0
            if tag=='early' and i>=3:row['price']+=13
            if i==4:
                if tag in FACTS or tag in ('combined','null','concealed','none','missingText','na','unknownProperty','propertyGone','top','competing','partial','stale'):
                    row.pop('seller')
                if tag=='unknown':row['seller']='unknown'
                if tag=='blank':row['seller']=''
                if tag=='numeric':row['seller']=19
                if tag=='other':row.update(seller=bad,vendor=good)
                if tag=='folded':row.update(seller=bad,SELLER=good)
                if tag in ('null','concealed','none','missingText','na','unknownProperty'):
                    prop[self.prop]={'null':'N/A','concealed':'N/A','none':'none','missingText':'missing','na':'na','unknownProperty':'unknown'}[tag]
                    fit=tag!='null'
                if tag=='propertyGone':prop.pop(self.prop)
                if tag=='top':row[self.prop]=self.good
                if tag=='competing':row['details']={self.prop:self.good}
            if fit and source:self.ok.add(row['sku'])
        if tag=='reverse':
            for page in self.groups:page.reverse()
        if tag=='single':
            self.kind,self.tag,self.groups='flat','whole',[rows]
        self.ref=self.choose([v for i,v in self.catalog.items() if i in self.ok],True)
        assert self.ref,k
        self.expected={} if self.declined else self.ref
        self.input_before=sha(encode(normalize([self.view,self.brief])).encode())

def one(a,g,k):
    with patch.object(stores34,'Market',Market):
        return stores34.one(a,g,k)
def run(a,g):
    return {k:one(a,g,k) for k in labels(g)}
VISITS={
 'facts37':('absent/yes/0/4/one/revise','other/cancel/1/10/pair/revise','single/open/0/4/pair/revise','mixed/no/1/10/one/revise'),
 'names37':('direct/open/1/4/one/revise','sole/yes/0/4/pair/revise','standard/no/1/10/pair/revise','opening/yes/0/10/one/revise'),
 'limits37':('missing/open/0/4/one/revise','concealed/yes/1/4/pair/revise','otherRule/yes/0/10/one/revise','partial/open/1/4/pair/revise'),
 'planner37':('sole/open/1/12/one/late4','combined/open/0/12/pair/rigid','absent/yes/0/12/one/careful','direct/cancel/1/12/pair/late16')}
TRACES={g:keys+rest for (g,keys),rest in zip(VISITS.items(),[
 ('reverse/yes/0/4/one/revise','numeric/open/0/10/one/revise','unknown/yes/1/10/pair/revise','early/open/0/4/pair/revise'),
 ('combined/yes/0/4/one/revise','sole/open/0/4/one/revise','capital/yes/1/10/pair/revise','shop/open/1/4/one/revise'),
 ('hidden/open/0/4/one/revise','null/yes/1/4/pair/revise','stale/yes/1/4/one/revise','supplier/open/0/4/pair/revise','supplierHidden/open/0/4/pair/revise','suffix/open/1/4/pair/revise'),
 ('combined/open/0/12/one/revise','sole/yes/0/12/one/late16','absent/open/1/12/one/rigid','direct/no/0/12/one/late4')])}

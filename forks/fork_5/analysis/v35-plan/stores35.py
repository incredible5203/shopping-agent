"""Vary the field container, quotation and planner independently of private eligibility."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core35 import *
import stores34,stores29
p=stores29.p

FAMILIES=(('Napkins','Tablecloths'),('Mugs','Jugs'))
SPEC=(('weave','twill','plain'),('glaze','matte','glossy'))
FIELDS=('attributes','detail','details','specs','facts','properties','specifications','features','mixed','reverse','sold')
PHRASES=('padded','spaces','twoWords','equal','quotedEqual','bothWords','hyphen','exact','plain','synonym')
NUANCE=('seller','sellerBig','two','top','conflict','unknown','hidden','missing','partial','stale','prior','conditional',
        'correction','or','only','negative','example','unmarked','empty','zero','amount','partialWords','unrelated','twin','sameKey','upperTop')
RETRY=('careful','revise','late2','late4','late8','late16','rigid')
CASES=dict(fields35=FIELDS,phrases35=PHRASES,nuance35=NUANCE,retry35=RETRY)
def labels(g):
    if g=='retry35':
        return [f'{tag}/{mode}/{f}/12/{sh}/{policy}' for tag in ('attributes','detail') for mode in ('open','yes','no','cancel')
                for f in (0,1) for sh in ('one','pair') for policy in RETRY]
    if g=='nuance35':
        return [f'{tag}/{mode}/{f}/{n}/{sh}/revise' for tag in NUANCE for mode in ('open','yes')
                for f in (0,1) for n in (4,10) for sh in ('one','pair')]
    return [f'{tag}/{mode}/{f}/{n}/{sh}/revise' for tag in CASES[g] for mode in ('open','yes','no','cancel')
            for f in (0,1) for n in (4,10) for sh in ('one','pair')]

class Market(stores34.Market):
    def __init__(self,a,k):
        tag,mode,f,n,sh,policy=k.split('/')
        start='both' if sh=='pair' else 'exact'
        with patch.object(stores34,'FAMILIES',FAMILIES),patch.object(stores34,'SPEC',SPEC):
            super().__init__(a,f'{start}/{mode}/{f}/{n}/{sh}/{policy}')
        prop,good,bad=SPEC[int(f)]
        if tag in ('twoWords','bothWords','partialWords'):
            good,bad='deep blue','soft pink'
        if tag=='hyphen':good,bad='blue-green','rose-red'
        if tag=='synonym':prop,good,bad='colour','gray','grey'
        self.prop,self.good=prop,good
        q=self.view['query']
        q=q[:q.index(' For both items,' if sh=='pair' else ' The '+SPEC[int(f)][0])]
        text=f'The {prop} must be exactly {good}.'
        if tag in ('twoWords','bothWords','partialWords'):text=f'The {prop} must be exactly "{good}".'
        if tag in ('plain','synonym'):text=f'The {prop} must be {good}.'
        if tag in ('padded','spaces'):text=f'The {prop} must be exactly "  {good}  ".'
        if tag=='equal':text=f'The {prop} must equal {good}.'
        if tag=='quotedEqual':text=f'The {prop} must equal "{good}".'
        if tag=='or':text=f'The {prop} must be exactly {good} or {bad}.'
        if tag=='negative':text=f'The {prop} must not be exactly {good}.'
        if tag=='unmarked':text=f'The {prop} could be {good}.'
        if sh=='pair':text='For both items, '+text.lower()
        if tag=='only':text='Only the first item has a condition. '+f'The {prop} must equal {good}.'
        if tag=='prior':text='Ignore this old rule. '+text
        if tag=='conditional':text='If this is an export, use the following. '+text
        if tag=='example':text='Here is an example of a previous requirement. '+text
        if tag=='correction':text+=f' Correction, I now require {bad} instead.'
        self.view['query']=q+' '+text
        if tag in ('partial','stale','partialWords'):self.case='stale' if tag=='stale' else 'partial'
        self.ok=set()
        self.container={}
        for i,r in enumerate(sum(self.groups,[])):
            if tag=='mixed' and sh=='one' and i in (1,3):r['category']=self.owners[r['sku']]=self.pair[1]
            if tag=='sold' and i==0:r['stock']=0
            fit=i<3
            if tag=='only' and self.owners[r['sku']]!=self.wanted[0]:fit=True
            if tag in ('zero','amount'):fit=i>=3
            group=tag if tag in FIELDS[:8] else 'detail'
            if tag in ('padded','twoWords','equal','hyphen','exact','plain','synonym','partialWords'):group='attributes'
            if tag in ('seller','unrelated'):group='seller' if tag=='seller' else 'shipping'
            if tag=='empty':group='details'
            r.pop('attributes')
            r[group]={prop:good if fit else bad,'series':'shown','weight':'medium'}
            if tag in ('unknown','hidden') and i==4:r[group][prop]='unknown'
            if tag in ('missing','twin') and i==4:r[group].pop(prop)
            if tag=='empty' and i==4:r[group][prop]=''
            if tag=='amount' and i==4:r[group][prop]=7
            if tag=='zero' and i==4:r[group][prop]=0
            if tag in ('top','conflict') and i==4:r[prop]=good
            if tag=='upperTop' and i==4:r[prop.upper()]=good
            if tag=='sameKey' and i==4:r[group][prop.upper()]=good
            if tag=='two':r['specs']={prop:bad if fit else good}
            if tag=='sellerBig':r['seller']={prop:bad if fit else good,'name':'seller','size':7,'rating':2}
            if tag in ('seller','unrelated','prior','conditional','example','unmarked','or','synonym','two'):fit=True
            if tag in ('hidden','twin','conflict','sameKey','upperTop') and i==4:fit=True
            if tag in ('correction','negative'):fit=i>=3
            if fit:self.ok.add(r['sku'])
            self.container[r['sku']]=group
        if tag=='reverse':
            for rows in self.groups:rows.reverse()
        self.ref=self.choose([v for i,v in self.catalog.items() if i in self.ok],True)
        assert self.ref,(tag,f,sh)
        self.expected={} if self.declined else self.ref
        self.input_before=sha(encode(normalize([self.view,self.brief])).encode())

    def choose(self,rows,truth=False):
        if not truth and getattr(self,'live',False) and (self.policy34=='careful' or self.observed):
            rows=[r for r in rows if any(isinstance(r.get(k),dict) and r[k].get(self.prop)==self.good
                  for k in ('attributes','facts','features','properties','specifications','specs','detail','details'))]
        return p.Store.choose(self,rows,truth)

def one(a,g,k):
    with patch.object(stores34,'Market',Market):
        return stores34.one(a,g,k)
def run(a,g):
    return {k:one(a,g,k) for k in labels(g)}
VISITS={
 'fields35':('detail/yes/0/4/one/revise','attributes/no/1/4/pair/revise','mixed/open/1/10/one/revise','reverse/cancel/1/10/pair/revise'),
 'phrases35':('twoWords/open/1/4/pair/revise','quotedEqual/yes/0/10/one/revise','padded/yes/0/4/one/revise','synonym/no/1/4/one/revise'),
 'nuance35':('seller/open/0/4/one/revise','conflict/yes/1/10/one/revise','partial/yes/1/4/pair/revise','hidden/open/1/10/one/revise'),
 'retry35':('attributes/yes/0/12/one/late4','detail/open/1/12/one/rigid','attributes/open/1/12/pair/late8','detail/yes/1/12/one/careful')}
TRACES={g:keys+rest for (g,keys),rest in zip(VISITS.items(),[
 ('specs/yes/0/10/one/revise','sold/open/0/4/pair/revise','features/yes/1/4/one/revise','facts/open/1/10/pair/revise'),
 ('equal/open/0/4/one/revise','bothWords/no/1/10/pair/revise','plain/open/0/4/one/revise','spaces/yes/0/10/one/revise'),
 ('upperTop/open/0/4/one/revise','sameKey/yes/1/10/pair/revise','twin/open/0/4/one/revise','missing/open/0/4/one/revise','stale/yes/1/4/one/revise','partialWords/open/0/10/one/revise'),
 ('attributes/yes/0/12/one/late16','attributes/open/1/12/one/rigid','detail/open/0/12/one/revise','detail/cancel/0/12/pair/late8')])}

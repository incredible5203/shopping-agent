"""Paired catalogues. Hidden eligibility stays separate from the scripted planner."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core36 import *
import stores35,stores34,stores29
p=stores29.p

FAMILIES=(('Kettles','Pans'),('Journals','Albums'))
SPEC=(('coating','enamel','satin'),('binding','cloth','leather'))
SELLERS=(('Cedar','Alder'),('Haven','Orbit'))
SOURCES='store sold select upper property single reverse mixed later stock'.split()
LANGUAGE='standard least lowest combined label quoted lowPrice neutral cheapest simple'.split()
GUARDS='missing invisible unknown placeholder duplicate sameKey nested vendor other local prior condition negation alternative extra optional foreign stale partial folded numeric ambiguous split'.split()
RETRIES=('careful','revise','late4','late16','rigid')
CASES=dict(sources36=SOURCES,language36=LANGUAGE,guards36=GUARDS,planner36=['store','sold','least','combined'])
def labels(g):
    return [f'{tag}/{mode}/{f}/{n}/{sh}/{policy}' for tag in CASES[g]
        for mode in (('open','yes') if g=='guards36' else ('open','yes','no','cancel'))
        for f in (0,1) for n in ((12,) if g=='planner36' else (4,10))
        for sh in (('pair',) if tag in ('local','split') else ('one','pair')) for policy in (RETRIES if g=='planner36' else ('revise',))]

class Market(stores35.Market):
    def __init__(self,a,k):
        tag,mode,f,n,sh,policy=k.split('/')
        start=dict(property='attributes',quoted='padded',label='features',mixed='mixed',folded='sameKey',
                   partial='partial',stale='stale').get(tag,'detail')
        with patch.object(stores35,'FAMILIES',FAMILIES),patch.object(stores35,'SPEC',SPEC):
            super().__init__(a,f'{start}/{mode}/{f}/{n}/{sh}/{policy}')
        f=int(f)
        self.store,bad=SELLERS[f]
        seller=self.store
        self.required=tag not in ('standard','least','lowest','label','quoted','lowPrice','neutral','cheapest','simple')
        text=f'Choose only products from the {seller} store.'
        if tag in ('sold','combined','vendor','later'):text=f'Buy only items sold by {seller}.'
        if tag=='select':text=f'Select only products sold by {seller}.'
        if tag=='upper':text=text.upper()
        if tag=='local':text='For the first line alone. '+text
        if tag=='prior':text='This was my previous rule. '+text
        if tag=='condition':text='If these are imports. '+text
        if tag=='negation':text=f'Do not buy from the {bad} store.'
        if tag=='alternative':text=f'Buy only items sold by {seller} or {bad}.'
        if tag=='extra':text='I also need a gold mark. '+text
        if tag=='optional':text=f'If possible buy items sold by {seller}.'
        if tag=='foreign':text=f'Buy only items sold by {seller} Direct.'
        if tag=='ambiguous':text='A friend suggested this. '+text
        if tag=='split':text='For the second item. '+text
        q=self.view['query']
        if tag in ('least','combined','quoted','label'):
            q=q.replace('Buy one of the cheapest in each of these sections.','Buy the least expensive item per section.')
        if tag=='lowest':q=q.replace('Buy one of the cheapest in each of these sections.','Get the lowest priced item per category.')
        if tag=='lowPrice':q=q.replace('Buy one of the cheapest','Find the lowest priced item')
        if tag=='neutral':q=q.replace('Buy one of the cheapest','Please buy the cheapest item')
        if tag=='simple':q=q.replace('Buy one of the cheapest in each of these sections.','Get the cheapest one per category.')
        if tag=='cheapest':q=q.replace('Buy one of the cheapest','Buy the cheapest item')
        if self.required:
            at=q.index(' For both items,' if sh=='pair' else ' The '+self.prop)
            q=q[:at]+' '+text+q[at:]
        self.view['query']=q
        rows=sum(self.groups,[])
        self.ok=set()
        for i,row in enumerate(rows):
            attrs=next(v for v in row.values() if isinstance(v,dict))
            fit=i<3
            if tag=='later':
                fit=i>=3
                if i>=3:row['price']+=11
                attrs[self.prop]=self.good if fit else SPEC[f][2]
            allowed=i!=0
            if tag in ('later','stock'):allowed=True
            if tag=='stock' and i==0:row['stock']=0
            if tag=='extra':row['mark']='gold' if i!=0 else 'silver'
            row['seller']=seller if allowed else bad
            if tag in ('prior','condition','alternative','optional','ambiguous'):allowed=True
            if tag=='split' and self.owners[row['sku']]==self.wanted[0]:allowed=True
            if tag=='foreign':row['seller']+=' Direct'
            if tag=='local' and self.owners[row['sku']]!=self.wanted[0]:allowed=True
            if tag=='extra' and i==0:row['seller']=seller
            if i==0:
                if tag in ('missing','invisible'):row.pop('seller')
                if tag=='invisible':allowed=True
                if tag=='unknown':row['seller']='unknown'
                if tag=='placeholder':row['seller']='unavailable'
                if tag=='numeric':row['seller']=2
                if tag=='duplicate':row['SELLER']=seller
                if tag=='sameKey':attrs['SELLER']=seller
                if tag=='nested':row['profile']={'seller':seller,'agent':'external'}
                if tag=='vendor':row['vendor']=seller
                if tag=='other':row['store']=seller
                if tag in ('duplicate','sameKey','other'):allowed=True
            if tag=='folded' and i==4:fit=True
            if fit and (allowed or not self.required):self.ok.add(row['sku'])
        if tag=='reverse':
            for page in self.groups:page.reverse()
        if tag=='single':
            self.kind='flat'
            self.tag='whole'
            self.groups=[rows]
        self.ref=self.choose([v for i,v in self.catalog.items() if i in self.ok],True)
        assert self.ref,(k,self.ok)
        self.expected={} if self.declined else self.ref
        self.input_before=sha(encode(normalize([self.view,self.brief])).encode())

    def choose(self,rows,truth=False):
        if not truth and getattr(self,'required',False) and (self.policy34=='careful' or self.observed):
            rows=[r for r in rows if r.get('seller')==self.store]
        return super().choose(rows,truth)

def one(a,g,k):
    with patch.object(stores34,'Market',Market):
        return stores34.one(a,g,k)
def run(a,g):
    return {k:one(a,g,k) for k in labels(g)}
VISITS={
 'sources36':('store/yes/0/4/one/revise','sold/cancel/1/10/pair/revise','single/open/0/4/pair/revise','mixed/no/1/10/one/revise'),
 'language36':('least/open/1/4/one/revise','combined/yes/0/4/pair/revise','standard/no/1/10/pair/revise','lowPrice/yes/0/10/one/revise'),
 'guards36':('duplicate/open/0/4/one/revise','folded/yes/1/4/pair/revise','extra/yes/0/10/one/revise','partial/open/1/4/pair/revise'),
 'planner36':('sold/open/1/12/one/late4','combined/open/0/12/pair/rigid','store/yes/0/12/one/careful','least/cancel/1/12/pair/late16')}
TRACES={g:keys+rest for (g,keys),rest in zip(VISITS.items(),[
 ('property/yes/0/4/one/revise','upper/open/0/10/one/revise','reverse/yes/1/10/pair/revise','later/open/0/4/pair/revise'),
 ('quoted/yes/0/4/one/revise','lowest/open/0/4/one/revise','neutral/yes/1/10/pair/revise','cheapest/open/1/4/one/revise'),
 ('missing/open/0/4/one/revise','invisible/open/0/4/one/revise','stale/yes/1/4/one/revise','vendor/open/0/4/pair/revise','sameKey/yes/1/4/pair/revise','condition/open/1/4/pair/revise'),
 ('combined/open/0/12/one/revise','sold/yes/0/12/one/late16','store/open/1/12/one/rigid','least/no/0/12/one/late4')])}

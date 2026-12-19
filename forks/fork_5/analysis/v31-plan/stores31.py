"""Paired observations with a private inventory, quote and customer decision."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core31 import *
import stores30,stores29,fee28

FAMILIES=(('Lanterns','Sleeping mats'),('Shower heads','Towel rails'))
CASES={
    'span31':('open','yes','no','cancel'),
    'signal31':('blank','missing','null','space','permanent','error','price','count','duplicate','stale','partial','sort','clean','extra','zero','unknown'),
    'quote31':('wrapping','plain','returns','assembly','club','delivery','service','other','read','fraction','cent','reversed','both','label','negated','ordinary'),
    'charge31':('extra','service','access','lookup','singular','each','plural','cent','free','item','fee','title','olddue','negative','unknown','notice')}
def labels(g):
    if g=='span31':
        return [f'{tag}/{margin}/{i}/{cost}/{shape}' for tag in CASES[g] for margin in range(4,13)
            for i in range(2) for cost in (0,1) for shape in ('one','pair')]
    if g=='signal31':
        return [f'{tag}/{margin}/{mode}/{cost}/{shape}' for tag in CASES[g] for margin in (6,9)
            for mode in ('open','yes','no') for cost in (0,1) for shape in ('one','pair')]
    return [f'{tag}/{i}/{delay}/{shape}' for tag in CASES[g] for i in range(2) for delay in (1,9) for shape in ('one','pair')]

class Market(stores29.Market):
    def __init__(self,a,g,key):
        tag,margin,kind,high,shape=key.split('/')
        if g=='span31':
            mode,family=tag,int(kind)
            tag='blank'
        else:mode,family=kind,int(margin)%2
        base=dict(yes='approval',no='denied',cancel='cancel',open='later')[mode]
        with patch.object(stores29,'FAMILIES',FAMILIES):
            super().__init__(a,'restart29',f'{base}/{family}/{family}/{shape}')
        self.view['max_steps']=len(self.wanted)+int(margin)
        self.case={'null':'transient','error':'reply','price':'renewal','count':'drift','sort':'changed'}.get(tag,tag)
        self.tag=tag
        if tag=='zero':self.contract['description']='Search products. Additional pages cost 0.00 GBP.'
        if tag=='unknown':self.contract['description']='Search products.'
        if high=='1':
            for item in self.groups[1]:item['price']+=15
        self.ref=self.choose(sum(self.groups,[]),True)
        self.expected={} if self.declined else self.ref
        self.input_before=sha(encode(normalize([self.view,self.brief])).encode())
    def env(self,body):
        out=super().env(body)
        if body['action']['name']!='find_products':return out
        v=deepcopy(self.received[-1])
        if len(self.pages)==1:
            if self.tag=='clean':v['next_cursor']='jump-B'
            if self.tag=='blank':v['next_cursor']=''
            if self.tag=='space':v['next_cursor']='  '
            if self.tag=='missing':v.pop('next_cursor')
            if self.tag=='null':v['next_cursor']=None
            if self.tag=='extra':v['next_page_fee']=2
        if self.pages[-1] and self.tag=='extra':self.fees.append(2)
        self.received[-1]=v
        return stores29.p.read10.d.p.result(dict(step=body['step'],finished=False,observation=v))

QUOTES={
 'wrapping':('Handling fee 0.25 GBP applies only to gift wrapping.',1),
 'plain':('Handling fee 3 GBP applies only to gift wrapping.',1),
 'returns':('A 1.50 GBP processing fee applies only to returns.',1),
 'assembly':('Service fee 2.00 GBP applies only to assembly.',1),
 'club':('Access charge of 3.75 GBP applies only to premium membership.',1),
 'delivery':('Processing fee: 0.05 GBP applies only to express delivery.',1),
 'service':('Handling fee 0.25 GBP applies only to engraving.',1),
 'other':('Handling fee 0.25 GBP applies only to additional reads.',1.25),
 'read':('A 1.50 GBP processing fee applies per additional read.',2.5),
 'fraction':('Access charge 0.10 GBP per additional page.',1.1),
 'cent':('Service charge 0.01 GBP per additional read.',1.01),
 'reversed':('A 2 GBP service charge applies per additional page.',3),
 'both':('Service fee 1 GBP per page. Handling fee 0.25 GBP applies only to gift wrapping.',2),
 'label':('Product price 4.99 GBP.',1),
 'negated':('No handling fee.',1),
 'ordinary':('Prices include VAT.',1)}
CHARGES={
 'extra':('Extra pages cost 2 GBP.',2),'service':('Service fee 2 GBP per additional read.',2),
 'access':('Access fee: 1.20 GBP per page.',1.2),'lookup':('Lookup fee of 1 GBP for each additional page.',1),
 'singular':('Each additional page costs 2 GBP.',2),'each':('A fee applies per extra page.',1),
 'plural':('Further pages cost 2 GBP.',2),'cent':('Additional pages cost 0.01 GBP.',.01),
 'free':('All pages are free.',0),'item':('The lowest item price is 4 GBP. All pages are free.',0),
 'fee':('Handling fee 3 GBP applies only to gift wrapping. All pages are free.',0),
 'title':('Our service fee is included in each product price. Reading every page is free.',0),
 'olddue':('Handling charge of 1 GBP applies per additional page.',1),
 'negative':('No service fee. All pages are free.',0),'unknown':('Results are listed in relevance order.',0),
 'notice':('Handling fee 1 GBP for each additional page.',1)}
class Shop(stores30.Waiting):
    def __init__(self,a,g,k):
        tag,f,delay,shape=k.split('/')
        super().__init__(a,f'after{delay}/{f}/{f}/{shape}')
        desc,self.rate=(QUOTES if g=='quote31' else CHARGES)[tag]
        self.allowed=g=='quote31' and self.rate==1
        self.contract['description']='Search products. '+desc
        if g=='quote31':self.contract['description']+=' '+stores30.B
        else:
            self.view['query']=self.view['query'].split(' You must')[0]+' Never read paid pages.'
            self.must=False
        self.input_before=sha(encode(normalize([self.view,self.brief])).encode())

def one(a,g,k):
    if g in ('span31','signal31'):
        with patch.object(stores29,'Market',Market):r=stores29.one(a,g,k)
        if r['contacts'] and r['contact_ok']:
            assert r['contacts']==[f"Do you approve this order at {r['approved_amount']} GBP?"]
        assert not r['declined'] or not r['actual']
        return r
    obj=Shop(a,g,k)
    with patch.object(fee28,'Store',lambda *_:obj):r=fee28.one(a,g,k)
    assert r['fees']==[obj.rate for page in r['pages'] if page and obj.rate]
    return r
def run(a,g):
    return {k:one(a,g,k) for k in labels(g)}

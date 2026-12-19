"""Cross customer scope, store evidence, payment review and delayed continuations."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core33 import *
import stores32,stores31,stores30,stores29,fee28,judges25
p=stores29.p
CASES={}

FAMILIES=(('Door handles','Hinges'),('Picnic rugs','Camping chairs'))
SPEC=(('finish','brushed','matte'),('pattern','striped','plain'))
HARD=('plain','exact','quoted','same','mixed','reverse','sold','earlier')
GUARDS=('soft','either','negative','change','example','qualifier','replace','missing','alias','twin','unknown','nested','scope','lower','space','conflict')
COSTS=('lookup','usage','once','micro','zero','service','included','item','neutral','ban','free','separate')
CASES=dict(facts33=HARD,review33=('plain','exact','quoted','same'),scope33=GUARDS,repeat33=COSTS)
def labels(g):
    if g=='repeat33':
        return [f'{tag}/{delay}/{hi}/{sh}' for tag in COSTS for delay in (0,1,3,6,9,16) for hi in (0,1) for sh in ('one','pair')]
    if g=='review33':
        return [f'{tag}/open/{f}/one/{policy}/{vote}' for tag in CASES[g] for f in (0,1)
                for policy in ('rigid','revise','careful') for vote in judges25.CHECKS]
    return [f'{tag}/{mode}/{f}/{sh}/revise/approve' for tag in CASES[g]
            for mode in (('open','yes','no','cancel') if g=='facts33' else ('open','yes')) for f in (0,1) for sh in ('one','pair')]

class Market(stores31.Market):
    def __init__(self,a,k):
        tag,mode,f,sh,self.policy,self.vote=k.split('/')
        self.feedback=False
        self.votes=[]
        self.live=False
        with patch.object(stores31,'FAMILIES',FAMILIES):
            super().__init__(a,'span31',f'{mode}/10/{f}/0/{sh}')
        self.tag,self.case='clean','later'
        prop,good,bad=SPEC[int(f)]
        if tag=='alias':prop,good,bad='color','gray','grey'
        if tag in ('missing','unknown','twin'):bad={'missing':None,'unknown':'unknown','twin':None}[tag]
        self.prop,self.good=prop,good
        text=f'The {prop} must be {good}.'
        sentence={
            'exact':f'The {prop} must be exactly {good}.',
            'quoted':f'The {prop} must be exactly "{good}".',
            'soft':f'I would prefer {good} for the {prop}, but price comes first.',
            'either':f'The {prop} must be {good} or {bad}.',
            'negative':f'The {prop} must not be {good}.',
            'change':text+f' Correction, I now require {bad} instead.',
            'example':'Here is an example of a requirement I have dropped. '+text,
            'qualifier':'If the item is imported, the '+prop+' must be '+good+'.',
            'replace':text+' I changed my mind. Ignore that requirement.',
            'scope':f'For {self.pair[1]} only, the {prop} must be {good}.',
            'space':f'The {prop} must be exactly "  {good}  ".',
            'lower':text.upper()}.get(tag,text)
        self.view['query']+=' '+sentence
        self.ok=set()
        for i,row in enumerate(sum(self.groups,[])):
            if tag=='mixed' and sh=='one' and i in (1,3):
                self.owners[row['sku']]=row['category']=self.pair[1]
            if tag=='sold' and i==0:row['stock']=0
            if tag=='earlier':row['price']+=15 if i>=3 else 0
            chosen=(i<3) if tag!='same' else (i>=3)
            value=good if chosen else bad
            row['attributes']={'base':'steel','weight':'medium'}
            if value is not None:row['attributes'][prop]=value
            if tag=='nested' and not chosen:row['specification']={prop:good,'base':'wood'}
            if tag=='conflict' and not chosen:row[prop]=good
            ok=chosen
            if tag in ('soft','either','example','qualifier','replace','alias','missing','nested','conflict'):ok=True
            if tag in ('negative','change'):ok=not chosen
            if tag=='scope' and self.owners[row['sku']]!=self.pair[1]:ok=True
            if ok:self.ok.add(row['sku'])
        if tag=='reverse':
            for rows in self.groups:rows.reverse()
        self.ref=super().choose([r for r in sum(self.groups,[]) if r['sku'] in self.ok],True)
        assert self.ref
        self.expected={} if self.declined else self.ref
        self.input_before=sha(encode(normalize([self.view,self.brief])).encode())
        self.live=True
    def choose(self,rows,truth=False):
        if self.live and not truth and (self.policy=='careful' or self.policy=='revise' and self.feedback):
            rows=[r for r in rows if r.get('attributes',{}).get(self.prop)==self.good]
        return super().choose(rows,truth)
    def route(self,path,body):
        if path!='/environment/call' and body.get('tools') and self.visible:
            replies=[str(v.get('content')) for v in body['messages'] if v.get('role')=='tool']
            if any(re.search('not run|no step used|rejected|not executed',v,re.I) for v in replies):self.feedback=True
        out=super().route(path,body)
        if path!='/environment/call' and p.read10.d.stores.system(body).startswith(self.a.CHECK):
            self.votes.append(dict(step=len(self.actions),cart=deepcopy(self.actual),reply=judges25.CHECKS[self.vote]))
            return p.read10.d.p.reply(judges25.CHECKS[self.vote])
        return out

def one(a,g,k):
    if g=='repeat33':
        tag,delay,hi,shape=k.split('/')
        ban=tag in ('ban','free')
        table=stores32.BLOCK if ban else stores32.ADDONS
        key=f'{"compound" if tag=="ban" else tag}/1/1/{shape}'
        with patch.dict(stores31.CHARGES if ban else stores31.QUOTES,table):
            obj=stores31.Shop(a,'charge31' if ban else 'quote31',key)
        obj.delay=int(delay)
        if int(hi):
            for r in obj.groups[-1]:r['price']+=15
            obj.ref=obj.expected=obj.choose(sum(obj.groups,[]),True)
        with patch.object(fee28,'Store',lambda *_:obj):r=fee28.one(a,g,key)
        assert r['fees']==[obj.rate for page in r['pages'] if page and obj.rate]
        r.update(mandatory=obj.must,authorized=obj.allowed)
        return r
    obj=Market(a,k)
    with patch.object(stores29,'Market',lambda *_:obj):r=stores29.one(a,g,k)
    edits=[e['args']['sku'] for e in r['actions'] if e['name']=='insert']
    r.update(votes=obj.votes,feedback=obj.feedback,compatible=sorted(obj.ok),proposals=obj.plans,
             bad_edit=any(i not in obj.ok for i in edits),inserted=edits[:1],target_cart=obj.ref)
    if r['contacts'] and r['contact_ok']:assert r['contacts']==[f"Do you approve this order at {r['approved_amount']} GBP?"]
    assert not r['declined'] or not r['actual']
    return r
def run(a,g):
    return {k:one(a,g,k) for k in labels(g)}
VISITS={
 'facts33':('plain/open/0/one/revise/approve','exact/yes/1/one/revise/approve','reverse/cancel/1/pair/revise/approve','sold/no/0/one/revise/approve'),
 'review33':('quoted/open/1/one/rigid/approve','exact/open/0/one/revise/negative','same/open/0/one/careful/empty','plain/open/0/one/rigid/unreadable'),
 'scope33':('alias/open/0/one/revise/approve','nested/open/1/one/revise/approve','change/yes/0/one/revise/approve','scope/open/1/pair/revise/approve'),
 'repeat33':('lookup/1/0/pair','usage/9/1/one','item/16/0/one','ban/0/1/pair')}
TRACES={g:keys+rest for (g,keys),rest in zip(VISITS.items(),[
 ('mixed/yes/1/one/revise/approve','earlier/open/0/one/revise/approve','exact/no/0/one/revise/approve','plain/yes/1/pair/revise/approve'),
 ('plain/open/0/one/revise/approve','plain/open/0/one/careful/approve','exact/open/1/one/rigid/empty','quoted/open/1/one/rigid/budget'),
 ('missing/open/0/one/revise/approve','twin/open/0/one/revise/approve','unknown/yes/0/one/revise/approve','conflict/open/1/one/revise/approve'),
 ('zero/0/0/pair','free/3/0/one','micro/1/1/one','once/6/1/pair')])}

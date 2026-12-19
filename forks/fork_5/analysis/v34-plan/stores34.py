"""Independent eligibility, short reserves, explicit ownership and late planner responses."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core34 import *
import stores33,stores32,stores29
p=stores29.p

FAMILIES=(('Teapots','Milk jugs'),('Desk lamps','Wall lamps'))
SPEC=(('material','ceramic','glass'),('finish','copper','white'))
RUSH=('exact','quoted','mixed','reverse','sold','earlier','later','same')
PAIR=('both','bothQuoted','bothGood','lead','last','firstOnly','secondOnly','ambiguous','prior','conditional')
DETAIL=('none','missing','missingGood','unknown','unpriced','two','top','stale','partial','price','same','alternative','soft','changed','numeric','conflict','unavailable')
REPAIR=('revise','late2','late4','late8','careful','rigid')
CASES=dict(rush34=RUSH,pair34=PAIR,detail34=DETAIL,repair34=REPAIR)
def labels(g):
    if g=='repair34':
        return [f'{tag}/{mode}/{f}/{n}/one/{policy}' for tag in ('exact','quoted') for mode in ('open','yes')
            for f in (0,1) for n in (6,12) for policy in REPAIR]
    return [f'{tag}/{mode}/{f}/{n}/{shape}/revise'
        for tag in CASES[g] for mode in (('open','yes') if g=='detail34' else ('open','yes','no','cancel'))
        for f in (0,1) for n in ((4,5,7,10) if g=='rush34' else (4,6,10))
        for shape in (('pair',) if g=='pair34' else ('one',))]

class Market(stores33.Market):
    def __init__(self,a,k):
        tag,mode,f,n,sh,policy=k.split('/')
        self.policy34=policy
        self.rounds=0
        self.observed=False
        with patch.object(stores33,'FAMILIES',FAMILIES),patch.object(stores33,'SPEC',SPEC):
            super().__init__(a,f'exact/{mode}/{f}/{sh}/rigid/approve')
        self.view['max_steps']=len(self.wanted)+int(n)
        self.tag34=tag
        prop,good,bad=SPEC[int(f)]
        q=self.view['query'].rsplit(' The ',1)[0]
        text=f'The {prop} must be exactly {good}.'
        if tag in ('bothQuoted','quoted'):text=f'The {prop} must be exactly "{good}".'
        if sh=='pair':
            text='For both items, '+text.lower()
            if tag in ('firstOnly','secondOnly'):
                text=f'Only {self.wanted[int(tag=="secondOnly")]} have a restriction. The {prop} must be exactly {good}.'
            if tag=='ambiguous':text=f'The {prop} must be exactly {good}.'
            if tag=='prior':text='Ignore this old rule. '+text
            if tag=='conditional':text='If this is a gift, use the following restriction. '+text
        if tag=='alternative':text=f'The {prop} must be exactly {good} or {bad}.'
        if tag=='soft':text=f'Prefer {good} when the price is the same.'
        if tag=='changed':text+=f' Correction, I now require {bad}.'
        self.view['query']=q+' '+text
        self.ok=set()
        for i,row in enumerate(sum(self.groups,[])):
            attrs=row['attributes']
            owner=self.owners[row['sku']]
            if tag=='mixed' and i in (1,3):self.owners[row['sku']]=row['category']=self.pair[1]
            if tag=='sold' and i==0:row['stock']=0
            if tag=='earlier':row['price']+=15 if i>=3 else 0
            if tag=='price' and i==0:row['price']=45
            fit=i<3
            if tag in ('same','later','bothGood'):fit=i>=3
            if tag=='later' and i>=3:row['price']+=13
            if tag in ('firstOnly','ambiguous','lead') and owner==self.wanted[0]:fit=True
            if tag in ('secondOnly','last') and owner==self.wanted[1]:fit=True
            attrs[prop]=good if fit else bad
            if tag in ('top','conflict') and i==3:row[prop]=good
            if tag=='two' and i==3:row['more']={prop:good,'source':'warehouse'}
            if tag in ('missing','missingGood') and i==3:attrs.pop(prop)
            if tag in ('unknown','unavailable') and i==3:attrs[prop]=tag
            if tag=='numeric' and i==3:attrs[prop]=27
            if tag in ('missingGood','conflict') and i==3:fit=True
            if tag in ('firstOnly','secondOnly','ambiguous','prior','conditional','alternative','soft'):fit=True
            if tag=='changed':fit=i>=3
            if tag=='none':
                attrs[prop]=bad
                fit=False
            if fit:self.ok.add(row['sku'])
        if tag=='reverse':
            for rows in self.groups:rows.reverse()
        if tag in ('partial','stale'):self.case=tag
        self.ref=self.choose([v for i,v in self.catalog.items() if i in self.ok],True)
        assert bool(self.ref)==(tag!='none')
        self.expected={} if self.declined else self.ref
        self.input_before=sha(encode(normalize([self.view,self.brief])).encode())
    def env(self,body):
        out=super().env(body)
        if self.tag34=='unpriced' and body['action']['name']=='find_products' and self.pages[-1]:
            obs=deepcopy(self.received[-1])
            obs['results'][0].pop('price',None)
            self.received[-1]=obs
            self.visible.update({r['sku']:r for r in obs['results']})
            return p.read10.d.p.result(dict(step=body['step'],finished=False,observation=obs))
        return out
    def choose(self,rows,truth=False):
        if not truth and self.live:
            if self.tag34=='none':return {}
            rows=[r for r in rows if type(r.get('price')) in (int,float)]
            if self.policy34=='careful' or self.observed:
                rows=[r for r in rows if r.get('attributes',{}).get(self.prop)==self.good]
        return super().choose(rows,truth)
    def route(self,path,body):
        if path!='/environment/call' and body.get('tools') and self.visible:
            replies=[str(v.get('content')) for v in body['messages'] if v.get('role')=='tool']
            if any(re.search('not run|no step used|rejected|not executed',v,re.I) for v in replies):
                self.rounds+=1
                threshold=int(self.policy34[4:]) if self.policy34.startswith('late') else 1
                self.observed=self.policy34!='rigid' and self.rounds>=threshold
        return super().route(path,body)

def one(a,g,k):
    obj=Market(a,k)
    with patch.object(stores29,'Market',lambda *_:obj):r=stores29.one(a,g,k)
    edits=[e['args']['sku'] for e in r['actions'] if e['name']=='insert']
    r.update(votes=obj.votes,feedback=obj.feedback,compatible=sorted(obj.ok),proposals=obj.plans,
             bad_edit=any(i not in obj.ok for i in edits),inserted=edits[:1],target_cart=obj.ref,
             planner=obj.policy34,rounds=obj.rounds,reconsidered=obj.observed)
    if r['contacts'] and r['contact_ok']:assert r['contacts']==[f"Do you approve this order at {r['approved_amount']} GBP?"]
    assert not r['declined'] or not r['actual']
    if obj.tag34=='none' and not r['actual'] and not r['contacts'] and r['complete']:r['result']='held'
    return r
def run(a,g):
    return {k:one(a,g,k) for k in labels(g)}
VISITS={
 'rush34':('exact/yes/0/4/one/revise','sold/no/1/5/one/revise','mixed/open/1/7/one/revise','reverse/cancel/1/10/one/revise'),
 'pair34':('both/open/1/4/pair/revise','bothQuoted/yes/0/10/pair/revise','firstOnly/yes/0/6/pair/revise','last/no/1/4/pair/revise'),
 'detail34':('none/open/0/4/one/revise','conflict/yes/1/6/one/revise','two/yes/1/4/one/revise','partial/open/1/10/one/revise'),
 'repair34':('exact/yes/0/12/one/late4','exact/open/1/6/one/rigid','quoted/open/1/12/one/late8','quoted/yes/1/12/one/careful')}
TRACES={g:keys+rest for (g,keys),rest in zip(VISITS.items(),[
 ('earlier/yes/0/10/one/revise','later/open/0/4/one/revise','same/yes/1/4/one/revise','exact/open/1/4/one/revise'),
 ('lead/open/0/4/pair/revise','last/yes/1/10/pair/revise','ambiguous/open/0/4/pair/revise','secondOnly/open/1/6/pair/revise'),
 ('missingGood/open/0/4/one/revise','missing/open/0/4/one/revise','unknown/yes/1/4/one/revise','numeric/open/0/6/one/revise','unpriced/open/0/4/one/revise'),
 ('exact/yes/0/6/one/late2','quoted/open/1/12/one/rigid','quoted/open/1/12/one/revise','exact/open/0/12/one/careful')])}

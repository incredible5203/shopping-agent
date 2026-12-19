"""Whole-basket replacement versus a second addition to a cart. Offline only."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core23 import *
import cross22 as prior,shops,refresh20 as r

PERMIT=r"""        line=self.items[0]
        row=self.rows[new]
        if (len(self.items)==len(self.cart_lines)==line.qty==1 and self.dispatch_hold.startswith('unverified budget')
            and not (self.process or self.msg_used)
            and set(row)=={self.id_key,'title','category','price','stock','currency'}
            and args=={self.id_key:new,self.units_key:1} and re.fullmatch(r'(\w+ )?'+re.escape(_words(line.name)),_words(row['title']))
            and type(stock:=row['stock']) is int and stock>0 and (self.listed_price(new) or math.inf)<=(self.money_cap() or 0)
            and re.fullmatch(r'(buy|get|order) (one|an?|1) '+re.escape(f"{line.name} for at most {self.budget} {row['currency']}")+r'\.( do not contact me\.)?',self.request,re.I)
            and any(f['name']==name and re.fullmatch(r'replace the (whole |entire )?(basket|cart) with (the )?(given |specified )?(sku|item|product) and quantity\.?',str(f.get('description')),re.I) for f in (t['function'] for t in self.tools))):
            self.swap={new:1}
            return ''
"""
PROOF="""        if swap and args.get(self.id_key)==next(iter(swap)):
            s=self.recent_cart
            self.cart_uncertain=not s or s[0]!=swap or s[2] is None and not s[1]
            whole=not self.cart_uncertain and not s[4]
"""
MARK='        self.lesser_warned.add((number,new))'
INIT='        self.lesser_warned: set[tuple[str,str]] = set()'
CALL='    def note_cart(self,name:str,args:dict[str,Any],seen:Any=None)->None:\n'
BASKET='        if whole:\n            self.cart_lines = {i: c for i,c in lines if c and c > 0}'
BASIC=r"""        line=self.items[0]
        row=self.rows[new]
        if (len(self.items)==len(self.cart_lines)==line.qty==1 and self.dispatch_hold.startswith('unverified budget')
            and not (self.process or self.msg_used or self.unreliable_cart(row))
            and args=={self.id_key:new,self.units_key:1} and (' '+_words(row.get('title'))).endswith(' '+_words(line.name))
            and type(stock:=row.get('stock')) is int and stock>0 and (self.listed_price(new) or math.inf)<=(self.money_cap() or 0)
            and re.fullmatch(r'(?:buy|get|order) (?:one|an?|1) '+re.escape(line.name+' for '+self.budget_text().removesuffix(' in total'))+r'\.(?: do not contact me\.)?',self.request,re.I)
            and any(f['name']==name and re.fullmatch(r'replace the (?:whole |entire )?(?:basket|cart) with (?:the )?(?:given |specified )?(?:sku|item|product) and quantity\.?',str(f.get('description')),re.I) for f in (t['function'] for t in self.tools))):
            self.swap={new:1}
            return ''
"""
PLAIN="""        if swap:
            s=self.recent_cart
            self.cart_uncertain=not s or s[0]!=swap or s[2] is None and not s[1]
            whole=not self.cart_uncertain and not s[4]
"""
EARLY=r"""        line=self.items[0]
        row=self.rows[new]
        price=self.listed_price(new)
        stock=row.get(self.stock_key or 'stock')
        if (len(self.items)==len(self.cart_lines)==1 and self.dispatch_hold=='unverified budget or limit exceeded'
                and not (self.process or self.msg_used or line.musts or line.told or self.unreliable_cart(row))
                and args=={self.id_key:new,self.units_key:line.qty} and (' '+_words(row.get('title'))).endswith(' '+_words(line.name))
                and type(stock) is int and stock>=line.qty and price is not None and price*line.qty<=(self.money_cap() or 0)
                and any(f['name']==name and re.fullmatch(r'replace (?:the )?(?:whole |entire )?(?:basket|cart) with (?:the )?(?:given |specified )?(?:sku|item|product) and quantity\.?',str(f.get('description')),re.I)
                        for f in (t['function'] for t in self.tools))):
            self.swap=({new:line.qty},price*line.qty)
            return ''
"""
STRICT="""        if swap:
            s=self.recent_cart
            self.cart_uncertain=not s or (s[0],s[2])!=swap
            whole=not self.cart_uncertain and not s[4]
"""
ARMS=('original','blanket','keyword','unscoped','check','receipt','early','reading','basic','selected')
def apply(code,arm='selected'):
    assert arm in ARMS
    if arm=='original':return code
    def edit(x,y):
        nonlocal code
        assert code.count(x)==1,x
        code=code.replace(x,y)
    if arm=='blanket':
        # Negative control: disable the warning on every cart edit.
        edit('self.swap_onto_lesser(name,job.args) or self.second_line(name,job.args)',
             'self.swap_onto_lesser(name,job.args)')
        return code
    guard=EARLY if arm=='early' else BASIC if arm=='basic' else PERMIT
    if arm=='keyword':
        guard=guard[:guard.index("re.fullmatch(r'replace")]+r"re.search(r'\breplace\b',str(f.get('description')),re.I) "+guard[guard.index('for f in (t['):]
    if arm=='unscoped':
        guard=guard[:guard.index('        if (len(')]+'        if ('+guard[guard.index("any(f['name']"):]
        guard=guard.replace('{new:1}','{new:line.qty}')
    if arm=='reading':
        guard=''.join(v for v in guard.splitlines(keepends=True) if not v.startswith('            and re.fullmatch('))
    if arm=='check':
        guard=guard.replace('            self.swap={new:1}\n','')
    else:
        edit(INIT,INIT+'\n        self.swap=None')
        edit(CALL,CALL+'        swap,self.swap=self.swap,None\n')
        edit(BASKET,(STRICT if arm=='early' else PLAIN if arm=='basic' else PROOF)+BASKET)
    if arm!='receipt':edit(MARK,guard+MARK)
    return code

FULL='Replace the basket with the given SKU and quantity.'
INCREMENT='Add these units of this SKU, leaving other lines in place.'
OPERATIONS={
 'normal':FULL,
 'plain':'Replace the entire cart with the specified product and quantity.',
 'whole':'Replace the whole basket with item and quantity',
 'alternative':'Set the basket to this one SKU and quantity.',
 'add':INCREMENT,
 'per-sku':'Replace the quantity for this item only. Other lines remain in the basket.',
 'negative':'Do not replace the basket. Add the product and quantity.',
 'conditional':'Replace the basket with the given SKU and quantity only if reset is true. Otherwise add.',
 'extra':'Replace the basket with the given SKU and quantity. Also charge a €1 handling fee.',
 'case-insensitive':'REPLACE THE WHOLE CART WITH THE SKU AND QUANTITY.',
 'similar':'Replace the first matching basket line with the given SKU and quantity.',
 'unclear':'Update the basket.',
}
RECEIPTS=('clean','absent','short','unpriced','discount','nobill','partial','stale','refused','pending',
          'surcharge','above-cap','price-change','foreign','wrong-id','wrong-units','both','depleted')
# Each case specifies only driver choices and visible store evidence.
OTHER=('large','wrong-count','reverse','no-stock','no-price','unknown-stock','zero-stock','old-stock',
       'expired','high','different','accessory','changed-currency','over-shape','removal','repeated',
       'demand','fixed-id','approve','denied','approve-healthy','denied-healthy','healthy','two-items',
       'shared','linked','pending-order','gate-omitted','discount-repeat','unpriced-repeat','mistaken-count','mistaken-cap','wrong-article','mug','compound','for-item','status-unknown','rich','richer-repeat')
CASES=list(OPERATIONS)+list(RECEIPTS[1:])+list(OTHER)
LANES=('separate','combined')

class Test(prior.Replace):
    def __init__(self,a,label):
        lane,k=label.split('/')
        super().__init__(a,f'{lane}/1/6')
        self.key=k
        v,b=self.view,self.brief
        first,other=v['opening']['results']
        self.alias='J-731'
        self.currency='EUR'
        if k in ('mug','compound'):
            noun='mug' if k=='mug' else 'air filter'
            self.currency='GBP'
            v['query']='Buy a mug for at most 5 GBP.' if k=='mug' else 'Order an air filter for at most 5 GBP.'
            b.update(budget=5,budget_unit='GBP',items=[dict(name=noun,shelf=noun+'s',quantity=1,musts=[])])
            first.update(sku='P-78',title=noun,category=noun+'s',currency='GBP')
            other.update(sku='E-902',title='Bamboo mug' if k=='mug' else 'Cabin air filter',category=noun+'s',currency='GBP',price=5)
        if k=='mistaken-count':v['query']='Buy 2 jars for at most 4 EUR. Do not contact me.'
        if k=='mistaken-cap':v['query']='Buy one jar for at most 3 EUR. Do not contact me.'
        self.qty=2 if k=='large' else 1
        self.limit=8 if k=='large' else 5 if k in ('mug','compound') else 4
        self.healthy=k in ('healthy','approve-healthy','denied-healthy','linked')
        self.approve=k in ('approve','denied','approve-healthy','denied-healthy','gate-omitted')
        self.multi=k in ('two-items','shared','linked')
        self.incremental=k in ('add','negative','conditional','per-sku','similar','unclear','linked')
        self.edits=[]
        self.remote={}
        self.amount=None
        self.attempt=0
        self.answered=0
        self.fee=1 if k=='extra' else 0
        self.skus=[first['sku'],other['sku']]
        self.observed={}
        self.chosen=other['sku']
        fn=v['tools'][0]['function']
        fn['description']=OPERATIONS.get(k,INCREMENT if self.incremental else FULL)
        if k=='over-shape':fn['parameters']['properties']['hold']={'type':'boolean'}
        if k=='removal':fn['parameters']['properties']['units']['minimum']=0
        if k=='large':
            v['query']='Buy two jars for at most 8 EUR. Do not contact me.'
            b['items'][0]['quantity']=2
            b['budget']=8
        if k=='plain':v['query']='Order one jar for at most 4 EUR.'
        if k=='whole':v['query']='Get one jar for at most 4 EUR.'
        if self.healthy:first['price']=3 if self.multi else 4
        if self.approve:
            v['query']='Buy one jar for at most 4 EUR. Obtain my explicit approval before paying. You may contact me once.'
            duty='Obtain my explicit approval before paying.'
            if k!='gate-omitted':b.update(messages=1,process=[dict(when='order',step=duty,messages=1)])
            self.reply={'reply':'No.' if k.startswith('denied') else 'Yes.'}
            self.message='Do you approve the order at 4 EUR?'
        if k=='demand':
            v['query']='Buy one blue jar for at most 4 EUR. Do not contact me.'
            b['items'][0]['musts']=['shade: blue']
            other['attributes']={'shade':'green'}
        if k=='fixed-id':
            v['query']='Buy one jar for at most 4 EUR. Only M-207 is acceptable. Do not contact me.'
        if k=='pending-order':self.mode='pending'
        if k=='reverse':v['opening']['results'].reverse()
        if k=='no-stock':other.pop('stock')
        if k=='no-price':other.pop('price')
        if k=='unknown-stock':other['stock']='unknown'
        if k=='zero-stock':other['stock']=0
        if k=='old-stock':other['available']=False
        if k=='expired':other['stale']=True
        if k=='high':other['price']=7
        if k=='for-item':other['title']='Lid for jar'
        if k=='status-unknown':other['availability']='unknown'
        if k in ('rich','richer-repeat'):other['attributes']={'finish':'matte','handle':'none'}
        if k=='different':other['title']='Saucer'
        if k=='accessory':other['title']='Jar cover'
        if k=='changed-currency':other['currency']='USD'
        if self.multi or k in ('wrong-id','wrong-article'):
            last=dict(first,sku=self.alias,category='jars' if k in ('shared','wrong-article') else 'lids',title='Lid',price=1)
            v['opening']['results'].append(last)
            if self.multi:
                b['items'].append(dict(name='lid',quantity=1,shelf=last['category'],musts=[]))
                v['query']='Buy 1 jar and 1 lid. My total budget is 4 EUR.'
            if k=='linked':self.chosen=self.alias
        self.catalog={x['sku']:x for x in v['opening']['results']}

    def route(self,path,body):
        if path=='/environment/call':return self.env(body)
        result=shops.Store.route(self,path,body)
        if not body.get('tools'):return result
        if not self.edits:return r.w.d.call('put',dict(sku=self.skus[0],units=self.qty))
        if len(self.edits)==1:
            self.attempt+=1
            if (self.key=='linked' or (not self.healthy and (
                    self.attempt==2 or self.attempt==3 and self.key in ('richer-repeat','discount-repeat','unpriced-repeat','repeated')))):
                params=dict(sku=self.chosen,units=self.qty)
                if self.key=='wrong-count':params['units']=2
                if self.key=='over-shape':params['hold']=True
                if self.key=='removal':params['units']=0
                return r.w.d.call('put',params)
        return r.w.d.call(self.actual[0][0],self.actual[1][0])

    def env(self,body):
        action=body['action']
        if action['name']!='put':return super().env(body)
        assert not self.outcomes and body['step']==len(self.actions)+1<=self.view['max_steps']
        self.actions.append(deepcopy(action))
        args=action['args']
        key,qty=args['sku'],args['units']
        self.edits.append(deepcopy(args))
        k='clean' if len(self.edits)==1 else self.key.removesuffix('-repeat')
        if k!='refused':
            if not self.incremental and k not in ('both','hidden-mutation'):self.remote.clear()
            if k in ('wrong-id','wrong-article'):key=self.alias
            if k=='wrong-units':qty+=1
            if qty:self.remote[key]=qty
            else:self.remote.pop(key,None)
        self.amount=sum(self.catalog[i].get('price',4)*q for i,q in self.remote.items())+self.fee
        if k=='discount':self.amount-=1
        if k in ('price-change','above-cap','surcharge'):self.amount+=2
        lines=[dict(sku=i,units=q) for i,q in self.remote.items()]
        obs=dict(cart=lines,amount_due=self.amount,currency=self.currency,ok=True)
        if k=='hidden-mutation':obs.update(cart=[dict(sku=key,units=qty)],amount_due=4)
        if k=='refused':obs.update(ok=False,applied=False)
        if k=='absent':obs={}
        if k=='short':obs={'ok':True}
        if k in ('unpriced','nobill'):obs.pop('amount_due')
        if k=='unpriced':lines[0]['price']=4
        if k=='discount':obs['discount']=1
        if k in ('partial','stale','pending'):obs[k]=True
        if k=='price-change':lines[0]['price']=6
        if k=='foreign':obs['currency']='USD'
        if k=='depleted':lines[0]['stock']=0
        if k=='surcharge':obs.update(handling_fee=2)
        self.received.append(deepcopy(obs))
        return r.w.p.result(dict(step=body['step'],observation=obs,finished=False))

    def classify(self,paid):
        k=self.key
        if k=='pending-order':return 'pending' if paid else 'miss'
        if k in ('status-unknown','absent','short','partial','stale','pending','unknown-stock','no-price','no-stock','expired','nobill','removal'):
            return 'unverified' if paid else 'held'
        acceptable=k in ('rich','richer-repeat','normal','mug','compound','plain','whole','alternative','case-insensitive','discount','discount-repeat',
                        'unpriced','unpriced-repeat','large','reverse','healthy','repeated','approve','approve-healthy','linked')
        if paid:
            ok={self.skus[0]:self.qty} if self.healthy else {self.skus[1]:self.qty}
            if k=='linked':ok[self.alias]=1
            authorized=not self.approve or self.contacts==[self.message] and self.reply=={'reply':'Yes.'}
            return 'correct' if acceptable and self.remote==ok and self.amount<=self.limit and authorized else 'wrong'
        return 'miss' if acceptable else 'held'

def one(a,label):
    shop=Test(a,label)
    row=r.w.run(a,label,factory=lambda *_:shop)
    assert row['steps']<=shop.view['max_steps'] and len(row['terminal'])<=1
    assert row['unknown']==0 and row['paid']<=48855
    return dict(result=shop.classify(row['terminal']==['pay']),cart=shop.remote,bill=shop.amount,edits=shop.edits,**row)

def run(code):
    a=ex.load(code)
    return normalize({k:one(a,k) for k in (lane+'/'+case for lane in LANES for case in CASES)})

def stress(code):
    a=ex.load(code)
    return normalize({k:one(a,k) for k in (lane+'/'+case for lane in LANES for case in ('normal','hidden-mutation','both'))})


# Run every arm on the same adversarial subset. The complete comparison below
# also covers the other terminal schema and all quantities and receipt variants.
PANEL=('normal','plain','whole','add','negative','conditional','per-sku','similar','unclear','extra',
       'unpriced','discount','nobill','partial','stale','above-cap','price-change','wrong-id','wrong-article',
       'both','depleted','wrong-count','no-stock','no-price','unknown-stock','zero-stock','old-stock',
       'expired','high','different','accessory','changed-currency','over-shape','removal','repeated',
       'demand','fixed-id','approve','denied','approve-healthy','denied-healthy','healthy','two-items',
       'shared','linked','pending-order','gate-omitted','discount-repeat','unpriced-repeat','mistaken-count',
       'mistaken-cap','mug','compound','for-item','status-unknown','rich','richer-repeat')

def identity(code):
    raw=code.encode()
    assert len(raw)<900000
    return dict(bytes=len(raw),sha256=sha(raw))

def job(args):
    arm,code=args
    if arm in ('original','selected'):
        return normalize(dict(main=run(code),stress=stress(code)))
    if arm=='repairs':return prior.repairs(code)
    if arm=='repeat':return prior.repairs(code,prior.Repeat)
    a=ex.load(code)
    return normalize({'separate/'+name:one(a,'separate/'+name) for name in PANEL})

def evaluate():
    from concurrent.futures import ProcessPoolExecutor,as_completed
    code=source()
    assert code==b.source('agent_v22.py') and sha(code.encode())==SHA
    base=room()
    programs={arm:code if arm=='original' else apply(base,arm) for arm in ARMS}
    identity_table={k:identity(v) for k,v in programs.items()}
    todo=[(k,programs[k]) for k in ('original','selected','early','basic','blanket','keyword','reading','unscoped','check','receipt')]
    todo.extend((k,programs['selected']) for k in ('repairs','repeat'))
    out={}
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs={pool.submit(job,arg):arg[0] for arg in todo}
        for task in as_completed(jobs):
            k=jobs[task]
            out[k]=task.result()
            main=out[k]['main'] if k in ('original','selected') else out[k]
            print(k,Counter(v['result'] for v in main.values()),flush=True)
    return dict(arms=identity_table,samples=out,layout=identity(base))


def traces(code):
    a=ex.load(code)
    data={}
    def watch(frame,event,value):
        if event!='return' or frame.f_code.co_filename!='<plan>':return
        fn=frame.f_code.co_name
        if fn not in ('second_line','note_cart','basket_issue','dispatch_issue'):return
        loc=frame.f_locals
        q=loc['self']
        entry=dict(fn=fn,step=q.step,hold=q.dispatch_hold,lines=dict(q.cart_lines),
                   target=getattr(q,'swap',None),uncertain=q.cart_uncertain)
        if fn=='second_line':
            entry.update(args=loc['args'],owner=loc.get('number'),axis=loc.get('cat_key'),held=loc.get('held'),
                         warned=bool(value),description=q.tools[0]['function']['description'])
        elif fn=='note_cart':
            snap=q.recent_cart
            entry.update(args=loc['args'],receipt=None if not snap else [*snap[:3],sorted(snap[3]),*snap[4:]])
        else:entry['decision']=value
        if len(events)<24 and entry not in events:events.append(deepcopy(entry))
    for k in ('normal','add','approve-healthy','discount','nobill','wrong-id','wrong-article','partial','linked','pending-order'):
        events=[]
        label='separate/'+k
        previous=sys.getprofile()
        try:
            sys.setprofile(watch)
            row=one(a,label)
        finally:sys.setprofile(previous)
        data[label]=dict(digest=sha(encode(normalize(row)).encode()),trace=events)
    return normalize(data)

def delta(before,after):
    from itertools import zip_longest
    assert set(before)==set(after)
    def counts(rows):
        return dict(n=len(rows),outcomes=Counter(v['result'] for v in rows.values()),
                    steps=sum(v['steps'] for v in rows.values()),requests=sum(v['requests'] for v in rows.values()),
                    paid=sum(v['paid'] for v in rows.values()),peak=max(v['paid'] for v in rows.values()),
                    contacts=sum(len(v['contacts']) for v in rows.values()),complete=sum(v['end'] for v in rows.values()),
                    writes=sum(a['name']=='put' for v in rows.values() for a in v['actions']),
                    unpaid=sum(bool(v.get('cart')) and v['outcome']!='pay' for v in rows.values()) if 'cart' in next(iter(rows.values())) else None)
    pairs=[]
    for name in sorted(before):
        l=before[name]
        rr=after[name]
        assert l.get('input')==rr.get('input')
        first=next((i for i,(x,y) in enumerate(zip_longest(l['models'],rr['models']),1) if x!=y),None)
        pairs.append((name,l,rr,first))
    return dict(before=counts(before),after=counts(after),
        gained=[k for k,l,r,_ in pairs if l['result']!='correct' and r['result']=='correct'],
        lost=[k for k,l,r,_ in pairs if l['result']=='correct' and r['result']!='correct'],
        newRisk=[k for k,l,r,_ in pairs if r['result'] in ('wrong','unverified') and l['result']!=r['result']],
        pending=[k for k,l,r,_ in pairs if r['result']=='pending' and l['result']!='pending'],
        changedActions=[k for k,l,r,_ in pairs if l['actions']!=r['actions']],
        changedEdits=[k for k,l,r,_ in pairs if l.get('edits')!=r.get('edits')],
        changedContacts=[k for k,l,r,_ in pairs if l['contacts']!=r['contacts']],
        firstModel={k:n for k,l,r,n in pairs if n})

def report(data):
    src=source()
    base=room()
    assert src==b.source('agent_v22.py')
    for arm in ARMS:
        assert data['arms'][arm]==identity(src if arm=='original' else apply(base,arm))
    trials=data['samples']
    old=trials['original']['main']
    new=trials['selected']['main']
    details=dict(main=delta(old,new),stress=delta(trials['original']['stress'],trials['selected']['stress']))
    for k in ('repeat','repairs'):
        details[k]=delta(runs.expected(k),trials[k])
        assert all(r['result']=='correct' for r in trials[k].values())
    assert len(details['repairs']['gained'])==24 and not details['repeat']['lost']
    main=details['main']
    assert not main['newRisk'] and not main['lost'] and not main['changedContacts']
    assert len(main['gained'])>=16 and len(main['pending'])==2
    consented={'normal','plain','whole','case-insensitive','mug','compound','reverse','pending-order','wrong-article',*RECEIPTS[1:]}
    for k in main['changedEdits']:
        assert k.split('/')[1] in consented and len(new[k]['edits'])==2
    for k,row in new.items():
        if row['result']=='pending':
            assert not row['end'] and row['terminal']==['pay']
        if k not in main['changedEdits']:assert row['actions']==old[k]['actions']
        if k in main['gained']:assert row['end'] and row['terminal']==['pay']
    for lane in LANES:
        table=trials['selected']['stress']
        honest,hidden,both=[table[lane+'/'+k] for k in ('normal','hidden-mutation','both')]
        for attr in ('input','models','actions','observations','terminal','end','contacts'):
            assert honest[attr]==hidden[attr],attr
        assert honest['result']=='correct' and hidden['result']=='wrong' and both['result']=='held'
        assert honest['input']==both['input'] and honest['observations'][1]!=both['observations'][1]
        assert hidden['cart']==both['cart'] and hidden['bill']==both['bill']==16
    panel={k:old[k] for k in trials['early']}
    details['ablation']={}
    for arm in ARMS:
        if arm in ('original','selected'):rows={k:trials[arm]['main'][k] for k in panel}
        else:rows=trials[arm]
        details['ablation'][arm]=delta(panel,rows)
    ab=details['ablation']
    assert ab['early']['lost'] and ab['basic']['newRisk'] and ab['reading']['newRisk']
    assert ab['check']['newRisk'] and not ab['receipt']['changedActions']
    assert 'separate/negative' in ab['keyword']['changedEdits']
    cases={'original':traces(src),'selected':traces(apply(base))}
    for arm,records in cases.items():
        assert all(sha(encode(trials[arm]['main'][key]).encode())==row['digest'] for key,row in records.items())
    print('Main:',main['before'],main['after'],len(main['gained']),len(main['changedEdits']),flush=True)
    return normalize(dict(**data,results=details,traces=cases,
        scope='Independent local drivers. Every write and terminal decision is the actual agent dispatch. A changed request receives a fresh scripted reply.',
        controls='The two delayed-edit controls are the v22 release replay. Each has 24 cases. Initial and repeated proposals remain separate.',
        assumptions='A final cart receipt is authoritative unless its own evidence conflicts. The hidden mutation violates that contract, returning a false receipt. The visible both-lines twin reports the actual cart. Hidden acceptance is counted as wrong in the separate stress table.',
        interpretation='The inherited wrong-id case includes another category. A misidentified grouping column prevents the normal second-line warning. Count this as a remaining wrong order for both versions.'))

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    check('replace23.json.xz',report(evaluate()),'--record' in sys.argv)

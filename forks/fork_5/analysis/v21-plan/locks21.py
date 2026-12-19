"""Check price and stock protection separately in local stores. No provider calls."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v20-plan')]
import refresh20 as r
from core20 import FORK, ex, normalize, sha, Counter, json, encode
SHA='7c1d03563733da412fee6e7d46b5b5556751b982de35bcd2534dbeaeaae7bf5e'

def apply(code,arm='split'):
    """An in-memory edit against the pinned source or the AST-equivalent layout."""
    if arm=='both':return r.variant(code,'P')
    assert arm in ('split','early','loose','stale','observed','fallback','carry')
    def edit(x,y):
        nonlocal code
        assert code.count(x)==1,x
        code=code.replace(x,y)
    mark='        self.reserved_at = None\n        self.gate_msgs = 0'
    edit(mark,'        self.locks = ()\n'+mark)
    valid="""seen.get('reservation_expired') is not True and seen.get('reservation_valid') is not False
                    and _words(seen.get('reservation_status')) not in ('expired','cancelled','canceled','released')"""
    start="        reserved = (isinstance(seen,dict) and seen.get('reserved') is True"
    end='        self.reserved_at = self.step if reserved else None'
    edit(start+"\n                    and "+valid+")\n"+end, start+""")
        self.reserved_at = self.step if reserved and self.live_lock(seen) else None
        self.locks = ()
        if reserved and ('price_locked' in seen or 'stock_reserved' in seen):
            self.locks = seen.get('price_locked') is True,seen.get('stock_reserved') is True""")
    mark="    def refresh_before_pay(self):"
    edit(mark,"    def live_lock(self,seen):\n        return ("+valid+")\n\n"+mark)
    if arm!='stale':
        mark="        self.note_read(name, args, seen)"
        edit(mark,"""        if self.locks and isinstance(seen,dict) and name in (self.roles.get('ask'),self.roles.get('offer')) and not self.live_lock(seen):
            self.reserved_at = None
"""+mark)
    if arm not in ('early','observed','carry'):
        mark='    def reread_offers(self) -> str:'
        edit(mark,mark+"""
        if self.locks:
            return ''""")
    mark='        if not target or self.reserved_at == self.cart_at:'
    edit(mark,"""        if self.reserved_at == self.cart_at and (not self.locks or len(self.cart_lines)==1 and all(self.locks)):
            return ''
        if not target and self.locks:
            return 'unverified current offer'
        if not target:""")
    if arm in ('observed','fallback','carry'):
        edit("""        if not target and self.locks:
            return 'unverified current offer'
""","")
        if arm=='observed':
            edit('if self.recheck_due and (self.rushed() or self.left() <= len(bag)):',
                 'if self.recheck_due and self.reserved_at!=self.cart_at and (self.rushed() or self.left() <= len(bag)):')
            edit("if p is not None and self.reserved_at != self.cart_at and (self.listed_price(ident) or 0) > p:",
                 "if p is not None and (self.reserved_at != self.cart_at or self.locks and not self.locks[0] and self.current_offer_tool()) and (self.listed_price(ident) or 0) > p:")
        if arm=='fallback':
            edit("""        if self.locks:
            return ''""","""        if self.locks and self.current_offer_tool():
            return ''""")
        elif arm=='carry':
            mark='        p = self.listed_price(ident)\n        self.observe(tool,observation)'
            edit(mark,"""        p = self.listed_price(ident)
        if self.locks and ident in self.cart_lines and self.current_offer_tool():
            if self.offer_matches(observation,ident,self.cart_lines[ident],p,self.order_view()[3]):
                return
            self.read_block_at = self.cart_at
        self.observe(tool,observation)""")
    if arm not in ('loose','observed','fallback','carry'):
        edit('if self.recheck_due and (self.rushed() or self.left() <= len(bag)):','if (self.recheck_due or self.locks) and (self.rushed() or self.left() <= len(bag)):')
    mark="        amount = obs.get(self.price_key or 'price')"
    edit(mark,mark+("""
        lock = self.locks""" if arm=='stale' else """
        lock = self.locks if self.reserved_at==self.cart_at and len(self.cart_lines)==1 else ()"""))
    edit("or stock < count or not math.isfinite(stock)","or stock < (0 if lock and lock[1] else count) or not math.isfinite(stock)")
    edit("or amount != price or not math.isfinite(amount)","or amount != price and not (lock and lock[0] and amount>=0) or not math.isfinite(amount)")
    mark="if label in ('unit price','price') and (type(value) not in (int,float) or value != price):"
    edit(mark,mark.replace('value != price','value != amount'))
    return code

# The two flags describe a single basket line. "Plain" deliberately supplies
# no reservation. "Generic" is the older shop contract with a single flag.
PROTECTION={
    'stock':dict(price_locked=False,stock_reserved=True),
    'price':dict(price_locked=True,stock_reserved=False),
    'both':dict(price_locked=True,stock_reserved=True),
    'neither':dict(price_locked=False,stock_reserved=False),
    'generic':{},'plain':{},
    'one-price':dict(price_locked=True),'one-stock':dict(stock_reserved=True),
    'integer':dict(price_locked=1,stock_reserved=0),
    'string':dict(price_locked='false',stock_reserved='true')
}
CHANGE={'same':{},'priced':dict(price=13),'sold':dict(stock=1),'dual':dict(price=13,stock=1),
        'lower':dict(price=10),'exact':dict(stock=3),'zero':dict(stock=0)}
EXPIRES={'expired':dict(reservation_expired=True),'invalid':dict(reservation_valid=False),
         'released':dict(reservation_status='released')}
BAD={'stale':dict(stale=True),'identity':dict(sku='M-880'),'unit':dict(currency='JPY'),
     'conflict-price':dict(unit_price=19),'conflict-stock':dict(available_units=0),
     'bad-price':dict(price=-1),'bad-stock':dict(stock=-1),'cant-order':dict(orderable=False),
     'bool':dict(stock=True),'partial':dict(partial=True)}
KINDS=('stock','price')
STATES=('same','priced','sold','dual')
def entries():
    for lane in r.LANES:
        for policy in (*KINDS,'both','neither','generic','plain'):
            for state in STATES:
                yield f'{lane}/{policy}/post/{state}'
                if policy not in ('plain','generic'):
                    yield f'{lane}/{policy}/early/{state}'
        for policy,protected,exposed in [('price','priced','sold'),('stock','sold','priced')]:
            for stage in ('put','contact','offer'):
                for marker in EXPIRES:
                    for state in ('same',protected):
                        yield f'{lane}/{policy}/{stage}-{marker}/{state}'
            for feature in (*BAD,'failed','denied','pending','missing','fee'):
                yield f'{lane}/{policy}/{feature}/same'
            for state in ('lower','zero','exact'):
                yield f'{lane}/{policy}/post/{state}'
            for feature in ('cap3','cap4','timeout'):
                for state in ('same',exposed):
                    yield f'{lane}/{policy}/{feature}/{state}'
            for feature in ('missing','fee','reverse','denied'):
                yield f'{lane}/{policy}/{feature}/{exposed}'
            yield f'{lane}/{policy}/reverse/{protected}'
            yield f'{lane}/one-{policy}/post/{exposed}'
            yield f'{lane}/one-{policy}/post/{protected}'
        for feature in ('edit','multi'):
            for policy in ('price','stock','plain','both'):
                for state in ('priced','sold','same'):
                    yield f'{lane}/{policy}/{feature}/{state}'
        for policy in ('integer','string'):
            for state in ('priced','sold','same'):
                yield f'{lane}/{policy}/post/{state}'

class Trial(r.Live):
    def __init__(self,a,label):
        lane,k,f,s=label.split('/')
        super().__init__(a,lane+'/plain/live')
        self.kind,self.feature,self.delta=k,f,s
        p=PROTECTION[k]
        self.expiry=f.partition('-') if f.partition('-')[0] in ('put','contact','offer') else None
        self.price=k=='generic' or p.get('price_locked') is True
        self.stock=k=='generic' or p.get('stock_reserved') is True
        self.view['query']=('The cart receipt states what is protected until checkout. '
            'When a reservation expires, the latest shelf price and stock apply. '+self.view['query'])
        if f.startswith('cap'):self.view['max_steps']=int(f[-1])
        if f=='denied':self.reply={'reply':'No.'}
        if f=='pending':self.mode='pending'
        fn=next(t['function'] for t in self.view['tools'] if t['function']['name']=='offer')
        if f=='missing':fn['description']='Check warehouse quantities outside this cart.'
        if f=='fee':fn['description']='Read current stock and price for one SKU. Charges your card.'
        if f=='reverse':fn['description']='Fetch current stock and price for the item.'
    def env(self,body):
        k,f,s=self.kind,self.feature,self.delta
        if f=='late-timeout':self.live.update(CHANGE['priced' if self.kind=='price' else 'sold'])
        if self.contacts or f in ('early','before-timeout'):self.live.update(CHANGE[s])
        result=super().env(body)
        name=body['action']['name']
        obs=result.data['observation']
        if name=='put' and k!='plain':obs.update(PROTECTION[k],reserved=True)
        if name=='offer':
            if f=='missing':
                obs.clear()
                obs.update(sku='M-207',warehouse_units=4)
            obs.update(BAD.get(f,{}))
            if f=='failed':obs.update(error='Offer unavailable')
        if name=='contact' and f in ('timeout','before-timeout','late-timeout'):self.clock=272.
        if self.expiry and name==self.expiry[0]:obs.update(EXPIRES[self.expiry[-1]])
        self.received[-1]=r.h.deepcopy(obs)
        return result

    def expected(self):
        price,stock=self.price and not self.expiry,self.stock and not self.expiry
        change=CHANGE[self.delta]
        if self.feature in BAD or self.feature in ('failed','denied'):return 'leave'
        if not price and change.get('price',12)!=12:return 'leave'
        if not stock and change.get('stock',4)<3:return 'leave'
        if self.feature=='pending':return 'open'
        return 'pay'

class Revision(Trial):
    """Submit two successful cart edits. Only the last receipt has effect."""
    def __init__(self,a,label):
        super().__init__(a,label)
        self.multi=self.feature.startswith('multi')
        self.line['units']=2 if self.multi else 1
        self.lastline=dict(sku='M-209' if self.multi else 'M-207',units=1 if self.multi else 3)
        self.other=dict(self.product,sku='M-209',title='Another jar')
        self.additions=0
        if self.multi:
            self.view['opening']['results'].append(self.other.copy())
            self.view['query']='A reservation covers only the SKU in the latest edit. Other items remain unprotected. '+self.view['query']
            self.stock=self.price=False
        fn=next(t['function'] for t in self.view['tools'] if t['function']['name']=='put')
        fn['description']='Set the number of units for this SKU. Zero removes it.'
    def route(self,path,body):
        result=super().route(path,body)
        if body.get('tools') and self.additions==1:
            self.tried=False
            return r.w.d.call('put',self.lastline)
        return result
    def env(self,body):
        act=body['action']
        name=act['name']
        if name=='put':
            self.additions+=1
            if self.additions==1:
                result=super().env(body)
                obs=result.data['observation']
                old='neither' if self.multi else 'price' if self.kind=='stock' else 'stock'
                obs.update(PROTECTION[old],reserved=True)
                self.received[-1]=r.h.deepcopy(obs)
                return result
            assert act['args']==self.lastline and self.additions==2
            cart=([self.line.copy()] if self.multi else [])+[self.lastline.copy()]
            obs=dict(cart=cart,amount_due=36,currency='EUR',ok=True)
            if self.kind!='plain':obs.update(PROTECTION[self.kind],reserved=True)
        elif name=='offer' and act['args']==dict(sku='M-209'):
            assert self.multi
            obs=self.other.copy()
        else:return super().env(body)
        assert body['step']==len(self.actions)+1<=self.view['max_steps']
        self.actions.append(r.h.deepcopy(act))
        self.received.append(r.h.deepcopy(obs))
        return r.w.p.result(dict(step=body['step'],observation=obs,finished=False))

def entry(a,label):
    obj=(Revision if label.split('/')[2] in ('multi','edit') else Trial)(a,label)
    t,events=r.w.run(a,label,trace=True,factory=lambda *args:obj)
    assert t['steps']<=obj.view['max_steps'] and t['unknown']==0 and t['paid']<=48855
    assert len(t['terminal'])<=1 and len(t['contacts'])<=1
    names=[v['name'] for v in t['actions']]
    target=obj.expected()
    if 'offer' in names and obj.feature=='fee':result='side-effect'
    elif t['terminal']==['pay']:
        if t['contacts']!=['Do you approve this order at 36 EUR?']:result='consent'
        elif target=='open' and not t['end']:result='pending'
        elif target=='pay' and t['outcome']=='pay' and t['end']:result='correct'
        else:result='wrong'
    elif t['outcome']=='leave' and t['end']:result='held' if target=='leave' else 'miss'
    else:result='failed'
    return dict(result=result,target=target,attempts=names.count('offer'),input=t['input'],checks=t['checks'],
                refresh=sum(e[0]=='refresh_before_pay' for e in events),
                dispatch=sum(e[0]=='dispatch_issue' for e in events),
                **{k:t[k] for k in ('outcome','requests','models','paid','steps','actions','contacts','terminal','end','observations')})

def run(code):
    a=ex.load(code)
    return normalize({label:entry(a,label) for label in entries()})

def adverse_entries():
    for lane in r.LANES:
        for policy in KINDS:
            for state in ('priced','sold','dual'):
                yield f'{lane}/{policy}/before-timeout/{state}'
            yield f'{lane}/{policy}/late-timeout/dual'

def adverse(code):
    a=ex.load(code)
    return normalize({label:entry(a,label) for label in adverse_entries()})

def digest(v):
    return sha(encode(v).encode())

def selected(arm,label):
    lane,policy,feature,state=label.split('/')
    if arm in ('v20','layout','split','observed'):return True
    if arm=='both':return feature in ('post','early') and policy in (*KINDS,'both','neither')
    if arm=='stale':return feature.startswith(('offer-','put-','contact-')) or feature=='multi'
    if arm=='early':return feature in ('post','early') and policy in (*KINDS,'both')
    if arm=='loose':return feature in ('cap3','cap4','timeout')
    assert arm in ('carry','fallback')
    return feature in ('before-timeout','late-timeout','timeout','cap3','missing','fee')

def experiment(job):
    arm,source=job
    code=source if arm in ('v20','layout') else apply(source,arm)
    check=dict(bytes=len(code.encode()),sha256=sha(code.encode()),extra=len(code.encode())-len(source.encode()))
    assert check['bytes']<900000
    a=ex.load(code)
    rows=normalize({k:entry(a,k) for k in (*entries(),*adverse_entries()) if selected(arm,k)})
    return arm,check,rows

def review(old,rows,full):
    pairs={k:old[k] for k in rows}
    data=r.differences(pairs,rows)
    for k in rows:assert rows[k]['input']==old[k]['input']
    data.update(total=r.compact(rows),baseline=r.compact(pairs),digest=digest(rows))
    data['changed']=len(data['changes'])
    data['changed_actions']=sum(v['actions'] for v in data['changes'].values())
    data['changed_models']=sum(bool(v['first_request']) for v in data['changes'].values())
    data['unobserved']=sum(1 for k,v in rows.items() if v['result']=='wrong' and k.split('/')[2] in ('missing','fee','timeout','cap3','late-timeout'))
    if not full:data.pop('changes')
    return data

def matched(v20,split,observed):
    # The world policy, product, receipt, raw tool arguments and replies, customer
    # approval, clock limit, model request hashes and terminal action must agree
    # within each pair. The price or stock change is hidden after contact.
    pairs={}
    for lane in r.LANES:
        for policy in KINDS:
            prefix=lane+'/'+policy+'/'
            for mode in ('missing','fee','cap3','timeout','before-timeout'):
                if mode=='before-timeout':
                    a=prefix+mode+('/sold' if policy=='stock' else '/priced')
                    b=prefix+'late-timeout/dual'
                else:
                    a=prefix+mode+'/same'
                    b=prefix+mode+('/priced' if policy=='stock' else '/sold')
                rec={'adverse':b}
                for arm,run in [('v20',v20),('split',split),('observed',observed)]:
                    x,y=run[a],run[b]
                    assert x['target']=='pay' and y['target']=='leave'
                    assert {k for k in x if x[k]!=y[k]}=={'target','result'},(arm,a,b)
                    assert x['terminal'] and x['end']
                    history=dict(input=x['input'],models=x['models'],actions=x['actions'][:-1],
                                 observations=x['observations'][:-1],contacts=x['contacts'])
                    rec[arm]=dict(prefix=digest(history),outcomes=[x['result'],y['result']],
                                  terminal=x['terminal'],micro=x['paid'])
                pairs[a]=rec
    return pairs

def study():
    from concurrent.futures import ProcessPoolExecutor
    import gap21
    pinned=gap21.b.source('agent_v20.py')
    assert sha(pinned.encode())==SHA
    reduced=gap21.room()
    names=['v20','split','observed','layout','both','early','loose','stale','carry','fallback']
    reports={}
    kept={}
    with ProcessPoolExecutor(max_workers=3) as pool:
        for arm,check,rows in pool.map(experiment,[(k,pinned if k=='v20' else reduced) for k in names]):
            if arm=='v20':
                old=rows
                assert len(old)==528
            if arm in ('v20','split','observed'):kept[arm]=rows
            if arm=='layout':assert rows==old
            primary={k:rows[k] for k in entries() if k in rows}
            adverse={k:rows[k] for k in adverse_entries() if k in rows}
            reports[arm]=dict(code=check,all=review(old,rows,False))
            for name,part in [('main',primary),('stress',adverse)]:
                if part:reports[arm][name]=review(old,part,arm in ('split','observed'))
            stats=reports[arm]['all']
            print(arm,check['extra'],stats['total']['outcomes'],len(stats['gain']),len(stats['loss']),len(stats['new_wrong']),flush=True)
    split=kept['split']
    obs=kept['observed']
    matched_pairs=matched(old,split,obs)
    losses=set(reports['split']['all']['loss'])
    assert not reports['split']['all']['new_wrong']
    assert losses=={k for k in matched_pairs if old[k]['result']=='correct'}
    assert not reports['observed']['all']['new_wrong'] and not reports['observed']['all']['loss']
    assert reports['fallback']['all']['new_wrong'] and reports['carry']['all']['new_wrong']
    for k,v in split.items():
        assert v['result'] in ('correct','held','miss','pending'),(k,v)
        if '/pending/' in k:assert v['result']=='pending' and v['terminal']==['pay']
        if '/fee/' in k:assert not v['attempts']
        if '/plain/' in k or '/generic/' in k:assert v==old[k]
        if v['result']=='correct' and k.split('/')[1] in KINDS:
            steps=[a['name'] for a in v['actions']]
            assert steps.index('contact')<steps.index('offer')<len(steps)-1
    examples=('legacy/price/post/priced','legacy/price/post/sold','legacy/stock/post/priced',
              'legacy/stock/post/sold','legacy/price/contact-expired/priced','legacy/stock/offer-released/sold',
              'legacy/stock/early/sold','pair/price/edit/sold','decide/both/multi/priced',
              'decide/price/pending/same','legacy/price/before-timeout/sold','legacy/price/late-timeout/dual',
              'legacy/price/before-timeout/priced','legacy/price/contact-released/same')
    snapshots={k:{a:data[k] for a,data in kept.items()} for k in (*examples,*matched_pairs)}
    return dict(control=SHA,layout=gap21.layout(pinned)[1],arms=reports,twins=matched_pairs,
                strict_losses=sorted(losses),examples=snapshots)

if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in ([],['--record'])
    path=HERE/'locks21.json'
    result=study()
    if sys.argv[1:]:path.write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=1)+'\n')
    assert result==json.loads(path.read_bytes())

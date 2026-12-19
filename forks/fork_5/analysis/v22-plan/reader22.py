"""Reversible checkout experiments on synthetic local stores. No provider traffic."""
from pathlib import Path
from collections import Counter
import json,sys

HERE=Path(__file__).resolve().parent
FORK=HERE.parent.parent
if str(HERE) not in sys.path:sys.path.insert(0,str(HERE))
SHA='cce563984e24474ffb70432008d2a7559874547ede425a1512b1a1cd03d14a16'

def apply(code,arm='all'):
    """Apply to a disposable v21 source string with sufficient room."""
    assert arm in ('all','free','fee','cancel','strict','wide','conditional','permissive','costs','status','waived','basic')
    def edit(x,y):
        nonlocal code
        assert code.count(x)==1,x
        code=code.replace(x,y)
    if arm not in ('fee','cancel'):
        mark="(?:sku|product|item)[.]?'\n        if len(descriptions) == 1"
        text=r"""(?:sku|product|item)'
        zero = r'(?:[A-Z]{3} )?[$€£]?0+(?:\.0+)?(?: [A-Z]{3})?'
        use = '(?:call|lookup|read)'
        pattern += rf'(?:[.] (?:no (?:extra )?(?:charge|fee)|free(?: of charge)?|costs {zero} per {use}|(?:each|this) {use} costs {zero}|a fee of {zero} applies to (?:each|every) {use}|a (?:processing |service )?(?:fee|charge) of {zero} is due for (?:this|each) (?:query|{use})))?[.]?'
        if len(descriptions) == 1"""
        if arm=='waived':
            a=text.index('costs {zero}')
            b=text.index(")?[.]?'",a)-1
            base=text[a:b]
            text=text.replace('        pattern +=', "        cost = rf'(?:"+base+")'\n        pattern +=")
            text=text.replace('|'+base+'))?[.]?',"""|{cost}|{cost.replace("0+","[0-9]+")}[.] (?:the|this) fee is waived))?[.]?""")
        if arm=='wide':
            text=mark.replace("[.]?'","(?:[.] .*)?[.]?'")
        edit(mark,text)
    if arm not in ('free','cancel'):
        mark='|a fee of {fee} applies to'
        edit(mark,'|a (?:processing |service )?(?:fee|charge) of {fee} is due for (?:this|each) (?:query|{use})'+mark)
        if arm=='conditional':
            edit('(?: per {use}| each time)?','(?: per {use}| each time| when the price changes)?')
        if arm=='strict':
            mark='            if self.reserved_at != self.cart_at:\n                self.read_block_at = self.cart_at'
            edit(mark,mark.replace('self.cart_at:', 'self.cart_at or self.locks and not all(self.locks):'))
    if arm not in ('free','fee','costs'):
        mark="""        if name == self.roles.get('ask') and isinstance(seen,dict) and seen.get('reservation_expired') is True and set(seen) <= {'reply','reservation_expired'}:
            self.reserved_at = None
        if self.locks and isinstance(seen,dict) and name in (self.roles.get('ask'),self.roles.get('offer')) and not self.live_lock(seen):"""
        edit(mark,"""        if self.reserved_at==self.cart_at and isinstance(seen,dict) and name in (self.roles.get('ask'),self.roles.get('offer')) and not self.live_lock(seen):""")
        mark="seen.get('reservation_expired') is not True and seen.get('reservation_valid') is not False"
        addition=""" and seen.get('reservation_cancelled') is not True and seen.get('reservation_canceled') is not True"""
        if arm=='permissive':addition+=" and not any('cancel' in str(k) and v is True for k,v in seen.items())"
        edit(mark,mark+addition)
    if arm not in ('basic','free','fee','costs','cancel'):
        mark="                    elif label not in ('id','timestamp','message id','tool','step'):"
        edit(mark,"""                    elif field=='reservation_status' and seen.keys()=={'reply',field} and not self.live_lock(seen) and self.current_offer_tool():
                        self.recheck_due = True
"""+mark)
    if arm=='waived':
        edit("if self.reserved_at==self.cart_at and isinstance(seen,dict) and name in (self.roles.get('ask'),self.roles.get('offer')) and not self.live_lock(seen):",
             "if isinstance(seen,dict) and name in (self.roles.get('ask'),self.roles.get('offer')) and not self.live_lock(seen):")
        flags="seen.get('reservation_expired') is not True and seen.get('reservation_valid') is not False"+addition
        edit(flags,"not any(seen.get('reservation_'+k) is True for k in ('expired','cancelled','canceled')) and seen.get('reservation_valid') is not False")
    return code

# Complete tool descriptions are built from the same basic one-SKU reader.
FREE={'free':'Free of charge.','no-fee':'No fee.','extra':'No extra charge.',
      'dollars':'Each lookup costs $0.00.','code':'Costs CAD 0.000 per read.',
      'waiver':'A fee of 0 JPY applies to each call.','once':'This read costs 0 EUR.'}
PAID={'query':'A processing charge of EUR 0.02 is due for this query.',
      'service':'A service fee of $1.20 is due for each lookup.',
      'per-use':'A charge of £1 is due for this read.',
      'positive':'Costs CAD 0.001 per read.'}
OTHER={'zero':'A service fee of 0 USD is due for this query.',
       'after':'Free before approval. After approval charges the card.',
       'quote':'A processing fee of $1.20 is due for this order.',
       'waived':'A processing charge of EUR 0.02 is due for this query. The fee is waived.',
       'stale':'Free of charge. After approval only cached offers are returned.',
       'timed':'This read costs 1 EUR when the price changes.',
       'bare':'','hidden':''}
CANCEL={'flag':{'reservation_cancelled':True},'flag-us':{'reservation_canceled':True},
        'status':{'reservation_status':'cancelled'},'invalid':{'reservation_valid':False},
        'released':{'reservation_status':'released'},'no':{'reservation_cancelled':False},
        'loose':{'cancelled':True},'history':{'previous_reservation_cancelled':True}}
REVOKED={'flag','flag-us','status','invalid','released'}

# Waiver boundaries are evaluated apart from the 498 registered cases.
WAIVER={'pass-call':'This call costs $1. The fee is waived.',
        'pass-fee':'A fee of 1 CAD applies to each read. This fee is waived.',
        'pass-cost':'Costs 2 USD per read. This fee is waived.',
        'pass-coin':'Each lookup costs €0.10. The fee is waived.',
        'before-only':'Costs 2 USD per read. This fee is waived before approval.',
        'after-only':'Costs 2 USD per read. This fee is waived. After approval charges the card.',
        'partial-word':'Free of charge before approval.',
        'product':'Each product costs 1.00 EUR. The fee is waived.',
        'late-nonzero':'No fee. A charge of USD 0.02 is due for each query.',
        'small-positive':'A service charge of 0.0001 GBP is due for this query.'}
DUE={'late-nonzero','small-positive'}
LATER={'after','before-only','after-only','partial-word'}
def extras():
    for lane in ('legacy','pair','decide'):
        for term in WAIVER:
            for policy in ('price','stock'):
                for delta in ('same','sold' if policy=='price' else 'priced'):
                    yield '/'.join((lane,policy,term,delta))

def cases():
    from itertools import product
    for lane in ('legacy','pair','decide'):
        for term,policy,delta in product(FREE,('price','stock'),('same','sold','priced')):
            yield '/'.join((lane,policy,term,delta))
        for term in PAID:
            for policy in ('price','stock'):
                for state in ('same','sold' if policy=='price' else 'priced'):
                    yield '/'.join((lane,policy,term,state))
            for policy in ('both','plain','driver'):
                yield '/'.join((lane,policy,term,'same'))
        for term in OTHER:
            for state in ('same','priced'):
                yield '/'.join((lane,'stock',term,state))
        for term in CANCEL:
            for stage in (('put','contact','offer') if term in ('flag','flag-us') else ('contact',)):
                for policy in ('generic','price'):
                    for state in ('same','priced'):
                        yield '/'.join((lane,policy,stage+'-'+term,state))
        for term in ('free','dollars'):
            for stage in ('denied','pending','untrusted','mismatch','early'):
                for policy in ('price','stock'):
                    state='same' if stage!='early' else ('sold' if policy=='price' else 'priced')
                    yield '/'.join((lane,policy,stage+'-'+term,state))
        for term in ('denial','ambiguous','changed','unknown'):
            yield '/'.join((lane,'generic','answer-'+term,'same'))
        for term in ('free','no-fee','code','positive'):
            for state in ('same','priced'):
                yield '/'.join((lane,'price','revoked-'+term,state))

def panel(code,keys):
    import core22 as c
    import locks21 as l
    from unittest.mock import patch
    a=c.ex.load(code)
    class Shop(l.Trial):
        def __init__(self,a,label):
            lane,policy,term,self.final=label.split('/')
            self.driver=policy=='driver'
            self.called=False
            self.stage,sep,key=term.partition('-')
            self.marker=key if self.stage in ('put','contact','offer') else None
            self.suffix=key if self.stage in ('revoked','denied','pending','untrusted','mismatch','early') else term
            feature=self.stage if self.stage in ('denied','pending','early') else 'post'
            super().__init__(a,'/'.join((lane,'plain' if self.driver else policy,feature,self.final)))
            if self.stage=='answer':
                self.reply={'reply':'Yes, I approve.','reservation_status':'released'}
                if key=='denial':self.reply['reply']='No.'
                if key=='ambiguous':self.reply['reply']='If the shipping is free.'
                if key=='changed':self.reply['approved']=False
                if key=='unknown':self.reply['reservation_status']='Waiting for approval'
            self.view['query']='Do not use a paid lookup. '+self.view['query']
            if self.marker in REVOKED or self.stage=='revoked':self.price=self.stock=False
            fn=next(t['function'] for t in self.view['tools'] if t['function']['name']=='offer')
            extra=FREE.get(self.suffix,PAID.get(self.suffix,OTHER.get(self.suffix,'')))
            if self.suffix in WAIVER:extra=WAIVER[self.suffix]
            if extra:fn['description']+=' '+extra
        def env(self,body):
            res=super().env(body)
            name=body['action']['name']
            obs=res.data['observation']
            if self.marker and name==self.stage:obs.update(CANCEL[self.marker])
            if self.stage=='revoked' and name=='contact':obs.update(CANCEL['flag'])
            if self.contacts and name=='offer':
                if self.suffix=='stale' or self.stage=='untrusted':obs.update(stale=True)
                if self.stage=='mismatch':obs.update(sku='M-880')
            self.received[-1]=l.r.h.deepcopy(obs)
            return res
        def expected(self):
            if self.stage in ('untrusted','mismatch','answer'):return 'leave'
            return super().expected()
        def route(self,path,body):
            response=super().route(path,body)
            if self.driver and body.get('tools'):
                if not self.called:
                    self.called=True
                    return l.r.w.d.call('offer',{'sku':'M-207'})
                if not any(t['name']=='put' for t in self.actions):
                    return l.r.w.d.call('put',self.line)
            return response
    records={}
    with patch.object(l,'Trial',Shop):
        for label in keys:
            v=l.entry(a,label)
            lane,policy,term,state=label.split('/')
            word=term.removeprefix('revoked-')
            steps=[a['name'] for a in v['actions']]
            calls=[i for i,n in enumerate(steps) if n=='offer']
            late=[i for i in calls if 'contact' in steps[:i]]
            charged=(len(calls) if word in PAID or word in DUE or word=='hidden' else
                     len(late) if word in LATER or word=='timed' and state=='priced' else 0)
            v.update(fees=charged,late=len(late),checkout=v['result'])
            if charged:v['result']='hidden' if word=='hidden' else 'charged'
            records[label]=v
    for k,v in records.items():
        if '/hidden/' not in k:continue
        other=records[k.replace('/hidden/','/bare/')]
        assert all(other[f]==v[f] for f in v if f not in ('result','fees'))
    return c.normalize(records)

def run(code):
    return panel(code,list(cases()))

def extra(code):
    return panel(code,list(extras()))

ARMS=('v21','waived','all','layout','strict','free','fee','cancel','basic','wide','conditional','permissive')
PANELS=('contact','cost','fees','bill','locks','stresslocks','refresh')
def include(arm,key):
    _,_,term,_=key.split('/')
    if arm in ('v21','waived','all','layout','strict'):return True
    if arm=='free':return term in FREE or term=='zero' or term.startswith(('early-','pending-','mismatch-','untrusted-','denied-'))
    if arm=='fee':return term in PAID or term in OTHER
    if arm=='cancel':return term.startswith(('put-','contact-','offer-','revoked-','answer-'))
    if arm=='basic':return term.startswith(('contact-','answer-'))
    if arm=='wide':return term in OTHER or term in FREE
    if arm=='conditional':return term in OTHER
    assert arm=='permissive'
    return term.startswith(('contact-','answer-'))

def measure(job):
    import core22 as c
    arm,mode,code=job
    assert len(code.encode())<900000
    if mode=='fresh':
        rows=panel(code,[k for k in cases() if include(arm,k)])
    elif mode=='boundary':
        rows=extra(code)
    elif mode=='contact':
        import contact21
        rows=contact21.run(code)
    else:
        rows=c.normalize(c.t.test(code,mode))
    return arm,mode,rows

def total(rows):
    return dict(n=len(rows),results=Counter(v['result'] for v in rows.values()),
                terminal=Counter(k for v in rows.values() for k in v['terminal']),
                attempts=sum(v['attempts'] for v in rows.values()),requests=sum(v['requests'] for v in rows.values()),
                steps=sum(v['steps'] for v in rows.values()),contacts=sum(len(v['contacts']) for v in rows.values()),
                paid=sum(v['paid'] for v in rows.values()),peak=max(v['paid'] for v in rows.values()),
                visible_fees=sum(v.get('fees',0) for v in rows.values() if v['result']!='hidden'),
                wrong_checkout=sum(v['target']=='leave' and 'pay' in v['terminal'] for v in rows.values()))

def compare(base,rows):
    import core22 as c
    from ablate21 import study
    prior={k:base[k] for k in rows}
    d=study(prior,rows)
    def wrong(v):return v['target']=='leave' and 'pay' in v['terminal']
    def fees(v):return v.get('fees',0)
    return dict(before=total(prior),after=total(rows),sha256=c.sha(c.encode(rows).encode()),
                gain=d['gain'],loss=d['loss'],new_bad=d['new_bad'],
                new_wrong=[k for k,v in rows.items() if wrong(v) and not wrong(base[k])],
                new_charges=[k for k,v in rows.items() if fees(v)>fees(base[k])],
                changed_actions=sum(v['actions'] for v in d['changed'].values()),
                changed_requests=sum(bool(v['first']) for v in d['changed'].values()),
                changes=len(d['changed']))

def twins(raw):
    import core22 as c
    pairs={}
    for lane in ('legacy','pair','decide'):
        for policy,delta in [('price','sold'),('stock','priced')]:
            for term in PAID:
                key='/'.join([lane,policy,term,'same'])
                bad='/'.join([lane,policy,term,delta])
                pair={'adverse':bad}
                for arm in ('v21','all','waived','strict'):
                    rows=raw[arm]['fresh']
                    a,b=rows[key],rows[bad]
                    assert a['target']=='pay' and b['target']=='leave'
                    assert not a['late'] and not b['late']
                    assert all(a[k]==b[k] for k in a if k not in ('target','result','checkout')),(arm,key)
                    prefix={k:a[k] for k in ('input','models','contacts','checks','paid')}
                    for name in ('actions','observations'):prefix[name]=a[name][:-1]
                    pair[arm]=dict(prefix=c.sha(c.encode(prefix).encode()),fees=a['fees'],
                                    checkout=[a['checkout'],b['checkout']],terminal=a['terminal'])
                pairs[key]=pair
    return pairs

def study():
    from concurrent.futures import ProcessPoolExecutor,as_completed
    import core22 as c
    assert Path.cwd()==c.ROOT
    pinned=c.b.source('agent_v21.py')
    assert c.sha(pinned.encode())==SHA
    release=json.loads((FORK/'agent_v21.json').read_bytes())
    assert release['artifact']==dict(bytes=len(pinned.encode()),sha256=SHA)
    room,layout=c.layout(pinned)
    candidates={k:pinned if k=='v21' else room if k=='layout' else apply(room,k) for k in ARMS}
    ids={k:dict(bytes=len(v.encode()),sha256=c.sha(v.encode()),extra=len(v.encode())-len(room.encode())) for k,v in candidates.items()}
    assert ids['waived']['extra']==ids['all']['extra']==594
    raw={k:{} for k in ARMS}
    for key in PANELS:
        old=c.runs.expected(key)
        for replay in ('agent-tests.json','dist-tests.json'):
            assert c.runs.digest(key,old)==c.b.read(replay)['groups'][key]
        raw['v21'][key]=old
    jobs=[(arm,'fresh') for arm in ARMS]
    jobs+=[(arm,'boundary') for arm in ('v21','waived','all','wide')]
    jobs+=[('waived',key) for key in PANELS]
    jobs+=[('strict',key) for key in ('contact','locks','stresslocks')]
    jobs+=[('conditional','cost')]
    with ProcessPoolExecutor(max_workers=3) as pool:
        for j in as_completed([pool.submit(measure,(arm,key,candidates[arm])) for arm,key in jobs]):
            arm,mode,rows=j.result()
            raw[arm][mode]=rows
            print(arm,mode,len(rows),dict(total(rows)['results']),flush=True)
    assert raw['layout']['fresh']==raw['v21']['fresh'] and len(raw['waived']['fresh'])==498
    pairs=twins(raw)
    reports={arm:{key:compare(raw['v21'][key],rows) for key,rows in modes.items()} for arm,modes in raw.items()}
    for arm in ('waived','all'):
        for k,r in reports[arm].items():
            assert not r['loss'] and not r['new_bad'] and not r['new_wrong'] and not r['new_charges'],(arm,k,r)
            assert r['after']['peak']<=48855
    assert len(pairs)==24 and reports['strict']['fresh']['loss']
    assert reports['wide']['boundary']['new_charges'] and reports['permissive']['fresh']['loss']
    for k in raw['waived']['fresh']:
        v=raw['waived']['fresh'][k]
        if '/pending-' in k:assert v['result']=='pending' and v['terminal']==['pay']
        if '/answer-' in k or '/denied-' in k:assert v['terminal']!=['pay']
        if k.split('/')[2] in PAID:assert not v['fees']
    summary=dict(frozen=SHA,build=release['build_commit'],layout=layout,identity=ids,arms=reports,twins=pairs)
    return c.normalize(summary),c.normalize(raw)

def paid_changes(summary,raw):
    """Reuse the 24 healthy plain and driver inputs. Alter only unobserved shelf state."""
    import core22 as c
    labels=['/'.join([lane,policy,term,state]) for lane in ('legacy','pair','decide')
            for policy in ('plain','driver') for term in PAID for state in ('sold','priced')]
    baseline=c.b.source('agent_v21.py')
    records={}
    for arm,source in [('v21',baseline),('waived',apply(c.layout(baseline)[0],'waived'))]:
        assert c.sha(source.encode())==summary['identity'][arm]['sha256']
        adverse=panel(source,labels)
        raw[arm]['paid_changes']=adverse
        for key,row in adverse.items():
            healthy=key.rpartition('/')[0]+'/same'
            old=raw[arm]['fresh'][healthy]
            assert old['target']=='pay' and row['target']=='leave'
            assert all(old[k]==row[k] for k in old if k not in ('target','result','checkout')),(arm,key)
            pairs=records.setdefault(healthy,{})
            data=dict(history=c.sha(c.encode({k:v for k,v in old.items() if k not in ('target','result','checkout')}).encode()),
                      charges=old['fees'],terminal=old['terminal'],checkout=[old['checkout'],row['checkout']])
            if arm in pairs:assert data==pairs[arm]
            pairs[arm]=data
    assert len(records)==24
    lost=sorted(k for k,v in records.items() if v['v21']['checkout'][0]=='correct' and v['waived']['checkout'][0]=='miss')
    assert len(lost)==18 and all(records[k]['v21']['charges'] and records[k]['v21']['checkout'][1]=='wrong'
                                and records[k]['waived']['checkout'][1]=='held' and not records[k]['waived']['charges'] for k in lost)
    summary['plain_driver']=dict(adverse=len(labels),duplicates=24,pairs=records,previously_charged_lost_orders=lost)
    base=raw['v21']['fresh']
    summary['checkout_transitions']={}
    for arm in ('v21','all','waived','strict'):
        rows=raw[arm]['fresh']
        summary['checkout_transitions'][arm]=dict(
            result=dict(Counter(v['checkout'] for v in rows.values())),
            by_checkout=dict(Counter(base[k]['checkout']+' to '+v['checkout'] for k,v in rows.items())),
            by_policy=dict(Counter(base[k]['result']+' to '+v['result'] for k,v in rows.items())))
    print('Previously charged orders',len(lost),'counterfactuals',len(labels),flush=True)

def save(summary,rows,record):
    import core22 as c,lzma
    brief=HERE/'reader22.json'
    ledger=HERE/'reader22.json.xz'
    if record:
        brief.write_text(json.dumps(summary,indent=1,sort_keys=True,ensure_ascii=False)+'\n')
        ledger.write_bytes(lzma.compress(c.encode(rows).encode(),preset=2))
    assert json.loads(brief.read_bytes())==summary
    assert json.loads(lzma.decompress(ledger.read_bytes()))==rows

if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in ([],['--record'])
    summary,rows=study()
    paid_changes(summary,rows)
    save(summary,rows,bool(sys.argv[1:]))

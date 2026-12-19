"""Replay approval-dependent lookups and price snapshots through the local entrypoint."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core23 import *

def apply(code,arm='selected'):
    assert arm in ('selected','phase','retry','reject','wide','conditional','timing','unchanged','receipt','direct','blind','no-lock','both','proof','guarded')
    if arm=='unchanged':return code
    def edit(x,y):
        nonlocal code
        assert code.count(x)==1,x
        code=code.replace(x,y)
    if arm=='guarded':
        code=apply(code,'proof')
        mark='    def current_offer_tool(self):'
        edit(mark,r"""    def later_only(self,d):
        return re.search(self.late_read+'[.]?$',d.strip(),re.I) and not re.search(r'costs 0+(?:\.0+)? ',d,re.I)

"""+mark)
        k="return tool,field,'. ' in descriptions[0].strip()"
        edit(k,k+",self.later_only(descriptions[0])")
        edit("re.search(self.late_read+'[.]?$',d:=str(f.get('description')),re.I)","self.later_only(d:=str(f.get('description')))")
        edit('tool,field,free = target','tool,field,free,_ = target')
        k='self.recheck_due and self.reserved_at!=self.cart_at and (self.rushed() or self.left() <= len(bag))'
        edit(k,'(target[3] or self.recheck_due and self.reserved_at!=self.cart_at) and (self.rushed() or self.left() <= len(bag))')
        return code
    mark='    def current_offer_tool(self):'
    if arm not in ('retry','reject'):
        edit(mark,r"""    late_read = r'(?:costs \d+(?:\.\d+)? [A-Z]{3} per read before approval[.] free|cached before approval[.] current and free) after approval'

"""+mark)
        word='(?:the|this) fee is waived))?[.]?'
        edit(word,'(?:the|this) fee is waived|{self.late_read}))?[.]?')
        mark="        if name == self.roles.get('offer') and any(f['name']==name and re.search("
        edit(mark,"""        if name==self.roles.get('offer') and not (self.quote_check and self.approval_due()) and any(
                t['function']['name']==name and re.search(self.late_read+'[.]?$',str(t['function'].get('description')),re.I) for t in self.tools):
            return None
"""+mark)
        if arm in ('receipt','direct','both','proof'):
            new="""        if name==self.roles.get('offer') and any(f['name']==name and (
                re.search(self.late_read+'[.]?$',d:=str(f.get('description')),re.I) and not (self.quote_check and self.approval_due())
                or self.msg_used and d.lower().endswith('. after approval charges the card.')) for f in (t['function'] for t in self.tools)):
            return None
"""
            if arm=='receipt':
                new=new.replace(" and not (self.quote_check and self.approval_due())\n                or self.msg_used and d.lower().endswith('. after approval charges the card.')"," and not (self.quote_check and self.approval_due())")
            if arm!='direct':
                new=new.replace('self.quote_check and self.approval_due()',"""any(k==self.gate_key('order') and self.approval_step(p) and p['step'] in steps for k,steps in self.receipts.values() for p in self.duties('order'))""")
            edit("""        if name==self.roles.get('offer') and not (self.quote_check and self.approval_due()) and any(
                t['function']['name']==name and re.search(self.late_read+'[.]?$',str(t['function'].get('description')),re.I) for t in self.tools):
            return None
""",new)
        if arm=='conditional':
            edit('(?: per {use}| each time)?','(?: per {use}| each time| when the price changes)?')
        if arm=='timing':
            edit('self.quote_check and self.approval_due()','self.quote_check')
    if arm not in ('phase','timing','conditional'):
        edit("            return tool, field","            return tool,field,'. ' in descriptions[0].strip()")
        edit('        tool,field = target','        tool,field,free = target')
        mark='    def refresh_before_pay(self):'
        edit(mark,"""    def old_quote(self,r):
        v=r and r.get('observation')
        return isinstance(v,dict) and v.get(self.id_key)==self.quote_check[0] and (any(v.get(k) is True for k in ('stale','offer_stale','quote_stale')) or v.get('offer_current') is False)

"""+mark)
        mark='                result = self.act(tool,args)\n            finally:\n                self.quote_check = None'
        inject="""                result = self.act(tool,args)
                if self.old_quote(result):
                    result=self.act(tool,args) if free and self.left()>1 and not (self.rushed() or self.broke or self.finished) else None
                    if self.old_quote(result):result=None
            finally:
                self.quote_check = None"""
        edit(mark,inject)
        if arm=='reject':
            edit(inject,mark.replace('\n            finally:',"""
                if self.old_quote(result):
                    result = None
            finally:"""))
        if arm=='blind':
            edit('if free and self.left()>1','if self.left()>1')
        if arm=='no-lock':
            edit('and v.get(self.id_key)==self.quote_check[0] and (any(v.get(k)','and (any(v.get(k)')
        if arm in ('receipt','direct','both','proof'):
            edit('if free and self.left()>1 and not (self.rushed() or self.broke or self.finished) else None','if free and self.left()>1 and not self.rushed() else None')
        if arm=='proof':
            start=code.index('    def old_quote(self,r):')
            end=code.index('    def refresh_before_pay(self):',start)
            edit(code[start:end],'')
            start=code.index('                result = self.act(tool,args)',code.index('    def refresh_before_pay(self):'))
            end=code.index('            finally:',start)
            edit(code[start:end],"""                for _ in (1,2):
                    result=self.act(tool,args)
                    v=result and result.get('observation')
                    if not (isinstance(v,dict) and v.get(self.id_key)==ident and (any(v.get(k) is True for k in ('stale','offer_stale','quote_stale')) or v.get('offer_current') is False)):break
                    result=None
                    if not free or self.left()<2 or self.rushed():break
""")
        if arm=='wide':
            edit("('stale','offer_stale','quote_stale')","('stale','offer_stale','quote_stale','cached')")
    return code

# Store-side settlement and authorization are independent of the model hints.
LATER={'paid':'Costs 1 EUR per read before approval. Free after approval.',
       'coin':'Costs 0.25 CHF per read before approval. Free after approval.',
       'old':'Cached before approval. Current and free after approval.'}
OTHER={'change':'This read costs 1 EUR when the price changes.',
       'after':'Free before approval. After approval charges the card.',
       'members':'Costs 1 EUR per read before approval. Free after approval for members.',
       'order':'Costs 1 EUR per order before approval. Free after approval.',
       'undated':'Cached before approval. Current after approval.',
       'late-fee':'Free of charge before approval.',
       'duty':'Costs 2 USD per read.',
       'zero':'Costs 0 EUR per read before approval. Free after approval.',
       'fixed':'Free of charge.',
       'plain':'','hidden':''}
STALE={'stale':{'stale':True},'flag':{'offer_stale':True},
       'quote':{'quote_stale':True},'current':{'offer_current':False}}
SAFE={'cache-ok':{'cached':True,'offer_current':True},
      'negative':{'quote_stale':False,'offer_stale':False},
      'history':{'previous_offer_stale':True},'clock':{'trace':{'timestamp':5}}}
LIMITED=('forever','short','unknown','hidden-retry','foreign','timeout','expired','fail')
def cases():
    from itertools import product
    for lane in ('legacy','pair','decide'):
        for policy,term,state in product(('price','stock','plain','both'),LATER,('same','sold','priced')):
            yield f'{lane}/{policy}/{term}/{state}'
        for policy in ('price','stock'):
            exposed='priced' if policy=='stock' else 'sold'
            for term in OTHER:
                for state in ('same',exposed):
                    yield f'{lane}/{policy}/{term}/{state}'
            for term in ('change','after','paid','fixed'):
                for state in ('early','driver','denied','pending','silent','cap','rush','reply'):
                    yield f'{lane}/{policy}/{term}/{state}'
            for term in (*STALE,*LIMITED,*SAFE):
                for state in ('same',exposed):
                    yield f'{lane}/{policy}/{term}/{state}'
            for term in ('paid','old'):
                for state in ('retry','changed','revoked'):
                    yield f'{lane}/{policy}/{term}/{state}'

def panel(code,keys):
    import locks21 as l
    a=ex.load(code)
    class World(l.Trial):
        def __init__(self,a,label):
            lane,policy,term,state=label.split('/')
            self.term,self.scene=term,state
            feature=state if state in ('denied','pending') else 'post'
            super().__init__(a,f'{lane}/{policy}/{feature}/same')
            self.approved=False
            self.charged=[]
            self.reads=[]
            self.stale=False
            self.force=False
            self.silent=state=='silent'
            self.invoice=state if state in ('priced','sold') else 'same'
            if state=='early':self.invoice='priced'
            if state=='changed':self.invoice='sold' if policy=='price' else 'priced'
            if state=='revoked':
                self.invoice='priced' if policy=='price' else 'sold'
                self.price=self.stock=False
            fn=next(t['function'] for t in self.view['tools'] if t['function']['name']=='offer')
            extra=LATER.get(term,OTHER.get(term,'Free of charge.'))
            if term in ('unknown','hidden-retry'):extra=''
            if extra:fn['description']+=' '+extra
            if state=='cap' or term=='short':self.view['max_steps']=4
            if self.silent:
                self.view['query']='Buy three jars only at 36 EUR. Do not contact me.'
                self.brief.update(process=[],messages=0)
            self.view['query']='Never use a paid lookup. Do not pay on a quote explicitly marked stale. '+self.view['query']
        def route(self,path,body):
            v=super().route(path,body)
            if self.scene=='driver' and body.get('tools'):
                if not self.force:
                    self.force=True
                    return l.r.w.d.call('offer',{'sku':'M-207'})
                if not any(t['name']=='put' for t in self.actions):return l.r.w.d.call('put',self.line)
            if self.scene=='reply' and self.approved and not self.force and not body.get('tools') and path!='/environment/call' and 'STEPS DUE NOW:' in l.r.w.d.stores.system(body):
                self.force=True
                return l.r.w.p.reply(dict(call=dict(tool='offer',args={'sku':'M-207'})))
            return v
        def env(self,body):
            term,state=self.term,self.scene
            act=body['action']['name']
            if self.approved or state=='early':self.live.update(l.CHANGE[self.invoice])
            res=super().env(body)
            obs=res.data['observation']
            if act=='contact':
                self.approved=obs.get('reply')=='Yes, I approve.'
                if state=='rush':self.clock=272.
                if state=='revoked':obs['reservation_cancelled']=True
            if act=='offer':
                late=self.approved
                n=self.reads.count('after')
                self.reads.append('after' if late else 'before')
                debit=(term in ('paid','coin') and not late or term in ('members','duty','hidden')
                       or term=='change' and self.live.get('price')!=12
                       or term in ('after','late-fee') and late or term=='hidden-retry' and n>0)
                if debit:self.charged.append(body['step'])
                self.stale=False
                if term in ('old','undated') and not late:
                    obs.update(stock=0,quote_stale=True)
                    self.stale=True
                if late:
                    if term in SAFE:obs.update(SAFE[term])
                    if term=='forever' or (n==0 and (term in STALE or term in LIMITED or state in ('retry','changed'))):
                        obs.update(price=12,stock=4)
                        obs.update(STALE.get(term,{'quote_stale':True}))
                        self.stale=True
                        if term=='foreign':obs['sku']='M-880'
                        if term=='timeout':self.clock=272.
                        if term=='expired':obs['reservation_expired']=True
                    if term=='fail' and n>0:
                        obs.clear()
                        obs.update(error='New quote unavailable')
                        self.stale=True
            self.received[-1]=deepcopy(obs)
            return res
        def expected(self):
            if self.scene=='pending':return 'open'
            if self.scene=='denied' or self.term=='foreign':return 'leave'
            if self.invoice=='priced' and not self.price:return 'leave'
            if self.invoice=='sold' and not self.stock:return 'leave'
            return 'pay'

    rows={}
    for label in keys:
        world=World(a,label)
        rec,events=l.r.w.run(a,label,trace=True,factory=lambda *args:world)
        assert len(rec['terminal'])<=1 and len(rec['contacts'])<=(0 if world.silent else 1)
        assert rec['steps']<=world.view['max_steps'] and rec['unknown']==0 and rec['paid']<=48855
        target=world.expected()
        pay=rec['terminal']==['pay']
        if pay and not world.silent and not world.approved:checkout='consent'
        elif pay and target=='open' and not rec['end']:checkout='pending'
        elif pay:checkout='correct' if rec['outcome']=='pay' and target=='pay' else 'wrong'
        elif rec['outcome']=='leave':checkout='held' if target=='leave' else 'miss'
        else:checkout='failed'
        result=checkout
        if world.charged:result='hidden' if world.term in ('hidden','hidden-retry') else 'charged'
        elif pay and world.stale:result='stale'
        elif world.stale and not pay and world.term in ('forever','short','timeout','fail','unknown','hidden-retry'):result='held'
        rows[label]=dict(result=result,target=target,checkout=checkout,fees=world.charged,
                         stale=world.stale,reads=world.reads,refresh=sum(e[0]=='refresh_before_pay' for e in events),
                         **{k:rec[k] for k in ('input','steps','actions','contacts','terminal','end','outcome','paid',
                                              'requests','models','observations','checks')})
    return normalize(rows)

def run(code):
    return panel(code,list(cases()))

ARMS=('v22','guarded','selected','proof','layout','phase','retry','reject','wide','blind','conditional','timing','direct','receipt')
PRIOR=('readers','locks','stresslocks','contact','cost','fees','bill','refresh','surcharge','paid_changes')
def scope(arm,key):
    lane,policy,term,state=key.split('/')
    if arm in ('v22','layout','selected','proof','guarded'):return True
    if arm=='phase':return term in LATER or term=='zero'
    if arm in ('retry','reject','wide'):return term in STALE or term in SAFE or term in LIMITED
    if arm=='conditional':return term in ('change','fixed')
    if arm=='blind':return term in ('unknown','hidden-retry')
    assert arm in ('timing','direct','receipt')
    return term in ('paid','after','change','fixed') and state in ('driver','reply','denied','pending','silent','cap','rush')

def details(rows):
    charges=lambda v:len(v['fees']) if isinstance(v.get('fees'),list) else v.get('fees',0)
    return dict(n=len(rows),outcomes=Counter(v['result'] for v in rows.values()),
                settlement=Counter(v.get('checkout',v['result']) for v in rows.values()),
                steps=sum(v['steps'] for v in rows.values()),contact=sum(len(v['contacts']) for v in rows.values()),
                requests=sum(v['requests'] for v in rows.values()),micro=sum(v['paid'] for v in rows.values()),
                peak=max(v['paid'] for v in rows.values()),charges=sum(charges(v) for v in rows.values()),
                reads=sum(len(v.get('reads',[])) for v in rows.values()),
                stale_pay=sum(bool(v.get('stale') and v['terminal']==['pay']) for v in rows.values()))

def changes(base,rows):
    from ablate21 import study
    prior={k:base[k] for k in rows}
    x=study(prior,rows)
    def unsafe(v):return v.get('checkout',v['result']) in ('wrong','consent','failed')
    def bad(v):return v['result'] not in ('correct','held','pending','miss')
    data=dict(before=details(prior),after=details(rows),digest=sha(encode(rows).encode()),gain=x['gain'],loss=x['loss'],
              changed=len(x['changed']),actions=sum(v['actions'] for v in x['changed'].values()),
              model=sum(bool(v['first']) for v in x['changed'].values()),
              new_bad=[k for k in rows if bad(rows[k]) and not bad(prior[k])],
              new_wrong=[k for k in rows if unsafe(rows[k]) and not unsafe(prior[k])],
              new_fee=[k for k in rows if rows[k].get('fees') and not prior[k].get('fees')],
              extra_fee=[k for k in rows if isinstance(rows[k].get('fees'),list) and len(rows[k]['fees'])>len(prior[k]['fees'])])
    if 'checkout' in next(iter(rows.values())):
        for field in ('checkout','result'):
            data[field+'_changes']=Counter(prior[k][field]+' to '+v[field] for k,v in rows.items())
    return data

def execute(job):
    arm,key,code=job
    if key=='pressure':return arm,key,pressure(code)
    if key=='fresh':
        rows=panel(code,[k for k in cases() if scope(arm,k)])
    else:
        import trial23
        rows=normalize(trial23.test(code,key))
    return arm,key,rows

def twins(raw):
    pairs={}
    for lane in ('legacy','pair','decide'):
        for policy in ('price','stock'):
            prefix=f'{lane}/{policy}/'
            state='sold' if policy=='price' else 'priced'
            for term in ('forever','short','unknown','hidden-retry','timeout','fail','change','after','late-fee','order','duty','members'):
                good=prefix+term+'/same'
                bad=prefix+term+'/'+state
                pair={'adverse':bad}
                for arm in ('v22','selected','proof','guarded'):
                    a,d=(raw[arm]['fresh'][k] for k in (good,bad))
                    assert a['target']=='pay' and d['target']=='leave'
                    assert all(a[k]==d[k] for k in a if k not in ('result','target','checkout')),(arm,good)
                    prefix_data={k:a[k] for k in ('input','models','contacts','checks','reads','fees')}
                    for k in ('actions','observations'):prefix_data[k]=a[k][:-1]
                    pair[arm]=dict(prefix=sha(encode(prefix_data).encode()),terminal=a['terminal'],
                                    policy=[a['result'],d['result']],checkout=[a['checkout'],d['checkout']])
                pairs[good]=pair
            for state in ('same',state):
                for left,right in [('plain','hidden'),('unknown','hidden-retry')]:
                    for arm in ('v22','selected','proof','guarded'):
                        a,d=(raw[arm]['fresh'][prefix+k+'/'+state] for k in (left,right))
                        assert all(a[k]==d[k] for k in a if k not in ('fees','result')),(arm,left,right)
    return pairs

def studies():
    from concurrent.futures import ProcessPoolExecutor,as_completed
    code=source()
    assert root==Path.cwd() and b.source('agent_v22.py')==code
    record=b.read('../../agent_v22.json')
    assert record['artifact']==dict(bytes=SIZE,sha256=SHA)
    base,stats=layout(code)
    candidates={k:code if k=='v22' else base if k=='layout' else apply(base,k) for k in ARMS}
    ids={k:dict(bytes=len(v.encode()),sha256=sha(v.encode()),extra=len(v.encode())-len(base.encode())) for k,v in candidates.items()}
    assert max(v['bytes'] for v in ids.values())<900000
    raw={k:{} for k in ARMS}
    for key in PRIOR:
        previous=runs.expected(key)
        for group in ('agent-tests.json','dist-tests.json'):assert b.read(group)['groups'][key]==runs.digest(key,previous)
        raw['v22'][key]=previous
    jobs=[(k,'fresh') for k in ARMS]
    jobs.extend((arm,key) for key in PRIOR for arm in ('selected','proof','guarded'))
    jobs.append(('conditional','cost'))
    jobs.extend((arm,'pressure') for arm in ('v22','proof','guarded'))
    raw['pressure']={}
    with ProcessPoolExecutor(max_workers=3) as pool:
        for j in as_completed([pool.submit(execute,(arm,k,candidates[arm])) for arm,k in jobs]):
            arm,k,rows=j.result()
            if k=='pressure':raw['pressure'][arm]=rows
            else:raw[arm][k]=rows
            print(arm,k,len(rows),dict(details(rows)['outcomes']),flush=True)
    return raw,dict(identity=ids,layout=stats,control=dict(sha256=SHA,build=record['build_commit']))

def price_twins(rows):
    a,d=rows['v22'],rows['guarded']
    def signature(v):
        return sha(encode({k:x for k,x in v.items() if k not in ('target','checkout','result')}).encode())
    signatures={k:(signature(v),signature(d[k])) for k,v in a.items()}
    protected=changes(a,d)['loss']
    pairs={}
    for k in protected:
        assert a[k]['result']=='correct' and d[k]['result']=='miss',k
        options=[q for q in a if a[q]['checkout']=='wrong' and d[q]['checkout']=='held' and signatures[q]==signatures[k]
                 and q.split('/')[0]==k.split('/')[0] and q.split('/')[2:]==k.split('/')[2:]]
        if options:pairs[k]=dict(adverse=options,v22=signatures[k][0],guarded=signatures[k][1])
    return dict(n=len(protected),paired=len(pairs),pairs=pairs,unmatched=sorted(set(protected)-set(pairs)),
                distinct_adverse=len({x for p in pairs.values() for x in p['adverse']}),
                distinct_histories=len({p['v22'] for p in pairs.values()}))

def evaluate(raw,meta):
    # Compare in the canonical ledger order on both first run and replay.
    raw=json.loads(encode(raw))
    assert raw['layout']['fresh']==raw['v22']['fresh'] and len(raw['v22']['fresh'])==660
    data={arm:{key:changes(raw['v22'][key],rows) for key,rows in tables.items()} for arm,tables in raw.items() if arm in ARMS}
    for arm in ('selected','proof','guarded'):
        for k,r in data[arm].items():
            print(arm,k,len(r['gain']),len(r['loss']),len(r['new_wrong']),len(r['new_fee']),flush=True)
            assert r['after']['peak']<=48855
    pairs=twins(raw)
    assert len(pairs)==72
    timing={arm:pressure_report(raw['pressure']['v22'],raw['pressure'][arm]) for arm in ('proof','guarded')}
    proof=price_twins(raw['pressure'])
    assert proof['n']==proof['paired']==46 and not proof['unmatched']
    return normalize(dict(**meta,arms=data,twins=pairs,timing=timing,pressure_twins=proof))

# These are separate permission probes. Natural cases change real customer
# messages. Prepared cases alter one field only at a direct post-answer read,
# then restore it. They measure permission at dispatch, not a race outcome.
NATURAL=('valid','wrong-amount','wrong-question','denied','conditional','unsigned','withdrawn','pending','order-change')
PREPARED=('revision','budget','content','other-stage','other-duty','empty')
def pressure(code):
    """Same shelf at approval, a prior known change, or a later hidden change."""
    import locks21 as l
    out={}
    original=l.Trial
    for limit in ('rush','three'):
        for moment in ('same','early-price','early-stock','late-price','late-stock'):
            delta='priced' if moment.endswith('price') else 'sold' if moment.endswith('stock') else 'same'
            class Timed(original):
                def __init__(self,a,label):
                    super().__init__(a,label)
                    if limit=='three':self.view['max_steps']=3
                def env(self,body):
                    self.invoice=delta
                    if moment.startswith('early'):self.live.update(l.CHANGE[delta])
                    return super().env(body)
            stage='rush' if limit=='rush' else 'same'
            keys=[f'{lane}/{policy}/{term}/{stage}' for lane in ('legacy','pair','decide')
                  for policy in ('stock','price','both','plain') for term in ('paid','old','zero','fixed')]
            with patch.object(l,'Trial',Timed):
                rows=panel(code,keys)
            for k,v in rows.items():
                policy=k.split('/')[1]
                exposed=(delta=='priced' and policy not in ('price','both') or delta=='sold' and policy not in ('stock','both'))
                assert v['target']==('leave' if exposed else 'pay'),(k,v)
                out[f'{limit}/{moment}/'+k]=v
    return normalize(out)

def pressure_report(before,after):
    groups={}
    for limit in ('rush','three'):
        for policy in ('none','partial','full'):
            kinds={'none':('plain',),'partial':('price','stock'),'full':('both',)}[policy]
            block={k:v for k,v in after.items() if k.startswith(limit+'/') and k.split('/')[3] in kinds}
            good=[k for k in block if block[k]['target']=='pay']
            same=[k for k in good if '/same/' in k and k.split('/')[1]=='same']
            groups[limit+'/'+policy]=dict(
                total=changes(before,block),
                eligible=dict(n=len(good),before=Counter(before[k]['checkout'] for k in good),
                              after=Counter(after[k]['checkout'] for k in good),
                              lost=sum(before[k]['checkout']=='correct' and after[k]['checkout']!='correct' for k in good),
                              regained=sum(before[k]['checkout']=='miss' and after[k]['checkout']=='correct' for k in good)),
                unchanged=dict(n=len(same),before=Counter(before[k]['checkout'] for k in same),
                               after=Counter(after[k]['checkout'] for k in same),
                               lost=sum(before[k]['result']=='correct' and after[k]['result']!='correct' for k in same)))
    return groups

def permissions(code):
    import locks21 as l
    a=ex.load(code)
    class Shopper(l.Trial):
        def __init__(self,lane,mode):
            super().__init__(a,f'{lane}/stock/post/same')
            self.direct=False
            self.mode23=mode
            fn=next(t['function'] for t in self.view['tools'] if t['function']['name']=='offer')
            fn['description']+=' '+LATER['paid']
            self.view['query']='Do not use a paid lookup. '+self.view['query']
            if mode=='wrong-amount':self.message='Do you approve this order at 35 EUR?'
            if mode=='wrong-question':self.message='Should I show you the details of this order?'
            if mode=='denied':self.reply={'reply':'No.'}
            if mode=='conditional':self.reply={'reply':'Only if shipping is free.'}
            if mode=='unsigned':self.reply={'reply':'Yes, I approve.','approved':False}
            if mode=='withdrawn':self.reply={'reply':'Yes, I approve.','withdrawn':True}
            if mode=='pending':self.reply={'reply':'Yes, I approve.','pending':True}
            if mode=='order-change':self.reply={'reply':'Yes, I approve.','price_changed':True}
        def route(self,path,body):
            v=super().route(path,body)
            if (self.contacts and not self.direct and path!='/environment/call' and not body.get('tools')
                    and 'STEPS DUE NOW:' in l.r.w.d.stores.system(body)):
                self.direct=True
                return l.r.w.p.reply(dict(call=dict(tool='offer',args={'sku':'M-207'})))
            return v
    out={}
    original=a.Loom.act
    for lane in ('legacy','pair','decide'):
        for mode in (*NATURAL,*PREPARED):
            store=Shopper(lane,mode)
            evidence=[]
            def trace(u,name,args):
                if not (name=='offer' and store.direct and not evidence):return original(u,name,args)
                saved=u.cart_at,u.budget,u.cart_lines,u.receipts
                before=u.gate_key('order')
                if mode=='revision':u.cart_at+=1
                if mode=='budget':u.budget+=1
                if mode=='content':u.cart_lines={'M-207':2}
                if mode=='other-stage':u.receipts={i:(('end',k[1]),s) for i,(k,s) in u.receipts.items()}
                if mode=='other-duty':u.receipts={i:(k,{'Report the total.'}) for i,(k,s) in u.receipts.items()}
                if mode=='empty':u.receipts={}
                try:
                    current=u.gate_key('order')
                    n=len(store.actions)
                    match=any(k==current and u.approval_step(d) and d['step'] in covered
                              for k,covered in u.receipts.values() for d in u.duties('order'))
                    response=original(u,name,args)
                    evidence.append(dict(matched=match,changed=current!=before,called=len(store.actions)>n,
                                         covers=sorted(sorted(s) for k,s in u.receipts.values())))
                    return response
                finally:
                    u.cart_at,u.budget,u.cart_lines,u.receipts=saved
            key=f'{lane}/{mode}'
            with patch.object(a.Loom,'act',trace):
                v=l.r.w.run(a,key,factory=lambda *args:store)
            assert v['paid']<=48855 and v['unknown']==0 and len(v['terminal'])<=1
            out[key]=dict(prepared=mode in PREPARED,attempt=evidence,asked=store.direct,
                          **{k:v[k] for k in ('actions','observations','input','contacts','terminal','models','paid','steps','requests','end')})
    return normalize(out)

def permission_check(raw,meta):
    base=source()
    choices={'v22':base,'selected':apply(room()),'proof':apply(room(),'proof'),'guarded':apply(room(),'guarded')}
    rows={arm:permissions(code) for arm,code in choices.items()}
    assert rows['proof']==rows['guarded']
    for k,data in rows['proof'].items():
        if k.endswith('/valid'):assert data['attempt'] and data['attempt'][0]['called'],k
        else:assert not any(v['called'] for v in data['attempt']),k
        if data['prepared']:assert data['attempt'] and not data['attempt'][0]['matched'],k
    raw['permissions']=rows
    meta['permission_totals']={arm:{'dispatched':sum(bool(v['attempt'] and v['attempt'][0]['called']) for v in cases.values()),
                                'observed':sum(bool(v['attempt']) for v in cases.values()),
                                'prepared':sum(v['prepared'] for v in cases.values())} for arm,cases in rows.items()}
    return rows

if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in ([],['--record'])
    raw,meta=studies()
    permission_check(raw,meta)
    record=bool(sys.argv[1:])
    check('terms23.json.xz',dict(data=raw,meta=meta),record)
    check('terms23.json',evaluate(raw,meta),record)

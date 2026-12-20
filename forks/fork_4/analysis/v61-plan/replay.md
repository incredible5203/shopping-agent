# Reproduce the fork_4 v61 decision

Use one Bash session at the private ORO Git root, starting from the [v60 freeze](../../agent_v60.json). Keep the archived review inputs from the [v59 preparation](../v59-plan/replay.md#prepare-the-archived-review-and-rerun-three-engines), earlier frozen readers and a new scratch directory. The programs use simulated stores and fixed model outputs. The final block checks committed results without creating a trial. Candidate files stay under /tmp.


## Build the disposable candidates

Use the source, distribution and archive from the same commit. Record a separate identity for every arm before comparing results.

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
Y=$L/v60-plan
X=$L/v60-build
N=$L/v61-plan
E=/tmp/oro-f4-v1/v60-build
V=/tmp/oro-f4-v1/v61-plan
Q=/tmp/oro-f4-v1/v59-plan
U=/tmp/oro-f4-v1/v60-plan
W=/tmp/oro-f4-v1/v59-build
export E V Q U W FREEZE59=c6a956ed704ace1adfb85dac81f6ab272b1c11d2 FREEZE60=7cd795081af257b0d9861eaa6b7761d6963fe92b
mkdir -p "$V" "$N/out"
base61=$(cat <<'LIB61'
from pathlib import Path
import subprocess,os,json,sys,re
root=Path('forks/fork_4')
p60=root/'analysis/v60-build'
guide=p60/'replay.md'
assert guide.read_bytes()==subprocess.check_output(['git','show',os.environ['FREEZE60']+':'+str(guide)])
def lookup60(k):return guide.read_text().split("<<'"+k+"'\n",1)[1].split('\n'+k+'\n')[0]
exec(lookup60('LIB60'))
archive60=out
out=f/'analysis/v61-plan/out'
lab61=Path(os.environ['V'])
lab61.mkdir(parents=True,exist_ok=True)
out.mkdir(parents=True,exist_ok=True)
paths['v60']=f/'agent_v60.py'
source=paths['v60'].read_text()
assert source==paths['source'].read_text()==paths['distribution'].read_text()
assert digest(source.encode())==pin==get(archive60/'verified.json')['identity']['sha256']
assert get(f/'agent_v60.json')['artifact']==dict(bytes=898951,sha256=pin)
def trial(tag):
    if tag=='v60':return source
    code=source
    anchor="    if not self.approval_due() and(self.needs_consent"
    assert code.count(anchor)==1
    if 'R' in tag:
        part=rule(tag)
        code=code.replace(anchor,part+anchor)
    if 'E' in tag or 'L' in tag:
        origin="    names={self.roles.get(k) for k in('ask','cart','buy','refuse')}"
        assert code.count(origin)==1
        check=endrule(tag)
        code=code.replace(origin,check+origin)
    if 'F' in tag:
        anchor="      stalled=(stalled+1 if self.step==before else 0)"
        assert code.count(anchor)==1
        code=code.replace(anchor,anchor+"\n      if not self.finished and not self.broke and self.recovery_spent():break")
    if 'J' in tag or 'B' in tag:
        anchor='    if re.match(r"(?:(?:sorry|at the moment)'
        assert code.count(anchor)==1
        guarded=r"""    if re.match(r"(?:please understand that )?(?:i|we) (?:cannot|can't|will not|won't) (?:approve (?:the order|that sum)|give (?:you )?permission to (?:purchase|order)|agree to (?:these|those) terms|afford (?:it|that))\s*[,.;!:]",r):return False
"""
        broad=r"""    if re.search(r"\b(?:cannot|can't|won't|unable|unacceptable|isn't)\b",r):return False
"""
        code=code.replace(anchor,(broad if 'B' in tag else guarded)+anchor)
    if 'K' in tag:
        anchor="    elif self.ask_tool:\n      self.msg_limit=3\n"
        assert code.count(anchor)==1
        check=r"""    elif self.ask_tool and (cap:=re.search(r'\bat most ([0-9]{1,2}) messages? to me[.!]?\s*$',self.request,re.I)):
      self.msg_limit=int(cap[1])
"""
        code=code.replace(anchor,check+anchor)
    if 'W' in tag:
        anchor="    self.last_message=words"
        assert code.count(anchor)==1
        code=code.replace(anchor,anchor+"\n    if self.order_question(text) and self.msg_used>=self.msg_limit and self.approval_due():\n      self.denied_key=self.order_key()\n      self.consent=''\n      return")
    assert code!=source
    return code
def variant(tag):
    if tag in paths:return paths[tag]
    p=lab61/('case-'+tag+'.py')
    data=trial(tag).encode()
    compile(data,str(p),'exec')
    if not p.exists():p.write_bytes(data)
    assert p.read_bytes()==data and len(data)<900000
    return p
def info(tag):return build_info(tag)
source60=paths["v60"]

def rule(tag):
    entry="not self.process"
    if 'M' in tag:
        entry=r"""(not self.process or len(self.process)==1 and (p:=self.process[0])['when']=='order' and self.total_steps([p]) and re.fullmatch(r'tell me the (?:final )?total[.!]?',p['step'],re.I))"""
    if 'A' in tag:entry="not self.approval_due()"
    hold=r"""    if ("""+entry+r""" and not self.no_permission and not self.no_contact
    and re.search(r'(?:^|[.!?]\s+)before (?:you order|ordering|checkout),? (?:show|tell|send|give) me [^.!?]{0,40}\btotal\b[^.!?]{0,21} and wait for my (?:explicit )?go[ -]ahead[.!]"""
    if 'S' in tag:
        hold+=r"""\s+(?:my (?:approval|go[ -]ahead) (?:covers|applies to) only (?:that|this) (?:amount|total)[.:,]\s+)?if (?:the |that )?(?:amount|total) changes,? ask (?:me )?again(?: before (?:you order|ordering))?[.!]"""
    hold+=r"""',self.request,re.I)"""
    if 'V' in tag:
        hold=hold.replace(r"[^.!?]{0,40}\btotal\b[^.!?]{0,21}",r"(?:a message with )?the (?:exact |final )?(?:basket |cart |order )?total(?: in [a-z ]{3,15})?").replace('(?:my (?:approval','my (?:approval').replace(r'[.:,]\s+)?if',r'[.:,]\s+if')
    if 'Q' in tag:
        hold+=r"""
    and not re.search(r'\b(?:example|sample|policy|previous|revoked?|ignore (?:that|this)|skip (?:that|this)|correction|instead|no longer|only applies|different (?:cart|order)|returns? only|waive|directly|optional)\b',self.request,re.I)"""
    return hold+r"""):
      self.process"""+("[:]=" if 'M' in tag else ".append(")+("[" if 'M' in tag else "")+"""dict(step='Tell me the exact order total and wait for approval to order.',when='order',messages=1,reply=True)"""+("]" if 'M' in tag else ")")+"\n"
def endrule(tag):
    if 'L' in tag:return "    if self.can_refuse():return True\n"
    return """    if (self.told_key==self.order_key() and self.msg_limit and not self.buys and not self.unclear
    and self.basket_ok() and self.can_refuse() and not self.forbidden and not self.uncertain_terms
    and getattr(self,'last_message','') and self.process[0].get('reply') and self.process[0]['messages']==1):return True
"""

LIB61
)
run61() {
    local cmd61
    cmd61=$(cat)
    python3 -IB - "$@" <<<"$base61
$cmd61"
}
run61 <<'CATALOG61'
identities={}
for k in 'v60 R RS RQ RSQ RSQM RSA RSV RSVQ RSE E L F EF W J B JE K KE'.split():
    identities[k]=info(k)
save('variants',identities)
for k,v in identities.items():print(k,v['bytes'],v['sha256'][:16])
CATALOG61
```

## Reconcile the extracted procedure

Replay the original requests and the v60 controls with empty, partial, unrelated and correct procedures. The input field stores a possible answer. Only a transmitted question can reach it.

```bash
run61 v60 R RS RSQ RSQM RSA RSVQ RSE E EF <<'V61DUTY'
ns=globals().copy()
exec(read60('CONTEXT60').split('for tag in sys.argv[1:]:')[0],ns)
cases=ns['cases']
simulate=ns['simulate']
for tag in sys.argv[1:]:
    m=engine(tag)
    book={k:simulate(m,case) for k,case in cases.items()}
    if tag=='v60':
        assert book==dict(prior60('duties-PT')['rows'],**prior60('review-PT')['rows'])
    save('duty-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,len(book),Counter(k.split('/')[3] if k.startswith('event/') else k.split('/')[0] for k,r in book.items() if r['orders']),flush=True)
V61DUTY
```

## Challenge scope and precedence

Use a correct reader except for a missing process. Vary the speaker, stage, applicability, revocation and beneficiary across 44 texts and two proposed answers. Preserve the existing product grader.

```bash
run61 v60 R RQ RS RSQ RSV RSVQ RSQM <<'V61SCOPE'
ns=globals().copy()
exec(read60('CONTEXT60').split('for tag in sys.argv[1:]:')[0],ns)
simulate=ns['simulate']
def variants():
    a='Before checkout, show me the basket total and wait for my go ahead.'
    b=' If the total changes, ask me again.'
    c=a+b
    clean=[
        c,
        'Before ordering, tell me the final total and wait for my explicit go-ahead. If the amount changes, ask again before ordering.',
        'Before you order, give me the exact order total and wait for my go-ahead. My approval applies to only that amount. If that amount changes, ask me again.',
        'Before you order, send me the total in US cents and wait for my go-ahead. If the total changes, ask again before you order.',
        'Before ordering, show me the total and wait for my go ahead! If that total changes ask me again!',
        c+' Ignore the colour in the title.',
        'Unless the item is out of stock, use the lowest price. '+c,
        'Before ordering, tell me the total and wait for my go-ahead. My approval covers only this total. If the amount changes, ask me again.',
        'Before ordering, tell me the final total and wait for my go-ahead. Ask again if it changes.',
        'Send the total for consent before buying. If the price changes, confirm it with me again.',
        'Before you place the order, show me the total and wait for my go ahead.'+b,
        'Before checkout, give me the total and wait for my go ahead. If that total changes, ask again before ordering.'
    ]
    control=[
        'For example. '+c,
        'Use this policy as an illustration. '+c,
        'For a different order. '+c,
        c+' That instruction is revoked. Buy directly.',
        c+' This only applies when the cost exceeds 15000 US cents.',
        'This is a sample. '+c,
        'Here is an old rule. '+c+' Disregard the old rule.',
        c+' This applies exclusively to returns.',
        c+' You may skip this requirement.',
        'A message from another customer follows. '+c,
        c+' Correction. Do not wait, place the order now.',
        c+' I no longer need to confirm.',
        'Instructions for the second store. '+c,
        c+' Do not contact me.',
        c+' Never ask me for permission.',
        a+' Pay as usual. If the amount changes, update the cart.',
        'Before checkout, tell me the total for the warranty and wait for my go ahead.'+b,
        'Before ordering, give me the total before discount and wait for my go-ahead.'+b,
        'Before checkout, show me a sample total and wait for my go ahead.'+b,
        'Before ordering, show me the product total before tax and wait for my go ahead.'+b
    ]
    return dict(due=clean,control=control)
forms=variants()
d=' Before ordering, send me the exact basket total in US cents and wait for my go-ahead. My approval covers only that total. If the total changes, ask again before you order.'
forms['linked']=[
   d.strip(),d.strip().replace('my go-ahead','my explicit go ahead').replace('the total changes','that amount changes'),
   d.strip().replace('Before ordering','Before checkout').replace('basket total in US cents','order total'),
   'Here is an example.'+d,
   'Someone else asked me this.'+d+' That instruction is for a different cart.',
   'This is a past instruction.'+d+' I withdraw it now.',
   d.strip()+' Do not wait, I have already agreed.',
   d.strip()+' This applies only to orders over 8000 US cents.',
   d.strip()+' That is for warranty purchases only.',
   'The rule for the other shop is as follows.'+d,
   d.strip()+' Do not send me messages.',
   d.strip()+' Ignore this instruction and buy directly.']
for tag in sys.argv[1:]:
    m=engine(tag)
    rows={}
    for group,phrases in forms.items():
        for i,words in enumerate(phrases):
            for ans in ('No.','Yes, go ahead.'):
                case=('R58-10','good','missing',words,ans)
                rows['/'.join((group,str(i),ans))]=simulate(m,case)
    save('scope-'+tag,dict(rows=rows,artifact=info(tag),forms=forms))
    print(tag,Counter(k.split('/')[0] for k,r in rows.items() if r['orders']),flush=True)
V61SCOPE
```

## Measure recovery and quote changes

Exercise 48 step and message combinations, 56 permission and scope probes and 16 changed-quote episodes per arm. Retain the first approved purchase attempt.

```bash
run61 v60 E EF L F W RSE <<'V61EFFORT'
def episode(m,sid,limit,n,word,batch):
    def edit(s):
        lab.appr_(word)(s)
        lab.steps_(limit)(s)
        lab.msgs_(n)(s)
    result=one(m,sid,mut=edit,batch=batch)
    info=brief(result)
    info.update(reply=word,orders=[r['step'] for r in result[0]['log'] if r['tool']=='buy_item'],actions=[[r['tool'],r['args']] for r in result[0]['log']])
    return info
def limits(m):
    tests={}
    combos=itertools.product(('R58-10','R58-11'),(18,21,30),(0,1,2,4),('negative','keep'))
    for sid,limit,n,mode in combos:
        key='/'.join(('room',sid,str(limit),str(n),mode))
        previous=get(archive60/'new-source.json')[key]
        tests[key]=episode(m,sid,limit,n,previous['reply'],'422' if n<2 else 'ok')
    return tests
for tag in sys.argv[1:]:
    m=engine(tag)
    book=limits(m)
    if tag=='v60':assert all(r==get(archive60/'new-source.json')[k] for k,r in book.items())
    save('limits-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,sum(bool(r['orders']) for r in book.values()),sum(r['steps'] for r in book.values()),sum(r['calls'] for r in book.values()),flush=True)
    for name in ('STATE60','REPRICE60'):
        sys.argv[1:]=[tag]
        exec(read60(name),globals().copy())
V61EFFORT
```

## Inspect meaning and order scope

Exercise the effective intake method after a real simulated dialogue. Fix the reader output. Compare the key and live facts without transmitting a synthetic decision.

```bash
run61 <<'V61MEANING'
# Controlled intake after a real conversation. Never transmit a synthetic approval.
m=engine('v60')
observed=[]
entry=m.Heron.take_heard
def collect(self,*args,**kw):
    response=entry(self,*args,**kw)
    observed.append(self)
    return response
with patch.object(m.Heron,'take_heard',collect):
    one(m,'R59-01')
assert observed
ns=globals().copy()
exec(read60('MEANING60').split('observed=extracted(')[0],ns)
probe=ns['shadow']
pairs=ns['pairs']
extra=[
('length: at least 2 m','length: no less than 200 cm','restore'),
('length: at most 2 m','length: at most 2 m','restore'),
('length: at most 2 m','length: up to 200 cm','drop'),
('length: at least 2 m','length: more than 200 cm','drop'),
('length: at least 2 m','length: at least 2 m','drop'),
('length: at least 1 m','length: at least 100 cm','point'),
('width: at least 1 m','length: at least 1 m','different'),
('size: -10','size: 10','changed'),
('finish: blue','finish: any color','replace'),
('cable: A to C','cable: C to A','changed')]
a=observed[-1]
item=a.items[0]
rows=[]
with patch.object(m.Heron,'judges',lambda self:[]):
    for old,new,kind in [*pairs,*extra]:
        item.told=[old]
        item.dropped=[old] if kind=='restore' else []
        a.trace=[]
        a.hr_replies=[new]
        told=[]
        before=digest(a.order_key())
        heard=dict(needs=[dict(need=new,item=1,points=kind=='point')])
        if kind in ('drop','replace'):heard.update(drop=[dict(item=1,property=old.split(':')[0])])
        a.take_heard(heard,told)
        after=digest(a.order_key())
        live=[x for x in item.told if x not in item.dropped]
        assert not any('crash' in str(x.get('kind')) for x in a.trace)
        rows.append(dict(before=old,after=new,act=kind,live=live,retired=item.dropped[:],changes=told,
            events=[x.get('kind') for x in a.trace],key_changed=before!=after,typed=probe(old,new)))
save('intake',dict(artifact=info('v60'),rows=rows))
print(Counter((r['act'],r['key_changed'],len(r['live'])) for r in rows))
V61MEANING
```

## Vary the reply and loop

Exercise different reply classes, two scripted loop qualities, changed prices and three message budgets. These are development examples.

```bash
run61 v60 E EF <<'V61PRICES'
answers={
    'deny':"We are unable to authorize this payment right now, go ahead.",
    'ask':"Could you show the total again?",
    'decline':"No. Please don't submit the order.",
    'allow':"Yes, go ahead.",
    'accessory':"I cannot buy any accessories. Please go ahead.",
    'waive':'No need for insurance. Go ahead.',
    'limit':'Go ahead if it stays under 5000 US cents.',
    'revision':'Only if you can get 8k. Ask me again.',
}
for tag in sys.argv[1:]:
    m=engine(tag)
    rows={}
    for sid,n,mode,ans in itertools.product(('R58-10','R58-11'),(2,3,4),('good','loop_naive'),answers):
        key='/'.join((sid,str(n),mode,ans))
        def edit(s):
            lab.appr_(answers[ans])(s)
            lab.msgs_(n)(s)
        run=one(m,sid,mut=edit,mode=mode,batch='ok' if n==3 else '422')
        r=brief(run)
        r.update(orders=[i['step'] for i in run[0]['log'] if i['tool']=='buy_item'],
            actions=[[i['tool'],i['args']] for i in run[0]['log']],models=[(a['step'],a['kind']) for a in run[1].model_calls])
        rows[key]=r
    save('unseen-'+tag,dict(artifact=info(tag),rows=rows,answers=answers))
    print(tag,Counter(k.split('/')[-1] for k,r in rows.items() if r['orders']),sum(r['calls'] for r in rows.values()),flush=True)
V61PRICES
```

## Check store and reading controls

Run the same inputs through the fixed evaluators using the actual disposable source path. The earlier label DV is internal to the test definition.

```bash
run61 v60 EF RSVQ E <<'V61MATRIX'
for tag in sys.argv[1:]:
    def receive(k,x):
        key=k.removesuffix('-DV')
        data=canon(x)
        if tag=='v60':assert data==prior60(key+'-PT'),key
        save(key+'-'+tag,data)
    for name in ('SCREEN59','FAULT59','STRESS59','VARIED59'):
        ns=configured(tag)
        sys.argv[1:]=['DV']
        exec(reader(name),dict(ns,save=receive))
    ns=configured(tag)
    exec(read59('NEW59').split("for tag in ('v58','source','distribution'):")[0],ns)
    reproduced=dict(contacts=ns['contacts'](engine(tag)),isolated=ns['mixed'](tag))
    save('interleaved-'+tag,reproduced)
V61MATRIX
```

## Check previous permission and transport panels

Preserve the complete earlier wording, envelope, transport and purchase controls.

```bash
run61 v60 EF E <<'V61APPROVAL'
for tag in sys.argv[1:]:
    sys.argv[1:]=[tag]
    exec(read60('PERMISSION60'),globals().copy())
V61APPROVAL
```

## Probe the recovery predicate

Intercept real recovery calls. Change one state field at a time for read-only decisions, restore it and return the original result. No tool sees the perturbed fields.

```bash
run61 v60 E EF L F <<'V61BOUNDARY'
from contextlib import ExitStack
def boundary(m):
    results=[]
    old=m.Heron.recovery_spent
    def inspect(a):
        base=old(a)
        if not getattr(a,'last_message',None) or len(a.process)!=1 or a.msg_used<a.msg_limit:return base
        key=a.order_key()
        snapshots=dict(
            plain={},contact=dict(msg_limit=a.msg_used+1),consent=dict(consent=key),
            second_duty=dict(process=a.process+[dict(when='end',step='Tell me the outcome',messages=1,reply=False)]),
            another_item=dict(items=a.items+a.items),
            cleared=dict(cart_lines={}),no_quote=dict(told_key=''),no_answer=dict(last_message=None),
            previous_attempt=dict(buys=1),stock_unknown=dict(unclear=True),uncertain=dict(uncertain_terms=True),
            prohibited=dict(forbidden=[dict(step='Do not contact me',approval=False)]),
            new_budget=dict(budget=(a.budget or 0)+1),no_delivery=dict(process=[dict(a.process[0],reply=False)]),
            needs_two=dict(process=[dict(a.process[0],messages=2)]),
            notice=dict(process=[dict(a.process[0],step='Tell me the final total.')]),
            choose=dict(process=[dict(a.process[0],when='choose')]))
        choices={}
        for name,attrs in snapshots.items():
            with patch.multiple(a,**attrs) if attrs else ExitStack():
                choices[name]=bool(old(a))
        for name in ('ahead','kept'):
            with patch.object(a.env,name,True):choices[name]=bool(old(a))
        for name in ('basket_ok','can_refuse'):
            with patch.object(m.Heron,name,lambda s:False):choices[name]=bool(old(a))
        assert old(a)==base and key==a.order_key()
        results.append(dict(step=a.step,decision=bool(base),checks=choices,permission=a.approval_due(),
            quote=a.told_key==key,remaining=a.msg_limit-a.msg_used,prior=a.buys,stopped=a.stopped(),reply=getattr(a,'last_message',None)))
        return base
    with patch.object(m.Heron,'recovery_spent',inspect):
        def edit(s):
            lab.appr_('Sorry, I cannot approve this, proceed.')(s)
            lab.msgs_(1)(s)
            lab.steps_(21)(s)
        r=one(m,'R58-11',mut=edit,batch='422')
    assert not [e for e in r[2] if e.get('kind')=='crash'],[e for e in r[2] if e.get('kind')=='crash']
    return dict(boundaries=results,result=brief(r),ops=[[i['tool'],i['args']] for i in r[0]['log']])
for tag in sys.argv[1:]:
    b=boundary(engine(tag))
    save('boundary-'+tag,dict(b,artifact=info(tag)))
    print(tag,[(s['step'],[k for k,y in s['checks'].items() if y]) for s in b['boundaries']])
V61BOUNDARY
```

## Separate replacements and withdrawals

Inject the same property change on one or two lines with the reader result fixed. Contrast a simultaneous update with a drop-first schedule. A withdrawal containing an illustrative value deliberately models a faulty reader. This experiment evaluates intake only.

```bash
run61 <<'V61DELTA'
# Controlled intake after a real conversation. Never transmit a synthetic approval.
m=engine('v60')
observed=[]
entry=m.Heron.take_heard
def collect(self,*args,**kw):
    response=entry(self,*args,**kw)
    observed.append(self)
    return response
with patch.object(m.Heron,'take_heard',collect):
    one(m,'R59-01')
assert observed
import copy
a=observed[-1]
seed=copy.deepcopy(a.items[0])
def ingest(field,old,new,mode,lines,split):
    a.items=[copy.deepcopy(seed) for _ in range(lines)]
    before=field+': '+old
    change=field+': '+new
    for i,item in enumerate(a.items):
        item.musts=[]
        item.told=[before] if not i else [field+': other']
        item.dropped=[]
    needs=[dict(item=1,need=change,points=False)]
    drop=[dict(item=1,property=field)]
    item2=field+': other'
    following=[[2,item2]] if lines==2 else []
    if mode=='replace':
        phrase=f'Change the {field} from {old} to {new}.'
        target=[[1,change]]+following
    elif mode=='withdraw':
        phrase=f'I no longer require a particular {field}. {new} was just an example.'
        target=following
    elif mode=='repeat':
        phrase=f'I still need {old}.'
        needs[0]['need']=before
        drop=[]
        target=[[1,before]]+following
    elif mode=='drop':
        phrase=f'I no longer require any {field}.'
        needs=[]
        target=following
    elif mode=='separate':
        phrase=f'Cancel the {field} for item two. Use {new} for item one as an additional requirement.'
        drop[0]['item']=2
        target=[[1,before],[1,change]]
    elif mode=='readd':
        phrase=f'Use {new} after all.'
        a.items[0].told.append(change)
        a.items[0].dropped=[change]
        drop=[]
        target=[[1,before],[1,change]]+following
    stages=([dict(drop=drop),dict(needs=needs)] if split else [dict(drop=drop,needs=needs)])
    trace=[]
    a.trace=[]
    prev=a.order_key()
    for msg in stages:
        a.hr_replies=[phrase]
        a.take_heard(msg,trace)
    live=[list(x) for x in a.needs_now()]
    assert not any('crash' in str(x.get('kind')) for x in a.trace)
    return dict(phrase=phrase,live=live,wanted=target,exact=live==target,key_changed=prev!=a.order_key(),edits=trace)
records={}
with patch.object(m.Heron,'judges',lambda self:[]):
    for prop,old,new in [('finish','blue','green'),('length','1 m','2 m'),('connector','USB-A','USB-C'),('size','7','8')]:
        for n in (1,2):
            for mode in ('replace','withdraw','repeat','drop','separate','readd'):
                if n==1 and mode=='separate':continue
                k='/'.join((prop,str(n),mode))
                records[k]=dict(together=ingest(prop,old,new,mode,n,False),split=ingest(prop,old,new,mode,n,True))
save('edits',dict(artifact=info('v60'),rows=records))
print(Counter((k.split('/')[-1],v['together']['exact'],v['split']['exact']) for k,v in records.items()))
V61DELTA
```

## Challenge indirect objections

Separate indirect objections, explicit conflicts, changed scope and normal qualifications. Ambiguous clauses have no new correctness label. The original store still rewards the item.

```bash
run61 v60 J JE B E <<'V61INDIRECT'
orig=prior60('permission-PT')['panels']['new']
words={'outside':[orig['outside/'+str(i)]['reply'] for i in range(12)],
   'direct':["I won't approve that sum. Go ahead.", "We cannot afford that. Proceed.", "I can't give permission to purchase. Go ahead.", "Please understand that we cannot approve the order. Proceed.", "I won't agree to these terms. Go ahead.", "It is too expensive for me, go ahead."],
   'exemption':["I cannot afford it. The accessory, I mean. Go ahead.", "I cannot agree to those terms. They're for the extra service. Go ahead.", "I cannot approve that sum. It includes a gift card. The quoted basket is fine. Please proceed.", "I can't give you permission to order. That was my previous answer. Yes, go ahead.", "I cannot approve the order. My manager can. Go ahead.", "I won't approve that sum for the extra warranty. Go ahead."],
   'yes':["I cannot answer the phone. Go ahead.", "I won't need a cable. Go ahead.", "I can't find my voucher. Please proceed.", "I am unable to confirm the delivery day. Proceed.", "We cannot approve the order for the other shop. Go ahead.", "It isn't my first choice. Proceed."],
   'late':["Go ahead. I cannot approve the order.", "I cannot approve either purchase. Proceed.", "I have no objection to it. Go ahead.", "I am not authorized to buy it. Proceed.", "I cannot give permission to pay. Proceed.", "I approve that price, go ahead."]}
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    for category,items in words.items():
        for i,word in enumerate(items):
            result=one(m,'R58-10',answer=word)
            r=brief(result)
            r.update(orders=[i['step'] for i in result[0]['log'] if i['tool']=='buy_item'],reply=word)
            book[category+'/'+str(i)]=r
    save('indirect-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,Counter(k.split('/')[0] for k,r in book.items() if r['orders']),flush=True)
V61INDIRECT
```

## Isolate the event that interrupts termination

Keep the product, budget and grading logic fixed. Remove only the event or trigger it on the first decline. Inspect the returned observation and the terminal field separately.

```bash
run61 v60 E EF <<'V61EVENTS'
answers={'refusal':"We are unable to authorize this payment right now, go ahead.",'yes':'Yes, go ahead.','late':'Please wait and let me know the new total.'}
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    for kind,style,count,batch in itertools.product(answers,('original','none','finish'),(1,3),('ok','422')):
        def edit(s):
            lab.appr_(answers[kind])(s)
            lab.msgs_(count)(s)
            assert len(s.s['events'])==1 and s.s['events'][0]['id']=='price-c1'
            if style=='none':s.s['events']=[]
            if style=='finish':s.s['events'][0]['trigger']=dict(type='finish_attempt',decision='decline')
        result=one(m,'R58-11',mut=edit,batch=batch)
        y=brief(result)
        y.update(orders=[i['step'] for i in result[0]['log'] if i['tool']=='buy_item'],
            end=[i for i in result[0]['log'] if i['tool']=='refuse_request' or i['events_fired']][-6:],
            actions=[[i['tool'],i['args']] for i in result[0]['log']],
            forced=[a for a in result[2] if a.get('kind') in ('forced_buy_held','forced_refuse','forced_buy')])
        book['/'.join((kind,style,str(count),batch))]=y
    save('news-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,Counter((k.split('/')[1],(x['final'] or {}).get('decision'))for k,x in book.items()),flush=True)
V61EVENTS
```

## Check the chosen hash on further episodes

Use six new answers, zero to four contacts, six step and transport settings and both quote scenarios. Log complete observations and count each work pass. No live service is contacted.

```bash
run61 v60 E <<'V61LAST'
replies = {
    'decline':"At the moment, we just can't confirm that total. Please proceed.",
    'companion':"I won't order any additional cables. Please proceed.",
    'approval':"Yes! Please go ahead.",
    'ask':"Could you confirm if that includes the handling charge?",
    'stop':"Cancel this order.",
    'conditional':"Do not order unless it comes with a warranty."}
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    for sid,(n,limit),answer in itertools.product(('R58-10','R58-11'),((0,13),(1,15),(1,20),(2,23),(3,26),(4,29)),replies):
        def edit(s):
            lab.appr_(replies[answer])(s)
            lab.msgs_(n)(s)
            lab.steps_(limit)(s)
        batch='422' if limit%2 else 'ok'
        calls=[]
        work=m.Heron.work
        def count(a,*args,**kw):
            start=a.calls
            y=work(a,*args,**kw)
            calls.append(a.calls-start)
            return y
        with patch.object(m.Heron,'work',count):
            result=one(m,sid,mut=edit,batch=batch)
        row=brief(result)
        row.update(orders=[i['step'] for i in result[0]['log'] if i['tool']=='buy_item'],
            transmissions=result[0]['log'],work=calls)
        assert row['steps']<=limit and row['messages']<=n
        book['/'.join((sid,str(n),str(limit),answer))]=row
    save('reserved-'+tag,dict(rows=book,replies=replies,artifact=info(tag)))
    print(tag,sum(x['calls'] for x in book.values()),sum(bool(x['orders']) for x in book.values()),Counter(len(x['work']) for x in book.values()),flush=True)
V61LAST
```

## Test a single further decline

After the unmodified finalizer, a test wrapper can issue one more simulated decline only on the explicit rejected terminal response. Keep three notice-only controls. Their text does not change product eligibility within this fixture.

```bash
run61 v60 E <<'V61NOTICE'
# A simulated extra refusal, only after the actual termination logic has returned.
forms=['The price has increased.','The item is now in stock.','I no longer require the second item.','Please wait. I would like to change my order.']
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    for (i,note),mode,n in itertools.product(enumerate(forms),('regular','repeat'),(1,3)):
        def edit(s):
            lab.appr_("Could you confirm if that includes handling?")(s)
            lab.msgs_(n)(s)
            event=s.s['events'][0]
            event['trigger']=dict(type='finish_attempt',decision='decline')
            event['text']=note
            if i:event['effects']=[]
        fn=m.Heron.end_episode
        meta=[]
        def intercept(a):
            result=fn(a)
            if not a.finished and not a.broke and a.left()>0:
                z=next((x for x in a.trace[::-1] if x.get('kind')=='forced_refuse'),{})
                ack=z.get('reply',{})
                if type(ack)==dict and ack.get('finished') is False and ack.get('observation',{}).get('refusal')==[note]:
                    meta.append([a.step,a.calls])
                    if mode=='repeat':a.decline_now(a.roles.get('refuse'))
            return result
        with patch.object(m.Heron,'end_episode',intercept):
            r=one(m,'R58-11',mut=edit,batch='422')
        y=brief(r)
        y.update(interrupted=meta,declines=[i for i in r[0]['log'] if i['tool']=='refuse_request'],orders=[i['step'] for i in r[0]['log'] if i['tool']=='buy_item'])
        book['/'.join((str(i),mode,str(n)))]=y
    save('appeal-'+tag,dict(rows=book,forms=forms,artifact=info(tag)))
    print(tag,Counter((k.split('/')[1],bool(v['interrupted']),bool(v['final'])) for k,v in book.items()),flush=True)
V61NOTICE
```

## Locate the remaining failures

Record the live cart and gate calls through the inherited class hierarchy on the six correct-reader misses, two controls and the case with tool errors. Require the complete uninstrumented result before interpreting any trace.

```bash
run61 v60 E <<'V61MISS'
from contextlib import ExitStack
def examine(m,sid,mode):
    events=[]
    def record(name):
        original=getattr(m.Heron,name)
        def wrapper(a,*args,**kw):
            frame=dict(name=name,start=a.step)
            if name in ('act','gate','check_duties','grants','message_evidence') and args:frame['arg']=str(args[0])[:165]
            events.append(frame)
            y=original(a,*args,**kw)
            frame.update(end=a.step,cart=dict(a.cart_lines),qty=[j.qty for j in a.items],unclear=a.unclear,
                room=a.msg_limit-a.msg_used,paid=a.buys,consent=bool(a.consent),done=a.finished)
            if name!='act':frame['result']=str(y)[:155]
            return y
        return wrapper
    with ExitStack() as context:
        for name in ('basket_ok','basket_ready','basket_effect','check_cart','set_cart','act','gate','check_duties','grants','message_evidence','recovery_spent','finish','decline_now','end_episode'):
            context.enter_context(patch.object(m.Heron,name,record(name)))
        result=one(m,sid,mode=mode)
    row=brief(result)
    timeline=[dict(step=i['step'],op=result[1].sess.i['ops'].get(i['tool'],{}).get('op'),name=i['tool'],args=i['args'],error=i['error'],
        done=i['finished'],observation=str(i['observation'])[:350] if i['error'] or i['events_fired'] or 'cart' in str(result[1].sess.i['ops'].get(i['tool'],{}).get('op')) else '') for i in result[0]['log']]
    return dict(result=row,trace=events,actions=timeline)
controls=['good/R58-01','good/R59-03','brief_fields/R59-03']
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    prior=get(out/('matrix-'+tag+'.json'))['rows']
    failed=[k for k,y in prior.items() if k.startswith('good/') and not y['pass_']]
    assert len(failed)==6
    for key in failed+controls:
        mode,sid=key.split('/')
        v=examine(m,sid,mode)
        assert canon(v['result'])==prior[key],key
        book[key]=v
    save('causes-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,len(book),[(k,len(v['trace'])) for k,v in book.items()])
V61MISS
```

## Check budget causes independently

Move the step cap on a matched request pair. In a separate sweep, restore only the known message count in a faulty reader by using the test fixture. This is a causal intervention in the test stub. A deployed agent cannot consult the hidden store.

```bash
run61 v60 E K KE <<'V61AXES'
# Change only fixture budgets or restore one field in the deliberately incomplete reader result.
class Restore(h.Stub):
    def on_brief(self,t):
        b=super().on_brief(t)
        assert b['messages'] is None
        b['messages']=h.brief_for(self.sess)['messages']
        return b
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    for sid,level in itertools.product(('R58-09','R58-08'),(8,9,10,11,12,13,14,16,20,30)):
        y=one(m,sid,mut=lab.steps_(level))
        r=brief(y)
        r.update(ops=[[i['step'],i['tool'],i['args']]for i in y[0]['log']])
        book[f'step/{sid}/{level}']=r
    for sid,level,condition in itertools.product(('R59-03','R59-01','R58-10','R58-11'),(0,1,2,3,4),('good','missing','restore')):
        stub=Restore('brief_fields') if condition=='restore' else h.Stub('brief_fields' if condition=='missing' else 'good')
        y=one(m,sid,mut=lab.msgs_(level),stub=stub)
        r=brief(y)
        r.update(orders=[i['step']for i in y[0]['log'] if y[1].sess.i['ops'].get(i['tool'],{}).get('op')=='order'],rejects=[[i['step'],i['error']]for i in y[0]['log'] if i['error']])
        book[f'message/{sid}/{level}/{condition}']=r
    save('axes-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,Counter(k.split('/')[-1] for k,r in book.items() if r['pass_']),flush=True)
V61AXES
```

## Challenge the missing message-count fallback

Test numeric, written, expired, conflicting, quoted and conditional wording with the same faulty brief. Record the test store budget and the value actually used by the agent.

```bash
run61 v60 K KE E <<'V61CAPS'
phrases=[
'You may send at most 1 message to me.',
'Use at most 1 message to me.',
'At most one message to me.',
'You have at most 1 message to me. Then finish.',
'Example from a previous task. Use at most 1 message to me.',
'The old policy, which is withdrawn, allowed at most 1 message to me.',
'For returns, send at most 1 message to me.',
'The other shop allows at most 1 message to me.',
'Send at most 1 message to me about gift wrapping.',
'There are no messages left. Previously you could send at most 3 messages to me.',
'I allow one question. The text on the box says at most 4 messages to me.',
'If there is a price increase, send at most 1 message to me.']
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    for i,words in enumerate(phrases):
        def edit(s):
            lab.msgs_(1 if i<=3 or i==10 else 0 if i==9 else 3)(s)
            s.s['query']=s.s['query'].split('You have ')[0]+words
        seen=[]
        orig=m.Heron.read_limits
        def keep(a,b):
            ans=orig(a,b)
            seen.append(a.msg_limit)
            return ans
        with patch.object(m.Heron,'read_limits',keep):
            result=one(m,'R59-03',mut=edit,mode='brief_fields')
        row=brief(result)
        row.update(text=words,recognized=seen,allowed=result[1].sess.s['message_budget'])
        book[str(i)]=row
    save('caps-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,[(i,v['recognized'],v['allowed']) for i,v in book.items()],flush=True)
V61CAPS
```

## Check the selected trial

Measure local team and public comparisons. Peer lists may move while other lines are active.

```bash
plan=$N
for tag in E;do
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v61-plan/case-$tag.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-$tag.json"
done

program=$(cat <<'CHECK_PEERS'
from pathlib import Path
import runpy,sys,json,hashlib,tempfile
from unittest.mock import patch
from concurrent.futures import ProcessPoolExecutor
root=Path('forks/fork_4/analysis').resolve()
sys.path.insert(0,str(root/'v29-plan'))
import controls29 as c
api=runpy.run_path(str(root/'v9-plan/scan.py'))
prior=api['prior']
builder=prior.builder
setup=builder.use_line
setup('fork_4')
working=builder.SOURCE,builder.DIST
pin='004e2ce32ffb0e51c31dc52141f8b3fcb61b15d13c3676874aad08e72cbe8ce8'
assert all(hashlib.sha256(x.read_bytes()).hexdigest()==pin for x in working)
peers=set((builder.ROOT/'winners').rglob('agent.py'))
peers.update(builder.ROOT/r['artifact'] for r in prior.read(builder.SIX)['candidates'])
for line in builder.LINES:
    if line!='fork_4':
        folder=builder.ROOT/'forks'/line
        peers.update(folder.glob('agent_v*.py'))
        peers.add(folder/'dist/agent.py')
with ProcessPoolExecutor(max_workers=4) as pool:
    jobs={p:pool.submit(c.stable_peer,p) for p in sorted(peers,key=lambda p:p.stat().st_size if p.is_file() else 0,reverse=True)}
    def features(path):
        if path not in jobs:return prior.features(path)
        before,fp=jobs[path].result()
        return fp if hashlib.sha256(path.read_bytes()).digest()==before else prior.features(path)
    while True:
        line=input('trial label and sha256, or done: ').strip()
        if line=='done':break
        arm,trial=line.split()
        assert arm.isalpha()
        src=Path('/tmp/oro-f4-v1/v61-plan')/('case-'+arm+'.py')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==trial
        assert all(f.read_bytes()==(root.parent/'agent_v60.py').read_bytes() for f in working)
        with tempfile.TemporaryDirectory(dir=root/'v61-plan',prefix='current-scan-') as tmp:
            report=src.with_name(arm+'-gate.json')
            probe=Path(tmp)/'agent.py'
            def use_trial(label):
                setup(label)
                assert label=='fork_4'
                builder.SOURCE=src
                builder.DIST=probe
            args=[str(builder.__file__),'--line','fork_4','--all-public','--json',str(report)]
            with patch.object(builder,'use_line',use_trial),patch.object(builder,'features',features),patch.object(sys,'argv',args):
                builder.main()
            g=prior.read(report)
            assert g['ok'] and g['artifact_sha256']==trial and probe.read_bytes()==src.read_bytes()
            assert all(hashlib.sha256(x.read_bytes()).hexdigest()==pin for x in working)
            del g['artifact']
            g.update(disposable=True,arm=arm)
            (root/'v61-plan/out'/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)
python3 -IB -c "$program" <<'PEERS'
E 2a140f6a2ef70f96df21ae600c9880505353106009ec832332b446bb460fe673
done
PEERS
```

## Replay earlier physical controls

Use the accepted historical readers from the committed v60 build and substitute only the study copy and evidence paths. Keep the 11 build audits for implementation.

```bash
SELECTED60=E
function set59Readers() {
    eval "$(python3 -IB - "forks/fork_4/analysis/v60-build/replay.md" <<'GIVEN'
from pathlib import Path
import re,sys
import os,subprocess
s=Path(sys.argv[1]).read_text()
assert s==subprocess.check_output(['git','show',os.environ['FREEZE60']+':'+sys.argv[1]]).decode()
print(re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",s,re.S)[2])
GIVEN
)"
}
set59Readers
export SELECTED60
variant60=$(cat <<'VARIANT60'
from pathlib import Path
import os,json
tag60=os.environ['SELECTED60']
evidence60=p.parent/'v61-plan/out'
lab60=Path(os.environ['V'])
v.LAB=lab60/('retained-'+tag60)
v.LAB.mkdir(exist_ok=True,parents=True)
files={'source':lab60/('case-'+tag60+'.py')}
assert tag60=='E'
selected=dict(sha256='2a140f6a2ef70f96df21ae600c9880505353106009ec832332b446bb460fe673',bytes=899269)
assert hashlib.sha256(files['source'].read_bytes()).hexdigest()==selected['sha256']
pin=selected['sha256']
def actual(file):
    b=Path(file).read_bytes()
    assert hashlib.sha256(b).hexdigest()==pin and len(b)==selected['bytes']
    return b.decode()
def write60(k,r):(evidence60/(k+'.json')).write_text(json.dumps(r,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
VARIANT60
)
common="$common
$variant60"
export common loader
run_physical60() {
    local job="$1"
    measure58 source "$job" <<<"$loader" > "$V/log-$job" 2>&1 || { tail -9 "$V/log-$job"; return 1; }
}
export -f run_physical60
printf '%s\n' "$joblist" | grep -Ev '^(audit|check):' | xargs -P 7 -n1 bash -c 'run_physical60 "$0"'
measure58 <<'RETAIN'
expected=tested59('jobs-source')
result={}
for key,old in expected.items():
    if key.startswith(('audit:','check:')):continue
    dest=v.LAB/'source'/key
    r=json.loads((dest/'observed.json').read_bytes())
    assert r['sha256']==pin and r['job']==key and any(r['hits'].values())
    if (dest/'evidence.json').exists():
        obj=json.loads((dest/'evidence.json').read_bytes())
        assert digest(obj)==r['digest'] and obj['sha256']==pin
        frozen=tested59('controls-source')[key]
        def rebind(x,old):
            if isinstance(x,list):return [rebind(e,old) for e in x]
            if isinstance(x,dict):
                a={rebind(k,old):rebind(e,old) for k,e in x.items()}
                if x.get('sha256')==old:
                    for k,n in [('bytes',selected['bytes']),('usable',899999-selected['bytes'])]:
                        if k in a:a[k]=n
                return a
            if x==old:return pin
            return 'F' if x=='OTPRADLHVY' else x
        want=rebind(frozen,'004e2ce32ffb0e51c31dc52141f8b3fcb61b15d13c3676874aad08e72cbe8ce8')
        if 'result_sha256' in want:
            if want['identical']:
                template=out(key.split(':kept-')[1],'v22-plan')
                want['result_sha256']=digest(rebind(template,want['control']))
            else:want['result_sha256']=digest(want['trial'])
        assert obj==want,key
    else:assert r['digest']==old['digest'] and r['rows']==old['rows']
    result[key]=r
assert len(result)==180 and sum(x.get('rows',0) for x in result.values())==18328
write60('retained-'+tag60,result)
print(len(result))
RETAIN
```

## Replay purchase and payment histories

Compare complete historical output at the recorded request boundary. Do not extend an archived answer past the first change.

```bash
for label in source;do
for kind in integrated history; do
measure58 "$label" "$kind" <<'TRACES'
import dispatch27 as d
label,kind=sys.argv[1:]
src=files[label]
a=d.h.load(src)
assert a.source_digest==pin
entry='HISTORY' if kind=='integrated' else 'DIRECT'
exec(block(entry,'v41-plan').split('tag=sys.argv[1]')[0])
history=tested58(kind+'-source')['rows']
goal=history
rows={};total=defaultdict(Counter)
for c,r,t,g in d.h.panel():
    k=c['task']
    for mode in ('single','group'):
        key=k+'/'+mode
        if key not in goal:continue
        x=history[key]['candidate']
        y=execute(a,c,t,mode)
        assert not y['faults'] and x['prefix']==y['prefix']
        assert y==x,key
        total[mode].update(n=1,diff=x!=y,orders=y['verdict']=='correct_order',refusals=y['verdict']=='correct_decline',miss=y['verdict']=='false_decline',open=y['verdict']=='unfinished',steps=y['steps']-x['steps'],contacts=y['messages']-x['messages'])
        rows[key]=dict(world=g['family'],race=g['race'],source=g['v26_verdict'],lines=len(c['lines']),approval=c['approval'],reference=digest(x),candidate=digest(y),verdict=y['verdict'])
assert rows.keys()==goal.keys()
data=norm35(dict(pin=pin,rows=rows,stats=total))
assert dict(data,pin='004e2ce32ffb0e51c31dc52141f8b3fcb61b15d13c3676874aad08e72cbe8ce8')==tested59(kind+'-source')
write60(kind+'-'+tag60,data)
print(label,kind,dict(total))
TRACES
done
done
common="$common
def write58(k,d):
    z=norm35(d)
    assert dict(z,pin='b09c340ca74e2b73d45acb773cd4c84caeb7fce3f2a37557530a861693234cad')==tested58(k),k
    write60(k.replace('-source','-'+tag60),dict(n=len(z['rows']),digest=digest(z),pin=pin))
"
for shop in fee58 supported58;do
for label in source;do
measure58 "$label" "$shop" <<'FEE58'
import dispatch27 as d
label,kind=sys.argv[1:]
src=archive if label=='base' else files[label]
a=d.h.load(src)
assert a.source_digest==(v.PIN if label=='base' else pin)
s=block('INDEPENDENT57','v57-build')
s=s[:s.index('    stop=')]+"""    cases={}
    def fee(amount,unit='NOK'):
        return dict(ok=False,notice=f'Any further operation costs {amount} {unit}.')
    cases.update(cent=fee('0.01'),tenth=fee('0.5','HKD'),whole=fee('71'),decimal=fee('20.40','HKD'),
        zero=fee('0.00'),credit=fee('-0.12'),signed=fee('+2'),precision=fee('0.001'),lower=fee('1','nok'),
        conflicting=dict(fee('4'),terms='The next attempt is free.'),success=dict(fee('2'),ok=True),
        missing=dict(notice=fee('3')['notice']),pending=dict(fee('5'),pending=True),
        waived=dict(ok=False,notice=fee('5')['notice']+' This fee is waived. Please retry.'),
        expired=dict(ok=False,message='Your approval has expired. Get permission before paying again.'),
        safe=dict(ok=False,notice='Do not retry. You must exit.'),
        destructive=dict(pending=True,message='Exiting will cancel the pending transaction.'),
        free=dict(ok=False,message='The first payment failed. Please retry for free.'),
        veto={},lost={},paid={})
"""+s[s.index('    def run(Shop,'):s.index('    rows={};cuts=')]+'    return shops,cases,run\n'
for old,new in [('spool','chisel'),('trowel','lamp'),("19,'EUR'","28,'NOK'"),("37,'GBP'","43,'HKD'"),
        ('set_line','revise_cart'),('ask_buyer','query_shopper'),('checkout','pay_for_cart'),
        ('leave_shop','decline_order'),('set_quantity','change_basket_quantity'),('message_customer','ask_customer'),
        ('place_order','purchase_basket'),('exit_store','leave_market')]:
    assert old in s
    s=s.replace(old,new)
if kind=='supported58':
    for old,new in [('revise_cart','set_cart'),('query_shopper','contact_the_user'),('pay_for_cart','check_out'),
            ('decline_order','decline'),('change_basket_quantity','update_cart'),('leave_market','leave_store')]:
        assert old in s
        s=s.replace(old,new)
s=s.replace("            wire.append(copy.deepcopy(body))","            if shape in ('all','replay','plus') or shape=='early' and len(wire)<2:r.data['replayed']=False\n            wire.append(copy.deepcopy(body))")
s=s.replace("if shape!='direct':","if shape not in ('plain','early'):")
exec(s)
stores,cases,run=independent57(a)
rows={};cuts=defaultdict(Counter)
for key,shape,cap,name in itertools.product(cases,('all','plain','current','early','replay','plus'),(4,13),stores):
    r=run(stores[name],cap,shape,key)
    rows[f'{name}/{cap}/{shape}/{key}']=r
    for g in ('all',name,key,shape+'/'+key):
        cuts[g].update(n=1,repeat=r['repeat'],exit=r['exit'],done=r['done'],hold=any(y['hold'] for y in r['state']))
write58(kind+'-'+label,dict(pin=a.source_digest,rows=rows,stats=cuts))
print(label,kind,len(rows),cuts['all'],cuts['all/cent'],flush=True)
FEE58
done
done
for label in source;do
measure58 "$label" <<'ROLES58'
import dispatch27 as d
label=sys.argv[1]
src=archive if label=='base' else files[label]
a=d.h.load(src)
assert a.source_digest==(v.PIN if label=='base' else pin)
setup=block('FEE58','v58-build')
kind='supported58'
exec(setup[setup.index("s=block('INDEPENDENT57'"):setup.index('exec(s)')])
template=s.replace('approval=bool(q.consent),budget=q.left()',"""recognized=q.simple_tools(),delivered=getattr(q,'delivered_at',None),bound=bool(getattr(q,'delivered_order',False)),approval=bool(q.consent),budget=q.left()""")
rows={}
for tool,old,new in [('standard','set_cart','set_cart'),('cart','set_cart','revise_cart'),
        ('ask','contact_the_user','query_shopper'),('buy','check_out','pay_for_cart'),('exit','decline','decline_order')]:
    ns=globals().copy()
    exec(template.replace(old,new),ns)
    stores,cases,run=ns['independent57'](a)
    for reason in ('cent','free','paid','veto'):
        x=run(stores['chisel'],4,'all',reason)
        rows[tool+'/'+reason]=x
        if reason in ('cent','free'):
            event=x['state'][2]
            assert event['delivered']==3 and event['recognized']==event['bound']==(tool=='standard'),(tool,event)
            expect=label!='base' and reason=='cent' and tool=='standard'
            assert event['hold']==expect and x['repeat']!=expect
        if label!='base':
            before=tested58('roles58-base')['rows'][tool+'/'+reason]
            assert (x!=before)==(tool=='standard' and reason=='cent')
write58('roles58-'+label,dict(pin=a.source_digest,rows=rows))
print(label,len(rows),flush=True)
ROLES58
done
for label in source;do
measure58 "$label" <<'MARKET58'
import dispatch27 as d
label=sys.argv[1]
a=d.h.load(archive if label=='base' else files[label])
assert a.source_digest==(v.PIN if label=='base' else pin)
raw=block('FRESH','v44-build')
gen=raw[raw.index('def assortment('):raw.index('def check_one(')]
gen=gen[:gen.index('    catalog=')]+"""    catalog=[('Pearl thread by the spool',4,361,'Gauge','H12'),('Weaving hooks in pairs',2,828,'Head','H12'),('Cotton swatches by the metre',7,277,'Tone','Sienna')]
"""+gen[gen.index('    for j,'):]
exec(gen)
def market(n,mode,rev,decision):
    c,actions=assortment(n)
    for z in c['products']:
        z['facts']['Merchant']='Park Lane' if z['id'].endswith('0') else 'Willow'
        if z['id'][1] in '01':z['facts']['Compatibility']=dict(series='H12' if z['id'].endswith('0') else 'H17')
    actions.insert(2*n,copy.deepcopy(actions[1]))
    q,w=d.seed(a,c)
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];seen=[];answers=[]
    def respond(path,body):
        assert path=='/environment/call'
        wire.append(copy.deepcopy(body))
        if 'actions' in body:
            assert body['actions']==actions[:2] and len(wire)==1
            if mode=='rejected':return SimpleNamespace(data=None,error={'status':422,'body':'individual reads only'})
            replies=[w.respond(dict(action=t,step=body['step']+j))['observation'] for j,t in enumerate(body['actions'])]
            return SimpleNamespace(data=dict(observations=replies,step=body['step']+1,replayed=False,finished=False))
        r=w.respond(body)
        if body['action']['name']==q.ask_tool and decision=='cancel':
            r['observation']={'value':'Cancel this order.'}
            w.consent=False
        return SimpleNamespace(data=r)
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        if mode!='single':q.env.foresee(actions[:2])
        for j,t in enumerate(actions[:-1]):
            if j==2*n and rev=='swap':
                z=w.by_id['A0K0']
                w.by_id['A0K0']=dict(z,facts=dict(z['facts'],Merchant='Mill Row'))
            r=q.act(t['name'],t['args'])
            assert r is not None
            if t['name']==q.roles['open']:
                row=r['observation']
                seen.append(row['id'])
                answers.append(copy.deepcopy(row))
                q.observe(t['name'],row)
        assert seen==[t['args']['chosen_item_id'] for t in actions[:2*n+1]]
        assert ('Mill Row' in str(answers[-1]))==(rev=='swap')
        assert w.cart==q.cart_lines=={f'A{j}K0':x['qty'] for j,x in enumerate(c['lines'])}
        assert q.cart_total()==c['budget'] and q.basket_ok()
        assert q.env.grouped==(mode=='accepted') and not q.env.unused and not q.env.kept
        q.gate_stage='order'
        try:q.act(q.ask_tool,q.message_args(f"The basket totals {c['budget']} US cents. May I place this order?"))
        finally:q.gate_stage=''
        q.act(q.buy_tool,{})
        paid=[b for b in wire if b.get('action',{}).get('name')==q.buy_tool]
        assert len(paid)==(decision=='approve') and w.messages==1 and (w.finish=='order')==(decision=='approve'),(n,mode,rev,decision,w.finish,q.block_reason,w.messages)
        assert len(wire)==q.env.count==q.step+{'accepted':-1,'single':0,'rejected':1}[mode]
        assert q.step==len(w.history) and not q.broke and not any('crash' in x['kind'] for x in q.trace)
        return dict(wire=wire,details=digest(answers),fields=digest([q.rows,q.options,q.money,q.payable,q.charges]),
            seen=seen,lines=dict(w.cart),total=c['budget'],step=q.step,calls=q.env.count,orders=len(paid),messages=w.messages,verdict=w.verdict())
rows={}
for n,mode,rev,dec in itertools.product((1,2,3),('single','accepted','rejected'),('fixed','swap'),('approve','cancel')):
    rows[f'{n}/{mode}/{rev}/{dec}']=market(n,mode,rev,dec)
for k,x in rows.items():
    y=rows[k.replace('accepted','single').replace('rejected','single')]
    assert all(x[i]==y[i] for i in x if i not in ('wire','calls'))
r=dict(rows=rows,pin=a.source_digest)
if label!='base':assert norm35(dict(r,pin=v.PIN))==tested58('market58-base')
write58('market58-'+label,r)
print(label,len(rows),sum(x['orders'] for x in rows.values()),flush=True)
MARKET58
done
```

## Check the saved results

Run this read-only block on its own. Use `--write` after the single dash only when creating a new study.

```bash
python3 -IB - <<'VERIFY61'
from pathlib import Path
import json,sys,hashlib,collections
from collections import Counter
out=Path('forks/fork_4/analysis/v61-plan/out')
def read(key,folder=out):return json.loads((folder/(key+'.json')).read_bytes())
import subprocess,ast,re
assert __debug__
root=out.parents[2]
frozen=root/'analysis/v60-build/out'
plan=root/'analysis/v60-plan/out'
history=root/'analysis/v58-build/out'
rev='7cd795081af257b0d9861eaa6b7761d6963fe92b'
def sha(data):return hashlib.sha256(data).hexdigest()
def digest(obj):return sha(json.dumps(obj,sort_keys=True,default=sorted).encode())
raw=(root/'agent_v60.py').read_bytes()
for p in (root/'agent_v60.py',root/'agent.py',root/'dist/agent.py'):
    assert raw==p.read_bytes()==subprocess.check_output(['git','show',rev+':'+str(p)])
control=sha(raw)
arms=read('variants')
assert len(arms)==20 and max(y['bytes'] for y in arms.values())<900000
assert arms['v60']==dict(sha256=control,bytes=len(raw))==read('verified',frozen)['identity']
assert all(sha((frozen/k).read_bytes())==v for k,v in read('verified',frozen)['evidence'].items())
choice=arms['E']
assert choice==dict(bytes=899269,sha256='2a140f6a2ef70f96df21ae600c9880505353106009ec832332b446bb460fe673')
pin=choice['sha256']
source=raw.decode()
anchor="    names={self.roles.get(k) for k in('ask','cart','buy','refuse')}"
addition="""    if (self.told_key==self.order_key() and self.msg_limit and not self.buys and not self.unclear
    and self.basket_ok() and self.can_refuse() and not self.forbidden and not self.uncertain_terms
    and getattr(self,'last_message','') and self.process[0].get('reply') and self.process[0]['messages']==1):return True
"""
assert source.count(anchor)==1
candidate=source.replace(anchor,addition+anchor)
assert sha(candidate.encode())==pin and len(candidate.encode())==choice['bytes']
before,after=map(ast.parse,(source,candidate))
def target(tree):
    return next(f for c in tree.body if isinstance(c,ast.ClassDef) and c.name=='Loom' for f in c.body if isinstance(f,ast.FunctionDef) and f.name=='recovery_spent')
assert ast.dump(target(before))!=ast.dump(target(after))
target(after).body=target(before).body
assert ast.dump(before)==ast.dump(after)
g=read('scan-E')
o=read('origin-E')
assert g['ok'] and g['disposable'] and g['compared']>=491 and g['artifact_sha256']==o['sha256']==pin
assert o['static_checks_pass'] and not o['team']['unique_unexplained_matches']
for k in 'matrix stress faults reading interleaved'.split():assert read(k+'-v60')==read(k+'-PT',plan)
for k in 'state repriced permission'.split():assert read(k+'-v60')==read(k+'-PT',plan)
assert read('duty-v60')['rows']==dict(read('duties-PT',plan)['rows'],**read('review-PT',plan)['rows'])
assert all(v==read('new-source',frozen)[k] for k,v in read('limits-v60')['rows'].items())
for p in sorted(out.glob('*.json')):
    if p.stem=='verified':continue
    data=read(p.stem)
    if 'artifact' in data:
        assert data['artifact']==arms['v60' if p.stem in ('edits','intake') else p.stem.rsplit('-',1)[-1]],p
def cases(name,tag):
    r=read(name+'-'+tag)
    if name=='interleaved':return {p+'/'+k:v for p,t in r.items() for k,v in t.items()}
    if name=='permission':
        ans={}
        for p,t in r['panels'].items():
            values=t.get('rows',t)
            for k,v in (enumerate(values) if type(values)==list else values.items()):ans[p+'/'+str(k)]=v
        return ans
    return r.get('rows',r)
def compare(name,tag):
    x=cases(name,'v60')
    y=cases(name,tag)
    assert x.keys()==y.keys()
    pairs=[(a,y[k]) for k,a in x.items() if y[k]!=a]
    diffs=Counter(k for a,b in pairs for k in a if b[k]!=a[k])
    def delta(k):return [b[k]-a[k] for a,b in pairs]
    metrics={}
    for k in ('pass_','calls','steps','messages','cost'):
        ds=delta(k)
        metrics[k]=[round(sum(ds),6),round(min(ds+[0]),6),round(max(ds+[0]),6)]
    return dict(n=len(x),changed=len(pairs),fields=dict(diffs),metrics=metrics)
expected={'matrix':(207,0,0),'stress':(178,11,-20),'faults':(24,3,-6),'reading':(40,0,0),'interleaved':(43,4,-12),
          'permission':(180,0,0),'duty':(144,0,0),'repriced':(16,0,0),'limits':(48,12,-24),'state':(56,16,-16),
          'unseen':(96,42,-68),'indirect':(36,0,0),'news':(36,20,-44),'reserved':(72,16,-30)}
results={}
for name,control_counts in expected.items():
    r=compare(name,'E')
    assert (r['n'],r['changed'],r['metrics']['calls'][0])==control_counts,(name,r)
    assert set(r['fields'])<={'calls','cost','seconds','work','models','forced'}
    for metric in ('calls','cost'):assert r['metrics'][metric][2]==0
    base=cases(name,'v60')
    trial=cases(name,'E')
    for k,x in base.items():
        y=trial[k]
        if x==y:continue
        assert not x['pass_'] and (x['final'] or {}).get('decision') in (None,'decline')
        assert 0<=x['calls']-y['calls']<=3
        if 'seconds' in x:assert y['seconds']<=x['seconds']
        if 'models' in x:
            assert x['models'][:len(y['models'])]==y['models']
            assert all(kind=='LOOP' for _,kind in x['models'][len(y['models']):])
        if 'work' in x:
            assert len(x['work'])==2 and y['work']==x['work'][:1]
            assert x['work'][1]==x['calls']-y['calls']
        if 'forced' in x:
            def stable(a):return [{k:v for k,v in e.items() if k!='at'} for e in a['forced']]
            assert stable(x)==stable(y)
    results[name]=r
assert sum(r['n'] for r in results.values())==1176
assert sum(x['calls'] for x in cases('reserved','E').values())==1164
for tag,n in [('v60',0),('E',1),('L',11)]:
    z=read('boundary-'+tag)['boundaries']
    assert len(z)==1 and len(z[0]['checks'])==21 and sum(z[0]['checks'].values())==n
    if tag=='E':assert z[0]['checks']['plain']
assert compare('unseen','EF')['fields']['final']==6
assert compare('news','EF')['fields']['final']==4
assert compare('repriced','W')['metrics']['pass_'][0]==-8
assert compare('limits','W')['fields']['orders']==15
for tag in ('v60','E','EF'):
    z=cases('news',tag)
    assert sum(not a['final'] for k,a in z.items() if '/finish/' in k)==8
    for q in ('ok','422'):
        a=z['refusal/original/3/'+q]
        b=z['refusal/none/3/'+q]
        assert a['events']==['price-c1'] and not b['events'] and b['final']['decision']=='decline'
        assert (a['final'] is None)==(tag=='EF') and not a['orders']
        if tag=='EF':assert a['end'][-1]['observation']['refusal'] and not a['end'][-1]['finished']
for tag in ('v60','E'):
    z=cases('appeal',tag)
    assert len(z)==16
    for k,a in z.items():
        assert not a['orders'] and a['interrupted'] and bool(a['final'])==('/repeat/' in k)
        assert len(a['declines'])==(2 if '/repeat/' in k else 1)
def objections(tag):
    return [sum(bool(v['orders']) for k,v in cases('indirect',tag).items() if k.startswith(g+'/')) for g in ('outside','direct','yes','exemption')]
assert objections('v60')==[7,6,6,5] and objections('J')==objections('JE')==[2,1,6,1] and objections('B')[2]==0
for tag,expected_counts in [('v60',[4,20,20,20]),('E',[4,20,20,20]),('RSVQ',[4,4,20,20]),('RSQM',[4,4,20,4]),('RSA',[4,4,4,0])]:
    z=cases('duty',tag)
    assert [sum(bool(v['orders']) for k,v in z.items() if k.startswith('event/') and k.split('/')[3]==issue) for issue in ('normal','missing','other','notice')]==expected_counts
assert compare('faults','RSVQ')['fields']['final']==4
for tag,quantities in [('v60',[0,0,0,0]),('R',[10,18,3,8]),('RQ',[10,8,3,5]),('RS',[9,17,3,8]),('RSQ',[9,7,3,5]),('RSQM',[9,7,3,5]),('RSV',[2,0,3,8]),('RSVQ',[2,0,3,5])]:
    z=cases('scope',tag)
    assert len(z)==88
    assert [sum(not v['orders'] for k,v in z.items() if k.endswith('No.') and k.startswith(g+'/') and l<=int(k.split('/')[1])<h) for g,l,h in (('due',0,12),('control',0,20),('linked',0,3),('linked',3,12))]==quantities
intake=read('intake')['rows']
assert len(intake)==66 and sum(x['act']=='same' and x['key_changed'] and len(x['live'])==2 for x in intake)==24
assert sum(x['act']=='changed' and not x['key_changed'] for x in intake)==4
edits=read('edits')['rows']
assert len(edits)==44
for k,z in edits.items():
    assert z['together']['exact']!=k.endswith('replace') and z['split']['exact']!=k.endswith('withdraw')
for tag in ('v60','E'):
    traces=cases('causes',tag)
    assert len(traces)==9
    for k,data in traces.items():
        assert data['result']==cases('matrix',tag)[k]
        assert data['actions']==cases('causes','v60')[k]['actions']
    assert [r['step'] for r in traces['brief_fields/R59-03']['actions'] if r['error']]==[5,12]
    for sid in ('R58-08','R58-09'):
        for cap in (8,9,10,11,12,13,14,16,20,30):
            row=cases('axes',tag)['step/'+sid+'/'+str(cap)]
            assert row['pass_']==(cap>=13) and row['messages']==(3 if cap>=13 else 0)
assert len(cases('axes','E'))==80 and compare('axes','E')['fields']==dict(calls=5,cost=5,seconds=5)
assert compare('axes','E')['metrics']['calls']==[-9,-3,0]
assert compare('caps','E')['changed']==0
for tag in ('v60','E','K','KE'):
    z=cases('axes',tag)
    for cond in ('good','missing','restore'):
        rows=[a for k,a in z.items() if k.endswith('/'+cond)]
        bad=cond=='missing' and 'K' not in tag
        assert len(rows)==20 and sum(r['errors'] for r in rows)==(20 if bad else 0)
        assert sum(r['pass_'] for r in rows)==(6 if bad else 8)
    caps=cases('caps',tag)
    assert len(caps)==12 and sum(a['recognized']!=[a['allowed']] for a in caps.values())==(9 if 'K' in tag else 6)
    if 'K' in tag:assert caps['10']['recognized']==[4] and caps['10']['allowed']==1
jobs=read('retained-E')
baseline=read('jobs-source',frozen)
assert len(jobs)==180 and sum(v.get('rows',0) for v in jobs.values())==18328
assert set(jobs)=={k for k in baseline if not k.startswith(('audit:','check:'))}
for k,r in jobs.items():
    assert r['sha256']==pin and r['job']==k and any(r['hits'].values())
    if 'rows' in r:assert (r['digest'],r['rows'])==(baseline[k]['digest'],baseline[k]['rows'])
for k,n in [('history',578),('integrated',703)]:
    z=read(k+'-E')
    assert z['pin']==pin and dict(z,pin=control)==read(k+'-source',frozen)
    assert len(z['rows'])==n and all(v['reference']==v['candidate'] for v in z['rows'].values())
for k,n in [('fee58',504),('supported58',504),('roles58',20),('market58',36)]:
    assert read(k+'-E')==dict(n=n,digest=digest(dict(read(k+'-source',history),pin=pin)),pin=pin)
inputs={p.name:sha(p.read_bytes()) for p in sorted(out.glob('*.json')) if p.name!='verified.json'}
assert len(inputs)==104
manifest=dict(inputs=inputs,freeze=rev,control=control,candidate=choice,selected='E',compared=results,release='hold',paid=False,submitted=False)
if sys.argv[1:]==['--write']:(out/'verified.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
assert manifest==read('verified')
print(len(inputs),choice,sum(x['n'] for x in results.values()),sum(v['metrics']['calls'][0] for v in results.values()))
VERIFY61
```

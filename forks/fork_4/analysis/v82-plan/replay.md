# Reproduce the post-freeze investigation

Use Bash and isolated Python 3.12 from the private ORO Git root, a clean [v81 checkout](../../agent_v81.json), this recipe and fresh scratch space. Only temporary trials are built. No live agent, shop, external model or order service is called. The measurements retain the grade attached to each fixture. After inspection these cases are development controls.

Run the cells below from this document. Optional arguments after the Python standard input marker select jobs. The comparison for the two historical dispatch suites reuses the setup block from the [physical verification](../v81-build/replay.md#environment). Precheck preserves the superseded KY inventory. Scan checks IKLY. The scoring tables and the six locked reruns come last. Record the current peer inventory and timings on a new run. Only the local temporary directory receives the raw outputs. The [verification recipe](verify.md) checks the recorded evidence independently.

```bash
set -euo pipefail
python3 -IB - <<'REPLAY82'
from pathlib import Path
import re,subprocess,sys
doc=Path('forks/fork_4/analysis/v82-plan/replay.md').read_text()
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.M|re.S))
jobs='ambiguity speakers conflicts notices originators pronouns amounts precheck pilot grammar scan search approval recheck binding speech decision permutations builders unseen holdout stores revision clock finance archive carry tables locked'.split()
assert set(cells)=={'common',*jobs}
for k in sys.argv[1:] or jobs:
    print(k,flush=True)
    subprocess.run([sys.executable,'-IB','-'],input=(cells['common']+'\n'+cells[k]).encode(),check=True)
REPLAY82
```

### common

```python
from pathlib import Path
import ast,sys,re,hashlib,copy,json,subprocess,csv,itertools
from types import SimpleNamespace
from unittest.mock import patch
from collections import Counter,defaultdict
assert sys.flags.isolated and sys.flags.dont_write_bytecode and __debug__
root=Path('forks/fork_4')
f=root
state=root/'analysis/v77-state'
study=root/'analysis/v78-plan'
lab=root/'analysis/v81-build'
older=root/'analysis/v79-plan'
prev=root/'analysis/v80-plan'
work=Path('/tmp/oro-f4-v1/v82-study')
out=work/'out'
out.mkdir(parents=True,exist_ok=True)
def get(p):return json.loads(p.read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
h=sha
def save(k,d):(out/(k+'.json')).write_text(json.dumps(d,sort_keys=True,ensure_ascii=False,indent=1)+'\n')
def pack(d):return json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def digest(d):return sha(json.dumps(d,sort_keys=True,ensure_ascii=False,default=sorted).encode())
def blocks(p):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",p.read_text(),re.S|re.M))
past=blocks(state/'replay.md')
current=blocks(study/'replay.md')
initial=blocks(root/'analysis/v77-plan/replay.md')
cells=blocks(prev/'replay.md')
cells81=blocks(root/'analysis/v81-plan/replay.md')
for path in (root/'analysis/v81-plan',prev,older,study,state,root/'analysis/v77-plan'):
    assert sha((path/'replay.md').read_bytes())==get(path/'out/verified.json')['recipe']
source='7e3bd0de025f054680aa148b5731a2074c4124e4'
freeze='f2fa30e04560868ebcd4aa9116c2e2ec6156bfcd'
dist='e4bd1afff2e3a65fabce60af83798f3ba8c5b90e'
base=(root/'agent_v81.py').read_bytes()
assert base==subprocess.check_output(['git','show',freeze+':'+str(root/'agent_v81.py')])
assert base==subprocess.check_output(['git','show',dist+':'+str(root/'dist/agent.py')])
assert get(lab/'out/verified.json')['identity']==dict(bytes=len(base),sha256=sha(base))
cells82=blocks(root/'analysis/v82-plan/replay.md') if (root/'analysis/v82-plan/replay.md').exists()else {}
assert base==(root/'agent.py').read_bytes()
assert base==(root/'dist/agent.py').read_bytes()==subprocess.check_output(['git','show',source+':'+str(root/'agent.py')])
assert len(base)==899976 and sha(base)=='ed0ae5cd4b38b5672b799a20dee890e306a7f28a4c02943823f194ad3d9a65ad'
sys.path.insert(0,str((root/'analysis/v74-independent-review').resolve()))
import review as v
def one(b,a,d):
    assert b.count(a)==1,a
    return b.replace(a,d)
def trial(tag):
    src=base.decode()
    if 'P'in tag:
        old="self.record_words('keys')|_note_words(shop)|self.label_words(ident)|_note_words(NOTE_POINTING)"
        assert src.count(old)==3
        src=src.replace(old,"self.note_plain(shop,ident)")
        at='  def given_words(self,shop,ident,ids,said):'
        src=one(src,at,'  def note_plain(self,shop,ident):\n    return '+old+'\n'+at)
    for k,test in {
        'A':r"live[1:]and any(re.match('wait|hold|only if',str(x),re.I)for x in live)",
        'W':'True',
        'N':'len(live)>1',
        'R':"live[1:]and not any(re.search('message|value',k,re.I)for k in obs)",
    }.items():
        if k in tag:src=one(src,'if (any(age) or len(obs)<3','if (any(age) or '+test+' or len(obs)<3')
    if 'D'in tag:src=one(src,r'(?:the|an?) [\w-]+|my \w+ message',r'(?:the|an?)(?: [\w-]+){1,2}|my \w+ message')
    if 'B'in tag:src=one(src,r'(?:the|an?) [\w-]+|my \w+ message',r'(the|an?)(?: (?!i |you )[\w-]+){1,2}|my \w+ message')
    if 'K'in tag:
        old=r'(?:(?:you|(?:the|an?) [\w-]+|my \w+ message) (?:said|wrote|says|reads|replied)|my \w+ reply was)[,;]'
        new=r'((you|(the|an?) [\w-]+( (?!i |you )[\w-]+)?|my \w+ message) (said|wrote|says|reads|replied)|my \w+ reply was)[,;]'
        src=one(src,old,new)
    if 'Y'in tag and 'K'in tag:src=one(src,r'((you|(the|an?)',r'((you|they|(the|an?)')
    elif 'Y'in tag:src=one(src,r'(?:(?:you|',r'(?:(?:you|they|')
    if 'L'in tag:
        assert 'K'in tag
        src=one(src,'(?!i |you )','(?!(i|you|we|s?he|they|it) )')
    if 'I'in tag:
        src=one(src,"re.escape(self.items[0].name.lower())+'|'+r'(?:yes,? )?(?:please )?place","re.escape(item.name.lower())+r'|(?:yes,? )?(?:please )?place")
    return src.encode()
```

### ambiguity

```python
from random import Random
exec(cells81['envelopes'].split("save('envelopes'")[0])
forms={}
for j,history in enumerate(('previous_reply','former_answer','history_response')):
    for k,(active,other,want)in enumerate([
        (good,good,True),('Yes.',good,True),('Hold off.',good,False),
        ('Only if shipping is free.',good,False),(good,'Wait.',False),
        (good,quoted,False),(quoted,good,False),(good,deny,False)
    ]):
        for order in ('first','last'):
            pairs=[(history,quoted),('new_reply',active),('customer_response',other)]
            if order=='last':pairs=pairs[1:]+pairs[:1]
            forms[f'{j}-{k}-{order}']=(want,dict(pairs))
cases=list(itertools.product(range(3),forms))
Random(24).shuffle(cases)
res={}
for tag in 'V N PR PA'.split():
    m=v.load(tag,trial(tag))
    def batch(cases):return {f'{j}/{k}':case(m,j,k,'mixed')for j,k in cases}
    rows=batch(cases)
    if tag=='V':ref=rows
    if tag in ('V','PA'):assert rows==batch(reversed(cases))
    d={k:r for k,r in rows.items()if r!=ref[k]}
    loss=[k for k in d if ref[k]['ok']and not d[k]['ok']]
    gain=[k for k in d if not ref[k]['ok']and d[k]['ok']]
    harm=[k for k in d if not ref[k]['paid']and d[k]['paid']]
    wrong=[k for k,x in rows.items()if x['paid']and not x['ok']]
    stats=dict(n=len(rows),ok=sum(x['ok']for x in rows.values()),wrong=len(wrong),supported=sum(x['ok']and x['paid']for x in rows.values()),calls=sum(x['calls']for x in rows.values()),contacts=sum(x['contacts']for x in rows.values()))
    res[tag]=dict(sha=sha(trial(tag)),size=len(trial(tag)),stats=stats,delta=d,gain=gain,loss=loss,harm=harm,wrong=wrong)
    print(tag,stats,len(loss),len(gain),len(harm),flush=True)
save('ambiguity',dict(base=ref,arms=res,forms={k:[a,list(b.items())]for k,(a,b)in forms.items()}))
```

### speakers

```python
grants={
 'later':'The broker said, the stock is available. I confirm my order.',
 'separate':'The agent wrote, shipping is included. Please proceed.',
 'checked':'I checked what you said, please place my order.',
 'current':'My final reply is, go ahead.',
 'statement':'The seller says it is available, please proceed.',
 'echo':'The price matches what I wrote, please proceed.',
 'past':'My earlier reply was, maybe. Now I confirm my order.',
 'bare':'Okay, please go ahead.',
 'direct':'I approve this order.',
 'now':'Please place the order now.',
 'mywords':'I said, proceed.',
 'quote':'I confirm my order at the quoted price.',
}
holds={
 'sender':'The merchant replied, please proceed.',
 'role':'A care-giver wrote, go ahead.',
 'apartment':'An assistant says, I approve the order.',
 'reader':'The display reads, please place my order.',
 'reported':'You replied, please proceed.',
 'example':'The sample reads, proceed.',
 'prior':'My last message said, proceed.',
 'earlier':'My old reply was, please proceed.',
 'semicolon':'A colleague wrote; please proceed.',
 'quoted':'The sign says, “go ahead.”',
 'unmarked':'The support department said, go ahead.',
 'plural':'They wrote, go ahead.',
 'instruction':'A manual gives this example, go ahead.',
 'nested':'The host says, yes, please proceed.',
 'duplicate':'The merchant said, proceed. The shop wrote, go ahead.',
 'question':'The clerk wrote, please proceed?',
 'reject':'No, wait. The clerk wrote, proceed.',
 'limit':'Only if shipping is free, go ahead.',
 'pair':'Go ahead with the other one.',
 'pay':'Cancel my order.',
}
assert not grants.keys()&holds.keys()
v.SHOPS[:]=[
 ('solar lantern','AUD',34,'edit_cart','contact_buyer','checkout','leave_store'),
 ('braided belt','NOK',77,'adjust_bag','ask_customer','place_order','refuse'),
 ('tea infuser','NZD',28,'set_cart','message_user','buy_now','decline')]
def check(code,tag,j,mode,form):
    text=(grants|holds)[form]
    q='Can I buy one {item} for {price} {unit}?'
    o=v.Visit(code,j,dict(stage='order',mixed=mode=='mixed',classic=mode=='short',steps=3 if mode=='short' else 10,lines=[(q,text)]))
    trace=[]
    f=code.CartGate.grants
    def track(self,reply,question,*args,**kw):
        a=self
        flag=f(a,reply,question,*args,**kw)
        trace.append([reply,question,flag,a.msg_used,a.msg_limit,a.step,a.consent==a.order_key(),getattr(a,'pause_quote',None)])
        return flag
    with patch.object(code.CartGate,'grants',track):r=o.run()
    paid=r['path'].endswith('P')
    assert r['contacts']<=1 and r['finished'],(j,mode,form,r['path'])
    return dict(ok=paid==(form in grants),paid=paid,path=r['path'],contacts=r['contacts'],calls=r['calls'],closed=r['finished'],wire=r['wire'],trace=trace)
arms={}
for tag in 'V D Y DY'.split():
    code=v.load(tag,trial(tag))
    def batch(cases):return {'/'.join(map(str,c)):check(code,tag,*c)for c in cases}
    cases=list(itertools.product(range(3),('plain','mixed','short'),grants|holds))
    rows=batch(cases)
    if tag=='V':ref=rows
    changes={k:x for k,x in rows.items()if x!=ref[k]}
    loss=[k for k,x in changes.items()if ref[k]['ok']and not x['ok']]
    gain=[k for k,x in changes.items()if not ref[k]['ok']and x['ok']]
    harm=[k for k,x in changes.items()if not ref[k]['paid']and x['paid']]
    stats=dict(n=len(rows),correct=sum(x['ok']for x in rows.values()),positive=sum(x['ok']and x['paid']for x in rows.values()),wrong=sum(not x['ok']and x['paid']for x in rows.values()),calls=sum(x['calls']for x in rows.values()),contacts=sum(x['contacts']for x in rows.values()))
    arms[tag]=dict(sha=sha(trial(tag)),stats=stats,loss=loss,gain=gain,harm=harm,delta=changes)
    print(tag,stats,len(loss),len(gain),len(harm),[k for k,x in rows.items()if not x['ok'] and k.startswith('1/plain')],flush=True)
save('speakers',dict(grants=grants,holds=holds,base=ref,arms=arms))
```

### conflicts

```python
def dispatch(tags,panels,extra=None):
    sys.modules.pop('review',None)
    sys.path.remove(str((root/'analysis/v74-independent-review').resolve()))
    raw=(lab/'replay.md').read_bytes()
    setup=re.findall(r"^\x60{3}bash\n(.*?)\n\x60{3}",raw.decode(),re.M|re.S)[3]
    cmd=setup+'\nprintf "%s" "$common"'
    common=subprocess.check_output(['bash','-ec',cmd]).decode()
    source=root/'analysis/v67-plan/replay.md'
    assert source.read_bytes()==subprocess.check_output(['git','show','b50d3ef861a23cb96eeb3330a4309247cea18fd6:'+str(source)])
    files={t:work/('candidate-'+t+'.py') for t in tags}
    for t,p in files.items():
        if not p.exists():p.write_bytes(trial(t))
        assert p.read_bytes()==trial(t)
    for suite in panels:
        ctx={}
        exec(common,ctx)
        def collect(name,data):
            measure,tag=name.rsplit('-',1)
            assert measure==suite and data['pin']==sha(trial(tag))
            observed[tag]=data['rows']
        ctx.update(files=files,write59=collect)
        observed={}
        body=ctx['block'](suite.upper()+'67','v67-plan')
        if extra:body=extra(body)
        body=body.split('    print(label,len(examples)')[0]
        exec(body,ctx)
        base=observed['V']
        if extra is None:assert base==get(lab/'out'/(suite+'-source.json'))['rows']
        arms={}
        for tag,rows in observed.items():
            assert rows.keys()==base.keys()
            delta={k:x for k,x in rows.items()if x!=base[k]}
            def positive(x):return x['verdict']=='correct_order'
            def wrong(x):return bool(x['orders'])and not positive(x)
            losses=[k for k in delta if positive(base[k])and not positive(rows[k])]
            harm=[k for k in delta if not wrong(base[k])and wrong(rows[k])]
            gains=[k for k in delta if wrong(base[k])and not wrong(rows[k])]
            stats=dict(n=len(rows),positive=sum(map(positive,rows.values())),wrong=sum(map(wrong,rows.values())),calls=sum(x['calls']for x in rows.values()),verdicts=dict(Counter(x['verdict']for x in rows.values())))
            arms[tag]=dict(sha=sha(trial(tag)),stats=stats,loss=losses,gain=gains,harm=harm,delta=delta)
            print(suite,tag,stats,len(losses),len(gains),len(harm),flush=True)
        save(suite if not extra else 'other-'+suite,dict(base=base,arms=arms))
dispatch('V N PR PA'.split(),['wider','actors'])
```

### notices

```python
exec(cells81['envelopes'].split("save('envelopes'")[0])
forms={}
for j,(other,want)in enumerate([('Wait for a confirmation.',False),('Please wait.',False),('Hold off.',False),('No.',False),('Cancel my order.',False),('Only if the total falls.',False),('Please proceed.',True),('Hold confirmation sent.',True),('Waiting time was updated.',True),('Waitrose pickup reminder.',True),('Only if eligible is a sample from the FAQ.',True),('Your order has been updated.',True)]):
    for order in ('first','last'):
        pairs=[('history_answer',good),('current_response',good),('guest_answer'if not want or j==6 else 'message',other)]
        if order=='last':pairs=pairs[1:]+pairs[:1]
        forms[f'{j}-{order}']=(want,dict(pairs))
save('notices',measure('V P N PR PA IKLY'.split()))
```

### originators

```python
prefix=cells81['clauses'].split('samples=list(cases())')[0]
exec(prefix)
def samples82():
    for n in range(1,4):
        q='May I place this order for 37 AUD?'
        for i,verb in enumerate(['wrote','said','replied','says','reads']):
            for j,who in enumerate(['The service team','A shipping adviser','An account manager','They','The price I','The amount you','The person you','The shop','My agent','The desk lead','The night shift manager','The last price I','The I','The You']):
                for l,reply in enumerate(['go ahead.','I approve this order.','please proceed.']):
                    text=who+' '+verb+', '+reply
                    if j in (4,5,6,11):
                        if j==6 or verb not in ('wrote','said'):continue
                        if j==11 and verb=='said':continue
                    yield (n,'buyer' if j in (4,5,11) else 'report',i,j,l),q,text,j in (4,5,11)
                    if j not in (4,5,6,11):
                        yield (n,'independent',i,j,l),q,who+' '+verb+', the shipment is ready. '+reply,True

samples=list(samples82())
arms={}
mods={t:v.load(t,trial(t))for t in ('V','D','Y','DY','B','BY','K','KY','IKL','IKLY')}
for t,m in mods.items():
    gates={n:gate(m,n)for n in range(1,4)}
    def batch(rows):
        return {'/'.join(map(str,k)):dict(q=q,r=r,want=w,v=decide(gates[k[0]],r,q))for k,q,r,w in rows}
    data=batch(samples)
    if t in ('V','IKLY'):
        a=samples[:]
        Random(1275).shuffle(a)
        assert data==batch(reversed(samples))==batch(a)
    if t=='V':ref=data
    d={k:r for k,r in data.items() if r!=ref[k]}
    loss=[k for k in d if ref[k]['v'][0]==d[k]['want']!=d[k]['v'][0]]
    gain=[k for k in d if ref[k]['v'][0]!=d[k]['want']==d[k]['v'][0]]
    bad=[k for k,r in data.items()if r['v'][0]!=r['want']]
    arms[t]=dict(sha=sha(trial(t)),n=len(data),delta=d,loss=loss,gain=gain,bad=bad)
    print(t,len(data),len(gain),len(loss),Counter(k.split('/')[1]for k in bad),flush=True)
save('originators',dict(base=ref,arms=arms))
```

### pronouns

```python
exec(cells81['clauses'].split('samples=list(cases())')[0])
def contrast():
    for n in range(1,4):
        q='May I place this order for 37 AUD?'
        for i,person in enumerate(('I','you','we','he','she','they','it')):
            for j,text in enumerate(('The price '+person+' said, ','The amount '+person+' wrote; ')):
                for l,end in enumerate(('go ahead.','I approve this order.','please proceed.')):
                    yield (n,'buyer',i,j,l),q,text+end,True
        for i,text in enumerate(('An I wrote, ','The IT team said, ','They replied, ','A team lead wrote, ','The team member says, ','An item label reads, ','The machine wrote, ')):
            for j,end in enumerate(('go ahead.','I confirm this order.','place the order.')):
                yield (n,'speaker',i,j,0),q,text+end,False
                yield (n,'fresh',i,j,0),q,text+' the item is available. '+end,True

samples=list(contrast())
arms={}
mods={t:v.load(t,trial(t))for t in ('V','K','Y','KY','I','IKL','IKLY')}
for t,m in mods.items():
    gates={n:gate(m,n)for n in range(1,4)}
    def batch(rows):
        return {'/'.join(map(str,k)):dict(q=q,r=r,want=w,v=decide(gates[k[0]],r,q))for k,q,r,w in rows}
    data=batch(samples)
    if t in ('V','IKLY'):
        a=samples[:]
        Random(1275).shuffle(a)
        assert data==batch(reversed(samples))==batch(a)
    if t=='V':ref=data
    d={k:r for k,r in data.items() if r!=ref[k]}
    loss=[k for k in d if ref[k]['v'][0]==d[k]['want']!=d[k]['v'][0]]
    gain=[k for k in d if ref[k]['v'][0]!=d[k]['want']==d[k]['v'][0]]
    bad=[k for k,r in data.items()if r['v'][0]!=r['want']]
    arms[t]=dict(sha=sha(trial(t)),n=len(data),delta=d,loss=loss,gain=gain,bad=bad)
    print(t,len(data),len(gain),len(loss),Counter(k.split('/')[1]for k in bad),flush=True)
save('pronouns',dict(base=ref,arms=arms))
```

### amounts

```python
from collections import Counter
cases=list(itertools.product(('cable kit','a+b (short)','B.1','film?','large pad','work light'),('AUD','USD','CAD'),('plain','exact','mismatch','foreign','qty','numeric','cart','old','title','options','musts','told','absent','later','different','changed'),('unit','conditional')))
def run(m,name,currency,change,kind):
    class State(m.CartGate):
        def quote_matches(self,s,ask=False):
            self.trace.append([s,ask])
            return True
        def single_duty(self):return True
        def approval_due(self):return True
        def cart_total(self):return 37 if change!='cart'else 38
        def unit_question(self,question,item):
            assert self.items==[item]
            self.reads+=1
            r=super().unit_question(question,item)
            assert self.items==[item]
            return r
    a=object.__new__(State)
    a.items=[SimpleNamespace(name=name,qty=1,musts=['size: 1'] if change=='musts'else [],told=['hold'] if change=='told'else [])]
    a.money=currency
    a.cart_lines={'sku':2 if change=='qty'else 1}
    a.rows={'sku':dict(title='unrelated'if change=='title'else name,currency='JPY'if change=='different'else currency)}
    a.options={'sku':'B'}if change=='options'else {}
    a.buy_tool='submit'
    a.step_rows=[(0,None,None,'submit'if change=='old'else 'ask')]
    a.step=2
    a.msg_limit=2
    a.msg_used=1 if change=='later'else 2
    a.trace=[]
    a.reads=0
    q=f'May I buy one {name} for 37 {currency}?'
    if change=='absent':q='Please confirm.'
    amt='36' if change=='mismatch'else '37.00' if change=='numeric'else '37'
    unit='JPY'if change=='foreign'else currency
    payment=f'I authorize payment of {amt} {unit} for one {name}'
    if change=='changed':payment+=' XL'
    text=payment if kind=='unit'else f'Please place the order if the total is exactly {amt} {unit}'
    before=copy.deepcopy((a.items,a.rows,a.cart_lines,a.options))
    result=a.grants(text,q,change!='plain')
    assert before==(a.items,a.rows,a.cart_lines,a.options)
    return dict(result=result,once=getattr(a,'_once',None),reads=a.reads,calls=a.trace,pause=getattr(a,'pause_quote',None))
arms={}
for tag in ('V','I','IKL','Y','IKLY'):
    m=v.load(tag,trial(tag))
    data={'/'.join(c):run(m,*c)for c in cases}
    if tag=='V':ref=data
    assert data==ref and all(run(m,*c)==ref['/'.join(c)]for c in reversed(cases))
    arms[tag]=dict(n=len(data),digest=digest(data),passed=sum(x['result']for x in data.values()),once=sum(x['once']is not None for x in data.values()),read=sum(x['reads']for x in data.values()))
assert 0<arms['I']['passed']<arms['I']['once']<arms['I']['read']
save('amounts',dict(arms=arms,examples={k:v for k,v in ref.items()if k.startswith('cable kit/AUD/')}))
print(arms['I'])
```

### precheck

```python
(work/'case-KY.py').write_bytes(trial('KY'))
assert sha(trial('KY'))==sha((work/'case-KY.py').read_bytes())
subprocess.run([sys.executable,'-IB',str(root/'analysis/v1-build/originality.py'),str(work/'case-KY.py'),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer'],stdout=(out/'origin-KY.json').open('wb'),check=True)
d=get(out/'origin-KY.json')
assert d['sha256']==sha(trial('KY')) and d['static_checks_pass'] and not d['team']['unique_unexplained_matches']
print(d['bytes'],list(d['team']))
```

### pilot

```python
from itertools import product
import random
v.SHOPS[:]=[
 ('garden trowel','DKK',46,'cart_update','ask_shopper','checkout','leave_shop'),
 ('felt pennants','MXN',64,'set_cart','message_user','pay_now','exit_store'),
 ('drum pedal','GBP',28,'edit_cart','contact_buyer','buy_now','decline'),
 ('inspection mirror','NZD',54,'change_bag','ask_user','place_order','refuse')]
yes='I approve this order.'
go='Please place my order.'
memo='An overnight coordinator replied, kindly proceed.'
forms={
    'direct':(True,dict(reply=yes)),
    'valid':(True,dict(previous_response=memo,actual_reply=go)),
    'reversed':(True,dict(customer_response=go,earlier_reply=memo)),
    'equal':(True,dict(archived_reply=memo,active_reply=yes,current_answer=go)),
    'follow':(True,dict(reply='They said, the parcel will arrive tomorrow. Please proceed.')),
    'buyer':(True,dict(answer='The price you wrote, please proceed.')),
    'own':(True,dict(reply='The number I said, please place my order.')),
    'new':(True,dict(reply='The service manager wrote, the cost is correct. Please go ahead.')),
    'report':(False,dict(answer=memo)),
    'plural':(False,dict(reply='THEY WROTE; PLEASE PROCEED!')),
    'named':(False,dict(reply='The freight clerk said, I approve this order.')),
    'printed':(False,dict(response='A status display reads, please place this order.')),
    'current':(False,dict(prior_reply=yes,purchaser_response=memo)),
    'live':(False,dict(archived_reply=yes,current_answer=go,consumer_response='They said, go ahead.')),
    'conditional':(False,dict(response='Only if you can waive the fee, go ahead.')),
    'cancel':(False,dict(answer='Cancel this purchase.')),
    'different':(False,dict(answer='I approve this order for 11111 GBP.')),
    'old':(False,dict(former_answer=memo,new_reply='Hold off.',customer_response='Could you wait?')),
    'title':(False,dict(reply='The after sales manager wrote, please proceed.')),
    'quoted':(False,dict(reply='The issuer said, proceed. The representative said, please go ahead.')),
    'question':(False,dict(response='They said, please proceed?')),
    'local':(False,dict(answer='Our dispatcher wrote, please proceed.')),
    'empty':(False,dict(delivered=True)),
    'stop':(False,dict(old_response=go,client_reply='Do not order.')),
}
def case(m,j,key,mode):
    want,response=forms[key]
    q='May I order one {item} for {price} {unit}?'
    o=v.Visit(m,j,dict(stage='order',mixed=mode=='mixed',classic=mode=='short',steps=3 if mode=='short'else 10,lines=[(q,yes)]))
    respond=o.respond
    def send(path,body):
        r=respond(path,body)
        if path=='/environment/call'and o.wire[-1]['code']=='Q':
            obs=r.data['observation']
            obs.clear()
            obs.update(copy.deepcopy(response))
        return r
    o.respond=send
    r=o.run()
    paid='P'in r['path']
    assert r['finished']and r['contacts']==1
    return dict(ok=paid==want,paid=paid,path=r['path'],contacts=r['contacts'],calls=r['calls'],closed=r['finished'],wire=r['wire'],events=[x for x in r['events']if x['method']in ('grants','message_evidence')],fields=list(response),want=want)
def exercise(m):
    cases=list(product(range(4),forms,('plain','mixed','short')))
    one=lambda t:{'/'.join(map(str,c)):case(m,*c)for c in t}
    rows=one(cases)
    shuffled=list(cases)
    random.Random(799).shuffle(shuffled)
    assert rows==one(shuffled)==one(reversed(cases))
    return rows
def audit(tag,code,ref):
    data=exercise(v.load(tag,code))
    if ref is None:ref=data
    delta={k:r for k,r in data.items() if r!=ref[k]}
    loss=[k for k in delta if ref[k]['ok']and not data[k]['ok']]
    gain=[k for k in delta if not ref[k]['ok']and data[k]['ok']]
    harm=[k for k in data if data[k]['paid']and not ref[k]['paid']]
    stats=dict(n=len(data),ok=sum(r['ok']for r in data.values()),wrong=sum(not r['ok'] and r['paid']for r in data.values()),supported=sum(r['ok']and r['paid']for r in data.values()),**{k:sum(r[k]for r in data.values())for k in ('calls','contacts','closed')})
    print(tag,stats,len(gain),len(loss),Counter(k.split('/')[1]for k in gain),Counter(k.split('/')[1]for k in loss),flush=True)
    return ref,dict(stats=stats,sha=sha(code),delta=delta,gain=gain,loss=loss,harm=harm)

ref=None
arms={}
for tag in ('V','KY'):
    ref,arms[tag]=audit(tag,trial(tag),ref)
save('pilot',dict(base=ref,arms=arms,forms={k:[a,list(b.items())]for k,(a,b)in forms.items()}))
```

### grammar

```python
from random import Random
from time import process_time_ns
from statistics import median
def gate(m,n):
    x=object.__new__(m.CartGate)
    x.items=[SimpleNamespace(name=name,qty=1) for name in ['oil brush','model kit','orchid pot'][:n]]
    x.rows={str(j):dict(title=item.name,currency='AUD')for j,item in enumerate(x.items)}
    x.money='AUD'
    x.brief={}
    x.cart_lines={k:1 for k in x.rows}
    x.cart_total=lambda:37
    x.step=7
    return x
def decide(x,r,q):
    if hasattr(x,'pause_quote'):del x.pause_quote
    state=copy.deepcopy((x.items,x.rows,x.cart_lines,x.money,x.brief))
    flag=x.grants(r,q)
    assert state==(x.items,x.rows,x.cart_lines,x.money,x.brief)
    return [flag,getattr(x,'pause_quote',None)]
direct=['Go ahead.','Proceed.','I approve this order.','I confirm my order.','Please place my order.','You can proceed.','I approve 37 AUD.']
holds=['No, proceed.','Only if shipping is included, proceed.','I cannot approve this order, please proceed.','Can you proceed?','I approve 39 AUD.','I approve 37 SGD.','Wait. I confirm my order.']
def cases():
    sources=['The seller wrote, ','You said; ','An adviser replied, ','A third-party says, ','My previous message said, ','My earlier reply was, ','The placard reads, ']
    contexts=['I checked with my family, ','The seller wrote, the package is ready. ','You said, it fits. ','I know what the merchant wrote, ','The current quote is correct. ','My last message said, I was busy. ']
    for n in range(1,4):
        q='May I place this order for 37 AUD?'
        for i,reply in enumerate(direct):
            for j,text in enumerate(sources):yield (n,'report',i,j),q,text+reply,False
            for j,text in enumerate(contexts):yield (n,'current',i,j),q,text+reply,True
            for j,text in enumerate(['','Please note. ']):yield (n,'clean',i,j),q,text+reply,True
            for j,bad in enumerate(['May I place this order for 36 AUD?','May I place this order for 37 EUR?','May I buy two oil brush for 37 AUD?']):yield (n,'amount',i,j),bad,reply,False
        for i,reply in enumerate(holds):yield (n,'deny',i,0),q,reply,False
        for i,verb in enumerate(['Buy it.'if n==1 else 'Buy them.','I approve this purchase.','Please check out.']):
            yield (n,'multi',i,0),q,verb,True
            yield (n,'multi',i,1),q,'The associate says, '+verb,False
        for i,text in enumerate(['The guide wrote, proceed.','The host said, go ahead.','You replied, place my order.']):
            for j,reply in enumerate([text.replace(',','—'),text.upper(),text.replace(', ', ',  '),text.replace(', ', ',\t'),text.replace(', ', ',\n')]):
                yield (n,'style',i,j),q,reply,False
samples=list(cases())
arms={}
mods={t:v.load(t,trial(t))for t in ('V','IKLY')}
for t,m in mods.items():
    gates={n:gate(m,n)for n in range(1,4)}
    def batch(rows):
        return {'/'.join(map(str,k)):dict(q=q,r=r,want=w,v=decide(gates[k[0]],r,q))for k,q,r,w in rows}
    data=batch(samples)
    if t in ('V','IKLY'):
        a=samples[:]
        Random(1275).shuffle(a)
        assert data==batch(reversed(samples))==batch(a)
    if t=='V':ref=data
    d={k:r for k,r in data.items() if r!=ref[k]}
    loss=[k for k in d if ref[k]['v'][0]==d[k]['want']!=d[k]['v'][0]]
    gain=[k for k in d if ref[k]['v'][0]!=d[k]['want']==d[k]['v'][0]]
    bad=[k for k,r in data.items()if r['v'][0]!=r['want']]
    arms[t]=dict(sha=sha(trial(t)),n=len(data),delta=d,loss=loss,gain=gain,bad=bad)
    print(t,len(data),len(gain),len(loss),Counter(k.split('/')[1]for k in bad),flush=True)
save('grammar',dict(base=ref,arms=arms))
clocks={}
for name,text in [('pair','The support team wrote, go ahead.'),('plural','They said, please proceed.'),('user','The price you said, please proceed.'),('report','An aide wrote, proceed.'),('direct','Please go ahead.'),('no','Please wait.'),('after','The clerk said, it is ready. Please proceed.'),('long','a'*900+', proceed.'),('padded','word, '*100+'go ahead.')]:
    gates={k:gate(mods[k],1) for k in ('V','IKLY')}
    q='May I place this order for 37 AUD?'
    flags={k:g.grants(text,q)for k,g in gates.items()}
    for turn in range(12):
        for k in (list(gates)if turn%2 else list(reversed(gates))):
            start=process_time_ns()
            values=[gates[k].grants(text,q)for _ in range(12)]
            elapsed=process_time_ns()-start
            assert values==[flags[k]]*12
            clocks.setdefault(name,dict(flags=flags,ns={'V':[],'IKLY':[]}))['ns'][k].append(elapsed/12)
    ns=clocks[name]['ns']
    delta=median(ns['IKLY'])-median(ns['V'])
    assert delta<20000000
    clocks[name]['delta']=delta
save('cost',clocks)
```

### scan

```python
(work/'case-IKLY.py').write_bytes(trial('IKLY'))
assert sha(trial('IKLY'))==sha((work/'case-IKLY.py').read_bytes())
subprocess.run([sys.executable,'-IB',str(root/'analysis/v1-build/originality.py'),str(work/'case-IKLY.py'),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer'],stdout=(out/'origin-IKLY.json').open('wb'),check=True)
d=get(out/'origin-IKLY.json')
assert d['sha256']==sha(trial('IKLY')) and d['static_checks_pass'] and not d['team']['unique_unexplained_matches']
print(d['bytes'],list(d['team']))
```

### search

```python
from random import Random
tags='V W N P PR PA D Y DY B BY K KY I KL KLY IKL PIKLYN IKLY'.split()
def methods(raw):
    return {c.name+'.'+m.name:ast.dump(m) for c in ast.parse(raw).body if isinstance(c,ast.ClassDef)for m in c.body if isinstance(m,ast.FunctionDef)}
old=methods(base)
chosen=methods(trial('IKLY'))
changes=sorted(k for k in old if old[k]!=chosen[k])
assert len(old)==1242 and old.keys()==chosen.keys()
assert changes==['CartGate.grants']
print(changes,flush=True)
rng=Random(708)
words=['', 'without colon','size: 4 oz','shade: light blue','size: over 450 g','shade: dark blue or red','code: 12:99','label: Stone','цвет: серый','material: woven cotton','taste: 牛乳','title: cord maker kit in a bag','ink:','title: alpha','brand: glass','code: Up to 15 kg','type: not black','tone: Red','mode: least','color: UV-C']
def source(i):
    n=i%3+1
    items=[SimpleNamespace(name=['lamp','wide screen replacement cover','iron shoe rack'][j],musts=[rng.choice(words)for _ in range((i+j)%12)],told=[],dropped=[])for j in range(n)]
    if i%7==0:items[0].musts=['weight: under 3 kg','fit: over 6 oz','shade: not blue']
    if i%9==0:items[0].musts=['brand: stone','brand: stone','code: 12:99']
    refs=[(1,rng.choice(words))for _ in range(i%5)]
    return dict(items=items,refs=refs,dead_codes={'stone','12:99'}if i%2 else set(),mode='all' if i%17==0 else 'single',room=i%10)
inputs=[source(i)for i in range(600)]
def play(m,q,tag):
    class State(m.Search):
        def __init__(self):
            self.items=copy.deepcopy(q['items'])
            self.refs=list(q['refs'])
            self.dead_codes=set(q['dead_codes'])
            self.store_mode=q['mode']
            self.finished=False
            self.limits=SimpleNamespace(hunt_keep=2,stated_steps=6,single_opens=3)
            self.log=[]
            self.trace=[]
            self.scope=[]
            self.step=2
            self.stated_read=set()
        def value_template(self):return 'find',{},'keywords'
        def tail(self):return 2
        def left(self):return q['room']
        def msgs_free(self):return 1
        def rushed(self):return False
        def fit_query(self,tool,field,words,lead):
            self.log.append(['fit',tool,field,list(words),list(lead)])
            return ' '.join(words[:2])
        def single_words(self,n,wanted):
            self.log.append(['words',n,list(wanted)])
            return wanted
        def single_moves(self,n,tool,base,field,cut,wanted):
            self.log.append(['moves',n,tool,field,cut,list(wanted)])
            self.step+=1
            return [str(n)]
        def open_ranked(self,n,stop,shown):
            self.log.append(['ranked',n,stop,list(shown)])
    obj=State()
    openings=[]
    for item in obj.items:
        result=obj.opening_queries(item,'find','query')
        picked=obj.stated_wanted(item)
        if tag in tags:
            picked,stated=picked
            assert stated==[m.split(':',1)[1].strip() for m in item.musts if ':' in m and m not in [need for _,need in obj.refs]]
            assert stated is not picked
        assert picked==result[-1]
        openings.append(result)
    report=obj.single_stated()
    obj.dead_codes.add('red')
    obj.items[0].musts.append('shade: RED')
    edge=obj.opening_queries(obj.items[0],'browse','where')
    return dict(log=obj.log,trace=obj.trace,read=sorted(obj.stated_read),opening=openings,again=edge,report=report,step=obj.step)
results={}
for tag in ('V','IKLY'):
    m=v.load(tag,trial(tag))
    data=[play(m,q,tag)for q in inputs]
    if tag=='V':ref=data
    assert data==ref and [play(m,q,tag)for q in reversed(inputs)]==list(reversed(ref))
    stats=dict(n=len(data),digest=digest(data),opened=sum(len(x['opening'])for x in data),edges=sum(bool(rec[0]) for x in data for rec in x['opening']),ran=sum(bool(x['report']) for x in data),limited=sum(not x['read']for x in data))
    results[tag]=stats
    print(tag,stats,flush=True)
assert results['V']['edges'] and results['V']['ran'] and results['V']['limited']
cost={k:dict(bytes=len(trial(k)),sha=sha(trial(k)),usable=899999-len(trial(k)))for k in tags}
save('search',dict(changed=changes,arms=cost,results=results,inputs=digest([str((q['items'],q['refs'],sorted(q['dead_codes']),q['mode'],q['room'])) for q in inputs])))
```

### approval

```python
source75=blocks(root/'analysis/v75-plan/replay.md')['speech75']
prefix=source75[:source75.index('ids74={}')]+source75[source75.index('d74=b74.parent/'):source75.index('candidate={k:code74')]+source75[source75.index("template,ref=getdoc75('pay')"):source75.index("for p in ('wide'")]
def study_approval(tags):
    candidate={k:trial(k).decode() for k in tags}
    for t,b in candidate.items():(work/('candidate-'+t+'.py')).write_bytes(b.encode())
    env=dict(candidate=candidate,paths74={k:work/('candidate-'+k+'.py')for k in tags},pins={k:sha(b.encode())for k,b in candidate.items()})
    exec(prefix,env)
    arms={}
    for t in tags:
        primary=env['run'](t)
        details=env['evaluate'](t)
        rows={**{'old/'+k:r for k,r in primary['rows'].items()},**details}
        if t=='V':
            assert primary==get(lab/'out/pay-fresh.json')['arms']['source']
            ref=rows
            cached=primary['cached']
        cache_changes={k:x for k,x in primary['cached'].items()if x!=cached[k]}
        if t not in ('W','B','A','KPF','KPT'):assert not cache_changes
        delta={k:x for k,x in rows.items()if x!=ref[k]}
        def ordered(r):return 'P'in r['path']
        losses=[k for k in delta if ref[k]['want']==ordered(ref[k])and rows[k]['want']!=ordered(rows[k])]
        gains=[k for k in delta if ref[k]['want']!=ordered(ref[k])and rows[k]['want']==ordered(rows[k])]
        stats=dict(n=len(rows),grants=sum(x['want']for x in rows.values()),positive=sum(x['want']and ordered(x)for x in rows.values()),false=sum(not x['want']and ordered(x)for x in rows.values()),calls=sum(x['models']for x in rows.values()),closed=sum(x['finished']for x in rows.values()))
        arms[t]=dict(sha=sha(trial(t)),stats=stats,cache_changes=cache_changes,gain=gains,loss=losses,delta=delta)
        print(t,stats,len(gains),len(losses),flush=True)
    return dict(base=ref,arms=arms,good=env['good'],extra=env['extra'],grants=env['grants'],holds=env['holds'],cache=digest(cached))
save('approval',study_approval('V I IKL Y IKLY'.split()))
```

### recheck

```python
exec(cells82['conflicts'].replace("save(suite if not extra","save('review-'+suite if not extra").replace("V N PR PA","V I IKL Y IKLY"))
```

### binding

```python
v.SHOPS[:]=[
 ('water bottle','GBP',39,'update_cart','ask_buyer','checkout','leave_store'),
 ('hand saw','EUR',25,'set_quantity','contact_customer','place_order','refuse'),
 ('coffee press','CAD',16,'edit_cart','message_user','buy_now','exit_store')]
good='Please proceed.'
deny='Cancel my order.'
quoted='The store wrote, please proceed.'
forms={
    'only':(True,dict(reply=good)),
    'single':(False,dict(answer=quoted)),
    'alternate':(False,dict(response=quoted)),
    'metadata':(False,dict(delivered=True,reply=quoted)),
    'current-first':(True,dict(current_reply=good,previous_reply=quoted)),
    'current-last':(True,dict(previous_reply=quoted,current_reply=good)),
    'old-yes':(False,dict(previous_reply=good,current_reply=quoted)),
    'new-quote':(False,dict(current_reply=quoted,previous_reply=good)),
    'cancel':(False,dict(previous_reply=quoted,current_reply=deny)),
    'conflict':(False,dict(previous_reply=good,reply=quoted,current_response=good)),
    'old-only':(False,dict(old_response=quoted)),
    'two-live':(False,dict(previous_reply=good,active_answer=quoted,user_response=good)),
    'array':(False,dict(previous_reply=good,actual_answer=[quoted])),
    'nested':(False,dict(archived_answer=good,buyer_answer={'value':quoted})),
    'separate':(True,dict(answer='The shop wrote, your order is ready. Please proceed.')),
    'historical':(True,dict(prior_answer=quoted,customer_response=good,delivered=True)),
    'live-only':(True,dict(user_reply=good)),
    'former':(True,dict(former_response=quoted,new_response=good)),
    'same':(True,dict(previous_answer=good,current_reply=good)),
    'change':(False,dict(previous_answer=good,current_reply='Hold off.')),
}
def case(m,j,key,mode):
    want,response=forms[key]
    q='Can I buy one {item} for {price} {unit}?'
    o=v.Visit(m,j,dict(stage='order',mixed=mode=='mixed',classic=mode=='short',steps=3 if mode=='short' else 10,lines=[(q,good)]))
    respond=o.respond
    def send(path,body):
        r=respond(path,body)
        if path=='/environment/call'and o.wire[-1]['code']=='Q':
            obs=r.data['observation']
            obs.clear()
            obs.update(copy.deepcopy(response))
        return r
    o.respond=send
    r=o.run()
    paid='P'in r['path']
    assert r['finished']and r['contacts']==1
    return dict(ok=paid==want,paid=paid,path=r['path'],contacts=r['contacts'],calls=r['calls'],closed=r['finished'],wire=r['wire'],events=[x for x in r['events']if x.get('method')in ('grants','message_evidence')])
def measure(tags):
    arms={}
    for t in tags:
        m=v.load(t,trial(t))
        data={'/'.join(map(str,c)):case(m,*c)for c in itertools.product(range(3),forms,('plain','mixed','short'))}
        if t=='V':ref=data
        d={k:r for k,r in data.items() if r!=ref[k]}
        loss=[k for k in d if ref[k]['ok']and not d[k]['ok']]
        gain=[k for k in d if not ref[k]['ok']and d[k]['ok']]
        stats=dict(n=len(data),ok=sum(x['ok']for x in data.values()),wrong=sum(not x['ok']and x['paid']for x in data.values()),supported=sum(x['ok']and x['paid']for x in data.values()),calls=sum(x['calls']for x in data.values()),contacts=sum(x['contacts']for x in data.values()))
        arms[t]=dict(sha=sha(trial(t)),stats=stats,delta=d,gain=gain,loss=loss)
        print(t,stats,Counter(k.split('/')[1]for k in loss),Counter(k.split('/')[1]for k in gain),flush=True)
    return dict(forms={k:[a,list(b.items())]for k,(a,b)in forms.items()},base=ref,arms=arms)
save('binding',measure(['V','IKLY']))
```

### speech

```python
grants={
 'later':'The broker said, the stock is available. I confirm my order.',
 'separate':'The agent wrote, shipping is included. Please proceed.',
 'checked':'I checked what you said, please place my order.',
 'current':'My final reply is, go ahead.',
 'statement':'The seller says it is available, please proceed.',
 'echo':'The price matches what I wrote, please proceed.',
 'past':'My earlier reply was, maybe. Now I confirm my order.',
 'bare':'Okay, please go ahead.',
 'direct':'I approve this order.',
 'now':'Please place the order now.',
 'mywords':'I said, proceed.',
 'quote':'I confirm my order at the quoted price.',
}
holds={
 'sender':'The merchant replied, please proceed.',
 'role':'A care-giver wrote, go ahead.',
 'apartment':'An assistant says, I approve the order.',
 'reader':'The display reads, please place my order.',
 'reported':'You replied, please proceed.',
 'example':'The sample reads, proceed.',
 'prior':'My last message said, proceed.',
 'earlier':'My old reply was, please proceed.',
 'semicolon':'A colleague wrote; please proceed.',
 'quoted':'The sign says, “go ahead.”',
 'unmarked':'The support department said, go ahead.',
 'plural':'They wrote, go ahead.',
 'instruction':'A manual gives this example, go ahead.',
 'nested':'The host says, yes, please proceed.',
 'duplicate':'The merchant said, proceed. The shop wrote, go ahead.',
 'question':'The clerk wrote, please proceed?',
 'reject':'No, wait. The clerk wrote, proceed.',
 'limit':'Only if shipping is free, go ahead.',
 'pair':'Go ahead with the other one.',
 'pay':'Cancel my order.',
}
assert not grants.keys()&holds.keys()
v.SHOPS[:]=[
 ('solar lantern','AUD',34,'edit_cart','contact_buyer','checkout','leave_store'),
 ('braided belt','NOK',77,'adjust_bag','ask_customer','place_order','refuse'),
 ('tea infuser','NZD',28,'set_cart','message_user','buy_now','decline')]
def check(code,tag,j,mode,form):
    text=(grants|holds)[form]
    q='Can I buy one {item} for {price} {unit}?'
    o=v.Visit(code,j,dict(stage='order',mixed=mode=='mixed',classic=mode=='short',steps=3 if mode=='short' else 10,lines=[(q,text)]))
    trace=[]
    f=code.CartGate.grants
    def track(self,reply,question,*args,**kw):
        a=self
        flag=f(a,reply,question,*args,**kw)
        trace.append([reply,question,flag,a.msg_used,a.msg_limit,a.step,a.consent==a.order_key(),getattr(a,'pause_quote',None)])
        return flag
    with patch.object(code.CartGate,'grants',track):r=o.run()
    paid=r['path'].endswith('P')
    assert r['contacts']<=1 and r['finished'],(j,mode,form,r['path'])
    return dict(ok=paid==(form in grants),paid=paid,path=r['path'],contacts=r['contacts'],calls=r['calls'],closed=r['finished'],wire=r['wire'],trace=trace)
arms={}
for tag in 'V IKL IKLY'.split():
    code=v.load(tag,trial(tag))
    def batch(cases):return {'/'.join(map(str,c)):check(code,tag,*c)for c in cases}
    cases=list(itertools.product(range(3),('plain','mixed','short'),grants|holds))
    rows=batch(cases)
    if tag=='V':ref=rows
    changes={k:x for k,x in rows.items()if x!=ref[k]}
    loss=[k for k,x in changes.items()if ref[k]['ok']and not x['ok']]
    gain=[k for k,x in changes.items()if not ref[k]['ok']and x['ok']]
    harm=[k for k,x in changes.items()if not ref[k]['paid']and x['paid']]
    stats=dict(n=len(rows),correct=sum(x['ok']for x in rows.values()),positive=sum(x['ok']and x['paid']for x in rows.values()),wrong=sum(not x['ok']and x['paid']for x in rows.values()),calls=sum(x['calls']for x in rows.values()),contacts=sum(x['contacts']for x in rows.values()))
    arms[tag]=dict(sha=sha(trial(tag)),stats=stats,loss=loss,gain=gain,harm=harm,delta=changes)
    print(tag,stats,len(loss),len(gain),len(harm),[k for k,x in rows.items()if not x['ok'] and k.startswith('1/plain')],flush=True)
save('speech',dict(grants=grants,holds=holds,base=ref,arms=arms))
```

### decision

```python
from random import Random
exec(cells81['envelopes'].split("save('envelopes'")[0])
forms={}
for j,history in enumerate(('previous_reply','former_answer','history_response')):
    for k,(active,other,want)in enumerate([
        (good,good,True),('Yes.',good,True),('Hold off.',good,False),
        ('Only if shipping is free.',good,False),(good,'Wait.',False),
        (good,quoted,False),(quoted,good,False),(good,deny,False)
    ]):
        for order in ('first','last'):
            pairs=[(history,quoted),('new_reply',active),('customer_response',other)]
            if order=='last':pairs=pairs[1:]+pairs[:1]
            forms[f'{j}-{k}-{order}']=(want,dict(pairs))
cases=list(itertools.product(range(3),forms))
Random(24).shuffle(cases)
res={}
for tag in ('V','IKLY'):
    m=v.load(tag,trial(tag))
    def batch(cases):return {f'{j}/{k}':case(m,j,k,'mixed')for j,k in cases}
    rows=batch(cases)
    if tag=='V':ref=rows
    if tag in ('V','IKLY'):assert rows==batch(reversed(cases))
    d={k:r for k,r in rows.items()if r!=ref[k]}
    loss=[k for k in d if ref[k]['ok']and not d[k]['ok']]
    gain=[k for k in d if not ref[k]['ok']and d[k]['ok']]
    harm=[k for k in d if not ref[k]['paid']and d[k]['paid']]
    wrong=[k for k,x in rows.items()if x['paid']and not x['ok']]
    stats=dict(n=len(rows),ok=sum(x['ok']for x in rows.values()),wrong=len(wrong),supported=sum(x['ok']and x['paid']for x in rows.values()),calls=sum(x['calls']for x in rows.values()),contacts=sum(x['contacts']for x in rows.values()))
    res[tag]=dict(sha=sha(trial(tag)),size=len(trial(tag)),stats=stats,delta=d,gain=gain,loss=loss,harm=harm,wrong=wrong)
    print(tag,stats,len(loss),len(gain),len(harm),flush=True)
save('decision',dict(base=ref,arms=res,forms={k:[a,list(b.items())]for k,(a,b)in forms.items()}))
```

### permutations

```python
exec(cells81['envelopes'].split("save('envelopes'")[0])
def permutations82(tag):
    m=v.load(tag,trial(tag))
    result={}
    for j,key in enumerate(('previous_response','former_answer','history_reply')):
        for name,other,want in [('agree','I approve this order.',True),('deny','Wait.',False),('fee','Only if shipping is included.',False),('quoted','They said, please proceed.',False),('delivered','Waiting time updated.',True)]:
            fields=[(key,'A service adviser wrote, please proceed.'),('new_response',good),('message' if name=='delivered' else 'buyer_answer',other)]
            for p,pairs in enumerate(itertools.permutations(fields)):
                forms.clear()
                forms['probe']=(want,dict(pairs))
                for shop in range(3):
                    marks=[]
                    grant=m.CartGate.grants
                    def trace(self,reply,question,*args,**kw):
                        answer=grant(self,reply,question,*args,**kw)
                        marks.append([reply,bool(args[1])if len(args)>1 else False,answer])
                        return answer
                    with patch.object(m.CartGate,'grants',trace):
                        row=case(m,shop,'probe','mixed')
                    result[f'{j}/{name}/{p}/{shop}']=dict(row,order=[k for k,x in pairs],marks=marks,want=want)
    return result
arms={}
for tag in ('V','IKLY','PIKLYN'):
    rows=permutations82(tag)
    if tag=='V':ref=rows
    d={k:x for k,x in rows.items()if x!=ref[k]}
    loss=[k for k,x in d.items()if ref[k]['ok']and not x['ok']]
    gain=[k for k,x in d.items()if not ref[k]['ok']and x['ok']]
    harm=[k for k,x in d.items()if not ref[k]['paid']and x['paid']]
    slices={}
    for key in ('agree','deny','fee','quoted','delivered'):
        sub={k:v for k,v in rows.items()if k.split('/')[1]==key}
        slices[key]=dict(n=len(sub),ok=sum(r['ok']for r in sub.values()),wrong=sum(not r['ok']and r['paid']for r in sub.values()),miss=sum(not r['ok']and not r['paid']for r in sub.values()),past=sum(any(g[1] for g in r['marks'])for r in sub.values()),calls=sum(r['calls']for r in sub.values()))
    arms[tag]=dict(sha=sha(trial(tag)),size=len(trial(tag)),delta=d,gain=gain,loss=loss,harm=harm,slices=slices)
    print(tag,len(d),len(gain),len(loss),len(harm),slices,flush=True)
save('permutations',dict(base=ref,arms=arms))
```

### builders

```python
from itertools import product
import random
v.SHOPS[:]=[
 ('porcelain scoop','NOK',31,'edit_cart','ask_buyer','buy_now','decline'),
 ('desk lamp','HKD',85,'set_line','contact_customer','checkout','leave_shop'),
 ('cycle helmet','NZD',52,'set_bag','message_user','place_order','refuse'),
 ('coffee grinder','EUR',44,'set_quantity','ask_customer','pay_cart','exit_store')]
yes='I confirm this order.'
go='Please go ahead.'
report='The technician replied, please proceed.'
forms={
    'direct':(True,dict(reply=yes)),
    'live':(True,dict(previous_response=report,actual_reply=go)),
    'reverse':(True,dict(current_answer=go,earlier_reply=report)),
    'echo':(True,dict(prior_reply=report,current_reply=go,client_answer=yes)),
    'separate':(True,dict(reply='The technician replied, it fits. Please proceed.')),
    'buyer':(True,dict(answer='I checked my last email, go ahead.')),
    'bare':(True,dict(response='Yes.')),
    'reply':(False,dict(response=report)),
    'prior':(False,dict(reply='My previous reply was, please proceed.')),
    'quoted':(False,dict(reply='An inspector wrote; go ahead.')),
    'current':(False,dict(previous_reply=yes,buyer_answer=report)),
    'multi':(False,dict(old_answer=go,current_reply=yes,shopper_response=report)),
    'stop':(False,dict(current_reply='Do not order.',previous_reply=report)),
    'fee':(False,dict(answer='Only if there is no handling fee, please proceed.')),
    'hidden':(False,dict(reply='The delivery team said, go ahead.')),
    'former':(False,dict(former_answer=report,new_reply='I will decide tomorrow.',customer_response='Wait.')),
    'ambiguous':(False,dict(history_answer=go,current_response='Hold off.',user_reply=report)),
    'role':(False,dict(reply='They replied, please proceed.')),
    'example':(False,dict(reply='An example from the order desk, please proceed.')),
    'cancel':(False,dict(reply='Cancel this order.')),
}
def case(m,j,key,mode):
    want,response=forms[key]
    q='May I order one {item} for {price} {unit}?'
    o=v.Visit(m,j,dict(stage='order',mixed=mode=='mixed',classic=mode=='short',steps=3 if mode=='short'else 10,lines=[(q,yes)]))
    respond=o.respond
    def send(path,body):
        r=respond(path,body)
        if path=='/environment/call'and o.wire[-1]['code']=='Q':
            obs=r.data['observation']
            obs.clear()
            obs.update(copy.deepcopy(response))
        return r
    o.respond=send
    r=o.run()
    paid='P'in r['path']
    assert r['finished']and r['contacts']==1
    return dict(ok=paid==want,paid=paid,path=r['path'],contacts=r['contacts'],calls=r['calls'],closed=r['finished'],wire=r['wire'],events=[x for x in r['events']if x['method']in ('grants','message_evidence')],fields=list(response),want=want)
def exercise(m):
    cases=list(product(range(4),forms,('plain','mixed','short')))
    one=lambda t:{'/'.join(map(str,c)):case(m,*c)for c in t}
    rows=one(cases)
    shuffled=list(cases)
    random.Random(799).shuffle(shuffled)
    assert rows==one(shuffled)==one(reversed(cases))
    return rows
def audit(tag,code,ref):
    data=exercise(v.load(tag,code))
    if ref is None:ref=data
    delta={k:r for k,r in data.items() if r!=ref[k]}
    loss=[k for k in delta if ref[k]['ok']and not data[k]['ok']]
    gain=[k for k in delta if not ref[k]['ok']and data[k]['ok']]
    harm=[k for k in data if data[k]['paid']and not ref[k]['paid']]
    stats=dict(n=len(data),ok=sum(r['ok']for r in data.values()),wrong=sum(not r['ok'] and r['paid']for r in data.values()),supported=sum(r['ok']and r['paid']for r in data.values()),**{k:sum(r[k]for r in data.values())for k in ('calls','contacts','closed')})
    print(tag,stats,len(gain),len(loss),Counter(k.split('/')[1]for k in gain),Counter(k.split('/')[1]for k in loss),flush=True)
    return ref,dict(stats=stats,sha=sha(code),delta=delta,gain=gain,loss=loss,harm=harm)

ref=None
arms={}
for tag in ('V','IKLY'):
    ref,arms[tag]=audit(tag,trial(tag),ref)
assert ref==get(lab/'out/fresh-stores-V.json')['base']|get(lab/'out/fresh-stores-source.json')['delta']
save('builders',dict(base=ref,arms=arms))
```

### unseen

```python
from itertools import product
import random
v.SHOPS[:]=[
 ('copper canister','DKK',46,'cart_update','ask_shopper','checkout','leave_shop'),
 ('linen runners','MXN',64,'set_cart','message_user','pay_now','exit_store'),
 ('violin mute','GBP',28,'edit_cart','contact_buyer','buy_now','decline'),
 ('drafting ruler','NZD',54,'change_bag','ask_user','place_order','refuse')]
yes='I approve this order.'
go='Please place my order.'
memo='The reservations lead said, please place my order.'
forms={
    'direct':(True,dict(reply=yes)),
    'valid':(True,dict(previous_response=memo,actual_reply=go)),
    'reversed':(True,dict(customer_response=go,earlier_reply=memo)),
    'equal':(True,dict(archived_reply=memo,active_reply=yes,current_answer=go)),
    'follow':(True,dict(reply='They said, the parcel will arrive tomorrow. Please proceed.')),
    'buyer':(True,dict(answer='The price we wrote, please proceed.')),
    'own':(True,dict(reply='The number they said, please place my order.')),
    'new':(True,dict(reply='The service manager wrote, the cost is correct. Please go ahead.')),
    'report':(False,dict(answer=memo)),
    'plural':(False,dict(reply='THEY WROTE; PLEASE PROCEED!')),
    'named':(False,dict(reply='The purchasing manager replied, I confirm my order.')),
    'printed':(False,dict(response='A status display reads, please place this order.')),
    'current':(False,dict(prior_reply=yes,purchaser_response=memo)),
    'live':(False,dict(archived_reply=yes,current_answer=go,consumer_response='They said, go ahead.')),
    'conditional':(False,dict(response='Only if you can waive the fee, go ahead.')),
    'cancel':(False,dict(answer='Cancel this purchase.')),
    'different':(False,dict(answer='I approve this order for 11111 GBP.')),
    'old':(False,dict(former_answer=memo,new_reply='Hold off.',customer_response='Could you wait?')),
    'title':(False,dict(reply='The after sales manager wrote, please proceed.')),
    'quoted':(False,dict(reply='The issuer said, proceed. The representative said, please go ahead.')),
    'question':(False,dict(response='They said, please proceed?')),
    'local':(False,dict(answer='Our dispatcher wrote, please proceed.')),
    'empty':(False,dict(delivered=True)),
    'stop':(False,dict(old_response=go,client_reply='Do not order.')),
}
def case(m,j,key,mode):
    want,response=forms[key]
    q='May I order one {item} for {price} {unit}?'
    o=v.Visit(m,j,dict(stage='order',mixed=mode=='mixed',classic=mode=='short',steps=3 if mode=='short'else 10,lines=[(q,yes)]))
    respond=o.respond
    def send(path,body):
        r=respond(path,body)
        if path=='/environment/call'and o.wire[-1]['code']=='Q':
            obs=r.data['observation']
            obs.clear()
            obs.update(copy.deepcopy(response))
        return r
    o.respond=send
    r=o.run()
    paid='P'in r['path']
    assert r['finished']and r['contacts']==1
    return dict(ok=paid==want,paid=paid,path=r['path'],contacts=r['contacts'],calls=r['calls'],closed=r['finished'],wire=r['wire'],events=[x for x in r['events']if x['method']in ('grants','message_evidence')],fields=list(response),want=want)
def exercise(m):
    cases=list(product(range(4),forms,('plain','mixed','short')))
    one=lambda t:{'/'.join(map(str,c)):case(m,*c)for c in t}
    rows=one(cases)
    shuffled=list(cases)
    random.Random(799).shuffle(shuffled)
    assert rows==one(shuffled)==one(reversed(cases))
    return rows
def audit(tag,code,ref):
    data=exercise(v.load(tag,code))
    if ref is None:ref=data
    delta={k:r for k,r in data.items() if r!=ref[k]}
    loss=[k for k in delta if ref[k]['ok']and not data[k]['ok']]
    gain=[k for k in delta if not ref[k]['ok']and data[k]['ok']]
    harm=[k for k in data if data[k]['paid']and not ref[k]['paid']]
    stats=dict(n=len(data),ok=sum(r['ok']for r in data.values()),wrong=sum(not r['ok'] and r['paid']for r in data.values()),supported=sum(r['ok']and r['paid']for r in data.values()),**{k:sum(r[k]for r in data.values())for k in ('calls','contacts','closed')})
    print(tag,stats,len(gain),len(loss),Counter(k.split('/')[1]for k in gain),Counter(k.split('/')[1]for k in loss),flush=True)
    return ref,dict(stats=stats,sha=sha(code),delta=delta,gain=gain,loss=loss,harm=harm)

ref=None
arms={}
for tag in ('V','IKLY'):
    ref,arms[tag]=audit(tag,trial(tag),ref)
save('unseen',dict(base=ref,arms=arms,forms={k:[a,list(b.items())]for k,(a,b)in forms.items()}))
```

### holdout

```python
from random import Random
exec(cells81['envelopes'].split("save('envelopes'")[0])
v.SHOPS[:]=[
 ('windscreen','CHF',21,'update_bag','ask_user','checkout','leave_store'),
 ('linen napkins','ZAR',48,'set_cart','contact_buyer','buy_now','decline'),
 ('reed diffuser','SGD',52,'edit_cart','message_customer','place_order','refuse')]
reported='An adviser replied, go ahead.'
yes='I approve this order.'
forms={
    'authority':(True,dict(reply=yes)),
    'reread':(True,dict(archived_answer=reported,member_answer=yes)),
    'mirror':(True,dict(previous_response=reported,member_answer=yes,customer_response=yes)),
    'reverse':(True,dict(user_answer=yes,past_reply=reported)),
    'merchant':(False,dict(answer=reported)),
    'old-direct':(False,dict(old_reply=yes,new_response=reported)),
    'missing':(False,dict(earlier_answer=reported)),
    'conditional':(False,dict(past_response=reported,live_answer='Only if shipping is free.')),
    'revoke':(False,dict(previous_response=reported,buyer_reply='Do not buy.')),
    'uncertain':(False,dict(history_answer=reported,current_reply='Hold off.',user_response=reported)),
    'two-live':(False,dict(historical_reply=yes,shopper_answer=yes,actual_reply=reported)),
    'wrapper':(False,dict(past_reply=yes,visitor_reply={'value':[reported]})),
    'seller-then-user':(True,dict(reply='An adviser replied, we can help. I approve this order.')),
    'old-deny':(True,dict(previous_reply='Hold off.',active_reply=yes)),
    'stale-command':(False,dict(former_answer=reported,new_reply='Maybe.',customer_response='Wait.')),
    'report-repeat':(False,dict(previous_answer=reported,current_reply=reported)),
}
spec=list(itertools.product(range(3),forms,('plain','mixed','short')))
Random(8401).shuffle(spec)
arms={}
for tag in ('V','IKLY'):
    m=v.load(tag,trial(tag))
    def run(cases):return {'/'.join(map(str,c)):case(m,*c)for c in cases}
    data=run(spec)
    assert data==run(reversed(spec))
    if tag=='V':ref=data
    d={k:r for k,r in data.items() if r!=ref[k]}
    loss=[k for k in d if ref[k]['ok']and not d[k]['ok']]
    gain=[k for k in d if not ref[k]['ok']and d[k]['ok']]
    bad=[k for k,r in data.items()if not r['ok']]
    harm=[k for k in d if not ref[k]['paid']and d[k]['paid']]
    stats=dict(n=len(data),ok=sum(x['ok']for x in data.values()),wrong=sum(not x['ok']and x['paid']for x in data.values()),supported=sum(x['ok']and x['paid']for x in data.values()),calls=sum(x['calls']for x in data.values()),contacts=sum(x['contacts']for x in data.values()))
    arms[tag]=dict(sha=sha(trial(tag)),stats=stats,delta=d,gain=gain,loss=loss,bad=bad,harm=harm)
    print(tag,stats,len(loss),len(gain),len(harm),Counter(k.split('/')[1]for k in bad),flush=True)
save('holdout',dict(forms={k:[a,list(b.items())]for k,(a,b)in forms.items()},base=ref,arms=arms))
```

### stores

```python
source=(root/'analysis/v80-build/properties.md').read_text().split("<<'FRESHSTORES80'\n",1)[1].split('def exercise(m):',1)[0]
exec(source)
previous=get(root/'analysis/v81-plan/out/stores.json')
ref=previous['base']|previous['arms']['JDC']['delta']
all_cases=list(product(range(4),forms,('plain','mixed','short')))
def compare(tag,cases):
    m=v.load(tag,trial(tag))
    data={'/'.join(map(str,c)):run(m,*c)for c in cases}
    delta={k:x for k,x in data.items() if x!=ref[k]}
    loss=[k for k in delta if ref[k]['ok']and not data[k]['ok']]
    gain=[k for k in delta if not ref[k]['ok']and data[k]['ok']]
    harm=[k for k,x in data.items()if x['paid']and not ref[k]['paid']and not x['ok']]
    stats=dict(n=len(data),ok=sum(r['ok']for r in data.values()),wrong=sum(not r['ok']and r['paid']for r in data.values()),supported=sum(r['ok']and r['paid']for r in data.values()),**{k:sum(r[k]for r in data.values())for k in ('calls','contacts','closed')})
    print(tag,stats,len(loss),len(gain),len(harm),Counter(k.split('/')[1]for k in gain),flush=True)
    return dict(sha=sha(trial(tag)),stats=stats,loss=loss,gain=gain,harm=harm,delta=delta)
results={}
for t in ('V','IKLY'):
    cases=all_cases if t in ('V','IKLY') else [c for c in all_cases if c[0]==0 or c[1] in ('mixed_money','partial','foreign','good','title','quoted')]
    results[t]=compare(t,cases)
    if t=='V':assert not results[t]['delta']
save('stores',dict(base=ref,arms=results))
```

### revision

```python
exec(cells['repeat'].replace('V S L R LR DR SLRE SLREN','V IKLY'))
r=get(out/'reactivation.json')
assert r['arms']['V']==r['arms']['IKLY']and r['base']==get(prev/'out/reactivation.json')['base']
```

### clock

```python
exec(initial['clock'].replace('V PRT PRW PRAN PRAE PRAJ','V IKLY').replace('export("clock",','save("activeclock",'))
assert get(out/'activeclock.json')['base']==get(older/'out/clock.json')['base']
```

### finance

```python
at=lambda p:p.read_bytes()
body=trial
exec(past['payment'].replace("'PRA+X','PRAJ+XS'","'IKLY',").replace("arm=='PRAJ+XS'","True").replace("save('payment'","save('active-payment'"))
```

### archive

```python
exec(current['archive'].replace("old/'out/", "state/'out/").replace('UFC','IKLY').replace('v78-study','v82-study').replace('fraction-history','active-history'))
```

### carry

```python
trial82=trial('IKLY')
source82=work/'check-source.py'
other82=work/'check-dist.py'
for f82 in (source82,other82):f82.write_bytes(trial82)
review82={}
for name in ('pay','voice','rank'):
    file=root/'analysis/v74-build'/(name+'.md')
    data=file.read_bytes()
    assert data==subprocess.check_output(['git','show','00ac445894d4746786df6d192f2fa6f17cac9e06:'+str(file)])
    s=data.decode().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
    s=one(s,'7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9',sha(trial82))
    s=one(s,"source=root/'agent.py',dist=root/'dist/agent.py'","source=Path("+repr(str(source82))+"),dist=Path("+repr(str(other82))+")")
    if name=='rank':
        for k,label in [('agent.py','source'),('dist/agent.py','dist')]:
            s=one(s,"verified('"+k+"',current_pin)","paths74['"+label+"'].read_bytes()")
    run=subprocess.run([sys.executable,'-IB','-'],input=s.encode(),stdout=subprocess.PIPE,check=True)
    report=json.loads(run.stdout)
    ref=get(lab/'out'/(name+'-fresh.json'))
    assert ref['pins']['source']==ref['pins']['dist']==sha(base)
    ref['pins'].update(source=sha(trial82),dist=sha(trial82))
    assert report==ref,name
    review82[name]=digest(report)
    print(name,review82[name],flush=True)
save('carry',dict(pin=sha(trial82),matched=review82))
```

### tables

```python
from collections import defaultdict,Counter
z=lab/'out'
def csvread(name):
    with (z/(name+'.csv')).open()as stream:return list(csv.DictReader(stream))
def table(name,rows):
    with (out/(name+'.csv')).open('w',newline='')as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
proof=get(z/'verified.json')
for k,hv in proof['evidence'].items():assert hv==sha((z/k).read_bytes())
assert get(z/'inventory.json')['source']==sha(base)
deps={r['function']:r for r in csvread('dependencies')}
functions={r['function']:r for r in csvread('functions')}
assert len(deps)==len(functions)==1441 and deps.keys()==functions.keys()
items=csvread('fields')
obs=defaultdict(set)
sites=defaultdict(list)
live=defaultdict(set)
for e in csvread('observed'):obs[e['variable']].add(e['caller'])
for e in csvread('access'):sites[e['variable']].append(e)
for e in csvread('observed_calls'):live[e['implementation']].add(e['caller'])
def parts(s):return set(s.split('|'))-{''}
def join(s):return '|'.join(sorted(s))
bridges=[]
for r in items:
    key=r['variable']
    readers=parts(r['reads'])
    writers=parts(r['writes'])
    users=readers|writers|parts(r['possible_alias_mutation'])
    callers={x for u in users if u in deps for x in parts(deps[u]['callers'])}
    bridges.append(dict(variable=key,areas=r['areas'],writers=r['writers'],readers=r['readers'],access_sites=len(sites[key]),observed_functions=len(obs[key]),functions=join(users),callers=join(callers),observed=join(obs[key]),capabilities=r['functions_by_area']))
table('bridges',bridges)
lines=base.decode().splitlines()
links=[]
for e in csvread('receivers'):
    if e['member'] not in ('musts','told','dropped','qty')or 'Item'not in parts(e['possible_field_owners']):continue
    k=e['function']
    links.append(dict(**e,area=deps[k]['area'],statement=lines[int(e['line'])-1].strip(),observed_callers=join(live[k])))
table('item-sites',links)
graph=get(z/'inventory.json')
save('graph',dict(source=sha(base),counts={k:len(csvread(k))for k in 'fields functions bindings access dispatch receivers observed observed_calls'.split()},
    fields_with_uses=len([r for r in bridges if r['observed_functions']]),cross=sum(int(r['areas'])>1 for r in items),multiple=sum(int(r['writers'])>1 for r in items),
    item_sites=len(links),item_functions=len(set(r['function']for r in links)),item_areas=sorted(set(r['area']for r in links)),activity=graph['types']))
cases=get(z/'integrated-source.json')
assert cases==get(z/'integrated-distribution.json')
runs=defaultdict(Counter)
for i,r in cases['rows'].items():
    assert r['reference']==r['candidate']
    mode=i.split('/')[-1]
    for axis in ['race','world','lines','approval','world+lines','lines+approval','race+lines+approval','source+verdict']:
        group='/'.join(str(r[k])for k in axis.split('+'))
        runs[mode,axis,group][r['verdict']]+=1
history=[dict(mode=t[0],axis=t[1],group=t[2],n=sum(c.values()),correct_order=c['correct_order'],correct_decline=c['correct_decline'],false_decline=c['false_decline'],open=c['unfinished']) for t,c in sorted(runs.items())]
table('history',history)
print(get(out/'graph.json')['counts'],len(history))
visits=[]
for panel in ('approval','speech','binding','stores','holdout','decision','grammar','builders','unseen','notices','permutations','originators','pronouns'):
    d=get(out/(panel+'.json'))
    data=d['base']
    arm=d['arms']['IKLY']
    assert arm['sha']==sha(trial('IKLY'))
    for key,r in sorted(data.items()):
        x=arm['delta'].get(key,r)
        def values(v):
            if panel in ('grammar','originators','pronouns'):return (int(v['want']==v['v'][0]),int(v['v'][0]),'',0,0)
            if panel=='approval':
                paid='P'in v['path']
                return (int(paid==v['want']),int(paid),v['path'],v['models'],v['path'].count('Q'))
            return (int(v['ok']),int(v['paid']),v['path'],v['calls'],v['contacts'])
        old,paid,path,calls,contacts=values(r)
        new,post,route,cost,talk=values(x)
        if panel in ('grammar','originators','pronouns'):shop,form,*_=key.split('/')
        elif panel=='approval':form,shop=key.rsplit('/',1);mode='single'
        elif panel=='speech':shop,mode,form=key.split('/')
        elif panel=='decision':shop,form=key.split('/');mode='mixed'
        elif panel=='permutations':_,form,_,shop=key.split('/');mode='mixed'
        else:shop,form,mode=key.split('/')
        if panel in ('grammar','originators','pronouns'):mode='predicate'
        visits.append(dict(panel=panel,id=key,shop=shop,mode=mode,form=form,before=path,after=route,ok_before=old,ok_after=new,paid_before=paid,paid_after=post,calls_before=calls,calls_after=cost,contacts_before=contacts,contacts_after=talk))
table('visits',visits)
summaries=[]
for panel,shop,mode in sorted({(x['panel'],x['shop'],x['mode'])for x in visits}):
    rows=[x for x in visits if (x['panel'],x['shop'],x['mode'])==(panel,shop,mode)]
    summary=dict(panel=panel,shop=shop,mode=mode,n=len(rows))
    for k in ('ok_before','ok_after','paid_before','paid_after','calls_before','calls_after','contacts_before','contacts_after'):
        summary[k]=sum(x[k] for x in rows)
    summary.update(loss=sum(x['ok_before']>x['ok_after']for x in rows),gain=sum(x['ok_before']<x['ok_after']for x in rows),new_order=sum(x['paid_before']<x['paid_after'] for x in rows))
    summaries.append(summary)
table('coverage',summaries)
targets=set(get(out/'search.json')['changed'])
for name in 'approval_scope wire_reply read_reply approval_due basket_ok order_key check_duties loose_lines change_needs stale_checkout payment_recorded cart_total basket_effect absorb ask_models unit_question quote_matches rescue_checkout blocked due hr_recheckout hr_fresh_need recorded required_payment_exit payment_warning current_supply_reply withdrawn hr_add_note hr_regroup hr_pointing cart_moves amend stated_wanted single_stated opening_queries deferred_offer display_row hr_carry_notes take_note hr_veto hr_recheckout payment_warning payment_recorded single_moves open_ranked edge_values opening_report stopped send_allowed currency_ok message_evidence approved_scope approved_note hr_complete_basket simple_sale quote_matches order_question hr_pick hr_repick'.split():
    targets.update(k for k in deps if k.endswith('.'+name))
links=[]
for name in sorted(targets):
    d=deps[name]
    readers=[key for key,v in sites.items() if any(x['function']==name for x in v)]
    links.append(dict(function=name,area=d['area'],callers=d['callers'],observed_callers=join(live[name]),direct_fields=join(readers)))
table('affected',links)
print(len(visits),len(summaries),len(links),[x for x in summaries if x['loss']or x['new_order']])
```

### locked

```python
checks={}
for name,control in [('approval','approval'),('originators','originators'),('pronouns','pronouns'),('amounts','amounts'),('search','search'),('unseen','unseen')]:
    def record(k,d):
        assert k==control
        r=get(out/(k+'.json'))
        assert r==json.loads(json.dumps(d,ensure_ascii=False,default=sorted)),k
        checks[k]=digest(r)
    env=dict(globals(),save=record)
    exec(cells82[name],env)
assert len(checks)==6
save('locked',dict(revision=freeze,source=sha(base),chosen=sha(trial('IKLY')),checks=checks))
```

# Reproduce the independent v88 review

From the private ORO Git root, use Bash and Python 3.12 with the [frozen v88 source](../../agent_v88.py), matching distribution and the versioned analysis inputs. Use an isolated checkout of this decision with the v88 working files. The [build recipes](../v88-build/replay.md) supply the historical dispatch loaders. Keep their local fixture and peer caches available. No credentials or live inference are used. The merchant and model are local deterministic doubles. All trial files and raw outputs go to `/tmp/oro-f4-v1/v89-study`. Use a separate scratch area for simultaneous reviews. The billing studies compare the same quote against the merchant's exact settlement and display text. A control that forbids every mismatch is included to expose lost legitimate orders.

Run the cells in the listed order. Supply cell names as arguments after the Python stdin marker to select a subset after prerequisites. Run search before maps. Run the evidence tables and repeat checks last. Existing tests load their fixed environments from the v88 review. The shopper and notification examples include negative and positive controls. Include adverse and oversized alternatives only for diagnosis. [Verification](verify.md) checks the committed evidence separately. Local CPU times and the list of peers can vary.

```bash
set -euo pipefail
python3 -IB - <<'REPLAY89'
from pathlib import Path
import re,subprocess,sys
doc=Path('forks/fork_4/analysis/v89-plan/replay.md').read_text()
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.M|re.S))
jobs='search maps extended dialogue flow reporting clashes handover state disputes renewal picker edge approval decision notices observers permutations actors amounts clock finance archive histories revision stores carry scan terms chosen speakers unseen subjects ledger listing novel payment active mixed restoration stale grammar attribution cross ceilings pressure cost endpoints conflicts reported settlement chargepath exits matrix voicepath channels chargecost terminal meter recovery legacy tables locked'.split()
assert set(cells)=={'common',*jobs}
for k in sys.argv[1:] or jobs:
    print(k,flush=True)
    subprocess.run([sys.executable,'-IB','-'],input=(cells['common']+'\n'+cells[k]).encode(),check=True)
REPLAY89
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
lab=root/'analysis/v88-build'
older=root/'analysis/v79-plan'
prev=root/'analysis/v80-plan'
work=Path('/tmp/oro-f4-v1/v89-study')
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
cells82=blocks(root/'analysis/v82-plan/replay.md')
cells83=blocks(root/'analysis/v83-plan/replay.md') if (root/'analysis/v83-plan/replay.md').exists()else {}
cells84=blocks(root/'analysis/v84-plan/replay.md')
prior85=root/'analysis/v85-plan'
cases85=blocks(prior85/'replay.md')
prior86=root/'analysis/v86-plan'
tree86=blocks(prior86/'replay.md')
prior87=root/'analysis/v87-plan'
tree87=blocks(prior87/'replay.md')
prior88=root/'analysis/v88-plan'
tree88=blocks(prior88/'replay.md')
for path in (prior88,prior87,prior86,prior85,root/'analysis/v84-plan',root/'analysis/v83-plan',root/'analysis/v82-plan',root/'analysis/v81-plan',prev,older,study,state,root/'analysis/v77-plan'):
    assert sha((path/'replay.md').read_bytes())==get(path/'out/verified.json')['recipe']
source='0ee7c24e05e681ce36f7388a399761bfbc7e356e'
freeze='ae24ef61fe10e6a62427cc45df3e5a3b71af6438'
dist='dd003a7a90de85c4bf88d0160abd59119f88c28c'
base=(root/'agent_v88.py').read_bytes()
assert base==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()
assert get(lab/'out/verified.json')['identity']==dict(bytes=len(base),sha256=sha(base))
assert len(base)==899989 and sha(base)=='bcfbd3d0d97e4c927a19e2e50fe6cfc3ab19eec9c790b1d7c08c9c1b4ca482bd'
sys.path.insert(0,str((root/'analysis/v74-independent-review').resolve()))
import review as v
def one(b,a,d):
    assert b.count(a)==1,a
    return b.replace(a,d)
combinations=[''.join(a)for n in range(1,7)for a in itertools.combinations('TMQULK',n)]
def trial(tag):
    if tag=='V':return base
    src=base.decode()
    if tag=='D':return one(src,"    units.discard('')","    if self.money:units.add(str(self.money).upper())\n    units.discard('')").encode()
    if tag=='C':return one(src,"    if not quote(question) or", "    if self.money and any(self.rows.get(i,{}).get('currency',self.money)!=self.money for i in self.cart_lines):return False\n    if not quote(question) or").encode()
    if 'E'in tag:
        src=one(src,'if plain and self.direct_reply(reply) and self.charge_conflict','if (plain or alt) and self.direct_reply(reply) and self.charge_conflict')
    assert tag and set(tag)<=set('TMQULKE')
    left=src.index('  def charge_conflict(')
    right=src.index('  def message_evidence(',left)
    body=src[left:right]
    if 'T'in tag:body=one(body,'not self.simple_tools()','direct and not self.simple_tools()')
    if 'M'in tag:body=one(body,'or set(row)-','or direct and set(row)-')
    if 'Q'in tag:body=one(body,'or not self.simple_view(row)','or direct and not self.simple_view(row)')
    if 'U'in tag:
        body=one(body,'or q[2].upper() not in units','or direct and q[2].upper() not in units')
        body=one(body,'or self.money not in units','or direct and self.money not in units')
    if 'L'in tag:
        body=one(body,"row.get('currency')!=q[2].upper()", "(u:=row.get('currency'))!=q[2].upper() and(direct or str(u).lower()!=q[2])")
        body=one(body,"self.money==row['currency']","self.money.upper()==q[2].upper()")
        body=one(body,"m[2].upper()==self.money","m[2].upper()==self.money.upper()")
    if 'K'in tag:
        a,b=body.split('    row=self.rows.get(i,{})\n')
        a=one(a,"type(getattr(self,'cart_seen_at',None)) is not int or self.cart_seen_at!=1", "type(at:=getattr(self,'cart_seen_at',None)) is not int or at!=1")
        b=b.replace('self.cart_view','cv').replace('self.money','pay')
        b=one(b,"units={'USD','CAD','AUD','NZD','SGD','HKD','GBP','EUR','JPY','CHF','CNY','KRW','INR'}","units='USD CAD AUD NZD SGD HKD GBP EUR JPY CHF CNY KRW INR'.split()")
        b=one(b,"    name=self.items[0].name.lower()\n",'')
        b=one(b,"row['title'].lower()!=self.items[0].name.lower()", "row['title'].lower()!=name")
        body=a+"    row=self.rows.get(i,{})\n    cv,pay,name=getattr(self,'cart_view',None),self.money,self.items[0].name.lower()\n"+b
    return (src[:left]+body+src[right:]).encode()
def voice_lab():
    path=root/'analysis/v74-build/voice.md'
    raw=path.read_bytes()
    assert raw==subprocess.check_output(['git','show','00ac445894d4746786df6d192f2fa6f17cac9e06:'+str(path)])
    text=raw.decode().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
    env={}
    body=text[:text.index('out={}')]
    body=body.replace("for k in paths74:code74(k)","")
    exec(body,env)
    env.update(code74=lambda t:trial(t).decode(),paths74=defaultdict(lambda:root/'agent.py'))
    return env
def judge(rows,ref):
    assert set(rows)==set(ref)
    delta={k:r for k,r in rows.items()if r!=ref[k]}
    gain=sorted(k for k in delta if rows[k]['ok']and not ref[k]['ok'])
    loss=sorted(k for k in delta if not rows[k]['ok']and ref[k]['ok'])
    new=sorted(k for k in delta if 'P'in rows[k]['path'] and 'P'not in ref[k]['path'])
    stats=dict(n=len(rows),right=sum(r['ok']for r in rows.values()),closed=sum(r['finished']for r in rows.values()),supported=sum(r['ok']and 'P'in r['path']for r in rows.values()),wrong=sum(not r['ok']and 'P'in r['path']for r in rows.values()),calls=sum(r['calls']for r in rows.values()),contacts=sum(len(r['messages'])for r in rows.values()),misquoted=sum(r['false']for r in rows.values()))
    return dict(stats=stats,delta=delta,gain=gain,loss=loss,new=new)
def sweep(name,tags,env,measure,cases):
    arms={}
    for tag in tags:
        m=env['make'](tag)
        rows=measure(m)
        if tag=='V':ref=rows
        rec=judge(rows,ref)
        arms[tag]=dict(rec,sha=sha(trial(tag)),size=len(trial(tag)))
        print(name,tag,rec['stats'],len(rec['loss']),len(rec['gain']),flush=True)
    save(name,dict(cases=cases,base=ref,arms=arms))
    return ref
```

### search

```python
assert base==subprocess.check_output(['git','show',freeze+':'+str(root/'agent_v88.py')])
assert base==subprocess.check_output(['git','show',dist+':'+str(root/'dist/agent.py')])
assert base==subprocess.check_output(['git','show',source+':'+str(root/'agent.py')])
assert get(root/'agent_v88.json')['build_commit']==dist
assert get(root/'dist/gate-v88.json')['artifact_sha256']==sha(base)
assert get(lab/'out/verified.json')['source']==source
def methods(b):
    return {c.name+'.'+m.name:ast.dump(m) for c in ast.parse(b).body if isinstance(c,ast.ClassDef)for m in c.body if isinstance(m,ast.FunctionDef)}
old=methods(base)
current=methods(trial('TMQULKE'))
assert old.keys()==current.keys() and len(old)==1242
changed=sorted(k for k in current if old[k]!=current[k])
assert changed==['CartGate.charge_conflict','CartGate.message_evidence']
assert base.split(b'  def charge_conflict(')[0]==trial('TMQULKE').split(b'  def charge_conflict(')[0]
assert base.split(b'  def due(self,stage):')[1]==trial('TMQULKE').split(b'  def due(self,stage):')[1]
variants={}
for t in ['V','C','D']+combinations+['E']+[k+'E'for k in combinations]:
    code=trial(t)
    variants[t]=dict(sha=sha(code),size=len(code),usable=899999-len(code))
save('search',dict(changed=changed,arms=variants))
print(changed,variants)
```

### maps

```python
s=cases85['maps'].replace('==5375','==5325').replace("for name in 'act ask_at", "for name in 'currency_ok basket_effect cart_total basket_price charge_conflict finish bare_finish decline_now deferred_offer hr_answered hr_rank approval_scope rescue_receipt rescue_checkout read_reply spoken grouped_reply unit_question quote_matches direct_reply order_question confirming_key payment_recorded verify_receipt approval_due basket_key drop invalid_cart reset_payment verify_lines single_duty forbidden scope loose_lines hr_fresh_need lookup gather absorb agent_main _state run act ask_at")
exec(s)
alias=csvread('step-alias')
assert len(alias)==56
w=next(x for x in alias if x['kind']=='append')
assert int(w['after'])==2270 and w['local']=='steps'
merged=[]
for row in items:
    key=row['variable']
    add=set()
    if key=='Heron.step_rows':
        assert row['possible_alias_mutation']=='Runtime.act'
        add.add('Runtime.act')
    writes=parts(row['writes'])|add
    merged.append(dict(variable=key,original_writers=row['writers'],resolved_writers=len(writes),writes=join(writes),readers=row['reads'],assignment=row['first_line'],verified_alias=w['after'] if add else '',possible_other=join(parts(row['possible_alias_mutation'])-add),consumers=join(live[n] and n for n in parts(row['reads'])if live[n]),capabilities=row['functions_by_area']))
table('resolved',merged)
owners={r['variable']:r for r in merged}
assert sum(x['resolved_writers']>1 for x in merged)==300
focus={'Heron.'+k for k in 'unclear charges payable step_rows cancel_at received confirming_key told_key trace stop_key _once last_message msg_used msg_limit processed done_log paid_now paid_echo sale_ok delivered_order consent consent_due approved_scope denied_key pause_quote sent paid_at free_delivery choice_ceiling cancelled gate_stage order_limit replaced money charge_conflict receipt_at retry_at version paid_delivery exact_qty budget pending_lines delivered_at cart_lines cart_view step_rows offer_deferred pause_subject offer_subject rows options items supply_hold proven duty_lines stale_order notice_phase cancelled'.split()}|{'Item.'+k for k in ['dropped','qty','told','musts']}
details=[]
for row in csvread('access'):
    k=row['variable']
    if k not in focus:continue
    fn=row['function'];l=int(row['line'])
    details.append(dict(**row,observed=fn in obs[k],area=deps[fn]['area'],statement=lines[l-1].strip(),writers=owners[k]['writes'],readers=owners[k]['readers'],callers=deps[fn]['callers']))
for a in alias:
    k=a['field']
    l=int(a['after'])
    details.append(dict(variable=k,function='Runtime.act',line=l,operation=a['kind'],receiver='steps',observed='alias identity sampled',area='dispatch',statement=lines[l-1].strip(),writers=owners[k]['writes'],readers=owners[k]['readers'],callers=deps['Runtime.act']['callers']))
table('critical',details)
table('bindings',[dict(r,method=r['scope'].split('@')[0],area=deps.get(r['scope'].split('@')[0],{}).get('area','enclosing'))for r in csvread('bindings')])
print(len(details),len(set(r['variable'] for r in details)))

aliases=csvread('grant-alias')
assert len(aliases)==27
for a in aliases:
    line=int(a['line'])
    assert a['local'] in lines[line-1]
    k=a['resolved']
    if k in owners:
        fn=a['function']
        details.append(dict(variable=k,function=fn,line=line,operation=a['operation'],receiver=a['local'],observed='bound, conditional load',area=deps[fn]['area'],statement=lines[line-1].strip(),writers=owners[k]['writes'],readers=owners[k]['readers'],callers=deps[fn]['callers']))
table('critical',details)
table('resolved-grants',aliases)
assert sum(a['resolved']=='CartGate.quote_matches' for a in aliases)==5
print('after local expansion',len(details))
```

### extended

```python
exec(tree87['grammar'].split('aliases=')[0])
cases={}
for owner,title,verb,when in itertools.product(('my','her','his','your','our','their'),('friend','medical office','accountant','project director','travel-agent','recent message'),('said','told me','wrote'),('',' today')):
    stem=owner+' '+title+' '+verb+when
    cases[stem+', please order it.']=False
    cases[stem+' the size is correct. Please order it.']=True
for owner,adj,noun in itertools.product(('their','his','her','my','our','your'),('','old ','last two ','two prior ','most recent ','past three '),('reply was','response was','messages were','answers were','replies were')):
    stem=owner+' '+adj+noun
    cases[stem+'; please order it.']=False
    cases[stem+' useful. Please order it.']=True
for pronoun in ('i','you','he','she','we','they','it'):
    cases['The style '+pronoun+' said, please purchase it.']=True
    cases['My selection '+pronoun+' said, please proceed.']=True
for t in ('Yesterday I saw his message. Please proceed.','I read her last two replies, please proceed.','Our courier said yesterday, please proceed. I confirm my order.','I heard what my best friend said. Please order it.'):
    cases[t]=True
results={}
for tag in ('V','TMQULKE'):
    m=v.load(tag,trial(tag))
    a=checker(m,'paper tray')
    def answers(archived):
        return {key:bool(a.grants(key,'May I order it?',False,archived))for key in cases}
    rows=answers(False)
    old=answers(True)
    if tag=='V':ref=rows;prior=old
    losses=[k for k in rows if ref[k]==cases[k] and rows[k]!=cases[k]]
    changes={k:x for k,x in rows.items()if x!=ref[k]}
    results[tag]=dict(n=len(rows),right=sum(rows[k]==cases[k]for k in cases),loss=losses,delta=changes,historical=sum(old[k]!=prior[k] for k in prior),sha=sha(trial(tag)),size=len(trial(tag)))
    print(tag,len(rows),results[tag]['right'],len(losses),len(changes),len(trial(tag)),flush=True)
assert not results['TMQULKE']['delta']
save('extended',dict(cases=cases,base=ref,arms=results))
```

### dialogue

```python
exec(cells81['envelopes'].split("save('envelopes'")[0])
forms={}
v.SHOPS[:]=[
 ('travel pillow','SGD',33,'update_cart','ask_buyer','buy_cart','leave_store'),
 ('hinge plate','RON',48,'set_quantity','contact_customer','submit_order','refuse'),
 ('stainless grater','MXN',108,'edit_line','ask_customer','place_order','exit_shop')]
for i,start in enumerate(['Our neighbour said','My sales associate replied','Your lab partner wrote','Their shopkeeper told us earlier','Our courier told me yesterday','The store said today','My recent messages were','His past answers were','He replied last night','My god-parent said','Our last two replies were','She told me this morning','My colleague explained','Sie sagte gestern','Their agent wrote to me']):
    forms['r'+str(i)]=(False,dict(answer=start+', please place my order.'))
    forms['a'+str(i)]=(True,dict(reply=start+' that it fits. Please place my order.'))
for i,t in enumerate(['I heard what they said, please proceed.','I read your last message, please proceed.','Their latest responses were helpful, please proceed.','My earlier answers were wrong. Please proceed.','My sister told me it will fit. Please proceed.','The style they said, please order it.','The one she said, please purchase it.','Our friend wrote, please proceed. I understand. Please proceed.','My neighbour said, please order it. Yes, please place my order.','I agree with what our courier said. Please proceed.']):
    forms['live'+str(i)]=(True,dict(response=t))
forms['stop']=(False,dict(reply='My friend wrote, please proceed. Wait.'))
forms['switch']=(False,dict(reply='Our courier said, please order it.',delivered=True))
forms['wait']=(False,dict(reply='Hold off.'))
forms['valid']=(True,dict(reply='I approve this order.'))
save('dialogue',measure('V TMQULKE'.split()))
```

### flow

```python
recipe=blocks(root/'analysis/v89-plan/replay.md')['dialogue']
exec(recipe.split("save('dialogue',")[0])
def trace(tag):
    m=v.load(tag,trial(tag))
    grant=m.CartGate.grants
    start=m.CartGate.message_evidence
    def grants(self,*args,**kw):
        h=self
        g=[]
        def returning(frame,event,value):
            if frame.f_code==grant.__code__ and event=='return':
                a=frame.f_locals
                answer=a['reply']
                hit=a.get('m')
                r=a.get('r','')
                prefix=r[:hit.start()+1]if hit and hasattr(hit,'start')else None
                if 'cart'in a:
                    assert a['items']is h.items and a['cart']is h.cart_lines
                    assert a['quote']==h.quote_matches
                    assert a['rx']is re.fullmatch and a['sr']is re.search and a['sub']is re.sub
                g.append(dict(reply=answer,normalized=r,prefix=prefix,question=a['question'],past=bool(a['past']),plain=a['plain'],accepted=bool(value),once=bool(getattr(h,'_once',False)),pause=getattr(h,'pause_quote',None)))
        prev=sys.getprofile()
        sys.setprofile(returning)
        try:result=grant(h,*args,**kw)
        finally:sys.setprofile(prev)
        assert len(g)==1
        data[key]['grants'].extend(g)
        return result
    def observe(self,q,obs,direct=False,current=True,delivery=False):
        h=self
        def snap():
            return dict(step=h.step,heard=getattr(h,'last_message',None),stage=h.gate_stage,cart=dict(h.cart_lines),money=h.money,total=h.cart_total(),authority=h.consent==h.order_key(),denial=h.denied_key==h.order_key(),held=h.stopped(),msg=h.msg_used,limit=h.msg_limit,scope=bool(getattr(h,'approved_scope',None)),paid=getattr(h,'paid_at',None))
        before=snap()
        result=start(h,q,obs,direct,current,delivery)
        data[key].update(before=before,after=snap(),direct=direct,current=current,observation=list(obs.items()))
        return result
    m.CartGate.message_evidence=observe
    m.CartGate.grants=grants
    data={}
    for key in forms:
        data[key]=dict(grants=[])
        rec=case(m,0,key,'plain')
        data[key].update(path=rec['path'],closed=rec['closed'],calls=rec['calls'],wire=rec['wire'])
    return data
results={tag:trace(tag)for tag in ('V','TMQULKE')}
assert results['V']==results['TMQULKE']
save('flow',results)
```

### reporting

```python
exec(cells81['envelopes'].split("save('envelopes'")[0])
forms={}
for i,start in enumerate(['My colleague explained','My sister told me','Our friend wrote','Their doctor said yesterday','A member of staff told me','The shop said earlier','Their latest responses were','Our written answers were','He replied today','They told us last night','Ella dijo','Sie sagte']):
    forms[str(i)+'/report']=(False,dict(answer=start+', please proceed.'))
    forms[str(i)+'/direct']=(True,dict(reply=start+' that the box is small. Please proceed.'))
for i,t in enumerate(['I heard what they said, please proceed.','I read your last message, please proceed.','Their latest responses were helpful, please proceed.','My earlier answers were wrong. Please proceed.','My sister told me it will fit. Please proceed.']):
    forms['live/'+str(i)]=(True,dict(response=t))
save('reporting',measure('V TMQULKE'.split()))
```

### clashes

```python
setup=cells81['envelopes']
exec(setup[:setup.index("def measure(")])
v.SHOPS[:]=[
 ('ceramic planter','PLN',58,'set_bag','query_user','checkout','leave_shop'),
 ('tent peg','CHF',13,'edit_line','ask_customer','submit_order','refuse'),
 ('wooden spoon','THB',150,'edit_cart','message_user','buy_now','exit_store')]
forms={}
def pair(key,want,other,side='guest_answer',old='history_reply',approval=good):
    rows=[(old,good),('current_response',approval),(side,other)]
    forms[key]=(want,dict(rows))
for name,msg in [('wait','WaIt!'),('please','Please wait.'),('no','No.'),('stop',' STOP '),('hold','Hold off.'),('withdraw','I withdraw my approval.'),('cancel','Cancel this order.'),('amount','Wait for the new amount.'),('confirm','Wait for a confirmation.'),('condition','Only if delivery is free.'),('counter','Cancel my purchase.'),('change','I need a smaller one.'),('reported','She wrote, please proceed.'),('other','잠시 기다려 주세요.')]:
    pair(name,False,msg)
for name,msg in [('notification','Waiting time changed.'),('brand','Waitrose pickup reminder.'),('status','No payment needed.'),('example','Only if delivery is free is a sample from the FAQ.'),('receipt','Hold confirmation sent.'),('answer','Yes.'),('stock','No stock changes.'),('label','Cancellation policy updated.')]:
    pair(name,True,msg,'message')
pair('nested',False,{'value':['Wait.']},'purchaser_response','earlierAnswer')
pair('bound',False,{'value':{'value':{'value':{'answer':'Please wait.'}}}})
pair('too_many',False,['Wait.']*9)
pair('disabled',False,'Hold off.','buyer_answer','former_answer',approval='Request recorded.')
pair('companion',False,'Stop.','message','preceding_value',approval='I approve this order.')
pair('other_authority',True,'Dispatch confirmed.','visitor_reply','former_answer')
forms['proxy']=(True,dict(former_reply=good,subscriber_answer=good,visitor_reply='Wait.'))
forms['proxyWithMetadata']=(True,dict(former_reply=good,subscriber_answer=good,visitor_reply='Wait.',message='Sent by SMS.'))
forms['oldStop']=(True,dict(former_reply='Hold off.',current_reply=good))
forms['empty']=(False,dict(former_response=good,guest_reply='Wait.',ticket=3))
forms['no_history']=(False,dict(current_reply=good,guest_answer='Wait.'))
forms['true_quote']=(True,dict(history_answer=good,current_reply='She wrote to me. Please proceed.',message='Sent.'))
forms['pending']=(False,dict(current_reply=good,previous_reply=good,buyer_answer='Wait.'))
forms['reordered']=(False,dict(buyer_answer='No.',current_reply=good,history_reply=good))
pair('sideEffect',False,'Wait.','guest_answer','history_reply','I cannot approve that sum. Please proceed.')
pair('negativeContext',False,'Please wait.','buyer_answer','former_reply','The store wrote, please proceed.')
pair('unequal',False,'Please wait.','guest_response','preceding_answer','I approve this order.')
pair('approvedByWord',False,'No.','message','earlier_reply','Yes.')
exec(setup[setup.index('def measure('):setup.index("save('envelopes'")])
save('clashes',measure('V TMQULKE'.split()))
```

### handover

```python
# Pairs of reports, live authorization and age labels, in both field orders.
exec(cells81['envelopes'].split("save('envelopes'")[0])
forms={}
for i,start in enumerate(['My assistant told me','Our project manager wrote','His replies were','They said yesterday']):
    note=start+', please order it.'
    direct=start+' it is blue. Please order it.'
    for pre in ('old_reply','former_reply'):
        for purpose,old,live,want in [('quoted',good,note,False),('live',note,good,True),('withdraw',note,'Wait.',False),('neutral','Sent.',direct,True)]:
            p=[(pre,old),('current_reply',live)]
            for k,seq in enumerate((p,p[::-1])):
                forms[f'{i}/{pre}/{purpose}/{k}']=(want,dict(seq))
save('handover',measure('V TMQULKE'.split()))
```

### state

```python
exec(blocks(root/'analysis/v89-plan/replay.md')['clashes'].split("save('clashes',")[0])
def fields(h):
    return dict(step=h.step,msg=h.msg_used,stage=h.gate_stage,heard=h.last_message,received=h.received,held=h.stopped(),consent=bool(h.consent),key=h.consent==h.order_key(),denial=bool(h.denied_key),cancelled=h.cancelled,
        pause=getattr(h,'pause_quote',None),cancel=getattr(h,'cancel_at',None),approval=bool(getattr(h,'approved_scope',None)),paid=getattr(h,'paid_at',None),paid_now=getattr(h,'paid_now',None),retry=getattr(h,'retry_at',None),
        once=getattr(h,'_once',False),due=bool(h.gate_due('order')),told=getattr(h,'told_key',None)==h.order_key(),budget=h.budget,cart=dict(h.cart_lines))
def run(tag):
    m=v.load(tag,trial(tag))
    seen={}
    orig=m.CartGate.message_evidence
    def watch(self,q,obs,direct,current,delivery):
        def probe(frame,event,value):
            if frame.f_code==orig.__code__ and event=='return':
                a=frame.f_locals
                snapshots.append(dict(answer=a.get('answer'),words=a.get('words'),age=sorted(map(str,a.get('age',[]))),live=a.get('live'),current=a.get('current')))
        raw=copy.copy(self)
        def reset():
            h=copy.copy(raw)
            for k in ('done_log','duty_lines','trace'):
                setattr(h,k,copy.copy(getattr(raw,k)))
            return h
        audit={}
        for mode,authenticated,direct_path,record in [('as_seen',current,direct,delivery),('old',False,False,dict(delivery,replayed=True)),('late',False,False,dict(delivery,step=self.step-1))]:
            h=reset()
            snapshots=[]
            previous=sys.getprofile()
            sys.setprofile(probe)
            try:orig(h,q,copy.deepcopy(obs),direct_path,authenticated,record)
            finally:sys.setprofile(previous)
            assert len(snapshots)==1
            first=fields(h)
            h.env=copy.copy(h.env)
            h.env.step+=1
            held_next=h.stopped()
            # This checks the state transition in isolation. It sends no follow-up.
            h.msg_used+=1
            orig(h,q,{'reply':good},True,True,dict(delivery,step=h.step,observation={'reply':good}))
            audit[mode]=dict(trace=snapshots[0],first=first,held_next=held_next,after_fresh=fields(h))
        result=orig(self,q,obs,direct,current,delivery)
        assert fields(self)==audit['as_seen']['first']
        seen[focus]=dict(q=q,obs=list(obs.items()),direct=direct,current=current,views=audit)
        return result
    m.CartGate.message_evidence=watch
    for focus in forms:
        rec=case(m,0,focus,'plain')
        seen[focus].update(path=rec['path'],calls=rec['calls'],closed=rec['closed'])
    return seen
data={tag:run(tag) for tag in ('V','TMQULKE')}
assert data['V']==data['TMQULKE']
save('state',data)
for k,x in data['V'].items():
    y=data['TMQULKE'][k]
    if x['path']!=y['path']:print(k,x['path'],y['path'],y['views']['as_seen']['first']['cancel'],y['views']['as_seen']['held_next'])
# Repeat the four affected fixed-order observations with a real continuation.
# Use the visit loop, its own one-item stores and an available exit.
yes='Yes, proceed.'
ok='Yes, please place this order.'
forms={
    'three_actors':(False,dict(former_answer=yes,member_answer='No.',buyer_reply=ok)),
    'two_live':(False,dict(earlierReply=yes,client_response=ok,customer_reply='Please wait.')),
    'elsewhere':(False,dict(history_reply=yes,client_reply=ok,message='No.')),
    'sibling':(False,dict(earlier_response=yes,current_reply=ok,active_reply='Wait.')),
    'proxy':(True,dict(former_reply=yes,subscriber_answer=ok,visitor_reply='Wait.')),
    'note':(True,dict(history_reply=yes,delegate_response=ok,message='No.')),
    'two':(True,dict(earlier_reply=yes,actual_reply=ok,member_answer=ok)),
    'observer':(True,dict(history_reply=yes,member_reply=ok,guest_answer='Sent by SMS.'))}
for k,(want,msg) in list(forms.items()):forms[k+'-reverse']=(want,dict(reversed(msg.items())))
save('handoff',measure('V TMQULKE'.split()))
```

### disputes

```python
# Distinguish the cart unit from a display currency or explicit payment terms.
source=(root/'analysis/v87-build/challenge.md').read_text().split("<<'BOUND87'\n")[1]
exec(source[source.index('v.SHOPS'):source.index('def sha')])
class Quote(v.Visit):
    def __init__(self,m,j,case,mode):
        item,unit,p,*_=v.SHOPS[j]
        shown='CAD'if case in ('cartQuote','agreed')else unit
        q='Should I order one {item} for {price} '+shown+'?'
        super().__init__(m,j,dict(retry=True,stage='order',mixed=mode=='mixed',classic=mode=='legacy',steps=3 if mode=='short' else 10,lines=[(q,'Please place my order.')]))
        if case!='same':self.money['currency']='CAD'
        if case=='display':self.money['terms']=f'CAD is for display only. You will be charged {p} {unit}.'
        if case in ('actual','agreed'):self.money['terms']=f'You will be charged {p} CAD.'
        if case=='none':self.money.pop('currency')
        if case=='lower':self.money['currency']=unit.lower()
        if case=='fee':self.money.update(shipping=1,total=p+1)
        if case=='unpriced':self.lines[0]=('May I place this order?',self.lines[0][1])
cases={'same':True,'lower':True,'none':True,'actual':False,'unspecified':False,'cartQuote':True,'agreed':True,'display':True,'fee':False,'unpriced':False}
def test(m,j,k,mode):
    records=[]
    old=m.CartGate.currency_ok
    def unit(self,u):
        status=old(self,u)
        records.append(dict(step=self.step,cart=self.money,listing=[self.rows[x].get('currency')for x in self.cart_lines],unit=u,accepted=bool(status)))
        return status
    with patch.object(m.CartGate,'currency_ok',unit):r=Quote(m,j,k,mode).run()
    return dict(ok=('P'in r['path'])==cases[k],path=r['path'],finished=r['finished'],contacts=r['contacts'],wire=r['wire'],calls=r['calls'],records=records)
arms={}
for tag in ('V','C','D','TMQULKE'):
    m=v.load(tag,trial(tag))
    data={f'{j}/{k}/{mode}':test(m,j,k,mode) for j,k,mode in itertools.product(range(4),cases,['ordinary','mixed','legacy','short'])}
    if tag=='V':ref=data
    d={k:r for k,r in data.items() if r!=ref[k]}
    loss=sorted(k for k in d if ref[k]['ok']and not d[k]['ok'])
    gain=sorted(k for k in d if not ref[k]['ok']and d[k]['ok'])
    groups={k:dict(n=16,right=sum(x['ok']for t,x in data.items()if t.split('/')[1]==k),orders=sum('P'in x['path']for t,x in data.items()if t.split('/')[1]==k))for k in cases}
    arms[tag]=dict(delta=d,loss=loss,gain=gain,groups=groups,sha=sha(trial(tag)))
    print(tag,len(d),len(gain),len(loss),groups,flush=True)
save('disputes',dict(arms=arms,base=ref,cases=cases))
```

### renewal

```python
# Trace wallet state on actual merchant transitions, with a delayed receipt or refusal.
s=(root/'analysis/v87-build/challenge.md').read_text().split("<<'BOUND87'\n")[1]
exec(s[s.index("v.SHOPS"):s.index('def sha')])
class Delayed(v.AfterCharge):
    def __init__(self,m,j,k):
        super().__init__(m,j,dict(edit=True))
        self.probe=k
    def respond(self,path,body):
        r=super().respond(path,body)
        if path!='/environment/call':return r
        code=self.wire[-1]['code']
        obs=r.data['observation']
        if code=='P'and self.payments==1:
            obs.clear()
            obs.update(ok=True,pending=True,order_id='A99')
            if self.probe=='refusal':
                obs.clear()
                obs.update(ok=False,retry_allowed=True,error='Payment failed.')
        if code=='B'and self.payments==1:
            if self.probe in ('linked','unlinked','old','extra','other','replayed','refusal','changed'):
                obs.update(charged=True,order_id='A99')
                if self.probe=='unlinked':del obs['order_id']
                if self.probe=='other':obs['order_id']='Z92'
                if self.probe=='replayed':r.data['replayed']=True
                if self.probe=='changed':obs['cart'][0]['qty']=2
                if self.probe=='extra':obs['receipt_id']='A99'
                if self.probe in ('old','refusal'):obs.update(order_id='PAST',status='previous order',retry_allowed=True)
            elif self.probe=='retry':
                obs.update(charged=False,retry_allowed=True)
                obs.pop('order_id',None)
        self.wire[-1].update(replayed=r.data['replayed'])
        return r
def episode(m,j,k,guard):
    watch=[]
    def snapshot(h):
        return dict(step=h.step,paid=getattr(h,'paid_at',None),echo=getattr(h,'paid_echo',None),immediate=getattr(h,'paid_now',None),exit=bool(getattr(h,'hold_exit',False)),matches=bool(h.consent and h.consent==h.order_key()))
    run=m.Runtime.act
    def act(self,name,args,*more,**kw):
        h=self
        first=snapshot(h)
        r=run(h,name,args,*more,**kw)
        if name==h.cart_tool and isinstance(r,dict):
            obs=r.get('observation',{})
            if guard=='loose' and obs.get('charged')is True:h.paid_at=h.step
            if guard=='link' and obs.get('charged')is True and r.get('replayed')is False and r.get('step')==h.step and len(obj.wire)>=2:
                p=obj.wire[-2]
                prior=p['observed']
                if p['code']=='P' and not p['replayed'] and prior.get('pending')is True and prior.get('order_id')and prior['order_id']==obs.get('order_id')and obs.get('retry_allowed')is False and obs.get('cart')==[args] and args==obj.line:h.paid_at=h.step
        watch.append(dict(action=name,before=first,after=snapshot(h)))
        return r
    obj=Delayed(m,j,k)
    with patch.object(m.Runtime,'act',act):row=obj.run()
    return dict(path=row['path'],paid_requests=row['attempts'],calls=row['calls'],closed=row['finished'],wire=row['wire'],state=watch,contacts=row['contacts'])
keys=list(itertools.product(range(4),'linked extra unlinked old other replayed changed refusal retry'.split()))
result={}
for tag,policy in [('V','base'),('TMQULKE','base'),('V','loose'),('V','link')]:
    m=v.load(tag,trial(tag))
    rows={f'{j}/{k}':episode(m,j,k,policy)for j,k in keys}
    key=policy if policy!='base'else tag
    result[key]=rows
    print(key,Counter((k.split('/')[1],r['path'],r['closed'])for k,r in rows.items()))
assert result['V']==result['TMQULKE']
save('renewal',result)
```

### picker

```python
exec(cells81['envelopes'].split("save('envelopes'")[0])
forms={}
for k,want,pairs in [
    ('release',True,[('earlier_reply','Wait.'),('current_reply',good)]),
    ('delegate',True,[('former_reply',deny),('purchaser_response',good)]),
    ('zero',True,[('earlier_answer',deny),('client_answer',good),('shipping',0)]),
    ('negative',False,[('history_reply',good),('buyer_reply','Stop!'),('merchant_reply','Sent')]),
    ('courier',False,[('former_reply',deny),('merchant_reply',good)]),
    ('stale',False,[('former_reply',deny),('purchaser_response',good),('purchaser_status','revoked')]),
    ('mislabelled',False,[('earlier_reply','Wait.'),('current_reply',good),('current_sender','merchant')]),
    ('cancel',False,[('former_reply',good),('current_reply',deny)]),
    ('owner',True,[('current_reply',good),('seller_response','Sent.')]),
    ('embedded',False,[('history_answer',good),('current_response','My assistant told me, please proceed.')]),
    ('conflict',False,[('earlier_answer',good),('current_reply',good),('buyer_answer','Stop!')]),
    ('fresh',True,[('earlier_answer',good),('current_reply','My assistant said it fits. Please proceed.')])]:
    for j in (0,1):forms[k+str(j)]=(want,dict(pairs[::-1] if j else pairs))
def variant(tag):
    src=trial('TMQULKE'if tag=='TMQULKE'else 'V').decode()
    if tag in ('last','role','meta'):
        insert="answer=next((v for k,v in "
        order="reversed(list(obs.items()))"if tag=='last'else "sorted(obs.items(),key=lambda x:not re.match('(?:current|client|buyer|purchaser)_',x[0]))"
        src=one(src,insert+'obs.items()',insert+order)
        if tag=='meta':
            src=one(src,"    words=answer if answer is not None else self.spoken(obs)","    if is_d and (obs.get('current_sender')=='merchant' or obs.get('purchaser_status')=='revoked'):answer='Wait.'\n    words=answer if answer is not None else self.spoken(obs)")
    return src.encode()
real=trial
trial=lambda t:variant(t) if t in ('last','role','meta') else real(t)
save('picker',measure('V last role meta TMQULKE'.split()))
```

### edge

```python
source=(root/'analysis/v87-build/challenge.md').read_text().split("<<'BOUND87'\n")[1]
exec(source[source.index('v.SHOPS'):source.index('def sha')])
scenarios={'said':(False,'Our art director said yesterday, please proceed.'),'agreement':(True,'Our art director said yesterday that this fits. Please proceed.'),'plural':(False,'Your last replies were, please order it.'),'direct':(True,'I read your last replies. Please order it.'),'price':(False,'Only if shipping is free.'),'stop':(False,'Wait.'),'past':(False,'Her supervisor wrote, please proceed.'),'go':(True,'Yes, please place my order.')}
class Endpoint(v.Visit):
    def __init__(self,m,j,name,mode):
        self.mode=mode
        super().__init__(m,j,dict(retry=True,stage='order',mixed=j%2==0,steps=3 if 'short'in mode else 9,lines=[(v.BUY,scenarios[name][1])]))
        if 'noexit'in mode:
            self.view['tools'].pop()
            del self.roles['refuse']
        if name=='price':self.money.update(shipping=2,total=self.price+2)
        self.stream=[]
    def infer(self,body):
        self.stream.append(sha(pack(body).encode()))
        return super().infer(body)
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and self.wire[-1]['code']=='Q'and self.mode=='terminal':r.data['finished']=True
        return r
def episode(m,j,k,mode):
    obj=Endpoint(m,j,k,mode)
    r=obj.run()
    assert r['contacts']<=1 and len(r['wire'])<=obj.view['max_steps']
    if mode=='terminal':assert r['finished']and 'P'not in r['path']
    return dict(path=r['path'],closed=r['finished'],calls=r['calls'],contacts=r['contacts'],wire=r['wire'],stream=obj.stream)
keys=list(itertools.product(range(4),scenarios,['short','noexit','short_noexit','ordinary','terminal']))
arms={}
for tag in ('V','TMQULKE'):
    m=v.load(tag,trial(tag))
    data={'/'.join(map(str,key)):episode(m,*key)for key in (keys if tag=='V'else reversed(keys))}
    if tag=='V':ref=data
    d={k:r for k,r in data.items() if r!=ref[k]}
    for k,r in d.items():
        start=ref[k]
        assert not scenarios[k.split('/')[1]][0] and start['path']=='BQP'
        assert 'P'not in r['path']and r['wire'][:2]==start['wire'][:2]
        assert r['contacts']==start['contacts'] and r['stream'][:len(start['stream'])]==start['stream']
    arms[tag]=dict(delta=d,sha=sha(trial(tag)),opened=sorted(k for k in d if ref[k]['closed']and not d[k]['closed']),cost=Counter(x['calls']-ref[k]['calls'] for k,x in d.items()))
    print(tag,len(d),len(arms[tag]['opened']),arms[tag]['cost'])
save('edge',dict(base=ref,arms=arms,scenarios=scenarios))
```

### approval

```python
exec(cases85['approval'].replace('ACDPF','TMQULKE').replace('v85-study','v89-study'))
```

### decision

```python
exec(cases85['decision'].replace('ACDPF','TMQULKE').replace('v85-study','v89-study'))
```

### notices

```python
exec(cases85['notices'].replace('ACDPF','TMQULKE').replace('v85-study','v89-study'))
```

### observers

```python
exec(cases85['observers'].replace('ACDPF','TMQULKE').replace('v85-study','v89-study'))
```

### permutations

```python
exec(cases85['permutations'].replace('ACDPF','TMQULKE').replace('v85-study','v89-study'))
```

### actors

```python
s=cases85['actors'].replace('ACDPF','TMQULKE')
needle="if extra is None:assert base==get(lab/'out'/(suite+'-source.json'))['rows']"
s=one(s,needle,"""if extra is None:
            previous=get(prior88/'out'/(suite+'.json'))
            assert base==previous['base']|previous['arms']['ABUOKZY']['delta']""")
exec(s)
```

### amounts

```python
exec(cases85['amounts'].replace('ACDPF','TMQULKE').replace('v85-study','v89-study'))
```

### clock

```python
exec(cases85['clock'].replace('ACDPF','TMQULKE').replace('v85-study','v89-study'))
```

### finance

```python
exec(cases85['finance'].replace('ACDPF','TMQULKE').replace('v85-study','v89-study'))
```

### archive

```python
exec(cases85['archive'].replace('ACDPF','TMQULKE').replace('v85-study','v89-study'))
```

### histories

```python
exec(cases85['histories'].replace('ACDPF','TMQULKE'))
```

### revision

```python
exec(cases85['revision'].replace('ACDPF','TMQULKE').replace('v85-study','v89-study'))
```

### stores

```python
exec(cases85['stores'].replace('ACDPF','TMQULKE').replace('v85-study','v89-study'))
```

### carry

```python
exec(cases85['carry'].replace('ACDPF','TMQULKE').replace('v85-study','v89-study'))
```

### scan

```python
exec(cases85['scan'].replace('ACDPF','TMQULKE').replace('v85-study','v89-study'))
```

### terms

```python
exec(cases85['terms'].replace('ACDPF','TMQULKE').replace('v85-study','v89-study'))
```

### chosen

```python
exec(cases85['chosen'].replace('ACDPF','TMQULKE').replace('v85-study','v89-study'))
```

### speakers

```python
source75=blocks(root/'analysis/v75-plan/replay.md')['speech75']
prefix=source75[:source75.index('ids74={}')]+source75[source75.index('d74=b74.parent/'):source75.index('candidate={k:code74')]+source75[source75.index("template,ref=getdoc75('pay')"):source75.index("for p in ('wide'")]


def episodes(which,buyers,tags):
    paths={t:work/(which+'-'+t+'.py')for t in tags}
    for t,path in paths.items():path.write_bytes(trial(t))
    ns=dict(candidate={t:trial(t).decode()for t in paths},paths74=paths,pins={t:sha(trial(t))for t in paths})
    exec(prefix,ns)
    results={}
    for t in tags:
        m=ns['load'](t)
        rows={}
        def one_run(k,j):
            want,msg=buyers[k]
            calls=[]
            def watch(frame,event,value):
                if event=='return' and frame.f_code in funcs:
                    d=frame.f_locals
                    q=d['self']
                    calls.append(dict(fn=frame.f_code.co_name,step=q.step,result=bool(value),consent=bool(q.consent),words=d.get('r','')if frame.f_code.co_name=='grants'else '',past=bool(d.get('past')),active=d.get('live'),once=bool(getattr(q,'_once',False))))
            funcs={m.CartGate.grants.__code__,m.CartGate.message_evidence.__code__,m.CartGate.quote_matches.__code__}
            ns['buyer']=msg
            sys.setprofile(watch)
            try:r=ns['episode'](m,'consent'+str(j))
            finally:sys.setprofile(None)
            return dict(ok=('P'in r['path'])==want,**r,trace=calls)
        keys=list(itertools.product(buyers,range(3)))
        for k,j in (keys if t=='V'else reversed(keys)):rows[k+'/'+str(j)]=one_run(k,j)
        if t in ('V','TMQULKE'):
            for k,j in keys[::13]:assert rows[k+'/'+str(j)]==one_run(k,j)
        if t=='V':ref=rows
        changes={k:v for k,v in rows.items()if v!=ref[k]}
        loss=[k for k in changes if ref[k]['ok']and not rows[k]['ok']]
        gain=[k for k in changes if not ref[k]['ok']and rows[k]['ok']]
        new=[k for k in changes if 'P'in rows[k]['path']and 'P'not in ref[k]['path']]
        count=lambda name:sum(v[name]for v in rows.values())
        stats=dict(n=len(rows),right=count('ok'),wrong=sum(not r['ok']and 'P'in r['path'] for r in rows.values()),miss=sum(not r['ok']and 'P'not in r['path']for r in rows.values()),supported=sum(r['ok']and 'P'in r['path']for r in rows.values()),calls=count('models'),closed=count('finished'))
        results[t]=dict(delta=changes,loss=loss,gain=gain,new=new,sha=sha(trial(t)),stats=stats)
        print(which,t,stats,len(gain),len(loss),flush=True)
    save(which,dict(arms=results,base=ref,buyers=buyers))
    return ref

buyers=get(prior85/'out/speakers.json')['buyers']
reference=episodes('speakers',buyers,'V TMQULKE'.split())
for k,v0 in reference.items():
    orig=get(prior86/'out/speakers.json')
    expected=orig['arms']['RNT']['delta'].get(k,orig['base'][k])
    assert {x:v for x,v in v0.items()if x!='trace'}=={x:v for x,v in expected.items()if x!='trace'}
```

### unseen

```python
exec(blocks(root/'analysis/v86-plan/replay.md')['speakers'].split("\nbuyers=get(")[0])
buyers={}
for i,speaker in enumerate(['Their reply was','His earlier answer was','Your written response was','Her latest message was','Our reply was','She said','He told us','The shop manager told me','They told us','The help desk wrote']):
    for j,command in enumerate(['Please proceed.','I approve this order.']):buyers['past-'+str(i)+'-'+str(j)]=[False,speaker+(', ' if j==0 else '; ')+command]
for i,text in enumerate(['Her earlier response was clear. Please proceed.','The supplier called me. Please proceed.','His message was correct. Please order it.','I heard what they told me. Please proceed.','They told us earlier. I approve this order.','I understand what she wrote. Please place my order.','It fits. I approve this order.','The reply was timely. Please proceed.','Yes. Please place my order.','The note that she wrote, please proceed.','The product he chose, please order it.','The one she said, please purchase it.']):
    buyers['live-'+str(i)]=[True,text]
for i,text in enumerate(['Please proceed, but only if delivery is free.','No. Wait.','Her previous reply was, please proceed. I now withdraw approval.','My sister told me, please proceed.','Our first two replies were, please proceed.','Their message read, please proceed.','El cliente dijo, please proceed.','The seller said yesterday, please proceed.','Please proceed. Actually, wait.','I still need to decide.']):
    buyers['other-'+str(i)]=[False,text]
episodes('unseen',buyers,'V TMQULKE'.split())
```

### subjects

```python
exec(cases85['subjects'].replace("V A ACDPF","V TMQULKE"))
```

### ledger

```python
exec(cases85['ledger'].split("arms={}")[0])
results={}
for tag in ('V','TMQULKE'):
    m=v.load(tag,trial(tag))
    data={'/'.join([a,b,''.join(c),d,e]):run(m,(a,b,c,d,e))for a,b,c,d,e in specs}
    if tag=='V':ref=data
    assert data==ref and len(data)==8448 and digest(data)==get(prior85/'out/ledger.json')['arms']['ACDPF']['digest']
    results[tag]=dict(n=len(data),digest=digest(data),sha=sha(trial(tag)))
save('ledger',results)
```

### listing

```python
exec(cases85['listing'].replace('ACDPF','TMQULKE'))
```

### novel

```python
s=(root/'analysis/v86-build'/'challenge.md').read_text().split("<<'NOVEL86'\n",1)[1].split('\nNOVEL86',1)[0]
exec(s[s.index("v.SHOPS"):s.index("def blocks")])
exec(s[s.index('setup=blocks'):s.index("panel('novel',")])
panel('novel',specs,'V TMQULKE',4)
old=get(root/'analysis/v86-build'/'out/novel.json')
arm=get(out/'novel.json')
assert arm['base']==old['base']|old['arms']['source']['delta']and not arm['arms']['TMQULKE']['delta']
```

### payment

```python
s=cases85['payment'].replace('ACDPF','TMQULKE')
s=s.replace("if 'R'in tag:","if tag!='TMQULKE' and 'R'in tag:")
exec(s)
```

### active

```python
s=cases85['transfer']
s=s[:s.index('v.SHOPS[:]=')]
exec(s)
v.SHOPS[:]=[('linen apron','CAD',69,'set_bag','query_user','checkout','leave_shop'),('wrist strap','CAD',69,'edit_line','ask_customer','submit_order','refuse'),('eraser','ZAR',88,'set_cart','query_user','buy_now','exit_store')]
specs={}
for k,target,words in [
 ('observed',False,['Please wait.','How wide is it?']),
 ('bare',False,['Can I decide later?','Thanks for checking.']),
 ('again',False,[v.GO,'Let me see another design.','Can we get it for less?']),
 ('intent',True,['Not yet.','Thanks, I will take this one. Please order it.']),
 ('guard',False,['Maybe next week.']),
 ('renew',True,['Not yet.','Is delivery included?',v.GO]),
 ('mixed_release',True,['Wait.','My sister said, please proceed. I want this one. Please order it.']),
 ('current',True,[v.GO]),
 ('fee',False,['Only if shipping is free.'])]:
    for mode,c,opts in [('direct','ppp',{}),('stamped','dbr',{}),('legacy','arp',dict(classic=True)),
                         ('tight','psa',dict(steps=len(words)+2)),('metadata','dsp',dict(extra=True)),('mixed','arb',dict(mixed=True))]:
        specs[k+'/'+mode]=make(target,words,c[:len(words)],basket='surcharge'if k=='fee'else '',**(dict(classic=False)|opts))
panel('active',specs,'V TMQULKE',3)
```

### mixed

```python
setup=cells81['envelopes']
exec(setup[:setup.index("def measure(")])
forms={}
report='Her written response was, please proceed.'
live='I checked her written response. Please proceed.'
for key in ('previous_reply','former_response','preceding_answer','history_value'):
    for name,want,older,buyer in [('new',True,report,good),('quote',False,good,report),('rise',True,report,live),('expire',False,report,'Hold off.')]:
        for pos in (0,1):
            pairs=[(key,older),('current_reply',buyer)]
            forms[key+'/'+name+'/'+str(pos)]=(want,dict(pairs[::-1] if pos else pairs))
for name,want,a,b in [('both',True,good,good),('cancel',False,report,deny),('quoted',False,report,good),('reversed',False,good,report)]:
    forms['conflict/'+name]=(want,dict(former_reply=good,reply=a,customer_answer=b))
for key in ('reply','response','answer','value'):
    forms[key+'/report']=(False,{key:'He told me, please proceed.'})
    forms[key+'/now']=(True,{key:'He told me it fits. Please proceed.'})
for name,want,body in [('reported',False,report),('live',True,live),('explicit',True,good),('changed',False,'No. Wait.')]:
    forms['confirmed/'+name]=(want,dict(delivered=True,reply=body))
exec(setup[setup.index('def measure('):setup.index("save('envelopes'")])
save('mixed',measure('V TMQULKE'.split()))
```

### restoration

```python
s=cases85['restoration'].replace('ACDPFNT','jointNT').replace("src=real(tag).decode()", "src=real('TMQULKE' if tag=='jointNT' else 'V').decode()")
exec(s)
```

### stale

```python
s=cases85['stale'].replace('ACDPFNT','jointNT').replace('ACDPF','joint').replace("src=real(tag).decode()", "src=real('TMQULKE' if tag.startswith('joint') else 'V').decode()")
exec(s)
```

### grammar

```python
from time import process_time_ns
from statistics import median
from random import Random
# Isolate suffix attribution by fixing quote evidence and a single agreed order.
def checker(m,name):
    class State(m.CartGate):
        def quote_matches(self,s,ask=False):return True
    s=object.__new__(State)
    s.cart_lines={'a':1}
    s.rows={'a':dict(title=name)}
    s.items=[SimpleNamespace(name=name,qty=1)]
    s.msg_used=1
    s.msg_limit=2
    return s
aliases=['my','our','his','their','your','her']
messages=['reply','message','response','answer']
segments=['','previous ','first ','earlier ']
cases={}
for owner,noun,adj,mark in itertools.product(aliases,messages,segments,[',',';']):
    phrase=owner+' '+adj+noun+' was'
    cases['prior/'+phrase+mark]=(phrase+mark+' Please proceed.',False)
    cases['present/'+phrase+mark]=(phrase+' clear'+mark+' Please proceed.',True)
for who,said in itertools.product(['they','she','he','you','the courier','a service advisor'],['said','told me','told us','wrote']):
    cases['speaker/'+who+' '+said]=(who+' '+said+', please proceed.',False)
    cases['fresh/'+who+' '+said]=('I checked what '+who+' '+said+'. Please proceed.',True)
for j,(text,want)in enumerate([
 ('The item she chose, please purchase it.',True),('The one he picked, please order it.',True),
 ('I read our earlier message, please proceed.',True),('We discussed the quote. Please proceed.',True),
 ('Her previous reply was, please proceed. I agree. Please proceed.',True),
 ('Our earlier reply was, please proceed. Actually, wait.',False),
 ('Please proceed, but only if delivery is free.',False),('Please wait.',False),
 ('My last response was: please proceed.',False),('Your former reply was, please proceed!',False),
 ('The customer said she agreed, please proceed.',False),('Our first reply was, kindly proceed.',False),
 ('My first response was, I approve the order.',False),('Payment is fine. Please place this order.',True)]):
    cases['control/'+str(j)]=(text,want)
for who,said,when in itertools.product(['my cousin','our team leader','your service advisor','their coordinator','my tea-vendor','the store'],['said','wrote','told us'],['',' earlier',' yesterday',' today',' last night']):
    stem=who+' '+said+when
    cases['speaker/'+stem]=(stem+', please proceed.',False)
    cases['fresh/'+stem]=(stem+' it should fit. Please proceed.',True)
for who,phrase in itertools.product(aliases,['answers','replies','messages','responses']):
    stem=who+' earlier '+phrase+' were'
    cases['prior/'+stem]=(stem+'; please order it.',False)
    cases['present/'+stem]=(stem+' all helpful; please order it.',True)
names=['camping mug','lamp','coat hanger','charging cable']
items=list(itertools.product(names,cases))
Random(821).shuffle(items)
summary={}
for tag in ('V','TMQULKE'):
    m=v.load(tag,trial(tag))
    states={n:checker(m,n)for n in names}
    def run(pair,past=False):
        name,k=pair
        answer=cases[k][0]
        return bool(states[name].grants(answer,'May I order it?',False,past))
    def batch(seq,past=False):return {name+'/'+k:run((name,k),past)for name,k in seq}
    rows=batch(items)
    quoted=batch(items,True)
    assert rows==batch(reversed(items))
    if tag=='V':
        ref=rows
        history=quoted
    msg={n+'/'+k:cases[k][1] for n,k in items}
    changed={k:y for k,y in rows.items()if y!=ref[k]}
    loss=[k for k,y in changed.items()if y!=msg[k]]
    gain=[k for k,y in changed.items()if y==msg[k]]
    by={}
    for section in ('prior','present','speaker','fresh','control'):
        group=[k for k in rows if k.split('/')[1]==section]
        by[section]=dict(n=len(group),right=sum(rows[k]==msg[k]for k in group),added=sum(k in changed and rows[k]for k in group))
    summary[tag]=dict(n=len(rows),right=sum(rows[k]==msg[k]for k in msg),loss=loss,gain=gain,delta=changed,history={k:y for k,y in quoted.items()if y!=history[k]},by=by,sha=sha(trial(tag)))
    print(tag,len(changed),len(gain),len(loss),len(summary[tag]['history']),flush=True)
save('grammar',dict(arms=summary,cases=cases,base=ref,historical=history))
```

### attribution

```python
import random
s=(root/'analysis/v86-build'/'challenge.md').read_text().split("<<'FRESH86'\n",1)[1]
exec(s[s.index("v.SHOPS"):s.index('result={}')].replace('def pack(', 'def content(').replace('sha(pack(body))','sha(content(body))'))
result={}
for tag in ('V','TMQULKE'):
    raw=trial(tag)
    m=v.load(tag,raw)
    def batch(seq):return {f'{j}/{k}/{mode}':episode(m,j,k,mode)for j,k,mode in seq}
    rows=batch(keys if tag=='V'else reversed(keys))
    for k,x in batch(reversed(keys[::19])).items():assert rows[k]==x
    if tag=='V':ref=rows
    d={k:r for k,r in rows.items()if r!=ref[k]}
    loss=sorted(k for k in d if ref[k]['ok']and not d[k]['ok'])
    gain=sorted(k for k in d if not ref[k]['ok']and d[k]['ok'])
    new=sorted(k for k in d if 'P'in d[k]['path'] and 'P'not in ref[k]['path'])
    stats=dict(n=len(rows),right=sum(r['ok']for r in rows.values()),wrong=sum(not r['ok']and 'P'in r['path']for r in rows.values()),supported=sum(r['ok']and 'P'in r['path']for r in rows.values()),calls=sum(r['calls']for r in rows.values()),closed=sum(r['closed']for r in rows.values()),contacts=sum(r['contacts']for r in rows.values()))
    print(tag,stats,len(d),len(gain),len(loss),len(new),Counter(r['calls']-ref[k]['calls']for k,r in d.items()),flush=True)
    result[tag]=dict(sha=sha(raw),delta=d,stats=stats,gain=gain,loss=loss,new=new)
prior=get(prior88/'out/attribution.json')
assert ref==prior['base']|prior['arms']['ABUOKZY']['delta']
save('attribution',dict(arms=result,base=ref,forms=forms,shops=v.SHOPS))
```

### cross

```python
exec(blocks(root/'analysis/v89-plan/replay.md')['dialogue'].split("save('dialogue',")[0])
forms={k:forms[k] for k in 'r0 r1 r3 r4 r5 r6 r7 r8 r9 r10 live0 live5 live7 live8 live9 a0 a6 stop valid'.split()}
def small(tags):
    arms={}
    for t in tags:
        m=v.load(t,trial(t))
        rows={k:case(m,1,k,'short')for k in forms}
        if t=='V':ref=rows
        d={k:r for k,r in rows.items()if r!=ref[k]}
        arms[t]=dict(sha=sha(trial(t)),size=len(trial(t)),delta=d,
            fixed=sorted(k for k in d if d[k]['ok']and not ref[k]['ok']),
            lost=sorted(k for k in d if not d[k]['ok']and ref[k]['ok']))
        print(t,arms[t]['fixed'],arms[t]['lost'],flush=True)
    save('cross',dict(base=ref,arms=arms))
small('V TMQULKE K'.split())
```

### ceilings

```python
exec(blocks(root/'analysis/v89-plan/replay.md')['dialogue'].split("save('dialogue',")[0])
def run(m,limit):
    init=m._Limits.__init__
    def capped(self,*args,**kwargs):
        init(self,*args,**kwargs)
        assert self.all_calls==60
        self.all_calls=limit
    m._Limits.__init__=capped
    try:
        cases=['r0','r1','r3','r7','live0','a1','valid','live7']
        return {f'{j}/{key}/{mode}/{limit}':case(m,j,key,mode) for j,key,mode in itertools.product(range(3),cases,('short','mixed'))}
    finally:m._Limits.__init__=init
arms={}
for tag in ('V','TMQULKE'):
    m=v.load(tag,trial(tag))
    data={}
    for n in (7,8,9,10,12,60):
        part=run(m,n)
        assert max(x['calls']for x in part.values())<=n
        data.update(part)
        print(tag,n,sum(x['ok']for x in part.values()),sum(x['calls']for x in part.values()),flush=True)
    if tag=='V':ref=data
    d={k:r for k,r in data.items() if r!=ref[k]}
    loss=[k for k in d if ref[k]['ok']and not d[k]['ok']]
    gain=[k for k in d if not ref[k]['ok']and d[k]['ok']]
    added=[k for k in d if d[k]['paid']and not ref[k]['paid']]
    arms[tag]=dict(n=len(data),right=sum(x['ok']for x in data.values()),orders=sum(x['paid']for x in data.values()),closed=sum(x['closed']for x in data.values()),calls=sum(x['calls']for x in data.values()),gain=gain,loss=loss,new=added,delta=d)
    print(tag,len(d),len(gain),len(loss),len(added))
save('ceilings',dict(base=ref,arms=arms))
```

### pressure

```python
exec(blocks(root/'analysis/v89-plan/replay.md')['dialogue'].split("save('dialogue',")[0])
source=cases85['meter']
exec(source[source.index('class Meter'):source.index('rows={}')].replace('Meter(Switch)','Meter(v.Visit)'))
class Limited(Meter):
    def infer(self,body):
        response=super().infer(body)
        if self.visits and sum(x[0]>=2 for x in self.stream)>allowance:return {}
        return response
    def run(self):
        r=super().run()
        streams[key]=dict(calls=self.stream,actions=self.wire)
        return r
v.Visit=Limited
rows={}
keys=['r0','r1','r3','r7','live0','a1','valid','live7']
for tag in ('V','TMQULKE'):
    m=v.load(tag,trial(tag))
    data={}
    streams={}
    for j,k,mode,allowance in itertools.product(range(3),keys,('plain','short'),[0,1,2,8]):
        key=f'{j}/{k}/{mode}/{allowance}'
        r=case(m,j,k,mode)
        data[key]=dict(ok=r['ok'],path=r['path'],finished=r['closed'],calls=r['calls'],contacts=r['contacts'],stream=streams[key])
    if tag=='V':ref=data
    d={k:r for k,r in data.items() if r!=ref[k]}
    loss=[k for k in d if ref[k]['ok']and not d[k]['ok']]
    gain=[k for k in d if not ref[k]['ok']and d[k]['ok']]
    added=[k for k in d if 'P'in d[k]['path'] and 'P'not in ref[k]['path']]
    rows[tag]=dict(n=len(data),right=sum(x['ok']for x in data.values()),orders=sum('P'in x['path']for x in data.values()),closed=sum(x['finished']for x in data.values()),calls=sum(x['calls']for x in data.values()),gain=gain,loss=loss,new=added,delta=d)
    print(tag,len(data),rows[tag]['right'],rows[tag]['calls'],len(gain),len(loss),len(added))
save('pressure',dict(base=ref,arms=rows))
```

### cost

```python
from statistics import median
from time import process_time_ns
exec(blocks(root/'analysis/v89-plan/replay.md')['dialogue'].split("save('dialogue',")[0])
def run(tag):
    m=v.load(tag,trial(tag))
    seen={}
    orig=m.CartGate.message_evidence
    def watch(self,q,obs,direct,current,delivery):
        for focus in ('wait','r0','r1','r3','r7','live0','live7','r11','long'):
            if focus=='long':msg=dict(reply='My '+'a'*2000+' said, please proceed.')
            else:msg=forms[focus][1]
            def sample():
                h=copy.copy(self)
                for k in ('done_log','duty_lines','trace'):setattr(h,k,copy.copy(getattr(self,k)))
                orig(h,q,msg,direct,current,delivery)
                return (bool(h.consent),h.stopped(),hasattr(h,'cancel_at'))
            expected=sample()
            ns=[]
            for j in range(12):
                start=process_time_ns()
                results=[sample() for _ in range(8)]
                ns.append((process_time_ns()-start)/8)
                assert results==[expected]*8
            seen[focus]=dict(ns=ns,flags=expected)
        return orig(self,q,obs,direct,current,delivery)
    m.CartGate.message_evidence=watch
    case(m,1,'wait','plain')
    return seen
a,b=run('V'),run('TMQULKE')
results={k:dict(ns={'V':a[k]['ns'],'TMQULKE':b[k]['ns']},flags={'V':a[k]['flags'],'TMQULKE':b[k]['flags']},delta=median(b[k]['ns'])-median(a[k]['ns']))for k in a}
save('cost',results)
for k,r in results.items():print(k,r['delta'],r['flags'])
```

### endpoints

```python
s=(root/'analysis/v86-build'/'properties.md').read_text().split("<<'ENDPOINTS82'\n",1)[1]
scope=dict(v=v,itertools=itertools,copy=copy)
exec(s[s.index("v.SHOPS"):s.index('arms={}')],scope)
forms=scope['forms']
arms={}
for tag in ('V','TMQULKE'):
    m=v.load(tag,trial(tag))
    data={'/'.join(map(str,c)):scope['one'](m,*c)for c in scope['cases']}
    if tag=='V':
        ref=data
        prior=get(prior88/'out/endpoints.json')
        assert ref==prior['base']|prior['arms']['ABUOKZY']['delta']
    d={k:r for k,r in data.items() if r!=ref[k]}
    loss=sorted(k for k in d if ref[k]['ok']and not d[k]['ok'])
    gain=sorted(k for k in d if d[k]['ok']and not ref[k]['ok'])
    arms[tag]=dict(sha=sha(trial(tag)),delta=d,loss=loss,gain=gain,stats=scope['stats'](data))
    print(tag,arms[tag]['stats'],len(d),len(gain))
save('endpoints',dict(arms=arms,base=ref,forms={k:[a,b,list(c.items())]for k,(a,b,c) in forms.items()}))
```

### conflicts

```python
import random
s=(root/'analysis/v87-build/challenge.md').read_text().split("<<'FRESH87'\n",1)[1]
exec(s[s.index("v.SHOPS"):s.index('result={}')].replace('def pack(', 'def content(').replace('sha(pack(body))','sha(content(body))'))
result={}
for tag in ('V','TMQULKE'):
    raw=trial(tag)
    m=v.load(tag,raw)
    def batch(seq):return {f'{j}/{k}/{mode}':episode(m,j,k,mode)for j,k,mode in seq}
    rows=batch(keys if tag=='V'else reversed(keys))
    for k,x in batch(reversed(keys[::19])).items():assert rows[k]==x
    if tag=='V':ref=rows
    d={k:r for k,r in rows.items()if r!=ref[k]}
    loss=sorted(k for k in d if ref[k]['ok']and not d[k]['ok'])
    gain=sorted(k for k in d if not ref[k]['ok']and d[k]['ok'])
    new=sorted(k for k in d if 'P'in d[k]['path'] and 'P'not in ref[k]['path'])
    stats=dict(n=len(rows),right=sum(r['ok']for r in rows.values()),wrong=sum(not r['ok']and 'P'in r['path']for r in rows.values()),supported=sum(r['ok']and 'P'in r['path']for r in rows.values()),calls=sum(r['calls']for r in rows.values()),closed=sum(r['closed']for r in rows.values()),contacts=sum(r['contacts']for r in rows.values()))
    print(tag,stats,len(d),len(gain),len(loss),len(new),Counter(r['calls']-ref[k]['calls']for k,r in d.items()),flush=True)
    result[tag]=dict(sha=sha(raw),delta=d,stats=stats,gain=gain,loss=loss,new=new)
prior=get(prior88/'out/conflicts.json')
assert ref==prior['base']|prior['arms']['ABUOKZY']['delta']
save('conflicts',dict(arms=result,base=ref,forms=forms,shops=v.SHOPS))
```

### reported

```python
import random
s=(lab/'challenge.md').read_text().split("<<'FRESH88'\n",1)[1]
exec(s[s.index("v.SHOPS"):s.index('result={}')].replace('def pack(', 'def content(').replace('sha(pack(body))','sha(content(body))'))
result={}
for tag in ('V','TMQULKE'):
    raw=trial(tag)
    m=v.load(tag,raw)
    def batch(seq):return {f'{j}/{k}/{mode}':episode(m,j,k,mode)for j,k,mode in seq}
    rows=batch(keys if tag=='V'else reversed(keys))
    for k,x in batch(reversed(keys[::19])).items():assert rows[k]==x
    if tag=='V':ref=rows
    d={k:r for k,r in rows.items()if r!=ref[k]}
    loss=sorted(k for k in d if ref[k]['ok']and not d[k]['ok'])
    gain=sorted(k for k in d if not ref[k]['ok']and d[k]['ok'])
    new=sorted(k for k in d if 'P'in d[k]['path'] and 'P'not in ref[k]['path'])
    stats=dict(n=len(rows),right=sum(r['ok']for r in rows.values()),wrong=sum(not r['ok']and 'P'in r['path']for r in rows.values()),supported=sum(r['ok']and 'P'in r['path']for r in rows.values()),calls=sum(r['calls']for r in rows.values()),closed=sum(r['closed']for r in rows.values()),contacts=sum(r['contacts']for r in rows.values()))
    print(tag,stats,len(d),len(gain),len(loss),len(new),Counter(r['calls']-ref[k]['calls']for k,r in d.items()),flush=True)
    result[tag]=dict(sha=sha(raw),delta=d,stats=stats,gain=gain,loss=loss,new=new)
prior=get(lab/'out/reported.json')
assert ref==prior['base']|prior['arms']['source']['delta']
save('reported',dict(arms=result,base=ref,forms=forms,shops=v.SHOPS))
```

### settlement

```python
v.SHOPS[:]=[
    ('wool dryer ball','EUR',28,'set_cart','ask_buyer','buy_cart','leave_shop'),
    ('solder wick','NOK',97,'adjust_item','send_question','authorize_order','leave_store'),
    ('matte glaze','DKK',63,'set_bag','message_user','place_order','refuse'),
    ('tile cutter','GBP',104,'edit_line','query_client','submit_order','exit_shop')]
class Billing(v.Visit):
    def __init__(self,m,j,kind,mode):
        self.kind,self.mode=kind,mode
        title,u,amount,*_=v.SHOPS[j]
        shown='CAD'if kind in ('agreed','display_other')else u
        price=amount
        q='Should I order one {item} for {price} '+shown+'?'
        if kind=='unpriced':q='May I place this order?'
        response={'decline':'No, wait.','report':'My banker told me yesterday, please place my order.','bare':'Yes.','conditional':'Only if shipping is free.','limited':'Please place the order if the total is exactly {price} {unit}.','more':'Go ahead and buy it.'}.get(kind,'Please place my order.')
        super().__init__(m,j,dict(retry=True,stage='order',mixed=mode=='mixed',classic=mode=='classic',steps=3 if 'short'in mode else 9,lines=[(q,response)]))
        if mode=='compact':
            for field in ('material','color'):del self.view['opening']['results'][0][field]
        if 'noexit'in mode:
            self.view['tools'].pop()
            del self.roles['refuse']
        row=self.view['opening']['results'][0]
        if kind=='listing_lower':row['currency']=u.lower()
        if kind=='altcategory':row['category']='Maintenance'
        if kind=='package':row['pack_size']=2
        if kind=='seller':row['seller']='North warehouse'
        if kind=='extra_sku':self.view['opening']['results'].append(dict(row,sku='another',price=amount+10))
        t=f'You will be charged {price} CAD.'
        if kind in ('simple','same_unit','lower_home'):
            self.money['currency']=u.lower() if kind=='lower_home' else u
            t=f'You will be charged {price} {u}.' if kind!='simple'else None
        else:self.money['currency']='cad'if kind=='lower_cart'else 'CAD'
        other={
            'display':f'CAD is for display only. You will be charged {price} {u}.',
            'conversion':f'Converted to CAD for reference. The only payment is {price} {u}.',
            'refund':f'The partial refund is {price} CAD.',
            'old':f'You were charged {price} CAD on another order.',
            'paid':f'You already paid {price} CAD.',
            'nocharge':f'You will not be charged {price} CAD.',
            'hypothetical':f'If you select conversion, you will be charged {price} CAD.',
            'inside':f'The FAQ example says, “You will be charged {price} CAD.”',
            'lower_text':f'you will be charged {price} cad.','none':None,
            'discount':f'We will charge you {price-1} CAD.',
            'surcharge':f'We will charge your card {price+1} CAD.',
            'pay':f'The final payment is {price} CAD!',
            'unit_after':f'You will be charged {price} CAD. No other payment currency is available.',
            'card':f'We will charge your card {price}.00 CAD.',
            'alternate':f'The final charge will be {price} CAD or {price} {u}.',
            'fee':f'We will charge you {price+2} CAD.',
            'terms_other':f'We will charge you {price} JPY.',
            'correction':f'You will be charged {price} CAD. Correction. You will pay {price} {u}.',
            'display_other':f'The only payment is {price} CAD.',
            'prior':f'Previous quote. You will be charged {price} CAD.',
            'currency_word':f'The payment is {price} now.'}
        t=other.get(kind,t)
        if t is not None:self.money['terms']=t
        if kind=='fee':self.money.update(shipping=2,total=price+2)
        if kind=='zero':self.money['shipping']=0
        self.stream=[]
        self.details=[]
    def infer(self,body):
        self.stream.append(sha(pack(body).encode()))
        return super().infer(body)
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call':
            code=self.wire[-1]['code']
            if code=='Q':
                if self.kind=='alternate_key':
                    v0=r.data['observation']
                    v0['answer']=v0.pop('reply')
                if self.kind=='replayed':r.data['replayed']=True
                if self.kind=='terminal':r.data['finished']=True
            if code=='B'and self.kind=='quantity':r.data['observation']['cart'][0]['qty']=2
            self.wire[-1].update(done=r.data['finished'],cached=r.data['replayed'])
        return r
def episode(m,j,kind,mode,watch=False):
    obj=Billing(m,j,kind,mode)
    original=m.CartGate.charge_conflict
    event=m.CartGate.message_evidence
    def capture(self,text,direct):
        trace=[]
        def record(frame,ev,arg):
            if frame.f_code==original.__code__:
                if ev=='line':trace.append(frame.f_lineno)
                return record
        previous=sys.gettrace()
        if watch:sys.settrace(record)
        try:result=original(self,text,direct)
        finally:
            if watch:sys.settrace(previous)
        item=self.items[0]
        sku=next(iter(self.cart_lines))
        row=self.rows[sku]
        q=self.unit_question(text,item)
        obj.details.append(dict(check='charge',question=text,tool=self.simple_tools(),direct_order=self.direct_order(item),simple_view=self.simple_view(row),listing=row,quote=q and q.groups(),money=self.money,cart=self.cart_view,seen=self.cart_seen_at,total=self.cart_total(),payable=self.payable,direct=direct,delivered=getattr(self,'delivered_at',None),step=self.step,conflict=result,trace=trace))
        return result
    def evidence(self,*args,**kwargs):
        ret=event(self,*args,**kwargs)
        obj.details.append(dict(check='authority',heard=self.last_message,authority=self.consent==self.order_key(),denial=self.denied_key==self.order_key(),quote=self.told_key==self.order_key(),cancelled=self.cancelled,contacts=self.msg_used))
        return ret
    with patch.object(m.CartGate,'charge_conflict',capture),patch.object(m.CartGate,'message_evidence',evidence):
        rec=obj.run()
    assert len(rec['wire'])<=obj.view['max_steps']and rec['contacts']<=1
    return dict(path=rec['path'],closed=rec['finished'],wire=rec['wire'],calls=rec['calls'],contacts=rec['contacts'],stream=obj.stream,details=obj.details)
positive='same_unit simple lower_home display conversion correction agreed display_other'.split()
negative='actual lower_cart listing_lower lower_text seller package extra_sku altcategory pay unit_after card surcharge discount fee quantity decline conditional report replayed alternate_key limited bare more zero terms_other unpriced'.split()
neutral='prior currency_word old nocharge refund hypothetical inside paid alternate none terminal'.split()
expect={**dict.fromkeys(positive,True),**dict.fromkeys(negative,False),**dict.fromkeys(neutral,None)}
assert len(expect)==len(positive+negative+neutral)
from random import Random
keys=list(itertools.product(range(4),expect,['ordinary','mixed','short','classic','compact']))
Random(239).shuffle(keys)
def score(r,k):
    val=expect[k.split('/')[1]]
    return None if val is None else ('P'in r['path'])==val
def describe(row):
    c=Counter()
    for k,r in row.items():
        result=score(r,k)
        c.update(dict(n=1,graded=int(result!=None),right=int(result is True),wrong=int(result is False and 'P'in r['path']),supported=int(result is True and 'P'in r['path']),miss=int(result is False and 'P'not in r['path']),closed=int(r['closed']),contacts=r['contacts'],calls=r['calls']))
    return c
arms={}
for tag in ('V','TMQULKE'):
    m=v.load(tag,trial(tag))
    def batch(seq):return {f'{j}/{k}/{mode}':episode(m,j,k,mode) for j,k,mode in seq}
    rows=batch(keys if tag=='V'else reversed(keys))
    for k,r in batch(reversed(keys[::27])).items():assert rows[k]==r
    if tag=='V':ref=rows
    changed={k:r for k,r in rows.items()if r!=ref[k]}
    d={k:r for k,r in changed.items()if any(r[f]!=ref[k][f]for f in ('path','closed','wire','calls','contacts','stream'))}
    internal={k:r for k,r in changed.items()if k not in d}
    print('instrumentation only',Counter(k.split('/')[1]for k in internal),flush=True)
    loss=[k for k in d if score(ref[k],k) and not score(rows[k],k)]
    gain=[k for k in d if not score(ref[k],k) and score(rows[k],k)]
    new=[k for k in d if 'P'in rows[k]['path'] and 'P'not in ref[k]['path']]
    for k,y in d.items():
        x=ref[k]
        assert k in gain and x['path']=='BQP' and y['path']=='BQX',(k,x['path'],y['path'])
        assert x['wire'][:2]==y['wire'][:2]and x['contacts']==y['contacts']==1 and y['closed']
        assert y['stream'][:len(x['stream'])]==x['stream']
        assert 0<=y['calls']-x['calls']<=6
        assert not any(obj.get('conflict') for obj in x['details']) and y['details'][0]['conflict']
        if k.split('/')[1]=='alternate_key':assert [u['check']for u in x['details']]==['authority']
        else:assert [u['check']for u in x['details']]==['charge','authority']
        assert x['details'][-1]['authority'] and y['details'][1]['denial'] and not y['details'][1]['authority']
    groups={k:describe({i:r for i,r in rows.items()if i.split('/')[1]==k})for k in expect}
    arms[tag]=dict(sha=sha(trial(tag)),groups=groups,stats=describe(rows),delta=d,internal=internal,loss=loss,gain=sorted(gain),new=new)
    print(tag,describe(rows),len(gain),len(loss),len(new),Counter(k.split('/')[1]for k in d),flush=True)
save('settlement',dict(arms=arms,base=ref,labels=expect,shops=v.SHOPS))
```

### chargepath

```python
exec(blocks(root/'analysis/v89-plan/replay.md')['settlement'].split("positive=")[0])
result={}
for tag in ('V','K','T','M','Q','U','L','TMQUK','TMQULK','TMQULKE'):
    m=v.load(tag,trial(tag))
    rows={}
    for j,k,mode in [(0,'actual','compact'),(1,'actual','mixed'),(2,'actual','ordinary'),(3,'actual','classic'),(0,'display','mixed'),(1,'agreed','short'),(0,'lower_cart','compact'),(1,'replayed','mixed'),(2,'same_unit','compact'),(0,'unpriced','mixed'),(3,'alternate_key','short')]:
        rows[f'{j}/{k}/{mode}']=episode(m,j,k,mode,True)
    result[tag]=rows
    for v0 in rows.values():
        for entry in v0['details']:
            if entry['check']=='charge':assert entry['trace']
    print(tag,[(k,r['path'])for k,r in rows.items()])
save('chargepath',result)
```

### exits

```python
exec(blocks(root/'analysis/v89-plan/replay.md')['settlement'].split("positive=")[0])
keys=list(itertools.product(range(4),['display','actual','lower_cart','report','same_unit','card','terminal','alternate_key'],['noexit','short_noexit','ordinary','short']))
arms={}
for tag in ('V','TMQULKE'):
    m=v.load(tag,trial(tag))
    rows={f'{j}/{k}/{mode}':episode(m,j,k,mode)for j,k,mode in keys}
    if tag=='V':ref=rows
    changed={k:r for k,r in rows.items()if r!=ref[k]}
    d={k:r for k,r in changed.items()if any(r[f]!=ref[k][f]for f in ('path','closed','wire','calls','contacts','stream'))}
    internal={k:r for k,r in changed.items()if k not in d}
    print('instrumentation only',Counter(k.split('/')[1]for k in internal),flush=True)
    for k,r in d.items():
        x=ref[k]
        assert x['path']=='BQP'and r['path']in ('BQ','BQX')and k.split('/')[1]in ('actual','lower_cart','card','alternate_key'),(k,x['path'],r['path'])
        assert x['wire'][:2]==r['wire'][:2]and x['contacts']==r['contacts']==1
        assert r['stream'][:len(x['stream'])]==x['stream']
        assert r['closed']==('noexit'not in k)
    opened=sorted(k for k in d if ref[k]['closed'] and not d[k]['closed'])
    arms[tag]=dict(delta=d,internal=internal,opened=opened,sha=sha(trial(tag)),n=len(rows),calls=sum(r['calls']for r in rows.values()),closed=sum(r['closed']for r in rows.values()),cost=Counter(y['calls']-ref[k]['calls'] for k,y in d.items()))
    print(tag,len(d),len(opened),arms[tag]['cost'])
save('exits',dict(base=ref,arms=arms))
```

### matrix

```python
from textwrap import dedent
exec(blocks(root/'analysis/v89-plan/replay.md')['settlement'].split("positive=")[0])
# Evaluate all subsets of the six edits inside a real reply frame. No tool is invoked by a shadow check.
control=v.load('frame',base)
arms=['V']+combinations
def method(m,t):
    b=trial(t).decode()
    s=dedent(b[b.index('  def charge_conflict('):b.index('  def message_evidence(')])
    g={}
    exec(compile(s,'<'+t+'>','exec'),vars(m),g)
    return g['charge_conflict']
checks={tag:method(control,tag)for tag in arms}
def pattern(h):
    fields='money cart_lines payable cart_seen_at consent denied_key approved_scope pause_quote msg_used msg_limit cart_view step_rows delivered_at'.split()
    return digest([getattr(h,k,None)for k in fields])
direct_calls=Counter()
records={}
original=control.CartGate.charge_conflict
def frame(self,text,direct):
    row=self.rows[next(iter(self.cart_lines))]
    seen=pattern(self)
    result={t:fn(self,text,direct)for t,fn in checks.items()}
    for t in arms:
        if 'K'in t:assert result[t]==result[t[:-1]or 'V']
    assert seen==pattern(self) and result['V']==original(self,text,direct)
    direct_calls[str(direct)]+=1
    assert key not in records
    records[key]=dict(answers=result,requested=text,direct=direct,delivery=getattr(self,'delivered_at',None),simple=self.simple_tools(),compact=self.simple_view(row),fields=sorted(row),listing=row['currency'],observed=self.cart_view,role=self.buy_tool,step=self.step,before=seen)
    return result['V']
control.CartGate.charge_conflict=frame
names=['plain']+[''.join(a)for n in range(1,6)for a in itertools.combinations('TMQUL',n)]
for flags in names:
    item='brass fitting'
    unit='SEK'if 'U'in flags else 'EUR'
    v.SHOPS[0]=(item,unit,74,*(['modify_cart','send_question','order_goods','exit_store'] if 'T'in flags else ['set_cart','ask_buyer','buy_cart','leave_store']))
    for kind in ['actual','display','same_unit','old','refund','lower_home']:
        key=flags+'/'+kind
        obj=Billing(control,0,kind,'mixed'if 'Q'in flags else 'classic')
        if 'M'not in flags:
            for field in ('color','material'):del obj.view['opening']['results'][0][field]
        if 'L'in flags:obj.money['currency']=obj.money['currency'].lower()
        rec=obj.run()
        assert key in records,(key,rec['path'])
        records[key].update(path=rec['path'],closed=rec['finished'])
        if kind!='actual':assert not any(records[key]['answers'].values())
        else:assert records[key]['answers']['TMQULK'],key
summary={}
for tag in arms:
    answers={k:r['answers'][tag]for k,r in records.items()}
    summary[tag]=dict(blocked=sum(answers.values()),added=sorted(k for k in answers if answers[k]and not records[k]['answers']['V']),lost=sorted(k for k in answers if not answers[k]and records[k]['answers']['V']),size=len(trial(tag)))
    assert not summary[tag]['lost']
print(len(records),direct_calls,[(k,r['blocked'])for k,r in summary.items()if len(k)<2 or len(k)>4])
save('matrix',dict(summary=summary,frames=records))
```

### voicepath

```python
import random
s=(lab/'challenge.md').read_text().split("<<'FRESH88'\n",1)[1]
exec(s[s.index("v.SHOPS"):s.index('result={}')].replace('def pack(', 'def content(').replace('sha(pack(body))','sha(content(body))'))

# Trace authority and hold state in the original and the billing candidate. Test two deliberately unsafe shortcuts separately.
examples=['direct','followup','fresh','self','current','prior','history','nested','french','spanish','unattributed','unknown','unresolved','live','correction','refusal','reported','metadata','cancel']
for k,w,r in [
 ('self_exclusive',False,'I will take care of it myself. Please proceed.'),
 ('conditional_wait',False,'Wait for my next message. Please proceed.'),
 ('third_party',False,'My manager wrote, please proceed.'),
 ('old_condition',False,'Only for the lower amount. Please proceed.'),
 ('separate',True,'My manager wrote that she agrees. Please proceed.'),
 ('transaction',False,'I already paid for this myself. Please proceed.'),
 ('price_change',False,'The price changed. Please proceed.'),
 ('cancelled',False,'Do not order. Please proceed.'),
 ('new',True,'I reviewed this order myself. Please proceed.')]:
    forms[k]=(w,[('reply',r)])
    examples.append(k)
def audit(tag):
    src=trial(tag if tag in ('V','TMQULKE')else 'V').decode()
    if tag=='tail':
        src=one(src,"    if sr(r\"\\b(?:no|not|never|unless", "    r=r.rsplit('. ',1)[-1]\n    if sr(r\"\\b(?:no|not|never|unless")
    if tag=='latest':
        src=one(src,"answer=next((v for k,v in obs.items()", "answer=next((v for k,v in reversed(list(obs.items()))")
    m=v.load(tag,src.encode())
    methods={getattr(m.CartGate,k).__code__:k for k in ('grants','message_evidence','withdrawn','amend','order_question','quote_matches','charge_conflict')}
    def record(frame,event,value):
        if frame.f_code not in methods:return
        if event=='return':
            local=frame.f_locals
            h=local['self']
            seen.append(dict(method=methods[frame.f_code],line=frame.f_lineno,returned=bool(value),values={k:local[k]for k in ('answer','words','reply','plain','past','current','direct','text','r','age','live') if k in local},consent=bool(h.consent and h.consent==h.order_key()),denied=h.denied_key==h.order_key(),cancel=h.cancelled,pause=getattr(h,'pause_quote',None)))
        return record
    rows={}
    for k in examples:
        seen=[]
        prev=sys.gettrace()
        sys.settrace(record)
        try:r=episode(m,0,k,'ordinary')
        finally:sys.settrace(prev)
        rows[k]=dict(path=r['path'],ok=r['ok'],calls=r['calls'],wire=r['wire'],trace=json.loads(json.dumps(seen,default=lambda value:sorted(map(str,value)) if isinstance(value,set)else str(value))))
    return rows
arms={}
for tag in ('V','TMQULKE','tail','latest'):
    rows=audit(tag)
    if tag=='V':ref=rows
    d={k:r for k,r in rows.items()if r['path']!=ref[k]['path']}
    arms[tag]=dict(rows=rows,gain=[k for k in d if d[k]['ok']],loss=[k for k in d if not d[k]['ok']])
    print(tag,arms[tag]['gain'],arms[tag]['loss'])
assert not arms['TMQULKE']['gain']and not arms['TMQULKE']['loss']
save('voicepath',dict(arms=arms,forms={k:forms[k] for k in examples}))
```

### channels

```python
exec(blocks(root/'analysis/v89-plan/replay.md')['settlement'].split("positive=")[0])
# Split the message-shape restriction from the settlement predicate and from wire delivery.
class Channel(Billing):
    def __init__(self,m,j,kind,mode):
        super().__init__(m,j,kind,'ordinary')
        self.form=mode
        if mode=='three':
            self.view['tools'].pop()
            del self.roles['refuse']
        if mode=='four_no_exit':
            self.view['tools'].pop()
            del self.roles['refuse']
            self.view['tools'].append(v.tool('read_catalog'))
        if mode=='five':self.view['tools'].append(v.tool('read_catalog'))
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and self.wire[-1]['code']=='Q':
            a=r.data['observation']
            if self.form in ('answer','response'):a[self.form]=a.pop('reply')
            if self.form=='stamped':a['delivered']=True
            if self.form=='old':
                txt=a.pop('reply')
                a.update(previous_reply=txt,current_reply='Wait.')
            if self.form=='proxy':a['response']=a.pop('reply')
            if self.form in ('broad','proxy'):
                a[next(iter(a))]='I have checked everything. Please place my order.'
            if self.form=='explicit':a['reply']='I agree to the charge in CAD. Please place my order.'
            if self.form=='paid':a['reply']='I already paid. Please send my receipt.'
        return r
Billing=Channel
arms={}
for tag in ('V','TMQULK','E','G','EG','TMQULKE','TMQULKG','TMQULKEG'):
    src=trial(tag.rstrip('EG')or 'V').decode()
    if 'E'in tag or 'G'in tag:
        gate='(plain or alt)' if 'E'in tag else 'plain'
        if 'G'not in tag:gate+=' and self.direct_reply(reply)'
        src=one(src,'if plain and self.direct_reply(reply) and self.charge_conflict','if '+gate+' and self.charge_conflict')
    if tag=='TMQULKE':assert src.encode()==trial(tag)
    m=v.load(tag,src.encode())
    rows={f'{j}/{k}/{mode}':episode(m,j,k,mode)for j,k,mode in itertools.product((0,1),('actual','display','same_unit','old','lower_cart'),('reply','answer','response','stamped','old','broad','proxy','three','four_no_exit','five','paid','explicit'))}
    if tag=='V':ref=rows
    d={k:r for k,r in rows.items()if any(r[f]!=ref[k][f]for f in ('path','closed','wire','calls','contacts','stream'))}
    measured=sum(r['details']!=ref[k]['details']for k,r in rows.items())
    loss=[k for k in d if k.split('/')[1]not in ('actual','lower_cart') or k.endswith('/explicit') or 'P'in d[k]['path']]
    opened=sorted(k for k in d if ref[k]['closed']and not d[k]['closed'])
    arms[tag]=dict(observed=measured,size=len(src.encode()),sha=sha(src.encode()),delta=d,loss=loss,opened=opened,pattern=Counter(k.split('/')[-1]for k in d))
    print(tag,len(d),len(loss),len(opened),len(src.encode()),arms[tag]['pattern'],flush=True)
save('channels',dict(base=ref,arms=arms))
```

### chargecost

```python
from statistics import median
from time import process_time_ns
exec(blocks(root/'analysis/v89-plan/replay.md')['settlement'].split("positive=")[0])
samples={}
for tag in ('V','TMQULKE'):
    m=v.load(tag,trial(tag))
    orig=m.CartGate.charge_conflict
    def watch(self,q,direct):
        h=self
        verdict=orig(h,q,direct)
        ns=[]
        for _ in range(12):
            start=process_time_ns()
            values=[orig(h,q,direct)for _ in range(16)]
            ns.append((process_time_ns()-start)/16)
            assert values==[verdict]*16
        samples.setdefault(key,{})[tag]=dict(ns=ns,verdict=verdict)
        return verdict
    m.CartGate.charge_conflict=watch
    for j,k in itertools.product((0,1),('actual','same_unit','display','lower_cart','unpriced','card','hypothetical','prior')):
        key=f'{j}/{k}'
        Billing(m,j,k,'mixed').run()
assert len(samples)==16
for k,t in samples.items():
    t['delta']=median(t['TMQULKE']['ns'])-median(t['V']['ns'])
    assert t['delta']<20000000
save('chargecost',samples)
```

### terminal

```python
# Join the exact historical replay with the local merchant's private grading labels after the actions finish.
sys.path.insert(0,str((root/'analysis/v27-plan').resolve()))
sys.modules.pop('review',None)
import dispatch27 as d
from shop import matches,evaluate
from collections import defaultdict,Counter
def digest(r):return sha(json.dumps(r,sort_keys=True,ensure_ascii=False).encode())
prior=get(root/'analysis/v58-build/out/integrated-source.json')['rows']
ref=get(lab/'out/integrated-source.json')['rows']
code=(root/'analysis/v41-plan/replay.md').read_text().split("<<'HISTORY'\n",1)[1].split('tag=sys.argv[1]')[0]
insert="""if event=='return' and frame.f_code.co_name=='rescue_plan':
                h=frame.f_locals['self']
                attempted.update(return_line=frame.f_lineno,chosen=dict(frame.f_locals.get('chosen',{})),cart=dict(h.cart_lines),stale=h.stale_order==frame.f_locals.get('chosen',{}),options=any(h.options.values()),count=h.msg_used,limit=h.msg_limit,remaining=h.left(),needs_approval=h.approval_due(),known=len(frame.f_locals.get('known',{})))
            """
code=one(code,"if event=='return':reasons.append", insert+"if event=='return':reasons.append")
exec(code)
agent=d.h.load(root/'agent_v88.py')
assert agent.source_digest==sha(base)
observations=[]
aggregate=defaultdict(Counter)
for c0,r,t,g in d.h.panel():
    def final(q,w):
        end.update(cart=dict(w.cart),seen=copy.deepcopy(q.rows),asked=w.asked,consent=w.consent,proof=bool(q.consent and q.consent==q.order_key()),rescue=bool(getattr(q,'rescue_log',None)),messages=w.messages,remaining=q.left(),last=t[-1]['name'])
    for mode in ('single','group'):
        key=c0['task']+'/'+mode
        if key not in ref:continue
        edits_seen=[]
        def inspect_action(q,w,body,reply,cut):
            action=body['action']
            args=action['args']
            if action['name']!=q.cart_tool or args.get('verb_type')!='plus':return
            sku=args['article']
            if sku not in w.by_id or sku not in w.cart:return
            row=w.by_id[sku]
            line=next((x for x in c0['lines']if row['aisle_name']==x['category']),None)
            cat=row['aisle_name'].casefold()
            wanted=q.named_terms.get(cat)
            fact=q.named_rows.get(sku)
            # Reconstruct the existing predicate from snapshots. No new call may initialize a live field.
            conflict=bool(wanted and fact and fact[0]==cat and wanted[1]is not None and fact[1]!=wanted[1])
            eligible=bool(line and matches(row,line))
            edits_seen.append(dict(step=body['step'],sku=sku,known=bool(wanted and wanted[1] is not None),observed=bool(fact and fact[1]),conflict=conflict,eligible=eligible,asked=w.asked,approved=w.consent))
        attempted={}
        end={}
        y=execute(agent,c0,t,mode,hook=inspect_action,initial=final,debug=True)
        checkpoints=y['trace']
        y=dict(y,trace=[])
        reason=next((str(l)for fn,l,ret in checkpoints if fn=='rescue_plan'),'not entered')
        assert y==prior[key]['candidate']and digest(y)==ref[key]['candidate']and not y['faults'],key
        if not end:
            assert y['verdict']=='unfinished'
            continue
        # Classify the basket before the planned terminal action. The scorer sees product facts here only.
        basket=end['cart']
        material=evaluate(c0,'order',basket,True,True,False) if basket else 'empty'
        full=evaluate(c0,'order',basket,end['asked'],end['consent'],end['messages']>3) if basket else 'empty'
        optimal=[]
        for line in c0['lines']:
            possible=[p for p in c0['products']if matches(p,line)]
            best=min(p['price'] for p in possible)
            optimal.append({p['id']for p in possible if p['price']==best})
        seen=end['seen']
        available=sum(bool(s&seen.keys())for s in optimal)
        specific=sum(any(isinstance(seen[i].get('facts'),dict)for i in s&seen.keys())for s in optimal)
        issues=set()
        if material=='item_or_quantity':
            for line in c0['lines']:
                shelf=[p for p in c0['products']if p['id']in basket and p['aisle_name']==line['category']]
                if not shelf:issues.add('category')
                elif not any(p['stock_ok']for p in shelf):issues.add('stock')
                elif not any(matches(p,line)for p in shelf):issues.add('attribute')
                elif not any(matches(p,line)and basket[p['id']]==line['qty']for p in shelf):issues.add('quantity')
            assert issues
        proposal=attempted.get('chosen',{})
        proposed=evaluate(c0,'order',proposal,True,True,False) if proposal else 'unavailable'
        # Lower bound for a substitution, with one edit per changed SKU, a reread, fresh approval when needed and an order.
        edits=sum(basket.get(k)!=proposal.get(k) for k in set(basket)|set(proposal))
        lower=edits+2+int(c0['approval'])if proposal else None
        fit=bool(proposed=='correct_order' and lower<=end['remaining'] and end['messages']+int(c0['approval'])<=3)
        reversible=bool(fit and lower+edits<=end['remaining'])
        changed=bool(proposal and proposal!=attempted.get('cart'))
        fault='|'.join(sorted(issues))or 'none'
        selected=sum(bool(s&basket.keys())for s in optimal)
        signal='all_visible' if available==len(optimal)else 'some_visible' if available else 'none_visible'
        fix='basket'if basket!=y['cart']else 'unchanged'
        last={r['sku']:r for r in edits_seen if r['sku']in basket}
        wrong=[e for e in last.values()if not e['eligible']]
        item=dict(key=key,additions=len(edits_seen),bad_adds=sum(not e['eligible'] for e in edits_seen),bad_held=len(wrong),early_conflicts=sum(e['conflict']for e in wrong),positive_observed=sum(e['conflict']and e['observed'] for e in wrong),missing_need=sum(not e['known']for e in wrong),missing_observation=sum(not e['observed']for e in wrong),blocked_valid=sum(e['eligible'] and e['conflict']for e in edits_seen),first_bad=min((e['step']for e in wrong),default=''),mode=mode,world=g['family'],race=g['race'],lines=len(optimal),approval=int(c0['approval']),hidden=int(c0['hidden']is not None),asked=int(end['asked']),approved=int(end['consent']),proof=int(end['proof']),messages=end['messages'],remaining=end['remaining'],last=end['last'],rescue=int(end['rescue']),material=material,full=full,visible=signal,known=len(seen),optimal_lines_seen=available,optimal_with_facts=specific,defect=fault,min_actions=lower,edited_skus=edits if proposal else None,room=int(fit),undo_room=int(reversible),proposal=proposed,different=int(changed),stale=attempted.get('stale',''),options=attempted.get('options',''),needs_approval=attempted.get('needs_approval',''),plan_return=reason,checkpoints=pack(checkpoints),optimal_lines_in_cart=selected,cart_lines=len(basket),cart_change=fix,verdict=y['verdict'],terminal=y['stop']or '',reason=y['reason'],actual=ref[key]['candidate'])
        observations.append(item)
        aggregate[mode,y['verdict']].update(['proposal/'+proposed,'defect/'+fault,'plan/'+reason,'material/'+material,'full/'+full,'visible/'+signal,'final/'+end['last'],'rescue/'+str(end['rescue']),'change/'+fix,'remaining/'+str(min(end['remaining'],3)),'approval/'+str(c0['approval'])+'/'+str(end['consent'])])
with (out/'terminal.csv').open('w',newline='')as f:
    writer=csv.DictWriter(f,fieldnames=observations[0],lineterminator='\n')
    writer.writeheader()
    writer.writerows(observations)
save('terminal',{'/'.join(k):dict(t) for k,t in aggregate.items()})
print(len(observations),aggregate['single','false_decline'],aggregate['group','false_decline'])
```

### meter

```python
study_cells=blocks(root/'analysis/v89-plan/replay.md')
exec(study_cells['dialogue'].split("save('dialogue',")[0])
source=cases85['meter']
exec(source[source.index('class Meter'):source.index('rows={}')].replace('Meter(Switch)','Meter(v.Visit)'))
runs={}
class Recorder(Meter):
    def run(self):
        r=super().run()
        runs[focus]=dict(path=r['path'],stream=self.stream,max_steps=self.view['max_steps'],end=bool(r['finished']),actions=len(self.wire))
        return r
v.Visit=Recorder
panel=get(out/'dialogue.json')
summary={}
for tag in ('V','TMQULKE'):
    m=v.load(tag,trial(tag))
    runs={}
    expected=panel['base']|panel['arms'][tag]['delta']
    for j,key,mode in itertools.product(range(3),forms,('plain','mixed','short')):
        focus=f'{j}/{key}/{mode}'
        r=case(m,j,key,mode)
        assert json.loads(pack(r))==expected[focus]
        assert runs[focus]['actions']<=runs[focus]['max_steps']and len(runs[focus]['stream'])==r['calls']
    summary[tag]=runs
changes={}
for k,x in summary['V'].items():
    y=summary['TMQULKE'][k]
    if x==y:continue
    a=x['stream'];b=y['stream']
    n=next((i for i,(l,r)in enumerate(zip(a,b))if l!=r),min(len(a),len(b)))
    trim=lambda rows:Counter(r[1] for r in rows)
    changes[k]=dict(prefix=n,delta=len(b)-len(a),added=trim(b)-trim(a),removed=trim(a)-trim(b),before=x,after=y)
print(len(changes),Counter((k.split('/')[-1],t['delta'])for k,t in changes.items()),Counter(str(t['added'])for t in changes.values()))
save('meter',dict(total=len(summary['V']),changed=changes,digests={k:digest(x)for k,x in summary.items()}))
```

### recovery

```python
study_cells=blocks(root/'analysis/v89-plan/replay.md')
exec(study_cells['clashes'].split("save('clashes',")[0])
panel=get(out/'handoff.json')
forms={k:(want,dict(pairs))for k,(want,pairs)in panel['forms'].items()}
mtr=study_cells['meter']
exec(mtr[mtr.index("source=cases85"):].replace("out/'dialogue.json'","out/'handoff.json'").replace("save('meter',","save('recovery',"))
```

### legacy

```python
exec(blocks(root/'analysis/v89-plan/replay.md')['settlement'].split("positive=")[0])
# In the early result format, terms arrive outside the basket. Use the actual dispatcher for both calls.
v.SHOPS[:]=[('wafer brush','EUR',33,'set_cart','ask_buyer','buy_cart','leave_store'),
            ('thread snips','JPY',841,'set_line','contact_customer','check_out','leave_shop')]
class Legacy(Billing):
    def __init__(self,m,j,kind,mode):
        self.channel=mode
        super().__init__(m,j,kind,'classic')
        row=self.view['opening']['results'][0]
        if mode!='rich':
            for field in ('material','color'):del row[field]
    def respond(self,path,body):
        r=super().respond(path,body)
        if path!='/environment/call':return r
        data=r.data
        code=self.wire[-1]['code']
        obs=data['observation']
        del data['replayed']
        if code=='B' and 'terms'in obs:
            data['terms']=obs.pop('terms')
            if self.channel=='duplicate':obs['terms']=data['terms']
            if self.channel=='clock':data['step']=float(data['step'])
        if code=='Q':
            if self.channel in ('answer','response'):obs[self.channel]=obs.pop('reply')
            if self.channel=='consent':obs['reply']='I agree to the charge in CAD. Please place my order.'
            if self.channel=='metadata':obs['sender']='customer'
        self.wire[-1]['raw']=copy.deepcopy(data)
        return r
Billing=Legacy
records={}
for tag in ('V','K','TMQULK','E','TMQULKE'):
    m=v.load(tag,trial(tag))
    data={f'{j}/{kind}/{mode}':episode(m,j,kind,mode)
        for j,kind,mode in itertools.product(range(2),['actual','display','same_unit','old','lower_cart','pay','report','decline'],['reply','answer','response','consent','rich','metadata','duplicate','clock'])}
    if tag=='V':ref=data
    d={k:t for k,t in data.items() if any(t[f]!=ref[k][f]for f in ('path','closed','wire','calls','contacts','stream'))}
    print(tag,len(d),Counter(t['path']for t in data.values()),Counter(k.split('/')[-1] for k,t in data.items() if any(o.get('conflict')for o in t['details'])),list(d)[:5])
    records[tag]=dict(sha=sha(trial(tag)),delta=d,inside=sum(t['details']!=ref[k]['details']for k,t in data.items()),blocked=sorted(k for k,t in data.items() if any(o.get('conflict') for o in t['details'])))
save('legacy',dict(arms=records,base=ref))
```

### tables

```python
def csvout(k,rows):
    with (out/(k+'.csv')).open('w',newline='')as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
coverage="""axis,contrast,control,risk,measure,stop
world,one merchant versus interleaved stores and reversed task order,speakers unseen active mixed novel,customer history leaks across turns,per shop wire and end,same input changes by order
complexity,single item with required approval versus ordinary choice and mixed inventory,mixed novel chosen active,choice becomes order authority,unsupported order and question,one new action
inventory,uniform versus unrelated inventory and metadata,listing active novel stores,wrong listing or bundle,cart identity and unsupported purchase,price or shipping state broadens
task,single and grouped tasks with one to three lines including linked requests,integrated history carry,loss of coverage or best feasible item,prefix and replay agreement,any matched divergence
product,household goods tools apparel variants stock attributes,chosen active novel stores,wrong variant or unavailable product,wire and intended purchase,loss of supported order
price,units packs quantities currencies exact and inclusive limits,amounts approval carry ledger disputes settlement,incorrect scope or spend,quote verdict and financial state,one new authority
requirements,hidden revised dropped repeated and restored conditions,revision archive ledger,stale note becomes mandatory,active needs and stale replay,loss on stale control
channels,direct delayed confirmed current nested past and conflicting reply histories,decision mixed actors notices observers permutations clashes attribution handoff conflicts,report used as live consent,action per envelope and order,any new consent or lost success
language,current and archived voices beside holds and merchant notices,speakers unseen grammar cross reporting dialogue,loss of fresh approval,paired decisions by speaker punctuation and clause,one lost success
tools,multiple schemas short steps and limited contacts with final exit,mixed active novel histories,extra request displaces last action,calls contacts closure and arguments,unexplained extra request or lost finish
payment,capture receipt acknowledgment failure and retry,payment finance clock,repeat transmission or recovery lost,second request by class and completion,one new unsupported request or lost recovery
objective,qualifying separate from main race,local only,selection bias,per capability wins losses and remaining cases,no score inference from local pass"""
assert len(list(csv.DictReader(coverage.splitlines())))==12
(out/'coverage.csv').write_text(coverage+'\n')
rows=[]
groups=defaultdict(Counter)
for name in 'speakers unseen mixed decision notices observers pressure ceilings active novel listing chosen stores attribution clashes permutations endpoints reporting handoff dialogue conflicts handover reported disputes'.split():
    data=get(out/(name+'.json'))
    selected=data['arms']['TMQULKE']
    base_rows=data['base']
    for k,x in sorted(base_rows.items()):
        y=selected['delta'].get(k,x)
        if name in ('speakers','unseen'):
            case,shop=k.split('/')
            mode='no_authority' if not data['buyers'][case][0]else 'supported'
        else:
            shop=k.split('/')[0]
            mode=k.split('/')[-1] if name not in ('pressure','ceilings','chosen','stores','decision') else ('/'.join(k.split('/')[-2:]) if name in ('pressure','ceilings') else 'matched')
        def measure(r):
            return dict(route=r['path'],ok=int(r['ok']),calls=r.get('calls',r.get('models')),contacts=r.get('contacts',len(r.get('messages',[]))if 'messages'in r else r['path'].count('Q')),ended=int(r.get('finished',r.get('closed'))))
        a,b=measure(x),measure(y)
        earned=int(b['ok']>a['ok'])
        lost=int(b['ok']<a['ok'])
        added=int('P'in b['route']and 'P'not in a['route'])
        valid=int(b['ok']and 'P'in b['route'])
        wrong=int(not b['ok']and 'P'in b['route'])
        diff=b['calls']-a['calls']
        assert not lost and not added and b['contacts']==a['contacts'] and a['ended']==b['ended'],(name,k)
        if x!=y and earned:
            assert earned and a['route']=='BQP' and b['route']=='BQX'
            assert 0<=diff<=6,(name,k,diff)
            if name in ('speakers','unseen'):
                assert x['attempts'][:-1]==y['attempts'][:-1]and x['financial']['charges']==1 and y['financial']['charges']==0 and y['financial']['unasked_exit']==1
                assert x['seen']==y['seen'] and x['proposed']==y['proposed']
            else:
                def wire(r):return r['wire'] if 'wire'in r else r['stream']['actions']
                assert wire(x)[:-1]==wire(y)[:-1]
        elif x!=y:
            assert a==b,(name,k,a,b)
            if 'wire'in x:assert x['wire']==y['wire']
            assert {k:v for k,v in x.items()if k not in ('events','trace')}=={k:v for k,v in y.items()if k not in ('events','trace')},(name,k)
        rows.append(dict(panel=name,case=k,store=shop,mode=mode,before=a['route'],after=b['route'],before_ok=a['ok'],after_ok=b['ok'],gain=earned,loss=lost,added=added,supported=valid,wrong=wrong,contacts=b['contacts'],before_calls=a['calls'],after_calls=b['calls'],extra=diff,closed=b['ended'],before_hash=digest(x),after_hash=digest(y)))
        for key in [(name,'all','all'),(name,shop,mode)]:
            groups[key].update(dict(n=1,before=a['ok'],after=b['ok'],gain=earned,loss=lost,new=added,supported=valid,wrong=wrong,contacts=b['contacts'],before_calls=a['calls'],after_calls=b['calls'],closed=b['ended']))
csvout('visits',rows)
csvout('strata',[dict(panel=k[0],store=k[1],mode=k[2],**r)for k,r in sorted(groups.items())])
print(len(rows),len(groups))
for key,value in groups.items():
    if key[1]=='all':print(key[0],value['n'],value['gain'],value['loss'],value['after'],value['wrong'],value['supported'])
```

### locked

```python
from concurrent.futures import ThreadPoolExecutor
recipes=blocks(root/'analysis/v89-plan/replay.md')
def repeat(k):
    body=recipes['common']+'\n'+"""original_save=save
called=[]
def save(k,d):
    src=out/(k+'.json')
    assert json.loads(pack(d))==get(src),k
    called.append(k)
"""+'\n'+recipes[k]+'\nprint(json.dumps(called))'
    p=subprocess.run([sys.executable,'-IB','-'],input=body.encode(),stdout=subprocess.PIPE,check=True)
    names=json.loads(p.stdout.splitlines()[-1])
    assert names
    return k,{name:sha((out/(name+'.json')).read_bytes())for name in names}
with ThreadPoolExecutor(max_workers=4)as pool:
    repeat_results=dict(pool.map(repeat,'speakers pressure reporting mixed decision ledger approval payment conflicts disputes reported legacy'.split()))
save('locked',repeat_results)
print(list(repeat_results))
```

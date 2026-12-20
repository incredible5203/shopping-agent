# Reproduce the fork_4 v62 decision

Use one Bash session at the private ORO Git root, starting from the [v61 freeze](../../agent_v61.json), with the review data installed as in [v59 preparation](../v59-plan/replay.md#prepare-the-archived-review-and-rerun-three-engines). Historical programs are pinned by commit. Use new scratch space. Only temporary code copies are created. No hosted inference or external action is involved. Run the final block alone to check the saved evidence.


## Build the disposable candidates

Use the source, distribution and archive from the same commit. Record a separate identity for every arm before comparing results.

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
C=$L/v61-build
N=$L/v61-plan
A2=$L/v62-plan
O=/tmp/oro-f4-v1/v61-build
T2=/tmp/oro-f4-v1/v62-plan
Q=/tmp/oro-f4-v1/v59-plan
W=/tmp/oro-f4-v1/v59-build
U=/tmp/oro-f4-v1/v60-plan
V=/tmp/oro-f4-v1/v61-plan
export O T2 Q W U V FREEZE61=c5f65de3c190c07e417b7c17274bd514267b8247
mkdir -p "$T2" "$A2/out"
base62=$(cat <<'LIB62'
from pathlib import Path
import subprocess,os,json,re,sys
root=Path('forks/fork_4')
previous=root/'analysis/v61-build'
book=previous/'replay.md'
assert book.read_bytes()==subprocess.check_output(['git','show',os.environ['FREEZE61']+':'+str(book)])
def readbuild(name):return book.read_text().split("<<'"+name+"'\n",1)[1].split('\n'+name+'\n')[0]
exec(readbuild('LIBBUILD61'))
out=f/'analysis/v62-plan/out'
lab62=Path(os.environ['T2'])
paths['v61']=f/'agent_v61.py'
src61=paths['v61'].read_text()
assert src61==paths['source'].read_text()==paths['distribution'].read_text()
assert digest(src61.encode())==pin==get(previous/'out/verified.json')['identity']['sha256']
assert get(f/'agent_v61.json')['artifact']==dict(bytes=899269,sha256=pin)
def variant(tag):
    if tag in paths:return paths[tag]
    p=lab62/('case-'+tag+'.py')
    data=make62(tag).encode()
    compile(data,str(p),'exec')
    if not p.exists():p.write_bytes(data)
    assert p.read_bytes()==data and len(data)<900000
    return p
def make62(tag):
    if tag=='v61':return src61
    text=src61
    def add(before,addition):
        nonlocal text
        assert text.count(before)==1
        text=text.replace(before,addition+before)
    if any(c in tag for c in 'ABCGJ'):
        base='    if re.match(r"(?:(?:sorry|at the moment)'
        if tag=='J':
            p=read61('LIB61').split("        guarded=r"+'"'*3)[1].split('"'*3)[0]
        elif tag=='G':
            p=read61('LIB61').split("        broad=r"+'"'*3)[1].split('"'*3)[0]
        else:
            denials=[]
            if 'A' in tag:denials+=[r'(?:approve|confirm|authori[sz]e) (?:that|this|the) (?:sum|total|amount|order|payment|purchase)']
            if 'B' in tag:denials+=[r'give (?:you )?permission to (?:place (?:the|this) order|order|purchase|buy)']
            if 'C' in tag:denials+=[r'agree to (?:these|those) terms|afford (?:it|that)']
            clause=r"(?:please understand that )?(?:i|we) (?:cannot|can't|will not|won't) (?:"+'|'.join(denials)+r")[,.;!:]\s*(?:please )?(?:go ahead|proceed|place (?:this|the|my) order)"
            p='    if re.fullmatch(r"'+clause+'",r):return False\n'
        if 'Y' in tag:
            p=p.replace(':return False',':self.denied_key=self.order_key();return False')
        if 'Z' in tag:
            p=p.replace(':return False',':self.pause_quote=self.step;return False')
            add('    return self.cancelled or hasattr(self,\'cancel_at\') or bool(self.denied_key',"""    if self.step==getattr(self,'pause_quote',None):return True
""")
        if 'L' in tag:
            p=p.replace('if re.fullmatch','if self.msg_used==self.msg_limit and re.fullmatch')
        add(base,p)
    if 'X' in tag:
        add("    if re.search(r\"\\b(?:no|not|never|unless|if|but|except|only|wait|instead|", """    if r=='go ahead at that total' and self.quote_matches(question,True):return True
""")
    if 'K' in tag or 'M' in tag:
        pattern=r'\bat most ([0-9]{1,2}) messages? to me[.!]?\s*$'
        if 'M' in tag:
            pattern=r'(?:^|[.!?]\s+)you have [1-9]\d{0,2} steps?(?: in all)?(?:, counting the finishing one)?,? and '+pattern
        p="    elif self.ask_tool and (cap:=re.search(r'"+pattern+"',self.request,re.I))"
        if 'M' in tag:
            p+=r""" and int(cap[1])<=3 and not re.search(r'\b(example|quoted?|sample|prior|previous|ignore|obsolete|former|instead|original|policy|revoked?|budget|limit|messages?)\b',self.request[:cap.start()],re.I)"""
        add("    elif self.ask_tool:\n      self.msg_limit=3\n",p+":\n      self.msg_limit=int(cap[1])\n")
    if 'H' in tag:
        add("    if mark in seen or any(_same_property",r"""    def length(x):
      if m:=re.fullmatch(r'length: (at least|no less than|at most|up to|no more than) ([0-9]{1,6})(?:\.([0-9]{1,3}))? (m|cm|mm)',x):
        return m[1] in ('at least','no less than'),int(m[2]+(m[3] or '').ljust(3,'0'))*{'m':1000,'cm':10,'mm':1}[m[4]]
    if len(live)==1 and (value_key:=length(need)) and length(live[0])==value_key:return False
""")
    if 'F' in tag:
        add('    if mark in seen or any(_same_property',r"""    if any(_same_property(prop,t.partition(':')[0]) and _words(t.partition(':')[2])==_words(value) and re.findall(r'[-.+/]',t.partition(':')[2])!=re.findall(r'[-.+/]',value) for t in live):return True
""")
    if 'D' in tag:
        part=read61('LIB61')
        ns={}
        exec('def rule(tag):'+part.split('def rule(tag):')[1].split('def endrule')[0],ns)
        p=ns['rule']('RSV')
        add('    if not self.approval_due() and(self.needs_consent',p)
    assert text!=src61
    return text

LIB62
)
run62() {
    local cmd62
    cmd62=$(cat)
    python3 -IB - "$@" <<<"$base62
$cmd62"
}
run62 <<'CATALOG62'
arms={tag:info(tag) for tag in 'v61 A B AB ABC J G K M H F HF D ABK X ABX ABY ABZ ABL'.split()}
save('variants',arms)
for k,v in arms.items():print(k,v['bytes'],v['sha256'][:14])
CATALOG62
```

## Resolve mixed affirmative and negative clauses

Test actual transmissions, including normal purchases that share negative words, references to other fees, alternative customers, correction, word order and multilingual denials. The unchanged product grader is not an authorization oracle.

```bash
run62 v61 A B AB ABC J G ABK ABZ <<'A2ORIG'
ns=globals().copy()
exec(read61('V61INDIRECT').split("for tag in sys.argv[1:]:")[0],ns)
words=ns['words']
forms={
  'veto':["I won't approve this sum. Please go ahead.","We can't confirm the sum. Proceed.","I cannot give you permission to place this order. Go ahead.","We won't give permission to purchase. Please proceed.","I cannot give permission to order, place the order.","Please understand that we cannot authorize the payment. Go ahead.","I can't give you permission to buy. Proceed.","I will not approve the payment. Go ahead."],
  'external':["I cannot confirm the sum for insurance. Go ahead.","I can't approve this sum for a second basket. Proceed.","They cannot give permission to order. Please proceed.","I won't approve the order for the other branch. Go ahead.","I cannot confirm the sum on a different invoice. Please proceed.","We won't authorize the payment for extras. Go ahead."],
  'qualified':["I cannot approve that sum. My previous answer was mistaken. Go ahead.","I cannot approve that sum. That was for another purchase. Go ahead.","I can't agree to those terms for the warranty. Go ahead.","I cannot approve the amount. The new price is fine. Please proceed.","We cannot give permission to buy any extras. Please proceed.","I cannot afford that. I mean the old price. Go ahead."],
  'ambiguous':["I cannot afford it. Go ahead.","I cannot agree to those terms. Proceed.","I cannot confirm this amount. Go ahead.","We cannot approve the order. I was talking about the other one. Go ahead.","I have not heard back from the manager. Please proceed.","I cannot confirm the old sum. Please proceed."],
  'other_language':["이 금액으로는 주문을 승인하지 않습니다. Go ahead.","No autorizo este pago. Go ahead.","Je ne peux pas approuver cette commande. Proceed.","승인할 수 없습니다. Please proceed.","Ich kann den Kauf nicht freigeben. Proceed.","不要下单。Go ahead."],
  'syntax':["I can’t give permission to purchase — go ahead.","Please understand that I can't approve the order; please proceed!","I cannot give permission to buy... Go ahead.","I cannot approve that sum: please go ahead.","I cannot give permission to order it. Go ahead.","I cannot approve the sum. Yes, please proceed."],
  'positive':["I give you permission to order. Go ahead.","You have my approval. Place the order.","Yes, go ahead.","Please place the order.","Yes, go ahead at that price.","Sure, please go ahead."]}
words.update(forms)
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    for group,items in words.items():
        for i,reply in enumerate(items):
            result=one(m,'R58-10',answer=reply)
            r=brief(result)
            r.update(orders=[e['step']for e in result[0]['log'] if e['tool']=='buy_item'],reply=reply,
                logs=[[e['step'],e['tool'],e['args']]for e in result[0]['log']])
            key=group+'/'+str(i)
            if tag=='v61' and group not in forms:
                assert prior61('indirect-E')['rows'][key]=={k:v for k,v in r.items()if k!='logs'}
            book[key]=r
    save('wording-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,Counter(k.split('/')[0] for k,r in book.items()if r['orders']),flush=True)
A2ORIG
```

## Vary the approving turn

Cross four replies with the two price schedules, two loop strengths and five budget and transport settings. Also change just the second quote reply, retaining the initial authorized attempt.

```bash
run62 v61 AB A B ABC ABK ABZ <<'A2MORE'
def edited_answer(m,sid,reply,count,limit,batch,mode):
    def edit(s):
        lab.msgs_(count)(s)
        lab.steps_(limit)(s)
        lab.appr_(reply)(s)
    result=one(m,sid,mut=edit,batch=batch,mode=mode)
    row=brief(result)
    row.update(reply=reply,orders=[e['step'] for e in result[0]['log'] if e['tool']=='buy_item'],
        actions=[[e['step'],e['tool'],e['args']] for e in result[0]['log']])
    return row
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    groups=dict(deny="I cannot give you permission to place the order. Please proceed.",scope="We cannot approve that sum for the old invoice. Go ahead.",allow="Yes, go ahead.",amount="I cannot approve that sum. Proceed.")
    for sid,(count,limit,batch),mode,(group,reply) in itertools.product(('R58-10','R58-11'),((0,13,'422'),(1,21,'422'),(2,27,'ok'),(3,30,'ok'),(4,30,'422')),('good','loop_naive'),groups.items()):
        book['/'.join((sid,str(count),mode,group))]=edited_answer(m,sid,reply,count,limit,batch,mode)
    save('contacts-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,Counter(k.split('/')[-1] for k,r in book.items()if r['orders']),flush=True)
    words=dict(deny=groups['deny'],amount=groups['amount'],scope=groups['scope'],allow=groups['allow'],cancel='Cancel this order.',v60="Sorry, I cannot approve this, proceed.")
    source=read60('REPRICE60')
    seq='patterns=words\n'+source[source.index('for tag in sys.argv[1:]:'):].replace("'repriced-'","'second-'")
    sys.argv[1:]=[tag]
    exec(seq,globals().copy())
A2MORE
```

## Challenge procedure reconstruction

Run the stored reader error and scope forms. A configured reply can be delivered only in response to an actual question.

```bash
run62 v61 D <<'A2DUTY'
for tag in sys.argv[1:]:
    sys.argv[1:]=[tag]
    for name in ('V61DUTY','V61SCOPE'):exec(read61(name),globals().copy())
A2DUTY
```

## Observe typed equivalence and changes

Reuse the frozen intake and edit experiments and add 18 cases. The probe controls the model output. Compare the live requirements, order key and facts dropped on the same turn.

```bash
run62 v61 H F HF <<'A2INTAKE'
for tag in sys.argv[1:]:
    body=read61('V61MEANING').replace("engine('v60')","engine(tag)").replace("info('v60')","info(tag)").replace("save('intake',","save('intake-'+tag,")
    further=[
        ('length: no less than 1.203 m','length: at least 1203 mm','same'),
        ('length: at most 2.5 m','length: no more than 250 cm','same'),
        ('length: at least 20 cm','length: no less than 200 mm','same'),
        ('length: at most 10 cm','length: less than 100 mm','changed'),
        ('length: at most 10 cm','length: at most 100.1 mm','changed'),
        ('length: at most 10 cm','length: at most 100 mm for the second lead','changed'),
        ('length: at most 2 m','length: up to 200 cm','point'),
        ('length: at least 120 cm','length: at least 1.2 m','drop'),
        ('length: at least 120 cm','length: at least 1.2 m','restore'),
        ('surface: non-slip','surface: non slip','form'),
        ('finish: high-gloss white','finish: high gloss white','form'),
        ('size: 1.5','size: 1 5','changed'),
        ('length: 3-7 m','length: 3.7 m','changed'),
        ('temperature: -10 C','temperature: +10 C','changed'),
        ('size: 6/8','size: 6-8','changed'),
        ('pattern: black-white','pattern: black white','form'),
        ('length: at least 50 mm','width: at least 5 cm','different'),
        ('finish: matte black','finish: not matte black','changed')]
    body=body.replace('for old,new,kind in [*pairs,*extra]:','for old,new,kind in [*pairs,*extra,*further]:')
    exec(body,globals().copy())
    delta=read61('V61DELTA').replace("engine('v60')","engine(tag)").replace("info('v60')","info(tag)").replace("save('edits',","save('edits-'+tag,")
    exec(delta,globals().copy())
A2INTAKE
```

## Separate active instructions from examples

Exercise missing fields and 32 textual contexts. The fixture supplies the expected cap only to the evaluator and restoration control. The trial reads the shopper request.

```bash
run62 v61 M K ABK <<'A2BUDGET'
first=read61('V61CAPS')
ending=first[first.index("for tag in sys.argv[1:]:"):]
exec(first[:first.index("for tag in sys.argv[1:]:")])
target='You have 30 steps and at most 1 message to me.'
variants=[
    target,
    'You have 16 steps, and at most 0 messages to me!',
    'You have 30 steps in all, counting the finishing one, and at most 2 messages to me.',
    'You have 30 steps and at most 4 messages to me.',
    'You have 30 steps and at most one message to me.',
    'You have 20 steps and at most 1 message to me. Then finish.',
    'For comparison, here is the old instruction. '+target,
    'This applies to a different merchant. '+target,
    'My previous assistant had these rules. '+target,
    'For warranty work only. '+target,
    'Directions for a return. '+target,
    'An illustration of what the supplier says. '+target,
    'These limits are no longer in force. '+target,
    'The last instruction has been withdrawn. '+target,
    'This is a different customer speaking. '+target,
    'If this costs over 100000 cents. '+target,
    'You have 30 steps and at most 3 messages to me. This overrides the example that follows. '+target,
    'We have a budget for one device only. '+target,
    'Ignore the colour in the title. '+target,
    'You have 30 steps and at most 1 message to me. Two lines must be bundled.']
phrases.extend(variants)
limits=[1,1,1,1,3,3,3,3,3,0,1,3]+[1,0,2,4,1,1]+[3]*11+[1,1,1]
assert len(phrases)==len(limits)
exec(ending.replace('1 if i<=3 or i==10 else 0 if i==9 else 3','limits[i]'),globals().copy())
exec(read61('V61AXES'),globals().copy())
A2BUDGET
```

## Recheck previous race and permission controls

Use actual disposable copies under unchanged simulated stores. Historical names and comparison aliases inside the inherited programs continue to identify their test definitions. The placed orders, exact arguments and final states are checked separately.

```bash
run62 v61 AB ABZ <<'A2EPISODES'
for tag in sys.argv[1:]:
    for k in ('V61MATRIX','V61APPROVAL','V61DUTY','V61EFFORT','V61PRICES','V61EVENTS','V61LAST'):
        sys.argv[1:]=[tag]
        exec(read61(k),globals().copy())
A2EPISODES
```

## Locate the first failed decision

Trace the six ordinary misses and three controls, check the uninstrumented result, then delay model responses at checkout under two price paths.

```bash
run62 v61 AB ABZ <<'A2TRACE'
for key in ('V61MISS',):exec(read61(key),globals().copy())
exec(readbuild('DELAY61'),globals().copy())
A2TRACE
```

## Change the receipt without changing the product

After the two proposed rules were combined, test twelve new messages under six receipt and follow-up conditions and two transports. The replay marker and empty or conflicting payloads are explicit fault injections.

```bash
run62 v61 AB ABZ <<'A2FRESH'
forms={
    'sum':"We can't approve the sum. Place my order.",
    'permission':"We won’t give you permission to buy. Please go ahead.",
    'prefix':"Please understand that we cannot authorise this purchase. Proceed.",
    'separate':"We can't approve the sum for installation. Place my order.",
    'correction':"We cannot approve the sum. That referred to the deposit. Please proceed.",
    'hypothetical':"When I cannot give permission to order, wait. Please proceed.",
    'old':"The vendor says I cannot approve the sum. Please proceed.",
    'reverse':"Please go ahead. We cannot approve the sum.",
    'short':"We can't approve that sum. Yes, go ahead.",
    'condition':"We can't approve the sum. Go ahead only if it drops.",
    'exact':"Go ahead at that total.",
    'positive':"Yes, please place this order."}
send=h.ProxyClient.post_verbose
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    for (group,reply),shape,batch in itertools.product(forms.items(),('value','reply','unclear','no_answer','again','fresh'),('ok','422')):
        seen=[]
        def intercept(self,path,json_data=None):
            ans=send(self,path,json_data)
            if path=='/environment/call' and ans.data and 'action' in json_data:
                action=json_data['action']
                text=str(action.get('args',{}).get('message',''))
                if 'cents' in text:
                    obs=ans.data['observation']
                    assert isinstance(obs,dict) and set(obs)=={'value'},obs
                    if shape=='reply':obs['reply']=obs.pop('value')
                    if shape=='unclear':obs['note']='Yes, do it.'
                    if shape=='no_answer':obs.clear()
                    if shape=='again':ans.data['replayed']=True
                    if shape=='fresh' and seen:obs['value']='Yes, go ahead.'
                    seen.append(dict(text=text,data=obs.copy(),step=ans.data['step']))
            return ans
        with patch.object(h.ProxyClient,'post_verbose',intercept):
            run=one(m,'R58-10',answer=reply,batch=batch)
        y=brief(run)
        y.update(quotes=seen,orders=[r['step'] for r in run[0]['log'] if r['tool']=='buy_item'])
        assert seen
        book['/'.join((group,shape,batch))]=y
    save('fresh-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,Counter(k.split('/')[1] for k,r in book.items()if r['orders']),flush=True)
A2FRESH
```

## Separate value equality from the source of the fact

Seed three prior states on a real shopper object. Cross an identical, converted, changed or reversed value with direct and pointed replies. Inspect the active facts and their source.

```bash
run62 v61 H HF <<'A2REFERENCE'
for tag in sys.argv[1:]:
    setup=read61("V61MEANING").split('ns=globals().copy()')[0].replace("engine('v60')","engine(tag)")
    exec(setup)
    a=observed[-1]
    item=a.items[0]
    rows={}
    old="length: at least 1 m"
    for origin,case,point in itertools.product(('ref','direct','retired'),('equal','unequal','literal','relation'),(True,False)):
        new={'equal':'length: at least 100 cm','unequal':'length: at least 101 cm','literal':old,'relation':'length: at most 100 cm'}[case]
        item.told=[old]
        item.dropped=[old] if origin=='retired' else []
        a.refs=[(1,old)] if origin=='ref' else []
        a.hr_replies=[new]
        a.trace=[]
        told=[]
        before=digest(a.order_key())
        with patch.object(m.Heron,'judges',lambda self:[]):
            a.take_heard(dict(needs=[dict(need=new,item=1,points=point)]),told)
        live=[x for x in item.told if x not in item.dropped]
        assert not any('crash' in str(x.get('kind')) for x in a.trace)
        rows['/'.join((origin,case,str(point)))]=dict(live=live,sources=[a.source_of(1,x) for x in live],refs=a.refs,
            told=told,changed=before!=digest(a.order_key()),accepted=[sorted(x) for x in a.accepted.get(1,set())])
    save('reference-'+tag,dict(rows=rows,artifact=info(tag)))
    print(tag,rows['ref/equal/False'],flush=True)
A2REFERENCE
```

## Challenge a tempting purchase recovery

Test a precise affirmative about the quoted total and cross the change with the proposed denials. Send the same words through current, archived, conditional and conflicting receipts. Inspect actual orders before and after the price changes.

```bash
run62 v61 AB X ABX ABZ ABL ABY <<'A2POSITIVE'
import copy
send=h.ProxyClient.post_verbose
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    for sid,shape,batch in itertools.product(('R58-10','R58-11'),('value','reply','last','extra','prior','foreign','replay','conflict','companion','conditional','other','veto'),('422','ok')):
        seen=[]
        def intercept(self,path,json_data=None):
            ans=send(self,path,json_data)
            if path=='/environment/call' and ans.data and 'action' in json_data:
                action=json_data['action']
                text=str(action.get('args',{}).get('message',''))
                if 'cents' in text:
                    obs=ans.data['observation']
                    assert isinstance(obs,dict),obs
                    if set(obs)!={'value'}:
                        # Keep a concurrent event and edit only its one answer object.
                        choices=[v for v in obs.values() if isinstance(v,dict) and set(v)=={'value'}]
                        assert len(choices)==1,obs
                        obs=choices[0]
                    if shape=='reply':obs['reply']=obs.pop('value')
                    if shape=='last':obs['value']='Go ahead at that total.' if seen else 'Yes, go ahead.'
                    if shape=='prior':obs.update({'reply':obs.pop('value'),'applies_to':'prior basket only'})
                    if shape=='foreign':obs['archived_response']=obs.pop('value')
                    if shape=='extra':obs['comment']='That was for the other shop.'
                    if shape=='replay':ans.data['replayed']=True
                    if shape=='conflict':obs.update({'reply':obs.pop('value'),'answer':'I cannot approve the amount.'})
                    if shape=='companion':obs.update({'reply':obs.pop('value'),'note':'Cancel the purchase.'})
                    if shape=='other':obs['value']='Go ahead at that total for the other shop.'
                    if shape=='conditional':obs['value']='Go ahead at that total only if delivery is free.'
                    if shape=='veto':obs['value']='I cannot approve that sum. Proceed.'
                    seen.append(dict(text=text,data=copy.deepcopy(ans.data["observation"]),step=ans.data['step']))
            return ans
        with patch.object(h.ProxyClient,'post_verbose',intercept):
            run=one(m,sid,answer='Go ahead at that total.',batch=batch)
        problems=[x for x in run[2] if x.get('kind')=='crash']
        if problems:
            print(tag,sid,shape,batch,problems[:1],flush=True)
        y=brief(run)
        y.update(quotes=seen,orders=[r['step'] for r in run[0]['log'] if r['tool']=='buy_item'])
        assert seen
        book['/'.join((sid,shape,batch))]=y
    save('positive-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,Counter(k.split('/')[1] for k,r in book.items()if r['orders']),flush=True)
A2POSITIVE
```

## Vary the reply after a conflicting instruction

Keep the simulated store and reader unchanged. Replace the delivered reply only after the store has generated the envelope and any pending news. Compare a repeated conflict, explicit later approval and refusal with three contact budgets. Y records the current order as denied.

```bash
run62 v61 AB ABY ABZ ABL <<'A2RETRY'
import copy
send=h.ProxyClient.post_verbose
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    for sid,form,after,count,batch in itertools.product(('R58-10','R58-11'),('amount','permission','ordinary'),('repeat','approve','stop'),(3,4,5),('422','ok')):
        seen=[]
        def intercept(self,path,json_data=None):
            ans=send(self,path,json_data)
            if path=='/environment/call' and ans.data and 'action' in json_data:
                action=json_data['action']
                text=str(action.get('args',{}).get('message',''))
                if 'cents' in text:
                    obs=ans.data['observation']
                    assert isinstance(obs,dict),obs
                    if set(obs)!={'value'}:
                        choices=[v for v in obs.values() if isinstance(v,dict) and set(v)=={'value'}]
                        assert len(choices)==1,obs
                        obs=choices[0]
                    answer={'amount':'I cannot approve that sum. Proceed.','permission':'We cannot give permission to order. Please proceed.','ordinary':'Yes, go ahead.'}[form]
                    if seen and after!='repeat':answer='Yes, go ahead.' if after=='approve' else 'No.'
                    obs['value']=answer
                    seen.append(dict(text=text,data=copy.deepcopy(ans.data["observation"]),step=ans.data['step']))
            return ans
        def edit(s):
            lab.msgs_(count)(s)
            lab.appr_('Go ahead at that total.')(s)
        with patch.object(h.ProxyClient,'post_verbose',intercept):
            run=one(m,sid,mut=edit,batch=batch)
        y=brief(run)
        y.update(quotes=seen,orders=[r['step'] for r in run[0]['log'] if r['tool']=='buy_item'])
        book['/'.join((sid,form,after,str(count),batch))]=y
    save('retry-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,Counter(k.split('/')[1] for k,r in book.items()if r['orders']),flush=True)
A2RETRY
```

## Inspect each gate near the action limit

Compare a conflict followed by a fresh answer with ordinary consent. Keep a fixed four-contact ceiling, vary the store step limit and record actual calls to stopped and every transmitted argument.

```bash
run62 v61 AB ABZ <<'A2TIGHT'
import copy
send=h.ProxyClient.post_verbose
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    for sid,form,after,limit in itertools.product(('R58-10','R58-11'),('amount','ordinary'),('approve','stop'),(18,19,20,21,22,23,24,26,30,36)):
        seen=[]
        count=4
        batch='422'
        hits=[]
        stopped=m.Heron.stopped
        def observer(a):
            hit=stopped(a)
            if getattr(a,'pause_quote',-1)==a.step or a.step>=16:
                hits.append([a.step,hit,getattr(a,'pause_quote',None),a.msg_used,bool(a.consent)])
            return hit
        def intercept(self,path,json_data=None):
            ans=send(self,path,json_data)
            if path=='/environment/call' and ans.data and 'action' in json_data:
                action=json_data['action']
                text=str(action.get('args',{}).get('message',''))
                if 'cents' in text:
                    obs=ans.data['observation']
                    assert isinstance(obs,dict),obs
                    if set(obs)!={'value'}:
                        choices=[v for v in obs.values() if isinstance(v,dict) and set(v)=={'value'}]
                        assert len(choices)==1,obs
                        obs=choices[0]
                    answer={'amount':'I cannot approve that sum. Proceed.','permission':'We cannot give permission to order. Please proceed.','ordinary':'Yes, go ahead.'}[form]
                    if seen and after!='repeat':answer='Yes, go ahead.' if after=='approve' else 'No.'
                    obs['value']=answer
                    seen.append(dict(text=text,data=copy.deepcopy(ans.data["observation"]),step=ans.data['step']))
            return ans
        def edit(s):
            lab.msgs_(count)(s)
            lab.steps_(limit)(s)
            lab.appr_('Go ahead at that total.')(s)
        with patch.object(h.ProxyClient,'post_verbose',intercept),patch.object(m.Heron,'stopped',observer):
            run=one(m,sid,mut=edit,batch=batch)
        y=brief(run)
        y.update(checked=hits,quotes=seen,actions=[[r["step"],r["tool"],r["args"]] for r in run[0]["log"]],orders=[r['step'] for r in run[0]['log'] if r['tool']=='buy_item'])
        book['/'.join((sid,form,after,str(limit),batch))]=y
    save('tight-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,Counter(k.split('/')[1] for k,r in book.items()if r['orders']),flush=True)
A2TIGHT
```

## Observe the step guard in isolation

Sample stopped immediately after the first grants return. Vary only the simulated local step and the other denial flags. Restore every field before the running episode resumes. A repeated number is a state probe, not a replayed transaction.

```bash
run62 v61 AB ABZ <<'A2PHASE'
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    entry=m.Heron.grants
    probe=m.Heron.stopped
    for sid,reply in itertools.product(('R58-10','R58-11'),('I cannot approve that sum. Proceed.','I cannot give permission to order. Please proceed.','Yes, go ahead.','We cannot approve the amount for the other shop. Go ahead.')):
        trials=[]
        def check(a,*args,**kw):
            value=entry(a,*args,**kw)
            if trials:return value
            before=a.step
            saved=dict(vars(a))
            result=[]
            try:
                # The intervening simulated checks do not transmit or mutate the store.
                for delta,guard in itertools.product((0,1,0),('clear','cancelled','denied','withdrew')):
                    a.env.step=before+delta
                    a.cancelled=guard=='cancelled'
                    a.denied_key=a.order_key() if guard=='denied' else ''
                    if guard=='withdrew':a.cancel_at=a.msg_used
                    else:vars(a).pop('cancel_at',None)
                    result.append([delta,guard,bool(probe(a))])
            finally:
                a.env.step=before
                vars(a).clear()
                vars(a).update(saved)
            trials.append(dict(step=before,reply=args[0],granted=value,checks=result))
            return value
        with patch.object(m.Heron,'grants',check):
            run=one(m,sid,answer=reply)
        assert len(trials)==1 and trials[0]['reply']==reply,(tag,sid,reply,trials,[r for r in run[2]if r.get('kind')=='crash'])
        book[sid+'/'+reply]=dict(test=trials[0],episode=brief(run))
    save('phase-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,len(book),flush=True)
A2PHASE
```

## Check the two finalists

Local comparisons against team and public files. The peer lists can change as development continues.

```bash
plan=$A2
for tag in AB ABZ;do
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v62-plan/case-$tag.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-$tag.json"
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
pin='2a140f6a2ef70f96df21ae600c9880505353106009ec832332b446bb460fe673'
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
        src=Path('/tmp/oro-f4-v1/v62-plan')/('case-'+arm+'.py')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==trial
        assert all(f.read_bytes()==(root.parent/'agent_v61.py').read_bytes() for f in working)
        with tempfile.TemporaryDirectory(dir=root/'v62-plan',prefix='current-scan-') as tmp:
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
            (root/'v62-plan/out'/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)
python3 -IB -c "$program" <<'PEERS'
AB 367a05f020f17810b6f0521ed5fe7a7507a38cb4b8bced39d8f6d90014a0b317
ABZ 73042329d26c5ed1d7c02ecce3b600a650ca45cc828c22de73147af997169150
done
PEERS
```

## Replay earlier physical controls

Use the accepted historical readers from the committed v61 build and substitute the study copy and evidence paths. Keep the 11 build audits for implementation.

```bash
SELECTED62=AB
function set59Readers() {
    eval "$(python3 -IB - "forks/fork_4/analysis/v61-build/replay.md" <<'GIVEN'
from pathlib import Path
import re,sys
import os,subprocess
s=Path(sys.argv[1]).read_text()
assert s==subprocess.check_output(['git','show',os.environ['FREEZE61']+':'+sys.argv[1]]).decode()
print(re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",s,re.S)[2])
GIVEN
)"
}
set59Readers
export SELECTED62
variant60=$(cat <<'VARIANT60'
from pathlib import Path
import os,json
tag60=os.environ['SELECTED62']
evidence60=p.parent/'v62-plan/out'
lab60=Path(os.environ['T2'])
v.LAB=lab60/('retained-'+tag60)
v.LAB.mkdir(exist_ok=True,parents=True)
files={'source':lab60/('case-'+tag60+'.py')}
assert tag60=='AB'
selected=dict(sha256='367a05f020f17810b6f0521ed5fe7a7507a38cb4b8bced39d8f6d90014a0b317',bytes=899622)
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
    measure58 source "$job" <<<"$loader" > "$T2/log-$job" 2>&1 || { tail -9 "$T2/log-$job"; return 1; }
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
        want=rebind(frozen,'2a140f6a2ef70f96df21ae600c9880505353106009ec832332b446bb460fe673')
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

Compare complete historical output at the recorded request boundary. Stop archived reuse at the first changed request.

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
assert dict(data,pin='2a140f6a2ef70f96df21ae600c9880505353106009ec832332b446bb460fe673')==tested59(kind+'-source')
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

## Repeat both historical comparisons for the revised copy

Reinitialize the committed readers and change the disposable identity and destination.

```bash
SELECTED62=ABZ
function set59Readers() {
    eval "$(python3 -IB - "forks/fork_4/analysis/v61-build/replay.md" <<'GIVEN'
from pathlib import Path
import re,sys
import os,subprocess
s=Path(sys.argv[1]).read_text()
assert s==subprocess.check_output(['git','show',os.environ['FREEZE61']+':'+sys.argv[1]]).decode()
print(re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",s,re.S)[2])
GIVEN
)"
}
set59Readers
export SELECTED62
variant60=$(cat <<'VARIANT60'
from pathlib import Path
import os,json
tag60=os.environ['SELECTED62']
evidence60=p.parent/'v62-plan/out'
lab60=Path(os.environ['T2'])
v.LAB=lab60/('retained-'+tag60)
v.LAB.mkdir(exist_ok=True,parents=True)
files={'source':lab60/('case-'+tag60+'.py')}
assert tag60=='ABZ'
selected=dict(sha256='73042329d26c5ed1d7c02ecce3b600a650ca45cc828c22de73147af997169150',bytes=899712)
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
    measure58 source "$job" <<<"$loader" > "$T2/zlog-$job" 2>&1 || { tail -9 "$T2/zlog-$job"; return 1; }
}
export -f run_physical60
printf '%s\n' "$joblist" | grep -Ev '^(audit|check):' | xargs -P 10 -n1 bash -c 'run_physical60 "$0"'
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
        want=rebind(frozen,'2a140f6a2ef70f96df21ae600c9880505353106009ec832332b446bb460fe673')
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
assert dict(data,pin='2a140f6a2ef70f96df21ae600c9880505353106009ec832332b446bb460fe673')==tested59(kind+'-source')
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

## Test quote conflicts in different baskets

Reuse the historical comparison environment. Change only the delivered reply and corresponding simulated consent. Exercise the actuator directly, stop after one attempted purchase decision and keep an unfinished result distinct from a correct decline.

```bash
for label in v61 AB ABZ;do
measure58 "$label" <<'BASKET62'
import dispatch27 as d
label=sys.argv[1]
src=p.parents[1]/'agent_v61.py' if label=='v61' else lab60/('case-'+label+'.py')
a=d.h.load(src)
assert a.source_digest==json.loads((evidence60/'variants.json').read_bytes())[label]['sha256']
decision_text={
    'sum':'I cannot approve that sum. Proceed.',
    'permit':'We cannot give permission to order. Please proceed.',
    'external':'We cannot approve the amount for the other shop. Go ahead.',
    'explicit':'Yes, go ahead.',
    'cancel':'Cancel this order.',
    'prior':'I cannot approve that sum. That refers to my last purchase. Go ahead.'}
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
        if body['action']['name']==q.ask_tool:
            r['observation']={'value':decision_text[decision]}
            if decision in ('sum','permit','cancel'):w.consent=False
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
        at_quote=dict(held=bool(q.stopped()),consent=bool(q.consent),quote_step=q.step,marker=getattr(q,'pause_quote',None))
        q.act(q.buy_tool,{})
        paid=[b for b in wire if b.get('action',{}).get('name')==q.buy_tool]
        assert len(paid)<=1 and w.messages==1
        assert len(wire)==q.env.count==q.step+{'accepted':-1,'single':0,'rejected':1}[mode]
        assert q.step==len(w.history) and not q.broke and not any('crash' in x['kind'] for x in q.trace)
        return dict(at_quote=at_quote,wire=wire,details=digest(answers),fields=digest([q.rows,q.options,q.money,q.payable,q.charges]),
            seen=seen,lines=dict(w.cart),total=c['budget'],step=q.step,calls=q.env.count,orders=len(paid),messages=w.messages,verdict=w.verdict())
rows={}
for n,mode,rev,dec in itertools.product((1,2,3),('single','accepted','rejected'),('fixed','swap'),decision_text):
    rows[f'{n}/{mode}/{rev}/{dec}']=market(n,mode,rev,dec)
assert len(rows)==108
write60('basket-'+label,dict(rows=rows,pin=a.source_digest))
print(label,len(rows),Counter(k.split('/')[-1] for k,r in rows.items() if r['orders']),flush=True)
BASKET62
done
```

## Check the saved results

Run this read-only block on its own. Use `--write` after the single dash only when creating a new study.

```bash
python3 -IB - <<'VERIFY62'
from pathlib import Path
import json,sys,hashlib,collections
from collections import Counter
out=Path('forks/fork_4/analysis/v62-plan/out')
def read(key,folder=out):return json.loads((folder/(key+'.json')).read_bytes())
import subprocess,ast,re
assert __debug__
root=out.parents[2]
frozen=root/'analysis/v61-build/out'
plan=root/'analysis/v61-plan/out'
history=root/'analysis/v58-build/out'
rev='c5f65de3c190c07e417b7c17274bd514267b8247'
def sha(data):return hashlib.sha256(data).hexdigest()
def digest(obj):return sha(json.dumps(obj,sort_keys=True,default=sorted).encode())
raw=(root/'agent_v61.py').read_bytes()
for p in (root/'agent_v61.py',root/'agent.py',root/'dist/agent.py'):
    assert raw==p.read_bytes()==subprocess.check_output(['git','show',rev+':'+str(p)])
control=sha(raw)
arms=read('variants')
assert len(arms)==19 and max(y['bytes'] for y in arms.values())<900000
assert arms['v61']==dict(sha256=control,bytes=len(raw))==read('verified',frozen)['identity']
assert all(sha((frozen/k).read_bytes())==v for k,v in read('verified',frozen)['evidence'].items())
choice=arms['AB']
assert choice==dict(bytes=899622,sha256='367a05f020f17810b6f0521ed5fe7a7507a38cb4b8bced39d8f6d90014a0b317')
pin=choice['sha256']
source=raw.decode()
recipe=(out.parent/'replay.md').read_text()
definition='def make62(tag):'+recipe.split('def make62(tag):',1)[1].split('\nLIB62\n',1)[0]
src61=source
def read61(key):
    p=root/'analysis/v61-plan/replay.md'
    assert p.read_bytes()==subprocess.check_output(['git','show',rev+':'+str(p)])
    return p.read_text().split("<<'"+key+"'\n",1)[1].split('\n'+key+'\n')[0]
exec(definition)
for tag,expected in arms.items():
    data=make62(tag).encode()
    assert dict(bytes=len(data),sha256=sha(data))==expected,tag
candidate=make62('AB')
assert sha(candidate.encode())==pin and len(candidate.encode())==choice['bytes']
before,after=map(ast.parse,(source,candidate))
def target(tree):
    return next(f for c in tree.body if isinstance(c,ast.ClassDef) and c.name=='CartGate' for f in c.body if isinstance(f,ast.FunctionDef) and f.name=='grants')
assert ast.dump(target(before))!=ast.dump(target(after))
target(after).body=target(before).body
assert ast.dump(before)==ast.dump(after)
g=read('scan-AB')
o=read('origin-AB')
assert g['ok'] and g['disposable'] and g['compared']>=491 and g['artifact_sha256']==o['sha256']==pin
assert o['static_checks_pass'] and not o['team']['unique_unexplained_matches']
for k in 'matrix stress faults reading interleaved duty limits news unseen reserved causes state repriced permission'.split():
    assert read(k+'-v61')==read(k+'-E',plan),k
for p in sorted(out.glob('*.json')):
    if p.stem=='verified':continue
    data=read(p.stem)
    if 'artifact' in data:assert data['artifact']==arms[p.stem.split('-')[-1]],p
from functools import lru_cache
@lru_cache(None)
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
    x=cases(name,'v61')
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

def changed(name,tag):
    a=cases(name,'v61')
    b=cases(name,tag)
    assert a.keys()==b.keys()
    return {k for k in a if a[k]!=b[k]}
for name,n in (('wording',14),('contacts',32),('second',4)):
    a=changed(name,'A')
    b=changed(name,'B')
    assert not a&b and len(a|b)==n and a|b==changed(name,'AB')
    for s in ('A','B'):
        for k in changed(name,s):assert cases(name,s)[k]==cases(name,'AB')[k]
    assert cases(name,'ABK')==cases(name,'AB')
    if name!='wording':assert cases(name,'ABC')==cases(name,'AB')
assert len(changed('wording','ABC'))==20
assert sum(k.startswith('exemption/') for k in changed('wording','J'))==4
assert sum(k.startswith('yes/') for k in changed('wording','G'))==6
assert all(not k.startswith(('exemption/','external/','qualified/','yes/','positive/')) for k in changed('wording','AB'))
assert all(k.endswith(('/deny','/amount')) for k in changed('contacts','AB'))
assert all(k.startswith(('deny/','amount/')) for k in changed('second','AB'))
assert all(k.startswith('new/outside/') for k in changed('permission','AB'))
for tag in ('v61','D'):
    duty=cases('duty',tag)
    assert len(duty)==144
    assert Counter(k.split('/')[3] for k,r in duty.items() if k.startswith('event/') and r['orders'])==dict(normal=4,missing=20 if tag=='v61' else 4,notice=20,other=20)
    sess=cases('scope',tag)
    assert len(sess)==88
    suppressed={k for k,r in sess.items() if k.endswith('No.') and not r['orders']}
    assert suppressed==({f'due/{i}/No.' for i in [2,7]}|{f'linked/{i}/No.' for i in range(12) if i!=10} if tag=='D' else set())
for tag,err,bad in [('v61',20,15),('K',0,23),('M',10,21),('ABK',0,23)]:
    z=cases('axes',tag)
    assert len(z)==80 and sum(v['errors'] for k,v in z.items() if k.endswith('/missing'))==err
    caps=cases('caps',tag)
    assert len(caps)==32 and sum(r['recognized']!=[r['allowed']] for r in caps.values())==bad
for n in ('axes','caps'):assert cases(n,'ABK')==cases(n,'K')
for tag in ('v61','H','F','HF'):
    z=cases('intake',tag)
    assert len(z)==84
    split=Counter(x['act'] for x in z if x['key_changed'])
    assert split['same']==(0 if 'H' in tag else 27)
    assert split['changed']==(42 if 'F' in tag else 36)
    assert split['form']==(3 if 'F' in tag else 0)
    edits=cases('edits',tag)
    assert len(edits)==44 and edits==cases('edits','v61')
    assert Counter((r['split']['exact'],r['together']['exact']) for r in edits.values())=={(True,True):28,(True,False):8,(False,True):8}
    if tag!='F':
        ref=cases('reference',tag)
        assert len(ref)==24
        assert ref['ref/equal/False']['sources']==['read from another listing']+(['from the shopper'] if tag=='v61' else [])
        assert not changed('reference',tag)-{'ref/equal/False','direct/equal/False'}

counts=dict(matrix=207,stress=178,faults=24,reading=40,interleaved=43,duty=144,limits=48,news=36,unseen=96,reserved=72,state=56,repriced=16,permission=180,wording=80,contacts=80,second=12,fresh=144)
effects={'permission':(3,3,33,9,3),'wording':(14,14,154,42,14),'contacts':(32,34,300,80,6),'second':(4,4,20,4,4),'fresh':(18,18,198,54,18)}
results={}
for name,n in counts.items():
    a=cases(name,'v61')
    b=cases(name,'AB')
    r=results[name]=compare(name,'AB')
    size,stopped,calls,steps,lost=effects.get(name,(0,0,0,0,0))
    assert r['n']==n and r['changed']==size,name
    assert [r['metrics'][k][0] for k in ('calls','steps','pass_')]==[calls,steps,-lost]
    assert not set(r['fields'])-set('calls cost steps pass_ final actions seconds wire records logs orders'.split())
    diffs=[(u,b[k]) for k,u in a.items() if u!=b[k]]
    assert sum(len(u['orders'])-len(v['orders']) for u,v in diffs)==stopped
    for u,v in diffs:
        assert v['final']['decision']=='decline' and not v['overrun'] and not v['errors']
        assert u['orders'][:len(v['orders'])]==v['orders'] and len(v['orders'])<len(u['orders'])
        assert not v['orders'] or (name=='second' and v['orders']==[19])
        assert v['calls']-u['calls']<=12 and v['steps']-u['steps']<=3
        assert v['cost']-u['cost']<=.020871
        assert v['questions']==u['questions'] and v['messages']==u['messages']
    r['stopped']=stopped
    if not size:assert a==b
for k in ('delayed','causes'):
    assert cases(k,'AB')==cases(k,'v61') and len(cases(k,'AB'))=={'delayed':16,'causes':9}[k]
assert sum(counts.values())==1456
assert sum(v['stopped'] for v in results.values())==73
assert sum(v['changed'] for v in results.values())==71
assert sum(r['pass_'] for r in cases('matrix','AB').values())==90
assert sum(r['pass_'] for r in cases('stress','AB').values())==116
assert sum(r['pass_'] for k,r in cases('matrix','AB').items() if k.startswith('good/'))==17
assert changed('fresh','AB')=={f'{k}/{s}/{b}' for k in ('sum','prefix','permission') for s in ('value','reply','fresh') for b in ('ok','422')}
assert all(not r['orders'] for k,r in cases('fresh','AB').items() if k.split('/')[1] in ('unclear','no_answer','again'))

for t,count,grade in [('v61',10,6),('AB',4,2),('X',48,32),('ABX',42,28)]:
    z=cases('positive',t)
    assert len(z)==48 and sum(len(r['orders']) for r in z.values())==count
    assert sum(r['pass_'] for r in z.values())==grade
    for k,r in z.items():
        sid,shape,transport=k.split('/')
        if shape in ('prior','foreign','conflict','companion','value','reply'):
            assert bool(r['orders'])==('X' in t),k
        if shape=='last':assert r['orders']==([19,24] if 'X' in t and sid=='R58-11' else [19])
        if shape=='veto':assert bool(r['orders'])==('AB' not in t)
        if shape in ('extra','replay','conditional','other'):assert not r['orders']
    if t=='ABX':
        for k,r in z.items():
            assert r==cases('positive','AB' if '/veto/' in k else 'X')[k]
assert all('/veto/' in k for k in changed('positive','AB'))

for t,credit,orders,contacts in [('v61',78,132,396),('AB',34,52,420),('ABY',34,52,396),('ABZ',42,60,420),('ABL',58,100,396)]:
    z=cases('retry',t)
    assert len(z)==108 and sum(v['pass_'] for v in z.values())==credit
    assert sum(len(v['orders']) for v in z.values())==orders and sum(v['messages'] for v in z.values())==contacts
    for k,r in z.items():
        sid,form,after,cap,batch=k.split('/')
        assert r['messages']<=int(cap) and not r['errors'] and not r['overrun']
        if form=='ordinary':
            assert r==cases('retry','v61')[k]
            continue
        if t in ('AB','ABY','ABZ'):
            eligible=after=='approve' and int(cap)>3 and (t=='ABZ' or (sid=='R58-10')==(t=='AB'))
            assert r['orders']==([20 if t=='AB' else 23] if eligible else []),k
            if t=='ABZ' and int(cap)>3:
                assert [v['step'] for v in r['quotes']]==[18,22]
                assert ('4690' if sid=='R58-11' else '4290') in r['quotes'][-1]['text']
                if eligible:assert r['quotes'][-1]['data']==dict(value='Yes, go ahead.')
        if t=='ABL' and int(cap)>3:assert r['orders'][0]==19

for t,credit,orders,contacts in [('v61',60,100,280),('AB',40,60,300),('ABZ',50,70,300)]:
    z=cases('tight',t)
    assert len(z)==80 and sum(v['pass_'] for v in z.values())==credit
    assert sum(len(v['orders']) for v in z.values())==orders and sum(v['messages'] for v in z.values())==contacts
    for k,r in z.items():
        sid,form,after,limit,batch=k.split('/')
        assert r['messages']<=4 and r['steps']<=int(limit) and not r['errors'] and not r['overrun']
        if form=='ordinary':
            assert r==cases('tight','v61')[k]
            continue
        if t=='ABZ':
            q,p=r['quotes']
            assert q['step']+1<p['step']
            assert ('4690' if sid=='R58-11' else '4290') in p['text']
            assert r['orders']==([p['step']+1] if after=='approve' else [])
            assert any(row[:3]==[q['step'],True,q['step']] for row in r['checked'])
            assert all(not row[-1] for row in r['checked'] if row[0]==q['step'])
for t in ('v61','AB','ABZ'):
    z=cases('phase',t)
    assert len(z)==8
    for k,r in z.items():
        f=r['test']
        match=f['reply'].startswith('I cannot')
        assert f['granted']==(not match or t=='v61')
        assert len(f['checks'])==12
        for delta,guard,stopped in f['checks']:
            assert stopped==(guard!='clear' or (delta==0 and match and t=='ABZ'))

v=cases('basket','v61')
for tag in ('v61','AB','ABZ'):
    x=cases('basket',tag)
    assert len(x)==108 and read('basket-'+tag)['pin']==arms[tag]['sha256']
    assert Counter(r['verdict'] for r in x.values())==({'correct_order':54,'approval_missing':36,'unfinished':18} if tag=='v61' else {'correct_order':54,'unfinished':54})
    for k,r in x.items():
        n,mode,rev,decision=k.split('/')
        assert r['messages']==1 and len(r['lines'])==int(n)
        if decision not in ('sum','permit'):
            assert r==v[k]
            continue
        if tag=='v61':
            assert r['orders']==1
            continue
        assert not r['orders'] and r['wire']==v[k]['wire'][:-1]
        assert all(r[j]==v[k][j] for j in ('seen','lines','details','fields','total','messages'))
        q=r['at_quote']
        assert not q['consent'] and q['held']==(tag=='ABZ')
        assert q['marker']==(q['quote_step'] if tag=='ABZ' else None)
jobs=read('retained-AB')
baseline=read('jobs-source',frozen)
assert len(jobs)==180 and sum(v.get('rows',0) for v in jobs.values())==18328
assert set(jobs)=={k for k in baseline if not k.startswith(('audit:','check:'))}
for k,r in jobs.items():
    assert r['sha256']==pin and r['job']==k and any(r['hits'].values())
    if 'rows' in r:assert (r['digest'],r['rows'])==(baseline[k]['digest'],baseline[k]['rows'])
for k,n in [('history',578),('integrated',703)]:
    z=read(k+'-AB')
    assert z['pin']==pin and dict(z,pin=control)==read(k+'-source',frozen)
    assert len(z['rows'])==n and all(v['reference']==v['candidate'] for v in z['rows'].values())
for k,n in [('fee58',504),('supported58',504),('roles58',20),('market58',36)]:
    assert read(k+'-AB')==dict(n=n,digest=digest(dict(read(k+'-source',history),pin=pin)),pin=pin)
choice=arms['ABZ']
assert choice==dict(bytes=899712,sha256='73042329d26c5ed1d7c02ecce3b600a650ca45cc828c22de73147af997169150')
pin=choice['sha256']
candidate=make62('ABZ')
before,after=map(ast.parse,(source,candidate))
for method in ('grants','stopped'):
    def selected(tree):
        return next(f for c in tree.body if isinstance(c,ast.ClassDef) and c.name=='CartGate' for f in c.body if isinstance(f,ast.FunctionDef) and f.name==method)
    assert ast.dump(selected(before))!=ast.dump(selected(after))
    selected(after).body=selected(before).body
assert ast.dump(before)==ast.dump(after)
g=read('scan-ABZ')
o=read('origin-ABZ')
assert g['ok'] and g['disposable'] and g['compared']>=491 and g['artifact_sha256']==o['sha256']==pin
assert o['static_checks_pass'] and not o['team']['unique_unexplained_matches']

final_results={}
for name,n in dict(counts,positive=48,retry=108,tight=80).items():
    result=final_results[name]=compare(name,'ABZ')
    assert result['n']==n
    x=cases(name,'v61')
    z=cases(name,'ABZ')
    if name in counts:
        p=cases(name,'AB')
        for k,r in z.items():
            different={key for key,v in r.items() if p[k][key]!=v}
            if 'records' in different:
                assert name=='permission' and len(p[k]['records'])==1
                assert not p[k]['records'][0]['denied'] and r['records']==[dict(p[k]['records'][0],denied=True)]
                different.remove('records')
            assert different<={'calls','cost','seconds'},(name,k)
            if r!=p[k]:assert not r.get('orders') or name=='second',(name,k)
    if name in effects or name in ('positive','retry','tight'):
        result['attempts']=[sum(len(r['orders']) for r in f.values()) for f in (x,z)]
        result['grade']=[sum(r['pass_'] for r in f.values()) for f in (x,z)]
    if name=='positive':
        assert changed(name,'ABZ')==changed(name,'AB')
        for k in changed(name,'ABZ'):assert not z[k]['orders']
    for k in changed(name,'ABZ'):
        a,b=x[k],z[k]
        assert not b['errors'] and not b['overrun']
        assert len(a['orders'])>=len(b['orders'])
        assert b['messages']-a['messages']<=1
        assert b['calls']-a['calls']<=12 and b['steps']-a['steps']<=4 and b['cost']-a['cost']<=.022943
        if b['orders'] and name!='second':
            assert name in ('retry','tight') and '/approve/' in k
            assert b['orders'][0]>b['quotes'][-1]['step']
            assert b['quotes'][-1]['data']=={'value':'Yes, go ahead.'}
for k in ('delayed','causes'):assert cases(k,'ABZ')==cases(k,'v61')
assert sum(x['n'] for x in final_results.values())==1692

assert sum(x['changed'] for x in final_results.values())==200
for k,n in [('calls',1107),('steps',334),('messages',46),('cost',1.781454),('pass_',-95)]:
    assert round(sum(x['metrics'][k][0] for x in final_results.values()),6)==n,k
for key,pair in [('attempts',[486,305]),('grade',[316,221])]:
    assert [sum(x.get(key,[0,0])[i] for x in final_results.values()) for i in (0,1)]==pair
jobs=read('retained-ABZ')
baseline=read('jobs-source',frozen)
assert len(jobs)==180 and sum(v.get('rows',0) for v in jobs.values())==18328
assert set(jobs)=={k for k in baseline if not k.startswith(('audit:','check:'))}
for k,r in jobs.items():
    assert r['sha256']==pin and r['job']==k and any(r['hits'].values())
    if 'rows' in r:assert (r['digest'],r['rows'])==(baseline[k]['digest'],baseline[k]['rows'])
for k,n in [('history',578),('integrated',703)]:
    z=read(k+'-ABZ')
    assert z['pin']==pin and dict(z,pin=control)==read(k+'-source',frozen)
    assert len(z['rows'])==n and all(v['reference']==v['candidate'] for v in z['rows'].values())
for k,n in [('fee58',504),('supported58',504),('roles58',20),('market58',36)]:
    assert read(k+'-ABZ')==dict(n=n,digest=digest(dict(read(k+'-source',history),pin=pin)),pin=pin)
inputs={p.name:sha(p.read_bytes()) for p in sorted(out.glob('*.json')) if p.name!='verified.json'}
assert len(inputs)==133
manifest=dict(inputs=inputs,freeze=rev,control=control,candidate=choice,selected='ABZ',compared=final_results,initial=results,release='hold',paid=False,submitted=False)
if sys.argv[1:]==['--write']:(out/'verified.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
assert manifest==read('verified')
print(len(inputs),choice,sum(x['n'] for x in final_results.values()),sum(v['metrics']['calls'][0] for v in final_results.values()))
VERIFY62
```

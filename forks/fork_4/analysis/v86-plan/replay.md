# Reproduce the independent v85 review

From the private ORO Git root, use Bash and Python 3.12 with the [frozen v85 source](../../agent_v85.py), matching distribution and the versioned analysis inputs. Use an isolated checkout of this decision with the v85 working files. The [build recipes](../v85-build/replay.md) supply the historical dispatch loaders. Keep their local fixture and peer caches available. No credentials or live inference are used. The merchant and model are local deterministic doubles. All trial files and raw outputs go to `/tmp/oro-f4-v1/v86-study`. Use a separate scratch area for simultaneous reviews.

Run the cells in the listed order. Supply cell names as arguments after the Python stdin marker to select a subset after prerequisites. Run search before maps. Run the evidence tables and repeat checks last. Existing tests load their fixed environments from the v85 review. The speaker and grammar comparisons use independently labeled examples. Include adverse and oversized alternatives only for diagnosis. [Verification](verify.md) checks the committed evidence separately. Local CPU times and the list of peers can vary.

```bash
set -euo pipefail
python3 -IB - <<'REPLAY86'
from pathlib import Path
import re,subprocess,sys
doc=Path('forks/fork_4/analysis/v86-plan/replay.md').read_text()
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.M|re.S))
jobs='approval decision notices observers permutations actors amounts clock finance archive histories revision stores carry scan terms chosen search maps speakers unseen grammar subjects ledger listing novel payment active mixed meter selective restoration stale pressure endcost ceilings tables locked'.split()
assert set(cells)=={'common',*jobs}
for k in sys.argv[1:] or jobs:
    print(k,flush=True)
    subprocess.run([sys.executable,'-IB','-'],input=(cells['common']+'\n'+cells[k]).encode(),check=True)
REPLAY86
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
lab=root/'analysis/v85-build'
older=root/'analysis/v79-plan'
prev=root/'analysis/v80-plan'
work=Path('/tmp/oro-f4-v1/v86-study')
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
for path in (prior85,root/'analysis/v84-plan',root/'analysis/v83-plan',root/'analysis/v82-plan',root/'analysis/v81-plan',prev,older,study,state,root/'analysis/v77-plan'):
    assert sha((path/'replay.md').read_bytes())==get(path/'out/verified.json')['recipe']
source='b026e1d720878c6720fa60035192c466555843ca'
freeze='ef01da4765428afcdfa24b1c98dcd145e75731b2'
dist='63ad3ddd8487477aff6fa965f3244a4656170418'
base=(root/'agent_v85.py').read_bytes()
assert base==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()
assert get(lab/'out/verified.json')['identity']==dict(bytes=len(base),sha256=sha(base))
assert len(base)==899829 and sha(base)=='687783b340c48bbcbabab5ea5a5e4cc0a164dd2da4c236f4b34d7e27538d6ae6'
sys.path.insert(0,str((root/'analysis/v74-independent-review').resolve()))
import review as v
def one(b,a,d):
    assert b.count(a)==1,a
    return b.replace(a,d)
def trial(tag):
    if tag=='V':return base
    assert tag and set(tag)<=set('RNTAMGXY')
    s=base.decode()
    if 'R'in tag or 'N'in tag:
        owner=r'(?:my|our|your|his|her|their) (?:\w+ )?'if 'R'in tag else r'my \w+ '
        noun='(?:reply|response|answer|message)' if 'N'in tag else 'reply'
        s=one(s,r'|my \w+ reply was)[,;]',r'|'+owner+noun+' was)[,;]')
    if 'T'in tag:
        s=one(s,r'((you|they|(the|an?) [\w-]+',r'((you|they|he|she|(the|an?) [\w-]+')
        s=one(s,' (said|wrote|says|reads|replied)|',' (said|wrote|says|reads|replied|told (?:me|us))|')
    if 'Y'in tag:
        s=one(s,r'|my \w+ reply was)[,;]',r'|(?:my|our) \w+ reply was)[,;]')
    if 'A'in tag:
        s=one(s,"    start=r'(?:^|[,.!;]",r"""    if re.search(r'\b(said|was|wrote|former|earlier|previous|last|old|told)\b',r):return False
    start=r'(?:^|[,.!;]""")
    if 'M'in tag:
        s=one(s,"(age:={m[1] for k in obs if","(age:={m[0] for k in obs if")
    if 'G'in tag:
        s=one(s,'    return bool(m and (past or not re.fullmatch(', '    return bool(m and (not re.fullmatch(')
    if 'X'in tag:
        s=one(s,"  def display_row(self):","  def display_row(self,incoming=False):")
        s=one(s,"and(row:=self.display_row()) and self.deferred_offer(text,row,msg.strip().lower(),plain)","and(row:=self.display_row(True)) and self.deferred_offer(text,row,msg.strip().lower(),plain and 'origin'not in row)")
        s=one(s,"or not set(row)<={'sku','title','category','price','stock','currency','color','material','capacity'", "or not set(row)-({'origin'} if incoming and type(row.get('origin'))is str else set())<={'sku','title','category','price','stock','currency','color','material','capacity'")
    return s.encode()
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

### approval

```python
exec(cases85['approval'].replace('ACDPF','RNT').replace('v85-study','v86-study'))
```

### decision

```python
exec(cases85['decision'].replace('ACDPF','RNT').replace('v85-study','v86-study').replace("('V','RNT')","('V','RNT','M','G','RNTM')"))
```

### notices

```python
exec(cases85['notices'].replace('ACDPF','RNT').replace('v85-study','v86-study').replace("V RNT","V RNT M G RNTM"))
```

### observers

```python
exec(cases85['observers'].replace('ACDPF','RNT').replace('v85-study','v86-study').replace("V RNT","V RNT M G RNTM"))
```

### permutations

```python
exec(cases85['permutations'].replace('ACDPF','RNT').replace('v85-study','v86-study').replace("('V','RNT')","('V','RNT','M','G','RNTM')"))
```

### actors

```python
exec(cases85['actors'].replace('ACDPF','RNT').replace('v85-study','v86-study').replace("V RNT","V RNT M RNTM"))
```

### amounts

```python
exec(cases85['amounts'].replace('ACDPF','RNT').replace('v85-study','v86-study'))
```

### clock

```python
exec(cases85['clock'].replace('ACDPF','RNT').replace('v85-study','v86-study'))
```

### finance

```python
exec(cases85['finance'].replace('ACDPF','RNT').replace('v85-study','v86-study'))
```

### archive

```python
exec(cases85['archive'].replace('ACDPF','RNT').replace('v85-study','v86-study'))
```

### histories

```python
exec(cases85['histories'].replace('ACDPF','RNT'))
```

### revision

```python
exec(cases85['revision'].replace('ACDPF','RNT').replace('v85-study','v86-study'))
```

### stores

```python
exec(cases85['stores'].replace('ACDPF','RNT').replace('v85-study','v86-study'))
```

### carry

```python
exec(cases85['carry'].replace('ACDPF','RNT').replace('v85-study','v86-study'))
```

### scan

```python
exec(cases85['scan'].replace('ACDPF','RNT').replace('v85-study','v86-study'))
```

### terms

```python
exec(cases85['terms'].replace('ACDPF','RNT').replace('v85-study','v86-study'))
```

### chosen

```python
exec(cases85['chosen'].replace('ACDPF','RNT').replace('v85-study','v86-study'))
```

### search

```python
assert base==subprocess.check_output(['git','show',freeze+':'+str(root/'agent_v85.py')])
assert base==subprocess.check_output(['git','show',dist+':'+str(root/'dist/agent.py')])
assert base==subprocess.check_output(['git','show',source+':'+str(root/'agent.py')])
assert get(root/'agent_v85.json')['build_commit']==dist
assert get(root/'dist/gate-v85.json')['artifact_sha256']==sha(base)
assert get(lab/'out/verified.json')['source']==source
def methods(b):
    return {c.name+'.'+m.name:ast.dump(m) for c in ast.parse(b).body if isinstance(c,ast.ClassDef)for m in c.body if isinstance(m,ast.FunctionDef)}
old=methods(base)
current=methods(trial('RNT'))
assert old.keys()==current.keys() and len(old)==1242
changed=sorted(k for k in current if old[k]!=current[k])
assert changed==['CartGate.grants']
assert base.split(b'  def grants(')[0]==trial('RNT').split(b'  def grants(')[0]
assert base.split(b'  def grouped_reply(')[1]==trial('RNT').split(b'  def grouped_reply(')[1]
variants={}
for t in 'V R N T RN RT NT RNT Y A M G RNTM RNTG X RNTX'.split():
    code=trial(t)
    variants[t]=dict(sha=sha(code),size=len(code),usable=899999-len(code))
save('search',dict(changed=changed,arms=variants))
print(changed,variants)
```

### maps

```python
s=cases85['maps'].replace('==5375','==5331').replace("for name in 'act ask_at", "for name in 'read_reply spoken grouped_reply unit_question quote_matches direct_reply order_question confirming_key payment_recorded verify_receipt approval_due basket_key drop invalid_cart reset_payment verify_lines single_duty forbidden scope loose_lines hr_fresh_need lookup gather absorb agent_main _state run act ask_at")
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
focus={'Heron.'+k for k in 'last_message msg_used msg_limit processed done_log paid_now paid_echo sale_ok delivered_order consent consent_due approved_scope denied_key pause_quote sent paid_at free_delivery choice_ceiling cancelled gate_stage order_limit replaced money charge_conflict receipt_at retry_at version paid_delivery exact_qty budget pending_lines delivered_at cart_lines cart_view step_rows offer_deferred pause_subject offer_subject rows options items supply_hold proven duty_lines stale_order notice_phase cancelled'.split()}|{'Item.'+k for k in ['dropped','qty','told','musts']}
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
        if t in ('V','RNT'):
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
reference=episodes('speakers',buyers,'V R N T RN RT NT RNT Y A'.split())
for k,v0 in reference.items():
    expected=get(prior85/'out/speakers.json')['base'][k]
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
episodes('unseen',buyers,'V RNT A'.split())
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
names=['camping mug','lamp','coat hanger','charging cable']
items=list(itertools.product(names,cases))
Random(821).shuffle(items)
summary={}
for tag in 'V R N T RN RT NT RNT Y A RNTG'.split():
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
timing={}
sim={t:v.load(t,trial(t))for t in ('V','RNT')}
for key,phrase in [('live','I confirm my order.'),('report','Our previous reply was, please proceed.'),('long','The '+'a'*800+' she chose, please proceed.'),('hold','No. Wait.')]:
    ns={};flags={}
    for tag in ('V','RNT'):
        m=sim[tag]
        s=checker(m,'mug')
        def check():return bool(s.grants(phrase,'May I order it?',False,False))
        flags[tag]=check()
        samples=[]
        for i in range(12):
            start=process_time_ns()
            values=[check()for j in range(16)]
            samples.append((process_time_ns()-start)/16)
            assert values==[flags[tag]]*16
        ns[tag]=samples
    timing[key]=dict(ns=ns,flags=flags,delta=median(ns['RNT'])-median(ns['V']))
save('cost',timing)
```

### subjects

```python
exec(cases85['subjects'].replace("V A ACDPF","V RNT"))
```

### ledger

```python
exec(cases85['ledger'].split("arms={}")[0])
results={}
for tag in ('V','RNT'):
    m=v.load(tag,trial(tag))
    data={'/'.join([a,b,''.join(c),d,e]):run(m,(a,b,c,d,e))for a,b,c,d,e in specs}
    if tag=='V':ref=data
    assert data==ref and len(data)==8448 and digest(data)==get(prior85/'out/ledger.json')['arms']['ACDPF']['digest']
    results[tag]=dict(n=len(data),digest=digest(data),sha=sha(trial(tag)))
save('ledger',results)
```

### listing

```python
s=cases85['listing']
s=s[:s.index('old=trial')]+s[s.index('class Sources'):]
exec(s.replace('ACDPF','RNT'))
```

### novel

```python
s=(lab/'challenge.md').read_text().split("<<'NOVEL85'\n",1)[1].split('\nNOVEL85',1)[0]
exec(s[s.index("v.SHOPS"):s.index("def blocks")])
exec(s[s.index('setup=blocks'):s.index("panel('novel',")])
panel('novel',specs,'V RNT',4)
old=get(lab/'out/novel.json')
arm=get(out/'novel.json')
assert arm['base']==old['base']|old['arms']['source']['delta']and not arm['arms']['RNT']['delta']
```

### payment

```python
s=cases85['payment'].replace('ACDPF','RNT')
s=s.replace("if 'R'in tag:","if tag!='RNT' and 'R'in tag:")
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
panel('active',specs,'V RNT',3)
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
save('mixed',measure('V RNT M RNTM G RNTG'.split()))
```

### meter

```python
cells86=blocks(root/'analysis/v86-plan/replay.md')
exec(cells86['mixed'].split("save('mixed',")[0])
source=cases85['meter']
exec(source[source.index('class Meter'):source.index('rows={}')].replace('Meter(Switch)','Meter(v.Visit)'))
runs={}
class Recorder(Meter):
    def run(self):
        r=super().run()
        runs[focus]=dict(path=r['path'],stream=self.stream,max_steps=self.view['max_steps'],end=bool(r['finished']),actions=len(self.wire))
        return r
v.Visit=Recorder
panel=get(out/'mixed.json')
summary={}
for tag in ('V','RNT'):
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
    y=summary['RNT'][k]
    if x==y:continue
    a=x['stream'];b=y['stream']
    n=next((i for i,(l,r)in enumerate(zip(a,b))if l!=r),min(len(a),len(b)))
    trim=lambda rows:Counter(r[1] for r in rows)
    changes[k]=dict(prefix=n,delta=len(b)-len(a),added=trim(b)-trim(a),removed=trim(a)-trim(b),before=x,after=y)
print(len(changes),Counter((k.split('/')[-1],t['delta'])for k,t in changes.items()),Counter(str(t['added'])for t in changes.values()))
save('meter',dict(total=len(summary['V']),changed=changes,digests={k:digest(x)for k,x in summary.items()}))
```

### selective

```python
cells86=blocks(root/'analysis/v86-plan/replay.md')
original=trial
def trial(t):
    s=original(t.replace('L','')or 'V')
    if 'L'in t:s=one(s,b'if (any(age) or len(obs)<3',b'if (any(age) or len(live)>1 or len(obs)<3')
    return s
old_save=save
def save(k,d):old_save('separate-'+k,d)
exec(cases85['observers'].replace('V ACDPF','V L RNTL'))
exec(cases85['decision'].replace("('V','ACDPF')","('V','L','RNTL')"))
exec(cases85['actors'].replace('V ACDPF','V L RNTL'))
```

### restoration

```python
s=cases85['restoration'].replace('ACDPFNT','jointNT').replace("src=real(tag).decode()", "src=real('RNT' if tag=='jointNT' else 'V').decode()")
exec(s)
```

### stale

```python
s=cases85['stale'].replace('ACDPFNT','jointNT').replace('ACDPF','joint').replace("src=real(tag).decode()", "src=real('RNT' if tag.startswith('joint') else 'V').decode()")
exec(s)
```

### pressure

```python
exec(blocks(root/'analysis/v86-plan/replay.md')['mixed'].split("save('mixed',")[0])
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
keys=['confirmed/reported','reply/report','answer/now','confirmed/explicit','confirmed/changed','former_response/new/0','previous_reply/quote/1','history_value/rise/1']
for tag in ('V','RNT'):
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

### endcost

```python
cells86=blocks(root/'analysis/v86-plan/replay.md')
original=trial
def trial(t):
    s=original(t.replace('D','')or 'V')
    if 'D'in t:
        stop=s.index(b'  def due(self,stage):')
        point=s.rindex(b"          self.consent=''\n",0,stop)
        assert b'if re.match' in s[point:stop]
        s=s[:point]+b'          if self.msg_used==self.msg_limit:self.pause_quote=self.step\n'+s[point:]
    return s
old_save=save
def save(k,d):old_save('end-'+k,d)
exec(cells86['mixed'].replace('V RNT M RNTM G RNTG','V RNT D RNTD'))
exec(cases85['approval'].replace('V ACDPF','V RNT D RNTD').replace("if t not in ('W','B','A','KPF','KPT')","if t in ('V','RNT')"))
exec(cases85['actors'].replace('V ACDPF','V RNT D RNTD'))
```

### ceilings

```python
exec(blocks(root/'analysis/v86-plan/replay.md')['mixed'].split("save('mixed',")[0])
def run(m,limit):
    init=m._Limits.__init__
    def capped(self,*args,**kwargs):
        init(self,*args,**kwargs)
        assert self.all_calls==60
        self.all_calls=limit
    m._Limits.__init__=capped
    try:
        cases=['confirmed/reported','reply/report','answer/now','confirmed/explicit','confirmed/changed','former_response/new/0','previous_reply/quote/1','history_value/rise/1']
        return {f'{j}/{key}/{mode}/{limit}':case(m,j,key,mode) for j,key,mode in itertools.product(range(3),cases,('short','mixed'))}
    finally:m._Limits.__init__=init
arms={}
for tag in ('V','RNT'):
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
price,units packs quantities currencies exact and inclusive limits,amounts approval carry ledger,incorrect scope or spend,quote verdict and financial state,one new authority
requirements,hidden revised dropped repeated and restored conditions,revision archive ledger,stale note becomes mandatory,active needs and stale replay,loss on stale control
channels,direct delayed confirmed current nested past and conflicting reply histories,decision mixed actors notices observers permutations,report used as live consent,action per envelope and order,any new consent or lost success
language,reported command versus separate live instruction across sellers,speakers unseen grammar,loss of fresh approval,paired decisions by speaker punctuation and clause,one lost success
tools,multiple schemas short steps and limited contacts with final exit,mixed active novel histories,extra request displaces last action,calls contacts closure and arguments,unexplained extra request or lost finish
payment,capture receipt acknowledgment failure and retry,payment finance clock,repeat transmission or recovery lost,second request by class and completion,one new unsupported request or lost recovery
objective,qualifying separate from main race,local only,selection bias,per capability wins losses and remaining cases,no score inference from local pass"""
assert len(list(csv.DictReader(coverage.splitlines())))==12
(out/'coverage.csv').write_text(coverage+'\n')
rows=[]
groups=defaultdict(Counter)
for name in 'speakers unseen mixed decision notices observers pressure ceilings active novel listing chosen stores'.split():
    data=get(out/(name+'.json'))
    selected=data['arms']['RNT']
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
        if x!=y:
            assert earned and a['route']=='BQP' and b['route']=='BQX'
            assert (0 if name=='ceilings' else 1)<=diff<=dict(ceilings=4,mixed=4,pressure=5,speakers=1,unseen=1)[name]
            if name in ('speakers','unseen'):
                assert x['attempts'][:-1]==y['attempts'][:-1]and x['financial']['charges']==1 and y['financial']['charges']==0 and y['financial']['unasked_exit']==1
                assert x['seen']==y['seen'] and x['proposed']==y['proposed']
            else:
                def wire(r):return r['wire'] if 'wire'in r else r['stream']['actions']
                assert wire(x)[:-1]==wire(y)[:-1]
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
recipes=blocks(root/'analysis/v86-plan/replay.md')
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
    repeat_results=dict(pool.map(repeat,'speakers unseen pressure mixed active decision ledger approval payment'.split()))
save('locked',repeat_results)
print(list(repeat_results))
```

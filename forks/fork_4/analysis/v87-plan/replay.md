# Reproduce the independent v86 review

From the private ORO Git root, use Bash and Python 3.12 with the [frozen v86 source](../../agent_v86.py), matching distribution and the versioned analysis inputs. Use an isolated checkout of this decision with the v86 working files. The [build recipes](../v86-build/replay.md) supply the historical dispatch loaders. Keep their local fixture and peer caches available. No credentials or live inference are used. The merchant and model are local deterministic doubles. All trial files and raw outputs go to `/tmp/oro-f4-v1/v87-final`. Use a separate scratch area for simultaneous reviews.

Run the cells in the listed order. Supply cell names as arguments after the Python stdin marker to select a subset after prerequisites. Run search before maps. Run the evidence tables and repeat checks last. Existing tests load their fixed environments from the v86 review. The shopper and notification examples include negative and positive controls. Include adverse and oversized alternatives only for diagnosis. [Verification](verify.md) checks the committed evidence separately. Local CPU times and the list of peers can vary.

```bash
set -euo pipefail
python3 -IB - <<'REPLAY87'
from pathlib import Path
import re,subprocess,sys
doc=Path('forks/fork_4/analysis/v87-plan/replay.md').read_text()
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.M|re.S))
jobs='approval decision notices observers permutations actors amounts clock finance archive histories revision stores carry scan terms chosen search maps speakers unseen subjects ledger listing novel payment active mixed restoration stale grammar attribution clashes cross meter ceilings pressure state cost reporting endpoints recovery tables locked'.split()
assert set(cells)=={'common',*jobs}
for k in sys.argv[1:] or jobs:
    print(k,flush=True)
    subprocess.run([sys.executable,'-IB','-'],input=(cells['common']+'\n'+cells[k]).encode(),check=True)
REPLAY87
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
lab=root/'analysis/v86-build'
older=root/'analysis/v79-plan'
prev=root/'analysis/v80-plan'
work=Path('/tmp/oro-f4-v1/v87-final')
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
for path in (prior86,prior85,root/'analysis/v84-plan',root/'analysis/v83-plan',root/'analysis/v82-plan',root/'analysis/v81-plan',prev,older,study,state,root/'analysis/v77-plan'):
    assert sha((path/'replay.md').read_bytes())==get(path/'out/verified.json')['recipe']
source='eaba08a1ccacd1cd43d636004d3a21b50440c981'
freeze='fc18addd33a1292e3e8c85097112451cb7132de3'
dist='191014042141fe0d007d0af11f5235ab72a843e6'
base=(root/'agent_v86.py').read_bytes()
assert base==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()
assert get(lab/'out/verified.json')['identity']==dict(bytes=len(base),sha256=sha(base))
assert len(base)==899911 and sha(base)=='7c8fa96629d158a3b7658cfefad239d4ac970e0f7ecc86138fc7540489011356'
sys.path.insert(0,str((root/'analysis/v74-independent-review').resolve()))
import review as v
def one(b,a,d):
    assert b.count(a)==1,a
    return b.replace(a,d)
def trial(tag):
    if tag=='V':return base
    assert tag and set(tag)<=set('ABHCFWMLURDPJKZQS')
    src=base.decode()
    left=src.index('  def message_evidence(')
    right=src.index('  def due(self,stage):',left)
    body=src[left:right]
    if 'M' in tag:body=one(body,'(age:={m[1]','(age:={m[0]')
    if 'L' in tag:body=one(body,'if (any(age) or','if (any(age) or len(live)>1 or')
    stop=[]
    if 'H' in tag:stop.append('(?:please )?(?:no|wait|stop|hold off)')
    if 'C' in tag:stop.append('cancel (?:this |my |the )?order')
    if 'R' in tag:stop.append('i withdraw my approval')
    if 'D' in tag:stop.append('wait for (?:a confirmation|the new amount)')
    if 'F' in tag:stop.append('only if (?:shipping|delivery) is free')
    if 'W' in tag:stop.append('(?:no|wait|hold|only if|cancel).*')
    if stop:
        head='len(live)>1 and ' if 'U' not in tag else ''
        if 'P'in tag or 'S'in tag:head=''
        if 'Q'in tag:head+='words in live and '
        predicate=head+"any(type(v)==str and re.fullmatch('(?:"+'|'.join(stop)+")[.!]?',v.strip(),re.I)for v in live) or "
        if 'P'in tag:predicate=predicate[:-4]+' and any(type(v)==str and self.grants(v,text)for v in live) or '
        if 'S'in tag:predicate=predicate[:-4].replace('(?:','(')+' and any(type(v)==str and self.direct_reply(v.strip().lower())for v in live) or '
        body=one(body,'if (any(age) or ','if (any(age) or '+predicate)
    aliases=[]
    if 'A' in tag:
        assert body.count('isinstance(obs,dict)')==7
        body=body.replace('isinstance(obs,dict)','is_d')
        aliases.append(('is_d','isinstance(obs,dict)'))
    if 'B' in tag:
        assert body.count('re.fullmatch')==(13 if stop else 12)
        body=body.replace('re.fullmatch','rx')
        aliases.append(('rx','re.fullmatch'))
    if aliases:
        body=one(body,'    self.last_message=None','    '+','.join(k for k,v in aliases)+'='+','.join(v for k,v in aliases)+'\n    self.last_message=None')
    src=src[:left]+body+src[right:]
    if 'J'in tag:src=one(src,r'|my \w+ message) (said',r'|my \w+ message|(?:my|our|your|their) [\w-]+) (said')
    if 'K'in tag:src=one(src,r'|told (?:me|us))|(?:my',r'|told (?:me|us))(?: (?:earlier|yesterday|today|last night))?|(?:my')
    if 'Z'in tag:src=one(src,'(?:reply|response|answer|message) was)[,;]', '(?:(?:reply|response|answer|message) was|(?:replies|responses|answers|messages) were))[,;]')
    return src.encode()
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
exec(cases85['approval'].replace('ACDPF','ABHCRDS').replace('v85-study','v87-final'))
```

### decision

```python
exec(cases85['decision'].replace('ACDPF','ABHCRDS').replace('v85-study','v87-final').replace("('V','ABHCRDS')","('V','ABHCRDS','M','L','ABW')"))
```

### notices

```python
exec(cases85['notices'].replace('ACDPF','ABHCRDS').replace('v85-study','v87-final').replace("V ABHCRDS","V ABHCRDS M L ABW"))
```

### observers

```python
exec(cases85['observers'].replace('ACDPF','ABHCRDS').replace('v85-study','v87-final').replace("V ABHCRDS","V ABHCRDS M L ABW"))
```

### permutations

```python
exec(cases85['permutations'].replace('ACDPF','ABHCRDS').replace('v85-study','v87-final').replace("('V','ABHCRDS')","('V','ABHCRDS','M','L','ABW')"))
```

### actors

```python
exec(cases85['actors'].replace('ACDPF','ABHCRDS').replace('v85-study','v87-final').replace("V ABHCRDS","V ABHCRDS M L ABW"))
```

### amounts

```python
exec(cases85['amounts'].replace('ACDPF','ABHCRDS').replace('v85-study','v87-final'))
```

### clock

```python
exec(cases85['clock'].replace('ACDPF','ABHCRDS').replace('v85-study','v87-final'))
```

### finance

```python
exec(cases85['finance'].replace('ACDPF','ABHCRDS').replace('v85-study','v87-final'))
```

### archive

```python
exec(cases85['archive'].replace('ACDPF','ABHCRDS').replace('v85-study','v87-final'))
```

### histories

```python
exec(cases85['histories'].replace('ACDPF','ABHCRDS'))
```

### revision

```python
exec(cases85['revision'].replace('ACDPF','ABHCRDS').replace('v85-study','v87-final'))
```

### stores

```python
exec(cases85['stores'].replace('ACDPF','ABHCRDS').replace('v85-study','v87-final'))
```

### carry

```python
exec(cases85['carry'].replace('ACDPF','ABHCRDS').replace('v85-study','v87-final'))
```

### scan

```python
exec(cases85['scan'].replace('ACDPF','ABHCRDS').replace('v85-study','v87-final'))
```

### terms

```python
exec(cases85['terms'].replace('ACDPF','ABHCRDS').replace('v85-study','v87-final'))
```

### chosen

```python
exec(cases85['chosen'].replace('ACDPF','ABHCRDS').replace('v85-study','v87-final'))
```

### search

```python
assert base==subprocess.check_output(['git','show',freeze+':'+str(root/'agent_v86.py')])
assert base==subprocess.check_output(['git','show',dist+':'+str(root/'dist/agent.py')])
assert base==subprocess.check_output(['git','show',source+':'+str(root/'agent.py')])
assert get(root/'agent_v86.json')['build_commit']==dist
assert get(root/'dist/gate-v86.json')['artifact_sha256']==sha(base)
assert get(lab/'out/verified.json')['source']==source
def methods(b):
    return {c.name+'.'+m.name:ast.dump(m) for c in ast.parse(b).body if isinstance(c,ast.ClassDef)for m in c.body if isinstance(m,ast.FunctionDef)}
old=methods(base)
current=methods(trial('ABHCRDS'))
assert old.keys()==current.keys() and len(old)==1242
changed=sorted(k for k in current if old[k]!=current[k])
assert changed==['CartGate.message_evidence']
assert base.split(b'  def message_evidence(')[0]==trial('ABHCRDS').split(b'  def message_evidence(')[0]
assert base.split(b'  def due(self,stage):')[1]==trial('ABHCRDS').split(b'  def due(self,stage):')[1]
variants={}
for t in 'V A B AB H C R D F ABH ABC ABR ABD ABF ABHC ABHCR ABHCRD ABHCRDF ABHCRDU ABHCRP ABHCRDP ABHCRDQ ABHCRDS ABHCRDFS HCRDS ABHS ABCS ABRS ABDS ABHCS ABHCRS ABHP ABCP ABRP ABDP ABHCP ABW M L HCRD J K Z JKZ ABJKZ ABHCRDSJKZ'.split():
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
focus={'Heron.'+k for k in 'cancel_at received confirming_key told_key trace stop_key _once last_message msg_used msg_limit processed done_log paid_now paid_echo sale_ok delivered_order consent consent_due approved_scope denied_key pause_quote sent paid_at free_delivery choice_ceiling cancelled gate_stage order_limit replaced money charge_conflict receipt_at retry_at version paid_delivery exact_qty budget pending_lines delivered_at cart_lines cart_view step_rows offer_deferred pause_subject offer_subject rows options items supply_hold proven duty_lines stale_order notice_phase cancelled'.split()}|{'Item.'+k for k in ['dropped','qty','told','musts']}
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
        if t in ('V','ABHCRDS'):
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
reference=episodes('speakers',buyers,'V ABHCRDS'.split())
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
episodes('unseen',buyers,'V ABHCRDS'.split())
```

### subjects

```python
exec(cases85['subjects'].replace("V A ACDPF","V ABHCRDS"))
```

### ledger

```python
exec(cases85['ledger'].split("arms={}")[0])
results={}
for tag in ('V','ABHCRDS'):
    m=v.load(tag,trial(tag))
    data={'/'.join([a,b,''.join(c),d,e]):run(m,(a,b,c,d,e))for a,b,c,d,e in specs}
    if tag=='V':ref=data
    assert data==ref and len(data)==8448 and digest(data)==get(prior85/'out/ledger.json')['arms']['ACDPF']['digest']
    results[tag]=dict(n=len(data),digest=digest(data),sha=sha(trial(tag)))
save('ledger',results)
```

### listing

```python
exec(cases85['listing'].replace('ACDPF','ABHCRDS'))
```

### novel

```python
s=(lab/'challenge.md').read_text().split("<<'NOVEL86'\n",1)[1].split('\nNOVEL86',1)[0]
exec(s[s.index("v.SHOPS"):s.index("def blocks")])
exec(s[s.index('setup=blocks'):s.index("panel('novel',")])
panel('novel',specs,'V ABHCRDS',4)
old=get(lab/'out/novel.json')
arm=get(out/'novel.json')
assert arm['base']==old['base']|old['arms']['source']['delta']and not arm['arms']['ABHCRDS']['delta']
```

### payment

```python
s=cases85['payment'].replace('ACDPF','ABHCRDS')
s=s.replace("if 'R'in tag:","if tag!='ABHCRDS' and 'R'in tag:")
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
panel('active',specs,'V ABHCRDS',3)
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
save('mixed',measure('V ABHCRDS'.split()))
```

### restoration

```python
s=cases85['restoration'].replace('ACDPFNT','jointNT').replace("src=real(tag).decode()", "src=real('ABHCRDS' if tag=='jointNT' else 'V').decode()")
exec(s)
```

### stale

```python
s=cases85['stale'].replace('ACDPFNT','jointNT').replace('ACDPF','joint').replace("src=real(tag).decode()", "src=real('ABHCRDS' if tag.startswith('joint') else 'V').decode()")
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
names=['camping mug','lamp','coat hanger','charging cable']
items=list(itertools.product(names,cases))
Random(821).shuffle(items)
summary={}
for tag in 'V ABHCRDS JKZ ABHCRDSJKZ'.split():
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
s=(lab/'challenge.md').read_text().split("<<'FRESH86'\n",1)[1]
exec(s[s.index("v.SHOPS"):s.index('result={}')].replace('def pack(', 'def content(').replace('sha(pack(body))','sha(content(body))'))
result={}
for tag in ('V','ABHCRDS','JKZ','ABHCRDSJKZ'):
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
prior=get(lab/'out/attribution.json')
assert ref==prior['base']|prior['arms']['source']['delta']
save('attribution',dict(arms=result,base=ref,forms=forms,shops=v.SHOPS))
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
save('clashes',measure('V AB ABHCRD ABHCRDP ABHCRDQ ABHCRDS ABHCRDFS ABHCRDU ABW'.split()))
```

### cross

```python
exec(blocks(root/'analysis/v87-plan/replay.md')['clashes'].split("save('clashes',")[0])
forms={k:forms[k] for k in 'wait no hold cancel withdraw amount confirm status proxyWithMetadata companion answer condition unequal sideEffect negativeContext'.split()}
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
small('V A B AB H C R D F ABH ABC ABR ABD ABF ABHP ABCP ABRP ABDP ABHCP ABHC ABHCR ABHCRD ABHCRP ABHCRDP ABHCRDQ ABHCRDS HCRDS ABHS ABCS ABRS ABDS ABHCS ABHCRS ABHCRDFS ABW M L'.split())
```

### meter

```python
study_cells=blocks(root/'analysis/v87-plan/replay.md')
exec(study_cells['clashes'].split("save('clashes',")[0])
source=cases85['meter']
exec(source[source.index('class Meter'):source.index('rows={}')].replace('Meter(Switch)','Meter(v.Visit)'))
runs={}
class Recorder(Meter):
    def run(self):
        r=super().run()
        runs[focus]=dict(path=r['path'],stream=self.stream,max_steps=self.view['max_steps'],end=bool(r['finished']),actions=len(self.wire))
        return r
v.Visit=Recorder
panel=get(out/'clashes.json')
summary={}
for tag in ('V','ABHCRDS'):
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
    y=summary['ABHCRDS'][k]
    if x==y:continue
    a=x['stream'];b=y['stream']
    n=next((i for i,(l,r)in enumerate(zip(a,b))if l!=r),min(len(a),len(b)))
    trim=lambda rows:Counter(r[1] for r in rows)
    changes[k]=dict(prefix=n,delta=len(b)-len(a),added=trim(b)-trim(a),removed=trim(a)-trim(b),before=x,after=y)
print(len(changes),Counter((k.split('/')[-1],t['delta'])for k,t in changes.items()),Counter(str(t['added'])for t in changes.values()))
save('meter',dict(total=len(summary['V']),changed=changes,digests={k:digest(x)for k,x in summary.items()}))
```

### ceilings

```python
exec(blocks(root/'analysis/v87-plan/replay.md')['clashes'].split("save('clashes',")[0])
def run(m,limit):
    init=m._Limits.__init__
    def capped(self,*args,**kwargs):
        init(self,*args,**kwargs)
        assert self.all_calls==60
        self.all_calls=limit
    m._Limits.__init__=capped
    try:
        cases=['wait','withdraw','cancel','amount','proxyWithMetadata','answer','brand','true_quote']
        return {f'{j}/{key}/{mode}/{limit}':case(m,j,key,mode) for j,key,mode in itertools.product(range(3),cases,('short','mixed'))}
    finally:m._Limits.__init__=init
arms={}
for tag in ('V','ABHCRDS'):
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
exec(blocks(root/'analysis/v87-plan/replay.md')['clashes'].split("save('clashes',")[0])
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
keys=['wait','withdraw','cancel','amount','proxyWithMetadata','answer','brand','true_quote']
for tag in ('V','ABHCRDS'):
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

### state

```python
exec(blocks(root/'analysis/v87-plan/replay.md')['clashes'].split("save('clashes',")[0])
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
data={tag:run(tag) for tag in ('V','AB','ABHCRD','ABHCRDP','ABHCRDQ','ABHCRDS')}
assert data['V']==data['AB']
save('state',data)
for k,x in data['V'].items():
    y=data['ABHCRDS'][k]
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
save('handoff',measure('V ABHCRDS'.split()))
```

### cost

```python
from statistics import median
from time import process_time_ns
exec(blocks(root/'analysis/v87-plan/replay.md')['clashes'].split("save('clashes',")[0])
def run(tag):
    m=v.load(tag,trial(tag))
    seen={}
    orig=m.CartGate.message_evidence
    def watch(self,q,obs,direct,current,delivery):
        for focus in ('wait','answer','brand','proxyWithMetadata','cancel','too_many','nested','sideEffect','long'):
            if focus=='long':msg=dict(history_reply=good,current_reply=good,message='Please wait '+'a'*2000)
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
a,b=run('V'),run('ABHCRDS')
results={k:dict(ns={'V':a[k]['ns'],'ABHCRDS':b[k]['ns']},flags={'V':a[k]['flags'],'ABHCRDS':b[k]['flags']},delta=median(b[k]['ns'])-median(a[k]['ns']))for k in a}
save('cost',results)
for k,r in results.items():print(k,r['delta'],r['flags'])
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
save('reporting',measure('V J K Z JKZ ABHCRDS ABHCRDSJKZ'.split()))
```

### endpoints

```python
s=(lab/'properties.md').read_text().split("<<'ENDPOINTS82'\n",1)[1]
scope=dict(v=v,itertools=itertools,copy=copy)
exec(s[s.index("v.SHOPS"):s.index('arms={}')],scope)
forms=scope['forms']
arms={}
for tag in ('V','ABHCRD','ABHCRDP','ABHCRDQ','ABHCRDS','M'):
    m=v.load(tag,trial(tag))
    data={'/'.join(map(str,c)):scope['one'](m,*c)for c in scope['cases']}
    if tag=='V':
        ref=data
        prior=get(lab/'out/endpoints.json')
        assert ref==prior['base']|prior['arms']['source']['delta']
    d={k:r for k,r in data.items() if r!=ref[k]}
    loss=sorted(k for k in d if ref[k]['ok']and not d[k]['ok'])
    gain=sorted(k for k in d if d[k]['ok']and not ref[k]['ok'])
    arms[tag]=dict(sha=sha(trial(tag)),delta=d,loss=loss,gain=gain,stats=scope['stats'](data))
    print(tag,arms[tag]['stats'],len(d),len(gain))
save('endpoints',dict(arms=arms,base=ref,forms={k:[a,b,list(c.items())]for k,(a,b,c) in forms.items()}))
```

### recovery

```python
study_cells=blocks(root/'analysis/v87-plan/replay.md')
exec(study_cells['clashes'].split("save('clashes',")[0])
panel=get(out/'handoff.json')
forms={k:(want,dict(pairs))for k,(want,pairs)in panel['forms'].items()}
mtr=study_cells['meter']
exec(mtr[mtr.index("source=cases85"):].replace("out/'clashes.json'","out/'handoff.json'").replace("save('meter',","save('recovery',"))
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
channels,direct delayed confirmed current nested past and conflicting reply histories,decision mixed actors notices observers permutations clashes attribution handoff,report used as live consent,action per envelope and order,any new consent or lost success
language,current and archived voices beside holds and merchant notices,speakers unseen grammar cross,loss of fresh approval,paired decisions by speaker punctuation and clause,one lost success
tools,multiple schemas short steps and limited contacts with final exit,mixed active novel histories,extra request displaces last action,calls contacts closure and arguments,unexplained extra request or lost finish
payment,capture receipt acknowledgment failure and retry,payment finance clock,repeat transmission or recovery lost,second request by class and completion,one new unsupported request or lost recovery
objective,qualifying separate from main race,local only,selection bias,per capability wins losses and remaining cases,no score inference from local pass"""
assert len(list(csv.DictReader(coverage.splitlines())))==12
(out/'coverage.csv').write_text(coverage+'\n')
rows=[]
groups=defaultdict(Counter)
for name in 'speakers unseen mixed decision notices observers pressure ceilings active novel listing chosen stores attribution clashes permutations endpoints reporting handoff'.split():
    data=get(out/(name+'.json'))
    selected=data['arms']['ABHCRDS']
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
            assert name=='handoff' and k.split('/')[1]=='two_live-reverse'
            assert a['ok'] and a['route']=='BQX' and diff==-1 and dict(a,calls=b['calls'])==b
            assert dict(x,calls=y['calls'])==y,(name,k,a,b)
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
recipes=blocks(root/'analysis/v87-plan/replay.md')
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
    repeat_results=dict(pool.map(repeat,'speakers pressure clashes mixed decision ledger approval payment attribution'.split()))
save('locked',repeat_results)
print(list(repeat_results))
```

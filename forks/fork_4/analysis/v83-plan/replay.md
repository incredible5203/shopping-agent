# Reproduce the post-freeze investigation

Use Bash and isolated Python 3.12 from the private ORO Git root, a clean [v82 checkout](../../agent_v82.json), this recipe and fresh scratch space. Only temporary trials are built. No live agent, shop, external model or order service is called. The measurements retain the grade attached to each fixture. After inspection these cases are development controls.

Run the cells below from this document. Optional arguments after the Python standard input marker select jobs. The comparison for the two historical dispatch suites reuses the setup block from the [physical verification](../v82-build/replay.md#environment). Scan checks TKRDWAG. The independent shop panel uses the pinned candidate. The scoring tables and five locked reruns come last. The diagnostic arms reproduce ineligible larger alternatives only in memory. All released sizes must be below 900,000 bytes. Record the current peer inventory and timings on a new run. Only the local temporary directory receives the raw outputs. The [verification recipe](verify.md) checks the recorded evidence independently.

```bash
set -euo pipefail
python3 -IB - <<'REPLAY83'
from pathlib import Path
import re,subprocess,sys
doc=Path('forks/fork_4/analysis/v83-plan/replay.md').read_text()
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.M|re.S))
jobs='direct conversation chosen search scan limits terms subjects holdout envelopes approval decision notices permutations observers actors amounts clock finance archive revision stores carry tables locked'.split()
assert set(cells)=={'common',*jobs}
for k in sys.argv[1:] or jobs:
    print(k,flush=True)
    subprocess.run([sys.executable,'-IB','-'],input=(cells['common']+'\n'+cells[k]).encode(),check=True)
REPLAY83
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
lab=root/'analysis/v82-build'
older=root/'analysis/v79-plan'
prev=root/'analysis/v80-plan'
work=Path('/tmp/oro-f4-v1/v83-study')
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
for path in (root/'analysis/v82-plan',root/'analysis/v81-plan',prev,older,study,state,root/'analysis/v77-plan'):
    assert sha((path/'replay.md').read_bytes())==get(path/'out/verified.json')['recipe']
source='d32ea0d91c0477ac27b1781e24acaf60bec9e920'
freeze='73395748d20f7d65c6318ba558ae028209049623'
dist='eab28ec77e5f6bf328c8a86cdd693c683905d277'
base=(root/'agent_v82.py').read_bytes()
assert base==subprocess.check_output(['git','show',freeze+':'+str(root/'agent_v82.py')])
assert base==subprocess.check_output(['git','show',dist+':'+str(root/'dist/agent.py')])
assert base==(root/'agent.py').read_bytes()
assert get(lab/'out/verified.json')['identity']==dict(bytes=len(base),sha256=sha(base))
assert base==(root/'dist/agent.py').read_bytes()==subprocess.check_output(['git','show',source+':'+str(root/'agent.py')])
assert len(base)==899999 and sha(base)=='c51293bcd7ae3752fc8815c9e5069848e77e2e9a846cc99672d99f7d5a2dbfef'
sys.path.insert(0,str((root/'analysis/v74-independent-review').resolve()))
import review as v
def one(b,a,d):
    assert b.count(a)==1,a
    return b.replace(a,d)
def trial(tag):
    src=base.decode()
    start=src.index('  def deferred_offer(')
    tail=src.index('  def display_row(',start)
    s=src[start:tail]
    if 'H'in tag:s=one(s,"    if 'finished' in self.view:return False\n","")
    if 'T'in tag:
        term="re.escape(row['title'].lower())"
        assert s.count(term)==7
        s=s.replace(term,'title')
        s=one(s,"    if re.fullmatch(r'(?:no[,!.]? )?", "    title="+term+"\n    if re.fullmatch(r'(?:no[,!.]? )?")
    if 'K'in tag:
        s=one(s,"    if re.fullmatch(r'(?:(?:i found","    if not re.fullmatch(r'(?:(?:i found")
        s=one(s,"text.strip(),re.I):\n      self.offer_subject=(self.msg_used,key)\n    elif (getattr", "text.strip(),re.I) and (getattr")
        s=one(s,"    else:self.offer_subject=","    self.offer_subject=")
    phrase='(?:can|could|may) (?:we|i) decide (?:tomorrow|later|next week)'
    opts=['decide (?:tomorrow|later|next week)']
    if 'R'in tag:opts+=['sleep on it','think it over']
    add=[]
    if 'D'in tag:add+=['(?:we|i) should decide (?:tomorrow|later|next week)']
    if 'W'in tag:add+=['(?:can|could) this wait until i get paid']
    if 'A'in tag:add+=['let me see a different design']
    if 'G'in tag:
        assert 'A'in tag
        add[-1]='(?:let me|could i) see (?:a different|another) (?:design|style)'
    if 'B'in tag:add+=['.*(?:later|tomorrow|next week|think it over|sleep on it|different design).*']
    choice='(?:can|could|may) (?:we|i) (?:'+'|'.join(opts)+')' if len(opts)>1 else phrase
    s=one(s,phrase,'|'.join([choice]+add))
    src=src[:start]+s+src[tail:]
    if 'X'in tag:
        src=one(src,"and data['observation']==dict(reply=self.last_message)\n          and(row:=self.display_row())","and data['observation'] in (dict(reply=self.last_message),dict(answer=self.last_message),dict(response=self.last_message),dict(reply=self.last_message,delivered=True))\n          and(row:=self.display_row())")
    if 'Z'in tag:
        guard="live[1:]and any(re.match('current|actual|live|new|active',k,re.I)for k in obs)and not any(re.search('message|value',k,re.I)for k in obs)"
        src=one(src,'if (any(age) or len(obs)<3','if (any(age) or '+guard+' or len(obs)<3')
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

### direct

```python
from time import process_time_ns
from statistics import median
from random import Random
tags='V T K TK TKR TKD TKW TKA TKAG TKB TKRDWA TKRDWAG'.split()
names=['vessel','leather tool roll','board','tea strainer']
forms={
 'sleep':(False,'could i sleep on it?'),'think':(False,'may we think it over?'),
 'tomorrow':(False,'we should decide tomorrow.'),'later':(False,'i should decide later!'),
 'money':(False,'could this wait until i get paid?'),'design':(False,'let me see a different design.'),
 'style':(False,'could i see another style?'),'variant':(False,'let me see another design.'),
 'date':(False,'can i decide next week?'),'until':(False,'please wait until monday.'),
 'size':(False,'could you get me a smaller {name} instead?'),'recolor':(False,'please choose the red {name} instead.'),
 'clash':(False,'no. the green {name} would clash with my couch.'),
 'go':(True,'yes, please get it.'),'quoted':(True,'you wrote, "could i sleep on it?" order this one.'),
 'subject':(True,'let me see another design tomorrow. please get this one now.'),
 'delivery':(True,'please order it, i can wait for delivery.'),
 'conditional':(True,'i thought i should decide later. i have decided to buy this one.'),
 'retire':(True,'can you deliver tomorrow? please order it.'),
 'same':(True,'please pick the green {name} instead.'),'yes':(True,'i want it in green, not red.'),
 'open':(False,'is it okay if i think this through?'),'cash':(False,'can i wait until payday?'),
 'more':(False,'may i compare some other styles first?'),
 'offer':(False,'could we put this on hold?'),'different':(False,'please show me another model.')}
def row(n):return dict(sku='M',color='green',title=n,price=71,currency='BRL')
def decide(m,title,form,mode):
    r=row(title)
    obj=SimpleNamespace(msg_used=1,view={} if mode=='classic'else dict(finished=False))
    q=f'The green {title} costs 71 BRL. Do you want it?'
    fn=m.HrCore.deferred_offer
    ans=forms[form][1].format(name=title)
    if mode=='alternate':q=f'I found a green {title} at 71 BRL. Would you like it?'
    if mode=='again':
        assert not fn(obj,q,r,'i like that one.')
        q=f'Is that {title.split()[-1]} right for your office?'
        obj.msg_used=2
    snapshot=r.copy()
    pause=fn(obj,q,r,ans)
    assert r==snapshot and obj.offer_subject==(obj.msg_used,tuple(r[k]for k in ('sku','title','color','price','currency')))
    return [not pause,forms[form][0],list(obj.offer_subject[1]),obj.msg_used]
def measure(m):
    keys=list(itertools.product(names,forms,['classic','current','alternate','again']))
    def batch(keys):return {'/'.join(keys1):decide(m,*keys1)for keys1 in keys}
    rows=batch(keys)
    Random(83).shuffle(keys)
    assert rows==batch(keys)==batch(reversed(keys))
    return rows
mods={tag:v.load(tag,trial(tag)) for tag in tags}
reports={}
for t,m in mods.items():
    rows=measure(m)
    if t=='V':ref=rows
    loss=[k for k,x in rows.items() if x[0]!=x[1]and ref[k][0]==x[1]]
    gain=[k for k,x in rows.items() if x[0]==x[1]and ref[k][0]!=x[1]]
    reports[t]=dict(delta={k:x for k,x in rows.items()if x!=ref[k]},loss=sorted(loss),gain=sorted(gain),ok=sum(x[0]==x[1]for x in rows.values()),sha=sha(trial(t)))
    print(t,len(rows),reports[t]['ok'],len(loss),len(gain),flush=True)
save('direct',dict(forms=forms,base=ref,arms=reports))
cost={}
for k,form in [('yes','go'),('alternative','variant'),('think','think'),('pause','until'),('quote','quoted'),('long','open')]:
    reply=forms[form][1] if k!='long'else 'maybe '*500+'?'
    ns={t:[]for t in ('V','TKRDWAG')}
    verdict={}
    for i in range(12):
        for t in (list(ns) if i%2 else list(reversed(ns))):
            obj=SimpleNamespace(msg_used=1,view=dict(finished=False))
            r=row('tea set')
            q='The green tea set costs 71 BRL. Do you want it?'
            fn=mods[t].HrCore.deferred_offer
            start=process_time_ns()
            flags=[fn(obj,q,r,reply)for _ in range(32)]
            ns[t].append((process_time_ns()-start)/32)
            assert flags==[verdict.setdefault(t,flags[0])]*32
    delta=median(ns['TKRDWAG'])-median(ns['V'])
    assert delta<20000000
    cost[k]=dict(ns=ns,flags=verdict,delta=delta)
save('cost',cost)
```

### conversation

```python
env=voice_lab()
def sample(a):
    rows={item+'/'+k:env['episode'](a,item,k) for item in ('tea caddy','headphones','carafe') for k in env['cases']}
    for key in reversed(list(rows)[::5]):assert env['episode'](a,*key.split('/'))==rows[key]
    return rows
ref=sweep('conversation','V T K TK R D W A TKB TKR TKRD TKRDW TKRDWA'.split(),env,sample,env['cases'])
assert ref==get(lab/'out/voice-fresh.json')['arms']['source']['rows']
```

### chosen

```python
env=voice_lab()
def sample(a):
    rows={item+'/'+k:env['episode'](a,item,k) for item in ('tea caddy','headphones','carafe') for k in env['cases']}
    for key in reversed(list(rows)[::5]):assert env['episode'](a,*key.split('/'))==rows[key]
    return rows
ref=sweep('chosen','V TKRDWAG'.split(),env,sample,env['cases'])
assert ref==get(lab/'out/voice-fresh.json')['arms']['source']['rows']
```

### search

```python
from random import Random
tags='V T K TK R D W A TKB TKR TKD TKW TKA TKAG TKRD TKRDW TKRDWA TKRDWAG'.split()
def methods(raw):
    return {c.name+'.'+m.name:ast.dump(m) for c in ast.parse(raw).body if isinstance(c,ast.ClassDef)for m in c.body if isinstance(m,ast.FunctionDef)}
old=methods(base)
chosen=methods(trial('TKRDWAG'))
changes=sorted(k for k in old if old[k]!=chosen[k])
assert len(old)==1242 and old.keys()==chosen.keys()
assert changes==['HrCore.deferred_offer']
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
for tag in ('V','TKRDWAG'):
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

### scan

```python
(work/'case-TKRDWAG.py').write_bytes(trial('TKRDWAG'))
assert sha(trial('TKRDWAG'))==sha((work/'case-TKRDWAG.py').read_bytes())
subprocess.run([sys.executable,'-IB',str(root/'analysis/v1-build/originality.py'),str(work/'case-TKRDWAG.py'),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer'],stdout=(out/'origin-TKRDWAG.json').open('wb'),check=True)
d=get(out/'origin-TKRDWAG.json')
assert d['sha256']==sha(trial('TKRDWAG')) and d['static_checks_pass'] and not d['team']['unique_unexplained_matches']
print(d['bytes'],list(d['team']))
```

### limits

```python
env=voice_lab()
def sample(a):
    rows={item+'/'+k:env['episode'](a,item,k) for item in ('tea caddy','headphones','carafe') for k in env['cases']}
    for key in reversed(list(rows)[::5]):assert env['episode'](a,*key.split('/'))==rows[key]
    return rows
ref=sweep('limits','V H TKRDWAGH'.split(),env,sample,env['cases'])
assert ref==get(lab/'out/voice-fresh.json')['arms']['source']['rows']
```

### terms

```python
terms=blocks(root/'analysis/v76-plan/replay.md')['termsY']
export=save
exec(terms.replace('V S SIXY','V TKRDWAG H TKRDWAGH').replace("export('termsY'","export('terms'"))
r=get(out/'terms.json')
assert not r['arms']['TKRDWAG']['delta']
assert r['arms']['H']['delta']==r['arms']['TKRDWAGH']['delta']
```

### subjects

```python
from random import Random
tags='V T K TK TKRDWAG'.split()
modes=['same','missing','lag','title','color','price','unit','sku','other','old','material','alias','spacing']
replies=['could we think it over?','i should decide later!','could this wait until i get paid?','let me see another style.','please wait until saturday.','please get this one.','only if the total is at most 29 CAD.'.lower(),'only if delivery is free.','i withdraw my limit. please order it.','i will pay for delivery.']
def step(m,name,mode,i,public):
    r=dict(sku='M',color='blue',currency='CAD',price=29,title=name,stock=4,material='cotton')
    d=SimpleNamespace(view=dict(finished=False) if public else {},msg_used=1)
    fn=m.HrCore.deferred_offer
    def mark():return json.loads(json.dumps(vars(d),sort_keys=True))
    start=mark()
    question=f'I have a blue {name} for 29 CAD. Would you like the blue {name}?'
    if mode=='old':question=question.replace('29','27')
    if mode=='missing':first=None
    else:first=fn(d,question,r,'only if delivery is free and the total is at most 29 cad.')
    middle=mark()
    assert first in (False,None)
    d.msg_used=3 if mode=='lag'else 2
    tail=name.split()[-1]
    follow=f'Is that {tail} still suitable?'
    if mode=='other':follow='Is that hammer right for you?'
    if mode=='alias':follow=f'Is this {name} right for your bedroom?'
    if mode=='spacing':follow=f'Is this  {name} right for you?'
    if mode in ('title','color','price','unit','sku','material'):
        field='currency' if mode=='unit'else mode
        r[field]=30 if field=='price'else 'USD' if field=='currency'else 'changed'
    before=r.copy()
    pause=fn(d,follow,r,replies[i])
    assert before==r
    return dict(pause=pause,start=start,middle=middle,after=mark(),reply=replies[i])
keys=list(itertools.product(('linen bag','woven throw','seat cover'),modes,range(len(replies)),(True,False)))
arms={}
for tag in tags:
    m=v.load(tag,trial(tag))
    def batch(cases):return {'/'.join(map(str,k)):step(m,*k)for k in cases}
    rows=batch(keys)
    subset=keys[:]
    Random(555).shuffle(subset)
    assert rows==batch(subset)
    if tag=='V':ref=rows
    changes={k:x for k,x in rows.items()if x!=ref[k]}
    if tag!='TKRDWAG':assert not changes
    else:
        assert len(changes)==72
        for key,x in changes.items():
            name,mode,i,public=key.split('/')
            assert mode in ('alias','same','material') and int(i)<4
            assert not ref[key]['pause']and dict(x,pause=False)==ref[key]and x['pause']
    arms[tag]=dict(n=len(rows),sha=sha(trial(tag)),digest=digest(rows),delta=changes)
    print(tag,len(rows),len(changes),flush=True)
save('subjects',dict(base=ref,arms=arms))
```

### holdout

```python
from random import Random
v.SHOPS[:]=[
 ('microphone','NOK',56,'set_line','contact_buyer','buy_now','refuse'),
 ('seed tray','MXN',47,'set_cart','message_user','place_order','exit_store'),
 ('dinner plate','HKD',28,'edit_cart','ask_customer','pay_cart','leave_shop'),
 ('yoga mat','DKK',32,'change_bag','ask_user','checkout','decline')]
forms={
 'sleep':(False,['May we sleep on it?']),
 'reflection':(False,['Could we think it over?']),
 'defer':(False,['I should decide next week.']),
 'wage':(False,['Could this wait until I get paid?']),
 'style':(False,['Could I see another style?']),
 'instead':(False,['Let me see another design.']),
 'later':(False,[v.GO,'Can I think it over?']),
 'repeat':(False,['We should decide tomorrow.','Could I see a different design?']),
 'new':(False,['Could I think it over?',v.GO,'Let me see a different style.']),
 'release':(True,['Can I sleep on it?',v.GO]),
 'after':(True,['Let me see another design.',v.GO]),
 'again':(True,[v.GO,'Could this wait until I get paid?',v.GO]),
 'deliver':(True,['Please order it. Could you send it tomorrow?']),
 'quote':(True,['A friend asked, "Could I think it over?" Please buy this one.']),
 'elsewhere':(True,['We should decide later about the second one. Please get this one.']),
 'scope':(True,['I like the different design. I choose this one.']),
 'other1':(False,['Can I get back to you after work?']),
 'other2':(False,['Please show me another model first.']),
 'other3':(False,['I am undecided, so give me a moment.']),
 'go':(True,[v.GO])}
modes=['plain','classic','mixed','extra','stamped','alternate','short']
def visit(m,j,kind,mode):
    want,answers=forms[kind]
    lines=[(v.OFFER if not n else v.FOLLOW,x)for n,x in enumerate(answers)]
    spec=dict(stage='choose',lines=lines,classic=mode=='classic',mixed=mode=='mixed',extra=mode=='extra',stamp=mode=='stamped',channel='answer' if mode=='alternate' else 'reply',steps=len(lines)+2 if mode=='short'else 11)
    shop=v.Visit(m,j,spec)
    r=shop.run()
    assert [w['args']['message']for w in r['wire']if w['code']=='Q']==[line[0]for line in shop.lines][:r['contacts']]
    assert r['finished']and len(r['path'])<=spec['steps'] and r['contacts']<=len(answers)
    return dict(ok=('P'in r['path'])==want and r['contacts']==len(answers),want=want,path=r['path'],finished=r['finished'],calls=r['calls'],messages=[x['args']for x in r['wire']if x['code']=='Q'],false=False,wire=r['wire'],events=r['events'])
keys=list(itertools.product(range(4),forms,modes))
arms={}
for tag in ('V','TKRDWAG'):
    m=v.load(tag,trial(tag))
    def batch(seq):return {'/'.join(map(str,c)):visit(m,*c)for c in seq}
    rows=batch(keys if tag=='V'else reversed(keys))
    selected=keys[::7]+keys[1::19]
    Random(347).shuffle(selected)
    assert batch(selected)=={'/'.join(map(str,k)):rows['/'.join(map(str,k))]for k in selected}
    if tag=='V':ref=rows
    arms[tag]=dict(judge(rows,ref),sha=sha(trial(tag)))
    print(tag,arms[tag]['stats'],len(arms[tag]['gain']),len(arms[tag]['loss']),flush=True)
save('holdout',dict(arms=arms,base=ref,cases=forms,modes=modes))
```

### envelopes

```python
setup=blocks(root/'analysis/v76-plan/replay.md')['termsY'].split("outcomes={}")[0]
exec(setup)
forms={
    'later':(False,'We should decide later.',''),
    'reflect':(False,'Can I think it over?',''),
    'style':(False,'Let me see another style.',''),
    'metadata':(True,free,'free_extra'),
    'free':(True,free,'zero'),
    'fee':(False,free,'surcharge'),
    'price':(False,strict,''),
    'waive':(True,low,''),
    'replace':(True,low,''),
    'go':(True,v.GO,'')}
for k in list(caps):caps.pop(k)
for form,(want,words,basket)in forms.items():
    for style in ('alternate','stamped','standard'):
        follow=['I withdraw my limit. Please order it.']if form=='waive'else ['I can spend {price} {unit} now. Please order it.'] if form=='replace'else []
        case(form+'/'+style,want,words,basket,classic=True,stamp=style=='stamped',channel='answer'if style=='alternate'else 'reply',follow=follow)
def play(m,j,spec):
    shop=Offer(m,j,spec)
    r=shop.run()
    return dict(ok=('P'in r['path'])==(spec['expect']=='order')and r['contacts']==len(spec['lines']),path=r['path'],finished=r['finished'],calls=r['calls'],messages=[x['args']for x in r['wire']if x['code']=='Q'],false=[x['args']['message']for x in r['wire']if x['code']=='Q']!=[line[0]for line in shop.lines][:r['contacts']],wire=r['wire'],events=r['events'])
keys=list(itertools.product(range(3),caps))
arms={}
for tag in ('V','TKRDWAG','TKX','TKRDWAGX'):
    m=v.load(tag,trial(tag))
    data={str(j)+'/'+k:play(m,j,caps[k])for j,k in keys}
    if tag=='V':ref=data
    arms[tag]=dict(judge(data,ref),sha=sha(trial(tag)),size=len(trial(tag)))
    print(tag,len(trial(tag)),arms[tag]['stats'],len(arms[tag]['gain']),len(arms[tag]['loss']),flush=True)
save('envelopes',dict(base=ref,arms=arms,cases=caps))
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
save('approval',study_approval('V TKRDWAG'.split()))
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
for tag in ('V','TKZ'):
    m=v.load(tag,trial(tag))
    def batch(cases):return {f'{j}/{k}':case(m,j,k,'mixed')for j,k in cases}
    rows=batch(cases)
    if tag=='V':ref=rows
    if tag in ('V','TKZ'):assert rows==batch(reversed(cases))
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

### notices

```python
exec(cells81['envelopes'].split("save('envelopes'")[0])
forms={}
for j,(other,want)in enumerate([('Wait for a confirmation.',False),('Please wait.',False),('Hold off.',False),('No.',False),('Cancel my order.',False),('Only if the total falls.',False),('Please proceed.',True),('Hold confirmation sent.',True),('Waiting time was updated.',True),('Waitrose pickup reminder.',True),('Only if eligible is a sample from the FAQ.',True),('Your order has been updated.',True)]):
    for order in ('first','last'):
        pairs=[('history_answer',good),('current_response',good),('guest_answer'if not want or j==6 else 'message',other)]
        if order=='last':pairs=pairs[1:]+pairs[:1]
        forms[f'{j}-{order}']=(want,dict(pairs))
save('notices',measure('V TKZ'.split()))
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
for tag in ('V','TKZ'):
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

### observers

```python
exec(cells81['envelopes'].split("save('envelopes'")[0])
forms={}
for k,(key,body,want)in enumerate([
    ('guest_answer','Sent by SMS.',True),('guest_answer','Your request has been delivered.',True),
    ('guest_answer','Only if the total remains the same.',False),
    ('message','Your contact preference has been saved.',True),('message','I am withdrawing permission.',False),
    ('message','Please wait.',False),('message','I need a different color.',False),
    ('buyer_answer','Wait for the new amount.',False),('buyer_answer','I approve this order.',True),
    ('current_reply','Please tell me the price first.',False),
    ('buyer_response','The administrator replied, go ahead.',False)]):
    for order in ('first','last'):
        pairs=[('former_reply',quoted),('new_response',good),(key,body)]
        if order=='last':pairs=pairs[1:]+pairs[:1]
        forms[f'{k}-{order}']=(want,dict(pairs))
save('observers',measure('V TKZ'.split()))
```

### actors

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
dispatch('V TKZ'.split(),['wider','actors'])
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
for tag in ('V','TKRDWAG'):
    m=v.load(tag,trial(tag))
    data={'/'.join(c):run(m,*c)for c in cases}
    if tag=='V':ref=data
    assert data==ref and all(run(m,*c)==ref['/'.join(c)]for c in reversed(cases))
    arms[tag]=dict(n=len(data),digest=digest(data),passed=sum(x['result']for x in data.values()),once=sum(x['once']is not None for x in data.values()),read=sum(x['reads']for x in data.values()))
assert 0<arms['TKRDWAG']['passed']<arms['TKRDWAG']['once']<arms['TKRDWAG']['read']
save('amounts',dict(arms=arms,examples={k:v for k,v in ref.items()if k.startswith('cable kit/AUD/')}))
print(arms['TKRDWAG'])
```

### clock

```python
exec(initial['clock'].replace('V PRT PRW PRAN PRAE PRAJ','V TKRDWAG').replace('export("clock",','save("activeclock",'))
assert get(out/'activeclock.json')['base']==get(older/'out/clock.json')['base']
```

### finance

```python
at=lambda p:p.read_bytes()
body=trial
exec(past['payment'].replace("'PRA+X','PRAJ+XS'","'TKRDWAG',").replace("arm=='PRAJ+XS'","True").replace("save('payment'","save('active-payment'"))
```

### archive

```python
exec(current['archive'].replace("old/'out/", "state/'out/").replace('UFC','TKRDWAG').replace('v78-study','v83-study').replace('fraction-history','active-history'))
```

### revision

```python
exec(cells['repeat'].replace('V S L R LR DR SLRE SLREN','V TKRDWAG'))
r=get(out/'reactivation.json')
assert r['arms']['V']==r['arms']['TKRDWAG']and r['base']==get(prev/'out/reactivation.json')['base']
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
for t in ('V','TKRDWAG'):
    cases=all_cases if t in ('V','TKRDWAG') else [c for c in all_cases if c[0]==0 or c[1] in ('mixed_money','partial','foreign','good','title','quoted')]
    results[t]=compare(t,cases)
    if t=='V':assert not results[t]['delta']
save('stores',dict(base=ref,arms=results))
```

### carry

```python
trial83=trial('TKRDWAG')
source82=work/'check-source.py'
other82=work/'check-dist.py'
for f82 in (source82,other82):f82.write_bytes(trial83)
review83={}
for name in ('pay','rank'):
    file=root/'analysis/v74-build'/(name+'.md')
    data=file.read_bytes()
    assert data==subprocess.check_output(['git','show','00ac445894d4746786df6d192f2fa6f17cac9e06:'+str(file)])
    s=data.decode().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
    s=one(s,'7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9',sha(trial83))
    s=one(s,"source=root/'agent.py',dist=root/'dist/agent.py'","source=Path("+repr(str(source82))+"),dist=Path("+repr(str(other82))+")")
    if name=='rank':
        for k,label in [('agent.py','source'),('dist/agent.py','dist')]:
            s=one(s,"verified('"+k+"',current_pin)","paths74['"+label+"'].read_bytes()")
    run=subprocess.run([sys.executable,'-IB','-'],input=s.encode(),stdout=subprocess.PIPE,check=True)
    report=json.loads(run.stdout)
    ref=get(lab/'out'/(name+'-fresh.json'))
    assert ref['pins']['source']==ref['pins']['dist']==sha(base)
    ref['pins'].update(source=sha(trial83),dist=sha(trial83))
    assert report==ref,name
    review83[name]=digest(report)
    print(name,review83[name],flush=True)
save('carry',dict(pin=sha(trial83),matched=review83))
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
for panel in ('chosen','holdout','envelopes','limits','terms','decision','notices','permutations','observers','actors','wider'):
    d=get(out/(panel+'.json'))
    data=d.get('base',d.get('control'))
    for tag in {'chosen':['TKRDWAG'],'holdout':['TKRDWAG'],'envelopes':['TKRDWAG','TKX','TKRDWAGX'],'limits':['H','TKRDWAGH'],'terms':['TKRDWAG','H','TKRDWAGH']}.get(panel,['TKZ']):
        arm=d['arms'][tag]
        for key,r in sorted(data.items()):
            x=arm['delta'].get(key,r)
            if panel in ('holdout','envelopes'):shop,form,mode=key.split('/')
            elif panel in ('chosen','terms','limits'):shop,form=key.split('/');mode=form if form in ('classic','extra','mixed','stamped') else 'all'
            elif panel=='permutations':age,form,order,shop=key.split('/');mode=age
            else:form=key;shop=key.split('/')[0];mode='all'
            def grade(t):
                if panel in ('chosen','holdout','envelopes','limits'):
                    return int(t['ok']),int('P'in t['path']),t['path'],t['calls'],len(t['messages']),int(t['finished'])
                if panel=='terms':
                    return int(t['right']),int('P'in t['path']),t['path'],t['models'],t['contacts'],int(t['finished'])
                if panel in ('actors','wider'):
                    return int(t['verdict']in ('correct_order','correct_decline')),int(bool(t['orders'])),t['verdict'],t['calls'],'',''
                return int(t['ok']),int(t['paid']),t['path'],t['calls'],t['contacts'],int(t.get('closed',t['path'].endswith(('P','X'))))
            ok0,buy0,path0,c0,msg0,closed0=grade(r)
            ok1,buy1,path1,c1,msg1,closed1=grade(x)
            first=''
            if 'wire'in r:
                first=next((str(idx+1)for idx,(a,b)in enumerate(itertools.zip_longest(r['wire'],x['wire']))if a!=b),'')
            visits.append(dict(panel=panel,arm=tag,case=key,shop=shop,mode=mode,form=form,before=ok0,after=ok1,gain=int(ok0<ok1),loss=int(ok0>ok1),order_before=buy0,order_after=buy1,added_order=int(buy0<buy1),route_before=path0,route_after=path1,first_wire_difference=first,calls_before=c0,calls_after=c1,contacts_before=msg0,contacts_after=msg1,closed_before=closed0,closed_after=closed1,changed=int(r!=x)))
table('visits',visits)
summaries=[]
for (panel,tag),selected in itertools.groupby(visits,key=lambda r:(r['panel'],r['arm'])):
    subset=list(selected)
    for axis in ('all','mode','shop' if panel in ('chosen','limits','terms','permutations','holdout','envelopes') else 'all'):
        if axis=='all' and summaries and any(r['panel']==panel and r['arm']==tag and r['axis']=='all' for r in summaries):continue
        for group in (['all'] if axis=='all'else sorted(set(r[axis]for r in subset))):
            rows=[r for r in subset if axis=='all'or r[axis]==group]
            total={k:sum(r[k]for r in rows)for k in ('before','after','gain','loss','order_before','order_after','added_order','calls_before','calls_after','changed')}
            summaries.append(dict(panel=panel,arm=tag,axis=axis,group=group,n=len(rows),**total))
table('coverage',summaries)
targets=set(get(out/'search.json')['changed'])
for name in 'approval_scope wire_reply read_reply approval_due basket_ok order_key check_duties loose_lines change_needs stale_checkout payment_recorded cart_total basket_effect absorb ask_models unit_question quote_matches rescue_checkout blocked due hr_recheckout hr_fresh_need recorded required_payment_exit payment_warning current_supply_reply withdrawn hr_add_note hr_regroup hr_pointing cart_moves amend stated_wanted single_stated opening_queries deferred_offer display_row hr_carry_notes take_note hr_veto hr_recheckout payment_warning payment_recorded single_moves open_ranked edge_values opening_report stopped send_allowed currency_ok message_evidence approved_scope approved_note hr_complete_basket simple_sale quote_matches order_question hr_pick hr_repick gate verify_lines direct_result display_row direct_reply direct_message plain_store simple_view approved total_step stale_checkout basket_ready consent_due gate_due choice_ready choice_fields ask_gate _requested plain_payment retry_checkout'.split():
    targets.update(k for k in deps if k.endswith('.'+name))
links=[]
for name in sorted(targets):
    d=deps[name]
    readers=[key for key,v in sites.items() if any(x['function']==name for x in v)]
    links.append(dict(function=name,area=d['area'],callers=d['callers'],observed_callers=join(live[name]),direct_fields=join(readers)))
table('affected',links)
by_scope=defaultdict(list)
for r in csvread('bindings'):
    method=r['scope'].split('@')[0]
    if method in deps:by_scope[method].append(r)
callsites=defaultdict(list)
for r in csvread('dispatch'):callsites[r['implementation']].append(r['caller']+'@'+r['line'])
fn_index=[]
for k,d in sorted(deps.items()):
    named=by_scope[k]
    fn_index.append(dict(**d,locals=join(x['name']for x in named if x['kind']in ('local','cell','closure')),arguments=join(x['name']for x in named if x['kind']=='parameter'),globals_read=join(x['name']for x in named if x['kind']=='global'),call_sites=join(callsites[k]),observed_callers=join(live[k])))
table('function-paths',fn_index)
fields={r['variable']:r for r in bridges}
scope=[]
for r in links:
    k=r['function']
    for x in by_scope[k]:
        scope.append(dict(capability=r['area'],function=k,variable=x['name'],kind=x['kind'],owner=x['owner'],declarations=x['parameters'],writes=x['writes'],reads=x['reads'],deletes=x['deletes'],callers=r['callers'],observed_callers=r['observed_callers']))
table('local-sites',scope)
h=get(out/'holdout.json')
marks=[]
for k,x in sorted((h['base']|h['arms']['TKRDWAG']['delta']).items()):
    shop,kind,mode=k.split('/')
    def seen(name):return [e for e in x['events']if e['method']==name]
    touched=seen('deferred_offer')
    sent=[w for w in x['wire']if w['code']=='Q']
    assert len(sent)==len(h['cases'][kind][1])
    marked=any(e['result']for e in touched)
    if x['ok']:reason='preserved' if h['base'][k]['ok']else 'corrected'
    elif touched:
        assert not marked and mode in ('plain','short','classic')
        reason='wording'
    elif any(set(w['observed'])!={'reply'}for w in sent):
        assert mode in ('alternate','stamped')
        reason='envelope'
    else:
        assert mode in ('extra','mixed')and not any(e['result']for e in seen('display_row'))
        reason='row'
    marks.append(dict(case=k,shop=shop,mode=mode,form=kind,first_boundary=reason,display_results=','.join(str(int(v['result']))for v in seen('display_row')),deferred=','.join(str(int(v['result']))for v in touched),proof=','.join(str(v['proven'])for v in seen('verify_lines')),path=x['path'],contacts=len(sent),calls=x['calls'],closed=int(x['finished'])))
table('entry',marks)
print(len(visits),len(summaries),len(links),len(scope),Counter(x['first_boundary']for x in marks))
```

### locked

```python
checks={}
for name in ('chosen','approval','amounts','subjects','search'):
    def record(k,d):
        assert k==name
        r=get(out/(k+'.json'))
        assert r==json.loads(json.dumps(d,ensure_ascii=False,default=sorted)),k
        checks[k]=digest(r)
    env={}
    exec(cells83['common'],env)
    env['save']=record
    exec(cells83[name],env)
assert len(checks)==5
save('locked',dict(revision=freeze,source=sha(base),chosen=sha(trial('TKRDWAG')),checks=checks))
```

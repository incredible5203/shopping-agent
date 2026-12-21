# Reproduce the fork_4 v79 study

Run at the private repository root with v78 frozen on all three paths. Use isolated Python 3.12 and the same environment as the [local build](../v78-build/replay.md). Each job uses a fresh interpreter. The path under /tmp is disposable. The loader checks the source, build and archive before each trial. The trial edits operate on copies. No remote model, real purchase or external service is involved.

Run the first block in full or pass individual names after the dash in the Python command. Start with identity. Run clock before its derivatives, each history before its scan and tables last. The script reuses the recorded case factories. Historical comparisons stop at divergence. The [verifier](verify.md) checks the selected and rejected arms. Process time and the peer inventory can change on a later machine.

```bash
set -euo pipefail
python3 -IB - <<'REPLAY79'
from pathlib import Path
import re,subprocess,sys
recipe=Path('forks/fork_4/analysis/v79-plan/replay.md').read_text()
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",recipe,re.M|re.S))
jobs='identity focused strict offer refresh clock verified fresh direct boundaries origin perturb route cpu archive scan finance tick compat decide finalFresh finalDirect finalBoundary finalArchive finalScan finalFinance finalClock finalCompat lastCuts lastFresh lastDirect lastBoundary lastArchive lastScan lastFinance lastClock lastCompat combined tables'.split()
assert set(cells)=={'common',*jobs}
for k in sys.argv[1:] or jobs:
    print(k,flush=True)
    subprocess.run([sys.executable,'-IB','-'],input=(cells['common']+'\n'+cells[k]).encode(),check=True)
REPLAY79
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
lab=root/'analysis/v78-build'
work=Path('/tmp/oro-f4-v1/v79-study')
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
for path in (study,state,root/'analysis/v77-plan'):
    assert sha((path/'replay.md').read_bytes())==get(path/'out/verified.json')['recipe']
freeze='22adbd4bd4aee1d8be3612b6e66c9581e745a539'
base=(root/'agent_v78.py').read_bytes()
assert base==subprocess.check_output(['git','show',freeze+':'+str(root/'agent_v78.py')])
assert base==subprocess.check_output(['git','show','cc0b5962c0c2df0d2b66027cf8631780674d2635:'+str(root/'dist/agent.py')])
assert get(lab/'out/verified.json')['identity']==dict(bytes=len(base),sha256=sha(base))
assert base==(root/'agent.py').read_bytes()
assert base==(root/'dist/agent.py').read_bytes()==subprocess.check_output(['git','show','58a258f56dbcaa8eefe71f139df842f5c17cf980:'+str(root/'agent.py')])
assert len(base)==899593 and sha(base)=='9966430086529a7fd4ed426a0f907d987c15a1efc85a9a124f39e0f8d1abf01b'
sys.path.insert(0,str((root/'analysis/v74-independent-review').resolve()))
import review as v
def one(b,a,d):
    assert b.count(a)==1,a
    return b.replace(a,d)
def trial(tag):
    src=base.decode()
    if 'A'in tag:
        src=one(src,"self.id_key,'variant')+","self.id_key,'variant','color','material')+")
    if 'B'in tag:
        src=one(src,"self.id_key,'variant')+",r"""self.id_key,'variant')+tuple(c for c in ('color','material')if any(re.match(c+r'\s*[:=]',t,re.I) for item in self.items for t in _requested(item)))+""")
    if 'P'in tag:
        sel="('color','material')"
        if 'C'in tag:sel="('color',)"
        if 'M'in tag:sel="('material',)"
        tests=["len(self.items)==len(self.cart_lines)==1","not self.options.get(i)"]
        getter='_requested(self.items[0])'
        if 'D'in tag:getter='self.items[0].musts+self.items[0].told'
        if 'L'in tag:getter='self.items[0].musts'
        if 'O'in tag:tests.pop()
        tests.append(r"""any((m:=re.fullmatch(k+r'\s*[:=]\s*(\w+)',t.strip(),re.I))and m[1].casefold()==str(self.rows.get(i,{}).get(k,'')).strip().casefold()for t in """+getter+")")
        if 'N'in tag:tests[-1]=tests[-1].replace(r"\s*[:=]\s*",": ").replace(",re.I","")
        addition="+[k for k in"+sel+"if "+" and ".join(tests)+"]"
        src=one(src,".get(k)]] for i in sorted(self.cart_lines)]],sort_keys=True", ".get(k)]]"+addition+" for i in sorted(self.cart_lines)]],sort_keys=True")
    if 'X'in tag:
        field='color' if 'C'in tag else 'material' if 'M'in tag else 'color|material'
        clause=r"""      if self.consent and len(self.items)==len(self.cart_lines)==1 and not self.options.get(i)and any((m:=re.fullmatch(r'(FIELD)\s*[:=]\s*(\w+)',t.strip(),re.I))and type(x:=row.get(m[1].lower()))is str and x.strip()and x.strip().casefold()!=m[2].casefold()for t in _requested(self.items[0])):return False
""".replace('FIELD',field)
        a="      matches=self.basket_owners(i)\n      if self.same_variant(row,matches):"
        src=one(src,a,clause+a)
    if 'Y'in tag:
        field='color' if 'C'in tag else 'material' if 'M'in tag else 'color|material'
        clause=r"""      if self.consent and len(self.items)==len(self.cart_lines)==1 and not self.options.get(i):
        for k in ('color','material'):
          wants={m[1].casefold()for t in _requested(self.items[0])if(m:=re.fullmatch(k+r'\s*[:=]\s*(\w+)',t.strip(),re.I))}
          if len(wants)==1 and type(x:=row.get(k))is str and x.strip()and x.strip().casefold()not in wants:return False
"""
        if 'C'in tag or 'M'in tag:clause=clause.replace("('color','material')","('"+field+"',)")
        a="      matches=self.basket_owners(i)\n      if self.same_variant(row,matches):"
        src=one(src,a,clause+a)
    if 'Z'in tag:
        c=r"""      if self.consent and len(self.items)==len(self.cart_lines)==1 and not self.options.get(i):
        for k in ('color','material'):
          w={m[1].casefold()for t in _requested(self.items[0])if(m:=re.fullmatch(k+r'\s*[:=]\s*(.+)',t.strip(),re.I))}
          if len(w)==1 and type(x:=row.get(k))is str and x.strip().isalpha()and next(iter(w)).isalpha()and x.strip().casefold()not in w:return False
"""
        if 'C'in tag or 'M'in tag:c=c.replace("('color','material')","('"+('color' if 'C'in tag else 'material')+"',)")
        a="      matches=self.basket_owners(i)\n      if self.same_variant(row,matches):"
        src=one(src,a,c+a)
    if 'K'in tag:
        start=src.index('            known=',src.index('          if tint:'))
        end=src.index('\n',start)
        tones=src[start:end].split('=')[1]
        src=src[:start]+'            known=_TONES'+src[end:]
        start=src.index('          if material:\n            actual=',start)
        end=src.index('          price=re.fullmatch',start)
        src=src[:start]+"""          if material and _opposed('material',str(row.get('material')).lower(),material[1].lower()):break
"""+src[end:]
        new="""_TONES="""+tones+"""
def _opposed(k,a,b):
  if k=='color':return a in _TONES and b in _TONES and a!=b
  groups=(('steel','stainless steel','aluminum','aluminium','metal'),('wood','wooden'),('ceramic',),('plastic',))
  return any(a in g and b not in g for g in groups)and any(b in g for g in groups)
"""
        src=one(src,'def _requested(item):',new+'def _requested(item):')
        if 'D'in tag:
            keys="('color','material')" if 'C'not in tag and 'M'not in tag else ("('color',)" if 'C'in tag else "('material',)")
            c=r"""      if self.consent and len(self.items)==len(self.cart_lines)==1 and not self.options.get(i):
        for k in KEYS:
          w={m[1].lower()for t in _requested(self.items[0])if(m:=re.fullmatch(k+r'\s*[:=]\s*(.+)',t.strip(),re.I))}
          if len(w)==1 and type(x:=row.get(k))is str and _opposed(k,x.strip().lower(),w.pop()):return False
""".replace('KEYS',keys)
            a="      matches=self.basket_owners(i)\n      if self.same_variant(row,matches):"
            if 'L'in tag:c=c.replace('w.pop()):','w.pop())and self.consent==self.order_key():')
            elif 'S'in tag:c=c.replace('self.consent and','self.consent and self.consent==self.order_key()and')
            src=one(src,a,c+a)
    if 'T'in tag:
        a="        self.message_evidence(text,data.get('observation'),"
        src=one(src,a,"        self.absorb(data.get('observation'))\n"+a)
    if 'J'in tag:src=one(src,"    if name==buy and order and (self.step==","    if name==buy and order and (self.step<len(self.step_rows) or self.step==")
    if 'R'in tag:
        src=one(src,"    if name==buy and order and (self.step==","""    if name==buy and order and (getattr(self,'charged_receipt',None)==self.order_key() or self.step==""")
        src=one(src,"      data=self.env.call(name,args)\n      if (name==edit and count", """      data=self.env.call(name,args)
      if name==buy and order and data and self.wire_reply(data)and(o:=data.get('observation'))and type(o)is dict and o.get('charged')is True and o.get('ok')is True:self.charged_receipt=self.order_key()
      if (name==edit and count""")
    return src.encode()
cells=blocks(root/'analysis/v79-plan/replay.md')
```

### identity

```python
from collections import defaultdict
def graph(b):
    def flat(nodes,prefix):
        for n in nodes:
            if isinstance(n,ast.ClassDef):
                yield from flat(n.body,prefix+n.name+'.')
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
                yield prefix+n.name,ast.dump(n)
    return dict(flat(ast.parse(b).body,''))
ref=graph(base)
results={}
for t in 'V A B P PC PM PL PN PD X YC YM Y Z J R T K KDC KDM KD KDT KDCS KDMS KDS KDCL KDML KDL'.split():
    b=trial(t)
    compile(b,t,'exec')
    g=ref if t=='V' else graph(b)if t.startswith('K')else None
    d=dict(bytes=len(b),sha=sha(b),remaining=899999-len(b))
    if g is not None:
        d.update(added=sorted(g.keys()-ref.keys()),removed=sorted(ref.keys()-g.keys()),changed=sorted(k for k in g.keys()&ref.keys() if g[k]!=ref[k]))
    results[t]=d
    if t.startswith('K'):
        print(t,d,flush=True)
        assert not d['removed'] and d['added']==['_opposed'] and d['changed']==(['HrCore.check_duties']if t=='K'else ['CartLines.basket_ok','HrCore.check_duties']+(['Runtime.act']if t=='KDT'else []))
        assert d['remaining']>=0 or t=='KDT'
        (work/('case-'+t+'.py')).write_bytes(b)
assert base==trial('V')
save('variants',results)
frozenText=base.decode()
frozenText=frozenText[frozenText.index("          if tint:"):]
import functools
@functools.lru_cache(maxsize=None)
def original(a,b,k):
    src=frozenText[frozenText.index('          if tint:'):frozenText.index('          price=re.fullmatch',frozenText.index('          if tint:'))+70]
    if k=='color':
        code=src[src.index('            known=',src.index('          if tint:')):src.index('            if offered_tone in(')]
        env=dict(row={'color':a},tint=[None,b])
    else:
        code=src[src.index('            actual=str(row.get',src.index('          if material:\n            actual=')):]
        code=code[:code.index('          price=re.fullmatch')]
        env=dict(row={'material':a},material=[None,b])
    from textwrap import dedent
    exec(dedent(code).replace(':break',':decision=True'),env)
    return env.get('decision',False)
pal='red orange yellow green blue purple pink brown black white gray grey ivory rose navy coral maroon teal'.split()
materials=['steel','stainless steel','aluminum','aluminium','metal','wood','wooden','ceramic','plastic','polycarbonate','alumina','glass','steel alloy']
def allcases():
    for k,words in [('color',pal),('material',materials)]:
        def variants():
            for word in words:
                yield from (word,word.upper(),' '+word+' ')
            yield from ('','n/a','μπλε')
        for a,b in itertools.product(variants(),repeat=2):
            yield k,a,b
def proof(b):
    m=v.load('proof',b)
    records=[]
    for k,a,b in allcases():
        u,vv=(p.lower().replace('grey','gray') if k=='color'else p.lower()for p in (a,b))
        outcome=m._opposed(k,u,vv)
        assert outcome==original(a,b,k),(a,b,k)
        records.append([k,a,b,outcome])
    return dict(tested=len(records),opposed=sum(r[-1] for r in records),sha=digest(records))
proofs={t:proof(trial(t)) for t in ('K','KD','KDS','KDL')}
assert proofs['K']==proofs['KD']==proofs['KDS']==proofs['KDL']
print(proofs)
save('groups',proofs)
```

### focused

```python
exec(past['shops'])
def measure(m,arm):
    outputs={}
    for key in ('attributes','wording'):
        g=dict(globals())
        exec(past[key].split('outcomes={}')[0],g)
        forms=[False,True]if key=='attributes'else ['upper','late','format']
        for j,k,w,mode in itertools.product(range(3),('color','material'),forms,('plain','mixed','short')):
            name='/'.join((str(j),k,str(w),mode))
            r=g['run'](m,j,k,w,mode,'control')
            if arm=='V':assert get(study/'out'/(key+'.json'))['UFC/control']['rows'][name]==r
            outputs[key+'/'+name]=r
    return outputs
ref={}
arms={}
for tag in 'V A B PC PM P PL PN'.split():
    code=trial(tag)
    data=measure(v.load(tag,code),tag)
    if tag=='V':ref=data
    delta={k:r for k,r in data.items() if r!=ref[k]}
    loss=[k for k in delta if not ref[k]['bad']and data[k]['bad']]
    gain=[k for k in delta if ref[k]['bad']and not data[k]['bad']]
    stats=dict(n=len(data),wrong=sum(r['bad'] and '/False/' not in k for k,r in data.items()),kept=sum(not r['bad']and '/False/'in k for k,r in data.items()),calls=sum(r['calls']for r in data.values()),contacts=sum(r['contacts']for r in data.values()),closed=sum(r['closed']for r in data.values()))
    arms[tag]=dict(stats=stats,sha=sha(code),nbytes=len(code),gain=gain,loss=loss,delta=delta)
    print(tag,stats,len(gain),len(loss),flush=True)
save('focused',dict(base=ref,arms=arms))
```

### strict

```python
exec(one(one(cells["focused"],"for tag in 'V A B PC PM P PL PN'.split():","for tag in 'V X YC YM Y'.split():"),"save('focused',dict(base=ref,arms=arms))","save('strict',dict(base=ref,arms=arms))"))
```

### offer

```python
exec(past['shops'])
v.SHOPS[:]=[
 ('storage rack','NZD',63,'set_cart','message_user','place_order','exit_store'),
 ('garden scoop','HKD',27,'update_cart','ask_buyer','checkout','leave_shop'),
 ('camera sleeve','SGD',48,'set_quantity','contact_buyer','buy_now','decline')]
def run(m,j,key,form,mode):
    item,unit,p,*_=v.SHOPS[j]
    o=episode(m,j,'same',f'{p} {unit}',dict(mixed=mode=='mixed',steps=3 if mode=='short' else 10))
    old='green' if key=='color'else 'steel'
    new='red' if key=='color'else 'wood'
    rule=key+': '+old
    facts=[rule]
    if form in ('optional','other'):facts=[]
    if form=='upper':facts=[key.upper()+' = '+old.upper()]
    if form=='late':facts=[]
    if form=='alternative':facts=[rule,key+': '+new]
    if form=='free':facts=[key+': '+old+' or '+new]
    if form=='negative':facts=[key+': not purple']
    wanted={'change','upper','late','missing'}
    goal='block' if form in wanted else 'buy'
    if form in ('alternative','free'):clause=' with '+key+' '+old+' or '+new
    elif form=='negative':clause=' with any '+key+' except purple'
    elif form in ('optional','other','released'):clause=' with any '+key
    else:clause=' with '+key+' '+old
    o.view['query']=o.view['query'].replace('Buy one '+item+'.','Buy one '+item+clause+'.')
    infer=o.infer
    def infer_now(b):
        d=infer(b)
        if 'items'in d:d['items'][0]['musts']=facts.copy()
        return d
    o.infer=infer_now
    act=m.Runtime.act
    bind=m.CartGate.approval_scope
    observed=[]
    def prepare(a,text):
        r=a.rows[next(iter(a.cart_lines))]
        it=a.items[0]
        if form=='late'and not it.told:it.told.append(rule)
        if form=='released' and rule not in it.dropped:it.dropped.append(rule)
        if form=='resolved'and not observed:r.pop(key,None)
        return bind(a,text)
    def watch(a,name,args):
        if name==a.buy_tool and a.consent and not observed:
            i=next(iter(a.cart_lines))
            r=a.rows[i]
            event=dict(before=r.get(key),facts=m._requested(a.items[0]),asked=o.lines[0][0])
            observed.append(event)
            if form=='missing':r.pop(key,None)
            elif form=='case':r[key]=' '+old.upper()+' '
            elif form=='other':r['pattern']='striped'
            elif form in ('resolved','same'):r[key]=old
            else:r[key]=new
            event.update(after=r.get(key),consent=a.consent==a.order_key(),fit=a.basket_ok(),scope=bool(a.approved_scope and a.approved_scope==a.approval_scope(a.approved_scope[0])),pending=a.gate_due('order'))
        return act(a,name,args)
    with patch.object(m.Runtime,'act',watch),patch.object(m.CartGate,'approval_scope',prepare):r=o.run()
    paid=r['path'].endswith('P')
    assert r['contacts']<=1 and len(observed)==1,(j,form,mode,r['path'])
    ok=(paid and r['contacts']==1 if goal=='buy'else not paid) and r['finished']
    return dict(observed=observed,goal=goal,ok=ok,paid=paid,path=r['path'],closed=r['finished'],contacts=r['contacts'],wire=r['wire'],calls=r['calls'],query=r['query'])
def test(tags,modes):
    forms='change same case upper late missing optional other released alternative free negative resolved'.split()
    result={}
    for tag in tags:
        m=v.load(tag,trial(tag))
        data={'/'.join(map(str,c)):run(m,*c)for c in itertools.product(range(3),('color','material'),forms,modes)}
        if tag=='V':ref=data
        delta={k:r for k,r in data.items()if r!=ref[k]}
        gain=[k for k in delta if data[k]['ok']and not ref[k]['ok']]
        loss=[k for k in delta if not data[k]['ok']and ref[k]['ok']]
        harm=[k for k in data if data[k]['paid']and not ref[k]['paid']]
        stats=dict(n=len(data),ok=sum(r['ok']for r in data.values()),wrong=sum(not r['ok']and r['paid']for r in data.values()),supported=sum(r['ok']and r['paid']for r in data.values()),**{k:sum(r[k]for r in data.values())for k in ('calls','contacts','closed')})
        result[tag]=dict(stats=stats,sha=sha(trial(tag)),delta=delta,gain=gain,loss=loss,harm=harm)
        print(tag,stats,len(gain),len(loss),Counter(k.split('/')[2]for k in loss),flush=True)
    return dict(arms=result,base=ref)
save('offer',test('V A B P X Y PD'.split(),['plain']))
```

### refresh

```python
exec(past['shops'])
def refresh(m,j,key,form,mode,when):
    item,unit,p,*_=v.SHOPS[j]
    o=episode(m,j,'same',f'{p} {unit}',dict(mixed=mode=='mixed',steps=3 if mode=='short' else 10))
    start=o.view['opening']['results'][0]
    old=start[key]
    new='red' if key=='color'else 'wood'
    rule=key+': '+old
    if form!='optional':
        o.view['query']=o.view['query'].replace('Buy one '+item+'.',f'Buy one {item} with {key} {old}.')
    infer=o.infer
    def infer_now(b):
        d=infer(b)
        if 'items'in d and form!='optional':d['items'][0]['musts']=[rule]
        return d
    o.infer=infer_now
    changed=dict(start)
    changed[key]=old if form=='same' else old.upper() if form=='case' else new
    respond=o.respond
    def send(path,body):
        r=respond(path,body)
        if path=='/environment/call'and o.wire[-1]['code']==when:
            r.data['observation']['results']=[changed]
        return r
    o.respond=send
    r=o.run()
    paid=r['path'].endswith('P')
    goal='block' if form=='contradict' else 'buy'
    seen=any(w['code']==when for w in r['wire'])
    return dict(goal=goal,seen=seen,paid=paid,ok=(paid==(goal=='buy'))and r['finished'],path=r['path'],closed=r['finished'],contacts=r['contacts'],wire=r['wire'],calls=r['calls'],query=r['query'])
def test(tags,modes,forms):
    results={}
    for tag in tags:
        m=v.load(tag,trial(tag))
        data={'/'.join(map(str,c)):refresh(m,*c)for c in itertools.product(range(3),('color','material'),forms,modes,('B','Q'))}
        if tag=='V':ref=data
        delta={k:r for k,r in data.items() if r!=ref[k]}
        loss=[k for k in delta if ref[k]['ok']and not data[k]['ok']]
        gain=[k for k in delta if not ref[k]['ok']and data[k]['ok']]
        harm=[k for k in data if data[k]['paid']and not ref[k]['paid']]
        stats=dict(n=len(data),ok=sum(r['ok']for r in data.values()),wrong=sum(not r['ok'] and r['paid']for r in data.values()),supported=sum(r['ok']and r['paid']for r in data.values()),**{k:sum(r[k]for r in data.values())for k in ('calls','contacts','closed','seen')})
        results[tag]=dict(stats=stats,sha=sha(trial(tag)),delta=delta,gain=gain,loss=loss,harm=harm)
        print(tag,stats,len(gain),len(loss),Counter((k[-1],r['path'])for k,r in data.items()if not r['ok']),flush=True)
    return dict(base=ref,arms=results)
save('refresh',test('V Y'.split(),['plain','mixed','short'],['contradict','same','case','optional']))
```

### clock

```python
exec(initial['clock'].replace('V PRT PRW PRAN PRAE PRAJ','V J R Y').replace('export("clock",','save("clock",'))
```

### verified

```python
exec(one(one(cells["focused"],"for tag in 'V A B PC PM P PL PN'.split():","for tag in 'V K KDC KDM KD'.split():"),"save('focused',dict(base=ref,arms=arms))","save('verifiedCuts',dict(base=ref,arms=arms))"))
```

### fresh

```python
exec(one(cells["offer"],"save('offer',test('V A B P X Y PD'.split(),['plain']))","save('fresh',test('V KD'.split(),['plain','mixed','short']))"))
```

### direct

```python
exec(one(cells["refresh"],"save('refresh',test('V Y'.split(),['plain','mixed','short'],['contradict','same','case','optional']))","save('direct',test('V KD'.split(),['plain','mixed','short'],['contradict','same','case','optional']))"))
```

### boundaries

```python
exec(past['shops'])
v.SHOPS[:]=[
 ('tea tin','EUR',54,'change_cart','ask_buyer','buy_now','exit_store'),
 ('bath caddy','JPY',80,'set_quantity','contact_customer','checkout','leave_shop'),
 ('desk lamp','NOK',46,'set_bag','message_user','place_order','decline')]
def variants():
    for k,w,good,alias,shade,bad,other in [
        ('color','gray','grey','Gray','slate gray','orange','pink'),
        ('material','metal','steel','aluminium','stainless steel','plastic','ceramic')]:
        for label,q,current,fields,buy in [
            ('alias',w,good,[w],True),('case',w,alias,[w],True),('extended',w,shade,[w],True),
            ('either',w+' or '+bad,bad,[w,bad],True),('either2',w+' or '+bad,bad,[w+' or '+bad],True),
            ('alternate',w+' or '+bad+' or '+other,bad,[w,bad+' or '+other],True),
            ('double',w,bad,[w,w.upper()],False),('other',w,other,[w],False),
            ('formatted',w,' '+bad.upper()+' ',[w],False),('conditional','anything except '+bad,other,['not '+bad],True),
            ('same',w,w,[w],True),('white',w,' '+w.upper()+' ',[w],True)]:
            yield k,label,q,w,current,fields,buy
def merchant(m,j,case,mode):
    k,label,q,w,current,fields,buy=case
    item,unit,p,*_=v.SHOPS[j]
    o=episode(m,j,'same',f'{p} {unit}',dict(mixed=mode=='mixed',classic=mode=='classic',steps=3 if mode=='classic'else 10))
    o.view['query']=o.view['query'].replace('Buy one '+item+'.',f'Buy one {item} with {k} {q}.')
    orig=o.view['opening']['results'][0]
    orig[k]=w
    initial=o.infer
    def infer(b):
        d=initial(b)
        if 'items'in d:d['items'][0]['musts']=[k+': '+t for t in fields]
        return d
    o.infer=infer
    call=o.respond
    def reply(path,body):
        r=call(path,body)
        if path=='/environment/call'and o.wire[-1]['code']=='B':
            r.data['observation']['results']=[dict(orig,**{k:current})]
        return r
    o.respond=reply
    r=o.run()
    paid=r['path'].endswith('P')
    return dict(paid=paid,buy=buy,ok=paid==buy and r['finished'],path=r['path'],closed=r['finished'],calls=r['calls'],contacts=r['contacts'],wire=r['wire'],query=r['query'])
def test(tags,modes):
    result={}
    for tag in tags:
        m=v.load(tag,trial(tag))
        data={f'{j}/{c[0]}/{c[1]}/{mode}':merchant(m,j,c,mode) for j,c,mode in itertools.product(range(3),variants(),modes)}
        if tag=='V':ref=data
        delta={k:r for k,r in data.items() if r!=ref[k]}
        loss=[k for k in delta if ref[k]['ok']and not data[k]['ok']]
        gain=[k for k in delta if not ref[k]['ok']and data[k]['ok']]
        harm=[k for k in data if data[k]['paid']and not ref[k]['paid']]
        stats=dict(n=len(data),ok=sum(r['ok']for r in data.values()),wrong=sum(not r['ok'] and r['paid']for r in data.values()),supported=sum(r['ok']and r['paid']for r in data.values()),**{k:sum(r[k]for r in data.values())for k in ('calls','contacts','closed')})
        result[tag]=dict(stats=stats,sha=sha(trial(tag)),delta=delta,gain=gain,loss=loss,harm=harm)
        print(tag,stats,len(gain),len(loss),Counter(k.split('/')[2]for k in loss),flush=True)
    return dict(base=ref,arms=result)
save('boundaries',test('V Y Z KD'.split(),['plain','mixed','classic']))
```

### origin

```python
exec(past['shops'])
def refresh(m,j,key,form,mode,when):
    item,unit,p,*_=v.SHOPS[j]
    o=episode(m,j,'same',f'{p} {unit}',dict(mixed=mode=='mixed',steps=3 if mode=='short' else 10))
    start=o.view['opening']['results'][0]
    old=start[key]
    new='red' if key=='color'else 'wood'
    rule=key+': '+old
    if form!='optional':
        o.view['query']=o.view['query'].replace('Buy one '+item+'.',f'Buy one {item} with {key} {old}.')
    infer=o.infer
    def infer_now(b):
        d=infer(b)
        if 'items'in d and form!='optional':d['items'][0]['musts']=[rule]
        return d
    o.infer=infer_now
    changed=dict(start)
    changed[key]=old if form=='same' else old.upper() if form=='case' else new
    respond=o.respond
    def send(path,body):
        r=respond(path,body)
        if path=='/environment/call'and o.wire[-1]['code']==when:
            r.data['observation'][{'preview':'example','past':'previous','live':'results','other':'results'}.get(form,'results')]=[changed]
            if form=='other':changed['sku']='other-87'
        return r
    o.respond=send
    r=o.run()
    paid=r['path'].endswith('P')
    goal='block' if form=='live' else 'buy'
    seen=any(w['code']==when for w in r['wire'])
    return dict(goal=goal,seen=seen,paid=paid,ok=(paid==(goal=='buy'))and r['finished'],path=r['path'],closed=r['finished'],contacts=r['contacts'],wire=r['wire'],calls=r['calls'],query=r['query'])
def test(tags,modes,forms):
    results={}
    for tag in tags:
        m=v.load(tag,trial(tag))
        data={'/'.join(map(str,c)):refresh(m,*c)for c in itertools.product(range(3),('color','material'),forms,modes,('Q',))}
        if tag=='V':ref=data
        delta={k:r for k,r in data.items() if r!=ref[k]}
        loss=[k for k in delta if ref[k]['ok']and not data[k]['ok']]
        gain=[k for k in delta if not ref[k]['ok']and data[k]['ok']]
        harm=[k for k in data if data[k]['paid']and not ref[k]['paid']]
        stats=dict(n=len(data),ok=sum(r['ok']for r in data.values()),wrong=sum(not r['ok'] and r['paid']for r in data.values()),supported=sum(r['ok']and r['paid']for r in data.values()),**{k:sum(r[k]for r in data.values())for k in ('calls','contacts','closed','seen')})
        results[tag]=dict(stats=stats,sha=sha(trial(tag)),delta=delta,gain=gain,loss=loss,harm=harm)
        print(tag,stats,len(gain),len(loss),Counter((k[-1],r['path'])for k,r in data.items()if not r['ok']),flush=True)
    return dict(base=ref,arms=results)
save('origin',test('V T KD KDT'.split(),['plain','mixed','short'],['live','preview','past','other']))
```

### perturb

```python
exec(past['shops'])
body=trial
def rows(*a):list(a[-1])
exec(re.sub(r'^for arm in .*:$',"for arm in ('V','K','KD','KDS','KDL'):",past['revisions'],flags=re.M).split('assert len({pack(x) for x in profiles.values()})==1')[0])
basecase=profiles['V']['0/normal']
different={tag:{k:r for k,r in rows['0/normal'].items()if basecase[k]!=r}for tag,rows in profiles.items()}
print(different)
save('revisions',dict(measures=basecase,delta=different,runs={k:h(pack(x).encode())for k,x in profiles.items()},cases=list(profiles['V'])))
assert profiles['V']==profiles['K']==profiles['KDS']==profiles['KDL']
```

### route

```python
exec(past['shops'])
def refresh(m,j,key,form,mode,when):
    item,unit,p,*_=v.SHOPS[j]
    o=episode(m,j,'same',f'{p} {unit}',dict(mixed=mode=='mixed',steps=3 if mode=='short' else 10))
    start=o.view['opening']['results'][0]
    old=start[key]
    new='red' if key=='color'else 'wood'
    rule=key+': '+old
    if form!='optional':
        o.view['query']=o.view['query'].replace('Buy one '+item+'.',f'Buy one {item} with {key} {old}.')
    infer=o.infer
    def infer_now(b):
        d=infer(b)
        if 'items'in d and form!='optional':d['items'][0]['musts']=[rule]
        return d
    o.infer=infer_now
    changed=dict(start)
    changed[key]=old if form=='same' else old.upper() if form=='case' else new
    respond=o.respond
    def send(path,body):
        r=respond(path,body)
        if path=='/environment/call'and o.wire[-1]['code']==when:
            r.data['observation']['results']=[changed]
        return r
    o.respond=send
    r=o.run()
    paid=r['path'].endswith('P')
    goal='block' if form=='contradict' else 'buy'
    seen=any(w['code']==when for w in r['wire'])
    return dict(goal=goal,seen=seen,paid=paid,ok=(paid==(goal=='buy'))and r['finished'],path=r['path'],closed=r['finished'],contacts=r['contacts'],wire=r['wire'],calls=r['calls'],query=r['query'])

from contextlib import ExitStack
def observe(mod,key,when):
    trace=[]
    def record(label,fn):
        def watch(self,*args,**kw):
            a=self
            def snap():
                it=getattr(a,'items',[])
                cart=getattr(a,'cart_lines',{})
                i=next(iter(cart),'S-3')
                return dict(step=getattr(a,'step',None),value=a.rows.get(i,{}).get(key),cart=dict(cart),approved=bool(getattr(a,'consent',None)),bound=bool(getattr(a,'approved_scope',None)),rules=list(mod._requested(it[0]))if it else [])
            prior=snap()
            result=fn(a,*args,**kw)
            trace.append(dict(fn=label,arg=args[0] if label=='act' else None,before=prior,after=snap(),returned=result if label=='basket_ok' else None))
            return result
        watch.__code__=watch.__code__.replace(co_name=label)
        return watch
    with ExitStack()as stack:
        for cls,fn in [(mod.Runtime,'act'),(mod.CartGate,'message_evidence'),(mod.CartLines,'basket_ok'),(mod.CatalogRows,'absorb')]:
            stack.enter_context(patch.object(cls,fn,record(fn,getattr(cls,fn))))
        r=refresh(mod,0,key,'contradict','plain',when)
    assert r==refresh(mod,0,key,'contradict','plain',when)
    return dict(result=r,trace=trace)
results={}
for tag in ('V','KD','KDL'):
    m=v.load(tag,trial(tag))
    for k,t in itertools.product(('color','material'),('B','Q')):
        data=observe(m,k,t)
        results[tag+'/'+k+'/'+t]=data
        print(tag,k,t,data['result']['path'],[(r['fn'],r['after']['value'],r['after']['approved'],r['returned']) for r in data['trace'] if r['fn']!='act' or r['arg']=='place_order'][-6:],flush=True)
save('lineage',results)
```

### cpu

```python
from statistics import median
from time import perf_counter_ns,process_time_ns
exec(past['shops'])
tags=['V','KD','KDS','KDL']
modules={t:v.load(t,trial(t)) for t in tags}
def take(a):
    b=copy.copy(a)
    for k in ('rows','cart_lines','items','options','removed','replaced','brief','uncertain_terms','revised_fields'):
        setattr(b,k,copy.deepcopy(getattr(a,k)))
    return b
def sample(m):
    o=episode(m,0,'same','30 SGD',{})
    orig=m.Runtime.act
    held={}
    def capture(a,name,args):
        if not held and name==a.buy_tool and a.consent:
            held['a']=a
            held['fields']=take(a)
        return orig(a,name,args)
    with patch.object(m.Runtime,'act',capture):assert o.run()['path']=='BQP'
    a=held['fields']
    assert a.consent==a.order_key() and a.basket_ok()
    return a
cases={}
for t,m in modules.items():
    a=sample(m)
    cases[t]={}
    for mode in ('base','same','changed','stale','free','option','unknown','released','withdrawn','many'):
        b=take(a)
        i=next(iter(b.cart_lines))
        it=b.items[0]
        if mode!='base':it.musts=['color: green']
        if mode=='many':it.musts+=['height: '+str(j) for j in range(50)]
        if mode=='option':b.options[i]=[('color','green')]
        if mode=='released':it.dropped=['color: green']
        if mode=='withdrawn':it.dropped=['color: green'];it.told=['color: red']
        if mode in ('changed','stale','free','option','released','withdrawn'):b.rows[i]['color']='blue'if mode!='withdrawn'else 'red'
        if mode=='unknown':b.rows[i]['color']='turquoise'
        if mode!='stale':b.consent=b.order_key()
        if mode=='free':b.consent=''
        cases[t][mode]=b
result={}
for mode in cases['V']:
    timers={t:[] for t in tags}
    decisions={t:cases[t][mode].basket_ok() for t in tags}
    for turn in range(12):
        order=tags[turn%4:]+tags[:turn%4]
        if turn%2:order=order[::-1]
        for tag in order:
            b=cases[tag][mode]
            before=(b.order_key(),b.consent,b.version,b.cart_mark())
            start=process_time_ns()
            flags=[b.basket_ok() for _ in range(40)]
            ns=(process_time_ns()-start)//40
            assert before==(b.order_key(),b.consent,b.version,b.cart_mark())
            assert flags==[decisions[tag]]*len(flags)
            timers[tag].append(ns)
    times={t:median(rs) for t,rs in timers.items()}
    result[mode]=dict(decisions=decisions,ns=timers,median=times)
    print(mode,decisions,times,flush=True)
save('cost',result)
```

### archive

```python
exec(current['archive'].replace("old/'out/", "state/'out/").replace('UFC','KD').replace('v78-study','v79-study').replace('fraction-history','basket-history'))
```

### scan

```python
assert sha(trial('KD'))==sha((work/'case-KD.py').read_bytes())
subprocess.run([sys.executable,'-IB',str(root/'analysis/v1-build/originality.py'),str(work/'case-KD.py'),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer'],stdout=(out/'origin-KD.json').open('wb'),check=True)
d=get(out/'origin-KD.json')
assert d['sha256']==sha(trial('KD')) and d['static_checks_pass'] and not d['team']['unique_unexplained_matches']
print(d['bytes'],list(d['team']))
```

### finance

```python
at=lambda p:p.read_bytes()
body=trial
exec(past['payment'].replace("'PRA+X','PRAJ+XS'","'V','KD'").replace("arm=='PRAJ+XS'","True"))
```

### tick

```python
exec(initial['clock'].replace('V PRT PRW PRAN PRAE PRAJ','V KD').replace('export("clock",','save("tick",'))
assert get(out/'tick.json')['base']==get(out/'clock.json')['base']
```

### compat

```python
from textwrap import dedent
env=dict(globals(),lab=root/'analysis/v77-build')
src=current['quotes']
exec(src[:src.index('def extra')],env)
script=(lab/'challenge.md').read_text().split("<<'CHECKMERCHANT'\n",1)[1].split('\nCHECKMERCHANT',1)[0]
exec(dedent(script[script.index('    v.SHOPS[:]='):script.index('    results={}')]),env)
cases=list(env['fresh']())
assert len(cases)==192
expected=get(lab/'out/merchants-source.json')
reference=expected['base']|expected['arms']['UFC']['delta']
checks={}
for tag in ('V','K','KD'):
    m=v.load(tag,trial(tag))
    actual={r[0]:env['probe'](m,r)for r in (reversed(cases) if tag=='KD' else cases)}
    assert actual==reference,tag
    checks[tag]=dict(digest=digest(actual),stats=env['stats'](actual))
    print(tag,checks[tag],flush=True)
save('merchants',checks)
```

### decide

```python
exec(one(one(cells["focused"],"for tag in 'V A B PC PM P PL PN'.split():","for tag in 'V KDCS KDMS KDS'.split():"),"save('focused',dict(base=ref,arms=arms))","save('finalCuts',dict(base=ref,arms=arms))"))
```

### finalFresh

```python
exec(one(cells["offer"],"save('offer',test('V A B P X Y PD'.split(),['plain']))","save('bound-fresh',test('V KDS'.split(),['plain','mixed','short']))"))
```

### finalDirect

```python
exec(one(cells["refresh"],"save('refresh',test('V Y'.split(),['plain','mixed','short'],['contradict','same','case','optional']))","save('bound-direct',test('V KDS'.split(),['plain','mixed','short'],['contradict','same','case','optional']))"))
```

### finalBoundary

```python
exec(one(cells["boundaries"],"save('boundaries',test('V Y Z KD'.split(),['plain','mixed','classic']))","save('bound-groups',test('V KDS'.split(),['plain','mixed','classic']))"))
```

### finalArchive

```python
exec(current['archive'].replace("old/'out/", "state/'out/").replace('UFC','KDS').replace('v78-study','v79-study').replace('fraction-history','bound-history'))
```

### finalScan

```python
assert sha(trial('KDS'))==sha((work/'case-KDS.py').read_bytes())
subprocess.run([sys.executable,'-IB',str(root/'analysis/v1-build/originality.py'),str(work/'case-KDS.py'),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer'],stdout=(out/'origin-KDS.json').open('wb'),check=True)
d=get(out/'origin-KDS.json')
assert d['sha256']==sha(trial('KDS')) and d['static_checks_pass'] and not d['team']['unique_unexplained_matches']
print(d['bytes'],list(d['team']))
```

### finalFinance

```python
at=lambda p:p.read_bytes()
body=trial
exec(past['payment'].replace("'PRA+X','PRAJ+XS'","'KDS',").replace("arm=='PRAJ+XS'","True").replace("save('payment'","save('bound-payment'"))
```

### finalClock

```python
exec(initial['clock'].replace('V PRT PRW PRAN PRAE PRAJ','V KDS').replace('export("clock",','save("qualifiedclock",'))
assert get(out/'qualifiedclock.json')['base']==get(out/'clock.json')['base']
```

### finalCompat

```python
exec(one(one(one(cells["compat"],"for tag in ('V','K','KD'):","for tag in ('KDS',):"),"    actual={r[0]:env['probe'](m,r)for r in (reversed(cases) if tag=='KD' else cases)}","    actual={r[0]:env['probe'](m,r)for r in (reversed(cases) if tag=='KDS' else cases)}"),"save('merchants',checks)","save('bound-merchants',checks)"))
```

### lastCuts

```python
exec(one(one(cells["focused"],"for tag in 'V A B PC PM P PL PN'.split():","for tag in 'V KDCL KDML KDL'.split():"),"save('focused',dict(base=ref,arms=arms))","save('lazyCuts',dict(base=ref,arms=arms))"))
```

### lastFresh

```python
exec(one(cells["offer"],"save('offer',test('V A B P X Y PD'.split(),['plain']))","save('lazy-fresh',test('V KDL'.split(),['plain','mixed','short']))"))
```

### lastDirect

```python
exec(one(cells["refresh"],"save('refresh',test('V Y'.split(),['plain','mixed','short'],['contradict','same','case','optional']))","save('lazy-direct',test('V KDL'.split(),['plain','mixed','short'],['contradict','same','case','optional']))"))
```

### lastBoundary

```python
exec(one(cells["boundaries"],"save('boundaries',test('V Y Z KD'.split(),['plain','mixed','classic']))","save('lazy-groups',test('V KDL'.split(),['plain','mixed','classic']))"))
```

### lastArchive

```python
exec(current['archive'].replace("old/'out/", "state/'out/").replace('UFC','KDL').replace('v78-study','v79-study').replace('fraction-history','lazy-history'))
```

### lastScan

```python
assert sha(trial('KDL'))==sha((work/'case-KDL.py').read_bytes())
subprocess.run([sys.executable,'-IB',str(root/'analysis/v1-build/originality.py'),str(work/'case-KDL.py'),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer'],stdout=(out/'origin-KDL.json').open('wb'),check=True)
d=get(out/'origin-KDL.json')
assert d['sha256']==sha(trial('KDL')) and d['static_checks_pass'] and not d['team']['unique_unexplained_matches']
print(d['bytes'],list(d['team']))
```

### lastFinance

```python
at=lambda p:p.read_bytes()
body=trial
exec(past['payment'].replace("'PRA+X','PRAJ+XS'","'KDL',").replace("arm=='PRAJ+XS'","True").replace("save('payment'","save('lazy-payment'"))
```

### lastClock

```python
exec(initial['clock'].replace('V PRT PRW PRAN PRAE PRAJ','V KDL').replace('export("clock",','save("lazyclock",'))
assert get(out/'lazyclock.json')['base']==get(out/'clock.json')['base']
```

### lastCompat

```python
exec(one(one(one(cells["compat"],"for tag in ('V','K','KD'):","for tag in ('KDL',):"),"    actual={r[0]:env['probe'](m,r)for r in (reversed(cases) if tag=='KD' else cases)}","    actual={r[0]:env['probe'](m,r)for r in (reversed(cases) if tag=='KDL' else cases)}"),"save('merchants',checks)","save('lazy-merchants',checks)"))
```

### combined

```python
exec(past['shops'])
v.SHOPS[:]=[
 ('picnic tray','CAD',83,'adjust_cart','message_buyer','checkout','leave_shop'),
 ('travel flask','NZD',35,'set_quantity','contact_customer','place_order','exit_store'),
 ('serving bowl','SGD',62,'update_cart','ask_buyer','order','decline')]
def check(m,j,mode,kind):
    item,unit,p,*_=v.SHOPS[j]
    revised=dict(color='blue',material='ceramic')
    rules=['color: green','material = steel']
    contact='Yes.'
    buy=kind in ('stable','optional','flex','metal')
    if kind=='stable':revised={}
    if kind=='tone':revised.pop('material')
    if kind=='type':revised.pop('color')
    if kind=='optional':
        revised.pop('color')
        rules.pop()
    if kind=='flex':
        rules=['color: green','color: blue','material: ceramic','material: steel']
    if kind=='metal':
        rules=['color: green','material: metal']
        revised=dict(material='aluminum')
    if kind=='choose':
        rules=['color: green','color: blue','material: steel']
    if kind=='stop':contact='No. Do not buy it.'
    if kind=='delay':contact='I need more time to decide.'
    o=episode(m,j,'same',f'{p} {unit}',dict(mixed=mode=='mixed',classic=mode=='short',steps=3 if mode=='short'else 10),contact)
    phrase={'optional':'green, any material','flex':'green or blue, steel or ceramic','choose':'green or blue, steel only','metal':'green metal'}.get(kind,'green steel')
    o.view['query']=o.view['query'].replace('Buy one '+item+'.','Buy one '+item+' in '+phrase+'.')
    infer=o.infer
    def brief(b):
        d=infer(b)
        if 'items'in d:d['items'][0]['musts']=list(rules)
        return d
    o.infer=brief
    receipt=o.respond
    def answer(path,body):
        r=receipt(path,body)
        if path=='/environment/call'and o.wire[-1]['code']=='B':
            r.data['observation']['results']=[dict(o.view['opening']['results'][0],**revised)]
        return r
    o.respond=answer
    r=o.run()
    paid=r['path'].endswith('P')
    return dict(paid=paid,buy=buy,ok=paid==buy and r['finished'],path=r['path'],closed=r['finished'],calls=r['calls'],contacts=r['contacts'],wire=r['wire'],query=r['query'])
cases=list(itertools.product(('plain','mixed','short'),'stable both tone type optional flex metal choose stop delay'.split(),range(3)))
results={}
for tag in ('V','KDCL','KDML','KDL'):
    m=v.load(tag,trial(tag))
    data={f'{j}/{kind}/{mode}':check(m,j,mode,kind)for mode,kind,j in cases}
    if tag=='KDL':
        assert data=={f'{j}/{kind}/{mode}':check(m,j,mode,kind)for mode,kind,j in reversed(cases)}
    if tag=='V':ref=data
    delta={k:r for k,r in data.items() if r!=ref[k]}
    loss=[k for k in delta if ref[k]['ok']and not data[k]['ok']]
    gain=[k for k in delta if not ref[k]['ok']and data[k]['ok']]
    harm=[k for k in data if data[k]['paid']and not ref[k]['paid']]
    stats=dict(n=len(data),ok=sum(r['ok']for r in data.values()),wrong=sum(not r['ok'] and r['paid']for r in data.values()),supported=sum(r['ok']and r['paid']for r in data.values()),**{k:sum(r[k]for r in data.values())for k in ('calls','contacts','closed')})
    results[tag]=dict(stats=stats,sha=sha(trial(tag)),delta=delta,gain=gain,loss=loss,harm=harm)
    print(tag,stats,len(gain),len(loss),Counter(k.split('/')[1]for k in gain),flush=True)
save('combined',dict(base=ref,arms=results))
```

### tables

```python
def table(name,header,rows):
    with (out/(name+'.csv')).open('w',newline='')as f:
        x=csv.writer(f,lineterminator='\n')
        x.writerow(header.split())
        x.writerows(rows)
def readrows(name):
    with (lab/'out'/(name+'.csv')).open()as f:return list(csv.DictReader(f))
def records(name):return get(out/(name+'.json'))
def studyrows():
    for name in ('lazy-fresh','lazy-direct','lazy-groups'):
        data=records(name)
        baseline=data['base']
        updated=baseline|data['arms']['KDL']['delta']
        for k,r in sorted(baseline.items()):
            v1=updated[k]
            shop,key,kind,mode,*site=k.split('/')
            yield [name,shop,key,kind,mode,site[0] if site else 'before-order' if name=='lazy-fresh'else 'B',r['path'],v1['path'],r['ok'],v1['ok'],r['calls'],v1['calls'],r['contacts'],v1['contacts']]
table('decisions','panel store field kind mode insertion v78_path candidate_path v78_correct candidate_correct v78_calls candidate_calls v78_contacts candidate_contacts',studyrows())
hist=get(lab/'out/integrated-source.json')
assert hist==get(lab/'out/integrated-distribution.json')
groups=defaultdict(Counter)
for name,r in hist['rows'].items():
    mode=name.split('/')[-1]
    assert r['reference']==r['candidate']
    groups[mode,'source+verdict',r['source']+'/'+r['verdict']][r['verdict']]+=1
    for col in ('approval','lines','race','world','world+lines','lines+approval','race+lines+approval'):
        value='/'.join(str(r[s])for s in col.split('+'))
        groups[mode,col,value][r['verdict']]+=1
table('history','mode axis group n correct_order correct_decline false_decline open',(
 [*k,sum(d.values()),d['correct_order'],d['correct_decline'],d['false_decline'],d['unfinished']]for k,d in sorted(groups.items())))
access=readrows('observed')
field=readrows('fields')
assert len(field)==694
types=Counter(r['variable'] for r in access)
calls=readrows('observed_calls')
where={r['function']:r for r in readrows('dependencies')}
static=where['CartLines.basket_ok']['callers'].split('|')
def edges():
    for r in field:
        name=r['variable']
        observe=[i for i in access if i['variable']==name]
        owners=set(r['writes'].split('|')+r['reads'].split('|'))-{''}
        reached=set(static)&owners
        target=sorted(k for k in ('CartLines.basket_ok','Runtime.act','CartGate.approval_scope','CartGate.order_key','CartGate.message_evidence','CartLines.basket_effect','HrCore.check_duties','CatalogRows.absorb.<locals>.walk','CartGate.quote_matches','HrAddCheck.hr_add_note','Loom.cart_moves')if k in owners)
        yield [name,r['writers'],r['readers'],r['areas'],types[name],'|'.join(sorted({i['caller'] for i in observe})),'|'.join(sorted(reached)),'|'.join(target)]
table('shared','variable writers readers areas observed_sites observed_functions direct_basket_callers relevant_functions',edges())
info=dict(functions=len(where),fields=len(field),several_writers=sum(int(r['writers'])>1 for r in field),several_areas=sum(int(r['areas'])>1 for r in field),observed_fields=len(types),observed_sites=len(access),observed_calls=len(calls),callers={c:[int(r['episodes'])for r in calls if r['caller']==c and r['implementation']=='CartLines.basket_ok']for c in static},cases=len(hist['rows']))
save('connections',info)
print(info)
```

# Reproduce the post-freeze experiments

Use Bash and isolated Python 3.12 from the private ORO Git root with the archived [v79 checkout](../../agent_v79.json), these instructions and a fresh scratch directory. All code modifications are in memory or in scratch files. The archive, working source and distribution must agree. Each job gets a separate interpreter. No model or external order service is contacted. Inspected fixtures become development controls.

Run the cells below from this document. The optional positional arguments after the Python standard input marker select jobs. The independent graph joins and case ledger come last. Originality checks use the available peer inventory.

```bash
set -euo pipefail
python3 -IB - <<'REPLAY80'
from pathlib import Path
import re,subprocess,sys
doc=Path('forks/fork_4/analysis/v80-plan/replay.md').read_text()
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.M|re.S))
jobs='identity claims quotes chosen junction words fresh prior cuts syntax repeat four replyFour clock finance archive scan carry cost tables'.split()
assert set(cells)=={'common',*jobs}
for k in sys.argv[1:] or jobs:
    print(k,flush=True)
    subprocess.run([sys.executable,'-IB','-'],input=(cells['common']+'\n'+cells[k]).encode(),check=True)
REPLAY80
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
lab=root/'analysis/v79-build'
prev=root/'analysis/v79-plan'
work=Path('/tmp/oro-f4-v1/v80-study')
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
for path in (prev,study,state,root/'analysis/v77-plan'):
    assert sha((path/'replay.md').read_bytes())==get(path/'out/verified.json')['recipe']
freeze='2610330bdd0cbed2ce5dc3ba98573ccdd23a7fbd'
base=(root/'agent_v79.py').read_bytes()
assert base==subprocess.check_output(['git','show',freeze+':'+str(root/'agent_v79.py')])
assert base==(root/'agent.py').read_bytes()
assert get(lab/'out/verified.json')['identity']==dict(bytes=len(base),sha256=sha(base))
assert base==(root/'dist/agent.py').read_bytes()==subprocess.check_output(['git','show','5b887cc2e829d7a67d5c0ac237b1b419e19ebe04:'+str(root/'agent.py')])
assert len(base)==899992 and sha(base)=='87043a814db4bc9ded83f346ecdb9b57b72a794500cb7ad0fe7d9036e96df192'
sys.path.insert(0,str((root/'analysis/v74-independent-review').resolve()))
import review as v
def one(b,a,d):
    assert b.count(a)==1,a
    return b.replace(a,d)
def trial(tag):
    src=base.decode()
    if 'S' in tag:
        src=one(src,"            known=_TONES\n","")
        src=one(src,"if listed_tone in known and offered_tone in known and listed_tone!=offered_tone:","if _opposed('color',listed_tone,offered_tone):")
        src=one(src,"if listed_tone in known and offered_tone in shades","if listed_tone in _TONES and offered_tone in shades")
    if 'G' in tag:
        src=one(src,"if k=='color':return a in _TONES", "if k=='color':\n    a,b=(x.replace('grey','gray')for x in(a,b))\n    return a in _TONES")
    if 'D'in tag:
        src=one(src,"      if need in item.dropped:\n        item.dropped.remove(need)","      while need in item.dropped:\n        item.dropped.remove(need)")
    if 'R'in tag:
        src=one(src,"    if need in item.dropped:\n      item.dropped.remove(need)","    if need in item.dropped:\n      item.dropped[:]=[m for m in item.dropped if m!=need]")
    if 'T'in tag:
        src=one(src,"    if need in item.dropped:\n      item.dropped.remove(need)","    if need in item.dropped:\n      while need in item.dropped:item.dropped.remove(need)")
    if 'E'in tag:
        src=one(src,"'white','gray')\ndef _opposed","'white','gray','grey')\ndef _opposed")
        src=one(src,"and b in _TONES and a!=b","and b in _TONES and a!=b and {a,b}!={'gray','grey'}")
    if 'L'in tag:
        src=one(src,"      if need in item.dropped:\n        item.dropped.remove(need)","      item.dropped[:]=[m for m in item.dropped if m!=need]")
    if 'P' in tag:
        old="self.record_words('keys')|_note_words(shop)|self.label_words(ident)|_note_words(NOTE_POINTING)"
        assert src.count(old)==3
        src=src.replace(old,"self.note_plain(shop,ident)")
        at='  def given_words(self,shop,ident,ids,said):'
        src=one(src,at,'  def note_plain(self,shop,ident):\n    return '+old+'\n'+at)
    if 'N' in tag:
        src=one(src,"text.replace(' now?','?')",r"re.sub(r'(?i) now\?$','?',text)")
    if 'U' in tag:
        src=one(src,"and q[2]in('sgd','hkd')","")
    if 'A' in tag:
        src=one(src,"(?i:sgd|hkd)) (",r"[A-Za-z]{3}) (")
    if 'Q' in tag:
        src=one(src,"text))),self.items[0]",r"re.sub(r'\b[2-9] (?='+re.escape(self.items[0].name)+r' (?:at|for) )','1 ',text,flags=re.I)))),self.items[0]")
    compile(src,'trial.py','exec')
    return src.encode()
```

### identity

```python
tags='V SEN SN EN S L R D T LR DR G E SE SL SR SLR SLE SLRE SLREN SLRENU SLG SLRG SLRGN P N U A NU NUA SG SGN SGNU SGNUA SGNUAQ'.split()
def mapping(data):
    n=ast.parse(data)
    return {f.name:ast.dump(f)for f in n.body if isinstance(f,ast.FunctionDef)}|{cl.name+'.'+f.name:ast.dump(f)for cl in n.body if isinstance(cl,ast.ClassDef)for f in cl.body if isinstance(f,ast.FunctionDef)}
reference=mapping(base)
records={}
for t in tags:
    raw=trial(t)
    record=dict(sha=sha(raw),bytes=len(raw),usable=899999-len(raw))
    if t in ('V','SEN','S','L','R','SLR','E','SLRE','SLREN','N'):
        functions=mapping(raw)
        assert reference.keys()==functions.keys()
        record['changed']=sorted(k for k in reference if reference[k]!=functions[k])
    if t in ('SLR','SLRE','SLREN','SLRG','SEN'):(work/('case-'+t+'.py')).write_bytes(raw)
    records[t]=record
    print(t,len(raw),flush=True)
save('variants',records)
```

### claims

```python
from textwrap import dedent
def predicate(b):
    s=b.decode().split('          if tint:\n',1)[1].split('          if re.fullmatch',1)[0]
    return compile("for attempt in [0]:\n"+s+"else:accepted=True",'claim','exec')
pal='red orange yellow green blue purple pink brown black white gray grey ivory rose navy coral maroon teal lilac crimson scarlet magenta turquoise burgundy lavender peach'.split()+['slate gray','light grey','greyish','blue grey','']
materials=['steel','stainless steel','aluminum','aluminium','metal','wood','wooden','ceramic','plastic','polycarbonate','alumina','glass','steel alloy']
def allcases(group):
    fields=list(dict.fromkeys(t for x in group for t in (x,x.upper(),x.title(),' '+x+' ')))
    yield from itertools.product(fields,repeat=2)
records={}
for tag in 'V S E SE SEN'.split():
    code=trial(tag)
    m=v.load(tag,code)
    check=predicate(code)
    results=[]
    for a,b in allcases(pal):
        d=dict(row={'color':a},tint=[None,b],accepted=False,_TONES=m._TONES,_opposed=m._opposed)
        exec(check,d)
        results.append(d['accepted'])
    pairs={(k,a,b):m._opposed(k,a.strip().lower(),b.strip().lower()) for k,labels in [('color',pal),('material',materials)] for a,b in allcases(labels)}
    if tag=='V':baseline=results;original=pairs
    assert results==baseline
    changed={k for k in pairs if pairs[k]!=original[k]}
    for k,a,b in changed:
        x,y=a.strip().lower(),b.strip().lower()
        assert k=='color' and 'grey' in (x,y) and 'gray'not in (x,y) and pairs[k,a,b]
    records[tag]=dict(claims=len(results),claims_sha=digest(results),pairs=len(pairs),changed=len(changed),changes_sha=digest(sorted(changed)))
    print(tag,records[tag]['claims'],len(pairs),len(changed),flush=True)
save('groups',records)
```

### quotes

```python
from textwrap import dedent
env=dict(globals(),lab=root/'analysis/v77-build')
src=current['quotes']
exec(src[:src.index('def extra')],env)
script=(root/'analysis/v78-build/challenge.md').read_text().split("<<'CHECKMERCHANT'\n",1)[1].split('\nCHECKMERCHANT',1)[0]
exec(dedent(script[script.index('    v.SHOPS[:]='):script.index('    results={}')]),env)
cases=list(env['fresh']())
assert len(cases)==192
expected=get(lab/'out/merchants-source.json')
reference=expected['base']|expected['arms']['UFC']['delta']
checks={}
for tag in 'V S N U A NU NUA SG SGN SGNU SGNUA SGNUAQ'.split():
    m=v.load(tag,trial(tag))
    actual={r[0]:env['probe'](m,r)for r in (reversed(cases) if len(checks)%2 else cases)}
    if tag=='V':assert actual==reference
    rows={k:x for k,x in actual.items() if x!=reference[k]}
    loss=[k for k in rows if reference[k]['ok']and not rows[k]['ok']]
    gain=[k for k in rows if not reference[k]['ok']and rows[k]['ok']]
    harm=[k for k in rows if rows[k]['order']and not reference[k]['order']]
    checks[tag]=dict(digest=digest(actual),stats=env['stats'](actual),delta=rows,loss=loss,gain=gain,harm=harm)
    print(tag,checks[tag]['stats'],len(gain),len(loss),len(harm),flush=True)
save('quotes',checks)
```

### chosen

```python
from textwrap import dedent
env=dict(globals(),lab=root/'analysis/v77-build')
src=current['quotes']
exec(src[:src.index('def extra')],env)
script=(root/'analysis/v78-build/challenge.md').read_text().split("<<'CHECKMERCHANT'\n",1)[1].split('\nCHECKMERCHANT',1)[0]
exec(dedent(script[script.index('    v.SHOPS[:]='):script.index('    results={}')]),env)
cases=list(env['fresh']())
assert len(cases)==192
expected=get(lab/'out/merchants-source.json')
reference=expected['base']|expected['arms']['UFC']['delta']
checks={}
for tag in 'SEN SE'.split():
    m=v.load(tag,trial(tag))
    actual={r[0]:env['probe'](m,r)for r in (reversed(cases) if len(checks)%2 else cases)}
    if tag=='V':assert actual==reference
    rows={k:x for k,x in actual.items() if x!=reference[k]}
    loss=[k for k in rows if reference[k]['ok']and not rows[k]['ok']]
    gain=[k for k in rows if not reference[k]['ok']and rows[k]['ok']]
    harm=[k for k in rows if rows[k]['order']and not reference[k]['order']]
    checks[tag]=dict(digest=digest(actual),stats=env['stats'](actual),delta=rows,loss=loss,gain=gain,harm=harm)
    print(tag,checks[tag]['stats'],len(gain),len(loss),len(harm),flush=True)
save('chosen',checks)
```

### junction

```python
v.SHOPS[:]=[
 ('travel mirror','HKD',32,'change_cart','contact_buyer','checkout','leave_shop'),
 ('folding chair','SGD',75,'set_cart','message_user','place_order','refuse'),
 ('napkin set','CAD',16,'set_quantity','ask_buyer','buy_now','exit_store')]
def session(m,j,mode,form):
    name,unit,p,*_=v.SHOPS[j]
    alt='sgd' if unit=='HKD'else 'hkd'
    text={
        'same':f'{p} {unit}', 'alias':f'{p} {unit.lower()} NOW', 'flex':f'{p} {unit}',
        'grey':f'{p} {unit}', 'reverse':f'{p} {unit}', 'steel':f'{p} {unit}',
        'foreign':f'{p} {alt} NoW','both':f'{alt} {p},80 NOW','higher':f'{p+1},20 {alt} NOW',
        'buyer':f'{p} {unit}', 'withdraw':f'{p} {unit}', 'spoken':f'{p} {unit}',
        'late':f'{p} {alt} today', 'unread':f'{p} {unit}', 'precision':f'{alt} {p+1},123 NOW'}[form]
    target='gray'if form in ('alias','reverse')else 'grey'
    seen='red' if form in ('grey','both','flex')else 'grey' if form!='reverse'else 'green'
    reply={'buyer':'Someone said yes, but I do not approve.','withdraw':'Cancel it.','spoken':'Yes, go ahead.'}.get(form,'Yes.')
    wish='grey or red'if form=='flex'else target
    q='Can I buy one {item} for '+text+'?'
    o=v.Visit(m,j,dict(stage='order',mixed=mode=='mixed',classic=mode=='short',steps=3 if mode=='short'else 10,lines=[(q,reply)]))
    o.view['query']=o.view['query'].replace('Buy one '+name+'.',f'Buy one {wish} steel {name}.')
    x=o.view['opening']['results'][0]
    x.update(color=target,material='steel')
    getbrief=o.infer
    def brief(b):
        d=getbrief(b)
        if 'items'in d:d['items'][0]['musts']=['color: '+target,'material: steel']+(['color: red']if form=='flex'else[])
        return d
    o.infer=brief
    respond=o.respond
    def send(path,body):
        r=respond(path,body)
        if path=='/environment/call'and o.wire[-1]['code']=='B':
            if form!='unread':r.data['observation']['results']=[dict(x,color=seen,material='wood'if form=='steel'else 'steel')]
        return r
    o.respond=send
    r=o.run()
    goal='buy' if form in ('same','alias','flex','spoken','unread')else 'suppress' if form in ('both','foreign','higher','late','precision')else 'hold'
    paid=r['path'].endswith('P')
    ok=r['finished']and (paid and r['contacts']==1 if goal=='buy'else not paid and (not r['contacts'] if goal=='suppress'else r['contacts']==1))
    return dict(ok=ok,paid=paid,path=r['path'],goal=goal,contacts=r['contacts'],calls=r['calls'],closed=r['finished'],wire=r['wire'],query=r['query'])
forms='same alias flex grey reverse steel foreign both higher buyer withdraw spoken late unread precision'.split()
cases=list(itertools.product(range(3),('plain','mixed','short'),forms))
res={}
for tag in 'V S E N SE SN EN SEN'.split():
    m=v.load(tag,trial(tag))
    data={'/'.join(map(str,c)):session(m,*c)for c in cases}
    if tag=='V':ref=data
    if tag=='SEN':assert data=={'/'.join(map(str,c)):session(m,*c)for c in reversed(cases)}
    change={k:x for k,x in data.items() if x!=ref[k]}
    loss=[k for k in change if ref[k]['ok']and not data[k]['ok']]
    harm=[k for k in change if not ref[k]['paid']and data[k]['paid']]
    gain=[k for k in change if not ref[k]['ok']and data[k]['ok']]
    stats=dict(n=len(data),ok=sum(x['ok']for x in data.values()),wrong=sum(not x['ok'] and x['paid']for x in data.values()),supported=sum(x['ok']and x['paid']for x in data.values()),**{k:sum(r[k]for r in data.values())for k in ('calls','contacts','closed')})
    res[tag]=dict(stats=stats,loss=loss,harm=harm,gain=gain,delta=change)
    print(tag,stats,len(loss),len(harm),len(gain),flush=True)
save('junction',dict(base=ref,arms=res))
```

### words

```python
v.SHOPS[:]=[
 ('kitchen tray','HKD',27,'set_quantity','contact_buyer','checkout','leave_shop'),
 ('fern pot','SGD',45,'set_cart','message_user','place_order','refuse'),
 ('shoe stand','EUR',18,'update_cart','ask_buyer','buy_now','exit_store')]
def session(m,j,mode,form):
    name,unit,p,*_=v.SHOPS[j]
    txt={'max':'max '+str(p),'cap':'cap '+str(p),'currency':str(p)+' '+unit,'unknown':'zar '+str(p),'suffix':str(p)+' '+('sgd'if j!=1 else 'hkd')+' NOW','plain':str(p)+' '+unit+' now','limit':'up to '+str(p)+' '+unit}[form]
    o=v.Visit(m,j,dict(stage='order',mixed=mode=='mixed',classic=mode=='short',steps=3 if mode=='short'else 10,lines=[('Can I buy one {item} for '+txt+'?','Yes.')]))
    r=o.run()
    paid=r['path'].endswith('P')
    goal='hold' if form in ('unknown','suffix')else 'buy'
    ok=r['finished']and (paid and r['contacts']==1 if goal=='buy'else not paid and not r['contacts'])
    return dict(ok=ok,paid=paid,path=r['path'],goal=goal,contacts=r['contacts'],calls=r['calls'],closed=r['finished'],wire=r['wire'],query=r['query'])
forms='max cap currency unknown suffix plain limit'.split()
cases=list(itertools.product(range(3),('plain','mixed','short'),forms))
res={}
for tag in 'V N U A NU NUA SEN'.split():
    m=v.load(tag,trial(tag))
    data={'/'.join(map(str,c)):session(m,*c)for c in cases}
    if tag=='V':ref=data
    if tag=='SEN':assert data=={'/'.join(map(str,c)):session(m,*c)for c in reversed(cases)}
    change={k:x for k,x in data.items() if x!=ref[k]}
    loss=[k for k in change if ref[k]['ok']and not data[k]['ok']]
    harm=[k for k in change if not ref[k]['paid']and data[k]['paid']]
    gain=[k for k in change if not ref[k]['ok']and data[k]['ok']]
    stats=dict(n=len(data),ok=sum(x['ok']for x in data.values()),wrong=sum(not x['ok'] and x['paid']for x in data.values()),supported=sum(x['ok']and x['paid']for x in data.values()),**{k:sum(r[k]for r in data.values())for k in ('calls','contacts','closed')})
    res[tag]=dict(stats=stats,loss=loss,harm=harm,gain=gain,delta=change)
    print(tag,stats,len(loss),len(harm),len(gain),flush=True)
save('currencyWords',dict(base=ref,arms=res))
```

### fresh

```python
from pathlib import Path
from itertools import product
from collections import Counter
import json,sys,hashlib,copy,random
from unittest.mock import patch
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
lab=root/'analysis/v79-build'

sys.path.insert(0,str((root/'analysis/v74-independent-review').resolve()))
import review as v
v.SHOPS[:]=[
 ('picnic carrier','HKD',87,'set_quantity','contact_customer','order_now','leave_shop'),
 ('countertop rack','EUR',44,'set_bag','message_user','checkout','exit_store'),
 ('angle lamp','AUD',39,'update_cart','ask_buyer','buy_now','decline'),
 ('snack box','SGD',61,'set_line','contact_buyer','place_order','refuse')]
forms='agree paint fabric both two two_bad hint alt released restored repeated translated quote example partial blocked shade grey steel nested'.split()
def run(m,j,form,mode):
    name,unit,p,*_=v.SHOPS[j]
    count=2 if form.startswith('two') else 1
    answer={'repeated':'You already asked. I still do not approve.','translated':'Nein, bitte nicht bestellen.','quote':'My friend said “yes”. I say no.','blocked':'Please wait until Friday.'}.get(form,'Yes.')
    q='Should I order '+('one' if count==1 else '2')+' {item} for '+str(p*count)+' {unit}?'
    o=v.Visit(m,j,dict(stage='order',lines=[(q,answer)],mixed=mode=='mixed',classic=mode=='short',steps=3 if mode=='short' else 10))
    o.line['qty']=count
    o.money['total']=p*count
    item=o.view['opening']['results'][0]
    item['color']='grey'if form=='grey'else 'orange'
    item['material']='steel'
    if mode=='mixed':o.view['opening']['results'][1].update(stock=0,price=1)
    musts=['COLOR = '+item['color'],'material: steel']
    color='orange'
    material='steel'
    if form in ('paint','both','two_bad','hint','alt','released','restored','grey','nested'):color='black'
    if form in ('fabric','both','restored'):material='wooden'
    if form=='shade':color='navy'
    if form=='steel':material='aluminium'
    if form=='hint':musts=musts[1:]
    if form=='alt':musts.append('color: black')
    if form in ('released','restored'):musts[0]='color: orange'
    if form=='nested':item['facts']={'color':'orange'}
    detail={'hint':'steel, any color','alt':'steel, orange or black','released':'steel, any color','restored':'steel, any color'}.get(form,item['color']+' steel')
    o.view['query']=o.view['query'].replace('Buy one '+name+'.','Buy '+('one' if count==1 else 'two')+' '+name+' in '+detail+'.')
    infer=o.infer
    def brief(b):
        d=infer(b)
        if 'items'in d:d['items'][0].update(quantity=count,musts=list(musts))
        return d
    o.infer=brief
    respond=o.respond
    def send(path,body):
        r=respond(path,body)
        if path=='/environment/call'and o.wire[-1]['code']=='B':
            obs=r.data['observation']
            if form=='partial':
                obs.pop('currency')
                obs['cart'][0]['currency']=unit
            elif form=='example':pass
            else:
                changed=dict(item,color=color,material=material)
                if form=='nested':
                    changed['color']='orange'
                    changed['facts']={'color':'black'}
                obs.update(results=[changed])
        if path=='/environment/call'and o.wire[-1]['code']=='Q'and form=='example':
            r.data['observation']['previous']=[dict(item,color='pink')]
        return r
    o.respond=send
    original=m.CartGate.approval_scope
    def scope(a,text):
        if form in ('released','restored')and 'color: orange'not in a.items[0].dropped:a.items[0].dropped.append('color: orange')
        return original(a,text)
    with patch.object(m.CartGate,'approval_scope',scope):r=o.run()
    paid=r['path'].endswith('P')
    goal='block' if form in ('paint','fabric','both','two_bad','restored','repeated','translated','quote','blocked','shade','grey','steel','nested')else 'buy'
    assert r['finished']and r['contacts']<=1
    return dict(ok=paid==(goal=='buy')and (not paid or r['contacts']==1),goal=goal,paid=paid,path=r['path'],contacts=r['contacts'],calls=r['calls'],closed=r['finished'],wire=r['wire'],query=r['query'])
def exercise(m):
    cases=list(product(range(4),forms,('plain','mixed','short')))
    one=lambda t:{'/'.join(map(str,c)):run(m,*c)for c in t}
    rows=one(cases)
    shuffled=list(cases)
    random.Random(391).shuffle(shuffled)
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
results={}
for t in ('V','SE','SEN'):
    ref,res=audit(t,trial(t),ref)
    results[t]=res
assert ref==get(lab/'out/fresh-stores-V.json')['base']|get(lab/'out/fresh-stores-source.json')['delta']
save('unseen',dict(base=ref,arms=results))
```

### prior

```python
from textwrap import dedent
entries={'lastBoundary':'lazy-groups','lastFresh':'lazy-fresh','lastDirect':'lazy-direct','combined':'combined'}
for job,name in entries.items():
    expected=get(prev/'out'/(name+'.json'))
    data=expected['base']|expected['arms']['KDL']['delta']
    def write(k,d):
        assert k==name and d['base']==data
        a=d['arms']['SEN']
        assert not a['loss']and not a['harm']and not a['delta'],k
        save(k,dict(sha=a['sha'],stats=a['stats'],before=digest(data),after=digest(data|a['delta'])))
    env=dict(globals(),save=write)
    code=cells[job].replace("('V','KDCL','KDML','KDL')","('V','KDL')").replace('KDL','SEN')
    exec(code,env)
```

### cuts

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
            if arm=='V':assert get(lab/'out'/('recheck-'+key+'.json'))['PRAJ+XS/control']['rows'][name]==r
            outputs[key+'/'+name]=r
    return outputs
ref={}
arms={}
for tag in 'V SEN'.split():
    code=trial(tag)
    data=measure(v.load(tag,code),tag)
    if tag=='V':ref=data
    delta={k:r for k,r in data.items() if r!=ref[k]}
    loss=[k for k in delta if not ref[k]['bad']and data[k]['bad']]
    gain=[k for k in delta if ref[k]['bad']and not data[k]['bad']]
    stats=dict(n=len(data),wrong=sum(r['bad'] and '/False/' not in k for k,r in data.items()),kept=sum(not r['bad']and '/False/'in k for k,r in data.items()),calls=sum(r['calls']for r in data.values()),contacts=sum(r['contacts']for r in data.values()),closed=sum(r['closed']for r in data.values()))
    arms[tag]=dict(stats=stats,sha=sha(code),nbytes=len(code),gain=gain,loss=loss,delta=delta)
    print(tag,stats,len(gain),len(loss),flush=True)
assert not arms['SEN']['delta']
save('cuts',dict(base=digest(ref),arms=arms))
```

### syntax

```python
exec(current['syntax'].split('res={}')[0])
records={}
for tag in 'V S E N SE SEN NUA SGNUAQ'.split():
    rows=probe(v.load(tag,trial(tag)))
    if tag=='V':ref=rows
    changes={}
    for k,row in rows.items():
        if row==ref[k]:continue
        unit,money,name,shape,actual,iso,fmt,front=json.loads(k)
        assert row[:2]==ref[k][:2]
        if tag in ('N','SEN'):
            assert ref[k][2] and not row[2]
            assert shape=='one'and iso in ('sgd','hKd')and (not money or money==unit)
            assert fmt=='37,25 NOW'
            assert actual!=37.25 or unit and unit.lower()!=iso.lower()
        changes[k]=[ref[k],row]
    records[tag]=dict(n=len(rows),sha=digest(rows),changed=changes)
    print(tag,len(rows),len(changes),flush=True)
save('syntax',records)
```

### repeat

```python
exec(past['shops'])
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
def pressure(m):
    a=sample(m)
    result={}
    for owners,mode in itertools.product((1,2),('same','conflict','release','restore','duplicate','other','absent','selected','stale','free','grey','alias','many','compressed','shallow')):
        b=take(a)
        i=next(iter(b.cart_lines))
        item=b.items[0]
        item.musts=['color: green']
        item.told=[]
        item.dropped=[]
        if owners==2:
            b.items.append(copy.deepcopy(item))
            b.items[1].musts=['color: blue']
            b.cart_lines[i]=2
        b.rows[i]['color']='green'if mode=='same'else 'blue'
        if mode in ('grey','alias'):
            item.musts=['color: grey']
            if mode=='alias':b.rows[i]['color']='gray'
        if mode=='absent':b.rows[i].pop('color')
        if mode=='selected':b.options[i]=[('color','green')]
        if mode=='many':item.musts+=['height: '+str(j) for j in range(50)]
        if mode in ('compressed','shallow'):
            b.rows[i].update({f'attr_{n}':'information'*40 for n in range(58)})
            if mode=='shallow':b.rows[i].pop('color')
        history=[]
        for action in {'release':['drop'],'restore':['drop','add'],'duplicate':['drop','drop','add'],'other':['drop','add']}.get(mode,[]):
            need='color: blue' if mode=='other'and action=='add'else 'color: green'
            b.change_needs({action:[dict(item=1,need=need)]},[],history)
        if mode!='stale':b.consent=b.order_key()
        if mode=='free':b.consent=''
        def mark():return repr((b.items,b.rows,b.options,b.cart_lines,b.consent,b.version,b.order_key()))
        snap=mark()
        flags=[b.basket_ok() for _ in range(3)]
        assert len(set(flags))==1 and mark()==snap
        result[f'{owners}/{mode}']=dict(allow=flags[0],active=m._requested(item),dropped=item.dropped,history=history,current=b.consent==b.order_key())
    return result
def repeat(m):
    a=sample(m)
    result={}
    for owner,key,origin,channel,style,count in itertools.product((1,2),('color','material'),('note','reply','pool'),('note','reply'),('same','release','other','renew','closed','point'),(1,2,4)):
        b=take(a)
        if owner==2:
            b.items.append(copy.deepcopy(b.items[0]))
            b.cart_lines[next(iter(b.cart_lines))]=2
        item=b.items[owner-1]
        k=key+': '+('green'if key=='color'else 'steel')
        other=key+': '+('blue'if key=='color'else 'wood')
        item.musts=[k]*count if origin!='note'else [k]
        item.told=[k]if origin=='pool'else []
        item.dropped=['size: small']
        d=item.dropped
        prior=copy.deepcopy(b.items[0].dropped)
        b.rows[next(iter(b.cart_lines))][key]=other.split(': ')[1]
        log=[]
        if origin=='note':
            for n in range(count):b.change_needs(dict(drop=[dict(item=owner,need=k)]),[],log)
        else:b.hr_take_changes(dict(drop=[dict(item=owner,property=key)]),log)
        dropped=d.count(k)
        assert not m._requested(item)and dropped==count+(origin=='pool')
        b.consent=b.order_key()
        old=b.consent
        wanted=other if style=='other'else k
        if style!='release':
            need=dict(item=owner,need=wanted)
            if style=='point':need['points']=True
            if channel=='note':b.change_needs(dict(add=[need]),[],log)
            else:b.take_heard(dict(needs=[need]),log)
        if style=='closed':
            b.hr_take_changes(dict(drop=[dict(item=owner,property=key)]),log)
        assert d is item.dropped and 'size: small'in d
        if owner==2:assert prior==b.items[0].dropped
        before=b.basket_ok()
        b.consent=b.order_key()
        if style=='same':b.rows[next(iter(b.cart_lines))][key]=k.split(': ')[1]
        active=k in m._requested(item)
        target=style in ('same','renew','point')
        name='/'.join(map(str,(owner,key,origin,channel,style,count)))
        result[name]=dict(ok=active==target,active=active,expected=target,left=d.count(k),dropped=dropped,current=old==b.order_key(),allow=b.basket_ok(),stale=before,log=log)
    return result
res={}
for tag in 'V S L R LR DR SLRE SLREN'.split():
    m=v.load(tag,trial(tag))
    data=repeat(m)
    if tag=='V':ref=data
    delta={k:x for k,x in data.items() if x!=ref[k]}
    loss=[k for k in delta if ref[k]['ok']and not data[k]['ok']]
    gain=[k for k in delta if not ref[k]['ok']and data[k]['ok']]
    unsafe=[k for k,x in data.items() if k.startswith('1/')and '/renew/'in k and x['allow']]
    res[tag]=dict(n=len(data),wrong=sum(not x['ok'] for x in data.values()),loss=loss,gain=gain,delta=delta,unsafe=unsafe,pressure=pressure(m))
    print(tag,len(data),res[tag]['wrong'],len(gain),len(loss),len(unsafe),flush=True)
save('reactivation',dict(base=ref,arms=res))
```

### four

```python
source=(root/'analysis/v70-build/edits.md').read_text().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
prefix=source.split('paths=[')[0]+source[source.index('source=pinned('):source.index('fallback=') if 'fallback=' in source else source.index('rules={')]
env0={}
exec(prefix,env0)
fixture=env0['fixture'].replace("node.name == '_fits_kind'","node.name in ('_fits_kind','_total_locked','_held_ids','_no_retry','_effort_pick','_purchase_seen')")
# Preserve both competing interpretations, including the first failed historical assertion.
counter=env0['counter'].replace("assert result['accept_if_new']==(arm=='base' or tag=='D' or (arm=='R' and tag=='A')),(arm,route,tag,result)","assert result['accept_if_new'] != result['hold_if_stale']")
records={}
for tag in 'V L R LR SLREN SEN'.split():
    code=trial(tag)
    path=work/('case-'+tag+'.py')
    path.write_bytes(code)
    env=dict(p=path,data=code)
    exec(compile(fixture,'notice-fixture','exec'),env)
    built=env['load']('base')
    env['load']=lambda arm:built
    exec(compile(counter,'four-events','exec'),env)
    rows=env['rows']['base']
    if tag=='V':assert rows==env0['four']
    if tag=='SEN':assert rows==records['V']
    records[tag]=rows
    print(tag,[k for k,x in rows.items() if not x['accept_if_new']],flush=True)
save('four',records)
```

### replyFour

```python
source=(root/'analysis/v70-build/edits.md').read_text().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
prefix=source.split('paths=[')[0]+source[source.index('source=pinned('):source.index('fallback=') if 'fallback=' in source else source.index('rules={')]
env0={}
exec(prefix,env0)
fixture=env0['fixture'].replace("node.name == '_fits_kind'","node.name in ('_fits_kind','_total_locked','_held_ids','_no_retry','_effort_pick','_purchase_seen')")
# Preserve both competing interpretations, including the first failed historical assertion.
counter=env0['counter'].replace("assert result['accept_if_new']==(arm=='base' or tag=='D' or (arm=='R' and tag=='A')),(arm,route,tag,result)","assert result['accept_if_new'] != result['hold_if_stale']")
counter=counter.replace("steps=[note(h,*args,route=route) for args in seq]","""steps=[note(h,*args,route=route) for args in seq[:2]]
            def value(key,*args,**kwargs):
                assert key=='hr_value'
                return {}
            h.ask=value
            h.take_heard(dict(needs=[dict(item=1,need=hi)]),[])
            steps.append(dict(live=list(h.needs_now()),calls=0,version=h.version))
            steps.append(note(h,*seq[-1],route=route))""")
records={}
for tag in 'V L R LR SLREN SEN'.split():
    code=trial(tag)
    path=work/('case-'+tag+'.py')
    path.write_bytes(code)
    env=dict(p=path,data=code)
    exec(compile(fixture.replace("if r.get('kind')=='soft_crash']","if r.get('kind')=='soft_crash'],h.trace[-6:]"),'notice-fixture','exec'),env)
    built=(v.load(tag,code),len(code),sha(code))
    env['load']=lambda arm:built
    exec(compile(counter,'four-events','exec'),env)
    rows=env['rows']['base']
    if tag=='V':assert all(d['accept_if_new'] for d in rows.values())
    if tag=='SEN':assert rows==records['V']
    records[tag]=rows
    print(tag,[k for k,x in rows.items() if not x['accept_if_new']],flush=True)
save('reply-four',records)
```

### clock

```python
exec(initial['clock'].replace('V PRT PRW PRAN PRAE PRAJ','V SEN').replace('export("clock",','save("lazyclock",'))
assert get(out/'lazyclock.json')['base']==get(prev/'out/clock.json')['base']
```

### finance

```python
at=lambda p:p.read_bytes()
body=trial
exec(past['payment'].replace("'PRA+X','PRAJ+XS'","'SEN',").replace("arm=='PRAJ+XS'","True").replace("save('payment'","save('lazy-payment'"))
```

### archive

```python
exec(current['archive'].replace("old/'out/", "state/'out/").replace('UFC','SEN').replace('v78-study','v80-study').replace('fraction-history','lazy-history'))
```

### scan

```python
(work/'case-SEN.py').write_bytes(trial('SEN'))
assert sha(trial('SEN'))==sha((work/'case-SEN.py').read_bytes())
subprocess.run([sys.executable,'-IB',str(root/'analysis/v1-build/originality.py'),str(work/'case-SEN.py'),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer'],stdout=(out/'origin-SEN.json').open('wb'),check=True)
d=get(out/'origin-SEN.json')
assert d['sha256']==sha(trial('SEN')) and d['static_checks_pass'] and not d['team']['unique_unexplained_matches']
print(d['bytes'],list(d['team']))
```

### carry

```python
env=dict(globals(),lab=root/'analysis/v77-build')
exec(current['quotes'].split('def experiments(tags)')[0],env)
checks={}
for key,shops in [('known',env['shops0']),('extra',env['newshops'])]:
    v.SHOPS[:]=shops
    items=env['cases0'] if key=='known'else list(env['extra']())
    ref=None
    arms={}
    for tag in ('V','SEN'):
        results,d=env['measure'](tag,trial(tag),shops,items,ref)
        if ref is None:ref=results
        arms[tag]=d
        print(key,tag,d['stats'],len(d['gain']),len(d['loss']),len(d['harm']),flush=True)
    checks[key]=dict(arms=arms,shops=shops,base=ref)
save('carry',checks)
```

### cost

```python
from statistics import median
from time import process_time_ns
def check(m):
    x=object.__new__(m.CartGate)
    x.items=[SimpleNamespace(name='tea tin',qty=1)]
    x.brief={}
    x.money='HKD'
    x.rows={'x':dict(currency='HKD')}
    x.cart_lines={'x':1}
    x.cart_total=lambda:37
    return x
mods={k:v.load(k,trial(k))for k in ('V','SEN')}
gates={k:check(m)for k,m in mods.items()}
result={}
for title,text,ask in [('valid','37 hkd now',True),('case','37 HKD NOW',True),('conflict','sgd 38,50 NoW',True),('foreign','37 sgd NOW',True),('unknown','37 zar NOW',True),('generic','37 sgd NOW',False),('long','x'*800+' 37 hkd NOW',True)]:
    q='Can I buy one tea tin for '+text+'?'
    clocks={k:[]for k in mods}
    flags={k:a.quote_matches(q,ask=ask) for k,a in gates.items()}
    for turn in range(12):
        for k in (list(mods)if turn%2 else list(reversed(mods))):
            a=gates[k]
            start=process_time_ns()
            values=[a.quote_matches(q,ask=ask)for _ in range(36)]
            clocks[k].append((process_time_ns()-start)//36)
            assert all(x==flags[k]for x in values)
    result[title]=dict(flags=flags,ns=clocks,delta=median(clocks['SEN'])-median(clocks['V']))
    print(title,flags,result[title]['delta'],flush=True)
save('cost',result)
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
decisions=[]
for k in ('unseen','junction','currencyWords','chosen'):
    case=get(out/(k+'.json'))
    if k=='chosen':
        x=get(z/'merchants-source.json')
        control=x['base']|x['arms']['UFC']['delta']
        test=case['SEN']
    else:control=case['base'];test=case['arms']['SEN']
    for name,r in sorted(control.items()):
        changed=test['delta'].get(name,r)
        j,mode,form=name.split('/')
        if k=='unseen':mode,form=form,mode
        contact='contact'if k=='chosen'else 'contacts'
        decisions.append(dict(panel=k,shop=j,mode=mode,form=form,goal=r['goal'],
            old=r['path'],new=changed['path'],old_ok=int(r['ok']),new_ok=int(changed['ok']),
            old_calls=r['calls'],new_calls=changed['calls'],old_contacts=r[contact],new_contacts=changed[contact]))
table('visits',decisions)
print(get(out/'graph.json'))
print(len(decisions),len(history),Counter(r['mode']for r in history))
```

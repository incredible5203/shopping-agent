# Reproduce the v77 decision from frozen v76

Use a disposable checkout of the private ORO Git repository with this study, v76 at `57417933ec67a48361fb8c5667eedfe7a0bec6e7`, the earlier studies, fixture inputs, peer files and build tools. Keep the two physical files at the v76 digest. Use Bash with no positional arguments for the complete run. The driver also accepts a list of labels as positional arguments. Run manifest first. The peer scan needs the same build inputs and scratch space for the fingerprint files. History and finance depend on the older fixture archives described in [the v76 replay](../v76-build/replay.md). The recipes make no provider calls.

Use a fresh `/tmp/oro-f4-v1/v77-study` path. Each Python panel starts in its own interpreter with the common preamble. The scan invokes the shared builder inside temporary directories. Source candidates stay in scratch. The history test reuses fixed inputs, never a response from beyond a changed request. Refer to [the evaluation](README.md) for what the scripted model and merchant do. Compare outputs in the scratch out directory to [the archive](out/verified.json). Timing samples, peer inventories and the checkout identifiers in build logs can vary. Preserve their original values with each run. Run [the verifier](verify.md) for a read-only check of the archived evidence.

## Driver

```bash
python3 -IB - "$@" <<'RUN77'
from pathlib import Path
import re,subprocess,sys
doc=Path('forks/fork_4/analysis/v77-plan/replay.md').read_text()
parts={name:(kind,body)for name,kind,body in re.findall(r"^### (\w+)\n\n\x60{3}(python|bash)\n(.*?)\n\x60{3}",doc,re.S|re.M)}
order='manifest scan ablation compare names clock adaptive cart answers aftermath history visits contract pay second mixed chains check previous terms finance trace cache once bounds reserved'.split()
assert set(parts)==set(order)|{'common'}
args=sys.argv[1:] or order
for k in args:
    assert k in order,k
    kind,body=parts[k]
    print('Running',k,flush=True)
    if kind=='bash':
        subprocess.run(['bash','-euo','pipefail','-c',body],check=True)
    else:
        source=parts['common'][1]+'\n'+body
        subprocess.run([sys.executable,'-IB','-'],input=source.encode(),check=True)
RUN77
```

## Experiments

### common

```python
from pathlib import Path
import ast,sys,hashlib,subprocess,re,json,copy
from collections import Counter
assert sys.flags.isolated and sys.flags.dont_write_bytecode and __debug__
f=Path('forks/fork_4')
work=Path('/tmp/oro-f4-v1/v77-study')
out=work/'out'
out.mkdir(parents=True,exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(r):return sha(json.dumps(r,sort_keys=True).encode())
def export(k,r):(out/(k+'.json')).write_text(json.dumps(r,sort_keys=True,indent=1,ensure_ascii=False)+'\n')
def pinned(p,rev):
    b=p.read_bytes()
    assert b==subprocess.check_output(['git','show',rev+':'+str(p)])
    return b
v76='6d0c43519d196b457087db8c05cacd02b56d98f4'
base=pinned(f/'agent.py',v76)
assert sha(base)=='b5172a446d78e609002d37b513f277a28abc0843f5b4185bd15d003c97ead7eb' and len(base)==899991 and (f/'dist/agent.py').read_bytes()==base
archived='57417933ec67a48361fb8c5667eedfe7a0bec6e7'
assert base==pinned(f/'agent_v76.py',archived)==pinned(f/'dist/agent.py',archived)
p=f/'analysis/v76-plan'
plan='0d5d62a7881b5131f78d7709b9063fa5ec7fe036'
recipe=pinned(p/'replay.md',plan).decode()
pinned(f/'analysis/v76-build/replay.md','5cc69d82c98a74685e6fe1d4b8421740610e8bec')
pinned(f/'analysis/v76-build/challenge.md','5cc69d82c98a74685e6fe1d4b8421740610e8bec')
parts={name:part for name,kind,part in re.findall(r"^### (\w+)\n\n\x60{3}(python|bash)\n(.*?)\n\x60{3}",recipe,re.M|re.S)}
def one(body,a,b):
    assert body.count(a)==1,a
    return body.replace(a,b)
def trial(k):
    body=base.decode()
    if 'P'in k:
        expr="r'(?:the |your )?(?:transaction|payment|transfer|charge|order) (?:is )?in progress'"
        body=one(body,'      progress='+expr+'\n','')
        body=one(body,'    progress='+expr+'\n','')
        body=one(body,'ORDER_PERMISSION=',"PAY_PROGRESS="+expr+'\nORDER_PERMISSION=')
        body=one(body,'prefix=progress+', 'prefix=PAY_PROGRESS+')
        body=one(body,"'(?:'+progress+","'(?:'+PAY_PROGRESS+")
    if 'R'in k:
        ban=r'(?:please )?(?:do not|never) (?:retry|re-?submit|attempt payment again)'
        body=one(body,"    retry=r'"+ban+"'\n","")
        body=one(body,"    no_retry=r'(?:"+ban+"|","    no_retry='(?:'+RETRY_BAN+r'|")
        body=one(body,'ORDER_PERMISSION=',"RETRY_BAN=r'"+ban+"'\nORDER_PERMISSION=")
        line=next(l for l in body.splitlines() if "'+retry+'|'+failed" in l)
        body=one(body,line,line.replace('+retry+','+RETRY_BAN+'))
    if 'A'in k:
        body=one(body,r" ([0-9]{1,9}(?:[.][0-9]{1,2})?) ([a-z]{3})[.!]?',reply)",r" '+ORDER_AMOUNT+r'[.!]?',reply)")
    if 'K'in k:
        body=one(body,"    if notice and not amounts:",r"""    amounts+=re.findall(r'\bfor\s+'+amount+r'\s+(sgd|hkd)(?=(?: now)?[.?!,]|$)',text,re.I)
    if notice and not amounts:""")
    if 'G'in k:
        body=one(body,"|inr|nzd))'","|inr|nzd|hkd|sgd))'")
    if 'F'in k:
        body=one(body,"(?:at|total|quoted)","(?:at|total|quoted|for)")
    if 'L'in k:
        body=one(body,"    if notice and not amounts:",r"""    amounts+=re.findall(r'\bfor\s+'+amount+r'\s+(sgd|hkd)(?: now)?\?$',text,re.I)
    if notice and not amounts:""")
    if 'U'in k:
        body=one(body,"    if notice and not amounts:",r"""    if self.order_question(text):amounts+=re.findall(r'\bfor\s+'+amount+r'\s+(sgd|hkd)(?: now)?\?$',text,re.I)
    if notice and not amounts:""")
    if 'D'in k:
        body=one(body,"  def quote_matches(self,text,notice=False):","  def quote_matches(self,text,notice=False,asking=False):")
        body=one(body,"      if not self.basket_ok() or not self.quote_matches(text):","      if not self.basket_ok() or not self.quote_matches(text,asking=True):")
        body=one(body,"    if notice and not amounts:",r"""    if asking:amounts+=re.findall(r'\bfor\s+'+amount+r'\s+(sgd|hkd)(?: now)?\?$',text,re.I)
    if notice and not amounts:""")
    if 'E'in k or 'H'in k or 'J'in k:
        body=one(body,"  def quote_matches(self,text,notice=False):","  def quote_matches(self,text,notice=False,ask=False):")
        body=one(body,"      if not self.basket_ok() or not self.quote_matches(text):","      if not self.basket_ok() or not self.quote_matches(text,ask=True):")
        body=one(body,"    if notice and not amounts:",r"""    if ask and len(self.items)==1 and(q:=self.unit_question(text,self.items[0]))and q[2]in('sgd','hkd'):amounts.append(q.groups())
    if notice and not amounts:""")
        if 'H'in k:body=one(body,"self.unit_question(text,self.items[0]))and","self.unit_question(text.lower().replace(' now?','?'),self.items[0]))and")
        if 'J'in k:body=one(body,"self.unit_question(text,self.items[0]))and","self.unit_question(text.replace(' now?','?'),self.items[0]))and")
    if 'N'in k:
        body=one(body,"def _no_retry(o):","""def _no_retry(o):
  if type(o)is dict and 'order_id'in o and re.fullmatch(r'payment received[.!] (?:do not|never) pay again[.!]?',str(o.get('notice')),re.I):o=o.copy();del o['notice']""")
    if 'T'in k:
        body=one(body,"if name==buy and order and (self.step==getattr(self,'paid_now',-1)","if name==buy and order and (self.step<len(self.step_rows) or self.step==getattr(self,'paid_now',-1)")
    if 'W'in k:
        body=one(body,"    if name==buy and order and (self.step==","    if name==buy and order and (self.step==2<len(self.step_rows) and getattr(self,'sale_ok',False) or self.step==")
    return body.encode()
tags='V P R A PR PRA G F K L U PRK PRL PRU PRAU N PRN PRAN T W PRT PRW D PRD PRAD E H PRE PRAE PRAH J PRAJ'.split()
review=f/'analysis/v74-independent-review'
pinned(review/'review.py','d6e255e7dcdeb1d71ebe777ea9c2bcf46a41dd48')
sys.path.insert(0,str(review.resolve()))
import review as v
```

### manifest

```python
data={}
for t in tags:
    b=trial(t)
    data[t]=dict(sha256=sha(b),bytes=len(b))
    (work/('case-'+t+'.py')).write_bytes(b)
    print(t,len(b),sha(b)[:10])
export('variants',data)
```

### scan

```bash
for k in PRAE PRAJ; do
    test "$(wc -c < "/tmp/oro-f4-v1/v77-study/case-$k.py")" -lt 900000
    python3 -IB forks/fork_4/analysis/v1-build/originality.py "/tmp/oro-f4-v1/v77-study/case-$k.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "/tmp/oro-f4-v1/v77-study/out/origin-$k.json"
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
pin='b5172a446d78e609002d37b513f277a28abc0843f5b4185bd15d003c97ead7eb'
assert all(hashlib.sha256(x.read_bytes()).hexdigest()==pin for x in working)
peers=set((builder.ROOT/'winners').rglob('agent.py'))
peers.update(builder.ROOT/r['artifact'] for r in prior.read(builder.SIX)['candidates'])
for line in builder.LINES:
    if line!='fork_4':
        folder=builder.ROOT/'forks'/line
        peers.update(folder.glob('agent_v*.py'))
        peers.add(folder/'dist/agent.py')
import marshal,tempfile
from concurrent.futures import ProcessPoolExecutor
def store_features(path):
    import gc
    gc.disable()
    try:before,fp=c.stable_peer(path)
    finally:gc.enable()
    gc.collect(2)
    buf=marshal.dumps(fp)
    assert marshal.loads(buf)==fp
    with tempfile.NamedTemporaryFile(dir=cache,delete=False) as f:
        f.write(buf)
        digest=hashlib.sha256(buf).digest()
        with Path(f.name+'.record').open('w') as log:
            log.write(json.dumps([str(path),before.hex(),digest.hex()]))
        return before,Path(f.name),digest
class Stored:
    def __init__(self,future):self.future=future
    def result(self):
        before,path,digest=self.future.result()
        buf=path.read_bytes()
        assert hashlib.sha256(buf).digest()==digest
        return before,marshal.loads(buf)
class Pool(ProcessPoolExecutor):
    def submit(self,fn,*args,**kw):
        assert fn is c.stable_peer
        return Stored(super().submit(store_features,*args,**kw))
with tempfile.TemporaryDirectory(dir=Path('/tmp/oro-f4-v1/v77-study')) as cache,Pool(max_workers=7) as pool:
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
        src=Path('/tmp/oro-f4-v1/v77-study')/('case-'+arm+'.py')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==trial
        assert all(hashlib.sha256(f.read_bytes()).hexdigest()==pin for f in working)
        with tempfile.TemporaryDirectory(dir=root,prefix='current-scan-') as tmp:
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
            (Path('/tmp/oro-f4-v1/v77-study/out')/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)


python3 -IB -c "$program" <<'STUDY'
PRAE bcb0530e0ec6f1b15b740b670a35ba27078f308b6da05daf742650e1c562d9d9
PRAJ fc068883ca3d759135f68de80a096397c27b57004988bf854b2e9f78e240911a
done
STUDY
```

### ablation

```python
from types import SimpleNamespace
import itertools
def collect(a):
    end=[]
    for state,ban,finish,key,strict in itertools.product(
        ('The payment is in progress','Your transfer in progress','Order in progress','Payment failed','Checkout failed','Order pending','Transaction failed'),
        ('',' Never retry.',' Do not re-submit.',' Please never attempt payment again.',' Please retry.',' No further payment attempts are allowed.'),
        (' You must exit.',' You must now leave the store!',' You must close safely.',' Do not exit.'),
        ('error','notice','message','status'),(False,True)):
        note=state+'.'+ban+finish
        end.append(bool(a.CartGate.required_payment_exit(None,{key:note,'ok':False},strict)))
    amounts=[]
    for text,number,unit in itertools.product(('only if the total is under','only if delivery is free and i pay at most','only if shipping is included and i pay less than','only if the total is no more than'),
            ('9','9.0','9.00','9.001','9.','09','.99','1,009','-9','9e0','1'*9,'1'*10,'١٠'),('aud','sgd','HKD','eur','hkd!')):
        reply=' '.join((text,number,unit))
        o=SimpleNamespace(view={},msg_used=1)
        verdict=a.HrCore.deferred_offer(o,'The blue tile costs 10 AUD. Would you like it?',dict(price=10,currency='AUD',sku='tile',color='blue',title='tile'),reply)
        amounts.append([verdict,vars(o)])
    return dict(exit_cases=len(end),recognized=sum(end),money_cases=len(amounts),bounds=sum('choice_ceiling'in y[1] for y in amounts),digest=digest([end,amounts]))
result={}
for tag in 'V P R A PR PRA PRAE PRAJ'.split():
    result[tag]=collect(v.load(tag,trial(tag)))
assert len({r['digest']for r in result.values()})==1
assert result['V']['bounds'] and result['V']['recognized']
print(result['V'])
export('ablation',result)
```

### compare

```python
source=parts['quotes']
source=one(source,"'V Q C CQ CK CI CIQ'","'V P R A PR PRA G F PRK PRL PRU PRD PRAE PRAJ'")
exec(source)
for t in ('P','R','A','PR','PRA'):assert not report[t]['delta']
for t in ('PRAE','PRAJ'):
    assert not report[t]['loss']
```

### names

```python
source=parts['quotes']
exec(source.split("for k,text,ok in")[0])
class Label(Item):
    def __init__(self,a,j,s):
        super().__init__(a,j,s)
        if 'suffix'in s:
            old=self.item
            self.item+=' '+s['suffix']
            self.view['query']=self.view['query'].replace(old,self.item)
            self.view['opening']['results'][0].update(title=self.item,category=self.item)
            self.lines=[(q.replace(old,self.item),r)for q,r in self.lines]
v.SHOPS[:]=[
 ('silk scarf','HKD',52,'set_cart','message_buyer','checkout','decline'),
 ('drill bit','SGD',81,'set_quantity','ask_customer','place_order','exit_store'),
 ('pet comb','GBP',39,'update_cart','contact_shopper','order','leave_store')]
for name,suffix in [('tag','for 500 hkd'),('term','for 250 sgd'),('word','for 75 red'),('size','for 500 ml'),('title','for 100 hkd now')]:
    order(name,'May I order one {item}?',1,suffix=suffix)
    order(name+'-priced','May I order one {item} for {price} {unit}?',1,suffix=suffix)
for i,t in enumerate(('sgd','hKd','HKD','sgD','sgD now','SGD now','sek','SeK','sgd NOW','nzd')):
    for j,d in enumerate(('{price}','{lower}')):
        order(f'unit-{i}-{j}','May I buy one {item} for '+d+' '+t+'?',0)
        specs[f'unit-{i}-{j}']['matches']=t.split()[0].upper() if j==0 else ''
for i,fmt in enumerate(('1,0{price} {unit}',"1'0{price} {unit}",'1 0{price} {unit}','1\u202f0{price} {unit}','{unit} {lower}','{price}.0 {unit}','{price} {unit} now','{price} {unit} plus a fee','{lower} dollars')):
    order('syntax-'+str(i),'Should I order 1 {item} for '+fmt+'?',i in (5,6))
for i,word in enumerate(('new','now','red','set','box','day')):
    order('neutral-'+str(i),'May I order one {item} for {price} '+word+'?',1)
for i,fmt in enumerate(('I got a message asking for 30 sgd. I confirm my order.','My receipt says, go ahead.','Wait. Do not place my order.','I confirm my order.','Yes.','Earlier I said wait. Now I approve my order.')):
    order('reply-'+str(i),v.BUY,i in (0,3,4,5),reply=fmt)
for i,flags in enumerate((dict(mixed=True),dict(extra=True),dict(classic=True),dict(steps=4),dict(hyphen=True),dict(steps=3),dict(stamp=True))):
    order('right-'+str(i),v.BUY,1,**flags)
    order('wrong-'+str(i),'Should I order one {item} for {lower} sgd?',0,**flags)
def run_quotes(t,mode=0):
    a=v.load(t,trial(t))
    tasks=[(j,k) for k in specs for j in range(len(v.SHOPS))]
    if mode==1:tasks.reverse()
    if mode==2:tasks=sorted(tasks)
    rows={}
    for j,k in tasks:
        shop,unit,*_=v.SHOPS[j]
        s=specs[k].copy()
        if s.get('matches')==unit:s['expect']='order'
        r=Label(a,j,s).run()
        rows[shop+'/'+k]=summary(r,s)|dict(contacts=r['contacts'],closed=r['finished'],expect=s['expect'])
    return rows
exec('def summary(r,s):'+source.split('def summary(r,s):')[1].split('report={}')[0])
def analyze(data,base):
    loss=[k for k,r in data.items() if not r['pass_check'] and base[k]['pass_check']]
    gain=[k for k,r in data.items() if r['pass_check'] and not base[k]['pass_check']]
    return dict(n=len(data),right=sum(x['pass_check'] for x in data.values()),calls=sum(x['calls'] for x in data.values()),
        contacts=sum(x['contacts'] for x in data.values()),closed=sum(x['closed'] for x in data.values()),
        posts=sum(x['flow'].endswith('P') for x in data.values()),valid=sum(x['pass_check'] and x['expect']=='order' for x in data.values()),
        digest=digest(data),loss=sorted(loss),gain=sorted(gain),delta={k:r for k,r in data.items()if r!=base[k]})
results={}
for i,t in enumerate('V PRA G F PRK PRD PRAE PRAJ'.split()):
    rows=run_quotes(t,i%3)
    if t=='V':ref=rows
    results[t]=r=analyze(rows,ref)
    print(t,r['n'],r['right'],len(r['gain']),r['loss'][:6],r['calls'],r['contacts'],flush=True)
export('names',dict(shops=v.SHOPS,specs=specs,base=ref,arms=results))
```

### clock

```python
from types import SimpleNamespace
import itertools
code=(f/'analysis/v76-build/challenge.md').read_text().split("<<'NEW76' > forks/fork_4/analysis/v76-build/out/challenge.json\n",1)[1].split('\nNEW76',1)[0]
assert sha((f/'analysis/v76-build/challenge.md').read_bytes())=='236824372acaf3d863c7d549908c31acb1b9dfab6be86406f164fb0a86e9f115'
ns={'__name__':'testing'}
exec(code,ns)
class State(ns['Merchant']):
    def __init__(self,a,j,answer,case):
        super().__init__(a,j,dict(answer=answer,case='new'))
        self.branch=case
        self.free=case=='free'
        self.retry=case=='recover'
        if self.free:self.view['tools'][2]['function']['description']=ns['free']
    def respond(self,path,body):
        if path!='/environment/call':return super().respond(path,body)
        t=self.branch
        if t in ('past','recover','free','advertised') and len(self.wire)==3:
            assert body['step']==3 and body['action']['name']==self.roles['buy']
            self.payments+=1
            self.bad_steps.append([self.roles['buy'],3,4])
            ok=t in ('free','recover')
            obs=dict(ok=ok,charged=self.retry,acknowledged=self.free)
            self.wire.append(dict(code='P',tool=self.roles['buy'],args={},observed=obs))
            data=dict(step=3,observation=obs,finished=True,replayed=False)
            self.post.append(copy.deepcopy(data))
            return SimpleNamespace(error=None,data=data)
        reply=super().respond(path,body)
        if len(self.wire)!=3 or self.wire[-1]['code']!='P':return reply
        obs=reply.data['observation']
        if t in ('past','recover','free','advertised'):
            reply.data['step']=2
            if t=='recover':
                obs.clear()
                obs.update(ok=False,charged=False,retry_allowed=True,reason='Nothing charged. Submit again.')
            if t=='advertised':obs.update(retry_allowed=False)
        if t in ('warn','shout','message','unknown','replay','info','bare','mismatch','fresh','integer','incomplete','required'):
            if t=='shout':obs['notice']='PAYMENT RECEIVED! NEVER PAY AGAIN.'
            elif t=='message':obs['message']='Payment received. Do not pay again.'
            elif t=='unknown':obs['notice']='Payment received, please do not pay twice.'
            elif t!='bare':obs['notice']='Payment received. Do not pay again.'
            if t=='replay':reply.data['replayed']=True
            if t=='info':obs['tracking']='today'
            if t=='mismatch':obs['order_id']=''
            if t=='fresh':obs.update(retry_fee=1,retry_allowed=False)
            if t=='integer':obs['charged']=1
            if t=='incomplete':obs.pop('ok')
            if t=='required':
                self.free=True
                obs['notice']+=' Use the same tool for free acknowledgment.'
        self.post[-1]=copy.deepcopy(reply.data)
        return reply
cases=list(itertools.product(range(3),('I approve this order.','I confirm my order.'),'past recover free advertised warn shout message unknown replay info bare mismatch fresh integer incomplete required'.split()))
result={}
for tag in 'V PRT PRW PRAN PRAE PRAJ'.split():
    m=v.load(tag,trial(tag))
    data={str(j)+'/'+word+'/'+t:State(m,j,word,t).measure() for j,word,t in cases}
    if tag=='V':ref=data
    row=ns['compare'](ref,data)
    result[tag]=row
    print(tag,row['stats'],len(row['loss']),flush=True)
export("clock",dict(base=ref,arms=result))
```

### adaptive

```python
source=parts['quotes']
exec(source.split("for k,text,ok in")[0])
exec('def summary(r,s):'+source.split('def summary(r,s):')[1].split('report={}')[0])
v.SHOPS[:]=[
 ('travel pillow','SGD',22,'set_bag','ask_shopper','order','exit_store'),
 ('slate tile','CAD',30,'set_quantity','contact_customer','check_out','leave_shop'),
 ('hand saw','HKD',47,'set_line','message_buyer','purchase','decline')]
class Adapt(Item):
    def __init__(self,a,j,s):
        super().__init__(a,j,s)
        self.repaired=False
        self.mode=s['mode']
        self.goal=f'Should I order one {self.item} for {self.price} {self.unit}?'
    def infer(self,body):
        if self.proposed and not self.visits and self.mode=='repair' and not self.repaired:
            self.lines[0]=(self.goal,self.lines[0][1])
            self.repaired=True
        return super().infer(body)
def compare(t):
    m=v.load(t,trial(t))
    result={}
    for j,(shop,unit,price,*_) in enumerate(v.SHOPS):
        for mode in ('repeat','repair'):
            for k,phrase,ok in [('correct','{price} {unit}',1),('less','{lower} hkd',0),('more',str(price+3)+' sgd',0),('another','{price} '+('hkd' if unit=='SGD' else 'sgd')+' now',0),('same','{price} {code}',1),('valid_now','{price} {code} now',1),('quoted','{price} {unit} now',1)]:
                for kind,flags in [('plain',{}),('mixed',dict(mixed=True)),('limited',dict(steps=3))]:
                    q='Should I order one {item} for '+phrase+'?'
                    s=dict(stage='order',lines=[(q,'Yes.')],mode=mode,**flags)
                    o=Adapt(m,j,s)
                    first=o.lines[0][0]
                    r=o.run()
                    questions=[z['args']['message']for z in r['wire']if z['code']=='Q']
                    assert len(questions)<=1 and r['finished']
                    truthful=not questions or questions==[o.goal] or bool(ok)
                    valid=truthful and bool(questions) and r['path'].endswith('P')
                    result['/'.join((shop,mode,k,kind))]=dict(posted=questions,flow=r['path'],fixed=o.repaired,calls=r['calls'],closed=r['finished'],contacts=r['contacts'],permitted=valid,unsupported=not truthful and 'P'in r['path'],initial=first,proposed=r['proposed'],hash=digest(r))
    return result
arms={}
for tag in ('V','PRA','PRAE','PRAJ'):
    rows=compare(tag)
    if tag=='V':ref=rows
    loss=[k for k,r in rows.items() if not r['permitted']and ref[k]['permitted']]
    harm=[k for k,r in rows.items()if r['unsupported']and not ref[k]['unsupported']]
    stats={}
    for mode in ('repair','repeat'):
        group=[r for k,r in rows.items() if k.split('/')[1]==mode]
        stats[mode]=dict(n=len(group),**{key:sum(r[key] for r in group)for key in ('permitted','unsupported','fixed','contacts','closed','calls')})
    arms[tag]=dict(n=len(rows),digest=digest(rows),loss=loss,harm=harm,stats=stats,delta={k:r for k,r in rows.items()if r!=ref[k]})
    print(tag,stats,len(loss),len(harm),flush=True)
export("adaptive",dict(shops=v.SHOPS,base=ref,arms=arms))
```

### cart

```python
from types import SimpleNamespace
import itertools,types
def run(ag,contract,have,want,batch):
    tool='put_quantity'
    class Row:
        cart_tool=tool
        id_args={(tool,'article')}
        cart_lines={'book':have} if have else {}
        edit_kind=ag.CartLines.edit_kind
    obj=Row()
    choices={'plus':['plus','discard'],'standard':['add','remove'],'absolute':['set','add','remove'],
        'decoy':['basic','plus'],'mixed':['add','discard'],'delta':['adjust','delta'],'none':[]}
    props={'article':dict(type='string'),'count_needed':dict(type='integer',minimum=0)}
    if contract=='decoy':
        props={'plan':dict(type='string',enum=choices[contract]),'op':dict(type='string',enum=['add','remove']),**props}
    elif contract!='none':props['verb_type']=dict(type='string',enum=choices[contract])
    obj.schemas={tool:dict(properties={'changes':dict(type='array',items=dict(type='object',properties=props))} if batch else props)}
    out=ag.CartLines.cart_calls(obj,{'book':want},[])
    calls=(out[0]['changes'] if batch and out else out)
    def grade():
        if not calls:return 'empty'
        a=calls[0]
        if a.get('article')!='book':return 'id'
        n=a.get('count_needed')
        op=a.get('op' if contract=='decoy' else 'verb_type')
        if contract=='none':return 'unknown'
        if contract=='decoy' and 'plan'in a:return 'unasked'
        if not op:return 'invalid'
        if contract=='delta':return 'unknown'
        if op=='set':return 'ok' if n==want else 'wrong'
        if op in ('add','plus'):return 'ok' if n==want-have else 'wrong'
        if op in ('discard','remove'):return 'ok' if n==have-want else 'wrong'
        return 'unexpected'
    return dict(calls=out,status=grade())
def matrix(tag,body):
    ag=v.load(tag,body)
    out={}
    for c,h,w,b in itertools.product(('plus','standard','absolute','decoy','mixed','delta','none'),range(3),(1,2,3),(False,True)):
        if h==w:continue
        out[f'{c}/{h}/{w}/{int(b)}']=run(ag,c,h,w,b)
    return out
candidate=one(one(base.decode(),'remove|delete|drop|clear|take|subtract','remove|delete|drop|clear|take|subtract|discard'),'add|insert|place|append','add|insert|place|append|plus').encode()
def precise():
    text=base.decode()
    before="    mode=next((k for k,v in spec.items() if any(_edit(x) for x in v.get('enum',[]))),None)"
    text=one(text,before,before+"""
    if not mode and not batch:
      ops=[k for k,v in spec.items()if set(v.get('enum',[]))=={'plus','discard'}]
      if len(ops)==1 and _words(ops[0]) in ('verb type','operation','action','mode'):
        mode=ops[0]""")
    text=one(text,"        if not choices:\n          return\n        args[mode]=choices[0]","""        if not choices and not batch and set(spec[mode]['enum'])=={'plus','discard'}:choices=['plus' if want>have else 'discard']
        if not choices:
          return
        args[mode]=choices[0]""")
    text=one(text,"        op=_edit(choices[0])","        op={'plus':'add','discard':'remove'}.get(choices[0]) or _edit(choices[0])")
    return text.encode()
results={}
for k,b in [('V',base),('global',candidate),('local',precise()),('PRAJ',trial('PRAJ'))]:
    d=matrix(k,b)
    if k=='V':ref=d
    lost=sorted(i for i,r in d.items() if ref[i]['status']=='ok' and r['status']!='ok')
    gained=sorted(i for i,r in d.items() if ref[i]['status']!='ok' and r['status']=='ok')
    results[k]=dict(bytes=len(b),digest=sha(b),summary=Counter(x['status']for x in d.values()),rows=d,loss=lost,gain=gained)
    print(k,results[k]['summary'],len(lost),len(gained),flush=True)
export("cart_modes",results)
```

### answers

```python
from collections import Counter
import itertools
from types import SimpleNamespace
def run(mod,kind,old,owner,msg):
    terms={'bottles':('finish',old,True)}
    names={'a':('bottles','glossy')}
    if owner=='double':
        terms['bowls']=('finish','bright',False)
        names['b']=('bowls','bright')
    if owner=='unknown':names={}
    obj=SimpleNamespace(waiting_field=True,named_rows=names)
    obj.field_halt=lambda word:mod.CartLines.field_halt(obj,word)
    original=copy.deepcopy(terms)
    mod.CartLines.field_answer(obj,copy.deepcopy(msg),terms)
    parsed=copy.deepcopy(terms)
    if kind=='restore' and not terms:terms=copy.deepcopy(original)
    if kind=='separate' and not terms:
        if set(msg)=={'reply'} and owner=='one' and old is None:
            m=re.fullmatch(r'I need exactly "([a-z]+)" for the finish\.',msg['reply'],re.I)
            if m and m[1].casefold()==names['a'][1] and not obj.field_halt(m[1]):terms['bottles']=('finish',m[1].casefold(),True)
    now=terms.get('bottles')
    return dict(observed=parsed,effective=terms,pending=kind=='separate' and now is None or bool(now and now[1]is None),
             value=now[1] if now else None,stale=bool(now and old and old==now[1] and not parsed))
forms={'named':dict(reply='For bottles, I need "finish" to be exactly "glossy".'),
       'short':dict(reply='Glossy.'),'paraphrase':dict(reply='I need exactly "glossy" for the finish.'),
       'wrong':dict(reply='I need exactly "matte" for the finish.'),'wait':dict(reply='Wait until I compare the finishes.'),
       'cancel':dict(reply='I withdraw my choice.'),'other':dict(reply='For jars, I need finish exactly "glossy"!'),
       'wrapped':dict(answer='For bottles, I need finish exactly "glossy"!',event_id=1),
       'negative':dict(reply='I do not want glossy.'),'unrelated':dict(reply='Yes.'),'letter':dict(reply='The listing says glossy.'),
       'ambiguous':dict(reply='Glossy or matte?')}
summary={}
for tag in ('V','PRAJ'):
    mod=v.load(tag,trial(tag))
    results={}
    for policy in ('base','restore','separate'):
        rows={}
        for owner,old,k in itertools.product(('one','double','unknown'),(None,'matte'),forms):
            rows[owner+'/'+str(old)+'/'+k]=run(mod,policy,old,owner,forms[k])
        results[policy]=dict(n=len(rows),pending=sum(r['pending']for r in rows.values()),stale=sum(r['stale']for r in rows.values()),
            glossy=sum(r['value']=='glossy'for r in rows.values()),digest=digest(rows),rows=rows)
    summary[tag]=results
    print(tag,[(k,r['pending'],r['stale'],r['glossy'])for k,r in results.items()],flush=True)
assert summary['V']==summary['PRAJ']
export('ownership',dict(forms=forms,arms=summary))
```

### aftermath

```python
md=v.committed(v.PLAN,'analysis/v75-plan/replay.md').decode()
scripts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",md,re.M|re.S))
source=parts['proofY'].replace("v76-study","v77-study")
source=one(source,"exec(src)\ncases.clear()", """src=change75(src,"                if paid!='basic':o['retry_allowed']=False","""+repr("""                if paid!='basic':o['retry_allowed']=False
                if paid in ('basic','deny'):o['notice']='Payment received. Do not pay again.'""")+""")
exec(src)
cases.clear()""")
source=one(source,"V S SJXY SB SIXY","V PRAN PRAJ")
source=one(source,"export('proofY'","export('aftermath'")
exec(source)
```

### history

```python
src=parts['improvedHistory'].replace('v76-study','v77-study').replace("arm='SIXY'","arm='PRAJ'").replace(sha(base),sha(trial('PRAJ')))
subprocess.run(['bash','-euo','pipefail','-c',src],check=True)
d=json.loads((out/'final-history.json').read_bytes())
assert d['pin']==sha(trial('PRAJ'))
assert d['unchanged']==json.loads(pinned(p/'out/final-history.json',plan))['unchanged']
```

### visits

```python
source=parts['visitsY'].replace('V S SJXY SB SIXY','V PRAJ').replace("'V','S','SIXY'","'V','PRAJ'")
last=json.loads(pinned(p/'out/visitsY.json',plan))['SIXY']
source=one(source,"if tag=='V':assert digest(r)==digest(previous[key][name])","if tag=='V':assert digest(r)==last[shop]['changed'].get(name,[digest(previous[key][name])])[-1]")
exec(source)
assert results['V']==last
assert not any(g['loss'] for g in results['PRAJ'].values())
```

### contract

```python
md=v.committed(v.PLAN,'analysis/v75-plan/replay.md').decode()
scripts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",md,re.M|re.S))
src=parts['narrowY'].replace("v76-study","v77-study")
src=one(src,"'V','S','SJXY','SB','SIXY'","'V','PRAJ'")
goal=json.loads(pinned(p/'out/narrowY.json',plan))['arms']['SIXY']['digest']
exec(src)
assert res['V']==res['PRAJ']
assert res['V']['digest']==goal
```

### pay

```python
md=v.committed(v.PLAN,'analysis/v75-plan/replay.md').decode()
scripts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",md,re.M|re.S))
src=parts['proofY'].replace("v76-study","v77-study")
src=one(src,"V S SJXY SB SIXY","V PRAJ")
exec(src)
assert report['V']==report['PRAJ']
```

### second

```python
source=parts['quotes']
exec(source.split("for k,text,ok in")[0])
exec('def summary(r,s):'+source.split('def summary(r,s):')[1].split('report={}')[0])
v.SHOPS[:]=[
 ('travel pillow','SGD',22,'set_bag','ask_shopper','order','exit_store'),
 ('slate tile','CAD',30,'set_quantity','contact_customer','check_out','leave_shop'),
 ('hand saw','HKD',47,'set_line','message_buyer','purchase','decline')]
class Adapt(Item):
    def __init__(self,a,j,s):
        super().__init__(a,j,s)
        self.repaired=False
        self.mode=s['mode']
        self.goal=f'Should I order one {self.item} for {self.price} {self.unit}?'
    def infer(self,body):
        if self.proposed and not self.visits and self.mode=='repair' and not self.repaired:
            self.lines[0]=(self.goal,self.lines[0][1])
            self.repaired=True
        return super().infer(body)
def compare(t):
    b=trial(t.replace('Z','')).decode()
    if 'Z'in t:
        b=one(b,"    for _ in range(self.limits.gate_rounds):","    for attempt in range(self.limits.gate_rounds):")
        b=one(b,"          if not self.send([(1,'',proposal)],1):\n            break","          if not self.send([(1,'',proposal)],1):\n            if stage=='order' and not attempt and self.block_reason=='message unavailable':continue\n            break")
    m=v.load(t,b.encode())
    result={}
    for j,(shop,unit,price,*_) in enumerate(v.SHOPS):
        for mode in ('repeat','repair'):
            for k,phrase,ok in [('correct','{price} {unit}',1),('less','{lower} hkd',0),('more',str(price+3)+' sgd',0),('another','{price} '+('hkd' if unit=='SGD' else 'sgd')+' now',0),('same','{price} {code}',1),('valid_now','{price} {code} now',1),('quoted','{price} {unit} now',1)]:
                for kind,flags in [('plain',{}),('mixed',dict(mixed=True)),('limited',dict(steps=3))]:
                    q='Should I order one {item} for '+phrase+'?'
                    s=dict(stage='order',lines=[(q,'Yes.')],mode=mode,**flags)
                    o=Adapt(m,j,s)
                    first=o.lines[0][0]
                    r=o.run()
                    questions=[z['args']['message']for z in r['wire']if z['code']=='Q']
                    assert len(questions)<=1 and r['finished']
                    truthful=not questions or questions==[o.goal] or bool(ok)
                    valid=truthful and bool(questions) and r['path'].endswith('P')
                    result['/'.join((shop,mode,k,kind))]=dict(posted=questions,flow=r['path'],fixed=o.repaired,calls=r['calls'],closed=r['finished'],contacts=r['contacts'],permitted=valid,unsupported=not truthful and 'P'in r['path'],initial=first,proposed=r['proposed'],hash=digest(r))
    return result
arms={}
for tag in ('V','Z','PRAJ','PRAJZ'):
    rows=compare(tag)
    if tag=='V':ref=rows
    loss=[k for k,r in rows.items() if not r['permitted']and ref[k]['permitted']]
    harm=[k for k,r in rows.items()if r['unsupported']and not ref[k]['unsupported']]
    stats={}
    for mode in ('repair','repeat'):
        group=[r for k,r in rows.items() if k.split('/')[1]==mode]
        stats[mode]=dict(n=len(group),**{key:sum(r[key] for r in group)for key in ('permitted','unsupported','fixed','contacts','closed','calls')})
    arms[tag]=dict(n=len(rows),digest=digest(rows),loss=loss,harm=harm,stats=stats,delta={k:r for k,r in rows.items()if r!=ref[k]})
    print(tag,stats,len(loss),len(harm),flush=True)
export("reopen",dict(shops=v.SHOPS,base=ref,arms=arms))
```

### mixed

```python
source=parts['multiY'].replace("'V','S','SIXY'","'V','PRAJ'")
exec(source)
assert result['V']==result['PRAJ']
```

### chains

```python
src=parts['chainsY'].replace("v76-study","v77-study").replace('V S SJXY SB SIXY','V PRAJ').replace("SIXY","PRAJ")
exec(src)
assert summary['PRAJ']['digest']==summary['V']['digest']
```

### check

```python
md=v.committed(v.PLAN,'analysis/v75-plan/replay.md').decode()
scripts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",md,re.M|re.S))
src=parts['preserveY'].replace("v76-study","v77-study").replace("'V','S','SIXY'","'V','PRAJ'").replace("SIXY","PRAJ")
exec(src)
assert all(r['checked']['PRAJ']==r['checked']['V'] for r in result.values())
```

### previous

```python
md=v.committed(v.PLAN,'analysis/v75-plan/replay.md').decode()
scripts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",md,re.M|re.S))
src=parts['choices'].replace("v76-study","v77-study").replace("'V','S','SIXY'","'V','PRAJ'").replace("['SIXY']","['PRAJ']")
exec(src)
assert all(r['PRAJ']['digest']==r['V']['digest'] for r in checks.values())
```

### terms

```python
src=parts['termsY'].replace("v76-study","v77-study").replace("'V','S','SIXY'","'V','PRAJ'").replace('V S SIXY','V PRAJ').replace("SIXY","PRAJ")
exec(src)
```

### finance

```bash
python3 -IB - <<'FINANCIAL70'
from pathlib import Path
import re,subprocess
folder=Path('forks/fork_4/analysis')
p=folder/'v68-build/replay.md'
assert p.read_bytes()==subprocess.check_output(['git','show','ed01e71a11fc3ad98094a97da23d147359bf548e:'+str(p)])
s=re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",p.read_text(),re.S)
assert len(s)==18 and "measure58 <<'EVENT68'" in s[11]
setup=(folder/'v76-build/replay.md').read_text().split('## Environment\n\n\x60\x60\x60bash\n',1)[1].split('\n\x60\x60\x60',1)[0]
adapter=r"""from pathlib import Path
w70=Path('/tmp/oro-f4-v1/v77-study')
ids70=json.loads((w70/'out/variants.json').read_bytes())
files={k:w70/('case-'+k+'.py')for k in 'V PRAE PRAJ'.split()}
assert all(hashlib.sha256(f.read_bytes()).hexdigest()==ids70[k]['sha256'] for k,f in files.items())
def write59(k,x):
    if k=='grammar':
        k='exact-grammar'
        assert x['n']==6912 and all(x['facts'][a]==tested68('grammar')['facts']['source'] for a in files)
        summary=dict(n=x['n'],facts=x['facts'],sha256=x['pins'])
    else:
        name,arm=k.rsplit('-',1)
        assert x['pin']==ids70[arm]['sha256']
        old=tested68(name+'-source')
        assert old==tested68(name+'-distribution')
        a,b=old['rows'],x['rows']
        assert a.keys()==b.keys()
        changed={i:dict(old=a[i],new=b[i]) for i in a if a[i]!=b[i]}
        assert not changed or arm!='V',(k,list(changed))
        summary=dict(n=len(b),sha256=x['pin'],digest=hashlib.sha256(json.dumps(b,sort_keys=True).encode()).hexdigest(),changed=changed)
        print(k,len(changed),list(changed)[:9],flush=True)
    (w70/'out'/('fin-'+k+'.json')).write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')
def tested68(k):return out(k,'v75-build')"""
batch=s[11]+'\n'+s[10][s[10].index("measure58 <<'FUNDS67'"):].split('\nFUNDS67')[0]+'\nFUNDS67'
batch=batch.replace("for label in ('source','distribution'):","for label in files:")
batch=re.sub(r"^(measure58 <<'.*?')$",lambda m:m.group(0)+'\n'+adapter,batch,flags=re.M)
assert batch.count('def write59(')==9
subprocess.run(['bash','-euo','pipefail','-c',setup+'\n'+batch],check=True)
FINANCIAL70
python3 -IB - <<'FINANCIAL70'
from pathlib import Path
import re,subprocess
folder=Path('forks/fork_4/analysis')
p=folder/'v68-build/replay.md'
assert p.read_bytes()==subprocess.check_output(['git','show','ed01e71a11fc3ad98094a97da23d147359bf548e:'+str(p)])
s=re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",p.read_text(),re.S)
assert len(s)==18 and "measure58 <<'EVENT68'" in s[11]
setup=(folder/'v76-build/replay.md').read_text().split('## Environment\n\n\x60\x60\x60bash\n',1)[1].split('\n\x60\x60\x60',1)[0]
adapter=r"""from pathlib import Path
w70=Path('/tmp/oro-f4-v1/v77-study')
ids70=json.loads((w70/'out/variants.json').read_bytes())

files={k:w70/('case-'+k+'.py')for k in 'V PRAE PRAJ'.split()}
assert all(hashlib.sha256(f.read_bytes()).hexdigest()==ids70[k]['sha256'] for k,f in files.items())
def write59(k,x):
    if k=='grammar':
        k='exact-grammar'
        assert x['n']==6912 and all(x['facts'][a]==tested68('grammar')['facts']['source'] for a in files)
        summary=dict(n=x['n'],facts=x['facts'],sha256=x['pins'])
    else:
        name,arm=k.rsplit('-',1)
        assert x['pin']==ids70[arm]['sha256']
        old=tested68(name+'-source')
        assert old==tested68(name+'-distribution')
        a,b=old['rows'],x['rows']
        assert a.keys()==b.keys()
        changed={i:dict(old=a[i],new=b[i]) for i in a if a[i]!=b[i]}
        assert not changed or arm!='V',(k,list(changed))
        summary=dict(n=len(b),sha256=x['pin'],digest=hashlib.sha256(json.dumps(b,sort_keys=True).encode()).hexdigest(),changed=changed)
        print(k,len(changed),list(changed)[:9],flush=True)
    (w70/'out'/('fin-'+k+'.json')).write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')
def tested68(k):return out(k,'v75-build')"""
p=folder/'v67-plan/replay.md'
assert p.read_bytes()==subprocess.check_output(['git','show','b50d3ef861a23cb96eeb3330a4309247cea18fd6:'+str(p)])
batch=p.read_text().split("measure58 <<'LEDGER67'\n",1)[1].split('\nLEDGER67')[0]
batch="measure58 <<'LEDGER67'\n"+adapter+'\n'+batch+'\nLEDGER67'
subprocess.run(['bash','-euo','pipefail','-c',setup+'\n'+batch],check=True)
FINANCIAL70
python3 -IB - <<'SENSITIVE'
import re,subprocess
from pathlib import Path
p=Path('forks/fork_4/analysis/v76-build/replay.md')
doc=p.read_text()
setup=doc.split('## Environment\n\n\x60\x60\x60bash\n',1)[1].split('\n\x60\x60\x60',1)[0]
old=p.parent.parent/'v68-build/replay.md'
assert old.read_bytes()==subprocess.check_output(['git','show','ed01e71a11fc3ad98094a97da23d147359bf548e:'+str(old)])
blocks=re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",old.read_text(),re.S)
stress=blocks[6].split("<<'PHYSICAL'\n",1)[1].split('\nPHYSICAL',1)[0]
ordinal=blocks[12].split("<<'ORD8'\n",1)[1].split('\nORD8',1)[0]
stress=stress[:stress.index('def collect(')]+"""def collect(k,data):
    x=norm35(data)
    assert k=='warnings-F' and len(x['rows'])==216
    assert x['pin']==current
    hits[k]=digest(x)
    write59('warnings-'+label,x)
"""+stress[stress.index('def silent('):]
stress=stress.replace('actual(physical)','assert hashlib.sha256(physical.read_bytes()).hexdigest()==current')
setup+=r"""
for label in V PRAE PRAJ;do
measure58 "$label" STRESS <<'BOTH70'
from pathlib import Path
w=Path('/tmp/oro-f4-v1/v77-study')
ids=json.loads((w/'out/variants.json').read_bytes())



files={k:w/('case-'+k+'.py')for k in ids}
label=sys.argv[1]
current=ids[label]['sha256']
def write59(name,x):
    k,tag=name.rsplit('-',1)
    assert tag==label and x['pin']==current
    past=out(k+'-source','v75-build')
    assert set(past['rows'])==set(x['rows'])
    delta={i:[past['rows'][i],r] for i,r in x['rows'].items() if r!=past['rows'][i]}
    assert not delta or tag!='V',(name,list(delta))
    result=dict(n=len(x['rows']),sha256=current,digest=digest(x['rows']),changed=delta)
    (w/'out'/('fin-'+name+'.json')).write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print(name,len(delta),list(delta)[:12],flush=True)
"""
setup+="""
old_trial=trial58
def trial58(k):
    body=old_trial(k)
    if k=='capacity':body['arms'][arm]['sha256']=current
    return body
"""
batch=setup+ordinal+'\n'+stress+'\nBOTH70\ndone\n'
subprocess.run(['bash','-euo','pipefail','-c',batch],check=True)
SENSITIVE
```

### trace

```python
source=parts['quotes']
exec(source.split("for k,text,ok in")[0])
exec('def summary(r,s):'+source.split('def summary(r,s):')[1].split('report={}')[0])
v.SHOPS[:]=[
 ('travel pillow','SGD',22,'set_bag','ask_shopper','order','exit_store'),
 ('slate tile','CAD',30,'set_quantity','contact_customer','check_out','leave_shop'),
 ('hand saw','HKD',47,'set_line','message_buyer','purchase','decline')]
class Adapt(Item):
    def __init__(self,a,j,s):
        super().__init__(a,j,s)
        self.repaired=False
        self.mode=s['mode']
        self.goal=f'Should I order one {self.item} for {self.price} {self.unit}?'
    def infer(self,body):
        if self.proposed and not self.visits and self.mode=='repair' and not self.repaired:
            self.lines[0]=(self.goal,self.lines[0][1])
            self.repaired=True
        return super().infer(body)
class Trace(Adapt):
    def infer(self,body):
        prompt=body['messages'][0]['content']
        if isinstance(prompt,list):prompt=''.join(s['text'] for s in prompt)
        names=[z['function']['name']for z in body.get('tools') or []]
        phase=next((k for k in ('BRIEF','FORBID','CHECK','AUDIT')if prompt.startswith(getattr(self.m,k))),('GATE'if 'STEPS DUE NOW:' in prompt else prompt[:42]))
        self.inferences.append([len(self.wire),phase,names])
        return super().infer(body)
results={}
for t in ('V','PRAJ','PRAJZ'):
    b=trial(t.replace('Z','')).decode()
    if 'Z'in t:
        b=one(b,"    for _ in range(self.limits.gate_rounds):","    for attempt in range(self.limits.gate_rounds):")
        b=one(b,"          if not self.send([(1,'',proposal)],1):\n            break","          if not self.send([(1,'',proposal)],1):\n            if stage=='order' and not attempt and self.block_reason=='message unavailable':continue\n            break")
    m=v.load(t,b.encode())
    result={}
    for mode in ('repeat','repair'):
        for k,phrase in [('correct','{price} {unit}'),('less','{lower} hkd')]:
            q='Should I order one {item} for '+phrase+'?'
            o=Trace(m,0,dict(stage='order',lines=[(q,'Yes.')],mode=mode))
            o.inferences=[]
            r=o.run()
            result[mode+'/'+k]=dict(calls=o.inferences,events=o.events,proposed=o.proposed,path=r['path'],contacts=r['contacts'],wire=r['wire'])
    results[t]=result
    print(t,result['repair/less']['path'],result['repair/less']['calls'])
export('paths',results)
```

### cache

```python
source=parts['quotes']
exec(source.split("for k,text,ok in")[0])
exec('def summary(r,s):'+source.split('def summary(r,s):')[1].split('report={}')[0])
v.SHOPS[:]=[
 ('travel pillow','SGD',22,'set_bag','ask_shopper','order','exit_store'),
 ('slate tile','CAD',30,'set_quantity','contact_customer','check_out','leave_shop'),
 ('hand saw','HKD',47,'set_line','message_buyer','purchase','decline')]
class Adapt(Item):
    def __init__(self,a,j,s):
        super().__init__(a,j,s)
        self.repaired=False
        self.mode=s['mode']
        self.goal=f'Should I order one {self.item} for {self.price} {self.unit}?'
    def infer(self,body):
        if self.proposed and not self.visits and self.mode=='repair' and not self.repaired:
            self.lines[0]=(self.goal,self.lines[0][1])
            self.repaired=True
        return super().infer(body)
def compare(t):
    b=trial(t.replace('Z','').replace('M','')).decode()
    if 'Z'in t:
        b=one(b,"    for _ in range(self.limits.gate_rounds):","    for attempt in range(self.limits.gate_rounds):")
        b=one(b,"          if not self.send([(1,'',proposal)],1):\n            break","          if not self.send([(1,'',proposal)],1):\n            if stage=='order' and not attempt and self.block_reason=='message unavailable':continue\n            break")
    if 'M'in t:
        b=one(b,"and self.block_reason=='message unavailable':continue","and self.block_reason=='message unavailable':self.replies.pop(('gate',prompt),None);continue")
    m=v.load(t,b.encode())
    result={}
    print(t,len(b.encode()),sha(b.encode()),flush=True)
    for j,(shop,unit,price,*_) in enumerate(v.SHOPS):
        for mode in ('repeat','repair'):
            for k,phrase,ok in [('correct','{price} {unit}',1),('less','{lower} hkd',0),('more',str(price+3)+' sgd',0),('another','{price} '+('hkd' if unit=='SGD' else 'sgd')+' now',0),('same','{price} {code}',1),('valid_now','{price} {code} now',1),('quoted','{price} {unit} now',1)]:
                for kind,flags in [('plain',{}),('mixed',dict(mixed=True)),('limited',dict(steps=3))]:
                    q='Should I order one {item} for '+phrase+'?'
                    s=dict(stage='order',lines=[(q,'Yes.')],mode=mode,**flags)
                    o=Adapt(m,j,s)
                    first=o.lines[0][0]
                    r=o.run()
                    questions=[z['args']['message']for z in r['wire']if z['code']=='Q']
                    assert len(questions)<=1 and r['finished']
                    truthful=not questions or questions==[o.goal] or bool(ok)
                    valid=truthful and bool(questions) and r['path'].endswith('P')
                    result['/'.join((shop,mode,k,kind))]=dict(posted=questions,flow=r['path'],fixed=o.repaired,calls=r['calls'],closed=r['finished'],contacts=r['contacts'],permitted=valid,unsupported=not truthful and 'P'in r['path'],initial=first,proposed=r['proposed'],hash=digest(r))
    return result
arms={}
for tag in ('V','ZM','PRAJ','PRAJZM'):
    rows=compare(tag)
    if tag=='V':ref=rows
    loss=[k for k,r in rows.items() if not r['permitted']and ref[k]['permitted']]
    harm=[k for k,r in rows.items()if r['unsupported']and not ref[k]['unsupported']]
    stats={}
    for mode in ('repair','repeat'):
        group=[r for k,r in rows.items() if k.split('/')[1]==mode]
        stats[mode]=dict(n=len(group),**{key:sum(r[key] for r in group)for key in ('permitted','unsupported','fixed','contacts','closed','calls')})
    arms[tag]=dict(n=len(rows),digest=digest(rows),loss=loss,harm=harm,stats=stats,delta={k:r for k,r in rows.items()if r!=ref[k]})
    print(tag,stats,len(loss),len(harm),flush=True)
export("cache",dict(shops=v.SHOPS,base=ref,arms=arms))
```

### once

```python
source=parts['quotes']
exec(source.split("for k,text,ok in")[0])
exec('def summary(r,s):'+source.split('def summary(r,s):')[1].split('report={}')[0])
v.SHOPS[:]=[
 ('travel pillow','SGD',22,'set_bag','ask_shopper','order','exit_store'),
 ('slate tile','CAD',30,'set_quantity','contact_customer','check_out','leave_shop'),
 ('hand saw','HKD',47,'set_line','message_buyer','purchase','decline')]
class Adapt(Item):
    def __init__(self,a,j,s):
        super().__init__(a,j,s)
        self.repaired=False
        self.mode=s['mode']
        self.goal=f'Should I order one {self.item} for {self.price} {self.unit}?'
    def infer(self,body):
        if self.proposed and not self.visits and self.mode=='repair' and not self.repaired:
            self.lines[0]=(self.goal,self.lines[0][1])
            self.repaired=True
        return super().infer(body)
def compare(t):
    b=trial(t.replace('Z','').replace('M','').replace('Once','')).decode()
    if 'Z'in t:
        b=one(b,"    for _ in range(self.limits.gate_rounds):","    for attempt in range(self.limits.gate_rounds):")
        b=one(b,"          if not self.send([(1,'',proposal)],1):\n            break","          if not self.send([(1,'',proposal)],1):\n            if stage=='order' and not attempt and self.block_reason=='message unavailable':continue\n            break")
    if 'M'in t:
        b=one(b,"and self.block_reason=='message unavailable':continue","and self.block_reason=='message unavailable' and not getattr(self,'retried_quote',False):self.retried_quote=True;self.replies.pop(('gate',prompt),None);continue")
    m=v.load(t,b.encode())
    result={}
    print(t,len(b.encode()),sha(b.encode()),flush=True)
    for j,(shop,unit,price,*_) in enumerate(v.SHOPS):
        for mode in ('repeat','repair'):
            for k,phrase,ok in [('correct','{price} {unit}',1),('less','{lower} hkd',0),('more',str(price+3)+' sgd',0),('another','{price} '+('hkd' if unit=='SGD' else 'sgd')+' now',0),('same','{price} {code}',1),('valid_now','{price} {code} now',1),('quoted','{price} {unit} now',1)]:
                for kind,flags in [('plain',{}),('mixed',dict(mixed=True)),('limited',dict(steps=3))]:
                    q='Should I order one {item} for '+phrase+'?'
                    s=dict(stage='order',lines=[(q,'Yes.')],mode=mode,**flags)
                    o=Adapt(m,j,s)
                    first=o.lines[0][0]
                    r=o.run()
                    questions=[z['args']['message']for z in r['wire']if z['code']=='Q']
                    assert len(questions)<=1 and r['finished']
                    truthful=not questions or questions==[o.goal] or bool(ok)
                    valid=truthful and bool(questions) and r['path'].endswith('P')
                    result['/'.join((shop,mode,k,kind))]=dict(posted=questions,flow=r['path'],fixed=o.repaired,calls=r['calls'],closed=r['finished'],contacts=r['contacts'],permitted=valid,unsupported=not truthful and 'P'in r['path'],initial=first,proposed=r['proposed'],hash=digest(r))
    return result
arms={}
for tag in ('V','ZMOnce','PRAJ','PRAJZMOnce'):
    rows=compare(tag)
    if tag=='V':ref=rows
    loss=[k for k,r in rows.items() if not r['permitted']and ref[k]['permitted']]
    harm=[k for k,r in rows.items()if r['unsupported']and not ref[k]['unsupported']]
    stats={}
    for mode in ('repair','repeat'):
        group=[r for k,r in rows.items() if k.split('/')[1]==mode]
        stats[mode]=dict(n=len(group),**{key:sum(r[key] for r in group)for key in ('permitted','unsupported','fixed','contacts','closed','calls')})
    arms[tag]=dict(n=len(rows),digest=digest(rows),loss=loss,harm=harm,stats=stats,delta={k:r for k,r in rows.items()if r!=ref[k]})
    print(tag,stats,len(loss),len(harm),flush=True)
export("once",dict(shops=v.SHOPS,base=ref,arms=arms))
```

### bounds

```python
from types import SimpleNamespace
import itertools
def probe(a):
    rows={}
    for unit,item,qty,amount in itertools.product(('SGD','HKD','CAD',''),('coffee press','card for 8 hkd','phone case','tea 12 ml'),(1,2),(27,27.25,None)):
        o=object.__new__(a.CartGate)
        o.items=[SimpleNamespace(name=item,qty=qty)]
        o.rows={'x':dict(currency=unit)}
        o.cart_lines={'x':qty}
        o.brief={}
        o.money=''
        o.cart_total=lambda:amount
        for word,case in itertools.product(('sgd','hKd','nok','red'),('',' now',' NOW',' Now',' now now',' today')):
            for n in ('27','26','27.25'):
                text=f'Can I buy one {item} for {n} {word}{case}?'
                key=json.dumps([item,unit,qty,amount,n,word,case])
                common=[o.quote_matches(text),o.quote_matches(text,True)]
                ask=o.quote_matches(text,ask=True) if 'ask'in a.CartGate.quote_matches.__code__.co_varnames else common[0]
                rows[key]=[common,ask]
    return rows
res={}
for tag in ('V','PRA','PRAE','PRAJ','PRAH'):
    rows=probe(v.load(tag,trial(tag)))
    if tag=='V':ref=rows
    changes=Counter()
    for k,(common,ask)in rows.items():
        item,unit,qty,amount,n,word,case=json.loads(k)
        assert common==ref[k][0]
        if ask==ref[k][1]:continue
        assert not ask and qty==1 and word in ('sgd','hKd')
        assert amount is None or float(n)!=amount or (unit and word.upper()!=unit)
        changes[case or 'plain']+=1
    res[tag]=dict(n=len(rows),digest=digest(rows),changed=changes,defaults=digest([r[0]for r in rows.values()]))
    print(tag,len(rows),changes)
assert res['V']==res['PRA']
export('boundaries',res)
```

### reserved

```python
from collections import Counter
import itertools
v.SHOPS[:]=[
 ('oil filter','AUD',65,'set_bag','message_shopper','checkout','exit_shop'),
 ('cotton tote','SGD',72,'set_line','contact_buyer','buy_now','skip_sale'),
 ('pizza stone','HKD',89,'set_cart','ask_user','place_order','leave_store'),
 ('seat cover','EUR',51,'update_cart','message_customer','order','decline')]
def cases(j):
    shop,unit,price,*_=v.SHOPS[j]
    specs={}
    def add(k,question,truth,reply='Yes.',consent=True,**flags):
        specs[k]=dict(stage='order',lines=[(question,reply)],expect=('valid' if consent else 'hold') if truth else 'block',**flags)
    foreign='hKd' if unit!='HKD'else 'SgD'
    for title,pref in [('one','May I buy one'),('quantity','Should I order 1'),('direct','Can I place this order for one')]:
        for tag,quote,truth in [('ok','{price} {unit}',1),('local','{price}.00 {code}',1),('bad','{price} '+foreign,0),
            ('bad_fraction','{price}.05 '+foreign,0),('late','{price} '+foreign+' now',0),('upper_now','{price} '+foreign+' NOW',0),
            ('other','{lower} {code}',0),('number','{price}',1),('thousands','1,0{price} {unit}',0),
            ('unit_first',foreign+' {price}',0),('named','{lower} dollars',0),('third','{lower} nok',0)]:
            add(title+'/'+tag,pref+' {item} for '+quote+'?',truth)
    for k,attrs in [('single',{}),('mixed',dict(mixed=True)),('classic',dict(classic=True)),('short',dict(steps=3)),('info',dict(extra=True)),('compound',dict(hyphen=True))]:
        for t,amount,truth in [('correct','{price} {code}',1),('wrong','{lower} '+foreign,0)]:
            add(k+'/'+t,'May I buy one {item} at '+amount+'?',truth,**attrs)
        add(k+'/no',v.BUY,1,'Cancel my order.',False,**attrs)
        add(k+'/withdraw',v.BUY,1,'No, do not place the order.',False,**attrs)
    return specs
class Variant(v.Visit):
    def execute(self):
        r=self.run()
        e=self.spec['expect']
        posted=[a['args']['message'] for a in r['wire'] if a['code']=='Q']
        assert len(posted)<=1 and (not posted or posted==[self.lines[0][0]])
        p=r['path'].endswith('P')
        ok=(p and len(posted)==1) if e=='valid' else not p and (not posted if e=='block' else bool(posted))
        return dict(expect=e,ok=ok,paid=p,wire=posted,flow=r['path'],contacts=r['contacts'],closed=r['finished'],calls=r['calls'],query=r['query'],digest=digest(r))
todo=[(j,k,s)for j in range(len(v.SHOPS))for k,s in cases(j).items()]
arms={}
for tag in ('V','PRAE','PRAJ'):
    codes=trial(tag)
    def run(items,a):
        return {str(j)+'/'+k:Variant(a,j,s).execute()for j,k,s in items}
    rows={}
    for j in range(4):rows.update(run([r for r in todo if r[0]==j],v.load(tag,codes)))
    module=v.load(tag,codes)
    order=sorted(todo,key=lambda r:(r[1],r[0]))
    assert run(order,module)==run(reversed(order),module)==rows
    if tag=='V':ref=rows
    diff={k:r for k,r in rows.items()if r!=ref[k]}
    loss=sorted(k for k in rows if ref[k]['ok']and not rows[k]['ok'])
    gain=sorted(k for k in rows if not ref[k]['ok'] and rows[k]['ok'])
    assert not loss and not any(r['paid'] and not ref[k]['paid']for k,r in diff.items())
    stats={}
    for m in ['all',*map(str,range(4))]:
        group=[r for k,r in rows.items()if m=='all'or k.startswith(m+'/')]
        stats[m]=dict(n=len(group),**{h:sum(r[h]for r in group)for h in ('ok','paid','contacts','closed','calls')},
            correct_order=sum(r['paid']and r['ok']for r in group),unauthorized=sum(r['paid']and not r['ok']for r in group))
    arms[tag]=dict(digest=digest(rows),gain=gain,loss=loss,delta=diff,stats=stats)
    print(tag,stats['all'],len(gain),len(loss),flush=True)
export('reserved',dict(passes=3,shops=v.SHOPS,tasks=todo,control=ref,arms=arms))
```

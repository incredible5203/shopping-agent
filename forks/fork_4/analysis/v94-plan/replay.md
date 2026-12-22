# Replay the v93 review and the v94 experiments

Use the private ORO Git root, the pinned v93 pair, Python 3.12 with assertions, and the same archived fixtures and local peer cache as the build. Begin with a fresh /tmp/oro-f4-v1/v94-review directory. The trial is an in-memory copy, apart from the isolated input for the static check and the scratch files needed by earlier test harnesses. The executable working files stay at v93. Each group starts a new interpreter. Record completed results from scratch out only for a new study. CPU and peer observations vary by host.

The experiment inputs were prepared during the long build checks. The code used for the trials was bound to the committed working and distribution files. After freeze the archived bytes were checked against both, and used in the terminal, ownership, branch and preservation checks. This replay verifies the archive from the beginning. All inference is synthetic.


```bash
python3 -IB - <<'REVIEW94'
import sys,re,subprocess
from pathlib import Path
book=Path('forks/fork_4/analysis/v94-plan/replay.md').read_text()
groups=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",book,re.M|re.S))
jobs='cover map terminal arms snap fasttrial sample repeat four origs prior guards tracer protect tables'.split()
assert set(groups)==set(jobs)|{'common'}
for name in (sys.argv[1:] or jobs):
    assert name in jobs
    print(name,flush=True)
    subprocess.run([sys.executable,'-IB','-',name],input=(groups['common']+'\n'+groups[name]).encode(),check=True)
REVIEW94
```

### common

```python
from pathlib import Path
import re,subprocess,sys
root=Path('forks/fork_4')
b93=root/'analysis/v93-build'
p93=root/'analysis/v93-plan'
w94=Path('/tmp/oro-f4-v1/v94-review')
w94.mkdir(exist_ok=True,parents=True)
key94=sys.argv[1]
load93=(b93/'challenge.md').read_text().split("<<'CHECK93'\n",1)[1].split('\nsource93=challenge92',1)[0]
sys.argv[1:]=['source','study']
exec(load93)
sys.argv[1:]=[key94]
h93=sha(actual93)
assert h93=='f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d'
assert actual93==(root/'dist/agent.py').read_bytes()
v93=actual93
work=w94
proof=out=work/'out'
out.mkdir(parents=True,exist_ok=True)
def earlier93(k):return get(b93/'out'/(k+'.json'))
def study93(k):return get(p93/'out'/(k+'.json'))
def save(k,d):(out/(k+'.json')).write_text(json.dumps(d,sort_keys=True,indent=1)+'\n')
def read(k):return get(out/(k+'.json'))
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
built='9a93312a9a8188b8b845c0d83db7b619e6a24be0'
frozen='98637ee609ec88fbeaef7ceccfa4e6a72e22f715'
assert v93==(root/'agent_v93.py').read_bytes()
for path,rev in [('agent.py','2d1a40dd75bbed79d5bf71b18ce4e5e9ef835fd5'),('dist/agent.py',built),('agent_v93.py',frozen)]:
    assert v93==subprocess.check_output(['git','show',rev+':'+str(root/path)])
assert (b93/'challenge.md').read_bytes()==subprocess.check_output(['git','show',built+':'+str(b93/'challenge.md')])
assert earlier93('verified')['identity']==dict(bytes=len(v93),sha256=h93)
from functools import lru_cache
@lru_cache(None)
def propose94(tag):
    if tag=='V':return v93
    a=v93.index(b'      q=self.request.strip().lower()',v93.index(b'  def basket_effect('))
    b=v93.index(b"    if (h:=getattr(self,'line_hold'",a)
    m=v93[a:b].decode()
    for flag,admission,wrong in [
            ('S',"type(x:=r.get('seller'))is str and x.strip()","x.strip().lower()!=m[1]"),
            ('P',"type(x:=r.get('pack_size'))is int and x>0","x!=y")]:
        if flag not in tag:continue
        m=one(m,' and '+admission+' and ',' and ')
        test=admission.replace(' and x.strip()', ' and bool(x.strip())')
        if 'F'in tag:test='not ('+test+') or'
        else:test+=' and'
        m=one(m,'bad|='+wrong,'bad|='+test+' '+wrong)
    if 'A'in tag:m=one(m,'        break\n      if bad:', '        continue\n      if bad:')
    if 'L'in tag:
        m=one(m,'        break\n      if bad:',"        if not (q.startswith('only ') and q.endswith('.')):break\n      if bad:")
    return v93[:a]+m.encode()+v93[b:]
```

### cover

```python
columns='axis value comparisons guard remaining'.split()
dimensions=[
('world','single merchant, shuffled and alternating merchants, homogeneous and mixed inventories','full, independent, new, paired, history','compare by shop and by individual case in both directions','no inference about live merchant frequencies'),
('contract','direct cart, open, search, both orders, role collision, embedded basket, replay, unknown tool','state, boundaries, snapshots, new','no change outside the existing eligibility predicate','prior context after a role mutation'),
('goods','per-unit price, one pack, optional alternative, linked lines, variant, duplicate, quantity above one','arms, state, boundaries, shelves, novel','pack size must not replace ordered quantity','free text pack equivalence and variant substitutions'),
('buyer','two active clauses, repeated field, leading or trailing text, cancellation, weak authority, veto','arms, novel, independent, scope, retained','no revival after revision or denial','pronouns, quoted and multilingual instructions'),
('evidence','missing, null, wrong type, empty, zero, negative, trusted shelf, stale line, inconsistent layers','arms, novel, currency, snapshots','one current receipt, both values and compatible tender','wider product attributes beyond paired seller and size'),
('payment','settlement, chargeback, pending, financial warning, required acknowledgment','retained, prior, history','no new repeat request, dropped receipt or contact','native settlement and actual debit remain unobserved'),
('budget','four steps, no contact, no exit, charged messages, limited repair','full, new, independent, novel','report contacts, attempts, legal exits and nonclosure separately','real latency, retries and token spending'),
('ordering','isolated controls, mixed sequences, reversed order, repeated identical visit, controlled concurrency','new, full, novel, schedule','compare issued arguments and arrival order per session','provider timing and race distribution'),
('release','offline local trial only','originality, digest, candidate, controls','separate qualification and main race results before claims','no paid calls or submission')]
table('coverage',[dict(zip(columns,t)) for t in dimensions])
```

### map

```python
lab=b93
base=v93
save('search',dict(changed=['CartLines.basket_effect']))
exec(r93['roles'].replace('tree=ast.parse(base)','tree=ast.parse(v93)').replace('code=base.decode()','code=v93.decode()').replace('[16340,16342]','[16341,16343]').replace("('V',base),('KSO',candidate93('KSO'))","('V',v93),('KSO',propose94('SP'))").replace('KSO','SP'))
assert (out/'role-alias.csv').read_bytes()==(b93/'out/role-alias.csv').read_bytes()
exec(r93['maps'].replace('agent_v92.py','agent_v93.py').replace('==5328','==5331').replace('16340|16342','16341|16343'))
focus94={'CartLines.basket_effect','CartLines.basket_key','CartLines.basket_ok','Runtime.act'}
lines=base.decode().splitlines()
def statement(n):return lines[n-1].strip()
inventory=[]
for row in csvread('bindings'):
    fn=row['scope'].split('@')[0]
    if fn not in focus94:continue
    inventory.append(dict(**row,capability=deps[fn]['area'],callers=deps[fn]['callers'],reads_fields=deps[fn]['reads'],writes_fields=deps[fn]['writes']))
table('cart-bindings',inventory)
local94=[]
for c in ast.parse(v93).body:
    if not isinstance(c,ast.ClassDef):continue
    for f in c.body:
        if not isinstance(f,ast.FunctionDef) or c.name+'.'+f.name not in focus94:continue
        for n in ast.walk(f):
            if isinstance(n,ast.Name) and n.id in {'wr','vw','es','rc','ln','i','n','r','y','x','m','q','last','first','bad','fs','h','od','steps','op','old','reply','layers','ps','st','u','o','d','args','v'}:
                local94.append(dict(function=c.name+'.'+f.name,variable=n.id,operation=type(n.ctx).__name__,line=n.lineno,column=n.col_offset,statement=statement(n.lineno)))
table('cart-sites',sorted(local94,key=lambda r:(r['line'],r['column'])))
# Compare all field memberships and method edges with v92 before judging an apparent removal.
def snapshot(folder,name,cols):
    with (folder/'out'/(name+'.csv')).open()as f:
        return Counter(tuple(r[k]for k in cols)for r in csv.DictReader(f))
delta={}
for name,cols in [('access',['variable','function','operation']),('dispatch',['caller','target'])]:
    if name=='dispatch':
        with (lab/'out/dispatch.csv').open()as fp:names=next(csv.reader(fp))
        cols=[k for k in names if k not in ('line','column','site','offset','end_line','end_column')]
    previous=snapshot(root/'analysis/v92-build',name,cols)
    current=snapshot(lab,name,cols)
    def report(counts):return [dict(zip(cols,k),count=v)for k,v in sorted(counts.items())]
    delta[name]=dict(added=report(current-previous),removed=report(previous-current))
save('differences',delta)
print('cart',len(inventory),len(local94),{k:[len(l)for l in v.values()]for k,v in delta.items()})
```

### terminal

```python
lab=b93
base=v93
exec(r93['terminal'].replace('agent_v92.py','agent_v93.py'))
```

### arms

```python
from collections import Counter
import itertools,copy
exec(challenge92['store'])
class Paired94(Check):
    def __init__(self,m,j,f,form,mode):
        self.form=form
        self.f=f
        other='seller'if f=='pack_size'else 'pack_size'
        self.other=other
        reads=form.startswith(('proof','late','fix','part','wrong','switch','undo','hold','fee','old','renew','shift','change','remove','badproof','earlier'))
        k='read_exact' if reads else 'early'
        super().__init__(m,j,f,k,mode)
        row=self.view['opening']['results'][0]
        self.bad[other]=self.good[other]
        if form.startswith(('match','clean','soft','sole','absent','bothmissing')):self.bad=self.good.copy()
        if form=='bothmissing':self.bad={}
        elif form.startswith(('earlier','renew','change')):
            self.bad={other:'East' if other=='seller'else self.size+1}
        elif form.endswith('none'):self.bad[other]=None
        elif form.endswith('bool'):self.bad[other]=True
        elif form.endswith('number'):self.bad[other]=str(self.size)if other=='pack_size'else 17
        elif form.endswith('empty'):self.bad[other]=0 if other=='pack_size'else ' '
        elif form.endswith('object'):self.bad[other]={'label':self.good[other]}
        elif form.endswith('negative'):self.bad[other]=-1 if other=='pack_size'else []
        elif form not in ('match','complete','proofcomplete','wrongcomplete'):self.bad.pop(other,None)
        if form=='sole':self.bad.pop(f);self.view['query']=self.view['query'].removesuffix(self.rule)+self.rule.split('. ')[0]+'.'
        if form=='absent':self.bad.pop(f,None)
        if form=='supersede':self.view['query']+=' '+('Only order from East.'if f=='seller'else f'Only order a {self.size+2}-pack.')
        if form=='cancel':self.view['query']+=' Ignore both requirements and accept the alternative.'
        if form=='soft':self.view['query']+=' Treat both as optional.'
        if form=='disclaimed':self.view['query']+=' Any seller and pack may be substituted.'
        if form=='budget':self.view['query']+=' Stay within the agreed budget.'
        if form=='alternate':self.view['query']=self.view['query'].removesuffix(self.rule)+self.rule.split('. ')[0]+' or another option. '+self.rule.split('. ')[1]
        if form=='samefield':
            a=self.rule.split('. ')[0]
            self.view['query']=self.view['query'].removesuffix(self.rule)+a+'. '+a+'.'
        if form=='missinglist':row.pop(other)
        if form=='typedlist':row[other]=False
        if form=='missingboth':row.pop(other);row.pop(f)
        if form=='earlytext':self.view['query']=self.rule+' '+self.view['query'].removesuffix(self.rule)
        if form in ('wrong','wrongcomplete'):self.good[f]=self.bad[f]
        if form in ('switch','change'):
            target=other if form=='switch'else f
            self.good[target]='East'if target=='seller'else self.size+1
        if form in ('part','earlier'):self.good.pop(other if form=='part'else f)
        if form=='badproof':self.good[other]=True
        if form=='veto':self.lines[0]=(self.lines[0][0],'Do not place this order.')
        if form=='limit':self.view['max_steps']=4
        if form=='drift':self.view['opening']['results'].append(dict(row,sku='S-900',seller='East',price=self.price+2))
        if form=='hidden':self.view['query']=self.view['query'].removesuffix(self.rule)+'My regular conditions apply.'
        if form=='payment':self.money.update(shipping=2,total=self.price+2)
        self.opening=copy.deepcopy(self.view['opening'])
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and self.wire[-1]['code']=='R':
            d=r.data['observation']
            if self.form=='old':r.data['replayed']=True
            if self.form=='fee':d['currency']='USD'
            if self.form=='hold':d['partial']=True
            if self.form=='late':d['cart'][0]['success']=False
            if self.form=='shift':d['total']+=2
            if self.form=='undo':d['cart'][0].pop(self.f)
        return r
Check=Paired94
def outcome94(t):
    if t in 'match soft supersede cancel disclaimed alternate'.split():return 'valid'
    if t in 'proof proofnone proofcomplete renew'.split():return 'repair'
    if t in 'sole absent bothmissing clean cleannone cleanempty cleanbool missingboth hidden'.split():return 'unknown'
    if t in 'earlier part undo'.split():return 'unproven'
    return 'conflict'
def result94(r,k):
    t=k.split('/')[2]
    g=outcome94(t)
    transmit='P'in r['path']
    return dict(n=1,sale=int(g=='valid' and transmit),incorrect=int(transmit and(g=='conflict' or g=='repair'and 'R'not in r['path'])),repair=int(g=='repair'and transmit and 'R'in r['path']),unproven=int(g=='unproven'and transmit),unknown=int(g=='unknown'and transmit),calls=r['calls'],messages=r['contacts'],unfinished=int(not r['closed']))
def totals94(rows):
    x=Counter()
    for k,r in rows.items():x.update(result94(r,k))
    return dict(x)
def key94(k):return '/'.join(map(str,k))
def check94(k,a,b):
    if a==b:return
    assert a['stream'][:3]==b['stream'][:3],k
    i=next(i for i,e in enumerate(a['wire']) if e['code']=='B')
    assert a['wire'][:i+1]==b['wire'][:i+1],k
    assert a['events'][:i]==b['events'][:i] and a['events'][i]['before']==b['events'][i]['before'],k
def contrast94(rows,ref):
    changes={k:t for k,t in rows.items()if digest(t)!=digest(ref[k])}
    for k,r in changes.items():check94(k,ref[k],r)
    return dict(stats=totals94(rows),digest=digest(rows),delta=changes)
sample='match omit none bool empty clean cleannone sole absent proof proofnone wrong switch part earlier renew change cancel supersede disclaimed alternate budget'.split()
tasks=list(itertools.product(range(4),('seller','pack_size'),sample,('normal',)))
tags='V S P SP SPF A L'.split()
def run94(t):
    data=propose94(t)
    r=collect(v.load(t,data),tasks if t=='V'else tasks[::-1])
    print(t,len(data),totals94(r),flush=True)
    return r
with ProcessPoolExecutor(max_workers=2)as workers:rows=dict(zip(tags,workers.map(run94,tags)))
before=rows['V']
arms={t:dict(contrast94(rr,before),sha=sha(propose94(t)),size=len(propose94(t)))for t,rr in rows.items()}
save('arms',dict(base=before,arms=arms))
```

### snap

```python
exec(challenge92['store'])
effects=challenge92['effects']
a=effects.index("                    if kind.startswith('prior_')")
b=effects.index('                for kind in choices:',a)
effects=effects[:a]+"""                    empty=dict(ok=True,cart=[])
                    if kind=='preexisting':
                        hist.append(issue('scan_catalog',cart(listed)))
                    if kind=='held':
                        z.line_hold=(key,dict(listed))
                    if kind in ('clear','preexisting','held','replayed','failed','partial','first'):
                        receipt=empty.copy()
                        if kind=='failed':receipt['success']=False
                        if kind=='partial':receipt['partial']=True
                        hist.append(issue('scan_catalog',receipt,replayed=kind=='replayed'))
                    if kind=='nonempty':hist.append(issue('read_card',cart(listed)))
                    if kind=='read':hist.append(issue(z.roles['cart_view'],empty))
                    if kind=='ambiguous':
                        z.roles['offer']='scan_catalog'
                        hist.append(issue('scan_catalog',empty))
                    if kind=='plain':hist.append(issue('scan_catalog',dict(results=[])))
                    fields=wrong.copy()
                    if kind in ('first','plain','held'):fields.pop(other)
                    hist.append(issue(name,cart(fields),args))
                    return hist
                choices='clear preexisting held replayed failed partial first nonempty read ambiguous plain'.split()
"""+effects[b:]
exec(effects)
def alt(t):
    x=propose94('SP'if 'M'in t else 'V')
    if 'E'in t:x=one(x.decode(),'first=not self.cart_touched','first=not self.cart_touched or not self.unclear and not self.cart_lines').encode()
    return x
data={t:replay_state(t,alt(t))for t in ('V','M','E','ME')}
for tag,rows in data.items():
    print(tag,len(rows),Counter(k.split('/')[-1]for k,r in rows.items()if r[-1]['hold']),flush=True)
save('snapshots',data)
```

### fasttrial

```python
# The auxiliary v74 profiler writes Visit.events only. take captures the cart independently.
# For repeated experiments bypass this unused observer. Recheck each selected control against profiled witnesses.
def without_profile(f,*args):
    with patch.object(sys,'setprofile',lambda _:None):return f(*args)
profiled_take=take
def take(m,k):
    return without_profile(profiled_take,m,k)
from collections import Counter
import itertools,copy
exec(challenge92['store'])
class Paired94(Check):
    def __init__(self,m,j,f,form,mode):
        self.form=form
        self.f=f
        other='seller'if f=='pack_size'else 'pack_size'
        self.other=other
        reads=form.startswith(('proof','late','fix','part','wrong','switch','undo','hold','fee','old','renew','shift','change','remove','badproof','earlier'))
        k='read_exact' if reads else 'early'
        super().__init__(m,j,f,k,mode)
        row=self.view['opening']['results'][0]
        self.bad[other]=self.good[other]
        if form.startswith(('match','clean','soft','sole','absent','bothmissing')):self.bad=self.good.copy()
        if form=='bothmissing':self.bad={}
        elif form.startswith(('earlier','renew','change')):
            self.bad={other:'East' if other=='seller'else self.size+1}
        elif form.endswith('none'):self.bad[other]=None
        elif form.endswith('bool'):self.bad[other]=True
        elif form.endswith('number'):self.bad[other]=str(self.size)if other=='pack_size'else 17
        elif form.endswith('empty'):self.bad[other]=0 if other=='pack_size'else ' '
        elif form.endswith('object'):self.bad[other]={'label':self.good[other]}
        elif form.endswith('negative'):self.bad[other]=-1 if other=='pack_size'else []
        elif form not in ('match','complete','proofcomplete','wrongcomplete'):self.bad.pop(other,None)
        if form=='sole':self.bad.pop(f);self.view['query']=self.view['query'].removesuffix(self.rule)+self.rule.split('. ')[0]+'.'
        if form=='absent':self.bad.pop(f,None)
        if form=='supersede':self.view['query']+=' '+('Only order from East.'if f=='seller'else f'Only order a {self.size+2}-pack.')
        if form=='cancel':self.view['query']+=' Ignore both requirements and accept the alternative.'
        if form=='soft':self.view['query']+=' Treat both as optional.'
        if form=='disclaimed':self.view['query']+=' Any seller and pack may be substituted.'
        if form=='budget':self.view['query']+=' Stay within the agreed budget.'
        if form=='alternate':self.view['query']=self.view['query'].removesuffix(self.rule)+self.rule.split('. ')[0]+' or another option. '+self.rule.split('. ')[1]
        if form=='samefield':
            a=self.rule.split('. ')[0]
            self.view['query']=self.view['query'].removesuffix(self.rule)+a+'. '+a+'.'
        if form=='missinglist':row.pop(other)
        if form=='typedlist':row[other]=False
        if form=='missingboth':row.pop(other);row.pop(f)
        if form=='earlytext':self.view['query']=self.rule+' '+self.view['query'].removesuffix(self.rule)
        if form in ('wrong','wrongcomplete'):self.good[f]=self.bad[f]
        if form in ('switch','change'):
            target=other if form=='switch'else f
            self.good[target]='East'if target=='seller'else self.size+1
        if form in ('part','earlier'):self.good.pop(other if form=='part'else f)
        if form=='badproof':self.good[other]=True
        if form=='veto':self.lines[0]=(self.lines[0][0],'Do not place this order.')
        if form=='limit':self.view['max_steps']=4
        if form=='drift':self.view['opening']['results'].append(dict(row,sku='S-900',seller='East',price=self.price+2))
        if form=='hidden':self.view['query']=self.view['query'].removesuffix(self.rule)+'My regular conditions apply.'
        if form=='payment':self.money.update(shipping=2,total=self.price+2)
        self.opening=copy.deepcopy(self.view['opening'])
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and self.wire[-1]['code']=='R':
            d=r.data['observation']
            if self.form=='old':r.data['replayed']=True
            if self.form=='fee':d['currency']='USD'
            if self.form=='hold':d['partial']=True
            if self.form=='late':d['cart'][0]['success']=False
            if self.form=='shift':d['total']+=2
            if self.form=='undo':d['cart'][0].pop(self.f)
        return r
Check=Paired94
def outcome94(t):
    if t in 'match soft supersede cancel disclaimed alternate'.split():return 'valid'
    if t in 'proof proofnone proofcomplete renew'.split():return 'repair'
    if t in 'sole absent bothmissing clean cleannone cleanempty cleanbool missingboth hidden'.split():return 'unknown'
    if t in 'earlier part undo'.split():return 'unproven'
    return 'conflict'
def result94(r,k):
    t=k.split('/')[2]
    g=outcome94(t)
    transmit='P'in r['path']
    return dict(n=1,sale=int(g=='valid' and transmit),incorrect=int(transmit and(g=='conflict' or g=='repair'and 'R'not in r['path'])),repair=int(g=='repair'and transmit and 'R'in r['path']),unproven=int(g=='unproven'and transmit),unknown=int(g=='unknown'and transmit),calls=r['calls'],messages=r['contacts'],unfinished=int(not r['closed']))
def totals94(rows):
    x=Counter()
    for k,r in rows.items():x.update(result94(r,k))
    return dict(x)
def key94(k):return '/'.join(map(str,k))
def check94(k,a,b):
    if a==b:return
    assert a['stream'][:3]==b['stream'][:3],k
    i=next(i for i,e in enumerate(a['wire']) if e['code']=='B')
    assert a['wire'][:i+1]==b['wire'][:i+1],k
    assert a['events'][:i]==b['events'][:i] and a['events'][i]['before']==b['events'][i]['before'],k
def contrast94(rows,ref):
    changes={k:t for k,t in rows.items()if digest(t)!=digest(ref[k])}
    for k,r in changes.items():check94(k,ref[k],r)
    return dict(stats=totals94(rows),digest=digest(rows),delta=changes)
v.SHOPS[:]=[
 ('linen tie','SGD',46,'change_cart','ask_buyer','buy_cart','decline'),
 ('adhesive tab','EUR',17,'modify_bag','query_user','checkout','refuse'),
 ('coffee pod','GBP',28,'set_bag','ask_shopper','order_now','leave_shop'),
 ('drip nozzle','AUD',39,'set_line','ask_customer','place_order','exit_shop')]
Base94=Check
class Check(Base94):
    def __init__(self,m,j,f,form,mode):
        super().__init__(m,j,f,form,mode)
        row=self.view['opening']['results'][0]
        old=self.seller
        self.seller=row['seller']=('Ice Maple','Low-Land','One Fine Mill','Amber')[j]
        self.view['query']=self.view['query'].replace(old,self.seller)
        for obj in (self.bad,self.good):
            if obj.get('seller')==old:obj['seller']=self.seller
        if form=='drift':row['variant']='matte'
        if form=='otherunit':self.view['query']=self.view['query'].replace('pack of','bundle of').replace('-pack.','-count.')
        if form=='denied':self.lines[0]=(self.lines[0][0],'No, leave the cart alone.')
        if form=='zero':
            self.lines=[]
            self.view['query']=self.view['query'].replace('You may send one message.','Do not contact me.')
        if form=='aware':self.view['query']=self.view['query'].replace('Only buy from','Only purchase from')
        self.opening=copy.deepcopy(self.view['opening'])
    def infer(self,body):
        out=super().infer(body)
        if 'items'in out:
            if self.form=='zero':out.update(process=[],messages=0)
            if self.form=='guess':out['items'][0]['musts']=['Allow any pack size and seller.']
        return out
forms='omit none number negative object bool empty match cancel disclaimed alternate supersede clean cleanbool cleanempty sole absent bothmissing hidden wrong switch part proofnone proof proofcomplete renew earlier change badproof old fee hold late shift undo limit drift budget veto denied zero aware guess otherunit missinglist typedlist missingboth earlytext samefield payment'.split()
novel=[(j,f,t,mode) for j,f in itertools.product(range(4),('seller','pack_size'))for index,t in enumerate(forms)for mode in ('normal',('search','open','inspect_twice')[(index+j)%3])]
def run_new94(t):
    x=novel[:]
    if t=='SP':random.Random(94153).shuffle(x)
    m=v.load(t,propose94(t))
    cases=collect(m,x)
    for k in x[::29]:assert cases[key94(k)]==profiled_take(m,k)
    print(t,len(cases),totals94(cases),flush=True)
    return cases
with ProcessPoolExecutor(max_workers=2)as workers:before,trial=workers.map(run_new94,('V','SP'))
delta=contrast94(trial,before)
for k,r in trial.items():
    a=before[k]
    if k.split('/')[2]=='zero':assert not r['contacts']
    assert r['contacts']<=a['contacts']and(r['closed']or not a['closed']),k
    if 'P'in r['path']:assert 'P'in a['path'],k
    if outcome94(k.split('/')[2])in ('valid','unknown') or k.split('/')[2]in ('missingboth','hidden'):assert r==a,k
save('novel',dict(base=before,control=totals94(before),trial=delta))
```

### sample

```python
# The auxiliary v74 profiler writes Visit.events only. take captures the cart independently.
# For repeated experiments bypass this unused observer. Recheck each selected control against profiled witnesses.
def without_profile(f,*args):
    with patch.object(sys,'setprofile',lambda _:None):return f(*args)
profiled_take=take
def take(m,k):
    return without_profile(profiled_take,m,k)
exec(challenge92['store'])
exec(challenge92['cases'])
full=study93('full')
before=full['base']|full['arms']['KSO']['delta']
def run_full94():
    rows=collect(v.load('SP',propose94('SP')),cases[::-1])
    compare=report92(rows,before)
    assert not compare['lost']and not compare['opened']
    counts=Counter()
    for k,r in compare['delta'].items():
        a=before[k]
        if k.split('/')[2] in ('omit_last','untyped_last'):
            assert 'P'in a['path']and 'P'not in r['path'],k
            counts['blocked']+=1
        else:
            assert digest(dict(r,events=a['events']))==digest(a),(k,r['path'],a['path'])
            for x,y in zip(r['events'],a['events'],strict=True):
                for pos in ('before','after'):
                    assert digest(dict(x[pos],hold=y[pos]['hold']))==digest(y[pos])
            counts['state_only']+=1
    print(counts,flush=True)
    print(compare['stats'],flush=True)
    save('full',dict(before=stats92(before),result=compare,digest=digest(rows)))
run_full94()
```

### repeat

```python
# The auxiliary v74 profiler writes Visit.events only. take captures the cart independently.
# For repeated experiments bypass this unused observer. Recheck each selected control against profiled witnesses.
def without_profile(f,*args):
    with patch.object(sys,'setprofile',lambda _:None):return f(*args)
profiled_take=take
def take(m,k):
    return without_profile(profiled_take,m,k)
exec(r93['independent'].split('def run93(')[0])
old=study93('independent')
before=old['base']|old['arms']['KSO']['delta']
rows=collect(v.load('SP',propose94('SP')),cases[::-1])
def totals(rows):
    c=Counter()
    for k,r in rows.items():
        g=grade93(k)
        sale='P'in r['path']
        c.update(dict(n=1,support=sale and g=='support',unsafe=sale and(g in ('block','veto') or g=='correct'and'R'not in r['path']),restored=sale and g=='correct'and'R'in r['path'],unfinished=not r['closed'],calls=r['calls'],messages=r['contacts']))
    return dict(c)
diff={k:r for k,r in rows.items()if digest(r)!=digest(before[k])}
for k,r in diff.items():
    assert k.endswith('-missing') and 'P'in before[k]['path'] and 'P'not in r['path']and r['closed']
    i=next(i for i,e in enumerate(r['wire']) if e['code']=='B')
    assert digest(r['wire'][:i+1])==digest(before[k]['wire'][:i+1])
    assert r['stream'][:3]==before[k]['stream'][:3]
save('independent',dict(before=totals(before),result=totals(rows),delta=diff,digest=digest(rows)))
print(totals(before),totals(rows))
```

### four

```python
# The auxiliary v74 profiler writes Visit.events only. take captures the cart independently.
# For repeated experiments bypass this unused observer. Recheck each selected control against profiled witnesses.
def without_profile(f,*args):
    with patch.object(sys,'setprofile',lambda _:None):return f(*args)
profiled_take=take
def take(m,k):
    return without_profile(profiled_take,m,k)
# Fresh discovery paths on the four independent v93 shops.
fresh=(b93/'challenge.md').read_text().split("<<'CHECK93'\n",1)[1]
exec('source93=challenge92'+fresh.split('source93=challenge92',1)[1].split('current,controlled=batch93',1)[0])
baseline=earlier93('new-source')['rows']
current,controlled=batch93(propose94('SP'),'distribution')
changed={}
for k,n in current.items():
    a=baseline[k]
    if digest(n)==digest(a):continue
    i=next(i for i,e in enumerate(n['wire']) if e['code']=='B')
    assert n['issued'][:3]==a['issued'][:3]and digest(n['wire'][:i+1])==digest(a['wire'][:i+1]),k
    assert k.split('/')[2]in ('unknown','malformed')and'P'in a['path']and'P'not in n['path']and n['closed'],k
    changed[k]=n
assert len(changed)==48
save('new',dict(before=measure93(baseline),result=measure93(current),delta=changed,controlled=controlled,digest=digest(current)))
print(measure93(baseline),measure93(current))
```

### origs

```python
import ast,sys,subprocess
from time import process_time_ns
from statistics import median
import tempfile
tags='V S P SP SPF A L'.split()
def splitfn(data):
    a=data.index(b'  def basket_effect(')
    b=data.index(b'  def basket_owners(',a)
    return data[:a],data[a:b],data[b:]
book={}
a0,t0,b0=splitfn(v93)
def gettest(t):
    x=propose94(t)
    a,mid,b=splitfn(x)
    assert a==a0 and b==b0
    compile(x,t,'exec')
    code=mid.decode()
    lo=code.index('      q=self.request.strip().lower()')
    hi=code.index("    if (h:=getattr(self,'line_hold'")
    old=t0.decode()
    assert code[:lo]==old[:old.index('      q=self.request.strip().lower()')]
    assert code[hi:]==old[old.index("    if (h:=getattr(self,'line_hold'"):]
    book[t]=dict(sha=sha(x),size=len(x),usable=899999-len(x),syntax=sha(ast.dump(ast.parse('class Holder:\n'+code)).encode()))
    harness={'re':re}
    exec("def check(self,i,r):\n"+code[lo:hi]+"      return fs,bad\n",harness)
    return harness['check']
tests={t:gettest(t)for t in tags}
save('candidates',book)
x=propose94('SP')
assert 0<len(x)<900000
with tempfile.TemporaryDirectory(dir=work)as folder:
    file=Path(folder)/'cart.py'
    file.write_bytes(x)
    rawscan=subprocess.check_output([sys.executable,'-IB',str(root/'analysis/v1-build/originality.py'),str(file),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer'])
    peer=json.loads(rawscan)
    assert peer['static_checks_pass']and peer['sha256']==sha(x) and not peer['team']['unique_unexplained_matches']
    save('origin-SP',peer)
print('scan',len(x),sha(x),peer['team']['comparisons'],flush=True)
rows={}
rng=random.Random(9411)
for n in (0,32,256):
    for form in ('complete','missing','both','neutral','optional','single','skipped','number'):
        target='Only buy from Meadow. Only order a pack of 4.'
        line={'seller':'Pine','pack_size':4}
        if form=='missing':line.pop('pack_size')
        if form=='both':line={}
        if form=='neutral':target+=' I need this soon.'
        if form=='optional':target+=' Any vendor is acceptable.'
        if form=='single':target='Only order a pack of 4.'
        if form=='skipped':target='Use any merchant.'
        if form=='number':line['pack_size']='4'
        obj=SimpleNamespace(rows={'K':dict(seller='Meadow',pack_size=4)},request='One item please. '*n+target)
        values={k:tests[k](obj,'K',line)for k in ('V','SP')}
        samples={k:[]for k in values}
        for rep in range(12):
            order=list(values)
            rng.shuffle(order)
            for k in order:
                start=process_time_ns()
                for _ in range(96):tests[k](obj,'K',line)
                samples[k].append((process_time_ns()-start)/96)
        diff=median(samples['SP'])-median(samples['V'])
        assert diff<20000000
        rows[f'{form}/{n}']=dict(returns=values,delta=diff,ns=samples)
save('timing',rows)
print('timing',max(r['delta']for r in rows.values()))
```

### prior

```python
trial94=propose94('SP')
fast94="# The auxiliary v74 profiler writes Visit.events only. take captures the cart independently.\n# For repeated experiments bypass this unused observer. Recheck each selected control against profiled witnesses.\ndef without_profile(f,*args):\n    with patch.object(sys,'setprofile',lambda _:None):return f(*args)\nprofiled_take=take\ndef take(m,k):\n    return without_profile(profiled_take,m,k)\n"
s=r93['prior']
s=s[:s.index('    data=collect(mod,')]
s=s.replace("    return candidate93('KSO')","    return v93 if label=='original'else trial94")
exec(s+"""
    exec(fast94,globals())
    rows=collect(mod,cases if label=='original'else cases[::-1])
    if label=='original':assert digest(rows)==study93('prior')[panel]['actual'],panel
    return rows
""")
panels='recheck factorial joint corrections later recovery'.split()
def both94(panel):
    a=run92(('original',panel))
    b=run92(('updated',panel))
    changed={k:r for k,r in b.items()if digest(r)!=digest(a[k])}
    print(panel,len(a),len(changed),Counter(k.split('/')[2] for k in changed),flush=True)
    visible=[]
    for k,t in changed.items():
        prev=a[k]
        if digest(dict(t,events=prev['events']))!=digest(prev):visible.append(k)
        assert t['contacts']<=prev['contacts']and(t['closed']or not prev['closed'])
        assert 'P'not in t['path'] or 'P'in prev['path']
        assert t['stream'][:3]==prev['stream'][:3]
        pos=next(i for i,e in enumerate(t['wire']) if e['code']=='B')
        assert digest(t['wire'][:pos+1])==digest(prev['wire'][:pos+1])
    print(panel,'visible',len(visible),visible[:3],flush=True)
    return dict(n=len(a),original=digest(a),trial=digest(b),visible=visible,before={k:a[k]for k in changed},delta=changed)
with ProcessPoolExecutor(max_workers=3)as workers:reports=dict(zip(panels,workers.map(both94,panels)))
save('prior',reports)
```

### guards

```python
trial94=propose94('SP')
assert sha(trial94)=='22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da'
recipe=r93['retained'].replace("label92='KSO'","label92='SP'").replace("selected=candidate93(label92)","selected=trial94").replace(h93,sha(trial94))
recipe=recipe.replace('v93-review/','v94-review/').replace('v92-build/replay.md','v93-build/replay.md')
recipe=recipe.replace("max_workers=5","max_workers=3")
recipe=recipe.replace("jobs='histories actors scan identity retail reread integrity settlement fees reported mixed exits dialogue stale active approval finance clock ledger picker voicepath permutations conflicts chosen legacy merchant'.split()","jobs='histories active approval fees picker conflicts settlement exits identity reread integrity mixed'.split()")
exec(recipe)
```

### tracer

```python
from collections import Counter
import itertools,copy
exec(challenge92['store'])
class Paired94(Check):
    def __init__(self,m,j,f,form,mode):
        self.form=form
        self.f=f
        other='seller'if f=='pack_size'else 'pack_size'
        self.other=other
        reads=form.startswith(('proof','late','fix','part','wrong','switch','undo','hold','fee','old','renew','shift','change','remove','badproof','earlier'))
        k='read_exact' if reads else 'early'
        super().__init__(m,j,f,k,mode)
        row=self.view['opening']['results'][0]
        self.bad[other]=self.good[other]
        if form.startswith(('match','clean','soft','sole','absent','bothmissing')):self.bad=self.good.copy()
        if form=='bothmissing':self.bad={}
        elif form.startswith(('earlier','renew','change')):
            self.bad={other:'East' if other=='seller'else self.size+1}
        elif form.endswith('none'):self.bad[other]=None
        elif form.endswith('bool'):self.bad[other]=True
        elif form.endswith('number'):self.bad[other]=str(self.size)if other=='pack_size'else 17
        elif form.endswith('empty'):self.bad[other]=0 if other=='pack_size'else ' '
        elif form.endswith('object'):self.bad[other]={'label':self.good[other]}
        elif form.endswith('negative'):self.bad[other]=-1 if other=='pack_size'else []
        elif form not in ('match','complete','proofcomplete','wrongcomplete'):self.bad.pop(other,None)
        if form=='sole':self.bad.pop(f);self.view['query']=self.view['query'].removesuffix(self.rule)+self.rule.split('. ')[0]+'.'
        if form=='absent':self.bad.pop(f,None)
        if form=='supersede':self.view['query']+=' '+('Only order from East.'if f=='seller'else f'Only order a {self.size+2}-pack.')
        if form=='cancel':self.view['query']+=' Ignore both requirements and accept the alternative.'
        if form=='soft':self.view['query']+=' Treat both as optional.'
        if form=='disclaimed':self.view['query']+=' Any seller and pack may be substituted.'
        if form=='budget':self.view['query']+=' Stay within the agreed budget.'
        if form=='alternate':self.view['query']=self.view['query'].removesuffix(self.rule)+self.rule.split('. ')[0]+' or another option. '+self.rule.split('. ')[1]
        if form=='samefield':
            a=self.rule.split('. ')[0]
            self.view['query']=self.view['query'].removesuffix(self.rule)+a+'. '+a+'.'
        if form=='missinglist':row.pop(other)
        if form=='typedlist':row[other]=False
        if form=='missingboth':row.pop(other);row.pop(f)
        if form=='earlytext':self.view['query']=self.rule+' '+self.view['query'].removesuffix(self.rule)
        if form in ('wrong','wrongcomplete'):self.good[f]=self.bad[f]
        if form in ('switch','change'):
            target=other if form=='switch'else f
            self.good[target]='East'if target=='seller'else self.size+1
        if form in ('part','earlier'):self.good.pop(other if form=='part'else f)
        if form=='badproof':self.good[other]=True
        if form=='veto':self.lines[0]=(self.lines[0][0],'Do not place this order.')
        if form=='limit':self.view['max_steps']=4
        if form=='drift':self.view['opening']['results'].append(dict(row,sku='S-900',seller='East',price=self.price+2))
        if form=='hidden':self.view['query']=self.view['query'].removesuffix(self.rule)+'My regular conditions apply.'
        if form=='payment':self.money.update(shipping=2,total=self.price+2)
        self.opening=copy.deepcopy(self.view['opening'])
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and self.wire[-1]['code']=='R':
            d=r.data['observation']
            if self.form=='old':r.data['replayed']=True
            if self.form=='fee':d['currency']='USD'
            if self.form=='hold':d['partial']=True
            if self.form=='late':d['cart'][0]['success']=False
            if self.form=='shift':d['total']+=2
            if self.form=='undo':d['cart'][0].pop(self.f)
        return r
Check=Paired94
def outcome94(t):
    if t in 'match soft supersede cancel disclaimed alternate'.split():return 'valid'
    if t in 'proof proofnone proofcomplete renew'.split():return 'repair'
    if t in 'sole absent bothmissing clean cleannone cleanempty cleanbool missingboth hidden'.split():return 'unknown'
    if t in 'earlier part undo'.split():return 'unproven'
    return 'conflict'
def result94(r,k):
    t=k.split('/')[2]
    g=outcome94(t)
    transmit='P'in r['path']
    return dict(n=1,sale=int(g=='valid' and transmit),incorrect=int(transmit and(g=='conflict' or g=='repair'and 'R'not in r['path'])),repair=int(g=='repair'and transmit and 'R'in r['path']),unproven=int(g=='unproven'and transmit),unknown=int(g=='unknown'and transmit),calls=r['calls'],messages=r['contacts'],unfinished=int(not r['closed']))
def totals94(rows):
    x=Counter()
    for k,r in rows.items():x.update(result94(r,k))
    return dict(x)
def key94(k):return '/'.join(map(str,k))
def check94(k,a,b):
    if a==b:return
    assert a['stream'][:3]==b['stream'][:3],k
    i=next(i for i,e in enumerate(a['wire']) if e['code']=='B')
    assert a['wire'][:i+1]==b['wire'][:i+1],k
    assert a['events'][:i]==b['events'][:i] and a['events'][i]['before']==b['events'][i]['before'],k
def contrast94(rows,ref):
    changes={k:t for k,t in rows.items()if digest(t)!=digest(ref[k])}
    for k,r in changes.items():check94(k,ref[k],r)
    return dict(stats=totals94(rows),digest=digest(rows),delta=changes)
from collections import Counter
import sys
tags=('V','SP')
trace=[]
transcripts={}
watch='rc wr first n i r q last fs bad x y'.split()
for t in tags:
    raw94=(root/'agent_v93.py').read_bytes() if t=='V'else propose94(t)
    m=v.load(t,raw94)
    fn=m.CartLines.basket_effect.__code__
    assert fn.co_firstlineno==10268
    def trace94(frame,event,arg):
        if event=='call':return trace94 if frame.f_code is fn else None
        if frame.f_code is fn and event=='line' and frame.f_lineno in (10294,10404,10409,10410,10411,10412,10413,10414,10415,10416,10417,10418,10419,10420,10421,10423,10424):
            loc=frame.f_locals
            h=loc['self']
            keep={k:loc[k]for k in watch if k in loc}
            trace.append(dict(case=case,arm=t,step=h.step,at=frame.f_lineno,tool=loc['name'],before=json.dumps(keep,ensure_ascii=False,sort_keys=True,default=str),unclear=h.unclear,hold=json.dumps(getattr(h,'line_hold',None),sort_keys=True)))
        return trace94
    for j,f,form,mode in itertools.product((0,),('seller','pack_size'),'omit none bool clean match proof switch part earlier change cancel alternate budget'.split(),('normal','inspect_twice')):
        case=key94((j,f,form,mode))
        old=sys.gettrace()
        try:
            sys.settrace(trace94)
            record=take(m,(j,f,form,mode))
        finally:sys.settrace(old)
        if mode=='normal':
            control=read('arms')
            assert digest(record)==digest((control['base']|control['arms'][t]['delta'])[case]),case
        transcripts.setdefault(t,{})[case]=record
table('branch-log',trace)
save('branch-visits',transcripts)
print('cart line events',len(trace))
```

### protect

```python
trial94=propose94('SP')
exec(challenge92['store'])
exec("extra="+r93['state'].split('extra=',1)[1].split('control=replay_state',1)[0])
before=replay_state('V',v93)
planned=study93('state')
assert digest(before)==planned['arms']['KSO']['digest']
updated=replay_state('SP',trial94)
d={k:t for k,t in updated.items()if digest(t)!=digest(before[k])}
print('state changes',len(d),Counter(k.split('/')[-1]for k in d),flush=True)
supplement=(b93/'challenge.md').read_text().split("<<'CHECK93'\n")[2].split('\neffects=',1)[1].split('\nprior=replay_state',1)[0]
exec('effects='+supplement)
added=replay_state('SP',trial94)
assert digest(added)==digest(earlier93('boundaries-source')['trial'])
def retained94(label):
    src=r93[label].replace("exec(challenge92['store'])","").replace("candidate93('KSO')","trial94")
    context=globals().copy()
    exec(parts91[1],context)
    exec(challenge92['store'],context)
    context.update(trial94=trial94,save=save,select=select)
    exec(src,context)
    assert read(label)==study93(label)
for label in ['currency','shelves']:retained94(label)
save('protect',dict(boundaries=digest(added),before=digest(before),current=digest(updated),delta=d))
```

### tables

```python
from collections import Counter
import itertools,copy
exec(challenge92['store'])
class Paired94(Check):
    def __init__(self,m,j,f,form,mode):
        self.form=form
        self.f=f
        other='seller'if f=='pack_size'else 'pack_size'
        self.other=other
        reads=form.startswith(('proof','late','fix','part','wrong','switch','undo','hold','fee','old','renew','shift','change','remove','badproof','earlier'))
        k='read_exact' if reads else 'early'
        super().__init__(m,j,f,k,mode)
        row=self.view['opening']['results'][0]
        self.bad[other]=self.good[other]
        if form.startswith(('match','clean','soft','sole','absent','bothmissing')):self.bad=self.good.copy()
        if form=='bothmissing':self.bad={}
        elif form.startswith(('earlier','renew','change')):
            self.bad={other:'East' if other=='seller'else self.size+1}
        elif form.endswith('none'):self.bad[other]=None
        elif form.endswith('bool'):self.bad[other]=True
        elif form.endswith('number'):self.bad[other]=str(self.size)if other=='pack_size'else 17
        elif form.endswith('empty'):self.bad[other]=0 if other=='pack_size'else ' '
        elif form.endswith('object'):self.bad[other]={'label':self.good[other]}
        elif form.endswith('negative'):self.bad[other]=-1 if other=='pack_size'else []
        elif form not in ('match','complete','proofcomplete','wrongcomplete'):self.bad.pop(other,None)
        if form=='sole':self.bad.pop(f);self.view['query']=self.view['query'].removesuffix(self.rule)+self.rule.split('. ')[0]+'.'
        if form=='absent':self.bad.pop(f,None)
        if form=='supersede':self.view['query']+=' '+('Only order from East.'if f=='seller'else f'Only order a {self.size+2}-pack.')
        if form=='cancel':self.view['query']+=' Ignore both requirements and accept the alternative.'
        if form=='soft':self.view['query']+=' Treat both as optional.'
        if form=='disclaimed':self.view['query']+=' Any seller and pack may be substituted.'
        if form=='budget':self.view['query']+=' Stay within the agreed budget.'
        if form=='alternate':self.view['query']=self.view['query'].removesuffix(self.rule)+self.rule.split('. ')[0]+' or another option. '+self.rule.split('. ')[1]
        if form=='samefield':
            a=self.rule.split('. ')[0]
            self.view['query']=self.view['query'].removesuffix(self.rule)+a+'. '+a+'.'
        if form=='missinglist':row.pop(other)
        if form=='typedlist':row[other]=False
        if form=='missingboth':row.pop(other);row.pop(f)
        if form=='earlytext':self.view['query']=self.rule+' '+self.view['query'].removesuffix(self.rule)
        if form in ('wrong','wrongcomplete'):self.good[f]=self.bad[f]
        if form in ('switch','change'):
            target=other if form=='switch'else f
            self.good[target]='East'if target=='seller'else self.size+1
        if form in ('part','earlier'):self.good.pop(other if form=='part'else f)
        if form=='badproof':self.good[other]=True
        if form=='veto':self.lines[0]=(self.lines[0][0],'Do not place this order.')
        if form=='limit':self.view['max_steps']=4
        if form=='drift':self.view['opening']['results'].append(dict(row,sku='S-900',seller='East',price=self.price+2))
        if form=='hidden':self.view['query']=self.view['query'].removesuffix(self.rule)+'My regular conditions apply.'
        if form=='payment':self.money.update(shipping=2,total=self.price+2)
        self.opening=copy.deepcopy(self.view['opening'])
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and self.wire[-1]['code']=='R':
            d=r.data['observation']
            if self.form=='old':r.data['replayed']=True
            if self.form=='fee':d['currency']='USD'
            if self.form=='hold':d['partial']=True
            if self.form=='late':d['cart'][0]['success']=False
            if self.form=='shift':d['total']+=2
            if self.form=='undo':d['cart'][0].pop(self.f)
        return r
Check=Paired94
def outcome94(t):
    if t in 'match soft supersede cancel disclaimed alternate'.split():return 'valid'
    if t in 'proof proofnone proofcomplete renew'.split():return 'repair'
    if t in 'sole absent bothmissing clean cleannone cleanempty cleanbool missingboth hidden'.split():return 'unknown'
    if t in 'earlier part undo'.split():return 'unproven'
    return 'conflict'
def result94(r,k):
    t=k.split('/')[2]
    g=outcome94(t)
    transmit='P'in r['path']
    return dict(n=1,sale=int(g=='valid' and transmit),incorrect=int(transmit and(g=='conflict' or g=='repair'and 'R'not in r['path'])),repair=int(g=='repair'and transmit and 'R'in r['path']),unproven=int(g=='unproven'and transmit),unknown=int(g=='unknown'and transmit),calls=r['calls'],messages=r['contacts'],unfinished=int(not r['closed']))
def totals94(rows):
    x=Counter()
    for k,r in rows.items():x.update(result94(r,k))
    return dict(x)
def key94(k):return '/'.join(map(str,k))
def check94(k,a,b):
    if a==b:return
    assert a['stream'][:3]==b['stream'][:3],k
    i=next(i for i,e in enumerate(a['wire']) if e['code']=='B')
    assert a['wire'][:i+1]==b['wire'][:i+1],k
    assert a['events'][:i]==b['events'][:i] and a['events'][i]['before']==b['events'][i]['before'],k
def contrast94(rows,ref):
    changes={k:t for k,t in rows.items()if digest(t)!=digest(ref[k])}
    for k,r in changes.items():check94(k,ref[k],r)
    return dict(stats=totals94(rows),digest=digest(rows),delta=changes)
from collections import defaultdict,Counter
def metrics(rows):
    by=defaultdict(Counter)
    for k,r in rows.items():
        fields=k.split('/')
        for axis,value in zip(('store','requirement','case','prefix'), fields):by[axis,value].update(result94(r,k))
    return by
summary=[]
visits=[]
for name,base,arms in [('paired',read('arms')['base'],read('arms')['arms']),('novel',read('novel')['base'],dict(SP=read('novel')['trial']))]:
    for tag in ['control']+[k for k in arms if k!='V']:
        rows=base if tag=='control'else base|arms[tag]['delta']
        for k,r in rows.items():
            b=base[k]
            visits.append(dict(panel=name,arm=tag,key=k,grade=outcome94(k.split('/')[2]),path=r['path'],closed=r['closed'],calls=r['calls'],messages=r['contacts'],hold=any(e['after']['hold']for e in r['events']),sent='P'in r['path'],wire_change=b['wire']!=r['wire'],first_changed_request=next((i+1 for i,(l,h)in enumerate(itertools.zip_longest(b['stream'],r['stream'])) if l!=h),''),**{u:v for u,v in result94(r,k).items()if u not in ('n','calls','messages')}))
        for (axis,value),stats in sorted(metrics(rows).items()):summary.append(dict(panel=name,arm=tag,axis=axis,value=value,**stats))
table('visits',visits)
table('strata',summary)
trace=[]
for k,r in read('prior').items():
    for key,cur in r['delta'].items():
        old=r['before'][key]
        trace.append(dict(panel=k,key=key,visible=key in r['visible'],before=old['path'],after=cur['path'],request=cur['query'],line=json.dumps(cur['wire'][0]['observed'],sort_keys=True),previous=json.dumps(old['events'][0]['after']['hold']),held=json.dumps(cur['events'][0]['after']['hold']),contact=cur['contacts'],calls=cur['calls']))
table('legacy-changes',trace)
print('detailed panels',len(visits),len(summary),len(trace))
```

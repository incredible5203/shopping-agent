# Reproduce the frozen v94 review and v95 decision

Use the private ORO Git root, Python 3.12 with assertions, the pinned v94 checkout, archived fixtures and the local peer cache used for the build. Use a fresh /tmp/oro-f4-v1/v95-review scratch directory. All buyer and inference interactions are synthetic. Each job runs in a separate interpreter. No order, submission or remote request is issued. The selected source is in memory apart from the isolated copies for scanning and historical probes. Do not copy timing or peer observations over a historical record.

The coverage and disposable experiment designs were prepared while the v94 checks ran. The final review binds the control to the archive and both Git revisions, and regenerates the ownership, live history and branch traces after freeze.


```bash
python3 -IB - <<'REVIEW95'
import sys,re,subprocess
from pathlib import Path
book=Path('forks/fork_4/analysis/v95-plan/replay.md').read_text()
groups=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",book,re.M|re.S))
jobs='cover syntax arms exercises full independent four novel fresh prior protect guards stall stall2 map terminal lineage trace exits authority finality tables'.split()
assert set(groups)==set(jobs)|{'common'}
for name in (sys.argv[1:] or jobs):
    assert name in jobs
    print(name,flush=True)
    subprocess.run([sys.executable,'-IB','-',name],input=(groups['common']+'\n'+groups[name]).encode(),check=True)
REVIEW95
```

### common

```python
from pathlib import Path
import re,sys,subprocess
root=Path('forks/fork_4')
b94=root/'analysis/v94-build'
job95=sys.argv[1]
load94=(b94/'decision.md').read_text().split("<<'CHECK94'\n",1)[1].split('\nfiles94=dict(',1)[0]
sys.argv[1:]=['source',job95]
exec(load94.replace('v94-build/panels/','v95-review/loader/'))
sys.argv[1:]=[job95]
v94=raw94
assert v94==(root/'dist/agent.py').read_bytes()==propose94('SP')
work=Path('/tmp/oro-f4-v1/v95-review')
proof=out=work/'out'
out.mkdir(parents=True,exist_ok=True)
def earlier94(k):return get(b94/'out'/(k+'.json'))
def study94(k):return wanted94(k)
from collections import Counter,defaultdict
import itertools,copy
from functools import lru_cache
cells95=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",(root/'analysis/v95-plan/replay.md').read_text(),re.M|re.S))
built94='8a8111f741185d055ee9310079f664759dab5da4'
freeze94='3ac2223566a6057f211d1305d06586f794230d3a'
assert v94==(root/'agent_v94.py').read_bytes()
for path,rev in [('agent.py','6914ec8d568617b4c0b8932cd48e4a01ea272c8d'),('dist/agent.py',built94),('agent_v94.py',freeze94)]:
    assert v94==subprocess.check_output(['git','show',rev+':'+str(root/path)])
for doc94 in ('decision.md','challenge.md','replay.md','out/verified.json'):
    assert (b94/doc94).read_bytes()==subprocess.check_output(['git','show',built94+':'+str(b94/doc94)])
assert earlier94('verified')['identity']==dict(bytes=len(v94),sha256=sha(v94))
@lru_cache(None)
def propose95(tag):
    if tag=='V':return v94
    data=v94.decode()
    a=data.index('      q=self.request.strip().lower()',data.index('  def basket_effect('))
    b=data.index("    if (h:=getattr(self,'line_hold'",a)
    part=data[a:b]
    if 'K'in tag:
        old=r"re.search(r'(?:^|[.!?]\s+)only "
        assert part.count(old)==2
        part=part.replace(old,"re.match(r'only ").replace('last','qs')
    if 'B'in tag or 'W'in tag or 'A'in tag:
        reminder=r'(please )?(keep|stay) (to|within) (my|the) (agreed |stated )?(budget|limit)[.!]?'
        if 'W'in tag:reminder=r'[^.!?]+\b(budget|limit)[.!]?'
        if 'A'in tag:reminder=r'(?!only )[^.!?]+[.!]?'
        pattern=r'(?<=[.!?])\s+'+reminder+'$'
        part=one(part,",q)[-2:]",",re.sub(r'"+pattern+"','',q))[-2:]")
    return (data[:a]+part+data[b:]).encode()
```

### cover

```python
columns='axis value comparisons guard remaining'.split()
dimensions=[
('world','single merchant, shuffled and alternating merchants, homogeneous and mixed inventories','v94 physical controls, linked, visits, exercises, fresh','compare by shop and by individual case in both directions','no inference about live merchant frequencies'),
('contract','direct cart, open, search, both orders, role collision, embedded basket, replay, unknown tool','retained, boundary, linked, history','no change outside the existing eligibility predicate','prior context after a role mutation'),
('goods','per-unit price, one pack, optional alternative, linked lines, variant, duplicate, quantity above one','arms, boundary, shelves, exercises','pack size must not replace ordered quantity','free text pack equivalence and variant substitutions'),
('buyer','two active clauses, repeated field, leading or trailing text, cancellation, weak authority, veto','arms, exercises, independent, retained','no revival after revision or denial','pronouns, quoted and multilingual instructions'),
('evidence','missing, null, wrong type, empty, zero, negative, trusted shelf, stale line, inconsistent layers','arms, exercises, currency, edge','one current receipt, both values and compatible tender','wider product attributes beyond paired seller and size'),
('payment','settlement, chargeback, pending, financial warning, required acknowledgment','retained, prior, history','no new repeat request, dropped receipt or contact','native settlement and actual debit remain unobserved'),
('budget','four steps, no contact, no exit, charged messages, limited repair','full, fresh, independent, exercises','report contacts, attempts, legal exits and nonclosure separately','real latency, retries and token spending'),
('ordering','isolated controls, mixed sequences, reversed order, repeated identical visit, controlled concurrency','fresh, full, exercises, arrival','compare issued arguments and arrival order per session','provider timing and race distribution'),
('release','offline local trial only','originality, digest, candidate, controls','separate qualification and main race results before claims','no paid calls or submission')]
table('coverage',[dict(zip(columns,t)) for t in dimensions])
```

### syntax

```python
import ast,sys,subprocess,tempfile
from time import process_time_ns
from statistics import median
tags='V K B KB KW KA'.split()
def splitfn(data):
    a=data.index(b'  def basket_effect(')
    b=data.index(b'  def basket_owners(',a)
    return data[:a],data[a:b],data[b:]
book={}
a0,t0,b0=splitfn(v94)
def gettest(t):
    x=propose95(t)
    a,mid,b=splitfn(x)
    assert a==a0 and b==b0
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
print({k:v['size']for k,v in book.items()},flush=True)
x=propose95('KB')
assert x.decode().encode()==x and 0<len(x)<900000
with tempfile.TemporaryDirectory(dir=work)as folder:
    file=Path(folder)/'cart.py'
    file.write_bytes(x)
    rawscan=subprocess.check_output([sys.executable,'-IB',str(root/'analysis/v1-build/originality.py'),str(file),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer'])
    peer=json.loads(rawscan)
    assert peer['static_checks_pass']and peer['sha256']==sha(x) and not peer['team']['unique_unexplained_matches']
    save('origin-KB',peer)
print('scan',len(x),sha(x),peer['team']['comparisons'],flush=True)
assert all((len(propose95(t))<900000)==(t!='B')for t in tags)
for t in tags:
    if t!='B':compile(propose95(t),t,'exec')
rng=random.Random(95521)
s='Only order from Shore.'
p='Only buy a pack of 4.'
cl=[s,p,s+' '+p,p+' '+s,s+' '+s,p+' '+p,s+' or Green.',s+' Only order from East.',s+' Ignore the last requirement.',s+' Only order a 4-pack.',p.lower()+' '+s.lower(),'Only buy from Shore or Sand.','She said: '+s,'Only buy from Shore!  '+p,'Only accept a four-pack.','Only order from Shore?','Only order from Shore!','Only order a 4-pack!','Only buy from Shore. Only buy a box of 4.','Only order from Shore!Only buy a pack of 4.']
tails=['','Stay within my budget.','Keep within the stated limit!','Please keep to my agreed budget','Keep to the limit.','Stay under 20.','Any pack will do.','Or change it to fit my budget.','Only order from East.','No! Keep within my budget.','Use any vendor within the budget.','Stay within budget.','Keep within my budget?','Keep within my budget if possible.','Keep within my limit. Buy any.','Revoked.','Keep within my budget. Keep within my limit.','Ignore that!','Stay within my limit.','Keep the total below my limit.']
lines=[{},dict(seller='East'),dict(pack_size=5),dict(seller='Shore',pack_size=4),dict(seller='East',pack_size=5),dict(seller=True,pack_size='5'),dict(seller=' shore ',pack_size=False)]
catalog=[dict(seller='Shore',pack_size=4),dict(seller='Shore'),dict(pack_size=4),dict(seller=False,pack_size=4)]
counts=Counter()
seeds=[]
for idx,(clause,tail,br,ln,ad) in enumerate(itertools.product(cl,tails,[' ','\t','\n','  '],lines,catalog)):
    q=clause+br+tail
    obj=SimpleNamespace(rows={'K':ad},request=q)
    a=tests['V'](obj,'K',ln)
    assert tests['K'](obj,'K',ln)==a
    b=tests['KB'](obj,'K',ln)
    assert b==tests['B'](obj,'K',ln)
    expected=tests['V'](SimpleNamespace(rows=obj.rows,request=clause),'K',ln)if tail in [tails[i]for i in (1,2,3,4,18)]else a
    assert b==expected,(q,a,b,expected)
    counts.update(tested=1,different=b!=a,hold=b[1]and not a[1],lost=a[1]and not b[1])
    if idx%677==0:seeds.append(dict(q=q,shelf=ad,receipt=ln,control=a,trial=b))
save('grammar',dict(results=dict(counts),samples=seeds))
print(counts,flush=True)
rows={}
for n in (0,32,256):
    for form in (0,1,2,3,4,7,9,10,12,16,18,19):
        obj=SimpleNamespace(rows={'K':catalog[0]},request='A separate line. '*n+s+' '+p+' '+tails[form])
        values={k:tests[k](obj,'K',lines[1]) for k in ('V','KB')}
        samples={k:[]for k in values}
        for rep in range(12):
            order=list(values)
            rng.shuffle(order)
            for k in order:
                start=process_time_ns()
                for _ in range(48):tests[k](obj,'K',lines[1])
                samples[k].append((process_time_ns()-start)/48)
        diff=median(samples['KB'])-median(samples['V'])
        assert diff<20000000
        rows[f'{form}/{n}']=dict(returns=values,delta=diff,ns=samples)
save('timing',rows)
print('timing',max(r['delta']for r in rows.values()))
```

### arms

```python
from collections import Counter
import itertools,copy
exec(r94['sample'].split('exec(challenge92')[0])
exec(challenge92['store'])
v.SHOPS[:]=[
 ('nylon anchor','DKK',32,'modify_bag','query_user','checkout','refuse'),
 ('gluten free wafer','ZAR',29,'set_line','ask_customer','place_order','exit_shop'),
 ('thread spool','MXN',42,'change_cart','ask_buyer','buy_cart','decline'),
 ('screen wipe','CAD',16,'set_bag','ask_shopper','order_now','leave_shop')]
Base95=Check
class Check(Base95):
    def __init__(self,m,j,f,form,mode):
        self.form=form
        k='read_exact'if form in 'proof partial wrong fee stale changed missing currency'.split()else 'early'
        super().__init__(m,j,f,k,mode)
        row=self.view['opening']['results'][0]
        merchant=('Deep Oak','Lake Line Goods','Kite-Way','Spruce')[j]
        first,second=self.rule.replace(self.seller,merchant).split('. ',1)
        self.good['seller']=self.seller=row['seller']=merchant
        other='seller'if f=='pack_size'else 'pack_size'
        self.bad[other]=self.good[other]
        rule=first+'. '+second
        reminder=('Keep within the agreed limit.','Please keep to my budget!','Stay within my stated budget.','Keep within the budget')[j]
        rev='You can change both to fit the budget.'
        tail=reminder
        if form=='strict':tail=''
        if form=='single':rule=first+'.'
        if form=='last':self.bad={'seller':'East','pack_size':self.size+2};self.bad.pop(f)
        if form=='omit':self.bad.pop(other)
        if form=='invalid':self.bad[other]=True
        if form=='both':self.bad={'seller':'East','pack_size':self.size+2}
        if form=='unknown':self.bad={}
        if form=='same':self.bad=self.good.copy()
        if form in ('revoked','allowed','changedmind','cancel','prefer','waiver'):rule=first+'.'
        if form=='revoked':tail='Forget the restriction.'
        if form=='allowed':tail=rev
        if form=='changedmind':tail='Only buy from East.'if f=='seller'else f'Only buy a pack of {self.size+2}.'
        if form=='cancel':tail=rev+' '+reminder
        if form=='prefer':tail='That was an example, any alternative is fine.'
        if form=='waiver':tail='Either version is acceptable within my limit!'
        if form=='alternate':rule=first+(' or East.'if f=='seller'else f' or a {self.size+2}-pack.')
        if form=='ambiguous':tail='Keep the total below my limit.'
        if form=='numeric':tail='Stay within my budget of 99.'
        if form=='conditional':tail='Please keep to my budget if possible.'
        if form=='loose':tail='Can you stay within my limit?'
        if form=='quote':rule='The discarded example says “'+rule+'”'
        if form=='lead':rule,tail=reminder,rule
        if form=='twice':tail+=' '+reminder
        if form=='denied':self.lines[0]=(self.lines[0][0],'Do not submit my order.')
        if form=='hidden':rule='Use my normal preferences.'
        if form=='wrong':self.good[f]=self.bad[f]
        if form=='changed':self.good[other]='North'if other=='seller'else self.size+1
        if form=='missing':self.good.pop(other)
        if form=='tight':self.view['max_steps']=4
        if form=='mix':
            self.view['opening']['results'].extend([dict(row,sku='S-8',seller='East',price=self.price+5),dict(row,sku='S-31',title='extra fastener',price=self.price+1)])
        if form=='zero':
            self.lines=[]
            self.view['query']=self.view['query'].replace('You may send one message.','Do not contact me.')
        self.view['query']=self.view['query'].removesuffix(self.rule)+rule+(' '+tail if tail else '')
        self.opening=copy.deepcopy(self.view['opening'])
    def infer(self,body):
        out=super().infer(body)
        if 'items'in out:
            if self.form=='zero':out.update(process=[],messages=0)
            if self.form=='noisy':out['items'][0]['musts']=['Choose any alternative.']
        return out
    def respond(self,path,body):
        r=super().respond(path,body)
        if path!='/environment/call':return r
        code=self.wire[-1]['code']
        obs=r.data['observation']
        if code=='R':
            if self.form=='partial':obs['partial']=True
            if self.form=='fee':obs['total']+=2
            if self.form=='currency':obs['currency']='USD'
            if self.form=='stale':r.data['replayed']=True
        if code in ('S','O') and self.form=='snapshot':obs['cart']=[]
        return r
def grade95(s):
    if s in 'same allowed revoked waiver changedmind cancel prefer alternate quote'.split():return 'allowed'
    if s in ('unknown','hidden'):return 'unknown'
    if s=='proof':return 'repair'
    return 'block'
def score95(k,row):
    transmit='P'in row['path']
    g=grade95(k.split('/')[2])
    return dict(n=1,support=int(transmit and g=='allowed'),miss=int(not transmit and g=='allowed'),unsafe=int(transmit and(g=='block'or g=='repair'and 'R'not in row['path'])),repair=int(g=='repair'and transmit and 'R'in row['path']),uncertain=int(transmit and g=='unknown'),calls=row['calls'],messages=row['contacts'],unfinished=int(not row['closed']))
def stats95(rows):
    c=Counter()
    for k,r in rows.items():c.update(score95(k,r))
    return dict(c)
def check95(k,a,b):
    if digest(a)==digest(b):return
    assert a['stream'][:3]==b['stream'][:3]and b['contacts']<=a['contacts'],k
    assert 'P'not in b['path']or 'P'in a['path'],k
    i=next(i for i,e in enumerate(a['wire']) if e['code']=='B')
    assert digest(a['wire'][:i+1])==digest(b['wire'][:i+1])and digest(a['events'][:i])==digest(b['events'][:i]),k
    assert digest(a['events'][i]['before'])==digest(b['events'][i]['before']),k
def compare95(a,b):
    d={k:r for k,r in b.items()if digest(r)!=digest(a[k])}
    for k,r in d.items():check95(k,a[k],r)
    return dict(delta=d,stats=stats95(b),digest=digest(b))
def follow(m,k,ordering='natural'):
    old=m._ModelLane.send
    issued=[]
    def send(lane,ticket):
        issued.append([ticket.kind,digest(ticket.body)])
        if ticket.kind=='forbid'and ordering=='reverse':
            lane.postponed=ticket
            return ticket
        r=old(lane,ticket)
        if hasattr(lane,'postponed'):
            e=lane.postponed
            del lane.postponed
            assert r.done.wait(20)
            old(lane,e)
        if ticket.kind=='forbid'and ordering=='serial':assert r.done.wait(20)
        return r
    with patch.object(m._ModelLane,'send',send):r=take(m,k)
    arrival=r['stream']
    sent=[h for kind,h in issued]
    assert len(issued)==r['calls'] and (sent==arrival or (sent[:2]==arrival[:2][::-1] and arrival[2:]==sent[2:] and [x[0]for x in issued[:2]]==['forbid','brief'])),(k,issued,arrival)
    return dict(r,issued=issued)


forms='single omit invalid same both last unknown proof partial revoked allowed changedmind waiver cancel prefer alternate quote conditional ambiguous'.split()
tasks=list(itertools.product(range(4),('seller','pack_size'),forms,('normal',)))
tags=['V','K','KB','KW','KA']
def run95(tag):
    m=v.load(tag,propose95(tag))
    rows={'/'.join(map(str,k)):follow(m,k,'serial')for k in (tasks if tag=='V'else tasks[::-1])}
    print(tag,stats95(rows),flush=True)
    return rows
with ProcessPoolExecutor(max_workers=2)as workers:rows=dict(zip(tags,workers.map(run95,tags)))
before=rows['V']
arms={t:compare95(before,b) for t,b in rows.items()}
save('arms',dict(base=before,arms=arms))
assert not arms['K']['delta']and not arms['KB']['stats']['miss']
assert all(arms[t]['stats']['miss']for t in ('KW','KA'))
```

### exercises

```python
exec(cells95['arms'].split('\nforms=')[0])

forms='strict single omit invalid same both last unknown proof partial wrong fee stale changed missing currency revoked allowed changedmind waiver cancel prefer alternate quote conditional ambiguous numeric loose lead twice denied hidden tight mix zero noisy snapshot'.split()
cases=[(j,f,t,mode) for j,f in itertools.product(range(4),('seller','pack_size'))for u,t in enumerate(forms)for mode in ('normal',('search','open','inspect_twice')[(u+j)%3])]
cases+=list(itertools.product(range(4),('seller','pack_size'),('single','proof','same','revoked','strict'),('no_exit',)))
def visits95(t):
    m=v.load(t,propose95(t))
    records={}
    order=cases[:]
    if t=='KB':random.Random(95471).shuffle(order)
    checks={}
    for k in order:
        key='/'.join(map(str,k))
        x=records[key]=follow(m,k,'serial')
        if k[2]=='zero':assert not x['contacts']
    for k in cases[::23]:
        key='/'.join(map(str,k))
        x=records[key]
        y=follow(m,k,'reverse')
        assert dict(y,stream=x['stream'])==x and y['stream'][:2]==x['stream'][:2][::-1]
        checks[key]=y['stream']
    print(t,stats95(records),flush=True)
    return records,checks
with ProcessPoolExecutor(max_workers=2)as workers:(a,ca),(b,cb)=workers.map(visits95,('V','KB'))
delta=compare95(a,b)
save('exercises',dict(base=a,trial=delta,control=stats95(a),arrivals=dict(V=ca,KB=cb)))
opened=[]
for k,r in delta['delta'].items():
    if a[k]['closed'] and not r['closed']:opened.append(k)
    grade=grade95(k.split('/')[2])
    assert grade not in ('allowed','unknown')and a[k]['issued'][:3]==r['issued'][:3],k
    if grade=='repair':assert 'R'in r['path']and 'P'in r['path'],k
print('additional unfinished',len(opened),opened[:2],flush=True)
assert all(k.endswith('/single/no_exit')for k in opened)
print('differences',Counter(k.split('/')[2]for k in delta['delta']))
```

### full

```python
exec(r94['sample'].split('exec(challenge92')[0])
def delta95(before,rows):
    changes={k:r for k,r in rows.items()if digest(r)!=digest(before[k])}
    for k,r in changes.items():
        a=before[k]
        i=next(i for i,e in enumerate(r['wire']) if e['code']=='B')
        assert digest(a['wire'][:i+1])==digest(r['wire'][:i+1]) and a['stream'][:3]==r['stream'][:3],k
        assert 'P'in a['path']and 'P'not in r['path']and r['closed'] and r['contacts']<=a['contacts'],k
    return changes
exec(challenge92['store'])
exec(challenge92['cases'])
full=study93('full')
previous=study94('full')
before=full['base']|full['arms']['KSO']['delta']|previous['result']['delta']
assert digest(before)==previous['digest']
rows=collect(v.load('KB',propose95('KB')),cases[::-1])
d=delta95(before,rows)
assert len(d)==24 and all(k.split('/')[2]=='tail'for k in d)
save('full',dict(before=stats92(before),after=stats92(rows),digest=digest(rows),delta=d))
print(stats92(before),stats92(rows),len(d))
```

### independent

```python
exec(r94['sample'].split('exec(challenge92')[0])
def delta95(before,rows):
    changes={k:r for k,r in rows.items()if digest(r)!=digest(before[k])}
    for k,r in changes.items():
        a=before[k]
        i=next(i for i,e in enumerate(r['wire']) if e['code']=='B')
        assert digest(a['wire'][:i+1])==digest(r['wire'][:i+1]) and a['stream'][:3]==r['stream'][:3],k
        assert 'P'in a['path']and 'P'not in r['path']and r['closed'] and r['contacts']<=a['contacts'],k
    return changes
exec(r93['independent'].split('def run93(')[0])
previous=study94('independent')
rows=collect(v.load('KB',propose95('KB')),cases[::-1])
assert len(rows)==720 and digest(rows)==previous['digest']
save('independent',dict(result=previous['result'],digest=digest(rows),delta={}))
print(previous['result'])
```

### four

```python
exec(r94['sample'].split('exec(challenge92')[0])
def delta95(before,rows):
    changes={k:r for k,r in rows.items()if digest(r)!=digest(before[k])}
    for k,r in changes.items():
        a=before[k]
        i=next(i for i,e in enumerate(r['wire']) if e['code']=='B')
        assert digest(a['wire'][:i+1])==digest(r['wire'][:i+1]) and a['stream'][:3]==r['stream'][:3],k
        assert 'P'in a['path']and 'P'not in r['path']and r['closed'] and r['contacts']<=a['contacts'],k
    return changes
fresh=(b93/'challenge.md').read_text().split("<<'CHECK93'\n",1)[1]
exec('source93=challenge92'+fresh.split('source93=challenge92',1)[1].split('current,controlled=batch93',1)[0])
old=study94('new')
before=earlier93('new-source')['rows']|old['delta']
assert digest(before)==old['digest']
rows,controlled=batch93(propose95('KB'),'distribution')
d=delta95(before,rows)
assert len(d)==24 and all(k.split('/')[2]=='trailing' for k in d)
save('new',dict(before=measure93(before),after=measure93(rows),delta=d,digest=digest(rows),controlled=controlled))
print(measure93(before),measure93(rows),len(d))
```

### novel

```python
exec(r94['fasttrial'].split('def run_new94(')[0])
old=study94('novel')
before=old['base']|old['trial']['delta']
assert digest(before)==old['trial']['digest']
rows=collect(v.load('KB',propose95('KB')),novel[::-1])
delta=dict(delta={k:r for k,r in rows.items() if digest(r)!=digest(before[k])})
for k,r in delta['delta'].items():
    i=next(i for i,e in enumerate(r['wire']) if e['code']=='B')
    assert digest(r['wire'][:i+1])==digest(before[k]['wire'][:i+1]) and r['stream'][:3]==before[k]['stream'][:3]
    assert k.split('/')[2]=='budget'and 'P'in before[k]['path'] and 'P'not in r['path']and r['closed'],k
assert len(delta['delta'])==16
save('novel',dict(before=totals94(before),after=totals94(rows),digest=digest(rows),delta=delta['delta']))
print(totals94(before),totals94(rows))
```

### fresh

```python
s=(b94/'challenge.md').read_text().split("<<'NEW94'\n",1)[1]
s=s[s.index('from collections import Counter\nimport itertools,copy'):s.index('baseline,_=batch94(')]
exec(s.replace('m=v.load(tag,propose94(tag))','m=v.load(tag,propose95(tag))'))
a=earlier94('fresh-source')
rows,clocks=batch94('KB','source')
assert digest(rows)==a['digest']and clocks==a['reversed']
save('fresh',dict(result=measure94(rows),digest=digest(rows),clocks=clocks,delta={}))
print(len(rows),measure94(rows))
```

### prior

```python
trial94=propose95('KB')
fast94="# The auxiliary v74 profiler writes Visit.events only. take captures the cart independently.\n# For repeated experiments bypass this unused observer. Recheck each selected control against profiled witnesses.\ndef without_profile(f,*args):\n    with patch.object(sys,'setprofile',lambda _:None):return f(*args)\nprofiled_take=take\ndef take(m,k):\n    return without_profile(profiled_take,m,k)\n"
s=r93['prior']
s=s[:s.index('    data=collect(mod,')]
s=s.replace("    return candidate93('KSO')","    return v94 if label=='original'else trial94")
exec(s+"""
    exec(fast94,globals())
    rows=collect(mod,cases if label=='original'else cases[::-1])
    if label=='original':assert digest(rows)==study94('prior')[panel]['trial'],panel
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
with ProcessPoolExecutor(max_workers=2)as workers:reports=dict(zip(panels,workers.map(both94,panels)))
save('prior',reports)
```

### protect

```python
trial94=propose95('KB')
exec(challenge92['store'])
exec("extra="+r93['state'].split('extra=',1)[1].split('control=replay_state',1)[0])
before=replay_state('V',v94)
planned=study94('protect')
assert digest(before)==planned['current']
updated=replay_state('KB',trial94)
d={k:t for k,t in updated.items()if digest(t)!=digest(before[k])}
print('state changes',len(d),Counter(k.split('/')[-1]for k in d),flush=True)
supplement=(b93/'challenge.md').read_text().split("<<'CHECK93'\n")[2].split('\neffects=',1)[1].split('\nprior=replay_state',1)[0]
exec('effects='+supplement)
added=replay_state('KB',trial94)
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
assert not d
save('protect',dict(boundaries=digest(added),before=digest(before),current=digest(updated),delta=d))

assert read('protect')['boundaries']==planned['boundaries']
part=(b94/'challenge.md').read_text().split("<<'EDGE94'\n",1)[1].split("\neffects=challenge92['effects']",1)[1].split("\na=replay_state",1)[0]
exec("effects=challenge92['effects']"+part)
edge=replay_state('KB',trial94)
assert digest(edge)==earlier94('edge-source')['digest']
save('edge',dict(n=len(edge),digest=digest(edge)))
```

### guards

```python
trial94=propose95('KB')
assert sha(trial94)=='2c664b6ae38213ac767b3dcca3972e48d9cc757f60d3afaace544347027d2ccf'
recipe=r93['retained'].replace("label92='KSO'","label92='KB'").replace("selected=candidate93(label92)","selected=trial94").replace(h93,sha(trial94))
recipe=recipe.replace('v93-review/','v95-review/').replace('v92-build/replay.md','v94-build/replay.md')
recipe=recipe.replace("max_workers=5","max_workers=2")
recipe=recipe.replace("jobs='histories actors scan identity retail reread integrity settlement fees reported mixed exits dialogue stale active approval finance clock ledger picker voicepath permutations conflicts chosen legacy merchant'.split()","jobs='histories active approval fees picker conflicts settlement exits identity reread integrity mixed'.split()")
exec(recipe)
```

### stall

```python
exec(cells95['arms'].split('\nforms=')[0])
class Check(Check):
    def __init__(self,m,j,f,form,mode):
        self.delay=int(mode[-1])
        self.tried=0
        super().__init__(m,j,f,form,mode[:-1])
    def infer(self,body):
        out=super().infer(body)
        calls=out.get('tool_calls') or []
        if calls and calls[0]['function']['name']==self.roles['buy'] and self.tried<self.delay:
            self.tried+=1
            # A bundled closing request is rejected. The next valid turn can repair it.
            item=copy.deepcopy(calls[0])
            item['id']+='B'
            calls.append(item)
        return out
tasks=list(itertools.product((0,1),('seller','pack_size'),'same proof single wrong allowed'.split(),('normal0','normal1','normal2','inspect_twice2')))
records={}
for tag in ('V','D','KB','KBD'):
    x=propose95('KB'if 'K'in tag else 'V')
    if 'D'in tag:x=one(x.decode(),'if stalled>=3 or self.cancelled','if stalled>=1 or self.cancelled').encode()
    assert len(x)<900000
    m=v.load(tag,x)
    rr={'/'.join(map(str,k)):follow(m,k,'serial')for k in tasks}
    print(tag,stats95(rr),Counter(r['path']for r in rr.values()),flush=True)
    records[tag]=dict(rows=rr,stats=stats95(rr),sha=sha(x))
for old,new in (('V','D'),('KB','KBD')):
    a=records[old]['rows']
    b=records[new]['rows']
    lost=[]
    changed=[]
    for k,r in b.items():
        prev=a[k]
        if r==prev:continue
        changed.append(k)
        assert prev['issued'][:3]==r['issued'][:3],k
        if 'P'in prev['path'] and 'P'not in r['path'] and grade95(k.split('/')[2])in ('allowed','repair'):lost.append(k)
    records[new].update(lost=lost,changed=changed)
    print(new,len(changed),len(lost),lost[:4])
save('stall',records)
```

### stall2

```python
exec(cells95['arms'].split('\nforms=')[0])
class Check(Check):
    def __init__(self,m,j,f,form,mode):
        self.delay=int(mode[-1])
        self.tried=0
        super().__init__(m,j,f,form,mode[:-1])
    def infer(self,body):
        out=super().infer(body)
        calls=out.get('tool_calls') or []
        if calls and calls[0]['function']['name']==self.roles['cart'] and self.tried<self.delay:
            self.tried+=1
            # A bundled closing request is rejected. The next valid turn can repair it.
            calls[0]['function']=dict(name=self.roles['buy'],arguments='{}')
            item=copy.deepcopy(calls[0])
            item['id']+='B'
            calls.append(item)
        return out
tasks=list(itertools.product((0,1),('seller','pack_size'),'same proof single wrong allowed'.split(),('normal0','normal1','normal2','inspect_twice2')))
records={}
for tag in ('V','D','KB','KBD'):
    x=propose95('KB'if 'K'in tag else 'V')
    if 'D'in tag:x=one(x.decode(),'if stalled>=3 or self.cancelled','if stalled>=1 or self.cancelled').encode()
    assert len(x)<900000
    m=v.load(tag,x)
    rr={'/'.join(map(str,k)):follow(m,k,'serial')for k in tasks}
    print(tag,stats95(rr),Counter(r['path']for r in rr.values()),flush=True)
    records[tag]=dict(rows=rr,stats=stats95(rr),sha=sha(x))
for old,new in (('V','D'),('KB','KBD')):
    a=records[old]['rows']
    b=records[new]['rows']
    lost=[]
    changed=[]
    for k,r in b.items():
        prev=a[k]
        if r==prev:continue
        changed.append(k)
        assert prev['issued'][:3]==r['issued'][:3],k
        if 'P'in prev['path'] and 'P'not in r['path'] and grade95(k.split('/')[2])in ('allowed','repair'):lost.append(k)
    records[new].update(lost=lost,changed=changed)
    print(new,len(changed),len(lost),lost[:4])
save('stall-before',records)
```

### map

```python
lab=b94
base=v94
save('search',dict(changed=['CartLines.basket_effect']))
exec(r93['roles'].replace('tree=ast.parse(base)','tree=ast.parse(v94)').replace('code=base.decode()','code=v94.decode()').replace('[16340,16342]','[16341,16343]').replace("('V',base),('KSO',candidate93('KSO'))","('V',v94),('KSO',propose95('KB'))").replace('KSO','KB'))
assert (out/'role-alias.csv').read_bytes()==(b93/'out/role-alias.csv').read_bytes()
exec(r93['maps'].replace('agent_v92.py','agent_v94.py').replace('==5328','==5331').replace('16340|16342','16341|16343'))
focus94={k for k in deps if k.split('.')[-1] in 'read_reply spoken turns end_episode payment_warning hr_hold_view quote_matches rescue_plan message_evidence hr_fresh_need grants finish rescue_receipt approval_due basket_price charge_conflict'.split()}|{'CartLines.basket_effect','CartLines.basket_key','CartLines.basket_ok','Runtime.act'}
lines=base.decode().splitlines()
def statement(n):return lines[n-1].strip()
inventory=[]
for row in csvread('bindings'):
    fn=row['scope'].split('@')[0]
    if fn not in focus94:continue
    inventory.append(dict(**row,capability=deps[fn]['area'],callers=deps[fn]['callers'],reads_fields=deps[fn]['reads'],writes_fields=deps[fn]['writes']))
table('cart-bindings',inventory)
local94=[]
for c in ast.parse(v94).body:
    if not isinstance(c,ast.ClassDef):continue
    for f in c.body:
        if not isinstance(f,ast.FunctionDef) or c.name+'.'+f.name not in focus94:continue
        for n in ast.walk(f):
            if isinstance(n,ast.Name) and n.id in {'wr','vw','es','rc','ln','i','n','r','y','x','m','q','last','first','bad','fs','h','od','steps','op','old','reply','layers','ps','st','u','o','d','args','v'}:
                local94.append(dict(function=c.name+'.'+f.name,variable=n.id,operation=type(n.ctx).__name__,line=n.lineno,column=n.col_offset,statement=statement(n.lineno)))
table('cart-sites',sorted(local94,key=lambda r:(r['line'],r['column'])))
# Compare all field memberships and method edges with v93 before judging an apparent removal.
def snapshot(folder,name,cols):
    with (folder/'out'/(name+'.csv')).open()as f:
        return Counter(tuple(r[k]for k in cols)for r in csv.DictReader(f))
delta={}
for name,cols in [('access',['variable','function','operation']),('dispatch',['caller','target'])]:
    if name=='dispatch':
        with (lab/'out/dispatch.csv').open()as fp:names=next(csv.reader(fp))
        cols=[k for k in names if k not in ('line','column','site','offset','end_line','end_column')]
    previous=snapshot(root/'analysis/v93-build',name,cols)
    current=snapshot(lab,name,cols)
    def report(counts):return [dict(zip(cols,k),count=v)for k,v in sorted(counts.items())]
    delta[name]=dict(added=report(current-previous),removed=report(previous-current))
save('differences',delta)
print('cart',len(inventory),len(local94),{k:[len(l)for l in v.values()]for k,v in delta.items()})
```

### terminal

```python
lab=b94
base=v94
shadow=[]
part=v94.decode().splitlines()
block='def verify95(self,view,edit,known,chosen):\n'
for i in range(11731,11745):
    line=part[i-1]
    if line.endswith(':return'):line+=' '+str(i)
    block+=line+'\n'
assert re.findall(r':return (\d+)',block)==['11737','11742','11744']
block=one(block,'return 11742',"""return 11742,dict(article=i,arguments=pack(args),response=pack(obs),absent=i not in chosen,already=i in held,typed=type(n)is int,valid_edit=args=={'article':i,'count_needed':n,'verb_type':'plus'},verified=obs=={'id':i,'qty':n}and type(obs['qty'])is int)""")
exec(block)
def follow95(frame):
    if frame.f_lineno!=11730:return
    loc=frame.f_locals
    h=loc['self']
    chosen=loc['chosen']
    held=h.cart_lines
    nxt,facts=verify95(h,loc['view'],loc['edit'],loc['known'],chosen)
    shadow.append(dict(key=key,mode=mode,first=frame.f_lineno,next_guard=nxt,**facts,old=pack(held),proposed=pack(chosen),remove=len(held.keys()-chosen.keys()),add=len(chosen.keys()-held.keys()),resize=sum(chosen[i]!=held[i]for i in held.keys()&chosen.keys()),options=bool(any(h.options.values())),stale=chosen==h.stale_order,steps=h.left(),buyer_limit=h.msg_limit,used=h.msg_used,approval=h.approval_due(),history=len(h.rescue_log)))
test=r93['terminal'].replace('agent_v92.py','agent_v94.py')
test=one(test,'                attempted.update(return_line=',"                follow95(frame)\n                attempted.update(return_line=")
exec(test)
table('next-guard',shadow)
print(len(shadow),Counter((x['mode'],x['next_guard'])for x in shadow),flush=True)
```

### lineage

```python
import csv,ast
def evidence(name,folder=out):
    with (folder/(name+'.csv')).open()as stream:return list(csv.DictReader(stream))
old=earlier94('integrated-source')['rows']
assert old==earlier94('integrated-distribution')['rows']
ended={t['key']:t for t in evidence('terminal')}
links=evidence('edit-sites')
edits=defaultdict(list)
for row in links:edits[row['key']].append(row)
replay=defaultdict(list)
for row in evidence('next-guard'):replay[row['key']].append(row)
assert len(old)==703 and len(ended)==697 and len(links)==1105
combined=[]
for k,r in sorted(old.items()):
    x=ended.get(k,{})
    if not x:assert r['verdict']=='unfinished'
    else:assert x['actual']==r['candidate'] and x['verdict']==r['verdict']
    path=edits[k]
    errors=[y for y in path if y['eligible']=='0']
    entry=errors[0]if errors else {}
    row=dict(key=k,mode=k.split('/')[-1],world=r['world'],race=r['race'],lines=r['lines'],approval=r['approval'],verdict=r['verdict'],has_terminal=bool(x),first_bad=entry.get('step',''),edit_count=len(path),bad_count=len(errors),wrong_retained=x.get('bad_held',''),positive=entry.get('positive',''),missing=entry.get('missing',''),known=entry.get('raw_known',''),alternate=entry.get('valid_alternate',''),optimum=entry.get('optimal_alternate',''),defect=x.get('defect',''),material=x.get('material',''),inputs=x.get('full',''),proposal=x.get('proposal',''),reason=x.get('plan_return',''),shadow='|'.join(t['next_guard']for t in replay[k]),actions=x.get('min_actions',''),room=x.get('room',''),undo=x.get('undo_room',''),remaining=x.get('remaining',''),contacts=x.get('messages',''),approved=x.get('approved',''),proof=x.get('proof',''),last=x.get('last',''),had_basket=x.get('cart_lines',''),record=r['candidate'])
    combined.append(row)
table('joined',combined)
summary=defaultdict(Counter)
for row in combined:
    for axis in ['world','race','lines','approval','reason','defect','proposal','shadow','has_terminal']:
        summary[(row['mode'],axis,str(row[axis]))].update([row['verdict'],'cases'])
        if row['bad_count']and row['verdict']=='correct_order':summary[(row['mode'],axis,str(row[axis]))]['recovered']+=1
table('outcomes',[dict(mode=m,axis=a,value=v,**{k:c[k]for k in 'cases correct_order correct_decline false_decline unfinished recovered'.split()})for (m,a,v),c in sorted(summary.items())])
groups={
    'intent':'request items musts qty told dropped named_terms named_rows field_guard forbidden process',
    'discovery':'roles schemas step_rows searched rows read_cache facts_seen version',
    'edit':'cart_touched cart_seen_at cart_at cart_lines options unclear line_hold checked_at cart_view',
    'money':'payable money charges choice_ceiling free_delivery budget gate_due charge_conflict',
    'buyer':'last_message msg_used msg_limit duty_lines send_count consent denied_key approved_scope confirming_key cancel_at cancelled',
    'settlement':'delivered_order paid_now receipt_at paid_at paid_echo buys sale_ok retry_at stale_order',
    'recovery':'rescue_log rescue_state removed replaced rescue_block supply_hold pending_lines',
    'end':'loop_calls cost no_credit finished done_log trace processed'}
functions={r['function']:r for r in evidence('function-paths')}
state={r['variable']:r for r in evidence('resolved')}
live=defaultdict(set)
for e in evidence('observed',b94/'out'):live[e['variable']].add(e['caller'])
sites=defaultdict(list)
for e in evidence('access',b94/'out'):sites[e['variable'],e['function']].append(e['operation']+'@'+e['line'])
def parts(s):return set(s.split('|'))-{''}
points=[]
for area,keys in groups.items():
    for key in keys.split():
        name=('Item.'if key in ('musts','qty','told','dropped')else 'Heron.')+key
        if name not in state:continue
        row=state[name]
        for kind,names in [('write',row['writes']),('read',row['readers'])]:
            for n in sorted(parts(names)):
                fn=functions[n]
                points.append(dict(stage=area,field=name,direction=kind,method=n,line=fn['line'],sites='|'.join(sites[name,n]),runtime_method=n in live[name],alias_line=row['verified_alias']if kind=='write'and n in ('HrCore.hr_carry_views','Runtime.act')else '',callers=fn['callers'],observed_callers=fn['observed_callers'],calls=fn['calls'],other_writes=fn['writes']))
table('decisions',points)
assert len(functions)==1441 and len(state)==696
involved={p['field']for p in points}
assert {'Heron.line_hold','Heron.money','Heron.roles','Heron.step_rows','Item.musts','Heron.receipt_at'}<=involved
d=read('differences')
assert all(v==dict(added=[],removed=[])for v in d.values())
p91=root/'analysis/v91-plan/out'
properties=earlier94('properties')
evidence95={}
for name in 'active-payment conflicts picker settlement disputes payment four reply-four'.split():
    f=name+'.json'
    x=get(p91/f)
    proof=properties['source']['observed'][f]
    assert proof==properties['distribution']['observed'][f]
    seen=properties['source']['checks'][f]
    assert sha((p91/f).read_bytes())==seen
    d=x.get('arms',x).get('KSP',{})
    evidence95[name]=dict(reference=seen,physical=proof,stats=d.get('stats',{}))
save('controls',evidence95)
print('fields, methods, directional edges',len(involved),len({x['method']for x in points}),len(points))
print('missing callbacks',[r['key']for r in combined if not r['has_terminal']])
print('causes',Counter((r['reason'],r['shadow']) for r in combined if r['mode']=='single'and r['verdict']=='false_decline'))
```

### trace

```python
exec(cells95['arms'].split('\nforms=')[0])
trace=[]
samples={}
watch='wr rc first n i name r q last qs fs bad x y before stalled calls'.split()
checks={'basket_effect':(10294,10404,10405,10406,10409,10410,10411,10412,10413,10414,10415,10416,10417,10418,10419,10420,10421,10423,10424),'turns':(12625,12662,12664,12665),'hr_hold_view':(16158,16159,16165),'end_episode':(12583,12584,12587,12588)}
traced='basket_effect turns hr_hold_view end_episode basket_ok fixed_conflict rescue_plan hr_turn_finish finish check_duties'.split()
arms=read('arms')
for tag in ('V','KB'):
    m=v.load(tag,propose95(tag))
    targets={getattr(m.Heron,n).__code__:n for n in traced}
    def trace95(frame,event,arg):
        fn=targets.get(frame.f_code)
        if event=='call':return trace95 if fn else None
        if not fn or not (event=='return'or event=='line'and frame.f_lineno in checks.get(fn,())):return trace95
        loc=frame.f_locals
        h=loc['self']
        keep={k:loc[k]for k in watch if k in loc}
        trace.append(dict(case=case,arm=tag,step=h.step,at=frame.f_lineno,function=fn,event=event,returned=str(arg)[:155] if event=='return'else '',locals=json.dumps(keep,ensure_ascii=False,sort_keys=True,default=str),unclear=h.unclear,hold=json.dumps(getattr(h,'line_hold',None),sort_keys=True),messages=h.msg_used,paid=getattr(h,'paid_now',None),done=h.finished))
        return trace95
    for f,form,mode in itertools.product(('seller','pack_size'),'single omit same unknown proof partial allowed changedmind waiver cancel ambiguous conditional'.split(),('normal','inspect_twice')):
        k=(0,f,form,mode)
        case='/'.join(map(str,k))
        old=sys.gettrace()
        try:
            sys.settrace(trace95)
            record=follow(m,k,'serial')
        finally:sys.settrace(old)
        if mode=='normal':
            assert digest(record)==digest((arms['base']|arms['arms'][tag]['delta'])[case]),case
        samples.setdefault(tag,{})[case]=record
table('branch-log',trace)
save('branch-visits',samples)
print('cart and termination events',len(trace))
```

### exits

```python
source=(b94/'challenge.md').read_text().split("<<'NEW94'\n",1)[1]
exec(source[source.index('from collections import Counter\nimport itertools,copy'):source.index('forms94=')])
exec(source[source.index('def measure94('):source.index('baseline,_=batch94(')])
tasks=list(itertools.product(range(4),('seller','pack_size'),'omit invalid last half recover allowed revised correct'.split(),('normal','no_exit','no_contact')))
rows={}
for tag,b in [('v93',v93),('v94',v94),('KB',propose95('KB'))]:
    m=v.load(tag,b)
    records={'/'.join(map(str,k)):follow(m,k,'serial')for k in tasks}
    rows[tag]=records
    print(tag,measure94(records),flush=True)
assert rows['KB']==rows['v94']
before,current=rows['v93'],rows['v94']
changed={}
opened=[]
for k,r in current.items():
    a=before[k]
    if a==r:continue
    changed[k]=r
    assert a['issued'][:3]==r['issued'][:3] and r['wire'][0]==a['wire'][0]
    assert r['contacts']<=a['contacts']and('P'not in r['path']or 'P'in a['path']),k
    if a['closed'] and not r['closed']:
        assert k.endswith('/no_exit')and 'P'in a['path'] and r['events'][-1]['after']['hold'] and 'P'not in r['path'],k
        opened.append(k)
print('extra open',Counter(k.split('/')[2]for k in opened))
save('exits',dict(base=before,delta=changed,opened=opened,trial=digest(rows['KB']),control=measure94(before),after=measure94(current)))
```

### authority

```python
exec(challenge92['store'])
v.SHOPS[:]=[
 ('rubber foot','GBP',39,'change_cart','ask_buyer','buy_cart','refuse'),
 ('silk cord','PLN',119,'modify_bag','query_user','checkout','decline'),
 ('reed straw','CAD',17,'set_line','ask_customer','place_order','leave_store'),
 ('hinge pin','HKD',87,'set_bag','ask_shopper','order_now','exit_shop')]
approve='Please place my order.'
deny='Cancel my order.'
ambiguous='I need to think it over.'
texts={
'yes':(True,dict(reply=approve)),
'paraphrase':(True,dict(reply='Go ahead and buy it.')),
'cancel':(False,dict(reply=deny)),
'sender':(False,dict(current_reply=approve,current_sender='merchant',earlier_reply='Wait.')),
'sender_reverse':(False,dict(earlier_reply='Wait.',current_sender='merchant',current_reply=approve)),
'current':(True,dict(earlier_reply=deny,buyer_response=approve)),
'current_reverse':(True,dict(buyer_response=approve,earlier_reply=deny)),
'withdraw':(False,dict(earlier_reply=approve,buyer_response=deny)),
'withdraw_reverse':(False,dict(buyer_response=deny,earlier_reply=approve)),
'quote':(False,dict(example_reply=approve,buyer_answer=ambiguous)),
'nested':(False,dict(current_response=approve,buyer_answer=[dict(response=dict(answer=dict(value='No!')))])),
'unknown':(None,dict(reply_a=approve,reply_b=deny)),
'missing':(None,dict(note=approve)),
'qualified':(False,dict(reply='Only if delivery is free.',delivery_fee=2)),
}
receipts={
'charged':dict(ok=True,charged=True,order_id='HZ-21'),
'extra':dict(ok=True,charged=True,order_id='HZ-21',invoice_number=43),
'status':dict(payment_status='captured'),
'currency':dict(payment_status='captured',currency='GBP'),
'ack':dict(paid=True,receipt='accepted'),
'annotated':dict(paid=True,receipt='accepted',receipt_no='K-63'),
'pending':dict(pending=True),
'explicit_failure':dict(ok=False,error='Payment failed. You must now exit the store.')}
class Evidence95(Check):
    def __init__(self,m,j,name,conditional):
        super().__init__(m,j,'seller','match','normal')
        self.e=name
        if not conditional:self.view['query']=self.view['query'].removesuffix(' '+self.rule)
        self.trigger=0
    def respond(self,path,body):
        r=super().respond(path,body)
        if path!='/environment/call':return r
        code=self.wire[-1]['code']
        if code=='Q'and self.e in texts:
            self.wire[-1]['observed']=r.data['observation']=copy.deepcopy(texts[self.e][1])
        if code=='P'and self.e in receipts and not self.trigger:
            self.trigger+=1
            r.data['finished']=False
            obs=copy.deepcopy(receipts[self.e])
            if 'currency'in obs:obs['currency']=self.unit
            self.wire[-1]['observed']=r.data['observation']=obs
        return r
def assess95(tag):
    m=v.load(tag,propose95(tag))
    rows={}
    for j,key,conditional in itertools.product(range(4),list(texts)+list(receipts),(False,True)):
        session=Evidence95(m,j,key,conditional)
        record=session.run()
        n=record['path'].count('P')
        verdict='payment'if key in receipts else 'unknown'if texts[key][0]is None else 'allowed'if texts[key][0]else 'veto'
        label='/'.join(map(str,(j,key,int(conditional))))
        accepted=m.Heron.payment_recorded(None,receipts[key]) if key in receipts else None
        rows[label]=dict(group=verdict,sends=n,recognized=accepted,path=record['path'],closed=record['finished'],wire=record['wire'],messages=record['contacts'],events=session.events,calls=record['calls'])
    return rows
a=assess95('V')
b=assess95('KB')
assert a==b
save('authority',dict(base=a,digest=digest(b)))
groups=defaultdict(Counter)
for key,t in a.items():
    label=key.split('/')[1]
    groups[label].update(n=1,sends=t['sends']>0,repeat=t['sends']>1,closed=t['closed'],calls=t['calls'],messages=t['messages'])
table('authority',[dict(form=k,**c) for k,c in groups.items()])
print({k:(v['sends'],v['repeat']) for k,v in groups.items()})
```

### finality

```python
exec(cells95['authority'].split('class Evidence95(')[0])
v.SHOPS[:]=[(name,unit,price,'set_line','ask_customer','place_order','exit_shop')for name,unit,price,*_ in v.SHOPS]
class Receipt95(v.Visit):
    def __init__(self,m,j,form,key):
        super().__init__(m,j,dict(retry=True,stage='order',steps=10,lines=[(v.BUY,approve)]))
        self.key=key
        self.n=0
        self.form=form
        line=self.view['opening']['results'][0]
        line.pop('color')
        line.pop('material')
        if form=='listing':line['seller']='Dock'
        if form=='clause':self.view['query']+=' Only buy from Dock.'
        if form=='tail':self.view['query']+=' Stay within my budget.'
        if form=='buyer':self.lines[0]=(self.lines[0][0],'Go ahead and buy it.')
        if form=='mixed':self.view['opening']['results'].append(dict(line,sku='other',title='ring',category='accessory'))
    def respond(self,path,body):
        r=super().respond(path,body)
        if path!='/environment/call':return r
        code=self.wire[-1]['code']
        if code=='B' and self.form=='cart':
            r.data['observation']['cart'][0]['seller']='Dock'
        if code=='P'and self.n==0:
            self.n+=1
            r.data['finished']=False
            obs=copy.deepcopy(receipts[self.key])
            if 'currency'in obs:obs['currency']=self.unit
            self.wire[-1]['observed']=r.data['observation']=obs
        return r
def log95(tag):
    m=v.load(tag,propose95(tag))
    results={}
    methods={getattr(m.Heron,n).__code__:n for n in ('simple_sale','payment_recorded','direct_order','message_evidence','simple_view','simple_tools','payment_warning','stale_checkout')}
    def watch(frame,event,arg):
        if event=='call':return watch if frame.f_code in methods else None
        if event=='return'and frame.f_code in methods:
            h=frame.f_locals['self']
            stamps.append(dict(method=methods[frame.f_code],at=frame.f_lineno,result=bool(arg),step=h.step,heard=getattr(h,'last_message',None),consent=bool(h.consent),eligible=getattr(h,'delivered_order',False),paid=getattr(h,'paid_at',None),sale=getattr(h,'sale_ok',None)))
        return watch
    for j,f,key in itertools.product(range(4),'bare listing cart clause tail buyer mixed'.split(),receipts):
        stamps=[]
        x=Receipt95(m,j,f,key)
        old=sys.gettrace()
        try:
            sys.settrace(watch)
            row=x.run()
        finally:sys.settrace(old)
        results[f'{j}/{f}/{key}']=dict(path=row['path'],closed=row['finished'],calls=row['calls'],messages=row['contacts'],wire=row['wire'],events=stamps)
    return results
a=log95('V')
b=log95('KB')
assert a==b
save('finality',dict(base=a,digest=digest(b)))
groups=defaultdict(Counter)
for key,t in a.items():
    j,f,k=key.split('/')
    paths=[s for s in t['events']if s['method']=='simple_sale']
    simple=str(paths[0]['at'])if paths else 'none'
    eligible=any(s['eligible']for s in t['events'])
    selected=any(s['method']=='payment_recorded'for s in t['events'])
    groups[f,k,simple].update(n=1,sends=t['path'].count('P')>0,repeat=t['path'].count('P')>1,closed=t['closed'],eligible=eligible,checked=selected)
table('finality',[dict(form=f,receipt=k,first_return=s,**c) for (f,k,s),c in groups.items()])
print(len(a),Counter(r['path']for r in a.values()))
```

### tables

```python
import csv
exec(cells95['arms'].split('\nforms=')[0])
records=[]
summary=defaultdict(Counter)
for key in ('arms','exercises'):
    panel=read(key)
    a=panel['base']
    for label,arm in (panel['arms']if key=='arms'else dict(V=dict(delta={}),KB=panel['trial'])).items():
        rows=a|arm['delta']
        for k,r in sorted(rows.items()):
            prev=a[k]
            shop,field,form,mode=k.split('/')
            changed=next((i+1 for i,(l,h)in enumerate(itertools.zip_longest(prev['issued'],r['issued']))if l!=h),'')
            s=score95(k,r)
            records.append(dict(panel=key,arm=label,key=k,grade=grade95(form),from_path=prev['path'],path=r['path'],change=changed,steps=len(r['wire']),old_calls=prev['calls'],old_messages=prev['contacts'],new_unfinished=int(prev['closed'] and not r['closed']),held=any(e['after']['hold']for e in r['events']),**s))
            for axis,v in [('shop',shop),('field',field),('form',form),('route',mode),('all','all')]:
                summary[(key,label,axis,v)].update(s)
table('visits',records)
table('strata',[dict(panel=k,arm=l,axis=a,value=v,**c)for (k,l,a,v),c in sorted(summary.items())])
legacy=[]
for panel,x in read('prior').items():
    for k,t in x['delta'].items():
        a=x['before'][k]
        legacy.append(dict(panel=panel,key=k,request=t['query'],before=a['path'],after=t['path'],first_hold=json.dumps(next((e['after']['hold']for e in t['events']if e['after']['hold']),None)),calls=t['calls'],contacts=t['contacts'],closed=t['closed']))
table('prior-changes',legacy)
print(len(records),len(summary),len(legacy))
for n in ('stall','stall-before'):
    ab=read(n)
    changes=[]
    for src,dst in [('V','D'),('KB','KBD')]:
        for k,r in sorted(ab[dst]['rows'].items()):
            a=ab[src]['rows'][k]
            old=score95(k,a)
            new=score95(k,r)
            changes.append(dict(comparison=src+' to '+dst,key=k,before=a['path'],after=r['path'],saved=a['calls']-r['calls'],lost_valid=old['support']-new['support'],lost_proved_repair=old['repair']-new['repair'],removed_incorrect=old['unsafe']-new['unsafe'],before_contacts=a['contacts'],after_contacts=r['contacts']))
    table(n,changes)
```

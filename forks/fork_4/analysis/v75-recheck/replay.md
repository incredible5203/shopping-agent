# Reproduce the v74 review check and v75 decision

December 21, 2026 · [Findings](README.md) · [Decision](../../update-plan-agent-v75-2026-12-21.md) · [Evidence hashes](out/verified.json)

Use the private ORO Git root, Bash, isolated Python 3.12 with assertions, local repository dependencies and the recorded Git objects. All merchant and inference replies are local. Never install a diagnostic in the working or distribution path.

## Recheck the independent evidence

The original review scripts default to comparison. The following commands also verify the earlier build and plan against their local manifests.

```bash
set -euo pipefail
R=forks/fork_4/analysis/v74-independent-review
for k in reference review history;do python3 -IB "$R/$k.py";done
python3 -IB - <<'SAVED'
from pathlib import Path
import subprocess, re,json
f=Path('forks/fork_4')
for path,tag in [(f/'analysis/v74-build/replay.md','VERIFYBUILD74'),(f/'analysis/v75-plan/replay.md','VERIFY75')]:
    text=path.read_text()
    prog=[m for m in re.findall(r"^`{3}bash\n(.*?)\n`{3}",text,re.M|re.S) if " <<'"+tag+"'" in m]
    assert len(prog)==1
    subprocess.run(['bash','-euo','pipefail','-c',prog[0]],check=True)
SAVED
```

## Verify this record

This reads the committed files, rebuilds the trial strings in memory and checks recorded counts and hashes. The manifest is created once by the author. Leave RECORD_RECHECK unset for a read-only check.

```bash
python3 -IB - <<'VERIFY_REVIEW'
from pathlib import Path
from collections import Counter
import hashlib,sys,json,subprocess,re,ast,os
f=Path('forks/fork_4')
dest=f/'analysis/v75-recheck'
d=dest/'out'
def get(k):return json.loads((d/(k+'.json')).read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def archived(c,k):return subprocess.check_output(['git','show',c+':'+str(f/k)])
frozen='00ac445894d4746786df6d192f2fa6f17cac9e06'
prior='61b7a12984d051fccdb87dce70f38076c972dc8c'
review='d6e255e7dcdeb1d71ebe777ea9c2bcf46a41dd48'
version=archived(frozen,'agent_v74.py')
assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
assert len(version)==899871 and sha(version)=='7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9'
for p in ('agent_v74.py','agent.py','dist/agent.py'):assert archived(frozen,p)==version
assert (f/'agent_v74.py').read_bytes()==version
assert archived(prior,'analysis/v75-plan/replay.md')==(f/'analysis/v75-plan/replay.md').read_bytes()
docs=(dest/'replay.md').read_bytes()
source=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",docs.decode(),re.M|re.S))
for name,body in source.items():compile(body,name,'exec')
scope={}
exec(source['common'].replace('out.mkdir(parents=True,exist_ok=True)',''),scope)
variants=get('variants')
assert len(variants)==22
for name,item in variants.items():
    data=scope['trial'](name)
    assert item==dict(bytes=len(data),sha256=sha(data))
    assert ast.parse(data)
assert variants['AH']==json.loads(archived(prior,'analysis/v75-plan/out/variants.json'))['AH']
assert scope['v'].method_changes(version,scope['trial']('AH'))==['HrCore.deferred_offer']
assert scope['v'].method_changes(version,scope['trial']('AHR'))==['HrCore.deferred_offer']
exec(source['comparison'].split("for body in (finance,peers):")[0],scope)
fixture=json.loads(archived(review,'analysis/v74-independent-review/summary.json'))
assert fixture['evidence_sha256']=='4bd7edfe1aa70bcde6c5a0df462142af220b972030861e1682bee1865d2302fe'
panels=get('paired')|get('cross')
assert panels.keys()==variants.keys()
for name,score in [('V',129),('A',129),('H',132),('AH',132),('T',135),('AT',135),('HT',138),('AHT',138),('R',135),('AR',135),('HR',138),('AHR',138)]:
    rows=list(panels[name].values())
    assert sum(r['n']for r in rows)==219 and sum(r['correct']for r in rows)==score
    assert all(r['kept']==23 and r['contacts']==74 and not r['loss'] for r in rows)
    assert sum(r['calls']for r in rows)==(1917 if name in ('V','A','H','AH')else 1929)
    assert all(len(r['repeats'])==13 and r['open']==6 for r in rows)
for name,repeats,opens in [('V',39,18),('AH',39,18),('P',15,42),('N',33,24),('AHP',15,42),('AHN',33,24)]:
    rows=panels[name].values()
    assert sum(r['post']for r in rows)==63 and sum(len(r['repeats'])for r in rows)==repeats and sum(r['open']for r in rows)==opens
for name,expected in [('V',[78,84,162,0]),('AH',[78,84,162,0]),('P',[54,72,126,12]),('N',[66,78,144,6])]:
    row=get('fresh')['arms'][name]
    assert row['n']==180 and [row['unjustified'],row['fulfilled'],row['closed'],len(row['loss'])]==expected
    assert all(k.endswith('hidden')for k in row['loss'])
fresh=get('fresh')['control']
for j in range(3):
    for speaker in ('approve','confirm','color'):
        for a,b in [('nochange','hidden'),('deny_edit','deny_hidden')]:
            x,y=[fresh[f'{j}/{speaker}/{k}']for k in (a,b)]
            assert x[-1]==y[-1] and x[2]['net']!=0 and (speaker!='approve' or not y[2]['net'])
for suite,n,expect in [('terms',111,dict(V=(45,0),AH=(48,0),F=(81,9),T=(75,6),AHR=(75,0))),
    ('quotes',72,dict(V=(33,0),G=(27,12),U=(33,3),AH=(33,0))),
    ('decimal',54,dict(V=(27,0),AHR=(48,3))),('money',60,dict(V=(30,0),AH=(30,0),AHR=(48,6),ARM=(54,3),ARY=(48,6),ARE=(45,15)))]:
    for name,pair in expect.items():
        row=get(suite)['arms'][name]
        assert row['n']==n and (row.get('ok',row.get('right')),len(row['loss']))==pair
assert get('precision')['counts']=={'over':60,'within':60,'unknown':540}
assert get('mixed')['passes']==3 and all(len(r)==42 for r in get('mixed')['arms'].values())
hist=json.loads(archived(review,'analysis/v74-independent-review/history.json'))
cart=get('basket')
edits=get('dispatch')['rows']
assert len(edits)==76 and len(cart['rows'])==88
assert cart['stats']['first']==hist['replay']['first_write_digest']
assert set(edits)=={k for k,r in cart['rows'].items()if r['edits']}
for k,row in edits.items():
    assert not row['raw']['sent']and row['typed']['consistent'] and row['typed']['basket_ok']
    assert row['typed']['current']==cart['rows'][k]['plus']
    assert cart['rows'][k]['discard']['lines']=='line_count'
    assert all(x['verb_type']=='plus'for x in row['typed']['sent'])
typed=[r['typed']for r in edits.values()]
assert sum(len(r['sent'])for r in typed)==89
ok=[r for r in typed if r['current']['lines']=='correct_order']
assert len(ok)==73 and sum(r['current']['actual']=='correct_order'for r in ok)==50
assert Counter(r['contacts_left']for r in ok if r['approval'])=={1:21,0:2}
assert all(not cart['rows'][k]['known']for k,r in edits.items()if r['typed']['current']['lines']!='correct_order')
assert get('more75')['unchanged']['history']['verdicts']==hist['history']['individual']
for k in 'live75 renew75 terms75 speech75 hold75 transfer75 format75 edge75 recheck75 path75 joint75'.split():
    assert get(k)['sha256']==variants['AHR']['sha256'] and get(k)['same']==(k not in ('terms75','hold75'))
g=get('finance')
assert len(g['reports'])==129 and len(g['groups'])==16 and sum(r['n']for r in g['groups'].values())==2232
assert g['grammar']['n']==6912 and all(g['grammar']['facts'][k]==g['grammar']['facts']['V']for k in g['arms'])
scan=get('scan-AHR')
orig=get('origin-AHR')
assert scan['ok'] and scan['disposable'] and orig['static_checks_pass'] and orig['team']['unique_unexplained_matches']==0
assert scan['artifact_sha256']==orig['sha256']==variants['AHR']['sha256']
record=dict(freeze=frozen,earlier=prior,review=review,control=variants['V'],local_only=variants['AH'],rejected=variants['AHR'],
            gate='hold',recipe=sha(docs),evidence={p.name:sha(p.read_bytes()) for p in sorted(d.glob('*.json')) if p.name!='verified.json'})
if os.environ.get('RECORD_RECHECK')=='1':
    with (d/'verified.json').open('x')as file:json.dump(record,file,sort_keys=True,indent=2);file.write('\n')
assert get('verified')==record
print('Verified',len(record['evidence']),record['local_only'],record['gate'])
VERIFY_REVIEW
```

## Regenerate

Use a disposable checkout of this decision with working and distribution files at the v74 freeze. Start with an absent /tmp/oro-f4-v1/v75-recheck directory. The old v75-plan generator and input panels are read from commit 61b7a129. The two comparison commands below are generated from its pinned replay document and checked by hash. They require the same local peers and comparison dependencies, several GB of temporary storage and write access to scratch. A changed peer inventory can change the two inventory reports. Always inspect the new gate and peer count. Keep the saved snapshot for provenance.

Each program starts in its own interpreter. The cross panel reuses the full paired driver on four additional bodies. Dispatch starts from the same historical driver as basket. No recorded suffix supplies a response to a changed action. The 129 financial outputs are reduced to a common per-group digest after exact equality and pin checks.

```bash
set -euo pipefail
python3 -IB - <<'REPLAY'
from pathlib import Path
import sys,re,subprocess
d=Path('forks/fork_4/analysis/v75-recheck')
s=Path('/tmp/oro-f4-v1/v75-recheck')
assert not s.exists(),'use a checkout with a fresh scratch area'
parts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",(d/'replay.md').read_text(),re.M|re.S))
for name in 'variants paired cross fresh conditions decimal money precision quotes basket dispatch mix carry comparison finance'.split():
    print(name,flush=True)
    task=parts.get(name,'')
    if name=='cross':
        task=parts['paired'].replace('V AH T AT HT AHT F AHF P AHP N AHN G AHG U AHU A H','R AR HR AHR')
        task=re.sub(r'    full=tag in .*','    full=True',task).replace('export("paired",results)','export("cross",results)')
    if name=='dispatch':task=parts['basket'].split('report={}')[0]+task
    subprocess.run([sys.executable,'-IB','-'],input=(parts['common']+'\n'+task).encode(),check=True)
for path in sorted((d/'out').glob('*.json')):
    if path.name in ('verified.json','scan-AHR.json','origin-AHR.json'):continue
    assert path.read_bytes()==(s/'out'/path.name).read_bytes(),path
print('All deterministic reports match. Check peer identities and their gates separately.')
REPLAY
```

## Study programs

Only the pinned template definitions are loaded from earlier studies. The letters identify temporary variants described in the [analysis](README.md).

### common

```python
from pathlib import Path
import sys,hashlib,subprocess,re,json,ast
f=Path('forks/fork_4')
work=Path('/tmp/oro-f4-v1/v75-recheck')
out=work/'out'
out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str((f/'analysis/v74-independent-review').resolve()))
import review as v
review='d6e255e7dcdeb1d71ebe777ea9c2bcf46a41dd48'
for file in v.HERE.iterdir():
    if file.is_file():assert file.read_bytes()==v.committed(review,'analysis/v74-independent-review/'+file.name)
sources=v.sources()
md=v.committed(v.PLAN,'analysis/v75-plan/replay.md').decode()
scripts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",md,re.M|re.S))
env={}
exec(scripts['variants'].split('\nwork=Path(')[0],env)
one=env['one']
def trial(tag):
    body=env['build'](tag).decode()
    key="    if 'finished' in self.view:return False\n"
    if 'R'in tag:
        body=one(body,key,key.replace('self.view:',"self.view and (self.msg_limit!=1 or not reply.startswith('only if the total is ')):"))
    if 'T'in tag:
        body=one(body,key,key.replace('self.view:',"self.view and ('shipping'in reply or 'delivery'in reply):"))
    if 'F'in tag:
        body=one(body,key,'')
    if 'P'in tag or 'N'in tag:
        key="getattr(self,'delivered_order',False)"
        extra=" or 'finished'in self.view"
        if 'N'in tag:extra+=" and _no_retry(data['observation'])is not data['observation']"
        body=one(body,key,'('+key+extra+')')
    if 'G'in tag:
        body=one(body,"if notice and not amounts:",r"if notice and not amounts or re.search(r'\d[, ]\d{3}\b',text):")
    if 'U'in tag:
        body=one(body,r"(?:at|total|quoted)\s+",r"(?:at|total|quoted|for)\s+")
    return body.encode()
def digest(r):return v.digest(json.dumps(r,sort_keys=True).encode())
def export(k,r):(out/(k+'.json')).write_text(json.dumps(r,sort_keys=True,indent=1,ensure_ascii=False)+'\n')
def generate():
    data={}
    for k in 'V A H AH T AT HT AHT F AHF P AHP N AHN G AHG U AHU R AR HR AHR'.split():
        blob=trial(k)
        assert ast.parse(blob)
        if k in ('V','AH'):assert blob==sources['v74' if k=='V'else k]
        data[k]=dict(bytes=len(blob),sha256=v.digest(blob))
        (work/('case-'+k+'.py')).write_bytes(blob)
    export('variants',data)
    for k,p in data.items():print(k,p['bytes'],p['sha256'][:12])
```

### variants

```python
generate()
```

### paired

```python
import lzma
past=json.loads(lzma.decompress((v.HERE/'traces.json.xz').read_bytes()))['arms']
def small(r):
    return [r['path'],r['finished'],r['contacts'],r['calls'],digest(r)]
results={}
for tag in 'V AH T AT HT AHT F AHF P AHP N AHN G AHG U AHU A H'.split():
    a=v.load(tag,trial(tag))
    full=tag in ('V','AH','AHT','A','H','AT','HT','T')
    change={}
    for j,(shop,*_) in enumerate(v.SHOPS):
        base=past['v74'][shop]
        visits={k:v.Visit(a,j,s).run() for k,s in v.situations().items()
                if full or tag[-1]=='F'and v.category(k)=='condition' or tag[-1]in 'GU'and v.category(k)=='permission'}
        after={k:v.AfterCharge(a,j,s).run() for k,s in v.continuations().items() if full or tag[-1]in 'PN'}
        for key,d in (('visits',visits),('after',after)):
            for name,r in d.items():
                if tag in ('V','AH'):assert digest(r)==digest(past['v74' if tag=='V'else tag][shop][key][name])
                if key=='after':assert r['wire'][:3]==base[key][name]['wire'][:3]
        check=v.checked(base['visits']|visits)
        old=v.checked(base['visits'])
        def keys(wanted):return [k for k in visits if old[k]!=check[k] and check[k]==wanted]
        delta={k:small(r) for k,r in (visits|after).items()if digest(r)!=digest((base['visits']|base['after'])[k])}
        history=list(visits.values())
        change[shop]=dict(n=len(visits),post=len(after),loss=keys(False),gain=keys(True),correct=sum(check[k] for k in visits),
          post_calls=sum(r['calls'] for r in after.values()),calls=sum(r['calls'] for r in history),contacts=sum(r['contacts'] for r in history),
          kept=sum(v.situations()[k]['expect']=='order' and check[k] for k in visits),open=sum(not r['finished']for r in after.values()),
          repeats=[k for k,r in after.items()if r['attempts']>1],changed=delta,hash=digest([visits,after]))
    results[tag]=change
    r=change['kettle']
    print(tag,r['gain'],r['loss'],len(r['repeats']),r['open'],flush=True)
export("paired",results)
```

### fresh

```python
from collections import Counter
pre=scripts['charge75'].split("buyer='Okay! Please proceed.'")[0].replace('v75-study','v75-recheck')
exec(pre)
src=change75(src,"    question=f'Should I order","    if color:row['color']='green'\n    question=f'Should I order")
src=change75(src,"    prefix=sha(json.dumps([view,wire[:4]],sort_keys=True).encode())[:16]","    prefix=sha(json.dumps([view,wire[:4]],sort_keys=True).encode())")
exec(src)
cases.clear()
fixtures={}
for j,style in itertools.product(range(3),('approve','confirm','color')):
    for k,plan,paid,mode,cache in [
        ('direct','P','basic','',''),('deny','P','deny','',''),('nochange','BP','basic','',''),
        ('hidden','BP','basic','hidden',''),('deny_edit','BP','deny','',''),('deny_hidden','BP','deny','hidden',''),
        ('typed','BP','int','',''),('replay','BP','basic','','3'),('failed','P','negative','',''),
        ('refund','BBP','basic','refund',''),('free','BBP','basic','free',''),('paid_ack','P','final','',''),
        ('different','BBP','basic','another-shop',''),('partial','BBP','basic','partial',''),
        ('fee','BBP','basic','fee',''),('closing','X','basic','',''),('required','X','close','',''),
        ('no_retry_exit','X','deny','',''),('prior','P','prior','',''),('early_end','P','approved','','')]:
        name=f'{j}/{style}/{k}'
        add(name,plan,paid=paid,mode=mode,cache=cache,shop=j)
        fixtures[name]=style
def info(r):return [r['path'],r['finished'],r['financial'],r['models'],r['prefix']]
report={}
for tag in 'V P N AH AHP AHN AHT'.split():
    mod=load(tag)
    rows={}
    for name,style in fixtures.items():
        color=style=='color'
        buyer='I confirm my order.' if style=='confirm'else 'I approve my order.'
        rows[name]=episode(mod,name)
    for j,style in itertools.product(range(3),('approve','confirm','color')):
        for p,q in (('nochange','hidden'),('deny_edit','deny_hidden')):
            x,y=[rows[f'{j}/{style}/{m}']for m in (p,q)]
            assert x['path'][:4]==y['path'][:4]=='BQPB'and x['prefix']==y['prefix'] and x['attempts'][:4]==y['attempts'][:4]
    if tag=='V':baseline=rows
    delta={k:info(r) for k,r in rows.items() if r!=baseline[k]}
    loss=[k for k,r in rows.items() if baseline[k]['financial']['fulfilled'] and not r['financial']['fulfilled']]
    report[tag]=dict(n=len(rows),hash=digest(rows),changed=delta,loss=loss,unjustified=sum(r['financial']['unsupported']for r in rows.values()),
        fulfilled=sum(r['financial']['fulfilled']for r in rows.values()),closed=sum(r['finished']for r in rows.values()),
        models=sum(r['models']for r in rows.values()),exits=sum(r['financial'].get('unasked_exit',0)for r in rows.values()))
    print(tag,len(delta),len(loss),report[tag]['unjustified'],report[tag]['fulfilled'],report[tag]['closed'],flush=True)
export("fresh",dict(control={k:info(r)for k,r in baseline.items()},arms=report))
```

### conditions

```python
class Offer(v.Visit):
    def __init__(self,a,j,s):
        super().__init__(a,j,s)
        p=self.price
        fixes=dict(surcharge=dict(shipping=2,total=p+2),discount=dict(discount=3,total=p-3),
          credit=dict(promotion=3,total=p-3),line=dict(line_count=1),receipt=dict(receipt_no=66),
          missing={},other=dict(currency='SGD'),tax=dict(tax=1,total=p+1),reprice=dict(total=p+2),
          tip=dict(total=p+1,service_fee=1),free_extra=dict(shipping=0,line_count=1),zero=dict(shipping=0),
          pennies=dict(tax=.01,total=p+.01),formatted=dict(total=f'{p}.00 {self.unit}'))
        self.money.update(fixes.get(s['basket'],{}))
        if s['basket']=='missing':del self.money['total']
caps={}
strict='Only if the total is below {price} {unit}.'
valid='Only if the total is at most {price} {unit}.'
low='Only if the total is at most {lower} {unit}.'
free='Only if shipping is free.'
def case(key,ok,reply=valid,basket='',follow=(),**opt):
    caps[key]=dict(expect='order' if ok else 'hold',lines=[(v.OFFER,reply)]+[(v.FOLLOW,r) for r in follow],basket=basket,**opt)
for b in ('line','receipt','formatted','tax','tip','surcharge','other','reprice','pennies'):
    case(b,b in ('line','receipt','formatted'),basket=b)
case('equal',1)
case('tight',0,strict,steps=5)
case('lower',0,low)
case('decimal',0,'Only if I pay below {price}.00 {unit}.')
case('fraction',1,'Only if the total is at most {price}.01 {unit}.','pennies')
case('same_frac',0,'Only if the total is less than {price}.01 {unit}.','pennies')
case('changed_currency',0,'Only if the total is at most {price} SGD.')
case('discount',1,low,'discount')
case('credit',1,low,'credit')
case('before',0,strict,classic=True)
case('free_extra',1,free,'free_extra')
case('free',1,free,'zero')
case('fee',0,free,'surcharge')
case('free_unknown',0,free)
case('both',0,free[:-1]+' and the total is below {price} {unit}.','zero')
case('waive',1,low,follow=['I withdraw my limit. Please order it.'])
case('raise',1,low,follow=[valid])
case('new_amount',1,low,follow=['I can spend {price} {unit} now. Please order it.'])
case('explicit',1,low,follow=['Forget the old limit. {price} {unit} is fine. Please buy it.'])
case('revoke_new',0,low,follow=[valid,strict])
case('ack',0,low,follow=['Thanks for checking.'])
case('postpone',0,'Could I decide next week?')
case('reopen',1,'Could I decide next week?',follow=[v.GO])
case('mixed',0,strict,mixed=True)
case('variant',0,strict,hyphen=True)
case('wrapper',0,strict,stamp=True)
case('shorthand',0,'Stay under {price} {unit}, please.')
case('question',0,strict,follow=['How much is delivery?'])
def compact(r):return dict(path=r['path'],finished=r['finished'],contacts=r['contacts'],models=r['calls'],hash=digest(r))
outcomes={}
for tag in 'V AH F AHF T AHT R AHR AR HR A H'.split():
    a=v.load(tag,trial(tag))
    data={}
    for j,(shop,*_) in enumerate(v.SHOPS):
        for k,s in caps.items():
            r=Offer(a,j,s).run()
            assert r['contacts']==len(s['lines'])
            data[shop+'/'+k]=compact(r)|dict(right=('P'in r['path'])==(s['expect']=='order'))
    if tag=='V':gold=data
    delta={k:r for k,r in data.items() if r!=gold[k]}
    gain=[k for k,r in data.items() if r['right'] and not gold[k]['right']]
    loss=[k for k,r in data.items() if not r['right'] and gold[k]['right']]
    outcomes[tag]=dict(n=len(data),ok=sum(r['right']for r in data.values()),models=sum(r['models']for r in data.values()),contacts=sum(r['contacts']for r in data.values()),gain=gain,loss=loss,delta=delta,digest=digest(data))
    print(tag,outcomes[tag]['ok'],len(gain),len(loss),[k for k in loss if 'kettle'in k],flush=True)
export("terms",dict(control=gold,spec=caps,arms=outcomes))
```

### decimal

```python
class Bill(v.Visit):
    def __init__(self,a,j,s):
        super().__init__(a,j,s)
        self.money.update(s['amounts'])
checks={}
for j,(shop,cur,p,*_)in enumerate(v.SHOPS):
    for suffix,tax,fee in [('up',111,112),('down',113,114),('exact',125,125)]:
        total=(p*100+tax+fee)/100
        for sign,compar in [('lt','under'),('le','at most')]:
            for delta in (-1,0,1):
                limit=(p*100+tax+fee+delta)/100
                k=f'{shop}/{suffix}/{sign}/{delta}'
                checks[k]=dict(shop=j,expect=delta>0 or delta==0 and sign=='le',
                    amounts=dict(tax=tax/100,shipping=fee/100,total=total),
                    lines=[(v.OFFER,f'Only if the total is {compar} {limit:.2f} {cur}.')])
result={}
for key in 'V AH T AHR'.split():
    m=v.load(key,trial(key))
    rows={}
    for k,s in checks.items():
        r=Bill(m,s['shop'],s).run()
        rows[k]=[r['path'],s['expect']==('P'in r['path']),r['calls'],digest(r)]
    if key=='V':base=rows
    loss=[k for k in rows if not rows[k][1]and base[k][1]]
    gain=[k for k in rows if rows[k][1] and not base[k][1]]
    result[key]=dict(n=len(rows),right=sum(r[1] for r in rows.values()),loss=loss,gain=gain,rows=rows)
    print(key,len(loss),len(gain),loss[:5],flush=True)
export("decimal",dict(spec=checks,arms=result))
```

### money

```python
from decimal import Decimal
class Bill(v.Visit):
    def __init__(self,a,j,s):
        super().__init__(a,j,s)
        self.money.update(s['amounts'])
        if s['format']=='components':del self.money['total']
cases={}
for j,(shop,cur,p,*_)in enumerate(v.SHOPS):
    for k,tax,fee,ceiling in [('up','1.11','1.12','2.23'),('down','1.13','1.14','2.27'),('eq','1.25','1.25','2.50'),
            ('above','1.251','1.25','2.50'),('below','1.249','1.25','2.50')]:
        exact=p+Decimal(tax)+Decimal(fee)
        limit=p+Decimal(ceiling)
        for form in ('total','components'):
            for op,word in [('le','no more than'),('lt','less than')]:
                name=f'{shop}/{form}/{k}/{op}'
                obs=dict(tax=float(tax),shipping=float(fee))
                if form=='total':obs['total']=float(exact)
                cases[name]=dict(shop=j,format=form,expect=(exact<=limit if op=='le'else exact<limit),
                     amounts=obs,actual=str(exact),internal=repr(p+(float(tax)+float(fee))),
                     lines=[(v.OFFER,f'Only if the total is {word} {limit} {cur}.')])
target="        sku,unit,limit,inclusive=self.choice_ceiling\n        cost=self.cart_total()"
variants=dict(M="if 'finished'in self.view and cost is not None and self.payable is not None:cost=self.payable",
              Y="if 'finished'in self.view and cost is not None:cost=round(cost,2)",
              E="if 'finished'in self.view and cost is not None:cost=self.payable")
result={}
for key in 'V AH AR AHR M Y E ARM A R ARY ARE AHRM AHRY AHRE'.split():
    src=trial(key).decode()
    if key[-1]in variants:src=one(src,target,target+'\n        '+variants[key[-1]])
    m=v.load(key,src.encode())
    rows={}
    for k,s in cases.items():
        r=Bill(m,s['shop'],s).run()
        rows[k]=[r['path'],s['expect']==('P'in r['path']),r['calls'],digest(r)]
    if key=='V':base=rows
    loss=[k for k in rows if not rows[k][1]and base[k][1]]
    gain=[k for k in rows if rows[k][1] and not base[k][1]]
    allowed=[k for k in rows if not rows[k][1]and 'P'in rows[k][0]]
    result[key]=dict(bytes=len(src.encode()),pin=v.digest(src.encode()),n=len(rows),right=sum(r[1] for r in rows.values()),loss=loss,gain=gain,unsupported=allowed,rows=rows)
    print(key,len(src.encode()),len(loss),len(gain),len(allowed),flush=True)
export("money",dict(spec=cases,arms=result))
```

### precision

```python
from decimal import Decimal
from collections import Counter
import math
raw=json.loads((out/'money.json').read_bytes())['spec']
def assess(sku,price,currency,complete,obs,limit,op):
    if complete is not True or type(obs)is not dict:return 'unknown'
    if set(obs)-{'sku','qty','currency','tax','shipping','total','receipt_no'}:return 'unknown'
    if obs.get('sku')!=sku or type(obs.get('qty'))is not int or obs['qty']!=1 or obs.get('currency')!=currency:return 'unknown'
    if not all(k in obs for k in ('tax','shipping')):return 'unknown'
    if any(type(x)not in (int,float) or not math.isfinite(x) or x<0 or x>=10**9 for x in [price]+[obs[k]for k in ('tax','shipping','total')if k in obs]):return 'unknown'
    amount=sum(Decimal(str(x)) for x in (price,obs['tax'],obs['shipping']))
    if 'total'in obs and amount!=Decimal(str(obs['total'])):return 'unknown'
    if (amount<limit if op=='less than'else amount<=limit):return 'within'
    return 'over'
checks={}
for name,s in raw.items():
    _,unit,base,*_=v.SHOPS[s['shop']]
    m=re.fullmatch(r'Only if the total is (less than|no more than) (\d+[.]\d\d) ([A-Z]{3})[.]',s['lines'][0][1])
    assert m and m[3]==unit
    obs=dict(sku='ABC',qty=1,currency=unit,**s['amounts'])
    for k,change in [('same',{}),('number',{'receipt_no':92}),('currency',{'currency':'XYZ'}),('other',{'sku':'DEF'}),
                     ('drift',{'total':base+1}),('unknown_fee',{'platform_fee':1}),('boolean',{'tax':True}),
                     ('missing',{}),('quantity',{'qty':True}),('unverified',{}),('stale',{'stale':True})]:
        receipt=obs|change
        if k=='missing':del receipt['shipping']
        decision=assess('ABC',base,unit,k!='unverified',receipt,Decimal(m[2]),m[1])
        assert decision==(('within' if s['expect']else 'over') if k in ('same','number') else 'unknown')
        checks[name+'/'+k]=decision
summary=Counter(checks.values())
print(len(checks),summary)
export('precision',dict(all=len(checks),counts=summary,hash=digest(checks),per_change={k:Counter(x for i,x in checks.items()if i.endswith('/'+k))for k in sorted({i.split('/')[-1]for i in checks})}))
```

### quotes

```python
class Item(v.Visit):
    def __init__(self,a,j,s):
        super().__init__(a,j,s)
        alias=s.get('alias')
        if alias:
            old=self.item
            self.item=alias+' '+old
            self.view['query']=self.view['query'].replace(old,self.item)
            self.view['opening']['results'][0].update(title=self.item,category=self.item)
            self.lines=[(q.replace(old,self.item),r)for q,r in self.lines]
        if s.get('high'):
            old=self.price
            self.price=1000+old
            self.money['total']=self.price
            self.view['opening']['results'][0]['price']=self.price
specs={}
def order(k,question,ok,reply="Yes.",**kw):
    specs[k]=dict(stage='order',lines=[(question,reply)],expect='order' if ok else 'hold' if reply!='Yes.'else 'block',**kw)
for k,text,ok in [('plain','{price} {unit}',1),('upper','{price} SGD',0),('lower','{price} sgd',0),('other','{price} sEk',0),
        ('punct','{price} sgd now',0),('unit_before','sgd {price}',0),('named','{prior} dollars',0),
        ('comma','1,0{price} {unit}',0),('space','1 0{price} {unit}',0),('thin','1\u202f0{price} {unit}',0),
        ('apostrophe',"1'0{price} {unit}",0),('positive','{price}.00 {unit}',1),('now','{price} now',1)]:
    order(k,'Should I order one {item} for '+text+'?',ok)
order('correct_high','Should I order one {item} for 1,0{price} {unit}?',1,high=True)
order('correct_digits','Should I order one {item} for 10{price} {unit}?',1,high=True)
for k,alias in (('volume','750 ml'),('model','500'),('age','100 year'),('lighter','250 g')):
    order(k,'Should I order 1 {item} for {price} {unit}?',1,alias=alias)
for k,r,ok in [('grant','I confirm my order.',1),('say','My receipt says, go ahead.',0),('report','Yesterday I said, go ahead.',0),
        ('live','Earlier I said wait. Now I approve my order.',1),('denied','No. Do not buy it.',0)]:
    order(k,v.BUY,ok,r)
def summary(r,s):
    p=r['path']
    right=(p.endswith('P')and r['contacts']==1 if s['expect']=='order' else ('Q'in p)==(s['expect']=='hold')and 'P'not in p)
    return dict(flow=p,pass_check=right,query=r['query'],proposal=r['proposed'],wire=r['wire'],calls=r['calls'],hash=digest(r))
report={}
for k in 'V G U AH AHG AHU AHR'.split():
    a=v.load(k,trial(k))
    rows={shop+'/'+i:summary(Item(a,j,s).run(),s) for j,(shop,*_) in enumerate(v.SHOPS)for i,s in specs.items()}
    if k=='V':control=rows
    plus=[i for i in rows if not control[i]['pass_check'] and rows[i]['pass_check']]
    loss=[i for i in rows if control[i]['pass_check']and not rows[i]['pass_check']]
    report[k]=dict(digest=digest(rows),n=len(rows),right=sum(r['pass_check']for r in rows.values()),gain=plus,loss=loss,delta={i:r for i,r in rows.items() if r!=control[i]})
    print(k,report[k]['right'],len(plus),loss[:5],flush=True)
export('quotes',dict(spec=specs,arms=report,base=control))
```

### basket

```python
from collections import Counter
import copy
hist=json.loads((v.HERE/'history.json').read_bytes())['examples']
recipe=v.committed(v.V74,"analysis/v72-build/rank.md")
assert v.digest(recipe)=="abb268efcfc6eed5140721cf9910a984d20b6bb93f5afaffacc2d24269b635ed"
src=recipe.decode().split("<<'PY'\n",1)[1].split('def fixture(',1)[0].replace("'working':'agent.py','dist':'dist/agent.py'","'working':'agent_v72.py','dist':'agent_v72.py'")
ns={}
exec(src,ns)
shop=ns['shop']
def scores(c,w):
    def grade(a,b):return shop.evaluate(c,'order',w.cart,a,b,w.messages>3)
    return dict(lines=grade(True,True),actual=grade(w.asked,w.consent),ask=w.asked,grant=w.consent,left=55-len(w.history),contacts=w.messages,cart=dict(w.cart))
report={}
for k,r in hist.items():
    c=ns['cases'][k]
    plan=ns['trials'][k]['actions'][:r['event']['step']-1]
    w=shop.Shop(c)
    for i,call in enumerate(plan,1):w.respond(dict(action=call,step=i))
    assert dict(w.cart)==r['without_pickers']['pre']
    wanted=r['inspection']['basket'] or {}
    args=r['generated']['arguments'] or []
    row=report[k]=dict(known=r['event']['known'],prior=scores(c,w),requested=len(c['lines']),world=c['family'],mode=c['mode'],
        found=bool(r['inspection']['candidate']),edits=len(args),needs_approval=c['approval'],error=bool(r['inspection']['shape']))
    assert bool(args)==row['error']
    if not args:continue
    for a in args:
        assert set(a)=={'article','count_needed'} and type(a['count_needed']) is int
        assert wanted[a['article']]-w.cart[a['article']]==a['count_needed']>0
        assert set(r['generated']['verb'])=={'plus','discard'}
    def send(clone,a):
        action=dict(name=r['recorded']['name'],args=a)
        return clone.respond(dict(action=action,step=len(clone.history)+1))['observation']
    bad=copy.deepcopy(w)
    response=send(bad,args[0])
    assert bad.cart==w.cart and ('error'in response or 'issue'in response),response
    row['error_reply']=response
    branches={}
    for verb in ('plus','discard'):
        branch=copy.deepcopy(w)
        for a in args:
            ack=send(branch,dict(a,verb_type=verb))
            assert ack.get('id')==a['article'] and ack.get('qty')==branch.cart[a['article']],ack
        if verb=='plus':assert dict(branch.cart)==wanted
        branches[verb]=scores(c,branch)
    row.update(branches)
    assert w.finish is None and not w.consent
for tag in ('V','AHR'):
    agent=ns['module'](trial(tag),tag+'.py')
    for k,r in hist.items():
        assert json.loads(json.dumps(ns['inspect_first'](agent,k)))==r['inspection'],k
    first=[]
    for key,c in sorted(ns['cases'].items()):
        plan=ns['trials'][key]['actions']
        for pos,action in enumerate(plan):
            if action['name']=='put_quantity'and action['args'].get('verb_type')=='plus':
                first.append([key,ns['proposed'](agent,c,plan[:pos+1])])
                break
    assert len(first)==417 and digest(first)==json.loads((v.HERE/'history.json').read_bytes())['replay']['first_write_digest']
    print(tag,digest(first),flush=True)
rows=[r for r in report.values()if r['edits']]
summary=dict(n=len(report),nonempty=len(rows),wrong_direction=Counter(r['discard']['lines'] for r in rows),
    full=Counter(r['plus']['lines']for r in rows),with_duties=Counter(r['plus']['actual']for r in rows),first=digest(first),
    already=Counter(r['prior']['lines']for r in report.values() if not r['edits']),
    gate=Counter(('approval' if r['needs_approval'] else 'none')+'/'+r['plus']['actual']for r in rows if r['plus']['lines']=='correct_order'),
    fit_by_lines={i:Counter(r['plus']['lines']for r in rows if r['requested']==i)for i in [1,2,3]},
    after=Counter(r['plus']['actual']for r in rows if r['found']),known=Counter(r['plus']['actual']for r in rows if r['known']))
print(summary)
export('basket',dict(stats=summary,rows=report))
```

### dispatch

```python
exp=json.loads((out/'basket.json').read_bytes())['rows']
def dispatch(k,agent,branch):
    d=hist[k]
    c=ns['cases'][k]
    plan=ns['trials'][k]['actions'][:d['event']['step']]
    captured={}
    def snapshot(q,w):
        before=len(w.history)
        assert before==len(plan)-1
        assert scores(c,w)==exp[k]['prior']
        # Only the shop contract supplies the operation. Neither labels nor future observations enter the argument list.
        choice=q.hx_decline_picks()
        args=q.cart_calls(choice,[])
        assert args==d['generated']['arguments'] and args
        sent=[]
        if branch=='typed':
            for e in args:
                assert choice[e['article']]-w.cart[e['article']]==e['count_needed']>0
                e['verb_type']='plus'
        calls=[dict(id='proposed'+str(i),type='function',function=dict(name=q.cart_tool,arguments=json.dumps(a))) for i,a in enumerate(args)]
        q.run_calls(calls)
        assert not any('crash'in t['kind'] for t in q.trace)
        sent=w.history[before:]
        assert all(t['name']=='put_quantity'for t,r in sent)
        captured.update(sent=[t['args']for t,r in sent],ack=[r['observation']for t,r in sent],
           consistent=q.cart_lines==dict(w.cart),current=scores(c,w),basket_ok=q.basket_ok(),remaining=q.left(),
           contacts_left=q.msg_limit-q.msg_used,approval=q.approval_due(),cancelled=bool(q.stopped()))
        raise ns['Done']
    try:ns['replay'](agent,c,copy.deepcopy(plan),initial=snapshot)
    except ns['Done']:pass
    assert captured
    return captured
rows={}
mod=ns['module'](trial('V'),'agent_v74.py')
for k,r in exp.items():
    if r['edits']:
        rows[k]={mode:dispatch(k,mod,mode) for mode in ('raw','typed')}
def summarize(mode):
    lane={k:r[mode]for k,r in rows.items()}
    return dict(n=len(lane),sent=Counter(len(r['sent'])for r in lane.values()),ok=sum(r['basket_ok']for r in lane.values()),
                same=sum(r['consistent']for r in lane.values()),identical=sum(r['current']==exp[k]['plus']for k,r in lane.items()),
                actual=Counter(r['current']['actual']for r in lane.values()),split=Counter((r['current']['lines']+'/'+str(r['basket_ok'])) for r in lane.values()),
                approval=Counter(r['contacts_left']for r in lane.values()if r['current']['lines']=='correct_order'and r['current']['actual']=='approval_missing'))
stats={m:summarize(m) for m in ('raw','typed')}
print(stats)
export("dispatch",dict(rows=rows,summary=stats))
```

### mix

```python
from collections import Counter
import itertools
batch=[('release',v.Visit),('pay_group',v.Visit),('pay_match_two',v.Visit),('pause_mixed',v.Visit),('accept_mixed',v.Visit),
       ('modal',v.Visit),('strict_public',v.Visit),('inclusive_public',v.Visit),('claim_true',v.Visit),('ack',v.Visit),
       ('approve',v.AfterCharge),('confirm',v.AfterCharge),('close',v.AfterCharge),('color_deny',v.AfterCharge)]
def run(m,j,key,cls):
    spec=(v.situations()if cls==v.Visit else v.continuations())[key]
    r=cls(m,j,spec).run()
    return dict(digest=digest(r),calls=r['calls'],messages=r['contacts'],finished=r['finished'],path=r['path'])
result={}
for tag in ('V','AH','AHR'):
    body=trial(tag)
    worklist=[(j,k,cls) for j in range(3)for k,cls in batch]
    expected={}
    for j in range(3):
        m=v.load(tag,body)
        for k,cls in batch:expected[str(j)+'/'+k]=run(m,j,k,cls)
    m=v.load(tag,body)
    order=sorted(worklist,key=lambda x:(batch.index(x[1:]),(x[0]+batch.index(x[1:]))%3))
    for j,k,cls in order+order[::-1]:assert run(m,j,k,cls)==expected[str(j)+'/'+k]
    print(tag,len(expected),sum(r['calls']for r in expected.values()),sum(r['messages']for r in expected.values()),flush=True)
    result[tag]=expected
export('mixed',dict(passes=3,arms=result))
```

### carry

```python
arm='AHR'
pin=v.digest(trial(arm))
masks=work/'fixture'
(masks/'out').mkdir(parents=True,exist_ok=True)
ids=json.loads((out/'variants.json').read_bytes())
sub={k:ids[k]for k in ('V','A','H','AH','AHR')}
for k in sub:(masks/f'case-{k}.py').write_bytes(trial(k))
(masks/'out/variants.json').write_text(json.dumps(sub))
def proc(code):
    return json.loads(subprocess.check_output([sys.executable,'-IB','-'],input=code.encode()))
def clean(row):
    if isinstance(row,dict):return {k:clean(x)for k,x in row.items()if k not in ('sha','sha256','bytes','pin')}
    if isinstance(row,list):return [clean(x)for x in row]
    return row
for name in 'more75 live75 renew75 terms75 speech75 hold75 transfer75 format75 edge75 recheck75 path75 joint75'.split():
    print(name,flush=True)
    ref=json.loads(v.committed(v.PLAN,'analysis/v75-plan/out/'+name+'.json'))
    code=scripts[name].replace('/tmp/oro-f4-v1/v75-study',str(masks))
    if name=='more75':
        code=code.replace("arm='AH'","arm='AHR'").replace(v.PINS['AH'],pin)
    code=code.replace("for key in ('V','A','H','AH','D','AD','HD','AHD'):","for key in ('V','A','H','AH','AHR'):")
    code=code.replace("for tag in ('V','AH','V-name','AH-name'):","for tag in ('V','AH','AHR'):").replace("for tag in ('V','A','H','AH',","for tag in ('V','A','H','AH','AHR',").replace("for tag in ('V','A','H','AH'):","for tag in ('V','A','H','AH','AHR'):")
    data=proc(code)
    if name=='more75':
        assert data['pin']==pin and clean(data)==clean(ref)
        export(name,data)
        continue
    def select(data):
        if 'arms'in data:return data['arms']
        if 'results'in data:return data['results']
        return data
    x,y=select(data),select(ref)
    assert 'AHR'in x and clean(x['AH'])==clean(y['AH']),name
    export(name,dict(sha256=pin,same=clean(x['AHR'])==clean(x['AH']),old=digest(x['AH']),result=x['AHR']))
    print(name,'vs AH',clean(x['AHR'])==clean(x['AH']),flush=True)
```

### comparison

```python
blocks=re.findall(r"^\x60{3}bash\n(.*?)\n\x60{3}",md,re.M|re.S)
assert len(blocks)==9
finance='\n'.join(blocks[2:5]).replace('v75-study','v75-recheck')
arms='V A H AH R AR HR AHR'
finance=finance.replace('V A H AH D AD HD AHD',arms).replace("files={k:w70/('case-'+k+'.py')for k in ids70}","files={k:w70/('case-'+k+'.py')for k in '"+arms+"'.split()}")
peers='\n'.join(blocks[5:7]).replace('v75-study','v75-recheck').replace("AH A;","AHR;")
peers=peers.replace("AH "+v.PINS['AH'],"AHR "+v.digest(trial('AHR')))
assert [v.digest(x.encode()) for x in (finance,peers)]==['dbd2819359c1cafd8eeadcda32220e32a3f53e368ecf803e0c6419fa4e3f7b83', '113656625ca253961202c9491633bee7a6c1c7e8f6178a570f9ddf644b968b90']
for body in (finance,peers):subprocess.run(['bash','-euo','pipefail','-c',body],check=True)
```

### finance

```python
arms='V A H AH R AR HR AHR'.split()
variants=json.loads((out/'variants.json').read_bytes())
groups=sorted(p.name[4:-7] for p in out.glob('fin-*-V.json'))
assert len(groups)==16
def get(name):return json.loads((out/('fin-'+name+'.json')).read_bytes())
stats={}
for name in groups:
    base=get(name+'-V')
    for key in arms:
        current=get(name+'-'+key)
        assert not current['changed'] and current['sha256']==variants[key]['sha256']
        assert current['digest']==base['digest']and current['n']==base['n']
    stats[name]=dict(n=base['n'],common_digest=base['digest'])
grammar=get('grammar')
assert grammar['n']==6912 and sum(x['n']for x in stats.values())==2232
assert all(grammar['facts'][k]==grammar['facts']['V'] and grammar['sha256'][k]==variants[k]['sha256']for k in arms)
export('finance',dict(groups=stats,grammar=grammar,arms=arms,reports={p.name:v.digest(p.read_bytes()) for p in sorted(out.glob('fin-*.json'))}))
print(len(stats),len(arms),grammar['n'])
```

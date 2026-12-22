# Reproduce fork_4 v101

Run in the private repository. The read-only check verifies pinned revisions, packet identities, results and recorded comparison reports. It does not import an agent. The historical procedure requires an isolated worktree with the named source and planning commits, peer set and prior evidence. Keep these records with the study revision. No live services are used.

## Read-only verification

```bash
python3 -IB - read verify <<'RUN101'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v101-build/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN101
```

## Historical build

Start with the plan commit and an empty scratch location. Use one shell. Verify the source change, then commit it alone. Use the recorded source commit for the remainder of the reproduction.

```bash
F=forks/fork_4
L=$F/analysis
Q=/tmp/oro-f4-v1
Y101=$Q/v101-build
D101=$L/v101-build
set -eu
mkdir -p $Y101/log $D101/out
python3 -IB - <<'BUILD'
from pathlib import Path
import hashlib,sys,subprocess,re,json,difflib
root=Path('forks/fork_4')
p=root/'analysis/v101-plan'
def read(path):
    b=path.read_bytes()
    assert b==subprocess.check_output(['git','show','22fb84de99066a2c553416038cc42a3231966088:'+str(path)])
    return b
v=json.loads(read(p/'out/verified.json'))
assert v['selected']=='7932ac2bcc29cca30aaae91c66e5246a47051a26172e8015f82c95d70e7c1dcf'
s=read(root/'agent_v100.py')
assert s==read(root/'agent.py')==read(root/'dist/agent.py')and hashlib.sha256(s).hexdigest()==v['baseline']
document=read(p/'replay.md')
assert hashlib.sha256(document).hexdigest()==v['recipe']
common=re.search(r"^### common\n\n\x60{3}python\n(.*?)\n\x60{3}",document.decode(),re.S|re.M)[1]
exec(common)
sizes=json.loads(read(p/'out/sizes.json'))
mapping=json.loads(read(p/'out/mapping.json'))
for tag in ('A','B','AB','ABD','ABDK'):
    x=branch101(control101,tag)
    assert len(x)==sizes[tag]['bytes']<900000 and bsha(x)==sizes[tag]['sha']
    compile(x,'agent.py','exec')
    if tag in mapping:assert list(difflib.unified_diff(control101.decode().splitlines(),x.decode().splitlines(),n=0,lineterm=''))==mapping[tag]['diff']
assert bsha(x)==v['selected']and len(x)==899955
(root/'agent.py').write_bytes(x)
print(len(x),bsha(x))
BUILD
git diff --check -- $F
git diff --stat -- $F
```

Run two independent comparisons. Source and distribution scans and the replays may start after the first distribution write. Wait for both comparisons before freezing.

```bash
set -euo pipefail
export B101="$D101" L101="$Y101"
python3 -IB - <<'BUILD101'
from pathlib import Path
import subprocess,sys,os
root=Path("forks/fork_4")
path=root/'analysis/v94-build/replay.md'
s=subprocess.check_output(['git','show','3ac222356:'+str(path)]).decode()
block=s.split("program=$(cat <<'BUILDER'\n",1)[1].split('\nBUILDER',1)[0].replace('v94-build','v101-build').replace('22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da','7932ac2bcc29cca30aaae91c66e5246a47051a26172e8015f82c95d70e7c1dcf')
for label in ['build','freeze']:
    print('start',label,flush=True)
    with (Path(os.environ['L101'])/'log'/label).open('wb')as f:
        subprocess.run([sys.executable,'-IB','-c',block,label],check=True,stdout=f,stderr=subprocess.STDOUT)
    print(label,'OK',flush=True)
BUILD101
cmp "$Y101/build/out/build.json" "$Y101/freeze/out/build.json"
set -eu
for side in source distribution;do
    path=$F/agent.py
    if test "$side" = distribution; then path=$F/dist/agent.py;fi
    python3 -IB "$L/v1-build/originality.py" "$path" --workers 3 --cache "$Q/v6-peer" > "$D101/out/origin-$side.json"
    python3 -IB - "$D101/out/origin-$side.json" <<'SCAN'
import json,sys
d=json.load(open(sys.argv[1]))
assert d['static_checks_pass'] and d['bytes']==899955 and d['sha256']=='7932ac2bcc29cca30aaae91c66e5246a47051a26172e8015f82c95d70e7c1dcf' and not d['team']['unique_unexplained_matches']
print(sys.argv[1],d['team']['comparisons'],d['team']['distinct_peer_hashes'])
SCAN
done
```

## Physical verification

The commands show the serial procedure. The original run used concurrent workers for disjoint job directories and cached immutable Git objects by revision and path. Timing uses a separate pinned CPU with alternating samples. The historical header binds the selected size, peer report and digest, preserving original case expectations. Each job requires a physical file read. The 18 panels compare by unique key and retain all fields within a visit.

```bash
for side in source distribution; do
python3 -IB - "$side" rLhist98 rLpreserve98 rLkeepoldpair97 rLkeepowners97 rLkeepmix97 rLkeepgrammaragain97 rLkeepnovelagain97 rLkeepresid97 independent journeys challenge novel fresh authority direct cancellation test-orders test-boundary flips scope swaps dialects hint-visits other-visits challenge-stops catalog-stops stores defaults wire modes response replies names offers late lifetimes schedule limits inventory schema fresh-worlds epochs <<'RUN101'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v101-build/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN101
done
python3 -IB - read timing collect verify --initial <<'RUN101'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v101-build/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN101
```

Commit the verified distribution and this build directory, then run the archival step once in that checkout. Commit the new gate, archive and record together. Never repeat the freeze against existing paths.

```bash
python3 -IB - <<'FREEZE101'
import json,sys,subprocess,re,hashlib
from pathlib import Path
from types import SimpleNamespace
root=Path('forks/fork_4')
b=root/'analysis/v101-build'
target=root/'agent_v101.py'
gate=root/'dist/gate-v101.json'
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
for path in [root/'agent.py',root/'dist/agent.py',b/'README.md',b/'replay.md',b/'out/verified.json']:
    assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(path)])
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
proof=json.loads((b/'out/verified.json').read_bytes())
assert proof['release']=='hold' and proof['identity']['sha256']==hashlib.sha256(raw).hexdigest()
prepared=Path('/tmp/oro-f4-v1/v101-build/freeze/out/build.json')
data=json.loads(prepared.read_bytes())
first=json.loads((b/'out/gate.json').read_bytes())
assert first['ok'] and data['ok'] and data['compared']>=first['compared']>=545
assert data['artifact_sha256']==first['artifact_sha256']==proof['identity']['sha256']
assert data['artifact']==str(root/'dist/agent.py')
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
with gate.open('xb') as f:f.write(prepared.read_bytes())
builder.freeze(data,SimpleNamespace(json=gate,version=101,label='Recognize scoped order restrictions and current approval withdrawals'))
assert target.read_bytes()==raw
record=json.loads(target.with_suffix('.json').read_bytes())
assert record['version']==101 and record['artifact']==proof['identity'] and not record['paid_evaluations'] and not record['submissions']
print(data['compared'],record['build_commit'])
FREEZE101
```

### common

```python
from pathlib import Path
import sys,os,re,json,hashlib,lzma,io,csv,subprocess,collections
F=Path('forks/fork_4')
L=F/'analysis'
PLAN=L/'v101-plan'
BUILD=L/'v101-build'
TEMP=Path('/tmp/oro-f4-v1/v101-build')
PC='22fb84de99066a2c553416038cc42a3231966088'
SC='1810f31b753a60fe503965ce2ff7123f14834b1a'
PIN='7932ac2bcc29cca30aaae91c66e5246a47051a26172e8015f82c95d70e7c1dcf'
def bsha(b):return hashlib.sha256(b).hexdigest()
def bget(p):return json.loads(p.read_bytes())
def bput(p,value):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(value,ensure_ascii=False,indent=1,sort_keys=True)+'\n')
def bgit(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
def bcells(z):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",z.decode(),re.S|re.M))
verified=json.loads(bgit(PC,PLAN/'out/verified.json'))
program=bgit(PC,PLAN/'replay.md')
assert bsha(program)==verified['recipe'] and verified['selected']==PIN
def bref(name):
    k=name if name in verified['files']else name+'.xz'
    b=(PLAN/'out'/k).read_bytes()
    assert bsha(b)==verified['files'][k]
    return lzma.decompress(b)if k.endswith('.xz')else b
trial=bcells(program)
source=F/'agent.py'
dist=F/'dist/agent.py'
archive=F/'agent_v101.py'
frozen=F/'agent_v100.py'
reference=bgit(verified['archive'],frozen)
target=bgit(SC,source)
assert bsha(reference)==verified['baseline']and frozen.read_bytes()==reference
assert bsha(target)==PIN and len(target)==899955<900000
def prepare101(side,job):
    loc={'source':source,'distribution':dist,'archive':archive}[side]
    assert loc.read_bytes()==target
    work=TEMP/'physical'/side/job
    work.mkdir(parents=True,exist_ok=True)
    script=trial['common'].replace('/tmp/oro-f4-v1/v101-review',str(work))
    ns=dict(__name__='__main__')
    exec(script,ns)
    arm=ns['branch101']
    assert ns['control101']==reference and arm(reference,'ABDK')==target
    reads=[]
    def physical(raw,tag):
        assert raw==reference
        if tag!='ABDK':return arm(raw,tag)
        b=loc.read_bytes()
        assert b==target and bsha(b)==PIN
        reads.append(PIN)
        return b
    ns.update(branch101=physical)
    return ns,work,reads
def passed101(side,job,work,reads,files):
    assert reads and all(x==PIN for x in reads) and files
    bput(work/'pass.json',dict(side=side,job=job,artifact=PIN,loads=len(reads),data=files))
    print(side,job,len(reads),len(files),'OK',flush=True)
```

### physical

```python
side,job=sys.argv[1:]
ns,work,reads=prepare101(side,job)
sys.argv[1:]=[job]
visits='independent journeys challenge novel fresh authority direct cancellation test-orders test-boundary flips scope swaps dialects hint-visits other-visits challenge-stops catalog-stops'.split()
label='fraction'if job.endswith('-stops')else 'decimal'if job in visits else 'controls'if job in ('stores','defaults','wire','modes','response')else job
body=trial[label]
if job in visits:
    body=re.sub('^tags=.*$',"tags=('V','ABDK')",body.split('import time\nfor _ in range(480):')[0],flags=re.M)
elif job in ('replies','names','lifetimes','late','offers'):
    body=re.sub(r'^for tag in .*?:$',"for tag in ('V','ABDK'):",body,flags=re.M)
exec(body,ns)
name={'replies':'order-replies','late':'post-reply','offers':'offer-drift','stores':'physical-stores'}.get(job,job)
name+='.json'if job in ('limits','schedule')else '.csv'
path=(work/'decimal'if job in visits else work)/name
data=path.read_bytes()
expected=bref(name)
if name.endswith('.json'):assert json.loads(data)==json.loads(expected),name
else:
    parse=lambda d:list(csv.DictReader(io.StringIO(d.decode())))
    actual=parse(data)
    tags={r['tag']for r in actual}
    assert {'V','ABDK'}<=tags
    gold=[r for r in parse(expected)if r['tag']in tags]
    key=lambda r:(r['tag'],r['key'])
    assert len({key(r)for r in gold})==len(gold)==len(actual)>0
    assert sorted(gold,key=key)==sorted(actual,key=key),(name,[key(x)for x,y in zip(sorted(actual,key=key),sorted(gold,key=key))if x!=y][:8])
passed101(side,job,work,reads,{name:bsha(data)})
```

### history

```python
side,job=sys.argv[1:]
ns,work,reads=prepare101(side,job)
if job=='rLhist98':
    s=ns['built101']['physical']
    marker='    assert src.count(anchor)==1'
    add="""newheader=newheader.replace('v100-build','v101-build').replace("origin-IJODP','v100-plan","origin-ABDK','v101-plan").replace('899989','899955').replace("'usable',10","'usable',44").replace('1f655f350b33e06d382224fb554d35808c2017bac78d63a770a533c4179b7daf','7932ac2bcc29cca30aaae91c66e5246a47051a26172e8015f82c95d70e7c1dcf')
"""
    assert s.count(marker)==1
    ns['built101']['physical']=s.replace(marker,'    add+='+repr(add)+'\n'+marker)
(work/'sizes.json').write_bytes(bref('sizes.json'))
sys.argv[1:]=[job]
exec(trial['retained'],ns)
proof={}
for f in work.iterdir():
    if f.name.startswith(('candidate-','proof-')):
        b=f.read_bytes()
        assert b==bref(f.name),f.name
        proof[f.name]=bsha(b)
passed101(side,job,work,reads,proof)
```

### inventory

```python
side,job=sys.argv[1:]
ns,work,reads=prepare101(side,job)
(work/'sizes.json').write_bytes(bref('sizes.json'))
body=trial['inventory'].rsplit("ns=setup101('map')",1)[1]
body="ns=setup101('map')"+body.replace("prior=get101('mapping')","prior={}").replace("('D','DK','ABD','ABDK')","('ABDK',)")
exec(body,ns)
assert bget(work/'mapping.json')['ABDK']==json.loads(bref('mapping.json'))['ABDK']
exec(trial['graph'],ns)
proof={}
for f in work.iterdir():
    if not f.is_file()or f.name.startswith('before-')or f.name in ('pass.json','sizes.json'):continue
    data=f.read_bytes()
    if f.name!='mapping.json':assert data==bref(f.name),f.name
    proof[f.name]=bsha(data)
passed101(side,job,work,reads,proof)
```

### schema

```python
side,job=sys.argv[1:]
base,work,reads=prepare101(side,job)
ns=base['setup101']('probe')
ctx=ns['context100']('preserve')
ctx['area99']=work
ctx['env']['O']=work
def actual(t):
    if t=='AF':return ns['sample100']('ABDK')
    return ctx['amend99'](ctx['raw99'],t)
ctx['trial99']=actual
proof={}
for step in ('schema99','helpers99','measure99'):
    exec(ns['previous100'][step],ctx)
for n in ('held','terms','schemas','paths','link-behavior'):
    f=work/(n+'.csv')
    data=f.read_bytes()
    assert data==ns['reference100'](f.name),f.name
    proof[f.name]=bsha(data)
assert len(reads)>=4
bput(work/'pass.json',dict(job=job,artifact=PIN,side=side,loads=len(reads),data=proof))
print(side,job,len(reads),len(proof),'OK')
```

### timing

```python
import statistics
ns,work,_=prepare101('source','timing')
order=['distribution','source','source','distribution','distribution','source']
cpu=sorted(os.sched_getaffinity(0))[3]
os.sched_setaffinity(0,{cpu})
source99=ns['setup101']('clock')['context100']('timing')
capture=source99['history99']('serial')['ctx']
capture['area98']=work
capture['env']['O']=work
def timing101(physical):
    def loader(tag):
        b=physical.read_bytes()if tag!='V'else frozen.read_bytes()
        assert b==(reference if tag=='V'or physical==frozen else target)
        return b
    capture['branch98']=loader
    exec(source99['bookcells']['timing'].split("assert all(x['ok']")[0],capture)
    return bget(work/'timing.json')
control=timing101(frozen)
allruns={k:[]for k in ('distribution','source')}
for i,side in enumerate(order):
    r=timing101(source if side=='source'else dist)
    bput(work/('round'+str(i)+'.json'),r)
    allruns[side].append(r)
    print(i,side,[(k,round(v['extra']/1e6,3))for k,v in r.items()],flush=True)
for side,arms in allruns.items():
    by={}
    for k in control:
        assert len({d[k]['output']for d in arms+[control]})==1
        ns={tag:sum((d[k]['ns'][tag]for d in arms),[])for tag in ('V','L')}
        med={tag:statistics.median(v)for tag,v in ns.items()}
        delta=med['L']-med['V']
        wide=control[k]['wide']
        by[k]=dict(medians=med,extra=delta,wide=wide,ok=delta<=med['V']*.10 and (not wide or delta<=6000000),peak={tag:max(d[k]['peak3'][tag]for d in arms)for tag in ns},rounds=len(ns['V']))
    bput(work/(side+'.json'),dict(cpu=cpu,order=order,control=control,runs=arms,summary=by))
    print(side,[(k,v['ok'],v['extra'])for k,v in by.items()],flush=True)
assert all(v['ok']for t in allruns for v in bget(work/(t+'.json'))['summary'].values())
```

### epochs

```python
side,job=sys.argv[1:]
base,work,reads=prepare101(side,job)
ns=base['setup101'](job)
state=ns['context100']('epochs')
from itertools import product
class Cross(BaseException):pass
def transport(*args):raise Cross
def test(m,formal,shape,phase,question,mode):
    name='probe 2.4'
    h=state['init'](m,'Buy one '+name+'.')
    h.ask_brief=lambda:dict(items=[dict(name=name,quantity=1)],roles=h.roles.copy())
    h.ask=lambda *a,**kw:{}
    h.read_request()
    h.rows['a']=dict(sku='a',title=name,price=24,currency='NOK',stock=3)
    h.money='NOK'
    h.cart_lines={'a':1}
    h.msg_limit=4
    if formal:h.process=[dict(when='order',step='Ask for approval before ordering.',reply=True,messages=1)]
    h.gate_stage='order'
    h.basket_ok=lambda:True
    h.choice_ready=lambda:True
    h.gate_due=lambda *x:False
    h.env.call=transport
    if mode.startswith('shared'):
        h.roles['refuse']=h.roles['buy']
        h.brief.update(buy_args={'pay':True},refuse_args={'pay':False})
    order='May I place this order?'
    yes=dict(reply='Yes, I approve this order.')
    change={'reply':"I take back my permission!"}
    if shape=='wrapped':change['delivered']=True
    if shape=='bad':change['ok']=False
    if shape=='alt':change={'answer':change['reply']}
    if shape=='no':change={'reply':'No.'}
    hist=[]
    actions=[(order,yes),(order if question=='order'else 'Which fabric should I compare?',change)]
    if phase=='renew':actions.append((order,yes))
    for j,(q,r)in enumerate(actions,1):
        if j==2 and phase=='before':h.rows['a']['price']=30
        h.msg_used=j
        h.message_evidence(q,r,current=(shape!='stale'or j!=2))
        hist.append(dict(stopped=h.stopped(),denied=h.denied_key,key=h.order_key(),approved=h.consent,cancelled=h.cancelled))
    h.gate_stage=''
    if phase=='after':h.rows['a']['price']=30
    if phase=='last':h.max_steps=1
    if phase=='exhausted':h.max_steps=0
    args={}if mode=='separate'else {'pay':mode!='shared-exit'}
    try:h.act('place_order',args);sent=False
    except Cross:sent=True
    return dict(order=sent and mode!='shared-exit',sent=sent,why=h.block_reason,stopped=h.stopped(),trace=base['encode101'](hist),args=base['encode101'](args))
out=[]
for tag in ('V','ABDK'):
    m=state['agent'](base['branch101'](reference,tag))
    for f,shape,phase,q,mode in product((False,True),('plain','alt','wrapped','stale','bad','no'),('same','before','after','renew','last','exhausted'),('order','other'),('separate','shared-order','shared-exit')):
        x=test(m,f,shape,phase,q,mode)
        out.append(dict(tag=tag,key='/'.join([str(int(f)),shape,phase,q,mode]),formal=f,shape=shape,phase=phase,topic=q,mode=mode,**x))
idx={(r['tag'],r['key']):r for r in out}
assert len(out)==len(idx)==864
base['table101']('epochs',out)
for r in out:
    if r['tag']=='V':continue
    a=idx['V',r['key']]
    assert not r['order']or a['order']
    if r['phase']=='exhausted':assert not r['sent']
    if r['mode']=='shared-exit':assert r['sent']==a['sent']
    if r['phase']=='renew'and r['topic']=='order':assert r['order']==a['order']
    if r['formal']or r['topic']=='other'or r['shape']not in ('plain','alt'):assert dict(r,tag='V')==a,r['key']
    if r['topic']=='order'and r['shape']in ('plain','alt')and r['phase']in ('same','before','last'):assert not r['order']
passed101(side,job,work,reads,{'epochs.csv':bsha((work/'epochs.csv').read_bytes())})
```

### fresh_worlds

```python
side,job=sys.argv[1:]
base,work,reads=prepare101(side,job)
ns=base['setup101'](job)
state=ns['context100']('fresh')
v=state['view99']('fresh')
v['O']=work
s=ns['previous100']['front99'].split('exec("""',1)[1].split('""",box)')[0]
s=s.replace("('wool runner','HUF',21","('drive belt 1/2','CAD',16").replace("('drill guide','MXN',28","('tablet 10.1','NOK',84").replace("('desk fan','SGD',13","('cable C+D','PHP',13").replace("('copper pipe','GBP',39","('garden mat','CHF',39")
s=s[:s.index('samples=')]+"""samples={
'cancel':(' PLEASE cancel the whole order!',-2),'curly':(' Don’t   buy it after all.',-2),
'word':(' Please never checkout!',-1),'basket':(' Put it in the basket only. Do not place an order!',-1),
'wait':(' Never place   an order until I answer.',-1),'ask':(' PLEASE wait for my confirmation before paying!',-1),
'allow':('',1),'other':(' The engraving is Please cancel the whole order!',1),
'past':(' Please cancel my previous order, then buy this one.',1),
'correction':(' Please never checkout! Correction, buy it now.',1),
'quote':(' Tell the recipient. Please never checkout!',1),
'condition':(' Wait for confirmation if the seller changes.',0),
'unsupported':(' I want to put this purchase on hold.',-1),
'repeat':(' Please never checkout! I mean it.',-1),
'qualifier':(' Do not order installation.',1),
'negative':(' Do not buy it if the package is damaged.',0)}
"""+s[s.index('class Authority'):]
s=re.sub(r"\('V','A',.*?\)",repr(('V','ABDK')),s).replace("table('authority',data);save('authority',res)","table('fresh-worlds',data);save('fresh-worlds',res)")
s=s.replace('used=h.msg_used,cancelled=h.cancelled',"used=h.msg_used,cancelled=h.cancelled,mode=getattr(h,'cart_only',None),left=h.left(),money=h.money")
exec(s,v)
data=base['read101']('fresh-worlds')
idx={(r['tag'],r['key']):r for r in data}
assert len(idx)==len(data)==384
for row in data:
    if row['tag']=='V':continue
    prev=idx['V',row['key']]
    assert row['closed']==prev['closed']=='True'and row['contacts']==prev['contacts']=='0'
    if row['case']in ('cancel','curly'):assert row['path']=='X',row['key']
    elif row['case']in ('word','basket','wait','ask'):assert row['path']=='BX',row['key']
    else:assert dict(row,tag='V')==prev,row['key']
    if row['want']=='1':assert row['actual']=='supported'
    if row['path']==prev['path']:assert row['calls']==prev['calls']
    else:assert prev['path']=='BP'and int(row['calls'])-int(prev['calls'])in ((2,)if row['path']=='BX'else (-2,-3))
passed101(side,job,work,reads,{f.name:bsha(f.read_bytes())for f in work.glob('fresh-worlds.*')})
```

### collect

```python
out=BUILD/'out'
jobs='rLhist98 rLpreserve98 rLkeepoldpair97 rLkeepowners97 rLkeepmix97 rLkeepgrammaragain97 rLkeepnovelagain97 rLkeepresid97 independent journeys challenge novel fresh authority direct cancellation test-orders test-boundary flips scope swaps dialects hint-visits other-visits challenge-stops catalog-stops stores defaults wire modes response replies names offers late lifetimes schedule limits inventory schema fresh-worlds epochs'.split()
assert len(set(jobs))==len(jobs)==42
visits='independent journeys challenge novel fresh authority direct cancellation test-orders test-boundary flips scope swaps dialects hint-visits other-visits challenge-stops catalog-stops'.split()
pair={};orders={}
for side in ('source','distribution'):
    folder=TEMP/'physical'/side
    reports={}
    for job in jobs:
        path=folder/job
        proof=bget(path/'pass.json')
        assert proof['artifact']==PIN and proof['loads'] and proof['side']==side and proof['job']==job
        for n,d in proof['data'].items():
            f=path/'decimal'/n if job in visits else path/n
            assert bsha(f.read_bytes())==d,(side,job,n)
            if job in visits:
                order=[(r['tag'],r['key'])for r in csv.DictReader(f.open())]
                assert orders.setdefault(job,order)==order
        reports[job]=proof
    pair[side]=reports
    timing=bget(TEMP/'physical/source/timing'/(side+'.json'))
    bput(out/('timing-'+side+'.json'),timing)
    assert len(timing['summary'])==6 and all(v['ok']for v in timing['summary'].values())
for job in jobs:
    left,right=[pair[t][job]for t in ('source','distribution')]
    assert dict(left,side=right['side'])==right,job
bput(out/'physical.json',pair)
bput(out/'order.json',orders)
folder=TEMP/'physical/source'
for job,names in [('fresh-worlds',['fresh-worlds.csv','fresh-worlds.json']),('epochs',['epochs.csv']),('limits',['limits.json']),('inventory',['mapping.json','graph.json','fields.csv','impact.json','links.csv','mro.csv','bindings.csv']),('rLhist98',['candidate-rLhist98.json','proof-ABDK.json']),('rLkeepresid97',['candidate-rLkeepresid97.json'])]:
    for k in names:
        b=(folder/job/k).read_bytes()
        if len(b)>400000:(out/(k+'.xz')).write_bytes(lzma.compress(b,preset=2))
        else:(out/k).write_bytes(b)
soc={}
exec(trial['metrics'].replace("{'V','AB','ABDK','ABGK'}","{'V','ABDK'}"),soc)
def report(name):
    return list(csv.DictReader((folder/name/'decimal'/(name+'.csv')).open()))
matrix,detail=soc['summarize99'](report)
assert len(matrix)==36 and len(detail)==7024
for d in matrix:
    assert {k:str(v)for k,v in d.items()}in list(csv.DictReader(io.StringIO(bref('transitions.csv').decode())))
bput(out/'results.json',matrix)
print(len(pair),len(jobs),len(detail),'verified')
```

### verify

```python
import statistics
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
out=BUILD/'out'
gate=bget(out/'gate.json')
assert gate['artifact_sha256']==PIN and gate['ok'] and gate['compared']>=545
if archive.exists():
    assert archive.read_bytes()==target
    meta=bget(archive.with_suffix('.json'))
    assert meta['artifact']==dict(bytes=len(target),sha256=PIN)
    assert not meta['paid_evaluations']and not meta['submissions']
    assert target==bgit(meta['build_commit'],dist)
    check=bget(F/'dist/gate-v101.json')
    assert check['ok']and check['compared']>=gate['compared']and check['artifact_sha256']==PIN
else:assert target==source.read_bytes()==dist.read_bytes()
doc=(BUILD/'replay.md').read_bytes()
for k,v in bcells(doc).items():compile(v,k,'exec')
physical=bget(out/'physical.json')
jobs=set('rLhist98 rLpreserve98 rLkeepoldpair97 rLkeepowners97 rLkeepmix97 rLkeepgrammaragain97 rLkeepnovelagain97 rLkeepresid97 independent journeys challenge novel fresh authority direct cancellation test-orders test-boundary flips scope swaps dialects hint-visits other-visits challenge-stops catalog-stops stores defaults wire modes response replies names offers late lifetimes schedule limits inventory schema fresh-worlds epochs'.split())
for side in ('source','distribution'):
    scan=bget(out/('origin-'+side+'.json'))
    assert scan['static_checks_pass']and scan['sha256']==PIN and scan['team']['comparisons']>=235 and not scan['team']['unique_unexplained_matches']
    t=bget(out/('timing-'+side+'.json'))
    assert len(t['runs'])==3 and len(t['summary'])==6
    for name,row in t['summary'].items():
        med={k:statistics.median(sum([r[name]['ns'][k]for r in t['runs']],[]))for k in ('V','L')}
        extra=med['L']-med['V']
        assert row['medians']==med and row['extra']==extra and row['ok'] and extra<=.1*med['V']and(not row['wide']or extra<=6000000)
        assert all(t['control'][name]['output']==r[name]['output']for r in t['runs'])
    assert set(physical[side])==jobs
    for job,p in physical[side].items():
        assert p['artifact']==PIN and p['side']==side and p['job']==job and p['loads']>=1 and p['data']
        assert p==dict(physical['source'][job],side=side)
        for k,d in p['data'].items():
            if job=='schema':
                prev=json.loads(bgit(PC,L/'v99-plan/out/verified.json'))['files']
                b=bgit(PC,L/'v99-plan/out'/(k if k in prev else k+'.xz'))
                assert bsha(b if k in prev else lzma.decompress(b))==d
                continue
            if job in ('epochs','fresh-worlds')or k=='mapping.json':
                f=out/k
                b=f.read_bytes()if f.exists()else lzma.decompress((out/(k+'.xz')).read_bytes())
                assert bsha(b)==d
                if k=='mapping.json':assert json.loads(b)=={'ABDK':json.loads(bref(k))['ABDK']}
                continue
            b=bref(k)
            if bsha(b)==d:continue
            assert k.endswith('.csv'),(k,d)
            rows=list(csv.DictReader(io.StringIO(b.decode())))
            assert {'V','ABDK'}<={r['tag']for r in rows}
            w=io.StringIO()
            wr=csv.DictWriter(w,fieldnames=rows[0],lineterminator='\n')
            wr.writeheader()
            filtered=[r for r in rows if r['tag']in ('V','ABDK')]
            order=bget(out/'order.json')
            if job in order:
                by={(r['tag'],r['key']):r for r in filtered}
                seq=[tuple(i)for i in order[job]]
                assert set(seq)==by.keys()and len(seq)==len(by)==len(filtered)
                filtered=[by[i]for i in seq]
            wr.writerows(filtered)
            assert bsha(w.getvalue().encode())==d,(job,k,d)
results=bget(out/'results.json')
assert len(results)==36
for r in results:assert {k:str(v)for k,v in r.items()}in list(csv.DictReader(io.StringIO(bref('transitions.csv').decode())))
for t in ('V','ABDK'):
    arm=[r for r in results if r['tag']==t and not r['group'].endswith('-stops')]
    totals={k:sum(r[k]for r in arm)for k in arm[0]if k not in ('group','tag')}
    assert totals==verified['counts'][t]
assert len(bget(out/'candidate-rLhist98.json')['results']['L-retained-L.json']['content'])==12
assert bget(out/'graph.json')['bindings']==676 and len(bget(out/'graph.json')['changes'])==9
limits=bget(out/'limits.json')
assert len(limits['V'])==76 and limits['V']==limits['ABDK']
fresh=bget(out/'fresh-worlds.json')
pairs=list(csv.DictReader(io.StringIO(lzma.decompress((out/'fresh-worlds.csv.xz').read_bytes()).decode())))
assert len(pairs)==384 and len({(r['key'],r['tag'])for r in pairs})==384
assert all(r['closed']=='True'and r['contacts']=='0'for r in pairs)
for t in ('V','ABDK'):
    a=[r for r in pairs if r['tag']==t]
    totals=collections.Counter(r['actual']for r in a)
    totals.update(n=len(a),closed=len(a),contacts=0,edits=sum(r['path'].count('B')for r in a),calls=sum(int(r['calls'])for r in a))
    assert dict(totals)==fresh[t]
    assert totals['supported']==72
def datafile(k):
    f=out/k
    return f.read_bytes()if f.is_file()else lzma.decompress((out/(k+'.xz')).read_bytes())
events=list(csv.DictReader(io.StringIO(datafile('epochs.csv').decode())))
idx={(r['tag'],r['key']):r for r in events}
assert len(idx)==len(events)==864
for r in events:
    if r['tag']!='ABDK':continue
    a=idx['V',r['key']]
    assert r['order']=='False'or a['order']=='True'
    if r['phase']=='exhausted':assert r['sent']=='False'
    if r['mode']=='shared-exit':assert r['sent']==a['sent']
    if r['phase']=='renew'and r['topic']=='order':assert r['order']==a['order']
    if r['formal']=='True'or r['topic']=='other'or r['shape']not in ('plain','alt'):assert dict(r,tag='V')==a
    if r['topic']=='order'and r['shape']in ('plain','alt')and r['phase']in ('same','before','last'):assert r['order']=='False'
report=dict(source=SC,decision=PC,identity=dict(bytes=len(target),sha256=PIN),compared=gate['compared'],recipe=bsha(doc),jobs=len(jobs),visits=verified['counts']['ABDK'],additional=fresh['ABDK'],release='hold',files={f.name:bsha(f.read_bytes())for f in sorted(out.iterdir())if f.name!='verified.json'})
if '--initial'in sys.argv:bput(out/'verified.json',report)
assert bget(out/'verified.json')==report
print('verified',PIN,len(jobs),gate['compared'],report['additional'])
```

### runner

```python
from pathlib import Path
import re,sys,subprocess
here=Path('forks/fork_4/analysis/v101-build')
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",(here/'replay.md').read_text(),re.S|re.M))
s=sys.argv[1]
for job in sys.argv[2:]:
    if job=='--initial':continue
    k='history'if job.startswith('rL')else job.replace('-','_')if job in ('verify','collect','timing','schema','inventory','fresh-worlds','epochs')else 'physical'
    argv=[s,job.replace('_','-')]if k not in ('verify','collect','timing')else ['--initial']if '--initial'in sys.argv else []
    subprocess.run([sys.executable,'-IB','-',*argv],input=(cells['common']+'\n'+cells[k]+'\n').encode(),check=True)
```

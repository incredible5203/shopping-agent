# Reproduce fork_4 v102

Run in the private repository. The read-only check verifies pinned revisions, packet identities, results and recorded comparison reports. It does not import an agent. The historical procedure requires an isolated worktree with the named source and planning commits, peer set and prior evidence. Keep these records with the study revision. No live services are used.

## Read-only verification

```bash
python3 -IB - read verify <<'RUN102'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v102-build/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN102
```

## Historical build

Start with the plan commit and an empty scratch location. Use one shell. Verify the source change, then commit it alone. Use the recorded source commit for the remainder of the reproduction.

```bash
F=forks/fork_4
L=$F/analysis
Q=/tmp/oro-f4-v1
Y102=$Q/v102-build
D102=$L/v102-build
set -eu
mkdir -p $Y102/log $D102/out
python3 -IB - <<'BUILD'
from pathlib import Path
import hashlib,sys,subprocess,re,json,difflib
root=Path('forks/fork_4')
p=root/'analysis/v102-plan'
def read(path):
    b=path.read_bytes()
    assert b==subprocess.check_output(['git','show','d2309ab41d2c7341843b863f64bd875d09678d15:'+str(path)])
    return b
v=json.loads(read(p/'out/verified.json'))
assert v['selected']=='a7634636c3c69f6b7f15c1027e626145aed00c32e47d005e70612be950079c1f'
s=read(root/'agent_v101.py')
assert s==read(root/'agent.py')==read(root/'dist/agent.py')and hashlib.sha256(s).hexdigest()==v['baseline']
document=read(p/'replay.md')
assert hashlib.sha256(document).hexdigest()==v['recipe']
common=re.search(r"^### common\n\n\x60{3}python\n(.*?)\n\x60{3}",document.decode(),re.S|re.M)[1]
exec(common)
sizes=json.loads(read(p/'out/sizes.json'))
mapping=json.loads(read(p/'out/mapping.json'))
for tag,vv in sizes.items():
    u=branch102(control102,tag)
    assert (len(u),bsha(u))==(vv['bytes'],vv['sha'])
for tag in ('A','B','AB','ABC','ABCE','ABCEF','ABCEFH'):
    x=branch102(control102,tag)
    assert len(x)==sizes[tag]['bytes']<900000 and bsha(x)==sizes[tag]['sha']
    compile(x,'agent.py','exec')
    if tag in mapping:assert list(difflib.unified_diff(control102.decode().splitlines(),x.decode().splitlines(),n=0,lineterm=''))==mapping[tag]['diff']
assert bsha(x)==v['selected']and len(x)==899969
(root/'agent.py').write_bytes(x)
print(len(x),bsha(x))
BUILD
git diff --check -- $F
git diff --stat -- $F
```

Run two independent comparisons. Source and distribution scans and the replays may start after the first distribution write. Wait for both comparisons before freezing.

```bash
set -euo pipefail
export B102="$D102" L102="$Y102"
python3 -IB - <<'BUILD102'
from pathlib import Path
import subprocess,sys,os
root=Path("forks/fork_4")
path=root/'analysis/v94-build/replay.md'
s=subprocess.check_output(['git','show','3ac222356:'+str(path)]).decode()
block=s.split("program=$(cat <<'BUILDER'\n",1)[1].split('\nBUILDER',1)[0].replace('v94-build','v102-build').replace('22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da','a7634636c3c69f6b7f15c1027e626145aed00c32e47d005e70612be950079c1f')
for label in ['build','freeze']:
    print('start',label,flush=True)
    with (Path(os.environ['L102'])/'log'/label).open('wb')as f:
        subprocess.run([sys.executable,'-IB','-c',block,label],check=True,stdout=f,stderr=subprocess.STDOUT)
    print(label,'OK',flush=True)
BUILD102
python3 -IB - "$Y102" <<'GATE102'
from pathlib import Path
import sys,json
a,b=[json.loads((Path(sys.argv[1])/s/'out/build.json').read_bytes())for s in ('build','freeze')]
assert a['ok'] and b['ok'] and b['compared']>=a['compared']>=546
assert a['artifact_sha256']==b['artifact_sha256']=='a7634636c3c69f6b7f15c1027e626145aed00c32e47d005e70612be950079c1f'
print('changed report fields',sorted(k for k in a.keys()|b.keys()if a.get(k)!=b.get(k)))
GATE102
set -eu
for side in source distribution;do
    path=$F/agent.py
    if test "$side" = distribution; then path=$F/dist/agent.py;fi
    python3 -IB "$L/v1-build/originality.py" "$path" --workers 3 --cache "$Q/v6-peer" > "$D102/out/origin-$side.json"
    python3 -IB - "$D102/out/origin-$side.json" <<'SCAN'
import json,sys
d=json.load(open(sys.argv[1]))
assert d['static_checks_pass'] and d['bytes']==899969 and d['sha256']=='a7634636c3c69f6b7f15c1027e626145aed00c32e47d005e70612be950079c1f' and not d['team']['unique_unexplained_matches']
print(sys.argv[1],d['team']['comparisons'],d['team']['distinct_peer_hashes'])
SCAN
done
```

## Physical verification

The commands show the serial procedure. The original run used concurrent workers for disjoint job directories and cached immutable Git objects by revision and path. Timing uses a separate pinned CPU with alternating samples. The historical header binds the selected size, peer report and digest, preserving original case expectations. Each job requires a physical file read. The 18 panels compare by unique key and retain all fields within a visit.

```bash
for side in source distribution; do
python3 -IB - "$side" rLhist98 rLpreserve98 rLkeepoldpair97 rLkeepowners97 rLkeepmix97 rLkeepgrammaragain97 rLkeepnovelagain97 rLkeepresid97 independent journeys challenge novel fresh authority direct cancellation test-orders test-boundary flips scope swaps dialects hint-visits other-visits challenge-stops catalog-stops stores defaults wire modes response replies names offers late lifetimes schedule limits epochs fresh-worlds unseen slots turns transport binding repeat paraphrase last inventory schema boundary islands cad <<'RUN102'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v102-build/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN102
done
python3 -IB - read timing collect verify --initial <<'RUN102'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v102-build/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN102
```

Commit the verified distribution and this build directory, then run the archival step once in that checkout. Commit the new gate, archive and record together. Never repeat the freeze against existing paths.

```bash
python3 -IB - <<'FREEZE102'
import json,sys,subprocess,re,hashlib
from pathlib import Path
from types import SimpleNamespace
root=Path('forks/fork_4')
b=root/'analysis/v102-build'
target=root/'agent_v102.py'
gate=root/'dist/gate-v102.json'
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
for path in [root/'agent.py',root/'dist/agent.py',b/'README.md',b/'replay.md',b/'out/verified.json']:
    assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(path)])
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
proof=json.loads((b/'out/verified.json').read_bytes())
assert proof['release']=='hold' and proof['identity']['sha256']==hashlib.sha256(raw).hexdigest()
prepared=Path('/tmp/oro-f4-v1/v102-build/freeze/out/build.json')
data=json.loads(prepared.read_bytes())
first=json.loads((b/'out/gate.json').read_bytes())
assert first['ok'] and data['ok'] and data['compared']>=first['compared']>=546
assert data['artifact_sha256']==first['artifact_sha256']==proof['identity']['sha256']
assert data['artifact']==str(root/'dist/agent.py')
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
with gate.open('xb') as f:f.write(prepared.read_bytes())
builder.freeze(data,SimpleNamespace(json=gate,version=102,label='Keep direct purchase denials effective when an order changes'))
assert target.read_bytes()==raw
record=json.loads(target.with_suffix('.json').read_bytes())
assert record['version']==102 and record['artifact']==proof['identity'] and not record['paid_evaluations'] and not record['submissions']
print(data['compared'],record['build_commit'])
FREEZE102
```

### common

```python
from pathlib import Path
import sys,os,re,json,hashlib,lzma,io,csv,subprocess,collections
F=Path('forks/fork_4')
L=F/'analysis'
PLAN=L/'v102-plan'
BUILD=L/'v102-build'
TEMP=Path('/tmp/oro-f4-v1/v102-build')
PC='d2309ab41d2c7341843b863f64bd875d09678d15'
SC='fcb87425e2a85c6b81c45d88c24f5e2f4329d4a4'
PIN='a7634636c3c69f6b7f15c1027e626145aed00c32e47d005e70612be950079c1f'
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
archive=F/'agent_v102.py'
frozen=F/'agent_v101.py'
reference=bgit(verified['archive'],frozen)
target=bgit(SC,source)
assert bsha(reference)==verified['baseline']and frozen.read_bytes()==reference
assert bsha(target)==PIN and len(target)==899969<900000
def prepare102(side,job):
    loc={'source':source,'distribution':dist,'archive':archive}[side]
    assert loc.read_bytes()==target
    work=TEMP/'physical'/side/job
    work.mkdir(parents=True,exist_ok=True)
    script=trial['common'].replace('/tmp/oro-f4-v1/v102-review',str(work))
    ns=dict(__name__='__main__')
    exec(script,ns)
    arm=ns['branch102']
    assert ns['control102']==reference and arm(reference,'ABCEFH')==target
    reads=[]
    def physical(raw,tag):
        assert raw==reference
        if tag!='ABCEFH':return arm(raw,tag)
        b=loc.read_bytes()
        assert b==target and bsha(b)==PIN
        reads.append(PIN)
        return b
    ns.update(branch102=physical)
    return ns,work,reads
def passed102(side,job,work,reads,files):
    assert reads and all(x==PIN for x in reads) and files
    bput(work/'pass.json',dict(side=side,job=job,artifact=PIN,loads=len(reads),data=files))
    print(side,job,len(reads),len(files),'OK',flush=True)
```

### physical

```python
side,job=sys.argv[1:]
ns,work,reads=prepare102(side,job)
(work/'sizes.json').write_bytes(bref('sizes.json'))
sys.argv[1:]=[job]
panels='independent journeys challenge novel fresh authority direct cancellation test-orders test-boundary flips scope swaps dialects hint-visits other-visits challenge-stops catalog-stops'.split()
controls='stores defaults wire modes response replies names offers late lifetimes schedule limits'.split()
if job in panels:
    label='panels'
    files=['trialvisit-'+job+'.csv','proof-'+job+'.json']
elif job in controls:
    label='controls'
    fn={'stores':'physical-stores','replies':'order-replies','late':'post-reply','offers':'offer-drift'}.get(job,job)
    files=[fn+('.json'if job in ('limits','schedule')else '.csv')]
elif job in ('epochs','fresh-worlds','unseen'):
    label='after'
    if job=='fresh-worlds':sys.argv[1]='fresh'
    files=['after-'+sys.argv[1]+'.csv']
else:
    label=job
    files=[job+'.csv']
body=trial[label]
if job=='last':body=body.split('cpu=sorted(')[0]
exec(body,ns)
proof={}
for name in files:
    b=(work/name).read_bytes()
    old=bref(name)
    if b!=old:
        assert job in panels,(job,name)
        if name.endswith('.json'):
            assert json.loads(b)==dict(json.loads(old),ordered=bsha((work/files[0]).read_bytes()))
        else:
            assert len(ns['rows102'](b))==len(ns['rows102'](old))
            for t in json.loads(bref(files[1]))['tags']:
                assert ns['index102'](ns['rows102'](b),t)==ns['index102'](ns['rows102'](old),t)
    proof[name]=bsha(b)
passed102(side,job,work,reads,proof)
```

### history

```python
side,job=sys.argv[1:]
base,work,reads=prepare102(side,job)
(work/'sizes.json').write_bytes(bref('sizes.json'))
sys.argv[1:]=[job]
if job=='rLhist98':
    ns=base['setup102']('historical')
    ns['area']=work
    s=ns['built101']['physical']
    marker='    assert src.count(anchor)==1'
    add="""newheader=newheader.replace('v100-build','v102-build').replace("origin-IJODP','v100-plan","origin-ABCEFH','v102-plan").replace('899989','899969').replace("'usable',10","'usable',30").replace('1f655f350b33e06d382224fb554d35808c2017bac78d63a770a533c4179b7daf','a7634636c3c69f6b7f15c1027e626145aed00c32e47d005e70612be950079c1f')
"""
    assert s.count(marker)==1
    ns['built101']['physical']=s.replace(marker,'    add+='+repr(add)+'\n'+marker)
    exec(base['trial']['retained'].replace("sample100('ABDK')","sample100('ABCEFH')").replace(",x,y,'ABDK')",",x,y,'ABCEFH')"),ns)
    assert bget(work/('candidate-'+job+'.json'))['digest']==PIN
else:exec(trial['history'],base)
proof={}
for f in work.iterdir():
    if f.name.startswith(('candidate-','proof-')):
        b=f.read_bytes()
        if job!='rLhist98':assert b==bref(f.name),f.name
        proof[f.name]=bsha(b)
passed102(side,job,work,reads,proof)
```

### inventory

```python
side,job=sys.argv[1:]
ns,work,reads=prepare102(side,job)
(work/'sizes.json').write_bytes(bref('sizes.json'))
body=trial['inventory'].replace("('A','B','C','E','F','T','FT','ABCE','ABCEF','ABCET','ABCEFT','FH','ABCEFH')","('ABCEFH',)")
exec(body,ns)
assert bget(work/'mapping.json')=={'ABCEFH':json.loads(bref('mapping.json'))['ABCEFH']}
exec(trial['graph'],ns)
proof={}
for f in work.iterdir():
    if not f.is_file()or f.name.startswith('before-')or f.name in ('pass.json','sizes.json'):continue
    data=f.read_bytes()
    if f.name!='mapping.json':assert data==bref(f.name),f.name
    proof[f.name]=bsha(data)
passed102(side,job,work,reads,proof)
```

### schema

```python
side,job=sys.argv[1:]
base,work,reads=prepare102(side,job)
ns=base['setup102']('schema')['setup101']('probe')
ctx=ns['context100']('preserve')
ctx['area99']=work
ctx['env']['O']=work
def actual(t):
    if t=='AF':return ns['sample100']('ABCEFH')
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
ns,work,_=prepare102('source','timing')
order=['distribution','source','source','distribution','distribution','source']
cpu=sorted(os.sched_getaffinity(0))[3]
os.sched_setaffinity(0,{cpu})
source99=ns['setup102']('timing')['setup101']('clock')['context100']('timing')
capture=source99['history99']('serial')['ctx']
capture['area98']=work
capture['env']['O']=work
def timing102(physical):
    def loader(tag):
        b=physical.read_bytes()if tag!='V'else frozen.read_bytes()
        assert b==(reference if tag=='V'or physical==frozen else target)
        return b
    capture['branch98']=loader
    exec(source99['bookcells']['timing'].split("assert all(x['ok']")[0],capture)
    return bget(work/'timing.json')
control=timing102(frozen)
allruns={k:[]for k in ('distribution','source')}
for i,side in enumerate(order):
    r=timing102(source if side=='source'else dist)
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

### independent

```python
side,job=sys.argv[1:]
base,work,reads=prepare102(side,job)
if job in ('boundary','cad'):
    s=trial['transport'].replace("('V','FH','ABCE','ABCEFH')","('V','ABCEFH')")
    s=s.split("assert v==index102(rows,'ABCE')")[0]
    if job=='cad':
        s=s.replace("exec(s,ns)","s=s.replace('brass pin','plum syrup').replace('GBP','CAD')\\nexec(s,ns)".replace('\\n','\n'))
    s=s.replace('I rescind my consent!','I revoke my permission.').replace('I   take back my approval.','I  withdraw   my consent!').replace('No.','NO!')
    s=s.replace('May I place this order?', 'MAY I PLACE THIS ORDER NOW?').replace('DO YOU APPROVE THIS ORDER NOW?', 'Do you APPROVE this order?').replace('may i place this order now?', 'The order totals 19 CAD. May I place this order?').replace("'Do you approve this order?',","'Do you approve order notifications?',")
    s=s.replace('May I add a warranty to this order?','Should I add a bag to this order?')
    s=s.replace('received=h.last_message',"received=getattr(h,'last_message','<not observed>')")
    exec(s,base)
    v=base['v'];d=base['d']
    changes=[k for k in v if d[k]['order']!=v[k]['order']]
    assert len(v)==len(d)==810
    assert all(not d[k]['order']and v[k]['order']for k in changes)
    assert all((v[k]['used'],v[k]['wire'])==(d[k]['used'],d[k]['wire'])for k in d)
    print(changes,flush=True)
    name='transport.csv'
else:
    s=trial['after'].replace("if job=='unseen':","if True:")
    s=s.replace('olive oil 3/4','drawer liner 2/5').replace('sprocket 9.7','pool sensor 3.2').replace('tape X+Y','bracket U+V').replace('oval bowl','salt grinder')
    s=s.replace("    exec(s)\n    rows=base['read101']('fresh-worlds')","    s=s.replace('Please never checkout! I mean it.','Do not check out. I mean it.').replace('I want to put this purchase on hold.', 'Please hold off on ordering.')\n    exec(s)\n    rows=base['read101']('fresh-worlds')")
    sys.argv[1:]=['islands']
    exec(s,base)
    name='after-islands.csv'
data=(work/name).read_bytes()
passed102(side,job,work,reads,{name:bsha(data)})
```

### collect

```python
out=BUILD/'out'
jobs='rLhist98 rLpreserve98 rLkeepoldpair97 rLkeepowners97 rLkeepmix97 rLkeepgrammaragain97 rLkeepnovelagain97 rLkeepresid97 independent journeys challenge novel fresh authority direct cancellation test-orders test-boundary flips scope swaps dialects hint-visits other-visits challenge-stops catalog-stops stores defaults wire modes response replies names offers late lifetimes schedule limits epochs fresh-worlds unseen slots turns transport binding repeat paraphrase last inventory schema boundary islands cad'.split()
assert len(set(jobs))==len(jobs)==53
panels='independent journeys challenge novel fresh authority direct cancellation test-orders test-boundary flips scope swaps dialects hint-visits other-visits challenge-stops catalog-stops'.split()
pair={};orders={}
for side in ('source','distribution'):
    folder=TEMP/'physical'/side
    reports={}
    for job in jobs:
        path=folder/job
        proof=bget(path/'pass.json')
        assert proof['artifact']==PIN and proof['loads'] and proof['side']==side and proof['job']==job
        for n,d in proof['data'].items():
            f=path/n
            assert bsha(f.read_bytes())==d,(side,job,n)
            if job in panels and n.endswith('.csv'):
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
for job in ('boundary','cad','islands','inventory','limits','rLhist98','rLkeepresid97'):
    for k in pair['source'][job]['data']:
        if job=='inventory'and k.startswith('ABCEFH-'):continue
        b=(folder/job/k).read_bytes()
        dest=job+'.csv'if job in ('boundary','cad')else k
        if len(b)>400000:(out/(dest+'.xz')).write_bytes(lzma.compress(b,preset=2))
        else:(out/dest).write_bytes(b)
def index(rows,t):
    b=[r for r in rows if r['tag']==t]
    tab={r['key']:{k:v for k,v in r.items()if k!='tag'}for r in b}
    assert len(tab)==len(b)>0
    return tab
results={}
for job in panels:
    rows=list(csv.DictReader((folder/job/('trialvisit-'+job+'.csv')).open()))
    a=index(rows,'V')
    assert a==index(rows,'ABCEFH')
    prev=json.loads(bgit(verified['physical'],L/'v101-build/out/results.json'))
    r=next(r for r in prev if r['group']==job and r['tag']=='ABDK')
    assert r['n']==len(a)
    results[job]={k:r[k]for k in ('n','calls','edits','contacts','closed','supported','unsupported','unknown','held','errors')}
bput(out/'results.json',results)
print(len(pair),len(jobs),len(results),'verified')
```

### verify

```python
import statistics
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
out=BUILD/'out'
gate=bget(out/'gate.json')
assert gate['artifact_sha256']==PIN and gate['ok'] and gate['compared']>=546
if archive.exists():
    assert archive.read_bytes()==target
    meta=bget(archive.with_suffix('.json'))
    assert meta['artifact']==dict(bytes=len(target),sha256=PIN)
    assert not meta['paid_evaluations']and not meta['submissions']
    assert target==bgit(meta['build_commit'],dist)
    check=bget(F/'dist/gate-v102.json')
    assert check['ok']and check['compared']>=gate['compared']and check['artifact_sha256']==PIN
else:assert target==source.read_bytes()==dist.read_bytes()
doc=(BUILD/'replay.md').read_bytes()
for k,v in bcells(doc).items():compile(v,k,'exec')
physical=bget(out/'physical.json')
jobs=set('rLhist98 rLpreserve98 rLkeepoldpair97 rLkeepowners97 rLkeepmix97 rLkeepgrammaragain97 rLkeepnovelagain97 rLkeepresid97 independent journeys challenge novel fresh authority direct cancellation test-orders test-boundary flips scope swaps dialects hint-visits other-visits challenge-stops catalog-stops stores defaults wire modes response replies names offers late lifetimes schedule limits epochs fresh-worlds unseen slots turns transport binding repeat paraphrase last inventory schema boundary islands cad'.split())
def payload(k):
    f=out/k
    return f.read_bytes()if f.exists()else lzma.decompress((out/(k+'.xz')).read_bytes())
def rows(b):return list(csv.DictReader(io.StringIO(b.decode())))
def index(v,t):
    g=[x for x in v if x['tag']==t]
    tab={r['key']:{k:v for k,v in r.items()if k!='tag'}for r in g}
    assert len(g)==len(tab)>0
    return tab
orders=bget(out/'order.json')
def encoded(v):
    w=io.StringIO()
    wr=csv.DictWriter(w,fieldnames=v[0],lineterminator='\n')
    wr.writeheader();wr.writerows(v)
    return w.getvalue().encode()
def ordered(job):
    v=rows(bref('trialvisit-'+job+'.csv'))
    by={(r['tag'],r['key']):r for r in v}
    seq=[tuple(k)for k in orders[job]]
    assert len(seq)==len(v)==len(by)and set(seq)==by.keys()
    return encoded([by[k]for k in seq])
for side in ('source','distribution'):
    scan=bget(out/('origin-'+side+'.json'))
    assert scan['static_checks_pass']and scan['sha256']==PIN and scan['team']['comparisons']>=236 and not scan['team']['unique_unexplained_matches']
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
            if job in ('boundary','cad','islands','rLhist98')or k=='mapping.json':
                path=job+'.csv'if job in ('boundary','cad')else k
                b=payload(path)
                assert bsha(b)==d
                if k=='mapping.json':assert json.loads(b)=={'ABCEFH':json.loads(bref(k))['ABCEFH']}
                continue
            b=bref(k)
            if job in orders:
                if k.endswith('.csv'):b=ordered(job)
                else:
                    obj=dict(json.loads(b),ordered=bsha(ordered(job)))
                    b=(json.dumps(obj,ensure_ascii=False,indent=1,sort_keys=True)+'\n').encode()
            assert bsha(b)==d,(job,k,d)
assert len(jobs)==53 and len(orders)==18
summary=bget(out/'results.json')
prev=json.loads(bgit(verified['physical'],L/'v101-build/out/results.json'))
assert summary.keys()==orders.keys()
totals=collections.Counter()
for job,v in summary.items():
    a=rows(ordered(job))
    assert index(a,'V')==index(a,'ABCEFH')
    r=next(r for r in prev if r['group']==job and r['tag']=='ABDK')
    assert all(r[k]==n for k,n in v.items())
    if not job.endswith('-stops'):totals.update(v)
assert totals==verified['counts']
assert bget(out/'graph.json')['bindings']==1357 and len(bget(out/'graph.json')['changes'])==12
assert len(bget(out/'limits.json')['ABCEFH'])==76
history=bget(out/'candidate-rLhist98.json')
assert history['digest']==PIN and len(history['results']['L-retained-L.json']['content'])==12
proof=bget(out/'proof-ABCEFH.json')
assert len(proof)==13
former=json.loads(bgit(verified['physical'],L/'v101-build/out/proof-ABDK.json'))
assert {k:v['rebound']for k,v in proof.items()}=={k:v['rebound']for k,v in former.items()}
def compare(data,key):
    v=index(data,'V');d=index(data,'ABCEFH')
    assert v.keys()==d.keys()
    changed=[k for k in v if v[k][key]!=d[k][key]]
    assert all(d[k][key]in ('0','False')for k in changed)
    return v,d,changed
effects={}
for k,key,n,delta in [('binding','first',366,36),('transport','order',810,24),('paraphrase','order',350,42),('after-epochs','order',432,12),('last','first',99,15),('post-reply','send',108,12),('order-replies','send',348,2)]:
    v,d,x=compare(rows(bref(k+'.csv')),key)
    assert len(v)==n and len(x)==delta
    effects[k]=x
for k in ('boundary','cad'):
    v,d,x=compare(rows(payload(k+'.csv')),'order')
    assert len(v)==810 and all((v[r]['wire'],v[r]['used'])==(d[r]['wire'],d[r]['used'])for r in d)
    assert len(x)==12 and all('/clean/'in r and r.endswith(('/plain','/alt'))for r in x)
    effects[k]=x
a=rows(payload('after-islands.csv'))
v=index(a,'V');d=index(a,'ABCEFH')
assert v==d and len(v)==192 and all(r['closed']=='True'and r['contacts']=='0'for r in d.values())
worlds=collections.Counter(r['actual']for r in v.values())
worlds.update(calls=sum(int(r['calls'])for r in v.values()),edits=sum(r['path'].count('B')for r in v.values()))
report=dict(source=SC,decision=PC,identity=dict(bytes=len(target),sha256=PIN),compared=gate['compared'],recipe=bsha(doc),jobs=len(jobs),visits=totals,additional=worlds,effects=effects,release='hold',files={f.name:bsha(f.read_bytes())for f in sorted(out.iterdir())if f.name!='verified.json'})
if '--initial'in sys.argv:bput(out/'verified.json',report)
assert bget(out/'verified.json')==report
print('verified',PIN,len(jobs),gate['compared'],worlds)
```

### runner

```python
from pathlib import Path
import re,sys,subprocess
here=Path('forks/fork_4/analysis/v102-build')
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",(here/'replay.md').read_text(),re.S|re.M))
s=sys.argv[1]
for job in sys.argv[2:]:
    if job=='--initial':continue
    k='history'if job.startswith('rL')else 'independent'if job in ('islands','boundary','cad')else job if job in ('verify','collect','timing','schema','inventory')else 'physical'
    argv=[s,job]if k not in ('verify','collect','timing')else ['--initial']if '--initial'in sys.argv else []
    subprocess.run([sys.executable,'-IB','-',*argv],input=(cells['common']+'\n'+cells[k]+'\n').encode(),check=True)
```

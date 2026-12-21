# Reproducing the v88 build and archive

Run from the private ORO Git root with Bash, isolated Python 3.12 and the pinned fixture and peer caches. Use an isolated copy of the build revision with a fresh `/tmp/oro-f4-v1/v88-build` area. The first step assumes both mutable files contain the frozen v87 bytes and that v88 has not been archived. Keep the recipes and the earlier Git objects available. To inspect an existing freeze use only the read-only verification block with the matching working files. The archive step is a historical record of this local freeze.

## Installation

```bash
python3 -IB - <<'SETUP88'
from pathlib import Path
import hashlib,sys,subprocess,re,json
f=Path('forks/fork_4')
p=f/'analysis/v88-plan'
src=f/'agent.py'
base=(f/'agent_v87.py').read_bytes()
assert __debug__ and sys.version_info[:2]==(3,12) and src.read_bytes()==base==(f/'dist/agent.py').read_bytes()
assert not any((f/name).exists() for name in ('agent_v88.py','agent_v88.json','dist/gate-v88.json'))
rev='c95ffb8271986d18cd710d1cd2ac4b1b00b3b2e0'
def pinned(path):
    raw=path.read_bytes()
    assert raw==subprocess.check_output(['git','show',rev+':'+str(path)])
    return raw
doc=pinned(p/'replay.md')
manifest=json.loads(pinned(p/'out/verified.json'))
assert hashlib.sha256(doc).hexdigest()==manifest['recipe']
assert hashlib.sha256(base).hexdigest()=='ca00f47b65944771af36715f35eb35d633943d5f2d0a22a670c5770bcb2dc8ca'
for name,digest in manifest['evidence'].items():assert hashlib.sha256((p/'out'/name).read_bytes()).hexdigest()==digest
assert manifest['trial']=='ABUOKZY' and manifest['candidate']['sha']=='bcfbd3d0d97e4c927a19e2e50fe6cfc3ab19eec9c790b1d7c08c9c1b4ca482bd'
g={}
exec(doc.decode().split('### common\n\n```python\n',1)[1].split('\n```',1)[0],g)
target=g['trial']('ABUOKZY')
assert manifest['candidate']['sha']==hashlib.sha256(target).hexdigest() and len(target)==manifest['candidate']['size']
assert hashlib.sha256(target).hexdigest()=='bcfbd3d0d97e4c927a19e2e50fe6cfc3ab19eec9c790b1d7c08c9c1b4ca482bd' and len(target.decode().encode())==899989<900000
assert json.loads((p/'out/search.json').read_bytes())['changed']==['CartGate.grants']
assert len(base.splitlines())==16698 and len(target.splitlines())==16699
assert base.split(b'  def grants(')[0]==target.split(b'  def grants(')[0]
assert base.split(b'  def grouped_reply(')[1]==target.split(b'  def grouped_reply(')[1]
assert base==pinned(f/'agent_v87.py') and manifest['control']['sha256']==hashlib.sha256(base).hexdigest()
compile(target,str(src),'exec')
assert src.read_bytes()==base
src.write_bytes(target)
print(len(target),hashlib.sha256(target).hexdigest())
SETUP88
```

Commit the source on its own. The revision for this build is `0ee7c24e05e681ce36f7388a399761bfbc7e356e`.

## Distribution and local peer checks

```bash
mkdir -p forks/fork_4/analysis/v88-build/out
set -euo pipefail
F=forks/fork_4
A=$F/agent.py
L=$F/analysis
B=$L/v88-build
test "$(sha256sum "$A" | cut -d' ' -f1)" = bcfbd3d0d97e4c927a19e2e50fe6cfc3ab19eec9c790b1d7c08c9c1b4ca482bd
cmp "$F/dist/agent.py" "$F/agent_v87.py"
cp "$A" "$F/dist/agent.py"
ids=()
for label in source distribution; do
    path=$F/agent.py
    if [ "$label" = distribution ]; then path=$F/dist/agent.py; fi
    test "$(wc -c < "$path")" = 899989
    python3 -IB "$L/v1-build/originality.py" "$path" --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$B/out/origin-$label.json" &
    ids+=("$!")
done
for pid in "${ids[@]}";do wait "$pid";done
python3 -IB - <<'PY'
import json
from pathlib import Path
w=Path('forks/fork_4/analysis/v88-build/out')
for key in ('source','distribution'):
 d=json.loads((w/f'origin-{key}.json').read_bytes());t=d['team']
 assert d['static_checks_pass'] and d['bytes']==899989 and d['sha256']=='bcfbd3d0d97e4c927a19e2e50fe6cfc3ab19eec9c790b1d7c08c9c1b4ca482bd' and t['comparisons']>=221 and not t['unique_unexplained_matches']
 print(key,t['comparisons'],t['distinct_peer_hashes'])
PY
```

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v88-build'
lab=Path('/tmp/oro-f4-v1/v88-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='bcfbd3d0d97e4c927a19e2e50fe6cfc3ab19eec9c790b1d7c08c9c1b4ca482bd'
    assert raw==prior.committed('HEAD',root/'agent.py') and len(raw)<900000
    prior.PIN=hashlib.sha256(raw).hexdigest()
    return raw.decode()
import marshal,tempfile
from concurrent.futures import ProcessPoolExecutor
def store_features(path):
    import gc
    gc.disable()
    try:before,fp=controls29.stable_peer(path)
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
    def __init__(self,max_workers):super().__init__(max_workers=7)
    def submit(self,fn,*args,**kw):
        assert fn is controls29.stable_peer
        return Stored(super().submit(store_features,*args,**kw))
with tempfile.TemporaryDirectory(dir=stage) as cache,patch.multiple(prior,HERE=stage,actual=actual,fingerprint=controls29.stable_peer,ProcessPoolExecutor=Pool):
    prior.run()
assert actual(root/'agent.py')==actual(root/'dist/agent.py')
g=json.loads((stage/'out/build.json').read_bytes())
assert g['ok'] and g['artifact_sha256']==hashlib.sha256((root/'agent.py').read_bytes()).hexdigest()
if stage.name=='build':
    (b/'out').mkdir(exist_ok=True,parents=True)
    (b/'out/gate.json').write_bytes((stage/'out/build.json').read_bytes())
print(g['compared'],g['similarity_worst_unpublished'])
BUILDER
)

python3 -IB -c "$program" build
```

## Historical environment

The following loader also supplies the physical actor and history checks. Execute the following shell blocks in the same shell.

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
Z=$L/v59-build
X=$L/v88-build
Y=$L/v68-plan
E=/tmp/oro-f4-v1/v88-build
W=/tmp/oro-f4-v1/v59-build
Q=/tmp/oro-f4-v1/v59-plan
U=/tmp/oro-f4-v1/v68-plan
export Q W U E FREEZE59=c6a956ed704ace1adfb85dac81f6ab272b1c11d2
mkdir -p "$E" "$X/out"
section63() {
    python3 -IB - "forks/fork_4/analysis/v59-build/replay.md" "$1" <<'SECTION63'
import re,sys,pathlib,subprocess
path=pathlib.Path(sys.argv[1])
s=path.read_bytes()
assert s==subprocess.check_output(['git','show','c6a956ed704ace1adfb85dac81f6ab272b1c11d2:'+str(path)])
n=int(sys.argv[2])
part=re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",s.decode(),re.S)[n]
assert n in (2,3,4,5,9)
part=part.replace("v59-build","v88-build").replace("898817","899989").replace("'usable',1182","'usable',10").replace('d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336','bcfbd3d0d97e4c927a19e2e50fe6cfc3ab19eec9c790b1d7c08c9c1b4ca482bd')
if n==2:
    part=part.replace("assert not found['introduced_state'] and not found['added']", """assert found['introduced_state']==['paid_at','paid_echo','paid_now','pause_quote','pause_subject','sale_ok'] and found['added']==['CartGate.single_duty']""")
    part=part.replace("def checked59(k):return out(k,'v59-plan')","def checked59(k):return rebind69(out(k.replace('-DV','-DOS'),'v68-plan'))")
    part=part.replace("assert tested59('gate')['ok'] and tested59('gate')['artifact_sha256']==pin","""def rebind69(x):
    if type(x)==list:return [rebind69(r) for r in x]
    if type(x)==dict:
        u={k:rebind69(r) for k,r in x.items()}
        if u.get('sha256')==pin and u.get('bytes')==899991:u['bytes']=899989
        return u
    return pin if x=='dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce' else x
assert out('origin-ABUOKZY','v88-plan')['static_checks_pass'] and out('origin-ABUOKZY','v88-plan')['sha256']==pin
for label60 in files:
    report60=tested59('origin-'+label60)
    assert report60['sha256']==pin and report60['static_checks_pass'] and not report60['team']['unique_unexplained_matches']""")
if n==9:
    part=part.replace("base=v.c.FORK/'agent_v58.py'","base=v.c.FORK/'agent_v87.py'").replace("pin if k!='base' else previous","pin if k!='base' else 'ca00f47b65944771af36715f35eb35d633943d5f2d0a22a670c5770bcb2dc8ca'").replace('return dict(control=previous,','return dict(control="ca00f47b65944771af36715f35eb35d633943d5f2d0a22a670c5770bcb2dc8ca",')
print(part)
SECTION63
}
eval "$(section63 2)"
loader=${loader/"extra='view_due approved_scope"/"extra='paid_at paid_echo paid_now pause_quote pause_subject sale_ok view_due approved_scope"}
export loader
```

## Historical controls

Run the two remaining components of the receipt checks, the integrated and direct dispatch replay and the older fixed-format comparisons. The 191 jobs include bounded repeated offer and group checks. Timing samples and values dependent on locally available peers are recorded separately.

```bash
(
eval "$(section63 4 | sed -n '/^proof59=/,/^\$proof59"/p')"
eval "$(section59 10 | sed 's/^for job in .*;do/for job in RECEIPTS SEQUENCE28;do/;s/in base source distribution;do/in source distribution;do/g')"
)
(
eval "$(section63 4 | sed '/^proof59=/,$d')"$'\n)'
)
(
eval "$(section63 4 | sed -n '/^proof59=/,/^\$proof59"/p')"
eval "$(section59 8)"
)
eval "$(section63 3 | sed 's/xargs -P 9/xargs -P 5/')"
eval "$(section63 9 | sed -n '30,99p')"
rebuild_kept=$(cat <<'MATRIX69'
def retained69(rows,base_records,previous,pin,read22,hash_row):
    import copy
    rows=copy.deepcopy(rows)
    def tagged(x,old,new,size):
        if type(x)==list:return [tagged(v,old,new,size) for v in x]
        if type(x)==dict:
            r={tagged(k,old,new,size):tagged(v,old,new,size) for k,v in x.items()}
            if x.get('sha256')==old:
                for k,n in [('bytes',size),('usable',899999-size)]:
                    if k in r:r[k]=n
            return r
        if x==old:return new
        return 'F' if x=='OTPRADLHVY' else x
    assert len(rows)==180
    proofs={}
    for key,r in rows.items():
        if not key.startswith('matrix:kept-'):continue
        original=base_records[key]
        assert original['sha256']==previous and hash_row(original)==r['digest']
        wanted=tagged(original,previous,pin,899989)
        if 'result_sha256' in wanted:
            if wanted['identical']:
                template=read22(key.split(':kept-')[1])
                before=tagged(template,wanted['control'],previous,899991)
                after=tagged(template,wanted['control'],pin,899989)
            else:
                before,after=original['trial'],wanted['trial']
            assert hash_row(before)==original['result_sha256'],key
            wanted['result_sha256']=hash_row(after)
        proofs[key]=wanted
        r['digest']=hash_row(wanted)
    assert len(proofs)==34
    return rows,proofs
prior59=checked59
def checked59(k):
    if k!='retained-DV':return prior59(k)
    if not hasattr(checked59,'bound'):
        past=out('controls-source','v76-build')
        old='b5172a446d78e609002d37b513f277a28abc0843f5b4185bd15d003c97ead7eb'
        keys=set(prior59(k))
        rows,proofs=retained69({key:r for key,r in out('jobs-source','v76-build').items() if key in keys},past,old,pin,lambda name:out(name,'v22-plan'),digest)
        for label in files:
            for job,record in proofs.items():
                assert json.loads((v.LAB/label/job/'evidence.json').read_bytes())==record,(label,job)
        checked59.bound=rows
    return checked59.bound
MATRIX69
)
common="$common
$rebuild_kept"
export common
eval "$(section63 9 | sed -n '1,28p')"
eval "$(section63 9 | sed -n '/^measure58 .*COUNTS59/,$p')"
```

The first distribution batch stopped during the historical PR comparison for stock endings. The [original diagnostic and three clean repetitions](out/endings-repeat.json) are retained from this run. To repeat that comparison after loading the historical environment, run the following in a disposable build area. The ordinary historical block includes the same comparison once per file. On a new reproduction keep the archived incident record as a fixed input to the measurement manifest.

```bash
for label in distribution source distribution;do
 measure58 "$label" matrix:kept-endings <<< "$loader"
done
```

After the three repeats, the resumed run required a complete observation for every non-timing job on both files. It then used the original timing and assembly steps. A failure during any new reproduction requires investigation before acceptance.

Run the [physical checks](properties.md) and [independent merchant scenarios](challenge.md) before verification.

## Independent comparison for the freeze

This second run fingerprints the peer set again in a separate scratch directory. The working source and distribution must still have the agreed content.

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v88-build'
lab=Path('/tmp/oro-f4-v1/v88-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='bcfbd3d0d97e4c927a19e2e50fe6cfc3ab19eec9c790b1d7c08c9c1b4ca482bd'
    assert raw==prior.committed('HEAD',root/'agent.py') and len(raw)<900000
    prior.PIN=hashlib.sha256(raw).hexdigest()
    return raw.decode()
import marshal,tempfile
from concurrent.futures import ProcessPoolExecutor
def store_features(path):
    import gc
    gc.disable()
    try:before,fp=controls29.stable_peer(path)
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
    def __init__(self,max_workers):super().__init__(max_workers=6)
    def submit(self,fn,*args,**kw):
        assert fn is controls29.stable_peer
        return Stored(super().submit(store_features,*args,**kw))
with tempfile.TemporaryDirectory(dir=stage) as cache,patch.multiple(prior,HERE=stage,actual=actual,fingerprint=controls29.stable_peer,ProcessPoolExecutor=Pool):
    prior.run()
assert actual(root/'agent.py')==actual(root/'dist/agent.py')
g=json.loads((stage/'out/build.json').read_bytes())
assert g['ok'] and g['artifact_sha256']==hashlib.sha256((root/'agent.py').read_bytes()).hexdigest()
if stage.name=='build':
    (b/'out').mkdir(exist_ok=True,parents=True)
    (b/'out/gate.json').write_bytes((stage/'out/build.json').read_bytes())
print(g['compared'],g['similarity_worst_unpublished'])
BUILDER
)

python3 -IB -c "$program" freeze
```

## Read-only verification

Use `--write` after the Python stdin dash only when creating a fresh measurement manifest. The ordinary command verifies the saved evidence, both working files and any v88 archive present. The manifest covers every output other than itself. It also covers the three Markdown recipes. Do not mix later timings into this record.

```bash
python3 -IB - <<'VERIFY88'
from pathlib import Path
import json,sys,hashlib,subprocess,csv
from statistics import median
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
b=root/'analysis/v88-build'
z=b/'out'
p=root/'analysis/v88-plan'
source='0ee7c24e05e681ce36f7388a399761bfbc7e356e'
prior='0b102aa7437e7dcfa9aa908140e263ca155799bd'
decision='c95ffb8271986d18cd710d1cd2ac4b1b00b3b2e0'
sha=lambda raw:hashlib.sha256(raw).hexdigest()
def get(n):return json.loads((z/(n+'.json')).read_bytes())
def git(rev,f):return subprocess.check_output(['git','show',rev+':'+str(f)])
def canonical(x):return sha(json.dumps(x,sort_keys=True,default=sorted).encode())
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()==git(source,root/'agent.py')
pin=sha(raw)
assert pin=='bcfbd3d0d97e4c927a19e2e50fe6cfc3ab19eec9c790b1d7c08c9c1b4ca482bd' and len(raw)==899989
old=(root/'agent_v87.py').read_bytes()
assert old==git(prior,root/'agent_v87.py') and sha(old)=='ca00f47b65944771af36715f35eb35d633943d5f2d0a22a670c5770bcb2dc8ca'
spec=json.loads(git(decision,p/'out/verified.json'))
assert spec['candidate']['sha']==pin and spec['candidate']['size']==len(raw)
assert spec['trial']=='ABUOKZY' and sha((p/'replay.md').read_bytes())==spec['recipe']
assert spec==json.loads((p/'out/verified.json').read_bytes())
for name,h in spec['evidence'].items():assert sha((p/'out'/name).read_bytes())==h,name
assert len(spec['jobs'])==54 and len(spec['evidence'])==69
if (root/'agent_v88.py').exists():
    assert (root/'agent_v88.py').read_bytes()==raw
    record=json.loads((root/'agent_v88.json').read_bytes())
    second=json.loads((root/'dist/gate-v88.json').read_bytes())
    assert record['artifact']==dict(bytes=len(raw),sha256=pin)and record['version']==88
    assert raw==git(record['build_commit'],root/'dist/agent.py')
    assert second['ok'] and second['artifact_sha256']==pin and second['compared']>=get('gate')['compared']
gate=get('gate')
assert gate['ok'] and gate['artifact_sha256']==pin and gate['compared']>=510
inv=get('inventory')
assert inv['source']==pin and (inv['lines'],inv['bindings'],inv['functions'],inv['fields'],inv['accesses'],inv['dispatch'],inv['receivers'])==(16699,20705,1441,695,5325,5851,6067)
pairs=get('paired')
assert pairs['source']['index']==pairs['distribution']['index']
for k,hv in pairs['source']['index'].items():assert sha((z/k).read_bytes())==hv,k
for name in ['dependencies','fields']:assert not any(pairs[name].values())
assert get('timeline')['V']['n']==72 and get('timeline')['V']['sha256']==pin
def read(n):
    with (z/(n+'.csv')).open()as f:return list(csv.DictReader(f))
assert len(read('observed'))==1865 and len(read('observed_calls'))==1325
assert len(read('step-alias'))==56
from collections import Counter
assert Counter(r['local']for r in read('grant-alias'))==dict(quote=5,items=7,cart=3,rx=5,sr=4,sub=3)
assert sum(r['resolved']=='CartGate.quote_matches'for r in read('grant-alias'))==5
ops=read('line-map')
x=y=0
for row in ops:
    i,j=int(row['v87_count']),int(row['v88_count'])
    assert int(row['v87_start'])==x+1 and int(row['v88_start'])==y+1
    if row['operation']=='equal':assert old.splitlines()[x:x+i]==raw.splitlines()[y:y+j]
    else:assert y>=9679 and y+j<=9733
    x+=i;y+=j
assert (x,y)==(16698,16699)
for side in ('source','distribution'):
    o=get('origin-'+side)
    assert o['sha256']==pin and o['static_checks_pass'] and o['team']['comparisons']>=221 and not o['team']['unique_unexplained_matches']
    ok=get('properties')[side]
    assert ok['sha']==pin and set(ok['jobs'])==set(spec['jobs'])
    assert {k for k,x in ok['jobs'].items()if not x}=={'maps','tables','locked'}
    assert ok['checks']=={k:v for k,v in spec['evidence'].items() if k not in ('cost.json','origin-ABUOKZY.json')}
    assert ok['scan']['ok'] and ok['scan']['comparisons']>=221
    for k,row in get('cpu-'+side).items():
        assert row['delta']==median(row['ns']['ABUOKZY'])-median(row['ns']['V'])<20000000
        assert row['flags']==json.loads((p/'out/cost.json').read_bytes())[k]['flags']
    c=get('controls-'+side)
    r=get('jobs-'+side)
    assert len(c)==45 and len(r)==191 and sum(x.get('rows',0) for x in r.values())==18328
    assert sum('rows'in x for x in r.values())==146
    assert sum(k.startswith('matrix:kept-')for k in r)==34
    for k,t in r.items():
        assert t['job']==k and t['file']==side and any(t['hits'].values()) and t['sha256']==pin
        if k in c:assert t['digest']==canonical(c[k])
    assert c['check:static']['static_checks_pass'] and not c['check:static']['team']['unique_unexplained_matches']
    for n in ('integrated','history'):
        d=get(n+'-'+side)
        assert all(t['candidate']==t['reference'] for t in d['rows'].values())
        assert dict(pin=d['pin'],digest=canonical(d['rows']),stats=d['stats'])==json.loads((p/'out'/(n+'.json')).read_bytes())
    for name,num in [('receipts',74),('sequence28',28)]:assert get(name+'-'+side)['rows']==num
a=get('reported')
assert a['arms']['source']==a['arms']['distribution']
r=a['arms']['source']
assert r['sha']==pin and not r['loss']and not r['new']and len(r['delta'])==len(r['gain'])==160
assert r['stats']==dict(n=480,right=320,wrong=96,supported=80,calls=3816,closed=480,contacts=480)
for key,t in r['delta'].items():
    start=a['base'][key]
    assert t['calls']-start['calls']in (3,4) and t['wire'][:2]==start['wire'][:2]and start['path']=='BQP'and t['path']=='BQX'
    assert t['stream'][:len(start['stream'])]==start['stream']
a=get('boundary')
assert len(a['base'])==68 and len(a['delta'])==24
for k,t in (a['base']|a['delta']).items():
    kind=k.split('/')[1]
    assert t['finished']==(not kind.startswith('noexit')) and t['contacts']<=1
    if kind=='receipt':assert t['path']=='BQPBP' and t['wire'][3]['observed']['charged']and not t['wire'][4]['observed']['ok']
    if kind in ('last','noexit_last','noexit','replay','sealed','wait'):assert 'P'not in t['path']
    if kind in ('normal','free','terminal','money','seller','pack','display','settle'):assert t['path']=='BQP'
    if kind in ('qty','amount'):assert 'P'not in t['path']
proof=dict(identity=dict(bytes=len(raw),sha256=pin),control=sha(old),source=source,archive_control=prior,decision=decision,release='hold',submitted=False,paid=False,
    recipes={name:sha((b/name).read_bytes())for name in ('replay.md','properties.md','challenge.md')},
    evidence={f.name:sha(f.read_bytes())for f in sorted(z.iterdir())if f.name!='verified.json'})
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n')
assert get('verified')==proof
print(pin,len(raw),len(proof['evidence']),gate['compared'])
VERIFY88
```

## Local archive

After the verified distribution and analysis are committed, use the actual independent report. Creation is exclusive. No credential, inference service or submission is used.

```bash
python3 -IB - <<'FREEZE88'
import json,sys,subprocess,re,hashlib
from pathlib import Path
from types import SimpleNamespace
root=Path('forks/fork_4')
b=root/'analysis/v88-build'
target=root/'agent_v88.py'
gate=root/'dist/gate-v88.json'
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
for path in [root/'agent.py',root/'dist/agent.py',b/'README.md',b/'replay.md',b/'out/verified.json']:
    assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(path)])
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
proof=json.loads((b/'out/verified.json').read_bytes())
assert proof['release']=='hold' and proof['identity']['sha256']==hashlib.sha256(raw).hexdigest()
prepared=Path('/tmp/oro-f4-v1/v88-build/freeze/out/build.json')
data=json.loads(prepared.read_bytes())
first=json.loads((b/'out/gate.json').read_bytes())
assert first['ok'] and data['ok'] and data['compared']>=first['compared']>=510
assert data['artifact_sha256']==first['artifact_sha256']==proof['identity']['sha256']
assert data['artifact']==str(root/'dist/agent.py')
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
with gate.open('xb') as f:f.write(prepared.read_bytes())
builder.freeze(data,SimpleNamespace(json=gate,version=88,label='Distinguish attributed directives from a current shopper approval'))
assert target.read_bytes()==raw
record=json.loads(target.with_suffix('.json').read_bytes())
assert record['version']==88 and record['artifact']==proof['identity'] and not record['paid_evaluations'] and not record['submissions']
print(data['compared'],record['build_commit'])
FREEZE88
```

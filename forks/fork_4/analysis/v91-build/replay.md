# Reproduce the v91 build and archive

Use the private ORO Git root, Bash, isolated Python 3.12 and the pinned fixture and peer caches. Use an isolated copy with a fresh `/tmp/oro-f4-v1/v91-final` area. The installation starts at the paired v90 files. Keep the prior Git objects and these recipes available. To inspect an existing archive use only the read-only verification block with the matching working files. The archive commands are a record of the local freeze.

## Installation

```bash
python3 -IB - <<'SETUP91'
from pathlib import Path
import hashlib,sys,subprocess,re,json
f=Path('forks/fork_4')
p=f/'analysis/v91-plan'
src=f/'agent.py'
base=(f/'agent_v90.py').read_bytes()
assert __debug__ and sys.version_info[:2]==(3,12) and src.read_bytes()==base==(f/'dist/agent.py').read_bytes()
assert not any((f/name).exists() for name in ('agent_v91.py','agent_v91.json','dist/gate-v91.json'))
rev='0fb9bcd88b3d3577048f364499940a36a65d5af3'
def pinned(path):
    raw=path.read_bytes()
    assert raw==subprocess.check_output(['git','show',rev+':'+str(path)])
    return raw
doc=pinned(p/'replay.md')
manifest=json.loads(pinned(p/'out/verified.json'))
assert hashlib.sha256(doc).hexdigest()==manifest['recipe']
assert hashlib.sha256(base).hexdigest()=='943a19d78123a97e7a8bae3406021a19a7d7d74e99451779cbce22bc124054ac'
for name,digest in manifest['evidence'].items():assert hashlib.sha256((p/'out'/name).read_bytes()).hexdigest()==digest
assert manifest['trial']=='KSP' and manifest['candidate']['sha']=='37d3d8473e75de9c72517577c1c17a2424e1170507bae643c29136e3719a73ff'
g={}
exec(doc.decode().split('### common\n\n```python\n',1)[1].split('\n```',1)[0],g)
target=g['trial']('KSP')
assert manifest['candidate']['sha']==hashlib.sha256(target).hexdigest() and len(target)==manifest['candidate']['size']
assert hashlib.sha256(target).hexdigest()=='37d3d8473e75de9c72517577c1c17a2424e1170507bae643c29136e3719a73ff' and len(target.decode().encode())==899998<900000
assert json.loads((p/'out/search.json').read_bytes())['changed']==['CartLines.basket_effect','Runtime.act']
assert len(base.splitlines())==16698 and len(target.splitlines())==16705
for left,right in [(b'  def act(self,name:str,args:Row)',b'  def current_supply_reply('),(b'  def basket_effect(',b'  def basket_owners(')]:
    assert base.count(left)==target.count(left)==base.count(right)==target.count(right)==1
def mask(s):
    for left,right in [(b'  def act(self,name:str,args:Row)',b'  def current_supply_reply('),(b'  def basket_effect(',b'  def basket_owners(')]:
        s=s[:s.index(left)]+s[s.index(right):]
    return s
assert mask(base)==mask(target)
assert base==pinned(f/'agent_v90.py') and manifest['control']['sha256']==hashlib.sha256(base).hexdigest()
compile(target,str(src),'exec')
assert src.read_bytes()==base
src.write_bytes(target)
print(len(target),hashlib.sha256(target).hexdigest())
SETUP91
cp forks/fork_4/agent.py forks/fork_4/dist/agent.py
# Apply the independently tested correction before physical checks.
python3 -IB - <<'FIX91'
from pathlib import Path
import re
file=Path('forks/fork_4/analysis/v91-recheck/replay.md')
parts91=re.findall(r"^\x60{3}python\n(.*?)\n\x60{3}",file.read_text(),re.S|re.M)
assert len(parts91)==3
exec(parts91[0])
study=root/'analysis/v91-recheck/out'
proof=json.loads((study/'layers.json').read_bytes())['arms']
assert not proof['KWL']['wrong'] and not proof['KWL']['loss'] and proof['flat']['loss']
target=build91('KWL')
assert len(target)==899924 and len(target.splitlines())==16708
assert sha(target)==proof['KWL']['sha']=='84eeef5755cd87972a2c1ba1f424ada7adef35af897fa6148594ba2853a75387'
assert all((root/p).read_bytes()==orig for p in ('agent.py','dist/agent.py'))
assert not any((root/p).exists()for p in ('agent_v91.py','agent_v91.json','dist/gate-v91.json'))
compile(target,'agent.py','exec')
(root/'agent.py').write_bytes(target)
print(len(target),sha(target))
FIX91
```

The intermediate source commit was `e37db4677f5c3626dd306aea73f23a89318615ee`. The [correction decision](../v91-recheck/README.md) was committed at `22750fcc0d40c8e5dd112ba2504eca40dff9119c`. Commit the corrected working source separately. The recorded source revision is `8fae259628ed99d40966738e41b79ad1314f4587`.

## Distribution and local peer checks

```bash
mkdir -p forks/fork_4/analysis/v91-build/out
set -euo pipefail
F=forks/fork_4
A=$F/agent.py
L=$F/analysis
B=$L/v91-build
test "$(sha256sum "$A" | cut -d' ' -f1)" = 84eeef5755cd87972a2c1ba1f424ada7adef35af897fa6148594ba2853a75387
test "$(sha256sum "$F/dist/agent.py"|cut -d' ' -f1)" = 37d3d8473e75de9c72517577c1c17a2424e1170507bae643c29136e3719a73ff
cp "$A" "$F/dist/agent.py"
ids=()
for label in source distribution; do
    path=$F/agent.py
    if [ "$label" = distribution ]; then path=$F/dist/agent.py; fi
    test "$(wc -c < "$path")" = 899924
    python3 -IB "$L/v1-build/originality.py" "$path" --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$B/out/origin-$label.json" &
    ids+=("$!")
done
for pid in "${ids[@]}";do wait "$pid";done
python3 -IB - <<'PY'
import json
from pathlib import Path
w=Path('forks/fork_4/analysis/v91-build/out')
for key in ('source','distribution'):
 d=json.loads((w/f'origin-{key}.json').read_bytes());t=d['team']
 assert d['static_checks_pass'] and d['bytes']==899924 and d['sha256']=='84eeef5755cd87972a2c1ba1f424ada7adef35af897fa6148594ba2853a75387' and t['comparisons']>=224 and not t['unique_unexplained_matches']
 print(key,t['comparisons'],t['distinct_peer_hashes'])
PY
```

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v91-build'
lab=Path('/tmp/oro-f4-v1/v91-final')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='84eeef5755cd87972a2c1ba1f424ada7adef35af897fa6148594ba2853a75387'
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

Run the next two blocks in one shell. The first loads the retained environment and the second executes the historical comparisons. Each path reads its actual file.

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
Z=$L/v59-build
X=$L/v91-build
Y=$L/v68-plan
E=/tmp/oro-f4-v1/v91-final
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
part=part.replace("v59-build","v91-build").replace("898817","899924").replace("'usable',1182","'usable',75").replace('d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336','84eeef5755cd87972a2c1ba1f424ada7adef35af897fa6148594ba2853a75387')
if n==2:
    part=part.replace("assert not found['introduced_state'] and not found['added']", """assert found['introduced_state']==['line_hold','paid_at','paid_echo','paid_now','pause_quote','pause_subject','sale_ok'] and found['added']==['CartGate.single_duty']""")
    part=part.replace("def checked59(k):return out(k,'v59-plan')","def checked59(k):return rebind69(out(k.replace('-DV','-DOS'),'v68-plan'))")
    part=part.replace("assert tested59('gate')['ok'] and tested59('gate')['artifact_sha256']==pin","""def rebind69(x):
    if type(x)==list:return [rebind69(r) for r in x]
    if type(x)==dict:
        u={k:rebind69(r) for k,r in x.items()}
        if u.get('sha256')==pin and u.get('bytes')==899991:u['bytes']=899924
        return u
    return pin if x=='dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce' else x
assert out('origin-KSP','v91-plan')['static_checks_pass'] and out('origin-KSP','v91-plan')['sha256']=='37d3d8473e75de9c72517577c1c17a2424e1170507bae643c29136e3719a73ff'
assert out('layers','v91-recheck')['arms']['KWL']['sha']==pin
for label60 in files:
    report60=tested59('origin-'+label60)
    assert report60['sha256']==pin and report60['static_checks_pass'] and not report60['team']['unique_unexplained_matches']""")
if n==9:
    part=part.replace("base=v.c.FORK/'agent_v58.py'","base=v.c.FORK/'agent_v90.py'").replace("pin if k!='base' else previous","pin if k!='base' else '943a19d78123a97e7a8bae3406021a19a7d7d74e99451779cbce22bc124054ac'").replace('return dict(control=previous,','return dict(control="943a19d78123a97e7a8bae3406021a19a7d7d74e99451779cbce22bc124054ac",')
part=part.replace('/tmp/oro-f4-v1/v91-build','/tmp/oro-f4-v1/v91-final')
print(part)
SECTION63
}
eval "$(section63 2)"
loader=${loader/"extra='view_due approved_scope"/"extra='line_hold paid_at paid_echo paid_now pause_quote pause_subject sale_ok view_due approved_scope"}
export loader
```

## Historical controls

```bash
hist_pids=()
(
eval "$(section63 4 | sed -n '/^proof59=/,/^\$proof59"/p')"
eval "$(section59 10 | sed 's/^for job in .*;do/for job in RECEIPTS SEQUENCE28;do/;s/in base source distribution;do/in source distribution;do/g')"
) &
hist_pids+=("$!")
(
eval "$(section63 4 | sed '/^proof59=/,$d')"$'\n)'
) &
hist_pids+=("$!")
(
eval "$(section63 4 | sed -n '/^proof59=/,/^\$proof59"/p')"
eval "$(section59 8)"
) &
hist_pids+=("$!")
eval "$(section63 3 | sed 's/xargs -P 9/xargs -P 6/')"
for pid in "${hist_pids[@]}";do wait "$pid";done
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
        wanted=tagged(original,previous,pin,899924)
        if 'result_sha256' in wanted:
            if wanted['identical']:
                template=read22(key.split(':kept-')[1])
                before=tagged(template,wanted['control'],previous,899991)
                after=tagged(template,wanted['control'],pin,899924)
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

Run the [physical checks](properties.md) and [independent merchant scenarios](challenge.md) before verification.

## Second comparison

Repeat on a separate peer inventory. Keep both reports and check for peer changes before freezing.

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v91-build'
lab=Path('/tmp/oro-f4-v1/v91-final')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='84eeef5755cd87972a2c1ba1f424ada7adef35af897fa6148594ba2853a75387'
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

The verification command checks every output against the stored manifest and validates both files and any v91 archive. Use the additional argument `--write` after the Python stdin dash only when creating the initial manifest.

```bash
python3 -IB - <<'VERIFY91'
from pathlib import Path
import json,sys,hashlib,subprocess,csv
from statistics import median
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
b=root/'analysis/v91-build'
z=b/'out'
p=root/'analysis/v91-plan'
source='8fae259628ed99d40966738e41b79ad1314f4587'
prior='09f1de966ea8e2e2b10f5baca410af632098cb12'
decision='0fb9bcd88b3d3577048f364499940a36a65d5af3'
sha=lambda raw:hashlib.sha256(raw).hexdigest()
def get(n):return json.loads((z/(n+'.json')).read_bytes())
def git(rev,f):return subprocess.check_output(['git','show',rev+':'+str(f)])
def canonical(x):return sha(json.dumps(x,sort_keys=True,default=sorted).encode())
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()==git(source,root/'agent.py')
pin=sha(raw)
assert pin=='84eeef5755cd87972a2c1ba1f424ada7adef35af897fa6148594ba2853a75387' and len(raw)==899924
old=(root/'agent_v90.py').read_bytes()
assert old==git(prior,root/'agent_v90.py') and sha(old)=='943a19d78123a97e7a8bae3406021a19a7d7d74e99451779cbce22bc124054ac'
spec=json.loads(git(decision,p/'out/verified.json'))
assert spec['candidate']==dict(sha='37d3d8473e75de9c72517577c1c17a2424e1170507bae643c29136e3719a73ff',size=899998,usable=1)
revision='22750fcc0d40c8e5dd112ba2504eca40dff9119c'
study=root/'analysis/v91-recheck'
for k in ('README.md','replay.md','out/layers.json','out/locals.csv'):
    assert (study/k).read_bytes()==git(revision,study/k)
import re
ns={}
exec(re.findall(r"^\x60{3}python\n(.*?)\n\x60{3}",(study/'replay.md').read_text(),re.S|re.M)[0],ns)
assert ns['build91']('KWL')==raw
layers=json.loads((study/'out/layers.json').read_bytes())
arm=layers['arms']['KWL']
assert arm['sha']==pin and arm['size']==len(raw) and not arm['wrong'] and not arm['loss']
assert len(layers['arms']['flat']['loss'])==8
assert spec['trial']=='KSP' and sha((p/'replay.md').read_bytes())==spec['recipe']
assert spec==json.loads((p/'out/verified.json').read_bytes())
for name,h in spec['evidence'].items():assert sha((p/'out'/name).read_bytes())==h,name
assert len(spec['jobs'])==72 and len(spec['evidence'])==94
if (root/'agent_v91.py').exists():
    assert (root/'agent_v91.py').read_bytes()==raw
    record=json.loads((root/'agent_v91.json').read_bytes())
    second=json.loads((root/'dist/gate-v91.json').read_bytes())
    assert record['artifact']==dict(bytes=len(raw),sha256=pin)and record['version']==91 and not record['paid_evaluations'] and not record['submissions']
    assert raw==git(record['build_commit'],root/'dist/agent.py')
    assert second['ok'] and second['artifact_sha256']==pin and second['compared']>=get('gate')['compared']
gate=get('gate')
assert gate['ok'] and gate['artifact_sha256']==pin and gate['compared']>=510
inv=get('inventory')
assert inv['source']==pin and (inv['lines'],inv['bindings'],inv['functions'],inv['fields'],inv['accesses'],inv['dispatch'],inv['receivers'])==(16708,20719,1441,696,5328,5855,6087)
pairs=get('paired')
assert pairs['source']['index']==pairs['distribution']['index']
for k,hv in pairs['source']['index'].items():assert sha((z/k).read_bytes())==hv,k
assert pairs['dependencies']==dict(added=[],changed=['CartLines.basket_effect','Ending.recorded'],removed=[])
assert pairs['fields']==dict(added=['Heron.line_hold'],changed=['Heron.items','Heron.request'],removed=[])
assert get('timeline')['V']['n']==72 and get('timeline')['V']['sha256']==pin
def read(n):
    with (z/(n+'.csv')).open()as f:return list(csv.DictReader(f))
assert len(read('observed'))==1873 and len(read('observed_calls'))==1325
assert len(read('step-alias'))==56
from collections import Counter
assert Counter(r['local']for r in read('grant-alias'))==dict(quote=5,items=7,cart=3,rx=5,sr=4,sub=3)
assert sum(r['resolved']=='CartGate.quote_matches'for r in read('grant-alias'))==5
ops=read('line-map')
x=y=0
for row in ops:
    i,j=int(row['v90_count']),int(row['v91_count'])
    assert int(row['v90_start'])==x+1 and int(row['v91_start'])==y+1
    if row['operation']=='equal':assert old.splitlines()[x:x+i]==raw.splitlines()[y:y+j]
    else:assert 1954<=y+1<=y+j<=2410 or 10268<=y+1<=y+j<=10410
    x+=i;y+=j
assert (x,y)==(16698,16708)
for side in ('source','distribution'):
    o=get('origin-'+side)
    assert o['sha256']==pin and o['static_checks_pass'] and o['team']['comparisons']>=223 and not o['team']['unique_unexplained_matches']
    ok=get('properties')[side]
    assert ok['sha']==pin and set(ok['jobs'])==set(spec['jobs'])
    assert {k for k,x in ok['jobs'].items()if not x}=={'maps','tables','locked','terminal'}
    assert ok['checks']=={k:v for k,v in spec['evidence'].items() if k not in ('cost.json','chargecost.json','origin-KSP.json')}
    assert set(ok['observed'])==set(ok['checks']) and ok['observed']==get('properties')['source']['observed']
    assert ok['scan']['ok'] and ok['scan']['comparisons']>=223
    for k,row in get('cpu-'+side).items():
        assert row['delta']==median(row['ns']['KSP'])-median(row['ns']['V'])<20000000
        assert row['flags']==json.loads((p/'out/cost.json').read_bytes())[k]['flags']
    assert len(get('charges-'+side))==16
    for k,row in get('charges-'+side).items():
        assert row['delta']==median(row['KSP']['ns'])-median(row['V']['ns'])<20000000
        assert all(len(row[a]['ns'])==12 for a in ('V','KSP'))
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
        assert d['pin']==pin and dict(pin=spec['candidate']['sha'],digest=canonical(d['rows']),stats=d['stats'])==json.loads((p/'out'/(n+'.json')).read_bytes())
    for name,num in [('receipts',74),('sequence28',28)]:assert get(name+'-'+side)['rows']==num
init=get('initial')
assert init['arms']['source']==init['arms']['distribution']
assert init['arms']['source']['sha']==spec['candidate']['sha'] and init['arms']['V']['sha']==sha(old)
assert init['arms']['V']['stats']==dict(n=824,graded=384,wrong=208,supported=176,miss=0,closed=824,calls=5232,contacts=776)
assert init['arms']['source']['stats']==dict(n=824,graded=384,wrong=96,supported=176,miss=0,closed=816,calls=6292,contacts=528)
challenge=get('challenge')
assert challenge['sha']==pin and challenge['stats']==dict(n=824,graded=384,wrong=96,supported=176,miss=0,closed=816,calls=6372,contacts=512)
assert all(a['wrong']==24 and a['supported']==44 and not a['miss'] for a in challenge['stores'].values())
assert {k:a['wrong']for k,a in challenge['groups'].items()if a['wrong']}==dict(before=24,later=24,two=24,multiword=24)
assert len(challenge['opened'])==8 and all(x.endswith('/changed/no_exit')for x in challenge['opened'])
first=init['base']|init['arms']['source']['delta']
final=init['base']|challenge['delta']
assert len(challenge['delta'])==288 and len(challenge['revised'])==16
assert sorted(k for k in first if first[k]!=final[k])==challenge['revised']
for k in challenge['revised']:
    assert first[k]['path']=='BRQP' and final[k]['path']=='BRX' and final[k]['closed']
    assert first[k]['wire'][:2]==final[k]['wire'][:2]
assert all(a['contacts']<=1 and a['wire'][0]==init['base'][k]['wire'][0] for k,a in final.items())
expected=sha(json.dumps(layers['base']|arm['delta'],sort_keys=True,default=sorted,separators=(',',':')).encode())
assert get('layer-check')=={s:dict(rows=184,sha=pin,digest=expected) for s in ('source','distribution')}
assert get('charge-alias')==dict(at=32,cv=32,pay=32,name=32,u=28,checked=32,invalid=320)
assert len(read('charge-alias'))==22
proof=dict(identity=dict(bytes=len(raw),sha256=pin),control=sha(old),source=source,archive_control=prior,decision=decision,correction=revision,release='hold',submitted=False,paid=False,
    recipes={name:sha((b/name).read_bytes())for name in ('replay.md','properties.md','challenge.md')},
    evidence={f.name:sha(f.read_bytes())for f in sorted(z.iterdir())if f.name!='verified.json'})
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n')
assert get('verified')==proof
print(pin,len(raw),len(proof['evidence']),gate['compared'])
VERIFY91
```

## Local archive

After committing the verified distribution and analysis, use the actual second report. Creation is exclusive. No credential, inference service or submission is used.

```bash
python3 -IB - <<'FREEZE91'
import json,sys,subprocess,re,hashlib
from pathlib import Path
from types import SimpleNamespace
root=Path('forks/fork_4')
b=root/'analysis/v91-build'
target=root/'agent_v91.py'
gate=root/'dist/gate-v91.json'
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
for path in [root/'agent.py',root/'dist/agent.py',b/'README.md',b/'replay.md',b/'out/verified.json']:
    assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(path)])
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
proof=json.loads((b/'out/verified.json').read_bytes())
assert proof['release']=='hold' and proof['identity']['sha256']==hashlib.sha256(raw).hexdigest()
prepared=Path('/tmp/oro-f4-v1/v91-final/freeze/out/build.json')
data=json.loads(prepared.read_bytes())
first=json.loads((b/'out/gate.json').read_bytes())
assert first['ok'] and data['ok'] and data['compared']>=first['compared']>=510
assert data['artifact_sha256']==first['artifact_sha256']==proof['identity']['sha256']
assert data['artifact']==str(root/'dist/agent.py')
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
with gate.open('xb') as f:f.write(prepared.read_bytes())
builder.freeze(data,SimpleNamespace(json=gate,version=91,label='Check restricted sellers and pack sizes through verified cart corrections'))
assert target.read_bytes()==raw
record=json.loads(target.with_suffix('.json').read_bytes())
assert record['version']==91 and record['artifact']==proof['identity'] and not record['paid_evaluations'] and not record['submissions']
print(data['compared'],record['build_commit'])
FREEZE91
```

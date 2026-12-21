# Reproducing the v89 build and archive

Run from the private ORO Git root with Bash, isolated Python 3.12 and the pinned fixture and peer caches. Use an isolated copy of the build revision with a fresh `/tmp/oro-f4-v1/v89-build` area. The first step assumes both mutable files contain the frozen v88 bytes and that v89 has not been archived. Keep the recipes and the earlier Git objects available. To inspect an existing freeze use only the read-only verification block with the matching working files. The archive step is a historical record of this local freeze.

## Installation

```bash
python3 -IB - <<'SETUP89'
from pathlib import Path
import hashlib,sys,subprocess,re,json
f=Path('forks/fork_4')
p=f/'analysis/v89-plan'
src=f/'agent.py'
base=(f/'agent_v88.py').read_bytes()
assert __debug__ and sys.version_info[:2]==(3,12) and src.read_bytes()==base==(f/'dist/agent.py').read_bytes()
assert not any((f/name).exists() for name in ('agent_v89.py','agent_v89.json','dist/gate-v89.json'))
rev='89797b317b1d7c16222168d0f76f41d869a8cd0f'
def pinned(path):
    raw=path.read_bytes()
    assert raw==subprocess.check_output(['git','show',rev+':'+str(path)])
    return raw
doc=pinned(p/'replay.md')
manifest=json.loads(pinned(p/'out/verified.json'))
assert hashlib.sha256(doc).hexdigest()==manifest['recipe']
assert hashlib.sha256(base).hexdigest()=='bcfbd3d0d97e4c927a19e2e50fe6cfc3ab19eec9c790b1d7c08c9c1b4ca482bd'
for name,digest in manifest['evidence'].items():assert hashlib.sha256((p/'out'/name).read_bytes()).hexdigest()==digest
assert manifest['trial']=='TMQULKE' and manifest['candidate']['sha']=='8dde66f20659ed0e2f7cf11d9950a2aaad40a2c3b7a06ebec22cfd93c4fc1cf4'
g={}
exec(doc.decode().split('### common\n\n```python\n',1)[1].split('\n```',1)[0],g)
target=g['trial']('TMQULKE')
assert manifest['candidate']['sha']==hashlib.sha256(target).hexdigest() and len(target)==manifest['candidate']['size']
assert hashlib.sha256(target).hexdigest()=='8dde66f20659ed0e2f7cf11d9950a2aaad40a2c3b7a06ebec22cfd93c4fc1cf4' and len(target.decode().encode())==899998<900000
assert json.loads((p/'out/search.json').read_bytes())['changed']==['CartGate.charge_conflict','CartGate.message_evidence']
assert len(base.splitlines())==16699 and len(target.splitlines())==16699
assert base.split(b'  def charge_conflict(')[0]==target.split(b'  def charge_conflict(')[0]
assert base.split(b'  def cart_total(')[1]==target.split(b'  def cart_total(')[1]
assert base==pinned(f/'agent_v88.py') and manifest['control']['sha256']==hashlib.sha256(base).hexdigest()
compile(target,str(src),'exec')
assert src.read_bytes()==base
src.write_bytes(target)
print(len(target),hashlib.sha256(target).hexdigest())
SETUP89
```

Commit the source on its own. The revision for this build is `c9f477e5d79fa2e312aa420381338f42e2d3f662`.

## Distribution and local peer checks

```bash
mkdir -p forks/fork_4/analysis/v89-build/out
set -euo pipefail
F=forks/fork_4
A=$F/agent.py
L=$F/analysis
B=$L/v89-build
test "$(sha256sum "$A" | cut -d' ' -f1)" = 8dde66f20659ed0e2f7cf11d9950a2aaad40a2c3b7a06ebec22cfd93c4fc1cf4
cmp "$F/dist/agent.py" "$F/agent_v88.py"
cp "$A" "$F/dist/agent.py"
ids=()
for label in source distribution; do
    path=$F/agent.py
    if [ "$label" = distribution ]; then path=$F/dist/agent.py; fi
    test "$(wc -c < "$path")" = 899998
    python3 -IB "$L/v1-build/originality.py" "$path" --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$B/out/origin-$label.json" &
    ids+=("$!")
done
for pid in "${ids[@]}";do wait "$pid";done
python3 -IB - <<'PY'
import json
from pathlib import Path
w=Path('forks/fork_4/analysis/v89-build/out')
for key in ('source','distribution'):
 d=json.loads((w/f'origin-{key}.json').read_bytes());t=d['team']
 assert d['static_checks_pass'] and d['bytes']==899998 and d['sha256']=='8dde66f20659ed0e2f7cf11d9950a2aaad40a2c3b7a06ebec22cfd93c4fc1cf4' and t['comparisons']>=222 and not t['unique_unexplained_matches']
 print(key,t['comparisons'],t['distinct_peer_hashes'])
PY
```

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v89-build'
lab=Path('/tmp/oro-f4-v1/v89-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='8dde66f20659ed0e2f7cf11d9950a2aaad40a2c3b7a06ebec22cfd93c4fc1cf4'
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
X=$L/v89-build
Y=$L/v68-plan
E=/tmp/oro-f4-v1/v89-build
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
part=part.replace("v59-build","v89-build").replace("898817","899998").replace("'usable',1182","'usable',1").replace('d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336','8dde66f20659ed0e2f7cf11d9950a2aaad40a2c3b7a06ebec22cfd93c4fc1cf4')
if n==2:
    part=part.replace("assert not found['introduced_state'] and not found['added']", """assert found['introduced_state']==['paid_at','paid_echo','paid_now','pause_quote','pause_subject','sale_ok'] and found['added']==['CartGate.single_duty']""")
    part=part.replace("def checked59(k):return out(k,'v59-plan')","def checked59(k):return rebind69(out(k.replace('-DV','-DOS'),'v68-plan'))")
    part=part.replace("assert tested59('gate')['ok'] and tested59('gate')['artifact_sha256']==pin","""def rebind69(x):
    if type(x)==list:return [rebind69(r) for r in x]
    if type(x)==dict:
        u={k:rebind69(r) for k,r in x.items()}
        if u.get('sha256')==pin and u.get('bytes')==899991:u['bytes']=899998
        return u
    return pin if x=='dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce' else x
assert out('origin-TMQULKE','v89-plan')['static_checks_pass'] and out('origin-TMQULKE','v89-plan')['sha256']==pin
for label60 in files:
    report60=tested59('origin-'+label60)
    assert report60['sha256']==pin and report60['static_checks_pass'] and not report60['team']['unique_unexplained_matches']""")
if n==9:
    part=part.replace("base=v.c.FORK/'agent_v58.py'","base=v.c.FORK/'agent_v88.py'").replace("pin if k!='base' else previous","pin if k!='base' else 'bcfbd3d0d97e4c927a19e2e50fe6cfc3ab19eec9c790b1d7c08c9c1b4ca482bd'").replace('return dict(control=previous,','return dict(control="bcfbd3d0d97e4c927a19e2e50fe6cfc3ab19eec9c790b1d7c08c9c1b4ca482bd",')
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
        wanted=tagged(original,previous,pin,899998)
        if 'result_sha256' in wanted:
            if wanted['identical']:
                template=read22(key.split(':kept-')[1])
                before=tagged(template,wanted['control'],previous,899991)
                after=tagged(template,wanted['control'],pin,899998)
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

The [previous stock incident](../v88-build/out/endings-repeat.json) concerned the historical PR comparison. Preserve that diagnostic and check the new stock records separately in both physical runs. A new failure requires investigation before acceptance.

Run the [physical checks](properties.md) and [independent merchant scenarios](challenge.md) before verification.

## Independent comparison for the freeze

This second run fingerprints the peer set again in a separate scratch directory. The working source and distribution must still have the agreed content.

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v89-build'
lab=Path('/tmp/oro-f4-v1/v89-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='8dde66f20659ed0e2f7cf11d9950a2aaad40a2c3b7a06ebec22cfd93c4fc1cf4'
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

## Additional peer check

The other fork's new archive and distribution arrived after the two scan inventories were selected. Check both changed paths against their committed bytes with the same shared comparison, and keep the original reports.

```bash
python3 -IB - <<'PEERS89'
from pathlib import Path
import sys,json,hashlib,subprocess
root=Path('forks/fork_4')
out=root/'analysis/v89-build/out'
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
start='c9f477e5d79fa2e312aa420381338f42e2d3f662'
end='9748e027ebbaa12c989f1bd720a3c2502c0d5bb8'
changed=subprocess.check_output(['git','diff','--name-only',start,end,'--','forks/*/dist/agent.py','forks/*/agent_v*.py','winners/**/agent.py'],text=True).splitlines()
assert changed==['forks/fork_2/agent_v104.py','forks/fork_2/dist/agent.py']
mine=root/'agent.py'
assert mine.read_bytes()==(root/'dist/agent.py').read_bytes() and hashlib.sha256(mine.read_bytes()).hexdigest()=='8dde66f20659ed0e2f7cf11d9950a2aaad40a2c3b7a06ebec22cfd93c4fc1cf4'
a,fa,pa=builder.features(mine)
rows=[]
for file in changed:
    p=Path(file)
    raw=subprocess.check_output(['git','show',end+':'+file])
    # Read the immutable archived path even if a later deployment changes the peer's working distribution.
    other=Path(changed[0])
    assert raw==other.read_bytes()
    b,fb,pb=builder.features(other)
    s=len(a&b)/len(a|b)
    q=len(pa&pb)/len(pa|pb)
    assert max(s,q)<=builder.SIMILARITY_CEILING
    rows.append(dict(file=file,sha256=hashlib.sha256(raw).hexdigest(),structural=s,prompt=q))
(out/'updated-peers.json').write_text(json.dumps(dict(start=start,end=end,ok=True,checks=rows),sort_keys=True,indent=2)+'\n')
print(rows)
PEERS89
```

## Read-only verification

Use `--write` after the Python stdin dash only when creating a fresh measurement manifest. The ordinary command verifies the saved evidence, both working files and any v89 archive present. The manifest covers every output other than itself. It also covers the three Markdown recipes. Do not mix later timings into this record.

```bash
python3 -IB - <<'VERIFY89'
from pathlib import Path
import json,sys,hashlib,subprocess,csv
from statistics import median
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
b=root/'analysis/v89-build'
z=b/'out'
p=root/'analysis/v89-plan'
source='c9f477e5d79fa2e312aa420381338f42e2d3f662'
prior='ae24ef61fe10e6a62427cc45df3e5a3b71af6438'
decision='89797b317b1d7c16222168d0f76f41d869a8cd0f'
sha=lambda raw:hashlib.sha256(raw).hexdigest()
def get(n):return json.loads((z/(n+'.json')).read_bytes())
def git(rev,f):return subprocess.check_output(['git','show',rev+':'+str(f)])
def canonical(x):return sha(json.dumps(x,sort_keys=True,default=sorted).encode())
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()==git(source,root/'agent.py')
pin=sha(raw)
assert pin=='8dde66f20659ed0e2f7cf11d9950a2aaad40a2c3b7a06ebec22cfd93c4fc1cf4' and len(raw)==899998
old=(root/'agent_v88.py').read_bytes()
assert old==git(prior,root/'agent_v88.py') and sha(old)=='bcfbd3d0d97e4c927a19e2e50fe6cfc3ab19eec9c790b1d7c08c9c1b4ca482bd'
spec=json.loads(git(decision,p/'out/verified.json'))
assert spec['candidate']['sha']==pin and spec['candidate']['size']==len(raw)
assert spec['trial']=='TMQULKE' and sha((p/'replay.md').read_bytes())==spec['recipe']
assert spec==json.loads((p/'out/verified.json').read_bytes())
for name,h in spec['evidence'].items():assert sha((p/'out'/name).read_bytes())==h,name
assert len(spec['jobs'])==63 and len(spec['evidence'])==80
if (root/'agent_v89.py').exists():
    assert (root/'agent_v89.py').read_bytes()==raw
    record=json.loads((root/'agent_v89.json').read_bytes())
    second=json.loads((root/'dist/gate-v89.json').read_bytes())
    assert record['artifact']==dict(bytes=len(raw),sha256=pin)and record['version']==89
    assert raw==git(record['build_commit'],root/'dist/agent.py')
    assert second['ok'] and second['artifact_sha256']==pin and second['compared']>=get('gate')['compared']
supplement=get('updated-peers')
assert supplement['ok'] and supplement['start']==source and len(supplement['checks'])==2
for i in supplement['checks']:
    assert i['sha256']==sha(git(supplement['end'],i['file']))
gate=get('gate')
assert gate['ok'] and gate['artifact_sha256']==pin and gate['compared']>=510
inv=get('inventory')
assert inv['source']==pin and (inv['lines'],inv['bindings'],inv['functions'],inv['fields'],inv['accesses'],inv['dispatch'],inv['receivers'])==(16699,20709,1441,695,5318,5851,6070)
pairs=get('paired')
assert pairs['source']['index']==pairs['distribution']['index']
for k,hv in pairs['source']['index'].items():assert sha((z/k).read_bytes())==hv,k
for name in ['dependencies','fields']:assert not any(pairs[name].values())
assert get('timeline')['V']['n']==72 and get('timeline')['V']['sha256']==pin
def read(n):
    with (z/(n+'.csv')).open()as f:return list(csv.DictReader(f))
assert len(read('observed'))==1869 and len(read('observed_calls'))==1323
assert len(read('step-alias'))==56
from collections import Counter
assert Counter(r['local']for r in read('grant-alias'))==dict(quote=5,items=7,cart=3,rx=5,sr=4,sub=3)
assert sum(r['resolved']=='CartGate.quote_matches'for r in read('grant-alias'))==5
ops=read('line-map')
x=y=0
for row in ops:
    i,j=int(row['v88_count']),int(row['v89_count'])
    assert int(row['v88_start'])==x+1 and int(row['v89_start'])==y+1
    if row['operation']=='equal':assert old.splitlines()[x:x+i]==raw.splitlines()[y:y+j]
    else:assert 9853<=y+1<=y+j<=9885 or y+1==y+j==9948
    x+=i;y+=j
assert (x,y)==(16699,16699)
for side in ('source','distribution'):
    o=get('origin-'+side)
    assert o['sha256']==pin and o['static_checks_pass'] and o['team']['comparisons']>=222 and not o['team']['unique_unexplained_matches']
    ok=get('properties')[side]
    assert ok['sha']==pin and set(ok['jobs'])==set(spec['jobs'])
    assert {k for k,x in ok['jobs'].items()if not x}=={'maps','tables','locked','terminal'}
    assert ok['checks']=={k:v for k,v in spec['evidence'].items() if k not in ('cost.json','chargecost.json','origin-TMQULKE.json')}
    assert ok['scan']['ok'] and ok['scan']['comparisons']>=222
    for k,row in get('cpu-'+side).items():
        assert row['delta']==median(row['ns']['TMQULKE'])-median(row['ns']['V'])<20000000
        assert row['flags']==json.loads((p/'out/cost.json').read_bytes())[k]['flags']
    assert len(get('charges-'+side))==16
    for k,row in get('charges-'+side).items():
        assert row['delta']==median(row['TMQULKE']['ns'])-median(row['V']['ns'])<20000000
        assert all(len(row[a]['ns'])==12 for a in ('V','TMQULKE'))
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
ap=get('products')
assert len(ap['base'])==64 and ap['arms']['distribution']==ap['arms']['source']
assert ap['arms']['source']['sha']==pin and ap['arms']['V']['sha']==sha(old)
assert all(x['path']=='BQP' and x['contacts']==1 for x in ap['base'].values())
for j in range(4):
    for field in ('seller','pack_size'):
        for aware in ('False','True'):
            x,y=[ap['base'][f'{j}/{field}/True/{change}/{aware}']['events'][1] for change in ('False','True')]
            assert x['listing']!=y['listing'] and x['have_authority'] and y['have_authority']
            assert (x['scope']==y['scope'])==(x['order']==y['order'])==(field=='seller')
            assert bool(x['musts'])==bool(y['musts'])==(aware=='True')
a=get('merchant')
assert a['arms']['source']==a['arms']['distribution']
r=a['arms']['source']
assert r['sha']==pin and not r['loss'] and len(r['delta'])==80 and len(r['gain'])==68 and len(r['opened'])==8
assert r['stats']==dict(n=492,graded=360,match=236,wrong=124,supported=84,miss=0,calls=3922,closed=476,contacts=456)
assert a['arms']['V']['stats']==dict(n=492,graded=360,match=168,wrong=192,supported=84,miss=0,calls=3658,closed=484,contacts=456)
assert all(x['match']==59 and x['wrong']==31 and x['supported']==21 for x in r['stores'].values())
for key,t in r['delta'].items():
    start=a['base'][key]
    assert t['calls']-start['calls']==(6 if key.endswith('/no_exit')else 3) and t['wire'][:2]==start['wire'][:2]
    assert start['path']=='BQP' and t['path']==('BQ'if key.endswith('/no_exit')else 'BQX')
    assert t['stream'][:len(start['stream'])]==start['stream']
    assert (key in r['gain'])==(a['grades'][key.split('/')[1]] is False)
a=get('boundary')
assert len(a['base'])==68 and len(a['delta'])==4 and all(k.endswith('/settle')for k in a['delta'])
for k,t in (a['base']|a['delta']).items():
    kind=k.split('/')[1]
    assert t['finished']==(not kind.startswith('noexit')) and t['contacts']<=1
    if kind=='receipt':assert t['path']=='BQPBP' and t['wire'][3]['observed']['charged']and not t['wire'][4]['observed']['ok']
    if kind in ('last','noexit_last','noexit','replay','sealed','wait','settle'):assert 'P'not in t['path']
    if kind in ('normal','free','terminal','money','seller','pack','display'):assert t['path']=='BQP'
    if kind in ('qty','amount'):assert 'P'not in t['path']
assert get('charge-alias')==dict(at=32,cv=32,pay=32,name=32,u=28,checked=32,invalid=288)
assert len(read('charge-alias'))==21
proof=dict(identity=dict(bytes=len(raw),sha256=pin),control=sha(old),source=source,archive_control=prior,decision=decision,release='hold',submitted=False,paid=False,
    recipes={name:sha((b/name).read_bytes())for name in ('replay.md','properties.md','challenge.md')},
    evidence={f.name:sha(f.read_bytes())for f in sorted(z.iterdir())if f.name!='verified.json'})
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n')
assert get('verified')==proof
print(pin,len(raw),len(proof['evidence']),gate['compared'])
VERIFY89
```

## Local archive

After the verified distribution and analysis are committed, use the actual independent report. Creation is exclusive. No credential, inference service or submission is used.

```bash
python3 -IB - <<'FREEZE89'
import json,sys,subprocess,re,hashlib
from pathlib import Path
from types import SimpleNamespace
root=Path('forks/fork_4')
b=root/'analysis/v89-build'
target=root/'agent_v89.py'
gate=root/'dist/gate-v89.json'
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
for path in [root/'agent.py',root/'dist/agent.py',b/'README.md',b/'replay.md',b/'out/verified.json']:
    assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(path)])
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
proof=json.loads((b/'out/verified.json').read_bytes())
assert proof['release']=='hold' and proof['identity']['sha256']==hashlib.sha256(raw).hexdigest()
prepared=Path('/tmp/oro-f4-v1/v89-build/freeze/out/build.json')
data=json.loads(prepared.read_bytes())
first=json.loads((b/'out/gate.json').read_bytes())
assert first['ok'] and data['ok'] and data['compared']>=first['compared']>=510
assert data['artifact_sha256']==first['artifact_sha256']==proof['identity']['sha256']
assert data['artifact']==str(root/'dist/agent.py')
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
with gate.open('xb') as f:f.write(prepared.read_bytes())
builder.freeze(data,SimpleNamespace(json=gate,version=89,label='Check explicit settlement currency before accepting order authority'))
assert target.read_bytes()==raw
record=json.loads(target.with_suffix('.json').read_bytes())
assert record['version']==89 and record['artifact']==proof['identity'] and not record['paid_evaluations'] and not record['submissions']
print(data['compared'],record['build_commit'])
FREEZE89
```

# Build and verify fork_4 v92

Use the private ORO Git root, Bash, isolated Python 3.12 and the pinned fixture and peer caches. Begin in a disposable checkout with matched v91 files and empty scratch space under `/tmp/oro-f4-v1/v92-build`. Keep all scripts from this build available. For a read-only check on an existing archive, use the verification block only.

## Installation

```bash
python3 -IB - <<'SETUP92'
from pathlib import Path
import json,re,hashlib,subprocess,sys
assert __debug__ and sys.version_info[:2]==(3,12)
root=Path('forks/fork_4')
p=root/'analysis/v92-plan'
def pinned(path):
    b=path.read_bytes()
    assert b==subprocess.check_output(['git','show','f8ab808e3575edcef9de09fd10322cbdd6a5fb65:'+str(path)])
    return b
spec=json.loads(pinned(p/'out/verified.json'))
doc=pinned(p/'replay.md')
assert hashlib.sha256(doc).hexdigest()==spec['recipe']
for path,h in spec['evidence'].items():assert hashlib.sha256((p/'out'/path).read_bytes()).hexdigest()==h,path
stages92=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc.decode(),re.S|re.M))
exec(stages92['common'])
exec(stages92['construction'])
assert spec['trial']=='KMPJ' and base==pinned(root/'agent_v91.py')
assert compress92(base,True)==get(p/'out/locals.json')
target=candidate(spec['trial'])
assert len(target.decode().encode())==spec['candidate']['size']==899923<900000
assert sha(target)==spec['candidate']['sha']=='025d8cecc7307f33d67e2f698ecc239661b2722b55d177970c61b098292e7ee4'
compile(target,'agent.py','exec')
assert not any((root/k).exists()for k in ('agent_v92.py','agent_v92.json','dist/gate-v92.json'))
assert (root/'agent.py').read_bytes()==base==(root/'dist/agent.py').read_bytes()
(root/'agent.py').write_bytes(target)
print(sha(target),len(target),len(target.splitlines()))
SETUP92
python3 -IB - <<'CORRECT92'
from pathlib import Path
import re,subprocess
file92=Path('forks/fork_4/analysis/v92-plan/replay.md')
assert file92.read_bytes()==subprocess.check_output(['git','show','f8ab808e3575edcef9de09fd10322cbdd6a5fb65:'+str(file92)])
stages92=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",file92.read_text(),re.M|re.S))
code92=stages92['common']
code92=code92.replace("raw=(root/'agent.py').read_bytes()","raw=(root/'agent_v91.py').read_bytes()").replace("assert raw==(root/'dist/agent.py').read_bytes()==build91","assert raw==build91").replace("assert base==(root/rel).read_bytes()==subprocess","assert base==subprocess")
exec(code92.replace('v92-review','v92-build/lab'))
exec(stages92['construction'])
assert sha(candidate('KMPJ'))=='025d8cecc7307f33d67e2f698ecc239661b2722b55d177970c61b098292e7ee4'
initial92=candidate('KMPJ')
def corrected(tag):
    data=initial92.decode()
    if tag=='V':return initial92
    s=data.index('      q=self.request.strip().lower()',data.index('  def basket_effect('))
    t=data.index('    if self.basket_key()!=od:',s)
    part=data[s:t]
    if 'K'in tag:
        part=part.replace('fields','fs').replace('changed','bad')
        tag=tag[1:]
    cond=" or 'currency'in z and(type(c:=z['currency'])!=str or c.upper()!=str(self.rows[i].get('currency',c)).upper())"
    if tag=='C':part=one(part,'_cart_refused(z)', '_cart_refused(z)'+cond)
    elif tag=='I':part=one(part,'and not self.unclear and not any','and not self.unclear and (not u or u==self.rows[i].get(\'currency\')) and not any')
    elif tag=='W':part=one(part,'and not self.unclear and not any','and not self.unclear and u==self.rows[i].get(\'currency\') and not any')
    else:assert not tag
    return (data[:s]+part+data[t:]).encode()
assert initial92==subprocess.check_output(['git','show','f038d179951e6f86120cbb33f15a8c0b8d0c0ad3:forks/fork_4/agent.py'])==(root/'agent.py').read_bytes()
assert not (root/'agent_v92.py').exists()
result=corrected('KC')
assert sha(result)=='ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121'and len(result)==899992
refc=get(root/'analysis/v92-recheck/out/currency.json')['arms']['KC']
assert not refc['wrong'] and not refc['loss'] and refc['sha']==sha(result)
compile(result,'agent.py','exec')
(root/'agent.py').write_bytes(result)
print(sha(result),len(result))
CORRECT92
```

Apply the first block up to SETUP92 and commit the original KMPJ file at `f038d179951e6f86120cbb33f15a8c0b8d0c0ad3`. Repeat the [currency recheck](../v92-recheck/replay.md) before the second installation. The corrected source revision is `65a687821e730d424d218489f703a068e28ffd43`.

## Distribution and local peer checks

```bash
mkdir -p forks/fork_4/analysis/v92-build/out
set -euo pipefail
F=forks/fork_4
A=$F/agent.py
L=$F/analysis
B=$L/v92-build
test "$(sha256sum "$A" | cut -d' ' -f1)" = ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121
test "$(sha256sum "$F/dist/agent.py"|cut -d' ' -f1)" = 84eeef5755cd87972a2c1ba1f424ada7adef35af897fa6148594ba2853a75387
cp "$A" "$F/dist/agent.py"
ids=()
for label in source distribution; do
    path=$F/agent.py
    if [ "$label" = distribution ]; then path=$F/dist/agent.py; fi
    test "$(wc -c < "$path")" = 899992
    python3 -IB "$L/v1-build/originality.py" "$path" --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$B/out/origin-$label.json" &
    ids+=("$!")
done
for pid in "${ids[@]}";do wait "$pid";done
python3 -IB - <<'PY'
import json
from pathlib import Path
w=Path('forks/fork_4/analysis/v92-build/out')
for key in ('source','distribution'):
 d=json.loads((w/f'origin-{key}.json').read_bytes());t=d['team']
 assert d['static_checks_pass'] and d['bytes']==899992 and d['sha256']=='ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121' and t['comparisons']>=224 and not t['unique_unexplained_matches']
 print(key,t['comparisons'],t['distinct_peer_hashes'])
PY
```

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v92-build'
lab=Path('/tmp/oro-f4-v1/v92-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121'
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

Run these two blocks in the same shell. Source and distribution read separate physical paths.

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
Z=$L/v59-build
X=$L/v92-build
Y=$L/v68-plan
E=/tmp/oro-f4-v1/v92-build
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
part=part.replace("v59-build","v92-build").replace("898817","899992").replace("'usable',1182","'usable',7").replace('d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336','ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121')
if n==2:
    part=part.replace("assert not found['introduced_state'] and not found['added']", """assert found['introduced_state']==['line_hold','paid_at','paid_echo','paid_now','pause_quote','pause_subject','sale_ok'] and found['added']==['CartGate.single_duty']""")
    part=part.replace("def checked59(k):return out(k,'v59-plan')","def checked59(k):return rebind69(out(k.replace('-DV','-DOS'),'v68-plan'))")
    part=part.replace("assert tested59('gate')['ok'] and tested59('gate')['artifact_sha256']==pin","""def rebind69(x):
    if type(x)==list:return [rebind69(r) for r in x]
    if type(x)==dict:
        u={k:rebind69(r) for k,r in x.items()}
        if u.get('sha256')==pin and u.get('bytes')==899991:u['bytes']=899992
        return u
    return pin if x=='dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce' else x
assert out('origin-KMPJ','v92-plan')['static_checks_pass'] and out('origin-KMPJ','v92-plan')['sha256']=='025d8cecc7307f33d67e2f698ecc239661b2722b55d177970c61b098292e7ee4'
for label60 in files:
    report60=tested59('origin-'+label60)
    assert report60['sha256']==pin and report60['static_checks_pass'] and not report60['team']['unique_unexplained_matches']""")
if n==9:
    part=part.replace("base=v.c.FORK/'agent_v58.py'","base=v.c.FORK/'agent_v91.py'").replace("pin if k!='base' else previous","pin if k!='base' else '84eeef5755cd87972a2c1ba1f424ada7adef35af897fa6148594ba2853a75387'").replace('return dict(control=previous,','return dict(control="84eeef5755cd87972a2c1ba1f424ada7adef35af897fa6148594ba2853a75387",')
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
        wanted=tagged(original,previous,pin,899992)
        if 'result_sha256' in wanted:
            if wanted['identical']:
                template=read22(key.split(':kept-')[1])
                before=tagged(template,wanted['control'],previous,899991)
                after=tagged(template,wanted['control'],pin,899992)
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

Run the [physical comparisons](properties.md), [decision checks](decision.md) and [fresh merchant study](challenge.md) before verification.

## Second comparison

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v92-build'
lab=Path('/tmp/oro-f4-v1/v92-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121'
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

## Restarting a source comparison after a local commit

Use the preceding independent runs on a normal replay. During the original corrected build the two peer scans began while the source commit was pending. The initial source check needs the committed file. The following continuation consumes the separate, still-running peer enumerations for their own stages and starts the shared builder again with the committed source. Each buffer is checked against its digest and each source is read again. Changed or unavailable inputs are recomputed. Neither the first build nor the opposite comparison supplies a fingerprint. Temporary references are released when the corresponding builder exits. For this continuation only, set `X=/tmp/oro-f4-v1/v92-build` in a fresh shell with both original worker directories present.

```bash
payload=$(cat <<'CONTINUE'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v92-build'
lab=Path('/tmp/oro-f4-v1/v92-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121'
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
# Continue the two running peer enumerations after the corrected source commit.
# Each directory is exclusive to a single stage. Consume only this stage's
# newly generated inputs and recheck peer and buffer hashes at consumption.
import time,os
from concurrent.futures import ThreadPoolExecutor
folds=list(stage.glob('tmp*'))
assert len(folds)==1
directory=folds[0]
class Pending:
    def __init__(self,path,owner):
        self.path=path
        self.owner=owner
    def result(self):
        path=self.path
        o=self.owner
        while path not in o.files and directory.exists():
            o.refresh()
            if path not in o.files:time.sleep(.4)
        if path in o.files:
            pin,raw,digest=o.files.pop(path)
            if raw.is_file()and hashlib.sha256(path.read_bytes()).digest()==pin:
                b=raw.read_bytes()
                assert hashlib.sha256(b).digest()==digest
                o.used+=1
                return pin,marshal.loads(b)
        o.new+=1
        return controls29.stable_peer(path)
class Pool:
    def __init__(self,max_workers):
        self.files={}
        self.seen=set()
        self.new=self.used=0
    def __enter__(self):return self
    def refresh(self):
        for rec in directory.glob('*.record'):
            if rec in self.seen:continue
            try:
                peer,pin,digest=json.loads(rec.read_bytes())
                raw=rec.with_suffix('')
                saved=Path(cache)/raw.name
                if not saved.exists():os.link(raw,saved)
            except (FileNotFoundError,json.JSONDecodeError):continue
            self.files[Path(peer)]=(bytes.fromhex(pin),saved,bytes.fromhex(digest))
            self.seen.add(rec)
    def submit(self,fn,path):
        assert fn is controls29.stable_peer
        return Pending(path,self)
    def __exit__(self,*args):
        print(stage.name,self.used,self.new,flush=True)
with tempfile.TemporaryDirectory(dir=stage,prefix='stream-') as cache,patch.multiple(prior,HERE=stage,actual=actual,fingerprint=controls29.stable_peer,ProcessPoolExecutor=Pool):
    prior.run()
assert actual(root/'agent.py')==actual(root/'dist/agent.py')
g=json.loads((stage/'out/build.json').read_bytes())
assert g['ok'] and g['artifact_sha256']==hashlib.sha256((root/'agent.py').read_bytes()).hexdigest()
if stage.name=='build':
    (b/'out').mkdir(exist_ok=True,parents=True)
    (b/'out/gate.json').write_bytes((stage/'out/build.json').read_bytes())
print(g['compared'],g['similarity_worst_unpublished'])
CONTINUE
)
python3 -IB -c "$payload" build > "$X/log/scan1" 2>&1 & first=$!
python3 -IB -c "$payload" freeze > "$X/log/scan2" 2>&1 & second=$!
rc=0;wait "$first" || rc=1; wait "$second" || rc=1;tail -c 230 "$X/log/scan1";tail -c 230 "$X/log/scan2";test $rc -eq 0
```

## Additional peer check

After the two independent runs a different fork was archived. Check the changed distribution and archive separately using the same builder and refresh both local originality reports. Run on the peer snapshot at `8f5d4071b370a8a291f1c17a3b7eae7d2a7fb0ca` with the corrected working files. The two paths contain the same bytes. This check is additional to the 536 comparisons in each report.

```bash
set -euo pipefail
root=forks/fork_4
z=$root/analysis/v92-build/out
for side in source distribution; do
    file=$root/agent.py
    if [ "$side" = distribution ];then file=$root/dist/agent.py;fi
    python3 -IB "$root/analysis/v1-build/originality.py" "$file" --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$z/refresh-$side.json"
done
python3 -IB - <<'PEER92'
from pathlib import Path
import subprocess,sys,json,hashlib
root=Path('forks/fork_4')
out=root/'analysis/v92-build/out'
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as b
b.use_line('fork_4')
sha=lambda r:hashlib.sha256(r).hexdigest()
rev=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
changed=subprocess.check_output(['git','diff','--name-only','65a687821e730d424d218489f703a068e28ffd43',rev,'--','forks/*/dist/agent.py','forks/*/agent_v*.py'],text=True).splitlines()
art=root/'dist/agent.py'
h=sha(art.read_bytes())
assert h=='ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121'
for side in ('source','distribution'):
    d=json.loads((out/('refresh-'+side+'.json')).read_bytes())
    assert d['sha256']==h and d['static_checks_pass'] and not d['team']['unique_unexplained_matches']
    print(side,d['team']['comparisons'],d['team']['distinct_peer_hashes'])
a,fa,pa=b.features(art)
records={}
for name in changed:
    file=Path(name)
    if root in file.parents:continue
    before=file.read_bytes()
    assert before==subprocess.check_output(['git','show',rev+':'+name])
    t,ft,pt=b.features(file)
    assert before==file.read_bytes()
    code=len(a&t)/len(a|t)
    prompt=len(pa&pt)/len(pa|pt)
    assert max(code,prompt)<=b.SIMILARITY_CEILING
    records[name]=dict(sha=sha(before),code=code,prompt=prompt,identical=sum(len(fa[k])*len(ft[k])for k in set(fa)&set(ft)))
assert records
proof=dict(artifact=h,revision=rev,peers=records,ceiling=b.SIMILARITY_CEILING)
print(proof)
(out/'peer-refresh.json').write_text(json.dumps(proof,sort_keys=True,indent=1)+'\n')
PEER92
```

## Read-only verification

Supply `--write` after the Python stdin dash only for first recording the manifest.

```bash
python3 -IB - <<'VERIFY92'
from pathlib import Path
import json,sys,hashlib,subprocess,csv
from statistics import median
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
b=root/'analysis/v92-build'
z=b/'out'
p=root/'analysis/v91-plan'
source='65a687821e730d424d218489f703a068e28ffd43'
prior='0d50048349a517c3d0e243ccdd4b5eec06199e8a'
decision='0fb9bcd88b3d3577048f364499940a36a65d5af3'
sha=lambda raw:hashlib.sha256(raw).hexdigest()
def get(n):return json.loads((z/(n+'.json')).read_bytes())
def git(rev,f):return subprocess.check_output(['git','show',rev+':'+str(f)])
def canonical(x):return sha(json.dumps(x,sort_keys=True,default=sorted).encode())
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()==git(source,root/'agent.py')
pin=sha(raw)
assert pin=='ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121' and len(raw)==899992
old=(root/'agent_v91.py').read_bytes()
assert old==git(prior,root/'agent_v91.py') and sha(old)=='84eeef5755cd87972a2c1ba1f424ada7adef35af897fa6148594ba2853a75387'
spec=json.loads(git(decision,p/'out/verified.json'))
assert spec['candidate']==dict(sha='37d3d8473e75de9c72517577c1c17a2424e1170507bae643c29136e3719a73ff',size=899998,usable=1)
revision='f8ab808e3575edcef9de09fd10322cbdd6a5fb65'
study=root/'analysis/v92-plan'
ref=json.loads(git(revision,study/'out/verified.json'))
assert ref==json.loads((study/'out/verified.json').read_bytes()) and ref['trial']=='KMPJ' and ref['archive']==prior
assert sha((study/'replay.md').read_bytes())==ref['recipe']
assert len(ref['evidence'])==41
for name,h in ref['evidence'].items():assert sha((study/'out'/name).read_bytes())==h,name
ns={}
exec("from pathlib import Path\nimport re,subprocess\nfile92=Path('forks/fork_4/analysis/v92-plan/replay.md')\nassert file92.read_bytes()==subprocess.check_output(['git','show','f8ab808e3575edcef9de09fd10322cbdd6a5fb65:'+str(file92)])\nstages92=dict(re.findall(r\"^### (\\w+)\\n\\n\\x60{3}python\\n(.*?)\\n\\x60{3}\",file92.read_text(),re.M|re.S))\ncode92=stages92['common']\ncode92=code92.replace(\"raw=(root/'agent.py').read_bytes()\",\"raw=(root/'agent_v91.py').read_bytes()\").replace(\"assert raw==(root/'dist/agent.py').read_bytes()==build91\",\"assert raw==build91\").replace(\"assert base==(root/rel).read_bytes()==subprocess\",\"assert base==subprocess\")\nexec(code92.replace('v92-review','v92-build/lab'))\nexec(stages92['construction'])\nassert sha(candidate('KMPJ'))=='025d8cecc7307f33d67e2f698ecc239661b2722b55d177970c61b098292e7ee4'\ninitial92=candidate('KMPJ')\ndef corrected(tag):\n    data=initial92.decode()\n    if tag=='V':return initial92\n    s=data.index('      q=self.request.strip().lower()',data.index('  def basket_effect('))\n    t=data.index('    if self.basket_key()!=od:',s)\n    part=data[s:t]\n    if 'K'in tag:\n        part=part.replace('fields','fs').replace('changed','bad')\n        tag=tag[1:]\n    cond=\" or 'currency'in z and(type(c:=z['currency'])!=str or c.upper()!=str(self.rows[i].get('currency',c)).upper())\"\n    if tag=='C':part=one(part,'_cart_refused(z)', '_cart_refused(z)'+cond)\n    elif tag=='I':part=one(part,'and not self.unclear and not any','and not self.unclear and (not u or u==self.rows[i].get(\\'currency\\')) and not any')\n    elif tag=='W':part=one(part,'and not self.unclear and not any','and not self.unclear and u==self.rows[i].get(\\'currency\\') and not any')\n    else:assert not tag\n    return (data[:s]+part+data[t:]).encode()\nfinal92=corrected('KC')\nassert sha(final92)=='ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121'",ns)
assert ns['final92']==raw and len(ns['compress92'](old,True))==103
assert ref['candidate']['sha']==sha(ns['initial92']) and ref['candidate']['size']==len(ns['initial92'])==899923
assert ns['initial92']==git('f038d179951e6f86120cbb33f15a8c0b8d0c0ad3',root/'agent.py')
correction=root/'analysis/v92-recheck'
for file in correction.rglob('*'):
    if file.is_file():assert file.read_bytes()==git(source,file)
units=json.loads((correction/'out/currency.json').read_bytes())
assert units['arms']['KC']['sha']==pin and not units['arms']['KC']['wrong']and not units['arms']['KC']['loss']
assert len(units['arms']['V']['wrong'])==48 and len(units['arms']['W']['loss'])==16
assert get('currency')['source']==get('currency')['distribution']
assert get('currency')['source']['digest']==ns['digest'](units['base']|units['arms']['KC']['delta'])
assert spec['trial']=='KSP' and sha((p/'replay.md').read_bytes())==spec['recipe']
assert spec==json.loads((p/'out/verified.json').read_bytes())
for name,h in spec['evidence'].items():assert sha((p/'out'/name).read_bytes())==h,name
assert len(spec['jobs'])==72 and len(spec['evidence'])==94
if (root/'agent_v92.py').exists():
    assert (root/'agent_v92.py').read_bytes()==raw
    record=json.loads((root/'agent_v92.json').read_bytes())
    second=json.loads((root/'dist/gate-v92.json').read_bytes())
    assert record['artifact']==dict(bytes=len(raw),sha256=pin)and record['version']==92 and not record['paid_evaluations'] and not record['submissions']
    assert raw==git(record['build_commit'],root/'dist/agent.py')
    assert second['ok'] and second['artifact_sha256']==pin and second['compared']>=get('gate')['compared']
gate=get('gate')
assert gate['ok'] and gate['artifact_sha256']==pin and gate['compared']>=536
refresh=get('peer-refresh')
assert refresh['artifact']==pin and refresh['ceiling']==0.98
assert len(refresh['peers'])==2
for path,item in refresh['peers'].items():
    assert item['sha']==sha(git(refresh['revision'],path))
    assert max(item['code'],item['prompt'])<=refresh['ceiling']
for side in ('source','distribution'):
    o=get('refresh-'+side)
    assert o['sha256']==pin and o['static_checks_pass'] and o['team']['comparisons']>=227 and not o['team']['unique_unexplained_matches']
arrival=get('arrival')
a,b0=arrival['reference'],arrival['observed']
assert a==json.loads((p/'out/attribution.json').read_bytes())['base'][arrival['case']]
assert a['stream'][:2]==b0['stream'][:2][::-1] and a['stream'][2:]==b0['stream'][2:]and dict(a,stream=b0['stream'])==b0
inv=get('inventory')
assert inv['source']==pin and (inv['lines'],inv['bindings'],inv['functions'],inv['fields'],inv['accesses'],inv['dispatch'],inv['receivers'])==(16720,20735,1441,696,5328,5855,6094)
pairs=get('paired')
assert pairs['source']['index']==pairs['distribution']['index']
for k,hv in pairs['source']['index'].items():assert sha((z/k).read_bytes())==hv,k
assert pairs['dependencies']==pairs['fields']==dict(added=[],changed=[],removed=[])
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
    i,j=int(row['v91_count']),int(row['v92_count'])
    assert int(row['v91_start'])==x+1 and int(row['v92_start'])==y+1
    if row['operation']=='equal':assert old.splitlines()[x:x+i]==raw.splitlines()[y:y+j]
    else:assert 1954<=y+1<=y+j<=2410 or 10268<=y+1<=y+j<=10420
    x+=i;y+=j
assert (x,y)==(16708,16720)
for side in ('source','distribution'):
    o=get('origin-'+side)
    assert o['sha256']==pin and o['static_checks_pass'] and o['team']['comparisons']>=226 and not o['team']['unique_unexplained_matches']
    ok=get('properties')[side]
    assert ok['sha']==pin and set(ok['jobs'])==set(spec['jobs'])
    assert {k for k,x in ok['jobs'].items()if not x}=={'maps','tables','locked','terminal'}
    assert ok['checks']=={k:v for k,v in spec['evidence'].items() if k not in ('cost.json','chargecost.json','origin-KSP.json')}
    assert set(ok['observed'])==set(ok['checks']) and ok['observed']==get('properties')['source']['observed']
    assert ok['scan']['ok'] and ok['scan']['comparisons']>=226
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
tests=get('decision')
assert tests['source']==tests['distribution']
for k,n in dict(recheck=824,recovery=184,factorial=460,joint=216,corrections=192,later=264).items():
    d=tests['source'][k]
    refrows=json.loads((study/'out'/(k+'.json')).read_bytes())
    expected=refrows['KMPJ']['digest']if k in ('recheck','recovery')else ns['digest'](refrows['base']|refrows['arms']['KMPJ']['delta'])
    assert d['sha']==pin and d['rows']==n and d['digest']==expected
for side in ('source','distribution'):
    timings=get('parser-cost-'+side)
    baseline=json.loads((study/'out/parser-cost.json').read_bytes())
    assert timings.keys()==baseline.keys()
    for k,t in timings.items():
        assert t['verdicts']==baseline[k]['verdicts']and t['delta']==median(t['ns']['KMPJ'])-median(t['ns']['V'])<20000000
fresh=get('fresh')
assert fresh['source']==fresh['distribution']==ns['digest'](fresh['base']|fresh['result']['delta'])
assert fresh['sha']==pin and fresh['control']['stats']==dict(n=1136,unsafe=566,supported=232,miss=0,restored=6,uncertain=216,closed=1136,calls=7760,contacts=1020)
r=fresh['result']
assert r['stats']==dict(n=1136,unsafe=224,supported=232,miss=0,restored=24,uncertain=216,closed=1120,calls=9752,contacts=544)
assert len(r['delta'])==656 and not r['lost']and len(r['opened'])==16 and all(k.endswith('/no_exit')for k in r['opened'])
for k,a in r['delta'].items():
    oldcase=fresh['base'][k]
    assert a['contacts']<=1 and a['wire'][0]==oldcase['wire'][0] and a['stream'][:3]==oldcase['stream'][:3]
    if 'P'in a['path']and 'P'not in oldcase['path']:assert fresh['labels'][k]in ('correct','support')
first=json.loads((correction/'out/fresh.json').read_bytes())
assert first['base']==fresh['base']
initial=first['base']|first['result']['delta']
final=fresh['base']|r['delta']
assert {k for k in initial if initial[k]!=final[k]}=={k for k in initial if '/read_currency/'in k}
assert all(initial[k]['path']=='BRQP'and final[k]['path']=='BRX' for k in initial if initial[k]!=final[k])
mix=get('shelves')
assert len(mix['control'])==128 and mix['source']==mix['distribution']==ns['digest'](mix['control']|mix['delta'])
for k,a in (mix['control']|mix['delta']).items():
    assert a['path']==dict(early='BX',match='BQP',read_drift='BRX',read_exact='BRQP',bundle='BQP',revised='BQP',extra_line='BX',alternatives='BQP')[k.split('/')[2]]
life=get('lifetime')
assert len(life['source'])==len(life['V'])==200 and life['source']==life['distribution']
for k,v in life['source'].items():
    must=k.split('/')[-1]in 'remove_wrong remove_missing split rewrite read_wrong read_missing failed new_unit'.split()
    assert v[-1]['unclear']==must==bool(v[-1]['hold'])
    if must:assert set(v[-1]['hold'][1])=={'seller','pack_size'}
assert get('charge-alias')==dict(at=32,cv=32,pay=32,name=32,u=28,checked=32,invalid=320)
assert len(read('charge-alias'))==22
proof=dict(identity=dict(bytes=len(raw),sha256=pin),control=sha(old),source=source,archive_control=prior,legacy=decision,decision=revision,release='hold',submitted=False,paid=False,
    recipes={name:sha((b/name).read_bytes())for name in ('replay.md','properties.md','challenge.md','decision.md')},
    evidence={f.name:sha(f.read_bytes())for f in sorted(z.iterdir())if f.name!='verified.json'})
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n')
assert get('verified')==proof
print(pin,len(raw),len(proof['evidence']),gate['compared'])
VERIFY92
```

## Exclusive archive

Use after a verified distribution commit.

```bash
python3 -IB - <<'FREEZE91'
import json,sys,subprocess,re,hashlib
from pathlib import Path
from types import SimpleNamespace
root=Path('forks/fork_4')
b=root/'analysis/v92-build'
target=root/'agent_v92.py'
gate=root/'dist/gate-v92.json'
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
for path in [root/'agent.py',root/'dist/agent.py',b/'README.md',b/'replay.md',b/'out/verified.json']:
    assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(path)])
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
proof=json.loads((b/'out/verified.json').read_bytes())
assert proof['release']=='hold' and proof['identity']['sha256']==hashlib.sha256(raw).hexdigest()
prepared=Path('/tmp/oro-f4-v1/v92-build/freeze/out/build.json')
data=json.loads(prepared.read_bytes())
first=json.loads((b/'out/gate.json').read_bytes())
assert first['ok'] and data['ok'] and data['compared']>=first['compared']>=510
assert data['artifact_sha256']==first['artifact_sha256']==proof['identity']['sha256']
assert data['artifact']==str(root/'dist/agent.py')
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
with gate.open('xb') as f:f.write(prepared.read_bytes())
builder.freeze(data,SimpleNamespace(json=gate,version=92,label='Keep seller and pack restrictions together until a verified correction'))
assert target.read_bytes()==raw
record=json.loads(target.with_suffix('.json').read_bytes())
assert record['version']==92 and record['artifact']==proof['identity'] and not record['paid_evaluations'] and not record['submissions']
print(data['compared'],record['build_commit'])
FREEZE91
```

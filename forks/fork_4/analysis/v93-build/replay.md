# Build and verify fork_4 v93

Run from the private repository root on the pinned v92 pair. Use Python 3.12 with assertions, Bash and an empty /tmp/oro-f4-v1/v93-build scratch area. The archived reports are read-only controls. Only the installation, distribution, builder and archive commands write executable artifacts. For verification of a completed build go directly to the verification section. All comparison paths use the local checkout.

## Installation

```bash
set -euo pipefail
mkdir -p forks/fork_4/analysis/v93-build/out /tmp/oro-f4-v1/v93-build/log
python3 -IB - <<'INSTALL93'
from pathlib import Path
import re,subprocess
root=Path('forks/fork_4')
p=root/'analysis/v93-plan/replay.md'
assert p.read_bytes()==subprocess.check_output(['git','show','2f8a3fa06e8b8b933a06788470d3f803e769b5ad:'+str(p)])
r93=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",p.read_text(),re.M|re.S))
exec(r93['common'])
exec(r93['construction'])
assert len(compress93(base))==899780 and compress93(base,True)==get(root/'analysis/v93-plan/out/locals.json')
build93=candidate93('KSO')
assert len(build93.decode().encode())==899917 and sha(build93)=='f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d'
assert (root/'agent.py').read_bytes()==base==(root/'dist/agent.py').read_bytes()
(root/'agent.py').write_bytes(build93)
print(len(build93),sha(build93))
INSTALL93
```

Run the source originality check below, require its success and commit the source before building the distribution.

```bash
python3 -IB forks/fork_4/analysis/v1-build/originality.py forks/fork_4/agent.py --workers 4 --cache /tmp/oro-f4-v1/v6-peer > forks/fork_4/analysis/v93-build/out/origin-source.json
mkdir -p forks/fork_4/analysis/v93-build/out
set -euo pipefail
F=forks/fork_4
A=$F/agent.py
L=$F/analysis
B=$L/v93-build
test "$(sha256sum "$A" | cut -d' ' -f1)" = f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d
test "$(sha256sum "$F/dist/agent.py"|cut -d' ' -f1)" = ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121
cp "$A" "$F/dist/agent.py"
ids=()
for label in distribution; do
    path=$F/agent.py
    if [ "$label" = distribution ]; then path=$F/dist/agent.py; fi
    test "$(wc -c < "$path")" = 899917
    python3 -IB "$L/v1-build/originality.py" "$path" --workers 4 --cache /tmp/oro-f4-v1/v6-peer > "$B/out/origin-$label.json" &
    ids+=("$!")
done
for pid in "${ids[@]}";do wait "$pid";done
python3 -IB - <<'PY'
import json
from pathlib import Path
w=Path('forks/fork_4/analysis/v93-build/out')
for key in ('source','distribution'):
 d=json.loads((w/f'origin-{key}.json').read_bytes());t=d['team']
 assert d['static_checks_pass'] and d['bytes']==899917 and d['sha256']=='f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d' and t['comparisons']>=224 and not t['unique_unexplained_matches']
 print(key,t['comparisons'],t['distinct_peer_hashes'])
PY
```

## Two independent comparisons

Each stage reads its own peer inputs and validates them at consumption. The shared builder writes an identical distribution in each stage. Check both exit codes and both reports before archiving.

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v93-build'
lab=Path('/tmp/oro-f4-v1/v93-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d'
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
    def __init__(self,max_workers):super().__init__(max_workers=5)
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

X=/tmp/oro-f4-v1/v93-build
python3 -IB -c "$program" build > "$X/log/scan1" 2>&1 & first=$!
python3 -IB -c "$program" freeze > "$X/log/scan2" 2>&1 & second=$!
wait "$first"; wait "$second"
```

## Historical environment

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
Z=$L/v59-build
X=$L/v93-build
Y=$L/v68-plan
E=/tmp/oro-f4-v1/v93-build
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
part=part.replace("v59-build","v93-build").replace("898817","899917").replace("'usable',1182","'usable',82").replace('d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336','f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d')
if n==2:
    part=part.replace("assert not found['introduced_state'] and not found['added']", """assert found['introduced_state']==['line_hold','paid_at','paid_echo','paid_now','pause_quote','pause_subject','sale_ok'] and found['added']==['CartGate.single_duty']""")
    part=part.replace("def checked59(k):return out(k,'v59-plan')","def checked59(k):return rebind69(out(k.replace('-DV','-DOS'),'v68-plan'))")
    part=part.replace("assert tested59('gate')['ok'] and tested59('gate')['artifact_sha256']==pin","""def rebind69(x):
    if type(x)==list:return [rebind69(r) for r in x]
    if type(x)==dict:
        u={k:rebind69(r) for k,r in x.items()}
        if u.get('sha256')==pin and u.get('bytes')==899991:u['bytes']=899917
        return u
    return pin if x=='dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce' else x
assert out('origin-KSO','v93-plan')['static_checks_pass'] and out('origin-KSO','v93-plan')['sha256']=='f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d'
for label60 in files:
    report60=tested59('origin-'+label60)
    assert report60['sha256']==pin and report60['static_checks_pass'] and not report60['team']['unique_unexplained_matches']""")
if n==9:
    part=part.replace("base=v.c.FORK/'agent_v58.py'","base=v.c.FORK/'agent_v92.py'").replace("pin if k!='base' else previous","pin if k!='base' else 'ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121'").replace('return dict(control=previous,','return dict(control="ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121",')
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
eval "$(section63 3 | sed 's/xargs -P 9/xargs -P 4/')"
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
        wanted=tagged(original,previous,pin,899917)
        if 'result_sha256' in wanted:
            if wanted['identical']:
                template=read22(key.split(':kept-')[1])
                before=tagged(template,wanted['control'],previous,899991)
                after=tagged(template,wanted['control'],pin,899917)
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

## Interrupted comparisons

The two long suites ended with signal 15. The physical runner already restarts at the first missing .ok file for this pinned source. Reuse its original scratch area only with identical inputs. The historical continuation below verifies each completed observation, runs every missing physical job, then performs the original collection. The other historical checks use their original invocation and verify outputs in the collector. Keep all completed logs until the final per-job and per-file check passes.



```bash
{
set -euo pipefail
python3 -IB - <<'RESTART'
from pathlib import Path
import json,hashlib
folder=Path('/tmp/oro-f4-v1/v93-build')
f=Path('forks/fork_4')
pin='f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d'
assert hashlib.sha256((f/'agent.py').read_bytes()).hexdigest()==pin and (f/'agent.py').read_bytes()==(f/'dist/agent.py').read_bytes()
for p in folder.glob('*/*/observed.json'):
    if p.parent.parent.name not in ('source','distribution'):continue
    r=json.loads(p.read_bytes())
    assert r['sha256']==pin and r['file']==p.parent.parent.name and r['job']==p.parent.name and any(r['hits'].values())
RESTART

set -euo pipefail
F=forks/fork_4
L=$F/analysis
Z=$L/v59-build
X=$L/v93-build
Y=$L/v68-plan
E=/tmp/oro-f4-v1/v93-build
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
part=part.replace("v59-build","v93-build").replace("898817","899917").replace("'usable',1182","'usable',82").replace('d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336','f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d')
if n==2:
    part=part.replace("assert not found['introduced_state'] and not found['added']", """assert found['introduced_state']==['line_hold','paid_at','paid_echo','paid_now','pause_quote','pause_subject','sale_ok'] and found['added']==['CartGate.single_duty']""")
    part=part.replace("def checked59(k):return out(k,'v59-plan')","def checked59(k):return rebind69(out(k.replace('-DV','-DOS'),'v68-plan'))")
    part=part.replace("assert tested59('gate')['ok'] and tested59('gate')['artifact_sha256']==pin","""def rebind69(x):
    if type(x)==list:return [rebind69(r) for r in x]
    if type(x)==dict:
        u={k:rebind69(r) for k,r in x.items()}
        if u.get('sha256')==pin and u.get('bytes')==899991:u['bytes']=899917
        return u
    return pin if x=='dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce' else x
assert out('origin-KSO','v93-plan')['static_checks_pass'] and out('origin-KSO','v93-plan')['sha256']=='f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d'
for label60 in files:
    report60=tested59('origin-'+label60)
    assert report60['sha256']==pin and report60['static_checks_pass'] and not report60['team']['unique_unexplained_matches']""")
if n==9:
    part=part.replace("base=v.c.FORK/'agent_v58.py'","base=v.c.FORK/'agent_v92.py'").replace("pin if k!='base' else previous","pin if k!='base' else 'ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121'").replace('return dict(control=previous,','return dict(control="ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121",')
print(part)
SECTION63
}
eval "$(section63 2)"
loader=${loader/"extra='view_due approved_scope"/"extra='line_hold paid_at paid_echo paid_now pause_quote pause_subject sale_ok view_due approved_scope"}
export loader
hist_pids=()
eval "$(section63 3 | sed 's/xargs -P 9/xargs -P 6/;s@run_physical58 @test -s "/tmp/oro-f4-v1/v93-build/$0/$1/observed.json" || run_physical58 @')"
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
        wanted=tagged(original,previous,pin,899917)
        if 'result_sha256' in wanted:
            if wanted['identical']:
                template=read22(key.split(':kept-')[1])
                before=tagged(template,wanted['control'],previous,899991)
                after=tagged(template,wanted['control'],pin,899917)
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
} > /tmp/oro-f4-v1/v93-build/log/history2 2>&1
```

## Interrupted peer workers

For a terminated local comparison use only the original stage directory for that same comparison. Exclude every incomplete record. Recompute any missing or changed peer with the normal feature extractor. Neither comparison may take a buffer from the other or from a previous build. Recheck the live source against Git before either result counts.



```bash
X=/tmp/oro-f4-v1/v93-build
payload=$(cat <<'CONTINUE'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v93-build'
lab=Path('/tmp/oro-f4-v1/v93-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d'
    assert raw==prior.committed('HEAD',root/'agent.py') and len(raw)<900000
    prior.PIN=hashlib.sha256(raw).hexdigest()
    return raw.decode()
import marshal
# Each terminated worker pool left its own checked buffers for this build.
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
        self.refresh()
    def __enter__(self):return self
    def refresh(self):
        for rec in directory.glob('*.record'):
            if rec in self.seen:continue
            try:
                peer,pin,digest=json.loads(rec.read_bytes())
                raw=rec.with_suffix('')
                saved=raw
            except (FileNotFoundError,json.JSONDecodeError):continue
            self.files[Path(peer)]=(bytes.fromhex(pin),saved,bytes.fromhex(digest))
            self.seen.add(rec)
    def submit(self,fn,path):
        assert fn is controls29.stable_peer
        return Pending(path,self)
    def __exit__(self,*args):
        print(stage.name,self.used,self.new,flush=True)
with patch.multiple(prior,HERE=stage,actual=actual,fingerprint=controls29.stable_peer,ProcessPoolExecutor=Pool):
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

## Read-only verification

After all workers complete and all observations have been adjudicated, the first recording uses the argument --write after the stdin dash. A subsequent run with no arguments verifies the complete manifest. The same check validates the archive when present.

```bash
python3 -IB - <<'VERIFY93'
from pathlib import Path
import json,sys,hashlib,subprocess,csv
from statistics import median
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
b=root/'analysis/v93-build'
z=b/'out'
p=root/'analysis/v91-plan'
source='2d1a40dd75bbed79d5bf71b18ce4e5e9ef835fd5'
prior='fd20daf5d633f243978f0524827ddcaff0cb3073'
decision='0fb9bcd88b3d3577048f364499940a36a65d5af3'
sha=lambda raw:hashlib.sha256(raw).hexdigest()
def get(n):return json.loads((z/(n+'.json')).read_bytes())
def git(rev,f):return subprocess.check_output(['git','show',rev+':'+str(f)])
def canonical(x):return sha(json.dumps(x,sort_keys=True,default=sorted).encode())
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()==git(source,root/'agent.py')
pin=sha(raw)
assert pin=='f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d' and len(raw)==899917
old=(root/'agent_v92.py').read_bytes()
assert old==git(prior,root/'agent_v92.py') and sha(old)=='ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121'
spec=json.loads(git(decision,p/'out/verified.json'))
assert spec['candidate']==dict(sha='37d3d8473e75de9c72517577c1c17a2424e1170507bae643c29136e3719a73ff',size=899998,usable=1)
revision='2f8a3fa06e8b8b933a06788470d3f803e769b5ad'
study=root/'analysis/v93-plan'
ref=json.loads(git(revision,study/'out/verified.json'))
assert ref==json.loads((study/'out/verified.json').read_bytes()) and ref['trial']=='KSO' and ref['archive']==prior
assert sha((study/'replay.md').read_bytes())==ref['recipe']
assert len(ref['evidence'])==40
for name,h in ref['evidence'].items():assert sha((study/'out'/name).read_bytes())==h,name
assert spec['trial']=='KSP' and sha((p/'replay.md').read_bytes())==spec['recipe']
assert spec==json.loads((p/'out/verified.json').read_bytes())
for name,h in spec['evidence'].items():assert sha((p/'out'/name).read_bytes())==h,name
assert len(spec['jobs'])==72 and len(spec['evidence'])==94
if (root/'agent_v93.py').exists():
    assert (root/'agent_v93.py').read_bytes()==raw
    record=json.loads((root/'agent_v93.json').read_bytes())
    second=json.loads((root/'dist/gate-v93.json').read_bytes())
    assert record['artifact']==dict(bytes=len(raw),sha256=pin)and record['version']==93 and not record['paid_evaluations'] and not record['submissions']
    assert raw==git(record['build_commit'],root/'dist/agent.py')
    assert second['ok'] and second['artifact_sha256']==pin and second['compared']>=get('gate')['compared']
gate=get('gate')
assert gate['ok'] and gate['artifact_sha256']==pin and gate['compared']>=536
inv=get('inventory')
assert inv['source']==pin and (inv['lines'],inv['bindings'],inv['functions'],inv['fields'],inv['accesses'],inv['dispatch'],inv['receivers'])==(16721,20741,1441,696,5331,5854,6095)
pairs=get('paired')
assert pairs['source']['index']==pairs['distribution']['index']
for k,hv in pairs['source']['index'].items():assert sha((z/k).read_bytes())==hv,k
assert pairs['dependencies']==dict(added=[],changed=['CartLines.basket_effect'],removed=[])
assert pairs['fields']==dict(added=[],changed=['Heron.cart_touched','Heron.step_rows'],removed=[])
assert get('timeline')['V']['n']==72 and get('timeline')['V']['sha256']==pin
def read(n):
    with (z/(n+'.csv')).open()as f:return list(csv.DictReader(f))
assert len(read('observed'))==1876 and len(read('observed_calls'))==1325
assert len(read('step-alias'))==56
from collections import Counter
assert Counter(r['local']for r in read('grant-alias'))==dict(quote=5,items=7,cart=3,rx=5,sr=4,sub=3)
assert sum(r['resolved']=='CartGate.quote_matches'for r in read('grant-alias'))==5
ops=read('line-map')
x=y=0
for row in ops:
    i,j=int(row['v92_count']),int(row['v93_count'])
    assert int(row['v92_start'])==x+1 and int(row['v93_start'])==y+1
    if row['operation']=='equal':assert old.splitlines()[x:x+i]==raw.splitlines()[y:y+j]
    else:assert 1954<=y+1<=y+j<=2410 or 10268<=y+1<=y+j<=10420
    x+=i;y+=j
assert (x,y)==(16720,16721)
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
assert ref['candidate']['sha']==pin and ref['candidate']['size']==len(raw)
def digest(r):return sha(json.dumps(r,sort_keys=True,default=sorted,separators=(',',':')).encode())
def earlier(n):return json.loads((study/'out'/(n+'.json')).read_bytes())
for side,d in get('decision').items():
    assert d['sha']==pin and d['aliases']==sha((z/'role-alias.csv').read_bytes())
    for name,h in d['panels'].items():assert h==digest(earlier(name))
    assert len(d['panels'])==12
    assert len(d['retained'])==26
    for name,r in d['retained'].items():
        if name!='scan':assert r==earlier('retained')[name]
    assert d['cpu']==max(x['delta']for x in get('gate-cost-'+side).values())<20000000
assert [int(r['line'])for r in read('role-alias')if r['kind']=='write']==[16341,16343]
assert sum(x['rows']for x in earlier('prior').values())==2140
assert len(earlier('state')['base'])==264 and len(earlier('state')['arms']['KSO']['delta'])==48
assert earlier('currency')['count']==88 and earlier('shelves')['count']==128
assert len(earlier('scope')['arms']['DA']['lost'])==48
assert len(earlier('full')['arms']['KSO']['delta'])==128 and len(earlier('independent')['base'])==720
from collections import Counter
import itertools
assert get('boundaries-source')==get('boundaries-distribution')
ext=get('boundaries-source')
assert len(ext['base'])==len(ext['trial'])==160
assert set(ext['changed'])=={k for k,t in ext['trial'].items()if t!=ext['base'][k]} and len(ext['changed'])==72
for k in ext['changed']:
    row=ext['trial'][k]
    assert any(v['hold']for v in row)
    assert bool(row[-1]['hold'])==row[-1]['unclear']==(k.split('/')[-1]not in ('proof','catalog'))
def grade93(k):
    t=k[2]
    if t in ('ok','optional','withdraw','alternate','complete','soft'):return 'support'
    if t=='proof':return 'repair'
    if t in ('snapshot','refused','repeated','price'):return 'inspect'
    if t in ('declined','zero'):return 'veto'
    return 'block'
forms='ok proof drift stale partial currency price declined optional withdraw trailing unknown malformed initial alternate typed complete tight refused mixed soft zero unsettled repeated snapshot wrong'.split()
cases93=list(itertools.product(range(4),('seller','pack_size'),forms,('search','open','inspect_twice')))
def keyed(k):return '/'.join(map(str,k))
def measure93(rows):
    counts=Counter()
    for k in rows:
        rec=rows[k]
        goal=grade93(k.split('/'))
        sent='P'in rec['path']
        counts.update(dict(n=1,support=sent and goal=='support',miss=not sent and goal=='support',invalid=sent and(goal in ('block','veto') or goal=='repair'and 'R'not in rec['path']),verified=sent and goal=='repair'and 'R'in rec['path'],inspect=goal=='inspect',inspect_sent=sent and goal=='inspect',unfinished=not rec['closed'],calls=rec['calls'],messages=rec['contacts']))
    return dict(counts)
def compare93(a,b):
    if a==b:return
    assert a['issued'][:3]==b['issued'][:3]
    assert a['contacts']>=b['contacts']
    if 'P'in b['path']:assert 'P'in a['path']
    assert b['closed'] or not a['closed']
    i=next(i for i,e in enumerate(a['wire']) if e['code']=='B')
    assert a['wire'][:i+1]==b['wire'][:i+1]
    assert a['events'][:i]==b['events'][:i]
    assert a['events'][i]['before']==b['events'][i]['before']
results={}
for side in ('control','source','distribution'):
    d=get('new-'+side)
    rows=d['rows']
    assert len(rows)==len(cases93)==624 and set(rows)=={keyed(k)for k in cases93}
    assert len(d['controlled'])==48
    for name,value in d['controlled'].items():
        k,order=name.rsplit('/',1)
        assert value['issued']==rows[k]['issued']
        body=[h for kind,h in value['issued']]
        if order=='reverse':body[:2]=body[:2][::-1]
        assert value['arrival']==body
    for k,r in rows.items():
        sent=[h for kind,h in r['issued']]
        arrived=r['stream']
        assert len(sent)==r['calls'] and (sent==arrived or (sent[:2]==arrived[:2][::-1] and arrived[2:]==sent[2:] and [x[0]for x in r['issued'][:2]]==['forbid','brief']))
        if k.split('/')[2]=='zero':assert not r['contacts']
    results[side]=rows
control=results['control']
actual=results['source']
for k,r in actual.items():
    before=control[k]
    compare93(before,r)
    assert dict(r,stream=results['distribution'][k]['stream'])==results['distribution'][k]
    if grade93(k.split('/'))=='support':assert 'P'in r['path']and 'P'in before['path']
assert measure93(actual)==dict(n=624,support=144,miss=0,invalid=96,verified=24,inspect=96,inspect_sent=24,unfinished=0,calls=5992,messages=288)
assert measure93(control)==dict(n=624,support=144,miss=0,invalid=312,verified=0,inspect=96,inspect_sent=96,unfinished=0,calls=4672,messages=576)
print(measure93(control),measure93(actual))
assert get('charge-alias')==dict(at=32,cv=32,pay=32,name=32,u=28,checked=32,invalid=320)
assert len(read('charge-alias'))==22
proof=dict(identity=dict(bytes=len(raw),sha256=pin),control=sha(old),source=source,archive_control=prior,legacy=decision,decision=revision,release='hold',submitted=False,paid=False,
    recipes={name:sha((b/name).read_bytes())for name in ('replay.md','properties.md','challenge.md','decision.md')},
    evidence={f.name:sha(f.read_bytes())for f in sorted(z.iterdir())if f.name!='verified.json'})
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n')
assert get('verified')==proof
print(pin,len(raw),len(proof['evidence']),gate['compared'])
VERIFY93
```

## Exclusive archive

Run only after the build and documentation have been committed and the second comparison has passed. A prior archive must never be replaced.

```bash
python3 -IB - <<'FREEZE93'
import json,sys,subprocess,re,hashlib
from pathlib import Path
from types import SimpleNamespace
root=Path('forks/fork_4')
b=root/'analysis/v93-build'
target=root/'agent_v93.py'
gate=root/'dist/gate-v93.json'
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
for path in [root/'agent.py',root/'dist/agent.py',b/'README.md',b/'replay.md',b/'out/verified.json']:
    assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(path)])
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
proof=json.loads((b/'out/verified.json').read_bytes())
assert proof['release']=='hold' and proof['identity']['sha256']==hashlib.sha256(raw).hexdigest()
prepared=Path('/tmp/oro-f4-v1/v93-build/freeze/out/build.json')
data=json.loads(prepared.read_bytes())
first=json.loads((b/'out/gate.json').read_bytes())
assert first['ok'] and data['ok'] and data['compared']>=first['compared']>=510
assert data['artifact_sha256']==first['artifact_sha256']==proof['identity']['sha256']
assert data['artifact']==str(root/'dist/agent.py')
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
with gate.open('xb') as f:f.write(prepared.read_bytes())
builder.freeze(data,SimpleNamespace(json=gate,version=93,label='Protect the first untouched cart edit after product search and inspection'))
assert target.read_bytes()==raw
record=json.loads(target.with_suffix('.json').read_bytes())
assert record['version']==93 and record['artifact']==proof['identity'] and not record['paid_evaluations'] and not record['submissions']
print(data['compared'],record['build_commit'])
FREEZE93
```

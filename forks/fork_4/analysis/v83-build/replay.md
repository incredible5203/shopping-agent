# fork_4 v83 local build and archive

Use the private ORO Git root, Bash, isolated Python, a disposable checkout of `4701737dbcaf84e3a0fbe4eb09f707d1d3f63c19` and fresh scratch paths. Retain the earlier inputs from [v82](../v82-build/replay.md). Each numbered archive is immutable. Install only before the v83 archive exists. Run the verification block by itself on the recorded build with the original working and distribution files. A fresh reconstruction has its own source commit and run-specific measurements. Set the verification revision to that new commit before writing a new manifest. Copy the four executable build documents into the disposable checkout before running them. The final inventory also needs the fork_2 v97 archive from 70ef9493927c8e5c06bff107f6dd57c6b4e6d58c in the comparison tree. Re-run the local inventory step after that archive is present. Use the supplemental check in the merchant document before the final verifier.

## Installation

Check the decision and reconstruct the exact selected variant. Commit the working source alone after this block. The recorded revision is `4898cd879e8dae21c6542510bfe0342bf47c2d63`.

```bash
python3 -IB - <<'SETUP83'
from pathlib import Path
import hashlib,sys,subprocess,re,json
f=Path('forks/fork_4')
p=f/'analysis/v83-plan'
src=f/'agent.py'
base=(f/'agent_v82.py').read_bytes()
assert __debug__ and sys.version_info[:2]==(3,12) and src.read_bytes()==base==(f/'dist/agent.py').read_bytes()
assert not any((f/name).exists() for name in ('agent_v83.py','agent_v83.json','dist/gate-v83.json'))
rev='4701737dbcaf84e3a0fbe4eb09f707d1d3f63c19'
def pinned(path):
    raw=path.read_bytes()
    assert raw==subprocess.check_output(['git','show',rev+':'+str(path)])
    return raw
doc=pinned(p/'replay.md')
manifest=json.loads(pinned(p/'out/verified.json'))
assert hashlib.sha256(doc).hexdigest()==manifest['recipe']
assert hashlib.sha256(base).hexdigest()=='c51293bcd7ae3752fc8815c9e5069848e77e2e9a846cc99672d99f7d5a2dbfef'
for name,digest in manifest['evidence'].items():assert hashlib.sha256((p/'out'/name).read_bytes()).hexdigest()==digest
assert manifest['trial']=='TKRDWAG'
g={}
exec(doc.decode().split('### common\n\n```python\n',1)[1].split('\n```',1)[0],g)
target=g['trial'](manifest['trial'])
assert manifest['candidate']['sha']==hashlib.sha256(target).hexdigest() and len(target)==manifest['candidate']['bytes']
assert hashlib.sha256(target).hexdigest()=='36baa0aa845d46ae12480a3dea3e8c262cc13f2b0c27ecc8b279e39ed6ae23a6' and len(target.decode().encode())==899994<900000
assert manifest['candidate']['changed']==['HrCore.deferred_offer']
for marker,i in [(b'  def deferred_offer(',0),(b'  def display_row(',1)]:assert base.split(marker,1)[i]==target.split(marker,1)[i]
assert base==pinned(f/'agent_v82.py') and manifest['baseline']==hashlib.sha256(base).hexdigest()
compile(target,str(src),'exec')
assert src.read_bytes()==base
src.write_bytes(target)
print(len(target),hashlib.sha256(target).hexdigest())
SETUP83
```

## Distribution and local inventory

Check the actual byte count before comparing peers. Use the same shared builder with integrity-checked temporary storage for independent fresh passes. The builder reads the committed source. Use nine workers for the first pass and five for the independent archive pass. The two phases can run concurrently in their own temporary directories. Discard incomplete passes. Each gate collects its own features.

```bash
mkdir -p forks/fork_4/analysis/v83-build/out
set -euo pipefail
F=forks/fork_4
A=$F/agent.py
L=$F/analysis
B=$L/v83-build
test "$(sha256sum "$A" | cut -d' ' -f1)" = 36baa0aa845d46ae12480a3dea3e8c262cc13f2b0c27ecc8b279e39ed6ae23a6
cmp "$F/dist/agent.py" "$F/agent_v82.py"
cp "$A" "$F/dist/agent.py"
ids=()
for label in source distribution; do
    path=$F/agent.py
    if [ "$label" = distribution ]; then path=$F/dist/agent.py; fi
    test "$(wc -c < "$path")" = 899994
    python3 -IB "$L/v1-build/originality.py" "$path" --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$B/out/origin-$label.json" &
    ids+=("$!")
done
for pid in "${ids[@]}";do wait "$pid";done
```

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v83-build'
lab=Path('/tmp/oro-f4-v1/v83-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='36baa0aa845d46ae12480a3dea3e8c262cc13f2b0c27ecc8b279e39ed6ae23a6'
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
    def __init__(self,max_workers):super().__init__(max_workers=9)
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

## Environment

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
Z=$L/v59-build
X=$L/v83-build
Y=$L/v68-plan
E=/tmp/oro-f4-v1/v83-build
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
part=part.replace("v59-build","v83-build").replace("898817","899994").replace("'usable',1182","'usable',5").replace('d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336','36baa0aa845d46ae12480a3dea3e8c262cc13f2b0c27ecc8b279e39ed6ae23a6')
if n==2:
    part=part.replace("assert not found['introduced_state'] and not found['added']", """assert found['introduced_state']==['paid_at','paid_echo','paid_now','pause_quote','sale_ok'] and found['added']==['CartGate.single_duty']""")
    part=part.replace("def checked59(k):return out(k,'v59-plan')","def checked59(k):return rebind69(out(k.replace('-DV','-DOS'),'v68-plan'))")
    part=part.replace("assert tested59('gate')['ok'] and tested59('gate')['artifact_sha256']==pin","""def rebind69(x):
    if type(x)==list:return [rebind69(r) for r in x]
    if type(x)==dict:
        u={k:rebind69(r) for k,r in x.items()}
        if u.get('sha256')==pin and u.get('bytes')==899991:u['bytes']=899994
        return u
    return pin if x=='dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce' else x
assert out('origin-TKRDWAG','v83-plan')['static_checks_pass'] and out('origin-TKRDWAG','v83-plan')['sha256']==pin
for label60 in files:
    report60=tested59('origin-'+label60)
    assert report60['sha256']==pin and report60['static_checks_pass'] and not report60['team']['unique_unexplained_matches']""")
if n==9:
    part=part.replace("base=v.c.FORK/'agent_v58.py'","base=v.c.FORK/'agent_v82.py'").replace("pin if k!='base' else previous","pin if k!='base' else 'c51293bcd7ae3752fc8815c9e5069848e77e2e9a846cc99672d99f7d5a2dbfef'").replace('return dict(control=previous,','return dict(control="c51293bcd7ae3752fc8815c9e5069848e77e2e9a846cc99672d99f7d5a2dbfef",')
print(part)
SECTION63
}
eval "$(section63 2)"
loader=${loader/"extra='view_due approved_scope"/"extra='paid_at paid_echo paid_now pause_quote sale_ok view_due approved_scope"}
export loader
```

## Regression jobs

Run in Bash with Environment loaded. The old allocation trace records its absolute return line. Check both source statements before accounting for four lines within the function and the separate change in the function start. The job matrix runs before the timed and repeated checks. Keep the two physical paths separate. A 34-record retained subset uses previously recorded outcomes with independently rebuilt hashes and sizes.

```bash
eval "$(section63 3 | sed 's/xargs -P 9/xargs -P 6/')"
```

```bash
eval "$(section63 9 | sed -n '30,99p')"
```

```bash
(
eval "$(section63 5 | sed 's/xargs -P 4/xargs -P 3/')"
)
```

```bash
(
eval "$(section63 4 | sed '/^proof59=/,$d')"$'\n)'
)
```

```bash
(
eval "$(section63 4 | sed -n '/^proof59=/,/^\$proof59"/p')"
eval "$(section59 8)"
)
```

```bash
(
eval "$(section63 4 | sed -n '/^proof59=/,/^\$proof59"/p')"
eval "$(section59 10 | sed 's/ PAYMENT STRESS STEPS/ PAYMENT STEPS/;s/in base source distribution;do/in source distribution;do/g')"
)
```

```bash
(
routing79=$(cat <<'RETMAP'
block_src79=block
def block(tag,d='v30-plan'):
    text=block_src79(tag,d)
    if (tag,d)==('ROUTED','v55-plan'):
        old="for r in actual['rows'].values():r['observed']['ret']-=shift"
        assert text.count(old)==1
        text=text.replace(old,"""for r in actual['rows'].values():
            line=r['observed']['ret']
            assert line==10588 and line-shift-4==11533
            assert src.read_text().splitlines()[line-1]==(v.c.FORK/'agent_v42.py').read_text().splitlines()[11532]=='    return fits(need,[n for _,n in available])'
            r['observed']['ret']-=shift+4""")
    return text
RETMAP
)
common="$common
$routing79"
eval "$(section63 4 | sed -e '2,/^proof59=/ { /^proof59=/!d; }' -e '/^eval .*section59 8/d' -e '/^eval .*section59 10/d' -e 's/xargs -P 5/xargs -P 3/')"
)
```

```bash
for label in source distribution;do
for job in STRESS;do
measure58 "$label" "$job" <<'PHYSICAL'
import dispatch27 as d
label,job=sys.argv[1:]
physical=files[label]
actual(physical)
hits={}
def project(k,folder='v30-plan'):
    return (block(k,folder).replace("v.LAB/(tag+'.py')","physical")
        .replace("v.LAB/(arm+'.py')","physical"))
def collect(k,data):
    x=norm35(data)
    if k=='sequence28':
        assert x=={t:trial58(k)[t] for t in ('base',arm)}
        name=k
        x=x[arm]
    else:
        assert k=='warnings-F'
        z=trial58(k)
        assert z==rebound(tested58('warnings-'+label))
        assert len(x['rows'])==len(z['rows'])==216
        assert {k for k in z['rows'] if z['rows'][k]!=x['rows'][k]}=={f'{n}/{j}/required' for n in (4,9) for j in ('direct','flag','reversed')}
        name=k[:-2]
    assert x['pin']==pin
    hits[name]=digest(x)
    write59('warnings-'+label,x)
def silent(*args,**kw):pass
sys.argv[1:]=[arm]
target=job
if job in ('PAYMENT','STRESS'):
    target='PAYMENT'
    sys.argv.append(job)
if job in ('INDEPENDENT57','BUNDLE','DUAL','FRESH'):
    target='STORES'
    sys.argv.append(job)
program=project(target,'v58-plan')
if job=='SEQUENCE28':
    program=program.replace("('base','B','F','T','Z')","('base','F')").replace("pin if tag=='base'","v.PIN if tag=='base'")
exec(program,dict(globals(),block=project,keep=collect,print=silent))
actual(physical)
assert len(hits)==1
print(label,job,hits,flush=True)
PHYSICAL
done
done
```

```bash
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
        wanted=tagged(original,previous,pin,899994)
        if 'result_sha256' in wanted:
            if wanted['identical']:
                template=read22(key.split(':kept-')[1])
                before=tagged(template,wanted['control'],previous,899991)
                after=tagged(template,wanted['control'],pin,899994)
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

## Matched trials, calls and financial paths

Source Environment again. The first two blocks define the adapters used in the rest of this section.

```bash
set -euo pipefail
export Q=/tmp/oro-f4-v1/v59-plan W=/tmp/oro-f4-v1/v59-build FREEZE63=b0d79f1aa28c47c5192b0529ecfcdc14c8f0e38e
export PLANNED67=b50d3ef861a23cb96eeb3330a4309247cea18fd6 FREEZE66=0377b857b111abf2e0ac389c5f6deb6db6bfb114
export PLANNED66=b473947ae0b856c01603140c2a3aa5606c8b998f FREEZE65=007ca8472fb89a67d7c06931a9be68bcb6dddd4c
export PLANNED64=070198053bbee44be7bc95d012094be1eef5eee1
export PLANNED65=58678e7698584e6093c81ee5eb304d33fb2578c1 FREEZE64=621a50de3f583954fbd717a87f8e7b900bde1324
block64() {
 python3 -IB - "$1" "$2" <<'EXTRACT64'
from pathlib import Path
import subprocess,re,os,sys
plan=sys.argv[1]=='plan'
p=Path('forks/fork_4/analysis')/('v64-plan' if plan else 'v63-build')/'replay.md'
s=p.read_bytes()
assert s==subprocess.check_output(['git','show',os.environ['PLANNED64' if plan else 'FREEZE63']+':'+str(p)])
print(re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",s.decode(),re.S)[int(sys.argv[2])])
EXTRACT64
}
eval "$(block64 build 7 | sed -e 's/b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284/36baa0aa845d46ae12480a3dea3e8c262cc13f2b0c27ecc8b279e39ed6ae23a6/g' -e 's@v63-build/out@v83-build/out@g' -e 's/dict(sha256=pin,bytes=899974)/dict(sha256="b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284",bytes=899974)/')"
program63="$program63
$(cat <<'EXTEND64'
paths['v63']=f/'agent_v63.py'
assert digest(paths['v63'].read_bytes())==prior63('verified')['candidate']['sha256']
book=getdocs(f/'analysis/v63-build/replay.md',os.environ['FREEZE63'])
def loadbuild63(name):return book.split("<<'"+name+"'\n",1)[1].split('\n'+name+'\n')[0]
study64=f/'analysis/v64-plan'
doc64=getdocs(study64/'replay.md',os.environ['PLANNED64'])
def read64(name):return doc64.split("<<'"+name+"'\n",1)[1].split('\n'+name+'\n')[0]
def prior64(k):return get(study64/'out'/(k+'.json'))
paths['v64']=f/'agent_v64.py'
assert prior64('verified')['candidate']==info('v64')
archive64=f/'analysis/v64-build'
book64=getdocs(archive64/'replay.md',os.environ['FREEZE64'])
def loadbuild64(name):return book64.split("<<'"+name+"'\n",1)[1].split('\n'+name+'\n')[0]
study65=f/'analysis/v65-plan'
doc65=getdocs(study65/'replay.md',os.environ['PLANNED65'])
def read65(name):return doc65.split("<<'"+name+"'\n",1)[1].split('\n'+name+'\n')[0]
def prior65(k):return get(study65/'out'/(k+'.json'))
src64=paths['v64'].read_text()
paths['v65']=f/'agent_v65.py'
assert prior65('verified')['candidate']==info('v65')
archive65=f/'analysis/v65-build'
book65=getdocs(archive65/'replay.md',os.environ['FREEZE65'])
def loadbuild65(name):return book65.split("<<'"+name+"'\n",1)[1].split('\n'+name+'\n')[0]
study66=f/'analysis/v66-plan'
doc66=getdocs(study66/'replay.md',os.environ['PLANNED66'])
def read66(name):return doc66.split("<<'"+name+"'\n",1)[1].split('\n'+name+'\n')[0]
def prior66(k):return get(study66/'out'/(k+'.json'))
src65=paths['v65'].read_text()
paths['v66']=f/'agent_v66.py'
assert prior66('verified')['candidate']==info('v66')
archive66=f/'analysis/v66-build'
book66=getdocs(archive66/'replay.md',os.environ['FREEZE66'])
def loadbuild66(name):return book66.split("<<'"+name+"'\n",1)[1].split('\n'+name+'\n')[0]
study67=f/'analysis/v67-plan'
doc67=getdocs(study67/'replay.md',os.environ['PLANNED67'])
def read67(name):return doc67.split("<<'"+name+"'\n",1)[1].split('\n'+name+'\n')[0]
def prior67(k):return get(study67/'out'/(k+'.json'))
src66=paths['v66'].read_text()
paths['v67']=f/'agent_v67.py'
assert prior67('verified')['candidate']==info('v67')
study68=f/'analysis/v68-plan'
doc68=getdocs(study68/'replay.md','2db58ecd59b9cffce766914a90923e7088f98ae6')
def prior68(k):return json.loads(json.dumps(get(study68/'out'/(k+'.json'))).replace('dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce',pin).replace('"bytes": 899991','"bytes": 899994'))
paths['v68']=f/'agent_v68.py'
paths['v82']=f/'agent_v82.py'
assert prior68('verified')['candidate']==dict(sha256=pin,bytes=899994)
EXTEND64
)"
study64="$program63"
run64() { simulation63 "$@"; }
export study64 program63
export -f simulation63 run64
pinned65() {
    python3 -IB - "$1" "$2" <<'PINNED65'
import sys,pathlib,subprocess,re,os
which=sys.argv[1]
folder='v65-plan' if which=='plan' else 'v64-build'
p=pathlib.Path('forks/fork_4/analysis')/folder/'replay.md'
s=p.read_bytes()
assert s==subprocess.check_output(['git','show',os.environ['PLANNED65' if which=='plan' else 'FREEZE64']+':'+str(p)])
print(re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",s.decode(),re.S)[int(sys.argv[2])])
PINNED65
}
pinned66() {
    python3 -IB - "$1" "$2" <<'PINNED66'
import sys,pathlib,subprocess,re,os
which=sys.argv[1]
folder='v66-plan' if which=='plan' else 'v65-build'
p=pathlib.Path('forks/fork_4/analysis')/folder/'replay.md'
s=p.read_bytes()
assert s==subprocess.check_output(['git','show',os.environ['PLANNED66' if which=='plan' else 'FREEZE65']+':'+str(p)])
print(re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",s.decode(),re.S)[int(sys.argv[2])])
PINNED66
}
pinned67() {
    python3 -IB - "$1" "$2" <<'PINNED67'
import sys,pathlib,subprocess,re,os
which=sys.argv[1]
folder='v67-plan' if which=='plan' else 'v66-build'
p=pathlib.Path('forks/fork_4/analysis')/folder/'replay.md'
s=p.read_bytes()
assert s==subprocess.check_output(['git','show',os.environ['PLANNED67' if which=='plan' else 'FREEZE66']+':'+str(p)])
print(re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",s.decode(),re.S)[int(sys.argv[2])])
PINNED67
}
```

```bash
from68() {
    python3 -IB - "$1" <<'PIN68'
from pathlib import Path
import subprocess,re,sys
p=Path('forks/fork_4/analysis/v68-build/replay.md')
data=p.read_bytes()
assert data==subprocess.check_output(['git','show','ed01e71a11fc3ad98094a97da23d147359bf548e:'+str(p)])
i=int(sys.argv[1])
assert i in (9,10,11,12)
body=re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",data.decode(),re.S)[i]
if i==12:
    before="assert all(p.read_text()==make68('DOS') for p in files.values())"
    assert body.count(before)==1
    body=body.replace(before,"assert make68('DOS')==(v.c.FORK/'agent_v68.py').read_text()\nassert all(actual(p) for p in files.values())")
print(body)
PIN68
}
```

```bash
for n in 4 14 15; do
    eval "$(pinned65 plan "$n" | sed -n '/^measure58 /,/^\(CONTRACT65\|CHECKSTAMP65\|REVOKE65\)$/p' | sed "s/^for label in .*/for label in ('source','distribution'):/")"
done
eval "$(pinned65 build 7 | sed "s/for label in ('v63','source','distribution'):/for label in ('source','distribution'):/")"
for n in 3 8 10 18; do
    eval "$(pinned65 plan "$n" | sed -E "s/save\('reserve-'/save('followup67-'/;/^export -f build64part/d;s/^simulation63 .* <<'/simulation63 source distribution <<'/;s/^methods=\[(.*)\]$/methods=[\1,'CartGate.required_payment_exit','CatalogNotes.change_needs','HrNotice.hr_recheckout','HrNotice.hr_sold_swap','HrVeto.hr_veto','HvBestEffort.hv_effort_fill','HvBestEffort.hv_effort_veto','HxDeclineNote.hx_decline_picks','CartGate.simple_sale','CartGate.simple_view','HrEndgame.hr_complete_basket','HvRepick.hv_repick','CartGate.grouped_reply','Ending.recorded','Runtime.current_supply_reply','Runtime.wire_reply','CartGate.grants','HrCore.display_row','HrCore.deferred_offer','CartGate.single_duty','CartGate.payment_warning','CartGate.quote_matches','CartGate.send_allowed','Loom.swap_checkout','Loom.cart_moves','HrAddCheck.hr_add_note','CartLines.basket_ok','HrCore.check_duties','SearchOpening.opening_queries','SearchStore.single_stated','SearchStore.stated_wanted']/;s/if ast.dump\(nodes\[k\]\)!=ast.dump\(reference\[k\]\)/if k not in reference or ast.dump(nodes[k])!=ast.dump(reference[k])/;s/'MT':set\(methods\)/'source':set(methods),'distribution':set(methods)/")"
done
eval "$(pinned65 build 8 | sed 's/simulation63 v63 /simulation63 /')"
simulation63 v82 source distribution <<'TRACE67'
sample=read64('COMBINATION64')
exec(sample.split('selected=sys.argv[-1]')[0])
fields.update(no={'history_answer':yes,'member_answer':'No.','ticket':4},actor={'history_reply':yes,'delegate_response':yea,'guest_answer':'Dispatch record.'},fee={'earlierReply':yes,'client_reply':'Only if shipping is included.','amount':4200},hidden={'former_response':yes,'actual_reply':'Wait.','message_count':3}, three={'history_answer':yes,'current_reply':yea,'message':'Sent by SMS.'}, only={'precedingReply':yes},cancel={'former_response':yes,'new_response':'Please cancel the order.','region':'east'},mirror={'past_answer':yes,'guest_reply':yea,'consumer_response':yes})
suffix=sample.split('md={}\n',1)[1]
suffix=suffix.replace("'pause','current'","'pause','current','cancel','mirror','three','only','actor','fee','hidden'").replace('denied=bool(obj.denied_key),current=',"cancelled=hasattr(obj,'cancel_at'),denied=bool(obj.denied_key),current=")
md={}
exec(suffix)
assert len(md)==3 and md['source']==md['distribution']
for t,hist in md.items():
    for form,r in hist.items():
        state=[x for x in r['trace'] if x['name']=='message_evidence' and x['step']==18][-1]
        print(t,form,state['consent'],state['cancelled'],r['row']['orders'])
TRACE67
```

```bash
eval "$(block64 build 5)"
eval "$(block64 build 6 | sed -e 's/in v62 source distribution/in source distribution/' -e '/^write59(.indmarket/i assert proof==checked59("indmarket-DV")')"
```

```bash
eval "$(block64 build 8 | sed -e 's/prior63(/prior68(/g;s/-PZ/-DOS/g' -e '/^    exec(body,dict(globals(),save=capture))/i\    if block in ("SUPPLEMENT63","ORDER63"):body=loadbuild63(block)\n    if block in ("PANEL64","FOLLOW64","READERS64"):body=read64(block)' -e 's/STRESS EDGE,PATHS;/STRESS EDGE,PATHS SUPPLEMENT63 ORDER63 PANEL64 FOLLOW64 READERS64;/' -e 's/-P 5/-P 2/')"
```

```bash
eval "$(from68 9)"
```

```bash
eval "$(from68 10)"
```

```bash
eval "$(from68 11)"
```

```bash
eval "$(from68 12)"
```

## Physical decision checks

Rerun the selected decision suites on both actual paths in isolated scratch directories. The common trial reader obtains the chosen body from the corresponding physical file. Scripts using historical file-based loaders resolve the same file through a temporary symbolic link under the scratch directory. The dedicated timing series runs separately. The action-chain comparison uses its deterministic results. Earlier probes retain their original graders. Run [the two-path comparison and graph rescan](physical.md), [the independent challenge](challenge.md) and [approval and state checks](properties.md). The following two additional checks retain the older approval and ranking controls. Compare all changed choice rows against the pinned selection, including the customer wording, later action and call count.

```bash
python3 -IB - <<'EXTRA75'
import hashlib,sys,subprocess,re,json
from pathlib import Path
assert __debug__ and sys.flags.isolated
root=Path('forks/fork_4')
lab=root/'analysis/v71-build'
out=root/'analysis/v83-build/out'
rev='920918267904d87d2b71314272e1bcb2b07a8bad'
old='060419d69ec41ade606b78afe807ad3ac4f4e1fc0db35c6cb888901cbf56eb12'
pin='36baa0aa845d46ae12480a3dea3e8c262cc13f2b0c27ecc8b279e39ed6ae23a6'
def sha(b):return hashlib.sha256(b).hexdigest()
def get(path):
    b=path.read_bytes()
    assert b==subprocess.check_output(['git','show',rev+':'+str(path)])
    return b
for label,path in [('source','agent.py'),('distribution','dist/agent.py')]:
    assert sha((root/path).read_bytes())==pin
result={}
for key in ('choice','cancel'):
    body=get(lab/(key+'.md')).decode().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
    prev=json.loads(get(lab/'out'/(key+'-fresh.json')))
    assert body.count(old)==1
    body=body.replace(old,pin)
    if key=='choice':
        body=body.replace('proxy=types.ModuleType(', "helpnames.update(('_total_locked','_no_retry'))\nproxy=types.ModuleType(")
        body=body.replace("if (root/'agent_v71.py').exists():assert read('agent_v71.py',v71)==b",
            f"assert sha((root/'agent_v71.py').read_bytes())=='{old}'")
    else:
        body=body.replace("len(src.encode())==899883 and P==expected['pin']",f"len(src.encode())==899994 and expected['pin']=='{old}'")
        proof="assert expected['sizes']['guarded']['sha256']==sha(arms['guarded'].encode())"
        assert body.count(proof)==1
        body=body.replace(proof,"""def segment(s):
    return s[s.index('  def rescue_plan(self):'):s.index('  def rescue_empty(self):')]
original=pinned(root/'agent_v71.py',expected['pin']).decode()
assert segment(original)==segment(src)
restored=original.replace(segment(original),segment(arms['guarded']))
assert expected['sizes']['guarded']['sha256']==sha(restored.encode())""")
    raw=subprocess.check_output([sys.executable,'-IB','-'],input=body.encode())
    x=json.loads(raw)
    if key=='choice':
        for k,r in x['arms'].items():
            if k=='v70':continue
            assert r['bytes']==prev['arms'][k]['bytes']+111
            if k in ('v71','dist'):assert r['sha']==pin
            prev['arms'][k].update(sha=r['sha'],bytes=r['bytes'])
    else:
        assert x['pin']==pin and prev['pin']==old
        for k,(n,delta,h) in x['bytes'].items():
            assert n==prev['bytes'][k][0]+(0 if k=='v70' else +111) and delta==n-899994
            if k in ('source','dist'):assert h==pin
        prev.update(pin=pin,bytes=x['bytes'])
    assert prev==x,key
    result[key]=dict(raw=sha(raw),pin=pin,control=old,behavior_preserved=True)
    print(key,result[key],flush=True)
(out/'inherited.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
EXTRA75
```

```bash
python3 -IB - <<'REGRESSION75'
from pathlib import Path
import subprocess,sys,json
folder=Path('forks/fork_4/analysis/v83-build')
for name in ('pay','voice','rank'):
    file=folder.parent/'v74-build'/(name+'.md')
    data=file.read_bytes()
    assert data==subprocess.check_output(['git','show','00ac445894d4746786df6d192f2fa6f17cac9e06:'+str(file)])
    s=data.decode().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
    assert s.count('7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9')==1
    s=s.replace('7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9','36baa0aa845d46ae12480a3dea3e8c262cc13f2b0c27ecc8b279e39ed6ae23a6')
    raw=subprocess.check_output([sys.executable,'-IB','-'],input=s.encode())
    report=json.loads(raw)
    ref=folder.parent/'v82-build/out'/(name+'-fresh.json')
    assert ref.read_bytes()==subprocess.check_output(['git','show','73395748d20f7d65c6318ba558ae028209049623:'+str(ref)])
    expected=json.loads(ref.read_bytes())
    assert expected['pins']['source']==expected['pins']['dist']=='c51293bcd7ae3752fc8815c9e5069848e77e2e9a846cc99672d99f7d5a2dbfef'
    expected['pins'].update(source='36baa0aa845d46ae12480a3dea3e8c262cc13f2b0c27ecc8b279e39ed6ae23a6',dist='36baa0aa845d46ae12480a3dea3e8c262cc13f2b0c27ecc8b279e39ed6ae23a6')
    if name=='voice':
        trial=json.loads((folder.parent/'v83-plan/out/chosen.json').read_bytes())
        assert trial['base']==expected['arms']['source']['rows']
        selected=trial['arms']['TKRDWAG']
        assert not selected['loss'] and len(selected['gain'])==len(selected['delta'])==15
        for key in ('source','dist'):
            arm=expected['arms'][key]
            arm['rows'].update(selected['delta'])
            arm.update(right=75,wrong=12)
    assert report==expected,name
    (folder/'out'/(name+'-fresh.json')).write_bytes(raw)
    print(name,len(raw),flush=True)
REGRESSION75
```

## Verification

Generate the manifest once on the final measurements by adding `--write` after the Python standard input argument in this block. Then use the unmodified block to verify all measurements and pins.

```bash
python3 -IB - <<'VERIFYBUILD83'
from pathlib import Path
import sys,json,hashlib,subprocess
assert __debug__
root=Path('forks/fork_4')
z=root/'analysis/v83-build/out'
plan=root/'analysis/v68-plan/out'
z59=root/'analysis/v82-build/out'
prior77='cafb05246e5b9b30448a80a2163e2ba2ec635977584ef1ecb781a05a06c41bda'
control='c51293bcd7ae3752fc8815c9e5069848e77e2e9a846cc99672d99f7d5a2dbfef'
old=root/'analysis/v58-build/out'
pin='36baa0aa845d46ae12480a3dea3e8c262cc13f2b0c27ecc8b279e39ed6ae23a6'
prev='b09c340ca74e2b73d45acb773cd4c84caeb7fce3f2a37557530a861693234cad'
rev='4898cd879e8dae21c6542510bfe0342bf47c2d63'
def read(p):return json.loads(p.read_bytes())
def get(k,p=z):return read(p/(k+'.json'))
def digest(b):return hashlib.sha256(b).hexdigest()
def canonical(v):return digest(json.dumps(v,sort_keys=True,default=sorted).encode())
def shown(v):return digest(json.dumps(v,sort_keys=True,ensure_ascii=False).encode())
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
        wanted=tagged(original,previous,pin,899994)
        if 'result_sha256' in wanted:
            if wanted['identical']:
                template=read22(key.split(':kept-')[1])
                before=tagged(template,wanted['control'],previous,899999)
                after=tagged(template,wanted['control'],pin,899994)
            else:
                before,after=original['trial'],wanted['trial']
            assert hash_row(before)==original['result_sha256'],key
            wanted['result_sha256']=hash_row(after)
        proofs[key]=wanted
        r['digest']=hash_row(wanted)
    assert len(proofs)==34
    return rows,proofs
def relocated(x,candidate,archive):
    import ast
    names={'rescue_receipt','rescue_plan','rescue_empty','rescue_checkout'}
    def collect(text):
        lines=text.splitlines()
        methods=[n for n in ast.walk(ast.parse(text)) if isinstance(n,ast.FunctionDef) and n.name in names]
        assert len(methods)==len(names)
        return {n.name:[(i,lines[i-1]) for i in range(n.lineno,n.end_lineno+1) if lines[i-1].strip()] for n in methods}
    if not hasattr(relocated,'snapshot'):
        relocated.snapshot=archive,candidate,collect(archive),collect(candidate)
    oldsrc,newsrc,before,after=relocated.snapshot
    assert oldsrc==archive and newsrc==candidate
    coords={}
    for name in names:
        assert [s for i,s in before[name]]==[s for i,s in after[name]]
        for (i,s),(j,t) in zip(before[name],after[name]):coords[i]=(name,j)
    def visit(r):
        if type(r)==list:
            for a in r:visit(a)
        if type(r)!=dict:return
        trace=r.get('trace')
        if type(trace)==list and trace and isinstance(trace[0],list) and trace[0][0] in names:
            if type(r.get('stop'))==int:
                assert r['stop'] in {t[1] for t in trace}
                r['stop']=coords[r['stop']][1]
            for t in trace:
                assert coords[t[1]][0]==t[0]
                t[1]=coords[t[1]][1]
        for a in r.values():visit(a)
    if x.get("stats") and all(str(k).isdigit() for k in x['stats']):
        from collections import Counter
        assert x["stats"]==dict(Counter(str(row['stop']) for row in x['rows'].values()))
        x['stats']={str(coords[int(k)][1]):n for k,n in x['stats'].items()}
    visit(x)
    return x
def rebind(x):
    if type(x)==list:return [rebind(t) for t in x]
    if type(x)==dict:
        u={k:rebind(v) for k,v in x.items()}
        if u.get('sha256')==pin:
            for k,n in [('bytes',899994),('usable',5)]:
                if k in u:u[k]=n
        return u
    return pin if x==prev else x
candidate=subprocess.check_output(['git','show',rev+':'+str(root/'agent.py')])
assert candidate==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()
assert digest(candidate)==pin and len(candidate)==899994<900000
before=(root/'agent_v82.py').read_bytes()
assert digest(before)==control
report=get('gate')
assert report['ok'] and report['artifact_sha256']==pin and report['compared']>=510
def pinned(p,rev):
    b=p.read_bytes()
    assert b==subprocess.check_output(['git','show',rev+':'+str(p)])
    return b
decision=root/'analysis/v78-plan'
older=root/'analysis/v77-state'
study=root/'analysis/v77-plan'
property_plan=root/'analysis/v79-plan'
newplan=root/'analysis/v80-plan'
chosen_plan=root/'analysis/v83-plan'
plan_rev='4701737dbcaf84e3a0fbe4eb09f707d1d3f63c19'
property79=json.loads(pinned(property_plan/'out/verified.json',plan_rev))
chosen=json.loads(pinned(chosen_plan/'out/verified.json',plan_rev))
state=json.loads(pinned(older/'out/verified.json',plan_rev))
initial=json.loads(pinned(study/'out/verified.json',plan_rev))
finance78=json.loads(pinned(decision/'out/verified.json',plan_rev))
previous=json.loads(pinned(z59/'verified.json','73395748d20f7d65c6318ba558ae028209049623'))
assert previous['source']=='d32ea0d91c0477ac27b1781e24acaf60bec9e920' and chosen['trial']=='TKRDWAG'
assert chosen['candidate']['sha']==pin and chosen['candidate']['bytes']==len(candidate)
assert previous['identity']==dict(sha256=control,bytes=len(before)) and chosen['baseline']==control
assert chosen['freeze']=='73395748d20f7d65c6318ba558ae028209049623' and chosen['distribution']=='eab28ec77e5f6bf328c8a86cdd693c683905d277'
assert len(previous['evidence'])==290 and len(chosen['evidence'])==36 and len(property79['evidence'])==43 and len(finance78['evidence'])==52 and len(state['evidence'])==89 and len(initial['evidence'])==77
for manifest,folder in [(previous,z59),(get('verified',newplan/'out'),newplan/'out'),(chosen,chosen_plan/'out'),(property79,property_plan/'out'),(finance78,decision/'out'),(initial,study/'out'),(state,older/'out')]:
    for path,h in manifest['evidence'].items():assert digest((folder/path).read_bytes())==h,path
recipe=pinned(chosen_plan/'replay.md',plan_rev)
assert digest(recipe)==chosen['recipe']
import re
ctx={}
s=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",recipe.decode(),re.S|re.M))['common']
exec(s.replace("assert base==(root/'agent.py').read_bytes()","assert len(base)==899999").replace("assert base==(root/'dist/agent.py').read_bytes()==subprocess","assert base==subprocess"),ctx)
assert ctx['trial']('TKRDWAG')==candidate
artifact=dict(bytes=len(candidate),sha256=pin)
assert candidate.count(b'paid_now')==candidate.count(b'sale_ok')==2
def now(x):
    if type(x)==list:return [now(v) for v in x]
    if type(x)==dict:
        u={k:now(v) for k,v in x.items()}
        if u.get('sha256')==pin and u.get('bytes') in (899991,899912,899930,899593,899992,899974,899976,899999):u['bytes']=899994
        return u
    return pin if x in (control,'dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce') else x
def was(k):return now(get(k,z59))
def trial(k):return now(get(k+'-DOS',plan))
ref=get('verified',plan)
assert ref['candidate']['sha256']=='dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce'
assert all(digest((plan/k).read_bytes())==v for k,v in ref['inputs'].items())
import ast
def methods(src):
    return {c.name+'.'+m.name:ast.dump(m) for c in ast.parse(src).body if isinstance(c,ast.ClassDef) for m in c.body if isinstance(m,ast.FunctionDef)}
shared=set(chosen['candidate']['changed'])
assert shared=={'HrCore.deferred_offer'}
x,y=methods(before),methods(candidate)
assert len(x)==len(y)==1242 and x.keys()==y.keys()
assert {k for k in x if x[k]!=y[k]}==shared
def top(b):return {f.name:ast.dump(f) for f in ast.parse(b).body if isinstance(f,ast.FunctionDef)}
tops=top(candidate)
oldtops=top(before)
assert oldtops==tops
old_lines,new_lines=before.decode().splitlines(),candidate.decode().splitlines()
def line_after(n):
    assert type(n)==int
    other=n-int(n>=16464)
    assert old_lines[n-1]==new_lines[other-1],(n,other)
    return other
assert len(new_lines)==16684 and len(old_lines)==16685
assert old_lines[:16426]==new_lines[:16426] and old_lines[16463:]==new_lines[16462:]
assert 'def deferred_offer(' in new_lines[16426] and 'def display_row(' in new_lines[16462]
def finance(k,rows):
    past=was(k+'-source')
    future=get('fin-'+k+'-SAFE',older/'out')
    assert future['sha256']==prior77 and len(rows)==len(past['rows'])==future['n']==initial['financial'][k]
    assert future['changed']=={} and rows==past['rows'] and canonical(rows)==future['digest'],k
    return 0
traces=get('reachability')
assert traces['v82']==get('reachability',z59)['source']
from copy import deepcopy
mapped=deepcopy(traces['v82'])
moved=[]
for episode in mapped.values():
    for event in episode['trace']:
        if line_after(event['line'])!=event['line']:
            moved.append(event['line'])
            event['line']=line_after(event['line'])
assert sorted(moved)==[16516]*50+[16607]*18
assert traces['source']==traces['distribution']==mapped and len(mapped)==13
for t,runs in traces.items():
    for k,zr in runs.items():
        trace=zr['trace']
        assert trace[0]['name']=='agent_main' and any(t['name']=='wire_reply' and t['caller']=='read_reply' for t in trace)
for label in ('source','distribution'):
    prev_formula=was('formula')[label]
    prev_formula['changed']=sorted(set(prev_formula['changed'])|shared|{'CartGate.single_duty'})
    assert prev_formula['n']==2319 and get('formula')[label]==prev_formula
    for k,n in [('indmarket',162),('contract',114),('order',32),('confirm',42),('revoke',84),('choice-caller',180),('choice-limits',170),('choice-owners',108),('newmarket',270),('boundary',64),('endtest',27),('proof',52),('reserve',128)]:
        row=get(('followup67' if k=='reserve' else k)+'-'+label)
        expected=was(('followup67' if k=='reserve' else k)+'-'+label)
        if k in ('contract','order','confirm','revoke'):
            for call in expected['calls']:call[1]=line_after(call[1])
        if k.startswith('choice-'):
            for rec in expected['stats']:rec[0]=str(line_after(int(rec[0])))
        assert row==expected and len(row['rows'])==n,(label,k)
sizes={k:r['n'] for k,r in ref['compared'].items()}
assert sum(sizes.values())==1692 and not any(r['changed'] for r in ref['compared'].values())
extra={k:v['n'] for k,v in ref['supplement'].items() if k not in ('boundary','endtest')}
assert sum(extra.values())==1185 and sum(ref['supplement'][k]['changed'] for k in extra)==0
for label in ('source','distribution'):
    o=get('origin-'+label)
    assert o['static_checks_pass'] and o['sha256']==pin and o['bytes']==len(candidate) and not o['team']['unique_unexplained_matches']
    assert o['team']['comparisons']>=214 and o['team']['distinct_peer_hashes']>=184
    d={}
    for section in ('MATRIX','APPROVAL','DUTY','PRICES','ORIG','FRESH','RETRY','PHASE','INTAKE','INDEPENDENT','PROBE','STRESS','EDGE','SUPPLEMENT63','ORDER63','PANEL64','FOLLOW64','READERS64'):
        sub=get('matches-'+label+'-'+section)
        assert not d.keys()&sub.keys()
        d.update(sub)
    assert set(d)==set(sizes)|set(extra)
    for k,r in d.items():
        assert r==dict(digest=shown(trial(k)),n=sizes.get(k,extra.get(k)),artifact=artifact),k
    for k in ('history','integrated'):
        r=get(k+'-'+label)
        assert r==trial(k) and all(x['reference']==x['candidate'] for x in r['rows'].values())
    assert get('basket-'+label)==trial('basket') and len(get('basket-'+label)['rows'])==198
    c=get('controls-'+label)
    records=get('jobs-'+label)
    assert len(c)==45 and len(records)==191 and sum(x.get('rows',0) for x in records.values())==18328
    assert len([r for r in records.values() if 'rows' in r])==146
    keyset=set(get('retained-DOS',plan))
    prior_jobs={k:x for k,x in get('jobs-'+label,z59).items() if k in keyset}
    retained,wanted_records=retained69(prior_jobs,get('controls-'+label,z59),control,pin,lambda name:get(name,root/'analysis/v22-plan/out'),canonical)
    assert all(c[k]==val for k,val in wanted_records.items())
    assert len(retained)==180
    for key,r in records.items():
        assert r['sha256']==pin and r['job']==key and r['file']==label and any(r['hits'].values())
        if key in retained:
            assert r['digest']==retained[key]['digest'] and r.get('rows')==retained[key].get('rows')
        if key in c:assert canonical(c[key])==r['digest']
    assert c['check:static']['static_checks_pass'] and not c['check:static']['team']['unique_unexplained_matches']
    baseline=get('controls-source',old)
    for k in ('audit:accepted','audit:carts','audit:cost','audit:coverage','audit:paths','check:trace','check:history'):
        assert c[k]==rebind(baseline[k]),k
    assert set(c['audit:index']['changed'])==set(get('controls-source',z59)['audit:index']['changed'])|shared
    assert c['audit:index']['added']==['CartGate.single_duty'] and c['audit:index']['introduced_state']==['paid_at','paid_echo','paid_now','pause_quote','sale_ok']
    for k in ('audit:timing','check:limits'):
        runs=get('timing')[label]
        assert len(runs)==2 and runs[0][k]==c[k]
        for x in runs:
            if k=='audit:timing':assert not x[k]['needs_review'] and x[k]['digests']==baseline[k]['digests']
            else:assert not x[k]['result']['needs_review'] and x[k]['result']['results']==baseline[k]['result']['results']
    for k in ('clock-busy','clock-repeat'):
        r=get(k)
        assert r['pin']==pin and r['control']==control and len(r['samples'])==12 and max(r['deltas'][label].values())<20
    assert get('repeat-offers')[label]==[records['new:offers']]*3
    for job in 'GRID CHAIN REPEAT edge cross TYPES ORDERS TAILS GROUPS FRESHPO SPECIFICT RACE SHAPES NOTICES'.split():
        name='extra-'+label+'-'+job
        assert get(name)==rebind(get(name,old)),name
    for key in ('fresh','stability','stability-repeat'):
        name=key+'-'+label
        assert get(name)==rebind(get(name,old)),name
    assert len(get('fresh-'+label)['cases'])==570
    for k in 'adverse units pressure late receipt supplied independent housed unseen receipts payment limits ordinal seller reserve registry interleave independent57 bundle dual twins sequence28 fee58 supported58 roles58 market58 baskets'.split():
        name=k+'-'+label
        r=get(name)
        assert r['sha256']==pin and r['identical'] and r['digest']==canonical(rebind(get(name,old))) and r['rows']>0,name
    panels=get('panels-'+label)
    assert panels['pin']==pin and len(panels['proofs'])==68
    for k,r in panels['proofs'].items():
        expected=rebind(get(k,root/'analysis/v58-plan/out'))
        if k=='routes-F':
            def pos(text):
                assert text.count('  def basket_ok(self):')==1
                return text.split('  def basket_ok(self):')[0].count(chr(10))
            expected['offset']+=pos(candidate.decode())-pos((root/'agent_v58.py').read_text())
        if 'rescue_plan' in str(expected):
            expected=relocated(expected,candidate.decode(),(root/'agent_v58.py').read_text())
        assert r['digest']==canonical(expected),k
assert all(get('repeat-group-'+str(i))==get('jobs-distribution')['matrix:kept-groups17'] for i in [1,2,3])
assert len(get('repeat-checks')['runs'])==12 and all(not x['changes'] for x in get('repeat-checks')['runs'].values())
assert all(sum(r['counts'].values())==50 and len(r['unique'])==1 for r in get('isolated-request').values())
assert get('warnings-source')==get('warnings-distribution')==was('warnings-source')
assert len(get('warnings-source')['rows'])==216
assert get('warnings-source')['stats']['all']['repeat']==180
assert get('warnings-source')['stats']['all']['done']==192
impact={}
preserved='newshop cross extension collision siblings endnotice dispatch paymentflow lastturn mixed travel window money wider actors effect ledger-control noticewide complete labels budget67 fields metanotice reported-control reported-anchor reported-reported'.split()
for k in preserved+['funds','event','prefix','newfunds','joint']:
    name='paymentflow-baseline' if k=='paymentflow' else k
    result=get(k+'-source')
    assert result==get(k+'-distribution'),k
    assert (result.get('pin')==pin or result.get('artifact')==artifact),k
    if k in initial['financial']:
        assert result==was(k+'-source'),k
        n=finance(k,result['rows'])
    else:
        assert result==was(k+'-source')==trial(name),k
        n=0
    impact[k]=dict(n=len(result['rows']),changed=n)
assert sum(impact[k]['n'] for k in initial['financial'] if k in impact and k not in ('funds','ledger-control'))==1608
assert sum(initial['financial'].values())==2232 and not any(r['changed'] for r in impact.values())
assert finance('warnings',get('warnings-source')['rows'])==0
grammar=get('grammar')
assert grammar['n']==6912
from statistics import median
for tag in ('v67','source','distribution'):
    assert grammar['pins'][tag]==(get('grammar',z59)['pins']['v67'] if tag=='v67' else pin)
    assert grammar['facts'][tag]==get('grammar',plan)['facts']['v67' if tag=='v67' else 'DOS']
    for case,t in grammar['samples'][tag].items():
        assert len(t)==10 and int(median(t))==grammar['median_ns'][tag][case]
        assert int(median(t))-grammar['median_ns']['v67'][case]<20000000
for k in ('control','anchor','reported'):
    key='reported-'+k+'-MSNDOS'
    assert get(key)==get(key,plan)
ok=get('reported-control-source')['rows']
bad=get('reported-control-MSNDOS')['rows']
assert sorted(i for i in ok if ok[i]['verdict']=='correct_order' and not bad[i]['orders'])==['1/switch-number','3/switch-number']
ordinal={}
for label in ('v67','source','distribution'):
    ordinal[label]={}
    for arm in ('control','integer','stop','all'):
        key='ordinal-'+arm
        result=get(key+'-'+label)
        if label=='v67':assert result==get(key,plan)
        else:
            assert result==get(key+'-source') and result['pin']==pin
            assert finance(key,result['rows'])==0
        rows=result['rows']
        assert len(rows)==48
        ordinal[label][arm]=dict(second=sum(v['steps'].count('pay_now')==2 for v in rows.values()),
            invalid=sum(bool(v['wrong_step']) for v in rows.values()),finished=sum(bool(v['finished'])for v in rows.values()))
    line=ordinal[label]
    assert line['control']['invalid']==8 and line['integer']['invalid']==0
    assert line['integer']['second']==line['control']['second']+8
    assert line['all']['finished']<line['control']['finished']
assert get('grammar')['facts']==was('grammar')['facts']
def names80(row,ref):
    assert row['arms']['V']==ref['arms']['V']
    assert {k:v for k,v in row.items()if k!='arms'}=={k:v for k,v in ref.items()if k!='arms'}
    old=ref['arms']['UFC']
    d=row['arms']['SAFE']
    assert old['delta']=={} and not d['loss']
    assert set(row['arms'])=={'V','SAFE'}
    data=row['base']|d['delta']
    wanted={k for k,r in row['base'].items()if r['expect']=='block' and not r['pass_check'] and any(q.endswith(' sgd NOW?') for q in r['proposal'])}
    assert set(d['delta'])==set(d['gain'])==wanted and len(wanted)==5
    for k in wanted:
        a,b=row['base'][k],data[k]
        assert a['proposal']==b['proposal'] and a['flow']=='BQP' and b['flow']=='BX'
        assert a['contacts']==1 and b['contacts']==0 and b['calls']==a['calls']+5
        assert b['pass_check'] and b['closed'] and b['expect']=='block'
    assert d['digest']==__import__('hashlib').sha256(json.dumps(data,sort_keys=True,ensure_ascii=False,default=sorted).encode()).hexdigest()
    assert d['digest']=='fdef9e0e2d2b031b4961dff587179dcc082b6948d3ee521497418c89f5d4dc9f'
    assert (d['n'],d['closed'],d['right'],d['valid'],d['posts'],d['calls'],d['contacts'])==(195,195,159,91,124,1501,130)
    assert d['right']==sum(x['pass_check'] for x in data.values())==old['right']+5
    assert old['calls']+25==d['calls'] and old['contacts']-5==d['contacts'] and old['valid']==d['valid']
def reserved80(row,ref):
    assert row['arms']['V']==ref['arms']['V'] and set(row['arms'])=={'V','SAFE'}
    assert {k:v for k,v in row.items()if k!='arms'}=={k:v for k,v in ref.items()if k!='arms'}
    old,d=ref['arms']['UFC'],row['arms']['SAFE']
    assert not old['loss']and not d['loss']
    before=row['control']|old['delta']
    data=row['control']|d['delta']
    changed={k for k in data if before[k]!=data[k]}
    assert changed=={k for k in before if k.endswith('/upper_now')} and len(changed)==12
    assert set(d['gain'])==set(old['gain'])|changed
    for k in changed:
        a,b=before[k],data[k]
        assert a['expect']==b['expect']=='block' and a['flow']=='BQP' and b['flow']=='BX'
        assert a['contacts']==1 and b['contacts']==0 and b['calls']==a['calls']+5
        assert not a['ok'] and b['ok'] and b['closed'] and not b['paid'] and a['paid']
    assert d['digest']==__import__('hashlib').sha256(json.dumps(data,sort_keys=True,ensure_ascii=False,default=sorted).encode()).hexdigest()
    assert d['digest']=='87a2035532d982f384edbeb7606d70d9e7b0f7cf70304b830a0970ccdb84b060'
    assert d['stats']['all']==dict(n=240,ok=204,paid=96,contacts=144,closed=240,calls=1904,correct_order=60,unauthorized=36)
    for shop in '0123':assert d['stats'][shop]=={k:v//4 for k,v in d['stats']['all'].items()}
pair=get('paired')
assert pair['source']['checks']==pair['distribution']['checks']
assert pair['fields']==dict(added=[],removed=[],changed=[])
assert pair['dependencies']==dict(added=[],removed=[],changed=[])
assert get('inventory')['receivers']==6124 and get('inventory')['classes']==80
import csv
def csv77(name):
    with (z/(name+'.csv')).open()as f:return list(csv.DictReader(f))
assert get('inventory')['source']==pin and len(csv77('functions'))==1441 and len(csv77('fields'))==694
assert set(r['function']for r in csv77('functions'))==set(r['function']for r in csv77('dependencies'))
assert len(csv77('bindings'))==20664 and len(csv77('access'))==5374 and len(csv77('dispatch'))==5853
assert len(set(r['variable'] for r in csv77('observed')))<=694
assert any(r['variable']=='Heron.money' and r['caller']=='CartGate.quote_matches' for r in csv77('observed'))
earlier='formsY ownersY unseenY languageY rerunY dispatchY extraY replyY'.split()
for label,p in [('source','agent.py'),('distribution','dist/agent.py')]:
    r=pair[label]
    assert r['sha256']==pin and r['path']==str(root/p) and len(r['checks'])==36
    for name,value in r['index'].items():assert digest((z/name).read_bytes())==value
    for name,h in r['checks'].items():
        if name=='replyY':
            report=get('recheck-replyY')
            prior=get('replyY',root/'analysis/v76-plan/out')
            for j in range(3):
                key=f'{j}/9'
                t=report['arms']['SIXY']['changes'][key]
                assert prior['control'][key]['path']=='BQPP' and t['path']=='BQX' and not t['financial']['charges']
                prior['arms']['SIXY']['changes'][key]=t
            prior['arms']['SIXY']['unsupported']=3
            assert prior==report and h==digest((z/'recheck-replyY.json').read_bytes())=='1f4c1080785ec386184e2fdb715df417a765a4d73a015e3bf4a3e4d5dbca0f37'
            continue
        if name in earlier:
            assert h==previous['physical'][name]
            continue
        if name in ('quotes','names','reserved'):
            row=get('recheck-'+name)
            refcheck=get('final-reg-'+name,decision/'out')
            if name in ('names','reserved'):
                (names80 if name=='names'else reserved80)(row,refcheck)
                assert h==digest(ctx['pack'](row).encode())
                continue
            ref78=refcheck['arms']['UFC']
            assert row=={**refcheck,'arms':{'V':refcheck['arms']['V'],'SAFE':ref78}}
            assert row['arms']['SAFE']['digest']==ref78['digest']
            assert not row['arms']['SAFE']['loss']
            assert h==digest(ctx['pack'](row).encode())
            continue
        target=get(name,(older if name+'.json'in state['evidence']else study)/'out')
        if name=='preserveY':
            speech=get('recheck-speech75')
            suite=get('recheck-preserveY')
            approval82=root/'analysis/v82-plan/out'
            item=get('approval',approval82)
            assert digest((approval82/'approval.json').read_bytes())==json.loads(pinned(approval82/'verified.json',plan_rev))['evidence']['approval.json']
            agreed=item['arms']['IKLY']
            old=get('approval',root/'analysis/v81-plan/out')
            prior=old['arms']['JDC']
            assert item['base']==old['base']|prior['delta']
            agreed=dict(agreed,delta=prior['delta']|agreed['delta'])
            actual=speech['arms']['SAFE']
            assert speech['base']==old['base'] and actual['changed']==agreed['delta'] and not actual['lost']
            assert actual['cache']==speech['arms']['V']['cache'] and actual['digest']==canonical(old['base']|agreed['delta'])
            assert actual['pin']==artifact and actual['unsupported']==9 and len(actual['prevented'])==24
            assert suite['speech75']['checked']['SAFE']==dict(agreed['stats'],unsupported=9,digest=actual['digest'])
            assert suite['speech75']['checked']['V']==target['speech75']['checked']['V']
            assert digest((z/'recheck-speech75.json').read_bytes().replace(pin.encode(),prior77.encode()).replace(b'"bytes": 899994',b'"bytes": 899930'))==suite['speech75']['output']
            target['speech75']=suite['speech75']
            assert target==suite
        if name in ('unit','amount','contrasts','holdout'):
            target['arms']={a:target['arms'][a]for a in ('V','PRAJ+XS')}
        if name in ('attributes','wording'):
            row=get('recheck-'+name)
            refcheck=get('lazyCuts',property_plan/'out')
            records={n.split('/',1)[1]:d for n,d in (refcheck['base']|refcheck['arms']['KDL']['delta']).items() if n.startswith(name+'/')}
            fresh=row['PRAJ+XS/control']
            assert len(row)==2 and row['V/control']==target['V/control']
            assert fresh['rows']==records and fresh['bytes']==len(candidate) and fresh['sha']==pin
            assert not fresh['summary']['lost'] and not fresh['summary']['wrong']
            assert h==digest(ctx['pack'](row).encode())
            continue
        if name=='boundaries':
            assert target['PRAJ']['defaults']==target['PRAH']['defaults'] and target['PRAH']['n']==6912
            target['PRAJ']=target['PRAH']
        if name=='choices':
            selection=get('chosen',chosen_plan/'out')
            agreed=selection['arms']['TKRDWAG']
            assert canonical(selection['base'])==target['hold75']['V']['digest']
            assert len(agreed['gain'])==len(agreed['delta'])==15 and not agreed['loss']
            result=selection['base']|agreed['delta']
            assert all(not selection['base'][k]['ok']and result[k]['ok']for k in agreed['gain'])
            target['hold75']['SAFE']=dict(stats=dict(n=87,right=75,calls=807,contacts=108,finished=87,supported=27,wrong=12,miss=0),pin=artifact,digest=canonical(result))
        if name=='timeline':target={a:target[a]for a in ('V','SAFE')}
        if name=='chainsY':target=target['arms']
        if name=='cart_modes':target['PRAJ'].update(bytes=len(candidate),digest=pin)
        def retag(d):
            if type(d)==list:return [retag(v)for v in d]
            if type(d)==dict:
                u={k:retag(v) for k,v in d.items()}
                if pin in (u.get('sha'),u.get('sha256')):
                    for key in ('bytes','nbytes'):
                        if u.get(key)==899930:u[key]=899994
                return u
            return pin if d==prior77 else d
        assert h==digest(ctx['pack'](retag(target)).encode()),name
for k,raw in [('choice','1988b5a98a30e0ea3ab3938ba5057cb2c09de453adf16ebbea5e8f170e050628'),('cancel','ec90a6e8dfb0861bae3fdaaf87ba26d971e56babff918801c7da8cd97ae310ce')]:
    assert get('inherited')[k]==dict(raw=raw,control='060419d69ec41ade606b78afe807ad3ac4f4e1fc0db35c6cb888901cbf56eb12',pin=pin,behavior_preserved=True)
for k,doc in previous['recipes'].items():assert digest((z59.parent/k).read_bytes())==doc
recipes={k:digest((z.parent/k).read_bytes())for k in ('challenge.md','physical.md','properties.md','replay.md')}
for k,h in recipes.items():
    text=(z.parent/k).read_text()
    for part in re.findall(r"^\x60{3}bash\n(.*?)\n\x60{3}",text,re.M|re.S):
        subprocess.run(['bash','-n'],input=part.encode(),check=True)
ch=get('merchants-source')
assert ch==get('merchants-distribution')
assert ch['arms']['V']['sha']==prior77 and ch['arms']['UFC']['sha']==pin
for tag in ('V','UFC'):
    a=ch['arms'][tag]
    assert not a['loss']and not a['harm']
    data=ch['base']|a['delta']
    assert sum(x['order'] and x['ok'] for x in data.values())==45
    assert (a['stats']['ok'],a['stats']['wrong'],len(a['delta']))==((96,93,0)if tag=='V'else(144,45,48))
    assert len(data)==192 and all(x['path'].endswith(('P','X'))for x in data.values())
    assert a['stats']==dict(n=192,**{k:sum(r[k]for r in data.values())for k in ('ok','order','wrong','contact','calls')})
    for k,x in a['delta'].items():
        oldrow=ch['base'][k]
        assert oldrow['wrong'] and x['ok'] and x['path']=='BX'and not x['contact']and x['calls']==oldrow['calls']+5
coverage=get('challenge')
assert coverage['source']==coverage['distribution']
for name,h in coverage['source'].items():
    if name=='challenge':
        assert h==digest((z/'merchants-source.json').read_bytes())
        continue
    if name=='syntax':
        assert canonical(get('syntax',newplan/'out')['SEN'])==h
        continue
    rec=get(name,decision/'out')
    if name=='fraction':
        for d in rec.values():d['arms']={k:d['arms'][k] for k in ('V','UFC')}
    if name=='transfer':rec['arms']={k:rec['arms'][k] for k in ('V','UFC')}
    assert canonical(rec)==h,name
assert len(coverage['source'])==10
pay=get('pay-fresh')
voice=get('voice-fresh')
rank=get('rank-fresh')
for report in (pay,voice,rank):assert report['pins']==dict(v73='c630a386f5f8aea2e03c7e647987e4e3f88933bb8a541a2b014a54d0f424b730',source=pin,dist=pin)
oldpay=get('pay-fresh',z59)['arms']
assert pay['arms']['v73']==oldpay['v73']
changes={k[4:]:v for k,v in get('approval',chosen_plan/'out')['arms']['TKRDWAG']['delta'].items()if k.startswith('old/')}
assert not changes
assert pay['arms']['source']==pay['arms']['dist']==oldpay['source']
c=pay['arms']['source']
assert (len(c['rows']),len(c['cached']),c['supported'],c['unauthorized'],c['unsupported'],c['calls'],c['finished'])==(48,15,12,6,9,363,48)
assert voice['arms']['source']==voice['arms']['dist']
selected_voice=get('chosen',chosen_plan/'out')
assert selected_voice['base']==get('voice-fresh',z59)['arms']['source']['rows']
assert voice['arms']['source']['rows']==selected_voice['base']|selected_voice['arms']['TKRDWAG']['delta']
for arm,n in [('source',75),('v73',27)]:
    q=voice['arms'][arm]
    assert [q[k]for k in ('n','finished','supported','right','miss','wrong','calls','contacts')]==[87,87,27,n,0,87-n,807 if arm=='source' else 810,108]
for i,t in voice['arms']['v73']['rows'].items():
    if t['ok']:assert voice['arms']['source']['rows'][i]['ok']
r=rank['budgets']
assert rank['worlds']==8 and r['v73/repair']==r['source/repair']==r['dist/repair']
for trial,steps in [('source/repair',[89,89,33,89,89]),('cue/follow',[89,89,33,89,89]),('strict/follow',[32,17,73,73,73]),('hold/follow',[32,17,73,73,73]),('source/follow',[66]*5)]:
    for limit,count in zip(('1','2','3','4','8'),steps):
        record=r[trial][limit]['summary']
        assert record['steps']==count and record['orders']==(0 if trial=='source/follow' else 8)
assert rank['shapes']['source']==rank['shapes']['dist']==rank['shapes']['v73'] and len(rank['shapes']['source'])==18
for k in ('new_conflict','opposite','padding'):
    assert rank['shapes']['cue'][k][6]==rank['shapes']['hold'][k][6]==1 and not rank['shapes']['strict'][k][6]
panels77=dict(permission=48,payment=15,selection=87,prior_wins=8,limits=5,shapes=18,review=219,continuations=63,challenge=192,known=180,additional=168,transfer=99,syntax=9072,nested=1582,edit_roles=480,payment_contracts=390,units=225,holdout=192,moves=192,amount=144)
proof80=get('properties')
assert proof80['source']['checks']==proof80['distribution']['checks']
for label,file in [('source','agent.py'),('distribution','dist/agent.py')]:
    record=proof80[label]
    assert record['path']==str(root/file) and record['sha']==pin and len(record['checks'])==15
    assert set(record['checks'])==set('direct chosen search terms subjects holdout envelopes approval amounts clock finance archive revision stores carry'.split())
    assert len({k for d in record['checks'].values()for k in d})==16
    for job,checks in record['checks'].items():
        assert len(checks)==(2 if job in ('direct',) else 1)
        for path,h in checks.items():assert chosen['evidence'][path]==h
    timing=get('cpu-'+label)
    refcost=get('cost',chosen_plan/'out')
    assert set(timing)==set(refcost)
    for k,item in timing.items():
        assert item['flags']==refcost[k]['flags']
        assert all(len(values)==12 for values in item['ns'].values())
        assert item['delta']==median(item['ns']['TKRDWAG'])-median(item['ns']['V'])<20000000
for k,details in chosen['panels'].items():
    assert not details['loss'] and details['gains']==details['correct_after']-details['correct_before']
assert (get('merchants-source',z59)['base']|get('merchants-source',z59)['arms']['UFC']['delta'])==(ch['base']|ch['arms']['UFC']['delta'])
extra80=get('fresh-stores-source')
assert extra80==get('fresh-stores-distribution')
old80=get('fresh-stores-V')
assert old80['sha']==control and extra80['sha']==pin
assert not extra80['loss'] and not extra80['harm']
assert not extra80['gain'] and not extra80['delta']
assert old80['base']==get('fresh-stores-V',z59)['base']|get('fresh-stores-source',z59)['delta']
for arm,ok,wrong,calls,contacts in [(old80,252,36,2040,288),(extra80,252,36,2040,288)]:
    rows=old80['base']|arm['delta']
    assert len(rows)==len(set(rows))==288 and all(r['closed']for r in rows.values())
    assert sum(x['paid'] and x['ok'] for x in rows.values())==120
    assert sum(x['ok']for x in rows.values())==ok and sum(x['calls']for x in rows.values())==calls
    assert arm['stats']==dict(n=288,ok=ok,wrong=wrong,supported=120,calls=calls,closed=288,contacts=contacts)
edge=get('endpoints')
assert edge['arms']['source']==edge['arms']['distribution']
assert not edge['arms']['source']['gain'] and not edge['arms']['source']['delta']
assert edge['base']==get('endpoints',z59)['base']|get('endpoints',z59)['arms']['source']['delta']
for tag,n,wrong,calls in [('V',84,12,754),('source',84,12,754)]:
    result=edge['arms'][tag]
    assert result['sha']==(control if tag=='V'else pin)and not result['loss']
    rows=edge['base']|result['delta']
    assert len(rows)==96 and all(r['finished']and r['stock']==4 and r['path'] in ('BQP','BQX') for r in rows.values())
    assert sum(x['calls']for x in rows.values())==calls and sum(x['ok']for x in rows.values())==n
    assert sum(not x['ok']and x['order']for x in rows.values())==wrong and sum(x['ok']and x['order']for x in rows.values())==24
    assert result['stats']==dict(n=96,ok=n,wrong=wrong,supported=24,calls=calls,contacts=96,finished=96)
assert {k.split('/')[1]for k,x in rows.items()if not x['ok']}=={'conflict','statement'}
panels77.update(endpoints=edge['arms']['source']['stats'])
ts=get('state-transitions')
assert ts['source']==ts['distribution'] and len(ts['source'])==45
assert ts['V']==ts['source']
assert ts['source']['1/duplicate']['dropped']==['color: green']and not ts['source']['1/duplicate']['active']
assert ts['source']['1/duplicate']['allow'] and not ts['source']['1/grey']['allow']and ts['source']['1/alias']['allow']
panels77.update(actions=chosen['panels'],new_stores=extra80['stats'],transitions=45)
fresh=get('decisions')
assert len(fresh['stores'])==4 and len(fresh['forms'])==18
assert fresh['arms']['source']==fresh['arms']['distribution']
baseline=fresh['base']
observed=fresh['arms']['source']
assert not observed['loss'] and not observed['added']
wanted={'/'.join((str(i),key,role)) for i in range(4) for key in ('sleep','reflect','wage','date','design','style','reverse','retract') for role in ('plain','classic','short')}
assert set(observed['gains'])==wanted
for role,n,wrong,calls in [('base',140,220,3184),('source',236,124,3204)]:
    group=fresh['arms'][role]
    assert group['sha']==(control if role=='base'else pin)
    rows=baseline|group['delta']
    assert len(rows)==len(baseline)==360
    assert group['counts']==dict(n=360,right=n,valid=140,wrong=wrong,calls=calls,contacts=480,finished=360)
    assert sum(x['ok']for x in rows.values())==n and all(x['finished']for x in rows.values())
    assert sum(x['ok']and 'P'in x['path']for x in rows.values())==140
    assert sum('P'in x['path']and not x['ok']for x in rows.values())==wrong
    assert sum(x['contacts']for x in rows.values())==480 and sum(x['calls']for x in rows.values())==calls
    for k,x in rows.items():
        before83=baseline[k]
        _,form,mode=k.split('/')
        assert x['want']==fresh['forms'][form][0] and x['contacts']==len(fresh['forms'][form][1])
        assert [w for w in x['wire']if w['code']=='Q']==[w for w in before83['wire']if w['code']=='Q']
        if k in wanted and role=='source':
            assert not before83['ok'] and x['ok'] and before83['path'].endswith('BP') and x['path'].endswith('X')
            assert before83['wire'][:-2]==x['wire'][:-1]
        else:
            assert x['wire']==before83['wire'] and x['calls']==before83['calls']
    assert len(group['transitions'])==4
    for states in group['transitions'].values():
        assert len(states)==8
        for change,t in states.items():
            same=change in ('same','material','depleted')
            assert t==dict(advanced=same,held=same and role=='source')
panels77.update(independent_choices=observed['counts'])
expected=set(previous['evidence'])|set(pair['source']['index'])|{'merchants-source.json','merchants-distribution.json','recheck-quotes.json','recheck-names.json','recheck-reserved.json'}
expected|={'recheck-attributes.json','recheck-wording.json','fresh-stores-V.json','fresh-stores-source.json','fresh-stores-distribution.json','state-transitions.json','properties.json','cpu-source.json','cpu-distribution.json'}
supp=get('supplement-v97')
assert supp==dict(revision='70ef9493927c8e5c06bff107f6dd57c6b4e6d58c',artifact=pin,peer='forks/fork_2/agent_v97.py',sha256='3564abb71e5964875887035e4e04e236b4f1ca60675567e527b0ef6266700288',structural_jaccard=0.247079,prompt_jaccard=0.604218,identical_functions=297)
assert digest(subprocess.check_output(['git','show',supp['revision']+':'+supp['peer']]))==supp['sha256']
for label in ('source','distribution'):
    team=get('origin-'+label)['team']
    assert team['comparisons']>=216 and team['distinct_peer_hashes']>=200
    assert any(r['sha256']==supp['sha256'] and supp['peer']in r['files']for r in team['peers'])
expected|={'supplement-v97.json','decisions.json','endpoints.json','recheck-replyY.json','recheck-speech75.json','recheck-preserveY.json'}
evidence={p.name:digest(p.read_bytes()) for p in sorted(z.iterdir()) if p.name!='verified.json'}
assert expected==set(evidence),sorted(expected^set(evidence))
manifest=dict(source=rev,identity=artifact,control=control,decision=plan_rev,archive_control=chosen['freeze'],release='hold',submitted=False,paid=False,
    historical_warnings=dict(changed=0,n=216,confirmed=192,second=180),ordinals=ordinal,jobs_per_file=191,locations_moved=len(moved),
    retained_per_file=dict(direct=146,rebuilt=34),observations_per_file=18328,matched_per_file=1692,independent=impact,additional_matches_per_file=1185,baskets_per_file=360,callers_per_file=180,
    extra_per_file=previous['extra_per_file'],usable=899999-len(candidate),fresh=panels77,
    physical=pair['source']['checks'],recipes=recipes,evidence=evidence)
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
assert get('verified')==manifest
print(len(evidence),manifest['identity'],manifest['fresh'])
VERIFYBUILD83
```

## Archive

Use the program definition from Distribution and local inventory. The first command repeats the shared gate in independent scratch space. The two gate passes may overlap with verification. Complete the measurements and commit the distribution and evidence before running the archive block below the independent gate. Run this once in a checkout without a v83 archive.

```bash
python3 -IB -c "${program/max_workers=9/max_workers=5}" freeze

python3 -IB - <<'FREEZE83'
import json,sys,subprocess,re,hashlib
from pathlib import Path
from types import SimpleNamespace
root=Path('forks/fork_4')
b=root/'analysis/v83-build'
target=root/'agent_v83.py'
gate=root/'dist/gate-v83.json'
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
for path in [root/'agent.py',root/'dist/agent.py',b/'README.md',b/'replay.md',b/'out/verified.json']:
    assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(path)])
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
proof=json.loads((b/'out/verified.json').read_bytes())
assert proof['release']=='hold' and proof['identity']['sha256']==hashlib.sha256(raw).hexdigest()
prepared=Path('/tmp/oro-f4-v1/v83-build/freeze/out/build.json')
data=json.loads(prepared.read_bytes())
first=json.loads((b/'out/gate.json').read_bytes())
assert first['ok'] and data['ok'] and data['compared']>=first['compared']>=510
assert data['artifact_sha256']==first['artifact_sha256']==proof['identity']['sha256']
assert data['artifact']==str(root/'dist/agent.py')
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
with gate.open('xb') as f:f.write(prepared.read_bytes())
builder.freeze(data,SimpleNamespace(json=gate,version=83,label='Respect requests for more time or another design before committing to a product'))
assert target.read_bytes()==raw
record=json.loads(target.with_suffix('.json').read_bytes())
assert record['version']==83 and record['artifact']==proof['identity'] and not record['paid_evaluations'] and not record['submissions']
print(data['compared'],record['build_commit'])
FREEZE83
```

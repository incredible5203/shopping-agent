# v75 local build and archive replay

Use Bash and isolated Python from the private ORO Git root, with the same historical inputs as [v74](../v74-build/replay.md). Use a disposable checkout, a clean scratch tree and the checked-in lab recipes. Installation starts at the v75 decision. For evidence-only checks use the frozen checkout and skip installation, distribution, both builders and archive creation. The verification block reads the saved measurements without launching jobs. Historical programs are Python and Bash fragments in pinned documents. Run each group with its indicated setup in a single shell. Keep timing samples from the same run together. No inference provider, submission or live shop is involved.

## Installation

Commit only the working file after this step. The pinned working revision is `04fb41f756f1d018e78774f778d8f0fe1c7e5d4f`.

```bash
python3 -IB - <<'SETUP75'
from pathlib import Path
import hashlib,sys,subprocess,re,json
f=Path('forks/fork_4')
p=f/'analysis/v75-plan'
src=f/'agent.py'
base=(f/'agent_v74.py').read_bytes()
assert __debug__ and src.read_bytes()==base==(f/'dist/agent.py').read_bytes()
assert not (f/'agent_v75.py').exists()
rev='61b7a12984d051fccdb87dce70f38076c972dc8c'
data=(p/'replay.md').read_bytes()
assert data==subprocess.check_output(['git','show',rev+':'+str(p/'replay.md')])
doc=data.decode()
exec(doc.split("<<'VERIFY75'\n",1)[1].split('\nVERIFY75',1)[0],{})
g={}
exec(doc.split('### variants\n\n```python\n',1)[1].split('work=Path(',1)[0],g)
target=g['build']('AH')
assert hashlib.sha256(target).hexdigest()=='23283053d8ebd15d5ae56e9a12ae9e43af96f4e2f809aa364292edaff86f4c0d' and len(target)==899912
assert target.count(b'paid_at')==4 and target.count(b'paid_echo')==3
recheck=f/'analysis/v75-recheck/replay.md'
assert recheck.read_bytes()==subprocess.check_output(['git','show','3730f2ae80abf8c8924357bd6de8d6f8c57a5205:'+str(recheck)])
exec(recheck.read_text().split("<<'VERIFY_REVIEW'\n",1)[1].split('\nVERIFY_REVIEW',1)[0],{})
assert not any((f/name).exists() for name in ('agent_v75.json','dist/gate-v75.json'))
assert g['undo'](target.decode())==g['build']('H').decode()
src.write_bytes(target)
print(len(target),hashlib.sha256(target).hexdigest())
SETUP75
```

## Distribution and local inventory

Create the output directory first. The builder checks source identity against Git and writes the distribution from the committed working source. The pool delegates the existing peer procedure with integrity-checked temporary storage. It does not change the comparison or thresholds.

```bash
mkdir -p forks/fork_4/analysis/v75-build/out
set -euo pipefail
F=forks/fork_4
A=$F/agent.py
L=$F/analysis
B=$L/v75-build
test "$(sha256sum "$A" | cut -d' ' -f1)" = 23283053d8ebd15d5ae56e9a12ae9e43af96f4e2f809aa364292edaff86f4c0d
cmp "$F/dist/agent.py" "$F/agent_v74.py"
cp "$A" "$F/dist/agent.py"
ids=()
for label in source distribution; do
    path=$F/agent.py
    if [ "$label" = distribution ]; then path=$F/dist/agent.py; fi
    test "$(wc -c < "$path")" = 899912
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
b=root/'analysis/v75-build'
lab=Path('/tmp/oro-f4-v1/v75-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='23283053d8ebd15d5ae56e9a12ae9e43af96f4e2f809aa364292edaff86f4c0d'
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

python3 -IB -c "$program" build
```

## Environment

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
Z=$L/v59-build
X=$L/v75-build
Y=$L/v68-plan
E=/tmp/oro-f4-v1/v75-build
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
part=part.replace("v59-build","v75-build").replace("898817","899912").replace("'usable',1182","'usable',87").replace('d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336','23283053d8ebd15d5ae56e9a12ae9e43af96f4e2f809aa364292edaff86f4c0d')
if n==2:
    part=part.replace("assert not found['introduced_state'] and not found['added']", """assert found['introduced_state']==['paid_at','paid_echo','pause_quote'] and found['added']==['CartGate.single_duty']""")
    part=part.replace("def checked59(k):return out(k,'v59-plan')","def checked59(k):return rebind69(out(k.replace('-DV','-DOS'),'v68-plan'))")
    part=part.replace("assert tested59('gate')['ok'] and tested59('gate')['artifact_sha256']==pin","""def rebind69(x):
    if type(x)==list:return [rebind69(r) for r in x]
    if type(x)==dict:
        u={k:rebind69(r) for k,r in x.items()}
        if u.get('sha256')==pin and u.get('bytes')==899991:u['bytes']=899912
        return u
    return pin if x=='dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce' else x
assert out('scan-AH','v75-plan')['ok'] and out('scan-AH','v75-plan')['artifact_sha256']==pin
for label60 in files:
    report60=tested59('origin-'+label60)
    assert report60['sha256']==pin and report60['static_checks_pass'] and not report60['team']['unique_unexplained_matches']""")
if n==9:
    part=part.replace("base=v.c.FORK/'agent_v58.py'","base=v.c.FORK/'agent_v74.py'").replace("pin if k!='base' else previous","pin if k!='base' else '7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9'").replace('return dict(control=previous,','return dict(control="7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9",')
print(part)
SECTION63
}
eval "$(section63 2)"
loader=${loader/"extra='view_due approved_scope"/"extra='paid_at paid_echo pause_quote view_due approved_scope"}
export loader
```

## Historical jobs, rates, repetitions and additional panels

Start with Environment. Run the job matrix before its repeated checks. The counters use both historical and new receipts.

```bash
eval "$(section63 3 | sed 's/xargs -P 9/xargs -P 8/')"
```

```bash
eval "$(section63 9 | sed -n '30,99p')"
```

```bash
(
eval "$(section63 5)"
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
        wanted=tagged(original,previous,pin,899912)
        if 'result_sha256' in wanted:
            if wanted['identical']:
                template=read22(key.split(':kept-')[1])
                before=tagged(template,wanted['control'],previous,899871)
                after=tagged(template,wanted['control'],pin,899912)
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
        past=out('controls-source','v74-build')
        old='7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9'
        keys=set(prior59(k))
        rows,proofs=retained69({key:r for key,r in out('jobs-source','v74-build').items() if key in keys},past,old,pin,lambda name:out(name,'v22-plan'),digest)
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

Start again with Environment, then load the two adapters. Run the remaining blocks with those definitions in scope.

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
eval "$(block64 build 7 | sed -e 's/b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284/23283053d8ebd15d5ae56e9a12ae9e43af96f4e2f809aa364292edaff86f4c0d/g' -e 's@v63-build/out@v75-build/out@g' -e 's/dict(sha256=pin,bytes=899974)/dict(sha256="b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284",bytes=899974)/')"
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
def prior68(k):return json.loads(json.dumps(get(study68/'out'/(k+'.json'))).replace('dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce',pin).replace('"bytes": 899991','"bytes": 899912'))
paths['v68']=f/'agent_v68.py'
paths['v74']=f/'agent_v74.py'
assert prior68('verified')['candidate']==dict(sha256=pin,bytes=899912)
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
    eval "$(pinned65 plan "$n" | sed -E "s/save\('reserve-'/save('followup67-'/;/^export -f build64part/d;s/^simulation63 .* <<'/simulation63 source distribution <<'/;s/^methods=\[(.*)\]$/methods=[\1,'CartGate.required_payment_exit','CatalogNotes.change_needs','HrNotice.hr_recheckout','HrNotice.hr_sold_swap','HrVeto.hr_veto','HvBestEffort.hv_effort_fill','HvBestEffort.hv_effort_veto','HxDeclineNote.hx_decline_picks','CartGate.simple_sale','CartGate.simple_view','HrEndgame.hr_complete_basket','HvRepick.hv_repick','CartGate.grouped_reply','Ending.recorded','Runtime.current_supply_reply','Runtime.wire_reply','CartGate.grants','HrCore.display_row','HrCore.deferred_offer','CartGate.single_duty']/;s/if ast.dump\(nodes\[k\]\)!=ast.dump\(reference\[k\]\)/if k not in reference or ast.dump(nodes[k])!=ast.dump(reference[k])/;s/'MT':set\(methods\)/'source':set(methods),'distribution':set(methods)/")"
done
eval "$(pinned65 build 8 | sed 's/simulation63 v63 /simulation63 /')"
simulation63 v74 source distribution <<'TRACE67'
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
eval "$(block64 build 8 | sed -e 's/prior63(/prior68(/g;s/-PZ/-DOS/g' -e '/^    exec(body,dict(globals(),save=capture))/i\    if block in ("SUPPLEMENT63","ORDER63"):body=loadbuild63(block)\n    if block in ("PANEL64","FOLLOW64","READERS64"):body=read64(block)' -e 's/STRESS EDGE,PATHS;/STRESS EDGE,PATHS SUPPLEMENT63 ORDER63 PANEL64 FOLLOW64 READERS64;/' -e 's/-P 5/-P 4/')"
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

## Physical decision checks and new challenges

Run these from the repository root. The physical substitution executes the 28 decision tests on each pinned file. The three earlier challenges use the v74 lab rules and their original v73 controls. Run the separate [physical challenge](challenge.md) as well, before verification. In causes75 use the immutable v74 archive for the old control, since the current source is now v75.

```bash
python3 -IB - <<'PHYSICAL75'
from pathlib import Path
import tempfile,re,subprocess,sys,json,hashlib,os
from concurrent.futures import ThreadPoolExecutor
assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
root=Path('forks/fork_4')
p=root/'analysis/v75-plan'
d=root/'analysis/v75-build/out'
rev='61b7a12984d051fccdb87dce70f38076c972dc8c'
def dig(b):return hashlib.sha256(b).hexdigest()
def pinned(file):
    b=file.read_bytes()
    assert b==subprocess.check_output(['git','show',rev+':'+str(file)])
    return b
v=json.loads(pinned(p/'out/verified.json'))
assert v['selected']=='AH'
pin=v['candidate']['sha256']
doc=pinned(p/'replay.md')
assert dig(doc)==v['recipe']
scripts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc.decode(),re.M|re.S))
focus='structure75 recheck75 display75 renew75 live75 schedule75 prior75 causes75 hold75 speech75 charge75 transfer75 edge75 format75 terms75'.split()
dual='wire75 pay75 payProbe75 authority75 checkout75 rank75 front75 speakers75 path75 check75 joint75 chain75 more75'.split()
def local(s):return s.replace('/tmp/oro-f4-v1/v75-study',str(work))
def run(s):return subprocess.check_output([sys.executable,'-IB','-'],input=s.encode())
cases=focus+dual
files={'source':root/'agent.py','distribution':root/'dist/agent.py'}
saved=Path('/tmp/oro-f4-v1/v75-build/paired')
saved.mkdir(exist_ok=True,parents=True)
def test(job):
    label,k=job
    actual=files[label]
    raw=actual.read_bytes()
    assert dig(raw)==pin and len(raw)==899912 and not actual.is_symlink()
    if k in focus:
        body=local(scripts[k]).replace("paths74[k]=folder/('case-'+k+'.py')",f"paths74[k]=Path('{actual}') if k=='AH' else folder/('case-'+k+'.py')")
    else:
        body=local(scripts[k])
        for field in ('arm','key','k'):
            for prefix in ('work','w'):
                token=prefix+"/('case-'+"+field+"+'.py')"
                body=body.replace(token,f"(Path('{actual}') if {field}=='AH' else {token})")
        body=body.replace("w/'case-AH.py'",f"Path('{actual}')")
        body=body.replace("w/f'case-{tag}.py'",f"(Path('{actual}') if tag=='AH' else w/f'case-{{tag}}.py')")
    if k=='causes75':
        body=body.replace("exec(script)", """script=script.replace("('agent.py','dist/agent.py')","('agent_v74.py',)")
exec(script)""").replace("base=load(root/'agent.py')","base=load(root/'agent_v74.py')")
    assert "Path('"+str(actual)+"')" in body,k
    ref=pinned(p/('out/'+k+'.json'))
    if k=='chain75':
        body=body.split('agents={k:actual(k)')[0]+"\nprint(json.dumps(summary,sort_keys=True))"
        ref=json.dumps(json.loads(ref)['arms'],sort_keys=True).encode()+b'\n'
    key=dig((pin+str(actual)+body.replace(tmp,'@scratch')).encode())
    target=saved/(label+'-'+k+'.json')
    if target.exists():
        r=json.loads(target.read_bytes())
        assert r==dict(key=key,digest=dig(ref)),job
    else:
        print('start',label,k,file=sys.stderr,flush=True)
        a=run(body)
        assert a==ref,(label,k)
        target.write_text(json.dumps(dict(key=key,digest=dig(a))))
        print('done',label,k,dig(a),file=sys.stderr,flush=True)
    assert raw==actual.read_bytes()
    return label,k,dig(ref)
with tempfile.TemporaryDirectory(dir='/tmp/oro-f4-v1') as tmp:
    work=Path(tmp)/'trial'
    run(local(scripts['variants']))
    result={label:dict(path=str(path),sha256=pin,checks={}) for label,path in files.items()}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for label,k,h in pool.map(test,[(a,k)for k in cases for a in files]):
            result[label]['checks'][k]=h
    assert result['source']['checks']==result['distribution']['checks'] and len(result['source']['checks'])==28
(d/'paired.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
PHYSICAL75
```

```bash
python3 -IB - <<'EXTRA75'
import hashlib,sys,subprocess,re,json
from pathlib import Path
assert __debug__ and sys.flags.isolated
root=Path('forks/fork_4')
lab=root/'analysis/v71-build'
out=root/'analysis/v75-build/out'
rev='920918267904d87d2b71314272e1bcb2b07a8bad'
old='060419d69ec41ade606b78afe807ad3ac4f4e1fc0db35c6cb888901cbf56eb12'
pin='23283053d8ebd15d5ae56e9a12ae9e43af96f4e2f809aa364292edaff86f4c0d'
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
        body=body.replace("len(src.encode())==899883 and P==expected['pin']",f"len(src.encode())==899912 and expected['pin']=='{old}'")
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
            assert r['bytes']==prev['arms'][k]['bytes']+29
            if k in ('v71','dist'):assert r['sha']==pin
            prev['arms'][k].update(sha=r['sha'],bytes=r['bytes'])
    else:
        assert x['pin']==pin and prev['pin']==old
        for k,(n,delta,h) in x['bytes'].items():
            assert n==prev['bytes'][k][0]+(0 if k=='v70' else 29) and delta==n-899912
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
folder=Path('forks/fork_4/analysis/v75-build')
for name in ('pay','voice','rank'):
    file=folder.parent/'v74-build'/(name+'.md')
    data=file.read_bytes()
    assert data==subprocess.check_output(['git','show','00ac445894d4746786df6d192f2fa6f17cac9e06:'+str(file)])
    s=data.decode().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
    assert s.count('7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9')==1
    s=s.replace('7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9','23283053d8ebd15d5ae56e9a12ae9e43af96f4e2f809aa364292edaff86f4c0d')
    raw=subprocess.check_output([sys.executable,'-IB','-'],input=s.encode())
    report=json.loads(raw)
    prev=json.loads((file.parent/'out'/(name+'-fresh.json')).read_bytes())
    if name!='voice':assert {k:r for k,r in report.items()if k!='pins'}=={k:r for k,r in prev.items()if k!='pins'}
    else:
        assert report['arms']['v73']==prev['arms']['v73']
        assert all(report['arms']['source']['rows'][i]['ok'] for i,r in prev['arms']['source']['rows'].items() if r['ok'])
    (folder/'out'/(name+'-fresh.json')).write_bytes(raw)
    print(name,len(raw),flush=True)
REGRESSION75
```

## Verification

This block is read-only. Add --write after the lone dash only to create a manifest for a new run, then repeat unmodified.

```bash
python3 -IB - <<'VERIFYBUILD75'
from pathlib import Path
import sys,json,hashlib,subprocess
assert __debug__
root=Path('forks/fork_4')
z=root/'analysis/v75-build/out'
plan=root/'analysis/v68-plan/out'
z59=root/'analysis/v74-build/out'
control='7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9'
old=root/'analysis/v58-build/out'
pin='23283053d8ebd15d5ae56e9a12ae9e43af96f4e2f809aa364292edaff86f4c0d'
prev='b09c340ca74e2b73d45acb773cd4c84caeb7fce3f2a37557530a861693234cad'
rev='04fb41f756f1d018e78774f778d8f0fe1c7e5d4f'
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
        wanted=tagged(original,previous,pin,899912)
        if 'result_sha256' in wanted:
            if wanted['identical']:
                template=read22(key.split(':kept-')[1])
                before=tagged(template,wanted['control'],previous,899871)
                after=tagged(template,wanted['control'],pin,899912)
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
            for k,n in [('bytes',899912),('usable',87)]:
                if k in u:u[k]=n
        return u
    return pin if x==prev else x
candidate=subprocess.check_output(['git','show',rev+':'+str(root/'agent.py')])

assert candidate==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()
assert digest(candidate)==pin and len(candidate)==899912<900000
before=(root/'agent_v74.py').read_bytes()
assert digest(before)==control
report=get('gate')
assert report['ok'] and report['artifact_sha256']==pin and report['compared']>=510
def pinned(p,rev):
    b=p.read_bytes()
    assert b==subprocess.check_output(['git','show',rev+':'+str(p)])
    return b
decision=root/'analysis/v75-plan'
plan_rev='61b7a12984d051fccdb87dce70f38076c972dc8c'
chosen=json.loads(pinned(decision/'out/verified.json',plan_rev))
previous=json.loads(pinned(z59/'verified.json','00ac445894d4746786df6d192f2fa6f17cac9e06'))
assert previous['source']=='f2d1885c474b238e38412e8662b6c9cb1ffbef7f' and chosen['selected']=='AH'
assert chosen['candidate']==dict(sha256=pin,bytes=len(candidate)) and previous['identity']==chosen['frozen']==dict(sha256=control,bytes=len(before))
assert chosen['manifest']==digest((z59/'verified.json').read_bytes())
assert len(previous['evidence'])==261 and len(chosen['evidence'])==163
for path,h in previous['evidence'].items():assert digest((z59/path).read_bytes())==h,path
for path,h in chosen['evidence'].items():assert digest((decision/'out'/path).read_bytes())==h,path
recipe=pinned(decision/'replay.md',plan_rev)
assert digest(recipe)==chosen['recipe']
program=recipe.decode().split("### variants\n\n\x60\x60\x60python\n",1)[1].split("work=Path(",1)[0]
ctx={}
exec(program,ctx)
assert len(chosen['variants'])==8
for k in sorted(chosen['variants'],key=lambda x:x=='AH'):
    b=ctx['build'](k)
    assert chosen['variants'][k]==dict(bytes=len(b),sha256=digest(b))
assert b==candidate and b.count(b'paid_at')==4 and b.count(b'paid_echo')==3
def now(x):
    if type(x)==list:return [now(v) for v in x]
    if type(x)==dict:
        u={k:now(v) for k,v in x.items()}
        if u.get('sha256')==pin and u.get('bytes') in (899991,899871):u['bytes']=899912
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
shared={'HrCore.deferred_offer'}
x,y=methods(before),methods(candidate)
assert len(x)==len(y)==1242 and x.keys()==y.keys()
assert {k for k in x if x[k]!=y[k]}==shared
def top(b):return {f.name:ast.dump(f) for f in ast.parse(b).body if isinstance(f,ast.FunctionDef)}
assert top(before)==top(candidate)
old_lines,new_lines=before.decode().splitlines(),candidate.decode().splitlines()
def line_after(n):
    assert type(n)==int
    other=n+int(n>=16450)
    assert old_lines[n-1]==new_lines[other-1],(n,other)
    return other
assert len(new_lines)==len(old_lines)+1
assert [n for n,s in enumerate(old_lines,1) if new_lines[n-1+int(n>=16450)]!=s]==[16447,16450,16452]
def finance(k,rows):
    past=was(k+'-source')
    future=get('fin-'+k+'-AH',decision/'out')
    assert future['sha256']==pin and len(rows)==len(past['rows'])==future['n']==chosen['financial'][k]
    assert future['changed']=={} and rows==past['rows'] and canonical(rows)==future['digest'],k
    return 0
traces=get('reachability')
assert traces['v74']==get('reachability',z59)['source']
from copy import deepcopy
mapped=deepcopy(traces['v74'])
moved=[]
for episode in mapped.values():
    for event in episode['trace']:
        if line_after(event['line'])!=event['line']:
            moved.append(event['line'])
            event['line']=line_after(event['line'])
assert len(moved)==68 and set(moved)=={16524,16621}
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
    assert o['team']['comparisons']>=200 and o['team']['distinct_peer_hashes']>=184
    d={}
    for section in ('MATRIX','APPROVAL','DUTY','PRICES','ORIG','FRESH','RETRY','PHASE','INTAKE','INDEPENDENT','PROBE','STRESS','EDGE','SUPPLEMENT63','ORDER63','PANEL64','FOLLOW64','READERS64'):
        sub=get('matches-'+label+'-'+section)
        assert not d.keys()&sub.keys()
        d.update(sub)
    assert set(d)==set(sizes)|set(extra)
    for k,r in d.items():
        assert r==dict(digest=shown(trial(k)),n=sizes.get(k,extra.get(k)),artifact=chosen['candidate']),k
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
    assert c['audit:index']['added']==['CartGate.single_duty'] and c['audit:index']['introduced_state']==['paid_at','paid_echo','pause_quote']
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
    assert (result.get('pin')==pin or result.get('artifact')==chosen['candidate']),k
    if k in chosen['financial']:
        assert result==was(k+'-source'),k
        n=finance(k,result['rows'])
    else:
        assert result==was(k+'-source')==trial(name),k
        n=0
    impact[k]=dict(n=len(result['rows']),changed=n)
assert sum(impact[k]['n'] for k in chosen['financial'] if k in impact and k not in ('funds','ledger-control'))==1608
assert sum(chosen['financial'].values())==2232 and not any(r['changed'] for r in impact.values())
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
pair=get('paired')
assert pair['source']['checks']==pair['distribution']['checks']
for label,p in [('source','agent.py'),('distribution','dist/agent.py')]:
    r=pair[label]
    assert r['sha256']==pin and r['path']==str(root/p) and len(r['checks'])==28
    focus='structure75 recheck75 display75 renew75 live75 schedule75 prior75 causes75 hold75 speech75 charge75 transfer75 edge75 format75 terms75'.split()
    dual='wire75 pay75 payProbe75 authority75 checkout75 rank75 front75 speakers75 path75 check75 joint75 chain75 more75'.split()
    for name in focus+dual:
        saved=name
        target=chosen['evidence'][saved+'.json']
        if name=='chain75':
            target=digest(json.dumps(get(saved,decision/'out')['arms'],sort_keys=True).encode()+b'\n')
        assert r['checks'][name]==target,name
for k,raw in [('choice','46ffbb063cdbccefe9e51bacf6029c1abbaa24259460dcfe2d599c473efe7aac'),('cancel','4ce3a1f695ebbb8f636457b23fcb46129323ac903084f513dc7d9d3db5e522ed')]:
    assert get('inherited')[k]==dict(raw=raw,control='060419d69ec41ade606b78afe807ad3ac4f4e1fc0db35c6cb888901cbf56eb12',pin=pin,behavior_preserved=True)
for k,doc in previous['recipes'].items():assert digest((z59.parent/k).read_bytes())==doc
recipes={'challenge':('1760c415956f996d963ffa152e572f0c63b361dfdaf6f710624c9c770174298d','2ba05a4dfcd735fbadefc3fcd2c6078291ae75ac4b9d5dfeacc6c3da8b340cab')}
for k,(doc,data) in recipes.items():
    assert digest((z.parent/(k+'.md')).read_bytes())==doc,k
    assert digest((z/(k+'.json')).read_bytes())==data,k
ch=get('challenge')
assert ch['pin']==pin and ch['old']==control
pri=ch['prior']
fresh=ch['fresh']['arms']
assert pri['source']==pri['distribution'] and fresh['source']==fresh['distribution']
for tag,n,correct,calls in [('old',129,45,885),('source',132,66,882)]:
    review=pri[tag]['review']
    cont=pri[tag]['continuations']
    data=fresh[tag]['stats']
    assert (review['n'],review['right'],review['calls'],review['contacts'],review['purchases'])==(219,n,1917,222,288-n)
    assert (cont['n'],cont['closed'],cont['repeats'],cont['purchases'])==(63,45,39,63)
    assert (data['n'],data['right'],data['supported'],data['closed'],data['contacts'],data['calls'],data['losses'])==(96,correct,39,96,114,calls,[])
assert len(fresh['source']['stats']['gains'])==21
pay=get('pay-fresh')
voice=get('voice-fresh')
rank=get('rank-fresh')
for report in (pay,voice,rank):assert report['pins']==dict(v73='c630a386f5f8aea2e03c7e647987e4e3f88933bb8a541a2b014a54d0f424b730',source=pin,dist=pin)
assert pay['arms']['v73']==pay['arms']['source']==pay['arms']['dist']
c=pay['arms']['source']
assert (len(c['rows']),len(c['cached']),c['supported'],c['unauthorized'],c['unsupported'],c['calls'],c['finished'])==(48,15,12,15,9,354,48)
assert voice['arms']['source']==voice['arms']['dist']
for arm,n in [('source',60),('v73',27)]:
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
panels75=dict(permission=48,payment=15,selection=87,prior_wins=8,limits=5,shapes=18,review=219,continuations=63,challenge=96)
expected=set(previous['evidence'])|{'challenge.json'}
evidence={p.name:digest(p.read_bytes()) for p in sorted(z.glob('*.json')) if p.name!='verified.json'}
assert expected==set(evidence),sorted(expected^set(evidence))
manifest=dict(source=rev,identity=chosen['candidate'],control=control,decision=plan_rev,recheck='3730f2ae80abf8c8924357bd6de8d6f8c57a5205',release='hold',submitted=False,paid=False,
    historical_warnings=dict(changed=0,n=216,confirmed=192,second=180),ordinals=ordinal,jobs_per_file=191,locations_moved=len(moved),
    retained_per_file=dict(direct=146,rebuilt=34),observations_per_file=18328,matched_per_file=1692,independent=impact,additional_matches_per_file=1185,baskets_per_file=360,callers_per_file=180,
    extra_per_file=previous['extra_per_file'],usable=899999-len(candidate),fresh=panels75,
    physical=pair['source']['checks'],recipes={k+'.md':doc for k,(doc,data) in recipes.items()},evidence=evidence)
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
assert get('verified')==manifest
print(len(evidence),manifest['identity'],manifest['fresh'])
VERIFYBUILD75
```

## Archive

Commit distribution and lab before this step. Load only the program definition from the first builder block in a fresh shell. Rerun against the committed distribution and only then write the gate and archive once. The second pass accepts the committed lab revision at its prompt. The preload option allows independent peer reads to run early. No artifact comparison takes place until the revision is supplied. Changed peers are re-read by the builder.

```bash
python3 -IB -c "$program" freeze --preload

python3 -IB - <<'FREEZE75'
import json,sys,subprocess,re,hashlib
from pathlib import Path
from types import SimpleNamespace
root=Path('forks/fork_4')
b=root/'analysis/v75-build'
target=root/'agent_v75.py'
gate=root/'dist/gate-v75.json'
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
for path in [root/'agent.py',root/'dist/agent.py',b/'README.md',b/'replay.md',b/'out/verified.json']:
    assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(path)])
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
proof=json.loads((b/'out/verified.json').read_bytes())
assert proof['release']=='hold' and proof['identity']['sha256']==hashlib.sha256(raw).hexdigest()
prepared=Path('/tmp/oro-f4-v1/v75-build/freeze/out/build.json')
data=json.loads(prepared.read_bytes())
first=json.loads((b/'out/gate.json').read_bytes())
assert first['ok'] and data['ok'] and data['compared']>=first['compared']>=510
assert data['artifact_sha256']==first['artifact_sha256']==proof['identity']['sha256']
assert data['artifact']==str(root/'dist/agent.py')
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
with gate.open('xb') as f:f.write(prepared.read_bytes())
builder.freeze(data,SimpleNamespace(json=gate,version=75,label='Honor buyer requests to defer a decision on the current offer and share the delivery condition suffix'))
assert target.read_bytes()==raw
record=json.loads(target.with_suffix('.json').read_bytes())
assert record['version']==75 and record['artifact']==proof['identity'] and not record['paid_evaluations'] and not record['submissions']
print(data['compared'],record['build_commit'])
FREEZE75
```

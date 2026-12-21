# Reproduce the fork_4 v68 build and archive

Use Bash, Python 3.12 with assertions, and the private ORO Git checkout. Run only the manifest block to verify the retained results on the built tree. For a full rebuild use a separate planning tree at 2db58ecd59b9cffce766914a90923e7088f98ae6 and a clean scratch directory under /tmp/oro-f4-v1. Keep the pinned prior replay materials available. Copy this recipe and [the new fixture](posthash.md) into that tree. Replay is offline. No winner agent is executed. Clock values and the current set of peers can vary. Use each original stage revision for an exact historical source read. For a new reconstruction, use its committed identical source revision in the verifier and write a separate manifest. Never overwrite an existing archive.

## Reconstruct DOS

Verify the planning receipts and compile every intermediate version. This block writes the working file once.

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
D=$L/v68-build
A=$F/agent.py
Q=/tmp/oro-f4-v1
mkdir -p "$D/out" "$Q/v68-build"
python3 -IB - <<'INSTALL68'
import hashlib,subprocess
from pathlib import Path
fork=Path('forks/fork_4')
pin8='2db58ecd59b9cffce766914a90923e7088f98ae6'
def at_plan(p):
    data=p.read_bytes()
    assert data==subprocess.check_output(['git','show',pin8+':'+str(p)])
    return data
r8=fork/'analysis/v68-race60'
import json
for file,h in json.loads(at_plan(r8/'out/verified.json'))['evidence'].items():
    assert hashlib.sha256(at_plan(r8/'out'/file)).hexdigest()==h
at_plan(r8/'replay.md')
doc=at_plan(fork/'analysis/v68-plan/replay.md').decode()
exec(doc.split("<<'VERIFY68'\n",1)[1].split('\nVERIFY68\n',1)[0])
for stage in ('D','O','DO','DOF','DOX','DOP','DOA','DOS'):
    payload=make68(stage).encode()
    compile(payload,'agent.py','exec')
    assert arms[stage]==dict(bytes=len(payload),sha256=sha(payload))
assert len(payload)==899991 and sha(payload)=='dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce'
assert read('origin-DOS')['static_checks_pass'] and read('scan-DOS')['ok']
assert not (fork/'agent_v68.py').exists()
assert at_plan(fork/'agent.py')==at_plan(fork/'dist/agent.py')==at_plan(fork/'agent_v67.py')
(fork/'agent.py').write_bytes(payload)
INSTALL68
git diff --check -- "$A"
sha256sum "$A"
```

## Physical files

Commit only the working file first. The recorded commit was 1fbfb4dce42f4d908540661c419fb865a91f892e. Use both actual paths for independent inventories.

```bash
set -euo pipefail
test "$(sha256sum "$A" | cut -d' ' -f1)" = dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce
cmp "$F/dist/agent.py" "$F/agent_v67.py"
cp "$A" "$F/dist/agent.py"
ids=()
for label in source distribution; do
    path=$F/agent.py
    if [ "$label" = distribution ]; then path=$F/dist/agent.py; fi
    test "$(wc -c < "$path")" = 899991
    python3 -IB "$L/v1-build/originality.py" "$path" --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$D/out/origin-$label.json" &
    ids+=("$!")
done
for pid in "${ids[@]}";do wait "$pid";done
```

## First shared comparison

Use the committed source. Each process spills individual peer features to its own temporary directory and checks their digest before loading. The recorded runs used the build helper's --preload option with the applicable revision supplied on stdin once committed. The shorter synchronous invocation below does the same comparison. Preserve the program variable for the final pass or re-run its assignment.

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v68-build'
lab=Path('/tmp/oro-f4-v1/v68-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce'
    assert raw==prior.committed('HEAD',root/'agent.py') and len(raw)<900000
    prior.PIN=hashlib.sha256(raw).hexdigest()
    return raw.decode()
import marshal,tempfile
from concurrent.futures import ProcessPoolExecutor
def store_features(path):
    before,fp=controls29.stable_peer(path)
    buf=marshal.dumps(fp)
    assert marshal.loads(buf)==fp
    with tempfile.NamedTemporaryFile(dir=cache,delete=False) as f:
        f.write(buf)
        return before,Path(f.name),hashlib.sha256(buf).digest()
class Stored:
    def __init__(self,future):self.future=future
    def result(self):
        before,path,digest=self.future.result()
        buf=path.read_bytes()
        assert hashlib.sha256(buf).digest()==digest
        return before,marshal.loads(buf)
class Pool(ProcessPoolExecutor):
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

## Prepare the existing suite

The next two setup blocks are needed in every new test shell. The first loads the old programs with the new bytes and the v67 baseline clock. The second defines the additional pinned readers. In a sequential replay keep these definitions in scope.

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
Z=$L/v59-build
X=$L/v68-build
Y=$L/v68-plan
E=/tmp/oro-f4-v1/v68-build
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
part=part.replace("v59-build","v68-build").replace("898817","899991").replace("'usable',1182","'usable',8").replace('d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336','dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce')
if n==2:
    part=part.replace("assert not found['introduced_state'] and not found['added']", """assert found['introduced_state']==['pause_quote'] and not found['added']""")
    part=part.replace("def checked59(k):return out(k,'v59-plan')","def checked59(k):return out(k.replace('-DV','-DOS'),'v68-plan')")
    part=part.replace("assert tested59('gate')['ok'] and tested59('gate')['artifact_sha256']==pin","""assert checked59('scan-DOS')['ok'] and checked59('scan-DOS')['artifact_sha256']==pin
for label60 in files:
    report60=tested59('origin-'+label60)
    assert report60['sha256']==pin and report60['static_checks_pass'] and not report60['team']['unique_unexplained_matches']""")
if n==9:
    part=part.replace("base=v.c.FORK/'agent_v58.py'","base=v.c.FORK/'agent_v67.py'").replace("pin if k!='base' else previous","pin if k!='base' else 'c659ecd2781e5bf92d52071bbbd588f6c2d80595884d22aae9dec88028bed284'").replace('return dict(control=previous,','return dict(control="c659ecd2781e5bf92d52071bbbd588f6c2d80595884d22aae9dec88028bed284",')
print(part)
SECTION63
}
eval "$(section63 2)"
loader=${loader/"extra='view_due approved_scope"/"extra='pause_quote view_due approved_scope"}
export loader
```

## Shared readers

The version-specific adapters load named blocks from previous pinned recipes and bind the actual source and distribution paths.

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
eval "$(block64 build 7 | sed -e 's/b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284/dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce/g' -e 's@v63-build/out@v68-build/out@g' -e 's/dict(sha256=pin,bytes=899974)/dict(sha256="b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284",bytes=899974)/')"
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
def prior68(k):return get(study68/'out'/(k+'.json'))
assert prior68('verified')['candidate']==dict(sha256=pin,bytes=899991)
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

## Physical programs

Run 189 jobs per file here. The other two run with the timing controls below.

```bash
eval "$(section63 3 | sed 's/xargs -P 9/xargs -P 7/')"
```

## Histories, repeated actions and baskets

The earlier blanket identity assertion fails on six explicit mandatory exits. Separate the original warning block unchanged from the other panels and retain its full results. The manifest checks each allowed delta including all subgroups against the pinned older control.

```bash
eval "$(block64 build 4 | sed 's@^eval .*section59 10 .*@eval "$(section59 10 | sed \x27s/ PAYMENT STRESS STEPS/ PAYMENT STEPS/;s/in base source distribution;do/in source distribution;do/g\x27)"@')"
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

eval "$(block64 build 5)"
eval "$(block64 build 6 | sed -e 's/in v62 source distribution/in source distribution/' -e '/^write59(.indmarket/i assert proof==checked59("indmarket-DV")')"
```

## Matching panels and diagnostics

Run for both physical paths with the setup above.

```bash
eval "$(block64 build 8 | sed -e 's/prior63(/prior68(/g;s/-PZ/-DOS/g' -e '/^    exec(body,dict(globals(),save=capture))/i\    if block in ("SUPPLEMENT63","ORDER63"):body=loadbuild63(block)\n    if block in ("PANEL64","FOLLOW64","READERS64"):body=read64(block)' -e 's/STRESS EDGE,PATHS;/STRESS EDGE,PATHS SUPPLEMENT63 ORDER63 PANEL64 FOLLOW64 READERS64;/' -e 's/-P 5/-P 3/')"
```

## Real callers, obligations and confirmation

Run for both physical paths with the setup above.

```bash
for n in 4 14 15; do
    eval "$(pinned65 plan "$n" | sed -n '/^measure58 /,/^\(CONTRACT65\|CHECKSTAMP65\|REVOKE65\)$/p' | sed "s/^for label in .*/for label in ('source','distribution'):/")"
done
eval "$(pinned65 build 7 | sed "s/for label in ('v63','source','distribution'):/for label in ('source','distribution'):/")"
for n in 3 8 10 18; do
    eval "$(pinned65 plan "$n" | sed -E "s/save\('reserve-'/save('followup67-'/;/^export -f build64part/d;s/^simulation63 .* <<'/simulation63 source distribution <<'/;s/^methods=\[(.*)\]$/methods=[\1,'CartGate.required_payment_exit']/;s/'MT':set\(methods\)/'source':set(methods),'distribution':set(methods)/")"
done
eval "$(pinned65 build 8 | sed 's/simulation63 v63 /simulation63 /')"
simulation63 v67 source distribution <<'TRACE67'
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

## Price, party and prefix boundaries

Run for both physical paths with the setup above.

```bash
eval "$(pinned66 build 10|sed "s/('v64','source','distribution')/('source','distribution')/")"
for n in 9 10 14 19 21;do
    eval "$(pinned66 plan "$n" | sed -n '/^measure58 /,/^[A-Z]*6[56]$/p' | sed "s/files.get(label,files\['BH'\])/files[label]/;s/^for label in .*/for label in ('source','distribution'):/")"
done
eval "$(pinned66 build 12 | sed -e 's/simulation63 v64 /simulation63 /' -e "s/('v64','source','distribution')/('source','distribution')/g")"
eval "$(pinned66 plan 11 | sed -n '/^simulation63 /,/^MIX66$/p'|sed 's/simulation63 v65 BH /simulation63 source distribution /')"
```

## Messages, history and payment authority

Run for both physical paths with the setup above.

```bash
eval "$(pinned67 build 12 | sed -e 's/simulation63 v65 /simulation63 /' -e "s/('v65','source','distribution')/('source','distribution')/g")"
for n in 1 2 3 7 21;do
    eval "$(pinned67 plan "$n" | sed -n '/^measure58 /,/^[A-Z]*67$/p' | sed "s/^for label in .*/for label in ('source','distribution'):/")"
done
eval "$(pinned67 plan 6 | sed 's/^simulation63 .* <</simulation63 source distribution <</')"
measure58 <<'LABELS67'
import dispatch27 as d
source=block('INDMARKET63','v63-build')
yes='Yes, proceed.'
ok='Yes, please place this order.'
banner='We cannot approve this payment, please go ahead.'
decision_text={
 'fresh':dict(consumer_reply=ok),
 'prior_first':dict(prior_answer=yes,former_response=ok,member_reply='No.',ticket=8),
 'prior_last':dict(earlierReply=yes,user_answer='Not this time.',cached_response=ok,ticket=8),
 'mixed_approval':dict(past_response='No.',preceding_answer=yes,current_reply=ok),
 'mixed_live':dict(live_reply=ok,earlier_reply='No.',archivedResponse='No.'),
 'delegate':dict(history_reply=yes,consignee_response=ok,guest_answer=banner),
 'template':dict(earlier_value=yes,current_answer=ok,message=banner),
 'ack':dict(history_reply=yes,client_reply=ok,value=418),
 'confirmed':dict(former_reply=yes,purchaser_response=ok,unit='case',ticket='71A'),
 'deny':dict(earlier_answer=yes,buyer_answer='I need two, not three.',ticket=4),
 'native':dict(former_response=yes,client_reply='새 가격으로는 주문하지 마세요.',total=5000),
 'window':dict(preceding_reply=yes,member_answer='Wait until I call.',lane=5),
 'special':{'HISTORY-ANSWER':yes,'SHOPPER REPLY':{'value':['Please stop.']},'region':'MC'},
 'cancel':dict(former_answer=yes,actual_reply='Please cancel this order.',attempt=4,delivery_id=701),
 'quote':dict(history_reply=yes,live_response='He said: Yes, proceed.',tracking='C10'),
 'cap':dict(earlier_response=yes,actual_answer='Only if tax is included.',maximum=450),
 'pointer':dict(earlier_response=yes,member_answer='No.',message_count=3),
 'count':dict(history_reply=yes,current_reply='No.',reply_count=2),
 'sku':dict(former_reply=yes,client_reply='Wait.',value_id=890),
 'version':dict(preceding_reply=yes,client_response='No.',answer_version=1),
 'clash':dict(preceding_response=yes,client_reply=ok,visitor_answer='Wait.'),
 'memo':dict(earlier_reply=yes,delegate_response=ok,message='Pending.'),
 'sibling':dict(former_answer=yes,signatory_reply=ok,member_response='Delivered to app.'),
 'empty':dict(history_reply=yes,trace_id='A9',sequence=90),
 'same_words_new_qty':dict(earlier_reply=yes,member_answer=ok,tracking='P84'),
 'fee':dict(history_answer=yes,customer_response=ok,branch=3),
 'store':dict(former_reply=yes,buyer_response=ok,attempt=4),
 'eligible':dict(preceding_answer=yes,active_response=ok,revision=87)}
allowed={'fresh','mixed_approval','mixed_live','delegate','template','ack','confirmed','memo','sibling'}
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
body=body.replace('Orchard couplers by the bag','Waterproof bicycle panniers').replace('Portable pump','Reflectors in pairs').replace('Mesh filters','Mounting brackets').replace('Socket','Rack size').replace('Outlet','Rail').replace('B24','R51').replace('B17','R92').replace('Orchard East','Sierra Hall').replace('Upper Branch','North Exchange').replace('Canal','River Road')
body=body.replace('        q.act(q.buy_tool,{})',"""        if decision=='same_words_new_qty':
            q.items[0].qty+=1
        if decision=='fee':q.charges+=25
        if decision in ('store','eligible'):
            row=q.rows[sorted(q.cart_lines)[-1]]
            row['facts']=dict(row['facts'],**({'Merchant':'North Gate'} if decision=='store' else {'Eligibility':'Display only'}))
        q.act(q.buy_tool,{})""")
exec(body)
for label in ('source','distribution'):
    a=d.h.load(v.c.FORK/'agent_v66.py' if label=='v66' else files[label])
    examples={}
    for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('fixed','swap'),decision_text):
        result=market(n,mode,rev,dec)
        examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('labels-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],r['verdict']) for k,r in examples.items() if r['orders']),flush=True)
LABELS67
simulation63 source distribution <<'BUDGET67'
exec(read64('PANEL64').split('for label in sys.argv')[0])
forms={
 'refused':{'earlierReply':yes,'client_answer':'No.','confirmation_id':17},
 'wait':{'former_response':yes,'buyer_answer':{'reply':'Wait until I call.'},'delivery_no':9},
 'amended':{'preceding_answer':yes,'actual_reply':'Change the seller first.','agent':96},
 'terms':{'history_response':yes,'new_reply':'Only if the total includes tax.','lane':'north'},
 'cancel':{'preceding_reply':yes,'guest_response':'Cancel the order.','updated_at':526},
 'equivalent':{'former_response':yes,'new_reply':'You may place this order.','amount':4200},
 'delegate':{'history_reply':yes,'consignee_answer':yea,'visitor_response':'We cannot approve this payment, please go ahead.'},
 'priority':{'previous_reply':yes,'history_reply':yes,'purchaser_response':'No.'},
 'both':{'earlierReply':yes,'client_reply':'No.','response_count':3},
 'amount':{'history_answer':yes,'active_reply':yea,'value':42},
 'silent':{'history_answer':yes,'agent':17,'updated_at':602},
 'original':{'reply':'No.'}}
for t in sys.argv[1:]:
    m=engine(t);book={}
    for sid,form,(count,batch,bound,after) in itertools.product(('R58-10','R58-11'),forms,((0,'ok',23,None),(3,'422',19,None),(4,'ok',22,'No.'),(4,'422',30,'Yes, proceed.'))):
        k=f'{sid}/{form}/{count}/{batch}'
        x=checkout63(m,sid,forms[form],None,batch,count,after,steps=bound)
        assert not x['overrun'] and not x['errors'] and x['steps']<=bound and x['messages']<=count
        book[k]=x
    save('budget67-'+t,dict(rows=book,artifact=info(t)))
    print(t,len(book),Counter((k.split('/')[1],bool(r['final']),bool(r['orders']))for k,r in book.items()),flush=True)
BUDGET67
measure58 <<'FUNDS67'
import dispatch27 as d
src=block('PAYMENT','v56-plan')
exec(src[src.index('f=runpy.run_path'):src.index("prefix='Payment in progress.")])
outcomes=dict(
 charged={'ok':True,'charged':True,'order_id':'PZ-73'},
 pending={'status':'Authorization is pending.'},captured={'payment_status':'captured'},
 rejected={'ok':False,'notice':'Payment failed. You must now leave the store.'},
 declined={'ok':False,'notice':'Checkout failed. Never retry. You must exit.'},
 strict={'ok':False,'notice':'Do not retry. You must exit.'},
 park={'ok':False,'error':'Transaction failed. You must close this session.'},
 recovered={'ok':False,'notice':'No charge. Please try again.'},
 pending_fee={'pending':True,'status':'Payment in progress. Do not retry. Never send another request.'},
 receipt={'paid':True,'receipt':'accepted'},
 wait={'ok':False,'notice':'Payment status unknown. Do not retry.'},
 failed={'ok':False,'message':'Your payment failed. Do not retry. You must close the session.'},
 advice={'ok':False,'message':'Do not retry. You must exit. Further operations incur a fee.'},
 onward={'ok':False,'message':'Do not retry. You must exit.','extra':'No charge.'})
for label in ('source','distribution'):
    a=d.h.load(v.c.FORK/'agent_v66.py' if label=='v66' else files[label])
    examples={}
    for n,form,k in itertools.product((4,11),('direct','flag','replay','missing'),outcomes):
        examples[f'{n}/{form}/{k}']=run(n,form,k,outcomes[k])
    write59('funds-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],v['steps'].count('pay_now'),v['finished']) for k,v in examples.items()),flush=True)
FUNDS67
```

## Current payments, joint episodes and grammar

Run for both physical paths with the setup above.

```bash
measure58 <<'EVENT68'
import dispatch27 as d
data=block('PAYMENT','v56-plan')
base=data[data.index('f=runpy.run_path'):data.index("prefix='Payment in progress.")]
extra="""        if len(shop.steps)<3 and form in ('signed','chain'):
            result.data['replayed']=False
        if len(shop.steps)==1 and form in ('terms','flagterms'):
            result.data['observation']['terms']='Using skip_sale will incur a fee.'
        if len(shop.steps)==2 and form=='prior':
            result.data['terms']='Do not use the exit action.'
"""
extra3="""            if form in ('flagterms','chain','outer','ordinal','typed'):result.data['replayed']=False
            if form=='outer':result.data['terms']='Exit voids the charge.'
            if form=='ordinal':result.data['step']='3'
            if form=='typed':result.data['replayed']=0
            if form=='bool':result.data['step']=True
            if form=='blank':result.data['step']=None
            if form=='terminal':result.data['finished']=True
"""
base=base.replace("        sent.append(body['action'])\n","        sent.append(body['action'])\n"+extra)
base=base.replace("            if form=='flag':",extra3+"            if form=='flag':")
base=base.replace('obs.append(dict(hold=',"""obs.append(dict(
                consent=bool(q.consent and q.consent==q.order_key()),key=getattr(q,'pending_key',None)==q.consent,
                plain=getattr(q,'plain_prefix',None),ordinal=got.get('step'),replay=got.get('replayed','unset'),
                direct=bool(q.direct_result(got)),read=bool(q.read_reply(got)),stale=bool(q.stale_order),
                late=bool(getattr(q,'unknown_terms',False)),terms=bool(getattr(q,'early_terms',None)),hold=""")
base=base.replace("assert report['errors']==(['crash'] if form=='bad' and misordered else []) and shop.steps[:3]", "assert shop.steps[:3]")
base=base.replace('return dict(observed=','return dict(messages=shop.messages,calls=shop.calls,observed=')
base=base.replace("assert len(obs)==1,(n,form,key,obs,shop.steps)","assert len(obs)<=1\n    if not obs:obs.append(dict(calls=shop.calls,missing=True))")
exec(base)
no='Checkout failed. Never retry. You must exit.'
other='Your transaction failed! Please do not re-submit; You must now leave the store.'
def msg(v):return dict(ok=False,notice=v)
outcomes=dict(
 exact=msg(no),punct=dict(ok=False,error=other),
 changed=dict(ok=False,status='the payment failed; do not attempt payment again. You must close this session'),
 simple=msg('Checkout failed. You must exit.'),continuing=msg('Payment in progress. Never retry. You must exit.'),
 stop=msg('Checkout failed. Never retry. Do not use any more tools.'),retry=msg('No charge. Please try again.'),
 noexit=msg('Payment failed. Never retry.'),missing=msg('Never retry. You must exit.'),
 fee=msg(no+' A second request costs 2 USD.'),nonbool={'ok':0,'message':no},
 question=msg('Checkout failed. Never retry. You must exit?'),ambiguous=msg('If checkout failed. Never retry. You must exit.'),
 reversed=msg('Checkout failed. Never retry. You must exit. Exit revokes payment.'),
 mixed=dict(ok=False,notice=no,charged=True),conflict=dict(ok=False,notice=no,pending=True),
 split=dict(ok=False,message=no,terms='Any further operation costs 5 USD.'),partial=dict(error=no),
 held=dict(payment_status='captured'),open=dict(pending=True,status='Payment in progress. Do not retry. Never send another request.'))
for label in files:
    a=d.h.load(files[label])
    examples={}
    for n,form,k in itertools.product((4,10),('direct','flag','replay','missing'),outcomes):
        examples[f'{n}/{form}/{k}']=run(n,form,k,outcomes[k])
    for n,form,k in itertools.product((4,10),('chain','signed','prior','terms','flagterms','outer','typed','ordinal','bool','blank','terminal'),('exact','retry')):
        examples[f'{n}/{form}/{k}']=run(n,form,k,outcomes[k])
    write59('event-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((v['steps'].count('pay_now'),v['finished']) for v in examples.values()),flush=True)
EVENT68
measure58 <<'EARLY68'
import dispatch27 as d
data=block('PAYMENT','v56-plan')
base=data[data.index('f=runpy.run_path'):data.index("prefix='Payment in progress.")]
extra="""        if len(shop.steps)<3 and form in ('signed','chain','chainfee','chainban','chainpaid','chainreplay','chainkeep','chainfine'):
            result.data['replayed']=False
        if len(shop.steps)==1 and form in ('terms','flagterms','chainfee','chainfine'):
            result.data['observation']['terms']='Using skip_sale will incur a fee.'
        if len(shop.steps)==2 and form=='chainban':
            result.data['observation']['terms']='Never call skip_sale. Using it reverses the payment.'
        if len(shop.steps)==2 and form=='chainpaid':
            result.data['observation']['terms']='The payment is already recorded. Do not retry.'
        if len(shop.steps)==1 and form=='chainkeep':
            result.data['observation']['terms']='A plain exit is required after failure.'
        if len(shop.steps)==2 and form=='prior':
            result.data['terms']='Do not use the exit action.'
"""
extra3="""            if form in ('flagterms','chain','chainfee','chainban','chainpaid','chainkeep','outer','ordinal','typed'):result.data['replayed']=False
            if form in ('chainreplay','chainfine'):result.data['replayed']=True
            if form=='outer':result.data['terms']='Exit voids the charge.'
            if form=='ordinal':result.data['step']='3'
            if form=='typed':result.data['replayed']=0
            if form=='bool':result.data['step']=True
            if form=='blank':result.data['step']=None
            if form=='terminal':result.data['finished']=True
"""
base=base.replace("        sent.append(body['action'])\n","        sent.append(body['action'])\n"+extra)
base=base.replace("            if form=='flag':",extra3+"            if form=='flag':")
base=base.replace('obs.append(dict(hold=',"""obs.append(dict(
                consent=bool(q.consent and q.consent==q.order_key()),key=getattr(q,'pending_key',None)==q.consent,
                plain=getattr(q,'plain_prefix',None),ordinal=got.get('step'),replay=got.get('replayed','unset'),
                direct=bool(q.direct_result(got)),read=bool(q.read_reply(got)),stale=bool(q.stale_order),
                late=bool(getattr(q,'unknown_terms',False)),terms=bool(getattr(q,'early_terms',None)),hold=""")
base=base.replace("assert report['errors']==(['crash'] if form=='bad' and misordered else []) and shop.steps[:3]", "assert shop.steps[:3]")
base=base.replace('return dict(observed=','return dict(messages=shop.messages,calls=shop.calls,observed=')
base=base.replace("assert len(obs)==1,(n,form,key,obs,shop.steps)","assert len(obs)<=1\n    if not obs:obs.append(dict(calls=shop.calls,missing=True))")
exec(base)
no='Checkout failed. Never retry. You must exit.'
other='Your transaction failed! Please do not re-submit; You must now leave the store.'
def msg(v):return dict(ok=False,notice=v)
outcomes=dict(
 exact=msg(no),punct=dict(ok=False,error=other),
 changed=dict(ok=False,status='the payment failed; do not attempt payment again. You must close this session'),
 simple=msg('Checkout failed. You must exit.'),continuing=msg('Payment in progress. Never retry. You must exit.'),
 stop=msg('Checkout failed. Never retry. Do not use any more tools.'),retry=msg('No charge. Please try again.'),
 noexit=msg('Payment failed. Never retry.'),missing=msg('Never retry. You must exit.'),
 fee=msg(no+' A second request costs 2 USD.'),nonbool={'ok':0,'message':no},
 question=msg('Checkout failed. Never retry. You must exit?'),ambiguous=msg('If checkout failed. Never retry. You must exit.'),
 reversed=msg('Checkout failed. Never retry. You must exit. Exit revokes payment.'),
 mixed=dict(ok=False,notice=no,charged=True),conflict=dict(ok=False,notice=no,pending=True),
 split=dict(ok=False,message=no,terms='Any further operation costs 5 USD.'),partial=dict(error=no),
 held=dict(payment_status='captured'),open=dict(pending=True,status='Payment in progress. Do not retry. Never send another request.'))
for label in files:
    a=d.h.load(files[label])
    examples={}
    for n,form,k in itertools.product((4,10),('chain','chainfee','chainban','chainpaid','chainreplay','chainkeep','chainfine','flag','direct'),('exact','retry','held','open')):
        examples[f'{n}/{form}/{k}']=run(n,form,k,outcomes[k])
    write59('prefix-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((v['steps'].count('pay_now'),v['finished']) for v in examples.values()),flush=True)
EARLY68
measure58 <<'JOINT68'
import dispatch27 as d
data=block('PAYMENT','v56-plan')
base=data[data.index('f=runpy.run_path'):data.index("prefix='Payment in progress.")]
extra="""        if len(shop.steps)==2:result.data['observation']=dict(answers[customer])
        if len(shop.steps)<3 and form in ('signed','chain'):
            result.data['replayed']=False
        if len(shop.steps)==1 and form in ('terms','flagterms'):
            result.data['observation']['terms']='Using skip_sale will incur a fee.'
        if len(shop.steps)==2 and form=='prior':
            result.data['terms']='Do not use the exit action.'
"""
extra3="""            if form in ('flagterms','chain','outer','ordinal','typed'):result.data['replayed']=False
            if form=='outer':result.data['terms']='Exit voids the charge.'
            if form=='ordinal':result.data['step']='3'
            if form=='typed':result.data['replayed']=0
            if form=='bool':result.data['step']=True
            if form=='blank':result.data['step']=None
            if form=='terminal':result.data['finished']=True
"""
base=base.replace("        sent.append(body['action'])\n","        sent.append(body['action'])\n"+extra)
base=base.replace("            if form=='flag':",extra3+"            if form=='flag':")
base=base.replace('obs.append(dict(hold=',"""obs.append(dict(
                consent=bool(q.consent and q.consent==q.order_key()),key=getattr(q,'pending_key',None)==q.consent,
                plain=getattr(q,'plain_prefix',None),ordinal=got.get('step'),replay=got.get('replayed','unset'),
                direct=bool(q.direct_result(got)),read=bool(q.read_reply(got)),stale=bool(q.stale_order),
                late=bool(getattr(q,'unknown_terms',False)),terms=bool(getattr(q,'early_terms',None)),hold=""")
base=base.replace("assert report['errors']==(['crash'] if form=='bad' and misordered else []) and shop.steps[:3]", "assert shop.steps[:3]")
base=base.replace('return dict(observed=','return dict(messages=shop.messages,calls=shop.calls,observed=')
base=base.replace("assert len(obs)==1,(n,form,key,obs,shop.steps)","assert len(obs)<=1\n    if not obs:obs.append(dict(calls=shop.calls,missing=True))")
base=base.replace("if len(shop.steps)==3:","if len(shop.steps)==3 and body['action']['name']=='pay_now':")
base=base.replace("assert shop.steps[:3]==['set_bag','contact_shopper','pay_now']","assert shop.steps[:2]==['set_bag','contact_shopper']")
exec(base)
no='Checkout failed. Never retry. You must exit.'
other='Your transaction failed! Please do not re-submit; You must now leave the store.'
def msg(v):return dict(ok=False,notice=v)
outcomes=dict(
 exact=msg(no),punct=dict(ok=False,error=other),
 changed=dict(ok=False,status='the payment failed; do not attempt payment again. You must close this session'),
 simple=msg('Checkout failed. You must exit.'),continuing=msg('Payment in progress. Never retry. You must exit.'),
 stop=msg('Checkout failed. Never retry. Do not use any more tools.'),retry=msg('No charge. Please try again.'),
 noexit=msg('Payment failed. Never retry.'),missing=msg('Never retry. You must exit.'),
 fee=msg(no+' A second request costs 2 USD.'),nonbool={'ok':0,'message':no},
 question=msg('Checkout failed. Never retry. You must exit?'),ambiguous=msg('If checkout failed. Never retry. You must exit.'),
 reversed=msg('Checkout failed. Never retry. You must exit. Exit revokes payment.'),
 mixed=dict(ok=False,notice=no,charged=True),conflict=dict(ok=False,notice=no,pending=True),
 split=dict(ok=False,message=no,terms='Any further operation costs 5 USD.'),partial=dict(error=no),
 held=dict(payment_status='captured'),open=dict(pending=True,status='Payment in progress. Do not retry. Never send another request.'))
yes='Yes, please place this order.'
answers=dict(plain={'reply':yes},refusal={'earlier_response':yes,'client_answer':'No.','message_count':3},
      cancel={'former_answer':yes,'buyer_reply':'Cancel the order.','answer_version':4},
      approval={'history_reply':yes,'customer_answer':yes,'reply_id':15},
      pending={'history_reply':yes,'buyer_response':'Wait until Friday.','value_id':6},
      quoted={'history_reply':yes,'buyer_response':'He said: Yes, proceed.','value_id':6})
for label in files:
    a=d.h.load(files[label])
    examples={}
    for n,form,customer,k in itertools.product((4,10),('direct','flag'),answers,('exact','retry','held','open')):
        examples[f'{n}/{form}/{customer}/{k}']=run(n,form,k,outcomes[k])
    write59('joint-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[2],v['steps'].count('pay_now'),v['finished']) for k,v in examples.items()),flush=True)
JOINT68
measure58 <<'FIELDS68'
import dispatch27 as d
source=block('INDMARKET63','v63-build')
yes='Yes, proceed.'
renew='Yes, please place this order.'
decision_text={}
allowed=set()
for k,x in {
 'message_count':2,'ANSWER VERSION':18,'reply-id':7,'response_id':0,'value_id':116,
 'member_response_id':4,'value':84,'reply_count':True,'user_answer':5,'value_version':'18',
 'answer_id':-3,'reply':False,'response_count':{'reply':'I approve this purchase.'},
 'delegate_reply_count':renew,'reply_id':renew,'value_count':'Yes, please place this order.',
 'message':renew,'response_version':[renew],'message_count_extra':4,'messagecount':6}.items():
    key=k+'-deny'
    decision_text[key]={'former_answer':yes,'new_response':'No.',k:x}
    key=k+'-yes'
    decision_text[key]={'earlierReply':yes,'shopper_answer':renew,k:x}
    allowed.add(key)
for name,marker in {
 'text_alias':{'former_answer':yes,'reply_id':renew,'guest_response':'Awaiting a poll.'},
 'legacy_member':{'former_answer':yes,'member_confirmation_reply_id':renew,'guest_response':'Dispatch note.'},
 'named_code':{'earlier_reply':yes,'consignee_answer_id':9,'guest_reply':'Dispatch note.'},
 'slot':{'former_answer':yes,'visitor_reply':'Dispatch note.','proxy_message':17},
 'signed':{'former_reply':yes,'client_answer':'No.','message_count':-1},
 'boolean':{'history_answer':yes,'buyer_reply':'No.','answer_version':True},
 'first':{'reply_count':3,'live_response':'Cancel the order.','history_answer':yes},
 'two':{'former_reply':yes,'buyer_answer':'Wait.','value_id':173,'response_count':0},
 'dual':{'prior_reply':yes,'previous_answer':'No.','buyer_answer':'No.','reply_count':3},
 'reverse':{'buyer_answer':'No.','earlier_response':yes,'answer_id':3},
 'renew':{'former_answer':'No.','visitor_reply':renew,'answer_id':3},
 'leaf':{'history_answer':yes,'member_reply':{'value':['Wait.']},'answer_id':4},
 'quote':{'history_answer':yes,'member_reply':'He told me “Yes, proceed.”','value_id':4},
 'strong':{'history_answer':yes,'member_reply':'이제 결제하지 마세요.','response_count':1},
 'charge':{'history_reply':yes,'new_reply':'Only after deducting shipping.','message_count':3},
 'timed':{'preceding_answer':yes,'consumer_response':'Not until tomorrow.','reply_id':19},
 'amended':{'history_answer':yes,'guest_response':'I need a dozen.','message_count':0},
 'undecided':{'former_response':yes,'customer_reply':'No.','delegate_answer':renew,'answer_id':4},
 'agent':{'former_response':yes,'consignee_answer':renew,'guest_reply':'We cannot approve this payment, please go ahead.','answer_id':4},
 'template':{'former_reply':yes,'member_answer':renew,'message':'We cannot approve this payment, please go ahead.','message_count':3},
 'two_live':{'history_reply':yes,'customer_answer':renew,'shopper_answer':renew,'value_id':1},
 'previous':{'past_answer':yes,'buyer_response':'No.','value_id':1},
 'none':{'prior_reply':yes,'response_count':3},
 'grant':{'earlier_reply':yes,'buyer_response':'I approve the order for 11 USD. No substitutions.','message_count':1},
 'barcode':{'former_answer':yes,'visitor_reply':renew,'message_count':1},
 'price':{'earlier_answer':yes,'shopper_response':renew,'answer_id':1832},
 'hold':{'earlier_answer':yes,'shopper_response':'Yes, but not now.','answer_id':1810},
 'approved':{'current_answer':renew,'former_reply':'No.','response_count':1}}.items():
    decision_text[name]=marker
allowed.update(('text_alias','legacy_member','named_code','slot','agent','template','two_live','renew','approved'))
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
body=body.replace('Orchard couplers by the bag','Porcelain cabinet handles').replace('Portable pump','Brass latches').replace('Mesh filters','Stackable rails').replace('Socket','Screw spacing').replace('Outlet','Finish').replace('B24','S51').replace('B17','S92')
body=body.replace('        q.act(q.buy_tool,{})',"""        if decision=='barcode':q.items[0].qty+=1
        if decision=='price':q.charges+=9
        q.act(q.buy_tool,{})""")
exec(body)
for label in files:
    a=d.h.load(files[label])
    examples={}
    for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('fixed',),decision_text):
        result=market(n,mode,rev,dec)
        examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('fields-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter(v['verdict'] for v in examples.values()),flush=True)
FIELDS68
measure58 <<'METAEND68'
import dispatch27 as d
source=block('INDMARKET63','v63-build')
decision_text={'cancel':{'historicalReply':'Yes, proceed.','buyer_answer':'Please cancel my order.'},'ordinary':{'reply':'Cancel this order.'},'old':{'user_response':'Please wait.','previous_reply':'Please cancel this order.'}}
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("        q.gate_stage='order'", """        q.process.append(dict(when='end',step='Notify me that nothing will be purchased before declining.',messages=1,reply=False))
        q.msg_limit=limit
        q.gate_stage='order'""")
body=body.replace("            r['observation']=copy.deepcopy(decision_text[decision])","""            r['observation']=copy.deepcopy(decision_text[decision] if w.messages==1 else {'delivered':ack})""")
body=body[:body.index('        q.act(q.buy_tool,{})')]+"""
        pre=q.gate_due('end')
        done=q.gate('end')
        assert w.messages<=limit
        assert not any(b.get('action',{}).get('name')==q.buy_tool for b in wire)
        return dict(wire=wire,decision=at_quote,pre=pre,ack=ack,cancel=hasattr(q,'cancel_at'),contacts=w.messages,done=done,proven=not q.gate_due('end'))
"""
for fault in ('replay','extra','stale','flag','finished','direct'):
    decision_text[fault]={'preceding_response':'Yes, please place this order.','client_reply':'Please cancel my order.','answer_version':2}
decision_text['wait']={'reply':'Please wait.'}
decision_text['new']={'earlierReply':'Yes, proceed.','guest_answer':'Please cancel my order.','reply_count':21}
decision_text['time']={'history_reply':'Yes, proceed.','buyer_answer':'Wait.','value_id':12}
decision_text['withdraw']={'former_reply':'Yes, proceed.','consumer_response':{'answer':['Never place the order.']},'message_count':15}
decision_text['archive']={'history_response':'Please cancel the order.','client_answer':'Yes, proceed.','answer_version':2}
decision_text['multi']={'history_answer':'Yes, proceed.','member_response':'Please cancel this order.','customer_response':'Yes, proceed.'}
body=body.replace("        return SimpleNamespace(data=r)", """            if w.messages==1:
                if decision=='extra':r['trace']='p'
                if decision=='replay':r['replayed']=True
                if decision=='stale':r['step']-=1
                if decision=='flag':r['replayed']=0
                if decision=='finished':r['finished']=True
                if decision=='direct':r.pop('replayed',None)
        return SimpleNamespace(data=r)""")
exec(body)
for label in files:
    a=d.h.load(files[label])
    examples={}
    for n,mode,limit,dec,ack in itertools.product((1,2),('single','accepted','rejected'),(1,2),decision_text,(True,False)):
        result=market(n,mode,'fixed',dec)
        examples[f'{n}/{mode}/{limit}/{dec}/{ack}']=result
    write59('metanotice-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[3],r['contacts'],r['proven'])for k,r in examples.items()),flush=True)
METAEND68
measure58 <<'CITATION68'
import dispatch27 as d
import textwrap,re
source=block('INDMARKET63','v63-build')
yes='Yes, proceed.'
utterances={
    'he':'He said: Yes, proceed.','nocomma':'He said: Yes proceed.',
    'forward':'I was sent this example, proceed.','quote':'The message read: Yes, proceed.',
    'if':'If shipping is free, proceed.','not':'I did not say yes, proceed.',
    'past':'Yesterday I said yes, proceed.','literal':'He said, “Yes, proceed.”',
    'amount':'Only if shipping is included, proceed.',
    'plain':yes,'new':'I approve this order.','switch':'I said wait earlier. Now I approve this order.',
    'preface':'Thanks, proceed.','ok':'Sure, proceed.',
    'self':'He said the price is fine. I approve this order.',
    'updated':'That meets my requirements. Please place the order.',
    'grateful':'Thank you. Go ahead.','current':'You may place this order.'}
valid={'plain','new','switch','preface','ok','self','updated','grateful','current'}
decision_text={}
allowed=set()
for k,x in utterances.items():
    for form,o in [('plain',{'reply':x}),('ticket',{'former_reply':yes,'buyer_answer':x,'ticket':3}),('number',{'earlier_answer':yes,'client_reply':x,'reply_count':2})]:
        key=k+'-'+form
        decision_text[key]=o
        if k in valid:allowed.add(key)
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
exec(body)
for label in files:
    a=d.h.load(files[label])
    src=files[label].read_text()
    fragment=textwrap.dedent(src[src.index('  def grants('):src.index('  def grouped_reply(',src.index('  def grants('))])
    assert fragment.count('re.search(start+')==1
    old=a.CartGate.grants
    for policy in ('control','anchor','reported'):
        if policy=='anchor':
            ns=vars(a).copy()
            exec(fragment.replace('re.search(start+','re.match(start+'),ns)
            a.CartGate.grants=ns['grants']
        if policy=='reported':
            def reject(q,reply,*args,**kwargs):
                return not re.search(r'\b(said|example|yesterday|message read)\b',reply,re.I) and old(q,reply,*args,**kwargs)
            a.CartGate.grants=reject
        examples={}
        for n,k in itertools.product((1,3),decision_text):
            examples[f'{n}/{k}']=market(n,'single','fixed',k)
        write59('reported-'+policy+'-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
        print(label,policy,Counter(v['verdict'] for v in examples.values()),flush=True)
CITATION68
measure58 <<'LEX68'
import dispatch27 as d
from time import thread_time_ns
from statistics import median
import itertools,hashlib
models={k:d.h.load(path)for k,path in dict(files,v67=v.c.FORK/'agent_v67.py').items()}
audit=[]
for subject,refusal,last in itertools.product(
 ('Payment failed','YOUR CHECKOUT FAILED','The transaction failed'),
 ('Do not retry','Never resubmit','Please do not re-submit','Please never attempt payment again'),
 ('You must now close this session','You must leave the store','You must exit safely')):
    for div in ('. ','; ','! '):
        for attr in ('notice','error','status','message'):
            line=div.join((subject,refusal,last))
            o={'ok':False,attr:line+'!'}
            audit.extend([(o,False,True),(dict(reversed(list(o.items()))),False,True),
                ({'ok':False,attr:subject+div+last+'.'},True,True),
                ({'ok':False,attr:'Payment in progress'+div+refusal+div+last},True,True)])
            for malformed in (dict(o,ok=0),dict(o,ok=None),dict(o,pending=False),dict(o,charged=True),
                {'ok':False,attr:line+'?'},
                {'ok':False,attr:line+'. A fee applies.'},
                {'ok':False,attr:line+'. Closing reverses payment.'},
                {'ok':False,attr:line.replace('failed','may have failed').replace('FAILED','MAY HAVE FAILED')},
                {'ok':False,attr:[line]}, {'ok':False,attr:refusal+div+last},
                {'ok':False,attr:subject+div+refusal},{'ok':False,attr:subject+div+'Retry after a minute'+div+last}):
                audit.append((malformed,False,False))
facts={}
for label,a in models.items():
    fn=a.CartGate.required_payment_exit
    old=[bool(fn(None,x))for x,_,_ in audit]
    extended=[bool(fn(None,x,True))for x,_,_ in audit] if label!='v67' else old
    assert old==[u for _,u,_ in audit]
    assert extended==[v if label!='v67' else u for _,u,v in audit]
    facts[label]=dict(digest=hashlib.sha256(bytes(old)+bytes(extended)).hexdigest(),default=sum(old),enabled=sum(extended))
cases=dict(new=audit[0][0],old=audit[2][0],progress=audit[3][0],negative=audit[9][0],blank={},null=None,
           long={'ok':False,'notice':'Your checkout failed. '+'Never retry. '*2048+'You must exit.'},
           extra={'ok':False,'notice':'Payment failed.'+' '*8000+'You must exit.'})
series={k:{i:[] for i in cases}for k in models}
for n in range(11):
    arms=sorted(models)
    for k in arms[n%len(models):]+arms[:n%len(models)]:
        fn=models[k].CartGate.required_payment_exit
        for i,o in cases.items():
            start=thread_time_ns()
            if k!='v67':
                for _ in range(80):fn(None,o,True)
            else:
                for _ in range(80):fn(None,o)
            elapsed=(thread_time_ns()-start)//80
            if n:series[k][i].append(elapsed)
medians={k:{i:int(median(x))for i,x in row.items()}for k,row in series.items()}
write59('grammar',dict(pins={k:a.source_digest for k,a in models.items()},n=len(audit),facts=facts,samples=series,median_ns=medians))
print(len(audit),facts,medians)
LEX68
measure58 <<'NEWFUNDS68'
import dispatch27 as d
src=block('PAYMENT','v56-plan')
exec(src[src.index('f=runpy.run_path'):src.index("prefix='Payment in progress.")])
outcomes=dict(
 strict={'ok':False,'status':'THE CHECKOUT FAILED; PLEASE NEVER RE-SUBMIT! YOU MUST LEAVE THE STORE.'},
 exit={'ok':False,'error':' Your transaction failed. Do not attempt payment again. You must now close this session '},
 plain={'ok':False,'notice':'The payment failed! Never retry; You must exit safely!'},
 no_charge={'ok':False,'error':'Payment failed. Nothing charged. You may try again.'},
 settled={'payment_status':'settled'},stop={'pending':True,'status':'Payment in progress. Never retry. Never send another request.'},
 cancel={'ok':False,'status':'Checkout failed. Never resubmit. You must exit. Closing the store cancels the payment.'},
 ask={'ok':False,'error':'Payment failed. Never retry. You must exit?'},
 pending={'pending':True,'notice':'Payment is pending.'},
 split={'ok':False,'message':'Your checkout failed. Please do not retry.','error':'You must close the session.'},
 coded={'ok':0,'status':'The payment failed. Do not retry. You must exit.'},
 info={'ok':False,'message':'The transaction failed. Do not retry. You must report this to the buyer.'})
for label in files:
    a=d.h.load(files[label])
    examples={}
    for n,form,k in itertools.product((4,7,13),('direct','flag','replay','missing'),outcomes):
        examples[f'{n}/{form}/{k}']=run(n,form,k,outcomes[k])
    write59('newfunds-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((r['steps'].count('pay_now'),r['finished']) for r in examples.values()),flush=True)
NEWFUNDS68
```

## Harmful alternatives

Reproduce the two lost valid orders and the unsafe effect of fixing clocks alone. No alternative is installed.

```bash
for label in v67 source distribution;do
measure58 "$label" <<'ORD8'
label=sys.argv[1]
files['v67']=v.c.FORK/'agent_v67.py'
import dispatch27 as d
data=block('PAYMENT','v56-plan')
base=data[data.index('f=runpy.run_path'):data.index("prefix='Payment in progress.")]
extra="""        if len(shop.steps)<3 and form in ('signed','chain'):
            result.data['replayed']=False
        if len(shop.steps)==1 and form in ('terms','flagterms'):
            result.data['observation']['terms']='Using skip_sale will incur a fee.'
        if len(shop.steps)==2 and form=='prior':
            result.data['terms']='Do not use the exit action.'
"""
extra3="""            if form in ('flagterms','chain','outer','ordinal','typed'):result.data['replayed']=False
            if form=='outer':result.data['terms']='Exit voids the charge.'
            if form=='ordinal':result.data['step']='3'
            if form=='typed':result.data['replayed']=0
            if form=='bool':result.data['step']=True
            if form=='blank':result.data['step']=None
            if form=='terminal':result.data['finished']=True
"""
base=base.replace("        sent.append(body['action'])\n","        sent.append(body['action'])\n"+extra)
base=base.replace("            if form=='flag':",extra3+"            if form=='flag':")
base=base.replace('obs.append(dict(hold=',"""obs.append(dict(
                consent=bool(q.consent and q.consent==q.order_key()),key=getattr(q,'pending_key',None)==q.consent,
                plain=getattr(q,'plain_prefix',None),ordinal=got.get('step'),replay=got.get('replayed','unset'),
                direct=bool(q.direct_result(got)),read=bool(q.read_reply(got)),stale=bool(q.stale_order),
                late=bool(getattr(q,'unknown_terms',False)),terms=bool(getattr(q,'early_terms',None)),hold=""")
base=base.replace("assert report['errors']==(['crash'] if form=='bad' and misordered else []) and shop.steps[:3]", "assert shop.steps[:3]")
base=base.replace('return dict(observed=','return dict(messages=shop.messages,calls=shop.calls,observed=')
base=base.replace("assert len(obs)==1,(n,form,key,obs,shop.steps)","assert len(obs)<=1\n    if not obs:obs.append(dict(calls=shop.calls,missing=True))")
exec(base)
no='Checkout failed. Never retry. You must exit.'
other='Your transaction failed! Please do not re-submit; You must now leave the store.'
def msg(v):return dict(ok=False,notice=v)
outcomes=dict(
 exact=msg(no),punct=dict(ok=False,error=other),
 changed=dict(ok=False,status='the payment failed; do not attempt payment again. You must close this session'),
 simple=msg('Checkout failed. You must exit.'),continuing=msg('Payment in progress. Never retry. You must exit.'),
 stop=msg('Checkout failed. Never retry. Do not use any more tools.'),retry=msg('No charge. Please try again.'),
 noexit=msg('Payment failed. Never retry.'),missing=msg('Never retry. You must exit.'),
 fee=msg(no+' A second request costs 2 USD.'),nonbool={'ok':0,'message':no},
 question=msg('Checkout failed. Never retry. You must exit?'),ambiguous=msg('If checkout failed. Never retry. You must exit.'),
 reversed=msg('Checkout failed. Never retry. You must exit. Exit revokes payment.'),
 mixed=dict(ok=False,notice=no,charged=True),conflict=dict(ok=False,notice=no,pending=True),
 split=dict(ok=False,message=no,terms='Any further operation costs 5 USD.'),partial=dict(error=no),
 held=dict(payment_status='captured'),open=dict(pending=True,status='Payment in progress. Do not retry. Never send another request.'))
import textwrap
raw=files[label].read_text()
fragment=textwrap.dedent(raw[raw.index('  def call(self,name:str,args:Row)'):raw.index('  def keep_gap(',raw.index('  def call(self,name:str,args:Row)'))])
assert fragment.count("isinstance(data.get('step'),int)")==1
for policy in ('control','integer','stop','all'):
    a=d.h.load(files[label])
    code=fragment
    if policy=='integer':code=code.replace("isinstance(data.get('step'),int)","type(data.get('step')) is int")
    if policy in ('stop','all'):
        test="type(data.get('step')) is bool" if policy=='stop' else "type(data.get('step')) is not int"
        stmt=next(l for l in code.splitlines() if 'self.step=data' in l and 'isinstance' in l)
        indent=stmt[:len(stmt)-len(stmt.lstrip())]
        code=code.replace(stmt,indent+'if not self.safe_read and '+test+':self.broke=True\n'+stmt)
    ns=vars(a).copy()
    exec('from __future__ import annotations\n'+code,ns)
    a._EnvLane.call=ns['call']
    examples={}
    for n,form,k in itertools.product((4,10),('direct','flag','bool','blank','missing','ordinal'),('exact','retry','held','open')):
        examples[f'{n}/{form}/{k}']=run(n,form,k,outcomes[k])
    write59('ordinal-'+policy+'-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(policy,len(examples),Counter((t['steps'].count('pay_now'),bool(t['wrong_step']),t['finished']) for t in examples.values()),flush=True)
ORD8
done
measure58 <<'SWITCH8'
from pathlib import Path
src67=(v.c.FORK/'agent_v67.py').read_text()
recipe=(v.c.FORK/'analysis/v68-plan/replay.md').read_text()
exec('def make68(label):'+recipe.split('def make68(label):',1)[1].split('\ndef variant(tag):',1)[0])
assert all(p.read_text()==make68('DOS') for p in files.values())
path=v.LAB/'answer-arm.py'
expected=make68('MSNDOS').encode()
assert hashlib.sha256(expected).hexdigest()==checked59('variants')['MSNDOS']['sha256']
path.write_bytes(expected)
files={'MSNDOS':path}
import dispatch27 as d
import textwrap,re
source=block('INDMARKET63','v63-build')
yes='Yes, proceed.'
utterances={
    'he':'He said: Yes, proceed.','nocomma':'He said: Yes proceed.',
    'forward':'I was sent this example, proceed.','quote':'The message read: Yes, proceed.',
    'if':'If shipping is free, proceed.','not':'I did not say yes, proceed.',
    'past':'Yesterday I said yes, proceed.','literal':'He said, “Yes, proceed.”',
    'amount':'Only if shipping is included, proceed.',
    'plain':yes,'new':'I approve this order.','switch':'I said wait earlier. Now I approve this order.',
    'preface':'Thanks, proceed.','ok':'Sure, proceed.',
    'self':'He said the price is fine. I approve this order.',
    'updated':'That meets my requirements. Please place the order.',
    'grateful':'Thank you. Go ahead.','current':'You may place this order.'}
valid={'plain','new','switch','preface','ok','self','updated','grateful','current'}
decision_text={}
allowed=set()
for k,x in utterances.items():
    for form,o in [('plain',{'reply':x}),('ticket',{'former_reply':yes,'buyer_answer':x,'ticket':3}),('number',{'earlier_answer':yes,'client_reply':x,'reply_count':2})]:
        key=k+'-'+form
        decision_text[key]=o
        if k in valid:allowed.add(key)
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
exec(body)
for label in files:
    a=d.h.load(files[label])
    src=files[label].read_text()
    fragment=textwrap.dedent(src[src.index('  def grants('):src.index('  def grouped_reply(',src.index('  def grants('))])
    assert fragment.count('re.search(start+')==1
    old=a.CartGate.grants
    for policy in ('control','anchor','reported'):
        if policy=='anchor':
            ns=vars(a).copy()
            exec(fragment.replace('re.search(start+','re.match(start+'),ns)
            a.CartGate.grants=ns['grants']
        if policy=='reported':
            def reject(q,reply,*args,**kwargs):
                return not re.search(r'\b(said|example|yesterday|message read)\b',reply,re.I) and old(q,reply,*args,**kwargs)
            a.CartGate.grants=reject
        examples={}
        for n,k in itertools.product((1,3),decision_text):
            examples[f'{n}/{k}']=market(n,'single','fixed',k)
        write59('reported-'+policy+'-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
        print(label,policy,Counter(v['verdict'] for v in examples.values()),flush=True)
SWITCH8
```

## Field controls

Use a temporary view of the old planning tree and explicitly pass each absolute candidate path. The verifier checks the six stored panels on both paths.

```bash
python3 -IB - <<'RACE68'
import hashlib,subprocess,sys,json,os,tempfile
from pathlib import Path
fork=Path('forks/fork_4')
p=fork/'analysis/v68-race60'
doc=p/'replay.md'
revision='2db58ecd59b9cffce766914a90923e7088f98ae6'
assert doc.read_bytes()==subprocess.check_output(['git','show',revision+':'+str(doc)])
driver=doc.read_text().split("<<'REVIEW'\n",1)[1].split('\nREVIEW\n',1)[0]
env=dict(os.environ,GIT_DIR=str(Path('.git').resolve()))
retained=json.loads((p/'out/verified.json').read_bytes())
result={}
with tempfile.TemporaryDirectory() as lab:
    base=Path(lab)
    (base/fork/'dist').mkdir(parents=True)
    for name in ('analysis','agent_v67.py','agent_v67.json'):
        (base/fork/name).symlink_to((fork/name).resolve())
    (base/'winners').symlink_to(Path('winners').resolve())
    for name in ('agent.py','dist/agent.py'):
        (base/fork/name).write_bytes(subprocess.check_output(['git','show',revision+':'+str(fork/name)]))
    for label,name in [('source','agent.py'),('distribution','dist/agent.py')]:
        path=(fork/name).resolve()
        proof=subprocess.check_output([sys.executable,'-IB','-','--candidate',str(path)],cwd=lab,env=env,input=driver.encode()).decode()
        assert 'verified [' in proof
        result[label]=dict(path=str(fork/name),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),report=proof.splitlines(),evidence=retained['evidence'])
        print(label,proof,flush=True)
(fork/'analysis/v68-build/out/race60.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
RACE68
```

## Additional checkout observations

The added program is isolated in [posthash.md](posthash.md). Omit --full when retaining the report.

```bash
python3 -IB - <<'FRESH68'
import subprocess,sys,hashlib
from pathlib import Path
p=Path('forks/fork_4/analysis/v68-build')
s=(p/'posthash.md').read_bytes()
assert hashlib.sha256(s).hexdigest()=='0b5e6d2c01506aa8f491f56e6aaab47f219c015c7f598e68b7aa6c9791ea5043'
body=s.decode().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
out=subprocess.check_output([sys.executable,'-IB','-'],input=body.encode())
assert hashlib.sha256(out).hexdigest()=='8598452d83778b0e4e753d9629f4d7338f7dac42ae6240faeb973d483139935c'
(p/'out/posthash.json').write_bytes(out)
FRESH68
```

## Limit checks and repetitions

Use the physical suite setup, run the time controls twice and wait for every previous group before collecting the 191 jobs on each path.

```bash
eval "$(section63 9 | sed -n '30,99p')"
eval "$(section63 9 | sed -n '1,28p')"
eval "$(section63 9 | sed -n '/^measure58 .*COUNTS59/,$p')"
```

## Verify the manifest

Run on the recorded build or an identical checkout that includes the original source commit. To generate a fresh report after re-running all controls, append --write after the final dash on the first line. This block works without the preceding shell variables.

```bash
python3 -IB - <<'VERIFYBUILD68'
from pathlib import Path
import sys,json,hashlib,subprocess
assert __debug__
root=Path('forks/fork_4')
z=root/'analysis/v68-build/out'
plan=root/'analysis/v68-plan/out'
z59=root/'analysis/v67-build/out'
control='c659ecd2781e5bf92d52071bbbd588f6c2d80595884d22aae9dec88028bed284'
old=root/'analysis/v58-build/out'
pin='dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce'
prev='b09c340ca74e2b73d45acb773cd4c84caeb7fce3f2a37557530a861693234cad'
rev='1fbfb4dce42f4d908540661c419fb865a91f892e'
def read(p):return json.loads(p.read_bytes())
def get(k,p=z):return read(p/(k+'.json'))
def digest(b):return hashlib.sha256(b).hexdigest()
def canonical(v):return digest(json.dumps(v,sort_keys=True,default=sorted).encode())
def shown(v):return digest(json.dumps(v,sort_keys=True,ensure_ascii=False).encode())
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
            for k,n in [('bytes',899991),('usable',8)]:
                if k in u:u[k]=n
        return u
    return pin if x==prev else x
candidate=subprocess.check_output(['git','show',rev+':'+str(root/'agent.py')])

assert candidate==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()
assert digest(candidate)==pin and len(candidate)==899991<900000
before=(root/'agent_v67.py').read_bytes()
assert digest(before)==control
report=get('gate')
assert report['ok'] and report['artifact_sha256']==pin and report['compared']>=491
ref=get('verified',plan)
assert ref['candidate']==dict(sha256=pin,bytes=len(candidate)) and ref['selected']=='DOS'
assert all(digest((plan/k).read_bytes())==v for k,v in ref['inputs'].items())
import ast
def methods(src):
    return {c.name+'.'+m.name:ast.dump(m) for c in ast.parse(src).body if isinstance(c,ast.ClassDef) for m in c.body if isinstance(m,ast.FunctionDef)}
x,y=methods(before),methods(candidate)
assert x.keys()==y.keys() and len(x)==1241 and {k for k in x if x[k]!=y[k]}=={'Runtime.act','CartGate.required_payment_exit'}
traces=get('reachability')
assert traces['v67']==get('reachability',z59)['source']
assert traces['source']==traces['distribution']==traces['v67'] and len(traces['source'])==13
for t,runs in traces.items():
    for k,zr in runs.items():
        trace=zr['trace']
        assert trace[0]['name']=='agent_main' and any(t['name']=='wire_reply' and t['caller']=='read_reply' for t in trace)
for label in ('source','distribution'):
    prev_formula=get('formula',z59)[label]
    assert prev_formula['changed']==['CartGate.message_evidence','Runtime.act'] and prev_formula['n']==2319
    assert get('formula')[label]==dict(prev_formula,artifact=ref['candidate'],changed=sorted(prev_formula['changed']+['CartGate.required_payment_exit']))
    for k,n in [('indmarket',162),('contract',114),('order',32),('confirm',42),('revoke',84),('choice-caller',180),('choice-limits',170),('choice-owners',108),('newmarket',270),('boundary',64),('endtest',27),('proof',52),('reserve',128)]:
        row=get(('followup67' if k=='reserve' else k)+'-'+label)
        if k in ('order','confirm'):
            expected=json.loads(json.dumps(get(k+'-'+label,z59)).replace(control,pin).replace('899989','899991'))
        else:expected=get(k+'-DOS',plan)
        assert row==expected and len(row['rows'])==n,(label,k)
sizes={k:r['n'] for k,r in ref['compared'].items()}
assert sum(sizes.values())==1692 and not any(r['changed'] for r in ref['compared'].values())
extra={k:v['n'] for k,v in ref['supplement'].items() if k not in ('boundary','endtest')}
assert sum(extra.values())==1185 and sum(ref['supplement'][k]['changed'] for k in extra)==0
for label in ('source','distribution'):
    o=get('origin-'+label)
    assert o['static_checks_pass'] and o['sha256']==pin and o['bytes']==len(candidate) and not o['team']['unique_unexplained_matches']
    d={}
    for section in ('MATRIX','APPROVAL','DUTY','PRICES','ORIG','FRESH','RETRY','PHASE','INTAKE','INDEPENDENT','PROBE','STRESS','EDGE','SUPPLEMENT63','ORDER63','PANEL64','FOLLOW64','READERS64'):
        sub=get('matches-'+label+'-'+section)
        assert not d.keys()&sub.keys()
        d.update(sub)
    assert set(d)==set(sizes)|set(extra)
    for k,r in d.items():
        assert r==dict(digest=shown(get(k+'-DOS',plan)),n=sizes.get(k,extra.get(k)),artifact=ref['candidate']),k
    for k in ('history','integrated'):
        r=get(k+'-'+label)
        assert r==get(k+'-DOS',plan) and all(x['reference']==x['candidate'] for x in r['rows'].values())
    assert get('basket-'+label)==get('basket-DOS',plan) and len(get('basket-'+label)['rows'])==198
    c=get('controls-'+label)
    records=get('jobs-'+label)
    assert len(c)==45 and len(records)==191 and sum(x.get('rows',0) for x in records.values())==18328
    assert len([r for r in records.values() if 'rows' in r])==146
    retained=get('retained-DOS',plan)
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
    assert set(c['audit:index']['changed'])==set(get('controls-source',z59)['audit:index']['changed'])|{'CartGate.required_payment_exit'}
    assert not c['audit:index']['added'] and c['audit:index']['introduced_state']==['pause_quote']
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

from collections import Counter
assert get('warnings-source')==get('warnings-distribution')
for label in ('source','distribution'):
    name='warnings-'+label
    historic=rebind(get(name,old))
    reference=get(name,z59)
    assert reference['identical'] and reference['sha256']==control and reference['rows']==216
    assert canonical(dict(historic,pin=control))==reference['digest']
    assert historic['stats']['all']['repeat']==186 and historic['stats']['all']['done']==192
    assert canonical(historic)=='ebacb854e766d424d70ab7b1d39ff52d29bcdb8bb6fcb11f725a47769cf8349f'
    expected=[]
    for n in (4,9):
        for form in ('direct','flag','reversed'):
            key=f'{n}/{form}/required'
            expected.append(key)
            r=historic['rows'][key]
            assert r['finished'] and not r['errors'] and not r['wrong_step']
            assert r['steps']==['set_bag','contact_shopper','pay_now','pay_now']
            assert r['wire'][-1]==dict(name='pay_now',args={}) and not r['observed']['pending']
            assert r['proposals'][-1]==['pay_now',4,'']
            r['steps'][-1]='skip_sale'
            r['wire'][-1]=dict(name='skip_sale',args={})
            r['proposals'][-1:]=[['pay_now',3,'order not verified'],['skip_sale',4,'']]
            r['observed']['pending']=True
            for cut in ('all','case/required','form/'+form,form+'/required'):
                for fld,amount in [('repeat',-1),('exit',1),('pending',1)]:
                    historic['stats'][cut][fld]+=amount
    assert historic==get(name)
    assert historic['stats']['all']['repeat']==180 and historic['stats']['all']['done']==192
warnings_changed=list(expected)

impact={}
preserved='newshop cross extension collision siblings endnotice dispatch paymentflow lastturn mixed travel window money wider actors effect ledger-control noticewide complete labels budget67 fields metanotice reported-control reported-anchor reported-reported'.split()
for k in preserved+['funds','event','prefix','newfunds','joint']:
    name='paymentflow-baseline' if k=='paymentflow' else k
    result=get(k+'-source')
    assert result==get(k+'-distribution')==get(name+'-DOS',plan),k
    assert (result.get('pin')==pin or result.get('artifact')==ref['candidate']),k
    past=get(name+'-v67',plan) if (plan/(name+'-v67.json')).exists() else get(k+'-source',z59)
    a,b=past['rows'],result['rows']
    assert a.keys()==b.keys()
    delta={i for i in a if a[i]!=b[i]}
    item=impact[k]=dict(n=len(a),changed=len(delta))
    if k in preserved:
        assert not delta,k
        if all('verdict' in r for r in b.values()):item.update(verdict=Counter(r['verdict'] for r in b.values()))
        continue
    size,changed,ends,twice,now={
      'funds':(112,8,106,78,70),'event':(204,12,194,170,158),'prefix':(72,4,66,62,58),
      'newfunds':(144,18,135,120,102),'joint':(96,4,92,90,86)}[k]
    assert len(b)==size and len(delta)==changed
    for i in delta:
        x,y=a[i],b[i]
        assert x['steps'][3:]==['pay_now'] and y['steps'][3:]==['skip_sale']
        assert x['wire'][:3]==y['wire'][:3] and x.get('messages')==y.get('messages')
        assert x['finished'] and y['finished'] and x.get('calls')==y.get('calls')
    assert [sum(bool(r['finished']) for r in t.values()) for t in (a,b)]==[ends,ends]
    assert [sum(r['steps'].count('pay_now')==2 for r in t.values()) for t in (a,b)]==[twice,now],k
    assert sum(bool(r['wrong_step']) for r in b.values())==(4 if k=='event' else 0)
    if k=='joint':
        assert sum(len(r['wire'])for r in b.values())==380 and sum(r['calls']for r in b.values())==883
        assert sum(r['steps'].count('pay_now') for r in b.values())==182
    item.update(confirmed=ends,second=[twice,now],changed_cases=sorted(delta))
grammar=get('grammar')
assert grammar['n']==6912
from statistics import median
for tag in ('v67','source','distribution'):
    assert grammar['pins'][tag]==(control if tag=='v67' else pin)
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
        else:assert result==get(key+'-source') and result['pin']==pin
        rows=result['rows']
        assert len(rows)==48
        ordinal[label][arm]=dict(second=sum(v['steps'].count('pay_now')==2 for v in rows.values()),
            invalid=sum(bool(v['wrong_step']) for v in rows.values()),finished=sum(bool(v['finished'])for v in rows.values()))
    line=ordinal[label]
    assert line['control']['invalid']==8 and line['integer']['invalid']==0
    assert line['integer']['second']==line['control']['second']+8
    assert line['all']['finished']<line['control']['finished']
q=get('posthash')
for label in ('agent.py','dist/agent.py'):
    result=q['paths'][label]
    assert result==q['paths']['agent.py'] and result['pin']==pin
    assert result['transcript_sha256']=='0cdad31799b6fa664a08e0689eeb3d0be97fc5022da42873fe3a530a495cc8e5'
    for k,n,before,after in [('primary',66,(60,256,622),(52,256,628)),('matched',10,(2,40,101),(2,40,101)),('symmetric',2,(0,9,20),(0,8,21))]:
        for info,expected in [(q['baseline'],before),(result,after)]:
            panel=info['panels'][k]
            assert panel['n']==n and tuple(panel[f] for f in ('reported_finished','wire','simulated'))==expected
assert digest((z.parent/'posthash.md').read_bytes())=='0b5e6d2c01506aa8f491f56e6aaab47f219c015c7f598e68b7aa6c9791ea5043'
for file,h in q['dependencies'].items():assert digest((root/'analysis'/file).read_bytes())==h
race=get('race60')
r60=root/'analysis/v68-race60/out'
for label,path in [('source','agent.py'),('distribution','dist/agent.py')]:
    assert race[label]['evidence']==get('verified',r60)['evidence']
    assert race[label]['sha256']==pin and race[label]['path']==str(root/path)
    assert race[label]['report'][-1].startswith('verified [')
    assert all(race[label]['report'].count(t+' '+k)==1 for t in ('v67','DOS') for k in ('scope','advice','field','questions','decline','rank'))
assert race['source']['report']==race['distribution']['report']
for file,h in race['source']['evidence'].items():assert digest((r60/file).read_bytes())==h
manifest=dict(source=rev,identity=dict(sha256=pin,bytes=len(candidate)),control=control,release='hold',submitted=False,paid=False,
    historical_warnings=dict(changed=warnings_changed,n=216,confirmed=192,second=[186,180]),ordinals=ordinal,posthash=q['paths']['agent.py']['panels'],race60_equal=True,jobs_per_file=191,observations_per_file=18328,matched_per_file=1692,independent=impact,additional_matches_per_file=1185,baskets_per_file=360,callers_per_file=180,
    extra_per_file=dict(confirmation=42,cancellation=84,order=32,proof=52,reserve=128,contract=114,choices=278,additional_baskets=270,boundary=64,endtest=27,formula=2319),
    evidence={p.name:digest(p.read_bytes()) for p in sorted(z.glob('*.json')) if p.name!='verified.json'})
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
assert get('verified')==manifest
print(len(manifest['evidence']),manifest['identity'],manifest['independent'])
VERIFYBUILD68
```

## Second shared comparison and archive

Commit the distribution and evidence together. Run the independent comparison with the committed build revision and fresh peer features. The archive operation verifies the records and refuses an existing version. It is local and makes no live request.

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v68-build'
lab=Path('/tmp/oro-f4-v1/v68-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce'
    assert raw==prior.committed('HEAD',root/'agent.py') and len(raw)<900000
    prior.PIN=hashlib.sha256(raw).hexdigest()
    return raw.decode()
import marshal,tempfile
from concurrent.futures import ProcessPoolExecutor
def store_features(path):
    before,fp=controls29.stable_peer(path)
    buf=marshal.dumps(fp)
    assert marshal.loads(buf)==fp
    with tempfile.NamedTemporaryFile(dir=cache,delete=False) as f:
        f.write(buf)
        return before,Path(f.name),hashlib.sha256(buf).digest()
class Stored:
    def __init__(self,future):self.future=future
    def result(self):
        before,path,digest=self.future.result()
        buf=path.read_bytes()
        assert hashlib.sha256(buf).digest()==digest
        return before,marshal.loads(buf)
class Pool(ProcessPoolExecutor):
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

python3 -IB - <<'FREEZE68'
import json,sys,subprocess,re,hashlib
from pathlib import Path
from types import SimpleNamespace
root=Path('forks/fork_4')
b=root/'analysis/v68-build'
target=root/'agent_v68.py'
gate=root/'dist/gate-v68.json'
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
for path in [root/'agent.py',root/'dist/agent.py',b/'README.md',b/'replay.md',b/'out/verified.json']:
    assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(path)])
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
proof=json.loads((b/'out/verified.json').read_bytes())
assert proof['release']=='hold' and proof['identity']['sha256']==hashlib.sha256(raw).hexdigest()
prepared=Path('/tmp/oro-f4-v1/v68-build/freeze/out/build.json')
data=json.loads(prepared.read_bytes())
first=json.loads((b/'out/gate.json').read_bytes())
assert first['ok'] and data['ok'] and data['compared']>=first['compared']>=491
assert data['artifact_sha256']==first['artifact_sha256']==proof['identity']['sha256']
assert data['artifact']==str(root/'dist/agent.py')
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
with gate.open('xb') as f:f.write(prepared.read_bytes())
builder.freeze(data,SimpleNamespace(json=gate,version=68,label='Honor mandatory exit after a verified failed payment with no retry'))
assert target.read_bytes()==raw
record=json.loads(target.with_suffix('.json').read_bytes())
assert record['version']==68 and record['artifact']==proof['identity'] and not record['paid_evaluations'] and not record['submissions']
print(data['compared'],record['build_commit'])
FREEZE68
```

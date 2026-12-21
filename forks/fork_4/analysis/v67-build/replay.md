# Reproduce fork_4 v67

Use the private ORO repository root, Bash and the existing [offline store setup](../v59-plan/replay.md#prepare-the-archived-review-and-rerun-three-engines). Start from planning commit `b50d3ef861a23cb96eeb3330a4309247cea18fd6` with fresh scratch directories. Use one shell in order. Regeneration writes the working and distribution files and creates a new archive. The last two sections distinguish checking existing evidence from creating a version. No inference provider is contacted.

## Install RKY

Use a disposable checkout of the planning commit. Verify every plan input and compile R, K, RK, RKL, RKZ and RKY in order. Commit agent.py alone before continuing. For a fresh reconstruction use the resulting source commit for rev below.

```bash
F=forks/fork_4
L=$F/analysis
B=$L/v63-build
D=$L/v67-build
A=$F/agent.py
Q=/tmp/oro-f4-v1
set -euo pipefail
mkdir -p "$D/out" "$Q/v67-build"
python3 -IB - <<'INSTALL67'
from pathlib import Path
import subprocess,hashlib
f=Path('forks/fork_4')
p=f/'analysis/v67-plan/replay.md'
planrev='b50d3ef861a23cb96eeb3330a4309247cea18fd6'
docs=p.read_bytes()
assert docs==subprocess.check_output(['git','show',planrev+':'+str(p)])
code=docs.decode().split("<<'VERIFY67'\n",1)[1].split('\nVERIFY67\n',1)[0]
exec(code)
for stage in ('R','K','RK','RKL','RKZ','RKY'):
    payload=make67(stage).encode()
    compile(payload,'agent.py','exec')
    assert arms[stage]==dict(bytes=len(payload),sha256=sha(payload))
assert len(payload)==899989<900000 and hashlib.sha256(payload).hexdigest()==choice['sha256']
assert read('origin-RKY')['static_checks_pass'] and read('scan-RKY')['ok']
assert not (root/'agent_v67.py').exists() and (root/'agent.py').read_bytes()==(root/'agent_v66.py').read_bytes()
(root/'agent.py').write_bytes(payload)
INSTALL67
```

## Build both physical paths

Confirm the distribution preimage. Check each local inventory, then run the shared builder from the committed source. The regression jobs may overlap the peer comparison after both inventory reports exist.

```bash
set -euo pipefail
test "$(sha256sum "$A" | cut -d' ' -f1)" = c659ecd2781e5bf92d52071bbbd588f6c2d80595884d22aae9dec88028bed284
cmp "$F/dist/agent.py" "$F/agent_v66.py"
cp "$A" "$F/dist/agent.py"
for label in source distribution; do
    path=$F/agent.py
    if [ "$label" = distribution ]; then path=$F/dist/agent.py; fi
    test "$(wc -c < "$path")" = 899989
    python3 -IB "$L/v1-build/originality.py" "$path" --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$D/out/origin-$label.json"
done
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v67-build'
lab=Path('/tmp/oro-f4-v1/v67-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='c659ecd2781e5bf92d52071bbbd588f6c2d80595884d22aae9dec88028bed284'
    assert raw==prior.committed('HEAD',root/'agent.py') and len(raw)<900000
    prior.PIN=hashlib.sha256(raw).hexdigest()
    return raw.decode()
with patch.multiple(prior,HERE=stage,actual=actual,fingerprint=controls29.stable_peer):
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

## Load retained controls

Pin the archived driver. These commands do not change the expected permission, rank, product, receipt or cost decisions.

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
Z=$L/v59-build
X=$L/v67-build
Y=$L/v67-plan
E=/tmp/oro-f4-v1/v67-build
W=/tmp/oro-f4-v1/v59-build
Q=/tmp/oro-f4-v1/v59-plan
U=/tmp/oro-f4-v1/v67-plan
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
part=part.replace("v59-build","v67-build").replace("898817","899989").replace("'usable',1182","'usable',10").replace('d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336','c659ecd2781e5bf92d52071bbbd588f6c2d80595884d22aae9dec88028bed284')
if n==2:
    part=part.replace("assert not found['introduced_state'] and not found['added']", """assert found['introduced_state']==['pause_quote'] and not found['added']""")
    part=part.replace("def checked59(k):return out(k,'v59-plan')","def checked59(k):return out(k.replace('-DV','-RKY'),'v67-plan')")
    part=part.replace("assert tested59('gate')['ok'] and tested59('gate')['artifact_sha256']==pin","""assert checked59('scan-RKY')['ok'] and checked59('scan-RKY')['artifact_sha256']==pin
for label60 in files:
    report60=tested59('origin-'+label60)
    assert report60['sha256']==pin and report60['static_checks_pass'] and not report60['team']['unique_unexplained_matches']""")
if n==9:
    part=part.replace("base=v.c.FORK/'agent_v58.py'","base=v.c.FORK/'agent_v66.py'").replace("pin if k!='base' else previous","pin if k!='base' else '15b156aeddc7abb28ee7fdf5350d6e5d1fb3a640f54731558d64824aac69ef39'").replace('return dict(control=previous,','return dict(control="15b156aeddc7abb28ee7fdf5350d6e5d1fb3a640f54731558d64824aac69ef39",')
print(part)
SECTION63
}
eval "$(section63 2)"
loader=${loader/"extra='view_due approved_scope"/"extra='pause_quote view_due approved_scope"}
export loader
```

## Repeat retained programs

Each program loads the physical file independently. The final two timing programs run in the resource step.

```bash
eval "$(section63 3 | sed 's/xargs -P 9/xargs -P 10/')"
```

## Load historical and current fixture libraries

Each helper verifies the fixture source from its recorded revision. All replays use local simulators.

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
eval "$(block64 build 7 | sed -e 's/b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284/c659ecd2781e5bf92d52071bbbd588f6c2d80595884d22aae9dec88028bed284/g' -e 's@v63-build/out@v67-build/out@g' -e 's/dict(sha256=pin,bytes=899974)/dict(sha256="b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284",bytes=899974)/')"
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
assert prior67('verified')['candidate']==dict(sha256=pin,bytes=899989)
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

## Recheck older stores and multi-line tasks

Compare direct and integrated histories, fee and seller evidence, 198 earlier baskets and 162 agreement cases.

```bash
eval "$(block64 build 4)"
eval "$(block64 build 5)"
eval "$(block64 build 6 | sed -e 's/in v62 source distribution/in source distribution/' -e '/^write59(.indmarket/i assert proof==checked59("indmarket-DV")')"
```

## Match the dialogue panels

Assert full normalized output before retaining digests. Both physical paths must reproduce RKY.

```bash
eval "$(block64 build 8 | sed -e 's/prior63(/prior67(/g;s/-PZ/-RKY/g' -e '/^    exec(body,dict(globals(),save=capture))/i\    if block in ("SUPPLEMENT63","ORDER63"):body=loadbuild63(block)\n    if block in ("PANEL64","FOLLOW64","READERS64"):body=read64(block)' -e 's/STRESS EDGE,PATHS;/STRESS EDGE,PATHS SUPPLEMENT63 ORDER63 PANEL64 FOLLOW64 READERS64;/' -e 's/-P 5/-P 6/')"
```

## Exercise three receipt callers

Run the confirmation, multi-field, cancellation and linked item tests against the correct physical files.

```bash
for n in 4 14 15; do
    eval "$(pinned65 plan "$n" | sed -n '/^measure58 /,/^\(CONTRACT65\|CHECKSTAMP65\|REVOKE65\)$/p' | sed "s/^for label in .*/for label in ('source','distribution'):/")"
done
eval "$(pinned65 build 7 | sed "s/for label in ('v63','source','distribution'):/for label in ('source','distribution'):/")"
```

## Reproduce the additional controls

The formula, order, proof, reserve, display, boundary and ending tests use their original fixtures. Save the 128-episode follow-up as followup67 to keep the 228-case historical reserve record separate.

```bash
for n in 3 8 10 18; do
    eval "$(pinned65 plan "$n" | sed -E "s/save\('reserve-'/save('followup67-'/;/^export -f build64part/d;s/^simulation63 .* <<'/simulation63 source distribution <<'/;s/'MT':set\(methods\)/'source':set(methods),'distribution':set(methods)/")"
done
eval "$(pinned65 build 8 | sed 's/simulation63 v63 /simulation63 /')"
```

## Trace the live methods in the offline driver

Trace the thirteen entry cases from agent_main to the active consent and dispatch methods, including an unrecognized actor, a fee condition and a numeric counter.

```bash
simulation63 v66 source distribution <<'TRACE67'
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

## Recheck the observed conflicts and notices

Use the physical source and distribution for every arm. Resolve the file directly to avoid evaluating a fallback reference to an experimental arm.

```bash
eval "$(pinned66 build 10|sed "s/('v64','source','distribution')/('source','distribution')/")"
for n in 9 10 14 19 21;do
    eval "$(pinned66 plan "$n" | sed -n '/^measure58 /,/^[A-Z]*6[56]$/p' | sed "s/files.get(label,files\['BH'\])/files[label]/;s/^for label in .*/for label in ('source','distribution'):/")"
done
```

## Replay permissions, payment and tight budgets

Compare complete conversations, the proposed second action at dispatch and the scripted payment store. Keep actual sends separate from proposals.

```bash
eval "$(pinned66 build 12 | sed -e 's/simulation63 v64 /simulation63 /' -e "s/('v64','source','distribution')/('source','distribution')/g")"
eval "$(pinned66 plan 11 | sed -n '/^simulation63 /,/^MIX66$/p'|sed 's/simulation63 v65 BH /simulation63 source distribution /')"
```

## Test different products, payment notices and contacts

Run the earlier travel, payment and call limits, then the wider observation and contact controls. The final three fixtures use new product and customer combinations, changed basket facts, short budgets and payment outcomes reserved for the fixed source hash.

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
for label in ('v66','source','distribution'):
    a=d.h.load(v.c.FORK/'agent_v66.py' if label=='v66' else files[label])
    examples={}
    for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('fixed','swap'),decision_text):
        result=market(n,mode,rev,dec)
        examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('labels-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],r['verdict']) for k,r in examples.items() if r['orders']),flush=True)
LABELS67
simulation63 v66 source distribution <<'BUDGET67'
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
for label in ('v66','source','distribution'):
    a=d.h.load(v.c.FORK/'agent_v66.py' if label=='v66' else files[label])
    examples={}
    for n,form,k in itertools.product((4,11),('direct','flag','replay','missing'),outcomes):
        examples[f'{n}/{form}/{k}']=run(n,form,k,outcomes[k])
    write59('funds-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],v['steps'].count('pay_now'),v['finished']) for k,v in examples.items()),flush=True)
FUNDS67
```

## Repeat and check resources

Finish the full job list and older stores before final collection. The first section measures CPU and wall time. The second runs repeat controls and the last checks the retained records.

```bash
eval "$(section63 9 | sed -n '30,99p')"
eval "$(section63 9 | sed -n '1,28p')"
eval "$(section63 9 | sed -n '/^measure58 .*COUNTS59/,$p')"
```

## Verify evidence

On the frozen checkout run this block by itself. To generate a fresh manifest in a reproduction, place --write after the standalone dash once all observations have been inspected.

```bash
python3 -IB - <<'VERIFYBUILD67'
from pathlib import Path
import sys,json,hashlib,subprocess
assert __debug__
root=Path('forks/fork_4')
z=root/'analysis/v67-build/out'
plan=root/'analysis/v67-plan/out'
z59=root/'analysis/v66-build/out'
control='15b156aeddc7abb28ee7fdf5350d6e5d1fb3a640f54731558d64824aac69ef39'
old=root/'analysis/v58-build/out'
pin='c659ecd2781e5bf92d52071bbbd588f6c2d80595884d22aae9dec88028bed284'
prev='b09c340ca74e2b73d45acb773cd4c84caeb7fce3f2a37557530a861693234cad'
rev='a5496319c78ca5b648f0e1beb0e82f2e0944d486'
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
            for k,n in [('bytes',899989),('usable',10)]:
                if k in u:u[k]=n
        return u
    return pin if x==prev else x
candidate=subprocess.check_output(['git','show',rev+':'+str(root/'agent.py')])

assert candidate==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()
assert digest(candidate)==pin and len(candidate)==899989<900000
before=(root/'agent_v66.py').read_bytes()
assert digest(before)==control
report=get('gate')
assert report['ok'] and report['artifact_sha256']==pin and report['compared']>=491
ref=get('verified',plan)
assert ref['candidate']==dict(sha256=pin,bytes=len(candidate)) and ref['selected']=='RKY'
assert all(digest((plan/k).read_bytes())==v for k,v in ref['inputs'].items())
import ast
def methods(src):
    return {c.name+'.'+m.name:ast.dump(m) for c in ast.parse(src).body if isinstance(c,ast.ClassDef) for m in c.body if isinstance(m,ast.FunctionDef)}
x,y=methods(before),methods(candidate)
assert x.keys()==y.keys() and len(x)==1241 and {k for k in x if x[k]!=y[k]}=={'CartGate.message_evidence'}
traces=get('reachability')
assert traces['v66']==get('reachability',plan)['v66']
assert traces['source']==traces['distribution']==get('reachabilityY',plan)['RKY'] and len(traces['source'])==13
for t,runs in traces.items():
    for k,zr in runs.items():
        trace=zr['trace']
        assert trace[0]['name']=='agent_main' and any(t['name']=='wire_reply' and t['caller']=='read_reply' for t in trace)
for label in ('source','distribution'):
    assert get('formula')[label]==json.loads(json.dumps(get('formula',z59)[label]).replace(control,pin).replace('899929','899989'))
    for k,n in [('indmarket',162),('contract',114),('order',32),('confirm',42),('revoke',84),('choice-caller',180),('choice-limits',170),('choice-owners',108),('newmarket',270),('boundary',64),('endtest',27),('proof',52),('reserve',128)]:
        row=get(('followup67' if k=='reserve' else k)+'-'+label)
        if k in ('order','confirm'):
            expected=json.loads(json.dumps(get(k+'-'+label,z59)).replace(control,pin).replace('899929','899989'))
            if k=='order':
                assert expected['calls'][1]==['message_evidence',9919,24]
                expected['calls'][1][1]=9921
        else:expected=get(k+'-RKY',plan)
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
        assert r==dict(digest=shown(get(k+'-RKY',plan)),n=sizes.get(k,extra.get(k)),artifact=ref['candidate']),k
    for k in ('history','integrated'):
        r=get(k+'-'+label)
        assert r==get(k+'-RKY',plan) and all(x['reference']==x['candidate'] for x in r['rows'].values())
    assert get('basket-'+label)==get('basket-RKY',plan) and len(get('basket-'+label)['rows'])==198
    c=get('controls-'+label)
    records=get('jobs-'+label)
    assert len(c)==45 and len(records)==191 and sum(x.get('rows',0) for x in records.values())==18328
    assert len([r for r in records.values() if 'rows' in r])==146
    retained=get('retained-RKY',plan)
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
    assert set(c['audit:index']['changed'])==set(get('controls-source',z59)['audit:index']['changed'])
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
    for k in 'adverse units pressure late receipt supplied independent housed unseen receipts payment warnings limits ordinal seller reserve registry interleave independent57 bundle dual twins sequence28 fee58 supported58 roles58 market58 baskets'.split():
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
impact={}
from_plan=['newshop','cross','extension','collision','siblings','endnotice','dispatch','paymentflow','lastturn','mixed','travel','window','money','wider','actors','effect','ledger-control','noticewide','complete']
for k in from_plan+['labels','budget67','funds']:
    result=get(k+'-source')
    assert result==get(k+'-distribution'),k
    assert (result.get('pin')==pin or result.get('artifact')==ref['candidate']),k
    if k in from_plan:
        assert result==get(('paymentflow-baseline' if k=='paymentflow' else k)+'-RKY',plan),k
        past=get(k+'-v66',plan) if k in ('wider','actors','effect','ledger-control','noticewide','complete') else get(k+'-source',z59)
    else:past=get(k+'-v66')
    assert (past.get('pin')==control or past.get('artifact',{}).get('sha256')==control),k
    a,b=past['rows'],result['rows']
    assert len(a)==len(b) and a.keys()==b.keys()
    delta={i for i in a if a[i]!=b[i]}
    item=impact[k]=dict(n=len(a),changed=len(delta))
    if k in ref['market'] or k=='labels':
        item.update(before=Counter(r['verdict'] for r in a.values()),after=Counter(r['verdict'] for r in b.values()))
        for i in delta:
            x,y=a[i],b[i]
            assert x['verdict']!='correct_order' and not y['orders']
            assert y['wire']==(x['wire'][:-1] if x['orders'] else x['wire'])
            assert all(x[j]==y[j] for j in ('fields','details','lines','seen','total','messages'))
        if k=='labels':
            assert len(delta)==72 and len(a)==336 and item['before']==dict(correct_order=96,approval_missing=156,unfinished=84)
            assert item['after']==dict(correct_order=96,approval_missing=84,unfinished=156)
        else:
            exp=ref['market'][k]
            assert len(delta)==exp['changed'] and len(a)==exp['n']
            for side in ('before','after'):assert [item[side][x]for x in ('correct_order','approval_missing')]==exp[side]
    elif k in ('mixed','lastturn','window','budget67','complete'):
        item.update(attempts=[sum(len(x['orders'])for x in r.values())for r in (a,b)],delta={m:round(sum(b[i][m]-a[i][m] for i in b),6)for m in ('calls','steps','messages','cost','pass_')},raw=[sum(r['pass_']for r in book.values()) for book in (a,b)])
        assert all(r['final'] and not r['errors']and not r['overrun']for r in b.values())
        if k in ref['dialogues']:assert all(v==ref['dialogues'][k][j]for j,v in item.items())
        elif k=='budget67':
            assert len(a)==96 and len(delta)==30 and item['attempts']==[73,46] and item['raw']==[43,31]
            assert item['delta']==dict(calls=115,steps=36,messages=6,cost=.187653,pass_=-12)
            assert Counter(i.split('/')[1] for i in delta)==dict(amended=6,cancel=6,refused=6,terms=6,wait=6)
            for i in delta:
                x,y=a[i],b[i]
                assert x['orders'][0]==x['quotes'][0]['step']+1
                assert not y['orders'] or (i.endswith('/4/422') and '/cancel/' not in i and y['orders']==[23]
                and len(y['quotes'])==2 and y['quotes'][-1]['step']==22 and y['quotes'][-1]['data']['observation']=={'value':'Yes, proceed.'})
            assert sum(bool(b[i]['orders']) for i in delta)==8
        else:assert not delta
    elif k in ('paymentflow','money','ledger-control','funds'):
        assert not delta and not any(r['errors'] or r['wrong_step']for r in b.values())
        item.update(second_attempts=sum(x['steps'].count('pay_now')==2 for x in b.values()),open=sum(not r['finished']for r in b.values()))
        assert len(a)=={'paymentflow':72,'money':135,'ledger-control':104,'funds':112}[k]
        assert item['second_attempts']=={'paymentflow':63,'money':126,'ledger-control':72,'funds':78}[k] and item['open']==6
        if k=='funds':
            assert all(t['steps'][-1]=='pay_now' and t['steps'].count('pay_now')==2 for i,t in b.items() if i.split('/')[-1] in ('declined','failed','recovered'))
    elif k=='noticewide':
        item.update(sent=sum(r['contacts']==2 for r in b.values()),confirmed=sum(r['proven']for r in b.values()))
        assert all(item[j]==v for j,v in ref['notice']['RKY'].items())
    else:assert k in ('dispatch','endnotice') and not delta
manifest=dict(source=rev,identity=dict(sha256=pin,bytes=len(candidate)),control=control,release='hold',submitted=False,paid=False,
    jobs_per_file=191,observations_per_file=18328,matched_per_file=1692,independent=impact,additional_matches_per_file=1185,baskets_per_file=360,callers_per_file=180,
    extra_per_file=dict(confirmation=42,cancellation=84,order=32,proof=52,reserve=128,contract=114,choices=278,additional_baskets=270,boundary=64,endtest=27,formula=2319),
    evidence={p.name:digest(p.read_bytes()) for p in sorted(z.glob('*.json')) if p.name!='verified.json'})
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
assert get('verified')==manifest
print(len(manifest['evidence']),manifest['identity'],manifest['independent'])
VERIFYBUILD67
```

## Freeze only the verified build

Commit the distribution and evidence before creating the archive. The comparison may preload peer fingerprints using the driver's --preload option. Supply the verified commit once ready. Any changed peer is read again. Use the same files for the comparison and freeze. For the second comparison, spill each peer result to a private temporary directory. Require lossless round trip and digest checks on reading. The builder still checks each current peer and recomputes changed inputs.

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v67-build'
lab=Path('/tmp/oro-f4-v1/v67-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='c659ecd2781e5bf92d52071bbbd588f6c2d80595884d22aae9dec88028bed284'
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

python3 -IB - <<'FREEZE67'
import json,sys,subprocess,re,hashlib
from pathlib import Path
from types import SimpleNamespace
root=Path('forks/fork_4')
b=root/'analysis/v67-build'
target=root/'agent_v67.py'
gate=root/'dist/gate-v67.json'
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
for path in [root/'agent.py',root/'dist/agent.py',b/'README.md',b/'replay.md',b/'out/verified.json']:
    assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(path)])
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
proof=json.loads((b/'out/verified.json').read_bytes())
assert proof['release']=='hold' and proof['identity']['sha256']==hashlib.sha256(raw).hexdigest()
prepared=Path('/tmp/oro-f4-v1/v67-build/freeze/out/build.json')
data=json.loads(prepared.read_bytes())
first=json.loads((b/'out/gate.json').read_bytes())
assert first['ok'] and data['ok'] and data['compared']>=first['compared']>=491
assert data['artifact_sha256']==first['artifact_sha256']==proof['identity']['sha256']
assert data['artifact']==str(root/'dist/agent.py')
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
with gate.open('xb') as f:f.write(prepared.read_bytes())
builder.freeze(data,SimpleNamespace(json=gate,version=67,label='Check a single current response beside historical approval and metadata'))
assert target.read_bytes()==raw
record=json.loads(target.with_suffix('.json').read_bytes())
assert record['version']==67 and record['artifact']==proof['identity'] and not record['paid_evaluations'] and not record['submissions']
print(data['compared'],record['build_commit'])
FREEZE67
```

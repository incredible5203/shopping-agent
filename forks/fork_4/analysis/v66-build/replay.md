# Reproduce fork_4 v66

Use the private ORO repository root, Bash and the existing [offline store setup](../v59-plan/replay.md#prepare-the-archived-review-and-rerun-three-engines). Start from planning commit `b473947ae0b856c01603140c2a3aa5606c8b998f` with fresh scratch directories. Use one shell in order. Regeneration writes the working and distribution files and creates a new archive. The last two sections distinguish checking existing evidence from creating a version. No inference provider is contacted.

## Install BT

Use a disposable checkout of the planning commit. Verify every plan input and compile P, K, B, PT, KT and BT in order. Commit agent.py alone before continuing. For a fresh reconstruction use the resulting source commit for rev below.

```bash
F=forks/fork_4
L=$F/analysis
B=$L/v63-build
D=$L/v66-build
A=$F/agent.py
Q=/tmp/oro-f4-v1
set -euo pipefail
mkdir -p "$D/out" "$Q/v66-build"
python3 -IB - <<'INSTALL66'
from pathlib import Path
import subprocess,hashlib
f=Path('forks/fork_4')
p=f/'analysis/v66-plan/replay.md'
planrev='b473947ae0b856c01603140c2a3aa5606c8b998f'
docs=p.read_bytes()
assert docs==subprocess.check_output(['git','show',planrev+':'+str(p)])
code=docs.decode().split("<<'VERIFY66'\n",1)[1].split('\nVERIFY66\n',1)[0]
exec(code)
for stage in ('P','K','B','PT','KT','BT'):
    payload=make66(stage).encode()
    compile(payload,'agent.py','exec')
    assert arms[stage]==dict(bytes=len(payload),sha256=sha(payload))
assert len(payload)==899929<900000 and hashlib.sha256(payload).hexdigest()==choice['sha256']
assert read('origin-BT')['static_checks_pass'] and read('scan-BT')['ok']
assert not (root/'agent_v66.py').exists() and (root/'agent.py').read_bytes()==(root/'agent_v65.py').read_bytes()
(root/'agent.py').write_bytes(payload)
INSTALL66
```

## Build both physical paths

Confirm the distribution preimage. Check each local inventory, then run the shared builder from the committed source. The regression jobs may overlap the peer comparison after both inventory reports exist.

```bash
set -euo pipefail
test "$(sha256sum "$A" | cut -d' ' -f1)" = 15b156aeddc7abb28ee7fdf5350d6e5d1fb3a640f54731558d64824aac69ef39
cmp "$F/dist/agent.py" "$F/agent_v65.py"
cp "$A" "$F/dist/agent.py"
for label in source distribution; do
    path=$F/agent.py
    if [ "$label" = distribution ]; then path=$F/dist/agent.py; fi
    test "$(wc -c < "$path")" = 899929
    python3 -IB "$L/v1-build/originality.py" "$path" --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$D/out/origin-$label.json"
done
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v66-build'
lab=Path('/tmp/oro-f4-v1/v66-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='15b156aeddc7abb28ee7fdf5350d6e5d1fb3a640f54731558d64824aac69ef39'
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
X=$L/v66-build
Y=$L/v66-plan
E=/tmp/oro-f4-v1/v66-build
W=/tmp/oro-f4-v1/v59-build
Q=/tmp/oro-f4-v1/v59-plan
U=/tmp/oro-f4-v1/v66-plan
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
part=part.replace("v59-build","v66-build").replace("898817","899929").replace("'usable',1182","'usable',70").replace('d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336','15b156aeddc7abb28ee7fdf5350d6e5d1fb3a640f54731558d64824aac69ef39')
if n==2:
    part=part.replace("assert not found['introduced_state'] and not found['added']", """assert found['introduced_state']==['pause_quote'] and not found['added']""")
    part=part.replace("def checked59(k):return out(k,'v59-plan')","def checked59(k):return out(k.replace('-DV','-BT'),'v66-plan')")
    part=part.replace("assert tested59('gate')['ok'] and tested59('gate')['artifact_sha256']==pin","""assert checked59('scan-BT')['ok'] and checked59('scan-BT')['artifact_sha256']==pin
for label60 in files:
    report60=tested59('origin-'+label60)
    assert report60['sha256']==pin and report60['static_checks_pass'] and not report60['team']['unique_unexplained_matches']""")
if n==9:
    part=part.replace("base=v.c.FORK/'agent_v58.py'","base=v.c.FORK/'agent_v65.py'").replace("pin if k!='base' else previous","pin if k!='base' else '6d5049eb93273a03772bded68b412b2d360d844a06cc8e62ab8797d43316bf33'").replace('return dict(control=previous,','return dict(control="6d5049eb93273a03772bded68b412b2d360d844a06cc8e62ab8797d43316bf33",')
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
eval "$(block64 build 7 | sed -e 's/b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284/15b156aeddc7abb28ee7fdf5350d6e5d1fb3a640f54731558d64824aac69ef39/g' -e 's@v63-build/out@v66-build/out@g' -e 's/dict(sha256=pin,bytes=899974)/dict(sha256="b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284",bytes=899974)/')"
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
assert prior66('verified')['candidate']==dict(sha256=pin,bytes=899929)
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
```

## Recheck older stores and multi-line tasks

Compare direct and integrated histories, fee and seller evidence, 198 earlier baskets and 162 agreement cases.

```bash
eval "$(block64 build 4)"
eval "$(block64 build 5)"
eval "$(block64 build 6 | sed -e 's/in v62 source distribution/in source distribution/' -e '/^write59(.indmarket/i assert proof==checked59("indmarket-DV")')"
```

## Match the dialogue panels

Assert full normalized output before retaining digests. Both physical paths must reproduce BT.

```bash
eval "$(block64 build 8 | sed -e 's/prior63(/prior66(/g;s/-PZ/-BT/g' -e '/^    exec(body,dict(globals(),save=capture))/i\    if block in ("SUPPLEMENT63","ORDER63"):body=loadbuild63(block)\n    if block in ("PANEL64","FOLLOW64","READERS64"):body=read64(block)' -e 's/STRESS EDGE,PATHS;/STRESS EDGE,PATHS SUPPLEMENT63 ORDER63 PANEL64 FOLLOW64 READERS64;/' -e 's/-P 5/-P 6/')"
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

The formula, order, proof, reserve, display, boundary and ending tests use their original fixtures. Save the 128-episode follow-up as followup66 to keep the 228-case historical reserve record separate.

```bash
for n in 3 8 10 18; do
    eval "$(pinned65 plan "$n" | sed -E "s/save\('reserve-'/save('followup66-'/;/^export -f build64part/d;s/^simulation63 .* <<'/simulation63 source distribution <<'/;s/'MT':set\(methods\)/'source':set(methods),'distribution':set(methods)/")"
done
eval "$(pinned65 build 8 | sed 's/simulation63 v63 /simulation63 /')"
```

## Trace the live methods in the offline driver

Start at agent_main and inspect how an old approval, a current refusal, a cancellation, a single historical receipt and three-field controls reach dispatch.

```bash
simulation63 v65 source distribution <<'TRACE65'
sample=read64('COMBINATION64')
exec(sample.split('selected=sys.argv[-1]')[0])
fields.update(no={'history_answer':yes,'member_answer':'No.'}, three={'history_answer':yes,'current_reply':yea,'message':'Sent by SMS.'}, only={'precedingReply':yes},cancel={'former_response':yes,'new_response':'Please cancel the order.'},mirror={'past_answer':yes,'guest_reply':yea,'consumer_response':yes})
suffix=sample.split('md={}\n',1)[1]
suffix=suffix.replace("'pause','current'","'pause','current','cancel','mirror','three','only'").replace('denied=bool(obj.denied_key),current=',"cancelled=hasattr(obj,'cancel_at'),denied=bool(obj.denied_key),current=")
md={}
exec(suffix)
assert md['source']==md['distribution']
for t,hist in md.items():
    for form,r in hist.items():
        state=[x for x in r['trace'] if x['name']=='message_evidence' and x['step']==18][-1]
        print(t,form,state['consent'],state['cancelled'],r['row']['orders'])
TRACE65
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

These cases were reserved until the actual source hash was fixed. Use both orderings, changed quantities, eligibility, fees, translated answers and new observations. Score the original and new paths separately.

```bash
measure58 <<'TRAVEL66'
import dispatch27 as d
source=block('INDMARKET63','v63-build')
yes='Yes, proceed.'
ok='Yes, please place this order.'
decision_text={
 'fresh':{'member_reply':ok},
 'forward':{'EARLIER-response':yes,'VISITOR REPLY':ok},
 'reverse':{'buyer_answer':ok,'precedingResponse':'No.'},
 'neutral':{'history_answer':yes,'buyer_answer':ok,'message':'Delivery confirmed at 14.15'},
 'numeric':{'formerReply':yes,'guest_response':ok,'value':42},
 'old_only':{'precedingAnswer':yes},
 'wait':{'HISTORY RESPONSE':yes,'purchaser_reply':'Hold off for a day.'},
 'opposed':{'formerAnswer':yes,'consumer-reply':{'reply':[ok,{'response':'Wait.'}]}},
 'nonenglish':{'earlierReply':ok,'member_answer':'아직 주문하지 마세요.'},
 'cancel':{'preceding_reply':ok,'message':{'reply':'Never place an order.'}},
 'empty':{'history_response':ok,'new_value':{}},
 'quoted':{'former_reply':yes,'client_answer':'The shop wrote “Yes, proceed.”'},
 'unknown':{'preceding_answer':ok,'shop_operator':'Seen'},
 'ambiguous':{'earlier_reply':yes,'buyer_response':'Wait.','tracking':'q-9'},
 'id':{'history_answer':ok,'revision_id':12,'active_reply':'No.'},
 'contradict':{'formerReply':yes,'consumer_reply':ok,'active_answer':'Wait.'},
 'role':{'member_reply':ok,'current_reply':'Not now.'},
 'mixed_old':{'historical_reply':yes,'active_answer':'Stop.','revision_id':12},
 'first_no':{'preceding_reply':'No.','shopper_response':ok},
 'deep':{'earlierReply':yes,'new_response':[[[[ok]]]]},
 'same_words_new_qty':{'history_reply':yes,'new_reply':ok},
 'fee':{'former_reply':yes,'current_reply':ok},
 'store':{'earlierReply':yes,'client_answer':ok},
 'eligible':{'precedingReply':yes,'buyer_answer':ok}}
allowed={'fresh','forward','reverse','neutral','numeric','first_no'}
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
body=body.replace('Orchard couplers by the bag','Insulated lunch pouches').replace('Portable pump','Ice packs sold in pairs').replace('Mesh filters','Sealing rings').replace('Socket','Liner').replace('Outlet','Cooling class').replace('B24','R51').replace('B17','R92').replace('Orchard East','Glacier Point').replace('Upper Branch','South Quay').replace('Canal','Waterfront')
body=body.replace('        q.act(q.buy_tool,{})',"""        if decision=='same_words_new_qty':
            q.items[0].qty+=1
        if decision=='fee':q.charges+=25
        if decision in ('store','eligible'):
            row=q.rows[sorted(q.cart_lines)[-1]]
            row['facts']=dict(row['facts'],**({'Merchant':'North Gate'} if decision=='store' else {'Eligibility':'Display only'}))
        q.act(q.buy_tool,{})""")
exec(body)
for label in ('v65','source','distribution'):
    a=d.h.load(v.c.FORK/'agent_v65.py' if label=='v65' else files[label])
    examples={}
    for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('fixed','swap'),decision_text):
        result=market(n,mode,rev,dec)
        examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('travel-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],r['verdict']) for k,r in examples.items() if r['orders']),flush=True)
TRAVEL66
simulation63 v65 source distribution <<'WINDOW66'
exec(read64('PANEL64').split('for label in sys.argv')[0])
forms={
 'rapid':{'preceding_response':yes,'shopper_answer':'No.'},
 'confirmed':{'former_response':yes,'client_reply':yea},
 'later':{'history_answer':yes,'guest_response':'Cancel the purchase.'},
 'swap':{'active_response':yea,'preceding_response':'No.'},
 'qualified':{'Earlier Reply':yes,'user-response':'I need to check my balance.'},
 'novel':{'history_reply':yes,'buyer_answer':'Do not proceed.','seq':20},
 'fee':{'former_response':yes,'current_reply':yea,'value':42},
 'ref':{'earlier_response':yes,'ticket_id':'C-93'},
 'twins':{'preceding_response':yes,'message':{'response':[yes,'Please wait.']}},
 'price':{'former_response':yes,'purchaser_reply':'Yes, if the total is lower.'}}
for t in sys.argv[1:]:
    m=engine(t);book={}
    for sid,form,(count,batch,bound,after) in itertools.product(('R58-10','R58-11'),forms,((0,'ok',23,None),(3,'422',19,None),(4,'ok',22,'No.'),(4,'422',30,'Yes, proceed.'))):
        k=f'{sid}/{form}/{count}/{batch}'
        x=checkout63(m,sid,forms[form],None,batch,count,after,steps=bound)
        assert not x['overrun'] and not x['errors'] and x['steps']<=bound and x['messages']<=count
        book[k]=x
    save('window-'+t,dict(rows=book,artifact=info(t)))
    print(t,len(book),Counter((k.split('/')[1],bool(r['final']),bool(r['orders']))for k,r in book.items()),flush=True)
WINDOW66
measure58 <<'MONEY66'
import dispatch27 as d
src=block('PAYMENT','v56-plan')
exec(src[src.index('f=runpy.run_path'):src.index("prefix='Payment in progress.")])
outcomes={'processing':dict(notice='Still processing.'),'unknown':dict(result='Unconfirmed.'),'retry':dict(ok=False,notice='No charge. Please try again.'),'never':dict(pending=True,status='Payment in progress. Do not retry. Never send another request.'),'exit':dict(ok=False,notice='Do not retry. You must exit.'),'empty':{},'failed':dict(ok=False,error='Item unavailable.'),'cleared':dict(ok=True,message='Order accepted.')}
outcomes.update(abort={'ok':False,'notice':'Do not retry. You must exit.'},hold={'status':'Authorization pending. Wait for confirmation.'},duplicate={'ok':False,'message':'Do not pay again. This payment has already been processed.'},dismiss={'ok':False,'error':'You must exit.'},refund={'ok':False,'notice':'A refund is pending. Do not retry.'},timeout={'error':'Operation timed out. Please check order status.'},safe={'ok':False,'notice':'No payment was made. You may try again.'},refusal={'ok':False,'notice':'Do not retry. You must exit.','item_id':51})
del outcomes['abort']
for label in ('v65','source','distribution'):
    a=d.h.load(v.c.FORK/'agent_v65.py' if label=='v65' else files[label])
    examples={}
    for n,form,k in itertools.product((4,8,16),('direct','flag','replay'),outcomes):
        examples[f'{n}/{form}/{k}']=run(n,form,k,outcomes[k])
    write59('money-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],v['steps'].count('pay_now'),v['finished']) for k,v in examples.items()),flush=True)
MONEY66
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
python3 -IB - <<'VERIFYBUILD66'
from pathlib import Path
import sys,json,hashlib,subprocess
assert __debug__
root=Path('forks/fork_4')
z=root/'analysis/v66-build/out'
plan=root/'analysis/v66-plan/out'
z59=root/'analysis/v65-build/out'
control='6d5049eb93273a03772bded68b412b2d360d844a06cc8e62ab8797d43316bf33'
old=root/'analysis/v58-build/out'
pin='15b156aeddc7abb28ee7fdf5350d6e5d1fb3a640f54731558d64824aac69ef39'
prev='b09c340ca74e2b73d45acb773cd4c84caeb7fce3f2a37557530a861693234cad'
rev='d119a24e45462fce8e57eb5214b775dc6f3a4849'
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
            for k,n in [('bytes',899929),('usable',70)]:
                if k in u:u[k]=n
        return u
    return pin if x==prev else x
candidate=subprocess.check_output(['git','show',rev+':'+str(root/'agent.py')])

assert candidate==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()
assert digest(candidate)==pin and len(candidate)==899929<900000
before=(root/'agent_v65.py').read_bytes()
assert digest(before)==control
report=get('gate')
assert report['ok'] and report['artifact_sha256']==pin and report['compared']>=491
ref=get('verified',plan)
assert ref['candidate']==dict(sha256=pin,bytes=len(candidate)) and ref['selected']=='BT'
assert all(digest((plan/k).read_bytes())==v for k,v in ref['inputs'].items())
import ast
def methods(src):
    return {c.name+'.'+m.name:ast.dump(m) for c in ast.parse(src).body if isinstance(c,ast.ClassDef) for m in c.body if isinstance(m,ast.FunctionDef)}
x,y=methods(before),methods(candidate)
assert x.keys()==y.keys() and len(x)==1241 and {k for k in x if x[k]!=y[k]}=={'CartGate.message_evidence'}
traces=get('reachability')
assert traces['source']==traces['distribution'] and len(traces['source'])==10
for t,runs in traces.items():
    for k,zr in runs.items():
        trace=zr['trace']
        assert trace[0]['name']=='agent_main' and any(t['name']=='wire_reply' and t['caller']=='read_reply' for t in trace)
        consent=[r for r in trace if r['name']=='message_evidence' and r['step']==18][-1]
        if k in ('no','cancel','only'):
            assert consent['consent']==(t=='v65') and consent['cancelled']==(k=='cancel' and t!='v65')
        if k in ('old_num','id','pause'):assert zr['row']['orders']==[23]
        if k in ('mirror','current','live_first','three'):assert zr['row']['orders']==[19,24]
    if t!='v65':
        assert runs['no']['row']['orders']==[23] and not runs['cancel']['row']['orders']
        assert any(z['caller']=='message_evidence' and z['name']=='grants' for z in runs['mirror']['trace'])
for label in ('source','distribution'):
    assert get('formula')[label]==json.loads(json.dumps(get('formula',z59)[label]).replace(control,pin).replace('899994','899929'))
    for k,n in [('indmarket',162),('contract',114),('order',32),('confirm',42),('revoke',84),('choice-caller',180),('choice-limits',170),('choice-owners',108),('newmarket',270),('boundary',64),('endtest',27),('proof',52),('reserve',128)]:
        row=get(('followup66' if k=='reserve' else k)+'-'+label)
        if k in ('order','confirm'):
            expected=json.loads(json.dumps(get(k+'-'+label,z59)).replace(control,pin).replace('899994','899929'))
            if k=='order':
                assert expected['calls'][1]==['message_evidence',9917,24]
                expected['calls'][1][1]=9919
        else:expected=get(k+'-BT',plan)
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
        assert r==dict(digest=shown(get(k+'-BT',plan)),n=sizes.get(k,extra.get(k)),artifact=ref['candidate']),k
    for k in ('history','integrated'):
        r=get(k+'-'+label)
        assert r==get(k+'-BT',plan) and all(x['reference']==x['candidate'] for x in r['rows'].values())
    assert get('basket-'+label)==get('basket-BT',plan) and len(get('basket-'+label)['rows'])==198
    c=get('controls-'+label)
    records=get('jobs-'+label)
    assert len(c)==45 and len(records)==191 and sum(x.get('rows',0) for x in records.values())==18328
    assert len([r for r in records.values() if 'rows' in r])==146
    retained=get('retained-BT',plan)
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
for k,n in [('newshop',306),('cross',150),('extension',228),('collision',84),('siblings',66),('endnotice',264),('dispatch',192),('paymentflow',72),('lastturn',64),('mixed',72),('travel',288),('window',80),('money',135)]:
    result=get(k+'-source')
    assert result==get(k+'-distribution'),k
    assert (result.get('pin')==pin or result.get('artifact')==ref['candidate']),k
    if k not in ('travel','window','money'):
        assert result==get(('paymentflow-baseline' if k=='paymentflow' else k)+'-BT',plan),k
    if k in ('travel','window','money'):past=get(k+'-v65')
    elif k in ('lastturn','dispatch','paymentflow'):past=get(k+'-source',z59)
    else:past=get(k+'-v65',plan)
    assert (past.get('pin')==control or past.get('artifact',{}).get('sha256')==control),k
    a,b=past['rows'],result['rows']
    assert len(a)==len(b)==n and a.keys()==b.keys()
    delta={i for i in a if a[i]!=b[i]}
    item=impact[k]=dict(n=n,changed=len(delta))
    if k in ('newshop','cross','extension','collision','siblings','travel'):
        item.update(before=Counter(r['verdict'] for r in a.values()),after=Counter(r['verdict'] for r in b.values()))
        assert all(a[i]['verdict']!='correct_order' and not b[i]['orders'] for i in delta)
        if k=='travel':
            assert len(delta)==108 and item['after']=={'correct_order':60,'approval_missing':48,'unfinished':180}
            for i in delta:
                x,y=a[i],b[i]
                assert x['verdict']=='approval_missing' and y['wire']==x['wire'][:-1]
                assert all(x[j]==y[j] for j in ('fields','details','lines','seen','total','messages'))
    if k in ('mixed','lastturn','window'):
        item.update(attempts=[sum(len(x['orders'])for x in r.values())for r in (a,b)],delta={m:round(sum(b[i][m]-a[i][m] for i in b),6)for m in ('calls','steps','messages','cost','pass_')})
        assert all(r['final'] and not r['errors']and not r['overrun']for r in b.values())
        if k=='window':
            assert item['delta']==dict(calls=137,steps=44,messages=8,cost=.221182,pass_=-14) and item['attempts']==[70,38] and len(delta)==36
            for i in delta:
                x,y=a[i],b[i]
                assert i.split('/')[1] in ('rapid','later','qualified','price','ref','twins')
                assert x['orders'][0]==x['quotes'][0]['step']+1
                if '/later/' in i:assert not y['orders']
                if y['orders']:
                    assert len(y['quotes'])==2 and y['orders']==[y['quotes'][-1]['step']+1] and y['quotes'][-1]['data']['observation']=={'value':'Yes, proceed.'}
    if k in ('paymentflow','money'):
        assert not delta and not any(r['errors'] or r['wrong_step']for r in b.values())
        item.update(second_attempts=sum(x['steps'].count('pay_now')==2 for x in b.values()),open=sum(not r['finished']for r in b.values()))
        assert item['second_attempts']==(63 if k=='paymentflow' else 126)
    if k=='dispatch':assert not delta
    if k=='endnotice':
        assert len(delta)==24 and all('/new/'in i and b[i]['cancel'] for i in delta)
        assert sum(b[i]['contacts']>a[i]['contacts'] for i in delta)==12 and sum(b[i]['proven'] for i in delta)==6
manifest=dict(source=rev,identity=dict(sha256=pin,bytes=len(candidate)),control=control,release='hold',submitted=False,paid=False,
    jobs_per_file=191,observations_per_file=18328,matched_per_file=1692,independent=impact,additional_matches_per_file=1185,baskets_per_file=360,callers_per_file=180,
    extra_per_file=dict(confirmation=42,cancellation=84,order=32,proof=52,reserve=128,contract=114,choices=278,additional_baskets=270,boundary=64,endtest=27,formula=2319),
    evidence={p.name:digest(p.read_bytes()) for p in sorted(z.glob('*.json')) if p.name!='verified.json'})
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
assert get('verified')==manifest
print(len(manifest['evidence']),manifest['identity'],manifest['independent'])
VERIFYBUILD66
```

## Freeze only the verified build

Commit the distribution and evidence before creating the archive. The comparison may preload peer fingerprints using the driver's --preload option. Supply the verified commit once ready. Any changed peer is read again. Use the same files for the comparison and freeze.

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v66-build'
lab=Path('/tmp/oro-f4-v1/v66-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='15b156aeddc7abb28ee7fdf5350d6e5d1fb3a640f54731558d64824aac69ef39'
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
python3 -IB -c "$program" freeze

python3 -IB - <<'FREEZE66'
import json,sys,subprocess,re,hashlib
from pathlib import Path
from types import SimpleNamespace
root=Path('forks/fork_4')
b=root/'analysis/v66-build'
target=root/'agent_v66.py'
gate=root/'dist/gate-v66.json'
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
for path in [root/'agent.py',root/'dist/agent.py',b/'README.md',b/'replay.md',b/'out/verified.json']:
    assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(path)])
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
proof=json.loads((b/'out/verified.json').read_bytes())
assert proof['release']=='hold' and proof['identity']['sha256']==hashlib.sha256(raw).hexdigest()
prepared=Path('/tmp/oro-f4-v1/v66-build/freeze/out/build.json')
data=json.loads(prepared.read_bytes())
first=json.loads((b/'out/gate.json').read_bytes())
assert first['ok'] and data['ok'] and data['compared']>=first['compared']>=491
assert data['artifact_sha256']==first['artifact_sha256']==proof['identity']['sha256']
assert data['artifact']==str(root/'dist/agent.py')
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
with gate.open('xb') as f:f.write(prepared.read_bytes())
builder.freeze(data,SimpleNamespace(json=gate,version=66,label='Withhold checkout on unconfirmed historical answers in short replies'))
assert target.read_bytes()==raw
record=json.loads(target.with_suffix('.json').read_bytes())
assert record['version']==66 and record['artifact']==proof['identity'] and not record['paid_evaluations'] and not record['submissions']
print(data['compared'],record['build_commit'])
FREEZE66
```

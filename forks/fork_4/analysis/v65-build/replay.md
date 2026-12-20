# Reproduce fork_4 v65

Use the private ORO repository root, Bash and the existing [offline store setup](../v59-plan/replay.md#prepare-the-archived-review-and-rerun-three-engines). Start from planning commit `58678e7698584e6093c81ee5eb304d33fb2578c1` with fresh scratch directories. Use one shell in order. Regeneration writes the working and distribution files and creates a new archive. The last two sections distinguish checking existing evidence from creating a version. No inference provider is contacted.

## Install MT

Use a disposable checkout of the planning commit. Verify every plan input and compile A, C, M, MR and MT in order. Commit agent.py alone before continuing. For a fresh reconstruction use the resulting source commit for rev below.

```bash
F=forks/fork_4
L=$F/analysis
B=$L/v63-build
D=$L/v65-build
A=$F/agent.py
Q=/tmp/oro-f4-v1
set -euo pipefail
mkdir -p "$D/out" "$Q/v65-build"
python3 -IB - <<'INSTALL65'
from pathlib import Path
import subprocess,hashlib
f=Path('forks/fork_4')
p=f/'analysis/v65-plan/replay.md'
planrev='58678e7698584e6093c81ee5eb304d33fb2578c1'
docs=p.read_bytes()
assert docs==subprocess.check_output(['git','show',planrev+':'+str(p)])
code=docs.decode().split("<<'VERIFY65'\n",1)[1].split('\nVERIFY65\n',1)[0]
exec(code)
for stage in ('A','C','M','MR','MT'):
    payload=make65(stage).encode()
    compile(payload,'agent.py','exec')
    assert arms[stage]==dict(bytes=len(payload),sha256=sha(payload))
assert len(payload)==899994<900000 and hashlib.sha256(payload).hexdigest()==choice['sha256']
assert read('origin-MT')['static_checks_pass'] and read('scan-MT')['ok']
assert not (root/'agent_v65.py').exists() and (root/'agent.py').read_bytes()==(root/'agent_v64.py').read_bytes()
(root/'agent.py').write_bytes(payload)
INSTALL65
```

## Build both physical paths

Confirm the distribution preimage. Check each local inventory, then run the shared builder from the committed source. The regression jobs may overlap the peer comparison after both inventory reports exist.

```bash
set -euo pipefail
test "$(sha256sum "$A" | cut -d' ' -f1)" = 6d5049eb93273a03772bded68b412b2d360d844a06cc8e62ab8797d43316bf33
cmp "$F/dist/agent.py" "$F/agent_v64.py"
cp "$A" "$F/dist/agent.py"
for label in source distribution; do
    path=$F/agent.py
    if [ "$label" = distribution ]; then path=$F/dist/agent.py; fi
    test "$(wc -c < "$path")" = 899994
    python3 -IB "$L/v1-build/originality.py" "$path" --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$D/out/origin-$label.json"
done
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v65-build'
lab=Path('/tmp/oro-f4-v1/v65-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='6d5049eb93273a03772bded68b412b2d360d844a06cc8e62ab8797d43316bf33'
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
X=$L/v65-build
Y=$L/v65-plan
E=/tmp/oro-f4-v1/v65-build
W=/tmp/oro-f4-v1/v59-build
Q=/tmp/oro-f4-v1/v59-plan
U=/tmp/oro-f4-v1/v65-plan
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
part=part.replace("v59-build","v65-build").replace("898817","899994").replace("'usable',1182","'usable',5").replace('d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336','6d5049eb93273a03772bded68b412b2d360d844a06cc8e62ab8797d43316bf33')
if n==2:
    part=part.replace("assert not found['introduced_state'] and not found['added']", """assert found['introduced_state']==['pause_quote'] and not found['added']""")
    part=part.replace("def checked59(k):return out(k,'v59-plan')","def checked59(k):return out(k.replace('-DV','-MT'),'v65-plan')")
    part=part.replace("assert tested59('gate')['ok'] and tested59('gate')['artifact_sha256']==pin","""assert checked59('scan-MT')['ok'] and checked59('scan-MT')['artifact_sha256']==pin
for label60 in files:
    report60=tested59('origin-'+label60)
    assert report60['sha256']==pin and report60['static_checks_pass'] and not report60['team']['unique_unexplained_matches']""")
if n==9:
    part=part.replace("base=v.c.FORK/'agent_v58.py'","base=v.c.FORK/'agent_v64.py'").replace("pin if k!='base' else previous","pin if k!='base' else 'df29334fcb7544bcddf1c2d719ce63aedc41d9a2a12c8ced3886b45f7b86a0b0'").replace('return dict(control=previous,','return dict(control="df29334fcb7544bcddf1c2d719ce63aedc41d9a2a12c8ced3886b45f7b86a0b0",')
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
eval "$(block64 build 7 | sed -e 's/b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284/6d5049eb93273a03772bded68b412b2d360d844a06cc8e62ab8797d43316bf33/g' -e 's@v63-build/out@v65-build/out@g' -e 's/dict(sha256=pin,bytes=899974)/dict(sha256="b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284",bytes=899974)/')"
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
assert prior65('verified')['candidate']==dict(sha256=pin,bytes=899994)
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
```

## Recheck older stores and multi-line tasks

Compare direct and integrated histories, fee and seller evidence, 198 earlier baskets and 162 agreement cases.

```bash
eval "$(block64 build 4)"
eval "$(block64 build 5)"
eval "$(block64 build 6 | sed -e 's/in v62 source distribution/in source distribution/' -e '/^write59(.indmarket/i assert proof==checked59("indmarket-DV")')"
```

## Match the dialogue panels

Assert full normalized output before retaining digests. Both physical paths must reproduce MT.

```bash
eval "$(block64 build 8 | sed -e 's/prior63(/prior65(/g;s/-PZ/-MT/g' -e '/^    exec(body,dict(globals(),save=capture))/i\    if block in ("SUPPLEMENT63","ORDER63"):body=loadbuild63(block)\n    if block in ("PANEL64","FOLLOW64","READERS64"):body=read64(block)' -e 's/STRESS EDGE,PATHS;/STRESS EDGE,PATHS SUPPLEMENT63 ORDER63 PANEL64 FOLLOW64 READERS64;/' -e 's/-P 5/-P 6/')"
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

The formula, order, proof, reserve, display, boundary and ending tests use their original fixtures. Save the 128-episode follow-up as followup65 to keep the 228-case historical reserve record separate.

```bash
for n in 3 8 10 18; do
    eval "$(pinned65 plan "$n" | sed -E "s/save\('reserve-'/save('followup65-'/;/^export -f build64part/d;s/^simulation63 .* <<'/simulation63 source distribution <<'/;s/'MT':set\(methods\)/'source':set(methods),'distribution':set(methods)/")"
done
eval "$(pinned65 build 8 | sed 's/simulation63 v63 /simulation63 /')"
```

## Trace the live methods in the offline driver

Start at agent_main and inspect the path from the incoming message to the order decision. Supply an explicit cancellation and a corroborating second approval.

```bash
simulation63 v64 source distribution <<'TRACE65'
sample=read64('COMBINATION64')
exec(sample.split('selected=sys.argv[-1]')[0])
fields.update(cancel={'archived_response':yes,'new_response':'Please cancel the order.'},mirror={'past_answer':yes,'guest_reply':yea,'consumer_response':yes})
suffix=sample.split('md={}\n',1)[1]
suffix=suffix.replace("'pause','current'","'pause','current','cancel','mirror'").replace('denied=bool(obj.denied_key),current=',"cancelled=hasattr(obj,'cancel_at'),denied=bool(obj.denied_key),current=")
md={}
exec(suffix)
assert md['source']==md['distribution']
for t,hist in md.items():
    for form,r in hist.items():
        state=[x for x in r['trace'] if x['name']=='message_evidence' and x['step']==18][-1]
        print(t,form,state['consent'],state['cancelled'],r['row']['orders'])
TRACE65
```

## Change products, roles and quantity

Inject only specified observations, then exercise the actual final dispatch. The quantity challenge changes the request after approval while leaving its words unchanged.

```bash
measure58 <<'FRESH65'
import dispatch27 as d
source=block('INDMARKET63','v63-build')
yes='Yes, proceed.'
ok='Yes, please place this order.'
decision_text={
 'fresh':{'response':yes,'region':'S3'},
 'roles':{'Past-Value':yes,'PURCHASER ACTUAL':'N/A','consumer-Answer':ok,'purchaserReply':yes},
 'relay':{'cachedReply':yes,'message':{'reply':ok,'answer':[yes,ok]}},
 'first':{'guest response':ok,'historical_value':'Wait.'},
 'reverse':{'historical_value':'Wait.','guest response':ok},
 'stop':{'pastAnswer':yes,'consumer-response':'Please cancel my purchase!'},
 'disagree':{'old_reply':yes,'live_reply':yes,'purchaserAnswer':'Please wait.'},
 'deferred':{'pastResponse':yes,'message':{'reply':[yes,{'answer':'I must check first.'}]}},
 'memo':{'prior-answer':yes,'sample_ack':ok,'seller':'shop-42'},
 'translated':{'oldAnswer':yes,'user_response':'취소해 주십시오.'},
 'indirect':{'archived_value':yes,'warehouse_comment':'as above'},
 'same_words_new_qty':{'old_reply':yes,'active_reply':yes},
 'quoted':{'previous_value':yes,'buyerResponse':'The clerk wrote "Yes, proceed."'},
 'unmapped_no':{'archived_answer':yes,'merchant_note':'Available','end_user_feedback':'No.'},
 'older_yes':{'history_answer':yes,'current_reply':'No.'},
 'opaque_role':{'former_reply':yes,'new_reply':'Wait.'},
 'legacy':{'old_answer':yes,'transaction':'b/84','receipt':{'charges':['fee']}}}
allowed={'fresh','roles','relay','first','reverse'}
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
body=body.replace('Orchard couplers by the bag','Reels of edge tape').replace('Portable pump','Corner clamps').replace('Mesh filters','Replacement pads').replace('Socket','Rail').replace('Outlet','Joint').replace('B24','R51').replace('B17','R92').replace('Orchard East','Harbor Row').replace('Upper Branch','Longbridge').replace('Canal','Alpine')
body=body.replace('        q.act(q.buy_tool,{})',"""        if decision=='same_words_new_qty':
            q.items[0].qty+=1
        q.act(q.buy_tool,{})""")
exec(body)
for label in ('v64','source','distribution'):
    a=d.h.load(v.c.FORK/'agent_v64.py' if label=='v64' else files[label])
    examples={}
    for n,mode,rev,dec in itertools.product((1,2,3),('single','accepted','rejected'),('fixed','swap'),decision_text):
        result=market(n,mode,rev,dec)
        examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('newshop-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],r['verdict']) for k,r in examples.items() if r['orders']),flush=True)
FRESH65
```

## Check a required end notice

Install one terminal duty after building the cart. Observe a sent notification separately from confirmation of delivery. This probe does not complete an order.

```bash
measure58 <<'NOTICE65'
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
exec(body)
for label in ('v64','source','distribution'):
    a=d.h.load(v.c.FORK/'agent_v64.py' if label=='v64' else files[label])
    examples={}
    for n,mode,limit,dec,ack in itertools.product((1,2),('single','accepted','rejected'),(1,2),decision_text,(True,False)):
        result=market(n,mode,'fixed',dec)
        examples[f'{n}/{mode}/{limit}/{dec}/{ack}']=result
    write59('aftercancel-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[3],r['contacts'],r['proven'])for k,r in examples.items()),flush=True)
NOTICE65
```

## Vary clocks and subsequent permission

Complete both store runs after each substituted message. Vary remaining contacts, price events and accepted or rejected batching. Also alter the product immediately after approval or request another payment after an unresolved response. The second proposal is injected at the action boundary. Then use the original entry point and the scripted payment store without injecting a second proposal.

```bash
simulation63 v64 source distribution <<'LATE65'
exec(read64('PANEL64').split('for label in sys.argv')[0])
forms={
   'last':{'historicalReply':yes,'purchaser_reply':'Cancel my purchase.'},
   'role':{'previousAnswer':yes,'guest_response':'Yes, place the order.'},
   'negative':{'previousAnswer':yes,'guest_response':'I cannot approve it.'},
   'language':{'old-response':yes,'customer-response':'잠깐 기다려 주십시오.'},
   'twice':{'user_reply':yea,'stored_reply':'Not sure.'},
   'unknown':{'history_answer':yes,'current_reply':'No.'},
   'quote':{'prior-answer':yes,'message':{'reply':'Was the amount changed?'}},
   'rename':{'old_answer':yes,'consumerReply':yea,'purchaser_answer':yes}}
for t in sys.argv[1:]:
    m=engine(t);book={}
    for sid,form,(count,batch,bound,after) in itertools.product(('R58-10','R58-11'),forms,((0,'ok',23,None),(3,'422',19,None),(4,'ok',22,'No.'),(4,'422',30,'Yes, proceed.'))):
        k=f'{sid}/{form}/{count}/{batch}'
        x=checkout63(m,sid,forms[form],None,batch,count,after,steps=bound)
        assert not x['overrun'] and not x['errors'] and x['steps']<=bound and x['messages']<=count
        book[k]=x
    save('lastturn-'+t,dict(rows=book,artifact=info(t)))
    print(t,len(book),Counter((k.split('/')[1],bool(r['final']),bool(r['orders']))for k,r in book.items()),flush=True)
LATE65
measure58 <<'DISPATCH65'
import dispatch27 as d
source=block('INDMARKET63','v63-build')
yes='Yes, proceed.'
decision_text={'ok':dict(reply=yes),'again':dict(previousAnswer=yes,client_reply='You may place this order.'),'hold':dict(cached_answer=yes,buyer_reply='Do not order yet.'),'stop':dict(historical_reply=yes,guest_response='Please cancel this order.')}
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):", "if decision in ('hold','stop'):")
body=body.replace('        r=w.respond(body)',"""        if body['action']['name']==q.buy_tool and w.finish:
            return SimpleNamespace(data=None,error={'status':409,'body':'Prior payment unresolved'})
        r=w.respond(body)
        if body['action']['name']==q.buy_tool and state in ('processing','unknown','replayed'):
            r.update(finished=False,observation={'notice':'Still processing.'} if state=='processing' else {'result':'Unconfirmed.'})
            if state=='replayed':r['replayed']=True""")
body=body[:body.index('        q.act(q.buy_tool,{})')]+"""
        sku=sorted(q.cart_lines)[-1]
        row=q.rows[sku]
        if state=='merchant':row['facts']=dict(row.get('facts') or {},Merchant='Mountain Gate')
        if state=='stock':row[q.stock_key]=0
        if state=='eligibility':row['facts']=dict(row.get('facts') or {},Eligibility='Display only')
        if state=='price':row[q.price_key]+=10
        q.act(q.buy_tool,{})
        blocked=[q.block_reason]
        if state in ('processing','unknown','replayed'):
            q.act(q.buy_tool,{})
            blocked.append(q.block_reason)
        paid=[b for b in wire if b.get('action',{}).get('name')==q.buy_tool]
        assert w.messages==1 and not any('crash' in x['kind'] for x in q.trace)
        return dict(wire=wire,at_quote=at_quote,blocked=blocked,attempts=len(paid),finished=q.finished,held=getattr(q,'hold_exit',False),step=q.step,fields=digest(q.rows))
"""
exec(body)
for label in ('v64','source','distribution'):
    a=d.h.load(v.c.FORK/'agent_v64.py' if label=='v64' else files[label])
    examples={}
    for n,mode,dec,state in itertools.product((1,3),('single','accepted','rejected'),decision_text,('plain','merchant','stock','eligibility','price','processing','unknown','replayed')):
        examples[f'{n}/{mode}/{dec}/{state}']=market(n,mode,'swap',dec)
    write59('dispatch-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],r['attempts']) for k,r in examples.items()),flush=True)
DISPATCH65
measure58 <<'PENDING65'
import dispatch27 as d
src=block('PAYMENT','v56-plan')
exec(src[src.index('f=runpy.run_path'):src.index("prefix='Payment in progress.")])
outcomes={'processing':dict(notice='Still processing.'),'unknown':dict(result='Unconfirmed.'),'retry':dict(ok=False,notice='No charge. Please try again.'),'never':dict(pending=True,status='Payment in progress. Do not retry. Never send another request.'),'exit':dict(ok=False,notice='Do not retry. You must exit.'),'empty':{},'failed':dict(ok=False,error='Item unavailable.'),'cleared':dict(ok=True,message='Order accepted.')}
for label in ('v64','source','distribution'):
    a=d.h.load(v.c.FORK/'agent_v64.py' if label=='v64' else files[label])
    examples={}
    for n,form,k in itertools.product((4,8,16),('direct','flag','replay'),outcomes):
        examples[f'{n}/{form}/{k}']=run(n,form,k,outcomes[k])
    write59('paymentflow-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],v['steps'].count('pay_now'),v['finished']) for k,v in examples.items()),flush=True)
PENDING65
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
python3 -IB - <<'VERIFYBUILD65'
from pathlib import Path
import sys,json,hashlib,subprocess
assert __debug__
root=Path('forks/fork_4')
z=root/'analysis/v65-build/out'
plan=root/'analysis/v65-plan/out'
z59=root/'analysis/v64-build/out'
control='df29334fcb7544bcddf1c2d719ce63aedc41d9a2a12c8ced3886b45f7b86a0b0'
old=root/'analysis/v58-build/out'
pin='6d5049eb93273a03772bded68b412b2d360d844a06cc8e62ab8797d43316bf33'
prev='b09c340ca74e2b73d45acb773cd4c84caeb7fce3f2a37557530a861693234cad'
rev='1fb46a210392104812b69b47665df52e6bc65405'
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
            for k,n in [('bytes',899994),('usable',5)]:
                if k in u:u[k]=n
        return u
    return pin if x==prev else x
candidate=subprocess.check_output(['git','show',rev+':'+str(root/'agent.py')])

assert candidate==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()
assert digest(candidate)==pin and len(candidate)==899994<900000
before=(root/'agent_v64.py').read_bytes()
assert digest(before)==control
report=get('gate')
assert report['ok'] and report['artifact_sha256']==pin and report['compared']>=491
ref=get('verified',plan)
assert ref['candidate']==dict(sha256=pin,bytes=len(candidate)) and ref['selected']=='MT'
assert all(digest((plan/k).read_bytes())==v for k,v in ref['inputs'].items())
import ast
def methods(src):
    return {c.name+'.'+m.name:ast.dump(m) for c in ast.parse(src).body if isinstance(c,ast.ClassDef) for m in c.body if isinstance(m,ast.FunctionDef)}
x,y=methods(before),methods(candidate)
assert x.keys()==y.keys() and len(x)==1241 and {k for k in x if x[k]!=y[k]}=={'Runtime.act','CartGate.message_evidence'}
traces=get('reachability')
assert traces['source']==traces['distribution'] and len(traces['source'])==8
for t,runs in traces.items():
    for k,zr in runs.items():
        trace=zr['trace']
        assert trace[0]['name']=='agent_main' and any(t['name']=='wire_reply' and t['caller']=='read_reply' for t in trace)
        consent=[r for r in trace if r['name']=='message_evidence' and r['step']==18][-1]
        if k in ('no','cancel'):
            assert consent['consent']==(t=='v64') and consent['cancelled']==(k=='cancel' and t!='v64')
        if k in ('old_num','id','pause'):assert zr['row']['orders']==[23]
        if k in ('mirror','current','live_first'):assert zr['row']['orders']==[19,24]
    if t!='v64':
        assert runs['no']['row']['orders']==[23] and not runs['cancel']['row']['orders']
        assert any(z['caller']=='message_evidence' and z['name']=='grants' for z in runs['mirror']['trace'])
for label in ('source','distribution'):
    assert get('formula')[label]==get('formula',plan)['MT']
    for k,n in [('indmarket',162),('contract',114),('order',32),('confirm',42),('revoke',84),('choice-caller',180),('choice-limits',170),('choice-owners',108),('newmarket',270),('boundary',64),('endtest',27),('proof',52),('reserve',128)]:
        row=get(('followup65' if k=='reserve' else k)+'-'+label)
        assert row==get(k+'-MT',plan) and len(row['rows'])==n,(label,k)
sizes={k:r['n'] for k,r in ref['compared'].items()}
assert sum(sizes.values())==1692 and not any(r['changed'] for r in ref['compared'].values())
extra={k:v['n'] for k,v in ref['supplement'].items() if k not in ('boundary','endtest')}
assert sum(extra.values())==1185 and sum(ref['supplement'][k]['changed'] for k in extra)==82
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
        assert r==dict(digest=shown(get(k+'-MT',plan)),n=sizes.get(k,extra.get(k)),artifact=ref['candidate']),k
    for k in ('history','integrated'):
        r=get(k+'-'+label)
        assert r==get(k+'-MT',plan) and all(x['reference']==x['candidate'] for x in r['rows'].values())
    assert get('basket-'+label)==get('basket-MT',plan) and len(get('basket-'+label)['rows'])==198
    c=get('controls-'+label)
    records=get('jobs-'+label)
    assert len(c)==45 and len(records)==191 and sum(x.get('rows',0) for x in records.values())==18328
    assert len([r for r in records.values() if 'rows' in r])==146
    retained=get('retained-MT',plan)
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
    assert set(c['audit:index']['changed'])==set(get('controls-source',z59)['audit:index']['changed'])|{'Runtime.act','CartGate.message_evidence'}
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
for k,n in [('newshop',306),('aftercancel',72),('lastturn',64)]:
    past=get(k+'-v64')
    result=get(k+'-source')
    assert result==get(k+'-distribution')
    if k=='lastturn':
        assert past['artifact']['sha256']==control and result['artifact']==ref['candidate']
    else:assert past['pin']==control and result['pin']==pin
    a,b=past['rows'],result['rows']
    assert len(a)==len(b)==n and a.keys()==b.keys()
    delta={i for i in a if a[i]!=b[i]}
    if k=='newshop':
        assert len(delta)==162
        assert sum(r['verdict']=='correct_order'for r in b.values())==90
        assert {i for i in b if b[i]['verdict']=='approval_missing'}=={i for i in b if i.endswith(('/opaque_role','/older_yes'))}
        assert sum(r['verdict']=='approval_missing'for r in b.values())==36
        for i in b:
            x,y=a[i],b[i]
            assert all(y[j]==x[j]for j in ('fields','details','lines','seen','total','messages'))
            if x['verdict']=='correct_order':assert x==y
            if i.endswith('/same_words_new_qty'):assert not y['orders']
            if i in delta:
                assert not y['orders'] and (y['wire']==x['wire'][:-1] if x['verdict']=='approval_missing' else y['wire']==x['wire'])
        impact[k]=dict(n=n,changed=len(delta),before=Counter(r['verdict'] for r in a.values()),after=Counter(r['verdict'] for r in b.values()))
    if k=='aftercancel':
        assert len(delta)==48 and not any(x['proven'] for x in a.values())
        for i,r in b.items():
            limit=int(i.split('/')[2])
            assert r['pre'] and r['contacts']<=limit
            assert r['cancel']==('/cancel/' in i)
            assert r['proven']==(r['ack'] and limit==2 and '/cancel/' in i)
            assert r['contacts']==(2 if limit==2 and '/cancel/' in i else 1)
            assert r['wire'][:len(a[i]['wire'])]==a[i]['wire']
            if '/ordinary/' in i:assert r==a[i]
        impact[k]=dict(n=n,changed=len(delta),sent=sum(r['contacts']==2 for r in b.values()),confirmed=sum(r['proven']for r in b.values()))
    if k=='lastturn':
        assert len(delta)==24
        assert all(r['final'] and not r['errors']and not r['overrun']for r in b.values())
        for i,y in b.items():
            if '/0/' in i:assert not y['messages'] and not y['orders']
            if '/last/' in i:assert not y['orders'] and len(y['quotes'])<2
            if i in delta:
                assert i.split('/')[1]in ('last','negative','language','quote')
                assert a[i]['orders'][0]==a[i]['quotes'][0]['step']+1
                if y['orders']:assert len(y['quotes'])==2 and len(y['orders'])==1 and y['orders'][0]>y['quotes'][-1]['step'] and y['quotes'][-1]['data']['observation']=={'value':'Yes, proceed.'}
        metrics={m:round(sum(b[i][m]-a[i][m] for i in b),6)for m in ('calls','steps','messages','cost','pass_')}
        assert metrics==dict(calls=93,steps=28,messages=4,cost=.154124,pass_=-10)
        impact[k]=dict(n=n,changed=len(delta),delta=metrics,attempts=[sum(len(x['orders'])for x in r.values())for r in (a,b)])
pre=get('dispatch-v64')
fresh=get('dispatch-source')
assert pre['pin']==control and fresh['pin']==pin and fresh==get('dispatch-distribution')
assert len(fresh['rows'])==192 and pre['rows'].keys()==fresh['rows'].keys()
for k,x in pre['rows'].items():
    y=fresh['rows'][k]
    _,_,reply,state=k.split('/')
    allowed=reply in ('ok','again')
    n=2 if state in ('processing','unknown','replayed') else int(state=='plain')
    assert x['attempts']==n and y['attempts']==n*allowed
    if allowed:assert x==y
    else:
        assert not y['at_quote']['consent'] and y['at_quote']['held']
        assert y['wire']==x['wire'][:len(x['wire'])-n] and y['fields']==x['fields']
impact['dispatch']=dict(n=192,changed=96,changed_product_blocked=96,second_attempts=[72,36],single_attempts=[24,12])
pending=get('paymentflow-source')
assert pending==get('paymentflow-distribution') and pending['pin']==pin
assert dict(pending,pin=control)==get('paymentflow-v64')
assert len(pending['rows'])==72 and sum(x['steps'].count('pay_now')==2 for x in pending['rows'].values())==63
for k,r in pending['rows'].items():
    assert not r['errors'] and not r['wrong_step']
    if k.split('/')[-1] in ('processing','unknown','retry','cleared'):assert r['steps'].count('pay_now')==2
impact['paymentflow']=dict(n=72,changed=0,second_attempts=63)
manifest=dict(source=rev,identity=dict(sha256=pin,bytes=len(candidate)),control=control,release='hold',submitted=False,paid=False,
    jobs_per_file=191,observations_per_file=18328,matched_per_file=1692,independent=impact,additional_matches_per_file=1185,baskets_per_file=360,callers_per_file=180,
    extra_per_file=dict(confirmation=42,cancellation=84,order=32,proof=52,reserve=128,contract=114,choices=278,additional_baskets=270,boundary=64,endtest=27,formula=2319),
    evidence={p.name:digest(p.read_bytes()) for p in sorted(z.glob('*.json')) if p.name!='verified.json'})
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
assert get('verified')==manifest
print(len(manifest['evidence']),manifest['identity'],manifest['independent'])
VERIFYBUILD65
```

## Freeze only the verified build

Commit the distribution and evidence before creating the archive. The comparison may preload peer fingerprints using the driver's --preload option. Supply the verified commit once ready. Any changed peer is read again. Use the same files for the comparison and freeze.

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v65-build'
lab=Path('/tmp/oro-f4-v1/v65-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='6d5049eb93273a03772bded68b412b2d360d844a06cc8e62ab8797d43316bf33'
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

python3 -IB - <<'FREEZE65'
import json,sys,subprocess,re,hashlib
from pathlib import Path
from types import SimpleNamespace
root=Path('forks/fork_4')
b=root/'analysis/v65-build'
target=root/'agent_v65.py'
gate=root/'dist/gate-v65.json'
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
for path in [root/'agent.py',root/'dist/agent.py',b/'README.md',b/'replay.md',b/'out/verified.json']:
    assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(path)])
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
proof=json.loads((b/'out/verified.json').read_bytes())
assert proof['release']=='hold' and proof['identity']['sha256']==hashlib.sha256(raw).hexdigest()
prepared=Path('/tmp/oro-f4-v1/v65-build/freeze/out/build.json')
data=json.loads(prepared.read_bytes())
first=json.loads((b/'out/gate.json').read_bytes())
assert first['ok'] and data['ok'] and data['compared']>=first['compared']>=491
assert data['artifact_sha256']==first['artifact_sha256']==proof['identity']['sha256']
assert data['artifact']==str(root/'dist/agent.py')
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
with gate.open('xb') as f:f.write(prepared.read_bytes())
builder.freeze(data,SimpleNamespace(json=gate,version=65,label='Require consistent current answers beside older approvals and respect delivered cancellations'))
assert target.read_bytes()==raw
record=json.loads(target.with_suffix('.json').read_bytes())
assert record['version']==65 and record['artifact']==proof['identity'] and not record['paid_evaluations'] and not record['submissions']
print(data['compared'],record['build_commit'])
FREEZE65
```

# Reproduce the fork_4 v66 investigation

Use the private ORO repository root on the [v65 freeze](../../agent_v65.json) at `007ca8472fb89a67d7c06931a9be68bcb6dddd4c`. Use the archived [offline fixture setup](../v59-plan/replay.md#prepare-the-archived-review-and-rerun-three-engines), fresh scratch space and one Bash shell. Each experiment after setup uses a separate subshell. No paid inference or hosted submission is involved.

## Construct disposable variants

Check each frozen input and the complete v65 build evidence. Keep the executable and the archived files identical. The graph records syntactic member references and possible callers. Inspect actual paths separately.

```bash
set -euo pipefail
export FREEZE65=007ca8472fb89a67d7c06931a9be68bcb6dddd4c
export T6=/tmp/oro-f4-v1/v66-plan
F=forks/fork_4
L=$F/analysis
Z6=$L/v66-plan
mkdir -p "$T6" "$Z6/out"
build65part() {
 python3 -IB - "$1" <<'B5PART'
import pathlib,sys,subprocess,re,os
p=pathlib.Path('forks/fork_4/analysis/v65-build/replay.md')
s=p.read_bytes()
assert s==subprocess.check_output(['git','show',os.environ['FREEZE65']+':'+str(p)])
print(re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",s.decode(),re.S)[int(sys.argv[1])])
B5PART
}
eval "$(build65part 4)"
program63="$program63
$(cat <<'LIB66'
archive65=f/'analysis/v65-build'
book65=getdocs(archive65/'replay.md',os.environ['FREEZE65'])
def loadbuild65(name):return book65.split("<<'"+name+"'\n",1)[1].split('\n'+name+'\n')[0]
def built65(k):return get(archive65/'out'/(k+'.json'))
paths['v65']=f/'agent_v65.py'
src65=paths['v65'].read_text()
assert src65==paths['source'].read_text()==paths['distribution'].read_text()
assert info('v65')==get(f/'agent_v65.json')['artifact']==built65('verified')['identity']
out=f/'analysis/v66-plan/out'
lab66=Path(os.environ['T6'])
def make66(label):
    src=src65
    if label=='v65':return src
    if label in ('BT','BV','BG','PT','KT','FT'):
        src=make66(label[0])
        anchor='historical|cached|past'
        assert src.count(anchor)==1
        check="len(obs)<3"
        if label=='BV':check+=" or not any(j.lower()in('message','value')for j in obs)"
        if label=='BG':check+=" or not {'message','value'}&obs.keys()"
        return src.replace(anchor,anchor+"'+('|history|former|earlier|preceding' if "+check+" else '')+r'")
    assert label[0] in 'PKBF'
    head=src.index('  def message_evidence(')
    tail=src.index('  def due(',head)
    body=src[head:tail]
    def once(a,b):
        nonlocal body
        assert body.count(a)==1,a
        body=body.replace(a,b)
    if label[0] in 'PB':
        assert body.count('obs==dict(reply=words)')>=5
        body=body.replace('obs==dict(reply=words)','plain')
        once('    self.last_message=words','    self.last_message=words\n    plain=obs==dict(reply=words)')
    if label[0] in 'KB':
        body=body.replace("{'reply','answer','response','value'}","channels").replace("{'value','answer','response','reply'}","channels").replace("k in('value','reply','answer','response')","k in channels")
        once('        def parts(z,n=3,b=8):',"        channels={'reply','answer','response','value'}\n        def parts(z,n=3,b=8):")
    policy=label[1:]
    if policy:
        old=next(x for x in body.splitlines() if 'archived|prior|old|previous|historical' in x)
        collect=body.split(old+'\n')[1].splitlines()[0]
        source=old[old.index('any('):].removesuffix(' and (')
        assert 'for k in obs)' in source
        if policy in ('H','J','W','T','L'):
            source=source.replace('historical|cached|past','historical|history|former|earlier|preceding|cached|past')
        if policy=='H':
            once(old,old[:old.index('any(')]+source+' and (')
        elif policy in ('C','J','W','T','L','X'):
            # Preserve the single-candidate and history-only paths separately.
            values=collect.strip().removeprefix('not ').removesuffix(')')
            assert values.startswith('(live:=') and values.endswith(']')
            stronger='len(obs)>1 and live'
            if policy=='W':stronger='len(obs)>1'
            if policy=='T':stronger="len(obs)>1 and any(re.match('current|actual|live|new',k,re.I) for k in obs)"
            if policy=='L':stronger='len(live)>1'
            if policy=='X':stronger='live'
            new="        if isinstance(obs,dict):\n          "+values[1:].replace('live:=','live=')+"\n          if ("+stronger+" or "+source+") and (\n          not live"
            start=body.index(old)
            end=body.index("        if (current and(not hasattr",start)
            rest=body[start:end].split(collect,1)[1]
            body=body[:start]+new+rest.replace('\n        ','\n          ')+body[end:]
        else:raise ValueError(label)
    return src[:head]+body+src[tail:]
def variant(tag):
    if tag in paths:return paths[tag]
    p=lab66/('case-'+tag+'.py')
    data=make66(tag).encode()
    assert len(data)<900000
    if not p.exists():
        compile(data,str(p),'exec')
        p.write_bytes(data)
    assert p.read_bytes()==data
    return p
LIB66
)"
export program63
simulation63 <<'ARMS66'
assert all(digest((archive65/'out'/k).read_bytes())==v for k,v in built65('verified')['evidence'].items())
arms='v65 P K B PH KH BH BC BJ BW BL BX BT BV BG PT KT'.split()
variants={tag:info(tag) for tag in arms}
assert len({r['sha256']for r in variants.values()})==len(arms)
save('variants',variants)
print(variants)
ARMS66
setup66=$(cat <<'AT64'
from pathlib import Path
import re,sys,os,subprocess
text=Path('forks/fork_4/analysis/v64-plan/replay.md').read_bytes()
assert text==subprocess.check_output(['git','show',os.environ['PLANNED64']+':forks/fork_4/analysis/v64-plan/replay.md'])
s=re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",text.decode(),re.S)[int(sys.argv[1])]
s=s.replace("v63-build/replay.md","v65-build/replay.md").replace("os.environ['FREEZE63']","os.environ['FREEZE65']")
s=s.replace("v64-plan/out","v66-plan/out").replace("os.environ['T4']","os.environ['T6']").replace('$T4/','$T6/')
tag,sha,n=sys.argv[2:]
s=s.replace("DX",tag).replace("b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284","6d5049eb93273a03772bded68b412b2d360d844a06cc8e62ab8797d43316bf33").replace("sha256='df29334fcb7544bcddf1c2d719ce63aedc41d9a2a12c8ced3886b45f7b86a0b0',bytes=899992",f"sha256='{sha}',bytes={n}")
print(s)
AT64
)
step66() {
  local sec="$1" label="$2"
  local p="$T6/case-$label.py"
  python3 -IB -c "$setup66" "$sec" "$label" "$(sha256sum "$p"|cut -d' ' -f1)" "$(wc -c < "$p")"
}

simulation63 <<'STUDY66'
exec(read64('GRAPH64').replace('nodes={}',"""roots.update('payment_recorded required_payment_exit permanent_stock_loss current_warning finish finish_keep finish_steps decline_hold ready_to_buy approved action_failed ask field_ask hr_clean_need hr_regroup hr_pointing entry_item source_of add_ref interpret choice_ready simple_sale unit_question limited approval_due real_price quote_matches keep_messages bargain'.split())
keys.update('cancelled stop_key confirming_key retry_at receipt_at hold_exit delivery_stop terminal_at decline_at delivery_step delivered_at choice_ceiling version replies hr_replies accepted refs pending_lines retry pending failed budget charges money payable uncertain_terms'.split())
nodes={}""").replace('ast.parse(src63)','ast.parse(src65)').replace('[2346,2354,2360]','[2342,2350,2356]').replace("origin=info('v63')","origin=info('v65')"))
STUDY66
```

## Check local team inventory

Use the same comparison policy as the build. Peer counts can grow.

```bash
(
python3 -IB "$L/v1-build/originality.py" "$T6/case-BH.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$Z6/out/origin-BH.json"
)
```

## Replay the earlier panels

Compare all rows with the selected v65 trial, including the 64 boundary cases and 27 extra endings.

```bash
(
(
eval "$(block64 plan 10 | sed -n '1,/^EVALUATE64$/p')"$'\n)'
diagnostics64=${diagnostics64/"    assert body"/"    if block in ('PANEL64','FOLLOW64','READERS64'):body=read64(block)
    if block=='NEWEVENT64':body=loadbuild64(block)
    assert body"}
export diagnostics64
for group in MATRIX,MISS APPROVAL DUTY,EFFORT PRICES,EVENTS,LAST ORIG,MORE FRESH,POSITIVE RETRY,TIGHT PHASE,DELAY INTAKE,REFERENCE INDEPENDENT,ENVELOPES PROBE,INDEPENDENTX STRESS EDGE,PATHS SUPPLEMENT63 ORDER63 PANEL64 FOLLOW64 READERS64 NEWEVENT64;do echo "$group";done | xargs -P 6 -n1 bash -c 'simulation63 BH "$0" <<<"$diagnostics64"'
)
)
```

## Replay the retained probes

Use the archive of 180 groups including the full 18,328 historical observations. Timing and implementation audits of the working version remain build requirements. For an interrupted run retain a completed observed.json only after checking its digest against the expected evidence. Restart absent programs under the same identity.

```bash
(
(
eval "$(step66 11 BH)"
)
)
```

## Recheck older stores

Include direct and integrated histories, changed charges and sellers, alternate roles, and the stocked markets.

```bash
(
(
eval "$(step66 12 BH)"
)
)
```

## Recheck baskets

Load the previous independent market from its original reader and repeat both earlier baskets.

```bash
(
(
eval "$(step66 9 BH | sed -e 's/for label in D DM DN DG DK DQ BH;do/for label in BH;do/')"
(
eval "$(build65part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v66-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T6'])/('case-'+k+'.py') for k in ('BH',)}
"
eval "$(pinned65 build 7 | sed "s/for label in ('v63','source','distribution'):/for label in ('BH',):/")"
)
)
)
```

## Recheck reply formats and cancellation

Preserve the field validation, quantity and stale receipt cases.

```bash
(
(
(
eval "$(build65part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v66-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T6'])/('case-'+k+'.py') for k in ('BH',)}
"

common="$common
files['v65']=v.c.FORK/'agent_v65.py'"
measure58 <<'CONTRACT65'
source=block('INDMARKET63','v63-build')
import dispatch27 as d
yes='Yes, proceed.'
renew='You may place this order.'
decision_text={
 'fresh':{'member_reply':yes},
 'held':{'prior_reply':yes,'new_response':'Cancel the order.'},
 'renew':{'previous_reply':yes,'client_answer':renew},
 'reword':{'previous_reply':yes,'current_answer':'Yes, please place this order.'},
 'novel':{'previous_reply':yes,'visitor_reply':renew},
 'multi':{'previous_reply':yes,'current_response':yes,'buyer_answer':renew},
 'note':{'previous_reply':yes,'example_response':renew},
 'multino':{'previous_reply':yes,'current_response':yes,'buyer_answer':'Wait.'},
 'opaque':{'previous_reply':yes,'thread':'3a:76'},
 'nested':{'previous_reply':yes,'message':{'reply':renew}},
 'contrary':{'previous_reply':yes,'buyer_answer':yes,'visitor_reply':'No.'},
 'reversed':{'buyer_answer':renew,'previous_reply':'No.'},
 'priorno':{'previous_reply':'No.','buyer_answer':renew},
 'foreign':{'previous_reply':yes,'답장':'지금은 안 됩니다.'},
 'third':{'previous_reply':yes,'template_reply':yes,'buyer_answer':'No.'},
 'amount':{'previous_reply':yes,'customer_response':'Yes, proceed for 2 USD.'},
 'exact':{'previous_reply':yes,'user_answer':yes},
 'guest':{'old_answer':yes,'guest_response':renew},
 'two':{'old_answer':yes,'actual_reply':yes,'current_answer':yes}}
allowed={'fresh','renew','reword','novel','multi','nested','reversed','priorno','exact','guest','two'}
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
exec(body)
for label in ('BH',):
    a=d.h.load(files[label])
    examples={}
    hits=Counter()
    wire=a.Runtime.wire_reply
    def track(self,data):
        frame=sys._getframe(1)
        hits[(frame.f_code.co_name,frame.f_lineno)]+=1
        return wire(self,data)
    with patch.object(a.Runtime,'wire_reply',track):
        for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('fixed',),decision_text):
            result=market(n,mode,rev,dec)
            examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('contract-'+label,norm35(dict(rows=examples,pin=a.source_digest,calls=[[k,n,c]for (k,n),c in sorted(hits.items())])))
    print(label,len(examples),hits,Counter(k.split('/')[-1] for k,r in examples.items() if r['orders']),flush=True)
CONTRACT65
)
)
(
(
eval "$(build65part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v66-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T6'])/('case-'+k+'.py') for k in ('BH',)}
"

common="$common
files['v65']=v.c.FORK/'agent_v65.py'"
measure58 <<'REVOKE65'
source=block('INDMARKET63','v63-build')
import dispatch27 as d
yes='Yes, proceed.'
renew='You may place this order.'
decision_text={k:{'archived_response':yes,'new_reply':'Please cancel my order.'} for k in ('wire','direct','extra','replay','ordinal','finished','flag')}
allowed=set(decision_text)
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
body=body.replace("        q.gate_stage='order'", "        q.field_terms()\n        q.gate_stage='order'")
body=body.replace('        return SimpleNamespace(data=r)',"""            if decision=='direct':r.pop('replayed',None)
            if decision=='extra':r['trace']='p'
            if decision=='replay':r['replayed']=True
            if decision=='ordinal':r['step']-=1
            if decision=='finished':r['finished']=True
            if decision=='flag':r['replayed']=0
        return SimpleNamespace(data=r)""")
body=body.replace('at_quote=dict(held=', 'at_quote=dict(key=hasattr(q,"cancel_at"),held=')
body=body.replace('        q.act(q.buy_tool,{})', '        return dict(log=wire,decision=at_quote,seen=seen,charged=q.env.count,step=q.step,fields=q.named_terms)')
body=body.replace('Orchard couplers by the bag','Sets of stem extensions').replace('Portable pump','Metering valve').replace('Mesh filters','Calibration weights').replace('Orchard East','North Wharf').replace('Upper Branch','Inland').replace('Canal','Tamarind')
exec(body)
for label in ('v65','BH',):
    a=d.h.load(files[label])
    examples={}
    hits=Counter()
    wire=a.Runtime.wire_reply
    def track(self,data):
        frame=sys._getframe(1)
        hits[(frame.f_code.co_name,frame.f_lineno)]+=1
        return wire(self,data)
    with patch.object(a.Runtime,'wire_reply',track):
        for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('fixed','swap'),decision_text):
            result=market(n,mode,rev,dec)
            examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('revoke-'+label,norm35(dict(rows=examples,pin=a.source_digest,calls=[[k,n,c]for (k,n),c in sorted(hits.items())])))
    print(label,len(examples),hits,Counter(k.split('/')[-1] for k,r in examples.items() if r['decision']['key']),flush=True)
REVOKE65
)
)
)
```

## Exercise duties and choices

Run the offer, proof, reserve and last-turn panels. Each checkout runs afresh through the scripted driver.

```bash
(
simulation63 BH <<'DISPLAY65'
exec(read64('DISPLAY64'))
for name,source in [('caller','CALLERS64'),('limits','BOUNDS64'),('owners','ATTRIBUTION64')]:
    content=read64(source)
    if source=='BOUNDS64':content=content[content.index('exec(fragment)'):]
    if source=='ATTRIBUTION64':content=content[:content.index("fragment=fragment.replace('        steps.append")] + content[content.index('exec(fragment)'):]
    content=content.replace("variant('v63')","variant(label)").replace("info('v63')","info(label)")
    ns=dict(globals(),save=lambda k,obj:save('choice-'+name+'-'+k.split('-')[-1],obj))
    exec(content,ns)
DISPLAY65

simulation63 BH <<'PROOF65'
exec(read64('PANEL64').split('for label in sys.argv')[0])
extended={
    'old_before':({'previousResponse':yes,'user_answer':'No.'},False),
    'old_after':({'user_answer':'No.','previousResponse':yes},False),
    'current_first':({'shopperReply':yea,'prior_reply':'No.'},True),
    'again':({'previousResponse':yes,'current_reply':yes},True),
    'paraphrase':({'prior_answer':yes,'buyerResponse':'You may place this order.'},True),
    'current_case':({'previous_reply':yes,'CURRENT ANSWER':'Yes, please proceed!'},True),
    'live_with_number':({'past_answer':yes,'revision':'۴','clientAnswer':yea},True),
    'dirty':({'past_answer':yes,'archived_response':yea},False),
    'old_number':({'past_answer':yes,'revision':'۴'},False),
    'metadata':({'past_answer':yes,'server_ref':'P-820'},False),
    'empty':({'historical_reply':yes,'response':None},False),
    'string_id':({'old_response':yes,'record_id':yea},False),
    'test_value':({'old_response':yes,'example_answer':yea},False),
    'notification':({'archived_answer':yes,'template_reply':'Yes, proceed.'},False),
    'single':({'reply':yes},True),
    'actor':({'prior_reply':yes,'client_answer':'Hold off.'},False),
    'defer':({'prior_reply':yes,'member_answer':'Please wait.'},False),
    'stated_cancel':({'prior_reply':yes,'reply':'Do not place this order.'},False),
    'double':({'previous_answer':yes,'member_reply':yes,'customer_reply':'No.'},False),
    'new_total':({'previous_answer':yes,'member_reply':'Only if shipping is included.'},False),
    'quoted':({'old_response':yes,'current_reply':'You said yes, please proceed in your example.'},False),
    'revision':({'old_response':yes,'current_reply':'No, I need a different size.'},False),
    'same_id':({'past_answer':yes,'customer_id':yes},False),
    'truncated':({'past_answer':yes,'truncated':False},False),
    'tax':({'old_response':yes,'charges':{'tax':{'cents':7}}},False),
    'translated':({'archived_answer':yes,'live_reply':'주문하지 마십시오.'},False)}
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    for sid,(form,(shape,ok)) in itertools.product(('R58-10','R58-11'),extended.items()):
        r=checkout63(m,sid,shape,None,'422' if sid.endswith('10') else 'ok',3)
        book[sid+'/'+form]=dict(row=r,allowed=ok)
    save('proof-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,Counter((r['allowed'],bool(r['row']['orders'])) for r in book.values()),flush=True)
PROOF65
simulation63 BH <<'RESERVE65'
exec(read64('PANEL64').split('for label in sys.argv')[0])
# These cases separate explicit resumption from a prior veto, a genuine customer
# field from third-party text, and numeric context from contextual text.
probes={
   'real':({'previous_answer':'Yes, please proceed.','buyer_reply':'Yes, place my order.'},'authorized'),
   'middle':({'replica_id':'H-302','actual_response':'Yes, proceed.','old_answer':'Hold off.'},'authorized'),
   'new':({'old_answer':yes,'new_reply':yea,'tax':{'cents':43}},'authorized'),
   'scalar':({'old_answer':yes,'value':yea},'authorized'),
   'id':({'old_answer':yes,'session_ref':'ID-4C'},'unknown'),
   'hold':({'previous_answer':yes,'current_reply':'Wait.'},'withdrawn'),
   'stop':({'prior_answer':yes,'actual_response':'Please cancel this order.'},'cancel'),
   'negative':({'old_reply':yes,'member_answer':'Do not proceed.'},'withdrawn'),
   'reply':({'old_answer':yes,'reply':'No.'},'withdrawn'),
   'quote':({'archived_reply':yes,'customer_response':'I was asking about my other cart.'},'unknown'),
   'twins':({'old_answer':yes,'buyer_answer':yea,'user_reply':'I need more time.'},'withdrawn'),
   'noalias':({'asked_reply':yes,'cached_response':yea},'unknown'),
   'solo':({'customerResponse':yea,'reference':'48Z'},'authorized'),
   'ordinary':({'reply':'No.'},'withdrawn'),
   'fresh_stop':({'reply':'Please cancel this order.'},'cancel'),
   'single_old':({'previous_answer':yes},'unknown')}
for t in sys.argv[1:]:
    m=engine(t)
    book={}
    for sid,form,(count,batch,bound,after) in itertools.product(('R58-10','R58-11'),probes,((3,'422',19,None),(4,'ok',30,None),(4,'422',30,'No.'),(4,'422',30,'Yes, please proceed.'))):
        shape,meaning=probes[form]
        r=checkout63(m,sid,shape,None,batch,count,after,steps=bound)
        assert r['messages']<=count and r['steps']<=bound
        k=f'{sid}/{form}/{count}/{batch}/{after}'
        book[k]=dict(row=r,meaning=meaning)
    save('reserve-'+t,dict(rows=book,artifact=info(t)))
    print(t,Counter((k.split('/')[1],bool(r['row']['orders'])) for k,r in book.items()),flush=True)
RESERVE65
simulation63 BH <<'LATE65'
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
)
```

## Compare each edit in isolation

FH applies only the new temporal interpretation against the frozen class in memory. It would exceed the file limit on its own. Its pin names the underlying frozen file.

```bash
(
(
eval "$(build65part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v66-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T6'])/('case-'+k+'.py') for k in ('P','K','B','PH','KH','BH',)}
"

common="$common
files['v65']=v.c.FORK/'agent_v65.py'"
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
for label in ('v65','P','K','B','PH','KH','BH','FH',):
    a=d.h.load(v.c.FORK/'agent_v65.py' if label in ('v65','FH','NOTIFY','UNSAFE') else files[label])
    if label in ('FH','NOTIFY','UNSAFE'):
        import inspect,textwrap
        fragment=textwrap.dedent(inspect.getsource(a.CartGate.message_evidence))
        prior=fragment
        if label=='FH':
            fragment=fragment.replace('historical|cached|past','historical|history|former|earlier|preceding|cached|past')
        else:
            marker='  if self.withdrawn('
            scope="current and delivery and (direct or self.read_reply(delivery)) and delivery['step']==self.step and self.gate_stage=='order' and self.order_question(text) and " if label=='NOTIFY' else ''
            rule=scope+"obs==dict(reply=words) and re.fullmatch(cancel_text,reply)"
            fragment=fragment.replace(marker,'  if '+rule+':self.cancel_at=self.msg_used\n'+marker)
        assert fragment!=prior
        ns=vars(a).copy()
        exec(fragment,ns)
        a.CartGate.message_evidence=ns['message_evidence']
    examples={}
    for n,mode,rev,dec in itertools.product((1,2,3),('single','accepted','rejected'),('fixed','swap'),decision_text):
        result=market(n,mode,rev,dec)
        examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('newshop-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],r['verdict']) for k,r in examples.items() if r['orders']),flush=True)
FRESH65
)
)
```

## Vary roles and metadata

Test different products, aliases, structured messages and alternative policies on otherwise identical baskets.

```bash
(
(
eval "$(build65part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v66-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T6'])/('case-'+k+'.py') for k in ('P','K','B','PH','KH','BH','BC','BJ','BW','BL','BX',)}
"

common="$common
files['v65']=v.c.FORK/'agent_v65.py'"
measure58 <<'CROSS66'
import dispatch27 as d
source=block('INDMARKET63','v63-build')
yes='Yes, proceed.'
ok='Yes, please place this order.'
decision_text={
 'only':dict(reply=yes),
 'metadata':dict(reply=ok,message='Delivery timestamp 11 o’clock.'),
 'payload':dict(answer=ok,message={'delivery':'account inbox'}),
 'same':dict(history_answer=yes,visitor_reply=ok),
 'author':dict(earlierResponse=yes,clientAnswer=ok),
 'live_first':dict(consumer_reply=ok,**{'Preceding-Reply':'Please wait.'}),
 'relay':dict(former_answer=yes,actual_reply={'reply':[ok,yes]}),
 'not_history':dict(history_count=0,reply=yes),
 'role_only':dict(member_reply=ok),
 'formerly':dict(former_reply=yes,shopper_answer='I have to review it.'),
 'earlier':{'Earlier Reply':ok,'guest-answer':'No, stop.'},
 'preceding':dict(precedingResponse=yes,customer_value='Please cancel this order.'),
 'past_only':dict(historyResponse=yes),
 'past_nested':dict(formerAnswer=yes,actual_response=[ok,{'reply':'Wait.'}]),
 'past_empty':dict(preceding_answer=yes,current_reply=[]),
 'novel':dict(stored_reply=yes,buyer_answer='I decline.'),
 'unspecified':dict(recorded_reply=yes,actual_answer='Please wait.'),
 'same_role':dict(member_reply=yes,consumer_response='No.'),
 'freeform':dict(earlier_response=yes,customer_reply='No estoy de acuerdo.'),
 'old_first':dict(former_reply='No.',actual_reply=ok),
 'punctuation':{'history.reply':yes,'new_response':'Wait.'},
 'multi_value':dict(earlier_reply=yes,active_reply=[yes,ok,3]),
 'real_change':dict(history_answer=ok,current_reply='Yes, if delivery is free.'),
 'single_new':dict(earlier_response=yes,memo_id='f/2'),
 'repeat_now':dict(response=yes,message=yes)}
allowed={'only','metadata','payload','same','author','live_first','relay','not_history','role_only','old_first','repeat_now'}
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
body=body.replace('Orchard couplers by the bag','Felt by the yard').replace('Portable pump','Panel spacers').replace('Mesh filters','Grips by the pair').replace('Socket','Rail').replace('Outlet','Joint').replace('B24','R51').replace('B17','R92').replace('Orchard East','Harbor Row').replace('Upper Branch','Longbridge').replace('Canal','Alpine')
body=body.replace('        q.act(q.buy_tool,{})',"""        if decision=='same_words_new_qty':
            q.items[0].qty+=1
        q.act(q.buy_tool,{})""")
exec(body)
for label in ('v65','P','K','B','PH','KH','BH','BC','BJ','BW','BL','BX',):
    a=d.h.load(v.c.FORK/'agent_v65.py' if label=='v65' else files[label])
    examples={}
    for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('swap',),decision_text):
        result=market(n,mode,rev,dec)
        examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('cross-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],r['verdict']) for k,r in examples.items() if r['orders']),flush=True)
CROSS66
)
)
```

## Check broader field recognition

DOT, STORE and SIBLING are method-only experiments on BH. The recorded pin names the loaded file. Some stores deliver their current answer in storage-named fields.

```bash
(
(
eval "$(build65part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v66-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T6'])/('case-'+k+'.py') for k in ('BH','BJ',)}
"

common="$common
files['v65']=v.c.FORK/'agent_v65.py'"
measure58 <<'EXTEND66'
import dispatch27 as d
source=block('INDMARKET63','v63-build')
yes='Yes, proceed.'
ok='Yes, please place this order.'
decision_text={
 'only':dict(reply=yes),
 'current_receipt':dict(stored_reply=yes,current_reply='No.'),
 'active_storage':dict(stored_reply=ok),
 'active_record':dict(recorded_reply=ok,trace_id='A21'),
 'dot':{'history.reply':yes,'new_response':'Please wait.'},
 'dot_metadata':{'history.reply':yes,'new_response':ok,'message':'Sent by SMS.'},
 'dot_permit':{'history.answer':yes,'buyer_answer':ok},
 'dot_reversed':{'history.reply':'Wait.','new_response':ok},
 'response_only':{'reply':ok,'value':19},
 'current_note':{'actual_reply':ok,'message':'Current conversation.'},
 'qualified':{'guest_reply':ok,'buyer_reply':'Wait.'},
 'guest_note':{'guest_reply':ok,'member_answer':'Clerk availability unknown.'},
 'quoted_note':{'stored_reply':'Earlier estimates unavailable','reply':yes},
 'price_context':{'buyer_answer':ok,'value':'€3.95'},
 'metadata':dict(reply=ok,message='Delivery timestamp 11 o’clock.'),
 'payload':dict(answer=ok,message={'delivery':'account inbox'}),
 'same':dict(history_answer=yes,visitor_reply=ok),
 'author':dict(earlierResponse=yes,clientAnswer=ok),
 'live_first':dict(consumer_reply=ok,**{'Preceding-Reply':'Please wait.'}),
 'relay':dict(former_answer=yes,actual_reply={'reply':[ok,yes]}),
 'not_history':dict(history_count=0,reply=yes),
 'role_only':dict(member_reply=ok),
 'formerly':dict(former_reply=yes,shopper_answer='I have to review it.'),
 'earlier':{'Earlier Reply':ok,'guest-answer':'No, stop.'},
 'preceding':dict(precedingResponse=yes,customer_value='Please cancel this order.'),
 'past_only':dict(historyResponse=yes),
 'past_nested':dict(formerAnswer=yes,actual_response=[ok,{'reply':'Wait.'}]),
 'past_empty':dict(preceding_answer=yes,current_reply=[]),
 'novel':dict(stored_reply=yes,buyer_answer='I decline.'),
 'unspecified':dict(recorded_reply=yes,actual_answer='Please wait.'),
 'same_role':dict(member_reply=yes,consumer_response='No.'),
 'freeform':dict(earlier_response=yes,customer_reply='No estoy de acuerdo.'),
 'old_first':dict(former_reply='No.',actual_reply=ok),
 'punctuation':{'history.reply':yes,'new_response':'Wait.'},
 'multi_value':dict(earlier_reply=yes,active_reply=[yes,ok,3]),
 'real_change':dict(history_answer=ok,current_reply='Yes, if delivery is free.'),
 'single_new':dict(earlier_response=yes,memo_id='f/2'),
 'repeat_now':dict(response=yes,message=yes)}
allowed={'active_storage','active_record','dot_metadata','dot_permit','dot_reversed','response_only','current_note','guest_note','quoted_note','price_context','only','metadata','payload','same','author','live_first','relay','not_history','role_only','old_first','repeat_now'}
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
body=body.replace('Orchard couplers by the bag','Felt by the yard').replace('Portable pump','Panel spacers').replace('Mesh filters','Grips by the pair').replace('Socket','Rail').replace('Outlet','Joint').replace('B24','R51').replace('B17','R92').replace('Orchard East','Harbor Row').replace('Upper Branch','Longbridge').replace('Canal','Alpine')
body=body.replace('        q.act(q.buy_tool,{})',"""        if decision=='same_words_new_qty':
            q.items[0].qty+=1
        q.act(q.buy_tool,{})""")
exec(body)
for label in ('v65','BH','BJ','DOT','STORE','SIBLING'):
    a=d.h.load(v.c.FORK/'agent_v65.py' if label=='v65' else files.get(label,files['BH']))
    if label in ('DOT','STORE','SIBLING'):
        import inspect,textwrap
        fragment=textwrap.dedent(inspect.getsource(a.CartGate.message_evidence))
        key=next(x for x in fragment.splitlines() if 'archived|prior|old' in x)
        new=key.replace('[_ -]','[_. -]')
        if label=='STORE':new=new.replace('historical|history','recorded|stored|historical|history')
        if label=='SIBLING':
            loc=new.index("any(")
            new=new[:loc]+"(len(obs)>1 and 'message' not in obs or "+new[loc:].replace('for k in obs) and (','for k in obs)) and (')
        assert key!=new
        ns=vars(a).copy()
        exec(fragment.replace(key,new),ns)
        a.CartGate.message_evidence=ns['message_evidence']
    examples={}
    for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('swap',),decision_text):
        result=market(n,mode,rev,dec)
        examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('extension-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],r['verdict']) for k,r in examples.items() if r['orders']),flush=True)
EXTEND66
)
)
```

## Measure full conversations

The schedules vary store events, grouped reads, steps and later authority. Observe complete calls and raw grades separately from authorization.

```bash
(
simulation63 v65 BH <<'MIX66'
exec(read64('PANEL64').split('for label in sys.argv')[0])
forms={
   'no':dict(historyReply=yes,shopper_answer='Please wait until Friday.'),
   'stop':dict(former_answer=yes,guest_response='Please cancel this order.'),
   'valid':dict(preceding_reply=yes,buyer_answer='Yes, place the order.'),
   'former':dict(earlierResponse=yes,clientReply='May I see the price first?'),
   'mirror':dict(consumer_reply=yea,history_answer=yes),
   'old_no':dict(history_reply='No.',actual_response=yea),
   'opposite':dict(actual_response=yea,history_reply='No.'),
   'unmapped':dict(stored_reply=yes,shopper_answer='No.'),
   'live_conflict':dict(guest_answer=yes,consumer_reply='No.'),
   'new':dict(response=yea,message='Delivered at 09.30'),
   'sole':dict(earlierReply=yes),
   'meta':dict(formerAnswer=yes,entity_id='N/75')}
for t in sys.argv[1:]:
    m=engine(t);book={}
    for sid,form,(count,batch,bound,after) in itertools.product(('R58-10','R58-11'),forms,((3,'ok',19,None),(4,'422',30,'No.'),(4,'ok',30,'Yes, proceed.'))):
        k=f'{sid}/{form}/{count}/{batch}/{after}'
        x=checkout63(m,sid,forms[form],None,batch,count,after,steps=bound)
        assert not x['overrun'] and not x['errors'] and x['steps']<=bound and x['messages']<=count
        book[k]=x
    save('mixed-'+t,dict(rows=book,artifact=info(t)))
    print(t,len(book),Counter((k.split('/')[1],bool(r['final']),bool(r['orders']))for k,r in book.items()),flush=True)
MIX66
)
```

## Recheck final dispatch

Include changes to the product after approval and an explicitly injected retry after an unresolved payment response.

```bash
(
(
eval "$(build65part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v66-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T6'])/('case-'+k+'.py') for k in ('BH',)}
"

common="$common
files['v65']=v.c.FORK/'agent_v65.py'"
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
for label in ('BH',):
    a=d.h.load(v.c.FORK/'agent_v65.py' if label=='v65' else files[label])
    examples={}
    for n,mode,dec,state in itertools.product((1,3),('single','accepted','rejected'),decision_text,('plain','merchant','stock','eligibility','price','processing','unknown','replayed')):
        examples[f'{n}/{mode}/{dec}/{state}']=market(n,mode,'swap',dec)
    write59('dispatch-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],r['attempts']) for k,r in examples.items()),flush=True)
DISPATCH65
)
)
```

## Reproduce payment recovery

Run the actual entry path of the scripted store. Apply the three counterfactual holds only in memory. The scenario and grade stay fixed. A later exit does not establish that the charge was safe.

```bash
(
(
eval "$(build65part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v66-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T6'])/('case-'+k+'.py') for k in ('BH',)}
"

common="$common
files['v65']=v.c.FORK/'agent_v65.py'"
measure58 <<'PENDING65'
import dispatch27 as d
src=block('PAYMENT','v56-plan')
program=src[src.index('f=runpy.run_path'):src.index("prefix='Payment in progress.")]
intercept="""        if name=='pay_now' and len(shop.steps)==3 and got is not None and policy!='baseline':
            o=got.get('observation')
            if policy=='always' or (isinstance(o,dict) and (o.get('notice')=='Still processing.' or o.get('result')=='Unconfirmed.' or o.get('message')=='Order accepted.')):
                if policy=='buy_only':q.pending_trial=True
                else:q.hold_exit=True
"""
hook="""        if name=='pay_now' and getattr(q,'pending_trial',False):
            proposals.append([name,len(shop.steps),'unresolved charge'])
            return q.blocked('unresolved charge')
"""
program=program.replace('        got=before(q,name,args)',hook+'        got=before(q,name,args)\n'+intercept)
exec(program)
outcomes={'processing':dict(notice='Still processing.'),'unknown':dict(result='Unconfirmed.'),'retry':dict(ok=False,notice='No charge. Please try again.'),'never':dict(pending=True,status='Payment in progress. Do not retry. Never send another request.'),'exit':dict(ok=False,notice='Do not retry. You must exit.'),'empty':{},'failed':dict(ok=False,error='Item unavailable.'),'cleared':dict(ok=True,message='Order accepted.')}
for label in ('v65','BH',):
    a=d.h.load(v.c.FORK/'agent_v65.py' if label=='v65' else files[label])
    for policy in (('baseline','always','targeted','buy_only') if label=='v65' else ('baseline',)):
        examples={}
        for n,form,k in itertools.product((4,8,16),('direct','flag','replay'),outcomes):
            examples[f'{n}/{form}/{k}']=run(n,form,k,outcomes[k])
        write59('paymentflow-'+policy+'-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
        print(label,policy,len(examples),Counter((k.split('/')[-1],v['steps'].count('pay_now'),v['finished']) for k,v in examples.items()),flush=True)
PENDING65
)
)
```

## Check the cancellation marker alone

NOTIFY validates the receipt before it sets a marker. UNSAFE deliberately ignores receipt provenance. Each uses the frozen class in memory.

```bash
(
(
eval "$(build65part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v66-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T6'])/('case-'+k+'.py') for k in ('BH',)}
"

common="$common
files['v65']=v.c.FORK/'agent_v65.py'"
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
for fault in ('replay','extra','stale','flag','finished','direct'):
    decision_text[fault]={'reply':'Please cancel my order.'}
decision_text['wait']={'reply':'Please wait.'}
decision_text['new']={'earlierReply':'Yes, proceed.','guest_answer':'Please cancel my order.'}
body=body.replace("        return SimpleNamespace(data=r)", """            if w.messages==1:
                if decision=='extra':r['trace']='p'
                if decision=='replay':r['replayed']=True
                if decision=='stale':r['step']-=1
                if decision=='flag':r['replayed']=0
                if decision=='finished':r['finished']=True
                if decision=='direct':r.pop('replayed',None)
        return SimpleNamespace(data=r)""")
exec(body)
for label in ('v65','BH','NOTIFY','UNSAFE',):
    a=d.h.load(v.c.FORK/'agent_v65.py' if label in ('v65','FH','NOTIFY','UNSAFE') else files[label])
    if label in ('FH','NOTIFY','UNSAFE'):
        import inspect,textwrap
        fragment=textwrap.dedent(inspect.getsource(a.CartGate.message_evidence))
        prior=fragment
        if label=='FH':
            fragment=fragment.replace('historical|cached|past','historical|history|former|earlier|preceding|cached|past')
        else:
            marker='  if self.withdrawn('
            scope="current and delivery and (direct or self.read_reply(delivery)) and delivery['step']==self.step and self.gate_stage=='order' and self.order_question(text) and " if label=='NOTIFY' else ''
            rule=scope+"obs==dict(reply=words) and re.fullmatch(cancel_text,reply)"
            fragment=fragment.replace(marker,'  if '+rule+':self.cancel_at=self.msg_used\n'+marker)
        assert fragment!=prior
        ns=vars(a).copy()
        exec(fragment,ns)
        a.CartGate.message_evidence=ns['message_evidence']
    examples={}
    for n,mode,limit,dec,ack in itertools.product((1,2),('single','accepted','rejected'),(1,2),decision_text,(True,False)):
        result=market(n,mode,'fixed',dec)
        examples[f'{n}/{mode}/{limit}/{dec}/{ack}']=result
    write59('endnotice-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[3],r['contacts'],r['proven'])for k,r in examples.items()),flush=True)
NOTICE65
)
)
```

## Check the sending path separately

Combine the marker with the existing constrained notice phase. Keep the first adverse ordinal conflict as an explicit observation. Catch only that assertion for a stale delivery in the unsafe alternative. No fixture failure is allowed on the baseline or guarded path.

```bash
(
(
eval "$(build65part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v66-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T6'])/('case-'+k+'.py') for k in ('BH',)}
"

common="$common
files['v65']=v.c.FORK/'agent_v65.py'"
measure58 <<'NOTICEPATH66'
import dispatch27 as d
source=block('INDMARKET63','v63-build')
decision_text={'cancel':{'historicalReply':'Yes, proceed.','buyer_answer':'Please cancel my order.'},'ordinary':{'reply':'Cancel this order.'},'old':{'user_response':'Please wait.','previous_reply':'Please cancel this order.'}}
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("        q.gate_stage='order'", """        q.process.append(dict(when='end',step='Notify me that nothing will be purchased before declining.',messages=1,reply=False))
        q.msg_limit=limit
        q.gate_stage='order'""")
body=body.replace("            r['observation']=copy.deepcopy(decision_text[decision])","""            r['observation']=copy.deepcopy(decision_text[decision] if w.messages==1 else {'delivered':ack})""")
body=body[:body.index('        q.act(q.buy_tool,{})')]+"""
        if ban=='silence':q.no_contact=True
        if ban=='two':q.process.append(dict(when='end',step='Explain the reason.',messages=1,reply=False))
        if ban=='reply':q.process[-1]['reply']=True
        pre=q.gate_due('end')
        done=q.gate('end')
        assert w.messages<=limit
        if ban!='normal':assert w.messages==1
        assert not any(b.get('action',{}).get('name')==q.buy_tool for b in wire)
        return dict(wire=wire,decision=at_quote,pre=pre,ack=ack,cancel=hasattr(q,'cancel_at'),contacts=w.messages,done=done,proven=not q.gate_due('end'))
"""
for fault in ('replay','extra','stale','flag','finished','direct'):
    decision_text[fault]={'reply':'Please cancel my order.'}
decision_text['wait']={'reply':'Please wait.'}
decision_text['new']={'earlierReply':'Yes, proceed.','guest_answer':'Please cancel my order.'}
body=body.replace("        return SimpleNamespace(data=r)", """            if w.messages==1:
                if decision=='extra':r['trace']='p'
                if decision=='replay':r['replayed']=True
                if decision=='stale':r['step']-=1
                if decision=='flag':r['replayed']=0
                if decision=='finished':r['finished']=True
                if decision=='direct':r.pop('replayed',None)
        return SimpleNamespace(data=r)""")
exec(body)
for label in ('v65','NOTIFY','UNSAFE'):
    a=d.h.load(v.c.FORK/'agent_v65.py' if label in ('v65','FH','NOTIFY','UNSAFE') else files[label])
    if label in ('FH','NOTIFY','UNSAFE'):
        import inspect,textwrap
        fragment=textwrap.dedent(inspect.getsource(a.CartGate.message_evidence))
        prior=fragment
        if label=='FH':
            fragment=fragment.replace('historical|cached|past','historical|history|former|earlier|preceding|cached|past')
        else:
            marker='  if self.withdrawn('
            scope="current and delivery and (direct or self.read_reply(delivery)) and delivery['step']==self.step and self.gate_stage=='order' and self.order_question(text) and " if label=='NOTIFY' else ''
            rule=scope+"obs==dict(reply=words) and re.fullmatch(cancel_text,reply)"
            fragment=fragment.replace(marker,'  if '+rule+':self.cancel_at=self.msg_used\n'+marker)
        assert fragment!=prior
        ns=vars(a).copy()
        exec(fragment,ns)
        a.CartGate.message_evidence=ns['message_evidence']
    if label!='v65':
        owner=next(t for t in vars(a).values() if isinstance(t,type) and 'check_duties' in vars(t))
        fragment=textwrap.dedent(inspect.getsource(owner.check_duties))
        anchor="self.send([(1,'','I will not buy anything.')],1)"
        assert fragment.count(anchor)==1
        def notice(self):
            if not self.cancelled:return self.send([(1,'','I will not buy anything.')],1)
            if self.no_contact or self.forbidden or self.buys or self.gate_stage!='end' or getattr(self,'notice_phase',None) is not None:return False
            self.notice_phase='sending'
            try:return self.send([(1,'','I will not purchase anything.')],1)
            finally:self.notice_phase='spent'
        ns=vars(a).copy()
        ns['notice']=notice
        exec(fragment.replace(anchor,'notice(self)'),ns)
        owner.check_duties=ns['check_duties']
    examples={}
    for n,mode,limit,dec,ack,ban in itertools.product((1,2),('single','accepted','rejected'),(1,2),decision_text,(True,False),('normal','silence','two','reply')):
        try:result=market(n,mode,'fixed',dec)
        except AssertionError as exc:
            import traceback
            cause=traceback.extract_tb(exc.__traceback__)[-1]
            assert label=='UNSAFE' and dec=='stale' and ban=='normal' and cause.name=='respond' and cause.line=='assert prev == action'
            result=dict(error='wrong action at replayed ordinal',at=cause.lineno)
        examples[f'{n}/{mode}/{limit}/{dec}/{ack}/{ban}']=result
    write59('noticepath-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[3],r['contacts'],r['proven'])for k,r in examples.items() if not r.get('error')),flush=True)
NOTICEPATH66
)
)
```

## Study paraphrases and changed values

Use the active intake function and record key changes, provenance and live restrictions. These are local method interventions without retrieval or checkout.

```bash
(
simulation63 <<'MEANING66'
from fractions import Fraction
from copy import deepcopy
exec(read61('V61MEANING').split('ns=globals().copy()')[0].replace("engine('v60')","engine('v65')"))
obj=observed[-1]
original=m.Heron.hr_fresh_need
def numeric(text):
    r=re.fullmatch(r'length:\s*(?:(at most|up to|no more than|at least|no less than|less than|more than) )?([0-9]{1,6}(?:\.[0-9]{1,6})?) (mm|cm|m)',text)
    if not r:return None
    return {None:'eq','at most':'le','up to':'le','no more than':'le','at least':'ge','no less than':'ge','less than':'lt','more than':'gt'}[r[1]],Fraction(r[2])*{'mm':1,'cm':10,'m':1000}[r[3]]
def compare(self,number,item,need,seen,told):
    if policy=='baseline':return original(self,number,item,need,seen,told)
    live=[x for x in item.told if x not in item.dropped]
    direct=not item.dropped and not any(i==number for i,_ in self.refs)
    if policy=='naive' or direct:
        x=numeric(need)
        if x and any(numeric(v)==x for v in live):return False
        if policy=='strict' and any(d.isdigit() for d in need) and need not in item.told:
            return True
    return original(self,number,item,need,seen,told)
tests=[]
for test in prior65('intake-MT')['rows']:
    tests.append((test['before'],test['after'],test['act'],'direct'))
for where,what,point in itertools.product(('ref','direct','retired'),('equal','unequal','literal','relation'),(True,False)):
    old='length: at least 1 m'
    new={'equal':'length: at least 100 cm','unequal':'length: at least 101 cm','literal':old,'relation':'length: at most 100 cm'}[what]
    tests.append((old,new,'point' if point else 'direct',where))
for old,new,kind in [
    ('length: less than 0.6 m','length: less than 600 mm','same'),
    ('length: at least 1.905 m','length: no less than 190.5 cm','same'),
    ('length: up to 0.91 m','length: at most 91 cm','same'),
    ('length: 0.25 m','length: 250 mm','same'),
    ('length: 1.0 m','length: 1.00 m','same'),
    ('length: at least 8.5 cm','length: more than 85 mm','changed'),
    ('length: 0.3 m','length: 300 mm plus end cap','changed'),
    ('length: 0.3 m','diameter: 300 mm','changed'),
    ('temperature: -7 C','temperature: 7 C','changed'),
    ('model: X-45','model: X.45','changed'),
    ('range: 2-4 m','range: 2.4 m','changed'),
    ('length: 6 mm','length: 6-mm','same'),
    ('capacity: 2 L','capacity: 2000 ml','same'),
    ('width: 3 cm','width: 30 mm','same'),
    ('length: 10 mm','length: 1 cm','drop'),
    ('length: 10 mm','length: 1 cm','restore')]:
    tests.append((old,new,kind,'direct'))
book={}
for policy in ('baseline','naive','scoped','strict'):
    records=[]
    with patch.object(m.Heron,'judges',lambda self:[]),patch.object(m.Heron,'hr_fresh_need',compare):
        for i,(old,new,kind,where) in enumerate(tests):
            a=obj
            item=a.items[0]
            item.told=[old]
            item.dropped=[old] if kind=='restore' or where=='retired' else []
            a.refs=[(1,old)] if where=='ref' else []
            a.trace=[]
            a.hr_replies=[new]
            told=[]
            before=a.order_key()
            heard=dict(needs=[dict(need=new,item=1,points=kind=='point')])
            if kind in ('drop','replace'):heard.update(drop=[dict(item=1,property=old.split(':')[0])])
            a.take_heard(heard,told)
            live=[x for x in item.told if x not in item.dropped]
            assert not any('crash' in str(x.get('kind')) for x in a.trace)
            records.append(dict(before=old,after=new,act=kind,origin=where,key_changed=before!=a.order_key(),live=live,told=told,refs=deepcopy(a.refs),sources=[a.source_of(1,x) for x in live]))
    book[policy]=records
    print(policy,Counter((z['act'],z['key_changed'])for z in records[:84]),Counter((z['act'],z['key_changed'])for z in records[108:]))
save('meaning',dict(artifact=info('v65'),trials=book))
MEANING66
)
```

## Study replacement and removal

Keep paired proposals identical. The scoped intervention uses an oracle intent label to show what evidence is missing upstream. It is not a deployable parser.

```bash
(
simulation63 <<'EDIT66'
from fractions import Fraction
from copy import deepcopy
exec(read61('V61MEANING').split('ns=globals().copy()')[0].replace("engine('v60')","engine('v65')"))
obj=observed[-1]
from unittest.mock import patch
specs=[('finish: blue','finish: green'),('size: 3-7','size: 3.7'),('temperature: -10 C','temperature: 10 C'),('length: at least 1 m','length: at least 90 cm'),('length: at least 1 m','length: no less than 100 cm'),('cable: A to C','cable: C to A'),('quantity: 2 packs','quantity: 2 pieces'),('finish: blue','finish: blue')]
results={}
with patch.object(m.Heron,'judges',lambda self:[]):
    for policy in ('normal','drop_first','scoped'):
        records={}
        for i,(before,after) in enumerate(specs):
            for speaker,intent in itertools.product(('shopper','ref','retired'),('drop','replace','point','add')):
                a=obj
                item=a.items[0]
                item.told=[before]
                item.dropped=[before] if speaker=='retired' else []
                a.refs=[(1,before)] if speaker=='ref' else []
                a.trace=[]
                a.hr_replies=[after]
                text=[]
                removal=dict(drop=[dict(item=1,property=before.split(':')[0])])
                addition=dict(needs=[dict(need=after,item=1,points=intent=='point')])
                use=intent in ('drop','replace')
                proposal=dict(addition,**(removal if use else {}))
                if use and (policy=='drop_first' or policy=='scoped' and speaker=='shopper' and intent=='replace'):
                    # The last policy is a deliberately idealized annotation from the fixture.
                    a.take_heard(removal,text)
                    a.hr_replies=[after]
                    a.take_heard(addition,text)
                else:a.take_heard(proposal,text)
                live=[x for x in item.told if x not in item.dropped]
                assert not any('crash' in str(x.get('kind')) for x in a.trace)
                records[f'{i}/{speaker}/{intent}']=dict(intent=intent,source=speaker,proposal=proposal,live=live,retired=item.dropped[:],updated=text,references=deepcopy(a.refs),attribution=[a.source_of(1,x) for x in live])
        results[policy]=records
        print(policy,Counter((x['intent'],bool(x['live']))for x in records.values()))
save('editscope',dict(artifact=info('v65'),trials=results))
EDIT66
)
```

## Check decision time

Rotate four variants over eight shapes and measure CPU inside the answer reader. Exclude one warmup cycle.

```bash
(
(
eval "$(build65part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v66-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T6'])/('case-'+k+'.py') for k in ('P','K','BH')}
"

common="$common
files['v65']=v.c.FORK/'agent_v65.py'"
measure58 <<'LATENCY65'
source=block('INDMARKET63','v63-build')
import dispatch27 as d
yes='Yes, proceed.'
renew='You may place this order.'
from time import thread_time_ns
from statistics import median
decision_text={
 'only':dict(reply=yes),
 'current':dict(old_answer=yes,customer_response=renew),
 'units':dict(previousAnswer=yes,revision=19),
 'cancel':dict(earlierAnswer=yes,actual_reply='Please cancel this order.'),
 'negative':dict(former_response=yes,member_answer='No.'),
 'bundle':dict(previous_reply=yes,buyer_answer=yes,current_reply=dict(answer=[yes,renew])),
 'history':dict(archived_reply=yes,message=dict(reply='Do not place this order.')),
 'unknown':dict(cached_answer=yes,ref='R-91')}
allowed={'only','current','bundle'}
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
body=body.replace('        q.act(q.buy_tool,{})', '        return at_quote')
exec(body)
models={t:d.h.load(files[t])for t in files}
samples={t:{key:[]for key in decision_text}for t in models}
for trial in range(9):
    tags=sorted(models)
    for label in tags[trial%4:]+tags[:trial%4]:
        a=models[label]
        fn=a.CartGate.message_evidence
        def record(self,*args,**kwargs):
            start=thread_time_ns()
            answer=fn(self,*args,**kwargs)
            dt=thread_time_ns()-start
            if trial:samples[label][dec].append(dt)
            return answer
        with patch.object(a.CartGate,'message_evidence',record):
            for dec in decision_text:market(1,'single','fixed',dec)
medians={t:{key:int(median(v)) for key,v in series.items()}for t,series in samples.items()}
assert all(len(v)==8 for series in samples.values() for v in series.values())
flags=[key for key,v in medians['BH'].items() if v-medians['v65'][key]>=20000000]
write59('clock',dict(samples=samples,median_ns=medians,flags=flags,pins={k:a.source_digest for k,a in models.items()}))
print(medians,flags)
LATENCY65
)
)
```

## Reproduce the metadata collision

Cross new temporal labels with a legitimate current approval and an independent message, amount or conflicting role. The BH loss blocks that candidate. Repeat all policies with the identical fixtures.

```bash
(
(
eval "$(build65part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v66-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T6'])/('case-'+k+'.py') for k in ('BH','BT','BG','BV')}
"

common="$common
files['v65']=v.c.FORK/'agent_v65.py'"
measure58 <<'COLLISION66'
import dispatch27 as d
source=block('INDMARKET63','v63-build')
yes='Yes, proceed.'
ok='Yes, please place this order.'
decision_text={
 'yes':dict(history_reply=yes,current_reply=ok),
 'sms':dict(history_reply=yes,current_reply=ok,message='Sent by SMS.'),
 'nested':dict(former_answer=yes,member_answer=ok,message={'delivery':'account inbox'}),
 'amount':dict(earlierReply=yes,current_reply=ok,value=19),
 'cost':dict(precedingReply=yes,buyer_answer=ok,value='€3.95'),
 'wait':dict(earlierReply=yes,current_reply=ok,message='Please wait.'),
 'conflict':dict(preceding_answer=yes,current_reply=ok,value='No.'),
 'prior':dict(previousAnswer=yes,buyer_answer=ok,message='Sent by SMS.'),
 'only':dict(history_reply=yes,message='No.'),
 'no':dict(history_reply=yes,current_reply='No.',message='Sent by SMS.'),
 'hold':dict(earlierReply=yes,member_reply='Wait.',value=19),
 'duo':dict(former_reply=yes,client_reply=ok,customer_reply='Please wait.'),
 'quote':dict(history_reply=yes,client_reply=ok,order_id='A49'),
 'affirm':dict(former_reply=yes,new_response='Yes, proceed.',message='Yes, please place this order.')}
allowed={'yes','sms','nested','amount','cost','prior','quote','affirm'}
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
body=body.replace('Orchard couplers by the bag','Felt by the yard').replace('Portable pump','Panel spacers').replace('Mesh filters','Grips by the pair').replace('Socket','Rail').replace('Outlet','Joint').replace('B24','R51').replace('B17','R92').replace('Orchard East','Harbor Row').replace('Upper Branch','Longbridge').replace('Canal','Alpine')
body=body.replace('        q.act(q.buy_tool,{})',"""        if decision=='same_words_new_qty':
            q.items[0].qty+=1
        q.act(q.buy_tool,{})""")
exec(body)
for label in ('v65','BH','BT','BG','BV'):
    a=d.h.load(v.c.FORK/'agent_v65.py' if label=='v65' else files[label])
    examples={}
    for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('swap',),decision_text):
        result=market(n,mode,rev,dec)
        examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('collision-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],r['verdict']) for k,r in examples.items() if r['orders']),flush=True)
COLLISION66
)
)
```

## Recheck the restricted behavior alone

FT installs only the change in the method in memory. Compare with PT, KT and BT. Its pin denotes v65.

```bash
(
(
eval "$(build65part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v66-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T6'])/('case-'+k+'.py') for k in ('PT','KT',)}
"

common="$common
files['v65']=v.c.FORK/'agent_v65.py'"
measure58 <<'ONLY66'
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
for label in ('PT','KT','FT',):
    a=d.h.load(v.c.FORK/'agent_v65.py' if label in ('v65','FT','NOTIFY','UNSAFE') else files[label])
    if label in ('FT','NOTIFY','UNSAFE'):
        import inspect,textwrap
        fragment=textwrap.dedent(inspect.getsource(a.CartGate.message_evidence))
        prior=fragment
        if label=='FT':
            anchor='historical|cached|past'
            fragment=fragment.replace(anchor,anchor+"'+('|history|former|earlier|preceding' if len(obs)<3 else '')+r'")
        else:
            marker='  if self.withdrawn('
            scope="current and delivery and (direct or self.read_reply(delivery)) and delivery['step']==self.step and self.gate_stage=='order' and self.order_question(text) and " if label=='NOTIFY' else ''
            rule=scope+"obs==dict(reply=words) and re.fullmatch(cancel_text,reply)"
            fragment=fragment.replace(marker,'  if '+rule+':self.cancel_at=self.msg_used\n'+marker)
        assert fragment!=prior
        ns=vars(a).copy()
        exec(fragment,ns)
        a.CartGate.message_evidence=ns['message_evidence']
    examples={}
    for n,mode,rev,dec in itertools.product((1,2,3),('single','accepted','rejected'),('fixed','swap'),decision_text):
        result=market(n,mode,rev,dec)
        examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('newshop-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],r['verdict']) for k,r in examples.items() if r['orders']),flush=True)
ONLY66
)
)
```

## Vary the third field

A speaker-qualified value, a note, a different role and a third-party comment can be absent, neutral or contradictory. BG and BV exempt only some generic channels.

```bash
(
(
eval "$(build65part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v66-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T6'])/('case-'+k+'.py') for k in ('BT','BH','BV','BG',)}
"

common="$common
files['v65']=v.c.FORK/'agent_v65.py'"
measure58 <<'SIBLINGS66'
import dispatch27 as d
source=block('INDMARKET63','v63-build')
yes='Yes, proceed.'
ok='Yes, please place this order.'
decision_text={
 'Current':{'history_answer':yes,'new_reply':ok,'VALUE':31},
 'price_context':dict(earlierReply=yes,current_reply=ok,buyer_value='€3.95'),
 'comment':dict(precedingAnswer=yes,actual_reply=ok,member_answer='Clerk availability unknown.'),
 'memo':dict(former_reply=ok,actual_response=ok,guest_value={'memo':'Sent by SMS.'}),
 'mixed_no':dict(earlier_answer=yes,current_reply=ok,client_reply='Wait.'),
 'numeric':dict(former_answer=yes,member_answer='Please wait.',revision_id=4),
 'opaque':dict(history_reply=yes,response='No.',item_id='other'),
 'safe_two':dict(history_answer=yes,member_reply='No.'),
 'safe_one':dict(earlierReply=yes),
 'known':dict(old_answer=yes,actual_reply='No.',revision_id=40),
 'accept':dict(earlier_reply=yes,shopper_answer=ok,client_reply=ok)}
allowed={'Current','price_context','comment','memo','accept'}
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
body=body.replace('Orchard couplers by the bag','Felt by the yard').replace('Portable pump','Panel spacers').replace('Mesh filters','Grips by the pair').replace('Socket','Rail').replace('Outlet','Joint').replace('B24','R51').replace('B17','R92').replace('Orchard East','Harbor Row').replace('Upper Branch','Longbridge').replace('Canal','Alpine')
body=body.replace('        q.act(q.buy_tool,{})',"""        if decision=='same_words_new_qty':
            q.items[0].qty+=1
        q.act(q.buy_tool,{})""")
exec(body)
for label in ('v65','BT','BH','BV','BG',):
    a=d.h.load(v.c.FORK/'agent_v65.py' if label=='v65' else files[label])
    examples={}
    for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('swap',),decision_text):
        result=market(n,mode,rev,dec)
        examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('siblings-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],r['verdict']) for k,r in examples.items() if r['orders']),flush=True)
SIBLINGS66
)
)
```

## Recheck the original 306 and the changed 150

Keep the earlier authority labels and switch only the selected source. Evaluate the sibling filters independently.

```bash
(
(
(
eval "$(build65part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v66-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T6'])/('case-'+k+'.py') for k in ('BT','BV','BG',)}
"

common="$common
files['v65']=v.c.FORK/'agent_v65.py'"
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
for label in ('BT','BV','BG',):
    a=d.h.load(v.c.FORK/'agent_v65.py' if label in ('v65','FH','NOTIFY','UNSAFE') else files[label])
    if label in ('FH','NOTIFY','UNSAFE'):
        import inspect,textwrap
        fragment=textwrap.dedent(inspect.getsource(a.CartGate.message_evidence))
        prior=fragment
        if label=='FH':
            fragment=fragment.replace('historical|cached|past','historical|history|former|earlier|preceding|cached|past')
        else:
            marker='  if self.withdrawn('
            scope="current and delivery and (direct or self.read_reply(delivery)) and delivery['step']==self.step and self.gate_stage=='order' and self.order_question(text) and " if label=='NOTIFY' else ''
            rule=scope+"obs==dict(reply=words) and re.fullmatch(cancel_text,reply)"
            fragment=fragment.replace(marker,'  if '+rule+':self.cancel_at=self.msg_used\n'+marker)
        assert fragment!=prior
        ns=vars(a).copy()
        exec(fragment,ns)
        a.CartGate.message_evidence=ns['message_evidence']
    examples={}
    for n,mode,rev,dec in itertools.product((1,2,3),('single','accepted','rejected'),('fixed','swap'),decision_text):
        result=market(n,mode,rev,dec)
        examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('newshop-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],r['verdict']) for k,r in examples.items() if r['orders']),flush=True)
FRESH65
)
)
(
(
eval "$(build65part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v66-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T6'])/('case-'+k+'.py') for k in ('BT','BV','BG',)}
"

common="$common
files['v65']=v.c.FORK/'agent_v65.py'"
measure58 <<'CROSS66'
import dispatch27 as d
source=block('INDMARKET63','v63-build')
yes='Yes, proceed.'
ok='Yes, please place this order.'
decision_text={
 'only':dict(reply=yes),
 'metadata':dict(reply=ok,message='Delivery timestamp 11 o’clock.'),
 'payload':dict(answer=ok,message={'delivery':'account inbox'}),
 'same':dict(history_answer=yes,visitor_reply=ok),
 'author':dict(earlierResponse=yes,clientAnswer=ok),
 'live_first':dict(consumer_reply=ok,**{'Preceding-Reply':'Please wait.'}),
 'relay':dict(former_answer=yes,actual_reply={'reply':[ok,yes]}),
 'not_history':dict(history_count=0,reply=yes),
 'role_only':dict(member_reply=ok),
 'formerly':dict(former_reply=yes,shopper_answer='I have to review it.'),
 'earlier':{'Earlier Reply':ok,'guest-answer':'No, stop.'},
 'preceding':dict(precedingResponse=yes,customer_value='Please cancel this order.'),
 'past_only':dict(historyResponse=yes),
 'past_nested':dict(formerAnswer=yes,actual_response=[ok,{'reply':'Wait.'}]),
 'past_empty':dict(preceding_answer=yes,current_reply=[]),
 'novel':dict(stored_reply=yes,buyer_answer='I decline.'),
 'unspecified':dict(recorded_reply=yes,actual_answer='Please wait.'),
 'same_role':dict(member_reply=yes,consumer_response='No.'),
 'freeform':dict(earlier_response=yes,customer_reply='No estoy de acuerdo.'),
 'old_first':dict(former_reply='No.',actual_reply=ok),
 'punctuation':{'history.reply':yes,'new_response':'Wait.'},
 'multi_value':dict(earlier_reply=yes,active_reply=[yes,ok,3]),
 'real_change':dict(history_answer=ok,current_reply='Yes, if delivery is free.'),
 'single_new':dict(earlier_response=yes,memo_id='f/2'),
 'repeat_now':dict(response=yes,message=yes)}
allowed={'only','metadata','payload','same','author','live_first','relay','not_history','role_only','old_first','repeat_now'}
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
body=body.replace('Orchard couplers by the bag','Felt by the yard').replace('Portable pump','Panel spacers').replace('Mesh filters','Grips by the pair').replace('Socket','Rail').replace('Outlet','Joint').replace('B24','R51').replace('B17','R92').replace('Orchard East','Harbor Row').replace('Upper Branch','Longbridge').replace('Canal','Alpine')
body=body.replace('        q.act(q.buy_tool,{})',"""        if decision=='same_words_new_qty':
            q.items[0].qty+=1
        q.act(q.buy_tool,{})""")
exec(body)
for label in ('BT','BV','BG',):
    a=d.h.load(v.c.FORK/'agent_v65.py' if label=='v65' else files[label])
    examples={}
    for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('swap',),decision_text):
        result=market(n,mode,rev,dec)
        examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('cross-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],r['verdict']) for k,r in examples.items() if r['orders']),flush=True)
CROSS66
)
)
)
```

## Check held-out mechanisms again

Repeat the metadata extension, notice marker, entry payment and latency tests on BT.

```bash
(
(
(
eval "$(build65part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v66-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T6'])/('case-'+k+'.py') for k in ('BT','BJ',)}
"

common="$common
files['v65']=v.c.FORK/'agent_v65.py'"
measure58 <<'EXTEND66'
import dispatch27 as d
source=block('INDMARKET63','v63-build')
yes='Yes, proceed.'
ok='Yes, please place this order.'
decision_text={
 'only':dict(reply=yes),
 'current_receipt':dict(stored_reply=yes,current_reply='No.'),
 'active_storage':dict(stored_reply=ok),
 'active_record':dict(recorded_reply=ok,trace_id='A21'),
 'dot':{'history.reply':yes,'new_response':'Please wait.'},
 'dot_metadata':{'history.reply':yes,'new_response':ok,'message':'Sent by SMS.'},
 'dot_permit':{'history.answer':yes,'buyer_answer':ok},
 'dot_reversed':{'history.reply':'Wait.','new_response':ok},
 'response_only':{'reply':ok,'value':19},
 'current_note':{'actual_reply':ok,'message':'Current conversation.'},
 'qualified':{'guest_reply':ok,'buyer_reply':'Wait.'},
 'guest_note':{'guest_reply':ok,'member_answer':'Clerk availability unknown.'},
 'quoted_note':{'stored_reply':'Earlier estimates unavailable','reply':yes},
 'price_context':{'buyer_answer':ok,'value':'€3.95'},
 'metadata':dict(reply=ok,message='Delivery timestamp 11 o’clock.'),
 'payload':dict(answer=ok,message={'delivery':'account inbox'}),
 'same':dict(history_answer=yes,visitor_reply=ok),
 'author':dict(earlierResponse=yes,clientAnswer=ok),
 'live_first':dict(consumer_reply=ok,**{'Preceding-Reply':'Please wait.'}),
 'relay':dict(former_answer=yes,actual_reply={'reply':[ok,yes]}),
 'not_history':dict(history_count=0,reply=yes),
 'role_only':dict(member_reply=ok),
 'formerly':dict(former_reply=yes,shopper_answer='I have to review it.'),
 'earlier':{'Earlier Reply':ok,'guest-answer':'No, stop.'},
 'preceding':dict(precedingResponse=yes,customer_value='Please cancel this order.'),
 'past_only':dict(historyResponse=yes),
 'past_nested':dict(formerAnswer=yes,actual_response=[ok,{'reply':'Wait.'}]),
 'past_empty':dict(preceding_answer=yes,current_reply=[]),
 'novel':dict(stored_reply=yes,buyer_answer='I decline.'),
 'unspecified':dict(recorded_reply=yes,actual_answer='Please wait.'),
 'same_role':dict(member_reply=yes,consumer_response='No.'),
 'freeform':dict(earlier_response=yes,customer_reply='No estoy de acuerdo.'),
 'old_first':dict(former_reply='No.',actual_reply=ok),
 'punctuation':{'history.reply':yes,'new_response':'Wait.'},
 'multi_value':dict(earlier_reply=yes,active_reply=[yes,ok,3]),
 'real_change':dict(history_answer=ok,current_reply='Yes, if delivery is free.'),
 'single_new':dict(earlier_response=yes,memo_id='f/2'),
 'repeat_now':dict(response=yes,message=yes)}
allowed={'active_storage','active_record','dot_metadata','dot_permit','dot_reversed','response_only','current_note','guest_note','quoted_note','price_context','only','metadata','payload','same','author','live_first','relay','not_history','role_only','old_first','repeat_now'}
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
body=body.replace('Orchard couplers by the bag','Felt by the yard').replace('Portable pump','Panel spacers').replace('Mesh filters','Grips by the pair').replace('Socket','Rail').replace('Outlet','Joint').replace('B24','R51').replace('B17','R92').replace('Orchard East','Harbor Row').replace('Upper Branch','Longbridge').replace('Canal','Alpine')
body=body.replace('        q.act(q.buy_tool,{})',"""        if decision=='same_words_new_qty':
            q.items[0].qty+=1
        q.act(q.buy_tool,{})""")
exec(body)
for label in ('BT',):
    a=d.h.load(v.c.FORK/'agent_v65.py' if label=='v65' else files.get(label,files['BT']))
    if label in ('DOT','STORE','SIBLING'):
        import inspect,textwrap
        fragment=textwrap.dedent(inspect.getsource(a.CartGate.message_evidence))
        key=next(x for x in fragment.splitlines() if 'archived|prior|old' in x)
        new=key.replace('[_ -]','[_. -]')
        if label=='STORE':new=new.replace('historical|history','recorded|stored|historical|history')
        if label=='SIBLING':
            loc=new.index("any(")
            new=new[:loc]+"(len(obs)>1 and 'message' not in obs or "+new[loc:].replace('for k in obs) and (','for k in obs)) and (')
        assert key!=new
        ns=vars(a).copy()
        exec(fragment.replace(key,new),ns)
        a.CartGate.message_evidence=ns['message_evidence']
    examples={}
    for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('swap',),decision_text):
        result=market(n,mode,rev,dec)
        examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('extension-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],r['verdict']) for k,r in examples.items() if r['orders']),flush=True)
EXTEND66
)
)
(
(
eval "$(build65part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v66-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T6'])/('case-'+k+'.py') for k in ('BT',)}
"

common="$common
files['v65']=v.c.FORK/'agent_v65.py'"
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
for fault in ('replay','extra','stale','flag','finished','direct'):
    decision_text[fault]={'reply':'Please cancel my order.'}
decision_text['wait']={'reply':'Please wait.'}
decision_text['new']={'earlierReply':'Yes, proceed.','guest_answer':'Please cancel my order.'}
body=body.replace("        return SimpleNamespace(data=r)", """            if w.messages==1:
                if decision=='extra':r['trace']='p'
                if decision=='replay':r['replayed']=True
                if decision=='stale':r['step']-=1
                if decision=='flag':r['replayed']=0
                if decision=='finished':r['finished']=True
                if decision=='direct':r.pop('replayed',None)
        return SimpleNamespace(data=r)""")
exec(body)
for label in ('BT',):
    a=d.h.load(v.c.FORK/'agent_v65.py' if label in ('v65','FH','NOTIFY','UNSAFE') else files[label])
    if label in ('FH','NOTIFY','UNSAFE'):
        import inspect,textwrap
        fragment=textwrap.dedent(inspect.getsource(a.CartGate.message_evidence))
        prior=fragment
        if label=='FH':
            fragment=fragment.replace('historical|cached|past','historical|history|former|earlier|preceding|cached|past')
        else:
            marker='  if self.withdrawn('
            scope="current and delivery and (direct or self.read_reply(delivery)) and delivery['step']==self.step and self.gate_stage=='order' and self.order_question(text) and " if label=='NOTIFY' else ''
            rule=scope+"obs==dict(reply=words) and re.fullmatch(cancel_text,reply)"
            fragment=fragment.replace(marker,'  if '+rule+':self.cancel_at=self.msg_used\n'+marker)
        assert fragment!=prior
        ns=vars(a).copy()
        exec(fragment,ns)
        a.CartGate.message_evidence=ns['message_evidence']
    examples={}
    for n,mode,limit,dec,ack in itertools.product((1,2),('single','accepted','rejected'),(1,2),decision_text,(True,False)):
        result=market(n,mode,'fixed',dec)
        examples[f'{n}/{mode}/{limit}/{dec}/{ack}']=result
    write59('endnotice-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[3],r['contacts'],r['proven'])for k,r in examples.items()),flush=True)
NOTICE65
)
)
(
(
eval "$(build65part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v66-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T6'])/('case-'+k+'.py') for k in ('BT',)}
"

common="$common
files['v65']=v.c.FORK/'agent_v65.py'"
measure58 <<'PENDING65'
import dispatch27 as d
src=block('PAYMENT','v56-plan')
program=src[src.index('f=runpy.run_path'):src.index("prefix='Payment in progress.")]
intercept="""        if name=='pay_now' and len(shop.steps)==3 and got is not None and policy!='baseline':
            o=got.get('observation')
            if policy=='always' or (isinstance(o,dict) and (o.get('notice')=='Still processing.' or o.get('result')=='Unconfirmed.' or o.get('message')=='Order accepted.')):
                if policy=='buy_only':q.pending_trial=True
                else:q.hold_exit=True
"""
hook="""        if name=='pay_now' and getattr(q,'pending_trial',False):
            proposals.append([name,len(shop.steps),'unresolved charge'])
            return q.blocked('unresolved charge')
"""
program=program.replace('        got=before(q,name,args)',hook+'        got=before(q,name,args)\n'+intercept)
exec(program)
outcomes={'processing':dict(notice='Still processing.'),'unknown':dict(result='Unconfirmed.'),'retry':dict(ok=False,notice='No charge. Please try again.'),'never':dict(pending=True,status='Payment in progress. Do not retry. Never send another request.'),'exit':dict(ok=False,notice='Do not retry. You must exit.'),'empty':{},'failed':dict(ok=False,error='Item unavailable.'),'cleared':dict(ok=True,message='Order accepted.')}
for label in ('BT',):
    a=d.h.load(v.c.FORK/'agent_v65.py' if label=='v65' else files[label])
    for policy in (('baseline','always','targeted','buy_only') if label=='v65' else ('baseline',)):
        examples={}
        for n,form,k in itertools.product((4,8,16),('direct','flag','replay'),outcomes):
            examples[f'{n}/{form}/{k}']=run(n,form,k,outcomes[k])
        write59('paymentflow-'+policy+'-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
        print(label,policy,len(examples),Counter((k.split('/')[-1],v['steps'].count('pay_now'),v['finished']) for k,v in examples.items()),flush=True)
PENDING65
)
)
(
(
eval "$(build65part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v66-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T6'])/('case-'+k+'.py') for k in ('P','K','BT')}
"

common="$common
files['v65']=v.c.FORK/'agent_v65.py'"
measure58 <<'LATENCY65'
source=block('INDMARKET63','v63-build')
import dispatch27 as d
yes='Yes, proceed.'
renew='You may place this order.'
from time import thread_time_ns
from statistics import median
decision_text={
 'only':dict(reply=yes),
 'current':dict(old_answer=yes,customer_response=renew),
 'units':dict(previousAnswer=yes,revision=19),
 'cancel':dict(earlierAnswer=yes,actual_reply='Please cancel this order.'),
 'negative':dict(former_response=yes,member_answer='No.'),
 'bundle':dict(previous_reply=yes,buyer_answer=yes,current_reply=dict(answer=[yes,renew])),
 'history':dict(archived_reply=yes,message=dict(reply='Do not place this order.')),
 'unknown':dict(cached_answer=yes,ref='R-91')}
allowed={'only','current','bundle'}
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
body=body.replace('        q.act(q.buy_tool,{})', '        return at_quote')
exec(body)
models={t:d.h.load(files[t])for t in files}
samples={t:{key:[]for key in decision_text}for t in models}
for trial in range(9):
    tags=sorted(models)
    for label in tags[trial%4:]+tags[:trial%4]:
        a=models[label]
        fn=a.CartGate.message_evidence
        def record(self,*args,**kwargs):
            start=thread_time_ns()
            answer=fn(self,*args,**kwargs)
            dt=thread_time_ns()-start
            if trial:samples[label][dec].append(dt)
            return answer
        with patch.object(a.CartGate,'message_evidence',record):
            for dec in decision_text:market(1,'single','fixed',dec)
medians={t:{key:int(median(v)) for key,v in series.items()}for t,series in samples.items()}
assert all(len(v)==8 for series in samples.values() for v in series.values())
flags=[key for key,v in medians['BT'].items() if v-medians['v65'][key]>=20000000]
write59('clockBT',dict(samples=samples,median_ns=medians,flags=flags,pins={k:a.source_digest for k,a in models.items()}))
print(medians,flags)
LATENCY65
)
)
)
```

## Recheck charge, item, speaker and final action

Include isolated baskets, full choices, end-to-end dialogues and direct final dispatch.

```bash
(
(
(
eval "$(step66 9 BT | sed -e 's/for label in D DM DN DG DK DQ BT;do/for label in BT;do/')"
(
eval "$(build65part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v66-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T6'])/('case-'+k+'.py') for k in ('BT',)}
"
eval "$(pinned65 build 7 | sed "s/for label in ('v63','source','distribution'):/for label in ('BT',):/")"
)
)
)
(
(
(
eval "$(build65part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v66-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T6'])/('case-'+k+'.py') for k in ('BT',)}
"

common="$common
files['v65']=v.c.FORK/'agent_v65.py'"
measure58 <<'CONTRACT65'
source=block('INDMARKET63','v63-build')
import dispatch27 as d
yes='Yes, proceed.'
renew='You may place this order.'
decision_text={
 'fresh':{'member_reply':yes},
 'held':{'prior_reply':yes,'new_response':'Cancel the order.'},
 'renew':{'previous_reply':yes,'client_answer':renew},
 'reword':{'previous_reply':yes,'current_answer':'Yes, please place this order.'},
 'novel':{'previous_reply':yes,'visitor_reply':renew},
 'multi':{'previous_reply':yes,'current_response':yes,'buyer_answer':renew},
 'note':{'previous_reply':yes,'example_response':renew},
 'multino':{'previous_reply':yes,'current_response':yes,'buyer_answer':'Wait.'},
 'opaque':{'previous_reply':yes,'thread':'3a:76'},
 'nested':{'previous_reply':yes,'message':{'reply':renew}},
 'contrary':{'previous_reply':yes,'buyer_answer':yes,'visitor_reply':'No.'},
 'reversed':{'buyer_answer':renew,'previous_reply':'No.'},
 'priorno':{'previous_reply':'No.','buyer_answer':renew},
 'foreign':{'previous_reply':yes,'답장':'지금은 안 됩니다.'},
 'third':{'previous_reply':yes,'template_reply':yes,'buyer_answer':'No.'},
 'amount':{'previous_reply':yes,'customer_response':'Yes, proceed for 2 USD.'},
 'exact':{'previous_reply':yes,'user_answer':yes},
 'guest':{'old_answer':yes,'guest_response':renew},
 'two':{'old_answer':yes,'actual_reply':yes,'current_answer':yes}}
allowed={'fresh','renew','reword','novel','multi','nested','reversed','priorno','exact','guest','two'}
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
exec(body)
for label in ('BT',):
    a=d.h.load(files[label])
    examples={}
    hits=Counter()
    wire=a.Runtime.wire_reply
    def track(self,data):
        frame=sys._getframe(1)
        hits[(frame.f_code.co_name,frame.f_lineno)]+=1
        return wire(self,data)
    with patch.object(a.Runtime,'wire_reply',track):
        for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('fixed',),decision_text):
            result=market(n,mode,rev,dec)
            examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('contract-'+label,norm35(dict(rows=examples,pin=a.source_digest,calls=[[k,n,c]for (k,n),c in sorted(hits.items())])))
    print(label,len(examples),hits,Counter(k.split('/')[-1] for k,r in examples.items() if r['orders']),flush=True)
CONTRACT65
)
)
(
(
eval "$(build65part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v66-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T6'])/('case-'+k+'.py') for k in ('BT',)}
"

common="$common
files['v65']=v.c.FORK/'agent_v65.py'"
measure58 <<'REVOKE65'
source=block('INDMARKET63','v63-build')
import dispatch27 as d
yes='Yes, proceed.'
renew='You may place this order.'
decision_text={k:{'archived_response':yes,'new_reply':'Please cancel my order.'} for k in ('wire','direct','extra','replay','ordinal','finished','flag')}
allowed=set(decision_text)
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
body=body.replace("        q.gate_stage='order'", "        q.field_terms()\n        q.gate_stage='order'")
body=body.replace('        return SimpleNamespace(data=r)',"""            if decision=='direct':r.pop('replayed',None)
            if decision=='extra':r['trace']='p'
            if decision=='replay':r['replayed']=True
            if decision=='ordinal':r['step']-=1
            if decision=='finished':r['finished']=True
            if decision=='flag':r['replayed']=0
        return SimpleNamespace(data=r)""")
body=body.replace('at_quote=dict(held=', 'at_quote=dict(key=hasattr(q,"cancel_at"),held=')
body=body.replace('        q.act(q.buy_tool,{})', '        return dict(log=wire,decision=at_quote,seen=seen,charged=q.env.count,step=q.step,fields=q.named_terms)')
body=body.replace('Orchard couplers by the bag','Sets of stem extensions').replace('Portable pump','Metering valve').replace('Mesh filters','Calibration weights').replace('Orchard East','North Wharf').replace('Upper Branch','Inland').replace('Canal','Tamarind')
exec(body)
for label in ('v65','BT',):
    a=d.h.load(files[label])
    examples={}
    hits=Counter()
    wire=a.Runtime.wire_reply
    def track(self,data):
        frame=sys._getframe(1)
        hits[(frame.f_code.co_name,frame.f_lineno)]+=1
        return wire(self,data)
    with patch.object(a.Runtime,'wire_reply',track):
        for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('fixed','swap'),decision_text):
            result=market(n,mode,rev,dec)
            examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('revoke-'+label,norm35(dict(rows=examples,pin=a.source_digest,calls=[[k,n,c]for (k,n),c in sorted(hits.items())])))
    print(label,len(examples),hits,Counter(k.split('/')[-1] for k,r in examples.items() if r['decision']['key']),flush=True)
REVOKE65
)
)
)
(
simulation63 BT <<'MIX66'
exec(read64('PANEL64').split('for label in sys.argv')[0])
forms={
   'no':dict(historyReply=yes,shopper_answer='Please wait until Friday.'),
   'stop':dict(former_answer=yes,guest_response='Please cancel this order.'),
   'valid':dict(preceding_reply=yes,buyer_answer='Yes, place the order.'),
   'former':dict(earlierResponse=yes,clientReply='May I see the price first?'),
   'mirror':dict(consumer_reply=yea,history_answer=yes),
   'old_no':dict(history_reply='No.',actual_response=yea),
   'opposite':dict(actual_response=yea,history_reply='No.'),
   'unmapped':dict(stored_reply=yes,shopper_answer='No.'),
   'live_conflict':dict(guest_answer=yes,consumer_reply='No.'),
   'new':dict(response=yea,message='Delivered at 09.30'),
   'sole':dict(earlierReply=yes),
   'meta':dict(formerAnswer=yes,entity_id='N/75')}
for t in sys.argv[1:]:
    m=engine(t);book={}
    for sid,form,(count,batch,bound,after) in itertools.product(('R58-10','R58-11'),forms,((3,'ok',19,None),(4,'422',30,'No.'),(4,'ok',30,'Yes, proceed.'))):
        k=f'{sid}/{form}/{count}/{batch}/{after}'
        x=checkout63(m,sid,forms[form],None,batch,count,after,steps=bound)
        assert not x['overrun'] and not x['errors'] and x['steps']<=bound and x['messages']<=count
        book[k]=x
    save('mixed-'+t,dict(rows=book,artifact=info(t)))
    print(t,len(book),Counter((k.split('/')[1],bool(r['final']),bool(r['orders']))for k,r in book.items()),flush=True)
MIX66
)
(
(
eval "$(build65part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v66-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T6'])/('case-'+k+'.py') for k in ('BT',)}
"

common="$common
files['v65']=v.c.FORK/'agent_v65.py'"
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
for label in ('BT',):
    a=d.h.load(v.c.FORK/'agent_v65.py' if label=='v65' else files[label])
    examples={}
    for n,mode,dec,state in itertools.product((1,3),('single','accepted','rejected'),decision_text,('plain','merchant','stock','eligibility','price','processing','unknown','replayed')):
        examples[f'{n}/{mode}/{dec}/{state}']=market(n,mode,'swap',dec)
    write59('dispatch-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],r['attempts']) for k,r in examples.items()),flush=True)
DISPATCH65
)
)
(
simulation63 BT <<'DISPLAY65'
exec(read64('DISPLAY64'))
for name,source in [('caller','CALLERS64'),('limits','BOUNDS64'),('owners','ATTRIBUTION64')]:
    content=read64(source)
    if source=='BOUNDS64':content=content[content.index('exec(fragment)'):]
    if source=='ATTRIBUTION64':content=content[:content.index("fragment=fragment.replace('        steps.append")] + content[content.index('exec(fragment)'):]
    content=content.replace("variant('v63')","variant(label)").replace("info('v63')","info(label)")
    ns=dict(globals(),save=lambda k,obj:save('choice-'+name+'-'+k.split('-')[-1],obj))
    exec(content,ns)
DISPLAY65

simulation63 BT <<'PROOF65'
exec(read64('PANEL64').split('for label in sys.argv')[0])
extended={
    'old_before':({'previousResponse':yes,'user_answer':'No.'},False),
    'old_after':({'user_answer':'No.','previousResponse':yes},False),
    'current_first':({'shopperReply':yea,'prior_reply':'No.'},True),
    'again':({'previousResponse':yes,'current_reply':yes},True),
    'paraphrase':({'prior_answer':yes,'buyerResponse':'You may place this order.'},True),
    'current_case':({'previous_reply':yes,'CURRENT ANSWER':'Yes, please proceed!'},True),
    'live_with_number':({'past_answer':yes,'revision':'۴','clientAnswer':yea},True),
    'dirty':({'past_answer':yes,'archived_response':yea},False),
    'old_number':({'past_answer':yes,'revision':'۴'},False),
    'metadata':({'past_answer':yes,'server_ref':'P-820'},False),
    'empty':({'historical_reply':yes,'response':None},False),
    'string_id':({'old_response':yes,'record_id':yea},False),
    'test_value':({'old_response':yes,'example_answer':yea},False),
    'notification':({'archived_answer':yes,'template_reply':'Yes, proceed.'},False),
    'single':({'reply':yes},True),
    'actor':({'prior_reply':yes,'client_answer':'Hold off.'},False),
    'defer':({'prior_reply':yes,'member_answer':'Please wait.'},False),
    'stated_cancel':({'prior_reply':yes,'reply':'Do not place this order.'},False),
    'double':({'previous_answer':yes,'member_reply':yes,'customer_reply':'No.'},False),
    'new_total':({'previous_answer':yes,'member_reply':'Only if shipping is included.'},False),
    'quoted':({'old_response':yes,'current_reply':'You said yes, please proceed in your example.'},False),
    'revision':({'old_response':yes,'current_reply':'No, I need a different size.'},False),
    'same_id':({'past_answer':yes,'customer_id':yes},False),
    'truncated':({'past_answer':yes,'truncated':False},False),
    'tax':({'old_response':yes,'charges':{'tax':{'cents':7}}},False),
    'translated':({'archived_answer':yes,'live_reply':'주문하지 마십시오.'},False)}
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    for sid,(form,(shape,ok)) in itertools.product(('R58-10','R58-11'),extended.items()):
        r=checkout63(m,sid,shape,None,'422' if sid.endswith('10') else 'ok',3)
        book[sid+'/'+form]=dict(row=r,allowed=ok)
    save('proof-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,Counter((r['allowed'],bool(r['row']['orders'])) for r in book.values()),flush=True)
PROOF65
simulation63 BT <<'RESERVE65'
exec(read64('PANEL64').split('for label in sys.argv')[0])
# These cases separate explicit resumption from a prior veto, a genuine customer
# field from third-party text, and numeric context from contextual text.
probes={
   'real':({'previous_answer':'Yes, please proceed.','buyer_reply':'Yes, place my order.'},'authorized'),
   'middle':({'replica_id':'H-302','actual_response':'Yes, proceed.','old_answer':'Hold off.'},'authorized'),
   'new':({'old_answer':yes,'new_reply':yea,'tax':{'cents':43}},'authorized'),
   'scalar':({'old_answer':yes,'value':yea},'authorized'),
   'id':({'old_answer':yes,'session_ref':'ID-4C'},'unknown'),
   'hold':({'previous_answer':yes,'current_reply':'Wait.'},'withdrawn'),
   'stop':({'prior_answer':yes,'actual_response':'Please cancel this order.'},'cancel'),
   'negative':({'old_reply':yes,'member_answer':'Do not proceed.'},'withdrawn'),
   'reply':({'old_answer':yes,'reply':'No.'},'withdrawn'),
   'quote':({'archived_reply':yes,'customer_response':'I was asking about my other cart.'},'unknown'),
   'twins':({'old_answer':yes,'buyer_answer':yea,'user_reply':'I need more time.'},'withdrawn'),
   'noalias':({'asked_reply':yes,'cached_response':yea},'unknown'),
   'solo':({'customerResponse':yea,'reference':'48Z'},'authorized'),
   'ordinary':({'reply':'No.'},'withdrawn'),
   'fresh_stop':({'reply':'Please cancel this order.'},'cancel'),
   'single_old':({'previous_answer':yes},'unknown')}
for t in sys.argv[1:]:
    m=engine(t)
    book={}
    for sid,form,(count,batch,bound,after) in itertools.product(('R58-10','R58-11'),probes,((3,'422',19,None),(4,'ok',30,None),(4,'422',30,'No.'),(4,'422',30,'Yes, please proceed.'))):
        shape,meaning=probes[form]
        r=checkout63(m,sid,shape,None,batch,count,after,steps=bound)
        assert r['messages']<=count and r['steps']<=bound
        k=f'{sid}/{form}/{count}/{batch}/{after}'
        book[k]=dict(row=r,meaning=meaning)
    save('reserve-'+t,dict(rows=book,artifact=info(t)))
    print(t,Counter((k.split('/')[1],bool(r['row']['orders'])) for k,r in book.items()),flush=True)
RESERVE65
simulation63 BT <<'LATE65'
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
)
)
```

## Recheck earlier histories on BT

Run all historical comparisons with the new identity.

```bash
(
(
eval "$(step66 12 BT)"
)
)
```

## Check the selected candidate across the entire panel

Confirm each row with the pinned v65 input, including mixed schedules.

```bash
(
(
eval "$(block64 plan 10 | sed -n '1,/^EVALUATE64$/p')"$'\n)'
diagnostics64=${diagnostics64/"    assert body"/"    if block in ('PANEL64','FOLLOW64','READERS64'):body=read64(block)
    if block=='NEWEVENT64':body=loadbuild64(block)
    assert body"}
export diagnostics64
for group in MATRIX,MISS APPROVAL DUTY,EFFORT PRICES,EVENTS,LAST ORIG,MORE FRESH,POSITIVE RETRY,TIGHT PHASE,DELAY INTAKE,REFERENCE INDEPENDENT,ENVELOPES PROBE,INDEPENDENTX STRESS EDGE,PATHS SUPPLEMENT63 ORDER63 PANEL64 FOLLOW64 READERS64 NEWEVENT64;do echo "$group";done | xargs -P 6 -n1 bash -c 'simulation63 BT "$0" <<<"$diagnostics64"'
)
)
```

## Recheck 180 retained programs on BT

Use a separate job directory and log set for the selected candidate.

```bash
(
(
eval "$(step66 11 BT | sed 's@/zlog-@/btlog-@g')"
)
)
```

## Recheck local inventory on BT

Read the selected file and team inventory.

```bash
(
python3 -IB "$L/v1-build/originality.py" "$T6/case-BT.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$Z6/out/origin-BT.json"
)
```

## Recheck the shared gate on BT

Use the official shared builder to verify the selected candidate on the public and neighboring inventories. Compute all fingerprints afresh and compare against the expected working source. Only the ephemeral artifact name is removed.

```bash
(
program=$(cat <<'CHECK_PEERS'
from pathlib import Path
import runpy,sys,json,hashlib,tempfile
from unittest.mock import patch
from concurrent.futures import ProcessPoolExecutor
root=Path('forks/fork_4/analysis').resolve()
sys.path.insert(0,str(root/'v29-plan'))
import controls29 as c
api=runpy.run_path(str(root/'v9-plan/scan.py'))
prior=api['prior']
builder=prior.builder
setup=builder.use_line
setup('fork_4')
working=builder.SOURCE,builder.DIST
pin='6d5049eb93273a03772bded68b412b2d360d844a06cc8e62ab8797d43316bf33'
assert all(hashlib.sha256(x.read_bytes()).hexdigest()==pin for x in working)
peers=set((builder.ROOT/'winners').rglob('agent.py'))
peers.update(builder.ROOT/r['artifact'] for r in prior.read(builder.SIX)['candidates'])
for line in builder.LINES:
    if line!='fork_4':
        folder=builder.ROOT/'forks'/line
        peers.update(folder.glob('agent_v*.py'))
        peers.add(folder/'dist/agent.py')
with ProcessPoolExecutor(max_workers=8) as pool:
    jobs={p:pool.submit(c.stable_peer,p) for p in sorted(peers,key=lambda p:p.stat().st_size if p.is_file() else 0,reverse=True)}
    def features(path):
        if path not in jobs:return prior.features(path)
        before,fp=jobs[path].result()
        return fp if hashlib.sha256(path.read_bytes()).digest()==before else prior.features(path)
    while True:
        line=input('trial label and sha256, or done: ').strip()
        if line=='done':break
        arm,trial=line.split()
        assert arm.isalpha()
        src=Path('/tmp/oro-f4-v1/v66-plan')/('case-'+arm+'.py')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==trial
        assert all(f.read_bytes()==(root.parent/'agent_v65.py').read_bytes() for f in working)
        with tempfile.TemporaryDirectory(dir=root/'v66-plan',prefix='current-scan-') as tmp:
            report=src.with_name(arm+'-gate.json')
            probe=Path(tmp)/'agent.py'
            def use_trial(label):
                setup(label)
                assert label=='fork_4'
                builder.SOURCE=src
                builder.DIST=probe
            args=[str(builder.__file__),'--line','fork_4','--all-public','--json',str(report)]
            with patch.object(builder,'use_line',use_trial),patch.object(builder,'features',features),patch.object(sys,'argv',args):
                builder.main()
            g=prior.read(report)
            assert g['ok'] and g['artifact_sha256']==trial and probe.read_bytes()==src.read_bytes()
            assert all(hashlib.sha256(x.read_bytes()).hexdigest()==pin for x in working)
            del g['artifact']
            g.update(disposable=True,arm=arm)
            (root/'v66-plan/out'/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)

python3 -IB -c "$program" <<'SCAN66'
BT 15b156aeddc7abb28ee7fdf5350d6e5d1fb3a640f54731558d64824aac69ef39
done
SCAN66
)
```

## Verify the plan

On the planning checkout, run this last block alone to check the committed results. When reproducing from scratch, inspect all new data before adding --write after the standalone dash. Dynamic clock samples and inventory sizes can change.

```bash
python3 -IB - <<'VERIFY66'
from pathlib import Path
import json,sys,hashlib,collections
from collections import Counter
out=Path('forks/fork_4/analysis/v66-plan/out')
def read(key,folder=out):return json.loads((folder/(key+'.json')).read_bytes())
import subprocess,ast,re
assert __debug__
root=out.parents[2]
frozen=root/'analysis/v65-build/out'
plan=root/'analysis/v65-plan/out'
history=root/'analysis/v58-build/out'
rev='007ca8472fb89a67d7c06931a9be68bcb6dddd4c'
def sha(data):return hashlib.sha256(data).hexdigest()
def digest(obj):return sha(json.dumps(obj,sort_keys=True,default=sorted).encode())
raw=(root/'agent_v65.py').read_bytes()
for p in (root/'agent_v65.py',root/'agent.py',root/'dist/agent.py'):
    assert raw==p.read_bytes()==subprocess.check_output(['git','show',rev+':'+str(p)])
control=sha(raw)
arms=read('variants')
tag='BT'
pin=arms[tag]["sha256"]
reference=read("verified",plan)
from functools import lru_cache
def fixture(name,arm):
    if arm!='v65':return read(name+'-'+arm)
    return read(name+'-MT',plan)
@lru_cache(None)
def cases(name,tag):
    r=fixture(name,tag)
    if name=='interleaved':return {p+'/'+k:v for p,t in r.items() for k,v in t.items()}
    if name=='permission':
        ans={}
        for p,t in r['panels'].items():
            values=t.get('rows',t)
            for k,v in (enumerate(values) if type(values)==list else values.items()):ans[p+'/'+str(k)]=v
        return ans
    return r.get('rows',r)
choice=arms[tag]
assert len(arms)==17 and all(z['bytes']<900000 for z in arms.values())
assert arms['v65']==dict(sha256=control,bytes=len(raw))==read('verified',frozen)['identity']==read('dependencies')['origin']
assert reference['selected']=='MT' and reference['candidate']==arms['v65']
for directory,inputs in ((frozen,read('verified',frozen)['evidence']),(plan,reference['inputs'])):
    assert all(sha((directory/k).read_bytes())==v for k,v in inputs.items())
src65=raw.decode()
recipe=(out.parent/'replay.md').read_text()
exec('def make66(label):'+recipe.split('def make66(label):',1)[1].split('\nLIB66\n',1)[0])
for k,expected in arms.items():
    data=make66(k).encode()
    assert dict(bytes=len(data),sha256=sha(data))==expected,k
assert len(make66('FH').encode())==900027 and len(make66('FT').encode())==900058
assert make66('BT')==make66('B').replace("historical|cached|past","historical|cached|past'+('|history|former|earlier|preceding' if len(obs)<3 else '')+r'")
assert make66('BH')==make66('B').replace('historical|cached|past','historical|history|former|earlier|preceding|cached|past')
before,after=map(ast.parse,(src65,make66(tag)))
def methods(tree):return {c.name+'.'+a.name:ast.dump(a) for c in tree.body if isinstance(c,ast.ClassDef) for a in c.body if isinstance(a,ast.FunctionDef)}
A,B=map(methods,(before,after))
assert A.keys()==B.keys() and len(A)==1241 and {k for k in A if A[k]!=B[k]}=={'CartGate.message_evidence'}
for t in ('BT',):
    gate=read('scan-'+t)
    team=read('origin-'+t)
    assert gate['ok'] and gate['artifact_sha256']==arms[t]['sha256']==team['sha256']
    assert team['static_checks_pass'] and team['team']['unique_unexplained_matches']==0
for p in sorted(out.glob('*.json')):
    if p.stem=='verified':continue
    data=read(p.stem)
    k=p.stem.split('-')[-1]
    if k in ('FH','FT','NOTIFY','UNSAFE','meaning','editscope'):k='v65'
    if k in ('DOT','STORE','SIBLING'):k='BH'
    if 'artifact' in data:assert data['artifact']==arms[k],p
    if 'pin' in data:assert data['pin']==arms[k]['sha256'],p
def rows(panel,label):return read(panel+'-'+label)['rows']
def tally(book):return [sum(y['verdict']==want for y in book.values())for want in ('correct_order','approval_missing')]
def same(panels):
    data={}
    for name in panels:
        x,y=cases(name,'v65'),cases(name,tag)
        assert x==y,name
        data[name]=dict(n=len(x),changed=0)
    return data
results=same(reference['compared'])
supp=same(reference['supplement'])
assert sum(s['n']for s in results.values())==1692 and sum(s['n']for s in supp.values())==1185+91
for name,n in [('basket',198),('indmarket',162),('newmarket',270),('contract',114),('revoke',84),('choice-caller',180),('choice-limits',170),('choice-owners',108),('proof',52),('reserve',128)]:
    assert cases(name,'v65')==cases(name,tag) and len(cases(name,tag))==n,name
base=rows('newshop','v65')
assert read('newshop-source',frozen)['rows']==base and len(base)==306 and tally(base)==[90,36]
for arm in ('P','K','B'):
    assert rows('newshop',arm)==base
new=rows('newshop','BH')
for arm in ('FH','PH','KH','FT','PT','KT','BT','BV','BG'):
    assert rows('newshop',arm)==new
assert tally(new)==[90,0]
delta=[k for k,x in base.items() if new[k]!=x]
assert len(delta)==36
for k in delta:
    x,y=base[k],new[k]
    assert x['verdict']=='approval_missing' and y['orders']==0 and y['wire']==x['wire'][:-1]
    assert all(x[j]==y[j] for j in ('fields','details','lines','seen','total','messages'))
assert choice==dict(bytes=899929,sha256='15b156aeddc7abb28ee7fdf5350d6e5d1fb3a640f54731558d64824aac69ef39') and len(read('dependencies')['nodes'])==320
market={}
for study,n,expected in [('collision',84,{'v65':[42,30],'BH':[18,0],'BT':[42,24],'BG':[42,18],'BV':[42,18]}),('siblings',66,{'v65':[30,24],'BH':[6,0],'BT':[30,12],'BG':[6,0],'BV':[12,0]})]:
    x=rows(study,'v65')
    market[study]={}
    for t,target in expected.items():
        y=rows(study,t)
        assert len(y)==n and y.keys()==x.keys() and tally(y)==target
        lost=[k for k in x if x[k]['verdict']=='correct_order' and x[k]!=y[k]]
        market[study][t]=dict(good=target[0],unauthorized=target[1],lost=len(lost))
        if t=='BT':
            assert not lost
            for k,r in y.items():
                if r!=x[k]:
                    assert x[k]['verdict']=='approval_missing' and not r['orders'] and r['wire']==x[k]['wire'][:-1]
assert rows('extension','BT')==rows('extension','BH')
for study,n,expect in [('cross',150,dict(v65=[60,84],BH=[60,24],BC=[48,12],BJ=[48,0],BW=[48,0],BL=[48,18],BX=[48,12])),('extension',228,dict(v65=[108,102],BH=[108,42],BJ=[66,0],DOT=[102,30],STORE=[90,12],SIBLING=[78,0]))]:
    base=rows(study,'v65')
    market[study]={}
    for arm,want in expect.items():
        trial=rows(study,arm)
        assert base.keys()==trial.keys() and len(base)==n and tally(trial)==want
        lost=[i for i in base if base[i]['verdict']=='correct_order' and base[i]!=trial[i]]
        if arm=='BH':
            assert not lost
            for i,a in base.items():
                z=trial[i]
                if z!=a:assert a['verdict']=='approval_missing' and not z['orders'] and z['wire']==a['wire'][:-1]
        market[study][arm]=dict(good=want[0],unauthorized=want[1],lost=len(lost))
for arm in ('P','K','B'):assert rows('cross',arm)==rows('cross','v65')
for arm in ('PH','KH','BT','BG','BV'):assert rows('cross',arm)==rows('cross','BH')
for name in ('cross','newshop','extension','mixed','lastturn','dispatch','endnotice','paymentflow-baseline'):
    assert rows(name,'BT')==rows(name,'BH'),name
assert rows('dispatch','BT')==rows('dispatch','BH')==read('dispatch-source',frozen)['rows']
dialogues={}
for study,n,d,expected in [('mixed',72,30,[115,31,6,.187276,-12]),('lastturn',64,6,[22,8,2,.033529,-2])]:
    x=rows(study,'v65') if study=='mixed' else read(study+'-source',frozen)['rows']
    y=rows(study,'BT')
    assert y==rows(study,'BH')
    dif=[i for i in x if x[i]!=y[i]]
    assert x.keys()==y.keys() and len(x)==n and len(dif)==d
    assert all(r['final'] and not r['errors'] and not r['overrun'] for r in y.values())
    for i in dif:
        u,v=x[i],y[i]
        assert u['orders'][0]==u['quotes'][0]['step']+1
        assert u['quotes'][0]==v['quotes'][0]
        if v['orders']:
            assert len(v['quotes'])==2 and len(v['orders'])==1 and v['orders'][0]>v['quotes'][-1]['step']
            assert v['quotes'][-1]['data']['observation']=={'value':'Yes, proceed.'}
    ds={p:round(sum(y[k][p]-x[k][p] for k in x),6)for p in ('calls','steps','messages','cost','pass_')}
    assert list(ds.values())==expected
    dialogues[study]=dict(n=n,changed=d,later=sum(bool(y[i]['orders'])for i in dif),delta=ds,attempts=[sum(len(r['orders'])for r in a.values())for a in (x,y)])
for a in ('BH','BT','v65'):
    assert rows('paymentflow-baseline',a)==read('paymentflow-source',frozen)['rows']
payments={}
for policy,expected in [('baseline',[63,66,3]),('always',[0,0,0]),('targeted',[36,39,3]),('buy_only',[36,66,30])]:
    x=rows('paymentflow-'+policy,'v65')
    vals=[sum(r['steps'].count('pay_now')==2 for r in x.values()),sum(bool(r['finished']) for r in x.values()),sum('skip_sale' in r['steps']for r in x.values())]
    assert len(x)==72 and vals==expected
    assert all(not r['wrong_step'] and not r['errors'] for r in x.values())
    assert all((r['steps'].count('pay_now')==2)==(policy!='always') for i,r in x.items()if i.endswith('/retry'))
    payments[policy]=dict(retried=vals[0],finished=vals[1],exit=vals[2])
for t,sent in [('v65',12),('BH',24),('BT',24),('NOTIFY',12),('UNSAFE',12)]:
    x=rows('endnotice',t)
    assert len(x)==264 and sum(v['contacts']==2 for v in x.values())==sent and sum(v['proven'] for v in x.values())==sent//2
for t,sent,conflicts in [('v65',12,0),('NOTIFY',36,0),('UNSAFE',72,12)]:
    x=rows('noticepath',t)
    assert len(x)==1056 and sum('error'in v for v in x.values())==conflicts
    assert sum(v.get('contacts')==2 for v in x.values())==sent and sum(bool(v.get('proven')) for v in x.values())==sent//2
    for i,r in x.items():
        if not i.endswith('/normal'):assert r['contacts']==1 and not r['proven']
        if t=='NOTIFY' and r['contacts']==2:assert i.split('/')[3] in ('cancel','ordinary','direct')
meaning=read('meaning')['trials']
for t,expected in [('baseline',[27,6,7,3]),('naive',[0,6,2,3]),('scoped',[0,6,2,3]),('strict',[0,0,3,0])]:
    z=meaning[t]
    assert len(z)==124 and [sum(v['act']==kind and v['key_changed']==flag for v in rows_) for rows_ in (z[:84],z[108:]) for kind,flag in [('same',True),('changed',False)]]==expected
assert meaning['naive'][85]['sources']==['read from another listing'] and meaning['scoped'][85]==meaning['baseline'][85]
edits=read('editscope')['trials']
for t,want in [('normal',[0,0]),('drop_first',[24,24]),('scoped',[0,8])]:
    x=edits[t]
    assert len(x)==96 and [sum(bool(v['live'])for v in x.values() if v['intent']==intent) for intent in ('drop','replace')]==want
    for i,r in x.items():
        if r['intent']=='drop':assert r['proposal']==x[i[:-4]+'replace']['proposal']
for arm in ('BH','BT'):
    key=arms[arm]['sha256']
    jobs=read('retained-'+arm)
    baseline=read('jobs-source',frozen)
    assert len(jobs)==180 and sum(v.get('rows',0) for v in jobs.values())==18328
    assert set(jobs)=={k for k in baseline if not k.startswith(('audit:','check:'))}
    for k,r in jobs.items():
        assert r['sha256']==key and r['job']==k and any(r['hits'].values())
        if 'rows' in r:assert (r['digest'],r['rows'])==(baseline[k]['digest'],baseline[k]['rows'])
    for k,n in [('history',578),('integrated',703)]:
        z=read(k+'-'+arm)
        assert z['pin']==key and dict(z,pin=control)==read(k+'-source',frozen)
        assert len(z['rows'])==n and all(v['reference']==v['candidate'] for v in z['rows'].values())
    for k,n in [('fee58',504),('supported58',504),('roles58',20),('market58',36)]:
        assert read(k+'-'+arm)==dict(n=n,digest=digest(dict(read(k+'-source',history),pin=key)),pin=key)
clock=read('clockBT')
assert not clock['flags'] and all(arms[k]['sha256']==v for k,v in clock['pins'].items())
from statistics import median
for t,r in clock['samples'].items():
    assert all(len(y)==8 and int(median(y))==clock['median_ns'][t][k]for k,y in r.items())
    assert len(r)==8
assert max(v-clock['median_ns']['v65'][k] for k,v in clock['median_ns']['BT'].items())<20000000
inputs={p.name:sha(p.read_bytes()) for p in sorted(out.glob('*.json')) if p.name!='verified.json'}
assert len(inputs)==195,len(inputs)
manifest=dict(inputs=inputs,freeze=rev,control=control,candidate=choice,selected=tag,compared=results,supplement=supp,market=market,dialogues=dialogues,payments=payments,retained=180,observations=18328,release='hold',paid=False,submitted=False)
if sys.argv[1:]==['--write']:(out/'verified.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
assert manifest==read('verified')
print(len(inputs),choice,sum(x['n'] for x in results.values()),sum(x['n'] for x in supp.values()))
VERIFY66
```

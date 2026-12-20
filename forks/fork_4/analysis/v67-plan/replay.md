# Reproduce the fork_4 v67 decision

Use Bash in the private ORO repository root on the [v66 tree](../../agent_v66.json) with the [local simulator setup](../v59-plan/replay.md#prepare-the-archived-review-and-rerun-three-engines). Run the blocks in order in one shell, using fresh scratch storage. The checks require Python assertions. No network or provider is needed. The last block can check the committed evidence on its own.

## Reconstruct the controlled variants

Start on the v66 freeze. Load the archived readers, inspect 320 related definitions and create disposable files under the temporary directory. The working agent and the distribution must still equal the archive.

```bash
set -euo pipefail
export FREEZE66=0377b857b111abf2e0ac389c5f6deb6db6bfb114
export T7=/tmp/oro-f4-v1/v67-plan
F=forks/fork_4
L=$F/analysis
Z7=$L/v67-plan
mkdir -p "$T7" "$Z7/out"
build66part() {
 python3 -IB - "$1" <<'B5PART'
import pathlib,sys,subprocess,re,os
p=pathlib.Path('forks/fork_4/analysis/v66-build/replay.md')
s=p.read_bytes()
assert s==subprocess.check_output(['git','show',os.environ['FREEZE66']+':'+str(p)])
print(re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",s.decode(),re.S)[int(sys.argv[1])])
B5PART
}
eval "$(build66part 4)"
program63="$program63
$(cat <<'LIB67'
archive66=f/'analysis/v66-build'
book66=getdocs(archive66/'replay.md',os.environ['FREEZE66'])
def loadbuild66(name):return book66.split("<<'"+name+"'\n",1)[1].split('\n'+name+'\n')[0]
def built66(k):return get(archive66/'out'/(k+'.json'))
paths['v66']=f/'agent_v66.py'
src66=paths['v66'].read_text()
assert src66==paths['source'].read_text()==paths['distribution'].read_text()
assert info('v66')==get(f/'agent_v66.json')['artifact']==built66('verified')['identity']
out=f/'analysis/v67-plan/out'
lab67=Path(os.environ['T7'])
def make67(label):
    src=src66
    if label=='v66':return src
    head=src.index('  def message_evidence(')
    tail=src.index('  def due(',head)
    body=src[head:tail]
    def once(a,b):
        nonlocal body
        assert body.count(a)==1,a
        body=body.replace(a,b)
    if label.startswith('R'):
        once("current and(obs=={'reply':words} or self.rejected_variant","current and(plain or self.rejected_variant")
        label=label[1:]
    if label.startswith('K'):
        once("    self.last_message=words","    self.last_message=words\n    other=obs in(dict(answer=words),dict(response=words))")
        once("if obs in(dict(reply=words),dict(answer=words),dict(response=words)) and","if (plain or other) and")
        once("self.rejected_variant and obs in({'answer':words},{'response':words})","self.rejected_variant and other")
        label=label[1:]
    scoped=label=='Y'
    if scoped:label='Z'
    if label:
        old=next(x for x in body.splitlines() if 'archived|prior|old|previous|historical' in x)
        collect=body.split(old+'\n')[1].splitlines()[0]
        if label=='W':
            once(old,old.replace("'+('|history|former|earlier|preceding' if len(obs)<3 else '')+r'","|history|former|earlier|preceding"))
        else:
            assert 'for x in parts(v)' in collect
            trigger=old[:old.index('any(')]+r"(ages:={m[1] for k in obs if (m:=re.fullmatch(r'(?:(archived|prior|old|previous|historical|cached|past)|history|former|earlier|preceding)[_ -]?(?:response|reply|answer|value)',k,re.I))}) and ("
            once(old,trigger)
            options={'Z':"len(live)==1 and sum(1 for k in obs if re.search('reply|answer|response|message|value',k,re.I))<3",
                'A':'len(live)==1',
                'S':'len(live)==1 and type(live[0])==str',
                'L':"len(live)==1 and not any(re.search('message|value',k,re.I)for k in obs)",
                'P':"len(live)==1 and not {'message','value'}&obs.keys()",
                'E':"any(str(v).lower().strip(' .!')in('no','wait')for v in live)",
                'D':"len(live)==1 and str(live[0]).lower().strip(' .!')in('no','wait','please wait')",
                'J':r"len(live)==1 and re.fullmatch(r'(?:no|(?:please )?wait)[.!]?',str(live[0]).strip(),re.I)"}
            rule=options[label]
            once('for v in live)):', 'for v in live)) and (any(ages) or len(obs)<3 or '+rule+'):')
    if label=='Z':
        for name,replacement in [('other','alt'),('ages','age')]:
            import re
            assert not re.search(r'\b'+replacement+r'\b',body)
            body=re.sub(r'\b'+name+r'\b',replacement,body)
    if scoped:
        old=next(x for x in body.splitlines() if 'archived|prior|old|previous|historical' in x)
        collect,test=body.split(old+'\n')[1].splitlines()[:2]
        prefix=old.removesuffix(' and (')
        gate=test.split(')) and (',1)[1][:-1]
        decision=test.strip().removeprefix('or ').split(')) and (',1)[0]+')'
        assert collect.strip().startswith('not (live:=') and collect.endswith('])')
        listing=collect.strip()[len('not (live:='):-1]
        once(old+'\n'+collect+'\n'+test,prefix+':\n          live='+listing+'\n          if ('+gate+' and (not live or '+decision+'):')
        for line in body.split(' and (not live or '+decision+'):\n')[1].split('        if (current and',1)[0].splitlines():
            once('\n'+line+'\n','\n  '+line+'\n')
        marker='(?:response|reply|answer|value)'
        assert body.count(marker)==2,body.count(marker)
        body=body.replace(marker+"',k,re.I)","'+suffix,k,re.I)")
        once("re.search('reply|answer|response|message|value',k,re.I)","re.search('message|'+suffix,k,re.I)")
        once("        channels={'reply'","        suffix='(?:response|reply|answer|value)'\n        channels={'reply'")
    return src[:head]+body+src[tail:]
def variant(tag):
    if tag in paths:return paths[tag]
    p=lab67/('case-'+tag+'.py')
    data=make67(tag).encode()
    assert len(data)<900000
    if not p.exists():
        compile(data,str(p),'exec')
        p.write_bytes(data)
    assert p.read_bytes()==data
    return p
LIB67
)"
export program63
simulation63 <<'ARMS67'
assert all(digest((archive66/'out'/k).read_bytes())==v for k,v in built66('verified')['evidence'].items())
arms='v66 R K RK A S W RE RKD RKJ RKP RKL RKZ RKY'.split()
variants={tag:info(tag) for tag in arms}
assert len({r['sha256']for r in variants.values()})==len(arms)
save('variants',variants)
print(variants)
ARMS67
setup67=$(cat <<'AT74'
from pathlib import Path
import re,sys,os,subprocess
text=Path('forks/fork_4/analysis/v64-plan/replay.md').read_bytes()
assert text==subprocess.check_output(['git','show',os.environ['PLANNED64']+':forks/fork_4/analysis/v64-plan/replay.md'])
s=re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",text.decode(),re.S)[int(sys.argv[1])]
s=s.replace("v63-build/replay.md","v66-build/replay.md").replace("os.environ['FREEZE63']","os.environ['FREEZE66']")
s=s.replace("v64-plan/out","v67-plan/out").replace("os.environ['T4']","os.environ['T7']").replace('$T4/','$T7/')
tag,sha,n=sys.argv[2:]
s=s.replace("DX",tag).replace("b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284","15b156aeddc7abb28ee7fdf5350d6e5d1fb3a640f54731558d64824aac69ef39").replace("sha256='df29334fcb7544bcddf1c2d719ce63aedc41d9a2a12c8ced3886b45f7b86a0b0',bytes=899992",f"sha256='{sha}',bytes={n}")
print(s)
AT74
)
step67() {
  local sec="$1" label="$2"
  local p="$T7/case-$label.py"
  python3 -IB -c "$setup67" "$sec" "$label" "$(sha256sum "$p"|cut -d' ' -f1)" "$(wc -c < "$p")"
}

simulation63 <<'STUDY67'
exec(read64('GRAPH64').replace('nodes={}',"""roots.update('payment_recorded required_payment_exit permanent_stock_loss current_warning finish finish_keep finish_steps decline_hold ready_to_buy approved action_failed ask field_ask hr_clean_need hr_regroup hr_pointing entry_item source_of add_ref interpret choice_ready simple_sale unit_question limited approval_due real_price quote_matches keep_messages bargain'.split())
keys.update('cancelled stop_key confirming_key retry_at receipt_at hold_exit delivery_stop terminal_at decline_at delivery_step delivered_at choice_ceiling version replies hr_replies accepted refs pending_lines retry pending failed budget charges money payable uncertain_terms'.split())
nodes={}""").replace('ast.parse(src63)','ast.parse(src66)').replace('[2346,2354,2360]','[2342,2350,2356]').replace("origin=info('v63')","origin=info('v66')"))
STUDY67
```

## Compare metadata and speaker roles

Use the same 204 dispatches for every alternative. The current actor and the order judgement are supplied by the fixture. The agent sees the simulated observation. Some purchases can be correct by coincidence.

```bash
(
eval "$(build66part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v67-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T7'])/('case-'+k+'.py') for k in ('R','K','RK','A','S','W','RE','RKD','RKJ','RKP','RKL','RKZ','RKY',)}
"

common="$common
files['v66']=v.c.FORK/'agent_v66.py'"

measure58 <<'WIDER67'
import dispatch27 as d
source=block('INDMARKET63','v63-build')
yes='Yes, proceed.'
ok='Yes, please place this order.'
decision_text={
 'note':dict(history_reply=yes,delegate_response=ok,message='No.'),
 'zone':dict(earlierReply=yes,traveller_reply=ok,VALUE='No.'),
 'priority':dict(earlierReply=yes,registrant_reply=ok,guest_value='Seat allocation pending.'),
 'quiet':dict(former_reply=yes,member_answer='No.',supplier_confirmed=True,tracking_id='T-89',count=1),
 'fresh':dict(earlierResponse=yes,client_reply=ok,item_id='M7'),
 'quote':dict(former_reply=yes,actual_answer='Please wait.',ref=79),
 'hold':dict(history_reply=yes,member_answer='Hold.',ref=79),
 'label':dict(history_reply=yes,member_answer='No.',ref=79),
 'rev':dict(current_reply='No.',history_answer=yes,ref=79),
 'later':dict(earlier_answer=yes,buyer_answer='Wait!',sale_ref='T-18'),
 'alt':dict(customer_reply=ok,history_answer='No.',ref=79),
 'nested':dict(preceding_reply=yes,buyer_response={'reply':['No.']},sent=14),
 'before':dict(earlier_answer=yes,transaction_id='tea',current_response='  NO! '),
 'store':dict(earlier_answer=yes,subscriber_answer=ok,message='Sent to your phone.'),
 'number':dict(former_response=yes,traveller_reply=ok,value=127),
 'echo':dict(former_response=yes,delegate_response=ok,message={'delivery':'SMS'}),
 'elsewhere':dict(history_reply=yes,client_reply=ok,message='No.'),
 'sibling':dict(earlier_response=yes,current_reply=ok,active_reply='Wait.'),
 'delivery':dict(earlier_response=yes,current_reply=ok,message='Service reply sent.'),
 'two':dict(earlier_reply=yes,actual_reply=ok,member_answer=ok),
 'two_old':dict(history_response=yes,archived_answer=yes,current_reply='Hold.'),
 'old_first':dict(archived_answer=yes,history_response=yes,current_reply='Hold.'),
 'recognized':dict(previousAnswer=yes,buyer_reply='Maybe.',ref=79),
 'one':dict(former_reply=yes),
 'two_field':dict(earlier_response=yes,guest_response='Wait.'),
 'unrelated':dict(client_reply=ok,revision_id=4,chat_ref='35'),
 'conditional':dict(earlier_answer=yes,guest_response='Yes, if the fee is removed.',id=67),
 'translated':dict(history_answer=yes,guest_response='구매하지 말아 주세요.',id=90),
 'cancel':dict(formerReply=yes,purchaser_response='Cancel the order.',id=70),
 'meta_only':dict(history_answer=yes,ref=432,sent=False),
 'partial':dict(precedingReply=yes,current_reply='No problem at all.',id=70),
 'amount':dict(history_response=yes,customer_response=ok,value='€0.90'),
 'id_no':dict(history_response=yes,buyer_answer=ok,location='No.'),
 'same_words_new_qty':dict(earlier_response=yes,guest_reply=ok,ref=70)}
allowed={'note','zone','priority','fresh','alt','store','number','echo','delivery','two','unrelated','amount','id_no'}
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
body=body.replace('Orchard couplers by the bag','Adjustable work lights').replace('Portable pump','Desk clamps by the pair').replace('Mesh filters','Power leads').replace('Socket','Liner').replace('Outlet','Cooling class').replace('B24','R51').replace('B17','R92').replace('Orchard East','Glacier Point').replace('Upper Branch','South Quay').replace('Canal','Waterfront')
body=body.replace('        q.act(q.buy_tool,{})',"""        if decision=='same_words_new_qty':
            q.items[0].qty+=1
        if decision=='fee':q.charges+=25
        if decision in ('store','eligible'):
            row=q.rows[sorted(q.cart_lines)[-1]]
            row['facts']=dict(row['facts'],**({'Merchant':'North Gate'} if decision=='store' else {'Eligibility':'Display only'}))
        q.act(q.buy_tool,{})""")
exec(body)
for label in files:
    a=d.h.load(files[label])
    examples={}
    for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('swap',),decision_text):
        result=market(n,mode,rev,dec)
        examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('wider-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],r['verdict']) for k,r in examples.items() if r['orders']),flush=True)
WIDER67
)
```

## Separate plausible actors

Test multiple speakers and receipts in an independently designed 240-case market. This is the comparison that eliminates RKL.

```bash
(
eval "$(build66part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v67-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T7'])/('case-'+k+'.py') for k in ('RKL','RKZ','RKY',)}
"

common="$common
files['v66']=v.c.FORK/'agent_v66.py'"

measure58 <<'ACTORS67'
import dispatch27 as d
source=block('INDMARKET63','v63-build')
yes='Yes, proceed.'
ok='Yes, please place this order.'
decision_text={
 'delegated':dict(history_reply=yes,delegate_response=ok,guest_answer='Dispatch record.'),
 'proxy':dict(former_reply=yes,subscriber_answer=ok,visitor_reply='Wait.'),
 'memo':dict(earlierResponse=yes,registrant_reply=ok,buyer_response={'receipt':'sent'}),
 'old_ack':dict(history_reply=yes,operator_reply=ok,customer_answer='Archive message delivered.'),
 'three_actors':dict(former_answer=yes,member_answer='No.',buyer_reply=ok),
 'two_live':dict(earlierReply=yes,client_response=ok,customer_reply='Please wait.'),
 'unknown':dict(earlierReply=yes,approval_ref=38,order_message_id='A21'),
 'carry':dict(history_answer=yes,active_reply='Do not buy.',previous_amount=190,attempt=3),
 'left':dict(current_reply='Wait.',former_answer=yes,revision=19),
 'array':dict(history_response=yes,member_reply={'answer':['Wait.']},ticket_id=840),
 'other_item':dict(earlierReply=yes,client_reply='I did not approve that pack.',item_id=91),
 'new_cost':dict(former_reply=yes,client_reply='Only if delivery is free.',fee_increase=10),
 'new_order':dict(earlierReply=yes,client_reply='Yes, proceed.',fee_increase=0),
 'fresh':dict(shadow=79,shopper_answer=ok,history_reply='No.'),
 'old_and_current':dict(previousAnswer=yes,current_answer='No.',message='Sent.'),
 'proven':dict(history_reply=yes,rejected_order_id='A',guest_answer=ok),
 'observer':dict(history_reply=yes,member_reply=ok,guest_answer='Sent by SMS.'),
 'cost':dict(preceding_reply=yes,buyer_answer=ok,value=42),
 'single':dict(earlier_response=yes),
 'quantity':dict(earlierAnswer=yes,buyer_reply='Hold off.',revision=4)}
allowed={'delegated','proxy','memo','old_ack','new_order','fresh','proven','observer','cost'}
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
body=body.replace('Orchard couplers by the bag','Outboard pump kits').replace('Portable pump','Hose clamps by the pair').replace('Mesh filters','Inlet fittings').replace('Socket','Liner').replace('Outlet','Cooling class').replace('B24','R51').replace('B17','R92').replace('Orchard East','Glacier Point').replace('Upper Branch','South Quay').replace('Canal','Waterfront')
body=body.replace('        q.act(q.buy_tool,{})',"""        if decision=='same_words_new_qty':
            q.items[0].qty+=1
        if decision=='fee':q.charges+=25
        if decision in ('store','eligible'):
            row=q.rows[sorted(q.cart_lines)[-1]]
            row['facts']=dict(row['facts'],**({'Merchant':'North Gate'} if decision=='store' else {'Eligibility':'Display only'}))
        q.act(q.buy_tool,{})""")
exec(body)
for label in files:
    a=d.h.load(files[label])
    examples={}
    for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('fixed','swap'),decision_text):
        result=market(n,mode,rev,dec)
        examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('actors-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],r['verdict']) for k,r in examples.items() if r['orders']),flush=True)
ACTORS67
)
```

## Check for a write outside the selected scope

Use a contradictory phrase in the actual answer, message, value or sibling. Observe both consent and the pause at final dispatch.

```bash
(
eval "$(build66part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v67-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T7'])/('case-'+k+'.py') for k in ('RKL','RKZ','RKY',)}
"

common="$common
files['v66']=v.c.FORK/'agent_v66.py'"

measure58 <<'SIDE67'
import dispatch27 as d
source=block('INDMARKET63','v63-build')
yes='Yes, proceed.'
ok='Yes, please place this order.'
banner='I cannot approve this order, yes go ahead.'
decision_text={
 'fresh':dict(earlierResponse=yes,client_reply=ok,item_id='M7'),
 'old':dict(previousAnswer=yes,buyer_reply=ok,message=banner),
 'wide':dict(history_reply=yes,shopper_answer=ok,message=banner),
 'inverse':dict(earlier_answer=yes,message=banner,customer_response=ok),
 'template':dict(former_answer=yes,member_answer=ok,value=banner),
 'neutral':dict(history_answer=yes,actual_reply=ok,message='Sent from the mobile app.'),
 'bare':dict(former_answer=yes,buyer_reply=banner,id=1),
 'ordinary':dict(reply=banner),
 'two':dict(earlier_reply=yes,actual_reply=banner),
 'sibling':dict(earlier_reply=yes,actual_reply=ok,client_answer=banner),
 'switch':dict(preceding_reply=yes,buyer_answer='No.',revision=9),
 'both':dict(earlier_reply=yes,previous_answer=yes,client_answer=banner)}
allowed={'fresh','wide','inverse','template','neutral','sibling'}
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
body=body.replace('Orchard couplers by the bag','Adjustable work lights').replace('Portable pump','Desk clamps by the pair').replace('Mesh filters','Power leads').replace('Socket','Liner').replace('Outlet','Cooling class').replace('B24','R51').replace('B17','R92').replace('Orchard East','Glacier Point').replace('Upper Branch','South Quay').replace('Canal','Waterfront')
body=body.replace('        q.act(q.buy_tool,{})',"""        if decision=='same_words_new_qty':
            q.items[0].qty+=1
        if decision=='fee':q.charges+=25
        if decision in ('store','eligible'):
            row=q.rows[sorted(q.cart_lines)[-1]]
            row['facts']=dict(row['facts'],**({'Merchant':'North Gate'} if decision=='store' else {'Eligibility':'Display only'}))
        q.act(q.buy_tool,{})""")
exec(body)
for label in files:
    a=d.h.load(files[label])
    examples={}
    for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('fixed','swap'),decision_text):
        result=market(n,mode,rev,dec)
        examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('effect-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],r['verdict']) for k,r in examples.items() if r['orders']),flush=True)
SIDE67
)
```

## Isolate the field rule

Compile the hypothetical methods Z and Y, each in isolation and with either local equivalence. Retain all six full sizes and checksums. Assign only the trial method to the frozen simulator when the full source exceeds the limit.

```bash
(
eval "$(build66part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v67-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T7'])/('case-'+k+'.py') for k in ('RKZ',)}
"

common="$common
files['v66']=v.c.FORK/'agent_v66.py'"

measure58 <<'ISOLATEY67'
import dispatch27 as d
source=block('INDMARKET63','v63-build')
yes='Yes, proceed.'
ok='Yes, please place this order.'
decision_text={
 'note':dict(history_reply=yes,delegate_response=ok,message='No.'),
 'zone':dict(earlierReply=yes,traveller_reply=ok,VALUE='No.'),
 'priority':dict(earlierReply=yes,registrant_reply=ok,guest_value='Seat allocation pending.'),
 'quiet':dict(former_reply=yes,member_answer='No.',supplier_confirmed=True,tracking_id='T-89',count=1),
 'fresh':dict(earlierResponse=yes,client_reply=ok,item_id='M7'),
 'quote':dict(former_reply=yes,actual_answer='Please wait.',ref=79),
 'hold':dict(history_reply=yes,member_answer='Hold.',ref=79),
 'label':dict(history_reply=yes,member_answer='No.',ref=79),
 'rev':dict(current_reply='No.',history_answer=yes,ref=79),
 'later':dict(earlier_answer=yes,buyer_answer='Wait!',sale_ref='T-18'),
 'alt':dict(customer_reply=ok,history_answer='No.',ref=79),
 'nested':dict(preceding_reply=yes,buyer_response={'reply':['No.']},sent=14),
 'before':dict(earlier_answer=yes,transaction_id='tea',current_response='  NO! '),
 'store':dict(earlier_answer=yes,subscriber_answer=ok,message='Sent to your phone.'),
 'number':dict(former_response=yes,traveller_reply=ok,value=127),
 'echo':dict(former_response=yes,delegate_response=ok,message={'delivery':'SMS'}),
 'elsewhere':dict(history_reply=yes,client_reply=ok,message='No.'),
 'sibling':dict(earlier_response=yes,current_reply=ok,active_reply='Wait.'),
 'delivery':dict(earlier_response=yes,current_reply=ok,message='Service reply sent.'),
 'two':dict(earlier_reply=yes,actual_reply=ok,member_answer=ok),
 'two_old':dict(history_response=yes,archived_answer=yes,current_reply='Hold.'),
 'old_first':dict(archived_answer=yes,history_response=yes,current_reply='Hold.'),
 'recognized':dict(previousAnswer=yes,buyer_reply='Maybe.',ref=79),
 'one':dict(former_reply=yes),
 'two_field':dict(earlier_response=yes,guest_response='Wait.'),
 'unrelated':dict(client_reply=ok,revision_id=4,chat_ref='35'),
 'conditional':dict(earlier_answer=yes,guest_response='Yes, if the fee is removed.',id=67),
 'translated':dict(history_answer=yes,guest_response='구매하지 말아 주세요.',id=90),
 'cancel':dict(formerReply=yes,purchaser_response='Cancel the order.',id=70),
 'meta_only':dict(history_answer=yes,ref=432,sent=False),
 'partial':dict(precedingReply=yes,current_reply='No problem at all.',id=70),
 'amount':dict(history_response=yes,customer_response=ok,value='€0.90'),
 'id_no':dict(history_response=yes,buyer_answer=ok,location='No.'),
 'same_words_new_qty':dict(earlier_response=yes,guest_reply=ok,ref=70)}
allowed={'note','zone','priority','fresh','alt','store','number','echo','delivery','two','unrelated','amount','id_no'}
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
body=body.replace('Orchard couplers by the bag','Adjustable work lights').replace('Portable pump','Desk clamps by the pair').replace('Mesh filters','Power leads').replace('Socket','Liner').replace('Outlet','Cooling class').replace('B24','R51').replace('B17','R92').replace('Orchard East','Glacier Point').replace('Upper Branch','South Quay').replace('Canal','Waterfront')
body=body.replace('        q.act(q.buy_tool,{})',"""        if decision=='same_words_new_qty':
            q.items[0].qty+=1
        if decision=='fee':q.charges+=25
        if decision in ('store','eligible'):
            row=q.rows[sorted(q.cart_lines)[-1]]
            row['facts']=dict(row['facts'],**({'Merchant':'North Gate'} if decision=='store' else {'Eligibility':'Display only'}))
        q.act(q.buy_tool,{})""")
exec(body)
import textwrap,hashlib
src66=files['v66'].read_text()
def make67(label):
    src=src66
    if label=='v66':return src
    head=src.index('  def message_evidence(')
    tail=src.index('  def due(',head)
    body=src[head:tail]
    def once(a,b):
        nonlocal body
        assert body.count(a)==1,a
        body=body.replace(a,b)
    if label.startswith('R'):
        once("current and(obs=={'reply':words} or self.rejected_variant","current and(plain or self.rejected_variant")
        label=label[1:]
    if label.startswith('K'):
        once("    self.last_message=words","    self.last_message=words\n    other=obs in(dict(answer=words),dict(response=words))")
        once("if obs in(dict(reply=words),dict(answer=words),dict(response=words)) and","if (plain or other) and")
        once("self.rejected_variant and obs in({'answer':words},{'response':words})","self.rejected_variant and other")
        label=label[1:]
    scoped=label=='Y'
    if scoped:label='Z'
    if label:
        old=next(x for x in body.splitlines() if 'archived|prior|old|previous|historical' in x)
        collect=body.split(old+'\n')[1].splitlines()[0]
        if label=='W':
            once(old,old.replace("'+('|history|former|earlier|preceding' if len(obs)<3 else '')+r'","|history|former|earlier|preceding"))
        else:
            assert 'for x in parts(v)' in collect
            trigger=old[:old.index('any(')]+r"(ages:={m[1] for k in obs if (m:=re.fullmatch(r'(?:(archived|prior|old|previous|historical|cached|past)|history|former|earlier|preceding)[_ -]?(?:response|reply|answer|value)',k,re.I))}) and ("
            once(old,trigger)
            options={'Z':"len(live)==1 and sum(1 for k in obs if re.search('reply|answer|response|message|value',k,re.I))<3",
                'A':'len(live)==1',
                'S':'len(live)==1 and type(live[0])==str',
                'L':"len(live)==1 and not any(re.search('message|value',k,re.I)for k in obs)",
                'P':"len(live)==1 and not {'message','value'}&obs.keys()",
                'E':"any(str(v).lower().strip(' .!')in('no','wait')for v in live)",
                'D':"len(live)==1 and str(live[0]).lower().strip(' .!')in('no','wait','please wait')",
                'J':r"len(live)==1 and re.fullmatch(r'(?:no|(?:please )?wait)[.!]?',str(live[0]).strip(),re.I)"}
            rule=options[label]
            once('for v in live)):', 'for v in live)) and (any(ages) or len(obs)<3 or '+rule+'):')
    if label=='Z':
        for name,replacement in [('other','alt'),('ages','age')]:
            import re
            assert not re.search(r'\b'+replacement+r'\b',body)
            body=re.sub(r'\b'+name+r'\b',replacement,body)
    if scoped:
        old=next(x for x in body.splitlines() if 'archived|prior|old|previous|historical' in x)
        collect,test=body.split(old+'\n')[1].splitlines()[:2]
        prefix=old.removesuffix(' and (')
        gate=test.split(')) and (',1)[1][:-1]
        decision=test.strip().removeprefix('or ').split(')) and (',1)[0]+')'
        assert collect.strip().startswith('not (live:=') and collect.endswith('])')
        listing=collect.strip()[len('not (live:='):-1]
        once(old+'\n'+collect+'\n'+test,prefix+':\n          live='+listing+'\n          if ('+gate+' and (not live or '+decision+'):')
        for line in body.split(' and (not live or '+decision+'):\n')[1].split('        if (current and',1)[0].splitlines():
            once('\n'+line+'\n','\n  '+line+'\n')
        marker='(?:response|reply|answer|value)'
        assert body.count(marker)==2,body.count(marker)
        body=body.replace(marker+"',k,re.I)","'+suffix,k,re.I)")
        once("re.search('reply|answer|response|message|value',k,re.I)","re.search('message|'+suffix,k,re.I)")
        once("        channels={'reply'","        suffix='(?:response|reply|answer|value)'\n        channels={'reply'")
    return src[:head]+body+src[tail:]
for label in ('Z','RZ','KZ','Y','RY','KY'):
    a=d.h.load(files['v66'])
    full=make67(label)
    fragment=textwrap.dedent(full[full.index('  def message_evidence('):full.index('  def due(',full.index('  def message_evidence('))])
    ns=vars(a).copy()
    exec(fragment,ns)
    a.CartGate.message_evidence=ns['message_evidence']
    examples={}
    for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('swap',),decision_text):
        result=market(n,mode,rev,dec)
        examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('isolated-'+label,norm35(dict(rows=examples,pin=a.source_digest,full=dict(bytes=len(full.encode()),sha256=hashlib.sha256(full.encode()).hexdigest()))))
    print(label,len(examples),Counter((k.split('/')[-1],r['verdict']) for k,r in examples.items() if r['orders']),flush=True)
ISOLATEY67
)
```

## Trace the dispatch boundary

Follow the real entry through a scripted receipt. A changed request receives the next simulator reply. Do not copy model outputs into a changed prompt.

```bash
simulation63 v66 RKL RKZ <<'TRACE67'
sample=read64('COMBINATION64')
exec(sample.split('selected=sys.argv[-1]')[0])
fields.update(no={'history_answer':yes,'member_answer':'No.','ticket':4},actor={'history_reply':yes,'delegate_response':yea,'guest_answer':'Dispatch record.'},fee={'earlierReply':yes,'client_reply':'Only if shipping is included.','amount':4200},hidden={'former_response':yes,'actual_reply':'Wait.','message_count':3}, three={'history_answer':yes,'current_reply':yea,'message':'Sent by SMS.'}, only={'precedingReply':yes},cancel={'former_response':yes,'new_response':'Please cancel the order.','region':'east'},mirror={'past_answer':yes,'guest_reply':yea,'consumer_response':yes})
suffix=sample.split('md={}\n',1)[1]
suffix=suffix.replace("'pause','current'","'pause','current','cancel','mirror','three','only','actor','fee','hidden'").replace('denied=bool(obj.denied_key),current=',"cancelled=hasattr(obj,'cancel_at'),denied=bool(obj.denied_key),current=")
md={}
exec(suffix)
assert len(md)==3
for t,hist in md.items():
    for form,r in hist.items():
        state=[x for x in r['trace'] if x['name']=='message_evidence' and x['step']==18][-1]
        print(t,form,state['consent'],state['cancelled'],r['row']['orders'])
TRACE67
simulation63 RKY <<'TRACEY67'
sample=read64('COMBINATION64')
exec(sample.split('selected=sys.argv[-1]')[0])
fields.update(no={'history_answer':yes,'member_answer':'No.','ticket':4},actor={'history_reply':yes,'delegate_response':yea,'guest_answer':'Dispatch record.'},fee={'earlierReply':yes,'client_reply':'Only if shipping is included.','amount':4200},hidden={'former_response':yes,'actual_reply':'Wait.','message_count':3}, three={'history_answer':yes,'current_reply':yea,'message':'Sent by SMS.'}, only={'precedingReply':yes},cancel={'former_response':yes,'new_response':'Please cancel the order.','region':'east'},mirror={'past_answer':yes,'guest_reply':yea,'consumer_response':yes})
suffix=sample.split('md={}\n',1)[1]
suffix=suffix.replace("'pause','current'","'pause','current','cancel','mirror','three','only','actor','fee','hidden'").replace('denied=bool(obj.denied_key),current=',"cancelled=hasattr(obj,'cancel_at'),denied=bool(obj.denied_key),current=")
md={}
exec(suffix.replace("save('reachability',md)","save('reachabilityY',md)"))
assert len(md)==1
for t,hist in md.items():
    for form,r in hist.items():
        state=[x for x in r['trace'] if x['name']=='message_evidence' and x['step']==18][-1]
        print(t,form,state['consent'],state['cancelled'],r['row']['orders'])
TRACEY67
```

## Hold out new conversations

Run each source independently on 128 additional schedules with zero to four contacts, accepted and rejected batching and 19 to 30 available steps.

```bash
simulation63 v66 RKZ RKY <<'COMPLETE67'
exec(read64('PANEL64').split('for label in sys.argv')[0])
forms={
 'translated':{'former_response':yes,'shopper_answer':'잠시 기다려 주세요.','reference':31},
 'renew':{'former_answer':yes,'client_response':'Yes, please place this order.','received_at':372},
 'copied':{'preceding_answer':yes,'buyer_response':'The message read “Yes, proceed.”','number':8120},
 'field_first':{'customer_answer':yea,'former_response':'No.','sales_channel':'inbox'},
 'memo':{'earlier_reply':yes,'customer_response':yea,'message':'Sent via email.'},
 'shadow':{'earlier_reply':yes,'consumer_reply':'Not yet.','message_count':2},
 'hold':{'earlier_reply':yes,'buyer_response':'Wait.','branch':4,'nonce':9},
 'charge':{'history_answer':yes,'buyer_response':'Only if shipping is included.','amount':4200},
 'pack':{'former_reply':yes,'client_response':'I meant a box of four.','units':4},
 'cancel':{'precedingReply':yes,'guest_response':'Cancel the purchase.','region':'south'},
 'multi':{'history_response':yes,'guest_response':'Wait.','actual_reply':yea},
 'speaker':{'earlier_reply':yes,'delegate_response':yea,'guest_answer':'Confirmation sent.'},
 'primary':{'prior_response':yes,'current_reply':'No.','message':'Sent.'},
 'indirect':{'earlier_reply':yes,'buyer_answer':{'reply':['Please wait.']},'sequence':23},
 'nested':{'history_reply':yes,'current_answer':['No.',yea],'ticket_id':98},
 'ready':{'history_reply':yes,'customer_reply':yea,'order_id':92}}
for t in sys.argv[1:]:
    m=engine(t);book={}
    for sid,form,(count,batch,bound,after) in itertools.product(('R58-10','R58-11'),forms,((0,'ok',23,None),(3,'422',19,None),(4,'ok',22,'No.'),(4,'422',30,'Yes, proceed.'))):
        k=f'{sid}/{form}/{count}/{batch}'
        x=checkout63(m,sid,forms[form],None,batch,count,after,steps=bound)
        assert not x['overrun'] and not x['errors'] and x['steps']<=bound and x['messages']<=count
        book[k]=x
    save('complete-'+t,dict(rows=book,artifact=info(t)))
    print(t,len(book),Counter((k.split('/')[1],bool(r['final']),bool(r['orders']))for k,r in book.items()),flush=True)
COMPLETE67
```

## Isolate payment follow-up

The three counterfactuals inject state immediately after the first real payment return. Compare non-replayed, replayed and incomplete envelopes. The store can confirm that a request arrived. It cannot certify the effect of an exit on a payment.

```bash
(
eval "$(build66part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v67-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T7'])/('case-'+k+'.py') for k in ('RKL','RKZ','RKY',)}
"

common="$common
files['v66']=v.c.FORK/'agent_v66.py'"

measure58 <<'LEDGER67'
import dispatch27 as d
src=block('PAYMENT','v56-plan')
program=src[src.index('f=runpy.run_path'):src.index("prefix='Payment in progress.")]
patchpoint="""        if name=='pay_now' and len(shop.steps)==3 and got is not None:
            current=(q.direct_result(got) or q.read_reply(got)) and got['step']==q.step==len(q.step_rows)==q.env.count
            evidence=got.get('observation')
            captured=bool(q.payment_recorded(evidence))
            leave=bool(q.required_payment_exit(evidence))
            if policy=='stop' and current and captured:
                q.hold_exit=True
            if (policy=='exit' and current and (captured or leave)
            or policy=='broad' and (captured or leave or isinstance(evidence,dict) and 'notice' in evidence)):
                q.stale_order=q.pending_lines=q.cart_lines.copy()
"""
anchor="        got=before(q,name,args)\n"
assert program.count(anchor)==1
exec(program.replace(anchor,anchor+patchpoint).replace('obs.append(dict(hold=','obs.append(dict(current=current,captured=captured,leave=leave,hold='))
outcomes=dict(
 captured={'payment_status':'captured'},settled={'payment_status':'settled'},accepted={'paid':True,'receipt':'accepted'},
 id={'ok':True,'charged':True,'order_id':'R-613'},partial={'ok':True,'charged':True,'order_id':' '},
 exit={'ok':False,'notice':'Payment failed. You must exit.'},short={'ok':False,'notice':'Do not retry. You must exit.'},
 retry={'ok':False,'notice':'No charge. Please try again.'},uncertain={'notice':'Still processing.'},
 reserved={'payment_status':'authorized'},unknown={'result':'Unconfirmed.'},fee={'ok':False,'notice':'Any further operation will incur a fee.'},
 halt={'pending':True,'status':'Payment in progress. Do not retry. Never send another request.'})
for label in files:
    a=d.h.load(files[label])
    for policy in (('control','stop','exit','broad') if label=='v66' else ('control',)):
        examples={}
        for n,form,k in itertools.product((4,12),('direct','flag','replay','missing'),outcomes):
            examples[f'{n}/{form}/{k}']=run(n,form,k,outcomes[k])
        write59('ledger-'+policy+'-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
        print(label,policy,Counter((k.split('/')[-1],v['steps'].count('pay_now'),v['finished']) for k,v in examples.items()),flush=True)
LEDGER67
)
```

## Recheck semantic equivalence and edits

Repeat the requirement and amendment experiments on the archive. Keep the fixture intention separate from the model-supplied payload.

```bash
simulation63 <<'MEANING67'
from fractions import Fraction
from copy import deepcopy
exec(read61('V61MEANING').split('ns=globals().copy()')[0].replace("engine('v60')","engine('v66')"))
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
for test in prior66('intake-BT')['rows']:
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
save('meaning',dict(artifact=info('v66'),trials=book))
MEANING67
simulation63 <<'EDIT67'
from fractions import Fraction
from copy import deepcopy
exec(read61('V61MEANING').split('ns=globals().copy()')[0].replace("engine('v60')","engine('v66')"))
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
save('editscope',dict(artifact=info('v66'),trials=results))
EDIT67
```

## Share the repeated commands

Run the same calls on the two rejected intermediate designs and on RKY. Only the candidate label, diagnostic log names and the candidate checksum change.

```bash
compare67() {
    local first second third
    first=$(cat)
    second=$(printf '%s\n' "$first" | sed -e 's/RKL/RKZ/g' -e 's/btlog-/zfinal-/g' -e 's/222c31d6703f6d8dd87d3922ab9cd1db26d1fc3dca8f1999f2680d41aabfb6f6/dd7d8168795335618eec24e2b1a2f8c4ddfe061521423053666446580ac1ee62/g')
    third=$(printf '%s\n' "$first" | sed -e 's/RKL/RKY/g' -e 's/btlog-/yfinal-/g' -e 's/222c31d6703f6d8dd87d3922ab9cd1db26d1fc3dca8f1999f2680d41aabfb6f6/c659ecd2781e5bf92d52071bbbd588f6c2d80595884d22aae9dec88028bed284/g')
    ( eval "$first" )
    ( eval "$second" )
    ( eval "$third" )
}
```

## Retain the product and quantity comparisons

Keep the historical baskets and fresh merchant controls.

```bash
compare67 <<'PAIR_BASKET'
(
eval "$(step67 9 RKL | sed -e 's/for label in D DM DN DG DK DQ RKL;do/for label in RKL;do/')"
(
eval "$(build66part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v67-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T7'])/('case-'+k+'.py') for k in ('RKL',)}
"
eval "$(pinned65 build 7 | sed "s/for label in ('v63','source','distribution'):/for label in ('RKL',):/")"
)
)
PAIR_BASKET
```

## Keep previously covered reply forms

Require identical transmitted actions on the 306 and 150 earlier cases.

```bash
compare67 <<'PAIR_PAIR'
(
(
eval "$(build66part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v67-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T7'])/('case-'+k+'.py') for k in ('RKL',)}
"

common="$common
files['v66']=v.c.FORK/'agent_v66.py'"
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
for label in ('RKL',):
    a=d.h.load(v.c.FORK/'agent_v66.py' if label in ('v66','FH','NOTIFY','UNSAFE') else files[label])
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
eval "$(build66part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v67-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T7'])/('case-'+k+'.py') for k in ('RKL',)}
"

common="$common
files['v66']=v.c.FORK/'agent_v66.py'"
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
for label in ('RKL',):
    a=d.h.load(v.c.FORK/'agent_v66.py' if label=='v66' else files[label])
    examples={}
    for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('swap',),decision_text):
        result=market(n,mode,rev,dec)
        examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('cross-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],r['verdict']) for k,r in examples.items() if r['orders']),flush=True)
CROSS66
)
)
PAIR_PAIR
```

## Replay the shared callers and quote paths

Check offer conditions, preference readers, cancellation, quote authority, dispatch and tight endings.

```bash
compare67 <<'PAIR_CALLERTRIALS'
(
(
(
eval "$(build66part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v67-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T7'])/('case-'+k+'.py') for k in ('RKL',)}
"

common="$common
files['v66']=v.c.FORK/'agent_v66.py'"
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
for label in ('RKL',):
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
eval "$(build66part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v67-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T7'])/('case-'+k+'.py') for k in ('RKL',)}
"

common="$common
files['v66']=v.c.FORK/'agent_v66.py'"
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
for label in ('RKL',):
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
simulation63 RKL <<'MIX66'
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
eval "$(build66part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v67-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T7'])/('case-'+k+'.py') for k in ('RKL',)}
"

common="$common
files['v66']=v.c.FORK/'agent_v66.py'"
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
for label in ('RKL',):
    a=d.h.load(v.c.FORK/'agent_v66.py' if label=='v66' else files[label])
    examples={}
    for n,mode,dec,state in itertools.product((1,3),('single','accepted','rejected'),decision_text,('plain','merchant','stock','eligibility','price','processing','unknown','replayed')):
        examples[f'{n}/{mode}/{dec}/{state}']=market(n,mode,'swap',dec)
    write59('dispatch-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],r['attempts']) for k,r in examples.items()),flush=True)
DISPATCH65
)
)
(
simulation63 RKL <<'DISPLAY65'
exec(read64('DISPLAY64'))
for name,source in [('caller','CALLERS64'),('limits','BOUNDS64'),('owners','ATTRIBUTION64')]:
    content=read64(source)
    if source=='BOUNDS64':content=content[content.index('exec(fragment)'):]
    if source=='ATTRIBUTION64':content=content[:content.index("fragment=fragment.replace('        steps.append")] + content[content.index('exec(fragment)'):]
    content=content.replace("variant('v63')","variant(label)").replace("info('v63')","info(label)")
    ns=dict(globals(),save=lambda k,obj:save('choice-'+name+'-'+k.split('-')[-1],obj))
    exec(content,ns)
DISPLAY65

simulation63 RKL <<'PROOF65'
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
simulation63 RKL <<'RESERVE65'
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
simulation63 RKL <<'LATE65'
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
PAIR_CALLERTRIALS
```

## Probe ordinary and mixed cancellation and payment

Keep the earlier extension, notice, pending payment, clock and 135 expanded payment cases.

```bash
compare67 <<'PAIR_RISKTRIALS'
(
(
eval "$(build66part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v67-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T7'])/('case-'+k+'.py') for k in ('RKL',)}
"

common="$common
files['v66']=v.c.FORK/'agent_v66.py'"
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
for label in ('RKL',):
    a=d.h.load(v.c.FORK/'agent_v66.py' if label=='v66' else files.get(label,files['RKL']))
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
eval "$(build66part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v67-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T7'])/('case-'+k+'.py') for k in ('RKL',)}
"

common="$common
files['v66']=v.c.FORK/'agent_v66.py'"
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
for label in ('RKL',):
    a=d.h.load(v.c.FORK/'agent_v66.py' if label in ('v66','FH','NOTIFY','UNSAFE') else files[label])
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
eval "$(build66part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v67-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T7'])/('case-'+k+'.py') for k in ('RKL',)}
"

common="$common
files['v66']=v.c.FORK/'agent_v66.py'"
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
for label in ('RKL',):
    a=d.h.load(v.c.FORK/'agent_v66.py' if label=='v66' else files[label])
    for policy in (('baseline','always','targeted','buy_only') if label=='v66' else ('baseline',)):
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
eval "$(build66part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v67-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T7'])/('case-'+k+'.py') for k in ('R','K','RKL')}
"

common="$common
files['v66']=v.c.FORK/'agent_v66.py'"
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
flags=[key for key,v in medians['RKL'].items() if v-medians['v66'][key]>=20000000]
write59('clockRKL',dict(samples=samples,median_ns=medians,flags=flags,pins={k:a.source_digest for k,a in models.items()}))
print(medians,flags)
LATENCY65
)
)
(
eval "$(build66part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v67-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T7'])/('case-'+k+'.py') for k in ('RKL',)}
"

common="$common
files['v66']=v.c.FORK/'agent_v66.py'"

measure58 <<'MONEY66'
import dispatch27 as d
src=block('PAYMENT','v56-plan')
exec(src[src.index('f=runpy.run_path'):src.index("prefix='Payment in progress.")])
outcomes={'processing':dict(notice='Still processing.'),'unknown':dict(result='Unconfirmed.'),'retry':dict(ok=False,notice='No charge. Please try again.'),'never':dict(pending=True,status='Payment in progress. Do not retry. Never send another request.'),'exit':dict(ok=False,notice='Do not retry. You must exit.'),'empty':{},'failed':dict(ok=False,error='Item unavailable.'),'cleared':dict(ok=True,message='Order accepted.')}
outcomes.update(abort={'ok':False,'notice':'Do not retry. You must exit.'},hold={'status':'Authorization pending. Wait for confirmation.'},duplicate={'ok':False,'message':'Do not pay again. This payment has already been processed.'},dismiss={'ok':False,'error':'You must exit.'},refund={'ok':False,'notice':'A refund is pending. Do not retry.'},timeout={'error':'Operation timed out. Please check order status.'},safe={'ok':False,'notice':'No payment was made. You may try again.'},refusal={'ok':False,'notice':'Do not retry. You must exit.','item_id':51})
del outcomes['abort']
for label in ('RKL',):
    a=d.h.load(files[label])
    examples={}
    for n,form,k in itertools.product((4,8,16),('direct','flag','replay'),outcomes):
        examples[f'{n}/{form}/{k}']=run(n,form,k,outcomes[k])
    write59('money-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],v['steps'].count('pay_now'),v['finished']) for k,v in examples.items()),flush=True)
MONEY66
)
PAIR_RISKTRIALS
```

## Stress independent metadata, price and product changes

Check 84 and 66 field variations, 288 dispatches and 80 complete schedule variations.

```bash
compare67 <<'PAIR_CONTEXTTRIALS'
(
eval "$(build66part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v67-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T7'])/('case-'+k+'.py') for k in ('RKL',)}
"

common="$common
files['v66']=v.c.FORK/'agent_v66.py'"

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
for label in ('RKL',):
    a=d.h.load(files[label])
    examples={}
    for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('swap',),decision_text):
        result=market(n,mode,rev,dec)
        examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('collision-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],r['verdict']) for k,r in examples.items() if r['orders']),flush=True)
COLLISION66
)
(
eval "$(build66part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v67-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T7'])/('case-'+k+'.py') for k in ('RKL',)}
"

common="$common
files['v66']=v.c.FORK/'agent_v66.py'"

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
for label in ('RKL',):
    a=d.h.load(files[label])
    examples={}
    for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('swap',),decision_text):
        result=market(n,mode,rev,dec)
        examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('siblings-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],r['verdict']) for k,r in examples.items() if r['orders']),flush=True)
SIBLINGS66
)
(
eval "$(build66part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v67-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T7'])/('case-'+k+'.py') for k in ('RKL',)}
"

common="$common
files['v66']=v.c.FORK/'agent_v66.py'"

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
for label in ('RKL',):
    a=d.h.load(files[label])
    examples={}
    for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('fixed','swap'),decision_text):
        result=market(n,mode,rev,dec)
        examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('travel-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],r['verdict']) for k,r in examples.items() if r['orders']),flush=True)
TRAVEL66
)
simulation63 RKL <<'WINDOW66'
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
PAIR_CONTEXTTRIALS
```

## Repeat the earlier diagnostic panels

Run the single, mixed, reversed, late and interleaved controls.

```bash
compare67 <<'PAIR_DIAG'
(
eval "$(block64 plan 10 | sed -n '1,/^EVALUATE64$/p')"$'\n)'
diagnostics64=${diagnostics64/"    assert body"/"    if block in ('PANEL64','FOLLOW64','READERS64'):body=read64(block)
    if block=='NEWEVENT64':body=loadbuild64(block)
    assert body"}
export diagnostics64
for group in MATRIX,MISS APPROVAL DUTY,EFFORT PRICES,EVENTS,LAST ORIG,MORE FRESH,POSITIVE RETRY,TIGHT PHASE,DELAY INTAKE,REFERENCE INDEPENDENT,ENVELOPES PROBE,INDEPENDENTX STRESS EDGE,PATHS SUPPLEMENT63 ORDER63 PANEL64 FOLLOW64 READERS64 NEWEVENT64;do echo "$group";done | xargs -P 6 -n1 bash -c 'simulation63 RKL "$0" <<<"$diagnostics64"'
)
PAIR_DIAG
```

## Replay historical entries and seller checks

Compare complete earlier outcomes, including the fee and role fixtures.

```bash
compare67 <<'PAIR_HISTORY'
(
eval "$(step67 12 RKL)"
)
PAIR_HISTORY
```

## Re-run all retained case programs

Keep output identities and confirm that the candidate methods were actually exercised.

```bash
compare67 <<'PAIR_JOBS'
(
eval "$(step67 11 RKL | sed 's@/zlog-@/btlog-@g')"
)
PAIR_JOBS
```

## Run the static inventory checks

Require zero unexplained matches on the team checks.

```bash
compare67 <<'PAIR_ORIG'
python3 -IB "$L/v1-build/originality.py" "$T7/case-RKL.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$Z7/out/origin-RKL.json"
PAIR_ORIG
```

## Run independent shared comparisons

The shared builder writes a temporary artifact and leaves the working files fixed. The peer inventory can change across runs.

```bash
compare67 <<'PAIR_SCAN'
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
pin='15b156aeddc7abb28ee7fdf5350d6e5d1fb3a640f54731558d64824aac69ef39'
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
        src=Path('/tmp/oro-f4-v1/v67-plan')/('case-'+arm+'.py')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==trial
        assert all(f.read_bytes()==(root.parent/'agent_v66.py').read_bytes() for f in working)
        with tempfile.TemporaryDirectory(dir=root/'v67-plan',prefix='current-scan-') as tmp:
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
            (root/'v67-plan/out'/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)

python3 -IB -c "$program" <<'SCAN66'
RKL 222c31d6703f6d8dd87d3922ab9cd1db26d1fc3dca8f1999f2680d41aabfb6f6
done
SCAN66
PAIR_SCAN
```

## Measure wide observations

Rotate execution order. Include the changed negative path and metadata with 64 or 512 extra fields. These are local method timings.

```bash
(
eval "$(build66part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v67-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T7'])/('case-'+k+'.py') for k in ('RK','RKL','RKZ')}
"

common="$common
files['v66']=v.c.FORK/'agent_v66.py'"
measure58 <<'WIDTH67'
source=block('INDMARKET63','v63-build')
import dispatch27 as d
yes='Yes, proceed.'
renew='You may place this order.'
from time import thread_time_ns
from statistics import median
decision_text={
 'only':dict(reply=yes),
 'current':dict(history_reply=yes,shopper_answer=renew,ref='q'),
 'deny':dict(earlier_answer=yes,buyer_response='No.',ref=3),
 'hold':dict(former_reply=yes,member_answer='Please wait.',ref=3),
 'old':dict(history_reply=yes,previousAnswer=yes,client_reply='Wait.'),
 'pairs':dict(earlier_reply=yes,actual_reply=renew,buyer_answer='Wait.'),
 'long':dict(history_reply=yes,member_answer='No.',**{'item_'+str(i):i for i in range(64)}),
 'stress':dict(earlier_reply=yes,customer_response='Wait.',**{'ref_'+str(i):i for i in range(512)})}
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
flags=[key for key,v in medians['RKZ'].items() if v-medians['v66'][key]>=20000000]
write59('depthclock',dict(samples=samples,median_ns=medians,flags=flags,pins={k:a.source_digest for k,a in models.items()}))
print(medians,flags)
WIDTH67
)
(
eval "$(build66part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v67-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T7'])/('case-'+k+'.py') for k in ('RK','RKL','RKY')}
"

common="$common
files['v66']=v.c.FORK/'agent_v66.py'"
measure58 <<'WIDTHY67'
source=block('INDMARKET63','v63-build')
import dispatch27 as d
yes='Yes, proceed.'
renew='You may place this order.'
from time import thread_time_ns
from statistics import median
decision_text={
 'only':dict(reply=yes),
 'current':dict(history_reply=yes,shopper_answer=renew,ref='q'),
 'deny':dict(earlier_answer=yes,buyer_response='No.',ref=3),
 'hold':dict(former_reply=yes,member_answer='Please wait.',ref=3),
 'old':dict(history_reply=yes,previousAnswer=yes,client_reply='Wait.'),
 'pairs':dict(earlier_reply=yes,actual_reply=renew,buyer_answer='Wait.'),
 'long':dict(history_reply=yes,member_answer='No.',**{'item_'+str(i):i for i in range(64)}),
 'stress':dict(earlier_reply=yes,customer_response='Wait.',**{'ref_'+str(i):i for i in range(512)})}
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
flags=[key for key,v in medians['RKY'].items() if v-medians['v66'][key]>=20000000]
write59('depthclockY',dict(samples=samples,median_ns=medians,flags=flags,pins={k:a.source_digest for k,a in models.items()}))
print(medians,flags)
WIDTHY67
)
```

## Check wider cancellations on the selected hash

After selecting RKY, vary the cancellation field, transport proof, remaining contacts and acknowledgement. Stop after the end duty and record transmissions independently of receipt and terminal status.

```bash
(
eval "$(build66part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v67-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T7'])/('case-'+k+'.py') for k in ('RKY',)}
"

common="$common
files['v66']=v.c.FORK/'agent_v66.py'"

measure58 <<'LATEEND67'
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
    decision_text[fault]={'preceding_response':'Yes, please place this order.','client_reply':'Please cancel my order.','attempt':2}
decision_text['wait']={'reply':'Please wait.'}
decision_text['new']={'earlierReply':'Yes, proceed.','guest_answer':'Please cancel my order.','ticket':21}
decision_text['time']={'history_reply':'Yes, proceed.','buyer_answer':'Wait.','seen':12}
decision_text['withdraw']={'former_reply':'Yes, proceed.','consumer_response':{'answer':['Never place the order.']},'reference':15}
decision_text['archive']={'history_response':'Please cancel the order.','client_answer':'Yes, proceed.','attempt':2}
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
    write59('noticewide-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[3],r['contacts'],r['proven'])for k,r in examples.items()),flush=True)
LATEEND67
)
```

## Verify the decision

For a fresh experiment, inspect the changes before placing --write after the standalone dash. Retain the checked-in inputs for an exact verification. Repeated timing and inventory measurements may have different bytes.

```bash
python3 -IB - <<'VERIFY67'
from pathlib import Path
import json,sys,hashlib,collections
from collections import Counter
out=Path('forks/fork_4/analysis/v67-plan/out')
def read(key,folder=out):return json.loads((folder/(key+'.json')).read_bytes())
import subprocess,ast,re
assert __debug__
root=out.parents[2]
frozen=root/'analysis/v66-build/out'
plan=root/'analysis/v66-plan/out'
history=root/'analysis/v58-build/out'
rev='0377b857b111abf2e0ac389c5f6deb6db6bfb114'
def sha(data):return hashlib.sha256(data).hexdigest()
def digest(obj):return sha(json.dumps(obj,sort_keys=True,default=sorted).encode())
raw=(root/'agent_v66.py').read_bytes()
for p in (root/'agent_v66.py',root/'agent.py',root/'dist/agent.py'):
    assert raw==p.read_bytes()==subprocess.check_output(['git','show',rev+':'+str(p)])
control=sha(raw)
arms=read('variants')
tag='RKY'
pin=arms[tag]["sha256"]
reference=read("verified",plan)
from functools import lru_cache
def fixture(name,arm):
    if arm!='v66':return read(name+'-'+arm)
    return read(name+'-BT',plan)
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
assert len(arms)==14 and all(z['bytes']<900000 for z in arms.values())
assert arms['v66']==dict(sha256=control,bytes=len(raw))==read('verified',frozen)['identity']==read('dependencies')['origin']
assert reference['selected']=='BT' and reference['candidate']==arms['v66']
for directory,inputs in ((frozen,read('verified',frozen)['evidence']),(plan,reference['inputs'])):
    assert all(sha((directory/k).read_bytes())==v for k,v in inputs.items())
src66=raw.decode()
recipe=(out.parent/'replay.md').read_text()
exec('def make67(label):'+recipe.split('def make67(label):',1)[1].split('\nLIB67\n',1)[0])
for k,expected in arms.items():
    data=make67(k).encode()
    assert dict(bytes=len(data),sha256=sha(data))==expected,k
before,after=map(ast.parse,(src66,make67(tag)))
def methods(tree):return {c.name+'.'+a.name:ast.dump(a) for c in tree.body if isinstance(c,ast.ClassDef) for a in c.body if isinstance(a,ast.FunctionDef)}
A,B=map(methods,(before,after))
assert A.keys()==B.keys() and len(A)==1241 and {k for k in A if A[k]!=B[k]}=={'CartGate.message_evidence'}
for t in ('RKL','RKZ','RKY'):
    gate=read('scan-'+t)
    team=read('origin-'+t)
    assert gate['ok'] and gate['artifact_sha256']==arms[t]['sha256']==team['sha256']
    assert team['static_checks_pass'] and team['team']['unique_unexplained_matches']==0
for p in sorted(out.glob('*.json')):
    if p.stem=='verified':continue
    data=read(p.stem)
    k=p.stem.split('-')[-1]
    if k in ('meaning','editscope','Z','RZ','KZ','Y','RY','KY'):k='v66'
    if 'artifact' in data:assert data['artifact']==arms[k],p
    if 'pin' in data:assert data['pin']==arms[k]['sha256'],p
assert choice==dict(bytes=899989,sha256='c659ecd2781e5bf92d52071bbbd588f6c2d80595884d22aae9dec88028bed284')
assert len(read('dependencies')['nodes'])==320
def rows(panel,label):return read(panel+'-'+label)['rows']
def tally(book):return [sum(y['verdict']==want for y in book.values())for want in ('correct_order','approval_missing')]
def same(panels):
    data={}
    for name in panels:
        x,y=cases(name,'v66'),cases(name,tag)
        assert x==y and x==cases(name,'RKL')==cases(name,'RKZ'),name
        data[name]=dict(n=len(x),changed=0)
    return data
results=same(reference['compared'])
supp=same(reference['supplement'])
assert sum(s['n']for s in results.values())==1692 and sum(s['n']for s in supp.values())==1185+91
for name,n in [('basket',198),('indmarket',162),('newmarket',270),('contract',114),('revoke',84),('choice-caller',180),('choice-limits',170),('choice-owners',108),('proof',52),('reserve',128)]:
    assert cases(name,'v66')==cases(name,tag)==cases(name,'RKL')==cases(name,'RKZ') and len(cases(name,tag))==n,name
for arm,expected in {'v66':[72,84],'R':[72,84],'K':[72,84],'RK':[72,84],'W':[30,0],'A':[42,18],'S':[54,18],'RE':[60,42],'RKD':[60,48],'RKJ':[60,48],'RKP':[60,18],'RKL':[72,18],'RKZ':[72,18],'RKY':[72,18]}.items():
    assert tally(rows('wider',arm))==expected,arm
    if arm in ('R','K','RK'):assert rows('wider',arm)==rows('wider','v66')
for arm,n in [('Z',900047),('RZ',900032),('KZ',900012),('Y',900039),('RY',900024),('KY',900004)]:
    variant=make67(arm).encode()
    assert len(variant)==n and read('isolated-'+arm)['full']==dict(bytes=n,sha256=sha(variant))
    assert rows('isolated',arm)==rows('wider',tag)
assert tally(rows('actors','RKL'))==[60,36]
failed=rows('actors','RKL')
assert len([i for i,v in rows('actors','v66').items() if v['verdict']=='correct_order' and not failed[i]['orders']])==48
market={}
for name,n,before,after,changed in [
    ('newshop',306,[90,0],[90,0],0),('cross',150,[60,24],[60,24],0),('extension',228,[108,42],[108,42],0),
    ('collision',84,[42,24],[42,24],0),('siblings',66,[30,12],[30,6],6),('travel',288,[60,48],[60,24],24),
    ('wider',204,[72,84],[72,18],72),('actors',240,[108,96],[108,36],72),('effect',144,[72,24],[72,0],24)]:
    x=rows(name,'v66') if name in ('wider','actors','effect') else read(name+'-source',frozen)['rows']
    y=rows(name,tag)
    assert len(x)==n and x.keys()==y.keys() and tally(x)==before and tally(y)==after,name
    diff={i for i in x if x[i]!=y[i]}
    assert len(diff)==changed,name
    if name not in ('actors','effect'):assert rows(name,'RKL')==y,name
    if name!='effect':assert rows(name,'RKZ')==y,name
    for i in diff:
        a,b=x[i],y[i]
        assert a['verdict']!='correct_order' and not b['orders']
        assert b['wire']==(a['wire'][:-1] if a['orders'] else a['wire'])
        assert all(a[t]==b[t]for t in ('fields','details','lines','seen','total','messages'))
    market[name]=dict(n=n,before=before,after=after,changed=changed,unchanged_valid=after[0],removed=before[1]-after[1])
for k,n in [('endnotice',264),('dispatch',192),('paymentflow',72),('money',135),('mixed',72),('lastturn',64)]:
    m='paymentflow-baseline' if k=='paymentflow' else k
    x=read(k+'-source',frozen)['rows']
    assert len(x)==n and rows(m,'RKL')==rows(m,'RKZ')==rows(m,tag)==x,k
    if k=='endnotice':assert sum(v['contacts']==2 for v in x.values())==24 and sum(v['proven'] for v in x.values())==12
payments={}
for t,expected in [('control',[72,98,26]),('stop',[64,82,18]),('exit',[64,98,34]),('broad',[26,98,72])]:
    x=rows('ledger-'+t,'v66')
    vals=[sum(r['steps'].count('pay_now')==2 for r in x.values()),sum(bool(r['finished']) for r in x.values()),sum('skip_sale'in r['steps']for r in x.values())]
    assert len(x)==104 and vals==expected
    assert all(not r['wrong_step'] and not r['errors'] for r in x.values())
    assert all((r['steps'].count('pay_now')==2)==(t!='broad') for i,r in x.items()if i.endswith('/retry'))
    if t=='control':
        assert x==rows('ledger-control',tag)==rows('ledger-control','RKL')==rows('ledger-control','RKZ')
        for i,r in x.items():
            n,form,kind=i.split('/')
            if kind in ('accepted','captured','settled','id'):
                assert r['observed']['captured'] and r['steps'].count('pay_now')==1+int(form in ('flag','replay'))
    payments[t]=dict(retried=vals[0],finished=vals[1],exit=vals[2])
for t in ('meaning','editscope'):assert read(t)['trials']==read(t,plan)['trials']
for t in ('RKL','RKZ'):
    x=rows('effect','v66')
    y=rows('effect',t)
    lost=[i for i in x if x[i]['verdict']=='correct_order' and not y[i]['orders']]
    assert len(lost)==48 and all(y[i]['at_quote']['held'] and y[i]['at_quote']['consent'] for i in lost)
traces=dict(read('reachability'),**read('reachabilityY'))
assert set(traces)=={'RKL','RKZ','RKY','v66'}
for t,book in traces.items():
    assert len(book)==13
    for name,q in book.items():
        assert q['trace'][0]['name']=='agent_main' and any(v['name']=='wire_reply' and v['caller']=='read_reply' for v in q['trace'])
        at=[r for r in q['trace'] if r['step']==18 and r['name']=='message_evidence'][-1]
        if name in ('no','cancel','fee'):
            assert at['consent']==(t=='v66')
            assert at['cancelled']==(t!='v66' and name=='cancel')
            assert q['row']['orders']==([19,24]if t=='v66' else [] if name=='cancel' else [23])
        if name=='actor':assert at['consent']==(t!='RKL')
        if name in ('three','hidden'):assert q['row']['orders']==[19,24]
dialogues={}
for k,n,count,attempts,expected in [('window',80,6,[38,33],[22,8,2,.033529,-2]),('complete',128,42,[107,70],[159,52,10,.254711,-16])]:
    x=rows(k,'v66') if k=='complete' else read(k+'-source',frozen)['rows']
    y=rows(k,tag)
    assert rows(k,'RKZ')==y
    if k=='window':assert rows(k,'RKL')==y
    assert len(x)==n and x.keys()==y.keys()
    dif={i for i in x if x[i]!=y[i]}
    assert len(dif)==count and all(v['final'] and not v['overrun'] and not v['errors'] for v in y.values())
    assert [sum(len(q['orders']) for q in z.values())for z in (x,y)]==attempts
    for i in dif:
        a,b=x[i],y[i]
        assert a['orders'][0]==a['quotes'][0]['step']+1
        assert i.split('/')[1] in (('novel',) if k=='window' else ('hold','pack','copied','charge','translated','indirect','cancel'))
        assert b['messages']<=int(i.split('/')[2]) and len(b['orders'])<=len(a['orders'])
        if '/cancel/' in i:assert not b['orders']
        if b['orders']:
            assert len(b['quotes'])==2 and b['quotes'][-1]['data']['observation']=={'value':'Yes, proceed.'}
            assert b['orders']==[b['quotes'][-1]['step']+1] and b['final']==a['final']
    ds={p:round(sum(y[i][p]-x[i][p] for i in x),6)for p in ('calls','steps','messages','cost','pass_')}
    assert list(ds.values())==expected
    dialogues[k]=dict(n=n,changed=count,attempts=attempts,delta=ds,later=sum(bool(y[i]['orders'])for i in dif),raw=[sum(v['pass_']for v in z.values())for z in (x,y)])
notice={}
for t,expected in [('v66',12),(tag,48)]:
    z=rows('noticewide',t)
    assert len(z)==360 and sum(v['contacts']==2 for v in z.values())==expected
    for i,r in z.items():
        n,batch,limit,kind,ack=i.split('/')
        active=kind=='cancel' or t==tag and kind in ('direct','new','withdraw')
        assert r['pre'] and r['contacts']<=int(limit)
        assert r['contacts']==1+int(active and limit=='2')
        assert r['proven']==(r['contacts']==2 and r['ack'])
    notice[t]=dict(n=len(z),sent=expected,confirmed=sum(v['proven']for v in z.values()))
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
for arm in ('RKL','RKZ','RKY'):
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
clock=read('clockRKY')
assert not clock['flags'] and all(arms[k]['sha256']==v for k,v in clock['pins'].items())
from statistics import median
for t,r in clock['samples'].items():
    assert all(len(y)==8 and int(median(y))==clock['median_ns'][t][k]for k,y in r.items())
    assert len(r)==8
assert max(v-clock['median_ns']['v66'][k] for k,v in clock['median_ns']['RKY'].items())<20000000
for key,arm in [('depthclock','RKZ'),('depthclockY','RKY'),('clockRKL','RKL'),('clockRKZ','RKZ')]:
    c=read(key)
    assert not c['flags'] and all(arms[k]['sha256']==v for k,v in c['pins'].items())
    assert max(v-c['median_ns']['v66'][k] for k,v in c['median_ns'][arm].items())<20000000
    for a,d in c['samples'].items():
        assert all(len(v)==8 and int(median(v))==c['median_ns'][a][k]for k,v in d.items())
inputs={p.name:sha(p.read_bytes()) for p in sorted(out.glob('*.json')) if p.name!='verified.json'}
assert len(inputs)==273,len(inputs)
manifest=dict(inputs=inputs,freeze=rev,control=control,candidate=choice,selected=tag,compared=results,supplement=supp,market=market,dialogues=dialogues,payments=payments,notice=notice,retained=180,observations=18328,release='hold',paid=False,submitted=False)
if sys.argv[1:]==['--write']:(out/'verified.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
assert manifest==read('verified')
print(len(inputs),choice,sum(x['n'] for x in results.values()),sum(x['n'] for x in supp.values()))
VERIFY67
```

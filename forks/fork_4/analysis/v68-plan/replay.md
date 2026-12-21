# Reproduce the fork_4 v68 decision

Use Bash in the private ORO repository root on the [v67 tree](../../agent_v67.json) with the [local simulator setup](../v59-plan/replay.md#prepare-the-archived-review-and-rerun-three-engines). Run the blocks in order in one shell, using fresh scratch storage. The checks require Python assertions. No network or provider is needed. The last block can check the committed evidence on its own.

## Rebuild the variants

Check each frozen input and construct only disposable variants.

```bash
set -euo pipefail
export FREEZE67=d4e48872baa1f800c86240b3ab1de91f543ed36b
export T8=/tmp/oro-f4-v1/v68-plan
F=forks/fork_4
L=$F/analysis
Z8=$L/v68-plan
mkdir -p "$T8" "$Z8/out"
build67part() {
 python3 -IB - "$1" <<'B5PART'
import pathlib,sys,subprocess,re,os
p=pathlib.Path('forks/fork_4/analysis/v67-build/replay.md')
s=p.read_bytes()
assert s==subprocess.check_output(['git','show',os.environ['FREEZE67']+':'+str(p)])
print(re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",s.decode(),re.S)[int(sys.argv[1])])
B5PART
}
eval "$(build67part 4)"
program63="$program63
$(cat <<'LIB68'
archive67=f/'analysis/v67-build'
book67=getdocs(archive67/'replay.md',os.environ['FREEZE67'])
def loadbuild67(name):return book67.split("<<'"+name+"'\n",1)[1].split('\n'+name+'\n')[0]
def built67(k):return get(archive67/'out'/(k+'.json'))
paths['v67']=f/'agent_v67.py'
src67=paths['v67'].read_text()
assert src67==paths['source'].read_text()==paths['distribution'].read_text()
assert info('v67')==get(f/'agent_v67.json')['artifact']==built67('verified')['identity']
out=f/'analysis/v68-plan/out'
lab68=Path(os.environ['T8'])
def make68(label):
    src=src67
    if label=='v67':return src
    if label.startswith('MSNDO'):
        src=make68(label[3:])
        label=label[:3]
    if label[0] in 'DO':
        x="          if self.payment_recorded(data['observation']):self.stale_order=self.pending_lines=self.cart_lines.copy()\n          elif self.required_payment_exit(data['observation']):self.stale_order=self.pending_lines=self.cart_lines.copy()"
        y="          if (self.payment_recorded(data['observation'])\n          or self.required_payment_exit(data['observation'])):self.stale_order=self.pending_lines=self.cart_lines.copy()"
        assert src.count(x)==2
        a,b,c=src.split(x)
        direct=y if 'D' in label else x
        missing=y if 'O' in label else x
        if label in ('DOF','DOX','DOP','DOA','DOS'):
            args="data['observation']"
            if label!='DOA':
                direct=direct.replace("required_payment_exit("+args+")","required_payment_exit("+args+",True)")
            if label in ('DOX','DOP','DOS'):
                phrase="or self.required_payment_exit("+args+"))):"
                assert a.count(phrase)==1
                guard="not data['replayed']"+(" and getattr(self,'plain_prefix',0)==2" if label=='DOS' else "")
                a=a.replace(phrase,"or self.required_payment_exit("+args+","+guard+"))):")
            if label=='DOP':
                missing=missing.replace("required_payment_exit("+args+")","required_payment_exit("+args+",True)")
            c=c.replace('def required_payment_exit(self,o):','def required_payment_exit(self,o,strict='+('True' if label=='DOA' else 'False')+'):')
            assert c.count("+'|'+failed+r')[.!;] '")==1
            c=c.replace("+'|'+failed+r')[.!;] '","+'|'+failed+('(?:[.!;] '+retry+')?' if strict else '')+r')[.!;] '")
        else:assert label in ('D','O','DO')
        return a+direct+b+missing+c
    head=src.index('  def message_evidence(')
    tail=src.index('  def due(',head)
    body=src[head:tail]
    def once(a,b):
        nonlocal body
        assert body.count(a)==1,a
        body=body.replace(a,b)
    if 'S' in label:
        once("        def parts(z,n=3,b=8):","        raw=next(iter(obs.values())) if isinstance(obs,dict) and len(obs)==1 and set(obs)<=channels else None\n        def parts(z,n=3,b=8):")
        once("or isinstance(obs,dict) and len(obs)==1 and set(obs)<=channels\n        and isinstance(raw:=next(iter(obs.values())),str)","or isinstance(raw,str)")
        once('and isinstance(obs,dict) and len(obs)==1 and set(obs)<=channels and next(iter(obs.values()))==words','and raw==words')
    if 'M' in label:
        body=body.replace('isinstance(obs,dict)','mapping')
        once('if obs is None or mapping and','if obs is None or (mapping:=isinstance(obs,dict)) and')
    if label[-1] in 'NWLQ':
        test="re.search('message|'+suffix,k,re.I)"
        specific="re.fullmatch('(?:message|'+suffix+')[_ -](?:count|version|id)',k,re.I)"
        typecheck='type(x)==int and x>=0'
        if label[-1]=='W':specific='True'
        if label[-1]=='L':specific="re.search('[_ -](?:count|version|id)$',k,re.I)"
        if label[-1]=='Q':typecheck='True'
        once('sum(1 for k in obs if '+test+')','sum(1 for k,x in obs.items() if '+test+' and not('+typecheck+' and '+specific+'))')
    else:assert label in ('M','S','MS')
    return src[:head]+body+src[tail:]
def variant(tag):
    if tag in paths:return paths[tag]
    p=lab68/('case-'+tag+'.py')
    data=make68(tag).encode()
    assert len(data)<900000
    if not p.exists():
        compile(data,str(p),'exec')
        p.write_bytes(data)
    assert p.read_bytes()==data
    return p
LIB68
)"
export program63
simulation63 <<'ARMS68'
assert all(digest((archive67/'out'/k).read_bytes())==v for k,v in built67('verified')['evidence'].items())
arms='v67 M S MS MSN MSW MSL MSQ D O DO DOF DOX DOP DOA DOS MSNDOX MSNDOS'.split()
variants={tag:info(tag) for tag in arms}
assert len({r['sha256']for r in variants.values()})==len(arms)
save('variants',variants)
print(variants)
ARMS68
setup68=$(cat <<'AT74'
from pathlib import Path
import re,sys,os,subprocess
text=Path('forks/fork_4/analysis/v64-plan/replay.md').read_bytes()
assert text==subprocess.check_output(['git','show',os.environ['PLANNED64']+':forks/fork_4/analysis/v64-plan/replay.md'])
s=re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",text.decode(),re.S)[int(sys.argv[1])]
s=s.replace("v63-build/replay.md","v67-build/replay.md").replace("os.environ['FREEZE63']","os.environ['FREEZE67']")
s=s.replace("v64-plan/out","v68-plan/out").replace("os.environ['T4']","os.environ['T8']").replace('$T4/','$T8/')
tag,sha,n=sys.argv[2:]
s=s.replace("DX",tag).replace("b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284","c659ecd2781e5bf92d52071bbbd588f6c2d80595884d22aae9dec88028bed284").replace("sha256='df29334fcb7544bcddf1c2d719ce63aedc41d9a2a12c8ced3886b45f7b86a0b0',bytes=899992",f"sha256='{sha}',bytes={n}")
print(s)
AT74
)
step68() {
  local sec="$1" label="$2"
  local p="$T8/case-$label.py"
  python3 -IB -c "$setup68" "$sec" "$label" "$(sha256sum "$p"|cut -d' ' -f1)" "$(wc -c < "$p")"
}

simulation63 <<'STUDY68'
exec(read64('GRAPH64').replace('nodes={}',"""roots.update('pending_payment end_episode direct_result wire_reply prior_reply approval_scope gate_due simple_tools order_key finish_keep decline_now recorded request_refusal declared_risk rescue_checkout payment_recorded required_payment_exit permanent_stock_loss current_warning finish finish_keep finish_steps decline_hold ready_to_buy approved action_failed ask field_ask hr_clean_need hr_regroup hr_pointing entry_item source_of add_ref interpret choice_ready simple_sale unit_question limited approval_due real_price quote_matches keep_messages bargain'.split())
keys.update('unknown_terms early_terms pending_key stale_order plain_prefix checkout_step paid_delivery delivering delivered_order delivery_step cancel_at cancel_seen msg_limit approved_scope discarded held_quote pause_quote cancelled stop_key confirming_key retry_at receipt_at hold_exit delivery_stop terminal_at decline_at delivery_step delivered_at choice_ceiling version replies hr_replies accepted refs pending_lines retry pending failed budget charges money payable uncertain_terms'.split())
nodes={}""").replace('ast.parse(src63)','ast.parse(src67)').replace('[2346,2354,2360]','[2342,2350,2356]').replace("origin=info('v63')","origin=info('v67')"))
STUDY68
```

## Trace the failure and the delivered receipt

Keep earlier fees, mixed and replayed envelopes and the plain three-step prefix separate. Confirm real requests at the shop boundary.

```bash
(
eval "$(build67part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v68-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T8'])/('case-'+k+'.py') for k in ('D','O','DO','DOF','DOX','DOP','DOA','DOS','MSNDOX','MSNDOS',)}
"

common="$common
files['v67']=v.c.FORK/'agent_v67.py'"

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
)
```

## Compare the financial controls

The same four envelopes and the 112 original receipts use the frozen store driver.

```bash
(
eval "$(build67part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v68-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T8'])/('case-'+k+'.py') for k in ('D','O','DO','DOF','DOX','DOP','DOA','DOS','MSNDOX','MSNDOS',)}
"

common="$common
files['v67']=v.c.FORK/'agent_v67.py'"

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
for label in files:
    a=d.h.load(files[label])
    examples={}
    for n,form,k in itertools.product((4,11),('direct','flag','replay','missing'),outcomes):
        examples[f'{n}/{form}/{k}']=run(n,form,k,outcomes[k])
    write59('funds-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],v['steps'].count('pay_now'),v['finished']) for k,v in examples.items()),flush=True)
FUNDS67
)
```

## Distinguish metadata, speech and coded answers

The fixture assigns the response source and the interpretation of each physical field. A code is an independently assigned affirmative when a delegate sends the contract code 9 or 17. The agent has no such oracle.

```bash
(
eval "$(build67part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v68-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T8'])/('case-'+k+'.py') for k in ('M','S','MS','MSW','MSL','MSQ','MSN','MSNDOS',)}
"

common="$common
files['v67']=v.c.FORK/'agent_v67.py'"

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
)
```

## Repeat the independent basket cases

Cross the field and value variants with rewritten sellers and grouped tools.

```bash
(
eval "$(build67part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v68-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T8'])/('case-'+k+'.py') for k in ('M','S','MS','MSW','MSL','MSQ','MSN','MSNDOS',)}
"

common="$common
files['v67']=v.c.FORK/'agent_v67.py'"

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
for label in files:
    a=d.h.load(files[label])
    examples={}
    for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('fixed','swap'),decision_text):
        result=market(n,mode,rev,dec)
        examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('labels-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],r['verdict']) for k,r in examples.items() if r['orders']),flush=True)
LABELS67
)
```

## Observe the customer dialogue

Record grants and transmission decisions at the live entry point.

```bash
simulation63 v67 MSN MSNDOS <<'TRACE68'
sample=read64('COMBINATION64')
exec(sample.split('selected=sys.argv[-1]')[0])
fields.update(ticket={'history_answer':yes,'buyer_reply':'Cancel the order.','answer_version':12},code={'earlierReply':yes,'consumer_response':'Not yet.','reply_id':83},no={'history_answer':yes,'member_answer':'No.','ticket':4},actor={'history_reply':yes,'delegate_response':yea,'guest_answer':'Dispatch record.'},fee={'earlierReply':yes,'client_reply':'Only if shipping is included.','amount':4200},hidden={'former_response':yes,'actual_reply':'Wait.','message_count':3}, three={'history_answer':yes,'current_reply':yea,'message':'Sent by SMS.'}, only={'precedingReply':yes},cancel={'former_response':yes,'new_response':'Please cancel the order.','region':'east'},mirror={'past_answer':yes,'guest_reply':yea,'consumer_response':yes})
suffix=sample.split('md={}\n',1)[1]
suffix=suffix.replace("'pause','current'","'pause','current','cancel','mirror','three','only','actor','fee','hidden','ticket','code'").replace('denied=bool(obj.denied_key),current=',"cancelled=hasattr(obj,'cancel_at'),denied=bool(obj.denied_key),current=")
md={}
exec(suffix)
assert len(md)==3 and md['MSN']==md['MSNDOS']
for t,hist in md.items():
    for form,r in hist.items():
        state=[x for x in r['trace'] if x['name']=='message_evidence' and x['step']==18][-1]
        print(t,form,state['consent'],state['cancelled'],r['row']['orders'])
TRACE68
```

## Vary required notices

Keep the contact limit, receipt proof and change in the preceding reply separate.

```bash
(
eval "$(build67part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v68-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T8'])/('case-'+k+'.py') for k in ('MSN','MSNDOS',)}
"

common="$common
files['v67']=v.c.FORK/'agent_v67.py'"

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
)
```

## Recheck older receipts and new limits

Reuse the frozen observation drivers and budget schedules.

```bash
(
eval "$(build67part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v68-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T8'])/('case-'+k+'.py') for k in ('MSNDOS',)}
"

common="$common
files['v67']=v.c.FORK/'agent_v67.py'"

for n in 1 2 3 7 21;do
    eval "$(pinned67 plan "$n" | sed -n '/^measure58 /,/^[A-Z]*67$/p' | sed "s/^for label in .*/for label in ('MSNDOS',):/")"
done
eval "$(pinned67 plan 6 | sed 's/^simulation63 .* <</simulation63 MSNDOS <</')"
)
simulation63 MSNDOS <<'BUDGET67'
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
```

## Verify repeated wording, edit scope and width

Check active restrictions separately from source labels. Rotate wide and narrow inputs.

```bash
eval "$(pinned67 plan 8 | sed -e 's/v66/v67/g;s/prior66(/prior67(/g;s/intake-BT/intake-RKY/g')"
(
eval "$(build67part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v68-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T8'])/('case-'+k+'.py') for k in ('M','S','MSNDOS')}
"

common="$common
files['v67']=v.c.FORK/'agent_v67.py'"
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
 'stress':dict(earlier_reply=yes,customer_response='Wait.',message_count=4,**{'ref_'+str(i):i for i in range(512)})}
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
flags=[key for key,v in medians['MSNDOS'].items() if v-medians['v67'][key]>=20000000]
write59('depthclock',dict(samples=samples,median_ns=medians,flags=flags,pins={k:a.source_digest for k,a in models.items()}))
print(medians,flags)
WIDTHY67
)
```

## Exercise archived diagnostics and the shared builder

The numbered blocks come from the pinned v67 planning replay. Use its first program for the chosen variant. Retain the original case names and the full peer set.

```bash
repeat68() {
    local section="$1" arm="$2" pin
    pin=$(sha256sum "$T8/case-$arm.py" | cut -d' ' -f1)
    eval "$(pinned67 plan "$section" | sed -e '1d;$d' -e "s/RKL/$arm/g;s/'R','K',/'D','O',/g;s/T7/T8/g;s/Z7/Z8/g;s/build66part/build67part/g;s/step67/step68/g;s/v67-plan/v68-plan/g;s/v66/v67/g;s/222c31d6703f6d8dd87d3922ab9cd1db26d1fc3dca8f1999f2680d41aabfb6f6/$pin/g;s/15b156aeddc7abb28ee7fdf5350d6e5d1fb3a640f54731558d64824aac69ef39/c659ecd2781e5bf92d52071bbbd588f6c2d80595884d22aae9dec88028bed284/g")"
}
repeat68 10 MSNDOS
repeat68 11 MSNDOS
repeat68 12 MSNDOS
repeat68 13 MSNDOS
repeat68 14 MSNDOS
repeat68 15 MSNDOS
repeat68 16 MSNDOS
repeat68 17 MSNDOS
repeat68 18 MSNDOS
repeat68 19 MSNDOS
```

## Isolate the field and exit rules

The isolated functions run in the control module only. Report sizes of the hypothetical full files. They are over the limit and ineligible for selection.

```bash
(
eval "$(build67part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v68-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T8'])/('case-'+k+'.py') for k in ('M','S','MS','MSW','MSL','MSQ','MSN','MSNDOS',)}
"

common="$common
files['v67']=v.c.FORK/'agent_v67.py'"

measure58 <<'ISOLATED68'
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
import textwrap,hashlib
src67=files['v67'].read_text()
def make68(label):
    src=src67
    if label=='v67':return src
    if label.startswith('MSNDO'):
        src=make68(label[3:])
        label=label[:3]
    if label[0] in 'DO':
        x="          if self.payment_recorded(data['observation']):self.stale_order=self.pending_lines=self.cart_lines.copy()\n          elif self.required_payment_exit(data['observation']):self.stale_order=self.pending_lines=self.cart_lines.copy()"
        y="          if (self.payment_recorded(data['observation'])\n          or self.required_payment_exit(data['observation'])):self.stale_order=self.pending_lines=self.cart_lines.copy()"
        assert src.count(x)==2
        a,b,c=src.split(x)
        direct=y if 'D' in label else x
        missing=y if 'O' in label else x
        if label in ('DOF','DOX','DOP','DOA','DOS'):
            args="data['observation']"
            if label!='DOA':
                direct=direct.replace("required_payment_exit("+args+")","required_payment_exit("+args+",True)")
            if label in ('DOX','DOP','DOS'):
                phrase="or self.required_payment_exit("+args+"))):"
                assert a.count(phrase)==1
                guard="not data['replayed']"+(" and getattr(self,'plain_prefix',0)==2" if label=='DOS' else "")
                a=a.replace(phrase,"or self.required_payment_exit("+args+","+guard+"))):")
            if label=='DOP':
                missing=missing.replace("required_payment_exit("+args+")","required_payment_exit("+args+",True)")
            c=c.replace('def required_payment_exit(self,o):','def required_payment_exit(self,o,strict='+('True' if label=='DOA' else 'False')+'):')
            assert c.count("+'|'+failed+r')[.!;] '")==1
            c=c.replace("+'|'+failed+r')[.!;] '","+'|'+failed+('(?:[.!;] '+retry+')?' if strict else '')+r')[.!;] '")
        else:assert label in ('D','O','DO')
        return a+direct+b+missing+c
    head=src.index('  def message_evidence(')
    tail=src.index('  def due(',head)
    body=src[head:tail]
    def once(a,b):
        nonlocal body
        assert body.count(a)==1,a
        body=body.replace(a,b)
    if 'S' in label:
        once("        def parts(z,n=3,b=8):","        raw=next(iter(obs.values())) if isinstance(obs,dict) and len(obs)==1 and set(obs)<=channels else None\n        def parts(z,n=3,b=8):")
        once("or isinstance(obs,dict) and len(obs)==1 and set(obs)<=channels\n        and isinstance(raw:=next(iter(obs.values())),str)","or isinstance(raw,str)")
        once('and isinstance(obs,dict) and len(obs)==1 and set(obs)<=channels and next(iter(obs.values()))==words','and raw==words')
    if 'M' in label:
        body=body.replace('isinstance(obs,dict)','mapping')
        once('if obs is None or mapping and','if obs is None or (mapping:=isinstance(obs,dict)) and')
    if label[-1] in 'NWLQ':
        test="re.search('message|'+suffix,k,re.I)"
        specific="re.fullmatch('(?:message|'+suffix+')[_ -](?:count|version|id)',k,re.I)"
        typecheck='type(x)==int and x>=0'
        if label[-1]=='W':specific='True'
        if label[-1]=='L':specific="re.search('[_ -](?:count|version|id)$',k,re.I)"
        if label[-1]=='Q':typecheck='True'
        once('sum(1 for k in obs if '+test+')','sum(1 for k,x in obs.items() if '+test+' and not('+typecheck+' and '+specific+'))')
    else:assert label in ('M','S','MS')
    return src[:head]+body+src[tail:]
for label in ('N','MN','SN'):
    a=d.h.load(files['v67'])
    full=make68(label)
    fragment=textwrap.dedent(full[full.index('  def message_evidence('):full.index('  def due(',full.index('  def message_evidence('))])
    ns=vars(a).copy()
    exec(fragment,ns)
    a.CartGate.message_evidence=ns['message_evidence']
    examples={}
    for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('fixed','swap'),decision_text):
        result=market(n,mode,rev,dec)
        examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('isolated-'+label,norm35(dict(rows=examples,pin=a.source_digest,full=dict(bytes=len(full.encode()),sha256=hashlib.sha256(full.encode()).hexdigest()))))
    print(label,len(examples),Counter((k.split('/')[-1],r['verdict']) for k,r in examples.items() if r['orders']),flush=True)
ISOLATED68
)
(
eval "$(build67part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v68-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T8'])/('case-'+k+'.py') for k in ('D','O','DO','DOF','DOX','DOP','DOA','DOS','MSNDOX','MSNDOS',)}
"

common="$common
files['v67']=v.c.FORK/'agent_v67.py'"

measure58 <<'UNFOLDED68'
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
import textwrap,hashlib
src67=files['v67'].read_text()
def make68(label):
    src=src67
    if label=='v67':return src
    if label.startswith('MSNDO'):
        src=make68(label[3:])
        label=label[:3]
    if label[0] in 'DO':
        x="          if self.payment_recorded(data['observation']):self.stale_order=self.pending_lines=self.cart_lines.copy()\n          elif self.required_payment_exit(data['observation']):self.stale_order=self.pending_lines=self.cart_lines.copy()"
        y="          if (self.payment_recorded(data['observation'])\n          or self.required_payment_exit(data['observation'])):self.stale_order=self.pending_lines=self.cart_lines.copy()"
        assert src.count(x)==2
        a,b,c=src.split(x)
        direct=y if compact=='direct' else x
        missing=y if compact=='omitted' else x
        if label in ('DOF','DOX','DOP','DOA','DOS'):
            args="data['observation']"
            if label!='DOA':
                direct=direct.replace("required_payment_exit("+args+")","required_payment_exit("+args+",True)")
            if label in ('DOX','DOP','DOS'):
                phrase="or self.required_payment_exit("+args+"))):"
                assert a.count(phrase)==1
                guard="not data['replayed']"+(" and getattr(self,'plain_prefix',0)==2" if label=='DOS' else "")
                a=a.replace(phrase,"or self.required_payment_exit("+args+","+guard+"))):")
            if label=='DOP':
                missing=missing.replace("required_payment_exit("+args+")","required_payment_exit("+args+",True)")
            c=c.replace('def required_payment_exit(self,o):','def required_payment_exit(self,o,strict='+('True' if label=='DOA' else 'False')+'):')
            assert c.count("+'|'+failed+r')[.!;] '")==1
            c=c.replace("+'|'+failed+r')[.!;] '","+'|'+failed+('(?:[.!;] '+retry+')?' if strict else '')+r')[.!;] '")
        else:assert label in ('D','O','DO')
        return a+direct+b+missing+c
    head=src.index('  def message_evidence(')
    tail=src.index('  def due(',head)
    body=src[head:tail]
    def once(a,b):
        nonlocal body
        assert body.count(a)==1,a
        body=body.replace(a,b)
    if 'S' in label:
        once("        def parts(z,n=3,b=8):","        raw=next(iter(obs.values())) if isinstance(obs,dict) and len(obs)==1 and set(obs)<=channels else None\n        def parts(z,n=3,b=8):")
        once("or isinstance(obs,dict) and len(obs)==1 and set(obs)<=channels\n        and isinstance(raw:=next(iter(obs.values())),str)","or isinstance(raw,str)")
        once('and isinstance(obs,dict) and len(obs)==1 and set(obs)<=channels and next(iter(obs.values()))==words','and raw==words')
    if 'M' in label:
        body=body.replace('isinstance(obs,dict)','mapping')
        once('if obs is None or mapping and','if obs is None or (mapping:=isinstance(obs,dict)) and')
    if label[-1] in 'NWLQ':
        test="re.search('message|'+suffix,k,re.I)"
        specific="re.fullmatch('(?:message|'+suffix+')[_ -](?:count|version|id)',k,re.I)"
        typecheck='type(x)==int and x>=0'
        if label[-1]=='W':specific='True'
        if label[-1]=='L':specific="re.search('[_ -](?:count|version|id)$',k,re.I)"
        if label[-1]=='Q':typecheck='True'
        once('sum(1 for k in obs if '+test+')','sum(1 for k,x in obs.items() if '+test+' and not('+typecheck+' and '+specific+'))')
    else:assert label in ('M','S','MS')
    return src[:head]+body+src[tail:]
for compact in ('neither','direct','omitted'):
    a=d.h.load(files['v67'])
    full=make68('DOS')
    ns=vars(a).copy()
    for cls,name,start,end in ((a.Runtime,'act',1944,2385),(a.CartGate,'required_payment_exit',9616,9624)):
        fragment=textwrap.dedent('\n'.join(full.splitlines()[start-1:end]))
        exec('from __future__ import annotations\n'+fragment,ns)
        setattr(cls,name,ns[name])
    examples={}
    for n,form,k in itertools.product((4,11),('direct','flag','replay','missing'),outcomes):
        examples[f'{n}/{form}/{k}']=run(n,form,k,outcomes[k])
    write59('unfolded-'+compact,norm35(dict(rows=examples,pin=a.source_digest,full=dict(bytes=len(full.encode()),sha256=hashlib.sha256(full.encode()).hexdigest()))))
    print(compact,len(examples),Counter((k.split('/')[-1],v['steps'].count('pay_now'),v['finished']) for k,v in examples.items()),flush=True)
UNFOLDED68
)
```

## Recheck earlier charges and bans

Add conditions before the payment, including fully flagged edit and contact responses. Distinguish a delivered prefix from a prior waiver.

```bash
(
eval "$(build67part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v68-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T8'])/('case-'+k+'.py') for k in ('DOX','DOP','DOA','DOS','MSNDOS',)}
"

common="$common
files['v67']=v.c.FORK/'agent_v67.py'"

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
)
```

## Follow both changes through the same episode

Measure all merchant requests and simulated model calls with the original shopper, the two isolated changes and their combination. A blocked request cannot receive the subsequent payment response.

```bash
(
eval "$(build67part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v68-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T8'])/('case-'+k+'.py') for k in ('MSN','DOS','MSNDOS',)}
"

common="$common
files['v67']=v.c.FORK/'agent_v67.py'"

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
)
```

## Isolate invalid ordinals

Test the actual store transport with a local method substitution. The test shop requires the next expected ordinal. Record the four policies including the failures.

```bash
(
eval "$(build67part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v68-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T8'])/('case-'+k+'.py') for k in ('MSNDOS',)}
"

common="$common
files['v67']=v.c.FORK/'agent_v67.py'"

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
import textwrap
raw=files['v67'].read_text()
fragment=textwrap.dedent(raw[raw.index('  def call(self,name:str,args:Row)'):raw.index('  def keep_gap(',raw.index('  def call(self,name:str,args:Row)'))])
assert fragment.count("isinstance(data.get('step'),int)")==1
for policy in ('control','integer','stop','all'):
    a=d.h.load(files['v67'])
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
    write59('ordinal-'+policy,norm35(dict(rows=examples,pin=a.source_digest)))
    print(policy,len(examples),Counter((t['steps'].count('pay_now'),bool(t['wrong_step']),t['finished']) for t in examples.values()),flush=True)
EVENT68
)
```

## Test quoted and conditional approvals

Substitute only the grant reader in the disposable module. Preserve both the failure and the loss of legitimate approvals.

```bash
(
eval "$(build67part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v68-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T8'])/('case-'+k+'.py') for k in ('MSNDOS',)}
"

common="$common
files['v67']=v.c.FORK/'agent_v67.py'"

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
)
```

## Run the financial change independently

Run the same product and role probes without the change to historical replies.

```bash
(
eval "$(build67part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v68-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T8'])/('case-'+k+'.py') for k in ('DOS',)}
"

common="$common
files['v67']=v.c.FORK/'agent_v67.py'"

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
for label in files:
    a=d.h.load(files[label])
    examples={}
    for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('fixed','swap'),decision_text):
        result=market(n,mode,rev,dec)
        examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('labels-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter((k.split('/')[-1],r['verdict']) for k,r in examples.items() if r['orders']),flush=True)
LABELS67
)
(
eval "$(build67part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v68-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T8'])/('case-'+k+'.py') for k in ('DOS',)}
"

common="$common
files['v67']=v.c.FORK/'agent_v67.py'"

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
)
```

## Repeat the counters and quoted approvals

Preserve the control cases that expose a loss when the two changes are combined.

```bash
(
eval "$(build67part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v68-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T8'])/('case-'+k+'.py') for k in ('DOS',)}
"

common="$common
files['v67']=v.c.FORK/'agent_v67.py'"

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
)
(
eval "$(build67part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v68-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T8'])/('case-'+k+'.py') for k in ('DOS',)}
"

common="$common
files['v67']=v.c.FORK/'agent_v67.py'"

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
)
```

## Replay customer and budget controls on DOS

Use both delivery modes and the same original conversation limits.

```bash
(
eval "$(build67part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v68-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T8'])/('case-'+k+'.py') for k in ('DOS',)}
"

common="$common
files['v67']=v.c.FORK/'agent_v67.py'"

for n in 1 2 3 7 21;do
    eval "$(pinned67 plan "$n" | sed -n '/^measure58 /,/^[A-Z]*67$/p' | sed "s/^for label in .*/for label in ('DOS',):/")"
done
eval "$(pinned67 plan 6 | sed 's/^simulation63 .* <</simulation63 DOS <</')"
)
simulation63 DOS <<'BUDGET67'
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
```

## Apply the same regression tests to DOS

Run after defining repeat68. The sample outputs are bound to each trial SHA-256 separately.

```bash
repeat68 10 DOS
repeat68 11 DOS
repeat68 12 DOS
repeat68 13 DOS
repeat68 14 DOS
repeat68 15 DOS
repeat68 16 DOS
repeat68 17 DOS
```

## Check the DOS peer inventory

Check the frozen working paths before and after the disposable comparison. Retain the complete peer list. Store verified intermediate results in temporary files.

```bash
repeat68 18 DOS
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
pin='c659ecd2781e5bf92d52071bbbd588f6c2d80595884d22aae9dec88028bed284'
assert all(hashlib.sha256(x.read_bytes()).hexdigest()==pin for x in working)
peers=set((builder.ROOT/'winners').rglob('agent.py'))
peers.update(builder.ROOT/r['artifact'] for r in prior.read(builder.SIX)['candidates'])
for line in builder.LINES:
    if line!='fork_4':
        folder=builder.ROOT/'forks'/line
        peers.update(folder.glob('agent_v*.py'))
        peers.add(folder/'dist/agent.py')
import marshal,tempfile
from concurrent.futures import ProcessPoolExecutor
def store_features(path):
    before,fp=c.stable_peer(path)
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
        assert fn is c.stable_peer
        return Stored(super().submit(store_features,*args,**kw))
with tempfile.TemporaryDirectory(dir=root/'v68-plan') as cache,Pool(max_workers=8) as pool:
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
        src=Path('/tmp/oro-f4-v1/v68-plan')/('case-'+arm+'.py')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==trial
        assert all(f.read_bytes()==(root.parent/'agent_v67.py').read_bytes() for f in working)
        with tempfile.TemporaryDirectory(dir=root/'v68-plan',prefix='current-scan-') as tmp:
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
            (root/'v68-plan/out'/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)

python3 -IB -c "$program" <<'SCAN66'
DOS dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce
done
SCAN66
```

## Test the chosen grammar and a fresh shop panel

Check default and opted-in behavior including malformed inputs. Measure per-call CPU time on repeated sentences, then exercise the actual work loop using new failure and status forms.

```bash
(
eval "$(build67part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v68-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T8'])/('case-'+k+'.py') for k in ('D','O','DO','DOS',)}
"

common="$common
files['v67']=v.c.FORK/'agent_v67.py'"

measure58 <<'LEX68'
import dispatch27 as d
from time import thread_time_ns
from statistics import median
import itertools,hashlib
models={k:d.h.load(path)for k,path in files.items()}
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
    extended=[bool(fn(None,x,True))for x,_,_ in audit] if label=='DOS' else old
    assert old==[u for _,u,_ in audit]
    assert extended==[v if label=='DOS' else u for _,u,v in audit]
    facts[label]=dict(digest=hashlib.sha256(bytes(old)+bytes(extended)).hexdigest(),default=sum(old),enabled=sum(extended))
cases=dict(new=audit[0][0],old=audit[2][0],progress=audit[3][0],negative=audit[9][0],blank={},null=None,
           long={'ok':False,'notice':'Your checkout failed. '+'Never retry. '*2048+'You must exit.'},
           extra={'ok':False,'notice':'Payment failed.'+' '*8000+'You must exit.'})
series={k:{i:[] for i in cases}for k in models}
for n in range(11):
    arms=sorted(models)
    for k in arms[n%5:]+arms[:n%5]:
        fn=models[k].CartGate.required_payment_exit
        for i,o in cases.items():
            start=thread_time_ns()
            if k=='DOS':
                for _ in range(80):fn(None,o,True)
            else:
                for _ in range(80):fn(None,o)
            elapsed=(thread_time_ns()-start)//80
            if n:series[k][i].append(elapsed)
medians={k:{i:int(median(x))for i,x in row.items()}for k,row in series.items()}
write59('grammar',dict(pins={k:a.source_digest for k,a in models.items()},n=len(audit),facts=facts,samples=series,median_ns=medians))
print(len(audit),facts,medians)
LEX68
)
(
eval "$(build67part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v68-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T8'])/('case-'+k+'.py') for k in ('DOS',)}
"

common="$common
files['v67']=v.c.FORK/'agent_v67.py'"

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
)
```

## Verify the decision

For a fresh experiment, inspect the changes before placing --write after the standalone dash. Retain the checked-in inputs for an exact verification. Repeated timing and inventory measurements may have different bytes.

```bash
python3 -IB - <<'VERIFY68'
from pathlib import Path
import json,sys,hashlib,collections
from collections import Counter
out=Path('forks/fork_4/analysis/v68-plan/out')
def read(key,folder=out):return json.loads((folder/(key+'.json')).read_bytes())
import subprocess,ast,re
assert __debug__
root=out.parents[2]
frozen=root/'analysis/v67-build/out'
plan=root/'analysis/v67-plan/out'
history=root/'analysis/v58-build/out'
rev='d4e48872baa1f800c86240b3ab1de91f543ed36b'
def sha(data):return hashlib.sha256(data).hexdigest()
def digest(obj):return sha(json.dumps(obj,sort_keys=True,default=sorted).encode())
raw=(root/'agent_v67.py').read_bytes()
for p in (root/'agent_v67.py',root/'agent.py',root/'dist/agent.py'):
    assert raw==p.read_bytes()==subprocess.check_output(['git','show',rev+':'+str(p)])
control=sha(raw)
arms=read('variants')
tag='DOS'
pin=arms[tag]["sha256"]
reference=read("verified",plan)
from functools import lru_cache
def fixture(name,arm):
    if arm!='v67':return read(name+'-'+arm)
    return read(name+'-RKY',plan)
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
assert len(arms)==18 and all(z['bytes']<900000 for z in arms.values())
assert arms['v67']==dict(sha256=control,bytes=len(raw))==read('verified',frozen)['identity']==read('dependencies')['origin']
assert reference['selected']=='RKY' and reference['candidate']==arms['v67']
for directory,inputs in ((frozen,read('verified',frozen)['evidence']),(plan,reference['inputs'])):
    assert all(sha((directory/k).read_bytes())==v for k,v in inputs.items())
src67=raw.decode()
recipe=(out.parent/'replay.md').read_text()
exec('def make68(label):'+recipe.split('def make68(label):',1)[1].split('\ndef variant(tag):',1)[0])
for k,expected in arms.items():
    data=make68(k).encode()
    assert dict(bytes=len(data),sha256=sha(data))==expected,k
before,after=map(ast.parse,(src67,make68(tag)))
def methods(tree):return {c.name+'.'+a.name:ast.dump(a) for c in tree.body if isinstance(c,ast.ClassDef) for a in c.body if isinstance(a,ast.FunctionDef)}
A,B=map(methods,(before,after))
changed={k for k in A if A[k]!=B[k]}
assert A.keys()==B.keys() and len(A)==1241 and changed=={'Runtime.act','CartGate.required_payment_exit'}
for p in sorted(out.glob('*.json')):
    if p.stem=='verified':continue
    data=read(p.stem)
    k=p.stem.split('-')[-1]
    if k in ('meaning','editscope') or p.stem.startswith(('unfolded-','isolated-','ordinal-')):k='v67'
    if 'artifact' in data:assert data['artifact']==arms[k],p
    if 'pin' in data:assert data['pin']==arms[k]['sha256'],p
mix=methods(ast.parse(make68('MSNDOS')))
assert {k for k in A if A[k]!=mix[k]}==changed|{'CartGate.message_evidence'}
assert choice==dict(bytes=899991,sha256='dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce')
assert len(read('dependencies')['nodes'])>=320
def rows(panel,label):return read(panel+'-'+label)['rows']
def tally(book):return [sum(y['verdict']==want for y in book.values())for want in ('correct_order','approval_missing')]
def same(panels):
    data={}
    for name in panels:
        x,y=cases(name,'v67'),cases(name,tag)
        assert x==y,name
        data[name]=dict(n=len(x),changed=0)
    return data
results=same(reference['compared'])
supp=same(reference['supplement'])
assert sum(s['n']for s in results.values())==1692 and sum(s['n']for s in supp.values())==1185+91
for name,n in [('basket',198),('indmarket',162),('newmarket',270),('contract',114),('revoke',84),('choice-caller',180),('choice-limits',170),('choice-owners',108),('proof',52),('reserve',128)]:
    assert cases(name,'v67')==cases(name,tag) and len(cases(name,tag))==n,name
for name in 'newshop cross extension collision siblings travel wider actors effect endnotice noticewide dispatch mixed lastturn window money ledger-control paymentflow'.split():
    fi='paymentflow-baseline' if name=='paymentflow' else name
    assert rows(fi,tag)==read(name+'-source',frozen)['rows'],name
tag='MSNDOS'
for arm in ('DOS','MSNDOS'):
    gate=read('scan-'+arm)
    team=read('origin-'+arm)
    assert gate['ok'] and gate['artifact_sha256']==arms[arm]['sha256']==team['sha256']
    assert team['static_checks_pass'] and team['team']['unique_unexplained_matches']==0
for name in 'newshop cross extension collision siblings travel wider actors effect endnotice noticewide dispatch mixed lastturn window money ledger-control paymentflow complete budget67 labels funds'.split():
    fi='paymentflow-baseline' if name=='paymentflow' else name
    assert rows(fi,'DOS')==(read(name+'-source',frozen)['rows'] if name!='funds' else rows(fi,'MSNDOS')),name
for k in reference['compared']|reference['supplement']:
    assert cases(k,'MSNDOS')==cases(k,'v67'),k
for k in 'basket indmarket newmarket contract revoke choice-caller choice-limits choice-owners proof reserve'.split():
    assert cases(k,'MSNDOS')==cases(k,'v67'),k
for k in ('fields','labels','metanotice'):assert rows(k,'DOS')==rows(k,'v67')
market={}
for k,n,before,after,changes in [('labels',336,[96,84],[96,36],48),('fields',408,[168,192],[168,108],90)]:
    x,y=rows(k,'v67'),rows(k,tag)
    assert rows(k,'M')==rows(k,'S')==rows(k,'MS')==x
    assert y==rows(k,'MSN') and len(x)==n and x.keys()==y.keys()
    assert tally(x)==before and tally(y)==after
    dif={i for i in x if x[i]!=y[i]}
    assert len(dif)==changes
    for i in dif:
        a,b=x[i],y[i]
        assert a['verdict']!='correct_order' and not b['orders']
        assert b['wire']==(a['wire'][:-1] if a['orders'] else a['wire'])
        assert all(a[t]==b[t]for t in ('fields','details','lines','seen','total','messages'))
    market[k]=dict(n=n,before=before,after=after,changed=changes,removed=before[1]-after[1])
    if k=='labels':
        assert x==read('labels-source',frozen)['rows']
        assert {i.split('/')[-1] for i in dif}=={'count','pointer','version','sku'}
        assert all(rows(k,arm)==y for arm in ('MSW','MSL','MSQ'))
    else:
        for alt,vals,loss in [('MSW',[156,90],{'named_code','slot'}),('MSL',[162,102],{'named_code'}),('MSQ',[162,54],{'text_alias'})]:
            q=rows(k,alt)
            assert tally(q)==vals
            assert {i.split('/')[-1] for i in x if x[i]['verdict']=='correct_order' and not q[i]['orders']}==loss
for arm,n in [('N',900105),('MN',900051),('SN',900032)]:
    payload=make68(arm).encode()
    assert len(payload)==n and read('isolated-'+arm)['full']==dict(bytes=n,sha256=sha(payload))
    assert rows('isolated',arm)==rows('labels',tag)
traces=read('reachability')
assert traces['MSN']==traces[tag] and len(traces['v67'])==len(traces[tag])==15
for k in ('ticket','code','hidden'):
    for arm in ('v67',tag):
        v=traces[arm][k]
        assert v['trace'][0]['name']=='agent_main' and [r for r in v['trace'] if r['name']=='message_evidence' and r['step']==18][-1]['consent']==(arm=='v67')
        assert v['row']['orders']==([19,24] if arm=='v67' else [] if k=='ticket' else [23])
notice={}
for t,expected in [('v67',12),(tag,48)]:
    z=rows('metanotice',t)
    assert len(z)==360 and sum(v['contacts']==2 for v in z.values())==expected
    for i,r in z.items():
        n,batch,limit,kind,ack=i.split('/')
        active=kind=='cancel' or t==tag and kind in ('direct','new','withdraw')
        assert r['pre'] and r['contacts']<=int(limit)
        assert r['contacts']==1+int(active and limit=='2')
        assert r['proven']==(r['contacts']==2 and r['ack'])
    notice[t]=dict(n=len(z),sent=expected,confirmed=sum(v['proven']for v in z.values()))
assert rows('metanotice','MSN')==rows('metanotice',tag)
dialogues={}
for k,n,form,attempts,expected in [('complete',128,'shadow',[70,65],[22,8,2,.033529,-2]),('budget67',96,'both',[46,41],[22,8,2,.033529,-2])]:
    x=read(k+'-source',frozen)['rows']
    y=rows(k,tag)
    assert len(x)==n and x.keys()==y.keys()
    dif={i for i in x if x[i]!=y[i]}
    assert len(dif)==6 and all(v['final'] and not v['overrun'] and not v['errors'] for v in y.values())
    assert [sum(len(q['orders']) for q in z.values())for z in (x,y)]==attempts
    for i in dif:
        a,b=x[i],y[i]
        assert a['orders'][0]==a['quotes'][0]['step']+1 and i.split('/')[1]==form
        assert b['messages']<=int(i.split('/')[2]) and len(b['orders'])<=len(a['orders'])
        if b['orders']:
            assert len(b['quotes'])==2 and b['quotes'][-1]['data']['observation']=={'value':'Yes, proceed.'}
            assert b['orders']==[b['quotes'][-1]['step']+1] and b['final']==a['final']
    ds={p:round(sum(y[i][p]-x[i][p] for i in x),6)for p in ('calls','steps','messages','cost','pass_')}
    assert list(ds.values())==expected
    dialogues[k]=dict(n=n,changed=len(dif),attempts=attempts,delta=ds,later=sum(bool(y[i]['orders'])for i in dif),raw=[sum(v['pass_']for v in z.values())for z in (x,y)])
payments={}
for k,n,cur,attempts,closed,patterns in [
    ('funds',112,8,[78,70],106,{'failed','declined'}),
    ('event',204,12,[170,158],194,{'exact','punct','changed'}),
    ('prefix',72,4,[62,58],66,{'exact'})]:
    x=rows(k,'v67')
    y=rows(k,tag)
    assert len(x)==n and x.keys()==y.keys() and y==rows(k,'DOS')
    if k=='funds':
        assert x==read(k+'-source',frozen)['rows']
        for arm,size in [('neither',900109),('direct',900050),('omitted',900050)]:
            assert read('unfolded-'+arm)['full']['bytes']==size and rows('unfolded',arm)==y
            raw68=make68('DOS')
            for variant,tail in [('direct',',True'),('omitted','')]:
                if arm==variant:continue
                old="          if (self.payment_recorded(data['observation'])\n          or self.required_payment_exit(data['observation']"+tail+")):self.stale_order=self.pending_lines=self.cart_lines.copy()"
                new="          if self.payment_recorded(data['observation']):self.stale_order=self.pending_lines=self.cart_lines.copy()\n          elif self.required_payment_exit(data['observation']"+tail+"):self.stale_order=self.pending_lines=self.cart_lines.copy()"
                assert raw68.count(old)==1
                raw68=raw68.replace(old,new)
            assert read('unfolded-'+arm)['full']==dict(bytes=len(raw68.encode()),sha256=sha(raw68.encode()))
    if k!='prefix':
        assert x==rows(k,'D')==rows(k,'O')==rows(k,'DO')
        assert rows(k,'MSNDOX')==rows(k,'DOX')
    assert [sum(t['steps'].count('pay_now')==2 for t in s.values()) for s in (x,y)]==attempts
    assert all(sum(bool(t['finished']) for t in s.values())==closed for s in (x,y))
    bad=[i for i in x if x[i]['errors'] or x[i]['wrong_step']]
    assert len(bad)==(4 if k=='event' else 0)
    assert all('/bool/' in i and x[i]['wrong_step'][0]['step']==2 and x[i]['wrong_step'][0]['expected']==4 for i in bad)
    dif={i for i in x if x[i]!=y[i]}
    assert len(dif)==cur and dif=={i for i in x if i.split('/')[1] in ('direct','flag') and i.split('/')[-1] in patterns}
    for i in dif:
        u,v=x[i],y[i]
        assert u['steps']==['set_bag','contact_shopper','pay_now','pay_now'] and v['steps']==u['steps'][:3]+['skip_sale']
        assert u['wire'][:3]==v['wire'][:3] and v['wire'][3]==dict(name='skip_sale',args={})
        assert u['finished'] and v['finished'] and not v['wrong_step'] and not v['errors']
        assert all(u.get(j)==v.get(j)for j in ('messages','calls','later'))
        assert v['observed']['pending'] and not u['observed']['pending']
    payments[k]=dict(n=n,changed=cur,second=attempts,finished=closed,invalid=len(bad))
    for arm,nums in [('DOX',[8,14,14]),('DOP',[12,20,14]),('DOA',[12,20,18])]:
        z=rows(k,arm)
        d={i for i in z if z[i]!=x[i]}
        assert len(d)==nums[['funds','event','prefix'].index(k)]
        if k=='prefix':
            assert all(z[i]['steps'][-1]=='skip_sale' for i in d)
            assert all(i in d for i in x if i.split('/')[1] in ('chainban','chainfee','chainpaid') and i.endswith('/exact'))
            assert all((i in d)==(arm=='DOA')for i in x if i.split('/')[1] in ('chainreplay','chainfine')and i.endswith('/exact'))
    if k!='prefix':
        q=rows(k,'DOF')
        assert {i for i in q if q[i]!=x[i]}=={i for i in dif if '/direct/'in i}
for arm,count,wrong,closed in [('control',30,8,34),('integer',38,0,42),('stop',30,0,34),('all',10,0,12)]:
    z=rows('ordinal',arm)
    assert len(z)==48 and sum(r['steps'].count('pay_now')==2 for r in z.values())==count
    assert sum(bool(r['wrong_step'])for r in z.values())==wrong and sum(bool(r['finished']) for r in z.values())==closed
    if arm in ('stop','integer'):
        x=rows('ordinal','control')
        assert {i for i in x if x[i]!=z[i]}=={i for i in x if '/bool/' in i}
        assert all((r['steps'].count('pay_now')==2)==(arm=='integer')for i,r in z.items()if '/bool/'in i)
    payments['ordinal-'+arm]=dict(n=48,second=count,wrong=wrong,finished=closed)
x=rows('joint','v67')
m=rows('joint','MSN')
d=rows('joint','DOS')
y=rows('joint',tag)
assert len(x)==96 and all(y[i]==(d[i] if '/plain/'in i else m[i]) for i in x)
for t,expected in [('v67',[0,380,883,186,2]),('MSN',[48,332,775,90,50]),('DOS',[4,380,883,182,6]),(tag,[52,332,775,86,54])]:
    z=rows('joint',t)
    vals=[sum(r!=x[i]for i,r in z.items()),sum(len(r['wire'])for r in z.values()),sum(r['calls']for r in z.values()),sum(r['steps'].count('pay_now') for r in z.values()),sum(r['steps'].count('skip_sale') for r in z.values())]
    assert vals==expected and sum(bool(r['finished']) for r in z.values())==92
    assert all(not r['wrong_step'] and not r['errors'] for r in z.values())
    payments['joint-'+t]=dict(n=96,changed=vals[0],actions=vals[1],calls=vals[2],buy=vals[3],exit=vals[4],finished=92)
for i,r in y.items():
    c=i.split('/')[2]
    assert r['messages']==x[i]['messages'] and r['wire'][:2]==x[i]['wire'][:2]
    if c in ('cancel','pending','refusal'):assert r['steps'][2:]==['skip_sale']
    if c in ('approval','quoted'):assert r==x[i] and r['steps'].count('pay_now')==2
for policy,plain_totals,combined in [('control',[50,34],[48,24]),('anchor',[4,0],[4,0]),('reported',[46,18],[42,0])]:
    xs=rows('reported-'+policy,'v67')
    ys=rows('reported-'+policy,tag)
    assert len(xs)==len(ys)==108 and tally(xs)==plain_totals and tally(ys)==combined
    assert xs==rows('reported-'+policy,'DOS')
    if policy=='control':
        lost=[i for i in xs if xs[i]['verdict']=='correct_order' and not ys[i]['orders']]
        assert sorted(lost)==['1/switch-number','3/switch-number']
        assert all(xs[i]['verdict']=='approval_missing' for i in xs if i.endswith('/he-plain'))
        assert all(not xs[i]['orders'] for i in xs if i.endswith('/nocomma-plain'))
tag='DOS'
market['reported']=dict(n=108,control=[50,34],combined=[48,24],lost=2)
grammar=read('grammar')
assert grammar['n']==6912 and all(arms[k]['sha256']==v for k,v in grammar['pins'].items())
for k,item in grammar['facts'].items():
    assert item['default']==864 and item['enabled']==(1728 if k=='DOS' else 864)
    for i,series in grammar['samples'][k].items():
        assert len(series)==10 and int(__import__('statistics').median(series))==grammar['median_ns'][k][i]
        assert grammar['median_ns'][k][i]-grammar['median_ns']['v67'][i]<20000000
x=rows('newfunds','v67')
y=rows('newfunds','DOS')
assert len(x)==len(y)==144
dif={i for i in x if x[i]!=y[i]}
assert len(dif)==18 and dif=={i for i in x if i.split('/')[1] in ('direct','flag') and i.split('/')[-1] in ('plain','strict','exit')}
for i in dif:
    assert x[i]['steps'][3:]==['pay_now'] and y[i]['steps'][3:]==['skip_sale'] and x[i]['wire'][:3]==y[i]['wire'][:3]
    assert x[i]['later']==y[i]['later'] and x[i]['finished'] and y[i]['finished']
assert all(not r['wrong_step'] and not r['errors'] for r in y.values())
assert [sum(v['steps'].count('pay_now')==2 for v in group.values()) for group in (x,y)]==[120,102]
assert all(sum(bool(v['finished']) for v in group.values())==135 for group in (x,y))
payments['newfunds']=dict(n=len(y),changed=len(dif),second=[sum(r['steps'].count('pay_now')==2 for r in t.values())for t in (x,y)],finished=sum(bool(r['finished']) for r in y.values()))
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
for arm in ('MSNDOS',tag):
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
for name in ('meaning','editscope'):assert read(name)['trials']==read(name,plan)['trials']
from statistics import median
for file,tested in [('clockDOS','DOS'),('clockMSNDOS','MSNDOS'),('depthclock','MSNDOS')]:
    clock=read(file)
    assert not clock['flags'] and all(arms[k]['sha256']==v for k,v in clock['pins'].items())
    for t,r in clock['samples'].items():
        assert all(len(y)==8 and int(median(y))==clock['median_ns'][t][k]for k,y in r.items())
        assert len(r)==8
    assert max(v-clock['median_ns']['v67'][k] for k,v in clock['median_ns'][tested].items())<20000000
inputs={p.name:sha(p.read_bytes()) for p in sorted(out.glob('*.json')) if p.name!='verified.json'}
assert len(inputs)==248,len(inputs)
manifest=dict(inputs=inputs,freeze=rev,control=control,candidate=choice,selected=tag,compared=results,supplement=supp,rejected_combination=dict(tag='MSNDOS',market=market,dialogues=dialogues,notice=notice),payments=payments,retained=180,observations=18328,release='hold',paid=False,submitted=False)
if sys.argv[1:]==['--write']:(out/'verified.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
assert manifest==read('verified')
print(len(inputs),choice,sum(x['n'] for x in results.values()),sum(x['n'] for x in supp.values()))
VERIFY68
```

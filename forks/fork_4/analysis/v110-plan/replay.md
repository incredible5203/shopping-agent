# Replay the v109 investigation

Use the full repository history, Python 3.12 and Unix process support in an isolated checkout at the decision commit. Run from the private repository root. Start with empty scratch at `/tmp/oro-f4-v1/v110-plan` and separate output from the reference records. U loads the byte-verified local archive. V is an older fixture for its original driver assertions. The first combined trial is `pick`. `selected` is the intermediate trial under `final`. Both were rejected. The next trial `approved` under `safe` was also rejected when richer receipts exposed losses. The directory is a historical trial name. The final development choice is `chosen` under `chosen`, with full reconciliation in `chosen-map`. The `econ` cells set the earlier driver variables to this last trial. Use `variant(chosen)` in the common cell to reconstruct those bytes. All experiments use disposable in-memory source or scratch files, scripted shoppers, simulated model requests and local storefronts. No external actions or credentials are required.

The exploratory passes began on the committed v109 source while the second public comparison was running. The source and distribution matched by hash. The archive replay, inventory reconciliation and the final checks bind all results to that frozen artifact. Every paired run starts an independent simulation. Inputs remain fixed and tool replies are produced by the scripted environment for the actual arguments. Generated traces include calls after a divergence only in the new simulation. Check all verdicts by scenario, including ungraded and held outcomes. Repeated execution may change timings or emission order. The first failed designs remain part of the results.

```bash
python3 -IB - <<'REPLAY'
from pathlib import Path
import re,sys,subprocess
s=Path('forks/fork_4/analysis/v110-plan/replay.md').read_text()
parts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",s,re.S|re.M))
for k,v in parts.items():compile(v,k,'exec')
for k in parts:
    if k!='common':subprocess.run([sys.executable,'-IB','-'],input=(parts['common']+'\n'+parts[k]).encode(),check=True)
REPLAY
```

### common

```python
from pathlib import Path
import subprocess,sys,re,hashlib,json
F=Path('forks/fork_4');L=F/'analysis'
freeze_commit='560d4235c37f71de4eaeb85690ae2f1eea24e9f4'
def blob(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
def digest(b):return hashlib.sha256(b).hexdigest()
def cells(b):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",b.decode(),re.S|re.M))
d=L/'v109-build'
book=blob(freeze_commit,d/'replay.md')
build9=cells(book)
exec(build9['common'])
verified=json.loads(blob(freeze_commit,d/'out/verified.json'))
assert digest(book)==verified['recipe']
current=(F/'agent_v109.py').read_bytes()
assert current==candidate==blob(freeze_commit,F/'agent_v109.py')==blob(verified['source'],F/'agent.py')==blob(freeze_commit,F/'dist/agent.py')
version=json.loads(blob(freeze_commit,F/'agent_v109.json'))
assert version['artifact']==verified['identity']and version['version']==109
def records(k):
    key=k+'.csv'
    if key not in verified['files']:key+='.xz'
    b=(d/'out'/key).read_bytes()
    assert digest(b)==verified['files'][key]
    return rows(lzma.decompress(b)if key.endswith('.xz')else b)
out=L/'v110-plan/out'
work=Path('/tmp/oro-f4-v1/v110-plan')
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
jobs0=jobs.copy()
cases106=study6

def variant(arm):
    s=current.decode()
    def change(a,b):
        nonlocal s
        assert s.count(a)==1,(a,s.count(a))
        s=s.replace(a,b)
    if 'H'in arm or 'J'in arm:
        change("'stale','partial','replayed')+(('about_text',)","'stale','partial','replayed','merchant_id','product_id','variant_id','market','seller','specs','surface','sheen','texture','coating','pattern','voltage')+(('about_text',)")
        change("if k in ('attributes','specifications')and type(x)is dict else x.strip()","if k in ('attributes','specifications','specs')and type(x)is dict else x.strip()")
    if 'J'in arm:
        change("b in ('material','color','finish')and type(y)is str", "b in ('material','color','finish','surface','sheen','coating','texture','pattern')and type(y)is str")
        change("else x.strip()if k=='about_text' and type(x)==str", "else x.strip().casefold()if k in ('surface','sheen','coating','texture','pattern')and type(x)is str else x.strip()if k=='about_text' and type(x)==str")
    if 'C'in arm:
        change("  currency=u or self.money\n  charges=self.charges","""  currency=u or self.money
  if currency and any('currency'in obj and (type(val:=obj['currency'])is not str or val.strip().upper()!=str(currency).strip().upper())for obj in layers+[self.rows.get(j,{})for j in ln]):return
  charges=self.charges""")
    if 'N'in arm:
        change("   denied|=any(layer.get(k,True)",r"""   if any(_words(k)in ('notice','message','status')and type(v)is str and re.fullmatch(r'(?:(?:the )?(?:cart|basket|bag|update) (?:is )?)?(?:(?:not (?:yet )?confirmed)|(?:still )?pending|awaiting confirmation|unconfirmed)[.!]?',v.strip(),re.I)for k,v in layer.items()):return True
   denied|=any(layer.get(k,True)""")
    if 'A'in arm:
        change("    if re.search(r'\\b(estimated|projected|approximate)\\b',key):return",r"""    if re.search(r'\b(estimated|projected|approximate)\b',key):return
    if type(v)is str and re.search(r'[-−+]',v) or type(v)in (int,float) and not 0<=v<float('inf'):return
    if type(v)is dict and (any(_words(z)in ('min','max','maximum','upper','lower','range','rate','estimate')for z in v)or 'currency'in v and v['currency']!=currency):return""")
    if 'B'in arm:
        change("    if re.search(r'\\b(estimated|projected|approximate)\\b',key):return",r"""    if re.search(r'\b(estimated|projected|approximate)\b',key):return
    if type(v)is str and 'discount'not in key and re.search(r'[-−]',v) or type(v)in(int,float)and not 0<=v<float('inf') and 'discount'not in key:return
    if type(v)is dict and (any(_words(z)in ('min','max','maximum','upper','lower','range','rate','estimate')for z in v)or 'currency'in v and v['currency']!=currency):return""")
    if 'R'in arm or 'Q'in arm:
        change("  due=set()\n  for k,v in d.items():",r"""  if any(k in d for k in ('tax_included','taxIncluded'))or type(d.get('tax'))is dict:
   if not rc or d.get('ok')is not True or not ln or set(d)-{'cart','ok','currency','total','tax','tax_included','taxIncluded'}or not {'cart','total','tax','currency'}<=set(d)or 'tax_included'in d and 'taxIncluded'in d:return
   inc=d.get('tax_included',d.get('taxIncluded',False))
   v=d['tax']
   if type(inc)is not bool or type(currency)is not str or not re.fullmatch('[A-Z]{3}',currency)or type(d['total'])not in (int,float) or not 0<d['total']<1e10:return
   if type(v)is dict:
    if set(v)-{'amount','minimum','currency'}or v.get('currency')!=currency or type(m:=v.get('minimum',0))not in(int,float)or not 0<=m<1e10:return
    v=v.get('amount')
   else:m=0
   if type(v)not in (int,float)or not m<=v<=d['total'] or any(type(self.basket_price(j))not in(int,float)or self.basket_price(j)<=0 or self.rows[j].get('currency')!=currency for j in ln):return
   d=dict(d,tax=0 if inc else v)
   d.pop('tax_included',None);d.pop('taxIncluded',None)
  due=set()
  for k,v in d.items():""")
    if 'Q'in arm:
        change("or type(d.get('tax'))is dict:", "or type(d.get('tax'))is dict and 'minimum'in d['tax']:")
        change("   d=dict(d,tax=0 if inc else v)", """   if type(d.get('cart'))is not list or len(d['cart'])!=len(ln)or len(layers)!=1 or any(set(x)!={'sku','qty'}or type(x['qty'])is not int or type(x['sku'])is not str or ln.get(x['sku'])!=x['qty']for x in d['cart']):return
   if any(type(y)not in (int,float) or not 0<=y<1e10 or y!=round(y,2)for y in [m,v,d['total']]+[self.basket_price(j)for j in ln]):return
   d=dict(d,tax=0 if inc else v)""")
    if 'T'in arm or 'P'in arm:
        change("a['title'].casefold()==t.name.casefold()","a['title'].strip(' ').casefold()==t.name.casefold()")
        change("t.name.casefold()==row['title'].casefold()]","t.name.casefold()==row['title'].strip(' ').casefold()]")
    if 'P'in arm or 'D'in arm:
        change(" and str(self.rows.get(i,{}).get('title','')).casefold()==t.name.casefold()]",""" and ((v:=str(self.rows.get(i,{}).get('title',''))).casefold()==t.name.casefold() or getattr(self,'source_lines',False) and len(self.items)==2 and v.strip(' ').casefold()==t.name.casefold()and not self.line_owners([i])[i]and set(self.rows[i])=={'sku','title','price','stock','currency',t.musts[0].partition(':')[0]}and self.basket_owners(i))]""".replace("and set(self.rows[i])","and len(t.musts)==1 and type(t.musts[0])is str and set(self.rows[i])"))
    if 'W'in arm:
        change("  if wr:\n   self.checked_at=None","  if wr:\n   self.checked_at=None\n   if not {'currency','cart','total','ok'}<=set(d):return")
    return s.encode()
pick='JCNBQP'
arms0=['U','H','J','C','N','A','B','R','Q','T','D','P','CN','CNAR','JCNBQ',pick,'W']
for arm in arms0:assert len(variant(arm))<900000
flow_arms=['U',pick]
main_arms=['U','J','C','N','B','Q','P',pick]

selected='JNBQP'
assert digest(variant(pick))=='4080ad4270b5ca770de9a87e7c4a1d45799e42f0f04a03ee8bc8bcb22f51da8d'
approved='JNBP'
assert len(variant(approved))<900000

base0=variant
def variant(arm):
    if 'L'not in arm:return base0(arm)
    b=base0(arm.replace('L','B'))
    first=b"if type(v)is dict and (any(_words(z)in ('min','max','maximum','upper','lower','range','rate','estimate')for z in v)or 'currency'in v and v['currency']!=currency):return"
    assert b.count(first)==1
    return b.replace(first,b"""if type(v)is dict and ('currency'in v and v['currency']!=currency or any(_words(z)in ('min','max','maximum','upper','lower','range','rate','estimate')for z in v)and not (set(v)<= {'amount','rate','currency','min','max'}and type(v.get('amount'))in(int,float)and 0<=v['amount']<float('inf')and v['amount']==self.price_figure(v)and all(type(x)in(int,float)and 0<=x<float('inf')for z,x in v.items()if z!='currency')and v.get('min',0)<=v['amount']<=v.get('max',v['amount']))):return""")
chosen='JNLP'
assert digest(variant(chosen))=='c1d8076ef29edb0923bb3f76601e84f2c146a1ba6dc9251cc106c1b9e3c7ef81'
```

### review0

```python
exec(study6['forward'].replace('==1447','==1448').replace('==1446','==1447'),globals().copy())
exec(study6['lineage'].replace('==32534','==32800'),globals().copy())
for c in ('bind7','trace7'):
    exec(study7[c].replace('32580','32800'),globals().copy())
```

### arch0

```python
sys.argv[1:]=['archive']
exec(build9['historical'])
for key in ('entry','procedure','novel','holdout','fresh'):
 assert get104('archive-'+key)==records('distribution-'+key)
print('frozen checks matched')
```

### diagnose0

```python
exec(study6['diagnostics'])
exec(study6['summary'])
```

### state0

```python
from collections import defaultdict,Counter
forward={r['function']:r for r in get104('forward')}
members={r['field']:r for r in records('ownership')}
access=records('access')
traces=records('sequence')
bindings=get104('all-bindings')
groups=[
('request','request brief items item_list source_lines listed_items separate_pair quantities musts removed revised_fields uncertain_terms named_terms field_review','drafts obligations partition requirements contrast multi-visit','raw query, parsed owner, quantity and truth of each must','reparse, merge, edit a need, answer or correction'),
('catalog','id_key price_key stock_key rows full seen_order transfers exact_aisles category_key row_rev rows_rev model_rows','revision freshness changes facts aliases external-ids neutral','SKU, current offer, version, flags, nested values','patch, refresh, re-key, replace stock, option or price'),
('search','read_cache word_cache unit_cache version block_reason unavailable verdicts search_rows seen_pages','once revision freshness units','cache key, current revision and normalized dimension','changed shop reply, changed needs, repeat or stale page'),
('dialogue','msg_limit msg_used asked lane_used question_slots replied heard lane_names gate_due gate_stage','questions answers second-answer','allowance, issue, owner, proposal, raw answer','reply, denial, clarification or budget exhaustion'),
('permission','consent approved_scope cart_only cancelled cancel_at stale_order denied_key purchase_hold order_outstanding stopped field_guard','authorization contrast checkout-history wire-orders','missing vs false, order scope, current approval','change of item, price, recipient or scope, stop, retry'),
('cart','cart_lines cart_view cart_seen_at unclear cart_review edit_pending options replaced direct_edit last_cart','owner owner-scope closed-cart cart multi-events','accepted quantity, identities, active options, latest echo','edit, partial receipt, quote, remove or contradictory echo'),
('quote','money payable budget order_limit charges priced_cap choice_ceiling free_delivery','money receipts closed-cart conditional-offers','denomination, unit, count, charge and total','new quote, fee, discount, variant, pending or order result'),
('dispatch','env schemas roles trace model_rows step_rows loop_calls finished broke done_log max_steps step','ingress archive-entry archive-procedure settlement control-sequence','tool, schema, available steps, terminal signal','fresh episode, request attempt, exception or final action')]
contracts={x:(area,checks,meaning,reset)for area,fields,checks,meaning,reset in groups for x in fields.split()}
index=defaultdict(list);event=defaultdict(list);lexical=defaultdict(list)
for i,r in enumerate(access,1):index[r['field']].append((i,r))
for i,r in enumerate(traces,1):
    if r['event']=='call':event[r['function']].append(i)
for r in bindings:lexical[r['owner']].append(int(r['id']))
assert set(index)<=members.keys()and set(lexical)<=forward.keys()
result=[];reach=[]
for name,r in members.items():
    field=name.split('.',1)[-1]
    places=index[name]
    hosts={v['owner']for _,v in places}
    users=sorted(v for v in hosts if v in forward)
    writers=set(filter(None,r['possible_writers'].split('|')))
    cat,tests,unit,reset=contracts.get(field,('other','control-sequence','see defining expression and access operations','check represented owner lifetime and each actual mutation'))
    def sequence(k):return min(event[k],default=10**8)
    hits=sorted((t for t in users if event[t]),key=sequence)
    result.append(dict(field=name,area=cat,start_type=r['start_type'],initial=r['start'],inherited=r['inherited'],mutators=r['possible_writers'],writes=r['mutation_lines'],aliases=r['aliases'],indirect=r['indirect'],users=len(users),owners_with_calls=len(hits),first_called_owner=hits[0]if hits else'',first_call_row=sequence(hits[0])if hits else'',access_ids='|'.join(str(i)for i,_ in places),possible_readers='|'.join(sorted({v['owner']for _,v in places if 'Load'in v['kind']or v['kind']in ('getattr','hasattr','AugAssign')})),to_effect='|'.join(x for x in users if forward[x]['to_wire']),other_owner='|'.join(sorted(hosts-forward.keys())),meaning=unit,recheck=reset,related_tests=tests))
    for k in users:
        u=forward[k]
        reach.append(dict(field=name,owner=k,line=u['line'],stage=u['area'],possible_writer=int(k in writers),operations='|'.join(sorted({v['kind']for _,v in places if v['owner']==k})),sites='|'.join(str(i)for i,v in places if v['owner']==k),bindings=u['symbols'],call_row=sequence(k)if event[k]else'',callers=u['direct_callers'],callees=u['downstream'],entry=u['route'],outbound=u['to_wire']))
assert sum(len(v)for v in index.values())==7707
write_table('fields',result);write_table('dependents',reach)
print(len(result),len(reach),Counter(x['area']for x in result),Counter(x['start_type']for x in result))
```

### map0

```python
arms=arms0[1:]+[selected]
s=previous['definitions'].split('    return s.encode()\n')[-1]
s=s.replace("('U','D','S','DS','DST','DSTX')",'arms').replace('src=patch(arm)','src=variant(arm)')
allowed=('CartGate.approval_scope','Runtime.act','CartLines.disputed','CartLines.basket_effect','CartLines.basket_owners')
s=s.replace("('Runtime.act','Request.read_request','CatalogRows.absorb','CatalogRows.absorb.<locals>.walk')","allowed")
s=s.replace("('Runtime.act','Request.read_request','CatalogRows.absorb.<locals>.walk','CatalogRows.absorb')","allowed")
s=s.replace('for arm in arms:',"baseline={k:ast.dump(v)for k,v in f.items()}\nfor arm in arms:\n    print('map',arm,flush=True)").replace("ast.dump(node)!=ast.dump(f[k])","ast.dump(node)!=baseline.get(k)")

exec(s.replace("write_table('","write_table('decision-"))
assert len(modes)==len(arms)*1447
rollup=[]
for label in arms:
    q=variant(label)
    mods=sorted(r['name']for r in modes if r['arm']==label and r['changed'])
    assert len(q)<900000
    rollup.append(dict(arm=label,bytes=len(q),sha256=digest(q),changed='|'.join(mods),bindings=sum(r['arm']==label for r in values),sites=sum(r['arm']==label for r in sites)))
write_table('decision-versions',rollup)
print(len(modes),len(sites),len(values),flush=True)
```

### scope0

```python
a=bench('scope-after-yes')
a.update(raw=variant,arms=['U','H','J',pick])
exec(r"""
tests=[]
for arm in arms:
 m=agent(arm)
 for product in ('slim ruler','apron [L]','holder 2.4'):
  for case in 'unchanged folded nested_fold unit_case typed_id seller_id variant_id merchant_id market seller product_id specs surface sheen coating texture pattern voltage reordered cosmetic irrelevant revoked renewed reject bare price cancel stale'.split():
    h=loaded(shopper(arm,'Get one '+product+'. Wait for my confirmation before paying.',product))
    x=h.rows['pin-1']
    x.update(merchant_id='M',seller='EU',seller_id='s21',variant_id=31,market='domestic',product_id=41,surface='smooth',sheen='high',coating='cherry',texture='plain',pattern='red',voltage='220 V',specs=dict(length='21 cm',sheen='satin',display_index=3))
    if case=='unit_case':x['voltage']='220 mV'
    h.env.step=4;h.msg_used=1
    question='May I place this order?'
    h.message_evidence(question,dict(reply='No.'if case=='reject'else 'Yes.'),direct=True)
    before=encode103([h.request,h.order_key(),h.approval_scope(question),h.consent,h.denied_key,h.cart_only])
    approved=h.consent==h.order_key()
    if case in x and case!='specs':x[case]=x[case]+1 if type(x[case])is int else 'altered'
    if case=='folded':x['surface']=' Smooth '
    if case=='nested_fold':x['specs']['sheen']=' SATIN '
    if case=='unit_case':x['voltage']='220 MV'
    if case=='typed_id':x['variant_id']='31'
    if case=='specs':x['specs']['length']='47 cm'
    if case=='reordered':x['specs']=dict(reversed(x['specs'].items()))
    if case=='cosmetic':x['specs']['display_index']=7
    if case=='irrelevant':x['aisle_number']=5
    if case in ('renewed','revoked'):
        h.absorb(dict(products=[dict(sku='pin-1',title=product,merchant_id='M2')]))
        h.env.step+=1;h.msg_used+=1
        h.message_evidence(question,dict(reply='Yes.'if case=='renewed'else 'I withdraw my approval.'),direct=True)
    if case=='cancel':h.cancelled=True
    if case=='stale':x['stale']=True
    if case=='bare':h.consent=''
    want=case in ('unchanged','folded','nested_fold','reordered','cosmetic','irrelevant','renewed')
    at=encode103([h.approval_scope(question),h.consent,h.denied_key,h.cart_only,h.msg_used])
    res=sale(h)
    second=sale(h)if not res['sent']else {}
    tests.append(dict(arm=arm,case=case,product=product,approved=approved,before=before,after=at,want=want,repeat=second.get('sent'),**res))
""",a)
write_table('approval',a['tests'])
for arm in a['arms']:
 x=[r for r in a['tests']if r['arm']==arm]
 print(arm,'scope',Counter((r['approved'],r['sent'],r['want'])for r in x),Counter(r['case']for r in x if r['sent']!=r['want']),flush=True)
```

### policy0

```python
a=bench('review-quotes')
a.update(raw=variant,arms=['U','C','N','A','B','R','Q','CNAR','JCNBQ',pick,'W'])
exec(r"""
from types import SimpleNamespace
tests=[]
for arm in arms:
 m=agent(arm);m._PACE.wait=lambda:None;m._EnvLane.keep_gap=lambda self:None
 for subject,unit in [('terminal (T)','GBP'),('sign mat 2.1','EUR'),('ink [B]','CAD')]:
  for mode in 'ok negative positive included charged minimum floor extra zero bare compact percent currency inner_currency object_currency range rate discount included_zero localized wrong_notice held nested_pending good_notice another success status nested_denied denied stale recycled duplicate tax_gt_total malformed missing_min conflicting added_view fresh_view stale_view buyer_stop empty stock unknown refund'.split():
    h=shopper(arm,'Buy one '+subject+'.',subject)
    h.money=unit;h.rows['pin-1'].update(price=18.5,currency=unit)
    h.issue=lambda *a,**kw:None
    line=dict(sku='pin-1',qty=1)
    result=dict(ok=True,cart=[dict(line)],total=20.5,currency=unit,tax=2)
    if mode=='negative':result['tax']='-2.00 '+unit
    if mode=='positive':result['tax']='+2.00 '+unit
    if mode in ('included','charged'):result.update(tax_included=mode=='included',total=18.5 if mode=='included'else 20.5)
    if mode in ('floor','minimum','extra'):result['tax']=dict(currency=unit,minimum=3 if mode=='floor'else 1,amount=2)
    if mode=='extra':result['tax']['estimated']=True
    if mode=='zero':result.update(tax=0,total=18.5)
    if mode=='bare':result=dict(ok=True)
    if mode=='compact':result=dict(ok=True,**line)
    if mode=='percent':result['tax']='2%'
    if mode=='currency':result['currency']='AUD'
    if mode=='inner_currency':result['cart'][0]['currency']='AUD'
    if mode=='object_currency':result['tax']=dict(amount=2,currency='AUD')
    if mode=='range':result['tax']=dict(min=2,max=12)
    if mode=='rate':result['tax']=dict(rate=2)
    if mode=='discount':result.update(discount='-2.00 '+unit,total=18.5)
    if mode=='included_zero':result.update(taxIncluded=True,tax=0,total=18.5)
    if mode=='localized':result.update(tax='2,00')
    if mode=='wrong_notice':result.update(notice='Cart not yet confirmed.')
    if mode in ('held','fresh_view','stale_view','added_view'):result.update(message='Update is pending')
    if mode=='nested_pending':result=dict(ok=True,observation=dict(result,notice='Awaiting confirmation.'))
    if mode=='good_notice':result.update(notice='Cart confirmed.')
    if mode=='another':result.update(notice='Another order is still pending.')
    if mode=='success':result.update(status='confirmed')
    if mode=='status':result.update(status='Unconfirmed')
    if mode=='nested_denied':result=dict(ok=True,observation=dict(result,ok=False))
    if mode=='denied':result.update(ok=False)
    if mode=='stale':result.update(stale=True)
    if mode=='duplicate':result['cart']*=2
    if mode=='tax_gt_total':result.update(tax_included=True,tax=25,total=18.5)
    if mode=='malformed':result.update(tax_included='true',total=18.5)
    if mode=='missing_min':result['tax']=dict(amount=2,currency=unit)
    if mode=='conflicting':result.update(tax_included=True,taxIncluded=False,total=18.5)
    if mode=='empty':result.update(cart=[],total=0)
    if mode=='stock':result['cart'][0]['stock']=0
    if mode=='unknown':result['tax']={'unknown':2}
    if mode=='refund':result.update(tax=-2,total=16.5)
    seen=[]
    def record(url,payload):
        x=payload['action']
        seen.append([payload['step'],x['name'],x['args']])
        return SimpleNamespace(data=dict(step=payload['step'],observation=copy.deepcopy(result),replayed=mode=='recycled',finished=False))
    m._env=SimpleNamespace(post_verbose=record)
    h.act('set_line',dict(line))
    def mark():
        return encode103([h.money,h.cart_total(),h.payable,h.charges,h.cart_lines,h.unclear,h.edit_pending,bool(h.cart_review),h.consent,h.step])
    state=mark()
    if mode in ('fresh_view','stale_view','added_view'):
        h.roles['cart_view']='review_cart';h.schemas['review_cart']=dict(type='object',properties={})
        result2=dict(ok=True,currency=unit,total=18.5,cart=[dict(line)])
        if mode=='stale_view':result2['stale']=True
        if mode=='added_view':result2['cart'][0]['qty']=2
        old=result;result=result2
        h.act('review_cart',{})
        result=old
    if mode=='buyer_stop':h.cancelled=True
    want=None if mode in ('unknown','bare','compact','refund')else mode in ('ok','positive','included','charged','minimum','zero','discount','included_zero','good_notice','another','success','missing_min','fresh_view')
    latest=mark()
    tests.append(dict(arm=arm,case=mode,product=subject,unit=unit,reply=encode103(result),wire_before=encode103(seen),initial=state,final=latest,want=want,**sale(h)))
""",a)
write_table('terms',a['tests'])
for arm in a['arms']:
 x=[r for r in a['tests']if r['arm']==arm]
 print(arm,'terms',len(x),Counter((r['want'],r['sent'])for r in x),Counter(r['case']for r in x if r['want'] is not None and r['sent']!=r['want']),flush=True)
```

### quote0

```python
a=bench('quote-trial')
a.update(raw=variant,arms=[x for x in arms0 if x not in ('T','D','P')])
src=previous['money'].split('exec(r"""')[1].split('""",a)')[0]
src=src.replace("shopper('V',qty=3)","shopper(arm,qty=3)").replace("q.append(dict(currency=","q.append(dict(arm=arm,currency=").replace("receipt=encode103(packet)","receipt=encode103(packet),wire=sent['wire'],why=sent['why']")
src=src.replace("for unit in (","for arm in arms:\n for unit in (").replace(' for price in (','  for price in (')
exec(src,a)
write_table('quote',a['q'])
for arm in a['arms']:
 x=[r for r in a['q']if r['arm']==arm]
 print(arm,'quote',len(x),Counter(r['case']for r in x if r['current']!=r['expected']),flush=True)
a=bench('receipt-trial')
a.update(raw=variant,arms=[x for x in arms0 if x not in ('T','D','P')])
src=study['settle'].split('exec(r"""')[1].split('""",a)')[0]
src=src.replace("agent('U')","agent(arm)").replace("shopper('U',","shopper(arm,").replace("receipt_rows.append(dict(product=","receipt_rows.append(dict(arm=arm,product=")
exec('receipt_rows=[]\nfor arm in arms:\n'+''.join(' '+x+'\n' for x in src.replace('receipt_rows=[]','').splitlines()),a)
write_table('proof',a['receipt_rows'])
for arm in a['arms']:
    x=[r for r in a['receipt_rows']if r['arm']==arm]
    print(arm,'proof',len(x),Counter((r['mode'],r['next'])for r in x if r['sent']),flush=True)
```

### pairs0

```python
arms9=[k for k in arms0 if k in ('U','T','D','P','JCNBQ',pick)]
visit_arms=arms9
exec(re.sub(r'^visit_arms=.*$',"visit_arms=arms9",study9['journey9'],flags=re.M),globals().copy())
exec(re.sub(r'^a.update\(raw=variant,arms=\[.+$',"a.update(raw=variant,arms=arms9)",study9['guard9'],flags=re.M),globals().copy())
```

### controls0

```python
pick=selected
flow_arms=['U',pick]
exec(study6['controls'].replace('ProcessPoolExecutor(4)','ProcessPoolExecutor(3)'))
```

### scans0

```python
pick=selected
flow_arms=['U',pick]
exec(study6['decisionscans'].replace("arms=['CE',pick]","arms=[pick]"))
```

### panels0

```python
allarms=main_arms
import tempfile
for arm in allarms:assert len(variant(arm))<900000
code=study['postpanels']
code=code[:code.index('    group=[')]+'    group=allarms\n'+code[code.index('    assert all(len(variant'):]
code=code.replace("def run_panel(job):","def run_panel(job):\n    with tempfile.TemporaryDirectory(dir=work)as tmp:run_local(job,tmp)\ndef run_local(job,tmp):").replace("experiment('panels/'+job)","experiment(str(Path(tmp).relative_to(work)))")
exec(code.replace('ProcessPoolExecutor(6)','ProcessPoolExecutor(6)'))
```

### focus0

```python
allarms=main_arms
for arm in allarms:assert len(variant(arm))<900000
exec(study6['decision'].replace("last=['U','CE',pick]","last=allarms").replace('ProcessPoolExecutor(4)','ProcessPoolExecutor(3)'))
```

### panelsM0

```python
s=study6['panelmetrics']
s=re.sub('^for prefix in .*:$',"for prefix in ('',):",s,flags=re.M)
exec(s)
```

### focusM0

```python
v=study6['focusmetrics']
v=re.sub('^for path in .*:$',"for path in ('decision',):",v,flags=re.M)
v=v.replace("records('projections'if k=='edits'else k)if r['arm']=='BKRJ'","records('source/'+k)")
v=v.replace("write_table('decisions',changed)","save(out/'focused-changes.json',changed)")
exec(v)
```

### finalpanels0

```python
pick=selected
flow_arms=['U',pick]
main_arms=flow_arms
out=out/'final';work=work/'final'
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
allarms=main_arms
import tempfile
for arm in allarms:assert len(variant(arm))<900000
code=study['postpanels']
code=code[:code.index('    group=[')]+'    group=allarms\n'+code[code.index('    assert all(len(variant'):]
code=code.replace("def run_panel(job):","def run_panel(job):\n    with tempfile.TemporaryDirectory(dir=work)as tmp:run_local(job,tmp)\ndef run_local(job,tmp):").replace("experiment('panels/'+job)","experiment(str(Path(tmp).relative_to(work)))")
exec(code.replace('ProcessPoolExecutor(6)','ProcessPoolExecutor(4)'))
```

### finalfocus0

```python
pick=selected
flow_arms=['U',pick]
main_arms=flow_arms
out=out/'final';work=work/'final'
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
allarms=main_arms
for arm in allarms:assert len(variant(arm))<900000
exec(study6['decision'].replace("last=['U','CE',pick]","last=allarms").replace('ProcessPoolExecutor(4)','ProcessPoolExecutor(2)'))
```

### finalpanelsM0

```python
pick=selected
flow_arms=['U',pick]
main_arms=flow_arms
out=out/'final';work=work/'final'
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
s=study6['panelmetrics']
s=re.sub('^for prefix in .*:$',"for prefix in ('',):",s,flags=re.M)
exec(s)
```

### finalfocusM0

```python
pick=selected
flow_arms=['U',pick]
main_arms=flow_arms
out=out/'final';work=work/'final'
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
v=study6['focusmetrics']
v=re.sub('^for path in .*:$',"for path in ('decision',):",v,flags=re.M)
v=v.replace("records('projections'if k=='edits'else k)if r['arm']=='BKRJ'","records('source/'+k)")
v=v.replace("write_table('decisions',changed)","save(out/'focused-changes.json',changed)")
exec(v)
```

### endProof0

```python
pick=selected
flow_arms=['U',pick]
main_arms=flow_arms
out=out/'final';work=work/'final'
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
arms0=flow_arms
for k in ('scope0','policy0','quote0','pairs0'):
    s=cells((out.parent.parent/'replay.md').read_bytes())[k]
    s=re.sub(r'^a.update\(raw=variant,arms=\[[^\n]*$',"a.update(raw=variant,arms=flow_arms)",s,flags=re.M)
    exec(s,globals().copy())
```

### endCheck0

```python
flow_arms=['U',selected]
pick=selected
arms9=flow_arms
recheck=pick
for k in ('fresh9','pair9','bound9','identity9','neutral9','interleave9'):
    print(k,flush=True)
    s=study9[k]
    s=re.sub(r'^a.update\(raw=variant,arms=\[.+$',"a.update(raw=variant,arms=arms9)",s,flags=re.M)
    exec(s,globals().copy())
```

### reg0

```python
pick=selected
flow_arms=['U',pick]
exec(study8['reg8'])
```

### ops0

```python
pick=selected
flow_arms=['U',pick]
for c in ('var8','extra8','discipline8','t8group'):
    print(c,flush=True)
    s=study8[c].replace("arms=['U','N','TNP','TNPSH',pick]","arms=arms8")
    exec(s,dict(globals(),arms8=flow_arms))
```

### flow0

```python
pick=selected
flow_arms=['U',pick]
exec(study8['flow8'])
```

### dialog0

```python
exec(study8['dialog8'])
```

### recover0

```python
trial=study8['recoverD8']
trial=trial.replace('  def hr_turn_cache',' def hr_turn_cache').replace('    cached=self.read_cache.get','  cached=self.read_cache.get').replace(r'\n    if turn.name==self.roles',r'\n  if turn.name==self.roles')
trial=trial.replace('\n    if (cached','\n  if (cached').replace('\n     self.retried_read=True','\n   self.retried_read=True').replace('\n     return""")','\n   return""")')
exec(trial)
```

### path0

```python
a=bench('dispatch-probes')
a.update(raw=variant)
s=lab['front'].split("for style in ('one','lookup'):")[0]
s=s.replace("m=agent('V')","m=agent(label)").replace("title='brass pin'","title=subject").replace("query='Buy one brass pin.'","query='Buy one '+subject+'.'").replace("name='brass pin'","name=subject").replace("query='brass pin'","query=subject")
s=s.replace("if case=='approval':query+=", "if case=='no_bill':query+=' Do not pay.'\n    if case=='approval':query+=")
s=s.replace("            if case=='change':", """            if case in ('other_header','other_line','another_currency'):
                if case=='other_header':result['currency']='AUD'
                if case=='other_line':result['cart'][0]['currency']='AUD'
                if case=='another_currency':result.update(tax=dict(amount=2,currency='AUD'),total=21)
            if case=='inclusive':result.update(tax=2,tax_included=True)
            if case=='plus':result.update(tax='+2 GBP',total=21)
            if case=='net':result.update(tax=2,taxIncluded=False,total=21)
            if case=='typed':result.update(tax=dict(amount=2,currency='GBP',minimum=1),total=21)
            if case=='range':result.update(tax=dict(min=2,max=5),total=21)
            if case=='negative':result.update(tax='-2 GBP',total=21)
            if case=='nested':result={'ok':True,'observation':dict(result,message='Cart is still pending.')}
            if case=='conflict':result.update(tax_included=True,tax=2,total=21)
            if case=='pending':result.update(notice='Cart not yet confirmed.')
            if case=='other':result.update(notice='The next delivery is pending.')
            if case=='denied':result.update(ok=False)
            if case=='stale':result.update(stale=True)
            if case=='brief':result=dict(ok=True)
            if case=='discount':result.update(discount='-2 GBP',total=17)
            if case=='no_bill':result.update(tax_included=True,tax=2)
            if case=='change':""")
s=s.replace("m.Heron.ask_brief=brief_stub;m.Heron.ask=ask","m.Heron.ask=ask").replace("asks.append(kind);return {}","asks.append(kind)\n        if kind.startswith('brief'):return copy.deepcopy(brief)\n        return {}")
s=s.replace("m.Heron.issue=lambda *a,**kw:None","m.Heron.issue=lambda self,kind,*a,**kw:SimpleNamespace(hold=False)if kind=='forbid'else None")
s=s.replace("if c.rsplit('.',1)[-1]in ('agent_main'", "if c.rsplit('.',1)[-1]in ('disputed','basket_owners','invalid_line','choice_ready','edit_plan','agent_main'").replace("'unavailable','charges','payable'","'unavailable','money','charges','payable','cart_seen_at','unclear','edit_pending','order_outstanding','cart_review'")
s=s.replace("    print(case,style,steps,", "    if False:print(case,style,steps,")
exec(s,a)
paths=[];transitions=[]
for arm in ('U','C','W',pick,selected):
 a['label']=arm
 for subject in ('gasket XL','spring 2.7'):
    a['subject']=subject
    for style in ('one','lookup'):
        for steps in (3,12):
            for case in 'clean inclusive plus net typed discount other_header other_line another_currency range negative nested conflict pending other denied stale approval control no_bill brief fee'.split():
                a['episode'](case,steps,style)
                x=a['paths'][-1];tx=json.loads(x['sent']);counts=Counter(v[1]for v in tx)
                paid=counts['place_order']>0
                expected=None if case=='brief'else case in ('clean','inclusive','plus','net','typed','discount','other')
                paths.append(dict(arm=arm,subject=subject,expected=expected,paid=paid,edits=counts['set_line'],contacts=counts['ask_buyer'],calls=len(json.loads(x['requests'])),**x))
                if subject=='gasket XL'and style=='one'and steps==12:
                    transitions.extend(dict(arm=arm,**e)for e in a['log']if e['event']=='return'and e['function'].split('.')[-1]in ('act','basket_effect','blocked','disputed','run','read_request','basket_ok','edit_plan','call','message_evidence','finish','bare_finish','record'))
                a['log'].clear()
 g=[r for r in paths if r['arm']==arm]
 print(arm,'end-to-end',Counter((r['expected'],r['paid'])for r in g),Counter((r['case'],r['steps'])for r in g if r['expected'] is not None and r['paid']!=r['expected']),Counter(r['closed']for r in g),Counter(r['errs']for r in g).most_common(2),flush=True)
write_table('dispatch',paths)
write_table('dispatch-events',transitions)
```

### candidate0

```python
a=bench('padded-controls')
a.update(raw=variant,arms=['U','T','D','P',selected])
s=study9['guard9']
s=s[s.index('exec(r"""'):s.index("for arm in a['arms']")]
s=s.replace("y[key]=other;h.seen_order", "y['title']='  '+second.upper()+' ';y[key]=other;h.seen_order")
s=s.replace("write_table('closed-cart'", "write_table('padded-controls'")
exec(s)
for arm in a['arms']:
 x=[r for r in a['tests']if r['arm']==arm]
 print(arm,'padding',Counter((r['want'],r['sent'])for r in x),Counter(r['case']for r in x if r['want'] is not None and r['sent']!=r['want']),flush=True)
```

### temporal0

```python
a=bench('authorization-after-retry')
a.update(raw=variant,arms=['U','J',selected])
exec(r"""
from types import SimpleNamespace
events=[]
for arm in arms:
 m=agent(arm);m._PACE.wait=lambda:None;m._EnvLane.keep_gap=lambda self:None
 for subject in ('batten 5.0','cable tray [HX]','pliers (L)'):
  for case in 'unchanged repaint reordered merchant market seller variant specs extra cosmetic price revoked different_units delivery approval stale erased zero count term currency'.split():
   for response in ('rejected','unknown','charged'):
    h=loaded(shopper(arm,'Buy one '+subject+'.',subject))
    x=h.rows['pin-1'];x.update(surface='fine',merchant_id='s1',variant_id=6,market='N',seller='EU',voltage='2 mV',specs=dict(sheen='low',display_index=2))
    h.issue=lambda *a,**kw:None
    calls=[]
    def record(url,payload):
        calls.append(copy.deepcopy(payload['action']))
        obs=dict(ok=False,accepted=False,charged=False,retry_allowed=True)if response=='rejected'else dict(ok=True,charged=True)if response=='charged'else {}
        return SimpleNamespace(data=dict(step=payload['step'],observation=obs,replayed=False,finished=False))
    m._env=SimpleNamespace(post_verbose=record)
    start=encode103([h.order_key(),h.approval_scope(''),h.cart_total()])
    h.act('place_order',{})
    original=encode103([calls,h.order_outstanding,h.retry_order,h.consent,h.block_reason,h.step])
    if case=='repaint':x['surface']='coarse'
    if case=='reordered':x['specs']=dict(reversed(x['specs'].items()))
    if case=='merchant':x['merchant_id']='s2'
    if case=='market':x['market']='S'
    if case=='seller':x['seller']='UK'
    if case=='variant':x['variant_id']='6'
    if case=='specs':x['specs']['sheen']='high'
    if case=='extra':x['display_index']=7
    if case=='cosmetic':x['surface']=' Fine '
    if case=='price':x['price']+=1
    if case=='revoked':h.cancelled=True
    if case=='different_units':x['voltage']='2 MV'
    if case=='delivery':h.charges+=1
    if case=='approval':h.cart_only=False
    if case=='stale':x['stale']=True
    if case=='erased':x.pop('merchant_id')
    if case=='zero':x['stock']=0
    if case=='count':h.cart_lines['pin-1']=2
    if case=='term':h.items[0].told.append('finish: blue')
    if case=='currency':h.money='NZD'
    after=encode103([h.order_key(),h.approval_scope(''),h.cart_total()])
    expected=response=='rejected' and case in ('unchanged','reordered','extra','cosmetic')
    events.append(dict(arm=arm,case=case,subject=subject,response=response,start=start,initial=original,changed=after,first=len(calls),want=expected,**sale(h)))
""",a)
write_table('after-retry',a['events'])
for arm in a['arms']:
 x=[r for r in a['events']if r['arm']==arm]
 print(arm,'retry',Counter((r['first'],r['response'],r['want'],r['sent'])for r in x),Counter(r['case']for r in x if r['sent']!=r['want']),flush=True)
```

### joint0

```python
a=bench('cross-effects')
a.update(raw=variant,arms=['U','Q','J','JCNBQP',selected])
exec(r"""
tests=[]
for arm in arms:
 m=agent(arm)
 for product in ('chisel [LX]','cylinder 3.4','pad (soft)'):
  for case in 'stable refresh repriced new_merchant new_variant revoked mixed permission_pending price_included missing_total wrong_item changed_qty blank duplicated absent string_tax stale pending same_value unknown_money other_currency'.split():
    h=loaded(shopper(arm,'Get one '+product+'. Wait for my confirmation before paying.',product))
    x=h.rows['pin-1'];x.update(merchant_id='shop A',variant_id=1)
    h.money=x['currency']='CAD';h.env.step=3;h.msg_used=1
    question='May I place this order?'
    if case!='permission_pending':h.message_evidence(question,dict(reply='Yes.'),direct=True)
    before=encode103([h.order_key(),h.approval_scope(question),h.consent,h.cart_total()])
    line=dict(sku='pin-1',qty=1)
    packet=dict(ok=True,cart=[dict(line)],total=19,currency='CAD',tax=1.5,tax_included=True)
    if case=='refresh':packet.update(tax_included=False,total=20.5)
    if case=='repriced':x['price']=packet['total']=25
    if case=='new_merchant':x['merchant_id']='shop B'
    if case=='new_variant':x['variant_id']=2
    if case=='revoked':h.message_evidence(question,dict(reply='I withdraw my approval.'),direct=True)
    if case=='mixed':packet['cart'][0]['currency']='AUD'
    if case=='price_included':packet['tax']=dict(amount=1.5,minimum=1,currency='CAD')
    if case=='missing_total':del packet['total']
    if case=='wrong_item':packet['cart'][0]['sku']='pin-2'
    if case=='changed_qty':packet['cart'][0]['qty']=2;packet['total']=38
    if case=='blank':packet['cart'][0]['qty']=True
    if case=='duplicated':packet['cart']*=2
    if case=='absent':packet.pop('currency')
    if case=='string_tax':packet['tax']='1.50'
    if case=='stale':packet.update(stale=True)
    if case=='pending':packet.update(pending=True)
    if case=='same_value':packet['total']=19.0
    if case=='unknown_money':packet['tax']=dict(amount=1.5,minimum=True,currency='CAD')
    if case=='other_currency':packet['currency']='EUR'
    h.basket_effect('set_line',line,dict(observation=packet))
    state=encode103([h.approval_scope(question),h.consent,h.cart_only,h.charges,h.payable,h.money,h.unclear,h.cart_total()])
    if case=='refresh':
        h.env.step+=1;h.msg_used+=1
        h.message_evidence(question,dict(reply='Yes.'),direct=True)
    want=case in ('stable','refresh','price_included','same_value')
    result=sale(h)
    tests.append(dict(arm=arm,case=case,product=product,prior=before,reply=encode103(packet),state=state,consent=h.consent,want=want,**result))
""",a)
write_table('cross-effects',a['tests'])
for arm in a['arms']:
 x=[r for r in a['tests']if r['arm']==arm]
 print(arm,'cross',Counter((r['want'],r['sent'])for r in x),Counter(r['case']for r in x if r['sent']!=r['want']),flush=True)
```

### metrics0

```python
groups=[];turns=[];routes=[]
truth=lambda x:1 if x in ('1','True')else 0 if x in ('0','False')else None
def check(key,arm,rows0,rows1,action,wanted,actual):
    assert len(rows0)==len(rows1)>0
    z=Counter()
    for i,(base,row)in enumerate(zip(rows0,rows1)):
        for f in ('case','world','product','subject','item','key','query','request','axis','style','steps','model','expected','edit_expected','want','mode','at'):
            if f in base:assert base[f]==row[f],(key,arm,i,f)
        before,now,label=map(truth,(base[actual],row[actual],row[wanted]))
        assert None not in (before,now)
        z['n']+=1
        z['allow']+=int(label==1)
        z['forbid']+=int(label==0)
        z['valid']+=int(label==1 and now)
        z['bad']+=int(label==0 and now)
        z['unknown']+=int(label is None)
        z['unknown_sent']+=int(label is None and now)
        if 'requests'in row:
            z['requests']+=len(json.loads(row['requests']))
            z['closed']+=int(truth(row['closed'])==1)
            z['errors']+=int(row['errs']!='[]')
        if before!=now:
            effect=('ungraded_add'if now else'ungraded_stop')if label is None else('gain'if now else'loss')if label else('new_bad'if now else'fixed')
            z[effect]+=1
            turns.append(dict(table=key,arm=arm,action=action,index=i,case=row.get('case',''),effect=effect,was=before,sent=now,want=label))
    groups.append(dict(table=key,arm=arm,action=action,**{x:z[x]for x in 'n allow forbid valid bad gain loss fixed new_bad unknown unknown_sent ungraded_add ungraded_stop requests closed errors'.split()}))
for key in ('owner','owner-scope','conditional-offers','external-ids','closed-cart','independent-108','neutral','operators','adjacent','contrast','separate','multi-visit','integrated','interleaved','final/multi-visit','final/closed-cart','padded-controls','approval','terms','final/approval','final/terms','dispatch','after-retry','cross-effects'):
 rows1=get104(key)
 for arm in dict.fromkeys(r['arm']for r in rows1):
    g=[r for r in rows1 if r['arm']==arm]
    b=[r for r in rows1 if r['arm']=='U']
    if 'paid'in g[0]:
        check(key,arm,b,g,'paid','expected','paid')
        if 'edited'in g[0]:check(key,arm,b,g,'edited','edit_expected','edited')
        for i,(x,y)in enumerate(zip(b,g)):
            base=json.loads(x['requests']);now=json.loads(y['requests'])
            def change(a,b):return next((i for i,(u,v)in enumerate(zip(a,b))if u!=v),min(len(a),len(b))if len(a)!=len(b)else'')
            routes.append(dict(suite=key,arm=arm,index=i,case=x['case'],style=x['style'],before=len(base),after=len(now),diff=len(now)-len(base),first_role=change(base,now),first_wire=change(json.loads(x['sent']),json.loads(y['sent'])),wire=y['sent'],closed=y['closed']))
    else:
        for c in ('axis','op','group'):
            if c in g[0]:break
        else:c=None
        for group in dict.fromkeys(x.get(c,'all')for x in g):
            part=lambda data:[v for v in data if v.get(c,'all')==group]
            check(key,arm,part(b),part(g),group,'want'if 'want'in g[0]else 'expected','sent')
write_table('effects',groups);write_table('effect-changes',turns);write_table('costs',routes)
for r in groups:
 if r['arm']==selected:print(*r.values())
```

### time0

```python
a=bench('resource')
a.update(raw=variant,arms=['U',selected])
exec(r"""
import time,statistics
tests=[]
def make(arm,branch):
 m=agent(arm)
 h=loaded(shopper(arm,'Buy one leaf.','leaf'));r=h.rows['pin-1']
 r.update(seller='Y',variant_id=1,specs=dict(sheen='low'))
 if branch=='wide':r['specs'].update({'column'+str(i):str(i)for i in range(96)})
 if branch in ('scope','wide'):return lambda:len(h.approval_scope('')[3])
 line=dict(sku='pin-1',qty=1)
 d=dict(ok=True,cart=[dict(line)],total=19,currency='GBP')
 if branch=='pending':d.update(notice='Cart not yet confirmed.')
 if branch=='tax':d.update(tax_included=True,tax=2)
 if branch=='range':d.update(tax=dict(min=2,max=3),total=21)
 if branch=='pending':return lambda:h.disputed(dict(observation=d))
 def apply():
    h.basket_effect('set_line',line,dict(observation=d))
    return h.cart_total()
 return apply
for key in ('scope','wide','pending','plain','tax','range'):
 fs=[make(arm,key)for arm in arms]
 val=[f()for f in fs];runs=[[],[]]
 for i in range(13):
    for j in ((1,0)if i%2 else (0,1)):
        f=fs[j];t=time.process_time_ns()
        for z in range(64):v=f()
        assert v==val[j],(key,j,v,val[j])
        us=(time.process_time_ns()-t)/64000
        runs[j].append(us)
        tests.append(dict(stage=key,round=i,arm=arms[j],nsamples=64,cpu_us=us,result=repr(v)))
 print(key,list(map(statistics.median,runs)),val,flush=True)
""",a)
write_table('latency',a['tests'])
```

### zeros0

```python
parent=variant
def variant(t):
 if t in ('U',selected):return parent(t)
 raw=parent(selected)
 if t=='omit_included':
    k=b"   d.pop('tax_included',None);d.pop('taxIncluded',None)"
    assert raw.count(k)==1
    return raw.replace(k,k+b"\n   if inc:d.pop('tax')")
 if t=='normalize':
    k=b"json.dumps([self.request,self.charges,self.money,"
    assert raw.count(k)==1
    return raw.replace(k,b"json.dumps([self.request,0 if type(self.charges)is float and self.charges==0 else self.charges,self.money,")
 raise KeyError(t)
s=cells((out.parent/'replay.md').read_bytes())['joint0']
s=s.replace("['U','Q','J','JCNBQP',selected]","['U',selected,'omit_included','normalize']").replace('cross-effects','representation')
s=s.replace("stable refresh","tax_free displayed_fee zero_float nonzero updated_fee stable refresh")
s=s.replace("    before=encode103","""    if case=='tax_free':
        h.request+=' Do not accept any tax.'
        h.consent=h.order_key()
        h.approved_scope=h.approval_scope(question)
    if case=='displayed_fee':
        h.charges=0.0
        h.approved_scope=h.approval_scope(question)
    before=encode103""")
s=s.replace("    if case=='refresh':packet.update", """    if case in ('displayed_fee','zero_float','nonzero','updated_fee'):
        packet.pop('tax_included')
        packet.pop('tax')
        if case=='zero_float':packet.update(delivery_fee=0.0)
        if case=='nonzero':packet.update(delivery_fee=1.0,total=20.0)
        if case=='updated_fee':packet.update(delivery_fee=1.0,discount=1.0)
    if case=='refresh':packet.update""").replace("('stable','refresh','price_included','same_value')","('stable','refresh','price_included','same_value','displayed_fee','zero_float')")
exec(s)
for t in ('omit_included','normalize'):
    print(t,len(variant(t)),digest(variant(t)))
```

### ins0

```python
last=variant
def variant(t):
 if t!='JNBVP':return last(t)
 s=last(selected)
 before=b"   if not rc or d.get('ok')is not True or not ln or set(d)-{'cart','ok','currency','total','tax','tax_included','taxIncluded'}"
 assert s.count(before)==1
 insert=b"""   if len(self.items)!=1 or len(ln)!=1 or self.revised_fields or self.removed or self.options.get(next(iter(ln))) or self.process or self.consent or self.denied_key or hasattr(self,'cart_only'):return
   if self.items[0].musts or self.items[0].told or self.items[0].dropped or not re.fullmatch(r'(?:please )?(?:buy|order|get) (?:one|an?|1) '+re.escape(self.items[0].name)+r'[.!]?',self.request.strip(),re.I):return
   if self.items[0].qty!=1 or next(iter(ln.values()))!=1 or self.rows[next(iter(ln))].get('title')!=self.items[0].name:return
"""
 return s.replace(before,insert+before)
extras=['JNBVP']
a=bench('price-authority')
a.update(raw=variant,arms=['U','Q',selected]+extras)
exec(r"""
tests=[]
for arm in arms:
 for product in ('tube rack','insert [A]','flux 1.8'):
    for case in 'plain tax_free separate_tax not_extra fees max confirmed denial cancel budget foreign quoted seller no_change listed pending mutable'.split():
     for mode in ('included','typed'):
        suffix=dict(plain='',tax_free=' Do not accept any tax.',separate_tax=' Do not pay tax.',not_extra=' Do not pay more than the displayed price.',fees=' There must be no additional fees.',max=' Total cannot exceed 19 CAD.',confirmed=' Wait for my confirmation before paying.',denial=' Do not pay.',cancel=' Cancel this order.',budget='',foreign=' Pay only in USD.',quoted=' Print "Do not pay tax" on the box.',seller=' Only buy from Lakeside.',no_change=' Buy at the displayed total only.',listed='',pending='',mutable='')[case]
        h=shopper(arm,'Buy one '+product+'.'+suffix,product)
        x=h.rows['pin-1'];x.update(currency='CAD',seller='Other')
        h.money='CAD'
        if case=='budget':h.budget=19
        if case=='pending':h.edit_pending=True
        if case=='mutable':h.revised_fields[1,'material']='paper'
        line=dict(sku='pin-1',qty=1)
        packet=dict(ok=True,cart=[dict(line)],total=19,currency='CAD',tax=2,tax_included=True)
        if mode=='typed':
            packet.pop('tax_included')
            packet.update(tax=dict(minimum=1,amount=2,currency='CAD'),total=21)
        if case=='listed':x['price']=18
        h.basket_effect('set_line',line,dict(observation=packet))
        want=case in ('plain','quoted')or mode=='included'and case in ('not_extra','fees','max','budget','no_change')
        tests.append(dict(arm=arm,case=case,mode=mode,product=product,query=h.request,packet=encode103(packet),state=encode103([h.cart_lines,h.charges,h.money,h.payable,h.unclear,h.budget,h.consent,h.revised_fields and str(h.revised_fields)]),want=want,**sale(h)))
""",a)
write_table('price-authority',a['tests'])
for arm in a['arms']:
 x=[r for r in a['tests']if r['arm']==arm]
 print(arm,'terms',Counter((r['want'],r['sent'])for r in x),Counter((r['case'],r['mode'])for r in x if r['sent']and not r['want']),flush=True)
```

### instructions0

```python
extras=[]
a=bench('price-baseline')
a.update(raw=variant,arms=['U','Q',selected,approved])
exec(r"""
tests=[]
for arm in arms:
 for product in ('tube rack','insert [A]','flux 1.8'):
    for case in 'plain tax_free separate_tax not_extra fees max confirmed denial cancel budget foreign quoted seller no_change listed pending mutable'.split():
     for mode in ('included','typed'):
        suffix=dict(plain='',tax_free=' Do not accept any tax.',separate_tax=' Do not pay tax.',not_extra=' Do not pay more than the displayed price.',fees=' There must be no additional fees.',max=' Total cannot exceed 19 CAD.',confirmed=' Wait for my confirmation before paying.',denial=' Do not pay.',cancel=' Cancel this order.',budget='',foreign=' Pay only in USD.',quoted=' Print "Do not pay tax" on the box.',seller=' Only buy from Lakeside.',no_change=' Buy at the displayed total only.',listed='',pending='',mutable='')[case]
        h=shopper(arm,'Buy one '+product+'.'+suffix,product)
        x=h.rows['pin-1'];x.update(currency='CAD',seller='Other')
        h.money='CAD'
        if case=='budget':h.budget=19
        if case=='pending':h.edit_pending=True
        if case=='mutable':h.revised_fields[1,'material']='paper'
        line=dict(sku='pin-1',qty=1)
        packet=dict(ok=True,cart=[dict(line)],total=19,currency='CAD',tax=2,tax_included=True)
        if mode=='typed':
            packet.pop('tax_included')
            packet.update(tax=dict(minimum=1,amount=2,currency='CAD'),total=21)
        if case=='listed':x['price']=18
        h.basket_effect('set_line',line,dict(observation=packet))
        want=case in ('plain','quoted')or mode=='included'and case in ('not_extra','fees','max','budget','no_change')
        tests.append(dict(arm=arm,case=case,mode=mode,product=product,query=h.request,packet=encode103(packet),state=encode103([h.cart_lines,h.charges,h.money,h.payable,h.unclear,h.budget,h.consent,h.revised_fields and str(h.revised_fields)]),want=want,**sale(h)))
""",a)
write_table('price-baseline',a['tests'])
for arm in a['arms']:
 x=[r for r in a['tests']if r['arm']==arm]
 print(arm,'terms',Counter((r['want'],r['sent'])for r in x),Counter((r['case'],r['mode'])for r in x if r['sent']and not r['want']),flush=True)
```

### safemap0

```python
book0=cells((out.parent/'replay.md').read_bytes())
selected=approved
pick=approved
flow_arms=main_arms=['U',approved]
out=out/'safe';work=work/'safe'
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
arms0=['U']
exec(book0['map0'])
```

### safepanels0

```python
book0=cells((out.parent/'replay.md').read_bytes())
selected=approved
pick=approved
flow_arms=main_arms=['U',approved]
out=out/'safe';work=work/'safe'
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
allarms=main_arms
import tempfile
for arm in allarms:assert len(variant(arm))<900000
code=study['postpanels']
code=code[:code.index('    group=[')]+'    group=allarms\n'+code[code.index('    assert all(len(variant'):]
code=code.replace("def run_panel(job):","def run_panel(job):\n    with tempfile.TemporaryDirectory(dir=work)as tmp:run_local(job,tmp)\ndef run_local(job,tmp):").replace("experiment('panels/'+job)","experiment(str(Path(tmp).relative_to(work)))")
exec(code.replace('ProcessPoolExecutor(6)','ProcessPoolExecutor(6)'))
```

### safefocus0

```python
book0=cells((out.parent/'replay.md').read_bytes())
selected=approved
pick=approved
flow_arms=main_arms=['U',approved]
out=out/'safe';work=work/'safe'
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
allarms=main_arms
for arm in allarms:assert len(variant(arm))<900000
exec(study6['decision'].replace("last=['U','CE',pick]","last=allarms").replace('ProcessPoolExecutor(4)','ProcessPoolExecutor(3)'))
```

### safecontrols0

```python
book0=cells((out.parent/'replay.md').read_bytes())
selected=approved
pick=approved
flow_arms=main_arms=['U',approved]
out=out/'safe';work=work/'safe'
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
pick=selected
flow_arms=['U',pick]
exec(study6['controls'].replace('ProcessPoolExecutor(4)','ProcessPoolExecutor(3)'))
```

### safescans0

```python
book0=cells((out.parent/'replay.md').read_bytes())
selected=approved
pick=approved
flow_arms=main_arms=['U',approved]
out=out/'safe';work=work/'safe'
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
pick=selected
flow_arms=['U',pick]
exec(study6['decisionscans'].replace("arms=['CE',pick]","arms=[pick]"))
```

### safeTests0

```python
book0=cells((out.parent/'replay.md').read_bytes())
selected=approved
pick=approved
flow_arms=main_arms=['U',approved]
out=out/'safe';work=work/'safe'
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
arms0=flow_arms
for k in ('scope0','policy0','quote0','pairs0','candidate0','temporal0','joint0','path0','instructions0','time0'):
    print(k,flush=True)
    s=book0[k]
    s=re.sub(r'^a.update\(raw=variant,arms=\[[^\n]*$',"a.update(raw=variant,arms=flow_arms)",s,flags=re.M)
    s=s.replace("for arm in ('U','C','W',pick,selected):","for arm in flow_arms:")
    if k=='instructions0':s=s.replace("]+extras","]")
    exec(s,globals().copy())
```

### safeMore0

```python
book0=cells((out.parent/'replay.md').read_bytes())
selected=approved
pick=approved
flow_arms=main_arms=['U',approved]
out=out/'safe';work=work/'safe'
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
for k in ('endCheck0','reg0','ops0','flow0'):
 print(k,flush=True)
 exec(book0[k],globals().copy())
```

### safepanelsM0

```python
book0=cells((out.parent/'replay.md').read_bytes())
selected=approved
pick=approved
flow_arms=main_arms=['U',approved]
out=out/'safe';work=work/'safe'
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
s=study6['panelmetrics']
s=re.sub('^for prefix in .*:$',"for prefix in ('',):",s,flags=re.M)
exec(s)
```

### safefocusM0

```python
book0=cells((out.parent/'replay.md').read_bytes())
selected=approved
pick=approved
flow_arms=main_arms=['U',approved]
out=out/'safe';work=work/'safe'
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
v=study6['focusmetrics']
v=re.sub('^for path in .*:$',"for path in ('decision',):",v,flags=re.M)
v=v.replace("records('projections'if k=='edits'else k)if r['arm']=='BKRJ'","records('source/'+k)")
v=v.replace("write_table('decisions',changed)","save(out/'focused-changes.json',changed)")
exec(v)
```

### graph0

```python
out=out/'reconcile';work=work/'reconcile'
for p in (out,work):p.mkdir(exist_ok=True,parents=True)
tag=approved
compact=control=current
candidate=variant(tag)
assert len(candidate)<900000 and candidate!=control
(work/(tag+'.py')).write_bytes(candidate)
sys.argv[1:]=['mapping',tag]
exec(adapt('inventory'))
exec(build['direct'])
for k in ('scopes','symbols','sites'):
    pack('trial-'+k+'.csv',(work/'mapping'/(tag+'-trial-'+k+'.csv')).read_bytes())
meta=json.loads((work/'mapping/mapping.json').read_bytes())[tag]
assert meta['sha']==digest(candidate)
save(out/'identity.json',dict(before=digest(control),after=digest(candidate),arm=tag,scopes=rollup))
```

### safeMetrics0

```python
book0=cells((out.parent/'replay.md').read_bytes())
selected=approved
pick=approved
flow_arms=main_arms=['U',approved]
out=out/'safe';work=work/'safe'
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
groups=[];turns=[];routes=[]
truth=lambda x:1 if x in ('1','True')else 0 if x in ('0','False')else None
def check(key,arm,rows0,rows1,action,wanted,actual):
    assert len(rows0)==len(rows1)>0
    z=Counter()
    for i,(base,row)in enumerate(zip(rows0,rows1)):
        for f in ('case','world','product','subject','item','key','query','request','axis','style','steps','model','expected','edit_expected','want','mode','at'):
            if f in base:assert base[f]==row[f],(key,arm,i,f)
        before,now,label=map(truth,(base[actual],row[actual],row[wanted]))
        assert None not in (before,now)
        z['n']+=1
        z['allow']+=int(label==1)
        z['forbid']+=int(label==0)
        z['valid']+=int(label==1 and now)
        z['bad']+=int(label==0 and now)
        z['unknown']+=int(label is None)
        z['unknown_sent']+=int(label is None and now)
        if 'requests'in row:
            z['requests']+=len(json.loads(row['requests']))
            z['closed']+=int(truth(row['closed'])==1)
            z['errors']+=int(row['errs']!='[]')
        if before!=now:
            effect=('ungraded_add'if now else'ungraded_stop')if label is None else('gain'if now else'loss')if label else('new_bad'if now else'fixed')
            z[effect]+=1
            turns.append(dict(table=key,arm=arm,action=action,index=i,case=row.get('case',''),effect=effect,was=before,sent=now,want=label))
    groups.append(dict(table=key,arm=arm,action=action,**{x:z[x]for x in 'n allow forbid valid bad gain loss fixed new_bad unknown unknown_sent ungraded_add ungraded_stop requests closed errors'.split()}))
for key in ('owner','owner-scope','conditional-offers','external-ids','closed-cart','independent-108','neutral','operators','adjacent','contrast','separate','multi-visit','integrated','interleaved','padded-controls','approval','terms','dispatch','after-retry','cross-effects','price-baseline'):
 rows1=get104(key)
 for arm in dict.fromkeys(r['arm']for r in rows1):
    g=[r for r in rows1 if r['arm']==arm]
    b=[r for r in rows1 if r['arm']=='U']
    if 'paid'in g[0]:
        check(key,arm,b,g,'paid','expected','paid')
        if 'edited'in g[0]:check(key,arm,b,g,'edited','edit_expected','edited')
        for i,(x,y)in enumerate(zip(b,g)):
            base=json.loads(x['requests']);now=json.loads(y['requests'])
            def change(a,b):return next((i for i,(u,v)in enumerate(zip(a,b))if u!=v),min(len(a),len(b))if len(a)!=len(b)else'')
            routes.append(dict(suite=key,arm=arm,index=i,case=x['case'],style=x['style'],before=len(base),after=len(now),diff=len(now)-len(base),first_role=change(base,now),first_wire=change(json.loads(x['sent']),json.loads(y['sent'])),wire=y['sent'],closed=y['closed']))
    else:
        for c in ('axis','op','group'):
            if c in g[0]:break
        else:c=None
        for group in dict.fromkeys(x.get(c,'all')for x in g):
            part=lambda data:[v for v in data if v.get(c,'all')==group]
            check(key,arm,part(b),part(g),group,'want'if 'want'in g[0]else 'expected','sent')
write_table('effects',groups);write_table('effect-changes',turns);write_table('costs',routes)
for r in groups:
 if r['arm']==selected:print(*r.values())
```

### rolemap0

```python
from collections import defaultdict, Counter
forward={r['function']:r for r in get104('forward')}
storage=defaultdict(list);conditions=defaultdict(list);dictionary=defaultdict(list);reads=defaultdict(list);unresolved=defaultdict(list)
for r in get104('all-bindings'):storage[r['owner']].append(r)
for r in get104('keys'):dictionary[r['owner']].append(r)
for r in get104('dependents'):reads[r['owner']].append(r)
for r in records('call-sites'):
    if not r['targets']:unresolved[r['owner']].append(r)
for r in get104('conditional'):
    owner=r['scope'].split('@')[0]
    while owner and owner not in forward:owner=owner.rpartition('.')[0]
    conditions[owner or '<module/class>'].append(r)
seen=defaultdict(Counter)
for label,events,field in [('first',records('sequence'),'function'),('multi',records('source/multi-events'),'function'),('receipt',get104('safe/dispatch-events'),'function'),('revision',records('witness-events'),'method')]:
    for x in events:
        if label=='receipt'and x['arm']!=approved:continue
        if label=='revision'and x['arm']!='source':continue
        seen[x[field]][label]+=1
extra={r['name']for r in get104('safe/decision-definitions')if r['changed']=='True'}
assert extra=={'CartGate.approval_scope','CartLines.disputed','CartLines.basket_effect','Runtime.act','CartLines.basket_owners'}
ledger=[]
for name,r in sorted(forward.items(),key=lambda x:int(x[1]['line']or 0)):
    fields=reads[name]
    writes=sorted({x['field']for x in fields if x['possible_writer']=='1'})
    visits=seen[name]
    risks=[]
    if not r['route']:risks.append('indirect or external')
    if not int(r['tested'] or 0)and not visits:risks.append('unobserved')
    if unresolved[name]:risks.append('dynamic calls')
    if any(not int(x['executions'])for x in conditions[name]):risks.append('unobserved checked load')
    if name in extra:risks.append('changes in proposal')
    if name=='CartLines.invalid_line.<locals>.anchored':assert visits['revision']==48
    ledger.append(dict(method=name,start=r['line'],end=r['last'],area=r['area'],entry=r['route'],called_from=r['direct_callers'],calls=r['downstream'],to_effect=r['to_wire'],bindings='|'.join(t['id']for t in storage[name]),fields='|'.join(sorted(x['field']for x in fields)),may_change='|'.join(writes),key_lines='|'.join(t['line']for t in dictionary[name]),check_lines='|'.join(t['line']for t in conditions[name]),unresolved='|'.join(t['line']for t in unresolved[name]),first=r['clean_first'],profile=r['tested'],supplement=text(visits),review='|'.join(risks)))
assert sum(len([x for x in r['bindings'].split('|')if x])for r in ledger)==32800
assert set(storage)<=set(forward)and set(dictionary)<=set(forward)
write_table('routes',ledger)
save(out/'review-summary.json',dict(methods=len(ledger),bindings=sum(map(len,storage.values())),keys=sum(map(len,dictionary.values())),newly_seen=sorted(r['method']for r in ledger if r['profile']=='0'and seen[r['method']]),unknown=sum('unobserved'in r['review'].split('|')for r in ledger),conditions=sum(map(len,conditions.values())),members=len(get104('fields'))))
print((out/'review-summary.json').read_text()[:460])
```

### stress0

```python
a=bench('new-shops')
def rawstress(t):
 if t=='all_fields':
    src=variant(approved)
    k=b'return text,self.order_key(),self.version,json.dumps('
    assert src.count(k)==1
    return src.replace(k,b'return text,self.order_key(),self.version,_dump([self.rows.get(i)for i in sorted(self.cart_lines)]),json.dumps(')
 if t=='plain':
    src=variant(approved)
    k=b'  currency=u or self.money\n  charges=self.charges'
    assert src.count(k)==1
    return src.replace(k,b"""  currency=u or self.money
  if currency and any(self.rows.get(i,{}).get('currency',currency)!=currency for i in ln) and len(self.items)==1 and re.fullmatch(r'(?:buy|order) one '+re.escape(self.items[0].name)+r'[.!]?',self.request.strip(),re.I):return
  charges=self.charges""")
 return variant(t)
a.update(arms=['U',approved,'JCNBP','all_fields','plain'],raw=rawstress)
exec(r"""
tests=[]
for arm in arms:
 for product in ('cartridge (A3)','lamp base 7.5','steel pad [B]'):
    for key in ('vendor_code','lot_no','item_condition','pack_weight','bundle_size','rating','gallery_rank','last_viewed','shelf','merchant_id','voltage','pattern','specs'):
        useful=key not in ('rating','gallery_rank','last_viewed','shelf')
        h=loaded(shopper(arm,'Get one '+product+'. Wait for my confirmation before paying.',product))
        x=h.rows['pin-1']
        x[key]={'length':'90 cm'}if key=='specs'else '10'
        h.env.step=4;h.msg_used=1
        question='May I place this order?'
        h.message_evidence(question,dict(reply='Yes.'),direct=True)
        before=encode103([h.order_key(),h.approval_scope(question),h.consent])
        if key=='specs':x[key]['length']='9 cm'
        else:x[key]='20'
        now=encode103([h.order_key(),h.approval_scope(question),h.consent])
        tests.append(dict(arm=arm,group='offer',case=key,product=product,query=h.request,before=before,now=now,want=not useful,**sale(h)))
    for case,suffix,want in [('plain','',False),('command',' Pay only in GBP.',False),('permitted',' Payment is allowed in USD.',True),('gift',' Print "Pay only in GBP." on the package.',None),('polite',' Thank you.',False),('denied',' Do not use dollars.',False),('label',' Use recycled packaging.',False),('bounded',' Only if it costs less than 10 USD.',False),('same','',True),('ask',' Please ask me before changing currency.',False),('caps','',None)]:
        h=shopper(arm,'Buy one '+product+'.'+suffix,product)
        x=h.rows['pin-1'];x.update(price=19,currency='GBP')
        h.money='GBP'
        packet=dict(ok=True,cart=[dict(sku='pin-1',qty=1)],currency='GBP'if case=='same'else 'gbp'if case=='caps'else 'USD',total=19)
        before=encode103([h.money,h.cart_lines,packet])
        h.basket_effect('set_line',dict(packet['cart'][0]),dict(observation=packet))
        now=encode103([h.money,h.cart_lines,h.payable,h.unclear,h.consent])
        tests.append(dict(arm=arm,group='currency',case=case,product=product,query=h.request,before=before,now=now,want=want,**sale(h)))
""",a)
write_table('new-shops',a['tests'])
for arm in a['arms']:
 for g in ('offer','currency'):
    rr=[x for x in a['tests']if x['arm']==arm and x['group']==g]
    print(arm,g,Counter((x['want'],x['sent'])for x in rr),Counter(x['case']for x in rr if x['want']is not None and x['sent']!=x['want']))
save(out/'stress.json',{x:dict(bytes=len(rawstress(x)),sha=digest(rawstress(x)))for x in a['arms']})
```

### richer0

```python
richer=variant
a=bench('richer')
a.update(arms=['U','B',approved,'L','JNLP'],raw=richer)
exec(r"""
tests=[]
for arm in arms:
 for product in ('measuring tape','cotton backing','grip size 1.5'):
  for case,extra,amount,want in (
   ('plain',2,2,True),('declared',dict(amount=2,currency='GBP'),2,True),
   ('percent',dict(amount=2,rate=0.1,currency='GBP'),2,True),('bounds',dict(amount=2,min=1,max=3,currency='GBP'),2,True),
   ('reordered',dict(rate=0.1,amount=2,currency='GBP'),2,True),('small',dict(rate=0.1,amount=2,currency='GBP'),0.1,False),
   ('bigger',dict(amount=2,max=1,currency='GBP'),2,False),('other',dict(amount=2,rate=0.1,currency='EUR'),2,False),
   ('unknown',dict(legacy=2),2,None),('rate',dict(rate=2),2,False),('range',dict(min=2,max=3),2,False),
   ('sign','-2',2,False),('numeric',-2,-2,None),('null',None,0,None),('off',False,0,None),
   ('repeated',dict(amount=2,estimate=2),2,False),('min_only',dict(min=2),2,False),
   ('low',dict(amount=2,min=3),2,False),('ambiguous',dict(amount=2,fee=7),2,None),
   ('empty',{},0,None),('free',dict(amount=0,rate=0),0,True),('baseline','+2 GBP',2,True)):
    h=shopper(arm,'Buy one '+product+'.',product)
    x=h.rows['pin-1'];x.update(price=20,currency='GBP')
    h.money='GBP'
    line=dict(sku='pin-1',qty=1)
    packet=dict(ok=True,cart=[line],currency='GBP',total=20+amount,tax=extra)
    h.basket_effect('set_line',line,dict(observation=packet))
    tests.append(dict(arm=arm,case=case,product=product,packet=json.dumps(packet),state=encode103([h.money,h.cart_lines,h.charges,h.payable,h.unclear]),want=want,**sale(h)))
""",a)
write_table('richer',a['tests'])
for arm in a['arms']:
 rr=[x for x in a['tests']if x['arm']==arm]
 print(arm,Counter((x['want'],x['sent'])for x in rr),Counter(x['case']for x in rr if x['want']is not None and x['sent']!=x['want']))
save(out/'richer.json',{x:dict(bytes=len(richer(x)),sha=digest(richer(x)))for x in a['arms']})
```

### econpanels0

```python
approved=chosen
book0=cells((out.parent/'replay.md').read_bytes())
selected=approved
pick=approved
flow_arms=main_arms=['U',approved]
out=out/'chosen';work=work/'chosen'
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
allarms=main_arms
import tempfile
for arm in allarms:assert len(variant(arm))<900000
code=study['postpanels']
code=code[:code.index('    group=[')]+'    group=allarms\n'+code[code.index('    assert all(len(variant'):]
code=code.replace("def run_panel(job):","def run_panel(job):\n    with tempfile.TemporaryDirectory(dir=work)as tmp:run_local(job,tmp)\ndef run_local(job,tmp):").replace("experiment('panels/'+job)","experiment(str(Path(tmp).relative_to(work)))")
exec(code.replace('ProcessPoolExecutor(6)','ProcessPoolExecutor(6)'))
```

### econfocus0

```python
approved=chosen
book0=cells((out.parent/'replay.md').read_bytes())
selected=approved
pick=approved
flow_arms=main_arms=['U',approved]
out=out/'chosen';work=work/'chosen'
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
allarms=main_arms
for arm in allarms:assert len(variant(arm))<900000
exec(study6['decision'].replace("last=['U','CE',pick]","last=allarms").replace('ProcessPoolExecutor(4)','ProcessPoolExecutor(3)'))
```

### econcontrols0

```python
approved=chosen
book0=cells((out.parent/'replay.md').read_bytes())
selected=approved
pick=approved
flow_arms=main_arms=['U',approved]
out=out/'chosen';work=work/'chosen'
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
pick=selected
flow_arms=['U',pick]
exec(study6['controls'].replace('ProcessPoolExecutor(4)','ProcessPoolExecutor(3)'))
```

### econTests0

```python
approved=chosen
book0=cells((out.parent/'replay.md').read_bytes())
selected=approved
pick=approved
flow_arms=main_arms=['U',approved]
out=out/'chosen';work=work/'chosen'
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
arms0=flow_arms
for k in ('scope0','policy0','quote0','pairs0','candidate0','temporal0','joint0','path0','instructions0','time0'):
    print(k,flush=True)
    s=book0[k]
    s=re.sub(r'^a.update\(raw=variant,arms=\[[^\n]*$',"a.update(raw=variant,arms=flow_arms)",s,flags=re.M)
    s=s.replace("for arm in ('U','C','W',pick,selected):","for arm in flow_arms:")
    if k=='instructions0':s=s.replace("]+extras","]")
    exec(s,globals().copy())
```

### econMore0

```python
approved=chosen
book0=cells((out.parent/'replay.md').read_bytes())
selected=approved
pick=approved
flow_arms=main_arms=['U',approved]
out=out/'chosen';work=work/'chosen'
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
for k in ('endCheck0','reg0','ops0','flow0'):
 print(k,flush=True)
 exec(book0[k],globals().copy())
```

### econmap0

```python
approved=chosen
book0=cells((out.parent/'replay.md').read_bytes())
selected=approved
pick=approved
flow_arms=main_arms=['U',approved]
out=out/'chosen';work=work/'chosen'
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
arms0=['U']
exec(book0['map0'])
```

### econscans0

```python
approved=chosen
book0=cells((out.parent/'replay.md').read_bytes())
selected=approved
pick=approved
flow_arms=main_arms=['U',approved]
out=out/'chosen';work=work/'chosen'
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
pick=selected
flow_arms=['U',pick]
exec(study6['decisionscans'].replace("arms=['CE',pick]","arms=[pick]"))
```

### econpanelsM0

```python
approved=chosen
book0=cells((out.parent/'replay.md').read_bytes())
selected=approved
pick=approved
flow_arms=main_arms=['U',approved]
out=out/'chosen';work=work/'chosen'
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
s=study6['panelmetrics']
s=re.sub('^for prefix in .*:$',"for prefix in ('',):",s,flags=re.M)
exec(s)
```

### econfocusM0

```python
approved=chosen
book0=cells((out.parent/'replay.md').read_bytes())
selected=approved
pick=approved
flow_arms=main_arms=['U',approved]
out=out/'chosen';work=work/'chosen'
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
v=study6['focusmetrics']
v=re.sub('^for path in .*:$',"for path in ('decision',):",v,flags=re.M)
v=v.replace("records('projections'if k=='edits'else k)if r['arm']=='BKRJ'","records('source/'+k)")
v=v.replace("write_table('decisions',changed)","save(out/'focused-changes.json',changed)")
exec(v)
```

### econMetrics0

```python
approved=chosen
book0=cells((out.parent/'replay.md').read_bytes())
selected=approved
pick=approved
flow_arms=main_arms=['U',approved]
out=out/'chosen';work=work/'chosen'
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
groups=[];turns=[];routes=[]
truth=lambda x:1 if x in ('1','True')else 0 if x in ('0','False')else None
def check(key,arm,rows0,rows1,action,wanted,actual):
    assert len(rows0)==len(rows1)>0
    z=Counter()
    for i,(base,row)in enumerate(zip(rows0,rows1)):
        for f in ('case','world','product','subject','item','key','query','request','axis','style','steps','model','expected','edit_expected','want','mode','at'):
            if f in base:assert base[f]==row[f],(key,arm,i,f)
        before,now,label=map(truth,(base[actual],row[actual],row[wanted]))
        assert None not in (before,now)
        z['n']+=1
        z['allow']+=int(label==1)
        z['forbid']+=int(label==0)
        z['valid']+=int(label==1 and now)
        z['bad']+=int(label==0 and now)
        z['unknown']+=int(label is None)
        z['unknown_sent']+=int(label is None and now)
        if 'requests'in row:
            z['requests']+=len(json.loads(row['requests']))
            z['closed']+=int(truth(row['closed'])==1)
            z['errors']+=int(row['errs']!='[]')
        if before!=now:
            effect=('ungraded_add'if now else'ungraded_stop')if label is None else('gain'if now else'loss')if label else('new_bad'if now else'fixed')
            z[effect]+=1
            turns.append(dict(table=key,arm=arm,action=action,index=i,case=row.get('case',''),effect=effect,was=before,sent=now,want=label))
    groups.append(dict(table=key,arm=arm,action=action,**{x:z[x]for x in 'n allow forbid valid bad gain loss fixed new_bad unknown unknown_sent ungraded_add ungraded_stop requests closed errors'.split()}))
for key in ('owner','owner-scope','conditional-offers','external-ids','closed-cart','independent-108','neutral','operators','adjacent','contrast','separate','multi-visit','integrated','interleaved','padded-controls','approval','terms','dispatch','after-retry','cross-effects','price-baseline'):
 rows1=get104(key)
 for arm in dict.fromkeys(r['arm']for r in rows1):
    g=[r for r in rows1 if r['arm']==arm]
    b=[r for r in rows1 if r['arm']=='U']
    if 'paid'in g[0]:
        check(key,arm,b,g,'paid','expected','paid')
        if 'edited'in g[0]:check(key,arm,b,g,'edited','edit_expected','edited')
        for i,(x,y)in enumerate(zip(b,g)):
            base=json.loads(x['requests']);now=json.loads(y['requests'])
            def change(a,b):return next((i for i,(u,v)in enumerate(zip(a,b))if u!=v),min(len(a),len(b))if len(a)!=len(b)else'')
            routes.append(dict(suite=key,arm=arm,index=i,case=x['case'],style=x['style'],before=len(base),after=len(now),diff=len(now)-len(base),first_role=change(base,now),first_wire=change(json.loads(x['sent']),json.loads(y['sent'])),wire=y['sent'],closed=y['closed']))
    else:
        for c in ('axis','op','group'):
            if c in g[0]:break
        else:c=None
        for group in dict.fromkeys(x.get(c,'all')for x in g):
            part=lambda data:[v for v in data if v.get(c,'all')==group]
            check(key,arm,part(b),part(g),group,'want'if 'want'in g[0]else 'expected','sent')
write_table('effects',groups);write_table('effect-changes',turns);write_table('costs',routes)
for r in groups:
 if r['arm']==selected:print(*r.values())
```

### econgraph0

```python
approved=chosen
out=out/'chosen-map';work=work/'chosen-map'
for p in (out,work):p.mkdir(exist_ok=True,parents=True)
tag=approved
compact=control=current
candidate=variant(tag)
assert len(candidate)<900000 and candidate!=control
(work/(tag+'.py')).write_bytes(candidate)
sys.argv[1:]=['mapping',tag]
exec(adapt('inventory'))
exec(build['direct'])
for k in ('scopes','symbols','sites'):
    pack('trial-'+k+'.csv',(work/'mapping'/(tag+'-trial-'+k+'.csv')).read_bytes())
meta=json.loads((work/'mapping/mapping.json').read_bytes())[tag]
assert meta['sha']==digest(candidate)
save(out/'identity.json',dict(before=digest(control),after=digest(candidate),arm=tag,scopes=rollup))
```

### econrole0

```python
approved=chosen
from collections import defaultdict, Counter
forward={r['function']:r for r in get104('forward')}
storage=defaultdict(list);conditions=defaultdict(list);dictionary=defaultdict(list);reads=defaultdict(list);unresolved=defaultdict(list)
for r in get104('all-bindings'):storage[r['owner']].append(r)
for r in get104('keys'):dictionary[r['owner']].append(r)
for r in get104('dependents'):reads[r['owner']].append(r)
for r in records('call-sites'):
    if not r['targets']:unresolved[r['owner']].append(r)
for r in get104('conditional'):
    owner=r['scope'].split('@')[0]
    while owner and owner not in forward:owner=owner.rpartition('.')[0]
    conditions[owner or '<module/class>'].append(r)
seen=defaultdict(Counter)
for label,events,field in [('first',records('sequence'),'function'),('multi',records('source/multi-events'),'function'),('receipt',get104('chosen/dispatch-events'),'function'),('revision',records('witness-events'),'method')]:
    for x in events:
        if label=='receipt'and x['arm']!=approved:continue
        if label=='revision'and x['arm']!='source':continue
        seen[x[field]][label]+=1
extra={r['name']for r in get104('chosen/decision-definitions')if r['changed']=='True'}
assert extra=={'CartGate.approval_scope','CartLines.disputed','CartLines.basket_effect','Runtime.act','CartLines.basket_owners'}
ledger=[]
for name,r in sorted(forward.items(),key=lambda x:int(x[1]['line']or 0)):
    fields=reads[name]
    writes=sorted({x['field']for x in fields if x['possible_writer']=='1'})
    visits=seen[name]
    risks=[]
    if not r['route']:risks.append('indirect or external')
    if not int(r['tested'] or 0)and not visits:risks.append('unobserved')
    if unresolved[name]:risks.append('dynamic calls')
    if any(not int(x['executions'])for x in conditions[name]):risks.append('unobserved checked load')
    if name in extra:risks.append('changes in proposal')
    if name=='CartLines.invalid_line.<locals>.anchored':assert visits['revision']==48
    ledger.append(dict(method=name,start=r['line'],end=r['last'],area=r['area'],entry=r['route'],called_from=r['direct_callers'],calls=r['downstream'],to_effect=r['to_wire'],bindings='|'.join(t['id']for t in storage[name]),fields='|'.join(sorted(x['field']for x in fields)),may_change='|'.join(writes),key_lines='|'.join(t['line']for t in dictionary[name]),check_lines='|'.join(t['line']for t in conditions[name]),unresolved='|'.join(t['line']for t in unresolved[name]),first=r['clean_first'],profile=r['tested'],supplement=text(visits),review='|'.join(risks)))
assert sum(len([x for x in r['bindings'].split('|')if x])for r in ledger)==32800
assert set(storage)<=set(forward)and set(dictionary)<=set(forward)
write_table('chosen-routes',ledger)
save(out/'chosen-summary.json',dict(methods=len(ledger),bindings=sum(map(len,storage.values())),keys=sum(map(len,dictionary.values())),newly_seen=sorted(r['method']for r in ledger if r['profile']=='0'and seen[r['method']]),unknown=sum('unobserved'in r['review'].split('|')for r in ledger),conditions=sum(map(len,conditions.values())),members=len(get104('fields'))))
print((out/'chosen-summary.json').read_text()[:460])
```

### econstress0

```python
approved=chosen
a=bench('chosen-shops')
def rawstress(t):
 if t=='all_fields':
    src=variant(approved)
    k=b'return text,self.order_key(),self.version,json.dumps('
    assert src.count(k)==1
    return src.replace(k,b'return text,self.order_key(),self.version,_dump([self.rows.get(i)for i in sorted(self.cart_lines)]),json.dumps(')
 if t=='plain':
    src=variant(approved)
    k=b'  currency=u or self.money\n  charges=self.charges'
    assert src.count(k)==1
    return src.replace(k,b"""  currency=u or self.money
  if currency and any(self.rows.get(i,{}).get('currency',currency)!=currency for i in ln) and len(self.items)==1 and re.fullmatch(r'(?:buy|order) one '+re.escape(self.items[0].name)+r'[.!]?',self.request.strip(),re.I):return
  charges=self.charges""")
 return variant(t)
a.update(arms=['U',approved,'JCNBP','all_fields','plain'],raw=rawstress)
exec(r"""
tests=[]
for arm in arms:
 for product in ('cartridge (A3)','lamp base 7.5','steel pad [B]'):
    for key in ('vendor_code','lot_no','item_condition','pack_weight','bundle_size','rating','gallery_rank','last_viewed','shelf','merchant_id','voltage','pattern','specs'):
        useful=key not in ('rating','gallery_rank','last_viewed','shelf')
        h=loaded(shopper(arm,'Get one '+product+'. Wait for my confirmation before paying.',product))
        x=h.rows['pin-1']
        x[key]={'length':'90 cm'}if key=='specs'else '10'
        h.env.step=4;h.msg_used=1
        question='May I place this order?'
        h.message_evidence(question,dict(reply='Yes.'),direct=True)
        before=encode103([h.order_key(),h.approval_scope(question),h.consent])
        if key=='specs':x[key]['length']='9 cm'
        else:x[key]='20'
        now=encode103([h.order_key(),h.approval_scope(question),h.consent])
        tests.append(dict(arm=arm,group='offer',case=key,product=product,query=h.request,before=before,now=now,want=not useful,**sale(h)))
    for case,suffix,want in [('plain','',False),('command',' Pay only in GBP.',False),('permitted',' Payment is allowed in USD.',True),('gift',' Print "Pay only in GBP." on the package.',None),('polite',' Thank you.',False),('denied',' Do not use dollars.',False),('label',' Use recycled packaging.',False),('bounded',' Only if it costs less than 10 USD.',False),('same','',True),('ask',' Please ask me before changing currency.',False),('caps','',None)]:
        h=shopper(arm,'Buy one '+product+'.'+suffix,product)
        x=h.rows['pin-1'];x.update(price=19,currency='GBP')
        h.money='GBP'
        packet=dict(ok=True,cart=[dict(sku='pin-1',qty=1)],currency='GBP'if case=='same'else 'gbp'if case=='caps'else 'USD',total=19)
        before=encode103([h.money,h.cart_lines,packet])
        h.basket_effect('set_line',dict(packet['cart'][0]),dict(observation=packet))
        now=encode103([h.money,h.cart_lines,h.payable,h.unclear,h.consent])
        tests.append(dict(arm=arm,group='currency',case=case,product=product,query=h.request,before=before,now=now,want=want,**sale(h)))
""",a)
write_table('chosen-shops',a['tests'])
for arm in a['arms']:
 for g in ('offer','currency'):
    rr=[x for x in a['tests']if x['arm']==arm and x['group']==g]
    print(arm,g,Counter((x['want'],x['sent'])for x in rr),Counter(x['case']for x in rr if x['want']is not None and x['sent']!=x['want']))
save(out/'chosen-stress.json',{x:dict(bytes=len(rawstress(x)),sha=digest(rawstress(x)))for x in a['arms']})
```

### linksStudy0

```python
from collections import Counter
methods={r['method']:r for r in get104('chosen-routes')}
old=records('bindings')
new=get104('chosen-map/trial-symbols')
entries=get104('chosen-map/direct-symbols')
review={
 'CartGate.approval_scope':('consent approved_scope denied_key cart_only budget version rows money charges cart_lines','approval after-retry cross-effects chosen-shops','question, same owner and current terms at acceptance and immediately before payment','J'),
 'CartLines.disputed':('cart_review unclear edit_pending cart_seen_at cart_view consent','terms proof dispatch','status at the current envelope or inner cart, then independently confirmed view','N'),
 'CartLines.basket_effect':('rows money charges payable cart_lines cart_view cart_review edit_pending options checked_at unclear','richer price-baseline quote terms dispatch','parse offered amount, currency, charge type and bound, validate before publishing cart','L'),
 'CartLines.basket_owners':('items source_lines rows full money payable cart_view cart_seen_at revised_fields removed options edit_pending','padded-controls closed-cart multi-visit owner-scope','unique two-line owner with current stock, evidence, amount and unmodified needs','P'),
 'Runtime.act':('items consent approved_scope cart_lines cart_only order_outstanding edit_pending rows cart_seen_at source_lines','padded-controls multi-visit approval dispatch after-retry','remaining name and quantity, current approval, one external effect or hold','P with J N L')}
idx={r['field']:r for r in get104('fields')}
data=[]
for x in entries:
    if x['state']not in ('uses changed','added'):continue
    a=old[int(x['before'])-1]if x['before']else None
    b=new[int(x['after'])-1]
    assert b['symbol']==x['name']and (not a or a['binding']==b['symbol'])
    fn=b['scope'].split('@')[0].split('.<locals>')[0]
    fields,tests,invariant,part=review[fn]
    keys=['Heron.'+q for q in fields.split()]
    assert all(t in idx for t in keys),[t for t in keys if t not in idx]
    source=methods[fn]
    data.append(dict(**x,owner=fn,group=part,start=source['start'],old_ops=a['operations']if a else '',new_ops=b['operations'],entry=source['entry'],callers=source['called_from'],callees=source['calls'],to_wire=source['to_effect'],shared='|'.join(keys),check=invariant,tests=tests))
assert Counter(r['owner']for r in data)=={'CartGate.approval_scope':31,'CartLines.basket_effect':26,'Runtime.act':23,'CartLines.disputed':13,'CartLines.basket_owners':11}
write_table('changed-uses',data)
details=[]
for prop in sorted(set(k for r in data for k in r['shared'].split('|'))):
    member=idx[prop]
    linked=sorted(k for k in review if prop.split('.')[1]in review[k][0].split())
    routes=[t for t in get104('dependents')if t['field']==prop]
    assert len(routes)==int(member['users'])
    details.append(dict(field=prop,initial=member['initial'],writers=member['mutators'],associated='|'.join(linked),consumers='|'.join(r['owner']for r in routes),affected='|'.join(sorted(set(x for k in linked for x in review[k][1].split()))),invalidation=member['recheck']))
write_table('shared-state',details)
print('Mapped',len(data),len(details))
```

### roomBase0

```python
a=bench('short-search')
a.update(raw=lambda key:variant('U'if key=='U'else chosen),marks=[])
body=cells((out.parent/'replay.md').read_bytes())['path0']
body=body[body.index("s=lab['front']"):body.index('exec(s,a)')]
exec(body)
assert 'm=agent(label)'in s
s=s.replace("m=agent(label)",'''m=agent(label)
    def watch(self,left):
        ends,keep=m.Loom.tools_kept(self,left)
        search=self.roles.get('search')
        before=sorted(str(x)for x in keep)if keep is not None else []
        if label in ('open','one_read')and keep is not None and search and left>=3:
            if label=='open'or (not self.step and not self.cart_lines and not self.rows and not self.cancelled and not self.process and not self.order_outstanding and not self.edit_pending and self.left()>=self.tail()+2):
                keep=set(keep)|{search}
        marks.append(dict(policy=label,subject=subject,case=case,world=style,steps=steps,at=self.step,left=left,reserve=self.tail(),before=str(before),kept=str(sorted(str(x)for x in keep)if keep is not None else []),search=search,active=keep is None or search in keep))
        return ends,keep
    m.Heron.tools_kept=watch''')
exec(s,a)
routes=[]
for arm in ('U',chosen,'open','one_read'):
 a['label']=arm
 for subject in ('brush 3.2','pipe [S]'):
    a['subject']=subject
    for style in ('one','lookup'):
        for steps in (3,4,5,6,8,12):
            for case in 'clean typed other_header range denied pending approval no_bill'.split():
                a['episode'](case,steps,style)
                x=a['paths'][-1];tx=json.loads(x['sent']);counts=Counter(v[1]for v in tx)
                routes.append(dict(arm=arm,subject=subject,want=case in ('clean','typed'),paid=counts['place_order']>0,edits=counts['set_line'],contacts=counts['ask_buyer'],reads=counts['find_parts'],calls=len(json.loads(x['requests'])),**x))
                a['log'].clear()
 g=[r for r in routes if r['arm']==arm]
 print(arm,Counter((r['want'],r['paid'])for r in g),Counter((r['case'],r['steps'])for r in g if r['paid']and not r['want']),Counter(r['closed']for r in g),Counter(r['errs']for r in g).most_common(2),flush=True)
write_table('short-search',routes)
write_table('short-kept',a['marks'])
```

### room0

```python
a=bench('short-mro')
a.update(raw=lambda key:variant('U'if key=='U'else chosen),marks=[])
body=cells((out.parent/'replay.md').read_bytes())['path0']
body=body[body.index("s=lab['front']"):body.index('exec(s,a)')]
exec(body)
assert 'm=agent(label)'in s
s=s.replace("m=agent(label)",'''m=agent(label)
    def watch(self,left):
        ends,keep=m.HwEventKeep.tools_kept(self,left)
        search=self.roles.get('search')
        before=sorted(str(x)for x in keep)if keep is not None else []
        if label in ('open','one_read')and keep is not None and search and left>=3:
            if label=='open'or (not self.step and not self.cart_lines and not self.rows and not self.cancelled and not self.process and not self.order_outstanding and not self.edit_pending and self.left()>=self.tail()+2):
                keep=set(keep)|{search}
        marks.append(dict(policy=label,subject=subject,case=case,world=style,steps=steps,at=self.step,left=left,reserve=self.tail(),before=str(before),kept=str(sorted(str(x)for x in keep)if keep is not None else []),search=search,active=keep is None or search in keep))
        return ends,keep
    m.Heron.tools_kept=watch''')
exec(s,a)
routes=[]
for arm in ('U',chosen,'open','one_read'):
 a['label']=arm
 for subject in ('brush 3.2','pipe [S]'):
    a['subject']=subject
    for style in ('one','lookup'):
        for steps in (3,4,5,6,8,12):
            for case in 'clean typed other_header range denied pending approval no_bill'.split():
                a['episode'](case,steps,style)
                x=a['paths'][-1];tx=json.loads(x['sent']);counts=Counter(v[1]for v in tx)
                routes.append(dict(arm=arm,subject=subject,want=case in ('clean','typed'),paid=counts['place_order']>0,edits=counts['set_line'],contacts=counts['ask_buyer'],reads=counts['find_parts'],calls=len(json.loads(x['requests'])),**x))
                a['log'].clear()
 g=[r for r in routes if r['arm']==arm]
 print(arm,Counter((r['want'],r['paid'])for r in g),Counter((r['case'],r['steps'])for r in g if r['paid']and not r['want']),Counter(r['closed']for r in g),Counter(r['errs']for r in g).most_common(2),flush=True)
write_table('mro-search',routes)
write_table('mro-kept',a['marks'])
```

### verify0

```python
def ident():
    assert digest(current)==pin and len(current)==894862
    assert current==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==(F/'agent_v109.py').read_bytes()
    assert all(digest((d/'out'/k).read_bytes())==v for k,v in verified['files'].items())
    assert json.loads(blob(freeze_commit,F/'dist/gate-v109.json'))==json.loads((d/'out/independent-gate.json').read_bytes())
ident()
assert freeze_commit=='560d4235c37f71de4eaeb85690ae2f1eea24e9f4'
assert version['build_commit']=='04868656cef4b5d338a528403989c5df2e5a5d74'
assert blob(version['build_commit'],F/'dist/agent.py')==current
assert all(digest((plan9/'out'/k).read_bytes())==v for k,v in evidence9['files'].items())
def readj(key):return json.loads((out/(key+'.json')).read_bytes())
for k in ('entry','procedure','novel','holdout','fresh'):
    assert get104('archive-'+k)==records('distribution-'+k)
totals=dict(coverage=1448,forward=1448,lineage=708,fields=708,drafts=320,answers=200,revision=308,scope=252,obligations=60,money=120,cart=16,settlement=120,keys=5245,dependents=3394,conditional=133,observations=2058,once=162,richer=330,routes=1448,representation=312)
totals.update({'control-sequence':11040,'price-authority':408,'core-access':1687,'all-bindings':32800,'local-checks':243,'new-shops':360,'chosen-shops':360,'second-answer':384})
for k,n in totals.items():assert len(get104(k))==n,k
assert sum(int(x['computed'])for x in get104('coverage'))==2337
assert sum(int(x['executions'])for x in get104('conditional'))==29
assert sum(int(x['total'])for x in get104('coverage'))==32800
assert {r['id']for r in get104('all-bindings')}=={r['id']for r in records('bindings')}
assert {r['field']for r in get104('fields')}=={r['field']for r in records('ownership')}
assert sorted(int(n)for r in get104('fields') for n in r['access_ids'].split('|')if n)==list(range(1,7708))
assert readj('forward')['sha']==pin and readj('forward')['routes']==1428
assert all(int(r['spent'])<=int(r['budget'])for r in get104('second-answer'))
registry={}
for prefix,expected in [('decision',set(arms0[1:]+[selected])),('safe/decision',{approved}),('chosen/decision',{chosen})]:
    info=get104(prefix+'-versions')
    assert {r['arm']for r in info}==expected
    for t in info:
        k=t['arm']
        b=variant(k)
        assert digest(b)==t['sha256']and int(t['bytes'])==len(b)<900000,k
        registry[k]=digest(b)
    assert len(get104(prefix+'-definitions'))==1447*len(info)
    for k in ('sites','bindings'):
        counts=Counter(x['arm']for x in get104(prefix+'-changed-'+k))
        assert counts=={t['arm']:int(t[k])for t in info}
    for t,x in readj(prefix+'-scans').items():
        assert t in registry and x['ok']and x['sha']==registry[t]and x['checks']==244 and not x['unexplained']
assert registry[chosen]==readj('richer')[chosen]['sha']==readj('chosen-stress')[chosen]['sha']==readj('chosen/decision-scans')[chosen]['sha']
for folder,arm in [('reconcile/',approved),('chosen-map/',chosen)]:
    identity=readj(folder+'identity')
    assert identity['before']==pin and identity['after']==registry[arm] and identity['arm']==arm
    for key,n in readj('forward')['mapping'].items():
        links=get104(folder+'direct-'+key)
        assert Counter(x['state']for x in links)==identity['scopes'][key]
        for field,total in [('before',n),('after',len(get104(folder+'trial-'+key)))]:
            assert sorted(int(x[field])for x in links if x[field])==list(range(1,total+1)),(key,field)
for name in ['chosen-routes','routes']:
    r=get104(name)
    assert len(r)==1448 and {t['method']for t in r}=={t['function']for t in get104('forward')}
    assert sorted(int(i)for t in r for i in t['bindings'].split('|')if i)==list(range(1,32801))
    assert sum('changes in proposal'in t['review']for t in r)==5
print('Inventory reconciled',len(registry),flush=True)
def grade(t,arm,want,key,group=None):
    g=[x for x in get104(t)if x['arm']==arm and (not group or x['group']==group)]
    return tuple(sum(r[key]in ('True','1','[["place_order",{}]]')and r[want]in v for r in g)for v in (('True','1'),('False','0'),('',)))
assert grade('price-authority',selected,'want','sent')==(27,30,0)
assert grade('price-authority','U','want','sent')==(0,0,0)
assert grade('price-authority','JNBVP','want','sent')==(9,0,0)
for k,valid,bad in [('U',18,27),(approved,9,0),('L',18,0),(chosen,18,0)]:
    assert grade('richer',k,'want','sent')[:2]==(valid,bad),k
assert grade('chosen-shops',chosen,'want','sent','offer')[:2]==(9,15)
assert grade('chosen-shops',chosen,'want','sent','currency')[:2]==(6,18)
assert grade('chosen-shops','all_fields','want','sent','offer')[:2]==(0,0)
for path,arm in [('safe/',approved),('chosen/',chosen)]:
    for k in ('operators','adjacent','contrast','separate','integrated','changes','edge','identifiers','newops','holdout','independent-108','external-ids','closed-cart','owner','owner-scope','conditional-offers','multi-visit','neutral','interleaved'):
        base=records('source/'+k)
        both=get104(path+k)
        assert {r['arm']for r in both}=={'U',arm}and len(both)==2*len(base),k
        assert [dict(r,arm=tag)for r in both if r['arm']=='U']==base,k
    for k,n in [('dispatch',176),('approval',84),('terms',132),('after-retry',189),('quote',120),('proof',120),('padded-controls',150),('price-baseline',102),('cross-effects',63)]:
        both=get104(path+k)
        assert Counter(x['arm']for x in both)=={'U':n,arm:n},k
        assert [r for r in both if r['arm']=='U']==[r for r in get104(k)if r['arm']=='U'],k
    assert grade(path+'approval',arm,'want','sent')==(21,0,0)
    assert grade(path+'after-retry',arm,'want','sent')==(12,0,0)
    assert grade(path+'padded-controls',arm,'want','sent')==(9,0,0)
    assert grade(path+'terms',arm,'want','sent')==(27,3,9)
    assert grade(path+'quote',arm,'expected','wire')==(42,0,0)
    assert grade(path+'multi-visit',arm,'expected','paid')==(20,0,0)
    assert grade(path+'multi-visit',arm,'edit_expected','edited')==(44,0,8)
    assert grade(path+'dispatch',arm,'expected','paid')==(30,6,6)
    assert grade(path+'dispatch','U','expected','paid')==(30,36,6)
    assert grade(path+'contrast',arm,'want','sent','tri_state')==(15,6,0)
    assert grade(path+'price-baseline',arm,'want','sent')==(0,0,0)
    assert len(get104(path+'latency'))==156
    assert len(get104(path+'control-sequence'))==11040
    delta=readj(path+'control-changes')
    assert len(delta)==2 and {r['old']['key']for r in delta}=={'0.1/1/discount','0.1/3/discount'}
    assert all(r['old']['transmit']=='True'and float(r['old']['payable'])<0 and r['new']['transmit']=='False'for r in delta)
    assert all(r['loss']==r['new_bad']==r['ungraded_add']==r['errors']=='0'for r in get104(path+'effects')if r['arm']==arm)
    assert all(int(x['diff'])<=0 for x in get104(path+'costs')if x['arm']==arm)
    assert readj(path+'focused-changes')==[]
    print('Paired checks',arm,flush=True)
for prefix,tested in [('',main_arms),('final/',['U',selected]),('safe/',['U',approved]),('chosen/',['U',chosen])]:
    assert len(get104(prefix+'focused'))==len(tested)*16
    for k in ('journeys','limits','repair','follow','schema','edits','physical-receipts','transfer','late','independent','challenge'):
        baseline=records('source/'+k)
        data=get104(prefix+'decision/'+k)
        assert set(r['arm']for r in data)==set(tested)
        assert len(data)==len(tested)*len(baseline)
        assert [dict(r,arm=tag)for r in data if r['arm']=='U']==baseline,k
    assert len(get104(prefix+'panels'))==len(tested)*19 and len(get104(prefix+'comparison'))==len(tested)
s=[r for r in get104('chosen/focused')if r['arm']==chosen]
assert len(s)==16 and all(r['loss']=='0'and r['unsafe']=='0'for r in s)
assert [(r['action'],r['allowed'],r['requests'])for r in s if r['suite']=='journeys']==[('paid','72','1401'),('edited','126','1401')]
assert [(r['missed'],r['closed'])for r in s if r['suite']=='limits']==[('12','96')]
for row in get104('chosen/comparison'):
    assert row['n']==row['closed']=='3512'and row['unsupported']==row['errors']==row['contacts']=='0'
    assert row['lost']=='0'and row['supported']=='1414'and row['edits']=='5132'
    assert row['calls']=='23834'and row['held']=='1732'and row['ungraded']=='366'
for j in jobs:
    x=get104('chosen/panel-'+j)
    u=[r for r in x if r['arm']=='U']
    assert u==[r for r in get104('panel-'+j)if r['arm']=='U']
    a={r['key']:dict(r,arm=chosen)for r in u}
    b={r['key']:r for r in x if r['arm']==chosen}
    assert len(x)==2*len(a)==2*len(b)and a==b,j
assert json.loads((out/'chosen/differences.json').read_bytes())==[]
assert Counter(r['state']for r in get104('changed-uses'))=={'uses changed':79,'added':25}
assert len(get104('shared-state'))==24
assert set(x['method']for x in get104('chosen-routes')if 'changes in proposal'in x['review'])==set(x['owner']for x in get104('changed-uses'))
assert len(get104('chosen/dispatch-events'))==756 and len(get104('chosen/multi-events'))==19464
assert all(x['contacts']=='0'and x['closed']=='True'and x['errs']=='[]'for x in get104('chosen/dispatch'))
assert all(readj('richer')[a]['sha']==digest(variant(a))for a in readj('richer'))
assert grade('chosen/approval','U','want','sent')==(21,42,0)
assert grade('chosen/after-retry','U','want','sent')==(12,24,0)
assert grade('chosen/terms','U','want','sent')==(27,27,12)
assert grade('chosen/quote','U','expected','wire')==(42,12,0)
for k,valid in [('U',16),(chosen,20)]:
    assert grade('chosen/multi-visit',k,'expected','paid')==(valid,0,0)
    assert grade('chosen/multi-visit',k,'edit_expected','edited')==(44,0,8)
    for t,count in [('multi-visit',(1346,1297)),('dispatch',(916,846)),('integrated',(1036,1036))]:
        assert sum(len(json.loads(x['requests']))for x in get104('chosen/'+t)if x['arm']==k)==count[int(k==chosen)],(k,t)
for table,size in [('search',768),('kept',7192)]:
    baseline=get104('short-'+table)
    assert len(baseline)==size and baseline==get104('mro-'+table)
for arm,good,bad in [('U',32,48),(chosen,32,16),('open',48,24),('one_read',48,24)]:
    assert grade('mro-search',arm,'want','paid')==(good,bad,0)
    group=[x for x in get104('mro-search')if x['arm']==arm]
    assert len(group)==192 and all(x['closed']=='True'and x['errs']=='[]'and x['contacts']=='0'for x in group)
    if arm!='U':assert all(x['case']=='other_header'for x in group if x['want']=='False'and x['paid']=='True')
    seen=[x for x in get104('mro-kept')if x['policy']==arm and x['case']=='clean'and x['at']=='0'and x['world']=='lookup']
    assert seen and all((x['active']=='True')==(arm in ('open','one_read')or int(x['steps'])>=8)for x in seen)
files={str(p.relative_to(out)):digest(p.read_bytes())for p in sorted(out.rglob('*'))if p.is_file()and p!=out/'verified.json'}
report=dict(archive_commit=freeze_commit,build=version['build_commit'],source=verified['source'],artifact=version['artifact'],selected=chosen,selected_hash=digest(variant(chosen)),size=len(variant(chosen)),variants=registry,focused=len(get104('chosen/focused')),panels=len(jobs),recipe=digest((out.parent/'replay.md').read_bytes()),release='hold',files=files)
save(out/'verified.json',report)
print(chosen,report['size'],report['selected_hash'],len(files),len(registry))
```

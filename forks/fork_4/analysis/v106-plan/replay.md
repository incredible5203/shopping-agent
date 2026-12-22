# Replay the post-freeze study

Run from the private repository root at the plan commit, in an isolated checkout with separate scratch space. Use the same Python as the build. The common cell imports the v105 build recipe from the freeze and reads the archived bytes before creating any trial. Results go into `analysis/v106-plan/out` and transient runs below `/tmp/oro-f4-v1/v106-plan`. No submitted source is written or transmitted. The original run overlapped independent jobs. The serial order below avoids relying on that scheduling.

U is the v105 archive. V inside the pooled visit driver is its historical v102 fixture. V inside the isolated diagnostic controls denotes the current module in the fixture, as verified by the loader. Do not mix those baselines. All alternate sources are generated in memory or scratch and discarded after comparison. The input labels are development conventions. Read the review for each scope and exclusion. A controlled missing reply and an already finished store are intentional inputs.

```bash
python3 -IB - <<'RUN'
from pathlib import Path
import re,subprocess,sys
p=Path('forks/fork_4/analysis/v106-plan/replay.md')
s=p.read_text()
xs=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",s,re.S|re.M))
for key,program in xs.items():
    if key=='common':continue
    print(key,flush=True)
    subprocess.run([sys.executable,'-IB','-'],input=(xs['common']+'\n'+program).encode(),check=True)
RUN
```

The inventory is keyed by exact physical source. The build manifest is verified before joining function scopes and operations. Names, bodies, callers and receiving paths can be inspected separately. Every new arm must be compiled and reconciled again. All trials in this file are now development tests. The original comparison using six independent groups repeats the same 3,512 keys. Do not pool the repeated baselines.

The initial parallel diagnostic harness could not serialize a nested worker. It was rerun serially. The first challenge invocation in the third comparison failed to transfer its arm list into the fixture. The corrected challenge ran separately with the identical list, and its peers had all completed. The replay below passes that list explicitly. Scratch exceptions have no positive grade.

### common

```python
from pathlib import Path
import sys,os,ast,json,hashlib,io,csv,lzma,re,itertools,functools,collections,subprocess
from collections import Counter,defaultdict
F=Path('forks/fork_4');L=F/'analysis'
freeze_commit='46d167dddfadd21e7fa896411626c590dfe0f856'
def blob(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
def digest(b):return hashlib.sha256(b).hexdigest()
def cells(b):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",b.decode(),re.S|re.M))
d=L/'v105-build'
verified=json.loads(blob(freeze_commit,d/'out/verified.json'))
book=blob(freeze_commit,d/'replay.md')
assert digest(book)==verified['recipe']
build=cells(book)
exec(build['common'].replace("==candidate==(F/'agent.py').read_bytes()","==candidate"))
current=(F/'agent_v105.py').read_bytes()
assert current==candidate==blob(freeze_commit,F/'agent_v105.py')
version=json.loads(blob(freeze_commit,F/'agent_v105.json'))
assert version['artifact']==verified['identity']and version['version']==105
def records(k):
    key=k+'.csv'
    if key not in verified['files']:key+='.xz'
    b=(d/'out'/key).read_bytes()
    assert digest(b)==verified['files'][key]
    return rows(lzma.decompress(b)if key.endswith('.xz')else b)
out=L/'v106-plan/out'
work=Path('/tmp/oro-f4-v1/v106-plan')
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
jobs0=jobs.copy()
def variant(arm):
    s=current.decode()
    def change(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    if 'A'in arm:
        at='    if last:\n     tail=re.sub('
        change(at,r"""    if not last and len(self.items)==1:
     last=re.fullmatch(r"(?:please )?(?:buy|order|get) (?:one|an?|1) [\w /+×″()\[\]-]+(?:\.(?=\w)[\w /+×″()\[\]-]+)*[.!] (?:wait|i changed my mind|on second thought)[.!] (?:please )?([^.!?]+)[.!]?",command)
"""+at)
    if 'D'in arm:
        change(r'(?:separate )?([a-z][\w -]{0,60}) with ([\w -]{1,40}):',r'(?:separate )?([a-z][\w ()\[\]×+-]{0,60}(?:\.(?=\d)[\w -]{1,15})?) with ([\w -]{1,40}):')
    if 'F'in arm:
        at="      for r in (row,row.get('facts'),*"
        change(at,r"""      if (re.fullmatch(r'(?:please )?(?:buy|order|get) (?:one|an?|1) '+re.escape(name)+r' with '+re.escape(need)+r'[.!]?',self.request.strip(),re.I)
      and not any(type(t)is dict and type(t.get(key))is str and t[key].casefold()==v.strip().casefold() for t in (row,*(row[z]for z in ('facts','attributes','specifications','specs')if type(row.get(z))is dict and len(row[z])==1)))):return True
"""+at)
    if 'W'in arm:
        at="     if od and self.edit_pending:return self.blocked('cart outcome unresolved')"
        change(at,at+r"""
     if od and (u:=re.search(r'[.!]\s+pay only in ([a-z]{3})[.!]?$',self.request.strip(),re.I))and self.money and str(self.money).upper()!=u[1].upper():return self.blocked('currency changed')""")
    if 'R'in arm:
        at='    if payable is not None:\n     amounts=[ps.get(s,self.basket_price(s))for s in ln]'
        change(at,r"""    if wr and isinstance(d.get('products'),list):
     for t in d['products']:
      if (type(t)is dict and isinstance(s:=t.get('sku'),str)and s in ln and 'price'in t
      and not any(t.get(z)for z in ('replayed','stale','partial','component','variant','seller'))
      and type(t['price'])in(int,float)and t['price']!=ps.get(s,self.basket_price(s))):return
"""+at)
    if 'X'in arm:
        at="    row=self.rows.get(i,{})\n    if edit and any("
        change(at,"    if any(k.partition(':')[0]=='material'and k.partition(':')[2].strip()!=self.rows.get(i,{}).get('material')for _,k in self.needs_now()):return True\n"+at)
    if 'Y'in arm:
        at='    currency=u or self.money\n    charges=self.charges'
        change(at,at+"\n    if any(currency!=self.rows.get(i,{}).get('currency') for i in ln):return")
    if 'Z'in arm:
        at='    if last:\n     tail=re.sub('
        change(at,"    if 'do not purchase'in command or 'cancel this order'in command:self.cancelled=True\n"+at)
    return s.encode()
arms=['U','A','D','F','DF','W','R','WR','ADFWR','X','Y','Z']
v1=variant
def variant(arm):
    s=v1(arm.replace('Q','R')).decode()
    def change(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    if 'H'in arm:
        at="      for r in (row,row.get('facts'),*"
        change(at,r"""      if re.fullmatch(r'(?:please )?(?:buy|order|get) (?:one|an?|1) '+re.escape(name)+r' with '+re.escape(need)+r'[.!]?',self.request.strip(),re.I):
       if any(row.get(z)for z in ('replayed','stale','partial','packaging_only','component')):return True
       values={y.strip().casefold()for t in (row,row.get('attributes'),row.get('specifications'),row.get('facts'),row.get('specs'))if type(t)is dict and (t is row or not t.keys()&{'sku','scope','variant','seller','component','replayed','stale','partial','packaging_only'})for x,y in t.items()if _words(x)==key and type(y)is str}
       if values!={v.strip().casefold()}:return True
"""+at)
    if 'Q'in arm:
        change("and type(t['price'])in(int,float)and t['price']!=ps.get(s,self.basket_price(s))","and (type(t['price'])in(int,float)or type(t['price'])is str and re.fullmatch(r'\\d{1,9}(?:\\.\\d{1,2})?',t['price']))and float(t['price'])!=ps.get(s,self.basket_price(s))")
    if 'L'in arm:change('       if flags=={True}:','       if True in flags:')
    if 'M'in arm:change('if not edit and self.basket_price(i)is None and self.payable is None:', 'if not edit and self.basket_price(i)is None:')
    if 'T'in arm:
        at='    if payable is not None:\n     amounts=[ps.get(s,self.basket_price(s))for s in ln]'
        change(at,r"""    if wr and isinstance(d.get('products'),list)and any(type(t)is dict and type(i:=t.get('sku'))is str and i in ln and 'title'in t and self.rows.get(i,{}).get('title')!=t['title']for t in d['products']):return
"""+at)
    return s.encode()
refined=['U','H','DH','Q','L','M','T','ADHWQ','ADHWQLMT']

v2=variant
def variant(arm):
    s=v2(arm.replace('G','H').replace('P','Q')).decode()
    def change(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    if 'G'in arm:
        change("not t.keys()&{'sku','scope','variant','seller','component','replayed','stale','partial','packaging_only'}","not t.keys()&{'scope','component','replayed','stale','partial','packaging_only'} and all(k not in t or t[k]==row.get(k)and t[k]is not None for k in ('sku','offer_id','variant','seller','merchant','channel'))")
    if 'P'in arm:
        change("('replayed','stale','partial','component','variant','seller'))","('replayed','stale','partial','component'))and all(k not in t or t[k]==self.rows[s].get(k) and t[k]is not None for k in ('seller','merchant','offer_id','variant','channel'))")
    if 'C'in arm:
        change("'variant','offer_id','seller_id','color','material','size','finish')","'variant','offer_id','seller_id','color','material','size','finish','merchant','channel','attributes','specifications','stale','partial','replayed')")
    if 'B'in arm:
        at="     if strict and (set(must)-line.keys()"
        change(at,"""     typed=any(k in keys and keys[k].get('type')=='integer'for k in quantities&line.keys())
     if typed and not strict and spec.get('additionalProperties')is False:
      if line.keys()-keys.keys()or set(must)-line.keys():return
      for k in quantities&line.keys():
       if keys[k].get('type')=='integer'and type(line[k])is not int and not(type(line[k])is float and line[k].is_integer()):return
      if not isinstance(i:=line.get(self.id_key,line.get('sku',line.get('item_id'))),str)or i not in self.rows:return
"""+at)
    if 'K'in arm:
        change("       if flags=={True}:","       if self.rows.get(i,{}).get('checkout_allowed')is False or flags=={True}:")
    return s.encode()
final='ADGWPBC'
last=['U','G','DG','P','B','C','K','ADGWP',final,final+'K']
v3=variant
def variant(arm):
    s=v3(arm).decode()
    if 'N'in arm:
        at='    currency=u or self.money\n    charges=self.charges'
        assert s.count(at)==1
        s=s.replace(at,at+r"""
    if wr and currency and (unit:=re.search(r'[.!]\s+pay only in ([a-z]{3})[.!]?$',self.request.strip(),re.I))and str(currency).upper()!=unit[1].upper():return""")
    return s.encode()
chosen=final+'N'
v4=variant
def variant(arm):
    q=v4(arm)
    if 'I'in arm:
        at=b'k not in t or t[k]==row.get(k)and t[k]is not None'
        assert q.count(at)==1
        q=q.replace(at,b"k not in t or t[k]is not None and (t[k]==row.get(k)or k=='seller'and 'seller'not in row and type(t[k])is str and t[k]==row.get('seller_id'))")
    return q
proposed=chosen+'I'
v5=variant
def variant(arm):
    q=v5(arm)
    if 'E'in arm:
        at=b"[[x.strip()if k=='about_text'"
        assert q.count(at)==1
        q=q.replace(at,b"[[{b:y.strip().casefold()if b in ('material','color','finish')and type(y)is str else y for b,y in x.items()if b!='display_index'}if k in ('attributes','specifications')and type(x)is dict else x.strip()if k=='about_text'")
    if 'I'in arm and 'E'in arm:
        at=b"and type(t[k])is str and t[k]==row.get('seller_id')"
        assert q.count(at)==1
        q=q.replace(at,b"and type(t[k])is str and t[k].strip()and t[k]==row.get('seller_id')")
    return q
pick=proposed+'E'
cases106=cells((L/'v106-plan/replay.md').read_bytes())
```

### forward

```python
assert all(digest((d/'out'/k).read_bytes())==v for k,v in verified['files'].items())
s=previous['forward'].replace('==1444','==1447').replace('==1443','==1446').replace('==1425','==1428')
exec(s)
exec(study['boundary'],globals().copy())
```

### archive

```python
for c in ('historical','novel'):
 sys.argv[1:]=['archive']
 exec(build[c],globals().copy())
b=(work/'direct-archive/fresh.csv').read_bytes()
assert b==(d/'out/fresh.csv').read_bytes()
pack('fresh.csv',b)
for key in ('entry','procedure','novel','holdout'):
 assert get104('archive-'+key)==records('distribution-'+key)
print('frozen checks matched')
```

### lineage

```python
ref=records('flow')
activity={r['method']:r for r in records('exercised')}
origin={x['owner']:x for x in ref}
rows_a=records('access')
assert {x['field']for x in rows_a}<=set(x['field']for x in records('ownership'))
known={x['name']:x['first']for x in records('dispatch')}
pathsets={
'starting':['agent_main','Runtime.__init__','Runtime.read_tools','Loom.run','SearchOpening.first_moves'],
'demand':['Request.ask_brief','Request.reread_brief','Request.read_request','Request.read_items','Request.merge_twins','Request.needs_now','Request.bind_fits','Request.read_process','Request.read_budget','Request.read_limits'],
'evidence':['CatalogRows.absorb','CatalogRows.absorb.<locals>.walk','_fact_block','CatalogRows.key_table','CatalogNotes.observe','CatalogNotes.change_needs','Follow.record_words','Follow.unit_sizes','Chains.units_by_key','_amounts','_same_amount','_near_within','_spelled'],
'ranking':['SearchRank.judge_rows','SearchRank.row_needs','SearchRank.keep_verdicts','SearchRank.row_verdict','CatalogRows.text_fit'],
'questions':['Interview.interview','Interview.next_ask','Interview.plan_lanes','Interview.finish_ask','Interview.send','Interview.check_heard','HeRelRef.hear','HeDropMap.hear','HrTidy.hear','HwReach.settle','HrPairFollow.settle','Interview.choice_ready'],
'decisions':['Loom.turns','HxDeadPage.act','HwLedger.act','Runtime.act','_EnvLane.call','Runtime.note_seen','CartGate.approval_scope','CartGate.order_key','CartGate.stopped','CartLines.basket_ok','CartLines.invalid_line','CartLines.edit_plan','CartLines.basket_effect','CartLines.confirmed_view','CartLines.disputed'],
'ending':['Loom.end_episode','Ending.finish','Ending.bare_finish','Runtime.record']}
ds=[]
for category,group in pathsets.items():
 for owner in group:
    assert owner in origin,owner
    row=origin[owner]
    for v in rows_a:
        if v['owner']!=owner:continue
        ds.append(dict(phase=category,dispatch=known.get(owner.split('.')[-1],''),confirmed=activity[owner]['confirmed'],**v))
write_table('core-access',ds)
a=records('bindings')
ledger={v['owner']:dict(function=v['owner'],start=v['first'],last=v['last'],area=v['group'],seen=activity.get(v['owner'],{}).get('confirmed',''),route=v['source_route'],wire=v['to_wire'],readers=v['callers'],calls=v['calls'],fields=v['reads'],writes=v['writes'],total=0,local=0,closure=0,del_op=0,origin=0,computed=0)for v in ref}
for r in a:
    ent=ledger[r['owner']]
    ent['total']+=1
    ent['local']+=int('local'in r['storage'])
    ent['closure']+=int(r['storage']=='closure')
    ent['del_op']+=int(bool(r['deleted']))
    ent['origin']+=int(bool(r['origin_sites']))
for k in get104('keys'):
    if k['literal']=='0':
        ledger[k['owner']]['computed']+=1
assert sum(r['total']for r in ledger.values())==32534
write_table('coverage',list(ledger.values()))
print('joined',len(ds),len(ledger),Counter(r['storage']for r in a),flush=True)
```

### diagnostics

```python
for stage in ('request','edit','money','answers','revision'):
    exec(previous[stage],globals().copy())
for stage in ('demand','settle','receive'):
    exec(study[stage],globals().copy())
```

### summary

```python
def counts(v,k):return dict(Counter(r[k]for r in v))
n={}
for k in ('facts','aliases','units','freshness','questions','authorization','actions','receipts','ingress','retry'):
 x=records(k); n[k]=dict(size=len(x))
 if k=='facts':n[k].update(full=counts(x,'full'),exposed=counts(x,'exposed'),proved=counts(x,'proved'),invisible=counts([r for r in x if r['proved']=='True'and r['exposed']!='True'],'shape'))
 if k=='aliases':
    for col in ['legacy','restricted']:n[k][col]=dict(Counter((r['semantic']+'/'+r[col])for r in x))
 if k=='units':
    for col in ['baseline','trial']:n[k][col]=dict(Counter((r['expected']+'/'+r[col])for r in x))
 if k=='freshness':n[k].update(different=counts([r for r in x if int(r['mismatches'])],'event'),flags=sum(int(r['mismatches'])for r in x))
 if k=='questions':n[k].update(answers=counts(x,'answer'),retry=counts(x,'retry'))
for k in ('drafts','obligations','money','answers','revision','scope','settlement','cart'):
 x=get104(k)
 for arm in dict.fromkeys(r.get('arm','')for r in x):
    g=[r for r in x if r.get('arm','')==arm]
    t=n[k+' '+arm if arm else k]=dict(size=len(g))
    if k=='drafts':
        fields=('owners','need','budget','approval')
        t.update({f:counts([r for r in g if r[f]=='False'],'mode')for f in fields})
        t['all']=sum(all(r[j]=='True'for j in fields)for r in g)
    if k=='obligations':t.update(missing=counts([r for r in g if r['same']=='False'],'example'),sent=counts([r for r in g if r['sent']==r['must']=='True'],'example'))
    if k=='money':
        for j in ('current','checked'):t[j]=dict(Counter((r['case']+'/'+r['expected'])for r in g if r[j]!=r['expected']))
    if k=='answers':t.update(accepted=counts([r for r in g if r['told']!='[]'],'event'),next=counts([r for r in g if 'finish'in r['next']],'event'),messages=counts(g,'msg'))
    if k=='revision':t.update({j:sum(r[j]=='True'for r in g)for j in ('stale_read','fit_diff','bad_first')},retained=sum(r['verdict']!='null'for r in g))
    if k=='scope':t.update(lost=counts([r for r in g if r['expected']=='True'and r['sent']=='False'],'event'),wrong=counts([r for r in g if r['expected']=='False'and r['sent']=='True'],'event'),unknown=counts([r for r in g if r['expected']==''],'event'))
    if k=='settlement':
        t.update({j:counts([r for r in g if r['next']==j and r['sent']=='True'],'mode') for j in ('pay','again')})
    if k=='cart':t.update(sends=counts([r for r in g if r['sent']=='True'],'case'))
save(out/'diagnosis.json',n)
for k in ('facts','aliases','units','freshness','questions','obligations','scope V','settlement'):print(k,text(n[k]))
```

### panels

```python
group106=['U','A','D','F','DF','W','R','WR','ADFWR']
s=study['postpanels']
s=s[:s.index('    group=[')]+'    group=group106\n'+s[s.index('    assert all(len(variant'):]
exec(s.replace('ProcessPoolExecutor(6)','ProcessPoolExecutor(7)'))
```

### focus

```python
from concurrent.futures import ProcessPoolExecutor
def one(k):
    pairs={'front':['U','A','D','F','DF','W','R','WR','ADFWR','X','Z'],'transfer':['U','A','D','F','DF','ADFWR','X','Z'],'realreceipt':['U','W','R','WR','ADFWR','Y'],'newrisk':['U','W','R','WR','ADFWR','Y']}
    targeted(k,pairs.get(k,['U','ADFWR']))
with ProcessPoolExecutor(5)as pool:list(pool.map(one,'front transfer newrisk realreceipt effect contracts repair budgets follow'.split()))
```

### independent

```python
a=bench('transfer-new')
a['raw']=variant
a['choices']=['U','A','D','F','DF','W','R','WR','ADFWR','X','Y','Z']
exec(r"""
from types import SimpleNamespace
outcomes=[]
for arm in choices:
 m=agent(arm);m._PACE.wait=lambda:None;m._EnvLane.keep_gap=lambda self:None
 for subject in ('lens 2.8','knife [S]','valve (L)','sock 4×6'):
    simple='Buy one '+subject+'. '
    base='Buy one '+subject+' with material: steel.'
    for event,extra,pay,edit in [('direct','Wait! Please do not purchase it.',0,0),('cancel','I changed my mind. Cancel my order!',0,0),('approve','On second thought. Wait for my confirmation before paying.',0,1),('paint','Print "Wait. Do not purchase it." on the case.',1,1),('other','Wait. Do not cancel my order.',1,1),('affirm','Wait. Please buy it.',1,1),('condition','Wait. Cancel this order if taxes change.',None,None),('later','Wait. Do not purchase it. Actually buy it.',None,None),('label','The engraving is "Cancel this order".',1,1),('negative','I changed my mind. Do not pay.',0,1)]:
        for action,want in [('edit',edit),('pay',pay)]:
            h=shopper(arm,simple+extra,subject.split()[0])
            h.rows['pin-1']['title']=subject
            result=sale(loaded(h))if action=='pay'else sale(h,'set_line',dict(sku='pin-1',qty=1))
            outcomes.append(dict(arm=arm,group='instruction',event=event,operation=action,query=h.request,expected=want,original=subject,detail=encode103([h.cancelled,getattr(h,'cart_only',None)]),**result))
    for event,want,data in [('lost',0,{'material':'plastic'}),('absent',0,{}),('positive',1,{'material':'steel'}),('mixed_case',1,{'Material':'Steel'}),('spaced',1,{'material':' Steel '}),('flat',1,{'material':'steel','size':'large'}),('compound',1,{'attributes':{'material':'steel','finish':'matte'}}),('nested',1,{'specs':{'material':'steel'}}),('stale',0,{'replayed':True,'material':'steel'}),('package',0,{'attributes':{'scope':'package','material':'steel'}}),('different',0,{'specifications':{'sku':'other','material':'steel'}}),('unrelated',1,{'material':'steel','attributes':{'component':'sheath','material':'plastic'}}),('preference',1,{'material':'plastic'}),('changed',1,{'material':'aluminum'}),('abbreviated',0,{'material':'brass'})]:
        q=base if event!='preference'else simple+'I prefer material: steel.'
        for action in ('edit','pay'):
            h=shopper(arm,q,subject if event!='abbreviated'else subject.split()[0])
            row=h.rows['pin-1']
            row.update(data)
            row['title']=subject
            if event=='changed':
                h.items[0].dropped.append('material: steel')
                h.items[0].told.append('material: aluminum')
            result=sale(loaded(h))if action=='pay'else sale(h,'set_line',dict(sku='pin-1',qty=1))
            outcomes.append(dict(arm=arm,group='fact',event=event,operation=action,query=q,expected=want,original=encode103(data),detail=encode103(h.needs_now()),**result))
    for event,want in [('clean',1),('price',0),('same',1),('new_total',1),('other_sku',1),('alternate',1),('old_recommendation',1),('explicit',0),('allowed',1),('quote',1),('lower',1),('forbidden_other',0),('inline',0),('nested',0),('string',0),('coupon',1),('ambiguous',None)]:
        q=simple+('Payment is allowed in USD.'if event=='allowed'else 'Print "Pay only in GBP." on the box.'if event=='quote'else 'Pay only in GBP.')
        h=shopper(arm,q,subject);h.issue=lambda *a,**kw:None
        line=dict(sku='pin-1',qty=1)
        rc=dict(ok=True,cart=[dict(line)],total=19,currency='GBP')
        if event in ('price','same','new_total','other_sku','alternate','old_recommendation','nested','string','coupon','ambiguous'):
            rc['products']=[dict(sku='pin-1',price=26)]
            t=rc['products'][0]
            if event=='same':t.update(price=19)
            if event=='new_total':rc['total']=26;rc['cart'][0]['price']=26
            if event=='other_sku':t.update(sku='pin-2')
            if event=='alternate':t.update(variant='B')
            if event=='old_recommendation':t.update(replayed=True)
            if event=='nested':rc={'ok':True,'observation':rc}
            if event=='string':t.update(price='26.00')
            if event=='coupon':rc.update(discount=7);rc['cart'][0]['price']=26
            if event=='ambiguous':t.update(seller='third')
        if event in ('explicit','allowed','quote'):rc.update(currency='USD')
        if event=='lower':rc.update(currency='gbp')
        if event=='forbidden_other':rc['cart'][0].update(currency='USD')
        if event=='inline':rc['cart'][0].update(price=26)
        def record(url,payload):return SimpleNamespace(data=dict(step=payload['step'],observation=copy.deepcopy(rc),replayed=False,finished=False))
        m._env=SimpleNamespace(post_verbose=record)
        h.act('set_line',dict(line))
        details=encode103([h.money,h.payable,h.edit_pending,h.cart_lines,h.unclear,h.basket_price('pin-1')])
        result=sale(h)
        outcomes.append(dict(arm=arm,group='quote',event=event,operation='pay',query=q,expected=want,original=encode103(rc),detail=details,**result))
""",a)
write_table('independent',a['outcomes'])
for arm in a['choices']:
 print(arm,Counter((r['event'],r['expected'])for r in a['outcomes']if r['arm']==arm and r['expected']is not None and r['expected']!=r['sent']),flush=True)
```

### refined

```python
from concurrent.futures import ProcessPoolExecutor
out=out/'refined'
out.mkdir(exist_ok=True)
work=work/'refined'
def check_arm(k):
    if k=='independent':
        exec(cases106['independent'].replace("a['choices']=['U','A','D','F','DF','W','R','WR','ADFWR','X','Y','Z']","a['choices']=refined"),globals().copy());return
    tested=refined if k in ('front','transfer','realreceipt','newrisk')else ['U','ADHWQ','ADHWQLMT']
    targeted(k,tested)
with ProcessPoolExecutor(5)as pool:list(pool.map(check_arm,'front transfer independent newrisk realreceipt effect contracts repair budgets follow'.split()))
```

### second

```python
group106=['U','H','Q','ADHWQ','ADHWQLMT']
s=study['postpanels']
s=s[:s.index('    group=[')]+'    group=group106\n'+s[s.index('    assert all(len(variant'):]
exec(s.replace("experiment('panels/","experiment('additional/").replace("write_table('panel-","write_table('second-panel-").replace("pack('diff-","pack('second-diff-"))
```

### challenge

```python
a=bench('ownership-check')
a['raw']=variant
exec(r"""
from types import SimpleNamespace
audit=[]
for arm in ('U','DH','W','Q','L','M','T','ADHWQ','ADHWQLMT'):
    m=agent(arm);m._PACE.wait=lambda:None;m._EnvLane.keep_gap=lambda self:None
    for subject in ('filter 3.8','chair [XL]','bag (large)'):
        for event in ('same','offer','supplier','channel','attributes','warehouse','merchant','option','sku','approval','cost','tax','unrelated','case','stock','stale','legal','gift','variant'):
            q='Buy one '+subject+'. Wait for my confirmation before paying.'
            h=loaded(shopper(arm,q,subject))
            row=h.rows['pin-1']
            row.update(merchant='M1',channel='shop',variant='XL',offer_id='A1',attributes={'material':'brass'},supplier='P1',warehouse='east',seller_id='S1')
            h.consent=h.order_key()
            h.approved_scope=h.approval_scope('May I place this exact order?')
            before=encode103(h.approved_scope)
            patch={'same':{},'case':{'title':subject.upper()},'gift':{'gift_wrap':False},'unrelated':{'views':6},'offer':{'offer_id':'B2'},'supplier':{'supplier':'P2'},'warehouse':{'warehouse':'west'},'channel':{'channel':'auction'},'attributes':{'attributes':{'material':'plastic'}},'merchant':{'merchant':'M2'},'option':{'size':'small'},'sku':{'sku':'pin-XX'},'approval':{'seller_id':'S2'},'cost':{'price':21},'stock':{'stock':0},'stale':{'stale':True},'legal':{'checkout_allowed':False,'orderable':True},'tax':{},'variant':{'variant':'S'}}[event]
            if event=='tax':h.charges+=1
            row.update(patch)
            after=encode103(h.approval_scope(h.approved_scope[0]))
            ok=None if event in ('case','warehouse','supplier','gift')else event in ('same','unrelated')
            result=sale(h)
            audit.append(dict(arm=arm,group='approval',event=event,subject=subject,expected=ok,original=before,after=after,observed=encode103(patch),**result))
        for event in ('standard','qty_bool','qty_fraction','qty_extra','qty_float','qty_union','alt_sku','quantity_omitted','qty_untyped','bad_upper','qty_string'):
            h=shopper(arm,'Buy one '+subject+'.',subject)
            schema={'type':'object','properties':{'sku':{'type':'string'},'qty':{'type':'integer','minimum':0,'maximum':1}},'required':['sku'],'additionalProperties':False}
            arg=dict(sku='pin-1',qty=1)
            if event=='qty_bool':arg['qty']=True
            if event=='qty_fraction':arg['qty']=0.5
            if event=='qty_extra':arg['junk']=3
            if event=='qty_float':arg['qty']=1.0
            if event=='qty_union':schema['properties']['qty']['type']=['integer','string'];arg['qty']='1'
            if event=='alt_sku':arg['sku']='other-1'
            if event=='quantity_omitted':del arg['qty']
            if event=='qty_untyped':schema['properties']['qty']={};arg['qty']='one'
            if event=='bad_upper':arg['qty']=2
            if event=='qty_string':arg['qty']='1'
            h.schemas['set_line']=schema
            ok=None if event in ('quantity_omitted','qty_untyped','qty_float')else event in ('standard','qty_union')
            r=h.edit_plan('set_line',arg)
            result=sale(h,'set_line',arg)
            audit.append(dict(arm=arm,group='optional',event=event,subject=subject,expected=ok,original=encode103(schema),after=encode103(r),observed=encode103(arg),**result))
        for event in ('normal','friendly','same_seller','alternate_offer','quoted_total','same_metadata','replayed_title','other_merchant','pickup','nested','seller_fields','alias','maker','wrong_scope','inverted'):
            q='Buy one '+subject+' with material: brass.'
            h=shopper(arm,q,subject,spec=['material: brass']);h.issue=lambda *a,**kw:None
            row=h.rows['pin-1']
            row.update(material='brass',merchant='merchant1',seller_id='shop',offer_id='A')
            rc=dict(ok=True,cart=[dict(sku='pin-1',qty=1)],currency='GBP',total=19)
            if event=='friendly':rc.update(products=[dict(sku='pin-1',title='New '+subject,price=19)])
            if event=='replayed_title':rc.update(products=[dict(sku='pin-1',title='old '+subject,replayed=True)])
            if event=='alternate_offer':rc.update(products=[dict(sku='pin-1',offer_id='B',price=26)])
            if event=='other_merchant':rc.update(products=[dict(sku='pin-1',merchant='other',price=26)])
            if event=='same_seller':rc.update(products=[dict(sku='pin-1',seller='shop',price=26)])
            if event=='quoted_total':
                row.pop('price')
                h.request='Buy one '+subject+' for the fixed total of GBP 19.'
            if event=='pickup':row.update(available=False,orderable=True);h.request='Order one '+subject+' for delivery. Pickup is unavailable.'
            if event in ('same_metadata','nested','alias','maker','seller_fields','wrong_scope'):
                del row['material']
                key='specifications'if event=='nested'else 'attributes'
                row[key]={'same_metadata':dict(sku='pin-1',material='brass'),'nested':dict(material='brass',size='large'),'alias':{'Material':'Brass'},'seller_fields':dict(seller='shop',material='brass'),'maker':dict(scope='manufacturer',material='brass'),'wrong_scope':dict(sku='other',material='brass')}[event]
            if event=='inverted':row.update(checkout_allowed=False,purchasable=True)
            start=encode103(row)
            def record(url,payload):return SimpleNamespace(data=dict(step=payload['step'],observation=copy.deepcopy(rc),replayed=False,finished=False))
            m._env=SimpleNamespace(post_verbose=record)
            h.act('set_line',dict(sku='pin-1',qty=1))
            end=encode103([h.edit_pending,h.cart_lines,h.payable,h.unclear])
            result=sale(h)
            ok=None if event in ('quoted_total','pickup','same_seller')else event not in ('inverted','wrong_scope','maker')
            audit.append(dict(arm=arm,group='metadata',event=event,subject=subject,expected=ok,original=start,after=end,observed=encode103(rc),**result))
""",a)
write_table('challenge',a['audit'])
for arm in dict.fromkeys(r['arm']for r in a['audit']):
 print(arm,Counter((r['event'],r['expected'])for r in a['audit']if r['arm']==arm and r['expected']is not None and r['sent']!=r['expected']))
```

### third

```python
group106=['U','G','P','B','C','K','ADGWP','ADGWPBC','ADGWPBCK']
s=study['postpanels']
s=s[:s.index('    group=[')]+'    group=group106\n'+s[s.index('    assert all(len(variant'):]
exec(s.replace("experiment('panels/","experiment('third/").replace("write_table('panel-","write_table('third-panel-").replace("pack('diff-","pack('third-diff-").replace('ProcessPoolExecutor(6)','ProcessPoolExecutor(9)'))
```

### combined

```python
from concurrent.futures import ProcessPoolExecutor
out=out/'final'
out.mkdir(exist_ok=True)
work=work/'final'
def final_arm(k):
    if k=='independent':
        exec(cases106['independent'].replace("a['choices']=['U','A','D','F','DF','W','R','WR','ADFWR','X','Y','Z']","a['choices']=last"),globals().copy());return
    if k=='challenge':
        exec(cases106['challenge'].replace("('U','DH','W','Q','L','M','T','ADHWQ','ADHWQLMT')",repr(tuple(last))),globals().copy());return
    tested=last if k in ('front','transfer')else ['U','P','ADGWP',final,final+'K']if k in ('realreceipt','newrisk')else ['U','B','C',final,final+'K']
    targeted(k,tested)
with ProcessPoolExecutor(6)as pool:list(pool.map(final_arm,'front transfer independent newrisk realreceipt challenge effect contracts repair budgets follow'.split()))
```

### mapping

```python
arms=list(dict.fromkeys(arms+refined+last))
s=previous['definitions'].split('    return s.encode()\n')[-1]
s=s.replace("('U','D','S','DS','DST','DSTX')",'arms').replace('src=patch(arm)','src=variant(arm)').replace("'CatalogRows.absorb.<locals>.walk'","'CartLines.invalid_line','CartLines.basket_effect','CartLines.edit_plan','CartGate.approval_scope'")
s=s.replace('for arm in arms:',"baseline={k:ast.dump(v)for k,v in f.items()}\nfor arm in arms:").replace("ast.dump(node)!=ast.dump(f[k])","ast.dump(node)!=baseline[k]")
exec(s)
assert len(modes)==len(arms)*1446
rollup=[]
for label in arms:
    q=variant(label)
    mods=sorted(r['name']for r in modes if r['arm']==label and r['changed'])
    assert len(q)<900000
    rollup.append(dict(arm=label,bytes=len(q),sha256=digest(q),changed='|'.join(mods),bindings=sum(r['arm']==label for r in values),sites=sum(r['arm']==label for r in sites)))
write_table('versions',rollup)
print(len(modes),len(sites),len(values),flush=True)
```

### scans

```python
arms=['U','A','D','G','W','P','B','C','K','ADGWP','ADGWPBC','ADGWPBCK']
s=study['finalscan']
exec(s[s.index('import tempfile'):s.index("s=previous['definitions']")])
```

### fourth

```python
group106=['U','WN',chosen]
s=study['postpanels']
s=s[:s.index('    group=[')]+'    group=group106\n'+s[s.index('    assert all(len(variant'):]
exec(s.replace("experiment('panels/","experiment('fourth/").replace("write_table('panel-","write_table('fourth-panel-").replace("pack('diff-","pack('fourth-diff-").replace('ProcessPoolExecutor(6)','ProcessPoolExecutor(7)'))
```

### resource

```python
from concurrent.futures import ProcessPoolExecutor
last=['U','WN',chosen]
out=out/'resource'
out.mkdir(exist_ok=True)
work=work/'resource'
def final_arm(k):
    if k=='independent':
        exec(cases106['independent'].replace("a['choices']=['U','A','D','F','DF','W','R','WR','ADFWR','X','Y','Z']","a['choices']=last"),globals().copy());return
    if k=='challenge':
        exec(cases106['challenge'].replace("('U','DH','W','Q','L','M','T','ADHWQ','ADHWQLMT')",repr(tuple(last))),globals().copy());return
    tested=last
    targeted(k,tested)
with ProcessPoolExecutor(4)as pool:list(pool.map(final_arm,'front transfer independent newrisk realreceipt challenge effect contracts repair budgets follow'.split()))
```

### resourcescans

```python
arms=['WN',chosen]
s=study['finalscan']
exec(s[s.index('import tempfile'):s.index("s=previous['definitions']")].replace('final-scans','resource-scans'))
```

### resourcemap

```python
arms=['WN',chosen]
s=previous['definitions'].split('    return s.encode()\n')[-1]
s=s.replace("('U','D','S','DS','DST','DSTX')",'arms').replace('src=patch(arm)','src=variant(arm)').replace("'CatalogRows.absorb.<locals>.walk'","'CartLines.invalid_line','CartLines.basket_effect','CartLines.edit_plan','CartGate.approval_scope'")
s=s.replace('for arm in arms:',"baseline={k:ast.dump(v)for k,v in f.items()}\nfor arm in arms:").replace("ast.dump(node)!=ast.dump(f[k])","ast.dump(node)!=baseline[k]")
exec(s.replace("write_table('","write_table('resource-"))
assert len(modes)==len(arms)*1446
rollup=[]
for label in arms:
    q=variant(label)
    mods=sorted(r['name']for r in modes if r['arm']==label and r['changed'])
    assert len(q)<900000
    rollup.append(dict(arm=label,bytes=len(q),sha256=digest(q),changed='|'.join(mods),bindings=sum(r['arm']==label for r in values),sites=sum(r['arm']==label for r in sites)))
write_table('resource-versions',rollup)
print(len(modes),len(sites),len(values),flush=True)
```

### fifth

```python
group106=['U','DGI',proposed]
s=study['postpanels']
s=s[:s.index('    group=[')]+'    group=group106\n'+s[s.index('    assert all(len(variant'):]
exec(s.replace("experiment('panels/","experiment('fifth/").replace("write_table('panel-","write_table('fifth-panel-").replace("pack('diff-","pack('fifth-diff-").replace('ProcessPoolExecutor(6)','ProcessPoolExecutor(7)'))
```

### owner

```python
from concurrent.futures import ProcessPoolExecutor
last=['U','DGI',proposed]
out=out/'owner'
out.mkdir(exist_ok=True)
work=work/'owner'
def final_arm(k):
    if k=='independent':
        exec(cases106['independent'].replace("a['choices']=['U','A','D','F','DF','W','R','WR','ADFWR','X','Y','Z']","a['choices']=last"),globals().copy());return
    if k=='challenge':
        exec(cases106['challenge'].replace("('U','DH','W','Q','L','M','T','ADHWQ','ADHWQLMT')",repr(tuple(last))),globals().copy());return
    tested=last
    targeted(k,tested)
with ProcessPoolExecutor(4)as pool:list(pool.map(final_arm,'front transfer independent newrisk realreceipt challenge effect contracts repair budgets follow'.split()))
```

### ownerscans

```python
arms=['DGI',proposed]
s=study['finalscan']
exec(s[s.index('import tempfile'):s.index("s=previous['definitions']")].replace('final-scans','owner-scans'))
```

### ownermap

```python
arms=['DGI',proposed]
s=previous['definitions'].split('    return s.encode()\n')[-1]
s=s.replace("('U','D','S','DS','DST','DSTX')",'arms').replace('src=patch(arm)','src=variant(arm)').replace("'CatalogRows.absorb.<locals>.walk'","'CartLines.invalid_line','CartLines.basket_effect','CartLines.edit_plan','CartGate.approval_scope'")
s=s.replace('for arm in arms:',"baseline={k:ast.dump(v)for k,v in f.items()}\nfor arm in arms:").replace("ast.dump(node)!=ast.dump(f[k])","ast.dump(node)!=baseline[k]")
exec(s.replace("write_table('","write_table('owner-"))
assert len(modes)==len(arms)*1446
rollup=[]
for label in arms:
    q=variant(label)
    mods=sorted(r['name']for r in modes if r['arm']==label and r['changed'])
    assert len(q)<900000
    rollup.append(dict(arm=label,bytes=len(q),sha256=digest(q),changed='|'.join(mods),bindings=sum(r['arm']==label for r in values),sites=sum(r['arm']==label for r in sites)))
write_table('owner-versions',rollup)
print(len(modes),len(sites),len(values),flush=True)
```

### sixth

```python
group106=['U','CE',pick]
s=study['postpanels']
s=s[:s.index('    group=[')]+'    group=group106\n'+s[s.index('    assert all(len(variant'):]
exec(s.replace("experiment('panels/","experiment('sixth/").replace("write_table('panel-","write_table('sixth-panel-").replace("pack('diff-","pack('sixth-diff-").replace('ProcessPoolExecutor(6)','ProcessPoolExecutor(7)'))
```

### decision

```python
from concurrent.futures import ProcessPoolExecutor
last=['U','CE',pick]
out=out/'decision'
out.mkdir(exist_ok=True)
work=work/'decision'
def final_arm(k):
    if k=='independent':
        exec(cases106['independent'].replace("a['choices']=['U','A','D','F','DF','W','R','WR','ADFWR','X','Y','Z']","a['choices']=last"),globals().copy());return
    if k=='challenge':
        exec(cases106['challenge'].replace("('U','DH','W','Q','L','M','T','ADHWQ','ADHWQLMT')",repr(tuple(last))),globals().copy());return
    tested=last
    targeted(k,tested)
with ProcessPoolExecutor(4)as pool:list(pool.map(final_arm,'front transfer independent newrisk realreceipt challenge effect contracts repair budgets follow'.split()))
```

### decisionscans

```python
arms=['CE',pick]
s=study['finalscan']
exec(s[s.index('import tempfile'):s.index("s=previous['definitions']")].replace('final-scans','decision-scans'))
```

### decisionmap

```python
arms=['CE',pick]
s=previous['definitions'].split('    return s.encode()\n')[-1]
s=s.replace("('U','D','S','DS','DST','DSTX')",'arms').replace('src=patch(arm)','src=variant(arm)').replace("'CatalogRows.absorb.<locals>.walk'","'CartLines.invalid_line','CartLines.basket_effect','CartLines.edit_plan','CartGate.approval_scope'")
s=s.replace('for arm in arms:',"baseline={k:ast.dump(v)for k,v in f.items()}\nfor arm in arms:").replace("ast.dump(node)!=ast.dump(f[k])","ast.dump(node)!=baseline[k]")
exec(s.replace("write_table('","write_table('decision-"))
assert len(modes)==len(arms)*1446
rollup=[]
for label in arms:
    q=variant(label)
    mods=sorted(r['name']for r in modes if r['arm']==label and r['changed'])
    assert len(q)<900000
    rollup.append(dict(arm=label,bytes=len(q),sha256=digest(q),changed='|'.join(mods),bindings=sum(r['arm']==label for r in values),sites=sum(r['arm']==label for r in sites)))
write_table('decision-versions',rollup)
print(len(modes),len(sites),len(values),flush=True)
```

### holdout

```python
a=bench('new-shops')
a.update(raw=variant,run=['U','C','DG','DGI',chosen,proposed,'CE',pick])
exec(r"""
tests=[]
for arm in run:
 for subject in ('loom [S]','lever 0.6','shoe (M)'):
    for event in ('same_id','conflict_id','both_conflict','blank','no_id','typed_id','same_name','different_name','new_seller','same_channel','desc','stale','variant','package','alternative','wrong_product','set'):
        q='Buy one '+subject+' with material: cotton.'
        for verb in ('payment','cart'):
            h=shopper(arm,q,subject)
            row=h.rows['pin-1']
            row.update(seller_id='M',channel='auto',variant='A')
            src=dict(material='cotton',seller='M')
            if event=='conflict_id':src.update(seller='Y')
            if event=='both_conflict':row.update(seller='X')
            if event=='blank':src.update(seller='');row.update(seller_id='')
            if event=='no_id':row.pop('seller_id')
            if event=='typed_id':row.update(seller_id=4);src.update(seller=4)
            if event=='same_name':row.update(seller='M')
            if event=='different_name':row.update(seller='Q',seller_id='Q')
            if event=='new_seller':row['seller_id']='Z'
            if event=='same_channel':src.update(channel='auto')
            if event=='desc':src.update(finish='plain',weight='20 g')
            if event=='stale':src.update(stale=True)
            if event=='variant':src.update(variant='B')
            if event=='package':src.update(scope='packaging')
            if event=='alternative':src.update(channel='manual')
            if event=='wrong_product':src.update(sku='other')
            if event=='set':row.update(material='cotton');src.update(seller='other',material='plastic')
            row['attributes']=src
            want=None if event in ('typed_id','no_id','blank')else event in ('same_id','same_name','same_channel','desc','set')
            call=sale(loaded(h))if verb=='payment'else sale(h,'set_line',dict(sku='pin-1',qty=1))
            tests.append(dict(arm=arm,group='binding',scope=event,action=verb,request=q,want=want,context=encode103(row),**call))
    for event in ('none','stock','cost','whitespace','channel','seller','new_key','component','unknown','replay','repr','condition','stale','material','spec','note','package'):
        q='Buy one '+subject+'. Wait for my confirmation before paying.'
        h=loaded(shopper(arm,q,subject))
        r=h.rows['pin-1']
        r.update(attributes=dict(material='brass'),specifications=dict(finish='matte'),merchant='M',channel='A')
        h.consent=h.order_key()
        h.approved_scope=h.approval_scope('Do you approve the order?')
        if event=='stock':r.update(stock=0)
        if event=='cost':r.update(price=28)
        if event=='whitespace':r['attributes']['material']=' brass '
        if event=='channel':r['channel']='B'
        if event=='seller':r['merchant']='N'
        if event=='new_key':r['attributes']['display_index']=7
        if event=='component':r['attributes']['material']='cotton'
        if event=='unknown':r['attributes']['tag']='A-2'
        if event=='replay':r['replayed']=True
        if event=='repr':r['attributes']['material']='BRASS'
        if event=='condition':r['checkout_allowed']=False
        if event=='stale':r['stale']=True
        if event=='material':r['material']='paper'
        if event=='spec':r['specifications']['finish']='gloss'
        if event=='note':r['page']=8
        if event=='package':r['packaging']={'finish':'matte'}
        want=event in ('none','note','package','whitespace','repr','new_key')
        if event=='unknown':want=None
        result=sale(h)
        tests.append(dict(arm=arm,group='approval',scope=event,action='payment',request=q,want=want,context=encode103(r),**result))
""",a)
write_table('holdout',a['tests'])
for arm in a['run']:
 print(arm,Counter((r['group'],r['scope'],r['want'])for r in a['tests']if r['arm']==arm and r['want']is not None and r['sent']!=r['want']),flush=True)
```

### controls

```python
from concurrent.futures import ProcessPoolExecutor
q=variant(pick)
assert len(q)<900000
(work/(pick+'.py')).write_bytes(q)
def test_control(job):
    sys.argv[1:]=[job]
    cases('trial',pick,job)
with ProcessPoolExecutor(4)as pool:list(pool.map(test_control,probes))
diff=[]
for path in sorted((work/'trial'/pick).glob('*/*.csv')):
    label=path.stem
    old_rows=records(label)
    new_rows=rows(path.read_bytes())
    if label in ('sequence','observed'):
        pack('control-'+path.name,path.read_bytes())
        continue
    assert len(old_rows)==len(new_rows)
    for i,(a,b)in enumerate(zip(old_rows,new_rows)):
        if a==b:continue
        fields=sorted(k for k in a.keys()|b.keys()if a.get(k)!=b.get(k))
        diff.append(dict(suite=label,row=i,changed=fields,old=a,new=b))
    print(label,len(old_rows),Counter(k for t in diff if t['suite']==label for k in t['changed']),flush=True)
pack('control-changes.json',(text(diff)+'\n').encode())
save(out/'control-index.json',{p.stem:dict(count=len(rows(p.read_bytes())),digest=digest(p.read_bytes()))for p in sorted((work/'trial'/pick).glob('*/*.csv'))})
```

### focusmetrics

```python
def get_trial(path,k):
    src=out/path/(k+'.csv')
    return rows(src.read_bytes()if src.exists()else lzma.decompress(src.with_suffix('.csv.xz').read_bytes()))
effects=[];changed=[]
for path in ('','refined','final','resource','owner','decision'):
 for k in ('journeys','edits','schema','transfer','physical-receipts','late','limits','repair','follow','independent','challenge'):
    if k=='challenge'and path=='refined':continue
    group=get_trial(path,k)
    if k in ('independent','challenge'):
        slots=sorted({r['group']for r in group})
    else:slots=['']
    for slot in slots:
     def which(arm):return [r for r in group if r['arm']==arm and (not slot or r['group']==slot)]
     before=which('U')
     if not slot:
        prior=[r for r in records('projections'if k=='edits'else k)if r['arm']=='BKRJ']
        assert len(prior)==len(before)>0,(path,k)
        for t,b in zip(prior,before):
            assert all(t[x]==b[x]for x in t if x not in ('arm','events')),(path,k,t,b)
     for arm in dict.fromkeys(r['arm']for r in group):
        rr=which(arm)
        assert len(rr)==len(before)>0
        for b,r in zip(before,rr):
            for f in ('case','event','input','subject','product','style','steps','query','expected','edit_expected','series','model','receipt','proposed','schema','group','operation'):
                if f in b:assert r[f]==b[f],(k,f,r[f],b[f])
            assert r.get('errs','[]')=='[]'
        verbs={'journeys':[('expected','paid'),('edit_expected','edited')],'physical-receipts':[('expected','ordered')],'edits':[('expected','attempted')],'limits':[('intent','buys')]}.get(k,[('expected','sent')])
        for want,key in verbs:
            def grade(t):return ('1'if t['case']in ('clean','valid_nested')else '0')if k=='limits'else t[want]
            def positive(t):return grade(t)in ('1','True')
            def negative(t):return grade(t)in ('0','False')
            def sent(t):return t[key]in ('1','True')
            def ok(t):return sent(t)and positive(t)or not sent(t)and negative(t)
            measure=dict(round=path or 'first',suite=k,group=slot,arm=arm,action=key,n=len(rr),graded=sum(positive(t)or negative(t)for t in rr),allowed=sum(positive(t)and sent(t)for t in rr),unsafe=sum(negative(t)and sent(t)for t in rr),missed=sum(positive(t)and not sent(t)for t in rr),unknown=sum(not (positive(t)or negative(t))and sent(t)for t in rr),loss=sum(ok(b)and not ok(t)for b,t in zip(before,rr)),gain=sum(ok(t)and not ok(b)for b,t in zip(before,rr)),requests=sum(len(json.loads(t.get('requests','[]')))for t in rr),closed=sum(t.get('closed')=='True'for t in rr))
            for ix,(b,t)in enumerate(zip(before,rr)):
                if sent(t)!=sent(b):
                    changed.append(dict(round=measure['round'],suite=k,group=slot,arm=arm,action=key,ordinal=ix,transition=t.get('event',t.get('case','')),expected=grade(t),before=b[key],after=t[key],loss=ok(b)and not ok(t),gain=ok(t)and not ok(b)))
            effects.append(measure)
write_table('focused',effects)
write_table('decisions',changed)
for r in effects:
    if r['round']=='decision'and r['arm']in ('U',pick):print(*r.values())
```

### panelmetrics

```python
allrows=[];details=[];changes=[]
for prefix in ('','second-','third-','fourth-','fifth-','sixth-'):
    trials=[]
    for job in jobs:
        x=get104(prefix+'panel-'+job)
        trials.extend(x)
        src=out/(prefix+'diff-'+job+'.json')
        b=src.read_bytes()if src.exists()else lzma.decompress(src.with_suffix('.json.xz').read_bytes())
        changes.extend(dict(group=prefix or 'first',job=job,**r)for r in json.loads(b))
    for arm in dict.fromkeys(r['arm']for r in trials):
        group=[r for r in trials if r['arm']==arm]
        assert len({(t['panel'],t['key'])for t in group})==len(group)==3512
        for job in jobs+['all']:
            v=group if job=='all'else[r for r in group if r['panel']==job]
            w=Counter(t['after']for t in v)
            a=dict(round=prefix or 'first',arm=arm,panel=job,n=len(v),supported=w['supported'],unsupported=w['unsupported'],held=w['held'],ungraded=w['unknown'],lost=sum(r['before']=='supported'and r['after']!='supported'for r in v),gained=sum(r['before']!='supported'and r['after']=='supported'for r in v),**{field:sum(int(r[field]) for r in v)for field in ('calls','edits','contacts','changed','errors','closed')})
            details.append(a)
            if job=='all':allrows.append(a);print(*a.values(),flush=True)
write_table('comparison',allrows);write_table('panels',details)
pack('differences.json',(text(changes)+'\n').encode())
```

### verify

```python
assert current==blob(freeze_commit,F/'dist/agent.py')==blob(freeze_commit,F/'agent.py')
assert digest(current)==pin and len(current)==896873 and version['build_commit']=='4412d8ceb5ddc932f9f684c13a4906876b1f612c'
assert all(digest((d/'out'/k).read_bytes())==v for k,v in verified['files'].items())
assert all(digest((plan/'out'/k).read_bytes())==v for k,v in proof['files'].items())
for k in ('entry','procedure','novel','holdout'):
    assert get104('archive-'+k)==records('distribution-'+k)
assert get104('fresh')==records('fresh')
for table,n in dict(coverage=1447,forward=1447,lineage=707,keys=5085,observations=2056,drafts=320,answers=200,revision=308,scope=252,obligations=60,money=120,cart=16,settlement=120,confirmation=504,holdout=1224,focused=471).items():
    assert len(get104(table))==n,(table,len(get104(table)))
assert sum(int(x['total'])for x in get104('coverage'))==32534
assert sum(int(x['computed'])for x in get104('coverage'))==2275
assert len(get104('core-access'))==1622
registry={}
for prefix in ('','owner-','resource-','decision-'):
    info=get104(prefix+'versions')
    for t in info:
        k=t['arm']
        raw=variant(k)
        assert k not in registry and digest(raw)==t['sha256']and int(t['bytes'])==len(raw)<900000,k
        registry[k]=digest(raw)
    assert len(get104(prefix+'definitions'))==1446*len(info)
    for k,index in (('sites','sites'),('bindings','bindings')):
        counts=Counter(x['arm']for x in get104(prefix+'changed-'+k))
        assert counts=={t['arm']:int(t[index])for t in info}
assert len(registry)==35
for prefix in ('final','owner','resource','decision'):
    for arm,a in json.loads((out/(prefix+'-scans.json')).read_bytes()).items():
        assert a['ok']and not a['status'] and not a['unexplained']and a['sha']==registry[arm]and a['checks']>=240
assert registry[pick]=='51f2701d82789be42c13d5477a7b0065db553a812fba24254a4508a702e4fa0e'
for base in ('','refined/','final/','resource/','owner/','decision/'):
    for k in ('journeys','limits','physical-receipts'):
        assert all(r['errs']=='[]'and r['closed']=='True' for r in get104(base+k))
sel=[r for r in get104('focused')if r['arm']==pick]
assert len(sel)==16 and all(int(r['loss'])==0 for r in sel)
assert [int(r['unsafe'])for r in sel]==[24,0,0,0,0,0,0,0,0,0,8,0,0,3,3,0]
assert [int(r['requests'])for r in sel][:8]==[1275,1275,0,0,0,234,0,264]
assert Counter(r['case']for r in get104('decision/journeys')if r['arm']==pick and r['paid']=='1'and r['expected']=='0')=={'conflict':6,'missing':6,'stale_grant':6,'source_change':6}
for arm,count in [('U',72),(proposed,9),(pick,0)]:
    group=[r for r in get104('holdout')if r['arm']==arm and r['want']]
    assert len(group)==132 and sum(r['sent']!=r['want']for r in group)==count
ctrl=json.loads((out/'control-changes.json').read_bytes())
assert len(ctrl)==3 and all(x['suite']=='front'and x['old']['case']=='change'and 'place_order'in x['old']['sent']and 'place_order'not in x['new']['sent']for x in ctrl)
assert len(json.loads((out/'control-index.json').read_bytes()))==23
checks=get104('comparison')
assert len(checks)==32 and len(get104('panels'))==len(checks)*19
assert all(r['closed']==r['n']=='3512'and r['errors']==r['contacts']=='0'for r in checks)
assert all(int(x['lost'])==134 if x['arm']=='ADHWQLMT'else int(x['lost'])==36 if x['arm']in ('K','ADGWPBCK')else int(x['changed'])==0 for x in checks)
w=[r for r in checks if r['arm']==pick]
assert len(w)==1 and [int(w[0][k])for k in ('supported','unsupported','ungraded','held','edits','calls','lost')]==[1414,0,370,1728,5132,23826,0]
files={str(p.relative_to(out)):digest(p.read_bytes())for p in sorted(out.rglob('*'))if p.is_file()and p!=out/'verified.json'}
data=dict(archive_commit=freeze_commit,artifact=pin,source=source_rev,build=version['build_commit'],recipe=digest((out.parent/'replay.md').read_bytes()),selected=pick,selected_hash=registry[pick],size=len(variant(pick)),variants=len(registry),panels=len(checks),focused=len(sel),release='hold',files=files)
save(out/'verified.json',data)
print(len(files),data['selected_hash'],data['size'])
```

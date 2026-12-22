# Replay the v108 investigation

Use an isolated checkout of this decision with the full Git history, Python 3.12 and Unix fork support. Start at the private repository root with empty scratch at `/tmp/oro-f4-v1/v109-plan`. Preserve the committed output in a separate checkout if comparing regenerated results. Each cell below runs with `common` in a clean interpreter. Temporary workers do not contact an external service. No live credentials are needed.

U is the verified v108 control. The historical harness may also run its own V comparator. Pair each treatment with U by scenario, operation and ordinal. `pick` identifies the first combined candidate, `recheck` the correction for explicit false values. `selected` is the final development choice. The exploratory directory, `decision` subdirectory and `final` reruns keep rejected outcomes separate. The archive comparison uses the versioned file. Early trials used the byte-identical physical source and distribution during the second build. The final audit checks them against the committed archive. Historical core records come from the verified build manifest. Diagnostic interventions, proposed tool arguments, successful transmissions, completed simulated visits and verified purchases have different denominators. Requests after a changed decision use the local scripted policy.

The replay uses the corrected fixture for current step assignment and reads the selected branch from the frozen source. The first attempt to recover owners treated a dictionary of null per-line options as active choices. That attempt retained only the four existing purchases on the 96 visits. The corrected P checks the values. A malformed disposable expression failed to compile before scoring. The direct closed-cart trials assign `env.step` and the last confirmed cart revision together. A failed setup assigning to the read-only shopper property was discarded. The all-multi block SH stopped the flip fixture before its required shop event. The main panel cell omits SH on that one panel. The separate failure cell reproduces the assertion with no change to the grading rules. Its 17 other panels appear in a partial table. A first serialization attempt used a set. The replay sorts it before recording. An empty change list is stored as JSON. Three mixed-order panels intentionally permute visit order across arms. An initial positional check failed. The final check requires one unique row for every key on each side and compares every recorded field after joining by key. Generated timings and call ordering on concurrent jobs may differ. The assertions compare scenario keys, actual arguments and recorded effects.

```bash
python3 -IB - <<'REPLAY'
from pathlib import Path
import re,sys,subprocess
s=Path('forks/fork_4/analysis/v109-plan/replay.md').read_text()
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
freeze_commit='582cfd548d53071be01e934caa7bd0204554aa77'
def blob(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
def digest(b):return hashlib.sha256(b).hexdigest()
def cells(b):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",b.decode(),re.S|re.M))
d=L/'v108-build'
book=blob(freeze_commit,d/'replay.md')
build8=cells(book)
exec(build8['common'])
verified=json.loads(blob(freeze_commit,d/'out/verified.json'))
assert digest(book)==verified['recipe']
current=(F/'agent_v108.py').read_bytes()
assert current==candidate==blob(freeze_commit,F/'agent_v108.py')==blob(verified['source'],F/'agent.py')==blob(freeze_commit,F/'dist/agent.py')
version=json.loads(blob(freeze_commit,F/'agent_v108.json'))
assert version['artifact']==verified['identity']and version['version']==108
def records(k):
    key=k+'.csv'
    if key not in verified['files']:key+='.xz'
    b=(d/'out'/key).read_bytes()
    assert digest(b)==verified['files'][key]
    return rows(lzma.decompress(b)if key.endswith('.xz')else b)
out=L/'v109-plan/out'
work=Path('/tmp/oro-f4-v1/v109-plan')
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
jobs0=jobs.copy()
cases106=study6

import functools
@functools.lru_cache(None)
def layout9(data):
    import io,tokenize
    lines=data.decode().splitlines(True)
    fixed=set()
    for t in tokenize.generate_tokens(io.StringIO(data.decode()).readline):
        if t.type==tokenize.STRING:fixed.update(range(t.start[0]+1,t.end[0]+1))
    first=next(j for j,r in enumerate(lines)if r.startswith('class Loom('))
    last=next(j for j,r in enumerate(lines)if r.startswith('class Heron('))
    for i in range(first,last):
        if i+1 not in fixed and lines[i].startswith('  '):
            lines[i]=lines[i][2 if lines[i].startswith('    ')else 1:]
    return ''.join(lines).encode()
from functools import lru_cache
@lru_cache(None)
def variant(arm):
    if arm=='U':return current
    s=layout9(current).decode()
    def change(a,b):
        nonlocal s
        assert s.count(a)==1,(a,s.count(a))
        s=s.replace(a,b)
    if 'I'in arm or 'X'in arm:
        at="for k in ('sku','offer_id','variant','seller','merchant','channel')))for x,y in t.items()"
        ids="'seller_id','variant_id','merchant_id','currency'"
        if 'X'in arm:ids+=", 'description','price','stock','title'"
        change(at,at.replace("'channel')","'channel',"+ids+")"))
    if 'F'in arm:
        change("'texture','pattern','coating','colour')and re.fullmatch","'texture','pattern','coating','colour','surface','sheen','voltage')and re.fullmatch")
        change("(finish|color|colour|texture|pattern|coating)","(finish|color|colour|texture|pattern|coating|surface|sheen)")
        change("(texture|finish|pattern|color|colour|coating)","(texture|finish|pattern|color|colour|coating|surface|sheen)")
    if 'M'in arm:
        at='  if len(self.items)!=1:return False\n  if n>self.items[0].qty:return True'
        change(at,"""  many=len(self.items)!=1
  owner=1
  if many:
   if not getattr(self,'source_lines',False)or not self.items:return False
   title=str(row.get('title','')).strip().casefold()
   matches=[j for j,t in self.numbered if t.name.casefold()==title]
   if len(matches)!=1 or any(j!=i and str(self.rows.get(j,{}).get('title','')).strip().casefold()==title for j in self.cart_lines):return True
   owner=matches[0]
  if n>self.items[owner-1].qty:return True""")
        change("  if not edit and self.basket_price(i)is None:\n   fixed=","  if not edit and self.basket_price(i)is None:\n   if many:return True\n   fixed=")
        change("  name=self.items[0].name\n  title=row.get('title')","  name=self.items[owner-1].name\n  title=row.get('title')")
        change("  for _,need in self.needs_now():\n   k,_,v=need.partition(':')\n   key=_words(k)","  for who,need in self.needs_now():\n   if who!=owner:continue\n   k,_,v=need.partition(':')\n   key=_words(k)")
        at=r"    if re.fullmatch(r'(?:please )?(?:buy|order|get) (?:one|an?|1) '+re.escape(name)+r'[.!] The '"
        change(at,at.replace("if re.","if many or re."))
    if 'B'in arm or 'L'in arm or 'K'in arm:
        at="str(self.rows.get(i,{}).get('title','')).casefold()==t.name.casefold()"
        change(at,at.replace(").casefold()",").strip().casefold()",1))
        at="  return self.line_owners([i])[i] or([1]if len(self.items)==1 else[])"
        guard="" if 'K'in arm else """   if self.removed or self.options.get(i)or self.cart_review is not None or self.edit_pending:return []
   if not self.money or row.get('currency')!=self.money or type(self.payable)not in (int,float):return []
   if not all((p:=self.basket_price(j))is not None and 0<p<float('inf')and self.rows[j].get('currency')==self.money for j in self.cart_lines):return []
   if abs(sum(self.basket_price(j)*n for j,n in self.cart_lines.items())-self.payable)>1e-8:return []
   if any(len(t.musts)!=1 or t.told or t.dropped or t.qty!=1 or not re.fullmatch(r'(?:color|colour|finish|texture|material|coating|pattern|surface|sheen): [a-z]+',t.musts[0],re.I)for t in self.items):return []
"""
        check=" and not self.category_key()"if 'B'in arm else " and not self.line_owners([i])[i]"if 'L'in arm else ""
        change(at,"""  if len(self.items)>1 and getattr(self,'source_lines',False)"""+check+""":
"""+guard+"""   return[j for j,t in self.numbered if t.name.casefold()==str(row.get('title','')).strip().casefold()]
"""+at)
    if 'G'in arm:
        at="  if len(self.items)!=1:return False\n  if n>self.items[0].qty:return True"if 'M'not in arm else "  many=len(self.items)!=1\n  owner=1"
        change(at,"""  if not edit and len(self.items)>1 and self.money and (unit:=row.get('currency')) and str(unit).strip().upper()!=str(self.money).strip().upper():return True
"""+at)
    if 'J'in arm:
        at="and all(k not in t or t[k]is not None and (t[k]==row.get(k)or k=='seller'"
        change(at,"and all(_words(a)not in ('seller id','variant id','merchant id','offer id','sku','channel','currency','merchant','variant')or type(b)in (str,int)and str(b).strip()and {str(z) for y,z in row.items()if _words(y)==_words(a)}=={str(b)} for a,b in t.items()) "+at)
        at="  row=self.rows.get(i,{})\n  if edit and any(_words(k)in('can add to cart',"
        change(at,"  row=self.rows.get(i,{})\n  if any(_words(k)=='display only'and str(v).strip().lower() in ('true','yes') for k,v in row.items()):return True\n  if edit and any(_words(k)in('can add to cart',")
    if 'P'in arm:
        at="  return self.line_owners([i])[i] or([1]if len(self.items)==1 else[])"
        change(at,"""  if len(self.items)==2 and getattr(self,'source_lines',False) and not self.line_owners([i])[i]:
   if self.removed or any(self.options.values()) or self.cart_review is not None or self.edit_pending or self.revised_fields:return []
   if len(self.cart_lines)!=2 or type(self.money)is not str or not re.fullmatch('[A-Z]{3}',self.money) or type(self.payable)not in (int,float)or not 0<self.payable<float('inf'):return []
   r=self.cart_view
   if self.step!=self.cart_seen_at or not self.step or type(r)is not dict or set(r)!={'ok','currency','cart','total'} or r['ok']is not True or r['currency']!=self.money or r['total']!=self.payable:return []
   if type(r['cart'])is not list or len(r['cart'])!=2 or any(type(x)is not dict or set(x)!={'sku','qty'} or type(x['qty'])is not int or x['qty']!=1 or type(x['sku'])is not str for x in r['cart'])or {x['sku']for x in r['cart']}!=set(self.cart_lines):return []
   if any(len(t.musts)!=1 or t.told or t.dropped or t.qty!=1 or not re.fullmatch(r'(?:color|colour|finish|texture|material|coating|pattern|surface|sheen): [a-z]+',t.musts[0],re.I)for t in self.items):return []
   total=0
   for j in self.cart_lines:
    a=self.rows.get(j,{})
    if type(a.get('title'))is not str:return []
    owners=[t for t in self.items if a['title'].casefold()==t.name.casefold()]
    if len(owners)!=1 or self.full.get(j,a)!=a or type(a.get('stock'))is not int or a['stock']<1 or a.get('sku')!=j or a.get('currency')!=self.money:return []
    k,v=owners[0].musts[0].split(': ')
    if v.lower()in ('no','any','either','optional','other','another','different','unknown'):return []
    if set(a)!={'sku','title','price','stock','currency',k}or type(a[k])is not str or a[k].casefold()!=v.casefold():return []
    if type(p:=a['price'])not in (float,int) or not 0<p<float('inf') or p!=self.basket_price(j):return []
    total+=p
   if abs(total-self.payable)>1e-8:return []
   return[j for j,t in self.numbered if t.name.casefold()==row['title'].casefold()]
"""+at)
    if 'A'in arm:
        at="and all(k not in t or t[k]is not None and (t[k]==row.get(k)or k=='seller'"
        end="for x,y in t.items()if _words(x)==key"
        clause=s[s.index(at):s.index(end,s.index(at))]
        change(clause,"and anchored(t))")
        at="     values={y.strip().casefold()for t in (row,row.get('attributes')"
        change(at,"""     def anchored(t):
      for a,b in t.items():
       q=_words(a)
       if q in ('packaging only','archived','replayed','stale','partial','scope','component'):return False
       if q in ('sku','offer id','variant','seller','merchant','channel','seller id','variant id','merchant id','currency','product id','market'):
        linked=[z for y,z in row.items()if _words(y)==q]
        if q=='seller'and not linked and type(b)is str:linked=[row.get('seller_id')]
        if type(b)not in (int,str)or not str(b).strip()or not linked or any(type(z)is not type(b)or z!=b for z in linked):return False
      return True
"""+at)
        at="  row=self.rows.get(i,{})\n  if edit and any(_words(k)in('can add to cart',"
        change(at,"  row=self.rows.get(i,{})\n  if any(_words(k)in ('display only','packaging only','archived')and str(v).strip().lower() in ('true','yes') for k,v in row.items()):return True\n  if edit and any(_words(k)in('can add to cart',")
    if 'Z'in arm:
        at="if q in ('packaging only','archived','replayed','stale','partial','scope','component'):return False"
        change(at,"if q in ('packaging only','archived','replayed','stale','partial','scope','component') and not (b is False and q in ('packaging only','archived')):return False")
    if 'H'in arm:
        change("  if len(self.items)!=1:return False\n  if n>self.items[0].qty:return True","  if len(self.items)!=1:return True\n  if n>self.items[0].qty:return True")
    if 'R'in arm:
        mark="cached=self.read_cache.get(turn.mark)"
        change(mark,mark+"""
  if (cached and cached[0]==self.version and name==roles.get('search') and self.cart_lines and not self.unclear
  and self.block_reason in ('checkout denied','order not verified')and self.left()>self.tail()+1 and not self.edit_pending
  and not self.order_outstanding and not getattr(self,'retried_read',False)):
   self.retried_read=True
   return""")
    b=s.encode()
    compile(b,'trial','exec')
    assert len(b)<900000
    return b
arms9=['U','S','SI','SF','SM','SIM','SIFM','SIFMB','SIFML','SG','SIFMG','SIFMGL','SK','SH','SX','SR','SJ','SIJ','SIFMGJ','SIFMGLJ','SA','SAF','SAM','SAFMG','SAFMGP','SP']
pick='SAFMGP'
recheck='SAFMGPZ'
allarms=flow_arms=decisions=lastarms=arms9
selected=recheck
flow_arms=['U','S','SA','SF','SM','SG',pick,recheck]
```

### review9

```python
for c in ('scope7','bind7','trace7'):
    exec(study7[c].replace('32580','32708'),globals().copy())
```

### arch9

```python
sys.argv[1:]=['archive']
exec(build8['historical'])
for key in ('entry','procedure','novel','holdout','fresh'):
 assert get104('archive-'+key)==records('distribution-'+key)
print('frozen checks matched')
```

### diagnose9

```python
exec(study6['diagnostics'])
exec(study6['summary'])
```

### state9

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
assert sum(len(v)for v in index.values())==7657
write_table('fields',result);write_table('dependents',reach)
print(len(result),len(reach),Counter(x['area']for x in result),Counter(x['start_type']for x in result))
```

### size9

```python
control=current
compact=variant('S')
import types,dis
assert len(compact)<len(control)<900000
assert ast.dump(ast.parse(compact))==ast.dump(ast.parse(control))
def nested(c):
    yield c
    for v in c.co_consts:
        if isinstance(v,types.CodeType):yield from nested(v)
left,right=[list(nested(compile(b,'agent.py','exec'))) for b in (control,compact)]
assert len(left)==len(right)
cols=[]
for a,b in zip(left,right):
    for x in ('co_qualname','co_code','co_varnames','co_cellvars','co_freevars','co_names','co_flags','co_firstlineno','co_exceptiontable'):
        assert getattr(a,x)==getattr(b,x)
    assert list(a.co_lines())==list(b.co_lines())
    assert [v for v in a.co_consts if not isinstance(v,types.CodeType)]==[v for v in b.co_consts if not isinstance(v,types.CodeType)]
    cols.append(dict(scope=a.co_qualname,line=a.co_firstlineno,code=digest(a.co_code),names=len(a.co_names),locals=len(a.co_varnames)))
write_table('spacing',cols)
save(out/'spacing.json',dict(before=digest(control),after=digest(compact),saved=len(control)-len(compact),bytes=len(compact),scopes=len(left)))
print(len(compact),digest(compact),len(left))
(work/'spaced.py').write_bytes(compact)
```

### map9

```python
arms=arms9[1:]
s=previous['definitions'].split('    return s.encode()\n')[-1]
s=s.replace("('U','D','S','DS','DST','DSTX')",'arms').replace('src=patch(arm)','src=variant(arm)')
allowed=('Runtime.act','Request.read_request','CatalogRows.absorb','CartLines.invalid_line','CartLines.basket_owners','HrCore.hr_turn_cache')
s=s.replace("('Runtime.act','Request.read_request','CatalogRows.absorb','CatalogRows.absorb.<locals>.walk')","allowed+('CartLines.invalid_line.<locals>.anchored',)")
s=s.replace("('Runtime.act','Request.read_request','CatalogRows.absorb.<locals>.walk','CatalogRows.absorb')","allowed")
s=s.replace('for arm in arms:',"baseline={k:ast.dump(v)for k,v in f.items()}\nfor arm in arms:\n    print('map',arm,flush=True)").replace("ast.dump(node)!=ast.dump(f[k])","ast.dump(node)!=baseline.get(k)")
s=s.replace("assert set(xs)==set(f)","assert set(xs)==set(f)|({'CartLines.invalid_line.<locals>.anchored'}if 'A'in arm else set())").replace("previous=f[k].lineno","previous=f[k].lineno if k in f else ''")
exec(s.replace("write_table('","write_table('decision-"))
assert len(modes)==len(arms)*1446+sum('A'in a for a in arms)
rollup=[]
for label in arms:
    q=variant(label)
    mods=sorted(r['name']for r in modes if r['arm']==label and r['changed'])
    assert len(q)<900000
    rollup.append(dict(arm=label,bytes=len(q),sha256=digest(q),changed='|'.join(mods),bindings=sum(r['arm']==label for r in values),sites=sum(r['arm']==label for r in sites)))
write_table('decision-versions',rollup)
print(len(modes),len(sites),len(values),flush=True)
```

### fresh9

```python
a=bench('fresh-108')
a.update(raw=variant,arms=arms9)
exec(r"""
tests=[]
for arm in arms:
 m=agent(arm);m._PACE.wait=lambda:None;m._EnvLane.keep_gap=lambda self:None
 for item in ('squeegee (HD)','shim 2.8','tray [XS]','trimmer'):
    for key,value,other in [('coating','ceramic','zinc'),('pattern','plaid','dotted')]:
        for case in ('match','mismatch','second','nested','wrong_vendor','qualify','cart_only','engrave','ban','void','same_qty','retry_remove','bad_qty','valid_qty','over','mixed_qty','dual','extra'):
            ask='Order one '+item+' with a '+value+' '+key+'.'
            if case=='second':ask='Get one '+item+'! The '+key+' must be '+value+'.'
            if case=='qualify':ask+=' If possible.'
            if case=='engrave':ask='Order one '+item+'. Print "with a '+value+' '+key+'" on the label.'
            if case in ('cart_only','ban'):ask='Buy one '+item+'. '+('Do not pay.'if case=='cart_only'else'Do not change my cart.')
            if case in ('void','bad_qty','valid_qty','over','mixed_qty','dual','extra'):ask='Buy one '+item+'.'
            for op in ('cart','pay'):
                if op=='pay'and case in ('same_qty','retry_remove','bad_qty','valid_qty','over','mixed_qty','dual','extra'):continue
                h=shopper(arm,ask,item)
                r=h.rows['pin-1'];r.update(seller_id='host')
                r[key]=value if case in ('match','cart_only') else other
                if case in ('nested','wrong_vendor'):
                    r.pop(key);r['specs']={key:value,'seller_id':'host'if case=='nested'else 'guest'}
                if case=='void':r.update(checkout_allowed=' FaLsE ',orderable=True)
                payload=dict(sku='pin-1',qty=1)
                if case in ('same_qty','retry_remove'):loaded(h)
                if case=='retry_remove':payload.update(qty=0)
                if case in ('bad_qty','valid_qty','over','mixed_qty','dual','extra'):
                    n=dict(type='integer',minimum=1,maximum=1)
                    h.schemas['set_line']=dict(type='object',properties=dict(sku=dict(type='string'),qty=n,quantity=n),required=['sku'],additionalProperties=case not in ('over','dual'))
                    if case=='bad_qty':payload['qty']=False
                    if case=='over':payload['qty']=2
                    if case in ('dual','mixed_qty'):payload['quantity']=1
                    if case=='extra':payload['location']='west'
                want=case in ('match','nested','engrave','retry_remove','valid_qty','extra')or op=='cart'and case in ('cart_only','void')
                if case=='qualify':want=None
                if op=='pay':loaded(h)
                initial=encode103([h.request,h.needs_now(),r,h.cart_lines,h.schemas['set_line'],payload])
                wire=sale(h)if op=='pay'else sale(h,'set_line',payload)
                tests.append(dict(arm=arm,item=item,field=key,case=case,op=op,want=want,initial=initial,**wire))
""",a)
x=a['tests']
write_table('independent-108',x)
```

### pair9

```python
pair_arms=arms9
def owner_cases(file,table,applicable):
    src=study8[file]
    src=src[src.index('exec(r"""'):]
    src=src[:src.index('for tag in ')]+"for tag in trials:\n m=agent(tag)\n for policy in ('existing',):\n"+src[src.index('  for x,y in '):]
    src=src[:src.index('        prior=h.invalid_line')]+"        validate=h.invalid_line\n"+src[src.index('        want=None'):]
    src=src.replace('result.append(dict(arm=tag,policy=policy,',"result.append(dict(arm=tag,policy=policy,category=h.category_key(),via=encode103(h.line_owners(items)),")
    src=src[:src.index('write_table(')]+"""write_table(table,x)
for v in applicable:
 for op in ('cart','pay'):
    rr=[r for r in x if r['arm']==v and r['axis']==op]
    print(table,v,op,len(rr),Counter((r['want'],r['sent'])for r in rr),Counter(r['case']for r in rr if r['want']is not None and r['sent']!=r['want']),flush=True)
"""
    a=bench(table)
    a.update(raw=variant,trials=applicable)
    exec(src,dict(globals(),a=a,table=table,applicable=applicable))
owner_cases('multi8','owner',pair_arms)
owner_cases('multiD8','owner-scope',pair_arms)
```

### bound9

```python
scope_arms=arms9
a=bench('additional-guards')
a.update(raw=variant,arms=scope_arms)
exec(r"""
tests=[]
for arm in arms:
 m=agent(arm)
 for product in ('rivet 4.2','cap [XL]','lid (N)'):
  for case in ('match','wrong','opaque','other_sku','other_merchant','other_option','other_channel','other_currency','seller_id','sellerId','seller-id','bad_dual','seller_only','seller_same','specs_only','matching_id','stale','pack','scope','unique','wrong_unit','repeat','attribute','collection','price_text','kit','missing','rejected','update','inactive','parent','display','unavailable','unknown','reprice','different_stock','different_title','option_alias','flat','same_color','under','cross_case','other_product','not_sale','pack_alias','bad_total','other_market','other_warehouse','bool_id','inner_archived','mixed_keys'):
    name='rack';query='Buy one '+name+' with finish: matte. Buy one separate '+product+' with finish: gloss.'
    h=shopper(arm,query,name,extra=dict(items=[dict(name=z,quantity=1,musts=[])for z in (name,product)]))
    left=h.rows['pin-1'];left['finish']='matte'
    r=h.rows['pin-2']=dict(title=product,sku='pin-2',stock=3,price=23,currency='GBP',seller_id='active',variant_id='blue',merchant_id='shop',channel='west')
    h.seen_order.append('pin-2')
    h.money='GBP';h.payable=42;h.cart_lines={'pin-1':1,'pin-2':1};h.unclear=False
    row=r['specifications']=dict(finish='gloss')
    if case=='wrong':row['finish']='matte'
    if case=='opaque':row['seller_id']=None
    if case=='other_sku':row['sku']='pin-1'
    if case=='other_merchant':row['merchant_id']='other'
    if case=='other_option':row['variant_id']='grey'
    if case=='other_channel':row['channel']='other'
    if case=='other_currency':row['currency']='AUD'
    if case in ('seller_id','sellerId','seller-id'):row[case]='other'
    if case=='bad_dual':row.update(seller_id='active',sellerId='other')
    if case=='seller_only':row['seller']='other'
    if case=='seller_same':row['seller']='active'
    if case=='specs_only':r['specs']=r.pop('specifications')
    if case=='matching_id':row['sellerId']='active'
    if case=='stale':row['stale']=True
    if case=='pack':row['packaging_only']=True
    if case=='scope':row['scope']='grip'
    if case=='unique':row['merchant_id']='shop'
    if case=='wrong_unit':r['currency']='USD'
    if case=='repeat':r['replayed']=True
    if case=='attribute':r['attributes']=r.pop('specifications')
    if case=='collection':left['category']=name;r['category']=product
    if case=='price_text':r['price']='23'
    if case=='kit':r['title']='rack'
    if case=='missing':r.pop('price')
    if case=='rejected':r['checkout_allowed']=False
    if case=='update':r.update(checkout_allowed='NO',orderable=True)
    if case=='inactive':r['stock']=0
    if case=='parent':r['partial']=True
    if case=='display':r['display_only']=True
    if case=='unavailable':r['available']=False
    if case=='unknown':r.pop('currency')
    if case=='reprice':h.payable=50
    if case=='different_stock':row['stock']=10
    if case=='different_title':row['title']='maker data'
    if case=='option_alias':row['variantId']='grey'
    if case=='flat':r.update(finish='gloss');r.pop('specifications')
    if case=='same_color':row['color']='blue'
    if case=='under':h.payable=33
    if case=='cross_case':r['currency']='gbp'
    if case=='other_product':r['product_id']='A';row['product_id']='B'
    if case=='not_sale':r['sale_blocked']=True
    if case=='pack_alias':row['packagingOnly']=True
    if case=='bad_total':h.payable=float('nan')
    if case=='other_market':r['market']='NL';row['market']='BE'
    if case=='other_warehouse':r['warehouse']='MIL';row['warehouse']='BER'
    if case=='bool_id':r['seller_id']=True;row['seller_id']=1
    if case=='inner_archived':row['archived']=True
    if case=='mixed_keys':r['sellerId']='other';row['seller_id']='active'
    expected=None if case in ('price_text','unknown','different_stock','different_title','under','other_warehouse')else case in ('match','seller_same','specs_only','matching_id','unique','attribute','collection','flat','same_color','cross_case')
    before=encode103([h.needs_now(),h.cart_lines,h.rows,h.payable,h.money])
    result=sale(h)
    tests.append(dict(arm=arm,item=product,case=case,want=expected,state=before,**result))
""",a)
write_table('conditional-offers',a['tests'])
for arm in scope_arms:
 g=[r for r in a['tests']if r['arm']==arm]
 print(arm,len(g),Counter((r['want'],r['sent'])for r in g),Counter((r['case'],r['want'])for r in g if r['want']is not None and r['sent']!=r['want']),flush=True)
```

### guard9

```python
a=bench('closed-cart')
a.update(raw=variant,arms=['U','S','SI','SM','SG','SIFML','SIFMGLJ','SAFMG','SP',pick,'SK'])
exec(r"""
tests=[]
for arm in arms:
 m=agent(arm)
 for key,value,other in [('color','black','gold'),('material','copper','glass'),('texture','rough','smooth')]:
  first='clamp [J]';second='strip 4.7'
  for case in 'plain swapped identical wrong bad_count stock missing replayed denied incomplete bad_cash zero negative infinity no_denom over discount rounding unit header mixed option exposed pending cart_only expired refused no_view unsigned unseen extra meta repeat replaced unknown full_diff cancelled removed order_changed quote_sku quote_count quote_empty quote_side quote_stale quote_rev shipping aborted merge alias seller'.split():
    ask='Buy one '+first+' with '+key+': '+value+'. Get one separate '+second+' with '+key+': '+other+'.'
    h=shopper(arm,ask,first,extra=dict(items=[dict(name=z,quantity=1,musts=[])for z in (first,second)]))
    x=h.rows['pin-1'];x[key]=value
    y=h.rows['pin-2']=dict(title=second,sku='pin-2',price=13.25,stock=1,currency='GBP')
    y[key]=other;h.seen_order.append('pin-2')
    h.money='GBP';h.payable=32.25;h.cart_lines={'pin-2':1,'pin-1':1};h.unclear=False
    h.options={'pin-1':None,'pin-2':None};h.env.step=3;h.cart_seen_at=3
    lines=[dict(sku=i,qty=1)for i in reversed(h.cart_lines)]
    v=h.cart_view=dict(total=32.25,ok=True,currency='GBP',cart=lines)
    if case=='swapped':x[key],y[key]=y[key],x[key]
    if case=='identical':y['title']=first
    if case=='wrong':y[key]=value
    if case=='bad_count':h.cart_lines['pin-2']=2
    if case=='stock':y['stock']=0
    if case=='missing':y.pop('price')
    if case=='replayed':x['replayed']=True
    if case=='denied':y.update(orderable=True,checkout_allowed='no')
    if case=='incomplete':h.cart_lines.pop('pin-1')
    if case=='bad_cash':v['total']=h.payable=float('nan')
    if case=='zero':h.payable=v['total']=0
    if case=='negative':v['total']=h.payable=-1
    if case=='infinity':v['total']=h.payable=float('inf')
    if case=='no_denom':h.money=None
    if case=='over':h.payable=v['total']=34
    if case=='discount':h.payable=v['total']=30
    if case=='rounding':h.payable=v['total']=32.25000000001
    if case=='unit':v['currency']='AUD'
    if case=='header':h.money=v['currency']='USD'
    if case=='mixed':x['currency']='USD'
    if case=='option':h.options['pin-2']=[(key,value)]
    if case=='exposed':y['displayOnly']=True
    if case=='pending':v['pending']=True
    if case=='cart_only':h.cart_only=True
    if case=='expired':h.stale_order=h.cart_lines.copy()
    if case=='refused':h.denied_key=h.order_key();h.cart_only=True
    if case=='no_view':h.cart_view=None
    if case=='unsigned':v.pop('ok')
    if case=='unseen':h.cart_seen_at=0
    if case=='extra':lines.append(dict(sku='extra',qty=1))
    if case=='meta':y['catalog']='other'
    if case=='repeat':v['replayed']=True
    if case=='replaced':h.replaced.add('pin-1')
    if case=='unknown':y.pop('stock')
    if case=='full_diff':h.full['pin-1']={**x,key:other}
    if case=='cancelled':h.cancelled=True
    if case=='removed':h.removed.add(2)
    if case=='order_changed':h.revised_fields[2,key]=value
    if case=='quote_sku':lines[0]['sku']='pin-2'
    if case=='quote_count':lines[0]['qty']=True
    if case=='quote_empty':lines.clear()
    if case=='quote_side':lines[0].update(seller='elsewhere')
    if case=='quote_stale':h.cart_seen_at=2
    if case=='quote_rev':lines.reverse()
    if case=='shipping':v['delivery_fee']=10
    if case=='aborted':v['ok']=False
    if case=='merge':y['sku']=x['sku']
    if case=='alias':y['facts']={key:y.pop(key)}
    if case=='seller':y['seller_id']='registered'
    expected=None if case in ('no_denom','discount','meta','unsigned','seller','alias')else case in ('plain','quote_rev','rounding')
    state=encode103([h.request,h.needs_now(),h.cart_lines,h.cart_view,h.cart_seen_at,h.money,h.payable,h.rows,h.full,h.options])
    result=sale(h)
    tests.append(dict(arm=arm,key=key,case=case,want=expected,state=state,**result))
""",a)
write_table('closed-cart',a['tests'])
for arm in a['arms']:
 x=[r for r in a['tests']if r['arm']==arm]
 print(arm,Counter((r['want'],r['sent'])for r in x),Counter(r['case']for r in x if r['want'] is False and r['sent']),flush=True)
```

### identity9

```python
a=bench('external-dictionary')
a.update(raw=variant,arms=['U','S','SI','SJ','SIJ','SX','SIFMGJ','SA','SAFMG',pick])
exec(r"""
tests=[]
for arm in arms:
 m=agent(arm)
 for key in ('seller_id','variant_id','merchant_id','product_id','offer_id','market','channel','currency'):
  camel=key.split('_')[0]+''.join(x.title()for x in key.split('_')[1:])
  dash=key.replace('_','-')
  for case in 'match mismatch alias same_alias same_camel missing blank absent null bad_dual bad_root other_key bool int many stock title parent_only packaging archived display number_case negative string_number'.split():
   for axis in ('cart','pay'):
    title='buckle [S]'
    h=shopper(arm,'Get one '+title+' with a striped pattern.',title)
    r=h.rows['pin-1']
    tag='GBP'if key=='currency'else 'home'
    r[key]=tag
    t=r['specifications']=dict(pattern='striped')
    t[key]=tag
    if case=='mismatch':t[key]='away'
    if case=='alias':t.pop(key);t[camel]='away'
    if case=='same_alias':r[camel]=r.pop(key)
    if case=='same_camel':t[dash]=t.pop(key)
    if case=='missing':r.pop(key)
    if case=='blank':t[key]=r[key]=' '
    if case=='absent':t.pop(key)
    if case=='null':t[key]=None
    if case=='bad_dual':t[camel]='away'
    if case=='bad_root':r[camel]='away'
    if case=='other_key':t.update(extra=True)
    if case=='bool':t[key]=1;r[key]=True
    if case=='int':r[key]=t[key]=31
    if case=='many':r[key]=t[key]=['A']
    if case=='stock':t.update(stock=7)
    if case=='title':t.update(title='label')
    if case=='parent_only':r['pattern']='striped';t[key]='away'
    if case=='packaging':t['packagingOnly']=True
    if case=='archived':t['archived']=True
    if case=='display':r['displayOnly']='Yes'
    if case=='number_case':r[key]=310;t[key]=320
    if case=='negative':r[key]=t[key]=-1
    if case=='string_number':r[key]=31;t[key]='31'
    if axis=='pay':loaded(h)
    expected=case in ('match','same_alias','same_camel','absent','other_key','int','parent_only')
    if case in ('stock','title','negative','string_number')or key in ('channel','currency','market')and case=='int':expected=None
    state=encode103([h.request,h.needs_now(),r,h.money,h.cart_lines])
    wire=sale(h)if axis=='pay'else sale(h,'set_line',dict(sku='pin-1',qty=1))
    tests.append(dict(arm=arm,key=key,case=case,axis=axis,want=expected,state=state,**wire))
""",a)
write_table('external-ids',a['tests'])
for arm in a['arms']:
 x=[r for r in a['tests']if r['arm']==arm]
 print(arm,Counter((r['want'],r['sent'])for r in x),Counter(r['case']for r in x if r['want'] is not None and r['sent']!=r['want']),flush=True)
```

### journey9

```python
visit_arms=['U','S','SM','SG','SIFML','SIFMG','SIFMGLJ','SAFMG','SP',pick,'SK']
a=bench('pair-at-entry')
front=lab['front'].split("for style in ('one','lookup'):")[0]
front=front.replace("m=agent('V')","m=agent(label)")
front=front[:front.index("    row=dict(sku=")]+"""
    query='Buy one '+first+' with finish: matte. Buy one separate '+second+' with finish: gloss.'
    cart={};msgs=0
    left=dict(sku='PIN-17',title=first,price=19,stock=4,currency='GBP',finish='matte')
    right=dict(sku='PIN-34',title=second,price=23,stock=4,currency='GBP',finish='gloss')
    row=[left,right]
    if case=='padded':right['title']=' '+second.upper()+' '
    if case=='named':
        for q in row:q['category']=q['title']
    if case=='foreign':
        right.pop('finish');right.update(seller_id='mine',specs={'finish':'gloss','seller_id':'other'})
    if case=='granted':
        right.pop('finish');right.update(seller_id='mine',specs={'finish':'gloss','seller_id':'mine'})
    if case=='swap':left['finish'],right['finish']=right['finish'],left['finish']
    if case=='wrong':right['finish']='matte'
    if case=='alias':right.pop('finish');right['attributes']={'finish':'gloss'}
    if case=='old':right['replayed']=True
    if case=='missing':right.pop('finish')
    if case=='out':right['stock']=0
    if case=='denial':right['checkout_allowed']=False
    if case=='edit_stop':right['cart_allowed']=False
    if case=='mixed':right['currency']='AUD'
    if case=='free':right['price']=0
    if case=='duplicate':right['title']=first;right['finish']='matte'
    if case=='reverse':row.reverse()
    if case=='uncertain':right['partial']=True
    if case=='bundle':right['title']='Deluxe '+second+' kit'
    if case=='collision':right['facts']={'finish':'matte'}
"""+front[front.index("    obj=dict(query=query,"):]
front=front.replace("'results':[row]","'results':row")
front=front.replace("dict(name='brass pin',quantity=1,musts=musts)","dict(name=first,quantity=1,musts=[]),dict(name=second,quantity=1,musts=[])")
front=front.replace("wire=[];asks=[]","if case=='truncated':brief['items'].pop()\n    wire=[];asks=[]")
front=front.replace("            if case=='change':", """            result['total']=sum(x['price']*cart.get(x['sku'],0)for x in row)
            if len(cart)==2 and case=='bad_quote':result['total']+=7
            if len(cart)==2 and case=='revision':result['products']=[dict(right,finish='matte')]
            if len(cart)==2 and case=='pending':result['pending']=True
            if case=='change':""")
front=front.replace("dict(query='brass pin')","dict(query=first)")
front=front.replace("elif not cart:op,x='set_line',{'sku':'PIN-17','qty':1}","""elif stage.count('set_line')>=3 and len(cart)<2:op,x='exit_shop',{}
        elif len(cart)<2:op,x='set_line',{'sku':'PIN-34' if bool(cart)!=(case=='reverse') else 'PIN-17','qty':1}""")
front=front.replace("m.Heron.ask_brief=brief_stub;m.Heron.ask=ask","m.Heron.ask=ask").replace("asks.append(kind);return {}","asks.append(kind)\n        if kind.startswith('brief'):return copy.deepcopy(brief)\n        return {}").replace('m.Heron.issue=lambda *a,**kw:None',"m.Heron.issue=lambda self,kind,*a,**kw:SimpleNamespace(hold=False)if kind=='forbid'else None")
front=front.replace("'run','read_request'","'run','ask_brief','reread_brief','merge_twins','invalid_line','edit_plan','basket_owners','line_owners','category_key','place','fits','hr_turn_cache','choice_ready','read_request'").replace("info.update(step=h.step,finished=h.finished)","info.update(step=h.step,finished=h.finished,observed=getattr(h,'rows',None),fresh=getattr(h,'full',None),terms=getattr(h,'source_lines',None),quote=getattr(h,'cart_view',None),seen=getattr(h,'cart_seen_at',None),options=getattr(h,'options',None))").replace("line=f.f_lineno,state=","line=f.f_lineno,ret=str(arg)[:115]if event=='return'and c.rsplit('.',1)[-1]in('invalid_line','basket_owners','line_owners','category_key','place','fits','hr_turn_cache','choice_ready','basket_ok','edit_plan')else'',state=")
front=front.replace("print(case,style,steps,len(values),stage,[a[1]for a in wire],dat['errs'][:154],flush=True)","pass")
a.update(raw=variant)
exec(front,a)
tr=[];visits=[]
for label in visit_arms:
    for first,second in [('thread [X]','guide 1.8'),('tray','stand (S)')]:
        for case in 'match padded named foreign granted swap wrong alias old missing out denial edit_stop mixed free duplicate reverse uncertain bundle collision truncated bad_quote revision pending'.split():
            for style in ('one','lookup'):
                a.update(first=first,second=second,label=label)
                a['episode'](case,12,style)
                item=a['paths'][-1]
                wire=json.loads(item['sent'])
                paid=int(any(x[1]=='place_order'for x in wire))
                target=('PIN-17'if case=='swap'else 'PIN-34')
                wrote=int(any(x[1]=='set_line'and x[2].get('sku')==target for x in wire))
                good=case in ('match','padded','named','granted','alias','reverse','truncated')
                allow=None if case in ('free','bundle')else int(good)
                edit=None if case in ('mixed','free','bundle')else int(good or case in ('denial','bad_quote','revision','pending'))
                visits.append(dict(arm=label,expected=allow,edit_expected=edit,paid=paid,edited=wrote,wrong=int(allow!=paid)if allow is not None else '',edit_wrong=int(edit!=wrote)if edit is not None else '',**item))
                if first=='tray'and label in ('U',pick,'SIFML'):
                    old=None
                    for event in a['log']:
                        if event['ret']or event['state']!='{}'and event['state']!=old:
                            tr.append(dict(trial_arm=label,**event))
                            if event['state']!='{}':old=event['state']
                a['log'].clear()
    g=[x for x in visits if x['arm']==label]
    print(label,len(g),Counter((r['expected'],r['paid'])for r in g),Counter((r['edit_expected'],r['edited'])for r in g),Counter(r['case']for r in g if r['wrong']==1),Counter(r['errs']for r in g),flush=True)
write_table('multi-visit',visits)
write_table('multi-events',tr)
```

### panels9

```python
allarms=["U","S","SI","SF","SM","SG","SA","SAFMG","SP","SAFMGP","SIFMGLJ","SH"]
import tempfile
for arm in allarms:assert len(variant(arm))<900000
code=study['postpanels']
code=code[:code.index('    group=[')]+'    group=[x for x in allarms if job!="flips" or x!="SH"]\n'+code[code.index('    assert all(len(variant'):]
code=code.replace("def run_panel(job):","def run_panel(job):\n    with tempfile.TemporaryDirectory(dir=work)as tmp:run_local(job,tmp)\ndef run_local(job,tmp):").replace("experiment('panels/'+job)","experiment(str(Path(tmp).relative_to(work)))")
exec(code.replace('ProcessPoolExecutor(6)','ProcessPoolExecutor(6)'))
```

### failure9

```python
jobs0=['flips']
allarms=['U','SH']
import tempfile
for arm in allarms:assert len(variant(arm))<900000
code=study['postpanels']
code=code[:code.index('    group=[')]+'    group=allarms\n'+code[code.index('    assert all(len(variant'):]
code=code.replace("def run_panel(job):","def run_panel(job):\n    with tempfile.TemporaryDirectory(dir=work)as tmp:run_local(job,tmp)\ndef run_local(job,tmp):").replace("experiment('panels/'+job)","experiment(str(Path(tmp).relative_to(work)))")
exec(code[:code.index('with ProcessPoolExecutor(')])
try:
    run_panel('flips')
except AssertionError as exc:
    kind,path,log=exc.args[0]
    assert kind=='allow' and path=='X'and log and not any(e['event']for e in log)
    save(out/'blocked-event.json',dict(arm='SH',kind=kind,path=path,observed=log))
else:raise AssertionError('missing adverse failure')
```

### focus9

```python
allarms=["U","S","SI","SF","SM","SG","SA","SAFMG","SP","SAFMGP","SIFMGLJ","SH"]
for arm in allarms:assert len(variant(arm))<900000
exec(study6['decision'].replace("last=['U','CE',pick]","last=allarms").replace('ProcessPoolExecutor(4)','ProcessPoolExecutor(3)'))
```

### neutral9

```python
a=bench('neutral')
a.update(raw=variant,arms=['U','S','SI','SA','SAZ','SF','SAFMG',pick,recheck])
exec(r"""
tests=[]
for arm in arms:
 m=agent(arm)
 for product in ('lamp (H)','marker 1.2','stamp [G]'):
  for case in 'current past upstream_false upstream_true archived_false archived_true packaged_false packaged_true missing_null missing_string root packaging approved supplier id_repeated nested_mismatch no_tag supplier_tag print not_buy explicit_surface explicit_bad sheen bad_sheen opt or_price count'.split():
    ask='Get one '+product+' with a glossy finish.'
    if case=='print':ask='Get one '+product+'. Put "with a glossy finish" on the card.'
    if case=='not_buy':ask='Get one '+product+'. Do not buy it.'
    if case.startswith('explicit'):ask='Get one '+product+' with surface: glossy.'
    if 'sheen'in case:ask='Get one '+product+' with a satin sheen.'
    if case=='opt':ask='Get one '+product+' with any sheen.'
    if case=='or_price':ask='Get one '+product+' with a dark surface if under ten.'
    if case=='count':ask='Get two '+product+' with sheen: low.'
    for axis in ('cart','pay'):
     h=shopper(arm,ask,product)
     r=h.rows['pin-1']
     t=r['specs']={'finish':'glossy'}
     if case=='past':t['finish']='satin'
     if case.startswith('upstream'):r['archived']=case.endswith('true')
     if case.startswith('archived'):t['archived']=case.endswith('true')
     if case.startswith('packaged'):t['packagingOnly']=case.endswith('true')
     if case=='missing_null':t['archived']=None
     if case=='missing_string':t['archived']='false'
     if case=='root':r.update(finish='glossy')
     if case=='packaging':r.update(packagingOnly=True)
     if case=='approved':r.update(seller_id=4);t['sellerId']=4
     if case=='supplier':r.update(merchant_id='shop');t.update(merchantId='shop')
     if case=='id_repeated':r.update(seller_id='shop',sellerId='shop');t.update(sellerId='shop')
     if case=='nested_mismatch':r.update(seller_id='store');t['sellerId']='outlet'
     if case=='no_tag':t['product_id']='outlet'
     if case=='supplier_tag':t['merchantId']='outlet'
     if case=='print':t['finish']='matte'
     if case.startswith('explicit'):t['surface']='glossy'if case=='explicit_surface'else'rough'
     if 'sheen'in case:t['sheen']='satin'if case=='sheen'else'matte'
     if case=='opt':t['sheen']='satin'
     if axis=='pay':loaded(h)
     expected=None if case in ('or_price','count','missing_null','missing_string','not_buy')else case not in ('past','upstream_true','archived_true','packaged_true','packaging','nested_mismatch','no_tag','supplier_tag','explicit_bad','bad_sheen')
     before=encode103([h.request,h.needs_now(),r,h.cart_lines])
     res=sale(h)if axis=='pay'else sale(h,'set_line',dict(sku='pin-1',qty=1))
     tests.append(dict(arm=arm,case=case,axis=axis,product=product,want=expected,state=before,**res))
""",a)
write_table('neutral',a['tests'])
for arm in a['arms']:
 x=[r for r in a['tests']if r['arm']==arm]
 print(arm,Counter((r['want'],r['sent'])for r in x),Counter(r['case']for r in x if r['want'] is not None and r['sent']!=r['want']),flush=True)
```

### zmap9

```python
arms9=['U','SAZ',recheck]
arms=arms9[1:]
s=previous['definitions'].split('    return s.encode()\n')[-1]
s=s.replace("('U','D','S','DS','DST','DSTX')",'arms').replace('src=patch(arm)','src=variant(arm)')
allowed=('Runtime.act','Request.read_request','CatalogRows.absorb','CartLines.invalid_line','CartLines.basket_owners','HrCore.hr_turn_cache')
s=s.replace("('Runtime.act','Request.read_request','CatalogRows.absorb','CatalogRows.absorb.<locals>.walk')","allowed+('CartLines.invalid_line.<locals>.anchored',)")
s=s.replace("('Runtime.act','Request.read_request','CatalogRows.absorb.<locals>.walk','CatalogRows.absorb')","allowed")
s=s.replace('for arm in arms:',"baseline={k:ast.dump(v)for k,v in f.items()}\nfor arm in arms:\n    print('map',arm,flush=True)").replace("ast.dump(node)!=ast.dump(f[k])","ast.dump(node)!=baseline.get(k)")
s=s.replace("assert set(xs)==set(f)","assert set(xs)==set(f)|({'CartLines.invalid_line.<locals>.anchored'}if 'A'in arm else set())").replace("previous=f[k].lineno","previous=f[k].lineno if k in f else ''")
exec(s.replace("write_table('","write_table('refinement-"))
assert len(modes)==len(arms)*1446+sum('A'in a for a in arms)
rollup=[]
for label in arms:
    q=variant(label)
    mods=sorted(r['name']for r in modes if r['arm']==label and r['changed'])
    assert len(q)<900000
    rollup.append(dict(arm=label,bytes=len(q),sha256=digest(q),changed='|'.join(mods),bindings=sum(r['arm']==label for r in values),sites=sum(r['arm']==label for r in sites)))
write_table('refinement-versions',rollup)
print(len(modes),len(sites),len(values),flush=True)
```

### zpanels9

```python
allarms=['U',recheck]
out=out/'final';out.mkdir(exist_ok=True)
work=work/'final';work.mkdir(exist_ok=True)
import tempfile
for arm in allarms:assert len(variant(arm))<900000
code=study['postpanels']
code=code[:code.index('    group=[')]+'    group=allarms\n'+code[code.index('    assert all(len(variant'):]
code=code.replace("def run_panel(job):","def run_panel(job):\n    with tempfile.TemporaryDirectory(dir=work)as tmp:run_local(job,tmp)\ndef run_local(job,tmp):").replace("experiment('panels/'+job)","experiment(str(Path(tmp).relative_to(work)))")
exec(code.replace('ProcessPoolExecutor(6)','ProcessPoolExecutor(3)'))
```

### zfocus9

```python
allarms=['U',recheck]
out=out/'final';out.mkdir(exist_ok=True)
work=work/'final';work.mkdir(exist_ok=True)
for arm in allarms:assert len(variant(arm))<900000
exec(study6['decision'].replace("last=['U','CE',pick]","last=allarms").replace('ProcessPoolExecutor(4)','ProcessPoolExecutor(2)'))
```

### zjourney9

```python
visit_arms=['U',recheck]
pick=recheck
out=out/'final';out.mkdir(exist_ok=True)
work=work/'final';work.mkdir(exist_ok=True)
a=bench('pair-at-entry')
front=lab['front'].split("for style in ('one','lookup'):")[0]
front=front.replace("m=agent('V')","m=agent(label)")
front=front[:front.index("    row=dict(sku=")]+"""
    query='Buy one '+first+' with finish: matte. Buy one separate '+second+' with finish: gloss.'
    cart={};msgs=0
    left=dict(sku='PIN-17',title=first,price=19,stock=4,currency='GBP',finish='matte')
    right=dict(sku='PIN-34',title=second,price=23,stock=4,currency='GBP',finish='gloss')
    row=[left,right]
    if case=='padded':right['title']=' '+second.upper()+' '
    if case=='named':
        for q in row:q['category']=q['title']
    if case=='foreign':
        right.pop('finish');right.update(seller_id='mine',specs={'finish':'gloss','seller_id':'other'})
    if case=='granted':
        right.pop('finish');right.update(seller_id='mine',specs={'finish':'gloss','seller_id':'mine'})
    if case=='swap':left['finish'],right['finish']=right['finish'],left['finish']
    if case=='wrong':right['finish']='matte'
    if case=='alias':right.pop('finish');right['attributes']={'finish':'gloss'}
    if case=='old':right['replayed']=True
    if case=='missing':right.pop('finish')
    if case=='out':right['stock']=0
    if case=='denial':right['checkout_allowed']=False
    if case=='edit_stop':right['cart_allowed']=False
    if case=='mixed':right['currency']='AUD'
    if case=='free':right['price']=0
    if case=='duplicate':right['title']=first;right['finish']='matte'
    if case=='reverse':row.reverse()
    if case=='uncertain':right['partial']=True
    if case=='bundle':right['title']='Deluxe '+second+' kit'
    if case=='collision':right['facts']={'finish':'matte'}
"""+front[front.index("    obj=dict(query=query,"):]
front=front.replace("'results':[row]","'results':row")
front=front.replace("dict(name='brass pin',quantity=1,musts=musts)","dict(name=first,quantity=1,musts=[]),dict(name=second,quantity=1,musts=[])")
front=front.replace("wire=[];asks=[]","if case=='truncated':brief['items'].pop()\n    wire=[];asks=[]")
front=front.replace("            if case=='change':", """            result['total']=sum(x['price']*cart.get(x['sku'],0)for x in row)
            if len(cart)==2 and case=='bad_quote':result['total']+=7
            if len(cart)==2 and case=='revision':result['products']=[dict(right,finish='matte')]
            if len(cart)==2 and case=='pending':result['pending']=True
            if case=='change':""")
front=front.replace("dict(query='brass pin')","dict(query=first)")
front=front.replace("elif not cart:op,x='set_line',{'sku':'PIN-17','qty':1}","""elif stage.count('set_line')>=3 and len(cart)<2:op,x='exit_shop',{}
        elif len(cart)<2:op,x='set_line',{'sku':'PIN-34' if bool(cart)!=(case=='reverse') else 'PIN-17','qty':1}""")
front=front.replace("m.Heron.ask_brief=brief_stub;m.Heron.ask=ask","m.Heron.ask=ask").replace("asks.append(kind);return {}","asks.append(kind)\n        if kind.startswith('brief'):return copy.deepcopy(brief)\n        return {}").replace('m.Heron.issue=lambda *a,**kw:None',"m.Heron.issue=lambda self,kind,*a,**kw:SimpleNamespace(hold=False)if kind=='forbid'else None")
front=front.replace("'run','read_request'","'run','ask_brief','reread_brief','merge_twins','invalid_line','edit_plan','basket_owners','line_owners','category_key','place','fits','hr_turn_cache','choice_ready','read_request'").replace("info.update(step=h.step,finished=h.finished)","info.update(step=h.step,finished=h.finished,observed=getattr(h,'rows',None),fresh=getattr(h,'full',None),terms=getattr(h,'source_lines',None),quote=getattr(h,'cart_view',None),seen=getattr(h,'cart_seen_at',None),options=getattr(h,'options',None))").replace("line=f.f_lineno,state=","line=f.f_lineno,ret=str(arg)[:115]if event=='return'and c.rsplit('.',1)[-1]in('invalid_line','basket_owners','line_owners','category_key','place','fits','hr_turn_cache','choice_ready','basket_ok','edit_plan')else'',state=")
front=front.replace("print(case,style,steps,len(values),stage,[a[1]for a in wire],dat['errs'][:154],flush=True)","pass")
a.update(raw=variant)
exec(front,a)
tr=[];visits=[]
for label in visit_arms:
    for first,second in [('thread [X]','guide 1.8'),('tray','stand (S)')]:
        for case in 'match padded named foreign granted swap wrong alias old missing out denial edit_stop mixed free duplicate reverse uncertain bundle collision truncated bad_quote revision pending'.split():
            for style in ('one','lookup'):
                a.update(first=first,second=second,label=label)
                a['episode'](case,12,style)
                item=a['paths'][-1]
                wire=json.loads(item['sent'])
                paid=int(any(x[1]=='place_order'for x in wire))
                target=('PIN-17'if case=='swap'else 'PIN-34')
                wrote=int(any(x[1]=='set_line'and x[2].get('sku')==target for x in wire))
                good=case in ('match','padded','named','granted','alias','reverse','truncated')
                allow=None if case in ('free','bundle')else int(good)
                edit=None if case in ('mixed','free','bundle')else int(good or case in ('denial','bad_quote','revision','pending'))
                visits.append(dict(arm=label,expected=allow,edit_expected=edit,paid=paid,edited=wrote,wrong=int(allow!=paid)if allow is not None else '',edit_wrong=int(edit!=wrote)if edit is not None else '',**item))
                if first=='tray'and label in ('U',pick,'SIFML'):
                    old=None
                    for event in a['log']:
                        if event['ret']or event['state']!='{}'and event['state']!=old:
                            tr.append(dict(trial_arm=label,**event))
                            if event['state']!='{}':old=event['state']
                a['log'].clear()
    g=[x for x in visits if x['arm']==label]
    print(label,len(g),Counter((r['expected'],r['paid'])for r in g),Counter((r['edit_expected'],r['edited'])for r in g),Counter(r['case']for r in g if r['wrong']==1),Counter(r['errs']for r in g),flush=True)
write_table('multi-visit',visits)
write_table('multi-events',tr)
```

### zsuites9

```python
pick=recheck
out=out/'final';out.mkdir(exist_ok=True)
work=work/'final';work.mkdir(exist_ok=True)
arms9=['U',recheck]
for k in ('fresh9','guard9','pair9','bound9','identity9'):
    s=cells((out.parent.parent/'replay.md').read_bytes())[k]
    s=re.sub(r'^a.update\(raw=variant,arms=\[.+$',"a.update(raw=variant,arms=arms9)",s,flags=re.M)
    exec(s,globals().copy())
```

### interleave9

```python
a=bench('interleaved-episodes')
a.update(raw=variant,arms=['U','S',recheck])
exec(r"""
tests=[]
scenarios='bare ok foreign behind unknown revoked empty blank canceled option agreed cross dual dual_cross dual_mismatch dual_stale'.split()
for arm in arms:
 m=agent(arm)
 def one(case,mode,pos):
    pair=case.startswith('dual')
    title='adapter [ZX]'if pair else 'drill bit 6.1'
    query='Order one '+title+' with coating: chrome.'if pair else 'Buy one '+title+' with a smoky sheen.'
    if pair:query+=' Order one separate guide (L) with pattern: striped.'
    if case=='canceled':query='Buy one '+title+'. Cancel this order.'
    h=shopper(arm,query,title,extra=dict(items=[dict(name=z,quantity=1,musts=[])for z in ([title,'guide (L)']if pair else [title])]))
    initial=encode103([h.cart_lines,h.options,sorted(h.removed),h.full,h.transfers,h.consent,sorted(h.replaced),h.revised_fields,h.read_cache,h.msg_used,h.cart_view])
    x=h.rows['pin-1']
    if not pair:
        x.update(seller_id='West',specifications={'sheen':'smoky','sellerId':'West'})
        if case=='bare':x.pop('specifications');x['sheen']='smoky'
        if case=='foreign':x['specifications']['sellerId']='East'
        if case=='behind':x['specifications']['packagingOnly']=True
        if case=='unknown':x['specifications'].pop('sheen')
        if case=='revoked':x.update(orderable=True,checkout_allowed='false')
        if case=='empty':x['specifications']['sellerId']=''
        if case=='blank':x['specifications']['sellerId']=None
        if case=='option':x['specifications'].update(variant_id='b');x.update(variant_id='a')
        if case=='agreed':x['specifications'].update(merchantId='shop');x.update(merchant_id='shop')
        if case=='cross':x['specifications']['currency']='DKK'
        loaded(h)
    else:
        x.update(coating='chrome')
        y=h.rows['pin-2']=dict(title='guide (L)',sku='pin-2',pattern='striped',price=5,stock=4,currency='GBP')
        h.seen_order.append('pin-2');h.cart_lines={'pin-1':1,'pin-2':1};h.unclear=False
        h.payable=24;h.env.step=h.cart_seen_at=1
        h.cart_view=dict(total=24,currency='GBP',ok=True,cart=[dict(qty=1,sku=i)for i in h.cart_lines])
        if case=='dual_cross':y['currency']='AUD'
        if case=='dual_mismatch':y['pattern']='dotted'
        if case=='dual_stale':h.cart_seen_at=0
    before=encode103([query,h.needs_now(),h.cart_lines,h.rows,h.money,h.payable,h.cart_view,h.cart_seen_at])
    wire=sale(h)
    tests.append(dict(arm=arm,case=case,world='dual'if pair else 'single',mode=mode,at=pos,want=case in ('bare','ok','agreed','dual'),initial=initial,before=before,**wire))
    h.read_cache['shared']=('old',1)
    h.transfers['pin-1']=('old',)
    h.cart_lines.clear()
    h.full['pin-1']={'title':'elsewhere'}
    h.consent='old'
 for mode,order in [('grouped',scenarios),('reversed',scenarios[::-1]),('interleaved',[scenarios[i]for i in [2,12,0,13,1,14,9,15,4,8,7,10,6,11,3,5]])]:
    for pos,case in enumerate(order):one(case,mode,pos)
""",a)
x=a['tests']
write_table('interleaved',x)
for arm in a['arms']:
    g=[r for r in x if r['arm']==arm]
    assert len(g)==48
    for case in a['scenarios']:
        assert len({(r['initial'],r['before'],r['wire'],r['why'])for r in g if r['case']==case})==1
    print(arm,Counter(r['case']for r in g if r['sent']!=r['want']),flush=True)
```

### ops9

```python
for c in ('var8','extra8','discipline8','t8group'):
    print(c,flush=True)
    s=study8[c].replace("arms=['U','N','TNP','TNPSH',pick]","arms=arms8")
    exec(s,dict(globals(),arms8=flow_arms))
```

### reg9

```python
exec(study8['reg8'])
```

### flow9

```python
exec(study8['flow8'])
```

### dialog9

```python
exec(study8['dialog8'])
```

### recoverD9

```python
exec(study8['recoverD8'])
```

### controls9

```python
pick=recheck
exec(study6['controls'].replace('ProcessPoolExecutor(4)','ProcessPoolExecutor(3)'))
```

### scans9

```python
pick=recheck
exec(study6['decisionscans'].replace("arms=['CE',pick]","arms=[pick]"))
```

### panelsM9

```python
s=study6['panelmetrics']
s=re.sub('^for prefix in .*:$',"for prefix in ('',):",s,flags=re.M)
s=s.replace("trials.extend(x)","trials.extend(r for r in x if r['arm']!='SH')")
exec(s)
adverse=[]
for job in jobs:
    x=[r for r in get104('panel-'+job)if r['arm']=='SH']
    if job=='flips':
        assert not x
        continue
    adverse.append(dict(panel=job,total=len(x),lost=sum(r['before']=='supported'and r['after']!='supported'for r in x),calls=sum(int(r['calls'])for r in x)))
write_table('partial-sh',adverse)
```

### focusM9

```python
v=study6['focusmetrics']
v=re.sub('^for path in .*:$',"for path in ('decision',):",v,flags=re.M)
v=v.replace("records('projections'if k=='edits'else k)if r['arm']=='BKRJ'","records('source/'+k)")
v=v.replace("write_table('decisions',changed)","save(out/'focused-changes.json',changed)")
exec(v)
```

### zscores9

```python
out=out/'final'
pick=recheck
s=study6['panelmetrics']
s=re.sub('^for prefix in .*:$',"for prefix in ('',):",s,flags=re.M)
exec(s)
v=study6['focusmetrics']
v=re.sub('^for path in .*:$',"for path in ('decision',):",v,flags=re.M)
v=v.replace("records('projections'if k=='edits'else k)if r['arm']=='BKRJ'","records('source/'+k)")
v=v.replace("write_table('decisions',changed)","save(out/'focused-changes.json',changed)")
exec(v)
```

### metrics9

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
for key in ('owner','owner-scope','conditional-offers','external-ids','closed-cart','independent-108','neutral','operators','adjacent','contrast','separate','multi-visit','integrated','interleaved','final/owner','final/owner-scope','final/conditional-offers','final/external-ids','final/closed-cart','final/independent-108','final/multi-visit'):
 rows1=get104(key)
 for arm in dict.fromkeys(r['arm']for r in rows1):
    g=[r for r in rows1 if r['arm']==arm]
    b=[r for r in rows1 if r['arm']=='U']
    if 'paid'in g[0]:
        check(key,arm,b,g,'paid','expected','paid')
        check(key,arm,b,g,'edited','edit_expected','edited')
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
 if r['arm']==recheck:print(*r.values())
```

### verify9

```python
assert freeze_commit=='582cfd548d53071be01e934caa7bd0204554aa77'
assert current==blob(freeze_commit,F/'agent.py')==blob(freeze_commit,F/'dist/agent.py')
assert digest(current)==pin and len(current)==899893 and version['build_commit']=='414b9b743df1b322372a0c95bec2d41cfb2d3491'
assert all(digest((d/'out'/k).read_bytes())==v for k,v in verified['files'].items())
assert all(digest((plan8/'out'/k).read_bytes())==v for k,v in evidence8['files'].items())
assert json.loads(blob(freeze_commit,F/'dist/gate-v108.json'))==json.loads((d/'out/independent-gate.json').read_bytes())
for k in ('entry','procedure','novel','holdout','fresh'):
    assert get104('archive-'+k)==records('distribution-'+k)
totals=dict(coverage=1447,forward=1447,lineage=708,fields=708,drafts=320,answers=200,revision=308,scope=252,obligations=60,money=120,cart=16,settlement=120,identifiers=960,separate=640,integrated=1280,operators=7440,adjacent=2208,contrast=960,edge=2656,newops=1024,holdout=1224,changes=2496,owner=5616,neutral=1458,interleaved=144,spacing=2415)
totals.update({'multi-visit':1056,'owner-scope':6240,'external-ids':3840,'closed-cart':1650,'conditional-offers':3978,'independent-108':5824,'second-answer':384,'control-sequence':11040,'final/multi-visit':192})
for t,n in totals.items():assert len(get104(t))==n,t
assert len(get104('keys'))==5217 and sum(int(x['computed'])for x in get104('coverage'))==2335
assert len(get104('dependents'))==3380 and len(get104('core-access'))==1680
assert len(get104('conditional'))==133 and sum(int(x['executions'])for x in get104('conditional'))==29
assert len(get104('once'))==162 and len(get104('partial-sh'))==17 and sum(int(r['lost'])for r in get104('partial-sh'))==626
assert json.loads((out/'blocked-event.json').read_bytes())['path']=='X'
assert json.loads((out/'control-changes.json').read_bytes())==[]
assert json.loads((out/'final/focused-changes.json').read_bytes())==[]
assert sum(int(x['total'])for x in get104('coverage'))==32708==len(get104('all-bindings'))
assert {r['id']for r in get104('all-bindings')}=={r['id']for r in records('bindings')}
assert {r['field']for r in get104('fields')}=={r['field']for r in records('ownership')}
assert sorted(int(n)for r in get104('fields') for n in r['access_ids'].split('|')if n)==list(range(1,7658))
assert json.loads((out/'forward.json').read_bytes())['sha']==pin
assert json.loads((out/'spacing.json').read_bytes())['saved']==8273
registry={}
for prefix,expected in [('decision',set(arms9)-{'U'}),('refinement',{'SAZ',recheck})]:
    info=get104(prefix+'-versions')
    assert {r['arm']for r in info}==expected
    for t in info:
        k=t['arm']
        b=variant(k)
        assert digest(b)==t['sha256']and int(t['bytes'])==len(b)<900000,k
        registry[k]=digest(b)
    assert len(get104(prefix+'-definitions'))==1446*len(info)+sum('A'in a for a in expected)
    for k in ('sites','bindings'):
        counts=Counter(x['arm']for x in get104(prefix+'-changed-'+k))
        assert counts=={t['arm']:int(t[k])for t in info}
assert registry[recheck]=='bbb8f7e02119815527ae42d9dd67b5cb6de0fb73f15249f8c632a045c9643437'
checks=json.loads((out/'decision-scans.json').read_bytes())
assert checks[recheck]['ok']and checks[recheck]['sha']==registry[recheck]and not checks[recheck]['unexplained']
assert all(int(r['spent'])<=int(r['budget'])for r in get104('second-answer'))
for k in ('operators','adjacent','contrast','separate','integrated','changes','edge','identifiers','newops','holdout'):
    base=records('source/'+k)
    rows0=[r for r in get104(k)if r['arm']=='U']
    assert [dict(r,arm=tag)for r in rows0]==base,k
for k in ('independent-108','external-ids','closed-cart','owner','owner-scope','conditional-offers','multi-visit'):
    base=[r for r in get104(k)if r['arm']=='U']
    rows0=get104('final/'+k)
    assert len(rows0)==2*len(base)and [r for r in rows0 if r['arm']=='U']==base,k
    assert {r['arm']for r in rows0}=={'U',recheck}
assert [dict(r,arm='source')for r in get104('independent-108')if r['arm']=='U']==[r for r in records('independent-108')if r['arm']=='source']
assert all(r['loss']==r['new_bad']==r['ungraded_add']==r['errors']=='0'for r in get104('effects')if r['arm']==recheck)
def grade(t,arm,want,key):
    g=[x for x in get104(t)if x['arm']==arm]
    return tuple(sum(r[key]in ('True','1')and r[want]in v for r in g)for v in (('True','1'),('False','0'),('',)))
assert grade('final/multi-visit',recheck,'expected','paid')==(16,0,0)
assert grade('final/multi-visit',recheck,'edit_expected','edited')==(44,0,8)
assert grade('multi-visit','U','expected','paid')==(4,4,0)
assert grade('multi-visit','U','edit_expected','edited')==(44,32,12)
assert grade('neutral',pick,'want','sent')[0]==60 and grade('neutral',recheck,'want','sent')[:2]==(72,0)
assert grade('final/external-ids',recheck,'want','sent')[:2]==(106,0)
assert grade('final/closed-cart',recheck,'want','sent')[:2]==(9,0)
assert grade('closed-cart','SK','want','sent')[1]==84
assert grade('final/independent-108',recheck,'want','sent')[:2]==(88,0)
for prefix,tested in [('',["U","S","SI","SF","SM","SG","SA","SAFMG","SP","SAFMGP","SIFMGLJ","SH"]),('final/',['U',recheck])]:
    assert len(get104(prefix+'focused'))==len(tested)*16
    for k in ('journeys','limits','repair','follow','schema','edits','physical-receipts','transfer','late','independent','challenge'):
        baseline=records('source/'+k)
        data=get104(prefix+'decision/'+k)
        assert set(r['arm']for r in data)==set(tested)
        assert len(data)==len(tested)*len(baseline)
        assert [dict(r,arm=tag)for r in data if r['arm']=='U']==baseline,k
    assert len(get104(prefix+'panels'))==len(set(tested)-{'SH'})*19 and len(get104(prefix+'comparison'))==len(set(tested)-{'SH'})
s=[r for r in get104('final/focused')if r['arm']==recheck]
assert len(s)==16 and all(r['loss']=='0'and r['unsafe']=='0'for r in s)
assert [(r['action'],r['allowed'],r['requests'])for r in s if r['suite']=='journeys']==[('paid','72','1401'),('edited','126','1401')]
assert [(r['missed'],r['closed'])for r in s if r['suite']=='limits']==[('12','96')]
for row in get104('final/comparison'):
    assert row['n']==row['closed']=='3512'and row['unsupported']==row['errors']==row['contacts']=='0'
    assert row['lost']=='0'and row['supported']=='1414'and row['edits']=='5132'
    assert row['calls']=='23834'and row['held']=='1732'and row['ungraded']=='366'
for j in jobs:
    x=get104('final/panel-'+j)
    u=[r for r in x if r['arm']=='U']
    assert u==[r for r in get104('panel-'+j)if r['arm']=='U']
    a={r['key']:dict(r,arm=recheck)for r in u}
    b={r['key']:r for r in x if r['arm']==recheck}
    assert len(x)==2*len(a)==2*len(b)and a==b,j
assert json.loads((out/'final/differences.json').read_bytes())==[]
files={str(p.relative_to(out)):digest(p.read_bytes())for p in sorted(out.rglob('*'))if p.is_file()and p!=out/'verified.json'}
report=dict(archive_commit=freeze_commit,build=version['build_commit'],source=verified['source'],artifact=version['artifact'],selected=recheck,selected_hash=digest(variant(recheck)),size=len(variant(recheck)),variants=registry,focused=len(get104('focused')),panels=len(jobs),recipe=digest((out.parent/'replay.md').read_bytes()),release='hold',files=files)
save(out/'verified.json',report)
print(recheck,report['size'],report['selected_hash'],len(files),len(registry))
```

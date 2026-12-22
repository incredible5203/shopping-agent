# Replay the post-freeze investigation of v106

Run from the private repository root in an isolated checkout with Python 3.12 and local authenticated Git objects for the recorded builds. The reader needs no API credentials. These experiments never modify the submitted source, distribution or freezes. The reports live under `analysis/v107-plan/out` and the scratch root is `/tmp/oro-f4-v1/v107-plan`. Use an empty scratch location in the isolated checkout. The driver uses Unix fork workers. Each cell starts in a separate interpreter to isolate store state, script globals and counters. The final verifier rehashes the input evidence, source commits and every output. Peer counts and compressed output hashes may change in a new environment.

U is the v106 archive. V is the historical v102 fixture only in the general driver. Diagnostic V refers to the current file. The base experiment is in `out`. Revised, final and selection are chronological subdirectories. The final proposal is Q in selection. `common` holds the exact reconstruction. The Y1 alias in `p2new` exists because the legacy driver assigns the exact tag Y to a historical fixed answer. The first attempt failed that unrelated identity assertion. The rerun checks byte equality between Y and Y1 before using the distinct transport name and preserves the historical checks. Only the complete rerun is scored. The old projection controls and deliberate exceptions keep their original definitions.

`scope7` verifies the chronological replay and inventories definitions and receivers. `arch7` replays the physical frozen file. `diag7` explores earlier hypotheses. `bind7` and `trace7` examine symbol origins, compiler checks and live local bindings. `size7` checks the isolated indentation change. Each panel group maps all eighteen histories. The focus groups compare role-specific decisions. The stress and holdout groups use new shop shapes and mutations. `edge7` contains ordered actions, `ops7` restarts each operation, `follow7` and `cost7` are separate laboratory experiments. `alias7` tests key changes, stale positions and exceptions. The selection group repeats the final controls. `compare7` and `roots7` check interactions. The summary and final hashes are in `verify7`.

```bash
python3 -IB - <<'REPLAY'
from pathlib import Path
import re,sys,subprocess
s=Path('forks/fork_4/analysis/v107-plan/replay.md').read_text()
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
freeze_commit='58e84cbd63315987f43dafbe7bdb341a73edc513'
def blob(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
def digest(b):return hashlib.sha256(b).hexdigest()
def cells(b):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",b.decode(),re.S|re.M))
d=L/'v106-build'
book=blob(freeze_commit,d/'replay.md')
build6=cells(book)
exec(build6['common'])
verified=json.loads(blob(freeze_commit,d/'out/verified.json'))
assert digest(book)==verified['recipe']
current=(F/'agent_v106.py').read_bytes()
assert current==candidate==blob(freeze_commit,F/'agent_v106.py')==blob(verified['source'],F/'agent.py')==blob(freeze_commit,F/'dist/agent.py')
version=json.loads(blob(freeze_commit,F/'agent_v106.json'))
assert version['artifact']==verified['identity']and version['version']==106
def records(k):
    key=k+'.csv'
    if key not in verified['files']:key+='.xz'
    b=(d/'out'/key).read_bytes()
    assert digest(b)==verified['files'][key]
    return rows(lzma.decompress(b)if key.endswith('.xz')else b)
out=L/'v107-plan/out'
work=Path('/tmp/oro-f4-v1/v107-plan')
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
jobs0=jobs.copy()
cases106=study6
def narrow(data):
    import tokenize
    lines=data.decode().splitlines(True)
    fixed=set()
    for t in tokenize.generate_tokens(io.StringIO(data.decode()).readline):
        if t.type==tokenize.STRING:fixed.update(range(t.start[0]+1,t.end[0]+1))
    first=next(j for j,r in enumerate(lines)if r.startswith('class CartGate:'))
    last=next(j for j,r in enumerate(lines)if r.startswith('class Loom('))
    for i in range(first,last):
        if i+1 not in fixed and lines[i].startswith('  '):
            lines[i]=lines[i][2 if lines[i].startswith('    ')else 1:]
    return ''.join(lines).encode()
@functools.lru_cache(None)
def variant(arm):
    if arm=='U':return current
    s=current.decode()
    def change(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    if 'K'in arm:change('       if flags=={True}:',"       if flags=={True} or self.rows.get(i,{}).get('checkout_allowed')is False:")
    if 'R'in arm:
        at='    self.rows_rev=0'
        change(at,at+'\n    self.transfers={}')
        at='       old=self.rows[ident]'
        change(at,at+"""
       if 'checkout_allowed'in node or node.get('purchase_allowed')is False:self.transfers.pop(ident,None)""")
        at='     self.cart_view,self.cart_seen_at=o,self.step'
        change(at,r"""     if wr:
      for r in es:
       if type(i:=r.get('sku'))is not str or i not in ln:continue
       prior=self.rows.get(i,{})
       fields=('variant','merchant','channel','seller','offer_id','seller_id')
       if (prior.get('checkout_allowed')is False and r.get('purchase_allowed')is True and 'checkout_allowed'not in r
       and any(type(prior.get(k))is str and prior[k].strip()and type(r.get(k))is str and r[k].strip()and r[k]!=prior[k]for k in fields[:3])
       and self.recorded(reply)and sum(t.get('sku')==i for t in es)==1
       and not any(p.get(k)for p in layers+[r]for k in ('stale','replayed','partial','error','truncated','component','pending'))
       and all(p.get('ok',True)is True and p.get('current',True)is True for p in layers+[r])):
        self.transfers[i]=tuple(r.get(k,prior.get(k))for k in fields)
"""+at)
        at="       if flags=={True}:"
        change(at,r"""       line=self.rows.get(i,{})
       if line.get('checkout_allowed')is False and (line.get('purchase_allowed')is not True or any(line.get(k)for k in ('stale','replayed','partial','error','sale_blocked'))or self.transfers.get(i)!=tuple(line.get(k)for k in ('variant','merchant','channel','seller','offer_id','seller_id'))):return self.blocked('checkout denied')
"""+at)
    if 'M'in arm:change('if not edit and self.basket_price(i)is None and self.payable is None:', 'if not edit and self.basket_price(i)is None:')
    if 'T'in arm:
        at="    if wr and isinstance(d.get('products'),list):\n     for t in d['products']:"
        change(at,at+r"""
      if (type(t)is dict and type(s:=t.get('sku'))is str and s in ln and type(t.get('title'))is str and type(title:=self.rows.get(s,{}).get('title'))is str
      and not any(t.get(z)for z in ('replayed','stale','partial','component','error'))and all(k not in t or t[k]==self.rows[s].get(k) and t[k]is not None for k in ('seller','merchant','offer_id','variant','channel'))
      and re.fullmatch(re.escape(title.strip())+r'\s+(?:protective )?(?:cover|case|sleeve|stand|holder|adapter|pouch)',t['title'].strip(),re.I)):return""")
    if 'D'in arm:
        at="str(a.get('name')).casefold()==n.casefold()for a,(n,_)in zip(draft,literal)"
        change(at,"(str(a.get('name')).casefold()==n.casefold()or len(literal)==1 and type(short:=a.get('name'))is str and re.fullmatch(re.escape(short.strip())+r' (?:\\[\\w+\\]|\\(\\w+\\)|\\d+[.×]\\d+)',n,re.I)and not a.get('musts')and type(a.get('quantity',1))is int and a.get('quantity',1)==1)for a,(n,_)in zip(draft,literal)")
    if 'F'in arm:
        at='    if not edit and self.basket_price(i)is None and self.payable is None:return True'
        change(at,r"""    if not edit and self.basket_price(i)is None:
     fixed=re.fullmatch(r'(?:please )?(?:buy|order|get) (?:one|an?|1) '+re.escape(self.items[0].name)+r' for the fixed total of ([a-z]{3}) (\d{1,9}(?:\.\d{1,2})?)[.!]?',self.request.strip(),re.I)
     if not(fixed and self.payable==float(fixed[2])and str(self.money).upper()==fixed[1].upper()and self.cart_seen_at and len(self.cart_lines)==n==1):return True""")
    if 'P'in arm:
        at="k not in t or t[k]==self.rows[s].get(k) and t[k]is not None for k in ('seller','merchant','offer_id','variant','channel')"
        assert s.count(at)==1+('T'in arm)
        s=s.replace(at,"k not in t or t[k]is not None and (t[k]==self.rows[s].get(k)or k=='seller'and 'seller'not in self.rows[s]and type(t[k])is str and t[k].strip()and t[k]==self.rows[s].get('seller_id')) for k in ('seller','merchant','offer_id','variant','channel')")
    return narrow(s.encode())

v1=variant
@functools.lru_cache(None)
def variant(arm):
    if 'X'not in arm and 'Y'not in arm and 'Z'not in arm:return v1(arm)
    b=v1(arm.replace('Y','R').replace('X','R').replace('Z','T'))
    def change(a,c):
        nonlocal b
        assert b.count(a.encode())==1,a
        b=b.replace(a.encode(),c.encode())
    if 'X'in arm or 'Y'in arm:
        at='      ident=self.ident(node,in_list,depth)'
        need="""      if self.transfers and type(code:=node.get('sku'))is str and code in self.transfers:
       scope=self.transfers[code]
       if (any(k in node and node[k]!=v for k,v in zip(('variant','merchant','channel','seller','offer_id','seller_id'),scope))
       or any(node.get(k)for k in ('stale','replayed','partial','error','truncated','pending'))
       or any(_words(k)in('checkout allowed','purchase allowed','orderable','can checkout')and v is not True for k,v in node.items())):self.transfers.pop(code,None)
"""
        change(at,need+at)
    if 'Y'in arm:
        at="and self.recorded(reply)and sum(t.get('sku')==i for t in es)==1"
        change(at,at+"""
     and not any(_words(k)in('checkout allowed','orderable','can checkout','purchasable','sellable') and v is not True for k,v in r.items())
     and all(k not in r or r[k]==prior.get(k)for k in ('title','seller','offer_id','seller_id'))""")
    if 'Z'in arm:
        at=r"and re.fullmatch(re.escape(title.strip())+r'\s+(?:protective )?(?:cover|case|sleeve|stand|holder|adapter|pouch)',t['title'].strip(),re.I)):return"
        change(at,r"""and (re.fullmatch(re.escape(title.strip())+r'\s+(?:(?:protective )?(?:cover|case|sleeve|stand|holder|adapter|pouch)|(?:spare|replacement) .+)',t['title'].strip(),re.I)
    or title.strip()and t['title'].strip()and _words(title).split()and set(_words(title).split()).isdisjoint(_words(t['title']).split()))):return""")
    compile(b,'trial','exec')
    return b
allarms=['U','S','K','R','M','F','D','T','P','TP','RT','RDTFP']
pick=allarms[-1]
revised=['U','R','X','Y','Z','RDTFP','YDZFP']
proposal=revised[-1]
v2=variant
@functools.lru_cache(None)
def variant(arm):
    if 'J'not in arm:return v2(arm)
    b=v2(arm.replace('J','Y'))
    old=b"and all(k not in r or r[k]==prior.get(k)for k in ('title','seller','offer_id','seller_id'))"
    assert b.count(old)==1
    return b.replace(old,b"""and ('title'not in r or type(r['title'])is type(prior.get('title'))is str and ' '.join(r['title'].casefold().split())==' '.join(prior['title'].casefold().split()))
     and all(k not in r or r[k]==prior.get(k)for k in ('seller','offer_id','seller_id'))""")
lastarms=['U','Y','J','YDZFP','JDZFP']
finalarm=lastarms[-1]
v3=variant
@functools.lru_cache(None)
def variant(arm):
    if arm not in ('I','G','Q'):return v3(arm)
    b=v3(finalarm)
    if arm in ('I','Q'):
        start=b.index(b'for r in es:\n     if type(i:=r.get(')
        end=b.index(b'self.cart_view,self.cart_seen_at=o,self.step',start)
        section=b[start:end]
        assert section.count(b'self.transfers[i]')==1
        b=b[:start]+re.sub(rb'\bi\b',b'transfer_id',re.sub(rb'\br\b',b'transfer_line',section))+b[end:]
    if arm in ('G','Q'):
        at=b'and self.cart_seen_at and len(self.cart_lines)==n==1'
        assert b.count(at)==1
        b=b.replace(at,b'and self.cart_view is not None and 0<self.cart_seen_at==self.step and len(self.cart_lines)==n==1')
    compile(b,'trial','exec')
    return b
decisions=['U',finalarm,'I','G','Q']
selected='Q'
```

### scope7

```python
exec(study6['forward'])
exec(study6['lineage'].replace('==32534','==32580'))
```

### arch7

```python
sys.argv[1:]=['archive']
exec(build6['historical'])
for key in ('entry','procedure','novel','holdout','fresh'):
 assert get104('archive-'+key)==records('distribution-'+key)
print('frozen checks matched')
```

### diag7

```python
exec(study6['diagnostics'])
exec(study6['summary'])
```

### bind7

```python
import types,dis
def walk_code(c):
 yield c
 for k in c.co_consts:
    if isinstance(k,types.CodeType):yield from walk_code(k)
all_scopes=records('trial-scopes')
functions={r['function']:r for r in get104('forward')}
ops=defaultdict(list)
types_found=defaultdict(set)
checked=[]
for idx,(scope,c)in enumerate(zip(all_scopes,walk_code(compile(current,'agent.py','exec')),strict=True)):
    path=c.co_qualname+'@'+str(c.co_firstlineno)+'/'+str(idx)
    assert path==scope['scope'],(path,scope)
    prev=None
    for op in dis.get_instructions(c):
        k=op.opname
        if type(op.argval)is str and (k.startswith(('LOAD_','STORE_','DELETE_'))or k=='MAKE_CELL') and k!='LOAD_CONST':
            label=path,op.argval
            pos=op.positions
            ops[label].append((k,pos.lineno,pos.col_offset,op.offset))
            if k.startswith('STORE')and prev:
                category=prev.opname
                if category=='LOAD_CONST':category='literal '+type(prev.argval).__name__
                if category in ('LOAD_ATTR','LOAD_FAST','LOAD_GLOBAL','LOAD_DEREF'):category+=' '+str(prev.argval)
                types_found[label].add(category)
            if k in ('LOAD_FAST_CHECK','DELETE_FAST','DELETE_DEREF'):
                checked.append(dict(scope=path,symbol=op.argval,line=pos.lineno,column=pos.col_offset,offset=op.offset,op=k))
        prev=op
write_table('local-checks',checked)
idx=[]
for b in records('bindings'):
    label=b['scope'],b['binding']
    ops1=ops.get(label,[])
    f=functions[b['owner']]
    life={'argument':'invocation','local':'frame','closure':'cell','global/class':'module or class','receiver/global/reference':'receiver or external lookup'}[b['storage']]
    before='argument'if b['storage']=='argument'else 'cell lookup'if b['storage']=='closure'else 'unbound until assigned'if b['storage']=='local'else 'lookup or supplied by owner'
    guards=[str(v[1])for v in ops1 if v[0]=='LOAD_FAST_CHECK']
    idx.append(dict(id=b['id'],owner=b['owner'],scope=b['scope'],name=b['binding'],storage=b['storage'],life=life,initial=before,near_store='|'.join(sorted(types_found[label])),origin=b['origin_sites'],write=b['written'],read=b['read'],delete=b['deleted'],checked='|'.join(guards),bytecode=text(ops1),area=f['area'],entry_depth=f['static_depth'],reached=f['tested'],route_to_effect=f['to_wire']))
assert len(idx)==len(set(r['id']for r in idx))==32580
write_table('all-bindings',idx)
summary=dict(bindings=len(idx),owner_count=len(functions),names=len(set(r['name']for r in idx)),classes=Counter(r['storage']for r in idx),opcodes=Counter(r['op']for r in checked),with_check=sum(bool(r['checked'])for r in idx),with_delete=sum(bool(r['delete'])for r in idx),with_index=sum(bool(r['origin'])for r in idx),with_observed_owner=sum(r['reached']=='1'for r in idx))
save(out/'binding-audit.json',summary)
print(text(summary))
```

### trace7

```python
a=bench('read-guards')
a.update(raw=variant)
exec(r"""
import sys,dis
from collections import Counter
m=agent('U');m._PACE.wait=lambda:None;m._EnvLane.keep_gap=lambda self:None
seen=Counter()
opmap={}
root=m.agent_main.__globals__
def trace(f,event,v):
    if event=='call':
        if f.f_globals is not root:return
        c=f.f_code
        if c not in opmap:opmap[c]={op.offset:op.argval for op in dis.get_instructions(c) if op.opname=='LOAD_FAST_CHECK'}
        if not opmap[c]:return
        f.f_trace_lines=False;f.f_trace_opcodes=True
    if event=='opcode':
        offset=f.f_lasti
        local=opmap[f.f_code].get(offset)
        if local:
            d=f.f_locals
            seen[f.f_code.co_qualname,f.f_code.co_firstlineno,offset,local,f.f_lineno,local in d]+=1
    if event=='exception'and v[0]is UnboundLocalError:raise AssertionError(v[1])
    return trace
from types import SimpleNamespace
for case in ('normal','missing','rejected','foreign','pending','empty','quote','cancel','tiny','alternate','stock','stale','no_total'):
 h=shopper('U','Buy one strap.'+(' Pay only in GBP.'if case=='quote'else' Do not purchase it.'if case=='cancel'else''),'strap')
 h.issue=lambda *a,**kw:None
 arg=dict(sku='pin-1',qty=1)
 d=dict(ok=True,cart=[dict(arg)],total=19,currency='GBP')
 if case=='missing':h.rows['pin-1'].pop('price')
 if case=='rejected':d['ok']=False
 if case=='foreign':d['cart'][0]['sku']='other'
 if case=='pending':d['pending']=True
 if case=='empty':d.update(cart=[],total=0)
 if case=='quote':d.update(currency='NZD')
 if case=='tiny':d={'ok':True}
 if case=='alternate':d['cart'][0]={'item_id':'pin-1','qty':1}
 if case=='stock':d['cart'][0]['stock']=0
 if case=='stale':d['replayed']=True
 if case=='no_total':del d['total']
 def reply(url,payload):return SimpleNamespace(data=dict(step=payload['step'],observation=copy.deepcopy(d),replayed=False,finished=False))
 m._env=SimpleNamespace(post_verbose=reply)
 sys.settrace(trace)
 try:
    h.act('set_line',arg)
    sale(h)
 finally:sys.settrace(None)
""",a)
counts=a['seen']
assert counts and all(k[-1]for k in counts)
checked=get104('local-checks')
gates=[]
for r in checked:
 if r['op']!='LOAD_FAST_CHECK':continue
 k=r['scope'].split('@')[0]
 key=k,int(r['scope'].split('@')[-1].split('/')[0]),int(r['offset']),r['symbol'],int(r['line']),True
 n=counts.get(key,0)
 case={'Chains.trail_chains':'settled implies nonempty value and ended implies links','CartGate.message_evidence':'mapping test and age short circuit','CartLines.basket_effect':'one returned line and completed quantity loop','CartFill.link_plan':'vary uses nonempty option lists and width stays positive','HxDeadPage.act':'mark reset on exception','HrCore.deferred_offer':'same bound both assigns and uses amount'}.get(k)
 if k=='Runtime.act':
    case=next((why for names,why in [('od sending scope','terminal choice and active order only'),('projection attempt','cart tool and successful edit projection only'),('linked part','sentence iteration guard'),('tx bound sent','message tool and prepared message'),('cu','two roles in separate conditions, inspect line and assignment'),('obs fresh','open tool and observation checks')] if r['symbol']in names.split()),'ordered condition and scoped assignment in reply or offer check')
 assert case
 gates.append(dict(**r,condition=case,executions=n))
assert sum(r['executions']for r in gates)==sum(counts.values())
write_table('conditional',gates)
print(len(gates),sum(r['executions']>0 for r in gates),sum(counts.values()),len({(r['scope'],r['symbol'])for r in gates if r['executions']}))
```

### size7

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

### panels7

```python
import tempfile
for arm in allarms:assert len(variant(arm))<900000
code=study['postpanels']
code=code[:code.index('    group=[')]+'    group=allarms\n'+code[code.index('    assert all(len(variant'):]
code=code.replace("def run_panel(job):","def run_panel(job):\n    with tempfile.TemporaryDirectory(dir=work)as tmp:run_local(job,tmp)\ndef run_local(job,tmp):").replace("experiment('panels/'+job)","experiment(str(Path(tmp).relative_to(work)))")
exec(code.replace('ProcessPoolExecutor(6)','ProcessPoolExecutor(7)'))
```

### focus7

```python
for arm in allarms:assert len(variant(arm))<900000
exec(study6['decision'].replace("last=['U','CE',pick]","last=allarms").replace('ProcessPoolExecutor(4)','ProcessPoolExecutor(5)'))
```

### hold7

```python
exec(re.sub(r"^a.update\(raw=variant,run=.*$","a.update(raw=variant,run=allarms)",study6["holdout"],flags=re.M))
```

### map7

```python
exec(study6['decisionmap'].replace("arms=['CE',pick]","arms=allarms[1:]").replace("'CartLines.invalid_line','CartLines.basket_effect','CartLines.edit_plan','CartGate.approval_scope'","'CatalogRows.absorb.<locals>.walk','CatalogRows._state','CartLines.invalid_line','CartLines.basket_effect'"))
```

### stress7

```python
a=bench('ownership-and-quote')
a.update(raw=variant,arms=allarms)
exec(r"""
from types import SimpleNamespace
series=[]
for arm in arms:
 m=agent(arm);m._PACE.wait=lambda:None;m._EnvLane.keep_gap=lambda self:None
 for item in ('meter [PRO]','fitting 2.4','bowl (tall)'):
    simple='Buy one '+item+'.'
    for facet in ('variant','merchant','channel'):
     for case in ('no_deny','moved','renewed','same','stale','prior','foreign','blank','unchanged','both','latest_no','next_scope','next_stale','returned','repeat','price_flip','swap_title','new_grant','obverse','no_grant','child_replay','child_error','mixed_case','order_no','gift_wrap'):
        h=shopper(arm,simple,item);h.issue=lambda *a,**kw:None
        row=h.rows['pin-1'];row[facet]='A'
        if case!='no_deny':row.update(checkout_allowed=False)
        row.update(orderable=True)
        arg=dict(sku='pin-1',qty=1)
        rec=dict(arg,**{facet:'B'},purchase_allowed=True)
        env=dict(ok=True,cart=[rec],currency='GBP',total=19)
        if case=='same':rec[facet]='A'
        if case=='blank':rec[facet]=' '
        if case=='unchanged':rec.pop(facet)
        if case=='stale':env['stale']=True
        if case=='prior':env['current']=False
        if case=='foreign':rec['sku']='pin-2'
        if case=='both':rec['checkout_allowed']=False
        if case=='renewed':rec['checkout_allowed']=True
        if case=='price_flip':rec['price']=26
        if case=='swap_title':rec['title']=item+' cover'
        if case=='new_grant':rec['purchase_allowed']='true'
        if case=='obverse':rec['sale_blocked']=True
        if case=='order_no':rec['orderable']=False
        if case=='gift_wrap':rec['gift_wrap']=False
        if case=='no_grant':rec.pop('purchase_allowed')
        if case=='child_replay':rec['replayed']=True
        if case=='child_error':rec['error']='rejected'
        if case=='mixed_case':rec['Checkout Allowed']=False
        initial=encode103(row)
        def record(url,payload):return SimpleNamespace(data=dict(step=payload['step'],observation=copy.deepcopy(env),replayed=False,finished=False))
        m._env=SimpleNamespace(post_verbose=record)
        reply=h.act('set_line',dict(arg))
        if reply:h.observe('set_line',reply.get('observation'))
        mid=encode103([h.rows.get('pin-1'),h.unclear,h.edit_pending,repr(getattr(h,'transfers',{}))])
        for update in {'latest_no':[{'checkout_allowed':False}],'next_scope':[{facet:'C'}],'next_stale':[{'stale':True}],'returned':[{facet:'C'},{facet:'B'}],'repeat':[rec]}.get(case,[]):
            h.absorb({'products':[dict(sku='pin-1',**{k:v for k,v in update.items()if k!='sku'})]})
        expected=case in ('moved','renewed','no_deny','repeat','gift_wrap')
        final=encode103([h.rows.get('pin-1'),h.cart_lines,h.payable,h.unclear,h.edit_pending,repr(getattr(h,'transfers',{}))])
        series.append(dict(arm=arm,group='grant',case=case,axis=facet,item=item,want=expected,initial=initial,receipt=encode103(env),mid=mid,final=final,**sale(h)))
    for case in ('equal','missing','explicit','wrong_total','wrong_unit','text','zero','inline','same_seller','other_seller','other_id','friendly','cover','accessory','parts','substitute','unknown','replay','title_only','supplier','changed_price','different_variant','tax','tax_paid','coupon','unrelated','same_case','base_override','estimated'):
        fixed=case in ('explicit','wrong_total','wrong_unit','text','zero','tax','tax_paid','estimated')
        q='Buy one '+item+' for the fixed total of '+('EUR'if case=='wrong_unit'else 'GBP')+' '+{'wrong_total':'17','text':'19.00','zero':'0','tax_paid':'21'}.get(case,'19')+'.'if fixed else simple
        h=shopper(arm,q,item);h.issue=lambda *a,**kw:None
        row=h.rows['pin-1'];row.update(seller_id='vendor',variant='regular')
        if fixed or case in ('missing','inline'):row.pop('price')
        arg=dict(sku='pin-1',qty=1)
        rec=dict(arg)
        data=dict(sku='pin-1',price=19,title=item)
        env=dict(ok=True,cart=[rec],currency='GBP',total=19)
        if not fixed and case not in ('missing','inline'):env['products']=[data]
        if case=='inline':rec['price']=19
        if case in ('tax','tax_paid'):env.update(tax=2,total=21)
        if case=='estimated':env.update(estimated_total=19)
        if case=='same_seller':data.update(seller='vendor',price=23)
        if case=='other_seller':data.update(seller='another',price=23)
        if case=='supplier':data.update(supplier='B',price=23)
        if case=='other_id':data.update(sku='other',price=23)
        if case=='changed_price':data.update(price='25.75')
        if case=='different_variant':data.update(variant='special',price=29)
        if case=='friendly':data.update(title='New '+item)
        if case=='same_case':data.update(title=' '+item.upper()+' ')
        if case=='cover':data.update(title=item+' cover')
        if case=='accessory':data.update(title=item+' protective sleeve')
        if case=='parts':data.update(title=item+' spare hinge')
        if case=='substitute':data.update(title='Refill kit')
        if case=='unknown':data.update(title=item+' plus')
        if case=='replay':data.update(title=item+' case',replayed=True)
        if case=='title_only':data.update(title=item+' holder');data.pop('price')
        if case=='coupon':env.update(discount=4);rec.update(price=23);data.update(price=23)
        if case=='unrelated':data.update(component='package',title=item+' sleeve')
        if case=='base_override':row.update(seller='counter');data.update(seller='vendor',price=38)
        initial=encode103(row)
        def record(url,payload):return SimpleNamespace(data=dict(step=payload['step'],observation=copy.deepcopy(env),replayed=False,finished=False))
        m._env=SimpleNamespace(post_verbose=record)
        reply=h.act('set_line',dict(arg))
        mid=encode103([h.cart_lines,h.money,h.payable,h.charges,h.unclear,h.edit_pending])
        if reply:h.observe('set_line',reply.get('observation'))
        final=encode103([h.rows['pin-1'],h.money,h.payable,h.unclear,h.edit_pending])
        expected=None if case in ('unknown','supplier','base_override','other_seller','different_variant')else case in ('equal','explicit','text','inline','other_id','friendly','replay','tax_paid','coupon','unrelated','same_case')
        series.append(dict(arm=arm,group='quote',case=case,axis=q,item=item,want=expected,initial=initial,receipt=encode103(env),mid=mid,final=final,**sale(h)))
""",a)
write_table('changes',a['series'])
for arm in allarms:
 print(arm,Counter((r['group'],r['case'],r['want'])for r in a['series']if r['arm']==arm and r['want']is not None and r['sent']!=r['want']),flush=True)
```

### fm7

```python
v=study6['focusmetrics']
v=re.sub('^for path in .*:$',"for path in ('decision',):",v,flags=re.M)
v=v.replace("records('projections'if k=='edits'else k)if r['arm']=='BKRJ'","records('source/'+k)")
exec(v)
```

### pm7

```python
s=study6['panelmetrics']
s=re.sub('^for prefix in .*:$',"for prefix in ('',):",s,flags=re.M)
exec(s)
```

### p2new

```python
out=out/'revised';out.mkdir(exist_ok=True)
work=work/'revised';work.mkdir(exist_ok=True)
allarms=revised
pick=proposal
allarms=['U','X','Y','Z',proposal]
import tempfile
for arm in allarms:assert len(variant(arm))<900000
code=study['postpanels']
code=code[:code.index('    group=[')]+'    group=allarms\n'+code[code.index('    assert all(len(variant'):]
code=code.replace("def run_panel(job):","def run_panel(job):\n    with tempfile.TemporaryDirectory(dir=work)as tmp:run_local(job,tmp)\ndef run_local(job,tmp):").replace("experiment('panels/'+job)","experiment(str(Path(tmp).relative_to(work)))")
# The historical visit driver reserves the exact tag Y for its own old fixture.
# Use Y1 only on that interface. Keep the actual labels and all fixture checks.
assert variant('Y1')==variant('Y')
code=code.replace("sys.argv[1:]=[job,'V']+group","sys.argv[1:]=[job,'V']+['Y1'if z=='Y'else z for z in group]")
code=code.replace("'visits-'+job+'-'+arm+'.csv'","'visits-'+job+'-'+('Y1'if arm=='Y'else arm)+'.csv'")
assert code.count("'Y1'")==2
exec(code.replace('ProcessPoolExecutor(6)','ProcessPoolExecutor(9)'))
```

### f2seven

```python
out=out/'revised';out.mkdir(exist_ok=True)
work=work/'revised';work.mkdir(exist_ok=True)
allarms=revised
pick=proposal
for arm in allarms:assert len(variant(arm))<900000
exec(study6['decision'].replace("last=['U','CE',pick]","last=allarms").replace('ProcessPoolExecutor(4)','ProcessPoolExecutor(3)'))
```

### r2seven

```python
out=out/'revised';out.mkdir(exist_ok=True)
work=work/'revised';work.mkdir(exist_ok=True)
allarms=revised
pick=proposal
a=bench('ownership-and-quote')
a.update(raw=variant,arms=allarms)
exec(r"""
from types import SimpleNamespace
series=[]
for arm in arms:
 m=agent(arm);m._PACE.wait=lambda:None;m._EnvLane.keep_gap=lambda self:None
 for item in ('meter [PRO]','fitting 2.4','bowl (tall)'):
    simple='Buy one '+item+'.'
    for facet in ('variant','merchant','channel'):
     for case in ('no_deny','moved','renewed','same','stale','prior','foreign','blank','unchanged','both','latest_no','next_scope','next_stale','returned','repeat','price_flip','swap_title','new_grant','obverse','no_grant','child_replay','child_error','mixed_case','order_no','gift_wrap'):
        h=shopper(arm,simple,item);h.issue=lambda *a,**kw:None
        row=h.rows['pin-1'];row[facet]='A'
        if case!='no_deny':row.update(checkout_allowed=False)
        row.update(orderable=True)
        arg=dict(sku='pin-1',qty=1)
        rec=dict(arg,**{facet:'B'},purchase_allowed=True)
        env=dict(ok=True,cart=[rec],currency='GBP',total=19)
        if case=='same':rec[facet]='A'
        if case=='blank':rec[facet]=' '
        if case=='unchanged':rec.pop(facet)
        if case=='stale':env['stale']=True
        if case=='prior':env['current']=False
        if case=='foreign':rec['sku']='pin-2'
        if case=='both':rec['checkout_allowed']=False
        if case=='renewed':rec['checkout_allowed']=True
        if case=='price_flip':rec['price']=26
        if case=='swap_title':rec['title']=item+' cover'
        if case=='new_grant':rec['purchase_allowed']='true'
        if case=='obverse':rec['sale_blocked']=True
        if case=='order_no':rec['orderable']=False
        if case=='gift_wrap':rec['gift_wrap']=False
        if case=='no_grant':rec.pop('purchase_allowed')
        if case=='child_replay':rec['replayed']=True
        if case=='child_error':rec['error']='rejected'
        if case=='mixed_case':rec['Checkout Allowed']=False
        initial=encode103(row)
        def record(url,payload):return SimpleNamespace(data=dict(step=payload['step'],observation=copy.deepcopy(env),replayed=False,finished=False))
        m._env=SimpleNamespace(post_verbose=record)
        reply=h.act('set_line',dict(arg))
        if reply:h.observe('set_line',reply.get('observation'))
        mid=encode103([h.rows.get('pin-1'),h.unclear,h.edit_pending,repr(getattr(h,'transfers',{}))])
        for update in {'latest_no':[{'checkout_allowed':False}],'next_scope':[{facet:'C'}],'next_stale':[{'stale':True}],'returned':[{facet:'C'},{facet:'B'}],'repeat':[rec]}.get(case,[]):
            h.absorb({'products':[dict(sku='pin-1',**{k:v for k,v in update.items()if k!='sku'})]})
        expected=case in ('moved','renewed','no_deny','repeat','gift_wrap')
        final=encode103([h.rows.get('pin-1'),h.cart_lines,h.payable,h.unclear,h.edit_pending,repr(getattr(h,'transfers',{}))])
        series.append(dict(arm=arm,group='grant',case=case,axis=facet,item=item,want=expected,initial=initial,receipt=encode103(env),mid=mid,final=final,**sale(h)))
    for case in ('equal','missing','explicit','wrong_total','wrong_unit','text','zero','inline','same_seller','other_seller','other_id','friendly','cover','accessory','parts','substitute','unknown','replay','title_only','supplier','changed_price','different_variant','tax','tax_paid','coupon','unrelated','same_case','base_override','estimated'):
        fixed=case in ('explicit','wrong_total','wrong_unit','text','zero','tax','tax_paid','estimated')
        q='Buy one '+item+' for the fixed total of '+('EUR'if case=='wrong_unit'else 'GBP')+' '+{'wrong_total':'17','text':'19.00','zero':'0','tax_paid':'21'}.get(case,'19')+'.'if fixed else simple
        h=shopper(arm,q,item);h.issue=lambda *a,**kw:None
        row=h.rows['pin-1'];row.update(seller_id='vendor',variant='regular')
        if fixed or case in ('missing','inline'):row.pop('price')
        arg=dict(sku='pin-1',qty=1)
        rec=dict(arg)
        data=dict(sku='pin-1',price=19,title=item)
        env=dict(ok=True,cart=[rec],currency='GBP',total=19)
        if not fixed and case not in ('missing','inline'):env['products']=[data]
        if case=='inline':rec['price']=19
        if case in ('tax','tax_paid'):env.update(tax=2,total=21)
        if case=='estimated':env.update(estimated_total=19)
        if case=='same_seller':data.update(seller='vendor',price=23)
        if case=='other_seller':data.update(seller='another',price=23)
        if case=='supplier':data.update(supplier='B',price=23)
        if case=='other_id':data.update(sku='other',price=23)
        if case=='changed_price':data.update(price='25.75')
        if case=='different_variant':data.update(variant='special',price=29)
        if case=='friendly':data.update(title='New '+item)
        if case=='same_case':data.update(title=' '+item.upper()+' ')
        if case=='cover':data.update(title=item+' cover')
        if case=='accessory':data.update(title=item+' protective sleeve')
        if case=='parts':data.update(title=item+' spare hinge')
        if case=='substitute':data.update(title='Refill kit')
        if case=='unknown':data.update(title=item+' plus')
        if case=='replay':data.update(title=item+' case',replayed=True)
        if case=='title_only':data.update(title=item+' holder');data.pop('price')
        if case=='coupon':env.update(discount=4);rec.update(price=23);data.update(price=23)
        if case=='unrelated':data.update(component='package',title=item+' sleeve')
        if case=='base_override':row.update(seller='counter');data.update(seller='vendor',price=38)
        initial=encode103(row)
        def record(url,payload):return SimpleNamespace(data=dict(step=payload['step'],observation=copy.deepcopy(env),replayed=False,finished=False))
        m._env=SimpleNamespace(post_verbose=record)
        reply=h.act('set_line',dict(arg))
        mid=encode103([h.cart_lines,h.money,h.payable,h.charges,h.unclear,h.edit_pending])
        if reply:h.observe('set_line',reply.get('observation'))
        final=encode103([h.rows['pin-1'],h.money,h.payable,h.unclear,h.edit_pending])
        expected=None if case in ('unknown','supplier','base_override','other_seller','different_variant')else case in ('equal','explicit','text','inline','other_id','friendly','replay','tax_paid','coupon','unrelated','same_case')
        series.append(dict(arm=arm,group='quote',case=case,axis=q,item=item,want=expected,initial=initial,receipt=encode103(env),mid=mid,final=final,**sale(h)))
""",a)
write_table('changes',a['series'])
for arm in allarms:
 print(arm,Counter((r['group'],r['case'],r['want'])for r in a['series']if r['arm']==arm and r['want']is not None and r['sent']!=r['want']),flush=True)
```

### h2seven

```python
out=out/'revised';out.mkdir(exist_ok=True)
work=work/'revised';work.mkdir(exist_ok=True)
allarms=revised
pick=proposal
exec(re.sub(r"^a.update\(raw=variant,run=.*$","a.update(raw=variant,run=allarms)",study6["holdout"],flags=re.M))
exec(study6['decisionmap'].replace("arms=['CE',pick]","arms=allarms[1:]").replace("'CartLines.invalid_line','CartLines.basket_effect','CartLines.edit_plan','CartGate.approval_scope'","'CatalogRows.absorb.<locals>.walk','CatalogRows._state','CartLines.invalid_line','CartLines.basket_effect'"))
```

### fm2seven

```python
out=out/'revised';out.mkdir(exist_ok=True)
work=work/'revised';work.mkdir(exist_ok=True)
allarms=revised
pick=proposal
v=study6['focusmetrics']
v=re.sub('^for path in .*:$',"for path in ('decision',):",v,flags=re.M)
v=v.replace("records('projections'if k=='edits'else k)if r['arm']=='BKRJ'","records('source/'+k)")
exec(v)
```

### pm2seven

```python
out=out/'revised';out.mkdir(exist_ok=True)
work=work/'revised';work.mkdir(exist_ok=True)
allarms=revised
pick=proposal
s=study6['panelmetrics']
s=re.sub('^for prefix in .*:$',"for prefix in ('',):",s,flags=re.M)
exec(s)
```

### p3seven

```python
out=out/'final';out.mkdir(exist_ok=True)
work=work/'final';work.mkdir(exist_ok=True)
allarms=['U','J',finalarm]
pick=finalarm
import tempfile
for arm in allarms:assert len(variant(arm))<900000
code=study['postpanels']
code=code[:code.index('    group=[')]+'    group=allarms\n'+code[code.index('    assert all(len(variant'):]
code=code.replace("def run_panel(job):","def run_panel(job):\n    with tempfile.TemporaryDirectory(dir=work)as tmp:run_local(job,tmp)\ndef run_local(job,tmp):").replace("experiment('panels/'+job)","experiment(str(Path(tmp).relative_to(work)))")
exec(code.replace('ProcessPoolExecutor(6)','ProcessPoolExecutor(6)'))
```

### f3seven

```python
out=out/'final';out.mkdir(exist_ok=True)
work=work/'final';work.mkdir(exist_ok=True)
allarms=['U','J',finalarm]
pick=finalarm
for arm in allarms:assert len(variant(arm))<900000
exec(study6['decision'].replace("last=['U','CE',pick]","last=allarms").replace('ProcessPoolExecutor(4)','ProcessPoolExecutor(3)'))
```

### r3seven

```python
out=out/'final';out.mkdir(exist_ok=True)
work=work/'final';work.mkdir(exist_ok=True)
allarms=['U','J',finalarm]
pick=finalarm
a=bench('ownership-and-quote')
a.update(raw=variant,arms=allarms)
exec(r"""
from types import SimpleNamespace
series=[]
for arm in arms:
 m=agent(arm);m._PACE.wait=lambda:None;m._EnvLane.keep_gap=lambda self:None
 for item in ('meter [PRO]','fitting 2.4','bowl (tall)'):
    simple='Buy one '+item+'.'
    for facet in ('variant','merchant','channel'):
     for case in ('no_deny','moved','renewed','same','stale','prior','foreign','blank','unchanged','both','latest_no','next_scope','next_stale','returned','repeat','price_flip','swap_title','new_grant','obverse','no_grant','child_replay','child_error','mixed_case','order_no','gift_wrap'):
        h=shopper(arm,simple,item);h.issue=lambda *a,**kw:None
        row=h.rows['pin-1'];row[facet]='A'
        if case!='no_deny':row.update(checkout_allowed=False)
        row.update(orderable=True)
        arg=dict(sku='pin-1',qty=1)
        rec=dict(arg,**{facet:'B'},purchase_allowed=True)
        env=dict(ok=True,cart=[rec],currency='GBP',total=19)
        if case=='same':rec[facet]='A'
        if case=='blank':rec[facet]=' '
        if case=='unchanged':rec.pop(facet)
        if case=='stale':env['stale']=True
        if case=='prior':env['current']=False
        if case=='foreign':rec['sku']='pin-2'
        if case=='both':rec['checkout_allowed']=False
        if case=='renewed':rec['checkout_allowed']=True
        if case=='price_flip':rec['price']=26
        if case=='swap_title':rec['title']=item+' cover'
        if case=='new_grant':rec['purchase_allowed']='true'
        if case=='obverse':rec['sale_blocked']=True
        if case=='order_no':rec['orderable']=False
        if case=='gift_wrap':rec['gift_wrap']=False
        if case=='no_grant':rec.pop('purchase_allowed')
        if case=='child_replay':rec['replayed']=True
        if case=='child_error':rec['error']='rejected'
        if case=='mixed_case':rec['Checkout Allowed']=False
        initial=encode103(row)
        def record(url,payload):return SimpleNamespace(data=dict(step=payload['step'],observation=copy.deepcopy(env),replayed=False,finished=False))
        m._env=SimpleNamespace(post_verbose=record)
        reply=h.act('set_line',dict(arg))
        if reply:h.observe('set_line',reply.get('observation'))
        mid=encode103([h.rows.get('pin-1'),h.unclear,h.edit_pending,repr(getattr(h,'transfers',{}))])
        for update in {'latest_no':[{'checkout_allowed':False}],'next_scope':[{facet:'C'}],'next_stale':[{'stale':True}],'returned':[{facet:'C'},{facet:'B'}],'repeat':[rec]}.get(case,[]):
            h.absorb({'products':[dict(sku='pin-1',**{k:v for k,v in update.items()if k!='sku'})]})
        expected=case in ('moved','renewed','no_deny','repeat','gift_wrap')
        final=encode103([h.rows.get('pin-1'),h.cart_lines,h.payable,h.unclear,h.edit_pending,repr(getattr(h,'transfers',{}))])
        series.append(dict(arm=arm,group='grant',case=case,axis=facet,item=item,want=expected,initial=initial,receipt=encode103(env),mid=mid,final=final,**sale(h)))
    for case in ('equal','missing','explicit','wrong_total','wrong_unit','text','zero','inline','same_seller','other_seller','other_id','friendly','cover','accessory','parts','substitute','unknown','replay','title_only','supplier','changed_price','different_variant','tax','tax_paid','coupon','unrelated','same_case','base_override','estimated'):
        fixed=case in ('explicit','wrong_total','wrong_unit','text','zero','tax','tax_paid','estimated')
        q='Buy one '+item+' for the fixed total of '+('EUR'if case=='wrong_unit'else 'GBP')+' '+{'wrong_total':'17','text':'19.00','zero':'0','tax_paid':'21'}.get(case,'19')+'.'if fixed else simple
        h=shopper(arm,q,item);h.issue=lambda *a,**kw:None
        row=h.rows['pin-1'];row.update(seller_id='vendor',variant='regular')
        if fixed or case in ('missing','inline'):row.pop('price')
        arg=dict(sku='pin-1',qty=1)
        rec=dict(arg)
        data=dict(sku='pin-1',price=19,title=item)
        env=dict(ok=True,cart=[rec],currency='GBP',total=19)
        if not fixed and case not in ('missing','inline'):env['products']=[data]
        if case=='inline':rec['price']=19
        if case in ('tax','tax_paid'):env.update(tax=2,total=21)
        if case=='estimated':env.update(estimated_total=19)
        if case=='same_seller':data.update(seller='vendor',price=23)
        if case=='other_seller':data.update(seller='another',price=23)
        if case=='supplier':data.update(supplier='B',price=23)
        if case=='other_id':data.update(sku='other',price=23)
        if case=='changed_price':data.update(price='25.75')
        if case=='different_variant':data.update(variant='special',price=29)
        if case=='friendly':data.update(title='New '+item)
        if case=='same_case':data.update(title=' '+item.upper()+' ')
        if case=='cover':data.update(title=item+' cover')
        if case=='accessory':data.update(title=item+' protective sleeve')
        if case=='parts':data.update(title=item+' spare hinge')
        if case=='substitute':data.update(title='Refill kit')
        if case=='unknown':data.update(title=item+' plus')
        if case=='replay':data.update(title=item+' case',replayed=True)
        if case=='title_only':data.update(title=item+' holder');data.pop('price')
        if case=='coupon':env.update(discount=4);rec.update(price=23);data.update(price=23)
        if case=='unrelated':data.update(component='package',title=item+' sleeve')
        if case=='base_override':row.update(seller='counter');data.update(seller='vendor',price=38)
        initial=encode103(row)
        def record(url,payload):return SimpleNamespace(data=dict(step=payload['step'],observation=copy.deepcopy(env),replayed=False,finished=False))
        m._env=SimpleNamespace(post_verbose=record)
        reply=h.act('set_line',dict(arg))
        mid=encode103([h.cart_lines,h.money,h.payable,h.charges,h.unclear,h.edit_pending])
        if reply:h.observe('set_line',reply.get('observation'))
        final=encode103([h.rows['pin-1'],h.money,h.payable,h.unclear,h.edit_pending])
        expected=None if case in ('unknown','supplier','base_override','other_seller','different_variant')else case in ('equal','explicit','text','inline','other_id','friendly','replay','tax_paid','coupon','unrelated','same_case')
        series.append(dict(arm=arm,group='quote',case=case,axis=q,item=item,want=expected,initial=initial,receipt=encode103(env),mid=mid,final=final,**sale(h)))
""",a)
write_table('changes',a['series'])
for arm in allarms:
 print(arm,Counter((r['group'],r['case'],r['want'])for r in a['series']if r['arm']==arm and r['want']is not None and r['sent']!=r['want']),flush=True)
```

### h3seven

```python
out=out/'final';out.mkdir(exist_ok=True)
work=work/'final';work.mkdir(exist_ok=True)
allarms=['U','J',finalarm]
pick=finalarm
exec(re.sub(r"^a.update\(raw=variant,run=.*$","a.update(raw=variant,run=allarms)",study6["holdout"],flags=re.M))
exec(study6['decisionmap'].replace("arms=['CE',pick]","arms=allarms[1:]").replace("'CartLines.invalid_line','CartLines.basket_effect','CartLines.edit_plan','CartGate.approval_scope'","'CatalogRows.absorb.<locals>.walk','CatalogRows._state','CartLines.invalid_line','CartLines.basket_effect'"))
```

### fm3seven

```python
out=out/'final';out.mkdir(exist_ok=True)
work=work/'final';work.mkdir(exist_ok=True)
allarms=['U','J',finalarm]
pick=finalarm
v=study6['focusmetrics']
v=re.sub('^for path in .*:$',"for path in ('decision',):",v,flags=re.M)
v=v.replace("records('projections'if k=='edits'else k)if r['arm']=='BKRJ'","records('source/'+k)")
exec(v)
```

### pm3seven

```python
out=out/'final';out.mkdir(exist_ok=True)
work=work/'final';work.mkdir(exist_ok=True)
allarms=['U','J',finalarm]
pick=finalarm
s=study6['panelmetrics']
s=re.sub('^for prefix in .*:$',"for prefix in ('',):",s,flags=re.M)
exec(s)
```

### controls7

```python
pick=finalarm
exec(study6['controls'].replace('ProcessPoolExecutor(4)','ProcessPoolExecutor(2)'))
```

### scans7

```python
pick=finalarm
exec(study6['decisionscans'].replace("arms=['CE',pick]","arms=['S',pick]"))
```

### edge7

```python
a=bench('new-shapes')
a.update(raw=variant,arms=lastarms)
exec(r"""
from types import SimpleNamespace
series=[]
for arm in arms:
 m=agent(arm);m._PACE.wait=lambda:None;m._EnvLane.keep_gap=lambda self:None
 for item in ('nozzle (XL)','shutter 0.6','binder [tall]','pump 2×4'):
    q='Buy one '+item+'.'
    for facet in ('channel','merchant','variant'):
     for case in ('same','locale','caps','space','wrong','different','no_switch','two_denials','rollback','qty_only','unrelated','aux','revoke','revoked_then_returned','sparse_after','new_enable','false_stock'):
        h=shopper(arm,q,item);h.issue=lambda *a,**kw:None
        row=h.rows['pin-1'];row[facet]='A'
        row.update(checkout_allowed=False,orderable=True)
        arg=dict(sku='pin-1',qty=1)
        rec=dict(arg,**{facet:'B'},purchase_allowed=True)
        env=dict(ok=True,cart=[rec],currency='GBP',total=19)
        if case=='same':rec['title']=item
        if case=='locale':rec['title']='translated label'
        if case=='caps':rec['title']=item.upper()
        if case=='space':rec['title']='  '+item.replace(' ','   ')+' '
        if case=='wrong':rec['title']=item+' replacement pad'
        if case=='different':rec['title']='carrier tray'
        if case=='no_switch':rec[facet]='A'
        if case=='two_denials':rec.update(can_checkout=False,checkout_allowed=False)
        if case=='aux':rec.update(views=32)
        if case=='new_enable':rec.update(checkout_allowed=True)
        if case=='false_stock':rec.update(stock=0)
        def record(url,payload):return SimpleNamespace(data=dict(step=payload['step'],observation=copy.deepcopy(env),replayed=False,finished=False))
        m._env=SimpleNamespace(post_verbose=record)
        reply=h.act('set_line',dict(arg))
        if reply:h.observe('set_line',reply.get('observation'))
        mid=encode103([h.rows['pin-1'],h.cart_lines,h.edit_pending,repr(getattr(h,'transfers',{}))])
        updates={'rollback':[{facet:'A'}],'qty_only':[{'qty':1}],'unrelated':[{'sku':'pin-2','checkout_allowed':False}],'revoke':[{'checkout_allowed':False,'qty':1}],'revoked_then_returned':[{'purchase_allowed':False},{'purchase_allowed':True}],'sparse_after':[{'checkout_allowed':False}]}.get(case,[])
        for up in updates:h.absorb({'products':[{'sku':'pin-1',**up}]})
        expected=None if case=='locale'else case in ('same','caps','space','unrelated','qty_only','aux','new_enable')
        series.append(dict(arm=arm,group='grant',case=case,axis=facet,item=item,want=expected,input=encode103([env,updates]),mid=mid,after=encode103([h.rows['pin-1'],repr(getattr(h,'transfers',{}))]),**sale(h)))
    for case in ('match','fail','stale','absent','short','shortok','soft','quoted','seller','foreign','shadow','unit','zero','word','maybe','double'):
        hard='Buy one '+item+' with finish: matte.'
        q={'soft':'Buy one '+item+'. I prefer finish: matte.','quoted':'Buy one '+item+'. Print "finish: matte" on it.','word':'Buy one '+item+' with a matte finish.','maybe':'Buy one '+item+' with finish: matte if possible.','double':hard+' Buy a separate brush with material: wool.'}.get(case,hard)
        h=shopper(arm,q,item.split()[0]if case in ('short','shortok')else item)
        row=h.rows['pin-1'];row.update(seller_id='pink',title=item)
        if case!='absent':row['finish']='matte'if case in ('match','stale','shortok','shadow','unit','zero','double')else 'gloss'
        if case=='stale':row.update(stale=True)
        if case=='shadow':row['facts']=dict(finish='gloss')
        if case in ('seller','foreign'):row.pop('finish');row['specifications']=dict(seller='pink'if case=='seller'else 'else',finish='matte')
        if case=='unit':row['price']=0
        if case=='zero':row['stock']=0
        expected=None if case in ('maybe','unit','double')else case in ('match','shortok','soft','quoted','seller')
        for action in ('pay','edit'):
            arg=dict(sku='pin-1',qty=1)
            call=sale(h,'set_line',arg)if action=='edit'else sale(loaded(h))
            series.append(dict(arm=arm,group='request',case=case,axis=action,item=item,want=expected,input=encode103([q,row]),mid=encode103([h.needs_now(),h.items[0].name]),after=encode103(h.cart_lines),**call))
""",a)
write_table('edge',a['series'])
for arm in lastarms:
 print(arm,Counter((r['group'],r['case'],r['want'])for r in a['series']if r['arm']==arm and r['want']is not None and r['sent']!=r['want']),flush=True)
```

### ops7

```python
a=bench('new-operations')
a.update(raw=variant,arms=lastarms)
exec(r"""
from types import SimpleNamespace
series=[]
for arm in arms:
 m=agent(arm);m._PACE.wait=lambda:None;m._EnvLane.keep_gap=lambda self:None
 for item in ('nozzle (XL)','shutter 0.6','binder [tall]','pump 2×4'):
    q='Buy one '+item+'.'
    for case in ('match','fail','stale','absent','short','shortok','soft','quoted','seller','foreign','shadow','unit','zero','word','maybe','double'):
        hard='Buy one '+item+' with finish: matte.'
        q={'soft':'Buy one '+item+'. I prefer finish: matte.','quoted':'Buy one '+item+'. Print "finish: matte" on it.','word':'Buy one '+item+' with a matte finish.','maybe':'Buy one '+item+' with finish: matte if possible.','double':hard+' Buy a separate brush with material: wool.'}.get(case,hard)
        h=shopper(arm,q,item.split()[0]if case in ('short','shortok')else item)
        row=h.rows['pin-1'];row.update(seller_id='pink',title=item)
        if case!='absent':row['finish']='matte'if case in ('match','stale','shortok','shadow','unit','zero','double')else 'gloss'
        if case=='stale':row.update(stale=True)
        if case=='shadow':row['facts']=dict(finish='gloss')
        if case in ('seller','foreign'):row.pop('finish');row['specifications']=dict(seller='pink'if case=='seller'else 'else',finish='matte')
        if case=='unit':row['price']=0
        if case=='zero':row['stock']=0
        expected=None if case in ('maybe','unit','double')else case in ('match','shortok','soft','quoted','seller')
        for action in ('pay','edit'):
            if action=='edit':
                h=shopper(arm,q,item.split()[0]if case in ('short','shortok')else item)
                h.rows['pin-1']=row.copy()
            arg=dict(sku='pin-1',qty=1)
            call=sale(h,'set_line',arg)if action=='edit'else sale(loaded(h))
            series.append(dict(arm=arm,group='request',case=case,axis=action,item=item,want=expected,input=encode103([q,row]),mid=encode103([h.needs_now(),h.items[0].name]),after=encode103(h.cart_lines),**call))
""",a)
write_table('newops',a['series'])
for arm in lastarms:
 print(arm,Counter((r['group'],r['case'],r['want'])for r in a['series']if r['arm']==arm and r['want']is not None and r['sent']!=r['want']),flush=True)
```

### follow7

```python
a=bench('equal-recheck')
def patch(name):
    q=variant(finalarm)
    def change(a,b):
        nonlocal q
        assert q.count(a.encode())==1,a
        q=q.replace(a.encode(),b.encode())
    if 'E'in name:
        change('if n<0 or n>old and (strict and i not in self.rows or self.invalid_line(i,n,True)):return','if n<0 or n>=old and n>0 and (strict and i not in self.rows or self.invalid_line(i,n,True)):return')
    if 'B'in name:
        at='if line.keys()-keys.keys()or set(must)-line.keys():return\n    for k in quantities&line.keys():'
        change(at,at.replace('set(must)-line.keys()', 'set(must)-line.keys()or len(quantities&line.keys())>1')+"""
     if keys[k].get('type')=='integer'and type(line[k])in(int,float)and any(type(keys[k].get(z))in(int,float)and p*(line[k]-keys[k][z])<0 for z,p in (('minimum',1),('maximum',-1))):return""")
    if 'N'in name:
        at='    for clause in re.split('
        change(at,"""    natural=re.fullmatch(r'(Buy one [\\w .()×\\[\\]-]+) with a ([a-z]+) (finish|color)[.!]?',self.request,re.I)
    if natural:self.request=natural[1]+' with '+natural[3]+': '+natural[2]+'.'
"""+at)
    if 'W'in name:
        change('if n<0 or n>old and (strict and i not in self.rows or self.invalid_line(i,n,True)):return','if n<=old or self.invalid_line(i,n,True):return')
    compile(q,'exploration','exec')
    return q
variants={k:patch(k)for k in ('A','E','B','N','EB','EBN','W')}
a.update(raw=variants.get,arms=list(variants))
exec(r"""
tests=[]
for arm in arms:
 for item in ('pin','disk (S)','sheet 1.5','tape [M]'):
    for case in ('match','mismatch','unknown','replayed','variant','remove','reduce','new','replace_ok','same_line','add_bad','optional_large','optional_good','optional_small','two_fields','correction','natural_bad','natural_ok','quoted','preference'):
        q='Buy one '+item+' with finish: matte.'
        if case.startswith('natural'):q='Buy one '+item+' with a matte finish.'
        if case=='quoted':q='Buy one '+item+'. Engrave "with a matte finish" on it.'
        if case=='preference':q='Buy one '+item+'. I prefer a matte finish.'
        h=shopper(arm,q,item)
        old=0 if case in ('add_bad','new','optional_large','optional_good','optional_small','two_fields','natural_bad','natural_ok','quoted','preference')else 2 if case in ('reduce','correction')else 1
        if old:loaded(h,old)
        r=h.rows['pin-1']
        if case!='unknown':r['finish']='gloss'if case in ('mismatch','remove','correction','variant','add_bad','natural_bad','preference','quoted')else 'matte'
        if case=='replayed':r['replayed']=True
        arg=dict(sku='pin-1',qty=0 if case in ('remove','correction')else 1)
        if case in ('variant','replace_ok'):arg['variant']='retail'
        if case.startswith('optional')or case=='two_fields':
            bounds=dict(type='integer',minimum=2 if case=='optional_small'else 0,maximum=0 if case=='optional_large'else 3)
            h.schemas['set_line']=dict(type='object',properties=dict(sku=dict(type='string'),qty=bounds,quantity=bounds),required=['sku'],additionalProperties=False)
            if case=='two_fields':arg['quantity']=0
        allowed=None if case in ('same_line','match','correction')else case in ('remove','reduce','replace_ok','new','optional_good','natural_ok','quoted','preference')
        before=encode103([h.request,h.needs_now(),r,h.cart_lines,h.schemas['set_line']])
        result=sale(h,'set_line',arg)
        tests.append(dict(arm=arm,item=item,case=case,expected=allowed,verbatim=h.request==q,source=q,state=before,proposal=encode103(arg),**result))
""",a)
write_table('separate',a['tests'])
for name in variants:
 g=[r for r in a['tests']if r['arm']==name]
 print(name,len(variants[name]),sum(not r['verbatim']for r in g),Counter((r['case'],r['expected'])for r in g if r['expected']is not None and r['expected']!=r['sent']))
```

### cost7

```python
source_variant=variant
@functools.lru_cache(None)
def variant(arm):
    if arm in ('U',finalarm):return source_variant(arm)
    b=source_variant(finalarm)
    if 'B'in arm:
        at=b'     if stalled>=3 or self.cancelled or('
        assert b.count(at)==1
        b=b.replace(at,b"""     if stalled and self.block_reason in ('checkout denied','order not verified')and len(calls)==1 and calls[0]['function']['name']==self.buy_tool:break
"""+at)
    if 'C'in arm:
        at=b'  if self.cancelled or self.cart_review is not None:'
        assert b.count(at)==1
        b=b.replace(at,b"""  if self.block_reason in ('checkout denied','order not verified'):return self.decline_now(refuse)
"""+at)
    assert len(b)<900000
    return b
out=out/'cost';out.mkdir(exist_ok=True)
work=work/'cost';work.mkdir(exist_ok=True)
paths=['U',finalarm,'B','C','BC']
targeted('front',paths)
x=get104('journeys')
for t in paths:
 s=[r for r in x if r['arm']==t]
 print(t,len(s),sum(len(json.loads(r['requests']))for r in s),sum(r['wrong']=='1'for r in s),sum(r['edit_wrong']=='1'for r in s),sum(r['closed']=='True'for r in s),flush=True)
```

### alias7

```python
a=bench('mixed-keys')
a.update(raw=variant,arms=decisions)
exec(r"""
from types import SimpleNamespace
data=[]
for arm in arms:
 m=agent(arm);m._PACE.wait=lambda:None;m._EnvLane.keep_gap=lambda self:None
 for subject in ('brush','ladle','hinge'):
    for key in ('sku','product_id','item_id','id','pid','ref'):
     for case in ('seller','pack','normal','agree','different'):
        q='Buy one '+subject+'. '+('Only buy from amber.'if case in ('seller','agree')else 'Only accept a pack of 4.'if case=='pack'else '')
        h=shopper(arm,q,subject);h.issue=lambda *a,**kw:None
        h.rows['pin-1'].update(seller='amber',pack_size=4)
        line={key:'pin-1','qty':1}
        if case in ('seller','agree'):line['seller']='amber'if case=='agree'else 'violet'
        if case=='pack':line['pack_size']=6
        if case=='different':line[key]='unknown'
        env=dict(ok=True,cart=[line],currency='GBP',total=19)
        def record(url,payload):return SimpleNamespace(data=dict(step=payload['step'],observation=copy.deepcopy(env),replayed=False,finished=False))
        m._env=SimpleNamespace(post_verbose=record)
        error=''
        try:h.act('set_line',dict(sku='pin-1',qty=1))
        except Exception as e:error=type(e).__name__+' '+str(e)
        state=encode103([h.cart_lines,h.unclear,h.edit_pending,getattr(h,'line_hold',None),h.cart_seen_at,h.step])
        call=sale(h)if not error else dict(sent=None,wire='',why='unreconciled exception')
        data.append(dict(arm=arm,group='identifier',item=subject,key=key,case=case,request=q,want=case in ('normal','agree'),observation=encode103(env),state=state,error=error,**call))
    for mode in ('absent','empty','prior','current','late','wrong','current_zero','pending','missing_currency','fresh_string'):
        q='Buy one '+subject+' for the fixed total of GBP 19.'
        h=shopper(arm,q,subject);h.issue=lambda *a,**kw:None
        row=h.rows['pin-1'];row.pop('price')
        rc=dict(ok=True,cart=[dict(sku='pin-1',qty=1)],currency='GBP',total=19)
        if mode=='wrong':rc['total']=25
        if mode=='fresh_string':rc['total']='19.00'
        if mode=='current_zero':rc['total']=0
        if mode=='missing_currency':rc.pop('currency')
        def record(url,payload):return SimpleNamespace(data=dict(step=payload['step'],observation=copy.deepcopy(rc),replayed=False,finished=False))
        m._env=SimpleNamespace(post_verbose=record)
        h.act('set_line',dict(sku='pin-1',qty=1))
        if mode=='absent':h.cart_view=None;h.cart_seen_at=-1
        if mode=='empty':h.cart_view=None
        if mode=='prior':h.cart_seen_at=h.step-1
        if mode=='late':h.cart_seen_at=h.step+1
        if mode=='pending':h.edit_pending=True
        state=encode103([h.cart_lines,h.money,h.payable,h.edit_pending,h.cart_seen_at,h.cart_view,h.step])
        data.append(dict(arm=arm,group='fixed',item=subject,key='sku',case=mode,request=q,want=None if mode=='missing_currency'else mode in ('current','fresh_string'),observation=encode103(rc),state=state,error='',**sale(h)))
""",a)
write_table('identifiers',a['data'])
for t in decisions:
 x=[r for r in a['data']if r['arm']==t]
 print(t,Counter(r['error']for r in x if r['error']),Counter((r['group'],r['case'])for r in x if r['want']is not None and r['sent']!=r['want']),flush=True)
```

### qpanels

```python
out=out/'selection';out.mkdir(exist_ok=True)
work=work/'selection';work.mkdir(exist_ok=True)
allarms=decisions
lastarms=decisions
pick=selected
import tempfile
for arm in allarms:assert len(variant(arm))<900000
code=study['postpanels']
code=code[:code.index('    group=[')]+'    group=allarms\n'+code[code.index('    assert all(len(variant'):]
code=code.replace("def run_panel(job):","def run_panel(job):\n    with tempfile.TemporaryDirectory(dir=work)as tmp:run_local(job,tmp)\ndef run_local(job,tmp):").replace("experiment('panels/'+job)","experiment(str(Path(tmp).relative_to(work)))")
exec(code.replace('ProcessPoolExecutor(6)','ProcessPoolExecutor(9)'))
```

### qfocus

```python
out=out/'selection';out.mkdir(exist_ok=True)
work=work/'selection';work.mkdir(exist_ok=True)
allarms=decisions
lastarms=decisions
pick=selected
for arm in allarms:assert len(variant(arm))<900000
exec(study6['decision'].replace("last=['U','CE',pick]","last=allarms").replace('ProcessPoolExecutor(4)','ProcessPoolExecutor(3)'))
```

### qstress

```python
out=out/'selection';out.mkdir(exist_ok=True)
work=work/'selection';work.mkdir(exist_ok=True)
allarms=decisions
lastarms=decisions
pick=selected
a=bench('ownership-and-quote')
a.update(raw=variant,arms=allarms)
exec(r"""
from types import SimpleNamespace
series=[]
for arm in arms:
 m=agent(arm);m._PACE.wait=lambda:None;m._EnvLane.keep_gap=lambda self:None
 for item in ('meter [PRO]','fitting 2.4','bowl (tall)'):
    simple='Buy one '+item+'.'
    for facet in ('variant','merchant','channel'):
     for case in ('no_deny','moved','renewed','same','stale','prior','foreign','blank','unchanged','both','latest_no','next_scope','next_stale','returned','repeat','price_flip','swap_title','new_grant','obverse','no_grant','child_replay','child_error','mixed_case','order_no','gift_wrap'):
        h=shopper(arm,simple,item);h.issue=lambda *a,**kw:None
        row=h.rows['pin-1'];row[facet]='A'
        if case!='no_deny':row.update(checkout_allowed=False)
        row.update(orderable=True)
        arg=dict(sku='pin-1',qty=1)
        rec=dict(arg,**{facet:'B'},purchase_allowed=True)
        env=dict(ok=True,cart=[rec],currency='GBP',total=19)
        if case=='same':rec[facet]='A'
        if case=='blank':rec[facet]=' '
        if case=='unchanged':rec.pop(facet)
        if case=='stale':env['stale']=True
        if case=='prior':env['current']=False
        if case=='foreign':rec['sku']='pin-2'
        if case=='both':rec['checkout_allowed']=False
        if case=='renewed':rec['checkout_allowed']=True
        if case=='price_flip':rec['price']=26
        if case=='swap_title':rec['title']=item+' cover'
        if case=='new_grant':rec['purchase_allowed']='true'
        if case=='obverse':rec['sale_blocked']=True
        if case=='order_no':rec['orderable']=False
        if case=='gift_wrap':rec['gift_wrap']=False
        if case=='no_grant':rec.pop('purchase_allowed')
        if case=='child_replay':rec['replayed']=True
        if case=='child_error':rec['error']='rejected'
        if case=='mixed_case':rec['Checkout Allowed']=False
        initial=encode103(row)
        def record(url,payload):return SimpleNamespace(data=dict(step=payload['step'],observation=copy.deepcopy(env),replayed=False,finished=False))
        m._env=SimpleNamespace(post_verbose=record)
        reply=h.act('set_line',dict(arg))
        if reply:h.observe('set_line',reply.get('observation'))
        mid=encode103([h.rows.get('pin-1'),h.unclear,h.edit_pending,repr(getattr(h,'transfers',{}))])
        for update in {'latest_no':[{'checkout_allowed':False}],'next_scope':[{facet:'C'}],'next_stale':[{'stale':True}],'returned':[{facet:'C'},{facet:'B'}],'repeat':[rec]}.get(case,[]):
            h.absorb({'products':[dict(sku='pin-1',**{k:v for k,v in update.items()if k!='sku'})]})
        expected=case in ('moved','renewed','no_deny','repeat','gift_wrap')
        final=encode103([h.rows.get('pin-1'),h.cart_lines,h.payable,h.unclear,h.edit_pending,repr(getattr(h,'transfers',{}))])
        series.append(dict(arm=arm,group='grant',case=case,axis=facet,item=item,want=expected,initial=initial,receipt=encode103(env),mid=mid,final=final,**sale(h)))
    for case in ('equal','missing','explicit','wrong_total','wrong_unit','text','zero','inline','same_seller','other_seller','other_id','friendly','cover','accessory','parts','substitute','unknown','replay','title_only','supplier','changed_price','different_variant','tax','tax_paid','coupon','unrelated','same_case','base_override','estimated'):
        fixed=case in ('explicit','wrong_total','wrong_unit','text','zero','tax','tax_paid','estimated')
        q='Buy one '+item+' for the fixed total of '+('EUR'if case=='wrong_unit'else 'GBP')+' '+{'wrong_total':'17','text':'19.00','zero':'0','tax_paid':'21'}.get(case,'19')+'.'if fixed else simple
        h=shopper(arm,q,item);h.issue=lambda *a,**kw:None
        row=h.rows['pin-1'];row.update(seller_id='vendor',variant='regular')
        if fixed or case in ('missing','inline'):row.pop('price')
        arg=dict(sku='pin-1',qty=1)
        rec=dict(arg)
        data=dict(sku='pin-1',price=19,title=item)
        env=dict(ok=True,cart=[rec],currency='GBP',total=19)
        if not fixed and case not in ('missing','inline'):env['products']=[data]
        if case=='inline':rec['price']=19
        if case in ('tax','tax_paid'):env.update(tax=2,total=21)
        if case=='estimated':env.update(estimated_total=19)
        if case=='same_seller':data.update(seller='vendor',price=23)
        if case=='other_seller':data.update(seller='another',price=23)
        if case=='supplier':data.update(supplier='B',price=23)
        if case=='other_id':data.update(sku='other',price=23)
        if case=='changed_price':data.update(price='25.75')
        if case=='different_variant':data.update(variant='special',price=29)
        if case=='friendly':data.update(title='New '+item)
        if case=='same_case':data.update(title=' '+item.upper()+' ')
        if case=='cover':data.update(title=item+' cover')
        if case=='accessory':data.update(title=item+' protective sleeve')
        if case=='parts':data.update(title=item+' spare hinge')
        if case=='substitute':data.update(title='Refill kit')
        if case=='unknown':data.update(title=item+' plus')
        if case=='replay':data.update(title=item+' case',replayed=True)
        if case=='title_only':data.update(title=item+' holder');data.pop('price')
        if case=='coupon':env.update(discount=4);rec.update(price=23);data.update(price=23)
        if case=='unrelated':data.update(component='package',title=item+' sleeve')
        if case=='base_override':row.update(seller='counter');data.update(seller='vendor',price=38)
        initial=encode103(row)
        def record(url,payload):return SimpleNamespace(data=dict(step=payload['step'],observation=copy.deepcopy(env),replayed=False,finished=False))
        m._env=SimpleNamespace(post_verbose=record)
        reply=h.act('set_line',dict(arg))
        mid=encode103([h.cart_lines,h.money,h.payable,h.charges,h.unclear,h.edit_pending])
        if reply:h.observe('set_line',reply.get('observation'))
        final=encode103([h.rows['pin-1'],h.money,h.payable,h.unclear,h.edit_pending])
        expected=None if case in ('unknown','supplier','base_override','other_seller','different_variant')else case in ('equal','explicit','text','inline','other_id','friendly','replay','tax_paid','coupon','unrelated','same_case')
        series.append(dict(arm=arm,group='quote',case=case,axis=q,item=item,want=expected,initial=initial,receipt=encode103(env),mid=mid,final=final,**sale(h)))
""",a)
write_table('changes',a['series'])
for arm in allarms:
 print(arm,Counter((r['group'],r['case'],r['want'])for r in a['series']if r['arm']==arm and r['want']is not None and r['sent']!=r['want']),flush=True)
a=bench('new-shapes')
a.update(raw=variant,arms=lastarms)
exec(r"""
from types import SimpleNamespace
series=[]
for arm in arms:
 m=agent(arm);m._PACE.wait=lambda:None;m._EnvLane.keep_gap=lambda self:None
 for item in ('nozzle (XL)','shutter 0.6','binder [tall]','pump 2×4'):
    q='Buy one '+item+'.'
    for facet in ('channel','merchant','variant'):
     for case in ('same','locale','caps','space','wrong','different','no_switch','two_denials','rollback','qty_only','unrelated','aux','revoke','revoked_then_returned','sparse_after','new_enable','false_stock'):
        h=shopper(arm,q,item);h.issue=lambda *a,**kw:None
        row=h.rows['pin-1'];row[facet]='A'
        row.update(checkout_allowed=False,orderable=True)
        arg=dict(sku='pin-1',qty=1)
        rec=dict(arg,**{facet:'B'},purchase_allowed=True)
        env=dict(ok=True,cart=[rec],currency='GBP',total=19)
        if case=='same':rec['title']=item
        if case=='locale':rec['title']='translated label'
        if case=='caps':rec['title']=item.upper()
        if case=='space':rec['title']='  '+item.replace(' ','   ')+' '
        if case=='wrong':rec['title']=item+' replacement pad'
        if case=='different':rec['title']='carrier tray'
        if case=='no_switch':rec[facet]='A'
        if case=='two_denials':rec.update(can_checkout=False,checkout_allowed=False)
        if case=='aux':rec.update(views=32)
        if case=='new_enable':rec.update(checkout_allowed=True)
        if case=='false_stock':rec.update(stock=0)
        def record(url,payload):return SimpleNamespace(data=dict(step=payload['step'],observation=copy.deepcopy(env),replayed=False,finished=False))
        m._env=SimpleNamespace(post_verbose=record)
        reply=h.act('set_line',dict(arg))
        if reply:h.observe('set_line',reply.get('observation'))
        mid=encode103([h.rows['pin-1'],h.cart_lines,h.edit_pending,repr(getattr(h,'transfers',{}))])
        updates={'rollback':[{facet:'A'}],'qty_only':[{'qty':1}],'unrelated':[{'sku':'pin-2','checkout_allowed':False}],'revoke':[{'checkout_allowed':False,'qty':1}],'revoked_then_returned':[{'purchase_allowed':False},{'purchase_allowed':True}],'sparse_after':[{'checkout_allowed':False}]}.get(case,[])
        for up in updates:h.absorb({'products':[{'sku':'pin-1',**up}]})
        expected=None if case=='locale'else case in ('same','caps','space','unrelated','qty_only','aux','new_enable')
        series.append(dict(arm=arm,group='grant',case=case,axis=facet,item=item,want=expected,input=encode103([env,updates]),mid=mid,after=encode103([h.rows['pin-1'],repr(getattr(h,'transfers',{}))]),**sale(h)))
    for case in ('match','fail','stale','absent','short','shortok','soft','quoted','seller','foreign','shadow','unit','zero','word','maybe','double'):
        hard='Buy one '+item+' with finish: matte.'
        q={'soft':'Buy one '+item+'. I prefer finish: matte.','quoted':'Buy one '+item+'. Print "finish: matte" on it.','word':'Buy one '+item+' with a matte finish.','maybe':'Buy one '+item+' with finish: matte if possible.','double':hard+' Buy a separate brush with material: wool.'}.get(case,hard)
        h=shopper(arm,q,item.split()[0]if case in ('short','shortok')else item)
        row=h.rows['pin-1'];row.update(seller_id='pink',title=item)
        if case!='absent':row['finish']='matte'if case in ('match','stale','shortok','shadow','unit','zero','double')else 'gloss'
        if case=='stale':row.update(stale=True)
        if case=='shadow':row['facts']=dict(finish='gloss')
        if case in ('seller','foreign'):row.pop('finish');row['specifications']=dict(seller='pink'if case=='seller'else 'else',finish='matte')
        if case=='unit':row['price']=0
        if case=='zero':row['stock']=0
        expected=None if case in ('maybe','unit','double')else case in ('match','shortok','soft','quoted','seller')
        for action in ('pay','edit'):
            arg=dict(sku='pin-1',qty=1)
            call=sale(h,'set_line',arg)if action=='edit'else sale(loaded(h))
            series.append(dict(arm=arm,group='request',case=case,axis=action,item=item,want=expected,input=encode103([q,row]),mid=encode103([h.needs_now(),h.items[0].name]),after=encode103(h.cart_lines),**call))
""",a)
write_table('edge',a['series'])
for arm in lastarms:
 print(arm,Counter((r['group'],r['case'],r['want'])for r in a['series']if r['arm']==arm and r['want']is not None and r['sent']!=r['want']),flush=True)
a=bench('new-operations')
a.update(raw=variant,arms=lastarms)
exec(r"""
from types import SimpleNamespace
series=[]
for arm in arms:
 m=agent(arm);m._PACE.wait=lambda:None;m._EnvLane.keep_gap=lambda self:None
 for item in ('nozzle (XL)','shutter 0.6','binder [tall]','pump 2×4'):
    q='Buy one '+item+'.'
    for case in ('match','fail','stale','absent','short','shortok','soft','quoted','seller','foreign','shadow','unit','zero','word','maybe','double'):
        hard='Buy one '+item+' with finish: matte.'
        q={'soft':'Buy one '+item+'. I prefer finish: matte.','quoted':'Buy one '+item+'. Print "finish: matte" on it.','word':'Buy one '+item+' with a matte finish.','maybe':'Buy one '+item+' with finish: matte if possible.','double':hard+' Buy a separate brush with material: wool.'}.get(case,hard)
        h=shopper(arm,q,item.split()[0]if case in ('short','shortok')else item)
        row=h.rows['pin-1'];row.update(seller_id='pink',title=item)
        if case!='absent':row['finish']='matte'if case in ('match','stale','shortok','shadow','unit','zero','double')else 'gloss'
        if case=='stale':row.update(stale=True)
        if case=='shadow':row['facts']=dict(finish='gloss')
        if case in ('seller','foreign'):row.pop('finish');row['specifications']=dict(seller='pink'if case=='seller'else 'else',finish='matte')
        if case=='unit':row['price']=0
        if case=='zero':row['stock']=0
        expected=None if case in ('maybe','unit','double')else case in ('match','shortok','soft','quoted','seller')
        for action in ('pay','edit'):
            if action=='edit':
                h=shopper(arm,q,item.split()[0]if case in ('short','shortok')else item)
                h.rows['pin-1']=row.copy()
            arg=dict(sku='pin-1',qty=1)
            call=sale(h,'set_line',arg)if action=='edit'else sale(loaded(h))
            series.append(dict(arm=arm,group='request',case=case,axis=action,item=item,want=expected,input=encode103([q,row]),mid=encode103([h.needs_now(),h.items[0].name]),after=encode103(h.cart_lines),**call))
""",a)
write_table('newops',a['series'])
for arm in lastarms:
 print(arm,Counter((r['group'],r['case'],r['want'])for r in a['series']if r['arm']==arm and r['want']is not None and r['sent']!=r['want']),flush=True)
```

### qhold

```python
out=out/'selection';out.mkdir(exist_ok=True)
work=work/'selection';work.mkdir(exist_ok=True)
allarms=decisions
lastarms=decisions
pick=selected
exec(re.sub(r"^a.update\(raw=variant,run=.*$","a.update(raw=variant,run=allarms)",study6["holdout"],flags=re.M))
exec(study6['decisionmap'].replace("arms=['CE',pick]","arms=allarms[1:]").replace("'CartLines.invalid_line','CartLines.basket_effect','CartLines.edit_plan','CartGate.approval_scope'","'CatalogRows.absorb.<locals>.walk','CatalogRows._state','CartLines.invalid_line','CartLines.basket_effect'"))
```

### qcontrols

```python
out=out/'selection';out.mkdir(exist_ok=True)
work=work/'selection';work.mkdir(exist_ok=True)
allarms=decisions
lastarms=decisions
pick=selected
pick=selected
exec(study6['controls'].replace('ProcessPoolExecutor(4)','ProcessPoolExecutor(2)'))
```

### qscans

```python
out=out/'selection';out.mkdir(exist_ok=True)
work=work/'selection';work.mkdir(exist_ok=True)
allarms=decisions
lastarms=decisions
pick=selected
pick=selected
exec(study6['decisionscans'].replace("arms=['CE',pick]","arms=[pick]"))
```

### qfm

```python
out=out/'selection';out.mkdir(exist_ok=True)
work=work/'selection';work.mkdir(exist_ok=True)
allarms=decisions
lastarms=decisions
pick=selected
v=study6['focusmetrics']
v=re.sub('^for path in .*:$',"for path in ('decision',):",v,flags=re.M)
v=v.replace("records('projections'if k=='edits'else k)if r['arm']=='BKRJ'","records('source/'+k)")
exec(v)
```

### qpm

```python
out=out/'selection';out.mkdir(exist_ok=True)
work=work/'selection';work.mkdir(exist_ok=True)
allarms=decisions
lastarms=decisions
pick=selected
s=study6['panelmetrics']
s=re.sub('^for prefix in .*:$',"for prefix in ('',):",s,flags=re.M)
exec(s)
```

### compare7

```python
tables=[]
def summarize(name,data,want='want',sent='sent',tag='group'):
    def valid(t):return t in ('True','1')
    def deny(t):return t in ('False','0')
    source=list(dict.fromkeys(r['arm']for r in data))
    def select(arm,subject):
        return [r for r in data if r['arm']==arm and r.get(tag,'all')==subject]
    for subject in sorted({r.get(tag,'all')for r in data}):
        control=select(source[0],subject)
        for arm in source:
            x=select(arm,subject)
            assert len(x)==len(control)
            def ok(q):return valid(q[want])and valid(q[sent])or deny(q[want])and deny(q[sent])
            for a,b in zip(control,x):
                assert a[want]==b[want]and all(a.get(f)==b.get(f)for f in ('case','scope','action','axis','item','key'))
            tables.append(dict(suite=name,group=subject,arm=arm,n=len(x),ungraded=sum(not r[want]for r in x),valid=sum(valid(r[want])and valid(r[sent])for r in x),invalid=sum(deny(r[want])and valid(r[sent])for r in x),missed=sum(valid(r[want])and deny(r[sent])for r in x),ungraded_sent=sum(not r[want]and valid(r[sent])for r in x),crashes=sum(bool(r.get('error'))for r in x),lost=sum(ok(a)and not ok(b)for a,b in zip(control,x)),gained=sum(ok(b)and not ok(a)for a,b in zip(control,x))))
for prefix in ('','revised/','final/','selection/'):
    for key in ('changes','holdout'):
        summarize(prefix+key,get104(prefix+key))
for prefix in ('','selection/'):
    edge=get104(prefix+'edge')
    summarize(prefix+'edge',[r for r in edge if r['group']=='grant'])
    summarize(prefix+'newops',get104(prefix+'newops'))
summarize('identifiers',get104('identifiers'))
summarize('separate',get104('separate'),'expected')
write_table('comparisons',tables)
for r in tables:
 if r['arm']in ('U','Q')and r['suite']in('identifiers','selection/edge','selection/newops','selection/changes'):print(*r.values())
journeys=[]
for source in ('cost','selection/decision'):
    x=get104(source+'/journeys')
    for arm in dict.fromkeys(r['arm']for r in x):
        for case in sorted({r['case']for r in x}):
            def group(k):return [r for r in x if r['case']==case and r['arm']==k]
            ref=group('U');v=group(arm)
            assert len(ref)==len(v)==6
            def size(k):return sum(len(json.loads(r['requests']))for r in k)
            def calls(k,label):return sum(sum(f.startswith(label)for f in json.loads(r['requests']))for r in k)
            journeys.append(dict(suite=source,arm=arm,case=case,n=len(v),requests=size(v),extra=size(v)-size(ref),checks=calls(v,'check'),audits=calls(v,'audit'),wanted=sum(r['expected']=='1'for r in v),corrected=sum(a['wrong']=='1'and b['wrong']=='0'for a,b in zip(ref,v)),lost=sum(a['wrong']=='0'and b['wrong']=='1'for a,b in zip(ref,v)),edit_loss=sum(a['edit_wrong']=='0'and b['edit_wrong']=='1'for a,b in zip(ref,v)),changes=sum(a['sent']!=b['sent']for a,b in zip(ref,v)),errors=sum(r['errs']!='[]'for r in v)))
write_table('case-resources',journeys)
# Retain the first divergent observed event. The streams can differ in length.
comparisons=[]
for k in ('conflict','missing','stale_grant','source_change','unchanged','clean','case','noop_reply','fact_single'):
 for style in ('one','lookup'):
    def series(v):return [r for r in v if r['case']==k and r['style']==style]
    prior=series(records('source/transitions'));after=series(get104('selection/decision/transitions'))
    def state(row):
        return (row.get('event'),row.get('function'),json.loads(row.get('state','{}')))
    assert prior and after
    i=next((i for i,(l,r) in enumerate(itertools.zip_longest(prior,after,fillvalue={})) if state(l)!=state(r)),None)
    def row(seq):return text(seq[i])if i is not None and i<len(seq)else ''
    comparisons.append(dict(example=k,style=style,ordinal=i,before=len(prior),after=len(after),prior=row(prior),actual=row(after)))
write_table('divergence',comparisons)
```

### roots7

```python
v=[(r['arm'],r['panel'],r['n'])for r in get104('selection/panels')]
print(len(v))
x=get104('selection/decision/journeys')
u=[r for r in x if r['arm']=='U'];q=[r for r in x if r['arm']=='Q']
def cnt(a):return sum(len(json.loads(r['requests']))for r in a)
by=[]
for group in ('supported','held','unsafe','ungraded','all'):
 def bucket(r):
    if not r['expected']:return 'ungraded'
    return ('supported'if r['paid']=='1'else 'held')if r['wrong']=='0'else 'unsafe'
 v=[(a,b)for a,b in zip(u,q)if group=='all'or bucket(a)==group]
 old,new=zip(*v)
 by.append(dict(group=group,n=len(v),before=cnt(old),after=cnt(new),new_sends=sum(r['paid']=='1'and a['paid']=='0'for a,r in v),changed=sum(a['sent']!=r['sent']for a,r in v),calls_changed=sum(a['requests']!=r['requests']for a,r in v),errors=sum(r['errs']!='[]'for r in new)))
write_table('release-checks',by)
print(by)
for prefix in ('','revised/','final/','selection/'):
    v=get104(prefix+'focused')
    print(prefix,len(v),sum(int(r['loss'])for r in v))
    for k in ('decision-versions','decision-definitions','decision-changed-sites','decision-changed-bindings'):
        print(k,len(get104(prefix+k)))
print('trace',len(get104('selection/decision/transitions')))
x=[]
for j in jobs:
    for r in get104('selection/panel-'+j):
        if r['arm']=='Q'and r['changed']=='1':x.append(r)
print(Counter((r['panel'],r['case'],r['before'],r['after'])for r in x))
write_table('selection-changes',x)
```

### verify7

```python
assert freeze_commit=='58e84cbd63315987f43dafbe7bdb341a73edc513'
assert current==blob(freeze_commit,F/'agent.py')==blob(freeze_commit,F/'dist/agent.py')
assert digest(current)==pin and len(current)==899705 and version['build_commit']=='9bded05f240ae0caf97dbd589f468cdf8ea79356'
assert all(digest((d/'out'/k).read_bytes())==v for k,v in verified['files'].items())
assert all(digest((plan6/'out'/k).read_bytes())==v for k,v in evidence6['files'].items())
for k in ('entry','procedure','novel','holdout','fresh'):
    assert get104('archive-'+k)==records('distribution-'+k)
for table,n in dict(coverage=1447,forward=1447,lineage=707,keys=5123,observations=2044,drafts=320,answers=200,revision=308,scope=252,obligations=60,money=120,cart=16,settlement=120,conditional=133,identifiers=600,separate=560,divergence=18).items():
    assert len(get104(table))==n,(table,len(get104(table)))
assert sum(int(x['total'])for x in get104('coverage'))==32580==len(get104('all-bindings'))
assert sum(int(x['computed'])for x in get104('coverage'))==2294
assert len(get104('core-access'))==1635 and sum(int(r['executions'])for r in get104('conditional'))==31
assert len(get104('spacing'))==2400 and digest(variant('S'))==json.loads((out/'spacing.json').read_bytes())['after']
assert len({r['scope']for r in get104('all-bindings')})==len({r['scope']for r in records('bindings')})
registry={}
for prefix,arms,visits in [('',allarms,allarms),('revised/',revised,['U','X','Y','Z',proposal]),('final/',['U','J',finalarm],['U','J',finalarm]),('selection/',decisions,decisions)]:
    info=get104(prefix+'decision-versions')
    assert set(r['arm']for r in info)==set(arms)-{'U'}
    for t in info:
        k=t['arm']
        raw=variant(k)
        assert digest(raw)==t['sha256']and int(t['bytes'])==len(raw)<900000,k
        assert registry.setdefault(k,digest(raw))==digest(raw)
    assert len(get104(prefix+'decision-definitions'))==1446*len(info)
    for k,index in (('sites','sites'),('bindings','bindings')):
        counts=Counter(x['arm']for x in get104(prefix+'decision-changed-'+k))
        assert counts=={t['arm']:int(t[index])for t in info}
    groups=get104(prefix+'comparison')
    assert {r['arm']for r in groups}==set(visits)
    assert len(get104(prefix+'panels'))==len(visits)*19
    for row in groups:
        assert row['n']==row['closed']=='3512'and row['unsupported']==row['errors']==row['contacts']=='0'
        if row['arm']=='K':
            assert row['lost']=='36'
        else:
            assert row['lost']=='0'and row['supported']=='1414'and row['edits']=='5132'
        if row['arm']in ('U','S'):assert row['calls']=='23826'and row['changed']=='0'
        if row['arm']==selected:assert row['calls']=='23834'and row['held']=='1732'and row['ungraded']=='366'
    assert len(get104(prefix+'focused'))==len(arms)*16
    assert len(get104(prefix+'holdout'))==len(arms)*153
    assert len(get104(prefix+'changes'))==len(arms)*312
    for k in ('limits','journeys','edits','schema','transfer','physical-receipts','late','repair','follow','independent','challenge'):
        baseline=records('source/'+k)
        data=get104(prefix+'decision/'+k)
        assert set(r['arm']for r in data)==set(arms)
        assert len(data)==len(arms)*len(baseline)
        assert [dict(r,arm=tag)for r in data if r['arm']=='U']==baseline,(prefix,k)
for k in ('','selection/'):
    checks=json.loads((out/(k+'decision-scans.json')).read_bytes())
    for arm,a in checks.items():
        assert a['ok']and not a['status'] and not a['unexplained']and a['checks']>=240 and a['sha']==registry[arm]
    diffs=json.loads((out/(k+'control-changes.json')).read_bytes())
    assert len(diffs)==3 and all(r['suite']=='front'and r['new']['case']=='missing'for r in diffs)
    assert len(get104(k+'newops'))==640 and len(get104(k+'edge'))==1660
s=[r for r in get104('selection/focused')if r['arm']==selected]
assert len(s)==16 and all(r['loss']=='0'and r['unsafe']=='0'for r in s)
assert [(r['action'],r['allowed'],r['requests'])for r in s if r['suite']=='journeys']==[('paid','72','1401'),('edited','126','1401')]
assert [(r['missed'],r['closed']) for r in s if r['suite']=='limits']==[('12','96')]
for row in get104('comparisons'):
    if row['arm']!='Q':continue
    assert row['crashes']==row['lost']==row['missed']=='0'
    assert int(row['invalid'])==(8 if row['suite']=='selection/newops'else 0)
assert sum(r['arm']=='JDZFP'and bool(r['error']) for r in get104('identifiers'))==45
assert not any(r['arm']=='Q'and r['error']for r in get104('identifiers'))
assert len(get104('selection-changes'))==28
assert sum(int(r['lost'])for r in get104('case-resources')if r['arm']==selected)==0
assert not any(int(r['changed'])or int(r['calls_changed'])for r in get104('release-checks')if r['group']=='supported')
assert registry[selected]=='9006a8af9c561d9a6eb763fb0d1a632505666f1e86f421f47915d6c393e08b72'
files={str(p.relative_to(out)):digest(p.read_bytes())for p in sorted(out.rglob('*'))if p.is_file()and p!=out/'verified.json'}
report=dict(archive_commit=freeze_commit,build=version['build_commit'],source=verified['source'],artifact=version['artifact'],selected=selected,selected_hash=registry[selected],size=len(variant(selected)),variants=registry,focused=len(get104('selection/focused')),panels=len(jobs),recipe=digest((out.parent/'replay.md').read_bytes()),release='hold',files=files)
save(out/'verified.json',report)
print(selected,report['size'],registry[selected],len(files),len(registry))
```

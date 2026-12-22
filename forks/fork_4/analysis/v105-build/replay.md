# Reproduce the local v105 build

Use the private repository root at this build commit with isolated scratch space. The v104 baseline and v105 plan come from committed objects. Spacing is a separately committed change. The source checks reconstruct the candidate from that intermediate state and verify both commits.

Both public comparisons used the same builder with independent inputs. To control scratch usage the first scan precomputed the peer features using the v94 preload method, retained losslessly compressed records, then ended the preload prompt without submitting a revision. The first consumer checked the source hash again, decompressed each record, checked its digest and recomputed any missing or changed peer. See `recovery` and `out/first-inputs.json` for that invocation. The second comparison computed fresh features in memory. A clean replay below runs both from scratch. Comparison counts depend on the public snapshots at replay time. The diagnostic input list belongs to the original run.

Run checks before archiving. The archive cell is a separate one-time operation after the build commit in a checkout with no v105 archive. It requires the second report from the same run. The two simulated interfaces use local responses only. V in the historical fixture is v102. U is v104 in focused comparisons and BKRJ is the final v105. The spacing pair uses U and S. The historical procedure cases retain their original labels.

```bash
set -eu
mkdir -p forks/fork_4/analysis/v105-build/out /tmp/oro-f4-v1/v105-build/log
python3 -IB - <<'RUN'
from pathlib import Path
import re,sys,subprocess
root=Path('forks/fork_4')
s=(root/'analysis/v105-build/replay.md').read_text()
parts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",s,re.S|re.M))
def go(name,*args):
    subprocess.run([sys.executable,'-IB','-',*args],input=(parts['common']+'\n'+parts[name]).encode(),check=True)
def scan(side,path):
    with (root/('analysis/v105-build/out/origin-'+side+'.json')).open('wb')as stream:
        subprocess.run([sys.executable,'-IB',str(root/'analysis/v1-build/originality.py'),str(path),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer'],check=True,stdout=stream)
go('spacing')
scan('spacing','/tmp/oro-f4-v1/v105-build/spaced.py')
go('spacing_check')
scan('trial',root/'agent.py')
for phase in ('build','freeze'):go('builder',phase)
for side,f in [('source','agent.py'),('distribution','dist/agent.py')]:
    scan(side,root/f)
    go('historical',side)
    go('novel',side)
for name in 'inventory suite structure profiles targeted metrics pack direct aggregate timing verify'.split():go(name)
RUN
```

### common

```python
from pathlib import Path
import sys,os,ast,json,hashlib,io,csv,lzma,re,itertools,functools,collections,subprocess
from collections import Counter,defaultdict
F=Path('forks/fork_4');L=F/'analysis'
d=L/'v105-build';work=Path('/tmp/oro-f4-v1/v105-build');out=d/'out'
def blob(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
def digest(b):return hashlib.sha256(b).hexdigest()
def cells(b):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",b.decode(),re.S|re.M))
decision='a804452607c6614e8b33937db32aec643c141510';plan=L/'v105-plan'
proof=json.loads(blob(decision,plan/'out/verified.json'))
recipe=blob(decision,plan/'replay.md')
assert digest(recipe)==proof['recipe']
study=cells(recipe)
control=blob(proof['archive_commit'],F/'agent_v104.py')
assert digest(control)==proof['artifact'] and control==(F/'agent_v104.py').read_bytes()
prev=L/'v104-build';meta=json.loads(blob(decision,prev/'out/verified.json'))
program=blob(decision,prev/'replay.md')
assert digest(program)==meta['recipe']
prior=cells(program)
src104=meta['source']
ns={}
exec(prior['common'].replace("(F/'agent.py').read_bytes()","blob(source_rev,F/'agent.py')").replace('from pathlib import Path',"source_rev="+repr(src104)+"\nfrom pathlib import Path"),ns)
old=ns['old'];lab=ns['lab'];original=ns['original'];repo=ns['repo'];witness=ns['witness'];previous=ns['previous']
save=ns['save'];text=ns['text'];rows=ns['rows']
def records(k):
    key=k+'.csv'
    if key not in meta['files']:key+='.xz'
    b=(prev/'out'/key).read_bytes()
    assert digest(b)==meta['files'][key]
    return rows(lzma.decompress(b)if key.endswith('.xz')else b)
def get104(k):
    path=out/(k+'.csv')
    return rows(path.read_bytes()if path.exists()else lzma.decompress((out/(k+'.csv.xz')).read_bytes()))
def write_table(k,x):
    data=io.StringIO()
    w=csv.DictWriter(data,fieldnames=x[0],lineterminator='\n');w.writeheader();w.writerows(x)
    pack(k+'.csv',data.getvalue().encode())
def pack(name,data):
    if len(data)>100000:
        data=lzma.compress(data,preset=1)
        name+='.xz'
    (out/name).write_bytes(data)
jobs=ns['jobs'];probes=ns['probes']
exec(old['panel'].split("exec(lab['visits']")[0])
def bench(job):
    namespace=experiment('after/'+job)
    namespace['raw']=lambda t:current
    sys.argv[1:]=[job]
    exec(lab['fixture'],namespace)
    return namespace
def spacing(data):
    import tokenize
    lines=data.decode().splitlines(True)
    fixed=set()
    for t in tokenize.generate_tokens(io.StringIO(data.decode()).readline):
        if t.type==tokenize.STRING:fixed.update(range(t.start[0]+1,t.end[0]+1))
    first=next(j for j,r in enumerate(lines)if r.startswith('class SearchStore:'))
    last=next(j for j,r in enumerate(lines)if r.startswith('class CartGate:'))
    for i in range(first,last):
        if i+1 not in fixed and lines[i].startswith('  '):
            lines[i]=lines[i][2 if lines[i].startswith('    ')else 1:]
    return ''.join(lines).encode()
compact=spacing(control)
current=control
def amend(which):
    src=compact.decode()
    def change(a,b):
        nonlocal src
        assert src.count(a)==1,a
        src=src.replace(a,b)
    if 'B'in which:
        at='    if last:\n     tail=re.sub('
        change(at,r"""    if not last and len(self.items)==1:
     last=re.fullmatch(r"(?:please )?(?:buy|order|get|find) (?:one|an?|1) [\w /+×″()\[\]-]+(?:\.(?=\w)[\w /+×″()\[\]-]+)*[.!] (?:please )?([^.!?]+)[.!]?",command)
"""+at)
    if 'J'in which:
        at="      for r in (row,row.get('facts')):\n       if isinstance(r,dict)and any(_words(a)==key"
        change(at,"""      for r in (row,row.get('facts'),*(x for x in (row.get('specifications'),row.get('attributes'))if type(x)is dict and len(x)==1 and not any(row.get(z)for z in ('replayed','stale','partial','component','packaging_only')))):
       if isinstance(r,dict)and any(_words(a)==key""")
    if 'K'in which:
        start=src.index("     for line in args.get('lines',[])if type(args.get('lines'))is list else [args]:")
        stop=src.index('    if name==ed and(self.cancelled',start)
        src=src[:start]+"""     projection=self.edit_plan(name,args)
     if projection is None:return self.blocked('line uncertain')
"""+src[stop:]
        at="  def edit_kind(self,name,args):"
        change(at,r"""  def edit_plan(self,name,args):
    spec=self.schemas.get(name,{})
    batch='lines'in args
    lines=args.get('lines')if batch else [args]
    if not isinstance(lines,list)or not lines:return
    top=spec.get('properties',{})
    if not isinstance(top,dict)or type(spec.get('required',[]))is not list:return
    if batch and 'lines'in top and spec.get('additionalProperties')is False and args.keys()-top.keys():return
    if batch:
     fields=spec.get('properties',{})
     if not isinstance(fields,dict):return
     group=fields.get('lines',{})
     if not isinstance(group,dict):return
     if type(group.get('maxItems'))is int and len(lines)>group['maxItems']or type(group.get('minItems'))is int and len(lines)<group['minItems']:return
     spec=group.get('items',{})
    if not isinstance(spec,dict):return
    keys=spec.get('properties',{})
    must=spec.get('required',[])
    if not isinstance(keys,dict)or not isinstance(must,list)or any(not isinstance(k,str)for k in must):return
    quantities={'qty','quantity','delta'}
    if any(k in keys and not isinstance(keys[k],dict)for k in quantities):return
    strict=any(k in quantities and isinstance(keys.get(k),dict)and keys[k].get('type')=='integer'for k in must)
    projected=self.cart_lines.copy()
    positions={}
    for line in lines:
     if not isinstance(line,dict):return
     if strict and (set(must)-line.keys()or spec.get('additionalProperties')is False and line.keys()-keys.keys()):return
     i=line.get(self.id_key,line.get('sku',line.get('item_id')))
     counts=quantities&line.keys()
     if strict and (not isinstance(i,str)or len(counts)!=1 or type(line[next(iter(counts))])is not int):return
     if strict and any(line[k]!=i for k in ('sku','item_id',self.id_key)if k in line and k in must):return
     if not isinstance(i,str)or len(counts)!=1:continue
     field=counts.pop()
     n=line[field]
     if isinstance(n,str)and n.isdecimal()and len(n)<16:n=int(n)
     if type(n)is float and n.is_integer():n=int(n)
     if type(n)is not int:continue
     if strict:
      bounds=keys[field]
      if type(bounds.get('minimum'))in(int,float)and n<bounds['minimum']or type(bounds.get('maximum'))in(int,float)and n>bounds['maximum']:return
     old=projected.get(i,0)
     kind='delta'if field=='delta'else self.edit_kind(name,args)
     token=i,_dump({k:v for k,v in line.items()if k in('option','variant','variant_id','size','color','style')})
     if kind in('add','delta'):n+=old
     elif kind=='remove':n=old-n
     elif batch:
      if strict and token in positions and n>0 and positions[token]>0:return
      if any(sku==i for sku,_ in positions):n+=old-positions.get(token,0)
      positions[token]=line[field]if type(line[field])is int else n
     if n<0 or n>old and (strict and i not in self.rows or self.invalid_line(i,n,True)):return
     if strict and n!=old and i in self.rows and not self.cart_touched:
      label=self.rows[i].get('title')
      if type(label)is str:
       title=_words(label)
       if len(self.items)==1:
        target=self.items[0].name
        if re.fullmatch(r'(?:please )?(?:buy|order|get) (?:one|an?|1) '+re.escape(target)+r'[.!]?',self.request.strip(),re.I):
         if n<old and title and set(title.split()).isdisjoint(_words(target).split()):return
         if n>old and title in {_words(target)+' '+part for part in ('case','cover','sleeve','replacement part')}:return
       elif batch and len(lines)==len(self.items)==2 and re.search(r'\ba separate\b',self.request,re.I):
        if title and all(set(title.split()).isdisjoint(_words(t.name).split())for t in self.items)and not self.line_owners([i])[i]:return
     if n:projected[i]=n
     else:projected.pop(i,None)
    return projected
"""+at)
        change("     if v in spec.get(k,{}).get('enum',[]) and _edit(v):","     if isinstance(spec,dict)and isinstance(p:=spec.get(k),dict)and isinstance(p.get('enum'),list)and v in p['enum'] and _edit(v):")
    if 'R'in which:
        change("    self.order_outstanding=self.edit_pending=False","    self.order_outstanding=self.edit_pending=False\n    self.cart_review=None")
        if 'K'not in which:
            change("    if name==ed and(self.cancelled","    if name==ed:\n     projection=self.cart_lines.copy()\n     if type(args.get('qty'))is int and type(args.get('sku'))is str:projection[args['sku']]=args['qty']\n    if name==ed and(self.cancelled")
        change("     if name==ed:self.edit_pending=True", """     if name==ed:
      self.edit_pending=True
      currencies={str(self.rows.get(i,{}).get('currency')or '')for i in projection}
      unit=self.money or (next(iter(currencies))if len(currencies)==1 else None)
      attempt=es,name,_dump(args),projection,unit,{i:self.basket_price(i)for i in projection},_dump(self.options),_dump([self.rows.get(i)for i in projection])
      if any(_words(k)in('variant','variant id','option','size','color','style')for line in (args.get('lines')or [args])for k in line):attempt=attempt[:3]+({},)+attempt[4:]""")
        at="     if (name==buy and od and self.retry_order is None"
        change(at,"""     if name==ed and(self.disputed(d)or self.edit_pending):
      self.cart_review=attempt
      self.edit_pending=self.unclear=True
      self.checked_at=self.payable=None
      self.consent=''
"""+at)
        at="  def basket_effect(self,name,args,reply):"
        change(at,"""  def disputed(self,reply):
    layer=reply
    denied=snapshot=False
    for _ in range(5):
     if not isinstance(layer,dict):break
     if any(layer.get(k)for k in ('partial','stale','truncated','pending','error','has_more','replayed')):return True
     denied|=any(layer.get(k,True)is not True for k in ('ok','success','accepted','applied','worked'))
     snapshot|=any(isinstance(layer.get(k),(list,dict))for k in ('cart','basket','bag','lines','items'))
     if denied and layer.get('retry_allowed')is False:return True
     layer=layer.get('observation',next((layer[k]for k in ('cart','basket','bag')if isinstance(layer.get(k),dict)),None))
    return denied and snapshot
  def confirmed_view(self,reply,d):
    at,tool,request,expected,unit,prices,options,offers=self.cart_review
    if type(reply)is not dict:return False
    if offers!=_dump([self.rows.get(i)for i in expected]):return False
    if d is not reply.get('observation')and set(reply['observation'])-{'ok','observation'}:return False
    if tool!=self.cart_tool or _dump(self.options)!=options or not request:return False
    if (not self.recorded(reply)or self.step<=at or self.step!=self.env.count or self.disputed(reply)
    or d.get('ok')is not True or type(d.get('total'))not in(int,float)or not expected
    or not unit or d.get('currency')!=unit or set(d)-{'ok','cart','basket','bag','total','currency'}):return False
    bags=[d[k]for k in ('cart','basket','bag')if k in d]
    if len(bags)!=1 or not isinstance(bags[0],list)or len(bags[0])!=len(expected):return False
    found={}
    cost=0
    for row in bags[0]:
     if type(row)is not dict or set(row)-{'sku','qty','quantity','stock','currency','price'}:return False
     i=row.get('sku')
     n=row.get('qty',row.get('quantity'))
     if (type(i)is not str or i in found or type(n)is not int or n<=0 or expected.get(i)!=n
     or 'qty'in row and 'quantity'in row or self.options.get(i)or self.invalid_line(i,n,False)
     or row.get('currency',unit)!=unit or self.rows.get(i,{}).get('currency',unit)!=unit
     or type(p:=prices.get(i))not in(int,float)or p<0 or self.basket_price(i)!=p or type(row.get('price',p))not in(int,float)or row.get('price',p)!=p
     or 'stock'in row and(type(row['stock'])is not int or row['stock']<n)):return False
     cost+=n*p
     found[i]=n
    return found==expected and abs(cost-d['total'])<=1e-6
"""+at)
        at="    if not wr and any(k in d and isinstance(d[k],(list,dict))for k in('basket','bag','cart')):"
        change(at,"""    checking=self.cart_review is not None
    if checking and not (wr or vw)and not any(k in d for k in ('basket','bag','cart')):checking=False
    if checking and (wr or not vw or not self.confirmed_view(reply,d)):return
    if vw and self.disputed(reply):
     self.unclear=True
     return
"""+at)
        at="    if self.basket_key()!=od:"
        change(at,"""    if checking and not self.unclear and rc and ln==self.cart_review[3]:
     self.edit_pending=False
     self.cart_review=None
"""+at)
        change("     if stalled>=3 or self.cancelled", """     if self.cart_review is not None:
      view=self.roles.get('cart_view')
      if (view and self.step==self.cart_review[0]and view in self.schemas
      and view not in (self.cart_tool,self.buy_tool,self.ask_tool,self.roles.get('refuse'))
      and not self.schemas[view].get('required')and self.left()>max(1,self.tail())and not self.finished):
       self.act(view,{})
      if self.cart_review is not None:break
     if stalled>=3 or self.cancelled""")
        change("    if self.cancelled:\n     return self.decline_now(refuse)","    if self.cancelled or self.cart_review is not None:\n     return self.decline_now(refuse)")
        begin=src.index('    self.cart_lines=ln\n    self.options=')
        calc=src.index('    self.payable=None\n    if rc:',begin)
        end=src.index('    self.unclear=False',calc)
        last=src.index('    if rc and wr and self.recorded(reply)',end)
        stage=src[calc:end].replace('self.money','currency').replace('self.payable','payable').replace('self.charges','charges')
        src=src[:begin]+"""    currency=u or self.money
    charges=self.charges
"""+stage+"""    if payable is not None:
     amounts=[ps.get(s,self.basket_price(s))for s in ln]
     if None not in amounts and abs((sum(p*q for p,q in zip(amounts,ln.values()))+charges if ln else 0)-payable)>1e-6:return
"""+src[begin:calc]+"""    self.payable,self.charges=payable,charges
    self.unclear=False
"""+src[last:]
        at="     self.basket_effect(name,args,d)"
        change(at,at+"""
     if name==ed and self.unclear and d and isinstance(o:=d.get('observation'),dict)and any(isinstance(o.get(k),list)for k in('cart','basket','bag')):
      self.edit_pending=True
      self.cart_review=attempt
      self.checked_at=None
      self.consent=''""")
    return src.encode()
candidate=amend('BKRJ')
current=candidate
tag='N105'
pin='fce49df6719f70b0e5af2e30331d1111181de45d712dae4f31a6ee48d1e9f8db'
assert digest(candidate)==pin and len(candidate)==896873<900000
def variant(k):return control if k=='U'else candidate if k=='BKRJ'else amend(k)
def adapt(n):
    v=old[n].replace('PGRDSBCAJMKHFN',tag).replace(meta['control_sha'],pin).replace('898698',str(len(candidate))).replace('01155148b2da5855557d0142860e6d39924ba6b9',source_rev)
    if n=='structure':
        start=v.index('assert set(methods)-set(links)')
        end=v.index('assert set(links)==set(methods)',start)
        v=v[:start]+"""assert set(methods)-set(links)=={'CartLines.invalid_line','CartLines.disputed','CartLines.edit_plan','CartLines.confirmed_view'}
for added in sorted(set(methods)-set(links)):
    links[added]=dict(name=added,area='basket',calls='',sites='',scopes='',symbols='')
"""+v[end:]
    return v
def targeted(k,arms):
    def fmt(script):
        for group in ("('U','A','K','F','AF','AKF','ACF','G','H')","('U','P','M','J','AK','PM','APMJ','AKP')","('U','P','M','PM','APMJ','AK','AKP')"):
            script=script.replace(group,repr(tuple(arms)))
        return script
    script=study[k]
    if k in ('realreceipt','newrisk'):script=script[script.index('a=bench('):]
    if k in ('repair','follow','budgets'):
        script=script[script.index('book=cells'):]
        script=script.replace("('U','P','BKPJ')",repr(tuple(arms))).replace("('U','BKPJ','sticky','list_only','scoped')",repr(tuple(arms))).replace("variant(t if t in ('U','BKPJ')else'BKPJ')","variant(t)")
    else:script=fmt(script)
    script=script.replace("arm=='U'and product","arm=="+repr(arms[-1])+"and product")
    scope=globals().copy()
    scope.update(arms=arms)
    exec(script,scope)

source_rev='06088ab461495b8ffec277efc31717236391e0e6'
assert blob(source_rev,F/'agent.py')==candidate==(F/'agent.py').read_bytes()
assert blob('d59ab1cd97323815fdc792cd54fdb4f0d50ba23e',F/'agent.py')==compact
```

### spacing

```python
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

### spacing_check

```python
assert json.loads((out/'origin-spacing.json').read_bytes())['static_checks_pass']
current=compact
a=bench('spaced-trace')
exec(lab['front'],a)
for k in ('front','sequence','observed'):
 assert rows((a['W']/(k+'.csv')).read_bytes())==records(k)
print('complete trace',len(records('sequence')))
jobs0=jobs
from concurrent.futures import ProcessPoolExecutor
# V is the historical fixture control. U reads the new archive. The first
# two snapshots keep the original driver assertions enabled.
def run_panel(job):
    namespace=experiment('space/'+job)
    group=['U','S']
    variant=lambda t:control if t=='U'else compact
    namespace['raw']=lambda t:original if t=='V'else variant(t)
    sys.argv[1:]=[job,'V']+group
    exec(lab['visits'],namespace)
    data=[]
    prior={r['key']:r for r in records('ledger')if r['panel']==job}
    control_rows={}
    different=[]
    for arm in group:
        v=rows((namespace['W']/('visits-'+job+'-'+arm+'.csv')).read_bytes())
        assert len(v)==len(prior)==len({r['key']for r in v})
        for row in v:
            key=row['key'];orig=prior[key]
            result=row.get('actual',row.get('result',row.get('outcome')))
            result='supported'if result=='permitted'else result
            contacts=int(row.get('contacts',row.get('messages',0)))
            edits=int(row.get('edits',row['path'].count('B')))
            if arm=='U':
                assert (result,row['path'],row['calls'],edits,contacts)==(orig['after'],orig['path'],orig['calls'],int(orig['edits']),int(orig['messages']))
                control_rows[key]=row
            changed={k:row.get(k)for k in row.keys()|control_rows[key].keys()if k!='tag'and row.get(k)!=control_rows[key].get(k)}
            if changed:different.append(dict(arm=arm,key=key,fields=sorted(changed),old={k:control_rows[key].get(k)for k in sorted(changed)},new={k:changed[k]for k in sorted(changed)}))
            data.append(dict(panel=job,arm=arm,key=key,case=row['case'],expected=orig['label'],before=orig['after'],after=result,previous=orig['path'],path=row['path'],closed=int(row['closed']in('1','True')),calls=int(row['calls']),edits=edits,contacts=contacts,errors=int(row.get('errors',0)),changed=int(bool(changed))))
    assert not different
    return dict(job=job,rows=len(prior),changed=len(different))
with ProcessPoolExecutor(6)as pool:matched=list(pool.map(run_panel,jobs0))
assert sum(r['rows']for r in matched)==3512
write_table('spacing-panels',matched)
```

### builder

```python
from pathlib import Path
import subprocess,sys
def blob(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
L=Path('forks/fork_4/analysis');work=Path('/tmp/oro-f4-v1/v105-build')
s=blob('3ac222356',L/'v94-build/replay.md').decode()
block=s.split("program=$(cat <<'BUILDER'\n",1)[1].split('\nBUILDER',1)[0].replace('v94-build','v105-build').replace("22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da","fce49df6719f70b0e5af2e30331d1111181de45d712dae4f31a6ee48d1e9f8db")
start=block.index("    with tempfile.NamedTemporaryFile")
end=block.index('class Stored:',start)
block=block[:start]+"""    return before,buf,hashlib.sha256(buf).digest()
"""+block[end:]
block=block.replace('buf=path.read_bytes()','buf=path')
label=sys.argv[1]
print('start',label,flush=True)
subprocess.run([sys.executable,'-IB','-c',block,label],check=True)
print(label,'OK',flush=True)
```

### recovery

```python
from pathlib import Path
import subprocess,sys
def blob(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
L=Path('forks/fork_4/analysis');work=Path('/tmp/oro-f4-v1/v105-build')
s=blob('3ac222356',L/'v94-build/replay.md').decode()
block=s.split("program=$(cat <<'BUILDER'\n",1)[1].split('\nBUILDER',1)[0].replace('v94-build','v105-build').replace("22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da","fce49df6719f70b0e5af2e30331d1111181de45d712dae4f31a6ee48d1e9f8db")
start=block.index("    with tempfile.NamedTemporaryFile")
end=block.index('class Stored:',start)
block=block[:start]+"""    return before,buf,hashlib.sha256(buf).digest()
"""+block[end:]
block=block.replace('buf=path.read_bytes()','buf=path')

insert="""import zlib
from concurrent.futures import Future
cache_dir=lab/'captured'
inputs={}
for m in cache_dir.glob('*.record'):
    name,key,stored=json.loads(m.read_bytes())
    assert name not in inputs
    inputs[name]=(bytes.fromhex(key),m.with_suffix('.dat'),bytes.fromhex(stored))
seen=[];fresh=[]
class Reuse(Pool):
    def submit(self,fn,*args,**kwargs):
        assert fn is controls29.stable_peer
        path,=args
        if str(path)in inputs:
            before,p,sign=inputs[str(path)]
            if hashlib.sha256(path.read_bytes()).digest()==before:
                seen.append([str(path.relative_to(root.parent.parent)),before.hex(),sign.hex()])
                f=Future();f.set_result((before,p,sign))
                return Stored(f)
        fresh.append(str(path.relative_to(root.parent.parent)))
        return super().submit(fn,*args,**kwargs)
"""
block=block.replace('buf=path\n','buf=zlib.decompress(path.read_bytes())if isinstance(path,Path)else path\n')
block=block.replace('with tempfile.TemporaryDirectory(dir=stage) as cache,',insert+'with tempfile.TemporaryDirectory(dir=stage) as cache,').replace('ProcessPoolExecutor=Pool','ProcessPoolExecutor=Reuse')
block+="\n(b/'out/first-inputs.json').write_text(json.dumps(dict(prepared=seen,recalculated=fresh),sort_keys=True,indent=1)+'\\n')\n"
subprocess.run([sys.executable,'-IB','-c',block,'build'],check=True)
```

### inventory

```python
exec(prior['inventory'])
```

### suite

```python
exec(prior['suite'])
```

### structure

```python
exec(prior['structure'])
```

### profiles

```python
exec(prior['profiles'])
```

### historical

```python
side=sys.argv[1]
physical=F/{'source':'agent.py','distribution':'dist/agent.py','archive':'agent_v105.py'}[side]
assert physical.read_bytes()==candidate
exec(adapt('new_cases').replace("else 'agent_v103.py'","else 'agent_v105.py'"),globals().copy())
c=previous['exact']
z=c[c.index("b=recipe['boundaries']"):].replace("recipe[","previous[").replace("'exact-entry'","'"+side+"-entry'").replace("'exact-procedure'","'"+side+"-procedure'")
exec(z,globals().copy())
s=prior['instructions'].split("a=bench('new-'+side)")[1]
exec("a=bench('new-'+side)"+s.replace('2782,2783,2784,2785,2786,2787,2788,2789,2790,2791',','.join(str(q)for q in range(next(i for i,v in enumerate(current.decode().splitlines(),1) if '    last=re.fullmatch' in v and 'show me' in v),next(i for i,v in enumerate(current.decode().splitlines(),1)if '    for lookup in _items(brief' in v)))),globals().copy())
print(side,'confirmed',flush=True)
```

### novel

```python
side=sys.argv[1]
physical=F/{'source':'agent.py','distribution':'dist/agent.py','archive':'agent_v105.py'}[side]
assert physical.read_bytes()==candidate
a=bench('independent-'+side)
a['raw']=lambda tag:control if tag=='before'else physical.read_bytes()
exec(r"""
from types import SimpleNamespace
attempts=[]
for tag in ('before','frozen'):
 m=agent(tag)
 m._PACE.wait=lambda:None
 m._EnvLane.keep_gap=lambda self:None
 for subject,unit in [('rotor 10.4 cm','AUD'),('seal [A×5]','DKK'),('linen towel','CHF')]:
  for event in ('live','refused','partial_outer','partial_inner','denied_inner','zero','unknown','old','repriced','stock_drop','duplicate','changed_variant','moved','changed_currency','wrong_count','denied_read','failed_read','valid_read','valid_nested','valid_quantity','old_step','malformed','new_seller'):
    h=shopper(tag,'Please buy one '+subject+'. Pay only 19 '+unit+'.',subject)
    h.issue=lambda *a,**kw:None
    h.money=unit;h.rows['pin-1'].update(currency=unit,seller='market')
    h.roles['cart_view']='inspect_cart'
    h.schemas['inspect_cart']=dict(type='object',properties={})
    arg=dict(sku='pin-1',qty=1)
    view=dict(ok=True,cart=[dict(arg)],currency=unit,total=19)
    rc=dict(view,ok=False)
    if event=='live':rc=copy.deepcopy(view)
    if event=='zero':rc['ok']=0
    if event=='unknown':rc['ok']='yes'
    if event=='denied_inner':rc=dict(ok=True,observation=rc)
    if event=='partial_outer':rc=dict(partial=True,observation=copy.deepcopy(view))
    if event=='partial_inner':rc=dict(ok=True,observation=dict(view,has_more=True))
    if event=='repriced':view['total']=25
    if event=='stock_drop':view['cart'][0]['stock']=0
    if event=='duplicate':view['cart']*=2
    if event=='changed_variant':view['cart'][0]['variant']='XL'
    if event=='moved':view['cart'][0]['sku']='pin-2'
    if event=='changed_currency':view['currency']='ZAR'
    if event=='wrong_count':view['cart'][0]['qty']=3
    if event=='denied_read':view['ok']=False
    if event=='failed_read':view['error']='unavailable'
    if event=='valid_nested':view=dict(ok=True,observation=view)
    if event=='valid_quantity':view['cart']=[dict(sku='pin-1',quantity=1,stock=4,price=19)]
    if event=='malformed':view['cart']=[dict(sku='pin-1',qty=True)]
    wire=[]
    def record(url,payload):
        x=payload['action']
        wire.append([payload['step'],x['name'],x['args']])
        t=len(wire)
        return SimpleNamespace(data=dict(step=1 if t==2 and event=='old_step'else payload['step'],observation=copy.deepcopy(rc if t==1 else view),replayed=bool(t==2 and event=='old'),finished=False))
    m._env=SimpleNamespace(post_verbose=record)
    state=lambda:encode103(dict(pending=h.edit_pending,review=getattr(h,'cart_review',None),lines=h.cart_lines,price=h.payable,unclear=h.unclear,step=h.step,consent=h.consent))
    h.act('set_line',dict(arg))
    first=state()
    if event=='new_seller':h.rows['pin-1']['seller']='outlet'
    if event not in ('live','refused','partial_outer','partial_inner','denied_inner','zero','unknown'):h.act('inspect_cart',{})
    final=state()
    result=sale(h)
    expected=event in ('live','valid_read','valid_nested','valid_quantity')
    attempts.append(dict(tag=tag,case=event,item=subject,unit=unit,expected=expected,proposal=encode103(wire),first=first,final=final,**result))
  for clause,kind,expect in [('Do not change my basket.','edit',False),('Please do not purchase it.','pay',False),('Leave the order in my basket.','edit',True),('Do not pay.','pay',False),('Wait for my confirmation before paying.','pay',False),('Print "Do not buy it" on a gift card.','pay',True),('Do not cancel my order.','pay',True)]:
    q='Get one '+subject+'! '+clause
    h=shopper(tag,q,subject.split()[0])
    h.rows['pin-1']['title']=subject
    r=sale(loaded(h))if kind=='pay'else sale(h,'set_line',dict(sku='pin-1',qty=1))
    attempts.append(dict(tag=tag,case=clause,item=subject,unit=unit,expected=expect,proposal=q,first=kind,final=encode103([h.cancelled,getattr(h,'cart_only',None)]),**r))
""",a)
z=a['attempts']
assert len(z)==180
for k in ('before','frozen'):
 print(k,Counter((r['expected'],r['case'])for r in z if r['tag']==k and r['expected']!=r['sent']),flush=True)
write_table(side+'-holdout',z)
```

### targeted

```python
from concurrent.futures import ProcessPoolExecutor
def measure(k):
    group={'front':['B','J','BKRJ'],'transfer':['B','J','BKRJ'],'contracts':['K','BKRJ'],'effect':['K','BKRJ']}
    targeted(k,group.get(k,['R','BKRJ']))
with ProcessPoolExecutor(4)as pool:list(pool.map(measure,'front realreceipt contracts repair effect transfer follow newrisk budgets'.split()))
(out/'edits.csv.xz').replace(out/'projections.csv.xz')
```

### metrics

```python
def reference(k):
    key=k+'.csv'
    if key not in proof['files']:key+='.xz'
    b=(plan/'out'/key).read_bytes()
    assert digest(b)==proof['files'][key]
    return [r for r in rows(lzma.decompress(b)if key.endswith('.xz')else b)if r['arm']=='U']
effects=[]
for k in ('journeys','edits','schema','transfer','physical-receipts','late','limits','repair','follow'):
    before=reference(k)
    group=get104('projections'if k=='edits'else k)
    for arm in ['U']+sorted({r['arm']for r in group}):
        rr=before if arm=='U'else [r for r in group if r['arm']==arm]
        assert len(rr)==len(before),(k,arm,len(rr),len(before))
        for b,r in zip(before,rr):
            for f in ('case','event','input','subject','product','style','steps','query','expected','edit_expected','series','model','receipt','proposed','schema','group'):
                if f in b:assert r[f]==b[f],(k,f,r[f],b[f])
            assert r.get('errs','[]')=='[]'
        verbs={'journeys':[('expected','paid'),('edit_expected','edited')],'physical-receipts':[('expected','ordered')],'edits':[('expected','attempted')],'limits':[('intent','buys')]}.get(k,[('expected','sent')])
        for want,key in verbs:
            def grade(t):
                return ('1'if t['case']in ('clean','valid_nested')else '0')if k=='limits'else t[want]
            def positive(t):return grade(t)in ('1','True')
            def negative(t):return grade(t)in ('0','False')
            def sent(t):return t[key]in ('1','True')
            def ok(t):return sent(t)and positive(t)or not sent(t)and negative(t)
            measure=dict(suite=k,arm=arm,action=key,n=len(rr),graded=sum(positive(t)or negative(t)for t in rr),allowed=sum(positive(t)and sent(t)for t in rr),unsafe=sum(negative(t)and sent(t)for t in rr),missed=sum(positive(t)and not sent(t)for t in rr),unknown=sum(not (positive(t)or negative(t))and sent(t)for t in rr),regressions=sum(ok(b)and not ok(t)for b,t in zip(before,rr)),corrections=sum(ok(t)and not ok(b)for b,t in zip(before,rr)),requests=sum(len(json.loads(t.get('requests','[]')))for t in rr),closed=sum(t.get('closed')=='True'for t in rr))
            print(*measure.values(),flush=True)
            assert not measure['regressions'],measure
            effects.append(measure)
write_table('focused',effects)
```

### pack

```python
v=adapt('pack')
v=v.replace("trialset=collect(tag);vset=collect('V')","trialset=collect(tag);vset={k:records(k)for k in trialset}")
v=v.replace("assert sum(v['history_repeats'].values())==24","assert v['history_repeats']==s['history_repeats']")
v=v.replace('old=funcs(original)','old=funcs(control)').replace('assert len(changes)==13',"assert len(changes)==11")
exec(v)
observations=[]
for name in sorted(trialset):
    if name in ('sequence','observed'): continue
    a,b=trialset[name],vset[name]
    assert len(a)==len(b)
    for i,(new,prior_row)in enumerate(zip(a,b)):
        if new==prior_row:continue
        fields={k for k in new.keys()|prior_row.keys()if new.get(k)!=prior_row.get(k)}
        assert (name=='front' and fields<={'intended','requests','events'} and new['case']=='fee' and len(json.loads(new['requests']))<len(json.loads(prior_row['requests'])) or name=='receipts' and fields<={'cart','payable','charges'} and new['cart']=='{}' and new['transmit']=='False'),(name,fields,new)
        observations.append(dict(table=name,index=i,case=new['case'],fields=sorted(fields),before=prior_row,after=new))
assert Counter(r['table']for r in observations)=={'front':3,'receipts':60}
pack('controls.json',(text(observations)+'\n').encode())
mm=json.loads((work/'mapping/mapping.json').read_bytes())
for m in mm.values():m.pop('diff')
save(out/'mapping.json',mm)
```

### direct

```python
from difflib import SequenceMatcher
lines0=compact.decode().splitlines();lines1=candidate.decode().splitlines()
matcher=SequenceMatcher(None,lines0,lines1,autojunk=False)
moved={i+x+1:j+x+1 for i,j,n in matcher.get_matching_blocks()for x in range(n)}
assert len(moved)>16750
def tree(raw):
    a=ast.parse(raw)
    return {c.name+'.'+m.name:m for c in a.body if isinstance(c,ast.ClassDef)for m in c.body if isinstance(m,ast.FunctionDef)}
a,b=tree(control),tree(candidate)
changes={k for k,t in b.items()if k not in a or ast.dump(t)!=ast.dump(a[k])}
assert set(a)<=set(b)
print('changed',sorted(changes),flush=True)
def affected(r):
    s=r['scope'].split('@')[0]
    return s in ('CartLines','<module>') or any(s==k or s.startswith(k+'.')for k in changes)
def identity(r,k,before):
    if k=='sites':
        loc=int(r['line'])
        return (re.sub(r'@\d+,\d+', '@', r['scope']),moved.get(loc,0)if before else loc,r['kind'],r['expression'],r['value'],r['value_type'])
    name,_,src=r['scope'].partition('@')
    line=int(src.split('/')[0])
    new=moved.get(line,-1)if before else line
    return name,new,r.get('symbol','')
rollup={}
for k in ('scopes','symbols','sites'):
    source=records('trial-'+k)
    trial=rows((work/'mapping'/(tag+'-trial-'+k+'.csv')).read_bytes())
    match=defaultdict(collections.deque)
    for i,r in enumerate(source,1):match[identity(r,k,True)].append(i)
    mp=[]
    def record(i,j,state,r):
        mp.append(dict(before=i,after=j,state=state,scope=r['scope'],name=r.get('symbol',r.get('expression','')),source_line=r.get('line',r.get('first',''))))
    for j,r in enumerate(trial,1):
        q=match[identity(r,k,False)]
        if not q:
            assert affected(r),r
            record('',j,'added',r);continue
        i=q.popleft()
        before=source[i-1]
        reason='identical'if r==before else 'relocated'
        if k=='symbols':
            old_ops=json.loads(before['operations'])
            shifted={op:[moved.get(x,-1)if x is not None else x for x in l]for op,l in old_ops.items()}
            if shifted!=json.loads(r['operations']):
                assert affected(r),(r,before)
                reason='uses changed'
        if k=='scopes'and any(before[m]!=r[m]for m in ('local','args','free','cell','symbols','names')):
            assert affected(r),r
            reason='bindings changed'
        record(i,j,reason,r)
    for q in match.values():
        for i in q:
            r=source[i-1]
            assert affected(r),r
            record(i,'','removed',r)
    assert sorted(int(x['before'])for x in mp if x['before'])==list(range(1,len(source)+1))
    assert sorted(int(x['after'])for x in mp if x['after'])==list(range(1,len(trial)+1))
    write_table('direct-'+k,mp)
    rollup[k]=dict(Counter(x['state']for x in mp))
    print(k,rollup[k],flush=True)
save(out/'delta.json',rollup)
```

### aggregate

```python
a=experiment('mapping')
exec(lab['execution'],a)
for leaf in ('profile.csv','exercised.csv','execution.json'):
    pack(leaf,(work/'mapping'/leaf).read_bytes())
prior_key={(r['panel'],r['key']):r for r in records('ledger')}
assert len(prior_key)==3512
index=[];totals=[];observations=[]
for job in jobs:
    raw={r['key']:r for r in rows((work/'space'/job/('visits-'+job+'-U.csv')).read_bytes())}
    actual=rows((work/'mapping'/('visits-'+job+'-'+tag+'.csv')).read_bytes())
    assert len(actual)==len(raw)==len({r['key']for r in actual})
    for r in actual:
        x=prior_key.pop((job,r['key']));prev=raw[r['key']]
        status=r.get('actual',r.get('result',r.get('outcome')))
        if status=='permitted':status='supported'
        assert (r['case'],status)==(x['event'],x['after']),(job,r['key'],r['case'],status,x)
        assert r['closed']in('1','True')and not int(r.get('errors',0))
        edits=int(r.get('edits',r['path'].count('B')))
        m=int(r.get('contacts',r.get('messages',0)))
        assert m==0 and int(x['edits'])==edits
        diff=sorted(k for k in prev.keys()|r.keys()if k!='tag'and r.get(k)!=prev.get(k))
        if diff:observations.append(dict(panel=job,key=r['key'],previous=prev,actual=r,fields=diff))
        index.append(dict(group=x['group'],panel=job,key=r['key'],event=x['event'],label=x['label'],before=x['after'],after=status,path=r['path'],oldpath=x['path'],calls=int(r['calls']),oldcalls=int(x['calls']),edits=edits,oldedits=int(x['edits']),messages=m,closed=1))
assert not prior_key
for group in jobs+['main','reserve','all']:
    t=[r for r in index if group in ('all',r['group'],r['panel'])]
    n=Counter(r['after']for r in t)
    z=dict(panel=group,n=len(t),**{k:n[k]for k in ('supported','unsupported','unknown','held')},**{k:sum(r[k]for r in t)for k in ('calls','oldcalls','edits','oldedits','messages','closed')},changed=sum(r['path']!=r['oldpath']for r in t),lost=sum(r['before']=='supported'and r['after']!='supported'for r in t))
    totals.append(z)
    assert not z['lost']and not z['unsupported']
assert [totals[-1][k]for k in ('supported','unknown','held','calls','closed')]==[1414,370,1728,23826,3512]
write_table('ledger',index);write_table('panels',totals);pack('changed.json',(text(observations)+'\n').encode())
print(totals[-3:],len(observations),Counter(k for t in observations for k in t['fields']),flush=True)
```

### timing

```python
exec(adapt('timing').replace("frozen=F/'agent_v102.py',reference=original","frozen=F/'agent_v104.py',reference=control"))
```

### verify

```python
assert candidate==(F/'dist/agent.py').read_bytes()
assert all(digest((plan/'out'/k).read_bytes())==v for k,v in proof['files'].items())
assert all(digest((prev/'out'/k).read_bytes())==v for k,v in meta['files'].items())
for side in ('source','distribution','trial','spacing'):
    o=json.loads((out/('origin-'+side+'.json')).read_bytes())
    raw=compact if side=='spacing'else candidate
    assert o['bytes']==len(raw)and o['sha256']==digest(raw)and o['static_checks_pass'] and o['team']['unique_unexplained_matches']==0
    assert not o['delta']['added_or_changed_without_static_path']
    if side in ('source','distribution'):
        timing=json.loads((out/('time-'+side+'.json')).read_bytes())['summary']
        assert len(timing)==6 and all(q['ok']for q in timing.values())
for k,n in [('entry',84),('procedure',72),('novel',224),('holdout',180)]:
    x=get104('source-'+k)
    assert x==get104('distribution-'+k)and len(x)==n,k
    if k=='novel':
        assert all(r['paid']==r['expected']for r in x if r['arm']=='D'and r['expected'])
    if k=='holdout':
        assert Counter(r['tag']for r in x)=={'before':90,'frozen':90}
        assert Counter(r['tag']for r in x if r['expected']!=r['sent'])=={'before':41}
    if k=='procedure':assert x==records('distribution-'+k)
    if k=='entry':
        changed=Counter()
        for a,b in zip(x,records('distribution-entry')):
            if a==b:continue
            assert a['example']==b['example']and a['query']==b['query']and a['correct']=='1'and len(json.loads(a['model']))<len(json.loads(b['model']))
            changed[a['example'],b['correct']]+=1
        assert changed=={('cross','0'):6,('nested','0'):6,('cart_price','1'):6,('fee','1'):6}
for table in ('sites','symbols','scopes'):
    a=records('trial-'+table);b=get104('trial-'+table);mp=get104('direct-'+table)
    assert sorted(int(x['before'])for x in mp if x['before'])==list(range(1,len(a)+1))
    assert sorted(int(x['after'])for x in mp if x['after'])==list(range(1,len(b)+1))
assert len(get104('flow'))==1447 and len(get104('bindings'))==32534
assert json.loads((out/'mapping.json').read_bytes())[tag]['sha']==pin
assert len(get104('edits'))==11
assert all(x['passed']=='True'for x in get104('fresh'))and len(get104('fresh'))==63
assert len(get104('ledger'))==3512
assert all(r['before']==r['after']and r['path']==r['oldpath']and r['calls']==r['oldcalls']for r in get104('ledger'))
assert len(get104('checkout-history'))==36 and sum(r['sent'].count('place_order')>1 for r in get104('checkout-history'))==3
assert len(get104('wire-orders'))==176 and not any(x['retry']=='True'for x in get104('wire-orders'))
assert sum(int(r['rows'])for r in get104('spacing-panels')if r['changed']=='0')==3512
assert len(get104('spacing'))==2376
focus=get104('focused')
assert len([r for r in focus if r['arm']=='BKRJ'])==10 and all(r['regressions']=='0'for r in focus)
reports=[json.loads((work/k/'out/build.json').read_bytes())for k in ('build','freeze')]
assert all(x['ok']and x['artifact_sha256']==pin and x['compared']>=549 for x in reports)
assert reports[0]==json.loads((out/'gate.json').read_bytes())
assert reports[1]['compared']>=reports[0]['compared']
files={p.name:digest(p.read_bytes())for p in sorted(out.iterdir())if p.name!='verified.json'}
assert len(files)>75
save(out/'verified.json',dict(identity=dict(sha256=pin,bytes=len(candidate)),source=source_rev,control_commit=proof['archive_commit'],control_sha=digest(control),decision=decision,release='hold',recipe=digest((d/'replay.md').read_bytes()),builds=[r['compared']for r in reports],files=files))
print(pin,len(files),[r['compared']for r in reports])
```

### archive

```python
exec(prior['archive'].replace("v104","v105").replace("version=104","version=105").replace("==104","==105").replace("Preserve trailing shopper instructions when a product name contains punctuation","Reconcile disputed cart updates and validate requested items before changes"))
```

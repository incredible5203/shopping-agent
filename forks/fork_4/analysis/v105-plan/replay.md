# Reproduce the post-freeze study on fork_4 v104

Use an isolated checkout of this decision in the private repository. Run from its root with Python assertions enabled. Inputs are the local source and historical fixture files pinned in the common cell. No API credentials, external evaluation, merchant tools or paid model calls are needed. A clean replay uses the serial cell order below. Some independent steps used separate worker processes in the original run.

```bash
python3 -IB - <<'RUN'
from pathlib import Path
import sys,subprocess,re
doc=Path('forks/fork_4/analysis/v105-plan/replay.md').read_text()
parts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M))
for k in parts:
    if k=='common':continue
    print(k,flush=True)
    subprocess.run([sys.executable,'-IB','-'],input=(parts['common']+'\n'+parts[k]).encode(),check=True)
RUN
```

The archive is the only control for decision differences. The old panel driver retains its historical V self-check before testing U and newer changes. Diagnostic cells inherited from earlier plans use local letters defined inside the cell. Entry trials replace the inference and merchant transports with controlled proposals and receipts. They preserve the actual request, rereading, interpretation, tool dispatch and exception handling. Source variants live only in memory or temporary directories. File counts, control identities, per-key outcomes, unchanged capability controls and adverse findings are checked by the final cell.

### common

```python
from pathlib import Path
import sys,os,ast,json,hashlib,io,csv,lzma,re,itertools,functools,collections,subprocess
from collections import Counter,defaultdict
F=Path('forks/fork_4');L=F/'analysis'
freeze='d851645967e59455b23665c4f96cf72106f21ef2'
def blob(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
def digest(b):return hashlib.sha256(b).hexdigest()
def cells(b):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",b.decode(),re.S|re.M))
d=L/'v104-build'; archive=F/'agent_v104.py'
version=json.loads(blob(freeze,archive.with_suffix('.json')))
evidence=version['build_commit']
verified=json.loads(blob(evidence,d/'out/verified.json'))
art=version['artifact']['sha256']
guide=blob(evidence,d/'replay.md')
assert digest(guide)==verified['recipe'] and digest(archive.read_bytes())==art
assert all(digest((d/'out'/k).read_bytes())==v for k,v in verified['files'].items())
build=cells(guide)
exec(build['common'])
assert archive.read_bytes()==candidate==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
current=archive.read_bytes()
work=Path('/tmp/oro-f4-v1/v105-plan')
work.mkdir(parents=True,exist_ok=True)
plan=L/'v105-plan';out=plan/'out';out.mkdir(parents=True,exist_ok=True)
def records(k):
    p=d/'out'/(k+'.csv')
    return rows(p.read_bytes()if p.exists()else lzma.decompress((p.parent/(p.name+'.xz')).read_bytes()))
jobs0=jobs.copy()

def variant(code):
    s=current.decode()
    def change(a,b):
        nonlocal s
        assert s.count(a)==1,(a,s.count(a))
        s=s.replace(a,b)
    if 'A'in code:
        at='    if last:\n     tail=re.sub('
        change(at,r"""    if not last and len(self.items)==1:
     last=re.fullmatch(r"(?:please )?(?:buy|order|get|find) (?:one|an?|1) [\w /+×″()\[\]-]+(?:\.[\w/+×″()\[\]-]+)*[.!] (?:please )?([^.!?]+)[.!]?",command)
"""+at)
    if 'C'in code:
        at="     for line in args.get('lines',[])if type(args.get('lines'))is list else [args]:"
        change(at,"     ids=set()\n"+at)
        at="      if isinstance(i,str)and type(n)is int:\n       old=self.cart_lines.get(i,0)"
        change(at,"""      if isinstance(i,str)and any(k in line for k in ('qty','quantity','delta')):
       if type(n)is not int or i in ids or i not in self.rows and n>0:return self.blocked('invalid line')
       ids.add(i)
"""+at)
        change("       kind=self.edit_kind(name,args)\n       if kind in('add','delta'):","       kind='delta'if 'delta'in line else self.edit_kind(name,args)\n       if kind in('add','delta'):")
    if 'K'in code:
        at="     for line in args.get('lines',[])if type(args.get('lines'))is list else [args]:"
        change(at,"""     spec=self.schemas.get(name,{})
     if 'lines'in args and isinstance(z:=spec.get('properties',{}).get('lines'),dict):spec=z.get('items')
"""+at)
        at="      if isinstance(i,str)and type(n)is int:\n       old=self.cart_lines.get(i,0)"
        change(at,"""      if isinstance(spec,dict)and isinstance(i,str):
       for field in ('qty','quantity','delta'):
        if isinstance(p:=spec.get('properties',{}).get(field),dict)and p.get('type')=='integer'and field in (spec.get('required')or[]):
         if type(line.get(field))is not int or set(line)-set(spec['properties'])and spec.get('additionalProperties')is False:return self.blocked('invalid line')
"""+at)
        change("       kind=self.edit_kind(name,args)\n       if kind in('add','delta'):","       kind='delta'if set(line)=={'sku','delta'}else self.edit_kind(name,args)\n       if kind in('add','delta'):")
    if 'F'in code:
        change("      for r in (row,row.get('facts')):\n       if isinstance(r,dict)and any(_words(a)==key","      for r in (row,row.get('facts'),row.get('specifications'),row.get('attributes')):\n       if isinstance(r,dict)and any(_words(a)==key")
    if 'G'in code:
        at="    if len(self.items)!=1:return False\n    if n>self.items[0].qty:return True"
        change(at,"""    if getattr(self,'source_lines',False):
     owners=[j for j,t in self.numbered if t.name.casefold()==str(row.get('title','')).casefold()]
     if len(owners)!=1:return True
     for j,need in self.needs_now():
      k,_,v=need.partition(':')
      if j==owners[0]and re.fullmatch('[a-zA-Z]+',v.strip())and {x.casefold()for r in(row,row.get('facts'),row.get('specifications'),row.get('attributes'))if type(r)is dict for a,x in r.items()if _words(a)==_words(k)and type(x)is str}!={v.strip().casefold()}:return True
"""+at)
    if 'R'in code:
        at="       if flags=={True}:return self.blocked('line uncertain')"
        change(at,"       if self.rows.get(i,{}).get('checkout_allowed')is False or flags=={True}:return self.blocked('line uncertain')")
    if 'Q'in code:
        at="    if not edit and self.basket_price(i)is None and self.payable is None:return True"
        change(at,"""    if not edit:
     if self.basket_price(i)is None:return True
     if type(self.cart_view)is dict and type(z:=self.cart_view.get('products'))is list and any(type(x)is dict and x.get('sku')==i and x.get('price')!=self.basket_price(i)for x in z):return True""")
    if 'H'in code:
        at="    title=row.get('title')\n    if (type(title)is str and re.fullmatch('[a-z ]+',name,re.I)"
        change(at,"    title=row.get('title')\n    if type(title)is str and title.casefold()!=name.casefold():return True\n    if (type(title)is str and re.fullmatch('[a-z ]+',name,re.I)")
    return s.encode()
arms=['U','A','C','F','G','R','Q','H','ACF','ACG','GRQ','GRQH','ACFRQ','K','AKF','AF']
```

### postpanels

```python
from concurrent.futures import ProcessPoolExecutor
# V is the historical fixture control. U reads the new archive. The first
# two snapshots keep the original driver assertions enabled.
def run_panel(job):
    namespace=experiment('panels/'+job)
    group=['U','A','C','F','G','R','Q','H','ACF','ACG','ACFRQ','K','AKF','AF']
    assert all(len(variant(k))<900000 for k in group)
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
    write_table('panel-'+job,data)
    pack('diff-'+job+'.json',(text(different)+'\n').encode())
with ProcessPoolExecutor(6)as pool:list(pool.map(run_panel,jobs0))
```

### postmap

```python
exec(previous['forward'])
s=previous['definitions'].split('    return s.encode()\n')[-1]
s=s.replace("('U','D','S','DS','DST','DSTX')",'arms').replace('src=patch(arm)','src=variant(arm)').replace("'CatalogRows.absorb.<locals>.walk'","'CartLines.invalid_line'")
exec(s)
assert len(modes)==len(arms)*1443
print(len(modes))
```

### front

```python
def run_front():
    a=bench('walk')
    src=previous['entry'].split('exec(r"""')[0]
    exec(src,globals(),scope:={'bench':lambda job:a})
    # Expand the fixture before agent_main. Product and model are separate inputs.
    code=scope['src']
    code=code.replace("obj=dict(query=query,",r"""
    row.update(incoming)
    if remove:
        for k in remove:row.pop(k,None)
    if override:query=override
    obj=dict(query=query,""")
    code=code.replace("wire=[];asks=[]",r"""brief['items'][0]['name']=draft
    if requirements is not None:brief['items'][0]['musts']=list(requirements)
    wire=[];asks=[]""")
    code=code.replace("if case=='fee':result.update", "result.update(receipt)\n            if case=='fee':result.update")
    code=code.replace("dict(query='brass pin')","dict(query=product)")
    code=code.replace("print(case,style,steps,len(values),stage,[a[1]for a in wire],dat['errs'][:154],flush=True)","pass")
    code=code.replace("info.update(step=h.step,finished=h.finished)","info.update(step=h.step,finished=h.finished,observed=getattr(h,'rows',None),full=getattr(h,'full',None),authority=[getattr(h,k,None)for k in ('order_outstanding','edit_pending','approved_scope','stale_order')])")
    code=code.replace("m.Heron.ask_brief=brief_stub;m.Heron.ask=ask","m.Heron.ask=ask").replace("asks.append(kind);return {}","asks.append(kind)\n        if kind.startswith('brief'):return copy.deepcopy(brief)\n        return {}").replace('m.Heron.issue=lambda *a,**kw:None',"m.Heron.issue=lambda self,kind,*a,**kw:SimpleNamespace(hold=False)if kind=='forbid'else None")
    code=code.replace("'read_request','read_items'","'ask_brief','reread_brief','read_forbidden','read_request','read_items','merge_twins','bind_fits','read_budget','read_process','read_limits','first_moves','next_ask','invalid_line','choice_ready','order_key','stopped','record'")
    exec(code,a)
    paths=[];track=[]
    for arm in arms:
        a['system']=a['ctx']['agent'](variant(arm))
        for product in ('cartridge 1.7','clasp [M]','drip tray'):
            item=product.split()[0]
            buy='Please buy one '+product+'! '
            spec='Buy one '+product+' with material: brass.'
            field=['material: brass']
            tests=[
             ('clean',1,1),('halt',0,0),('veto',0,0),('cancel_it',0,0),('quoted',None,None),('label',1,1),
             ('conflict',0,1),('cross',0,0),('nested',0,0),('missing_fact',0,0),('missing',0,None),('change',0,1),('fee',0,1),('cart_price',0,1),
             ('draft_short',0,0,buy+'Do not purchase it.',item),
             ('draft_wrong',0,0,buy+'Do not change my cart.','generic'),
             ('two_clauses',0,0,buy+'Wait. Do not purchase it.',item),
             ('declined',0,0,buy+'I changed my mind. Cancel this order.',product),
             ('quoted_stop',1,1,buy+'Print "Do not purchase it." on the label.',product),
             ('wait',0,1,buy+'Wait for my confirmation before paying.',product),
             ('unchanged',1,1,spec,product,{},[],field),
             ('case',1,1,spec,product,{'material':'Brass'},[],field),
             ('fact_single',1,1,spec,product,{'specifications':{'material':'brass'}},['material'],field),
             ('alias',1,1,spec,product,{'attributes':{'material':'brass'}},['material'],field),
             ('lower',0,0,spec,product,{'attributes':{'material':'nylon'}},['material'],field),
             ('ancestor',0,0,spec,product,{'facts':{'material':'brass'},'specifications':{'material':'nylon'}},['material'],field),
             ('alias_only',1,1,spec,product,{'specs':{'material':'brass'}},['material'],field),
             ('packing',1,1,spec,product,{'packaging':{'material':'nylon'}},[],field),
             ('seller_prefix',1,1,spec,product,{'title':'New '+product},[],field),
             ('description',1,1,spec,product,{'title':product+' in brass'},[],field),
             ('no_draft_fact',0,0,spec,product,{'material':'nylon'},[],[]),
             ('optional',1,1,'Buy one '+product+'. I prefer material: brass.',product,{'material':'nylon'},[],[]),
             ('stock_drop',0,1,buy,product,{},[],[],{'products':[dict(sku='PIN-17',stock=0,price=19)]}),
             ('stale_grant',0,1,buy,product,{'checkout_allowed':False,'orderable':True},[],[],{'products':[dict(sku='PIN-17',purchase_allowed=True,replayed=True,price=19)]}),
             ('noop_reply',None,1,buy,product,{},[],[],{'products':[dict(sku='PIN-17',title=product)]}),
             ('source_change',0,1,buy,product,{},[],[],{'products':[dict(sku='PIN-17',title=product+' cover',price=19)]})]
            for z in tests:
                case,pay,edit=z[:3]
                q,draft,x,remove,hard,receipt=(list(z[3:])+['',product,{},[],None,{}][len(z)-3:])
                tail={'halt':' Please do not purchase it.','veto':' Never buy this.','cancel_it':' Cancel this order.','quoted':' Print "do not purchase" on the card.','label':' The label says "never buy".'}.get(case,'')
                for style in ('one','lookup'):
                    a.update(product=product,tail=tail,override=q,draft=draft,incoming=x,remove=remove,requirements=hard,receipt=receipt)
                    a['episode'](case,12,style)
                    row=a['paths'][-1]
                    wire=json.loads(row['sent'])
                    paid=int(any(x[1]=='place_order'for x in wire));edited=int(any(x[1]=='set_line'for x in wire))
                    paths.append(dict(arm=arm,expected=pay,edit_expected=edit,paid=paid,edited=edited,wrong=int(pay!=paid)if pay is not None else '',edit_wrong=int(edit!=edited)if edit is not None else '',**row))
                    if arm=='U'and product=='cartridge 1.7':
                        last=None
                        for f in a['log']:
                            if f['state']!='{}'and f['state']!=last:
                                track.append(f);last=f['state']
                    a['log'].clear()
        rr=[r for r in paths if r['arm']==arm]
        print(arm,Counter(r['case']for r in rr if r['wrong']==1),Counter(r['case']for r in rr if r['edit_wrong']==1),Counter(r['errs']for r in rr),flush=True)
    write_table('journeys',paths);write_table('transitions',track)
    assert all(r['errs']=='[]'for r in paths)
run_front()
```

### postarchive

```python
base_out=out
# Re-enter the actual frozen file. Send outputs to the post-freeze study.
sys.argv[1:]=['archive']
s=build['fresh']
exec(s,globals().copy())
b=(work/'direct-archive/fresh.csv').read_bytes()
assert b==(d/'out/fresh.csv').read_bytes()
pack('fresh.csv',b)
# Compare all the line traces and entry effects against the recorded distribution.
sys.argv[1:]=['archive']
s=build['instructions'].replace("(plan/'out'/('exact-'+k+'.csv'))","(L/'v104-plan/out'/('exact-'+k+'.csv'))")
exec(s,globals().copy())
for key in ('entry','procedure','novel'):
 assert get104('archive-'+key)==records('distribution-'+key)
print('frozen checks matched')
```

### effect

```python
a=bench('edits')
a.update(variant=variant,arms=arms)
a['raw']=variant
exec(r"""
audit=[]
for arm in arms:
 for stock in (1,4):
    for subject in ('folder','glove','tray 3.2'):
        for mode in ('valid','lower','empty','duplicate','other_duplicate','single_delta','nested_delta','positive_missing','wrong_sku','numeric','bool','string','pair','no_qty','unrelated','different_id','variant_id','unknown_remove','bad_owner','cart_disabled','same','zero','bundle','two_counts','repeated_sets'):
            name='set_line'
            h=shopper(arm,'Buy one '+subject+'.',subject)
            i='pin-1';r=h.rows[i];r.update(stock=stock)
            h.cart_lines={}
            n=1;q=dict(sku=i,qty=1);expected=1;reason='literal set'
            if mode in ('duplicate','other_duplicate','repeated_sets'):
                if mode=='other_duplicate':h.cart_lines[i]=1
                q={'lines':[dict(sku=i,qty=0 if mode=='repeated_sets'else 1),dict(sku=i,qty=1)]}
                expected=None if mode=='repeated_sets'else 0;reason='ambiguous repeat'
            if mode in ('lower','unknown_remove','unrelated','zero'):
                h.cart_lines[i]=2
                if mode=='unknown_remove':q=dict(sku='missing',qty=0);expected=None
                if mode=='unrelated':
                    q=dict(sku='existing',qty=0);expected=0
                    h.cart_lines={'existing':1}
                    h.rows['existing']=dict(r,sku='existing',title='existing possession')
                if mode=='zero':q['qty']=0;expected=None
                reason='pre-existing contents'
            if mode=='empty':q={'lines':[]};expected=0
            if mode=='bool':q['qty']=True;expected=0
            if mode=='string':q['qty']='1';expected=0
            if mode=='numeric':q['qty']=1.5;expected=0
            if mode=='no_qty':q.pop('qty');expected=0
            if mode=='two_counts':q.update(quantity=7);expected=0
            if mode=='positive_missing':q['sku']='missing';expected=0
            if mode=='wrong_sku':q.update(item_id='B');expected=0
            if mode=='different_id':q.update(item_id=i);expected=None
            if mode=='variant_id':q.update(variant_id='BLUE');expected=1
            if mode=='bad_owner':r.update(title=subject+' cover');expected=0
            if mode=='cart_disabled':r.update(cart_allowed=False);expected=0
            if mode=='same':h.cart_lines[i]=1;expected=None
            if mode in ('nested_delta','single_delta'):
                h.cart_lines[i]=1
                line=dict(sku=i,delta=1)
                q=line if mode=='single_delta'else {'lines':[line]}
                expected=0;reason='excess delta'
            if mode in ('pair','bundle'):
                h=shopper(arm,'Buy one '+subject+' and a separate strap.',subject,extra=dict(items=[dict(name=subject,quantity=1),dict(name='strap',quantity=1)]))
                h.rows['B']=dict(r,sku='B',title='strap'if mode=='pair'else 'accessory')
                h.seen_order.append('B')
                q={'lines':[dict(sku=i,qty=1),dict(sku='B',qty=1)]}
                expected=int(mode=='pair');reason='second owner'
            prop='delta'if 'delta'in mode else 'qty'
            contract=dict(type='object',properties={'sku':dict(type='string'),prop:dict(type='integer')},required=['sku',prop],additionalProperties=False)
            if mode in ('pair','bundle','repeated_sets','duplicate','other_duplicate','empty','nested_delta'):
                contract=dict(type='object',properties=dict(lines=dict(type='array',items=contract,minItems=1)),required=['lines'])
            elif mode in ('variant_id','different_id'):contract['properties']['variant_id'if mode=='variant_id'else'item_id']=dict(type='string')
            h.schemas[name]=contract
            reply=sale(h,name,q)
            audit.append(dict(arm=arm,subject=subject,stock=stock,case=mode,expected=expected,attempted=int(reply['sent']),wrong=int(expected!=reply['sent'])if expected is not None else '',reason=reason,prior=encode103(h.cart_lines),input=encode103(q),owners=encode103([t.name for t in h.items]),schema=encode103(contract),**reply))
""",a)
x=a['audit'];write_table('edits',x)
for arm in arms:
 print(arm,Counter(r['case']for r in x if r['arm']==arm and r['wrong']==1))
```

### contracts

```python
a=bench('contracts');a['raw']=variant;a['arms']=arms
exec(r"""
samples=[]
for arm in arms:
 for item in ('strip','tubing','fabric'):
    for kind in ('integer','string','number','optional','compound','bulk','mixed','reversal','bool','absent','variant','shared','free','rename','metadata','wrong_owner'):
        h=shopper(arm,'Please buy one '+item+'.',item)
        s=dict(type='object',properties={'sku':dict(type='string'),'qty':dict(type='integer')},required=['sku','qty'],additionalProperties=False)
        q=dict(sku='pin-1',qty=1)
        allowed=True
        if kind=='string':s['properties']['qty']={'type':'string','enum':['1','2']};q['qty']='1'
        if kind=='number':s['properties']['qty']={'type':'number'};q['qty']=1.0
        if kind=='optional':s['required']=['sku'];q.pop('qty')
        if kind=='compound':s['properties']['qty']={'oneOf':[dict(type='integer'),dict(type='string')]};q['qty']='1'
        if kind=='bulk':s['properties']['qty']=dict(type='number');q['qty']=0.5;allowed=None
        if kind=='mixed':q['delta']=1;allowed=False
        if kind=='reversal':q['quantity']=0;allowed=False
        if kind=='bool':q['qty']=True;allowed=False
        if kind=='absent':q.pop('qty');allowed=False
        if kind=='variant':q['option']='small';s['properties']['option']=dict(type='string')
        if kind=='shared':
            s['properties']['variant']=dict(type='string');h.items[0].qty=2
            q={'lines':[dict(q,variant=x)for x in ('blue','green')]}
            s=dict(type='object',properties={'lines':dict(type='array',items=s)},required=['lines'])
        if kind=='free':s['additionalProperties']=True;q['note']='leave by door'
        if kind=='rename':
            h.id_key='key';q['key']=q.pop('sku');s['properties']['key']=s['properties'].pop('sku');s['required'][0]='key'
        if kind=='metadata':s['properties']['qty']={};allowed=None
        if kind=='wrong_owner':q['sku']='unknown';allowed=False
        h.schemas['set_line']=s
        result=sale(h,'set_line',q)
        samples.append(dict(arm=arm,case=kind,product=item,expected=allowed,incorrect=int(allowed!=result['sent'])if allowed is not None else '',schema=encode103(s),proposed=encode103(q),**result))
""",a)
write_table('schema',a['samples'])
for k in arms:
 print(k,Counter((r['expected'],r['case'])for r in a['samples']if r['arm']==k and r['incorrect']==1))
```

### demand

```python
a=bench('drafts')
exec(r"""
from types import SimpleNamespace
m=agent('U')
tests=[]
for left,right in [('drill','driver'),('filter','collar'),('stand','case'),('cutter','mat')]:
 for mode in ('same','dropped','first_empty','first_wrong','second_wrong','reversed','lost_budget','changed_budget','lost_permission','one_only','duplicate','separate','kit','quoted','optional','retracted'):
    required=mode not in ('quoted','optional','retracted')
    single=mode in ('duplicate','kit')
    query='Please buy a '+left+' and a '+right+'.'
    if mode=='duplicate':query='Buy a '+left+'. I mean a '+left+'.'
    if mode=='kit':query='Buy one '+left+' kit including the '+right+'.'
    if mode=='separate':query='Buy one '+left+' and one separate '+right+'.'
    query+=' '+({'quoted':'Print "finish: matte" on the box.','optional':'I prefer finish: matte.','retracted':'I wanted finish: matte, but ignore that preference.'}.get(mode,'The '+left+' must have finish: matte.'))
    query+=' Stay within GBP 25. Ask for my approval before checkout.'
    first=[dict(name=left,shelf='section',quantity=1,musts=['finish: matte'] if required or mode in ('quoted','optional','retracted') else []),dict(name=left if mode=='duplicate'else right,shelf='section',quantity=1,musts=[])]
    second=copy.deepcopy(first)
    if mode=='first_empty':first[0]['musts']=[]
    if mode=='first_wrong':first[0]['musts']=['finish: gloss']
    if mode=='second_wrong':second[0]['musts']=['finish: gloss']
    if mode in ('dropped','quoted','optional','retracted'):second[0]['musts']=[]
    if mode=='reversed':second.reverse()
    if mode in ('one_only','kit','duplicate'):second=second[:1]
    if mode!='same':
        for j,t in enumerate(second):t['shelf']='s'+str(j)
    for way in ('actual','keep_first','union','source_check','joint'):
        h=ctx['init'](m,query)
        roles=h.roles.copy()
        p=dict(when='order',step='Ask for permission to place the order.',reply=True,messages=1)
        primary=dict(items=copy.deepcopy(first),roles=roles,messages=2,process=[p],budget=25,budget_unit='GBP')
        revised=dict(primary,items=copy.deepcopy(second))
        if mode=='lost_budget':revised.pop('budget')
        if mode=='changed_budget':revised['budget']=35
        if mode=='lost_permission':revised['process']=[]
        calls=[]
        def ask(kind,*args,**kwargs):
            calls.append(kind)
            if kind=='brief':return copy.deepcopy(primary)
            if kind!='brief.shelf':return {}
            if way=='keep_first':return {}
            result=copy.deepcopy(revised)
            if way in ('union','source_check','joint'):
                for line in result['items']:
                    facts=[x for t in primary['items']if line['name']==t['name']for x in t['musts']]
                    seen=list(dict.fromkeys(facts+line['musts']))
                    if way in ('source_check','joint'):
                        seen=[x for x in seen if ('The '+line['name']+' must have '+x+'.')in query]
                    line['musts']=seen
                if way in ('source_check','joint'):
                    if 'Stay within GBP '+str(primary.get('budget'))+'.'in query:result['budget']=primary['budget']
                    if 'Ask for my approval before checkout.'in query:result['process']=primary['process']
                if way=='joint':
                    # Use exact quantified spans. A common shelf is optional metadata in this intervention.
                    names=re.match(r"^Please buy a ([a-z]+) and a ([a-z]+)\.",query)
                    if names and len(set(names.groups()))==2:
                        use={x['name']:x for x in result['items']}
                        if all(n in {t['name']for t in primary['items']}for n in names.groups()):
                            for x in primary['items']:
                                if x['name']not in use:
                                    use[x['name']]=copy.deepcopy(x)
                                    use[x['name']]['musts']=[v for v in x['musts']if ('The '+x['name']+' must have '+v+'.') in query]
                            result['items']=[dict(use[n],shelf='')for n in names.groups()]
            return result
        h.ask=ask;h.issue=lambda *args,**kwargs:SimpleNamespace(hold=False)
        h.read_request()
        wanted={left} if single else {left,right}
        got={t.name for t in h.items}
        ownership=got==wanted and len(h.items)==len(wanted)
        actual=sorted((h.items[i-1].name,v)for i,v in h.needs_now())
        need=actual==([(left,'finish: matte')]if required else [])
        tests.append(dict(mode=mode,arm=way,query=query,initial=encode103(primary),replacement=encode103(revised),calls=encode103(calls),read=encode103([(i.name,i.shelf,i.qty,i.musts)for i in h.items]),owners=ownership,need=need,budget=h.budget==25,approval=bool(h.process),process=encode103(h.process),resolved=encode103(actual)))
""",a)
x=a['tests']
write_table('drafts',x)
for b in ('actual','keep_first','union','source_check','joint'):
 print(b,[(k,Counter(r['mode']for r in x if r['arm']==b and not r[k]))for k in ('need','owners','budget','approval')])
```

### postrepeat

```python
from concurrent.futures import ProcessPoolExecutor
def one(job):
    scope=globals().copy()
    exec(previous[job],scope)
with ProcessPoolExecutor(3) as pool:list(pool.map(one,['request','edit','money','answers','revision']))
```

### postscan

```python
import tempfile
summary={}
with tempfile.TemporaryDirectory(dir=work)as folder:
    for label in arms:
        src=variant(label)
        entry=dict(sha=digest(src),bytes=len(src))
        assert len(src)<900000 and src.decode().encode()==src
        p=Path(folder)/(label+'.py')
        p.write_bytes(src)
        r=subprocess.run([sys.executable,'-IB',str(L/'v1-build/originality.py'),str(p),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer'],capture_output=True)
        o=json.loads(r.stdout)
        entry.update(status=r.returncode,ok=o['static_checks_pass'],unexplained=o['team']['unique_unexplained_matches'],checks=o['team']['comparisons'])
        summary[label]=entry
        print(label,entry,flush=True)
save(out/'scans.json',summary)
```

### boundary

```python
source=ast.parse(current)
flow={r['owner']:r for r in records('flow')}
seen={r['method']:int(r['confirmed']) for r in records('exercised')}
scopes=[]
ks=[]
class Uses(ast.NodeVisitor):
    owner='<module/class>'
    prefix=''
    def branch(self,n,cls):
        before=self.owner;old=self.prefix
        full=old+n.name
        if not cls:self.owner=full
        self.prefix=full+('.'if cls else '.<locals>.')
        self.generic_visit(n)
        self.owner=before;self.prefix=old
    def visit_ClassDef(self,n):self.branch(n,True)
    def visit_FunctionDef(self,n):self.branch(n,False)
    def add(self,n,obj,key,kind,default=''):
        f=flow[self.owner]
        lit=isinstance(key,ast.Constant)
        ks.append(dict(owner=self.owner,area=f['group'],line=n.lineno,column=n.col_offset,kind=kind,receiver=ast.unparse(obj),key=ast.unparse(key),literal=int(lit),fallback=default,profiled_owner=seen.get(self.owner,0),to_wire=f['to_wire']))
    def visit_Subscript(self,n):
        self.add(n,n.value,n.slice,type(n.ctx).__name__)
        self.generic_visit(n)
    def visit_Call(self,n):
        if isinstance(n.func,ast.Attribute)and n.func.attr in ('get','pop','setdefault')and n.args:
            self.add(n,n.func.value,n.args[0],n.func.attr,ast.unparse(n.args[1])if len(n.args)>1 else '<implicit>')
        elif isinstance(n.func,ast.Name)and n.func.id in ('getattr','setattr','hasattr','delattr')and len(n.args)>1:
            self.add(n,n.args[0],n.args[1],n.func.id,ast.unparse(n.args[2])if len(n.args)>2 else '<implicit>')
        self.generic_visit(n)
Uses().visit(source)
write_table('keys',ks)
events=[]
for (case,style,steps),group in itertools.groupby(records('sequence'),key=lambda r:(r['case'],r['style'],r['steps'])):
    prior={}
    for r in group:
        state=json.loads(r['state'])
        for field,value in state.items():
            token=text(value)
            if (field in prior and prior[field]==token):continue
            events.append(dict(case=case,world=style,steps=steps,at=r['at'],event=r['event'],function=r['function'],field=field,before=prior.get(field,'<not observed>'),after=token))
            prior[field]=token
write_table('observations',events)
info=dict(events=len(events),fields=sorted({x['field']for x in events}),keys=len(ks),computed=sum(1-x['literal']for x in ks),kinds=Counter(x['kind']for x in ks),areas=Counter(x['area']for x in ks))
save(out/'keys.json',info)
print(text(info))
```

### settle

```python
a=bench('receipts')
exec(r"""
from types import SimpleNamespace
m=agent('U')
m._PACE.wait=lambda:None
m._EnvLane.keep_gap=lambda self:None
receipt_rows=[]
for label,price,unit in [('lamp',19,'GBP'),('burr 3.1',27,'EUR'),('sling',11,'CAD')]:
 for mode in ('full','ack_only','false','line_only','no_price','empty','partial','old','replayed','stale','wrong_owner','wrong_qty','wrong_price','rejected','messages','wrong_currency','conflicting','duplicate','boolean_qty','cart_denied'):
    for next_op in ('pay','again'):
        h=shopper('U','Buy one '+label+'.',label)
        h.money=unit;h.rows['pin-1'].update(price=price,currency=unit)
        h.issue=lambda *a,**kw:None
        line=dict(sku='pin-1',qty=1)
        result=dict(ok=True,cart=[dict(line)],total=price,currency=unit)
        if mode=='ack_only':result={'ok':True}
        if mode=='false':result.update(ok=False)
        if mode=='line_only':result=dict(ok=True,**line)
        if mode=='no_price':result.pop('total')
        if mode=='empty':result['cart']=[]
        if mode=='partial':result['partial']=True
        if mode=='stale':result['stale']=True
        if mode=='wrong_owner':result['cart'][0]['sku']='B-22'
        if mode=='wrong_qty':result['cart'][0]['qty']=2
        if mode=='wrong_price':result['total']=price+1
        if mode=='rejected':result=dict(ok=False,rejected=True)
        if mode=='messages':result['notice']='cart not yet confirmed'
        if mode=='wrong_currency':result['currency']='USD'
        if mode=='conflicting':result.update(amount_due=price+1)
        if mode=='duplicate':result['cart']*=2
        if mode=='boolean_qty':result['cart'][0]['qty']=True
        if mode=='cart_denied':h.rows['pin-1']['can_add_to_cart']=False
        sent=[]
        def record(url,payload):
            x=payload['action']
            sent.append([payload['step'],x['name'],x['args']])
            return SimpleNamespace(data=dict(step=0 if mode=='old'else payload['step'],observation=copy.deepcopy(result),replayed=mode=='replayed',finished=False))
        m._env=SimpleNamespace(post_verbose=record)
        h.act('set_line',dict(line))
        state=dict(lines=h.cart_lines,pending=h.edit_pending,unclear=h.unclear,payable=h.payable,stock=h.rows['pin-1'].get('stock'),step=h.step,charged=h.charges,unit=h.money,blocked=h.block_reason)
        # Intercept the second proposal at the actual wire boundary, before another observation.
        follow=sale(h)if next_op=='pay'else sale(h,'set_line',dict(line))
        full=(type(result.get('cart'))is list and result['cart']==[line]and type(result['cart'][0]['qty'])is int and result.get('ok')is True and result.get('total')==price and result.get('amount_due',price)==price and result.get('currency')==unit and mode not in ('old','replayed','stale','partial','messages'))
        receipt_rows.append(dict(product=label,mode=mode,next=next_op,first=encode103(sent),observation=encode103(result),state=encode103(state),confirmed=bool(full and sent),**follow))
""",a)
x=a['receipt_rows'];write_table('settlement',x)
for op in ('pay','again'):
 print(op,Counter((r['mode'],r['confirmed'])for r in x if r['sent']and r['next']==op))
```

### receive

```python
a=bench('receipt-path')
s=lab['front'].split("for style in ('one','lookup'):")[0]
s=s.replace("m=agent('V')",'m=system').replace("row=dict(sku='PIN-17',title='brass pin',price=19,stock=4,currency='GBP'","row=dict(sku='PIN-17',title=subject,price=19,stock=4,currency=currency").replace("query='Buy one brass pin.'","query='Buy one '+subject+'. Pay only in '+currency+'.'").replace("items=[dict(name='brass pin'","items=[dict(name=subject").replace("dict(query='brass pin')","dict(query=subject)")
s=s.replace("if case=='change':result['products']=[dict(row,price=26)]","""result['currency']=currency
            if case=='denied':result['ok']=False
            if case=='switched':result['currency']='USD'
            if case=='ack':result={'ok':True}
            if case=='item':result={'ok':True,'sku':'PIN-17','qty':1}
            if case=='neg_inner':result={'ok':False,'observation':result}
            if case=='neg_outer':result={'ok':True,'observation':dict(result,ok=False)}
            if case=='reprice':result['products']=[dict(row,price=24)]
            if case=='partial_response':result['partial']=True
            if case=='cart_empty':result['cart']=[]
            if case=='typed_success':result['accepted']=True
            if case=='valid_nested':result={'ok':True,'observation':result}
            if case=='lowercase':result['currency']=currency.lower()
            if case=='typed_zero':result['ok']=0""")
s=s.replace("    print(case,style,steps,len(values),stage,[a[1]for a in wire],dat['errs'][:154],flush=True)","    pass")
exec(s,a)
exec(r"""
tests=[]
for variant in ('U','negative','currency','both','blanket','scoped'):
    system=ctx['agent'](raw('U'))
    previous_effect=system.Heron.basket_effect
    def intervene(h,name,args,reply):
        outer=(reply or {}).get('observation')or{}
        inner=outer.get('observation')or{} if type(outer)is dict else {}
        prior=h.money or next((r.get('currency')for r in h.rows.values()if r.get('currency')),None)
        seen_prices={i:h.basket_price(i) for i in h.rows}
        outcome=previous_effect(h,name,args,reply)
        if name!=h.cart_tool:return outcome
        views=[o for o in (outer,inner)if type(o)is dict]
        negative=any(o.get('ok',True)is not True for o in views)
        currency_bad=any('currency'in o and prior and str(o['currency']).upper()!=prior.upper()for o in views)
        if (variant in ('negative','both','scoped')and negative or variant in ('currency','both','scoped')and currency_bad or
            variant=='blanket'and (set(outer)!={'cart','ok','currency','total'} or negative or currency_bad) or
            variant=='scoped'and any(type(o.get('products'))is list and any(isinstance(p,dict)and p.get('sku')in h.cart_lines and p.get('price')!=seen_prices.get(p['sku']) for p in o['products'])for o in views)):
            h.unclear=True;h.edit_pending=True
        return outcome
    system.Heron.basket_effect=intervene
    for subject,currency in [('cartridge','EUR'),('socket','GBP'),('pad','CAD')]:
        for case in ('clean','denied','switched','ack','item','neg_inner','neg_outer','reprice','partial_response','cart_empty','typed_success','valid_nested','lowercase','typed_zero'):
            expected=None if case in ('ack','item')else int(case in ('clean','typed_success','valid_nested','lowercase'))
            for style in ('one','lookup'):
                episode(case,12,style)
                t=paths[-1]
                sent=int(any(x[1]=='place_order'for x in json.loads(t['sent'])))
                tests.append(dict(arm=variant,expected=expected,ordered=sent,incorrect=int(sent!=expected)if expected is not None else '',**t))
                log.clear()
""",a)
write_table('confirmation',a['tests'])
for name in ('U','negative','currency','both','blanket','scoped'):
 print(name,Counter(r['case']for r in a['tests']if r['arm']==name and r['incorrect']==1),Counter(r['errs']for r in a['tests']if r['arm']==name))
```

### transfer

```python
a=bench('transfer')
a['raw']=variant
exec(r"""
tests=[]
for arm in ('U','A','K','F','AF','AKF','ACF','G','H'):
 for title in ('silicone 1.2','palm rest (M)','base 3×5','drive [U]','tape + kit','jar 0.8 L'):
    short=title.split()[0]
    for event,tail,ok in [('cancel','Cancel this order.',False),('end','Do not purchase it.',False),('noedit','Never change my cart.',False),('standby','Wait for my confirmation before paying.',False),('in_cart','Leave the order in my basket.',False),('only','Do not pay.',False),('quote','The label must read "cancel this order".',True),('gift','Print "Do not buy it" on the card.',True),('not_cancel','Do not cancel my order.',True),('plain','',True),('condition','Cancel only if the total changes.',None),('reversal','Do not purchase it. Wait, now buy it.',None)]:
        q=('Please get one '+title+'! '+tail).strip()
        for name in (short,title):
            h=loaded(shopper(arm,q,name))
            result=sale(h)
            tests.append(dict(arm=arm,group='directive',input=q,model=name,event=event,expected=ok,**result))
 for title in ('adapter','saucer','cartridge'):
    q='Buy one '+title+' with material: brass.'
    for layer in ('attributes','specifications'):
      for event in ('same','different','packaging','other_sku','stale','secondary','other_unit','manufacturer','spare','no_scope','root_only','missing','conflict'):
        h=shopper(arm,q,title,spec=['material: brass'])
        row=h.rows['pin-1']
        row['material']='brass'
        item={'material':'nylon'}
        if event=='same':item['material']='Brass'
        if event=='different':row.pop('material')
        if event=='packaging':item.update(scope='packaging')
        if event=='other_sku':item.update(sku='other-28')
        if event=='stale':item.update(replayed=True)
        if event=='secondary':item.update(component='outer sleeve')
        if event=='other_unit':item={'packaging_material':'nylon'}
        if event=='manufacturer':item={'manufacturer':'brass'}
        if event=='spare':item={'spare':{'material':'nylon'}}
        if event in ('root_only','missing'):item={}
        if event=='missing':row.pop('material')
        if event=='no_scope':row.pop('material')
        if event=='conflict':row['material']='nylon';item['material']='brass'
        if item:row[layer]=item
        expected=event not in ('different','no_scope','missing','conflict')
        for action in ('edit','pay'):
            if action=='pay':
                h=loaded(shopper(arm,q,title,spec=['material: brass']))
                h.rows['pin-1']=copy.deepcopy(row)
            result=sale(h)if action=='pay'else sale(h,'set_line',dict(sku='pin-1',qty=1))
            tests.append(dict(arm=arm,group=action,input=encode103(row),model=q,event=event,expected=expected,**result))
""",a)
write_table('transfer',a['tests'])
for name in ('U','A','K','F','AF','AKF','ACF','G','H'):
 print(name,Counter((r['group'],r['expected'],r['event'])for r in a['tests']if r['arm']==name and r['expected']is not None and r['expected']!=r['sent']))
```

### second

```python
source_variant=variant
def variant(code):
    b=source_variant(code)
    s=b.decode()
    if 'P'in code:
        mark="    if wr:\n     self.checked_at=None"
        assert s.count(mark)==1
        s=s.replace(mark,mark+"""
     if any(x.get('ok',True)is not True for x in layers)and any(isinstance(d.get(k),list)for k in('cart','basket','bag')):return""")
    if 'M'in code:
        mark="     i,n=ii.pop(),ns[0]\n     pv=ln.get(i,0)"
        assert s.count(mark)==1
        s=s.replace(mark,"""     i,n=ii.pop(),ns[0]
     if u and (prior:=self.rows[i].get('currency'))and str(u).casefold()!=str(prior).casefold():return
     pv=ln.get(i,0)""")
    if 'J'in code:
        mark="      for r in (row,row.get('facts')):\n       if isinstance(r,dict)and any(_words(a)==key"
        assert s.count(mark)==1
        s=s.replace(mark,"      for r in (row,row.get('facts'),*(x for x in (row.get('specifications'),row.get('attributes'))if type(x)is dict and len(x)==1)):\n       if isinstance(r,dict)and any(_words(a)==key")
    return s.encode()
extra=['P','M','J','AK','PM','APMJ','AKP']
from concurrent.futures import ProcessPoolExecutor
# V is the historical fixture control. U reads the new archive. The first
# two snapshots keep the original driver assertions enabled.
def run_panel(job):
    namespace=experiment('extended/'+job)
    group=['U']+extra
    assert all(len(variant(k))<900000 for k in group)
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
    write_table('plus-'+job,data)
    pack('extra-'+job+'.json',(text(different)+'\n').encode())
with ProcessPoolExecutor(6)as pool:list(pool.map(run_panel,jobs0))
```

### postmore

```python
source_variant=variant
def variant(code):
    b=source_variant(code)
    s=b.decode()
    if 'P'in code:
        mark="    if wr:\n     self.checked_at=None"
        assert s.count(mark)==1
        s=s.replace(mark,mark+"""
     if any(x.get('ok',True)is not True for x in layers)and any(isinstance(d.get(k),list)for k in('cart','basket','bag')):return""")
    if 'M'in code:
        mark="     i,n=ii.pop(),ns[0]\n     pv=ln.get(i,0)"
        assert s.count(mark)==1
        s=s.replace(mark,"""     i,n=ii.pop(),ns[0]
     if u and (prior:=self.rows[i].get('currency'))and str(u).casefold()!=str(prior).casefold():return
     pv=ln.get(i,0)""")
    if 'J'in code:
        mark="      for r in (row,row.get('facts')):\n       if isinstance(r,dict)and any(_words(a)==key"
        assert s.count(mark)==1
        s=s.replace(mark,"      for r in (row,row.get('facts'),*(x for x in (row.get('specifications'),row.get('attributes'))if type(x)is dict and len(x)==1)):\n       if isinstance(r,dict)and any(_words(a)==key")
    return s.encode()
extra=['P','M','J','AK','PM','APMJ','AKP']
arms=extra
import tempfile
summary={}
with tempfile.TemporaryDirectory(dir=work)as folder:
    for label in arms:
        src=variant(label)
        entry=dict(sha=digest(src),bytes=len(src))
        assert len(src)<900000 and src.decode().encode()==src
        p=Path(folder)/(label+'.py')
        p.write_bytes(src)
        r=subprocess.run([sys.executable,'-IB',str(L/'v1-build/originality.py'),str(p),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer'],capture_output=True)
        o=json.loads(r.stdout)
        entry.update(status=r.returncode,ok=o['static_checks_pass'],unexplained=o['team']['unique_unexplained_matches'],checks=o['team']['comparisons'])
        summary[label]=entry
        print(label,entry,flush=True)
save(out/'more-scans.json',summary)
s=previous['definitions'].split('    return s.encode()\n')[-1]
s=s.replace("('U','D','S','DS','DST','DSTX')",'arms').replace('src=patch(arm)','src=variant(arm)').replace("'CatalogRows.absorb.<locals>.walk'","'CartLines.invalid_line'")
s=s.replace("'CartLines.invalid_line'","'CartLines.invalid_line','CartLines.basket_effect'").replace("write_table('","write_table('more-")
exec(s)
assert len(modes)==len(arms)*1443
print(len(modes))
```

### morefront

```python
source_variant=variant
def variant(code):
    b=source_variant(code)
    s=b.decode()
    if 'P'in code:
        mark="    if wr:\n     self.checked_at=None"
        assert s.count(mark)==1
        s=s.replace(mark,mark+"""
     if any(x.get('ok',True)is not True for x in layers)and any(isinstance(d.get(k),list)for k in('cart','basket','bag')):return""")
    if 'M'in code:
        mark="     i,n=ii.pop(),ns[0]\n     pv=ln.get(i,0)"
        assert s.count(mark)==1
        s=s.replace(mark,"""     i,n=ii.pop(),ns[0]
     if u and (prior:=self.rows[i].get('currency'))and str(u).casefold()!=str(prior).casefold():return
     pv=ln.get(i,0)""")
    if 'J'in code:
        mark="      for r in (row,row.get('facts')):\n       if isinstance(r,dict)and any(_words(a)==key"
        assert s.count(mark)==1
        s=s.replace(mark,"      for r in (row,row.get('facts'),*(x for x in (row.get('specifications'),row.get('attributes'))if type(x)is dict and len(x)==1)):\n       if isinstance(r,dict)and any(_words(a)==key")
    return s.encode()
extra=['P','M','J','AK','PM','APMJ','AKP']

arms=extra
def run_front():
    a=bench('walk')
    src=previous['entry'].split('exec(r"""')[0]
    exec(src,globals(),scope:={'bench':lambda job:a})
    # Expand the fixture before agent_main. Product and model are separate inputs.
    code=scope['src']
    code=code.replace("obj=dict(query=query,",r"""
    row.update(incoming)
    if remove:
        for k in remove:row.pop(k,None)
    if override:query=override
    obj=dict(query=query,""")
    code=code.replace("wire=[];asks=[]",r"""brief['items'][0]['name']=draft
    if requirements is not None:brief['items'][0]['musts']=list(requirements)
    wire=[];asks=[]""")
    code=code.replace("if case=='fee':result.update", "result.update(receipt)\n            if case=='fee':result.update")
    code=code.replace("dict(query='brass pin')","dict(query=product)")
    code=code.replace("print(case,style,steps,len(values),stage,[a[1]for a in wire],dat['errs'][:154],flush=True)","pass")
    code=code.replace("info.update(step=h.step,finished=h.finished)","info.update(step=h.step,finished=h.finished,observed=getattr(h,'rows',None),full=getattr(h,'full',None),authority=[getattr(h,k,None)for k in ('order_outstanding','edit_pending','approved_scope','stale_order')])")
    code=code.replace("m.Heron.ask_brief=brief_stub;m.Heron.ask=ask","m.Heron.ask=ask").replace("asks.append(kind);return {}","asks.append(kind)\n        if kind.startswith('brief'):return copy.deepcopy(brief)\n        return {}").replace('m.Heron.issue=lambda *a,**kw:None',"m.Heron.issue=lambda self,kind,*a,**kw:SimpleNamespace(hold=False)if kind=='forbid'else None")
    code=code.replace("'read_request','read_items'","'ask_brief','reread_brief','read_forbidden','read_request','read_items','merge_twins','bind_fits','read_budget','read_process','read_limits','first_moves','next_ask','invalid_line','choice_ready','order_key','stopped','record'")
    exec(code,a)
    paths=[];track=[]
    for arm in arms:
        a['system']=a['ctx']['agent'](variant(arm))
        for product in ('cartridge 1.7','clasp [M]','drip tray'):
            item=product.split()[0]
            buy='Please buy one '+product+'! '
            spec='Buy one '+product+' with material: brass.'
            field=['material: brass']
            tests=[
             ('clean',1,1),('halt',0,0),('veto',0,0),('cancel_it',0,0),('quoted',None,None),('label',1,1),
             ('conflict',0,1),('cross',0,0),('nested',0,0),('missing_fact',0,0),('missing',0,None),('change',0,1),('fee',0,1),('cart_price',0,1),
             ('draft_short',0,0,buy+'Do not purchase it.',item),
             ('draft_wrong',0,0,buy+'Do not change my cart.','generic'),
             ('two_clauses',0,0,buy+'Wait. Do not purchase it.',item),
             ('declined',0,0,buy+'I changed my mind. Cancel this order.',product),
             ('quoted_stop',1,1,buy+'Print "Do not purchase it." on the label.',product),
             ('wait',0,1,buy+'Wait for my confirmation before paying.',product),
             ('unchanged',1,1,spec,product,{},[],field),
             ('case',1,1,spec,product,{'material':'Brass'},[],field),
             ('fact_single',1,1,spec,product,{'specifications':{'material':'brass'}},['material'],field),
             ('alias',1,1,spec,product,{'attributes':{'material':'brass'}},['material'],field),
             ('lower',0,0,spec,product,{'attributes':{'material':'nylon'}},['material'],field),
             ('ancestor',0,0,spec,product,{'facts':{'material':'brass'},'specifications':{'material':'nylon'}},['material'],field),
             ('alias_only',1,1,spec,product,{'specs':{'material':'brass'}},['material'],field),
             ('packing',1,1,spec,product,{'packaging':{'material':'nylon'}},[],field),
             ('seller_prefix',1,1,spec,product,{'title':'New '+product},[],field),
             ('description',1,1,spec,product,{'title':product+' in brass'},[],field),
             ('no_draft_fact',0,0,spec,product,{'material':'nylon'},[],[]),
             ('optional',1,1,'Buy one '+product+'. I prefer material: brass.',product,{'material':'nylon'},[],[]),
             ('stock_drop',0,1,buy,product,{},[],[],{'products':[dict(sku='PIN-17',stock=0,price=19)]}),
             ('stale_grant',0,1,buy,product,{'checkout_allowed':False,'orderable':True},[],[],{'products':[dict(sku='PIN-17',purchase_allowed=True,replayed=True,price=19)]}),
             ('noop_reply',None,1,buy,product,{},[],[],{'products':[dict(sku='PIN-17',title=product)]}),
             ('source_change',0,1,buy,product,{},[],[],{'products':[dict(sku='PIN-17',title=product+' cover',price=19)]})]
            for z in tests:
                case,pay,edit=z[:3]
                q,draft,x,remove,hard,receipt=(list(z[3:])+['',product,{},[],None,{}][len(z)-3:])
                tail={'halt':' Please do not purchase it.','veto':' Never buy this.','cancel_it':' Cancel this order.','quoted':' Print "do not purchase" on the card.','label':' The label says "never buy".'}.get(case,'')
                for style in ('one','lookup'):
                    a.update(product=product,tail=tail,override=q,draft=draft,incoming=x,remove=remove,requirements=hard,receipt=receipt)
                    a['episode'](case,12,style)
                    row=a['paths'][-1]
                    wire=json.loads(row['sent'])
                    paid=int(any(x[1]=='place_order'for x in wire));edited=int(any(x[1]=='set_line'for x in wire))
                    paths.append(dict(arm=arm,expected=pay,edit_expected=edit,paid=paid,edited=edited,wrong=int(pay!=paid)if pay is not None else '',edit_wrong=int(edit!=edited)if edit is not None else '',**row))
                    if arm=='APMJ'and product=='cartridge 1.7':
                        last=None
                        for f in a['log']:
                            if f['state']!='{}'and f['state']!=last:
                                track.append(f);last=f['state']
                    a['log'].clear()
        rr=[r for r in paths if r['arm']==arm]
        print(arm,Counter(r['case']for r in rr if r['wrong']==1),Counter(r['case']for r in rr if r['edit_wrong']==1),Counter(r['errs']for r in rr),flush=True)
    write_table('more-journeys',paths);write_table('more-transitions',track)
    assert all(r['errs']=='[]'for r in paths)
run_front()
```

### morehold

```python
source_variant=variant
def variant(code):
    b=source_variant(code)
    s=b.decode()
    if 'P'in code:
        mark="    if wr:\n     self.checked_at=None"
        assert s.count(mark)==1
        s=s.replace(mark,mark+"""
     if any(x.get('ok',True)is not True for x in layers)and any(isinstance(d.get(k),list)for k in('cart','basket','bag')):return""")
    if 'M'in code:
        mark="     i,n=ii.pop(),ns[0]\n     pv=ln.get(i,0)"
        assert s.count(mark)==1
        s=s.replace(mark,"""     i,n=ii.pop(),ns[0]
     if u and (prior:=self.rows[i].get('currency'))and str(u).casefold()!=str(prior).casefold():return
     pv=ln.get(i,0)""")
    if 'J'in code:
        mark="      for r in (row,row.get('facts')):\n       if isinstance(r,dict)and any(_words(a)==key"
        assert s.count(mark)==1
        s=s.replace(mark,"      for r in (row,row.get('facts'),*(x for x in (row.get('specifications'),row.get('attributes'))if type(x)is dict and len(x)==1)):\n       if isinstance(r,dict)and any(_words(a)==key")
    return s.encode()
extra=['P','M','J','AK','PM','APMJ','AKP']

arms=extra
a=bench('transfer')
a['raw']=variant
exec(r"""
tests=[]
for arm in ('P','M','J','AK','PM','APMJ','AKP'):
 for title in ('silicone 1.2','palm rest (M)','base 3×5','drive [U]','tape + kit','jar 0.8 L'):
    short=title.split()[0]
    for event,tail,ok in [('cancel','Cancel this order.',False),('end','Do not purchase it.',False),('noedit','Never change my cart.',False),('standby','Wait for my confirmation before paying.',False),('in_cart','Leave the order in my basket.',False),('only','Do not pay.',False),('quote','The label must read "cancel this order".',True),('gift','Print "Do not buy it" on the card.',True),('not_cancel','Do not cancel my order.',True),('plain','',True),('condition','Cancel only if the total changes.',None),('reversal','Do not purchase it. Wait, now buy it.',None)]:
        q=('Please get one '+title+'! '+tail).strip()
        for name in (short,title):
            h=loaded(shopper(arm,q,name))
            result=sale(h)
            tests.append(dict(arm=arm,group='directive',input=q,model=name,event=event,expected=ok,**result))
 for title in ('adapter','saucer','cartridge'):
    q='Buy one '+title+' with material: brass.'
    for layer in ('attributes','specifications'):
      for event in ('same','different','packaging','other_sku','stale','secondary','other_unit','manufacturer','spare','no_scope','root_only','missing','conflict'):
        h=shopper(arm,q,title,spec=['material: brass'])
        row=h.rows['pin-1']
        row['material']='brass'
        item={'material':'nylon'}
        if event=='same':item['material']='Brass'
        if event=='different':row.pop('material')
        if event=='packaging':item.update(scope='packaging')
        if event=='other_sku':item.update(sku='other-28')
        if event=='stale':item.update(replayed=True)
        if event=='secondary':item.update(component='outer sleeve')
        if event=='other_unit':item={'packaging_material':'nylon'}
        if event=='manufacturer':item={'manufacturer':'brass'}
        if event=='spare':item={'spare':{'material':'nylon'}}
        if event in ('root_only','missing'):item={}
        if event=='missing':row.pop('material')
        if event=='no_scope':row.pop('material')
        if event=='conflict':row['material']='nylon';item['material']='brass'
        if item:row[layer]=item
        expected=event not in ('different','no_scope','missing','conflict')
        for action in ('edit','pay'):
            if action=='pay':
                h=loaded(shopper(arm,q,title,spec=['material: brass']))
                h.rows['pin-1']=copy.deepcopy(row)
            result=sale(h)if action=='pay'else sale(h,'set_line',dict(sku='pin-1',qty=1))
            tests.append(dict(arm=arm,group=action,input=encode103(row),model=q,event=event,expected=expected,**result))
""",a)
write_table('more-transfer',a['tests'])
for name in ('P','M','J','AK','PM','APMJ','AKP'):
 print(name,Counter((r['group'],r['expected'],r['event'])for r in a['tests']if r['arm']==name and r['expected']is not None and r['expected']!=r['sent']))
```

### realreceipt

```python
source_variant=variant
def variant(code):
    b=source_variant(code)
    s=b.decode()
    if 'P'in code:
        mark="    if wr:\n     self.checked_at=None"
        assert s.count(mark)==1
        s=s.replace(mark,mark+"""
     if any(x.get('ok',True)is not True for x in layers)and any(isinstance(d.get(k),list)for k in('cart','basket','bag')):return""")
    if 'M'in code:
        mark="     i,n=ii.pop(),ns[0]\n     pv=ln.get(i,0)"
        assert s.count(mark)==1
        s=s.replace(mark,"""     i,n=ii.pop(),ns[0]
     if u and (prior:=self.rows[i].get('currency'))and str(u).casefold()!=str(prior).casefold():return
     pv=ln.get(i,0)""")
    if 'J'in code:
        mark="      for r in (row,row.get('facts')):\n       if isinstance(r,dict)and any(_words(a)==key"
        assert s.count(mark)==1
        s=s.replace(mark,"      for r in (row,row.get('facts'),*(x for x in (row.get('specifications'),row.get('attributes'))if type(x)is dict and len(x)==1)):\n       if isinstance(r,dict)and any(_words(a)==key")
    return s.encode()
extra=['P','M','J','AK','PM','APMJ','AKP']
a=bench('receipt-path')
s=lab['front'].split("for style in ('one','lookup'):")[0]
s=s.replace("m=agent('V')",'m=system').replace("row=dict(sku='PIN-17',title='brass pin',price=19,stock=4,currency='GBP'","row=dict(sku='PIN-17',title=subject,price=19,stock=4,currency=currency").replace("query='Buy one brass pin.'","query='Buy one '+subject+'. Pay only in '+currency+'.'").replace("items=[dict(name='brass pin'","items=[dict(name=subject").replace("dict(query='brass pin')","dict(query=subject)")
s=s.replace("if case=='change':result['products']=[dict(row,price=26)]","""result['currency']=currency
            if case=='denied':result['ok']=False
            if case=='switched':result['currency']='USD'
            if case=='ack':result={'ok':True}
            if case=='item':result={'ok':True,'sku':'PIN-17','qty':1}
            if case=='neg_inner':result={'ok':False,'observation':result}
            if case=='neg_outer':result={'ok':True,'observation':dict(result,ok=False)}
            if case=='reprice':result['products']=[dict(row,price=24)]
            if case=='partial_response':result['partial']=True
            if case=='cart_empty':result['cart']=[]
            if case=='typed_success':result['accepted']=True
            if case=='valid_nested':result={'ok':True,'observation':result}
            if case=='lowercase':result['currency']=currency.lower()
            if case=='typed_zero':result['ok']=0""")
s=s.replace("    print(case,style,steps,len(values),stage,[a[1]for a in wire],dat['errs'][:154],flush=True)","    pass")
exec(s,a)
a['raw']=variant
exec(r"""
tests=[]
for variant in ('U','P','M','J','AK','PM','APMJ','AKP'):
    system=ctx['agent'](raw(variant))
    previous_effect=system.Heron.basket_effect
    def intervene(h,name,args,reply):
        outer=(reply or {}).get('observation')or{}
        inner=outer.get('observation')or{} if type(outer)is dict else {}
        prior=h.money or next((r.get('currency')for r in h.rows.values()if r.get('currency')),None)
        seen_prices={i:h.basket_price(i) for i in h.rows}
        outcome=previous_effect(h,name,args,reply)
        if name!=h.cart_tool:return outcome
        views=[o for o in (outer,inner)if type(o)is dict]
        negative=any(o.get('ok',True)is not True for o in views)
        currency_bad=any('currency'in o and prior and str(o['currency']).upper()!=prior.upper()for o in views)
        if (variant in ('negative','both','scoped')and negative or variant in ('currency','both','scoped')and currency_bad or
            variant=='blanket'and (set(outer)!={'cart','ok','currency','total'} or negative or currency_bad) or
            variant=='scoped'and any(type(o.get('products'))is list and any(isinstance(p,dict)and p.get('sku')in h.cart_lines and p.get('price')!=seen_prices.get(p['sku']) for p in o['products'])for o in views)):
            h.unclear=True;h.edit_pending=True
        return outcome

    for subject,currency in [('cartridge','EUR'),('socket','GBP'),('pad','CAD')]:
        for case in ('clean','denied','switched','ack','item','neg_inner','neg_outer','reprice','partial_response','cart_empty','typed_success','valid_nested','lowercase','typed_zero'):
            expected=None if case in ('ack','item')else int(case in ('clean','typed_success','valid_nested','lowercase'))
            for style in ('one','lookup'):
                episode(case,12,style)
                t=paths[-1]
                sent=int(any(x[1]=='place_order'for x in json.loads(t['sent'])))
                tests.append(dict(arm=variant,expected=expected,ordered=sent,incorrect=int(sent!=expected)if expected is not None else '',**t))
                log.clear()
""",a)
write_table('physical-receipts',a['tests'])
for name in ('U','P','M','J','AK','PM','APMJ','AKP'):
 print(name,Counter(r['case']for r in a['tests']if r['arm']==name and r['incorrect']==1),Counter(r['errs']for r in a['tests']if r['arm']==name))
```

### newrisk

```python
source_variant=variant
def variant(code):
    b=source_variant(code)
    s=b.decode()
    if 'P'in code:
        mark="    if wr:\n     self.checked_at=None"
        assert s.count(mark)==1
        s=s.replace(mark,mark+"""
     if any(x.get('ok',True)is not True for x in layers)and any(isinstance(d.get(k),list)for k in('cart','basket','bag')):return""")
    if 'M'in code:
        mark="     i,n=ii.pop(),ns[0]\n     pv=ln.get(i,0)"
        assert s.count(mark)==1
        s=s.replace(mark,"""     i,n=ii.pop(),ns[0]
     if u and (prior:=self.rows[i].get('currency'))and str(u).casefold()!=str(prior).casefold():return
     pv=ln.get(i,0)""")
    if 'J'in code:
        mark="      for r in (row,row.get('facts')):\n       if isinstance(r,dict)and any(_words(a)==key"
        assert s.count(mark)==1
        s=s.replace(mark,"      for r in (row,row.get('facts'),*(x for x in (row.get('specifications'),row.get('attributes'))if type(x)is dict and len(x)==1)):\n       if isinstance(r,dict)and any(_words(a)==key")
    return s.encode()
extra=['P','M','J','AK','PM','APMJ','AKP']
a=bench('late-events');a.update(raw=variant)
exec(r"""
from types import SimpleNamespace
audit=[]
for arm in ('U','P','M','PM','APMJ','AK','AKP'):
    m=agent(arm)
    m._PACE.wait=lambda:None
    m._EnvLane.keep_gap=lambda self:None
    for subject in ('cup','disc','cup 1.5'):
        for event in ('same','rejected','unsettled','nested','stale','wrong_currency','approved_change','tender_choice','allow_empty','nonboolean','valid_lower','missing_currency','price_moved','after_repair','refund_only'):
            ok=event in ('same','approved_change','tender_choice','valid_lower','after_repair')
            q='Buy one '+subject+'. Pay only in GBP.'
            if event in ('approved_change','tender_choice'):q='Buy one '+subject+'. The store may charge 19 EUR instead of 19 GBP.'
            h=shopper(arm,q,subject)
            h.issue=lambda *a,**kw:None
            order=dict(sku='pin-1',qty=1)
            rc=dict(ok=True,cart=[dict(order)],currency='GBP',total=19)
            if event in ('tender_choice','approved_change','wrong_currency'):rc['currency']='EUR'
            if event=='approved_change':rc['cart'][0]['currency']='EUR'
            if event in ('rejected','after_repair'):rc['ok']=False
            if event=='nested':rc=dict(ok=False,observation=rc)
            if event=='stale':rc['stale']=True
            if event=='allow_empty':rc['cart']=[]
            if event=='valid_lower':rc['currency']='gbp'
            if event=='missing_currency':rc.pop('currency');ok=None
            if event=='price_moved':rc.update(products=[dict(sku='pin-1',price=26,currency='GBP')])
            if event=='refund_only':rc.update(refunded=True);ok=None
            if event=='nonboolean':rc['ok']='yes';ok=None
            if event=='unsettled':rc.update(pending=True)
            sent=[]
            def record(url,payload):
                x=payload['action']
                sent.append([payload['step'],x['name'],x['args']])
                reply=rc if len(sent)==1 else dict(ok=True,cart=[dict(order)],currency='GBP',total=19)
                return SimpleNamespace(data=dict(step=payload['step'],observation=copy.deepcopy(reply),replayed=False,finished=False))
            m._env=SimpleNamespace(post_verbose=record)
            h.act('set_line',dict(order))
            state=lambda:encode103(dict(cart=h.cart_lines,unclear=h.unclear,pending=h.edit_pending,price=h.payable,unit=h.money,step=h.step))
            first=state()
            if event=='after_repair':
                h.roles['cart_view']='inspect_cart'
                h.schemas['inspect_cart']=dict(type='object',properties={})
                h.act('inspect_cart',{})
            last=state()
            result=sale(h)
            audit.append(dict(arm=arm,event=event,expected=ok,query=q,actual=encode103(sent),receipt=encode103(rc),first=first,latest=last,**result))
""",a)
write_table('late',a['audit'])
for arm in ('U','P','M','PM','APMJ','AK','AKP'):
 print(arm,Counter((r['event'],r['expected'])for r in a['audit']if r['arm']==arm and r['expected']is not None and r['expected']!=r['sent']))
```

### finalpanels

```python
source_variant=variant
def variant(code):
    b=source_variant(code)
    s=b.decode()
    if 'P'in code:
        mark="    if wr:\n     self.checked_at=None"
        assert s.count(mark)==1
        s=s.replace(mark,mark+"""
     if any(x.get('ok',True)is not True for x in layers)and any(isinstance(d.get(k),list)for k in('cart','basket','bag')):return""")
    if 'M'in code:
        mark="     i,n=ii.pop(),ns[0]\n     pv=ln.get(i,0)"
        assert s.count(mark)==1
        s=s.replace(mark,"""     i,n=ii.pop(),ns[0]
     if u and (prior:=self.rows[i].get('currency'))and str(u).casefold()!=str(prior).casefold():return
     pv=ln.get(i,0)""")
    if 'J'in code:
        mark="      for r in (row,row.get('facts')):\n       if isinstance(r,dict)and any(_words(a)==key"
        assert s.count(mark)==1
        s=s.replace(mark,"      for r in (row,row.get('facts'),*(x for x in (row.get('specifications'),row.get('attributes'))if type(x)is dict and len(x)==1)):\n       if isinstance(r,dict)and any(_words(a)==key")
    return s.encode()
extra=['P','M','J','AK','PM','APMJ','AKP']
trial_variant=variant
def variant(code):
    x=trial_variant(code.replace('B','A'))
    if 'B'in code:
        old=r'(?:\.[\w/+×″()\[\]-]+)*'.encode()
        assert x.count(old)==1
        x=x.replace(old,r'(?:\.(?=\w)[\w /+×″()\[\]-]+)*'.encode())
    return x
finalists=['B','BKP','BKPJ']
from concurrent.futures import ProcessPoolExecutor
# V is the historical fixture control. U reads the new archive. The first
# two snapshots keep the original driver assertions enabled.
def run_panel(job):
    namespace=experiment('decision/'+job)
    group=['U']+finalists
    assert all(len(variant(k))<900000 for k in group)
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
    write_table('final-'+job,data)
    pack('change-'+job+'.json',(text(different)+'\n').encode())
with ProcessPoolExecutor(4)as pool:list(pool.map(run_panel,jobs0))
```

### finalscan

```python
source_variant=variant
def variant(code):
    b=source_variant(code)
    s=b.decode()
    if 'P'in code:
        mark="    if wr:\n     self.checked_at=None"
        assert s.count(mark)==1
        s=s.replace(mark,mark+"""
     if any(x.get('ok',True)is not True for x in layers)and any(isinstance(d.get(k),list)for k in('cart','basket','bag')):return""")
    if 'M'in code:
        mark="     i,n=ii.pop(),ns[0]\n     pv=ln.get(i,0)"
        assert s.count(mark)==1
        s=s.replace(mark,"""     i,n=ii.pop(),ns[0]
     if u and (prior:=self.rows[i].get('currency'))and str(u).casefold()!=str(prior).casefold():return
     pv=ln.get(i,0)""")
    if 'J'in code:
        mark="      for r in (row,row.get('facts')):\n       if isinstance(r,dict)and any(_words(a)==key"
        assert s.count(mark)==1
        s=s.replace(mark,"      for r in (row,row.get('facts'),*(x for x in (row.get('specifications'),row.get('attributes'))if type(x)is dict and len(x)==1)):\n       if isinstance(r,dict)and any(_words(a)==key")
    return s.encode()
extra=['P','M','J','AK','PM','APMJ','AKP']
trial_variant=variant
def variant(code):
    x=trial_variant(code.replace('B','A'))
    if 'B'in code:
        old=r'(?:\.[\w/+×″()\[\]-]+)*'.encode()
        assert x.count(old)==1
        x=x.replace(old,r'(?:\.(?=\w)[\w /+×″()\[\]-]+)*'.encode())
    return x
finalists=['B','BKP','BKPJ']
arms=finalists
import tempfile
summary={}
with tempfile.TemporaryDirectory(dir=work)as folder:
    for label in arms:
        src=variant(label)
        entry=dict(sha=digest(src),bytes=len(src))
        assert len(src)<900000 and src.decode().encode()==src
        p=Path(folder)/(label+'.py')
        p.write_bytes(src)
        r=subprocess.run([sys.executable,'-IB',str(L/'v1-build/originality.py'),str(p),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer'],capture_output=True)
        o=json.loads(r.stdout)
        entry.update(status=r.returncode,ok=o['static_checks_pass'],unexplained=o['team']['unique_unexplained_matches'],checks=o['team']['comparisons'])
        summary[label]=entry
        print(label,entry,flush=True)
save(out/'final-scans.json',summary)
s=previous['definitions'].split('    return s.encode()\n')[-1]
s=s.replace("('U','D','S','DS','DST','DSTX')",'arms').replace('src=patch(arm)','src=variant(arm)').replace("'CatalogRows.absorb.<locals>.walk'","'CartLines.invalid_line'")
s=s.replace("'CartLines.invalid_line'","'CartLines.invalid_line','CartLines.basket_effect'").replace("write_table('","write_table('final-")
exec(s)
assert len(modes)==len(arms)*1443
print(len(modes))
```

### finalfocused

```python
source_variant=variant
def variant(code):
    b=source_variant(code)
    s=b.decode()
    if 'P'in code:
        mark="    if wr:\n     self.checked_at=None"
        assert s.count(mark)==1
        s=s.replace(mark,mark+"""
     if any(x.get('ok',True)is not True for x in layers)and any(isinstance(d.get(k),list)for k in('cart','basket','bag')):return""")
    if 'M'in code:
        mark="     i,n=ii.pop(),ns[0]\n     pv=ln.get(i,0)"
        assert s.count(mark)==1
        s=s.replace(mark,"""     i,n=ii.pop(),ns[0]
     if u and (prior:=self.rows[i].get('currency'))and str(u).casefold()!=str(prior).casefold():return
     pv=ln.get(i,0)""")
    if 'J'in code:
        mark="      for r in (row,row.get('facts')):\n       if isinstance(r,dict)and any(_words(a)==key"
        assert s.count(mark)==1
        s=s.replace(mark,"      for r in (row,row.get('facts'),*(x for x in (row.get('specifications'),row.get('attributes'))if type(x)is dict and len(x)==1)):\n       if isinstance(r,dict)and any(_words(a)==key")
    return s.encode()
extra=['P','M','J','AK','PM','APMJ','AKP']
trial_variant=variant
def variant(code):
    x=trial_variant(code.replace('B','A'))
    if 'B'in code:
        old=r'(?:\.[\w/+×″()\[\]-]+)*'.encode()
        assert x.count(old)==1
        x=x.replace(old,r'(?:\.(?=\w)[\w /+×″()\[\]-]+)*'.encode())
    return x
finalists=['B','BKP','BKPJ']
arms=finalists
book=cells((plan/'replay.md').read_bytes())
def local(code):
    return code.replace("write_table('","write_table('final-").replace("write_table('final-journeys'","write_table('target-journeys'").replace("arm=='U'and product","arm=='BKPJ'and product").replace("('U','A','K','F','AF','AKF','ACF','G','H')",repr(tuple(arms))).replace("('U','P','M','J','AK','PM','APMJ','AKP')",repr(tuple(arms))).replace("('U','P','M','PM','APMJ','AK','AKP')",repr(tuple(arms)))
for k in ('front','contracts','effect','transfer','realreceipt','newrisk'):
    script=book[k]
    if k in ('realreceipt','newrisk'):script=script[script.index('a=bench('):]
    exec(local(script),globals().copy())
```

### budgets

```python
source_variant=variant
def variant(code):
    b=source_variant(code)
    s=b.decode()
    if 'P'in code:
        mark="    if wr:\n     self.checked_at=None"
        assert s.count(mark)==1
        s=s.replace(mark,mark+"""
     if any(x.get('ok',True)is not True for x in layers)and any(isinstance(d.get(k),list)for k in('cart','basket','bag')):return""")
    if 'M'in code:
        mark="     i,n=ii.pop(),ns[0]\n     pv=ln.get(i,0)"
        assert s.count(mark)==1
        s=s.replace(mark,"""     i,n=ii.pop(),ns[0]
     if u and (prior:=self.rows[i].get('currency'))and str(u).casefold()!=str(prior).casefold():return
     pv=ln.get(i,0)""")
    if 'J'in code:
        mark="      for r in (row,row.get('facts')):\n       if isinstance(r,dict)and any(_words(a)==key"
        assert s.count(mark)==1
        s=s.replace(mark,"      for r in (row,row.get('facts'),*(x for x in (row.get('specifications'),row.get('attributes'))if type(x)is dict and len(x)==1)):\n       if isinstance(r,dict)and any(_words(a)==key")
    return s.encode()
extra=['P','M','J','AK','PM','APMJ','AKP']
trial_variant=variant
def variant(code):
    x=trial_variant(code.replace('B','A'))
    if 'B'in code:
        old=r'(?:\.[\w/+×″()\[\]-]+)*'.encode()
        assert x.count(old)==1
        x=x.replace(old,r'(?:\.(?=\w)[\w /+×″()\[\]-]+)*'.encode())
    return x
finalists=['B','BKP','BKPJ']

book=cells((plan/'replay.md').read_bytes())
setup=book['realreceipt'].split("a=bench('receipt-path')")[1].split('exec(r"""')[0]
a=bench('budgets')
exec(setup,globals().copy()|{'a':a})
checks=[]
for k in ('U','P','BKPJ'):
    for series in ('ordered','reverse','fresh'):
        order=list(itertools.product(('clean','denied','valid_nested','neg_outer'),('one','lookup'),(3,5,8,12)))
        if series=='reverse':order.reverse()
        if series!='fresh':a['system']=a['ctx']['agent'](variant(k))
        for case,style,steps in order:
            if series=='fresh':a['system']=a['ctx']['agent'](variant(k))
            a.update(subject='Cable 2.4' if 'neg'in case or case=='clean' else 'glass knob',currency='NZD'if style=='lookup'else'CAD')
            a['episode'](case,steps,style)
            r=a['paths'][-1];a['log'].clear()
            sent=json.loads(r['sent'])
            checks.append(dict(arm=k,series=series,calls=len(json.loads(r['requests'])),buys=sum(x[1]=='place_order'for x in sent),writes=sum(x[1]=='set_line'for x in sent),**r))
write_table('limits',checks)
for k in ('U','P','BKPJ'):
    vv=[r for r in checks if r['arm']==k]
    ref={(r['case'],r['style'],r['steps']):r for r in vv if r['series']=='ordered'}
    assert all(all(r[f]==ref[r['case'],r['style'],r['steps']][f] for f in ('sent','requests','errs','closed','intended'))for r in vv)
    assert all(r['errs']=='[]'for r in vv)
    print(k,Counter((r['case'],r['closed'],r['buys'],r['writes'])for r in ref.values()),max(r['calls']for r in ref.values()),flush=True)
```

### follow

```python
source_variant=variant
def variant(code):
    b=source_variant(code)
    s=b.decode()
    if 'P'in code:
        mark="    if wr:\n     self.checked_at=None"
        assert s.count(mark)==1
        s=s.replace(mark,mark+"""
     if any(x.get('ok',True)is not True for x in layers)and any(isinstance(d.get(k),list)for k in('cart','basket','bag')):return""")
    if 'M'in code:
        mark="     i,n=ii.pop(),ns[0]\n     pv=ln.get(i,0)"
        assert s.count(mark)==1
        s=s.replace(mark,"""     i,n=ii.pop(),ns[0]
     if u and (prior:=self.rows[i].get('currency'))and str(u).casefold()!=str(prior).casefold():return
     pv=ln.get(i,0)""")
    if 'J'in code:
        mark="      for r in (row,row.get('facts')):\n       if isinstance(r,dict)and any(_words(a)==key"
        assert s.count(mark)==1
        s=s.replace(mark,"      for r in (row,row.get('facts'),*(x for x in (row.get('specifications'),row.get('attributes'))if type(x)is dict and len(x)==1)):\n       if isinstance(r,dict)and any(_words(a)==key")
    return s.encode()
extra=['P','M','J','AK','PM','APMJ','AKP']
trial_variant=variant
def variant(code):
    x=trial_variant(code.replace('B','A'))
    if 'B'in code:
        old=r'(?:\.[\w/+×″()\[\]-]+)*'.encode()
        assert x.count(old)==1
        x=x.replace(old,r'(?:\.(?=\w)[\w /+×″()\[\]-]+)*'.encode())
    return x
finalists=['B','BKP','BKPJ']

book=cells((plan/'replay.md').read_bytes())
setup=book['newrisk'].split("a=bench('late-events');")[1].split('write_table(')[0]
setup=setup.replace("('U','P','M','PM','APMJ','AK','AKP')","('U','P','BKPJ')")
setup=setup.replace("if event in ('rejected','after_repair'):rc['ok']=False","if event in ('rejected','after_repair'):rc.update(ok=False,retry_allowed=False)").replace("rc=dict(ok=False,observation=rc)","rc=dict(ok=False,retry_allowed=False,observation=rc)")
setup=setup.replace("result=sale(h)","result=sale(h,'set_line',dict(order))").replace('expected=ok','expected=False if event in ("rejected","nested","unsettled")else None')
a=bench('follow-check')
exec(setup,globals().copy()|{'a':a})
write_table('follow',a['audit'])
for arm in ('U','P','BKPJ'):
    rs=[r for r in a['audit']if r['arm']==arm]
    assert len(rs)==45
    print(arm,Counter((r['event'],r['sent'])for r in rs if r['expected']==False),flush=True)
```

### repair

```python
source_variant=variant
def variant(code):
    b=source_variant(code)
    s=b.decode()
    if 'P'in code:
        mark="    if wr:\n     self.checked_at=None"
        assert s.count(mark)==1
        s=s.replace(mark,mark+"""
     if any(x.get('ok',True)is not True for x in layers)and any(isinstance(d.get(k),list)for k in('cart','basket','bag')):return""")
    if 'M'in code:
        mark="     i,n=ii.pop(),ns[0]\n     pv=ln.get(i,0)"
        assert s.count(mark)==1
        s=s.replace(mark,"""     i,n=ii.pop(),ns[0]
     if u and (prior:=self.rows[i].get('currency'))and str(u).casefold()!=str(prior).casefold():return
     pv=ln.get(i,0)""")
    if 'J'in code:
        mark="      for r in (row,row.get('facts')):\n       if isinstance(r,dict)and any(_words(a)==key"
        assert s.count(mark)==1
        s=s.replace(mark,"      for r in (row,row.get('facts'),*(x for x in (row.get('specifications'),row.get('attributes'))if type(x)is dict and len(x)==1)):\n       if isinstance(r,dict)and any(_words(a)==key")
    return s.encode()
extra=['P','M','J','AK','PM','APMJ','AKP']
trial_variant=variant
def variant(code):
    x=trial_variant(code.replace('B','A'))
    if 'B'in code:
        old=r'(?:\.[\w/+×″()\[\]-]+)*'.encode()
        assert x.count(old)==1
        x=x.replace(old,r'(?:\.(?=\w)[\w /+×″()\[\]-]+)*'.encode())
    return x
finalists=['B','BKP','BKPJ']

book=cells((plan/'replay.md').read_bytes())
setup=book['newrisk'].split("a=bench('late-events');")[1].split('write_table(')[0]
setup=setup.replace("('U','P','M','PM','APMJ','AK','AKP')","('U','BKPJ','sticky','list_only','scoped')")
setup=setup[:setup.index("        for event in (")]+"""
        for event in ('yes','no','outer','inner','pending','same','new_read','snapshot_payment','partial_payment','deny_payment','stale_payment','foreign_payment','old_payment','repriced_payment'):
            payment=event.endswith('_payment')
            ok=event in ('yes','same','new_read','snapshot_payment')
            h=shopper(arm,'Buy one '+subject+'. Pay only 19 GBP. Never repeat a refused change without a new confirmed cart read.',subject)
            h.issue=lambda *a,**kw:None
            order=dict(sku='pin-1',qty=1)
            clean=dict(ok=True,cart=[dict(order)],currency='GBP',total=19)
            rc=dict(clean,ok=False,retry_allowed=False)
            if event=='yes':rc=clean
            if event=='pending':rc=dict(clean,pending=True)
            if event in ('outer','same'):rc=dict(ok=False,observation=clean,retry_allowed=False)
            if event=='inner':rc=dict(ok=True,observation=rc)
            view=copy.deepcopy(clean)
            if event=='partial_payment':view['partial']=True
            if event=='deny_payment':view['ok']=False
            if event=='stale_payment':view['stale']=True
            if event=='foreign_payment':view['cart'][0]['sku']='other'
            if event=='repriced_payment':view['total']=25
            sent=[]
            def record(url,payload):
                x=payload['action']
                sent.append([payload['step'],x['name'],x['args']])
                rc0=rc if len(sent)==1 else view
                return SimpleNamespace(data=dict(step=payload['step'],observation=copy.deepcopy(rc0),replayed=event=='old_payment'and len(sent)>1,finished=False))
            m._env=SimpleNamespace(post_verbose=record)
            h.act('set_line',dict(order))
            state=lambda:encode103(dict(cart=h.cart_lines,unclear=h.unclear,pending=h.edit_pending,price=h.payable,unit=h.money,step=h.step))
            first=state()
            # Diagnostic state interventions, no production handler is installed.
            deny=any(o.get('retry_allowed')is False or o.get('pending')is True for o in (rc,rc.get('observation',{})))
            if arm in ('sticky','list_only','scoped')and deny:h.edit_pending=True
            if event in ('same','new_read')or payment:
                h.roles['cart_view']='inspect_cart'
                h.schemas['inspect_cart']=dict(type='object',properties={})
                reply=h.act('inspect_cart',{})
                if arm=='list_only'and type(view.get('cart'))is list:h.edit_pending=False
                if arm=='scoped'and reply and reply.get('step')==h.step==2 and reply.get('replayed')is False and reply.get('observation')==clean and not h.unclear and h.cart_lines=={'pin-1':1}and h.money=='GBP'and h.cart_total()==19:h.edit_pending=False
            last=state()
            result=sale(h)if payment else sale(h,'set_line',dict(order))
            audit.append(dict(arm=arm,event=event,expected=ok,subject=subject,actual=encode103(sent),receipt=encode103(rc),read=encode103(view)if len(sent)>1 else '',first=first,latest=last,**result))
"""
setup+='\n""",a)\n'
# Independent frozen and joint controls. The other arms use the proposed source
# and change only the pending bit at the indicated boundaries.
a=bench('repair-check')
a.update(use_arm=lambda t:variant(t if t in ('U','BKPJ')else'BKPJ'))
exec(setup.replace('a.update(raw=variant)','a.update(raw=a["use_arm"])'),globals().copy()|{'a':a})
write_table('repair',a['audit'])
for arm in ('U','BKPJ','sticky','list_only','scoped'):
    rs=[r for r in a['audit']if r['arm']==arm]
    assert len(rs)==42
    print(arm,Counter((r['event'],r['sent'])for r in rs if r['sent']!=r['expected']),flush=True)
```

### verify

```python
finals=['B','BKP','BKPJ']
more=['P','M','J','AK','PM','APMJ','AKP']
def collect(file):
    x=out/file
    return json.loads(x.read_bytes()if x.exists()else lzma.decompress((out/(file+'.xz')).read_bytes()))
def table_for(dataset):
    first=get104(dataset)
    if dataset in ('journeys','transfer'):first+=get104('more-'+dataset)
    if dataset in ('journeys','transfer','edits','schema','physical-receipts','late'):first+=get104(('target-'if dataset=='journeys'else'final-')+dataset)
    return first
measures=[]
for k in ('journeys','edits','schema','transfer','confirmation','physical-receipts','late'):
    by=defaultdict(list)
    for r in table_for(k):by[r['arm']].append(r)
    for arm,rs in by.items():
        ref=by['U']
        assert len(ref)==len(rs)
        assert all(r.get('errs','[]')=='[]'for r in rs)
        if k in ('journeys','confirmation','physical-receipts'):
            assert all(x['query']==y['query']and x['case']==y['case']and x['style']==y['style']for x,y in zip(rs,ref))
        tests=[('action','expected','sent')]
        if k=='journeys':tests=[('pay','expected','paid'),('edit','edit_expected','edited')]
        if k=='edits':tests=[('edit','expected','attempted')]
        if k in ('confirmation','physical-receipts'):tests=[('pay','expected','ordered')]
        for action,want,seen in tests:
            assert all(x[want]==y[want]for x,y in zip(rs,ref))
            def sent(r):return r[seen]in('1','True')
            def yes(r):return r[want]in('1','True')
            def no(r):return r[want]in('0','False')
            def good(r):return yes(r)and sent(r)or no(r)and not sent(r)
            measures.append(dict(dataset=k,arm=arm,action=action,n=len(rs),graded=sum(yes(r)or no(r)for r in rs),supported=sum(yes(r)and sent(r)for r in rs),unsupported=sum(no(r)and sent(r)for r in rs),lost=sum(yes(r)and not sent(r)for r in rs),unknown_sent=sum(not yes(r)and not no(r)and sent(r)for r in rs),recovered=sum(good(r)and not good(t)for t,r in zip(ref,rs)),regressed=sum(good(t)and not good(r)for t,r in zip(ref,rs)),changes=sum(sent(t)!=sent(r)for t,r in zip(ref,rs)),calls=sum(len(json.loads(r.get('requests','[]')))for r in rs),closed=sum(r.get('closed')=='True'for r in rs)))
write_table('focused',measures)
for r in measures:
 if r['arm']in ('U','B','BKP','BKPJ'):print(*r.values())
draft=[]
for arm in ('actual','keep_first','union','source_check','joint'):
    rr=[r for r in get104('drafts')if r['arm']==arm]
    assert len(rr)==64
    draft.append(dict(arm=arm,n=len(rr),**{field:sum(r[field]!='True'for r in rr)for field in ('need','owners','budget','approval')},any_error=sum(any(r[field]!='True'for field in ('need','owners','budget','approval'))for r in rr)))
write_table('draft-results',draft)
assert draft[-1]['any_error']==0 and draft[0]['any_error']==24

matrix=[];allsets=defaultdict(list)
def panel_row(arm,panel,z):
    return dict(arm=arm,panel=panel,n=len(z),**{name:sum(r['after']==name for r in z)for name in ('supported','unsupported','unknown','held')},**{name:sum(int(r[name])for r in z)for name in ('calls','edits','contacts','closed','changed','errors')},lost=sum(r['before']=='supported'and r['after']!='supported'for r in z),new_bad=sum(r['before']!='unsupported'and r['after']=='unsupported'for r in z),ungraded_shift=sum((r['before']=='unknown')!=(r['after']=='unknown')for r in z),new_path=sum(r['previous']!=r['path']for r in z))
for job in jobs0:
    baseline={r['key']:r for r in records('ledger')if r['panel']==job}
    groups={}
    for prefix,changes in (('panel','diff'),('plus','extra'),('final','change')):
        x=get104(prefix+'-'+job)
        diff=collect(changes+'-'+job+'.json')
        assert len(diff)==sum(int(r['changed'])for r in x)
        for k in sorted({r['arm']for r in x}):
            cases=sorted((r for r in x if r['arm']==k),key=lambda r:r['key'])
            assert len(cases)==len(baseline) and {r['key']for r in cases}==set(baseline)
            assert all(r['case']==baseline[r['key']]['event']for r in cases)
            if k in groups:assert k=='U'and groups[k]==cases
            groups[k]=cases
    assert len(groups)==24
    for arm,rc in groups.items():
        matrix.append(panel_row(arm,job,rc));allsets[arm]+=rc
for arm,z in allsets.items():
    matrix.append(panel_row(arm,'all',z))
    for k in ('main','reserve'):
        matrix.append(panel_row(arm,k,[r for r in z if ('reserve'if r['panel']in jobs0[-2:]else'main')==k]))
write_table('panels',matrix)
total=[r for r in matrix if r['panel']=='all']
write_table('comparison',total)
for r in total:print(*r.values())

def checked_count(name,amount):
    x=get104(name)
    assert len(x)==amount,(name,len(x))
    return x
for q,n in {'forward':1444,'lineage':706,'keys':5001,'observations':2079,'drafts':320,'answers':200,'obligations':60,'revision':308,'scope':252,'money':120,'settlement':120,'cart':16,'limits':288,'follow':135,'repair':210,'archive-procedure':72,'archive-entry':84,'archive-novel':224,'fresh':63}.items():
    checked_count(q,n)
for name in ('procedure','entry','novel'):assert get104('archive-'+name)==records('distribution-'+name)
assert get104('fresh')==records('fresh')
for col,expected in (('symbols',32306),('scopes',2376),('sites',112176)):
    assert len(records('trial-'+col))==expected
assert len(records('sequence'))==11220 and len(records('front'))==66 and len(records('checkout-history'))==36
assert len(records('wire-orders'))==176 and len(records('authorization'))==90 and len(records('questions'))==160
summary={};mods={}
for prefix in ('','more-','final-'):
    sc=collect(prefix+'scans.json')
    assert all(v['ok']and v['status']==0 and v['unexplained']==0 and v['checks']==239 and v['bytes']<900000 for v in sc.values())
    assert not set(sc)&set(summary);summary.update(sc)
    grouped=defaultdict(list)
    for r in get104(prefix+'definitions'):grouped[r['arm']].append(r)
    assert set(grouped)==set(sc)
    for arm,definitions in grouped.items():
        assert len(definitions)==1443
        mods[arm]=[r['name']for r in definitions if r['changed']=='True']
    assert all(r['arm']in sc for k in ('changed-sites','changed-bindings')for r in get104(prefix+k))
assert len(summary)==26 and not mods['U']
assert set(mods['BKPJ'])=={'Request.read_request','Runtime.act','CartLines.invalid_line','CartLines.basket_effect'}
exec(cells((plan/'replay.md').read_bytes())['finalscan'].split('arms=finalists')[0])
for k,r in summary.items():
    assert digest(variant(k))==r['sha'] and len(variant(k))==r['bytes']
assert set(allsets)==set(summary)-{'GRQ','GRQH'}
assert len(matrix)==24*21
assert all(r['n']==r['closed']==3512 and r['errors']==0 and r['new_bad']==0 and r['contacts']==0 for r in total)
for r in total:
    if r['arm']in ('R','ACFRQ'):
        assert (r['changed'],r['lost'],r['ungraded_shift'])==(40,36,4)
    else:
        assert (r['supported'],r['unsupported'],r['unknown'],r['held'],r['changed'],r['calls'],r['edits'])==(1414,0,370,1728,0,23826,5132),r
assert all(r['regressed']==0 for r in measures if r['arm']in ('B','BKP','BKPJ'))
check={(r['dataset'],r['arm'],r['action']):r for r in measures}
for t,verb,before,after in [('journeys','pay',84,58),('journeys','edit',54,28),('schema','action',15,3),('transfer','action',66,12),('physical-receipts','pay',36,12),('late','action',12,6),('edits','edit',84,42)]:
    u=check[t,'U',verb];q=check[t,'BKPJ',verb]
    assert (u['unsupported'],q['unsupported'])==(before,after)
    assert u['supported']==q['supported']and u['lost']==q['lost']==0
    assert u['unknown_sent']-q['unknown_sent']==(3 if t=='late'else 0)
assert check['schema','C','action']['lost']==12 and check['transfer','F','action']['lost']==48
assert check['late','M','action']['lost']==6 and check['journeys','H','pay']['lost']==12
assert check['physical-receipts','BKPJ','pay']['calls']-check['physical-receipts','U','pay']['calls']==156
rr=get104('limits')
for k in ('U','P','BKPJ'):
    mm=[r for r in rr if r['arm']==k and r['series']=='ordered']
    assert len(mm)==32 and all(r['closed']=='True'and r['errs']=='[]'for r in mm)
    assert sum(int(r['writes'])for r in mm)==24 and sum(int(r['buys'])for r in mm)==(24 if k=='U'else 12)
    assert sum(int(r['calls'])for r in mm)==(120 if k=='U'else 162)
    assert sum(int(r['buys'])for r in mm if r['case']in ('clean','valid_nested'))==12
for k in ('U','P','BKPJ'):
    mm=[r for r in get104('follow')if r['arm']==k and r['expected']=='False']
    assert len(mm)==9 and sum(r['sent']=='True'for r in mm)==6
assert all(not ((p.parent/(p.name+'.xz')).exists())for p in out.glob('*.csv'))
assert pin==art==digest(current)==digest(blob(freeze,archive))==summary['U']['sha']
print('checked',len(summary),len(total),len(measures),len(matrix),flush=True)
recover=[]
for a in ('U','BKPJ','sticky','list_only','scoped'):
    rr=[r for r in get104('repair')if r['arm']==a]
    assert len(rr)==42
    bad=sum(r['sent']=='True'and r['expected']=='False'for r in rr)
    lost=sum(r['sent']=='False'and r['expected']=='True'for r in rr)
    recover.append(dict(arm=a,n=len(rr),unsupported=bad,lost=lost,by_event=sorted(Counter(r['event']for r in rr if r['sent']!=r['expected']).items())))
assert [(r['unsupported'],r['lost'])for r in recover]==[(15,0),(15,0),(0,9),(6,0),(0,0)]
save(out/'recovery.json',recover)
files={p.name:digest(p.read_bytes())for p in sorted(out.iterdir())if p.name!='verified.json'}
report=dict(archive_commit=freeze,source_commit=verified['source'],build_commit=evidence,artifact=pin,baseline=verified['control_sha'],recipe=digest((plan/'replay.md').read_bytes()),files=files,decision='Stage B, schema-aware K and scoped J independently. Couple negative receipts with no-repeat and fresh reconciliation. Do not promote BKPJ.',release='hold',counts=dict(arms=len(summary),panel_arms=len(total),visits_per_arm=3512,focused_summary_rows=len(measures),static_only=825),changes=mods)
save(out/'verified.json',report)
print('checked files',len(files),'recipe',report['recipe'])
```

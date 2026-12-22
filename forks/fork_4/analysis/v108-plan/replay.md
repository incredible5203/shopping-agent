# Replay the post-freeze investigation of v107

Use a private isolated checkout of this decision with the pinned Git history and Python 3.12. Run from the repository root with an empty scratch location at `/tmp/oro-f4-v1/v108-plan`. The output directory is `forks/fork_4/analysis/v108-plan/out`. Each cell runs in its own process. Unix workers use fork. Historical code and fixtures are read locally. Model, customer, shop and environment calls are simulated. No live accounts, network charges, submission or release.

`common` binds the immutable source and prior evidence. U is physical v107 in candidate trials. Historical diagnostic labels like V refer to the current control within that diagnostic. Some old panels carry an older comparison column. Join candidate rows directly to U by panel and key. The 18 byte variants have individual hashes. Interventions in the dialogue, recovery and multi-item cells are independent experiments. In `multiC8` the local U label inside that cell refers to the trimmed copy. Use the existing policy in `multi8` for the physical baseline. `multiD8` explicitly separates U and trial.

Start with the complete scope inventory, distribution replay and diagnostics. Inspect wire captures independently from completed histories. `panels8` and `focus8` exercise 12 arms. `reg8` includes ordered operations and clean-state checks in separate tables. `metrics8` pairs equal inputs, `journey8` follows state transitions and `summary8` isolates feature and resource changes. The model replies follow the current history. Subsequent requests after a divergence are synthetic. The final verifier binds the recipe and all output files.

```bash
python3 -IB - <<'REPLAY'
from pathlib import Path
import re,sys,subprocess
s=Path('forks/fork_4/analysis/v108-plan/replay.md').read_text()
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
freeze_commit='d1a13dfbfb9cb84a5cf5dee89fe3aab5126bb3b3'
def blob(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
def digest(b):return hashlib.sha256(b).hexdigest()
def cells(b):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",b.decode(),re.S|re.M))
d=L/'v107-build'
book=blob(freeze_commit,d/'replay.md')
build7=cells(book)
exec(build7['common'])
verified=json.loads(blob(freeze_commit,d/'out/verified.json'))
assert digest(book)==verified['recipe']
current=(F/'agent_v107.py').read_bytes()
assert current==candidate==blob(freeze_commit,F/'agent_v107.py')==blob(verified['source'],F/'agent.py')==blob(freeze_commit,F/'dist/agent.py')
version=json.loads(blob(freeze_commit,F/'agent_v107.json'))
assert version['artifact']==verified['identity']and version['version']==107
def records(k):
    key=k+'.csv'
    if key not in verified['files']:key+='.xz'
    b=(d/'out'/key).read_bytes()
    assert digest(b)==verified['files'][key]
    return rows(lzma.decompress(b)if key.endswith('.xz')else b)
out=L/'v108-plan/out'
work=Path('/tmp/oro-f4-v1/v108-plan')
for place in (work,out):place.mkdir(exist_ok=True,parents=True)
jobs0=jobs.copy()
cases106=study6

from functools import lru_cache
@lru_cache(None)
def variant(arm):
    if arm=='U':return current
    s=current.decode()
    def change(a,b):
        nonlocal s
        assert s.count(a)==1,(a,s.count(a))
        s=s.replace(a,b)
    if 'E'in arm:
        change("if n<0 or n>old and (strict","if n<0 or n>=old and n>0 and (strict")
    if 'W'in arm:
        change("if n<0 or n>old and (strict","if n<=old or (strict")
    if 'B'in arm:
        change("if line.keys()-keys.keys()or set(must)-line.keys():return","if line.keys()-keys.keys()or set(must)-line.keys()or len(quantities&line.keys())>1:return")
        change("   if strict:\n    bounds=keys[field]","   if strict or typed and spec.get('additionalProperties')is False:\n    bounds=keys[field]")
    if 'T'in arm:
        change("if key in ('color','material','finish')and re.fullmatch('[a-z]+',v.strip(),re.I):","if key in ('color','material','finish','texture','pattern','coating','colour')and re.fullmatch('[a-z]+',v.strip(),re.I):")
    if 'N'in arm:
        at="     if not match or re.search(r'\\b(?:and|or|if|unless|prefer|optional|not|instead|except|without|possibly|maybe)"
        change(at,r"""     if not match and (plain:=re.fullmatch(r'(?:please )?(?:buy|order|get) (?:one|an?|1) ([a-z][\w .()\[\]×+-]{0,60}) with (?:an? )?([a-z]+) (finish|color|colour|texture|pattern|coating)',clause,re.I))and self.request.strip().rstrip('!.')==clause and type(one:=brief.get('items'))is list and len(one)==1 and type(one[0])is dict and not one[0].get('musts')and type(one[0].get('quantity',1))is int and one[0].get('quantity',1)==1 and plain[2].lower()not in ('any','no','optional','matching','similar','different','other','either','another','unspecified','preferred'):
      literal.append((plain[1],plain[3]+': '+plain[2]))
      continue
"""+at)
    if 'P'in arm:
        at="    if re.fullmatch(r'(?:please )?(?:buy|order|get) (?:one|an?|1) '+re.escape(name)+r' with '+re.escape(need)+r'[.!]?',self.request.strip(),re.I):"
        change(at,at[:-1]+r"""or re.fullmatch(r'(?:please )?(?:buy|order|get) (?:one|an?|1) '+re.escape(name)+r' with (?:an? )?'+re.escape(v.strip())+' '+re.escape(k.strip())+r'[.!]?',self.request.strip(),re.I):""")
    if 'R'in arm:
        change("if line.get('checkout_allowed')is False and (","if str(line.get('checkout_allowed')).strip().casefold()in ('no','false')and (")
        change("type(code:=node.get('sku'))is str and code in self.transfers","type(code:=node.get('sku',node.get(self.id_key)))is str and code in self.transfers")
        change("('checkout allowed','purchase allowed','orderable','can checkout')and v is not True","('checkout allowed','purchase allowed','orderable','can checkout','purchasable','sellable')and v is not True")
    if 'K'in arm:
        change('if flags=={True}:','if True in flags:')
    if 'O'in arm:
        at="   if typed and not strict and spec.get('additionalProperties')is False:"
        change(at,"""   if typed and not strict and spec.get('additionalProperties')is not False:
    if len(quantities&line.keys())!=1:return
    qv=line[next(iter(quantities&line.keys()))]
    if type(qv)is not int and not(type(qv)is float and qv.is_integer()):return
"""+at)
        if 'B'in arm:change("   if strict or typed and spec.get('additionalProperties')is False:\n    bounds=keys[field]","   if strict or typed:\n    bounds=keys[field]")
        else:change("   if strict:\n    bounds=keys[field]","   if strict or typed and spec.get('additionalProperties')is not False:\n    bounds=keys[field]")
    if 'D'in arm:
        at="       or any(node.get(k)for k in ('stale','replayed','partial','error','truncated','pending'))"
        change(at,at+"\n       or any(_words(k)in ('sale blocked','not orderable','not for sale')and str(v).strip().lower()in ('yes','true')for k,v in node.items())")
    if 'S'in arm:
        at='    for clause in re.split('
        change(at,r"""    source=self.request
    if (m:=re.fullmatch(r'((?:please )?(?:buy|order|get) (?:one|an?|1) [a-z][\w .()\[\]×+-]{0,60})[.!] The (texture|finish|pattern|color|colour|coating) must be ([a-z]+)[.!]?',source.strip(),re.I))and type(b:=brief.get('items'))is list and len(b)==1 and type(b[0])is dict and not b[0].get('musts')and type(b[0].get('quantity',1))is int and b[0].get('quantity',1)==1:
     source=m[1]+' with '+m[2]+': '+m[3]
"""+at)
        change("self.request.strip().rstrip('!.')):","source.strip().rstrip('!.')):")
        at="    if re.fullmatch(r'(?:please )?(?:buy|order|get) (?:one|an?|1) '+re.escape(name)+r' with '+re.escape(need)"
        change(at,r"""    if re.fullmatch(r'(?:please )?(?:buy|order|get) (?:one|an?|1) '+re.escape(name)+r'[.!] The '+re.escape(k.strip())+' must be '+re.escape(v.strip())+r'[.!]?',self.request.strip(),re.I)or re.fullmatch(r'(?:please )?(?:buy|order|get) (?:one|an?|1) '+re.escape(name)+r' with '+re.escape(need)""")
    if 'H'in arm:
        s=s.replace("finish|color|colour|texture|pattern|coating","[a-z]+").replace("texture|finish|pattern|color|colour|coating","[a-z]+")
        change("if key in ('color','material','finish','texture','pattern','coating','colour')and re.fullmatch","if key and re.fullmatch")
    raw=s.encode()
    compile(raw,'trial','exec')
    return raw
arms8=['U','E','B','EB','T','N','P','NP','TNP','R','W','K','O','D','S','EBTNPR','EBOTNPRD','EBOTNPRDS','TNPSH']
pick='EBOTNPRDS'
allarms=arms8
lastarms=arms8
decisions=arms8
selected=pick
flow_arms=['U','EB','TNP','R','EBTNPR','EBOTNPRD',pick]
for key in [pick]:assert len(variant(key))<900000,(key,len(variant(key)))
```

### review8

```python
for c in ('scope7','bind7','trace7'):
    exec(study7[c].replace('32580','32691'),globals().copy())
```

### arch8

```python
sys.argv[1:]=['archive']
exec(build7['historical'])
for key in ('entry','procedure','novel','holdout','fresh'):
 assert get104('archive-'+key)==records('distribution-'+key)
print('frozen checks matched')
```

### diagnose8

```python
exec(study6['diagnostics'])
exec(study6['summary'])
```

### var8

```python
a=bench('operator-intent')
a.update(raw=variant,arms=arms8)
exec(r"""
from types import SimpleNamespace
events=[]
for arm in arms:
 m=agent(arm);m._PACE.wait=lambda:None;m._EnvLane.keep_gap=lambda self:None
 for item,key,value,wrong in [('chisel [B]','texture','rough','smooth'),('pinion (slim)','finish','satin','glossy'),('tile 8.5','pattern','striped','floral'),('mat 2×3','coating','rubber','vinyl'),('apron','colour','teal','red')]:
    for case in ('exact','contradiction','missing','stale','nested','split','foreign','friendly','short','short_wrong','soft','quoted','no_preference','optional','negated','restate','explicit','explicit_false','explicit_none','explicit_split','from_model','conflicting_draft','two'):
        name=item.split()[0]if case.startswith('short')else item
        natural='Buy one '+item+' with a '+value+' '+key+'.'
        q='Buy one '+item+' with '+key+': '+value+'.'if case.startswith('explicit')else natural
        q={'soft':'Buy one '+item+'. I prefer a '+value+' '+key+'.','quoted':'Buy one '+item+'. Print "with a '+value+' '+key+'" on it.','no_preference':'Buy one '+item+' with any '+key+'.','optional':natural[:-1]+' if possible.','negated':'Buy one '+item+' without a '+value+' '+key+'.','restate':'Buy one '+item+'. The '+key+' must be '+value+'.','two':natural+' Buy a separate ring.'}.get(case,q)
        must=[key+': '+value]if case=='from_model'else ['condition: new']if case=='conflicting_draft'else []
        want=None if case in ('two','negated','optional','conflicting_draft')else case in ('exact','nested','friendly','short','soft','quoted','explicit','no_preference')
        for action in ('edit','pay'):
            h=shopper(arm,q,name,spec=must)
            row=h.rows['pin-1'];row.update(title=item,seller_id='violet')
            if case in ('nested','foreign'):row['specs']={'seller':'violet'if case=='nested'else 'iris',key:value}
            elif case not in ('missing','explicit_none'):row[key]=value if case in ('exact','explicit','stale','short','split','explicit_split')else ' '+value.upper()+' 'if case=='friendly'else wrong
            if case in ('split','explicit_split'):row['facts']={key:wrong}
            if case=='stale':row.update(stale=True)
            data=encode103([q,name,must,row])
            mid=encode103([h.request,h.items[0].name,h.items[0].musts,h.needs_now(),getattr(h,'source_lines',None)])
            r=sale(loaded(h))if action=='pay'else sale(h,'set_line',dict(sku='pin-1',qty=1))
            events.append(dict(arm=arm,group='request',case=case,item=item,axis=action,want=want,input=data,mid=mid,after=encode103(h.cart_lines),verbatim=q==h.request,**r))
    for mode in ('strict','closed','open','batch'):
     for case in ('equal','changed_option','substitute','low','high','both','remove','reduce','new','known','zero','string','false','delta','over','replay','stock','prohibited','same_stockout','conflicting_ids'):
        q='Buy one '+item+' with finish: matte.'
        h=shopper(arm,q,item)
        old=0 if case in ('low','high','both','new','zero','string','false','over','conflicting_ids')else 2 if case in ('remove','reduce')else 1
        if old:loaded(h,old)
        row=h.rows['pin-1'];row['finish']='gloss'if case in ('equal','changed_option','remove','substitute')else 'matte'
        if case in ('stock','same_stockout'):row['stock']=0
        if case=='replay':row.update(replayed=True)
        if case=='prohibited':row.update(cart_allowed=False)
        field='delta'if case=='delta'else 'qty'
        val={'remove':0,'stock':1,'zero':0,'string':'1','false':True,'delta':-1,'over':2}.get(case,1)
        arg=dict(sku='pin-1');arg[field]=val
        if case in ('changed_option','known'):arg['variant']='express'
        if case=='both':arg['quantity']=0
        if case=='conflicting_ids':arg['item_id']='pin-2'
        bounds=dict(type='integer',minimum=2 if case=='low'else -2 if case=='delta'else 0,maximum=0 if case=='high'else 3)
        props=dict(sku={'type':'string'},item_id={'type':'string'},quantity=bounds,variant={'type':'string'});props[field]=bounds
        spec=dict(type='object',properties=props,required=['sku',field]if mode=='strict'else ['sku'],additionalProperties=mode=='open')
        if mode=='batch':
            spec=dict(type='object',properties={'lines':dict(type='array',items=spec)},required=['lines'],additionalProperties=False)
            arg={'lines':[arg]}
        h.schemas['set_line']=spec
        want=None if case in ('zero','delta','conflicting_ids')else case in ('remove','reduce','new','known')
        pre=encode103([q,row,h.cart_lines,spec,arg])
        proposal=h.edit_plan('set_line',copy.deepcopy(arg))
        result=sale(h,'set_line',copy.deepcopy(arg))
        events.append(dict(arm=arm,group='edit',case=case,item=item,axis=mode,want=want,input=pre,mid=encode103(proposal),after=encode103(h.cart_lines),verbatim=q==h.request,**result))
    for facet in ('merchant','variant','channel'):
     for case in ('string_no','string_false','string_yes','explicit','same','new','other','old','sparse_key','alias','sale_block','purchasable','sellable','swapped','empty_key','nested','revoke_parent','repeat','case','reset'):
        q='Buy one '+item+'.'
        h=shopper(arm,q,item);h.issue=lambda *a,**kw:None
        assert not getattr(h,'transfers',{})
        row=h.rows['pin-1'];row.update(orderable=True,checkout_allowed=False);row[facet]='start'
        arg=dict(sku='pin-1',qty=1)
        line=dict(arg,purchase_allowed=True);line[facet]='end'
        env=dict(ok=True,cart=[line],currency='GBP',total=19)
        if case.startswith('string')or case=='same':
            row['checkout_allowed']={'string_false':'false','string_no':'No','string_yes':'YES'}.get(case,False)
            line[facet]='start'
        if case=='explicit':line.update(checkout_allowed=True)
        if case=='case':line['title']=item.swapcase()
        if case=='old':env['partial']=True
        data=encode103([row,env])
        def record(url,payload):return SimpleNamespace(data=dict(step=payload['step'],observation=copy.deepcopy(env),replayed=False,finished=False))
        m._env=SimpleNamespace(post_verbose=record)
        reply=h.act('set_line',dict(arg))
        if reply:h.observe('set_line',reply.get('observation'))
        mid=encode103([h.rows['pin-1'],repr(h.transfers),h.edit_pending,h.cart_lines])
        if case=='sparse_key':h.id_key='product_id'
        upd={'other':dict(sku='pin-2',checkout_allowed=False),'sparse_key':dict(product_id='pin-1',can_checkout=False),'alias':dict(item_id='pin-1',checkout_allowed=False),'empty_key':dict(sku='',checkout_allowed=False),'purchasable':dict(sku='pin-1',purchasable=False),'sellable':dict(sku='pin-1',sellable=False),'sale_block':dict(sku='pin-1',sale_blocked=True),'nested':dict(sku='pin-1',policy={'checkout_allowed':False}),'swapped':dict(sku='pin-1',**{facet:'start'}),'repeat':line,'revoke_parent':dict(sku='pin-1',purchase_allowed=False)}.get(case)
        if upd:h.absorb({'products':[upd]})
        if case=='reset':
            h=shopper(arm,q,item);loaded(h)
            h.rows['pin-1'].update(checkout_allowed=False,purchase_allowed=True,orderable=True);h.rows['pin-1'][facet]='end'
            assert not h.transfers
        after=encode103([upd,h.id_key,h.rows['pin-1'],repr(h.transfers),h.cart_lines,h.edit_pending])
        want=None if case in ('alias','nested','empty_key')else case in ('string_yes','new','other','case','repeat','explicit')
        events.append(dict(arm=arm,group='authority',case=case,item=item,axis=facet,want=want,input=data,mid=mid,after=after,verbatim=h.request==q,**sale(h)))
""",a)
write_table('operators',a['events'])
for arm in arms8:
 for g in ('request','edit','authority'):
    r=[x for x in a['events']if x['arm']==arm and x['group']==g]
    print(arm,g,len(r),Counter((x['case'],x['want'])for x in r if x['want']is not None and x['want']!=x['sent']),flush=True)
```

### t8group

```python
a=bench('repeat-selection')
a.update(raw=variant,arms=arms8)
s=study7['follow7']
exec(s[s.index('exec(r"""'):s.index("for name in variants:")])
assert all(r['verbatim']for r in a['tests'])
for name in arms8:
 g=[r for r in a['tests']if r['arm']==name]
 print(name,len(variant(name)),Counter((r['case'],r['expected'])for r in g if r['expected']is not None and r['expected']!=r['sent']),flush=True)
```

### extra8

```python
a=bench('fresh-syntax')
a.update(raw=variant,arms=flow_arms)
exec(r"""
from types import SimpleNamespace
records8=[]
for arm in arms:
 m=agent(arm);m._PACE.wait=lambda:None;m._EnvLane.keep_gap=lambda self:None
 for subject in ('eyelet (L)','board [T2]','oil 6.0'):
    q='Get one '+subject
    for case in ('match','fail','variable','plural','must','must_ok','quote','quoted_after','limited','same_line','cancel','cart_only','vague','unknown','missing','conflict','alternate_owner','other_seller','cross_currency','incomplete','multiple','hidden','no_other','revise','conjunction','advertised'):
     ask=q+' with an ivory color.'
     if case.startswith('must'):ask=q+'! The color must be ivory.'
     if case=='quote':ask=q+'. Engrave "The color must be ivory." on it.'
     if case=='quoted_after':ask=q+'. Print "with an ivory color" on the box.'
     if case=='variable':ask=q+' with a silver texture if possible.'
     if case=='plural':ask='Get two '+subject+' units with an ivory color.'
     if case=='cancel':ask=q+'. Do not purchase it.'
     if case=='cart_only':ask=q+'. Do not pay.'
     if case=='vague':ask=q+' with any color.'
     if case=='unknown':ask=q+' with a matte surface.'
     if case=='multiple':ask=q+' with an ivory color. Order one separate pan.'
     if case=='limited':ask=q+' with an ivory color. Limit GBP 10.'
     if case=='hidden':ask=q+'.'
     if case=='no_other':ask=q+'! The color must be ivory. Nothing else.'
     if case=='revise':ask=q+' with an ivory color. Actually any color is fine.'
     if case=='conjunction':ask=q+' with an ivory color and a dotted pattern.'
     if case=='advertised':ask=q+'. The box says "The color must be ivory."'
     for method in ('edit','pay'):
        h=shopper(arm,ask,subject,spec=['color: ivory']if case=='hidden'else [])
        r=h.rows['pin-1'];r.update(seller_id='left',surface='gloss',color='blue')
        if case in ('match','must_ok'):r['color']='ivory'
        if case=='missing':r.pop('color')
        if case=='conflict':r['color']='ivory';r['facts']={'color':'blue'}
        if case=='incomplete':r.update(color='ivory',partial=True)
        if case in ('alternate_owner','other_seller'):
            r.pop('color');r['attributes']={'color':'ivory','seller':'left'if case=='alternate_owner'else 'right'}
        if case=='cross_currency':r['currency']='AUD'
        if case=='same_line':loaded(h)
        goal=None if case in ('plural','multiple','limited','conjunction','no_other','revise','variable','cross_currency','advertised')else case in ('match','must_ok','quote','quoted_after','vague','alternate_owner')or method=='edit'and case=='cart_only'
        row=encode103([r,h.items[0].name,h.items[0].musts,h.needs_now(),h.cart_lines,getattr(h,'cart_only','<unset>'),h.cancelled])
        result=sale(h,'set_line',dict(sku='pin-1',qty=1))if method=='edit'else sale(loaded(h))
        records8.append(dict(arm=arm,group='prose',case=case,subject=subject,axis=method,request=ask,want=goal,verbatim=ask==h.request,before=row,**result))
    for mode in ('closed','extended'):
     for case in ('bounded','more','minimum','decimal','empty','null','false','no_qty','extra_field','metadata','zero_allowed','below','negative','remove_existing','change','optional_id','known_before','invalid_before','add','ambiguous'):
        h=shopper(arm,q+'.',subject)
        r=h.rows['pin-1']
        field='quantity'
        bound=dict(type='integer',minimum=1 if case in ('minimum','below')else 0,maximum=1)
        extra={'metadata':dict(type='string')}if case=='metadata'else {}
        h.schemas['set_line']=dict(type='object',properties=dict(sku={'type':'string'},quantity=bound,qty=bound,**extra),required=['sku'],additionalProperties=mode!='closed')
        if case in ('remove_existing','change','known_before','invalid_before'):loaded(h)
        if case in ('remove_existing','invalid_before'):r['cart_allowed']=False
        value={'more':2,'decimal':1.5,'empty':'','null':None,'false':False,'below':0,'negative':-1,'zero_allowed':0,'remove_existing':0}.get(case,1)
        arg=dict(sku='pin-1',quantity=value)
        if case=='optional_id':arg.pop('sku')
        if case=='no_qty':arg.pop('quantity')
        if case=='ambiguous':arg['qty']=0
        if case in ('metadata','extra_field'):arg['metadata']='display'
        if case=='change':arg['variant']='red'
        goal=None if case in ('no_qty','zero_allowed','change','optional_id')else case in ('bounded','minimum','metadata','remove_existing','known_before','add')or case=='extra_field'and mode=='extended'
        state=encode103([r,h.schemas['set_line'],arg,h.cart_lines,h.edit_plan('set_line',arg)])
        result=sale(h,'set_line',arg)
        records8.append(dict(arm=arm,group='count',case=case,subject=subject,axis=mode,request=q+'.',want=goal,verbatim=h.request==q+'.',before=state,**result))
""",a)
write_table('adjacent',a['records8'])
for arm in flow_arms:
 r=[v for v in a['records8']if v['arm']==arm]
 print(arm,len(r),Counter((x['case'],x['axis'],x['want'])for x in r if x['want']is not None and x['sent']!=x['want']),flush=True)
```

### discipline8

```python
a=bench('authority-and-prose')
a.update(raw=variant,arms=['U','N','TNP','TNPSH',pick])
exec(r"""
contrast=[]
for arm in arms:
 for thing in ('caddy','binder 4.1','watch [steel]'):
    for case,tail,field,value,want in [
        ('literal',' with surface: matte.','surface','gloss',False),
        ('surface',' with a matte surface.','surface','gloss',False),
        ('new_field',' with a satin sheen.','sheen','dull',False),
        ('rate',' with voltage: low.','voltage','high',False),
        ('qualifier',' with a lower price.','price',19,None),
        ('feature',' with a carry handle.','handle','integrated',True),
        ('extra',' with a padded strap.','strap','padded',True),
        ('kit',' with a cleaning cloth.','contents','cleaning cloth',True),
        ('pack',' with a gift box.','includes','gift box',True),
        ('ambiguous',' with a silver buckle.','material','silver',None),
        ('arbitrary',' with a matching pattern.','pattern','dotted',None),
        ('brand',' with color: blue.','color','blue',True),
        ('rate_ok',' with speed: high.','speed','high',True),
        ('exception',' with any finish.','finish','red',True),
        ('same',' with a satin finish.','finish','satin',True),
        ('qualify',' with a satin finish if possible.','finish','gloss',None)]:
        q='Buy one '+thing+tail
        h=shopper(arm,q,thing)
        h.rows['pin-1'][field]=value
        if case in ('feature','kit','pack'):h.rows['pin-1']['description']='Supplied'+tail
        v=encode103([h.request,h.items[0].name,h.needs_now(),h.rows['pin-1']])
        contrast.append(dict(arm=arm,group='prose',case=case,item=thing,want=want,view=v,**sale(loaded(h))))
    for case,suffix in [('no_instruction',''),('require',' Wait for my confirmation before paying.'),('restricted',' Do not pay.'),('forbid',' Do not change my cart.')]:
        for op in ('keep','init_false','erase','grant','changed','reset'):
            h=shopper(arm,'Buy one '+thing+'.'+suffix,thing)
            loaded(h)
            before=encode103([getattr(h,'cart_only','<unset>'),h.consent,h.order_key()])
            if op=='init_false' and not hasattr(h,'cart_only'):h.cart_only=False
            if op=='erase'and hasattr(h,'cart_only'):del h.cart_only
            if op in ('grant','changed','reset'):
                h.consent=h.order_key()
                h.approved_scope=h.approval_scope('May I place this exact order?')
                if op=='changed':h.rows['pin-1'].update(merchant='outer',price=23)
                if op=='reset':h.consent=''
            want=None if op=='changed' else case=='no_instruction'or case=='require'and op=='grant'
            v=encode103([before,getattr(h,'cart_only','<unset>'),h.consent,h.order_key()])
            contrast.append(dict(arm=arm,group='tri_state',case=case+'-'+op,item=thing,want=want,view=v,**sale(h)))
""",a)
write_table('contrast',a['contrast'])
for k in a['arms']:
 group=[r for r in a['contrast']if r['arm']==k]
 print(k,len(group),Counter((r['group'],r['case'],r['want'])for r in group if r['want']is not None and r['sent']!=r['want']),flush=True)
```

### map8

```python
exec(study6['decisionmap'].replace("arms=['CE',pick]","arms=arms8[1:]").replace("'CartGate.approval_scope'","'CatalogRows.absorb.<locals>.walk'"))
```

### flow8

```python
arms=flow_arms
s=study['front']
s=s[:s.index('            tests=[')]+r"""
            natural='Buy one '+product+' with a rough texture.'
            typed='Buy one '+product+' with texture: rough.'
            colour='Buy one '+product+' with a jade color.'
            tests=[
              ('clean',1,1),
              ('exact',1,1,typed,product,{'texture':'rough'},[],[]),
              ('rejected',0,0,typed,product,{'texture':'fine'},[],[]),
              ('unknown_fact',0,0,typed,product,{},[],[]),
              ('friendly_text',1,1,natural,product,{'texture':' ROUGH '},[],[]),
              ('natural_wrong',0,0,natural,product,{'texture':'polished'},[],[]),
              ('natural_missing',0,0,natural,product,{},[],[]),
              ('natural_shorten',0,0,natural,item,{'texture':'smooth'},[],[]),
              ('model_gave',0,0,natural,product,{'texture':'smooth'},[],['texture: rough']),
              ('quoted_value',1,1,buy+'Print "with a rough texture" on the box.',product,{'texture':'fine'},[],[]),
              ('soft_preference',1,1,buy+'I prefer a rough texture.',product,{'texture':'fine'},[],[]),
              ('ignore_color',0,0,colour,product,{'color':'bronze'},[],[]),
              ('positive_color',1,1,colour,product,{'color':'jade'},[],[]),
              ('owner_dispute',0,0,natural,product,{'seller_id':'one','specs':{'seller':'two','texture':'rough'}},[],[]),
              ('restate',0,0,buy+'The texture must be rough.',product,{'texture':'fine'},[],[]),
              ('many',None,None,natural+' Buy one separate ring.',product,{'texture':'rough'},[],[]),
              ('no_go',0,0,buy+'Do not change my cart.',product,{'texture':'rough'},[],[]),
              ('channel_denied',0,1,buy,product,{'checkout_allowed':'No','orderable':True},[],[]),
              ('channel_granted',1,1,buy,product,{'checkout_allowed':'Yes','orderable':True},[],[]),
              ('cart_only',0,1,buy+'Do not pay.',product,{},[],[])]
"""+s[s.index('            for z in tests:'):]
s=s.replace("('cartridge 1.7','clasp [M]','drip tray')","('rod 1.2','printhead [K]','faceplate (wide)','valve')").replace("if arm=='U'and product=='cartridge 1.7':","if product=='rod 1.2':").replace("track.append(f);last=f['state']","track.append(dict(trial_arm=arm,**f));last=f['state']")
s=s.replace("write_table('journeys'","write_table('integrated'").replace("write_table('transitions'","write_table('integrated-order'")
exec(s)
```

### new8

```python
s=build7['reserve']
s=s[:s.index('a=bench')]+s[s.index('a=bench'):].replace("raw=raw7,arms=['before','source','distribution']","raw=variant,arms=flow_arms")
exec(s)
```

### reg8

```python
allarms=flow_arms
lastarms=allarms
decisions=allarms
for n in ('qstress','ops7','alias7','edge7'):
 s=study7[n]
 if n=='qstress':s=s[s.index("allarms=decisions"):]
 exec(s,globals().copy())
exec(re.sub(r"^a.update\(raw=variant,run=.*$","a.update(raw=variant,run=allarms)",study6['holdout'],flags=re.M))
```

### panels8

```python
allarms=['U','E','B','O','TNP','R','D','S','EBOTNPRD',pick,'K','W']
import tempfile
for arm in allarms:assert len(variant(arm))<900000
code=study['postpanels']
code=code[:code.index('    group=[')]+'    group=allarms\n'+code[code.index('    assert all(len(variant'):]
code=code.replace("def run_panel(job):","def run_panel(job):\n    with tempfile.TemporaryDirectory(dir=work)as tmp:run_local(job,tmp)\ndef run_local(job,tmp):").replace("experiment('panels/'+job)","experiment(str(Path(tmp).relative_to(work)))")
exec(code.replace('ProcessPoolExecutor(6)','ProcessPoolExecutor(8)'))
```

### focus8

```python
allarms=['U','E','B','O','TNP','R','D','S','EBOTNPRD',pick,'K','W']
for arm in allarms:assert len(variant(arm))<900000
exec(study6['decision'].replace("last=['U','CE',pick]","last=allarms").replace('ProcessPoolExecutor(4)','ProcessPoolExecutor(3)'))
```

### panelsM8

```python
s=study6['panelmetrics']
s=re.sub('^for prefix in .*:$',"for prefix in ('',):",s,flags=re.M)
exec(s)
```

### focusM8

```python
v=study6['focusmetrics']
v=re.sub('^for path in .*:$',"for path in ('decision',):",v,flags=re.M)
v=v.replace("records('projections'if k=='edits'else k)if r['arm']=='BKRJ'","records('source/'+k)")
exec(v)
```

### controls8

```python
exec(study6['controls'].replace('ProcessPoolExecutor(4)','ProcessPoolExecutor(3)'))
```

### scans8

```python
exec(study6['decisionscans'].replace("arms=['CE',pick]","arms=[pick]"))
```

### recovery8

```python
main_variant=variant
@functools.lru_cache(None)
def variant(arm):
    if arm=='U':return current
    b=current
    at=b'     if stalled>=3 or self.cancelled or('
    assert b.count(at)==1
    criterion="self.block_reason in ('checkout denied','order not verified')" if arm=='wide'else "self.block_reason=='checkout denied'"
    if arm in ('scoped','twice'):
        criterion="(self.block_reason=='checkout denied'or self.block_reason=='order not verified'and len(self.items)==len(self.cart_lines)==1 and self.basket_price(next(iter(self.cart_lines)))is None)and not self.process and not self.msgs_free()and not self.edit_pending and self.cart_review is None"
    b=b.replace(at,("     if stalled>="+('2'if arm=='twice'else '1')+" and "+criterion+" and len(calls)==1 and calls[0]['function']['name']==self.buy_tool:break\n").encode()+at)
    assert len(b)<900000
    return b
paths=['U','wide','denial','scoped','twice']
out=out/'recovery';out.mkdir(exist_ok=True)
work=work/'recovery'
for k in ('front','budgets'):targeted(k,paths)
for k in ('journeys','limits'):
    x=get104(k)
    for arm in paths:
        g=[r for r in x if r['arm']==arm]
        print(k,arm,len(g),flush=True)
        assert len(g)==len(records('source/'+k))
        if arm=='U':
            assert g==[dict(r,arm='U')for r in records('source/'+k)]
        if k=='journeys':
            print(sum(len(json.loads(r['requests']))for r in g),Counter((r['case'],r['paid'])for r in g if r['wrong']=='1'),flush=True)
```

### dialog8

```python
a=bench('second-answer')
a.update(raw=variant)
exec(r"""
measure=[]
m=agent('U')
for policy in ('base','reopen','literal','combined'):
 for budget in (1,2):
  for two in (False,True):
   for name,other in [('rack','screen'),('vase','tray')]:
    for case,reply,proposal,want in [
        ('literal','Matte.', 'matte','matte'),
        ('same','A matte finish would be fine.', 'matte','matte'),
        ('paraphrase','I want a surface that does not shine.', 'matte','matte'),
        ('wrong','The '+other+' needs a matte finish.', 'matte',''),
        ('correct_owner','The '+name+' needs a matte finish.', 'matte','matte'),
        ('negated','I do not want matte.', 'matte',''),
        ('fake','Could you rephrase that?', 'matte',''),
        ('empty','I did not follow that.',None,''),
        ('correction','Forget matte. Please choose glossy.', 'matte','glossy'),
        ('free','Any finish will do.',None,''),
        ('do_not_ask','I cannot say. No more questions.',None,''),
        ('unsure','It might be matte. I do not know.', 'matte','')]:
        h=shopper('U','Buy one '+name+(' and one '+other if two else '')+'.',name)
        if two:h.items.append(m.Item(other,'',1,[]))
        h.plan_order=list(range(1,len(h.items)+1));h.lane_used={n:set()for n in h.plan_order};h.ask_mode='lists'
        h.msg_used=1;h.msg_limit=budget
        def submit(text,value,question):
            info={'needs':[dict(item=1,need='finish: '+value)]}if value else {}
            if text=='Any finish will do.':info={'free':[dict(item=1,property='finish')]}
            h.hear=lambda *a,**kw:copy.deepcopy(info)
            h.hr_replies=[text]
            h.finish_ask(1,['finish'],False,[(1,question,text)],[])
        question=h.ask_text(1,['finish'])
        vote=proposal
        if policy in ('literal','combined')and vote:
            if not re.search(r'\b'+re.escape(vote)+r'\b',reply,re.I):vote=None
            if re.search(r'\b(?:not|forget|might|unknown|unsure)\b',reply,re.I):vote=None
            claim=re.search(r'^(?:the )?([\w-]+) (?:needs|requires|should)\b',reply,re.I)
            if claim and claim[1].casefold()!=name:vote=None
        submit(reply,vote,question)
        def finish_value():
            return next((v.split(':',1)[1].strip()for n,v in h.needs_now()if n==1 and v.startswith('finish:')),'')
        before=finish_value()
        prior=encode103([h.needs_now(),sorted(h.lane_used[1]),h.field_tries.get((1,'finish'),0),h.told_about(1,'finish')])
        if policy in ('reopen','combined')and h.msg_used<h.msg_limit and h.left()>2 and not h.told_about(1,'finish')and not re.search(r'\bno more questions\b',reply,re.I):
            h.lane_used[1].discard('finish')
        nextq=h.next_ask({1:['finish','width']},h.lane_found,h.lane_spent,h.lane_used)
        again=h.msg_used<h.msg_limit and nextq[0]==1 and 'finish'in nextq[1]and h.left()>2
        if again:
            h.msg_used+=1
            submit('Glossy.','glossy','For the '+name+', what surface finish should I use?')
        measure.append(dict(policy=policy,budget=budget,two=two,name=name,case=case,question=question,answer=reply,model=proposal,want=want,initial=before,prior=prior,retry=again,final=finish_value(),spent=h.msg_used,eligible=encode103(nextq),wrong=bool(before and before!=want),lost=bool(want and before!=want)))
""",a)
x=a['measure']
write_table('second-answer',x)
assert all(r['spent']<=r['budget']for r in x)
for v in ('base','reopen','literal','combined'):
 g=[r for r in x if r['policy']==v]
 print(v,len(g),sum(r['wrong']for r in g),sum(r['lost']for r in g),Counter(r['case']for r in g if r['retry']),flush=True)
```

### metrics8

```python
tables=[]
changed=[]
for t in ('operators','adjacent','separate','contrast','reserve','changes','edge','newops','identifiers','holdout'):
    x=get104(t)
    rr=sorted({r['arm']for r in x})
    def key(r):
        if t=='edge'and r['group']=='request':return 'ordered-'+r['axis']
        return r.get('group','all')
    for group in sorted({key(r)for r in x}):
        a=[r for r in x if r['arm']=='U'and key(r)==group]
        assert a
        for arm in rr:
            b=[r for r in x if r['arm']==arm and key(r)==group]
            assert len(a)==len(b)
            stats=Counter()
            for i,(l,r)in enumerate(zip(a,b)):
                for col in ('item','case','event','axis','subject','request','source','expected','want'):
                    if col in l:assert l[col]==r[col],(t,col,arm,i)
                def grade(m):
                    v=m.get('want',m.get('expected',''))
                    return {'True':1,'False':0,'1':1,'0':0,'':None}[v]
                def wire(m):return m['sent']in('True','1')
                label=grade(l)
                z=wire(r)
                stats['unknown']+=label is None
                stats['unknown_sent']+=label is None and z
                stats['valid']+=label==1 and z
                stats['invalid']+=label==0 and z
                stats['missed']+=label==1 and not z
                stats['fixed']+=label==0 and wire(l)and not z
                stats['lost']+=label==1 and wire(l)and not z
                stats['new_bad']+=label==0 and not wire(l)and z
                stats['unknown_new']+=label is None and not wire(l)and z
                stats['changed']+=l['wire']!=r['wire']
                stats['crash']+=bool(r.get('error'))
                if 'verbatim'in r:assert r['verbatim']=='True'
                if l['wire']!=r['wire']or l.get('why')!=r.get('why'):
                    changed.append(dict(suite=t,group=group,arm=arm,index=i,case=r.get('case',r.get('event','')),want=label,prior=l['wire'],new=r['wire'],before=l.get('why'),after=r.get('why')))
            tables.append(dict(suite=t,group=group,arm=arm,n=len(a),**{k:stats[k]for k in 'unknown unknown_sent valid invalid missed fixed lost new_bad unknown_new changed crash'.split()}))
            if arm in ('U',pick):print(*tables[-1].values(),flush=True)
write_table('actions',tables);write_table('interventions',changed)
traces=[];diff=[]
for k in ('integrated','decision/journeys','recovery/journeys','recovery/limits'):
    x=get104(k)
    a=[r for r in x if r['arm']=='U']
    for arm in dict.fromkeys(r['arm']for r in x):
        b=[r for r in x if r['arm']==arm]
        assert len(a)==len(b)
        for i,(before,after) in enumerate(zip(a,b)):
            assert all(before[field]==after[field]for field in ('case','steps','query','style','product'))
            if any(before[q]!=after[q]for q in ('requests','intended','sent')):
                old=json.loads(before['requests']);new=json.loads(after['requests'])
                at=next((i for i,(u,v)in enumerate(zip(old,new))if u!=v),min(len(old),len(new)))
                diff.append(dict(suite=k,arm=arm,case=before['case'],world=before['style'],index=i,common=at,old_calls=len(old),calls=len(new),prior=before['sent'],wire=after['sent'],old_intent=before['intended'],new_intent=after['intended']))
        for col,goal in [('paid','expected'),('edited','edit_expected')]if k!='recovery/limits'else [('buys',None)]:
            def ok(m):return m[col]=='1'
            def expected(m):return m[goal] if goal else ('1'if m['case'] in ('clean','valid_nested')else '0')
            details=dict(suite=k,arm=arm,action=col,n=len(b),graded=sum(bool(expected(r))for r in b),good=sum(ok(r)and expected(r)=='1'for r in b),invalid=sum(ok(r)and expected(r)=='0'for r in b),missed=sum(not ok(r)and expected(r)=='1'for r in b),sent=sum(ok(r)for r in b),calls=sum(len(json.loads(r['requests']))for r in b),closed=sum(r['closed']=='True'for r in b),errors=sum(r['errs']!='[]'for r in b),lost=sum(ok(l)and not ok(r)and expected(l)=='1'for l,r in zip(a,b)),new_wrong=sum(not ok(l)and ok(r)and expected(l)=='0'for l,r in zip(a,b)),unknown_new=sum(not ok(l)and ok(r)and not expected(l)for l,r in zip(a,b)))
            traces.append(details)
            if arm in ('U',pick)or k.startswith('recovery/'):print(*details.values(),flush=True)
write_table('paths',traces);write_table('first-changes',diff)
```

### journey8

```python
ledger={r['owner']:r for r in records('flow')}
seen={r['function']:r['seen']for r in get104('coverage')}
dyn=get104('integrated-order')
boundary={'observed':'rows','authority':'approved_scope','version':'version'}
scope_use=defaultdict(set)
for e in records('access'):scope_use[e['field']].add(e['owner'])
fields=defaultdict(list)
used=set()
traces=[]
for (arm,case,style),it in itertools.groupby(dyn,key=lambda r:(r['trial_arm'],r['case'],r['style'])):
    prior={};last=-1
    for r in it:
        now=json.loads(r['state'])
        assert int(r['at'])>=last
        last=int(r['at'])
        for key in sorted(prior.keys()|now.keys()):
            old=prior.get(key,'<absent>')
            new=now.get(key,'<absent>')
            if new==old:continue
            rec=dict(arm=arm,case=case,world=style,ordinal=last,owner=r['function'],caller=r['parent'],event=r['event'],line=r['line'],field=key,old=text(old),new=text(new),kind=type(new).__name__)
            if r['function'] in ledger:used.add(r['function'])
            traces.append(rec)
        prior=now
    fields[arm,case,style]=[v for v in traces if v['arm']==arm and v['case']==case and v['world']==style]
write_table('timeline',traces)
starts=[]
for (arm,case,style),after in fields.items():
    if arm=='U':continue
    before=fields['U',case,style]
    def norm(r):return {k:r[k]for k in ('owner','caller','event','field','old','new')}
    ix=next((i for i,(l,r)in enumerate(zip(before,after))if norm(l)!=norm(r)),min(len(before),len(after)))
    starts.append(dict(arm=arm,case=case,world=style,common=ix,old_count=len(before),new_count=len(after),prior=text(before[ix]if ix<len(before)else{}),actual=text(after[ix]if ix<len(after)else{}),changed=int(ix<max(len(before),len(after)))))
write_table('first-state',starts)
assert len(starts)==(len(flow_arms)-1)*40
evidence=[]
for key in sorted({r['field']for r in traces}):
    src=boundary.get(key,key)
    if key=='authority':src='order_outstanding|edit_pending|approved_scope|stale_order'
    consumers=sorted(set().union(*(scope_use['Heron.'+name]for name in src.split('|'))))
    recorded=[r for r in traces if r['field']==key and r['arm']=='U']
    evidence.append(dict(field=key,source=src,accessing='|'.join(consumers),profiled='|'.join(x for x in consumers if seen.get(x)=='1'),transitions=len(recorded),owners='|'.join(sorted({r['owner']for r in recorded})),types='|'.join(sorted({r['kind']for r in recorded})),example=recorded[0]['new']if recorded else ''))
write_table('timeline-fields',evidence)
print('states',len(dyn),len(traces),len(evidence),len(used))
for r in starts:
 if r['arm']==pick and r['changed']and r['world']=='one':
    print(r['case'],[(v.get('owner'),v.get('field'))for v in [json.loads(r['prior']),json.loads(r['actual'])]])
```

### summary8

```python
def core_cases(k):
 x=get104(k)
 for group in dict.fromkeys(r.get('group','all')for r in x):
    def which(arm):return [r for r in x if r.get('group','all')==group and r['arm']==arm]
    for arm in dict.fromkeys(r['arm']for r in x):
        a,b=which('U'),which(arm)
        if not b:continue
        assert len(a)==len(b)
        for i,(l,r)in enumerate(zip(a,b)):
            goal=l.get('want',l.get('expected',''))
            sent=r['sent']in('1','True');prior=l['sent']in('1','True')
            if not goal:category='unknown_sent'if sent else 'unknown_held'
            elif goal in ('1','True'):category='kept'if sent and prior else 'lost'if prior else 'gained'if sent else 'still_missed'
            else:category='blocked'if not sent and not prior else 'repaired'if not sent else 'introduced'if not prior else 'still_wrong'
            yield k,group,arm,r.get('case',r.get('event','')),r.get('axis','')if group!='quote'else '',category
counts=Counter(v for t in ('operators','adjacent','separate','contrast','reserve','changes','edge','newops','identifiers','holdout')for v in core_cases(t))
write_table('by-feature',[dict(suite=k,group=g,arm=a,event=e,axis=x,outcome=o,n=n) for (k,g,a,e,x,o),n in sorted(counts.items())])
p=[]
for table in ['integrated','decision/journeys','recovery/journeys','recovery/limits']:
 x=get104(table)
 for case in sorted({r['case']for r in x}):
    old=[r for r in x if r['case']==case and r['arm']=='U']
    for arm in dict.fromkeys(r['arm']for r in x):
        now=[r for r in x if r['case']==case and r['arm']==arm]
        assert len(old)==len(now)
        def calls(xs):return sum(len(json.loads(r['requests']))for r in xs)
        p.append(dict(suite=table,arm=arm,case=case,n=len(old),calls=calls(now),extra=calls(now)-calls(old),send_change=sum(r['sent']!=v['sent']for r,v in zip(old,now)),intent_change=sum(r['intended']!=v['intended']for r,v in zip(old,now)),request_change=sum(r['requests']!=v['requests']for r,v in zip(old,now)),errors=sum(r['errs']!='[]'for r in now)))
write_table('resources',p)
for r in p:
 if r['suite']in ('integrated','decision/journeys')and r['arm']!=pick:continue
 if r['extra']or r['intent_change']or r['request_change']or r['send_change']:print(*r.values())
```

### multi8

```python
a=bench('owner-and-quote')
a.update(raw=variant)
exec(r"""
result=[]
for tag in ('U','EBOTNPRDS'):
 m=agent(tag)
 for policy in ('existing','global','owner','reject'):
  if tag=='EBOTNPRDS'and policy!='existing':continue
  for x,y in [('strap','lamp'),('spacer [M]','rod 4.7'),('hook (B)','mat')]:
   for shape in ('original','reverse'):
    for case in ('match','left','right','both','swap','absent','no_price','zero','alternate','unknown','nested','partial','old','crossed','relabel','other','same','sparse'):
     for act in ('cart','pay'):
        query='Buy one '+x+' with finish: matte. Buy one separate '+y+' with finish: gloss.'
        specs=[dict(name=i,quantity=1,musts=[])for i in [x,y]]
        h=shopper(tag,query,x,extra=dict(items=specs))
        row=h.rows['pin-1'];row['finish']='matte'
        extra=dict(row,sku='pin-2',title=y,finish='gloss')
        h.rows['pin-2']=extra
        h.seen_order.append('pin-2')
        if case in ('left','both'):row['finish']='black'
        if case in ('right','both'):extra['finish']='black'
        if case=='swap':row['finish'],extra['finish']=extra['finish'],row['finish']
        if case=='absent':extra.pop('finish')
        if case=='no_price':extra.pop('price')
        if case=='zero':extra['price']=0
        if case=='alternate':extra['title']=' '+y.upper()+' '
        if case=='unknown':extra['title']='Replacement '+y
        if case=='nested':extra['specifications']={'finish':extra.pop('finish')}
        if case=='partial':extra['partial']=True
        if case=='old':extra['stale']=True
        if case=='crossed':extra['facts']={'finish':'matte'}
        if case=='relabel':extra['title']=x
        if case=='other':extra['title']='floor cloth'
        if case=='same':extra['title']=x;extra['finish']='matte'
        if case=='sparse':extra['specifications']={'finish':'gloss','component':'packaging'};extra.pop('finish')
        items=['pin-1','pin-2']
        if shape=='reverse':items.reverse()
        if act=='pay':h.cart_lines={k:1 for k in items};h.unclear=False;h.money='GBP';h.payable=38
        else:h.cart_lines={'pin-1':1};h.unclear=False
        prior=h.invalid_line
        def validate(i,n,edit):
            if prior(i,n,edit):return True
            if policy=='existing':return False
            if policy=='reject':return True
            r=h.rows.get(i,{})
            names=[k for k,t in h.numbered if t.name.casefold()==str(r.get('title','')).strip().casefold()]
            if len(names)!=1:return True
            if not edit and h.basket_price(i)is None:return True
            if any(r.get(k)for k in ('stale','partial','replayed')):return True
            for number,need in h.needs_now():
                if policy=='owner'and names[0]!=number:continue
                k,_,v=need.partition(':')
                vals={o.get(k)for o in [r,r.get('specifications'),r.get('facts')]if isinstance(o,dict)and k in o and not o.get('component')}
                if vals!={v.strip()}:return True
            return False
        h.invalid_line=validate
        want=None if case in ('unknown','zero')else case in ('match','alternate','nested')or act=='cart'and case in ('no_price','left')
        before=encode103([h.needs_now(),h.cart_lines,h.rows,getattr(h,'source_lines',False)])
        probes=encode103([validate(i,1,act=='cart')for i in items])
        wire=sale(h)if act=='pay'else sale(h,'set_line',dict(sku='pin-2',qty=1))
        result.append(dict(arm=tag,policy=policy,world=shape,case=case,axis=act,want=want,query=query,pre=before,checks=probes,**wire))
""",a)
x=a['result']
write_table('multi',x)
for key in dict.fromkeys((r['arm'],r['policy'],r['axis'])for r in x):
 s=[r for r in x if (r['arm'],r['policy'],r['axis'])==key]
 print(*key,len(s),sum(r['want']is True and r['sent']for r in s),Counter((r['case'],r['want'])for r in s if r['want']is not None and r['sent']!=r['want']),flush=True)
```

### multiB8

```python
a=bench('owner-and-quote')
a.update(raw=variant)
exec(r"""
result=[]
for tag in ('U',):
 m=agent(tag)
 for policy in ('existing','bindings','unique','together'):
  if tag=='EBOTNPRDS'and policy!='existing':continue
  for x,y in [('strap','lamp'),('spacer [M]','rod 4.7'),('hook (B)','mat')]:
   for shape in ('original','reverse'):
    for case in ('match','left','right','both','swap','absent','no_price','zero','alternate','unknown','nested','partial','old','crossed','relabel','other','same','sparse'):
     for act in ('cart','pay'):
        query='Buy one '+x+' with finish: matte. Buy one separate '+y+' with finish: gloss.'
        specs=[dict(name=i,quantity=1,musts=[])for i in [x,y]]
        h=shopper(tag,query,x,extra=dict(items=specs))
        row=h.rows['pin-1'];row['finish']='matte'
        extra=dict(row,sku='pin-2',title=y,finish='gloss')
        h.rows['pin-2']=extra
        h.seen_order.append('pin-2')
        if case in ('left','both'):row['finish']='black'
        if case in ('right','both'):extra['finish']='black'
        if case=='swap':row['finish'],extra['finish']=extra['finish'],row['finish']
        if case=='absent':extra.pop('finish')
        if case=='no_price':extra.pop('price')
        if case=='zero':extra['price']=0
        if case=='alternate':extra['title']=' '+y.upper()+' '
        if case=='unknown':extra['title']='Replacement '+y
        if case=='nested':extra['specifications']={'finish':extra.pop('finish')}
        if case=='partial':extra['partial']=True
        if case=='old':extra['stale']=True
        if case=='crossed':extra['facts']={'finish':'matte'}
        if case=='relabel':extra['title']=x
        if case=='other':extra['title']='floor cloth'
        if case=='same':extra['title']=x;extra['finish']='matte'
        if case=='sparse':extra['specifications']={'finish':'gloss','component':'packaging'};extra.pop('finish')
        items=['pin-1','pin-2']
        if shape=='reverse':items.reverse()
        if act=='pay':h.cart_lines={k:1 for k in items};h.unclear=False;h.money='GBP';h.payable=38
        else:h.cart_lines={'pin-1':1};h.unclear=False
        prior=h.invalid_line
        def validate(i,n,edit):
            if prior(i,n,edit):return True
            if policy in ('existing','bindings'):return False
            if policy=='reject':return True
            r=h.rows.get(i,{})
            names=[k for k,t in h.numbered if t.name.casefold()==str(r.get('title','')).strip().casefold()]
            if len(names)!=1:return True
            if any(j!=i and str(h.rows[j].get('title','')).strip().casefold()==str(r.get('title','')).strip().casefold() for j in h.cart_lines):return True
            if not edit and h.basket_price(i)is None:return True
            if any(r.get(k)for k in ('stale','partial','replayed')):return True
            for number,need in h.needs_now():
                if names[0]!=number:continue
                k,_,v=need.partition(':')
                vals={o.get(k)for o in [r,r.get('specifications'),r.get('facts')]if isinstance(o,dict)and k in o and not o.get('component')}
                if vals!={v.strip()}:return True
            return False
        h.invalid_line=validate
        if policy in ('bindings','together'):
            def bytitle(i):
                direct=[j for j,t in h.numbered if t.name.casefold()==str(h.rows.get(i,{}).get('title','')).strip().casefold()]
                return direct if len(direct)==1 else []
            h.basket_owners=bytitle
        want=None if case in ('unknown','zero')else case in ('match','alternate','nested')or act=='cart'and case in ('no_price','left')
        before=encode103([h.needs_now(),h.cart_lines,h.rows,getattr(h,'source_lines',False)])
        probes=encode103([validate(i,1,act=='cart')for i in items])
        import sys
        steps=[]
        def rec(f,e,v):
            if e=='return'and f.f_code.co_name in ('basket_ok','basket_owners','line_owners','bytitle','invalid_line','validate','place','fits','same_variant','buyable','gate_due','choice_ready','stopped','act','basket_effect','blocked'):
                steps.append((f.f_code.co_qualname,f.f_lineno,repr(v)[:70]))
            return rec
        sys.settrace(rec)
        wire=sale(h)if act=='pay'else sale(h,'set_line',dict(sku='pin-2',qty=1))
        sys.settrace(None)
        result.append(dict(arm=tag,policy=policy,trace=encode103(steps),world=shape,case=case,axis=act,want=want,query=query,pre=before,checks=probes,**wire))
""",a)
x=a['result']
write_table('multi-repair',x)
for key in dict.fromkeys((r['arm'],r['policy'],r['axis'])for r in x):
 s=[r for r in x if (r['arm'],r['policy'],r['axis'])==key]
 print(*key,len(s),sum(r['want']is True and r['sent']for r in s),Counter((r['case'],r['want'])for r in s if r['want']is not None and r['sent']!=r['want']),flush=True)
```

### multiC8

```python
a=bench('trim-and-bind')
old=b"str(self.rows.get(i,{}).get('title','')).casefold()==t.name.casefold()"
assert current.count(old)==1
trim=current.replace(old,old.replace(b').casefold()',b').strip().casefold()',1))
a.update(raw=lambda tag:trim)
exec(r"""
result=[]
for tag in ('U',):
 m=agent(tag)
 for policy in ('existing','bindings','unique','together','proved'):
  if tag=='EBOTNPRDS'and policy!='existing':continue
  for x,y in [('strap','lamp'),('spacer [M]','rod 4.7'),('hook (B)','mat')]:
   for shape in ('original','reverse'):
    for case in ('match','left','right','both','swap','absent','no_price','zero','alternate','unknown','nested','partial','old','crossed','relabel','other','same','sparse'):
     for act in ('cart','pay'):
        query='Buy one '+x+' with finish: matte. Buy one separate '+y+' with finish: gloss.'
        specs=[dict(name=i,quantity=1,musts=[])for i in [x,y]]
        h=shopper(tag,query,x,extra=dict(items=specs))
        row=h.rows['pin-1'];row['finish']='matte'
        extra=dict(row,sku='pin-2',title=y,finish='gloss')
        h.rows['pin-2']=extra
        h.seen_order.append('pin-2')
        if case in ('left','both'):row['finish']='black'
        if case in ('right','both'):extra['finish']='black'
        if case=='swap':row['finish'],extra['finish']=extra['finish'],row['finish']
        if case=='absent':extra.pop('finish')
        if case=='no_price':extra.pop('price')
        if case=='zero':extra['price']=0
        if case=='alternate':extra['title']=' '+y.upper()+' '
        if case=='unknown':extra['title']='Replacement '+y
        if case=='nested':extra['specifications']={'finish':extra.pop('finish')}
        if case=='partial':extra['partial']=True
        if case=='old':extra['stale']=True
        if case=='crossed':extra['facts']={'finish':'matte'}
        if case=='relabel':extra['title']=x
        if case=='other':extra['title']='floor cloth'
        if case=='same':extra['title']=x;extra['finish']='matte'
        if case=='sparse':extra['specifications']={'finish':'gloss','component':'packaging'};extra.pop('finish')
        items=['pin-1','pin-2']
        if shape=='reverse':items.reverse()
        if act=='pay':h.cart_lines={k:1 for k in items};h.unclear=False;h.money='GBP';h.payable=38
        else:h.cart_lines={'pin-1':1};h.unclear=False
        prior=h.invalid_line
        def validate(i,n,edit):
            if prior(i,n,edit):return True
            if policy in ('existing','bindings'):return False
            if policy=='reject':return True
            r=h.rows.get(i,{})
            names=[k for k,t in h.numbered if t.name.casefold()==str(r.get('title','')).strip().casefold()]
            if len(names)!=1:return True
            if any(j!=i and str(h.rows[j].get('title','')).strip().casefold()==str(r.get('title','')).strip().casefold() for j in h.cart_lines):return True
            if not edit and h.basket_price(i)is None:return True
            if policy=='proved' and not edit and (h.basket_price(i) is None or h.basket_price(i)<=0):return True
            if any(r.get(k)for k in ('stale','partial','replayed')):return True
            for number,need in h.needs_now():
                if names[0]!=number:continue
                k,_,v=need.partition(':')
                vals={o.get(k)for o in [r,r.get('specifications'),r.get('facts')]if isinstance(o,dict)and k in o and not o.get('component')}
                if vals!={v.strip()}:return True
            return False
        h.invalid_line=validate
        if policy in ('bindings','together','proved'):
            def bytitle(i):
                direct=[j for j,t in h.numbered if t.name.casefold()==str(h.rows.get(i,{}).get('title','')).strip().casefold()]
                return direct if len(direct)==1 else []
            h.basket_owners=bytitle
        want=None if case in ('unknown','zero')else case in ('match','alternate','nested')or act=='cart'and case in ('no_price','left')
        before=encode103([h.needs_now(),h.cart_lines,h.rows,getattr(h,'source_lines',False)])
        probes=encode103([validate(i,1,act=='cart')for i in items])
        import sys
        steps=[]
        def rec(f,e,v):
            if e=='return'and f.f_code.co_name in ('basket_ok','basket_owners','line_owners','bytitle','invalid_line','validate','place','fits','same_variant','buyable','gate_due','choice_ready','stopped','act','basket_effect','blocked'):
                steps.append((f.f_code.co_qualname,f.f_lineno,repr(v)[:70]))
            return rec
        sys.settrace(rec)
        wire=sale(h)if act=='pay'else sale(h,'set_line',dict(sku='pin-2',qty=1))
        sys.settrace(None)
        result.append(dict(arm=tag,policy=policy,trace=encode103(steps),world=shape,case=case,axis=act,want=want,query=query,pre=before,checks=probes,**wire))
""",a)
x=a['result']
write_table('multi-trim',x)
for key in dict.fromkeys((r['arm'],r['policy'],r['axis'])for r in x):
 s=[r for r in x if (r['arm'],r['policy'],r['axis'])==key]
 print(*key,len(s),sum(r['want']is True and r['sent']for r in s),Counter((r['case'],r['want'])for r in s if r['want']is not None and r['sent']!=r['want']),flush=True)
```

### multiD8

```python
a=bench('limits-on-identity')
old=b"str(self.rows.get(i,{}).get('title','')).casefold()==t.name.casefold()"
assert current.count(old)==1
trim=current.replace(old,old.replace(b').casefold()',b').strip().casefold()',1))
a.update(raw=lambda tag:current if tag=='U' else trim)
exec(r"""
result=[]
for tag in ('U','trial'):
 m=agent(tag)
 for policy in (['existing'] if tag=='U'else ['proved','guarded']):
  for x,y in [('strap','lamp'),('spacer [M]','rod 4.7'),('hook (B)','mat')]:
   for shape in ('original','reverse'):
    for case in ('match','alternate','nested','seller','currency','attribute','specs','conflict','replayed','scope','otherSKU','wrong_variant','nonproduct','denied','unit_change','alias','zero','unknown','partial','old'):
     for act in ('cart','pay'):
        query='Buy one '+x+' with finish: matte. Buy one separate '+y+' with finish: gloss.'
        specs=[dict(name=i,quantity=1,musts=[])for i in [x,y]]
        h=shopper(tag,query,x,extra=dict(items=specs))
        row=h.rows['pin-1'];row['finish']='matte'
        extra=dict(row,sku='pin-2',title=y,finish='gloss')
        h.rows['pin-2']=extra
        h.seen_order.append('pin-2')
        if case in ('left','both'):row['finish']='black'
        if case in ('right','both'):extra['finish']='black'
        if case=='swap':row['finish'],extra['finish']=extra['finish'],row['finish']
        if case=='absent':extra.pop('finish')
        if case=='no_price':extra.pop('price')
        if case=='zero':extra['price']=0
        if case=='alternate':extra['title']=' '+y.upper()+' '
        if case=='unknown':extra['title']='Replacement '+y
        if case=='nested':extra['specifications']={'finish':extra.pop('finish')}
        if case=='partial':extra['partial']=True
        if case=='old':extra['stale']=True
        if case=='crossed':extra['facts']={'finish':'matte'}
        if case=='relabel':extra['title']=x
        if case=='other':extra['title']='floor cloth'
        if case=='same':extra['title']=x;extra['finish']='matte'
        if case=='sparse':extra['specifications']={'finish':'gloss','component':'packaging'};extra.pop('finish')
        if case in ('seller','currency','replayed','otherSKU','scope','wrong_variant'):
            part={'seller':dict(seller_id='different'),'currency':dict(currency='JPY'),'replayed':dict(replayed=True),'otherSKU':dict(sku='pin-1'),'scope':dict(scope='shipping'),'wrong_variant':dict(variant='B')}[case]
            extra.update(variant='A',specifications=dict(finish=extra.pop('finish'),**part))
        if case=='attribute':extra['attributes']={'finish':extra.pop('finish')}
        if case=='specs':extra['specs']={'finish':extra.pop('finish')}
        if case=='conflict':extra['attributes']={'finish':'matte'}
        if case=='nonproduct':extra.update(packaging_only=True)
        if case=='denied':extra.update(cart_allowed=False,checkout_allowed=False)
        if case=='unit_change':extra.update(currency='USD')
        if case=='alias':extra['finishes']=extra.pop('finish')
        items=['pin-1','pin-2']
        if shape=='reverse':items.reverse()
        if act=='pay':h.cart_lines={k:1 for k in items};h.unclear=False;h.money='GBP';h.payable=38
        else:h.cart_lines={'pin-1':1};h.unclear=False
        prior=h.invalid_line
        def validate(i,n,edit):
            if prior(i,n,edit):return True
            if policy in ('existing','bindings'):return False
            if policy=='reject':return True
            r=h.rows.get(i,{})
            names=[k for k,t in h.numbered if t.name.casefold()==str(r.get('title','')).strip().casefold()]
            if len(names)!=1:return True
            if any(j!=i and str(h.rows[j].get('title','')).strip().casefold()==str(r.get('title','')).strip().casefold() for j in h.cart_lines):return True
            if not edit and h.basket_price(i)is None:return True
            if policy in ('proved','guarded') and not edit and (h.basket_price(i) is None or h.basket_price(i)<=0):return True
            if any(r.get(k)for k in ('stale','partial','replayed')):return True
            for number,need in h.needs_now():
                if names[0]!=number:continue
                k,_,v=need.partition(':')
                vals={o.get(k)for o in [r,r.get('specifications'),r.get('facts')]if isinstance(o,dict)and k in o and not o.get('component')}
                if policy=='guarded':
                    vals=set()
                    if any(r.get(t)for t in ('packaging_only','scope','component')):return True
                    for part in (r,r.get('specifications'),r.get('facts'),r.get('attributes'),r.get('specs')):
                        if type(part)is not dict or k not in part:continue
                        if part is not r and (part.keys()&{'stale','partial','scope','replayed','component'} or any(t in part and part[t]!=r.get(t) for t in ('seller_id','currency','sku','variant'))):return True
                        vals.add(part[k])
                if vals!={v.strip()}:return True
            return False
        h.invalid_line=validate
        if policy in ('bindings','together','proved','guarded'):
            def bytitle(i):
                direct=[j for j,t in h.numbered if t.name.casefold()==str(h.rows.get(i,{}).get('title','')).strip().casefold()]
                return direct if len(direct)==1 else []
            h.basket_owners=bytitle
        want=None if case in ('zero','unknown','unit_change','alias')else case in ('match','alternate','nested','attribute','specs')
        before=encode103([h.needs_now(),h.cart_lines,h.rows,getattr(h,'source_lines',False)])
        probes=encode103([validate(i,1,act=='cart')for i in items])
        import sys
        steps=[]
        def rec(f,e,v):
            if e=='return'and f.f_code.co_name in ('basket_ok','basket_owners','line_owners','bytitle','invalid_line','validate','place','fits','same_variant','buyable','gate_due','choice_ready','stopped','act','basket_effect','blocked'):
                steps.append((f.f_code.co_qualname,f.f_lineno,repr(v)[:70]))
            return rec
        sys.settrace(rec)
        wire=sale(h)if act=='pay'else sale(h,'set_line',dict(sku='pin-2',qty=1))
        sys.settrace(None)
        result.append(dict(arm=tag,policy=policy,trace=encode103(steps),world=shape,case=case,axis=act,want=want,query=query,pre=before,checks=probes,**wire))
""",a)
x=a['result']
write_table('multi-scope',x)
for key in dict.fromkeys((r['arm'],r['policy'],r['axis'])for r in x):
 s=[r for r in x if (r['arm'],r['policy'],r['axis'])==key]
 print(*key,len(s),sum(r['want']is True and r['sent']for r in s),Counter((r['case'],r['want'])for r in s if r['want']is not None and r['sent']!=r['want']),flush=True)
```

### recoverB8

```python
main_variant=variant
@functools.lru_cache(None)
def variant(arm):
    if arm=='U':return current
    b=current
    at=b'     if stalled>=3 or self.cancelled or('
    assert b.count(at)==1
    criterion="self.block_reason in ('checkout denied','order not verified')" if arm=='wide'else "self.block_reason=='checkout denied'"
    if arm in ('scoped','twice'):
        criterion="(self.block_reason=='checkout denied'or self.block_reason=='order not verified'and len(self.items)==len(self.cart_lines)==1 and self.basket_price(next(iter(self.cart_lines)))is None)and not self.process and not self.msgs_free()and not self.edit_pending and self.cart_review is None"
    b=b.replace(at,("     if stalled>="+('2'if arm=='twice'else '1')+" and "+criterion+" and len(calls)==1 and calls[0]['function']['name']==self.buy_tool:break\n").encode()+at)
    assert len(b)<900000
    return b
paths=['U','wide','denial','scoped','twice']
arms=paths
s=study['front']
s=s[:s.index('            tests=[')]+"""
            tests=[('clean',1,1),('conflict',0,1),('refresh',1,1,'',product,{'orderable':True,'checkout_allowed':False},[],[]),('repeat_read',0,1,'',product,{'orderable':True,'checkout_allowed':False},[],[]),('late_read',1,1,'',product,{'orderable':True,'checkout_allowed':False},[],[]),('recover_price',1,1,'',product,{},['price'],[]),('pending_price',0,1,'',product,{},['price'],[])]
"""+s[s.index('            for z in tests:'):]
inject="""
    code=code.replace("if style=='lookup':","if style in ('one','lookup'):",1).replace("obj.pop('opening');roles","(obj.pop('opening') if style=='lookup' else None);roles")
    code=code.replace("if name=='find_parts':result={'results':[row]}",'''if name=='find_parts':
            current=row.copy()
            if cart and case in ('refresh','late_read'):current.update(checkout_allowed=True)
            if cart and case=='recover_price':current.update(price=19)
            result={'results':[current]}''')
    code=code.replace("elif stage.count('place_order')>=2:op,x='exit_shop',{}",'''elif case in ('refresh','repeat_read','late_read','recover_price','pending_price') and stage.count('place_order')==(2 if case=='late_read'else 1) and stage[-1]=='place_order':op,x='find_parts',dict(query=product)
        elif stage.count('place_order')>=3:op,x='exit_shop',{}''')
    assert 'current=row.copy()'in code and 'late_read'in code and "style in ('one','lookup')" in code
"""
s=s.replace("    exec(code,a)",inject+"    exec(code,a)").replace("write_table('journeys'","write_table('recoverable'").replace("write_table('transitions'","write_table('recoverable-order'")
exec(s)
for arm in arms:
    g=[r for r in get104('recoverable')if r['arm']==arm]
    print(arm,Counter(r['case']for r in g if r['paid']=='1'),sum(len(json.loads(r['requests']))for r in g))
```

### recoverC8

```python
arms=['U',pick,'fresh','unconditional']
vprior=variant
def variant(t):
    if t in ('U',pick):return vprior(t)
    a=b"  def hr_turn_cache(self,turn):"
    assert current.count(a)==1
    skip="self.cart_lines and turn.name==self.roles.get('search')" if t=='fresh'else "turn.name==self.roles.get('search')"
    return current.replace(a,a+("\n    if "+skip+":return").encode())
s=study['front']
s=s[:s.index('            tests=[')]+"""
            tests=[('clean',1,1),('conflict',0,1),('refresh',1,1,'',product,{'orderable':True,'checkout_allowed':False},[],[]),('repeat_read',0,1,'',product,{'orderable':True,'checkout_allowed':False},[],[]),('late_read',1,1,'',product,{'orderable':True,'checkout_allowed':False},[],[]),('recover_price',1,1,'',product,{},['price'],[]),('pending_price',0,1,'',product,{},['price'],[])]
"""+s[s.index('            for z in tests:'):]
inject="""
    code=code.replace("if style=='lookup':","if style in ('one','lookup'):",1).replace("obj.pop('opening');roles","(obj.pop('opening') if style=='lookup' else None);roles")
    code=code.replace("if name=='find_parts':result={'results':[row]}",'''if name=='find_parts':
            current=row.copy()
            if cart and case in ('refresh','late_read'):current.update(checkout_allowed=True)
            if cart and case=='recover_price':current.update(price=19)
            result={'results':[current]}''')
    code=code.replace("elif stage.count('place_order')>=2:op,x='exit_shop',{}",'''elif case in ('refresh','repeat_read','late_read','recover_price','pending_price') and stage.count('place_order')==(2 if case=='late_read'else 1) and stage[-1]=='place_order':op,x='find_parts',dict(query=product)
        elif stage.count('place_order')>=3:op,x='exit_shop',{}''')
    code=code.replace("h=f.f_locals.get('self')",'''if event=='return' and c.endswith(('.hr_turn_cache','.hr_turn_hold','.hr_turn_reads','.hr_turn_entry','.hr_turn_targets','.carry_out')):
                t=f.f_locals.get('turn')
                tracked.append(dict(case=case,world=style,product=product,owner=c,line=f.f_lineno,name=getattr(t,'name',f.f_locals.get('name')),result=str(arg)[:220]))
            h=f.f_locals.get('self')''')
    assert 'current=row.copy()'in code and 'late_read'in code and "style in ('one','lookup')" in code
"""
s=s.replace("    exec(code,a)",inject+"    exec(code,a)").replace("write_table('journeys'","write_table('recoverable'").replace("write_table('transitions'","write_table('recoverable-order'")
s=s.replace("    for arm in arms:", "    traced=[]\n    for arm in arms:\n        a['tracked']=[]").replace("        rr=[r for r in paths","        traced.extend(dict(arm=arm,**e)for e in a['tracked'])\n        rr=[r for r in paths").replace("    write_table('recoverable',","    write_table('cause-traces',traced)\n    write_table('recoverable',")
s=s.replace("'recoverable-order'","'refresh-order'").replace("'recoverable'","'refresh'")
exec(s)
for arm in arms:
    g=[r for r in get104('refresh')if r['arm']==arm]
    print(arm,Counter(r['case']for r in g if r['paid']=='1'),sum(len(json.loads(r['requests']))for r in g))
```

### recoverD8

```python
arms=['U','once','broad']
vprior=variant
def variant(t):
    if t in ('U',pick):return vprior(t)
    a=b"  def hr_turn_cache(self,turn):"
    assert current.count(a)==1
    if t=='broad':return current.replace(a,a+b"\n    if turn.name==self.roles.get('search'):return")
    mark=b"    cached=self.read_cache.get(turn.mark)"
    assert current.count(mark)==1
    return current.replace(mark,mark+b"""
    if (cached and cached[0]==self.version and name==roles.get('search') and self.cart_lines and not self.unclear
    and self.block_reason in ('checkout denied','order not verified') and self.left()>self.tail()+1 and not self.edit_pending
    and not self.order_outstanding and not getattr(self,'retried_read',False)):
     self.retried_read=True
     return""")
s=study['front']
s=s[:s.index('            tests=[')]+"""
            tests=[('clean',1,1),('conflict',0,1),('refresh',1,1,'',product,{'orderable':True,'checkout_allowed':False},[],[]),('repeat_read',0,1,'',product,{'orderable':True,'checkout_allowed':False},[],[]),('late_read',1,1,'',product,{'orderable':True,'checkout_allowed':False},[],[]),('recover_price',1,1,'',product,{},['price'],[]),('pending_price',0,1,'',product,{},['price'],[]),('churn',0,1,'',product,{'orderable':True,'checkout_allowed':False},[],[]),('churn_price',0,1,'',product,{},['price'],[])]
"""+s[s.index('            for z in tests:'):]
inject="""
    code=code.replace("if style=='lookup':","if style in ('one','lookup'):",1).replace("obj.pop('opening');roles","(obj.pop('opening') if style=='lookup' else None);roles")
    code=code.replace("if name=='find_parts':result={'results':[row]}",'''if name=='find_parts':
            current=row.copy()
            if cart and case in ('refresh','late_read'):current.update(checkout_allowed=True)
            if cart and case=='recover_price':current.update(price=19)
            result={'results':[current]}''')
    code=code.replace("elif stage.count('place_order')>=2:op,x='exit_shop',{}",'''elif case in ('churn','churn_price') and stage.count('place_order') in (1,2) and stage[-1]=='place_order':op,x='find_parts',dict(query=product)
        elif case in ('refresh','repeat_read','late_read','recover_price','pending_price') and stage.count('place_order')==(2 if case=='late_read'else 1) and stage[-1]=='place_order':op,x='find_parts',dict(query=product)
        elif stage.count('place_order')>=3:op,x='exit_shop',{}''')
    code=code.replace("h=f.f_locals.get('self')",'''if event=='return' and c.endswith(('.hr_turn_cache','.hr_turn_hold','.hr_turn_reads','.hr_turn_entry','.hr_turn_targets','.carry_out')):
                t=f.f_locals.get('turn')
                tracked.append(dict(case=case,world=style,product=product,owner=c,line=f.f_lineno,name=getattr(t,'name',f.f_locals.get('name')),result=str(arg)[:220]))
            h=f.f_locals.get('self')''')
    assert 'current=row.copy()'in code and 'late_read'in code and "style in ('one','lookup')" in code
"""
s=s.replace("    exec(code,a)",inject+"    exec(code,a)").replace("write_table('journeys'","write_table('recoverable'").replace("write_table('transitions'","write_table('recoverable-order'")
s=s.replace("    for arm in arms:", "    traced=[]\n    for arm in arms:\n        a['tracked']=[]").replace("        rr=[r for r in paths","        traced.extend(dict(arm=arm,**e)for e in a['tracked'])\n        rr=[r for r in paths").replace("    write_table('recoverable',","    write_table('cause-traces',traced)\n    write_table('recoverable',")
s=s.replace("'recoverable-order'","'once-order'").replace("'recoverable'","'once'").replace("'cause-traces'","'once-traces'")
exec(s)
for arm in arms:
    g=[r for r in get104('once')if r['arm']==arm]
    print(arm,Counter(r['case']for r in g if r['paid']=='1'),sum(len(json.loads(r['requests']))for r in g))
```

### paired8

```python
base={(r['panel'],r['key']):r for r in records('ledger')}
assert len(base)==3512
samples=[r for job in jobs for r in get104('panel-'+job)]
audit=[]
for arm in dict.fromkeys(r['arm']for r in samples):
    group=[r for r in samples if r['arm']==arm]
    assert len(group)==len(base)
    assert {(r['panel'],r['key'])for r in group}==set(base)
    for r in group:
        ref=base[r['panel'],r['key']]
        if arm in ('U',pick):
            for col in ('after','path','closed','calls','edits','contacts'):
                assert ref['messages'if col=='contacts'else col]==r[col],(r['panel'],r['key'],col)
    for part in ('main','reserve','all'):
        visits=[r for r in group if part=='all'or base[r['panel'],r['key']]['group']==part]
        stats=Counter()
        for r in visits:
            ref=base[r['panel'],r['key']]
            stats[r['after']]+=1
            for col in ('calls','edits','contacts','changed','errors','closed'):stats[col]+=int(r[col])
            stats['lost']+=ref['after']=='supported'and r['after']!='supported'
            stats['flips']+=ref['after']!=r['after']
            stats['rerouted']+=ref['path']!=r['path']
            stats['cost_diff']+=ref['calls']!=r['calls']
        audit.append(dict(arm=arm,group=part,n=len(visits),**{field:stats[field]for field in 'supported unsupported unknown held calls edits contacts closed errors changed lost flips rerouted cost_diff'.split()}))
write_table('paired',audit)
q=next(out.glob('differences.json*'))
changes=json.loads(lzma.decompress(q.read_bytes())if q.suffix=='.xz'else q.read_bytes())
explained=[]
for delta in changes:
    if delta['arm']!=pick:continue
    for field in delta['fields']:
        old=delta['old'][field];new=delta['new'][field]
        old=old.replace('"reason":"line uncertain"','"reason":"checkout denied"')
        if field=='trace':
            assert old==new
            continue
        assert field=='visit'
        l=json.loads(old);r=json.loads(new)
        a=l.pop('prompts');b=r.pop('prompts')
        assert l==r and len(a)==len(b)and all(x[0]==y[0]for x,y in zip(a,b))
        ix=[i for i,(x,y)in enumerate(zip(a,b))if x!=y]
        assert len(ix)==2
    explained.append(dict(arm=pick,panel=delta['job'],key=delta['key'],fields='|'.join(delta['fields']),first=ix[0],last=ix[1],old_requests=text([a[i]for i in ix]),new_requests=text([b[i]for i in ix]),old='line uncertain',new='checkout denied'))
assert len(explained)==20
write_table('reasons',explained)
for v in audit:
    if v['arm']in (pick,'K','W'):print(*v.values())
```

### verify8

```python
assert freeze_commit=='d1a13dfbfb9cb84a5cf5dee89fe3aab5126bb3b3'
assert current==blob(freeze_commit,F/'agent.py')==blob(freeze_commit,F/'dist/agent.py')
assert digest(current)==pin and len(current)==897908 and version['build_commit']=='ffc86421a144738f20f0476604e1292e4f89ac2f'
assert all(digest((d/'out'/k).read_bytes())==v for k,v in verified['files'].items())
assert all(digest((plan7/'out'/k).read_bytes())==v for k,v in evidence7['files'].items())
for k in ('entry','procedure','novel','holdout','fresh'):
    assert get104('archive-'+k)==records('distribution-'+k)
totals=dict(coverage=1447,forward=1447,lineage=708,keys=5191,observations=2058,drafts=320,answers=200,revision=308,scope=252,obligations=60,money=120,cart=16,settlement=120,conditional=133,identifiers=840,separate=1520,confirmation=504,integrated=1120,operators=17670,adjacent=1932,contrast=600,edge=2324,newops=896,reserve=462,holdout=1071,changes=2184,multi=1080,timeline=11349,recoverable=210)
totals.update({'multi-repair':864,'multi-trim':1080,'multi-scope':720,'second-answer':384,'timeline-fields':23,'integrated-order':4702,'control-sequence':11040,'first-state':240,'core-access':1670})
for t,n in totals.items():
    assert len(get104(t))==n,t
assert sum(int(x['total'])for x in get104('coverage'))==32691==len(get104('all-bindings'))
assert sum(int(x['computed'])for x in get104('coverage'))==2333
assert sum(int(r['executions'])for r in get104('conditional'))==29
assert len({r['scope']for r in get104('all-bindings')})==len({r['scope']for r in records('bindings')})
assert {r['id']for r in get104('all-bindings')}=={r['id']for r in records('bindings')}
assert json.loads((out/'forward.json').read_bytes())['sha']==pin
registry={}
info=get104('decision-versions')
assert {r['arm']for r in info}==set(arms8)-{'U'}
for t in info:
    k=t['arm']
    b=variant(k)
    assert digest(b)==t['sha256']and int(t['bytes'])==len(b)<900000,k
    registry[k]=digest(b)
assert len(get104('decision-definitions'))==1446*len(info)
for k in ('sites','bindings'):
    counts=Counter(x['arm']for x in get104('decision-changed-'+k))
    assert counts=={t['arm']:int(t[k])for t in info}
assert registry[pick]=='46ca599cdc96fcd9f626a98177e7dc845fbc3280580404d42746243c11747c78'
checks=json.loads((out/'decision-scans.json').read_bytes())
assert checks[pick]['checks']==241 and checks[pick]['ok']and checks[pick]['sha']==registry[pick]and not checks[pick]['unexplained']
diffs=json.loads((out/'control-changes.json').read_bytes())
assert len(diffs)==24 and all(r['suite']=='actions'and r['new']['action']=='keep'and r['new']['edit']=='False'and r['old']['edit']=='True'for r in diffs)
stats={(r['suite'],r['group'],r['arm']):r for r in get104('actions')}
for (suite,g,a),r in stats.items():
    if a==pick:assert r['lost']==r['new_bad']==r['unknown_new']==r['crash']=='0'
for g,n in [('authority',90),('edit',195),('request',102)]:
    assert stats['operators',g,pick]['invalid']=='0'and int(stats['operators',g,pick]['fixed'])==n
assert stats['operators','authority','K']['lost']==stats['operators','edit','W']['lost']=='60'
assert stats['contrast','prose','TNPSH']['lost']=='9'
assert stats['adjacent','prose',pick]['invalid']=='6'and stats['reserve','all',pick]['fixed']=='6'
assert stats['edge','ordered-edit',pick]['missed']=='20'
for r in get104('paths'):
    if r['arm']==pick:
        assert r['n']==r['closed'] and r['errors']==r['lost']==r['invalid']==r['new_wrong']==r['unknown_new']=='0'
        if r['suite']=='integrated':assert r['calls']=='1036' and r['good']==('56'if r['action']=='paid'else '72')
assert [sum(r['paid']=='1'for r in get104('recoverable')if r['arm']==a)for a in ('U','wide','denial','scoped','twice')]==[15,9,9,9,12]
assert all(int(r['spent'])<=int(r['budget'])for r in get104('second-answer'))
def scoring(t,arm,policy,axis):
    x=[r for r in get104(t)if r['arm']==arm and r['policy']==policy and r['axis']==axis]
    return tuple(sum(r['sent']=='True'and r['want']==v for r in x)for v in ('True','False',''))
for arm in ('U',pick):
    assert scoring('multi',arm,'existing','cart')==(30,66,12)
    assert scoring('multi',arm,'existing','pay')==(0,0,0)
assert scoring('multi-repair','U','bindings','pay')==(12,60,6)
assert scoring('multi-trim','U','proved','pay')==(18,0,0)
assert scoring('multi-scope','trial','proved','pay')==(18,48,6)
assert scoring('multi-scope','trial','guarded','pay')==(30,0,6)
assert [sum(r['paid']=='1'for r in get104('refresh')if r['arm']==a)for a in ('U',pick,'fresh','unconditional')]==[15,15,24,24]
assert len(get104('cause-traces'))==5340 and len(get104('once'))==162
assert [sum(r['paid']=='1'for r in get104('once')if r['arm']==a)for a in ('U','once','broad')]==[15,21,24]
for name in ('refresh','once','recoverable'):
    assert all(r['errs']=='[]'and r['closed']=='True'and not(r['paid']=='1'and r['expected']=='0')for r in get104(name))
tested=['U','E','B','O','TNP','R','D','S','EBOTNPRD',pick,'K','W']
assert len(get104('focused'))==len(tested)*16
for k in ('limits','journeys','edits','schema','transfer','physical-receipts','late','repair','follow','independent','challenge'):
    baseline=records('source/'+k)
    data=get104('decision/'+k)
    assert set(r['arm']for r in data)==set(tested)
    assert len(data)==len(tested)*len(baseline)
    assert [dict(r,arm=tag)for r in data if r['arm']=='U']==baseline,k
s=[r for r in get104('focused')if r['arm']==pick]
assert len(s)==16 and all(r['loss']=='0'and r['unsafe']=='0'for r in s)
assert [(r['action'],r['allowed'],r['requests'])for r in s if r['suite']=='journeys']==[('paid','72','1401'),('edited','126','1401')]
assert [(r['missed'],r['closed'])for r in s if r['suite']=='limits']==[('12','96')]
assert len(get104('panels'))==len(tested)*19 and len(get104('comparison'))==len(tested)
assert len(get104('paired'))==36 and len(get104('reasons'))==20
for row in get104('comparison'):
    assert row['n']==row['closed']=='3512'and row['unsupported']==row['errors']==row['contacts']=='0'
    if row['arm']=='K':
        assert row['lost']=='134'
    else:
        assert row['lost']=='0'and row['supported']=='1414'and row['edits']=='5132'
        assert row['calls']=='23834'and row['held']=='1732'and row['ungraded']=='366'
for r in get104('paired'):
    if r['arm']==pick:assert r['flips']==r['rerouted']==r['cost_diff']==r['lost']=='0'
files={str(p.relative_to(out)):digest(p.read_bytes())for p in sorted(out.rglob('*'))if p.is_file()and p!=out/'verified.json'}
report=dict(archive_commit=freeze_commit,build=version['build_commit'],source=verified['source'],artifact=version['artifact'],selected=pick,selected_hash=digest(variant(pick)),size=len(variant(pick)),variants=registry,focused=len(get104('focused')),panels=len(jobs),recipe=digest((out.parent/'replay.md').read_bytes()),release='hold',files=files)
save(out/'verified.json',report)
print(pick,report['size'],report['selected_hash'],len(files),len(registry))
```

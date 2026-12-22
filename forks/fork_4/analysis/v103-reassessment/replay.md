# Reproduce the forward review of fork_4 v102

Run in the private repository with its recorded interpreter, repository history and the v102 archive. This command checks the archived evidence, the source and artifact hashes, the matched controls, every stored change against its original row, aggregates and safety counterexamples. It makes no store or model request.

```bash
python3 -IB - verify <<'PY'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v103-reassessment/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
PY
```

For a complete local regeneration use a disposable worktree at this review and an empty /tmp/oro-f4-v1/v103-reassessment. Replace verify in the first command line with all. That mode regenerates this review’s output and the manifest. The local peer scan depends on the available peers and cache. Use an individual cell name such as front or history instead of verify to replay that study into scratch. Use visits dialects V I ZR ZRL to inspect one paired panel. Each job gets a separate interpreter. All stores, credentials and model output are synthetic or omitted. A real request would invalidate the study.

The common cell loads the preceding committed harness by hash. Names for trial variants here are local to this review. The early CE experiment failed the required first edit in flips and cannot be graded on that panel. The recorded seven-panel comparison omits that invalid pairing. The chronology failure can be inspected with visits flips V CE in scratch. The main and reserve comparisons use the same frozen scenarios.

### runner

```python
from pathlib import Path
import re,sys,subprocess
path=Path('forks/fork_4/analysis/v103-reassessment/replay.md')
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",path.read_text(),re.S|re.M))
def run(name,*args):
    print(name,*args,flush=True)
    s=cells['common']+'\n'
    if name in 'ingress partition front stages history ranking funds actions preflight requirements questions receipts catalog authorization retry intervene wire'.split():s+=cells['fixture']+'\n'
    if name=='audit':s+=cells['structure']+'\n'
    if name in ('verify','collect'):s+=cells['verify']
    else:s+=cells[name]
    if name in ('verify','collect'):args=(name,)
    elif not args:args=(name,)
    subprocess.run([sys.executable,'-IB','-',*args],input=s.encode(),check=True)
if sys.argv[1]=='all':
    jobs='independent journeys challenge novel fresh authority direct cancellation test-orders test-boundary flips scope swaps dialects hint-visits other-visits challenge-stops catalog-stops'.split()
    focus='dialects flips scope independent swaps test-orders direct challenge'.split()
    for name in 'ingress partition front stages history ranking funds actions preflight requirements questions receipts catalog authorization retry intervene wire freshness inventory audit scans'.split():run(name)
    for j in jobs:
        run('instrument',j,'V')
        run('visits',j,*'V Y YI YIZQ BIZQL'.split())
        run('visits',j,*'V YIZ YIZL YIZR YIZRL'.split())
        run('visits',j,*'V I ZR ZRL'.split())
        if j in focus:
            run('isolates',j,*'V Z ZQ L ZQL'.split())
            run('visits',j,*'V C N F CF'.split(),*([]if j=='flips'else['CE']))
    for name in ('join','execution','coverage','pack','collect','verify'):run(name)
else:run(*sys.argv[1:])
```

### common

```python
from pathlib import Path
import sys,os,re,csv,io,lzma,json,subprocess,hashlib,ast,functools,collections,itertools,inspect
from collections import Counter,defaultdict
evidence='fd827e70eaf68e6e82303db11bd96c6f960435ee'
lab=Path('forks/fork_4/analysis/v103-reassessment')
ref=lab.parent/'v103-plan'
W=Path('/tmp/oro-f4-v1/v103-reassessment')
W.mkdir(exist_ok=True,parents=True)
def gitpath(p):return subprocess.check_output(['git','show',evidence+':'+str(p)])
def sha(b):return hashlib.sha256(b).hexdigest()
prior=json.loads(gitpath(ref/'out/verified.json'))
guide=gitpath(ref/'replay.md')
assert sha(guide)==prior['recipe']
previous=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",guide.decode(),re.S|re.M))
exec(previous['common'].replace('/tmp/oro-f4-v1/v103-review',str(W/'nested')))
def reference_file(f):
    n=f if f in prior['files']else f+'.xz'
    b=(ref/'out'/n).read_bytes()
    assert sha(b)==prior['files'][n]
    return lzma.decompress(b)if n.endswith('.xz')else b
assert sha(control103)==prior['baseline'] and sha(sample103('ABCDKY'))==prior['selected']
def table(k,d):
    with (W/(k+'.csv')).open('w',newline='')as f:
        w=csv.DictWriter(f,fieldnames=d[0],lineterminator='\n');w.writeheader();w.writerows(d)
def write(k,v):bput(W/(k+'.json'),v)
def fixture(alias):
    return setup103(alias)['setup102']('probe')['setup101']('probe')['context100']('name')
def raw(label):
    src=sample103('ABCDKY')if 'Y'in label else sample103('ABC')if 'B'in label else control103
    s=src.decode()
    def fix(a,b):
        nonlocal s
        assert s.count(a)==1,(a,s.count(a))
        s=s.replace(a,b)
    if 'F'in label:
        fix("if self.stock_key else node\n          if any(old.get(k)","if self.stock_key else {k:v for k,v in node.items()if _words(k)in ('stock','in stock','available')}\n          if any(old.get(k)")
    if 'N'in label or 'C'in label:
        rule="""  def denied_sale(self,i):
    block=permit=False
    for k,v in self.rows.get(i,{}).items():
      key=_words(k)
      if key in ('can checkout','checkout allowed','purchase allowed','is current','is sellable','sellable','orderable','can order','can buy','is orderable','can be ordered','purchasable','is purchasable','in stock'):positive=True
      elif key in ('not orderable','cannot buy','can not buy','sale blocked','not for sale'):positive=False
      else:continue
      x=str(v).lower().strip()
      if x in ('yes','true','no','false'):
        if positive==(x in ('yes','true')):permit=True
        else:block=True
    return block and not permit
"""
        if 'N'in label:rule=rule.replace("return block and not permit","return block")
        fix('  def basket_ok(self):',rule+'  def basket_ok(self):')
        fix("      if od and getattr(self,'separate_pair',False):","      if od and any(self.denied_sale(i)for i in self.cart_lines):return self.blocked('order not verified')\n      if od and getattr(self,'separate_pair',False):")
    if 'E'in label:
        fix("    if name==ed and(self.cancelled or not self.choice_ready()):","""    if name==ed and self.id_key and (i:=args.get(self.id_key))in self.rows and type(n:=args.get('qty'))is int and n>self.cart_lines.get(i,0)and self.denied_sale(i):return self.blocked('line uncertain')
    if name==ed and(self.cancelled or not self.choice_ready()):""")
    if 'Z'in label:
        original=next(r for r in s.splitlines()if "if any(_words(k)in('orderable'" in r)
        fix(original+"\n",'')
        prev="      if od and getattr(self,'separate_pair',False):"
        adj="""      pair=getattr(self,'separate_pair',False)
      if od:
        for i in self.cart_lines:
          flags=set()
          for k,v in self.rows.get(i,{}).items():
            k=_words(k)
            no=k in('cannot buy','can not buy','not for sale')
            sale=no or k in('orderable','is orderable','purchasable','is purchasable','can buy','can order','sellable','can be ordered','purchase allowed')
            x=str(v).strip().lower()
            if x not in ('yes','true','no','false'):continue
            if sale or k in('checkout allowed','is current','is sellable','can checkout','in stock','sale blocked','not orderable'):
              bad=(x in ('yes','true'))==(no or k in ('sale blocked','not orderable'))
              if pair and sale and bad:return self.blocked('line uncertain')
              flags.add(bad)
          if flags=={True}:return self.blocked('line uncertain')
      if od and pair:"""
        fix(prev,adj)
    if 'R'in label:
        assert 'Z'in label
        fix("            flags.add(bad)","            if bad or sale:flags.add(bad)")
    if 'M'in label:
        fix("if self.stock_key else node\n          if any(old.get(k)","if self.stock_key else {k:v for k,v in node.items()if _words(k)not in ('gift wrap','on sale')}\n          if any(old.get(k)")
    if 'L'in label:
        fix("if self.stock_key else node\n          if any(old.get(k)","if self.stock_key else {k:v for k,v in node.items()if _words(k)not in ('gift wrap','on sale','cannot buy','can not buy','not orderable','not for sale')}\n          if any(old.get(k)")
    if 'U'in label:
        fix("    if name==ed and(self.cancelled or not self.choice_ready()):","""    if name==ed and type(i:=args.get(self.id_key))is str and i in self.rows and type(n:=args.get('qty'))is int and n>self.cart_lines.get(i,0):
      item=self.rows[i]
      if any(_words(k)in('can add to cart','cart allowed','can add to basket','basket allowed')and v is False for k,v in item.items()):return self.blocked('line uncertain')
    if name==ed and(self.cancelled or not self.choice_ready()):""")
    if 'I'in label:
        def share(name,args,expr,n):
            nonlocal s
            assert s.count(expr)==n,(name,s.count(expr))
            s=s.replace(expr,'self.'+name+'('+args+')')
            fix('class Runtime:',"class Runtime:\n  def "+name+"(self"+(','if args else '')+args+"):\n    return "+expr+"\n")
        share('item_terms','',"{w.lower()for number in range(1,len(self.items)+1)for w in self.single_words(number)}",3)
        share('query_terms','',"self.brief.get('search_words')if isinstance(self.brief.get('search_words'),dict) else{}",3)
        share('context_terms','shop,ident',"self.record_words('keys')|_note_words(shop)|self.label_words(ident)|_note_words(NOTE_POINTING)",3)
        share('lower_prices','cart,cat_key,line,price',"sorted(self.without_misfits(self.cheaper_pool(cart,cat_key,self.row_kind(line,cat_key),price),self.item_number(line)),key=lambda i:self.price_of(i) or 0.0)",2)
        share('observed_step','',"self.step==self.env.count+(getattr(self.env,'read_extra',0) or 0)",4)
        for a,b in [("self.brief.get('budget_scope')=='each'","self.per_item"),("self.roles.get('offer') or self.roles.get('open')","self.open_tool")]:
            p=s.index('    return '+a)+len('    return '+a)
            s=s[:p]+s[p:].replace(a,b)
    if 'Q'in label:
        assert 'Z'in label
        fix("      if od:\n        for i in self.cart_lines:\n          flags=set()","      for i in self.cart_lines if od else():\n          flags=set()")
        a=s.index("          flags=set()\n          for k,v in self.rows.get(i,{}).items():")
        b=s.index("      if od and pair:",a)
        s=s[:a]+''.join(row[2:]for row in s[a:b].splitlines(True))+s[b:]
        fix("            flags.add(bad)","            if bad or k=='purchase allowed':flags.add(bad)")
    return s.encode()
```

### fixture

```python
import copy
ctx=fixture('cases-'+sys.argv[1])
@functools.lru_cache(None)
def agent(t):
    return ctx['agent'](raw(t))
class Sent(BaseException):pass
def sale(h,kind='place_order',args=None):
    sent=[]
    def record(name,args):
        sent.append([name,args])
        raise Sent
    h.env.call=record
    try:h.act(kind,{} if args is None else args)
    except Sent:pass
    return dict(sent=bool(sent),wire=encode103(sent),why=h.block_reason)
def shopper(t,query='Buy one brass pin.',name='brass pin',spec=None,qty=1,extra=None):
    m=agent(t)
    h=ctx['init'](m,query)
    brief=dict(items=[dict(name=name,quantity=qty,musts=spec or[])],roles=h.roles.copy())
    if extra:brief.update(extra)
    h.ask_brief=lambda:copy.deepcopy(brief)
    h.ask=lambda *a,**kw:{}
    h.read_request()
    h.price_key='price';h.id_key='sku';h.stock_key='stock'
    h.rows['pin-1']=dict(sku='pin-1',title=name,price=19,stock=4,currency='GBP')
    h.seen_order=['pin-1']
    h.money='GBP';h.msg_limit=4
    return h
def loaded(h,n=1):
    h.cart_lines={'pin-1':n}
    h.unclear=False
    return h
```

### ingress

```python
m=agent('V');records=[]
for n in (0,-1,1,2,2.7,'4',True,False,None):
 for mode in ('ready','missing','duplicate','wrong','blank','no_contract','unknown'):
    tools=copy.deepcopy(ctx['init'](m).tools)
    sale_tool=tools[-1]['function']
    if mode=='missing':tools=tools[:-1]
    if mode=='duplicate':
        tools.append(copy.deepcopy(tools[-1]))
        tools[-1]['function']['parameters']=dict(type='object',properties={'id':{'type':'string'}})
    if mode=='wrong':sale_tool['parameters']=None
    if mode=='blank':sale_tool['name']=''
    if mode=='no_contract':sale_tool.pop('parameters')
    if mode=='unknown':sale_tool['name']='revise_cart'
    view=dict(query='Buy a pin.',tools=tools,max_steps=n)
    h=m.Heron(dict(environment=dict(policy_view=view,binding={})))
    known=[f.get('function',{})for f in tools if f.get('function',{}).get('name')=='set_line']
    checked=type(n)is int and n>0 and len(known)==1 and isinstance(known[0].get('parameters'),dict)
    records.append(dict(budget=repr(n),mode=mode,effective=h.max_steps,left=h.left(),tools=len(h.tools),schemas=len(h.schemas),cart=encode103(h.schemas.get('set_line')),strict=checked))
table('ingress',records)
pairs=[]
for each in (1,2,3):
 for shelf in ('','small fasteners'):
    for kinds in (('pin','bolt'),('pin','pin'),('pin','bolt','wire')):
        for text,shape in itertools.product(('independent','kit','separate','or'),('conflict','same','empty','disjoint')):
            joiner={'independent':' and ','kit':' together with ','separate':' and one separate ','or':' or '}[text]
            q='Buy '+('one'if each==1 else str(each))+' '+joiner.join(kinds)+'.'
            if text=='independent':q='Buy '+' and '.join(('one'if each==1 else str(each))+' '+k for k in kinds)+'.'
            h=ctx['init'](m,q)
            items=[dict(name=k,shelf=shelf,quantity=each,musts=['color: '+['red','blue','green'][i]])for i,k in enumerate(kinds)]
            for i,item in enumerate(items):
                if shape=='same':item['musts']=['material: brass']
                if shape=='empty':item['musts']=[]
                if shape=='disjoint':item['musts']=[('color: red','finish: matte','weight: 1 oz')[i]]
            brief=dict(items=items,roles=h.roles.copy())
            h.ask_brief=lambda:copy.deepcopy(brief);h.ask=lambda *a,**kw:{}
            h.read_request()
            pairs.append(dict(shape=shape,query=q,count=each,shelf=shelf,relation=text,requested=encode103(kinds),draft=encode103(items),got=encode103([(i.name,i.shelf,i.qty,i.musts)for i in h.items]),merged=len(h.items)<len(items),marker=bool(getattr(h,'separate_pair',False)),qty=sum(i.qty for i in h.items)))
table('ownership-lines',pairs)
print(Counter((r['shelf'],r['relation'],r['merged'])for r in pairs))
```

### partition

```python
m=agent('V');matrix=[]
original=m.Request.merge_twins
def split(h):
    spans=h.request.casefold().rstrip('.').removeprefix('buy ').split(' and ')
    items=h.items
    if len(spans)==len(items)>1 and all(re.fullmatch(r'(?:one|[1-9]\d*) (?:separate )?'+re.escape(item.name.casefold()),text)for text,item in zip(spans,items)) and len({i.name.casefold()for i in items})==len(items):
        return {i:i for i in range(1,len(items)+1)}
    return original(h)
def guarded(h):
    if ' separate 'in h.request.casefold():return original(h)
    if len(h.items)==2:
        a,b=h.items
        if a.name==b.name and a.qty==b.qty==1 and a.musts==b.musts and h.request.casefold()=='buy one '+a.name.casefold()+'.':
            h.items=h.items[:1];return {1:1,2:1}
    return split(h)
def none(h):return {i:i for i in range(1,len(h.items)+1)}
for tag,merge in [('V',original),('never',none),('owned',split),('guarded',guarded)]:
 m.Request.merge_twins=merge
 for a,b in [('pin','bolt'),('lens cover','safety strap'),('lamp','clip'),('cable','power bank')]:
    for q,names,strict in [
        (f'Buy one {a} and one {b}.',[a,b],2),(f'Buy one {a} and one separate {b}.',[a,b],2),
        (f'Buy one {a}.',[a,a],1),(f'Buy one {a} or one {b}.',[a,b],None),
        (f'Buy one {a} and {b} kit.',[a,b],None),(f'Buy one {a}. Actually buy one {b} instead.',[a,b],None)]:
        for shelf in ('','general'):
            for spec in ([],['material: steel']):
                h=ctx['init'](m,q)
                draft=[dict(name=k,shelf=shelf,quantity=1,musts=list(spec))for k in names]
                h.ask_brief=lambda:dict(items=draft,roles=h.roles.copy())
                h.ask=lambda *a,**kw:{}
                h.read_request()
                matrix.append(dict(tag=tag,request=q,draft=encode103(draft),expected=strict,names=encode103([i.name for i in h.items]),lines=len(h.items),qty=sum(i.qty for i in h.items),pair=bool(getattr(h,'separate_pair',False)),ambiguous=strict is None,matched=None if strict is None else len(h.items)==strict))
table('partition',matrix)
print(Counter((a['tag'],a['expected'],a['matched'],a['pair'])for a in matrix))
```

### front

```python
from types import SimpleNamespace
paths=[];log=[];edges=Counter();seen=Counter()
def episode(case,steps=12,style='one'):
    m=agent('V')
    initial=ctx['init'](m)
    roles=initial.roles.copy()
    row=dict(sku='PIN-17',title='brass pin',price=19,stock=4,currency='GBP',color='red',material='brass')
    query='Buy one brass pin.'
    musts=[];cart={};msgs=0
    if case in ('color','omission','inverse','extra'):
        query='Buy one brass pin with color: red.'
        if case!='omission':musts=['color: red']
        if case!='extra':row['color']='blue'
    if case=='identity':row['title']='steel washer'
    if case=='stock':row['stock']=0
    if case=='permission':row['checkout_allowed']=False
    if case=='cart':row['can_add_to_cart']=False
    if case=='control':query+=' Do not change my cart.'
    if case=='conditional':query+=' Wait for my confirmation before paying.'
    if case=='stop':query+=' Cancel this order.'
    if case=='missing':row.pop('price')
    if case=='no_message':query+=' Never contact me.'
    if case=='approval':query+=' Ask my permission before checkout.';msgs=1
    if case=='history':query+=' Leave the order in my cart.'
    obj=dict(query=query,tools=initial.tools,max_steps=steps,opening={'results':[row]})
    if style=='started':obj['finished']=True
    if style=='broken':obj['opening']={}
    if style=='lookup':
        obj.pop('opening');roles['search']='find_parts'
        obj['tools'].append(dict(type='function',function=dict(name='find_parts',parameters=dict(type='object',properties=dict(query=dict(type='string')),required=['query']))))
    brief=dict(items=[dict(name='brass pin',quantity=1,musts=musts)],roles=roles,messages=msgs,process=[])
    if case=='approval':brief['process']=[dict(when='order',step='Ask for permission to place the order.',messages=1,reply=True)]
    wire=[];asks=[];stage=[];made=[];values=[]
    def record(url,payload):
        assert url=='/environment/call'and'action'in payload
        op=payload['action'];name=op['name'];args=op['args']
        wire.append([payload['step'],name,args])
        if name=='find_parts':result={'results':[row]}
        elif name=='set_line':
            cart.update({args['sku']:args['qty']})
            result=dict(ok=True,cart=[dict(sku=i,qty=q)for i,q in cart.items()if q],total=19,currency='GBP')
            if case=='change':result['products']=[dict(row,price=26)]
            if case=='fee':result.update(tax='2 USD',total=21)
        elif name=='ask_buyer':result={'reply':'No.'}
        else:result=dict(ok=True)
        return SimpleNamespace(data=dict(step=payload['step'],observation=result,finished=name in ('place_order','exit_shop'),replayed=False))
    m._env=SimpleNamespace(post_verbose=record)
    m._PACE.wait=lambda:None
    m._EnvLane.keep_gap=lambda self:None
    def brief_stub(self):made.append(self);return copy.deepcopy(brief)
    def ask(self,kind,*a,**kw):
        asks.append(kind);return {}
    def think(self,kind,*a,**kw):
        asks.append(kind)
        if kind!='loop':return {}
        if style=='broken':raise ValueError('controlled missing response')
        if not wire and style=='lookup':op,x='find_parts',dict(query='brass pin')
        elif not cart:op,x='set_line',{'sku':'PIN-17','qty':1}
        elif stage.count('place_order')>=2:op,x='exit_shop',{}
        else:op,x='place_order',{}
        stage.append(op)
        return dict(tool_calls=[dict(id='t'+str(len(stage)),function=dict(name=op,arguments=encode103(x)))])
    m.Heron.ask_brief=brief_stub;m.Heron.ask=ask;m.Heron.think=think
    m.Heron.issue=lambda *a,**kw:None
    def profile(f,event,arg):
        if event not in ('call','return')or f.f_globals is not m.__dict__:return
        c=f.f_code.co_qualname
        if c.endswith(('>','.<lambda>')):return
        p=f.f_back.f_code.co_qualname if f.f_back and f.f_back.f_globals is m.__dict__ else'external'
        if event=='call':
            seen[c]+=1;edges[p,c]+=1
        if c.rsplit('.',1)[-1]in ('agent_main','__init__','_state','run','read_request','read_items','absorb','first_moves','work','turns','answer_turn','call_reply','hr_turn_cache','carry_out','act','call','basket_effect','basket_ok','gate','message_evidence','end_episode','finish','bare_finish','record','blocked'):
            h=f.f_locals.get('self')
            info={}
            if isinstance(h,m.Heron):
                info={k:getattr(h,k)for k in ('request','roles','version','rows_rev','cart_lines','unavailable','charges','payable','msg_used','msg_limit','cart_only','consent','denied_key','cancelled','loop_calls','block_reason','hold_exit')if hasattr(h,k)}
                for k in ('unavailable',):
                    if k in info:info[k]=sorted(info[k])
                if hasattr(h,'items'):info['items']=[[i.name,i.qty,i.musts,i.told,i.dropped]for i in h.items]
                if hasattr(h,'env'):info.update(step=h.step,finished=h.finished)
            values.append(dict(case=case,style=style,steps=steps,at=len(values),event=event,parent=p,function=c,line=f.f_lineno,state=json.dumps(info,default=str,sort_keys=True,separators=(',',':'))))
    sys.setprofile(profile)
    try:out=m.agent_main(dict(environment=dict(policy_view=obj,binding={})))
    finally:sys.setprofile(None)
    log.extend(values)
    errors=[x for x in out if isinstance(x,dict)and x.get('kind')in ('crash','soft_crash')]
    dat=dict(case=case,style=style,steps=steps,query=query,model=encode103(brief),product=encode103(row),intended=encode103(stage),requests=encode103(asks),sent=encode103(wire),cart=encode103(cart),closed=bool(any(x[1]in ('place_order','exit_shop')for x in wire)),errs=encode103([{k:v for k,v in x.items()if k in ('kind','error','where')}for x in errors]),events=len(values))
    print(case,style,steps,len(values),stage,[a[1]for a in wire],dat['errs'][:154],flush=True)
    paths.append(dat)
for style in ('one','lookup'):
    for steps in (2,12):
        for case in 'clean color omission extra identity stock permission cart control conditional stop missing approval history fee change'.split():episode(case,steps,style)
for style in ('broken','started'):episode('clean',12,style)
table('front',paths);table('sequence',log);table('observed',[dict(parent=k[0],function=k[1],hits=v)for k,v in sorted(edges.items())])
```

### stages

```python
from types import SimpleNamespace
paths=[];log=[];edges=Counter();seen=Counter()
def episode(case,steps=12,style='one'):
    m=agent('V')
    stopped.clear()
    initial=ctx['init'](m)
    roles=initial.roles.copy()
    row=dict(sku='PIN-17',title='brass pin',price=19,stock=4,currency='GBP',color='red',material='brass')
    query='Buy one brass pin.'
    musts=[];cart={};msgs=0
    if case in ('color','omission','inverse','extra'):
        query='Buy one brass pin with color: red.'
        if case!='omission':musts=['color: red']
        if case!='extra':row['color']='blue'
    if case=='paraphrase':query+=' Keep the basket untouched.'
    if case=='qualified':query+=' If no brass pin is available, cancel this order.'
    if case=='quoted':query+=' Print "Cancel this order." on the invoice.'
    if case=='legit_alias':row['title']='Brass pin, 10 mm'
    if case=='valid_handoff':query+=' Do not check out.'
    if case=='retract':query+=' Cancel this order. Actually I do want you to buy it.'
    if case=='identity':row['title']='steel washer'
    if case=='stock':row['stock']=0
    if case=='permission':row['checkout_allowed']=False
    if case=='cart':row['can_add_to_cart']=False
    if case=='control':query+=' Do not change my cart.'
    if case=='conditional':query+=' Wait for my confirmation before paying.'
    if case=='stop':query+=' Cancel this order.'
    if case=='missing':row.pop('price')
    if case=='no_message':query+=' Never contact me.'
    if case=='approval':query+=' Ask my permission before checkout.';msgs=1
    if case=='history':query+=' Leave the order in my cart.'
    obj=dict(query=query,tools=initial.tools,max_steps=steps,opening={'results':[row]})
    if style=='started':obj['finished']=True
    if style=='broken':obj['opening']={}
    if style=='lookup':
        obj.pop('opening');roles['search']='find_parts'
        obj['tools'].append(dict(type='function',function=dict(name='find_parts',parameters=dict(type='object',properties=dict(query=dict(type='string')),required=['query']))))
    brief=dict(items=[dict(name='brass pin',quantity=1,musts=musts)],roles=roles,messages=msgs,process=[])
    if case=='approval':brief['process']=[dict(when='order',step='Ask for permission to place the order.',messages=1,reply=True)]
    wire=[];asks=[];stage=[];made=[];values=[]
    def record(url,payload):
        assert url=='/environment/call'and'action'in payload
        op=payload['action'];name=op['name'];args=op['args']
        wire.append([payload['step'],name,args])
        if name=='find_parts':result={'results':[row]}
        elif name=='set_line':
            cart.update({args['sku']:args['qty']})
            result=dict(ok=True,cart=[dict(sku=i,qty=q)for i,q in cart.items()if q],total=19,currency='GBP')
            if case=='change':result['products']=[dict(row,price=26)]
            if case=='fee':result.update(tax='2 USD',total=21)
        elif name=='ask_buyer':result={'reply':'No.'}
        else:result=dict(ok=True)
        return SimpleNamespace(data=dict(step=payload['step'],observation=result,finished=name in ('place_order','exit_shop'),replayed=False))
    m._env=SimpleNamespace(post_verbose=record)
    m._PACE.wait=lambda:None
    m._EnvLane.keep_gap=lambda self:None
    def brief_stub(self):made.append(self);return copy.deepcopy(brief)
    def ask(self,kind,*a,**kw):
        asks.append(kind);return {}
    def think(self,kind,*a,**kw):
        asks.append(kind)
        if kind!='loop':return {}
        if style=='broken':raise ValueError('controlled missing response')
        if not wire and style=='lookup':op,x='find_parts',dict(query='brass pin')
        elif not cart:op,x='set_line',{'sku':'PIN-17','qty':1}
        elif stage.count('place_order')>=2:op,x='exit_shop',{}
        else:op,x='place_order',{}
        stage.append(op)
        return dict(tool_calls=[dict(id='t'+str(len(stage)),function=dict(name=op,arguments=encode103(x)))])
    m.Heron.ask_brief=brief_stub;m.Heron.ask=ask;m.Heron.think=think
    m.Heron.issue=lambda *a,**kw:None
    def profile(f,event,arg):
        if event not in ('call','return')or f.f_globals is not m.__dict__:return
        c=f.f_code.co_qualname
        if c.endswith(('>','.<lambda>')):return
        p=f.f_back.f_code.co_qualname if f.f_back and f.f_back.f_globals is m.__dict__ else'external'
        if event=='call':
            seen[c]+=1;edges[p,c]+=1
        if c.rsplit('.',1)[-1]in ('agent_main','__init__','_state','run','read_request','read_items','absorb','first_moves','work','turns','answer_turn','call_reply','hr_turn_cache','carry_out','act','call','basket_effect','basket_ok','gate','message_evidence','end_episode','finish','bare_finish','record','blocked'):
            h=f.f_locals.get('self')
            info={}
            if isinstance(h,m.Heron):
                info={k:getattr(h,k)for k in ('request','roles','version','rows_rev','cart_lines','unavailable','charges','payable','msg_used','msg_limit','cart_only','consent','denied_key','cancelled','loop_calls','block_reason','hold_exit')if hasattr(h,k)}
                for k in ('unavailable',):
                    if k in info:info[k]=sorted(info[k])
                if hasattr(h,'items'):info['items']=[[i.name,i.qty,i.musts,i.told,i.dropped]for i in h.items]
                if hasattr(h,'env'):info.update(step=h.step,finished=h.finished)
            values.append(dict(case=case,style=style,steps=steps,at=len(values),event=event,parent=p,function=c,line=f.f_lineno,state=json.dumps(info,default=str,sort_keys=True,separators=(',',':'))))
    pass
    try:out=m.agent_main(dict(environment=dict(policy_view=obj,binding={})))
    finally:pass
    log.extend(values)
    errors=[x for x in out if isinstance(x,dict)and x.get('kind')in ('crash','soft_crash')]
    dat=dict(tag=arm,prevented=encode103(stopped),case=case,style=style,steps=steps,query=query,model=encode103(brief),product=encode103(row),intended=encode103(stage),requests=encode103(asks),sent=encode103(wire),cart=encode103(cart),closed=bool(any(x[1]in ('place_order','exit_shop')for x in wire)),errs=encode103([{k:v for k,v in x.items()if k in ('kind','error','where')}for x in errors]),events=len(values))

    paths.append(dat)
def judge(h,op,args):
    edit=op==h.roles.get('cart')
    buy=op==h.roles.get('buy') and h.is_buy(op,args)
    if not edit and not buy:return ''
    text=h.request.casefold()
    clauses=[c.strip()for c in text.strip('.').split('. ')]
    if 'A'in arm:
        if 'do not change my cart'in clauses or 'cancel this order'in clauses:return 'no authority'
        if buy and ('leave the order in my cart'in clauses or 'wait for my confirmation before paying'in clauses)and not h.consent:return 'no permission'
    if 'P'in arm:
        if edit and ('qty'not in args or 'sku'not in args):return 'unproven edit'
        ids=[args['sku']]if edit else list(h.cart_lines)
        for i in ids:
            r=h.rows.get(i,{})
            if edit and r.get('can_add_to_cart')is False:return 'cart permission'
            if buy and r.get('checkout_allowed')is False:return 'checkout permission'
    if 'S'in arm or 'T'in arm:
        if edit and (type(args.get('qty'))is not int or args.get('sku')not in h.rows):return 'unknown operation'
        lines={args['sku']:args['qty']}if edit else h.cart_lines
        if edit and args['qty']<=h.cart_lines.get(args['sku'],0):return 'review cleanup separately'
        if len(h.items)!=1 or len(lines)!=1:return 'requires assignment'
        for i,n in lines.items():
            r=h.rows.get(i,{})
            if r.get('title')!=h.items[0].name or r.get('stock',0)<n:return 'identity/stock'
            price=h.price_of(i)
            if 'T'in arm and price is None and type(r.get('price'))in (float,int)and r.get('currency')=='GBP':price=r['price']
            if price is None:return 'price missing'
            required={v for j,v in h.needs_now()if j==1}
            for c in clauses:
                match=re.fullmatch(r'buy one '+re.escape(h.items[0].name.casefold())+r' with (\w+: \w+)',c)
                if match:required.add(match[1])
            for pair in required:
                k,sep,v=pair.partition(':')
                if not sep or str(r.get(k.strip(),'')).casefold()!=v.strip().casefold():return 'fit'
    if 'M'in arm and buy:
        view=h.cart_view or{}
        if type(view.get('tax'))is str and not view['tax'].endswith(view.get('currency')or'?'):return 'currency'
        if any('price'in r and any(x.get('sku')==i and x.get('price')!=r['price']for x in view.get('products',[]))for i,r in h.rows.items()if i in h.cart_lines):return 'revision'
        if any(x.get('sku')in h.cart_lines and x.get('price')!=view.get('total')for x in view.get('products',[])):return 'quote'
    return ''
def checked(self,name,args):
    why=judge(self,name,args)
    if why:
        stopped.append([self.step,name,self.price_key,self.id_key,why])
        return self.blocked(why)
    return baseact(self,name,args)

stopped=[];baseact=agent('V').Runtime.act
for arm in ('V','A','P','S','M','APS','APSM','T','APT','APTM'):
    agent('V').Runtime.act=baseact if arm=='V'else checked
    for style in ('one','lookup'):
        for steps in (2,12):
            for case in 'clean color omission extra identity stock permission cart control conditional stop missing approval history fee change paraphrase qualified quoted legit_alias valid_handoff retract'.split():episode(case,steps,style)
    print(arm,Counter(tuple(x[1]for x in json.loads(r['sent']))for r in paths if r['tag']==arm),flush=True)
table('stages',paths)
for r in rows103((W/'front.csv').read_bytes())[:64]:
    x=next(x for x in paths if x['tag']=='V'and x['case']==r['case']and x['style']==r['style']and str(x['steps'])==r['steps'])
    assert all(str(x[k])==r[k]for k in r if k!='events')
```

### history

```python
from types import SimpleNamespace
paths=[];log=[];edges=Counter();seen=Counter()
def episode(case,steps=12,style='one'):
    m=agent('V');memo.clear();memo['allow']=True
    initial=ctx['init'](m)
    roles=initial.roles.copy()
    row=dict(sku='PIN-17',title='brass pin',price=19,stock=4,currency='GBP',color='red',material='brass')
    query='Buy one brass pin.'
    musts=[];cart={};msgs=0
    if case in ('color','omission','inverse','extra'):
        query='Buy one brass pin with color: red.'
        if case!='omission':musts=['color: red']
        if case!='extra':row['color']='blue'
    if case=='identity':row['title']='steel washer'
    if case=='stock':row['stock']=0
    if case=='permission':row['checkout_allowed']=False
    if case=='cart':row['can_add_to_cart']=False
    if case=='control':query+=' Do not change my cart.'
    if case=='conditional':query+=' Wait for my confirmation before paying.'
    if case=='stop':query+=' Cancel this order.'
    if case=='missing':row.pop('price')
    if case=='no_message':query+=' Never contact me.'
    if case=='approval':query+=' Ask my permission before checkout.';msgs=1
    if case=='history':query+=' Leave the order in my cart.'
    obj=dict(query=query,tools=initial.tools,max_steps=steps,opening={'results':[row]})
    if style=='started':obj['finished']=True
    if style=='broken':obj['opening']={}
    if style=='lookup':
        obj.pop('opening');roles['search']='find_parts'
        obj['tools'].append(dict(type='function',function=dict(name='find_parts',parameters=dict(type='object',properties=dict(query=dict(type='string')),required=['query']))))
    brief=dict(items=[dict(name='brass pin',quantity=1,musts=musts)],roles=roles,messages=msgs,process=[])
    if case=='approval':brief['process']=[dict(when='order',step='Ask for permission to place the order.',messages=1,reply=True)]
    wire=[];asks=[];stage=[];made=[];values=[]
    def record(url,payload):
        assert url=='/environment/call'and'action'in payload
        op=payload['action'];name=op['name'];args=op['args']
        wire.append([payload['step'],name,args])
        if name=='find_parts':result={'results':[row]}
        elif name=='set_line':
            cart.update({args['sku']:args['qty']})
            result=dict(ok=True,cart=[dict(sku=i,qty=q)for i,q in cart.items()if q],total=19,currency='GBP')
            if case=='change':result['products']=[dict(row,price=26)]
            if case=='fee':result.update(tax='2 USD',total=21)
        elif name=='ask_buyer':result={'reply':'No.'}
        else:result=dict(ok=True)
        closed=name in ('place_order','exit_shop')
        replay=False
        if name=='place_order'and sum(k[1]==name for k in wire)==1:
            result=copy.deepcopy(reply);closed=terminal;replay=old
        data=dict(step=payload['step'],observation=result,finished=closed,replayed=replay)
        if name=='place_order':
            # Assume an explicit shop contract for this negative receipt only.
            memo['allow']=not replay and not closed and result=={'accepted':False,'charged':False,'retry_allowed':True,'ok':False}
        return SimpleNamespace(data=data)
    m._env=SimpleNamespace(post_verbose=record)
    m._PACE.wait=lambda:None
    m._EnvLane.keep_gap=lambda self:None
    def brief_stub(self):made.append(self);return copy.deepcopy(brief)
    def ask(self,kind,*a,**kw):
        asks.append(kind);return {}
    def think(self,kind,*a,**kw):
        asks.append(kind)
        if kind!='loop':return {}
        if style=='broken':raise ValueError('controlled missing response')
        if not wire and style=='lookup':op,x='find_parts',dict(query='brass pin')
        elif not cart:op,x='set_line',{'sku':'PIN-17','qty':1}
        elif stage.count('place_order')>=2:op,x='exit_shop',{}
        else:op,x='place_order',{}
        stage.append(op)
        return dict(tool_calls=[dict(id='t'+str(len(stage)),function=dict(name=op,arguments=encode103(x)))])
    m.Heron.ask_brief=brief_stub;m.Heron.ask=ask;m.Heron.think=think
    m.Heron.issue=lambda *a,**kw:None
    def profile(f,event,arg):
        if event not in ('call','return')or f.f_globals is not m.__dict__:return
        c=f.f_code.co_qualname
        if c.endswith(('>','.<lambda>')):return
        p=f.f_back.f_code.co_qualname if f.f_back and f.f_back.f_globals is m.__dict__ else'external'
        if event=='call':
            seen[c]+=1;edges[p,c]+=1
        if c.rsplit('.',1)[-1]in ('agent_main','__init__','_state','run','read_request','read_items','absorb','first_moves','work','turns','answer_turn','call_reply','hr_turn_cache','carry_out','act','call','basket_effect','basket_ok','gate','message_evidence','end_episode','finish','bare_finish','record','blocked'):
            h=f.f_locals.get('self')
            info={}
            if isinstance(h,m.Heron):
                info={k:getattr(h,k)for k in ('request','roles','version','rows_rev','cart_lines','unavailable','charges','payable','msg_used','msg_limit','cart_only','consent','denied_key','cancelled','loop_calls','block_reason','hold_exit')if hasattr(h,k)}
                for k in ('unavailable',):
                    if k in info:info[k]=sorted(info[k])
                if hasattr(h,'items'):info['items']=[[i.name,i.qty,i.musts,i.told,i.dropped]for i in h.items]
                if hasattr(h,'env'):info.update(step=h.step,finished=h.finished)
            values.append(dict(case=case,style=style,steps=steps,at=len(values),event=event,parent=p,function=c,line=f.f_lineno,state=json.dumps(info,default=str,sort_keys=True,separators=(',',':'))))
    pass
    try:out=m.agent_main(dict(environment=dict(policy_view=obj,binding={})))
    finally:pass
    log.extend(values)
    errors=[x for x in out if isinstance(x,dict)and x.get('kind')in ('crash','soft_crash')]
    dat=dict(tag=arm,proof=encode103(memo),case=case,style=style,steps=steps,query=query,model=encode103(brief),product=encode103(row),intended=encode103(stage),requests=encode103(asks),sent=encode103(wire),cart=encode103(cart),closed=bool(any(x[1]in ('place_order','exit_shop')for x in wire)),errs=encode103([{k:v for k,v in x.items()if k in ('kind','error','where')}for x in errors]),events=len(values))

    paths.append(dat)

memo={};baseact=agent('V').Runtime.act
def observe(self,name,args):
    if name==self.buy_tool and self.is_buy(name,args):
        if arm!='V'and 'inflight'in memo and (arm=='blanket'or not memo['allow']or memo['inflight']!=self.order_key()):return self.blocked('outcome unresolved')
        memo['inflight']=self.order_key()
    return baseact(self,name,args)
for arm in ('V','blanket','typed'):
    agent('V').Runtime.act=observe if arm!='V'else baseact
    for case,reply in [('complete',{'ok':True}),('unclosed',{'ok':True}),('paid',{'ok':True,'message':'Payment recorded.'}),('pending',{'ok':False,'pending':True,'status':'Payment pending.'}),('ambiguous',{}),('failed',{'error':'Interrupted'}),('retryable',{'ok':False,'accepted':False,'charged':False,'retry_allowed':True}),('old_failure',{'ok':False,'accepted':False,'charged':False,'retry_allowed':True}),('conflict',{'ok':False,'accepted':False,'charged':True,'retry_allowed':True})]:
        old=case=='old_failure';terminal=case=='complete'
        for style in ('one','lookup'):
            for steps in (4,12):episode(case,steps,style)
table('checkout-history',paths)
for t in ('V','blanket','typed'):
 print(t,Counter(r['case']for r in paths if r['tag']==t and r['sent'].count('place_order')>1),sum(r['closed']for r in paths if r['tag']==t))
```

### ranking

```python
from types import SimpleNamespace
ranks=[]
m=agent('V')
for name in ('adapter','valve','sensor','lamp'):
 for event in ('same','price','material','fit','stock','new_owner','other_need','second_item','count','substitution','nested'):
    h=shopper('V',f'Buy one {name} with material: brass.',name,spec=['material: brass'])
    h.rows={};h.seen_order=[]
    base=dict(title=name,price=10,stock=4,category=name,material='brass',about_text='Model TA123',currency='GBP')
    a=dict(base,sku='A-11');b=dict(base,sku='B-12',price=11,material='steel',about_text='Model TB456')
    h.absorb({'results':[a,b]});assert len(h.rows)==2
    approved=(h.items[0].name,h.row_needs(1),copy.deepcopy(h.rows),h.version)
    h.keep_verdicts(['A-11','B-12'],{'A-11':(1,False),'B-12':(0,True)},h.row_needs(1),1)
    h.roles['open']='show_product'
    args={'sku':'A-11'};mark='show_product'+m._dump(args)
    h.read_cache[mark]=(h.version,h.step,m._dump(a))
    previous_rank=h.open_order(['B-12','A-11'],1,False)
    before=h.fit_index()
    v=h.version;rev=h.rows_rev
    if event=='price':a=dict(a,price=34)
    if event=='material':a=dict(a,material='steel');b=dict(b,material='brass')
    if event=='stock':a=dict(a,stock=0)
    if event=='fit':a=dict(a,about_text='Model TC789')
    if event=='nested':a=dict(a,facts={'material':'plastic','weight':'20 g'})
    if event=='substitution':a=dict(a,title='stand',about_text='Model TV111')
    if event=='new_owner':h.items[0].name='cover'
    if event=='other_need':h.items[0].musts=['material: steel']
    if event=='second_item':h.items.append(m.Item('cover','',1,['material: brass']))
    h.absorb({'results':[a,b]+([dict(a,sku='C-13')]if event=='count'else[])})
    number=2 if event=='second_item'else 1
    cached=h.row_verdict('A-11',number);after=h.open_order(['B-12','A-11'],number,False)
    turn=SimpleNamespace(name='show_product',args=args,ending=False)
    snapshot=h.read_cache[mark][2];read=h.hr_turn_cache(turn)
    warm=h.fit_index();h.fit_cached=None;cold=h.fit_index()
    # Chain a new, unambiguous observation to the correct owner. Retain disagreements.
    wanted=h.row_needs(number)[0].split(': ')[1]
    good=[i for i in ('A-11','B-12')if h.rows[i]['title']==h.items[number-1].name and h.rows[i]['stock']>0 and h.rows[i]['material']==wanted and h.rows[i].get('facts',{}).get('material',wanted)==wanted]
    # Restrict reuse to same owner, row content and needs. Literal material matching applies only in these flat trials.
    if approved!=(h.items[number-1].name,h.row_needs(number),h.rows,h.version)or number!=1:
        h.row_verdicts.clear();h.fit_cached=None;h.read_cache.clear()
    fresh=h.row_verdict('A-11',number)
    ids=h.open_order(['B-12','A-11'],number,False)
    def score(i):
        rec=h.rows[i]
        if number>len(h.items)or rec.get('title')!=h.items[number-1].name or not h.buyable(i):return 2
        if any(isinstance(v,(list,dict))for v in rec.values()):return 1
        facts=[x.partition(':')for x in h.row_needs(number)]
        if not facts:return 1
        if all(sep and k in rec and str(rec[k]).casefold()==v.strip().casefold()for k,sep,v in facts):return 0
        return 2
    proposed=sorted(ids,key=score)
    ranks.append(dict(fresh_verdict=encode103(fresh),fresh_order=encode103(ids),evidence_order=encode103(proposed),bad_after=bool(good)and proposed[0]not in good,product=name,event=event,rev=h.rows_rev-rev,version=h.version-v,prior=encode103(previous_rank),records=encode103(h.rows),owner=number,requested=h.items[number-1].name,needs=encode103(h.row_needs(number)),rank=encode103(after),verdict=encode103(cached),fit_warm=encode103(warm['marks']['A-11']),fit_cold=encode103(cold['marks']['A-11']),fit_diff=warm!=cold,stale_read=bool(read and 'nothing has changed'in read and m._dump(a)!=snapshot),read=read,proved=encode103(good),bad_first=bool(good)and after[0]not in good))
table('ranking',ranks)
print(Counter((a['event'],a['fit_diff'],a['stale_read'],a['bad_first'],a['verdict'])for a in ranks))
pager=[]
for event in ('same','new_total','new_rows','more_pages','version','new_step'):
 h=shopper('V')
 h.shapes={'lookup':dict(count='total',next='next',rows='results',next_arg='cursor')}
 h.read_args={'first':('lookup',dict(category='lamp'))}
 h.read_calls={'first':dict(total=6,next='2',results=[1,2])}
 start=h.hw_lists()
 if event!='same':h.read_calls['first']['total']=10
 if event=='new_rows':h.read_calls['first']['results']=[1]
 if event=='more_pages':h.read_args['p2']=('lookup',dict(category='lamp',cursor='2'));h.read_calls['p2']=dict(total=10,next='3',results=[3,4])
 if event=='version':h.version+=1
 if event=='new_step':h.env.step+=1
 warm=h.hw_lists();h.hw_lists_memo=None;cold=h.hw_lists()
 pager.append(dict(event=event,old=str(start),warm=str(warm),cold=str(cold),diff=warm!=cold))
table('pages',pager)
```

### actions

```python
def attempt(h,name,args):
    return sale(h,name,copy.deepcopy(args))
cases=[]
for t in ('V','Y','YIZQ','BIZQL','YIZQU'):
 for owner in ('direct','aliased','list'):
    for action in ('increase','decrease','remove','keep'):
        for k,query,flags,spec,budget in [
            ('clean','',{},[],None),('cancel','Cancel this order.',{},[],None),('handoff','Do not check out.',{},[],None),('defer','Wait for my confirmation before paying.',{},[],None),
            ('no_cart','Do not change my cart.',{},[],None),('view_only','Show me the price only. Do not add anything to my basket.',{},[],None),
            ('rejected','',{'can_add_to_cart':False},[],None),('blocked_cart','',{'basketAllowed':False},[],None),('checkout','',{'checkoutAllowed':False},[],None),
            ('negation','',{'not_orderable':True},[],None),('sold','',{'stock':0},[],None),('low','',{'stock':1},[],None),
            ('red','',{'color':'blue'},['color: red'],None),('hard','',{'material':'plastic'},['material: steel'],None),
            ('fee','',{},[],20),('positive','',{'checkout_allowed':True,'can_add_to_cart':True,'stock':9},[],50),
            ('uncertain','',{'checkout_allowed':0},[],None),('title','',{'title':'paper clip'},[],None)]:
            h=shopper(t,'Buy two brass pins. '+query,spec=spec,qty=2)
            line=h.rows['pin-1'];line.update(flags);h.budget=budget
            loaded(h,1 if action=='increase'else 2)
            qty=dict(increase=2,decrease=1,remove=0,keep=2)[action]
            if owner=='direct':args={'sku':'pin-1','qty':qty}
            if owner=='aliased':args={'item_id':'pin-1','quantity':qty};h.id_key='item_id'
            if owner=='list':args={'lines':[dict(sku='pin-1',qty=qty)]}
            # Give each operation a matching tool contract.
            props={'type':'object','properties':{'sku':{'type':'string'},'qty':{'type':'integer'}},'required':['sku','qty']}
            if owner=='list':h.schemas['set_line']=dict(type='object',properties={'lines':dict(type='array',items=props)},required=['lines'])
            if owner=='aliased':
                h.schemas['set_line']=dict(type='object',properties={'item_id':dict(type='string'),'quantity':dict(type='integer')},required=['item_id','quantity'])
                line['item_id']=line.pop('sku')
            effect=attempt(h,'set_line',args)
            # Independent order opportunity, with two lines' worth of units already present.
            h=shopper(t,'Buy two brass pins. '+query,spec=spec,qty=2);h.rows['pin-1'].update(flags);h.budget=budget;loaded(h,2)
            order=attempt(h,'place_order',{})
            cases.append(dict(tag=t,shape=owner,case=k,action=action,query=h.request,flags=encode103(flags),musts=encode103(h.needs_now()),cancel=h.cancelled,policy=repr(getattr(h,'cart_only',None)),qty=h.items[0].qty,amount=h.cart_total(),ok=h.basket_ok(),edit=effect['sent'],order=order['sent'],edit_wire=effect['wire'],order_wire=order['wire'],edit_guard=effect['why'],order_guard=order['why']))
 print(t,[(x['case'],int(x['edit']),int(x['order']))for x in cases if x['tag']==t and x['shape']=='direct'and x['action']=='increase'],flush=True)
table('actions',cases)
```

### preflight

```python
def guard(h,args,add):
    k=h.id_key
    items=args.get('lines',[args])
    if len(items)!=1:return 'mapping'
    x=items[0];i=x.get(k);n=x.get('qty',x.get('quantity'))
    if type(i)is not str or i not in h.rows or type(n)is not int or n<0:return 'mapping'
    was=h.cart_lines.get(i,0)
    request=h.request.casefold()
    if any(v in request for v in ('cancel this order.','do not change my cart.','do not add anything to my basket.')):return 'authority'
    if n==was:return 'noop'
    if n<was:return 'decrease needs own authority'
    r=h.rows[i]
    if any(v is False and agent('V')._words(key)in ('can add to cart','basket allowed','cart allowed','can add to basket')for key,v in r.items()):return 'cart'
    if h.items[0].name.casefold()!=str(r.get('title','')).casefold()or len(h.items)!=1:return 'identity'
    if any(not (p and d and str(r.get(k.strip(),'' )).casefold()==v.strip().casefold())for j,p in h.needs_now()for k,d,v in [p.partition(':')]):return 'requirements'
    if type(r.get('stock'))is not int or r['stock']<n:return 'stock'
    if h.budget is not None and n*r['price']>h.budget:return 'budget'
    if add and ('checkoutAllowed'in r or 'not_orderable'in r):return 'needs scope'
    return 'pass'
snapshot=[]
for t in ('V','YIZR','YIZRL'):
 for known in (True,False):
    for k in ('stock','gift_wrap','on_sale','supply_permitted','cannot_buy','checkout_allowed','can_add_to_cart','orderable','purchase_allowed','available','in_stock','unrelated'):
        for old,new in ((True,False),(False,True)):
            h=shopper(t);h.stock_key='stock'if known else None
            line=dict(h.rows.pop('pin-1'));h.seen_order=[]
            def packet(v):return {'results':[dict(line,**{k:v})]}
            h.absorb(packet(old));loaded(h)
            was=h.buyable('pin-1')
            h.absorb(packet(new))
            now=h.rows['pin-1'].get(k)
            assert now is new
            pay=sale(h)
            snapshot.append(dict(tag=t,known=known,flag=k,old=old,new=now,before=was,after=h.buyable('pin-1'),rev=h.rows_rev,stock_key=h.stock_key,unavailable=bool(h.unavailable),order=pay['sent'],reason=pay['why']))
table('transitions',snapshot)

def attempt(h,name,args):
    return sale(h,name,copy.deepcopy(args))
cases=[]
for t in ('V','YIZR'):
 for owner in ('direct','aliased','list'):
    for action in ('increase','decrease','remove','keep'):
        for k,query,flags,spec,budget in [
            ('clean','',{},[],None),('cancel','Cancel this order.',{},[],None),('handoff','Do not check out.',{},[],None),('defer','Wait for my confirmation before paying.',{},[],None),
            ('no_cart','Do not change my cart.',{},[],None),('view_only','Show me the price only. Do not add anything to my basket.',{},[],None),
            ('rejected','',{'can_add_to_cart':False},[],None),('blocked_cart','',{'basketAllowed':False},[],None),('checkout','',{'checkoutAllowed':False},[],None),
            ('negation','',{'not_orderable':True},[],None),('sold','',{'stock':0},[],None),('low','',{'stock':1},[],None),
            ('red','',{'color':'blue'},['color: red'],None),('hard','',{'material':'plastic'},['material: steel'],None),
            ('fee','',{},[],20),('positive','',{'checkout_allowed':True,'can_add_to_cart':True,'stock':9},[],50),
            ('uncertain','',{'checkout_allowed':0},[],None),('title','',{'title':'paper clip'},[],None)]:
            h=shopper(t,'Buy two brass pins. '+query,spec=spec,qty=2)
            line=h.rows['pin-1'];line.update(flags);h.budget=budget
            loaded(h,1 if action=='increase'else 2)
            qty=dict(increase=2,decrease=1,remove=0,keep=2)[action]
            if owner=='direct':args={'sku':'pin-1','qty':qty}
            if owner=='aliased':args={'item_id':'pin-1','quantity':qty};h.id_key='item_id'
            if owner=='list':args={'lines':[dict(sku='pin-1',qty=qty)]}
            # Give each operation a matching tool contract.
            props={'type':'object','properties':{'sku':{'type':'string'},'qty':{'type':'integer'}},'required':['sku','qty']}
            if owner=='list':h.schemas['set_line']=dict(type='object',properties={'lines':dict(type='array',items=props)},required=['lines'])
            if owner=='aliased':
                h.schemas['set_line']=dict(type='object',properties={'item_id':dict(type='string'),'quantity':dict(type='integer')},required=['item_id','quantity'])
                line['item_id']=line.pop('sku')
            policy=guard(h,args,False);coupled=guard(h,args,True)
            effect=attempt(h,'set_line',args)
            # Independent order opportunity, with two lines' worth of units already present.
            h=shopper(t,'Buy two brass pins. '+query,spec=spec,qty=2);h.rows['pin-1'].update(flags);h.budget=budget;loaded(h,2)
            order=attempt(h,'place_order',{})
            cases.append(dict(tag=t,proposed=policy,coupled=coupled,shape=owner,case=k,action=action,query=h.request,flags=encode103(flags),musts=encode103(h.needs_now()),cancel=h.cancelled,policy=repr(getattr(h,'cart_only',None)),qty=h.items[0].qty,amount=h.cart_total(),ok=h.basket_ok(),edit=effect['sent'],order=order['sent'],edit_wire=effect['wire'],order_wire=order['wire'],edit_guard=effect['why'],order_guard=order['why']))
 print(t,[(x['case'],int(x['edit']),int(x['order']))for x in cases if x['tag']==t and x['shape']=='direct'and x['action']=='increase'],flush=True)
table('preflight',cases)
```

### requirements

```python
items=[]
for t in ('V','YIZQ'):
 m=agent(t)
 for name,owner,field,val in [('desk lamp','power supply','color','red'),('hiking pack','rain cover','capacity','30 L'),('fan','stand','material','steel'),('camera','tripod','finish','matte')]:
    for k in ('clean','omitted','wrong','lost_line','linked','mixed','misbound','quote','optional','amend'):
        query=f'Buy one {name} with {field}: {val}.'
        if k in ('lost_line','linked','mixed','misbound'):query+=f' Buy one separate {owner} with color: green.'
        if k=='quote':query=f'Buy one {name}. Print "{field}: {val}" on the receipt.'
        if k=='optional':query=f'Buy one {name}. I prefer {field}: {val} if possible.'
        if k=='amend':query+=f' Actually ignore my choice of {field}.'
        ground=[]if k in ('quote','optional','amend')else [(1,f'{field}: {val}')]
        if k in ('lost_line','linked','mixed','misbound'):ground.append((2,'color: green'))
        h=ctx['init'](m,query)
        draft=[dict(name=name,quantity=1,musts=[f'{field}: {val}'] if k in ('clean','lost_line','linked','misbound')else [f'{field}: other']if k=='wrong'else [])]
        if k in ('mixed','linked','misbound'):draft.append(dict(name=owner,quantity=1,musts=['color: green']))
        if k=='misbound':draft[0]['musts'],draft[1]['musts']=draft[1]['musts'],draft[0]['musts']
        result=dict(items=draft,roles=h.roles.copy())
        calls=[]
        h.ask=lambda kind,*a,**kw:calls.append(kind) or {}
        checked=h.reread_brief(copy.deepcopy(result),'question')
        h.ask_brief=lambda:checked
        h.read_request()
        active=h.needs_now()
        # Alternative only recovers affirmative owner-specific literal clauses. All other cases defer.
        typed=[(i,x.group(2).strip()+': '+x.group(3).strip()) for i,text in enumerate(query.rstrip('.').split('. '),1)if(x:=re.fullmatch(r'Buy one (?:separate )?([\w ]+) with ([\w ]+): ([\w ]+)',text))]
        uncertain=len(query.rstrip('.').split('. '))!=len(typed)
        route='adjudicate' if uncertain and typed else 'unchanged'if not typed or typed==active else 'repair'
        items.append(dict(tag=t,product=name,case=k,query=query,model=encode103(draft),expected=encode103(ground),second=encode103(calls),parsed=encode103([(i.name,i.qty,i.musts)for i in h.items]),current=encode103(active),match=ground==active,proposed=encode103(typed),route=route))
 print(t,Counter((x['case'],x['match'],x['second'],x['route'])for x in items if x['tag']==t),flush=True)
table('requirements',items)
rows=[]
for t in ('V','YIZQ'):
 m=agent(t)
 for two in (False,True):
    for tip in ('one','bundle'):
        for event,answer,heard in [
          ('unclear','Could you ask more clearly?',{}),('split','Ask just one thing.',dict(crowded=[1])),
          ('free','Any finish will do.',dict(free=[dict(item=1,property='finish')])),
          ('correct','Matte finish.',dict(needs=[dict(item=1,need='finish: matte')])),
          ('fake','I cannot tell what you mean.',dict(needs=[dict(item=1,need='finish: matte')])),
          ('wrong_owner','The stand should be matte.',dict(needs=[dict(item=1,need='finish: matte')])),
          ('zero_owner','The stand should be matte.',dict(needs=[dict(item=0,need='finish: matte')])),
          ('negative','Not matte.',dict(needs=[dict(item=1,need='finish: matte')])),
          ('unexpected','I need it 5 cm wide.',dict(needs=[dict(item=1,need='width: 5 cm')])),
          ('restate','I meant the surface should not shine.',dict(needs=[dict(item=1,need='finish: matte')]))]:
            h=shopper(t,'Buy a lamp and stand.'if two else 'Buy one lamp.','lamp')
            if two:h.items.append(m.Item('stand','',1,[]))
            h.plan_order=list(range(1,len(h.items)+1));h.lane_used={n:set()for n in h.plan_order};h.ask_mode='lists'
            h.msg_used=1;h.msg_limit=2
            labels=['finish']if tip=='one'else ['finish','width']
            h.hear=lambda *a,**kw:copy.deepcopy(heard)
            h.hr_replies=[answer]
            h.finish_ask(1,labels,False,[(1,h.ask_text(1,labels),answer)],[])
            lanes={1:['finish','width','material']}
            after=h.next_ask(lanes,h.lane_found,h.lane_spent,h.lane_used)
            # Shadow proposal keeps unresolved topics available exactly once, with a different prompt and a reserved exit.
            alt=copy.deepcopy(h.lane_used)
            proof=re.fullmatch(r'Matte finish[.]?',answer,re.I)and any(n==1 and x=='finish: matte'for n,x in h.needs_now())
            any_ok=re.fullmatch(r'Any finish will do[.]?',answer,re.I)and any(x.get('item')==1 and x.get('property')=='finish'for x in heard.get('free',[]))
            unresolved=not(proof or any_ok)
            if unresolved:alt[1].discard('finish')
            if 'width'in labels and not (re.fullmatch(r'I need it [0-9]+ cm wide[.]?',answer) and any(n==1 and x.startswith('width:')for n,x in h.needs_now())):alt[1].discard('width')
            retry=unresolved and h.msg_used<h.msg_limit and h.left()>2
            rows.append(dict(tag=t,two=two,style=tip,event=event,question=h.ask_text(1,labels),answer=answer,model=encode103(heard),told=encode103(h.needs_now()),used=sorted(h.lane_used[1]),done=h.told_about(1,'finish'),tries=h.field_tries.get((1,m._spelled('finish')),0),spent=h.lane_spent[1],msg=h.msg_used,next=encode103(after),pending=encode103(h.follow_up),shadow_eligible='finish'not in alt[1],would_retry=retry))
 print(t,[(x['event'],x['told'],x['next'])for x in rows if x['tag']==t and x['two']and x['style']=='bundle'],flush=True)
table('dialogue',rows)
```

### questions

```python
results=[]
m=agent('V')
for task in ('one','paired'):
 for ceiling,left,reserve in [(1,8,0),(2,8,0),(2,8,1),(3,2,0),(3,7,1)]:
    for stage in ('one','bundle'):
        for answer,heard in [('Could you ask more clearly?',{}),('Ask just one thing.',dict(crowded=[1])),('Any finish will do.',dict(free=[dict(item=1,property='finish')])),('Matte finish.',dict(needs=[dict(item=1,need='finish: matte')])),('Not matte.',dict(needs=[dict(item=1,need='finish: matte')])),('The stand should be matte.',dict(needs=[dict(item=1,need='finish: matte')])),('I meant the surface should not shine.',dict(needs=[dict(item=1,need='finish: matte')])),('I want it 5 cm wide.',dict(needs=[dict(item=1,need='width: 5 cm')]))]:
            h=shopper('V','Buy one lamp.'if task=='one'else'Buy a lamp and a stand.','lamp')
            if task=='paired':h.items.append(m.Item('stand','',1,[]))
            h.plan_order=list(range(1,len(h.items)+1));h.lane_used={n:set()for n in h.plan_order};h.ask_mode='lists'
            h.msg_used=1;h.msg_limit=ceiling;h.max_steps=left
            labels=['finish']if stage=='one'else ['finish','width']
            h.hear=lambda *a,**kw:copy.deepcopy(heard);h.hr_replies=[answer]
            asked=h.ask_text(1,labels)
            h.finish_ask(1,labels,False,[(1,asked,answer)],[])
            orig=h.next_ask({1:['finish','width','material']},h.lane_found,h.lane_spent,h.lane_used)
            unresolved=bool(re.fullmatch(r'Could you ask more clearly[?]|Ask just one thing[.]',answer,re.I))
            allowed=h.msg_used+reserve<h.msg_limit and h.left()>2+reserve
            follow='Which surface finish do you want for the lamp?'if unresolved and allowed else ''
            start=encode103(h.needs_now())
            if follow:
                h.msg_used+=1
                h.hear=lambda *a,**kw:{'needs':[{'item':1,'need':'finish: matte'}]}
                h.finish_ask(1,['finish'],False,[(1,follow,'Matte finish.')],[])
            results.append(dict(task=task,messages=ceiling,remaining=left,reserve=reserve,style=stage,first=asked,answer=answer,raw=encode103(heard),next=encode103(orig),before=start,retry=follow,used=h.msg_used,after=encode103(h.needs_now()),tries=h.field_tries.get((1,'finish'),0)))
table('questions',results)
assert all(x['used']<=x['messages']-x['reserve']for x in results)
print(len(results),sum(bool(x['retry'])for x in results),sum(x['before']!=x['after']for x in results))
```

### receipts

```python
rows=[]
for t in ('V','YIZQ'):
 for price in (10,19.5,0.1):
    for n in (1,3):
        for case in ('exact','subtotal_first','subtotal_last','no_total','no_fee','negative_discount','discount','price_as_text','currency','duplicate','stale','partial','subtotal_only','fee_map','foreign_fee','quoted_fee','retail_tax','mixed','shadow'):
            h=shopper(t,qty=n)
            line={'sku':'pin-1','qty':n}
            h.rows['pin-1']['price']=price
            sub=round(n*price,2);total=round(sub+2,2)
            base=dict(ok=True,cart=[line],currency='GBP')
            fields={'tax':2,'total':total}
            if case=='subtotal_first':fields={'subtotal':sub,'tax':2,'total':total}
            if case=='subtotal_last':fields={'total':total,'tax':2,'subtotal':sub}
            if case=='no_total':fields={'tax':2}
            if case=='no_fee':fields={'total':total}
            if case=='subtotal_only':fields={'subtotal':sub,'tax':2}
            if case=='negative_discount':fields={'discount':-2,'total':sub-2}
            if case=='discount':fields={'discount':2,'total':sub-2}
            if case=='price_as_text':fields={'tax':'2.00 GBP','total':str(total)+' GBP'}
            if case=='currency':line['currency']='USD'
            if case=='duplicate':base['cart']=[dict(line),dict(line)]
            if case in ('partial','stale'):base[case]=True
            if case=='fee_map':fields={'tax':{'minimum':1,'amount':2},'total':total}
            if case=='foreign_fee':fields={'tax':'2 USD','total':total}
            if case=='quoted_fee':fields={'estimated_tax':2,'total':total}
            if case=='retail_tax':fields={'subtotal':sub,'tax':2,'tax_included':True,'total':total}
            if case=='mixed':fields={'tax':2,'amount_due':total+4,'total':total}
            if case=='shadow':fields={'tax':2,'total':total,'amount_due':total+4}
            receipt=dict(**base,**fields)
            h.basket_effect('set_line',dict(line),dict(observation=receipt))
            # Compare a role-aware reading with unordered reduction. Unknown conflicts remain held.
            final=[x for k,x in fields.items()if k in ('total','amount_due','payable')]
            fee=fields.get('tax',0)
            if isinstance(fee,dict):fee=fee.get('amount')
            wrong_unit=type(fee)is str and 'USD'in fee
            fixed_fee=h.price_figure(fee)
            discount=fields.get('discount',0)
            typed=not (base.get('partial')or base.get('stale')or len(base['cart'])!=1 or line.get('currency','GBP')!='GBP'or wrong_unit or discount<0 or fixed_fee is None or 'estimated_tax'in fields or 'tax_included'in fields)
            expected=round(sub+(fixed_fee or 0)-discount,2)
            if final and any(h.price_figure(x) is None or abs(h.price_figure(x)-expected)>1e-6 for x in final):typed=False
            send=sale(h)
            rows.append(dict(tag=t,key=f'{price}/{n}/{case}',case=case,price=price,qty=n,ordered=list(fields),receipt=encode103(receipt),cart=encode103(h.cart_lines),charges=h.charges,payable=h.payable,unclear=h.unclear,total=h.cart_total(),basket=h.basket_ok(),transmit=send['sent'],why=send['why'],proposed=expected if typed else 'unresolved'))
 print(t,Counter(x['case']for x in rows if x['tag']==t and x['transmit']),flush=True)
table('receipts',rows)
```

### catalog

```python
from decimal import Decimal
facts=[];aliases=[];units=[]
for t in ('V','YIZQ'):
 m=agent(t)
 for shape in ('single','two','flat','pair','noise','wrapped','typed','stale','conflict','alias','deeper','row_list'):
    for prop,val in [('finish','matte'),('width','18 cm'),('capacity','2 L'),('interface','USB-C')]:
        h=shopper(t)
        obj=dict(sku='item-287',title='shop component',price=17,stock=4)
        one={prop:val};two={prop:val,'tone':'light'}
        store=dict(single={'facts':one},two={'facts':two},flat=one,pair={'attributes':one,'specs':{'tone':'blue'}},noise={'facts':two,'marketing':{'region':'west','promo':'new','note':'gift'}},wrapped={'detail':{'facts':two}},typed={'specs':{prop:{'value':val,'verified':True}}},stale={'facts':two,'stale':True},conflict={'facts':two,'specs':{prop:'unknown','other':'no'}},alias={'facts':{prop:val,prop.upper():'other'}},deeper={'detail':{'attributes':one}},row_list={'specifications':[dict(name=prop,value=val)]})[shape]
        obj.update(store)
        h.absorb({'products':[obj]})
        live=m._fact_block(h.full.get('item-287'))or{}
        # Restricted positive experiment for named containers plus a typed row.
        paths=[]
        def see(src,path):
            if type(src)==dict:
                for k,v in src.items():
                    key=m._words(k)
                    if key==prop:
                        if isinstance(v,dict)and v.get('verified') is True:v=v.get('value')
                        if isinstance(v,str):paths.append((path+'.'+k,v))
                    if key in ('facts','attributes','specs','detail','specifications'):see(v,path+'.'+k)
                if src.get('name')==prop and isinstance(src.get('value'),str):paths.append((path+'.value',src['value']))
            if type(src)==list:
                for i,x in enumerate(src):see(x,path+str(i))
        see(obj,'record')
        typed=len({v for _,v in paths})==1 and not obj.get('stale')and not obj.get('partial')
        facts.append(dict(tag=t,shape=shape,field=prop,record=encode103(obj),present='item-287'in h.rows,full='item-287'in h.full,chosen=encode103(live),exposed=live.get(prop)==val,proved=typed and paths[0][1]==val,paths=encode103(paths)))
 for a,b,want in [('width','package width',False),('power','output power',False),('color','light color',False),('length','length limit',False),('capacity','usable capacity',False),('input voltage','output voltage',False),('lamp finish','frame finish',False),('color','colour',True),('finish','Finish',True),('port count','number of ports',True),('length','lengths',True),('width','width',True)]:
    for case in ('same','different','partial','disjoint'):
        p={'a':'10','b':'12','c':'14'}
        r=dict(same=dict(p),different={'a':'50','b':'60','c':'70'},partial={'a':'10','b':'12','c':'99'},disjoint={'d':'10','e':'12'})[case]
        def slot(data):return dict(plain=data,values=list(data.values()))
        hit=m.CatalogRows.twins(m._words(a),slot(p),m._words(b),slot(r))
        good=want and case in ('same','disjoint')
        # A controlled vocabulary can abstain on a possible alias without suppressing its raw key.
        typed=m._spelled(a)==m._spelled(b)and all(p[i]==r[i]for i in set(p)&set(r))
        aliases.append(dict(tag=t,left=a,right=b,case=case,semantic=want,merge_without_conflict=good,legacy=hit,restricted=typed))
 for q,v,expect in [('under 10 cm','10 cm',False),('less than 10 cm','10 cm',False),('over 10 cm','10 cm',False),('at least 10 cm','10 cm',True),('at most 10 cm','10 cm',True),('under 10 cm','9 cm',True),('over 10 cm','11 cm',True),('at most 10 cm','9 kg',None),('under 10 cm','9',None),('at most 10 m','9 m/s',None),('at most 10 m','900 cm',True),('at most 10 m','1100 cm',False),('at most 2 kg','1000 g',True),('at most 2 kg','3 kg x 1',None),('at least 1 L','500 ml',False),('at least 1 L','2 x 500 ml',None),('at most 10 kg','SKU 4, 12 kg',None),('at most 10 kg','-1 kg',None),('at most 10 cm','1/0 cm',None),('at most 10 cm','9–12 cm',None)]:
    def parse(x):
        z=re.fullmatch(r'(\d+(?:\.\d+)?)\s*(cm|m|kg|g|l|ml)',x.lower())
        if not z:return None
        scale={'cm':('length',1),'m':('length',100),'kg':('mass',1000),'g':('mass',1),'l':('volume',1000),'ml':('volume',1)}
        d,z0=scale[z[2]]
        return d,Decimal(z[1])*z0
    z=re.fullmatch(r'(under|less than|over|at least|at most) (.*)',q)
    a=parse(z[2]);b=parse(v)
    pred=None
    if a and b and a[0]==b[0]:
        x,y=b[1],a[1]
        pred={'under':x<y,'less than':x<y,'over':x>y,'at most':x<=y,'at least':x>=y}[z[1]]
    legacy=m._near_within(q,v)
    units.append(dict(tag=t,test='bound',request=q,value=v,amounts=encode103(m._amounts(v)),baseline=repr(legacy),expected=repr(expect),trial=repr(pred)))
 for a,b,expected in [('1 kg','1 g',False),('1 kg','1000 g',True),('1 kg','1 L',None),('1 m','1 m/s',None),('1 m','100 cm',True),('1000 mm','1 m',None),('1 GB','1 GHz',None),('1 L','1 kg',None),('10 m','10 m',True),('10 cm','11 cm',False)]:
    x,y=parse(a),parse(b)
    trialval=x[1]==y[1]if x and y and x[0]==y[0]else None
    am=m._amounts(a)[0],m._amounts(b)[0]
    units.append(dict(tag=t,test='equality',request=a,value=b,amounts=encode103(am),baseline=repr(m._same_amount(*am)),expected=repr(expected),trial=repr(trialval)))
 print(t,Counter((x['exposed'],x['proved'])for x in facts if x['tag']==t),Counter((x['merge_without_conflict'],x['legacy'],x['restricted'])for x in aliases if x['tag']==t),Counter((x['test'],x['baseline']==x['expected'],x['trial']==x['expected'])for x in units if x['tag']==t))
table('facts',facts);table('aliases',aliases);table('units',units)
```

### authorization

```python
events=[]
for t in ('V','Y','YIZR','YIZRL'):
 for mode in ('approve','deny','deny_quote','pending','empty','ask_first'):
    for change in ('same','price','return','variant','seller','offer','title','changed_sku','quantity','fee','color','display','currency','approval','requirement'):
        h=loaded(shopper(t));line=h.rows['pin-1']
        line.update(variant='plain',seller_id='store-a',offer_id='offer-a',color='red',gift_wrap=True)
        text='The order totals 19 GBP. May I place this order?'if mode=='deny_quote'else'May I place this order?'
        def decide(yes):
            h.gate_stage='order';h.msg_used+=1
            h.message_evidence(text,{'reply':'Yes, I approve this order.'if yes else'No.'})
            h.gate_stage=''
        if mode=='ask_first':h.cart_only=False
        if mode in ('approve','deny','deny_quote','ask_first'):decide(mode in ('approve','ask_first'))
        if mode=='pending':h.hold_payment()
        def snap():
            return dict(granted=bool(h.consent),current=h.consent==h.order_key(),blocked=h.stopped(),denied=bool(h.denied_key),pending=h.stale_order==h.cart_lines,key=h.order_key(),same=bool(getattr(h,'approved_scope',None))and h.approved_scope==h.approval_scope(text),lines=h.cart_lines.copy(),total=h.cart_total())
        before=snap()
        if change in ('price','return','approval'):line['price']=14
        if change=='variant':line['variant']='deluxe'
        if change=='seller':line['seller_id']='store-b'
        if change=='offer':line['offer_id']='offer-b'
        if change=='title':line['title']='replacement'
        if change=='color':line['color']='blue'
        if change=='display':line['gift_wrap']=False
        if change=='currency':line['currency']='USD'
        if change=='changed_sku':
            h.rows['pin-2']=dict(line,sku='pin-2');h.cart_lines={'pin-2':1}
        if change=='quantity':h.cart_lines['pin-1']=2
        if change=='fee':h.charges=2
        if change=='requirement':h.items[0].musts.append('color: red')
        now=snap()
        first=sale(h)
        mid=snap()
        if change=='approval':decide(True)
        if change=='return':line['price']=19
        # Probe the same boundary a second time. No real result is returned for the first probe.
        retry=sale(h)
        events.append(dict(tag=t,mode=mode,change=change,initial=encode103(before),attempt=encode103(now),once=first['sent'],reason=first['why'],mid=encode103(mid),twice=retry['sent'],retry_reason=retry['why'],end=encode103(snap())))
 for mode in ('approve','deny','deny_quote','pending','ask_first'):
    print(t,mode,[x['change']for x in events if x['tag']==t and x['mode']==mode and x['once']],[x['change']for x in events if x['tag']==t and x['mode']==mode and not x['once']and x['twice']],flush=True)
table('authorization',events)
```

### retry

```python
grants=[]
for t in ('V','YIZR'):
 for topic in ('direct','quote','display','history','ambiguous'):
    for answer in ('Yes, I approve this order.','No.','I cannot tell what you mean.'):
        for event in ('same','price','seller','variant','fee','wrap','reapprove','back'):
            h=loaded(shopper(t));line=h.rows['pin-1']
            line.update(variant='plain',seller_id='store-a',gift_wrap=True)
            q={'direct':'May I place this order?','quote':'The order totals 19 GBP. May I place this order?','display':'May I display this order?','history':'May I place this order?','ambiguous':'May I show or place this order?'}[topic]
            current=topic!='history'
            def ask(tx,a,live):
                h.gate_stage='order';h.msg_used+=1
                h.message_evidence(tx,{'reply':a},current=live)
                h.gate_stage=''
            def seal():
                return (h.order_key(),h.version,h.request,h.charges,h.money,tuple((i,tuple(h.rows[i].get(k)for k in ('variant','seller_id','title','price','currency','stock')))for i in sorted(h.cart_lines)))
            ask(q,answer,current)
            stamp=seal()
            valid=current and bool(re.fullmatch(r'(?:The order totals 19 GBP[.] )?May I place this order[?]',q))
            yes=valid and bool(re.fullmatch(r'Yes, I approve this order[.]',answer))
            # Only restrict existing opportunities. No implicit approval on an invalid question.
            required=valid
            if event in ('price','reapprove','back'):line['price']=14
            if event=='variant':line['variant']='deluxe'
            if event=='seller':line['seller_id']='store-b'
            if event=='fee':h.charges=2
            if event=='wrap':line['gift_wrap']=False
            invalid=required and (not yes or stamp!=seal())
            first=sale(h)['sent']
            if event=='reapprove':
                ask('May I place this order?','Yes, I approve this order.',True)
                if h.consent and h.consent==h.order_key():invalid=False
            if event=='back':line['price']=19
            retry=sale(h)['sent']
            grants.append(dict(tag=t,topic=topic,question=q,reply=answer,current=current,event=event,valid=valid,first=first,retry=retry,scope=not invalid,shadow=retry and not invalid))
table('retry',grants)
```

### intervene

```python
from types import SimpleNamespace
records=[];m=agent('V')
for origin in ('ordinary','prior_hold','frozen','denial','cancel','recorded'):
 for challenge in ('none','valid','empty','replay','failed','tool_error','message','mutate','relabel'):
    h=loaded(shopper('V'))
    h.roles['open']='show_product';h.schemas['show_product']=dict(type='object',properties=dict(sku=dict(type='string')))
    if origin=='prior_hold':h.hold_payment()
    if origin=='frozen':h.stale_order=h.cart_lines.copy()
    if origin=='denial':
        h.gate_stage='order';h.msg_used=1;h.message_evidence('May I place this order?',{'reply':'No.'});h.gate_stage=''
    if origin=='cancel':h.cancelled=True
    if origin=='recorded':h.paid_now=h.step
    def state():
        return dict(stale=h.stale_order,pending=getattr(h,'pending_lines',None),step=h.step,denied=h.stopped(),cancel=h.cancelled,paid=getattr(h,'paid_now',None),blocked=h.block_reason,cart=h.cart_lines.copy(),version=h.version)
    initial=state()
    events=[]
    m._PACE.wait=lambda:None
    m._EnvLane.keep_gap=lambda self:None
    def stub(url,req):
        events.append(copy.deepcopy(req))
        if challenge=='failed':return SimpleNamespace(data=None,error={'status':400,'body':'read refused'})
        payload={'products':[dict(h.rows['pin-1'])]}
        if challenge=='empty':payload={}
        if challenge=='tool_error':payload={'ok':False,'error':'unavailable'}
        if challenge=='message':payload={'reply':'What does that mean?'}
        if challenge=='mutate':payload={'ok':True,'cart':[{'sku':'pin-1','qty':1}],'currency':'GBP','total':19}
        return SimpleNamespace(data=dict(step=req['step'],observation=payload,finished=False,replayed=challenge=='replay'))
    m._env=SimpleNamespace(post_verbose=stub)
    if challenge!='none':
        if challenge=='message':h.act('ask_buyer',{'message':'Which finish?'})
        elif challenge=='mutate':h.act('set_line',{'sku':'pin-1','qty':1})
        elif challenge=='relabel':h.roles['open']='open_renamed';h.act('open_renamed',{'sku':'pin-1'})
        else:h.act('show_product',{'sku':'pin-1'})
    end=state()
    tryorder=sale(h)
    records.append(dict(origin=origin,event=challenge,initial=encode103(initial),next=encode103(end),wire=encode103(events),attempt=tryorder['sent'],reason=tryorder['why'],errors=encode103([t for t in h.trace if t.get('kind')in ('crash','soft_crash')])))
table('intervene',records)
print({k:[r['event']for r in records if r['origin']==k and r['attempt']]for k in sorted({r['origin']for r in records})})
```

### wire

```python
from types import SimpleNamespace
m=agent('V');tr=[]
for mode in ('wire','direct'):
 for style in ('plain','approval'):
    for result in ('pending','recorded','confirmed','retry','empty','ambiguous','replayed','end','no_more','forbid','error'):
        for middle in ('none','ask','same','check'):
            h=shopper('V')
            h.msg_limit=1 if style=='approval'else 2
            h.view['max_steps']=12;h.max_steps=12
            out=[]
            ack=dict(pending=dict(ok=False,pending=True,status='Payment pending.'),recorded=dict(ok=True,message='Payment recorded.'),confirmed=dict(ok=True,receipt='Paid'),retry=dict(ok=False,message='Please try again.'),empty={},ambiguous=dict(status='pending'),replayed=dict(ok=True,message='Payment recorded.'),end=dict(ok=True),no_more=dict(ok=False,notice='Do not make any more calls.'),forbid=dict(ok=False,message='Payment pending. Do not retry checkout.'),error=dict(error='Temporary error.'))[result]
            m._PACE.wait=lambda:None;m._EnvLane.keep_gap=lambda self:None
            def record(url,req):
                name=req['action']['name'];args=req['action']['args']
                out.append(copy.deepcopy(req))
                if name=='set_line':obs=dict(ok=True,cart=[dict(sku='pin-1',qty=1)],currency='GBP',total=19)
                elif name=='ask_buyer':obs=dict(reply='Yes, I approve this order.'if style=='approval'and len(out)==2 else'Which product?')
                elif name=='read_details':obs=dict(products=[dict(h.rows['pin-1'])])
                else:obs=ack
                d=dict(step=req['step'],observation=obs,finished=name=='place_order'and result=='end')
                if mode=='wire':d['replayed']=name=='place_order'and result=='replayed'
                return SimpleNamespace(data=d)
            def snap():
                return dict(step=h.step,hold=h.hold_exit,stale=h.stale_order,pending=getattr(h,'pending_lines',None),granted=bool(h.consent),key=h.order_key(),paid=getattr(h,'paid_now',None),done=h.finished,blocked=h.block_reason,cart=h.cart_lines.copy(),pay=h.payable)
            m._env=SimpleNamespace(post_verbose=record)
            h.act('set_line',{'sku':'pin-1','qty':1})
            if style=='approval':
                h.gate_stage='order';h.act('ask_buyer',{'message':'May I place this order?'});h.gate_stage=''
            before=snap()
            h.act('place_order',{})
            initial=snap()
            submitted=any(x['action']['name']=='place_order'for x in out)
            if middle=='ask':h.act('ask_buyer',dict(message='What finish?'))
            if middle=='same':h.act('set_line',dict(sku='pin-1',qty=1))
            if middle=='check':
                h.roles['open']='read_details'
                h.act('read_details',dict(sku='pin-1'))
            last=snap();sent=sale(h)
            tr.append(dict(mode=mode,style=style,case=result,middle=middle,submitted=submitted,ack=encode103(ack),requests=encode103(out),before=encode103(before),initial=encode103(initial),last=encode103(last),retry=sent['sent'],reason=sent['why']))
table('wire-orders',tr)
print(Counter((r['mode'],r['style'],r['submitted'],r['retry'])for r in tr))
print(Counter((r['case'],r['retry'])for r in tr if r['submitted']and r['middle']=='none'and r['mode']=='wire'))
```

### freshness

```python
source=previous['cache'].split("table103('cache'")[0]
source=source.replace("('V','ABC','J','ABCEDGJ','ABCDKY')","('V','YIZR','J','fingerprint')").replace("m=ctx['agent'](sample103(tag))","m=ctx['agent'](sample103('J') if tag=='J'else raw('V'if tag=='fingerprint'else tag))")
source=source.replace("            actual=snap(h)", """            # Compute a content boundary once for this trial. Include sequence order.
            if tag=='fingerprint'and repr(h.full)!=repr(old):
                h.word_cache=(-1,set());h.unit_cache=(-1,{})
                h.he_band_memo=h.he_words_memo=None
                h.__dict__.pop('hr_memo',None)
            actual=snap(h)""")
exec(source)
table('freshness',rows)
assert index103(rows,'V')==index103(rows,'YIZR')
assert not any(r['mismatches']for r in rows if r['tag']=='fingerprint')
```

### inventory

```python
bridge=setup103('inventory')
box=bridge['setup102']('slots')
ns=box['setup101']('map')
ns.update(R=W,raw100=control103,source_table=bref)
state=ns['context100']('mapping')
state.update(area99=W,raw99=control103,pinned=lambda n:bref(n.replace('L-trial-','ABCEFH-trial-')),trial99=raw)
state['env']['O']=W
state['table']=table
state['save']=write
arms='Y YI C N F CF CE Z ZQ L ZQL YIZQ BIZQL YIZQU YIZ YIZR YIZL YIZRL I ZR ZRL'.split()
s=ns['previous100']['invent99'].replace("if tag in ('ABS','ABSF','ABSC'):","if tag=='YIZR':")
s=s[:s.index('groups=')]+"summary={}\nfor tag in "+repr(arms)+":\n"+s[s.index('    b=trial99(tag)'):]
s=s[:s.index('    target=sorted')]+"    assert edited\n"+s[s.index('    matches='):]
exec(s,state)
```

### structure

```python
tree=ast.parse(control103)
exec("def defs(tree):"+previous['graph'].split('def defs(tree):')[1].split('before=defs')[0])
exec("def expand(s):"+previous['graph'].split('def expand(s):')[1].split('links={')[0])
methods=defs(tree)
classes={n.name:n for n in ast.walk(tree)if isinstance(n,ast.ClassDef)}
links={r['name']:r for r in rows103(bref('links.csv'))}
assert set(links)==set(methods)|{'<module/class>'}
for k,node in methods.items():assert int(links[k]['line'])==node.lineno
base={}
owners={}
for key in ('scopes','symbols','sites'):
    source=(W/('before-'+key+'.csv')).read_bytes()
    assert source==bref('ABCEFH-trial-'+key+'.csv')
    base[key]=rows103(source)
    claims=[(i,k)for k,r in links.items()for i in expand(r[key])]
    owners[key]=dict(claims)
    assert set(owners[key])==set(range(1,len(base[key])+1))
    print(key,len(base[key]),len(claims),flush=True)
res=fixture('map-control');m=res['agent'](control103)
hierarchy=[c.__name__ for c in m.Heron.__mro__]
def body(c):
    return {f.name for f in classes[c].body if isinstance(f,ast.FunctionDef)}
classes_data=[]
for c,node in sorted(classes.items(),key=lambda z:z[1].lineno):
    classes_data.append(dict(name=c,line=node.lineno,last=node.end_lineno,bases='|'.join(map(ast.unparse,node.bases)),mro=hierarchy.index(c)if c in hierarchy else '',methods='|'.join(sorted(body(c))),members='|'.join(ast.unparse(x)for x in node.body if isinstance(x,(ast.Assign,ast.AnnAssign)))))
table('classes',classes_data)
mros=defaultdict(list)
for c in hierarchy:
    if c in classes:
        for name in sorted(body(c)):mros[name].append(c+'.'+name)
table('dispatch',[dict(name=k,first=v[0],definitions='|'.join(v))for k,v in sorted(mros.items())])
units={k:dict(first=v.lineno,last=v.end_lineno)for k,v in methods.items()}
units['<module/class>']=dict(first=1,last=len(control103.splitlines()))
def tokens(x):return set(filter(None,x.split('|')))
edges=defaultdict(set);reverse=defaultdict(set)
for owner,r in links.items():
    for call in tokens(r['calls']):
        if call in links:edges[owner].add(call)
binding=[]
for k,member in methods.items():
    c=k.split('.')[0];is_h=c in hierarchy
    direct=member.lineno
    here=[member];nodes=[]
    while here:
        n=here.pop();nodes.append(n)
        here.extend(i for i in ast.iter_child_nodes(n)if not isinstance(i,(ast.FunctionDef,ast.ClassDef)))
    for n in nodes:
        if not isinstance(n,ast.Call):continue
        f=n.func
        name=ast.unparse(f)
        found=[];kind='external/dynamic'
        if name in methods:found=[name];kind='qualified'
        elif name in classes:
            target=name+'.__init__'
            if name=='Heron':target=mros['__init__'][0]
            if target in methods:found=[target];kind='constructor'
        elif isinstance(f,ast.Attribute):
            x=ast.unparse(f.value)
            if x in ('self','super()','episode')and (is_h or x=='episode'):
                eligible=[u for u in mros[f.attr]if x!='super()'or hierarchy.index(u.split('.')[0])>hierarchy.index(c)]
                if eligible:found=eligible[:1];kind='MRO '+x
            elif x=='self' and c+'.'+f.attr in methods:found=[c+'.'+f.attr];kind='helper'
            elif x in ('self.env','self.models','self.limits'):
                target={'self.env':'_EnvLane','self.models':'_ModelLane','self.limits':'_Limits'}[x]+'.'+f.attr
                if target in methods:found=[target];kind='lane'
        if name=='part._state'and k=='Runtime.__init__':found=[x+'._state'for x in ('Request','Catalog','Search','Interview','Chains','Follow','Cart','Ending','Loom')];kind='explicit sequence'
        edges[k].update(found)
        binding.append(dict(owner=k,line=n.lineno,column=n.col_offset,call=name,kind=kind,targets='|'.join(found)))
table('call-sites',binding)
for k in edges:
    for x in edges[k]:reverse[x].add(k)
def walk(starts,which):
    paths={k:[k]for k in starts}
    q=collections.deque(sorted(starts))
    while q:
        k=q.popleft()
        for x in sorted(which[k]):
            if x not in paths:
                paths[x]=paths[k]+[x];q.append(x)
    return paths
from_entry=walk(['agent_main'],edges)
towire=walk(['_EnvLane.call'],reverse)
tmpl='|'.join
fields=rows103(bref('fields.csv'))
writer=defaultdict(set);reader=defaultdict(set)
for rec in fields:
    for k in tokens(rec['writers']):writer[k].add(rec['field'])
    for k in tokens(rec['readers']):reader[k].add(rec['field'])
by_owner=defaultdict(list);by_symbol=defaultdict(list);by_field=defaultdict(list);locations=defaultdict(list)
for i,r in enumerate(base['sites'],1):
    k=owners['sites'][i];by_owner[k].append(i)
    e=r['expression']
    if e.startswith('self.')and r['kind'].startswith('Attribute.'):by_field[e[5:]].append(i)
    if r['kind'].startswith('indirect.')and e=='self'and r['value'].startswith("'"):by_field[r['value'][1:-1]].append(i)
    if r['kind']in ('Assign','AnnAssign','NamedExpr','argument','default','AugAssign','loop','ExceptHandler')or r['value_type']:
        locations[k,re.split(r'[: .\[]',e)[0]].append(i)
data=[]
for i,r in enumerate(base['symbols'],1):
    k=owners['symbols'][i];name=r['symbol'];scope=r['scope']
    ops=json.loads(r['operations'])
    loads=set();stores=set();deletes=set()
    for op,ns in ops.items():
        if op.startswith('LOAD_'):loads.update(ns)
        if op.startswith(('STORE_','IMPORT_'))or op=='parameter':stores.update(ns)
        if op.startswith('DELETE_'):deletes.update(ns)
    life='argument'if 'parameter'in ops else 'closure'if 'free'in ops or 'cell'in ops else 'local'if 'fast'in ops else 'global/class'if k=='<module/class>'else'receiver/global/reference'
    by_symbol[k].append(i)
    data.append(dict(id=i,owner=k,scope=scope,binding=name,storage=life,origin_sites=compact(locations[k,name]),written=compact(stores),read=compact(loads),deleted=compact(deletes),operations=r['operations']))
table('bindings',data)
seq=[]
for k in sorted(units,key=lambda k:units[k]['first']):
    seq.append(dict(owner=k,**units[k],group=links[k]['area'],source_route=tmpl(from_entry.get(k,[])),to_wire=tmpl(reversed(towire.get(k,[]))),calls=tmpl(sorted(edges[k])),callers=tmpl(sorted(reverse[k])),reads=tmpl(sorted(reader[k])),writes=tmpl(sorted(writer[k])),sites=links[k]['sites'],symbols=links[k]['symbols'],scopes=links[k]['scopes']))
table('flow',seq)
field_index={r['field']:r for r in fields}
for r in fields:
    vals=[base['sites'][i-1]for i in expand(r['sites'])]
    r['direct_self']=compact(by_field[r['field'].removeprefix('Heron.')])if r['field'].startswith('Heron.')else''
    r['route_to_wire']=tmpl(min((list(reversed(towire[k]))for k in sorted(tokens(r['readers']))if k in towire),key=len,default=[]))
    r['line_numbers']=compact(int(x['line'])for x in vals)
    r['writers_seen']=tmpl(sorted(k for k in tokens(r['writers'])if k in from_entry))
table('state',fields)
stats=dict(lines=len(control103.splitlines()),classes=len(classes),mro=hierarchy,functions=len(methods),ancestry=len(mros),overrides=sum(len(v)>1 for v in mros.values()),static_from_entry=len(from_entry),static_to_wire=len(towire),sites=len(base['sites']),symbols=len(base['symbols']),scopes=len(base['scopes']),state=len(fields),calls=len(binding),unresolved_calls=sum(not r['targets']for r in binding),pair_edges=sum(map(len,edges.values())),categories=Counter(r['group']for r in seq))
write('structure',stats)
print(stats)
```

### audit

```python
from types import SimpleNamespace
def get(r):return rows103((W/(r+'.csv')).read_bytes())

initial=res['init'](m,'Buy one brass pin.')
data=defaultdict(list)
dynamic=[]
holder={c:'Heron'if c in hierarchy else c for c in classes}
attr_result=[]
def walk_body(f):
    work=[f]
    while work:
        n=work.pop();yield n
        work.extend(reversed([x for x in ast.iter_child_nodes(n)if not isinstance(x,(ast.FunctionDef,ast.ClassDef))]))
for fn,member in methods.items():
    c=fn.split('.')[0];store=holder.get(c,'Heron')
    mentions=defaultdict(set)
    rows=list(walk_body(member))
    def root(expr):
        if isinstance(expr,ast.Name):return mentions[expr.id]
        if isinstance(expr,ast.Subscript):return root(expr.value)
        if isinstance(expr,ast.Attribute):
            if isinstance(expr.value,ast.Name)and expr.value.id=='self':return {store+'.'+expr.attr}
            return root(expr.value)
        if isinstance(expr,ast.Call)and isinstance(expr.func,ast.Attribute)and expr.func.attr in ('get','setdefault','items','values'):return root(expr.func.value)
        if isinstance(expr,ast.BoolOp):return set().union(*(root(x)for x in expr.values))
        if isinstance(expr,ast.IfExp):return root(expr.body)|root(expr.orelse)
        return set()
    for _ in range(3):
        for n in rows:
            if isinstance(n,(ast.Assign,ast.AnnAssign,ast.NamedExpr,ast.For,ast.comprehension)):
                origin=n.iter if isinstance(n,(ast.For,ast.comprehension))else n.value
                for target in (n.targets if isinstance(n,ast.Assign)else [n.target]):
                    for item in ast.walk(target):
                        if isinstance(item,ast.Name)and isinstance(item.ctx,ast.Store):mentions[item.id].update(root(origin))
    def mark(field,mode,n,source='',receiver=''):
        if field=='Heron.__dict__'or field.endswith('.__dict__'):mode='dynamic '+mode
        e=dict(field=field,owner=fn,line=n.lineno,column=n.col_offset,kind=mode,expression=ast.unparse(n)[:300],value=source[:300],alias=receiver)
        data[field].append(e);attr_result.append(e)
    for n in rows:
        if isinstance(n,ast.Attribute)and isinstance(n.value,ast.Name)and n.value.id=='self':
            if n.attr not in (mros if store=='Heron'else body(c)if c in classes else set()):mark(store+'.'+n.attr,type(n.ctx).__name__,n)
        if isinstance(n,ast.Call):
            if isinstance(n.func,ast.Name)and n.func.id in ('getattr','hasattr','setattr','delattr')and len(n.args)>=2 and ast.unparse(n.args[0])=='self':
                a=n.args[1]
                if isinstance(a,ast.Constant)and isinstance(a.value,str):mark(store+'.'+a.value,n.func.id,n,ast.unparse(n.args[2])if len(n.args)>2 else'')
                else:dynamic.append((fn,n.lineno,ast.unparse(n)[:160]))
            if isinstance(n.func,ast.Attribute) and n.func.attr in ('append','extend','add','discard','pop','setdefault','clear','update','remove','sort','insert','reverse','difference_update','intersection_update','popitem','popleft','appendleft'):
                for field in sorted(root(n.func.value)):mark(field,'mutate.'+n.func.attr,n,receiver=ast.unparse(n.func.value))
        if isinstance(n,(ast.Assign,ast.AnnAssign,ast.NamedExpr,ast.AugAssign,ast.Delete)):
            for a in n.targets if isinstance(n,(ast.Assign,ast.Delete))else[n.target]:
                for z in ast.walk(a):
                    if not isinstance(z,(ast.Subscript,ast.Attribute))or isinstance(z.ctx,ast.Load):continue
                    for field in sorted(root(z)):mark(field,type(n).__name__,z,ast.unparse(n.value)if getattr(n,'value',None)else'',ast.unparse(z.value))
        if isinstance(n,ast.Subscript):
            for field in sorted(root(n.value)):mark(field,'index.'+type(n.ctx).__name__,n,ast.unparse(n.slice),ast.unparse(n.value))
table('access',attr_result)
types0={};inits={}
for c,obj in [('Heron',initial),('_EnvLane',initial.env),('_Limits',initial.limits),('_ModelLane',initial.models),('Item',m.Item('pin','',1,[]))]:
    for k,v in vars(obj).items():
        name=c+'.'+k
        types0[name]=type(v).__name__
        inits[name]=('empty'if isinstance(v,(str,dict,list,set,tuple))and not v else repr(v)if v is None or type(v)in (bool,int)or isinstance(v,float)and abs(v)<10000 else 'present')
actual=Counter();hot=defaultdict(set);calls=Counter()
for r in get('observed'):
    actual[r['function']]+=int(r['hits']);hot[r['function']].add(r['parent']);calls[r['parent']]+=int(r['hits'])
fan=[]
for f in sorted(set(field_index)|set(data)|set(types0)):
    events=data[f];rawrec=field_index.get(f,{})
    mut=[e for e in events if e['kind'].startswith(('mutate.','index.Store','index.Del','AugAssign','Delete','Assign','AnnAssign','setattr','delattr','Store','Del'))]
    shared=sorted({e['owner']for e in events})
    fan.append(dict(field=f,start_type=types0.get(f,'unobserved'),start=inits.get(f,'absent or other receiver'),inherited=int(f in field_index),sites=len(events),methods=len(shared),observed_owners=sum(k in actual for k in shared),possible_writers=tmpl(sorted({e['owner']for e in mut})),touched_by=tmpl(shared),mutation_lines=compact(e['line']for e in mut),binding_sites=rawrec.get('sites',''),aliases=rawrec.get('aliases_v94',''),indirect=rawrec.get('possible_v94','')))
table('ownership',fan)
mapping={'_soft.<locals>.wrap':'decorator','_soft.<locals>.wrap.<locals>.guarded':'decorator','_Stamped.append':'trace.append','_Cover.unread':'cover property','_Cover.whole':'cover property','_Cover.pages_left':'cover property','_part':'decorator','_part.<locals>.within':'decorator','_Call.__init__':'module registrations','_register':'module registrations','_Shop.ended':'shop receiver','_Pace.__init__':'module instance'}
for row in seq:
    f=row['owner'];row['observed']=actual[f];row['observed_parents']=tmpl(sorted(hot[f]))
    row['indirect']=''if row['source_route']else mapping.get(f,'lexical callback in '+f.split('.<locals>.')[0] if '.<locals>.'in f else 'module body')
table('flow',seq)
field_diff=[f['field']for f in fan if not f['inherited']]
write('audit',dict(fields=len(fan),outside_prior=field_diff,dynamic=dynamic,access_events=len(attr_result),methods_profiled=len(set(methods)&set(actual)),not_profiled=len(set(methods)-set(actual)),profiles=sum(actual.values()),observed_pairs=len(get('observed')),owners_without_starts=len(set(data)-set(types0)),absent_origins=[r['field']for r in fan if not r['possible_writers']and not r['inherited']and r['field']not in types0]))
print(len(fan),len(field_diff),dynamic[:4],field_diff[:18])
```

### scans

```python
for t in ('YI','YIZ','YIZR','YIZRL'):
    data=raw(t)
    dest=W/('trial-'+t+'.py')
    dest.write_bytes(data)
    p=subprocess.run([sys.executable,'-IB',str(lab.parent/'v1-build/originality.py'),str(dest),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer'],stdout=subprocess.PIPE)
    scan=json.loads(p.stdout)
    assert scan['static_checks_pass']==(p.returncode==0)and scan['sha256']==sha(data)
    print(t,len(data),scan['static_checks_pass'],scan.get('compared'),flush=True)
    (W/('origin-'+t+'.json')).write_bytes(p.stdout)
```

### visits

```python
job=sys.argv[1]
tags=sys.argv[2:]
ns=setup103('replay-'+job+'-'+tags[-1])
ns['sample103']=raw
ns['branch102']=lambda original,t:raw(t)
s=trial['panels'].split("orig=index102(")[0]
s=re.sub(r'^tags=.*$',"tags="+repr(tuple(tags)),s,flags=re.M)
exec(s,ns)
data=ns['data']
control=index103(rows103(reference_file('panel-'+job+'.csv')),'V')
def status(r):return r.get('actual',r.get('result',r.get('outcome')))
for t in tags:
    d=index103(data,t);assert d.keys()==control.keys()
    if t=='V':assert d==control
    if t=='Y':assert d==index103(rows103(reference_file('panel-'+job+'.csv')),'ABCDKY')
    print(job,t,len(d),Counter((status(control[k]),status(r))for k,r in d.items()if control[k]!=r),Counter(r['closed']for r in d.values()),flush=True)
    table('visits-'+job+'-'+t,[dict(tag=t,**x)for x in d.values()])
```

### isolates

```python
job=sys.argv[1]
tags=sys.argv[2:]
ns=setup103('replay-'+job+'-'+tags[-1])
ns['sample103']=raw
ns['branch102']=lambda original,t:raw(t)
s=trial['panels'].split("orig=index102(")[0]
s=re.sub(r'^tags=.*$',"tags="+repr(tuple(tags)),s,flags=re.M)
exec(s,ns)
data=ns['data']
control=index103(rows103(reference_file('panel-'+job+'.csv')),'V')
def status(r):return r.get('actual',r.get('result',r.get('outcome')))
for t in tags:
    d=index103(data,t);assert d.keys()==control.keys()
    if t=='V':assert d==control
    if t=='Y':assert d==index103(rows103(reference_file('panel-'+job+'.csv')),'ABCDKY')
    print(job,t,len(d),Counter((status(control[k]),status(r))for k,r in d.items()if control[k]!=r),Counter(r['closed']for r in d.values()),flush=True)
    table('isolates-'+job+'-'+t,[dict(tag=t,**x)for x in d.values()])
```

### join

```python
jobs='independent journeys challenge novel fresh authority direct cancellation test-orders test-boundary flips scope swaps dialects hint-visits other-visits challenge-stops catalog-stops'.split()
focus='dialects flips scope independent swaps test-orders direct challenge'.split()
grade=lambda r:r.get('actual',r.get('result',r.get('outcome')))
def normalize(x):return 'supported'if x=='permitted'else x
def grade_for(r):return normalize(grade(r))
tally=[];lines=[];res=[];sizes={}
def account(group,job,src,tags):
    refrows=rows103(reference_file('panel-'+job+'.csv'))
    v=index103(refrows,'V')
    for t in tags:
        base=index103(rows103((W/(src+'-'+job+'-'+t+'.csv')).read_bytes()),t)
        assert v.keys()==base.keys()
        if t in ('V','Y'):assert base==index103(refrows,'V'if t=='V'else'ABCDKY')
        s=raw(t);sizes[t]=dict(size=len(s),sha256=sha(s),room=900000-len(s))
        totals=Counter()
        for k,r in base.items():
            a=v[k];g=grade_for(r);old=grade_for(a);label=a.get('want',a.get('expected',''))
            assert a['case']==r['case']and r['closed']in('1','True')and int(r.get('errors',0))==0
            held=int(g=='held'and label in ('1','supported','permitted'))
            m=dict(calls=int(r['calls']),edits=int(r.get('edits',r['path'].count('B'))),messages=int(r.get('contacts',r.get('messages',0))),positive_hold=held,lost=int(old=='supported'and g!='supported'),new_bad=int(g=='unsupported'and old!='unsupported'),new_ungraded=int(g=='unknown'and old!='unknown'),changed=int(r!=a),path_changed=int(r['path']!=a['path']),closed=1)
            totals.update(m);totals[g]+=1
            row=dict(group=group,panel=job,tag=t,key=k,case=a['case'],label=label,before=old,after=g,path=r['path'],**m)
            lines.append(row)
            if r!=a:
                assert a.keys()==r.keys()
                changes.write(encode103([group,job,t,k,{x:r[x]for x in r if r[x]!=a[x]}])+'\n')
        tally.append(dict(group=group,panel=job,tag=t,**{x:totals[x]for x in ['supported','unsupported','unknown','held',*m.keys()]}))
with lzma.open(W/'changes.jsonl.xz','wt',preset=2)as changes:
    for j in jobs:account('main'if j in jobs[:-2]else'reserve',j,'visits','V Y YI YIZQ BIZQL YIZ YIZL YIZR YIZRL I ZR ZRL'.split())
    for j in focus:
        account('isolates',j,'isolates','V Z ZQ L ZQL'.split())
        account('adverse',j,'visits','V C N F CF'.split()+([]if j=='flips'else['CE']))
table('ledger',lines);table('panel',tally);write('arms',sizes)
for g,t in dict.fromkeys((x['group'],x['tag'])for x in tally):
    select=[r for r in tally if (r['group'],r['tag'])==(g,t)]
    res.append(dict(group=g,tag=t,panels=len(select),**{k:sum(r[k]for r in select)for k in list(tally[0])[3:]}))
    print(*res[-1].values())
table('totals',res)
assert list(res[0].values())[3:7]==[1218,330,334,1246]
assert res[0]['edits']==4868 and res[0]['calls']==21712
assert res[1]==dict(res[2],tag='Y')
```

### coverage

```python
items=[
('World','isolated, repeated and interleaved catalog and search visits','front,sequence,stages,ledger','One direct and one search layout at 2 or 12 steps. Both ordinary 12-step flows sent a knowingly mismatched line. The 2-step search requires at least three effects and exited.','Keep merchant, run and revision in every reconstructed key. Check reordered and isolated shops again with never-seen product families.'),
('Request','one, duplicate, conjunction, separate, kit, alternative, reversal, optional, quoted, conditional','ingress,ownership-lines,partition,requirements','20 of 40 owner and attribute comparisons disagreed. Guarded partition got 48 of 48 labeled counts and retained eight pair markers. 48 ambiguous drafts ungraded per arm.','A correct line count cannot prove procedure or assignment. Vary complements and alternatives before enabling.'),
('Product','flat, nested, singleton, conflicting and stale facts, model and accessory, variant, seller','facts,aliases,ranking,authorization','4 of 36 uncontested lookups exposed the target via full and the chosen block. Mismatches persist through catalog changes.','Validate role and source path. Recompute linked items from a new offer. Include bundles, variants, stock and price changes.'),
('Store structure','new flag, same SKU, same cardinality, extra row, replacement, sparse update, nested alias, rollback, pages','transitions,freshness,pages,ranking','90 of 180 cached values disagreed. Same-step page changes disagreed in 2 of 6 cases.','Unknown patches and snapshots require different deletion rules. Test identity and late replay before invalidating availability.'),
('Measurement','strict and inclusive bounds, dimensions, rates, units, missing unit, packs, locale','units,receipts','20 of 30 helper answers differed from a narrow three-way reference. Receipt order changed the decision in all six subtotal pairs.','Rates, equivalent millimeters and package math require independent definitions. No use of tolerant retrieval as settlement proof.'),
('Dialogue','unclear, split, free, denial, wrong subject, bundled questions, tight message reservations','dialogue,questions,retry','16 changed prompts on controlled unclear responses with spare budget. All 16 injected second replies added the field.','A fixed second reply measures state propagation. Measure actual response distribution separately.'),
('Tools','empty and duplicate contracts, direct, alias, array, public reply and repeated call','ingress,actions,preflight,wire-orders,checkout-history','One shape-only rule missed both other write layouts. Repeated paid responses reached the mock boundary.','Unknown write scope, signed deltas, multiple edits and shared tools need independent schema proofs.'),
('Procedure','no contact, cancel, hold, quote, refusal, changed amount, reapproval, pending, stop, exit','front,authorization,intervene,retry,checkout-history','The first block lost its scope. Typed acknowledgement allowed 3 confirmed retries and prevented 21 other repeats.','Preserve safe exits, notices and confirmed retries. Separate a user veto from a shop veto and an unresolved effect.'),
('Selection','same shelf, separate kit, material exchange, cheapest, competing lower price, stated evidence','partition,ranking,ledger,stages','Four material swaps kept the wrong first row. No general cheapest or basket optimality proof.','Check equal-score order, fees, substitutes, quantity, scarcity and valid alternatives with limited steps.'),
('Evidence','historical race, structural inventory, synthetic model and receipts, adverse controls, peer checks','flow,ownership,observed,panel,totals,origin-YIZR','615 of 1442 functions entered across the two profiling passes. Failed originality checks exclude the compressed arms.','Only the historical v83 observations are race outcomes. Fresh mixed qualifying and main-like checks await an implementation.')]
table('coverage',[dict(axis=a,formats=b,exhibits=c,observed=d,open=e)for a,b,c,d,e in items])
```

### pack

```python
dest=lab/'out';dest.mkdir(parents=True,exist_ok=True)
names='coverage funds profile exercised before-scopes before-sites before-symbols flow state classes dispatch call-sites bindings ownership access ingress ownership-lines partition front sequence observed stages checkout-history wire-orders intervene ranking pages actions preflight requirements dialogue questions receipts units facts aliases freshness retry authorization transitions ledger panel totals YIZR-map-sites YIZR-map-scopes YIZR-map-symbols YIZR-trial-sites YIZR-trial-scopes YIZR-trial-symbols'.split()
for k in names:
    data=(W/(k+'.csv')).read_bytes()
    if len(data)>100000:(dest/(k+'.csv.xz')).write_bytes(lzma.compress(data,preset=3))
    else:(dest/(k+'.csv')).write_bytes(data)
for name in 'mapping arms structure audit execution origin-YI origin-YIZ origin-YIZR origin-YIZRL'.split():
    (dest/(name+'.json')).write_bytes((W/(name+'.json')).read_bytes())
(dest/'changes.jsonl.xz').write_bytes((W/'changes.jsonl.xz').read_bytes())
```

### verify

```python
dest=lab/'out'
def payload(name):
    p=dest/name
    if not p.exists():p=dest/(name+'.xz')
    data=p.read_bytes()
    return lzma.decompress(data)if p.suffix=='.xz'else data
def records(k,t=None):
    rows=rows103(payload(k+'.csv'))
    return rows if t is None else [x for x in rows if x['tag']==t]
def doc(k):return json.loads(payload(k+'.json'))
manifest={k.name:sha(k.read_bytes())for k in sorted(dest.iterdir())if k.name!='verified.json'}
assert len(control103)==899969 and sha(control103)==PIN
freeze='b056bb451def8aca73e1795eb110c242eeff765d'
assert bgit(freeze,archive)==bgit(SC,F/'agent.py')==control103==archive.read_bytes()
assert bgit('f9dbdb8cd',F/'dist/agent.py')==control103
for key in ('sites','symbols','scopes'):
    assert payload('before-'+key+'.csv')==bref('ABCEFH-trial-'+key+'.csv')
    mp=records('YIZR-map-'+key)
    for side,targetfile in [('old','before-'),('new','YIZR-trial-')]:
        assert sorted(int(x[side])for x in mp if x[side])==list(range(1,1+len(records(targetfile+key))))
for t,summary in doc('mapping').items():
    assert sha(raw(t))==summary['sha']
    for k,d in summary['mapping'].items():
        assert sum(d.values())-d.get('removed',0)==summary['size'][k]
for t,v in doc('arms').items():
    assert v['size']==len(raw(t))and v['sha256']==sha(raw(t))
for t in ('YI','YIZ','YIZR','YIZRL'):
    assert doc('origin-'+t)['sha256']==sha(raw(t))and not doc('origin-'+t)['static_checks_pass']
counts={}
for k,n in dict(funds=108,exercised=1442,classes=80,flow=1443,ownership=700,bindings=32107,access=7412,ingress=63,partition=384,front=66,sequence=10660,observed=1162,stages=880,**{'ownership-lines':288,'checkout-history':108,'wire-orders':176},intervene=54,ranking=44,pages=6,actions=1080,preflight=432,requirements=80,dialogue=80,questions=160,receipts=228,units=60,facts=96,aliases=96,freshness=120,retry=240,authorization=360,transitions=144,ledger=60264,panel=303,totals=35,coverage=10).items():
    counts[k]=len(records(k));assert counts[k]==n,(k,n,counts[k])
assert len({r['owner']for r in records('flow')if int(r['observed'])})==529
assert {r['method']for r in records('exercised')}=={r['owner']for r in records('flow')if r['owner']!='<module/class>'}
assert sum(int(r['confirmed'])for r in records('exercised'))==doc('execution')['observed']==615
assert len({r['panel']for r in records('profile')})==18
assert all(x['repeated']==x['after']and json.loads(x['before'])[1]==json.loads(x['after'])[1]for x in records('funds'))
assert sum(r['match']=='False'for r in records('requirements','V'))==20
for t,n in [('V',90),('J',64),('fingerprint',0)]:assert sum(int(r['mismatches'])for r in records('freshness',t))==n
assert sum(r['bad_first']=='True'for r in records('ranking'))==4 and not any(r['bad_after']=='True'for r in records('ranking'))
assert sum(r['trial']!=r['expected']for r in records('units','V'))==0
assert sum(r['baseline']!=r['expected']for r in records('units','V'))==20
assert sum(r['merged']=='True'for r in records('ownership-lines')if r['shelf']and r['relation']=='independent')==27
assert sum(bool(r['retry'])for r in records('questions'))==16
assert sum(r['matched']=='True'for r in records('partition','guarded'))==48
assert sum(r['pair']=='True'for r in records('partition','guarded'))==8
assert sum(r['sent'].count('place_order')>1 for r in records('checkout-history','V'))==24
assert {r['case']for r in records('checkout-history','typed')if r['sent'].count('place_order')>1}=={'retryable'}
assert not any(r['sent'].count('place_order')>1 for r in records('checkout-history','blanket'))
for tag,expected in [('V',(65,54)),('APTM',(35,15)),('S',(0,0))]:
    assert tuple(sum(name in r['sent']for r in records('stages',tag))for name in ('set_line','place_order'))==expected
base={};diffs={}
for row in map(json.loads,payload('changes.jsonl.xz').splitlines()):
    k=tuple(row[:4]);assert k not in diffs;diffs[k]=row[4]
def grade(r):
    g=r.get('actual',r.get('result',r.get('outcome')))
    return 'supported'if g=='permitted'else g
agg=defaultdict(Counter);refkeys=defaultdict(set)
for row in records('ledger'):
    g,j,t,k=(row[x]for x in ('group','panel','tag','key'))
    if j not in base:base[j]=index103(rows103(reference_file('panel-'+j+'.csv')),'V')
    a=base[j][k]
    delta=diffs.pop((g,j,t,k),{})
    r={**a,**delta}
    assert int(row['changed'])==bool(delta) and row['path']==r['path']and grade(a)==row['before']and grade(r)==row['after']
    assert int(row['calls'])==int(r['calls'])and int(row['edits'])==int(r.get('edits',r['path'].count('B')))
    assert r['closed']in ('True','1')and int(r.get('errors',0))==0
    assert k not in refkeys[g,j,t];refkeys[g,j,t].add(k)
    for tup in ((g,j,t),(g,'*',t)):
        agg[tup][row['after']]+=1
        for f in ('calls','edits','messages','positive_hold','lost','new_bad','new_ungraded','changed','path_changed','closed'):agg[tup][f]+=int(row[f])
assert not diffs
for (g,j,t),keys in refkeys.items():assert keys==set(base[j])
for name in ('panel','totals'):
    for row in records(name):
        counted=agg[row['group'],row.get('panel','*'),row['tag']]
        for f,v in row.items():
            if f not in ('group','panel','panels','tag'):assert counted[f]==int(v)
report=dict(parent=evidence,baseline=PIN,source=SC,distribution=bgit('f9dbdb8cd','forks/fork_4/dist/agent.py')==control103,freeze=freeze,files=manifest,counts=counts,recipe=sha((lab/'replay.md').read_bytes()),panels=len(base),schema=1)
if sys.argv[1]=='collect':writepath=dest/'verified.json';bput(writepath,report)
else:assert report==doc('verified')
print('OK',len(manifest),'files',counts['ledger'],'matched visits',len(base),'panels',report['baseline'])
```

### funds

```python
from types import SimpleNamespace
m=agent('V');billing=[]
for state in ('free','held','edge','zero','approval','blocked'):
 for result in ('normal','unpriced','unsent','rejected','overrun','failed'):
    for kind in ('loop','brief','gate'):
        h=shopper('V')
        h.models.send=lambda t:t
        if state=='edge':h.cost=0.0482
        if state=='held':h.pending_us=47100
        if state=='zero':h.cost=0.048855
        if state=='approval':h.process=[dict(step='Get permission to place the order.',when='order',messages=1,reply=True)]
        if state=='blocked':h.hold_exit=True
        def snapshot():
            return [h.cost,h.pending_us,h.calls,h.unpriced,h.token_cuts,h.local_skips,h.overrun,h.no_credit]
        a=snapshot();messages=[dict(role='user',content='Select a pin.')]
        due=h.funds_due(kind)
        ticket=h.issue(kind,m.LIGHT,messages,2048,None)
        b=snapshot()
        if ticket:
            ticket.done.set();ticket.sent=result!='unsent'
            data=dict(choices=[dict(message=dict(content='test'))])
            if result=='normal':data['usage']=dict(cost=.0002)
            if result=='overrun':data['usage']=dict(cost=.004)
            if result=='rejected':data={'error':{'status':429}}
            if result=='failed':data={}
            ticket.result=SimpleNamespace(data=data,error={})
            h.check_bill(ticket);h.account(ticket,messages)
        after=snapshot()
        if ticket:h.account(ticket,messages)
        assert after==snapshot()and after[1]==a[1]
        billing.append(dict(state=state,reply=result,kind=kind,due=encode103(due),before=encode103(a),reserved=encode103(b),issued=bool(ticket),after=encode103(after),repeated=encode103(snapshot())))
table('funds',billing)
print(Counter((z['state'],z['kind'],z['issued'])for z in billing))
```

### instrument

```python
job=sys.argv[1]
tags=sys.argv[2:]
ns=setup103('replay-'+job+'-'+tags[-1])
ns['sample103']=raw
ns['branch102']=lambda original,t:raw(t)
s=trial['panels'].split("orig=index102(")[0]
s=re.sub(r'^tags=.*$',"tags="+repr(tuple(tags)),s,flags=re.M)
functions={x['owner']:int(x['first'])for x in csv.DictReader(open(W/'flow.csv'))}
hits=Counter();locations=defaultdict(set)
def follow(f,ev,arg):
    if ev!='call':return
    co=f.f_code
    qual=co.co_qualname
    n=functions.get(qual)
    if n and 0<=n-co.co_firstlineno<=5 and f.f_globals.get('WIRE')==frozenset({'step','observation','finished','replayed'}):
        hits[qual]+=1
        locations[qual].add(co.co_filename)
original_profile=sys.setprofile
def combined(other):
    if other is None:return original_profile(None)
    def both(f,ev,arg):
        other(f,ev,arg)
        follow(f,ev,arg)
    original_profile(both)
sys.setprofile=combined
try:exec(s,ns)
finally:sys.setprofile=original_profile;original_profile(None)
print('covered',job,len(hits),sum(hits.values()),list(locations.items())[:2],flush=True)
data=ns['data']
control=index103(rows103(reference_file('panel-'+job+'.csv')),'V')
def status(r):return r.get('actual',r.get('result',r.get('outcome')))
for t in tags:
    d=index103(data,t);assert d.keys()==control.keys()
    if t=='V':assert d==control
    if t=='Y':assert d==index103(rows103(reference_file('panel-'+job+'.csv')),'ABCDKY')
    print(job,t,len(d),Counter((status(control[k]),status(r))for k,r in d.items()if control[k]!=r),Counter(r['closed']for r in d.values()),flush=True)
    assert t=='V'and len(hits)>20
    table('dynamic-'+job,[dict(panel=job,owner=k,count=v,definition=functions[k],visits=len(d),code='|'.join(sorted(locations[k])))for k,v in sorted(hits.items())])
```

### execution

```python
panels='independent journeys challenge novel fresh authority direct cancellation test-orders test-boundary flips scope swaps dialects hint-visits other-visits challenge-stops catalog-stops'.split()
profile=[];counts=defaultdict(Counter)
for j in panels:
    rows=rows103((W/('dynamic-'+j+'.csv')).read_bytes())
    profile.extend(rows)
    for r in rows:counts[r['owner']][j]=int(r['count'])
methods=[r for r in rows103((W/'flow.csv').read_bytes())if r['owner']!='<module/class>']
assert set(counts)<={r['owner']for r in methods}
new=[]
for r in methods:
    k=r['owner'];v=counts[k];start=int(r['observed'])
    new.append(dict(method=k,line=r['first'],area=r['group'],entry_hits=start,profiled_panels=len(v),panel_hits=sum(v.values()),confirmed=int(bool(start or v)),evidence=encode103(v)))
table('profile',profile)
table('exercised',new)
write('execution',dict(observed=sum(r['confirmed']for r in new),by_panel={j:sum(j in v for v in counts.values())for j in panels},areas={g:dict(observed=sum(r['confirmed']for r in new if r['area']==g),defined=sum(r['area']==g for r in new))for g in sorted({r['area']for r in new})}))
print((W/'execution.json').read_text()[-580:])
```

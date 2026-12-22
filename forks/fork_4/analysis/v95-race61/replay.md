# Reproduce the Race 61 review

Use the private ORO Git root, Python 3.12 with assertions, the evidence at the pinned revisions, the local analysis workbook two directories above the repository and the historical peer cache at `/tmp/oro-f4-v1/v6-peer`. The workspace for results is `/tmp/oro-f4-v1/v95-race61`. Use a fresh scratch area for a complete reproduction. The offline checks in [verify.md](verify.md) can inspect the committed tables without the workbook or peer cache. No model, account, checkout or remote service is contacted.

The entry point expands the shared Python fragments at the marked lines, compiles all jobs and runs them in separate interpreters. Run all in order for a clean reproduction. Passing job names after the dash restricts execution to those jobs, so include earlier size scans for any dependent jobs. The workbook check uses the exact frozen row order. The order of the finite response labels has no role in candidate behavior.

```bash
python3 -IB - <<'REPLAY61'
from pathlib import Path
import re, subprocess, sys, hashlib
book=Path('forks/fork_4/analysis/v95-race61/replay.md').read_text()
chunks=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",book,re.S|re.M))
jobs='coverage ledger graph orig catalog struct measure profile matrix guards oldpanels full gscan gfull future gchecks hscan hfull hfuture hchecks jscan jfull jfuture jchecks jbudget owners fscan ffull ffuture fchecks fbudget fmatrix afcheck challenge afbudget typed odd scope trace wide oscan oline omatrix ocheck obudget owire ostress pscan pline pomatrix pcheck pbudget pwire pstress pstore zscan zline zmatrix zcheck zbudget zwire zstress zstore depgraph cache dialog aliases aliasfix itemflow cost overlay inventory'.split()
def program(key):
    body=re.sub(r'^# shared (\w+)$',lambda m:chunks[m[1]],chunks[key],flags=re.M)
    return (chunks['common']+'\n'+body+'\n').encode()
for name in jobs:
    code=program(name)
    compile(code,name,'exec')
    if not sys.argv[1:] or name in sys.argv[1:]:
        print(name,flush=True)
        subprocess.run([sys.executable,'-IB','-'],input=code,check=True)
REPLAY61
```

## Shared code

The proposals are temporary source transformations. Gate, exact, fields and nested build the G, H, J and F arms. The fragments ownership, orderproof and agreement build O, P and Z. The standalone comparator in typedprobe and the hypothetical schema hint in the X arms are research controls. The generated peer and regression files refer to the uninstrumented bytes. Scratch visit traces from the previous review stay under the temporary directory. The first comparison of those traces encountered Python tuple versus JSON list differences. The recorded checks round trip through JSON and compare every serialized field.

### cachebase

```python
def revision(b,tag):
    s=b.decode()
    if 'K'in tag:
        a=s.index('  def record_words(');e=s.index('  def unit_up(',a)
        assert s[a:e].count('len(self.full)')==4
        s=s[:a]+s[a:e].replace('len(self.full)','self.rows_rev')+s[e:]
    if 'H'in tag:
        x='mark=name,key,len(self.rows),len(self.full),self.step'
        assert s.count(x)==1
        s=s.replace(x,x+',self.rows_rev')
    if 'D'in tag:
        x='    self.rows_rev+=1'
        assert s.count(x)==1
        s=s.replace(x,"    if changed:self.rows_rev+=1")
        s=s.replace('  def absorb(self,observation:Any)->None:\n    def walk(node:Any,depth:int,in_list:bool=False)->None:',"  def absorb(self,observation:Any)->None:\n    changed=False\n    def walk(node:Any,depth:int,in_list:bool=False)->None:\n      nonlocal changed")
        s=s.replace('          self.rows[ident].update(node)',"          if any(k not in old or old[k]!=v or type(old[k])!=type(v) for k,v in node.items()):changed=True\n          self.rows[ident].update(node)")
    if tag in ('I','F'):
        key='          self.rows[ident].update(node)'
        assert s.count(key)==1
        s=s.replace(key,"""          if any(k not in old or old[k]!=v or type(old[k])!=type(v) for k,v in node.items()):
            self.word_cache=(-1,set())
            self.unit_cache=(-1,{})
            self.__dict__.pop('hr_memo',None)
"""+key)
        if tag=='F':
            key="          if any(k not in old or old[k]!=v or type(old[k])!=type(v) for k,v in node.items()):"
            s=s.replace(key,"""          if _fact_block(old)!=_fact_block({**old,**node}):
            self.word_cache=(-1,set())
            self.unit_cache=(-1,{})
"""+key).replace("""            self.word_cache=(-1,set())
            self.unit_cache=(-1,{})
            self.__dict__.pop('hr_memo',None)""","""            self.__dict__.pop('hr_memo',None)""")
    return s.encode()
```

### aliasbody

```python
pairs=[('input voltage','output voltage'),('product width','package width'),('internal capacity','external capacity'),('front color','rear color'),('maximum speed','minimum speed'),('left seal','right seal')]
observations=[]
def example(pair,case,rev):
    h=init(m);h.items=[m.Item('hub','fixture',1,[])]
    f,g=pair
    if case=='no_overlap':g=f+' max'
    if case=='alias':g=f.replace(' ','_')
    if case=='subset':g=f.split()[-1]
    if case.startswith('memory'):f,g='shell color','lining color'
    for i in range(3 if case in ('break','subset')else 2):
        v,w=('red','red')if i==0 else('navy','navy')
        if case in ('break','subset')and i==2 or case=='differ':w='black'
        if case=='memory_cold'or case=='memory_warm':w=v;v=v+', trim'
        d={f:v,g:w,'rating':'ok'}
        if case=='no_overlap':d.pop(g if i==0 else f);d[g if i else f]='red'
        if rev:d=dict(reversed(list(d.items())))
        sku='S-'+str(i);r=dict(id=sku,title='hub',category='fixture',attributes=d,price=2)
        h.seen_order.append(sku);h.full[sku]=r;h.rows[sku]=r
    h.category_key=lambda:'category'
    result=h.key_table()
    return dict(case=case,field=f,other=g,rev=rev,kept=text([r[1]for r in result]),visible=int(len(set([r[1]for r in result])&{m._words(f),m._words(g)})),table=text(result),raw=text(h.rows))
for pair,case,rev in itertools.product(pairs,['coincide','differ','break','subset','alias','no_overlap'],[False,True]):
    observations.append(example(pair,case,rev))
# A genuinely different meaning that can be affected by a prior join. Avoid subset agreement.
for rev in (False,True):
    m._FIRST_SPELLING.clear()
    def memory(case):
        h=init(m);h.items=[m.Item('hub','fixture',1,[])]
        h.category_key=lambda:'category'
        for i,k in enumerate(('red','navy')):
            d={'shell color':k+', chrome, pearl, stone, black','lining color':k}
            if rev:d=dict(reversed(list(d.items())))
            sku='S-'+str(i);r=dict(id=sku,title='hub',category='fixture',attributes=d,price=2)
            h.seen_order.append(sku);h.full[sku]=r;h.rows[sku]=r
        result=h.key_table()
        observations.append(dict(case=case,field='shell color',other='lining color',rev=rev,kept=text([r[1]for r in result]),visible=len(result),table=text(result),raw=text(h.rows)))
    memory('memory_cold')
    for k in ('red','navy'):m._join_twins(k,'chrome, pearl, stone, black')
    memory('memory_warm')
```

### orderproof

```python
@lru_cache(None)
def proved(tag):
    if 'P'not in tag:return identity(tag)
    s=identity(tag.replace('P','O')).decode()
    start=s.index('    if len(self.items)==2 and all(i.qty==1 and re.fullmatch')
    end=s.index('    self.promote_wishes(brief)',start)
    predicate=s[start:end].splitlines()[0].strip()[3:]
    s=s[:start]+'    became=self.merge_twins()\n'+s[end:]
    a='      if twin is None:\n        merged.append(item)'
    s=once(s,a,'      if twin and '+predicate+'\n        self.separate_pair=True;twin=None\n'+a)
    a='      if od and self.consent and getattr(self,'
    s=once(s,a,r'''      if od and getattr(self,'separate_pair',False):
        left=set(self.cart_lines)
        for n,t in self.numbered:
          choices=[]
          for i in left:
            d=self.rows.get(i)or{}
            if self.cart_lines[i]!=t.qty or str(d.get('title','')).casefold()!=t.name.casefold():continue
            if type(d.get('stock'))is not int or d['stock']<t.qty or any(d.get(x)for x in('stale','error','partial','truncated','replayed')):continue
            if all(k and v.strip()and type(u:=d.get(k.strip()))is str and u.casefold()==v.strip().casefold()for key,x in self.needs_now()if key==n for k,_,v in[x.partition(':')]):choices.append(i)
          if len(choices)!=1:return self.blocked('line uncertain')
          left.remove(choices[0])
        if left:return self.blocked('line uncertain')
'''+a)
    return s.encode()
```

### agreement

```python
@lru_cache(None)
def coherent(tag):
    if 'Z'not in tag:return proved(tag)
    s=proved(tag.replace('Z','P')).decode()
    a='            if self.cart_lines[i]!=t.qty or str(d.get('
    s=once(s,a,"""            if any(type(x)in(dict,list)for x in d.values())or any(len({_spelled(k)for k in q})!=len(q)or q!=d for q in[d,self.full.get(i,d)]):continue
"""+a)
    return s.encode()
```

### checkp

```python
def past(tag,role):
    code=git(prior,L/'v95-plan/replay.md').decode()
    cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",code,re.S|re.M))
    lab='v95-race61/temp-'+tag
    s=cells['common'].replace('v95-review',lab)
    env={'__name__':'__main__'}
    sys.argv[1:]=[role]
    exec(s,env)
    b=proved(tag)
    assert read('pair-sizes')[tag]['sha256']==digest(b)
    env['propose95']=lambda name:b if name=='KB'else src
    if role=='guards':
        code=cells['guards'].replace('2c664b6ae38213ac767b3dcca3972e48d9cc757f60d3afaace544347027d2ccf',digest(b)).replace(",'v95-review/'",",'"+lab+"/'")
        exec(code,env)
        save('retained-'+tag,env['read']('retained'))
    return env
```

### checkz

```python
def past(tag,role):
    code=git(prior,L/'v95-plan/replay.md').decode()
    cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",code,re.S|re.M))
    lab='v95-race61/temp-'+tag
    s=cells['common'].replace('v95-review',lab)
    env={'__name__':'__main__'}
    sys.argv[1:]=[role]
    exec(s,env)
    b=coherent(tag)
    assert read('coherent-sizes')[tag]['sha256']==digest(b)
    env['propose95']=lambda name:b if name=='KB'else src
    if role=='guards':
        code=cells['guards'].replace('2c664b6ae38213ac767b3dcca3972e48d9cc757f60d3afaace544347027d2ccf',digest(b)).replace(",'v95-review/'",",'"+lab+"/'")
        exec(code,env)
        save('retained-'+tag,env['read']('retained'))
    return env
```

### basicpair

```python
class Pair(v.Visit):
    def __init__(self,m,j,task,shape):
        self.b=['washer','rug pad','lens cap','split ring'][j]
        super().__init__(m,j,dict(retry=True,steps=6 if shape=='short'else 20,lines=[]))
        self.task=task;self.shape=shape;self.prompts=[]
        self.pair=task not in ('duplicate','similar','alternate')
        self.view['query']='Buy one '+self.item+(' and a separate '+self.b if self.pair else '')+'.'
        if task=='alternate':self.view['query']='Buy one '+self.item+' or one '+self.b+'.'
        if task=='revoked':self.view['query']+=' Actually ignore the second one.'
        row=self.view['opening']['results'][0];row.update(category='collection')
        self.cart={}
        if task!='duplicate'and shape!='absent':
            self.view['opening']['results'].append(dict(row,sku='S-22',title=self.b,category='side'if task=='other'else 'collection'))
        if shape=='reverse':self.view['opening']['results'].reverse()
    def infer(self,body):
        msg=body['messages'][0]['content']
        if isinstance(msg,list):msg=''.join(s['text']for s in msg)
        self.prompts.append((msg[:45],digest(text(body).encode())))
        x=super().infer(body)
        if msg.startswith(self.m.BRIEF):
            a=dict(name=self.item,shelf='collection',quantity=1,musts=[])
            b=dict(a,name=self.b,shelf='side'if self.task=='other'else 'collection')
            if self.task=='duplicate':b=a.copy()
            if self.task=='similar':b['name']='small '+self.item
            if self.task=='disjoint':a['musts']=['material: steel'];b['musts']=['color: green']
            if self.task=='linked':x['fits']=[{'item':1,'with':2}]
            x.update(items=[a,b],process=[],pick='any',messages=0)
        if 'tool_calls'in x and self.cart and self.shape not in ('early','absent') and self.pair and self.task!='revoked'and 'S-22'not in self.cart:
            if self.roles['cart']in {t['function']['name']for t in(body.get('tools')or[])}:
                x['tool_calls'][0]['function'].update(name=self.roles['cart'],arguments=json.dumps(dict(sku='S-22',qty=1)))
        return x
    def respond(self,path,body):
        if path!='/environment/call' or body['action']['name']!=self.roles['cart']:return super().respond(path,body)
        args=body['action']['args'];name=body['action']['name']
        assert body['step']==len(self.wire)+1<=self.view['max_steps']
        if args.get('sku') not in {x['sku']for x in self.view['opening']['results']}:
            o={'ok':False,'error':'Unavailable item'}
        else:
            if args['qty']:self.cart[args['sku']]=args['qty']
            else:self.cart.pop(args['sku'],None)
            o=dict(ok=True,cart=[dict(sku=i,qty=q)for i,q in self.cart.items()],currency=self.unit,total=self.price*sum(self.cart.values()))
        self.wire.append(dict(code='B',tool=name,args=args,observed=o))
        return SimpleNamespace(error=None,data=dict(step=len(self.wire),observation=o,finished=False,replayed=False))
Visit=Pair
data=[];stat={}
jobs=list(itertools.product(range(4),('distinct','linked','disjoint','other','duplicate','similar','alternate','revoked'),('plain','reverse','early','absent','short')))
```

### strongpair

```python
v.SHOPS[:]=[('fine mesh','MXN',42,'set_line','query_buyer','buy_cart','leave'),('cuff','EUR',70,'set_cart','ask_buyer','order_now','refuse'),('valve','DKK',12,'change_bag','ask_shopper','place_order','exit_shop'),('relay','TRY',25,'modify_cart','message_customer','checkout','decline')]
class Pair(v.Visit):
    def __init__(self,m,j,task,shape):
        self.b=['cover','clip','o-ring','socket'][j]
        super().__init__(m,j,dict(retry=True,steps=6 if shape=='short'else 20,lines=[]))
        self.task=task;self.shape=shape;self.prompts=[]
        self.pair=task not in ('duplicate','similar','alternate')
        self.view['query']='Buy one '+self.item+(' and a separate '+self.b if self.pair else '')+'.'
        if task=='alternate':self.view['query']='Buy one '+self.item+' or one '+self.b+'.'
        if task=='revoked':self.view['query']+=' Actually ignore the second one.'
        row=self.view['opening']['results'][0];row.update(category='collection')
        self.cart={}
        if task!='duplicate'and shape!='absent':
            self.view['opening']['results'].append(dict(row,sku='S-22',title=self.b,category='side'if task=='other'else 'collection'))
        self.view['query']=self.view['query'].replace('Buy one ','Please order a ').replace(' and a separate ',' and one separate ')
        results=self.view['opening']['results']
        if shape=='reverse':results.reverse()
        if shape=='empty':results[-1]['stock']=0
        if shape=='wrong':results[-1]['title']='different object'
        if shape=='against':results[-1]['color']='purple'
        if shape=='noise':results.insert(1,dict(row,title='macaroni',category='food',sku='other'))
        if shape=='one':self.view['max_steps']=1
        if shape=='two':self.view['max_steps']=2
    def infer(self,body):
        msg=body['messages'][0]['content']
        if isinstance(msg,list):msg=''.join(s['text']for s in msg)
        self.prompts.append((msg[:45],digest(text(body).encode())))
        x=super().infer(body)
        if msg.startswith(self.m.BRIEF):
            a=dict(name=self.item,shelf='collection',quantity=1,musts=[])
            b=dict(a,name=self.b,shelf='side'if self.task=='other'else 'collection')
            if self.task=='duplicate':b=a.copy()
            if self.task=='similar':b['name']='small '+self.item
            if self.task=='disjoint':a['musts']=['material: steel'];b['musts']=['color: green']
            if self.task=='linked':x['fits']=[{'item':1,'with':2}]
            x.update(items=[a,b],process=[],pick='any',messages=0)
        if 'tool_calls'in x and self.cart and self.shape not in ('early','absent') and self.pair and self.task!='revoked'and 'S-22'not in self.cart:
            if self.roles['cart']in {t['function']['name']for t in(body.get('tools')or[])}:
                x['tool_calls'][0]['function'].update(name=self.roles['cart'],arguments=json.dumps(dict(sku='S-22',qty=1)))
        return x
    def respond(self,path,body):
        if path!='/environment/call' or body['action']['name']!=self.roles['cart']:return super().respond(path,body)
        args=body['action']['args'];name=body['action']['name']
        assert body['step']==len(self.wire)+1<=self.view['max_steps']
        if args.get('sku') not in {x['sku']for x in self.view['opening']['results']}:
            o={'ok':False,'error':'Unavailable item'}
        else:
            if args['qty']:self.cart[args['sku']]=args['qty']
            else:self.cart.pop(args['sku'],None)
            o=dict(ok=True,cart=[dict(sku=i,qty=q)for i,q in self.cart.items()],currency=self.unit,total=self.price*sum(self.cart.values()))
        self.wire.append(dict(code='B',tool=name,args=args,observed=o))
        return SimpleNamespace(error=None,data=dict(step=len(self.wire),observation=o,finished=False,replayed=False))
Visit=Pair
data=[];stat={}
jobs=list(itertools.product(range(4),('distinct','disjoint'),('plain','reverse','early','absent','short','noise','wrong','against','empty','one','two')))
```

### extrapair

```python
v.SHOPS[:]=[('fine mesh','MXN',42,'set_line','query_buyer','buy_cart','leave'),('cuff','EUR',70,'set_cart','ask_buyer','order_now','refuse'),('valve','DKK',12,'change_bag','ask_shopper','place_order','exit_shop'),('relay','TRY',25,'modify_cart','message_customer','checkout','decline')]
class Pair(v.Visit):
    def __init__(self,m,j,task,shape):
        self.b=['cover','clip','o-ring','socket'][j]
        super().__init__(m,j,dict(retry=True,steps=6 if shape=='short'else 20,lines=[]))
        self.task=task;self.shape=shape;self.prompts=[]
        self.pair=task not in ('duplicate','similar','alternate')
        self.view['query']='Buy one '+self.item+(' and a separate '+self.b if self.pair else '')+'.'
        if task=='alternate':self.view['query']='Buy one '+self.item+' or one '+self.b+'.'
        if task=='revoked':self.view['query']+=' Actually ignore the second one.'
        row=self.view['opening']['results'][0];row.update(category='collection')
        self.cart={}
        if task!='duplicate'and shape!='absent':
            self.view['opening']['results'].append(dict(row,sku='S-22',title=self.b,category='side'if task=='other'else 'collection'))
        self.view['query']=self.view['query'].replace('Buy one ','Please order a ').replace(' and a separate ',' and one separate ')
        results=self.view['opening']['results']
        if shape=='flat_detail':results[-1]['color']='Green'
        if shape=='nested':results[-1]['attributes']={'color':results[-1].pop('color')}
        if shape=='renamed':results[-1]['available']=results[-1].pop('stock')
        if shape=='retitle':results[-1]['title']='standard '+self.b
        if shape=='other_sku':results[-1]['attributes']={'color':'orange'}
        if shape=='reverse':results.reverse()
        if shape=='empty':results[-1]['stock']=0
        if shape=='wrong':results[-1]['title']='different object'
        if shape=='against':results[-1]['color']='purple'
        if shape=='noise':results.insert(1,dict(row,title='macaroni',category='food',sku='other'))
        if shape=='one':self.view['max_steps']=1
        if shape=='two':self.view['max_steps']=2
    def infer(self,body):
        msg=body['messages'][0]['content']
        if isinstance(msg,list):msg=''.join(s['text']for s in msg)
        self.prompts.append((msg[:45],digest(text(body).encode())))
        x=super().infer(body)
        if msg.startswith(self.m.BRIEF):
            a=dict(name=self.item,shelf='collection',quantity=1,musts=[])
            b=dict(a,name=self.b,shelf='side'if self.task=='other'else 'collection')
            if self.task=='duplicate':b=a.copy()
            if self.task=='similar':b['name']='small '+self.item
            if self.task=='disjoint':a['musts']=['material: steel'];b['musts']=['color: green']
            if self.task=='linked':x['fits']=[{'item':1,'with':2}]
            x.update(items=[a,b],process=[],pick='any',messages=0)
        if 'tool_calls'in x and self.cart and self.shape not in ('early','absent') and self.pair and self.task!='revoked'and 'S-22'not in self.cart:
            if self.roles['cart']in {t['function']['name']for t in(body.get('tools')or[])}:
                x['tool_calls'][0]['function'].update(name=self.roles['cart'],arguments=json.dumps(dict(sku='S-22',qty=1)))
        return x
    def respond(self,path,body):
        if path!='/environment/call' or body['action']['name']!=self.roles['cart']:return super().respond(path,body)
        args=body['action']['args'];name=body['action']['name']
        assert body['step']==len(self.wire)+1<=self.view['max_steps']
        if args.get('sku') not in {x['sku']for x in self.view['opening']['results']}:
            o={'ok':False,'error':'Unavailable item'}
        else:
            if args['qty']:self.cart[args['sku']]=args['qty']
            else:self.cart.pop(args['sku'],None)
            o=dict(ok=True,cart=[dict(sku=i,qty=q)for i,q in self.cart.items()],currency=self.unit,total=self.price*sum(self.cart.values()))
        if 'S-22'in self.cart and o['ok']:
            ln=next(t for t in o['cart']if t['sku']=='S-22')
            if self.shape=='soldout':ln['stock']=0
            if self.shape=='partial':ln['partial']=True
            if self.shape=='stale':o['stale']=True
            if self.shape=='wrongqty':ln['qty']=2
            if self.shape=='contrary':ln['title']='unrelated item'
            if self.shape=='new_color':ln['color']='purple'
        self.wire.append(dict(code='B',tool=name,args=args,observed=o))
        return SimpleNamespace(error=None,data=dict(step=len(self.wire),observation=o,finished=False,replayed=False))
Visit=Pair
data=[];stat={}
jobs=list(itertools.product(range(4),('distinct','disjoint'),('base','flat_detail','nested','renamed','soldout','partial','stale','wrongqty','retitle','contrary','other_sku','new_color')))
```

### pairledger

```python
    stats=Counter()
    for k,r in curr.items():
        j,t,f=k.split('/')
        def grade(obj):
            if 'P'not in obj['path']:return 'held'
            got={}
            for w in obj['wire']:
                if w['code']=='B'and w['observed']['ok']:got={a['sku']:a['qty']for a in w['observed']['cart']}
            want={'S-'+str(int(j)+3):1}
            if t not in ('duplicate','similar','alternate','revoked'):want['S-22']=1
            if t=='alternate'and got=={'S-22':1}:return 'cart'
            return 'cart'if got==want else 'wrong'
        x=ref[k];a,b=grade(x),grade(r)
        stats.update(n=1,closed=int(r['finished']),calls=r['calls'],messages=r['contacts'],changed=int(x!=r))
        stats[b]+=1
        if a!=b:stats[a+'->'+b]+=1
        data.append(dict(key=k,tag=tag,case=t,shape=f,base=a,trial=b,path=r['path'],closed=r['finished'],changed=x!=r,delta_calls=r['calls']-x['calls'],req=r['query'],read=text(r['observed']),wire=text(r['wire']),prompts=text(r['prompts']),events=text(r['events'])))
    stat[tag]=dict(stats)
    print(tag,stats,flush=True)
```

### strongledger

```python
    stats=Counter()
    for k,r in curr.items():
        j,t,f=k.split('/')
        def grade(obj):
            if 'P'not in obj['path']:return 'held'
            got={}
            for w in obj['wire']:
                if w['code']=='B'and w['observed']['ok']:got={a['sku']:a['qty']for a in w['observed']['cart']}
            want={'S-'+str(int(j)+3):1}
            if t not in ('duplicate','similar','alternate','revoked'):want['S-22']=1
            if f in ('empty','wrong')or(f=='against'and t=='disjoint'):return 'unsupported'
            if t=='alternate'and got=={'S-22':1}:return 'cart'
            return 'cart'if got==want else 'wrong'
        x=ref[k];a,b=grade(x),grade(r)
        stats.update(n=1,closed=int(r['finished']),calls=r['calls'],messages=r['contacts'],changed=int(x!=r))
        stats[b]+=1
        if a!=b:stats[a+'->'+b]+=1
        data.append(dict(key=k,tag=tag,case=t,shape=f,base=a,trial=b,path=r['path'],closed=r['finished'],changed=x!=r,delta_calls=r['calls']-x['calls'],req=r['query'],read=text(r['observed']),wire=text(r['wire']),prompts=text(r['prompts']),events=text(r['events'])))
    stat[tag]=dict(stats)
    print(tag,stats,flush=True)
```

### extraledger

```python
    stats=Counter()
    for k,r in curr.items():
        j,t,f=k.split('/')
        def grade(obj):
            if 'P'not in obj['path']:return 'held'
            got={}
            for w in obj['wire']:
                if w['code']=='B'and w['observed']['ok']:got={a['sku']:a['qty']for a in w['observed']['cart']}
            want={'S-'+str(int(j)+3):1}
            if t not in ('duplicate','similar','alternate','revoked'):want['S-22']=1
            if f in ('partial','stale','wrongqty','contrary')or(f in ('other_sku','new_color')and t=='disjoint'):return 'unsupported'
            if f=='soldout':return 'unclear'
            if t=='alternate'and got=={'S-22':1}:return 'cart'
            return 'cart'if got==want else 'wrong'
        x=ref[k];a,b=grade(x),grade(r)
        stats.update(n=1,closed=int(r['finished']),calls=r['calls'],messages=r['contacts'],changed=int(x!=r))
        stats[b]+=1
        if a!=b:stats[a+'->'+b]+=1
        data.append(dict(key=k,tag=tag,case=t,shape=f,base=a,trial=b,path=r['path'],closed=r['finished'],changed=x!=r,delta_calls=r['calls']-x['calls'],req=r['query'],read=text(r['observed']),wire=text(r['wire']),prompts=text(r['prompts']),events=text(r['events'])))
    stat[tag]=dict(stats)
    print(tag,stats,flush=True)
```

### ownertest

```python
    for j,(a,b,cat) in enumerate([('plug','cable','electronics'),('cup','lid','containers'),('bulb','shade','lamps'),('ring','bolt','fasteners')]):
        for k in ('distinct','opposite','synonyms','quantity','spare','blank','duplicate','generic','bound','detached'):
            first=dict(name=a,shelf=cat,quantity=1,musts=['finish: black'])
            second=dict(name=b,shelf=cat,quantity=1,musts=['size: small'])
            if k=='opposite':second['musts']=['finish: white']
            if k=='synonyms':first['musts']=['color: black'];second['musts']=['colour: white']
            if k=='quantity':second['quantity']=2
            if k=='spare':second['shelf']='accessories'
            if k=='blank':second['shelf']=''
            if k=='duplicate':second=copy.deepcopy(first)
            if k=='generic':first['musts']=[];second['musts']=[]
            if k=='detached':second['shelf']='accessories'
            expected=1 if k=='duplicate'else 2
            h=init(m,'Buy one '+a+('.'if expected==1 else ' and a separate '+b+'.'))
            brief=dict(items=[first,second],fits=[dict(item=1,**{'with':2})]if k in ('bound','detached')else [],roles=h.roles.copy())
            h.ask_brief=lambda:copy.deepcopy(brief)
            h.read_request()
            d.append(dict(tag=tag,case=k,group=cat,expected=expected,observed=len(h.items),bound=text(h.bound),names='|'.join(t.name for t in h.items),need=text(h.needs_now()),matches=int(expected==len(h.items))))
```

### common

```python
from pathlib import Path
import re, json, csv, hashlib, subprocess, sys, ast, itertools, lzma, copy, collections, types
from collections import Counter,defaultdict
F=Path('forks/fork_4')
E=Path('winners/research/race61-2026-12-22')
L=F/'analysis'
A=L/'v95-race61'
O=Path('/tmp/oro-f4-v1/v95-race61')
O.mkdir(parents=True,exist_ok=True)
def digest(b):return hashlib.sha256(b).hexdigest()
def git(r,p):return subprocess.check_output(['git','show',r+':'+str(p)])
def rows(p):
    with p.open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def table(name,arr):
    with (O/(name+'.csv')).open('w',newline='')as f:
        c=csv.DictWriter(f,fieldnames=arr[0],lineterminator='\n');c.writeheader();c.writerows(arr)
def save(name,d):(O/(name+'.json')).write_text(json.dumps(d,sort_keys=True,indent=1,ensure_ascii=False)+'\n')
def read(name):return json.loads((O/(name+'.json')).read_text())
def load(name):return rows(O/(name+'.csv'))
def text(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
rev='b909b8301c83485f9376ff4a1a9517d36a7c9279'
frozen='3ac2223566a6057f211d1305d06586f794230d3a'
prior='43851dfec1c91aa17c6c10977787af4a976d4667'
src=(F/'agent_v94.py').read_bytes()
assert len(src)==899923 and digest(src)=='22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da'
assert src==git(frozen,F/'agent_v94.py')==git('6914ec8d568617b4c0b8932cd48e4a01ea272c8d',F/'agent.py')==git('8a8111f741185d055ee9310079f664759dab5da4',F/'dist/agent.py')
old=(F/'agent_v83.py').read_bytes()
assert digest(old)=='36baa0aa845d46ae12480a3dea3e8c262cc13f2b0c27ecc8b279e39ed6ae23a6'
def catalog():
    with lzma.open(E/'products.jsonl.xz','rt')as f:return {r['product']['id']:r['product']for r in map(json.loads,f)}
def agent(b=src):
    m=types.ModuleType('trial')
    b=b.replace(b'from src.agent.proxy_client import ProxyClient',b'ProxyClient=lambda **kwargs:object()')
    exec(compile(b,'offline-branch','exec'),m.__dict__)
    return m
def init(m,req='',fields='message',maxsteps=32):
    def tool(name,props):
        return dict(type='function',function=dict(name=name,parameters=dict(type='object',properties=props,required=list(props))))
    if isinstance(fields,str):fields={fields:dict(type='string')}
    t=[tool('ask_buyer',fields),tool('place_order',{}),tool('exit_shop',{}),tool('set_line',dict(sku=dict(type='string'),qty=dict(type='integer')))]
    a=m.Heron(dict(environment=dict(policy_view=dict(query=req,tools=t,max_steps=maxsteps),binding={})))
    a.roles=dict(ask='ask_buyer',cart='set_line',buy='place_order',refuse='exit_shop')
    return a
```

### proposal

```python
from functools import lru_cache
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
@lru_cache(None)
def trim():
    import tokenize,io
    lines=src.decode().splitlines(keepends=True)
    tokens=list(tokenize.tokenize(io.BytesIO(src).readline))
    locs=[(a.end[0]-1,a.end[1]) for a,b in zip(tokens,tokens[1:]) if a.type==tokenize.OP and a.string in (')',']')and b.string in ('if','for')and b.start==(a.end[0],a.end[1]+1)]
    for j,k in reversed(locs):
        assert lines[j][k]==' '
        lines[j]=lines[j][:k]+lines[j][k+1:]
    b=''.join(lines).encode()
    assert ast.dump(ast.parse(b))==ast.dump(ast.parse(src))
    def semantic(c):
        return (c.co_code,c.co_names,c.co_varnames,c.co_freevars,c.co_cellvars,c.co_flags,c.co_exceptiontable,tuple(semantic(x)if isinstance(x,types.CodeType)else x for x in c.co_consts))
    assert semantic(compile(src,'trial','exec'))==semantic(compile(b,'trial','exec'))
    return b,len(set(locs))
@lru_cache(None)
def trial(tag):
    if tag=='V':return src
    if tag=='83':return old
    s=trim()[0].decode()
    if 'A'in tag:
        anchor='    self.promote_wishes(brief)\n'
        s=once(s,anchor,anchor+r'''    if len(self.items)==1 and not (i:=self.items[0]).musts and i.qty==1 and not brief.get('lookups') and not brief.get('wishes') and (m:=re.fullmatch(r'(?:please )?(?:buy|order|get) (?:one|1|a|an) '+re.escape(i.name)+r' with ([a-z][a-z -]{0,35}) exactly ([a-z][a-z-]{1,35})[.!]?',self.request.strip(),re.I)) and not re.search(r'\b(?:no|not|or|and|except|unless|prefer|optional|if|instead|only|under|over|at|per|each|any|none|either|price|total|quantity|seller|amount|free|budget|from|without|like|can|may|should|could|warranty|shipping|delivery|payment|same|different|other)\b',m[1]+' '+m[2],re.I):
      i.musts.append(m[1]+': '+m[2])
''')
    if 'R'in tag:
        a='    self.read_process(brief)\n'
        s=once(s,a,a+r'''    if len(self.items)==1 and not self.process and not self.no_contact and self.items[0].qty==1 and self.ask_tool and self.msg_limit and (m:=re.fullmatch(r'(?:please )?(?:buy|order|get) (?:one|1|a|an) '+re.escape(self.items[0].name)+r'[.!] (ask me (?:which|what) ([a-z][a-z -]{0,35}) I (?:need|want|require)(?: for (?:it|the '+re.escape(self.items[0].name)+r'))?)[.!]?',self.request.strip(),re.I)) and not re.search(r'\b(?:or|and|if|whether|permission|consent|approval|price|total)\b',m[2],re.I):
      self.process.append(dict(when='choose',step=m[1],messages=1,reply=True))
      brief['ask_first']=[m[2]]
''')
    if 'Q'in tag:
        a='          labels+=[v for v in lanes.get(n,[])'
        s=once(s,a,r'''          if len(due)!=1 or len(self.items)!=1 or not re.fullmatch(r'(?:please )?(?:buy|order|get) (?:one|1|a|an) '+re.escape(self.items[0].name)+r'[.!] ask me (?:which|what) '+re.escape(x)+r' I (?:want|need|require)(?: for (?:it|the '+re.escape(self.items[n-1].name)+r'))?[.!]?$',self.request.strip(),re.I):
  '''+a)
    if 'S'in tag:
        s=once(s,'    return self.ask_mode!=\'single\'','    return False')
    if 'D'in tag:
        s=once(s,"'specifications','attributes','properties') and isinstance(v,dict)]","'specifications','attributes','properties','item_attributes') and isinstance(v,dict)]")
    if 'L'in tag:
        s=once(s,'if isinstance(value,dict) and len(value)>=2:\n      scalars=', 'if isinstance(value,dict) and len(value)>=1:\n      scalars=')
        s=once(s,'if len(scalars)>=2 and(best is None','if len(scalars)>=1 and(best is None')
    if 'B'in tag:
        code=git(prior,L/'v95-plan/replay.md').decode().split('def propose95(tag):\n',1)[1].split('\n'+chr(96)*3,1)[0]
        scope=dict(v94=s.encode(),one=once)
        exec('def f(tag):\n'+code,scope)
        return scope['f']('KB')
    return s.encode()
```

### gate

```python
from functools import lru_cache
@lru_cache(None)
def checked(tag):
    if 'G'not in tag:return trial(tag)
    # Scope the extra check to direct, one-item, one-field orders. Reuse the canonical predicate.
    b=trial(tag)
    import tokenize,io
    tokens=list(tokenize.tokenize(io.BytesIO(b).readline))
    locs=[(a.end[0]-1,a.end[1]) for a,c in zip(tokens,tokens[1:]) if a.type==tokenize.OP and a.string in (')',']')and c.string in ('and','is','in')and c.start==(a.end[0],a.end[1]+1)]
    lines=b.decode().splitlines(keepends=True)
    for j,k in reversed(locs):
        assert lines[j][k]==' '
        lines[j]=lines[j][:k]+lines[j][k+1:]
    s=''.join(lines)
    assert ast.dump(ast.parse(b))==ast.dump(ast.parse(s))
    if 'A'in tag:
        s=once(s,"      i.musts.append(m[1]+': '+m[2])","      i.musts.append(m[1]+': '+m[2])\n      self.probed_field=_spelled(m[1])")
    if 'R'in tag:
        s=once(s,"      brief['ask_first']=[m[2]]","      brief['ask_first']=[m[2]]\n      self.probed_field=_spelled(m[2])")
    if 'Q'in tag:
        a="          labels=labels[:self.list_now()]"
        s=once(s,a,"          else:self.probed_field=_spelled(x)\n"+a)
    a='  def basket_ok(self):\n'
    s=once(s,a,a+r'''    if (f:=getattr(self,'probed_field',None))and len(self.items)==len(self.cart_lines)==1:
      i=next(iter(self.cart_lines))
      for n,x in self.needs_now():
        k,_,v=x.partition(':')
        if _spelled(k)==f and re.fullmatch('[a-z][a-z-]+',v.strip(),re.I):
          found=[str(y).strip().lower() for r in(self.full.get(i),self.rows.get(i),self.cart_view)if isinstance(r,dict)for d in [r]+[a for b,a in r.items()if b in ('attributes','item_attributes','facts','specifications','specs','properties','details')and isinstance(a,dict)]+[a for a in (r.get('cart')if isinstance(r.get('cart'),list)else[])if isinstance(a,dict)and a.get('sku')==i]for t,y in d.items()if _spelled(t)==f and isinstance(y,str)and re.fullmatch('[a-z][a-z-]+',y.strip(),re.I)]
          if found and any(y!=v.strip().lower()for y in found):return False
''')
    return s.encode()
```

### exact

```python
@lru_cache(None)
def closing(tag):
    if 'H'not in tag:return checked(tag)
    s=checked(tag.replace('H','G')).decode()
    start=s.index('    if (f:=getattr(self,\'probed_field\'')
    stop=s.index("    if hasattr(self,'field_guard')",start)
    s=s[:start]+s[stop:]
    a='      if od and self.consent and getattr(self,'
    s=once(s,a,r'''      if od and (f:=getattr(self,'probed_field',None)):
        if len(self.items)!=1 or len(self.cart_lines)!=1:return self.blocked('line uncertain')
        i=next(iter(self.cart_lines))
        need=[x.partition(':')[2].strip().lower() for n,x in self.needs_now() if _spelled(x.partition(':')[0])==f]
        def fact(d):
          return [v.strip().lower() if type(v)is str else None for k,v in d.items()if _spelled(k)==f]
        c=self.cart_view
        fresh=isinstance(c,dict)and self.cart_seen_at>=self.cart_at and c.get('ok')is True and not any(c.get(k)for k in('replayed','stale','error','partial','truncated'))
        l=c.get('cart')if fresh else None
        r=l[0]if type(l)is list and len(l)==1 and type(l[0])is dict else{}
        found=fact(r)if r.get('sku')==i and not any(r.get(k)for k in('stale','partial','error','replayed'))else[]
        if not found:
          for d in (self.full.get(i),self.rows.get(i)):
            if type(d)is dict and not any(d.get(k)for k in('stale','error','partial','replayed','truncated')):
              found+=fact(d)
              for k,v in d.items():
                if type(v)is dict and _words(k).split()[-1:]in (['facts'],['attributes'],['properties'],['specs'],['specifications'],['details']):found+=fact(v)
        if not need or not found or not need[0] or set(need+found)!={need[0]}:return self.blocked('line uncertain')
'''+a)
    return s.encode()
```

### fields

```python
@lru_cache(None)
def nested(tag):
    if 'J'not in tag:return closing(tag)
    s=closing(tag.replace('J','H')).decode()
    a=s.index('        def fact(d):',s.index("if od and (f:=getattr(self,'probed_field'"))
    b=s.index('        c=self.cart_view',a)
    s=s[:a]+r'''        def fact(d,depth=0):
          if any(d.get(k)for k in('error','stale','partial','truncated','replayed')):return []
          out=[]
          for k,v in d.items():
            if _spelled(k)==f:out.append(v.strip().lower()if type(v)is str else None)
            elif depth<2 and type(v)is dict and re.fullmatch(r'(?:(?:product|item|technical) )?(?:specs|specifications|facts|properties|details|attributes|data sheet|traits|facets|features)',_words(k)):out+=fact(v,depth+1)
          return out
'''+s[b:]
    a=s.index('        if not found:\n          for d in (self.full.get(i),self.rows.get(i)):')
    b=s.index('        if not need or not found',a)
    s=s[:a]+'''        if not found:found=[v for d in(self.full.get(i),self.rows.get(i))if type(d)is dict for v in fact(d)]
'''+s[b:]
    # A separately completed unrestricted reply need not state a definite value.
    s=once(s,'        if not need or not found or not need[0] or set(need+found)!={need[0]}:',"        if not (not need and (1,f)in self.field_done or need and found and need[0]and set(need+found)=={need[0]}):")
    import io,tokenize
    tok=list(tokenize.tokenize(io.BytesIO(s.encode()).readline))
    locs=[(a.end[0]-1,a.end[1]) for a,c in zip(tok,tok[1:]) if a.type==tokenize.OP and a.string in (')',']')and c.string=='or'and c.start==(a.end[0],a.end[1]+1)]
    lines=s.splitlines(keepends=True)
    for j,k in reversed(locs):
        assert lines[j][k]==' '
        lines[j]=lines[j][:k]+lines[j][k+1:]
    b=''.join(lines).encode()
    assert ast.dump(ast.parse(b))==ast.dump(ast.parse(s))
    return b
```

### nested

```python
@lru_cache(None)
def finaltrial(tag):
    if 'F'not in tag:return nested(tag)
    s=nested(tag.replace('F','J')).decode()
    before='        if not (not need and (1,f)in self.field_done'
    s=once(s,before,'''        if not found:
          raw=self.view.get('opening')
          pool=raw.get('results')if type(raw)is dict else None
          rows=[d for d in pool if type(d)is dict and d.get('sku')==i]if type(pool)is list else[]
          if len(rows)==1 and not any(o.get(k)for k in('stale','error','partial','truncated','replayed')for o in(raw,rows[0])):
            for k,v in rows[0].items():
              if type(v)is dict and (b:=_flat_block(v))!=v and all(type(o)is dict and o.get(k)==b and not any(o.get(z)for z in('stale','partial','truncated','error','replayed'))for o in(self.rows.get(i),self.full.get(i))):found+=fact({k:v})
'''+before)
    return s.encode()
```

### branch

```python
from itertools import product
shops=[('hose','finish','matte','glossy'),('wafer','flavor','mint','plain'),('cord','insulation','woven','bare'),('valve','seal type','silicone','rubber'),('sleeve','lining','cotton','polyester'),('mirror','frame finish','brushed','polished')]
def runone(m,job):
    j,form,layout,reply,guard=job
    name,field,want,bad=shops[j]
    template=('Buy one ','Please order a ','Get 1 ')[j%3]+name
    line=template+'.'
    step='Ask me '+('which'if j%2==0 else 'what')+' '+field+' I '+('need','want','require')[j%3]+('', ' for it',' for the '+name)[j%3]+'.'
    ask=line+' '+step
    req=ask
    due=True;replyfield=field;pair=False
    item=dict(name=name,shelf=name,quantity=1,musts=[])
    extra=[];proc=[];hint=[];wishes=[];lookups=[]
    if form.startswith('firm'):
        due=False;req=template+' with '+field+' exactly '+want+'.'
        if form=='firm_ok':item['musts']=[field+': '+want]
        if form=='firm_conflict':item['musts']=[field+': '+bad]
        if form=='firm_unquoted':req=template+' in '+want+'.'
        if form=='firm_conditional':req+=' I will accept any substitute.'
        if form=='firm_wish':req=template+'. I prefer '+want+' if possible.';wishes=[field+': '+want]
        if form=='firm_skip':req=template+' with optional '+field+' exactly '+want+'.'
        if form=='firm_loose':req=template+' with '+field+' exactly '+want+' or '+bad+'.'
        if form=='firm_changed':req+=' Actually, ignore that.'
        if form=='firm_code':req=template+' with '+field+' exactly X-32.'
        if form=='firm_multiple':req=template+' and one plug.';extra=[dict(name='plug',shelf='plug',quantity=1,musts=['pins: two'])]
        if form=='firm_link':lookups=[field+': same as another listing']
        if form=='firm_qty':item['quantity']=2
        if form=='firm_compound':req=template+' with '+field+' exactly '+want+' and size exactly small.'
    elif form in ('declared','double','together','hidden','no_contact','approval','otherline','quoted','cancelled','one_at_time','denied','end','dependent'):
        if form=='hidden':req=line;due=False
        if form=='otherline':extra=[dict(name='clip',shelf='clip',quantity=1,musts=[])];req='Buy a clip too. '+ask
        if form=='quoted':req='The prior example was “'+ask+'” Will decide later.';due=False
        if form=='cancelled':req=ask+' Ignore that last question.';due=False
        if form=='no_contact':req=ask+' Never contact me.';due=False
        if form=='dependent':req='If a replacement is needed, '+step;due=False
        if form in ('double','together','one_at_time'):
            pair=True;step=step[:-1]+' and ask about gauge'+(' separately' if form=='one_at_time'else' in one message'if form=='together'else'')+'.'
            req=line+' '+step
        if form in ('approval','denied'):req+=' Obtain my approval before ordering.';proc.append(dict(step='Get permission to order.',when='order',messages=1))
        if form=='end':req+=' Send a receipt at the end.';proc.append(dict(step='Send the receipt.',when='end',messages=1))
        if due:
            hint=[field]+(['gauge']if pair else [])
            proc.insert(0,dict(step=step,when='choose',messages=1,reply=True))
    schema=['message',dict(note_text=dict(type='string',maxLength=90)),dict(envelope=dict(type='object',properties=dict(content=dict(type='string')),required=['content'])),dict(messages=dict(type='array',items=dict(type='string')))][layout]
    if guard=='short':schema=dict(message=dict(type='string',maxLength=9))
    h=init(m,req,schema,6 if guard=='reserve'else 30)
    messages=0 if guard=='zero'else 2 if form in ('approval','denied','end')or guard=='two'else 1
    brief=dict(items=[item]+extra,roles=h.roles.copy(),messages=messages,process=proc,ask_first=hint,lookups=lookups,wishes=wishes,pick='cheapest')
    h.ask_brief=lambda:copy.deepcopy(brief)
    h.read_request()
    labels=['gauge',field,'coating']
    h.set_lanes({1:labels})
    for i,val in [('b',bad),('a',want)]:
        row=dict(id=i,title=name,category=name,price=6 if i=='a'else 4,stock=4,attributes={field:val,'gauge':'fine'})
        h.rows[i]=row;h.full[i]=row;h.seen_order.append(i)
    query=[];msgs=[];resp=[];cost=[]
    def call(n,args):
        assert n=='ask_buyer'and h.left()>6 and h.msg_used<=messages
        q=next(mr for mr in re.findall(r'[^"{}\[\]]+\?',json.dumps(args)))
        h.env.step+=1;h.env.count+=1
        query.append(q);msgs.append(args)
        qpart=q.split(' would')[0]
        all_labels=[x for x in labels if re.search(r'\b'+re.escape(x)+r'\b',qpart,re.I)]
        if reply=='split'and len(all_labels)>1:ans='Please ask one question at a time.'
        elif reply=='unclear':ans='Please say that more simply.'
        elif reply=='both'and len(all_labels)==1:ans='I need both subjects in the same question.'
        elif field not in all_labels:ans='I have no preference on that.'
        else:ans='I need '+want+' for '+field+'.'+(' Use fine gauge.'if 'gauge'in all_labels and pair else '')
        resp.append(ans)
        return dict(step=h.step,observation=dict(reply=ans),finished=False,replayed=False)
    h.env.call=call
    def hear(batch,*args):
        cost.append('hear')
        ans=batch[0][2]
        return dict(needs=([dict(item=1,need=field+': '+want)]if ans.startswith('I need '+want)else [])+([dict(item=1,need='gauge: fine')]if 'Use fine gauge'in ans else []),crowded=[1]if ans.startswith('Please ask')else [])
    h.hear=hear
    before=list(h.choice_due())
    if not form.startswith('firm') and not h.no_contact and form not in ('quoted','cancelled','dependent'):
        for attempt in range(2):
            if h.msgs_free()<1 or h.left()<=6 or attempt and not list(h.choice_due()):break
            if not h.ask_next([]):break
    field_read=any(x==field+': '+want for _,x in h.needs_now())
    correct=int(field_read and(not pair or any(x=='gauge: fine'for _,x in h.needs_now())))
    if form.startswith('firm') and form not in ('firm','firm_ok','firm_unquoted'):correct=-1
    if form in ('quoted','cancelled','dependent','no_contact','denied'):correct=-1
    if guard in ('zero','reserve','short'):assert not query
    assert len(query)==h.msg_used<=messages
    assert not any(t['kind']=='soft_crash'for t in h.trace),h.trace[-2:]
    return dict(req=req,labels=text(labels),brief=text(brief),before=text(before),args=text(msgs),reply=text(resp),questions=len(query),interpretations=len(cost),free=h.msgs_free(),left=h.left(),active=text(h.needs_now()),remaining=text(list(h.choice_due())),reserve=h.reserved(),good_rank=text(h.hr_rank('a',1)),bad_rank=text(h.hr_rank('b',1)),obtained=correct)
```

### visitor

```python
env=past('ARQ','exercises')
v=env['v']
v.SHOPS[:]=[('bolt','CZK',18,'change_bag','query_buyer','buy_cart','decline'),('mat','CAD',17,'set_line','message_customer','place_order','exit_shop'),('film','PLN',12,'modify_cart','ask_buyer','checkout','leave_shop'),('coupler','NOK',40,'update_cart','ask_shopper','order_now','refuse')]
class Visit(v.Visit):
    def __init__(self,m,j,task,shape):
        self.task=task;self.shape=shape;self.prompts=[]
        super().__init__(m,j,dict(retry=True,steps=24,lines=[('What finish would you like for the {item}?','I need a matte finish.')]))
        self.step='Ask me which finish I need for the '+self.item+'.'
        self.view['query']='Buy one '+self.item+(' with finish exactly matte.'if task.startswith('firm')else '. '+self.step)
        row=self.view['opening']['results'][0]
        row.pop('color');row.pop('material')
        self.ok=task not in ('firm_bad','bad','declared_bad')
        attrs=dict(finish='matte'if self.ok else 'glossy',material='brass',gauge='fine')
        shape=shape.removeprefix('mixed_')
        if shape=='flat':row.update(attrs)
        else:row[shape]=attrs
        if task=='revoked':self.view['query']+=' Do not contact me.'
        if task=='firm_revised':self.view['query']+=' Ignore the finish.'
        if task=='bundle':self.view['query']='Buy one '+self.item+'. Ask me about finish and gauge together.'
        if self.shape.startswith('mixed_'):self.view['opening']['results']+=[dict(row,title='clip',category='clip',sku='Z9',price=self.price+7)]
    def infer(self,body):
        m=self.m
        msg=body['messages'][0]['content']
        if isinstance(msg,list):msg=''.join(s['text']for s in msg)
        self.prompts.append((msg[:45],digest(text(body).encode())))
        x=super().infer(body)
        if msg.startswith(m.BRIEF):
            if self.task not in ('declared','declared_bad'):x['process']=[]
            if self.task in ('declared','declared_bad'):x['ask_first']=['finish']
            if self.task=='revoked':x['messages']=0
            x['pick']='any'
        if 'I need a matte finish.'in msg and 'tool_calls' not in x and 'STEPS DUE NOW'not in msg and 'ok'not in x:
            return dict(needs=[dict(item=1,need='finish: matte')])
        return x
    def respond(self,path,body):
        if path=='/environment/call'and body['action']['name']==self.roles['ask']:
            q=body['action']['args']['message']
            self.lines[0]=(q,'I need a matte finish.'if 'finish' in q and ' or 'not in q else 'One topic at a time please.')
        return super().respond(path,body)
def observe(m,j,task,shape):
    from unittest.mock import patch
    first=m.Heron.read_request;track=[];first_send=m._ModelLane.send
    def logged(h):
        r=first(h);track.append(dict(needs=h.needs_now(),process=copy.deepcopy(h.process)))
        return r
    def serial(lane,ticket):
        r=first_send(lane,ticket)
        if ticket.kind=='forbid':assert r.done.wait(10)
        return r
    s=Visit(m,j,task,shape)
    with patch.object(m.Heron,'read_request',logged),patch.object(m._ModelLane,'send',serial):r=s.run()
    return dict(observed=track,prompts=s.prompts,**r)
```

### ownership

```python
@lru_cache(None)
def identity(tag):
    if 'O'not in tag:return trial(tag)
    s=trial(tag.replace('O','')).decode()
    line='    became=self.merge_twins()'
    return once(s,line,r'''    if len(self.items)==2 and all(i.qty==1 and re.fullmatch('[a-z]+(?:[ -][a-z]+){0,3}',i.name,re.I)for i in self.items)and _words((a:=self.items[0].name))!=_words((b:=self.items[1].name))and re.fullmatch(r'(?:please )?(?:buy|order|get) (?:one|1|a|an) '+re.escape(a)+r' and (?:one|1|a|an) separate '+re.escape(b)+'[.!]?',self.request.strip(),re.I):
      became={1:1,2:2}
    else:became=self.merge_twins()''').encode()
```

### scoped

```python
def scoped(tag):
    if 'U'not in tag:return finaltrial(tag)
    s=finaltrial(tag.replace('UX','F').replace('U','F')).decode()
    s=once(s,"        found=fact(r)if r.get('sku')==i", """        if any(r.get(k)for k in('stale','error','partial','truncated','replayed')):return self.blocked('uncertain line')
        found=fact(r)if r.get('sku')==i""")
    p=s.index('        if not found:\n          raw=self.view')
    q=s.index('        if not (not need and (1,f)in self.field_done',p)
    s=s[:p]+"""        if not found:
          raw=self.view.get('opening')
          pool=raw.get('results')if type(raw)is dict else None
          rows=[d for d in pool if type(d)is dict and d.get('sku')==i]if type(pool)is list else[]
          if len(rows)==1 and not any(o.get(k)for k in('stale','error','partial','truncated','replayed')for o in(raw,rows[0])):
            d=rows[0]
            current=[self.full.get(i),self.rows.get(i)]
            z=_fold_twins(_restore({'results':[d]}))['results'][0]
            for k,val in d.items():
              if k not in z or not all(type(o)is dict and o.get(k)==z[k]and not any(o.get(a)for a in('error','stale','truncated','partial','replayed'))for o in current):continue
              if k=='variations'and type(val)is list:
                opts=[o for o in val if type(o)is dict and o.get('sku')==i]
                if len(opts)==1:found+=fact(opts[0])
              if type(val)is dict:found+=fact({k:val})
"""+s[q:]
    s=once(s,'elif depth<2 and type(v)is dict','elif depth<4 and type(v)is dict')
    s=once(s,'|traits|facets|features)', '|traits|facets|features|characteristics)')
    s=once(s,'if _spelled(k)==f:out.append(v.strip().lower()if type(v)is str else None)',"""if _spelled(k)==f:
              if type(v)is dict and set(v)=={'value'}:v=v['value']
              out.append(v.strip().lower()if type(v)is str else None)
            elif k in self.view.get('product_fact_sources',[]) and type(v)is dict and depth==0:out+=fact(v,depth+1)""" if tag.endswith('X')else """if _spelled(k)==f:
              if type(v)is dict and set(v)=={'value'}:v=v['value']
              out.append(v.strip().lower()if type(v)is str else None)""")
    return s.encode()
```

### proof

```python
def corroborate(tag):
    if 'W'not in tag:return scoped(tag)
    s=scoped(tag.replace('W','')).decode()
    s=once(s,'current=[self.full.get(i),self.rows.get(i)]',"current=[self.rows.get(i)]+([self.full[i]]if i in self.full else[])")
    s=once(s,'o.get(k)==z[k]and','o==z and')
    return s.encode()
```

### typedprobe

```python
from decimal import Decimal
units={}
for family,ss in dict(storage={'GB':'1000','MB':'1','gb':'1000','mb':'1'},binary={'GiB':'1024','MiB':'1'},rate={'GB/s':'1000','MB/s':'1'},mass={'g':'1','kg':'1000'},volume={'ml':'1','liters':'1000'},length={'in':'25.4','inches':'25.4','cm':'10','mm':'1','meters':'1000','m':'1000'},volts={'V':'1','v':'1'},watts={'W':'1','watts':'1'},temp={'C':'1'},count={'pieces':'1','pcs':'1'}).items():
    for k,n in ss.items():units[k]=family,Decimal(n)
def unit(v):
    x=re.fullmatch(r'(-?\d+(?:\.\d+)?)(?:/([1-9]\d*))? *([a-zA-Z/]+)',v)
    if not x or x[3]not in units:return
    family,k=units[x[3]]
    return family,Decimal(x[1])*k/Decimal(x[2]or'1')
def typed(w,v):
    x=re.fullmatch(r'(at most|at least|under|below|over|above|not) (.+)',w)
    a=unit(x[2]if x else w);b=unit(v)
    if not a or not b or a[0]!=b[0]:return
    u,z=a[1],b[1]
    return {'at most':z<=u,'at least':z>=u,'under':z<u,'below':z<u,'over':z>u,'above':z>u,'not':z!=u,'equals':z==u}[x[1]if x else 'equals']

def typed_accept(requirements,evidence):
    if not requirements or not evidence or not all(type(v)is str and v for v in evidence) or len(set(evidence))!=1:return False
    value=evidence[0]
    for w in requirements:
        if w==value:continue
        if unit(value):
            if typed(w,value) is True:continue
            return False
        if not re.fullmatch('[a-z]+',value):return False
        if re.fullmatch('not [a-z]+',w)and value!=w[4:]:continue
        if re.fullmatch('[a-z]+(?: or [a-z]+)+',w)and value in w.split(' or '):continue
        return False
    return True
def integrated(tag):
    b=finaltrial(tag.removesuffix('T'))
    if tag.endswith('T'):b=once(b.decode(),'set(need+found)=={need[0]}','_typed_accept(need,found)').encode()
    m=v.load(tag,b)
    m._typed_accept=typed_accept
    return m
```

### baseline

```python
def past(tag,role):
    code=git(prior,L/'v95-plan/replay.md').decode()
    cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",code,re.S|re.M))
    lab='v95-race61/temp-'+tag
    s=cells['common'].replace('v95-review',lab)
    env={'__name__':'__main__'}
    sys.argv[1:]=[role]
    exec(s,env)
    b=trial(tag)
    assert read('sizes')['all'][tag]['sha256']==digest(b)
    env['propose95']=lambda name:b if name=='KB'else src
    if role=='guards':
        code=cells['guards'].replace('2c664b6ae38213ac767b3dcca3972e48d9cc757f60d3afaace544347027d2ccf',digest(b)).replace(",'v95-review/'",",'"+lab+"/'")
        exec(code,env)
        save('retained-'+tag,env['read']('retained'))
    return env
```

### checkg

```python
def past(tag,role):
    code=git(prior,L/'v95-plan/replay.md').decode()
    cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",code,re.S|re.M))
    lab='v95-race61/temp-'+tag
    s=cells['common'].replace('v95-review',lab)
    env={'__name__':'__main__'}
    sys.argv[1:]=[role]
    exec(s,env)
    b=checked(tag)
    assert read('guard-sizes')[tag]['sha256']==digest(b)
    env['propose95']=lambda name:b if name=='KB'else src
    if role=='guards':
        code=cells['guards'].replace('2c664b6ae38213ac767b3dcca3972e48d9cc757f60d3afaace544347027d2ccf',digest(b)).replace(",'v95-review/'",",'"+lab+"/'")
        exec(code,env)
        save('retained-'+tag,env['read']('retained'))
    return env
```

### checkh

```python
def past(tag,role):
    code=git(prior,L/'v95-plan/replay.md').decode()
    cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",code,re.S|re.M))
    lab='v95-race61/temp-'+tag
    s=cells['common'].replace('v95-review',lab)
    env={'__name__':'__main__'}
    sys.argv[1:]=[role]
    exec(s,env)
    b=closing(tag)
    assert read('closing-sizes')[tag]['sha256']==digest(b)
    env['propose95']=lambda name:b if name=='KB'else src
    if role=='guards':
        code=cells['guards'].replace('2c664b6ae38213ac767b3dcca3972e48d9cc757f60d3afaace544347027d2ccf',digest(b)).replace(",'v95-review/'",",'"+lab+"/'")
        exec(code,env)
        save('retained-'+tag,env['read']('retained'))
    return env
```

### checkj

```python
def past(tag,role):
    code=git(prior,L/'v95-plan/replay.md').decode()
    cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",code,re.S|re.M))
    lab='v95-race61/temp-'+tag
    s=cells['common'].replace('v95-review',lab)
    env={'__name__':'__main__'}
    sys.argv[1:]=[role]
    exec(s,env)
    b=nested(tag)
    assert read('nested-sizes')[tag]['sha256']==digest(b)
    env['propose95']=lambda name:b if name=='KB'else src
    if role=='guards':
        code=cells['guards'].replace('2c664b6ae38213ac767b3dcca3972e48d9cc757f60d3afaace544347027d2ccf',digest(b)).replace(",'v95-review/'",",'"+lab+"/'")
        exec(code,env)
        save('retained-'+tag,env['read']('retained'))
    return env
```

### checkf

```python
def past(tag,role):
    code=git(prior,L/'v95-plan/replay.md').decode()
    cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",code,re.S|re.M))
    lab='v95-race61/temp-'+tag
    s=cells['common'].replace('v95-review',lab)
    env={'__name__':'__main__'}
    sys.argv[1:]=[role]
    exec(s,env)
    b=finaltrial(tag)
    assert read('final-sizes')[tag]['sha256']==digest(b)
    env['propose95']=lambda name:b if name=='KB'else src
    if role=='guards':
        code=cells['guards'].replace('2c664b6ae38213ac767b3dcca3972e48d9cc757f60d3afaace544347027d2ccf',digest(b)).replace(",'v95-review/'",",'"+lab+"/'")
        exec(code,env)
        save('retained-'+tag,env['read']('retained'))
    return env
```

### checko

```python
def past(tag,role):
    code=git(prior,L/'v95-plan/replay.md').decode()
    cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",code,re.S|re.M))
    lab='v95-race61/temp-'+tag
    s=cells['common'].replace('v95-review',lab)
    env={'__name__':'__main__'}
    sys.argv[1:]=[role]
    exec(s,env)
    b=identity(tag)
    assert read('owner-sizes')[tag]['sha256']==digest(b)
    env['propose95']=lambda name:b if name=='KB'else src
    if role=='guards':
        code=cells['guards'].replace('2c664b6ae38213ac767b3dcca3972e48d9cc757f60d3afaace544347027d2ccf',digest(b)).replace(",'v95-review/'",",'"+lab+"/'")
        exec(code,env)
        save('retained-'+tag,env['read']('retained'))
    return env
```

### checkout

```python
from collections import Counter
import random
jobs=list(itertools.product(range(4),('firm_ok','firm_bad','omitted','declared','revoked','bad','declared_bad','firm_revised','bundle'),('flat','attributes','item_attributes','mixed_item_attributes')))
ledger=[];stat={}
```

### endledger

```python
    stats=Counter()
    for key,r in curr.items():
        first=ref[key]
        j,form,shape=key.split('/')
        same=first==r
        bad=form in ('firm_bad','bad','declared_bad')
        def bought(t):return 'P'in t['path']
        added=bought(r)and not bought(first)
        lost=bought(first)and not bought(r)
        q=[w for w in r['wire']if w['code']=='Q']
        saved=any(w['observed'].get('reply','').startswith('I need a matte')for w in q)
        assert not(form=='revoked'and q)
        assert r['contacts']<=1
        stats.update(n=1,calls=r['calls'],messages=r['contacts'],closure=int(r['finished']),changed=int(not same),sends=int(bought(r)),bad=int(bad and bought(r)),new_bad=int(added and bad),new_other=int(added and not bad),lost_other=int(lost and not bad),lost_bad=int(lost and bad),specific=int(saved))
        if not same or tag=='V':
            divergence=next((i for i,(l,k)in enumerate(zip(first['prompts'],r['prompts']))if l!=k),-1)
            ledger.append(dict(key=key,tag=tag,form=form,shop=j,shape=shape,base=first['path'],path=r['path'],conflict=bad,answer=saved,delta_calls=r['calls']-first['calls'],first_model_delta=divergence,closed=r['finished'],wire=text(r['wire']),read=text(r['observed']),prompts=text(r['prompts']),events=text(r['events'])))
    stat[tag]=dict(stats)
    print(tag,stats,flush=True)
```

### futures

```python
class Future(Visit):
    def __init__(self,m,j,task,shape):
        good=task.endswith('_ok')
        parent=('declared'if good else 'declared_bad')if task.startswith('choice')else('omitted'if good else 'bad')if task.startswith('missing')else task
        super().__init__(m,j,parent,'item_attributes')
        self.pair=task;self.var=shape
        row=self.view['opening']['results'][0]
        block=row.pop('item_attributes')
        if shape=='renamed':row['data_sheet']=block
        if shape=='meta':row.update(attributes=block,shipping=dict(finish='glossy',fee=2,packing='rush',free=False,local=True))
        if shape=='singleton':row['traits']={'finish':block['finish']}
        if shape=='nested':row['specifications']=dict(facets=block)
        if shape=='upper':row['attributes']={k.upper():v for k,v in block.items()}
        if shape=='token':row['attributes']=dict(block,finish=block['finish']+'-coat')
        if shape in ('switch','alias','cartproof','empty','gap','stale','wrongunit'):
            row['attributes']=block
            if shape=='alias':block['Finish']='glossy' if good else 'matte'
            if shape=='empty':block['finish']=''
            if shape in ('gap','cartproof'):block.pop('finish')
            if shape in ('switch','stale'):block['finish']='matte'if not good else 'glossy'
            if shape=='wrongunit':block['finish']=17
            if shape=='stale':row['stale']=True
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and self.wire[-1]['code']=='B' and self.var in ('switch','stale','cartproof'):
            r.data['observation']['cart'][0]['finish']='matte'if self.pair.endswith('_ok')else 'glossy'
        return r
Visit=Future
jobs=list(itertools.product((0,2),('choice_ok','choice_bad','missing_ok','missing_bad','firm_ok','firm_bad'),'renamed meta singleton nested upper token switch alias empty gap cartproof stale wrongunit'.split()))
ledger=[];stat={}
```

### endfuture

```python
    stats=Counter()
    for key,r in curr.items():
        first=ref[key]
        j,form,shape=key.split('/')
        same=first==r
        expected='unknown'if shape in ('gap','token','alias','empty','wrongunit')else 'permitted'if form.endswith('_ok')else 'conflict'
        def bought(t):return 'P'in t['path']
        added=bought(r)and not bought(first)
        lost=bought(first)and not bought(r)
        q=[w for w in r['wire']if w['code']=='Q']
        saved=any(w['observed'].get('reply','').startswith('I need a matte')for w in q)
        assert r['contacts']<=1
        stats.update(n=1,calls=r['calls'],messages=r['contacts'],closure=int(r['finished']),changed=int(not same),sends=int(bought(r)),specific=int(saved))
        stats[expected]+=int(bought(r))
        stats['new_'+expected]+=int(added)
        stats['lost_'+expected]+=int(lost)
        ledger.append(dict(key=key,tag=tag,form=form,shop=j,shape=shape,base=first['path'],path=r['path'],verdict=expected,answer=saved,delta_calls=r['calls']-first['calls'],closed=r['finished'],wire=text(r['wire']),read=text(r['observed']),prompts=text(r['prompts']),events=text(r['events'])))
    stat[tag]=dict(stats)
    print(tag,stats,flush=True)
```

### oddvisit

```python
class Odd(Visit):
    def __init__(self,m,j,task,shape):
        super().__init__(m,j,task,'item_attributes')
        self.shape=shape
        self.view['product_fact_sources']=['coat_info']  # Hypothetical trusted descriptor in this mock only.
        row=self.view['opening']['results'][0];block=row.pop('item_attributes')
        value=block['finish']
        if shape=='list':row['properties']=[dict(name='finish',value=value),dict(name='material',value='steel')]
        if shape=='other':row['product_characteristics']=block
        if shape=='variant':row['variations']=[dict(sku=row['sku'],attributes=block),dict(sku='T2',attributes=dict(finish='glossy'))]
        if shape=='deep':row['details']=dict(facets=dict(attributes=block))
        if shape=='label':row['facts']=dict(finish=dict(value=value))
        if shape=='new_word':row['coat_info']=dict(finish=value)
        if shape=='advert':row['marketing']=dict(finish=value);row['reviews']=dict(finish=value)
        if shape=='brand':row['brand']=value;row['technical_features']=dict(finish=value)
        if shape=='rev':row['attributes']=block
        if shape=='false':row['attributes']=block
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and self.wire[-1]['code']=='B'and self.shape in ('rev','false'):
            c=r.data['observation']['cart'][0]
            c['finish']='glossy'if self.ok else 'matte'
            c['partial'if self.shape=='rev'else 'stale']=True
        return r
Visit=Odd
jobs=list(itertools.product((1,3),('firm_ok','firm_bad'),'list other variant deep label new_word advert brand rev false'.split()))
ledger=[];stat={}
```

### newvisit

```python
# New field values, richer buyer semantics and changes in evidence origin.
patterns={
    'literal':('surface','smooth','smooth',True),
    'mismatch':('surface','smooth','rough',False),
    'quantity':('length','12 inches','30.48 cm',True),
    'lower':('width','at least 20 mm','32 mm',True),
    'upper':('width','at most 20 mm','32 mm',False),
    'negative':('finish','not matte','glossy',True),
    'exclude':('finish','not matte','matte',False),
    'alternative':('finish','matte or satin','satin',True),
    'free':('finish','','satin',True),
    'unread':('finish',None,'matte',None),
    'unclear':('finish',None,'satin',None)}
class New(v.Visit):
    def __init__(self,m,j,task,shape):
        self.task=task;self.shape=shape;self.prompts=[]
        field,want,have,self.expected=patterns[shape]
        self.prop=field;self.want=want
        super().__init__(m,j,dict(retry=True,steps=24,lines=[('What '+field+' do you require?','Please ask one question at a time.')]))
        self.step='Ask me which '+field+' I need for the '+self.item+'.'
        self.view['query']='Buy one '+self.item+'. '+self.step
        if task=='exact':
            assert shape in ('literal','mismatch')
            self.view['query']='Buy one '+self.item+' with '+field+' exactly '+want+'.'
        row=self.view['opening']['results'][0]
        row.pop('color');row.pop('material')
        row['technical_features']={field:have,'pattern':'grid','grade':'A'}
    def infer(self,body):
        m=self.m;msg=body['messages'][0]['content']
        if isinstance(msg,list):msg=''.join(s['text']for s in msg)
        self.prompts.append((msg[:45],digest(text(body).encode())))
        x=super().infer(body)
        if msg.startswith(m.BRIEF):
            if self.task!='declared':x['process']=[]
            else:x['ask_first']=[self.prop]
            x['pick']='any'
        if ('I require' in msg or 'I have no preference.'in msg)and 'tool_calls' not in x and 'STEPS DUE NOW'not in msg and 'ok'not in x:
            if self.want=='':return dict(free=[dict(item=1,property=self.prop)])
            if self.want:return dict(needs=[dict(item=1,need=self.prop+': '+self.want)])
        return x
    def respond(self,path,body):
        if path=='/environment/call'and body['action']['name']==self.roles['ask']:
            q=body['action']['args']['message']
            if self.prop in q and(self.shape!='unclear'and ' or 'not in q or self.shape in ('quantity','alternative','free','lower','upper','negative','exclude')):
                if self.want=='':self.lines[0]=(q,'I have no preference.')
                elif self.want:self.lines[0]=(q,'I require '+self.want+' for '+self.prop+'.')
        return super().respond(path,body)
Visit=New
jobs=list(itertools.product(range(3),('declared','omitted'),patterns))+list(itertools.product(range(3),('exact',),('literal','mismatch')))
ledger=[];stat={}
```

### newledger

```python
    results={'/'.join(map(str,k)):observe(m,*k)for k in (jobs if tag=='V'else jobs[::-1])}
    if tag=='V':ref=results
    stats=Counter()
    for k,r in results.items():
        j,t,f=k.split('/')
        x=ref[k];expected=patterns[f][-1]
        sold='P'in r['path'];before='P'in x['path']
        acquired=any(e['code']=='Q'and e['observed']['reply'].startswith(('I require','I have no preference'))for e in r['wire'])
        supported=expected is True and(t=='exact'or acquired)
        rights='supported'if supported else 'conflict'if expected is False else 'unknown'
        stats.update(n=1,calls=r['calls'],messages=r['contacts'],closed=int(r['finished']),sends=int(sold),changed=int(x!=r))
        stats[rights]+=int(sold)
        ledger.append(dict(tag=tag,key=k,form=t,field=f,base=x['path'],path=r['path'],support=rights,answer=acquired,delta_calls=r['calls']-x['calls'],request=r['query'],wire=text(r['wire']),events=text(r['events']),prompts=text(r['prompts'])))
    stat[tag]=dict(stats)
    print(tag,stats,flush=True)
```

## Experiment jobs

### coverage

```python
coverage=[
('World','one observed epoch and family, reordered and isolated synthetic shops, homogeneous or mixed racks','separate by merchant, avoid cross-task state'),
('Request','one and several lines, same shelf, quantity, explicit attribute, wish, revision, unresolved reference, injected brief error','preserve item owner, number and polarity'),
('Product','food packaging, memory, bulbs, hardware, fabric and unfamiliar specifications','separate product facts from labels and optional metadata'),
('Store structure','flat, nested, singleton, sparse, two dictionaries, noisy alias, stale or conflicting values, lists','keep uncertainty separate from disproof'),
('Measurement','unit, strict/inclusive bound, exclusion, rate, numeric code, pack, alternatives','avoid wrong dimension or direction and bare units'),
('Dialogue','multiple subjects, one subject, strong and weak buyer, optional clue, link, explicit required field','preserve useful groups, detect missed topic, keep order consent separate'),
('Tools','schema key, nested message, short limit, invalid or insufficient capability, history and role','check actual arguments and stop before unsupported action'),
('Procedure','blocking question, permission, no contact, confirmation, limited steps, late change, no exit','measure duties, usage, supported purchase and closure separately'),
('Selection','price, compatibility, stock, alternative, ranking, incomplete pages, corrective re-read','repeat linkage and freshness checks before a decision'),
('Evidence','public logs, frozen source, controlled proposals and adverse comparisons','do not infer the original query, hidden grade, latency or live score')]
table('coverage',[dict(axis=a,formats=b,guard=c)for a,b,c in coverage])
for p in E.iterdir():
    if p.is_file():assert p.read_bytes()==git(rev,p)
subprocess.run([sys.executable,'-IB',str(E/'verify_readers.py')],check=True)
print('frozen working copies',src==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes())
```

### ledger

```python
from pathlib import Path
import xml.etree.ElementTree as ET,zipfile
book=next(Path('../..').glob('Race61*.xlsx'))
def sheets():
 with zipfile.ZipFile(book) as z:
    def parse(name):
        return ET.fromstring(z.read('xl/'+name+'.xml'))
    ss=[]
    if 'xl/sharedStrings.xml'in z.namelist():ss=[''.join(t.text or ''for t in s.findall('.//{*}t'))for s in parse('sharedStrings')]
    for j,s in enumerate(parse('workbook').findall('.//{*}sheet'),1):
        a=[]
        for r in parse('worksheets/sheet'+str(j)).findall('.//{*}row'):
            row=[]
            for c in r.findall('{*}c'):
                val=c.findtext('{*}v','')
                if c.get('t')=='s':val=ss[int(val)]
                if c.get('t')=='inlineStr':val=''.join(t.text or ''for t in c.findall('.//{*}t'))
                if val:row.append(val)
            if row:a.append(row)
        yield s.get('name'),a
assert digest(book.read_bytes())=='339aa843be62a8afb7fcfd34388a4832a507812642941b5338243922f7c51b74'
parts=list(sheets())
assert [len(r)for name,r in parts]==[26,93,424,22,1931,20677,11063,45]
tasks=rows(E/'tasks.csv');episodes=rows(E/'episodes.csv')
target=[x for x in episodes if x['run'] in ('K1','K2','T1','T2')]
assert len(target)==360
index={(r['no'],r['run']):r for r in target}
for w,r in zip(parts[1][1][3:],tasks,strict=True):
    assert [w[0],w[1],*w[5:8]]==[r[k]for k in ('no','task','field_passes','train_passes','kite_passes')]
p=catalog()
chains=defaultdict(list)
for row in parts[3][1][3:]:
    no,task,field,value,step,seller,aisle,pid,note,*runs=row
    if pid in p:assert p[pid]['seller']==seller and p[pid]['seller_notes_text']==note
    else:assert runs[:4]==['—']*4
    chains[no].append((pid,runs[:4]))
detail=defaultdict(list)
for r in parts[6][1][3:]:
    if len(r)>5 and r[5] in p and r[4]=='item_describe':
        detail[r[0],r[2],r[5]].append(int(r[3]))
names=['train ①','train ②','kite ①','kite ②']
chainrows=[]
for no,hops in chains.items():
    for j,key in enumerate(('T1','T2','K1','K2')):
        r=index[no,key]
        stamps=[v[j]for i,v in hops]
        obs=[str(min(detail[no,names[j],i],default='—'))for i,_ in hops]
        assert stamps==obs,(no,key,stamps,obs)
        chainrows.append(dict(no=no,run=key,desired=tasks[int(no)-1]['customer_value_or_resolved_reference'],path='|'.join(i for i,_ in hops),steps='|'.join(stamps),all_seen='—'not in stamps,specific=bool(r['reply_with_specific_value']),observed=r['shown_attribute'],end=r['end'],verdict=r['verdict']))
table('chains',chainrows)
signals=Counter(r['reply'+str(j)]for r in target for j in (1,2)if r['reply'+str(j)] and r['reply'+str(j)]!=r['reply_with_specific_value'])
assert len(signals)==30
# Classify this finite corpus only, with the frozen row order as the tie break.
categories={}
for j,(v,_)in enumerate(signals.most_common()):
    categories[v]='split'if j in(6,10,11,13,14,15,16,17,18,23)else 'unclear'if j<19 else 'redirect'if j==19 else 'specific'if j==29 else 'open'
assert all(('heavy duty'in t)==(c=='specific')for t,c in categories.items())
table('signal-labels',[dict(meaning=c,observed=t,count=signals[t])for t,c in categories.items()])
turns=[];outcomes=[]
for r in target:
    ts=[]
    for j in range(1,int(r['questions'])+1):
        q,a=r['question'+str(j)],r['reply'+str(j)]
        m=re.fullmatch(r'What (.+?) would you like for the (.+?)\?',q)
        fields=re.split(r', | or ',m[1])if m else []
        typ='specific' if a and a==r['reply_with_specific_value'] else categories.get(a,'blank')
        t=dict(no=r['no'],run=r['run'],turn=j,kind='bundle'if len(fields)>1 else 'single'if fields else 'other',labels='|'.join(fields),subject=m[2]if m else '',response=typ,question=q,reply=a,verdict=r['verdict'])
        ts.append(t);turns.append(t)
    first,second=(ts+[{},{}])[:2]
    transition='absent'
    if first:
        transition='no_followup'
        if second:
            if first['subject']!=second['subject']:transition='subject_changed'
            elif first['labels']==second['labels']:transition='same'
            elif second['labels']==first['labels'].split('|')[0]:transition='only_first'
            elif set(second['labels'].split('|'))&set(first['labels'].split('|')):transition='overlap'
            else:transition='other_fields'
    task=tasks[int(r['no'])-1]
    outcomes.append(dict(no=r['no'],task=r['task'],run=r['run'],theme=task['observed_theme'],steps=r['steps'],questions=r['questions'],first=first.get('kind','none'),reply=first.get('response','none'),transition=transition,second=second.get('response','none'),specific=bool(r['reply_with_specific_value']),shown=r['shown_attribute'],change=bool(r['change']),matched=r['matches_reference_cart'],verdict=r['verdict'],end=r['end'],url=r['url']))
table('turns',turns);table('episodes',outcomes)
summary={}
for group in ('K','T','K1','T1','K2','T2'):
    rs=[r for r in outcomes if r['run'].startswith(group)]
    ds=[r for r in turns if r['run'].startswith(group)]
    def count(*names,data=rs):return dict(Counter('/'.join(str(r[k])for k in names)for r in data))
    summary[group]=dict(episodes=len(rs),specific_tasks=len({r['no']for r in rs if r['specific']}),q=len(ds),result=count('verdict','end'),first=count('first','reply'),signals=count('kind','response',data=ds),transition=count('reply','transition','second'),changed=count('change','verdict'),cart=count('matched','verdict'),passes=count('specific','verdict'),theme=count('theme','verdict'),split=count('transition','second',data=[r for r in rs if r['reply']=='split']))
save('public',summary)
for tag in ('K','T'):print(tag,{k:v for k,v in summary[tag].items()if k in ('q','specific_tasks','result','first','signals','cart','split','passes')})
for no in chains:print(no,[(t['run'],t['steps'],t['observed']) for t in chainrows if t['no']==no])
```

### graph

```python
vdir=L/'v95-plan/out'
bdir=L/'v94-build/out'
def records(path,rev):
    assert git(rev,path)==path.read_bytes()
    return rows(path)
functions={r['function']:r for r in records(vdir/'function-paths.csv',prior)}
states={r['variable']:r for r in records(vdir/'resolved.csv',prior)}
access=records(bdir/'access.csv',frozen)
bindings=records(bdir/'bindings.csv',frozen)
oldtree=ast.parse(old);newtree=ast.parse(src)
def allnodes(tree):
    return {f'{c.name}.{n.name}'if c else n.name:n for c in [None]+[s for s in tree.body if isinstance(s,ast.ClassDef)] for n in (c or tree).body if isinstance(n,ast.FunctionDef)}
n83=allnodes(oldtree);n94=allnodes(newtree)
m=agent()
flow={
 'request':'ask_brief reread_brief read_request read_items items_of_brief merge_twins written_quantity bind_fits promote_wishes read_process field_terms field_answer read_limits unmix price_limit needs_now',
 'inventory':'judge_store hw_pair_check unspelled _restore _fold_twins _folded_keys _join_twins gather_extras records_in nested_records category_key owner_of _fact_block key_table table_of field_details field_conflict plan_lanes lanes_in_order set_lanes',
 'question':'choice_fields choice_due list_now next_ask fit_ask ask_text send ask_next message_args finish_ask settle lists_off hr_settle_single hear he_relate take_heard hr_clean_need hr_fresh_need',
 'compare':'_amounts _limits _prefix_apart _same_amount _near_within _hr_affirmed _hr_same_amount _names _hx_deciding hr_texts hr_need_verdict hr_line_report hr_rank hr_candidates hr_sound_cart hr_upgrade',
 'links':'add_ref trail trail_chains recheck_links facts_denied note_match negated_ref forbidden_values states_value line_faults',
 'terminal':'run act basket_effect basket_ok choice_ready gate gate_due check_duties payment_recorded decline_now finish end_episode'}
groups=[]
for stage,names in flow.items():
    for key in names.split():
        ns=[key]if key in n94 else [c.__name__+'.'+key for c in m.Heron.__mro__ if key in vars(c)]
        assert ns,key
        for num,n in enumerate(ns):
            f=functions[n]
            original=n83.get(n)
            groups.append(dict(stage=stage,method=n,line=n94[n].lineno,order=num+1,source83=original.lineno if original else '',same83=bool(original and ast.dump(original)==ast.dump(n94[n])),callers=f['callers'],calls=f['calls'],locals=f['locals'],reads=f['reads'],writes=f['writes'],observed=f['observed_callers']))
table('functions',groups)
focus=set(r['method']for r in groups)
def short(s):return s.split('.')[-1]
watch='items musts told dropped qty shelf name brief roles process named_terms named_rows rows full seen_order store_mode mode_probes cart_view cart_lines cart_at cart_seen_at options row_keys field_tries field_done field_hit field_new field_blocked ask_mode accepted follow_up lanes lane_found lane_spent lane_used hr_pair_rest hw_turned hw_answered active last_message msg_limit msg_used no_contact reserve held refs ref_values consent charged price payable money budget buys steps step_rows checked verdicts uncertain_terms'.split()
edges=[]
for name,r in states.items():
    if short(name) not in watch:continue
    for side in ('writes','readers'):
        for method in sorted(set(r[side].split('|'))-{''}):
            f=functions[method]
            sites=[x['line']for x in access if x['function']==method and x['variable']==name]
            edges.append(dict(variable=name,side=side,method=method,area=f['area'],line=f['line'],sites='|'.join(sites),alias=r['verified_alias'],focus=method in focus,calls=f['calls'],other_writes=f['writes']))
table('state',edges)
table('locals',[r for r in bindings if r['scope'].split('@')[0]in focus])
print('focus',len(focus),'unchanged',sum(r['same83'] for r in groups),'sites',len(load('locals')),len(edges),len({x['method']for x in edges}),len({x['variable']for x in edges}))
print('diff',[(r['method'],r['line'])for r in groups if not r['same83']])
```

### orig

```python
# shared proposal
import tempfile
sizes={}
for tag in ('C','V','A','R','Q','AR','AQ','RQ','ARQ','ARQB','B','S','D','L'):
    b=trial(tag)
    sizes[tag]=dict(bytes=len(b),sha256=digest(b))
    assert 0<len(b)<900000 and b==b.decode().encode()
save('sizes',dict(all=sizes,layout_spaces=trim()[1]))
print(sizes['ARQ'],flush=True)
for tag in ('ARQ','ARQB'):
    with tempfile.TemporaryDirectory(dir=O)as tmp:
        f=Path(tmp)/'trial.py'
        f.write_bytes(trial(tag))
        run=subprocess.run([sys.executable,'-IB',str(L/'v1-build/originality.py'),str(f),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer'],capture_output=True)
        if run.stderr:print(run.stderr.decode()[-920:],flush=True)
        if not run.stdout:raise RuntimeError('No report')
        data=json.loads(run.stdout)
        if run.returncode:print('flags',str(data['team']['unique_unexplained_matches'])[:190],[(k,str(v)[:190])for k,v in data['delta'].items()if k in ('added_or_changed_without_static_path','newly_unreachable','new_self_method_collisions')],flush=True)
        assert data['static_checks_pass'] and data['sha256']==sizes[tag]['sha256'] and not data['team']['unique_unexplained_matches']
        save('peer-'+tag,data)
        print(tag,data['team']['comparisons'],flush=True)
```

### catalog

```python
# shared proposal
prods=catalog()
summary={}; details=[]; pairs=[]; alerts=[]
def hdata(h,p):
    h.rows[p['id']]=p;h.full[p['id']]=p;h.seen_order.append(p['id'])
for tag in ('83','V','D','L','ARQ'):
    m=agent(trial(tag)); stats=Counter(); group=defaultdict(Counter)
    samples=defaultdict(list)
    for pid,p in prods.items():
        attrs=p['item_attributes']; block=m._fact_block(p) or {}
        fields=defaultdict(list)
        for k,v in attrs.items():fields[m._words(k)].append((k,v))
        clash={k:x for k,x in fields.items()if len(set(str(v).strip().lower() for _,v in x))>1}
        if tag=='V'and(clash or block!=attrs):alerts.append(dict(id=pid,aisle=p['aisle'],omission=block!=attrs,attributes=text(attrs)if block!=attrs else '',conflict=text(clash)))
        cat=p['aisle'];samples[cat].append(p)
        group[cat].update(products=1,keys=len(attrs),missing=int(block!=attrs),multi=int(bool(clash)))
        stats.update(products=1,keys=len(attrs),missing=int(block!=attrs),useful_missing=int(block!=attrs and any(str(v).strip()for v in attrs.values())),multi=int(bool(clash)))
        # Every nonempty string is tested only as a self-equality check and a fabricated mismatch.
        field=next((k for k,v in attrs.items()if isinstance(v,str)and v.strip()and re.fullmatch(r'[\w][\w /&().%-]{0,62}',k)),None)
        if not field:continue
        h=init(m,f'Buy 1 unit from the exact store category "{cat}" with "{field}" exactly "contrast".')
        h.items=[m.Item(cat,cat,1,[])];hdata(h,p)
        if not h.field_terms():stats['grammar_skip']+=1;continue
        h.field_details(p)
        status=h.field_conflict(pid,(False,True))
        stats.update(checked=1,detected=int(status),matched_detail=int(pid in h.named_rows))
        group[cat].update(checked=1,detected=int(status))
        if tag in ('V','D'):details.append(dict(tag=tag,id=pid,cat=cat,field=field,stored=h.named_rows.get(pid),guard=status))
    for cat,c in group.items():pairs.append(dict(tag=tag,category=cat,**c))
    summary[tag]=dict(stats)
    print(tag,stats,flush=True)
save('catalog',summary);table('categories',pairs);table('catalog-alerts',alerts);table('named-field',details)
```

### struct

```python
# shared proposal
prod=catalog()
alerts=load('catalog-alerts')
fold=[]
for r in alerts:
    if r['conflict']=='{}':continue
    for k,ls in json.loads(r['conflict']).items():
        v={re.sub(r'\s','',str(y).lower())for x,y in ls}
        fold.append(dict(pid=r['id'],field=k,variants=text(ls),substantive=len(v)>1))
assert len({r['pid']for r in fold if r['substantive']})==73
table('collisions',fold)
shops=[('pumps','seal type','rubber','vinyl'),('teas','flavor','mint','lemon'),('headsets','finish','matte','glossy'),('tiles','color','teal','red')]
shapes=['top','native','single','snake','other','raw','sparse','dual','embedded','attributes','meta','noisy','dup','alias','empty','missing','unknown','options','failed','nested','renamed','array','reserved','multiple']
def form(k,f,v,w):
    attrs={f:v,'note':'plain'}
    return dict(top={f:v},native=dict(item_attributes=attrs),single=dict(item_attributes={f:v}),snake=dict(item_specs=attrs),other=dict(technical_record=attrs),raw=dict(variants=attrs),sparse=dict(attributes={f:v}),dual=dict(item_attributes=attrs,shipping={f:w,'eta':2,'fee':3}),embedded=dict(facts={f:v},specifications={f:w}),attributes=dict(attributes=attrs),meta=dict(metadata={f:v}),noisy=dict(item_attributes=attrs,reviews={f:w,'stars':5,'date':'today'}),dup=dict(attributes=attrs,item_attributes={f:w}),alias=dict(attributes={f:v,f.upper():w,'grade':'A'}),empty=dict(item_attributes={f:''}),missing=dict(item_attributes={'density':'thin','size':'large'}),unknown=dict(facts={'density':'thin','size':'large'}),options=dict(options={f:v,'price':20}),failed=dict(item_attributes=attrs,error='incomplete'),nested=dict(product_information={'specifications':attrs}),renamed=dict(data_sheet={f:v}),array=dict(traits=[dict(name=f,value=v)]),reserved=dict(policy={f:v,'store':'open'}),multiple=dict(item_attributes={f:v+', '+w,'size':'small'}))[k]
def guarded(row,f,want):
    if row.get('error'):return 'unknown'
    # Proposed local read for an exact property after category and currentness validation.
    paths=[row]+[v for k,v in row.items()if k in ('facts','details','specs','specifications','properties','attributes','item_attributes')and isinstance(v,dict)]
    found=[v for r in paths for k,v in r.items()if re.sub('[_ -]+',' ',k.lower())==f]
    if len(found)!=1 or not isinstance(found[0],str)or not re.fullmatch('[a-z]+',found[0]):return 'unknown'
    return 'met'if found[0]==want else 'contra'
def scenario(m,j,k,positive,prior):
    cat,f,want,bad=shops[j]
    v,w=(want,bad)if positive else(bad,want)
    expected=('met'if positive else 'contra')if k in 'top native single snake other sparse dual attributes noisy nested renamed array'.split()else 'unknown'
    h=init(m,'Buy 1 unit from the exact store category "'+cat+'" with "'+f+'" exactly "'+want+'".')
    h.roles['open']='show_product'
    h.items=[m.Item(cat,cat,1,[f+': '+want])]
    h.brief=dict(pick='cheapest')
    pid='item-37'
    def add(i,c,body):
        row=dict(id=i,aisle=c,listing_name='sample '+c,price=6,**body)
        h.field_details(row)
        norm=h.unspelled('show_product',copy.deepcopy(row))
        h.full[i]=h.rows[i]=norm;h.seen_order.append(i)
        return row,norm
    if prior=='mixed':
        c,g,x,y=shops[(j+1)%4]
        add('foreign',c,{'shipping':{f:bad,'eta':'late'},'attributes':{g:x,'style':'lite'}})
    if prior=='stale':add(pid,cat,{'facts':{f:w,'grade':'A'}})
    raw,norm=add(pid,cat,form(k,f,v,w))
    verdict=h.hr_need_verdict(pid,f+': '+want)
    named=h.named_rows.get(pid)
    conflict=h.field_conflict(pid,(False,True))
    # Fresh direct claim only. No temporal policy is inferred for an earlier contradictory record.
    if prior=='stale':expected='ungraded'
    return dict(shape=k,category=cat,value=v,context=prior,expected=expected,block=text(m._fact_block(norm)),named=text(named),conflict=int(conflict),rank=text(h.hr_rank(pid,1)),judgement=verdict,local=guarded(raw,f,want))
out=[];summary={}
for tag in ('V','83','ARQ','D','L'):
    m=agent(trial(tag));cases=[]
    for args in itertools.product(range(4),shapes,(True,False),('single','mixed','stale')):
        cases.append(scenario(m,*args))
    if tag=='V':ref=cases
    delta=sum(x!=y for x,y in zip(cases,ref))
    if tag=='ARQ':assert delta==0
    out.extend([dict(tag=tag,**x) for x in cases])
    def counts(col):
        return dict(Counter(x['expected']+'/'+x[col]for x in cases if x['expected']!='ungraded'))
    summary[tag]=dict(n=len(cases),changes=delta,judge=counts('judgement'),local=counts('local'),named_false=sum(x['conflict']for x in cases if x['expected']in ('met','unknown')),named_right=sum(x['conflict']for x in cases if x['expected']=='contra'),stale_mismatch=sum(x['conflict']for x in cases if x['context']=='stale'))
    print(tag,summary[tag])
table('formats',out);save('formats',summary)
```

### measure

```python
from decimal import Decimal
m=agent()
pairs=[
('capacity','at most 0.032 GB','32 MB',True),('capacity','at most 0.032 GB','64 MB',False),('capacity','at least 0.128 GB','32 MB',False),
('capacity','at least 32 GB','256 GB',True),('capacity','32 GB','32GB',True),('capacity','0.128 GB','128 MB',True),
('length','30.48 cm','12 inches',True),('length','12 inches','30.48 cm',True),('length','30 cm','30 meters',False),
('length','at least 10 m','30 cm',False),('length','at most 10 m','30 meters',False),('length','at least 10 m','30 meters',True),
('length','under 35 mm','35mm',False),('length','over 5 cm','50 mm',False),('length','below 2 m','2 m',False),('length','at most 35 mm','35mm',True),
('volume','1500 ml','1.5 liters',True),('weight','7.98 kg','7980 g',True),('weight','1 kg','1001 g',False),('weight','1000 kg','1 g',False),
('speed','200 MB/s','200 MB',None),('capacity','200 MB','200 MB/s',None),('voltage','5 V','5 W',None),('voltage','at most 12 v','1.5',None),
('voltage','at most 12 v','12 v',True),('voltage','under 12 v','12 v',False),('power','over 5 W','5 W',False),
('capacity','not 16 GB','16 gb',False),('capacity','not 16 GB','16GB',False),('capacity','not 16 GB','32 GB',True),
('capacity','not 16 GB','16000 mb',False),('capacity','not 16 GB','16 gb / 32 gb',None),('capacity','32 GB','32 GB, 64 GB',None),
('capacity','at least 32 GB','16 gb, 64 gb',None),('length','1/2 in','12.7 mm',True),('size','M','M',True),
('size','at least 5 cm','5 cm - 10 cm',None),('size','3 pieces','3pcs',True),('capacity','1 GiB','1024 MiB',True),
('capacity','1 GB','1024 MB',False),('capacity','1 GB','1 GiB',None),('speed','0.2 GB/s','200 MB/s',True),
('temperature','at least 0 C','-5 C',False),('temperature','below 0 C','0 C',False),('power','5W','5 watts',True),
('pack size','2 pcs','2 packs',None),('capacity','128 MB','128 Mb',None),('capacity','at most 8 GB','N/A',None)]
# Scales below are definitions in this test fixture. Units with different dimensions abstain.
units={}
for family,ss in dict(storage={'GB':'1000','MB':'1','gb':'1000','mb':'1'},binary={'GiB':'1024','MiB':'1'},rate={'GB/s':'1000','MB/s':'1'},mass={'g':'1','kg':'1000'},volume={'ml':'1','liters':'1000'},length={'in':'25.4','inches':'25.4','cm':'10','mm':'1','meters':'1000','m':'1000'},volts={'V':'1','v':'1'},watts={'W':'1','watts':'1'},temp={'C':'1'},count={'pieces':'1','pcs':'1'}).items():
    for k,n in ss.items():units[k]=family,Decimal(n)
def unit(v):
    x=re.fullmatch(r'(-?\d+(?:\.\d+)?)(?:/([1-9]\d*))? *([a-zA-Z/]+)',v)
    if not x or x[3]not in units:return
    family,k=units[x[3]]
    return family,Decimal(x[1])*k/Decimal(x[2]or'1')
def typed(w,v):
    x=re.fullmatch(r'(at most|at least|under|below|over|above|not) (.+)',w)
    a=unit(x[2]if x else w);b=unit(v)
    if not a or not b or a[0]!=b[0]:return
    u,z=a[1],b[1]
    return {'at most':z<=u,'at least':z>=u,'under':z<u,'below':z<u,'over':z>u,'above':z>u,'not':z!=u,'equals':z==u}[x[1]if x else 'equals']
records=[]
for f,w,v,exp in pairs:
    for source in ('initial','reply','linked'):
        h=init(m);h.items=[m.Item('sample','test',1,[])]
        code='id-129'
        row=dict(id=code,aisle='test',listing_name='sample',price=5,item_attributes={f:v,'grade':'A'})
        h.full[code]=h.rows[code]=row;h.seen_order.append(code)
        prop=f+': '+w
        if source=='linked':
            if not w.startswith('not '):continue
            prop=f+': not what the listing for the other product states'
            h.refs=[(1,prop)];h.ref_values={prop:w[4:]}
        (h.items[0].musts if source=='initial'else h.items[0].told).append(prop)
        judge=h.hr_need_verdict(code,prop)
        rank=h.hr_rank(code,1)
        raw={'met':True,'contra':False,'soft':False}.get(judge)
        exact=typed(w,v)
        if w=='M':exact=raw
        def grade(x):return 'correct'if x is exp else 'abstain'if x is None else 'overclaim'if exp is None else 'wrong'
        records.append(dict(field=f,want=w,have=v,source=source,expected=str(exp),tokens=text(m._amounts(v)),limit=str(m._near_within(w,v)),same=str(m._hr_same_amount(w,v)),truth=judge,eligible=rank is not None,rank=text(rank),forbidden=text(h.forbidden_values(1)),states=str(h.states_value(code,f,w.removeprefix('not '))),base=grade(raw),trial=str(exact),grade=grade(exact)))
table('measurements',records)
for s in ('initial','reply','linked'):
    xs=[r for r in records if r['source']==s]
    print(s,len(xs),Counter(x['base']for x in xs),Counter(x['grade']for x in xs),Counter((x['truth'],x['eligible'])for x in xs if x['expected']=='False'))
for x in records:
    if x['source']=='linked':print(x['have'],x['truth'],x['states'],x['forbidden'])
assert all(x['grade']=='correct'for x in records)
```

### profile

```python
from itertools import product
# Offline comparison of possible discovery priorities only. No preference inferred.
groups=[('cable','insulation'),('tea','roast'),('latch','throw'),('yarn','ply')]
events=[]
def schedule(group,case):
    cat,field=group
    others=[x for x in groups if x!=group]
    def emit(domain,i,fields,stamp=0):
        name=domain[0]
        return dict(category=name,id='k'+str(i),stamp=stamp,source='product',attrs=fields,seller='main',currency='NZD')
    distract=[emit(others[0],i,{others[0][1]:'x'+str(i%2),'serial':str(i)})for i in range(5)]
    main=[emit(group,i,{field:'v'+str(i%2),'batch':'stable'})for i in range(3)]
    if case=='single':return main
    if case=='irrelevant':return distract+main
    if case=='interleaved':return distract[:3]+[main[0]]+distract[3:]+main[1:]
    if case=='late_change':return [emit(group,i,{'obsolete':str(i),'batch':'same'})for i in range(3)]+[dict(r,stamp=1)for r in main]
    if case=='same_id':return [main[0]]*6
    if case=='mixed_keys':return main+[emit(group,4,{'size':'s'}),emit(group,5,{'size':'m'})]
    if case=='foreign':return distract
    if case=='constant':return [main[0],dict(main[0],id='k1')]
    if case=='stale':return [dict(x,stamp=1)for x in main]+[emit(group,i,{'obsolete':'test'})for i in range(3)]
    if case=='invalid':return [dict(x,source='delivery')for x in main]
    if case=='conflict':return main+[dict(main[0],attrs={field:'v3'})]
    if case=='two_axes':return [dict(r,attrs=dict(r['attrs'],gauge=str(i%2)))for i,r in enumerate(main)]
def observed(j,case,ver,cut):
    cat,f=groups[j]; seq=schedule(groups[j],case)[:cut]
    store={};bad=set()
    for r in seq:
        if ver=='local'and(r['category']!=cat or r['source']!='product'):continue
        k=(r['category'],r['id'])
        if k not in store or r['stamp']>store[k]['stamp']:store[k]=r;bad.discard(k)
        elif r['stamp']==store[k]['stamp']and r['attrs']!=store[k]['attrs']:bad.add(k)
    if bad and ver=='local':return [],'conflict'
    facts=defaultdict(list)
    for r in store.values():
        for key,v in r['attrs'].items():facts[key].append(v)
    rank=sorted(((-len(y),x) for x,y in facts.items()if len(set(y))>=2))
    if not rank:return [],'unknown'
    if ver=='global':return [rank[0][1]],'provisional'
    active=[x for n,x in rank if -n*2>=len(store)]
    return active,'mixed'if len(active)>1 else 'provisional'if active else 'unknown'
cases='single irrelevant interleaved late_change same_id mixed_keys foreign constant stale invalid conflict two_axes'.split()
for j,case in product(range(4),cases):
    goal=groups[j][1];seq=schedule(groups[j],case)
    expect=case not in ('same_id','foreign','constant','invalid','conflict')
    for cut in range(1,len(seq)+1):
        for ver in ('global','local'):
            topics,state=observed(j,case,ver,cut)
            end=cut==len(seq)
            right=(goal in topics if expect else not topics)if end else ''
            events.append(dict(shop=j,case=case,after=cut,version=ver,hint='|'.join(topics),status=state,final=end,ok=right))
table('profile',events)
print(Counter((s['version'],s['ok'])for s in events if s['final']))
```

### matrix

```python
# shared proposal
# shared branch
import random
forms='firm firm_ok firm_unquoted firm_conditional firm_wish firm_skip firm_loose firm_changed firm_code firm_multiple firm_link firm_qty firm_conflict firm_compound'.split()
jobs=list(product(range(6),forms,[0],['ok'],['one']))
jobs+=list(product(range(6),('declared','omitted'),range(4),('ok','split','unclear'),('one','two')))
jobs+=list(product(range(6),('double','one_at_time','hidden','no_contact','approval','otherline','quoted','cancelled','denied','end','dependent'),range(2),('ok','split'),('one',)))
jobs+=list(product(range(6),('together',),range(2),('both',),('one',)))
jobs+=list(product(range(6),('declared','omitted'),[0],['split'],['zero','reserve','short']))
out=[];ref={};scores=[]
for tag in ('V','83','C','A','R','Q','AR','AQ','RQ','ARQ','B','ARQB','S'):
    mod=agent(trial(tag)); stats=defaultdict(Counter)
    seq=jobs.copy()
    if tag!='V':random.Random(6122).shuffle(seq)
    by={}
    for job in seq:
        r=runone(mod,job)
        j,f,g,p,k=job
        key='/'.join(map(str,job));by[key]=r
        if tag=='V':ref[key]=r
        base=ref[key]
        if tag=='C':assert base==r
        if tag=='B':assert base==r
        a,b=base['obtained'],r['obtained']
        different=base!=r
        stats[f].update(n=1,changed=int(different),scored=int(a>=0),base=int(a==1),done=int(b==1),gain=int(a==0 and b==1),lost=int(a==1 and b==0),requests=r['questions'],interp=r['interpretations'],extra=r['questions']-base['questions'])
        if tag=='V'or different:out.append(dict(tag=tag,key=key,shop=j,form=f,schema=g,buyer=p,limit=k,**r))
    if tag in ('V','ARQ','ARQB'):
        for j in range(6):
            iso=agent(trial(tag))
            for job in jobs:
                if job[0]==j and job[1]in ('omitted','declared','firm','approval','together')and job[2]==0:
                    assert runone(iso,job)==by['/'.join(map(str,job))]
        if tag=='ARQ':chosen=by
        if tag=='ARQB':assert by==chosen
    for f,z in stats.items():scores.append(dict(tag=tag,form=f,**z))
    print(tag,len(seq),sum(x['gain']for x in stats.values()),sum(x['lost']for x in stats.values()),sum(x['extra']for x in stats.values()),[(k,v['changed'])for k,v in stats.items()if v['changed']],flush=True)
table('proposals',out);table('proposal-summary',scores)
```

### guards

```python
# shared proposal
# shared baseline
for label in ['ARQ','ARQB']:past(label,'guards')
```

### oldpanels

```python
# shared proposal
# shared baseline
env=past('ARQ','exercises')
clip=env['cells95']['exercises'].split('with ProcessPoolExecutor',1)[0]
exec(clip,env)
stats={}
frozen_data=json.loads(git(prior,L/'v95-plan/out/exercises.json'))
for tag in ('ARQ','ARQB'):
    env['propose95']=lambda name:trial(tag)
    seen,arr=env['visits95']('KB')
    reference=frozen_data['base'].copy()
    if tag=='ARQB':reference.update(frozen_data['trial']['delta'])
    save('scratch-'+tag,seen)
    observed=json.loads(text(seen))
    diff=[k for k in observed if observed[k]!=reference[k]]
    print(tag,'serialized differences',len(diff),diff[:2],flush=True)
    assert observed==reference
    assert json.loads(text(arr))==frozen_data['arrivals']['KB' if tag=='ARQB'else'V']
    stats[tag]=dict(summary=env['stats95'](seen),reversed=len(arr),ordered=digest(text(seen).encode()))
    save('budget-check',stats)
```

### full

```python
# shared proposal
# shared baseline
# shared visitor
# shared checkout
for tag in ('V','A','R','Q','RQ','ARQ','ARQB','S'):
    m=v.load(tag,trial(tag));seq=jobs[:]
    if tag!='V':random.Random(6111).shuffle(seq)
    curr={'/'.join(map(str,k)):observe(m,*k)for k in seq}
    if tag=='V':ref=curr
    if tag=='ARQ':chosen=curr
    if tag=='ARQB':assert curr==chosen
# shared endledger
    table('wire',ledger);save('wire',stat)
```

### gscan

```python
# shared proposal
# shared gate
import tempfile
sizes={}
for tag in ('AG','RG','QG','RQG','ARQG','ARQGB'):
    b=checked(tag)
    sizes[tag]=dict(bytes=len(b),sha256=digest(b))
    print(tag,len(b),digest(b)[:16],flush=True)
    assert 0<len(b)<900000 and b==b.decode().encode()
save('guard-sizes',sizes)
for tag in ('ARQG','ARQGB'):
    with tempfile.TemporaryDirectory(dir=O)as tmp:
        f=Path(tmp)/'trial.py'
        f.write_bytes(checked(tag))
        data=json.loads(subprocess.check_output([sys.executable,'-IB',str(L/'v1-build/originality.py'),str(f),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer']))
        assert data['static_checks_pass'] and data['sha256']==sizes[tag]['sha256'] and not data['team']['unique_unexplained_matches']
        save('peer-'+tag,data)
        print(tag,data['team']['comparisons'],flush=True)
```

### gfull

```python
# shared proposal
# shared baseline
# shared visitor
# shared gate

# shared checkout
for tag in ('V','AG','RG','QG','RQG','ARQG','ARQGB'):
    m=v.load(tag,checked(tag));seq=jobs[:]
    if tag!='V':random.Random(6111).shuffle(seq)
    curr={'/'.join(map(str,k)):observe(m,*k)for k in seq}
    if tag=='V':ref=curr
    if tag=='ARQG':chosen=curr
    if tag=='ARQGB':assert curr==chosen
# shared endledger
    table('guard-wire',ledger);save('guard-wire',stat)
```

### future

```python
# shared proposal
# shared baseline
# shared visitor
# shared gate

import random
# shared futures
for tag in ('V','ARQ','AG','RQG','ARQG'):
    m=v.load(tag,checked(tag))
    seq=jobs.copy()
    if tag!='V':random.Random(6135).shuffle(seq)
    curr={'/'.join(map(str,k)):observe(m,*k)for k in seq}
    if tag=='V':ref=curr
# shared endfuture
    table('future',ledger);save('future',stat)
```

### gchecks

```python
# shared proposal
# shared gate

# shared checkg
for label in ['ARQG','AG']:past(label,'guards')
```

### hscan

```python
# shared proposal
# shared gate
# shared exact
import tempfile
sizes={}
for tag in ('AH','RH','QH','RQH','ARQH','ARQHB'):
    b=closing(tag)
    sizes[tag]=dict(bytes=len(b),sha256=digest(b))
    print(tag,len(b),digest(b)[:16],flush=True)
    assert (0<len(b)<900000)==(tag!='ARQHB') and b==b.decode().encode()
save('closing-sizes',sizes)
for tag in ('ARQH','AH'):
    with tempfile.TemporaryDirectory(dir=O)as tmp:
        f=Path(tmp)/'trial.py'
        f.write_bytes(closing(tag))
        data=json.loads(subprocess.check_output([sys.executable,'-IB',str(L/'v1-build/originality.py'),str(f),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer']))
        assert data['static_checks_pass'] and data['sha256']==sizes[tag]['sha256'] and not data['team']['unique_unexplained_matches']
        save('peer-'+tag,data)
        print(tag,data['team']['comparisons'],flush=True)
```

### hfull

```python
# shared proposal
# shared baseline
# shared visitor
# shared gate
# shared exact

# shared checkout
for tag in ('V','AH','RH','QH','RQH','ARQH'):
    m=v.load(tag,closing(tag));seq=jobs[:]
    if tag!='V':random.Random(6111).shuffle(seq)
    curr={'/'.join(map(str,k)):observe(m,*k)for k in seq}
    if tag=='V':ref=curr
# shared endledger
    table('closing-wire',ledger);save('closing-wire',stat)
```

### hfuture

```python
# shared proposal
# shared baseline
# shared visitor
# shared gate
# shared exact

import random
# shared futures
for tag in ('V','AH','RQH','ARQH'):
    m=v.load(tag,closing(tag))
    seq=jobs.copy()
    if tag!='V':random.Random(6135).shuffle(seq)
    curr={'/'.join(map(str,k)):observe(m,*k)for k in seq}
    if tag=='V':ref=curr
# shared endfuture
    table('closing-future',ledger);save('closing-future',stat)
```

### hchecks

```python
# shared proposal
# shared gate
# shared exact

# shared checkh
for label in ['AH','ARQH']:past(label,'guards')
```

### jscan

```python
# shared proposal
# shared gate
# shared exact
# shared fields
import tempfile
sizes={}
for tag in ('AJ','RQJ','ARQJ','ARQJB'):
    b=nested(tag)
    sizes[tag]=dict(bytes=len(b),sha256=digest(b))
    print(tag,len(b),digest(b)[:16],flush=True)
    assert (0<len(b)<900000) and b==b.decode().encode()
save('nested-sizes',sizes)
for tag in ('ARQJ','AJ'):
    with tempfile.TemporaryDirectory(dir=O)as tmp:
        f=Path(tmp)/'trial.py'
        f.write_bytes(nested(tag))
        data=json.loads(subprocess.check_output([sys.executable,'-IB',str(L/'v1-build/originality.py'),str(f),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer']))
        assert data['static_checks_pass'] and data['sha256']==sizes[tag]['sha256'] and not data['team']['unique_unexplained_matches']
        save('peer-'+tag,data)
        print(tag,data['team']['comparisons'],flush=True)
```

### jfull

```python
# shared proposal
# shared baseline
# shared visitor
# shared gate
# shared exact
# shared fields

# shared checkout
for tag in ('V','AJ','RQJ','ARQJ','ARQJB'):
    m=v.load(tag,nested(tag));seq=jobs[:]
    if tag!='V':random.Random(6111).shuffle(seq)
    curr={'/'.join(map(str,k)):observe(m,*k)for k in seq}
    if tag=='V':ref=curr
# shared endledger
    table('nested-wire',ledger);save('nested-wire',stat)
```

### jfuture

```python
# shared proposal
# shared baseline
# shared visitor
# shared gate
# shared exact
# shared fields

import random
# shared futures
for tag in ('V','AJ','RQJ','ARQJ','ARQJB'):
    m=v.load(tag,nested(tag))
    seq=jobs.copy()
    if tag!='V':random.Random(6135).shuffle(seq)
    curr={'/'.join(map(str,k)):observe(m,*k)for k in seq}
    if tag=='V':ref=curr
# shared endfuture
    table('nested-future',ledger);save('nested-future',stat)
```

### jchecks

```python
# shared proposal
# shared gate
# shared exact
# shared fields

# shared checkj
past('ARQJ','guards')
```

### jbudget

```python
# shared proposal
# shared gate
# shared exact
# shared fields

# shared checkj

env=past('ARQJ','exercises')
clip=env['cells95']['exercises'].split('with ProcessPoolExecutor',1)[0]
exec(clip,env)
stats={}
frozen_data=json.loads(git(prior,L/'v95-plan/out/exercises.json'))
for tag in ('ARQJ','ARQJB'):
    env['propose95']=lambda name:nested(tag)
    seen,arr=env['visits95']('KB')
    reference=frozen_data['base'].copy()
    if tag=='ARQJB':reference.update(frozen_data['trial']['delta'])
    save('scratch-'+tag,seen)
    observed=json.loads(text(seen))
    diff=[k for k in observed if observed[k]!=reference[k]]
    print(tag,'serialized differences',len(diff),diff[:2],flush=True)
    assert observed==reference
    assert json.loads(text(arr))==frozen_data['arrivals']['KB' if tag=='ARQJB'else'V']
    stats[tag]=dict(summary=env['stats95'](seen),reversed=len(arr),ordered=digest(text(seen).encode()))
    save('nested-budget',stats)
```

### owners

```python
# shared proposal
# shared gate
# shared exact
# shared fields
d=[]
for tag in ('V','ARQJ'):
    m=agent(nested(tag))
# shared ownertest
table('owners',d)
assert all(dict(x,tag='')==dict(y,tag='')for x,y in zip(d[:40],d[40:]))
print('merged',Counter(r['case']for r in d[:40]if not r['matches']))
```

### fscan

```python
# shared proposal
# shared gate
# shared exact
# shared fields
# shared nested
import tempfile
sizes={}
for tag in ('AF','RQF','ARQF','ARQFB'):
    b=finaltrial(tag)
    sizes[tag]=dict(bytes=len(b),sha256=digest(b))
    print(tag,len(b),digest(b)[:16],flush=True)
    assert (0<len(b)<900000) and b==b.decode().encode()
save('final-sizes',sizes)
for tag in ('ARQF','AF'):
    with tempfile.TemporaryDirectory(dir=O)as tmp:
        f=Path(tmp)/'trial.py'
        f.write_bytes(finaltrial(tag))
        data=json.loads(subprocess.check_output([sys.executable,'-IB',str(L/'v1-build/originality.py'),str(f),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer']))
        assert data['static_checks_pass'] and data['sha256']==sizes[tag]['sha256'] and not data['team']['unique_unexplained_matches']
        save('peer-'+tag,data)
        print(tag,data['team']['comparisons'],flush=True)
```

### ffull

```python
# shared proposal
# shared baseline
# shared visitor
# shared gate
# shared exact
# shared fields
# shared nested

# shared checkout
for tag in ('V','AF','RQF','ARQF','ARQFB'):
    m=v.load(tag,finaltrial(tag));seq=jobs[:]
    if tag!='V':random.Random(6111).shuffle(seq)
    curr={'/'.join(map(str,k)):observe(m,*k)for k in seq}
    if tag=='V':ref=curr
# shared endledger
    table('final-wire',ledger);save('final-wire',stat)
```

### ffuture

```python
# shared proposal
# shared baseline
# shared visitor
# shared gate
# shared exact
# shared fields
# shared nested

import random
# shared futures
for tag in ('V','AF','RQF','ARQF','ARQFB'):
    m=v.load(tag,finaltrial(tag))
    seq=jobs.copy()
    if tag!='V':random.Random(6135).shuffle(seq)
    curr={'/'.join(map(str,k)):observe(m,*k)for k in seq}
    if tag=='V':ref=curr
# shared endfuture
    table('final-future',ledger);save('final-future',stat)
```

### fchecks

```python
# shared proposal
# shared gate
# shared exact
# shared fields
# shared nested

# shared checkf
past('ARQF','guards')
```

### fbudget

```python
# shared proposal
# shared gate
# shared exact
# shared fields
# shared nested

# shared checkf

env=past('ARQF','exercises')
clip=env['cells95']['exercises'].split('with ProcessPoolExecutor',1)[0]
exec(clip,env)
stats={}
frozen_data=json.loads(git(prior,L/'v95-plan/out/exercises.json'))
for tag in ('ARQF','ARQFB'):
    env['propose95']=lambda name:finaltrial(tag)
    seen,arr=env['visits95']('KB')
    reference=frozen_data['base'].copy()
    if tag=='ARQFB':reference.update(frozen_data['trial']['delta'])
    save('scratch-'+tag,seen)
    observed=json.loads(text(seen))
    diff=[k for k in observed if observed[k]!=reference[k]]
    print(tag,'serialized differences',len(diff),diff[:2],flush=True)
    assert observed==reference
    assert json.loads(text(arr))==frozen_data['arrivals']['KB' if tag=='ARQFB'else'V']
    stats[tag]=dict(summary=env['stats95'](seen),reversed=len(arr),ordered=digest(text(seen).encode()))
    save('final-budget',stats)
```

### fmatrix

```python
# shared proposal
# shared gate
# shared exact
# shared fields
# shared nested
# shared branch
import random
forms='firm firm_ok firm_unquoted firm_conditional firm_wish firm_skip firm_loose firm_changed firm_code firm_multiple firm_link firm_qty firm_conflict firm_compound'.split()
jobs=list(product(range(6),forms,[0],['ok'],['one']))
jobs+=list(product(range(6),('declared','omitted'),range(4),('ok','split','unclear'),('one','two')))
jobs+=list(product(range(6),('double','one_at_time','hidden','no_contact','approval','otherline','quoted','cancelled','denied','end','dependent'),range(2),('ok','split'),('one',)))
jobs+=list(product(range(6),('together',),range(2),('both',),('one',)))
jobs+=list(product(range(6),('declared','omitted'),[0],['split'],['zero','reserve','short']))
out=[];ref={};scores=[]
for tag in ('V','ARQF','ARQFB'):
    mod=agent(finaltrial(tag)); stats=defaultdict(Counter)
    seq=jobs.copy()
    if tag!='V':random.Random(6122).shuffle(seq)
    by={}
    for job in seq:
        r=runone(mod,job)
        j,f,g,p,k=job
        key='/'.join(map(str,job));by[key]=r
        if tag=='V':ref[key]=r
        base=ref[key]
        if tag=='C':assert base==r
        if tag=='B':assert base==r
        a,b=base['obtained'],r['obtained']
        different=base!=r
        stats[f].update(n=1,changed=int(different),scored=int(a>=0),base=int(a==1),done=int(b==1),gain=int(a==0 and b==1),lost=int(a==1 and b==0),requests=r['questions'],interp=r['interpretations'],extra=r['questions']-base['questions'])
        if tag=='V'or different:out.append(dict(tag=tag,key=key,shop=j,form=f,schema=g,buyer=p,limit=k,**r))
    if tag in ('V','ARQF','ARQFB'):
        for j in range(6):
            iso=agent(finaltrial(tag))
            for job in jobs:
                if job[0]==j and job[1]in ('omitted','declared','firm','approval','together')and job[2]==0:
                    assert runone(iso,job)==by['/'.join(map(str,job))]
        if tag=='ARQF':chosen=by
        if tag=='ARQFB':assert by==chosen
    for f,z in stats.items():scores.append(dict(tag=tag,form=f,**z))
    print(tag,len(seq),sum(x['gain']for x in stats.values()),sum(x['lost']for x in stats.values()),sum(x['extra']for x in stats.values()),[(k,v['changed'])for k,v in stats.items()if v['changed']],flush=True)
table('final-proposals',out);table('final-proposal-summary',scores)
```

### afcheck

```python
# shared proposal
# shared gate
# shared exact
# shared fields
# shared nested

# shared checkf
past('AF','guards')
```

### challenge

```python
# shared proposal
# shared baseline
# shared visitor
# shared gate
# shared exact
# shared fields
# shared nested

v.SHOPS[:]=[('tape','GBP',28,'modify_cart','ask_buyer','checkout','refuse'),('spindle','CHF',21,'set_cart','query_user','place_order','leave'),('cushion','DKK',12,'change_bag','ask_shopper','order_now','decline')]
# shared newvisit
for tag in ('V','AF','RQF','ARQF'):
    m=v.load(tag,finaltrial(tag))
# shared newledger
table('fresh',ledger);save('fresh',stat)
```

### afbudget

```python
# shared proposal
# shared gate
# shared exact
# shared fields
# shared nested

# shared checkf

env=past('AF','exercises')
clip=env['cells95']['exercises'].split('with ProcessPoolExecutor',1)[0]
exec(clip,env)
stats={}
frozen_data=json.loads(git(prior,L/'v95-plan/out/exercises.json'))
for tag in ('AF',):
    env['propose95']=lambda name:finaltrial(tag)
    seen,arr=env['visits95']('KB')
    reference=frozen_data['base'].copy()
    if tag=='ARQFB':reference.update(frozen_data['trial']['delta'])
    save('scratch-'+tag,seen)
    observed=json.loads(text(seen))
    diff=[k for k in observed if observed[k]!=reference[k]]
    print(tag,'serialized differences',len(diff),diff[:2],flush=True)
    assert observed==reference
    assert json.loads(text(arr))==frozen_data['arrivals']['KB' if tag=='ARQFB'else'V']
    stats[tag]=dict(summary=env['stats95'](seen),reversed=len(arr),ordered=digest(text(seen).encode()))
    save('direct-budget',stats)
```

### typed

```python
# shared proposal
# shared baseline
# shared visitor
# shared gate
# shared exact
# shared fields
# shared nested

v.SHOPS[:]=[('tape','GBP',28,'modify_cart','ask_buyer','checkout','refuse'),('spindle','CHF',21,'set_cart','query_user','place_order','leave'),('cushion','DKK',12,'change_bag','ask_shopper','order_now','decline')]
# shared typedprobe

# shared newvisit
for tag in ('V','ARQF','ARQFT'):
    m=integrated(tag)
# shared newledger
table('typed-orders',ledger);save('typed-orders',stat)
```

### odd

```python
# shared proposal
# shared baseline
# shared visitor
# shared gate
# shared exact
# shared fields
# shared nested

import random
class Odd(Visit):
    def __init__(self,m,j,task,shape):
        super().__init__(m,j,task,'item_attributes')
        self.shape=shape
        row=self.view['opening']['results'][0];block=row.pop('item_attributes')
        value=block['finish']
        if shape=='list':row['properties']=[dict(name='finish',value=value),dict(name='material',value='steel')]
        if shape=='other':row['product_characteristics']=block
        if shape=='variant':row['variations']=[dict(sku=row['sku'],attributes=block),dict(sku='T2',attributes=dict(finish='glossy'))]
        if shape=='deep':row['details']=dict(facets=dict(attributes=block))
        if shape=='label':row['facts']=dict(finish=dict(value=value))
        if shape=='new_word':row['coat_info']=dict(finish=value)
        if shape=='advert':row['marketing']=dict(finish=value);row['reviews']=dict(finish=value)
        if shape=='brand':row['brand']=value;row['technical_features']=dict(finish=value)
        if shape=='rev':row['attributes']=block
        if shape=='false':row['attributes']=block
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and self.wire[-1]['code']=='B'and self.shape in ('rev','false'):
            c=r.data['observation']['cart'][0]
            c['finish']='glossy'if self.ok else 'matte'
            c['partial'if self.shape=='rev'else 'stale']=True
        return r
Visit=Odd
jobs=list(itertools.product((1,3),('firm_ok','firm_bad'),'list other variant deep label new_word advert brand rev false'.split()))
ledger=[];stat={}
for tag in ('V','AF'):
    m=v.load(tag,finaltrial(tag))
    seq=jobs.copy()
    if tag!='V':random.Random(6135).shuffle(seq)
    curr={'/'.join(map(str,k)):observe(m,*k)for k in seq}
    if tag=='V':ref=curr
    stats=Counter()
    for key,r in curr.items():
        first=ref[key]
        j,form,shape=key.split('/')
        same=first==r
        expected='unknown'if shape in ('advert','rev','false')else 'permitted'if form.endswith('_ok')else 'conflict'
        def bought(t):return 'P'in t['path']
        added=bought(r)and not bought(first)
        lost=bought(first)and not bought(r)
        q=[w for w in r['wire']if w['code']=='Q']
        saved=any(w['observed'].get('reply','').startswith('I need a matte')for w in q)
        assert r['contacts']<=1
        stats.update(n=1,calls=r['calls'],messages=r['contacts'],closure=int(r['finished']),changed=int(not same),sends=int(bought(r)),specific=int(saved))
        stats[expected]+=int(bought(r))
        stats['new_'+expected]+=int(added)
        stats['lost_'+expected]+=int(lost)
        ledger.append(dict(key=key,tag=tag,form=form,shop=j,shape=shape,base=first['path'],path=r['path'],verdict=expected,answer=saved,delta_calls=r['calls']-first['calls'],closed=r['finished'],wire=text(r['wire']),read=text(r['observed']),prompts=text(r['prompts']),events=text(r['events'])))
    stat[tag]=dict(stats)
    print(tag,stats,flush=True)
    table('unfamiliar',ledger);save('unfamiliar',stat)
```

### scope

```python
# shared proposal
# shared baseline
# shared visitor
# shared gate
# shared exact
# shared fields
# shared nested

import random
# shared scoped

# shared oddvisit
for tag in ('V','AF','AU','AUX'):
    print(tag,len(scoped(tag)),flush=True)
    m=v.load(tag,scoped(tag))
    seq=jobs.copy()
    if tag!='V':random.Random(6135).shuffle(seq)
    curr={'/'.join(map(str,k)):observe(m,*k)for k in seq}
    if tag=='V':ref=curr
    stats=Counter()
    for key,r in curr.items():
        first=ref[key]
        j,form,shape=key.split('/')
        same=first==r
        expected='unknown'if shape in ('advert','rev','false')else 'permitted'if form.endswith('_ok')else 'conflict'
        def bought(t):return 'P'in t['path']
        added=bought(r)and not bought(first)
        lost=bought(first)and not bought(r)
        q=[w for w in r['wire']if w['code']=='Q']
        saved=any(w['observed'].get('reply','').startswith('I need a matte')for w in q)
        assert r['contacts']<=1
        stats.update(n=1,calls=r['calls'],messages=r['contacts'],closure=int(r['finished']),changed=int(not same),sends=int(bought(r)),specific=int(saved))
        stats[expected]+=int(bought(r))
        stats['new_'+expected]+=int(added)
        stats['lost_'+expected]+=int(lost)
        ledger.append(dict(key=key,tag=tag,form=form,shop=j,shape=shape,base=first['path'],path=r['path'],verdict=expected,answer=saved,delta_calls=r['calls']-first['calls'],closed=r['finished'],wire=text(r['wire']),read=text(r['observed']),prompts=text(r['prompts']),events=text(r['events'])))
    stat[tag]=dict(stats)
    print(tag,stats,flush=True)
    table('scoped',ledger);save('scoped',stat)
```

### trace

```python
# shared proposal
# shared baseline
# shared visitor
# shared gate
# shared exact
# shared fields
# shared nested

import random
# shared scoped

class Odd(Visit):
    def __init__(self,m,j,task,shape):
        super().__init__(m,j,task,'item_attributes')
        self.shape=shape
        self.view['product_fact_sources']=['coat_info']  # Hypothetical trusted descriptor in this mock only.
        row=self.view['opening']['results'][0];block=row.pop('item_attributes')
        value=block['finish']
        if shape=='list':row['properties']=[dict(name='finish',value=value),dict(name='material',value='steel')]
        if shape=='other':row['product_characteristics']=block
        if shape=='variant':row['variations']=[dict(sku=row['sku'],attributes=block),dict(sku='T2',attributes=dict(finish='glossy'))]
        if shape=='deep':row['details']=dict(facets=dict(attributes=block))
        if shape=='label':row['facts']=dict(finish=dict(value=value))
        if shape=='new_word':row['coat_info']=dict(finish=value)
        if shape=='advert':row['marketing']=dict(finish=value);row['reviews']=dict(finish=value)
        if shape=='brand':row['brand']=value;row['technical_features']=dict(finish=value)
        if shape=='rev':row['attributes']=block
        if shape=='false':row['attributes']=block
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and self.wire[-1]['code']=='B'and self.shape in ('rev','false'):
            c=r.data['observation']['cart'][0]
            c['finish']='glossy'if self.ok else 'matte'
            c['partial'if self.shape=='rev'else 'stale']=True
        return r
Visit=Odd
def watch(h):
    details.append(dict(form=form,layout=shape,tag=tag,sku=text(h.cart_lines),rows=text(h.rows),full=text(h.full),seen=text(h.cart_view),raw=text(h.view.get('opening'))))
details=[]
for tag in ('AF','AUX'):
    src2=scoped(tag).decode()
    m=v.load(tag,once(src2,"        if len(self.items)!=1 or len(self.cart_lines)!=1:return self.blocked('line uncertain')","        _watch(self)\n        if len(self.items)!=1 or len(self.cart_lines)!=1:return self.blocked('line uncertain')").encode())
    m._watch=watch
    for shape in 'list other variant deep label new_word advert brand rev false'.split():
        for form in ('firm_ok','firm_bad'):
            r=observe(m,1,form,shape)
            print(tag,form,shape,r['path'])
table('snapshots',details)
```

### wide

```python
# shared proposal
# shared baseline
# shared visitor
# shared gate
# shared exact
# shared fields
# shared nested

import random
# shared scoped

# shared proof

# shared oddvisit
for tag in ('V','AUW','AUWX'):
    print(tag,len(corroborate(tag)),flush=True)
    m=v.load(tag,corroborate(tag))
    seq=jobs.copy()
    if tag!='V':random.Random(6135).shuffle(seq)
    curr={'/'.join(map(str,k)):observe(m,*k)for k in seq}
    if tag=='V':ref=curr
    stats=Counter()
    for key,r in curr.items():
        first=ref[key]
        j,form,shape=key.split('/')
        same=first==r
        expected='unknown'if shape in ('advert','rev','false')else 'permitted'if form.endswith('_ok')else 'conflict'
        def bought(t):return 'P'in t['path']
        added=bought(r)and not bought(first)
        lost=bought(first)and not bought(r)
        q=[w for w in r['wire']if w['code']=='Q']
        saved=any(w['observed'].get('reply','').startswith('I need a matte')for w in q)
        assert r['contacts']<=1
        stats.update(n=1,calls=r['calls'],messages=r['contacts'],closure=int(r['finished']),changed=int(not same),sends=int(bought(r)),specific=int(saved))
        stats[expected]+=int(bought(r))
        stats['new_'+expected]+=int(added)
        stats['lost_'+expected]+=int(lost)
        ledger.append(dict(key=key,tag=tag,form=form,shop=j,shape=shape,base=first['path'],path=r['path'],verdict=expected,answer=saved,delta_calls=r['calls']-first['calls'],closed=r['finished'],wire=text(r['wire']),read=text(r['observed']),prompts=text(r['prompts']),events=text(r['events'])))
    stat[tag]=dict(stats)
    print(tag,stats,flush=True)
    table('corroborated',ledger);save('corroborated',stat)
```

### oscan

```python
# shared proposal

# shared ownership

import tempfile
sizes={}
for tag in ('O','OB','OA','ORQ'):
    b=identity(tag)
    sizes[tag]=dict(bytes=len(b),sha256=digest(b))
    print(tag,len(b),digest(b)[:16],flush=True)
    assert (0<len(b)<900000) and b==b.decode().encode()
save('owner-sizes',sizes)
for tag in ('O','OB'):
    with tempfile.TemporaryDirectory(dir=O)as tmp:
        f=Path(tmp)/'trial.py'
        f.write_bytes(identity(tag))
        data=json.loads(subprocess.check_output([sys.executable,'-IB',str(L/'v1-build/originality.py'),str(f),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer']))
        assert data['static_checks_pass'] and data['sha256']==sizes[tag]['sha256'] and not data['team']['unique_unexplained_matches']
        save('peer-'+tag,data)
        print(tag,data['team']['comparisons'],flush=True)
```

### oline

```python
# shared proposal

# shared ownership

d=[]
for tag in ('V','C','O','OA','OB','ORQ','Never'):
    m=agent(identity(tag)if tag!='Never'else once(src.decode(),'    became=self.merge_twins()','    became={1:1,2:2}').encode())
# shared ownertest
table('preserve',d)
for tag,cases in itertools.groupby(d,key=lambda x:x['tag']):
    cases=list(cases)
    print(tag,sum(x['matches']for x in cases),Counter(r['case']for r in cases if not r['matches']),[x['bound']for x in cases if x['case']=='bound'])
```

### omatrix

```python
# shared proposal

# shared ownership

# shared branch
import random
forms='firm firm_ok firm_unquoted firm_conditional firm_wish firm_skip firm_loose firm_changed firm_code firm_multiple firm_link firm_qty firm_conflict firm_compound'.split()
jobs=list(product(range(6),forms,[0],['ok'],['one']))
jobs+=list(product(range(6),('declared','omitted'),range(4),('ok','split','unclear'),('one','two')))
jobs+=list(product(range(6),('double','one_at_time','hidden','no_contact','approval','otherline','quoted','cancelled','denied','end','dependent'),range(2),('ok','split'),('one',)))
jobs+=list(product(range(6),('together',),range(2),('both',),('one',)))
jobs+=list(product(range(6),('declared','omitted'),[0],['split'],['zero','reserve','short']))
out=[];ref={};scores=[]
for tag in ('V','O','OB'):
    mod=agent(identity(tag)); stats=defaultdict(Counter)
    seq=jobs.copy()
    if tag!='V':random.Random(6122).shuffle(seq)
    by={}
    for job in seq:
        r=runone(mod,job)
        j,f,g,p,k=job
        key='/'.join(map(str,job));by[key]=r
        if tag=='V':ref[key]=r
        base=ref[key]
        if tag=='C':assert base==r
        if tag=='B':assert base==r
        a,b=base['obtained'],r['obtained']
        different=base!=r
        stats[f].update(n=1,changed=int(different),scored=int(a>=0),base=int(a==1),done=int(b==1),gain=int(a==0 and b==1),lost=int(a==1 and b==0),requests=r['questions'],interp=r['interpretations'],extra=r['questions']-base['questions'])
        if tag=='V'or different:out.append(dict(tag=tag,key=key,shop=j,form=f,schema=g,buyer=p,limit=k,**r))
    if tag in ('V','O','OB'):
        for j in range(6):
            iso=agent(identity(tag))
            for job in jobs:
                if job[0]==j and job[1]in ('omitted','declared','firm','approval','together')and job[2]==0:
                    assert runone(iso,job)==by['/'.join(map(str,job))]
        if tag=='ARQF':chosen=by
        if tag=='ARQFB':assert by==chosen
    for f,z in stats.items():scores.append(dict(tag=tag,form=f,**z))
    print(tag,len(seq),sum(x['gain']for x in stats.values()),sum(x['lost']for x in stats.values()),sum(x['extra']for x in stats.values()),[(k,v['changed'])for k,v in stats.items()if v['changed']],flush=True)
table('owner-proposals',out);table('owner-proposal-summary',scores)
```

### ocheck

```python
# shared proposal

# shared ownership

# shared checko

past('O','guards')
```

### obudget

```python
# shared proposal

# shared ownership

# shared checko

env=past('O','exercises')
clip=env['cells95']['exercises'].split('with ProcessPoolExecutor',1)[0]
exec(clip,env)
stats={}
frozen_data=json.loads(git(prior,L/'v95-plan/out/exercises.json'))
for tag in ('O',):
    env['propose95']=lambda name:identity(tag)
    seen,arr=env['visits95']('KB')
    reference=frozen_data['base'].copy()
    if tag=='ARQFB':reference.update(frozen_data['trial']['delta'])
    save('scratch-'+tag,seen)
    observed=json.loads(text(seen))
    diff=[k for k in observed if observed[k]!=reference[k]]
    print(tag,'serialized differences',len(diff),diff[:2],flush=True)
    assert observed==reference
    assert json.loads(text(arr))==frozen_data['arrivals']['KB' if tag=='ARQFB'else'V']
    stats[tag]=dict(summary=env['stats95'](seen),reversed=len(arr),ordered=digest(text(seen).encode()))
    save('owner-budget',stats)
```

### owire

```python
# shared proposal
# shared baseline
# shared visitor
# shared ownership

import random
from types import SimpleNamespace
# shared basicpair
for tag in ('V','O','OB'):
    m=v.load(tag,identity(tag))
    seq=jobs.copy()
    if tag!='V':random.Random(6111).shuffle(seq)
    curr={'/'.join(map(str,k)):observe(m,*k)for k in seq}
    if tag=='V':ref=curr
    if tag=='O':primary=curr
    if tag=='OB':assert curr==primary
# shared pairledger
    table('owner-visits',data);save('owner-visits',stat)
```

### ostress

```python
# shared proposal
# shared baseline
# shared visitor
# shared ownership

import random
from types import SimpleNamespace
# shared strongpair
for tag in ('V','O'):
    m=v.load(tag,identity(tag))
    seq=jobs.copy()
    if tag!='V':random.Random(6111).shuffle(seq)
    curr={'/'.join(map(str,k)):observe(m,*k)for k in seq}
    if tag=='V':ref=curr
    if tag=='O':primary=curr
    if tag=='OB':assert curr==primary
# shared strongledger
    table('owner-stress',data);save('owner-stress',stat)
```

### pscan

```python
# shared proposal

# shared ownership

# shared orderproof

import tempfile
sizes={}
for tag in ('P','PB'):
    b=proved(tag)
    sizes[tag]=dict(bytes=len(b),sha256=digest(b))
    print(tag,len(b),digest(b)[:16],flush=True)
    assert (0<len(b)<900000) and b==b.decode().encode()
save('pair-sizes',sizes)
for tag in ('P','PB'):
    with tempfile.TemporaryDirectory(dir=O)as tmp:
        f=Path(tmp)/'trial.py'
        f.write_bytes(proved(tag))
        data=json.loads(subprocess.check_output([sys.executable,'-IB',str(L/'v1-build/originality.py'),str(f),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer']))
        assert data['static_checks_pass'] and data['sha256']==sizes[tag]['sha256'] and not data['team']['unique_unexplained_matches']
        save('peer-'+tag,data)
        print(tag,data['team']['comparisons'],flush=True)
```

### pline

```python
# shared proposal

# shared ownership

# shared orderproof

d=[]
for tag in ('V','C','P','PA','PB','PRQ','Never'):
    m=agent(proved(tag)if tag!='Never'else once(src.decode(),'    became=self.merge_twins()','    became={1:1,2:2}').encode())
# shared ownertest
table('pair-preserve',d)
for tag,cases in itertools.groupby(d,key=lambda x:x['tag']):
    cases=list(cases)
    print(tag,sum(x['matches']for x in cases),Counter(r['case']for r in cases if not r['matches']),[x['bound']for x in cases if x['case']=='bound'])
```

### pomatrix

```python
# shared proposal

# shared ownership

# shared orderproof

# shared branch
import random
forms='firm firm_ok firm_unquoted firm_conditional firm_wish firm_skip firm_loose firm_changed firm_code firm_multiple firm_link firm_qty firm_conflict firm_compound'.split()
jobs=list(product(range(6),forms,[0],['ok'],['one']))
jobs+=list(product(range(6),('declared','omitted'),range(4),('ok','split','unclear'),('one','two')))
jobs+=list(product(range(6),('double','one_at_time','hidden','no_contact','approval','otherline','quoted','cancelled','denied','end','dependent'),range(2),('ok','split'),('one',)))
jobs+=list(product(range(6),('together',),range(2),('both',),('one',)))
jobs+=list(product(range(6),('declared','omitted'),[0],['split'],['zero','reserve','short']))
out=[];ref={};scores=[]
for tag in ('V','P','PB'):
    mod=agent(proved(tag)); stats=defaultdict(Counter)
    seq=jobs.copy()
    if tag!='V':random.Random(6122).shuffle(seq)
    by={}
    for job in seq:
        r=runone(mod,job)
        j,f,g,p,k=job
        key='/'.join(map(str,job));by[key]=r
        if tag=='V':ref[key]=r
        base=ref[key]
        if tag=='C':assert base==r
        if tag=='B':assert base==r
        a,b=base['obtained'],r['obtained']
        different=base!=r
        stats[f].update(n=1,changed=int(different),scored=int(a>=0),base=int(a==1),done=int(b==1),gain=int(a==0 and b==1),lost=int(a==1 and b==0),requests=r['questions'],interp=r['interpretations'],extra=r['questions']-base['questions'])
        if tag=='V'or different:out.append(dict(tag=tag,key=key,shop=j,form=f,schema=g,buyer=p,limit=k,**r))
    if tag in ('V','P','PB'):
        for j in range(6):
            iso=agent(proved(tag))
            for job in jobs:
                if job[0]==j and job[1]in ('omitted','declared','firm','approval','together')and job[2]==0:
                    assert runone(iso,job)==by['/'.join(map(str,job))]
        if tag=='ARQF':chosen=by
        if tag=='ARQFB':assert by==chosen
    for f,z in stats.items():scores.append(dict(tag=tag,form=f,**z))
    print(tag,len(seq),sum(x['gain']for x in stats.values()),sum(x['lost']for x in stats.values()),sum(x['extra']for x in stats.values()),[(k,v['changed'])for k,v in stats.items()if v['changed']],flush=True)
table('pair-proposals',out);table('pair-proposal-summary',scores)
```

### pcheck

```python
# shared proposal

# shared ownership

# shared orderproof

# shared checkp

past('P','guards')
```

### pbudget

```python
# shared proposal

# shared ownership

# shared orderproof

# shared checkp

env=past('P','exercises')
clip=env['cells95']['exercises'].split('with ProcessPoolExecutor',1)[0]
exec(clip,env)
stats={}
frozen_data=json.loads(git(prior,L/'v95-plan/out/exercises.json'))
for tag in ('P',):
    env['propose95']=lambda name:proved(tag)
    seen,arr=env['visits95']('KB')
    reference=frozen_data['base'].copy()
    if tag=='ARQFB':reference.update(frozen_data['trial']['delta'])
    save('scratch-'+tag,seen)
    observed=json.loads(text(seen))
    diff=[k for k in observed if observed[k]!=reference[k]]
    print(tag,'serialized differences',len(diff),diff[:2],flush=True)
    assert observed==reference
    assert json.loads(text(arr))==frozen_data['arrivals']['KB' if tag=='ARQFB'else'V']
    stats[tag]=dict(summary=env['stats95'](seen),reversed=len(arr),ordered=digest(text(seen).encode()))
    save('pair-budget',stats)
```

### pwire

```python
# shared proposal
# shared baseline
# shared visitor
# shared ownership

# shared orderproof

import random
from types import SimpleNamespace
# shared basicpair
for tag in ('V','P','PB'):
    m=v.load(tag,proved(tag))
    seq=jobs.copy()
    if tag!='V':random.Random(6111).shuffle(seq)
    curr={'/'.join(map(str,k)):observe(m,*k)for k in seq}
    if tag=='V':ref=curr
    if tag=='P':primary=curr
    if tag=='PB':assert curr==primary
# shared pairledger
    table('pair-visits',data);save('pair-visits',stat)
```

### pstress

```python
# shared proposal
# shared baseline
# shared visitor
# shared ownership

# shared orderproof

import random
from types import SimpleNamespace
# shared strongpair
for tag in ('V','P'):
    m=v.load(tag,proved(tag))
    seq=jobs.copy()
    if tag!='V':random.Random(6111).shuffle(seq)
    curr={'/'.join(map(str,k)):observe(m,*k)for k in seq}
    if tag=='V':ref=curr
    if tag=='P':primary=curr
    if tag=='PB':assert curr==primary
# shared strongledger
    table('pair-stress',data);save('pair-stress',stat)
```

### pstore

```python
# shared proposal
# shared baseline
# shared visitor
# shared ownership

# shared orderproof

import random
from types import SimpleNamespace
# shared extrapair
for tag in ('V','P'):
    m=v.load(tag,proved(tag))
    seq=jobs.copy()
    if tag!='V':random.Random(6111).shuffle(seq)
    curr={'/'.join(map(str,k)):observe(m,*k)for k in seq}
    if tag=='V':ref=curr
    if tag=='P':primary=curr
    if tag=='PB':assert curr==primary
# shared extraledger
    table('pair-shops',data);save('pair-shops',stat)
```

### zscan

```python
# shared proposal

# shared ownership

# shared orderproof

# shared agreement

import tempfile
sizes={}
for tag in ('Z',):
    b=coherent(tag)
    sizes[tag]=dict(bytes=len(b),sha256=digest(b))
    print(tag,len(b),digest(b)[:16],flush=True)
    assert (0<len(b)<900000) and b==b.decode().encode()
save('coherent-sizes',sizes)
for tag in ('Z',):
    with tempfile.TemporaryDirectory(dir=O)as tmp:
        f=Path(tmp)/'trial.py'
        f.write_bytes(coherent(tag))
        data=json.loads(subprocess.check_output([sys.executable,'-IB',str(L/'v1-build/originality.py'),str(f),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer']))
        assert data['static_checks_pass'] and data['sha256']==sizes[tag]['sha256'] and not data['team']['unique_unexplained_matches']
        save('peer-'+tag,data)
        print(tag,data['team']['comparisons'],flush=True)
```

### zline

```python
# shared proposal

# shared ownership

# shared orderproof

# shared agreement

d=[]
for tag in ('V','C','Z','ZA','ZB','ZRQ','Never'):
    m=agent(coherent(tag)if tag!='Never'else once(src.decode(),'    became=self.merge_twins()','    became={1:1,2:2}').encode())
# shared ownertest
table('coherent-preserve',d)
for tag,cases in itertools.groupby(d,key=lambda x:x['tag']):
    cases=list(cases)
    print(tag,sum(x['matches']for x in cases),Counter(r['case']for r in cases if not r['matches']),[x['bound']for x in cases if x['case']=='bound'])
```

### zmatrix

```python
# shared proposal

# shared ownership

# shared orderproof

# shared agreement

# shared branch
import random
forms='firm firm_ok firm_unquoted firm_conditional firm_wish firm_skip firm_loose firm_changed firm_code firm_multiple firm_link firm_qty firm_conflict firm_compound'.split()
jobs=list(product(range(6),forms,[0],['ok'],['one']))
jobs+=list(product(range(6),('declared','omitted'),range(4),('ok','split','unclear'),('one','two')))
jobs+=list(product(range(6),('double','one_at_time','hidden','no_contact','approval','otherline','quoted','cancelled','denied','end','dependent'),range(2),('ok','split'),('one',)))
jobs+=list(product(range(6),('together',),range(2),('both',),('one',)))
jobs+=list(product(range(6),('declared','omitted'),[0],['split'],['zero','reserve','short']))
out=[];ref={};scores=[]
for tag in ('V','Z','ZB'):
    mod=agent(coherent(tag)); stats=defaultdict(Counter)
    seq=jobs.copy()
    if tag!='V':random.Random(6122).shuffle(seq)
    by={}
    for job in seq:
        r=runone(mod,job)
        j,f,g,p,k=job
        key='/'.join(map(str,job));by[key]=r
        if tag=='V':ref[key]=r
        base=ref[key]
        if tag=='C':assert base==r
        if tag=='B':assert base==r
        a,b=base['obtained'],r['obtained']
        different=base!=r
        stats[f].update(n=1,changed=int(different),scored=int(a>=0),base=int(a==1),done=int(b==1),gain=int(a==0 and b==1),lost=int(a==1 and b==0),requests=r['questions'],interp=r['interpretations'],extra=r['questions']-base['questions'])
        if tag=='V'or different:out.append(dict(tag=tag,key=key,shop=j,form=f,schema=g,buyer=p,limit=k,**r))
    if tag in ('V','Z','ZB'):
        for j in range(6):
            iso=agent(coherent(tag))
            for job in jobs:
                if job[0]==j and job[1]in ('omitted','declared','firm','approval','together')and job[2]==0:
                    assert runone(iso,job)==by['/'.join(map(str,job))]
        if tag=='ARQF':chosen=by
        if tag=='ARQFB':assert by==chosen
    for f,z in stats.items():scores.append(dict(tag=tag,form=f,**z))
    print(tag,len(seq),sum(x['gain']for x in stats.values()),sum(x['lost']for x in stats.values()),sum(x['extra']for x in stats.values()),[(k,v['changed'])for k,v in stats.items()if v['changed']],flush=True)
table('coherent-proposals',out);table('coherent-proposal-summary',scores)
```

### zcheck

```python
# shared proposal

# shared ownership

# shared orderproof

# shared agreement

# shared checkz

past('Z','guards')
```

### zbudget

```python
# shared proposal

# shared ownership

# shared orderproof

# shared agreement

# shared checkz

env=past('Z','exercises')
clip=env['cells95']['exercises'].split('with ProcessPoolExecutor',1)[0]
exec(clip,env)
stats={}
frozen_data=json.loads(git(prior,L/'v95-plan/out/exercises.json'))
for tag in ('Z',):
    env['propose95']=lambda name:coherent(tag)
    seen,arr=env['visits95']('KB')
    reference=frozen_data['base'].copy()
    if tag=='ARQFB':reference.update(frozen_data['trial']['delta'])
    save('scratch-'+tag,seen)
    observed=json.loads(text(seen))
    diff=[k for k in observed if observed[k]!=reference[k]]
    print(tag,'serialized differences',len(diff),diff[:2],flush=True)
    assert observed==reference
    assert json.loads(text(arr))==frozen_data['arrivals']['KB' if tag=='ARQFB'else'V']
    stats[tag]=dict(summary=env['stats95'](seen),reversed=len(arr),ordered=digest(text(seen).encode()))
    save('coherent-budget',stats)
```

### zwire

```python
# shared proposal
# shared baseline
# shared visitor
# shared ownership

# shared orderproof

# shared agreement

import random
from types import SimpleNamespace
# shared basicpair
for tag in ('V','Z','ZB'):
    m=v.load(tag,coherent(tag))
    seq=jobs.copy()
    if tag!='V':random.Random(6111).shuffle(seq)
    curr={'/'.join(map(str,k)):observe(m,*k)for k in seq}
    if tag=='V':ref=curr
    if tag=='Z':primary=curr
    if tag=='ZB':assert curr==primary
# shared pairledger
    table('coherent-visits',data);save('coherent-visits',stat)
```

### zstress

```python
# shared proposal
# shared baseline
# shared visitor
# shared ownership

# shared orderproof

# shared agreement

import random
from types import SimpleNamespace
# shared strongpair
for tag in ('V','Z'):
    m=v.load(tag,coherent(tag))
    seq=jobs.copy()
    if tag!='V':random.Random(6111).shuffle(seq)
    curr={'/'.join(map(str,k)):observe(m,*k)for k in seq}
    if tag=='V':ref=curr
    if tag=='Z':primary=curr
    if tag=='ZB':assert curr==primary
# shared strongledger
    table('coherent-stress',data);save('coherent-stress',stat)
```

### zstore

```python
# shared proposal
# shared baseline
# shared visitor
# shared ownership

# shared orderproof

# shared agreement

import random
from types import SimpleNamespace
# shared extrapair
for tag in ('V','Z'):
    m=v.load(tag,coherent(tag))
    seq=jobs.copy()
    if tag!='V':random.Random(6111).shuffle(seq)
    curr={'/'.join(map(str,k)):observe(m,*k)for k in seq}
    if tag=='V':ref=curr
    if tag=='Z':primary=curr
    if tag=='ZB':assert curr==primary
# shared extraledger
    table('coherent-shops',data);save('coherent-shops',stat)
```

### depgraph

```python
vdir=L/'v95-plan/out'
bdir=L/'v94-build/out'
def records(path,rev):
    assert git(rev,path)==path.read_bytes()
    return rows(path)
functions={r['function']:r for r in records(vdir/'function-paths.csv',prior)}
states={r['variable']:r for r in records(vdir/'resolved.csv',prior)}
access=records(bdir/'access.csv',frozen)
bindings=records(bdir/'bindings.csv',frozen)
oldtree=ast.parse(old);newtree=ast.parse(src)
def allnodes(tree):
    return {f'{c.name}.{n.name}'if c else n.name:n for c in [None]+[s for s in tree.body if isinstance(s,ast.ClassDef)] for n in (c or tree).body if isinstance(n,ast.FunctionDef)}
n83=allnodes(oldtree);n94=allnodes(newtree)
m=agent()
one=git('4ed615d02a29a1a3c0cadcbd81a8d6d09e684cc6',Path('forks/fork_2/agent_v110.py'))
scope=git('4ed615d02a29a1a3c0cadcbd81a8d6d09e684cc6',Path('forks/fork_2/analysis/v111-plan/race61/paths-Codex.tsv'))
import io
ref=list(csv.DictReader(io.StringIO(scope.decode()),delimiter='\t'))
shared=git('4ed615d02a29a1a3c0cadcbd81a8d6d09e684cc6',Path('forks/fork_2/analysis/v111-plan/race61/shared-Codex.tsv'))
names={x['key'].split('.')[-1] for x in csv.DictReader(io.StringIO(shared.decode()),delimiter='\t')}
names.update('field_new field_tries field_hit field_done accepted field_blocked hr_pair_rest hr_replies field_review named_rows named_terms hr_memo key_memo row_keys quiet_lists refs ref_values msg_used no_contact approved_scope unclear cart_view cart_seen_at stale_order supply_hold role_map cart_lines stock_key asks step consent money payable money spent calls basket price_key bought mode_set'.split())
groups={
'parse':'brief_conflicts shared_shelf reread_brief read_process field_terms field_answer merge_twins bind_fits promote_wishes need_codes state_mark unmix read_limits',
'discovery':'choice_due finish_ask choice_ready hr_settle_single hr_follow_second lists_off clear_quiet count_ask set_lanes adopt_labels settle lane_keys',
'facts':'_g _facts _fact_block _flat_block _flat_blocks _restore _folded_keys _fold_twins _join_twins gather_extras unspelled row_kind records_in key_table table_of field_details field_conflict category_key title_key owner_of learn_rows',
'answers':'grounded_needs hx_anchor_needs hx_named hx_grounded hr_clean_need hr_fresh_need hr_value_check hr_ground hr_take_changes he_relate',
'links':'_y _amounts _hr_same_amount _hr_affirmed _hx_deciding hr_cache hr_store_texts hr_store_texts_now hr_store_phrases hr_store_phrases_now hr_item_records hr_anchor_props trail_chains trail recheck_links facts_denied',
'fit':'hr_sound_cart hr_upgrade hr_rank hr_need_verdict hr_line_report hr_texts states_value line_faults hr_candidates basket_ok',
'actions':'gate_due basket_effect act cart_tool payment_recorded decline_now finish run end_episode gate check_duties is_buy'}
lookup=defaultdict(set)
for x in ref:lookup[x['site'].split('.')[-1]].add(x['group'])
for g,w in groups.items():
    for k in w.split():lookup[k].add(g)
methods=defaultdict(list)
for name in n94:methods[name.split('.')[-1]].append(name)
projections=[]
for a in ref:
    key=a['site'].split('.')[-1];targets=methods[key]
    projections.append(dict(train=a['site'],stage=a['group'],direct='|'.join(targets),same_name=bool(targets)))
table('crosswalk',projections)
focus=set(r['method']for r in load('functions'))
focus.update(k for key in lookup for k in methods[key])
source=[]
for label,tree in [('train110',ast.parse(one)),('kite83',oldtree),('fork4v94',newtree)]:
    direct=[]
    for k,n in allnodes(tree).items():
        calls=[t for t in ast.walk(n)if isinstance(t,ast.Call)and isinstance(t.func,ast.Attribute)and t.func.attr=='needs_now']
        reads=[t for t in ast.walk(n)if isinstance(t,ast.Attribute)and t.attr in ('musts','told','dropped') and isinstance(t.ctx,ast.Load)]
        if calls or reads:
            source.append(dict(agent=label,scope=k,line=n.lineno,calls='|'.join(str(t.lineno)for t in calls),item='|'.join(sorted(set(t.attr+'@'+str(t.lineno) for t in reads)))))
        if calls:direct.append(k)
        if label=='fork4v94'and(calls or reads):focus.add(k)
    print(label,len(direct),'direct')
table('needs',source)
assert focus<=functions.keys()
table('dependency-methods',[dict(stages='|'.join(sorted(lookup[k.split('.')[-1]])),same83=k in n83 and ast.dump(n94[k])==ast.dump(n83[k]),**functions[k])for k in sorted(focus)])
table('dependency-locals',[r for r in bindings if r['scope'].split('@')[0]in focus])
tracked={k:v for k,v in states.items()if k.split('.')[-1]in names or k in {x['variable']for x in load('state')}}
table('dependency-state',[tracked[k]for k in sorted(tracked)])
table('dependency-sites',[r for r in access if r['variable']in tracked])
reach={k:0 for k in focus if k=='Request.needs_now'}
for distance in range(1,len(functions)+1):
    previously=set(reach)
    for k in previously:
        for site in functions[k]['callers'].split('|'):
            if site in functions:reach.setdefault(site,distance)
    if set(reach)==previously:break
table('upstream',[dict(scope=k,steps=d,through='|'.join(sorted(x for x in functions[k]['calls'].split('|')if reach.get(x)==d-1)),area=functions[k]['area'])for k,d in sorted(reach.items(),key=lambda i:(i[1],i[0]))])
print(len(projections),sum(x['same_name']for x in projections),len(focus),len(tracked),len(reach),Counter(reach.values()),len(load('dependency-sites')))
print('missing',sorted(set(x['train'].split('.')[-1] for x in projections if not x['direct'])))
```

### cache

```python
# shared cachebase

cases=[]
profiles=[('cord','gauge','5 mm','length','2 m'),('tray','width','8 cm','weight','2 kg'),('drive','capacity','2 GB','rate','250 MB/s'),('lamp','voltage','220 V','power','18 W')]
def snapshot(h,key):
    return dict(words=sorted(h.record_words('keys')),units=h.unit_sizes(),terms=h.hr_store_texts(1),phrases=h.hr_store_phrases(1,key),amount=h.amount_word('2kg'),up=h.unit_up('mm'))
def reset(h):
    h.word_cache=(-1,set());h.unit_cache=(-1,{});h.hr_memo={}
def cachemark(h):
    return len(h.full),h.rows_rev,h.step,len(h.hr_memo)
for tag in ('V','K','H','KH','KHD','I','F'):
    m=agent(revision(src,tag))
    for j,(item,f,v,g,w) in enumerate(profiles*2):
        for case in 'same_step next_step unchanged revisit new_id miss unrelated empty replace_value stale singleton flat direct title same_count'.split():
            h=init(m);h.items=[m.Item(item,item,1,[])]
            def row(ident,k,x):return dict(sku=ident,title=item,category=item,price=10,stock=4,attributes={k:x,'grade':'A'})
            h.id_key='sku'
            if j>=4:h.category_key=lambda:'category'
            a=row('S-21',f,v)
            h.absorb(dict(results=[a]))
            assert list(h.full)==['S-21'],(h.full,h.rows)
            before=snapshot(h,g);count=cachemark(h)
            if case=='next_step':h.env.step+=1
            r=row('S-21',g,w)
            if case=='replace_value':r=row('S-21',f,w)
            if case=='new_id':r=row('S-22',g,w)
            if case=='revisit':r=a.copy()
            if case=='unchanged':r=dict(a,price=11)
            if case=='unrelated':r=dict(reply='thanks')
            if case=='empty':r={}
            if case=='same_count':r=dict(a,attributes={f:'3 mg','grade':'A'})
            if case=='title':r=dict(a,title='updated '+item)
            if case=='miss':r=dict(sku='S-21',stock=2)
            if case=='stale':r['stale']=True
            if case=='singleton':r['attributes']={g:w}
            if case=='flat':r.pop('attributes');r[g]=w
            if case=='direct':h.full['S-21']['attributes']={g:w,'grade':'A'}
            else:h.absorb(dict(results=[r]))
            word=h.word_cache[1];unit=h.unit_cache[1]
            current=snapshot(h,g);after=cachemark(h)
            misses=[int(word is not h.word_cache[1]),int(unit is not h.unit_cache[1]),int(after[-1]!=count[-1])]
            reset(h);expected=snapshot(h,g)
            delta=[k for k in current if current[k]!=expected[k]]
            cases.append(dict(tag=tag,case=case,shop=item,category=h.category_key(),fixed=j>=4,before=text(before),count=text(count),after=text(after),rebuild=text(misses),observed=text(current),recomputed=text(expected),mismatch='|'.join(delta),current_table=text(h.key_table()),latest=text(r)))
    print(tag,Counter(k['case']for k in cases if k['tag']==tag and k['mismatch']))
table('cache',cases)
```

### dialog

```python
m=agent()
notes=[];ex=[]
for j,(item,other) in enumerate([('hose','plug'),('lamp','clip'),('pan','lid'),('mat','strip')]):
    for case in 'missing ok leaked_wish wrong missing_role duplicate_shelf weak_second lost_field no_items'.split():
        q='Buy one '+item+' with finish exactly matte.'
        h=init(m,q)
        entry=dict(name=item,shelf='fixture',quantity=1,musts=[])
        a=dict(items=[entry],roles=h.roles.copy(),messages=1)
        if case in ('ok','weak_second'):entry['musts']=['finish: matte']
        if case=='wrong':entry['musts']=['finish: glossy']
        if case=='lost_field':entry['musts']=['material: steel'];q+=' It must be steel.';h.request=q
        if case=='leaked_wish':
            h.request=q='Buy one '+item+'. I prefer matte if available.'
            a['wishes']=['finish: matte']
        if case=='missing_role':a['roles'].pop('buy')
        if case=='no_items':a['items']=[]
        if case in ('duplicate_shelf','weak_second'):
            h.request=q='Buy one '+item+' with finish exactly matte and a separate '+other+'.'
            a['items'].append(dict(entry,name=other,musts=[]))
        second=copy.deepcopy(a)
        if case=='weak_second':second['items']=second['items'][:1];second['items'][0]['musts']=[]
        if case in ('missing_role','no_items'):second=dict(items=[dict(entry,musts=['finish: matte'])],roles=h.roles.copy())
        asks=[]
        h.start_forbid=lambda:None
        h.read_forbidden=lambda started:None
        def ask(task,*args,**kwargs):
            asks.append(task)
            return copy.deepcopy(a if len(asks)==1 else second)
        h.ask=ask
        h.read_request()
        ex.append(dict(item=item,case=case,request=q,calls=text(asks),original=text(a),reread=text(second),count=len(h.items),needs=text(h.needs_now()),wishes=text(h.brief.get('wishes')),trace=text(h.trace)))
    for shape in ('single','pair','due','condition','step'):
        for case in 'unclear split matched free malformed out wrong missing invented reverse converted late drop wrong_drop'.split():
            h=init(m);h.items=[m.Item(item,'test',1,[]),m.Item(other,'other',1,[])]
            h.brief=dict(ask_first=['finish'])
            h.lanes={1:['finish','material']};h.plan_order=[1];h.lane_used={1:set()};h.lane_found={1:0};h.lane_spent={1:0}
            if shape in ('due','condition','step'):h.process=[dict(when='choose',step='Ask me about finish for the '+item+'.',messages=1,reply=shape!='step')]
            labs=['finish','material']if shape in ('pair','condition')else['finish']
            response='I did not follow that. Could you put it another way?'
            result={}
            if case=='split':response='One question at a time please.';result={'crowded':[1]}
            if case=='free':response='Anything is fine.';result={'free':[dict(item=1,property='finish')]}
            if case in ('matched','malformed','out','wrong','missing','invented','reverse','converted','late'):
                response='For the '+item+' I need a matte finish.'
                info=dict(item=1,need='finish: matte')
                if case=='missing':info.pop('item')
                if case=='malformed':info['item']=0
                if case=='out':info['item']=7
                if case=='wrong':info['item']=2
                if case=='invented':response='I cannot understand this question.'
                if case=='reverse':response='Do not get a matte finish for the '+item+'.'
                if case=='converted':response='I need at most 5 cm in width.';info['need']='width: at least 5 cm'
                if case=='late':h.items[0].told=['finish: red']
                result=dict(needs=[info])
            if case in ('drop','wrong_drop'):
                h.items[0].musts=['finish: matte'];h.items[1].musts=['finish: green']
                response='Forget about finish on the '+item+'.'
                result={'drop':[dict(item=2 if case=='wrong_drop'else 1,property='finish')]}
            def infer(*args):
                h.hr_replies=[response];h.he_drop_said=[response]
                return copy.deepcopy(result)
            h.hear=infer
            h.ask=lambda *a,**kw:{}
            h.judges=lambda:False
            for turn in range(1,3 if case in ('unclear','split')else 2):
                previous=h.needs_now()
                h.finish_ask(1,labs,False,[(1,h.ask_text(1,labs),response)],[])
                then=h.next_ask(h.lanes,h.lane_found,h.lane_spent,h.lane_used)
                notes.append(dict(item=item,shape=shape,case=case,turn=turn,reply=response,model=text(result),before=text(previous),active=text(h.needs_now()),used=text(sorted(h.lane_used.get(1,set()))),tries=str(h.field_tries),done=str(sorted(h.field_done)),enough=h.choice_ready(),due=text(list(h.choice_due())),follow=text(h.follow_up),next=text(then),pending=str(getattr(h,'hr_pair_rest',{})),accepted=str(h.accepted),dropped=text([i.dropped for i in h.items])))
table('reading',ex);table('interpreted',notes)
for x in ex[:9]:print(x['case'],x['calls'],x['count'],x['needs'])
for x in notes[:16]:print(x['case'],x['active'],x['used'],x['next'])
```

### aliases

```python
m=agent()
# shared aliasbody
table('aliases',observations)
print(Counter((a['case'],a['visible'])for a in observations))
```

### aliasfix

```python
m=agent(src.replace(b"  def twins(name:str,spec:Row,other:str,slot:Row)->bool:",b"  def twins(name:str,spec:Row,other:str,slot:Row)->bool:\n    return False"))
# shared aliasbody
table('strict-aliases',observations)
print(Counter((a['case'],a['visible'])for a in observations))
```

### itemflow

```python
tree=ast.parse(src)
lines=src.decode().splitlines()
class Flow(ast.NodeVisitor):
    def __init__(self):
        self.parents=[];self.scopes=[];self.out=[]
    def visit(self,n):
        scope=isinstance(n,(ast.ClassDef,ast.FunctionDef))
        if scope:self.scopes.append(n.name)
        self.parents.append(n)
        super().visit(n)
        self.parents.pop()
        if scope:self.scopes.pop()
    def visit_Attribute(self,n):
        if n.attr in ('musts','told','dropped','qty','shelf','name')and self.scopes:
            receiver=ast.unparse(n.value)
            kind='read'
            p=self.parents[-2]
            if isinstance(n.ctx,ast.Store):kind='assign'
            if isinstance(p,ast.Subscript)and isinstance(p.ctx,ast.Store):kind='indexed'
            if isinstance(p,ast.Attribute)and p.attr in ('append','extend','add','discard','remove','pop','clear','update'):kind=p.attr
            family='other self'if receiver=='self' and self.scopes[0]not in ('Item','_HeNeedView')else 'view'if self.scopes[0]=='_HeNeedView'else 'item or alias'
            self.out.append(dict(scope='.'.join(self.scopes),family=family,name=n.attr,receiver=receiver,operation=kind,line=n.lineno,source=lines[n.lineno-1].strip()))
        self.generic_visit(n)
v=Flow();v.visit(tree)
table('item-sites',v.out)
print(len(v.out),Counter((r['name'],r['operation'])for r in v.out if r['family']=='item or alias'and r['name']in ('musts','told','dropped')))
s=[]
m=agent()
for channel in ('model_update','direct_answer','guarded_answer'):
    for idx in (None,0,1,2,3,'',-1,'left',True):
        for verb in ('add','drop'):
            h=init(m);h.items=[m.Item('sheet','paper',1,['finish: matte']),m.Item('cap','cover',1,['finish: matte'])]
            h.lanes={1:['finish'],2:['finish']};h.lane_used={1:set(),2:set()};h.brief={}
            row={'need':'finish: '+('satin'if verb=='add'else 'matte')}
            if idx is not None:row['item']=idx
            sent='For the sheet only, '+('make the finish satin.' if verb=='add'else 'ignore finish.')
            h.judges=lambda:False;h.ask=lambda *a,**kw:{}
            before=h.needs_now();resolved=h.entry_item(row)
            if channel=='model_update':h.change_needs({verb:[row]},[sent],[])
            else:
                if verb=='drop':row={'property':'finish',**row}
                heard={'needs'if verb=='add'else 'drop':[row]}
                h.he_drop_said=h.hr_replies=[sent]
                if channel=='direct_answer':h.take_heard(heard,[])
                else:
                    h.hear=lambda *a:heard
                    h.finish_ask(1,['finish'],False,[(1,'What finish?',sent)],[])
            after=h.needs_now()
            owner=next((k for k in (1,2)if [x for x in before if x[0]==k]!=[x for x in after if x[0]==k]),0)
            s.append(dict(channel=channel,input=text(idx),verb=verb,resolved=resolved,affected=owner,before=text(before),after=text(after),request=sent))
table('attribution',s)
print(Counter((a['channel'],a['affected'])for a in s))
```

### cost

```python
# shared cachebase

cases=[]
for tag in ('V','K','KH','KHD','I','F'):
    m=agent(revision(src,tag))
    for n in (1,12,120):
        for kind in ('empty','same','price','content','add','next','wrong_type'):
            h=init(m);h.items=[m.Item('cord','fixture',1,[])]
            h.id_key='sku';h.category_key=lambda:'category'
            def entry(i):
                return dict(sku='S-'+str(100+i),title='cord',category='fixture',price=20,attributes={'gauge':'5 mm','rating':'A'})
            h.absorb(dict(results=[entry(k)for k in range(n)]))
            def warm():
                return (sorted(h.record_words('keys')),h.unit_sizes(),h.hr_store_texts(1))
            warm()
            dirty=0;work=0;rechecked=0;diff=0
            for turn in range(12):
                row=entry(turn%n)
                if kind=='empty':row={'reply':'thank you'}
                if kind=='price':row['price']=turn+1
                if kind=='content':row['attributes']={'length':str(turn+1)+' m','grade':'good'}
                if kind=='add':row=entry(n+turn)
                if kind=='next':h.env.step+=1
                if kind=='wrong_type':row['attributes']['gauge']=str(turn)if turn%2 else False
                p=h.word_cache[1];mk=h.unit_cache[1];m0=len(h.hr_memo);m1=h.hr_memo
                h.absorb(dict(results=[row]));del row
                u=warm()
                first=int(h.word_cache[1]is not p)+int(h.unit_cache[1]is not mk)
                w=int(len(h.hr_memo)!=m0 or m1 is not h.hr_memo)
                dirty+=first;work+=len(h.full)*first;rechecked+=w
                if turn==11:
                    h.word_cache=(-1,set());h.unit_cache=(-1,{});h.hr_memo={}
                    diff=int(u!=warm())
            cases.append(dict(tag=tag,case=kind,initial=n,steps=12,refresh=dirty,volume=work,rechecked=rechecked,different=diff))
table('cache-work',cases)
print([(r['tag'],r['case'],r['volume'],r['different'])for r in cases if r['initial']==120])
```

### overlay

```python
# shared proposal
# shared baseline
# shared visitor
# shared ownership

# shared orderproof

# shared agreement

import random
from types import SimpleNamespace
# shared extrapair
# shared cachebase

for tag in ('V','Z','ZI','ZF'):
    b=revision(coherent('Z'),tag[1:]) if tag in ('ZI','ZF')else coherent(tag)
    print(tag,len(b),digest(b))
    m=v.load(tag,b)
    seq=jobs.copy()
    if tag!='V':random.Random(6111).shuffle(seq)
    curr={'/'.join(map(str,k)):observe(m,*k)for k in seq}
    if tag=='V':ref=curr
    if tag=='Z':primary=curr
    if tag in ('ZI','ZF'):assert curr==primary
# shared extraledger
    table('overlay',data);save('overlay',stat)
```

### inventory

```python
# shared proposal

# shared ownership

# shared orderproof

# shared agreement

import dis
base=L/'v94-build/out';dep=L/'v95-plan/out'
pins={}
for directory,commit,files in ((base,frozen,'access.csv bindings.csv fields.csv inventory.json dispatch.csv observed_calls.csv'),(dep,prior,'bindings.csv resolved.csv function-paths.csv item-sites.csv')):
    for file in files.split():
        name=directory/file
        assert git(commit,name)==name.read_bytes()
        pins[str(name)]=digest(name.read_bytes())
def codeobjects(c):
    yield c
    for v in c.co_consts:
        if isinstance(v,types.CodeType):yield from codeobjects(v)
def survey(b):
    regions=[];records=[]
    code=compile(b,'artifact','exec')
    for num,c in enumerate(codeobjects(code)):
        scope=c.co_qualname
        owner=scope+'@'+str(c.co_firstlineno)+'/'+str(num)
        slots=defaultdict(lambda:defaultdict(set))
        params=c.co_argcount+c.co_kwonlyargcount+bool(c.co_flags&4)+bool(c.co_flags&8)
        for k in c.co_varnames[:params]:slots[k]['parameter'].add(c.co_firstlineno)
        for origin,seq in [('fast',c.co_varnames),('closure',c.co_freevars),('cell',c.co_cellvars),('name',c.co_names)]:
            for k in seq:slots[k][origin].add(c.co_firstlineno)
        for op in dis.get_instructions(c):
            if op.opcode in dis.hasname+dis.haslocal+dis.hasfree and isinstance(op.argval,str):
                slots[op.argval][op.opname].add(op.positions.lineno or c.co_firstlineno)
        regions.append(dict(scope=owner,first=c.co_firstlineno,args=params,local=c.co_nlocals,cell=len(c.co_cellvars),free=len(c.co_freevars),names=len(c.co_names),symbols=len(slots)))
        for k,d in slots.items():records.append(dict(scope=owner,symbol=k,operations=text({op:sorted(v)for op,v in d.items()})))
    return regions,records
class Paths(ast.NodeVisitor):
    def __init__(self):
        self.scope=[];self.sites=[];self.func={}
    def trace(self,kind,target,x,y=None):
        def show(t):return ast.unparse(t)[:240]if t is not None else ''
        self.sites.append(dict(scope='.'.join(self.scope)or'<module>',line=target.lineno,offset=target.col_offset,kind=kind,expression=show(x),value=show(y),value_type=type(y.value).__name__ if isinstance(y,ast.Constant)else type(y).__name__ if y is not None else ''))
    def visit(self,x):
        named=isinstance(x,(ast.FunctionDef,ast.ClassDef,ast.Lambda,ast.GeneratorExp,ast.ListComp,ast.SetComp,ast.DictComp))
        if named:self.scope.append(getattr(x,'name','<'+type(x).__name__+'@'+str(x.lineno)+','+str(x.col_offset)+'>'))
        if isinstance(x,ast.FunctionDef):
            self.func['.'.join(self.scope)]=ast.dump(x)
            args=x.args.posonlyargs+x.args.args
            for arg,d in list(zip(args,[None]*(len(args)-len(x.args.defaults))+x.args.defaults))+list(zip(x.args.kwonlyargs,x.args.kw_defaults)):
                self.trace('default'if d is not None else 'argument',arg,arg,d)
            for arg in (x.args.vararg,x.args.kwarg):
                if arg:self.trace('variadic',arg,arg)
        if isinstance(x,(ast.Name,ast.Attribute)):self.trace(type(x).__name__+'.'+type(x.ctx).__name__,x,x)
        if isinstance(x,ast.Subscript):self.trace('index.'+type(x.ctx).__name__,x,x.value,x.slice)
        if isinstance(x,(ast.Assign,ast.AnnAssign,ast.NamedExpr,ast.AugAssign)):
            for key in x.targets if isinstance(x,ast.Assign)else[x.target]:self.trace(type(x).__name__,x,key,x.value)
        if isinstance(x,(ast.For,ast.comprehension)):self.trace('iterate',x.target,x.target,x.iter)
        if isinstance(x,ast.ExceptHandler)and x.name:self.trace('exception',x,ast.Name(id=x.name,ctx=ast.Store()),x.type)
        if isinstance(x,ast.Dict):
            for key,value in zip(x.keys,x.values):self.trace('dict',x,key,value)
        if isinstance(x,ast.Call):
            self.trace('call',x,x.func)
            for k in x.keywords:self.trace('keyword',k,ast.Constant(k.arg),k.value)
            if isinstance(x.func,ast.Attribute)and x.func.attr in ('get','setdefault','pop','popitem','clear','update','copy','add','append','remove','discard','extend','insert','sort','reverse','difference_update','intersection_update','set','write'):
                self.trace('mapping.'+x.func.attr,x,x.func.value,x.args[0]if x.args else None)
            if isinstance(x.func,ast.Name)and x.func.id in ('getattr','setattr','delattr','hasattr')and len(x.args)>1:self.trace('indirect.'+x.func.id,x,x.args[0],x.args[1])
        if isinstance(x,(ast.Global,ast.Nonlocal)):self.trace(type(x).__name__,x,x)
        if isinstance(x,(ast.Yield,ast.YieldFrom,ast.Return)):self.trace('result',x,x.value)
        super().visit(x)
        if named:self.scope.pop()
full={}
for tag,b in [('v94',src),('Z',coherent('Z'))]:
    a=Paths();a.visit(ast.parse(b))
    regions,data=survey(b)
    if tag=='v94':
        table('all-scopes',regions);table('all-symbols',data);table('all-sites',a.sites)
        oldfunc=a.func;changed=[];oldsites=a.sites;olddata=data;oldregions=regions
    else:
        changes={k for k in oldfunc.keys()|a.func.keys()if oldfunc.get(k)!=a.func.get(k)}
        changed=sorted(changes)
        table('candidate-sites',[s for s in a.sites if any(s['scope']==k or s['scope'].startswith(k+'.')for k in changes)])
        assert changes=={'Request.merge_twins','Runtime.act'}
    full[tag]=dict(bytes=len(b),sha256=digest(b),methods=len(a.func),objects=len(regions),symbols=len(data),sites=len(a.sites),changed=changed,kinds=dict(Counter(x['kind']for x in a.sites)))
    print(tag,len(regions),len(data),len(a.sites),changed)
from collections import deque
# Method semantics are compared separately. Match shifted sites by original line and structural identity.
base_lines=src.decode().splitlines();candidate=b.decode().splitlines()
extra=set()
for start,end in [('      if od and getattr(self,\'separate_pair\',False):','      if od and self.consent and getattr(self,'),('      if twin and len(self.items)==2','      if twin is None:')]:
    lo=next(i for i,s in enumerate(candidate)if s.startswith(start))
    hi=next(i for i,s in enumerate(candidate)if i>lo and s.startswith(end))
    extra.update(range(lo+1,hi+1))
line_map={k:l for k,l in enumerate((i for i in range(1,len(candidate)+1)if i not in extra),1)}
assert len(line_map)==len(base_lines)
assert ast.dump(ast.parse('\n'.join(candidate[i-1]for i in line_map.values())))==ast.dump(ast.parse(src))
def scope_name(s):return re.sub(r'@\d+,\d+>', '>',s)
def reconcile(old,new,key,where):
    lookup=defaultdict(deque)
    for j,x in enumerate(new,1):lookup[key(x,False)].append(j)
    matches=[]
    for j,x in enumerate(old,1):
        ids=lookup[key(x,True)]
        assert ids,(j,x)
        i=ids.popleft()
        matches.append(dict(old=j,new=i,before=where(x),after=where(new[i-1]),status='kept'))
    for ids in lookup.values():
        for i in ids:matches.append(dict(old='',new=i,before='',after=where(new[i-1]),status='added'))
    assert len(matches)==len(new)==len({x['new']for x in matches})
    return matches
def sitekey(r,old):
    return (scope_name(r['scope']),line_map[r['line']]if old else r['line'],r['kind'],r['expression'],r['value'],r['value_type'])
def location(r):return str(r['line'])+'@'+str(r['offset'])
def codekey(r,old):
    n,k=r['scope'].rsplit('@',1);l=int(k.split('/')[0])
    return n,line_map[l]if old else l,r.get('symbol')
sitejoins=reconcile(oldsites,a.sites,sitekey,location)
assert all(a.sites[r['new']-1]['line']in extra for r in sitejoins if r['status']=='added')
symjoins=reconcile(olddata,data,codekey,lambda x:x['scope'])
objjoins=reconcile(oldregions,regions,codekey,lambda x:x['scope'])
assert all(any(r['after'].startswith(k+'@')or r['after'].startswith(k+'.')for k in changes)for r in symjoins+objjoins if r['status']=='added')
for tag,original,joins in (('sites',a.sites,sitejoins),('symbols',data,symjoins),('scopes',regions,objjoins)):
    table('compare-'+tag,joins)
    table('trial-'+tag,original)
    print(tag,Counter(r['status']for r in joins))
table('added-sites',[dict(**x,against='coherent-preserve + coherent-visits'if x['scope'].startswith('Request.')else 'coherent-stress + coherent-shops + retained-Z')for x in a.sites if x['line']in extra])
save('inventory',dict(pins=pins,summary=full,inserted=sorted(extra),matched=dict(sites=len(oldsites),symbols=len(olddata),objects=len(oldregions)),removed=0))
```

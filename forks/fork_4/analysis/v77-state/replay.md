# Reproduce the state and dependency review

Run in Bash from the private ORO Git root, using CPython 3.12 and a disposable checkout containing this review and the v76 files at `3808cb347ce4bf88279731a9651ab7b9e2c37425`. The [previous study](../v77-plan/replay.md) supplies the frozen trial generator and merchant panels. Use its fixture history and the current comparison inventory. Keep the working and distribution files at the v76 digest. Scratch files go under `/tmp/oro-f4-v1/v77-state`. Use a fresh directory for a full replay. The scan requires several GB temporarily. No provider, wallet, live purchase or submission is used.

Run the first block with no positional arguments for the full replay. For a subset, set the shell arguments to the desired labels first, for example `set -- prepare graph unit revisions trace`. Each panel gets an isolated interpreter. The earlier helper module has mutable store fixtures. The inherited question programs reload it before each set. Run prepare before any trial and graph before trace. Timings and peer counts can change across hosts and checkouts. Compare the newly measured decisions against the [saved evidence](out/verified.json) and use [the separate verifier](verify.md) to check the archive.

## Driver

```bash
python3 -IB - "$@" <<'RUNSTATE'
from pathlib import Path
import re,subprocess,sys
assert sys.version_info[:2]==(3,12)
work=Path('/tmp/oro-f4-v1/v77-state')
(work/'out').mkdir(parents=True,exist_ok=True)
doc=Path('forks/fork_4/analysis/v77-state/replay.md').read_text()
chunks=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.M|re.S))
panels={
 "prepare": "prepare",
 "moves": "moves",
 "graph": "graph",
 "unit": "shops matrix unit",
 "amount": "shops matrix amount",
 "contrasts": "rival contrasts",
 "revisions": "shops revisions",
 "attributes": "shops attributes",
 "wording": "shops wording",
 "trace": "shops trace",
 "aliases": "aliases",
 "question": "question bound",
 "visits": "visits bound",
 "retain": "retain bound",
 "payment": "payment",
 "holdout": "rival holdout",
 "finance": "finance build",
 "scan": "scan build"
}
assert set(chunks)=={'common'}|{name for s in panels.values()for name in s.split()}
for k in sys.argv[1:] or panels:
    script='\n'.join(chunks[x] for x in ['common',*panels[k].split()])
    print('Running',k,flush=True)
    subprocess.run([sys.executable,'-IB','-'],input=script.encode(),check=True)
RUNSTATE
```

## Source blocks

### common

```python
from pathlib import Path
import ast,sys,types,inspect,json,re,hashlib,subprocess,csv,copy,itertools
from collections import Counter,defaultdict
from types import SimpleNamespace
from unittest.mock import patch
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
lab=root/'analysis/v77-state'
study=root/'analysis/v77-plan'
pin='3808cb347ce4bf88279731a9651ab7b9e2c37425'
tmp=Path('/tmp/oro-f4-v1/v77-state')
out=tmp/'out'
def at(path,rev=pin):
    b=subprocess.check_output(['git','show',rev+':'+str(path)])
    assert b==path.read_bytes(),path
    return b
def h(b):return hashlib.sha256(b).hexdigest()
def pack(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def save(name,x):(out/(name+'.json')).write_text(json.dumps(x,sort_keys=True,ensure_ascii=False,indent=1)+'\n')
def rows(name,labels,records):
    with (out/(name+'.csv')).open('w',newline='')as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(labels.split())
        writer.writerows(records)
doc=at(study/'replay.md').decode()
prior={k:b for k,b in re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.M|re.S)}
g={}
exec(prior['common'].replace('out.mkdir(parents=True,exist_ok=True)',''),g)
base,trial,v,archived,one=[g[k]for k in ('base','trial','v','archived','one')]
assert out==tmp/'out'
control=at(root/'agent_v76.py',archived)
assert control==base==at(root/'agent.py')==at(root/'dist/agent.py')
plans=json.loads(at(study/'out/verified.json'))
assert plans['frozen']['sha256']==h(base) and plans['candidate']['sha256']==h(trial('PRAJ'))

def body(tag):
    root,_,mods=tag.partition('+')
    t=trial(root).decode()
    if 'X'in mods:
        a=next(x for x in t.splitlines() if "The requirements changed at the checkout: Aura put" in x and "now in force" in x and "said+"in x)
        b=next(x for x in t.splitlines() if "The requirements changed at the checkout: Aura put" in x and "now in force" in x and "checked out"in x)
        prefix=a.split("return ",1)[1].split("+'). '",1)[0]
        assert prefix in b and t.count(prefix)==2
        t=t.replace(prefix,'swap_text()')
        start="    self.trace.append({'kind':'late_swap','line':line,'with':ident,'calls':len(calls),'go':go})"
        t=one(t,start,start+'\n    def swap_text():return '+prefix)
    if 'S'in mods:
        t=one(t,"    if ask and len(self.items)==1","    if ask and len(self.items)==1 and (not self.money or type(self.money)is str and self.currency_ok(self.money))")
    if 'B'in mods:
        t=one(t,"self.rows.get(i,{}).get('currency') or self.money or self.brief.get('budget_unit')","self.money or self.rows.get(i,{}).get('currency') or self.brief.get('budget_unit')")
    if 'T'in mods:
        needle="      if re.search(r'\\b(subtotal|total|amount due|payable)\\b',key) and not _units(k):"
        t=one(t,needle,"      if key=='subtotal' and 'total'in data:continue\n"+needle)
    if 'D'in mods:
        needle="      if re.search(r'\\b(subtotal|total|amount due|payable)\\b',key) and not _units(k):"
        t=one(t,needle,"""      if receipt and k=='subtotal' and 'total'in data:
        if self.price_figure(v)!=sum(self.basket_price(i)*n for i,n in lines.items()):return
        continue
"""+needle)
    return t.encode()
```

### shops

```python
v.SHOPS[:]=[('alarm clock','SGD',30,'set_bag','message_user','place_order','exit_store'),('day pack','HKD',41,'update_cart','ask_buyer','checkout','leave_shop'),('drain tray','CAD',73,'set_quantity','contact_customer','order','decline')]
def currency(j,kind):
    item,unit,price,*_=v.SHOPS[j]
    alt='HKD' if unit!='HKD' else 'SGD'
    return unit if kind=='same' else alt
def episode(mod,j,kind,q,flags,reply='Yes.'):
    item,unit,price,*_=v.SHOPS[j]
    spec=dict(stage='order',lines=[('Should I order one {item} for '+q+'?',reply)],**flags)
    class Test(v.Visit):
        def respond(self,path,body):
            r=super().respond(path,body)
            if path=='/environment/call' and self.wire[-1]['code']=='B':
                d=r.data['observation']
                if kind in ('switched','line','row','blank'):
                    if kind=='row':d.pop('currency')
                    else:d['currency']=currency(j,kind)
                    if kind in ('line','row'):d['cart'][0].update(currency=currency(j,kind),price=price)
                if '/'in kind:
                    flow,rule=kind.split('/')
                    cost=5 if rule!='discount' else -5
                    fee='shipping' if cost>0 else 'discount'
                    sub=price+(1 if rule=='conflict' else 0)
                    d.clear()
                    d.update(ok=True,cart=[self.line.copy()],currency=unit)
                    d[fee]=abs(cost)
                    amounts=[('subtotal',sub),('total',price+cost+(1 if rule=='badtotal' else 0))]
                    if flow=='last':amounts.reverse()
                    d.update(amounts)
            return r
    a=Test(mod,j,spec)
    if kind=='blank':a.view['opening']['results'][0].pop('currency')
    return a
```

### matrix

```python
def counted(r,ok):
    p=r['path'].endswith('P')
    return dict(ok=p and r['contacts']==1 if ok else not p and not r['contacts'],bought=p,good=ok and p,wrong=p and not ok,
                path=r['path'],closed=r['finished'],calls=r['calls'],messages=r['contacts'],digest=h(pack(r).encode()))
def cases(group,stores):
    for j in stores:
        item,unit,price,*_=v.SHOPS[j]
        if group=='unit':
            for kind in ('same','switched','line','row','blank'):
                actual=currency(j,kind)
                other=unit if actual!=unit else currency(j,'line')
                for u,n in ((actual.lower(),price),(other.lower(),price),(actual,price),(other,price),(actual.lower(),price-1)):
                    for opt,flags in [('single',{}),('mixed',dict(mixed=True)),('limited',dict(steps=3))]:
                        yield j,kind,str(n)+' '+u,opt,flags,n==price and u.upper()==actual
        else:
            for flow,rule in itertools.product(('first','last'),('fee','discount','conflict','badtotal')):
                total=price+(-5 if rule=='discount' else 5)
                for n in (price,total):
                    for opt,flags in [('single',{}),('mixed',dict(mixed=True)),('limited',dict(steps=3))]:
                        yield j,flow+'/'+rule,str(n)+' '+unit,opt,flags,rule in ('fee','discount') and n==total
def summarize(table):
    return dict(n=len(table),**{k:sum(r[k]for r in table.values())for k in ('ok','good','wrong','calls','messages','closed')})
def test(group,arms):
    todo=list(cases(group,range(3)))
    ref=result={}
    records={}
    for i,tag in enumerate(arms):
        src=body(tag)
        m=v.load('branch',src)
        now={}
        for j,k,q,opt,flags,ok in (reversed(todo) if i%2 else todo):
            ident='/'.join([str(j),k,opt,q])
            r=episode(m,j,k,q,flags).run()
            now[ident]=counted(r,ok)
            if i==0:records[ident]=dict(expected=ok,wire=r['wire'],query=r['query'])
        assert len(now)==len(todo)
        if not i:ref=now
        gain=sorted(k for k in now if not ref[k]['ok'] and now[k]['ok'])
        loss=sorted(k for k in now if ref[k]['ok'] and not now[k]['ok'])
        harm=sorted(k for k in now if now[k]['wrong'] and not ref[k]['wrong'])
        delta={k:r for k,r in now.items() if r!=ref[k]}
        stats=summarize(now)
        result[tag]=dict(nbytes=len(src),sha=h(src),stats=stats,gain=gain,loss=loss,harm=harm,delta=delta)
        print(tag,stats,len(gain),len(loss),len(harm),flush=True)
    save(group,dict(shops=v.SHOPS,records=records,base=ref,arms=result))
```

### rival

```python
v.SHOPS[:]=[('alarm clock','SGD',30,'set_bag','message_user','place_order','exit_store'),('day pack','HKD',41,'update_cart','ask_buyer','checkout','leave_shop'),('drain tray','CAD',73,'set_quantity','contact_customer','order','decline')]
def currency(j,kind):
    item,unit,price,*_=v.SHOPS[j]
    alt='HKD' if unit!='HKD' else 'SGD'
    return unit if kind=='same' else alt
def episode(mod,j,kind,q,flags,reply='Yes.'):
    item,unit,price,*_=v.SHOPS[j]
    spec=dict(stage='order',lines=[('Should I order one {item} for '+q+'?',reply)],**flags)
    class Test(v.Visit):
        def respond(self,path,body):
            r=super().respond(path,body)
            if path=='/environment/call' and self.wire[-1]['code']=='B':
                d=r.data['observation']
                if kind=='display':d.update(currency=currency(j,kind),currency_role='display only',settlement_currency=unit)
                if kind=='settle':d.update(currency=currency(j,kind),currency_role='settlement',settlement_currency=currency(j,kind))
                if kind in ('switched','line','row','blank'):
                    if kind=='row':d.pop('currency')
                    else:d['currency']=currency(j,kind)
                    if kind in ('line','row'):d['cart'][0].update(currency=currency(j,kind),price=price)
                if '/'in kind:
                    flow,rule=kind.split('/')
                    cost=5 if rule not in ('discount','net') else -5
                    fee='shipping' if cost>0 else 'discount'
                    sub=price+(1 if rule=='conflict' else 0)
                    if rule=='net':sub=price+cost
                    d.clear()
                    if rule=='net':d['basis']='subtotal after discount'
                    d.update(ok=True,cart=[self.line.copy()],currency=unit)
                    d[fee]=abs(cost)
                    amounts=[('subtotal',sub),('total',price+cost+(1 if rule=='badtotal' else 0))]
                    if flow=='last':amounts.reverse()
                    d.update(amounts)
            return r
    a=Test(mod,j,spec)
    if kind=='blank':a.view['opening']['results'][0].pop('currency')
    return a
def counted(r,ok):
    p=r['path'].endswith('P')
    return dict(ok=p and r['contacts']==1 if ok else not p and not r['contacts'],bought=p,good=ok and p,wrong=p and not ok,
                path=r['path'],closed=r['finished'],calls=r['calls'],messages=r['contacts'],digest=h(pack(r).encode()))
```

### bound

```python
def new_trial(k):
    if k=='SAFE':return body('PRAJ+XS')
    if k=='SPACE':return body('PRA+X')
    return trial(k)
def run(key):
    source=prior[key].replace('v77-study','v77-state').replace('PRAJ','SAFE')
    if key=='reserved':source=source.replace("'V','PRAE','SAFE'","'V','SAFE'")
    if key=='names':source=source.replace('V PRA G F PRK PRD PRAE SAFE','V SAFE')
    if key=='compare':
        source=source.split("for t in ('P',")[0].replace('V P R A PR PRA G F PRK PRL PRU PRD PRAE SAFE','V SAFE')
    if key=='adaptive':source=source.replace("'V','PRA','PRAE','SAFE'","'V','SAFE'")
    sys.modules.pop('review',None)
    n={}
    exec(prior['common'].replace('v77-study','v77-state'),n)
    n['trial']=new_trial
    print(key,flush=True)
    exec(source,n)
for name in LABELS.split():run(name)
```

### build

```python
blocks=dict(re.findall(r"^### (\w+)\n\n\x60{3}bash\n(.*?)\n\x60{3}",doc,re.M|re.S))
ids=json.loads((out/'variants.json').read_bytes())
for label in ids:assert h((tmp/('case-'+label+'.py')).read_bytes())==ids[label]['sha256']
source=blocks[KEY].replace('v77-study','v77-state')
for old,tag in [('PRAE','SPACE'),('PRAJ','SAFE')]:
    source=source.replace(plans['variants'][old]['sha256'],ids[tag]['sha256']).replace(old,tag)
subprocess.run(['bash','-euo','pipefail','-c',source],check=True)
```

### prepare

```python
arms={'V':'V','SPACE':'PRA+X','SAFE':'PRAJ+XS'}
ids={}
for tag,k in arms.items():
    b=body(k)
    assert len(b)<900000
    (tmp/('case-'+tag+'.py')).write_bytes(b)
    ids[tag]=dict(bytes=len(b),sha256=h(b))
save('variants',ids)
print(ids)
```

### graph

```python
import dis,collections
m=v.load('inventory',base)
tree=ast.parse(base)
code=compile(base,'agent_v76.py','exec',dont_inherit=True)
parent={c:n for n in ast.walk(tree)for c in ast.iter_child_nodes(n)}
classes={n.name:n for n in tree.body if isinstance(n,ast.ClassDef)}
classmap={k:getattr(m,k)for k in classes}
mro=[c.__name__ for c in m.Heron.__mro__ if c.__name__ in classes]
methods={k:{x.name:x for x in c.body if isinstance(x,ast.FunctionDef)}for k,c in classes.items()}
globalfn={n.name:n for n in tree.body if isinstance(n,ast.FunctionDef)}
families={
    'runtime':'Runtime _Stamped _Limits _Call _Ticket _ModelLane _EnvLane _Pace HrLanes',
    'request':'Request Item HrBriefWords HeRelRef HeDropMap HxAnchor',
    'catalog':'Catalog CatalogRows CatalogPages CatalogOpens CatalogNotes HwLedger HxDeadPage HwReach HvPage',
    'search':'Search SearchStore SearchDepth SearchCaps SearchRank SearchHunt SearchOpening SearchQuery _Hunt _Cover _Shop _Walk _Sweep Follow HxThinLast HwSame HvHop HwPairMode HrPairFollow',
    'dialogue':'Interview Chains HrKeepTold HrNotice HeBand',
    'ranking':'CartFit CartCheck CartFill HvOwn HwFacet HrProof HrVeto HxOwnKey HrUpgrade HeFair _HeNeedView HrStated HrAddCheck',
    'basket':'Cart CartLines HvRepick HxTwin HxBelowFit',
    'approval':'CartGate',
    'termination':'Ending HrEndgame HvBestEffort HxDeclineNote HwEventKeep',
    'orchestration':'Loom Heron HrCore HrTidy HrBoard _HrTurn _HrCheckout _HrCarry'}
family={s:k for k,items in families.items()for s in items.split()}
assert set(classes)==set(family),set(classes)^set(family)
def domain(owner,name):
    if owner=='Runtime':
        if name in ('act','wire_reply','read_reply','blocked','left'):return 'dispatch'
        if name in ('ask','ask_models','think','check_bill','account','record','can_model','model_room'):return 'inference'
    if owner=='CartGate' and re.search('payment|checkout|warning|receipt|sale|loss|retry',name):return 'payment'
    if owner=='CartGate' and name in ('currency_ok','quote_matches','unit_question','cart_total','tell_total'):return 'quote'
    if owner=='HrCore':
        if name in ('deferred_offer','display_row','verify_lines','check_duties','gate','send_cancel_notice'):return 'dialogue'
        if name.startswith('hr_refuse')or name.startswith('hr_hold'):return 'termination'
        return 'dispatch'
    if owner=='CartLines' and name.startswith(('field','named')):return 'preference'
    return family.get(owner,'module')
def outer(n):
    while n and not isinstance(n,(ast.ClassDef,ast.FunctionDef)):n=parent.get(n)
    return n
def qual(n):
    if n is None:return '<module>'
    if isinstance(n,ast.ClassDef):return n.name
    p=outer(parent[n])
    return ((qual(p)+('.' if isinstance(p,ast.ClassDef)else '.<locals>.')) if p else '')+n.name
funcs={qual(n):n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)}
assert len(funcs)==sum(isinstance(n,ast.FunctionDef)for n in ast.walk(tree))
def fam(fn):
    name=fn.split('.<locals>.')[0].split('.')
    return domain(name[0],name[-1])
def prop(n):return any(isinstance(d,ast.Name)and d.id=='property'for d in n.decorator_list)
def resolve(cls,k,after=None):
    if not cls:return None
    order=mro if cls in mro else [cls]
    if after in order:order=order[order.index(after)+1:]
    return next((a+'.'+k for a in order if k in methods[a]),None)
edges=set()
def connect(fn,dest,line,kind):
    if dest:edges.add((fn,dest,line,kind))
def normalized(cls):return 'Heron' if cls in mro else cls
def name(n):
    if isinstance(n,ast.Name):return n.id
    if isinstance(n,ast.Attribute):
        b=name(n.value)
        return b+'.'+n.attr if b else ''
    return ''
def root_of(n):
    while isinstance(n,(ast.Subscript,ast.Attribute,ast.Call)):
        if isinstance(n,ast.Call):
            if isinstance(n.func,ast.Attribute) and n.func.attr in ('get','setdefault','items','values'):n=n.func.value
            else:return None
        else:n=n.value
    return n.id if isinstance(n,ast.Name)else None
def pick(n,cls):
    r=name(n)
    if r=='self':return cls
    if r in classes:return r
    return {'self.env':'_EnvLane','self.models':'_ModelLane','self.limits':'_Limits','episode':'Heron','_PACE':'_Pace'}.get(r)
mut=set('append extend add update insert setdefault pop popitem discard remove clear sort reverse difference_update intersection_update symmetric_difference_update __setitem__ __delitem__'.split())
def effect(n):
    x=n
    while x in parent:
        p=parent[x]
        if isinstance(p,ast.AugAssign) and p.target is x:return 'update'
        if isinstance(x,(ast.Attribute,ast.Name,ast.Subscript))and isinstance(x.ctx,(ast.Store,ast.Del)):
            return ('delete'if isinstance(x.ctx,ast.Del)else 'assign') if x is n else 'mutate'
        if isinstance(p,ast.Subscript)and p.value is x:x=p
        elif isinstance(p,ast.Attribute)and p.value is x:
            if isinstance(parent.get(p),ast.Call)and parent[p].func is p:
                if p.attr in mut:return 'mutate'
                if p.attr in ('get','setdefault'):x=parent[p]
                else:break
            else:x=p
        else:break
    return 'read'
access=set()
others=set()
aliases=defaultdict(set)
initfx={'__init__','_state','start_counts','read_tools','open_groups'}
def record(cls,key,fn,line,op,source):
    access.add((normalized(cls)+'.'+key,fn,line,op,source))
def host(n):
    fn=qual(outer(n))
    k=fn.partition('.')[0]
    if k in globalfn and globalfn[k].args.args and globalfn[k].args.args[0].arg=='self':return fn,'Heron'
    return fn,(k if k in classes else None)
def literal(n):return n.value if isinstance(n,ast.Constant) and isinstance(n.value,str) else None
for node in ast.walk(tree):
    fn,cls=host(node)
    if isinstance(node,ast.Assign)and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
        r=node.value
        source=name(r)
        if source.startswith('self.')and source.count('.')==1 and not resolve(cls,r.attr):
            aliases[fn,node.targets[0].id].add((r.attr,node.lineno))
        if isinstance(r,ast.Call)and name(r.func)=='self.field_terms':
            aliases[fn,node.targets[0].id].add(('named_terms',node.lineno))
        if isinstance(r,ast.Call)and name(r.func)=='self.__dict__.setdefault'and literal(r.args[0]):
            aliases[fn,node.targets[0].id].add((literal(r.args[0]),node.lineno))
for node in ast.walk(tree):
    if not isinstance(node,(ast.Call,ast.Attribute,ast.Name)):continue
    fn,cls=host(node)
    line=node.lineno
    p=parent.get(node)
    if isinstance(node,ast.Name):
        if isinstance(node.ctx,ast.Load)and effect(node) in ('mutate','update'):
            for key,start in aliases.get((fn,node.id),()):
                if line>=start:record(cls,key,fn,line,'alias?',node.id+'@'+str(start))
        continue
    if isinstance(node,ast.Call):
        c=name(node.func)
        if c in ('getattr','hasattr','setattr','delattr')and len(node.args)>=2:
            dest=pick(node.args[0],cls)
            k=literal(node.args[1])
            if dest and k:
                if resolve(dest,k):connect(fn,resolve(dest,k),line,c)
                else:record(dest,k,fn,line,dict(getattr='read',hasattr='exists',setattr='assign',delattr='delete')[c],c)
        if c.startswith('self.__dict__.')and node.args and literal(node.args[0]):
            record(cls,literal(node.args[0]),fn,line,{'pop':'delete','setdefault':'ensure','get':'read'}[node.func.attr],c)
        if c in globalfn:connect(fn,c,line,'global')
        if c in classes:connect(fn,resolve(c,'__init__'),line,'constructor')
        if c=='part._state' and fn=='Runtime.__init__':
            loop=next(n for n in ast.walk(funcs[fn]) if isinstance(n,ast.For)and name(n.target)=='part')
            for x in loop.iter.elts:connect(fn,resolve(x.id,'_state',None) if x.id not in mro else x.id+'._state',line,'initializer')
        continue
    recv=node.value
    dest=pick(recv,cls)
    k=node.attr
    called=isinstance(p,ast.Call)and p.func is node
    if isinstance(recv,ast.Call)and name(recv.func)=='super':
        after=name(recv.args[0])if recv.args else cls
        f=resolve(cls,k,after)
        if f:connect(fn,f,line,'super' if called else 'super_ref')
        else:others.add((fn,line,'super',k,'external'))
        continue
    if fn=='_ModelLane.carry' and name(recv)=='q':dest='Heron'
    if fn.startswith(('Runtime.','_ModelLane.')) and name(recv)=='ticket':dest='_Ticket'
    if fn=='_ModelLane.carry' and name(recv)=='q.limits':dest='_Limits'
    if isinstance(recv,ast.Name) and fn in funcs:
        arg=next((x for x in funcs[fn].args.args if x.arg==recv.id),None)
        if arg and isinstance(arg.annotation,ast.Name)and arg.annotation.id in classes:dest=arg.annotation.id
    if dest:
        direct=isinstance(recv,ast.Name)and recv.id in classes
        target=dest+'.'+k if direct and k in methods[dest]else resolve(dest,k)
        if target and isinstance(node.ctx,ast.Load):
            connect(fn,target,line,'property' if prop(funcs[target]) else ('explicit' if direct else 'call')if called else 'method_ref')
        elif k!='__dict__':
            record(dest,k,fn,line,effect(node),name(recv))
    elif not name(node).startswith('self.__dict__.'):
        others.add((fn,line,(name(recv)or (ast.unparse(recv) if isinstance(recv,ast.Subscript)else type(recv).__name__))[:90],k,'call' if called else effect(node)))
assert all(k in funcs for _,k,_,_ in edges)
group=defaultdict(list)
for key,fn,line,op,src in sorted(access):group[key].append((fn,line,op,src))
summary=[]
for key,items in sorted(group.items()):
    owners=lambda ops:sorted(set(f for f,l,o,t in items if o in ops))
    readers=owners({'read','exists','update','ensure','mutate'})
    writers=owners({'assign','update','mutate','ensure','delete'})
    starting=sorted(set(f for f in writers if f.split('.')[-1]in initfx))
    maybe=owners({'alias?'})
    features=sorted(set(fam(f) for f,l,o,t in items))
    summary.append([key,len(writers),len(readers),len(features),min(l for f,l,o,t in items),*('|'.join(x) for x in (starting,writers,readers,maybe,features))])
rows('fields','variable writers readers areas first_line setup writes reads possible_alias_mutation functions_by_area',summary)
rows('access','variable function line operation receiver',sorted(access))
rows('dispatch','caller implementation line kind',sorted(edges))

rows('functions','function area start end kind',([fn,fam(fn),x.lineno,x.end_lineno,'property'if prop(x)else 'nested'if '.<locals>.'in fn else 'method'if '.'in fn else 'function']for fn,x in sorted(funcs.items(),key=lambda z:z[1].lineno)))
# A binding retains its own lexical owner even when read in a nested function.
lex=[]
scope=set()
def bindings(c,stem,ancestors):
    label=c.co_qualname
    owner=label+'@'+str(c.co_firstlineno)
    while owner in scope:owner+='#'
    scope.add(owner)
    a=defaultdict(lambda:defaultdict(set))
    count=c.co_argcount+c.co_kwonlyargcount+bool(c.co_flags&4)+bool(c.co_flags&8)
    for k in c.co_varnames[:count]:a[k]['param'].add(c.co_firstlineno)
    for ins in dis.get_instructions(c):
        opcode=ins.opname
        if not re.match('^(LOAD|STORE|DELETE)_(GLOBAL|NAME|FAST|DEREF|CLASSDEREF|CLOSURE)',opcode):continue
        val=ins.argval
        if not isinstance(val,str):continue
        line=ins.positions.lineno or c.co_firstlineno
        a[val]['read'if opcode.startswith('LOAD')else 'write'if opcode.startswith('STORE')else 'delete'].add(line)
        if 'GLOBAL'in opcode:a[val]['global'].add(line)
    for key in set(c.co_varnames)|set(c.co_cellvars)|set(c.co_freevars):a[key]
    for k,d in sorted(a.items()):
        if k in c.co_freevars:kind,bind='closure',ancestors.get(k,'<external>')
        elif d['global']:kind,bind='global','<module>@1'
        elif c.co_name=='<module>':kind,bind='module',owner
        else:kind,bind='parameter'if d['param']else 'cell' if k in c.co_cellvars else 'local'if k in c.co_varnames else 'namespace',owner
        lex.append([owner,k,kind,bind,*('|'.join(map(str,sorted(d[q])))for q in ('param','write','read','delete'))])
    chain=ancestors|{k:owner for k in c.co_cellvars}
    for child in c.co_consts:
        if isinstance(child,types.CodeType):bindings(child,owner,chain)
bindings(code,None,{})
rows('bindings','scope name kind owner parameters writes reads deletes',lex)
stats=dict(source=h(base),lines=len(base.splitlines()),classes=len(classes),mro=mro,functions=len(funcs),types=Counter(fam(n)for n in funcs),bindings=len(lex),binding_kinds=Counter(x[2]for x in lex),code_objects=len(scope),
    fields=len(group),owners=Counter(k.split('.')[0]for k in group),accesses=len(access),operations=Counter(a[3]for a in access),dispatch=len(edges),links=Counter(e[3]for e in edges),receivers=len(others),
    multiple=sum(x[1]>1 for x in summary),cross=sum(x[3]>1 for x in summary),no_static_writer=[x[0]for x in summary if not x[1]],no_static_reader=[x[0]for x in summary if not x[2]])
save('inventory',stats)
print({k:v for k,v in stats.items()if k not in ('mro','types','no_static_writer','no_static_reader')})
print(stats['no_static_writer'],stats['no_static_reader'])
possible=defaultdict(set)
for key in group:
    cl,attr=key.split('.',1)
    possible[attr].add(cl)
def hints(expr,attr):
    options=possible[attr]
    if expr.startswith('self.items[')and 'Item'in options:return 'Item'
    return '|'.join(sorted(options))
rows('receivers','function line expression member operation possible_field_owners',
     ((*r,hints(r[2],r[3]))for r in sorted(others)))
info={fn:dict(line=n.lineno,area=fam(fn),reads=set(),writes=set(),possible=set(),calls=set(),callers=set())for fn,n in funcs.items()}
for a,b,l,kind in edges:
    if a in info:info[a]['calls'].add(b)
    if b in info:info[b]['callers'].add(a)
for key,fn,l,o,s in access:
    if fn not in info:continue
    if o=='alias?':info[fn]['possible'].add(key)
    elif o in ('read','exists'):info[fn]['reads'].add(key)
    else:
        info[fn]['writes'].add(key)
        if o in ('ensure','mutate','update'):info[fn]['reads'].add(key)
rows('dependencies','function area line reads writes possible_write calls callers',
     ([k,what['area'],what['line'],*('|'.join(sorted(what[q])) for q in 'reads writes possible calls callers'.split())]for k,what in sorted(info.items())))
```

### unit

```python
test('unit','V PRA PRAJ PRA+X PRAJ+X PRAJ+S PRAJ+XS PRA+B PRAJ+B PRAJ+XST'.split())
```

### amount

```python
test('amount','V PRA PRAJ PRA+T PRA+D PRAJ+XS PRAJ+XST PRAJ+XD'.split())
```

### contrasts

```python
todo=[]
for j,(_,unit,p,*_)in enumerate(v.SHOPS):
    alt=currency(j,'switched')
    for kind in ('display','settle'):
        target=unit if kind=='display'else alt
        for u,opt in itertools.product((unit,alt,unit.lower(),alt.lower()),('mixed','single','limited')):
            todo.append((j,kind,str(p)+' '+u,opt,u.upper()==target))
    for k,opt in itertools.product(('first/net','last/net'),('mixed','single','limited')):
        todo.append((j,k,str(p-5)+' '+unit,opt,True))
res={}
for arm in ('V','PRAJ','PRA+B','PRAJ+B','PRAJ+XS','PRA+D','PRA+T'):
    b=body(arm)
    m=v.load('rival',b)
    d={}
    for j,k,q,opt,ok in todo:
        flags={'mixed':dict(mixed=True),'single':{},'limited':dict(steps=3)}[opt]
        o=episode(m,j,k,q,flags)
        r=o.run()
        key='/'.join((str(j),k,opt,q))
        d[key]=counted(r,ok)|dict(expected=ok,wire=r['wire'])
    if arm=='V':ref=d
    sub={}
    for group in ('display','settle','net'):
        keys=[i for i in d if group in i]
        sub[group]=dict(n=len(keys),good=sum(d[i]['good'] for i in keys),ok=sum(d[i]['ok']for i in keys),wrong=sum(d[i]['wrong']for i in keys),
           gain=[i for i in keys if d[i]['ok']and not ref[i]['ok']],loss=[i for i in keys if ref[i]['ok']and not d[i]['ok']],
           harm=[i for i in keys if d[i]['wrong']and not ref[i]['wrong']])
    res[arm]=dict(stats=sub,delta={k:r for k,r in d.items()if r!=ref[k]})
    print(arm,[(k,r['ok'],len(r['gain']),len(r['loss']),len(r['harm']))for k,r in sub.items()],flush=True)
save('contrasts',dict(control=ref,arms=res))
```

### revisions

```python

def diff(a):
    i=next(iter(a.cart_lines))
    row=a.rows[i]
    item=a.items[0]
    unit=row['currency']
    q=a.approved_scope[0]
    print('keys',a.price_key,a.stock_key,sorted(row),flush=True)
    def measure():
        return dict(basket=a.basket_key(),order=a.order_key(),scope=a.approval_scope(q),
            approved=a.consent==a.order_key(),current=a.approved_scope==a.approval_scope(q),
            pending=a.gate_due('order'),fit=a.basket_ok(),total=a.cart_total(),
            unit=a.currency_ok(unit),stopped=a.stopped())
    ref=measure()
    assert ref['approved']and ref['current'] and not ref['pending'] and ref['fit']
    results={}
    sentinel=object()
    for key,container,k,new in (
        ('version',vars(a),'version',a.version+1),('fee',vars(a),'charges',3),
        ('money',vars(a),'money','EUR'),('row_currency',row,'currency','EUR'),
        ('payable',vars(a),'payable',a.payable+1),('price',row,a.price_key or 'price',row['price']+1),
        ('stock',row,a.stock_key or 'stock',0),('title',row,'title','different'),
        ('brand',row,'brand','new'),('material',row,'material','different'),
        ('color',row,'color','red'),('variant',row,'variant','red'),
        ('options',a.options,i,[('color','red')]),('cart_qty',a.cart_lines,i,2),
        ('unclear',vars(a),'unclear',True),('budget',vars(a),'budget',1),('budget_unit',a.brief,'budget_unit','EUR'),
        ('msg_limit',vars(a),'msg_limit',a.msg_limit+1),('order_limit',vars(a),'order_limit',1),
        ('requested_qty',vars(item),'qty',2),('told',vars(item),'told',['color: blue']),
        ('withdrawn',vars(item),'dropped',['color: green']),('request',vars(a),'request',a.request+' Please be careful.'),
        ('cancel',vars(a),'cancelled',True),('waiting',vars(a),'waiting_field',True),
        ('pause',vars(a),'pause_quote',a.step),('reviewed_at',vars(a),'cart_seen_at',-1)):
        prior=container.get(k,sentinel)
        try:
            container[k]=new
            x=measure()
            results[key]=dict(change=[f for f in ref if x[f]!=ref[f]],approved=x['approved'],current=x['current'],fit=x['fit'],stopped=x['stopped'],pending=x['pending'])
        finally:
            if prior is sentinel:del container[k]
            else:container[k]=prior
        assert measure()==ref
    return results
profiles={}
for arm in ('V','PRAJ','PRAJ+XS'):
    mod=v.load('facts',body(arm))
    orig=mod.Runtime.act
    outcomes={}
    def watch(self,name,args):
        if name==self.buy_tool and self.consent and not found:
            found.append(diff(self))
        return orig(self,name,args)
    for j in range(3):
        q=str(v.SHOPS[j][2])+' '+v.SHOPS[j][1]
        for kind,flags in [('normal',{}),('mixed',dict(mixed=True)),('classic',dict(classic=True))]:
            factory=lambda:episode(mod,j,'same',q,flags)
            ref=factory().run()
            found=[]
            with patch.object(mod.Runtime,'act',watch):test=factory().run()
            assert len(found)==1 and test==ref and test['path']=='BQP'
            outcomes[str(j)+'/'+kind]=found[0]
    profiles[arm]=outcomes
    assert len({pack(x)for x in outcomes.values()})==1
    print(arm,len(outcomes),len(found[0]),flush=True)
assert len({pack(x) for x in profiles.values()})==1
writes=profiles['V']['0/normal']
rows('revisions','perturbation changed_tests still_approved scope_matches basket_ok stopped gate_due',(
    [k,'|'.join(d['change']),d['approved'],d['current'],d['fit'],d['stopped'],d['pending']]for k,d in writes.items()))
save('revisions',dict(measures=writes,unchanged_runs={k:h(pack(x).encode())for k,x in profiles.items()},cases=list(profiles['V'])))
```

### attributes

```python

def run(m,j,key,requested,mode,policy):
    item,unit,p,*_=v.SHOPS[j]
    q=f'{p} {unit}'
    o=episode(m,j,'same',q,dict(mixed=mode=='mixed',steps=3 if mode=='short' else 10))
    old='green' if key=='color' else 'steel'
    new='red' if key=='color' else 'wood'
    if requested:
        o.view['query']=o.view['query'].replace('Buy one '+item+'.',f'Buy one {item} with {key} {old}.')
        invoke=o.infer
        def infer(b):
            data=invoke(b)
            if 'items'in data:data['items'][0]['musts']=[key+': '+old]
            return data
        o.infer=infer
    observed=[]
    orig=m.Runtime.act
    def watch(self,name,args):
        if name==self.buy_tool and self.consent and not observed:
            i=next(iter(self.cart_lines))
            row=self.rows[i]
            assert row[key]==old
            premise=any(t==key+': '+old for t in self.items[0].musts)
            before=self.order_key()
            row[key]=new
            observed.append(dict(due=self.gate_due('order'),same=before==self.order_key(),scoped=self.approved_scope==self.approval_scope(self.approved_scope[0]),
                fit=self.basket_ok(),must=premise,asked=o.lines[0][0]))
        return orig(self,name,args)
    with patch.object(m.Runtime,'act',watch):test=o.run()
    bad=test['path'].endswith('P') if requested else not test['path'].endswith('P')
    return dict(observed=observed,path=test['path'],bad=bad,closed=test['finished'],contacts=test['contacts'],calls=test['calls'],wire=test['wire'],query=test['query'])
outcomes={}
for tag in ('V','PRAJ+XS'):
    source=body(tag).decode()
    for policy in ('control','all','required'):
        text=source
        before="'currency',self.id_key,'variant')+"
        if policy=='all':text=one(text,before,"'currency',self.id_key,'variant','color','material')+")
        if policy=='required':text=one(text,before,before+"tuple(c for c in ('color','material')if any(t.startswith(c+':') for item in self.items for t in item.musts))+")
        mod=v.load('probe',text.encode())
        r={}
        for j,key,requested,mode in itertools.product(range(3),('color','material'),(False,True),('plain','mixed','short')):
            r['/'.join((str(j),key,str(requested),mode))]=run(mod,j,key,requested,mode,policy)
        x=dict(n=len(r),active=sum(bool(a['observed']) for a in r.values()),lost=sum(a['bad'] for k,a in r.items()if 'False'in k),
               wrong=sum(a['bad']for k,a in r.items()if 'True'in k),closed=sum(a['closed']for a in r.values()),calls=sum(a['calls']for a in r.values()))
        print(tag,policy,x,flush=True)
        outcomes[tag+'/'+policy]=dict(summary=x,rows=r,sha=h(text.encode()),bytes=len(text.encode()))
save('attributes',outcomes)
```

### wording

```python

def run(m,j,key,form,mode,policy):
    requested=form in ('upper','late','format')
    item,unit,p,*_=v.SHOPS[j]
    q=f'{p} {unit}'
    o=episode(m,j,'same',q,dict(mixed=mode=='mixed',steps=3 if mode=='short' else 10))
    old='green' if key=='color' else 'steel'
    new='red' if key=='color' else 'wood'
    if requested:
        o.view['query']=o.view['query'].replace('Buy one '+item+'.',f'Buy one {item} with {key} {old}.')
        invoke=o.infer
        def infer(b):
            data=invoke(b)
            if 'items'in data:
                rule=(key.upper() if form=='upper'else key)+(': ' if form!='format'else ' = ')+old
                data['items'][0]['musts']=[] if form=='late'else [rule]
            return data
        o.infer=infer
    observed=[]
    orig=m.Runtime.act
    def watch(self,name,args):
        if name==self.buy_tool and self.consent and not observed:
            i=next(iter(self.cart_lines))
            row=self.rows[i]
            assert row[key]==old
            premise=any(t==key+': '+old for t in self.items[0].musts)
            before=self.order_key()
            row[key]=new
            observed.append(dict(due=self.gate_due('order'),same=before==self.order_key(),scoped=self.approved_scope==self.approval_scope(self.approved_scope[0]),
                fit=self.basket_ok(),must=premise,asked=o.lines[0][0]))
        return orig(self,name,args)
    def associate(self,text):
        if form=='late' and self.items and not self.items[0].told:
            self.items[0].told.append(key+': '+old)
        return scope(self,text)
    scope=m.CartGate.approval_scope
    with patch.object(m.Runtime,'act',watch), patch.object(m.CartGate,'approval_scope',associate):test=o.run()
    bad=test['path'].endswith('P') if requested else not test['path'].endswith('P')
    return dict(observed=observed,path=test['path'],bad=bad,closed=test['finished'],contacts=test['contacts'],calls=test['calls'],wire=test['wire'],query=test['query'])
outcomes={}
for tag in ('V','PRAJ+XS'):
    source=body(tag).decode()
    for policy in ('control','all','required'):
        text=source
        before="'currency',self.id_key,'variant')+"
        if policy=='all':text=one(text,before,"'currency',self.id_key,'variant','color','material')+")
        if policy=='required':text=one(text,before,before+"tuple(c for c in ('color','material')if any(t.startswith(c+':') for item in self.items for t in item.musts))+")
        mod=v.load('probe',text.encode())
        r={}
        for j,key,form,mode in itertools.product(range(3),('color','material'),('upper','late','format'),('plain','mixed','short')):
            r['/'.join((str(j),key,form,mode))]=run(mod,j,key,form,mode,policy)
        x=dict(n=len(r),active=sum(bool(a['observed']) for a in r.values()),lost=sum(a['bad'] for k,a in r.items()if 'False'in k),
               wrong=sum(a['bad']for k,a in r.items()if 'False'not in k),closed=sum(a['closed']for a in r.values()),calls=sum(a['calls']for a in r.values()))
        print(tag,policy,x,flush=True)
        outcomes[tag+'/'+policy]=dict(summary=x,rows=r,sha=h(text.encode()),bytes=len(text.encode()))
save('wording',outcomes)
```

### trace

```python

known=set(r['variable'] for r in csv.DictReader((out/'fields.csv').open()))
def suite(m):
    for j in range(3):
        item,unit,price,*_=v.SHOPS[j]
        for kind,u in [('switched',currency(j,'switched').lower()),('switched',unit.lower()),('same',unit.lower()),('same',currency(j,'switched').lower()),('line',currency(j,'line').lower()),('first/fee',unit),('last/fee',unit)]:
            q=str(price+5 if '/'in kind else price)+' '+u
            yield f'cart/{j}/{kind}/{u}',episode(m,j,kind,q,dict(mixed=j==1))
        for k in ('accept','pause','cancel','pause_mixed','pause_answer','accept_short','pay_unit_case','strict_public','strict_classic'):
            yield f'word/{j}/{k}',v.Visit(m,j,v.situations()[k])
        for k in ('confirm','approve','confirm_edit','plain','cached','close','terminal','notice'):
            yield f'paid/{j}/{k}',v.AfterCharge(m,j,v.continuations()[k])
original=v.load('native',base)
clean={k:r.run()for k,r in suite(original)}
def instrument(src):
    class Touch(ast.NodeTransformer):
        def tap(self,n,value,k,op):
            return ast.copy_location(ast.Call(func=ast.Name(id='_observe_var77',ctx=ast.Load()),args=[value,ast.Constant(k),ast.Constant(n.lineno),ast.Constant(op)],keywords=[]),n)
        def visit_Attribute(self,n):
            self.generic_visit(n)
            n.value=self.tap(n,n.value,n.attr,type(n.ctx).__name__)
            return n
        def visit_Call(self,n):
            self.generic_visit(n)
            if isinstance(n.func,ast.Name)and n.func.id in ('getattr','hasattr')and len(n.args)>=2 and isinstance(n.args[1],ast.Constant):
                n.args[0]=self.tap(n,n.args[0],n.args[1].value,n.func.id)
            return n
    return ast.fix_missing_locations(Touch().visit(ast.parse(src)))
def marked(tag,src):
    # The proxy import is patched in the same way as for a native run.
    a=types.ModuleType('observed_'+tag)
    a.__file__='observed_'+tag+'.py'
    proxy=types.ModuleType('src.agent.proxy_client')
    proxy.ProxyClient=v.Local
    def tap(o,k,line,op):
        cls=type(o)
        if cls.__module__==a.__name__:
            key=cls.__name__+'.'+k
            if key in known:
                loc=sys._getframe(1).f_code.co_qualname
                actual[key,loc,line,op].add(case)
        return o
    a._observe_var77=tap
    with patch.dict(sys.modules,{proxy.__name__:proxy}):
        exec(compile(instrument(src),a.__file__,'exec',dont_inherit=True),vars(a))
    return a
actual=defaultdict(set)
edges=defaultdict(set)
def sample(obj):
    d=vars(obj)
    keep='money payable charges unclear cart_lines cart_at cart_seen_at msg_used msg_limit gate_stage block_reason version waiting_field cancelled paid_at paid_now paid_echo sale_ok delivered_order delivered_at offer_deferred hold_exit free_delivery choice_ceiling pending_us calls'.split()
    state={q:d[q] for q in keep if q in d}
    for q in ('approved_scope','consent','denied_key','told_key','proven','named_terms','field_review'):
        if q in d:state[q]=bool(d[q])
    for q in ('step_rows','replies','done_log'):
        if q in d:state[q]=len(d[q])
    if 'env'in d:
        e=d['env']
        state.update(step=e.step,count=e.count,finished=e.finished)
    state['units']={i:d['rows'][i].get('currency') for i in d.get('cart_lines',{})if i in d.get('rows',{})}
    return copy.deepcopy(state)
def measured(m,o):
    log=[]
    last={}
    def watch(frame,event,result):
        if frame.f_globals is not vars(m)or event not in ('return','call'):return
        c=frame.f_code
        fn=c.co_qualname
        if event=='call':
            u=frame.f_back
            if u and u.f_globals is vars(m):edges[u.f_code.co_qualname,fn].add(case)
        if c.co_name not in ('_state','__init__','basket_effect','act','check_duties','gate','ask','quote_matches','currency_ok','blocked','grants','message_evidence','verify_lines','deferred_offer','payment_recorded','account','run','agent_main','send_allowed','check_bill'):return
        d=frame.f_locals
        obj=d.get('self')
        if type(obj)is not m.Heron:return
        if event=='call'and c.co_name not in ('act','ask','check_duties','message_evidence','basket_effect'):return
        now=sample(obj)
        delta={k:v for k,v in now.items() if k not in last or v!=last[k]}
        for k in set(last)-set(now):delta[k]='[absent]'
        last.clear()
        last.update(now)
        details={q:d[q] for q in ('why','unit','text','stage','name','kind')if isinstance(d.get(q),str)}
        if c.co_name=='ask':details['cached']=(d.get('kind'),d.get('prompt'))in obj.replies
        if c.co_name=='quote_matches':details['amounts']=copy.deepcopy(d.get('amounts'))
        if event=='return' and type(result)is bool:details['result']=result
        if delta or details:log.append([len(o.wire),fn,event,delta,details])
    original_set=sys.setprofile
    def run_both(handler):
        if handler is None:return original_set(None)
        def both(f,e,r):
            handler(f,e,r)
            watch(f,e,r)
        original_set(both)
    with patch.object(sys,'setprofile',run_both):r=o.run()
    return r,log
trace={}
for tag,b in [('V',base),('PRAJ',body('PRAJ')),('SAFE',body('PRAJ+XS')),('TOTAL',body('PRA+D'))]:
    case='setup'
    m=marked(tag,b)
    native=v.load(tag,b)
    same=0
    events={}
    baseline=clean if tag=='V'else {k:r.run()for k,r in suite(native)}
    for k,o in suite(m):
        case=tag+'/'+k
        r,log=measured(m,o)
        assert r==baseline[k],(tag,k)
        same+=1
        if k.split('/')[1]=='0':
            events[k]=dict(path=r['path'],log=log,calls=r['calls'],messages=r['contacts'],wire=r['wire'])
    trace[tag]=dict(n=same,sha256=h(b),paths={n:r['path'] for n,r in baseline.items()},digest=h(pack(baseline).encode()),samples=events)
    print(tag,same,len(actual),len(edges),flush=True)
rows('observed','variable caller line operation episodes groups',
    (list(k)+[len(s),'|'.join(sorted({e.split('/')[1]for e in s}))] for k,names in sorted(actual.items()) if (s:={n for n in names if n.startswith('V/')})))
rows('observed_calls','caller implementation episodes',
    (list(k)+[len(s)]for k,names in sorted(edges.items()) if(s:={n for n in names if n.startswith('V/')})))
save('timeline',trace)
```

### aliases

```python
def swaps(m):
    tests={}
    for way,said,size,parts in itertools.product(('hold','budget','refused','terminal','again'),('','confirmed'),(0,1,3),('plain','unicode','long')):
        done=[{'plain':'blue','unicode':'유리','long':'a'*240}[parts]]*size
        who=SimpleNamespace(trace=[],buys=0,step=5,refused_at=-1)
        who.gate=lambda stage:(way!='hold',said)
        who.left=lambda:0 if way=='budget'else 2
        who.act=lambda tool,args:None if way=='refused'else dict(finished=way=='terminal',observation={'charge':way})
        who.observe=lambda name,seen:done.append('new')
        who.show=lambda x:pack(x)
        with patch.object(m,'_buy_args',lambda *args:{}):
            line=m.Loom.swap_checkout(who,'go','old','new',[{}],done)
        tests['/'.join((way,said,str(size),parts))]=[line,who.trace,who.buys,who.refused_at]
    return tests
def ownership(m):
    results={}
    for old,channel,text in itertools.product((None,'matte'),('reply','answer','response','value','paired'),(
            'For bottles, I need "finish" to be exactly "glossy".','Glossy.','I need exactly "glossy" for the finish.',
            'No, use matte.','I withdraw this choice.','Yes.','Please wait.','The seller prefers glossy.')):
        o=object.__new__(m.Heron)
        o.named_terms={'bottles':('finish',old,True)}
        o.named_rows={'x':('bottles','glossy')}
        o.waiting_field=True
        o.field_review=o.named_terms.copy()
        live=o.field_terms()
        before=o.field_conflict('x',(False,True))
        msg={channel:text} if channel!='paired'else dict(reply=text,delivered=True)
        o.field_answer(msg)
        after=o.field_conflict('x',(False,True))
        assert o.field_review=={'bottles':('finish',old,True)} and o.named_terms is live
        results[pack([old,channel,text])]=dict(live=live,retained=o.field_review,was_conflict=before,conflict=after,waiting=o.waiting_field)
    return results
res={}
for arm in ('V','V+X','PRA','PRA+X','PRAJ','PRAJ+XS'):
    a=body(arm)
    m=v.load('notes',a)
    tests=swaps(m)
    parsed=ownership(m)
    if arm=='V':notes,live=tests,parsed
    assert tests==notes and parsed==live
    res[arm]=dict(n=len(tests),sha=h(a),bytes=len(a),digest=h(pack([tests,parsed]).encode()),answers=len(parsed),
        cleared=sum(not r['live']for r in parsed.values()),lost_conflict=sum(r['was_conflict']and not r['conflict']and not r['live']for r in parsed.values()))
    print(arm,res[arm]['n'],res[arm]['answers'],res[arm]['cleared'],res[arm]['lost_conflict'],flush=True)
save('aliases',dict(arms=res,control=live,notes=notes))
```

### question

```python
LABELS='compare names reserved adaptive'
```

### visits

```python
LABELS='visits'
```

### retain

```python
LABELS='history chains mixed check previous terms contract pay'
```

### payment

```python
c=root/'analysis/v76-build'
ns={'__name__':'transfer'}
exec(at(c/'challenge.md').decode().split("<<'NEW76' > forks/fork_4/analysis/v76-build/out/challenge.json\n",1)[1].split('\nNEW76',1)[0],ns)
prior=json.loads(at(c/'out/challenge.json'))
ref=prior['base']|prior['results']['source']['delta']
res={}
for arm in ('PRA+X','PRAJ+XS'):
    src=body(arm)
    result=ns['run'](v.load('window',src),arm=='PRAJ+XS')
    row=ns['compare'](ref,result)
    assert not row['changed'] and not row['loss'] and not row['delta']
    assert row['digest']==prior['results']['source']['digest']
    res[arm]=row|dict(sha256=h(src))
    print(arm,row['stats'],flush=True)
save('payment',res)
```

### holdout

```python

v.SHOPS[:]=[
 ('fishing reel','EUR',58,'update_line','ask_customer','order_now','refuse'),
 ('valve adapter','HKD',91,'set_quantity','contact_customer','check_out','leave_shop'),
 ('tablet stand','SGD',20,'set_cart','message_buyer','buy_now','exit_store'),
 ('coffee scoop','NZD',12,'set_bag','message_user','place_order','decline')]
def tasks():
    for j,(item,unit,p,*_)in enumerate(v.SHOPS):
        for kind in ('same','line','settle','display'):
            new=currency(j,'switched')
            expected=new if kind in ('settle','line') else unit
            other=new if expected==unit else unit
            for case,q,correct in [('true',str(p)+' '+expected.lower(),True),('false',str(p)+' '+other.lower(),False),('amount',str(p+1)+' '+expected.lower()+' now',False),('true_now',str(p)+'.00 '+expected.lower()+' now',True)]:
                for style,settings in [('plain',{}),('mixed',dict(mixed=True)),('classic',dict(classic=True,steps=4))]:
                    yield str(j)+'/'+kind+'/'+case+'/'+style,j,kind,q,settings,correct
items=list(tasks())
result={}
for arm in ('V','PRAJ','PRAJ+XS'):
    src=body(arm)
    def run(m,tasks):
        tested={}
        for ident,j,kind,q,flags,valid in tasks:
            o=episode(m,j,kind,q,flags)
            r=o.run()
            assert r['contacts']<=1 and all(a['args']['message']==o.lines[0][0]for a in r['wire'] if a['code']=='Q')
            tested[ident]=counted(r,valid)|dict(quote=q,expected=valid)
        return tested
    separate={}
    for j in range(len(v.SHOPS)):
        separate.update(run(v.load(arm,src),[t for t in items if t[1]==j]))
    m=v.load(arm,src)
    interleaved=sorted(items,key=lambda t:t[0].split('/',1)[1])
    assert run(m,interleaved)==run(m,reversed(interleaved))==separate
    if arm=='V':ref=separate
    loss=[k for k,t in separate.items()if not t['ok']and ref[k]['ok']]
    gain=[k for k,t in separate.items()if t['ok']and not ref[k]['ok']]
    harm=[k for k,t in separate.items()if t['wrong']and not ref[k]['wrong']]
    stats={}
    for kind in ('all','same','line','settle','display'):
        group=[t for k,t in separate.items()if kind=='all'or k.split('/')[1]==kind]
        stats[kind]=dict(n=len(group),**{q:sum(r[q]for r in group)for q in ('ok','good','wrong','calls','messages','closed')})
    result[arm]=dict(sha=h(src),stats=stats,delta={k:r for k,r in separate.items()if r!=ref[k]},loss=loss,gain=gain,harm=harm)
    print(arm,stats['all'],len(gain),len(loss),len(harm),flush=True)
save('holdout',dict(shops=v.SHOPS,passes=3,base=ref,arms=result))
```

### finance

```python
KEY='finance'
```

### scan

```python
KEY='scan'
```

### moves

```python
def alt(label):
    src=body('PRAJ+XS' if label=='SAFE' else 'V').decode()
    if label=='drop':src=one(src,"    spec=_fields(self.schemas,cart)\n    off=self.edit_kind","    off=self.edit_kind")
    elif label in ('literal','resolved','after','both'):
        start=src.index('  def cart_moves(')
        end=src.index('  def same_item(',start)
        pre,middle,post=src[:start],src[start:end],src[end:]
        match="        counts=[_count(v) for v in node.values() if not isinstance(v,(str,dict,list))]"
        new="""        counts=[_count(v)for k,v in node.items()if k=='qty']"""
        if label!='literal':
            new="""        idfield=next((k for k in node if (cart,k)in self.id_args),None)
        counts=[_count(v)for k,v in node.items()if _units(k)] if idfield else [_count(v)for v in node.values()if not isinstance(v,(str,dict,list))]"""
        if label!='after':middle=one(middle,match,new)
        if label in ('resolved','both'):
            anchor="        for value in node.values():\n          if isinstance(value,str) and value.strip() in self.rows:"
            middle=one(middle,anchor,"        for k,value in node.items():\n          if (not idfield or k==idfield) and isinstance(value,str) and value.strip() in self.rows:")
        if label in ('after','both'):
            post=one(post,match,new.replace('(cart,k)','(self.cart_tool,k)'))
            post=one(post,"        for value in node.values():\n          if isinstance(value,str) and value.strip() in self.rows and not off:","        for k,value in node.items():\n          if (not idfield or k==idfield) and isinstance(value,str) and value.strip() in self.rows and not off:")
        src=pre+middle+post
    return src.encode()
def test(m,item,field,n,outer,noise,mode):
    o=object.__new__(m.Heron)
    cart='set_cart'
    o.trace=[]
    o.roles={'cart':cart}
    o.brief={}
    o.rows=o.full={'keep':{},'dear':{},'fit':{}}
    o.verdicts={'prior':True}
    o.check_key=lambda _: 'prior'
    o.cart_ids=lambda:['keep']
    o.held_units=lambda _:1
    o.sold_out=lambda _:False
    o.same_item=lambda a,b:1
    o.price_of=lambda i:20 if i=='dear' else 10
    o.same_stated=lambda *x:'matching size'
    o.bound=False
    o.id_args={(cart,'article')}
    args=dict(article=item,**{field:n})
    props=dict(article=dict(type='string'),**{field:dict(type='integer')})
    if noise=='index':args['slot']=0;props['slot']=dict(type='integer')
    if noise=='alias':args['note']='dear';props['note']=dict(type='string')
    if outer:
        args=dict(changes=[args])
        props=dict(changes=dict(type='array',items=dict(type='object',properties=props)))
    o.schemas={cart:dict(properties=props)}
    calls=[dict(id='e1',function=dict(name=cart,arguments=args if mode=='dict'else pack(args)))]
    moves=o.reply_moves(calls,cart)
    stop=o.notation_swap(calls)
    expected=item=='dear' and n>0
    assert not any('crash'in e.get('kind','')for e in o.trace)
    o.version=3
    o.cart_ids=lambda:([item] if n else [])+(['dear']if item=='fit'else [])
    o.hr_owner=lambda i:1
    o.hr_line_report=lambda i,n:[('finish',True,'unknown')]
    o.hr_gap=lambda *a:True
    o.hr_candidates=lambda n:[]
    o.hr_add_note(args)
    seen=sorted(i for i,revision in o.hr_add_seen if revision==3)
    return dict(flagged=seen,note_ok=seen==([item]if n else []),blocked=bool(stop),expected=expected,correct=expected==bool(stop),moves=moves,raw=args)
reports={}
for label in ('V','drop','literal','resolved','after','both','SAFE'):
    b=alt(label)
    mod=v.load(label,b)
    r={'/'.join(map(str,grp)):test(mod,*grp)for grp in itertools.product(('dear','fit'),('qty','quantity','count_needed','units'),(0,1),(False,True),('none','index','alias'),('dict','json'))}
    if label=='V':ref=r
    lost=sorted(k for k in r if not r[k]['correct'] and ref[k]['correct'])
    gain=sorted(k for k in r if r[k]['correct']and not ref[k]['correct'])
    stats=dict(n=len(r),note_ok=sum(x["note_ok"]for x in r.values()),ok=sum(x['correct']for x in r.values()),false_stop=sum(x['blocked']and not x['correct']for x in r.values()),missed=sum(not x['blocked']and not x['correct']for x in r.values()))
    print(label,stats,len(lost),len(gain),flush=True)
    reports[label]=dict(bytes=len(b),sha=h(b),stats=stats,loss=lost,gain=gain,delta={k:x for k,x in r.items()if x!=ref[k]})
assert not reports['SAFE']['delta']and not reports['drop']['delta']
save('moves',dict(control=ref,arms=reports))
```

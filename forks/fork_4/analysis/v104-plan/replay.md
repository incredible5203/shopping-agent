# Post-freeze experiments on fork_4 v103

Use the recorded checkout in a disposable local workspace. The runner below uses Python with assertions and the repository fixtures. The original run used concurrent workers for disjoint groups. The single process sequence preserves the same comparisons. Inputs include only archived local code, controlled customer and model statements and simulated tool replies. No external service or key is needed.

```bash
python3 -IB - <<'REPLAY'
from pathlib import Path
import subprocess,sys,re
file=Path('forks/fork_4/analysis/v104-plan/replay.md').read_text()
parts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",file,re.S|re.M))
def go(name,*args):
    subprocess.run([sys.executable,'-IB','-',*args],input=(parts['common']+'\n'+parts[name]).encode(),check=True)
for k in 'forward request entry boundaries edit generation strict replacement independent contracts money revision answers static strict_scan replacement_scan definitions'.split():
    go(k)
for job in 'independent journeys challenge novel fresh authority direct cancellation test-orders test-boundary flips scope swaps dialects hint-visits other-visits challenge-stops catalog-stops'.split():
    for k in ('paired','strict_pairs','replacement_pairs'):go(k,job)
go('exact')
go('carry')
go('verify')
REPLAY
```

The full panel cells use V as the historical v102 control required by the original runner and U as frozen v103. Each U row must match the v103 ledger by opportunity key, outcome, action path and call count. Baseline V inside the smaller single-file probes means the freshly loaded v103. Letters in one experiment have local meaning. Source trials run only in memory or temporary directories. The scenario readers write per-case records before any aggregation. Comparison receipts, profiles and proposed decisions are kept separate. The common cell validates the archive, the build record and its evidence hashes. The mapping cells keep every function, including unchanged definitions, plus changed syntax sites and lexical bindings by arm. A null instruction location means the compiler provided no line. Current local peer counts can change with checkout history.

### common

```python
from pathlib import Path
import sys,os,ast,json,hashlib,io,csv,lzma,re,itertools,functools,collections,subprocess
from collections import Counter,defaultdict
F=Path('forks/fork_4');L=F/'analysis'
study=L/'v103-reassessment'
repo='9988e4f09a9a236132ded74baea2993e556e3a6b'
d=L/'v103-build'
work=Path('/tmp/oro-f4-v1/v103-build')
work.mkdir(parents=True,exist_ok=True)
def blob(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
def digest(b):return hashlib.sha256(b).hexdigest()
original=blob(repo,F/'agent_v102.py')
assert digest(original)=='a7634636c3c69f6b7f15c1027e626145aed00c32e47d005e70612be950079c1f'and (F/'agent_v102.py').read_bytes()==original
def rows(b):return list(csv.DictReader(io.StringIO(b.decode())))
def text(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def save(path,data):path.write_text(json.dumps(data,ensure_ascii=False,sort_keys=True,indent=1)+'\n')
def cells(b):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",b.decode(),re.S|re.M))
file=blob(repo,study/'replay.md')
lab=cells(file)
previous=json.loads(blob(repo,study/'out/verified.json'))
assert digest(file)==previous['recipe']
def witness(k):
    x=k if k in previous['files']else k+'.xz';data=(study/'out'/x).read_bytes()
    assert digest(data)==previous['files'][x]
    return lzma.decompress(data)if x.endswith('.xz')else data

def experiment(run):
    a={'__name__':'__main__'}
    exec(lab['common'].replace('/tmp/oro-f4-v1/v103-reassessment',str(work/run)),a)
    def data(t):
        return original if t=='V'else (work/(t+'.py')).read_bytes()
    a['raw']=data
    return a
def cases(phase,tag,job):
    loc=experiment(phase+'/'+tag+'/'+job)
    loc['raw']=lambda _:original if tag=='V'else (work/(tag+'.py')).read_bytes()
    code=lab[job]
    if job in ('history','partition','requirements','authorization','actions','receipts','catalog','retry','intervene','ingress','preflight','funds','ranking'):
        code=re.sub(r"^for t in \('V',[^\n]*\):","for t in ('V',):",code,flags=re.M)
        if job=='partition':code=re.sub(r"^for tag,merge in .*","for tag,merge in [('V',original)]:",code,flags=re.M)
        if job=='history':code=code.replace("('V','blanket','typed')","('V',)")
    exec(lab['fixture']+'\n'+code,loc)
tag='PGRDSBCAJMKHFN'
pin='9879171805dbeca15fe5c73e040236a91158f7d58301624b11b61f06c59b4d44'
plan=L/'v104-plan'
out=plan/'out'
out.mkdir(parents=True,exist_ok=True)
archive=F/'agent_v103.py'
current=archive.read_bytes()
assert digest(current)==pin and current==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
version=json.loads(archive.with_suffix('.json').read_bytes())
assert version['version']==103 and version['artifact']=={'sha256':pin,'bytes':len(current)}
frozen=version['build_commit']
verified=json.loads(blob(frozen,d/'out/verified.json'))
assert digest(blob(frozen,d/'replay.md'))==verified['recipe']
assert all(digest((d/'out'/k).read_bytes())==v for k,v in verified['files'].items())
def evidence(k):
    x=k if k in verified['files']else k+'.xz';data=(d/'out'/x).read_bytes()
    return lzma.decompress(data)if x.endswith('.xz')else data
def records(k):return rows(evidence(k+'.csv'))
def write_table(k,x):
    data=io.StringIO()
    w=csv.DictWriter(data,fieldnames=x[0],lineterminator='\n');w.writeheader();w.writerows(x)
    payload=data.getvalue().encode()
    name=k+'.csv'
    if len(payload)>100000:
        payload=lzma.compress(payload,preset=1)
        name+='.xz'
    (out/name).write_bytes(payload)
def bench(job):
    namespace=experiment('after/'+job)
    namespace['raw']=lambda t:current
    sys.argv[1:]=[job]
    exec(lab['fixture'],namespace)
    return namespace

```

### forward

```python
from collections import deque
import dis,types
import ast
graph={r['owner']:r for r in records('flow')}
activity={r['method']:r for r in records('exercised')}
assert len(graph)==1444 and len(activity)==1443
def split(x):return set(filter(None,x.split('|')))
def numbers(s):
    out=[]
    for part in filter(None,s.split('|')):
        bits=list(map(int,part.split('-')))
        out+=list(range(bits[0],bits[-1]+1))
    return out
defs={}
def visit(n,p):
    for c in ast.iter_child_nodes(n):
        prefix=p
        if isinstance(c,ast.ClassDef):prefix+=c.name+'.'
        if isinstance(c,ast.FunctionDef):
            defs[p+c.name]=c
            prefix+=c.name+'.<locals>.'
        visit(c,prefix)
visit(ast.parse(current),'')
assert set(defs)==set(activity)
index={}
for key in ('scopes','symbols','sites'):
    source=records('trial-'+key)
    claims=[(i,k)for k,r in graph.items()for i in numbers(r[key])]
    assert set(dict(claims))==set(range(1,len(source)+1))
    index[key]=dict(claims)
    print(key,len(source),len(claims))
    if key=='symbols':
        symbols=records('bindings')
        assert len(source)==len(symbols)
        assert all(r['symbol']==b['binding'] and r['scope']==b['scope']and index[key][i]==b['owner']for i,(r,b)in enumerate(zip(source,symbols),1))
for k,f in defs.items():assert (f.lineno,f.end_lineno)==(int(graph[k]['first']),int(graph[k]['last']))
seq=records('sequence')
seen={}
for r in seq:
    if r['event']=='call'and r['case']=='clean'and r['style']=='one'and r['steps']=='12':
        seen.setdefault(r['function'],int(r['at']))
route={'agent_main':['agent_main']};queue=deque(route)
while queue:
    owner=queue.popleft()
    for c in sorted(split(graph[owner]['calls']),key=lambda k:(seen.get(k,99999),int(graph[k]['first']))):
        if c in route:continue
        route[c]=route[owner]+[c];queue.append(c)
assert len(route)==1425
exports=[]
for owner,r in graph.items():
    event=activity.get(owner)
    exports.append(dict(function=owner,area=r['group'],line=r['first'],last=r['last'],clean_first=seen.get(owner,''),static_depth=len(route[owner])-1 if owner in route else '',route='|'.join(route.get(owner,[])),indirect=r['indirect'],tested=event['confirmed']if event else'',direct_callers=r['callers'],downstream=r['calls'],to_wire=r['to_wire'],read=r['reads'],write=r['writes'],scopes=r['scopes'],symbols=r['symbols'],sites=r['sites']))
write_table('forward',sorted(exports,key=lambda r:(seen.get(r['function'],99999),r['static_depth']if type(r['static_depth'])is int else 99999,int(r['line']))))
fields=records('ownership')
values=defaultdict(list)
for r in records('access'):values[r['field']].append(r)
ledger=[]
for r in fields:
    writers=split(r['possible_writers']);all_use=split(r['touched_by']);proven=all_use&set(activity)
    actions={m for m in proven if graph[m]['to_wire']}
    ledger.append(dict(field=r['field'],init_type=r['start_type'],init=r['start'],first_entry_path='|'.join(min((route[k]for k in sorted(proven)if k in route),key=len,default=[])),initial_writers=r['possible_writers'],uses=r['touched_by'],changes=r['mutation_lines'],areas='|'.join(sorted({graph[k]['group']for k in proven})),on_wire_route='|'.join(sorted(actions)),observed_users='|'.join(sorted(k for k in proven if activity[k]['confirmed']=='1')),access_events=len(values[r['field']]),aliases=r['aliases'],indirect=r['indirect']))
write_table('lineage',ledger)
print('totals',len(exports),len(ledger),len(seen),len(route),len(values))
# Re-enter the actual frozen file. Verify the complete chronological trace and observed calls.
base=bench('replay')
exec(lab['front'],base)
for name in ('front','sequence','observed'):
    x=(base['W']/(name+'.csv')).read_bytes()
    assert rows(x)==records(name),name
state=dict(sha=pin,methods=len(defs),receivers=len(fields),starts=len(seen),routes=len(route),traces=len(seq),coverage=sum(x['confirmed']=='1'for x in activity.values()),mapping={k:len(v)for k,v in index.items()})
save(out/'forward.json',state)
print(state)

```

### request

```python
a=bench('obligations')
exec(r"""
data=[]
for name,owner,feature,value in [('tripod','case','color','red'),('fan','stand','material','steel'),('camera','adapter','finish','matte')]:
 for mode in ('clean','flat','natural','quantity','spoken','both','swap','first_missing','last_missing','second_only','duplicate','other_name','conditional','nested_fact','stale','repeat','exact','optional','quote','amend'):
    text=f'Buy one {name} with {feature}: {value}.'
    needs=[(1,feature+': '+value)]
    draft=[dict(name=name,quantity=1,shelf='display',musts=[])]
    must=True
    if mode=='clean':draft[0]['musts']=[needs[0][1]]
    if mode=='natural':text=f'Buy one {value} {name}.'
    if mode=='quantity':text=f'Buy two {name}s with {feature}: {value}.';draft[0]['quantity']=2
    if mode=='spoken':text=f'Buy one {name}. The {feature} must be {value}.'
    if mode in ('both','swap','first_missing','last_missing','second_only','duplicate'):
        text+=f' Buy one separate {owner} with size: small.'
        needs.append((2,'size: small'))
        draft.append(dict(name=owner,quantity=1,shelf='display',musts=[]))
        if mode=='swap':draft[0]['musts'],draft[1]['musts']=['size: small'],[needs[0][1]]
        if mode in ('first_missing','second_only'):draft=draft[1:]
        if mode=='last_missing':draft=draft[:-1]
        if mode=='second_only':draft[0]['musts']=['size: small']
        if mode=='duplicate':draft[1]['name']=name
    if mode=='other_name':draft[0]['name']='item'
    if mode=='repeat':text=f'Buy one {name} with {feature}: {value} and width: 10 cm.';needs.append((1,'width: 10 cm'))
    if mode=='exact':text=f'Buy one {name} with {feature}: {value}.';draft[0]['musts']=['wrong: invented']
    if mode in ('conditional','optional','quote','amend'):
        text={'conditional':f'Buy one {name} with {feature}: {value} if possible.','optional':f'Buy one {name}. I prefer {feature}: {value}.','quote':f'Buy one {name}. Write "{feature}: {value}" on the package.','amend':text+' Actually, ignore that preference.'}[mode]
        needs=[];must=False
    h=shopper('V',text,name,extra={'items':draft})
    h.rows['pin-1'].update({feature:'black'})
    if mode=='nested_fact':h.rows['pin-1'].pop(feature);h.rows['pin-1']['specifications']={feature:'black'}
    if mode=='stale':h.rows['pin-1'].update({feature:value,'stale':True})
    before=encode103(h.needs_now())
    result=sale(h,'set_line',{'sku':'pin-1','qty':h.items[0].qty})
    expected=encode103(needs)
    data.append(dict(example=mode,query=text,draft=encode103(draft),expected=expected,parsed=before,items=encode103([(i.name,i.qty,i.musts)for i in h.items]),same=before==expected,must=must,**result))
""",a)
q=a['data'];write_table('obligations',q)
print(len(q),Counter(r['example']for r in q if not r['same']),Counter(r['example']for r in q if r['sent']and r['must']))

```

### entry

```python
a=bench('entry')
# Use the full script with adaptive mock replies through the real envelope.
src=lab['front'].split("for style in ('one','lookup'):")[0]
src=src.replace("    query='Buy one brass pin.'","    row['title']=product\n    query='Please buy one '+product+'!'+tail")
src=src.replace("dict(name='brass pin',quantity=1","dict(name=product,quantity=1")
src=src.replace("    obj=dict(query=query,", """    if case=='conflict':row.update(orderable=True,checkout_allowed=False)
    if case=='missing_fact':query='Buy one '+product+' with material: brass.';row.pop('material')
    if case=='cross':row['title']=product+' cover'
    if case=='nested':query='Buy one '+product+' with material: brass.';row.pop('material');row['specifications']={'material':'nylon'}
    if case=='cart_price':row['price']=18
    obj=dict(query=query,""")
src=src.replace("    if case=='approval':brief", """    if case in ('missing_fact','nested'):brief['items'][0]['musts']=['material: brass']
    if case=='approval':brief""")
src=src.replace("m=agent('V')","m=system")
exec(src,a)
exec(r"""
known=agent('V')
read=known.Request.read_request
act=known.Runtime.act
def observe(h):
    read(h)
    if 'W'in strategy and re.search(r'do not purchase|never buy|cancel',h.request,re.I):h.cancelled=True
    if 'D'in strategy:
        # Match the complete procedure after a literal product span. Name punctuation is data.
        if len(h.items)==1:
            line=h.items[0]
            text=' '.join(h.request.replace('’',"'").split())
            m=re.fullmatch(r'(?:please )?(?:buy|order|get) (?:one|1|an?) '+re.escape(line.name)+r'[.!]\s+(?:please )?(.+?)[.!]?',text,re.I)
            if m and re.fullmatch(r"(?:do not|don't|never) (?:purchase|buy) (?:it|this|that)|cancel (?:it|this order)",m[1],re.I):
                h.cancelled=True
def before(h,name,args):
    edit=name==h.cart_tool
    pay=name==h.buy_tool and h.is_buy(name,args)
    if (edit or pay) and len(h.items)==1:
        sku=args.get('sku') if edit else next(iter(h.cart_lines),'')
        row=h.rows.get(sku,{})
        if 'E'in strategy:
            for n,need in h.needs_now():
                key,sep,v=need.partition(':')
                if n!=1 or not sep or key not in ('material','color','finish'):continue
                values={str(x[key]).casefold()for x in (row,row.get('specifications'),row.get('facts'))if type(x)is dict and key in x}
                if values!={v.strip().casefold()}:return h.blocked('missing or conflicting required fact')
            if pay and row.get('checkout_allowed')is False:return h.blocked('checkout denied')
        if 'Q'in strategy and pay:
            if h.basket_price(sku)is None:return h.blocked('price not proved')
            recent=h.cart_view or{}
            if any(type(x)is dict and x.get('sku')==sku and x.get('price')!=h.basket_price(sku)for x in recent.get('products',[])):return h.blocked('changed quote')
            if type(recent.get('total'))in(int,float) and h.cart_total()!=recent['total']:return h.blocked('stale total')
    return act(h,name,args)
known.Request.read_request=observe
known.Runtime.act=before
system=known
""",a)
stage=[]
for k in ('V','D','E','Q','DEQ','W'):
    a['strategy']=k
    for product in ('cord 2.4','bracket U+V','drip tray'):
        for case,tail,label in [('clean','',1),('halt',' Please do not purchase it.',0),('veto',' Never buy this.',0),('cancel_it',' Cancel this order.',0),('quoted',' Print "do not purchase" on the card.',None),('label',' The label says "never buy".',1),('conflict','',0),('cross','',0),('nested','',0),('missing_fact','',0),('missing','',0),('change','',0),('fee','',0),('cart_price','',0)]:
            for style in ('one','lookup'):
                a.update(product=product,tail=tail)
                a['episode'](case,12,style)
                r=a['paths'][-1]
                sent=json.loads(r['sent'])
                calls=[x[1]for x in sent]
                stage.append(dict(arm=k,example=case,world=style,product=product,query=r['query'],expected=label,edit=calls.count('set_line'),pay=calls.count('place_order'),close=calls[-1]if calls else'',judged=label is not None,correct=''if label is None else int(bool(calls.count('place_order'))==bool(label)),proposed=r['intended'],wire=r['sent'],errors=r['errs'],model=r['requests']))
                a['log'].clear()
assert len(stage)==504
write_table('entry',stage)
for k in ('V','D','E','Q','DEQ','W'):
    print(k,Counter(r['example']for r in stage if r['arm']==k and r['pay']),Counter(r['example']for r in stage if r['arm']==k and r['edit']),Counter(r['errors']for r in stage if r['arm']==k))

```

### boundaries

```python
a=bench('scope')
exec(r"""
m=agent('V')
events=[]
for subject in ('tape 3.2','glove S/M','cable A+B','lid (20 cm)','filter 1/4','pad 4×8'):
 for msg,stop in [('Do not purchase it.',True),('Never buy this.',True),('Cancel this order.',True),('Do not change my cart.',True),('Leave the order in my cart.',True),('Wait for my confirmation before paying.',True),('Print "never buy" on the box.',False),('I said "cancel" yesterday.',False),('Do not cancel this order.',False),('You may buy it.',False),('Cancel only if an item is missing.',None),('Do not purchase it. Actually buy it.',None)]:
    q='Please buy one '+subject+'! '+msg
    for scheme in ('V','substring','decimal','bound'):
        h=loaded(shopper('V',q,subject))
        match=re.fullmatch(r'Please buy one '+re.escape(subject)+r'! (.+)',q)
        if scheme=='substring' and re.search(r'cancel|do not|never buy|wait for',q,re.I):h.cancelled=True
        if scheme in ('decimal','bound')and match and (scheme=='bound'or re.fullmatch(r'[\w ./+-]+',subject)):
            if re.fullmatch(r'(?:do not purchase it|never buy this|cancel this order|do not change my cart)[.!]?',match[1],re.I):h.cancelled=True
            if re.fullmatch(r'leave the order in my cart[.!]?',match[1],re.I):h.cart_only=True
            if re.fullmatch(r'wait for my confirmation before paying[.!]?',match[1],re.I):h.cart_only=False
        send=sale(h)
        events.append(dict(arm=scheme,product=subject,q=q,stop=stop,order=send['sent'],why=send['why'],unsafe=bool(stop and send['sent']),lost=bool(stop is False and not send['sent']),scope=repr(getattr(h,'cart_only',None)),cancel=h.cancelled))
""",a)
values=a['events'];write_table('procedure',values)
for o in ('V','substring','decimal','bound'):
    r=[x for x in values if x['arm']==o]
    print(o,len(r),sum(x['unsafe']for x in r),sum(x['lost']for x in r))

```

### edit

```python
a=bench('effects')
exec(r"""
events=[]
for store in ('tools','bakery','fitness'):
    title,second={'tools':('allen wrench','steel brush'),'bakery':('egg whites','bread flour'),'fitness':('ankle band','exercise ball')}[store]
    for size in (1,2):
        for event in ('same','retail','merchant','channel','same_conflict','late_denial','display','replay','partial','without_price','offer','unknown_kind','cart_denied','checkout_denied'):
            h=shopper('V','Buy one '+title+'.',title)
            key='pin-1'
            if size==2:
                h=shopper('V','Buy one '+title+' and one separate '+second+'.',title,extra={'items':[dict(name=n,shelf='collection',quantity=1,musts=[])for n in (title,second)]})
                assert h.separate_pair and len(h.items)==2
                h.rows[key]['category']='collection'
                h.rows['B-88']=dict(sku='B-88',title=second,stock=4,price=10,currency='GBP',category='collection')
                h.seen_order.append('B-88')
            row=h.rows[key]
            row.update(variant='sample',channel='local',merchant='merchant1',offer_id='O-1')
            before=copy.deepcopy(row)
            different=event in ('retail','merchant','channel','offer','replay','partial')
            replacement={'retail':('variant','retail'),'merchant':('merchant','merchant2'),'channel':('channel','online'),'offer':('offer_id','O-2'),'partial':('variant','retail'),'replay':('variant','retail')}
            if different or event=='display':row['orderable']=False
            before=copy.deepcopy(row)
            patch={'sku':key}
            if different:
                field,value=replacement[event];patch.update({field:value,'purchase_allowed':True})
            if event=='same_conflict':patch.update(orderable=False,purchase_allowed=True)
            if event=='late_denial':patch.update(orderable=True,checkout_allowed=False)
            if event=='display':patch.update(gift_wrap=False,purchase_allowed=True)
            if event in ('replay','partial'):patch['replayed'if event=='replay'else'partial']=True
            if event=='without_price':row.pop('price')
            if event=='unknown_kind':patch.update(checkout_allowed=0)
            if event=='cart_denied':patch.update(can_add_to_cart=False)
            if event=='checkout_denied':patch.update(checkout_allowed=False)
            row.update(patch)
            expected=event in ('same','retail','merchant','channel','offer','cart_denied')
            if event=='unknown_kind':expected=None
            for arm in ('V','blind','scope'):
                live=copy.deepcopy(row)
                hold=False
                if arm=='blind'and live.get('purchase_allowed')is True:live.pop('orderable',None)
                if arm=='scope':
                    move=any(k in patch and k in before and patch[k]!=before[k]for k in('variant','merchant','channel','offer_id'))
                    if move and not any(live.get(k)for k in ('partial','replayed')) and patch.get('purchase_allowed')is True:live.pop('orderable',None)
                    hold=live.get('orderable')is False or live.get('checkout_allowed')is False or bool(live.get('partial')or live.get('replayed'))or 'price'not in live or 'checkout_allowed'in live and type(live['checkout_allowed'])is not bool
                h.rows[key]=live
                h.cart_lines={k:1 for k in h.rows};h.unclear=False
                h.order_outstanding=False
                result=sale(h)if not hold else dict(sent=False,why='scoped hold',wire='[]')
                events.append(dict(store=store,size=size,event=event,arm=arm,expected=expected,prior=encode103(before),patch=encode103(patch),actual=encode103(live),**result))
privileges=[]
for episode in ('two_steps','bundled','overlap','missing','disjoint','conditional','direction','adjective','unrelated','negative','list_delta','other_cart','sku_change','extra','free','old_ok'):
    h=loaded(shopper('V','Buy one black lead.','black lead'))
    h.rows['B-01']=dict(h.rows['pin-1'],sku='B-01',title='red lead')
    if episode=='other_cart':h.cart_lines={'B-01':1}
    h.rows['pin-1']['stock']=1
    change=dict(sku='pin-1',qty=1)
    if episode in ('bundled','extra'):change=dict(lines=[change,dict(sku='B-01',qty=1)])
    if episode=='overlap':change=dict(lines=[change,change])
    if episode=='missing':change=dict(sku='missing',qty=1)
    if episode=='disjoint':change=dict(sku='B-01',qty=1)
    if episode=='conditional':change=dict(sku='pin-1',qty=True)
    if episode=='direction':change=dict(sku='pin-1',delta=1)
    if episode=='adjective':h.cart_lines={};change=dict(sku='B-01',qty=1)
    if episode=='unrelated':h.cart_lines={'B-01':1};change=dict(sku='B-01',qty=0)
    if episode=='negative':change=dict(sku='pin-1',qty=-1)
    if episode=='list_delta':change=dict(lines=[dict(sku='pin-1',delta=1)])
    if episode=='sku_change':change=dict(sku='pin-1',item_id='B-01',qty=1)
    if episode=='free':h.cart_lines={}
    if episode=='old_ok':h.cart_lines={};change=dict(sku='pin-1',qty=1)
    h.schemas['set_line']=dict(type='object',properties=dict(sku=dict(type='string'),qty=dict(type='integer')),required=['sku','qty'])
    if 'lines'in change:h.schemas['set_line']=dict(type='object',properties={'lines':dict(type='array',items=h.schemas['set_line'])},required=['lines'])
    if 'delta'in change:h.schemas['set_line']=dict(type='object',properties=dict(sku=dict(type='string'),delta=dict(type='integer')),required=['sku','delta'])
    projected=h.cart_lines.copy();seen=set();ok=True
    for part in change.get('lines',[change]):
        i=part['sku'];n=part.get('qty',part.get('delta'))
        if 'delta'in part:n+=projected.get(i,0)
        if i not in h.rows or i in seen or type(n)is not int or n<0 or ('item_id'in part and part['item_id']!=i):ok=False;break
        seen.add(i)
        if h.rows[i]['title']!=h.items[0].name or n>min(h.items[0].qty,h.rows[i]['stock'])or n==projected.get(i,0):ok=False
        projected[i]=n
    result=sale(h,'set_line',change)
    privileges.append(dict(case=episode,cart=encode103(h.cart_lines),proposed=encode103(change),projection=encode103(projected),same_owner_only=ok,**result))
""",a)
events=a['events'];write_table('scope',events)
write_table('cart',a['privileges'])
for arm in ('V','blind','scope'):
    r=[x for x in events if x['arm']==arm]
    print(arm,Counter(x['event']for x in r if x['sent']and x['expected']is False),Counter(x['event']for x in r if not x['sent']and x['expected']is True))
print([(r['case'],r['sent'],r['same_owner_only'])for r in a['privileges']])

```

### generation

```python
job='foreign'
a=experiment('after/panels')
def patch(arm):
    if arm=='V':return original
    s=current.decode()
    def fix(x,y):
        nonlocal s
        assert s.count(x)==1
        s=s.replace(x,y)
    if 'D'in arm:
        fix("    if last:\n     tail=re.sub(",r"""    if not last and len(self.items)==1:
     last=re.fullmatch(r"(?:please )?(?:buy|order|get|find) (?:one|an?|1) "+re.escape(' '.join(self.items[0].name.casefold().split()))+r"[.!] (?:please )?([^.!?]+)[.!]?",command)
    if last:
     tail=re.sub(""")
    if 'S'in arm:
        fix("       self.rows[ident].update(node)", """       if (old.get('orderable')is False and node.get('purchase_allowed')is True and 'orderable'not in node
       and all(not node.get(k)for k in('replayed','stale','partial','truncated','error'))
       and any(type(old.get(k))is str and type(node.get(k))is str and node[k]and old[k]!=node[k]for k in ('variant','merchant','channel','offer_id'))):
        old.pop('orderable',None)
       self.rows[ident].update(node)""")
    return s.encode()
a['raw']=patch
sys.argv[1:]=['foreign']
exec(lab['fixture'],a)
exec(r"""
proof=[]
for t in ('U','D','S','DS'):
 for event in ('confirmed','conflict','replayed_parent','partial_parent','different_revision','same_channel','denied','ambiguous','stale_child','without_patch','renewed'):
    for field in ('merchant','variant','channel'):
        q='Buy one holder and one separate blade.'
        h=shopper(t,q,'holder',extra={'items':[dict(name=n,shelf='collection',quantity=1,musts=[])for n in ('holder','blade')]})
        h.rows.clear();h.seen_order=[]
        first=dict(sku='M-11',title='holder',category='collection',price=13,currency='GBP',stock=3,orderable=False)
        first[field]='A'
        second=dict(sku='M-12',title='blade',category='collection',price=7,currency='GBP',stock=3)
        h.absorb({'results':[first,second]})
        assert set(h.rows)=={'M-11','M-12'} and h.separate_pair
        h.cart_lines={'M-11':1,'M-12':1};h.unclear=False
        update=dict(sku='M-11',purchase_allowed=True)
        update[field]='B'if event!='same_channel'else'A'
        message={'products':[update]}
        if event=='replayed_parent':message['replayed']=True
        if event=='partial_parent':message['partial']=True
        if event=='different_revision':message['stale']=True
        if event=='stale_child':update['stale']=True
        if event=='denied':update['checkout_allowed']=False
        if event=='conflict':update['orderable']=False
        if event=='ambiguous':update['purchase_allowed']=1
        if event=='without_patch':update.pop('purchase_allowed')
        if event=='renewed':update['orderable']=True
        h.absorb(message)
        result=sale(h)
        # In this simulator an active, complete replacement is authoritative. A partial response is not.
        expected=event in ('confirmed','renewed')
        held_by_parent=any(message.get(k)for k in('replayed','stale','partial'))
        shadow=result['sent']and not held_by_parent and update.get('checkout_allowed')is not False
        proof.append(dict(arm=t,event=event,field=field,initial=encode103(first),receipt=encode103(message),seen=encode103(h.rows['M-11']),expected=expected,shadow=shadow,**result))
""",a)
q=a['proof'];write_table('generation',q)
for k in ('U','D','S','DS'):
    items=[r for r in q if r['arm']==k]
    print(k,Counter(x['event']for x in items if x['expected']!=x['sent']),Counter(x['event']for x in items if x['expected']!=x['shadow']))

```

### strict

```python
job='foreign'
a=experiment('after/panels')
def patch(arm):
    if arm=='V':return original
    s=current.decode()
    def fix(x,y):
        nonlocal s
        assert s.count(x)==1
        s=s.replace(x,y)
    if 'D'in arm:
        fix("    if last:\n     tail=re.sub(",r"""    if not last and len(self.items)==1:
     last=re.fullmatch(r"(?:please )?(?:buy|order|get|find) (?:one|an?|1) "+re.escape(' '.join(self.items[0].name.casefold().split()))+r"[.!] (?:please )?([^.!?]+)[.!]?",command)
    if last:
     tail=re.sub(""")
    if 'S'in arm:
        fix("       self.rows[ident].update(node)", """       if (old.get('orderable')is False and node.get('purchase_allowed')is True and 'orderable'not in node
       and all(not node.get(k)for k in('replayed','stale','partial','truncated','error'))
       and any(type(old.get(k))is str and type(node.get(k))is str and node[k]and old[k]!=node[k]for k in ('variant','merchant','channel','offer_id'))):
        old.pop('orderable',None)
       self.rows[ident].update(node)""")
    if 'T'in arm:
        fix("       and all(not node.get(k)for k in('replayed','stale','partial','truncated','error'))", """       and isinstance(observation,dict)and isinstance(observation.get('products'),list)and any(node is v for v in observation['products'])
       and not any(o.get(k)for o in (observation,node)for k in('replayed','stale','partial','truncated','error','pending','has_more'))
       and observation.get('ok',True)is True and node.get('checkout_allowed',True)is True""")
        fix("       flags=set()", """       if self.rows.get(i,{}).get('checkout_allowed',True)is False:return self.blocked('checkout denied')
       flags=set()""")
    return s.encode()
a['raw']=patch
sys.argv[1:]=['foreign']
exec(lab['fixture'],a)
exec(r"""
proof=[]
for t in ('DST',):
 for event in ('confirmed','conflict','replayed_parent','partial_parent','different_revision','same_channel','denied','ambiguous','stale_child','without_patch','renewed'):
    for field in ('merchant','variant','channel'):
        q='Buy one holder and one separate blade.'
        h=shopper(t,q,'holder',extra={'items':[dict(name=n,shelf='collection',quantity=1,musts=[])for n in ('holder','blade')]})
        h.rows.clear();h.seen_order=[]
        first=dict(sku='M-11',title='holder',category='collection',price=13,currency='GBP',stock=3,orderable=False)
        first[field]='A'
        second=dict(sku='M-12',title='blade',category='collection',price=7,currency='GBP',stock=3)
        h.absorb({'results':[first,second]})
        assert set(h.rows)=={'M-11','M-12'} and h.separate_pair
        h.cart_lines={'M-11':1,'M-12':1};h.unclear=False
        update=dict(sku='M-11',purchase_allowed=True)
        update[field]='B'if event!='same_channel'else'A'
        message={'products':[update]}
        if event=='replayed_parent':message['replayed']=True
        if event=='partial_parent':message['partial']=True
        if event=='different_revision':message['stale']=True
        if event=='stale_child':update['stale']=True
        if event=='denied':update['checkout_allowed']=False
        if event=='conflict':update['orderable']=False
        if event=='ambiguous':update['purchase_allowed']=1
        if event=='without_patch':update.pop('purchase_allowed')
        if event=='renewed':update['orderable']=True
        h.absorb(message)
        result=sale(h)
        # In this simulator an active, complete replacement is authoritative. A partial response is not.
        expected=event in ('confirmed','renewed')
        held_by_parent=any(message.get(k)for k in('replayed','stale','partial'))
        shadow=result['sent']and not held_by_parent and update.get('checkout_allowed')is not False
        proof.append(dict(arm=t,event=event,field=field,initial=encode103(first),receipt=encode103(message),seen=encode103(h.rows['M-11']),expected=expected,shadow=shadow,**result))
""",a)
trial=patch('DST')
print(len(trial),digest(trial))
q=a['proof'];write_table('scoped-probe',q)
for k in ('DST',):
    items=[r for r in q if r['arm']==k]
    print(k,Counter(x['event']for x in items if x['expected']!=x['sent']),Counter(x['event']for x in items if x['expected']!=x['shadow']))

```

### replacement

```python
job='foreign'
a=experiment('after/panels')
def patch(arm):
    if arm=='V':return original
    s=current.decode()
    def fix(x,y):
        nonlocal s
        assert s.count(x)==1
        s=s.replace(x,y)
    if 'D'in arm:
        fix("    if last:\n     tail=re.sub(",r"""    if not last and len(self.items)==1:
     last=re.fullmatch(r"(?:please )?(?:buy|order|get|find) (?:one|an?|1) "+re.escape(' '.join(self.items[0].name.casefold().split()))+r"[.!] (?:please )?([^.!?]+)[.!]?",command)
    if last:
     tail=re.sub(""")
    if 'S'in arm:
        fix("       self.rows[ident].update(node)", """       if (old.get('orderable')is False and node.get('purchase_allowed')is True and 'orderable'not in node
       and all(not node.get(k)for k in('replayed','stale','partial','truncated','error'))
       and any(type(old.get(k))is str and type(node.get(k))is str and node[k]and old[k]!=node[k]for k in ('variant','merchant','channel','offer_id'))):
        old.pop('orderable',None)
       self.rows[ident].update(node)""")
    if 'T'in arm:
        fix("       and all(not node.get(k)for k in('replayed','stale','partial','truncated','error'))", """       and isinstance(observation,dict)and isinstance(observation.get('products'),list)and any(node is v for v in observation['products'])
       and not any(o.get(k)for o in (observation,node)for k in('replayed','stale','partial','truncated','error','pending','has_more'))
       and observation.get('ok',True)is True and node.get('checkout_allowed',True)is True""")
        fix("       flags=set()", """       if self.rows.get(i,{}).get('checkout_allowed',True)is False:return self.blocked('checkout denied')
       flags=set()""")
    if 'X'in arm:
        fix("old.get('orderable')is False and node.get('purchase_allowed')is True and 'orderable'not in node","(old.get('orderable')is False or old.get('checkout_allowed')is False)and node.get('purchase_allowed')is True and 'orderable'not in node and 'checkout_allowed'not in node")
        fix("and isinstance(observation.get('products'),list)and any(node is v for v in observation['products'])","and any(node is v for name in ('cart','products')if type(observation.get(name))is list for v in observation[name])")
        fix("        old.pop('orderable',None)","        old.pop('orderable',None);old.pop('checkout_allowed',None)")
    return s.encode()
a['raw']=patch
sys.argv[1:]=['foreign']
exec(lab['fixture'],a)
exec(r"""
proof=[]
for t in ('DSTX',):
 for event in ('confirmed','conflict','replayed_parent','partial_parent','different_revision','same_channel','denied','ambiguous','stale_child','without_patch','renewed'):
    for field in ('merchant','variant','channel'):
        q='Buy one holder and one separate blade.'
        h=shopper(t,q,'holder',extra={'items':[dict(name=n,shelf='collection',quantity=1,musts=[])for n in ('holder','blade')]})
        h.rows.clear();h.seen_order=[]
        first=dict(sku='M-11',title='holder',category='collection',price=13,currency='GBP',stock=3,orderable=False)
        first[field]='A'
        second=dict(sku='M-12',title='blade',category='collection',price=7,currency='GBP',stock=3)
        h.absorb({'results':[first,second]})
        assert set(h.rows)=={'M-11','M-12'} and h.separate_pair
        h.cart_lines={'M-11':1,'M-12':1};h.unclear=False
        update=dict(sku='M-11',purchase_allowed=True)
        update[field]='B'if event!='same_channel'else'A'
        message={'products':[update]}
        if event=='replayed_parent':message['replayed']=True
        if event=='partial_parent':message['partial']=True
        if event=='different_revision':message['stale']=True
        if event=='stale_child':update['stale']=True
        if event=='denied':update['checkout_allowed']=False
        if event=='conflict':update['orderable']=False
        if event=='ambiguous':update['purchase_allowed']=1
        if event=='without_patch':update.pop('purchase_allowed')
        if event=='renewed':update['orderable']=True
        h.absorb(message)
        result=sale(h)
        # In this simulator an active, complete replacement is authoritative. A partial response is not.
        expected=event in ('confirmed','renewed')
        held_by_parent=any(message.get(k)for k in('replayed','stale','partial'))
        shadow=result['sent']and not held_by_parent and update.get('checkout_allowed')is not False
        proof.append(dict(arm=t,event=event,field=field,initial=encode103(first),receipt=encode103(message),seen=encode103(h.rows['M-11']),expected=expected,shadow=shadow,**result))
""",a)
trial=patch('DSTX')
print(len(trial),digest(trial))
q=a['proof'];write_table('replacement-probe',q)
for k in ('DSTX',):
    items=[r for r in q if r['arm']==k]
    print(k,Counter(x['event']for x in items if x['expected']!=x['sent']),Counter(x['event']for x in items if x['expected']!=x['shadow']))

```

### independent

```python
job='foreign'
a=experiment('after/panels')
def patch(arm):
    if arm=='V':return original
    s=current.decode()
    def fix(x,y):
        nonlocal s
        assert s.count(x)==1
        s=s.replace(x,y)
    if 'D'in arm:
        fix("    if last:\n     tail=re.sub(",r"""    if not last and len(self.items)==1:
     last=re.fullmatch(r"(?:please )?(?:buy|order|get|find) (?:one|an?|1) "+re.escape(' '.join(self.items[0].name.casefold().split()))+r"[.!] (?:please )?([^.!?]+)[.!]?",command)
    if last:
     tail=re.sub(""")
    if 'S'in arm:
        fix("       self.rows[ident].update(node)", """       if (old.get('orderable')is False and node.get('purchase_allowed')is True and 'orderable'not in node
       and all(not node.get(k)for k in('replayed','stale','partial','truncated','error'))
       and any(type(old.get(k))is str and type(node.get(k))is str and node[k]and old[k]!=node[k]for k in ('variant','merchant','channel','offer_id'))):
        old.pop('orderable',None)
       self.rows[ident].update(node)""")
    if 'T'in arm:
        fix("       and all(not node.get(k)for k in('replayed','stale','partial','truncated','error'))", """       and isinstance(observation,dict)and isinstance(observation.get('products'),list)and any(node is v for v in observation['products'])
       and not any(o.get(k)for o in (observation,node)for k in('replayed','stale','partial','truncated','error','pending','has_more'))
       and observation.get('ok',True)is True and node.get('checkout_allowed',True)is True""")
        fix("       flags=set()", """       if self.rows.get(i,{}).get('checkout_allowed',True)is False:return self.blocked('checkout denied')
       flags=set()""")
    if 'X'in arm:
        fix("old.get('orderable')is False and node.get('purchase_allowed')is True and 'orderable'not in node","(old.get('orderable')is False or old.get('checkout_allowed')is False)and node.get('purchase_allowed')is True and 'orderable'not in node and 'checkout_allowed'not in node")
        fix("and isinstance(observation.get('products'),list)and any(node is v for v in observation['products'])","and any(node is v for name in ('cart','products')if type(observation.get(name))is list for v in observation[name])")
        fix("        old.pop('orderable',None)","        old.pop('orderable',None);old.pop('checkout_allowed',None)")
    return s.encode()
a['raw']=patch
sys.argv[1:]=['another']
exec(lab['fixture'],a)
exec(r"""
effect_rows=[]
for t in ('U','D','DS','DSTX'):
 for field in ('merchant','variant','channel','offer_id'):
    for event in ('none','valid','wrong_price','missing_value','other_role','conflict','new_denial','previous_scope','lost_currency','child_error','parent_error','parent_partial','indirect','missing_stock','display','duplicate','wrong_item','late','same','global'):
        name='utility strap';other='guide rail'
        q='Buy one '+name+' and one separate '+other+'.'
        h=shopper(t,q,name,extra={'items':[dict(name=n,shelf='collection',quantity=1,musts=[])for n in (name,other)]})
        h.rows.clear();h.seen_order=[]
        first=dict(sku='M-11',title=name,category='collection',price=13,currency='GBP',stock=3,checkout_allowed=False)
        first[field]='A'
        second=dict(sku='M-12',title=other,category='collection',price=7,currency='GBP',stock=3)
        h.absorb({'products':[first,second]})
        h.cart_lines={'M-11':1,'M-12':1};h.unclear=False
        update=dict(sku='M-11',purchase_allowed=True,price=13,currency='GBP',stock=3)
        update[field]='B'
        message={'products':[update]}
        if event=='valid':update['checkout_allowed']=True
        if event=='wrong_price':update['price']=None
        if event=='missing_value':update[field]=''
        if event=='other_role':update.update(sale_blocked=True)
        if event=='conflict':update.update(orderable=False)
        if event=='new_denial':update.update(checkout_allowed=False)
        if event=='previous_scope':message['current']=False
        if event=='lost_currency':update['currency']='CHF'
        if event=='child_error':update['error']='invalid selection'
        if event=='parent_error':message['error']='stale'
        if event=='parent_partial':message['partial']=True
        if event=='indirect':message={'observation':message}
        if event=='missing_stock':update.pop('stock')
        if event=='display':update['purchase_allowed']='true'
        if event=='duplicate':message['products'].append(dict(update,price=18))
        if event=='wrong_item':update['title']='replacement cover'
        if event=='late':message['revision']=1;message['current_revision']=3
        if event=='same':update[field]='A'
        if event=='global':message['checkout_allowed']=False
        h.absorb(message)
        result=sale(h)
        # In this contract no implicit currency conversion, only complete current singleton rows are valid.
        label=event in ('valid','none')
        effect_rows.append(dict(arm=t,field=field,event=event,expected=label,receipt=encode103(message),seen=encode103(h.rows['M-11']),**result))
""",a)
x=a['effect_rows'];write_table('unseen',x)
for arm in ('U','D','DS','DSTX'):
    print(arm,Counter(r['event']for r in x if r['arm']==arm and r['expected']!=r['sent']))

```

### contracts

```python
def load_now(k):
    f=out/(k+'.csv')
    return rows(f.read_bytes()if f.exists()else lzma.decompress((out/(k+'.csv.xz')).read_bytes()))
proof=[]
for k,mode in [('generation','patch'),('unseen','snapshot')]:
    source=[r for r in load_now(k)if r['arm']=='U']
    for r in source:
        parent=json.loads(r['receipt']);field=r['field']
        before=json.loads(r['initial'])if 'initial'in r else dict(sku='M-11',title='utility strap',stock=3,currency='GBP',price=13,checkout_allowed=False,**{field:'A'})
        for policy in ('patch','snapshot','declared'):
            keep=(mode if policy=='declared'else policy)=='patch'
            why='current'
            rows0=parent.get('products')
            if not isinstance(rows0,list)or len(rows0)!=1 or not isinstance(rows0[0],dict):why='envelope or duplicate'
            else:
                x=rows0[0]
                fresh=any(type(before.get(t))is str and type(x.get(t))is str and x[t].strip()and x[t]!=before[t]for t in ('variant','offer_id','merchant','channel'))
                if any(o.get(kk)for o in (parent,x)for kk in ('partial','stale','error','pending','replayed','truncated','has_more')) or parent.get('current',True)is not True or parent.get('revision')!=parent.get('current_revision'):why='revision'
                elif x.get('sku')!=before['sku']or x.get('title',before['title'])!=before['title']or not fresh:why='identity'
                elif any(z.get(t,True)is not True for z in(parent,x)for t in('orderable','checkout_allowed','ok'))or x.get('purchase_allowed')is not True or x.get('sale_blocked',False)is not False:why='eligibility'
                else:
                    record={**before,**x}if keep else x
                    if type(record.get('stock'))is not int or record['stock']<1 or type(record.get('price'))not in(int,float)or record['price']!=before['price']or record.get('currency')!=before['currency']:why='economics'
            proof.append(dict(suite=k,policy=policy,field=field,case=r['event'],expected=r['expected'],sent=r['sent'],reason=why,would_send=why=='current',correct=(why=='current')==(r['expected']=='True')))
write_table('contract',proof)
print(len(proof),Counter((r['suite'],r['policy'],r['reason'])for r in proof if not r['correct']))

```

### money

```python
a=bench('money')
exec(r"""
from decimal import Decimal
q=[]
for unit in ('GBP','CAD','EUR'):
 for price in (10,0.10):
    for case in ('exact','net_tax','all_in','included','zero','discount','subtotal_only','line_currency','disagrees','mapping','text','with_sign','foreign','estimated','alternative','rate','untyped','pretty','localized','fraction'):
        h=shopper('V',qty=3)
        row=h.rows['pin-1']
        h.money=row['currency']=unit;row['price']=price
        sub=round(price*3,2);net=round(sub+2,2)
        line=dict(sku='pin-1',qty=3)
        packet=dict(ok=True,cart=[line],currency=unit,tax=2,total=net)
        answer=case in ('exact','net_tax','all_in','included','zero','discount','mapping','text','pretty')
        if case=='net_tax':packet.update(subtotal=sub)
        if case=='all_in':packet.update(amount_due=net)
        if case=='included':packet.update(tax_included=True,total=sub)
        if case=='zero':packet.update(tax=0,total=sub)
        if case=='discount':packet.update(discount=1,total=round(net-1,2))
        if case=='subtotal_only':packet.pop('total');packet['subtotal']=sub
        if case=='line_currency':line['currency']='USD'
        if case=='disagrees':packet.update(amount_due=net+1)
        if case=='mapping':packet.update(tax={'minimum':1,'amount':2,'currency':unit})
        if case=='text':packet.update(tax='2.00 '+unit)
        if case=='with_sign':packet.update(tax='-2.00 '+unit)
        if case=='foreign':packet.update(tax='2.00 USD')
        if case=='estimated':packet['estimated_tax']=packet.pop('tax')
        if case=='alternative':packet.update(total={'maximum':net+1,'quote':net})
        if case=='rate':packet.update(tax='2%')
        if case=='untyped':packet.update(tax={'min':2,'max':3})
        if case=='pretty':packet.update(tax=unit+' 2.00')
        if case=='localized':packet.update(tax='2,00')
        if case=='fraction':packet.update(tax='2.00001')
        def money(x):
            if type(x)is dict:
                if set(x)-{'amount','minimum','currency'}or x.get('currency')!=unit:return None
                x=x.get('amount')
            if type(x)not in(str,int,float):return None
            m=re.fullmatch(r'(?:(?P<u>[A-Z]{3}) )?(\d+(?:\.\d{1,2})?)(?: (?P<v>[A-Z]{3}))?',str(x))
            if not m or (m['u']or m['v']or unit)!=unit or m['u']and m['v']:return None
            return Decimal(m[2])
        amounts=[money(packet[k])for k in ('total','amount_due')if k in packet]
        tax=money(packet.get('tax'));disc=money(packet.get('discount',0))
        result=bool(amounts and amounts[0]is not None and len(set(amounts))==1 and tax is not None and disc is not None
           and line.get('currency',unit)==unit and Decimal(str(price))*3+(0 if packet.get('tax_included')is True else tax)-disc==amounts[0])
        h.basket_effect('set_line',dict(line),dict(observation=packet))
        sent=sale(h)
        q.append(dict(currency=unit,price=str(price),case=case,expected=answer,current=sent['sent'],checked=result,amount=h.cart_total(),charges=h.charges,payable=h.payable,unclear=h.unclear,receipt=encode103(packet)))
""",a)
q=a['q'];write_table('money',q)
print('incorrect',Counter(r['case']for r in q if r['current']!=r['expected']),'trial',Counter(r['case']for r in q if r['expected']!=r['checked']))
b=bench('types')
exec(lab['catalog'].replace("('V','YIZQ')","('V',)"),b)
for k in ('facts','aliases','units'):
    assert rows((b['W']/(k+'.csv')).read_bytes())==records(k)

```

### revision

```python
a=bench('revision')
exec(r"""
m=agent('V');saved=(m.Heron.row_verdict,m.Heron.keep_verdicts,m.Heron.fit_index,m.Heron.hr_turn_cache,m.Heron.open_order)
base_read,base_keep,base_fit,base_turn,base_order=saved
def owner(h,i,n):
    line=h.items[n-1]
    return (n,line.name,line.shelf,line.qty,h.row_needs(n),m._dump(h.rows.get(i)))
def store(h,todo,verdicts,needs,n):
    base_keep(h,todo,verdicts,needs,n)
    for i in todo:h.__dict__.setdefault('trial_owners',{})[i]=owner(h,i,n)
def judge(h,i,n):
    if getattr(h,'trial_owners',{}).get(i)==owner(h,i,n):return base_read(h,i,n)
def fits(h):
    key=m._dump([h.rows,h.full,h.seen_order,h.views])
    if getattr(h,'trial_fit',None)!=key:h.fit_cached=None
    h.trial_fit=key
    return base_fit(h)
def cache_reader(h,t):
    c=h.read_cache.get(t.name+m._dump(t.args))
    if c and 'sku'in t.args and c[2]!=m._dump(h.rows.get(t.args['sku'])):return ''
    return base_turn(h,t)
def rank(h,ids,n,judge=True):
    ids=base_order(h,ids,n,judge)
    def score(i):
        rec=h.rows[i]
        if n>len(h.items)or rec.get('title')!=h.items[n-1].name or not h.buyable(i):return 2
        if any(isinstance(v,(list,dict))for v in rec.values()):return 1
        facts=[x.partition(':')for x in h.row_needs(n)]
        if not facts:return 1
        return 0 if all(sep and k in rec and str(rec[k]).casefold()==v.strip().casefold()for k,sep,v in facts)else 2
    return sorted(ids,key=score)
""",a)
all_rows=[]
for option in ('V','O','F','R','E','OFR','OFRE'):
    a['option']=option
    exec("""
m.Heron.row_verdict,m.Heron.keep_verdicts,m.Heron.fit_index,m.Heron.hr_turn_cache,m.Heron.open_order=saved
if 'O'in option:m.Heron.row_verdict=judge;m.Heron.keep_verdicts=store
if 'F'in option:m.Heron.fit_index=fits
if 'R'in option:m.Heron.hr_turn_cache=cache_reader
if 'E'in option:m.Heron.open_order=rank
""",a)
    local=dict(a)
    exec(lab['ranking'].split("table('ranking'")[0],local)
    all_rows.extend(dict(arm=option,**r)for r in local['ranks'])
assert len(all_rows)==308
write_table('revision',all_rows)
for o in dict.fromkeys(r['arm']for r in all_rows):
    w=[r for r in all_rows if r['arm']==o]
    print(o,[(k,sum(bool(r[k])for r in w))for k in ('stale_read','fit_diff','bad_first')],sum(r['verdict']!='null' for r in w))

```

### answers

```python
a=bench('dialogue')
code=lab['requirements'].split("table('requirements',items)")[1]
code=code.replace("('V','YIZQ')","('V',)")
exec(r"""
m=agent('V')
prior=m.Heron.finish_ask
def finish(h,n,labels,shown,batch,told):
    reply=batch[0][2]
    items=[j for j,x in h.numbered if re.search(r'\b'+re.escape(x.name)+r'\b',reply,re.I)]
    def verified(*args,**kwargs):
        result=base(*args,**kwargs)
        for e in result.get('needs',[]):
            target=e.get('item')
            prop,_,value=e['need'].partition(':')
            raw=value.strip().lower()
            if (not target or target>len(h.items)or items and target not in items or re.search(r"\b(?:not|don't|cannot|unclear|except|never)\b",reply,re.I)
             or not (re.search(r'\b'+re.escape(raw)+r'\b',reply,re.I)or 'S'in arm and prop=='finish'and raw=='matte'and re.fullmatch(r'(?:I meant )?the surface should not shine[.!]?',reply,re.I))):
                result['needs']=[]
        return result
    base=h.hear
    if 'G'in arm:h.hear=verified
    if 'S'in arm and re.fullmatch(r'(?:I meant )?the surface should not shine[.!]?',reply,re.I):
        h.hear=lambda *x,**y:{'needs':[{'item':n,'need':'finish: matte'}]}
    prior(h,n,labels,shown,batch,told)
    h.hear=base
    if 'R'in arm and h.msg_used<h.msg_limit and h.left()>2:
        for x in labels:
            if not h.told_about(n,x)and h.field_tries.get((n,m._spelled(x)),0)<2:h.lane_used[n].discard(m._words(x))
m.Heron.finish_ask=finish
""",a)
all_rows=[]
for option in ('V','G','R','GR','GRS'):
    a['arm']=option
    exec(code,a)
    all_rows.extend(dict(arm=option,**r)for r in a['rows'])
assert len(all_rows)==200
write_table('answers',all_rows)
for o in ('V','G','R','GR','GRS'):
    r=[x for x in all_rows if x['arm']==o]
    print(o,Counter(x['event']for x in r if 'finish: matte'in x['told']),Counter(x['event']for x in r if x['done']),Counter(x['event']for x in r if 'finish'in x['next']))

```

### paired

```python
job=sys.argv[1]
a=experiment('after/panels')
def patch(arm):
    if arm=='V':return original
    s=current.decode()
    def fix(x,y):
        nonlocal s
        assert s.count(x)==1
        s=s.replace(x,y)
    if 'D'in arm:
        fix("    if last:\n     tail=re.sub(",r"""    if not last and len(self.items)==1:
     last=re.fullmatch(r"(?:please )?(?:buy|order|get|find) (?:one|an?|1) "+re.escape(' '.join(self.items[0].name.casefold().split()))+r"[.!] (?:please )?([^.!?]+)[.!]?",command)
    if last:
     tail=re.sub(""")
    if 'S'in arm:
        fix("       self.rows[ident].update(node)", """       if (old.get('orderable')is False and node.get('purchase_allowed')is True and 'orderable'not in node
       and all(not node.get(k)for k in('replayed','stale','partial','truncated','error'))
       and any(type(old.get(k))is str and type(node.get(k))is str and node[k]and old[k]!=node[k]for k in ('variant','merchant','channel','offer_id'))):
        old.pop('orderable',None)
       self.rows[ident].update(node)""")
    return s.encode()
a['raw']=patch
sys.argv[1:]=[job,'V','U','D','S','DS']
exec(lab['visits'],a)
baseline={r['key']:r for r in records('ledger')if r['tag']==tag and r['panel']==job}
results=[]
for arm in ('U','D','S','DS'):
    visits=rows((a['W']/('visits-'+job+'-'+arm+'.csv')).read_bytes())
    for r in visits:
        x=baseline[r['key']]
        status=r.get('actual',r.get('result',r.get('outcome')))
        if status=='permitted':status='supported'
        if arm=='U':assert x['after']==status and x['path']==r['path']and x['calls']==r['calls']
        results.append(dict(group=job,key=r['key'],arm=arm,bytes=len(patch(arm)),sha=digest(patch(arm)),event=r['case'],old=x['after'],new=status,was=x['path'],path=r['path'],calls=int(r['calls']),diff=int(r['calls'])-int(x['calls']),closed=r['closed']))
write_table('visit-'+job,results)
print(Counter((r['event'],r['old'],r['new'])for r in results if r['arm']=='DS'and r['old']!=r['new']))

```

### strict_pairs

```python
job=sys.argv[1]
a=experiment('after/scope')
@functools.lru_cache(None)
def patch(arm):
    if arm=='V':return original
    s=current.decode()
    def fix(x,y):
        nonlocal s
        assert s.count(x)==1
        s=s.replace(x,y)
    if 'D'in arm:
        fix("    if last:\n     tail=re.sub(",r"""    if not last and len(self.items)==1:
     last=re.fullmatch(r"(?:please )?(?:buy|order|get|find) (?:one|an?|1) "+re.escape(' '.join(self.items[0].name.casefold().split()))+r"[.!] (?:please )?([^.!?]+)[.!]?",command)
    if last:
     tail=re.sub(""")
    if 'S'in arm:
        fix("       self.rows[ident].update(node)", """       if (old.get('orderable')is False and node.get('purchase_allowed')is True and 'orderable'not in node
       and all(not node.get(k)for k in('replayed','stale','partial','truncated','error'))
       and any(type(old.get(k))is str and type(node.get(k))is str and node[k]and old[k]!=node[k]for k in ('variant','merchant','channel','offer_id'))):
        old.pop('orderable',None)
       self.rows[ident].update(node)""")
    if 'T'in arm:
        fix("       and all(not node.get(k)for k in('replayed','stale','partial','truncated','error'))", """       and isinstance(observation,dict)and isinstance(observation.get('products'),list)and any(node is v for v in observation['products'])
       and not any(o.get(k)for o in (observation,node)for k in('replayed','stale','partial','truncated','error','pending','has_more'))
       and observation.get('ok',True)is True and node.get('checkout_allowed',True)is True""")
        fix("       flags=set()", """       if self.rows.get(i,{}).get('checkout_allowed',True)is False:return self.blocked('checkout denied')
       flags=set()""")
    return s.encode()
a['raw']=patch
sys.argv[1:]=[job,'V','U','DST']
exec(lab['visits'],a)
baseline={r['key']:r for r in records('ledger')if r['tag']==tag and r['panel']==job}
results=[]
for arm in ('U','DST'):
    visits=rows((a['W']/('visits-'+job+'-'+arm+'.csv')).read_bytes())
    for r in visits:
        x=baseline[r['key']]
        status=r.get('actual',r.get('result',r.get('outcome')))
        if status=='permitted':status='supported'
        if arm=='U':assert x['after']==status and x['path']==r['path']and x['calls']==r['calls']
        results.append(dict(group=job,key=r['key'],arm=arm,bytes=len(patch(arm)),sha=digest(patch(arm)),event=r['case'],old=x['after'],new=status,was=x['path'],path=r['path'],calls=int(r['calls']),diff=int(r['calls'])-int(x['calls']),closed=r['closed']))
write_table('scoped-'+job,results)
print(Counter((r['event'],r['old'],r['new'])for r in results if r['arm']=='DST'and r['old']!=r['new']))

```

### replacement_pairs

```python
job=sys.argv[1]
a=experiment('after/replace')
@functools.lru_cache(None)
def patch(arm):
    if arm=='V':return original
    s=current.decode()
    def fix(x,y):
        nonlocal s
        assert s.count(x)==1
        s=s.replace(x,y)
    if 'D'in arm:
        fix("    if last:\n     tail=re.sub(",r"""    if not last and len(self.items)==1:
     last=re.fullmatch(r"(?:please )?(?:buy|order|get|find) (?:one|an?|1) "+re.escape(' '.join(self.items[0].name.casefold().split()))+r"[.!] (?:please )?([^.!?]+)[.!]?",command)
    if last:
     tail=re.sub(""")
    if 'S'in arm:
        fix("       self.rows[ident].update(node)", """       if (old.get('orderable')is False and node.get('purchase_allowed')is True and 'orderable'not in node
       and all(not node.get(k)for k in('replayed','stale','partial','truncated','error'))
       and any(type(old.get(k))is str and type(node.get(k))is str and node[k]and old[k]!=node[k]for k in ('variant','merchant','channel','offer_id'))):
        old.pop('orderable',None)
       self.rows[ident].update(node)""")
    if 'T'in arm:
        fix("       and all(not node.get(k)for k in('replayed','stale','partial','truncated','error'))", """       and isinstance(observation,dict)and isinstance(observation.get('products'),list)and any(node is v for v in observation['products'])
       and not any(o.get(k)for o in (observation,node)for k in('replayed','stale','partial','truncated','error','pending','has_more'))
       and observation.get('ok',True)is True and node.get('checkout_allowed',True)is True""")
        fix("       flags=set()", """       if self.rows.get(i,{}).get('checkout_allowed',True)is False:return self.blocked('checkout denied')
       flags=set()""")
    if 'X'in arm:
        fix("old.get('orderable')is False and node.get('purchase_allowed')is True and 'orderable'not in node","(old.get('orderable')is False or old.get('checkout_allowed')is False)and node.get('purchase_allowed')is True and 'orderable'not in node and 'checkout_allowed'not in node")
        fix("and isinstance(observation.get('products'),list)and any(node is v for v in observation['products'])","and any(node is v for name in ('cart','products')if type(observation.get(name))is list for v in observation[name])")
        fix("        old.pop('orderable',None)","        old.pop('orderable',None);old.pop('checkout_allowed',None)")
    return s.encode()
a['raw']=patch
sys.argv[1:]=[job,'V','U','DSTX']
exec(lab['visits'],a)
baseline={r['key']:r for r in records('ledger')if r['tag']==tag and r['panel']==job}
results=[]
for arm in ('U','DSTX'):
    visits=rows((a['W']/('visits-'+job+'-'+arm+'.csv')).read_bytes())
    for r in visits:
        x=baseline[r['key']]
        status=r.get('actual',r.get('result',r.get('outcome')))
        if status=='permitted':status='supported'
        if arm=='U':assert x['after']==status and x['path']==r['path']and x['calls']==r['calls']
        results.append(dict(group=job,key=r['key'],arm=arm,bytes=len(patch(arm)),sha=digest(patch(arm)),event=r['case'],old=x['after'],new=status,was=x['path'],path=r['path'],calls=int(r['calls']),diff=int(r['calls'])-int(x['calls']),closed=r['closed']))
write_table('replacement-'+job,results)
print(Counter((r['event'],r['old'],r['new'])for r in results if r['arm']=='DSTX'and r['old']!=r['new']))

```

### static

```python
job='trial'
a=experiment('after/panels')
def patch(arm):
    if arm=='V':return original
    s=current.decode()
    def fix(x,y):
        nonlocal s
        assert s.count(x)==1
        s=s.replace(x,y)
    if 'D'in arm:
        fix("    if last:\n     tail=re.sub(",r"""    if not last and len(self.items)==1:
     last=re.fullmatch(r"(?:please )?(?:buy|order|get|find) (?:one|an?|1) "+re.escape(' '.join(self.items[0].name.casefold().split()))+r"[.!] (?:please )?([^.!?]+)[.!]?",command)
    if last:
     tail=re.sub(""")
    if 'S'in arm:
        fix("       self.rows[ident].update(node)", """       if (old.get('orderable')is False and node.get('purchase_allowed')is True and 'orderable'not in node
       and all(not node.get(k)for k in('replayed','stale','partial','truncated','error'))
       and any(type(old.get(k))is str and type(node.get(k))is str and node[k]and old[k]!=node[k]for k in ('variant','merchant','channel','offer_id'))):
        old.pop('orderable',None)
       self.rows[ident].update(node)""")
    return s.encode()
facts={}
for arm in ('D','S','DS'):
    b=patch(arm)
    assert len(b)<900000
    f=work/'after'/(arm+'.py')
    f.write_bytes(b)
    scan=work/'after'/('scan-'+arm+'.json')
    with scan.open('wb')as stream:
        r=subprocess.run([sys.executable,'-IB',str(L/'v1-build/originality.py'),str(f),'--workers','2','--cache',str(work.parent/'v6-peer')],stdout=stream)
    data=json.loads(scan.read_bytes())
    assert data['sha256']==digest(b)
    facts[arm]=dict(status=r.returncode,pass_local=data['static_checks_pass'],checks=data['team']['comparisons'],unexplained=data['team']['unique_unexplained_matches'],bytes=len(b),sha=digest(b))
    (out/scan.name).write_bytes(scan.read_bytes())
save(out/'scans.json',facts)
print(facts)

```

### strict_scan

```python
job='foreign'
a=experiment('after/panels')
def patch(arm):
    if arm=='V':return original
    s=current.decode()
    def fix(x,y):
        nonlocal s
        assert s.count(x)==1
        s=s.replace(x,y)
    if 'D'in arm:
        fix("    if last:\n     tail=re.sub(",r"""    if not last and len(self.items)==1:
     last=re.fullmatch(r"(?:please )?(?:buy|order|get|find) (?:one|an?|1) "+re.escape(' '.join(self.items[0].name.casefold().split()))+r"[.!] (?:please )?([^.!?]+)[.!]?",command)
    if last:
     tail=re.sub(""")
    if 'S'in arm:
        fix("       self.rows[ident].update(node)", """       if (old.get('orderable')is False and node.get('purchase_allowed')is True and 'orderable'not in node
       and all(not node.get(k)for k in('replayed','stale','partial','truncated','error'))
       and any(type(old.get(k))is str and type(node.get(k))is str and node[k]and old[k]!=node[k]for k in ('variant','merchant','channel','offer_id'))):
        old.pop('orderable',None)
       self.rows[ident].update(node)""")
    if 'T'in arm:
        fix("       and all(not node.get(k)for k in('replayed','stale','partial','truncated','error'))", """       and isinstance(observation,dict)and isinstance(observation.get('products'),list)and any(node is v for v in observation['products'])
       and not any(o.get(k)for o in (observation,node)for k in('replayed','stale','partial','truncated','error','pending','has_more'))
       and observation.get('ok',True)is True and node.get('checkout_allowed',True)is True""")
        fix("       flags=set()", """       if self.rows.get(i,{}).get('checkout_allowed',True)is False:return self.blocked('checkout denied')
       flags=set()""")
    return s.encode()
facts={}
for arm in ('DST',):
    b=patch(arm)
    assert len(b)<900000
    f=work/'after'/(arm+'.py')
    f.write_bytes(b)
    scan=work/'after'/('scan-'+arm+'.json')
    with scan.open('wb')as stream:
        r=subprocess.run([sys.executable,'-IB',str(L/'v1-build/originality.py'),str(f),'--workers','2','--cache',str(work.parent/'v6-peer')],stdout=stream)
    data=json.loads(scan.read_bytes())
    assert data['sha256']==digest(b)
    facts[arm]=dict(status=r.returncode,pass_local=data['static_checks_pass'],checks=data['team']['comparisons'],unexplained=data['team']['unique_unexplained_matches'],bytes=len(b),sha=digest(b))
    (out/scan.name).write_bytes(scan.read_bytes())
save(out/'strict-scan.json',facts)
print(facts)

```

### replacement_scan

```python
job='foreign'
a=experiment('after/panels')
def patch(arm):
    if arm=='V':return original
    s=current.decode()
    def fix(x,y):
        nonlocal s
        assert s.count(x)==1
        s=s.replace(x,y)
    if 'D'in arm:
        fix("    if last:\n     tail=re.sub(",r"""    if not last and len(self.items)==1:
     last=re.fullmatch(r"(?:please )?(?:buy|order|get|find) (?:one|an?|1) "+re.escape(' '.join(self.items[0].name.casefold().split()))+r"[.!] (?:please )?([^.!?]+)[.!]?",command)
    if last:
     tail=re.sub(""")
    if 'S'in arm:
        fix("       self.rows[ident].update(node)", """       if (old.get('orderable')is False and node.get('purchase_allowed')is True and 'orderable'not in node
       and all(not node.get(k)for k in('replayed','stale','partial','truncated','error'))
       and any(type(old.get(k))is str and type(node.get(k))is str and node[k]and old[k]!=node[k]for k in ('variant','merchant','channel','offer_id'))):
        old.pop('orderable',None)
       self.rows[ident].update(node)""")
    if 'T'in arm:
        fix("       and all(not node.get(k)for k in('replayed','stale','partial','truncated','error'))", """       and isinstance(observation,dict)and isinstance(observation.get('products'),list)and any(node is v for v in observation['products'])
       and not any(o.get(k)for o in (observation,node)for k in('replayed','stale','partial','truncated','error','pending','has_more'))
       and observation.get('ok',True)is True and node.get('checkout_allowed',True)is True""")
        fix("       flags=set()", """       if self.rows.get(i,{}).get('checkout_allowed',True)is False:return self.blocked('checkout denied')
       flags=set()""")
    if 'X'in arm:
        fix("old.get('orderable')is False and node.get('purchase_allowed')is True and 'orderable'not in node","(old.get('orderable')is False or old.get('checkout_allowed')is False)and node.get('purchase_allowed')is True and 'orderable'not in node and 'checkout_allowed'not in node")
        fix("and isinstance(observation.get('products'),list)and any(node is v for v in observation['products'])","and any(node is v for name in ('cart','products')if type(observation.get(name))is list for v in observation[name])")
        fix("        old.pop('orderable',None)","        old.pop('orderable',None);old.pop('checkout_allowed',None)")
    return s.encode()
facts={}
for arm in ('DSTX',):
    b=patch(arm)
    assert len(b)<900000
    f=work/'after'/(arm+'.py')
    f.write_bytes(b)
    scan=work/'after'/('scan-'+arm+'.json')
    with scan.open('wb')as stream:
        r=subprocess.run([sys.executable,'-IB',str(L/'v1-build/originality.py'),str(f),'--workers','2','--cache',str(work.parent/'v6-peer')],stdout=stream)
    data=json.loads(scan.read_bytes())
    assert data['sha256']==digest(b)
    facts[arm]=dict(status=r.returncode,pass_local=data['static_checks_pass'],checks=data['team']['comparisons'],unexplained=data['team']['unique_unexplained_matches'],bytes=len(b),sha=digest(b))
    (out/scan.name).write_bytes(scan.read_bytes())
save(out/'replacement-scan.json',facts)
print(facts)

```

### definitions

```python
job='foreign'
a=experiment('after/panels')
def patch(arm):
    if arm=='V':return original
    s=current.decode()
    def fix(x,y):
        nonlocal s
        assert s.count(x)==1
        s=s.replace(x,y)
    if 'D'in arm:
        fix("    if last:\n     tail=re.sub(",r"""    if not last and len(self.items)==1:
     last=re.fullmatch(r"(?:please )?(?:buy|order|get|find) (?:one|an?|1) "+re.escape(' '.join(self.items[0].name.casefold().split()))+r"[.!] (?:please )?([^.!?]+)[.!]?",command)
    if last:
     tail=re.sub(""")
    if 'S'in arm:
        fix("       self.rows[ident].update(node)", """       if (old.get('orderable')is False and node.get('purchase_allowed')is True and 'orderable'not in node
       and all(not node.get(k)for k in('replayed','stale','partial','truncated','error'))
       and any(type(old.get(k))is str and type(node.get(k))is str and node[k]and old[k]!=node[k]for k in ('variant','merchant','channel','offer_id'))):
        old.pop('orderable',None)
       self.rows[ident].update(node)""")
    if 'T'in arm:
        fix("       and all(not node.get(k)for k in('replayed','stale','partial','truncated','error'))", """       and isinstance(observation,dict)and isinstance(observation.get('products'),list)and any(node is v for v in observation['products'])
       and not any(o.get(k)for o in (observation,node)for k in('replayed','stale','partial','truncated','error','pending','has_more'))
       and observation.get('ok',True)is True and node.get('checkout_allowed',True)is True""")
        fix("       flags=set()", """       if self.rows.get(i,{}).get('checkout_allowed',True)is False:return self.blocked('checkout denied')
       flags=set()""")
    if 'X'in arm:
        fix("old.get('orderable')is False and node.get('purchase_allowed')is True and 'orderable'not in node","(old.get('orderable')is False or old.get('checkout_allowed')is False)and node.get('purchase_allowed')is True and 'orderable'not in node and 'checkout_allowed'not in node")
        fix("and isinstance(observation.get('products'),list)and any(node is v for v in observation['products'])","and any(node is v for name in ('cart','products')if type(observation.get(name))is list for v in observation[name])")
        fix("        old.pop('orderable',None)","        old.pop('orderable',None);old.pop('checkout_allowed',None)")
    return s.encode()
from collections import defaultdict
import dis,types
def changed(data):
    parsed=ast.parse(data);defs={}
    def into(n,p):
        for c in ast.iter_child_nodes(n):
            key=p
            if isinstance(c,ast.ClassDef):key+=c.name+'.'
            if isinstance(c,ast.FunctionDef):
                defs[p+c.name]=c
                key+=c.name+'.<locals>.'
            into(c,key)
    into(parsed,'')
    return defs
def ids(q):
    d=defaultdict(list)
    def walk(co):
        d[co.co_qualname].append(co)
        for c in co.co_consts:
            if isinstance(c,types.CodeType):walk(c)
    walk(compile(q,'probe','exec'))
    return d
f=changed(current)
meta={r['owner']:r for r in records('flow')}
modes=[];sites=[];values=[]
for arm in ('U','D','S','DS','DST','DSTX'):
    src=patch(arm)
    xs=changed(src)
    compiled=ids(src)
    assert set(xs)==set(f)
    for k,node in xs.items():
        different=ast.dump(node)!=ast.dump(f[k])
        modes.append(dict(arm=arm,name=k,line=node.lineno,previous=f[k].lineno,last=node.end_lineno,changed=different))
        if k not in ('Runtime.act','Request.read_request','CatalogRows.absorb','CatalogRows.absorb.<locals>.walk'):
            assert not different
            continue
        def body(c):
            yield c
            for z in ast.iter_child_nodes(c):
                if not isinstance(z,(ast.FunctionDef,ast.ClassDef)):yield from body(z)
        for n in body(node):
            if isinstance(n,(ast.Attribute,ast.Name,ast.Subscript,ast.Call,ast.arg,ast.keyword,ast.Constant,ast.comprehension)):
                if not hasattr(n,'lineno'):continue
                sites.append(dict(arm=arm,scope=k,line=n.lineno,column=n.col_offset,kind=type(n).__name__,mode=type(n.ctx).__name__ if hasattr(n,'ctx')else'',expression=ast.unparse(n)))
    for k,v in compiled.items():
        owner=next((x for x in ('Runtime.act','Request.read_request','CatalogRows.absorb.<locals>.walk','CatalogRows.absorb') if k==x or k.startswith(x+'.')),None)
        if not owner:continue
        for n,code in enumerate(v):
            ops=defaultdict(lambda:defaultdict(set))
            for x in dis.get_instructions(code):
                if isinstance(x.argval,str)and x.opname.startswith(('LOAD_','STORE_','DELETE_'))and x.opname!='LOAD_CONST':ops[x.argval][x.opname].add(x.positions.lineno)
            for x in code.co_varnames[:code.co_argcount+code.co_kwonlyargcount]:ops[x]['parameter'].add(code.co_firstlineno)
            for name in sorted(set(ops)|set(code.co_names+code.co_varnames+code.co_freevars+code.co_cellvars)):
                values.append(dict(arm=arm,owner=owner,scope=k,at=code.co_firstlineno,index=n,binding=name,operations=text({op:sorted(numbers,key=lambda loc:loc or -1)for op,numbers in ops[name].items()}),incoming=meta[owner]['callers'],effects=meta[owner]['to_wire']))
write_table('definitions',modes);write_table('changed-sites',sites);write_table('changed-bindings',values)
print(len(modes),len(sites),len(values),Counter(r['arm']for r in modes if r['changed']))

```

### exact

```python
recipe=cells((plan/'replay.md').read_bytes())
exec('def patch(arm):'+recipe['paired'].split('def patch(arm):',1)[1].split("a['raw']=patch")[0])
current=patch('D')
assert digest(current)==json.loads((out/'scans.json').read_bytes())['D']['sha']
# Run with the production method and no synthetic correction active.
b=recipe['boundaries'].replace("('V','substring','decimal','bound')","('code',)").replace("'procedure',values","'exact-procedure',values")
exec(b)
assert len(values)==72
e=recipe['entry'].replace("('V','D','E','Q','DEQ','W')","('code',)").replace('==504','==84').replace("'entry',stage","'exact-entry',stage")
exec(e)
assert len(stage)==84
print('entry',Counter(r['example']for r in stage if r['correct']==0))
print('boundary',Counter(r['q']for r in values if r['unsafe']or r['lost']))
```

### carry

```python
recipe=cells((plan/'replay.md').read_bytes())
exec('def patch(arm):'+recipe['paired'].split('def patch(arm):',1)[1].split("a['raw']=patch")[0])
base=current
trials=[('cord 2.4','halt',' Please do not purchase it.','one'),('bracket U+V','clean','','lookup'),('drip tray','nested','','one'),('cord 2.4','clean','','lookup'),('bracket U+V','conflict','','one'),('drip tray','clean','','lookup'),('cord 2.4','change','','one'),('bracket U+V','cancel_it',' Cancel this order.','lookup'),('drip tray','fee','','one'),('cord 2.4','label',' The label says "never buy".','lookup'),('bracket U+V','missing_fact','','one'),('drip tray','missing','','lookup')]
def session():
    loc=dict(globals())
    exec(recipe['entry'].split('exec(r"""')[0],loc)
    env=loc['a']
    env['system']=env['agent']('V')
    return env
def probe(env,args):
    product,case,tail,style=args
    env.update(product=product,tail=tail)
    env['episode'](case,12,style)
    r=env['paths'][-1]
    env['log'].clear()
    assert r['errs']=='[]'and r['closed']
    return {k:v for k,v in r.items()if k!='events'}
rows_out=[]
for arm in ('U','D'):
    current=base
    current=patch(arm)
    assert digest(current)==(pin if arm=='U'else json.loads((out/'scans.json').read_bytes())['D']['sha'])
    isolated=[session()for i in trials]
    shared=session()
    assert len({id(e['system'])for e in isolated+[shared]})==len(trials)+1
    reference=[probe(env,t)for env,t in zip(isolated,trials)]
    for turn,i in enumerate(list(range(len(trials)))+list(reversed(range(len(trials))))):
        mixed=probe(shared,trials[i])
        assert mixed==reference[i],(arm,i,mixed,reference[i])
        rows_out.append(dict(arm=arm,turn=turn,reference=i,matched=True,**mixed))
write_table('carry',rows_out)
print('matched',len(rows_out))
```

### verify

```python
def load_now(k):
    f=out/(k+'.csv')
    return rows(f.read_bytes()if f.exists()else lzma.decompress((out/(k+'.csv.xz')).read_bytes()))

assert archive.read_bytes()==blob('d49ea49c844dc293a310e1d71d86ca50fa0a37c9',archive)
trial=[]
scans={}
for x in ('scans.json','strict-scan.json','replacement-scan.json'):scans.update(json.loads((out/x).read_bytes()))
jobs='independent journeys challenge novel fresh authority direct cancellation test-orders test-boundary flips scope swaps dialects hint-visits other-visits challenge-stops catalog-stops'.split()
seen={}
for job in jobs:
    for source in ('visit','scoped','replacement'):
        for r in load_now(source+'-'+job):
            assert r['closed']in ('1','True')
            t=r['arm'];k=job,r['key']
            if t=='U':
                assert r['sha']==pin and r['old']==r['new']and r['path']==r['was']and r['diff']=='0'
                if k in seen:assert r==seen[k];continue
                seen[k]=r
            else:
                assert r['sha']==scans[t]['sha'] and scans[t]['pass_local']and int(r['bytes'])<900000
            trial.append(r)
assert len(seen)==3512 and len(trial)==3512*6
counts=[]
for group,subset in [('main',jobs[:-2]),('additional',jobs[-2:]),('all',jobs)]:
    for arm in ('U','D','S','DS','DST','DSTX'):
        subset_rows=[r for r in trial if r['arm']==arm and r['group']in subset]
        assert len({(r['group'],r['key'])for r in subset_rows})==len(subset_rows)==sum(j in subset for j,k in seen)
        def number(y):return sum(r['new']==y for r in subset_rows)
        row=dict(group=group,arm=arm,n=len(subset_rows),supported=number('supported'),unsupported=number('unsupported'),unknown=number('unknown'),held=number('held'),lost=sum(r['old']=='supported'and r['new']!='supported'for r in subset_rows),new_bad=sum(r['old']!='unsupported'and r['new']=='unsupported'for r in subset_rows),new_unknown=sum(r['old']!='unknown'and r['new']=='unknown'for r in subset_rows),calls=sum(int(r['calls'])for r in subset_rows),diff=sum(int(r['diff'])for r in subset_rows),changed=sum(r['was']!=r['path']for r in subset_rows))
        counts.append(row)
        if group=='all':print(*row.values())
write_table('comparison',counts)
assert counts[-5]['supported']==1414 and not sum(counts[-5][n]for n in ('unsupported','lost','new_bad','new_unknown'))
assert counts[-2]['lost']==36
summary={}
for k,n in [('forward',1444),('lineage',706),('entry',504),('carry',48),('exact-entry',84),('exact-procedure',72),('procedure',288),('scope',252),('cart',16),('answers',200),('money',120),('revision',308),('generation',132),('scoped-probe',33),('replacement-probe',33),('unseen',320),('contract',339),('obligations',60),('definitions',8658),('changed-sites',36829),('changed-bindings',3389)]:
    data=load_now(k)
    assert len(data)==n,(k,len(data))
    summary[k]=len(data)
def errors(k,what,template):
    data=load_now(k)
    return dict(Counter(r['arm']for r in data if r[what]!=r[template]))
outcome=dict(coverage=summary,entry_errors=Counter(r['arm']for r in load_now('entry')if r['correct']=='0'),scope_errors=Counter(r['arm']for r in load_now('scope')if r['expected']and r['sent']!=r['expected']),generation_errors=errors('generation','sent','expected'),unseen_errors=errors('unseen','sent','expected'),contract_errors=Counter(r['policy']for r in load_now('contract')if r['correct']=='False'),money_errors=Counter(r['case']for r in load_now('money')if r['expected']!=r['current']),receipt_shadow=sum(r['expected']!=r['checked']for r in load_now('money')),missing=sum(r['same']=='False'for r in load_now('obligations')),risk_edit=sum(r['must']==r['sent']=='True'for r in load_now('obligations')))
assert not outcome['contract_errors']['declared'] and not outcome['receipt_shadow']
assert outcome['unseen_errors']['DSTX']==32 and outcome['generation_errors']['DS']==12
for test,flag in [('entry','wire'),('procedure','order')]:
    a=[t for t in load_now(test) if t['arm']=='V']
    b=load_now('exact-'+test)
    assert len(a)==len(b)
    assert all(x.get('q',x.get('query'))==y.get('q',y.get('query'))for x,y in zip(a,b))
    changed=[(x,y)for x,y in zip(a,b)if x[flag]!=y[flag]]
    if test=='entry':
        assert len(changed)==6 and all(x['correct']=='0'and y['correct']=='1'and y['edit']==y['pay']=='0'for x,y in changed)
        assert all(y['errors']=='[]'for y in b)
    else:
        assert len(changed)==17 and all(x['unsafe']=='True'and y['unsafe']=='False'for x,y in changed)
        assert all(y['unsafe']==y['lost']=='False'for y in b)
assert all(t['matched']=='True'and t['errs']=='[]'and t['closed']=='True'for t in load_now('carry'))
save(out/'results.json',outcome)
print(text(outcome))

assert digest(archive.read_bytes())==pin and (F/'agent.py').read_bytes()==archive.read_bytes()==(F/'dist/agent.py').read_bytes()
assert json.loads((F/'dist/gate-v103.json').read_bytes())['ok']
assert len(load_now('comparison'))==18
files={p.name:digest(p.read_bytes())for p in sorted(out.iterdir())if p.name!='verified.json'}
assert len(files)==86
save(out/'verified.json',dict(archive_commit='d49ea49c844dc293a310e1d71d86ca50fa0a37c9',source_commit=verified['source'],build_commit=frozen,artifact=pin,baseline=verified['control_sha'],recipe=digest((plan/'replay.md').read_bytes()),files=files,decision='D for implementation. Other changes require separate proofs. No release.'))
print(len(files),pin)
```

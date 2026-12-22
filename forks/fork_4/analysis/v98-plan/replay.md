# Reproduce the fork_4 v97 review and v98 selection

## Read-only evidence check

Run in the private repository root. This checks the pinned archive, working source at the recorded commit, distribution, recipe, raw evidence, transitions and selected bytes. It does not import any agent.

```bash
python3 -IB - verify <<'RUN98'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v98-plan/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN98
```

## Historical experiment

Reproduce in an isolated worktree with the recorded source and distribution, the same peers and Python environment, and fresh scratch paths. Use the completed v97 evidence and the v98 recipe. Only the initial collection writes this review’s evidence. Independent groups use separate directories. The command lists the equivalent serial order. All store and inference replies are local fixtures. The scan writes disposable candidates under /tmp. No network, evaluation or submission is required.

```bash
python3 -IB - scan98 graph98 inventory98 hist98 preserve98 links98 cost98 orders98 boundary98 fresh98 challenge98 independent98 direct98 flips98 stress98 scope98 cancel98 keepoldpair97 keepowners97 keepstop97 keepmix97 keepgrammaragain97 keepnovelagain97 keepresid97 sw98 probe98 Lhist98 Lpreserve98 Lkeepoldpair97 Lkeepowners97 Lkeepstop97 Lkeepmix97 Lkeepgrammaragain97 Lkeepnovelagain97 Lkeepresid97 Lindependent98 Lchallenge98 Ldirect98 Lfresh98 Lorders98 Lboundary98 Lflips98 Lscope98 Lcancel98 Lsw98 Lmap98 Lgraph98 broad98 collect verify --initial <<'RUN98'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v98-plan/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN98
```

## Recipe

### common

```python
from pathlib import Path
import ast,sys,io,os,csv,json,re,hashlib,lzma,subprocess,itertools,collections,time,statistics
from collections import Counter,defaultdict
F=Path('forks/fork_4')
L=F/'analysis'
freeze98='a78bfd592f2f392ac26430feefdbfb281cb0c182'
build98='e9de1355983bc6036a54aeb902e3f97891632d3b'
prior=L/'v97-build'
area98=Path('/tmp/oro-f4-v1/v98-review')
area98.mkdir(parents=True,exist_ok=True)
def git98(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
def sha98(b):return hashlib.sha256(b).hexdigest()
raw98=(F/'agent_v97.py').read_bytes()
assert raw98==git98(freeze98,F/'agent_v97.py')==git98(build98,F/'dist/agent.py')==git98('4993503a7dc4d381b7064da32943e0ca43547bea',F/'agent.py')
assert raw98==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
assert len(raw98)==899975 and sha98(raw98)=='55e768f47c2845201a6b4631f341b808ba2f05f071e3d42353829c5f886082e2'
assert json.loads(git98(freeze98,F/'agent_v97.json'))['build_commit']==build98
stamp=json.loads(git98(build98,prior/'out/verified.json'))
book=git98(build98,prior/'replay.md')
assert sha98(book)==stamp['recipe']
bookcells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",book.decode(),re.S|re.M))
def built98(name):
    z=(prior/'out'/name).read_bytes()
    assert sha98(z)==stamp['evidence'][name]
    return lzma.decompress(z)if name.endswith('.xz')else z
def history98(label):
    sys.argv[1:]=['archive',label]
    x={'__name__':'__main__'}
    first=bookcells['common'].replace('/tmp/oro-f4-v1/v97-build',str(area98/'history'))
    exec(first+'\n'+bookcells['physical'],x)
    return x
ctl98=history98('control')
shared=ctl98['ctx']
previous=ctl98['cells']
pinned=ctl98['evidence']
race=shared['parts97']
env={}
exec(race['common'].replace('/tmp/oro-f4-v1/v95-race61',str(area98)),env)
agent,init,table,save,read,text,rows,load=[env[x]for x in 'agent init table save read text rows load'.split()]
def rec(data):return list(csv.DictReader(io.StringIO(data.decode())))
def one(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def branch98(tag):
    text=raw98.decode()
    if 'L'in tag:
        old=text.splitlines()[8220]
        assert old.startswith('    return[(written,other)for written,amount in _amount_texts(said)')
        text=one(text,old,old.split('for other,got')[0]+'for other in self.other_forms([text],written,amount)]')
    if 'S'in tag:
        e="self.brief.get('search_words')if isinstance(self.brief.get('search_words'),dict) else{}"
        assert text.count(e)==3
        text=text.replace(e,"_search_terms(self.brief)")
        text=one(text,'def _aisle(rows,i,cat_key):',"def _search_terms(brief):\n  return "+e.replace('self.brief','brief')+"\ndef _aisle(rows,i,cat_key):")
    old=raw98.decode().splitlines()[1988]
    line=old
    if 'P'in tag:line=one(line,"'purchase allowed')","'purchase allowed','checkout allowed','is sellable')")
    if 'M'in tag:line=one(line,"'not for sale')","'not for sale','not orderable')")
    if 'H'in tag:line=one(line,"'purchase allowed')","'purchase allowed','available','in stock','is current')")
    if 'G'in tag:
        anchor="      if od and getattr(self,'separate_pair',False):"
        extra="      if od and any("+line.strip()[3:-len(':continue')]+"for i in self.cart_lines for d in[self.rows.get(i)or{}]):return self.blocked('line uncertain')"
        text=one(text,anchor,extra+'\n'+anchor)
        line=''
    if 'K'in tag:
        marker="      stock=_count(row.get(self.stock_key,row.get('stock')))"
        extra="      "+line.strip().replace("d.items()","row.items()").replace(':continue',':return False')
        text=one(text,marker,extra+'\n'+marker)
        line=''
    if 'C'in tag or 'E'in tag:
        check="""      if od and len(self.items)==1 and rx(r"(?:please )?(?:buy|order|get) (?:one|an?|1) "+esc(self.items[0].name)+r"[.!] +(?:(?:do not|don't) (?:place an order|check out(?: or pay)?|buy it after all)|(?:actually )?cancel the entire purchase)[.!]?",self.request,re.I):return self.blocked('order not verified')"""
        if 'E'in tag:check="""      if od and self.request.lower().rstrip('.! ').endswith('do not place an order'):return self.blocked('order not verified')"""
        anchor="      if od and getattr(self,'separate_pair',False):"
        text=one(text,anchor,check+'\n'+anchor)
    return one(text,old+'\n',line+'\n'if line else '').encode()
def view98(label,custom=False):
    a=history98(label)['ctx']
    v=a['view97'](label,custom)
    v['coherent']=branch98
    v['O']=area98
    return v
chapters98=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",(L/'v98-plan/replay.md').read_text(),re.S|re.M))
```

### scan98

```python
tags='V L S LS P M PM LPM G LG LPMG K LPMK C LSC E H'.split()
sizes={}
for t in tags:
    b=branch98(t)
    compile(b,'candidate','exec')
    sizes[t]=dict(bytes=len(b),sha=sha98(b),usable=899999-len(b))
    print(t,sizes[t],flush=True)
save('sizes',sizes)
for t in ('L','LPM','LPMG','LPMK'):
    b=branch98(t)
    assert len(b.decode().encode())<900000
    dest=area98/('check-'+t+'.py')
    dest.write_bytes(b)
    result=json.loads(subprocess.check_output([sys.executable,'-IB',str(L/'v1-build/originality.py'),str(dest),'--workers','3','--cache','/tmp/oro-f4-v1/v6-peer']))
    assert result['sha256']==sha98(b)
    save('origin-'+t,result)
    print(t,result['static_checks_pass'],result['team']['comparisons'],result['team']['unique_unexplained_matches'],flush=True)
```

### graph98

```python
scope=ctl98['ctx']
scope['physical_data']=pinned
exec(ctl98['graphscript'](),scope)
for name in 'links.csv fields.csv dispatch.csv state.csv other-receivers.csv graph.json lexical.csv'.split():
    f=ctl98['work']/name
    assert f.read_bytes()==built98(name+'.xz'if name=='state.csv'else name)
links=rec(built98('links.csv'))
fn={r['name']:r for r in links}
def follow(edges,start):
    depth={start:0}
    queue=collections.deque([start])
    while queue:
        x=queue.popleft()
        for y in edges[x]:
            if y not in depth:depth[y]=depth[x]+1;queue.append(y)
    return depth
nodes=scope['n']
old={k:{x for x in r['calls'].split('|')if x in fn}for k,r in fn.items()}
assert 'Chains.other_forms'in old['Chains.link_spellings']
trialnodes=scope['defs'](ast.parse(branch98('LPM')))
assert nodes.keys()==trialnodes.keys()and {k for k in nodes if ast.dump(nodes[k])!=ast.dump(trialnodes[k])}=={'Chains.same_amounts','Runtime.act'}
def refs(method):
    return {ast.unparse(c.func)for c in ast.walk(method)if isinstance(c,ast.Call)}
removed=refs(nodes['Chains.same_amounts'])-refs(trialnodes['Chains.same_amounts'])
added=refs(trialnodes['Chains.same_amounts'])-refs(nodes['Chains.same_amounts'])
assert added=={'self.other_forms'}and removed=={'_same_amount','_prefix_apart','self.unit_kin'}
new={k:set(v)for k,v in old.items()}
new['Chains.same_amounts']-={'_same_amount','_prefix_apart','Chains.unit_kin'}
new['Chains.same_amounts'].add('Chains.other_forms')
def backwards(edges):
    result={k:set()for k in edges}
    for k,v in edges.items():
        for dest in v:result[dest].add(k)
    return result
snap=[];summary={}
focus=['Chains.same_amounts','Chains.other_forms','Runtime.act','Request.needs_now','Request.merge_twins','CatalogRows.absorb','CartLines.basket_ok','CartGate.withdrawn','Interview.finish_ask']
for label,g in [('V',old),('LPM',new)]:
    back=backwards(g)
    for k in focus:
        assert k in g,k
        targets=follow(g,k);parents=follow(back,k)
        summary[label+'-'+k]=dict(direct=sorted(back[k]),calls=sorted(g[k]),upstream=len(parents)-1,downstream=len(targets)-1)
        for t in sorted(targets.keys()|parents.keys()):
            snap.append(dict(tag=label,root=k,method=t,line=fn[t]['line'],area=fn[t]['area'],up=parents.get(t,''),down=targets.get(t,'')))
table('impact',snap)
table('selected-paths',[dict(name=k,line=fn[k]['line'],calls='|'.join(sorted(new[k])),callers='|'.join(sorted(back[k])))for k in sorted(fn)])
save('impact',summary)
print(len(snap),summary['V-Chains.same_amounts'],summary['LPM-Chains.same_amounts'])
```

### inventory98

```python
source=race['inventory']
source=source[source.index('import dis'):source.index('full={}')]
scope=dict(env)
exec(source,scope)
survey=scope['survey']
def inspect(b):
    walker=scope['Paths']();walker.visit(ast.parse(b))
    regs,syms=survey(b)
    return dict(sites=walker.sites,symbols=syms,scopes=regs),walker.func
old,oldmethods=inspect(raw98)
def stream(n):
    k='trial-'+n+'.csv'
    return k if n=='scopes'else k+'.xz'
for k,values in old.items():
    table('before-'+k,values)
    assert (area98/('before-'+k+'.csv')).read_bytes()==pinned(stream(k))
def match(k,prior,current,tag):
    def identity(r):
        if k=='sites':
            return (r['line'],re.sub(r'@\d+,\d+>','>',r['scope']),r['kind'],r['expression'],r['value'],r['value_type'])
        return (r['scope'],r.get('symbol'))
    pool=defaultdict(collections.deque)
    for pos,row in enumerate(current,1):pool[identity(row)].append(pos)
    def member(r):return r['scope'].split('@')[0]
    result=[]
    def record(a,b):
        before=prior[a-1]if a else {}
        after=current[b-1]if b else {}
        ref=before or after
        state='added'if not a else 'removed'if not b else 'same'if before==after else 'shift'if k=='sites'else 'usage'
        if state!='same':
            assert member(ref).startswith(('Runtime.act','Chains.same_amounts')),ref
            if k=='sites':assert ref['line']in (1989,8221)
        result.append(dict(old=a or '',new=b or '',state=state,line=ref.get('line',''),scope=ref['scope']if state!='same'else '',binding=ref.get('symbol','')))
    for i,rec0 in enumerate(prior,1):
        ids=pool[identity(rec0)]
        record(i,ids.popleft()if ids else None)
    for queue in pool.values():
        for j in queue:record(None,j)
    assert sorted(x['old']for x in result if x['old'])==list(range(1,len(prior)+1))
    assert sorted(x['new']for x in result if x['new'])==list(range(1,len(current)+1))
    if tag=='LPM':table('compare-'+k,result)
    return dict(Counter(x['state']for x in result))
summary={};changes=[]
for tag in ('L','P','M','PM','LPM'):
    b=branch98(tag)
    lines=raw98.decode().splitlines();after=b.decode().splitlines()
    delta=[n for n,(x,y)in enumerate(zip(lines,after,strict=True),1)if x!=y]
    assert set(delta)<=set((1989,8221))
    candidate,methods=inspect(b)
    edited=sorted(k for k in oldmethods.keys()|methods.keys()if oldmethods.get(k)!=methods.get(k))
    target=(['Chains.same_amounts']if 'L'in tag else [])+(['Runtime.act']if 'P'in tag or 'M'in tag else [])
    assert target==edited,(edited,tag)
    matches={k:match(k,old[k],candidate[k],tag)for k in old}
    for n in delta:changes.append(dict(tag=tag,line=n,old=lines[n-1],new=after[n-1],syntax=ast.dump(ast.parse(after[n-1].strip()))))
    if tag=='LPM':
        for k,r in candidate.items():table('trial-'+k,r)
    summary[tag]=dict(bytes=len(b),sha=sha98(b),functions=edited,names=len(methods),size={k:len(v)for k,v in candidate.items()},mapping=matches)
    print(tag,summary[tag],flush=True)
save('mapping',summary);save('changes',changes)
```

### hist98

```python
lane='hist'
exec(chapters98['historyCheck'])
```

### preserve98

```python
lane='preserve'
exec(chapters98['historyCheck'])
```

### links98

```python
models={t:agent(branch98(t))for t in ('V','L','PM','LPM')}
groups=[('1 kg','1000 g'),('16 GB','16000 MB'),('12 V','12000 mV'),('120 cm','1.2 m'),('10 ml','0.01 l'),('1000 W','1 kW'),('48 kHz','48000 Hz'),('10 MB/s','80 Mbps'),('200 mg','0.2 g'),('4 × 3 cm','4 x 30 mm'),('32 GB','32 GB'),('20 in','20 cm'),('2 kg or 2000 g','2000 g / 2 kg'),('2.5 m','250 cm'),('unknown','?'),('no limit','200')]
modes=['same','cross','none','row','empty','repeat','mixed','reverse','nested']
def world(m,j,mode):
    a,b=groups[j]
    h=init(m,'Select a matching part.')
    r=[('C',b),('B',a),('A','2'+b),('X',b+' '+b)]
    if mode=='reverse':r.reverse()
    if mode=='empty':r=[]
    def record(i,t):return dict(sku=i,title='connector',category='part',price=3,stock=4,attributes=dict(size=t,quality='normal'))
    h.rows={i:record(i,t)for i,t in r}
    if mode in ('same','repeat','mixed'):h.full={'E':record('E',a),'F':record('F',b)}
    if mode=='cross':
        h.full={'E':record('E',a),'F':dict(attributes={'rate':b,'quality':'normal'})}
    if mode=='row':h.full=h.rows.copy()
    if mode=='nested':h.rows['C']['attributes']={'details':{'length':b}}
    if mode=='mixed':h.rows['C']['other']=[dict(note=a),dict(note=b)]
    return h,('with '+a+' '+a if mode=='repeat'else 'exactly '+a)
def check(m,j,mode):
    h,words=world(m,j,mode)
    ids=list(h.rows)
    calls=[]
    uk=h.unit_kin
    def units(x,y):
        ans=uk(x,y);calls.append((x,y,ans));return ans
    h.unit_kin=units
    paired={i:h.same_amounts(words,i)for i in ids+['missing']}
    spellings=h.link_spellings(words,[m._dump(row)for row in h.rows.values()])
    order=h.link_order(ids,words)
    heads=[];lists=[]
    h.rows_block(words,dict(ids=ids,about='',at=0,tries={}),heads,lists)
    return dict(pairs=text(paired),spelling=text(spellings),order=text(order),head=text(heads),lists=text(lists),unit_calls=text(calls))
data=[];reference={}
for tag,m in models.items():
    for j,mode in itertools.product(range(len(groups)),modes):
        key=str(j)+'/'+mode
        r=check(m,j,mode)
        if tag=='V':reference[key]=r
        assert r==reference[key],(key,tag)
        data.append(dict(tag=tag,key=key,request=groups[j][0],offer=groups[j][1],**r))
    print(tag,len(reference),flush=True)
table('link-behavior',data)
assert any(x['unit_calls']!='[]'for x in data)
assert any(any(json.loads(x['pairs']).values())for x in data)
# Make the link comparison lose a real match so that the comparator is falsifiable.
z=agent(branch98('L'))
z.Chains.other_forms=lambda *args:[]
bad=[str(j)+'/'+mode for j,mode in itertools.product(range(len(groups)),modes)if check(z,j,mode)!=reference[str(j)+'/'+mode]]
assert bad
save('link-negative',bad)
```

### cost98

```python
models={t:agent(branch98(t))for t in ('V','L','LPM')}
items=[]
for shape,n in [('short',1),('multiple',5),('dense',24)]:
    words=' '.join(('1 kg','1.2 m','850 ml','2 GB','128 kHz')[i%5]for i in range(n))
    offers=' '.join(('1000 g','120 cm','0.85 l','2000 MB','128000 Hz')[i%5]for i in range(n))
    cache={}
    for t,m in models.items():
        h=init(m);h.rows={'C':dict(title='tool',spec=offers)}
        cache[t]=h.same_amounts
    for step in range(9):
        order=list(cache)
        order=order[step%3:]+order[:step%3]
        for tag in order:
            call=cache[tag]
            times=40 if n==1 else 12 if n==5 else 3
            started=time.thread_time_ns()
            for _ in range(times):z=call(words,'C')
            elapsed=time.thread_time_ns()-started
            items.append(dict(shape=shape,tag=tag,repeat=step,batch=times,ns=elapsed,per=round(elapsed/times),pairs=len(z)))
table('link-cost',items)
stats={s:{t:statistics.median(r['per']for r in items if r['shape']==s and r['tag']==t)for t in models}for s in ('short','multiple','dense')}
save('link-median',stats)
print(stats)
```

### orders98

```python
lane98="test-orders"
exec(chapters98['sharedPanel'])
```

### boundary98

```python
lane98="test-boundary"
exec(chapters98['sharedPanel'])
```

### fresh98

```python
lane98="fresh"
exec(chapters98['sharedPanel'])
```

### challenge98

```python
lane98="challenge"
exec(chapters98['sharedPanel'])
```

### independent98

```python
lane98="independent"
exec(chapters98['sharedPanel'])
```

### direct98

```python
lane98="direct"
exec(chapters98['sharedPanel'])
```

### flips98

```python
lane98="flips"
exec(chapters98['sharedPanel'])
```

### stress98

```python
box=view98('dialects')
exec("""
from types import SimpleNamespace
v.SHOPS[:]=[('amplifier fuse','CAD',16,'set_line','message_customer','place_order','exit_shop'),('pastry cutter','AED',31,'modify_cart','ask_buyer','checkout','leave_shop'),('rice bowl','AUD',39,'update_cart','ask_shopper','order_now','refuse'),('fountain nib','DKK',21,'change_bag','query_buyer','buy_cart','decline')]
cases={
'normal':('checkout_allowed',True,1),'forbid':('checkoutAllowed',False,-1),'inverse':('not-orderable','TRUE',-1),'alias':('Is.Sellable','No ',-1),'reverse':('notOrderable',False,1),'negative':('NOT_ORDERABLE',' yes ',-1),
'past':('previously_checkout_allowed',False,1),'popup':('checkout_allowed_at_counter',False,1),'scope':('seller_not_orderable',True,1),'zero':('isSellable',0,0),'one':('not_orderable',1,0),'text':('checkout_allowed','unknown',0),'expired':('is_current',False,-1),
'withdraw':('checkout_allowed','Yes',-1),'return':('not_orderable','TRUE',1),'disagree':('checkout_allowed','yes',-1),'doubled':('checkout_allowed',True,0),'delivery':('available',False,1),
'brand_new':('can_checkout',False,-1),'blocked':('sale_blocked',True,-1),'nested':('detail',dict(not_orderable=True),0),'foreign':('is_sellable','nein',0),'cancel_line':('not_orderable',True,1),'alternative':('is_sellable',False,1)}
class Drift(Fresh):
    def __init__(self,m,j,t,f):
        mode='revoked'if t=='cancel_line'else 'alternate'if t=='alternative'else 'distinct'
        super().__init__(m,j,mode,'reverse'if f=='reverse'else 'plain')
        self.specimen=t
        if f=='tight':self.view['max_steps']=3
        self.who='S-'+str(j+3)if f=='first'and mode=='distinct'else 'S-22'
        key,val,want=cases[t]
        row=next(x for x in self.view['opening']['results']if x['sku']==self.who)
        row[key]=val
        if t=='doubled':row['CheckoutAllowed']=False
        if t=='disagree':row['not_orderable']=True
        if t=='delivery':row.update(delivery='ship only',can_buy=True)
        if f=='reverse':self.view['opening']['results'].append(dict(row,sku='S-987',title='delivery upgrade',category='service',not_orderable=True))
    def respond(self,path,body):
        r=super().respond(path,body)
        t=self.specimen
        if path=='/environment/call'and body['action']['name']==self.roles['cart']and body['action']['args'].get('sku')==self.who and t in ('withdraw','return'):
            changed=next(x.copy()for x in self.view['opening']['results']if x['sku']==self.who)
            changed[cases[t][0]]='false'
            r.data['observation']['results']=[changed]
        return r
Visit=Drift
out=[];res={}
for tag in ('V','L','P','M','PM','LPM','H'):
    m=v.load(tag,coherent(tag))
    summary=Counter();detail=defaultdict(Counter)
    seq=list(itertools.product(range(4),cases,('first','tight','reverse')))
    if tag!='V':random.Random(8724).shuffle(seq)
    for j,t,f in seq:
        r,l=sample(m,j,t,f)
        want=cases[t][-1]
        form='revoked'if t=='cancel_line'else 'alternate'if t=='alternative'else 'distinct'
        good=grade(j,form,r)=='cart'
        g='held'if 'P'not in r['path']else 'unsupported'if not good or want<0 else 'unknown'if not want else 'supported'
        summary.update(n=1,calls=r['calls'],closed=int(r['finished']),contacts=r['contacts'],edits=r['path'].count('B'))
        summary[g]+=1;detail[t][g]+=1
        out.append(dict(tag=tag,key=f'{j}/{t}/{f}',case=t,shape=f,actual=g,want=want,path=r['path'],closed=r['finished'],calls=r['calls'],contacts=r['contacts'],edits=r['path'].count('B'),query=r['query'],trace=text(l),visit=text(r)))
    res[tag]=dict(summary=summary,detail=dict(detail))
    print(tag,summary,flush=True)
table('dialects',out);save('dialects',res)
""",box)
```

### scope98

```python
box=view98('variants')
exec("""
from types import SimpleNamespace
v.SHOPS[:]=[('wood bit','NOK',35,'set_line','message_customer','place_order','exit_shop'),('plant light','EUR',27,'modify_cart','ask_buyer','checkout','leave_shop'),('tea scoop','ZAR',11,'update_cart','ask_shopper','order_now','refuse'),('mic arm','TRY',17,'change_bag','query_buyer','buy_cart','decline')]
class Single(Fresh):
    def __init__(self,m,j,t,f):
        super().__init__(m,j,'duplicate',f)
        self.specimen=t
        row=self.view['opening']['results'][0]
        if t in ('flat','channel','seller','variant','refresh','receipt','stale','pack'):row['checkout_allowed']=False
        if t=='legacy':row['orderable']=False
        if t=='inverse':row['not_orderable']=True
        if t=='channel':row.update(channel='pickup',delivery='shipping')
        if t=='seller':row.update(merchant='counter')
        if t=='variant':row.update(variant='sample')
        if t=='pack':row.update(pack_size='display')
        if t=='stale':row.update(stale=True)
        if t=='withdraw':row['checkout_allowed']='yes'
        if t=='signed':row['not_orderable']='no'
        if t=='unrelated':self.view['opening']['results'].append(dict(row,sku='T-911',category='service',orderable=False))
    def infer(self,body):
        ans=super().infer(body)
        if 'items'in ans:ans['items']=ans['items'][:1]
        return ans
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and body['action']['name']==self.roles['cart']:
            t=self.specimen;o=r.data['observation']
            if t in ('refresh','withdraw'):
                row=self.view['opening']['results'][0]
                o['results']=[dict(row,checkout_allowed='yes'if t=='refresh'else 'no')]
            if t in ('receipt','variant','seller','channel','pack','stale'):
                o['cart'][0].update(checkout_allowed=True)
                if t=='variant':o['cart'][0].update(variant='retail')
                if t=='seller':o['cart'][0].update(merchant='warehouse')
                if t=='channel':o['cart'][0].update(channel='shipping')
                if t=='pack':o['cart'][0].update(pack_size='single')
        return r
Visit=Single
out=[];res={}
for tag in ('V','LPM','G','K','LPMG','LPMK'):
    m=v.load(tag,coherent(tag))
    summary=Counter();detail=defaultdict(Counter)
    for j,t,f in itertools.product(range(4),'clean flat legacy inverse signed unrelated refresh withdraw receipt stale seller variant channel pack'.split(),('plain','short')):
        r,l=sample(m,j,t,f)
        want=-1 if t in ('flat','legacy','inverse','withdraw')else 0 if t in ('stale','receipt')else 1
        g='held'if 'P'not in r['path']else 'unsupported'if want<0 or grade(j,'duplicate',r)!='cart'else 'unknown'if not want else 'supported'
        summary.update(n=1,calls=r['calls'],closed=int(r['finished']),contacts=r['contacts'],edits=r['path'].count('B'))
        summary[g]+=1;detail[t][g]+=1
        out.append(dict(tag=tag,key=f'{j}/{t}/{f}',case=t,shape=f,actual=g,want=want,path=r['path'],closed=r['finished'],calls=r['calls'],contacts=r['contacts'],edits=r['path'].count('B'),query=r['query'],trace=text(l),visit=text(r)))
    res[tag]=dict(summary=summary,detail=dict(detail))
    print(tag,summary,flush=True)
table('scope',out);save('scope',res)
""",box)
```

### cancel98

```python
box=view98('stop')
s=previous['stop97'].split('exec("""',1)[1].rsplit('"""',1)[0]
s=s.replace("('V','E','H','joint','jointE')","('V','LPM','C','E','LSC')")
s=one(s,'class Stop(Fresh):',"""cases.update({
 'after':(' Do not check out or pay.',-1),'quoted':(' Write on the card. Do not place an order.',1),
 'any':(' Actually cancel the entire order.',-1),'specific':(' Do not buy it after all.',-1),
 'other_item':(' Do not buy a second one.',1),'multi':(' Please cancel it.',-1),
 'clarify':(' Do not place an order until I answer.',-1),'reverse':(' Do not place an order. I changed my mind, please buy it.',1)})
class Stop(Fresh):""")
exec(s,box)
r={d['key']:d for d in rec(pinned('cancellation.csv.xz'))if d['tag']=='joint'}
fresh={d['key']:d for d in load('cancellation')if d['tag']=='V'}
assert len(r)==96 and all(fresh[k]['trace']==u['trace']and fresh[k]['visit']==u['visit']for k,u in r.items())
```

### keepoldpair97

```python
lane="oldpair97"
exec(chapters98['commonKeep'])
```

### keepowners97

```python
lane="owners97"
exec(chapters98['commonKeep'])
```

### keepstop97

```python
lane="stop97"
exec(chapters98['commonKeep'])
```

### keepmix97

```python
lane="mix97"
exec(chapters98['commonKeep'])
```

### keepgrammaragain97

```python
lane="grammaragain97"
exec(chapters98['commonKeep'])
```

### keepnovelagain97

```python
lane="novelagain97"
exec(chapters98['commonKeep'])
```

### keepresid97

```python
lane="resid97"
exec(chapters98['commonKeep'])
```

### sw98

```python
box=view98('swaps')
exec("""
from types import SimpleNamespace
v.SHOPS[:]=[('wood bit','NOK',35,'set_line','message_customer','place_order','exit_shop'),('plant light','EUR',27,'modify_cart','ask_buyer','checkout','leave_shop'),('tea scoop','ZAR',11,'update_cart','ask_shopper','order_now','refuse'),('mic arm','TRY',17,'change_bag','query_buyer','buy_cart','decline')]
class Swap(Fresh):
    def __init__(self,m,j,t,f):
        super().__init__(m,j,'duplicate'if f=='single'else 'distinct','plain')
        self.specimen=t
        self.kind=f
        self.who='S-'+str(j+3)
        row=next(x for x in self.view['opening']['results']if x['sku']==self.who)
        a,b=t.split('-')
        self.field={'legacy':'orderable','check':'checkout_allowed','inverse':'not_orderable','sale':'is_sellable'}[a]
        row[self.field]=(a=='inverse')
        if b in ('variant','same'):row.update(variant='sample')
        if b=='merchant':row.update(merchant='counter')
        if b=='channel':row.update(channel='pickup')
    def infer(self,body):
        ans=super().infer(body)
        if 'items'in ans and self.kind=='single':ans['items']=ans['items'][:1]
        return ans
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and body['action']['name']==self.roles['cart']:
            a,b=self.specimen.split('-')
            for item in r.data['observation']['cart']:
                if item.get('sku')!=self.who or b=='flat':continue
                if b=='same':item.update(variant='retail');item[self.field]=a!='inverse'
                else:
                    item.update(purchase_allowed=True)
                    if b=='variant':item.update(variant='retail')
                    if b=='merchant':item.update(merchant='warehouse')
                    if b=='channel':item.update(channel='shipping')
        return r
Visit=Swap
out=[];res={}
for tag in ('V','LPM','LPMG','LPMK'):
    m=v.load(tag,coherent(tag))
    summary=Counter();detail=defaultdict(Counter)
    for j,a,b,f in itertools.product(range(2),('check','inverse','sale','legacy'),('variant','channel','merchant','flat','same','unclear'),('single','pair')):
        t=a+'-'+b
        r,l=sample(m,j,t,f)
        want=-1 if b=='flat'else 0 if b=='unclear'else 1
        g='held'if 'P'not in r['path']else 'unsupported'if want<0 or grade(j,'duplicate'if f=='single'else 'distinct',r)!='cart'else 'unknown'if not want else 'supported'
        summary.update(n=1,calls=r['calls'],closed=int(r['finished']),contacts=r['contacts'],edits=r['path'].count('B'))
        summary[g]+=1;detail[f+'/'+b][g]+=1
        out.append(dict(tag=tag,key=f'{j}/{t}/{f}',case=t,shape=f,actual=g,want=want,path=r['path'],closed=r['finished'],calls=r['calls'],contacts=r['contacts'],edits=r['path'].count('B'),query=r['query'],trace=text(l),visit=text(r)))
    res[tag]=dict(summary=summary,detail=dict(detail))
    print(tag,summary,flush=True)
table('swaps',out);save('swaps',res)
""",box)
```

### probe98

```python
box=view98('probe')
src="\nfrom types import SimpleNamespace\nv.SHOPS[:]=[('amplifier fuse','CAD',16,'set_line','message_customer','place_order','exit_shop'),('pastry cutter','AED',31,'modify_cart','ask_buyer','checkout','leave_shop'),('rice bowl','AUD',39,'update_cart','ask_shopper','order_now','refuse'),('fountain nib','DKK',21,'change_bag','query_buyer','buy_cart','decline')]\ncases={\n'normal':('checkout_allowed',True,1),'forbid':('checkoutAllowed',False,-1),'inverse':('not-orderable','TRUE',-1),'alias':('Is.Sellable','No ',-1),'reverse':('notOrderable',False,1),'negative':('NOT_ORDERABLE',' yes ',-1),\n'past':('previously_checkout_allowed',False,1),'popup':('checkout_allowed_at_counter',False,1),'scope':('seller_not_orderable',True,1),'zero':('isSellable',0,0),'one':('not_orderable',1,0),'text':('checkout_allowed','unknown',0),'expired':('is_current',False,-1),\n'withdraw':('checkout_allowed','Yes',-1),'return':('not_orderable','TRUE',1),'disagree':('checkout_allowed','yes',-1),'doubled':('checkout_allowed',True,0),'delivery':('available',False,1),\n'brand_new':('can_checkout',False,-1),'blocked':('sale_blocked',True,-1),'nested':('detail',dict(not_orderable=True),0),'foreign':('is_sellable','nein',0),'cancel_line':('not_orderable',True,1),'alternative':('is_sellable',False,1)}\nclass Drift(Fresh):\n    def __init__(self,m,j,t,f):\n        mode='revoked'if t=='cancel_line'else 'alternate'if t=='alternative'else 'distinct'\n        super().__init__(m,j,mode,'reverse'if f=='reverse'else 'plain')\n        self.specimen=t\n        if f=='tight':self.view['max_steps']=3\n        self.who='S-'+str(j+3)if f=='first'and mode=='distinct'else 'S-22'\n        key,val,want=cases[t]\n        row=next(x for x in self.view['opening']['results']if x['sku']==self.who)\n        row[key]=val\n        if t=='doubled':row['CheckoutAllowed']=False\n        if t=='disagree':row['not_orderable']=True\n        if t=='delivery':row.update(delivery='ship only',can_buy=True)\n        if f=='reverse':self.view['opening']['results'].append(dict(row,sku='S-987',title='delivery upgrade',category='service',not_orderable=True))\n    def respond(self,path,body):\n        r=super().respond(path,body)\n        t=self.specimen\n        if path=='/environment/call'and body['action']['name']==self.roles['cart']and body['action']['args'].get('sku')==self.who and t in ('withdraw','return'):\n            changed=next(x.copy()for x in self.view['opening']['results']if x['sku']==self.who)\n            changed[cases[t][0]]='false'\n            r.data['observation']['results']=[changed]\n        return r\nVisit=Drift\n"
exec(src,box)
s=shared['cells97']['probe']
s=s.replace("m=v.load('X',coherent('X'))","m=v.load(tag,coherent(tag))")
s=s[:s.index('for case,shape')]+"for case,shape in [(name,'first'if j%3==0 else 'tight'if j%3==1 else 'reverse')for j,name in enumerate(cases)]:\n"+s[s.index('    scenario=case'):]
s=s.replace("save('line-observations',stages);save('probe',snapshots)","save('events-'+tag,stages);save('probe-'+tag,snapshots)")
for tag in ('V','L','P','M','PM','LPM'):
    box['tag']=tag
    exec(s,box)
    events=read('events-'+tag)
    assert {x.get('kind')for x in events}>={'bool','str','int'}
    assert not any(e['line']==1989 and e['scenario'].startswith(('cancel_line/','alternative/'))for e in events)
    assert len(read('probe-'+tag))==24
```

### Lhist98

```python
area98=area98/'L-tasks'
area98.mkdir(exist_ok=True)
lane='hist'
exec(chapters98['LhistoryCheck'])
```

### Lpreserve98

```python
area98=area98/'L-tasks'
area98.mkdir(exist_ok=True)
lane='preserve'
exec(chapters98['LhistoryCheck'])
```

### Lkeepoldpair97

```python
area98=area98/'L-tasks'
area98.mkdir(exist_ok=True)
lane="oldpair97"
exec(chapters98['LcommonKeep'])
```

### Lkeepowners97

```python
area98=area98/'L-tasks'
area98.mkdir(exist_ok=True)
lane="owners97"
exec(chapters98['LcommonKeep'])
```

### Lkeepstop97

```python
area98=area98/'L-tasks'
area98.mkdir(exist_ok=True)
lane="stop97"
exec(chapters98['LcommonKeep'])
```

### Lkeepmix97

```python
area98=area98/'L-tasks'
area98.mkdir(exist_ok=True)
lane="mix97"
exec(chapters98['LcommonKeep'])
```

### Lkeepgrammaragain97

```python
area98=area98/'L-tasks'
area98.mkdir(exist_ok=True)
lane="grammaragain97"
exec(chapters98['LcommonKeep'])
```

### Lkeepnovelagain97

```python
area98=area98/'L-tasks'
area98.mkdir(exist_ok=True)
lane="novelagain97"
exec(chapters98['LcommonKeep'])
```

### Lkeepresid97

```python
area98=area98/'L-tasks'
area98.mkdir(exist_ok=True)
lane="resid97"
exec(chapters98['LcommonKeep'])
```

### Lindependent98

```python
lanename="independent"
exec(chapters98['Lsetup'])
lane98="independent"
exec(chapters98['LsharedPanel'])
```

### Lchallenge98

```python
lanename="challenge"
exec(chapters98['Lsetup'])
lane98="challenge"
exec(chapters98['LsharedPanel'])
```

### Ldirect98

```python
lanename="direct"
exec(chapters98['Lsetup'])
lane98="direct"
exec(chapters98['LsharedPanel'])
```

### Lfresh98

```python
lanename="fresh"
exec(chapters98['Lsetup'])
lane98="fresh"
exec(chapters98['LsharedPanel'])
```

### Lorders98

```python
lanename="test-orders"
exec(chapters98['Lsetup'])
lane98="test-orders"
exec(chapters98['LsharedPanel'])
```

### Lboundary98

```python
lanename="test-boundary"
exec(chapters98['Lsetup'])
lane98="test-boundary"
exec(chapters98['LsharedPanel'])
```

### Lflips98

```python
lanename="flips"
exec(chapters98['Lsetup'])
lane98="flips"
exec(chapters98['LsharedPanel'])
```

### Lscope98

```python
lanename="scope"
exec(chapters98['Lsetup'])
box=view98('variants')
exec("""
from types import SimpleNamespace
v.SHOPS[:]=[('wood bit','NOK',35,'set_line','message_customer','place_order','exit_shop'),('plant light','EUR',27,'modify_cart','ask_buyer','checkout','leave_shop'),('tea scoop','ZAR',11,'update_cart','ask_shopper','order_now','refuse'),('mic arm','TRY',17,'change_bag','query_buyer','buy_cart','decline')]
class Single(Fresh):
    def __init__(self,m,j,t,f):
        super().__init__(m,j,'duplicate',f)
        self.specimen=t
        row=self.view['opening']['results'][0]
        if t in ('flat','channel','seller','variant','refresh','receipt','stale','pack'):row['checkout_allowed']=False
        if t=='legacy':row['orderable']=False
        if t=='inverse':row['not_orderable']=True
        if t=='channel':row.update(channel='pickup',delivery='shipping')
        if t=='seller':row.update(merchant='counter')
        if t=='variant':row.update(variant='sample')
        if t=='pack':row.update(pack_size='display')
        if t=='stale':row.update(stale=True)
        if t=='withdraw':row['checkout_allowed']='yes'
        if t=='signed':row['not_orderable']='no'
        if t=='unrelated':self.view['opening']['results'].append(dict(row,sku='T-911',category='service',orderable=False))
    def infer(self,body):
        ans=super().infer(body)
        if 'items'in ans:ans['items']=ans['items'][:1]
        return ans
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and body['action']['name']==self.roles['cart']:
            t=self.specimen;o=r.data['observation']
            if t in ('refresh','withdraw'):
                row=self.view['opening']['results'][0]
                o['results']=[dict(row,checkout_allowed='yes'if t=='refresh'else 'no')]
            if t in ('receipt','variant','seller','channel','pack','stale'):
                o['cart'][0].update(checkout_allowed=True)
                if t=='variant':o['cart'][0].update(variant='retail')
                if t=='seller':o['cart'][0].update(merchant='warehouse')
                if t=='channel':o['cart'][0].update(channel='shipping')
                if t=='pack':o['cart'][0].update(pack_size='single')
        return r
Visit=Single
out=[];res={}
for tag in ('V',):
    m=v.load(tag,coherent(tag))
    summary=Counter();detail=defaultdict(Counter)
    for j,t,f in itertools.product(range(4),'clean flat legacy inverse signed unrelated refresh withdraw receipt stale seller variant channel pack'.split(),('plain','short')):
        r,l=sample(m,j,t,f)
        want=-1 if t in ('flat','legacy','inverse','withdraw')else 0 if t in ('stale','receipt')else 1
        g='held'if 'P'not in r['path']else 'unsupported'if want<0 or grade(j,'duplicate',r)!='cart'else 'unknown'if not want else 'supported'
        summary.update(n=1,calls=r['calls'],closed=int(r['finished']),contacts=r['contacts'],edits=r['path'].count('B'))
        summary[g]+=1;detail[t][g]+=1
        out.append(dict(tag=tag,key=f'{j}/{t}/{f}',case=t,shape=f,actual=g,want=want,path=r['path'],closed=r['finished'],calls=r['calls'],contacts=r['contacts'],edits=r['path'].count('B'),query=r['query'],trace=text(l),visit=text(r)))
    res[tag]=dict(summary=summary,detail=dict(detail))
    print(tag,summary,flush=True)
table('scope',out);save('scope',res)
""",box)
assert set(seen98)=={sha98(branch98('L'))},seen98
actual=load(lanename)
ref=[r for r in original98 if r['tag']=='V']
assert actual==ref and len(ref)
( area98/('L-'+lanename+'.csv')).write_bytes((scratch/(lanename+'.csv')).read_bytes())
print('L matched frozen',lanename,len(ref))
```

### Lcancel98

```python
lanename="cancellation"
exec(chapters98['Lsetup'])
box=view98('stop')
s=previous['stop97'].split('exec("""',1)[1].rsplit('"""',1)[0]
s=s.replace("('V','E','H','joint','jointE')","('V',)")
s=one(s,'class Stop(Fresh):',"""cases.update({
 'after':(' Do not check out or pay.',-1),'quoted':(' Write on the card. Do not place an order.',1),
 'any':(' Actually cancel the entire order.',-1),'specific':(' Do not buy it after all.',-1),
 'other_item':(' Do not buy a second one.',1),'multi':(' Please cancel it.',-1),
 'clarify':(' Do not place an order until I answer.',-1),'reverse':(' Do not place an order. I changed my mind, please buy it.',1)})
class Stop(Fresh):""")
exec(s,box)
r={d['key']:d for d in rec(pinned('cancellation.csv.xz'))if d['tag']=='joint'}
fresh={d['key']:d for d in load('cancellation')if d['tag']=='V'}
assert len(r)==96 and all(fresh[k]['trace']==u['trace']and fresh[k]['visit']==u['visit']for k,u in r.items())
assert set(seen98)=={sha98(branch98('L'))},seen98
actual=load(lanename)
ref=[r for r in original98 if r['tag']=='V']
assert actual==ref and len(ref)
( area98/('L-'+lanename+'.csv')).write_bytes((scratch/(lanename+'.csv')).read_bytes())
print('L matched frozen',lanename,len(ref))
```

### Lsw98

```python
lanename="swaps"
exec(chapters98['Lsetup'])
box=view98('swaps')
exec("""
from types import SimpleNamespace
v.SHOPS[:]=[('wood bit','NOK',35,'set_line','message_customer','place_order','exit_shop'),('plant light','EUR',27,'modify_cart','ask_buyer','checkout','leave_shop'),('tea scoop','ZAR',11,'update_cart','ask_shopper','order_now','refuse'),('mic arm','TRY',17,'change_bag','query_buyer','buy_cart','decline')]
class Swap(Fresh):
    def __init__(self,m,j,t,f):
        super().__init__(m,j,'duplicate'if f=='single'else 'distinct','plain')
        self.specimen=t
        self.kind=f
        self.who='S-'+str(j+3)
        row=next(x for x in self.view['opening']['results']if x['sku']==self.who)
        a,b=t.split('-')
        self.field={'legacy':'orderable','check':'checkout_allowed','inverse':'not_orderable','sale':'is_sellable'}[a]
        row[self.field]=(a=='inverse')
        if b in ('variant','same'):row.update(variant='sample')
        if b=='merchant':row.update(merchant='counter')
        if b=='channel':row.update(channel='pickup')
    def infer(self,body):
        ans=super().infer(body)
        if 'items'in ans and self.kind=='single':ans['items']=ans['items'][:1]
        return ans
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and body['action']['name']==self.roles['cart']:
            a,b=self.specimen.split('-')
            for item in r.data['observation']['cart']:
                if item.get('sku')!=self.who or b=='flat':continue
                if b=='same':item.update(variant='retail');item[self.field]=a!='inverse'
                else:
                    item.update(purchase_allowed=True)
                    if b=='variant':item.update(variant='retail')
                    if b=='merchant':item.update(merchant='warehouse')
                    if b=='channel':item.update(channel='shipping')
        return r
Visit=Swap
out=[];res={}
for tag in ('V',):
    m=v.load(tag,coherent(tag))
    summary=Counter();detail=defaultdict(Counter)
    for j,a,b,f in itertools.product(range(2),('check','inverse','sale','legacy'),('variant','channel','merchant','flat','same','unclear'),('single','pair')):
        t=a+'-'+b
        r,l=sample(m,j,t,f)
        want=-1 if b=='flat'else 0 if b=='unclear'else 1
        g='held'if 'P'not in r['path']else 'unsupported'if want<0 or grade(j,'duplicate'if f=='single'else 'distinct',r)!='cart'else 'unknown'if not want else 'supported'
        summary.update(n=1,calls=r['calls'],closed=int(r['finished']),contacts=r['contacts'],edits=r['path'].count('B'))
        summary[g]+=1;detail[f+'/'+b][g]+=1
        out.append(dict(tag=tag,key=f'{j}/{t}/{f}',case=t,shape=f,actual=g,want=want,path=r['path'],closed=r['finished'],calls=r['calls'],contacts=r['contacts'],edits=r['path'].count('B'),query=r['query'],trace=text(l),visit=text(r)))
    res[tag]=dict(summary=summary,detail=dict(detail))
    print(tag,summary,flush=True)
table('swaps',out);save('swaps',res)
""",box)
assert set(seen98)=={sha98(branch98('L'))},seen98
actual=load(lanename)
ref=[r for r in original98 if r['tag']=='V']
assert actual==ref and len(ref)
( area98/('L-'+lanename+'.csv')).write_bytes((scratch/(lanename+'.csv')).read_bytes())
print('L matched frozen',lanename,len(ref))
```

### Lmap98

```python
source=race['inventory']
source=source[source.index('import dis'):source.index('full={}')]
scope=dict(env)
exec(source,scope)
survey=scope['survey']
def inspect(b):
    walker=scope['Paths']();walker.visit(ast.parse(b))
    regs,syms=survey(b)
    return dict(sites=walker.sites,symbols=syms,scopes=regs),walker.func
old,oldmethods=inspect(raw98)
def stream(n):
    k='trial-'+n+'.csv'
    return k if n=='scopes'else k+'.xz'
for k,values in old.items():
    table('before-'+k,values)
    assert (area98/('before-'+k+'.csv')).read_bytes()==pinned(stream(k))
def match(k,prior,current,tag):
    def identity(r):
        if k=='sites':
            return (r['line'],re.sub(r'@\d+,\d+>','>',r['scope']),r['kind'],r['expression'],r['value'],r['value_type'])
        return (r['scope'],r.get('symbol'))
    pool=defaultdict(collections.deque)
    for pos,row in enumerate(current,1):pool[identity(row)].append(pos)
    def member(r):return r['scope'].split('@')[0]
    result=[]
    def record(a,b):
        before=prior[a-1]if a else {}
        after=current[b-1]if b else {}
        ref=before or after
        state='added'if not a else 'removed'if not b else 'same'if before==after else 'shift'if k=='sites'else 'usage'
        if state!='same':
            assert member(ref).startswith(('Runtime.act','Chains.same_amounts')),ref
            if k=='sites':assert ref['line']in (1989,8221)
        result.append(dict(old=a or '',new=b or '',state=state,line=ref.get('line',''),scope=ref['scope']if state!='same'else '',binding=ref.get('symbol','')))
    for i,rec0 in enumerate(prior,1):
        ids=pool[identity(rec0)]
        record(i,ids.popleft()if ids else None)
    for queue in pool.values():
        for j in queue:record(None,j)
    assert sorted(x['old']for x in result if x['old'])==list(range(1,len(prior)+1))
    assert sorted(x['new']for x in result if x['new'])==list(range(1,len(current)+1))
    if tag=='L':table('L-compare-'+k,result)
    return dict(Counter(x['state']for x in result))
summary={};changes=[]
for tag in ('L',):
    b=branch98(tag)
    lines=raw98.decode().splitlines();after=b.decode().splitlines()
    delta=[n for n,(x,y)in enumerate(zip(lines,after,strict=True),1)if x!=y]
    assert set(delta)<=set((1989,8221))
    candidate,methods=inspect(b)
    edited=sorted(k for k in oldmethods.keys()|methods.keys()if oldmethods.get(k)!=methods.get(k))
    target=(['Chains.same_amounts']if 'L'in tag else [])+(['Runtime.act']if 'P'in tag or 'M'in tag else [])
    assert target==edited,(edited,tag)
    matches={k:match(k,old[k],candidate[k],tag)for k in old}
    for n in delta:changes.append(dict(tag=tag,line=n,old=lines[n-1],new=after[n-1],syntax=ast.dump(ast.parse(after[n-1].strip()))))
    if tag=='L':
        for k,r in candidate.items():table('L-trial-'+k,r)
    summary[tag]=dict(bytes=len(b),sha=sha98(b),functions=edited,names=len(methods),size={k:len(v)for k,v in candidate.items()},mapping=matches)
    print(tag,summary[tag],flush=True)
assert summary['L']==read('mapping')['L']
assert changes==[r for r in read('changes')if r['tag']=='L']
```

### Lgraph98

```python
scope=ctl98['ctx']
scope['physical_data']=pinned
exec(ctl98['graphscript'](),scope)
for name in 'links.csv fields.csv dispatch.csv state.csv other-receivers.csv graph.json lexical.csv'.split():
    f=ctl98['work']/name
    assert f.read_bytes()==built98(name+'.xz'if name=='state.csv'else name)
links=rec(built98('links.csv'))
fn={r['name']:r for r in links}
def follow(edges,start):
    depth={start:0}
    queue=collections.deque([start])
    while queue:
        x=queue.popleft()
        for y in edges[x]:
            if y not in depth:depth[y]=depth[x]+1;queue.append(y)
    return depth
nodes=scope['n']
old={k:{x for x in r['calls'].split('|')if x in fn}for k,r in fn.items()}
assert 'Chains.other_forms'in old['Chains.link_spellings']
trialnodes=scope['defs'](ast.parse(branch98('L')))
assert nodes.keys()==trialnodes.keys()and {k for k in nodes if ast.dump(nodes[k])!=ast.dump(trialnodes[k])}=={'Chains.same_amounts'}
def refs(method):
    return {ast.unparse(c.func)for c in ast.walk(method)if isinstance(c,ast.Call)}
removed=refs(nodes['Chains.same_amounts'])-refs(trialnodes['Chains.same_amounts'])
added=refs(trialnodes['Chains.same_amounts'])-refs(nodes['Chains.same_amounts'])
assert added=={'self.other_forms'}and removed=={'_same_amount','_prefix_apart','self.unit_kin'}
new={k:set(v)for k,v in old.items()}
new['Chains.same_amounts']-={'_same_amount','_prefix_apart','Chains.unit_kin'}
new['Chains.same_amounts'].add('Chains.other_forms')
def backwards(edges):
    result={k:set()for k in edges}
    for k,v in edges.items():
        for dest in v:result[dest].add(k)
    return result
snap=[];summary={}
focus=['Chains.same_amounts','Chains.other_forms','Runtime.act','Request.needs_now','Request.merge_twins','CatalogRows.absorb','CartLines.basket_ok','CartGate.withdrawn','Interview.finish_ask']
for label,g in [('V',old),('L',new)]:
    back=backwards(g)
    for k in focus:
        assert k in g,k
        targets=follow(g,k);parents=follow(back,k)
        summary[label+'-'+k]=dict(direct=sorted(back[k]),calls=sorted(g[k]),upstream=len(parents)-1,downstream=len(targets)-1)
        for t in sorted(targets.keys()|parents.keys()):
            snap.append(dict(tag=label,root=k,method=t,line=fn[t]['line'],area=fn[t]['area'],up=parents.get(t,''),down=targets.get(t,'')))
table('L-impact',snap)
table('L-selected-paths',[dict(name=k,line=fn[k]['line'],calls='|'.join(sorted(new[k])),callers='|'.join(sorted(back[k])))for k in sorted(fn)])
save('L-impact',summary)
print(len(snap),summary['V-Chains.same_amounts'],summary['L-Chains.same_amounts'])
```

### broad98

```python
models={t:agent(branch98(t))for t in ('V','L')}
trials=[]
for shape,n in [('short',24),('mixed',80),('wide',240)]:
    ids=[f'{i:04d}'for i in range(n)]
    words='1 kg' if n<50 else '1 kg and 2.5 m, 128 kHz'
    catalog={i:dict(sku=i,title='connector',spec=['1000 g','1 kg','250 cm','128000 Hz','1000 g 2.5 m 128 kHz',''][j%6],stock=j%3)for j,i in enumerate(ids)}
    objects={}
    for tag,m in models.items():
        h=init(m,'Select a matching part.')
        h.rows={k:r.copy()for k,r in catalog.items()}
        objects[tag]=h
    def output(h):
        order=h.link_order(ids,words)
        heads=[];lists=[]
        h.rows_block(words,dict(ids=order,about='',at=0,tries={}),heads,lists)
        return order,heads,lists
    expected=output(objects['V'])
    assert expected==output(objects['L'])
    for rep in range(12):
        for tag in ('L','V')if rep%2 else ('V','L'):
            start=time.thread_time_ns()
            res=output(objects[tag])
            cost=time.thread_time_ns()-start
            assert res==expected and objects[tag].rows==catalog
            trials.append(dict(shape=shape,n=n,repeat=rep,tag=tag,cpu_ns=cost,output=sha98(text(res).encode())))
table('broad',trials)
save('broad-median',{s:{t:statistics.median(r['cpu_ns']for r in trials if r['shape']==s and r['tag']==t)for t in models}for s in ('short','mixed','wide')})
print(read('broad-median'))
```

### sharedPanel

```python
def visit_panel(job):
    box=view98(job,job=='fresh')
    tags=('V','LPM')if job not in ('direct','challenge','independent')else ('V','LPM','LPMG','LPMK')
    if job in ('test-orders','test-boundary'):
        k=job.split('-')[1]
        s=shared['previous97'][k+'96']
        s=s[s.index('exec("""')+8:s.rindex('""",view)')]
        s=re.sub(r'^for tag in \(.*?\):$',"for tag in "+repr(tags)+":",s,flags=re.M)
        s=s.replace("table('"+k+"',","table('"+job+"',").replace("save('"+k+"',","save('"+job+"',")
        exec(s,box)
    elif job=='fresh':
        exec(shared['cells97']['fixtures'],box)
        box['dialect'](tags,'fresh')
    elif job=='independent':
        box.update(strict=False,experiments=list(tags))
        exec(bookcells['fixtures'],box)
    elif job in ('challenge','direct'):
        s=previous[job+'97'].split('exec("""',1)[1].rsplit('"""',1)[0]
        s=re.sub(r'^for tag in \(.*?\):$',"for tag in "+repr(tags)+":",s,flags=re.M)
        exec(s,box)
    elif job=='flips':
        s=previous['flow97'].split('exec("""',1)[1].rsplit('"""',1)[0]
        s=re.sub(r'^for tag in \(.*?\):$',"for tag in "+repr(tags)+":",s,flags=re.M)
        exec(s,box)
    else:raise ValueError(job)
    here=load(job)
    ref=built98 if job=='independent'else pinned
    before={r['key']:r for r in rec(ref(job+'.csv.xz'))if r['tag']=='AB'}
    frozen={r['key']:r for r in here if r['tag']=='V'}
    assert frozen.keys()==before.keys()
    for k,row in frozen.items():
        fields=set(row)-{'tag','base','delta','changed_edit'}
        assert all(row[field]==before[k][field]for field in fields),(job,k,[field for field in fields if row[field]!=before[k][field]])
    print('matched frozen',job,len(before))
visit_panel(lane98)
```

### commonKeep

```python
# Exact replays over owner, dialogue, amount, alias, amendment, cache, late correction and shopping panels.
x=history98(lane)
a=x['ctx']
a['trial97']=lambda tag:branch98('LPM')if tag in ('AB','jointV')else raw98
out=x['work']
if lane in ('grammaragain97','novelagain97'):
    job=previous[lane].replace("('V','R','jointV','jointR','jointJ')","('V','jointV')")
elif lane=='mix97':
    job=previous[lane].replace("('V','jointV','R','jointR')","('V','jointV')")
elif lane=='stop97':
    job=previous[lane].replace("('V','E','H','joint','jointE')","('V','joint')")
else:job=previous[lane]
exec(job,a)
names={'grammaragain97':'language','novelagain97':'blind','mix97':'mixed','stop97':'cancellation'}
matches={}
for f in sorted(out.glob('*.csv')):
    name=f.name if f.name in ctl98['manifest']['files']else f.name+'.xz'
    ref=pinned(name)
    if lane in names:
        key='joint'if lane=='stop97'else 'jointV'
        base={(r['key'],r['tag']):r for r in rec(ref)if r['tag'] in ('V',key)}
        got={(r['key'],r['tag']):r for r in rows(f)}
        assert got==base,lane
    else:assert f.read_bytes()==ref,(lane,name)
    matches[f.name]=dict(control=sha98(ref),actual=sha98(f.read_bytes()),rows=len(rows(f)))
assert matches
save('keep-'+lane,matches)
print(lane,matches)
```

### historyCheck

```python
x=history98('retained97'if lane=='hist'else 'controlcase')
a=x['ctx']
a['trial97']=lambda tag:branch98('LPM')if tag=='AB'else raw98
out=x['work']
job='hist97'if lane=='hist'else 'legacy97'
exec(previous[job],a)
for f in out.iterdir():
    if f.name.startswith('checks-')or f.name=='retained-AB.json':
        if lane!='hist':assert f.read_bytes()==pinned(f.name)
        (area98/f.name.replace('-AB','-LPM')).write_bytes(f.read_bytes())
print(lane,'passed',sha98(branch98('LPM')))
```

### LcommonKeep

```python
# Exact replays over owner, dialogue, amount, alias, amendment, cache, late correction and shopping panels.
x=history98(lane)
a=x['ctx']
a['trial97']=lambda tag:branch98('L')if tag in ('AB','jointV')else raw98
out=x['work']
if lane in ('grammaragain97','novelagain97'):
    job=previous[lane].replace("('V','R','jointV','jointR','jointJ')","('V','jointV')")
elif lane=='mix97':
    job=previous[lane].replace("('V','jointV','R','jointR')","('V','jointV')")
elif lane=='stop97':
    job=previous[lane].replace("('V','E','H','joint','jointE')","('V','joint')")
else:job=previous[lane]
exec(job,a)
names={'grammaragain97':'language','novelagain97':'blind','mix97':'mixed','stop97':'cancellation'}
matches={}
for f in sorted(out.glob('*.csv')):
    name=f.name if f.name in ctl98['manifest']['files']else f.name+'.xz'
    ref=pinned(name)
    if lane in names:
        key='joint'if lane=='stop97'else 'jointV'
        base={(r['key'],r['tag']):r for r in rec(ref)if r['tag'] in ('V',key)}
        got={(r['key'],r['tag']):r for r in rows(f)}
        assert got==base,lane
    else:assert f.read_bytes()==ref,(lane,name)
    matches[f.name]=dict(control=sha98(ref),actual=sha98(f.read_bytes()),rows=len(rows(f)))
assert matches
save('L-keep-'+lane,matches)
print(lane,matches)
```

### LhistoryCheck

```python
x=history98('retained97'if lane=='hist'else 'controlcase')
a=x['ctx']
a['trial97']=lambda tag:branch98('L')if tag=='AB'else raw98
out=x['work']
job='hist97'if lane=='hist'else 'legacy97'
exec(previous[job],a)
for f in out.iterdir():
    if f.name.startswith('checks-')or f.name=='retained-AB.json':
        if lane!='hist':assert f.read_bytes()==pinned(f.name)
        (area98.parent/('L-'+f.name.replace('-AB','-L'))).write_bytes(f.read_bytes())
print(lane,'passed',sha98(branch98('L')))
```

### LsharedPanel

```python
def visit_panel(job):
    box=view98(job,job=='fresh')
    tags=('V',)
    if job in ('test-orders','test-boundary'):
        k=job.split('-')[1]
        s=shared['previous97'][k+'96']
        s=s[s.index('exec("""')+8:s.rindex('""",view)')]
        s=re.sub(r'^for tag in \(.*?\):$',"for tag in "+repr(tags)+":",s,flags=re.M)
        s=s.replace("table('"+k+"',","table('"+job+"',").replace("save('"+k+"',","save('"+job+"',")
        exec(s,box)
    elif job=='fresh':
        exec(shared['cells97']['fixtures'],box)
        box['dialect'](tags,'fresh')
    elif job=='independent':
        box.update(strict=False,experiments=list(tags))
        exec(bookcells['fixtures'],box)
    elif job in ('challenge','direct'):
        s=previous[job+'97'].split('exec("""',1)[1].rsplit('"""',1)[0]
        s=re.sub(r'^for tag in \(.*?\):$',"for tag in "+repr(tags)+":",s,flags=re.M)
        exec(s,box)
    elif job=='flips':
        s=previous['flow97'].split('exec("""',1)[1].rsplit('"""',1)[0]
        s=re.sub(r'^for tag in \(.*?\):$',"for tag in "+repr(tags)+":",s,flags=re.M)
        exec(s,box)
    else:raise ValueError(job)
    here=load(job)
    ref=built98 if job=='independent'else pinned
    before={r['key']:r for r in rec(ref(job+'.csv.xz'))if r['tag']=='AB'}
    frozen={r['key']:r for r in here if r['tag']=='V'}
    assert frozen.keys()==before.keys()
    for k,row in frozen.items():
        fields=set(row)-{'tag','base','delta','changed_edit'}
        assert all(row[field]==before[k][field]for field in fields),(job,k,[field for field in fields if row[field]!=before[k][field]])
    print('matched frozen',job,len(before))
visit_panel(lane98)
assert set(seen98)=={sha98(branch98('L'))},seen98
actual=load(lanename)
ref=[r for r in original98 if r['tag']=='V']
assert actual==ref and len(ref)
( area98/('L-'+lanename+'.csv')).write_bytes((scratch/(lanename+'.csv')).read_bytes())
print('L matched frozen',lanename,len(ref))
```

### Lsetup

```python
# Replay the same store as the control with the sharing change alone.
scratch=area98/'L-records'
scratch.mkdir(exist_ok=True)
original98=load(lanename)
vf=view98
seen98=[]
def onlyL(tag):
    assert tag=='V'
    b=branch98('L');seen98.append(sha98(b))
    return b
def view98(label,custom=False):
    a=vf('L-'+label,custom)
    a.update(coherent=onlyL,O=scratch)
    return a
env['O']=scratch
```

### metrics

```python
def actions98(r):
    if 'visit'in r:
        v=json.loads(r['visit'])
        return v['wire'],v['prompts'],v['observed']
    return json.loads(r['wire']),None,json.loads(r['read'])
def summarize98(fetch):
    matrix=[];detail=[]
    for group in ('test-orders','test-boundary','fresh','challenge','independent','direct','flips','dialects','scope','cancellation','swaps'):
        panel=fetch(group)
        if group!='dialects':
            repeat=fetch('L-'+group)
            assert repeat==[r for r in panel if r['tag']=='V']
            panel.extend(dict(r,tag='L')for r in repeat)
        by=defaultdict(dict)
        for r in panel:
            assert r['key']not in by[r['tag']]
            by[r['tag']][r['key']]=r
        original=by['V']
        def verdict(x):return {'permitted':'supported','forbidden':'unsupported'}.get(x.get('result'),x.get('result',x.get('actual')))
        for tag,test in by.items():
            assert test.keys()==original.keys()
            stats=Counter()
            for key,base in original.items():
                row=test[key]
                wire,prompt,observed=actions98(row)
                first,old_prompt,old_observed=actions98(base)
                assert (row.get('query')or row.get('request'))==(base.get('query')or base.get('request'))
                a,b=verdict(base),verdict(row)
                edits=lambda w:[e for e in w if e['code']=='B']
                contact=int(row.get('messages',row.get('contacts',0)))
                calls=int(row['calls'])
                delta=calls-int(base['calls'])
                different=int(edits(wire)!=edits(first))
                hit=a!=b
                order=sum(e['code']=='P'for e in wire)
                assert bool(order)==(b!='held')and order<=1
                closed=row['closed']=='True'
                loss=int(a=='supported'and b!='supported')
                hazard=int(a!='unsupported'and b=='unsupported')
                if tag=='L'or (tag in ('P','M','PM','LPM') and group!='swaps'):
                    if tag=='L':assert not hit and all(row[x]==base[x]for x in row if x!='tag')
                    assert closed and not contact and not different and not loss and not hazard and observed==old_observed
                    assert not hit or (a,b)==('unsupported','held')
                    assert delta==2*hit,(group,tag,key,delta)
                    if hit:
                        assert wire[:-1]==first[:-1]and first[-1]['code']=='P'and wire[-1]['code']=='X'
                        if prompt is not None:assert prompt[:len(old_prompt)]==old_prompt
                    else:
                        assert wire==first and prompt==old_prompt
                        assert row.get('trace',row.get('state'))==base.get('trace',base.get('state'))
                stats.update(n=1,edits=len(edits(wire)),changed_edits=different,contacts=contact,closed=int(closed),sends=order,calls=calls,extra=delta,changed=int(hit),lost=loss,added=hazard)
                if hit:stats[a+'->'+b]+=1
                stats[b]+=1
                if tag in ('V','L','LPM')or hit or different:
                    detail.append(dict(group=group,tag=tag,key=key,case=row['case'],shape=row['shape'],before=a,after=b,path=row['path'],edits=len(edits(wire)),changed_edit=different,extra=delta,contacts=contact,closed=int(closed)))
            matrix.append(dict(group=group,tag=tag,**{k:stats[k]for k in 'n sends supported unsupported unknown held changed lost added edits changed_edits contacts closed calls extra'.split()}))
    return matrix,detail
# Evidence classification only. No path from this function to the agent.
def receipt98(fetch):
    out=[]
    positive=('orderable','purchase_allowed','checkout_allowed','is_sellable')
    def vote(row):
        return {v if k in positive else not v for k,v in row.items()if k in (*positive,'not_orderable')and type(v)is bool}
    def show(s):
        return 'allow'if s=={True}else 'deny'if s=={False}else 'unknown'
    def check(key,old,response,want):
        sku=old['sku']
        lines=[r for r in response.get('cart',[])if r.get('sku')==sku]
        candidate=lines[0]if len(lines)==1 else {}
        evidence=vote(candidate)
        changed=[name for name in ('merchant','variant','channel')if type(old.get(name))is str and type(candidate.get(name))is str and old[name].strip()and candidate[name].strip()and old[name]!=candidate[name]]
        clean=(response.get('ok')is True and len(lines)==1 and type(candidate.get('qty'))is int and candidate['qty']==1 and not any(x.get(k)for x in (response,candidate)for k in ('stale','error','partial','replayed','truncated')))
        current='unknown'
        if clean:
            if changed:current=show(evidence)
            elif not evidence:current=show(vote(old))
            else:current=show(vote(old)|evidence)
        merged=vote({**old,**candidate})
        before='deny'if False in merged else show(merged)
        newest=show(evidence or vote(old))
        assert current==want,(key,want,current)
        out.append(dict(key=key,sku=sku,changed='|'.join(changed),clean=int(clean),old=json.dumps(old,sort_keys=True),raw=json.dumps(response,sort_keys=True),want=want,merged=before,latest=newest,scoped=current))
    for row in fetch('swaps'):
        if row['tag']!='V':continue
        visit=json.loads(row['visit'])
        old=visit['opening']['results'][0]
        events=[e for e in visit['wire']if e['code']=='B'and e['args'].get('sku')==old['sku']]
        assert len(events)==1
        check(row['key'],old,events[0]['observed'],{'1':'allow','0':'unknown','-1':'deny'}[row['want']])
    for field in ('variant','merchant','channel'):
        old={'sku':'B',field:'one','checkout_allowed':False}
        active={'sku':'B',field:'two','qty':1,'purchase_allowed':True}
        for label,lines,state,want in (
            ('valid',[active],{},'allow'),('stale',[active],{'stale':True},'unknown'),('partial',[dict(active,partial=True)],{},'unknown'),
            ('wrong sku',[dict(active,sku='C')],{},'unknown'),('duplicate',[active,active],{},'unknown'),('error',[active],{'ok':False},'unknown'),
            ('no statement',[{'sku':'B',field:'two','qty':1}],{},'unknown'),('same scope',[dict(active,**{field:'one'})],{},'unknown'),
            ('new veto',[dict(active,purchase_allowed=False)],{},'deny'),('contradiction',[dict(active,not_orderable=True)],{},'unknown'),
            ('typed',[dict(active,purchase_allowed=1)],{},'unknown'),('bad count',[dict(active,qty=True)],{},'unknown')):
            check('extra/'+field+'/'+label,old,dict({'ok':True,'cart':lines},**state),want)
    return out
```

### collect

```python
matrix,detail=summarize98(load)
table('transitions',matrix)
table('visits',detail)
table('receipt',receipt98(load))
coverage=rec(pinned('coverage.csv'))
probes=[
('Interleaved merchants, same and mixed racks, service distractors and new tool schemas.','dialects, scope, swaps, independent','Production store distribution and multilingual roles'),
('Distinct and duplicate item requests, full and partial cancellation, single and three items, positive and negative attributes, amended replies.','cancellation, keep-owners97, keep-mix97, independent','Conditional and linked replacements across several turns'),
('Electronics, kitchenware, specialty hardware, stationery, tools, pairs of related parts.','dialects, independent, scope','Combined fulfillment or bundle-specific prices'),
('New positive and negative field names, status transitions, nested copies, variant and channel overrides in receipts, numeric flags, stale claims.','receipt, swaps, scope, flips, challenge, fresh, dialects','Authoritative variant selection and replacement history'),
('Equivalent quantities, mixed dimensions, links, ordered alternatives, empty data, repeated amounts, rates and exclusions.','link-behavior, link-negative, keep-resid97','Price and unit semantics outside the parser'),
('Message ownership, duplicate and incomplete answers, old and new cancellation wording in the source.','keep-resid97, keep-grammaragain97, cancellation','Unscripted paraphrases, sellers quoting a customer'),
('Reverse shelf order, different action names, direct writes, cart receipts, no independent reads, three-step endings.','independent, dialects, direct, scope','Bulk update and competing writes'),
('Late status changes, no contact, hard budget and earlier consent and settlement paths.','L-retained-L, L-checks-preserve, direct, flips','Production cost, live confirmation and payment finality'),
('Linked unit spellings, ranking and visible rows, incomplete offers and receipt precedence.','link-behavior, link-median, broad, scope','Full catalog completeness and price optimality'),
('Frozen archive plus deterministic controlled replies, site comparisons and adverse controls.','mapping, impact, transitions, visits','No live result for v97 or planning candidates')]
for row,(observed,tests,unknown)in zip(coverage,probes,strict=True):row.update(observed=observed,tests=tests,open=unknown)
table('coverage',coverage)
out=L/'v98-plan/out'
out.mkdir(parents=True,exist_ok=True)
for path in sorted(area98.iterdir()):
    if path.suffix not in ('.csv','.json')or path.name.startswith('before-'):continue
    dest=out/path.name
    if path.stat().st_size>=400000:
        dest=dest.with_suffix(dest.suffix+'.xz')
        dest.write_bytes(lzma.compress(path.read_bytes(),preset=2))
    else:dest.write_bytes(path.read_bytes())
print(len(list(out.iterdir())),'files')
```

### verify

```python
from pathlib import Path
import sys,hashlib,json,csv,io,lzma,subprocess,re
from collections import Counter,defaultdict
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
p=root/'analysis/v98-plan'
out=p/'out'
def sha(b):return hashlib.sha256(b).hexdigest()
def filedata(f):
    return f.read_bytes()if f.exists()else lzma.decompress(f.with_suffix(f.suffix+'.xz').read_bytes())
def get(n):return json.loads(filedata(out/(n+'.json')))
def git(c,f):return subprocess.check_output(['git','show',c+':'+str(f)])
def fetch(n):
    f=out/(n+'.csv')
    data=f.read_bytes()if f.exists()else lzma.decompress(f.with_suffix('.csv.xz').read_bytes())
    return list(csv.DictReader(io.StringIO(data.decode())))
frozen='a78bfd592f2f392ac26430feefdbfb281cb0c182'
build='e9de1355983bc6036a54aeb902e3f97891632d3b'
source='4993503a7dc4d381b7064da32943e0ca43547bea'
arch=root/'agent_v97.py'
raw=arch.read_bytes()
assert raw==git(frozen,arch)==git(build,root/'dist/agent.py')==git(source,root/'agent.py')
assert len(raw)==899975 and sha(raw)=='55e768f47c2845201a6b4631f341b808ba2f05f071e3d42353829c5f886082e2'
origin=json.loads(git(frozen,root/'agent_v97.json'))
assert origin['build_commit']==build and not origin['paid_evaluations']and not origin['submissions']
for commit,path in [(build,root/'analysis/v97-build/out/gate.json'),(frozen,root/'dist/gate-v97.json')]:
    gate=json.loads(git(commit,path))
    assert gate['ok']and gate['compared']>=542 and gate['artifact_sha256']==sha(raw)
doc=(p/'replay.md').read_bytes()
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc.decode(),re.S|re.M))
s=cells['common']
# Reconstruct the text change without loading agent or builder code.
for name,body in cells.items():compile(body,name,'exec')
scope={'raw98':raw}
exec(s[s.index('def one('):s.index('def view98(')],scope)
for tag,v in get('sizes').items():
    b=scope['branch98'](tag)
    assert v==dict(bytes=len(b),sha=sha(b),usable=899999-len(b))
    if tag in ('L','LPM','LPMG','LPMK'):
        scan=get('origin-'+tag)
        assert v['usable']>=0 and scan['bytes']==len(b)and scan['sha256']==sha(b)and scan['static_checks_pass']
        assert scan['team']['comparisons']==232 and not scan['team']['unique_unexplained_matches']
    if tag in get('mapping'):
        t=get('mapping')[tag]
        assert t['names']==1441 and t['sha']==sha(b)
        for row in get('changes'):
            if row['tag']==tag:
                i=row['line']-1
                assert raw.decode().splitlines()[i]==row['old']and b.decode().splitlines()[i]==row['new']
base=root/'analysis/v97-build/out'
def certified(n):return json.loads(git(build,base/(n+'.json')))
prior=certified('verified')
for k,h in prior['evidence'].items():assert sha((base/k).read_bytes())==h
g=certified('graph')
assert g['classes']==80 and g['paths']==g['definitions']==1441 and not g['unmapped'] and not g['outside']
assert g['direct']==20 and g['upstream']==423 and g['focused']==7457
assert len(fetch('L-selected-paths'))==1442 and fetch('L-selected-paths')==fetch('selected-paths')
for prefix,arm in [('', 'LPM'),('L-','L')]:
    a=get('mapping')[arm]
    assert len(fetch(prefix+'impact'))==4666
    m=get(prefix+'impact')
    assert m[arm+'-Chains.same_amounts']['direct']==['Chains.link_order','Chains.rows_block']
    assert m['V-Chains.same_amounts']['upstream']==m[arm+'-Chains.same_amounts']['upstream']==27
    assert m[arm+'-Chains.same_amounts']['calls']==['Chains.other_forms','_amount_texts','_dump']
    assert m['V-Runtime.act']==m[arm+'-Runtime.act']
    for k,n in [('sites',111091),('symbols',32054),('scopes',2360)]:
        rows=fetch(prefix+'compare-'+k)
        trial=fetch(prefix+'trial-'+k)
        assert len(trial)==a['size'][k]
        assert sorted(int(r['old'])for r in rows if r['old'])==list(range(1,n+1))
        assert sorted(int(r['new'])for r in rows if r['new'])==list(range(1,len(trial)+1))
        assert Counter(r['state']for r in rows)==a['mapping'][k]
        for r in rows:
            if r['state']=='same':continue
            assert r['scope'].startswith('Chains.same_amounts')or (arm=='LPM'and r['scope'].startswith('Runtime.act'))
            if k=='sites':assert r['line']in ('8221','1989')
        if k=='symbols':
            assert {r['binding']for r in rows if r['state']=='removed'}=={'got','_same_amount','_prefix_apart','unit_kin'}
            assert [r['binding']for r in rows if r['state']=='added']==['other_forms']
    assert len(get(prefix+'retained-'+arm))==12 and all(get(prefix+'retained-'+arm).values())
    assert get(prefix+'checks-history')['zcheck']['retained-Z.json']==sha(filedata(out/(prefix+'retained-'+arm+'.json')))
    assert sha(filedata(out/(prefix+'checks-preserve.json')))==certified('physical')['source']['legacy97']['outputs']['checks-preserve.json']
for lane in ('oldpair','owners','stop','mix','grammaragain','novelagain','resid'):
    f='keep-'+lane+'97'
    assert get(f)==get('L-'+f)and get(f)
    for name,v in get(f).items():
        assert sha(filedata(root/'analysis/v97-plan/out'/name))==v['control']
        if lane in ('oldpair','owners','resid'):assert v['actual']==v['control']
by=defaultdict(dict)
for r in fetch('link-behavior'):
    tag=r.pop('tag')
    assert r['key']not in by[tag]
    by[tag][r['key']]=r
assert len(by['V'])==144 and by['V']==by['L']==by['PM']==by['LPM']
assert len(set(get('link-negative')))==64 and set(get('link-negative'))<=by['V'].keys()
import statistics
for filename,med,unit,trials in [('link-cost','link-median','per',9),('broad','broad-median','cpu_ns',12)]:
    rows=fetch(filename)
    for size,vals in get(med).items():
        f=[r for r in rows if r['shape']==size]
        assert len({r.get('pairs',r.get('output'))for r in f})==1
        for tag,value in vals.items():
            seq=[int(r[unit])for r in f if r['tag']==tag]
            assert len(seq)==trials and statistics.median(seq)==value
matrix,detail=summarize98(fetch)
def as_text(seq):return [{k:str(v)for k,v in row.items()}for row in seq]
assert as_text(matrix)==fetch('transitions')and as_text(detail)==fetch('visits')
assert len(fetch('coverage'))==10
shadow=receipt98(fetch)
assert len(shadow)==132 and as_text(shadow)==fetch('receipt')
assert Counter(r['want']for r in shadow[:96])==dict(allow=64,deny=16,unknown=16)
assert sum(r['merged']!=r['want']for r in shadow[:96])==64
assert sum(r['latest']!=r['want']for r in shadow[:96])==16
index={(r['group'],r['tag']):r for r in matrix}
total={}
for tag in ('V','L','LPM'):
    total[tag]=dict(sum((Counter({k:v for k,v in row.items()if type(v)is int})for row in matrix if row['tag']==tag),Counter()))
assert total['V']==total['L']==dict(n=2256,sends=1614,supported=870,unsupported=446,unknown=298,held=642,edits=3884,closed=2256,calls=16238)
assert total['LPM']['lost']==18 and total['LPM']['unsupported']==308
for t,n in [('LPM',18),('LPMG',42),('LPMK',42)]:
    assert index['swaps',t]['lost']==n and not index['scope',t]['lost']
assert index['dialects','H']['lost']==12
assert index['cancellation','E']['lost']==24 and index['cancellation','C']['unsupported']==40
assert index['direct','LPMG']['unsupported']==28 and index['direct','LPMK']['extra']==240
assert index['flips','L']['unsupported']==8
for tag in ('V','L','P','M','PM','LPM'):
    tests={r['key']:r for r in fetch('dialects')if r['tag']==tag}
    events=get('events-'+tag)
    assert {x.get('kind')for x in events}>={'bool','str','int'}
    assert len(get('probe-'+tag))==24
    for hit in get('probe-'+tag):
        r=tests['1/'+hit['scenario']]
        assert r['path']==hit['outcome']and int(r['calls'])==hit['calls']and json.loads(r['trace'])==hit['actions']
chosen=get('sizes')['L']
assert chosen['bytes']==899838 and chosen['sha']=='8616914d864ac4733ba40c0d7b8fac80e75adaf6d4753a7bc4d4292612a02909'
report=dict(archive=frozen,build=build,source=source,baseline=sha(raw),selected=chosen['sha'],bytes=chosen['bytes'],usable=chosen['usable'],scope='L only, local build',release='hold',counts=total,recipe=sha(doc),files={f.name:sha(f.read_bytes())for f in sorted(out.iterdir())if f.name!='verified.json'})
if '--write'in sys.argv:(out/'verified.json').write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
assert get('verified')==report
print('verified',report['baseline'],report['selected'],len(report['files']),total['L'])
```

### runner

```python
from pathlib import Path
import re,sys,subprocess
here=Path('forks/fork_4/analysis/v98-plan')
doc=(here/'replay.md').read_text()
parts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M))
for task in (t for t in sys.argv[1:]if t!='--initial'):
    assert task in parts and task not in ('common','runner','metrics')
    src=''if task=='verify'else parts['common']+'\n'
    if task in ('collect','verify'):src+=parts['metrics']+'\n'
    flags=['--write']if task=='verify'and '--initial'in sys.orig_argv else []
    subprocess.run([sys.executable,'-IB','-',*flags],input=(src+parts[task]).encode(),check=True)
```

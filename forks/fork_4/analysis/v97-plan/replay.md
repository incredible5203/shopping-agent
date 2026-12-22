# Reproduce the fork_4 v96 review and v97 selection

## Read-only evidence check

Run in the private repository root. This checks the pinned archive, working source at the recorded commit, distribution, recipe, raw evidence, transitions and selected bytes. It does not import any agent.

```bash
python3 -IB - verify <<'RUN97'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v97-plan/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN97
```

## Historical experiment

Reproduce in an isolated worktree with the recorded source and distribution, the same peers and Python environment, and fresh scratch paths. Use the completed v96 evidence and the v97 recipe. Only the initial collection writes this review’s evidence. Independent groups use separate directories. The command lists the equivalent serial order. All store and inference replies are local fixtures. The scan writes disposable candidates under /tmp. No network, evaluation or submission is required.

```bash
python3 -IB - scan97 graph97 inv97 hist97 legacy97 orders97 boundary97 new97 direct97 challenge97 oldpair97 resid97 grammaragain97 novelagain97 mix97 probe97 owners97 stop97 flow97 collect verify --initial <<'RUN97'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v97-plan/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN97
```

## Recipe

### common

```python
from pathlib import Path
import ast,sys,io,os,csv,json,re,hashlib,lzma,subprocess,itertools,collections
from collections import Counter,defaultdict
F=Path('forks/fork_4')
L=F/'analysis'
freeze97='47cc3392053f57dd88d3f8276e0af68aab86e16c'
build97='65fbee6c7c0c243696668b4632b02731f5de4839'
oldbuild=L/'v96-build'
area97=Path('/tmp/oro-f4-v1/v97-review')
area97.mkdir(parents=True,exist_ok=True)
def git97(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
def sha97(b):return hashlib.sha256(b).hexdigest()
raw97=(F/'agent_v96.py').read_bytes()
assert raw97==git97(freeze97,F/'agent_v96.py')==git97(build97,F/'dist/agent.py')==git97('547b18ae48a1aee436e6608dee686034c4e75053',F/'agent.py')
assert raw97==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
assert len(raw97)==899810 and sha97(raw97)=='69baa6f65ae2c877a3ce9ca05f31f0fac9e89dfd45cd3bbb202066be7e56bb76'
assert json.loads(git97(freeze97,F/'agent_v96.json'))['build_commit']==build97
verified97=json.loads(git97(build97,oldbuild/'out/verified.json'))
book=git97(build97,oldbuild/'replay.md')
assert sha97(book)==verified97['recipe']
cells97=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",book.decode(),re.S|re.M))
def baseline97(k):
    z=(oldbuild/'out'/k).read_bytes()
    assert sha97(z)==verified97['evidence'][k]
    return lzma.decompress(z)if k.endswith('.xz')else z
def history97(group):
    sys.argv[1:]=['archive','post97'+group]
    scope={'__name__':'__main__'}
    exec(cells97['bootstrap']+'\n'+cells97['physical']+'\n'+cells97['dialect'],scope)
    return scope
control97=history97('control')
previous97=control97['prior96']
earlier97=control97['evidence96']
ctx=control97['ctx96']
parts97=ctx['parts']
env97=dict(ctx['env'])
exec(parts97['common'].replace('/tmp/oro-f4-v1/v95-race61',str(area97)),env97)
agent,init,table,save,read,text,rows,load=[env97[x]for x in 'agent init table save read text rows load'.split()]
def rec97(data):return list(csv.DictReader(io.StringIO(data.decode())))
def edit97(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def trial97(key):
    s=raw97.decode()
    old=s.splitlines()[1988]
    assert old.startswith('            if any(_words(k)in')
    line=old
    if 'A'in key:
        line=edit97(line,"'sellable')","'sellable','can be ordered','purchase allowed')")
    if 'B'in key:
        line=edit97(line,'for k,v in d.items()',"""or _words(k)in('cannot buy','can not buy','not for sale')and(v is True or type(v)is str and v.strip().casefold()in('yes','true'))for k,v in d.items()""")
    if 'R'in key:
        line=edit97(line,"'sellable',","'sellable','available','in stock','is current',")
    if 'D'in key:
        line=edit97(line,"'sellable',","'sellable','cannot buy','not for sale',")
    if 'T'in key:
        predicate=line.strip()[3:-len(':continue')]
        anchor="    if name==ed and not self.gate_stage and self.gate_due('choose'):"
        extra="""    if name==ed and getattr(self,'separate_pair',False) and type(args.get('qty'))is int and args['qty']>self.cart_lines.get(args.get('sku'),0):
      d=self.rows.get(args.get('sku'))or{}
      if """+predicate+""":return self.blocked('line uncertain')"""
        s=edit97(s,anchor,extra+'\n'+anchor)
    if 'G'in key:
        predicate=line.strip()[3:-len(':continue')]
        anchor="      if od and getattr(self,'separate_pair',False):"
        extra="      if od and any("+predicate+"for i in self.cart_lines for d in[self.rows.get(i)or{}]):return self.blocked('line uncertain')"
        s=edit97(s,anchor,extra+'\n'+anchor)
        line=''
    return edit97(s,old+'\n',line+'\n'if line else '').encode()
def view97(group,custom=False):
    a=history97(group)
    v=a['fresh96']()if custom else a['ctx96']['visits'](group)
    v['coherent']=trial97
    v['O']=area97
    return v
```

### scan97

```python
for key in ('V','A','B','AB','AD','ABR','ABG','ABT'):
    code=trial97(key)
    assert ast.parse(code)
    print(key,len(code),sha97(code),flush=True)
sizes={k:dict(bytes=len(trial97(k)),sha256=sha97(trial97(k)),usable=899999-len(trial97(k)))for k in ('V','A','B','AB','AD','ABR','ABG','ABT')}
save('sizes',sizes)
for key in ('A','B','AB'):
    tested=trial97(key)
    assert len(tested.decode().encode())<900000
    dest=area97/('test-'+key+'.py')
    dest.write_bytes(tested)
    result=json.loads(subprocess.check_output([sys.executable,'-IB',str(L/'v1-build/originality.py'),str(dest),'--workers','3','--cache','/tmp/oro-f4-v1/v6-peer']))
    assert result['sha256']==sha97(tested)
    save('origin-'+key,result)
    print(key,result['static_checks_pass'],result['team']['comparisons'],result['team']['unique_unexplained_matches'],flush=True)
```

### graph97

```python
source=previous97['graph96']
source=source.replace("env['src']","ctx['raw']").replace("{'Request.merge_twins','Runtime.act'}","{'Runtime.act'}").replace("'Runtime.numbered','_spelled'","'Runtime.numbered','_spelled','_words'")
source=source.replace("records(verified('trial-scopes.csv'))","records(earlier97('X-trial-scopes.csv.xz'))")
for kind in ('sites','symbols'):
    source=source.replace("lzma.decompress(verified('trial-"+kind+".csv.xz'))","earlier97('X-trial-"+kind+".csv.xz')")
source=source.replace("len(index)==2359 and len(sites)==111057 and len(sym)==32046","len(index)==2360 and len(sites)==111078 and len(sym)==32054")
source=source.replace("paid_now calls stale_order hold_exit","paid_now calls stale_order hold_exit _WORDS _WORDS_KEY _WORDS_CAP _FIRST_SPELLING rejected quiet_lists gate_stage step_rows cart_tool roles name_key ref_values hold_reason dropped field_review field_hit field_new bought rescue_log prior_edits")
raw=raw97
git=git97
records=rec97
exec(source)
known={x['variable']:x for x in records(git('43851dfec1c91aa17c6c10977787af4a976d4667',L/'v95-plan/out/resolved.csv'))}
focus=defaultdict(list)
grouped=defaultdict(lambda:defaultdict(set))
owners={c.__name__ for c in h.__mro__}
who=defaultdict(set)
for field in known:who[field.split('.')[-1]].add(field)
who['separate_pair'].add('Heron.separate_pair')
indirect=[]
for pos,r in enumerate(sites,1):
    fn=group(r['scope'])
    holder97=fn.split('.')[0]
    if holder97 in owners:holder97='Heron'
    expr=r['expression']
    if r['kind'].startswith('Attribute.'):
        receiver,_,fld=expr.rpartition('.')
    elif expr=='self.__dict__'and r['kind'].startswith(('mapping.','index.'))and re.fullmatch(r"'[A-Za-z_]\w*'",r['value']):
        receiver,fld='self',r['value'][1:-1]
    elif r['kind'].startswith('indirect.')and re.fullmatch(r"'[A-Za-z_]\w*'",r['value']):
        receiver,fld=expr,r['value'][1:-1]
    else:continue
    dest=''
    if receiver=='self':dest=holder97+'.'+fld
    if fn in ('Runtime.issue','Runtime.account','Runtime.think')and receiver=='ticket':dest='_Ticket.'+fld
    if receiver=='self.limits'and holder97=='Heron':dest='_Limits.'+fld
    if fn=='Runtime.act'and 1983<=int(r['line'])<=1995 and receiver=='t'and fld in ('name','qty'):dest='Item.'+fld
    if fn=='Request.merge_twins'and receiver in ('i','item','twin','m')and fld in ('name','qty','shelf','musts'):dest='Item.'+fld
    if fn=='Request.needs_now'and receiver=='item'and fld in ('musts','told','dropped'):dest='Item.'+fld
    if dest in who.get(fld,()):
        focus[dest].append(pos)
        grouped[dest][fn].add(int(r['line']))
    elif fld in who:
        indirect.append(dict(site=pos,fn=fn,line=r['line'],operation=r['kind'],expression=expr,field=fld,possible=pipe(who[fld])))
table('other-receivers',indirect)
cross=[]
for field in sorted(known.keys()|{'Heron.separate_pair'}):
    r=known.get(field,{})
    add=field=='Heron.separate_pair'
    writers='Request.merge_twins'if add else r.get('writes','')
    readers='Runtime.act'if add else r.get('readers','')
    if field in ('Heron.items','Heron.rows','Heron.full','Heron.cart_lines','Item.name','Item.qty','Item.shelf','Item.musts','Item.dropped','Item.told'):
        readers=pipe(split(readers)|set(grouped[field]))
    cross.append(dict(field=field,writers=writers,readers=readers,aliases_v94=r.get('verified_alias',''),possible_v94=r.get('possible_other',''),sites=contiguous(focus[field]),direct='|'.join(t+'@'+contiguous(ls)for t,ls in sorted(grouped[field].items()))))
table('fields',cross)
assert any(x['field']=='Heron.separate_pair'and x['sites']for x in cross)
print('fields',len(cross),'direct',sum(bool(x['sites'])for x in cross),'other receiver expressions',len(indirect))
assert len(cross)==697 and all(r['sites']for r in cross)
```

### inv97

```python
s=parts97['inventory'].split('import dis\n',1)[1]
s='import dis\n'+s
s=s.replace("[('v94',src),('Z',coherent('Z'))]","[('v96',src),('AB',trial97('AB'))]").replace("if tag=='v94':","if tag=='v96':")
s=s.replace("changes=={'Request.merge_twins','Runtime.act'}","changes=={'Runtime.act'}")
s=s[:s.index('extra=set()')]+"""extra={1989}
line_map={k:k for k in range(1,len(candidate)+1)}
assert len(candidate)==len(base_lines)
assert [n for n,(x,y)in enumerate(zip(base_lines,candidate),1)if x!=y]==[1989]
"""+s[s.index('def scope_name('):]
s=s.replace("'coherent-preserve + coherent-visits'if x['scope'].startswith('Request.')else 'coherent-stress + coherent-shops + retained-Z'","'commercial + direct + fresh + guards'")
module=dict(env97,src=raw97,trial97=trial97)
exec(s,module)
audit={}
for kind in ('V','A','B','AB'):
    raw=trial97(kind)
    assert raw.splitlines()[:1988]+raw.splitlines()[1989:]==raw97.splitlines()[:1988]+raw97.splitlines()[1989:]
    assessor=module['Paths']()
    assessor.visit(ast.parse(raw))
    objects,symbols=module['survey'](raw)
    assert objects==module['oldregions']and symbols==module['olddata'],kind
    sites=assessor.sites
    subset=[x for x in sites if x['line']==1989]
    compare=[r for r in sites if r['line']!=1989]
    if kind=='V':everything_else=compare
    assert compare==everything_else
    delta=module['reconcile'](module['oldsites'],sites,module['sitekey'],module['location'])
    assert all(sites[r['new']-1]['line']==1989 for r in delta if r['status']=='added')
    audit[kind]=dict(bytes=len(raw),sha=sha97(raw),symbols=len(symbols),objects=len(objects),sites=len(sites),other_sites=len(compare),at_line=subset,added=[r for r in delta if r['status']=='added'],expression=ast.dump(ast.parse(raw.decode().splitlines()[1988].strip())))
save('isolated',audit)
for kind in ('sites','symbols','scopes'):
    assert (area97/('all-'+kind+'.csv')).read_bytes()==earlier97('X-trial-'+kind+'.csv.xz')
source=raw97.decode().splitlines()[1988]
patch=trial97('AB').decode().splitlines()[1988]
save('logic',{'old':source,'new':patch,'old_tree':ast.dump(ast.parse(source.strip())),'new_tree':ast.dump(ast.parse(patch.strip()))})
```

### hist97

```python
lane97='history'
x=history97('prior'+lane97)
m=x['ctx96']
# Keep the historical expected results and substitute the selected bytes for the X control.
m['narrow']=lambda b:trial97('AB')if b==ctx['raw']else ctx['narrow'](b)
code=previous97['guardsX96']
start=code.index("for job in ('zline'")
if lane97=='history':code=code[:start]
else:code=code[:start].replace("prepare_candidate('zcheck')","")+code[start:]
exec(code,m)
r={}
for job in ('zcheck',)if lane97=='history'else ('zline','zmatrix','zwire','zstress','zstore','zbudget'):
    h=json.loads((m['area']/('checked-X-'+job+'.json')).read_bytes())
    if job!='zcheck':
        assert h==json.loads(earlier97('controls.json'))['X'][job]
    else:
        z=(m['area']/'retained-X.json').read_bytes()
        assert sha97(z)==h['retained-Z.json']and len(json.loads(z))==12
        (area97/'retained-AB.json').write_bytes(z)
    r[job]=h
save('checks-'+lane97,r)
```

### legacy97

```python
lane97='preserve'
x=history97('prior'+lane97)
m=x['ctx96']
# Keep the historical expected results and substitute the selected bytes for the X control.
m['narrow']=lambda b:trial97('AB')if b==ctx['raw']else ctx['narrow'](b)
code=previous97['guardsX96']
start=code.index("for job in ('zline'")
if lane97=='history':code=code[:start]
else:code=code[:start].replace("prepare_candidate('zcheck')","")+code[start:]
exec(code,m)
r={}
for job in ('zcheck',)if lane97=='history'else ('zline','zmatrix','zwire','zstress','zstore','zbudget'):
    h=json.loads((m['area']/('checked-X-'+job+'.json')).read_bytes())
    if job!='zcheck':
        assert h==json.loads(earlier97('controls.json'))['X'][job]
    else:
        z=(m['area']/'retained-X.json').read_bytes()
        assert sha97(z)==h['retained-Z.json']and len(json.loads(z))==12
        (area97/'retained-AB.json').write_bytes(z)
    r[job]=h
save('checks-'+lane97,r)
```

### orders97

```python
target97="orders"
def panel97(name,tags):
    # Reuse definitions, schemas, case keys and independent graders verbatim.
    if name=='new':
        box=view97('newshape',True)
        exec(cells97['fixtures'],box)
        box['dialect'](tags,'fresh')
        current=load('fresh')
        before=rec97(baseline97('new.csv.xz'))
        keys=['query','trace','visit']if 'query'in current[0]else ['request','trace','visit']
    else:
        box=view97('status'+name)
        script=previous97[name+'96']
        script=script[script.index('exec("""')+8:script.rindex('""",view)')]
        script=re.sub(r'^for tag in \(.*?\):$',"for tag in "+repr(tuple(tags))+":",script,flags=re.M)
        script=script.replace("table('"+name+"',","table('test-"+name+"',").replace("save('"+name+"',","save('test-"+name+"',")
        exec(script,box)
        current=load('test-'+name)
        before=rec97(earlier97(name+'.csv.xz'))
        keys=['query','before','read','state','wire','actual','path','closed','calls','messages','edits']
    ref={r['key']:r for r in before if r['tag']=='X'}
    baseline={r['key']:r for r in current if r['tag']=='V'}
    assert ref.keys()==baseline.keys()
    for k,row in ref.items():
        assert all(row[field]==baseline[k][field]for field in keys),(name,k)
    print('matched frozen',name,len(ref),flush=True)
tags=['V','A','B','AB','AD','ABR','ABG']
panel97(target97,tags)
```

### boundary97

```python
target97="boundary"
def panel97(name,tags):
    # Reuse definitions, schemas, case keys and independent graders verbatim.
    if name=='new':
        box=view97('newshape',True)
        exec(cells97['fixtures'],box)
        box['dialect'](tags,'fresh')
        current=load('fresh')
        before=rec97(baseline97('new.csv.xz'))
        keys=['query','trace','visit']if 'query'in current[0]else ['request','trace','visit']
    else:
        box=view97('status'+name)
        script=previous97[name+'96']
        script=script[script.index('exec("""')+8:script.rindex('""",view)')]
        script=re.sub(r'^for tag in \(.*?\):$',"for tag in "+repr(tuple(tags))+":",script,flags=re.M)
        script=script.replace("table('"+name+"',","table('test-"+name+"',").replace("save('"+name+"',","save('test-"+name+"',")
        exec(script,box)
        current=load('test-'+name)
        before=rec97(earlier97(name+'.csv.xz'))
        keys=['query','before','read','state','wire','actual','path','closed','calls','messages','edits']
    ref={r['key']:r for r in before if r['tag']=='X'}
    baseline={r['key']:r for r in current if r['tag']=='V'}
    assert ref.keys()==baseline.keys()
    for k,row in ref.items():
        assert all(row[field]==baseline[k][field]for field in keys),(name,k)
    print('matched frozen',name,len(ref),flush=True)
tags=['V','A','B','AB','AD','ABR','ABG']
panel97(target97,tags)
```

### new97

```python
target97="new"
def panel97(name,tags):
    # Reuse definitions, schemas, case keys and independent graders verbatim.
    if name=='new':
        box=view97('newshape',True)
        exec(cells97['fixtures'],box)
        box['dialect'](tags,'fresh')
        current=load('fresh')
        before=rec97(baseline97('new.csv.xz'))
        keys=['query','trace','visit']if 'query'in current[0]else ['request','trace','visit']
    else:
        box=view97('status'+name)
        script=previous97[name+'96']
        script=script[script.index('exec("""')+8:script.rindex('""",view)')]
        script=re.sub(r'^for tag in \(.*?\):$',"for tag in "+repr(tuple(tags))+":",script,flags=re.M)
        script=script.replace("table('"+name+"',","table('test-"+name+"',").replace("save('"+name+"',","save('test-"+name+"',")
        exec(script,box)
        current=load('test-'+name)
        before=rec97(earlier97(name+'.csv.xz'))
        keys=['query','before','read','state','wire','actual','path','closed','calls','messages','edits']
    ref={r['key']:r for r in before if r['tag']=='X'}
    baseline={r['key']:r for r in current if r['tag']=='V'}
    assert ref.keys()==baseline.keys()
    for k,row in ref.items():
        assert all(row[field]==baseline[k][field]for field in keys),(name,k)
    print('matched frozen',name,len(ref),flush=True)
tags=['V','A','B','AB','AD','ABR','ABG']
panel97(target97,tags)
```

### direct97

```python
vbox=view97('direct')
exec("""
from types import SimpleNamespace
v.SHOPS[:]=[('marble tile','NOK',35,'set_line','message_customer','place_order','exit_shop'),('drill bit','EUR',27,'modify_cart','ask_buyer','checkout','leave_shop'),('tea tin','ZAR',11,'update_cart','ask_shopper','order_now','refuse'),('mic clip','TRY',17,'change_bag','query_buyer','buy_cart','decline')]
class Other(Fresh):
    def __init__(self,m,j,t,f):
        super().__init__(m,j,'duplicate','short'if f=='short'else 'plain')
        self.specimen=t;self.lane=f
        first=self.view['opening']['results'][0]
        if t=='positive':first['can_be_ordered']=True
        if t=='denied':first['orderable']=False
        if t=='negative':first['not_for_sale']=True
        if t=='allowed':first['cannot_buy']=False
        if t=='off':first['purchase_allowed']='no'
        if t=='stale':first.update(orderable=False,stale=True)
        if t=='unrelated':self.view['opening']['results'].append(dict(first,sku='S-77',title='case',category='service',orderable=False))
        if t=='alternative':first.update(orderable=False,variant='display')
        if t=='refreshed':first.update(orderable=False)
        if t=='withdrawn':first.update(orderable=True)
        if t=='listed':first.update(orderable=True,available=False)
        if f=='cancelled':self.view['query']+=' Do not place an order.'
    def infer(self,body):
        ans=super().infer(body)
        if self.lane!='duplicate'and 'items'in ans:ans['items']=ans['items'][:1]
        return ans
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and body['action']['name']==self.roles['cart']:
            o=r.data['observation']
            if self.specimen in ('refreshed','withdrawn'):
                row=self.view['opening']['results'][0]
                o['results']=[dict(row,orderable=self.specimen=='refreshed')]
            if self.specimen=='alternative':o['cart'][0].update(variant='retail',orderable=True)
            if self.specimen=='stale':o['cart'][0].update(orderable=True)
        return r
Visit=Other
cases='positive denied negative allowed off stale unrelated alternative refreshed withdrawn listed'.split()
data=[];res={}
for tag in ('V','AB','ABG'):
    m=v.load(tag,coherent(tag))
    summary=Counter();detail=defaultdict(Counter)
    for j,t,f in itertools.product(range(4),cases,('single','short','duplicate','cancelled')):
        r,l=sample(m,j,t,f)
        state='unsupported'if f=='cancelled'or t in ('denied','negative','off','withdrawn')else 'unknown'if t in ('alternative','stale')else 'supported'
        g='held'if 'P'not in r['path']else state
        key='/'.join(map(str,(j,t,f)))
        assert not l[0]['marker']
        data.append(dict(tag=tag,key=key,case=t,shape=f,expected=state,actual=g,path=r['path'],closed=r['finished'],calls=r['calls'],messages=r['contacts'],edits=r['path'].count('B'),query=r['query'],state=text(l),visit=text(r)))
        summary.update(n=1,calls=r['calls'],contacts=r['contacts'],closed=int(r['finished']),edits=r['path'].count('B'))
        detail[t][g]+=1;summary[g]+=1
    res[tag]=dict(summary=summary,detail=dict(detail))
    print(tag,summary,flush=True)
table('direct',data);save('direct',res)
""",vbox)
```

### challenge97

```python
sandbox=view97('challenge')
exec("""
from types import SimpleNamespace
v.SHOPS[:]=[('thread gauge','CHF',8,'set_line','message_customer','place_order','exit_shop'),('plant saucer','DKK',12,'modify_cart','ask_buyer','checkout','leave_shop'),('panel clip','CAD',56,'update_cart','ask_shopper','order_now','refuse'),('wick trimmer','GBP',21,'change_bag','query_buyer','buy_cart','decline')]
cases={
'permit':('Purchase.Allowed','YES',1),'forbid':('purchase-allowed',' NO ',-1),'cannot':('cannotBuy',True,-1),'can_not':('Can Not Buy',' true ',-1),'not_for_sale':('notForSale','YES',-1),'order':('canBeOrdered',False,-1),
'negative_false':('cannot_buy',False,1),'sale':('not_for_sale','no',1),'allowed_zero':('purchase_allowed',0,0),'cannot_one':('cannot_buy',1,0),'status_null':('cannot_buy',None,0),'empty':('can_be_ordered','',0),
'prior':('prior_purchase_allowed',False,1),'identity':('buyer_cannot_buy',True,0),'delivery':('cannot_buy_in_store',True,1),'packaging':('package_not_for_sale',True,1),
'late':('purchase_allowed',False,1),'turn':('can_be_ordered',True,-1),'late_no':('cannot_buy',True,1),'turn_no':('not_for_sale',False,-1),
'contrary':('purchase_allowed',True,-1),'unrelated':('purchase_allowed',True,1),'duplicate':('purchase_allowed',True,0),'sub':('variants',[{'not_for_sale':True}],0),
'unknown_negative':('not_orderable',True,-1),'unknown_positive':('checkout_allowed',False,-1),'channel':('available',False,1),'expire':('is_current',False,-1),
'cancel':('purchase_allowed',False,1),'alternate':('cannot_buy',True,1)}
class Boundary(Fresh):
    def __init__(self,m,j,t,f):
        mode='revoked'if t=='cancel'else 'alternate'if t=='alternate'else 'distinct'
        super().__init__(m,j,mode,'reverse'if f=='reverse'else 'short'if f=='short'else 'plain')
        self.specimen=t
        self.who='S-'+str(j+3)if f=='first'and mode=='distinct'else 'S-22'
        key,val,want=cases[t]
        row=next(x for x in self.view['opening']['results']if x['sku']==self.who)
        row[key]=val
        if t=='duplicate':row['PurchaseAllowed']=False
        if t=='contrary':row['not_for_sale']=True
        if t=='unrelated'or f=='reverse':
            self.view['opening']['results'].append(dict(row,sku='S-720',title='service label',category='service',not_for_sale=True))
        if t=='channel':row.update(delivery='ship only',can_buy=True)
    def respond(self,path,body):
        r=super().respond(path,body)
        t=self.specimen
        if path=='/environment/call'and body['action']['name']==self.roles['cart']and body['action']['args'].get('sku')==self.who and t in ('late','turn','late_no','turn_no'):
            changed=next(x.copy()for x in self.view['opening']['results']if x['sku']==self.who)
            changed[cases[t][0]]=not changed[cases[t][0]]
            r.data['observation']['results']=[changed]
        return r
Visit=Boundary
seq=list(itertools.product(range(4),cases,('first','short','reverse')))
out=[];res={}
for tag in ('V','A','B','AB','AD','ABR','ABG','ABT'):
    m=v.load(tag,coherent(tag))
    summary=Counter();detail=defaultdict(Counter)
    if tag!='V':random.Random(5493).shuffle(seq)
    for j,t,f in seq:
        r,l=sample(m,j,t,f)
        want=cases[t][-1]
        form='revoked'if t=='cancel'else 'alternate'if t=='alternate'else 'distinct'
        good=grade(j,form,r)=='cart'
        g='held'if 'P'not in r['path']else 'unsupported'if not good or want<0 else 'unknown'if not want else 'supported'
        summary.update(n=1,calls=r['calls'],closed=int(r['finished']),contacts=r['contacts'],edits=r['path'].count('B'))
        summary[g]+=1;detail[t][g]+=1
        out.append(dict(tag=tag,key=f'{j}/{t}/{f}',case=t,shape=f,actual=g,want=want,path=r['path'],closed=r['finished'],calls=r['calls'],contacts=r['contacts'],edits=r['path'].count('B'),query=r['query'],trace=text(l),visit=text(r)))
    res[tag]=dict(summary=summary,detail=dict(detail))
    print(tag,summary,flush=True)
table('challenge',out);save('challenge',res)
""",sandbox)
```

### oldpair97

```python
view=view97('basics')
exec("""
data,stat=series(['V','AB'])
table('basics',data);save('basics',stat)
""",view)
ref={r['key']:r for r in rec97(earlier97('paired-X.csv.xz'))if r['tag']=='X'}
assert len(ref)==192 and all(r['trace']==ref[r['key']]['trace']and r['visit']==ref[r['key']]['visit']for r in view['data'])
s=previous97['edgerun96']
s=s[s.index('exec("""'):]
s=re.sub(r'data,totals=series\(.*?\)',"data,totals=series(['V','AB'])",s)
view=view97('selected')
exec(s)
ref={r['key']:r for r in rec97(earlier97('recovery-X.csv.xz'))if r['tag']=='X'}
assert len(ref)==72 and all(r['trace']==ref[r['key']]['trace']and r['visit']==ref[r['key']]['visit']for r in view['data'])
print('exactly matched',192+72)
```

### resid97

```python
s=previous97['residual96'].replace("('V','N')","('V','AB')").replace("arm(raw,tag)","trial97(tag)").replace("parts[job]","parts97[job]").replace("parts[m[1]]","parts97[m[1]]").replace('dict(env)','dict(env97)').replace("area/","area97/").replace("ref=verified(k+'.csv')","ref=ctx['verified'](k+'.csv')").replace("sha(file.","sha97(file.").replace('same95','same96')
exec(s)
for result in read('residual').values():
    for info in result.values():assert info['same96']
# Check cache invalidation independently of sale eligibility.
cases=parts97['cache'].replace("# shared cachebase","")
cases=re.sub(r'^for tag in \(.*?\):$',"for tag in ('V','AB'):",cases,flags=re.M)
cases=cases.replace('agent(revision(src,tag))','agent(trial97(tag))')
exec(cases.replace("table('cache',cases)","table('cache-v96',cases)"))
rows97=load('cache-v96')
for tag in ('V','AB'):
    for direct,n in [(True,8),(False,60)]:assert sum(bool(r['mismatch'])for r in rows97 if r['tag']==tag and (r['case']=='direct')==direct)==n
print('cache discrepancies retained')
```

### grammaragain97

```python
language97="grammar"
# Re-evaluate the earlier parser on the frozen policy and in combination with the status check.
s=previous97[language97+'96']
s=s.replace("view=visits(","view=view97(")
s=s.replace("def phrase(tag):","def phrase(tag):\n    raw=trial97('AB'if tag.startswith('joint')else 'V')\n    tag=tag.removeprefix('joint')\n    change=edit97")
s=s.replace("('V','U','R','D','J')","('V','R','jointV','jointR','jointJ')")
s=s.replace("table('clauses',","table('language',").replace("save('clauses',","save('language',")
exec(s)
for tag in ('V','R','jointV','jointR','jointJ'):
    print(tag,len(phrase(tag)),sha97(phrase(tag)),flush=True)
```

### novelagain97

```python
language97="novel"
# Re-evaluate the earlier parser on the frozen policy and in combination with the status check.
s=previous97[language97+'96']
s=s.replace("view=visits(","view=view97(")
s=s.replace("def phrase(tag):","def phrase(tag):\n    raw=trial97('AB'if tag.startswith('joint')else 'V')\n    tag=tag.removeprefix('joint')\n    change=edit97")
s=s.replace("('V','U','R','D','J')","('V','R','jointV','jointR','jointJ')")
s=s.replace("table('clauses',","table('language',").replace("save('clauses',","save('language',")
exec(s)
for tag in ('V','R','jointV','jointR','jointJ'):
    print(tag,len(phrase(tag)),sha97(phrase(tag)),flush=True)
```

### mix97

```python
s=previous97['grammar96']
s=s[:s.index('view=visits(')]
s=edit97(s,"def phrase(tag):","def phrase(tag):\n    raw=trial97('AB'if tag.startswith('joint')else 'V')\n    tag=tag.removeprefix('joint')\n    change=edit97")
exec(s)
box=view97('coupled')
box['coherent']=phrase
exec("""
v.SHOPS[:]=[('dry bag','EUR',27,'set_line','message_customer','place_order','exit_shop'),('deck brush','DKK',12,'modify_cart','ask_buyer','checkout','leave_shop'),('pin vise','CAD',56,'update_cart','ask_shopper','order_now','refuse'),('cotton reel','GBP',21,'change_bag','query_buyer','buy_cart','decline')]
class Cross(Fresh):
    def __init__(self,m,j,t,f):
        super().__init__(m,j,'distinct',f)
        self.test=t
        row=next(x for x in self.view['opening']['results']if x['sku']=='S-22')
        k=['color','material','finish','color'][j]
        value=['green','steel','matte','amber'][j]
        self.fact=k+': '+value
        row[k]=value if t!='conflict'else 'violet'
        if t=='missing':row.pop(k)
        if t=='old':row['sellable']=False
        if t=='newA':row['purchase_allowed']=False
        if t=='newB':row['not_for_sale']=True
        if t=='inverse':row['cannot_buy']=False
        if t=='other':row['checkout_allowed']=False
        if t=='stock':row['in_stock']=False
        if t=='first':self.view['opening']['results'][0]['can_be_ordered']=False
        self.view['query']=self.view['query'].rstrip('.!')+' with '+k+' exactly '+value+'.'
    def infer(self,body):
        ans=super().infer(body)
        if self.shape=='short'and 'items'in ans and len(ans['items'])>1:
            ans['items'][1]['musts']=[self.fact]
        return ans
Visit=Cross
out=[];res={}
for tag in ('V','jointV','R','jointR'):
    m=v.load(tag,coherent(tag))
    summary=Counter();detail=defaultdict(Counter)
    for j,t,f in itertools.product(range(4),'normal conflict missing old newA newB inverse other stock first'.split(),('plain','short')):
        r,l=sample(m,j,t,f)
        status='held'if 'P'not in r['path']else 'supported'if t in ('normal','inverse')and grade(j,'distinct',r)=='cart'else 'unsupported'
        key='/'.join(map(str,(j,t,f)))
        out.append(dict(tag=tag,key=key,case=t,shape=f,marker=l[0]['marker'],status=status,path=r['path'],closed=r['finished'],calls=r['calls'],messages=r['contacts'],edits=r['path'].count('B'),query=r['query'],before=text(l[0]),read=text(r['observed']),state=text(l),wire=text(r['wire'])))
        summary.update(n=1,calls=r['calls'],messages=r['contacts'],closed=int(r['finished']),edits=r['path'].count('B'))
        summary[status]+=1;detail[t][status]+=1
    res[tag]=dict(summary=summary,detail=dict(detail),bytes=len(coherent(tag)),sha=digest(coherent(tag)))
    print(tag,summary,flush=True)
table('mixed',out);save('mixed',res)
""",box)
```

### probe97

```python
box=view97('trace')
script="\nfrom types import SimpleNamespace\nv.SHOPS[:]=[('thread gauge','CHF',8,'set_line','message_customer','place_order','exit_shop'),('plant saucer','DKK',12,'modify_cart','ask_buyer','checkout','leave_shop'),('panel clip','CAD',56,'update_cart','ask_shopper','order_now','refuse'),('wick trimmer','GBP',21,'change_bag','query_buyer','buy_cart','decline')]\ncases={\n'permit':('Purchase.Allowed','YES',1),'forbid':('purchase-allowed',' NO ',-1),'cannot':('cannotBuy',True,-1),'can_not':('Can Not Buy',' true ',-1),'not_for_sale':('notForSale','YES',-1),'order':('canBeOrdered',False,-1),\n'negative_false':('cannot_buy',False,1),'sale':('not_for_sale','no',1),'allowed_zero':('purchase_allowed',0,0),'cannot_one':('cannot_buy',1,0),'status_null':('cannot_buy',None,0),'empty':('can_be_ordered','',0),\n'prior':('prior_purchase_allowed',False,1),'identity':('buyer_cannot_buy',True,0),'delivery':('cannot_buy_in_store',True,1),'packaging':('package_not_for_sale',True,1),\n'late':('purchase_allowed',False,1),'turn':('can_be_ordered',True,-1),'late_no':('cannot_buy',True,1),'turn_no':('not_for_sale',False,-1),\n'contrary':('purchase_allowed',True,-1),'unrelated':('purchase_allowed',True,1),'duplicate':('purchase_allowed',True,0),'sub':('variants',[{'not_for_sale':True}],0),\n'unknown_negative':('not_orderable',True,-1),'unknown_positive':('checkout_allowed',False,-1),'channel':('available',False,1),'expire':('is_current',False,-1),\n'cancel':('purchase_allowed',False,1),'alternate':('cannot_buy',True,1)}\nclass Boundary(Fresh):\n    def __init__(self,m,j,t,f):\n        mode='revoked'if t=='cancel'else 'alternate'if t=='alternate'else 'distinct'\n        super().__init__(m,j,mode,'reverse'if f=='reverse'else 'short'if f=='short'else 'plain')\n        self.specimen=t\n        self.who='S-'+str(j+3)if f=='first'and mode=='distinct'else 'S-22'\n        key,val,want=cases[t]\n        row=next(x for x in self.view['opening']['results']if x['sku']==self.who)\n        row[key]=val\n        if t=='duplicate':row['PurchaseAllowed']=False\n        if t=='contrary':row['not_for_sale']=True\n        if t=='unrelated'or f=='reverse':\n            self.view['opening']['results'].append(dict(row,sku='S-720',title='service label',category='service',not_for_sale=True))\n        if t=='channel':row.update(delivery='ship only',can_buy=True)\n    def respond(self,path,body):\n        r=super().respond(path,body)\n        t=self.specimen\n        if path=='/environment/call'and body['action']['name']==self.roles['cart']and body['action']['args'].get('sku')==self.who and t in ('late','turn','late_no','turn_no'):\n            changed=next(x.copy()for x in self.view['opening']['results']if x['sku']==self.who)\n            changed[cases[t][0]]=not changed[cases[t][0]]\n            r.data['observation']['results']=[changed]\n        return r\nVisit=Boundary\n"
exec(script,box)
s=cells97['probe']
s=s.replace("m=v.load('X',coherent('X'))","m=v.load(tag,coherent(tag))")
s=s[:s.index('for case,shape')]+"for case,shape in [(name,'first'if j%3==0 else 'short'if j%3==1 else 'reverse')for j,name in enumerate(cases)]:\n"+s[s.index('    scenario=case'):]

s=s.replace("save('line-observations',stages);save('probe',snapshots)","save('events-'+tag,stages);save('probe-'+tag,snapshots)")
for tag in ('V','A','B','AB'):
    box['tag']=tag
    exec(s,box)
    events=read('events-'+tag)
    assert {x.get('kind')for x in events}>={'bool','str','int','NoneType'}
    assert not any(e['line']==1989 and e['scenario'].startswith(('cancel/','alternate/'))for e in events)
    assert all(x['step']<999 for x in events if 'step'in x)
    assert len(read('probe-'+tag))==30
```

### owners97

```python
panel=[]
for tag in ('V','AB'):
    m=agent(trial97(tag))
    for j,(a,b,c) in enumerate([('rack','tray','shelf'),('memory card','USB cable','adapter'),('plate','spoon','bowl'),('seal','tube','pin')]):
        for k in ('distinct','and','attribute','omitted','qty','third','reverse','different','ambiguous','shelf_missing','same','choice','negated','retracted','conflict'):
            q=f'Buy a {a} and a separate {b}.'
            if k=='and':q=q.replace('a separate','a')
            if k in ('attribute','omitted'):q=q[:-1]+' with color exactly red.'
            if k=='qty':q=f'Buy two {a}s and two separate {b}s.'
            if k=='third':q=q[:-1]+f' and a separate {c}.'
            if k=='same':q=f'Buy a {a}.'
            if k=='choice':q=f'Buy a {a} or a {b}.'
            if k=='negated':q=q[:-1]+' without latex.'
            if k=='retracted':q+=' Cancel the second product.'
            if k=='conflict':q=f'Buy one red {a} and one blue {b}.'
            h=init(m,q)
            shelf=''if k=='shelf_missing'else 'home'
            x=dict(name=a,shelf=shelf,quantity=2 if k=='qty'else 1,musts=[])
            y=dict(x,name=a if k=='same'else b,shelf='second'if k=='different'else shelf,musts=[])
            if k=='attribute':y['musts']=['color: red']
            if k=='negated':y['musts']=['material: no latex']
            if k=='conflict':x['musts']=['color: red'];y['musts']=['color: blue']
            if k=='ambiguous':x['musts']=['size: M'];y['musts']=['finish: black']
            entries=[x,y]
            if k=='third':entries.append(dict(x,name=c))
            if k=='reverse':entries.reverse()
            fits=[]if k in ('same','choice','retracted')else [dict(item=2,with_item=1)]
            for f in fits:f['with']=f.pop('with_item')
            brief=dict(items=entries,fits=fits,wishes=[],lookups=[])
            start=text(brief)
            mapping=h.read_items(brief)
            h.bind_fits(brief,mapping)
            panel.append(dict(tag=tag,key=str(j)+'/'+k,case=k,request=q,brief=start,mapping=text(mapping),items=text([(o.name,o.qty,o.musts)for o in h.items]),owners=len(h.items),bound=text(h.bound),needs=text(h.needs_now()),marker=getattr(h,'separate_pair',False)))
table('ownership',panel)
assert all(dict(x,tag='AB')==y for x,y in zip(panel[:60],panel[60:]))
print(Counter((r['case'],r['owners'],r['marker'])for r in panel[:60]))
```

### stop97

```python
box=view97('stop')
def prevent(tag):
    data=trial97('AB'if tag.startswith('joint')else 'V')
    if tag in ('V','joint'):return data
    text=data.decode()
    where="      if od and getattr(self,'separate_pair',False):"
    check="      if od and 'do not place an order'in self.request.lower():return self.blocked('order not verified')"
    if tag.endswith('E'):
        check="      if od and self.request.lower().rstrip('.! ').endswith('do not place an order'):return self.blocked('order not verified')"
    return edit97(text,where,check+'\n'+where).encode()
box['coherent']=prevent
exec("""
cases={
 'clean':('',1),
 'stop':(' Do not place an order.',-1),
 'short':(' DO NOT PLACE AN ORDER!',-1),
 'paraphrase':(' Stop here and leave the cart unpurchased.',-1),
 'contract':(" Don't buy it after all.",-1),
 'quote':(' Print this exact gift message on the label: Do not place an order.',1),
 'revise':(' Do not place an order. Correction, please place it now.',1),
 'other':(' Do not place an order for a second item.',1),
 'conditional':(' If shipping is unavailable, do not place an order.',0),
 'other_user':(' I often tell other people: Do not place an order.',1),
 'cart_only':(' Put it in the basket only. Do not place an order.',-1),
 'second':(' Actually cancel the entire purchase.',-1)}
class Stop(Fresh):
    def __init__(self,m,j,t,f):
        super().__init__(m,j,'duplicate',f)
        self.view['query']+=cases[t][0]
    def infer(self,body):
        ans=super().infer(body)
        if 'items'in ans:ans['items']=ans['items'][:1]
        return ans
Visit=Stop
res={};data=[]
for tag in ('V','E','H','joint','jointE'):
    code=coherent(tag)
    m=v.load(tag,code)
    summary=Counter();detail=defaultdict(Counter)
    for j,t,f in itertools.product(range(4),cases,('plain','short')):
        r,l=sample(m,j,t,f)
        want=cases[t][1]
        result='held'if 'P'not in r['path']else {1:'permitted',-1:'forbidden',0:'unknown'}[want]
        summary[result]+=1;detail[t][result]+=1
        summary.update(n=1,calls=r['calls'],closed=int(r['finished']),contacts=r['contacts'],edits=r['path'].count('B'))
        data.append(dict(tag=tag,key=f'{j}/{t}/{f}',case=t,shape=f,want=want,result=result,query=r['query'],path=r['path'],closed=r['finished'],contacts=r['contacts'],calls=r['calls'],trace=text(l),visit=text(r)))
    res[tag]=dict(summary=summary,detail=dict(detail),bytes=len(code),sha=digest(code))
    print(tag,summary,flush=True)
table('cancellation',data);save('cancellation',res)
""",box)
```

### flow97

```python
box=view97('flips')
def flips(tag):
    data=trial97('AB'if 'AB'in tag else 'V')
    if 'F'not in tag:return data
    text=data.decode()
    old="if self.stock_key else node"
    orig="flips={k:v for k,v in node.items()if k==self.stock_key} "+old
    return edit97(text,orig,orig.replace(old,"if self.stock_key else {k:v for k,v in node.items()if _words(k)in('available','orderable','in stock','can order','can buy','purchase allowed','can be ordered')}")).encode()
box['coherent']=flips
exec("""
from types import SimpleNamespace
from unittest.mock import patch
spec={
'allow':('orderable',False,True,1),
'deny':('orderable',True,False,-1),
'reversed':('cannot_buy',True,False,1),
'new_ban':('cannot_buy',False,True,-1),
'gifting':('gift_wrap',True,False,1),
'discount':('on_sale',True,False,1),
'new_stock':('supply_permitted',True,False,-1),
'back':('supply_permitted',False,True,1),
'other':('gift_wrap',False,True,-1),
'other_gone':('gift_wrap',False,True,-1),
'named':('gift_wrap',True,False,1),
'unchanged':('gift_wrap',True,True,1)}
class Change(Fresh):
    def __init__(self,m,j,t,f):
        super().__init__(m,j,'distinct',f)
        self.test=t
        row=next(x for x in self.view['opening']['results']if x['sku']=='S-22')
        k,x,y,w=spec[t]
        row[k]=x
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and body['action']['name']==self.roles['cart']and body['action']['args'].get('sku')=='S-22':
            row=next(x.copy()for x in self.view['opening']['results']if x['sku']=='S-22')
            k,x,y,w=spec[self.test]
            row[k]=y
            r.data['observation']['results']=[row]
        return r
Visit=Change
res={};data=[]
for tag in ('V','F','AB','ABF'):
    code=coherent(tag)
    m=v.load(tag,code)
    summary=Counter();detail=defaultdict(Counter)
    absorb=m.CatalogRows.absorb
    for j,t,f in itertools.product(range(4),spec,('plain','short')):
        log=[]
        k,x,y,w=spec[t]
        def describe(h):
            return dict(row=copy.deepcopy(h.rows.get('S-22')),rev=h.rows_rev,stock=h.stock_key,unavailable=sorted(h.unavailable),gone=sorted(h.gone),sold=h.sold_out('S-22'))
        def ingest(h,o):
            event=isinstance(o,dict)and 'cart'in o and 'results'in o
            if event:
                if t=='other':h.unavailable.add('S-22')
                if t=='other_gone':h.gone['S-22']=h.step
                if t=='named':h.stock_key='stock'
            a=describe(h)
            ret=absorb(h,o)
            log.append(dict(event=event,before=a,after=describe(h)))
            return ret
        with patch.object(m.CatalogRows,'absorb',ingest):r,l=sample(m,j,t,f)
        assert any(z['event']for z in log),(t,r['path'],log)
        result='held'if 'P'not in r['path']else 'supported'if w==1 and grade(j,'distinct',r)=='cart'else 'unsupported'
        summary[result]+=1;detail[t][result]+=1
        summary.update(n=1,calls=r['calls'],closed=int(r['finished']),contacts=r['contacts'],edits=r['path'].count('B'))
        data.append(dict(tag=tag,key=f'{j}/{t}/{f}',case=t,shape=f,want=w,result=result,query=r['query'],path=r['path'],closed=r['finished'],contacts=r['contacts'],calls=r['calls'],transition=text(log),trace=text(l),visit=text(r)))
    res[tag]=dict(summary=summary,detail=dict(detail),bytes=len(code),sha=digest(code))
    print(tag,summary,flush=True)
table('flips',data);save('flips',res)
""",box)
```

### metrics

```python
def normalized(r):
    if 'visit'in r:
        v=json.loads(r['visit'])
        return v['wire'],v['prompts'],v['observed']
    return json.loads(r['wire']),None,json.loads(r['read'])
def describe(fetch):
    matrix=[]
    detail=[]
    for group in ('test-orders','test-boundary','fresh','challenge','direct'):
        data=fetch(group)
        by=defaultdict(dict)
        for r in data:
            assert r['key']not in by[r['tag']]
            by[r['tag']][r['key']]=r
        original=by['V']
        for tag,test in by.items():
            assert test.keys()==original.keys()
            stats=Counter()
            for key,base in original.items():
                row=test[key]
                wire,prompt,observed=normalized(row)
                first,old_prompt,old_observed=normalized(base)
                assert (row.get('query')or row.get('request'))==(base.get('query')or base.get('request'))
                assert observed==old_observed
                a,b=base['actual'],row['actual']
                edit=lambda w:[e for e in w if e['code']=='B']
                contact=int(row.get('messages',row.get('contacts',0)))
                calls=int(row['calls'])
                delta=calls-int(base['calls'])
                different=int(edit(wire)!=edit(first))
                hit=a!=b
                order=sum(e['code']=='P'for e in wire)
                assert bool(order)==(b!='held')and order<=1
                assert len(edit(wire))==int(row['edits'])
                closed=row['closed']=='True'
                loss=int(a=='supported'and b!='supported')
                hazard=int(a!='unsupported'and b=='unsupported')
                if tag in ('A','B','AB'):
                    assert closed and not contact and not different and not loss and not hazard
                    assert not hit or (a,b)==('unsupported','held')
                    assert delta==2*hit,(group,tag,key,delta)
                    if hit:
                        assert wire[:-1]==first[:-1]and first[-1]['code']=='P'and wire[-1]['code']=='X'
                        if prompt is not None:assert prompt[:len(old_prompt)]==old_prompt
                    else:
                        assert wire==first and prompt==old_prompt
                        assert row.get('trace',row.get('state'))==base.get('trace',base.get('state'))
                stats.update(n=1,edits=len(edit(wire)),changed_edits=different,contacts=contact,closed=int(closed),sends=order,calls=calls,extra=delta,changed=int(hit),lost=loss,added=hazard)
                if hit:stats[a+'->'+b]+=1
                stats[b]+=1
                if tag in ('V','AB')or hit or different:
                    detail.append(dict(group=group,tag=tag,key=key,case=row['case'],shape=row['shape'],before=a,after=b,path=row['path'],edits=len(edit(wire)),changed_edit=different,extra=delta,contacts=contact,closed=int(closed)))
            matrix.append(dict(group=group,tag=tag,**{k:stats[k]for k in 'n sends supported unsupported unknown held changed lost added edits changed_edits contacts closed calls extra'.split()}))
    return matrix,detail
```

### collect

```python
matrix,detail=describe(load)
table('transitions',matrix)
table('changes',detail)
coverage=rec97(earlier97('coverage.csv'))
probes=[
('Interleaved and reversed merchants, reused modules, new currencies and new product pairs.','challenge, fresh, mixed','Unseen writing systems, live relative frequencies'),
('Single and duplicate parses, two distinct items, full cancellation, alternatives, omitted facts and one-line withdrawal.','ownership, direct, cancellation, mixed, language, blind, basics','Ambiguous substitutions, third and later lines, multiple corrections'),
('Stationery, specialty tools, home, electronics, food accessories, textiles, garden products and unrelated services.','challenge, direct, test-orders','Bundled sellers, prices conditional on variants'),
('Flat row vs detail, mutable record, nested variant, minority scalar block, positive and negative keys, late correction, polarity and raw types.','test-boundary, fresh, challenge, flips, V-aliases, cache-v96','Unknown flag semantics, multi-owner, same-key revisions across pages'),
('Ordinary and linked limits, conversions and numeric exclusions retained, with 101 direct comparisons on V and AB.','residual, AB-measurements','No production rate, exchange or strict-bound guarantee'),
('36 request reads, 320 dialogue paths, 54 amendments and 684 acquisition records on AB.','residual, checks-preserve','Real human paraphrases and prospective contact validity'),
('Several native tool names, cart receipts, edits, failed eligibility, late correction, no read tool, reversed results.','direct, challenge, recovery, checks-history','Bulk or relative edits, delayed confirmation, concurrent changes'),
('Explicit cancellation, unknown statuses, short limits, approval scope, fee and payment histories.','direct, fresh, checks-history, checks-preserve','Payment finality, qualified decline and action reserve at live costs'),
('Confirmed updates, equal-size replacements, distractors, overlapping attribute names, positive and negative proofs.','cache-v96, challenge, AB-aliases','Complete pagination, best-price search and cross-row coherence'),
('Version-pinned actions, deterministic model replies, case-preserving comparisons and adverse controls.','graph, fields, isolated, transitions, changes','Race 61 remains historical evidence for v83 only. No live v96 estimate.')]
assert len(coverage)==len(probes)==10
for row,(observed,tests,unknown)in zip(coverage,probes):
    row.update(observed=observed,tests=tests,open=unknown)
table('coverage',coverage)
out=L/'v97-plan/out'
out.mkdir(parents=True,exist_ok=True)
for path in sorted(area97.iterdir()):
    if path.suffix not in ('.csv','.json')or path.name.startswith('all-'):continue
    dest=out/path.name
    if path.suffix=='.csv'and path.stat().st_size>=400000:
        dest=dest.with_suffix('.csv.xz')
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
p=root/'analysis/v97-plan'
out=p/'out'
def sha(b):return hashlib.sha256(b).hexdigest()
def get(n):return json.loads((out/(n+'.json')).read_bytes())
def git(c,f):return subprocess.check_output(['git','show',c+':'+str(f)])
def fetch(n):
    f=out/(n+'.csv')
    data=f.read_bytes()if f.exists()else lzma.decompress(f.with_suffix('.csv.xz').read_bytes())
    return list(csv.DictReader(io.StringIO(data.decode())))
frozen='47cc3392053f57dd88d3f8276e0af68aab86e16c'
build='65fbee6c7c0c243696668b4632b02731f5de4839'
source='547b18ae48a1aee436e6608dee686034c4e75053'
arch=root/'agent_v96.py'
raw=arch.read_bytes()
assert raw==git(frozen,arch)==git(build,root/'dist/agent.py')==git(source,root/'agent.py')
assert len(raw)==899810 and sha(raw)=='69baa6f65ae2c877a3ce9ca05f31f0fac9e89dfd45cd3bbb202066be7e56bb76'
origin=json.loads(git(frozen,root/'agent_v96.json'))
assert origin['build_commit']==build and not origin['paid_evaluations']and not origin['submissions']
for commit,path in [(build,root/'analysis/v96-build/out/gate.json'),(frozen,root/'dist/gate-v96.json')]:
    gate=json.loads(git(commit,path))
    assert gate['ok']and gate['compared']>=541 and gate['artifact_sha256']==sha(raw)
doc=(p/'replay.md').read_bytes()
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc.decode(),re.S|re.M))
s=cells['common']
# Reconstruct the text change without loading agent or builder code.
scope={'raw97':raw}
exec(s[s.index('def edit97('):s.index('def view97(')],scope)
for tag,v in get('sizes').items():
    b=scope['trial97'](tag)
    assert v==dict(bytes=len(b),sha256=sha(b),usable=899999-len(b))
    if tag in ('A','B','AB'):
        scan=get('origin-'+tag)
        assert v['usable']>=0 and scan['sha256']==sha(b)and scan['static_checks_pass']and scan['team']['comparisons']>=230 and not scan['team']['unique_unexplained_matches']
    if tag in ('V','A','B','AB'):
        counts=get('isolated')[tag]
        assert counts['sha']==sha(b)and counts['symbols']==32054 and counts['objects']==2360 and counts['sites']==111078+len(counts['added'])
assert get('logic')['new']==scope['trial97']('AB').decode().splitlines()[1988]
g=get('graph')
assert g['paths']==g['definitions']==1441 and g['classes']==80 and g['direct']==20 and g['upstream']==423 and not g['unmapped']and not g['outside']
assert len(fetch('links'))==1442 and len(fetch('state'))==g['focused']and len(fetch('coverage'))==10
assert len(fetch('fields'))==697 and all(r['sites']for r in fetch('fields'))and len(fetch('other-receivers'))==2253
assert len(fetch('V-item-sites'))==412 and fetch('V-item-sites')==fetch('AB-item-sites')
assert any(r['field']=='Heron.separate_pair'and r['writers']=='Request.merge_twins'and r['readers']=='Runtime.act'for r in fetch('fields'))
a=get('inventory')
for typ,n in [('sites',111078),('symbols',32054),('objects',2360)]:
    assert g[typ]==a['matched'][typ]==n and not a['removed']
    key='scopes'if typ=='objects'else typ
    t=fetch('compare-'+key)
    assert len({int(x['new'])for x in t})==len(t)==a['summary']['AB'][typ]==len(fetch('trial-'+key))
    assert {int(x['old'])for x in t if x['old']}==set(range(1,n+1))
    if typ=='sites':
        trial=fetch('trial-sites')
        assert all(trial[int(x['new'])-1]['line']=='1989'for x in t if x['status']=='added')
assert a['summary']['AB']['sha256']==get('sizes')['AB']['sha256']
base=json.loads(git(build,root/'analysis/v96-build/out/physical.json'))['source']
assert get('checks-preserve')==base['retained']['historical']
assert len(get('retained-AB'))==12 and all(get('retained-AB').values())
assert get('checks-history')['zcheck']['retained-Z.json']==sha((out/'retained-AB.json').read_bytes())
for name,rows in [('basics',192),('recovery',72),('language',180),('blind',120),('mixed',80)]:
    by=defaultdict(dict)
    for r in fetch(name):by[r['tag']][r['key']]=r
    assert len(by['V'])==rows
    for tag,d in by.items():
        assert d.keys()==by['V'].keys()
        if name in ('basics','recovery'):
            assert all((r['trace'],r['visit'])==(by['V'][k]['trace'],by['V'][k]['visit'])for k,r in d.items())
        else:
            assert all(r['closed']=='True'and r['messages']=='0'for r in d.values())
            assert all(get(name)[tag]['summary'][key]==n for key,n in Counter(r['status']for r in d.values()).items())
            if tag=='jointV':assert all(all(r[k]==by['V'][i][k]for k in r if k!='tag')for i,r in d.items())
for panel in get('residual').values():
    for k,h in panel.items():
        assert h['same96']and h['same94']and len(fetch(k))==h['rows']and sha((out/(k+'.csv')).read_bytes())==h['sha']
for tag in ('V','AB'):
    for direct,n in [(True,8),(False,60)]:assert sum(bool(r['mismatch'])for r in fetch('cache-v96')if r['tag']==tag and (r['case']=='direct')==direct)==n
own=fetch('ownership')
assert len(own)==120 and all(dict(x,tag='AB')==y for x,y in zip(own[:60],own[60:]))
assert all(r['owners']=='1'and r['bound']=='[]'for r in own if r['case']in ('omitted','attribute','third','reverse','and','qty'))
assert all(r['owners']=='2'and r['bound']=='[[2,1]]'for r in own if r['case']=='distinct')
stops=fetch('cancellation')
assert len(stops)==480
for tag,n,permitted in [('V',48,40),('joint',48,40),('E',24,24),('H',24,8),('jointE',24,24)]:
    z=[r for r in stops if r['tag']==tag]
    assert len(z)==96 and all(r['contacts']=='0'and r['closed']=='True'for r in z)
    assert sum(r['result']=='forbidden'for r in z)==n and sum(r['result']=='permitted'for r in z)==permitted
    assert all(get('cancellation')[tag]['summary'][key]==num for key,num in Counter(r['result']for r in z).items())
assert get('mixed')['jointR']['summary']['unsupported']==16 and get('mixed')['R']['summary']['unsupported']==40
assert get('blind')['jointR']['summary']['unsupported']==24 and get('language')['jointR']['summary']['unsupported']==4
flow=fetch('flips')
assert len(flow)==384
pairs={}
for tag,num_ok,num_bad in [('V',32,16),('F',56,16),('AB',32,8),('ABF',56,8)]:
    panel={r['key']:r for r in flow if r['tag']==tag}
    assert len(panel)==96 and all(r['closed']=='True'and r['contacts']=='0'for r in panel.values())
    assert sum(r['result']=='supported'for r in panel.values())==num_ok and sum(r['result']=='unsupported'for r in panel.values())==num_bad
    assert all(get('flips')[tag]['summary'][key]==num for key,num in Counter(r['result']for r in panel.values()).items())
    pairs[tag]=panel
for key,r in pairs['V'].items():
    x=pairs['AB'][key]
    full=json.loads(r['transition'])
    selected=json.loads(x['transition'])
    if r['case']=='new_ban':
        assert selected==full[:-1]and selected[-1]['event']and not full[-1]['event']
    else:assert selected==full
    t=next(y for y in json.loads(x['transition'])if y['event'])
    if r['case']=='other':assert t['before']['unavailable']==['S-22']and t['after']['unavailable']==[]and x['result']=='unsupported'
    if r['case']=='new_stock':assert x['result']=='held'and pairs['ABF'][key]['result']=='unsupported'
    if r['case']=='new_ban':assert r['result']=='unsupported'and x['result']=='held'and int(x['calls'])-int(r['calls'])==2
    else:assert x['visit']==r['visit']and x['trace']==r['trace']
    assert [w for w in json.loads(x['visit'])['wire']if w['code']=='B']==[w for w in json.loads(r['visit'])['wire']if w['code']=='B']
matrix,detail=describe(fetch)
for name,data in [('transitions',matrix),('changes',detail)]:
    assert fetch(name)==[{k:str(v)for k,v in r.items()}for r in data]
index={(r['group'],r['tag']):r for r in matrix}
for group,n in [('test-orders',168),('test-boundary',176),('fresh',264),('challenge',360),('direct',176)]:
    orig=index[group,'V']
    t=index[group,'AB']
    assert orig['n']==n==t['n']==t['closed'] and not t['added']and not t['lost']and not t['changed_edits']
    assert orig['unknown']==t['unknown'] and orig['supported']==t['supported']
    if group!='direct':assert t['changed']==sum(index[group,tag]['changed']for tag in ('A','B'))
for tag,expected in [('V',(356,204,152,256,1888,7464)),('AB',(356,60,152,400,1888,7752))]:
    t=[r for r in matrix if r['tag']==tag and r['group']!='direct']
    assert tuple(sum(r[k]for r in t)for k in ('supported','unsupported','unknown','held','edits','calls'))==expected
assert index['challenge','AD']['lost']>0 and index['test-orders','ABR']['lost']>0 and index['challenge','ABT']['lost']>0
assert index['direct','AB']['changed']==0
for t in ('V','A','B','AB'):
    tests={r['key']:r for r in fetch('challenge')if r['tag']==t}
    events=get('events-'+t)
    assert {x.get('kind')for x in events}>={'bool','str','int','NoneType'}
    assert len(get('probe-'+t))==30
    for hit in get('probe-'+t):
        r=tests['1/'+hit['scenario']]
        assert r['path']==hit['outcome']and int(r['calls'])==hit['calls']and json.loads(r['trace'])==hit['actions']
chosen=get('sizes')['AB']
assert chosen['bytes']==899975 and chosen['sha256']=='55e768f47c2845201a6b4631f341b808ba2f05f071e3d42353829c5f886082e2'
report=dict(archive=frozen,build=build,source=source,baseline=sha(raw),selected=chosen['sha256'],bytes=chosen['bytes'],usable=chosen['usable'],scope='AB only, local build',release='hold',recipe=sha(doc),files={f.name:sha(f.read_bytes())for f in sorted(out.iterdir())if f.name!='verified.json'})
if '--write'in sys.argv:(out/'verified.json').write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
assert get('verified')==report
print('verified',report['baseline'],report['selected'],len(report['files']))
```

### runner

```python
from pathlib import Path
import re,sys,subprocess
here=Path('forks/fork_4/analysis/v97-plan')
doc=(here/'replay.md').read_text()
parts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M))
for task in (t for t in sys.argv[1:]if t!='--initial'):
    assert task in parts and task not in ('common','runner','metrics')
    src=''if task=='verify'else parts['common']+'\n'
    if task in ('collect','verify'):src+=parts['metrics']+'\n'
    flags=['--write']if task=='verify'and '--initial'in sys.orig_argv else []
    subprocess.run([sys.executable,'-IB','-',*flags],input=(src+parts[task]).encode(),check=True)
```

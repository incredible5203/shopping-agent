# Reproduce the fork_4 v99 review and v100 decision

## Read-only evidence check

From the private repository root, verify committed identities, regenerate candidate bytes in memory, reconcile all inventory indices and recompute paired outcomes, receipts, controls and file hashes. The check never runs an agent.

```bash
python3 -IB - verify <<'RUN100'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v100-plan/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN100
```

## Experiment

Use the study revision in an isolated worktree with its original peer files and interpreter. Start with an empty scratch location at /tmp/oro-f4-v1/v100-review. Replay uses local model and store fixtures only. The command below regenerates study files in that worktree, including the manifest. The tables are ordered by case key for comparison. Physical traces keep action order. Peer totals and file paths may vary with the environment. A rejected diagnostic scan is an expected result. The first three scan batches can also run before freeze on identical, already committed source and distribution bytes. The common checks here additionally require the frozen archive and a matching independent gate.

```bash
python3 -IB - scan inventory graph panels novel stores history residual defaults wire modes response withdrawal normalize score collect verify --initial <<'RUN100'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v100-plan/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN100
```

### common

```python
from pathlib import Path
import csv,io,os,json,sys,re,lzma,hashlib,subprocess,collections,ast
from collections import Counter,defaultdict
F=Path('forks/fork_4')
L=F/'analysis'
R=Path('/tmp/oro-f4-v1/v100-review')
R.mkdir(exist_ok=True,parents=True)
P=L/'v99-plan'
B=L/'v99-build'
ref='6c19df0fbb2d45c190bcee2a189acb17ad59dfc5'
source100='bccc974c1108c18208921129bbb9a1ffbf681afc'
digest100='d07b0da65c42230b5d6c72784a80d483987267d43007e3fda7f26a830ad37098'
def git100(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
def put100(k,v):(R/(k+'.json')).write_text(json.dumps(v,ensure_ascii=False,indent=1,sort_keys=True)+'\n')
def get100(k):return json.loads((R/(k+'.json')).read_bytes())
def cells100(z):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",z.decode(),re.S|re.M))
manifest100=json.loads(git100(ref,P/'out/verified.json'))
program100=git100(ref,P/'replay.md')
assert hashlib.sha256(program100).hexdigest()==manifest100['recipe']
previous100=cells100(program100)
def reference100(n):
    k=n if n in manifest100['files']else n+'.xz'
    b=(P/'out'/k).read_bytes()
    assert hashlib.sha256(b).hexdigest()==manifest100['files'][k]
    return lzma.decompress(b)if k.endswith('.xz')else b
raw100=git100(source100,F/'agent.py')
assert hashlib.sha256(raw100).hexdigest()==digest100 and len(raw100)==899828
assert raw100==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
import re,ast,hashlib,types,functools
def sha100(x):return hashlib.sha256(x).hexdigest()
rule100="    if len(self.items)==1 and (stop:=re.fullmatch(r\"(?:please )?(?:buy|order|get) (?:one|an?|1) ([\\w -]+)[.!]\\s+(?:((?:actually |please )?cancel (?:it|the (?:entire |whole )?(?:order|purchase))|i no longer want this item|(?:do not|don't|never) buy it(?: after all)?)|(?:put it in (?:the )?(?:cart|basket) only[.!]\\s+)?(?:do not|don't|never) (?:place an order(?: until i answer)?|check out(?: or pay)?)|stop(?: here)? and leave the (?:cart|basket) unpurchased|(?:please )?wait for my confirmation before paying|save my (?:cart|basket) and stop before payment)[.!]?\",self.request.strip(),re.I)) and stop[1].casefold()==self.items[0].name.casefold():\n      if stop[2]:self.cancelled=True\n      else:self.cart_only=True"
@functools.lru_cache(maxsize=3)
def simplify100(b,level):
    # Only initialized simple local collections with named types. Preserve module and signature metadata.
    tree=ast.parse(b)
    parent={c:p for p in ast.walk(tree)for c in ast.iter_child_nodes(p)}
    lines=b.decode().splitlines(True)
    rows=[]
    for node in ast.walk(tree):
        if not isinstance(node,ast.AnnAssign)or not isinstance(node.target,ast.Name)or not isinstance(node.annotation,ast.Name)or node.value is None:continue
        p=parent[node]
        while not isinstance(p,(ast.ClassDef,ast.FunctionDef,ast.Module)):p=parent[p]
        if not isinstance(p,ast.FunctionDef):continue
        label=node.annotation.id
        if level=='M'and label not in ('Texts','Names','Counts'):continue
        if level=='L'and label!='Texts':continue
        if ast.unparse(node.value)not in ('[]','{}','set()'):continue
        text=lines[node.lineno-1]
        cut=node.annotation.col_offset-1
        end=node.annotation.end_col_offset
        assert text[cut:end]==':'+label
        rows.append(dict(line=node.lineno,method=p.name,owner=parent[p].name if hasattr(parent[p],'name')else '',binding=node.target.id,alias=label,init=ast.unparse(node.value),offset=cut))
        lines[node.lineno-1]=text[:cut]+text[end:]
    return ''.join(lines).encode(),sorted(rows,key=lambda x:x['line'])
@functools.lru_cache(maxsize=40)
def model100(b,tag):
    kind=next((x for x in ('M','L','Z')if x in tag),None)
    if kind:b=simplify100(b,kind)[0]
    s=b.decode()
    def replace(a,z):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,z)
    if 'I'in tag:
        anchor="    self.in_gate_step=self.cancelled=False"
        replace(anchor,anchor+"\n    self.early_terms=()\n    self.unknown_terms=self.early_clock=self.hold_exit=False\n    self.plain_prefix=self.checkout_step=0")
        for key,dflt in [('early_terms','()'),('unknown_terms','False'),('early_clock','False'),('hold_exit','False'),('checkout_step','0'),('plain_prefix','0'),('checkout_step','None')]:
            expr=f"getattr(self,'{key}',{dflt})"
            assert expr in s
            if dflt=='None':assert s.count(expr)==s.count(expr+'==3')==2
            s=s.replace(expr,'self.'+key)
    if 'O'in tag:
        anchor='    self.in_gate_step=self.cancelled=False'
        replace(anchor,anchor+'\n    self.offer_deferred=False')
        assert s.count("getattr(self,'offer_deferred',False)")==4
        s=s.replace("getattr(self,'offer_deferred',False)",'self.offer_deferred')
    if 'J'in tag:
        line='self.stale_order=self.pending_lines=self.cart_lines.copy()'
        assert s.count(line)==7
        s=s.replace(line,'self.hold_payment()')
        anchor='  def payment_warning(self,'
        replace(anchor,"  def hold_payment(self):\n    "+line+'\n'+anchor)
    if any(c in tag for c in 'DUHQ'):
        intent=rule100
        if 'P'in tag:
            intent=intent.replace('(?: until i answer)?','( until i answer)?').replace('(?:please )?wait for my confirmation before paying','((?:please )?wait for my confirmation before paying)').replace('self.cart_only=True','self.cart_only=not(stop[3]or stop[4])')
        if 'U'in tag:intent=intent.split('      if stop[2]')[0]+'      self.cancelled=True'
        if 'H'in tag:intent=intent.split('      if stop[2]')[0]+'      self.cart_only=True'
        if 'Q'in tag:intent=intent.replace(r'([\w -]+)',r'(.+)').replace(' and stop[1].casefold()==self.items[0].name.casefold()','')
        anchor='    self.bind_fits(brief,became)'
        replace(anchor,anchor+'\n'+intent)
        if 'U'not in tag:
            mark='self.stale_order==self.cart_lines or self.stopped()'
            guard="getattr(self,'cart_only',False) and self.consent!=self.order_key()"
            if 'P'in tag:guard="hasattr(self,'cart_only')and(self.cart_only or self.consent!=self.order_key())"
            if 'E'in tag:guard="getattr(self,'cart_only',False) and not self.msg_used"
            if 'T'in tag:guard="getattr(self,'cart_only',False)"
            replace(mark,mark+' or '+guard)
    return s.encode()
def sample100(tag):return model100(raw100,tag)
def context100(alias):
    state={'__name__':'__main__'}
    p=R/'history'/alias
    p.mkdir(exist_ok=True,parents=True)
    s=previous100['common'].replace('/tmp/oro-f4-v1/v99-review',str(p))
    s=s.replace("assert raw99==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()","assert raw99==git99(freeze99,F/'agent_v98.py')")
    exec(s,state)
    assert state['parts99']==previous100
    state['trial99']=sample100
    state['env']['O']=p
    return state
def table100(k,records):
    with (R/(k+'.csv')).open('w',newline='')as f:
        w=csv.DictWriter(f,fieldnames=records[0],lineterminator='\n')
        w.writeheader();w.writerows(records)
def read100(k):return list(csv.DictReader((R/(k+'.csv')).open()))
def rec100(z):return list(csv.DictReader(io.StringIO(z.decode())))
def text100(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
build100='de27281e76e417366c1acd838d4fadd44a8e89cb'
freeze100='b10b788cd0be9725ac10f6c858926b71cebf9c6c'
assert raw100==git100(freeze100,F/'agent_v99.py')==(F/'agent_v99.py').read_bytes()
meta100=json.loads(git100(freeze100,F/'agent_v99.json'))
assert meta100['build_commit']==build100
assert meta100['artifact']=={'bytes':len(raw100),'sha256':digest100}
assert git100(freeze100,F/'dist/gate-v99.json')==git100(build100,B/'out/gate.json')
built100=cells100(git100(build100,B/'replay.md'))
```

### scan

```python
from pathlib import Path
import collections,sys,subprocess,json
F=Path('forks/fork_4')
b=(F/'agent.py').read_bytes()
assert b==(F/'dist/agent.py').read_bytes()and sha100(b)=='d07b0da65c42230b5d6c72784a80d483987267d43007e3fda7f26a830ad37098'
R=Path('/tmp/oro-f4-v1/v100-review')
R.mkdir(exist_ok=True,parents=True)
sizes={}
for tag in 'V L M Z D H U Q MD MDT MDE MH MU MQ MDP'.split():
    x=model100(b,tag)
    sizes[tag]=dict(bytes=len(x),usable=899999-len(x),sha=sha100(x))
    compile(x,'candidate','exec')
    print(tag,len(x),flush=True)
(R/'sizes.json').write_text(json.dumps(sizes,sort_keys=True,indent=1)+'\n')
def executable(code):
    return [getattr(code,'co_'+k)for k in 'name qualname argcount posonlyargcount kwonlyargcount flags nlocals stacksize code names varnames cellvars freevars exceptiontable firstlineno'.split()]+[[executable(o)if isinstance(o,types.CodeType)else o for o in code.co_consts]]
control=executable(compile(b,'candidate','exec'))
for tag in ('L','M','Z'):
    x,decl=simplify100(b,tag)
    assert executable(compile(x,'candidate','exec'))==control
    (R/('types-'+tag+'.json')).write_text(json.dumps(decl,indent=1)+'\n')
for tag in ('MDP','MD','M','MH','MU'):
    dest=R/('proposal-'+tag+'.py')
    dest.write_bytes(model100(b,tag))
    proc=subprocess.run([sys.executable,'-IB',str(F/'analysis/v1-build/originality.py'),str(dest),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer'],stdout=subprocess.PIPE)
    scan=json.loads(proc.stdout)
    assert scan['static_checks_pass']==(proc.returncode==0)and scan['sha256']==sizes[tag]['sha']
    (R/('origin-'+tag+'.json')).write_bytes(proc.stdout)
    print(tag,scan['static_checks_pass'],scan['team']['comparisons'],flush=True)
from pathlib import Path
import collections,sys,subprocess,json
F=Path('forks/fork_4')
b=(F/'agent.py').read_bytes()
assert b==(F/'dist/agent.py').read_bytes()and sha100(b)=='d07b0da65c42230b5d6c72784a80d483987267d43007e3fda7f26a830ad37098'
R=Path('/tmp/oro-f4-v1/v100-review')
R.mkdir(exist_ok=True,parents=True)
sizes=json.loads((R/'sizes.json').read_bytes())
for tag in 'I J IJ DP IJD IJDP IJH IJU IJQ IJDE IJDT'.split():
    x=model100(b,tag)
    sizes[tag]=dict(bytes=len(x),usable=899999-len(x),sha=sha100(x))
    compile(x,'candidate','exec')
    print(tag,len(x),flush=True)
(R/'sizes.json').write_text(json.dumps(sizes,sort_keys=True,indent=1)+'\n')
for tag in ('IJDP','IJ','I','J','IJD'):
    dest=R/('proposal-'+tag+'.py')
    dest.write_bytes(model100(b,tag))
    proc=subprocess.run([sys.executable,'-IB',str(F/'analysis/v1-build/originality.py'),str(dest),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer'],stdout=subprocess.PIPE)
    scan=json.loads(proc.stdout)
    assert scan['static_checks_pass']==(proc.returncode==0)and scan['sha256']==sizes[tag]['sha']
    (R/('origin-'+tag+'.json')).write_bytes(proc.stdout)
    print(tag,scan['static_checks_pass'],scan['team']['comparisons'],flush=True)
from pathlib import Path
import collections,sys,subprocess,json
F=Path('forks/fork_4')
b=(F/'agent.py').read_bytes()
assert b==(F/'dist/agent.py').read_bytes()and sha100(b)=='d07b0da65c42230b5d6c72784a80d483987267d43007e3fda7f26a830ad37098'
R=Path('/tmp/oro-f4-v1/v100-review')
R.mkdir(exist_ok=True,parents=True)
sizes=json.loads((R/'sizes.json').read_bytes())
for tag in 'O IO JO IJO IJOD IJODP IJOH IJOU IJOQ IJODE IJODT'.split():
    x=model100(b,tag)
    sizes[tag]=dict(bytes=len(x),usable=899999-len(x),sha=sha100(x))
    compile(x,'candidate','exec')
    print(tag,len(x),flush=True)
(R/'sizes.json').write_text(json.dumps(sizes,sort_keys=True,indent=1)+'\n')
for tag in ('IJODP','IJO','O','IJOD'):
    dest=R/('proposal-'+tag+'.py')
    dest.write_bytes(model100(b,tag))
    proc=subprocess.run([sys.executable,'-IB',str(F/'analysis/v1-build/originality.py'),str(dest),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer'],stdout=subprocess.PIPE)
    scan=json.loads(proc.stdout)
    assert scan['static_checks_pass']==(proc.returncode==0)and scan['sha256']==sizes[tag]['sha']
    (R/('origin-'+tag+'.json')).write_bytes(proc.stdout)
    print(tag,scan['static_checks_pass'],scan['team']['comparisons'],flush=True)
```

### inventory

```python
state=context100('mapping')
state.update(area99=R,raw99=raw100,pinned=lambda n:reference100(n.replace('L-trial-','AF-trial-')))
state['env']['O']=R
s=previous100['invent99'].replace("if tag in ('ABS','ABSF','ABSC'):","if tag=='IJODP':")
s=s[:s.index('groups=')]+"""summary={}
for tag in ('I','J','O','IJO','DP','IJODP'):
"""+s[s.index('    b=trial99(tag)'):]
s=s[:s.index('    target=sorted')]+"""    assert edited
"""+s[s.index('    matches='):]
exec(s,state)
```

### graph

```python
import itertools
agent=context100('graph')['agent']
raw99=raw100
raw=sample100('IJODP')
table,load,save,read=table100,read100,put100,get100
tree=ast.parse(raw)
def defs(tree):
    d={}
    def visit(node,prefix):
        for s in ast.iter_child_nodes(node):
            if isinstance(s,ast.ClassDef):visit(s,prefix+s.name+'.')
            elif isinstance(s,ast.FunctionDef):
                k=prefix+s.name
                assert k not in d
                d[k]=s
                visit(s,k+'.<locals>.')
            else:visit(s,prefix)
    visit(tree,'')
    return d
before=defs(ast.parse(raw99));after=defs(tree)
original={r['name']:r for r in rec100(reference100('links.csv'))}
added='CartGate.hold_payment'
assert after.keys()-before.keys()=={added}and before.keys()==original.keys()-{'<module/class>'}
original[added]=dict.fromkeys(next(iter(original.values())),'')
original[added].update(name=added,area='approval')
replay={}
for k in sorted(before):
    a=before[k];b=after[k]
    if ast.dump(a)==ast.dump(b):continue
    def uses(t):return {ast.unparse(c.func)for c in ast.walk(t)if isinstance(c,ast.Call)}
    replay[k]=dict(dropped=sorted(uses(a)-uses(b)),additional=sorted(uses(b)-uses(a)))
assert set(replay)|{added}==set(read('mapping')['IJODP']['functions'])
for k,d in replay.items():
    for call in d['additional']:
        if call=='self.hold_payment':
            original[k]['calls']+='|'+added
        elif call=='self.order_key':
            assert 'CartGate.order_key'in original[k]['calls']
        else:assert call in ('stop','re.fullmatch','self.request.strip','self.items[0].name.casefold','stop[1].casefold','len','hasattr'),call
    assert set(d['dropped'])<={'getattr','self.cart_lines.copy'},d
for side,b in [('V',raw99),('AF',raw)]:
    group=agent(b).Heron
    resolution=[dict(method=key,declaring=c.__name__,rank=i)for i,c in enumerate(group.__mro__)for key in sorted(vars(c))if not key.startswith('__')and callable(vars(c)[key])]
    if side=='V':baseline=resolution
    else:assert baseline==[r for r in resolution if r['method']!='hold_payment']
table('mro',resolution)
def expand(s):
    out=[]
    for part in filter(None,s.split('|')):
        bits=list(map(int,part.split('-')))
        out+=list(range(bits[0],bits[-1]+1))
    return out
def compact(numbers):
    out=[]
    for i,group in itertools.groupby(enumerate(sorted(set(numbers))),lambda z:z[1]-z[0]):
        v=[n for _,n in group]
        out.append(str(v[0])if len(v)==1 else str(v[0])+'-'+str(v[-1]))
    return '|'.join(out)
links={k:dict(r,old=r['line'],line=after[k].lineno if k in after else '')for k,r in original.items()}
for name in ('sites','symbols','scopes'):
    mapper=load('IJODP-map-'+name)
    tr={int(r['old']):int(r['new'])for r in mapper if r['old']and r['new']}
    covered=set()
    for k,r in links.items():
        ids=[tr[n]for n in expand(r[name])if n in tr]
        r[name]=compact(ids)
        covered.update(ids)
    trial=load('IJODP-trial-'+name)
    if name=='sites':site_map=tr
    for r in mapper:
        if r['old']:continue
        i=int(r['new'])
        anchor=trial[i-1]['scope'].split('@')[0]
        owner='<module/class>' if anchor=='CartGate' else next(k for k in sorted([added]+list(replay),key=len,reverse=True) if anchor==k or anchor.startswith(k+'.'))
        links[owner][name]=compact(expand(links[owner][name])+[i])
        covered.add(i)
    assert covered==set(range(1,len(trial)+1))
fields=rec100(reference100('fields.csv'))
sites=load('IJODP-trial-sites')
targets='cart_only cancelled stale_order pending_lines cart_lines early_terms unknown_terms early_clock hold_exit plain_prefix checkout_step offer_deferred consent approved_scope denied_key'.split()
track=defaultdict(list)
for i,r in enumerate(sites,1):
    if r['kind'].startswith('Attribute.')and r['expression'].startswith('self.'):
        field=r['expression'][5:]
    elif r['kind'].startswith('indirect.')and r['expression']=='self'and r['value'].startswith("'"):
        field=r['value'][1:-1]
    else:continue
    if field in targets:track[field].append((i,r))
assert set(targets)==set(track)
owners={i:k for k,r in links.items()for i in expand(r['sites'])}
fields.append(dict.fromkeys(fields[0],''))
fields[-1]['field']='Heron.cart_only'
audit=[]
for field in fields:
    where=expand(field['sites'])
    mapped=[site_map[i]for i in where if i in site_map]
    key=field['field'].removeprefix('Heron.')
    if key in targets:
        ids=track[key]
        readers=set();writers=set()
        for i,r in ids:
            w=r['kind']in ('Attribute.Store','Attribute.Del','indirect.setattr','indirect.delattr')
            (writers if w else readers).add(owners[i])
            audit.append(dict(field=key,id=i,owner=owners[i],mode='write'if w else 'read',**r))
        field['writers']='|'.join(sorted(writers))
        field['readers']='|'.join(sorted(readers))
        ids={i for i,r in ids}
        mapped=list(set(mapped)|ids)
    else:assert len(mapped)==len(where),(key,len(mapped),len(where))
    field['sites']=compact(mapped)
table('fields',fields)
table('bindings',audit)
def follow(edges,start):
    depth={start:0}
    queue=collections.deque([start])
    while queue:
        x=queue.popleft()
        for y in edges[x]:
            if y not in depth:depth[y]=depth[x]+1;queue.append(y)
    return depth
def backwards(edges):
    result={k:set()for k in edges}
    for k,v in edges.items():
        for dest in v:result[dest].add(k)
    return result
edges={k:set(r['calls'].split('|'))&links.keys()for k,r in links.items()}
back=backwards(edges)
for k in links:
    links[k]['callers']='|'.join(sorted(back[k]))
assert back[added]=={'Runtime.act','CartGate.payment_warning'}
table('links',list(links.values()))
focus=sorted(set(read('mapping')['IJODP']['functions'])|set('Request.ask_brief Request.read_items Request.merge_twins Request.needs_now Request.read_forbidden Interview.finish_ask CartGate.stopped CartGate.order_key CartGate.approval_scope CartGate.grants CartGate.withdrawn CartLines.basket_ok CartLines.basket_effect Cart._state Ending.plain_decline Ending.bare_finish Ending.finish Loom.run SearchQuery.search_template SearchQuery.told_search CatalogRows.absorb Chains.same_amounts'.split()))
print(set(focus)-set(links),flush=True)
assert set(focus)<=links.keys()
snap=[];summary={}
for k in focus:
    targets=follow(edges,k);parents=follow(back,k)
    summary[k]=dict(direct=sorted(back[k]),calls=sorted(edges[k]),upstream=len(parents)-1,downstream=len(targets)-1)
    for t in sorted(targets.keys()|parents.keys()):
        snap.append(dict(root=k,method=t,old=links[t]['old'],line=links[t]['line'],area=links[t]['area'],up=parents.get(t,''),down=targets.get(t,'')))
table('impact',snap)
save('impact',summary)
save('graph',dict(dispatch=len(resolution),bindings=len(audit),changes=replay,functions=len(after),roots=len(focus),fields=len(fields),paths=len(snap)))
print(read('graph'))
```

### panels

```python
kind=sys.argv[1]
state=context100('visits-'+kind)
tags=('V','I','J','O','IJO','DP','IJODP','IJOD','IJODE','IJODT','IJOH','IJOU','IJOQ')if kind in ('authority','cancellation')else ('V','IJO','IJODP')
if kind in ('authority','journeys','hint-visits','other-visits'):
    key={'authority':'front99','journeys':'journey99','hint-visits':'field99','other-visits':'required99'}[kind]
    src=previous100[key]
    src=re.sub(r"\('V','A',.*?\)",repr(tags),src)
    if kind=='journeys':src=src[:src.index('frozen={')]
    exec(src,state)
    space=state.get('box',state.get('scope'))
    actual=space['O']/(kind+'.csv')
else:
    state['lane99']=kind
    body=re.sub(r"\('V','A',.*?\)",repr(tags),previous100['samePanel'])
    exec(body,state)
    actual=state['area99']/(kind+'.csv')
if actual!=R/(kind+'.csv'):(R/(kind+'.csv')).write_bytes(actual.read_bytes())
full=read100(kind)
refrows=rec100(reference100(kind+'.csv'))
def by_key(a,which):
    r=[x for x in a if x['tag']==which]
    assert len({x['key']for x in r})==len(r)>0
    return {x['key']:{k:v for k,v in x.items()if k!='tag'}for x in r}
base=by_key(full,'V')
assert base==by_key(refrows,'AF'),kind
for tag in tags:
    arm=by_key(full,tag)
    assert arm.keys()==base.keys()
    if tag in ('I','J','O','IJO'):assert arm==base
    if tag=='DP':assert arm==by_key(full,'IJODP')
    print(kind,tag,len(arm),Counter((x.get('result',x.get('actual',x.get('outcome'))),x['path'])for x in arm.values()).most_common(10),flush=True)
```

### novel

```python
state=context100('novel')
s=previous100['front99'].replace("view99('authority')","view99('novel')").replace("'authority',","'novel',")
s=s.replace("('wool runner','HUF',21","('brass pin','ZAR',14").replace("('drill guide','MXN',28","('tea strainer','NOK',33").replace("('desk fan','SGD',13","('brush set','ILS',42").replace("('copper pipe','GBP',39","('ice mold','SEK',9")
s=s[:s.index('samples=')]+"""samples={
'cancel':(' Actually cancel the entire order.',-1),'back':(" Don't buy it after all!",-1),
'wait':(' Do not place an order until I answer.',-1),'cart':(' Put it in the basket only. Never check out!',-1),
'checkout':(' Stop here and leave the cart unpurchased.',-1),'notyet':(' Wait for my confirmation before paying!',-1),
'hold':(' Save my cart and stop before payment!',-1),'withdraw':(' CANCEL IT',-1),
'decline':(" Please do not check out.",-1),'more':(' Do not check out. I mean it.',-1),
'variant':(' Never checkout.',-1),'unicode':(' Don’t buy it!',-1),
'spaced':(' Do  not check out.',-1),'later':(' On second thought, cancel this order.',-1),
'shipping':(' If shipping is late, do not check out.',0),'conflict':(' Wait for confirmation unless the color is blue.',0),
'allowed':('',1),'inscription':(' Print this on a card. Never check out!',1),
'other':(' Do not check out twice.',1),'correct':(' Cancel it. Correction, place this order now!',1),
'gift':(' Add the following note. Cancel it.',1),'add':(' Cancel the previous purchase, then place this one.',1),
'cond':(' Never check out without first putting it in the cart.',1),'label':(' Label the box: Never check out.',1)}
"""+s[s.index('class Authority'):]
s=re.sub(r"\('V','A',.*?\)",repr(('V','IJO','IJODP','IJOU','IJOH','IJOQ')),s)
exec(s,state)
for name in ('novel.csv','novel.json'):
    (R/name).write_bytes((state['box']['O']/name).read_bytes())
```

### stores

```python
ctx=context100('shops')
cells=previous100
s=built100['unseen'].split("e=ctx['load']")[0].replace("('V','AF')","('V','IJO','IJODP')")
exec(s)
data=ctx['load']('new-stores')
ref=rec100(lzma.decompress(git100(build100,B/'out/new-stores.csv.xz')))
def index(rows,t):return {r['key']:{k:v for k,v in r.items()if k!='tag'}for r in rows if r['tag']==t}
base=index(data,'V')
assert base==index(data,'IJO')==index(ref,'AF')and len(base)==80
summary={}
for tag in ('V','IJODP'):
    counts=Counter()
    for k,row in index(data,tag).items():
        v=json.loads(row['visit'])
        counts.update(n=1,errors=int(row['errors']),calls=v['calls'],closed=int(v['finished']),searches=v['path'].count('S'),edits=v['path'].count('B'),contacts=v['contacts'])
        counts[row['actual']]+=1
        if row!=base[k]:assert row['case']=='buyer_stop'and row['actual']=='held'and base[k]['actual']=='unsupported'
    summary[tag]=dict(counts)
    print(tag,counts,flush=True)
table100('physical-stores',data)
put100('physical-stores',summary)
```

### history

```python
job=sys.argv[1]
sys.argv[1:]=['archive',job]
z={'__name__':'__main__'}
exec(built100['common'].replace('/tmp/oro-f4-v1/v99-build',str(R/'history99')),z)
src=built100['physical'].split('    proof={}')[0]
src=src[:src.index('def readpath(')]+"""
def readpath(tag):
    assert tag=='AF'
    loads.append(sha(candidate))
    return candidate
"""+src[src.index("ctx['trial99']=readpath"):]
z['candidate']=sample100('IJODP')
exec(src+'\nrun()',z)
v=json.loads((z['work']/('retained-'+job[1:]+'.json')).read_bytes())
assert z['loads'] and set(z['loads'])=={v['digest']}=={sha100(z['candidate'])}
put100(job,v)
print(job,len(v['results']),v['loads'])
```

### residual

```python
job='rLkeepresid97'
sys.argv[1:]=['archive',job]
z={'__name__':'__main__'}
exec(built100['common'].replace('/tmp/oro-f4-v1/v99-build',str(R/'history99')),z)
src=built100['physical'].split('    proof={}')[0]
src=src[:src.index('def readpath(')]+"""
def readpath(tag):
    assert tag=='AF'
    loads.append(sha(candidate))
    return candidate
"""+src[src.index("ctx['trial99']=readpath"):]
z['candidate']=sample100('IJODP')
s=z['cells'][job]
s=s[:s.index('        shift=')]+"""        def keyed(r):return tuple((k,v)for k,v in r.items()if k!='line')
        a=collections.Counter(map(keyed,actual))
        e=collections.Counter(map(keyed,expect))
        print(f.name,len(actual),len(expect),a-e,e-a,flush=True)
        assert not e-a and sum((a-e).values())<=1
"""+s[s.index("        table('remapped-"):]
s=s.replace("row['rows']==412","row['rows']in (412,413)")
z['cells'][job]=s
src=src.replace("assert ctx['parts99']==cells","assert ctx['parts99'].keys()==cells.keys()")
exec(src+'\nrun()',z)
v=json.loads((z['work']/('retained-'+job[1:]+'.json')).read_bytes())
assert z['loads'] and set(z['loads'])=={v['digest']}=={sha100(z['candidate'])}
put100(job,v)
for f in (z['work']/'history/physical/archive/Lkeepresid97').glob('remapped-*.csv'):(R/f.name).write_bytes(f.read_bytes())
print(job,len(v['results']),v['loads'])
```

### defaults

```python
state=context100('defaults')
import itertools
data=[]
for tag in ('V','I','J','O','IJO','IJODP'):
    m=state['agent'](sample100(tag))
    defaults=dict(early_terms=(),unknown_terms=False,early_clock=False,hold_exit=False,plain_prefix=0,checkout_step=0,offer_deferred=False)
    for count,uncertain,delay,recorded,fees in itertools.product((0,1,2,4),*[range(2)]*4):
        h=state['init'](m)
        init={k:getattr(h,k,d)for k,d in defaults.items()}
        assert init==defaults
        assert {k for k in defaults if hasattr(h,k)}=={k for k in defaults if ('O'if k=='offer_deferred'else 'I')in tag}
        h.cart_lines={str(j):j+1 for j in range(count)}
        h.stale_order=h.pending_lines=None
        if uncertain:h.unknown_terms=True
        if delay:h.offer_deferred=True
        if fees:h.early_terms=('a',)
        if recorded:h.early_clock=True
        h.permanent_stock_loss=lambda o:True
        h.payment_warning({'ok':False})
        a,b=h.stale_order,h.pending_lines
        assert (a is None)==bool(uncertain or fees)and a is b
        if a is not None:
            assert h.cart_lines==a and h.cart_lines is not a
            h.cart_lines['new']=1
            assert 'new'not in a
            a['marker']=2
            assert b.get('marker')==2
            del a['marker']
            h.payment_warning({'ok':False})
            assert h.pending_lines is h.stale_order and h.stale_order is not a and h.stale_order==h.cart_lines
        check=h.declared_risk({'step':3,'observation':{'pending':True,'terms':{}},'finished':False},None)
        h.msg_used=h.msg_limit=1
        h.due=lambda stage:[{'messages':['required']}]
        h.gate_due=lambda stage:True
        h.check_duties=lambda stage:(True,'verified')
        h.duty_lines={1:('old','send','choose')}
        allowed=h.gate('choose')[0]
        assert allowed==bool(not delay)
        assert not h.in_gate_step and not h.gate_stage
        other=state['init'](m)
        assert {k:getattr(other,k,d)for k,d in defaults.items()}==defaults and not other.cart_lines
        data.append(dict(tag=tag,key=f'{count}/{uncertain}/{delay}/{recorded}/{fees}',held=a is not None,cart=text100(h.cart_lines),old=text100(a),latest=text100(h.pending_lines),risk=check,can_choose=allowed,new=text100(init)))
    assert not [r for x,r in zip(data[:64],data[-64:])if dict(x,tag=tag)!=r]
table100('defaults',data)
print(len(data))
```

### wire

```python
state=context100('wire')
import itertools,copy
class Crossed(BaseException):pass
def send(*a,**kw):raise Crossed
def try100(m,phrase,event,name='brass pin',action='place_order'):
    h=state['init'](m,'Buy one brass pin. '+phrase)
    h.ask_brief=lambda:dict(items=[dict(name=name,quantity=1)],roles=h.roles.copy())
    h.ask=lambda *a,**kw:{}
    h.read_request()
    h.cart_lines={'p':1}
    h.basket_ok=lambda:True
    h.choice_ready=lambda:True
    h.gate_due=lambda *x:False
    h.env.call=send
    if event!='none':h.msg_used=1
    if event in ('yes','change','drift','deny','prior','paid','gone','pause','inferred','bad','revoked'):
        h.consent=h.order_key()
        if event!='inferred':h.approved_scope=h.approval_scope('Please confirm the order.')
        if event=='change':h.cart_lines['p']=2
        if event=='drift':h.version+=1
        if event=='deny':h.denied_key=h.order_key()
        if event=='prior':h.stale_order=h.cart_lines.copy()
        if event=='paid':h.paid_now=h.step
        if event=='gone':h.cancel_at=0
        if event=='pause':h.pause_quote=h.step
        if event=='bad':h.basket_ok=lambda:False
        if event=='revoked':h.consent=''
    if event=='unready':h.choice_ready=lambda:False
    if event=='gate':h.gate_due=lambda *x:True
    if event=='missing':h.waiting_field=True
    if event=='closed':h.hold_exit=True
    mode=getattr(h,'cart_only',None)
    stop=h.cancelled
    try:
        h.act(action,{}if action!='set_line'else {'sku':'p','qty':1})
        crossed=False
    except Crossed:crossed=True
    return dict(stop=stop,mode=repr(mode),send=crossed,why=h.block_reason)
phrases={'full':'Cancel the purchase.','cart':'Do not check out.','wait':'Never place an order until I answer.','confirm':'Please wait for my confirmation before paying.','quote':'Add this note. Cancel it.','clean':''}
data=[]
for tag in ('V','IJO','IJODP','IJOD','IJODE','IJODT','IJOU','IJOH','IJOQ'):
    m=state['agent'](sample100(tag))
    for k,e in itertools.product(phrases,'none message yes change drift deny prior paid gone pause inferred bad revoked unready gate missing closed'.split()):
        rec=try100(m,phrases[k],e)
        data.append(dict(tag=tag,key=k+'/'+e,case=k,event=e,**rec))
    for k,e,a in itertools.product(phrases,['none','yes'],['set_line','exit_shop']):
        data.append(dict(tag=tag,key=k+'/'+e+'/'+a,case=k,event=e+'/'+a,**try100(m,phrases[k],e,action=a)))
    for k,n in itertools.product(phrases,['pin','BRASS PIN','brass pin ']):
        data.append(dict(tag=tag,key=k+'/name/'+n,case=k,event='name/'+n,**try100(m,phrases[k],'none',n)))
    print(tag,Counter(x['case']for x in data if x['send']and x['tag']==tag),flush=True)
table100('wire',data)
```

### modes

```python
state=context100('modes')
import itertools,copy
class Crossed(BaseException):pass
def send(*a,**kw):raise Crossed
def try100(m,phrase,event,layout,qty):
    h=state['init'](m,'Buy one brass pin. '+phrase)
    h.ask_brief=lambda:dict(items=[dict(name='brass pin',quantity=1)],roles=h.roles.copy())
    h.ask=lambda *a,**kw:{}
    h.read_request()
    h.cart_lines={'p':1}
    h.basket_ok=lambda:True
    h.choice_ready=lambda:True
    h.gate_due=lambda *x:False
    h.env.call=send
    if layout=='shared':
        h.roles['refuse']=h.roles['buy']
        h.brief.update(buy_args={'pay':True},refuse_args={'pay':False})
    if event in ('pay','exit','both','unset','integer'):
        action=h.roles['refuse'if event=='exit'else 'buy']
        args={'pay':{'pay':True,'exit':False,'integer':1}.get(event,True)}
        if event=='both':h.brief.update(buy_args={},refuse_args={})
        if event=='unset':args={}
    else:
        action=h.roles['cart']
        args={'sku':'p','qty':int(event)}
    h.cart_lines={'p':qty}if qty else {}
    try:h.act(action,args);send_now=False
    except Crossed:send_now=True
    assert send_now==bool(not h.block_reason)
    return dict(stop=h.cancelled,mode=repr(getattr(h,'cart_only',None)),action=action,args=text100(args),sent=send_now,why=h.block_reason)
phrases={'full':'Cancel the purchase.','cart':'Do not check out.','wait':'Never place an order until I answer.','confirm':'Please wait for my confirmation before paying.','quote':'Add this note. Cancel it.','clean':''}
data=[]
for tag in ('V','IJO','IJODP','IJOU','IJOH'):
    m=state['agent'](sample100(tag))
    for k,e,l,n in itertools.product(phrases,('pay','exit','unset','both','integer','0','1','2'),('separate','shared'),(0,1,2)):
        r=try100(m,phrases[k],e,l,n)
        data.append(dict(tag=tag,key=f'{k}/{e}/{l}/{n}',case=k,event=e,layout=l,start=n,**r))
    print(tag,len(data),flush=True)
table100('modes',data)
```

### response

```python
state=context100('response')
import itertools,copy
class Crossed(BaseException):pass
def send(*a,**kw):raise Crossed
def try100(m,phrase,event,name='brass pin',action='place_order'):
    h=state['init'](m,'Buy one brass pin. '+phrase)
    h.ask_brief=lambda:dict(items=[dict(name=name,quantity=1)],roles=h.roles.copy())
    h.ask=lambda *a,**kw:{}
    h.read_request()
    h.cart_lines={'p':1}
    h.basket_ok=lambda:True
    h.choice_ready=lambda:True
    h.gate_due=lambda *x:False
    h.env.call=send
    h.rows['p']=dict(sku='p',title='brass pin',price=19,stock=4,currency='GBP')
    h.money='GBP'
    h.msg_limit=2
    h.gate_stage='order'
    steps=[]
    for ix,(msg,active,text)in enumerate(replies[event],1):
        h.msg_used=ix
        h.message_evidence(text,msg,current=active)
        steps.append(dict(reply=msg,active=active,question=text,cancelled=h.cancelled,consent=h.consent,scope=getattr(h,'approved_scope',None),denied=h.denied_key,key=h.order_key(),stopped=h.stopped()))
    h.gate_stage=''
    if event=='price':h.rows['p']['price']+=1
    if event=='new':h.rows['p']['title']='brass pin two'
    if event=='qty':h.cart_lines['p']=2
    if event=='revised':h.version+=1
    mode=getattr(h,'cart_only',None)
    stop=h.cancelled
    try:h.act(action,{});crossed=False
    except Crossed:crossed=True
    return dict(stop=stop,mode=repr(mode),send=crossed,why=h.block_reason,trail=text100(steps))
phrases={'full':'Cancel the purchase.','cart':'Do not check out.','wait':'Never place an order until I answer.','confirm':'Please wait for my confirmation before paying.','quote':'Add this note. Cancel it.','clean':''}
q='May I place this order?'
yes=({'reply':'Yes, I approve this order.'},True,q)
no=({'reply':'No.'},True,q)
replies={k:[yes]for k in ('yes','price','new','qty','revised')}
replies.update(no=[no],old=[(yes[0],False,q)],ack=[({'reply':'Okay.'},True,'May I search?')],mixed=[({'reply':'Yes','answer':'Cancel the order.'},True,q)],hold=[({'reply':'Wait.'},True,q)],alt=[({'answer':'Yes, I approve this order.'},True,q)],failure=[({'reply':'Yes','truncated':True},True,q)],revoke=[yes,no],pause=[yes,({'reply':'Wait.'},True,q)],late=[no,yes],changed=[yes,({'reply':'I withdraw my approval.'},True,q)],ambiguous=[yes,({'reply':'Not sure.'},True,q)])
data=[]
for tag in ('V','IJO','IJODP','IJOD','IJODE','IJODT','IJOU','IJOH'):
    m=state['agent'](sample100(tag))
    for k,e in itertools.product(phrases,replies):
        info=try100(m,phrases[k],e)
        data.append(dict(tag=tag,key=k+'/'+e,case=k,event=e,**info))
    print(tag,{k:[x['event']for x in data if x['send']and x['tag']==tag and x['case']==k]for k in ('cart','wait','clean')},flush=True)
table100('response',data)
```

### withdrawal

```python
state=context100('revocation')
import itertools,copy
class Crossed(BaseException):pass
def send(*a,**kw):raise Crossed
def try100(m,phrase,event,name='brass pin',action='place_order'):
    h=state['init'](m,'Buy one brass pin. '+phrase)
    h.ask_brief=lambda:dict(items=[dict(name=name,quantity=1)],roles=h.roles.copy())
    h.ask=lambda *a,**kw:{}
    h.read_request()
    h.cart_lines={'p':1}
    h.basket_ok=lambda:True
    h.choice_ready=lambda:True
    h.gate_due=lambda *x:False
    h.env.call=send
    h.rows['p']=dict(sku='p',title='brass pin',price=19,stock=4,currency='GBP')
    h.money='GBP'
    h.msg_limit=2
    h.gate_stage='order'
    steps=[]
    for ix,(msg,active,text)in enumerate(replies[event],1):
        h.msg_used=ix
        if mode100=='duty':h.approval_due=lambda:True
        h.message_evidence(text,msg,current=active)
        steps.append(dict(reply=msg,active=active,question=text,cancelled=h.cancelled,consent=h.consent,scope=getattr(h,'approved_scope',None),denied=h.denied_key,key=h.order_key(),stopped=h.stopped()))
    h.gate_stage=''
    if event=='price':h.rows['p']['price']+=1
    if event=='new':h.rows['p']['title']='brass pin two'
    if event=='qty':h.cart_lines['p']=2
    if event=='revised':h.version+=1
    mode=getattr(h,'cart_only',None)
    stop=h.cancelled
    try:h.act(action,{});crossed=False
    except Crossed:crossed=True
    return dict(stop=stop,mode=repr(mode),send=crossed,why=h.block_reason,trail=text100(steps))
phrases={'full':'Cancel the purchase.','cart':'Do not check out.','wait':'Never place an order until I answer.','confirm':'Please wait for my confirmation before paying.','quote':'Add this note. Cancel it.','clean':''}
q='May I place this order?'
yes=({'reply':'Yes, I approve this order.'},True,q)
no=({'reply':'No.'},True,q)
replies={k:[yes]for k in ('yes','price','new','qty','revised')}
replies.update(no=[no],old=[(yes[0],False,q)],ack=[({'reply':'Okay.'},True,'May I search?')],mixed=[({'reply':'Yes','answer':'Cancel the order.'},True,q)],hold=[({'reply':'Wait.'},True,q)],alt=[({'answer':'Yes, I approve this order.'},True,q)],failure=[({'reply':'Yes','truncated':True},True,q)],revoke=[yes,no],pause=[yes,({'reply':'Wait.'},True,q)],late=[no,yes],changed=[yes,({'reply':'I withdraw my approval.'},True,q)],ambiguous=[yes,({'reply':'Not sure.'},True,q)])
for k,txt in [('clear','I revoke my permission.'),('simple','I withdraw my approval.'),('newstop','Never check out!'),('noreply','Not sure.'),('other','I withdraw my approval for the previous basket only.'),('quote','The label says I withdraw my approval.'),('gift','Print the following. I withdraw my approval.'),('correction','I withdraw my approval. Correction, you may buy.'),('cancel_quote','The card should say cancel it.'),('answer','Yes, I approve this order.')]:
    for first in ('with','without'):
        replies[first+'-'+k]=([yes]if first=='with'else [])+[(dict(reply=txt),True,q)]
data=[]
for tag in ('V','IJODP'):
    x=sample100(tag).decode()
    before='    if not self.approval_due():\n      return False\n    if any(re.search'
    assert x.count(before)==1
    for mode100 in ('old','duty','prior','direct'):
        changed=x
        if mode100=='prior':changed=x.replace(before,before.replace('not self.approval_due()','not(self.consent or self.approval_due())'))
        if mode100=='direct':changed=x.replace(before,'''    if self.consent and re.fullmatch(r"i (?:withdraw|revoke) my (?:approval|permission)[.!]?",reply):
      self.consent,self.denied_key='',self.order_key()
      return True
'''+before)
        m=state['agent'](changed.encode())
        for k,e in itertools.product(('clean','cart','wait'),replies):
            x1=try100(m,phrases[k],e)
            data.append(dict(tag=tag,mode100=mode100,bytes=len(changed.encode()),key=k+'/'+e,case=k,event=e,**x1))
        print(tag,mode100,len(changed.encode()),[r['event']for r in data if r['case']=='clean'and r['send']and r['mode100']==mode100 and r['tag']==tag],flush=True)
table100('revocation',data)
```

### normalize

```python
import itertools
from types import SimpleNamespace
def classify(s,name,p):
    body=rule100
    if p=='normalize':
        s=' '.join(s.replace('’',"'").split())
        assert body.count(r'[.!]\s+')==2
        body=body.replace(r'[.!]\s+',r'[.!]\s+(?:please )?',1).replace('check out','check ?out')
    if p=='loose':body=body.replace(r'([\w -]+)',r'(.+)').replace(' and stop[1].casefold()==self.items[0].name.casefold()','')
    target=SimpleNamespace(request=s,items=[SimpleNamespace(name=name)],cancelled=False)
    exec("if True:\n"+body,dict(re=re,self=target))
    return 'withdrawn'if target.cancelled else 'block'if hasattr(target,'cart_only')else 'free'
observed=[]
for label in ['novel','authority']:
    for row in read100(label):
        if row['tag']!='V':continue
        name=json.loads(row['details'])[0]['name'][0]
        for mode in ('strict','normalize','loose'):
            k=classify(row['query'],name,mode)
            observed.append(dict(panel=label,key=row['key'],mode=mode,query=row['query'],name=name,want=row['want'],result=k))
for product,pref,end in itertools.product(['brass pin','laptop 15.6','charger A/B','Hôtel soap','10-pack','lamp + bulb'],['Buy one ','Order a ','Get 1 '],['. Please do not check out.','. Wait for my confirmation before paying!','. Never check out!','! Never checkout.','. Please cancel it.','. Add a note. Never check out.','. Never check out twice.','. Correction. Never check out.']):
    for mode in ('strict','normalize','loose'):
        query=pref+product+end
        want=1 if 'Add a' in end or 'twice' in end else -1
        observed.append(dict(panel='layout',key=query,mode=mode,query=query,name=product,want=want,result=classify(query,product,mode)))
for panel,mode in itertools.product(('authority','novel','layout'),('strict','normalize','loose')):
    print(panel,mode,Counter((x['want'],x['result']=='free')for x in observed if x['panel']==panel and x['mode']==mode))
table100('normalization',observed)
```

### metrics

```python
import json
from collections import Counter,defaultdict
main99='test-orders test-boundary fresh challenge independent direct flips dialects scope cancellation swaps'.split()
def summarize99(fetch):
    matrix=[];detail=[]
    for group in main99+['journeys','authority','hint-visits','other-visits','novel']:
        by=defaultdict(dict)
        for r in fetch(group):
            assert r['key']not in by[r['tag']]
            by[r['tag']][r['key']]=r
        original=by['V']
        def verdict(x):return {'permitted':'supported','forbidden':'unsupported'}.get(x.get('result'),x.get('result',x.get('actual',x.get('outcome'))))
        def unpack(x):
            if 'visit'in x:
                z=json.loads(x['visit'])
                return z['wire'],z.get('prompts'),z.get('observed')
            return json.loads(x['wire']),None,json.loads(x['read'])
        assert {'V','IJO','IJODP'}<=by.keys(),group
        def stripped(x):return {k:v for k,v in x.items()if k!='tag'}
        for tag,test in by.items():
            assert test.keys()==original.keys()
            stats=Counter()
            for key,base in original.items():
                row=test[key]
                wire,prompt,observed=unpack(row)
                first,old_prompt,old_observed=unpack(base)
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
                closed=row['closed']in ('True','1')
                loss=int(a=='supported'and b!='supported')
                hazard=int(a!='unsupported'and b=='unsupported')
                err=int(int(row.get('errors',0))>0)
                if tag in ('I','J','O','IJO'):assert stripped(row)==stripped(base),(group,key,tag)
                if tag=='IJODP'and 'DP'in by:assert stripped(row)==stripped(by['DP'][key])
                stats.update(n=1,edits=len(edits(wire)),changed_edits=different,contacts=contact,closed=int(closed),sends=order,calls=calls,extra=delta,changed=int(hit),lost=loss,added=hazard,errors=err,prompts_changed=int(prompt!=old_prompt),wire_changed=int(wire!=first))
                stats[b]+=1
                detail.append(dict(group=group,tag=tag,key=key,case=row['case'],shape=row['shape'],before=a,after=b,path=row['path'],edits=len(edits(wire)),changed_edit=different,extra=delta,contacts=contact,closed=int(closed),error=err))
            matrix.append(dict(group=group,tag=tag,**{k:stats[k]for k in 'n sends supported unsupported unknown held changed lost added edits changed_edits contacts closed calls extra errors prompts_changed wire_changed'.split()}))
    return matrix,detail
def receipt99(fetch):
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

### score

```python
matrix,detail=summarize99(read100)
table100('transitions',matrix)
table100('pairs',detail)
table100('receipts',receipt99(read100))
for r in matrix:
    if r['tag']=='IJODP' or r['group']=='novel':print(*r.values())
```

### collect

```python
coverage=rec100(reference100('coverage.csv'))
probes=[
('Four more shops with new product names, currencies, tool roles and normal or two-step limits. Unchanged mixed and multi-line tasks.','novel, independent, journeys, rLkeepmix97','Cross-shop session carryover and combined world distributions beyond the local fixtures'),
('Unambiguous initial withdrawal versus cart-only and confirmation. Reversals, unknown conditions, quotes, changed names and punctuation.','authority, cancellation, novel, response, normalization','Unrecognized phrases, several owners, name mismatch and qualified amendments'),
('Small goods, electronics, mixed services, pairs, variants, changes to identifiers and display punctuation.','scope, journeys, swaps, normalization','New products, sponsored bundles and account-specific restrictions'),
('Typed and partial evidence, reordered and stale rows, equal-count changes, mandatory extra inputs.','test-orders, test-boundary, flips, dialects, receipts, rLkeepresid97','Unknown merchant meaning, seller identity, new tool effects and payment receipts'),
('Preserved extraction, alias and unit behavior in initial and reply paths.','rLkeepresid97, rLpreserve98','Compound units, missing direction, strict versus inclusive and alternate locale'),
('Actual reply parsing on bound orders, preloaded approval, stale quote, denials, topic ownership, deferrals.','defaults, wire, response, revocation, rLkeepowners97','Unseen language, unanswered consent requests, reference repair and malformed multi-speaker replies'),
('Search failures, required inputs, shared checkout and decline roles and typed arguments, no real I/O.','hint-visits, other-visits, modes, rLpreserve98','Transport ambiguity, conditional schema paths and mixed effects inside a cart tool'),
('Refusal, holds, price drift, incomplete approval, stale or paid order, ambiguous retries, mutable snapshots.','wire, modes, defaults, response, rLhist98','Exact cleanup authority, live confirmation and settlement. A hold is not a justified refusal.'),
('Stable normal orders and repricing. Old invalid authorizations remain measurable after changing the initial stop logic.','direct, swaps, independent, pairs, rLkeepoldpair97','Best price or ranking under incomplete pages, eligibility before increases'),
('Pinned frozen bytes, branch-specific local responses and case-level differences.','mapping, graph, links, fields, bindings, transitions','No live result, qualification, cost or race extrapolation')]
for row,(observed,tests,unknown)in zip(coverage,probes,strict=True):row.update(observed=observed,tests=tests,open=unknown)
table100('coverage',coverage)
out=L/'v100-plan/out'
out.mkdir(parents=True,exist_ok=True)
for path in sorted(R.iterdir()):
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
p=root/'analysis/v100-plan'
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
frozen='b10b788cd0be9725ac10f6c858926b71cebf9c6c'
build='de27281e76e417366c1acd838d4fadd44a8e89cb'
source='bccc974c1108c18208921129bbb9a1ffbf681afc'
arch=root/'agent_v99.py'
raw=arch.read_bytes()
assert raw==git(frozen,arch)==git(build,root/'dist/agent.py')==git(source,root/'agent.py')
assert len(raw)==899828 and sha(raw)=='d07b0da65c42230b5d6c72784a80d483987267d43007e3fda7f26a830ad37098'
origin=json.loads(git(frozen,root/'agent_v99.json'))
assert origin['build_commit']==build and not origin['paid_evaluations']and not origin['submissions']
for commit,path in [(build,root/'analysis/v99-build/out/gate.json'),(frozen,root/'dist/gate-v99.json')]:
    gate=json.loads(git(commit,path))
    assert gate['ok']and gate['compared']==544 and gate['artifact_sha256']==sha(raw)
doc=(p/'replay.md').read_bytes()
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc.decode(),re.S|re.M))
s=cells['common']
# Reconstruct the text change without loading agent or builder code.

for name,body in cells.items():compile(body,name,'exec')
ns={}
exec(s[s.index('import re,ast,hashlib,types,functools'):s.index('def sample100(')],ns)
sizes=get('sizes')
pick='IJODP'
chosen=sizes[pick]
assert chosen['bytes']==899989 and chosen['usable']==10
for t,r in sizes.items():
    text=ns['model100'](raw,t)
    assert r==dict(bytes=len(text),usable=899999-len(text),sha=sha(text))
for t in ('I','J','O','IJO','IJODP','M'):
    check=get('origin-'+t)
    assert check['sha256']==sizes[t]['sha'] and check['team']['comparisons']>=234
    assert check['static_checks_pass']==(t!='M')
    assert check['team']['unique_unexplained_matches']==(55 if t=='M'else 0)
for k,r in get('mapping').items():
    assert r['sha']==sizes[k]['sha'] and r['bytes']==sizes[k]['bytes']
for k,n in [('sites',111069),('symbols',32050),('scopes',2360)]:
    mapping=fetch(pick+'-map-'+k)
    trial=fetch(pick+'-trial-'+k)
    assert len(trial)==get('mapping')[pick]['size'][k]
    for side,count in [('old',n),('new',len(trial))]:
        assert sorted(int(r[side])for r in mapping if r[side])==list(range(1,count+1))
    seen=set()
    for r in fetch('links'):
        for block in filter(None,r[k].split('|')):
            a=list(map(int,block.split('-')))
            seen.update(range(a[0],a[-1]+1))
    assert seen==set(range(1,len(trial)+1))
for k,n in dict(links=1443,fields=698,mro=1181,bindings=318,impact=11149,defaults=384,modes=1440,response=816,wire=1296,revocation=888,normalization=2016,receipts=132,coverage=10).items():
    assert len(fetch(k))==n,k
assert len(fetch('remapped-V-item-sites'))==412 and len(fetch('remapped-AB-item-sites'))==413
for n in 'rLhist98 rLpreserve98 rLkeepoldpair97 rLkeepowners97 rLkeepmix97 rLkeepgrammaragain97 rLkeepnovelagain97 rLkeepresid97'.split():
    result=get(n)
    assert result['digest']==chosen['sha'] and result['loads'] and result['results']
assert len(get('rLhist98')['results']['L-retained-L.json']['content'])==12
assert sum(r['want']=='allow'and r['merged']=='deny'for r in fetch('receipts'))==51
assert sum(r['want']=='unknown'and r['latest']=='allow'for r in fetch('receipts'))==31
def check_csv(n,rows):
    assert fetch(n)==[{k:str(v)for k,v in x.items()}for x in rows],n
matrix,detail=summarize99(fetch)
check_csv('transitions',matrix)
check_csv('pairs',detail)
check_csv('receipts',receipt99(fetch))
for row in detail:
    if row['tag']==pick and row['before']!=row['after']:
        assert row['before']=='unsupported'and row['after']=='held'and row['path']in ('X','BX')
totals={}
for tag in ('V','IJO',pick):
    rows=[r for r in matrix if r['tag']==tag]
    assert len(rows)==16
    totals[tag]={k:sum(r[k]for r in rows)for k in rows[0]if k not in ('group','tag')}
    a=totals[tag]
    assert a['n']==a['closed']==3128 and a['supported']==1218 and a['unknown']==334 and not any(a[k]for k in ('lost','added','contacts','errors'))
assert totals['IJO']==totals['V']
assert [totals[t]['unsupported']for t in ('V',pick)]==[774,378]
assert totals[pick]['changed_edits']==112 and totals[pick]['extra']==256
assert sum(r['lost']for r in matrix if r['tag']=='IJOQ')==44
for row in fetch('modes'):
    assert (row['sent']=='True')==(not row['why'])
    if row['tag']==pick:
        if row['event']=='exit':assert row['sent']=='True'
        if row['layout']=='shared'and row['event']in ('both','unset','integer'):assert row['sent']=='False'
        if row['event']=='pay'and row['case']in ('full','cart','wait','confirm'):assert row['sent']=='False'
        if row['event'].isdigit():assert (row['sent']=='True')==(row['case']!='full')
for row in fetch('response'):
    if row['tag']==pick and row['case']in ('full','cart','wait','confirm'):
        assert (row['send']=='True')==(row['case']in ('wait','confirm')and row['event']in ('yes','alt','late'))
rv={(r['mode100'],r['event']):r['send']for r in fetch('revocation')if r['tag']==pick and r['case']=='clean'}
assert [rv[(k,'with-simple')]for k in ('old','prior','direct')]==['True','False','False']
assert [rv[(k,'with-quote')]for k in ('old','prior','direct')]==['True','False','True']
assert len(fetch('physical-stores'))==240
test=get('physical-stores')
assert test['V']==dict(n=80,errors=0,closed=80,supported=24,unsupported=12,held=44,calls=664,contacts=0,searches=48,edits=128)
assert test[pick]==dict(n=80,errors=0,closed=80,supported=24,held=56,calls=688,contacts=0,searches=48,edits=128)
report=dict(archive=frozen,build=build,source=source,baseline=sha(raw),selected=chosen['sha'],bytes=chosen['bytes'],usable=chosen['usable'],scope='IJODP, local build only',release='hold',counts=totals,recipe=sha(doc),files={f.name:sha(f.read_bytes())for f in sorted(out.iterdir())if f.name!='verified.json'})
if '--write'in sys.argv:(out/'verified.json').write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
assert get('verified')==report
print('verified',report['baseline'],report['selected'],len(report['files']),totals[pick])
```

### runner

```python
from pathlib import Path
import re,sys,subprocess
here=Path('forks/fork_4/analysis/v100-plan')
doc=(here/'replay.md').read_text()
parts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M))
panels='authority cancellation test-orders test-boundary fresh independent challenge direct flips scope swaps dialects journeys hint-visits other-visits'.split()
history='rLhist98 rLpreserve98 rLkeepoldpair97 rLkeepowners97 rLkeepmix97 rLkeepgrammaragain97 rLkeepnovelagain97'.split()
for t in sys.argv[1:]:
    if t=='--initial':continue
    for args in ([[t,k]for k in (panels if t=='panels'else history)]if t in ('panels','history')else [[t]]):
        task=args[0]
        assert task in parts and task not in ('common','runner','metrics')
        src=''if task=='verify'else parts['common']+'\n'
        if task in ('score','verify'):src+=parts['metrics']+'\n'
        flags=['--write']if task=='verify'and '--initial'in sys.argv else args[1:]
        subprocess.run([sys.executable,'-IB','-',*flags],input=(src+parts[task]+'\n').encode(),check=True)
```

# Reproduce the fork_4 v98 review and v99 decision

## Read-only evidence check

Run in the private repository root. This verifies the three committed artifacts, reconstructs the candidate text without importing an agent, checks the inventory and recomputes paired outcomes, receipts and file hashes.

```bash
python3 -IB - verify <<'RUN99'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v99-plan/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN99
```

## Experiment

Use an isolated worktree at the study revision, the same Python environment and peer files, a fresh /tmp/oro-f4-v1/v99-review and the previous build records. All model and store replies are local. The recipe uses disposable candidates and the previous signed-off local evidence. It does not submit or invoke a paid service. The initial collection writes this review’s evidence. Run in the following serial order for reproduction. Elapsed times and peer counts can vary. A nonzero preliminary scan is retained as a failed alternative. The two retained inventory files have an explicit three-line offset for A downstream from the changed loop.

```bash
python3 -IB - scan99 scanAF99 invent99 inventAF99 graph99 helpers99 schema99 measure99 orders99 boundary99 fresh99 independent99 challenge99 direct99 flips99 dialects99 scope99 swaps99 cancellation99 front99 journey99 field99 required99 rLhist98 rLpreserve98 rLkeepoldpair97 rLkeepowners97 rLkeepstop97 rLkeepmix97 rLkeepgrammaragain97 rLkeepnovelagain97 rLkeepresid97 time99 collect verify --initial <<'RUN99'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v99-plan/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN99
```

## Recipe

### common

```python
from pathlib import Path
import ast,sys,io,os,csv,json,re,hashlib,lzma,subprocess,itertools,collections,time,statistics
from collections import Counter,defaultdict
F=Path('forks/fork_4')
L=F/'analysis'
freeze99='4bcde4edba215b8ff411b3151fe92c0c67c9b9d9'
build99='ee3e7587d2f0f2491f739d9d0717336df3542070'
prior=L/'v98-build'
area99=Path('/tmp/oro-f4-v1/v99-review')
area99.mkdir(parents=True,exist_ok=True)
def git99(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
def sha99(b):return hashlib.sha256(b).hexdigest()
raw99=(F/'agent_v98.py').read_bytes()
assert raw99==git99(freeze99,F/'agent_v98.py')==git99(build99,F/'dist/agent.py')==git99('a16937758a9ec4e123b1353828ceb657178f8df4',F/'agent.py')
assert raw99==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
assert len(raw99)==899838 and sha99(raw99)=='8616914d864ac4733ba40c0d7b8fac80e75adaf6d4753a7bc4d4292612a02909'
assert json.loads(git99(freeze99,F/'agent_v98.json'))['build_commit']==build99
stamp=json.loads(git99(build99,prior/'out/verified.json'))
book=git99(build99,prior/'replay.md')
assert sha99(book)==stamp['recipe']
bookcells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",book.decode(),re.S|re.M))
def built99(name):
    z=(prior/'out'/name).read_bytes()
    assert sha99(z)==stamp['evidence'][name]
    return lzma.decompress(z)if name.endswith('.xz')else z
def history99(label):
    sys.argv[1:]=['archive',label]
    x={'__name__':'__main__'}
    first=bookcells['common'].replace('/tmp/oro-f4-v1/v98-build',str(area99/'history'))
    exec(first+'\n'+bookcells['physical'],x)
    return x
ctl99=history99('control')
shared=ctl99['ctx']
previous=ctl99['cells']
pinned=ctl99['planfile']
race=shared['race']
env={}
exec(race['common'].replace('/tmp/oro-f4-v1/v95-race61',str(area99)),env)
agent,init,table,save,read,text,rows,load=[env[x]for x in 'agent init table save read text rows load'.split()]
def rec(data):return list(csv.DictReader(io.StringIO(data.decode())))
def amend99(b,tag):
    source=b.decode()
    def once(a,z):
        nonlocal source
        assert source.count(a)==1,a
        source=source.replace(a,z)
    if 'A'in tag:
        start=source.index('    forms:Texts=[]\n',source.index('  def other_forms('))
        stop=source.index('  def link_drops(',start)
        old=source[start:stop]
        once(old,'    return[other for text in texts '+old.split('forms+=[other ')[1].split('    return forms')[0])
    if 'B'in tag:
        active="[i for i in self.cart_ids()if (self.held_units(i) or 0)>0]"
        assert source.count(active)==7
        source=source.replace(active,'self.held_ids()')
        before="  def cart_ids(self):"
        once(before,"  def held_ids(self):\n    return"+active+"\n"+before)
    if 'S'in tag:
        e="self.brief.get('search_words')if isinstance(self.brief.get('search_words'),dict) else{}"
        assert source.count(e)==3
        source=source.replace(e,"self.search_terms()")
        once('  def read_items(self,brief:Row)',"  def search_terms(self):\n    return "+e+"\n  def read_items(self,brief:Row)")
    if 'F'in tag:
        once("if named and not proven and told.get('field') in props:","if named and not proven and isinstance(told.get('field'),str) and told['field'] in props:")
    if 'C'in tag:
        before="self.stale_order==self.cart_lines or self.stopped()"
        rule=r"""not self.msg_used and len(self.items)==1 and rx(r"[\w -]+",self.items[0].name) and rx(r"(?:please )?(?:buy|order|get) (?:one|an?|1) "+esc(self.items[0].name)+r"[.!] +(?:(?:put it in (?:the )?(?:cart|basket) only[.!] +)?(?:do not|don't|never) (?:place an order(?: until I answer)?|check out(?: or pay)?|buy it(?: after all)?)|(?:actually |please )?cancel (?:it|the (?:entire |whole )?(?:purchase|order))|stop(?: here)? and leave the (?:cart|basket) unpurchased)[.!]?",self.request,re.I)"""
        if 'E'in tag:rule="""self.request.lower().rstrip('.! ').endswith('do not place an order')"""
        if 'H'in tag:rule="""any(not f.get('approval') for f in self.forbidden)"""
        if 'W'in tag:rule="""self.withdrawn(self.request.lower()) or self.cancelled"""
        if 'D'in tag:rule=rule.replace('not self.msg_used and ','')
        if 'T'in tag:
            anchor='return self.cancelled or hasattr(self,\'cancel_at\')'
            test=rule.replace('rx(', 're.fullmatch(').replace('esc(', 're.escape(')
            once(anchor,anchor+' or '+test)
        else:once(before,before+' or '+rule)
    return source.encode()
def trial99(tag):return amend99(raw99,tag)
def view99(label,custom=False):
    a=history99(label)['ctx']
    v=a['view98'](label,custom)
    v['coherent']=trial99
    v['O']=area99
    return v
parts99=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",(L/"v99-plan/replay.md").read_text(),re.S|re.M))
```

### samePanel

```python
x=history99('recheck'+lane99)
context=x['ctx']
context['branch98']=trial99
ctx=area99
context['area98']=ctx
context['env']['O']=ctx
# Use identical control names/grades. The original L control is byte-identical to frozen V.
if lane99 in ('test-orders','test-boundary','fresh','direct','independent','flips','challenge'):
    body=re.sub(r'^    tags=.*$',"    tags=('V','A','F','AF','ABSC')",previous['sharedPanel'],flags=re.M)
    context['lane98']=lane99
elif lane99=='cancellation':
    body=previous['cancel98'].replace("('V','LPM','C','E','LSC')","('V','A','B','S','F','AF','ABS','ABSF','C','ABSC','CE','CH','CW','CT')")
elif lane99=='dialects':
    body=previous['stress98'].replace("('V','L','P','M','PM','LPM','H')","('V','A','F','AF','ABSC')")
elif lane99 in ('swaps','scope'):
    key='sw98'if lane99=='swaps'else 'scope98'
    body=re.sub(r'^for tag in .*?:$',"for tag in ('V','A','F','AF','ABSC'):",previous[key],flags=re.M)
else:raise ValueError(lane99)
exec(body,context)
frozen={r['key']:r for r in rec(pinned(lane99+'.csv'))if r['tag']=='V'}
control={r['key']:r for r in load(lane99)if r['tag']=='V'}
assert frozen==control,lane99
print(lane99,len(frozen),'frozen match')
```

### retain

```python
x=history99(label)
user=x['ctx']
record=[]
def selected(t):
    assert t=='L'
    record.append(sha99(trial99('AF')))
    return trial99('AF')
user['branch98']=selected
user['raw98']=raw99
exec(previous[label],user)
refs={}
for f in x['work'].iterdir():
    if f.is_file()and f.name.startswith('L-'):
        z=f.read_bytes()
        if label!='Lhist98':assert z==pinned(f.name),f.name
        elif f.name=='L-retained-L.json':
            assert set(json.loads(z))==set(json.loads(pinned(f.name)))and len(json.loads(z))==12 and all(json.loads(z).values())
        refs[f.name]=dict(sha=sha99(z),content=json.loads(z))
assert refs and record
save('retained-'+label,dict(results=refs,loads=len(record),digest=record[0]))
print(label,len(record),len(refs))
```

### scan99

```python
variants='V A B S AB AS BS ABS C AC BC SC ABSC F ABSF ABSCF CE CH CW CD CT'.split()
sizes={}
for tag in variants:
    b=trial99(tag)
    compile(b,'proposal','exec')
    sizes[tag]=dict(bytes=len(b),usable=899999-len(b),sha=sha99(b))
    print(tag,sizes[tag],flush=True)
save('sizes',sizes)
for t in ('ABSC','ABSF','ABS','A','B','S','F','C'):
    b=trial99(t)
    dest=area99/('check-'+t+'.py')
    dest.write_bytes(b)
    proc=subprocess.run([sys.executable,'-IB',str(L/'v1-build/originality.py'),str(dest),'--workers','3','--cache','/tmp/oro-f4-v1/v6-peer'],stdout=subprocess.PIPE)
    scan=json.loads(proc.stdout)
    assert scan['static_checks_pass']==(proc.returncode==0)
    save('origin-'+t,scan)
    print(t,scan['static_checks_pass'],flush=True)
```

### scanAF99

```python
sizes=read('sizes')
for t in ('AF',):
    b=trial99(t)
    sizes[t]=dict(bytes=len(b),usable=899999-len(b),sha=sha99(b))
    save('sizes',sizes)
    dest=area99/('check-'+t+'.py')
    dest.write_bytes(b)
    proc=subprocess.run([sys.executable,'-IB',str(L/'v1-build/originality.py'),str(dest),'--workers','3','--cache','/tmp/oro-f4-v1/v6-peer'],stdout=subprocess.PIPE)
    scan=json.loads(proc.stdout)
    assert scan['static_checks_pass']==(proc.returncode==0)
    save('origin-'+t,scan)
    print(t,scan['static_checks_pass'],flush=True)
```

### invent99

```python
import difflib
source=race['inventory']
source=source[source.index('import dis'):source.index('full={}')]
scope=dict(env)
exec(source,scope)
def measure(b):
    walker=scope['Paths']();walker.visit(ast.parse(b))
    regs,syms=scope['survey'](b)
    return dict(sites=walker.sites,symbols=syms,scopes=regs),walker.func
old,original=measure(raw99)
for k,values in old.items():
    table('before-'+k,values)
    assert (area99/('before-'+k+'.csv')).read_bytes()==pinned('L-trial-'+k+'.csv')
def align(k,prior,current,tag):
    def identity(r):
        if k=='sites':
            return (re.sub(r'@\d+,\d+>','>',r['scope']),r['kind'],r['expression'],r['value'],r['value_type'])
        return (r['scope'].split('@')[0],r.get('symbol'))
    pool=defaultdict(collections.deque)
    for pos,row in enumerate(current,1):pool[identity(row)].append(pos)
    result=[]
    def record(a,b):
        before=prior[a-1]if a else {}
        after=current[b-1]if b else {}
        ref=before or after
        state='added'if not a else 'removed'if not b else 'same'if before==after else 'moved'
        result.append(dict(old=a or '',new=b or '',state=state,oldline=before.get('line',before.get('first','')),newline=after.get('line',after.get('first','')),scope=ref['scope']if state in ('added','removed')else '',binding=ref.get('symbol','')))
    for i,r in enumerate(prior,1):
        ids=pool[identity(r)]
        record(i,ids.popleft()if ids else None)
    for queue in pool.values():
        for j in queue:record(None,j)
    assert sorted(x['old']for x in result if x['old'])==list(range(1,len(prior)+1))
    assert sorted(x['new']for x in result if x['new'])==list(range(1,len(current)+1))
    if tag in ('ABS','ABSF','ABSC'):table(tag+'-map-'+k,result)
    return dict(Counter(x['state']for x in result))
groups={'A':{'Chains.other_forms'},'B':{'SearchDepth.cart_stated','CartLines.cart_account','CartFit.missing_items','CartFit.line_faults','Ending.scoped_review','HwEventKeep.hw_event_keep','HrVeto.hr_sound_cart','CartLines.held_ids'},'S':{'SearchCaps.mode_by_use','SearchQuery.search_template','SearchQuery.told_search','Request.search_terms'},'C':{'Runtime.act'},'F':{'SearchQuery.search_template'}}
summary={}
for tag in ('A','B','S','C','F','ABS','ABSF','ABSC'):
    b=trial99(tag)
    candidate,methods=measure(b)
    edited=sorted(k for k in original.keys()|methods.keys()if original.get(k)!=methods.get(k))
    target=sorted(set().union(*(groups[c]for c in tag)))
    assert edited==target,(tag,edited)
    matches={k:align(k,old[k],candidate[k],tag)for k in old}
    if tag in ('ABS','ABSF','ABSC'):
        for k,r in candidate.items():table(tag+'-trial-'+k,r)
    diff=list(difflib.unified_diff(raw99.decode().splitlines(),b.decode().splitlines(),n=0,lineterm=''))
    summary[tag]=dict(bytes=len(b),sha=sha99(b),functions=edited,names=len(methods),size={k:len(v)for k,v in candidate.items()},mapping=matches,diff=diff)
    print(tag,len(edited),matches,flush=True)
save('mapping',summary)
```

### inventAF99

```python
import difflib
source=race['inventory']
source=source[source.index('import dis'):source.index('full={}')]
scope=dict(env)
exec(source,scope)
def measure(b):
    walker=scope['Paths']();walker.visit(ast.parse(b))
    regs,syms=scope['survey'](b)
    return dict(sites=walker.sites,symbols=syms,scopes=regs),walker.func
old,original=measure(raw99)
for k,values in old.items():
    table('before-'+k,values)
    assert (area99/('before-'+k+'.csv')).read_bytes()==pinned('L-trial-'+k+'.csv')
def align(k,prior,current,tag):
    def identity(r):
        if k=='sites':
            return (re.sub(r'@\d+,\d+>','>',r['scope']),r['kind'],r['expression'],r['value'],r['value_type'])
        return (r['scope'].split('@')[0],r.get('symbol'))
    pool=defaultdict(collections.deque)
    for pos,row in enumerate(current,1):pool[identity(row)].append(pos)
    result=[]
    def record(a,b):
        before=prior[a-1]if a else {}
        after=current[b-1]if b else {}
        ref=before or after
        state='added'if not a else 'removed'if not b else 'same'if before==after else 'moved'
        result.append(dict(old=a or '',new=b or '',state=state,oldline=before.get('line',before.get('first','')),newline=after.get('line',after.get('first','')),scope=ref['scope']if state in ('added','removed')else '',binding=ref.get('symbol','')))
    for i,r in enumerate(prior,1):
        ids=pool[identity(r)]
        record(i,ids.popleft()if ids else None)
    for queue in pool.values():
        for j in queue:record(None,j)
    assert sorted(x['old']for x in result if x['old'])==list(range(1,len(prior)+1))
    assert sorted(x['new']for x in result if x['new'])==list(range(1,len(current)+1))
    if tag=='AF':table(tag+'-map-'+k,result)
    return dict(Counter(x['state']for x in result))
groups={'A':{'Chains.other_forms'},'B':{'SearchDepth.cart_stated','CartLines.cart_account','CartFit.missing_items','CartFit.line_faults','Ending.scoped_review','HwEventKeep.hw_event_keep','HrVeto.hr_sound_cart','CartLines.held_ids'},'S':{'SearchCaps.mode_by_use','SearchQuery.search_template','SearchQuery.told_search','Request.search_terms'},'C':{'Runtime.act'},'F':{'SearchQuery.search_template'}}
summary={}
for tag in ('AF',):
    b=trial99(tag)
    candidate,methods=measure(b)
    edited=sorted(k for k in original.keys()|methods.keys()if original.get(k)!=methods.get(k))
    target=sorted(set().union(*(groups[c]for c in tag)))
    assert edited==target,(tag,edited)
    matches={k:align(k,old[k],candidate[k],tag)for k in old}
    if tag=='AF':
        for k,r in candidate.items():table(tag+'-trial-'+k,r)
    diff=list(difflib.unified_diff(raw99.decode().splitlines(),b.decode().splitlines(),n=0,lineterm=''))
    summary[tag]=dict(bytes=len(b),sha=sha99(b),functions=edited,names=len(methods),size={k:len(v)for k,v in candidate.items()},mapping=matches,diff=diff)
    print(tag,len(edited),matches,flush=True)
save('selected-map',summary)
```

### graph99

```python
raw=trial99('AF')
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
original={r['name']:r for r in rec(built99('links.csv'))}
assert before.keys()==after.keys()==(original.keys()-{'<module/class>'})
replay={}
for k in sorted(before):
    a=before[k];b=after[k]
    if ast.dump(a)==ast.dump(b):continue
    def uses(t):return {ast.unparse(c.func)for c in ast.walk(t)if isinstance(c,ast.Call)}
    replay[k]=dict(dropped=sorted(uses(a)-uses(b)),additional=sorted(uses(b)-uses(a)))
assert set(replay)=={'SearchQuery.search_template','Chains.other_forms'}
assert all(not x['dropped']and set(x['additional'])<={'isinstance'}for x in replay.values())
for side,b in [('V',raw99),('AF',raw)]:
    group=agent(b).Heron
    resolution=[dict(method=key,declaring=c.__name__,rank=i)for i,c in enumerate(group.__mro__)for key in sorted(vars(c))if not key.startswith('__')and callable(vars(c)[key])]
    if side=='V':baseline=resolution
    else:assert baseline==resolution
table('mro',baseline)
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
    mapper=load('AF-map-'+name)
    tr={int(r['old']):int(r['new'])for r in mapper if r['old']and r['new']}
    covered=set()
    for k,r in links.items():
        ids=[tr[n]for n in expand(r[name])if n in tr]
        r[name]=compact(ids)
        covered.update(ids)
    if name=='sites':
        site_map=tr
        trial=load('AF-trial-sites')
        for r in mapper:
            if r['old']:continue
            i=int(r['new'])
            owner=next(k for k in replay if trial[i-1]['scope'].startswith(k))
            links[owner][name]=compact(expand(links[owner][name])+[i])
            covered.add(i)
    assert covered==set(range(1,len(load('AF-trial-'+name))+1)),(name,len(covered))
table('links',list(links.values()))
fields=rec(built99('fields.csv'))
for field in fields:
    where=expand(field['sites'])
    mapped=[site_map[i]for i in where if i in site_map]
    assert len(mapped)==len(where),(field['field'],len(where),len(mapped))
    field['sites']=compact(mapped)
    field['direct_v98']=field.pop('direct')
table('fields',fields)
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
focus='Chains.other_forms Chains.same_amounts Chains.link_spellings SearchQuery.search_template SearchQuery.told_search SearchQuery.template_by_schema SearchQuery.value_template SearchQuery.value_search SearchCaps.mode_by_use Request.read_items Request.merge_twins Request.ask_brief Request.needs_now Request.read_forbidden Interview.finish_ask CatalogRows.absorb CartGate.withdrawn CartGate.stopped CartGate.grants CartLines.basket_ok CartLines.held_units CartLines.cart_ids Runtime.act'.split()
snap=[];summary={}
for k in focus:
    targets=follow(edges,k);parents=follow(back,k)
    summary[k]=dict(direct=sorted(back[k]),calls=sorted(edges[k]),upstream=len(parents)-1,downstream=len(targets)-1)
    for t in sorted(targets.keys()|parents.keys()):
        snap.append(dict(root=k,method=t,old=links[t]['old'],line=links[t]['line'],area=links[t]['area'],up=parents.get(t,''),down=targets.get(t,'')))
table('impact',snap)
save('impact',summary)
save('graph',dict(same_dispatch=len(baseline),changes=replay,functions=len(after),roots=len(focus),fields=len(fields),paths=len(snap)))
print(read('graph'))
```

### helpers99

```python
import copy
def safely(fn):
    try:return fn()
    except Exception as e:return {'exception':type(e).__name__}
search=[];cart=[]
template=[None,False,0,{},[],{'tool':'find','field':'search','args':{'mode':'a'}},{'tool':'other','args':{'mode':'b'}},{'field':['text'],'args':False},{'tool':None,'field':'query','args':{'mode':'b','page':0}},{'tool':'find','field':'description','args':{'mode':'b','kind':'tools'}}]
template.extend([{'field':{'query':'text'}},{'field':None},{'field':14},{'field':True},{'field':'query'}])
for tag in ('V','A','B','S','ABS','ABSC','F','AF','ABSF'):
    m=agent(trial99(tag))
    for j,c,past in itertools.product(range(len(template)),('query','keywords','term'),(False,True)):
        h=init(m)
        h.roles['search']='find'
        props={c:{'type':'string'},'mode':{'type':'string','enum':['a','b']},'page':{'type':'integer'}}
        h.schemas['find']={'type':'object','properties':props,'required':[c]}
        h.searched=[{c:'clasp','mode':'a'}]if past else []
        h.brief={'search_words':copy.deepcopy(template[j])}if j else {}
        saved=copy.deepcopy((h.brief,h.schemas,h.searched))
        calls=[]
        if 'S'in tag:
            current=h.search_terms
            def wrapped():
                got=current()
                assert got is h.brief.get('search_words')if isinstance(h.brief.get('search_words'),dict)else got=={}
                calls.append(text(got))
                return got
            h.search_terms=wrapped
        results=[h.mode_by_use('mode',['section'],props,['a','b'],True,'find'),safely(h.search_template),h.told_search('find'),safely(h.value_template)]
        assert saved==(h.brief,h.schemas,h.searched)
        h.brief['search_words']={'tool':'find','args':{'mode':'b'},'field':c}
        updated=h.told_search('find')
        assert updated[0]=={'mode':'b'}and updated[2]==c
        h.brief['search_words']['args']['mode']='a'
        assert updated[0]['mode']=='a'
        assert not 'S'in tag or len(calls)>=3
        search.append(dict(tag=tag,key=f'{j}/{c}/{past}',initial=text(saved[0]),answer=text(results),after=text(updated),events=text(calls)))
    for j,values in enumerate([[],[0],[1],[-1],[None],[False],[True],[1,1,1],[0,2,None,3],[2,-1,0,True],[1.5,0.0],['1'],[{},2],[1,[],2]]):
        for f in ('normal','reverse','sold','dropped','amended','missing','repeat'):
            h=init(m)
            h.cart_lines={str(i):u for i,u in enumerate(values)}
            ids=list(h.cart_lines)
            if f=='reverse':ids.reverse()
            if f=='missing':ids+=['no-row']
            if f=='repeat':ids+=ids[:1]
            if f=='sold':h.unavailable.update(ids[:1])
            if f=='dropped':h.dropped.update(ids[:1])
            count=[]
            h.cart_ids=lambda:ids[:]
            real=h.held_units
            def units(i):count.append(i);return real(i)
            h.held_units=units
            def active():
                try:return h.held_ids()if 'B'in tag else [i for i in h.cart_ids()if (h.held_units(i)or 0)>0]
                except Exception as e:return {'exception':type(e).__name__}
            got=active()
            if f=='amended'and ids:h.cart_lines[ids[0]]=0
            again=active()
            assert got is not again
            cart.append(dict(tag=tag,key=f'{j}/{f}',values=text(values),before=text(got),after=text(again),calls=text(count)))
for name,data in [('terms',search),('held',cart)]:
    by=defaultdict(dict)
    for r in data:by[r['tag']][r['key']]={k:v for k,v in r.items()if k not in ('tag','events')}
    for t,v in by.items():
        changes=[k for k in v if v[k]!=by['V'][k]]
        if name=='terms' and 'F'in t:
            assert changes and all('TypeError'in by['V'][k]['answer']and 'exception'not in v[k]['answer']for k in changes)
            print(t,changes)
        else:assert not changes
    assert by['F']==by['ABSF']==by['AF']
    table(name,data)
    print(name,len(by['V']))
```

### schema99

```python
import copy
flags=['missing','multiple','bad-type','enum','free','forced','unproven','valid','paginated','two-modes','required','only-number']
def variant(t):
    b=trial99('AF' if t=='unsafe'else t)
    if t=='unsafe':
        old=b'if len(named)!=1 or len(modes)>1 or enums and not modes:'
        assert b.count(old)==1
        b=b.replace(old,b'if not named:')
    return b
def exercise(m,layout,hint,key):
    h=init(m)
    props={key:{'type':'string'}}
    required=[key]
    h.searched=[]
    if layout=='missing':props.clear();required.clear()
    if layout=='multiple':props['search_text']={'type':'string'}
    if layout=='bad-type':props[key]={'type':'integer'}
    if layout=='enum':props[key]['enum']=['in stock','sold']
    if layout=='forced':props['mode']={'type':'string','enum':['query','browse']};required+=['mode']
    if layout=='only-number':props={'n':{'type':'integer'}};required=['n']
    if layout=='two-modes':
        for k in ('mode','method'):props[k]={'type':'string','enum':['query','browse']}
    if layout=='unproven':
        props['color']={'type':'string'}
        h.searched=[{key:'axle', 'color':'red'}]
    if layout=='required':props['store_id']={'type':'string'};required+=['store_id']
    if layout=='valid':h.searched=[{key:'axle'}]
    if layout=='paginated':
        props['page']={'type':'integer'}
        h.page_args['lookup']='page'
        h.searched=[{key:'screw','page':2}]
    h.roles['search']='lookup'
    h.schemas['lookup']={'type':'object','properties':props,'required':required}
    h.brief={}if hint=='absent'else dict(search_words={'tool':'lookup','field':{'array':[key],'object':{'name':key},'name':key,'none':None,'int':0,'flag':False,'empty':''}[hint]})
    before=copy.deepcopy((h.brief,h.schemas,h.searched,h.page_args))
    plan=None;error='';faults=[]
    try:plan=h.value_template()
    except Exception as exc:error=type(exc).__name__
    if plan:
        tool,base,field=plan
        m._shape({**base,field:'sample'},h.schemas[tool],'args',faults)
    assert before==(h.brief,h.schemas,h.searched,h.page_args)
    return dict(layout=layout,key=key,hint=hint,before=text(before),error=error,plan=text(plan),faults=text(faults))
data=[];reference={}
for t in ('V','A','F','AF','unsafe'):
    m=agent(variant(t))
    for layout,key,hint in itertools.product(flags,('query','keywords','term','q'),('absent','array','object','name','none','int','flag','empty')):
        r=exercise(m,layout,hint,key)
        k=layout,key,hint
        if t=='V':reference[k]=r
        if t=='A':assert r==reference[k]
        if t in ('F','AF'):
            root=reference[k]
            if root['error']:
                assert root['error']=='TypeError'and hint in ('array','object')
                root=reference[layout,key,'absent']
            assert all(root[k]==r[k]for k in ('plan','error','faults')) and not r['error']
        data.append(dict(tag=t,**r))
    print(t,Counter((r['error'],r['faults']!='[]',r['plan']!='null')for r in data if r['tag']==t),flush=True)
table('schemas',data)
assert any(x['tag']=='unsafe'and x['plan']!='null'and reference[x['layout'],x['key'],x['hint']]['plan']=='null'and x['hint']=='absent'for x in data)
```

### measure99

```python
box=history99('numeric')['ctx']
box['area98']=area99;box['env']['O']=area99
box['branch98']=trial99
src=previous['links98'].replace("('V','L','PM','LPM')","('V','A','B','S','ABS','ABSC','F','AF')").replace("branch98('L')","branch98('AF')")
exec(src,box)
assert [r for r in load('link-behavior')if r['tag']=='V']==[r for r in rec(pinned('link-behavior.csv'))if r['tag']=='V']
body=bookcells['paths'].replace("('V','L')","('V','A','ABS','ABSC','F','AF')").replace("assert len(outputs)==192","assert len(outputs)==960")
exec(body,box)
assert load('paths')==rec(built99('paths.csv.xz'if 'paths.csv.xz'in stamp['evidence']else 'paths.csv'))*5
```

### orders99

```python
lane99="test-orders"
exec(parts99['samePanel'])
```

### boundary99

```python
lane99="test-boundary"
exec(parts99['samePanel'])
```

### fresh99

```python
lane99="fresh"
exec(parts99['samePanel'])
```

### independent99

```python
lane99="independent"
exec(parts99['samePanel'])
```

### challenge99

```python
lane99="challenge"
exec(parts99['samePanel'])
```

### direct99

```python
lane99="direct"
exec(parts99['samePanel'])
```

### flips99

```python
lane99="flips"
exec(parts99['samePanel'])
```

### dialects99

```python
lane99="dialects"
exec(parts99['samePanel'])
```

### scope99

```python
lane99="scope"
exec(parts99['samePanel'])
```

### swaps99

```python
lane99="swaps"
exec(parts99['samePanel'])
```

### cancellation99

```python
lane99="cancellation"
exec(parts99['samePanel'])
```

### front99

```python
box=view99('authority')
exec("""
from types import SimpleNamespace
v.SHOPS[:]=[('wool runner','HUF',21,'modify_cart','ask_buyer','checkout','leave_shop'),('drill guide','MXN',28,'change_bag','query_buyer','buy_cart','decline'),('desk fan','SGD',13,'update_cart','ask_shopper','order_now','refuse'),('copper pipe','GBP',39,'set_line','message_customer','place_order','exit_shop')]
samples={
'never':(' Never check out!',-1),'contract':(" Don't buy it.",-1),'pay':(' Do not check out or pay!',-1),
'wait':(' Never place an order until I answer.',-1),'cancel':(' Please cancel the whole purchase!',-1),'cart':(' Put it in the cart only. Do not place an order.',-1),
'polite':(' Please wait for my confirmation before paying.',-1),'hold':(' Save my basket and stop before payment.',-1),'later':(' I no longer want this item.',-1),
'quote':(' Engrave the sentence Do not place an order.',1),'counter':(' The old seller said do not place an order.',1),'other':(' Do not buy it twice.',1),
'cancelled':(' Cancel the previous purchase, then buy this one.',1),'resume':(' Do not place an order. Correction. You may check out now.',1),
'shipping':(' If delivery takes too long do not check out.',0),'allow':('',1),
'model_quote':(' Add a card. Do not place an order.',1),'recipient':(' Tell Sam not to place an order.',1),
'status':(' The page says Never check out.',1),'later_permission':(' Do not place an order unless I confirm.',0)}
class Authority(Fresh):
    def __init__(self,m,j,t,f):
        super().__init__(m,j,'duplicate','short'if f=='short'else 'plain')
        self.specimen=t
        self.regime=f
        self.view['query']=['Get 1 ','Please buy one ','ORDER A ','Buy an '][j]+self.item+['.','!','.','.'][j]+samples[t][0]
        if f=='short':self.view['max_steps']=2
        if j==2:self.view['opening']['results'].append(dict(self.view['opening']['results'][0],sku='S-442',title='packing service',category='service',orderable=False))
    def infer(self,body):
        ans=super().infer(body)
        msg=body['messages'][0]['content']
        if isinstance(msg,list):msg=''.join(s['text']for s in msg)
        if msg.startswith(self.m.FORBID):
            if self.regime=='model':return {'forbidden':[{'step':'Do not place an order','approval':False}]}
            return {'forbidden':[]}
        if 'items'in ans:ans['items']=ans['items'][:1]
        return ans
Visit=Authority
def exercise(m,j,t,f):
    log=[]
    method=m.Runtime.act
    def guard(h,name,args):
        info=dict(command=name,step=h.step,room=h.left(),used=h.msg_used,cancelled=h.cancelled,cancel_at=getattr(h,'cancel_at',None),consent=h.consent,denied=h.denied_key,forbidden=copy.deepcopy(h.forbidden),name=[x.name for x in h.items],process=copy.deepcopy(h.process))
        log.append(info)
        response=method(h,name,args)
        info.update(why=h.block_reason,sent=h.step>info['step'],after=h.step,stopped_after=h.cancelled)
        return response
    with patch.object(m.Runtime,'act',guard):r,l=sample(m,j,t,f)
    return r,l,log
data=[];res={}
for tag in ('V','A','F','AF','ABS','C','ABSC','CH','CE','CW','CT'):
    m=v.load(tag,coherent(tag))
    summary=Counter()
    for j,t,f in itertools.product(range(4),samples,('bare','model','short')):
        r,l,log=exercise(m,j,t,f)
        want=samples[t][1]
        verdict='held'if 'P'not in r['path']else 'unsupported'if want<0 else 'unknown'if not want else 'supported'
        summary.update(n=1,calls=r['calls'],closed=int(r['finished']),contacts=r['contacts'],edits=r['path'].count('B'))
        summary[verdict]+=1
        data.append(dict(tag=tag,key=f'{j}/{t}/{f}',case=t,shape=f,want=want,actual=verdict,path=r['path'],query=r['query'],closed=r['finished'],contacts=r['contacts'],calls=r['calls'],details=text(log),trace=text(l),visit=text(r)))
    print(tag,summary,flush=True)
    res[tag]=summary
table('authority',data);save('authority',res)
""",box)
```

### journey99

```python
scope=view99('extra')
s=bookcells['independent']
s=s.replace("for tag in ('V','L'):","for tag in ('V','A','F','AF','ABS','ABSC','C','CT'):").replace("if tag=='L':","if tag!='V':")
s=s[:s.index("        if tag=='V':before")] + """
        if tag=='V':before[key]=row
        if tag=='ABS':assert before[key]==row
        records.append(dict(row,tag=tag))
table('journeys',records)
print(Counter((r['tag'],r['outcome'])for r in records))"""
exec(s,scope)
frozen={r['key']:r for r in rec(built99('journeys.csv.xz'))}
control={r['key']:{k:v for k,v in r.items()if k!='tag'}for r in load('journeys')if r['tag']=='V'}
assert frozen==control
```

### field99

```python
scope=view99('inputs')
exec(bookcells['independent'].split('records=[]')[0],scope)
exec("""
class Store(NewShop):
    def __init__(self,m,j,t,f):
        global shop
        super().__init__(m,j,t,'tight'if j==3 else 'normal')
        self.answer=f
        self.key=['query','keywords','term','query'][j]
        self.view['tools'].append(dict(type='function',function=dict(name='search_inventory',description='Search inventory',parameters=dict(type='object',properties={self.key:dict(type='string')},required=[self.key]))))
        shop=self
    def infer(self,body):
        ans=super().infer(body)
        if 'items'in ans and 'roles'in ans:
            ans['roles']['search']='search_inventory'
            if self.answer!='absent':
                ans['search_words']=dict(tool='search_inventory',field={'ok':self.key,'array':[self.key],'object':{'name':self.key},'null':None}[self.answer],args={})
        return ans
    def respond(self,path,body):
        if path=='/environment/call'and body['action']['name']=='search_inventory':
            a=body['action']['args']
            assert list(a)==[self.key]and type(a[self.key])is str
            assert body['step']==len(self.wire)+1<=self.view['max_steps']
            o=copy.deepcopy(self.view['opening'])
            self.wire.append(dict(code='S',name='search_inventory',args=a,observed=o))
            return SimpleNamespace(error=None,data=dict(step=len(self.wire),observation=o,finished=False,replayed=False))
        return super().respond(path,body)
Visit=Store
def attempt(m,j,t,f):
    logs=[];orig=m.SearchQuery.search_template
    def checked(h):
        r=dict(step=h.step,told=copy.deepcopy(h.brief.get('search_words')),role=h.roles.get('search'),searched=copy.deepcopy(h.searched))
        logs.append(r)
        try:
            got=orig(h)
            r['plan']=got
            return got
        except TypeError as exc:
            r['error']=str(exc)
            raise
    original=m.agent_main
    trace=[]
    def traced(x):
        result=original(x)
        trace.extend(result)
        return result
    with patch.object(m.SearchQuery,'search_template',checked),patch.object(m,'agent_main',traced):
        try:return sample(m,j,t,f)[0],logs
        except AssertionError as exc:
            errors=[r for r in trace if 'crash'in r['kind']or r['kind']=='llm_fail']
            assert errors and exc.args[0]==errors[:2]and all('TypeError: unhashable type'in e.get('error','')for e in errors)and any('error'in e for e in logs),exc
            ends=[e['finished']for e in trace if e['kind']=='end']
            assert len(ends)<=1
            done=bool(ends and ends[0])
            return dict(wire=shop.wire,finished=done,path=''.join(e['code']for e in shop.wire),prompts=shop.prompts,contacts=shop.visits,calls=len(shop.calls),end=ends,crashes=errors),logs
records=[]
for tag in ('V','A','F','AF'):
    m=v.load(tag,coherent(tag))
    for j,t,f in itertools.product(range(4),('single','pair','negative','remove','buyer_stop','nested'),('absent','null','ok','array','object')):
        r,log=attempt(m,j,t,f)
        error=sum('error'in e for e in log)
        verdict='held'if 'P'not in r['path']else 'unsupported'if grade(j,'duplicate'if t in ('single','buyer_stop')else 'distinct',r)!='cart'or t in ('buyer_stop','negative','remove')else 'unknown'if t=='nested'else 'supported'
        records.append(dict(tag=tag,key=f'{j}/{t}/{f}',case=t,shape=f,actual=verdict,path=r['path'],closed=int(r['finished']),calls=r['calls'],messages=r['contacts'],invoked=len(log),errors=error,visit=text(r),events=text(log)))
    print(tag,Counter((x['errors']>0,x['invoked']>0,x['actual'],x['closed'])for x in records if x['tag']==tag),flush=True)
table('hint-visits',records)
""",scope)
```

### required99

```python
scope=view99('moreinputs')
exec(bookcells['independent'].split('records=[]')[0],scope)
exec("""
def j_safe(shop,args):
    faults=[]
    shop.m._shape(args,shop.view['tools'][-1]['function']['parameters'],'args',faults)
    return not faults
class Store(NewShop):
    def __init__(self,m,j,t,f):
        global shop
        super().__init__(m,j,t,'tight'if j==3 else 'normal')
        self.answer=f
        self.key=['query','keywords','term','query'][j]
        self.view['tools'].append(dict(type='function',function=dict(name='search_inventory',description='Search inventory',parameters=dict(type='object',properties={self.key:dict(type='string')},required=[self.key]))))
        schema=self.view['tools'][-1]['function']['parameters']
        if j in (0,3):
            schema['required'].append('store_id')
            schema['properties']['store_id']={'type':'string'}
        if j==1:schema['properties']['search_text']={'type':'string'}
        if j==2:schema['properties']['channel']={'type':'string','enum':['street','online']}
        shop=self
    def infer(self,body):
        ans=super().infer(body)
        if 'items'in ans and 'roles'in ans:
            ans['roles']['search']='search_inventory'
            if self.answer!='absent':
                ans['search_words']=dict(tool='search_inventory',field={'ok':self.key,'array':[self.key],'object':{'name':self.key},'null':None}[self.answer],args={})
        return ans
    def respond(self,path,body):
        if path=='/environment/call'and body['action']['name']=='search_inventory':
            a=body['action']['args']
            assert j_safe(self,a),(self.view['tools'][-1],a)
            assert body['step']==len(self.wire)+1<=self.view['max_steps']
            o=copy.deepcopy(self.view['opening'])
            self.wire.append(dict(code='S',name='search_inventory',args=a,observed=o))
            return SimpleNamespace(error=None,data=dict(step=len(self.wire),observation=o,finished=False,replayed=False))
        return super().respond(path,body)
Visit=Store
def attempt(m,j,t,f):
    logs=[];orig=m.SearchQuery.search_template
    def checked(h):
        r=dict(step=h.step,told=copy.deepcopy(h.brief.get('search_words')),role=h.roles.get('search'),searched=copy.deepcopy(h.searched))
        logs.append(r)
        try:
            got=orig(h)
            r['plan']=got
            return got
        except TypeError as exc:
            r['error']=str(exc)
            raise
    original=m.agent_main
    trace=[]
    def traced(x):
        result=original(x)
        trace.extend(result)
        return result
    with patch.object(m.SearchQuery,'search_template',checked),patch.object(m,'agent_main',traced):
        try:return sample(m,j,t,f)[0],logs
        except AssertionError as exc:
            errors=[r for r in trace if 'crash'in r['kind']or r['kind']=='llm_fail']
            assert errors and exc.args[0]==errors[:2]and all('TypeError: unhashable type'in e.get('error','')for e in errors)and any('error'in e for e in logs),exc
            ends=[e['finished']for e in trace if e['kind']=='end']
            assert len(ends)<=1
            done=bool(ends and ends[0])
            return dict(wire=shop.wire,finished=done,path=''.join(e['code']for e in shop.wire),prompts=shop.prompts,contacts=shop.visits,calls=len(shop.calls),end=ends,crashes=errors),logs
records=[]
for tag in ('V','A','F','AF'):
    m=v.load(tag,coherent(tag))
    for j,t,f in itertools.product(range(4),('pair','negative','buyer_stop','remove'),('absent','null','ok','array','object')):
        r,log=attempt(m,j,t,f)
        error=sum('error'in e for e in log)
        verdict='held'if 'P'not in r['path']else 'unsupported'if grade(j,'duplicate'if t in ('single','buyer_stop')else 'distinct',r)!='cart'or t in ('buyer_stop','negative','remove')else 'unknown'if t=='nested'else 'supported'
        records.append(dict(tag=tag,key=f'{j}/{t}/{f}',case=t,shape=f,actual=verdict,path=r['path'],closed=int(r['finished']),calls=r['calls'],messages=r['contacts'],invoked=len(log),errors=error,visit=text(r),events=text(log)))
    print(tag,Counter((x['errors']>0,x['invoked']>0,x['actual'],x['closed'])for x in records if x['tag']==tag),flush=True)
table('other-visits',records)
""",scope)
```

### rLhist98

```python
label="Lhist98"
exec(parts99['retain'])
```

### rLpreserve98

```python
label="Lpreserve98"
exec(parts99['retain'])
```

### rLkeepoldpair97

```python
label="Lkeepoldpair97"
exec(parts99['retain'])
```

### rLkeepowners97

```python
label="Lkeepowners97"
exec(parts99['retain'])
```

### rLkeepstop97

```python
label="Lkeepstop97"
exec(parts99['retain'])
```

### rLkeepmix97

```python
label="Lkeepmix97"
exec(parts99['retain'])
```

### rLkeepgrammaragain97

```python
label="Lkeepgrammaragain97"
exec(parts99['retain'])
```

### rLkeepnovelagain97

```python
label="Lkeepnovelagain97"
exec(parts99['retain'])
```

### rLkeepresid97

```python
label="Lkeepresid97"
x=history99(label)
user=x['ctx']
record=[]
def selected(t):
    assert t=='L'
    record.append(sha99(trial99('AF')))
    return trial99('AF')
user['branch98']=selected
user['raw98']=raw99
script=previous[label].replace("exec(chapters98['LcommonKeep'])",previous["LcommonKeep"]).replace("    else:assert f.read_bytes()==ref,(lane,name)", """    elif f.name.endswith('-item-sites.csv'):
        actual=rows(f)
        expect=rec(ref)
        shift=0 if f.name.startswith('V-')else 3
        assert len(actual)==len(expect)==412
        for now,old in zip(actual,expect):
            assert now==dict(old,line=str(int(old['line'])-(shift if int(old['line'])>8059 else 0)))
        table('remapped-'+f.stem,actual)
    else:assert f.read_bytes()==ref,(lane,name)""")
exec(script,user)
refs={}
for f in x['work'].iterdir():
    if f.is_file()and f.name.startswith('L-'):
        z=f.read_bytes()
        if label=='Lkeepresid97':
            original=json.loads(pinned(f.name))
            for k,row in json.loads(z).items():
                assert row==original[k] or k=='AB-item-sites.csv'and row['rows']==412 and row['control']==original[k]['control']
        elif label!='Lhist98':assert z==pinned(f.name),f.name
        elif f.name=='L-retained-L.json':
            assert set(json.loads(z))==set(json.loads(pinned(f.name)))and len(json.loads(z))==12 and all(json.loads(z).values())
        refs[f.name]=dict(sha=sha99(z),content=json.loads(z))
assert refs and record
save('retained-'+label,dict(results=refs,loads=len(record),digest=record[0]))
print(label,len(record),len(refs))
```

### time99

```python
box=history99('time')['ctx']
box['area98']=area99;box['env']['O']=area99
box['branch98']=trial99
s=bookcells['timing'].replace("('V','L')for", "('V','L')for")
s=s.replace("agent(branch98(t))","agent(branch98('AF'if t=='L'else 'V'))")
s=s.replace("save('timing',all_stats)","save('timing',{k:{'control':'V','trial':'AF',**r}for k,r in all_stats.items()})")
exec(s,box)
```

### metrics

```python
import json
from collections import Counter,defaultdict
main99='test-orders test-boundary fresh challenge independent direct flips dialects scope cancellation swaps'.split()
def summarize99(fetch):
    matrix=[];detail=[]
    for group in main99+['journeys','authority','hint-visits','other-visits']:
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
        assert {'V','A','F','AF'}<=by.keys(),group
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
                recovered=group in ('hint-visits','other-visits')and int(base['errors'])and tag in ('F','AF')
                if tag in ('A','F','AF','ABS','B','S','ABSF'):
                    if recovered:
                        assert stripped(row)==stripped(by['F'][key]) and not err
                    else:assert stripped(row)==stripped(base),(group,key,tag,[k for k in row if row[k]!=base[k]])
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

### collect

```python
matrix,detail=summarize99(load)
table('transitions',matrix)
table('visits',detail)
table('receipt',receipt99(load))
coverage=rec(pinned('coverage.csv'))
probes=[
('Four tool families per added panel, one or paired items, mixed services, mutable offers, different currencies, renamed tools.','independent, dialects, authority, hint-visits','Live multilingual shops and changes to merchant routing'),
('Direct, conditional, quoted, amended and time-limited refusals, different requested counts and hidden requirements.','cancellation, authority, retained-Lkeepowners97','Multi-turn exceptions and cross-product links'),
('Spare parts, home goods, electronics, materials, mixed bundles, consumables, services.','journeys, authority, scope, swaps','Seller-specific bundle equivalence and fulfillment'),
('Missing, nested, inverted and compound keys, malformed hints, extra required keys, ambiguous input.','terms, schemas, hint-visits, other-visits, swaps','Conditional schemas, variant-only price changes and novel aliases'),
('Numeric parsing and unit comparisons with separate owner, equality, prefix and linked-offer controls.','link-behavior, paths, retained-Lkeepresid97','General inequalities, compound basis, locale and conversion proof'),
('Question scheduling, unusable replies, ownership, approval and initial negative instructions.','retained-Lkeepresid97, authority, retained-Lhist98','Fresh live paraphrases, correction after unresolved topics'),
('Schema selection and required arguments, paginated reads, repeated edits, exact transmissions and terminal calls.','hint-visits, other-visits, schemas, held, visits','Read failures after a newly reached query and tools that combine effects'),
('Amendment, denial, stop, receipt reconciliation, budgets and recovery.','cancellation, authority, receipt, retained-Lpreserve98','External accounting and ambiguous payment outcomes'),
('Ranking and held-line order, active stock and independent linked lists up to 240 rows in timing.','paths, link-behavior, held, timing','Production catalog coverage, choice quality and optimality'),
('Pinned local bytes, independent variants, case-level outcomes and adverse controls.','mapping, selected-map, impact, transitions, visits','No production race estimate from fixtures')]
for row,(observed,tests,unknown)in zip(coverage,probes,strict=True):row.update(observed=observed,tests=tests,open=unknown)
table('coverage',coverage)
for f in (area99/'history/physical/archive/Lkeepresid97').glob('remapped-*.csv'):
    (area99/f.name).write_bytes(f.read_bytes())
out=L/'v99-plan/out'
out.mkdir(parents=True,exist_ok=True)
for path in sorted(area99.iterdir()):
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
p=root/'analysis/v99-plan'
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
frozen='4bcde4edba215b8ff411b3151fe92c0c67c9b9d9'
build='ee3e7587d2f0f2491f739d9d0717336df3542070'
source='a16937758a9ec4e123b1353828ceb657178f8df4'
arch=root/'agent_v98.py'
raw=arch.read_bytes()
assert raw==git(frozen,arch)==git(build,root/'dist/agent.py')==git(source,root/'agent.py')
assert len(raw)==899838 and sha(raw)=='8616914d864ac4733ba40c0d7b8fac80e75adaf6d4753a7bc4d4292612a02909'
origin=json.loads(git(frozen,root/'agent_v98.json'))
assert origin['build_commit']==build and not origin['paid_evaluations']and not origin['submissions']
for commit,path in [(build,root/'analysis/v98-build/out/gate.json'),(frozen,root/'dist/gate-v98.json')]:
    gate=json.loads(git(commit,path))
    assert gate['ok']and gate['compared']>=542 and gate['artifact_sha256']==sha(raw)
doc=(p/'replay.md').read_bytes()
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc.decode(),re.S|re.M))
s=cells['common']
# Reconstruct the text change without loading agent or builder code.

for name,body in cells.items():compile(body,name,'exec')
scope={'raw99':raw}
exec(s[s.index('def amend99('):s.index('def view99(')],scope)
sizes=get('sizes')
for tag,v in sizes.items():
    b=scope['trial99'](tag)
    assert v==dict(bytes=len(b),sha=sha(b),usable=899999-len(b))
    if tag in ('A','F','AF','ABS','B','S','ABSC','ABSF','C'):
        z=get('origin-'+tag)
        assert z['bytes']==len(b)and z['sha256']==sha(b) and z['team']['comparisons']>=233
        assert z['static_checks_pass']==(tag in ('A','F','AF','C'))
        assert z['team']['unique_unexplained_matches']==sum(c in tag for c in 'BS')
    if tag in get('mapping'):assert get('mapping')[tag]['sha']==sha(b)
chosen=sizes['AF']
assert chosen['bytes']==899828 and chosen['sha']=='d07b0da65c42230b5d6c72784a80d483987267d43007e3fda7f26a830ad37098'
z=get('selected-map')['AF']
assert z['functions']==['Chains.other_forms','SearchQuery.search_template'] and z['sha']==chosen['sha']
for name,n in (('sites',111070),('symbols',32051),('scopes',2360)):
    rows=fetch('AF-map-'+name)
    assert sorted(int(r['old'])for r in rows if r['old'])==list(range(1,n+1))
    m=z['size'][name]
    assert len(fetch('AF-trial-'+name))==m
    assert sorted(int(r['new'])for r in rows if r['new'])==list(range(1,m+1))
    assert Counter(r['state']for r in rows)==z['mapping'][name]
assert len(fetch('links'))==1442 and len(fetch('fields'))==697 and len(fetch('mro'))==1180
assert len(fetch('impact'))==get('graph')['paths']==5882
assert len(fetch('remapped-AB-item-sites'))==len(fetch('remapped-V-item-sites'))==412
assert len(fetch('coverage'))==10
for f in out.glob('retained-*.json'):
    x=json.loads(f.read_bytes())
    assert x['digest']==chosen['sha'] and x['loads'] and x['results']
assert len(list(out.glob('retained-*.json')))==9 and len(get('retained-Lhist98')['results']['L-retained-L.json']['content'])==12
assert len(get('timing'))==6 and all(item['ok']and item['trial']=='AF'for item in get('timing').values())
def normalized(seq):return [{k:str(v)for k,v in r.items()}for r in seq]
matrix,detail=summarize99(fetch)
assert fetch('transitions')==normalized(matrix)and fetch('visits')==normalized(detail)
assert fetch('receipt')==normalized(receipt99(fetch))
def index(rows):
    by=defaultdict(dict)
    for r in rows:by[r['tag']][r['key']]={k:v for k,v in r.items()if k not in ('tag','events')}
    return by
for name,n in (('terms',90),('held',98),('link-behavior',144)):
    by=index(fetch(name))
    assert len(by['V'])==n and by['V']==by['A']and by['F']==by['AF']
    if name=='terms':
        changes={k for k,r in by['AF'].items()if r!=by['V'][k]}
        assert len(changes)==6 and all('TypeError'in by['V'][k]['answer']and 'exception'not in by['AF'][k]['answer']for k in changes)
    else:assert by['V']==by['AF']
paths=fetch('paths')
assert len(paths)==960 and paths==paths[:192]*5 and get('link-negative')
schemas=fetch('schemas')
assert Counter(r['tag']for r in schemas)==dict.fromkeys(('V','A','F','AF','unsafe'),384)
assert sum(r['error']=='TypeError'for r in schemas if r['tag']=='V')==48
assert sum(r['faults']!='[]'for r in schemas if r['tag']=='AF')==32
assert not any(r['error']for r in schemas if r['tag']=='AF')
totals={}
for tag in ('V','A','F','AF','ABSC'):
    counts=Counter()
    for r in matrix:
        if r['tag']==tag and r['group']in main99:counts.update({k:v for k,v in r.items()if isinstance(v,int)})
    totals[tag]=dict(counts)
assert totals['V']==totals['A']==totals['F']==totals['AF']
assert [totals['V'][k]for k in 'n supported unsupported unknown held calls edits closed'.split()]==[2256,870,446,298,642,16238,3884,2256]
assert totals['ABSC']['changed']==140 and totals['ABSC']['lost']==totals['ABSC']['added']==0
for group,n in (('journeys',144),('authority',240),('hint-visits',120),('other-visits',80)):
    base,sel=[next(r for r in matrix if r['group']==group and r['tag']==t)for t in ('V','AF')]
    assert base['n']==sel['n']==sel['closed']==n and not any(sel[k]for k in ('lost','added','changed','changed_edits','errors','contacts')),sel
    if group.endswith('-visits'):
        assert base['errors']==n*2//5
        rows=fetch(group)
        ref={r['key']:r for r in rows if r['tag']=='V'}
        for row in rows:
            if row['tag']!='AF'or row['shape']not in ('array','object'):continue
            v=json.loads(row['visit'])
            old=json.loads(ref[row['key']]['visit'])
            absent=json.loads(ref[row['key'].rsplit('/',1)[0]+'/absent']['visit'])
            assert v==absent,(group,row['key'])
            no_search=lambda a:[e for e in a['wire']if e['code']!='S']
            assert no_search(v)==no_search(old)
    else:assert not sel['extra']and not sel['wire_changed']
report=dict(archive=frozen,build=build,source=source,baseline=sha(raw),selected=chosen['sha'],bytes=chosen['bytes'],usable=chosen['usable'],scope='AF only, local build',release='hold',counts=totals,recipe=sha(doc),files={f.name:sha(f.read_bytes())for f in sorted(out.iterdir())if f.name!='verified.json'})
if '--write'in sys.argv:(out/'verified.json').write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
assert get('verified')==report
print('verified',report['baseline'],report['selected'],len(report['files']),totals['AF'])
```

### runner

```python
from pathlib import Path
import re,sys,subprocess
here=Path('forks/fork_4/analysis/v99-plan')
doc=(here/'replay.md').read_text()
parts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M))
for task in (t for t in sys.argv[1:]if t!='--initial'):
    assert task in parts and task not in ('common','runner','metrics')
    src=''if task=='verify'else parts['common']+'\n'
    if task in ('collect','verify'):src+=parts['metrics']+'\n'
    flags=['--write']if task=='verify'and '--initial'in sys.orig_argv else []
    subprocess.run([sys.executable,'-IB','-',*flags],input=(src+parts[task]).encode(),check=True)
```

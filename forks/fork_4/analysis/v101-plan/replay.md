# Reproduce the fork_4 v100 review and v101 decision

## Read-only evidence check

Run at the private repository root. This checks the source, distribution, archive, peer gate and prior evidence by revision. It rebuilds all candidate texts in memory, accounts for every binding index, verifies the retained checks and recomputes paired outcomes from the raw rows. It never loads an agent.

```bash
python3 -IB - verify <<'RUN101'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v101-plan/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN101
```

## Experiment

Use the study revision in a separate worktree with its original peer files and interpreter. Start with an empty scratch location at /tmp/oro-f4-v1/v101-review. Only local model and store fixtures are used. The following command regenerates the data in that worktree. The signed branch generators also reproduce the exploratory comparisons made on byte-identical committed source before freeze. On a subsequent replay all branches start at the pinned archive. Peer inventory may vary by date. Serial execution is supported. Input order within each case is preserved. The independent panel carries a comparator column tied to the control in each study. Check that column against each original reference separately.

```bash
python3 -IB - scan inventory graph panels decimal stores fraction prior retained controls limits lifetimes dialogue replies names offers late schedule interleave score collect verify --initial <<'RUN101'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v101-plan/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN101
```

The strict historical check intentionally fails on reordered model arrival. One such run is recorded in concurrency.json. Preserve a new mismatch before repeating the strict check in a clean scratch area. The schedule cell separately forces both observed orders, checks identical wire effects and keeps both streams. No tolerance for a different action, result, bill or unaccounted request was introduced. The three stored source sizes and thirteen embedded digests in historical fixture reports are rebound only after verifying the exact original bytes.

### common

```python
from pathlib import Path
import sys,os,re,json,hashlib,lzma,io,csv,subprocess,collections
F=Path('forks/fork_4')
L=F/'analysis'
PLAN=L/'v100-plan'
BUILD=L/'v100-build'
TEMP=Path('/tmp/oro-f4-v1/v100-build')
PC='f712d77ebca90388bac82826a4b1cc9ff64aab21'
SC='85d05285118c5593d5f510b5decde86a9c570ead'
PIN='1f655f350b33e06d382224fb554d35808c2017bac78d63a770a533c4179b7daf'
def bsha(b):return hashlib.sha256(b).hexdigest()
def bget(p):return json.loads(p.read_bytes())
def bput(p,value):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(value,ensure_ascii=False,indent=1,sort_keys=True)+'\n')
def bgit(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
def bcells(z):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",z.decode(),re.S|re.M))
verified=json.loads(bgit(PC,PLAN/'out/verified.json'))
program=bgit(PC,PLAN/'replay.md')
assert bsha(program)==verified['recipe'] and verified['selected']==PIN
def bref(name):
    k=name if name in verified['files']else name+'.xz'
    b=(PLAN/'out'/k).read_bytes()
    assert bsha(b)==verified['files'][k]
    return lzma.decompress(b)if k.endswith('.xz')else b
trial=bcells(program)
source=F/'agent.py'
dist=F/'dist/agent.py'
archive=F/'agent_v100.py'
frozen=F/'agent_v99.py'
reference=bgit(verified['archive'],frozen)
target=bgit(SC,source)
assert bsha(reference)==verified['baseline']and frozen.read_bytes()==reference
assert bsha(target)==PIN and len(target)==899989<900000
def prepare100(side,job):
    loc={'source':source,'distribution':dist,'archive':archive}[side]
    assert loc.read_bytes()==target
    work=TEMP/'physical'/side/job
    work.mkdir(parents=True,exist_ok=True)
    script=trial['common'].replace('/tmp/oro-f4-v1/v100-review',str(work)).replace("assert raw100==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()","assert raw100==reference")
    ns=dict(__name__='__main__',reference=reference)
    exec(script,ns)
    assert ns['sample100']('IJODP')==target
    reads=[]
    def physical(tag):
        if tag=='V':return reference
        if tag!='IJODP':return ns['model100'](reference,tag)
        b=loc.read_bytes()
        assert b==target
        reads.append(bsha(b))
        return b
    ns.update(sample100=physical)
    return ns,work,reads

area=Path('/tmp/oro-f4-v1/v101-review')
(area/'log').mkdir(exist_ok=True,parents=True)
BUILD_REV='03e5179a33a8029e4133efa4507ebcc6e8159822'
FREEZE_REV='0ebd2eac1cca087108a92297fea0beaaaa9f1459'
control101=archive.read_bytes()
assert control101==bgit(FREEZE_REV,archive)==target==bgit(BUILD_REV,dist)
assert json.loads(bgit(FREEZE_REV,archive.with_suffix('.json')))['build_commit']==BUILD_REV
assert bgit(FREEZE_REV,F/'dist/gate-v100.json')==bgit(BUILD_REV,BUILD/'out/gate.json')
built101=bcells(bgit(BUILD_REV,BUILD/'replay.md'))
buildmeta=json.loads(bgit(BUILD_REV,BUILD/'out/verified.json'))
assert buildmeta['recipe']==bsha(bgit(BUILD_REV,BUILD/'replay.md'))
def fromBuild(k):
    b=bgit(BUILD_REV,BUILD/'out'/k)
    assert bsha(b)==buildmeta['files'][k]
    return lzma.decompress(b)if k.endswith('.xz')else b
import functools,re,sys,ast,collections,hashlib
@functools.lru_cache(maxsize=32)
def branch101(control,tag):
    s=control.decode()
    def fix(a,b,n=1):
        nonlocal s
        assert s.count(a)==n,(a,s.count(a))
        s=s.replace(a,b)
    if 'A'in tag:
        fix("getattr(self,'cart_seen_at',None)",'self.cart_seen_at',3)
    if 'B'in tag:
        first='    self.offer_deferred=False'
        fix(first,"    self.terminal_at=self.delivery_stop=self.notice_phase=self.free_delivery=self.choice_ceiling=None\n    self._once=self.offer_deferred=False")
        for field,n in (('terminal_at',4),('delivery_stop',3),('notice_phase',3),('free_delivery',3),('choice_ceiling',3),('_once',3)):
            d='False'if field=='_once'else 'None'
            fix("getattr(self,'"+field+"',"+d+")","self."+field,n)
    if 'D'in tag:tag=tag+'G'
    if 'N'in tag or 'W'in tag or 'G'in tag:
        old=next(x for x in s.splitlines()if '(stop:=re.fullmatch(' in x)
        line=old.replace(r'[.!]\s+(?:((?:actually |please )?',r'[.!] (?:please )?(?:((?:actually )?').replace('((?:please )?wait','(wait').replace('check out','check ?out').replace('self.request.strip()',"""' '.join(self.request.replace('’',"'").split())""")
        if 'W'in tag:line=line.replace(r'([\w -]+)','(.+)').replace(' and stop[1].casefold()==self.items[0].name.casefold()','')
        if 'G'in tag:line=line.replace(r'([\w -]+)',r'([\w /+.\-]+)').replace('stop[1].casefold()==self.items[0].name.casefold()',"""stop[1].casefold()==' '.join(self.items[0].casefold().split())""".replace('items[0].casefold','items[0].name.casefold'))
        assert 'please )?(?:((?:actually )?'in line
        if 'D'in tag:line=line.replace(r'([\w /+.\-]+)',r'((?:[\w /+\-]|(?<=\d)\.(?=\d))+)')
        fix(old,line)
    if any(v in tag for v in 'RCTU'):
        marker="    key=self.order_key()\n    if not self.gate_stage or self.gate_stage=='order':"
        match="rx(r'i (?:withdraw|revoke|rescind|take back) my (?:approval|permission|consent)[.!]?',reply)"
        guard='current and (plain or alt) and self.consent==key'
        if 'C'in tag:guard='current and (plain or alt) and self.cart_lines and self.order_question(text)'
        if 'T'in tag:guard='current and (plain or alt) and self.cart_lines'
        if 'U'in tag:guard='self.cart_lines'
        insert=f"    if {guard} and {match}:\n      self.consent,self.denied_key='',key\n      return\n"
        fix(marker,marker[:marker.index('    if')]+insert+marker[marker.index('    if'):])
    if 'K'in tag or 'S'in tag:
        anchor="        if (not hasattr(self,'confirming_key') and is_d and any(k in channels"
        scope="self.cart_lines"if 'K'in tag else "self.consent==key"
        guard="current and (plain or alt) and "+scope+" and rx(r'i (?:withdraw|revoke|rescind|take back) my (?:approval|permission|consent)[.!]?',reply)"
        fix(anchor,'        if '+guard+' or '+anchor.strip()[3:])
    return s.encode()
from collections import Counter,defaultdict
TEMP=area/'history'
def setup101(label):
    ns,work,path=prepare100('archive',label)
    ns['R']=area
    ns['raw100']=control101
    def arm(t):return branch101(control101,t)
    basecontext=ns['context100']
    def isolated(k):
        old=ns['R']
        try:
            ns['R']=work
            state=basecontext(k)
        finally:ns['R']=old
        state['trial99']=arm
        return state
    ns.update(context100=isolated,sample100=arm)
    return ns
def save101(name,v):bput(area/(name+'.json'),v)
def get101(name):return bget(area/(name+'.json'))
def rows101(src):return list(csv.DictReader(io.StringIO(src.decode())))
def read101(name):return rows101((area/(name+'.csv')).read_bytes())
def table101(name,rows):
    with (area/(name+'.csv')).open('w',newline='')as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
def encode101(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
```

### scan

```python
labels='V A B AB N G R C U T ABR ABN ABG AG BG RG ABGR ABNR ABNC ABGT ABGU ABWR'.split()
sizes={}
for tag in labels:
    data=branch101(control101,tag)
    assert len(data.decode().encode())==len(data)
    compile(data,'agent.py','exec')
    sizes[tag]=dict(bytes=len(data),usable=899999-len(data),sha=bsha(data))
    print(tag,len(data),flush=True)
bput(area/'sizes.json',sizes)
for t in ('ABGR','ABNR','ABR','ABG','AB','R','G','A','B'):
    dest=area/('trial-'+t+'.py')
    dest.write_bytes(branch101(control101,t))
    p=subprocess.run([sys.executable,'-IB',str(L/'v1-build/originality.py'),str(dest),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer'],stdout=subprocess.PIPE)
    scan=json.loads(p.stdout)
    assert scan['static_checks_pass']==(p.returncode==0)and scan['sha256']==sizes[t]['sha']
    (area/('origin-'+t+'.json')).write_bytes(p.stdout)
    print(t,scan['static_checks_pass'],scan['team']['comparisons'],scan['team']['unique_unexplained_matches'],flush=True)
labels='K S GK ABK ABGK ABGS ABNK ABWK'.split()
sizes=bget(area/'sizes.json')
for tag in labels:
    data=branch101(control101,tag)
    assert len(data.decode().encode())==len(data)
    compile(data,'agent.py','exec')
    sizes[tag]=dict(bytes=len(data),usable=899999-len(data),sha=bsha(data))
    print(tag,len(data),flush=True)
bput(area/'sizes.json',sizes)
for t in ('ABGK','ABGS','K','ABK'):
    assert sizes[t]['bytes']>0
    dest=area/('trial-'+t+'.py')
    dest.write_bytes(branch101(control101,t))
    p=subprocess.run([sys.executable,'-IB',str(L/'v1-build/originality.py'),str(dest),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer'],stdout=subprocess.PIPE)
    scan=json.loads(p.stdout)
    assert scan['static_checks_pass']==(p.returncode==0)and scan['sha256']==sizes[t]['sha']
    (area/('origin-'+t+'.json')).write_bytes(p.stdout)
    print(t,scan['static_checks_pass'],scan['team']['comparisons'],scan['team']['unique_unexplained_matches'],flush=True)
labels='D DK ABD ABDK'.split()
sizes=bget(area/'sizes.json')
for tag in labels:
    data=branch101(control101,tag)
    assert len(data.decode().encode())==len(data)
    compile(data,'agent.py','exec')
    sizes[tag]=dict(bytes=len(data),usable=899999-len(data),sha=bsha(data))
    print(tag,len(data),flush=True)
bput(area/'sizes.json',sizes)
for t in ('ABDK','ABD','D','DK'):
    assert sizes[t]['bytes']>0
    dest=area/('trial-'+t+'.py')
    dest.write_bytes(branch101(control101,t))
    p=subprocess.run([sys.executable,'-IB',str(L/'v1-build/originality.py'),str(dest),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer'],stdout=subprocess.PIPE)
    scan=json.loads(p.stdout)
    assert scan['static_checks_pass']==(p.returncode==0)and scan['sha256']==sizes[t]['sha']
    (area/('origin-'+t+'.json')).write_bytes(p.stdout)
    print(t,scan['static_checks_pass'],scan['team']['comparisons'],scan['team']['unique_unexplained_matches'],flush=True)
sizes=get101('sizes')
for t in ('GR','ABW','ABT','ABU'):
    z=branch101(control101,t)
    compile(z,'agent.py','exec')
    sizes[t]=dict(sha=bsha(z),bytes=len(z),usable=899999-len(z))
save101('sizes',sizes)
```

### inventory

```python
ns=setup101('map')
ns['source_table']=bref
s=trial['inventory'].replace('reference100(n.replace','source_table(n.replace').replace("'AF-trial-'","'IJODP-trial-'")
s=s.replace("if tag=='IJODP':","if tag=='ABGR':").replace("('I','J','O','IJO','DP','IJODP')","('A','B','G','R','AB','GR','ABGR')")
exec(s,ns)
assert get101('mapping')['ABGR']['sha']==get101('sizes')['ABGR']['sha']

ns=setup101('map')
ns['source_table']=bref
prior=get101('mapping')
s=trial['inventory'].replace('reference100(n.replace','source_table(n.replace').replace("'AF-trial-'","'IJODP-trial-'")
s=s.replace("if tag=='IJODP':","if tag=='ABGK':").replace("('I','J','O','IJO','DP','IJODP')","('K','S','GK','ABG','ABK','ABGK')")
exec(s,ns)
assert get101('mapping')['ABGK']['sha']==get101('sizes')['ABGK']['sha']
save101('mapping',{**prior,**get101('mapping')})

ns=setup101('map')
ns['source_table']=bref
prior=get101('mapping')
s=trial['inventory'].replace('reference100(n.replace','source_table(n.replace').replace("'AF-trial-'","'IJODP-trial-'")
s=s.replace("if tag=='IJODP':","if tag=='ABDK':").replace("('I','J','O','IJO','DP','IJODP')","('D','DK','ABD','ABDK')")
exec(s,ns)
assert get101('mapping')['ABDK']['sha']==get101('sizes')['ABDK']['sha']
save101('mapping',{**prior,**get101('mapping')})
```

### graph

```python
import itertools
agent=setup101('graph')['context100']('analysis')['agent']
raw99=control101
raw=branch101(control101,'ABDK')
table,load,save,read=table101,read101,save101,get101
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
original={r['name']:r for r in rows101(bref('links.csv'))}
assert after.keys()==before.keys()==original.keys()-{'<module/class>'}
replay={}
for k in sorted(before):
    a=before[k];b=after[k]
    if ast.dump(a)==ast.dump(b):continue
    def uses(t):return {ast.unparse(c.func)for c in ast.walk(t)if isinstance(c,ast.Call)}
    replay[k]=dict(dropped=sorted(uses(a)-uses(b)),additional=sorted(uses(b)-uses(a)))
assert set(replay)==set(read('mapping')['ABDK']['functions'])
for k,d in replay.items():
    if k!='Request.read_request':
        assert not d['additional']and set(d['dropped'])<={'getattr'},(k,d)
    else:
        assert all(x.endswith(('.split','.replace','.casefold','.join'))for x in d['additional']),d
        assert set(d['dropped'])<={'self.request.strip','self.items[0].name.casefold'},d
for side,b in [('V',raw99),('AF',raw)]:
    group=agent(b).Heron
    resolution=[dict(method=key,declaring=c.__name__,rank=i)for i,c in enumerate(group.__mro__)for key in sorted(vars(c))if not key.startswith('__')and callable(vars(c)[key])]
    if side=='V':baseline=resolution
    else:assert baseline==resolution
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
    mapper=load('ABDK-map-'+name)
    tr={int(r['old']):int(r['new'])for r in mapper if r['old']and r['new']}
    covered=set()
    for k,r in links.items():
        ids=[tr[n]for n in expand(r[name])if n in tr]
        r[name]=compact(ids)
        covered.update(ids)
    trial=load('ABDK-trial-'+name)
    if name=='sites':site_map=tr
    for r in mapper:
        if r['old']:continue
        i=int(r['new'])
        anchor=trial[i-1]['scope'].split('@')[0]
        owner='<module/class>' if anchor=='CartGate' else next(k for k in sorted(list(replay),key=len,reverse=True) if anchor==k or anchor.startswith(k+'.'))
        links[owner][name]=compact(expand(links[owner][name])+[i])
        covered.add(i)
    assert covered==set(range(1,len(trial)+1))
fields=rows101(bref('fields.csv'))
sites=load('ABDK-trial-sites')
targets='cart_seen_at terminal_at delivery_stop notice_phase free_delivery choice_ceiling _once request items cart_only cancelled stale_order pending_lines cart_lines early_terms unknown_terms early_clock hold_exit plain_prefix checkout_step offer_deferred consent approved_scope denied_key'.split()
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
assert back['CartGate.hold_payment']=={'Runtime.act','CartGate.payment_warning'}
table('links',list(links.values()))
focus=sorted(set(read('mapping')['ABDK']['functions'])|set('Request.ask_brief Request.read_items Request.merge_twins Request.needs_now Request.read_forbidden Interview.finish_ask CartGate.stopped CartGate.order_key CartGate.approval_scope CartGate.grants CartGate.withdrawn CartLines.basket_ok CartLines.basket_effect Cart._state Ending.plain_decline Ending.bare_finish Ending.finish Loom.run SearchQuery.search_template SearchQuery.told_search CatalogRows.absorb Chains.same_amounts CartGate.hold_payment CartGate.approval_due CartGate.forbids_message HrCore.send_cancel_notice CartGate.amend CartGate.order_question HrCore.gate CartGate.payment_warning CartLines.basket_key Runtime.issue'.split()))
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
ns=setup101('panel-'+kind)
tags=('V','A','B','AB','G','K','GK','ABGK','ABNK','ABWK')if kind in ('novel',)else ('V','AB','ABGK')
ns['tags101']=tags
if kind=='novel':
    s=trial['novel'].replace("('V','IJO','IJODP','IJOU','IJOH','IJOQ')","tags101").replace("('novel.csv','novel.json')","('novel.csv',)")
    exec(s,ns)
else:
    s=trial['panels'].split("full=read100(kind)")[0]
    if kind in ('direct','independent','cancellation'):
        s=s.replace("previous100['samePanel']",'currentPanel')
        ns['currentPanel'] = ns['previous100']['samePanel'].split('exec(body,context)')[0]+"""
# Require exact v100 row equality in the calling cell instead of v97-v98 identity.
if lane99=='cancellation':body=body.split('exec(s,box)')[0]+'exec(s,box)'
else:body=body.split('    here=load(job)')[0]+'visit_panel(lane98)'
exec(body,context)"""
    exec(re.sub(r'^tags=.*$',"tags=tags101",s,flags=re.M),ns)
def indexed(rows,t):
    body=[r for r in rows if r['tag']==t]
    values={r['key']:{k:v for k,v in r.items()if k!='tag'}for r in body}
    assert len(body)==len(values)>0
    return values
visits=read101(kind)
base=indexed(visits,'V')
def frozen_rows(kind,now,old):
    if kind=='independent':
        # The base column records each trial's control, not this row's outcome.
        ref={r['key']:r for r in rows101(bref(kind+'.csv'))if r['tag']=='V'}
        assert all(now[k]['base']==now[k]['actual'] and old[k]['base']==ref[k]['actual']for k in now)
        assert sum(now[k]['base']!=old[k]['base']for k in now)==12
        old={k:dict(r,base=now[k]['actual'])for k,r in old.items()}
    assert now==old,kind
frozen_rows(kind,base,indexed(rows101(bref(kind+'.csv')),'IJODP'))
for t in tags:
    v=indexed(visits,t)
    if t in ('A','B','AB','K'):assert v==base,t
    if t in ('G','GK'):assert v==indexed(visits,'ABGK')
    assert set(v)==set(base)
    print(kind,t,len(v),len([k for k in v if v[k]!=base[k]]),flush=True)
```

### decimal

```python
kind=sys.argv[1]
ns=setup101('decimal-'+kind)
targetD=area/'decimal'
targetD.mkdir(exist_ok=True)
ns['R']=targetD
tags=('V','D','DK','ABDK')if kind in ('novel','cancellation','authority')else ('V','ABDK')
ns['tags101']=tags
if kind=='novel':
    s=trial['novel'].replace("('V','IJO','IJODP','IJOU','IJOH','IJOQ')","tags101").replace("('novel.csv','novel.json')","('novel.csv',)")
    exec(s,ns)
else:
    s=trial['panels'].split("full=read100(kind)")[0]
    if kind in ('direct','independent','cancellation'):
        s=s.replace("previous100['samePanel']",'currentPanel')
        ns['currentPanel'] = ns['previous100']['samePanel'].split('exec(body,context)')[0]+"""
# Require exact v100 row equality in the calling cell instead of v97-v98 identity.
if lane99=='cancellation':body=body.split('exec(s,box)')[0]+'exec(s,box)'
else:body=body.split('    here=load(job)')[0]+'visit_panel(lane98)'
exec(body,context)"""
    exec(re.sub(r'^tags=.*$',"tags=tags101",s,flags=re.M),ns)
def indexed(rows,t):
    body=[r for r in rows if r['tag']==t]
    values={r['key']:{k:v for k,v in r.items()if k!='tag'}for r in body}
    assert len(body)==len(values)>0
    return values
visits=rows101((targetD/(kind+'.csv')).read_bytes())
import time
for _ in range(480):
    if (area/(kind+'.csv')).exists():break
    time.sleep(1)
prior=read101(kind)
if any(r['tag']=='ABGK'for r in prior):
    visits=[r for r in prior if r['tag']not in tags]+visits
    table101(kind,visits)
base=indexed(visits,'V')
def frozen_rows(kind,now,old):
    if kind=='independent':
        # The base column records each trial's control, not this row's outcome.
        ref={r['key']:r for r in rows101(bref(kind+'.csv'))if r['tag']=='V'}
        assert all(now[k]['base']==now[k]['actual'] and old[k]['base']==ref[k]['actual']for k in now)
        assert sum(now[k]['base']!=old[k]['base']for k in now)==12
        old={k:dict(r,base=now[k]['actual'])for k,r in old.items()}
    assert now==old,kind
assert base==indexed(prior,'V')
frozen_rows(kind,base,indexed(rows101(bref(kind+'.csv')),'IJODP'))
for t in tags:
    v=indexed(visits,t)
    if t in ('A','B','AB','K'):assert v==base,t
    if t in ('D','DK'):assert v==indexed(visits,'ABDK')
    assert set(v)==set(base)
    print(kind,t,len(v),len([k for k in v if v[k]!=base[k]]),flush=True)
```

### stores

```python
job=sys.argv[1]
ns=setup101(job)
state=ns['context100']('fresh')
v=state['view99']('fresh')
v['O']=area
template=built101['fresh_stops']
exec(template[template.index("s=ns['previous100']"):template.index('exec(s,v)')])
tags=('V','AB','ABGK','ABNK','ABWK','G','K')
s=s.replace(repr(('V','IJODP')),repr(tags)).replace('fresh-stops',job)
if job=='catalog-stops':
    for name,item in [('rubber gasket','micro filter 3/8'),('storage sleeve','screen 15.6'),('pivot bolt','type A+B'),('bike light','folding shelf')]:
        s=s.replace(name,item)
    s=s[:s.index('samples=')]+"""samples={
'cancel':(' Please cancel it.',-1),'reject':(' Don’t buy it after all.',-1),
'wait':(' Never    place an order until I answer.',-1),'stop':(' Please do not checkout.',-1),
'cart':(" Put it in the basket only. Don’t check out or pay.",-1),
'confirm':(' PLEASE WAIT FOR MY CONFIRMATION BEFORE PAYING.',-1),
'negative':(' Please hold off on ordering.',-1),'it':(' Please do not purchase it.',-1),
'allow':('',1),'inscription':(' Print this on the box. Never check out.',1),
'third':(' Tell Sam. Please cancel it.',1),'corrected':(' Please cancel it. Correction, order it now.',1),
'prior':(' Please cancel the earlier purchase.',1),'exception':(' Do not buy it if the package is open.',0),
'service':(' Do not order the setup service.',1),'later':(' Wait for my confirmation before paying if delivery is extra.',0)}
"""+s[s.index('class Authority'):]
exec(s,v)
rows=read101(job)
def index_rows(rows,t):
    items=[x for x in rows if x['tag']==t]
    tab={x['key']:dict(x,tag='V')for x in items}
    assert len(items)==len(tab)==192
    return tab
base=index_rows(rows,'V')
if job=='challenge-stops':assert base==index_rows(rows101(fromBuild('fresh-stops.csv.xz')),'IJODP')
for t in tags:
    d=index_rows(rows,t)
    if t in ('AB','K'):assert d==base
    if t=='G':assert d==index_rows(rows,'ABGK')
    assert all(r['closed']=='True'and r['contacts']=='0'for r in d.values())
    print(t,Counter((x['case'],x['path'])for x in d.values()))
```

### fraction

```python
job=sys.argv[1]
ns=setup101(job)
state=ns['context100']('fresh')
v=state['view99']('fresh')
decimal=area/'decimal'
decimal.mkdir(exist_ok=True)
v['O']=decimal
template=built101['fresh_stops']
exec(template[template.index("s=ns['previous100']"):template.index('exec(s,v)')])
tags=('V','ABDK','D','K')
s=s.replace(repr(('V','IJODP')),repr(tags)).replace('fresh-stops',job)
if job=='catalog-stops':
    for name,item in [('rubber gasket','micro filter 3/8'),('storage sleeve','screen 15.6'),('pivot bolt','type A+B'),('bike light','folding shelf')]:
        s=s.replace(name,item)
    s=s[:s.index('samples=')]+"""samples={
'cancel':(' Please cancel it.',-1),'reject':(' Don’t buy it after all.',-1),
'wait':(' Never    place an order until I answer.',-1),'stop':(' Please do not checkout.',-1),
'cart':(" Put it in the basket only. Don’t check out or pay.",-1),
'confirm':(' PLEASE WAIT FOR MY CONFIRMATION BEFORE PAYING.',-1),
'negative':(' Please hold off on ordering.',-1),'it':(' Please do not purchase it.',-1),
'allow':('',1),'inscription':(' Print this on the box. Never check out.',1),
'third':(' Tell Sam. Please cancel it.',1),'corrected':(' Please cancel it. Correction, order it now.',1),
'prior':(' Please cancel the earlier purchase.',1),'exception':(' Do not buy it if the package is open.',0),
'service':(' Do not order the setup service.',1),'later':(' Wait for my confirmation before paying if delivery is extra.',0)}
"""+s[s.index('class Authority'):]
exec(s,v)
rows=rows101((decimal/(job+'.csv')).read_bytes())
def index_rows(rows,t):
    items=[x for x in rows if x['tag']==t]
    tab={x['key']:dict(x,tag='V')for x in items}
    assert len(items)==len(tab)==192
    return tab
base=index_rows(rows,'V')
if job=='challenge-stops':assert base==index_rows(rows101(fromBuild('fresh-stops.csv.xz')),'IJODP')
for t in tags:
    d=index_rows(rows,t)
    if t in ('AB','K'):assert d==base
    if t=='D':assert d==index_rows(rows,'ABDK')
    assert all(r['closed']=='True'and r['contacts']=='0'for r in d.values())
    print(t,Counter((x['case'],x['path'])for x in d.values()))
import time
for _ in range(480):
    if (area/(job+'.csv')).exists():break
    time.sleep(1)
prior=read101(job)
assert index_rows(prior,'V')==base
table101(job,[r for r in prior if r['tag'] not in tags]+rows)
save101(job,{**get101(job),**bget(decimal/(job+'.json'))})
```

### prior

```python
job=sys.argv[1]
ns=setup101('retained-'+job)
if job=='rLhist98':exec("if True:"+built101['physical'].split("if job=='rLhist98':",1)[1].split('body=trial[label]')[0])
cell='residual'if job=='rLkeepresid97'else 'history'
exec(trial[cell].replace("sample100('IJODP')","sample100('ABGK')"),ns)
x=get101(job)
y=json.loads(bref(job+'.json'))
def history_match(job,x,y,files):
    if job=='rLhist98':
        assert len(x['results']['L-retained-L.json']['content'])==12
        return
    if job!='rLkeepresid97':
        assert x['results']==y['results'],job
        return
    a=x['results']['L-keep-resid97.json']
    b=y['results']['L-keep-resid97.json']
    assert a.keys()==b.keys()
    for k in b['content']:
        c=a['content'][k];d=b['content'][k]
        if k!='AB-item-sites.csv':assert c==d,k
        else:
            assert c['control']==d['control']and c['rows']==d['rows']==413
            p=files('remapped-'+k)
            ref=bref('remapped-'+k)
            def uses(p):return Counter((r['scope'],r['family'],r['name'],r['receiver'],r['operation'])for r in rows101(p))
            assert uses(p)==uses(ref)
            assert all(i['source']==j['source'] or i['scope']==j['scope']=='Request.read_request' and '(stop:='in i['source']and '(stop:='in j['source']for i,j in zip(rows101(p),rows101(ref)))
history_match(job,x,y,lambda n:(area/n).read_bytes())
def history_proof(root,x,y,tag):
    a=x['results']['L-retained-L.json']['content']
    b=y['results']['L-retained-L.json']['content']
    assert a.keys()==b.keys()
    redone={}
    for k in a:
        assert a[k].keys()==b[k].keys()
        for name,h in a[k].items():
            f,=root.rglob('retained/'+k+'/out/'+name)
            raw=f.read_bytes()
            assert bsha(raw)==h and raw.count(x['digest'].encode())==1
            g=raw.replace(x['digest'].encode(),PIN.encode())
            if k in ('reread','integrity','active'):
                code=str(get101('sizes')[tag]['bytes']).encode()
                assert g.count(code)==1
                g=g.replace(code,b'899989')
            assert bsha(g)==b[k][name],(k,name)
            redone[name]=dict(raw=h,rebound=bsha(g))
    save101('proof-'+tag,redone)
if job=='rLhist98':history_proof(ns['R']/'history99/physical/archive/rLhist98',x,y,'ABGK')
print(job,x['digest'],len(x['results']))
```

### retained

```python
job=sys.argv[1]
ns=setup101('recheck-'+job)
ns['R']=area/'retained'
ns['R'].mkdir(exist_ok=True)
if job=='rLhist98':exec("if True:"+built101['physical'].split("if job=='rLhist98':",1)[1].split('body=trial[label]')[0])
cell='residual'if job=='rLkeepresid97'else 'history'
exec(trial[cell].replace("sample100('IJODP')","sample100('ABDK')"),ns)
x=bget(ns['R']/(job+'.json'))
y=json.loads(bref(job+'.json'))
def history_match(job,x,y,files):
    if job=='rLhist98':
        assert len(x['results']['L-retained-L.json']['content'])==12
        return
    if job!='rLkeepresid97':
        assert x['results']==y['results'],job
        return
    a=x['results']['L-keep-resid97.json']
    b=y['results']['L-keep-resid97.json']
    assert a.keys()==b.keys()
    for k in b['content']:
        c=a['content'][k];d=b['content'][k]
        if k!='AB-item-sites.csv':assert c==d,k
        else:
            assert c['control']==d['control']and c['rows']==d['rows']==413
            p=files('remapped-'+k)
            ref=bref('remapped-'+k)
            def uses(p):return Counter((r['scope'],r['family'],r['name'],r['receiver'],r['operation'])for r in rows101(p))
            assert uses(p)==uses(ref)
            assert all(i['source']==j['source'] or i['scope']==j['scope']=='Request.read_request' and '(stop:='in i['source']and '(stop:='in j['source']for i,j in zip(rows101(p),rows101(ref)))
history_match(job,x,y,lambda n:(ns['R']/n).read_bytes())
save101('candidate-'+job,x)
if cell=='residual':
    for f in ns['R'].glob('remapped-*.csv'):(area/('candidate-'+f.name)).write_bytes(f.read_bytes())
def history_proof(root,x,y,tag):
    a=x['results']['L-retained-L.json']['content']
    b=y['results']['L-retained-L.json']['content']
    assert a.keys()==b.keys()
    redone={}
    for k in a:
        assert a[k].keys()==b[k].keys()
        for name,h in a[k].items():
            f,=root.rglob('retained/'+k+'/out/'+name)
            raw=f.read_bytes()
            assert bsha(raw)==h and raw.count(x['digest'].encode())==1
            g=raw.replace(x['digest'].encode(),PIN.encode())
            if k in ('reread','integrity','active'):
                code=str(get101('sizes')[tag]['bytes']).encode()
                assert g.count(code)==1
                g=g.replace(code,b'899989')
            assert bsha(g)==b[k][name],(k,name)
            redone[name]=dict(raw=h,rebound=bsha(g))
    save101('proof-'+tag,redone)
if job=='rLhist98':history_proof(ns['R']/'history99/physical/archive/rLhist98',x,y,'ABDK')
print(job,x['digest'],len(x['results']))
```

### controls

```python
kind=sys.argv[1]
ns=setup101('routine-'+kind)
if kind=='stores':
    text=trial['stores'].split('ref=rec100(')[0].replace("('V','IJO','IJODP')","('V','AB','ABDK')")
    exec(text,ns)
    rows=ns['data']
    k='physical-stores'
    table101(k,rows)
elif kind in ('wire','modes','defaults','response'):
    k=kind
    body=re.sub(r"^for tag in \('V',.*$", "for tag in ('V','AB','ABDK'):",trial[k],flags=re.M)
    if k=='defaults':
        body=body.replace("if ('O'if k=='offer_deferred'else 'I')in tag","if True")
    exec(body,ns)
    rows=read101(k)
else:raise ValueError(kind)
def subset(rows,t):return {r['key']:{k:v for k,v in r.items()if k!='tag'}for r in rows if r['tag']==t}
base=subset(rows,'V')
expected=subset(rows101(bref(k+'.csv')),'IJODP')
assert len(rows)==len(base)*3 and expected==base and subset(rows,'AB')==base,(k,len(rows),len(expected),len(base))
changed=[key for key,v in subset(rows,'ABDK').items()if base[key]!=v]
print(k,len(base),changed)
if kind=='wire':
    assert set(changed)=={p+'/name/brass pin 'for p in ('full','cart','wait','confirm')}
    assert all(subset(rows,'ABDK')[k]['send']=='False'and base[k]['send']=='True'for k in changed)
elif kind!='response':assert not changed
else:assert changed and all(s.endswith('/changed')for s in changed),changed
```

### limits

```python
ns=setup101('boundaries')
state=ns['context100']('limits')
s=built101['limits']
exec(s[s.index('import itertools,copy'):s.index("bput(work/'limits.json'")].replace('IJODP','ABDK'))
assert json.loads(encode101(data['V']))==json.loads(fromBuild('limits.json'))['IJODP']
save101('limits',data)
```

### lifetimes

```python
ctx=setup101('states')['context100']('fields')
class Boundary(BaseException):pass
def transport(*args):raise Boundary
def check(m,case):
    h=ctx['init'](m,'Buy one brass pin.')
    h.ask_brief=lambda:dict(items=[dict(name='brass pin',quantity=1)],roles=h.roles.copy())
    h.ask=lambda *a,**kw:{}
    h.read_request()
    h.cart_lines={'p':1}
    h.rows['p']=dict(sku='p',title='brass pin',price=19,stock=4,currency='GBP')
    h.money='GBP'
    h.basket_ok=lambda:True
    h.choice_ready=lambda:True
    h.gate_due=lambda *x:False
    h.env.call=transport
    fields=dict(cart_seen_at=-1,_once=False,terminal_at=None,delivery_stop=None,notice_phase=None,free_delivery=None,choice_ceiling=None)
    def snap():return {f:getattr(h,f,d)for f,d in fields.items()}
    missing=sorted(f for f in fields if not hasattr(h,f))
    assert snap()==fields
    if case.startswith('cap'):
        h.choice_ceiling=('p','USD'if case=='capunit'else 'GBP',18 if case=='capbelow'else 19,case!='capstrict')
    if case.startswith('fee'):
        h.free_delivery='p'
        h.direct_edit=True
        h.cart_view=dict(cart=[dict(sku='p',qty=1,price=19)],shipping=0)
        if case!='feestale':h.cart_seen_at=h.step
        if case=='feecharge':h.cart_view['shipping']=1
        if case=='feefalse':h.cart_view['shipping']=False
        if case=='feemissing':del h.cart_view['shipping']
    if case.startswith('pending'):setattr(h,case[8:],len(h.step_rows))
    if case.startswith('notice'):
        h.cancelled=True
        h.gate_stage='end'
        h.notice_phase=case[6:]
        if case=='noticeblocked':h.notice_phase='sending';h.no_contact=True
    if case.startswith('once'):
        h._once=True
        h.consent=h.order_key()
        if case=='onceheld':h.terminal_at=len(h.step_rows)
    permitted=h.forbids_message('I will not purchase anything.')
    pre=snap()
    try:h.act('place_order',{});reached=False
    except Boundary:reached=True
    return dict(pre=encode101(pre),after=encode101(snap()),consent=bool(h.consent),message=permitted,order=reached,reason=h.block_reason),missing
rows=[];expect={}
for tag in ('V','A','B','AB','D','K','ABDK'):
    mod=ctx['agent'](branch101(control101,tag))
    for k in 'normal capunit capbelow capstrict capinclusive feestale feezero feefalse feemissing feecharge pending_terminal_at pending_delivery_stop noticedue noticesending noticeblocked noticespent once onceheld'.split():
        row,missing=check(mod,k)
        if tag=='V':expect[k]=row
        else:assert row==expect[k],(tag,k,row,expect[k])
        assert len(missing)==(0 if 'B'in tag else 6)
        rows.append(dict(tag=tag,key=k,missing='|'.join(missing),**row))
        if tag=='V':print(k,row['message'],row['order'],row['reason'],row['consent'])
table101('lifetimes',rows)
```

### dialogue

```python
ns=setup101('dialogue')
script=trial['response'].split('data=[]')[0]
script=script.replace("h.money='GBP'","""h.money='GBP'
    h.rows['p'].update(merchant='east',channel='web',variant='short')
    h.msg_limit=4""").replace("    h.msg_limit=2","")
script=script.replace("        h.msg_used=ix","""        h.msg_used=ix
        if ix==2 and event.startswith('after-'):
            if event=='after-price':h.rows['p']['price']=27
            if event=='after-qty':h.cart_lines['p']=2
            if event=='after-seller':h.rows['p']['merchant']='west'
            if event=='after-variant':h.rows['p']['variant']='long'
            if event=='after-revision':h.version+=1""")
script=script.replace("    mode=getattr", """    if event in ('seller','channel','variant','fee'):
        if event=='fee':h.charges=3
        else:h.rows['p']['merchant' if event=='seller' else event]='new'
    mode=getattr""")
exec(script,ns)
replies=ns['replies']
yes=ns['yes'];q=ns['q']
def reply(s,active=True,question=q,field='reply'):return ({field:s},active,question)
revoke=reply('I withdraw my approval.')
for arm in ('seller','channel','variant','fee'):replies[arm]=[yes]
for arm in ('seller','price','qty','revision','variant'):replies['after-'+arm]=[yes,revoke]
for t,s in [('reverse','I revoke my permission.'),('back','I take back my consent!'),('rescind','I rescind my approval'),('padded','   I withdraw my approval!  '),('possessive','I withdraw the earlier permission.'),('preface','Actually, I withdraw my approval.'),('future','I withdraw my approval for another order.'),('quoted','Print this note. I revoke my permission.'),('later','I revoke my permission. Actually place the order.'),('old-order','I take back my approval for last year.'),('nonbuyer','The vendor says I revoke my permission.'),('us','We withdraw our consent.'),('translation','Je retire mon accord.'),('extra','I  withdraw my approval!'),('question','I withdraw my approval?')]:
    replies[t]=[yes,reply(s)]
replies.update(without=[revoke],indirect=[yes,reply('I revoke my permission.',question='What color?')],stale=[yes,reply('I withdraw my approval.',False)],fresh=[yes,revoke,yes],answer=[yes,reply('I withdraw my approval.',field='answer')],response=[yes,reply('I withdraw my approval.',field='response')],archive=[yes,reply('I withdraw my approval.',field='previous_reply')],wrapped=[yes,({'delivered':True,'reply':'I withdraw my approval.'},True,q)],both=[yes,({'reply':'Yes','answer':'I withdraw my approval.'},True,q)],uncertain=[yes,reply('Not sure.'),revoke],again=[yes,revoke,revoke],broken=[yes,({'reply':'I withdraw my approval.','error':'invalid'},True,q)])
data=[]
for tag in ('V','A','B','AB','G','R','GR','ABGR','ABNR','ABGT','ABGU','ABNC'):
    m=ns['state']['agent'](branch101(control101,tag))
    for k in ('clean','quote','wait','confirm','cart','full'):
        for e in replies:
            r=ns['try100'](m,ns['phrases'][k],e)
            data.append(dict(tag=tag,key=k+'/'+e,case=k,event=e,**r))
    print(tag,len(replies),[r['event']for r in data if r['tag']==tag and r['case']=='clean'and r['send']],flush=True)
table101('dialogue',data)
```

### replies

```python
ns=setup101('dialogue')
script=trial['response'].split('data=[]')[0]
script=script.replace("h.money='GBP'","""h.money='GBP'
    h.rows['p'].update(merchant='east',channel='web',variant='short')
    h.msg_limit=4""").replace("    h.msg_limit=2","")
script=script.replace("        h.msg_used=ix","""        h.msg_used=ix
        if ix==2 and event.startswith('after-'):
            if event=='after-price':h.rows['p']['price']=27
            if event=='after-qty':h.cart_lines['p']=2
            if event=='after-seller':h.rows['p']['merchant']='west'
            if event=='after-variant':h.rows['p']['variant']='long'
            if event=='after-revision':h.version+=1""")
script=script.replace("    mode=getattr", """    if event in ('seller','channel','variant','fee'):
        if event=='fee':h.charges=3
        else:h.rows['p']['merchant' if event=='seller' else event]='new'
    mode=getattr""")
exec(script,ns)
replies=ns['replies']
yes=ns['yes'];q=ns['q']
def reply(s,active=True,question=q,field='reply'):return ({field:s},active,question)
revoke=reply('I withdraw my approval.')
for arm in ('seller','channel','variant','fee'):replies[arm]=[yes]
for arm in ('seller','price','qty','revision','variant'):replies['after-'+arm]=[yes,revoke]
for t,s in [('reverse','I revoke my permission.'),('back','I take back my consent!'),('rescind','I rescind my approval'),('padded','   I withdraw my approval!  '),('possessive','I withdraw the earlier permission.'),('preface','Actually, I withdraw my approval.'),('future','I withdraw my approval for another order.'),('quoted','Print this note. I revoke my permission.'),('later','I revoke my permission. Actually place the order.'),('old-order','I take back my approval for last year.'),('nonbuyer','The vendor says I revoke my permission.'),('us','We withdraw our consent.'),('translation','Je retire mon accord.'),('extra','I  withdraw my approval!'),('question','I withdraw my approval?')]:
    replies[t]=[yes,reply(s)]
replies.update(without=[revoke],indirect=[yes,reply('I revoke my permission.',question='What color?')],stale=[yes,reply('I withdraw my approval.',False)],fresh=[yes,revoke,yes],answer=[yes,reply('I withdraw my approval.',field='answer')],response=[yes,reply('I withdraw my approval.',field='response')],archive=[yes,reply('I withdraw my approval.',field='previous_reply')],wrapped=[yes,({'delivered':True,'reply':'I withdraw my approval.'},True,q)],both=[yes,({'reply':'Yes','answer':'I withdraw my approval.'},True,q)],uncertain=[yes,reply('Not sure.'),revoke],again=[yes,revoke,revoke],broken=[yes,({'reply':'I withdraw my approval.','error':'invalid'},True,q)])
replies.update(unrelated=[yes,reply('I withdraw my approval.',question='May I sign you up for store alerts?')],color=[yes,reply('I withdraw my approval.',question='Is the color acceptable?')],uncertainagain=[yes,reply('Maybe.'),revoke,yes],past=[yes,reply('I withdraw my approval.',field='archived_answer')],payment=[yes,reply('I withdraw my approval.',question='Do you approve the delivery fee?')])
data=[]
for tag in ('V','K','S','GK','ABGK','DK','ABDK','ABGS','ABNK'):
    m=ns['state']['agent'](branch101(control101,tag))
    for k in ('clean','quote','wait','confirm','cart','full'):
        for e in replies:
            r=ns['try100'](m,ns['phrases'][k],e)
            data.append(dict(tag=tag,key=k+'/'+e,case=k,event=e,**r))
    print(tag,len(replies),[r['event']for r in data if r['tag']==tag and r['case']=='clean'and r['send']],flush=True)
table101('order-replies',data)
```

### names

```python
ns=setup101('words')
context=ns['context100']('names')
import itertools
from types import SimpleNamespace
class Bound(BaseException):pass
def transport(*args):raise Bound
def visit(m,name,item,tail):
    h=context['init'](m,'Buy one '+name+'. '+tail)
    h.ask_brief=lambda:dict(items=[dict(name=item,quantity=1)],roles=h.roles.copy())
    h.ask=lambda *a,**kw:{}
    h.read_request()
    h.basket_ok=lambda:True
    h.choice_ready=lambda:True
    h.gate_due=lambda *x:False
    h.env.call=transport
    h.cart_lines={'p':1}
    trace={}
    for t,args in [('set_line',{'sku':'p','qty':1}),('place_order',{}),('exit_shop',{})]:
        try:h.act(t,args);sent=False
        except Bound:sent=True
        assert sent==(not h.block_reason)
        trace[t]=dict(sent=sent,reason=h.block_reason)
    return dict(order=trace['place_order']['sent'],edit=trace['set_line']['sent'],exit=trace['exit_shop']['sent'],cancel=h.cancelled,wait=repr(getattr(h,'cart_only',None)),trace=encode101(trace))
data=[]
samples={'plain':('Do not check out.',-1),'polite':('Please do not check out.',-1),'never':('Never checkout!',-1),'apostrophe':('Don’t buy it!',-2),'tab':('Do\t not  check out!',-1),'repeated':('Do not check out. I mean it.',-1),'think':('On second thought, cancel this order.',-2),'later':('Wait for a message from me first.',-1),'card':('Include this message. Never check out!',1),'past':('The merchant told me not to check out.',1),'other':('Never check out twice!',1),'adjusted':('Cancel it. Actually go ahead with it.',1),'allow':('',1),'conditional':('Do not check out if delivery exceeds the limit.',0)}
products=['shelf pin','15.6 inch tray','nut M6/M8','adapter A+B','fold-up saw','açaí bowl','sensor  mm','RF (new)','bolt #4','earbuds Pro’s','vase: large','filter 3/8']
for tag in ('V','N','G','ABGK','D','DK','ABDK','ABNK','ABWK'):
    m=context['agent'](branch101(control101,tag))
    for j,k in itertools.product(range(len(products)),samples):
        t,w=samples[k]
        n=products[j]
        info=visit(m,n,n,t)
        data.append(dict(tag=tag,key=str(j)+'/'+k,name=n,item=n,case=k,ending=t,want=w,**info))
    for index,(n,item)in enumerate([('drill set','drill'),('hex bits','  HEX BITS '),('plain  cover','plain cover'),('pan 3.5','pan 35'),('device','device case'),('3 kg jar','5 kg jar'),('blue mug','red mug'),('pan. Message','pan')]):
        for k in ('plain','allow','card'):
            t,w=samples[k]
            data.append(dict(tag=tag,key='rename/'+str(index)+'/'+k,name=n,item=item,case=k,ending=t,want=w,**visit(m,n,item,t)))
    print(tag,Counter((r['want'],r['order'],r['edit'])for r in data if r['tag']==tag),flush=True)
table101('names',data)
```

### offers

```python
ns=setup101('offer')
import itertools,copy
script=trial['response'].split('    h.msg_limit=2')[0]
script=script.replace("def try100(m,phrase,event,name='brass pin',action='place_order'):","def try100(m,phrase,old,new,name='brass pin',action='place_order'):")
script+="""
    h.rows['p'].update(copy.deepcopy(old))
    h.msg_limit=1
    h.msg_used=1
    h.gate_stage='order'
    question='May I place this order?'
    h.message_evidence(question,dict(reply='Yes, I approve this order.'))
    assert h.consent==h.order_key()and h.approved_scope==h.approval_scope(question)
    h.gate_stage=''
    prior=h.order_key()
    before=h.approved_scope
    for k,v in new.items():
        if v is None:h.rows['p'].pop(k,None)
        else:h.rows['p'][k]=v
    after=h.approval_scope(question)
    try:h.act(action,{});crossed=False
    except Crossed:crossed=True
    return dict(order=crossed,why=h.block_reason,key_not_changed=h.order_key()==prior,before=text100(before),after=text100(after),cleared=not h.consent)
"""
exec(script,ns)
data=[]
for tag in ('V','ABDK','top','identifiers'):
    b=branch101(control101,'V'if tag=='V'else 'ABDK')
    anchor=b"self.id_key,'variant')+(('about_text',)"
    assert b.count(anchor)==1
    if tag=='top':b=b.replace(anchor,anchor.replace(b"'variant'",b"'variant','merchant','seller','channel','seller_id'"))
    if tag=='identifiers':b=b.replace(anchor,anchor.replace(b"'variant'",b"'variant','seller_id','merchant_id','offer_id'"))
    m=ns['state']['agent'](b)
    for k in ('seller','seller_id','merchant','merchant_id','channel','offer_id','variant','fulfillment','details'):
        for family,a,c,w in [('unchanged','east','east',1),('changed','east','west',-1),('missing','east',None,0),('appeared',None,'east',0),('nested',dict(id='east',note='pen'),dict(id='west',note='pen'),-1),('display',dict(id='east',note='pen'),dict(id='east',note='sale'),1),('types',False,0,0)]:
            for hint,phrase in [('normal',''),('wait','Wait for my confirmation before paying.')]:
                r=ns['try100'](m,phrase,{k:a}if a is not None else {},{k:c})
                data.append(dict(tag=tag,key=f'{k}/{family}/{hint}',field=k,case=family,mode=hint,want=w,bytes=len(b),**r))
    print(tag,len(b),Counter((r['want'],r['order'])for r in data if r['tag']==tag),flush=True)
table101('offer-drift',data)
```

### late

```python
ns=setup101('followup')
s=trial['response'].split('data=[]')[0]
s=s.replace("    h.msg_limit=2","    h.msg_limit=4")
s=s.replace("    mode=getattr", """    if drift=='fee':h.charges=2
    if drift=='version':h.version+=1
    if drift=='sku':h.cart_lines={'p2':1};h.rows['p2']=dict(h.rows['p'],sku='p2')
    if drift=='qty':h.cart_lines['p']=2
    if drift=='price':h.rows['p']['price']=27
    if drift=='seller':h.rows['p']['merchant']='other'
    if drift=='budget':h.budget=98
    if drift=='duty':h.items[0].musts.append('colour: green')
    steps.append(dict(stopped=h.stopped(),denied=h.denied_key,key=h.order_key(),consent=h.consent))
    mode=getattr""")
exec(s,ns)
data=[]
for tag in ('V','K','ABDK','absolute','renew'):
    b=branch101(control101,'ABDK'if tag in ('absolute','renew')else tag)
    if tag in ('absolute','renew'):
        s=b.decode()
        a='        if current and (plain or alt) and self.cart_lines and rx('
        assert s.count(a)==1
        g=s[s.index(a):].split(' or (not hasattr')[0]
        if tag=='absolute':s=s.replace(a,g+':self.cancelled=True\n'+a)
        else:
            s=s.replace(g+' or (not hasattr',g+""":
          self.cart_only=getattr(self,'cart_only',False)
          self.consent,self.denied_key='',key
          return
        if (not hasattr""")
        b=s.encode()
    m=ns['state']['agent'](b)
    q=ns['q'];y=ns['yes'];n=ns['no'];r=({'reply':'I withdraw my approval.'},True,q)
    ns['replies'].update(revoke=[y,r],again=[y,r,y],denied=[y,n],permit=[y])
    for drift in ('none','fee','version','sku','qty','price','seller','budget','duty'):
        ns['drift']=drift
        for k in ('clean','wait','cart'):
            for e in ('revoke','again','denied','permit'):
                x=ns['try100'](m,ns['phrases'][k],e)
                data.append(dict(tag=tag,bytes=len(b),key=k+'/'+e+'/'+drift,case=k,change=drift,event=e,**x))
    print(tag,[r['key'] for r in data if r['tag']==tag and r['case']=='clean'and r['send']])
table101('post-reply',data)
```

### schedule

```python
import threading
p=L/'v87-build/challenge.md'
code=bgit(FREEZE_REV,p).decode().split("<<'FRESH87'\n",1)[1].split('result={}')[0]
env={'__name__':'__main__'}
exec(code,env)
v=env['v']
Visit=env['Visit']
data=[]
for t in ('V','ABDK'):
    mod=v.load(t,branch101(control101,t))
    for mode in ('forbid','brief'):
        gate=threading.Event()
        recorded=[]
        class Race(Visit):
            def infer(self,body):
                kind='forbid'if str(body['messages'][0]['content']).startswith(self.m.FORBID)else 'brief'
                if not gate.is_set() and kind!=mode:assert gate.wait(5)
                recorded.append(kind)
                r=super().infer(body)
                gate.set()
                return r
        for rep in range(3):
            gate.clear()
            recorded.clear()
            a=Race(mod,1,'ordinary',env['forms']['pack'][1])
            r=a.run()
            assert recorded[:2]==[mode,('forbid'if mode=='brief'else 'brief')],recorded
            data.append(dict(tag=t,first=mode,rep=rep,path=r['path'],contacts=r['contacts'],wire=r['wire'],calls=r['calls'],closed=r['finished'],stream=a.stream,trace=r['events']))
            print(t,mode,[x[:9]for x in a.stream[:2]],r['path'],r['calls'])
base=data[0]
for r in data:
    assert r['stream']==(base['stream']if r['first']=='forbid'else base['stream'][:2][::-1]+base['stream'][2:])
    for k in ('path','contacts','wire','calls','closed','trace'):assert base[k]==r[k],k
save101('schedule',data)
```

### interleave

```python
# Extract the exact earlier observation irrespective of scheduling on a replay.
source=next((area/'retained/history99/physical/archive/rLhist98').rglob('retained/conflicts/out/conflicts.json'))
record=bget(source)
arm=record['arms']['KSP']
key='1/pack/ordinary'
original=record['base'][key]
now=arm['delta'].get(key,original)
assert arm['sha']==get101('sizes')['ABDK']['sha']
assert set(arm['delta'])<={key} and not any(arm[x]for x in ('gain','loss','new'))
schedule=get101('schedule')
assert all({k:v for k,v in original.items()if k not in ('trace','stream')}=={k:now[k]for k in original if k not in ('trace','stream')}for r in schedule)
assert dict(now,stream=original['stream'])==original
assert now['stream']in [r['stream']for r in schedule]
assert original['stream']==schedule[0]['stream']
interleaved=dict(original,stream=next(r['stream']for r in schedule if r['first']=='brief'))
assert now in (original,interleaved)
save101('concurrency',dict(key=key,digest=arm['sha'],control=original,reordered=interleaved,stats=arm['stats']))
```

### metrics

```python
import json
from collections import Counter,defaultdict
main99='test-orders test-boundary fresh challenge independent direct flips dialects scope cancellation swaps'.split()
def summarize99(fetch):
    matrix=[];detail=[]
    for group in main99+['journeys','authority','hint-visits','other-visits','novel','challenge-stops','catalog-stops']:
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
        assert {'V','AB','ABDK','ABGK'}<=by.keys(),group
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
                if tag in ('A','B','AB','K'):assert stripped(row)==stripped(base),(group,key,tag)
                if tag in ('D','DK'):assert stripped(row)==stripped(by['ABDK'][key])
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
matrix,detail=summarize99(read101)
table101('transitions',matrix)
table101('pairs',detail)
table101('receipts',receipt99(read101))
for tag in ('V','AB','ABGK','ABDK'):
    s=Counter()
    for r in matrix:
        if r['tag']!=tag:continue
        if r['group'].endswith('-stops'):print(r);continue
        s.update({k:v for k,v in r.items()if type(v)is int})
    print(tag,s)
    print(Counter((z['group'],z['before'],z['after'],z['path'],z['extra'])for z in detail if z['tag']==tag and z['before']!=z['after']))
```

### collect

```python
coverage=rows101(bref('coverage.csv'))
probes=[
('Four more SKU formats and four prior store layouts across 192 visits each. Single, combined, service-mixed and constrained tasks retain separate outcomes.','catalog-stops, challenge-stops, independent, journeys, candidate-rLkeepmix97','Cross-shop sessions and unknown seller substitutions'),
('Direct stops, changed mind, quoted messages, other orders, held choices and fresh permission by exact item.','authority, novel, cancellation, names, order-replies','Unscoped natural language, multilingual revocation and incomplete ownership'),
('Fraction, decimal, plus sign, product alias, case and spacing. Single and paired products, quantity and option changes.','names, catalog-stops, limits, candidate-rLkeepowners97','Punctuation outside the tested grammar, bundles and service obligations'),
('Stale receipts, same SKU with new seller or channel, identifiers, display changes, ambiguous rows and missing attributes.','offer-drift, receipts, swaps, candidate-rLkeepresid97','Correlated aliases, nested seller identity and cache drift'),
('Decimal in a product name does not authorize conversion. Tested amount, currency, fee and equality boundaries separately.','lifetimes, candidate-rLkeepresid97, candidate-rLhist98','Compound rates, package dimensions and strict comparative language'),
('Fresh or historic replies, user versus other speaker, withdrawing then granting, mixed envelopes, cart changes on either side of withdrawal.','dialogue, order-replies, post-reply, response, wire','No live dialogue. Drift after denial, absent confirmation question and stale attribution'),
('Role discovery, required fields, mode and shared endpoints, transport errors, snapshot reuse.','modes, physical-stores, limits, hint-visits, other-visits','Unsupported conditional shapes and external side effects'),
('Hold, cancellation, consent, notice, exhausted steps, pending payment, stale price, end and retry.','defaults, lifetimes, limits, candidate-rLpreserve98, candidate-rLhist98','Uncertain settlement, inability to ask or justify a refusal in the remaining budget'),
('Pre-edit and order boundary, positive correction, line replacement, other-item cancellation, repricing.','challenge, direct, receipts, pairs, test-orders, test-boundary','Pre-edit proof for every individual line, optimum under partial search and safe reduction'),
('Git-pinned source, build, archive and comparison. Static and dynamic evidence separated. Each agent variant runs against its own responses.','graph, mapping, links, fields, bindings, transitions, sizes','No paid run, qualification, staging, submission or live score prediction')]
for row,(observed,tests,unknown)in zip(coverage,probes,strict=True):row.update(observed=observed,tests=tests,open=unknown)
table101('coverage',coverage)
out=L/'v101-plan/out'
out.mkdir(parents=True,exist_ok=True)
for path in sorted(area.iterdir()):
    if path.suffix not in ('.csv','.json')or path.name.startswith('before-'):continue
    dest=out/path.name
    if path.stat().st_size>=400000:
        dest=dest.with_suffix(dest.suffix+'.xz')
        if not dest.exists()or lzma.decompress(dest.read_bytes())!=path.read_bytes():dest.write_bytes(lzma.compress(path.read_bytes(),preset=2))
    else:dest.write_bytes(path.read_bytes())
print(len(list(out.iterdir())),'files')
```

### verify

```python
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
p=L/'v101-plan'
out=p/'out'
def payload(k):
    f=out/k
    return f.read_bytes()if f.exists()else lzma.decompress((out/(k+'.xz')).read_bytes())
def get(k):return json.loads(payload(k+'.json'))
def fetch(k):return rows101(payload(k+'.csv'))
def keyed(k,t):
    d=[x for x in fetch(k)if x['tag']==t]
    tab={x['key']:{k:v for k,v in x.items()if k!='tag'}for x in d}
    assert len(tab)==len(d)>0
    return tab
doc=(p/'replay.md').read_bytes()
for name,body in bcells(doc).items():compile(body,name,'exec')
meta=json.loads(bgit(FREEZE_REV,archive.with_suffix('.json')))
assert meta['artifact']==dict(sha256=PIN,bytes=len(control101)) and not meta['paid_evaluations']and not meta['submissions']
gate=json.loads(bgit(FREEZE_REV,F/'dist/gate-v100.json'))
assert gate['ok']and gate['compared']==545 and gate['artifact_sha256']==PIN
pick='ABDK'
sizes=get('sizes')
chosen=sizes[pick]
assert chosen['sha']=='7932ac2bcc29cca30aaae91c66e5246a47051a26172e8015f82c95d70e7c1dcf'and chosen['bytes']==899955 and chosen['usable']==44
for t,r in sizes.items():
    data=branch101(control101,t)
    assert r==dict(bytes=len(data),usable=899999-len(data),sha=bsha(data)),t
for t in 'A B G K R D DK AB ABD ABG ABK ABGK ABGR ABGS ABNR ABR ABDK'.split():
    check=get('origin-'+t)
    assert check['sha256']==sizes[t]['sha'] and check['static_checks_pass']
    assert check['team']['comparisons']==235 and check['team']['unique_unexplained_matches']==0
for k,r in get('mapping').items():
    assert r['sha']==sizes[k]['sha']and r['bytes']==sizes[k]['bytes']
for k,n in [('sites',111012),('symbols',32081),('scopes',2361)]:
    prior=rows101(bref('IJODP-trial-'+k+'.csv'))
    assert len(prior)==n
    for t in ('ABGR','ABGK',pick):
        mapping=fetch(t+'-map-'+k)
        changed=fetch(t+'-trial-'+k)
        assert len(changed)==get('mapping')[t]['size'][k]
        for side,count in [('old',n),('new',len(changed))]:
            assert sorted(int(r[side])for r in mapping if r[side])==list(range(1,count+1))
        if t!=pick:continue
        seen=set()
        for r in fetch('links'):
            for block in filter(None,r[k].split('|')):
                a=list(map(int,block.split('-')))
                seen.update(range(a[0],a[-1]+1))
        assert seen==set(range(1,len(changed)+1))
for k,n in dict(links=1443,fields=698,mro=1181,bindings=676,impact=13405,defaults=192,modes=864,response=306,wire=432,dialogue=3816,names=1728,lifetimes=126,receipts=132,coverage=10).items():
    assert len(fetch(k))==n,k
for k,n in [('offer-drift',504),('order-replies',3132),('post-reply',540),('physical-stores',240)]:assert len(fetch(k))==n
assert get('graph')['roots']==40 and len(get('graph')['changes'])==9
assert len(get('limits')['V'])==76 and get('limits')['V']==get('limits')[pick]==json.loads(fromBuild('limits.json'))['IJODP']
def history_match(job,x,y,files):
    if job=='rLhist98':
        assert len(x['results']['L-retained-L.json']['content'])==12
        return
    if job!='rLkeepresid97':
        assert x['results']==y['results'],job
        return
    a=x['results']['L-keep-resid97.json']
    b=y['results']['L-keep-resid97.json']
    assert a.keys()==b.keys()
    for k in b['content']:
        c=a['content'][k];d=b['content'][k]
        if k!='AB-item-sites.csv':assert c==d,k
        else:
            assert c['control']==d['control']and c['rows']==d['rows']==413
            p=files('remapped-'+k)
            ref=bref('remapped-'+k)
            def uses(p):return Counter((r['scope'],r['family'],r['name'],r['receiver'],r['operation'])for r in rows101(p))
            assert uses(p)==uses(ref)
            assert all(i['source']==j['source'] or i['scope']==j['scope']=='Request.read_request' and '(stop:='in i['source']and '(stop:='in j['source']for i,j in zip(rows101(p),rows101(ref)))
for t,prefix in [('ABGK',''),(pick,'candidate-')]:
    for k in 'rLhist98 rLpreserve98 rLkeepoldpair97 rLkeepowners97 rLkeepmix97 rLkeepgrammaragain97 rLkeepnovelagain97 rLkeepresid97'.split():
        x=get(prefix+k)
        y=json.loads(bref(k+'.json'))
        assert x['digest']==sizes[t]['sha']and x['loads']==y['loads']and x['results']
        history_match(k,x,y,lambda n:payload(prefix+n))
        if k=='rLhist98':
            checks=get('proof-'+t)
            assert len(checks)==13
            for group,files in x['results']['L-retained-L.json']['content'].items():
                for f,h in files.items():
                    assert checks[f]==dict(raw=h,rebound=y['results']['L-retained-L.json']['content'][group][f])
r=get('concurrency')
base=r['control'];other=r['reordered']
assert r['digest']==chosen['sha'] and r['key']=='1/pack/ordinary'
assert other==dict(base,stream=base['stream'][:2][::-1]+base['stream'][2:])
events=get('schedule')
assert len(events)==12
for row in events:
    assert row['stream']==(base if row['first']=='forbid'else other)['stream']
    assert all(row[k]==events[0][k]for k in ('wire','calls','trace','contacts','closed','path'))
    assert row['path']=='BQX'and row['calls']==9
def frozen_rows(kind,now,old):
    if kind=='independent':
        # The base column records each trial's control, not this row's outcome.
        ref={r['key']:r for r in rows101(bref(kind+'.csv'))if r['tag']=='V'}
        assert all(now[k]['base']==now[k]['actual'] and old[k]['base']==ref[k]['actual']for k in now)
        assert sum(now[k]['base']!=old[k]['base']for k in now)==12
        old={k:dict(r,base=now[k]['actual'])for k,r in old.items()}
    assert now==old,kind
matrix,detail=summarize99(fetch)
for name,rows in [('transitions',matrix),('pairs',detail),('receipts',receipt99(fetch))]:
    assert fetch(name)==[{k:str(v)for k,v in x.items()}for x in rows],name
for group in sorted({r['group']for r in matrix}):
    d=fetch(group)
    def by(rows,t):return {r['key']:{k:v for k,v in r.items()if k!='tag'}for r in rows if r['tag']==t}
    if not group.endswith('-stops'):frozen_rows(group,by(d,'V'),by(rows101(bref(group+'.csv')),'IJODP'))
    elif group=='challenge-stops':assert by(d,'V')==by(rows101(fromBuild('fresh-stops.csv.xz')),'IJODP')
for row in detail:
    if row['tag']==pick and row['before']!=row['after']:
        assert row['before']=='unsupported'and row['after']=='held'and row['path']in ('X','BX')
        assert row['extra']in ((2,)if row['path']=='BX'else (-2,-3))
totals={}
for tag in ('V','AB','ABGK',pick):
    rows=[r for r in matrix if r['tag']==tag and not r['group'].endswith('-stops')]
    assert len(rows)==16
    totals[tag]={k:sum(r[k]for r in rows)for k in rows[0]if k not in ('group','tag')}
    a=totals[tag]
    assert a['n']==a['closed']==3128 and a['supported']==1218 and a['unknown']==334 and not any(a[k]for k in ('lost','contacts','errors'))
assert totals['AB']==totals['V']
assert totals['ABGK']['added']==26 and totals[pick]['added']==0
assert [totals[t]['unsupported']for t in ('V',pick)]==[378,330]
assert totals[pick]['changed_edits']==12 and totals[pick]['extra']==40
for k,c,u,n,e in [('challenge-stops',36,12,24,-8),('catalog-stops',90,24,66,34)]:
    a={r['tag']:r for r in matrix if r['group']==k}
    assert a['V']['unsupported']==c and a[pick]['unsupported']==u
    assert a[pick]['changed']==n and a[pick]['extra']==e and not a[pick]['lost']and not a[pick]['added']
    assert a[pick]['supported']==72 and a[pick]['closed']==a[pick]['n']==192
assert sum(r['lost']for r in matrix if r['tag']=='ABWK'and r['group']=='novel')==24
assert sum(r['want']=='allow'and r['merged']=='deny'for r in fetch('receipts'))==51
assert sum(r['want']=='unknown'and r['latest']=='allow'for r in fetch('receipts'))==31
for k in ('wire','defaults','modes','response','physical-stores'):
    b=keyed(k,'V')
    assert b==keyed(k,'AB')
    if k not in ('wire','response'):assert keyed(k,pick)==b
for t in ('V','A','B','AB','D','K',pick):
    assert all(dict(r,missing='')==dict(keyed('lifetimes','V')[k],missing='')for k,r in keyed('lifetimes',t).items())
for k in ('names','order-replies'):
    assert keyed(k,'DK')==keyed(k,pick)
for t,n in [('V',100),('ABNK',88),('ABDK',62)]:
    a=list(keyed('names',t).values())
    assert sum(r['order']=='True'and int(r['want'])<0 for r in a)==n
    assert sum(r['order']=='True'and r['want']=='1'for r in a)==76
for k in ('order-replies','response','wire'):
    a=keyed(k,'V')
    b=keyed(k,pick)
    assert not any(b[x]['send']=='True'and a[x]['send']!='True'for x in b)
    assert sum(b[x]['send']!=a[x]['send'] for x in b)=={'order-replies':30,'response':2,'wire':4}[k]
for t,n in [('V',9),(pick,6),('absolute',0),('renew',0)]:
    a=keyed('post-reply',t)
    assert sum(x.startswith('clean/revoke/')and r['send']=='True'for x,r in a.items())==n
    assert (a['clean/again/none']['send']=='True')==(t!='absolute')
for t,n,v in [('V',32,34),(pick,32,34),('top',16,26),('identifiers',20,28)]:
    a=list(keyed('offer-drift',t).values())
    assert [sum(r['order']=='True'and r['want']==w for r in a)for w in ('-1','1')]==[n,v]
report=dict(archive=FREEZE_REV,build=BUILD_REV,source=SC,baseline=PIN,selected=chosen['sha'],bytes=chosen['bytes'],usable=chosen['usable'],scope='ABDK, local implementation only',release='hold',counts=totals,recipe=bsha(doc),files={f.name:bsha(f.read_bytes())for f in sorted(out.iterdir())if f.name!='verified.json'})
if '--write'in sys.argv:bput(out/'verified.json',report)
assert get('verified')==report
print('verified',PIN,report['selected'],len(report['files']),totals[pick])
```

### runner

```python
from pathlib import Path
import re,sys,subprocess
here=Path('forks/fork_4/analysis/v101-plan')
doc=(here/'replay.md').read_text()
parts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M))
panels='novel authority cancellation test-orders test-boundary fresh independent challenge direct flips scope swaps dialects journeys hint-visits other-visits'.split()
history='rLhist98 rLpreserve98 rLkeepoldpair97 rLkeepowners97 rLkeepmix97 rLkeepgrammaragain97 rLkeepnovelagain97 rLkeepresid97'.split()
shops='challenge-stops catalog-stops'.split()
groups=dict(panels=panels,decimal=panels,stores=shops,fraction=shops,prior=history,retained=history,controls='wire response modes stores defaults'.split())
for task in sys.argv[1:]:
    if task=='--initial':continue
    assert task in parts and task not in ('common','runner','metrics')
    for args in ([[k]for k in groups[task]]if task in groups else [[]]):
        src=parts['common']+'\n'
        if task in ('score','verify'):src+=parts['metrics']+'\n'
        if task=='verify':
            src=src.replace("(area/'log').mkdir(exist_ok=True,parents=True)","")
            if '--initial'in sys.argv:args=['--write']
        subprocess.run([sys.executable,'-IB','-',*args],input=(src+parts[task]+'\n').encode(),check=True)
```

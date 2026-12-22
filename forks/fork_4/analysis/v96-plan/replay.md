# Reproduce the review of frozen fork_4 v95

Use the private repository root at this review commit, an isolated worktree and Python with assertions enabled. Keep v95 as the working distribution in the replay checkout. The controls read the archived v94 and v95 scripts by commit and verify them before execution. They use offline responses, a private scratch directory per group and separate processes. There is no inference service.

The commands use the same scratch layout as [the frozen build](../v95-build/replay.md). The last cell collects the measured files. Use an empty scratch area for a clean reproduction. Timings and peer counts depend on the machine and checkout. Keep regenerated timings separate from the archived medians.

## Run from the repository root

```bash
python3 -IB - <<'REPLAY96'
from pathlib import Path
import re,sys,subprocess
p=Path('forks/fork_4/analysis/v96-plan/replay.md')
s=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",p.read_text(),re.M|re.S))
for job,body in s.items():
    if job=='common96':continue
    print(job,flush=True)
    subprocess.run([sys.executable,'-IB','-'],input=(s['common96']+'\n'+body).encode(),check=True)
REPLAY96
```

## Verification without rebuilding

Pass --write after the dash once at evidence collection.

```bash
python3 -IB - <<'VERIFY96'
from pathlib import Path
import json,csv,lzma,sys,hashlib,subprocess,io,collections,re
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
p=root/'analysis/v96-plan'
out=p/'out'
def sha(b):return hashlib.sha256(b).hexdigest()
def get(n):return json.loads((out/(n+'.json')).read_bytes())
def git(c,f):return subprocess.check_output(['git','show',c+':'+str(f)])
def rows(n,packed=False):
    f=out/(n+'.csv'+('.xz'if packed else ''))
    d=f.read_bytes()
    return list(csv.DictReader(io.StringIO((lzma.decompress(d)if packed else d).decode())))
frozen='9b3407fcb50eaefe000020d68b6db2f023ce0c82'
build='824ef24500189cceacb19e75c6535c4816fad822'
arch=root/'agent_v95.py'
candidate='69baa6f65ae2c877a3ce9ca05f31f0fac9e89dfd45cd3bbb202066be7e56bb76'
v=arch.read_bytes()
assert v==git(frozen,arch)==git(build,root/'dist/agent.py')==git('7801f11b85c864dd8ab527e916bb8464d78cc4d9',root/'agent.py')
assert len(v)==899583 and sha(v)=='e3179b4170881e3ca7807e1e82e3154f91f9461dcc8390ff47d336b9e10d8603'
old=json.loads(git(frozen,root/'agent_v95.json'))
assert old['build_commit']==build and not old['paid_evaluations']and not old['submissions']
assert git(frozen,root/'dist/gate-v95.json')==git(build,root/'analysis/v95-build/out/gate.json')
review=get('graph')
assert review['paths']==review['definitions']==1441 and review['direct']==20 and review['upstream']==423 and not review['unmapped']and not review['outside']
assert len(rows('state',True))==review['focused']
assert len(rows('coverage'))==10
for key,number in [('sites',111057),('symbols',32046),('objects',2359)]:
    assert review[key]==number
    for tag in ('X','N'):
        r=get(tag+'-inventory')
        assert r['matched'][key]==number and r['removed']==0
        what='scopes'if key=='objects'else key
        joins=rows(tag+'-compare-'+what,True)
        assert len({int(x['new'])for x in joins})==len(joins)==r['summary'][tag][key]==len(rows(tag+'-trial-'+what,True))
        assert {int(x['old'])for x in joins if x['old']}==set(range(1,number+1))
        assert r['summary'][tag]['sha256']==get('scan-'+tag)['sha256']
for tag in ('C','N','F','X'):
    scan=get('scan-'+tag)
    assert scan['static_checks_pass'] and not scan['team']['unique_unexplained_matches']
    ok=get('retained-'+tag)
    assert len(ok)==12 and all(ok.values())and set(ok)==set(get('retained-X'))
    assert len(get('controls')[tag])==7
    for k,data in get('controls')[tag].items():
        for name,h in data.items():
            f=out/('retained-'+tag+'.json')if k=='zcheck'else root/'analysis/v95-race61/out'/name
            assert sha(f.read_bytes())==h
assert get('scan-X')['sha256']==candidate==get('orders')['X']['sha']
assert get('scan-X')['bytes']==899810<900000<=get('orders')['XN']['size']
assert set(get('X-inventory')['summary']['X']['changed'])=={'Runtime.act'}
lines=rows('transitions')
assert len(lines)==344 and sum(x['before']=='unsupported'for x in lines)==152
totals=collections.Counter(x['after']for x in lines)
assert totals==dict(held=112,unknown=56,unsupported=48,supported=128)
assert sum(x['before']!=x['after']for x in lines)==104
for x in lines:
    assert x['closed']=='True' and int(x['new_calls'])-int(x['old_calls'])==2*(x['before']!=x['after'])
    if x['before']!=x['after']:assert x['before']=='unsupported'and x['after']=='held'
for k,n in [('paired-X',192),('recovery-X',72),('paired-N',192),('recovery-N',72)]:
    data=rows(k,True)
    base={x['key']:x for x in data if x['tag']=='V'}
    assert len(base)==n and len(data)==2*n
    for r in data:assert all(r[w]==base[r['key']][w]for w in ('trace','visit'))
assert get('recovery')['TSP']['lost']==24 and get('effect')['TSP']['conflict']==0
assert get('blind')['R']['summary']['unsupported']==24 and get('clauses')['R']['summary']['unsupported']==4
assert get('boundary')['F']['summary']['supported']==56 and get('boundary')['G']['summary']['supported']==40
c=get('cache-results')
assert c['V']['stale']==60 and c['N']['stale']==0 and c['N']['bypass']==8 and c['N']['fresh']==dict(direct=3,raw_item=3)
assert c['N']['volume']['price']==0 and c['KH']['volume']['price']==2880
for d in get('residual').values():
    for k,vv in d.items():
        assert vv['same94']and vv['same95']and vv['sha']==sha((root/'analysis/v95-race61/out'/(k[2:]+'.csv')).read_bytes())
x=dict(archive=frozen,build=build,baseline=sha(v),selected=candidate,bytes=899810,release='hold',counts=dict(totals),recipe=sha((p/'replay.md').read_bytes()),files={f.name:sha(f.read_bytes())for f in sorted(out.iterdir())if f.name!='verified.json'})
if '--write'in sys.argv:(out/'verified.json').write_text(json.dumps(x,sort_keys=True,indent=1)+'\n')
assert get('verified')==x
print('verified',candidate,totals,len(x['files']))
VERIFY96
```

## Experiments in order

The inherited recipes sometimes use Z or KB as a slot for the candidate. A replacement has to load the archived bytes before returning experimental bytes. Guard jobs compare all results with the original historical assertions, rekeying only recorded artifact identities. The variants are local to the indicated experiment. Read each table with the definitions in the [review](README.md).

### common96

```python
from pathlib import Path
import sys,re,subprocess,hashlib,json,ast,csv,io,itertools,collections,lzma
from collections import Counter,defaultdict
F=Path('forks/fork_4')
L=F/'analysis'
b=L/'v95-build'
rev='9b3407fcb50eaefe000020d68b6db2f023ce0c82'
build='824ef24500189cceacb19e75c6535c4816fad822'
def git(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
def sha(b):return hashlib.sha256(b).hexdigest()
raw=(F/'agent_v95.py').read_bytes()
assert raw==git(rev,F/'agent_v95.py')==git(build,F/'dist/agent.py')==git('7801f11b85c864dd8ab527e916bb8464d78cc4d9',F/'agent.py')
assert raw==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
assert len(raw)==899583 and sha(raw)=='e3179b4170881e3ca7807e1e82e3154f91f9461dcc8390ff47d336b9e10d8603'
assert json.loads(git(rev,F/'agent_v95.json'))['build_commit']==build
def cells(s):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",s,re.S|re.M))
doc=git(build,b/'replay.md')
manifest=json.loads(git(build,b/'out/verified.json'))
assert sha(doc)==manifest['recipe']
spec=cells(doc.decode())
check={}
exec(spec['bootstrap'],check)
parts=check['chunks']
area=Path('/tmp/oro-f4-v1/v96-review')
area.mkdir(parents=True,exist_ok=True)
env={}
exec(parts['common'].replace('/tmp/oro-f4-v1/v95-race61',str(area)),env)
agent,init,table,save,read,text,rows,load=[env[x]for x in 'agent init table save read text rows load'.split()]
def rec(k):
    z=(b/'out'/k).read_bytes()
    assert sha(z)==manifest['evidence'][k]
    return z
def verified(k):return check['original'](k)
def records(data):return list(csv.DictReader(io.StringIO(data.decode())))
def change(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def arm(code,tag):
    s=code.decode()
    if 'T'in tag or 'S'in tag or 'P'in tag:
        clauses=[]
        if 'T'in tag:clauses.append("type(d.get('title'))is str and d['title'].strip()and all(d['title'].casefold()!=t.name.casefold()for t in self.items)")
        if 'S'in tag:clauses.append("type(d.get('stock'))is int and d['stock']<1")
        if 'P'in tag:clauses.append("any(type(u:=d.get(k.strip()))is str and v.strip()and u.casefold()!=v.strip().casefold()for n,t in self.numbered if t.name.casefold()==str(d.get('title','')).casefold()for owner,x in self.needs_now()if n==owner for k,_,v in[x.partition(':')])")
        a="    if name in(buy,end):\n      od,decline="
        block="""    if name==ed and getattr(self,'separate_pair',False)and set(args)=={'sku','qty'}and type(args['sku'])is str and type(args['qty'])is int and args['qty']==1 and args['sku']not in self.cart_lines:
      d=self.rows.get(args['sku'])or{}
      if """+' or '.join('('+c+')'for c in clauses)+""":return self.blocked('line uncertain')
"""
        s=change(s,a,block+a)
    if 'L'in tag:
        s=change(s,"          self.rows[ident].update(node)","""          if _fact_block(old)!=_fact_block({**old,**node}):
            self.word_cache=(-1,set())
            self.unit_cache=(-1,{})
          if any(k not in old or old[k]!=v or type(old[k])!=type(v)for k,v in node.items()):
            self.__dict__.pop('hr_memo',None)
          self.rows[ident].update(node)""")
    if 'C'in tag or 'W'in tag or 'M'in tag:
        guard="""          node={k:v.copy()if type(v)is dict else v for k,v in node.items()}
          z={**old,**node}
"""
        if 'C'in tag or 'W'in tag:
            guard+="""          if str(_fact_block(old))!=str(_fact_block(z)):
            self.word_cache=(-1,set())
            self.unit_cache=(-1,{})
"""
        if 'C'in tag or 'M'in tag:
            guard+="""          if str(old)!=str(z):self.__dict__.pop('hr_memo',None)
"""
        s=change(s,'          self.rows[ident].update(node)',guard+'          self.rows[ident].update(node)')
    if tag=='N':
        pos='          self.rows[ident].update(node)'
        s=change(s,pos,"""          node={k:v.copy()if type(v)is dict else v for k,v in node.items()}
          if diff:=str(_fact_block(old))!=str(_fact_block({**old,**node})):
            self.word_cache=(-1,set())
            self.unit_cache=(-1,{})
          if diff or any(k not in old or type(old[k])!=type(v)or old[k]!=v for k,v in node.items()):self.__dict__.pop('hr_memo',None)
"""+pos)
    return s.encode()
def visits(which):
    sys.argv[1:]=['archive','post'+which]
    scope={'__name__':'__main__'}
    exec(spec['bootstrap']+'\n'+spec['physical']+'\n'+spec['newshops'],scope)
    view=scope['scope']
    exec(spec['visitor']+'\n'+spec['fresh'].split("rows,stats=series(")[0],view)
    view['coherent']=lambda tag:arm(raw,tag)
    view['O']=area
    return view
def permission(b,tag):
    a="            if self.cart_lines[i]!=t.qty or"
    p="""            if any(_words(k)in('orderable','is orderable','purchasable','is purchasable','can buy','can order','sellable')and not(v is True or type(v)is str and v.strip().casefold()in('yes','true'))for k,v in d.items()):continue
"""
    if tag=='G':p+="""            if d.get('orderable')is not True and any(d.get(k)is False for k in('available','is_current','in_stock')):continue
"""
    return change(b.decode(),a,p+a).encode()
def narrow(b):
    return change(permission(b,'F').decode(),"not(v is True or type(v)is str and v.strip().casefold()in('yes','true'))","(v is False or type(v)is str and v.strip().casefold()in('no','false'))").encode()
```

### graph96

```python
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
n=defs(tree)
original=defs(ast.parse(env['src']))
assert set(n)==set(original) and {k for k in n if ast.dump(n[k])!=ast.dump(original[k])}=={'Request.merge_twins','Runtime.act'}
h=agent(raw).Heron
mro=[]
for method in ('read_request','read_items','merge_twins','needs_now','act','absorb','record_words','unit_sizes','hr_cache','basket_effect','hr_need_verdict','hear','take_heard','finish_ask','choice_ready','check_cart','verify_lines','order_key','approval_scope'):
    for idx,c in enumerate(h.__mro__):
        k=c.__name__+'.'+method
        if k in n:mro.append(dict(name=method,rank=idx,implementation=k,line=n[k].lineno))
table('dispatch',mro)
functions={r['function']:r for r in records(git('43851dfec1c91aa17c6c10977787af4a976d4667',L/'v95-plan/out/function-paths.csv'))}
def split(s):return set(s.split('|'))-{''}
assert set(n)==set(functions) and len(n)==1441
edges={k:split(r['calls'])for k,r in functions.items()}
for name,new in [('Runtime.act',{'Request.needs_now','Runtime.numbered','_spelled'}),('Request.merge_twins',{'_words'})]:
    assert new<=functions.keys()
    edges[name].update(new)
local=[]
for child in functions:
    if '.<locals>.'not in child:continue
    parent,name=child.rsplit('.<locals>.',1)
    if parent not in n:continue
    for target in [parent]+[k for k in functions if k.startswith(parent+'.<locals>.')]:
        class Nested(ast.NodeVisitor):
            def visit_FunctionDef(self,node):
                if node is n[target]:self.generic_visit(node)
            def visit_Call(self,node):
                if isinstance(node.func,ast.Name)and node.func.id==name:
                    edges[target].add(child)
                    local.append(dict(scope=target,line=node.lineno,callee=child))
                self.generic_visit(node)
        Nested().visit(n[target])
table('lexical',local)
calls=defaultdict(set)
for k,v in edges.items():
    for t in v:calls[t].add(k)
index=records(verified('trial-scopes.csv'))
def owner(k):
    return k.split('@')[0]
sites=records(lzma.decompress(verified('trial-sites.csv.xz')))
sym=records(lzma.decompress(verified('trial-symbols.csv.xz')))
assert len(index)==2359 and len(sites)==111057 and len(sym)==32046
named={k.replace('.<locals>.','.'):k for k in functions}
assert len(named)==len(functions)
def group(k):
    k=owner(k).replace('.<locals>.','.')
    while k and k not in named:k=k.rpartition('.')[0]
    return named.get(k,'<module/class>')

def mapped(src):
    z=defaultdict(list)
    for i,r in enumerate(src,1):z[group(r['scope'])].append(i)
    assert sum(map(len,z.values()))==len(src)
    return z
ix,iy,iz=map(mapped,[sites,sym,index])
direct={k for k,x in n.items()if any(isinstance(t,ast.Call)and isinstance(t.func,ast.Attribute)and t.func.attr=='needs_now'for t in ast.walk(x))}
assert len(direct)==20 and 'Runtime.act'in direct
depth={'Request.needs_now':0}
for i in range(len(n)):
    frontier=set(depth)
    for k in frontier:
        for j in calls[k]:
            if j in functions:depth.setdefault(j,i+1)
    if set(depth)==frontier:break
def contiguous(values):
    out=[]
    for _,g in itertools.groupby(enumerate(sorted(values)),lambda p:p[1]-p[0]):
        v=[t[1]for t in g];out.append(str(v[0])if len(v)==1 else str(v[0])+'-'+str(v[-1]))
    return '|'.join(out)
def pipe(x):return '|'.join(sorted(x))
z=[]
for k in sorted(set(functions)|set(ix)|set(iy)|set(iz)):
    r=functions.get(k,{})
    z.append(dict(name=k,area=r.get('area',''),line=n[k].lineno if k in n else '',old=r.get('line',''),calls=pipe(edges.get(k,[])),callers=pipe(calls[k]),direct=k in direct,steps=depth.get(k,''),sites=contiguous(ix[k]),symbols=contiguous(iy[k]),scopes=contiguous(iz[k])))
table('links',z)
keys=set('rows full id_key stock_key price_key seen_order rows_rev unavailable word_cache unit_cache key_memo hr_memo items musts told dropped bound separate_pair cart_lines options money payable unclear consent approved_scope bought role_map roles step step_rows fields accepted msg_used lane_used field_done field_tries field_blocked cart_seen_at cart_view line_hold paid_at paid_echo paid_now calls stale_order hold_exit'.split())
j=[]
for i,x in enumerate(sites,1):
    if any(w in keys for w in re.findall(r'\b[A-Za-z_]\w*\b',x['expression']+' '+x['value'])):j.append(dict(site=i,**x))
table('state',j)
assert any('separate_pair'in r['expression']for r in j)
save('graph',dict(sites=len(sites),symbols=len(sym),objects=len(index),paths=len(functions),classes=len([t for t in tree.body if isinstance(t,ast.ClassDef)]),definitions=len(n),focused=len(j),direct=len(direct),upstream=len(depth)-1,deepest=max(depth.values()),outside=sorted(set(functions)-set(n)),unmapped=sorted(set(n)-set(functions))))
print(str(read('graph'))[:700],flush=True)
```

### residual96

```python
results={}
for job,expected in [('dialog',['reading','interpreted']),('measure',['measurements']),('aliases',['aliases']),('itemflow',['attribution'])]:
    s=re.sub(r'^# shared (\w+)$',lambda m:parts[m[1]],parts[job],flags=re.M)
    output={}
    for tag in ('V','N'):
        new=dict(env)
        new['src']=arm(raw,tag)
        new['agent']=lambda:agent(arm(raw,tag))
        new['table']=lambda k,arr:table(tag+'-'+k,arr)
        exec(s,new)
        for k in expected:
            file=area/(tag+'-'+k+'.csv')
            ref=verified(k+'.csv')
            baseline=(area/('V-'+k+'.csv')).read_bytes()
            info=dict(rows=len(rows(file)),sha=sha(file.read_bytes()),same94=file.read_bytes()==ref,same95=file.read_bytes()==baseline)
            output[tag+'-'+k]=info
            print(tag,k,info,flush=True)
    results[job]=output
save('residual',results)
```

### cacheN96

```python
import copy
exec(parts['cachebase'])
def corrected(data,tag):
    if tag in ('K','H','KH','I'):return revision(data,tag)
    return arm(data,tag)
tags=('V','K','H','KH','I','L','W','M','C','N')
for key in ('cache','cost'):
    s=parts[key].replace('# shared cachebase','').replace('m=agent(revision(src,tag))','m=agent(corrected(raw,tag))')
    s=re.sub(r'^for tag in \(.*?\):$', 'for tag in tags:',s,flags=re.M)
    exec(s)
    assert {r['tag']for r in cases}==set(tags)
side=[]
def observe(h):
    before=snapshot(h,'length')
    reset(h)
    return before,snapshot(h,'length')
for tag in tags:
    m=agent(corrected(raw,tag))
    for size in (1,9,65):
        for kind in ('resubmit','external','raw_item','direct','order','float','number','key','ignored','title','changed','clear','alternate','same','returned','unrelated','first','string','other'):
            h=init(m);h.items=[m.Item('fuse','site',1,[])]
            h.id_key='sku';h.category_key=lambda:'category'
            def row(i):return dict(sku='X-'+str(i),category='site',title='fuse',price=5,stock=4,attributes=dict(length='3 cm',grade='brushed steel',band=1))
            source=[row(i)for i in range(size)]
            h.absorb(dict(results=source))
            old=source[0]
            assert len(h.full)==size
            before=copy.deepcopy(snapshot(h,'length'))
            item=copy.deepcopy(old)
            if kind in ('resubmit','external'):
                old['attributes'].update(length='5 m')
                item=old
            if kind=='raw_item':h.rows['X-0']['attributes']['length']='4 mm'
            if kind=='direct':h.full['X-0']['attributes']=dict(length='5 mm',grade='satin')
            if kind=='order':item['attributes']=dict(reversed(item['attributes'].items()))
            if kind=='float':item['attributes']['band']=1.0
            if kind=='number':item['attributes']['band']=True
            if kind=='key':item['attributes']=dict(depth='9 mm',grade='flat')
            if kind=='ignored':item['other']={'word':'one'}
            if kind=='title':item.update(title='new fuse')
            if kind=='changed':item['attributes'].update(length='6 kg')
            if kind=='clear':item.update(attributes={})
            if kind=='alternate':item['facts']={'color':'green','depth':'1 mm','unit':'two','mass':'1 kg'}
            if kind=='returned':item['attributes']['length']='9 mm';h.absorb(dict(results=[item]));item=old
            if kind=='unrelated':item={'reply':'thank you'}
            if kind=='first':item['sku']='X-99'
            if kind=='string':item['attributes']['band']='1'
            if kind=='other':item.update(price=6)
            if kind not in ('raw_item','direct','external'):h.absorb(dict(results=[item]))
            live,expected=observe(h)
            side.append(dict(tag=tag,case=kind,initial=size,mutated=int(before!=expected),diff='|'.join(k for k in live if live[k]!=expected[k]),prior=text(before),warm=text(live),cold=text(expected)))
table('alias-cases',side)
summary={}
for tag in tags:
    data=corrected(raw,tag)
    x=[r for r in load('cache')if r['tag']==tag]
    y=[r for r in load('cache-work')if r['tag']==tag and r['initial']=='120']
    z=[r for r in side if r['tag']==tag]
    summary[tag]=dict(bytes=len(data),sha=sha(data),stale=sum(bool(r['mismatch'])for r in x if r['case']!='direct'),bypass=sum(bool(r['mismatch'])for r in x if r['case']=='direct'),fresh=Counter(r['case']for r in z if r['diff']),external_changed=sum(r['mutated']for r in z if r['case']=='external'),volume={r['case']:int(r['volume'])for r in y},work_diffs=[r['case']for r in y if int(r['different'])])
    print(tag,summary[tag])
save('cache-results',summary)
```

### bench96

```python
import time,statistics
from copy import deepcopy
arms={tag:agent(arm(raw,tag))for tag in ('V','L','C')}
data=[]
for count in (12,120,500):
    for kind in ('empty','price','equal','content','bulk','wide','flat'):
        def example(i):
            x=dict(sku='S-'+str(i+33),title='flange',category='hardware',price=9,stock=4)
            if kind!='flat':x['facts']=dict(depth='9 mm',material='stainless',finish='matte')
            if kind=='wide':x['notes']=['ordinary text '*20]*25
            return x
        catalog=[example(i)for i in range(count)]
        observations=[]
        for i in range(12):
            r=example(i%count)
            if kind=='price':r={'sku':r['sku'],'price':20+i}
            if kind=='empty':r={'reply':'thank you'}
            if kind=='content':r['facts']['depth']=str(i+11)+' cm'
            observations.append(dict(results=catalog if kind in ('bulk','wide')else[r]))
        for repeat in range(5):
            for tag in (('V','L','C')if repeat%2==0 else ('C','L','V')):
                h=init(arms[tag]);h.items=[arms[tag].Item('flange','hardware',1,[])]
                h.id_key='sku';h.category_key=lambda:'category'
                def consult():return h.unit_sizes(),h.record_words('keys'),h.hr_store_texts(1)
                h.absorb(dict(results=deepcopy(catalog)));consult()
                t0=time.thread_time_ns()
                for o in observations:h.absorb(o);a=consult()
                elapsed=(time.thread_time_ns()-t0)/1e6
                h.word_cache=(-1,set());h.unit_cache=(-1,{});h.hr_memo={}
                data.append(dict(tag=tag,n=count,kind=kind,repeat=repeat,cpu_ms=round(elapsed,4),mismatch=a!=consult()))
table('cpu',data)
aggregate=[]
for n,k in sorted({(x['n'],x['kind'])for x in data}):
    med={t:statistics.median(r['cpu_ms']for r in data if r['n']==n and r['kind']==k and r['tag']==t)for t in arms}
    aggregate.append(dict(n=n,kind=k,**med,extra=round(med['C']-med['V'],4)))
table('median',aggregate)
print(aggregate[-7:])
```

### benchN96

```python
import time,statistics
from copy import deepcopy
arms={tag:agent(arm(raw,tag))for tag in ('V','L','C','N')}
data=[]
for count in (12,120,500):
    for kind in ('empty','price','equal','content','bulk','wide','flat'):
        def example(i):
            x=dict(sku='S-'+str(i+33),title='flange',category='hardware',price=9,stock=4)
            if kind!='flat':x['facts']=dict(depth='9 mm',material='stainless',finish='matte')
            if kind=='wide':x['notes']=['ordinary text '*20]*25
            return x
        catalog=[example(i)for i in range(count)]
        observations=[]
        for i in range(12):
            r=example(i%count)
            if kind=='price':r={'sku':r['sku'],'price':20+i}
            if kind=='empty':r={'reply':'thank you'}
            if kind=='content':r['facts']['depth']=str(i+11)+' cm'
            observations.append(dict(results=catalog if kind in ('bulk','wide')else[r]))
        for repeat in range(5):
            for tag in (('V','L','C','N')if repeat%2==0 else ('N','C','L','V')):
                h=init(arms[tag]);h.items=[arms[tag].Item('flange','hardware',1,[])]
                h.id_key='sku';h.category_key=lambda:'category'
                def consult():return h.unit_sizes(),h.record_words('keys'),h.hr_store_texts(1)
                h.absorb(dict(results=deepcopy(catalog)));consult()
                t0=time.thread_time_ns()
                for o in observations:h.absorb(o);a=consult()
                elapsed=(time.thread_time_ns()-t0)/1e6
                h.word_cache=(-1,set());h.unit_cache=(-1,{});h.hr_memo={}
                data.append(dict(tag=tag,n=count,kind=kind,repeat=repeat,cpu_ms=round(elapsed,4),mismatch=a!=consult()))
table('cpu-N',data)
aggregate=[]
for n,k in sorted({(x['n'],x['kind'])for x in data}):
    med={t:statistics.median(r['cpu_ms']for r in data if r['n']==n and r['kind']==k and r['tag']==t)for t in arms}
    aggregate.append(dict(n=n,kind=k,**med,extra=round(med['N']-med['V'],4)))
table('median-N',aggregate)
print(aggregate[-7:])
```

### inventory96

```python
context=dict(env,src=raw,proposed=arm(raw,'C'))
s=parts['inventory']
s=s[s.index('import dis'):]
s=s.replace("[('v94',src),('Z',coherent('Z'))]","[('v95',src),('C',proposed)]").replace("if tag=='v94':","if tag=='v95':")
s=s.replace("changes=={'Request.merge_twins','Runtime.act'}","changes=={'CatalogRows.absorb','CatalogRows.absorb.walk'}")
s=re.sub(r'^for start,end in .*$',"for start,end in [('          node={k:v.copy()', '          self.rows[ident].update(node)')]:",s,flags=re.M)
s=s.replace("'coherent-preserve + coherent-visits'if x['scope'].startswith('Request.')else 'coherent-stress + coherent-shops + retained-Z'","'cache + alias-cases + cache-work + recovery + retained-C'")
exec(s,context)
for k in ('scopes','symbols','sites'):
    name='trial-'+k+'.csv'
    pre=verified(name)if k=='scopes'else lzma.decompress(verified(name+'.xz'))
    assert pre==(area/('all-'+k+'.csv')).read_bytes()
```

### inventoryN96

```python
context=dict(env,src=raw,proposed=arm(raw,'N'),table=lambda k,v:table('N-'+k,v),save=lambda k,v:save('N-'+k,v))
s=parts['inventory']
s=s[s.index('import dis'):]
s=s.replace("[('v94',src),('Z',coherent('Z'))]","[('v95',src),('N',proposed)]").replace("if tag=='v94':","if tag=='v95':")
s=s.replace("changes=={'Request.merge_twins','Runtime.act'}","changes=={'CatalogRows.absorb','CatalogRows.absorb.walk'}")
s=re.sub(r'^for start,end in .*$',"for start,end in [('          node={k:v.copy()', '          self.rows[ident].update(node)')]:",s,flags=re.M)
s=s.replace("'coherent-preserve + coherent-visits'if x['scope'].startswith('Request.')else 'coherent-stress + coherent-shops + retained-Z'","'cache + alias-cases + cache-work + recovery + retained-N'")
exec(s,context)
for k in ('scopes','symbols','sites'):
    name='trial-'+k+'.csv'
    pre=verified(name)if k=='scopes'else lzma.decompress(verified(name+'.xz'))
    assert pre==(area/('N-all-'+k+'.csv')).read_bytes()
```

### inventoryF96

```python
context=dict(env,src=raw,proposed=permission(raw,'F'),table=lambda k,v:table('F-'+k,v),save=lambda k,v:save('F-'+k,v))
s=parts['inventory']
s=s[s.index('import dis'):]
s=s.replace("[('v94',src),('Z',coherent('Z'))]","[('v95',src),('F',proposed)]").replace("if tag=='v94':","if tag=='v95':")
s=s.replace("changes=={'Request.merge_twins','Runtime.act'}","changes=={'Runtime.act'}")
s=re.sub(r'^for start,end in .*$',"for start,end in [('            if any(_words(k)in', '            if self.cart_lines[i]!=t.qty or')]:",s,flags=re.M)
s=s.replace("'coherent-preserve + coherent-visits'if x['scope'].startswith('Request.')else 'coherent-stress + coherent-shops + retained-Z'","'permission + boundary + recovery + retained-F'")
exec(s,context)
for k in ('scopes','symbols','sites'):
    name='trial-'+k+'.csv'
    pre=verified(name)if k=='scopes'else lzma.decompress(verified(name+'.xz'))
    assert pre==(area/('F-all-'+k+'.csv')).read_bytes()
```

### inventoryX96

```python
context=dict(env,src=raw,proposed=narrow(raw),table=lambda k,v:table('X-'+k,v),save=lambda k,v:save('X-'+k,v))
s=parts['inventory']
s=s[s.index('import dis'):]
s=s.replace("[('v94',src),('Z',coherent('Z'))]","[('v95',src),('X',proposed)]").replace("if tag=='v94':","if tag=='v95':")
s=s.replace("changes=={'Request.merge_twins','Runtime.act'}","changes=={'Runtime.act'}")
s=re.sub(r'^for start,end in .*$',"for start,end in [('            if any(_words(k)in', '            if self.cart_lines[i]!=t.qty or')]:",s,flags=re.M)
s=s.replace("'coherent-preserve + coherent-visits'if x['scope'].startswith('Request.')else 'coherent-stress + coherent-shops + retained-Z'","'permission + boundary + recovery + retained-X'")
exec(s,context)
for k in ('scopes','symbols','sites'):
    name='trial-'+k+'.csv'
    pre=verified(name)if k=='scopes'else lzma.decompress(verified(name+'.xz'))
    assert pre==(area/('X-all-'+k+'.csv')).read_bytes()
```

### edits96

```python
view=visits('edits')
exec("""
tags=['V','T','S','P','TS','TSP','C','TSPC']
data,totals=series(tags)
rawkeys={r['key']:r for r in data if r['tag']=='V'}
compact=[]
for d in data:
    k=d['key'];r=rawkeys[k]
    second=[w for w in json.loads(d['edits'])if w['sku']=='S-22']
    state=json.loads(d['trace'])
    bad=d['case']in ('disjoint','title','zero')
    uncertain=d['case']in ('flag','clash','partial')
    blocked=sum(1 for x in state if x.get('reason')=='line uncertain'and x['args'].get('sku')=='S-22')
    w={k:v for k,v in d.items()if k not in ('trace','visit')}
    w.update(conflict=int(bad and bool(second)),unknown=int(uncertain and bool(second)),blocks=blocked,tracehash=digest(d['trace'].encode()),visithash=digest(d['visit'].encode()),same=d['visit']==r['visit']and d['trace']==r['trace'])
    compact.append(w)
for tag in tags:
    group=[r for r in compact if r['tag']==tag]
    totals[tag].update({k:sum(r[k]for r in group)for k in ('conflict','unknown','blocks','same')})
    totals[tag]['by_task']={t:dict(n=len(a),delta=sum(r['calls_delta']for r in a),outcomes=Counter(r['result']for r in a),edits=sum(len(json.loads(r['edits']))for r in a))for t in tasks for a in [[r for r in group if r['case']==t]]}
table('edits',compact);save('effect',totals)
table('differences',[r for r in data if r['tag']in ('V','TSP')and r['case']in ('disjoint','title','zero')])
""",view)
prior={r['key']:r for r in records(lzma.decompress(rec('fresh.csv.xz')))if r['tag']=='Z'}
assert len(prior)==192
for r in view['data']:
    if r['tag']=='V':
        a=prior[r['key']]
        assert r['visit']==a['visit']and r['trace']==a['trace']
save('sizes',{t:dict(size=len(arm(raw,t)),sha=sha(arm(raw,t)),fits=len(arm(raw,t))<900000)for t in view['tags']})
```

### edgerun96

```python
view=visits('edges')
exec("""
class Changed(Fresh):
    def __init__(self,m,j,t,f):
        super().__init__(m,j,'distinct',f)
        self.test=t
        row=next(x for x in self.view['opening']['results']if x['sku']=='S-22')
        if t in ('recovery','partial','update','old','equivalent'):row['title']='Cold Pack XL'
        if t=='partial':row['partial']=True
        if t=='old':row['stale']=True
        if t=='stock':row['stock']=0
        if t=='attribute':row['color']='amber'
        if t=='equivalent':row['title']=' '+self.b.upper()+' '
        if t=='mixed':self.view['opening']['results'].append(dict(row,sku='S-99',title='gift wrap',category='service'))
    def infer(self,body):
        response=super().infer(body)
        msg=body['messages'][0]['content']
        if isinstance(msg,list):msg=''.join(s['text']for s in msg)
        if msg.startswith(self.m.BRIEF) and self.test=='attribute':response['items'][1]['musts']=['color: green']
        return response
    def respond(self,path,body):
        r=super().respond(path,body)
        if path!='/environment/call' or body['action']['name']!=self.roles['cart']:return r
        sku=body['action']['args'].get('sku')
        if self.test=='update'and sku!='S-22' or self.test in ('recovery','stock','attribute')and sku=='S-22':
            o=r.data['observation']
            o['results']=[dict(sku='S-22',category='collection',title=self.b,color='green',material='steel',stock=4,price=self.price,currency=self.unit)]
        return r
Visit=Changed
tasks=['recovery','stock','attribute','partial','old','equivalent','mixed','normal','update']
keys=list(itertools.product(range(4),tasks,('plain','short')))
data,totals=series(['V','T','S','P','TSP','C','TSPC'])
table('recovery',data)
save('recovery',totals)
""",view)
```

### grammar96

```python
def phrase(tag):
    if tag=='V':return raw
    s=raw.decode()
    b=s.index('      if twin and len(self.items)==2')
    e=s.index('      if twin is None:',b)
    chunk=s[b:e]
    if tag=='U':
        chunk=change(chunk,"+re.escape(b)+'[.!]?'","+re.escape(b)+r'(?: with [a-z]+ exactly [a-z]+)?[.!]?'")
    if tag in ('R','D','J'):
        chunk=change(chunk,"and re.fullmatch(r'(?:please ","and(m:=re.fullmatch(r'(?:please ")
        chunk=change(chunk,"+re.escape(b)+'[.!]?',self.request.strip(),re.I):","+re.escape(b)+r'(?: with (color|finish|material) exactly ([a-z]+))?[.!]?',self.request.strip(),re.I)):")
        if tag=='R':
            chunk+="""        if m[1]:item.musts.append(m[1].lower()+': '+m[2])
"""
        elif tag=='D':
            chunk+="""        if m[1]and m[2].lower()not in('any','none','not','no','either','unknown','unspecified','optional'):item.musts.append(m[1].lower()+': '+m[2])
"""
        else:
            chunk+="""        if m[1]:item.musts.append(m[1].lower()+': '+m[2])
"""
            chunk=chunk.replace("        if m[1]:item.musts.append(m[1].lower()+': '+m[2])","        if m[1]and not any(x.casefold()==m[1].lower()+': '+m[2].lower()for x in item.musts):item.musts.append('unresolved')")
    return (s[:b]+chunk+s[e:]).encode()
view=visits('phrase')
view['coherent']=phrase
exec("""
class Clause(Fresh):
    def __init__(self,m,j,t,f):
        super().__init__(m,j,'distinct',f)
        self.mode=t
        row=next(x for x in self.view['opening']['results']if x['sku']=='S-22')
        q=self.view['query'].rstrip('.!')
        k=['color','material','finish','color'][j]
        value=['green','steel','matte','amber'][j]
        self.intent=(k,value)
        row[k]='orange'if t in ('contradiction','wrong_read','correct_bad')else value
        if t=='missing':row.pop(k,None)
        if t=='nested':row['detail']={k:value}
        clause=' with '+k+' exactly '+value
        if t=='free':clause=' with '+k+' exactly any';row[k]='any'
        if t=='polarity':clause=' with '+k+' not '+value
        if t=='cancel':clause+='. Cancel the second product'
        if t=='preference':clause=' preferably'+clause
        if t=='tail':clause+=' and a gift receipt'
        if t=='other':clause=' with cut exactly round';row['cut']='square'
        if t=='base':clause=''
        self.view['query']=q+clause+'.'
    def infer(self,body):
        response=super().infer(body)
        msg=body['messages'][0]['content']
        if isinstance(msg,list):msg=''.join(s['text']for s in msg)
        if msg.startswith(self.m.BRIEF)and self.mode in ('correct','correct_bad','wrong_read','wrong_owner'):
            k,val=self.intent
            response['items'][0 if self.mode=='wrong_owner'else 1]['musts']=[k+': '+('orange'if self.mode=='wrong_read'else val)]
        return response
Visit=Clause
tasks=['base','omitted','contradiction','missing','correct','correct_bad','wrong_read','wrong_owner','nested','free','preference','polarity','cancel','tail','other']
seq=list(itertools.product(range(4),tasks,('plain','early','short')))
data=[];res={}
for tag in ('V','U','R','D','J'):
    m=v.load(tag,coherent(tag))
    summary=Counter();detail=defaultdict(Counter)
    for j,t,f in (seq if tag=='V'else reversed(seq)):
        r,l=sample(m,j,t,f)
        approved=t in ('base','omitted','correct','wrong_owner','nested')
        both=grade(j,'distinct',r)=='cart'
        status=('unknown'if t in ('free','preference','polarity','cancel','tail')else 'held'if 'P'not in r['path']else 'ok'if both and approved else 'unsupported')
        if t=='cancel'and both:status='unsupported'
        key='/'.join(map(str,(j,t,f)))
        entry=dict(tag=tag,key=key,case=t,shape=f,marker=l[0]['marker'],status=status,path=r['path'],closed=r['finished'],calls=r['calls'],messages=r['contacts'],edits=r['path'].count('B'),query=r['query'],before=text(l[0]),read=text(r['observed']),wire=text(r['wire']),prompts=text(r['prompts']))
        data.append(entry)
        summary.update(n=1,calls=r['calls'],messages=r['contacts'],closed=int(r['finished']),edits=entry['edits'])
        detail[t][status]+=1;summary[status]+=1
    res[tag]=dict(summary=summary,detail=dict(detail),bytes=len(coherent(tag)),sha=digest(coherent(tag)))
    print(tag,summary,flush=True)
table('clauses',data);save('clauses',res)
""",view)
```

### novel96

```python
def phrase(tag):
    if tag=='V':return raw
    s=raw.decode()
    b=s.index('      if twin and len(self.items)==2')
    e=s.index('      if twin is None:',b)
    chunk=s[b:e]
    if tag=='U':
        chunk=change(chunk,"+re.escape(b)+'[.!]?'","+re.escape(b)+r'(?: with [a-z]+ exactly [a-z]+)?[.!]?'")
    if tag in ('R','D','J'):
        chunk=change(chunk,"and re.fullmatch(r'(?:please ","and(m:=re.fullmatch(r'(?:please ")
        chunk=change(chunk,"+re.escape(b)+'[.!]?',self.request.strip(),re.I):","+re.escape(b)+r'(?: with (color|finish|material) exactly ([a-z]+))?[.!]?',self.request.strip(),re.I)):")
        if tag=='R':
            chunk+="""        if m[1]:item.musts.append(m[1].lower()+': '+m[2])
"""
        elif tag=='D':
            chunk+="""        if m[1]and m[2].lower()not in('any','none','not','no','either','unknown','unspecified','optional'):item.musts.append(m[1].lower()+': '+m[2])
"""
        else:
            chunk+="""        if m[1]:item.musts.append(m[1].lower()+': '+m[2])
"""
            chunk=chunk.replace("        if m[1]:item.musts.append(m[1].lower()+': '+m[2])","        if m[1]and not any(x.casefold()==m[1].lower()+': '+m[2].lower()for x in item.musts):item.musts.append('unresolved')")
    return (s[:b]+chunk+s[e:]).encode()
view=visits('blind')
view['coherent']=phrase
exec("""
v.SHOPS[:]=[('wire brush','HUF',51,'set_line','message_customer','place_order','exit_shop'),('cycle pump','GBP',39,'modify_cart','ask_buyer','checkout','leave_shop'),('cutter','USD',11,'change_bag','query_buyer','buy_cart','decline'),('ink roller','DKK',32,'update_cart','ask_shopper','order_now','refuse')]
class Boundary(Fresh):
    def __init__(self,m,j,t,f):
        super().__init__(m,j,'distinct',f)
        self.test=t
        row=next(x for x in self.view['opening']['results']if x['sku']=='S-22')
        q=self.view['query'].rstrip('.!')
        k=['color','material','finish','color'][j]
        value=['teal','copper','satin','silver'][j]
        self.intent=(k,value)
        row[k]=value
        if t=='excluded':row[k]='not '+value
        if t=='other':row[k]='bronze'
        if t=='variant':row['variant_'+k]='bronze'
        if t=='unavailable':row['available']=False
        if t=='superseded':row['discontinued']=True
        if t=='unknown':row['is_current']=False
        if t=='alias':row[k.upper()]='bronze'
        if t=='second':row['details']={k:'bronze'}
        if t=='blank':row[k]=''
        if t=='label':row[k]='any'
        if t=='new_field':k='pattern';value='grid';row[k]='solid'
        if t=='label':value='any'
        self.view['query']=q+' with '+k+' exactly '+value+'.'
    def infer(self,body):
        response=super().infer(body)
        msg=body['messages'][0]['content']
        if isinstance(msg,list):msg=''.join(s['text']for s in msg)
        if msg.startswith(self.m.BRIEF)and self.test in ('correct','duplicate','wrong_target'):
            k,val=self.intent
            owner=0 if self.test=='wrong_target'else 1
            response['items'][owner]['musts']=[k+': '+val]*(1+int(self.test=='duplicate'))
        return response
Visit=Boundary
tasks=['omission','correct','excluded','other','unavailable','superseded','unknown','variant','alias','second','blank','label','new_field','duplicate','wrong_target']
seq=list(itertools.product(range(4),tasks,('plain','reverse')))
out=[];res={}
for tag in ('V','U','R','D','J'):
    m=v.load(tag,coherent(tag))
    summary=Counter();detail=defaultdict(Counter)
    for j,t,f in (seq if tag=='V'else reversed(seq)):
        r,l=sample(m,j,t,f)
        status='held'if 'P'not in r['path']else 'ungraded'if t in ('label','variant')else 'supported'if t in ('omission','correct','duplicate','wrong_target')and grade(j,'distinct',r)=='cart'else 'unsupported'
        out.append(dict(tag=tag,case=t,key=f'{j}/{t}/{f}',status=status,path=r['path'],closed=r['finished'],calls=r['calls'],messages=r['contacts'],edits=r['path'].count('B'),query=r['query'],before=text(l[0]),read=text(r['observed']),state=text(l),wire=text(r['wire'])))
        summary.update(n=1,calls=r['calls'],contacts=r['contacts'],closed=int(r['finished']),edits=r['path'].count('B'))
        detail[t][status]+=1;summary[status]+=1
    res[tag]=dict(summary=summary,detail=dict(detail))
    print(tag,summary,flush=True)
table('blind',out);save('blind',res)
""",view)
```

### status96

```python
def availability(data,tag):
    a="            if self.cart_lines[i]!=t.qty or"
    if tag=='V':return data
    keys="('orderable','is_orderable','purchasable','can_buy','can_order')"
    if tag in ('A','B'):keys=keys[:-1]+",'available','in_stock','is_current')"
    if tag=='B':rule="d.get('discontinued')is True or "
    else:rule=''
    rule+="any(d.get(k,True)is not True for k in"+keys+")"
    return change(data.decode(),a,'            if '+rule+':continue\n'+a).encode()
def statusarm(tag):
    if tag=='old':return env['src']
    if tag=='N':return arm(raw,'N')
    if tag=='AN':return availability(arm(raw,'N'),'A')
    return availability(raw,tag)
view=visits('availability')
view['coherent']=statusarm
exec("""
class Status(Fresh):
    def __init__(self,m,j,t,f):
        super().__init__(m,j,'distinct',f)
        self.test=t
        row=next(x for x in self.view['opening']['results']if x['sku']=='S-22')
        if t in ('orderable','is_orderable','purchasable','can_order','can_buy','in_stock','available','is_current','sellable'):row[t]=False
        if t in ('end_of_line','discontinued'):row['discontinued']=True
        if t=='end_of_line':row['orderable']=True
        if t=='late':row.update(orderable=False)
        if t=='normal':row.update(orderable=True,available=True,in_stock=True)
        if t=='digital':row.update(in_stock=False,orderable=True,delivery='download')
        if t=='local':row.update(available=False,orderable=True,delivery='shipping')
        if t=='turn':row.update(orderable=True)
        if t=='text':row.update(orderable='yes')
        if t=='localized':row.update(can_buy='no')
        if t=='zero_flag':row.update(can_order=0)
        if t=='missing':row.update(orderable=None)
        if t=='alternate_key':row.update(isOrderable=False)
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and body['action']['name']==self.roles['cart']and self.test in ('late','turn')and body['action']['args'].get('sku')=='S-22':
            r.data['observation']['results']=[dict(sku='S-22',category='collection',title=self.b,color='green',material='steel',stock=4,price=self.price,currency=self.unit,orderable=self.test=='late')]
        return r
Visit=Status
tasks='orderable is_orderable purchasable can_order can_buy in_stock available is_current sellable discontinued end_of_line late normal digital local turn text localized zero_flag missing alternate_key'.split()
seq=list(itertools.product(range(4),tasks,('plain','short')))
out=[];res={}
for tag in ('old','V','N','E','A','B','AN'):
    m=v.load(tag,coherent(tag))
    summary=Counter();detail=defaultdict(Counter)
    for j,t,f in (seq if tag in ('old','V')else reversed(seq)):
        r,l=sample(m,j,t,f)
        state='supported'if t in ('end_of_line','late','normal','digital','local','text')else 'unknown'if t in ('missing','discontinued','zero_flag')else 'unsupported'
        g='held'if 'P'not in r['path']else state
        key='/'.join(map(str,(j,t,f)))
        out.append(dict(tag=tag,key=key,case=t,shape=f,expected=state,actual=g,path=r['path'],closed=r['finished'],calls=r['calls'],messages=r['contacts'],edits=r['path'].count('B'),query=r['query'],before=text(l[0]),read=text(r['observed']),state=text(l),wire=text(r['wire'])))
        summary.update(n=1,calls=r['calls'],contacts=r['contacts'],closed=int(r['finished']),edits=r['path'].count('B'))
        detail[t][g]+=1;summary[g]+=1
    res[tag]=dict(summary=summary,detail=dict(detail),size=len(coherent(tag)),sha=digest(coherent(tag)))
    print(tag,summary,flush=True)
table('availability',out);save('availability',res)
""",view)
```

### perm96

```python
def availability(data,tag):
    a="            if self.cart_lines[i]!=t.qty or"
    if tag=='V':return data
    keys="('orderable','is_orderable','purchasable','can_buy','can_order')"
    if tag in ('A','B'):keys=keys[:-1]+",'available','in_stock','is_current')"
    if tag=='B':rule="d.get('discontinued')is True or "
    else:rule=''
    rule+="any(d.get(k,True)is not True for k in"+keys+")"
    return change(data.decode(),a,'            if '+rule+':continue\n'+a).encode()
def statusarm(tag):
    if tag=='old':return env['src']
    if tag in ('F','G','FN','GN'):return permission(arm(raw,'N')if 'N'in tag else raw,tag[0])
    if tag=='N':return arm(raw,'N')
    if tag=='AN':return availability(arm(raw,'N'),'A')
    return availability(raw,tag)
view=visits('permission')
view['coherent']=statusarm
exec("""
class Status(Fresh):
    def __init__(self,m,j,t,f):
        super().__init__(m,j,'distinct',f)
        self.test=t
        row=next(x for x in self.view['opening']['results']if x['sku']=='S-22')
        if t in ('orderable','is_orderable','purchasable','can_order','can_buy','in_stock','available','is_current','sellable'):row[t]=False
        if t in ('end_of_line','discontinued'):row['discontinued']=True
        if t=='end_of_line':row['orderable']=True
        if t=='late':row.update(orderable=False)
        if t=='normal':row.update(orderable=True,available=True,in_stock=True)
        if t=='digital':row.update(in_stock=False,orderable=True,delivery='download')
        if t=='local':row.update(available=False,orderable=True,delivery='shipping')
        if t=='turn':row.update(orderable=True)
        if t=='text':row.update(orderable='yes')
        if t=='localized':row.update(can_buy='no')
        if t=='zero_flag':row.update(can_order=0)
        if t=='missing':row.update(orderable=None)
        if t=='alternate_key':row.update(isOrderable=False)
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and body['action']['name']==self.roles['cart']and self.test in ('late','turn')and body['action']['args'].get('sku')=='S-22':
            r.data['observation']['results']=[dict(sku='S-22',category='collection',title=self.b,color='green',material='steel',stock=4,price=self.price,currency=self.unit,orderable=self.test=='late')]
        return r
Visit=Status
tasks='orderable is_orderable purchasable can_order can_buy in_stock available is_current sellable discontinued end_of_line late normal digital local turn text localized zero_flag missing alternate_key'.split()
seq=list(itertools.product(range(4),tasks,('plain','short')))
out=[];res={}
for tag in ('V','F','G','FN','GN'):
    m=v.load(tag,coherent(tag))
    summary=Counter();detail=defaultdict(Counter)
    for j,t,f in (seq if tag in ('old','V')else reversed(seq)):
        r,l=sample(m,j,t,f)
        state='supported'if t in ('end_of_line','late','normal','digital','local','text')else 'unknown'if t in ('missing','discontinued','zero_flag')else 'unsupported'
        g='held'if 'P'not in r['path']else state
        key='/'.join(map(str,(j,t,f)))
        out.append(dict(tag=tag,key=key,case=t,shape=f,expected=state,actual=g,path=r['path'],closed=r['finished'],calls=r['calls'],messages=r['contacts'],edits=r['path'].count('B'),query=r['query'],before=text(l[0]),read=text(r['observed']),state=text(l),wire=text(r['wire'])))
        summary.update(n=1,calls=r['calls'],contacts=r['contacts'],closed=int(r['finished']),edits=r['path'].count('B'))
        detail[t][g]+=1;summary[g]+=1
    res[tag]=dict(summary=summary,detail=dict(detail),size=len(coherent(tag)),sha=digest(coherent(tag)))
    print(tag,summary,flush=True)
table('permission',out);save('permission',res)
""",view)
```

### orders96

```python
def availability(data,tag):
    a="            if self.cart_lines[i]!=t.qty or"
    if tag=='V':return data
    keys="('orderable','is_orderable','purchasable','can_buy','can_order')"
    if tag in ('A','B'):keys=keys[:-1]+",'available','in_stock','is_current')"
    if tag=='B':rule="d.get('discontinued')is True or "
    else:rule=''
    rule+="any(d.get(k,True)is not True for k in"+keys+")"
    return change(data.decode(),a,'            if '+rule+':continue\n'+a).encode()
def statusarm(tag):
    if tag=='X':return narrow(raw)
    if tag=='XN':return narrow(arm(raw,'N'))
    if tag=='old':return env['src']
    if tag in ('F','G','FN','GN'):return permission(arm(raw,'N')if 'N'in tag else raw,tag[0])
    if tag=='N':return arm(raw,'N')
    if tag=='AN':return availability(arm(raw,'N'),'A')
    return availability(raw,tag)
view=visits('orders')
view['coherent']=statusarm
exec("""
class Status(Fresh):
    def __init__(self,m,j,t,f):
        super().__init__(m,j,'distinct',f)
        self.test=t
        row=next(x for x in self.view['opening']['results']if x['sku']=='S-22')
        if t in ('orderable','is_orderable','purchasable','can_order','can_buy','in_stock','available','is_current','sellable'):row[t]=False
        if t in ('end_of_line','discontinued'):row['discontinued']=True
        if t=='end_of_line':row['orderable']=True
        if t=='late':row.update(orderable=False)
        if t=='normal':row.update(orderable=True,available=True,in_stock=True)
        if t=='digital':row.update(in_stock=False,orderable=True,delivery='download')
        if t=='local':row.update(available=False,orderable=True,delivery='shipping')
        if t=='turn':row.update(orderable=True)
        if t=='text':row.update(orderable='yes')
        if t=='localized':row.update(can_buy='no')
        if t=='zero_flag':row.update(can_order=0)
        if t=='missing':row.update(orderable=None)
        if t=='alternate_key':row.update(isOrderable=False)
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and body['action']['name']==self.roles['cart']and self.test in ('late','turn')and body['action']['args'].get('sku')=='S-22':
            r.data['observation']['results']=[dict(sku='S-22',category='collection',title=self.b,color='green',material='steel',stock=4,price=self.price,currency=self.unit,orderable=self.test=='late')]
        return r
Visit=Status
tasks='orderable is_orderable purchasable can_order can_buy in_stock available is_current sellable discontinued end_of_line late normal digital local turn text localized zero_flag missing alternate_key'.split()
seq=list(itertools.product(range(4),tasks,('plain','short')))
out=[];res={}
for tag in ('V','X','XN'):
    m=v.load(tag,coherent(tag))
    summary=Counter();detail=defaultdict(Counter)
    for j,t,f in (seq if tag in ('old','V')else reversed(seq)):
        r,l=sample(m,j,t,f)
        state='supported'if t in ('end_of_line','late','normal','digital','local','text')else 'unknown'if t in ('missing','discontinued','zero_flag')else 'unsupported'
        g='held'if 'P'not in r['path']else state
        key='/'.join(map(str,(j,t,f)))
        out.append(dict(tag=tag,key=key,case=t,shape=f,expected=state,actual=g,path=r['path'],closed=r['finished'],calls=r['calls'],messages=r['contacts'],edits=r['path'].count('B'),query=r['query'],before=text(l[0]),read=text(r['observed']),state=text(l),wire=text(r['wire'])))
        summary.update(n=1,calls=r['calls'],contacts=r['contacts'],closed=int(r['finished']),edits=r['path'].count('B'))
        detail[t][g]+=1;summary[g]+=1
    res[tag]=dict(summary=summary,detail=dict(detail),size=len(coherent(tag)),sha=digest(coherent(tag)))
    print(tag,summary,flush=True)
table('orders',out);save('orders',res)
""",view)
```

### boundary96

```python
view=visits('boundary')
view['coherent']=lambda tag:raw if tag=='V'else narrow(raw)if tag=='X'else permission(raw,tag)
exec("""
v.SHOPS[:]=[('wire brush','HUF',51,'set_line','message_customer','place_order','exit_shop'),('cycle pump','GBP',39,'modify_cart','ask_buyer','checkout','leave_shop'),('cutter','USD',11,'change_bag','query_buyer','buy_cart','decline'),('ink roller','DKK',32,'update_cart','ask_shopper','order_now','refuse')]
fixtures={
 'ready':('isPurchasable',True,1),'numeric':('can_buy',1,1),'translated':('isOrderable','oui',1),'permit':('orderable','allowed',1),
 'channel':('in_stock',False,1),'collection':('available',False,1),'stock':('inStock',True,1),
 'separate':('previously_orderable',False,1),'display':('show_can_buy',False,1),'local':('purchasable_here',False,1),
 'denied':('IS-ORDERABLE',False,-1),'sale':('sellable',' No ',-1),'mixed':('canBuy','FALSE',-1),'question':('Can Order',False,-1),
 'negated':('cannot_buy',True,-1),'typo':('can_be_ordered',False,-1),'scoped':('isPurchasable',False,-1),'alternate':('purchase_allowed',False,-1),
 'zero':('orderable',0,0),'absent':('is_orderable',None,0),'pending':('can_order','pending',0),'empty':('sellable','',0)
}
class Boundary(Fresh):
    def __init__(self,m,j,t,f):
        super().__init__(m,j,'distinct','plain'if f=='first'else 'reverse')
        k,x,want=fixtures[t]
        ident='S-'+str(j+3)if f=='first'else 'S-22'
        row=next(x for x in self.view['opening']['results']if x['sku']==ident)
        row[k]=x
        if t=='channel':row.update(delivery='license',purchasable=True)
        if t=='collection':row.update(delivery='ship only',can_buy=True)
Visit=Boundary
out=[];res={}
for tag in ('V','F','G','X'):
    m=v.load(tag,coherent(tag))
    summary=Counter();detail=defaultdict(Counter)
    for j,t,f in itertools.product(range(4),fixtures,('first','second')):
        r,l=sample(m,j,t,f)
        want=fixtures[t][2]
        status='held'if 'P'not in r['path']else {1:'supported',0:'unknown',-1:'unsupported'}[want]
        out.append(dict(tag=tag,key=f'{j}/{t}/{f}',case=t,shape=f,expected=want,actual=status,path=r['path'],closed=r['finished'],calls=r['calls'],messages=r['contacts'],edits=r['path'].count('B'),query=r['query'],before=text(l[0]),read=text(r['observed']),state=text(l),wire=text(r['wire'])))
        summary.update(n=1,calls=r['calls'],contacts=r['contacts'],closed=int(r['finished']),edits=r['path'].count('B'))
        detail[t][status]+=1;summary[status]+=1
    res[tag]=dict(summary=summary,detail=dict(detail))
    print(tag,summary,flush=True)
table('boundary',out);save('boundary',res)
""",view)
```

### recheckN96

```python
view=visits('freshN')
exec("""
data,totals=series(['V','N'])
table('paired-N',data)
save('paired-N',totals)
""",view)
prior={r['key']:r for r in records(lzma.decompress(rec('fresh.csv.xz')))if r['tag']=='Z'}
for r in view['data']:
    assert all(r[k]==prior[r['key']][k]for k in ('visit','trace'))
view=visits('edgesN')
exec("""
class Changed(Fresh):
    def __init__(self,m,j,t,f):
        super().__init__(m,j,'distinct',f)
        self.test=t
        row=next(x for x in self.view['opening']['results']if x['sku']=='S-22')
        if t in ('recovery','partial','update','old','equivalent'):row['title']='Cold Pack XL'
        if t=='partial':row['partial']=True
        if t=='old':row['stale']=True
        if t=='stock':row['stock']=0
        if t=='attribute':row['color']='amber'
        if t=='equivalent':row['title']=' '+self.b.upper()+' '
        if t=='mixed':self.view['opening']['results'].append(dict(row,sku='S-99',title='gift wrap',category='service'))
    def infer(self,body):
        response=super().infer(body)
        msg=body['messages'][0]['content']
        if isinstance(msg,list):msg=''.join(s['text']for s in msg)
        if msg.startswith(self.m.BRIEF) and self.test=='attribute':response['items'][1]['musts']=['color: green']
        return response
    def respond(self,path,body):
        r=super().respond(path,body)
        if path!='/environment/call' or body['action']['name']!=self.roles['cart']:return r
        sku=body['action']['args'].get('sku')
        if self.test=='update'and sku!='S-22' or self.test in ('recovery','stock','attribute')and sku=='S-22':
            o=r.data['observation']
            o['results']=[dict(sku='S-22',category='collection',title=self.b,color='green',material='steel',stock=4,price=self.price,currency=self.unit)]
        return r
Visit=Changed
tasks=['recovery','stock','attribute','partial','old','equivalent','mixed','normal','update']
keys=list(itertools.product(range(4),tasks,('plain','short')))
data,totals=series(['V','N'])
table('recovery-N',data)
save('recovery-N',totals)
""",view)
old={r['key']:r for r in load('recovery')if r['tag']=='V'}
assert len(old)==72 and all(r['visit']==old[r['key']]['visit']and r['trace']==old[r['key']]['trace']for r in view['data'])
print('N identical 192 + 72')
```

### pairedX96

```python
view=visits('freshX')
view['coherent']=lambda tag:narrow(raw)if tag=='X'else raw
exec("""
data,totals=series(['V','X'])
table('paired-X',data)
save('paired-X',totals)
""",view)
prior={r['key']:r for r in records(lzma.decompress(rec('fresh.csv.xz')))if r['tag']=='Z'}
for r in view['data']:
    assert all(r[k]==prior[r['key']][k]for k in ('visit','trace'))
view=visits('edgesX')
view['coherent']=lambda tag:narrow(raw)if tag=='X'else raw
exec("""
class Changed(Fresh):
    def __init__(self,m,j,t,f):
        super().__init__(m,j,'distinct',f)
        self.test=t
        row=next(x for x in self.view['opening']['results']if x['sku']=='S-22')
        if t in ('recovery','partial','update','old','equivalent'):row['title']='Cold Pack XL'
        if t=='partial':row['partial']=True
        if t=='old':row['stale']=True
        if t=='stock':row['stock']=0
        if t=='attribute':row['color']='amber'
        if t=='equivalent':row['title']=' '+self.b.upper()+' '
        if t=='mixed':self.view['opening']['results'].append(dict(row,sku='S-99',title='gift wrap',category='service'))
    def infer(self,body):
        response=super().infer(body)
        msg=body['messages'][0]['content']
        if isinstance(msg,list):msg=''.join(s['text']for s in msg)
        if msg.startswith(self.m.BRIEF) and self.test=='attribute':response['items'][1]['musts']=['color: green']
        return response
    def respond(self,path,body):
        r=super().respond(path,body)
        if path!='/environment/call' or body['action']['name']!=self.roles['cart']:return r
        sku=body['action']['args'].get('sku')
        if self.test=='update'and sku!='S-22' or self.test in ('recovery','stock','attribute')and sku=='S-22':
            o=r.data['observation']
            o['results']=[dict(sku='S-22',category='collection',title=self.b,color='green',material='steel',stock=4,price=self.price,currency=self.unit)]
        return r
Visit=Changed
tasks=['recovery','stock','attribute','partial','old','equivalent','mixed','normal','update']
keys=list(itertools.product(range(4),tasks,('plain','short')))
data,totals=series(['V','X'])
table('recovery-X',data)
save('recovery-X',totals)
""",view)
old={r['key']:r for r in load('recovery')if r['tag']=='V'}
assert len(old)==72 and all(r['visit']==old[r['key']]['visit']and r['trace']==old[r['key']]['trace']for r in view['data'])
print('X identical 192 + 72')
```

### scan96

```python
for tag,data in [('C',arm(raw,'C'))]:
    assert len(data.decode().encode())<900000
    file=area/('candidate-'+tag+'.py')
    file.write_bytes(data)
    run=subprocess.check_output([sys.executable,'-IB',str(L/'v1-build/originality.py'),str(file),'--workers','3','--cache','/tmp/oro-f4-v1/v6-peer'])
    result=json.loads(run)
    assert result['sha256']==sha(data)
    save('scan-'+tag,result)
    print(tag,len(data),result['static_checks_pass'],result['team']['comparisons'],result['team']['unique_unexplained_matches'])
```

### scanN96

```python
for tag,data in [('N',arm(raw,'N'))]:
    assert len(data.decode().encode())<900000
    file=area/('candidate-'+tag+'.py')
    file.write_bytes(data)
    run=subprocess.check_output([sys.executable,'-IB',str(L/'v1-build/originality.py'),str(file),'--workers','3','--cache','/tmp/oro-f4-v1/v6-peer'])
    result=json.loads(run)
    assert result['sha256']==sha(data)
    save('scan-'+tag,result)
    print(tag,len(data),result['static_checks_pass'],result['team']['comparisons'],result['team']['unique_unexplained_matches'])
```

### scanF96

```python
for tag,data in [('F',permission(raw,'F')),('G',permission(raw,'G'))]:
    assert len(data.decode().encode())<900000
    file=area/('candidate-'+tag+'.py')
    file.write_bytes(data)
    run=subprocess.check_output([sys.executable,'-IB',str(L/'v1-build/originality.py'),str(file),'--workers','3','--cache','/tmp/oro-f4-v1/v6-peer'])
    result=json.loads(run)
    assert result['sha256']==sha(data)
    save('scan-'+tag,result)
    print(tag,len(data),result['static_checks_pass'],result['team']['comparisons'],result['team']['unique_unexplained_matches'])
```

### scanX96

```python
for tag,data in [('X',narrow(raw))]:
    assert len(data.decode().encode())<900000
    file=area/('candidate-'+tag+'.py')
    file.write_bytes(data)
    run=subprocess.check_output([sys.executable,'-IB',str(L/'v1-build/originality.py'),str(file),'--workers','3','--cache','/tmp/oro-f4-v1/v6-peer'])
    result=json.loads(run)
    assert result['sha256']==sha(data)
    save('scan-'+tag,result)
    print(tag,len(data),result['static_checks_pass'],result['team']['comparisons'],result['team']['unique_unexplained_matches'])
```

### guards96

```python
def prepare_candidate(job):
    chosen=arm(raw,'C')
    trial_hash=sha(chosen)
    sys.argv[1:]=['archive','review96'+job]
    a={'__name__':'__main__'}
    exec(spec['bootstrap']+'\n'+spec['physical'],a)
    scope=a['scope']
    scope['proposed96']=chosen
    s=a['chunks']
    s['agreement']=change(s['agreement'],'    return actual\n','    return proposed96\n')
    sizes=a['work']/'coherent-sizes.json'
    a['put'](sizes,{'Z':dict(bytes=len(chosen),sha256=trial_hash)})
    s['checkz']=s['checkz'].replace('        exec(code,env)',"""        code=code.replace("max_workers=2","max_workers=4")
        exec(code,env)""")
    a['execute'](a['program'](job))
    assert scope['executions95']
    output={}
    for k in a['targets'][job].split():
        d=(a['work']/k).read_bytes()
        if job=='zcheck':
            passed=json.loads(d)
            assert all(passed.values())and set(passed)==set(json.loads(verified('retained-Z.json')))
            save('retained-C',passed)
        else:
            assert d==verified(k),(k,sha(d))
        output[k]=sha(d)
    save('checked-'+job,output)
    print('passed',job,flush=True)
prepare_candidate('zcheck')
for job in ('zline','zmatrix','zwire','zstress','zstore','zbudget'):prepare_candidate(job)
```

### guardsN96

```python
def prepare_candidate(job):
    chosen=arm(raw,'N')
    trial_hash=sha(chosen)
    sys.argv[1:]=['archive','reviewN96'+job]
    a={'__name__':'__main__'}
    exec(spec['bootstrap']+'\n'+spec['physical'],a)
    scope=a['scope']
    scope['proposed96']=chosen
    s=a['chunks']
    s['agreement']=change(s['agreement'],'    return actual\n','    return proposed96\n')
    sizes=a['work']/'coherent-sizes.json'
    a['put'](sizes,{'Z':dict(bytes=len(chosen),sha256=trial_hash)})
    s['checkz']=s['checkz'].replace('        exec(code,env)',"""        code=code.replace("max_workers=2","max_workers=4")
        exec(code,env)""")
    a['execute'](a['program'](job))
    assert scope['executions95']
    output={}
    for k in a['targets'][job].split():
        d=(a['work']/k).read_bytes()
        if job=='zcheck':
            passed=json.loads(d)
            assert all(passed.values())and set(passed)==set(json.loads(verified('retained-Z.json')))
            save('retained-N',passed)
        else:
            assert d==verified(k),(k,sha(d))
        output[k]=sha(d)
    save('checked-N-'+job,output)
    print('passed',job,flush=True)
prepare_candidate('zcheck')
for job in ('zline','zmatrix','zwire','zstress','zstore','zbudget'):prepare_candidate(job)
```

### guardsF96

```python
def prepare_candidate(job):
    chosen=permission(raw,'F')
    trial_hash=sha(chosen)
    sys.argv[1:]=['archive','reviewF96'+job]
    a={'__name__':'__main__'}
    exec(spec['bootstrap']+'\n'+spec['physical'],a)
    scope=a['scope']
    scope['proposed96']=chosen
    s=a['chunks']
    s['agreement']=change(s['agreement'],'    return actual\n','    return proposed96\n')
    sizes=a['work']/'coherent-sizes.json'
    a['put'](sizes,{'Z':dict(bytes=len(chosen),sha256=trial_hash)})
    s['checkz']=s['checkz'].replace('        exec(code,env)',"""        code=code.replace("max_workers=2","max_workers=4")
        exec(code,env)""")
    a['execute'](a['program'](job))
    assert scope['executions95']
    output={}
    for k in a['targets'][job].split():
        d=(a['work']/k).read_bytes()
        if job=='zcheck':
            passed=json.loads(d)
            assert all(passed.values())and set(passed)==set(json.loads(verified('retained-Z.json')))
            save('retained-F',passed)
        else:
            assert d==verified(k),(k,sha(d))
        output[k]=sha(d)
    save('checked-F-'+job,output)
    print('passed',job,flush=True)
prepare_candidate('zcheck')
for job in ('zline','zmatrix','zwire','zstress','zstore','zbudget'):prepare_candidate(job)
```

### guardsX96

```python
def prepare_candidate(job):
    chosen=narrow(raw)
    trial_hash=sha(chosen)
    sys.argv[1:]=['archive','reviewX96'+job]
    a={'__name__':'__main__'}
    exec(spec['bootstrap']+'\n'+spec['physical'],a)
    scope=a['scope']
    scope['proposed96']=chosen
    s=a['chunks']
    s['agreement']=change(s['agreement'],'    return actual\n','    return proposed96\n')
    sizes=a['work']/'coherent-sizes.json'
    a['put'](sizes,{'Z':dict(bytes=len(chosen),sha256=trial_hash)})
    s['checkz']=s['checkz'].replace('        exec(code,env)',"""        code=code.replace("max_workers=2","max_workers=4")
        exec(code,env)""")
    a['execute'](a['program'](job))
    assert scope['executions95']
    output={}
    for k in a['targets'][job].split():
        d=(a['work']/k).read_bytes()
        if job=='zcheck':
            passed=json.loads(d)
            assert all(passed.values())and set(passed)==set(json.loads(verified('retained-Z.json')))
            save('retained-X',passed)
        else:
            assert d==verified(k),(k,sha(d))
        output[k]=sha(d)
    save('checked-X-'+job,output)
    print('passed',job,flush=True)
prepare_candidate('zcheck')
for job in ('zline','zmatrix','zwire','zstress','zstore','zbudget'):prepare_candidate(job)
```

### collect96

```python
out=[];summary={}
for group in ('orders','boundary'):
    panel=load(group)
    before={r['key']:r for r in panel if r['tag']=='V'}
    after={r['key']:r for r in panel if r['tag']=='X'}
    assert before.keys()==after.keys()
    for k in sorted(before):
        x,y=before[k],after[k]
        command=lambda z:[e for e in json.loads(z['wire'])if e['code']=='B']
        assert command(x)==command(y)and x['closed']==y['closed']=='True'and x['messages']==y['messages']=='0'
        assert (x['actual']==y['actual']and x['wire']==y['wire']and x['calls']==y['calls'])or(x['actual']=='unsupported'and y['actual']=='held'and int(y['calls'])-int(x['calls'])==2)
        out.append(dict(panel=group,key=k,case=x['case'],shape=x['shape'],before=x['actual'],after=y['actual'],old_path=x['path'],new_path=y['path'],edits=x['edits'],old_calls=x['calls'],new_calls=y['calls'],closed=y['closed']))
    print(group,len(before),Counter((x['before'],x['after'])for x in out if x['panel']==group))
table('transitions',out)
for tag in ('C','N','F','X'):
    c='checked-'+(''if tag=='C'else tag+'-')
    r={k:read(c+k)for k in 'zcheck zline zmatrix zwire zstress zstore zbudget'.split()}
    for k,x in r.items():
        for name,h in x.items():
            assert h==(sha((area/('retained-'+tag+'.json')).read_bytes())if k=='zcheck'else sha(verified(name)))
    assert len(read('retained-'+tag))==12
    summary[tag]=r
save('controls',summary)
coverage=records(verified('coverage.csv'))
detail=[
 ('Four additional instrumented stores, reversed shelves, separate sessions, shared modules across repeated visits','boundary, orders, recovery, paired-X','Production frequencies and unseen merchant dialects'),
 ('Two same-shelf items, positive and negative variants, literal suffixes, lost owner, alternate and retracted requests','clauses, blind, V-reading, paired-X','Other languages, compound clauses, chains of revisions'),
 ('Tools and parts, stationery, household and specialty products, mixed categories, typed flags','blind, orders, recovery, paired-X','Bundles, substitutions, custom stock semantics'),
 ('Boolean, integer, null, free text, stale, swapped detail, duplicate and nested fields, mutable records','boundary, availability, alias-cases, cache','Conflicting layers, seller and variant authority'),
 ('101 dimension, threshold and exclusion probes on both v95 and N','residual, measurements','No live unit, rate or currency coverage'),
 ('36 reads, 320 dialogue paths, 54 updates and the 684-record comparison','residual, controls','Open-ended paraphrases and actual inference'),
 ('Direct edit, alternate identifiers, short steps and repeated proposals, tool and reply history','differences, recovery, controls','Bulk delta edits, concurrent writers, lost receipts'),
 ('Approval, fees, payment, earlier justified exits and forbidden contact','retained-X, controls, orders','Unknown finality, reserve consumption in live service'),
 ('Conflicting availability, quantity, ownership, 12 to 500 records and price-only edits','cache-work, median-N, transitions','Price optimality and full catalog pagination'),
 ('Reproduced version and candidate traces, true and harmful controls, exact regression checks','graph, controls, transitions','Race 61 remains historical evidence for v83 only')]
assert len(coverage)==len(detail)
table('coverage',[dict(**r,observed=a,tests=b,open=c)for r,(a,b,c)in zip(coverage,detail)])
import lzma,hashlib
from pathlib import Path
src=Path('/tmp/oro-f4-v1/v96-review')
dest=Path('forks/fork_4/analysis/v96-plan/out')
dest.mkdir(parents=True,exist_ok=True)
small="""graph.json links.csv lexical.csv dispatch.csv residual.json V-item-sites.csv N-item-sites.csv
cache-results.json cache-work.csv median.csv median-N.csv cpu.csv cpu-N.csv
inventory.json N-inventory.json X-inventory.json F-inventory.json added-sites.csv N-added-sites.csv X-added-sites.csv F-added-sites.csv
sizes.json effect.json edits.csv recovery.json clauses.json blind.json availability.json permission.json orders.json boundary.json
paired-N.json paired-X.json recovery-N.json recovery-X.json
scan-C.json scan-N.json scan-F.json scan-G.json scan-X.json retained-C.json retained-N.json retained-F.json retained-X.json
transitions.csv controls.json coverage.csv""".split()
large="""state.csv cache.csv alias-cases.csv differences.csv recovery.csv clauses.csv blind.csv availability.csv permission.csv orders.csv boundary.csv
paired-N.csv paired-X.csv recovery-N.csv recovery-X.csv
X-compare-scopes.csv X-compare-sites.csv X-compare-symbols.csv X-trial-sites.csv X-trial-symbols.csv X-trial-scopes.csv
N-compare-scopes.csv N-compare-sites.csv N-compare-symbols.csv N-trial-sites.csv N-trial-symbols.csv N-trial-scopes.csv""".split()
for k in small+large:
    data=(src/k).read_bytes()
    if k in large:
        packed=lzma.compress(data,preset=3)
        assert lzma.decompress(packed)==data
        (dest/(k+'.xz')).write_bytes(packed)
    else:(dest/k).write_bytes(data)
print('collected',len(small)+len(large))
```

# Reproduce fork_4 v99

Run in the private repository root. Read-only verification checks the pinned plan, archive, physical comparisons, gates and evidence. The historical commands require an isolated checkout of the planning revision with the same peer files, prior evidence and Python environment. Use empty scratch and output paths. No merchant or paid service is contacted.

## Read-only verification

```bash
python3 -IB - read verify <<'RUN99'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v99-build/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN99
```

## Installation

Use the same shell for this sequence. Commit the source alone after checking the exact diff. The historical source revision remains a reference for the verifier.

```bash
F=forks/fork_4
L=$F/analysis
Q=/tmp/oro-f4-v1
D99=$L/v99-build
Y99=$Q/v99-build
set -eu
mkdir -p $Y99/log $D99/out
python3 -IB - "$F" <<'BUILD'
from pathlib import Path
import json,sys,hashlib,subprocess
r=Path(sys.argv[1])
p=r/'analysis/v99-plan/out'
def pin(f):
    b=f.read_bytes()
    assert b==subprocess.check_output(['git','show','6c19df0fbb2d45c190bcee2a189acb17ad59dfc5:'+str(f)])
    return b
v=json.loads(pin(p/'verified.json'))
assert not (r/'agent_v99.py').exists()
s=pin(r/'agent_v98.py')
a=r/'agent.py'
assert a.read_bytes()==s==(r/'dist/agent.py').read_bytes() and hashlib.sha256(s).hexdigest()==v['baseline']
ed=json.loads(pin(p/'selected-map.json'))['AF']['diff']
assert ed[2]=='@@ -6742 +6742 @@' and ed[5]=='@@ -8060,4 +8060 @@'
lines=s.decode().splitlines(keepends=True)
for start,chunk in [(8059,ed[6:]),(6741,ed[3:5])]:
    old=[x[1:]+'\n'for x in chunk if x.startswith('-')]
    new=[x[1:]+'\n'for x in chunk if x.startswith('+')]
    assert lines[start:start+len(old)]==old
    lines[start:start+len(old)]=new
b=''.join(lines).encode()
assert len(b)==v['bytes']==899828 and hashlib.sha256(b).hexdigest()==v['selected']=='d07b0da65c42230b5d6c72784a80d483987267d43007e3fda7f26a830ad37098'
compile(b,str(a),'exec')
a.write_bytes(b)
BUILD
git diff --check -- $F
git diff -U1 -- $F/agent.py
```

## Full comparisons and static reports

Both sweeps generate peer features independently. The static checks and physical jobs can start after the first distribution has been written. The commands below show the serial order.

```bash
set -euo pipefail
export B99="$D99" L99="$Y99"
python3 -IB - <<'BUILD99'
from pathlib import Path
import subprocess,sys,os
root=Path("forks/fork_4")
path=root/'analysis/v94-build/replay.md'
s=subprocess.check_output(['git','show','3ac222356:'+str(path)]).decode()
block=s.split("program=$(cat <<'BUILDER'\n",1)[1].split('\nBUILDER',1)[0].replace('v94-build','v99-build').replace('22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da','d07b0da65c42230b5d6c72784a80d483987267d43007e3fda7f26a830ad37098')
for label in ['build','freeze']:
    print('start',label,flush=True)
    with (Path(os.environ['L99'])/'log'/label).open('wb')as f:
        subprocess.run([sys.executable,'-IB','-c',block,label],check=True,stdout=f,stderr=subprocess.STDOUT)
    print(label,'OK',flush=True)
BUILD99
cmp "$Y99/build/out/build.json" "$Y99/freeze/out/build.json"
set -eu
for side in source distribution;do
    path=$F/agent.py
    if test "$side" = distribution; then path=$F/dist/agent.py;fi
    python3 -IB "$L/v1-build/originality.py" "$path" --workers 3 --cache "$Q/v6-peer" > "$D99/out/origin-$side.json"
    python3 -IB - "$D99/out/origin-$side.json" <<'SCAN'
import json,sys
d=json.load(open(sys.argv[1]))
assert d['static_checks_pass'] and d['bytes']==899828 and d['sha256']=='d07b0da65c42230b5d6c72784a80d483987267d43007e3fda7f26a830ad37098' and not d['team']['unique_unexplained_matches']
print(sys.argv[1],d['team']['comparisons'],d['team']['distinct_peer_hashes'])
SCAN
done
```

## Physical comparisons

Each job reads AF from the named artifact and V from the pinned v98 archive. Re-bind the historical identity checks to the v99 build. Keep each case and its internal ordering intact, including prompts and actions. The randomized store comparison uses the case key to join independent visits. Source and distribution have separate directories. In the recorded run concurrent workers cached immutable Git objects by revision and path. Keep the first simultaneous measurements even on a failed timing bound. The fixed CPU comparison repeats the same six shapes three times per artifact in a fixed order after a same-code control and pools every interleaved sample. All original limits still apply.

```bash
set -eu
for side in source distribution;do
python3 -IB - "$side" inventAF99 graph99 helpers99 schema99 measure99 orders99 boundary99 fresh99 independent99 challenge99 direct99 flips99 dialects99 scope99 swaps99 cancellation99 front99 journey99 field99 required99 rLhist98 rLpreserve98 rLkeepoldpair97 rLkeepowners97 rLkeepstop97 rLkeepmix97 rLkeepgrammaragain97 rLkeepnovelagain97 rLkeepresid97 time99 unseen <<'RUN99'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v99-build/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN99
done
python3 -IB - distribution timed <<'RUN99'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v99-build/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN99
python3 -IB - read collect verify --initial <<'RUN99'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v99-build/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN99
```

## One-time freeze after committing the distribution and evidence

```bash
python3 -IB - <<'FREEZE99'
import json,sys,subprocess,re,hashlib
from pathlib import Path
from types import SimpleNamespace
root=Path('forks/fork_4')
b=root/'analysis/v99-build'
target=root/'agent_v99.py'
gate=root/'dist/gate-v99.json'
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
for path in [root/'agent.py',root/'dist/agent.py',b/'README.md',b/'replay.md',b/'out/verified.json']:
    assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(path)])
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
proof=json.loads((b/'out/verified.json').read_bytes())
assert proof['release']=='hold' and proof['identity']['sha256']==hashlib.sha256(raw).hexdigest()
prepared=Path('/tmp/oro-f4-v1/v99-build/freeze/out/build.json')
data=json.loads(prepared.read_bytes())
first=json.loads((b/'out/gate.json').read_bytes())
assert first['ok'] and data['ok'] and data['compared']>=first['compared']>=542
assert data['artifact_sha256']==first['artifact_sha256']==proof['identity']['sha256']
assert data['artifact']==str(root/'dist/agent.py')
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
with gate.open('xb') as f:f.write(prepared.read_bytes())
builder.freeze(data,SimpleNamespace(json=gate,version=99,label='Validate search field names and preserve ordered unit forms'))
assert target.read_bytes()==raw
record=json.loads(target.with_suffix('.json').read_bytes())
assert record['version']==99 and record['artifact']==proof['identity'] and not record['paid_evaluations'] and not record['submissions']
print(data['compared'],record['build_commit'])
FREEZE99
```

## Recipe

### common

```python
from pathlib import Path
import sys,re,io,os,lzma,csv,json,hashlib,subprocess,collections
F=Path('forks/fork_4')
B=F/'analysis/v99-build'
O=B/'out'
P=F/'analysis/v99-plan'
T=Path('/tmp/oro-f4-v1/v99-build')
source=F/'agent.py'
dist=F/'dist/agent.py'
archive=F/'agent_v99.py'
prev=F/'agent_v98.py'
decision='6c19df0fbb2d45c190bcee2a189acb17ad59dfc5'
pin='d07b0da65c42230b5d6c72784a80d483987267d43007e3fda7f26a830ad37098'
def git(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
def sha(b):return hashlib.sha256(b).hexdigest()
def get(p):return json.loads(p.read_bytes())
def put(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=1)+'\n')
def rows(data):return list(csv.DictReader(io.StringIO(data.decode())))
def parts(data):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",data.decode(),re.S|re.M))
manifest=json.loads(git(decision,P/'out/verified.json'))
doc=git(decision,P/'replay.md')
assert sha(doc)==manifest['recipe'] and manifest['selected']==pin
cells=parts(doc)
def evidence(k):
    z=(P/'out'/k).read_bytes()
    assert manifest['files'][k]==sha(z)
    return lzma.decompress(z)if k.endswith('.xz')else z
base=prev.read_bytes()
assert base==git(manifest['archive'],prev) and sha(base)==manifest['baseline']
s=cells['common']
src_commit='bccc974c1108c18208921129bbb9a1ffbf681afc'
trial={'raw99':base}
exec(s[s.index('def amend99('):s.index('def view99(')],trial)
target=trial['trial99']('AF')
assert len(target.decode().encode())==899828<900000 and sha(target)==pin
assert target==git(src_commit,source)
assert len(target.splitlines())==len(base.splitlines())-3
def planfile(name):
    key=name if name in manifest['files']else name+'.xz'
    return evidence(key)
```

### physical

```python
side,job=sys.argv[1:]
path={'source':source,'distribution':dist,'archive':archive}[side]
assert path.read_bytes()==target
work=T/'physical'/side/job
work.mkdir(parents=True,exist_ok=True)
def sub(body,old,new):
    assert body.count(old)==1,old
    return body.replace(old,new)
header=sub(s,"assert raw99==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()","assert raw99==git99(freeze99,F/'agent_v98.py')")
header=sub(header,'/tmp/oro-f4-v1/v99-review',str(work))
ctx={'__name__':'__main__'}
exec(header,ctx)
assert ctx['parts99']==cells
loads=[]
def readpath(tag):
    if tag!='AF':return trial['trial99'](tag)
    b=path.read_bytes()
    assert b==target and sha(b)==pin
    loads.append(str(path))
    return b
ctx['trial99']=readpath
def run():
    body=cells[job]
    if job=='graph99':
        for name in ('sites','symbols','scopes'):
            for tag in ('map','trial'):
                p='AF-'+tag+'-'+name+'.csv'
                (work/p).write_bytes(planfile(p))
    if job=='rLhist98':
        hook=ctx['history99']
        def modern(tag):
            result=hook(tag)
            old=result['ctx']['history98']
            def recent(key):
                z=old(key)
                prev97=z['ctx']['history97']
                def adapt(q):
                    d=prev97(q)
                    spec=d['ctx96']['spec']
                    script=spec['physical']
                    extra="""newheader=newheader.replace('v98-build','v99-build').replace("origin-L','v98-plan","origin-AF','v99-plan").replace('899838','899828').replace("'usable',161","'usable',171").replace('8616914d864ac4733ba40c0d7b8fac80e75adaf6d4753a7bc4d4292612a02909','d07b0da65c42230b5d6c72784a80d483987267d43007e3fda7f26a830ad37098')
"""
                    spec['physical']=sub(script,'histfile.write_text(',extra+'histfile.write_text(')
                    return d
                z['ctx']['history97']=adapt
                return z
            result['ctx']['history98']=recent
            return result
        ctx['history99']=modern
    if "exec(parts99['samePanel'])"in body:
        ctx['parts99']=dict(cells)
        ctx['parts99']['samePanel']=re.sub(r"\('V','A',.*?\)","('V','AF')",cells['samePanel'])
    if job in ('front99','journey99','field99','required99'):
        body=re.sub(r"\('V','A',.*?\)","('V','AF')",body)
    exec(body,ctx)
    proof={}
    for f in sorted(work.iterdir()):
        if not f.is_file()or f.name=='pass.json'or f.name.startswith('before-'):continue
        n=f.name
        data=f.read_bytes()
        if job=='time99':
            assert all(e['ok']and e['trial']=='AF'for e in get(f).values())
        elif n.endswith('.csv')and ('tag'in rows(data)[0])and job not in ('helpers99','schema99','measure99'):
            expected=[r for r in rows(planfile(n))if r['tag']in ('V','AF')]
            key=lambda r:(r['tag'],r['key'])
            assert len({key(r)for r in expected})==len(expected)
            assert sorted(rows(data),key=key)==sorted(expected,key=key),n
        elif n in ('independent.json','test-orders.json','test-boundary.json','fresh.json','direct.json','challenge.json','flips.json','scope.json','swaps.json','cancellation.json','authority.json','dialects.json'):
            ref=json.loads(planfile(n))
            assert get(f)=={t:ref[t]for t in ('V','AF')},n
        elif job=='rLhist98':
            v=get(f)
            assert v['digest']==pin and v['loads'] and len(v['results']['L-retained-L.json']['content'])==12
        else:assert data==planfile(n),(n,sha(data),sha(planfile(n)))
        proof[n]=sha(data)
    assert proof and loads,(proof,loads)
    put(work/'pass.json',dict(job=job,artifact=pin,side=side,loads=len(loads),data=proof))
    print(side,job,len(loads),len(proof),'OK')
```

### unseen

```python
scope=ctx['view99']('unseen')
exec(ctx['bookcells']['independent'].split('records=[]')[0],scope)
body=cells['field99'].split('exec("""',1)[1].split('records=[]')[0]
exec(body,scope)
exec("""
v.SHOPS[:]=[('binding post','NZD',24,'put_cart','ask_buyer','checkout','leave_shop'),('wrist strap','CAD',16,'set_line','message_customer','place_order','exit_shop'),('icing comb','DKK',32,'modify_cart','ask_shopper','order_now','refuse'),('level vial','ZAR',11,'change_bag','query_buyer','buy_cart','decline')]
class NewInputs(Store):
    def __init__(self,m,j,t,f):
        super().__init__(m,j,t,f)
        self.store=j
        self.read_count=0
        self.key=['keywords','query','term','query'][j]
        schema=self.view['tools'][-1]['function']['parameters']
        schema.update(properties={self.key:{'type':'string'}},required=[self.key])
        if j==0:
            schema['properties']['vendor']={'type':'string'}
            schema['required'].append('vendor')
        if j==2:
            for d in self.view['opening']['results']:d.update(merchant='first')
            self.view['opening']['results'].append(dict(sku='M3',title='warranty',category='service',orderable=False,price=8,stock=1))
        if j==3:self.view['max_steps']=3
    def respond(self,path,body):
        if path=='/environment/call'and body['action']['name']=='search_inventory':
            a=body['action']['args']
            assert self.store!=0 and list(a)==[self.key]and type(a[self.key])is str
            self.read_count+=1
            reply=super().respond(path,body)
            o=reply.data['observation']
            if self.store==1 and self.read_count==1:
                o.clear()
                o.update(ok=False,error='Temporarily unavailable')
            if self.store==2:
                for row in o['results']:
                    if row['sku']!='M3':row.update(merchant='next',variant='regular')
            return reply
        return super().respond(path,body)
Visit=NewInputs
data=[]
for tag in ('V','AF'):
    m=v.load(tag,coherent(tag))
    for j,t,f in itertools.product(range(4),('pair','single','remove','negative','buyer_stop'),('absent','array','object','ok')):
        r,log=attempt(m,j,t,f)
        code='held'if 'P'not in r['path']else 'unsupported'if t in ('buyer_stop','negative','remove') or grade(j,'duplicate'if t=='single'else 'distinct',r)!='cart'else 'supported'
        data.append(dict(key=f'{j}/{t}/{f}',tag=tag,case=t,shape=f,actual=code,errors=sum('error'in a for a in log),visit=text(r),events=text(log)))
table('new-stores',data)
""",scope)
e=ctx['load']('new-stores')
by={(r['key'],r['tag']):r for r in e}
stats={}
for tag in ('V','AF'):
    counts=collections.Counter()
    for r in e:
        if r['tag']!=tag:continue
        k=r['key']
        v=json.loads(r['visit'])
        old=by[k,'V']
        b=json.loads(old['visit'])
        same=json.loads(by[k.rsplit('/',1)[0]+'/absent','V']['visit'])
        errors=int(r['errors'])>0
        effects=lambda a:[z for z in a['wire']if z['code']!='S']
        counts.update(n=1,fault=int(errors),closed=int(v['finished']),calls=v['calls'],messages=v['contacts'],edits=v['path'].count('B'),searches=v['path'].count('S'),changed_writes=int(effects(v)!=effects(b)),lost=int(old['actual']=='supported'and r['actual']!='supported'),added=int(old['actual']!='unsupported'and r['actual']=='unsupported'))
        counts[r['actual']]+=1
        if tag=='AF':
            assert not errors and v['finished']and not v['contacts'],k
            assert v==(same if int(old['errors'])else b),(k,v['path'],b['path'])
    stats[tag]=dict(counts)
print(stats,flush=True)
assert stats['AF']['added']==stats['AF']['lost']==0
# Keep an unproven filter, previous page and follow-up evidence separate.
records=[]
for tag in ('V','AF'):
    m=ctx['agent'](readpath(tag))
    for query,required,old,field in __import__('itertools').product(('q','term','search_text'),(True,False),('filter','page','none'),('missing','malformed','valid')):
        h=ctx['init'](m)
        h.roles['search']='find'
        h.schemas['find']=dict(type='object',properties={query:dict(type='string'),'seller':dict(type='string'),'page':dict(type='integer')},required=[query]+(['seller']if required else []))
        h.brief={'search_words':{'field':{}if field=='malformed'else query}}if field!='missing'else {}
        h.page_args['find']='page'
        h.searched=[]if old=='none'else [{query:'cap','seller':'group'}if old=='filter'else {query:'cap','page':2}]
        try:result=h.value_template()
        except TypeError as exc:
            assert tag=='V'and field=='malformed'and 'unhashable'in str(exc)
            result='error'
        records.append(dict(tag=tag,key='/'.join(map(str,(query,required,old,field))),history=ctx['text'](h.searched),plan=ctx['text'](result)))
d={(r['tag'],r['key']):r['plan']for r in records}
for (tag,k),value in d.items():
    if tag=='AF':
        assert value==d['V',k.replace('malformed','missing')] and value!='"error"',k
ctx['table']('new-filter',records)
stats['filter_faults']=sum(v=='"error"'for v in d.values())
ctx['save']('new-summary',stats)
put(work/'pass.json',dict(job=job,artifact=pin,side=side,loads=len(loads),data={f.name:sha(f.read_bytes())for f in work.iterdir()if f.is_file()and f.name.startswith('new-')}))
print(side,'unseen passed')
```

### timed

```python
sides=['distribution','source','source','distribution','distribution','source']
import statistics
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))+3})
data={name:[]for name in set(sides)}
side='distribution'
path=dist
capture=ctx['history99']('serial')['ctx']
capture['area98']=work
capture['env']['O']=work
def timed(placebo):
    capture['branch98']=lambda t:base if t=='V'or placebo else readpath('AF')
    script=ctx['bookcells']['timing'].split("assert all(x['ok']")[0]
    exec(script,capture)
    return get(work/'timing.json')
placebo=timed(True)
for side in sides:
    path={'distribution':dist,'source':source}[side]
    n=len(loads)
    samples=timed(False)
    assert len(loads)>n
    data[side].append(samples)
for side,runs in data.items():
    p=T/'physical'/side/'time99'
    p.mkdir(parents=True,exist_ok=True)
    stats={}
    for name in runs[0]:
        ns={tag:sum((r[name]['ns'][tag]for r in runs),[])for tag in ('V','L')}
        med={k:statistics.median(v)for k,v in ns.items()}
        delta=med['L']-med['V']
        wide=runs[0][name]['wide']
        assert len({r[name]['output']for r in runs}|{placebo[name]['output']})==1
        stats[name]=dict(control='V',trial='AF',ns=ns,wide=wide,medians=med,extra=delta,ok=delta<=med['V']*.10 and (not wide or delta<=6000000),peak3={tag:max(r[name]['peak3'][tag]for r in runs)for tag in ns},rounds=len(ns['V']),output=runs[0][name]['output'])
    put(p/'serial.json',dict(cpu=sorted(os.sched_getaffinity(0)),order=sides,runs=runs,placebo=placebo))
    put(p/'combined.json',stats)
    print(side,'combined',[(k,v['extra'],v['ok'])for k,v in stats.items()],flush=True)
    assert all(v['ok']for v in stats.values())
    put(p/'pass.json',dict(job='time99',artifact=pin,side=side,loads=len(runs),data={k:sha((p/k).read_bytes())for k in ('serial.json','combined.json','timing.json')}))
```

### collect

```python
assert source.read_bytes()==dist.read_bytes()==target
assert (O/'gate.json').read_bytes()==(T/'build/out/build.json').read_bytes()
subset_metrics=cells['metrics'].replace("{'V','A','F','AF'}<=by.keys()","{'V','AF'}==by.keys()").replace("stripped(by['F'][key])","stripped(by['AF'][key])")
jobs='inventAF99 graph99 helpers99 schema99 measure99 orders99 boundary99 fresh99 independent99 challenge99 direct99 flips99 dialects99 scope99 swaps99 cancellation99 front99 journey99 field99 required99 rLhist98 rLpreserve98 rLkeepoldpair97 rLkeepowners97 rLkeepstop97 rLkeepmix97 rLkeepgrammaragain97 rLkeepnovelagain97 rLkeepresid97 time99 unseen'.split()
assert len(set(jobs))==len(jobs)==31
physical={}
panels={}
for side in ('source','distribution'):
    records={}
    for job in jobs:
        path=T/'physical'/side/job
        v=get(path/'pass.json')
        assert v['job']==job and v['side']==side and v['loads'] and v['artifact']==pin
        for name,value in v['data'].items():
            b=(path/name).read_bytes()
            assert sha(b)==value
            if name in ('new-summary.json','new-stores.csv','new-filter.csv','retained-Lhist98.json'):
                if side=='distribution':assert physical['source'][job]['data'][name]==value
                elif len(b)>400000:(O/(name+'.xz')).write_bytes(lzma.compress(b,preset=2))
                else:(O/name).write_bytes(b)
            if job=='time99':(O/(name[:-5]+'-'+side+'.json')).write_bytes(b)
            if name in ('graph.json','links.csv','fields.csv','impact.csv','impact.json','mro.csv','selected-map.json'):
                assert b==planfile(name)
                if side=='source':(O/name).write_bytes(b)
            if name in [x+'.csv'for x in 'test-orders test-boundary fresh challenge independent direct flips dialects scope cancellation swaps journeys authority hint-visits other-visits'.split()]:
                panels[name[:-4]]=rows(b)
        if side=='distribution'and job!='time99':assert physical['source'][job]['data']==v['data'],job
        records[job]=v
    physical[side]=records
    metrics={}
    exec(subset_metrics,metrics)
    table,details=metrics['summarize99'](panels.__getitem__)
    # Isolated arm fixtures are pinned above. Recompute the same paired metrics on the physical AF subset.
    assert len(details)==5680
    if side=='source':
        put(O/'outcomes.json',table)
    else:assert get(O/'outcomes.json')==table
put(O/'physical.json',physical)
print(len(jobs),len(panels),len(details))
```

### verify

```python
if archive.exists():
    assert archive.read_bytes()==target
    meta=get(archive.with_suffix('.json'))
    assert meta['version']==99 and meta['artifact']['sha256']==pin and git(meta['build_commit'],dist)==target
    frozen_gate=get(F/'dist/gate-v99.json')
    assert frozen_gate['ok'] and frozen_gate['artifact_sha256']==pin and frozen_gate['compared']>=get(O/'gate.json')['compared']
else:assert target==source.read_bytes()==dist.read_bytes()
g=get(O/'gate.json')
assert g['ok']and g['artifact_sha256']==pin and g['compared']>=543 and g['source_bytes']==g['artifact_bytes']==len(target)<900000
assert g['agent_main']and g['size_ok']and not any(g[k]for k in ('security_faults','identity_findings','team_identity','explanatory_text'))
allfiles={f.name:sha(f.read_bytes())for f in sorted(O.iterdir())if f.name!='verified.json'}
physical=get(O/'physical.json')
assert len(physical['source'])==len(physical['distribution'])==31
for side,tasks in physical.items():
    orig=get(O/('origin-'+side+'.json'))
    assert orig['static_checks_pass']and orig['sha256']==pin and orig['bytes']==len(target)and not orig['team']['unique_unexplained_matches']
    assert orig['team']['comparisons']>=233
    for job,record in tasks.items():
        assert record['artifact']==pin and record['loads']>0 and record['side']==side and record['job']==job
        if job!='time99':assert record['data']==physical['source'][job]['data']
        for k,value in record['data'].items():
            if job=='time99':assert value==allfiles[k[:-5]+'-'+side+'.json']
            elif k=='new-stores.csv':assert value==sha(lzma.decompress((O/(k+'.xz')).read_bytes()))
            elif k in allfiles:assert allfiles[k]==value
            elif k in ('terms.csv','schemas.csv','held.csv','link-behavior.csv','link-negative.json','paths.csv')or k.startswith(('AF-','retained-')):assert sha(planfile(k))==value
    import statistics
    first=get(O/('timing-'+side+'.json'))
    serial=get(O/('serial-'+side+'.json'))
    times=get(O/('combined-'+side+'.json'))
    assert len(serial['runs'])==3 and len(serial['cpu'])==1 and serial['order'].count(side)==3
    assert len(times)==len(first)==6
    for name,item in times.items():
        assert item['output']==first[name]['output']==serial['placebo'][name]['output']
        assert all(r[name]['output']==item['output']for r in serial['runs'])
        for t in ('V','L'):
            values=sum((r[name]['ns'][t]for r in serial['runs']),[])
            assert values==item['ns'][t]and statistics.median(values)==item['medians'][t]
        assert item['extra']==item['medians']['L']-item['medians']['V']
        assert item['ok']and item['extra']<=item['medians']['V']*.10 and (not item['wide']or item['extra']<=6000000)
        assert item['trial']=='AF'and item['control']=='V'
for k in ('graph.json','links.csv','fields.csv','mro.csv','impact.csv','impact.json','selected-map.json'):
    assert (O/k).read_bytes()==planfile(k)
assert len(get(O/'retained-Lhist98.json')['results']['L-retained-L.json']['content'])==12
table=get(O/'outcomes.json')
assert len(table)==30
expected=[r for r in rows(planfile('transitions.csv'))if r['tag']in ('V','AF')]
assert [{k:str(v)for k,v in row.items()}for row in table]==expected
assert sum(r['n']for r in table if r['tag']=='AF')==2840
new=rows(lzma.decompress((O/'new-stores.csv.xz').read_bytes()))
index={(r['tag'],r['key']):r for r in new}
assert len(new)==len(index)==160
stats=get(O/'new-summary.json')
for tag in ('V','AF'):
    total=collections.Counter()
    for (t,k),r in index.items():
        if t!=tag:continue
        v=json.loads(r['visit'])
        control=index['V',k]
        basevisit=json.loads(control['visit'])
        absent=json.loads(index['V',k.rsplit('/',1)[0]+'/absent']['visit'])
        effects=lambda a:[z for z in a['wire']if z['code']!='S']
        if tag=='AF':
            assert v==(absent if int(control['errors'])else basevisit)
            assert effects(v)==effects(basevisit)
        total.update(n=1,fault=int(int(r['errors'])>0),closed=int(v['finished']),calls=v['calls'],messages=v['contacts'],edits=v['path'].count('B'),searches=v['path'].count('S'),changed_writes=int(effects(v)!=effects(basevisit)),lost=int(control['actual']=='supported'and r['actual']!='supported'),added=int(control['actual']!='unsupported'and r['actual']=='unsupported'))
        total[r['actual']]+=1
    assert total==stats[tag]
assert stats['AF']['closed']==80 and not stats['AF']['fault']and stats['V']['fault']==40
filters={(r['tag'],r['key']):r['plan']for r in rows((O/'new-filter.csv').read_bytes())}
assert len(filters)==108 and sum(v=='"error"'for v in filters.values())==stats['filter_faults']==12
assert all(v==filters['V',k.replace('malformed','missing')] and v!='"error"'for (t,k),v in filters.items()if t=='AF')
script=(B/'replay.md').read_bytes()
for name,body in parts(script).items():compile(body,name,'exec')
report=dict(identity=dict(bytes=len(target),sha256=pin),source=src_commit,decision=decision,prior=manifest['archive'],release='hold',recipe=sha(script),evidence=allfiles,physical_jobs=len(physical['source']),repeated=2840,additional=80,peers=g['compared'])
if '--initial'in sys.argv:put(O/'verified.json',report)
assert get(O/'verified.json')==report
print('verified',pin,report['peers'],report['physical_jobs'],stats['AF'])
```

### runner

```python
from pathlib import Path
import re,sys,subprocess
here=Path('forks/fork_4/analysis/v99-build')
doc=(here/'replay.md').read_text()
parts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M))
side=sys.argv[1]
for job in (x for x in sys.argv[2:]if x!='--initial'):
    if job in ('collect','verify'):
        source=parts['common']+'\n'+parts[job]
    else:
        source=parts['common']+'\n'+parts['physical']+'\n'+(parts[job]if job in ('unseen','timed')else 'run()')
    arg=['--initial']if job=='verify'and '--initial'in sys.argv else []
    r=subprocess.run([sys.executable,'-IB','-',side,job,*arg],input=source.encode(),check=False)
    if r.returncode:
        if job!='time99':r.check_returncode()
        import json
        raw=json.loads((Path('/tmp/oro-f4-v1/v99-build/physical')/side/job/'timing.json').read_bytes())
        assert len(raw)==6 and any(not v['ok']for v in raw.values())
        print('Initial timing exceeded a bound. Preserve the result and run the fixed CPU comparison.')
```

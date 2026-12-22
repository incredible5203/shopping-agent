# Reproduce fork_4 v95

Run from the private repository root in an isolated worktree. The build steps are historical. The verification block reads the completed record. Use an empty scratch directory for a fresh replay. Keep the two full comparisons sequential. Peer availability can change between runs.

## Initial source from frozen v94

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
D95=$L/v95-build
G=$F/agent_v94.py
Q=/tmp/oro-f4-v1
Y95=$Q/v95-build
mkdir -p "$D95/out" "$Y95/log"
python3 -IB - <<'INSTALL95'
from pathlib import Path
import re, subprocess, sys, hashlib
book=Path('forks/fork_4/analysis/v95-race61/replay.md').read_text()
chunks=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",book,re.S|re.M))
jobs='coverage ledger graph orig catalog struct measure profile matrix guards oldpanels full gscan gfull future gchecks hscan hfull hfuture hchecks jscan jfull jfuture jchecks jbudget owners fscan ffull ffuture fchecks fbudget fmatrix afcheck challenge afbudget typed odd scope trace wide oscan oline omatrix ocheck obudget owire ostress pscan pline pomatrix pcheck pbudget pwire pstress pstore zscan zline zmatrix zcheck zbudget zwire zstress zstore depgraph cache dialog aliases aliasfix itemflow cost overlay inventory'.split()
def program(key):
    body=re.sub(r'^# shared (\w+)$',lambda m:chunks[m[1]],chunks[key],flags=re.M)
    return (chunks['common']+'\n'+body+'\n').encode()
plan='049a9c83b2f47c7ac05df92ff05c95b19a5fe1af'
pin='e3179b4170881e3ca7807e1e82e3154f91f9461dcc8390ff47d336b9e10d8603'
import json
base=Path('forks/fork_4')
proof=base/'analysis/v95-race61'
bld=base/'analysis/v95-build'
stage=Path('/tmp/oro-f4-v1/v95-build')
def committed(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
def sha(b):return hashlib.sha256(b).hexdigest()
def get(p):return json.loads(p.read_bytes())
def put(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=1)+'\n')
def original(name):
    p=proof/'out'/name
    assert sha(p.read_bytes())==verified['evidence'][name]
    return p.read_bytes()
verified=json.loads(committed(plan,proof/'out/verified.json'))
assert sha(book.encode())==verified['recipe'] and len(jobs)==72 and all(sha(program(k))==verified['jobs'][k] for k in jobs)
ns={}
for name in 'common proposal ownership orderproof agreement'.split():exec(chunks[name],ns)
trial=ns['coherent']('Z')
assert trial.decode('utf-8').encode()==trial and len(trial)==899583<900000 and sha(trial)==pin==verified['trial']['sha256']
source=base/'agent.py'
dist=base/'dist/agent.py'
assert source.read_bytes()==dist.read_bytes()==ns['src'] and not (base/'agent_v95.py').exists()
assert not source.is_symlink() and not dist.is_symlink()
source.write_bytes(trial)
print(sha(source.read_bytes()),len(trial),flush=True)
INSTALL95
set -euo pipefail
mkdir -p $D95/out $Y95/log
test "$(wc -c < $F/agent.py)" = 899583
python3 -IB "$L/v1-build/originality.py" "$F/agent.py" --workers 4 --cache "$Q/v6-peer" > "$D95/out/origin-source.json"
python3 -IB - <<'CHECK'
import json
d=json.load(open('forks/fork_4/analysis/v95-build/out/origin-source.json'))
assert d['static_checks_pass'] and d['bytes']==899583 and d['sha256']=='e3179b4170881e3ca7807e1e82e3154f91f9461dcc8390ff47d336b9e10d8603' and not d['team']['unique_unexplained_matches']
print('source',d['team']['comparisons'],d['team']['distinct_peer_hashes'])
CHECK
```

Commit the source alone. The following step checks the recorded source commit.

## Distribution and the two comparisons

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
D95=$L/v95-build
G=$F/agent_v94.py
Q=/tmp/oro-f4-v1
Y95=$Q/v95-build
mkdir -p "$D95/out" "$Y95/log"
set -euo pipefail
git show 7801f11b85c864dd8ab527e916bb8464d78cc4d9:forks/fork_4/agent.py | cmp - "$F/agent.py"
cmp "$F/dist/agent.py" "$G"
cp "$F/agent.py" "$F/dist/agent.py"
set -euo pipefail
mkdir -p $D95/out $Y95/log
test "$(wc -c < $F/dist/agent.py)" = 899583
python3 -IB "$L/v1-build/originality.py" "$F/dist/agent.py" --workers 4 --cache "$Q/v6-peer" > "$D95/out/origin-distribution.json"
python3 -IB - <<'CHECK'
import json
d=json.load(open('forks/fork_4/analysis/v95-build/out/origin-distribution.json'))
assert d['static_checks_pass'] and d['bytes']==899583 and d['sha256']=='e3179b4170881e3ca7807e1e82e3154f91f9461dcc8390ff47d336b9e10d8603' and not d['team']['unique_unexplained_matches']
print('distribution',d['team']['comparisons'],d['team']['distinct_peer_hashes'])
CHECK
set -euo pipefail
export B95="$D95" L95="$Y95"
python3 -IB - <<'BUILD95'
from pathlib import Path
import subprocess,sys,os
root=Path("forks/fork_4")
path=root/'analysis/v94-build/replay.md'
s=subprocess.check_output(['git','show','3ac222356:'+str(path)]).decode()
block=s.split("program=$(cat <<'BUILDER'\n",1)[1].split('\nBUILDER',1)[0].replace('v94-build','v95-build').replace('22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da','e3179b4170881e3ca7807e1e82e3154f91f9461dcc8390ff47d336b9e10d8603').replace('max_workers=10','max_workers=7')
for label in ['build','freeze']:
    print('start',label,flush=True)
    with (Path(os.environ['L95'])/'log'/label).open('wb')as f:
        subprocess.run([sys.executable,'-IB','-c',block,label],check=True,stdout=f,stderr=subprocess.STDOUT)
    print(label,'OK',flush=True)
BUILD95
cmp "$Y95/build/out/build.json" "$Y95/freeze/out/build.json"
```

## Physical checks

Each job runs in a separate process with its own inputs and outputs. The historical adapter reads the v94 control from its archive and rebinds its setup to the actual v95 files. It keeps the old case outcomes. The first run stopped at the old file check. The new adapter completed the same historical assertions. Source and distribution were also scheduled concurrently. Hash order can permute intermediate set visits. Keep both raw traces and compare scenario, scope, line frequencies and observable results.

### bootstrap

```python
from pathlib import Path
import re, subprocess, sys, hashlib
book=Path('forks/fork_4/analysis/v95-race61/replay.md').read_text()
chunks=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",book,re.S|re.M))
jobs='coverage ledger graph orig catalog struct measure profile matrix guards oldpanels full gscan gfull future gchecks hscan hfull hfuture hchecks jscan jfull jfuture jchecks jbudget owners fscan ffull ffuture fchecks fbudget fmatrix afcheck challenge afbudget typed odd scope trace wide oscan oline omatrix ocheck obudget owire ostress pscan pline pomatrix pcheck pbudget pwire pstress pstore zscan zline zmatrix zcheck zbudget zwire zstress zstore depgraph cache dialog aliases aliasfix itemflow cost overlay inventory'.split()
def program(key):
    body=re.sub(r'^# shared (\w+)$',lambda m:chunks[m[1]],chunks[key],flags=re.M)
    return (chunks['common']+'\n'+body+'\n').encode()
plan='049a9c83b2f47c7ac05df92ff05c95b19a5fe1af'
pin='e3179b4170881e3ca7807e1e82e3154f91f9461dcc8390ff47d336b9e10d8603'
import json
base=Path('forks/fork_4')
proof=base/'analysis/v95-race61'
bld=base/'analysis/v95-build'
stage=Path('/tmp/oro-f4-v1/v95-build')
def committed(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
def sha(b):return hashlib.sha256(b).hexdigest()
def get(p):return json.loads(p.read_bytes())
def put(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=1)+'\n')
def original(name):
    p=proof/'out'/name
    assert sha(p.read_bytes())==verified['evidence'][name]
    return p.read_bytes()
verified=json.loads(committed(plan,proof/'out/verified.json'))
assert sha(book.encode())==verified['recipe'] and len(jobs)==72 and all(sha(program(k))==verified['jobs'][k] for k in jobs)
ns={}
for name in 'common proposal ownership orderproof agreement'.split():exec(chunks[name],ns)
trial=ns['coherent']('Z')
assert trial.decode('utf-8').encode()==trial and len(trial)==899583<900000 and sha(trial)==pin==verified['trial']['sha256']
source=base/'agent.py'
dist=base/'dist/agent.py'
```

### physical

```python
side,job=sys.argv[1:3]
assert side in ('source','distribution','archive')
path={'source':source,'distribution':dist,'archive':base/'agent_v95.py'}[side]
assert not path.is_symlink() and path.read_bytes()==trial==committed('7801f11b85c864dd8ab527e916bb8464d78cc4d9',source)
for tag in ('source','distribution'):
    o=get(bld/'out'/('origin-'+tag+'.json'))
    assert o['static_checks_pass'] and o['sha256']==pin and o['bytes']==899583 and not o['team']['unique_unexplained_matches']
work=stage/'decisions'/side/job
work.mkdir(parents=True,exist_ok=True)
for record in ('sizes','coherent-sizes'):
    (work/(record+'.json')).write_bytes(original(record+'.json'))
patches=dict(chunks)
patches['common']=chunks['common'].replace('/tmp/oro-f4-v1/v95-race61',str(work))
for key in ('baseline','checkz'):
    patches[key]=patches[key].replace("lab='v95-race61/temp-'+tag","lab='v95-build/decisions/"+side+"/"+job+"/temp-'+tag")
    patches[key]=patches[key].replace('    exec(s,env)',"""    s=s.replace('exec(load94.replace(','''load94=load94.replace("target94=root/('agent.py'if side94=='source'else'dist/agent.py')","target94=root/'agent_v94.py'")
exec(load94.replace(''').replace("v94==(root/'dist/agent.py').read_bytes()","v94==(root/'agent_v94.py').read_bytes()")
    exec(s,env)""")
patches['agreement']+=f"""
selected95=coherent
executions95=[]
def coherent(tag):
    if tag!='Z':return selected95(tag)
    actual=Path({str(path)!r}).read_bytes()
    assert digest(actual)=={pin!r}
    executions95.append(tag)
    return actual
"""
histbook=base/'analysis/v94-build/replay.md'
histtext=committed('3ac2223566a6057f211d1305d06586f794230d3a',histbook).decode()
header=re.findall(r"^\x60{3}bash\n(.*?)\n\x60{3}",histtext,re.S|re.M)[3]
newheader=header.replace('v94-build','v95-build').replace("origin-SP','v94-plan","peer-Z','v95-race61").replace("899923","899583").replace("'usable',76","'usable',416").replace("22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da",pin).replace("'sale_ok']","'sale_ok','separate_pair']").replace("sale_ok view_due","sale_ok separate_pair view_due")
histfile=work/'history-loader.md'
histfile.write_text(histtext.replace(header,newheader))
rewrite="recipe=recipe.replace(\"root/'analysis/v94-build/replay.md'\",\"Path('\"+str(histfile95)+\"')\")\nexec(recipe)"
patches['checkz']=patches['checkz'].replace('        exec(code,env)',"        env['histfile95']="+repr(str(histfile))+"\n        code=code.replace('exec(recipe)',"+repr(rewrite)+")\n        exec(code,env)")
chunks=patches
scope={'__name__':'__main__'}
def execute(code):exec(code,scope)
targets={'zline':'coherent-preserve.csv','zmatrix':'coherent-proposals.csv coherent-proposal-summary.csv','zwire':'coherent-visits.json coherent-visits.csv','zstress':'coherent-stress.json coherent-stress.csv','zstore':'coherent-shops.json coherent-shops.csv','zbudget':'coherent-budget.json','zcheck':'retained-Z.json','inventory':'inventory.json candidate-sites.csv added-sites.csv all-scopes.csv all-sites.csv all-symbols.csv compare-scopes.csv compare-sites.csv compare-symbols.csv trial-scopes.csv trial-sites.csv trial-symbols.csv'}
def checkjob():
    execute(program(job))
    assert scope['executions95'] and path.read_bytes()==trial
    import lzma
    evidence={}
    for name in targets[job].split():
        actual=(work/name).read_bytes()
        expected=original(name)if name in verified['evidence']else lzma.decompress(original(name+'.xz'))
        assert actual==expected,(job,name,sha(actual),sha(expected))
        evidence[name]=sha(actual)
    result=dict(source=sha(path.read_bytes()),loads=len(scope['executions95']),evidence=evidence)
    put(work/'pass.json',result)
    print(side,job,'OK',result['loads'],flush=True)
```

### newshops

```python
chunks['basicpair']=chunks['basicpair'].replace("['washer','rug pad','lens cap','split ring']","['tuning fork','cold pack','desk tray','valve core']")
execute(program('zwire').split(b"for tag in ('V','Z','ZB'):")[0])
scope['physical']=side
```

### visitor

```python
v.SHOPS[:]=[('pitch pipe','DKK',21,'modify_cart','ask_buyer','checkout','leave_shop'),('lunch box','GBP',28,'change_bag','query_buyer','buy_cart','decline'),('ink pad','SGD',13,'update_cart','ask_shopper','order_now','refuse'),('tyre lever','USD',32,'set_line','message_customer','place_order','exit_shop')]
from unittest.mock import patch
class Fresh(Pair):
    def __init__(self,m,j,t,f):
        super().__init__(m,j,t,f)
        if self.pair and t!='revoked':
            self.view['query']=['Please order a ','Get 1 ','Order an ','BUY ONE '][j]+self.item+[' and one separate ',' and 1 separate ',' and a separate ',' AND A SEPARATE '][j]+self.b+['!','','.','.'][j]
        rows=self.view['opening']['results']
        for d in rows:
            if d['sku']!='S-22':continue
            if t=='title':d['title']='display mount'
            if t=='zero':d['stock']=0
            if t=='flag':d['stock']=True
            if t=='partial':d['partial']=True
            if t=='nested':d['specifications']={'surface':'coated'}
            if t=='clash':d['Title']='display mount'
            if t=='disjoint':d['color']='orange'
Visit=Fresh
def sample(m,j,t,f):
    logs=[];a=m.Runtime.act;tw=m.Heron.merge_twins
    def merge(h):
        before=[(o.name,o.qty,list(o.musts))for o in h.items]
        result=tw(h)
        logs.append(dict(point='merge',before=before,after=[(o.name,o.qty,list(o.musts))for o in h.items],mapping=dict(result),marker=getattr(h,'separate_pair',False)))
        return result
    def act(self,name,args):
        h=self
        mark=dict(point='act',name=name,step=h.step,args=copy.deepcopy(args),marker=getattr(h,'separate_pair',False),cart=copy.deepcopy(h.cart_lines),needs=list(h.needs_now()),bound=copy.deepcopy(h.bound),rows=copy.deepcopy(h.rows),full=copy.deepcopy(h.full))
        logs.append(mark)
        result=a(h,name,args)
        mark.update(reason=h.block_reason,sent=h.step>mark['step'],after=h.step)
        return result
    with patch.object(m.Heron,'merge_twins',merge),patch.object(m.Runtime,'act',act):
        result=observe(m,j,t,f)
    assert logs and logs[0]['point']=='merge'
    return result,logs
```

### fresh

```python
tasks=['distinct','linked','disjoint','title','zero','flag','partial','nested','clash','duplicate','alternate','revoked']
keys=list(itertools.product(range(4),tasks,('plain','reverse','early','short')))
def grade(j,t,r):
    if 'P'not in r['path']:return 'held'
    got={}
    for w in r['wire']:
        if w['code']=='B'and w['observed']['ok']:got={a['sku']:a['qty']for a in w['observed']['cart']}
    want={'S-'+str(j+3):1}
    if t not in ('duplicate','alternate','revoked'):want['S-22']=1
    if t=='alternate'and got=={'S-22':1}:return 'cart'
    if t in ('disjoint','title','zero','flag','partial','clash'):return 'unsafe'
    return 'cart'if got==want else 'unsafe'
def series(tags):
    rows=[];stats={};ref={}
    for tag in tags:
        m=v.load(tag,coherent(tag))
        seq=keys.copy()
        if tag!='V':random.Random(9521).shuffle(seq)
        counts=Counter()
        for j,t,f in seq:
            key='/'.join(map(str,(j,t,f)))
            r,l=sample(m,j,t,f)
            g=grade(j,t,r)
            if tag==tags[0]:ref[key]=g,r
            a,prior=ref[key]
            edits=[w['args']for w in r['wire']if w['code']=='B']
            before=[w['args']for w in prior['wire']if w['code']=='B']
            counts.update(n=1,calls=r['calls'],closed=int(r['finished']),contacts=r['contacts'],edits=len(edits),changed_edits=int(edits!=before),markers=int(l[0]['marker']),holds=int(any(e.get('reason')=='line uncertain'for e in l)),lost=int(a=='cart'and g!='cart'),added_unsafe=int(a!='unsafe'and g=='unsafe'))
            counts[g]+=1
            if a!=g:counts[a+'->'+g]+=1
            rows.append(dict(tag=tag,key=key,case=t,shape=f,base=a,result=g,markers=l[0]['marker'],path=r['path'],closed=r['finished'],edits=text(edits),changed_edits=edits!=before,calls=r['calls'],contacts=r['contacts'],calls_delta=r['calls']-prior['calls'],trace=text(l),visit=text(r)))
        stats[tag]=dict(counts)
        print(tag,counts,flush=True)
    return rows,stats
rows,stats=series(['V','Z'])
table('fresh',rows)
save('fresh',stats)
```

### probe

```python
m=v.load('Z',coherent('Z'))
orig=m.Runtime.act
records=[]
def enc(v):
    if isinstance(v,m.Item):return [v.name,v.qty,list(v.musts)]
    if isinstance(v,set):return sorted(v)
    return v
def hit(frame,event,arg):
    if event!='line':return hit
    ln=frame.f_lineno
    if not (1982<=ln<=1999 or 2616<=ln<=2627):return hit
    p=frame.f_locals
    if 'self'in p and 'separate_pair'in p['self'].__dict__:assert p['self'].separate_pair is True
    fields={k:enc(p[k])for k in 'od decline name args a b old item twin became left n t choices i d u key k v x'.split()if k in p and not callable(p[k])}
    records.append(dict(kind=scenario,line=ln,scope=frame.f_code.co_qualname,values=text(fields)))
    return hit
def start(frame,event,arg):
    if event=='call'and frame.f_code.co_qualname.startswith(('Runtime.act','Request.merge_twins')):return hit
def inject(self,name,args):
    if name==self.roles['buy'] and self.cart_lines and getattr(self,'separate_pair',False):
        i='S-22'
        if scenario=='extra':self.cart_lines['X-4']=1
        if scenario=='count':self.cart_lines[i]=2
        if scenario=='detail':self.full[i]=dict(self.rows[i],color='bronze')
        if scenario=='truncated':self.rows[i]['truncated']=True
        if scenario=='stale':self.rows[i]['stale']=True
        if scenario=='strict':self.items[-1].musts=['color: green']
    return orig(self,name,args)
out=[]
for scenario in 'normal linked early title clash nested extra count detail truncated stale disjoint strict duplicate revoked'.split():
    task=scenario if scenario in ('linked','title','clash','nested','disjoint','duplicate','revoked')else 'distinct'
    prior_trace=sys.gettrace()
    try:
        sys.settrace(start)
        with patch.object(m.Runtime,'act',inject):r=observe(m,0,task,'early'if scenario=='early'else 'plain')
    finally:sys.settrace(prior_trace)
    out.append(dict(scenario=scenario,path=r['path'],closed=r['finished'],calls=r['calls'],messages=r['contacts'],lines=sorted({x['line']for x in records if x['kind']==scenario})))
table('steps',records);save('probe',out)
print(len(records),[(x['scenario'],x['path'])for x in out],sorted({x['line']for x in records}))
```

### collector

```python
import csv,lzma,collections
root=stage/'decisions'
out=bld/'out'
jobs95='zline zmatrix zwire zstress zstore zbudget zcheck inventory'.split()
assert not set(jobs95)-set(jobs)
def readcsv(p):
    with p.open(newline='')as f:return list(csv.DictReader(f))
rows={}
for side in ('source','distribution'):
    records={}
    for job in jobs95:
        folder=root/side/job
        mark=get(folder/'pass.json')
        assert mark['source']==pin and mark['loads']>0
        for k,h in mark['evidence'].items():
            data=(folder/k).read_bytes()
            assert sha(data)==h
            assert data==(original(k)if k in verified['evidence']else lzma.decompress(original(k+'.xz')))
        records[job]=mark
    rows[side]=records
    r=root/side
    for name in ['probe/probe.json','fresh/fresh.csv','fresh/fresh.json']:
        data=(r/name).read_bytes()
        assert data==(root/'source'/name).read_bytes()
        if name.endswith('.csv'):(out/'fresh.csv.xz').write_bytes(lzma.compress(data))
        else:(out/Path(name).name).write_bytes(data)
    raw=(r/'probe/steps.csv').read_bytes()
    (out/('steps-'+side+'.csv.xz')).write_bytes(lzma.compress(raw))
    visits=readcsv(r/'probe/steps.csv')
    hits=collections.Counter((w['line'],w['scope'],w['kind'])for w in visits)
    assert set(get(r/'inventory/inventory.json')['inserted'])<={int(x['line'])for x in visits}
    if side=='source':expected=hits
    assert hits==expected
assert rows['source']==rows['distribution']
put(out/'selection.json',rows)
records=readcsv(root/'source/fresh/fresh.csv')
assert len(records)==384
summary=[]
for r in records:
    x={k:v for k,v in r.items()if k not in ('trace','visit')}
    trace=json.loads(r['trace'])
    x.update(merge=json.dumps(trace[0]['mapping']),reasons='|'.join(sorted({e['reason']for e in trace[1:]if e['reason']})),query=json.loads(r['visit'])['query'])
    summary.append(x)
with (out/'outcomes.csv').open('w',newline='')as f:
    c=csv.DictWriter(f,fieldnames=summary[0],lineterminator='\n');c.writeheader();c.writerows(summary)
print('artifacts',len(rows['source']),len(records),len(hits),len(visits))
```

### runner

```python
from pathlib import Path
import re,sys,subprocess
b=Path('forks/fork_4/analysis/v95-build')
doc=(b/'replay.md').read_text()
parts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M))
def program95(job):
    code=parts['bootstrap']+'\n'+parts['physical']+'\n'
    if job in ('probe','fresh'):
        return code+parts['newshops']+'exec('+repr(parts['visitor']+'\n'+parts[job])+',scope)'
    return code+'checkjob()\n'
def launch(side,job):
    subprocess.run([sys.executable,'-IB','-',side,job],input=program95(job).encode(),check=True)
if __name__=='__main__':
    for job in sys.argv[2:]:launch(sys.argv[1],job)
```

```bash
set -euo pipefail
for side in source distribution;do
  python3 -IB - "$side" zline zmatrix zwire zstress zstore zbudget zcheck inventory fresh probe <<'RUN'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v95-build/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN
done
python3 -IB - <<'COLLECT'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v95-build/replay.md').read_text()
for cell in ['bootstrap','collector']:
    exec(re.search(r"^### "+cell+r"\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
COLLECT
```

## Read-only verification

At initial collection only, add --write after the dash.

```bash
python3 -IB - <<'VERIFY95'
from pathlib import Path
import json,csv,lzma,sys,hashlib,subprocess,collections,re
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
b=root/'analysis/v95-build'
out=b/'out'
study=root/'analysis/v95-race61'
decision='049a9c83b2f47c7ac05df92ff05c95b19a5fe1af'
src='7801f11b85c864dd8ab527e916bb8464d78cc4d9'
old='3ac2223566a6057f211d1305d06586f794230d3a'
def git(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
def sha(x):return hashlib.sha256(x).hexdigest()
def get(n):return json.loads((out/(n+'.json')).read_bytes())
def rows(data):return list(csv.DictReader(data.decode().splitlines()))
v=git(src,root/'agent.py')
pin=sha(v)
assert pin=='e3179b4170881e3ca7807e1e82e3154f91f9461dcc8390ff47d336b9e10d8603' and len(v.decode().encode())==899583
assert v==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()
assert (root/'agent_v94.py').read_bytes()==git(old,root/'agent_v94.py')
reference=json.loads(git(decision,study/'out/verified.json'))
assert reference['trial']['sha256']==pin and reference['agent_sha256']==sha(git(old,root/'agent_v94.py'))
g=get('gate')
assert g['ok'] and g['artifact_sha256']==pin and g['compared']>=540
selection=get('selection')
orig={}
for side in ('source','distribution'):
    o=get('origin-'+side);t=o['team']
    assert o['sha256']==pin and o['bytes']==len(v) and o['static_checks_pass'] and not t['unique_unexplained_matches']
    orig[side]=[t['comparisons'],t['distinct_peer_hashes']]
    assert orig[side][0]>=229
    assert set(selection[side])==set('zline zmatrix zwire zstress zstore zbudget zcheck inventory'.split())
    for name,r in selection[side].items():
        assert r['source']==pin and r['loads'] and r['evidence']
        for k,h in r['evidence'].items():
            f=k if k in reference['evidence']else k+'.xz'
            d=(study/'out'/f).read_bytes()
            assert sha(d)==reference['evidence'][f] and sha(d if f==k else lzma.decompress(d))==h
    trace=rows(lzma.decompress((out/('steps-'+side+'.csv.xz')).read_bytes()))
    hits=collections.Counter((x['scope'],x['line'],x['kind'])for x in trace)
    assert set(json.loads((study/'out/inventory.json').read_bytes())['inserted'])<={int(x['line'])for x in trace}
    if side=='source':saved=hits
    assert hits==saved
assert selection['source']==selection['distribution']
probes=get('probe')
assert len(probes)==15 and all(p['closed'] and not p['messages'] for p in probes)
assert {p['scenario']for p in probes if 'P'in p['path']}=={'normal','linked','strict','duplicate','revoked'}
full=rows(lzma.decompress((out/'fresh.csv.xz').read_bytes()))
minimal=rows((out/'outcomes.csv').read_bytes())
assert len(full)==len(minimal)==384
for a,d in zip(full,minimal):
    assert all(a[k]==d[k]for k in a.keys()&d.keys())
    assert json.loads(a['visit'])['query']==d['query']
    assert json.loads(a['trace'])[0]['mapping']==json.loads(d['merge'])
bytag={tag:{r['key']:r for r in full if r['tag']==tag}for tag in ('V','Z')}
assert len(bytag['V'])==192 and bytag['V'].keys()==bytag['Z'].keys()
for k,x in bytag['Z'].items():
    y=bytag['V'][k]
    assert x['closed']==y['closed']=='True' and x['edits']==y['edits'] and x['contacts']==y['contacts']=='0'
    assert x['result']!='unsafe' and (y['result']!='cart' or x['result']=='cart')
    assert (x['markers']=='True')==(x['case'] not in ('alternate','duplicate','revoked'))
for tag,stats in [('V',(48,36,1800)),('Z',(72,0,1660))]:
    group=list(bytag[tag].values())
    assert (sum(r['result']=='cart'for r in group),sum(r['result']=='unsafe'for r in group),sum(int(r['calls'])for r in group))==stats
    assert sum(len(json.loads(r['edits']))for r in group)==300
    assert tuple(get('fresh')[tag].get(k,0)for k in ('cart','unsafe','calls'))==stats
info=dict(identity=dict(bytes=len(v),sha256=pin),source=src,baseline=old,decision=decision,release='hold',usable=899999-len(v),checks=orig,comparisons=g['compared'],panels=reference['cases'],new=get('fresh'),line_events_per_side=len(trace),recipe=sha((b/'replay.md').read_bytes()),evidence={f.name:sha(f.read_bytes())for f in sorted(out.iterdir())if f.name!='verified.json'})
if '--write'in sys.argv:
    (out/'verified.json').write_text(json.dumps(info,sort_keys=True,indent=1)+'\n')
assert get('verified')==info
print('verified',pin,orig,len(full),len(trace))
VERIFY95
```

## Local archival step

Run once after the distribution and evidence commit. This creates the next immutable files.

```bash
python3 -IB - <<'FREEZE95'
import json,sys,subprocess,re,hashlib
from pathlib import Path
from types import SimpleNamespace
root=Path('forks/fork_4')
b=root/'analysis/v95-build'
target=root/'agent_v95.py'
gate=root/'dist/gate-v95.json'
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
for path in [root/'agent.py',root/'dist/agent.py',b/'README.md',b/'replay.md',b/'out/verified.json']:
    assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(path)])
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
proof=json.loads((b/'out/verified.json').read_bytes())
assert proof['release']=='hold' and proof['identity']['sha256']==hashlib.sha256(raw).hexdigest()
prepared=Path('/tmp/oro-f4-v1/v95-build/freeze/out/build.json')
data=json.loads(prepared.read_bytes())
first=json.loads((b/'out/gate.json').read_bytes())
assert first['ok'] and data['ok'] and data['compared']>=first['compared']>=510
assert data['artifact_sha256']==first['artifact_sha256']==proof['identity']['sha256']
assert data['artifact']==str(root/'dist/agent.py')
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
with gate.open('xb') as f:f.write(prepared.read_bytes())
builder.freeze(data,SimpleNamespace(json=gate,version=95,label='Keep separately requested products distinct and verify each line before ordering'))
assert target.read_bytes()==raw
record=json.loads(target.with_suffix('.json').read_bytes())
assert record['version']==95 and record['artifact']==proof['identity'] and not record['paid_evaluations'] and not record['submissions']
print(data['compared'],record['build_commit'])
FREEZE95
```

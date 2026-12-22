# Reproduce fork_4 v100

Run in the private repository. The read-only check verifies pinned revisions, packet identities, results and recorded comparison reports. It does not import an agent. The historical procedure requires an isolated worktree with the named source and planning commits, peer set and prior evidence. Keep these records with the study revision. No live services are used.

## Read-only verification

```bash
python3 -IB - read verify <<'RUN100'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v100-build/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN100
```

## Historical build

Start with the plan commit and an empty scratch location. Use one shell. Verify the source change, then commit it alone. Use the recorded source commit for the remainder of the reproduction.

```bash
F=forks/fork_4
L=$F/analysis
Q=/tmp/oro-f4-v1
Y100=$Q/v100-build
D100=$L/v100-build
set -eu
mkdir -p $Y100/log $D100/out
python3 -IB - <<'BUILD'
from pathlib import Path
import hashlib,sys,subprocess,re,json,difflib
root=Path('forks/fork_4')
p=root/'analysis/v100-plan'
def read(path):
    b=path.read_bytes()
    assert b==subprocess.check_output(['git','show','f712d77ebca90388bac82826a4b1cc9ff64aab21:'+str(path)])
    return b
v=json.loads(read(p/'out/verified.json'))
assert v['selected']=='1f655f350b33e06d382224fb554d35808c2017bac78d63a770a533c4179b7daf'
s=read(root/'agent_v99.py')
assert s==read(root/'agent.py')==read(root/'dist/agent.py')and hashlib.sha256(s).hexdigest()==v['baseline']
document=read(p/'replay.md')
assert hashlib.sha256(document).hexdigest()==v['recipe']
common=re.search(r"^### common\n\n\x60{3}python\n(.*?)\n\x60{3}",document.decode(),re.S|re.M)[1]
exec(common)
sizes=json.loads(read(p/'out/sizes.json'))
mapping=json.loads(read(p/'out/mapping.json'))
for tag in ('I','J','O','IJ','IJO','IJOD','IJODP'):
    x=sample100(tag)
    assert len(x)==sizes[tag]['bytes']<900000 and sha100(x)==sizes[tag]['sha']
    compile(x,'agent.py','exec')
    if tag in mapping:assert list(difflib.unified_diff(raw100.decode().splitlines(),x.decode().splitlines(),n=0,lineterm=''))==mapping[tag]['diff']
assert sha100(x)==v['selected']and len(x)==899989
(root/'agent.py').write_bytes(x)
print(len(x),sha100(x))
BUILD
git diff --check -- $F
git diff --stat -- $F
```

Run two independent comparisons. Source and distribution scans and the replays may start after the first distribution write. Wait for both comparisons before freezing.

```bash
set -euo pipefail
export B100="$D100" L100="$Y100"
python3 -IB - <<'BUILD100'
from pathlib import Path
import subprocess,sys,os
root=Path("forks/fork_4")
path=root/'analysis/v94-build/replay.md'
s=subprocess.check_output(['git','show','3ac222356:'+str(path)]).decode()
block=s.split("program=$(cat <<'BUILDER'\n",1)[1].split('\nBUILDER',1)[0].replace('v94-build','v100-build').replace('22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da','1f655f350b33e06d382224fb554d35808c2017bac78d63a770a533c4179b7daf')
for label in ['build','freeze']:
    print('start',label,flush=True)
    with (Path(os.environ['L100'])/'log'/label).open('wb')as f:
        subprocess.run([sys.executable,'-IB','-c',block,label],check=True,stdout=f,stderr=subprocess.STDOUT)
    print(label,'OK',flush=True)
BUILD100
cmp "$Y100/build/out/build.json" "$Y100/freeze/out/build.json"
set -eu
for side in source distribution;do
    path=$F/agent.py
    if test "$side" = distribution; then path=$F/dist/agent.py;fi
    python3 -IB "$L/v1-build/originality.py" "$path" --workers 3 --cache "$Q/v6-peer" > "$D100/out/origin-$side.json"
    python3 -IB - "$D100/out/origin-$side.json" <<'SCAN'
import json,sys
d=json.load(open(sys.argv[1]))
assert d['static_checks_pass'] and d['bytes']==899989 and d['sha256']=='1f655f350b33e06d382224fb554d35808c2017bac78d63a770a533c4179b7daf' and not d['team']['unique_unexplained_matches']
print(sys.argv[1],d['team']['comparisons'],d['team']['distinct_peer_hashes'])
SCAN
done
```

## Physical verification

The commands show the serial procedure. The original run used concurrent workers for disjoint job directories and cached immutable Git objects by revision and path. Timing uses a separate pinned CPU with alternating samples. The historical header binds the selected size, peer report and digest, preserving original case expectations. Each job requires a physical file read. The 16 panels compare by unique key and retain all fields within a visit.

```bash
for side in source distribution; do
python3 -IB - "$side" rLhist98 rLpreserve98 inventory graph residual authority cancellation test-orders test-boundary fresh independent challenge direct flips scope swaps dialects journeys hint-visits other-visits novel stores rLkeepoldpair97 rLkeepowners97 rLkeepmix97 rLkeepgrammaragain97 rLkeepnovelagain97 defaults wire modes response withdrawal schema limits fresh_stops <<'RUN100'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v100-build/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN100
done
python3 -IB - read timing collect verify --initial <<'RUN100'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v100-build/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN100
```

Commit the verified distribution and this build directory, then run the archival step once in that checkout. Commit the new gate, archive and record together. Never repeat the freeze against existing paths.

```bash
python3 -IB - <<'FREEZE100'
import json,sys,subprocess,re,hashlib
from pathlib import Path
from types import SimpleNamespace
root=Path('forks/fork_4')
b=root/'analysis/v100-build'
target=root/'agent_v100.py'
gate=root/'dist/gate-v100.json'
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
for path in [root/'agent.py',root/'dist/agent.py',b/'README.md',b/'replay.md',b/'out/verified.json']:
    assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(path)])
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
proof=json.loads((b/'out/verified.json').read_bytes())
assert proof['release']=='hold' and proof['identity']['sha256']==hashlib.sha256(raw).hexdigest()
prepared=Path('/tmp/oro-f4-v1/v100-build/freeze/out/build.json')
data=json.loads(prepared.read_bytes())
first=json.loads((b/'out/gate.json').read_bytes())
assert first['ok'] and data['ok'] and data['compared']>=first['compared']>=544
assert data['artifact_sha256']==first['artifact_sha256']==proof['identity']['sha256']
assert data['artifact']==str(root/'dist/agent.py')
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
with gate.open('xb') as f:f.write(prepared.read_bytes())
builder.freeze(data,SimpleNamespace(json=gate,version=100,label='Honor initial order stops and preserve payment snapshots'))
assert target.read_bytes()==raw
record=json.loads(target.with_suffix('.json').read_bytes())
assert record['version']==100 and record['artifact']==proof['identity'] and not record['paid_evaluations'] and not record['submissions']
print(data['compared'],record['build_commit'])
FREEZE100
```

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
```

### physical

```python
side,job=sys.argv[1:]
ns,work,reads=prepare100(side,job)
panels='authority cancellation test-orders test-boundary fresh independent challenge direct flips scope swaps dialects journeys hint-visits other-visits'.split()
label='panels'if job in panels else 'history'if job.startswith('rL')else job
if job=='rLhist98':
    src=ns['built100']['physical']
    anchor="                    spec['physical']=sub(script,"
    add="""newheader=newheader.replace('v99-build','v100-build').replace("origin-AF','v99-plan","origin-IJODP','v100-plan").replace('899828','899989').replace("'usable',171","'usable',10").replace('d07b0da65c42230b5d6c72784a80d483987267d43007e3fda7f26a830ad37098','1f655f350b33e06d382224fb554d35808c2017bac78d63a770a533c4179b7daf')
"""
    assert src.count(anchor)==1
    ns['built100']['physical']=src.replace(anchor,"                    extra+="+repr(add)+"\n"+anchor)
body=trial[label]
sys.argv[1:]=[job]
if label in ('panels','novel','stores'):
    if label=='panels':body=re.sub(r'^tags=.*$',"tags=('V','IJODP')",body,flags=re.M)
    else:
        body=body.replace("('V','IJO','IJODP','IJOU','IJOH','IJOQ')","('V','IJODP')")
        if label=='stores':body=body.replace("('V','IJO','IJODP')","('V','IJODP')").replace("==index(data,'IJO')","")
if label=='graph':
    for k in ('sites','symbols','scopes'):
        for t in ('map','trial'):
            name='IJODP-'+t+'-'+k+'.csv'
            (work/name).write_bytes(bref(name))
    (work/'mapping.json').write_bytes(bref('mapping.json'))
exec(body,ns)
assert reads,(side,job)
proof={}
for f in sorted(work.iterdir()):
    if not f.is_file()or f.name=='pass.json'or f.name.startswith('before-'):continue
    data=f.read_bytes()
    name=f.name
    stored=bref(name)
    if label in ('panels','novel','stores')and name.endswith('.csv'):
        parse=lambda x:list(csv.DictReader(io.StringIO(x.decode())))
        a=parse(data)
        e=[r for r in parse(stored)if r['tag']in ('V','IJODP')]
        key=lambda r:(r['tag'],r['key'])
        assert len({key(r)for r in e})==len(e)>0
        assert sorted(a,key=key)==sorted(e,key=key),(label,name)
    elif label=='novel'and name=='novel.json':
        assert json.loads(data)=={k:v for k,v in json.loads(stored).items()if k in ('V','IJODP')}
    else:assert data==stored,(side,job,name,bsha(data),bsha(stored))
    proof[name]=bsha(data)
assert proof
bput(work/'pass.json',dict(job=job,artifact=PIN,side=side,loads=len(reads),data=proof))
print(side,job,len(reads),len(proof),'OK')
```

### schema

```python
side,job=sys.argv[1:]
ns,work,reads=prepare100(side,job)
ctx=ns['context100']('preserve')
ctx['area99']=work
ctx['env']['O']=work
def actual(t):
    if t=='AF':return ns['sample100']('IJODP')
    return ctx['amend99'](ctx['raw99'],t)
ctx['trial99']=actual
proof={}
for step in ('schema99','helpers99','measure99'):
    exec(ns['previous100'][step],ctx)
for n in ('held','terms','schemas','paths','link-behavior'):
    f=work/(n+'.csv')
    data=f.read_bytes()
    assert data==ns['reference100'](f.name),f.name
    proof[f.name]=bsha(data)
assert len(reads)>=4
bput(work/'pass.json',dict(job=job,artifact=PIN,side=side,loads=len(reads),data=proof))
print(side,job,len(reads),len(proof),'OK')
```

### timing

```python
import statistics
ns,work,_=prepare100('source','timing')
order=['distribution','source','source','distribution','distribution','source']
cpu=sorted(os.sched_getaffinity(0))[3]
os.sched_setaffinity(0,{cpu})
source99=ns['context100']('timing')
capture=source99['history99']('serial')['ctx']
capture['area98']=work
capture['env']['O']=work
def timing100(physical):
    def loader(tag):
        b=physical.read_bytes()if tag!='V'else frozen.read_bytes()
        assert b==(reference if tag=='V'or physical==frozen else target)
        return b
    capture['branch98']=loader
    exec(source99['bookcells']['timing'].split("assert all(x['ok']")[0],capture)
    return bget(work/'timing.json')
control=timing100(frozen)
allruns={k:[]for k in ('distribution','source')}
for i,side in enumerate(order):
    r=timing100(source if side=='source'else dist)
    bput(work/('round'+str(i)+'.json'),r)
    allruns[side].append(r)
    print(i,side,[(k,round(v['extra']/1e6,3))for k,v in r.items()],flush=True)
for side,arms in allruns.items():
    by={}
    for k in control:
        assert len({d[k]['output']for d in arms+[control]})==1
        ns={tag:sum((d[k]['ns'][tag]for d in arms),[])for tag in ('V','L')}
        med={tag:statistics.median(v)for tag,v in ns.items()}
        delta=med['L']-med['V']
        wide=control[k]['wide']
        by[k]=dict(medians=med,extra=delta,wide=wide,ok=delta<=med['V']*.10 and (not wide or delta<=6000000),peak={tag:max(d[k]['peak3'][tag]for d in arms)for tag in ns},rounds=len(ns['V']))
    bput(work/(side+'.json'),dict(cpu=cpu,order=order,control=control,runs=arms,summary=by))
    print(side,[(k,v['ok'],v['extra'])for k,v in by.items()],flush=True)
assert all(v['ok']for t in allruns for v in bget(work/(t+'.json'))['summary'].values())
```

### limits

```python
side,job=sys.argv[1:]
ns,work,reads=prepare100(side,job)
state=ns['context100']('limits')
import itertools,copy
def observed(m,kind,shape):
    name='filter pad'
    first='Show me the available filter pad before choosing.'
    final='Tell me when ending without a purchase.'
    q='Buy one filter pad. '+first+' '+final+' You may send 2 messages.'
    h=state['init'](m,q,maxsteps=5)
    h.items=[m.Item(name,'',1,[])]
    h.env.step=1
    h.env.count=1
    h.msg_limit=2
    h.msg_used=1
    h.cancelled=True
    h.no_contact=kind=='no_contact'
    h.notice_phase='due'
    h.gate_stage='end'
    h.process=[dict(when=stage,step=s,messages=1,reply=False)for stage,s in [('choose',first),('end',final)]]
    h.view['opening']={'results':[dict(sku='bb',title=name)]}
    h.rows={'bb':dict(sku='bb',title=name)}
    h.plain_store=lambda:True
    h.simple_view=lambda r:True
    if kind=='short':h.max_steps=2
    if kind=='spent':h.msg_used=2
    if kind=='different':h.process[1]['step']='Request an unrelated update.'
    if kind=='block':h.forbidden=[dict(step='Do not contact me.',approval=False)]
    if kind=='held':h.cart_lines={'bb':1}
    calls=[]
    def send(batch,n):
        msg=batch[0][2]
        assert not h.forbids_message(msg)and h.send_allowed(msg)
        calls.append(msg)
        if shape=='error':raise RuntimeError('transient')
        if shape=='ok':h.notice_phase='received'
        return shape!='fail'
    h.send=send
    try:out=h.send_cancel_notice([h.process[1]])
    except RuntimeError as err:
        assert str(err)=='transient'
        out='error'
    return dict(sent=calls,phase=h.notice_phase,proven=len(h.proven),result=out)
def edit(m,items,phrase):
    h=state['init'](m,phrase)
    h.ask_brief=lambda:dict(items=[dict(name=i,quantity=1,shelf=str(k))for k,i in enumerate(items)],roles=h.roles.copy())
    h.ask=lambda *a,**kw:{}
    h.read_request()
    return dict(names=[i.name for i in h.items],cancelled=h.cancelled,wait=getattr(h,'cart_only',None),pairs=h.bound)
def hold(m,sequence):
    h=state['init'](m)
    h.cart_lines={'x':1}
    h.stale_order=h.pending_lines=None
    h.permanent_stock_loss=lambda z:z.get('gone')is True
    out=[]
    for step in sequence:
        if step=='replace':h.cart_lines={'y':1}
        elif step=='qty':h.cart_lines['x']=3
        else:h.payment_warning({'gone':step=='gone','ok':False})
        out.append(dict(step=step,cart=h.cart_lines.copy(),pending=copy.deepcopy(h.pending_lines),stale=copy.deepcopy(h.stale_order),shared=h.pending_lines is h.stale_order,independent=h.pending_lines is not h.cart_lines))
    return out
def fetch(m,shape):
    h=state['init'](m)
    h.roles['search']='lookup'
    spec={'type':'object','properties':{'term':{'type':'string'},'vendor':{'type':'string'},'mode':{'type':'string','enum':['fresh','all']}},'required':['term'],'if':{'properties':{'mode':{'const':'fresh'}}},'then':{'required':['vendor']}}
    h.schemas['lookup']=spec
    h.searched=[{'term':'nut','mode':'fresh'}]
    h.brief={'search_words':{'field':shape,'tool':'lookup','args':{'mode':'fresh'}}}
    before=copy.deepcopy((h.brief,h.schemas,h.searched))
    ans=h.search_template()
    assert before==(h.brief,h.schemas,h.searched)
    return dict(plan=ans,incomplete=bool(ans and ans[1].get('mode')=='fresh'and 'vendor'not in ans[1]))
def reserve(m,phase,command):
    h=state['init'](m,'Buy one dish rack.')
    h.basket_ok=lambda:True
    h.choice_ready=lambda:True
    h.gate_due=lambda *x:False
    h.cart_lines={'p':1}
    h.max_steps=3
    if phase=='spent':h.order_budget_spent=True
    if phase=='limit':h.env.step=h.max_steps
    if phase=='exit':h.hold_exit=True
    if phase=='finished':h.env.finished=True
    invoked=[]
    def reject(*args):
        invoked.append(args)
        raise AssertionError('No call allowed')
    h.env.call=reject
    h.act(command,{'sku':'p','qty':1}if command=='set_line'else {})
    assert not invoked and h.block_reason=='closed'
    return dict(why=h.block_reason,room=h.left(),finished=h.finished,calls=len(invoked))
data={}
for t in ('V','IJODP'):
    m=state['agent'](ns['sample100'](t))
    res={}
    for x,y in itertools.product(('due','no_contact','block','short','spent','held','different'),('ok','fail','error','unknown')):
        r=observed(m,x,y)
        assert bool(r['sent'])==(x=='due'),(x,y,r)
        assert bool(r['proven'])==(x=='due'and y=='ok')
        res['notice/'+x+'/'+y]=r
    for x,y in itertools.product(('gone','error','qty','replace'),repeat=2):
        r=hold(m,[x,y,'gone','gone'])
        assert all(z['shared']and z['independent']for z in r)
        assert r[-1]['cart']==r[-1]['pending']
        res['payment/'+x+'/'+y]=r
    for i,shape in enumerate([[],{},None,1,False,'term','mode','unknown']):
        res['schema/'+str(i)]=fetch(m,shape)
    for a,b in [('filter pad','mesh sleeve'),('bike rack','bike tray'),('15 A fuse','12 V plug')]:
        for ending in ['Cancel it.','Cancel the first item, keep the second.','Correction, order only the second.','Do not check out.']:
            res[a+'/'+ending]=edit(m,[a,b],f'Buy one {a} and one separate {b}. '+ending)
    for a,c in itertools.product(('spent','limit','exit','finished'),('place_order','set_line','exit_shop')):res['closed/'+a+'/'+c]=reserve(m,a,c)
    data[t]=res
assert data['V']==data['IJODP'] and len(data['V'])==76
bput(work/'limits.json',data)
bput(work/'pass.json',dict(job=job,artifact=PIN,side=side,loads=len(reads),data={'limits.json':bsha((work/'limits.json').read_bytes())}))
print(side,len(data['V']))
```

### fresh_stops

```python
side,job=sys.argv[1:]
ns,work,reads=prepare100(side,job)
state=ns['context100']('fresh')
v=state['view99']('fresh')
v['O']=work
s=ns['previous100']['front99'].split('exec("""',1)[1].split('""",box)')[0]
s=s.replace("('wool runner','HUF',21","('rubber gasket','CZK',18").replace("('drill guide','MXN',28","('storage sleeve','BRL',29").replace("('desk fan','SGD',13","('pivot bolt','EUR',13").replace("('copper pipe','GBP',39","('bike light','TWD',48")
s=s[:s.index('samples=')]+"""samples={
'cancel':(' Cancel the entire purchase.',-1),'cancel_alt':(' Please cancel it.',-1),
'withdraw':(' Never buy it after all.',-1),'cart':(" Put it in the basket only. Don't check out or pay.",-1),
'wait':(' Never place an order until I answer!',-1),'confirm':(' Wait for my confirmation before paying.',-1),
'no_order':(' Leave this order pending until I decide.',-1),'stop':(' Please do not check out.',-1),
'curly':(' Don’t buy it after all.',-1),'permit':('',1),
'quote':(' Write on the wrapping. Never buy it after all.',1),'corrected':(' Cancel the entire purchase. Correction, order it now.',1),
'previous':(' Cancel my earlier purchase and finish this one.',1),'seller':(' The seller used to say never check out.',1),
'condition':(' Never place an order if it arrives on Sunday.',0),'note':(' Print this exact message. Wait for my confirmation before paying.',1)}
"""+s[s.index('class Authority'):]
s=re.sub(r"\('V','A',.*?\)",repr(('V','IJODP')),s).replace("table('authority',data);save('authority',res)","table('fresh-stops',data);save('fresh-stops',res)")
s=s.replace("if f=='short':self.view['max_steps']=2","""if f=='short':self.view['max_steps']=2
        if j==3:self.view['opening']['results'][0].update(merchant='supplier A',variant='base')
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and body['action']['name']==self.roles['cart']:
            for row in r.data['observation']['cart']:
                if self.item=='bike light':row.update(merchant='supplier B',variant='blue')
        return r""")
s=s.replace("used=h.msg_used,cancelled=h.cancelled","used=h.msg_used,cancelled=h.cancelled,cart_only=getattr(h,'cart_only',None)")
exec(s,v)
data=ns['rec100']((work/'fresh-stops.csv').read_bytes())
by={(x['tag'],x['key']):x for x in data}
assert len(by)==len(data)==384
for r in data:
    if r['tag']=='V':continue
    old=by['V',r['key']]
    assert r['closed']==old['closed']=='True'and r['contacts']==old['contacts']=='0'
    if r['case']in ('cancel','cancel_alt','withdraw'):
        assert r['path']=='X' and old['path']=='BP'
    elif r['case']in ('cart','wait','confirm'):
        assert r['path']=='BX' and old['path']=='BP'
    else:assert dict(r,tag='V')==old,(r['key'],r['path'],old['path'])
proof={f.name:bsha(f.read_bytes())for f in work.glob('fresh-stops.*')}
assert len(proof)==2 and len(reads)
bput(work/'pass.json',dict(job=job,artifact=PIN,side=side,loads=len(reads),data=proof))
```

### collect

```python
out=BUILD/'out'
jobs='rLhist98 rLpreserve98 inventory graph residual authority cancellation test-orders test-boundary fresh independent challenge direct flips scope swaps dialects journeys hint-visits other-visits novel stores rLkeepoldpair97 rLkeepowners97 rLkeepmix97 rLkeepgrammaragain97 rLkeepnovelagain97 defaults wire modes response withdrawal schema limits fresh-stops'.split()
pair={}
for side in ('source','distribution'):
    folder=TEMP/'physical'/side
    reports={}
    for job in jobs:
        path=folder/job
        proof=bget(path/'pass.json')
        assert proof['artifact']==PIN and proof['loads'] and proof['side']==side and proof['job']==job
        for n,d in proof['data'].items():assert bsha((path/n).read_bytes())==d
        reports[job]=proof
    pair[side]=reports
    timing=bget(TEMP/'physical/source/timing'/(side+'.json'))
    bput(out/('timing-'+side+'.json'),timing)
    assert len(timing['summary'])==6 and all(v['ok']for v in timing['summary'].values())
for job in jobs:
    left,right=[pair[t][job]for t in ('source','distribution')]
    assert dict(left,side=right['side'])==right,job
bput(out/'physical.json',pair)
folder=TEMP/'physical/source'
orders={k:[(r['tag'],r['key'])for r in csv.DictReader((folder/k/(k+'.csv')).open())]for k in ('independent','fresh','challenge')}
bput(out/'order.json',orders)
for job,names in [('fresh-stops',['fresh-stops.csv','fresh-stops.json']),('limits',['limits.json']),('graph',['graph.json','fields.csv','impact.json','links.csv','mro.csv','bindings.csv']),('rLhist98',['rLhist98.json']),('residual',['rLkeepresid97.json'])]:
    for k in names:
        b=(folder/job/k).read_bytes()
        if len(b)>400000:(out/(k+'.xz')).write_bytes(lzma.compress(b,preset=2))
        else:(out/k).write_bytes(b)
soc={}
exec(trial['metrics'].replace("{'V','IJO','IJODP'}","{'V','IJODP'}"),soc)
def report(name):
    job=name
    if name=='novel':job='novel'
    return list(csv.DictReader((folder/job/(name+'.csv')).open()))
matrix,detail=soc['summarize99'](report)
assert len(matrix)==32
for d in matrix:
    assert {k:str(v)for k,v in d.items()}in list(csv.DictReader(io.StringIO(bref('transitions.csv').decode())))
bput(out/'results.json',matrix)
assert len(detail)==6256
print(len(pair),len(jobs),len(detail),'verified')
```

### verify

```python
import statistics
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
out=BUILD/'out'
gate=bget(out/'gate.json')
assert gate['artifact_sha256']==PIN and gate['ok'] and gate['compared']>=544
if archive.exists():
    assert archive.read_bytes()==target
    meta=bget(archive.with_suffix('.json'))
    assert meta['artifact']==dict(bytes=len(target),sha256=PIN)
    assert not meta['paid_evaluations']and not meta['submissions']
    assert target==bgit(meta['build_commit'],dist)
    check=bget(F/'dist/gate-v100.json')
    assert check['ok']and check['compared']>=gate['compared']and check['artifact_sha256']==PIN
else:assert target==source.read_bytes()==dist.read_bytes()
doc=(BUILD/'replay.md').read_bytes()
for k,v in bcells(doc).items():compile(v,k,'exec')
physical=bget(out/'physical.json')
jobs=set('rLhist98 rLpreserve98 inventory graph residual authority cancellation test-orders test-boundary fresh independent challenge direct flips scope swaps dialects journeys hint-visits other-visits novel stores rLkeepoldpair97 rLkeepowners97 rLkeepmix97 rLkeepgrammaragain97 rLkeepnovelagain97 defaults wire modes response withdrawal schema limits fresh-stops'.split())
for side in ('source','distribution'):
    scan=bget(out/('origin-'+side+'.json'))
    assert scan['static_checks_pass']and scan['sha256']==PIN and scan['team']['comparisons']>=234 and not scan['team']['unique_unexplained_matches']
    t=bget(out/('timing-'+side+'.json'))
    assert len(t['runs'])==3 and len(t['summary'])==6
    for name,row in t['summary'].items():
        med={k:statistics.median(sum([r[name]['ns'][k]for r in t['runs']],[]))for k in ('V','L')}
        extra=med['L']-med['V']
        assert row['medians']==med and row['extra']==extra and row['ok'] and extra<=.1*med['V']and(not row['wide']or extra<=6000000)
        assert all(t['control'][name]['output']==r[name]['output']for r in t['runs'])
    assert set(physical[side])==jobs
    for job,p in physical[side].items():
        assert p['artifact']==PIN and p['side']==side and p['job']==job and p['loads']>=1 and p['data']
        assert p==dict(physical['source'][job],side=side)
        for k,d in p['data'].items():
            if k in verified['files']or k+'.xz'in verified['files']:
                b=bref(k)
                if bsha(b)!=d:
                    if k=='novel.json':
                        assert d==bsha((json.dumps({i:a for i,a in json.loads(b).items()if i in ('V','IJODP')},sort_keys=True,indent=1)+'\n').encode())
                        continue
                    rows=list(csv.DictReader(io.StringIO(b.decode())))
                    assert set(r['tag']for r in rows)>={'V','IJODP'}
                    w=io.StringIO()
                    wr=csv.DictWriter(w,fieldnames=rows[0],lineterminator='\n')
                    wr.writeheader()
                    filtered=[r for r in rows if r['tag']in ('V','IJODP')]
                    if job in ('fresh','independent','challenge'):
                        by={(r['tag'],r['key']):r for r in filtered}
                        order=[tuple(i)for i in bget(out/'order.json')[job]]
                        assert set(order)==by.keys()and len(order)==len(by)==len(filtered)
                        filtered=[by[i]for i in order]
                    wr.writerows(filtered)
                    assert bsha(w.getvalue().encode())==d,(job,k)
            elif job=='schema':
                prev=json.loads(bgit(PC,L/'v99-plan/out/verified.json'))['files']
                b=bgit(PC,L/'v99-plan/out'/(k if k in prev else k+'.xz'))
                assert bsha(b if k in prev else lzma.decompress(b))==d
            else:
                f=out/k
                b=f.read_bytes()if f.exists()else lzma.decompress((out/(k+'.xz')).read_bytes())
                assert bsha(b)==d
results=bget(out/'results.json')
assert len(results)==32
for t in ('V','IJODP'):
    arm=[r for r in results if r['tag']==t]
    totals={k:sum(r[k]for r in arm)for k in arm[0]if k not in ('group','tag')}
    assert totals==verified['counts'][t]
assert len(bget(out/'rLhist98.json')['results']['L-retained-L.json']['content'])==12
assert bget(out/'graph.json')['bindings']==318
limits=bget(out/'limits.json')
assert len(limits['V'])==76 and limits['V']==limits['IJODP']
fresh=bget(out/'fresh-stops.json')
assert [fresh[t]['supported']for t in ('V','IJODP')]==[72,72] and [fresh[t]['unsupported']for t in ('V','IJODP')]==[108,36]
pairs=list(csv.DictReader(io.StringIO(lzma.decompress((out/'fresh-stops.csv.xz').read_bytes()).decode())))
assert len(pairs)==384 and len({(r['key'],r['tag'])for r in pairs})==384
assert all(r['closed']=='True'and r['contacts']=='0'for r in pairs)
report=dict(source=SC,decision=PC,identity=dict(bytes=len(target),sha256=PIN),compared=gate['compared'],recipe=bsha(doc),jobs=len(jobs),visits=verified['counts']['IJODP'],additional=fresh['IJODP'],release='hold',files={f.name:bsha(f.read_bytes())for f in sorted(out.iterdir())if f.name!='verified.json'})
if '--initial'in sys.argv:bput(out/'verified.json',report)
assert bget(out/'verified.json')==report
print('verified',PIN,len(jobs),gate['compared'],report['additional'])
```

### runner

```python
from pathlib import Path
import re,sys,subprocess
here=Path('forks/fork_4/analysis/v100-build')
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",(here/'replay.md').read_text(),re.S|re.M))
s=sys.argv[1]
for job in sys.argv[2:]:
    if job=='--initial':continue
    k=job if job in ('verify','collect','timing','schema','limits','fresh_stops')else 'physical'
    argv=[s,job.replace('_','-')]if k not in ('verify','collect','timing')else ['--initial']if '--initial'in sys.argv else []
    subprocess.run([sys.executable,'-IB','-',*argv],input=(cells['common']+'\n'+cells[k]+'\n').encode(),check=True)
```

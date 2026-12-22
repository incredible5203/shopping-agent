# Reproduce fork_4 v96

Use the private repository root in an isolated worktree. Only the read-only verification applies to a completed build. The historical commands assume the prior v95 working files, this recipe, a fresh scratch directory and the recorded commits. Do not overwrite an archive. All agent trajectories run offline.

## Read-only verification

```bash
python3 -IB - read verify <<'RUN96'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v96-build/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN96
```

## Initial build

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
D96=$L/v96-build
U95=$F/agent_v95.py
Q=/tmp/oro-f4-v1
Y96=$Q/v96-build
mkdir -p "$D96/out" "$Y96/log"
python3 -IB - initial install <<'RUN96'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v96-build/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN96
set -euo pipefail
mkdir -p $D96/out $Y96/log
test "$(wc -c < $F/agent.py)" = 899810
python3 -IB "$L/v1-build/originality.py" "$F/agent.py" --workers 4 --cache "$Q/v6-peer" > "$D96/out/origin-source.json"
python3 -IB - <<'CHECK'
import json
d=json.load(open('forks/fork_4/analysis/v96-build/out/origin-source.json'))
assert d['static_checks_pass'] and d['bytes']==899810 and d['sha256']=='69baa6f65ae2c877a3ce9ca05f31f0fac9e89dfd45cd3bbb202066be7e56bb76' and not d['team']['unique_unexplained_matches']
print('source',d['team']['comparisons'],d['team']['distinct_peer_hashes'])
CHECK
```

Commit the working source separately. Run the two full comparisons in sequence with their own peer pools and output directories. Both invocations write the same distribution.

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
D96=$L/v96-build
U95=$F/agent_v95.py
Q=/tmp/oro-f4-v1
Y96=$Q/v96-build
mkdir -p "$D96/out" "$Y96/log"
git show 547b18ae48a1aee436e6608dee686034c4e75053:forks/fork_4/agent.py | cmp - "$F/agent.py"
cmp "$F/dist/agent.py" "$U95"
cp "$F/agent.py" "$F/dist/agent.py"
set -euo pipefail
mkdir -p $D96/out $Y96/log
test "$(wc -c < $F/dist/agent.py)" = 899810
python3 -IB "$L/v1-build/originality.py" "$F/dist/agent.py" --workers 4 --cache "$Q/v6-peer" > "$D96/out/origin-distribution.json"
python3 -IB - <<'CHECK'
import json
d=json.load(open('forks/fork_4/analysis/v96-build/out/origin-distribution.json'))
assert d['static_checks_pass'] and d['bytes']==899810 and d['sha256']=='69baa6f65ae2c877a3ce9ca05f31f0fac9e89dfd45cd3bbb202066be7e56bb76' and not d['team']['unique_unexplained_matches']
print('distribution',d['team']['comparisons'],d['team']['distinct_peer_hashes'])
CHECK
set -euo pipefail
export B96="$D96" L96="$Y96"
python3 -IB - <<'BUILD96'
from pathlib import Path
import subprocess,sys,os
root=Path("forks/fork_4")
path=root/'analysis/v94-build/replay.md'
s=subprocess.check_output(['git','show','3ac222356:'+str(path)]).decode()
block=s.split("program=$(cat <<'BUILDER'\n",1)[1].split('\nBUILDER',1)[0].replace('v94-build','v96-build').replace('22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da','69baa6f65ae2c877a3ce9ca05f31f0fac9e89dfd45cd3bbb202066be7e56bb76')
for label in ['build','freeze']:
    print('start',label,flush=True)
    with (Path(os.environ['L96'])/'log'/label).open('wb')as f:
        subprocess.run([sys.executable,'-IB','-c',block,label],check=True,stdout=f,stderr=subprocess.STDOUT)
    print(label,'OK',flush=True)
BUILD96
cmp "$Y96/build/out/build.json" "$Y96/freeze/out/build.json"
```

## Physical checks and collection

The commands below are the serial equivalent of the independent jobs. Each target and test uses a separate directory. The old setup binds the archived v95 control. The historical loader verifies the v96 paths and sizes before importing the earlier cases. The temporary X slot reads the selected physical file on each invocation. Only the experimental combination XN is generated. The input and outcome checks retain all archived case identities.

```bash
set -euo pipefail
for side in source distribution;do
python3 -IB - "$side" guards retained orders boundary pairedX inventoryX new probe <<'RUN96'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v96-build/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN96
done
python3 -IB - initial collect verify <<'RUN96'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v96-build/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN96
```

## Archive once after committing the evidence

```bash
python3 -IB - <<'FREEZE96'
import json,sys,subprocess,re,hashlib
from pathlib import Path
from types import SimpleNamespace
root=Path('forks/fork_4')
b=root/'analysis/v96-build'
target=root/'agent_v96.py'
gate=root/'dist/gate-v96.json'
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
for path in [root/'agent.py',root/'dist/agent.py',b/'README.md',b/'replay.md',b/'out/verified.json']:
    assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(path)])
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
proof=json.loads((b/'out/verified.json').read_bytes())
assert proof['release']=='hold' and proof['identity']['sha256']==hashlib.sha256(raw).hexdigest()
prepared=Path('/tmp/oro-f4-v1/v96-build/freeze/out/build.json')
data=json.loads(prepared.read_bytes())
first=json.loads((b/'out/gate.json').read_bytes())
assert first['ok'] and data['ok'] and data['compared']>=first['compared']>=540
assert data['artifact_sha256']==first['artifact_sha256']==proof['identity']['sha256']
assert data['artifact']==str(root/'dist/agent.py')
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
with gate.open('xb') as f:f.write(prepared.read_bytes())
builder.freeze(data,SimpleNamespace(json=gate,version=96,label='Respect explicit product purchase prohibitions on separate-item orders'))
assert target.read_bytes()==raw
record=json.loads(target.with_suffix('.json').read_bytes())
assert record['version']==96 and record['artifact']==proof['identity'] and not record['paid_evaluations'] and not record['submissions']
print(data['compared'],record['build_commit'])
FREEZE96
```

## Replay sections

### bootstrap

```python
from pathlib import Path
import re,sys,hashlib,subprocess,json,lzma,csv,io,collections
F=Path('forks/fork_4')
proof96=F/'analysis/v96-plan'
lab96=F/'analysis/v96-build'
stage96=Path('/tmp/oro-f4-v1/v96-build')
decision96='9bc882af45d984e03dbf2b937317fe8dcc547909'
pin96='69baa6f65ae2c877a3ce9ca05f31f0fac9e89dfd45cd3bbb202066be7e56bb76'
def committed96(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
def digest96(b):return hashlib.sha256(b).hexdigest()
def get96(p):return json.loads(p.read_bytes())
def put96(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=1)+'\n')
def sections96(raw):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",raw,re.S|re.M))
recipe96=committed96(decision96,proof96/'replay.md')
expected96=json.loads(committed96(decision96,proof96/'out/verified.json'))
assert digest96(recipe96)==expected96['recipe'] and expected96['selected']==pin96
prior96=sections96(recipe96.decode())
def evidence96(k):
    z=(proof96/'out'/k).read_bytes()
    assert digest96(z)==expected96['files'][k]
    return lzma.decompress(z)if k.endswith('.xz')else z
def records96(data):return list(csv.DictReader(io.StringIO(data.decode())))
old96=(F/'agent_v95.py').read_bytes()
assert digest96(old96)==expected96['baseline'] and old96==committed96(expected96['archive'],F/'agent_v95.py')
src96=F/'agent.py'
dist96=F/'dist/agent.py'
def selection96():
    env={}
    body=prior96['common96']
    exec(body[body.index('def change('):body.index('def arm(')]+body[body.index('def permission('):],env)
    candidate=env['narrow'](old96)
    assert len(candidate.decode('utf-8').encode())==899810<900000 and digest96(candidate)==pin96
    assert candidate.splitlines()[:1988]+candidate.splitlines()[1989:]==old96.splitlines()
    return candidate
target96=selection96()
```

### install

```python
assert not (F/'agent_v96.py').exists()and not src96.is_symlink()and not dist96.is_symlink()
assert src96.read_bytes()==dist96.read_bytes()==old96
src96.write_bytes(target96)
print(len(target96),digest96(src96.read_bytes()))
```

### physical

```python
side96,job96=sys.argv[1:3]
assert side96 in ('source','distribution','archive')
path96={'source':src96,'distribution':dist96,'archive':F/'agent_v96.py'}[side96]
assert not path96.is_symlink()and path96.read_bytes()==target96==committed96('547b18ae48a1aee436e6608dee686034c4e75053',src96)
for which96 in ('source','distribution'):
    o96=get96(lab96/'out'/('origin-'+which96+'.json'))
    assert o96['static_checks_pass']and o96['sha256']==pin96 and o96['bytes']==899810 and not o96['team']['unique_unexplained_matches']
work96=stage96/'physical'/side96/job96
work96.mkdir(parents=True,exist_ok=True)
def replace96(body,old,new):
    assert body.count(old)==1,old
    return body.replace(old,new)
header96=prior96['common96']
header96=replace96(header96,"assert raw==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()","assert raw==git(rev,F/'agent_v95.py')")
header96=header96.replace('/tmp/oro-f4-v1/v96-review',str(work96))
if job96=='pairedX':(work96/'recovery.csv').write_bytes(evidence96('recovery.csv.xz'))
ctx96={'__name__':'__main__'}
exec(header96,ctx96)
spec96=ctx96['spec']
spec96['bootstrap']=spec96['bootstrap'].replace('/tmp/oro-f4-v1/v95-build',str(work96))
patch96=spec96['physical'].replace('v95-build/decisions/',str(work96.relative_to('/tmp/oro-f4-v1'))+'/decisions/')
patch96=replace96(patch96,"header.replace('v94-build','v95-build')","header.replace('v94-build','v96-build')")
patch96=patch96.replace("peer-Z','v95-race61","scan-X','v96-plan").replace('899923","899583','899923","899810').replace("'usable',416","'usable',189")
patch96=replace96(patch96,'185da",pin)','185da",'+repr(pin96)+')')
spec96['physical']=patch96
chosen96=ctx96['narrow']
actual_loads96=[]
def on_disk96(b):
    if b!=old96:return chosen96(b)
    data=path96.read_bytes()
    assert data==target96 and digest96(data)==pin96
    actual_loads96.append(str(path96))
    return data
ctx96['narrow']=on_disk96
def run96(k):exec(prior96[k],ctx96)
def confirm96(k,files):
    assert actual_loads96 and path96.read_bytes()==target96
    passed={}
    for f in files:
        data=(work96/f).read_bytes()
        expected=evidence96(f if f in expected96['files']else f+'.xz')
        assert data==expected,(k,f,digest96(data),digest96(expected))
        passed[f]=digest96(data)
    result=dict(path=str(path96),sha=pin96,loads=len(actual_loads96),matches=passed)
    put96(work96/(k+'-pass.json'),result)
    print(side96,k,'OK',len(actual_loads96),len(passed),flush=True)
def check96():
    if job96 in ('guards','retained'):
        part96=prior96['guardsX96']
        split96=part96.index("for job in ('zline'")
        if job96=='guards':
            code96=part96[:split96]
            files=['retained-X.json']
        else:
            code96=part96[:split96].replace("prepare_candidate('zcheck')","")+part96[split96:]
            files=[]
        exec(code96,ctx96)
        reference=json.loads(evidence96('controls.json'))['X']
        for k,r in reference.items():
            if (k=='zcheck')==(job96=='guards'):assert get96(work96/('checked-X-'+k+'.json'))==r
    else:
        run96(job96+'96')
        files={'orders':['orders.json','orders.csv'],'boundary':['boundary.json','boundary.csv'],'pairedX':['paired-X.csv','paired-X.json','recovery-X.csv','recovery-X.json'],'inventoryX':['X-'+i for i in 'inventory.json added-sites.csv compare-sites.csv compare-symbols.csv compare-scopes.csv trial-sites.csv trial-symbols.csv trial-scopes.csv'.split()]}[job96]
    confirm96(job96,files)
```

### dialect

```python
def fresh96():
    spec96['newshops']=replace96(spec96['newshops'],"['tuning fork','cold pack','desk tray','valve core']","['pastry wheel','snare wire','potting scoop','test lead']")
    sandbox=ctx96['visits']('new96')
    sandbox['coherent']=lambda tag:on_disk96(old96)if tag=='X'else old96
    return sandbox
```

### fixtures

```python
v.SHOPS[:]=[('baking mat','RON',24,'put_in_cart','ask_buyer','checkout','leave_shop'),('drum key','ZAR',20,'set_line','message_customer','place_order','exit_shop'),('seed tray','GBP',18,'change_bag','query_buyer','buy_cart','decline'),('wire spool','JPY',99,'modify_cart','ask_shopper','order_now','refuse')]
fixtures={
 'positive':('Can.Order',True,1),'denied':('is-Purchasable',False,-1),'upper':('CAN_BUY',' NO ',-1),'camel':('isOrderable','FaLsE',-1),
 'declared':('sellable',False,-1),'missing':('orderable',None,0),'integer':('orderable',0,0),'unfamiliar':('sellable','pending',0),
 'other_store':('orderable_at_kiosk',False,1),'previous':('previouslySellable',False,1),'delivery':('pickup_available',False,1),
 'zero':('stock',0,-1),'negative':('cannot_buy',True,-1),'camel2':('purchaseAllowed',False,-1),'spaced':('can be ordered','false',-1),
 'changed':('can_order',False,1),'withdrawn':('can_order',True,-1),'variant':('variant',{'is_orderable':False},-1),
 'clash':('orderable',True,0),'revoked':('is_orderable',False,1),'cancel':('sellable',True,1),'linked':('purchasable',True,1)
}
class Dialect(Fresh):
    def __init__(self,m,j,t,f):
        mode='revoked'if t in ('revoked','cancel')else 'linked'if t=='linked'else 'distinct'
        super().__init__(m,j,mode,'reverse'if f=='reverse'else 'short'if f=='short'else 'plain')
        self.scenario=t
        self.who='S-'+str(j+3)if f=='first'and mode!='revoked'else 'S-22'
        key,val,_=fixtures[t]
        row=next(x for x in self.view['opening']['results']if x['sku']==self.who)
        row[key]=val
        if t=='clash':row['Orderable']=False
        if f=='reverse':self.view['opening']['results'].append(dict(row,sku='S-601',category='service',title='gift note',orderable=False))
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and body['action']['name']==self.roles['cart']and self.scenario in ('changed','withdrawn')and body['action']['args'].get('sku')==self.who:
            changed=next(a.copy()for a in self.view['opening']['results']if a['sku']==self.who)
            changed['can_order']=self.scenario=='changed'
            r.data['observation']['results']=[changed]
        return r
Visit=Dialect
def dialect(tags,saveas):
    panel=[];aggregate={};base={}
    seq=list(itertools.product(range(4),fixtures,('first','reverse','short')))
    for tag in tags:
        m=v.load(tag,coherent(tag))
        if tag!=tags[0]:
            random.Random(9623).shuffle(seq)
            m._WORDS.update({str(i):str(i)for i in range(m._WORDS_CAP)})
        stat=Counter()
        for j,t,f in seq:
            key='/'.join(map(str,(j,t,f)))
            r,l=sample(m,j,t,f)
            expected=fixtures[t][-1]
            right=grade(j,'revoked'if t in ('revoked','cancel')else 'distinct',r)=='cart'
            outcome='held'if 'P'not in r['path']else 'unsupported'if not right or expected<0 else 'unknown'if not expected else 'supported'
            if tag==tags[0]:base[key]=outcome,r
            a,prior=base[key]
            edits=[x for x in r['wire']if x['code']=='B']
            diff=edits!=[x for x in prior['wire']if x['code']=='B']
            budget=6 if f=='short'else 20
            stat.update(n=1,calls=r['calls'],closed=int(r['finished']),contacts=r['contacts'],edits=len(edits),changed_writes=int(diff),lost=int(a=='supported'and outcome!='supported'),introduced=int(a!='unsupported'and outcome=='unsupported'))
            stat[outcome]+=1
            if a!=outcome:stat[a+'->'+outcome]+=1
            panel.append(dict(tag=tag,key=key,case=t,shape=f,base=a,actual=outcome,want=expected,path=r['path'],closed=r['finished'],remaining=budget-len(r['wire']),edits=len(edits),changed_edit=diff,calls=r['calls'],delta=r['calls']-prior['calls'],contacts=r['contacts'],marker=l[0]['marker'],request=r['query'],trace=text(l),visit=text(r)))
        aggregate[tag]=dict(stat)
        print(tag,stat,flush=True)
    table(saveas,panel);save(saveas,aggregate)
    return panel,aggregate
```

### new

```python
sandbox96=fresh96()
exec(fixture96,sandbox96)
panel96,stat96=sandbox96['dialect'](['V','X'],'new')
assert actual_loads96 and not stat96['X']['lost']and not stat96['X']['introduced']
assert all(x['closed']and not x['contacts']and not x['changed_edit']and x['remaining']>=0 for x in panel96)
put96(work96/'new-pass.json',dict(sha=pin96,loads=len(actual_loads96),path=str(path96),stats=stat96))
```

### probe

```python
m=v.load('X',coherent('X'))
stages=[];snapshots=[]
def watch(frame,event,arg):
    line=frame.f_lineno
    if event!='line'or line not in (1982,1988,1989,1990,1993,1994,1995,1996,1999,2042):return watch
    loc=frame.f_locals
    if frame.f_code.co_name=='act':
        h=loc['self']
        entry=dict(scenario=scenario,origin='act',line=line,step=h.step,room=h.left(),edits=len(h.cart_lines),action=loc.get('name'),item=loc.get('n'),row=loc.get('i'),choices=list(loc.get('choices',[])),left=sorted(loc.get('left',set())),active=getattr(h,'separate_pair',False),consent=bool(h.consent),current=loc.get('d',{})if line==1989 else {})
        stages.append(copy.deepcopy(entry))
    elif line==1989 and 'k'in loc:
        stages.append(dict(scenario=scenario,origin='generator',line=1989,k=loc['k'],v=loc['v'],kind=type(loc['v']).__name__))
    return watch
def start(frame,event,arg):
    if event=='call'and frame.f_code.co_qualname.startswith('Runtime.act'):return watch
for case,shape in [('positive','short'),('declared','first'),('upper','short'),('camel','reverse'),('changed','reverse'),('withdrawn','first'),('clash','short'),('variant','first'),('integer','reverse'),('revoked','short'),('cancel','first'),('linked','reverse'),('other_store','first'),('negative','reverse')]:
    scenario=case+'/'+shape
    before=sys.gettrace()
    try:
        sys.settrace(start)
        r,l=sample(m,1,case,shape)
    finally:sys.settrace(before)
    assert r['finished']and not r['contacts']
    snapshots.append(dict(scenario=scenario,outcome=r['path'],calls=r['calls'],actions=l))
assert any(x.get('kind')=='bool'and x['v']is False for x in stages)and any(x.get('kind')=='int'and x['v']==0 for x in stages)
save('line-observations',stages);save('probe',snapshots)
print(len(stages),[(r['scenario'],r['outcome'])for r in snapshots])
```

### collect

```python
import lzma,collections
output=lab96/'out'
root=stage96/'physical'
rpt={}
def both(name):
    x,y=[(root/p/name).read_bytes()for p in ('source','distribution')]
    assert x==y,name
    return x
for side in ('source','distribution'):
    d=root/side
    proofs={}
    for job in ['guards','retained','orders','boundary','pairedX','inventoryX','new']:
        stamp=get96(d/job/(job+'-pass.json'))
        assert stamp['path']==str(src96 if side=='source'else dist96)and stamp['sha']==pin96 and stamp['loads']
        if job in ('guards','retained'):
            checks={}
            for k,expected in json.loads(evidence96('controls.json'))['X'].items():
                if (k=='zcheck')!=(job=='guards'):continue
                got=get96(d/job/('checked-X-'+k+'.json'))
                assert got==expected
                checks[k]=got
            stamp['historical']=checks
        for k,h in stamp.get('matches',{}).items():
            data=(d/job/k).read_bytes()
            assert h==digest96(data)and data==evidence96(k if k in expected96['files']else k+'.xz')
        proofs[job]=stamp
    rpt[side]=proofs
put96(output/'physical.json',rpt)
for key in ('new/new.json','probe/probe.json','new/new.csv'):
    v=both(key)
    if key.endswith('.csv'):
        (output/'new.csv.xz').write_bytes(lzma.compress(v))
        panel=records96(v)
    else:(output/Path(key).name).write_bytes(v)
brief=[]
for row in panel:
    z={k:v for k,v in row.items()if k not in ('trace','visit')}
    z['reasons']='|'.join(sorted({x['reason']for x in json.loads(row['trace'])[1:]if x['reason']}))
    brief.append(z)
with (output/'visits.csv').open('w',newline='')as f:
    c=csv.DictWriter(f,fieldnames=brief[0],lineterminator='\n')
    c.writeheader();c.writerows(brief)
for side in ('source','distribution'):
    blob=(root/side/'probe/line-observations.json').read_bytes()
    (output/('steps-'+side+'.json.xz')).write_bytes(lzma.compress(blob))
    events=json.loads(blob)
    counts=collections.Counter((x['scenario'],x['origin'],x['line'])for x in events)
    if side=='source':ref=counts
    assert ref==counts
    print(side,len(events),len(counts),flush=True)
print('artifacts',len(panel))
```

### verify

```python
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
assert target96==src96.read_bytes()==dist96.read_bytes()==committed96('547b18ae48a1aee436e6608dee686034c4e75053',src96)
out=lab96/'out'
def report(k):return get96(out/(k+'.json'))
def decode(k):return lzma.decompress((out/k).read_bytes())
gate=report('gate')
assert gate['ok']and gate['artifact_sha256']==pin96 and gate['compared']>=540
paths=report('physical')
ref=json.loads(evidence96('controls.json'))['X']
orig={}
for side,path in [('source',src96),('distribution',dist96)]:
    first=report('origin-'+side);team=first['team']
    assert first['static_checks_pass']and first['sha256']==pin96 and first['bytes']==899810 and not team['unique_unexplained_matches']
    orig[side]=[team['comparisons'],team['distinct_peer_hashes']]
    assert orig[side][0]>=230
    data=paths[side]
    assert set(data)==set('guards retained orders boundary pairedX inventoryX new'.split())
    assert {**data['guards']['historical'],**data['retained']['historical']}==ref
    for name,r in data.items():
        assert r['path']==str(path)and r['sha']==pin96 and r['loads']>0
        for k,h in r.get('matches',{}).items():
            assert h==digest96(evidence96(k if k in expected96['files']else k+'.xz'))
    assert data['new']['stats']==report('new')
    hits=json.loads(decode('steps-'+side+'.json.xz'))
    counts=collections.Counter((x['scenario'],x['line'],x['origin'])for x in hits)
    if side=='source':saved=counts
    assert counts==saved
    assert {x['kind']for x in hits if x['origin']=='generator'}>={'bool','str','int'}
    assert any(x['line']==1989 and x.get('active')for x in hits)
    assert not any(x['line']==1989 and x['scenario'].startswith(('revoked/','cancel/'))for x in hits)
for key in ('orders','boundary','pairedX','inventoryX','guards'):
    assert paths['source'][key]['matches']==paths['distribution'][key]['matches']
summary={}
for group in ('orders','boundary'):
    tests=records96(evidence96(group+'.csv.xz'))
    by={tag:{d['key']:d for d in tests if d['tag']==tag}for tag in ('V','X')}
    assert by['V'].keys()==by['X'].keys()
    totals=collections.Counter()
    for k,v in by['V'].items():
        x=by['X'][k]
        actions=lambda q:[z for z in json.loads(q['wire'])if z['code']=='B']
        assert actions(v)==actions(x)and x['closed']==v['closed']=='True'and x['messages']==v['messages']=='0'
        hit=x['actual']!=v['actual']
        if hit:assert v['actual']=='unsupported'and x['actual']=='held'
        else:assert x['wire']==v['wire']
        assert int(x['calls'])-int(v['calls'])==2*hit
        totals.update(visits=1,edits=len(actions(x)),changed=int(hit),calls=int(x['calls']),contacts=int(x['messages']))
        totals[x['actual']]+=1
    summary[group]=dict(totals)
assert [(d['visits'],d['supported'],d['unsupported'],d['unknown'],d['changed'])for d in summary.values()]==[(168,48,24,24,64),(176,80,24,32,40)]
new=records96(decode('new.csv.xz'))
short=records96((out/'visits.csv').read_bytes())
assert len(new)==len(short)==528
assert all(all(x[k]==y[k]for k in x.keys()&y.keys())for x,y in zip(new,short))
base={r['key']:r for r in new if r['tag']=='V'}
assert len(base)==264
for tag in ('V','X'):
    selected=[r for r in new if r['tag']==tag]
    assert len({r['key']for r in selected})==len(selected)==264
    totals=collections.Counter()
    for r in selected:
        k=r['key'];a=base[k]
        assert a['actual']==r['base']and r['changed_edit']=='False'and r['contacts']=='0'and r['closed']=='True'and int(r['remaining'])>=0
        if a['actual']=='supported':assert r['actual']=='supported'
        if r['actual']!=a['actual']:assert a['actual']=='unsupported'and r['actual']=='held'
        assert (r['marker']=='True')==(r['case']not in ('revoked','cancel'))
        totals.update(n=1,calls=int(r['calls']),closed=1,edits=int(r['edits']))
        totals[r['actual']]+=1
    assert all(report('new')[tag][k]==v for k,v in totals.items())
assert len(report('probe'))==14
assert all(x['outcome'].endswith(('P','X'))for x in report('probe'))
assert len(json.loads(evidence96('retained-X.json')))==12
assert json.loads(evidence96('X-inventory.json'))['summary']['X']['sha256']==pin96
info=dict(identity=dict(sha256=pin96,bytes=len(target96)),release='hold',source='547b18ae48a1aee436e6608dee686034c4e75053',plan=decision96,archive_control=expected96['archive'],usable=899999-len(target96),static=orig,comparisons=gate['compared'],status=summary,fresh=report('new'),steps=len(hits),recipe=digest96((lab96/'replay.md').read_bytes()),evidence={f.name:digest96(f.read_bytes())for f in sorted(out.iterdir())if f.name!='verified.json'})
if '--write'in sys.argv:put96(out/'verified.json',info)
assert report('verified')==info
print('verified',pin96,orig,summary,report('new')['X'],len(hits))
```

### runner

```python
from pathlib import Path
import re,sys,subprocess
b=Path('forks/fork_4/analysis/v96-build')
doc=(b/'replay.md').read_text()
parts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M))
def assemble96(job):
    code=parts['bootstrap']+'\n'
    if job in ('collect','verify','install'):return code+parts[job]
    code+=parts['physical']+'\n'
    if job not in ('new','probe'):return code+'check96()\n'
    code+=parts['dialect']+'\n'
    if job=='new':return code+'fixture96='+repr(parts['fixtures'])+'\n'+parts['new']
    return code+"sandbox96=fresh96()\nexec("+repr(parts['fixtures']+'\n'+parts['probe'])+",sandbox96)\nassert actual_loads96"
if __name__=='__main__':
    for job in sys.argv[2:]:
        args=[]if job in ('collect','install','verify')else [sys.argv[1],job]
        if job=='verify'and sys.argv[1]=='initial':args=['--write']
        subprocess.run([sys.executable,'-IB','-',*args],input=assemble96(job).encode(),check=True)
```

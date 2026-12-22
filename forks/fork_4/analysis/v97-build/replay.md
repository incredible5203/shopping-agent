# Reproduce fork_4 v97

Run at the private repository root. Only read-only verification applies to this completed build. The initial workflow requires an isolated worktree at the previous freeze with the pinned plan, the archived inputs and this recipe. Use empty scratch and output paths, the same peers and Python environment. No live service or paid model is needed.

## Read-only verification

```bash
python3 -IB - read verify <<'RUN97'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v97-build/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN97
```

## Initial checks and installation

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
D97=$L/v97-build
U96=$F/agent_v96.py
Q=/tmp/oro-f4-v1
Y97=$Q/v97-build
mkdir -p "$D97/out" "$Y97/log"
python3 -IB - verify <<'RUN97'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v97-plan/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN97
python3 -IB - <<'SET97'
from pathlib import Path
import sys,re,io,os,lzma,csv,json,hashlib,subprocess,collections
F=Path('forks/fork_4')
B=F/'analysis/v97-build'
O=B/'out'
P=F/'analysis/v97-plan'
T=Path('/tmp/oro-f4-v1/v97-build')
source=F/'agent.py'
dist=F/'dist/agent.py'
archive=F/'agent_v97.py'
prev=F/'agent_v96.py'
decision='193c5efc610929eb002b156a7dedbb200f88fc73'
pin='55e768f47c2845201a6b4631f341b808ba2f05f071e3d42353829c5f886082e2'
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
trial={'raw97':base}
exec(s[s.index('def edit97('):s.index('def view97(')],trial)
target=trial['trial97']('AB')
assert len(target.decode().encode())==899975<900000 and sha(target)==pin
assert [i for i,(l,r)in enumerate(zip(base.splitlines(),target.splitlines(),strict=True),1)if l!=r]==[1989]
assert target.decode().splitlines()[1988]==json.loads(evidence('logic.json'))['new']
assert not archive.exists()and not source.is_symlink()and not dist.is_symlink()
assert base==source.read_bytes()==dist.read_bytes()
source.write_bytes(target)
print(len(target),sha(source.read_bytes()))
SET97
set -euo pipefail
mkdir -p $D97/out $Y97/log
test "$(wc -c < $F/agent.py)" = 899975
python3 -IB "$L/v1-build/originality.py" "$F/agent.py" --workers 4 --cache "$Q/v6-peer" > "$D97/out/origin-source.json"
python3 -IB - <<'CHECK'
import json
d=json.load(open('forks/fork_4/analysis/v97-build/out/origin-source.json'))
assert d['static_checks_pass'] and d['bytes']==899975 and d['sha256']=='55e768f47c2845201a6b4631f341b808ba2f05f071e3d42353829c5f886082e2' and not d['team']['unique_unexplained_matches']
print('source',d['team']['comparisons'],d['team']['distinct_peer_hashes'])
CHECK
```

Commit the working source separately before the two full builder passes. Each pass reads its own comparison material. The two paths should retain identical bytes.

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
D97=$L/v97-build
U96=$F/agent_v96.py
Q=/tmp/oro-f4-v1
Y97=$Q/v97-build
mkdir -p "$D97/out" "$Y97/log"
git show 4993503a7dc4d381b7064da32943e0ca43547bea:forks/fork_4/agent.py | cmp - "$F/agent.py"
cmp "$F/dist/agent.py" "$U96"
cp "$F/agent.py" "$F/dist/agent.py"
set -euo pipefail
mkdir -p $D97/out $Y97/log
test "$(wc -c < $F/dist/agent.py)" = 899975
python3 -IB "$L/v1-build/originality.py" "$F/dist/agent.py" --workers 4 --cache "$Q/v6-peer" > "$D97/out/origin-distribution.json"
python3 -IB - <<'CHECK'
import json
d=json.load(open('forks/fork_4/analysis/v97-build/out/origin-distribution.json'))
assert d['static_checks_pass'] and d['bytes']==899975 and d['sha256']=='55e768f47c2845201a6b4631f341b808ba2f05f071e3d42353829c5f886082e2' and not d['team']['unique_unexplained_matches']
print('distribution',d['team']['comparisons'],d['team']['distinct_peer_hashes'])
CHECK
set -euo pipefail
export B97="$D97" L97="$Y97"
python3 -IB - <<'BUILD97'
from pathlib import Path
import subprocess,sys,os
root=Path("forks/fork_4")
path=root/'analysis/v94-build/replay.md'
s=subprocess.check_output(['git','show','3ac222356:'+str(path)]).decode()
block=s.split("program=$(cat <<'BUILDER'\n",1)[1].split('\nBUILDER',1)[0].replace('v94-build','v97-build').replace('22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da','55e768f47c2845201a6b4631f341b808ba2f05f071e3d42353829c5f886082e2')
for label in ['build','freeze']:
    print('start',label,flush=True)
    with (Path(os.environ['L97'])/'log'/label).open('wb')as f:
        subprocess.run([sys.executable,'-IB','-c',block,label],check=True,stdout=f,stderr=subprocess.STDOUT)
    print(label,'OK',flush=True)
BUILD97
cmp "$Y97/build/out/build.json" "$Y97/freeze/out/build.json"
```

## Physical comparisons

The commands give the serial equivalent of the independent checks. Each job has a separate scratch directory. The old controls use the committed archive. The selected AB slot reads the indicated physical file every time. Competing branches are reconstructed only within the offline test. Verify the fresh observations and case keys from both paths and recompute the graph using the selected inventory.

```bash
set -euo pipefail
for side in source distribution;do
python3 -IB - "$side" retained97 legacy97 challenge97 new97 inv97 orders97 boundary97 grammaragain97 novelagain97 direct97 oldpair97 stop97 flow97 mix97 owners97 graph97 resid97 probe97 independent <<'RUN97'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v97-build/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN97
done
python3 -IB - initial collect verify <<'RUN97'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v97-build/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN97
```

## Freeze once from committed evidence

```bash
python3 -IB - <<'FREEZE97'
import json,sys,subprocess,re,hashlib
from pathlib import Path
from types import SimpleNamespace
root=Path('forks/fork_4')
b=root/'analysis/v97-build'
target=root/'agent_v97.py'
gate=root/'dist/gate-v97.json'
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
for path in [root/'agent.py',root/'dist/agent.py',b/'README.md',b/'replay.md',b/'out/verified.json']:
    assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(path)])
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
proof=json.loads((b/'out/verified.json').read_bytes())
assert proof['release']=='hold' and proof['identity']['sha256']==hashlib.sha256(raw).hexdigest()
prepared=Path('/tmp/oro-f4-v1/v97-build/freeze/out/build.json')
data=json.loads(prepared.read_bytes())
first=json.loads((b/'out/gate.json').read_bytes())
assert first['ok'] and data['ok'] and data['compared']>=first['compared']>=540
assert data['artifact_sha256']==first['artifact_sha256']==proof['identity']['sha256']
assert data['artifact']==str(root/'dist/agent.py')
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
with gate.open('xb') as f:f.write(prepared.read_bytes())
builder.freeze(data,SimpleNamespace(json=gate,version=97,label='Respect both positive and negative purchase flags on separate items'))
assert target.read_bytes()==raw
record=json.loads(target.with_suffix('.json').read_bytes())
assert record['version']==97 and record['artifact']==proof['identity'] and not record['paid_evaluations'] and not record['submissions']
print(data['compared'],record['build_commit'])
FREEZE97
```

## Sections

### common

```python
from pathlib import Path
import sys,re,io,os,lzma,csv,json,hashlib,subprocess,collections
F=Path('forks/fork_4')
B=F/'analysis/v97-build'
O=B/'out'
P=F/'analysis/v97-plan'
T=Path('/tmp/oro-f4-v1/v97-build')
source=F/'agent.py'
dist=F/'dist/agent.py'
archive=F/'agent_v97.py'
prev=F/'agent_v96.py'
decision='193c5efc610929eb002b156a7dedbb200f88fc73'
pin='55e768f47c2845201a6b4631f341b808ba2f05f071e3d42353829c5f886082e2'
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
trial={'raw97':base}
exec(s[s.index('def edit97('):s.index('def view97(')],trial)
target=trial['trial97']('AB')
assert len(target.decode().encode())==899975<900000 and sha(target)==pin
assert [i for i,(l,r)in enumerate(zip(base.splitlines(),target.splitlines(),strict=True),1)if l!=r]==[1989]
assert target.decode().splitlines()[1988]==json.loads(evidence('logic.json'))['new']
```

### physical

```python
side,job=sys.argv[1:3]
assert side in ('source','distribution','archive')
path={'source':source,'distribution':dist,'archive':archive}[side]
assert not path.is_symlink()and path.read_bytes()==target==git('4993503a7dc4d381b7064da32943e0ca43547bea',source)
for key in ('source','distribution'):
    scan=get(O/('origin-'+key+'.json'))
    assert scan['static_checks_pass']and scan['bytes']==899975 and scan['sha256']==pin and not scan['team']['unique_unexplained_matches']
work=T/'physical'/side/job
work.mkdir(parents=True,exist_ok=True)
def sub(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)
header=sub(cells['common'],"assert raw97==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()","assert raw97==git97(freeze97,F/'agent_v96.py')")
header=sub(header,'/tmp/oro-f4-v1/v97-review',str(work))
header=sub(header,'control97=history97(','''cells97['bootstrap']=cells97['bootstrap'].replace("/tmp/oro-f4-v1/v96-build",str(area97/"previous"))
control97=history97(''')
ctx={'__name__':'__main__'}
exec(header,ctx)
loads=[]
def readpath(tag):
    if tag!='AB':return ctx['simulate'](tag)
    b=path.read_bytes()
    assert b==target and sha(b)==pin
    loads.append(str(path))
    return b
history=ctx['history97']
def selected_history(group):
    obj=history(group)
    spec=obj['ctx96']['spec']
    extra="""newheader=newheader.replace('v96-build','v97-build').replace("scan-X','v96-plan","origin-AB','v97-plan").replace('899810','899975').replace("'usable',189","'usable',24").replace('69baa6f65ae2c877a3ce9ca05f31f0fac9e89dfd45cd3bbb202066be7e56bb76','55e768f47c2845201a6b4631f341b808ba2f05f071e3d42353829c5f886082e2')
"""
    spec['physical']=sub(spec['physical'],'histfile.write_text(',extra+'histfile.write_text(')
    return obj
if job in ('hist97','retained97'):ctx['history97']=selected_history
ctx['simulate']=ctx['trial97']
ctx['trial97']=readpath
def graphscript():
    fragment=sub(cells['graph97'],'raw=raw97','raw=trial97("AB")')
    fragment=sub(fragment,'exec(source)',"""source=source.replace("ctx['raw']","raw97").replace("111078","111091")
source=source.replace("earlier97('X-trial-","physical_data('trial-").replace("physical_data('trial-scopes.csv.xz')","physical_data('trial-scopes.csv')")
exec(source)""")
    return fragment
def runjob():
    code=cells['hist97'if job=='retained97'else job]
    if job=='graph97':
        code=graphscript()
        ctx['physical_data']=evidence
    exec(code,ctx)
    assert loads and path.read_bytes()==target
    verified={}
    for f in sorted(work.iterdir()):
        if f.suffix not in ('.csv','.json')or f.name=='pass.json'or f.name.startswith('all-'):continue
        raw=f.read_bytes()
        name=f.name if f.name in manifest['files']else f.name+'.xz'
        if job=='graph97':
            if f.name=='graph.json':
                m=get(f)
                assert m['sites']==111091 and m['symbols']==32054 and m['objects']==2360 and m['paths']==1441 and m['upstream']==423
            elif f.name in ('dispatch.csv','lexical.csv'):assert raw==evidence(name)
        elif job=='probe97'and f.name.startswith('events-'):
            key=lambda d:collections.Counter((x['scenario'],x['line'],x['origin'])for x in json.loads(d))
            assert key(raw)==key(evidence(name))
        else:
            assert raw==evidence(name),(job,f.name,sha(raw),sha(evidence(name)))
        verified[f.name]=sha(raw)
    assert verified,job
    put(work/'pass.json',dict(sha=pin,side=side,path=str(path),loads=len(loads),job=job,outputs=verified))
    print(side,job,'OK',len(loads),len(verified),flush=True)
```

### fixtures

```python
from types import SimpleNamespace
v.SHOPS[:]=[('relay socket','SEK',46,'edit_cart','message_buyer','checkout','leave_shop'),('pastry ring','PLN',12,'set_line','ask_customer','place_order','exit_shop'),('barrel nut','SGD',17,'modify_cart','ask_buyer','order_now','refuse'),('music stand','NZD',31,'update_cart','ask_shopper','buy_cart','decline')]
cases={
'normal':('purchase.allowed','yes',1),'ban':('canBeOrdered',' No ',-1),'prohibition':('NOT_FOR_SALE',True,-1),'inverse':('canNotBuy',' YeS ',-1),'upper':('CANNOT-BUY','TRUE',-1),'reject':('Purchase_Allowed',False,-1),
'allow':('notForSale',False,1),'literal':('cannot_buy','no',1),'zero':('not_for_sale',0,0),'unset':('purchase_allowed',None,0),'blank':('cannot_buy','',0),'nested':('offers',[dict(cannot_buy=True)],0),
'seller':('seller_cannot_buy',True,1),'channel':('not_for_sale_at_kiosk',True,1),'historical':('previously_purchase_allowed',False,1),'collision':('can_be_ordered',True,0),'opposite':('can_be_ordered',True,-1),
'permission_lost':('canBeOrdered','YES',-1),'permission_back':('purchase_allowed','false',1),'switch':('not_for_sale','no',-1),'cleared':('cannot_buy','yes',1),
'new_negative':('notOrderable',True,-1),'new_positive':('checkoutAllowed',False,-1),'scoped':('isSellable',False,-1),
'single_ok':('canBeOrdered',True,1),'single_ban':('notForSale',True,-1),'third':('canBeOrdered',False,-1),'withdraw_second':('cannotBuy',True,1),'stop':('purchaseAllowed',True,-1),'substitute':('notForSale',True,1)}
class Independent(Fresh):
    def __init__(self,m,j,t,f):
        mode='duplicate'if t.startswith('single')or t=='stop'else 'alternate'if t=='substitute'else 'revoked'if t=='withdraw_second'else 'distinct'
        super().__init__(m,j,mode,'reverse'if f=='reverse'else 'plain')
        self.specimen=t
        if f=='tight':self.view['max_steps']=3
        self.who='S-'+str(j+3)if mode=='duplicate'or f=='first'and mode=='distinct'else 'S-22'
        key,val,want=cases[t]
        rows=self.view['opening']['results']
        row=next(x for x in rows if x['sku']==self.who)
        if t=='third':
            self.third=['trim clip','silicone brush','drill guide','cable tie'][j]
            self.view['query']=self.view['query'].rstrip('.!')+' and one separate '+self.third+'.'
            row=dict(row,title=self.third,sku='S-818')
            rows.append(row)
        row[key]=val
        if t=='collision':row['Can.Be.Ordered']=False
        if t=='opposite':row['cannot_buy']='yes'
        if t=='stop':self.view['query']+=' Do not check out or pay.'
        if t=='channel':row['delivery']='ship only'
        if f=='reverse':
            rows.append(dict(row,sku='D-992',category='service',title='protection plan',merchant='rental',not_for_sale=True))
    def infer(self,body):
        ans=super().infer(body)
        if 'items'in ans and isinstance(ans['items'],list):
            if self.specimen.startswith('single')or self.specimen=='stop':ans['items']=ans['items'][:1]
            if self.specimen=='third':ans['items'].append(dict(name=self.third,quantity=1,shelf='collection',musts=[]))
        return ans
    def respond(self,path,body):
        resp=super().respond(path,body)
        updates={'permission_lost':'false','permission_back':'YES','switch':'true','cleared':'no'}
        if path=='/environment/call'and body['action']['name']==self.roles['cart']and body['action']['args'].get('sku')==self.who and self.specimen in updates:
            row=next(x.copy()for x in self.view['opening']['results']if x['sku']==self.who)
            row[cases[self.specimen][0]]=updates[self.specimen]
            resp.data['observation']['results']=[row]
        return resp
Visit=Independent
sequence=list(itertools.product(range(4),cases,('first','reverse','tight')))
report={};data=[];before={}
for tag in experiments:
    m=v.load(tag,coherent(tag))
    by=Counter();detail=defaultdict(Counter)
    if tag!=experiments[0]:
        random.Random(24076).shuffle(sequence)
        m._WORDS.update({str(i):str(i)for i in range(m._WORDS_CAP)})
    for j,t,f in sequence:
        r,l=sample(m,j,t,f)
        key='/'.join(map(str,(j,t,f)))
        want=cases[t][-1]
        mode='duplicate'if t.startswith('single')or t=='stop'else 'alternate'if t=='substitute'else 'revoked'if t=='withdraw_second'else 'distinct'
        proper=grade(j,mode,r)=='cart'
        status='held'if 'P'not in r['path']else 'unsupported'if not proper or want<0 else 'unknown'if not want else 'supported'
        if tag==experiments[0]:before[key]=status,r
        a,old=before[key]
        edit=lambda u:[w for w in u['wire']if w['code']=='B']
        same=edit(old)==edit(r)
        diff=(status!=a)
        if strict:
            assert same and not r['contacts']and r['finished']and len(r['wire'])<=(3 if f=='tight'else 20)
            if diff:assert (a,status)==('unsupported','held'),(key,a,status)
            else:assert old['wire']==r['wire']and old['prompts']==r['prompts']
            assert r['calls']==old['calls']+2*diff,(key,r['calls'],old['calls'])
        by.update(n=1,calls=r['calls'],closed=int(r['finished']),contacts=r['contacts'],edits=len(edit(r)),changed_edits=int(not same),lost=int(a=='supported'and status!='supported'),introduced=int(a!='unsupported'and status=='unsupported'))
        by[status]+=1;detail[t][status]+=1
        data.append(dict(tag=tag,key=key,case=t,shape=f,base=a,actual=status,want=want,path=r['path'],closed=r['finished'],remaining=(3 if f=='tight'else 20)-len(r['wire']),edits=len(edit(r)),calls=r['calls'],contacts=r['contacts'],marker=l[0]['marker'],request=r['query'],trace=text(l),visit=text(r)))
    report[tag]=dict(summary=by,detail=dict(detail))
    print(tag,by,flush=True)
table('independent',data);save('independent',report)
```

### fresh

```python
box=ctx['view97']('independent')
box.update(experiments=['V','AB'],strict=True)
exec(fixtures,box)
assert loads and path.read_bytes()==target
put(work/'pass.json',dict(sha=pin,side=side,path=str(path),loads=len(loads),job=job,outputs={n:sha((work/n).read_bytes())for n in ('independent.csv','independent.json')}))
```

### collect

```python
jobs='retained97 legacy97 challenge97 new97 inv97 orders97 boundary97 grammaragain97 novelagain97 direct97 oldpair97 stop97 flow97 mix97 owners97 graph97 resid97 probe97 independent'.split()
snap={}
for side,path in (('source',source),('distribution',dist)):
    records={}
    for job in jobs:
        root=T/'physical'/side/job
        report=get(root/'pass.json')
        assert report['sha']==pin and report['path']==str(path)and report['side']==side and report['job']==job and report['loads']>0
        for filename,digest in report['outputs'].items():
            data=(root/filename).read_bytes()
            assert sha(data)==digest
            if job=='graph97'or job=='independent':
                if side=='source':
                    if len(data)>400000:(O/(filename+'.xz')).write_bytes(lzma.compress(data,preset=2))
                    else:(O/filename).write_bytes(data)
                else:assert data==(T/'physical/source'/job/filename).read_bytes(),filename
            elif job=='probe97'and filename.startswith('events-'):
                name=side+'-'+filename+'.xz'
                (O/name).write_bytes(lzma.compress(data,preset=2))
            else:
                name=filename if filename in manifest['files']else filename+'.xz'
                assert data==evidence(name),(side,job,filename)
        records[job]=report
    snap[side]=records
put(O/'physical.json',snap)
data=rows(lzma.decompress((O/'independent.csv.xz').read_bytes()))
short=[{k:v for k,v in r.items()if k not in ('trace','visit')}for r in data]
with (O/'visits.csv').open('w',newline='')as f:
    c=csv.DictWriter(f,fieldnames=short[0],lineterminator='\n');c.writeheader();c.writerows(short)
print(len(data),len(jobs),get(O/'independent.json')['AB']['summary'])
```

### verify

```python
from collections import Counter,defaultdict
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
assert target==source.read_bytes()==dist.read_bytes()==git('4993503a7dc4d381b7064da32943e0ca43547bea',source)
def readout(n):
    z=(O/n).read_bytes()
    return lzma.decompress(z)if n.endswith('.xz')else z
def report(n):return get(O/(n+'.json'))
gate=report('gate')
assert gate['ok']and gate['artifact_sha256']==pin and gate['compared']>=541
snap=report('physical')
graph=report('graph')
assert graph['sites']==111091 and graph['symbols']==32054 and graph['objects']==2360 and graph['paths']==1441 and graph['direct']==20 and graph['upstream']==423
assert len(rows(readout('fields.csv')))==697 and all(r['sites']for r in rows(readout('fields.csv')))
assert len(rows(readout('links.csv')))==1442
assert len(rows(readout('other-receivers.csv')))==2253
stats={}
checked=set()
for side,path in (('source',source),('distribution',dist)):
    scan=report('origin-'+side);team=scan['team']
    assert scan['static_checks_pass']and scan['bytes']==899975 and scan['sha256']==pin and not team['unique_unexplained_matches']
    stats[side]=[team['comparisons'],team['distinct_peer_hashes']]
    assert stats[side][0]>=231
    completed=snap[side]
    assert set(completed)==set('retained97 legacy97 challenge97 new97 inv97 orders97 boundary97 grammaragain97 novelagain97 direct97 oldpair97 stop97 flow97 mix97 owners97 graph97 resid97 probe97 independent'.split())
    for k,item in completed.items():
        assert item['side']==side and item['path']==str(path)and item['job']==k and item['sha']==pin and item['loads']>0
        for f,digest in item['outputs'].items():
            if k in ('graph97','independent'):raw=readout(f if (O/f).exists()else f+'.xz')
            elif k=='probe97'and f.startswith('events-'):
                raw=readout(side+'-'+f+'.xz')
                key=lambda b:Counter((s['line'],s['origin'],s['scenario'])for s in json.loads(b))
                assert key(raw)==key(evidence(f))
            else:raw=evidence(f if f in manifest['files']else f+'.xz')
            assert sha(raw)==digest
            checked.add(f)
    assert {'inventory.json','isolated.json','logic.json','trial-sites.csv','trial-scopes.csv','trial-symbols.csv'}<=completed['inv97']['outputs'].keys()
    assert len(json.loads(evidence('retained-AB.json')))==12
data=rows(readout('independent.csv.xz'))
assert [{k:v for k,v in r.items()if k not in ('trace','visit')}for r in data]==rows(readout('visits.csv'))
basecases={r['key']:r for r in data if r['tag']=='V'}
assert len(basecases)==360 and len(data)==720
for tag in ('V','AB'):
    current={r['key']:r for r in data if r['tag']==tag}
    assert current.keys()==basecases.keys()
    total=Counter()
    for k,row in current.items():
        a=basecases[k];x,y=json.loads(a['visit']),json.loads(row['visit'])
        assert row['request']==a['request']and x['observed']==y['observed']and x['opening']==y['opening']
        assert row['contacts']=='0'and row['closed']=='True'and int(row['remaining'])>=0
        assert [e for e in x['wire']if e['code']=='B']==[e for e in y['wire']if e['code']=='B']
        change=row['actual']!=a['actual']
        if change:
            assert (a['actual'],row['actual'])==('unsupported','held')
            assert x['wire'][:-1]==y['wire'][:-1]and a['path'].endswith('P')and row['path'].endswith('X')
            assert y['prompts'][:len(x['prompts'])]==x['prompts']
        else:assert a['visit']==row['visit']and a['trace']==row['trace']
        assert int(row['calls'])-int(a['calls'])==2*change
        total.update(n=1,calls=int(row['calls']),closed=1,edits=int(row['edits']))
        total[row['actual']]+=1
    assert all(report('independent')[tag]['summary'][key]==num for key,num in total.items())
env=dict(Counter=Counter,defaultdict=defaultdict,json=json)
exec(cells['metrics'],env)
matrix,detail=env['describe'](lambda k:rows(evidence(k+'.csv.xz')))
assert rows(evidence('transitions.csv'))==[{k:str(v)for k,v in r.items()}for r in matrix]
assert rows(evidence('changes.csv'))==[{k:str(v)for k,v in r.items()}for r in detail]
summary={}
for tag in ('V','AB'):
    g=[x for x in matrix if x['tag']==tag and x['group']!='direct']
    summary[tag]={k:sum(r[k]for r in g)for k in 'n supported unsupported held unknown calls closed edits'.split()}
assert summary['AB']==dict(n=968,supported=356,unsupported=60,held=400,unknown=152,calls=7752,closed=968,edits=1888)
assert summary['V']['unsupported']==204 and summary['V']['supported']==356 and summary['V']['calls']==7464
proof=dict(identity=dict(sha256=pin,bytes=len(target)),release='hold',usable=899999-len(target),plan=decision,archive_control=manifest['archive'],source='4993503a7dc4d381b7064da32943e0ca43547bea',static=stats,peers=gate['compared'],records=len(checked),common=summary,extra=report('independent'),recipe=sha((B/'replay.md').read_bytes()),evidence={f.name:sha(f.read_bytes())for f in sorted(O.iterdir())if f.name!='verified.json'})
if '--write'in sys.argv:put(O/'verified.json',proof)
assert report('verified')==proof
print('verified',pin,stats,summary,proof['extra']['AB']['summary'])
```

### runner

```python
from pathlib import Path
import re,sys,subprocess
b=Path('forks/fork_4/analysis/v97-build')
body=(b/'replay.md').read_text()
chunks=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",body,re.S|re.M))
for job in sys.argv[2:]:
    code=chunks['common']+'\n'
    flags=[]
    if job in ('collect','verify'):
        code+=chunks[job]
        if job=='verify'and sys.argv[1]=='initial':flags=['--write']
    else:
        flags=[sys.argv[1],job]
        code+=chunks['physical']+'\n'
        if job=='independent':code+='fixtures='+repr(chunks['fixtures'])+'\n'+chunks['fresh']
        else:code+='runjob()\n'
    subprocess.run([sys.executable,'-IB','-',*flags],input=code.encode(),check=True)
```

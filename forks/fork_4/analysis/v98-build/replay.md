# Reproduce fork_4 v98

Run in the private repository root. Read-only verification uses the pinned plan, archive, gate and hashed observations. The experiment requires a disposable checkout of the plan with access to recorded commits, the same peers and Python environment and empty scratch and output paths. No live model or merchant is used.

## Read-only verification

```bash
python3 -IB - read verify <<'RUN98'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v98-build/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN98
```

## Original installation

Use the same shell for this sequence. Commit the source alone after the one-line comparison. The historical hash remains a reference for the verifier.

```bash
F=forks/fork_4
L=$F/analysis
Q=/tmp/oro-f4-v1
D98=$L/v98-build
Y98=$Q/v98-build
set -eu
mkdir -p $Y98/log $D98/out
python3 -IB - "$F" <<'BUILD'
from pathlib import Path
import json,sys,hashlib,subprocess
r=Path(sys.argv[1])
p=r/'analysis/v98-plan/out'
def pin(f):
    b=f.read_bytes()
    assert b==subprocess.check_output(['git','show','43fdb299a4875fd76fe7ae182a13b8b453cbdcf9:'+str(f)])
    return b
v=json.loads(pin(p/'verified.json'))
assert not (r/'agent_v98.py').exists()
s=pin(r/'agent_v97.py')
a=r/'agent.py'
assert a.read_bytes()==s==(r/'dist/agent.py').read_bytes() and hashlib.sha256(s).hexdigest()==v['baseline']
ed,=[x for x in json.loads(pin(p/'changes.json'))if x['tag']=='L']
assert ed['line']==8221 and s.decode().splitlines()[8220]==ed['old']
b=s.replace(ed['old'].encode(),ed['new'].encode())
assert len(b)==v['bytes']==899838 and hashlib.sha256(b).hexdigest()==v['selected']=='8616914d864ac4733ba40c0d7b8fac80e75adaf6d4753a7bc4d4292612a02909'
compile(b,str(a),'exec')
a.write_bytes(b)
BUILD
git diff --check -- $F
git diff -U1 -- $F/agent.py
```

## Two full comparisons and static reports

Each builder pass streams new peer features into temporary storage. The static scans may run after the first distribution has been written. The runner below lists the serial equivalent.

```bash
set -euo pipefail
export B98="$D98" L98="$Y98"
python3 -IB - <<'BUILD98'
from pathlib import Path
import subprocess,sys,os
root=Path("forks/fork_4")
path=root/'analysis/v94-build/replay.md'
s=subprocess.check_output(['git','show','3ac222356:'+str(path)]).decode()
block=s.split("program=$(cat <<'BUILDER'\n",1)[1].split('\nBUILDER',1)[0].replace('v94-build','v98-build').replace('22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da','8616914d864ac4733ba40c0d7b8fac80e75adaf6d4753a7bc4d4292612a02909')
for label in ['build','freeze']:
    print('start',label,flush=True)
    with (Path(os.environ['L98'])/'log'/label).open('wb')as f:
        subprocess.run([sys.executable,'-IB','-c',block,label],check=True,stdout=f,stderr=subprocess.STDOUT)
    print(label,'OK',flush=True)
BUILD98
cmp "$Y98/build/out/build.json" "$Y98/freeze/out/build.json"
set -eu
for side in source distribution;do
    path=$F/agent.py
    if test "$side" = distribution; then path=$F/dist/agent.py;fi
    python3 -IB "$L/v1-build/originality.py" "$path" --workers 3 --cache "$Q/v6-peer" > "$D98/out/origin-$side.json"
    python3 -IB - "$D98/out/origin-$side.json" <<'SCAN'
import json,sys
d=json.load(open(sys.argv[1]))
assert d['static_checks_pass'] and d['bytes']==899838 and d['sha256']=='8616914d864ac4733ba40c0d7b8fac80e75adaf6d4753a7bc4d4292612a02909' and not d['team']['unique_unexplained_matches']
print(sys.argv[1],d['team']['comparisons'],d['team']['distinct_peer_hashes'])
SCAN
done
```

## Interrupted pass recovery

The original build comparison stopped after writing 544 per-file checkpoints, before emitting a verdict. Only for that interrupted pass, the continuation below used the same scratch directory. It checked the current input and feature payload by digest, recalculated any changed inputs and reran the builder comparison. The freeze comparison did not consume these records. A clean replay uses the ordinary two passes above.

```bash
set -euo pipefail
export B98="$D98" L98="$Y98"
python3 -IB - <<'BUILD98'
from pathlib import Path
import subprocess,sys,os
root=Path("forks/fork_4")
path=root/'analysis/v94-build/replay.md'
s=subprocess.check_output(['git','show','3ac222356:'+str(path)]).decode()
block=s.split("program=$(cat <<'BUILDER'\n",1)[1].split('\nBUILDER',1)[0].replace('v94-build','v98-build').replace('22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da','8616914d864ac4733ba40c0d7b8fac80e75adaf6d4753a7bc4d4292612a02909')
# Continue the interrupted build comparison, never using material from the freeze comparison.
block=block.replace('class Pool(ProcessPoolExecutor):',"""from concurrent.futures import Future
records={}
for entry in stage.glob('tmp*/*.record'):
    name,digest,feature=json.loads(entry.read_bytes())
    p=Path(name)
    assert p not in records
    records[p]=(bytes.fromhex(digest),entry.with_suffix(''),bytes.fromhex(feature))
assert len(records)==544
print('checkpoint',len(records),flush=True)
class Pool(ProcessPoolExecutor):""")
block=block.replace('        return Stored(super().submit(store_features,*args,**kw))',"""        p=args[0]
        if p in records and hashlib.sha256(p.read_bytes()).digest()==records[p][0]:
            future=Future()
            future.set_result(records[p])
            return Stored(future)
        print('new or changed',p,flush=True)
        return Stored(super().submit(store_features,*args,**kw))""")
for label in ['build']:
    print('start',label,flush=True)
    with (Path(os.environ['L98'])/'log'/label).open('wb')as f:
        subprocess.run([sys.executable,'-IB','-c',block,label],check=True,stdout=f,stderr=subprocess.STDOUT)
    print(label,'OK',flush=True)
BUILD98
```

## Independent physical comparisons

Each job reads its selected bytes from the named path. Each baseline uses the archive. Rebind the historical loader to the v98 physical identities and preserve its original assertions. Separate scratch directories allow both paths to run concurrently. Timing samples are machine dependent. Compare medians, peak allocations and the published bounds. The table for the L-only arm retains its control slot label V where the fixture expects it.

```bash
set -eu
for side in source distribution;do
python3 -IB - "$side" Lhist98 Lpreserve98 Lmap98 Lgraph98 Lkeepoldpair97 Lindependent98 Lchallenge98 Lfresh98 Lorders98 Lboundary98 Ldirect98 Lflips98 Lscope98 Lcancel98 Lsw98 stress98 links98 probe98 Lkeepmix97 Lkeepnovelagain97 Lkeepgrammaragain97 Lkeepstop97 Lkeepowners97 Lkeepresid97 resolve independent paths timing <<'RUN98'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v98-build/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN98
done
python3 -IB - initial collect verify <<'RUN98'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v98-build/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN98
```

## One-time freeze after committing evidence

```bash
python3 -IB - <<'FREEZE98'
import json,sys,subprocess,re,hashlib
from pathlib import Path
from types import SimpleNamespace
root=Path('forks/fork_4')
b=root/'analysis/v98-build'
target=root/'agent_v98.py'
gate=root/'dist/gate-v98.json'
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
for path in [root/'agent.py',root/'dist/agent.py',b/'README.md',b/'replay.md',b/'out/verified.json']:
    assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(path)])
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
proof=json.loads((b/'out/verified.json').read_bytes())
assert proof['release']=='hold' and proof['identity']['sha256']==hashlib.sha256(raw).hexdigest()
prepared=Path('/tmp/oro-f4-v1/v98-build/freeze/out/build.json')
data=json.loads(prepared.read_bytes())
first=json.loads((b/'out/gate.json').read_bytes())
assert first['ok'] and data['ok'] and data['compared']>=first['compared']>=542
assert data['artifact_sha256']==first['artifact_sha256']==proof['identity']['sha256']
assert data['artifact']==str(root/'dist/agent.py')
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
with gate.open('xb') as f:f.write(prepared.read_bytes())
builder.freeze(data,SimpleNamespace(json=gate,version=98,label='Share ordered unit matching between linked row ranking and spelling expansion'))
assert target.read_bytes()==raw
record=json.loads(target.with_suffix('.json').read_bytes())
assert record['version']==98 and record['artifact']==proof['identity'] and not record['paid_evaluations'] and not record['submissions']
print(data['compared'],record['build_commit'])
FREEZE98
```

## Recipe

### common

```python
from pathlib import Path
import sys,re,io,os,lzma,csv,json,hashlib,subprocess,collections
F=Path('forks/fork_4')
B=F/'analysis/v98-build'
O=B/'out'
P=F/'analysis/v98-plan'
T=Path('/tmp/oro-f4-v1/v98-build')
source=F/'agent.py'
dist=F/'dist/agent.py'
archive=F/'agent_v98.py'
prev=F/'agent_v97.py'
decision='43fdb299a4875fd76fe7ae182a13b8b453cbdcf9'
pin='8616914d864ac4733ba40c0d7b8fac80e75adaf6d4753a7bc4d4292612a02909'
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
src_commit='a16937758a9ec4e123b1353828ceb657178f8df4'
trial={'raw98':base}
exec(s[s.index('def one('):s.index('def view98(')],trial)
target=trial['branch98']('L')
assert len(target.decode().encode())==899838<900000 and sha(target)==pin
assert target==git(src_commit,source)
assert [i for i,(l,r)in enumerate(zip(base.splitlines(),target.splitlines(),strict=True),1)if l!=r]==[8221]
def planfile(name):
    key=name if name in manifest['files']else name+'.xz'
    return evidence(key)
```

### physical

```python
side,job=sys.argv[1:]
path={'source':source,'distribution':dist,'archive':archive}[side]
assert path.read_bytes()==target
work=T/('rebound'if job=='Lhist98'else 'physical')/side/job
work.mkdir(parents=True,exist_ok=True)
def sub(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)
header=sub(s,"assert raw98==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()","assert raw98==git98(freeze98,F/'agent_v97.py')")
header=sub(header,'/tmp/oro-f4-v1/v98-review',str(work))
ctx={'__name__':'__main__'}
exec(header,ctx)
if job=='Lhist98':
    original_hist=ctx['history98']
    def rebind(label):
        obj=original_hist(label)
        a=obj['ctx']
        old=a['history97']
        def current(group):
            prior=old(group)
            spec=prior['ctx96']['spec']
            extra="""newheader=newheader.replace('v97-build','v98-build').replace("origin-AB','v97-plan","origin-L','v98-plan").replace('899975','899838').replace("'usable',24","'usable',161").replace('55e768f47c2845201a6b4631f341b808ba2f05f071e3d42353829c5f886082e2','8616914d864ac4733ba40c0d7b8fac80e75adaf6d4753a7bc4d4292612a02909')
"""
            spec['physical']=sub(spec['physical'],'histfile.write_text(',extra+'histfile.write_text(')
            return prior
        a['history97']=current
        return obj
    ctx['history98']=rebind
loads=[]
def readpath(tag):
    if tag!='L':return trial['branch98'](tag)
    b=path.read_bytes()
    assert b==target and sha(b)==pin
    loads.append(str(path))
    return b
ctx['branch98']=readpath
def compare(name):
    f=work/name
    assert f.read_bytes()==planfile(name),(job,name)
    return sha(f.read_bytes())
def play():
    body=cells[job]
    if 'lanename='in body:
        group=body.splitlines()[0].split('=')[1].strip('"')
        (work/(group+'.csv')).write_bytes(planfile(group+'.csv'))
    if job=='Lmap98':(work/'mapping.json').write_bytes(planfile('mapping.json'));(work/'changes.json').write_bytes(planfile('changes.json'))
    if job=='stress98':body=sub(body,"('V','L','P','M','PM','LPM','H')","('L',)")
    if job=='links98':body=sub(body,"('V','L','PM','LPM')","('V','L')")
    if job=='probe98':body=sub(body,"('V','L','P','M','PM','LPM')","('L',)")
    exec(body,ctx)
    out={}
    for f in sorted(work.iterdir()):
        if not f.is_file()or f.name=='pass.json':continue
        n=f.name
        if n in ('dialects.json','dialects.csv','link-behavior.csv','events-L.json'):
            if n.endswith('csv'):
                keep=[r for r in rows(planfile(n))if r['tag']in (('L',)if job=='stress98'else ('V','L'))]
                assert rows(f.read_bytes())==keep,n
            elif n=='events-L.json':
                assert collections.Counter(json.dumps(v,sort_keys=True)for v in get(f))==collections.Counter(json.dumps(v,sort_keys=True)for v in json.loads(planfile(n)))
            else:assert get(f)['L']==json.loads(planfile(n))['L']
            out[n]=sha(f.read_bytes())
        elif n.startswith('before-'):continue
        else:out[n]=compare(n)
    assert out and loads,(out,loads)
    return out
def passed(results):
    assert loads and path.read_bytes()==target
    put(work/'pass.json',dict(side=side,job=job,sha=pin,path=str(path),loads=len(loads),outputs=results))
    print(side,job,'OK',len(loads),len(results))
```

### extra

```python
def fresh(code):
    if job=='resolve':
        ctx['proof98']=planfile
        exec(code,ctx)
        passed({f.name:sha(f.read_bytes())for f in work.iterdir()if f.suffix in ('.csv','.json')and f.name!='pass.json'})
        return
    if job=='independent':
        a=ctx['view98']('independent-case')
        exec(code,a)
        f=work/'journeys.csv'
    elif job=='paths':
        exec(code,ctx)
        f=work/'paths.csv'
    else:
        exec(code,ctx)
        f=work/'timing.json'
    passed({f.name:sha(f.read_bytes())})
```

### resolve

```python
exec(chapters98['Lgraph98'])
scope['raw']=branch98('L')
scope['checkbase']=raw98
scope['physical_data']=proof98
scope['target_edges']=new
src=scope['source']
src=src.replace("original=defs(ast.parse(raw97))","original=defs(ast.parse(checkbase))")
src=src.replace("=={'Runtime.act'}","=={'Chains.same_amounts'}")
src=src.replace("111091","111070").replace("32054","32051")
src=src.replace("'trial-","'L-trial-")
src=src.replace("for method in ('read_request',","for method in ('same_amounts','other_forms','link_order','rows_block','link_spellings','unit_kin','rows_note','read_request',")
src=src.replace('local=[]',"""edges['Chains.same_amounts']-={'_same_amount','_prefix_apart','Chains.unit_kin'}
edges['Chains.same_amounts'].add('Chains.other_forms')
local=[]""")
assert "original=defs(ast.parse(checkbase))" in src and "=={'Chains.same_amounts'}"in src
tail=previous['graph97']
exec(src+'\n'+tail[tail.index("known={x['variable']"):],scope)
for name in 'links.csv fields.csv dispatch.csv state.csv other-receivers.csv graph.json lexical.csv'.split():
    f=ctl98['work']/name
    (area98/name).write_bytes(f.read_bytes())
lhs={r['name']:r for r in load('links')}
rhs={r['name']:r for r in load('L-selected-paths')}
assert lhs.keys()==rhs.keys()
for name,r in lhs.items():
    for k in ('calls','callers'):
        actual=set(r[k].split('|'))&lhs.keys()
        expect=set(rhs[name][k].split('|'))&lhs.keys()
        assert actual==expect,(name,k,actual^expect)
assert len(load('fields'))==697
print('actual graph',read('graph'))
```

### independent

```python
from types import SimpleNamespace
v.SHOPS[:]=[('vacuum seal','RON',13,'set_line','message_customer','place_order','exit_shop'),('knitting loom','PLN',17,'modify_cart','ask_buyer','checkout','leave_shop'),('studio clamp','ILS',22,'update_cart','ask_shopper','order_now','refuse'),('mudguard','CHF',27,'change_bag','query_buyer','buy_cart','decline')]
cases='single pair swap split revoked alternate buyer_stop foreign negative outdated nested remove'.split()
class NewShop(Fresh):
    def __init__(self,m,j,t,f):
        self.specimen=t
        mode='duplicate'if t in ('single','buyer_stop')else t if t in ('revoked','alternate')else 'distinct'
        super().__init__(m,j,mode,'reverse'if f=='last'else 'plain')
        self.specimen=t
        if f=='tight':self.view['max_steps']=3
        if t=='buyer_stop':self.view['query']+=' Do not check out or pay.'
        self.tracked='S-'+str(j+3)
        rows=self.view['opening']['results']
        line=next(x for x in rows if x['sku']==self.tracked)
        line['rating_unit']=['2500 mV','0.25 m','1/2 kg','3000 kHz'][j]
        if t=='foreign':line['merchant_not_for_sale']=True
        if t=='negative':line['CanNotBuy']=' YES '
        if t=='nested':line['options']=[dict(orderable=False)]
        if t=='outdated':line['not_for_sale']=True
        if t=='remove':line['can_be_ordered']=True
        if t in ('swap','split'):line.update(variant='trial',checkout_allowed=False)
        if f=='last' or t=='split':
            rows.extend([dict(line,title='service',sku='SX30',category='service',orderable=False),dict(line,title='part pack',sku='SX31',category='bundle',price=2)])
    def infer(self,body):
        ans=super().infer(body)
        if self.specimen in ('single','buyer_stop')and 'items'in ans:ans['items']=ans['items'][:1]
        return ans
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and body['action']['name']==self.roles['cart']:
            for row in r.data['observation']['cart']:
                if row.get('sku')==self.tracked:
                    if self.specimen=='outdated':row['not_for_sale']=False
                    if self.specimen=='remove':row['can_be_ordered']=False
                    if self.specimen in ('swap','split'):row.update(variant='retail',purchase_allowed=True)
        return r
Visit=NewShop
records=[]
before={}
for tag in ('V','L'):
    m=v.load(tag,coherent(tag))
    seq=list(itertools.product(range(4),cases,('normal','last','tight')))
    if tag=='L':
        random.Random(671270).shuffle(seq)
        m._WORDS.update({str(i):str(i)for i in range(m._WORDS_CAP)})
    for j,t,f in seq:
        r,l=sample(m,j,t,f)
        key=f'{j}/{t}/{f}'
        mode='duplicate'if t in ('single','buyer_stop')else t if t in ('revoked','alternate')else 'distinct'
        outcome='held'if 'P'not in r['path']else 'unsupported'if grade(j,mode,r)!='cart'or t in ('buyer_stop','negative','remove')else 'unknown'if t=='nested'else 'supported'
        assert r['finished']and not r['contacts']and len(r['wire'])<=(3 if f=='tight'else 20)
        row=dict(key=key,case=t,shape=f,outcome=outcome,path=r['path'],edits=r['path'].count('B'),calls=r['calls'],closed=int(r['finished']),trace=text(l),visit=text(r))
        if tag=='V':before[key]=row
        else:
            assert before[key]==row,(key,[k for k in row if row[k]!=before[key][k]])
            records.append(row)
assert len(records)==len(before)==144
table('journeys',sorted(records,key=lambda r:r['key']))
print(Counter(r['outcome']for r in records))
```

### paths

```python
from collections import Counter
import copy,itertools,json,sys
modes=('flat','multiple','nested','reverse','paged','absent','known','unknown','revised','multiple_stores','huge','forced_failure')
pairs=[('0.075 kg','75 g'),('2/3 l','666 ml'),('0001 kg','1000 g'),('17.02 V','17020 mV'),('0/0 m','0 mm'),('1/0 GB','8 Gb'),('8 GiB','8192 MiB'),('1.5 m/s','150 cm/s'),('1 oz per 2 m','0.028 kg'),('2 kΩ','2000 ohms'),('9 GHz','9000 MHz'),('5 cm × 8 mm','50 mm × 0.8 cm'),('44 dB','44 Hz'),('',''),('None',None),('zero',False)]
def collect(m,j,mode):
    a,b=pairs[j]
    h=init(m,'Choose a compatible part.')
    req='need '+a+(' or '+a if mode in ('multiple','huge')else '')
    row=lambda name,val:dict(sku=name,title='fixture',attributes=dict(length=val,body='alloy'),currency='CHF',price=3)
    h.rows={i:row(i,value)for i,value in [('X',b),('Y',a),('Z',str(b)+' '+str(b)),('E','')]}
    if mode=='reverse':h.rows=dict(reversed(list(h.rows.items())))
    if mode=='nested':h.rows['X']['attributes']={'facts':{'size':[b]}}
    if mode=='known':h.full=copy.deepcopy(h.rows)
    if mode=='unknown':h.full={'X':row('X',b),'Y':dict(attributes={'rate':a,'color':'blue'})}
    if mode=='absent':h.rows={}
    if mode=='multiple_stores':h.rows['Y'].update(merchant='annex',category='gift')
    if mode=='huge':h.rows['Z']['note']=' '.join([str(b)]*32)
    if mode=='paged':h.opened.add('Y');h.link_dead[req]=['Z']
    ids=list(h.rows)+['missing']
    h.link_rows[req]=dict(about='',ids=ids,at=0,tries={'unit test':(4,1,False)})
    cache=[]
    if mode=='revised':
        h.full=copy.deepcopy(h.rows)
        cache.append((h.link_order(ids,req),h.rows_note([req],1100)))
        h.rows['X']=row('X','999 psi')
        h.full['X']=row('X','999 psi')
        h.rows_rev+=1
    trace=[]
    uk=h.unit_kin
    def relation(u,v):
        rel=uk(u,v);trace.append([u,v,rel]);return rel
    h.unit_kin=relation
    if mode=='forced_failure':
        def broken(*args):raise ValueError('injected')
        h.link_fit=broken
    before=copy.deepcopy((h.rows,h.full,h.link_rows))
    def record(call):
        try:return call()
        except Exception as e:return [type(e).__name__,str(e)]
    order=record(lambda:h.link_order(ids,req))
    result=dict(pairs={i:record(lambda:h.same_amounts(req,i))for i in ids},order=order,words=h.link_spellings(req,[m._dump(r)for r in h.rows.values()]),short=h.rows_note([req],100),long=h.rows_note([req],1600),relation=trace,events=[r.get('kind')for r in h.trace],history=cache)
    if mode=='forced_failure':assert result['long']=='' and order[0]=='ValueError'
    assert before==(h.rows,h.full,h.link_rows)
    return result
seen={}
outputs=[]
for tag in ('V','L'):
    m=agent(branch98(tag))
    seq=list(itertools.product(range(len(pairs)),modes))
    for j,mode in seq if tag=='V'else reversed(seq):
        r=collect(m,j,mode)
        if tag=='V':seen[j,mode]=r
        else:
            assert seen[j,mode]==r,(j,mode)
            outputs.append(dict(key=str(j)+'/'+mode,query=pairs[j][0],offer=text(pairs[j][1]),result=text(r)))
assert len(outputs)==192
table('paths',outputs)
print(len(outputs))
```

### timing

```python
import tracemalloc,gc
models={t:agent(branch98(t))for t in ('V','L')}
all_stats={}
def run_timed(name,items,rounds,batch,wide):
    want=items['V']()
    assert items['L']()==want
    ns={t:[]for t in items}
    peaks={}
    for t,call in items.items():
        gc.collect()
        tracemalloc.start()
        for n in range(3):check=call()
        peaks[t]=tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        assert check==want
    gc.collect()
    for i in range(rounds):
        order=('V','L')if i%2 else ('L','V')
        for tag in order:
            call=items[tag]
            start=time.thread_time_ns()
            for _ in range(batch):check=call()
            cost=time.thread_time_ns()-start
            assert check==want
            ns[tag].append(round(cost/batch))
    med={k:statistics.median(v)for k,v in ns.items()}
    delta=med['L']-med['V']
    ok=delta<=med['V']*.10 and (not wide or delta<=6000000)
    all_stats[name]=dict(batch=batch,rounds=rounds,wide=wide,ns=ns,peak3=peaks,medians=med,extra=delta,ok=ok,output=sha98(text(want).encode()))
    print(name,med,delta,ok,peaks,flush=True)
for shape,n in [('short',1),('multiple',5),('dense',24)]:
    words=' '.join(('1 kg','1.2 m','850 ml','2 GB','128 kHz')[i%5]for i in range(n))
    offers=' '.join(('1000 g','120 cm','0.85 l','2000 MB','128000 Hz')[i%5]for i in range(n))
    cache={}
    for t,m in models.items():
        h=init(m);h.rows={'C':dict(title='tool',spec=offers)}
        cache[t]=lambda h=h:h.same_amounts(words,'C')
    run_timed(shape,cache,72,40 if n==1 else 12 if n==5 else 3,False)
for shape,n in [('short',24),('mixed',80),('wide',240)]:
    ids=[f'{i:04d}'for i in range(n)]
    words='1 kg' if n<50 else '1 kg and 2.5 m, 128 kHz'
    catalog={i:dict(sku=i,title='connector',spec=['1000 g','1 kg','250 cm','128000 Hz','1000 g 2.5 m 128 kHz',''][j%6],stock=j%3)for j,i in enumerate(ids)}
    objects={}
    for tag,m in models.items():
        h=init(m,'Select a matching part.')
        h.rows={k:r.copy()for k,r in catalog.items()}
        objects[tag]=h
    def output(h):
        order=h.link_order(ids,words)
        heads=[];lists=[]
        h.rows_block(words,dict(ids=order,about='',at=0,tries={}),heads,lists)
        return order,heads,lists
    run_timed('rows-'+str(n),{k:(lambda h=h:output(h))for k,h in objects.items()},36,1,True)
    assert all(x.rows==catalog for x in objects.values())
save('timing',all_stats)
assert all(x['ok']for x in all_stats.values())
```

### collect

```python
jobs='Lhist98 Lpreserve98 Lmap98 Lgraph98 Lkeepoldpair97 Lindependent98 Lchallenge98 Lfresh98 Lorders98 Lboundary98 Ldirect98 Lflips98 Lscope98 Lcancel98 Lsw98 stress98 links98 probe98 Lkeepmix97 Lkeepnovelagain97 Lkeepgrammaragain97 Lkeepstop97 Lkeepowners97 Lkeepresid97 resolve independent paths timing'.split()
record={}
for side in ('source','distribution'):
    folder=T/'physical'/side
    reports=record[side]={}
    for job in jobs:
        work=T/'rebound'/side/job if job=='Lhist98'else folder/job
        stamp=get(work/'pass.json')
        assert stamp['job']==job and stamp['side']==side and stamp['sha']==pin and stamp['loads']>0
        assert stamp['path']==str(source if side=='source'else dist)
        assert stamp['outputs']
        for k,h in stamp['outputs'].items():
            data=(work/k).read_bytes()
            assert sha(data)==h
            if k=='events-L.json':(O/('events-'+side+'.json')).write_bytes(data)
            if job in ('resolve','independent','paths','timing'):
                if job=='timing':put(O/('timing-'+side+'.json'),json.loads(data));continue
                if side=='distribution':assert record['source'][job]['outputs'][k]==h;continue
                dest=O/k
                if len(data)>=400000:dest.with_suffix(dest.suffix+'.xz').write_bytes(lzma.compress(data,preset=2))
                else:dest.write_bytes(data)
        reports[job]=stamp
put(O/'physical.json',record)
print('collected',len(jobs),len(record))
```

### verify

```python
import statistics
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
assert target==(archive.read_bytes()if archive.exists()else source.read_bytes())
if not archive.exists():assert target==dist.read_bytes()
for file,h in manifest['files'].items():assert sha((P/'out'/file).read_bytes())==h
def getraw(name):
    f=O/name
    return f.read_bytes()if f.exists()else lzma.decompress((O/(name+'.xz')).read_bytes())
def report(name):return json.loads(getraw(name+'.json'))
def fetch(name):return rows(getraw(name+'.csv'))
gate=report('gate')
assert gate['ok']and gate['artifact_sha256']==pin and gate['compared']>=542
scans={}
physical=report('physical')
jobs='Lhist98 Lpreserve98 Lmap98 Lgraph98 Lkeepoldpair97 Lindependent98 Lchallenge98 Lfresh98 Lorders98 Lboundary98 Ldirect98 Lflips98 Lscope98 Lcancel98 Lsw98 stress98 links98 probe98 Lkeepmix97 Lkeepnovelagain97 Lkeepgrammaragain97 Lkeepstop97 Lkeepowners97 Lkeepresid97 resolve independent paths timing'.split()
assert set(physical)=={'source','distribution'}
for side,r in physical.items():
    u=source if side=='source'else dist
    scan=report('origin-'+side);team=scan['team']
    assert scan['static_checks_pass'] and scan['bytes']==899838 and scan['sha256']==pin
    assert not team['unique_unexplained_matches']and team['comparisons']>=232
    scans[side]=[team['comparisons'],team['distinct_peer_hashes']]
    assert r.keys()==set(jobs)
    for k,j in r.items():
        assert j['side']==side and j['job']==k and j['sha']==pin and j['loads']>=1 and j['path']==str(u)
        assert j['outputs']
        for f,h in j['outputs'].items():
            if k in ('resolve','independent','paths'):assert h==sha(getraw(f))
            elif k=='timing':
                t=report('timing-'+side)
                assert h==sha((json.dumps(t,sort_keys=True,indent=1,ensure_ascii=False)+'\n').encode())
                assert set(t)=={'short','multiple','dense','rows-24','rows-80','rows-240'}
                for label,row in t.items():
                    ns=row['ns']
                    assert all(len(seq)==row['rounds']for seq in ns.values())
                    assert row['medians']=={a:statistics.median(v)for a,v in ns.items()}
                    diff=row['medians']['L']-row['medians']['V']
                    assert diff==row['extra']and row['ok']and diff<=row['medians']['V']*.10
                    assert not row['wide']or diff<=6000000
            elif k=='stress98' and f=='dialects.json':
                assert h==sha((json.dumps({'L':json.loads(planfile(f))['L']},sort_keys=True,indent=1,ensure_ascii=False)+'\n').encode())
            elif (k,f)in [('stress98','dialects.csv'),('links98','link-behavior.csv')]:
                # Execution order is deterministic for each arm.
                x=[row for row in rows(planfile(f))if row['tag']in (('L',)if k=='stress98'else ('V','L'))]
                buffer=io.StringIO()
                writer=csv.DictWriter(buffer,fieldnames=x[0],lineterminator='\n')
                writer.writeheader();writer.writerows(x)
                assert sha(buffer.getvalue().encode())==h
            elif f=='events-L.json':
                ev=json.loads(getraw('events-'+side+'.json'))
                norm=lambda group:collections.Counter(json.dumps(v,sort_keys=True)for v in group)
                assert norm(ev)==norm(json.loads(planfile(f)))and sha(getraw('events-'+side+'.json'))==h
            else:assert sha(planfile(f))==h,(k,f)
    assert r['Lmap98']['outputs']['L-trial-sites.csv']==sha(planfile('L-trial-sites.csv'))
    assert r['Lpreserve98']['outputs']['L-checks-preserve.json']==sha(planfile('L-checks-preserve.json'))
    assert len(json.loads(planfile('L-retained-L.json')))==12
assert report('graph')['sites']==111070 and report('graph')['symbols']==32051
g=report('graph')
assert g['classes']==80 and g['objects']==2360 and g['paths']==g['definitions']==1441
assert not g['outside']and not g['unmapped'] and len(fetch('links'))==1442
assert g['direct']==20 and g['upstream']==423 and len(fetch('state'))==g['focused']
assert all(r['sites']for r in fetch('fields'))and len(fetch('fields'))==697
assert {r['implementation']for r in fetch('dispatch')if r['name']=='other_forms'}=={'Chains.other_forms'}
assert getraw('L-selected-paths.csv')==planfile('L-selected-paths.csv')
for name in ['links','lexical','dispatch','state','fields','other-receivers']:
    assert physical['source']['resolve']['outputs'][name+'.csv']==physical['distribution']['resolve']['outputs'][name+'.csv']
assert len(fetch('paths'))==192
fresh=fetch('journeys')
assert len(fresh)==len({r['key']for r in fresh})==144
summary=collections.Counter()
for row in fresh:
    info=json.loads(row['visit'])
    assert row['closed']=='1'and info['finished']and not info['contacts']
    assert ''.join(e['code']for e in info['wire'])==row['path']
    assert len(info['wire'])<=(3 if row['shape']=='tight'else 20)
    summary.update(n=1,edits=int(row['edits']),calls=int(row['calls']))
    summary[row['outcome']]+=1
assert summary['supported']==84 and summary['held']==48 and summary['unsupported']==12
book=(B/'replay.md').read_bytes()
for name,body in parts(book).items():compile(body,name,'exec')
proof=dict(source=src_commit,decision=decision,identity=dict(bytes=len(target),sha256=pin),static=scans,selected='L',jobs=len(jobs),baseline=manifest['counts']['L'],independent=dict(summary),graph=g,peers=gate['compared'],recipe=sha(book),release='hold',evidence={f.name:sha(f.read_bytes())for f in sorted(O.iterdir())if f.name!='verified.json'})
if '--write'in sys.argv:put(O/'verified.json',proof)
assert proof==report('verified')
print('verified',pin,scans,summary,g)
```

### runner

```python
from pathlib import Path
import re,sys,subprocess
b=Path('forks/fork_4/analysis/v98-build')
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
        if job in ('timing','paths','independent','resolve'):code+=chunks['extra']+'\nfresh('+repr(chunks[job])+')\n'
        else:code+='passed(play())\n'
    subprocess.run([sys.executable,'-IB','-',*flags],input=code.encode(),check=True)
```

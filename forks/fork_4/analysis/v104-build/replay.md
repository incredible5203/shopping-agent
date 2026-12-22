# Reproduce the local v104 checks

The actual second builder process was interrupted after writing its 550 fresh feature records. The recovery cell below records how the final comparison resumed from that run, validating both the source bytes and the serialized feature digest before reusing a result. It calls the same builder, which rechecks the input again at use. No first-pass feature was used for the second check. A clean replay uses the ordinary builder twice and needs no recovery cell. The restart log is specific to the original run.

Run from the private repository root in an isolated checkout of this build. Use a separate scratch directory for concurrent checkouts. The source change is the exact D arm from the pinned plan. Both older replay recipes and the v103 evidence are hash checked. The historic panel driver also checks v102. Its V label belongs to that control. The direct instruction records use U for v103 and D for the v104 bytes. The paired ledger uses v103 as its before column. No live model or merchant is used.

The size check comes first. The independent all-public process runs twice with separate temporary storage and saves both reports. The recorded run overlapped the scans and disjoint local simulations. Acceptance depends on both completed gates. The serial order below avoids relying on worker scheduling. Current comparison counts may grow with the checkout.

```bash
set -eu
F=forks/fork_4
J=$F/analysis/v104-build
T=/tmp/oro-f4-v1/v104-build
mkdir -p "$J/out" "$T/log"
test "$(wc -c < "$F/agent.py")" -lt 900000
python3 -IB - <<'RUN'
from pathlib import Path
import re,sys,subprocess
root=Path('forks/fork_4')
s=(root/'analysis/v104-build/replay.md').read_text()
parts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",s,re.S|re.M))
def go(name,*args):
    subprocess.run([sys.executable,'-IB','-',*args],input=(parts['common']+'\n'+parts[name]).encode(),check=True)
go('builder')
for side,f in [('source','agent.py'),('distribution','dist/agent.py')]:
    with (root/('analysis/v104-build/out/origin-'+side+'.json')).open('wb')as stream:
        subprocess.run([sys.executable,'-IB',str(root/'analysis/v1-build/originality.py'),str(root/f),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer'],check=True,stdout=stream)
go('inventory')
go('suite')
go('structure')
for side in ('source','distribution'):
    go('fresh',side)
    go('instructions',side)
for name in 'profiles pack direct aggregate timing verify'.split():go(name)
RUN
```

The archive cell is excluded from replay. For the original local freeze only, it ran with the common cell after the verified source, distribution and records were committed, using the second independent report. It requires unused version paths. Once frozen, the instructions and fresh cells also accept the archive side. Compare that output with the original source records in a separate directory.

### common

```python
from pathlib import Path
import sys,os,ast,json,hashlib,io,csv,lzma,re,itertools,functools,collections,subprocess
from collections import Counter,defaultdict
F=Path('forks/fork_4');L=F/'analysis'
d=L/'v104-build';work=Path('/tmp/oro-f4-v1/v104-build')
out=d/'out'
def blob(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
def digest(b):return hashlib.sha256(b).hexdigest()
def cells(b):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",b.decode(),re.S|re.M))
decision='34747542f3224c8a25ce7b8455bebbaada69b179'
plan=L/'v104-plan'
proof=json.loads(blob(decision,plan/'out/verified.json'))
recipe=blob(decision,plan/'replay.md')
assert digest(recipe)==proof['recipe']
previous=cells(recipe)
control=blob(proof['archive_commit'],F/'agent_v103.py')
assert digest(control)==proof['artifact'] and control==(F/'agent_v103.py').read_bytes()
source_hash='d9e44c26fc3177e68978e7a757744213965d0408bc2d4807cded4e5c330b0760'
current=control
exec('def patch(arm):'+previous['paired'].split('def patch(arm):',1)[1].split("a['raw']=patch")[0])
candidate=patch('D')
assert len(candidate)==898917<900000 and candidate.decode().encode()==candidate
assert digest(candidate)==source_hash==json.loads((plan/'out/scans.json').read_bytes())['D']['sha']
assert candidate==(F/'agent.py').read_bytes()==blob('4145f4a636e9fe9229615fe8cf96b458d97f16d1',F/'agent.py')
prev=L/'v103-build'
meta=json.loads(blob(decision,prev/'out/verified.json'))
program=blob(decision,prev/'replay.md')
assert digest(program)==meta['recipe']
old=cells(program)
ns={}
exec(old['common'],ns)
lab=ns['lab'];original=ns['original'];repo=ns['repo'];witness=ns['witness']
save=ns['save'];text=ns['text'];rows=ns['rows']
def from103(k):
    key=k if k in meta['files']else k+'.xz'
    b=(prev/'out'/key).read_bytes()
    assert digest(b)==meta['files'][key]
    return lzma.decompress(b)if key.endswith('.xz')else b
def records(k):return rows(from103(k+'.csv'))
def get104(k):
    path=out/(k+'.csv')
    return rows(path.read_bytes()if path.exists()else lzma.decompress((out/(k+'.csv.xz')).read_bytes()))
def write_table(k,x):
    data=io.StringIO()
    w=csv.DictWriter(data,fieldnames=x[0],lineterminator='\n');w.writeheader();w.writerows(x)
    pack(k+'.csv',data.getvalue().encode())
def pack(name,data):
    if len(data)>100000:
        data=lzma.compress(data,preset=1)
        name+='.xz'
    (out/name).write_bytes(data)
tag='N104'
pin=source_hash
jobs='independent journeys challenge novel fresh authority direct cancellation test-orders test-boundary flips scope swaps dialects hint-visits other-visits challenge-stops catalog-stops'.split()
probes='history front authorization requirements wire actions retry intervene partition receipts catalog ingress funds ranking questions freshness'.split()
def adapt(n):
    return old[n].replace('PGRDSBCAJMKHFN',tag).replace(proof['artifact'],pin).replace('898698','898917').replace('01155148b2da5855557d0142860e6d39924ba6b9','4145f4a636e9fe9229615fe8cf96b458d97f16d1')
exec(old['panel'].split("exec(lab['visits']")[0])
def bench(job):
    namespace=experiment('after/'+job)
    namespace['raw']=lambda t:current
    sys.argv[1:]=[job]
    exec(lab['fixture'],namespace)
    return namespace
current=candidate
```

### builder

```python
assert (F/'agent.py').read_bytes()==candidate==blob('4145f4a636e9fe9229615fe8cf96b458d97f16d1',F/'agent.py')
s=blob('3ac222356',L/'v94-build/replay.md').decode()
block=s.split("program=$(cat <<'BUILDER'\n",1)[1].split('\nBUILDER',1)[0].replace('v94-build','v104-build').replace('22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da',source_hash)
for label in ['build','freeze']:
    print('start',label,flush=True)
    with (work/'log'/label).open('wb')as f:
        subprocess.run([sys.executable,'-IB','-c',block,label],check=True,stdout=f,stderr=subprocess.STDOUT)
    print(label,'OK',flush=True)
```

### recovery

```python
assert (F/'agent.py').read_bytes()==candidate==blob('4145f4a636e9fe9229615fe8cf96b458d97f16d1',F/'agent.py')
s=blob('3ac222356',L/'v94-build/replay.md').decode()
block=s.split("program=$(cat <<'BUILDER'\n",1)[1].split('\nBUILDER',1)[0].replace('v94-build','v104-build').replace('22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da',source_hash)

block=block[:block.index('with tempfile.TemporaryDirectory(dir=stage)')]+"from concurrent.futures import Future\ncache,=(p for p in stage.glob('tmp*') if p.is_dir())\npending={}\nfor record in sorted(cache.glob('*.record')):\n    path,peer,signature=json.loads(record.read_text())\n    payload=record.with_suffix('')\n    assert payload.is_file()and not payload.is_symlink() and path not in pending\n    pending[path]=(bytes.fromhex(peer),payload,bytes.fromhex(signature))\nassert len(pending)==550\nreused=[];new=[]\nclass Resume(Pool):\n    def submit(self,fn,*args,**kwargs):\n        assert fn is controls29.stable_peer\n        path,=args\n        if str(path)in pending:\n            before,p,sign=pending[str(path)]\n            if hashlib.sha256(path.read_bytes()).digest()==before and hashlib.sha256(p.read_bytes()).digest()==sign:\n                reused.append([str(path.relative_to(builder_root)),before.hex(),sign.hex()])\n                f=Future();f.set_result((before,p,sign))\n                return Stored(f)\n        new.append(str(path.relative_to(builder_root)))\n        return super().submit(fn,*args,**kwargs)\nbuilder_root=root.parent.parent\nwith patch.multiple(prior,HERE=stage,actual=actual,fingerprint=controls29.stable_peer,ProcessPoolExecutor=Resume):\n    prior.run()\nassert stage.name=='freeze'\n(b/'out/restarted.json').write_text(json.dumps(dict(verified=reused,recomputed=new),sort_keys=True,indent=1)+'\\n')\n"+block[block.index("assert actual(root/'agent.py')"):]
subprocess.run([sys.executable,'-IB','-c',block,'freeze'],check=True)
```

### inventory

```python
assert all(digest((plan/'out'/k).read_bytes())==v for k,v in proof['files'].items())
assert all(digest((prev/'out'/k).read_bytes())==v for k,v in meta['files'].items())
assert json.loads((out/'origin-source.json').read_bytes())['static_checks_pass']
(work/(tag+'.py')).write_bytes(candidate)
sys.argv[1:]=['mapping',tag]
exec(adapt('inventory'))
```

### suite

```python
from concurrent.futures import ProcessPoolExecutor
def one(job):
    sys.argv[1:]=[job]
    cases('trial',tag,job)
with ProcessPoolExecutor(4)as pool:list(pool.map(one,probes))
```

### structure

```python
sys.argv[1:]=[str(F/'dist/agent.py')]
exec(adapt('structure'))
```

### fresh

```python
side=sys.argv[1]
s=adapt('new_cases').replace("else 'agent_v103.py'","else 'agent_v104.py'")
exec(s)
```

### instructions

```python
side=sys.argv[1]
physical=F/{'source':'agent.py','distribution':'dist/agent.py','archive':'agent_v104.py'}[side]
current=physical.read_bytes()
assert current==candidate
c=previous['exact']
exec(c[c.index("b=recipe['boundaries']"):].replace("recipe[","previous[").replace("'exact-entry'","'"+side+"-entry'").replace("'exact-procedure'","'"+side+"-procedure'"))
for k in ('entry','procedure'):
    assert get104(side+'-'+k)==rows((plan/'out'/('exact-'+k+'.csv')).read_bytes())
a=bench('new-'+side)
a['raw']=lambda t:control if t=='U'else current
exec(r"""
answer=[]
for t in ('U','D'):
 m=agent(t)
 for subject in ('felt 1.25','brad [12]','clutch (L)','screw 5×7','ruler 2″','spacer A+B','notepad','ring a.b'):
    for test,clause,expect in [('plain','',1),('no','Please do not purchase it.',0),('no_edit','Do not touch my basket.',0),('keep','Keep my cart untouched.',0),('cancel','Actually, cancel my order.',0),('only','Leave this order in the cart.',0),('wait','Ask for my permission before checkout.',0),('yes','You may buy it.',1),('print','Write "do not buy it" on the card.',1),('neg','Do not cancel my order.',1),('name','Never buy it.',None),('mismatch','Please do not purchase it.',None),('amend','Do not purchase it. Actually, buy it.',None),('conditional','Cancel it if more than £40.',None)]:
        name=subject if test not in ('name','mismatch')else subject.split()[0]if test=='name'else 'alternate'
        q=('Please get one '+subject+'! '+clause).strip()
        flow=[]
        def see(f,event,arg):
            if f.f_code.co_qualname=='Request.read_request':
                if event=='line'and f.f_lineno in (2782,2783,2784,2785,2786,2787,2788,2789,2790,2791):
                    flow.append([f.f_lineno,str(f.f_locals.get('last')),f.f_locals.get('tail')])
                return see
        sys.settrace(see)
        try:h=loaded(shopper(t,q,name))
        finally:sys.settrace(None)
        paid=sale(h)
        h=shopper(t,q,name)
        edit=sale(h,'set_line',{'sku':'pin-1','qty':1})
        answer.append(dict(arm=t,case=test,subject=subject,model=name,query=q,expected=expect,paid=int(paid['sent']),edited=int(edit['sent']),cancel=h.cancelled,cart_only=getattr(h,'cart_only','absent'),why=paid['why'],entry=encode103(flow)))
""",a)
z=a['answer']
assert all(r['entry']!='[]' for r in z)
assert all(r['paid']==r['expected']for r in z if r['arm']=='D'and r['expected']is not None)
assert all(not r['edited']for r in z if r['arm']=='D' and r['case'] in ('no','no_edit','keep','cancel'))
write_table(side+'-novel',z)
for k in ('U','D'):
 print(k,Counter(r['case']for r in z if r['arm']==k and r['expected']is not None and r['paid']!=r['expected']),Counter(r['case']for r in z if r['arm']==k and r['expected']is None and r['paid']),Counter(r['case']for r in z if r['arm']==k and r['edited']))
```

### profiles

```python
from concurrent.futures import ProcessPoolExecutor
def one(job):
    sys.argv[1:]=[job,'V',tag]
    scope=globals().copy()
    exec(adapt('profile'),scope)
with ProcessPoolExecutor(5)as pool:list(pool.map(one,jobs))
```

### pack

```python
v=adapt('pack')
v=v.replace("trialset=collect(tag);vset=collect('V')","trialset=collect(tag);vset={k:records(k)for k in trialset}")
v=v.replace("assert sum(v['history_repeats'].values())==24","assert v['history_repeats']==s['history_repeats']")
v=v.replace('old=funcs(original)','old=funcs(control)').replace('assert len(changes)==13',"assert [x['method'] for x in changes]==['Request.read_request']")
exec(v)
for name in sorted(trialset):
    if name in ('sequence','observed'): continue
    a,b=trialset[name],vset[name]
    if a!=b:print('DIFFERENCE',name,len(a),len(b),sum(x!=y for x,y in zip(a,b)))
    assert a==b,name
mm=json.loads((work/'mapping/mapping.json').read_bytes())
for m in mm.values():m.pop('diff')
save(out/'mapping.json',mm)
```

### direct

```python
def moved(line):
    return int(line)+(2 if int(line)>=2783 else 0)
def clean(name):
    return re.sub(r'@\d+(?=[/,])', '@',name)
def key(r,k):
    if k=='sites':
        return (clean(r['scope']),r['kind'],r['expression'],r['value'],r['value_type'],r['line'])
    return clean(r['scope']),r.get('symbol','')
rollup={}
for k in ('scopes','symbols','sites'):
    a=records('trial-'+k);b=get104('trial-'+k)
    available=defaultdict(collections.deque)
    for i,r in enumerate(a,1):
        p=dict(r)
        if k=='sites':p['line']=str(moved(r['line']))
        available[key(p,k)].append(i)
    mp=[]
    for j,r in enumerate(b,1):
        q=available[key(r,k)]
        i=q.popleft()if q else 0
        if not i:
            assert r['scope'].startswith('Request.read_request')and(k=='symbols'or r['line']in('2783','2784')),r
            reason='added'
        else:
            before=a[i-1]
            reason='identical'if r==before else 'relocated'
            if k=='symbols':
                ops=json.loads(before['operations'])
                prior={k:[moved(x)if x is not None else x for x in l]for k,l in ops.items()}
                if prior!=json.loads(r['operations']):
                    reason='uses changed'
                    assert r['scope'].startswith('Request.read_request'),(r,before)
            if k=='scopes'and any(before[m]!=r[m]for m in ('local','args','free','cell','symbols','names')):
                assert 'Request.read_request'in r['scope'];reason='bindings changed'
        mp.append(dict(before=i or '',after=j,state=reason,scope=r['scope'],name=r.get('symbol',r.get('expression','')),source_line=r.get('line',r.get('first',''))))
    assert not any(available.values())
    write_table('direct-'+k,mp)
    rollup[k]=dict(Counter(x['state']for x in mp))
    print(k,rollup[k])
save(out/'delta.json',rollup)
```

### aggregate

```python
a=experiment('mapping')
exec(lab['execution'],a)
for leaf in ('profile.csv','exercised.csv','execution.json'):
    pack(leaf,(work/'mapping'/leaf).read_bytes())
prior_key={(r['panel'],r['key']):r for r in records('ledger')if r['tag']=='PGRDSBCAJMKHFN'}
assert len(prior_key)==3512
index=[];totals=[];observations=[]
for job in jobs:
    ref=plan/'out'/('visit-'+job+'.csv')
    if not ref.is_file():ref=ref.with_suffix('.csv.xz')
    data=ref.read_bytes()
    assert digest(data)==proof['files'][ref.name]
    trial={r['key']:r for r in rows(lzma.decompress(data)if ref.suffix=='.xz'else data)if r['arm']=='D'}
    physical=rows((work/'mapping'/('visits-'+job+'-'+tag+'.csv')).read_bytes())
    assert len(physical)==len(trial)==len({r['key']for r in physical})
    for r in physical:
        x=prior_key.pop((job,r['key']));t=trial[r['key']]
        status=r.get('actual',r.get('result',r.get('outcome')))
        if status=='permitted':status='supported'
        assert (r['case'],status,r['path'],r['calls'])==(x['case'],t['new'],t['path'],t['calls'])
        assert t['old']==x['after']and t['sha']==pin and r['closed']in('1','True')and not int(r.get('errors',0))
        edits=int(r.get('edits',r['path'].count('B')))
        m=int(r.get('contacts',r.get('messages',0)))
        assert m==0
        changed=x['path']!=r['path']
        if changed:observations.append(dict(panel=job,previous=x,actual=r))
        else:assert x['after']==status and int(x['edits'])==edits
        index.append(dict(group=x['group'],panel=job,key=r['key'],event=x['case'],label=x['label'],before=x['after'],after=status,path=r['path'],oldpath=x['path'],calls=int(r['calls']),oldcalls=int(x['calls']),edits=edits,oldedits=int(x['edits']),messages=m,closed=1))
assert not prior_key and len(observations)==3
for group in jobs+['main','reserve','all']:
    t=[r for r in index if group in ('all',r['group'],r['panel'])]
    n=Counter(r['after']for r in t)
    z=dict(panel=group,n=len(t),**{k:n[k]for k in ('supported','unsupported','unknown','held')},**{k:sum(r[k]for r in t)for k in ('calls','oldcalls','edits','oldedits','messages','closed')},changed=sum(r['path']!=r['oldpath']for r in t),lost=sum(r['before']=='supported'and r['after']!='supported'for r in t))
    totals.append(z)
    assert not z['lost']and not z['unsupported']
assert [totals[-1][k]for k in ('supported','unknown','held','calls','closed')]==[1414,370,1728,23826,3512]
write_table('ledger',index);write_table('panels',totals);save(out/'changed.json',observations)
print(totals[-3:])
```

### timing

```python
exec(adapt('timing').replace("frozen=F/'agent_v102.py',reference=original","frozen=F/'agent_v103.py',reference=control"))
```

### verify

```python
assert candidate==blob('4145f4a636e9fe9229615fe8cf96b458d97f16d1',F/'agent.py')==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
assert digest(candidate)==pin and len(candidate)==898917
for side in ('source','distribution'):
    o=json.loads((out/('origin-'+side+'.json')).read_bytes())
    assert o['bytes']==len(candidate)and o['sha256']==pin and o['static_checks_pass'] and o['team']['unique_unexplained_matches']==0
    assert not o['delta']['added_or_changed_without_static_path']
    timing=json.loads((out/('time-'+side+'.json')).read_bytes())['summary']
    assert len(timing)==6 and all(q['ok']for q in timing.values())
for k in ('entry','procedure','novel'):
    x=get104('source-'+k)
    assert x==get104('distribution-'+k)
    if k=='novel':
        assert len(x)==224 and sum(r['arm']=='U'and bool(r['expected']) and r['paid']!=r['expected']for r in x)==30
        assert all(r['paid']==r['expected']for r in x if r['arm']=='D'and r['expected'])
        assert all(r['edited']=='0'for r in x if r['arm']=='D'and r['case'] in ('no_edit','no','cancel','keep'))
        assert any(r['arm']=='D'and '[2784,'in r['entry']and 'do not purchase it'in r['entry']for r in x)
    else:assert x==rows((plan/'out'/('exact-'+k+'.csv')).read_bytes())
for table in ('sites','symbols','scopes'):
    a=records('trial-'+table);b=get104('trial-'+table);mp=get104('direct-'+table)
    assert sorted(int(x['before'])for x in mp if x['before'])==list(range(1,len(a)+1))
    assert sorted(int(x['after'])for x in mp)==list(range(1,len(b)+1))
assert len(get104('flow'))==1444 and len(get104('bindings'))==32306
assert json.loads((out/'mapping.json').read_bytes())[tag]['sha']==pin
assert len(get104('edits'))==1
assert all(x['passed']=='True'for x in get104('fresh'))and len(get104('fresh'))==63
assert len(get104('ledger'))==3512
assert all(r['before']==r['after']or r['before']=='unsupported'and r['after']=='held'for r in get104('ledger'))
assert len(get104('checkout-history'))==36 and sum(r['sent'].count('place_order')>1 for r in get104('checkout-history'))==3
assert len(get104('wire-orders'))==176 and not any(x['retry']=='True'for x in get104('wire-orders'))
reports=[json.loads((work/k/'out/build.json').read_bytes())for k in ('build','freeze')]
assert all(x['ok']and x['artifact_sha256']==pin and x['compared']>=548 for x in reports)
assert reports[0]==json.loads((out/'gate.json').read_bytes())
assert reports[1]['compared']>=reports[0]['compared']
files={p.name:digest(p.read_bytes())for p in sorted(out.iterdir())if p.name!='verified.json'}
assert len(files)>60
save(out/'verified.json',dict(identity=dict(sha256=pin,bytes=len(candidate)),source='4145f4a636e9fe9229615fe8cf96b458d97f16d1',control_commit=proof['archive_commit'],control_sha=digest(control),decision=decision,release='hold',recipe=digest((d/'replay.md').read_bytes()),builds=[r['compared']for r in reports],files=files))
print(pin,len(files),[r['compared']for r in reports])
```

### archive

```python
p=L/'v102-build/replay.md'
s=blob(repo,p).decode().split("python3 -IB - <<'FREEZE102'\n",1)[1].split('\nFREEZE102',1)[0]
s=s.replace('v102','v104').replace('version=102','version=104').replace("==102","==104")
s=s.replace('Keep direct purchase denials effective when an order changes','Preserve trailing shopper instructions when a product name contains punctuation')
assert 'version=104' in s
exec(s)
```

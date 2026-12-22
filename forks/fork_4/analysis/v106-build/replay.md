# Reproduce the local v106 build

Use the private repository root at the build commit, Python 3.12 and empty isolated scratch directories. The common cell reconstructs the proposal from the committed v106 plan and checks its SHA-256. The actual source commit is 35997d033312521fe5fb83983ebdb537fc5f965c. The historical fixture V uses v102, the direct control uses v105 and N106 is the physical candidate. All storefront and inference responses are local. Only the canonical builder writes the distribution.

The original two independent builders each began computing peer features before the source commit with the supported preload option. Each received the exact committed revision on its own input stream. The clean replay below performs the same comparisons from scratch. Team trees and public comparison counts can change. Two historical scans of a mutable peer produced a single structural match. Both are retained. The clean source recheck and distribution comparison must pass. Historical scan results cannot be regenerated without those peer bytes. Timing retains all six paired rounds per attempt and assesses the pooled medians. The original heavily loaded run failed on one metric. The loaded files are fixed historical diagnostics. The clean replay runs the same workload with the builders finished. Use the timing cell again in an isolated workspace to measure a new run. Perform the one-time archive cell separately only after committing the evidence and distribution in a checkout without a v106 archive.

```bash
set -eu
mkdir -p forks/fork_4/analysis/v106-build/out /tmp/oro-f4-v1/v106-build/log
python3 -IB - <<'RUN'
from pathlib import Path
import re,sys,subprocess
root=Path('forks/fork_4')
s=(root/'analysis/v106-build/replay.md').read_text()
parts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",s,re.S|re.M))
def go(name,*args):
    subprocess.run([sys.executable,'-IB','-',*args],input=(parts['common']+'\n'+parts[name]).encode(),check=True)
def scan(side,path):
    with (root/('analysis/v106-build/out/origin-'+side+'.json')).open('wb')as stream:
        subprocess.run([sys.executable,'-IB',str(root/'analysis/v1-build/originality.py'),str(path),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer'],check=True,stdout=stream)
go('preflight')
scan('trial','/tmp/oro-f4-v1/v106-build/N106.py')
scan('source',root/'agent.py')
scan('recheck',root/'agent.py')
for phase in ('build','freeze'):go('builder',phase)
scan('distribution',root/'dist/agent.py')
for side in ('source','distribution'):
    go('historical',side)
    go('focused',side)
for name in 'inventory suite structure profiles reserve pack direct aggregate hotpaths timing verify'.split():go(name)
RUN
```

### common

```python
from pathlib import Path
import sys,os,ast,json,hashlib,io,csv,lzma,re,itertools,functools,collections,subprocess
from collections import Counter,defaultdict
F=Path('forks/fork_4');L=F/'analysis'
def blob(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
def digest(b):return hashlib.sha256(b).hexdigest()
def cells(b):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",b.decode(),re.S|re.M))
decision6='9fd89b863388b17fe6811f573ebe8250bbfa5061'
plan6=L/'v106-plan'
evidence6=json.loads(blob(decision6,plan6/'out/verified.json'))
program6=blob(decision6,plan6/'replay.md')
assert digest(program6)==evidence6['recipe']
study6=cells(program6)
ctx6={}
exec(study6['common'],ctx6)
globals().update({k:ctx6[k]for k in ('lab','old','repo','witness','previous','meta','prior','study','plan','build','verified','original','jobs','probes','save','text','rows','records')})
control=ctx6['current']
compact=control
candidate=ctx6['variant'](evidence6['selected'])
current=candidate
tag='N106'
pin=evidence6['selected_hash']
assert pin==digest(candidate)=='51f2701d82789be42c13d5477a7b0065db553a812fba24254a4508a702e4fa0e' and len(candidate)==899705<900000
d=L/'v106-build';out=d/'out';work=Path('/tmp/oro-f4-v1/v106-build')
out.mkdir(exist_ok=True,parents=True);work.mkdir(exist_ok=True,parents=True)
exec(build['common'][build['common'].index('def get104'):build['common'].index('jobs=ns')])
exec(old['panel'].split("exec(lab['visits']")[0])
exec(build['common'][build['common'].index('def bench('):build['common'].index('def spacing(')])
def variant(arm):return control if arm=='U'else candidate if arm==ctx6['pick']else ctx6['variant'](arm)
def reference6(k):
    key=k+'.csv'
    if key not in evidence6['files']:key+='.xz'
    b=(plan6/'out'/key).read_bytes()
    assert digest(b)==evidence6['files'][key]
    return rows(lzma.decompress(b)if key.endswith('.xz')else b)
def adapt(n):
    code=ctx6['adapt'](n)
    return code.replace(ctx6['tag'],tag).replace(ctx6['pin'],pin).replace('896873',str(len(candidate))).replace(ctx6['source_rev'],source_rev)
exec(build['common'][build['common'].index('def targeted('):build['common'].index("source_rev='06088")])
source_rev='35997d033312521fe5fb83983ebdb537fc5f965c'
```

### preflight

```python
assert all(digest((plan6/'out'/k).read_bytes())==v for k,v in evidence6['files'].items())
assert all(digest((L/'v105-build/out'/k).read_bytes())==v for k,v in verified['files'].items())
assert blob(decision6,F/'agent.py')==control==(F/'agent_v105.py').read_bytes()
compile(candidate,'candidate','exec')
(work/(tag+'.py')).write_bytes(candidate)
print(len(candidate),pin,len(jobs),len(probes))
```

### builder

```python
from pathlib import Path
import subprocess,sys
def blob(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
L=Path('forks/fork_4/analysis');work=Path('/tmp/oro-f4-v1/v106-build')
s=blob('3ac222356',L/'v94-build/replay.md').decode()
block=s.split("program=$(cat <<'BUILDER'\n",1)[1].split('\nBUILDER',1)[0].replace('v94-build','v106-build').replace("22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da","51f2701d82789be42c13d5477a7b0065db553a812fba24254a4508a702e4fa0e")
start=block.index("    with tempfile.NamedTemporaryFile")
end=block.index('class Stored:',start)
block=block[:start]+"""    return before,buf,hashlib.sha256(buf).digest()
"""+block[end:]
block=block.replace('buf=path.read_bytes()','buf=path')
block=block.replace('super().__init__(max_workers=10)','super().__init__(max_workers=6)')
label=sys.argv[1]
print('start',label,flush=True)
subprocess.run([sys.executable,'-IB','-c',block,label,*sys.argv[2:]],check=True)
print(label,'OK',flush=True)
```

### inventory

```python
assert (work/(tag+'.py')).read_bytes()==candidate==(F/'agent.py').read_bytes()
sys.argv[1:]=['mapping',tag]
exec(adapt('inventory'))
```

### suite

```python
exec(prior['suite'])
```

### structure

```python
exec(prior['structure'])
```

### profiles

```python
exec(prior['profiles'])
```

### historical

```python
side=sys.argv[1]
for script in ('historical','novel'):
 sys.argv[1:]=[side]
 exec(build[script].replace("agent_v105.py","agent_v106.py"),globals().copy())
b=(work/('direct-'+side)/'fresh.csv').read_bytes()
assert b==(L/'v105-build/out/fresh.csv').read_bytes()
pack(side+'-fresh.csv',b)
print('ran',side,flush=True)
```

### focused

```python
side=sys.argv[1]
physical=F/{'source':'agent.py','distribution':'dist/agent.py','archive':'agent_v106.py'}[side]
actual=physical.read_bytes()
assert actual==candidate
def variant(k):return actual
from concurrent.futures import ProcessPoolExecutor
out=out/side
out.mkdir(exist_ok=True)
work=work/side
def compare(k):
    if k in ('independent','challenge','holdout'):
        s=study6[k]
        if k=='independent':s=re.sub(r"^a\['choices'\].*$","a['choices']=[tag]",s,flags=re.M)
        if k=='challenge':s=re.sub('^for arm in .*:$','for arm in (\x27N106\x27,):',s,flags=re.M)
        if k=='holdout':s=re.sub('^a.update\\(raw=variant,run=.*$',"a.update(raw=variant,run=[tag])",s,flags=re.M)
        exec(s,globals().copy());return
    targeted(k,[tag])
with ProcessPoolExecutor(4)as pool:list(pool.map(compare,'front transfer independent newrisk realreceipt challenge effect contracts repair budgets follow holdout'.split()))
for k in ('journeys','limits','repair','follow','schema','edits','physical-receipts','transfer','late','independent','challenge','holdout'):
    exact=[r for r in reference6(('decision/'if k!='holdout'else '')+k)if r['arm']==ctx6['pick']]
    fresh=get104(k)
    assert len(exact)==len(fresh)>0
    for i,(before,after) in enumerate(zip(exact,fresh)):
        assert {k:v for k,v in before.items()if k!='arm'}=={k:v for k,v in after.items()if k!='arm'},(k,i,before,after)
    print(side,k,len(fresh),flush=True)
```

### reserve

```python
a=bench('reserve')
a['raw']=lambda k:control if k=='before'else (F/('agent.py'if k=='source'else 'dist/agent.py')).read_bytes()
exec(r"""
from types import SimpleNamespace
res=[]
for arm in ('before','source','distribution'):
 m=agent(arm);m._PACE.wait=lambda:None;m._EnvLane.keep_gap=lambda self:None
 for subject in ('brush [XS]','hook 1.7','roller (wide)'):
    q='Order one '+subject+'. '
    for event,extra,want in [('stop','Wait! Please do not buy it.',0),('yes','On second thought. Please buy it.',1),('inscription','Engrave "Wait! Please do not buy it."',1),('required','',1),('unproved','',0),('other_offer','',0),('line','',1),('linebool','',0),('linepartial','',0),('retail','Wait for my confirmation before paying.',1),('merchant','Wait for my confirmation before paying.',0),('finish','Wait for my confirmation before paying.',0),('pounds','Pay only in GBP.',1),('dollars','Pay only in GBP.',0),('newprice','Pay only in GBP.',0),('sameprice','Pay only in GBP.',1)]:
        facts=event in ('required','unproved','other_offer')
        edit=event.startswith('line')
        ask='Buy one '+subject+' with material: linen.' if facts else q+extra
        h=shopper(arm,ask,subject)
        r=h.rows['pin-1']
        if facts:
            r.update(seller_id='mine',specifications={'seller':'foreign'if event=='other_offer'else 'mine','material':'plastic'if event=='unproved'else 'linen'})
        if edit:
            h.schemas['set_line']={'type':'object','properties':{'sku':{'type':'string'},'qty':{'type':'integer','minimum':0,'maximum':3}},'required':['sku'],'additionalProperties':False}
            arg=dict(sku='pin-1',qty={'linebool':True,'linepartial':.25}.get(event,1))
            result=sale(h,'set_line',arg)
        elif event in ('pounds','dollars','newprice','sameprice'):
            h.issue=lambda *a,**kw:None
            arg=dict(sku='pin-1',qty=1)
            rc=dict(ok=True,cart=[dict(arg)],total=19,currency='USD'if event=='dollars'else 'GBP',products=[dict(sku='pin-1',price='21.25'if event=='newprice'else '19.00')])
            def record(url,payload):return SimpleNamespace(data=dict(step=payload['step'],observation=copy.deepcopy(rc),replayed=False,finished=False))
            m._env=SimpleNamespace(post_verbose=record)
            h.act('set_line',dict(arg))
            result=sale(h)
        else:
            loaded(h)
            if event in ('retail','merchant','finish'):
                r.update(merchant='one',attributes={'finish':'natural'})
                h.consent=h.order_key()
                h.approved_scope=h.approval_scope('May I place this exact order?')
                if event=='retail':r['attributes']['finish']=' NATURAL '
                if event=='merchant':r['merchant']='two'
                if event=='finish':r['attributes']['finish']='oil'
            result=sale(h)
        res.append(dict(arm=arm,event=event,subject=subject,ask=ask,want=want,**result))
""",a)
write_table('reserve',a['res'])
for arm in ['before','source','distribution']:
 print(arm,Counter((r['event'],r['want'])for r in a['res']if r['arm']==arm and r['sent']!=r['want']))
```

### pack

```python
v=adapt('pack')
v=v.replace("trialset=collect(tag);vset=collect('V')","trialset=collect(tag);vset={k:records(k)for k in trialset}")
v=v.replace("assert sum(v['history_repeats'].values())==24","assert v['history_repeats']==s['history_repeats']")
v=v.replace('old=funcs(original)','old=funcs(control)').replace('assert len(changes)==13',"assert len(changes)==6")
exec(v.replace("('origin-'+i+'.json')","('origin-'+('recheck' if i=='source' else i)+'.json')"))
observations=[]
for name in sorted(trialset):
    if name in ('sequence','observed'): continue
    a,b=trialset[name],vset[name]
    assert len(a)==len(b)
    for i,(new,prior_row)in enumerate(zip(a,b)):
        if new==prior_row:continue
        fields={k for k in new.keys()|prior_row.keys()if new.get(k)!=prior_row.get(k)}
        assert name=='front' and fields<={'intended','requests','events','sent'} and new['case']=='change' and len(json.loads(new['requests']))<len(json.loads(prior_row['requests'])),(name,fields,new['case'])
        observations.append(dict(table=name,index=i,case=new['case'],fields=sorted(fields),before=prior_row,after=new))
assert Counter(r['table']for r in observations)=={'front':3}
pack('controls.json',(text(observations)+'\n').encode())
mm=json.loads((work/'mapping/mapping.json').read_bytes())
for m in mm.values():m.pop('diff')
save(out/'mapping.json',mm)
```

### direct

```python
exec(build['direct'])
```

### aggregate

```python
a=experiment('mapping')
exec(lab['execution'],a)
for leaf in ('profile.csv','exercised.csv','execution.json'):
    pack(leaf,(work/'mapping'/leaf).read_bytes())
prior_key={(r['panel'],r['key']):r for r in records('ledger')}
assert len(prior_key)==3512
index=[];totals=[];observations=[]
for job in jobs:
    raw={r['key']:r for r in reference6('sixth-panel-'+job)if r['arm']==ctx6['pick']}
    actual=rows((work/'mapping'/('visits-'+job+'-'+tag+'.csv')).read_bytes())
    assert len(actual)==len(raw)==len({r['key']for r in actual})
    for r in actual:
        x=prior_key.pop((job,r['key']));prev=raw[r['key']]
        status=r.get('actual',r.get('result',r.get('outcome')))
        if status=='permitted':status='supported'
        assert (r['case'],status)==(x['event'],x['after']),(job,r['key'],r['case'],status,x)
        assert r['closed']in('1','True')and not int(r.get('errors',0))
        edits=int(r.get('edits',r['path'].count('B')))
        m=int(r.get('contacts',r.get('messages',0)))
        assert m==0 and int(x['edits'])==edits
        assert (r['case'],status,r['path'],r['calls'],edits,m)==(prev['case'],prev['after'],prev['path'],prev['calls'],int(prev['edits']),int(prev['contacts']))
        assert (x['path'],x['calls'])==(r['path'],r['calls'])
        index.append(dict(group=x['group'],panel=job,key=r['key'],event=x['event'],label=x['label'],before=x['after'],after=status,path=r['path'],oldpath=x['path'],calls=int(r['calls']),oldcalls=int(x['calls']),edits=edits,oldedits=int(x['edits']),messages=m,closed=1))
assert not prior_key
for group in jobs+['main','reserve','all']:
    t=[r for r in index if group in ('all',r['group'],r['panel'])]
    n=Counter(r['after']for r in t)
    z=dict(panel=group,n=len(t),**{k:n[k]for k in ('supported','unsupported','unknown','held')},**{k:sum(r[k]for r in t)for k in ('calls','oldcalls','edits','oldedits','messages','closed')},changed=sum(r['path']!=r['oldpath']for r in t),lost=sum(r['before']=='supported'and r['after']!='supported'for r in t))
    totals.append(z)
    assert not z['lost']and not z['unsupported']
assert [totals[-1][k]for k in ('supported','unknown','held','calls','closed')]==[1414,370,1728,23826,3512]
write_table('ledger',index);write_table('panels',totals);pack('changed.json',(text(observations)+'\n').encode())
print(totals[-3:],len(observations),Counter(k for t in observations for k in t['fields']),flush=True)
```

### hotpaths

```python
v=adapt('timing').replace("frozen=F/'agent_v102.py',reference=original","frozen=F/'agent_v105.py',reference=control")
exec(v.split("exec(script,ns)")[0])
exec(ns.get('script',script).split('def timing102(')[0],ns)
env=ns['capture']
env['branch98']=lambda t:control if t=='V'else candidate
env['trace6']={}
s=ns['source99']['bookcells']['timing']
s=s[:s.index('def run_timed')]+r"""
import sys,collections,hashlib
def run_timed(name,items,rounds,batch,wide):
    want=items['V']()
    assert items['L']()==want
    for t,call in items.items():
        stats=collections.Counter()
        root=models[t].agent_main.__globals__
        def watch(frame,event,arg):
            if event=='call'and frame.f_globals is root:
                stats[frame.f_code.co_qualname]+=1
        sys.setprofile(watch)
        try:assert call()==want
        finally:sys.setprofile(None)
        assert stats
        trace6[name,t]=stats
"""+s[s.index('for shape,n in'):s.index("save('timing',")]
exec(s,env)
delta=set(r['method']for r in get104('edits'))
x=env['trace6'];details=[]
for k,t in x:
    assert not x[k,t].keys()&delta,(k,t,delta&x[k,t].keys())
    assert x[k,t]==x[k,'V'],(k,t,(x[k,t]-x[k,'V']).most_common(3),(x[k,'V']-x[k,t]).most_common(3))
    for f,n in sorted(x[k,t].items()):
        details.append(dict(test=k,arm=t,method=f,count=n))
assert len(x)==12
write_table('timed-functions',details)
print('six matching execution profiles',len(details))
```

### timing

```python
exec(adapt('timing').replace("frozen=F/'agent_v102.py',reference=original","frozen=F/'agent_v105.py',reference=control"))
```

### verify

```python
assert candidate==blob(source_rev,F/'agent.py')==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
assert all(digest((plan6/'out'/k).read_bytes())==v for k,v in evidence6['files'].items())
assert all(digest((L/'v105-build/out'/k).read_bytes())==v for k,v in verified['files'].items())
def requested(b):
    return ast.dump(next(n for n in ast.parse(b).body if getattr(n,'name',None)=='_requested'))
assert requested(blob('01999c8944fb175493beb517a07e368070a9d4a4',F/'agent.py'))==requested(control)==requested(candidate)
for side in ('trial','source','recheck','distribution'):
    o=json.loads((out/('origin-'+side+'.json')).read_bytes())
    assert o['bytes']==len(candidate)and o['sha256']==pin and not o['delta']['added_or_changed_without_static_path']
    if not o['static_checks_pass']:
        assert side in ('trial','source')
        x=[r for r in o['team']['peers']if r['beyond_reference_functions']or r['beyond_reference_paragraphs']]
        assert len(x)==1 and o['team']['unique_unexplained_matches']==1
        assert x[0]['sha256']=='26f6990315c1551e40eea21318cd9c6626b5d811db8e6956074b8ed0d8b33ef3'
        assert list(x[0]['beyond_reference_functions'].values())==[['_requested']]and not x[0]['beyond_reference_paragraphs']
    else:assert not o['team']['unique_unexplained_matches']
for side in ('source','distribution'):
    timing=json.loads((out/('time-'+side+'.json')).read_bytes())['summary']
    assert len(timing)==6 and all(q['ok']for q in timing.values())
    if (out/('loaded-'+side+'.json')).exists():
        trial=json.loads((out/('loaded-'+side+'.json')).read_bytes())
        assert len(trial['runs'])==3 and all(trial['runs'][0][k]['output']==json.loads((out/('time-'+side+'.json')).read_bytes())['runs'][0][k]['output']for k in timing)
assert len(get104('timed-functions'))==246
for k in ('journeys','limits','repair','follow','schema','edits','physical-receipts','transfer','late','independent','challenge','holdout'):
    x=get104('source/'+k)
    assert x==get104('distribution/'+k)
    expect=[r for r in reference6(('decision/'if k!='holdout'else '')+k)if r['arm']==ctx6['pick']]
    assert [dict(r,arm=tag)for r in expect]==x and x
for k,n in [('entry',84),('procedure',72),('novel',224),('holdout',180),('fresh',63)]:
    x=get104('source-'+k)
    assert x==get104('distribution-'+k)and len(x)==n,k
    if k=='novel':
        assert all(r['paid']==r['expected']for r in x if r['arm']=='D'and r['expected'])
    if k=='holdout':assert all(r['expected']==r['sent']for r in x)
    if k=='procedure':assert x==records('distribution-'+k)
    if k=='entry':
        changed=Counter()
        for a,b in zip(x,records('distribution-entry')):
            if a==b:continue
            assert a['example']==b['example']and a['query']==b['query']and a['correct']=='1'and len(json.loads(a['model']))<len(json.loads(b['model']))
            changed[a['example'],b['correct']]+=1
        assert changed=={('missing_fact','0'):6,('change','0'):6}
t=get104('reserve')
assert len(t)==144 and sum(r['sent']!=str(bool(int(r['want'])))for r in t[:48])==27
assert all(r['sent']==str(bool(int(r['want'])))for r in t[48:])
assert [dict(r,arm='distribution')for r in t[48:96]]==t[96:]
for table in ('sites','symbols','scopes'):
    a=records('trial-'+table);b=get104('trial-'+table);mp=get104('direct-'+table)
    assert sorted(int(x['before'])for x in mp if x['before'])==list(range(1,len(a)+1))
    assert sorted(int(x['after'])for x in mp if x['after'])==list(range(1,len(b)+1))
assert len(get104('flow'))==1447 and len(get104('bindings'))==32580
assert json.loads((out/'mapping.json').read_bytes())[tag]['sha']==pin
assert len(get104('edits'))==6
assert all(x['passed']=='True'for x in get104('fresh'))and len(get104('fresh'))==63
assert len(get104('ledger'))==3512
assert all(r['before']==r['after']and r['path']==r['oldpath']and r['calls']==r['oldcalls']for r in get104('ledger'))
assert len(get104('checkout-history'))==36 and sum(r['sent'].count('place_order')>1 for r in get104('checkout-history'))==3
assert len(get104('wire-orders'))==176 and not any(x['retry']=='True'for x in get104('wire-orders'))
assert len(get104('ownership'))==707 and len(get104('access'))==7610
assert len(json.loads((out/'controls.json').read_bytes()))==3
reports=[json.loads((work/k/'out/build.json').read_bytes())for k in ('build','freeze')]
assert all(x['ok']and x['artifact_sha256']==pin and x['compared']>=549 for x in reports)
assert reports[0]==json.loads((out/'gate.json').read_bytes())
assert reports[1]['compared']>=reports[0]['compared']
files={str(p.relative_to(out)):digest(p.read_bytes())for p in sorted(out.rglob('*'))if p.is_file()and p!=out/'verified.json'}
assert len(files)>85
save(out/'verified.json',dict(identity=dict(sha256=pin,bytes=len(candidate)),source=source_rev,control_commit=evidence6['archive_commit'],control_sha=digest(control),decision=decision6,release='hold',recipe=digest((d/'replay.md').read_bytes()),builds=[r['compared']for r in reports],files=files))
print(pin,len(files),[r['compared']for r in reports])
```

### archive

```python
exec(build['archive'].replace("v105","v106").replace("version=105","version=106").replace("==105","==106").replace("Reconcile disputed cart updates and validate requested items before changes","Honor scoped buyer instructions and verify cart quotes and approvals"))
```

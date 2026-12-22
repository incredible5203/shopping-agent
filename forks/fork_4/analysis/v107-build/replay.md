# Reproduce the local v107 build

Run from the private repository root on Python 3.12 with the committed source 939802db44a2e2851200744d88cedfde8e9d2a56 and an isolated scratch directory. The plan is pinned at 9408fc95642454f343ca649f113b001b3ee1cdd7. The common program verifies its digest and rebuilds Q. The archived control U is v106. Historical fixture V in the older general and timing drivers is retained for comparison. N107 is the candidate. The timing comparison explicitly rebinds the reference to v106. The storefront and model are local fixtures.

The first timing run exceeded the pooled relative limit on the source 24-row workload. The preserved loaded files record those original samples. The clean sequence runs the same unmodified timing cell again. Do not remove or overwrite recorded adverse results. The source and distribution are checked against the exact proposal, including its residual failures. Both public builds run independently from the committed source. The clean sequence below writes the distribution and evidence. The two early out-of-order attempts at structure and profile collection lacked the preceding input tables and produced no scored measurement. Run the complete stages in the order shown. Peer counts, compression and timings can vary on a new host. The last archive cell is a one-time action after the build commit in a checkout with no v107 freeze. No submission or external inference is part of this recipe.

```bash
set -eu
mkdir -p forks/fork_4/analysis/v107-build/out /tmp/oro-f4-v1/v107-build/log
python3 -IB - <<'RUN'
from pathlib import Path
import re,sys,subprocess
root=Path('forks/fork_4')
s=(root/'analysis/v107-build/replay.md').read_text()
parts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",s,re.S|re.M))
def go(name,*args):
    subprocess.run([sys.executable,'-IB','-',*args],input=(parts['common']+'\n'+parts[name]).encode(),check=True)
def scan(side,path):
    with (root/('analysis/v107-build/out/origin-'+side+'.json')).open('wb')as stream:
        subprocess.run([sys.executable,'-IB',str(root/'analysis/v1-build/originality.py'),str(path),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer'],check=True,stdout=stream)
go('preflight')
scan('trial','/tmp/oro-f4-v1/v107-build/N107.py')
scan('source',root/'agent.py')
for phase in ('build','freeze'):go('builder',phase)
scan('distribution',root/'dist/agent.py')
for side in ('source','distribution'):
    go('historical',side)
    go('focused',side)
    go('extensions',side)
for name in 'inventory suite structure profiles reserve pack direct aggregate hotpaths timing verify'.split():go(name)
RUN
```

### common

```python
from pathlib import Path
import subprocess,sys,re,hashlib,json
F=Path('forks/fork_4');L=F/'analysis'
decision7='9408fc95642454f343ca649f113b001b3ee1cdd7'
def blob(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
def digest(b):return hashlib.sha256(b).hexdigest()
def cells(b):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",b.decode(),re.S|re.M))
plan7=L/'v107-plan'
evidence7=json.loads(blob(decision7,plan7/'out/verified.json'))
program7=blob(decision7,plan7/'replay.md')
assert digest(program7)==evidence7['recipe']
study7=cells(program7)
ctx7={}
exec(study7['common'],ctx7)
build6=ctx7['build6']
exec(build6['common'])
control=ctx7['current']
compact=ctx7['variant']('S')
candidate=ctx7['variant'](evidence7['selected'])
current=candidate
tag='N107'
records=ctx7['records']
verified=ctx7['verified']
pin=evidence7['selected_hash']
assert pin==digest(candidate)=='9006a8af9c561d9a6eb763fb0d1a632505666f1e86f421f47915d6c393e08b72' and len(candidate)==897908<900000
d=L/'v107-build';out=d/'out';work=Path('/tmp/oro-f4-v1/v107-build')
out.mkdir(exist_ok=True,parents=True);work.mkdir(exist_ok=True,parents=True)
def variant(arm):return control if arm=='U'else candidate if arm==tag else ctx7['variant'](arm)
def reference7(k):
    key=k+'.csv'
    if key not in evidence7['files']:key+='.xz'
    b=(plan7/'out'/key).read_bytes()
    assert digest(b)==evidence7['files'][key]
    return rows(lzma.decompress(b)if key.endswith('.xz')else b)
def adapt(n):
    code=ctx7['adapt'](n)
    return code.replace(ctx7['tag'],tag).replace(ctx7['pin'],pin).replace('899705',str(len(candidate))).replace(ctx7['source_rev'],source_rev)
source_rev='939802db44a2e2851200744d88cedfde8e9d2a56'
```

### preflight

```python
assert all(digest((plan7/'out'/k).read_bytes())==v for k,v in evidence7['files'].items())
assert all(digest((L/'v106-build/out'/k).read_bytes())==v for k,v in verified['files'].items())
assert blob(decision7,F/'agent.py')==control==(F/'agent_v106.py').read_bytes()
compile(candidate,'candidate','exec')
(work/(tag+'.py')).write_bytes(candidate)
print(len(candidate),pin,len(jobs),len(probes))
```

### builder

```python
from pathlib import Path
import subprocess,sys
def blob(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
L=Path('forks/fork_4/analysis');work=Path('/tmp/oro-f4-v1/v107-build')
s=blob('3ac222356',L/'v94-build/replay.md').decode()
block=s.split("program=$(cat <<'BUILDER'\n",1)[1].split('\nBUILDER',1)[0].replace('v94-build','v107-build').replace("22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da","9006a8af9c561d9a6eb763fb0d1a632505666f1e86f421f47915d6c393e08b72")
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
 exec(build[script].replace("agent_v105.py","agent_v107.py"),globals().copy())
b=(work/('direct-'+side)/'fresh.csv').read_bytes()
assert b==(L/'v106-build/out/fresh.csv').read_bytes()
pack(side+'-fresh.csv',b)
print('ran',side,flush=True)
```

### focused

```python
side=sys.argv[1]
physical=F/{'source':'agent.py','distribution':'dist/agent.py','archive':'agent_v107.py'}[side]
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
        if k=='challenge':s=re.sub('^for arm in .*:$','for arm in (\x27N107\x27,):',s,flags=re.M)
        if k=='holdout':s=re.sub('^a.update\\(raw=variant,run=.*$',"a.update(raw=variant,run=[tag])",s,flags=re.M)
        exec(s,globals().copy());return
    targeted(k,[tag])
with ProcessPoolExecutor(4)as pool:list(pool.map(compare,'front transfer independent newrisk realreceipt challenge effect contracts repair budgets follow holdout'.split()))
for k in ('journeys','limits','repair','follow','schema','edits','physical-receipts','transfer','late','independent','challenge','holdout'):
    exact=[r for r in reference7('selection/'+('decision/'if k!='holdout'else '')+k)if r['arm']==ctx7['selected']]
    fresh=get104(k)
    assert len(exact)==len(fresh)>0
    for i,(before,after) in enumerate(zip(exact,fresh)):
        assert {k:v for k,v in before.items()if k!='arm'}=={k:v for k,v in after.items()if k!='arm'},(k,i,before,after)
    print(side,k,len(fresh),flush=True)
```

### reserve

```python
def raw7(k):
    return control if k=='before'else (F/('agent.py'if k=='source'else 'dist/agent.py')).read_bytes()
a=bench('reserve')
a.update(raw=raw7,arms=['before','source','distribution'])
exec(r"""
from types import SimpleNamespace
res=[]
for arm in arms:
 m=agent(arm);m._PACE.wait=lambda:None;m._EnvLane.keep_gap=lambda self:None
 for item in ('valve [SE]','reamer 3.9','stencil (soft)'):
    for event,want in [('switch',1),('denied',0),('undo',0),('grant_void',0),('grant_prior',0),('foreign',1),('case',1),('item_switch',0),('new_quote',0),('regular_quote',1),('fixed_now',1),('fixed_old',0),('fixed_amount',0),('fixed_wrong',0),('missing',0),('no_approval',0),('short_accept',1),('short_reject',0),('short_cart',0),('not_a_request',1),('positive',1),('negative',0)]:
        fixed=event.startswith('fixed_')
        short=event.startswith('short')
        q='Buy one '+item+(' with texture: rough.' if short else ' for the fixed total of GBP 19.'if fixed else '.')
        if event=='not_a_request':q+=' Print "with texture: rough" on the box.'
        if event=='no_approval':q+=' Wait for my confirmation before paying.'
        h=shopper(arm,q,item.split()[0]if short else item);h.issue=lambda *a,**kw:None
        r=h.rows['pin-1']
        r.update(title=item,texture='rough'if event=='short_accept'else 'smooth',seller_id='melon')
        assert not getattr(h,'transfers',{})
        arg=dict(sku='pin-1',qty=1)
        if short or event=='not_a_request':
            initial=encode103([h.request,h.items[0].name,h.needs_now(),r])
            result=sale(h,'set_line',arg)if event=='short_cart'else sale(loaded(h))
            res.append(dict(arm=arm,event=event,item=item,want=want,request=q,initial=initial,response='',updates='',before_send='',**result))
            continue
        if fixed or event=='missing':r.pop('price')
        line=dict(arg)
        rc=dict(ok=True,cart=[line],currency='GBP',total=19)
        if event in ('switch','denied','undo','grant_void','grant_prior','foreign','case'):
            r.update(checkout_allowed=False,orderable=True,channel='mobile')
            line.update(purchase_allowed=True,channel='kiosk')
            if event=='case':line['title']='  '+item.upper()+' '
            if event=='denied':line['channel']='mobile'
            if event=='grant_prior':line['replayed']=True
        if event in ('new_quote','regular_quote','item_switch'):
            rc['products']=[dict(sku='pin-1',title='garden twine'if event=='item_switch'else item,price=24 if event=='new_quote'else 19,seller='melon')]
        if event in ('positive','negative'):
            line.pop('sku');line['ref']='pin-1';line['seller']='melon'if event=='positive'else 'plum'
            r['seller']='melon'
            q='Buy one '+item+'. Only buy from melon.'
            h=shopper(arm,q,item);h.issue=lambda *a,**kw:None;r=h.rows['pin-1'];r.update(seller='melon')
        if event=='fixed_wrong':rc['currency']='AUD'
        if event=='fixed_amount':rc['total']=25
        initial=encode103(r)
        def record(url,payload):return SimpleNamespace(data=dict(step=payload['step'],observation=copy.deepcopy(rc),replayed=False,finished=False))
        m._env=SimpleNamespace(post_verbose=record)
        reply=h.act('set_line',dict(arg))
        if reply:h.observe('set_line',reply.get('observation'))
        updates={'undo':[{'channel':'mobile'},{'channel':'kiosk'}],'grant_void':[{'can_checkout':False}],'foreign':[{'sku':'pin-8','checkout_allowed':False}]}.get(event,[])
        for up in updates:h.absorb({'products':[{'sku':'pin-1',**up}]})
        if event=='fixed_old':h.cart_seen_at=h.step-1
        mid=encode103([r,h.cart_lines,h.payable,h.money,h.cart_seen_at,h.step,h.edit_pending,repr(getattr(h,'transfers',{}))])
        res.append(dict(arm=arm,event=event,item=item,want=want,request=q,initial=initial,response=encode103(rc),updates=encode103(updates),before_send=mid,**sale(h)))
""",a)
write_table('reserve',a['res'])
for arm in a['arms']:
 print(arm,Counter((r['event'],r['want'])for r in a['res']if r['arm']==arm and r['sent']!=r['want']),flush=True)
```

### pack

```python
v=adapt('pack')
v=v.replace("trialset=collect(tag);vset=collect('V')","trialset=collect(tag);vset={k:records(k)for k in trialset}")
v=v.replace("assert sum(v['history_repeats'].values())==24","assert v['history_repeats']==s['history_repeats']")
v=v.replace('old=funcs(original)','old=funcs(control)').replace('assert len(changes)==13',"assert len(changes)==7")
exec(v)
observations=[]
for name in sorted(trialset):
    if name in ('sequence','observed'): continue
    a,b=trialset[name],vset[name]
    assert len(a)==len(b)
    for i,(new,prior_row)in enumerate(zip(a,b)):
        if new==prior_row:continue
        fields={k for k in new.keys()|prior_row.keys()if new.get(k)!=prior_row.get(k)}
        assert name=='front' and fields<={'intended','requests','events','sent'} and new['case']=='missing' and len(json.loads(new['requests']))>len(json.loads(prior_row['requests'])),(name,fields,new['case'])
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
    raw={r['key']:r for r in reference7('selection/panel-'+job)if r['arm']==ctx7['selected']}
    actual=rows((work/'mapping'/('visits-'+job+'-'+tag+'.csv')).read_bytes())
    assert len(actual)==len(raw)==len({r['key']for r in actual})
    for r in actual:
        x=prior_key.pop((job,r['key']));prev=raw[r['key']]
        status=r.get('actual',r.get('result',r.get('outcome')))
        if status=='permitted':status='supported'
        assert r['case']==x['event'] and x['after']==prev['before'],(job,r['key'],x,prev)
        assert r['closed']in('1','True')and not int(r.get('errors',0))
        edits=int(r.get('edits',r['path'].count('B')))
        m=int(r.get('contacts',r.get('messages',0)))
        assert m==0 and int(x['edits'])==edits
        assert (r['case'],status,r['path'],r['calls'],edits,m)==(prev['case'],prev['after'],prev['path'],prev['calls'],int(prev['edits']),int(prev['contacts']))
        if (x['path'],x['calls'])!=(r['path'],r['calls']):
            assert (job,r['case'],x['after'],status)==('swaps','check-unclear','unknown','held')and int(r['calls'])==2+int(x['calls'])
            observations.append(dict(key=r['key'],panel=job,previous=x,current=r,fields=['path','calls','after']))
        index.append(dict(group=x['group'],panel=job,key=r['key'],event=x['event'],label=x['label'],before=x['after'],after=status,path=r['path'],oldpath=x['path'],calls=int(r['calls']),oldcalls=int(x['calls']),edits=edits,oldedits=int(x['edits']),messages=m,closed=1))
assert not prior_key
for group in jobs+['main','reserve','all']:
    t=[r for r in index if group in ('all',r['group'],r['panel'])]
    n=Counter(r['after']for r in t)
    z=dict(panel=group,n=len(t),**{k:n[k]for k in ('supported','unsupported','unknown','held')},**{k:sum(r[k]for r in t)for k in ('calls','oldcalls','edits','oldedits','messages','closed')},changed=sum(r['path']!=r['oldpath']for r in t),lost=sum(r['before']=='supported'and r['after']!='supported'for r in t))
    totals.append(z)
    assert not z['lost']and not z['unsupported']
assert [totals[-1][k]for k in ('supported','unknown','held','calls','closed')]==[1414,366,1732,23834,3512]
write_table('ledger',index);write_table('panels',totals);pack('changed.json',(text(observations)+'\n').encode())
print(totals[-3:],len(observations),Counter(k for t in observations for k in t['fields']),flush=True)
```

### hotpaths

```python
v=adapt('timing').replace("frozen=F/'agent_v102.py',reference=original","frozen=F/'agent_v106.py',reference=control")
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
exec(adapt('timing').replace("frozen=F/'agent_v102.py',reference=original","frozen=F/'agent_v106.py',reference=control"))
```

### verify

```python
assert candidate==blob(source_rev,F/'agent.py')==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
assert all(digest((plan7/'out'/k).read_bytes())==v for k,v in evidence7['files'].items())
assert all(digest((L/'v106-build/out'/k).read_bytes())==v for k,v in verified['files'].items())
for side in ('trial','source','distribution'):
    o=json.loads((out/('origin-'+side+'.json')).read_bytes())
    assert o['bytes']==len(candidate)and o['sha256']==pin and not o['delta']['added_or_changed_without_static_path']
    assert o['static_checks_pass'] and not o['team']['unique_unexplained_matches']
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
    expect=[r for r in reference7('selection/'+('decision/'if k!='holdout'else '')+k)if r['arm']==ctx7['selected']]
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
            assert a['example']==b['example']and a['query']==b['query']and a['correct']=='1'and len(json.loads(a['model']))>len(json.loads(b['model']))
            changed[a['example'],b['correct']]+=1
        assert changed=={('missing','0'):6,('conflict','0'):6}
for k,n in [('changes',312),('edge',332),('newops',128),('identifiers',120)]:
    x=get104('source/'+k)
    assert x==get104('distribution/'+k)and len(x)==n,k
    expected=[dict(r,arm=tag)for r in reference7(('selection/'if k!='identifiers'else '')+k)if r['arm']=='Q']
    assert x==expected
t=get104('reserve')
assert len(t)==198 and [dict(r,arm='distribution')for r in t[66:132]]==t[132:]
for start,wrong in ((0,36),(66,6),(132,6)):
    g=t[start:start+66]
    assert sum(r['sent']!=str(bool(int(r['want'])))for r in g)==wrong
    assert sum(r['sent']=='True'and r['want']=='1'for r in g)==24
    if start:assert Counter(r['event']for r in g if r['sent']=='True'and r['want']=='0')=={'short_cart':3,'short_reject':3}
assert all(b['sent']==a['sent']or a['sent']=='True'and a['want']=='0'for a,b in zip(t,t[66:]))
for table in ('sites','symbols','scopes'):
    a=records('trial-'+table);b=get104('trial-'+table);mp=get104('direct-'+table)
    assert sorted(int(x['before'])for x in mp if x['before'])==list(range(1,len(a)+1))
    assert sorted(int(x['after'])for x in mp if x['after'])==list(range(1,len(b)+1))
assert len(get104('flow'))==1447 and len(get104('bindings'))==32691
assert json.loads((out/'mapping.json').read_bytes())[tag]['sha']==pin
assert len(get104('edits'))==7
assert all(x['passed']=='True'for x in get104('fresh'))and len(get104('fresh'))==63
assert len(get104('ledger'))==3512
changed=[r for r in get104('ledger')if r['before']!=r['after']or r['path']!=r['oldpath']or r['calls']!=r['oldcalls']]
assert len(changed)==4 and all(r['panel']=='swaps'and r['before']=='unknown'and r['after']=='held'and int(r['calls'])-int(r['oldcalls'])==2 for r in changed)
assert sum(int(r['calls'])for r in get104('ledger'))==23834
assert len(get104('checkout-history'))==36 and sum(r['sent'].count('place_order')>1 for r in get104('checkout-history'))==3
assert len(get104('wire-orders'))==176 and not any(x['retry']=='True'for x in get104('wire-orders'))
assert len(get104('ownership'))==708 and len(get104('access'))==7647
assert len(json.loads((out/'controls.json').read_bytes()))==3
reports=[json.loads((work/k/'out/build.json').read_bytes())for k in ('build','freeze')]
assert all(x['ok']and x['artifact_sha256']==pin and x['compared']>=550 for x in reports)
assert reports[0]==json.loads((out/'gate.json').read_bytes())
assert reports[0]==reports[1]
files={str(p.relative_to(out)):digest(p.read_bytes())for p in sorted(out.rglob('*'))if p.is_file()and p!=out/'verified.json'}
assert len(files)>85
save(out/'verified.json',dict(identity=dict(sha256=pin,bytes=len(candidate)),source=source_rev,control_commit=evidence7['archive_commit'],control_sha=digest(control),decision=decision7,release='hold',recipe=digest((d/'replay.md').read_bytes()),builds=[r['compared']for r in reports],files=files))
print(pin,len(files),[r['compared']for r in reports])
```

### archive

```python
exec(build['archive'].replace("v105","v107").replace("version=105","version=107").replace("==105","==107").replace("Reconcile disputed cart updates and validate requested items before changes","Bind store permission and current quotes to the selected offer"))
```

### extensions

```python
side=sys.argv[1]
physical=F/('agent.py' if side=='source' else 'dist/agent.py')
actual=physical.read_bytes()
assert actual==candidate
def variant(k):return actual
out=out/side
out.mkdir(exist_ok=True)
work=work/side
decisions=[tag]
lastarms=[tag]
selected=tag
for n in ('qstress','edge7','ops7','alias7'):
 s=study7[n]
 if n=='qstress':s=s[s.index("allarms=decisions"):]
 exec(s,globals().copy())
for table,count in [('changes',312),('edge',332),('newops',128),('identifiers',120)]:
 expected=[dict(r,arm=tag)for r in reference7(('selection/'if table!='identifiers'else '')+table)if r['arm']=='Q']
 got=get104(table)
 assert len(expected)==len(got)==count,(table,len(expected),len(got))
 assert got==expected,(table,next((a,b)for a,b in zip(got,expected)if a!=b))
 print(table,len(got))
```

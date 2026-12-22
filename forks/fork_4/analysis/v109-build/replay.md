# Reproduce the local v109 build

Use the private repository root with Python 3.12 and the source commit b882586260b988a04b6cc9c9be0ccf9ee41662c9. The common cell verifies the decision at 2700cb1c773d63c03817824773d634fc3e54a134 and reconstructs SAFMGPZ. U is the frozen v108 control, N109 the selected bytes. Older profile fixtures use V as a historical comparator. The physical ledger and timings use v108. External model and storefront calls are simulated.

Use empty scratch and output directories in an isolated checkout. The two independent builder passes read the committed source and compute peer comparisons independently. The final archive cell is a one-time action after the build commit in a checkout with no v109 archive. The executable sequence here uses standalone interpreters. The mapping must exist before starting the profiles. The first mapping failed an obsolete four-method assertion. The scope test now requires all five additions relative to the old v103 reference, including the nested predicate. Earlier runs that started without the mapping, packed before audit completion, or compared the compact control with the functional build were replaced by ordered reruns. Preserve all failed timing samples. Peer counts and wall-clock measurements may vary.

```bash
set -eu
mkdir -p forks/fork_4/analysis/v109-build/out /tmp/oro-f4-v1/v109-build/log
python3 -IB - <<'RUN'
from pathlib import Path
import re,sys,subprocess
root=Path('forks/fork_4')
s=(root/'analysis/v109-build/replay.md').read_text()
parts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",s,re.S|re.M))
def go(name,*args):
    subprocess.run([sys.executable,'-IB','-',*args],input=(parts['common']+'\n'+parts[name]).encode(),check=True)
def scan(side,path):
    with (root/('analysis/v109-build/out/origin-'+side+'.json')).open('wb')as stream:
        subprocess.run([sys.executable,'-IB',str(root/'analysis/v1-build/originality.py'),str(path),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer'],check=True,stdout=stream)
go('preflight')
scan('trial','/tmp/oro-f4-v1/v109-build/N109.py')
scan('source',root/'agent.py')
for phase in ('build','freeze'):go('builder',phase)
scan('distribution',root/'dist/agent.py')
for side in ('source','distribution'):
    go('historical',side)
    go('focused',side)
go('extensions')
go('selected')
go('physical')
go('fresh109')
go('witness')
for name in 'inventory suite structure profiles reserve pack direct aggregate hotpaths timing local verify'.split():go(name)
RUN
```

### common

```python
from pathlib import Path
import subprocess,sys,re,hashlib,json
F=Path('forks/fork_4');L=F/'analysis'
decision9='2700cb1c773d63c03817824773d634fc3e54a134'
def blob(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
def digest(b):return hashlib.sha256(b).hexdigest()
def cells(b):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",b.decode(),re.S|re.M))
plan9=L/'v109-plan'
evidence9=json.loads(blob(decision9,plan9/'out/verified.json'))
program9=blob(decision9,plan9/'replay.md')
assert digest(program9)==evidence9['recipe']
study9=cells(program9)
ctx9={}
exec(study9['common'],ctx9)
build8=ctx9['build8']
exec(build8['common'])
control=ctx9['current']
candidate=ctx9['variant'](evidence9['selected'])
current=candidate
tag='N109'
records=ctx9['records']
verified=ctx9['verified']
pin=evidence9['selected_hash']
assert pin==digest(candidate)=='bbb8f7e02119815527ae42d9dd67b5cb6de0fb73f15249f8c632a045c9643437' and len(candidate)==894862<900000
d=L/'v109-build';out=d/'out';work=Path('/tmp/oro-f4-v1/v109-build')
out.mkdir(exist_ok=True,parents=True);work.mkdir(exist_ok=True,parents=True)
def variant(arm):return control if arm=='U'else candidate if arm==tag else ctx9['variant'](arm)
def reference9(k):
    key=k+'.csv'
    if key not in evidence9['files']:key+='.xz'
    b=(plan9/'out'/key).read_bytes()
    assert digest(b)==evidence9['files'][key]
    return rows(lzma.decompress(b)if key.endswith('.xz')else b)
def adapt(n):
    code=ctx9['adapt'](n)
    if n=='structure':code=code.replace("'CartLines.confirmed_view'}","'CartLines.confirmed_view','CartLines.invalid_line.<locals>.anchored'}")
    return code.replace(ctx9['tag'],tag).replace(ctx9['pin'],pin).replace('899893',str(len(candidate))).replace(ctx9['source_rev'],source_rev)
source_rev='b882586260b988a04b6cc9c9be0ccf9ee41662c9'
```

### preflight

```python
assert all(digest((plan9/'out'/k).read_bytes())==v for k,v in evidence9['files'].items())
assert all(digest((L/'v108-build/out'/k).read_bytes())==v for k,v in verified['files'].items())
assert blob(decision9,F/'agent.py')==control==(F/'agent_v108.py').read_bytes()
compile(candidate,'candidate','exec')
(work/(tag+'.py')).write_bytes(candidate)
print(len(candidate),pin,len(jobs),len(probes))
assert (F/'agent.py').read_bytes()==candidate==blob(source_rev,F/'agent.py')
exec(study9['size9'],dict(globals(),current=control))
for k in ('forward','all-bindings','fields','dependents','keys','refinement-definitions','refinement-changed-bindings','refinement-changed-sites'):
    print(k,len(reference9(k)))
assert all(digest((plan9/'out'/k).read_bytes())==v for k,v in evidence9['files'].items())
```

### builder

```python
from pathlib import Path
import subprocess,sys
def blob(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
L=Path('forks/fork_4/analysis');work=Path('/tmp/oro-f4-v1/v109-build')
s=blob('3ac222356',L/'v94-build/replay.md').decode()
block=s.split("program=$(cat <<'BUILDER'\n",1)[1].split('\nBUILDER',1)[0].replace('v94-build','v109-build').replace("22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da","bbb8f7e02119815527ae42d9dd67b5cb6de0fb73f15249f8c632a045c9643437")
start=block.index("    with tempfile.NamedTemporaryFile")
end=block.index('class Stored:',start)
block=block[:start]+"""    return before,buf,hashlib.sha256(buf).digest()
"""+block[end:]
block=block.replace('buf=path.read_bytes()','buf=path')
block=block.replace('super().__init__(max_workers=10)','super().__init__(max_workers=10)')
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
 exec(build[script].replace("agent_v105.py","agent_v109.py"),globals().copy())
b=(work/('direct-'+side)/'fresh.csv').read_bytes()
assert b==(L/'v108-build/out/fresh.csv').read_bytes()
pack(side+'-fresh.csv',b)
print('ran',side,flush=True)
```

### focused

```python
side=sys.argv[1]
physical=F/{'source':'agent.py','distribution':'dist/agent.py','archive':'agent_v109.py'}[side]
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
        if k=='challenge':s=re.sub('^for arm in .*:$','for arm in (\x27N109\x27,):',s,flags=re.M)
        if k=='holdout':s=re.sub('^a.update\\(raw=variant,run=.*$',"a.update(raw=variant,run=[tag])",s,flags=re.M)
        exec(s,globals().copy());return
    targeted(k,[tag])
with ProcessPoolExecutor(4)as pool:list(pool.map(compare,'front transfer independent newrisk realreceipt challenge effect contracts repair budgets follow holdout'.split()))
for k in ('journeys','limits','repair','follow','schema','edits','physical-receipts','transfer','late','independent','challenge','holdout'):
    exact=[r for r in reference9(('final/decision/'if k!='holdout'else '')+k)if r['arm']==ctx9['selected']]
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
v=v.replace('old=funcs(original)','old=funcs(control)').replace('assert len(changes)==13',"assert len(changes)==4")
exec(v)
observations=[]
for name in sorted(trialset):
    if name in ('sequence','observed'): continue
    a,b=trialset[name],vset[name]
    assert len(a)==len(b)
    for i,(new,prior_row)in enumerate(zip(a,b)):
        if new==prior_row:continue
        fields={k for k in new.keys()|prior_row.keys()if new.get(k)!=prior_row.get(k)}
        raise AssertionError((name,i,fields))
assert not observations
pack('controls.json',(text(observations)+'\n').encode())
mm=json.loads((work/'mapping/mapping.json').read_bytes())
for m in mm.values():m.pop('diff')
save(out/'mapping.json',mm)
```

### direct

```python
compact=ctx9['variant']('S')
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
    raw={r['key']:r for r in reference9('final/panel-'+job)if r['arm']==ctx9['selected']}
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
        assert (x['path'],x['calls'],x['after'])==(r['path'],r['calls'],status)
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
v=adapt('timing').replace("frozen=F/'agent_v102.py',reference=original","frozen=F/'agent_v108.py',reference=control")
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
exec(adapt('timing').replace("frozen=F/'agent_v102.py',reference=original","frozen=F/'agent_v108.py',reference=control"))
```

### verify

```python
assert candidate==blob(source_rev,F/'agent.py')==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
assert all(digest((plan9/'out'/k).read_bytes())==v for k,v in evidence9['files'].items())
assert all(digest((L/'v108-build/out'/k).read_bytes())==v for k,v in verified['files'].items())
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
for table in ('witness-results','witness-events'):
    x=get104(table)
    assert [dict(r,arm='distribution')for r in x if r['arm']=='source']==[r for r in x if r['arm']=='distribution']
for arm in ('baseline','source','distribution'):
    g=[x for x in get104('witness-results')if x['arm']==arm]
    assert len(g)==60 and sum(r['want']==r['sent']=='True'for r in g)==24
    assert sum(r['want']=='False'and r['sent']=='True'for r in g)==(24 if arm=='baseline'else 0)
    assert sum(int(x['checks'])for x in g)==(0 if arm=='baseline'else 48)
assert len(get104('timed-functions'))==246
assert len(get104('local-methods'))==10 and len(get104('local-samples'))==220
for k in ('operators','adjacent','contrast','separate','integrated'):
    rows8=get104('source/'+k)
    assert rows8==get104('distribution/'+k)==[dict(r,arm=tag)for r in reference9(k)if r['arm']==evidence9['selected']]
for k,n in [('owner',216),('owner-scope',240),('conditional-offers',153),('closed-cart',150),('external-ids',384),('independent-108',224),('neutral',162),('interleaved',48),('multi-visit',96),('multi-events',9944)]:
    x=get104('source/'+k)
    assert len(x)==n and x==get104('distribution/'+k)
    expected=[dict(r,**{('trial_arm'if k=='multi-events'else'arm'):tag})for r in reference9((''if k in ('neutral','interleaved')else 'final/')+k)if r.get('arm',r.get('trial_arm'))==evidence9['selected']]
    assert x==expected,k
x=get104('independent-109')
assert len(x)==288
for arm in ('baseline','source','distribution'):
    g=[r for r in x if r['arm']==arm]
    assert len(g)==96 and sum(r['sent']=='True'and r['want']=='True'for r in g)==(18 if arm=='baseline'else 24)
    assert sum(r['want']=='False'and r['sent']=='True'for r in g)==(37 if arm=='baseline'else 0)
    if arm!='baseline':assert [r['case']for r in g if r['want']!=r['sent']]==['padded']*3
assert [dict(r,arm='distribution')for r in x if r['arm']=='source']==[r for r in x if r['arm']=='distribution']
for k in ('journeys','limits','repair','follow','schema','edits','physical-receipts','transfer','late','independent','challenge','holdout'):
    x=get104('source/'+k)
    assert x==get104('distribution/'+k)
    expect=[r for r in reference9(('final/decision/'if k!='holdout'else '')+k)if r['arm']==ctx9['selected']]
    assert [dict(r,arm=tag)for r in expect]==x and x
for k,n in [('entry',84),('procedure',72),('novel',224),('holdout',180),('fresh',63)]:
    x=get104('source-'+k)
    assert x==get104('distribution-'+k)and len(x)==n,k
    if k=='novel':
        assert all(r['paid']==r['expected']for r in x if r['arm']=='D'and r['expected'])
    if k=='holdout':assert all(r['expected']==r['sent']for r in x)
    if k=='procedure':assert x==records('distribution-'+k)
    if k=='entry':
        assert x==records('distribution-entry')
for k,n in [('changes',312),('edge',332),('newops',128),('identifiers',120)]:
    x=get104('source/'+k)
    assert x==get104('distribution/'+k)and len(x)==n,k
    expected=[dict(r,arm=tag)for r in reference9(k)if r['arm']==ctx9['selected']]
    assert x==expected
t=get104('reserve')
assert len(t)==198 and [dict(r,arm='distribution')for r in t[66:132]]==t[132:]
for start,wrong in ((0,0),(66,0),(132,0)):
    g=t[start:start+66]
    assert sum(r['sent']!=str(bool(int(r['want'])))for r in g)==wrong
    assert sum(r['sent']=='True'and r['want']=='1'for r in g)==24
assert all(b['sent']==a['sent']or a['sent']=='True'and a['want']=='0'for a,b in zip(t,t[66:]))
for table in ('sites','symbols','scopes'):
    a=records('trial-'+table);b=get104('trial-'+table);mp=get104('direct-'+table)
    assert sorted(int(x['before'])for x in mp if x['before'])==list(range(1,len(a)+1))
    assert sorted(int(x['after'])for x in mp if x['after'])==list(range(1,len(b)+1))
assert len(get104('flow'))==1448 and len(get104('bindings'))==32800
assert json.loads((out/'mapping.json').read_bytes())[tag]['sha']==pin
assert len(get104('edits'))==4
assert all(x['passed']=='True'for x in get104('fresh'))and len(get104('fresh'))==63
assert len(get104('ledger'))==3512
changed=[r for r in get104('ledger')if r['before']!=r['after']or r['path']!=r['oldpath']or r['calls']!=r['oldcalls']]
assert not changed
assert sum(int(r['calls'])for r in get104('ledger'))==23834
assert len(get104('checkout-history'))==36 and sum(r['sent'].count('place_order')>1 for r in get104('checkout-history'))==3
assert len(get104('wire-orders'))==176 and not any(x['retry']=='True'for x in get104('wire-orders'))
assert len(get104('ownership'))==708 and len(get104('access'))==7707
assert len(json.loads((out/'controls.json').read_bytes()))==0
reports=[json.loads((work/k/'out/build.json').read_bytes())for k in ('build','freeze')]
assert all(x['ok']and x['artifact_sha256']==pin and x['compared']>=550 for x in reports)
assert reports[0]==json.loads((out/'gate.json').read_bytes())
assert reports[0]['compared']<=reports[1]['compared']
assert dict(reports[0],compared=reports[1]['compared'])==reports[1]
assert reports[0]==reports[1]
save(out/'independent-gate.json',reports[1])
files={str(p.relative_to(out)):digest(p.read_bytes())for p in sorted(out.rglob('*'))if p.is_file()and p!=out/'verified.json'}
assert len(files)>85
save(out/'verified.json',dict(identity=dict(sha256=pin,bytes=len(candidate)),source=source_rev,control_commit=evidence9['archive_commit'],control_sha=digest(control),decision=decision9,release='hold',recipe=digest((d/'replay.md').read_bytes()),builds=[r['compared']for r in reports],files=files))
print(pin,len(files),[r['compared']for r in reports])
```

### archive

```python
exec(build['archive'].replace("v105","v109").replace("version=105","version=109").replace("==105","==109").replace("Reconcile disputed cart updates and validate requested items before changes","Bind scoped offers and recover confirmed two-item purchases"))
```

### extensions

```python
base9=out;wk8=work
for side in ('source','distribution'):
    out=base9;work=wk8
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
     expected=[dict(r,arm=tag)for r in reference9(table)if r['arm']==ctx9['selected']]
     got=get104(table)
     assert len(expected)==len(got)==count,(table,len(expected),len(got))
     assert got==expected,(table,next((a,b)for a,b in zip(got,expected)if a!=b))
     print(table,len(got))
```

### selected

```python
base_path=out;wk=work
for side in ('source','distribution'):
    physical=F/('agent.py' if side=='source'else'dist/agent.py')
    buf=physical.read_bytes()
    assert buf==candidate
    out=base_path/side;work=wk/side
    def variant(k):return buf
    for cell in ('var8','extra8','discipline8','t8group','flow8'):
        src=study8[cell].replace("arms=['U','N','TNP','TNPSH',pick]","arms=arms8")
        env=globals().copy()
        env.update(arms8=[tag],flow_arms=[tag],pick=tag)
        exec(src,env)
    for k,n in [('operators',930),('adjacent',276),('contrast',120),('separate',80),('integrated',160)]:
        got=get104(k)
        ref=[dict(r,arm=tag)for r in reference9(k)if r['arm']==evidence9['selected']]
        assert len(ref)==len(got)==n,(k,len(ref),len(got))
        assert got==ref,(k,next((a,b)for a,b in zip(got,ref)if a!=b))
        print(side,k,n,flush=True)
```

### local

```python
a=bench('method-timings')
def read(t):
    return control if t=='baseline'else(F/('agent.py'if t=='source'else'dist/agent.py')).read_bytes()
a.update(raw=read)
exec(r"""
from time import perf_counter_ns
from statistics import median
import gc
results=[]
samples=[]
def call(t,kind):
    name='filter [C]'
    q='Get one '+name+' with sheen: satin.'
    h=shopper(t,q,name)
    r=h.rows['pin-1']
    r.update(merchant_id='K',specs=dict(sheen='satin',merchant_id='K'))
    if kind=='parse':
        f=lambda:shopper(t,'Get one filter [C]. The sheen must be satin.',name).needs_now()
    elif kind=='pair':
        h=shopper(t,'Buy one washer with coating: bronze. Get one separate handle with coating: zinc.','washer',extra=dict(items=[dict(name=x,quantity=1,musts=[])for x in ('washer','handle')]))
        h.rows['pin-1']['coating']='bronze'
        h.rows['pin-2']=dict(title='handle',sku='pin-2',currency='GBP',stock=1,price=12,coating='zinc')
        h.cart_lines={'pin-1':1,'pin-2':1};h.unclear=False;h.payable=31;h.cart_seen_at=h.env.step=3
        h.cart_view=dict(total=31,currency='GBP',ok=True,cart=[dict(sku=i,qty=1)for i in h.cart_lines])
        f=lambda:h.basket_ok()
    else:
        if kind=='dense':r['specs'].update({'data_'+str(i):i for i in range(48)})
        if kind=='foreign':r['specs']['merchant_id']='L'
        f=lambda:h.invalid_line('pin-1',1,kind=='dense')
    return f
for side in ('source','distribution'):
 for k in ('match','parse','foreign','dense','pair'):
    fs=[call(t,k)for t in ('baseline',side)]
    shape=[str(f()) for f in fs]
    count=30 if k=='parse'else 80
    for i in range(10):
        for f in fs:f()
    v=[[],[]]
    for i in range(11):
        for j in (0,1)if i%2==0 else (1,0):
            f=fs[j]
            gc.collect(0)
            a=perf_counter_ns()
            for u in range(count):last=f()
            elapsed=(perf_counter_ns()-a)/count
            assert str(last)==shape[j]
            v[j].append(elapsed/1000)
            samples.append(dict(side=side,stage=k,sample=i,index=j,n=count,us=elapsed/1000,result=shape[j]))
    left,right=map(median,v)
    results.append(dict(side=side,stage=k,before_us=left,after_us=right,delta_us=right-left,prior=shape[0],current=shape[1]))
    print(side,k,round(left,3),round(right,3),shape,flush=True)
""",a)
write_table('local-methods',a['results'])
write_table('local-samples',a['samples'])
```

### physical

```python
base_out=out;base_work=work
for side in ('source','distribution'):
    buf=(F/('agent.py'if side=='source'else'dist/agent.py')).read_bytes()
    assert buf==candidate
    def variant(t):return buf
    arms9=[tag];recheck=pick=tag
    out=base_out/side;work=base_work/side
    for dest in (out,work):dest.mkdir(exist_ok=True,parents=True)
    for k in ('fresh9','guard9','pair9','bound9','identity9','neutral9','interleave9','journey9'):
        s=study9[k]
        s=re.sub(r'^a.update\(raw=variant,arms=\[.+$',"a.update(raw=variant,arms=arms9)",s,flags=re.M)
        s=re.sub(r'^visit_arms=.*$',"visit_arms=arms9",s,flags=re.M)
        exec(s,globals().copy())
    for key,n in [('owner',216),('owner-scope',240),('conditional-offers',153),('closed-cart',150),('external-ids',384),('independent-108',224),('neutral',162),('interleaved',48),('multi-visit',96),('multi-events',9944)]:
        before=[dict(r,**{('trial_arm'if key=='multi-events'else'arm'):tag})for r in reference9((''if key in ('neutral','interleaved')else 'final/')+key)if r.get('arm',r.get('trial_arm'))==evidence9['selected']]
        after=get104(key)
        assert len(before)==len(after)==n,(key,len(before),len(after))
        assert before==after,(key,next([(k,u[k][:80],v[k][:80])for k in u if u[k]!=v[k]]for u,v in zip(before,after)if u!=v))
        print(side,key,n,flush=True)
```

### fresh109

```python
a=bench('new-shops-109')
def physical(t):
    if t=='baseline':return control
    v=(F/('agent.py'if t=='source'else'dist/agent.py')).read_bytes()
    assert v==candidate
    return v
a.update(raw=physical)
exec(r"""
tests=[]
for arm in ('baseline','source','distribution'):
 m=agent(arm);m._PACE.wait=lambda:None;m._EnvLane.keep_gap=lambda self:None
 for item,field,need,other in [('end cap (F)','sheen','satin','flat'),('cork mat 2.7','surface','bumpy','smooth'),('pocket clip [EZ]','coating','silver','gold')]:
    for case in 'current foreign dual empty stale disabled wrong_value wrong_currency negative_user unrelated'.split():
     for op in ('set_line','place_order'):
        h=shopper(arm,'Get one '+item+' with '+field+': '+need+'.',item)
        x=h.rows['pin-1']
        x.update(merchant_id='shop A',variant_id=38)
        d=x['specs']={field:need,'merchantId':'shop A','variantID':38}
        if case=='foreign':d['merchantId']='shop B'
        if case=='dual':d['merchant_id']='shop B'
        if case=='empty':d['merchantId']=x['merchant_id']=' '
        if case=='stale':d['archived']=True
        if case=='disabled':d['archived']=False
        if case=='wrong_value':d[field]=other
        if case=='wrong_currency':d['currency']='AUD'
        if case=='negative_user':h.cancelled=True
        if case=='unrelated':d['display_unit']='case'
        if op=='place_order':loaded(h)
        else:h.unclear=False
        want=case in ('current','disabled','unrelated')
        before=encode103([h.request,h.needs_now(),x,h.cart_lines,h.cancelled])
        result=sale(h,op,{}if op=='place_order'else dict(sku='pin-1',qty=1))
        tests.append(dict(arm=arm,item=item,shape='single',op=op,case=case,want=want,before=before,**result))
    addon='spacer ring [2]'
    for case in 'current reversed stale doubles changed rejected mixed another_owner padded total missing pending'.split():
        q='Buy one '+item+' with '+field+': '+need+'. Buy one separate '+addon+' with '+field+': '+other+'.'
        h=shopper(arm,q,item,extra=dict(items=[dict(name=z,quantity=1,musts=[])for z in (item,addon)]))
        x=h.rows['pin-1'];x[field]=need
        y=h.rows['bottom']=dict(title=addon,sku='bottom',price=3.12,stock=4,currency='GBP')
        y[field]=other;h.seen_order.append('bottom')
        h.cart_lines={'bottom':1,'pin-1':1};h.unclear=False;h.payable=22.12;h.env.step=h.cart_seen_at=5
        r=h.cart_view=dict(total=22.12,ok=True,currency='GBP',cart=[dict(sku=i,qty=1)for i in h.cart_lines])
        if case=='reversed':r['cart'].reverse()
        if case=='stale':h.env.step+=1
        if case=='doubles':r['cart'][1]['sku']='bottom'
        if case=='changed':h.revised_fields[1,field]=other
        if case=='rejected':h.cancelled=True
        if case=='mixed':x['currency']='USD'
        if case=='another_owner':x[field],y[field]=other,need
        if case=='padded':y['title']=' '+addon+' '
        if case=='total':r['total']=h.payable=22.14
        if case=='missing':x.pop('stock')
        if case=='pending':h.edit_pending=True
        before=encode103([h.request,h.needs_now(),h.rows,h.cart_lines,h.cancelled,h.cart_view,h.cart_seen_at,h.step])
        tests.append(dict(arm=arm,item=item,shape='pair',op='place_order',case=case,want=case in ('current','reversed','padded'),before=before,**sale(h)))
""",a)
write_table('independent-109',a['tests'])
for arm in ('baseline','source','distribution'):
    g=[x for x in a['tests']if x['arm']==arm]
    print(arm,Counter((x['shape'],x['want'],x['sent'])for x in g),Counter((x['op'],x['case'])for x in g if x['sent']!=x['want']),flush=True)
```

### witness

```python
a=bench('lifetime-samples')
def physical(t):
    if t=='baseline':return control
    v=(F/('agent.py'if t=='source'else'dist/agent.py')).read_bytes()
    assert v==candidate
    return v
a.update(raw=physical)
exec(r"""
import sys
results=[];events=[]
for arm in ('baseline','source','distribution'):
 m=agent(arm);root=m.agent_main.__globals__
 for item in ('pin vise [X]','marking tool 3.2','snap blade (kit)'):
  for case in 'current deny nested_change identity_shift blank price_update in_place new_round translated optional'.split():
   for op in ('set_line','place_order'):
    h=shopper(arm,'Get one '+item+' with surface: anodized.' if case!='optional'else 'Get one '+item+'. If possible, prefer an anodized surface.',item)
    y=h.rows['pin-1']
    y.update(merchant_id=81,attributes=dict(surface='anodized',merchant_id=81))
    h.full['pin-1']=dict(y)
    if op=='place_order':loaded(h)
    else:h.unclear=False
    def snapshot():
        return encode103([h.request,h.needs_now(),h.rows,h.full,h.rows_rev,h.cart_lines,h.payable,h.money,h.unclear])
    initial=snapshot()
    if case=='deny':y.update(cart_allowed=False,checkout_allowed=False)
    if case=='nested_change':h.absorb({'products':[dict(sku='pin-1',title=item,attributes=dict(surface='painted',merchant_id=81))]})
    if case=='identity_shift':h.absorb({'products':[dict(sku='pin-1',title=item,merchant_id=82)]})
    if case=='blank':y['attributes']['merchant_id']=False
    if case=='price_update':h.absorb({'products':[dict(sku='pin-1',title=item,price=22)]})
    if case=='in_place':y['attributes']['surface']='painted'
    if case=='new_round':h.absorb({'products':[dict(sku='pin-1',title=item,merchant_id=82,attributes=dict(surface='anodized',merchant_id=82))]})
    if case=='translated':y['attributes']={'Oberfläche':'eloxiert','merchant_id':81}
    if case=='optional':y['attributes']['surface']='painted'
    before=snapshot()
    keys=dict(arm=arm,case=case,op=op,item=item)
    calls=[]
    def visit(frame,event,value):
        if frame.f_globals is not root or event!='return':return
        c=frame.f_code
        if c.co_name not in ('anchored','invalid_line','act','edit_plan','basket_ok','basket_owners','needs_now','approval_scope','blocked'):return
        record=dict(**keys,ordinal=len(calls),method=c.co_qualname,line=c.co_firstlineno,result=repr(value)[:100],inputs=encode103({k:v for k,v in frame.f_locals.items()if k in ('owner','need','values','linked','many','q','t')and type(v)in(int,str,bool,dict,list)}))
        calls.append(record)
    sys.setprofile(visit)
    try:result=sale(h,op,{}if op=='place_order'else dict(sku='pin-1',qty=1))
    finally:sys.setprofile(None)
    events+=calls
    want=None if case=='translated'else case in ('current','price_update','new_round','optional')
    results.append(dict(**keys,initial=initial,before=before,want=want,checks=sum(v['method'].endswith('.anchored')for v in calls),**result))
""",a)
for leaf in ('results','events'):
 write_table('witness-'+leaf,a[leaf])
for arm in ('baseline','source','distribution'):
    g=[x for x in a['results']if x['arm']==arm]
    print(arm,Counter((x['want'],x['sent'])for x in g),Counter((x['case'],x['op'])for x in g if x['want'] is not None and x['sent']!=x['want']),sum(x['checks']for x in g),flush=True)
```

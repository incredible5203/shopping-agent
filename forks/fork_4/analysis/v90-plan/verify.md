# Verify the v89 review and v90 decision

Run from the private ORO Git root with Python 3.12 and the v89 working files. The check below reads the committed [manifest](out/verified.json), verifies the frozen source, distribution, gate and prior evidence, compiles all 66 [jobs](replay.md), reconstructs the candidate and summary tables in temporary storage and checks the raw comparisons. It does not execute the full merchant and transcript replays. Use the reproduction document for a fresh run. The separate [build record](../v89-build/README.md) covers the physical v89 tests.

The product experiment compares an in-memory trace to an archived JSON trace after serialization. An initial direct comparison of a tuple with its JSON list representation failed. The final job checks the complete serialized trace and independently compares both arms in memory. An initial report loader also pointed to the build directory instead of the prior study. The corrected jobs and all 13 repeat groups passed. No change was made to the agent or the expected classifications for those fixture repairs.

The local timing samples and peer inventory are tied to the recorded environment. Preserve the existing baseline and measure any new inventory separately. A passing result verifies the selected review data. Qualification and live performance are unmeasured.

```bash
python3 -IB - <<'VERIFY90'
import sys,json,re,subprocess,csv,hashlib,ast,itertools
from pathlib import Path
from statistics import median
from collections import Counter
import tempfile
assert __debug__
study90=Path('forks/fork_4/analysis/v90-plan')
z=study90/'out'
def h(b):return hashlib.sha256(b).hexdigest()
raw=(study90/'replay.md').read_bytes()
cells90=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",raw.decode(),re.M|re.S))
jobs90=re.search(r"^jobs='(.*?)'.split",raw.decode(),re.M)[1].split()
assert len(set(jobs90))==len(jobs90)==66 and set(cells90)==set(jobs90)|{'common'}
for k,s in cells90.items():compile(s,k,'exec')
env={}
exec(cells90['common'].replace('out.mkdir(parents=True,exist_ok=True)',''),env)
def get(k):return json.loads((z/(k+'.json')).read_bytes())
def rows(k):
    with (z/(k+'.csv')).open()as f:return list(csv.DictReader(f))
root=env['root']
source=env['source']
dist,freeze=[re.search("^"+k+"='([0-9a-f]{40})'",cells90['search'],re.M)[1]for k in ('dist','freeze')]
for f,rev in [(root/'agent_v89.json',freeze),(root/'dist/gate-v89.json',freeze),(env['lab']/'out/verified.json',dist)]:
    assert f.read_bytes()==subprocess.check_output(['git','show',rev+':'+str(f)])
proof=env['get'](env['lab']/'out/verified.json')
for k,x in proof['evidence'].items():assert h((env['lab']/'out'/k).read_bytes())==x,k
for k,x in proof['recipes'].items():assert h((env['lab']/k).read_bytes())==x,k
assert proof['identity']==dict(bytes=899998,sha256=h(env['base'])) and proof['source']==source
assert env['get'](root/'dist/gate-v89.json')['ok']
with tempfile.TemporaryDirectory()as scratch:
    tmp=Path(scratch)
    for k in ('search','tables'):
        st={'print':lambda *a,**kw:None}
        exec(cells90['common'].replace("out=work/'out'",'out=Path('+repr(str(tmp))+')'),st)
        if k=='tables':
            st['get']=lambda p:json.loads((z/p.name).read_bytes())
        exec(cells90[k],st)
    for name in ['coverage.csv','strata.csv','visits.csv','search.json']:
        assert (tmp/name).read_bytes()==(z/name).read_bytes(),name
search=get('search')
pin='943a19d78123a97e7a8bae3406021a19a7d7d74e99451779cbce22bc124054ac'
candidate=search['arms']['KAZ']
assert candidate==dict(size=899997,usable=2,sha=pin)and search['changed']==['CartGate.charge_conflict']
assert len(search['arms'])==10 and search['arms']['AZ']['size']==900104 and search['arms']['K']['size']==899895
scan=get('origin-KAZ')
assert scan['sha256']==pin and scan['bytes']==candidate['size'] and scan['static_checks_pass']
assert scan['team']['comparisons']>=222 and not scan['team']['unique_unexplained_matches']
for name,n in {'bindings':20709,'bridges':695,'resolved':695,'function-paths':1441,'resolved-grants':27,'coverage':12,'visits':6374,'history':243}.items():
    assert len(rows(name))==n,(name,len(rows(name)))
graph=get('graph')
assert graph['source']==h(env['base']) and graph['counts']==dict(access=5318,bindings=20709,dispatch=5851,fields=695,functions=1441,observed=1869,observed_calls=1323,receivers=6070)
assert graph['cross']==398 and graph['multiple']==299 and graph['fields_with_uses']==568
assert sum(int(r['resolved_writers'])>1 for r in rows('resolved'))==300
assert len(set(r['variable'] for r in rows('critical')))==58
assert len([r for r in rows('critical') if r['receiver']=='steps'])==56
fn={r['function']:r for r in rows('function-paths')}
assert fn['CartGate.grants']['callers']=='CartGate.message_evidence'and fn['CartGate.message_evidence']['callers']=='Runtime.act'
assert {r['variable']for r in rows('bridges')}=={r['variable']for r in rows('resolved')}
totals={r['panel']:{k:int(v)for k,v in r.items()if k not in ('panel','store','mode')}for r in rows('strata') if r['store']=='all'}
assert len(totals)==24
for row in rows('strata'):assert row['loss']==row['new']=='0'
baseline=env['get'](env['prior89']/'out/verified.json')['coverage']
for k,t in baseline.items():
    u=totals[k]
    assert all(t[x]==u[x]for x in ('n','supported','wrong','after','after_calls','closed','contacts')),k
    assert u['before']==u['after']and u['before_calls']==u['after_calls']and not u['gain']
assert not any(int(r['gain']) for r in rows('visits'))
assert get('disputes')['arms']['KAZ']['delta']=={}
for k in 'approval activeclock amounts terms subjects reactivation chosen stores payment listing novel active speakers mixed clashes decision notices observers endpoints permutations handoff actors wider reported'.split():
    a=get(k)['arms']['KAZ']
    assert not any(a.get(x)for x in ('delta','new','loss','harm','cache_changes')),k
    assert a.get('sha',pin)==pin
for k in 'dialogue reporting handover attribution unseen conflicts pressure ceilings disputes'.split():
    a=get(k)['arms']['KAZ']
    assert not any(a.get(x)for x in ('loss','new','harm')),k
limits=get('ceilings')
for k,r in (limits['base']|limits['arms']['KAZ']['delta']).items():
    assert r['closed'] and r['calls']<=int(k.split('/')[-1]) and r['contacts']==1
for name,n in [('meter',396),('recovery',144)]:
    result=get(name)
    assert result['total']==n and not result['changed']
assert get('grammar')['arms']['KAZ']['right']==2692 and not get('grammar')['arms']['KAZ']['history']
assert not get('extended')['arms']['KAZ']['delta']
for k in ('flow','state','renewal'):
    assert get(k)['V']==get(k)['KAZ']
assert not get('edge')['arms']['KAZ']['delta']
for name in ('settlement',):
    data=get(name)
    a=data['arms']['KAZ']
    assert a['sha']==pin and a['gain']and not a['loss']
    for k,t in a['delta'].items():
        x=data['base'][k]
        assert k in a['gain'] and x['path']=='BQP' and t['path']=='BQX'
        assert x['wire'][:2]==t['wire'][:2] and t['contacts']==x['contacts']==1
        assert t.get('closed',t.get('finished'))and 0<=t['calls']-x['calls']<=6
        if name=='settlement':assert t['stream'][:len(x['stream'])]==x['stream']
a=get('matrix')
assert len(a['frames'])==240 and len(a['summary'])==8
for k,t in a['summary'].items():
    assert not t['lost'] and t['blocked']==8*(3 if 'A' in k else 1)*(3 if 'Z'in k else 1)
    if 'K'in k:assert t['added']==a['summary'][k[1:]or 'V']['added']
b=get('channels')['arms']
assert b['KAZ']['sha']==pin and not b['KAZ']['loss'] and len(b['KAZ']['delta'])==24
assert len(b['KAZ']['opened'])==6 and len(b['KAZG']['loss'])==10
assert [len(get('picker')['arms'][k]['loss'])for k in ('last','role','meta')]==[63,18,0]
assert [len(get('picker')['arms'][k]['gain'])for k in ('last','role','meta')]==[63,45,63]
assert len(get('voicepath')['arms']['tail']['loss'])==5
assert len(get('chargecost'))==16
for k,t in get('chargecost').items():
    assert len(t['V']['ns'])==len(t['KAZ']['ns'])==12
    assert t['delta']==median(t['KAZ']['ns'])-median(t['V']['ns'])<20000000
for k,a in get('cost').items():
    assert all(len(s)==12 for s in a['ns'].values())
    assert a['delta']==median(a['ns']['KAZ'])-median(a['ns']['V'])<20000000
assert get('ledger')['V']['digest']==get('ledger')['KAZ']['digest'] and get('ledger')['KAZ']['n']==8448
assert get('subjects')['arms']['KAZ']['n']==780
assert get('amounts')['arms']['KAZ']['n']==576
p=get('active-payment')['KAZ']
assert not p['delta'] and p['sha256']==pin
assert [p['stats'][k] for k in ('n','first_order','second','unsupported','ack','retry','closed')]==[390,375,273,153,90,30,318]
assert get('payment')['arms']['FIR']['stats']['closed']==38 and get('payment')['arms']['FIR']['stats']['unsupported']==8
assert get('payment')['arms']['V']['stats']['closed']==76 and get('payment')['arms']['V']['stats']['unsupported']==40
assert len(get('listing')['arms']['X']['gain'])==60 and not get('listing')['arms']['X']['loss']
for k in ('four','reply-four'):
    r=get(k)
    assert r['V']==r['joint'] and r['NT']==r['jointNT']
    assert sum(x['hold_if_stale']for x in r['NT'].values())==4 and not any(x['hold_if_stale']for x in r['V'].values())
a=get('restoration')['arms']
assert a['V']['wrong']==176 and len(a['V']['unsafe'])==28 and a['NT']['wrong']==36 and not a['NT']['unsafe']
assert a['jointNT']==a['NT']
for name in 'history integrated'.split():
    d=get(name)
    assert d['pin']==pin and all(not r['diff'] and not r['contacts'] and not r['steps']for r in d['stats'].values())
assert [get('integrated')['stats'][k]['miss']for k in ('single','group')]==[115,109]
assert len(get('active-history')['unchanged'])==4 and set(get('carry')['matched'])=={'pay','rank'}
assert len(rows('critical'))==1610 and len(rows('local-sites'))==1371
a=get('settlement')['arms']
for k,expected in [('V',(500,140,7574)),('KAZ',(560,80,7754))]:
    right,wrong,calls=expected
    assert a[k]['stats']==dict(graded=680,n=900,closed=900,contacts=800,right=right,wrong=wrong,supported=120,miss=40,calls=calls)
assert len(a['KAZ']['gain'])==len(a['KAZ']['delta'])==60 and not a['KAZ']['new']
d=get('exits')
assert len(d['base'])==192 and len(d['arms']['KAZ']['delta'])==24
for k,t in d['arms']['KAZ']['delta'].items():
    r=d['base'][k]
    assert t['closed'] and t['calls']==r['calls']+3 and t['contacts']==r['contacts'] and t['path']=='BQX' and r['path']=='BQP'
d=get('channels')
for k,t in d['arms']['KAZ']['delta'].items():
    r=d['base'][k]
    assert t['contacts']==r['contacts']==1 and r['path']=='BQP'
    assert (t['calls']-r['calls'],t['path'])==((6,'BQ') if k.endswith('/four_no_exit') else (3,'BQX'))
t=rows('terminal')
p=[r for r in t if r['mode']=='single']
m=[r for r in p if r['verdict']=='false_decline']
f=[r for r in m if r['plan_return']=='11708']
def ct(data,field):return Counter(r[field]for r in data)
assert (len(t),len(p),len(m),len(f))==(697,537,115,66)
assert ct(m,'material')==dict(item_or_quantity=88,correct_order=20,empty=7)
assert ct(m,'defect')==dict(attribute=88,none=27) and ct(m,'full')==dict(approval_missing=34,correct_order=13,empty=7,item_or_quantity=61)
assert ct(m,'plan_return')=={'11643':12,'11658':18,'11664':12,'11703':4,'11708':66,'11720':2,'11735':1}
assert all(r['visible']=='all_visible' and r['cart_change']=='unchanged' for r in m)
assert all(r['proposal']=='correct_order' and r['different']==r['room']==r['undo_room']=='1' and r['stale']==r['options']=='False' for r in f)
assert ct(f,'edited_skus')=={'2':65,'4':1} and ct(f,'approval')=={'1':20,'0':46}
assert [sum(int(r[k])for r in m) for k in ('bad_held','early_conflicts','positive_observed','missing_need','missing_observation')]==[90,86,25,4,65]
assert sum(int(r['bad_adds']) for r in p if r['verdict']=='correct_order')==29
assert all(r['blocked_valid']=='0'for r in p)
d=get('legacy')
assert len(d['base'])==176 and len(d['arms'])==5
assert d['arms']['KAZ']['sha']==pin and d['arms']['KAZ']['inside']==0
assert all(not a['delta'] and len(a['blocked'])==4 and a['blocked']==d['arms']['V']['blocked']for a in d['arms'].values())
assert all(d['base'][k]['path']=='BQX' for k in d['arms']['V']['blocked'])
assert len(rows('resolved-charges'))==21
assert len(get('locked'))==13
d=get('merchant')
assert d['arms']['KAZ']['sha']==pin and len(d['arms']['KAZ']['delta'])==24
assert d['arms']['KAZ']['stats']==dict(n=492,graded=360,match=260,wrong=100,supported=84,miss=0,closed=476,calls=3994,contacts=456)
assert d['arms']['V']['stats']==env['get'](env['lab']/'out/merchant.json')['arms']['source']['stats']
d=get('products')
assert d['arms']['KAZ']['groups']==d['arms']['V']['groups'] and d['arms']['KAZ']['n']==64
assert d['base']==env['get'](env['lab']/'out/products.json')['base']
d=get('fees')
assert len(d['base'])==441 and len(d['arms']['KAZ']['delta'])==39
assert d['arms']['KAZ']['sha']==pin and d['arms']['KAZ']['contacts']==d['arms']['V']['contacts']
assert d['arms']['KAZ']['calls']==d['arms']['V']['calls']+3*len(d['arms']['KAZ']['delta'])
assert len(get('edit-policy'))==10 and len(rows('edit-sites'))==1105
ed=get('edit-policy')
for mode in ('single','group'):
    assert ed[mode+'/observed_difference']==ed[mode+'/recorded_alternative']
for k,terms in [('all_unverified',(94,19,9,9)),('different',(87,13,9,0)),('inspect',(60,10,7,0)),('observed_difference',(28,3,2,0))]:
    a=ed['single/'+k]['counts']
    assert tuple(a.get(j,0)for j in ('false_decline','correct_order','correct_decline','eligible'))==terms
assert len([r for r in f if r['key'] in ed['single/observed_difference']['first']])==19
assert len([r for r in f if r['key'] in ed['single/inspect']['first']])==46
assert len([r for r in m if r['full']=='correct_order'and r['approved']=='1'and r['proof']=='0'and r['plan_return']=='11658'])==8
for k,terms in [('V',(8,0,224,32)),('attribute',(8,0,224,32)),('structured',(4,0,240,28)),('both',(0,0,256,24)),('blanket',(0,8,272,16))]:
    a=get('item-options')[k]['summary']
    assert tuple(a.get(j,0)for j in ('wrong','loss','calls','contacts'))==terms and not a.get('open')
assert get('item-options')['both']['bytes']==900005
for k,t in d['arms']['KAZ']['delta'].items():
    r=d['base'][k]
    assert t['closed'] and r['path']=='BQP' and t['path']=='BQX' and r['wire'][:2]==t['wire'][:2]
    assert r['contacts']==t['contacts']==1 and r['calls']+3==t['calls']
assert ct([r for r in rows('edit-sites')if r['mode']=='single'and r['held']!=''],'eligible')=={'0':181,'1':574}
assert (z/'terminal.csv').read_bytes()==(env['prior89']/'out/terminal.csv').read_bytes()
for name,records in get('locked').items():
    assert records
    for k,x in records.items():assert h((z/(k+'.json')).read_bytes())==x,(name,k)
evidence={p.name:h(p.read_bytes())for p in sorted(z.iterdir())if p.name!='verified.json'}
assert len(evidence)==87,len(evidence)
assert scan['team']['comparisons']==223 and scan['team']['distinct_peer_hashes']==207
a=get('settlement')['arms']['KAZ']
assert Counter(k.split('/')[1] for k in a['delta'])==dict(discount=20,surcharge=20,zero=20)
assert {k:v['wrong']for k,v in a['groups'].items()if v['wrong']}==dict(more=20,replayed=20,terms_other=20,unpriced=20)
assert {k:v['miss']for k,v in a['groups'].items()if v['miss']}==dict(agreed=20,display_other=20)
for name in ('merchant','settlement','fees'):
    d=get(name)
    for k,bill in d['arms']['KAZ']['delta'].items():
        old=d['base'][k]
        assert old['wire'][:2]==bill['wire'][:2] and old['contacts']==bill['contacts']==1
        assert old['path']=='BQP' and bill['path']=='BQX' and bill['closed'] and old['calls']+3==bill['calls']
        assert old['stream']==bill['stream'][:len(old['stream'])]
assert get('fees')['arms']['KAZ']['patterns']==dict(actual=6,alt=6,extra=9,less=9,micro=9)
a=get('merchant')
assert Counter(k.split('/')[1]for k in a['arms']['KAZ']['delta'])==dict(extra=12,zero=12)
assert all(x['wrong']==25 and x['supported']==21 and x['miss']==0 for x in a['arms']['KAZ']['stores'].values())
assert len(get('channels')['base'])==192 and all(k.endswith('/explicit')for k in get('channels')['arms']['KAZG']['loss'])
assert {k:len(get('disputes')['arms'][k]['loss'])for k in ('C','D')}==dict(C=32,D=16)
assert ct(m,'lines')=={'1':60,'2':43,'3':12}and len(ct(m,'world'))==18
assert sum(r['optimal_with_facts']==r['lines'] for r in m if r['material']=='item_or_quantity')==84
assert sum(int(r['bad_adds'])>0 for r in p if r['verdict']=='correct_order')==13
a=get('products')['base']
for j,field in itertools.product(range(4),('seller','pack_size')):
    x,y=[a[f'{j}/{field}/True/{value}/True']['events'] for value in (False,True)]
    assert (x[1]['order']==y[1]['order'])==(field=='seller') and y[1]['have_authority']
    assert y[0]['listing']==['East',3] and y[1]['listing']==(['West',3] if field=='seller' else ['East',2])
result=dict(freezerev=freeze,source=source,dist=dist,control=proof['identity'],build=h((env['lab']/'out/verified.json').read_bytes()),trial='KAZ',candidate=candidate,recipe=h(raw),jobs=jobs90,coverage=totals,paid=False,submitted=False,release='hold',evidence=evidence)
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
assert get('verified')==result
print(len(jobs90),len(evidence),result['trial'],candidate)
VERIFY90
```

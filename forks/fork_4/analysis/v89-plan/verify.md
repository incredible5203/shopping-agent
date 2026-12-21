# Check the v89 decision from the v88 checkout

Run from the private ORO Git root with Python 3.12. This reads the archived control, its evidence, the working file and the matching distribution. It compiles all 63 [jobs](replay.md), reconstructs every measured size and rebuilds the comparison tables in a temporary directory. It verifies the hashes of all 80 retained evidence files, including 12 independent deterministic repeats. The default command reads the [manifest](out/verified.json). To generate the manifest in a separate reproduction checkout after inspecting new evidence, pass `--write` after the stdin marker. No credentials, merchant service or model access are required.

```bash
python3 -IB - <<'VERIFY89'
import sys,json,re,subprocess,csv,hashlib,ast
from pathlib import Path
from statistics import median
from collections import Counter
import tempfile
assert __debug__
study89=Path('forks/fork_4/analysis/v89-plan')
z=study89/'out'
def h(b):return hashlib.sha256(b).hexdigest()
raw=(study89/'replay.md').read_bytes()
cells89=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",raw.decode(),re.M|re.S))
jobs89=re.search(r"^jobs='(.*?)'.split",raw.decode(),re.M)[1].split()
assert len(set(jobs89))==len(jobs89)==63 and set(cells89)==set(jobs89)|{'common'}
for k,s in cells89.items():compile(s,k,'exec')
env={}
exec(cells89['common'].replace('out.mkdir(parents=True,exist_ok=True)',''),env)
def get(k):return json.loads((z/(k+'.json')).read_bytes())
def rows(k):
    with (z/(k+'.csv')).open()as f:return list(csv.DictReader(f))
root=env['root']
source,dist,freeze=(env[k]for k in ('source','dist','freeze'))
for f,rev in [(root/'agent_v88.json',freeze),(root/'dist/gate-v88.json',freeze),(env['lab']/'out/verified.json',dist)]:
    assert f.read_bytes()==subprocess.check_output(['git','show',rev+':'+str(f)])
proof=env['get'](env['lab']/'out/verified.json')
for k,x in proof['evidence'].items():assert h((env['lab']/'out'/k).read_bytes())==x,k
for k,x in proof['recipes'].items():assert h((env['lab']/k).read_bytes())==x,k
assert proof['identity']==dict(bytes=899989,sha256=h(env['base'])) and proof['source']==source
assert env['get'](root/'dist/gate-v88.json')['ok']
with tempfile.TemporaryDirectory()as scratch:
    tmp=Path(scratch)
    for k in ('search','tables'):
        st={'print':lambda *a,**kw:None}
        exec(cells89['common'].replace("out=work/'out'",'out=Path('+repr(str(tmp))+')'),st)
        if k=='tables':
            st['get']=lambda p:json.loads((z/p.name).read_bytes())
        exec(cells89[k],st)
    for name in ['coverage.csv','strata.csv','visits.csv','search.json']:
        assert (tmp/name).read_bytes()==(z/name).read_bytes(),name
search=get('search')
pin='8dde66f20659ed0e2f7cf11d9950a2aaad40a2c3b7a06ebec22cfd93c4fc1cf4'
candidate=search['arms']['TMQULKE']
assert candidate==dict(size=899998,usable=1,sha=pin)and search['changed']==['CartGate.charge_conflict','CartGate.message_evidence']
assert len(search['arms'])==130 and search['arms']['TMQULE']['size']>=900000 and search['arms']['TMQULK']['size']==899989
scan=get('origin-TMQULKE')
assert scan['sha256']==pin and scan['bytes']==candidate['size'] and scan['static_checks_pass']
assert scan['team']['comparisons']>=221 and not scan['team']['unique_unexplained_matches']
for name,n in {'bindings':20705,'bridges':695,'resolved':695,'function-paths':1441,'resolved-grants':27,'coverage':12,'visits':6374,'history':243}.items():
    assert len(rows(name))==n,(name,len(rows(name)))
graph=get('graph')
assert graph['source']==h(env['base']) and graph['counts']==dict(access=5325,bindings=20705,dispatch=5851,fields=695,functions=1441,observed=1865,observed_calls=1325,receivers=6067)
assert graph['cross']==398 and graph['multiple']==299 and graph['fields_with_uses']==568
assert sum(int(r['resolved_writers'])>1 for r in rows('resolved'))==300
assert len(set(r['variable'] for r in rows('critical')))==56
assert len([r for r in rows('critical') if r['receiver']=='steps'])==56
fn={r['function']:r for r in rows('function-paths')}
assert fn['CartGate.grants']['callers']=='CartGate.message_evidence'and fn['CartGate.message_evidence']['callers']=='Runtime.act'
assert {r['variable']for r in rows('bridges')}=={r['variable']for r in rows('resolved')}
totals={r['panel']:{k:int(v)for k,v in r.items()if k not in ('panel','store','mode')}for r in rows('strata') if r['store']=='all'}
assert len(totals)==24
for row in rows('strata'):assert row['loss']==row['new']=='0'
baseline=env['get'](env['prior88']/'out/verified.json')['coverage']
for k,t in baseline.items():
    u=totals[k]
    assert all(t[x]==u[x]for x in ('n','supported','wrong','after','after_calls','closed','contacts')),k
    assert u['before']==u['after']and u['before_calls']==u['after_calls']and not u['gain']
assert totals['reported']==dict(n=480,before=320,after=320,gain=0,loss=0,new=0,supported=80,wrong=96,contacts=480,before_calls=3816,after_calls=3816,closed=480)
assert totals['disputes']['gain']==16
assert sum(int(r['gain'])for r in rows('visits'))==16
for k in 'approval activeclock amounts terms subjects reactivation chosen stores payment listing novel active speakers mixed clashes decision notices observers endpoints permutations handoff actors wider reported'.split():
    a=get(k)['arms']['TMQULKE']
    assert not any(a.get(x)for x in ('delta','new','loss','harm','cache_changes')),k
    assert a.get('sha',pin)==pin
for k in 'dialogue reporting handover attribution unseen conflicts pressure ceilings disputes'.split():
    a=get(k)['arms']['TMQULKE']
    assert not any(a.get(x)for x in ('loss','new','harm')),k
limits=get('ceilings')
for k,r in (limits['base']|limits['arms']['TMQULKE']['delta']).items():
    assert r['closed'] and r['calls']<=int(k.split('/')[-1]) and r['contacts']==1
for name,n in [('meter',396),('recovery',144)]:
    result=get(name)
    assert result['total']==n and not result['changed']
assert get('grammar')['arms']['TMQULKE']['right']==2692 and not get('grammar')['arms']['TMQULKE']['history']
assert not get('extended')['arms']['TMQULKE']['delta']
for k in ('flow','state','renewal'):
    assert get(k)['V']==get(k)['TMQULKE']
assert not get('edge')['arms']['TMQULKE']['delta']
for name in ('disputes','settlement'):
    data=get(name)
    a=data['arms']['TMQULKE']
    assert a['sha']==pin and a['gain']and not a['loss']
    for k,t in a['delta'].items():
        x=data['base'][k]
        assert k in a['gain'] and x['path']=='BQP' and t['path']=='BQX'
        assert x['wire'][:2]==t['wire'][:2] and t['contacts']==x['contacts']==1
        assert t.get('closed',t.get('finished'))and 0<=t['calls']-x['calls']<=6
        if name=='settlement':assert t['stream'][:len(x['stream'])]==x['stream']
a=get('matrix')
assert len(a['frames'])==192 and len(a['summary'])==64
for k,t in a['summary'].items():
    assert not t['lost']
    if 'K'in k:assert t['added']==a['summary'][k[:-1]or 'V']['added']
assert a['summary']['V']['blocked']==1 and a['summary']['TMQULK']['blocked']==32
b=get('channels')['arms']
assert b['TMQULKE']['sha']==pin and not b['TMQULKE']['loss'] and len(b['TMQULKE']['delta'])==16
assert len(b['TMQULKE']['opened'])==4 and len(b['TMQULKEG']['loss'])==4
assert [len(get('picker')['arms'][k]['loss'])for k in ('last','role','meta')]==[63,18,0]
assert [len(get('picker')['arms'][k]['gain'])for k in ('last','role','meta')]==[63,45,63]
assert len(get('voicepath')['arms']['tail']['loss'])==5
assert len(get('chargecost'))==16
for k,t in get('chargecost').items():
    assert len(t['V']['ns'])==len(t['TMQULKE']['ns'])==12
    assert t['delta']==median(t['TMQULKE']['ns'])-median(t['V']['ns'])<20000000
for k,a in get('cost').items():
    assert all(len(s)==12 for s in a['ns'].values())
    assert a['delta']==median(a['ns']['TMQULKE'])-median(a['ns']['V'])<20000000
assert get('ledger')['V']['digest']==get('ledger')['TMQULKE']['digest'] and get('ledger')['TMQULKE']['n']==8448
assert get('subjects')['arms']['TMQULKE']['n']==780
assert get('amounts')['arms']['TMQULKE']['n']==576
p=get('active-payment')['TMQULKE']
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
assert len(rows('critical'))==1600 and len(rows('local-sites'))==1367
a=get('settlement')['arms']
for k,expected in [('V',(260,380,6854)),('TMQULKE',(500,140,7574))]:
    right,wrong,calls=expected
    assert a[k]['stats']==dict(graded=680,n=900,closed=900,contacts=800,right=right,wrong=wrong,supported=120,miss=40,calls=calls)
assert len(a['TMQULKE']['gain'])==len(a['TMQULKE']['delta'])==240 and not a['TMQULKE']['new']
d=get('exits')
assert len(d['base'])==128 and len(d['arms']['TMQULKE']['delta'])==32
for k,t in d['arms']['TMQULKE']['delta'].items():
    r=d['base'][k]
    assert t['closed'] and t['calls']==r['calls']+3 and t['contacts']==r['contacts'] and t['path']=='BQX' and r['path']=='BQP'
d=get('channels')
for k,t in d['arms']['TMQULKE']['delta'].items():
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
assert len(d['base'])==128 and len(d['arms'])==5
assert d['arms']['TMQULKE']['sha']==pin and d['arms']['TMQULKE']['inside']==24
assert all(not a['delta'] and len(a['blocked'])==4 and a['blocked']==d['arms']['V']['blocked']for a in d['arms'].values())
assert all(d['base'][k]['path']=='BQX' for k in d['arms']['V']['blocked'])
assert len(get('locked'))==12
for name,records in get('locked').items():
    assert records
    for k,x in records.items():assert h((z/(k+'.json')).read_bytes())==x,(name,k)
evidence={p.name:h(p.read_bytes())for p in sorted(z.iterdir())if p.name!='verified.json'}
assert len(evidence)==80,len(evidence)
result=dict(freezerev=freeze,source=source,dist=dist,control=proof['identity'],build=h((env['lab']/'out/verified.json').read_bytes()),trial='TMQULKE',candidate=candidate,recipe=h(raw),jobs=jobs89,coverage=totals,paid=False,submitted=False,release='hold',evidence=evidence)
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
assert get('verified')==result
print(len(jobs89),len(evidence),result['trial'],candidate)
VERIFY89
```

The full job list runs in prerequisite order. During the original parallel scheduling, the restoration calculation ran once before its revision input was ready. It was rerun from the generated input. The final comparison includes the completed restoration and terminal checks. The legacy transport control varies the type of the step number without changing its value. An initial attempt to advance the merchant step itself violated the local dispatcher's sequence assertion and was excluded. The tests retain replayed and malformed responses separately from approval. A financial block without a legal exit remains unfinished.

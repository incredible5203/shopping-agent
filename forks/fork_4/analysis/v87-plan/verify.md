# Verify the v87 decision

Use isolated Python 3.12 from the private ORO Git root, with the frozen v86 checkout and this evidence. This read-only check validates the commit references and all stored hashes, regenerates the proposed edits and per-visit comparisons in temporary storage, verifies adverse controls and checks the physical v86 build. It does not issue remote requests. See [the replay](replay.md) for fresh execution of individual panels. The manifest was generated with `--write` after the stdin marker, only after collecting the entire output directory.

```bash
python3 -IB - <<'VERIFY87'
import sys,json,re,subprocess,csv,hashlib,ast
from pathlib import Path
from statistics import median
from collections import Counter
import tempfile
assert __debug__
study87=Path('forks/fork_4/analysis/v87-plan')
z=study87/'out'
def h(b):return hashlib.sha256(b).hexdigest()
raw=(study87/'replay.md').read_bytes()
cells87=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",raw.decode(),re.M|re.S))
jobs87=re.search(r"^jobs='(.*?)'.split",raw.decode(),re.M)[1].split()
assert len(set(jobs87))==len(jobs87)==44 and set(cells87)==set(jobs87)|{'common'}
for k,s in cells87.items():compile(s,k,'exec')
env={}
exec(cells87['common'].replace('out.mkdir(parents=True,exist_ok=True)',''),env)
def get(k):return json.loads((z/(k+'.json')).read_bytes())
def rows(k):
    with (z/(k+'.csv')).open()as f:return list(csv.DictReader(f))
root=env['root']
source,dist,freeze=(env[k]for k in ('source','dist','freeze'))
for f,rev in [(root/'agent_v86.json',freeze),(root/'dist/gate-v86.json',freeze),(env['lab']/'out/verified.json',dist)]:
    assert f.read_bytes()==subprocess.check_output(['git','show',rev+':'+str(f)])
proof=env['get'](env['lab']/'out/verified.json')
for k,x in proof['evidence'].items():assert h((env['lab']/'out'/k).read_bytes())==x,k
for k,x in proof['recipes'].items():assert h((env['lab']/k).read_bytes())==x,k
assert proof['identity']==dict(bytes=899911,sha256=h(env['base'])) and proof['source']==source
assert env['get'](root/'dist/gate-v86.json')['ok']
with tempfile.TemporaryDirectory()as scratch:
    tmp=Path(scratch)
    for k in ('search','tables'):
        st={'print':lambda *a,**kw:None}
        exec(cells87['common'].replace("out=work/'out'",'out=Path('+repr(str(tmp))+')'),st)
        if k=='tables':
            st['get']=lambda p:json.loads((z/p.name).read_bytes())
        exec(cells87[k],st)
    for name in ['coverage.csv','strata.csv','visits.csv','search.json']:
        assert (tmp/name).read_bytes()==(z/name).read_bytes(),name
search=get('search')
pin='ca00f47b65944771af36715f35eb35d633943d5f2d0a22a670c5770bcb2dc8ca'
candidate=search['arms']['ABHCRDS']
assert candidate==dict(size=899995,usable=4,sha=pin)and search['changed']==['CartGate.message_evidence']
assert search['arms']['ABHCRDFS']['size']>=900000 and search['arms']['ABHCRDSJKZ']['size']>=900000
scan=get('origin-ABHCRDS')
assert scan['sha256']==pin and scan['bytes']==899995 and scan['static_checks_pass']
assert scan['team']['comparisons']>=218 and not scan['team']['unique_unexplained_matches']
for name,n in zip('bindings bridges affected critical function-paths item-sites local-sites history resolved visits strata coverage'.split(),[20682,695,100,1552,1441,153,1254,243,695,4314,246,12],strict=True):
    assert len(rows(name))==n,name
graph=get('graph')
assert graph['source']==h(env['base']) and graph['counts']==dict(access=5331,bindings=20682,dispatch=5853,fields=695,functions=1441,observed=1871,observed_calls=1325,receivers=6084)
assert graph['cross']==398 and graph['multiple']==299 and graph['fields_with_uses']==568
assert sum(int(r['resolved_writers'])>1 for r in rows('resolved'))==300
assert len(set(r['variable'] for r in rows('critical')))==53
assert len([r for r in rows('critical') if r['receiver']=='steps'])==56
fn={r['function']:r for r in rows('function-paths')}
assert fn['CartGate.grants']['callers']=='CartGate.message_evidence'and fn['CartGate.message_evidence']['callers']=='Runtime.act'
assert {r['variable']for r in rows('bridges')}=={r['variable']for r in rows('resolved')}
totals={r['panel']:{k:int(v)for k,v in r.items()if k not in ('panel','store','mode')}for r in rows('strata') if r['store']=='all'}
assert len(totals)==19
for row in rows('strata'):assert row['loss']==row['new']=='0'
for key,nums in {'active': (162, 108, 108, 72, 54, 1554, 1554), 'attribution': (384, 288, 320, 128, 64, 2768, 2864), 'ceilings': (288, 144, 288, 144, 0, 1584, 1836), 'chosen': (87, 75, 75, 27, 12, 807, 807), 'clashes': (360, 135, 252, 108, 99, 2148, 2499), 'decision': (144, 102, 132, 36, 12, 1086, 1176), 'endpoints': (96, 84, 84, 24, 12, 754, 754), 'handoff': (144, 72, 126, 54, 0, 942, 1095), 'listing': (216, 90, 90, 90, 126, 2088, 2088), 'mixed': (432, 405, 405, 207, 27, 3087, 3087), 'notices': (216, 108, 198, 108, 18, 1224, 1494), 'novel': (432, 280, 280, 168, 152, 4196, 4196), 'observers': (198, 72, 108, 72, 90, 1122, 1230), 'permutations': (270, 180, 204, 90, 48, 1968, 2040), 'pressure': (192, 96, 192, 96, 0, 1056, 1416), 'reporting': (261, 153, 153, 153, 108, 1479, 1479), 'speakers': (66, 60, 60, 15, 0, 498, 498), 'stores': (240, 180, 180, 90, 27, 1858, 1858), 'unseen': (126, 111, 111, 36, 15, 951, 951)}.items():
    assert tuple(totals[key][v]for v in ('n','before','after','supported','wrong','before_calls','after_calls'))==nums,key
for k in 'approval activeclock amounts terms subjects reactivation chosen stores payment listing novel active speakers unseen mixed'.split():
    a=get(k)['arms']['ABHCRDS']
    assert not any(a.get(x)for x in ('delta','new','loss','harm','cache_changes')),k
    assert a.get('sha',pin)==pin
for k in ('decision','notices','observers','clashes','attribution','endpoints','permutations','reporting','handoff','actors','wider','pressure','ceilings'):
    a=get(k)['arms']['ABHCRDS']
    assert not any(a.get(x)for x in ('loss','new','harm')),k
limits=get('ceilings')
for k,r in (limits['base']|limits['arms']['ABHCRDS']['delta']).items():
    assert r['closed'] and r['calls']<=int(k.split('/')[-1]) and r['contacts']==1
meter=get('meter')
assert meter['total']==len(get('clashes')['base']) and set(meter['changed'])==set(get('clashes')['arms']['ABHCRDS']['gain'])
for x in meter['changed'].values():
    assert x['prefix']==len(x['before']['stream']) and x['before']['stream']==x['after']['stream'][:x['prefix']]
    assert not x['removed']
assert all(x['added']=={'tool':3} and x['delta']==3 for x in meter['changed'].values())
handoff=get('handoff')
recovery=get('recovery')['changed']
assert len(recovery)==63 and recovery.keys()==handoff['arms']['ABHCRDS']['delta'].keys()
for k,x in recovery.items():
    if k in handoff['arms']['ABHCRDS']['gain']:
        assert x['added']=={'tool':3} and x['delta']==3 and x['prefix']==len(x['before']['stream'])
    else:
        assert k.split('/')[1]=='two_live-reverse' and x['removed']=={'duty':1} and x['delta']==-1 and not x['added']
for k,n in [('actors',24),('wider',12)]:
    panel=get(k)
    a=panel['arms']['ABHCRDS']
    assert len(a['delta'])==len(a['gain'])==n
    for case,y in a['delta'].items():
        x=panel['base'][case]
        assert x['verdict']=='approval_missing' and y['verdict']=='unfinished'
        assert x['orders']==1 and y['orders']==0 and x['wire'][:-1]==y['wire']
        assert all(x[key]==y[key] for key in ('messages','fields','details','lines','total','seen'))
assert [len(get('reporting')['arms'][tag]['gain'])for tag in ('J','K','Z','JKZ')]==[18,27,18,72]
assert len(get('attribution')['arms']['ABHCRDSJKZ']['gain'])==80
assert len(get('attribution')['arms']['JKZ']['gain'])==48
profiles=get('state')
assert profiles['V']==profiles['AB']
for k,t in profiles['ABHCRDS'].items():
    old=profiles['V'][k]
    for mode,s in t['views'].items():
        if mode!='as_seen':
            assert not s['first']['consent'] and s['first']['cancel'] is None
        assert s['first']['paid'] is None and s['first']['paid_now'] is None
    if old['path']!=t['path']:
        assert old['path']=='BQP' and t['path']=='BQX'
        x=t['views']['as_seen']
        assert x['first']['held'] and not x['first']['consent']
        assert x['held_next']==(k=='cancel')
side=profiles['ABHCRDP']['sideEffect']['views']['as_seen']['first']
assert side['pause']==side['step'] and side['consent']
assert profiles['ABHCRDS']['sideEffect']['views']['as_seen']['first']==profiles['V']['sideEffect']['views']['as_seen']['first']
assert profiles['ABHCRDS']['wait']['views']['as_seen']['after_fresh']['consent']
assert not profiles['ABHCRDS']['cancel']['views']['as_seen']['after_fresh']['consent']
assert 'proxyWithMetadata'in get('clashes')['forms']
assert get('clashes')['arms']['ABHCRD']['loss']
assert len(get('actors')['arms']['M']['loss'])==72 and len(get('actors')['arms']['L']['loss'])==24
assert get('notices')['arms']['ABW']['loss']
assert get('cross')['arms']['HCRDS']['delta']==get('cross')['arms']['ABHCRDS']['delta']
for k in ('A','B','AB'):assert not get('cross')['arms'][k]['delta']
for t,r in get('cross')['arms'].items():assert r['sha']==search['arms'][t]['sha']
assert get('grammar')['arms']['V']['right']==1780 and not get('grammar')['arms']['ABHCRDS']['delta']
for k,a in get('cost').items():
    assert all(len(s)==12 for s in a['ns'].values())
    assert a['delta']==median(a['ns']['ABHCRDS'])-median(a['ns']['V'])<20000000
assert get('ledger')['V']['digest']==get('ledger')['ABHCRDS']['digest'] and get('ledger')['ABHCRDS']['n']==8448
assert get('subjects')['arms']['ABHCRDS']['n']==780
assert get('amounts')['arms']['ABHCRDS']['n']==576
p=get('active-payment')['ABHCRDS']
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
assert len(get('locked'))==9
for name,records in get('locked').items():
    assert records
    for k,x in records.items():assert h((z/(k+'.json')).read_bytes())==x,(name,k)
evidence={p.name:h(p.read_bytes())for p in sorted(z.iterdir())if p.name!='verified.json'}
assert len(evidence)==59,len(evidence)
result=dict(freezerev=freeze,source=source,dist=dist,control=proof['identity'],build=h((env['lab']/'out/verified.json').read_bytes()),trial='ABHCRDS',candidate=candidate,recipe=h(raw),jobs=jobs87,coverage=totals,paid=False,submitted=False,release='hold',evidence=evidence)
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
assert get('verified')==result
print(len(jobs87),len(evidence),result['trial'],candidate)
VERIFY87
```

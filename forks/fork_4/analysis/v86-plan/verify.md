# Verify the v86 decision

Run from the private ORO Git root in an isolated checkout of this decision with the v85 working source and distribution. The block checks the archived identities, recomputes the candidate and the per-case comparisons in a temporary directory, validates the positive and adverse controls, and verifies every evidence digest. It does not install a candidate. For the original construction only, copy the CSV and JSON outputs from the [completed study](replay.md) into this folder's out directory and add `--write` after the Python stdin marker. Normal verification is read-only. Replaying CPU timings or scanning a newer peer inventory can produce different measurements. Keep them separate from the archived evidence.

```bash
python3 -IB - <<'VERIFY86'
import sys,json,re,subprocess,csv,hashlib,ast
from pathlib import Path
from statistics import median
from collections import Counter
import tempfile
assert __debug__
study86=Path('forks/fork_4/analysis/v86-plan')
z=study86/'out'
def h(b):return hashlib.sha256(b).hexdigest()
raw=(study86/'replay.md').read_bytes()
cells86=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",raw.decode(),re.M|re.S))
jobs86=re.search(r"^jobs='(.*?)'.split",raw.decode(),re.M)[1].split()
assert len(set(jobs86))==len(jobs86)==38 and set(cells86)==set(jobs86)|{'common'}
for k,s in cells86.items():compile(s,k,'exec')
env={}
exec(cells86['common'].replace('out.mkdir(parents=True,exist_ok=True)',''),env)
def get(k):return json.loads((z/(k+'.json')).read_bytes())
def rows(k):
    with (z/(k+'.csv')).open()as f:return list(csv.DictReader(f))
root=env['root']
source,dist,freeze=(env[k]for k in ('source','dist','freeze'))
for f,rev in [(root/'agent_v85.json',freeze),(root/'dist/gate-v85.json',freeze),(env['lab']/'out/verified.json',dist)]:
    assert f.read_bytes()==subprocess.check_output(['git','show',rev+':'+str(f)])
proof=env['get'](env['lab']/'out/verified.json')
for k,x in proof['evidence'].items():assert h((env['lab']/'out'/k).read_bytes())==x,k
for k,x in proof['recipes'].items():assert h((env['lab']/k).read_bytes())==x,k
assert proof['identity']==dict(bytes=899829,sha256=h(env['base'])) and proof['source']==source
assert env['get'](root/'dist/gate-v85.json')['ok']
with tempfile.TemporaryDirectory()as scratch:
    tmp=Path(scratch)
    for k in ('search','tables'):
        st={'print':lambda *a,**kw:None}
        exec(cells86['common'].replace("out=work/'out'",'out=Path('+repr(str(tmp))+')'),st)
        if k=='tables':
            st['get']=lambda p:json.loads((z/p.name).read_bytes())
        exec(cells86[k],st)
    for name in ['coverage.csv','strata.csv','visits.csv','search.json']:
        assert (tmp/name).read_bytes()==(z/name).read_bytes(),name
search=get('search')
pin='7c8fa96629d158a3b7658cfefad239d4ac970e0f7ecc86138fc7540489011356'
candidate=search['arms']['RNT']
assert candidate==dict(size=899911,usable=88,sha=pin)and search['changed']==['CartGate.grants']
assert search['arms']['RNTX']['size']==900023
scan=get('origin-RNT')
assert scan['sha256']==pin and scan['bytes']==899911 and scan['static_checks_pass']
assert scan['team']['comparisons']>=218 and not scan['team']['unique_unexplained_matches']
for name,n in zip('bindings bridges affected critical function-paths item-sites local-sites history resolved visits strata coverage'.split(),[20682,695,100,1188,1441,153,1254,243,695,2799,182,12],strict=True):
    assert len(rows(name))==n,name
graph=get('graph')
assert graph['source']==h(env['base']) and graph['counts']==dict(access=5331,bindings=20682,dispatch=5853,fields=695,functions=1441,observed=1871,observed_calls=1325,receivers=6084)
assert graph['cross']==398 and graph['multiple']==299 and graph['fields_with_uses']==568
assert sum(int(r['resolved_writers'])>1 for r in rows('resolved'))==300
assert len(set(r['variable'] for r in rows('critical')))==46
assert len([r for r in rows('critical') if r['receiver']=='steps'])==56
fn={r['function']:r for r in rows('function-paths')}
assert fn['CartGate.grants']['callers']=='CartGate.message_evidence'and fn['CartGate.message_evidence']['callers']=='Runtime.act'
assert {r['variable']for r in rows('bridges')}=={r['variable']for r in rows('resolved')}
totals={r['panel']:{k:int(v)for k,v in r.items()if k not in ('panel','store','mode')}for r in rows('strata') if r['store']=='all'}
assert len(totals)==13
for row in rows('strata'):assert row['loss']==row['new']=='0'
for k,values in dict(speakers=(66,42,60,15,0,498),unseen=(126,57,111,36,15,951),mixed=(432,288,405,207,27,3087),pressure=(192,120,192,96,0,1440),ceilings=(288,180,288,144,0,1872),novel=(432,280,280,168,152,4196),active=(162,108,108,72,54,1554)).items():
    assert tuple(totals[k][v]for v in ('n','before','after','supported','wrong','after_calls'))==values,k
    assert totals[k]['closed']==values[0]
limits=get('ceilings')
for k,r in (limits['base']|limits['arms']['RNT']['delta']).items():
    assert r['ok'] and r['closed'] and r['calls']<=int(k.split('/')[-1]) and r['contacts']==1
for k in 'actors wider notices observers permutations decision approval activeclock amounts terms subjects reactivation chosen stores payment listing novel active'.split():
    a=get(k)['arms']['RNT']
    assert not any(a.get(x)for x in ('delta','new','loss','harm','cache_changes')),k
    assert a.get('sha',pin)==pin
for k in ('speakers','unseen'):
    s=get(k)
    for key in s['arms']['RNT']['gain']:
        a,b=s['base'][key],s['arms']['RNT']['delta'][key]
        assert [x['result']for x in a['trace']if x['fn']=='grants']==[True]
        assert [x['result']for x in b['trace']if x['fn']=='grants']==[False]
        assert any(x['fn']=='message_evidence'and x['consent'] for x in a['trace'])
        assert not any(x['fn']=='message_evidence'and x['consent'] for x in b['trace'])
assert {t:len(r['gain'])for t,r in get('speakers')['arms'].items()}==dict(V=0,R=12,N=3,T=3,RN=15,RT=15,NT=6,RNT=18,Y=9,A=18)
grammar=get('grammar')['arms']
assert grammar['V']['right']==960 and grammar['RNT']['right']==1780 and grammar['RNT']['n']==1784
assert not grammar['RNT']['history']and not grammar['RNT']['loss']and len(grammar['A']['loss'])==872
for k,t,n in [('actors','RNTM',72),('wider','RNTM',42),('notices','M',90),('observers','M',54),('permutations','M',36),('mixed','RNTG',54),('decision','G',18),('speakers','A',12),('unseen','A',24),('separate-actors','RNTL',24),('separate-observers','L',54)]:
    assert len(get(k)['arms'][t]['loss'])==n,(k,t)
assert get('mixed')['arms']['RNTM']['stats']['ok']==432
meter=get('meter')
assert meter['total']==432 and set(meter['changed'])==set(get('mixed')['arms']['RNT']['gain'])
assert Counter(v['delta']for v in meter['changed'].values())=={3:72,4:45}
for x in meter['changed'].values():
    assert x['prefix']==len(x['before']['stream']) and x['before']['stream']==x['after']['stream'][:x['prefix']]
    assert not x['removed'] and x['added']==(dict(tool=3) if x['delta']==3 else dict(tool=3,duty=1))
assert get('end-mixed')['arms']['RNTD']['stats']['calls']==3042
assert len(get('end-approval')['arms']['RNTD']['delta'])==42
for k,a in get('cost').items():
    assert all(len(s)==12 for s in a['ns'].values())
    assert a['delta']==median(a['ns']['RNT'])-median(a['ns']['V'])<20000000
assert get('ledger')['V']['digest']==get('ledger')['RNT']['digest'] and get('ledger')['RNT']['n']==8448
assert get('subjects')['arms']['RNT']['n']==780
assert get('amounts')['arms']['RNT']['n']==576
p=get('active-payment')['RNT']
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
result=dict(freezerev=freeze,source=source,dist=dist,control=proof['identity'],build=h((env['lab']/'out/verified.json').read_bytes()),trial='RNT',candidate=candidate,recipe=h(raw),jobs=jobs86,coverage=totals,paid=False,submitted=False,release='hold',evidence=evidence)
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
assert get('verified')==result
print(len(jobs86),len(evidence),result['trial'],candidate)
VERIFY86
```

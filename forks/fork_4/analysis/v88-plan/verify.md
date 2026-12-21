# Verify the v88 decision against frozen v87

Use the private ORO Git root, Python 3.12 and the matching working files. The read-only command verifies the [frozen build](../v87-build/out/verified.json), reconstructs the candidate identities in memory, rebuilds the summary tables in a temporary directory, verifies the comparisons and checks the [manifest](out/verified.json). It does not create an agent archive or contact an external service.

For a new measurement in an isolated checkout, run all [reproduction cells](replay.md) in a fresh scratch directory first. Preserve the existing evidence separately. Copy only the final JSON and CSV files from `/tmp/oro-f4-v1/v88-review/out` into an empty study output directory. Add `--write` after the Python stdin dash only when deliberately creating its manifest. Timing and local peer data may change. Inspect discrepancies before accepting a new record.

```bash
python3 -IB - <<'VERIFY88'
import sys,json,re,subprocess,csv,hashlib,ast
from pathlib import Path
from statistics import median
from collections import Counter
import tempfile
assert __debug__
study88=Path('forks/fork_4/analysis/v88-plan')
z=study88/'out'
def h(b):return hashlib.sha256(b).hexdigest()
raw=(study88/'replay.md').read_bytes()
cells88=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",raw.decode(),re.M|re.S))
jobs88=re.search(r"^jobs='(.*?)'.split",raw.decode(),re.M)[1].split()
assert len(set(jobs88))==len(jobs88)==54 and set(cells88)==set(jobs88)|{'common'}
for k,s in cells88.items():compile(s,k,'exec')
env={}
exec(cells88['common'].replace('out.mkdir(parents=True,exist_ok=True)',''),env)
def get(k):return json.loads((z/(k+'.json')).read_bytes())
def rows(k):
    with (z/(k+'.csv')).open()as f:return list(csv.DictReader(f))
root=env['root']
source,dist,freeze=(env[k]for k in ('source','dist','freeze'))
for f,rev in [(root/'agent_v87.json',freeze),(root/'dist/gate-v87.json',freeze),(env['lab']/'out/verified.json',dist)]:
    assert f.read_bytes()==subprocess.check_output(['git','show',rev+':'+str(f)])
proof=env['get'](env['lab']/'out/verified.json')
for k,x in proof['evidence'].items():assert h((env['lab']/'out'/k).read_bytes())==x,k
for k,x in proof['recipes'].items():assert h((env['lab']/k).read_bytes())==x,k
assert proof['identity']==dict(bytes=899995,sha256=h(env['base'])) and proof['source']==source
assert env['get'](root/'dist/gate-v87.json')['ok']
with tempfile.TemporaryDirectory()as scratch:
    tmp=Path(scratch)
    for k in ('search','tables'):
        st={'print':lambda *a,**kw:None}
        exec(cells88['common'].replace("out=work/'out'",'out=Path('+repr(str(tmp))+')'),st)
        if k=='tables':
            st['get']=lambda p:json.loads((z/p.name).read_bytes())
        exec(cells88[k],st)
    for name in ['coverage.csv','strata.csv','visits.csv','search.json']:
        assert (tmp/name).read_bytes()==(z/name).read_bytes(),name
search=get('search')
pin='bcfbd3d0d97e4c927a19e2e50fe6cfc3ab19eec9c790b1d7c08c9c1b4ca482bd'
candidate=search['arms']['ABUOKZY']
assert candidate==dict(size=899989,usable=10,sha=pin)and search['changed']==['CartGate.grants']
assert search['arms']['TKZ']['size']>=900000 and search['arms']['JKZ']['size']>=900000
scan=get('origin-ABUOKZY')
assert scan['sha256']==pin and scan['bytes']==candidate['size'] and scan['static_checks_pass']
assert scan['team']['comparisons']>=220 and not scan['team']['unique_unexplained_matches']
for name,n in zip('bindings bridges affected critical function-paths item-sites local-sites history resolved visits strata coverage'.split(),[20699,695,108,1596,1441,153,1361,243,695,5734,283,12],strict=True):
    assert len(rows(name))==n,name
graph=get('graph')
assert graph['source']==h(env['base']) and graph['counts']==dict(access=5331,bindings=20699,dispatch=5854,fields=695,functions=1441,observed=1871,observed_calls=1325,receivers=6076)
assert graph['cross']==398 and graph['multiple']==299 and graph['fields_with_uses']==568
assert sum(int(r['resolved_writers'])>1 for r in rows('resolved'))==300
assert len(set(r['variable'] for r in rows('critical')))==56
assert len([r for r in rows('critical') if r['receiver']=='steps'])==56
fn={r['function']:r for r in rows('function-paths')}
assert fn['CartGate.grants']['callers']=='CartGate.message_evidence'and fn['CartGate.message_evidence']['callers']=='Runtime.act'
assert {r['variable']for r in rows('bridges')}=={r['variable']for r in rows('resolved')}
totals={r['panel']:{k:int(v)for k,v in r.items()if k not in ('panel','store','mode')}for r in rows('strata') if r['store']=='all'}
assert len(totals)==22
for row in rows('strata'):assert row['loss']==row['new']=='0'
expected={"active":[162,108,108,72,54,1554,1554,162],
 "attribution":[384,320,368,128,16,2864,3056,384],
 "ceilings":[288,144,288,144,0,1584,1908,288],
 "chosen":[87,75,75,27,12,807,807,87],
 "clashes":[360,252,252,108,99,2499,2499,360],
 "conflicts":[448,272,288,96,112,3168,3232,448],
 "decision":[144,132,132,36,12,1176,1176,144],
 "dialogue":[396,252,360,234,36,2307,2739,396],
 "endpoints":[96,84,84,24,12,754,754,96],
 "handoff":[144,126,126,54,0,1095,1095,144],
 "handover":[576,360,504,216,0,3984,4416,576],
 "listing":[216,90,90,90,126,2088,2088,216],
 "mixed":[432,405,405,207,27,3087,3087,432],
 "notices":[216,198,198,108,18,1494,1494,216],
 "novel":[432,280,280,168,152,4196,4196,432],
 "observers":[198,108,108,72,90,1230,1230,198],
 "permutations":[270,204,204,90,48,2040,2040,270],
 "pressure":[192,96,192,96,0,1056,1464,192],
 "reporting":[261,153,225,153,36,1479,1767,261],
 "speakers":[66,60,60,15,0,498,498,66],
 "stores":[240,180,180,90,27,1858,1858,240],
 "unseen":[126,111,120,36,6,951,960,126]}
assert set(expected)==set(totals)
for name,nums in expected.items():
    assert [totals[name][k]for k in ('n','before','after','supported','wrong','before_calls','after_calls','closed')]==nums,name
for k in 'approval activeclock amounts terms subjects reactivation chosen stores payment listing novel active speakers mixed clashes decision notices observers endpoints permutations handoff actors wider disputes'.split():
    a=get(k)['arms']['ABUOKZY']
    assert not any(a.get(x)for x in ('delta','new','loss','harm','cache_changes')),k
    assert a.get('sha',pin)==pin
for k in 'dialogue reporting handover attribution unseen conflicts pressure ceilings'.split():
    a=get(k)['arms']['ABUOKZY']
    assert not any(a.get(x)for x in ('loss','new','harm')),k
limits=get('ceilings')
for k,r in (limits['base']|limits['arms']['ABUOKZY']['delta']).items():
    assert r['closed'] and r['calls']<=int(k.split('/')[-1]) and r['contacts']==1
meter=get('meter')
assert meter['total']==len(get('dialogue')['base']) and set(meter['changed'])==set(get('dialogue')['arms']['ABUOKZY']['gain'])
for x in meter['changed'].values():
    assert x['prefix']==len(x['before']['stream']) and x['before']['stream']==x['after']['stream'][:x['prefix']]
    assert not x['removed'] and x['delta']==4 and x['added']==dict(tool=3,duty=1)
assert not get('recovery')['changed']
for tag in ('A','B','AB'):
    assert not get('cross')['arms'][tag]['delta']
    assert not get('grammar')['arms'][tag]['delta']
a=get('grammar')['arms']['ABUOKZY']
assert not a['loss']and not a['history']and a['delta']==get('grammar')['arms']['UOKZY']['delta']
assert get('dialogue')['arms']['W']['loss']
assert get('dialogue')['arms']['UOKZY']['delta']==get('dialogue')['arms']['ABUOKZY']['delta']
assert get('aliases')['ABUOKZY']['hash']==pin
extended=get('extended')['arms']
assert extended['ABUOKZY']['n']==extended['ABUOKZY']['right']==810
assert not extended['ABUOKZY']['historical']and not extended['ABUOKZY']['loss']
assert extended['ABTKZ']['right']==618 and extended['ABUOKZY']['sha']==pin
assert extended['U']['delta']==extended['UO']['delta']and extended['UKZ']['delta']==extended['UOKZ']['delta']
assert get('dialogue')['arms']['ABTKZ']['stats']['ok']==351
assert all(search['arms'][t]['size']>=900000 for t in ('ABUKZY','AUOKZY','BUOKZY','UOKZY'))
assert get('listing')['arms']['ABUOKZYX']['size']==900101
flow=get('flow')
assert flow['V']==flow['AB']
for k,r in flow['ABUOKZY'].items():
    f=flow['V'][k]
    assert f['before']==r['before'] and f['observation']==r['observation']
    if f['path']!=r['path']:
        assert f['path']=='BQP' and r['path']=='BQX'
        assert f['after']['authority'] and not r['after']['authority']
        assert f['wire'][:2]==r['wire'][:2]
        assert f['grants'][-1]['prefix']==r['grants'][-1]['prefix']
assert get('renewal')['V']==get('renewal')['ABUOKZY']
payment=get('renewal')
for t,num in [('loose',28),('link',8)]:
    stopped=[k for k,r in payment[t].items()if r['paid_requests']<payment['V'][k]['paid_requests']]
    assert len(stopped)==num and all(not payment[t][k]['closed']for k in stopped)
    if t=='link':assert {k.split('/')[1]for k in stopped}=={'linked','extra'}
for panel,expect in [('disputes',{'C':(48,32),'D':(32,16)}),('picker',{'last':(63,63),'role':(45,18),'meta':(63,0),'ABUOKZY':(18,0)}),('dialogue',{'W':(126,198),'T':(45,0),'J':(27,0),'K':(18,0),'Z':(18,0),'JKZ':(81,0),'ABUOKZY':(108,0)})]:
    for tag,pair in expect.items():
        rec=get(panel)['arms'][tag]
        assert (len(rec['gain']),len(rec['loss']))==pair
d=get('edge')
u=d['arms']['ABUOKZY']
assert len(d['base'])==160 and len(u['delta'])==48 and len(u['opened'])==24 and u['cost']=={'4':36,'7':12}
for key,y in u['delta'].items():
    x=d['base'][key]
    assert x['path']=='BQP' and y['path']==('BQ'if 'noexit'in key else 'BQX')
    assert not d['scenarios'][key.split('/')[1]][0] and x['contacts']==y['contacts']==1
    assert x['wire'][:2]==y['wire'][:2] and x['stream']==y['stream'][:len(x['stream'])]
assert len(get('grammar')['arms']['W']['loss'])==1328 and len(a['gain'])==444 and a['right']==2692
assert sum(int(r['gain'])for r in rows('visits'))==637
for k,a in get('cost').items():
    assert all(len(s)==12 for s in a['ns'].values())
    assert a['delta']==median(a['ns']['ABUOKZY'])-median(a['ns']['V'])<20000000
assert get('ledger')['V']['digest']==get('ledger')['ABUOKZY']['digest'] and get('ledger')['ABUOKZY']['n']==8448
assert get('subjects')['arms']['ABUOKZY']['n']==780
assert get('amounts')['arms']['ABUOKZY']['n']==576
p=get('active-payment')['ABUOKZY']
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
assert len(evidence)==69,len(evidence)
result=dict(freezerev=freeze,source=source,dist=dist,control=proof['identity'],build=h((env['lab']/'out/verified.json').read_bytes()),trial='ABUOKZY',candidate=candidate,recipe=h(raw),jobs=jobs88,coverage=totals,paid=False,submitted=False,release='hold',evidence=evidence)
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
assert get('verified')==result
print(len(jobs88),len(evidence),result['trial'],candidate)
VERIFY88
```

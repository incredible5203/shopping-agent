# Verify the v91 review and the v92 decision

Run this read-only check at the private ORO Git root with the archived v91 working pair and Git history available. It reconstructs the disposable trials from the [recipe](replay.md), validates the physical control, compares each retained result against the checked report, joins every graded visit and checks the published digests. The additional argument `--write` after the stdin dash is reserved for first recording the manifest. The ordinary command below never replaces it. Replaying all panels requires the matching fixtures and local peer inventory. Process CPU times and future peer lists can differ.

```bash
python3 -IB - <<'VERIFY92'
from pathlib import Path
import ast,sys,json,hashlib,subprocess,re,csv
from collections import Counter
assert sys.flags.isolated and sys.flags.dont_write_bytecode and __debug__
root=Path('forks/fork_4')
p=root/'analysis/v92-plan'
out=p/'out'
def sha(blob):return hashlib.sha256(blob).hexdigest()
def get(path):return json.loads(path.read_bytes())
def read(k):return get(out/(k+'.json'))
def table(k):return list(csv.DictReader((out/(k+'.csv')).open()))
def git(rev,path):return subprocess.check_output(['git','show',rev+':'+str(path)])
source='8fae259628ed99d40966738e41b79ad1314f4587'
built='f84cb586f5082e8810fc6cd53afc55368c5157c8'
archive='0d50048349a517c3d0e243ccdd4b5eec06199e8a'
base=(root/'agent_v91.py').read_bytes()
for rev,name in ((source,'agent.py'),(built,'dist/agent.py'),(archive,'agent_v91.py')):
    assert base==(root/name).read_bytes()==git(rev,root/name)
for name in ('agent_v91.json','dist/gate-v91.json'):
    assert (root/name).read_bytes()==git(archive,root/name)
h=sha(base)
assert h=='84eeef5755cd87972a2c1ba1f424ada7adef35af897fa6148594ba2853a75387' and len(base)==899924
record=get(root/'agent_v91.json')
assert record['build_commit']==built and record['artifact']==dict(bytes=len(base),sha256=h)
assert not record['paid_evaluations'] and not record['submissions']
lab=root/'analysis/v91-build/out'
manifest=get(lab/'verified.json')
assert git(built,lab/'verified.json')==(lab/'verified.json').read_bytes()
for k,x in manifest['evidence'].items():assert sha((lab/k).read_bytes())==x,k
for k,x in manifest['recipes'].items():assert sha((lab.parent/k).read_bytes())==x,k
assert get(lab/'gate.json')==get(root/'dist/gate-v91.json') and get(lab/'gate.json')['compared']==535
doc=(p/'replay.md').read_bytes()
stages92=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc.decode(),re.M|re.S))
assert len(stages92)==24
for k,b in stages92.items():ast.parse(b,filename=k)
env={}
exec(stages92['common'],env)
exec(stages92['construction'],env)
arms=read('search')['arms']
for tag,r in arms.items():
    raw=env['candidate'](tag)
    assert (sha(raw),len(raw),899999-len(raw))==(r['sha'],r['size'],r['usable'])
assert read('locals')==env['compress92'](base,True) and len(read('locals'))==103
assert arms['KMPJ']['size']==899923 and arms['KMPJ']['sha']=='025d8cecc7307f33d67e2f698ecc239661b2722b55d177970c61b098292e7ee4'
assert arms['MPJ']['size']==900309 and arms['KMPJ']['ast']==arms['MPJ']['ast']
assert read('graph')['source']==h and read('graph')['counts']==dict(access=5328,bindings=20719,dispatch=5855,fields=696,functions=1441,observed=1873,observed_calls=1325,receivers=6087)
assert len(table('function-paths'))==1441 and len(table('resolved'))==696 and len(table('links'))==620
assert len(table('critical'))==1704 and len(table('affected'))==108
assert sum(int(x['resolved_writers'])>1 for x in table('resolved'))==300
assert len(table('coverage'))==20 and len(table('strata'))==201
terms=table('terminal')
assert Counter(x['mode']for x in terms)=={'single':537,'group':160}
assert len(table('edit-sites'))==1105 and len(table('edit-callers'))==8
miss=[x for x in terms if x['mode']=='single'and x['verdict']=='false_decline']
assert len(miss)==115 and sum(x['defect']=='attribute'for x in miss)==88
assert Counter(int(x['plan_return'])for x in miss)=={11717:66,11667:18,11652:12,11673:12,11712:4,11729:2,11744:1}
a=read('variants')['arms']
assert [len(a[k]['lost'])for k in ('M','P','MP','MPA','MPT')]==[0,0,0,32,4]
assert len(a['MPF']['extra'])==36 and len(a['MP']['extra'])==12
assert read('paired')['arms']['MPA']['groups']['total']['loss']==24
assert read('simultaneous')['groups']['total']['wrong']==0
for panel,counts in [('factorial',[172,172,100,100,28,172,100,100,28,28]),('joint',[96,96,72,72,48,72,48,48,0,0])]:
    a=read(panel)['arms']
    assert not a['K']['delta'] and a['KMPJ']['delta']==a['MPJ']['delta']
    for k,n in zip('V K KM KP KMP KJ KMJ KPJ KMPJ MPJ'.split(),counts,strict=True):
        assert a[k]['sha']==arms[k]['sha']
        if panel=='joint':
            c=a[k]['groups']['total']
            assert c['wrong']==n and c['closed']==216 and not c['loss']
        else:
            c=a[k]['summary']
            assert c['unsafe']==n and c['supported']==136 and not a[k]['lost']
a=read('factorial')['arms']['KMPJ']
assert {k:r['unsafe']for k,r in a['groups'].items()if r['unsafe']}==dict(both_first=8,long=4,pre=8,tail=8)
assert len(a['opened'])==8 and all(k.endswith('/no_exit')for k in a['opened'])
assert read('changes')['arms']['MPJ']['groups']==read('corrections')['arms']['KMPJ']['groups']
assert read('recheck')['KMPJ']['n']==824 and len(read('recheck')['KMPJ']['delta'])==12
assert read('recovery')['KMPJ']['n']==184 and read('recovery')['KMPJ']['digest']==get(lab/'layer-check.json')['source']['digest']
from statistics import median
samples=read('parser-cost')
assert len(samples)==12
for k,t in samples.items():
    assert len(t['ns']['KMPJ'])==len(t['ns']['V'])==12
    assert t['delta']==median(t['ns']['KMPJ'])-median(t['ns']['V'])<20000000
    if k.startswith('pair/'):assert t['verdicts']['KMPJ']==['A',dict(seller='River',pack_size=3)]
    if k.startswith(('withdrawn/','none/')):assert not any(t['verdicts'].values())
totals={'factorial':[460,136,84,172,28,452,3024,3736,432,260],'joint':[216,72,0,96,0,216,1512,1944,168,72],'corrections':[192,48,48,84,0,192,1212,1872,180,48],'later':[264,144,24,96,0,264,1584,2136,264,144]}
visits=table('visits')
assert len(visits)==1132
for k,expected in totals.items():
    group=next(r for r in table('strata')if r['panel']==k and r['axis']=='all')
    fields='n support unresolved unsafe0 unsafe1 closed calls0 calls1 contacts0 contacts1'.split()
    assert [int(group[n])for n in fields]==expected
    result=read(k)
    assert result['arms']['KMPJ']['sha']==arms['KMPJ']['sha']
    final=result['base']|result['arms']['KMPJ']['delta']
    rows=[r for r in visits if r['panel']==k]
    assert {t['case']for t in rows}==set(final)
    assert [sum(int(r[n])for r in rows)for n in fields]==expected
    for t in rows:
        key=t['case']
        left,right=result['base'][key],final[key]
        assert t['control']==env['digest'](left) and t['trial']==env['digest'](right)
        assert left['wire'][0]==right['wire'][0] and left['stream'][:3]==right['stream'][:3]
        assert right['contacts']<=left['contacts']<=1 and ('P'not in right['path']or 'P'in left['path'])
        if t['label']=='support':assert 'P'in right['path']and right['closed']
        if not right['closed']:assert t['mode']=='no_exit' and k=='factorial'
prior=root/'analysis/v91-plan/out'
meta=get(prior/'verified.json')
physical=get(lab/'properties.json')['source']['observed']
for label,cases in [('MP',read('comparisons')|read('continued')),('KMPJ',read('selected'))]:
    assert len(cases)==26 and sum(map(len,cases.values()))==29
    z=read('origin-'+label)
    assert z['sha256']==arms[label]['sha'] and z['static_checks_pass'] and not z['team']['unique_unexplained_matches']
    assert cases['scan']['origin-KSP.json']==sha((out/('origin-'+label+'.json')).read_bytes())
    for job,items in cases.items():
        if job=='scan':continue
        for file,x in items.items():
            src=(prior/file).read_bytes()
            assert sha(src)==meta['evidence'][file]
            def identify(pin,size):
                text=src.replace(meta['candidate']['sha'].encode(),pin.encode())
                return sha(re.sub(rb'("(?:size|bytes)": )899998(?=[,\n}])',lambda m:m[1]+str(size).encode(),text))
            assert identify(h,len(base))==physical[file],file
            assert identify(arms[label]['sha'],arms[label]['size'])==x,file
proof=dict(control=record['artifact'],source=source,build=built,archive=archive,recipe=sha(doc),trial='KMPJ',candidate=arms['KMPJ'],jobs=sorted(set(stages92)-set('common construction shops both pairs change retained'.split())),release='hold',submitted=False,paid=False,evidence={f.name:sha(f.read_bytes())for f in sorted(out.iterdir())if f.name!='verified.json'})
if sys.argv[1:]==['--write']:(out/'verified.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n')
assert read('verified')==proof
print('v91',h,len(base),'v92 trial',arms['KMPJ']['sha'],arms['KMPJ']['size'],len(proof['evidence']))
VERIFY92
```

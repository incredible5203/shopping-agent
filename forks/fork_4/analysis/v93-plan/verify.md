# Verify the v93 decision

At the private Git root run the following read-only check on a v92 checkout. It reconstructs the disposable candidates, checks the frozen control and all review digests, joins results to individual visits and verifies the rejected alternatives. The optional --write argument following the Python stdin dash records the manifest on the initial run only.

```bash
python3 -IB - <<'VERIFY93'
from pathlib import Path
import ast,sys,json,hashlib,subprocess,re,csv
from collections import Counter
assert sys.flags.isolated and sys.flags.dont_write_bytecode and __debug__
root=Path('forks/fork_4')
p=root/'analysis/v93-plan'
out=p/'out'
def sha(blob):return hashlib.sha256(blob).hexdigest()
def get(path):return json.loads(path.read_bytes())
def read(k):return get(out/(k+'.json'))
def table(k):return list(csv.DictReader((out/(k+'.csv')).open()))
def git(rev,path):return subprocess.check_output(['git','show',rev+':'+str(path)])
source='65a687821e730d424d218489f703a068e28ffd43'
built='976d70b92a0d7e8da88a385a05802269b955d972'
archive='fd20daf5d633f243978f0524827ddcaff0cb3073'
base=(root/'agent_v92.py').read_bytes()
for rev,name in ((source,'agent.py'),(built,'dist/agent.py'),(archive,'agent_v92.py')):
    assert base==(root/name).read_bytes()==git(rev,root/name)
for name in ('agent_v92.json','dist/gate-v92.json'):
    assert (root/name).read_bytes()==git(archive,root/name)
h=sha(base)
assert h=='ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121' and len(base)==899992
record=get(root/'agent_v92.json')
assert record['build_commit']==built and record['artifact']==dict(bytes=len(base),sha256=h)
assert not record['paid_evaluations'] and not record['submissions']
lab=root/'analysis/v92-build/out'
manifest=get(lab/'verified.json')
assert git(built,lab/'verified.json')==(lab/'verified.json').read_bytes()
for k,x in manifest['evidence'].items():assert sha((lab/k).read_bytes())==x,k
for k,x in manifest['recipes'].items():assert sha((lab.parent/k).read_bytes())==x,k
assert get(lab/'gate.json')==get(root/'dist/gate-v92.json') and get(lab/'gate.json')['compared']>=536
doc=(p/'replay.md').read_bytes()
stages93=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc.decode(),re.M|re.S))
assert len(stages93)==20
for k,b in stages93.items():ast.parse(b,filename=k)
env={}
exec(stages93['common'],env)
exec(stages93['construction'],env)
assert read('search')['changed']==['CartLines.basket_effect','Runtime.act']
arms=read('search')['arms']
assert len(arms)==12
for tag,r in arms.items():
    raw=env['candidate93'](tag)
    assert (sha(raw),len(raw),899999-len(raw))==(r['sha'],r['size'],r['usable'])
    middle=raw[raw.index(b'  def basket_effect('):raw.index(b'  def basket_owners(')]
    assert r['ast']==sha(ast.dump(ast.parse('class Holder:\n'+middle.decode())).encode())
assert read('locals')==env['compress93'](base,True) and len(read('locals'))==33
pin=arms['KSO']['sha']
assert pin=='f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d' and arms['KSO']['size']==899917 and arms['KSO']['usable']==82
assert arms['KSO']['ast']==arms['SO']['ast']and arms['SO']['size']==900129
assert read('graph')['source']==h and read('graph')['counts']==dict(access=5328,bindings=20735,dispatch=5855,fields=696,functions=1441,observed=1873,observed_calls=1325,receivers=6094)
assert len(table('function-paths'))==1441 and len(table('resolved'))==696
assert sum(int(x['resolved_writers'])>1 for x in table('resolved'))==300
assert len(table('critical'))==1827 and len(table('affected'))==116 and len(table('links'))==687
assert len(set(x['method']for x in table('links')))==409 and len(set(x['variable']for x in table('links')))==32
assert len(table('coverage'))==22 and len(table('strata'))==892
assert len(table('role-alias'))==44
assert [int(r['line'])for r in table('role-alias')if r['kind']=='write']==[16340,16342]
roles=read('role-tests')
assert roles['V']==roles['KSO']and len(roles['V'])==8 and sum(bool(r['seen'])for r in roles['V'])==1
owners={r['variable']:r for r in table('resolved')}
assert 'HrCore.hr_carry_views'in owners['Heron.roles']['writes'].split('|')
assert owners['Heron.step_rows']['verified_alias']=='2270' and owners['Heron.roles']['verified_alias']=='16340|16342'
assert len(table('resolved-grants'))==27 and len(table('resolved-charges'))==22
terms=table('terminal')
assert Counter(x['mode']for x in terms)=={'single':537,'group':160}
assert len(table('edit-sites'))==1105 and len(table('edit-callers'))==8
miss=[x for x in terms if x['mode']=='single'and x['verdict']=='false_decline']
assert len(miss)==115 and sum(x['defect']=='attribute'for x in miss)==88
assert Counter(int(x['plan_return'])for x in miss)=={11729:66,11679:18,11664:12,11685:12,11724:4,11741:2,11756:1}
assert len(table('visits'))==2080
visits={(r['panel'],r['case']):r for r in table('visits')}
assert len(visits)==2080
totals={(r['panel'],r['tag']):r for r in table('strata')if r['axis']=='all'}
for panel,n,wrong,after,extra in (('prefix',224,128,0,0),('full',1136,224,96,0),('independent',720,336,48,24)):
    data=read(panel)
    result=data['arms']['KSO']
    assert len(data['base'])==n and result['sha']==pin
    d=totals[panel,'KSO']
    assert [int(d[k])for k in ('unsafe0','unsafe1','opened','loss','neworders','regressed')]==[wrong,after,extra,0,0,0]
    for tag,a in data['arms'].items():
        assert env['digest'](data['base']|a['delta'])==a['digest']
    for k,b in data['base'].items():
        a=result['delta'].get(k,b)
        r=visits[panel,k]
        assert r['baseline']==env['digest'](b)and r['trial']==env['digest'](a)
        assert r['before']==b['path']and r['after']==a['path']
        assert a['contacts']<=b['contacts']and ('P'not in a['path']or 'P'in b['path'])
        if r['label']=='support'and 'P'in b['path']:assert 'P'in a['path']
        if b['closed']and not a['closed']:assert k.endswith('-noexit')
        if a!=b:
            first=next(i for i,e in enumerate(b['wire'])if e['code']=='B')
            assert a['wire'][:first+1]==b['wire'][:first+1]and a['stream'][:3]==b['stream'][:3]
prefix=read('prefix')['arms']
for tag in ('V','S','O','SO'):assert prefix[tag]['digest']==prefix['K'+tag.replace('V','')]['digest']
assert read('full')['arms']['KSO']['delta']==prefix['KSO']['delta']
a=read('state')
assert len(a['base'])==264
for tag,r in a['arms'].items():assert r['digest']==env['digest'](a['base']|r['delta'])
assert len(a['arms']['KSO']['delta'])==48
assert all(v[-1]['unclear']and len(v[-1]['hold'][1])==2 for v in a['arms']['KSO']['delta'].values())
assert a['arms']['B']['delta']['0/seller/rewrite'][-1]['hold'] is None
assert len(read('schedule'))==8
for pair in read('schedule').values():
    a,b=pair['left'],pair['right']
    assert dict(a,stream=b['stream'])==b and a['stream'][:2]==b['stream'][:2][::-1] and a['stream'][2:]==b['stream'][2:]
scope=read('scope')['arms']
assert [len(scope[k]['lost'])for k in ('V','A','D','DA')]==[0,24,0,48]
assert [len(scope[k]['wrong'])for k in ('V','A','D','DA')]==[56,32,48,0]
assert scope['D']['sha']==pin
from statistics import median
assert len(read('gate-cost'))==28
for k,r in read('gate-cost').items():
    assert r['delta']==median(r['ns']['KSO'])-median(r['ns']['V'])<20000000
for k,r in get(lab/'decision.json')['source'].items():assert read('prior')[k]==dict(r,sha=pin)
assert read('currency')==dict(count=88,digest=get(lab/'currency.json')['source']['digest'])
assert read('shelves')==dict(count=128,digest=get(lab/'shelves.json')['source'])
for key in ('fee-retest','settlement-retest','repeat-retained'):
    assert all(v==read('retained')[k]for k,v in read(key).items())
prior=root/'analysis/v91-plan/out'
meta=get(prior/'verified.json')
physical=get(lab/'properties.json')['source']['observed']
for label,cases in [('KSO',read('retained'))]:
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
proof=dict(control=record['artifact'],source=source,build=built,archive=archive,recipe=sha(doc),trial='KSO',candidate=arms['KSO'],jobs=sorted(set(stages93)-{'common','construction','panels'}),release='hold',submitted=False,paid=False,evidence={f.name:sha(f.read_bytes())for f in sorted(out.iterdir())if f.name!='verified.json'})
if sys.argv[1:]==['--write']:(out/'verified.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n')
assert read('verified')==proof
print('v92',h,len(base),'v93 trial',arms['KSO']['sha'],arms['KSO']['size'],len(proof['evidence']))
VERIFY93
```

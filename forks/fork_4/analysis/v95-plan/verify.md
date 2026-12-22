# Verify the v94 review and v95 decision

Run from the private ORO Git root with the archived pair checked out. The following verifies identities, candidate construction, evidence hashes, controlled failures, resource counts and all retained result sets. It never writes in its printed form. During the original study only, copy the verified results from the dedicated scratch out directory, then add --write after the dash once to create the manifest. See [the replay](replay.md) for regeneration. Peer composition and timing depend on the machine and checkout.

```bash
python3 -IB - <<'VERIFY95'
from pathlib import Path
import sys,hashlib,subprocess,re,json,csv
from collections import Counter
from statistics import median
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
p=root/'analysis/v95-plan'
out=p/'out'
def get(n):return json.loads((out/(n+'.json')).read_bytes())
def rows(n):
    with (out/(n+'.csv')).open()as f:return list(csv.DictReader(f))
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(r):return sha(json.dumps(r,sort_keys=True,default=sorted,separators=(',',':')).encode())
def git(rev,path):return subprocess.check_output(['git','show',rev+':'+str(path)])
source='6914ec8d568617b4c0b8932cd48e4a01ea272c8d'
build='8a8111f741185d055ee9310079f664759dab5da4'
archive='3ac2223566a6057f211d1305d06586f794230d3a'
raw=(root/'agent_v94.py').read_bytes()
assert len(raw)==899923 and sha(raw)=='22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da' and raw.decode().encode()==raw
for name,rev in [('agent.py',source),('dist/agent.py',build),('agent_v94.py',archive)]:assert raw==(root/name).read_bytes()==git(rev,root/name)
for name in ('agent_v94.json','dist/gate-v94.json'):assert (root/name).read_bytes()==git(archive,root/name)
record=json.loads((root/'agent_v94.json').read_bytes())
assert record['build_commit']==build and record['version']==94 and not record['paid_evaluations']and not record['submissions']
lab=root/'analysis/v94-build'
built=json.loads(git(build,lab/'out/verified.json'))
assert built==json.loads((lab/'out/verified.json').read_bytes())and built['identity']==record['artifact']
for name,h in built['evidence'].items():assert sha((lab/'out'/name).read_bytes())==h,name
for name,h in built['recipes'].items():assert sha((lab/name).read_bytes())==h,name
doc=(p/'replay.md').read_bytes()
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc.decode(),re.M|re.S))
assert set(cells)==set('cover syntax arms exercises full independent four novel fresh prior protect guards stall stall2 map terminal lineage trace exits authority finality tables common'.split())
for key,body in cells.items():compile(body,key,'exec')
from functools import lru_cache
def one(s,a,b):
    assert s.count(a)==1
    return s.replace(a,b)
v94=raw
exec('@lru_cache(None)'+cells['common'].split('@lru_cache(None)',1)[1])
book=get('candidates')
for t,entry in book.items():
    data=propose95(t)
    assert sha(data)==entry['sha'] and len(data)==entry['size'] and 899999-len(data)==entry['usable']
assert (book['KB']['size'],book['KB']['sha'])==(899998,'2c664b6ae38213ac767b3dcca3972e48d9cc757f60d3afaace544347027d2ccf')
assert book['B']['size']==900032 and book['K']['size']==899889
o=get('origin-KB')
assert o['static_checks_pass'] and o['sha256']==book['KB']['sha']and not o['team']['unique_unexplained_matches']
assert get('grammar')['results']==dict(tested=44800,different=4340,hold=1340,lost=0)
assert len(get('timing'))==36
for item in get('timing').values():
    assert item['delta']==median(item['ns']['KB'])-median(item['ns']['V'])<20000000
assert len(get('retained'))==12 and all(get('retained').values())
for group,files in get('retained').items():
    for name,value in files.items():
        old=json.loads((lab/'out/properties.json').read_bytes())['source']['observed'][name]
        assert value==old or sha((out.parent/'../v91-plan/out'/name).read_bytes().replace(b'37d3d8473e75de9c72517577c1c17a2424e1170507bae643c29136e3719a73ff',book['KB']['sha'].encode()))==value
assert len(rows('function-paths'))==1441 and len(rows('resolved'))==696 and len(rows('role-alias'))==44
assert len(rows('joined'))==703 and len(rows('terminal'))==697 and len(rows('edit-sites'))==1105
assert sum(t['has_terminal']=='False'for t in rows('joined'))==6
for mode,n in [('single',115),('group',109)]:
    missed=[t for t in rows('joined') if t['verdict']=='false_decline'and t['mode']==mode]
    assert len(missed)==n and sum(r['reason']=='11730' for r in missed)==66
assert len(rows('next-guard'))==132
for mode in ('single','group'):
    d=[x for x in rows('next-guard') if x['mode']==mode]
    assert len(d)==66 and all(r['first']=='11730' and r['next_guard']=='11742'for r in d)
    assert Counter((r['absent'],r['already'],r['valid_edit'],r['verified'])for r in d)=={('True','False','True','True'):63,('False','True','False','False'):3}
    assert sum(r['approval']=='True'for r in d)==20
assert len(rows('coverage'))==9 and len(rows('decisions'))>1000
assert all(x==dict(added=[],removed=[])for x in get('differences').values())
assert get('controls')['active-payment']['stats']['unsupported']==153
assert get('controls')['conflicts']['stats']['wrong']==112
assert get('controls')['picker']['stats']['wrong']==27 and get('controls')['settlement']['stats']['miss']==40
for panel in ('arms','exercises'):
    x=get(panel)
    arms=x['arms']if panel=='arms'else {'KB':x['trial']}
    for t,arm in arms.items():
        assert digest(x['base']|arm['delta'])==arm['digest']
        for k,r in arm['delta'].items():
            a=x['base'][k]
            pos=next(i for i,e in enumerate(r['wire']) if e['code']=='B')
            assert r['wire'][:pos+1]==a['wire'][:pos+1]and a['issued'][:3]==r['issued'][:3]
            assert 'P'not in r['path']or 'P'in a['path']
            assert r['contacts']<=a['contacts']
    if panel=='arms':
        assert not arms['K']['delta']and len(x['base'])==152
        assert [(arms[t]['stats']['unsafe'],arms[t]['stats']['miss'])for t in ('V','K','KB','KW','KA')]==[(72,0),(72,0),(16,0),(8,16),(0,32)]
    else:
        assert len(x['base'])==632 and len(x['trial']['delta'])==304
        assert x['control']==dict(n=632,support=160,miss=0,unsafe=364,repair=0,uncertain=32,calls=4460,messages=572,unfinished=8)
        assert arms['KB']['stats']==dict(n=632,support=160,miss=0,unsafe=92,repair=24,uncertain=32,calls=5548,messages=308,unfinished=16)
        opened=[k for k,r in arms['KB']['delta'].items()if x['base'][k]['closed']and not r['closed']]
        assert len(opened)==8 and all(k.endswith('/single/no_exit')for k in opened)
        for tag,arrivals in x['arrivals'].items():
            assert len(arrivals)==28
            for key,order in arrivals.items():
                ref=(x['base'] if tag=='V'else x['base']|x['trial']['delta'])[key]['stream']
                assert order==ref[:2][::-1]+ref[2:]
assert len(rows('visits'))==2024
for k,n,loss in [('full',1136,24),('new',624,24),('novel',800,16)]:
    q=get(k)
    assert q['before']['n']==n and len(q['delta'])==loss and q['after']['calls']-q['before']['calls']==4*loss
    assert all(r['closed'] and 'P'not in r['path']for r in q['delta'].values())
assert get('independent')['result']['n']==720 and get('fresh')['result']['n']==416
assert len(get('prior'))==6 and sum(g['n']for g in get('prior').values())==2140
assert len(rows('prior-changes'))==24 and not get('protect')['delta']and get('edge')['n']==240
assert not get('stall')['KBD']['lost'] and len(get('stall-before')['KBD']['lost'])==36
assert get('stall-before')['KBD']['stats']['repair']==4
assert len(get('authority')['base'])==176 and digest(get('authority')['base'])==get('authority')['digest']
assert len(get('exits')['base'])==192 and digest(get('exits')['base']|get('exits')['delta'])==get('exits')['trial']
assert len(get('branch-visits')['KB'])==len(get('branch-visits')['V'])==48
assert len(rows('branch-log'))==7322
assert len(get('exits')['opened'])==24 and all(k.endswith('/no_exit')for k in get('exits')['opened'])
assert get('exits')['control']['conflict']==64 and get('exits')['after']['conflict']==0
assert len(get('finality')['base'])==224 and digest(get('finality')['base'])==get('finality')['digest']
assert Counter(t['path'] for t in get('finality')['base'].values())=={'BQP':12,'BQPP':184,'BQPX':28}
assert sum(int(t['repeat'])for t in rows('authority'))==56
assert len(rows('stall'))==len(rows('stall-before'))==160
assert Counter((x['mode'],x['verdict']) for x in rows('joined'))=={
    ('single','correct_order'):331,('single','correct_decline'):88,('single','false_decline'):115,('single','unfinished'):6,
    ('group','correct_order'):48,('group','false_decline'):109,('group','unfinished'):6}
assert sum(int(x['resolved_writers'])>1 for x in rows('resolved'))==300
assert (len(rows('decisions')),len({x['method']for x in rows('decisions')}),len({x['field']for x in rows('decisions')}))==(1616,689,63)
loss=[x for x in rows('terminal')if x['mode']=='single'and x['verdict']=='false_decline']
assert Counter(x['plan_return']for x in loss)=={'11730':66,'11680':18,'11686':12,'11665':12,'11725':4,'11742':2,'11757':1}
assert all(x['visible']=='all_visible'for x in loss)and sum(x['optimal_with_facts']!=x['lines']for x in loss)==6
assert [sum(int(x[k])>0 for x in loss)for k in ('bad_adds','bad_held','positive_observed','missing_observation','missing_need')]==[92,88,25,65,4]
for mode in ('single','group'):
    batch=[r for r in rows('next-guard')if r['mode']==mode]
    assert Counter((r['remove'],r['add'])for r in batch)=={('1','1'):65,('2','2'):1}
    assert all(r['options']==r['stale']=='False'and r['resize']=='0'for r in batch)
    assert all(json.loads(r['arguments'])['verb_type']=='discard'and json.loads(r['response'])['qty']==0 for r in batch if r['already']=='True')
x=get('exits')
assert x['after']==dict(n=192,calls=1656,conflict=0,messages=64,miss=24,repair=16,support=48,unfinished=32,unknown=0)
assert x['control']==dict(n=192,calls=1408,conflict=64,messages=112,miss=24,repair=0,support=48,unfinished=8,unknown=0)
assert Counter(k.split('/')[2]for k in x['opened'])==dict(omit=8,invalid=8,half=8)
assert all('P'in x['base'][k]['path'] and 'P'not in x['delta'][k]['path']and x['delta'][k]['events'][-1]['after']['hold']for k in x['opened'])
for k,row in get('finality')['base'].items():
    form=k.split('/')[1]
    assert any(e['method']=='payment_recorded'for e in row['events'])==(form=='bare')
    assert row['path'].startswith('BQP') and row['messages']==1
assert sum(int(x['checked'])for x in rows('finality'))==32
sends={x['form']:int(x['sends'])for x in rows('authority')}
assert all(sends[k]==8 for k in ('yes','paraphrase','sender','current_reverse','quote','nested'))
assert all(sends[k]==0 for k in ('cancel','sender_reverse','current','qualified'))
proof=dict(source=source,build=build,archive=archive,control=record['artifact'],selected='KB',candidate=book['KB'],release='hold',paid=False,submitted=False,recipe=sha(doc),evidence={f.name:sha(f.read_bytes())for f in sorted(out.iterdir())if f.name!='verified.json'})
if sys.argv[1:]==['--write']:(out/'verified.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n')
assert get('verified')==proof
print('verified',proof['control'],proof['candidate'],len(proof['evidence']))
VERIFY95
```

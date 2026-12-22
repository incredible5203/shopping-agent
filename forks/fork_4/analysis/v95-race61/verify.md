# Offline integrity and outcome checks

Run the following command at the private ORO Git root with Python 3.12. It compiles each expanded [job](replay.md), reconstructs temporary candidates, checks the frozen source, historical references, guard receipts, comparisons by visit and the [evidence manifest](out/verified.json). The manifest records serialized files. A clean replay also needs the workbook and cache described in the recipe. No model or store credentials are needed.

```bash
python3 -IB - <<'VERIFY61'
from pathlib import Path
import re, subprocess, sys, hashlib
book=Path('forks/fork_4/analysis/v95-race61/replay.md').read_text()
chunks=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",book,re.S|re.M))
jobs='coverage ledger graph orig catalog struct measure profile matrix guards oldpanels full gscan gfull future gchecks hscan hfull hfuture hchecks jscan jfull jfuture jchecks jbudget owners fscan ffull ffuture fchecks fbudget fmatrix afcheck challenge afbudget typed odd scope trace wide oscan oline omatrix ocheck obudget owire ostress pscan pline pomatrix pcheck pbudget pwire pstress pstore zscan zline zmatrix zcheck zbudget zwire zstress zstore depgraph cache dialog aliases aliasfix itemflow cost overlay inventory'.split()
def program(key):
    body=re.sub(r'^# shared (\w+)$',lambda m:chunks[m[1]],chunks[key],flags=re.M)
    return (chunks['common']+'\n'+body+'\n').encode()
import csv, json, io, lzma, ast
from collections import Counter
env={}
exec(chunks['common'],env)
F=env['F']; A=env['A']; O=A/'out'; git=env['git']; digest=env['digest']
assert len(jobs)==72 and len(set(jobs))==len(jobs)
for name in jobs:compile(program(name),name,'exec')
for k in 'proposal gate exact fields nested ownership orderproof agreement cachebase'.split():exec(chunks[k],env)
assert env['src']==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
for p in ['agent_v94.json','dist/gate-v94.json']:
    assert git(env['frozen'],F/p)==(F/p).read_bytes()
assert (F/'update-plan-agent-v95-before-race61-2026-12-22.md').read_bytes()==git(env['prior'],F/'update-plan-agent-v95-2026-12-22.md')
for p in env['E'].iterdir():
    if p.is_file():assert git(env['rev'],p)==p.read_bytes()
def get(n):return json.loads((O/(n+'.json')).read_bytes())
def rows(n):
    p=O/(n+'.csv')
    with (p.open('rt',newline='') if p.is_file()else lzma.open(str(p)+'.xz','rt',newline=''))as f:yield from csv.DictReader(f)
def counts(n):return sum(1 for _ in rows(n))
for k,v in get('inventory')['pins'].items():assert digest(Path(k).read_bytes())==v
for label,make,file in [('AF','finaltrial','final'),('ARQF','finaltrial','final'),('O','identity','owner'),('P','proved','pair'),('Z','coherent','coherent')]:
    b=env[make](label);pin=get(file+'-sizes')[label];peer=get('peer-'+label)
    assert len(b)==pin['bytes']<900000 and digest(b)==pin['sha256']==peer['sha256']
    assert peer['static_checks_pass'] and peer['team']['comparisons']==229 and not peer['team']['unique_unexplained_matches']
    assert len(get('retained-'+label))==12
assert digest(b)=='e3179b4170881e3ca7807e1e82e3154f91f9461dcc8390ff47d336b9e10d8603'
assert digest(env['revision'](b,'F'))=='b2887a80f29dde7454da65c4cc62151f866b19ec009648d88772faa4909f4964'
inv=get('inventory')
assert ast.dump(ast.parse('\n'.join(x for i,x in enumerate(b.decode().splitlines(),1)if i not in inv['inserted'])))==ast.dump(ast.parse(env['src']))
for k,n,m in [('scopes',2354,2359),('symbols',31990,32046),('sites',110831,111057)]:
    assert counts('all-'+k)==n and counts('trial-'+k)==m
    old=set();new=set()
    for a in rows('compare-'+k):
        if a['old']:old.add(int(a['old']))
        new.add(int(a['new']))
    assert old==set(range(1,n+1))and new==set(range(1,m+1))
for k,n in dict(episodes=360,turns=627,chains=24,functions=104,state=1170,locals=1709,crosswalk=149,cache=840,upstream=424,reading=36,interpreted=320,attribution=54,aliases=76,measurements=101,formats=2880).items():assert counts(k)==n,(k,counts(k))
for k,n in dict(methods=248,state=97,sites=2281,locals=3701).items():assert counts('dependency-'+k)==n
assert counts('added-sites')==226 and counts('item-sites')==405
assert Counter(x['agent']for x in rows('needs') if x['calls'])==dict(train110=42,kite83=19,fork4v94=19)
assert sum(x['same83']=='True' for x in rows('dependency-methods'))==245
assert sum(x['same_name']=='True' for x in rows('crosswalk'))==107
k=get('public')['K']
assert k['q']==283 and k['result']['process_requirement_missed/placed_order']==62
assert sum(r['specific']=='True'for r in rows('episodes') if r['run'].startswith('K'))==27
assert k['first']['bundle/split']==60 and k['first']['bundle/unclear']==89
assert get('catalog')['V']['missing']==8 and get('catalog')['D']['detected']==1921
assert all(x['grade']=='correct'for x in rows('measurements'))
assert Counter(x['base']for x in rows('measurements')if x['source']=='initial')==dict(wrong=15,abstain=11,correct=12,overclaim=10)
for k,n in [('V',60),('K',37),('H',48),('KH',0),('KHD',0),('I',0),('F',0)]:
    r=[a for a in rows('cache')if a['tag']==k and a['case']!='direct']
    assert len(r)==112 and sum(bool(a['mismatch'])for a in r)==n
for tag,n in [('V',198),('A',204),('R',222),('Q',222),('RQ',270),('ARQ',276),('S',158)]:
    r=[x for x in rows('proposal-summary')if x['tag']==tag]
    assert [sum(int(a[k])for a in r)for k in ('n','scored','done')]==[684,498,n]
assert get('wire')['ARQ']['new_bad']==8 and get('final-wire')['ARQF']['bad']==0
assert get('future')['ARQG']['new_conflict']==4 and get('closing-future')['ARQH']['lost_permitted']==14
assert get('final-future')['ARQF']['lost_permitted']==0 and get('final-future')['ARQF']['permitted']==48
assert [get('typed-orders')[x]['supported'] for x in ('V','ARQF','ARQFT')]==[33,15,39]
assert get('unfamiliar')['AF']['lost_permitted']==10
assert get('corroborated')['AUW']['lost_permitted']==2 and get('corroborated')['AUWX']['lost_permitted']==0
assert get('owner-stress')['O']['unsupported']==12 and get('pair-shops')['P']['unsupported']==4
assert get('overlay')['ZF']==get('overlay')['Z']
assert get('coherent-budget')['Z']==get('final-budget')['ARQF']==get('direct-budget')['AF']
assert get('coherent-budget')['Z']['summary']['n']==632
assert sum(int(x['changed'])for x in rows('coherent-proposal-summary')if x['tag']=='Z')==0
assert Counter(x['tag']for x in rows('coherent-preserve') if x['matches']=='1')==dict(V=24,C=24,Z=40,ZA=40,ZB=40,ZRQ=40,Never=36)
paired={}
for name,n,acquired,removed,writes in [('visits',160,36,24,208),('stress',88,36,24,136),('shops',96,20,0,192)]:
    block='coherent-'+name
    lines=list(rows(block));results=get(block)
    before={r['key']:r for r in lines if r['tag']=='V'}
    after={r['key']:r for r in lines if r['tag']=='Z'}
    assert len(before)==n and before.keys()==after.keys()
    wb=lambda x:[w for w in json.loads(x['wire']) if w['code']=='B']
    assert sum(len(wb(x))for x in after.values())==writes
    for key,r in after.items():
        prev=before[key]
        assert wb(prev)==wb(r) and prev['trial']==r['base'] and r['closed']=='True'
        assert r['trial']in('cart','held') and (prev['trial']!='cart'or r['trial']=='cart')
        assert ('P'in r['path'])==(r['trial']=='cart')
    assert sum(a['trial']=='cart'and a['base']!='cart'for a in after.values())==acquired
    assert sum(a['base']=='wrong'and a['trial']=='held'for a in after.values())==removed
    assert results['Z']['messages']==0 and results['Z']['closed']==n
    assert sum(int(x['delta_calls'])for x in after.values())==results['Z']['calls']-results['V']['calls']
    paired[name]=dict(n=n,added_matching_carts=acquired,withheld_wrong=removed,identical_cart_writes=writes)
paths=sorted(p for p in O.iterdir()if p.is_file()and p.name!='verified.json')
assert len(paths)==148
report=dict(race=env['rev'],working=env['frozen'],agent_sha256=digest(env['src']),trial=get('coherent-sizes')['Z'],recipe=digest(book.encode()),cases=paired,evidence={p.name:digest(p.read_bytes())for p in paths},jobs={k:digest(program(k))for k in jobs})
if '--record' in sys.argv:(O/'verified.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
assert report==get('verified')
print('OK',len(paths),'files',len(jobs),'jobs',report['trial'],paired)
VERIFY61
```

## Packaging after an independent replay

Use a separate checkout or output directory. The following is the original packaging step. It copies CSV and JSON evidence, compresses large CSV files losslessly and omits scratch intermediate records and the preliminary dialogue run. The latter was replaced with an explicit disabled auxiliary judge and scripted model replies. The wording and original order in the question examples are finite test data.

```python
from pathlib import Path
import lzma,shutil
s=Path('/tmp/oro-f4-v1/v95-race61')
o=Path('forks/fork_4/analysis/v95-race61/out')
o.mkdir(exist_ok=True,parents=True)
for f in sorted(s.iterdir()):
    if f.suffix not in ('.csv','.json') or f.name.startswith('scratch-') or f.name in ('interpret.csv','reread.csv'):continue
    if f.suffix=='.csv'and f.stat().st_size>650000 and not f.name.startswith('coherent-'):
        (o/(f.name+'.xz')).write_bytes(lzma.compress(f.read_bytes(),preset=5))
    else:shutil.copyfile(f,o/f.name)
print(len(list(o.iterdir())))
```

The first manifest was created with the record option of the verifier after all other checks. A normal verification reads it without changing it. The reviewer reran coverage, ledger, graph, measurements, Z ownership tests, dependency scans, cache, dialogue, alias controls, attribution, work counts and inventory in a separate scratch area. All 38 corresponding outputs matched byte for byte. Historical guards compare reports after substituting only the candidate hash and size as described in the [retained runner](../v93-plan/replay.md#retained). Their per-candidate output hashes therefore differ.

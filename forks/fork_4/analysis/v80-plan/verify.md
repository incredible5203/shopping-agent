# Verify the v80 decision

Run this read-only block in the private ORO Git root with the archived [v79 inputs](../v79-build/README.md) and [experiment records](replay.md). The verifier rebuilds each disposable variant, regenerates the joins and histories in temporary storage, verifies the physical artifact and all recorded inputs, and checks both adverse and successful outcomes. The original manifest was generated once with `--write` after the standard input marker. Retain the original records when repeating the experiments. Peer inventories and timing samples can change.

```bash
python3 -IB - <<'CHECK80'
from pathlib import Path
import json,sys,ast,hashlib,subprocess,re,csv,collections,tempfile
from statistics import median
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
p=root/'analysis/v80-plan'
z=p/'out'
study=root/'analysis/v79-plan'
lab=root/'analysis/v79-build'
freeze='2610330bdd0cbed2ce5dc3ba98573ccdd23a7fbd'
dist='dd60300a6701892d0f3b156811f40450106cf831'
source='5b887cc2e829d7a67d5c0ac237b1b419e19ebe04'
def sha(b):return hashlib.sha256(b).hexdigest()
def get(k,d=z):return json.loads((d/(k+'.json')).read_bytes())
def at(r,path):return subprocess.check_output(['git','show',r+':'+str(path)])
def readcsv(k):return list(csv.DictReader((z/(k+'.csv')).open()))
archive=root/'agent_v79.py'
base=archive.read_bytes()
assert base==at(freeze,archive)==at(dist,root/'dist/agent.py')==at(source,root/'agent.py')
assert base==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()
for path in (root/'agent_v79.json',root/'dist/gate-v79.json',lab/'out/verified.json'):
    assert at(freeze,path)==path.read_bytes()
record=get('agent_v79',root)
assert record['build_commit']==dist and record['version']==79 and not record['paid_evaluations']and not record['submissions']
for g in (get('gate',lab/'out'),get('gate-v79',root/'dist')):
    assert g['ok'] and g['compared']==524 and g['artifact_sha256']==sha(base)
build=get('verified',lab/'out')
assert build['identity']==record['artifact']==dict(bytes=899992,sha256=sha(base))
assert build['source']==source and len(build['evidence'])==286
for folder in (lab,study):
    for k,h in get('verified',folder/'out')['evidence'].items():assert sha((folder/'out'/k).read_bytes())==h,k
doc=(p/'replay.md').read_text()
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M))
jobs=re.search(r"^jobs='(.*?)'\.split",doc,re.M)[1].split()
assert set(cells)=={'common',*jobs} and len(cells)==21
for k,b in cells.items():compile(b,k,'exec')
with tempfile.TemporaryDirectory()as d:
    env={}
    exec(cells['common'].replace('/tmp/oro-f4-v1/v80-study',d),env)
    chosen=env['trial']('SEN')
    v=get('variants')
    assert env['trial']('V')==base
    for t,proof in v.items():
        raw=env['trial'](t)
        assert len(raw)==proof['bytes']==899999-proof['usable'] and sha(raw)==proof['sha'],t
    assert len(chosen)==899974 and sha(chosen)=='2aff026ee8325c40fde0f75bac3cfde463b6011b4e58cd983ecfd386651e5787'
    for k in ('unseen','junction','currencyWords','chosen'):(env['out']/(k+'.json')).write_bytes((z/(k+'.json')).read_bytes())
    exec(cells['tables'],env)
    for k in ('history.csv','bridges.csv','item-sites.csv','visits.csv','graph.json'):
        assert (env['out']/k).read_bytes()==(z/k).read_bytes(),k
def funcs(src):
    node=ast.parse(src)
    return {f.name:ast.dump(f) for f in node.body if isinstance(f,ast.FunctionDef)}|{cl.name+'.'+f.name:ast.dump(f)for cl in node.body if isinstance(cl,ast.ClassDef)for f in cl.body if isinstance(f,ast.FunctionDef)}
a,b=funcs(base),funcs(chosen)
assert a.keys()==b.keys()
assert sorted(k for k in a if a[k]!=b[k])==v['SEN']['changed']==['CartGate.quote_matches','HrCore.check_duties','_opposed']
o=get('origin-SEN')
assert o['static_checks_pass'] and o['sha256']==sha(chosen) and o['bytes']==len(chosen)
assert o['team']['comparisons']>=214 and not o['team']['unique_unexplained_matches']
graph=get('graph')
assert graph['counts']==dict(fields=694,functions=1441,bindings=20668,access=5379,dispatch=5851,receivers=6140,observed=1888,observed_calls=1325)
assert [graph[k]for k in ('fields_with_uses','cross','multiple','item_sites','item_functions')]==[567,398,300,154,75]
assert (z/'history.csv').read_bytes()==(study/'out/history.csv').read_bytes()
assert len(readcsv('history'))==243 and len(readcsv('bridges'))==694 and len(readcsv('item-sites'))==154
rows=readcsv('visits')
assert len(rows)==len({(r['panel'],r['shop'],r['mode'],r['form']) for r in rows})==630
summary={}
for k,n,before,after,oldcost,newcost,wins,buy in [('unseen',240,192,204,1852,1912,12,84),('chosen',192,132,144,1394,1454,12,45),('junction',135,99,126,981,1116,27,45),('currencyWords',63,45,54,357,402,9,45)]:
    group=[r for r in rows if r['panel']==k]
    report=get(k)
    arm=report.get('arms',report)['SEN']
    assert len(group)==n and len(arm['delta'])==len(arm['gain'])==wins
    assert not arm['loss']and not arm['harm']
    assert [sum(int(r[key]) for r in group) for key in ('old_ok','new_ok','old_calls','new_calls')]==[before,after,oldcost,newcost]
    for key in ('old','new'):assert sum(r[key].endswith('P')and r[key+'_ok']=='1'for r in group)==buy
    for r in group:
        if r['new']==r['old']:
            assert r['old_calls']==r['new_calls'] and r['old_ok']==r['new_ok'] and r['old_contacts']==r['new_contacts']
            continue
        assert r['old']=='BQP' and r['old_ok']=='0'and r['new_ok']=='1'
        assert (r['new'],int(r['new_calls'])-int(r['old_calls']),int(r['new_contacts']))==(('BQX',3 if r['mode']=='short'else 6,1) if r['form']=='grey'else ('BX',5,0))
    summary[k]=dict(n=n,before=before,after=after,supported=buy,gains=wins,loss=0,calls_delta=newcost-oldcost)
x=get('junction')['arms']
for t,n in dict(V=99,S=99,E=108,N=117,SE=108,SN=117,EN=126,SEN=126).items():
    assert x[t]['stats']['ok']==n and x[t]['stats']['closed']==135 and not x[t]['loss'] and not x[t]['harm']
for i,j in [('V','S'),('E','SE'),('N','SN'),('EN','SEN')]:assert x[i]==x[j]
assert get('chosen')['SEN']['digest']==get('quotes')['N']['digest']
assert get('quotes')['SGNUAQ']['stats']['ok']==168 and v['SGNUAQ']['usable']<0
words=get('currencyWords')['arms']
assert collections.Counter(i.split('/')[-1]for i in words['NUA']['loss'])==dict(max=9,cap=9)
assert words['NUA']['stats']['supported']==27
g=get('groups')
assert len({d['claims_sha'] for d in g.values()})==1 and g['SEN']['claims']==14884 and g['SEN']['pairs']==17588
assert g['V']['changed']==g['S']['changed']==0 and g['SEN']['changed']==320
syntax=get('syntax')
assert syntax['V']['n']==9072 and syntax['SEN']==syntax['N']
assert len(syntax['SEN']['changed'])==50 and len(syntax['NUA']['changed'])==366
for k,(a,b) in syntax['SEN']['changed'].items():
    assert a[:2]==b[:2] and a[2]and not b[2]and json.loads(k)[6]=='37,25 NOW'
for k,x in get('cost').items():
    assert all(len(times)==12 for times in x['ns'].values())
    assert x['delta']==median(x['ns']['SEN'])-median(x['ns']['V'])<20000000
for k,n,ok in (('known',180,168),('extra',168,138)):
    x=get('carry')[k]['arms']['SEN']
    assert x['stats']['n']==n and x['stats']['ok']==ok and not x['delta']
r=get('reactivation')
assert len(r['base'])==432
for k,gain,hazards in [('V',0,28),('S',0,28),('L',84,14),('R',56,14),('LR',140,0),('DR',140,0),('SLREN',140,0)]:
    arm=r['arms'][k]
    assert len(arm['gain'])==gain and arm['wrong']==176-gain and len(arm['unsafe'])==hazards and not arm['loss']
for k,problem,other in [('four','L','R'),('reply-four','R','L')]:
    x=get(k)
    assert x['V']==x['SEN']==x[other] and len(x['V'])==6
    for key,v0 in x['V'].items():
        assert v0['accept_if_new']
        for t in (problem,'LR','SLREN'):
            assert x[t][key]['accept_if_new']==key.endswith('/D')
            assert x[t][key]['traces']['8']==v0['traces']['8']=='+GB'
            if not key.endswith('/D'):assert x[t][key]['calls'][-1]==0
for k,n in [('lazy-direct',144),('lazy-fresh',234),('lazy-groups',216),('combined',90)]:
    item=get(k)
    assert item['before']==item['after']and item['sha']==sha(chosen) and item['stats']['n']==n
    assert item['stats']==get(k,study/'out')['arms']['KDL']['stats']
x=get('cuts')['arms']['SEN']
assert not x['delta'] and x['stats']['n']==90 and x['stats']['kept']==18
hist=get('lazy-history')
assert hist['pin']==sha(chosen)and hist['unchanged']==get('lazy-history',study/'out')['unchanged']
assert hist['unchanged']['history']['verdicts']==dict(correct_order=331,correct_decline=88,false_decline=115,unfinished=6)
pay=get('lazy-payment')['SEN']
clock=get('lazyclock')['arms']['SEN']
for k,n,unsupported in [(pay,390,153),(clock,96,72)]:
    assert not k['changed'] and not k['delta'] and not k['loss']
    assert k['stats']['n']==n and k['stats']['unsupported']==unsupported
assert pay['sha256']==sha(chosen) and pay['digest']==get('lazy-payment',study/'out')['KDL']['digest']
assert clock['digest']==get('lazyclock',study/'out')['arms']['KDL']['digest']
evidence={f.name:sha(f.read_bytes()) for f in sorted(z.iterdir())if f.name!='verified.json'}
assert len(evidence)==27
manifest=dict(freeze=freeze,source=source,distribution=dist,baseline=sha(base),trial='SEN',candidate=v['SEN'],visits=summary,recipe=sha(doc.encode()),evidence=evidence,submitted=False,paid=False,release='hold')
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
assert get('verified')==manifest
print(len(evidence),manifest['trial'],manifest['candidate'])
CHECK80
```

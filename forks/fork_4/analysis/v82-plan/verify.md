# Verify the recorded decision

Use the private ORO Git root with the archived [v81 files](../../agent_v81.json), its [build](../v81-build/README.md) and this study. Run the block unchanged to verify. It reconstructs the trial and the ledgers, checks the frozen evidence and compares the case-level results with the stated decision. The [experiment recipe](replay.md) reproduces the behavioral measurements in scratch space. To seal a fresh run, review the measurements, copy its 38 evidence files to a separate copy of this study and add `--write` after the Python standard input marker once. Timing samples and local peer inventories can change.

```bash
python3 -IB - <<'CHECK82'
from pathlib import Path
import ast,sys,json,hashlib,subprocess,re,csv,tempfile
from collections import Counter
from statistics import median
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
project=root/'analysis/v82-plan'
z=project/'out'
build=root/'analysis/v81-build'
fixed='f2fa30e04560868ebcd4aa9116c2e2ec6156bfcd'
def sha(b):return hashlib.sha256(b).hexdigest()
def get(k,p=z):return json.loads((p/(k+'.json')).read_bytes())
def rows(k):return list(csv.DictReader((z/(k+'.csv')).open()))
def pinned(f,rev=fixed):
    b=f.read_bytes()
    assert b==subprocess.check_output(['git','show',rev+':'+str(f)]),f
    return b
archive=json.loads(pinned(root/'agent_v81.json'))
src=pinned(root/'agent_v81.py')
proof=json.loads(pinned(build/'out/verified.json'))
assert proof['identity']==archive['artifact']==dict(bytes=len(src),sha256=sha(src))
assert not archive['submissions']and not archive['paid_evaluations']
assert archive['build_commit']=='e4bd1afff2e3a65fabce60af83798f3ba8c5b90e'
assert proof['source']=='7e3bd0de025f054680aa148b5731a2074c4124e4'
assert src==pinned(root/'agent.py',proof['source'])==pinned(root/'dist/agent.py',archive['build_commit'])
assert len(proof['evidence'])==289 and len(proof['recipes'])==4
for d,folder in [(proof['evidence'],build/'out'),(proof['recipes'],build)]:
    for name,pin in d.items():assert sha((folder/name).read_bytes())==pin,name
for gate in (get('gate',build/'out'),json.loads(pinned(root/'dist/gate-v81.json'))):
    assert gate['ok']and gate['compared']==525 and gate['artifact_sha256']==sha(src)
recipe=(project/'replay.md').read_bytes()
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",recipe.decode(),re.S|re.M))
jobs=re.search(r"^jobs='(.*)'\.split",recipe.decode(),re.M)[1].split()
assert len(jobs)==29 and set(cells)=={'common',*jobs}
for k,s in cells.items():compile(s,k,'exec')
env={}
exec(cells['common'],env)
trial=env['trial']
digest=env['digest']
tag='IKLY'
candidate=trial(tag)
p=sha(candidate)
assert env['base']==src==trial('V') and env['freeze']==fixed
assert p=='c51293bcd7ae3752fc8815c9e5069848e77e2e9a846cc99672d99f7d5a2dbfef'
assert len(candidate)==899999 and len(candidate)-len(src)==23
assert env['v'].method_changes(src,candidate)==['CartGate.grants']
assert [i for i,(a,b) in enumerate(zip(src.splitlines(),candidate.splitlines(),strict=True),1)if a!=b]==[9693,9728]
compile(candidate,'trial','exec')
search=get('search')
assert search['changed']==['CartGate.grants'] and search['results']['V']==search['results'][tag]
assert search['results'][tag]['opened']==1200 and search['results'][tag]['n']==600
for k,facts in search['arms'].items():
    raw=trial(k)
    assert facts==dict(sha=sha(raw),bytes=len(raw),usable=899999-len(raw))
assert len(trial('KLY'))==900011 and len(trial('I'))==899964
for k in ('KY',tag):
    r=get('origin-'+k)
    assert r['sha256']==sha(trial(k)) and r['static_checks_pass'] and not r['team']['unique_unexplained_matches']
    assert r['team']['comparisons']>=215 and r['team']['distinct_peer_hashes']>=199
# Rebuild the graph and ledger from the exact records into disposable space.
with tempfile.TemporaryDirectory()as d:
    scratch=Path(d)
    for f in z.glob('*.json'):
        if f.stem not in ('graph','verified'):(scratch/f.name).write_bytes(f.read_bytes())
    local=dict(env,out=scratch)
    def write_local(k,r):
        (scratch/(k+'.json')).write_text(json.dumps(r,sort_keys=True,ensure_ascii=False,indent=1)+'\n')
    local['save']=write_local
    exec(cells['tables'],local)
    for f in [z/'graph.json',*z.glob('*.csv')]:
        assert f.read_bytes()==(scratch/f.name).read_bytes(),f
assert get('graph')['counts']==dict(access=5377,bindings=20663,dispatch=5853,fields=694,functions=1441,observed=1888,observed_calls=1325,receivers=6134)
assert [len(rows(k)) for k in ('bridges','item-sites','affected','history','coverage','visits')]==[694,153,54,243,90,3753]
assert all(not any(int(r[k])for k in ('loss','new_order'))for r in rows('coverage'))
assert sum(int(r['n'])for r in rows('history')if r['axis']=='world'and r['mode']=='single')==540
assert sum(int(r['false_decline'])for r in rows('history')if r['axis']=='world'and r['mode']=='group')==109
# For predicates, paid columns indicate the result of the grant predicate only.
wanted={
 'approval':(84,66,69,30,9,627,630),
 'binding':(180,180,180,72,0,1371,1371),
 'builders':(240,180,204,84,36,1624,1720),
 'decision':(144,102,102,36,42,1086,1086),
 'grammar':(462,438,438,153,0,0,0),
 'holdout':(144,126,126,45,9,1104,1104),
 'notices':(216,108,108,108,108,1224,1224),
 'originators':(945,630,855,495,90,0,0),
 'permutations':(270,150,180,90,72,1866,1968),
 'pronouns':(252,207,252,189,0,0,0),
 'speech':(288,234,252,99,27,2163,2235),
 'stores':(240,180,180,90,27,1858,1858),
 'unseen':(288,180,252,96,36,1908,2172)}
ledger=rows('visits')
assert len(set((x['panel'],x['id'])for x in ledger))==len(ledger)
assert set(x['panel']for x in ledger)==set(wanted)
panels={}
for name,ref in wanted.items():
    record=get(name)
    selected=record['arms'][tag]
    scope=[x for x in ledger if x['panel']==name]
    assert selected['sha']==p and not selected['loss']and not selected.get('harm',[])
    assert set(record['base'])=={r['id']for r in scope}
    def total(k):return sum(int(r[k])for r in scope)
    supported=sum(int(r['ok_after'])*int(r['paid_after'])for r in scope)
    stats=(len(scope),total('ok_before'),total('ok_after'),supported,total('paid_after')-supported,total('calls_before'),total('calls_after'))
    assert stats==ref,(name,stats)
    gains=set()
    for r in scope:
        assert r['ok_before']<=r['ok_after'] and r['paid_after']<=r['paid_before']
        assert r['contacts_after']==r['contacts_before']
        if r['ok_after']!=r['ok_before']:
            gains.add(r['id'])
            assert r['paid_before']=='1' and r['paid_after']=='0'
            if r['mode']!='predicate':
                assert (r['before'],r['after'])==('BQP','BQX')
                assert int(r['calls_after'])-int(r['calls_before']) in (1,3,4)
        else:assert r['id'] not in selected['delta']
    assert gains==set(selected['gain'])==set(selected['delta'])
    panels[name]=dict(zip(('n','correct_before','correct_after','supported','wrong','calls_before','calls_after'),stats),gains=len(gains),loss=0)
assert len(get('unseen')['forms'])==24
for shop in range(4):
    assert sum(r['ok_after']>r['ok_before']for r in ledger if r['panel']=='unseen' and r['shop']==str(shop))==18
assert len(get('pilot')['arms']['KY']['gain'])==72 and not get('pilot')['arms']['KY']['loss']
assert len(get('pronouns')['arms']['KY']['loss'])==90
assert len(get('originators')['arms']['DY']['loss'])==36
assert len(get('originators')['arms']['BY']['loss'])==90
assert set(get('speech')['arms'][tag]['gain'])==set(get('speech')['arms']['IKL']['gain'])|set(get('speakers')['arms']['Y']['gain'])
assert not get('approval')['arms']['I']['delta']and not get('approval')['arms'][tag]['cache_changes']
for name in ('pronouns','originators'):
    d=get(name)['arms']
    assert set(d[tag]['gain'])==set(d['IKL']['gain'])|set(d['Y']['gain'])
assert len(get('ambiguity')['arms']['N']['gain'])==42
for name,n,losses in [('wider',204,(12,0,0)),('actors',240,(24,12,0)),('notices',216,(90,0,72))]:
    d=get(name)
    assert len(d['base'])==n
    assert tuple(len(d['arms'][k]['loss'])for k in ('N','PR','PA'))==losses
    if name!='notices':
        hold=get('review-'+name)
        assert d['base']==hold['base']==get(name+'-source',build/'out')['rows']
        assert all(not a['delta']for a in hold['arms'].values())
perm=get('permutations')
assert len(perm['arms']['PIKLYN']['loss'])==36
assert all(perm['arms'][tag]['slices'][s]['wrong']==24 for s in ('deny','fee','quoted'))
assert perm['base']['0/deny/0/0']['path']=='BQX'
assert [perm['base']['1/deny/'+j+'/0']['path']for j in ('0','2','4')]==['BQP','BQP','BQX']
amounts=get('amounts')['arms']
assert all(v==amounts['V']for v in amounts.values())
assert [amounts[tag][k]for k in ('n','read','once','passed')]==[576,504,234,90]
for record in get('cost').values():
    assert all(len(s)==12 for s in record['ns'].values())
    assert record['delta']==median(record['ns'][tag])-median(record['ns']['V'])<20000000
pay=get('active-payment')[tag]
assert pay['sha256']==p and not pay['delta']and not pay['loss']
assert [pay['stats'][k] for k in ('n','closed','second','unsupported','ack','retry')]==[390,318,273,153,90,30]
assert get('activeclock')['arms'][tag]==get('activeclock')['arms']['V']
assert get('activeclock')['arms'][tag]['stats']['unsupported']==72
assert get('active-history')['pin']==p and set(get('active-history')['unchanged'])=={'catalog','history','limits','edits'}
react=get('reactivation')['arms']
assert react['V']==react[tag]and react[tag]['wrong']==176 and len(react[tag]['unsafe'])==28
assert get('carry')['pin']==p
for k in ('pay','voice','rank'):
    ref=get(k+'-fresh',build/'out')
    ref['pins'].update(source=p,dist=p)
    assert get('carry')['matched'][k]==digest(ref)
lock=get('locked')
assert lock['source']==sha(src) and lock['chosen']==p and lock['revision']==fixed
assert set(lock['checks'])==set('approval amounts originators pronouns search unseen'.split())
for k,h in lock['checks'].items():assert digest(get(k))==h
evidence={f.name:sha(f.read_bytes())for f in sorted(z.iterdir())if f.name!='verified.json'}
assert len(evidence)==38
report=dict(baseline=sha(src),source=proof['source'],distribution=archive['build_commit'],freeze=fixed,recipe=sha(recipe),candidate=search['arms'][tag]|dict(changed=search['changed']),trial=tag,panels=panels,evidence=evidence,release='hold',submitted=False,paid=False)
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
assert get('verified')==report
print(tag,p,len(evidence),len(ledger))
CHECK82
```

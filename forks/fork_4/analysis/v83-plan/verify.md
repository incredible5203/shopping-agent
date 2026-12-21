# Verify the v83 decision

Use the [replay environment](replay.md) in a checkout with the v82 working source and distribution. The block below reads the recorded measurements, recompiles every variant and reconstructs the dependency and action tables. Run it unmodified for verification. A fresh study needs its own measurements and manifest. After examining all row changes, use the additional argument `--write` after the Python standard input marker to generate that manifest in a separate checkout.

```bash
python3 -IB - <<'CHECK83'
from pathlib import Path
import ast,sys,json,hashlib,subprocess,re,csv,tempfile
from collections import Counter
from statistics import median
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
project=root/'analysis/v83-plan'
z=project/'out'
build=root/'analysis/v82-build'
fixed='73395748d20f7d65c6318ba558ae028209049623'
def sha(b):return hashlib.sha256(b).hexdigest()
def get(k,p=z):return json.loads((p/(k+'.json')).read_bytes())
def rows(k):return list(csv.DictReader((z/(k+'.csv')).open()))
def pinned(f,rev=fixed):
    b=f.read_bytes()
    assert b==subprocess.check_output(['git','show',rev+':'+str(f)]),f
    return b
archive=json.loads(pinned(root/'agent_v82.json'))
src=pinned(root/'agent_v82.py')
proof=json.loads(pinned(build/'out/verified.json'))
assert proof['identity']==archive['artifact']==dict(bytes=len(src),sha256=sha(src))
assert not archive['submissions']and not archive['paid_evaluations']
assert archive['build_commit']=='eab28ec77e5f6bf328c8a86cdd693c683905d277'
assert proof['source']=='d32ea0d91c0477ac27b1781e24acaf60bec9e920'
assert src==pinned(root/'agent.py',proof['source'])==pinned(root/'dist/agent.py',archive['build_commit'])
assert len(proof['evidence'])==290 and len(proof['recipes'])==4
for d,folder in [(proof['evidence'],build/'out'),(proof['recipes'],build)]:
    for name,pin in d.items():assert sha((folder/name).read_bytes())==pin,name
for gate in (get('gate',build/'out'),json.loads(pinned(root/'dist/gate-v82.json'))):
    assert gate['ok']and gate['compared']>=510 and gate['artifact_sha256']==sha(src)
recipe=(project/'replay.md').read_bytes()
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",recipe.decode(),re.S|re.M))
jobs=re.search(r"^jobs='(.*)'\.split",recipe.decode(),re.M)[1].split()
assert len(jobs)==25 and set(cells)=={'common',*jobs}
for k,s in cells.items():compile(s,k,'exec')
env={}
exec(cells['common'],env)
trial=env['trial']
digest=env['digest']
tag='TKRDWAG'
candidate=trial(tag)
p=sha(candidate)
assert env['base']==src==trial('V') and env['freeze']==fixed
assert p=='36baa0aa845d46ae12480a3dea3e8c262cc13f2b0c27ecc8b279e39ed6ae23a6'
assert len(src)==899999 and len(candidate)==899994
assert env['v'].method_changes(src,candidate)==['HrCore.deferred_offer']
for token in (b'  def deferred_offer(',b'  def display_row('):assert src.count(token)==candidate.count(token)==1
assert src.split(b'  def deferred_offer(')[0]==candidate.split(b'  def deferred_offer(')[0]
assert src.split(b'  def display_row(')[1]==candidate.split(b'  def display_row(')[1]
compile(candidate,'trial','exec')
search=get('search')
assert search['changed']==['HrCore.deferred_offer'] and search['results']['V']==search['results'][tag]
assert search['results'][tag]['opened']==1200 and search['results'][tag]['n']==600
for k,facts in search['arms'].items():
    raw=trial(k)
    assert facts==dict(sha=sha(raw),bytes=len(raw),usable=899999-len(raw))
assert len(trial('T'))==899859 and len(trial('K'))==899947 and len(trial('TK'))==899807
r=get('origin-'+tag)
assert r['sha256']==p and r['static_checks_pass'] and not r['team']['unique_unexplained_matches']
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
counts=get('graph')['counts']
assert counts==dict(access=5376,bindings=20663,dispatch=5853,fields=694,functions=1441,observed=1887,observed_calls=1325,receivers=6134)
for file,n in [('function-paths',1441),('bridges',694),('item-sites',153),('history',243),('entry',560)]:assert len(rows(file))==n
assert len(rows('affected'))==63 and len(rows('local-sites'))==928 and len(rows('coverage'))==92 and len(rows('visits'))==2696
assert Counter(r['first_boundary'] for r in rows('entry'))==dict(corrected=108,preserved=224,row=96,envelope=96,wording=36)
assert sum(int(r['n'])for r in rows('history')if r['axis']=='world'and r['mode']=='single')==540
assert sum(int(r['false_decline'])for r in rows('history')if r['axis']=='world'and r['mode']=='group')==109
ledger=rows('visits')
assert len(ledger)==len(set((r['panel'],r['arm'],r['case'])for r in ledger))
selected=[r for r in ledger if r['arm']==tag]
assert len(selected)==87+560+90+111 and all(r['loss']==r['added_order']=='0'and r['closed_after']=='1'and r['contacts_after']==r['contacts_before']for r in selected)
assert all((r['route_before'].endswith('P')and r['route_after'].endswith('X'))if r['gain']=='1'else r['route_before']==r['route_after']for r in selected)
panels={}
for name,n,before,after,ok,wrong,calls0,calls1,contacts in [
        ('chosen',87,60,75,27,12,807,807,108),
        ('envelopes',90,45,54,39,30,852,852,108),
        ('holdout',560,224,332,224,228,5080,5104,784)]:
    doc=get(name)
    ref=doc['base']
    arm=doc['arms'][tag]
    assert arm['sha']==p and not arm['new'] and not arm['loss']
    assert len(arm['gain'])==after-before and len(ref)==n
    data=ref|arm['delta']
    assert len(data)==n and sum(r['ok']for r in ref.values())==before
    assert sum(r['calls']for r in ref.values())==calls0
    assert sum(x['ok']for x in data.values())==after
    assert sum('P'in x['path']and x['ok'] for x in data.values())==ok
    assert sum('P'in x['path']and not x['ok'] for x in data.values())==wrong
    assert sum(len(x['messages'])for x in data.values())==contacts
    assert sum(x['calls']for x in data.values())==calls1
    assert all(x['finished']and x['messages']==ref[k]['messages']and not x['false']for k,x in data.items())
    assert arm['stats']==dict(n=n,right=after,closed=n,supported=ok,wrong=wrong,calls=calls1,contacts=contacts,misquoted=0)
    if name=='holdout':
        assert len(arm['delta'])==144
        assert Counter(k.split('/')[2]for k in arm['gain'])==dict(classic=36,plain=36,short=36)
        for k,r in data.items():
            first=ref[k]
            if k in arm['gain']:
                assert r['wire'][:-1]==first['wire'][:len(r['wire'])-1]
                assert r['wire'][-1]['code']=='X' and first['wire'][len(r['wire'])-1]['code']=='B'
                assert -1<=r['calls']-first['calls']<=1
            else:assert first['wire']==r['wire'] and first['calls']==r['calls']
    panels[name]=dict(n=n,correct_before=before,correct_after=after,supported=ok,wrong=wrong,calls_before=calls0,calls_after=calls1,contacts=contacts,gains=after-before,loss=0)
d=get('conversation')
assert d['base']==get('chosen')['base']==get('voice-fresh',build/'out')['arms']['source']['rows']
assert d['arms']['TKRDWA']['delta']==get('chosen')['arms'][tag]['delta']
for k,gains,losses in [('T',0,0),('K',0,0),('TK',0,0),('R',6,0),('D',3,0),('W',3,0),('A',3,0),('TKB',12,15),('TKR',6,0),('TKRD',9,0),('TKRDW',12,0),('TKRDWA',15,0)]:
    t=d['arms'][k]
    assert t['sha']==sha(trial(k))and (len(t['gain']),len(t['loss']))==(gains,losses)
    assert not t['new']and t['stats']['closed']==87
assert set().union(*(set(d['arms'][k]['gain'])for k in 'RDWA'))==set(get('chosen')['arms'][tag]['gain'])
direct=get('direct')
assert len(direct['base'])==416
for t,r in direct['arms'].items():
    assert r['sha']==sha(trial(t))
    actual=direct['base']|r['delta']
    assert r['ok']==sum(v[0]==v[1] for v in actual.values())
assert direct['arms'][tag]['ok']==336 and len(direct['arms'][tag]['gain'])==128 and not direct['arms'][tag]['loss']
assert len(direct['arms']['TKB']['loss'])==64
states=get('subjects')
assert len(states['base'])==780
for k,r in states['arms'].items():
    assert r['digest']==digest(states['base']|r['delta'])and r['sha']==sha(trial(k))
    assert len(r['delta'])==(72 if k==tag else 0)
    assert all(v['pause'] and dict(v,pause=False)==states['base'][i] for i,v in r['delta'].items())
money=get('terms')['arms']
assert (money[tag]['n'],money[tag]['ok'],money[tag]['models'])==(111,48,1059)and not money[tag]['delta']
assert money['H']['delta']==money[tag+'H']['delta']and (len(money['H']['gain']),len(money['H']['loss']))==(45,9)
assert len(get('limits')['arms']['H']['gain'])==6
for k in ('TKX',tag+'X'):
    t=get('envelopes')['arms'][k]
    assert t['sha']==sha(trial(k)) and len(t['loss'])==12
assert len(trial(tag+'X'))==900107
for name,count,gain,loss in [('notices',216,108,0),('decision',144,42,0),('permutations',270,72,0),('observers',198,72,36)]:
    study=get(name)
    other=study['arms']['TKZ']
    assert len(study['base'])==count and len(other['gain'])==gain and len(other['loss'])==loss and other['sha']==sha(trial('TKZ'))
for name,n in [('actors',240),('wider',204)]:
    study=get(name)
    assert len(study['base'])==n and study['base']==get(name+'-source',build/'out')['rows']
    assert study['arms']['TKZ']['sha']==sha(trial('TKZ'))
assert get('amounts')['arms'][tag]==get('amounts')['arms']['V'] and get('amounts')['arms'][tag]['n']==576
a=get('approval')['arms'][tag]
assert not a['delta'] and not a['cache_changes']and a['stats']==dict(n=84,grants=36,positive=30,false=9,calls=630,closed=84)
s=get('stores')['arms'][tag]
assert not s['delta']and (s['stats']['n'],s['stats']['ok'],s['stats']['wrong'])==(240,180,27)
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
for k in ('pay','rank'):
    ref=get(k+'-fresh',build/'out')
    ref['pins'].update(source=p,dist=p)
    assert get('carry')['matched'][k]==digest(ref)
lock=get('locked')
assert lock['source']==sha(src) and lock['chosen']==p and lock['revision']==fixed
assert set(lock['checks'])==set('chosen approval amounts subjects search'.split())
for k,h in lock['checks'].items():assert digest(get(k))==h
evidence={f.name:sha(f.read_bytes())for f in sorted(z.iterdir())if f.name!='verified.json'}
assert len(evidence)==36
report=dict(baseline=sha(src),source=proof['source'],distribution=archive['build_commit'],freeze=fixed,recipe=sha(recipe),candidate=search['arms'][tag]|dict(changed=search['changed']),trial=tag,panels=panels,evidence=evidence,release='hold',submitted=False,paid=False)
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
assert get('verified')==report
print(tag,p,len(evidence),len(ledger))
CHECK83
```

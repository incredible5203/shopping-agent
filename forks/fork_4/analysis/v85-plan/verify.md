# Verify the v85 planning record

Run the following read-only check from the private ORO Git root with Python 3.12. It loads the immutable v84 artifacts and recipes, reconstructs the trial in memory, compiles all 43 job bodies and the candidate variants, recomputes the keyed comparisons and checks the [manifest](out/verified.json). For full experimental execution use [replay](replay.md). The optional `--write` argument after the stdin dash was used once to create the manifest from the reviewed outputs. Omit it for independent verification.

```bash
python3 -IB - <<'VERIFY85'
from pathlib import Path
from statistics import median
import csv,sys,json,subprocess,re,hashlib
from collections import Counter
assert sys.flags.isolated and sys.flags.dont_write_bytecode and __debug__
root=Path('forks/fork_4')
p=root/'analysis/v85-plan'
z=p/'out'
b=root/'analysis/v84-build'
def sha(blob):return hashlib.sha256(blob).hexdigest()
def get(k):return json.loads((z/(k+'.json')).read_bytes())
def tab(k):
    with (z/(k+'.csv')).open()as f:return list(csv.DictReader(f))
def git(rev,path):
    raw=subprocess.check_output(['git','show',rev+':'+str(path)])
    assert raw==path.read_bytes(),path
    return raw
src='24b3d0a65a8a0464d1afafa20fb1b682266843dd'
dist='1fa410b52e04eba52be46504feb0e068ec7fa555'
freeze='cc5ba69ae0a4a67f42917a3f7bae66c8be04433b'
control='3cc8613ccb4ff72199117bb085f788f7fa67f8ad36426312aa3963e88b6d513f'
pin='687783b340c48bbcbabab5ea5a5e4cc0a164dd2da4c236f4b34d7e27538d6ae6'
base=git(freeze,root/'agent_v84.py')
release=json.loads(git(freeze,root/'agent_v84.json'))
assert release['build_commit']==dist and release['artifact']==dict(bytes=899972,sha256=control)
assert json.loads(git(freeze,root/'dist/gate-v84.json'))['artifact_sha256']==sha(base)==control
for rev,path in [(src,'agent.py'),(dist,'dist/agent.py')]:
    assert base==subprocess.check_output(['git','show',rev+':'+str(root/path)])
proof=json.loads(git(dist,b/'out/verified.json'))
assert proof['source']==src and len(proof['evidence'])==301
for name,h in proof['evidence'].items():assert sha((b/'out'/name).read_bytes())==h,name
for name,h in proof['recipes'].items():assert sha((b/name).read_bytes())==h
doc=(p/'replay.md').read_bytes()
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc.decode(),re.M|re.S))
jobs=re.search(r"^jobs='([^']+)'",doc.decode(),re.M)[1].split()
assert set(cells)=={'common',*jobs} and len(jobs)==len(set(jobs))==43
for k,v in cells.items():compile(v,k,'exec')
scope={}
common=cells['common'].replace("assert base==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()","assert len(base)==899972").replace("out.mkdir(parents=True,exist_ok=True)","")
exec(common,scope)
trial=scope['trial']
assert trial('V')==base and sha(trial('ACDPF'))==pin and len(trial('ACDPF'))==899829
assert get('search')['changed']==['HrCore.deferred_offer','Runtime.act']
for k,r in get('search')['arms'].items():
    raw=trial(k)
    assert r==dict(sha=sha(raw),size=len(raw),usable=899999-len(raw))
    compile(raw,k,'exec')
assert get('search')['writes']==[1722] and len(get('search')['uses'])==56
assert get('search')['arms']['A']['size']==899493
assert get('search')['arms']['CDPF']['size']==900308
static=get('origin-ACDPF')
assert static['sha256']==pin and static['static_checks_pass'] and not static['team']['unique_unexplained_matches']
assert static['team']['comparisons']>=217
metrics=['n','right','supported','wrong','calls','contacts']
panels={}
for name,expected in {
 'transfer':(416,320,128,96,3852,640,72),'reserve':(216,156,72,60,1935,288,12),
 'continuity':(104,88,48,16,986,212,32),'independent':(360,216,120,144,3556,792,96),
 'reset':(144,144,72,0,1584,384,72),'ablation':(24,24,12,0,240,48,12),
 'uncertain':(144,72,42,66,1440,288,9),'listing':(216,90,90,126,2088,342,0),
 'holdout':(560,404,224,156,5096,784,0),'chains':(168,120,66,30,1692,288,0),
 'origin':(96,48,48,48,888,120,0),'envelopes':(90,72,39,12,852,108,0),
 'malformed':(84,36,24,44,756,84,0),'chosen':(87,75,27,12,807,108,0)
}.items():
    d=get(name)
    a=d['arms']['ACDPF']
    point=a['stats']
    assert a['sha']==pin and len(d['base'])==point['n']==point['closed'] and not point['misquoted']
    assert tuple(point[k]for k in metrics)+(len(a['gain']),)==expected,(name,point)
    assert not a['loss']and not a['new']
    after=d['base']|a['delta']
    check=scope['judge'](after,d['base'])
    assert all(a[k]==v for k,v in check.items()),name
    for k,row in d['base'].items():
        new=after[k]
        assert row['messages']==new['messages']and row['finished']==new['finished']
        if 'wire'not in row:assert new==row
        elif k in a['gain']:
            assert row['wire'][:-2]==new['wire'][:-1]and row['path'].endswith('BP')and new['path']==row['path'][:-2]+'X'
            assert abs(new['calls']-row['calls'])<=1
        else:assert new['wire']==row['wire']and new['calls']==row['calls']
    panels[name]=dict(before=d['arms']['V']['stats']['right'],after=point['right'],gain=len(a['gain']),loss=0,new=0,calls=point['calls'])
for name in 'approval decision notices observers permutations actors wider stores activeclock payment terms direct subjects'.split():
    r=get(name)['arms']['ACDPF']
    assert not r['delta'],name
assert [len(get('continuity')['arms'][t]['loss']) for t in ('AH','AB')]==[32,8]
assert len(get('origin')['arms']['O']['loss'])==6 and len(get('listing')['arms']['ACDPFX']['gain'])==60
assert len(get('uncertain')['arms']['U']['loss'])==33
assert get('meter')['V']==get('meter')['A']and len(get('meter')['V'])==12
for item in get('cost').values():
    assert item['flags']['V']==item['flags']['ACDPF']
    assert item['delta']==median(item['ns']['ACDPF'])-median(item['ns']['V'])<20000000
ledger=get('ledger')['arms']
assert ledger['V']==ledger['A']
assert ledger['ACDPF']['n']==8448 and ledger['ACDPF']['more']['count']==832
assert all(not ledger['ACDPF'][k]['count']for k in ('financial','subjects','lost'))
assert ledger['ACDPF']['break']['n']==ledger['ACDPF']['fresh']['n']==0
assert ledger['ACDPFR']['fresh']['n']==128
paths=get('paths')['arms']
assert len(paths['V'])==32 and sum(len(r['ticks'])for r in paths['A'].values())==148
for k,row in paths['V'].items():
    y=paths['A'][k]
    assert row==dict(y,ticks=[[a,b,c,False,d]for a,b,c,_,d in y['ticks']])
    assert all(t[3]for tag in ('A','ACDPF')for t in paths[tag][k]['ticks'])
    assert all(type(e['calls'])is int for e in row['events'])
assert paths['V']['0/conditional']['path']=='QBX' and paths['L']['0/conditional']['path']=='QBP'
assert paths['ACDPF']['0/hold']['path']=='QQX'and paths['ACDPF']['0/release']['path']=='QQBP'
assert len(get('subjects')['base'])==780 and get('amounts')['arms']['ACDPF']['n']==576
assert get('reactivation')['arms']['V']==get('reactivation')['arms']['ACDPF']
repair=get('restoration')['arms']
assert repair['ACDPFNT']==repair['NT'] and len(repair['NT']['gain'])==140
for n in ('four','reply-four'):
    d=get(n)
    assert d['V']==d['ACDPF']and d['NT']==d['ACDPFNT']
speech=get('speakers')['arms']
assert not speech['ACDPF']['delta']and speech['Y']['delta']==speech['AY']['delta']
assert (len(speech['Y']['gain']),len(speech['Q']['loss']))==(9,12)
u=get('active-payment')['ACDPF']
assert not u['delta'] and u['sha256']==pin
assert [u['stats'][k] for k in ('n','first_order','second','unsupported','ack','retry','closed')]==[390,375,273,153,90,30,318]
assert get('payment')['arms']['FIR']['delta']==get('payment')['arms']['AFIR']['delta']
for k in ('integrated','history'):
    d=get(k)
    past=json.loads((b/'out'/(k+'-source.json')).read_bytes())
    assert d['pin']==pin and d['stats']==past['stats'] and d['digest']==scope['digest'](past['rows'])
assert get('active-history')['pin']==get('carry')['pin']==pin
same=get('locked')
assert same['chosen']==pin and same['revision']==freeze and same['source']==control
assert len(same['checks'])==8
for k,h in same['checks'].items():assert h==scope['digest'](get(k))
counts={'function-paths':1441,'bridges':695,'affected':69,'local-sites':1134,'item-sites':153,'coverage':661,'visits':6720,'history':243,'payments':864,'entry':2184}
for k,n in counts.items():assert len(tab(k))==n,k
assert {r['function']for r in tab('function-paths')}=={r['function']for r in csv.DictReader((b/'out/functions.csv').open())}
assert {r['variable']for r in tab('bridges')}=={r['variable']for r in csv.DictReader((b/'out/fields.csv').open())}
for row in tab('visits'):
    if row['arm']!='ACDPF':continue
    assert row['loss']==row['added_order']=='0'
    assert row['contacts_before']==row['contacts_after']and row['closed_before']==row['closed_after']
for row in tab('payments'):
    if row['arm']=='ACDPF':
        assert row['same_first']=='1' and row['flow_before']==row['flow_after']
        assert row['lost_ack']==row['lost_close']==row['lost_retry']=='0'
evidence={x.name:sha(x.read_bytes())for x in sorted(z.iterdir())if x.name!='verified.json'}
assert len(evidence)==56
manifest=dict(source=src,dist=dist,freezerev=freeze,control=control,trial=pin,selected='ACDPF',bytes=len(trial('ACDPF')),jobs=jobs,recipe=sha(doc),counts=counts,panels=panels,evidence=evidence)
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(manifest,sort_keys=True,indent=1)+'\n')
assert get('verified')==manifest
print('verified',len(jobs),len(evidence),pin,len(trial('ACDPF')))
VERIFY85
```

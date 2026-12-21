# Verify the v83 review and v84 decision

Run from the private ORO Git root with the v83 working files. The check compares the numbered file, source, distribution and submission record against their commits. It validates the linked build evidence, regenerates the proposed bytes in memory, compares changed methods and audit tables and checks the [manifest](out/verified.json). The [replay](replay.md) is the independent route for rebuilding the measurements in temporary storage. The verification command below is read-only. The original manifest was generated once with the additional Python argument `--write` after copying the measured JSON and CSV files from the study directory.

```bash
python3 -IB - <<'CHECK84'
import subprocess,re,sys,json,hashlib,ast,csv,collections
from pathlib import Path
assert sys.flags.isolated and sys.flags.dont_write_bytecode and __debug__
root=Path('forks/fork_4')
p=root/'analysis/v84-plan'
z=p/'out'
build=root/'analysis/v83-build/out'
freeze='c6ef3c2983418b843ef24f66ea56d4cd7919dad0'
source='4898cd879e8dae21c6542510bfe0342bf47c2d63'
dist='5ffba6ab9758649a6ffec84eaeb4b48e739ad1ae'
receipt='a8f8338140fbdd8baf7b5eda8203706d17a88c27'
def sha(b):return hashlib.sha256(b).hexdigest()
def get(k,d=z):return json.loads((d/(k+'.json')).read_bytes())
def rows(k):return list(csv.DictReader((z/(k+'.csv')).open()))
def pin(path,rev):
    b=path.read_bytes()
    assert b==subprocess.check_output(['git','show',rev+':'+str(path)])
    return b
src=pin(root/'agent_v83.py',freeze)
assert src==pin(root/'agent.py',source)==pin(root/'dist/agent.py',dist)
record=json.loads(pin(root/'agent_v83.json',freeze))
assert len(src)==899994 and sha(src)=='36baa0aa845d46ae12480a3dea3e8c262cc13f2b0c27ecc8b279e39ed6ae23a6'
assert sha(src)in str(record)
status=json.loads(pin(Path('notes/submissions/fork4-v83-ridge-hot2-2026-12-21/status.json'),receipt))
a=status['status']
assert a['state']=='ELIGIBLE'and a['is_closed']and a['success_count']==a['required_successes']==2 and a['final_score']==.7834
assert a['agent_version_id']==status['account']['racing_agent_version_id']=='06b296a7-bc62-7945-8000-11cf566ad291'
proof=json.loads(pin(build/'verified.json',freeze))
for k,v in proof['evidence'].items():assert sha((build/k).read_bytes())==v,k
raw=(p/'replay.md').read_bytes()
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",raw.decode(),re.M|re.S))
jobs=re.search("jobs='([a-z ]+)'",raw.decode())[1].split()
assert set(cells)=={'common',*jobs} and len(cells)==len(jobs)+1
for k,b in cells.items():compile(b,k,'exec')
scope={}
exec(cells['common'],scope)
trial=scope['trial']
study=get('search')
chosen=trial('CDAS')
h=sha(chosen)
assert len(chosen)==899972 and h=='3cc8613ccb4ff72199117bb085f788f7fa67f8ad36426312aa3963e88b6d513f'
for tag,row in study['arms'].items():assert (row['bytes'],row['sha'])==(len(trial(tag)),sha(trial(tag)))
def methods(buf):
    return {c.name+'.'+m.name:ast.dump(m) for c in ast.parse(buf).body if isinstance(c,ast.ClassDef)for m in c.body if isinstance(m,ast.FunctionDef)}
b=methods(src)
t=methods(chosen)
assert b.keys()==t.keys() and len(t)==1242
assert sorted(k for k in b if b[k]!=t[k])==study['changed']==['HrCore.deferred_offer','Runtime.act']
assert get('equivalence')['CDAS']['sha']==h
scan=get('origin-CDAS')
assert scan['sha256']==h and scan['static_checks_pass'] and not scan['team']['unique_unexplained_matches']
assert (scan['team']['comparisons'],scan['team']['distinct_peer_hashes'])==(216,201)
locked=get('locked')
assert locked['chosen']==h and len(locked['checks'])==8
for k,v in locked['checks'].items():assert scope['digest'](get(k))==v
iso=get('isolation')
assert iso['altered_prompts']==90 and iso['correct']==locked['checks']['envelopes']!=iso['incorrect']
expected={'holdout':(560,332,404,224,784,-8),'transfer':(416,160,248,128,640,0),'reserve':(216,90,144,72,288,9),'chains':(168,80,120,66,288,0),'envelopes':(90,54,72,39,108,0),'malformed':(84,32,36,24,84,0),'continuity':(104,50,56,48,212,2),'origin':(96,48,48,48,120,0)}
for k,(n,s,u,sales,contacts,dc)in expected.items():
    d=get(k)
    a0=d['arms']['V']
    a1=d['arms']['CDAS']
    assert a0['sha']==sha(src) and a1['sha']==h
    assert (a0['stats']['right'],a1['stats']['right'])==(s,u)
    assert a0['stats']['supported']==a1['stats']['supported']==sales
    assert a1['stats']['calls']-a0['stats']['calls']==dc
    assert a0['stats']['contacts']==a1['stats']['contacts']==contacts
    assert not a1['loss']and not a1['new']and len(a1['gain'])==u-s
    assert n==len(d['base'])==a0['stats']['closed']==a1['stats']['closed']
    for i,x in d['base'].items():
        y=a1['delta'].get(i,x)
        assert not x['false']and not y['false']and x['messages']==y['messages']and x['finished']and y['finished']
        if i not in a1['gain']:assert x['wire']==y['wire']and x['calls']==y['calls']
        else:
            assert x['path'].endswith('BP')and y['path']==x['path'][:-2]+'X'
            assert x['wire'][:-2]==y['wire'][:-1]and abs(x['calls']-y['calls'])<=1
    if k=='malformed':assert all(i.endswith('/direct')for i in a1['delta'])
assert len(get('chains')['arms']['ASX']['loss'])==40 and len(get('chains')['arms']['ASY']['loss'])==20
assert len(get('continuity')['arms']['CDASL']['loss'])==32 and get('continuity')['arms']['CDASM']['size']==900201
assert len(get('origin')['arms']['CDASO']['loss'])==6
for k in ('decision','permutations','notices','observers','wider','actors','stores','approval','chosen','direct','subjects','reactivation','activeclock'):
    assert not get(k)['arms']['CDAS']['delta'],k
for k,n in [('actors',72),('wider',42),('permutations',36),('notices',90),('observers',54)]:
    assert len(get(k)['arms']['Z']['loss'])==n
for k in ('decision','permutations','notices','observers'):
    assert get(k)['arms']['Z']['delta']==get(k)['arms']['CDASZ']['delta']
assert get('amounts')['arms']['V']==get('amounts')['arms']['CDAS']
assert get('terms')['arms']['CDAS']['ok']==48
for x,y in zip(get('wrapper')['V'],get('wrapper')['CDAS']):assert dict(x,events=y['events'])==y
ledger=get('ledger')['arms']
assert ledger['CDAS']['n']==4608 and ledger['CDAS']['new_pause']['count']==1692
assert not any(ledger['CDAS'][k]['count']for k in ('lost_pause','legacy_subject','financial'))
assert [ledger[k]['financial']['count']for k in ('ASX','ASY')]==[536,48]
for k in ('history','integrated'):
    r=get(k)
    orig=get(k+'-source',build)
    assert h==r['pin']and r['stats']==orig['stats']and r['digest']==scope['digest'](orig['rows'])
    assert all(v['reference']==v['candidate'] for v in orig['rows'].values())
assert get('active-history')['pin']==get('carry')['pin']==h
assert get('active-payment')['CDAS']['stats']['unsupported']==153
assert len(get('payment')['arms']['F']['loss'])==6
assert [get('restoration')['arms'][k]['wrong']for k in ('V','N','T','NT','CDASNT')]==[176,92,120,36,36]
for k in ('four','reply-four'):
    assert get(k)['V']==get(k)['CDAS'] and sum(not v['accept_if_new']for v in get(k)['CDASNT'].values())==4
counts={k:len(rows(k))for k in 'visits coverage entry history payments function-paths bridges affected local-sites item-sites'.split()}
assert list(counts.values())==[7992,574,1192,243,672,1441,694,67,1081,153]
for r in rows('visits'):
    if r['arm']=='CDAS':assert r['loss']==r['added_order']=='0'and r['contacts_after']==r['contacts_before']and r['closed_before']==r['closed_after']
assert all(r['same_first']=='1'for r in rows('payments'))
entries=collections.Counter(r['trial'] for r in rows('entry')if r['panel']=='transfer')
assert entries==dict(preserved=160,corrected=88,reset=72,row=72,wording=24)
ev={f.name:sha(f.read_bytes())for f in sorted(z.iterdir())if f.is_file()and f.name!='verified.json'}
report=dict(freezerev=freeze,source=source,dist=dist,receipt=receipt,control=sha(src),trial=h,bytes=len(chosen),recipe=sha(raw),jobs=len(jobs),counts=counts,evidence=ev)
if '--write'in sys.argv:(z/'verified.json').write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
else:assert report==get('verified')
print('verified',len(ev),h,counts)
CHECK84
```

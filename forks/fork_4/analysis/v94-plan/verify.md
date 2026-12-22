# Verify the v93 review and v94 decision

Run from the private repository root. This verifies the archived bytes, both build gates, the manifest, trace counts, physical controls and trial records without rewriting the executable files. When initially recording an experiment, use --write after the stdin dash to write its manifest. The ordinary invocation checks the committed manifest. See [the full experiments](replay.md) for reproduction.


```bash
python3 -IB - <<'VERIFY94'
from pathlib import Path
import ast,sys,subprocess,re,json,csv,hashlib
from collections import Counter
from statistics import median
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
p=root/'analysis/v94-plan'
z=p/'out'
def sha(x):return hashlib.sha256(x).hexdigest()
def get(p):return json.loads(p.read_bytes())
def read(n):return get(z/(n+'.json'))
def table(n):
    with (z/(n+'.csv')).open()as f:return list(csv.DictReader(f))
def git(rev,f):return subprocess.check_output(['git','show',rev+':'+str(f)])
def digest(x):return sha(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':')).encode())
doc=(p/'replay.md').read_bytes()
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc.decode(),re.S|re.M))
assert len(cells)==16
for k,b in cells.items():ast.parse(b,filename=k)
env=dict()
original=sys.argv[:]
sys.argv[:]=['-', 'verify']
exec(cells['common'],env)
sys.argv[:]=original
base=env['v93']
pin=sha(base)
built,frozen=env['built'],env['frozen']
b=env['b93']
mark=get(b/'out/verified.json')
assert git(built,b/'out/verified.json')==(b/'out/verified.json').read_bytes()
for name,h in mark['recipes'].items():assert sha((b/name).read_bytes())==h
for name,h in mark['evidence'].items():assert sha((b/'out'/name).read_bytes())==h
for f in (root/'agent_v93.json',root/'dist/gate-v93.json'):assert git(frozen,f)==f.read_bytes()
assert get(root/'agent_v93.json')['build_commit']==built
assert (root/'dist/gate-v93.json').read_bytes()==(b/'out/gate.json').read_bytes()
assert get(b/'out/gate.json')['compared']==537
assert read('graph')['counts']==dict(access=5331,bindings=20741,functions=1441,fields=696,dispatch=5854,receivers=6095,observed=1876,observed_calls=1325)
for k,n in {'function-paths':1441,'bindings':20741,'bridges':696,'critical':1830,'cart-bindings':241,'cart-sites':696,'links':688,'resolved':696,'local-sites':1474,'edit-sites':1105,'terminal':697,'edit-callers':8,'branch-log':1662,'visits':2832,'strata':323,'legacy-changes':64,'coverage':9}.items():assert len(table(k))==n,k
assert len({r['method']for r in table('links')})==409 and len({r['variable']for r in table('links')})==32
assert len(read('differences')['access']['added'])==3 and read('differences')['dispatch']['removed']==[dict(caller='CartLines.basket_effect',implementation='Runtime.step',kind='property',count=1)]
assert [r['line']for r in table('role-alias')if r['kind']=='write']==['16341','16343']
assert read('role-tests')['V']==read('role-tests')['SP']
miss=[r for r in table('terminal')if r['mode']=='single'and r['verdict']=='false_decline']
assert Counter(r['plan_return']for r in miss)=={'11665':12,'11680':18,'11686':12,'11725':4,'11730':66,'11742':2,'11757':1}
assert len(miss)==115 and sum(r['defect']=='attribute'for r in miss)==88
assert all(int(r['different'])==1 for r in miss if r['plan_return']=='11730')
assert read('edit-policy')['single/different']['counts']['correct_order']==13
assert Counter(r['mode']for r in table('edit-sites'))==dict(single=760,group=345)
trial=env['propose94']('SP')
chosen=read('candidates')['SP']
assert len(trial)==899923 and sha(trial)==chosen['sha']=='22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da'
assert len(trial.decode().encode())==chosen['size'] and chosen['usable']==76
for k,v in read('candidates').items():
    raw=env['propose94'](k)
    assert sha(raw)==v['sha'] and len(raw)==v['size']
    region=raw[raw.index(b'  def basket_effect('):raw.index(b'  def basket_owners(')]
    assert sha(ast.dump(ast.parse('class Holder:\n'+region.decode())).encode())==v['syntax']
def methods(raw):return {c.name+'.'+f.name:ast.dump(f) for c in ast.parse(raw).body if isinstance(c,ast.ClassDef)for f in c.body if isinstance(f,ast.FunctionDef)}
left,right=methods(base),methods(trial)
assert left.keys()==right.keys() and [k for k in left if left[k]!=right[k]]==['CartLines.basket_effect']
peer=read('origin-SP')
assert peer['sha256']==sha(trial) and peer['static_checks_pass'] and peer['team']['comparisons']>=227 and not peer['team']['unique_unexplained_matches']
assert len(read('timing'))==24
for r in read('timing').values():assert r['delta']==median(r['ns']['SP'])-median(r['ns']['V'])<20000000
assert len(read('retained'))==12
for job,report in read('retained').items():
    assert report
    for name,h in report.items():
        template=(root/'analysis/v91-plan/out'/name).read_bytes()
        candidate=get(root/'analysis/v91-plan/out/verified.json')['candidate']['sha']
        x=template.replace(candidate.encode(),sha(trial).encode())
        x=re.sub(rb'("(?:size|bytes)": )899998(?=[,\n}])',lambda m:m[1]+str(len(trial)).encode(),x)
        assert sha(x)==h,(job,name)
for name in ('currency','shelves'):assert read(name)==env['study93'](name)
assert len(read('protect')['delta'])==8 and all(k.endswith('/omit')for k in read('protect')['delta'])
assert read('protect')['boundaries']==digest(env['earlier93']('boundaries-source')['trial'])
assert all(len(a)==88 for a in read('snapshots').values())
assert len(read('branch-visits')['V'])==len(read('branch-visits')['SP'])==52
arms=read('arms')
assert len(arms['base'])==176
for t,r in arms['arms'].items():
    assert sha(env['propose94'](t))==r['sha'] and digest(arms['base']|r['delta'])==r['digest']
assert [arms['arms'][t]['stats']['incorrect']for t in ('V','S','P','SP','A','L')]==[80,44,44,8,24,24]
assert [arms['arms'][t]['stats']['sale']for t in ('V','SP','SPF')]==[40,40,32]
assert not (arms['arms']['S']['delta'].keys() & arms['arms']['P']['delta'].keys())
assert arms['arms']['SP']['delta']==arms['arms']['S']['delta']|arms['arms']['P']['delta']
novel=read('novel')
assert len(novel['base'])==800 and len(novel['trial']['delta'])==488
assert digest(novel['base']|novel['trial']['delta'])==novel['trial']['digest']
assert novel['control']==dict(n=800,sale=80,incorrect=424,repair=32,unproven=48,unknown=128,calls=5586,messages=744,unfinished=0)
assert novel['trial']['stats']==dict(n=800,sale=80,incorrect=64,repair=64,unproven=0,unknown=128,calls=7330,messages=336,unfinished=0)
for k,r in novel['trial']['delta'].items():
    a=novel['base'][k]
    assert r['closed'] and r['contacts']<=a['contacts']and('P'not in r['path']or'P'in a['path'])
    i=next(i for i,e in enumerate(r['wire'])if e['code']=='B')
    assert a['wire'][:i+1]==r['wire'][:i+1]and a['stream'][:3]==r['stream'][:3]
assert sum(r['n']for r in read('prior').values())==2140
for k,r in read('prior').items():
    assert r['original']==env['study93']('prior')[k]['actual']
    for name,a in r['before'].items():
        t=r['delta'][name]
        if name in r['visible']:assert a['path']=='BQP' and t['path']=='BX'
        else:assert dict(t,events=a['events'])==a
assert sum(len(r['visible'])for r in read('prior').values())==32
for name in ('full','independent','new'):
    r=read(name)
    if name=='new':a=env['earlier93']('new-source')['rows']
    else:
        p0=env['study93'](name)
        a=p0['base']|p0['arms']['KSO']['delta']
    delta=r['result']['delta']if name=='full'else r['delta']
    assert digest(a|delta)==r['digest']
    assert all(t['contacts']<=a[k]['contacts']and(t['closed']or not a[k]['closed'])for k,t in delta.items())
assert read('full')['result']['stats']==dict(n=1136,unsafe=48,supported=232,miss=0,restored=56,uncertain=216,closed=1120,calls=10360,contacts=400)
assert read('independent')['result']==dict(n=720,unsafe=24,support=192,restored=72,unfinished=24,calls=6624,messages=312)
assert read('new')['result']==dict(n=624,invalid=48,support=144,miss=0,verified=24,inspect=96,inspect_sent=24,unfinished=0,calls=6184,messages=240)
report=dict(source=mark['source'],build=built,archive=frozen,control=mark['identity'],candidate=chosen,selected='SP',release='hold',paid=False,submitted=False,recipe=sha(doc),evidence={f.name:sha(f.read_bytes())for f in sorted(z.iterdir())if f.name!='verified.json'})
assert len(report['evidence'])==44
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
assert report==read('verified')
print('v93',pin,len(base),'v94 trial',sha(trial),len(trial),len(report['evidence']))
VERIFY94
```

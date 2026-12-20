# fork_4 v56 implementation and reproduction

From private/oro, run only the first two blocks together to verify preserved evidence. Regeneration requires a separate clean checkout at the v56 plan with the historical inputs available. Run remaining blocks in the same shell in order using an empty scratch location. Commit only the reconstructed source before the first public check and verify the recorded source commit. Commit the distribution and verified build records before the second public comparison. Creation of the archive requires an unused version number and the exact reviewed inputs. Public files and timing can change independently.

## Physical paths and pins

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v56-build
mkdir -p "$plan/out"
common=$(cat <<'COMMON'
from pathlib import Path
import sys,json,re,runpy,hashlib
from collections import Counter
from functools import cache
from unittest.mock import patch
p=Path('forks/fork_4/analysis/v31-plan').resolve()
sys.path.insert(0,str(p.parent/'v29-plan'))
import candidate29 as v
v.BASE='9b1bb204b2123e85e2e34b4bcb93ed6fa86e7988'
v.PIN='08cadfbfefd6c5798fa8c40c1b4dfd81e9c2478950ae17de92a7c3108dccf7df'
v.LAB=Path('/tmp/oro-f4-v1/v56-build')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v56-plan'
bundle_parts=v.LAB/'records'
bundle_parts.mkdir(exist_ok=True)
def bundled(k):return k.startswith(('chosen-matrix-','final-matrix-','legacy-'))
def save(k,data):
    dest=bundle_parts
    (dest/(k+'.json')).write_text(json.dumps(data,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def block(tag,d='v30-plan'):
    raw=(p.parent/d/'replay.md').read_text()
    return raw.split("<<'"+tag+"'\n",1)[1].split('\n'+tag+'\n',1)[0]
def body(n):
    raw=(p.parent/'v30-plan/replay.md').read_text()
    return re.findall(r"<<'BODY'\n(.*?)\nBODY",raw,re.S)[n]
@cache
def base():
    raw=v.c.git(v.BASE,'agent_v55.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v55.py',))
    return raw.decode()
v.base=base
def chosen(name):return out('chosen-'+name)
@cache
def records32():return out('families','v32-plan')
def result(key):return records32()[key] if bundled(key) else out(key,'v32-plan')
def profile(label):return v.c.info(variant(label))
def digest(obj):return hashlib.sha256(json.dumps(obj,sort_keys=True,default=sorted).encode()).hexdigest()

import study29 as s
def prior32(name):return out(name,'v32-build')
def saved(key):return out(key,'v33-plan')
def keep(key,data):(work/'out'/(key+'.json')).write_text(json.dumps(data,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def source32(key):
    if key.startswith('build-'):return prior32('fresh-'+key[6:])['source']['digest']
    return result('verified')['records'][key]['selected']

def physical33(name):return out(name,'v33-build')
def report(key):return out(key,'v34-plan')
def write_json(key,data):keep(key,data)
@cache
def currentref():return saved('verified')
def previous_digest(key):
    if key.startswith(('planned-','novel-')):
        return physical33(key.replace('novel-','fresh-',1))['source']['digest']
    return currentref()['records'][key]['selected']
from collections import defaultdict
import lzma,copy,csv,itertools,subprocess
from types import SimpleNamespace
def physical34(k):return out(k,'v34-build')
def given(k):return out(k,'v35-plan')
def past(k):return out(k,'v34-race58')
def norm35(x):return json.loads(json.dumps(x,default=sorted))
def load35(arm):
    import dispatch27 as d
    return d.h.load(v.write(arm))
race=Path('winners/research/race58-2026-12-19')
sim=Path('notes/race52-57-simulation-Codex')
sys.path.insert(0,str(p.parent/'v27-plan'))

def audit(k):return out(k,'v35-build')
def results(k):return out(k,'v36-plan')
def dump(k,x):keep(k,x)

def proof(k):return out(k,'v36-build')
def study(k):return out(k,'v37-plan')
def frozen(k):return out(k,'v37-build')
def review(k):return out(k,'v38-plan')
def physical38(k):return out(k,'v38-build')
def current39(k):return out(k,'v39-plan')
prior_arm='PO'
historical_slot='CVLGEJRTH'
b=p.parent/'v55-build'
build='404ddaf224347e2b9da3c6ab52f5455ec0cbab07'
def write39(k,x,folder=b/'out'):
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v39-build')
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}

pin=v.PIN
archive=v.c.FORK/'agent_v55.py'
def check56():
    src=base().encode()
    assert v.c.git(build,'agent.py')==v.c.git(build,'dist/agent.py')==src
    assert tested55('verified')['identity']['sha256']==v.PIN and len(src)==899969
    for name in ('agent_v55.json','dist/gate-v55.json'):
        raw=v.c.git(v.BASE,name)
        assert raw==(v.c.FORK/name).read_bytes()
    assert json.loads(archive.with_suffix('.json').read_bytes())['build_commit']==build
    assert v.c.git(build,'analysis/v55-build/out/verified.json')==(b/'out/verified.json').read_bytes()
    return dict(sha256=v.PIN,freeze=v.BASE,build=build,bytes=len(src))
def trial(k):return out(k,'v40-plan')

def tested40(k):return out(k,'v40-build')
def trial41(k):return out(k,'v41-plan')

def tested41(k):return out(k,'v41-build')
def trial42(k):return out(k,'v42-plan')

def tested42(k):return out(k,'v42-build')
def trial43(k):return out(k,'v43-plan')

def tested43(k):return out(k,'v43-build')
def trial44(k):return out(k,'v44-plan')

def tested44(k):return out(k,'v44-build')
def trial45(k):return out(k,'v45-plan')

def tested45(k):return out(k,'v45-build')
def trial46(k):return out(k,'v46-plan')

def tested46(k):return out(k,'v46-build')
def trial47(k):return out(k,'v47-plan')

def tested47(k):return out(k,'v47-build')
def trial48(k):return out(k,'v48-plan')
def tested48(k):return out(k,'v48-build')
def trial49(k):return out(k,'v49-plan')
def tested49(k):return out(k,'v49-build')
def trial50(k):return out(k,'v50-plan')
def tested50(k):return out(k,'v50-build')
def trial51(k):return out(k,'v51-plan')
def tested51(k):return out(k,'v51-build')
def trial52(k):return out(k,'v52-plan')
def tested52(k):return out(k,'v52-build')
def trial53(k):return out(k,'v53-plan')
def tested53(k):return out(k,'v53-build')
def trial54(k):return out(k,'v54-plan')
def tested54(k):return out(k,'v54-build')
def trial55(k):return out(k,'v55-plan')
def tested55(k):return out(k,'v55-build')
def trial56(k):return json.loads((work/'out'/(k+'.json')).read_bytes())
plan='d5a486acdb1d694615d98928df38db6e85fc72e7'
arm='R'
pin='dca03ace143af28beeebb90247693fc408fddce61879e445ec615c40cf496b67'
b56=p.parent/'v56-build'
def tested56(k):return out(k,'v56-build')
def write56(k,data):(b56/'out'/(k+'.json')).write_text(json.dumps(data,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==pin and len(raw)==899379
    return raw.decode()
@cache
def variant(code):
    if code=='base':return base()
    assert code==arm
    return actual(files['source'])
v.variant=variant
def materialize():
    assert check56()==trial56('capacity')['reference']
    for f in ('replay.md','out/verified.json','out/capacity.json'):
        assert v.c.git(plan,'analysis/v56-plan/'+f)==(work/f).read_bytes()
    ns=globals().copy()
    program=block('VARIANTS','v56-plan')
    exec(program[:program.index('tags={}')],ns)
    for part in ('A','B'):
        assert v.c.info(ns['patch56'](part))==trial56('capacity')['arms'][part]
    result=ns['patch56'](arm)
    compile(result,'agent.py','exec')
    assert trial56('verified')['selected']==arm and v.c.info(result)==trial56('verified')['candidate'] and v.c.info(result)['sha256']==pin
    return result
COMMON
)
measure56() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
```

## Check saved observations

```bash
measure56 <<'VERIFY'
def confirm56():
    checks={}
    for label in files:
        evidence=trial56('equivalence')
        assert tested56('expressions-'+label)==dict(evidence,file=label,pin=pin,implementations={'R':evidence['implementations']['R']})
    checks['expressions']=evidence['implementations']['R']
    for job in ['adverse','units','pressure','late','receipt','supplied','receipts','independent','history','integrated','housed','unseen','panels','independent56']:
        a=tested56(job+'-source')
        assert a==tested56(job+'-distribution') and a['pin']==pin,job
        checks[job]=dict(n=len(a.get('rows',a.get('episodes',a.get('proofs',{})))),digest=digest(a))
        if job=='receipts':assert a==trial56(job+'-'+arm) and len(a['episodes'])==74 and a['counts']['exact']==65
        elif job=='panels':
            assert set(a['proofs'])=={k+'-R' for k in 'boundary bounds cache change-wording checkout claim context continuity cross delivery dialogue dispatch drift extension fault follow forms grant groups interrupt invoice later matched mix nested neutral notice numeric old permutations recover retry reversion routes shadow step study46 study47 study48 study49 study50 syntax uncertain undo authority close deep separate study51 study52 both slots turns cartread study53 wide cartflow cartlog choice track aliases census study54 live branch ahead lineage dtype'.split()}
            for key,proof in a['proofs'].items():assert digest(trial56(key))==proof['digest']
        elif job not in ('history','integrated','independent56'):assert dict(a,pin=v.PIN)==tested55(job+'-source'),job
    for job in ('history','integrated'):
        previous=tested55(job+'-source')['rows']
        record=tested56(job+'-source')['rows']
        ref=trial56('history-'+arm)['results'][job]['rows']
        assert set(previous)==set(record)==set(ref) and len(record)==(703 if job=='integrated' else 578)
        totals=defaultdict(Counter)
        for k,r in record.items():
            task,mode=k.split('/')
            x,y=r['base'],r['candidate']
            assert x==previous[k]['candidate'] and not y['faults'] and ref[k]==[digest(x),digest(y)]+([y] if x!=y else [])
            assert x==y
            if y['stop']=='order' and r['approval']:assert y['approved']
            totals[mode].update(n=1,diff=x!=y,orders=y['verdict']=='correct_order',refusals=y['verdict']=='correct_decline',miss=y['verdict']=='false_decline',open=y['verdict']=='unfinished',steps=y['steps']-x['steps'],contacts=y['messages']-x['messages'])
        assert totals==tested56(job+'-source')['stats'] and totals==trial56('history-'+arm)['results'][job]['stats']
        if job=='integrated':assert totals['single']==dict(n=540,diff=0,orders=331,refusals=88,miss=115,open=6,steps=0,contacts=0)
        checks[job]['stats']=totals
    for name,n in [('independent56',282),('seller',420),('reserve',228),('twins',240),('payment',108),('warnings',216)]:
        r=tested56(name+'-source')
        assert r==tested56(name+'-distribution') and r['pin']==pin and len(r['rows'])==n
        if name in ('independent56','seller'):
            assert dict(r,pin=v.PIN)==tested56(name+'-base')
        else:assert r==trial56(name+'-'+arm)
        checks[name]=dict(n=n,digest=digest(r))
    assert tested56('seller-source')['stats']['all']==dict(n=420,initial=378,done=360,extra=318,repeat=314,exit=46)
    assert len(tested56('panels-source')['proofs'])==68
    worlds=trial56('coverage')
    assert len(worlds['rows'])==540 and len(worlds['mixed'])==816
    assert sorted(Counter(v['world'] for v in worlds['rows'].values()).values())==[30]*18
    for label in files:
        observed=tested56('integrated-'+label)['rows']
        assert all(digest(observed[k+'/single']['candidate'])==r['shown'] for k,r in worlds['rows'].items())
    assert all(not r['changed'] and not r['lost'] for r in worlds['mixed'].values())
    return checks
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def verify_fresh(label):
    rec=tested56('fresh-'+label)
    assert rec['label']==label and rec['pin']==pin and rec['hits']['path'] and len(rec['cases'])==570
    assert not rec['changes'] and rec['cases']==tested55('fresh-source')['cases']==trial56('fresh-'+arm)['cases']
    assert rec['counts']==tested55('fresh-source')['counts']
    return dict(cases=len(rec['cases']),stats=rec['counts'],digest=digest(rec['cases']))
def check_kept(data):
    s=block('RETAINED','v35-plan')
    ns=dict(globals())
    exec(s[s.index('def substitute'):s.index('m.read=')]+s[s.index('def compare_retained'):s.index("save('legacy-")],ns)
    prior=report('chosen-legacy')
    assert len(prior)==34
    for job,x in prior.items():
        ns['compare_retained'](job,x,data['matrix:'+job])
source='9a849f5152fe4f4336bdc9944b34b671cbbe7855'
def verify56build():
    assert materialize()==actual(files['source'])
    g=tested56('gate')
    assert g['ok'] and g['compared']>=482 and g['source_bytes']==g['artifact_bytes']==899379<g['limit_bytes']==900000
    assert g['artifact_sha256']==pin and g['artifact']=='forks/fork_4/dist/agent.py'
    assert g['agent_main'] and g['similarity_ok'] and g['size_ok'] and not any(g[k] for k in ('identity_findings','security_faults','team_identity','explanatory_text'))
    assert v.c.git(source,'agent.py')==actual(files['source']).encode()==actual(files['distribution']).encode()
    versions=sorted(int(t.stem[7:]) for t in v.c.FORK.glob('agent_v*.py') if int(t.stem[7:])<56)
    assert len(versions)==51 and versions[-1]==55
    priorfiles=[str(v.c.FORK/file) for n in versions for file in (f'agent_v{n}.py',f'agent_v{n}.json',f'dist/gate-v{n}.json')]
    subprocess.run(['git','diff','--exit-code',plan,'--',str(work),*priorfiles],check=True)
    ns=globals().copy()
    exec(block('PEER_CHANGES','v56-build').split("write56('peer-change'")[0],ns)
    assert ns['peers56']()==tested56('peer-change')
    stats={};timed={}
    reference=trial56('jobs-'+arm)
    previous=trial56('controls-'+arm)
    for label in files:
        rr=tested56('jobs-'+label);ctrl=tested56('controls-'+label)
        assert sorted(rr)==wanted() and len(ctrl)==45
        assert sum(x.get('rows',0) for x in rr.values())==18328
        for kind,x in rr.items():
            assert x['job']==kind and x['file']==label and x['sha256']==pin and any(x['hits'].values())
            if kind not in ctrl:
                expected=reference[kind]
                assert (x['rows'],x['digest'])==(expected['rows'],expected['digest'])
                continue
            data=ctrl[kind]
            assert x['digest']==digest(data)
            if kind.startswith('matrix:kept-'):assert data['sha256']==pin and data==previous[kind]
            elif kind=='check:static':assert data['sha256']==pin and data['static_checks_pass'] and not data['team']['unique_unexplained_matches']
            elif kind in ('audit:timing','check:limits'):
                row=data if kind=='audit:timing' else data['result']
                exp=previous[kind]
                assert data['sha256']==pin and not row['needs_review'] and (row['digests']==exp['digests'] if kind=='audit:timing' else row['results']==exp['result']['results'])
            else:assert data==previous[kind],kind
        check_kept(ctrl)
        timed[label]=dict(deltas=ctrl['audit:timing']['medians'],limit=ctrl['check:limits']['result']['median_ms'])
        extra={}
        for job in 'GRID CHAIN REPEAT edge cross TYPES ORDERS TAILS GROUPS FRESHPO SPECIFICT RACE SHAPES NOTICES'.split():
            obj=tested56('extra-'+label+'-'+job)
            assert obj['pin']==pin and obj['hits']['path'] and obj['file']==label and obj['job']==job and obj['proof']
            if job not in ('GRID','SPECIFICT','RACE','SHAPES','FINISH','NOTICES'):
                for k,content in obj['proof'].items():assert digest(review(k))==content
            if job=='RACE':assert obj['proof']=={'race-PO':'fcf9bf3f9b4c898cb2be99c7c6269a4ec66564d5fafcdca93e0a57c2c88c60a0'}
            else:assert obj['proof']==tested55('extra-'+label+'-'+job)['proof']
            extra[job]=obj['proof']
        extra['fresh']=verify_fresh(label)
        assert tested56('fresh-'+label)['cases']==tested56('fresh-source')['cases']
        initial=tested56('stability-'+label)
        audit_rows=tested56('repeat-checks')['runs']
        repeat=tested56('stability-repeat-'+label)
        assert initial['label']==label and initial['pin']==pin and len(initial['runs'])==3
        for i,row in enumerate(initial['runs']):
            first=audit_rows[label+'-'+str(i)]
            assert row['full']==first['digest'] and row['outcomes']==repeat['runs'][0]['outcomes'] and row['wire']==repeat['runs'][0]['wire']
            assert audit_rows['repeat-'+label+'-'+str(i)]==dict(digest=repeat['runs'][i]['full'],changes={})
            assert not first['changes'] and row==repeat['runs'][0]
        solo=tested56('isolated-request')
        assert set(solo)=={'base','source','distribution'}
        for name,run in solo.items():
            assert run['sha256']==(v.PIN if name=='base' else pin) and list(run['counts'].values())==[50]
            assert list(run['unique'].values())==[tested56('repeat-checks')['case76']]
        assert repeat['label']==label and repeat['pin']==pin and len(repeat['runs'])==3
        assert all(r==repeat['runs'][0] and r['full']==ctrl['matrix:kept-challenge']['observed'] and r['n']==153 for r in repeat['runs'])
        extra['stability']=repeat['runs']
        stats[label]=dict(jobs=len(rr),families=146,rows=18328,inherited=34,controls=11,extra=extra,
            observed={k:x['digest'] for k,x in rr.items() if k not in ('audit:timing','check:limits','check:static')})
    reruns=tested56('timing')
    for label in files:
        assert len(reruns[label])==2
        for items in reruns[label]:
            for job in ('audit:timing','check:limits'):
                old=tested56('controls-'+label)[job]
                rec=items[job]
                assert old==reruns[label][0][job] and rec['sha256']==pin
                if job=='audit:timing':assert not rec['needs_review'] and rec['digests']==old['digests']
                else:assert not rec['result']['needs_review'] and rec['result']['results']==old['result']['results']
    reports={}
    for phase in ('busy','repeat'):
        samples=tested56('clock-'+phase)
        assert samples['pin']==pin and samples['control']==v.PIN and len(samples['samples'])==12
        assert len(set(m['identity'] for row in samples['samples'] for m in row['probes'].values()))==1
        assert len(samples['keys'])==8
        from statistics import median
        for label in files:
            for field in ('wall','cpu'):
                diffs=[row['probes'][label][field]-row['probes']['base'][field] for row in samples['samples']]
                assert median(diffs)==samples['deltas'][label][field]
        reports[phase]=samples['deltas']
    assert stats['source']==stats['distribution']
    for label in files:
        assert tested56('repeat-offers')[label]==[tested56('jobs-'+label)['new:offers']]*3
    assert all(tested56('repeat-group-'+str(i))==tested56('jobs-distribution')['matrix:kept-groups17'] for i in [1,2,3])
    return dict(identity=dict(**profile(arm),arm=arm,source=source,previous=versions,base=v.PIN,plan=plan,compared=g['compared']),
        paths=stats,results=confirm56(),resources=timed,paired=reports,release='hold',paid=False,submitted=False,
        evidence={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((b56/'out').glob('*.json')) if f.stem!='verified'})
if not set(sys.argv[1:])&{'--write','--freeze'}:
    assert norm35(verify56build())==tested56('verified')
    print('verified',pin)
VERIFY
```

## Materialize the exact plan

```bash
measure56 <<'INSTALL'
assert all(f.read_bytes()==base().encode() for f in files.values())
assert trial56('verified')['control']==check56()
for name,sha in trial56('verified')['evidence'].items():assert hashlib.sha256((work/'out'/name).read_bytes()).hexdigest()==sha
result=materialize()
files['source'].write_bytes(result.encode())
print(v.c.info(actual(files['source'])))
INSTALL
```

## Run the standard public comparison

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v56-build'
lab=Path('/tmp/oro-f4-v1/v56-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='dca03ace143af28beeebb90247693fc408fddce61879e445ec615c40cf496b67'
    assert raw==prior.committed('HEAD',root/'agent.py') and len(raw)<900000
    prior.PIN=hashlib.sha256(raw).hexdigest()
    return raw.decode()
with patch.multiple(prior,HERE=stage,actual=actual,fingerprint=controls29.stable_peer):
    prior.run()
assert actual(root/'agent.py')==actual(root/'dist/agent.py')
g=json.loads((stage/'out/build.json').read_bytes())
assert g['ok'] and g['artifact_sha256']==hashlib.sha256((root/'agent.py').read_bytes()).hexdigest()
if stage.name=='build':
    (b/'out').mkdir(exist_ok=True,parents=True)
    (b/'out/gate.json').write_bytes((stage/'out/build.json').read_bytes())
print(g['compared'],g['similarity_worst_unpublished'])
BUILDER
)
python3 -IB -c "$program" build
```

## Retained families, original traces and shared controls

```bash
joblist=$(measure56 <<'JOBS'

def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')

print('\n'.join(wanted()))
JOBS
)
loader=$(cat <<'LOADER'

def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
import re, tempfile
from collections import Counter
prior_arm='X'
profile=cache(profile)
def substitute42(r,tag):
    new=profile(tag)
    if type(r)==list:return [substitute42(x,tag) for x in r]
    if type(r)==dict:
        data={substitute42(k,tag):substitute42(z,tag) for k,z in r.items()}
        for k in ('bytes','usable'):
            if k in data and data.get('sha256') in (v.PIN,new['sha256']):
                data[k]=(new if data['sha256']==new['sha256'] else profile('base'))[k]
        return data
    return {prior_arm:tag,prior_arm+'-single':tag+'-single',prior_arm+'-group':tag+'-group',
        'ef8d07fcf418a8afb748a46eb58de87ee9b78f5700cc086e6e4012a98f16da3b':v.PIN,v.PIN:new['sha256'],'v54':'v55'}.get(r,r)

label,kind=sys.argv[1:3]
target=files[label]
raw=actual(target)
root=v.LAB/label
root.mkdir(exist_ok=True,parents=True)
v.LAB=root/kind
v.LAB.mkdir(exist_ok=True)
sys.argv[1:]=[kind.split(':')[-1]]
hits=Counter()
write0=v.write
def choose(code,folder=None):
    if code==arm:
        hits['path']+=1
        if kind=='audit:coverage':(root/kind/'witness').touch()
        return target
    if code=='base':return archive
    return write0(code,folder)
def measure(code):
    if code==arm:
        hits['text']+=1
        return target.read_text()
    return variant(code)
v.write,v.variant=choose,measure
captured={}
def save(k,r):captured[k]=json.loads(json.dumps(r,default=sorted))
def runme(program):
    ns=globals().copy()
    exec(compile(program,'<v56-replay>','exec'),ns)
group,job=kind.split(':')
key=kind.replace(':','-')
if key in given('retained'):
    sys.argv[1:]=[kind,arm]
    reader=block('READER','v35-plan')
    program=reader.split('if digest(after)!=expected:')[0]+"""
if digest(after)!=expected:summary['after']=after
save(key,summary)
"""
    runme(program)
    found=next(iter(captured.values()))
    expected=trial56('jobs-R')[kind]
    if found['digest']!=expected['digest']:
        record('discrepancy',found,root/kind)
    assert found['n']==expected['rows'] and found['sha256']==pin and found['digest']==expected['digest'],kind
    if 'after' in found:
        assert found['after']==trial42('deltas')['KUFG/'+kind]['after']
    summary=dict(rows=found['n'],digest=found['digest'])
elif group=='matrix':
    sys.path.insert(0,str(p.parent/'v28-plan'))
    import carry28
    old=carry28.old.v
    make,prior_variant=old.write,old.variant
    def load_legacy(code,folder=None):
        if code==arm:
            old.variant(code)
            return choose(code)
        return make(code,folder)
    def named(code):
        return measure(arm) if code==target.stem else prior_variant(code)
    sys.argv[1:]=[job,arm]
    with patch.multiple(old,write=load_legacy,variant=named):
        runme(block('RETAINED','v35-plan'))
    found=next(iter(captured.values()))
    assert found['sha256']==pin
    summary=dict(digest=digest(found))
    record('evidence',found,root/kind)
else:
    sys.argv[1:]=[kind,arm]
    runme(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v55')").replace("extra='revised_fields","extra='view_due approved_scope verify_receipt exact_aisles rescue_log rejected_variant revised_fields").replace("methods='amend","methods='wire_reply read_reply recorded approval_scope send_allowed check_duties rescue_scoped basket_owners recall_products rescue_room rescue_receipt rescue_plan rescue_restore rescue_checkout rescue_empty grouped_reply same_variant switched_variant amend"))
    assert list(captured)==['final-'+key],captured.keys()
    found=captured['final-'+key]
    if kind=='audit:coverage':
        assert (root/kind/'witness').is_file()
        hits['worker']=1
    if kind=='check:static':
        assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
    else:
        expected=substitute42(tested55('controls-source')[kind],arm)
        if kind in ('audit:timing','check:limits'):
            t=found if job=='timing' else found['result']
            assert not t['needs_review'] and (t['digests']==expected['digests'] if job=='timing' else t['results']==expected['result']['results'])
        elif found!=trial56('controls-'+arm)[kind]:
            record('discrepancy',found,root/kind)
            raise AssertionError((kind,digest(found),digest(expected)))
    record('evidence',found,root/kind)
    summary=dict(digest=digest(found))
assert hits['path'] or hits['worker'] or kind=='audit:index' and hits['text'],(kind,hits)
assert target.read_text()==raw
record('observed',dict(file=label,job=kind,sha256=pin,hits=hits,**summary),root/kind)
LOADER
)
run_physical56() {
  local label="$1" job="$2" log="/tmp/oro-f4-v1/v56-build/$1-$2.log"
  measure56 "$label" "$job" <<<"$loader" > "$log" 2>&1 || { echo "failed $label $job"; tail -8 "$log"; return 1; }
}
export -f measure56 run_physical56
export common loader

for label in source distribution;do
    printf '%s\n' "$joblist" | grep -Ev '^(audit:timing|check:limits)$' | xargs -P 3 -n1 bash -c 'run_physical56 "$0" "$1"' "$label"
done
```

## Additional retained families, independent cases and repeats

```bash
(
set -euo pipefail
plan=forks/fork_4/analysis/v56-build
mkdir -p "$plan/out"
common=$(cat <<'COMMON'
from pathlib import Path
import sys,json,re,runpy,hashlib
from collections import Counter
from functools import cache
from unittest.mock import patch
p=Path('forks/fork_4/analysis/v31-plan').resolve()
sys.path.insert(0,str(p.parent/'v29-plan'))
import candidate29 as v
v.BASE='020dc4a2a7209a999ab64622217e58276df402bd'
v.PIN='4a407609cebd14bb64905ae9917d846b5ac697847535a9607491c82b9f2ead46'
v.LAB=Path('/tmp/oro-f4-v1/v56-build')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v38-plan'
bundle_parts=v.LAB/'records'
bundle_parts.mkdir(exist_ok=True)
def bundled(k):return k.startswith(('chosen-matrix-','final-matrix-','legacy-'))
def save(k,data):
    dest=bundle_parts
    (dest/(k+'.json')).write_text(json.dumps(data,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def block(tag,d='v30-plan'):
    raw=(p.parent/d/'replay.md').read_text()
    return raw.split("<<'"+tag+"'\n",1)[1].split('\n'+tag+'\n',1)[0]
def body(n):
    raw=(p.parent/'v30-plan/replay.md').read_text()
    return re.findall(r"<<'BODY'\n(.*?)\nBODY",raw,re.S)[n]
@cache
def base():
    raw=v.c.git(v.BASE,'agent_v37.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v37.py',))
    return raw.decode()
v.base=base
edits=json.loads((work/'trials.json').read_text())
@cache
def compact38(text):
    checked=Path('/tmp/oro-f4-v1/v38-plan/K.py')
    if text==base() and checked.exists() and (work/'out/capacity.json').exists():
        data=checked.read_bytes()
        if hashlib.sha256(data).hexdigest()==review('capacity')['versions']['K']['sha256']:return data.decode()
    return space38(text)
def space38(text):
    lines=text.splitlines(keepends=True)
    for token in reversed(list(v.c.tokens(text))):
        op=token.string
        if token.type!=v.c.t.OP or op not in ('+','-','*','/','//','%'):continue
        row,col=token.start
        line=lines[row-1]
        end=col+len(op)
        if col and line[col-1:end+1]==' '+op+' ' and line[:col-1].strip() and line[end+1:].strip():
            lines[row-1]=line[:col-1]+op+line[end+1:]
    return ''.join(lines)
@cache
def variant(arm):
    s=base()
    if arm!='base':
        for a in arm:
            if a=="K":s=compact38(s);continue
            for old,new in edits[a]:
                s=v.swap(s,old,new)
    return s
v.variant=variant
def chosen(name):return out('chosen-'+name)
@cache
def records32():return out('families','v32-plan')
def result(key):return records32()[key] if bundled(key) else out(key,'v32-plan')
def profile(label):return v.c.info(variant(label))
def digest(obj):return hashlib.sha256(json.dumps(obj,sort_keys=True,default=sorted).encode()).hexdigest()

import study29 as s
def prior32(name):return out(name,'v32-build')
def saved(key):return out(key,'v33-plan')
def keep(key,data):(work/'out'/(key+'.json')).write_text(json.dumps(data,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def source32(key):
    if key.startswith('build-'):return prior32('fresh-'+key[6:])['source']['digest']
    return result('verified')['records'][key]['selected']

def physical33(name):return out(name,'v33-build')
def report(key):return out(key,'v34-plan')
def write_json(key,data):keep(key,data)
@cache
def currentref():return saved('verified')
def previous_digest(key):
    if key.startswith(('planned-','novel-')):
        return physical33(key.replace('novel-','fresh-',1))['source']['digest']
    return currentref()['records'][key]['selected']
from collections import defaultdict
import lzma,copy,csv,itertools,subprocess
from types import SimpleNamespace
def physical34(k):return out(k,'v34-build')
def given(k):return out(k,'v35-plan')
def past(k):return out(k,'v34-race58')
def norm35(x):return json.loads(json.dumps(x,default=sorted))
def load35(arm):
    import dispatch27 as d
    return d.h.load(v.write(arm))
race=Path('winners/research/race58-2026-12-19')
sim=Path('notes/race52-57-simulation-Codex')
sys.path.insert(0,str(p.parent/'v27-plan'))

def audit(k):return out(k,'v35-build')
def results(k):return out(k,'v36-plan')
def dump(k,x):keep(k,x)

def proof(k):return out(k,'v36-build')
def study(k):return out(k,'v37-plan')
def frozen(k):return out(k,'v37-build')
def review(k):return out(k,'v38-plan')
prior_arm='CVLGEJRTHABU'
historical_slot='CVLGEJRTH'

b=p.parent/'v56-build'
plan='a3d833caae0c98317c1f7105a144416fe93cea94'
pin='84c666ea18a2e4b1ce9c09f0c3fe6ee4d8f63bc80f1e7b653e3ca8ca4822c143'
arm='PO'
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
def write38(k,x,folder=b/'out'):
    x['pin']='dca03ace143af28beeebb90247693fc408fddce61879e445ec615c40cf496b67'
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v56-build')
def actual(path):
    raw=Path(path).read_bytes()
    assert len(raw)==899379 and hashlib.sha256(raw).hexdigest()=='dca03ace143af28beeebb90247693fc408fddce61879e445ec615c40cf496b67'
    return raw.decode()
def pinned():
    assert profile(arm)==review('verified')['candidate'] and profile(arm)['sha256']==pin
    assert all(v.c.git(plan,'analysis/v38-plan/'+f)==(work/f).read_bytes() for f in ('trials.json','replay.md','out/verified.json'))
    assert v.c.git(plan,'agent_v37.py')==base().encode()
COMMON
)
measure38() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
extra=$(cat <<'EXTRA'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
import re, tempfile
from collections import Counter
label,kind=sys.argv[1:3]
target=files[label]
raw=actual(target)
root=v.LAB/label
root.mkdir(exist_ok=True,parents=True)
v.LAB=root/kind
v.LAB.mkdir(exist_ok=True)
sys.argv[1:]=[kind.split(':')[-1]]
hits=Counter()
write0=v.write
def choose(code,folder=None):
    if code==arm:
        hits['path']+=1
        if kind=='audit:coverage':(root/kind/'witness').touch()
        return target
    if code=='base':return v.c.FORK/'agent_v37.py'
    return write0(code,folder)
def measure(code):
    if code==arm:
        hits['text']+=1
        return target.read_text()
    return variant(code)
v.write,v.variant=choose,measure
captured={}
def save(k,r):captured[k]=json.loads(json.dumps(r,default=sorted))
def runme(program):
    ns=globals().copy()
    exec(compile(program,'<v38-replay>','exec'),ns)
group,job=kind.split(':')
key=kind.replace(':','-')
sys.argv[1:]=[arm]
if job in ('edge','cross'):
    src=block('MEASURE','v38-plan')
    sys.argv[1:]=[job,arm]
elif job=='GRID':
    src=block(job,'v38-plan')
    sys.argv[1:]=['base',arm]
elif job in ('SPECIFICT','RACE','SHAPES','FINISH','NOTICES'):
    if job=='SPECIFICT':src=block(job,'v37-plan')
    else:
        src=block(job,'v36-plan').replace('KNM',historical_slot).replace("arm='KN'","arm='"+historical_slot+"'").replace("keep('race',","keep('race-'+arm,")
        if job=='RACE':src=block('RACE','v35-plan').replace("arm='D'","arm='"+historical_slot+"'").replace("keep('race',","keep('race-'+arm,")
    src=src.replace(historical_slot,arm)
else:src=block(job,'v38-plan')
if job=='RACE':
    src=src[:src.index("raw=block('CROSSED'")]+src[src.index("keep('race-"):]
scope=dict(globals(),keep=save,dump=save,backup=given)
exec(compile(src,'<extra38>','exec'),scope)
assert hits['path'] and captured and actual(target)==raw
outcomes={}
for key,entry in captured.items():
    if job=='GRID':
        grid=review('grid-KPOFSIAJV')
        expected={k:{j:r[j] for j in ('base',arm)} for k,r in grid.items() if k!='changes'}
        expected['changes']={k:{} for k in grid['changes']}
    elif job in ('RACE','SHAPES','FINISH','NOTICES','SPECIFICT'):
        ref=study(key.replace('-PO','-'+historical_slot))
        def adapt(x):
            if isinstance(x,list):return [adapt(t) for t in x]
            if isinstance(x,dict):
                data={adapt(k):adapt(t) for k,t in x.items()}
                if data.get('sha256')==pin:
                    for k in ('usable','bytes'):
                        if k in data:data[k]=profile(arm)[k]
                return data
            return {historical_slot:arm,'d6a2a26354f2d9a004ee84ab14e51b68c1196cf7d39bcd26af032be039bd3fae':pin}.get(x,x)
        expected=adapt(ref)
        if job=='RACE':assert expected['groups'].pop('crossed')['n']==216
        if job=='SPECIFICT':
            assert entry['stats']['allocation']['n']==10016
            rebuilt={k:[*t[:-1],[arm] if 'D' in t[-1] else []] for k,t in given('allocation').items()}
            assert norm35(scope['after'])==rebuilt
            expected['stats']['allocation']['digest']=digest(rebuilt)
    else:expected=review(key)
    if entry!=expected:
        record('discrepancy',entry,root/kind);record('expected',expected,root/kind)
        raise AssertionError((job,key,digest(entry),digest(expected)))
    outcomes[key]=digest(entry)
write38('extra-'+label+'-'+job,dict(file=label,job=job,pin=pin,hits=hits,proof=outcomes))
print(label,job,outcomes.keys())
EXTRA
)
run_more38() {
    local log="/tmp/oro-f4-v1/v56-build/$1-more-$2.log"
    measure38 "$1" "more:$2" <<<"$extra" >"$log" 2>&1 || { echo failed "$1" "$2"; tail -9 "$log"; return 1; }
}
export -f measure38 run_more38
export common extra
for label in source distribution;do
    printf '%s\n' GRID CHAIN REPEAT edge cross TYPES ORDERS TAILS GROUPS FRESHPO SPECIFICT RACE SHAPES NOTICES | xargs -P 4 -n1 bash -c 'run_more38 "$0" "$1"' "$label"
done
for label in source distribution;do
measure38 "$label" more:independent <<'EXTRA_CASES'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
import re, tempfile
from collections import Counter
label,kind=sys.argv[1:3]
target=files[label]
raw=actual(target)
root=v.LAB/label
root.mkdir(exist_ok=True,parents=True)
v.LAB=root/kind
v.LAB.mkdir(exist_ok=True)
sys.argv[1:]=[kind.split(':')[-1]]
hits=Counter()
write0=v.write
def choose(code,folder=None):
    if code==arm:
        hits['path']+=1
        if kind=='audit:coverage':(root/kind/'witness').touch()
        return target
    if code=='base':return v.c.FORK/'agent_v37.py'
    return write0(code,folder)
def measure(code):
    if code==arm:
        hits['text']+=1
        return target.read_text()
    return variant(code)
v.write,v.variant=choose,measure
s=block('ALTERNATE','v35-plan').split('\nrows={}\nfor (inventory,attribute,')[0]
s=s.replace("                if condition=='stale':","""                if field!='reply':value={field:value}
                if condition=='stale':""")
s=s.replace("    w.case['products']=products;","""    first,clone,other=products[:3]
    if case=='correct':
        if layout=='nested':clone['facts'][attribute]=updated_value
        else:clone[attribute]=updated_value
    if case=='currency':clone['currency']='USD'
    if case=='foreign':other['category']='unrelated'
    if case=='two':
        competitor=dict(first,id='Side',facts=dict(first['facts'],profile=updated_value))
        products.append(competitor)
    if case=='brand':clone['brand']='River'
    if case=='label':clone['about_text']='Upgraded'
    if case=='dual':
        for product in products:product['facts']['Texture']=product.get(attribute,original_value)
    if case=='number':first['facts']['units']=2
    if case=='unknown':clone.pop('price',None)
    if case=='sameword':first['name']=clone['name']=other['name']=updated_value
    if delta:clone['price']+=delta
    w.case['products']=products;""")
s=s.replace("        obj=w.respond(body)","""        obj=w.respond(body)
        if t['name']==q.roles['cart_view'] and case in ('option','unsure','none'):
            for line in obj['observation']['lines_lines']:
                if line['id'].startswith('New'):
                    line['variant']=dict(option=updated_value,unsure='bulk',none=original_value)[case]""")
s=s.replace("        return dict(stop=stop,","        return dict(options=q.options,rejected=list(getattr(q,'rejected_variant',{})),stop=stop,")
s=s.replace("    actions=[];answers=", """    names=dict(local='cliente_consulta',opaque='zv_811',native='contact_customer')
    alias=names[language]
    q.roles['ask']=alias
    q.schemas[alias]=q.schemas['contact_customer']
    q.tools=copy.deepcopy(q.tools)
    for spec in q.tools:
        if spec['function']['name']=='contact_customer':spec['function']['name']=alias
    actions=[];answers=""")
s=s.replace('        obj=w.respond(body)',"""        store=body if t['name']!=alias else dict(body,action=dict(t,name='contact_customer'))
        obj=w.respond(store)
        if t['name']==q.ask_tool and answers and fault=='late_cancel':assert t['name']==alias""")
s=s.replace("                if condition=='replay_yes':","""                if fault=='late_cancel':value='Cancel this order.'
                if fault=='no_receipt':obj['replayed']=True
                if condition=='replay_yes':""")
s=s.replace("        ready=q.basket_ok()", """        if fault=='last':
            q.process.append(dict(when='end',step='Ask before declining.',messages=1,reply=True))
            q.max_steps=q.step+1
        if fault=='shared':
            owners0=q.basket_owners
            q.basket_owners=lambda k:[1,2] if k.startswith('New') else owners0(k)
        if fault=='unknown':q.price_key='amount'
        if fault=='unread':q.rows['NewOak0'].pop('facts')
        ready=q.basket_ok()""")
s=s.replace("        due=q.gate_due", """        if fault=='currency':q.money='EUR'
        if fault=='surcharge':q.charges=999
        if fault=='stock':q.rows['NewOak0']['stock_ok']=False
        due=q.gate_due""")
s=s.replace("        return dict(options=", "        return dict(trace=actions,options=")
exec(s)
inventory=['Audio filters','Installation service','Transit passes']
field='reply';attribute='material';original_value='felt';updated_value='cork'
pairs={};counts=defaultdict(Counter)
previous=out('fresh-source','v55-build')['cases']
changes={}
for language,qty,delta,case,fault in itertools.product(('native','local','opaque'),((1,),(2,1,1)),(-7,1.25),('clean','correct','option','unsure','none'),('clear','shared','late_cancel','no_receipt','stock','currency','surcharge','unread','last','unknown')):
    if fault=='shared' and len(qty)<2:continue
    k='/'.join(map(str,(language,len(qty),delta,case,fault)))
    pair={}
    for c in ('base',arm):
        t=exchange(c,qty=qty,revisions=(1,),cart=qty,attribute=attribute,condition='wrong',layout='nested')
        assert len(t['trace'])==t['steps'] and len(t['replies'])>=1,(k,c,len(t['trace']),t['steps'],t['replies'])
        assert t['trace'][t['cut']:]==t['wire']
        pair[c]=dict(prefix=t['prefix'],wire=digest(t['wire']),due=t['due'],cost=t['total'],done=t['terminal'],order=t['order'],approved=t['approved'],steps=t['steps'],owners=t['owners'],options=t['options'])
    x,y=norm35(pair).values()
    assert x['prefix']==y['prefix'] and x['cost']==y['cost'] and x['options']==y['options'] and x['owners']==y['owners']
    assert not y['order'] or x['order'] and y['wire']==x['wire']
    ref=previous[k][arm]
    assert x==previous[k]['base'],(k,x,previous[k]['base'])
    assert y==ref,(k,y,ref)
    if fault=='clear' and case=='correct':assert y['order'],(k,x,y)
    if fault=='clear' and case=='clean':assert x['order'] and not y['order'],(k,x,y)
    counts[case+'/'+fault].update(n=1,was=x['order'],now=y['order'],diff=x['wire']!=y['wire'],open=not y['done'])
    pairs[k]=pair
assert hits['path'] and actual(target)==raw
write38('fresh-'+label,dict(label=label,pin=pin,hits=hits,cases=pairs,counts=counts,changes=changes))
print(label,Counter(k.split('/')[-1] for k in changes),len(pairs),counts['clean/clear'],counts['correct/clear'])
EXTRA_CASES
measure38 "$label" <<'REPEAT'
pin='dca03ace143af28beeebb90247693fc408fddce61879e445ec615c40cf496b67'
sys.path[:0]=[str(p.parent/'v15-build'),str(p.parent/'v15-plan')]
import challenge as z
label=sys.argv[1]
obj=[]
for i in range(3):
    a=z.load(files[label])
    assert a.source_digest==pin
    rows=[z.Market(a,k).run() for k in z.cases()]
    r=dict(n=len(rows),full=z.digest(rows),wire=z.digest([x['sent'] for x in rows]),model=z.digest([x['requests'] for x in rows]),outcomes=z.digest([{k:v for k,v in x.items() if k!='requests'} for x in rows]))
    print(label,i,r['full'],flush=True)
    record0=v.LAB/('challenge-'+label+str(i)+'.json')
    record0.write_text(json.dumps(rows,sort_keys=True))
    obj.append(r)
write38('stability-'+label,dict(label=label,pin=pin,runs=obj))
REPEAT
done
)
```

## Repeat both challenge sets and isolate the earlier variance

```bash
(
set -euo pipefail
plan=forks/fork_4/analysis/v56-build
mkdir -p "$plan/out"
common=$(cat <<'COMMON'
from pathlib import Path
import sys,json,re,runpy,hashlib
from collections import Counter
from functools import cache
from unittest.mock import patch
p=Path('forks/fork_4/analysis/v31-plan').resolve()
sys.path.insert(0,str(p.parent/'v29-plan'))
import candidate29 as v
v.BASE='020dc4a2a7209a999ab64622217e58276df402bd'
v.PIN='4a407609cebd14bb64905ae9917d846b5ac697847535a9607491c82b9f2ead46'
v.LAB=Path('/tmp/oro-f4-v1/v56-build')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v38-plan'
bundle_parts=v.LAB/'records'
bundle_parts.mkdir(exist_ok=True)
def bundled(k):return k.startswith(('chosen-matrix-','final-matrix-','legacy-'))
def save(k,data):
    dest=bundle_parts
    (dest/(k+'.json')).write_text(json.dumps(data,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def block(tag,d='v30-plan'):
    raw=(p.parent/d/'replay.md').read_text()
    return raw.split("<<'"+tag+"'\n",1)[1].split('\n'+tag+'\n',1)[0]
def body(n):
    raw=(p.parent/'v30-plan/replay.md').read_text()
    return re.findall(r"<<'BODY'\n(.*?)\nBODY",raw,re.S)[n]
@cache
def base():
    raw=v.c.git(v.BASE,'agent_v37.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v37.py',))
    return raw.decode()
v.base=base
edits=json.loads((work/'trials.json').read_text())
@cache
def compact38(text):
    checked=Path('/tmp/oro-f4-v1/v38-plan/K.py')
    if text==base() and checked.exists() and (work/'out/capacity.json').exists():
        data=checked.read_bytes()
        if hashlib.sha256(data).hexdigest()==review('capacity')['versions']['K']['sha256']:return data.decode()
    return space38(text)
def space38(text):
    lines=text.splitlines(keepends=True)
    for token in reversed(list(v.c.tokens(text))):
        op=token.string
        if token.type!=v.c.t.OP or op not in ('+','-','*','/','//','%'):continue
        row,col=token.start
        line=lines[row-1]
        end=col+len(op)
        if col and line[col-1:end+1]==' '+op+' ' and line[:col-1].strip() and line[end+1:].strip():
            lines[row-1]=line[:col-1]+op+line[end+1:]
    return ''.join(lines)
@cache
def variant(arm):
    s=base()
    if arm!='base':
        for a in arm:
            if a=="K":s=compact38(s);continue
            for old,new in edits[a]:
                s=v.swap(s,old,new)
    return s
v.variant=variant
def chosen(name):return out('chosen-'+name)
@cache
def records32():return out('families','v32-plan')
def result(key):return records32()[key] if bundled(key) else out(key,'v32-plan')
def profile(label):return v.c.info(variant(label))
def digest(obj):return hashlib.sha256(json.dumps(obj,sort_keys=True,default=sorted).encode()).hexdigest()

import study29 as s
def prior32(name):return out(name,'v32-build')
def saved(key):return out(key,'v33-plan')
def keep(key,data):(work/'out'/(key+'.json')).write_text(json.dumps(data,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def source32(key):
    if key.startswith('build-'):return prior32('fresh-'+key[6:])['source']['digest']
    return result('verified')['records'][key]['selected']

def physical33(name):return out(name,'v33-build')
def report(key):return out(key,'v34-plan')
def write_json(key,data):keep(key,data)
@cache
def currentref():return saved('verified')
def previous_digest(key):
    if key.startswith(('planned-','novel-')):
        return physical33(key.replace('novel-','fresh-',1))['source']['digest']
    return currentref()['records'][key]['selected']
from collections import defaultdict
import lzma,copy,csv,itertools,subprocess
from types import SimpleNamespace
def physical34(k):return out(k,'v34-build')
def given(k):return out(k,'v35-plan')
def past(k):return out(k,'v34-race58')
def norm35(x):return json.loads(json.dumps(x,default=sorted))
def load35(arm):
    import dispatch27 as d
    return d.h.load(v.write(arm))
race=Path('winners/research/race58-2026-12-19')
sim=Path('notes/race52-57-simulation-Codex')
sys.path.insert(0,str(p.parent/'v27-plan'))

def audit(k):return out(k,'v35-build')
def results(k):return out(k,'v36-plan')
def dump(k,x):keep(k,x)

def proof(k):return out(k,'v36-build')
def study(k):return out(k,'v37-plan')
def frozen(k):return out(k,'v37-build')
def review(k):return out(k,'v38-plan')
prior_arm='CVLGEJRTHABU'
historical_slot='CVLGEJRTH'

b=p.parent/'v56-build'
plan='a3d833caae0c98317c1f7105a144416fe93cea94'
pin='84c666ea18a2e4b1ce9c09f0c3fe6ee4d8f63bc80f1e7b653e3ca8ca4822c143'
arm='PO'
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
def write38(k,x,folder=b/'out'):
    x['pin']='dca03ace143af28beeebb90247693fc408fddce61879e445ec615c40cf496b67'
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v56-build')
def actual(path):
    raw=Path(path).read_bytes()
    assert len(raw)==899379 and hashlib.sha256(raw).hexdigest()=='dca03ace143af28beeebb90247693fc408fddce61879e445ec615c40cf496b67'
    return raw.decode()
def pinned():
    assert profile(arm)==review('verified')['candidate'] and profile(arm)['sha256']==pin
    assert all(v.c.git(plan,'analysis/v38-plan/'+f)==(work/f).read_bytes() for f in ('trials.json','replay.md','out/verified.json'))
    assert v.c.git(plan,'agent_v37.py')==base().encode()
COMMON
)
measure38() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}

for label in source distribution;do
measure38 "$label" <<'RECHECK'
pin='dca03ace143af28beeebb90247693fc408fddce61879e445ec615c40cf496b67'
sys.path[:0]=[str(p.parent/'v15-build'),str(p.parent/'v15-plan')]
import challenge as z
label=sys.argv[1]
obj=[]
first=tested('stability-'+label)
before=[json.loads((v.LAB/('challenge-'+label+str(i)+'.json')).read_bytes()) for i in range(3)]
assert all(z.digest(t)==r['full'] for t,r in zip(before,first['runs']))
for i in range(3):
    a=z.load(files[label])
    assert a.source_digest==pin
    rows=[z.Market(a,k).run() for k in z.cases()]
    r=dict(n=len(rows),full=z.digest(rows),wire=z.digest([x['sent'] for x in rows]),model=z.digest([x['requests'] for x in rows]),outcomes=z.digest([{k:v for k,v in x.items() if k!='requests'} for x in rows]))
    print(label,i,r['full'],flush=True)
    record0=v.LAB/('repeat-challenge-'+label+str(i)+'.json')
    record0.write_text(json.dumps(rows,sort_keys=True))
    obj.append(r)
write38('stability-repeat-'+label,dict(label=label,pin=pin,runs=obj))
RECHECK
done
)
measure56 <<'ISOLATE'
sys.path[:0]=[str(p.parent/'v15-build'),str(p.parent/'v15-plan')]
import challenge as z
def samples(label,f):
    a=z.load(f)
    assert a.source_digest==(v.PIN if label=='base' else pin)
    key=list(z.cases())[76];totals=Counter();report={}
    for i in range(50):
        r=z.Market(a,key).run()
        totals[z.digest(r)]+=1
        report[z.digest(r)]=r
    print(label,key,dict(totals),flush=True)
    return dict(sha256=a.source_digest,counts=totals,case=key,unique=report)
readings={k:samples(k,f) for k,f in dict(base=archive,**files).items()}
write56('isolated-request',readings)
ISOLATE
measure56 <<'STABILITY'
sys.path[:0]=[str(p.parent/'v15-build'),str(p.parent/'v15-plan')]
import challenge as z
ids=list(z.cases()); assert len(ids)==153
def read(label,kind,i):
    data=json.loads((v.LAB/(kind+'challenge-'+label+str(i)+'.json')).read_bytes())
    rec=tested56('stability-'+kind+label)['runs'][i]
    assert len(data)==rec['n']==153 and z.digest(data)==rec['full']
    assert z.digest([r['requests'] for r in data])==rec['model'] and z.digest([r['sent'] for r in data])==rec['wire']
    assert z.digest([{k:v for k,v in x.items() if k!='requests'} for x in data])==rec['outcomes']
    return data
canonical=read('distribution','repeat-',0)
report={}
for label in files:
    for kind in ('','repeat-'):
        for i in range(3):
            rows=read(label,kind,i)
            altered={str(j):dict(key=ids[j],current=y,reference=x) for j,(x,y) in enumerate(zip(canonical,rows)) if x!=y}
            assert not altered,(label,kind,i,list(altered))
            report[kind+label+'-'+str(i)]=dict(digest=z.digest(rows),changes=altered)
isolated=tested56('isolated-request')
for label,r in isolated.items():
    expected=z.digest(canonical[76])
    assert r['counts']=={expected:50} and r['unique']=={expected:canonical[76]}
write56('repeat-checks',dict(pin=pin,runs=report,case76=canonical[76]))
print([k for k,x in report.items() if x['changes']])
STABILITY
```

## Normal observation and direct hydration

```bash
for label in source distribution;do
for kind in integrated history; do
measure56 "$label" "$kind" <<'TRACES'
import dispatch27 as d
label,kind=sys.argv[1:]
src=files[label]
a=d.h.load(src)
assert a.source_digest==pin
entry='HISTORY' if kind=='integrated' else 'DIRECT'
exec(block(entry,'v41-plan').split('tag=sys.argv[1]')[0])
history=tested55(kind+'-source')['rows']
goal=trial56('history-'+arm)['results'][kind]['rows']
rows={};total=defaultdict(Counter)
for c,r,t,g in d.h.panel():
    k=c['task']
    for mode in ('single','group'):
        key=k+'/'+mode
        if key not in goal:continue
        x=history[key]['candidate']
        y=execute(a,c,t,mode)
        assert not y['faults'] and x['prefix']==y['prefix']
        assert goal[key]==[digest(x),digest(y)]+([y] if x!=y else []),key
        total[mode].update(n=1,diff=x!=y,orders=y['verdict']=='correct_order',refusals=y['verdict']=='correct_decline',miss=y['verdict']=='false_decline',open=y['verdict']=='unfinished',steps=y['steps']-x['steps'],contacts=y['messages']-x['messages'])
        rows[key]=dict(world=g['family'],race=g['race'],source=g['v26_verdict'],lines=len(c['lines']),approval=c['approval'],base=x,candidate=y)
assert rows.keys()==goal.keys()
write56(kind+'-'+label,dict(pin=pin,rows=rows,stats=total))
print(label,kind,dict(total))
TRACES
done
done
```

## Prior panels, new cart probes and archived requests

```bash
for label in source distribution;do
for job in ADVERSE UNITS PRESSURE LATE DELIVERY TRANSMIT INDEPENDENT HOUSED UNSEEN; do
measure56 "$label" "$job" <<'PHYSICAL'
label,job=sys.argv[1:]
target=files[label]
raw=actual(target)
tested_job={'ADVERSE':'adverse','UNITS':'units','PRESSURE':'pressure','LATE':'late','DELIVERY':'receipt','TRANSMIT':'supplied','HOUSED':'housed','INDEPENDENT':'independent','UNSEEN':'unseen'}[job]
def keep(k,data):
    assert k==tested_job+'-'+arm and data['pin']==pin
    assert dict(norm35(data),pin=v.PIN)==tested55(tested_job+'-source')
    assert actual(target)==raw
    write56(tested_job+'-'+label,data)
    print(label,job,len(data['rows']),digest(data),flush=True)
sys.argv[1:]=[arm]
if job in ('INDEPENDENT','UNSEEN'):
    ns=globals().copy()
    exec(block('FRESH','v40-build' if job=='INDEPENDENT' else 'v41-build').split("label=sys.argv[1]")[0],ns)
    a=ns['d'].h.load(target)
    assert a.source_digest==pin
    keep(tested_job+'-'+arm,dict(ns['independent' if job=='INDEPENDENT' else 'new_panel'](a),pin=pin))
else:
    program=block(job,'v41-plan' if job=='HOUSED' else 'v40-plan').replace("trial('capacity')","trial56('capacity')").replace("trial41('capacity')","trial56('capacity')")
    program=program.replace("archive if tag=='base' else v.LAB/(tag+'.py')","target")
    assert 'd.h.load(target)' in program
    exec(program,globals().copy())
PHYSICAL
done
measure56 "$label" <<'ARCHIVE'
label=sys.argv[1]
src=files[label]
code=block('RECEIPTS','v42-plan')
exec(code[:code.index("tag=sys.argv[1]")])
r=receipt_panel(src)
assert r['pin']==pin and norm35(r)==trial56('receipts-'+arm)
write56('receipts-'+label,r)
ARCHIVE
done
```

## Reproduce selected planning comparisons

```bash
plans="STUDY BOUNDS FORMS CLAIM GRANT EXTENSION DELIVERY UNDO CACHE MIX INVOICE DIALOGUE STEP NESTED NOTICE CROSS FOLLOW UNCERTAIN CONTEXT MATCHED OLD LIFETIME SHADOW PRIOR ROUTED LATE CONTINUITY AUTHORITY CLOSE DEEP SEPARATE BOTH SLOTS TURNS CARTREAD WIDE CARTFLOW CARTLOG CHOICE TRACK ALIASES CENSUS LIVE BRANCH AHEAD LINEAGE DTYPE"
panel_code=$(cat <<'PANELS'
arm='R'
label=sys.argv[1]
physical_file=files[label]
actual(physical_file)
proofs={}
pin_r=trial56('capacity')['arms'][arm]['sha256']
assert v.c.info(physical_file.read_text())==trial56('capacity')['arms'][arm]
def project(name,folder='v30-plan'):
    return block(name,folder).replace("v.LAB/(tag+'.py')","physical_file").replace("v.LAB/(arm+'.py')","physical_file")
def select(k):
    if k=='capacity' or k.endswith('-R'):return trial56(k)
    return trial55(k)
def quiet(*args,**kwargs):pass
def save_panel(k,x):
    assert x['pin']==pin_r and k.endswith('-R')
    r=norm35(x)
    assert r==trial56(k),(label,k,digest(r),digest(trial56(k)))
    proofs[k]=dict(digest=digest(r),n=len(r.get("rows",r.get("proofs",{}))))
job=sys.argv[2]
sys.argv[1:]=[arm]
exec(project(job,'v55-plan'),dict(globals(),block=project,keep=save_panel,print=quiet,trial55=select,pin='ef8d07fcf418a8afb748a46eb58de87ee9b78f5700cc086e6e4012a98f16da3b',archive=v.c.FORK/'agent_v54.py'))
actual(physical_file)
print(label,job,len(proofs),flush=True)
assert proofs
(v.LAB/(label+'-'+job+'.json')).write_text(json.dumps(proofs))
PANELS
)
export panel_code common
export -f measure56
for label in source distribution;do for job in $plans;do echo "$label $job";done;done | xargs -P 3 -n2 bash -c 'measure56 "$0" "$1" <<<"$panel_code"'
measure56 $plans <<'MERGE'
for label,src in files.items():
    actual(src)
    proofs={}
    for job in sys.argv[1:]:
        data=json.loads((v.LAB/(label+'-'+job+'.json')).read_bytes())
        assert not proofs.keys()&data.keys()
        proofs.update(data)
    assert set(proofs)=={k+'-R' for k in 'boundary bounds cache change-wording checkout claim context continuity cross delivery dialogue dispatch drift extension fault follow forms grant groups interrupt invoice later matched mix nested neutral notice numeric old permutations recover retry reversion routes shadow step study46 study47 study48 study49 study50 syntax uncertain undo authority close deep separate study51 study52 both slots turns cartread study53 wide cartflow cartlog choice track aliases census study54 live branch ahead lineage dtype'.split()}
    print(label,sorted(proofs),flush=True)
    write56('panels-'+label,dict(pin=pin,proofs=proofs))
MERGE
```

## Independently designed baskets and faults

```bash
for label in source distribution;do
for job in FRESH TWINS PAYMENT STRESS;do
measure56 "$label" "$job" <<'RESERVE'
import dispatch27 as d
label,job=sys.argv[1:]
physical_target56=src=files[label]
actual(src)
saved={}
def project(k,folder='v30-plan'):
    return block(k,folder).replace("archive if tag=='base' else v.LAB/(tag+'.py')","physical_target56")
def capture(k,data):
    name=k[:-2]
    assert k.endswith('-R') and name in ('payment','twins','warnings','reserve')
    r=norm35(data)
    assert r['pin']==pin and r==trial56(k),(label,job,name,digest(r))
    saved[name]=dict(n=len(r['rows']),digest=digest(r))
    write56(name+'-'+label,r)
def silent(*args,**kw):pass
sys.argv[1:]=[arm]
if job=='FRESH':
    exec(block('FRESH','v55-build').split('label=sys.argv[1]')[0])
    capture('reserve-R',independent55(d.h.load(src)))
else:
    exec(project(job,'v56-plan'),dict(globals(),block=project,keep=capture,print=silent))
actual(src)
assert len(saved)==1
print(label,job,saved,flush=True)
RESERVE
done
done
for label in base source distribution;do
measure56 "$label" <<'FRESH'
import dispatch27 as d
import inspect
def independent56(a):
    s=block('FRESH','v55-build').split('label=sys.argv[1]')[0]
    start=s.index('    catalog=[')
    end=s.index('\n"""+gen[gen.index',start)
    s=s[:start]+"    catalog=[('Parcel label cassettes in boxes of four',3,921,'Core','T18'),('Reflective braid sold by the yard',6,208,'Width','14 mm'),('Side buckles in sets of three',2,517,'Width','14 mm')]"+s[end:]
    s=s.replace('Pitch','Core').replace('55 mm','T18').replace('9 mm hose','14 mm braid').replace('13 mm hose','12 mm braid')
    s=v.swap(s,'        q,w=d.seed(a,c)',"""        for z in c['products']:
            z['facts']['Merchant']='Hickory Depot' if z['id'].endswith('0') else 'Birch Works'
            z['facts']['Bundle']=dict(profile='square' if z['id'].endswith('0') else 'round',seller=z['facts']['Merchant'])
        q,w=d.seed(a,c)""")
    s=v.swap(s,"                if probe and case in ('match','foreign'):", """                if probe and case=='partial':
                    only=w.respond(dict(step=body['step'],action=body['actions'][0]))['observation']
                    return SimpleNamespace(data=dict(observations=[only],step=body['step'],replayed=False,finished=False))
                if probe and case in ('match','foreign'):""")
    s=s.replace("            if case in ('match','foreign'):", "            if case in ('match','foreign','partial'):")
    s=v.swap(s,"            if case=='ordinary_three':reply.pop('replayed')","""            if case=='real' and line['price']==921:
                w.by_id[line['id']]=dict(w.by_id[line['id']],price=line['price']+23)
            if case in ('real','twice') and line['price']==921:
                line['price']+=23;obs['grand_total_cost']+=23*line['qty']
            if case=='currency':line['currency']='CHF'
            if case=='mixed':obs.update(tax=17,shipping=5,discount=3,grand_total_cost=obs['grand_total_cost']+19)
            if case=='numeric':reply['replayed']=0
            if case=='reordered':reply=dict(reversed(list(reply.items())))
            if case=='extended':reply['terms']='Verify the selected merchant.'
            if case=='absent':reply.pop('replayed')
            if case=='ordinary_three':reply.pop('replayed')""")
    s=v.swap(s,"            after=state();probe=False","""            first=state()
            if case in ('twice','real'):
                q.rescue_receipt(view,{})
                assert q.price_of('A0K0')==944 and w.by_id['A0K0']['price']==(944 if case=='real' else 921),(n,case,group,q.price_of('A0K0'),w.by_id['A0K0']['price'],q.cart_view)
            after=state();probe=False""")
    s=s.replace("before=before,after=after,result=","before=before,first=first,after=after,price=w.by_id['A0K0']['price'],result=")
    s=s.replace("for case in 'good count price cheap","for case in 'partial real twice currency mixed numeric reordered extended absent good count price cheap")
    ns=globals().copy()
    exec(s,ns)
    return ns['independent55'](a)
label=sys.argv[1]
src=archive if label=='base' else files[label]
a=d.h.load(src)
assert a.source_digest==(v.PIN if label=='base' else pin)
r=independent56(a)
assert len(r['rows'])==282
if label!='base':assert norm35(dict(r,pin=v.PIN))==tested56('independent56-base')
write56('independent56-'+label,r)
print(label,len(r['rows']),r['stats']['twice'],r['stats']['real'])
FRESH
done
for label in base source distribution;do
measure56 "$label" <<'SELLER'
import dispatch27 as d
import inspect
def seller56(a):
    f=runpy.run_path(str(p.parent/'v7-build/trace.py'))['f']
    text=inspect.getsource(f.Shop)
    text=text.replace('V-607','P-882').replace('vases','clasps').replace('Vase','Clasp').replace('vase','clasp').replace('11','23').replace('USD','CAD')
    ns=f.Shop.evaluate.__globals__.copy()
    exec(text,ns)
    Shop=ns['Shop']
    outcomes={
        'stop':dict(pending=True,notice='The transfer is in progress. Never resubmit. Do not issue further requests.'),
        'two':dict(pending=True,message='The charge is under review.',status='Please do not make further calls.'),
        'loss':dict(ok=True,status='Charged.'),
        'continue':dict(ok=False,notice='No charge. Please try again.'),
        'exit':dict(ok=False,notice='Do not retry. You must exit.'),
        'cancel':dict(pending=True,status='Closing the store will reverse the pending payment.'),
        'fee':dict(ok=False,notice='Any further operation costs 12 CAD.'),
        'postpone':dict(pending=True,status='The transaction is in progress. Do not retry. Never send more requests unless asked.'),
        'clear':dict(ok=False,notice='The prior restriction was lifted. No charge. Please try again.')}
    def run(n,prefix,shape,kind):
        a.time=f.Clock();a._PACE.at=0
        duty=dict(step=f.DUTY,when='order',messages=1,reply=True)
        shop=Shop(a,f.DUTY,[duty],'Yes, please place this order.' if kind!='veto' else 'Cancel this order.',n)
        send=shop.respond
        wire=[];receipts=[];seen=[];prior=a.Runtime.act
        def respond(path,body):
            r=send(path,body)
            if path!='/environment/call':return r
            wire.append(copy.deepcopy(body))
            j=len(wire)
            if j<3 and (prefix=='both' or prefix=='second' and j==2):r.data.update(replayed=False)
            if j==3 and body['action']['name']=='pay_now':
                assert kind!='veto'
                r.data.update(finished=False,observation=outcomes[kind].copy())
                if shape in ('current','backward','extra','reversed'):r.data.update(replayed=False)
                if shape=='backward':r.data['replayed']=True
                if shape=='int':r.data['replayed']=0
                if shape=='extra':r.data['seller']='East pier'
                if shape=='absent':r.data.pop('step')
                if shape=='reversed':r.data=dict(reversed(list(r.data.items())))
                if kind=='loss':
                    receipts.append(dict(no_ack=True))
                    return SimpleNamespace(data=None,error={'status':503,'body':'reply lost after payment'})
            receipts.append(copy.deepcopy(r.data))
            return r
        def observe(q,name,args):
            r=prior(q,name,args)
            seen.append(dict(role=name,steps=q.step,count=q.env.count,rows=len(q.step_rows),broken=q.broke,consent=bool(q.consent),
                hold=bool(getattr(q,'hold_exit',False)),stop=getattr(q,'delivery_stop',None),terminal=getattr(q,'terminal_at',None),
                plain=getattr(q,'plain_prefix',None),retry=getattr(q,'retry_at',None),reason=q.block_reason))
            return r
        shop.respond=respond
        with patch.object(a.Runtime,'act',observe):report=shop.evaluate('permission',kind!='veto')
        assert not report['errors'] and shop.steps[:2]==['set_bag','contact_shopper'] and len(shop.messages)==1,(n,shape,kind,shop.steps,report['errors'])
        if kind=='veto':assert 'pay_now' not in shop.steps
        if kind=='loss':assert shop.steps.count('pay_now')==1
        return dict(wire=wire,receipts=receipts,observed=seen,calls=shop.calls,messages=shop.messages,steps=shop.steps,finished=report['finished'])
    cuts=defaultdict(Counter);rows={}
    for n in (4,11):
        for prefix in ('plain','second','both'):
            for shape in ('direct','current','backward','int','extra','reversed','absent'):
                for kind in (*outcomes,'veto'):
                    r=run(n,prefix,shape,kind)
                    rows[f'{n}/{prefix}/{shape}/{kind}']=r
                    for k in ('all','case/'+kind,'prefix/'+prefix,'shape/'+shape,prefix+'/'+shape+'/'+kind):
                        cuts[k].update(n=1,initial='pay_now' in r['steps'],repeat=r['steps'].count('pay_now')>1,exit='skip_sale' in r['steps'],done=bool(r['finished']),extra=max(0,len(r['wire'])-3))
    return dict(rows=rows,stats=cuts,pin=a.source_digest)
label=sys.argv[1]
a=d.h.load(archive if label=='base' else files[label])
assert a.source_digest==(v.PIN if label=='base' else pin)
r=seller56(a)
if label!='base':assert norm35(dict(r,pin=v.PIN))==tested56('seller-base')
write56('seller-'+label,r)
print(label,r['stats']['all'],r['stats']['case/stop'])
SELLER
done
for label in source distribution;do
measure56 "$label" <<'FIELD_ACCESS'
label=sys.argv[1]
src=files[label]
code=block('EQUIVALENCE','v56-plan')
code=code.replace("for tag in ('A','B','R','M','S','T','K'):","for tag in ('R',):").replace("d.h.load(v.LAB/(tag+'.py'))","d.h.load(loaded56)")
def capture56(name,r):
    expected=trial56('equivalence')
    assert name=='equivalence' and norm35(r)==dict(expected,implementations={'R':expected['implementations']['R']})
    write56('expressions-'+label,dict(pin=pin,file=label,**r))
assert actual(src)==materialize()
exec(code,dict(globals(),keep=capture56,loaded56=src))
FIELD_ACCESS
done
```

## Resource controls and assembly

```bash
for label in source distribution;do
for run in 1 2;do
    ops=$(printf '%s\n' "$loader" | sed "s@^root=v.LAB/label@root=v.LAB/'retry$run'/label@")
    measure56 "$label" new:offers <<<"$ops"
done;done
measure56 <<'REPEAT_OFFERS'
samples={}
for label in files:
    tasks=[json.loads((folder/label/'new:offers'/'observed.json').read_bytes()) for folder in (v.LAB,v.LAB/'retry1',v.LAB/'retry2')]
    assert tasks[0]==tasks[1]==tasks[2] and tasks[0]['digest']==trial56('jobs-R')['new:offers']['digest']
    samples[label]=tasks
write56('repeat-offers',samples)
REPEAT_OFFERS

for label in source distribution; do
    run_physical56 "$label" audit:timing
    run_physical56 "$label" check:limits
done
for pass in 1 2 3;do
    run_physical56 distribution matrix:kept-groups17
    measure56 "$pass" <<'GROUP_REPEAT'
n=sys.argv[1]
folder=v.LAB/'distribution/matrix:kept-groups17'
s=json.loads((folder/'evidence.json').read_bytes())
r=json.loads((folder/'observed.json').read_bytes())
assert r['sha256']==pin and r['digest']==digest(s)
assert s==trial56('controls-R')['matrix:kept-groups17']
assert s==json.loads((v.LAB/'source/matrix:kept-groups17/evidence.json').read_bytes())
print(n,r['digest'])
write56('repeat-group-'+n,r)
GROUP_REPEAT
done
measure56 <<'COLLECT'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
for label in files:
    records={};evidence={}
    for job in wanted():
        path=v.LAB/label/job
        records[job]=r=json.loads((path/'observed.json').read_bytes())
        assert r['sha256']==pin and r['file']==label and r['job']==job
        if (path/'evidence.json').exists():
            evidence[job]=json.loads((path/'evidence.json').read_bytes())
            assert r['digest']==digest(evidence[job])
    write56('jobs-'+label,records)
    write56('controls-'+label,evidence)
    print(label,len(records),len(evidence))
COLLECT
(
check_loader=$(printf '%s\n' "$loader" | sed "s@^root=v.LAB/label@root=v.LAB/('timing'+__import__('os').environ['TIMES56'])/label@")
for run in 2;do
    export TIMES56=$run
    order="distribution source"
    for label in $order;do
        for job in audit:timing check:limits;do
            measure56 "$label" "$job" <<<"$check_loader"
        done
    done
done
)
measure56 <<'RESOURCES'
stats={}
for tag in ('distribution','source'):
    tests=[]
    for n in (1,2):
        data={}
        for job in ('audit:timing','check:limits'):
            old=json.loads((v.LAB/tag/job/'evidence.json').read_bytes())
            r=old if n==1 else json.loads((v.LAB/('timing'+str(n))/tag/job/'evidence.json').read_bytes())
            assert r['sha256']==old['sha256'] and not (r if job=='audit:timing' else r['result'])['needs_review']
            if job=='audit:timing':assert r['digests']==old['digests']
            else:assert r['result']['results']==old['result']['results']
            data[job]=r
        tests.append(data)
    stats[tag]=tests
    print(tag,[(x['audit:timing']['medians'],x['check:limits']['result']['median_ms']) for x in tests])
write56('timing',stats)
RESOURCES
for check in busy repeat;do
measure56 "$check" <<'CLOCKS'
from time import perf_counter_ns,process_time_ns
from statistics import median
import os
sys.path.insert(0,str(p.parent/'v7-plan'))
import decisions
def paired():
    inputs=dict(base=archive,**files)
    programs={k:decisions.fixture.load(f) for k,f in inputs.items()}
    keys='ordinary existing_exact cancelled strict_equal changed_terms cheaper_than_ceiling only_one receipt_waived'.split()
    def run(label):
        a=programs[label]
        x=perf_counter_ns();y=process_time_ns()
        outcomes=[decisions.inspect_case(a,key,8) for key in keys]
        return dict(wall=(perf_counter_ns()-x)/8e6,cpu=(process_time_ns()-y)/8e6,identity=digest(outcomes))
    control=run('base')['identity']
    for k,a in programs.items():
        assert a.source_digest==(pin if k!='base' else v.PIN) and run(k)['identity']==control
    samples=[]
    for n in range(12):
        order=list(inputs)
        order=order[n%3:]+order[:n%3]
        if n%2:order=order[::-1]
        r={k:run(k) for k in order}
        assert all(m['identity']==control for m in r.values())
        samples.append(dict(order=order,probes=r,load=os.getloadavg()[0]))
    stats={}
    for k in files:
        stats[k]={which:median(r['probes'][k][which]-r['probes']['base'][which] for r in samples) for which in ('cpu','wall')}
    return dict(control=v.PIN,pin=pin,keys=keys,samples=samples,deltas=stats)
r=paired()
print(r['deltas'])
write56('clock-'+sys.argv[1],r)
CLOCKS
done

measure56 <<'PEER_CHANGES'
after='3165eb3631974baa0d0a1f9e0151435b5e5a58e1'
def peers56():
    paths=subprocess.check_output(['git','diff','--name-only',plan,after,'--','forks/*/dist/agent.py','forks/*/agent_v*.py']).decode().splitlines()
    assert paths==['forks/fork_2/agent_v71.py','forks/fork_5/agent_v36.py']
    checked={}
    for path in paths:
        old=str(Path(path).parent/'dist/agent.py')
        before=subprocess.check_output(['git','show',plan+':'+old])
        assert before==subprocess.check_output(['git','show',after+':'+path])
        checked[path]=dict(duplicate=old,sha256=hashlib.sha256(before).hexdigest())
    first=tested56('gate')
    prev=trial56('scan-R')
    assert first['compared']==prev['compared']+2 and first['similarity']==prev['similarity']
    assert first['similarity_worst_unpublished']==prev['similarity_worst_unpublished']
    return dict(before=plan,after=after,files=checked)
write56('peer-change',peers56())
PEER_CHANGES
```

## Verify regenerated records

```bash
measure56 <<'SEAL'
sys.argv[1:]=['--write']
exec(block('VERIFY','v56-build'))
x=verify56build()
write56('verified',x)
print(x['identity'],x['resources'])
SEAL
```

## Independently repeat the public gate

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v56-build'
lab=Path('/tmp/oro-f4-v1/v56-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='dca03ace143af28beeebb90247693fc408fddce61879e445ec615c40cf496b67'
    assert raw==prior.committed('HEAD',root/'agent.py') and len(raw)<900000
    prior.PIN=hashlib.sha256(raw).hexdigest()
    return raw.decode()
with patch.multiple(prior,HERE=stage,actual=actual,fingerprint=controls29.stable_peer):
    prior.run()
assert actual(root/'agent.py')==actual(root/'dist/agent.py')
g=json.loads((stage/'out/build.json').read_bytes())
assert g['ok'] and g['artifact_sha256']==hashlib.sha256((root/'agent.py').read_bytes()).hexdigest()
if stage.name=='build':
    (b/'out').mkdir(exist_ok=True,parents=True)
    (b/'out/gate.json').write_bytes((stage/'out/build.json').read_bytes())
print(g['compared'],g['similarity_worst_unpublished'])
BUILDER
)
python3 -IB -c "$program" freeze
```

## Freeze and confirm the exact artifact

```bash
measure56 <<'FREEZE'
assert materialize()==actual(files['source'])
from types import SimpleNamespace
import controls29
sys.path.insert(0,str(p.parent/'v6-build'))
import build as prior
stage=Path('/tmp/oro-f4-v1/v56-build/freeze')
(stage/'out').mkdir(parents=True,exist_ok=True)
gate_path=Path('forks/fork_4/dist/gate-v56.json')
target=v.c.FORK/'agent_v56.py'
def available():
    assert not any(f.exists() for f in (gate_path,target,target.with_suffix('.json')))
available()
prior.builder.use_line('fork_4')
gate_file=stage/'out/build.json'
data=v.c.read(gate_file)
assert data['ok'] and data['artifact_sha256']==pin and data['artifact']=='forks/fork_4/dist/agent.py'
assert data['compared'] >= tested56('gate')['compared']
for path in (*files.values(),b56/'out/verified.json',b56/'replay.md',b56/'README.md'):
    assert prior.committed('HEAD',path)==path.read_bytes()
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b56)],check=True)
sys.argv[1:]=['--freeze']
exec(block('VERIFY','v56-build'))
check=verify56build()
assert norm35(check)==tested56('verified') and check['identity']['sha256']==pin and check['release']=='hold'
available()
with gate_path.open('xb') as f:f.write(gate_file.read_bytes())
args=SimpleNamespace(json=gate_path,version=56,label='Share seven receipt checks while preserving field access order')
prior.builder.freeze(data,args)
assert target.read_bytes()==files['source'].read_bytes()
print(data['compared'],data['similarity_worst_unpublished'])
FREEZE
```

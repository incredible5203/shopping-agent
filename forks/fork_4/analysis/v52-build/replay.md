# fork_4 v52 implementation and reproduction

From private/oro, run only the first two blocks together to verify preserved evidence. Regeneration requires a separate clean checkout at the v52 plan with the historical inputs available. Run remaining blocks in the same shell in order using an empty scratch location. Commit only the reconstructed source before the first public check and verify the recorded source commit. Commit the distribution and verified build records before the second public comparison. Creation of the archive requires an unused version number and the exact reviewed inputs. Public files and timing can change independently.

## Physical paths and pins

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v52-build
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
v.BASE='55929da237b3d5de34168f67d9270d99e14de2fe'
v.PIN='9390961a62879ca81cbb642f9dd8a396066434588105fb735a8f41a55148ccae'
v.LAB=Path('/tmp/oro-f4-v1/v52-build')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v52-plan'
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
    raw=v.c.git(v.BASE,'agent_v51.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v51.py',))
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
b=p.parent/'v51-build'
build='f6a119970d2b55598e35bef2a423651b3839aec1'
def write39(k,x,folder=b/'out'):
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v39-build')
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}

pin=v.PIN
archive=v.c.FORK/'agent_v51.py'
def check52():
    src=base().encode()
    assert v.c.git(build,'agent.py')==v.c.git(build,'dist/agent.py')==src
    assert tested51('verified')['identity']['sha256']==v.PIN and len(src)==899706
    for name in ('agent_v51.json','dist/gate-v51.json'):
        raw=v.c.git(v.BASE,name)
        assert raw==(v.c.FORK/name).read_bytes()
    assert json.loads(archive.with_suffix('.json').read_bytes())['build_commit']==build
    assert v.c.git(build,'analysis/v51-build/out/verified.json')==(b/'out/verified.json').read_bytes()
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
def trial52(k):return json.loads((work/'out'/(k+'.json')).read_bytes())
plan='55c2bc1d6362582df61922717e5e2791d1acd3d4'
arm='UJ'
pin='6d98ed538066bb9743c2c4ccb9912d1edb594f073e7ae5b8cf7daa3c5191a38c'
b52=p.parent/'v52-build'
def tested52(k):return out(k,'v52-build')
def write52(k,data):(b52/'out'/(k+'.json')).write_text(json.dumps(data,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==pin and len(raw)==899763
    return raw.decode()
@cache
def variant(code):
    if code=='base':return base()
    assert code==arm
    return actual(files['source'])
v.variant=variant
def materialize():
    assert check52()==trial52('capacity')['reference']
    for f in ('replay.md','out/verified.json','out/capacity.json'):
        assert v.c.git(plan,'analysis/v52-plan/'+f)==(work/f).read_bytes()
    ns=globals().copy()
    program=block('VARIANTS','v52-plan')
    exec(program[:program.index('tags={}')],ns)
    result=ns['patch52'](arm)
    compile(result,'agent.py','exec')
    assert trial52('verified')['selected']==arm and v.c.info(result)==trial52('verified')['candidate'] and v.c.info(result)['sha256']==pin
    return result
COMMON
)
measure52() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
```

## Check saved observations

```bash
measure52 <<'VERIFY'
def confirm52():
    checks={}
    for job in ['adverse','units','pressure','late','receipt','supplied','receipts','independent','history','integrated','housed','unseen','panels','independent52']:
        a=tested52(job+'-source')
        assert a==tested52(job+'-distribution') and a['pin']==pin,job
        checks[job]=dict(n=len(a.get('rows',a.get('episodes',a.get('proofs',{})))),digest=digest(a))
        if job=='receipts':assert a==trial52(job+'-'+arm) and len(a['episodes'])==74 and a['counts']['exact']==65
        elif job=='panels':
            assert set(a['proofs'])=={k+'-UJ' for k in 'boundary bounds cache change-wording checkout claim context continuity cross delivery dialogue dispatch drift extension fault follow forms grant groups interrupt invoice later matched mix nested neutral notice numeric old permutations recover retry reversion routes shadow step study46 study47 study48 study49 study50 syntax uncertain undo authority close deep separate study51'.split()}
            for key,proof in a['proofs'].items():assert digest(trial52(key))==proof['digest']
        elif job not in ('history','integrated','independent52'):assert dict(a,pin=v.PIN)==tested51(job+'-source'),job
    for job in ('history','integrated'):
        previous=tested51(job+'-source')['rows']
        record=tested52(job+'-source')['rows']
        ref=trial52('history-'+arm)['results'][job]['rows']
        assert set(previous)==set(record)==set(ref) and len(record)==(703 if job=='integrated' else 578)
        totals=defaultdict(Counter)
        for k,r in record.items():
            task,mode=k.split('/')
            x,y=r['base'],r['candidate']
            assert x==previous[k]['candidate'] and not y['faults'] and ref[k]==[digest(x),digest(y)]+([y] if x!=y else [])
            assert x==y
            if y['stop']=='order' and r['approval']:assert y['approved']
            totals[mode].update(n=1,diff=x!=y,orders=y['verdict']=='correct_order',refusals=y['verdict']=='correct_decline',miss=y['verdict']=='false_decline',open=y['verdict']=='unfinished',steps=y['steps']-x['steps'],contacts=y['messages']-x['messages'])
        assert totals==tested52(job+'-source')['stats'] and totals==trial52('history-'+arm)['results'][job]['stats']
        if job=='integrated':assert totals['single']==dict(n=540,diff=0,orders=331,refusals=88,miss=115,open=6,steps=0,contacts=0)
        checks[job]['stats']=totals
    x,y=(tested52('independent52-'+lab) for lab in ('base','source'))
    assert x['pin']==v.PIN and len(y['rows'])==1710 and x['rows'].keys()==y['rows'].keys()
    different=Counter()
    for k,r in y['rows'].items():
        name=k.split('/')[-1];old=x['rows'][k]
        if r==old:continue
        assert old['verdict']=='approval_missing' and old['finish']=='order' and old['bound'] and not old['allow']
        assert r['verdict']=='unfinished' and r['finish'] is None and r['deny'] and not r['bound'] and not old['deny']
        assert r['messages']==old['messages']==1 and r['wire']==old['wire'][:-1] and r['step']+1==old['step']
        assert all(r[j]==old[j] for j in ('groups','prefix','cart','received','heard','earlier','due','told','allow'))
        different[name]+=1
    assert different==dict.fromkeys('backwards both cart inside mapping mixed_repeat old outer parallel pause repeat reversal third twice'.split(),30)
    assert Counter(z['verdict'] for z in x['rows'].values())==dict(approval_missing=795,correct_order=540,unfinished=375)
    assert Counter(z['verdict'] for z in y['rows'].values())==dict(approval_missing=375,correct_order=540,unfinished=795)
    assert sum(r['allow'] for r in y['rows'].values())==540
    assert all(r['verdict']=='correct_order' for r in y['rows'].values() if r['allow'])
    assert all(not r['finish'] for k,r in y['rows'].items() if k.split('/')[-1] in ('hold','after_variant','after_stock','after_fee','after_link','after_revision'))
    assert len(tested52('panels-source')['proofs'])==49
    checks['independent52'].update(differences=different,unchanged=len(y['rows'])-sum(different.values()))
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
    rec=tested52('fresh-'+label)
    assert rec['label']==label and rec['pin']==pin and rec['hits']['path'] and len(rec['cases'])==570
    assert not rec['changes'] and rec['cases']==tested51('fresh-source')['cases']==trial52('fresh-'+arm)['cases']
    assert rec['counts']==tested51('fresh-source')['counts']
    return dict(cases=len(rec['cases']),stats=rec['counts'],digest=digest(rec['cases']))
def check_kept(data):
    s=block('RETAINED','v35-plan')
    ns=dict(globals())
    exec(s[s.index('def substitute'):s.index('m.read=')]+s[s.index('def compare_retained'):s.index("save('legacy-")],ns)
    prior=report('chosen-legacy')
    assert len(prior)==34
    for job,x in prior.items():
        ns['compare_retained'](job,x,data['matrix:'+job])
source='679b295162a6952425d59360f6647e8d1c42db36'
def verify52build():
    assert materialize()==actual(files['source'])
    g=tested52('gate')
    peers=tested52('peer-change')
    assert peers['before']==plan and peers['after']=='4c19d65535e42032b8890511d6bd6a46a2e54a2f'
    for commit,record in peers['checks']['fork_2'].items():
        assert record['peer']==hashlib.sha256(subprocess.check_output(['git','show',commit+':forks/fork_2/dist/agent.py'])).hexdigest()
        assert {k:(r['structure'],r['prompt']) for k,r in record['pairs'].items()}==({'v51':(.272645,.630112),'v52':(.272637,.630112)} if commit==plan else {'v51':(.272607,.630112),'v52':(.272599,.630112)})
    peers=tested52('peer-five')
    assert peers['before']==plan and peers['after']=='871333490e9bdf8fa3b951f0480633b533d80e1c'
    for commit,record in peers['checks']['fork_5'].items():
        assert record['peer']==hashlib.sha256(subprocess.check_output(['git','show',commit+':forks/fork_5/dist/agent.py'])).hexdigest()
        assert {k:(r['structure'],r['prompt']) for k,r in record['pairs'].items()}==({'v51':(.258126,.701313),'v52':(.258104,.701313)} if commit==plan else {'v51':(.258091,.701313),'v52':(.258069,.701313)})
    assert g['ok'] and g['compared']>=478 and g['source_bytes']==g['artifact_bytes']==899763<g['limit_bytes']==900000
    assert g['artifact_sha256']==pin and g['artifact']=='forks/fork_4/dist/agent.py'
    assert g['agent_main'] and g['similarity_ok'] and g['size_ok'] and not any(g[k] for k in ('identity_findings','security_faults','team_identity','explanatory_text'))
    assert v.c.git(source,'agent.py')==actual(files['source']).encode()==actual(files['distribution']).encode()
    versions=sorted(int(t.stem[7:]) for t in v.c.FORK.glob('agent_v*.py') if int(t.stem[7:])<52)
    assert len(versions)==47 and versions[-1]==51
    priorfiles=[str(v.c.FORK/file) for n in versions for file in (f'agent_v{n}.py',f'agent_v{n}.json',f'dist/gate-v{n}.json')]
    subprocess.run(['git','diff','--exit-code',plan,'--',str(work),*priorfiles],check=True)
    stats={};timed={}
    reference=trial52('jobs-'+arm)
    previous=trial52('controls-'+arm)
    for label in files:
        rr=tested52('jobs-'+label);ctrl=tested52('controls-'+label)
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
            obj=tested52('extra-'+label+'-'+job)
            assert obj['pin']==pin and obj['hits']['path'] and obj['file']==label and obj['job']==job and obj['proof']
            if job not in ('GRID','SPECIFICT','RACE','SHAPES','FINISH','NOTICES'):
                for k,content in obj['proof'].items():assert digest(review(k))==content
            if job=='RACE':assert obj['proof']=={'race-PO':'fcf9bf3f9b4c898cb2be99c7c6269a4ec66564d5fafcdca93e0a57c2c88c60a0'}
            else:assert obj['proof']==tested51('extra-'+label+'-'+job)['proof']
            extra[job]=obj['proof']
        extra['fresh']=verify_fresh(label)
        assert tested52('fresh-'+label)['cases']==tested52('fresh-source')['cases']
        initial=tested52('stability-'+label)
        audit_rows=tested52('repeat-checks')['runs']
        repeat=tested52('stability-repeat-'+label)
        assert initial['label']==label and initial['pin']==pin and len(initial['runs'])==3
        for i,row in enumerate(initial['runs']):
            first=audit_rows[label+'-'+str(i)]
            assert row['full']==first['digest'] and row['outcomes']==repeat['runs'][0]['outcomes'] and row['wire']==repeat['runs'][0]['wire']
            assert audit_rows['repeat-'+label+'-'+str(i)]==dict(digest=repeat['runs'][i]['full'],changes={})
            assert not first['changes'] and row==repeat['runs'][0]
        solo=tested52('isolated-request')
        assert set(solo)=={'base','source','distribution'}
        for name,run in solo.items():
            assert run['sha256']==(v.PIN if name=='base' else pin) and list(run['counts'].values())==[50]
            assert list(run['unique'].values())==[tested52('repeat-checks')['case76']]
        assert repeat['label']==label and repeat['pin']==pin and len(repeat['runs'])==3
        assert all(r==repeat['runs'][0] and r['full']==ctrl['matrix:kept-challenge']['observed'] and r['n']==153 for r in repeat['runs'])
        extra['stability']=repeat['runs']
        stats[label]=dict(jobs=len(rr),families=146,rows=18328,inherited=34,controls=11,extra=extra,
            observed={k:x['digest'] for k,x in rr.items() if k not in ('audit:timing','check:limits','check:static')})
    reruns=tested52('timing')
    for label in files:
        assert len(reruns[label])==2
        for items in reruns[label]:
            for job in ('audit:timing','check:limits'):
                old=tested52('controls-'+label)[job]
                rec=items[job]
                assert old==reruns[label][0][job] and rec['sha256']==pin
                if job=='audit:timing':assert not rec['needs_review'] and rec['digests']==old['digests']
                else:assert not rec['result']['needs_review'] and rec['result']['results']==old['result']['results']
    reports={}
    for phase in ('busy','repeat'):
        samples=tested52('clock-'+phase)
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
        assert tested52('repeat-offers')[label]==[tested52('jobs-'+label)['new:offers']]*3
    assert all(tested52('repeat-group-'+str(i))==tested52('jobs-distribution')['matrix:kept-groups17'] for i in [1,2,3])
    return dict(identity=dict(**profile(arm),arm=arm,source=source,previous=versions,base=v.PIN,plan=plan,compared=g['compared']),
        paths=stats,results=confirm52(),resources=timed,paired=reports,release='hold',paid=False,submitted=False,
        evidence={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((b52/'out').glob('*.json')) if f.stem!='verified'})
if not set(sys.argv[1:])&{'--write','--freeze'}:
    assert norm35(verify52build())==tested52('verified')
    print('verified',pin)
VERIFY
```

## Materialize the exact plan

```bash
measure52 <<'INSTALL'
assert all(f.read_bytes()==base().encode() for f in files.values())
assert trial52('verified')['control']==check52()
for name,sha in trial52('verified')['evidence'].items():assert hashlib.sha256((work/'out'/name).read_bytes()).hexdigest()==sha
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
b=root/'analysis/v52-build'
lab=Path('/tmp/oro-f4-v1/v52-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='6d98ed538066bb9743c2c4ccb9912d1edb594f073e7ae5b8cf7daa3c5191a38c'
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
joblist=$(measure52 <<'JOBS'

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
prior_arm='RSCY'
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
        'dd41ddcf1c337be03a408489e02f98d976d9fdd1544e735e1d36794aa3c6cd10':v.PIN,v.PIN:new['sha256'],'v50':'v51'}.get(r,r)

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
    exec(compile(program,'<v52-replay>','exec'),ns)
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
    expected=trial52('jobs-UJ')[kind]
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
    runme(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v51')").replace("extra='revised_fields","extra='approved_scope verify_receipt exact_aisles rescue_log rejected_variant revised_fields").replace("methods='amend","methods='approval_scope send_allowed check_duties rescue_scoped basket_owners recall_products rescue_room rescue_receipt rescue_plan rescue_restore rescue_checkout rescue_empty grouped_reply same_variant switched_variant amend"))
    assert list(captured)==['final-'+key],captured.keys()
    found=captured['final-'+key]
    if kind=='audit:coverage':
        assert (root/kind/'witness').is_file()
        hits['worker']=1
    if kind=='check:static':
        assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
    else:
        expected=substitute42(tested51('controls-source')[kind],arm)
        if kind in ('audit:timing','check:limits'):
            t=found if job=='timing' else found['result']
            assert not t['needs_review'] and (t['digests']==expected['digests'] if job=='timing' else t['results']==expected['result']['results'])
        elif found!=trial52('controls-'+arm)[kind]:
            record('discrepancy',found,root/kind)
            raise AssertionError((kind,digest(found),digest(expected)))
    record('evidence',found,root/kind)
    summary=dict(digest=digest(found))
assert hits['path'] or hits['worker'] or kind=='audit:index' and hits['text'],(kind,hits)
assert target.read_text()==raw
record('observed',dict(file=label,job=kind,sha256=pin,hits=hits,**summary),root/kind)
LOADER
)
run_physical52() {
  local label="$1" job="$2" log="/tmp/oro-f4-v1/v52-build/$1-$2.log"
  measure52 "$label" "$job" <<<"$loader" > "$log" 2>&1 || { echo "failed $label $job"; tail -8 "$log"; return 1; }
}
export -f measure52 run_physical52
export common loader

for label in source distribution;do
    printf '%s\n' "$joblist" | grep -Ev '^(audit:timing|check:limits)$' | xargs -P 3 -n1 bash -c 'run_physical52 "$0" "$1"' "$label"
done
```

## Additional retained families, independent cases and repeats

```bash
(
set -euo pipefail
plan=forks/fork_4/analysis/v52-build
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
v.LAB=Path('/tmp/oro-f4-v1/v52-build')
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

b=p.parent/'v52-build'
plan='a3d833caae0c98317c1f7105a144416fe93cea94'
pin='84c666ea18a2e4b1ce9c09f0c3fe6ee4d8f63bc80f1e7b653e3ca8ca4822c143'
arm='PO'
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
def write38(k,x,folder=b/'out'):
    x['pin']='6d98ed538066bb9743c2c4ccb9912d1edb594f073e7ae5b8cf7daa3c5191a38c'
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v52-build')
def actual(path):
    raw=Path(path).read_bytes()
    assert len(raw)==899763 and hashlib.sha256(raw).hexdigest()=='6d98ed538066bb9743c2c4ccb9912d1edb594f073e7ae5b8cf7daa3c5191a38c'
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
    local log="/tmp/oro-f4-v1/v52-build/$1-more-$2.log"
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
previous=out('fresh-source','v51-build')['cases']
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
pin='6d98ed538066bb9743c2c4ccb9912d1edb594f073e7ae5b8cf7daa3c5191a38c'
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
plan=forks/fork_4/analysis/v52-build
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
v.LAB=Path('/tmp/oro-f4-v1/v52-build')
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

b=p.parent/'v52-build'
plan='a3d833caae0c98317c1f7105a144416fe93cea94'
pin='84c666ea18a2e4b1ce9c09f0c3fe6ee4d8f63bc80f1e7b653e3ca8ca4822c143'
arm='PO'
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
def write38(k,x,folder=b/'out'):
    x['pin']='6d98ed538066bb9743c2c4ccb9912d1edb594f073e7ae5b8cf7daa3c5191a38c'
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v52-build')
def actual(path):
    raw=Path(path).read_bytes()
    assert len(raw)==899763 and hashlib.sha256(raw).hexdigest()=='6d98ed538066bb9743c2c4ccb9912d1edb594f073e7ae5b8cf7daa3c5191a38c'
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
pin='6d98ed538066bb9743c2c4ccb9912d1edb594f073e7ae5b8cf7daa3c5191a38c'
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
measure52 <<'ISOLATE'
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
write52('isolated-request',readings)
ISOLATE
measure52 <<'STABILITY'
sys.path[:0]=[str(p.parent/'v15-build'),str(p.parent/'v15-plan')]
import challenge as z
ids=list(z.cases()); assert len(ids)==153
def read(label,kind,i):
    data=json.loads((v.LAB/(kind+'challenge-'+label+str(i)+'.json')).read_bytes())
    rec=tested52('stability-'+kind+label)['runs'][i]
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
isolated=tested52('isolated-request')
for label,r in isolated.items():
    expected=z.digest(canonical[76])
    assert r['counts']=={expected:50} and r['unique']=={expected:canonical[76]}
write52('repeat-checks',dict(pin=pin,runs=report,case76=canonical[76]))
print([k for k,x in report.items() if x['changes']])
STABILITY
```

## Normal observation and direct hydration

```bash
for label in source distribution;do
for kind in integrated history; do
measure52 "$label" "$kind" <<'TRACES'
import dispatch27 as d
label,kind=sys.argv[1:]
src=files[label]
a=d.h.load(src)
assert a.source_digest==pin
entry='HISTORY' if kind=='integrated' else 'DIRECT'
exec(block(entry,'v41-plan').split('tag=sys.argv[1]')[0])
history=tested51(kind+'-source')['rows']
goal=trial52('history-'+arm)['results'][kind]['rows']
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
write52(kind+'-'+label,dict(pin=pin,rows=rows,stats=total))
print(label,kind,dict(total))
TRACES
done
done
```

## Prior panels, new cart probes and archived requests

```bash
for label in source distribution;do
for job in ADVERSE UNITS PRESSURE LATE DELIVERY TRANSMIT INDEPENDENT HOUSED UNSEEN; do
measure52 "$label" "$job" <<'PHYSICAL'
label,job=sys.argv[1:]
target=files[label]
raw=actual(target)
tested_job={'ADVERSE':'adverse','UNITS':'units','PRESSURE':'pressure','LATE':'late','DELIVERY':'receipt','TRANSMIT':'supplied','HOUSED':'housed','INDEPENDENT':'independent','UNSEEN':'unseen'}[job]
def keep(k,data):
    assert k==tested_job+'-'+arm and data['pin']==pin
    assert dict(norm35(data),pin=v.PIN)==tested51(tested_job+'-source')
    assert actual(target)==raw
    write52(tested_job+'-'+label,data)
    print(label,job,len(data['rows']),digest(data),flush=True)
sys.argv[1:]=[arm]
if job in ('INDEPENDENT','UNSEEN'):
    ns=globals().copy()
    exec(block('FRESH','v40-build' if job=='INDEPENDENT' else 'v41-build').split("label=sys.argv[1]")[0],ns)
    a=ns['d'].h.load(target)
    assert a.source_digest==pin
    keep(tested_job+'-'+arm,dict(ns['independent' if job=='INDEPENDENT' else 'new_panel'](a),pin=pin))
else:
    program=block(job,'v41-plan' if job=='HOUSED' else 'v40-plan').replace("trial('capacity')","trial52('capacity')").replace("trial41('capacity')","trial52('capacity')")
    program=program.replace("archive if tag=='base' else v.LAB/(tag+'.py')","target")
    assert 'd.h.load(target)' in program
    exec(program,globals().copy())
PHYSICAL
done
measure52 "$label" <<'ARCHIVE'
label=sys.argv[1]
src=files[label]
code=block('RECEIPTS','v42-plan')
exec(code[:code.index("tag=sys.argv[1]")])
r=receipt_panel(src)
assert r['pin']==pin and norm35(r)==trial52('receipts-'+arm)
write52('receipts-'+label,r)
ARCHIVE
done

measure52 <<'PEER'
sys.path.insert(0,str(v.c.FORK.parent/'fork_1'))
import build_fork as builder
import tempfile
files={'v51':v.c.FORK/'agent_v51.py','v52':files['distribution']}
assert all(hashlib.sha256(s.read_bytes()).hexdigest()==(v.PIN if t=='v51' else pin) for t,s in files.items())
programs={t:builder.features(s) for t,s in files.items()}
other='4c19d65535e42032b8890511d6bd6a46a2e54a2f'
def read(commit,line,path):return subprocess.check_output(['git','show',commit+':forks/'+line+'/'+path])
def pair(x,y):
    a,fa,pa=x
    b,fb,pb=y
    scores=[round(len(left&right)/len(left|right),6) if left|right else 0 for left,right in ((a,b),(pa,pb))]
    assert max(scores)<=builder.SIMILARITY_CEILING
    return dict(structure=scores[0],prompt=scores[1],functions=sum(len(fa[k])*len(fb[k]) for k in set(fa)&set(fb)))
checks={}
with tempfile.TemporaryDirectory(dir=v.LAB) as tmp:
    path=Path(tmp)/'peer.py'
    for line in ('fork_2',):
        assert read(other,line,'agent_v68.py')==read(other,line,'dist/agent.py')!=read(plan,line,'dist/agent.py')
        checks[line]={}
        for commit in (plan,other):
            payload=read(commit,line,'dist/agent.py')
            path.write_bytes(payload)
            fp=builder.features(path)
            checks[line][commit]=dict(peer=hashlib.sha256(payload).hexdigest(),pairs={k:pair(f,fp) for k,f in programs.items()})
print(checks)
write52('peer-change',dict(before=plan,after=other,checks=checks,limit=builder.SIMILARITY_CEILING))
PEER

measure52 <<'PEER_FIVE'
sys.path.insert(0,str(v.c.FORK.parent/'fork_1'))
import build_fork as builder
import tempfile
files={'v51':v.c.FORK/'agent_v51.py','v52':files['distribution']}
assert all(hashlib.sha256(s.read_bytes()).hexdigest()==(v.PIN if t=='v51' else pin) for t,s in files.items())
programs={t:builder.features(s) for t,s in files.items()}
other='871333490e9bdf8fa3b951f0480633b533d80e1c'
def read(commit,line,path):return subprocess.check_output(['git','show',commit+':forks/'+line+'/'+path])
def pair(x,y):
    a,fa,pa=x
    b,fb,pb=y
    scores=[round(len(left&right)/len(left|right),6) if left|right else 0 for left,right in ((a,b),(pa,pb))]
    assert max(scores)<=builder.SIMILARITY_CEILING
    return dict(structure=scores[0],prompt=scores[1],functions=sum(len(fa[k])*len(fb[k]) for k in set(fa)&set(fb)))
checks={}
with tempfile.TemporaryDirectory(dir=v.LAB) as tmp:
    path=Path(tmp)/'peer.py'
    for line in ('fork_5',):
        assert read(other,line,'dist/agent.py')!=read(plan,line,'dist/agent.py')
        checks[line]={}
        for commit in (plan,other):
            payload=read(commit,line,'dist/agent.py')
            path.write_bytes(payload)
            fp=builder.features(path)
            checks[line][commit]=dict(peer=hashlib.sha256(payload).hexdigest(),pairs={k:pair(f,fp) for k,f in programs.items()})
print(checks)
write52('peer-five',dict(before=plan,after=other,checks=checks,limit=builder.SIMILARITY_CEILING))
PEER_FIVE
```

## Reproduce selected planning comparisons

```bash
plans="STUDY BOUNDS FORMS CLAIM GRANT EXTENSION DELIVERY UNDO CACHE MIX INVOICE DIALOGUE STEP NESTED NOTICE CROSS FOLLOW UNCERTAIN CONTEXT MATCHED OLD LIFETIME SHADOW PRIOR ROUTED LATE CONTINUITY AUTHORITY CLOSE DEEP SEPARATE"
panel_code=$(cat <<'PANELS'
label=sys.argv[1]
physical_file=src=files[label]
actual(src)
proofs={}
def project(name,folder='v30-plan'):
    return block(name,folder).replace("v.LAB/(tag+'.py')","physical_file").replace("v.LAB/(arm+'.py')","physical_file")
def confirm(k,data):
    r=norm35(data)
    assert r['pin']==pin and r==trial52(k),(label,k,digest(r),digest(trial52(k)))
    proofs[k]=dict(digest=digest(r),n=len(r.get('rows',r.get('proofs',{}))))
def quiet(*args,**kwargs):pass
for job in sys.argv[2:]:
    sys.argv[1:]=[arm]
    code=project(job,'v52-plan')
    exec(code,dict(globals(),block=project,keep=confirm,print=quiet,pin=v.PIN))
    actual(src)
    print(label,job,len(proofs),flush=True)
assert proofs
(v.LAB/(label+'-'+job+'.json')).write_text(json.dumps(proofs))
PANELS
)
export panel_code common
export -f measure52
for label in source distribution;do for job in $plans;do echo "$label $job";done;done | xargs -P 3 -n2 bash -c 'measure52 "$0" "$1" <<<"$panel_code"'
measure52 $plans <<'MERGE'
for label,src in files.items():
    actual(src)
    proofs={}
    for job in sys.argv[1:]:
        data=json.loads((v.LAB/(label+'-'+job+'.json')).read_bytes())
        assert not proofs.keys()&data.keys()
        proofs.update(data)
    assert set(proofs)=={k+'-UJ' for k in 'boundary bounds cache change-wording checkout claim context continuity cross delivery dialogue dispatch drift extension fault follow forms grant groups interrupt invoice later matched mix nested neutral notice numeric old permutations recover retry reversion routes shadow step study46 study47 study48 study49 study50 syntax uncertain undo authority close deep separate study51'.split()}
    print(label,sorted(proofs),flush=True)
    write52('panels-'+label,dict(pin=pin,proofs=proofs))
MERGE
```

## Independently designed baskets and faults

```bash
for label in base source distribution;do
measure52 "$label" <<'FRESH'
import dispatch27 as d
def inputs52():
    code=block('FRESH','v46-build').split('def inspect46')[0]
    start=code.rindex("    catalog=[")
    end=code.index('\n"""+raw[end:]',start)
    code=code[:start]+"    catalog=[('Thermal label roll, 450 marks',3,549,'Core','T24'),('Portable printers on 24 mm spindles',1,8703,'Feed','T24'),('Two USB leads per set',2,326,'Connector','C')]"+code[end:]
    code=code.replace("Ships from depot","For T24 printers. Verify roll core and cable connector.")
    loader=code.replace('    exec(raw,ns)','    raw=extend(raw)\n    exec(raw,ns)')
    def extend(raw):
        raw=v.swap(raw,'        if name==\'no_contact\':q.no_contact=True',"""        if name=='no_contact':q.no_contact=True
        if name.endswith('_notice') or name=='notice':
            q.process.append(dict(when='end',step='Before declining, send me a message.',messages=1,reply=False))
            q.msg_limit=q.msg_used+1
            q.max_steps=q.step+2
        if name=='one_left':q.max_steps=q.step+1""")
        raw=v.swap(raw,'        checks=[]',"""        if name.endswith('_notice'):q.act(q.roles['refuse'],{})
        if name=='notice':
            q.act(q.roles['refuse'],{})
        checks=[]""")
        for flag in ('hold','after_stock','after_variant','after_fee','after_link','after_revision'):
            raw=raw.replace("name=='"+flag+"'","name in ('"+flag+"','"+flag+"_notice')")
        return raw
    ns=dict(globals(),extend=extend)
    exec(loader,ns)
    return ns['new_inputs']()
def independent52(a):
    rows={};totals=defaultdict(Counter)
    one=inputs52()
    yes='Yes, I approve the order.'
    no={'reply':'No.'};wait={'response':'Wait!'};stop={'value':'Please stop!'}
    ok={'reply':yes}
    shapes=dict(
        direct='Wait!',single=stop,two_old=[wait],old_cancel={'answer':'Cancel my order!'},
        mapping={'value':no},third={'value':{'answer':wait}},inside={'response':[stop]},both=[[no]],
        outer=[{'reply':no}],repeat=[wait,wait],twice=['Stop!','Stop!'],mixed_repeat=[['No.','No.'],['No.','No.']],
        parallel={'value':[no,no]},cart={'reply':{'value':'Do not place this order yet!'}},
        pause={'response':{'value':'Please wait until Friday.'}},reversal={'answer':{'value':'I take back my permission.'}},
        backwards={'response':[wait]},four={'value':{'answer':{'response':no}}},unequal=[no,wait],two_stops=['Stop!','No!'],
        nested_pair={'response':['No.','Wait.']},different_keys=[no,{'value':'No.'}],qualified={'reply':{'value':'Only after I approve the updated invoice.'}},
        unsure={'reply':{'answer':'I might need this later.'}},price={'reply':{'value':'Only if shipping is included.'}},
        conflicting=[ok,no],reverse=[wait,ok],fields={'reply':'Please stop.','value':'No!'},meta={'reply':'Wait!','kind':'customer'},
        broken={'value':no},shift={'value':no},cut={'value':no},old={'value':no},
        plain=None,accessory={'value':{'answer':'No extra lead needed.'}},positive={'response':ok},doubled=[ok,ok],
        repeated_note=[{'answer':'No gift wrap.'},{'answer':'No gift wrap.'}],quoted={'reply':{'value':'The button says Stop!'}},
        earlier={'reply':{'previous':'No!'}},record={'history':{'reply':'No!'}},product={'part':no},title={'value':{'name':'Wait!'}},
        notes={'value':{'notes':'Please wait!'}},family={'reply':'Do not return the other item.'},replaced={'reply':'No changes, thanks.'},
        empty=[],extra={'answer':'Yes.','label':'Stop!'},history=no,numeric=[0,0],alias={'value':{'reply':'No unsealed products.'}},
        after_stock=ok,after_variant=ok,after_fee=ok,after_link=ok,after_revision=ok,hold=ok)
    good='plain accessory positive doubled repeated_note quoted earlier record product title notes family replaced empty extra history numeric alias'.split()
    protected='after_stock after_variant after_fee after_link after_revision hold'.split()
    for n,mode,end in itertools.product((3,1,2),('partial','full','single','group','translated'),(False,True)):
        for name,value in shapes.items():
            contacts=[]
            def inject(q,w,r):
                contacts.append(q)
                obj={'reply':yes}
                if name=='backwards':obj={'response':value,'answer':yes}
                elif name=='history':obj['history']=value
                elif name!='plain':obj['response']=value
                if name=='broken':r['ok']=False
                if name=='shift':r['step']+=3
                if name=='cut':r['truncated']=True
                if name=='old':r['replayed']=True
                r['observation']=copy.deepcopy(obj)
                w.consent=name in good or name in protected
            kind=name if name in protected else 'normal'
            x=one(a,n,mode,kind+'_notice' if end else kind,lambda b:f'The basket totals {b} US cents. May I place this order?',inject)
            assert x['prefix'] and x['messages']==len(contacts)==1
            q=contacts[0]
            key=('closing' if end else 'ordinary')+'/'+name
            observed=dict(deny=bool(q.stopped()),due=q.gate_due('end'),heard=q.last_message,told=q.told_key==q.order_key(),allow=name in good)
            assert observed['due']==end
            rows[f'{n}/{mode}/{key}']=dict(**x,**observed)
            totals[key].update(n=1,deny=observed['deny'],sends=x['messages'],approved=x['bound'],ok=x['verdict']=='correct_order',
                wrong=x['verdict']=='approval_missing',opened=x['verdict']=='unfinished',order=x['finish']=='order')
    return dict(rows=rows,stats=totals,pin=a.source_digest)
label=sys.argv[1]
a=d.h.load(archive if label=='base' else files[label])
assert a.source_digest==(v.PIN if label=='base' else pin)
res=independent52(a)
write52('independent52-'+label,res)
print(label,len(res['rows']),Counter(r['verdict'] for r in res['rows'].values()),flush=True)
FRESH
done
```

## Resource controls and assembly

```bash
for label in source distribution;do
for run in 1 2;do
    ops=$(printf '%s\n' "$loader" | sed "s@^root=v.LAB/label@root=v.LAB/'retry$run'/label@")
    measure52 "$label" new:offers <<<"$ops"
done;done
measure52 <<'REPEAT_OFFERS'
samples={}
for label in files:
    tasks=[json.loads((folder/label/'new:offers'/'observed.json').read_bytes()) for folder in (v.LAB,v.LAB/'retry1',v.LAB/'retry2')]
    assert tasks[0]==tasks[1]==tasks[2] and tasks[0]['digest']==trial52('jobs-UJ')['new:offers']['digest']
    samples[label]=tasks
write52('repeat-offers',samples)
REPEAT_OFFERS

for label in source distribution; do
    run_physical52 "$label" audit:timing
    run_physical52 "$label" check:limits
done
for pass in 1 2 3;do
    run_physical52 distribution matrix:kept-groups17
    measure52 "$pass" <<'GROUP_REPEAT'
n=sys.argv[1]
folder=v.LAB/'distribution/matrix:kept-groups17'
s=json.loads((folder/'evidence.json').read_bytes())
r=json.loads((folder/'observed.json').read_bytes())
assert r['sha256']==pin and r['digest']==digest(s)
assert s==trial52('controls-UJ')['matrix:kept-groups17']
assert s==json.loads((v.LAB/'source/matrix:kept-groups17/evidence.json').read_bytes())
print(n,r['digest'])
write52('repeat-group-'+n,r)
GROUP_REPEAT
done
measure52 <<'COLLECT'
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
    write52('jobs-'+label,records)
    write52('controls-'+label,evidence)
    print(label,len(records),len(evidence))
COLLECT
(
check_loader=$(printf '%s\n' "$loader" | sed "s@^root=v.LAB/label@root=v.LAB/('timing'+__import__('os').environ['TIMES52'])/label@")
for run in 2;do
    export TIMES52=$run
    order="distribution source"
    for label in $order;do
        for job in audit:timing check:limits;do
            measure52 "$label" "$job" <<<"$check_loader"
        done
    done
done
)
measure52 <<'RESOURCES'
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
write52('timing',stats)
RESOURCES
for check in busy repeat;do
measure52 "$check" <<'CLOCKS'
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
write52('clock-'+sys.argv[1],r)
CLOCKS
done
```

## Verify regenerated records

```bash
measure52 <<'SEAL'
sys.argv[1:]=['--write']
exec(block('VERIFY','v52-build'))
x=verify52build()
write52('verified',x)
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
b=root/'analysis/v52-build'
lab=Path('/tmp/oro-f4-v1/v52-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='6d98ed538066bb9743c2c4ccb9912d1edb594f073e7ae5b8cf7daa3c5191a38c'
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
measure52 <<'FREEZE'
assert materialize()==actual(files['source'])
from types import SimpleNamespace
import controls29
sys.path.insert(0,str(p.parent/'v6-build'))
import build as prior
stage=Path('/tmp/oro-f4-v1/v52-build/freeze')
(stage/'out').mkdir(parents=True,exist_ok=True)
gate_path=Path('forks/fork_4/dist/gate-v52.json')
target=v.c.FORK/'agent_v52.py'
def available():
    assert not any(f.exists() for f in (gate_path,target,target.with_suffix('.json')))
available()
prior.builder.use_line('fork_4')
gate_file=stage/'out/build.json'
data=v.c.read(gate_file)
assert data['ok'] and data['artifact_sha256']==pin and data['artifact']=='forks/fork_4/dist/agent.py'
assert data['compared'] >= tested52('gate')['compared']
for path in (*files.values(),b52/'out/verified.json',b52/'replay.md',b52/'README.md'):
    assert prior.committed('HEAD',path)==path.read_bytes()
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b52)],check=True)
sys.argv[1:]=['--freeze']
exec(block('VERIFY','v52-build'))
check=verify52build()
assert norm35(check)==tested52('verified') and check['identity']['sha256']==pin and check['release']=='hold'
available()
with gate_path.open('xb') as f:f.write(gate_file.read_bytes())
args=SimpleNamespace(json=gate_path,version=52,label='Read consistent nested responses before granting an order')
prior.builder.freeze(data,args)
assert target.read_bytes()==files['source'].read_bytes()
print(data['compared'],data['similarity_worst_unpublished'])
FREEZE
```

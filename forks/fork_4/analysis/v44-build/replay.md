# fork_4 v44 physical comparison and freeze

From private/oro at the committed build run the first two blocks in a single shell to verify the recorded evidence. Regeneration requires an isolated snapshot with the [v44 planning trials](../v44-plan/README.md), temporary space and the archived inputs. Use a clean working directory with v43 bytes for installation. Commit the new source before the first public build and commit its evidence before the independent comparison. No external traffic or new model calls. The final archive block is for one-time use only.
## Physical paths and pins

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v44-build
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
v.BASE='1a568104adc215d13c0be8d9936de5b92e731ec0'
v.PIN='c61d9311a526b0958fa42892183fb848e004c06675e46392a6674d06cc2162ad'
v.LAB=Path('/tmp/oro-f4-v1/v44-build')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v44-plan'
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
    raw=v.c.git(v.BASE,'agent_v43.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v43.py',))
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
b=p.parent/'v43-build'
build='f320ba2be21e126312bf9b92404dca308567ff3b'
def write39(k,x,folder=b/'out'):
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v39-build')
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}

pin=v.PIN
archive=v.c.FORK/'agent_v43.py'
def check44():
    src=base().encode()
    assert v.c.git(build,'agent.py')==v.c.git(build,'dist/agent.py')==src
    assert tested43('verified')['identity']['sha256']==v.PIN and len(src)==899543
    for name in ('agent_v43.json','dist/gate-v43.json'):
        raw=v.c.git(v.BASE,name)
        assert raw==(v.c.FORK/name).read_bytes()
    assert json.loads(archive.with_suffix('.json').read_bytes())['build_commit']==build
    assert v.c.git(build,'analysis/v43-build/out/verified.json')==(b/'out/verified.json').read_bytes()
    return dict(sha256=v.PIN,freeze=v.BASE,build=build,bytes=len(src))
def trial(k):return out(k,'v40-plan')

def tested40(k):return out(k,'v40-build')
def trial41(k):return out(k,'v41-plan')

def tested41(k):return out(k,'v41-build')
def trial42(k):return out(k,'v42-plan')

def tested42(k):return out(k,'v42-build')
def trial43(k):return out(k,'v43-plan')

def tested43(k):return out(k,'v43-build')
def trial44(k):return json.loads((work/'out'/(k+'.json')).read_bytes())

plan='14d14f4a37092c4bc3815141780166109d6ec9ce'
arm='NZ'
pin='914fb1d33dcb86a03cc89b90cb57a539fc7d5f39ec046313e5d0c6c7dad04152'
b44=p.parent/'v44-build'
def tested44(k):return out(k,'v44-build')
def write44(k,data):(b44/'out'/(k+'.json')).write_text(json.dumps(data,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==pin and len(raw)==899907
    return raw.decode()
@cache
def variant(code):
    if code=='base':return base()
    assert code==arm
    return actual(files['source'])
v.variant=variant
def materialize():
    assert check44()==trial44('capacity')['reference']
    for f in ('replay.md','out/verified.json','out/capacity.json'):
        assert v.c.git(plan,'analysis/v44-plan/'+f)==(work/f).read_bytes()
    ns=globals().copy()
    program=block('VARIANTS','v44-plan')
    exec(program[:program.index('tags={}')],ns)
    result=ns['patch44'](arm)
    compile(result,'agent.py','exec')
    assert trial44('verified')['selected']==arm and v.c.info(result)==trial44('verified')['candidate'] and v.c.info(result)['sha256']==pin
    return result
COMMON
)
measure44() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
```

## Check saved observations

```bash
measure44 <<'VERIFY'
def confirm44():
    checks={}
    for job in ['adverse','units','pressure','late','receipt','supplied','receipts','independent','history','integrated','housed','unseen','panels','independent44']:
        a=tested44(job+'-source')
        assert a==tested44(job+'-distribution') and a['pin']==pin,job
        checks[job]=dict(n=len(a.get('rows',a.get('episodes',a.get('proofs',{})))),digest=digest(a))
        if job=='receipts':assert a==trial44(job+'-'+arm) and len(a['episodes'])==74 and a['counts']['exact']==65
        elif job=='panels':
            assert len(a['proofs'])==12
            for key,proof in a['proofs'].items():assert digest(trial44(key))==proof['digest']
        elif job not in ('history','integrated','independent44'):assert dict(a,pin=v.PIN)==tested43(job+'-source'),job
    for job in ('history','integrated'):
        previous=tested43(job+'-source')['rows']
        record=tested44(job+'-source')['rows']
        ref=trial44('history-'+arm)['results'][job]['rows']
        assert set(previous)==set(record)==set(ref) and len(record)==(703 if job=='integrated' else 578)
        totals=defaultdict(Counter)
        for k,r in record.items():
            task,mode=k.split('/')
            x,y=r['base'],r['candidate']
            assert x==previous[k]['candidate']==y and not y['faults'] and ref[k]==[digest(x)]*2
            if y['stop']=='order' and r['approval']:assert y['approved']
            totals[mode].update(n=1,diff=x!=y,orders=y['verdict']=='correct_order',refusals=y['verdict']=='correct_decline',miss=y['verdict']=='false_decline',open=y['verdict']=='unfinished',steps=y['steps']-x['steps'],contacts=y['messages']-x['messages'])
        assert totals==tested44(job+'-source')['stats'] and totals['group']['diff']==0
        if job=='integrated':assert totals['single']==dict(n=540,diff=0,orders=329,refusals=88,miss=117,open=6,steps=0,contacts=0)
        checks[job]['stats']=totals
    x,y=(tested44('independent44-'+lab) for lab in ('base','source'))
    assert x['pin']==v.PIN and len(y['rows'])==705 and x['rows'].keys()==y['rows'].keys()
    different=Counter()
    for k,r in y['rows'].items():
        name=k.split('/')[-1];old=x['rows'][k]
        assert old['prefix']==r['prefix'] and r['cart']==old['cart']
        if r==old:continue
        different[name]+=1
        if name=='whole':
            assert not old['finish'] and r['verdict']=='correct_order' and r['bound'] and r['wire'][:-1]==old['wire']
        elif name in ('after_facts','after_label','after_request','after_revision','optional_change'):
            assert old['finish']=='order' and not r['finish'] and r['wire']==old['wire'][:-1] and r['messages']==old['messages']
        elif name in ('after_stock','after_option','after_cost','after_fee'):
            assert dict(r,checks=old['checks'])==old and not r['finish'] and not r['checks'][0]['consent']
        else:
            assert name in ('optional_repeat','optional_again') and r['finish']==old['finish']=='order'
            assert len(r['checks'])==2 and not r['checks'][0]['stop'] and r['messages']==(2 if name=='optional_again' else 1)
    assert different==dict.fromkeys('whole after_facts after_label after_request after_revision optional_change after_stock after_option after_cost after_fee optional_repeat optional_again'.split(),15)
    for name in ('after_variant','after_sku','after_note','replay','delivery','shipping','charge','tax','due_bad'):
        assert y['stats'][name]['ordered']==15
    checks['independent44']['differences']=different
    later=tested44('later-source')
    assert later==tested44('later-distribution') and later['pin']==pin
    for name,(n,count) in {'crossed':(216,6),'end':(64,0),'finish':(972,6)}.items():
        z=later['panels'][name]
        assert z['n']==n and len(z['changes'])==count
        if name=='crossed':
            assert z['control']==physical34('crossed')['source']
        else:
            ref=audit('trial-DE')[name]
            assert z['control']==ref['digest'] and ref['counts']==z['previous']
            assert all(v==z['now'][k] for k,v in z['previous'].items() if k not in ('change34','changeD'))
        for k,(before,after) in z['changes'].items():
            old=copy.deepcopy(before);where='at_purchase' if name=='crossed' else 'stop'
            assert old[where]['reason']=='required step pending' and after[where]['reason']=='order not verified'
            old[where]['reason']=after[where]['reason']
            if name=='crossed' and old['reason']!=after['reason']:
                assert old['reason']=='required step pending' and after['reason']=='order not verified'
                old['reason']=after['reason']
            assert old==after,(name,k)
    checks['later']=dict(digest=digest(later),rows=1252,reason_only=12)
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
    rec=tested44('fresh-'+label)
    assert rec['label']==label and rec['pin']==pin and rec['hits']['path'] and len(rec['cases'])==570
    counts=defaultdict(Counter)
    previous=tested43('fresh-source')['cases']
    assert len(rec['changes'])==24 and set(rec['changes'])<=rec['cases'].keys()
    for k,pair in rec['cases'].items():
        lang,width,delta,case,fault=k.split('/')
        x,y=pair['base'],pair['PO']
        assert x['prefix']==y['prefix'] and x['cost']==y['cost'] and x['options']==y['options'] and x['owners']==y['owners']
        assert not y['order'] or x['order'] and y['wire']==x['wire']
        old=previous[k]
        assert old['base']==x
        if k in rec['changes']:
            note=rec['changes'][k]
            assert note['before']==old['PO'] and note['after']==y and digest(note['wire'])==y['wire']
            assert fault=='stock' and width=='3' and old['PO']['done']=='order' and y['done']=='decline'
            assert dict(old['PO'],done='decline',order=False,wire=y['wire'])==y
        else:
            assert y==old['PO']
            if case!='clean' or fault in ('unknown','unread','shared'):assert x==y
        if fault=='clear' and case=='correct':assert y['order']
        if fault=='clear' and case=='clean':assert x['order'] and not y['order']
        counts[case+'/'+fault].update(n=1,was=x['order'],now=y['order'],diff=x['wire']!=y['wire'],open=not y['done'])
    assert counts==rec['counts']
    return dict(cases=len(rec['cases']),stats=counts,digest=digest(rec['cases']))
def check_kept(data):
    s=block('RETAINED','v35-plan')
    ns=dict(globals())
    exec(s[s.index('def substitute'):s.index('m.read=')]+s[s.index('def compare_retained'):s.index("save('legacy-")],ns)
    prior=report('chosen-legacy')
    assert len(prior)==34
    for job,x in prior.items():
        ns['compare_retained'](job,x,data['matrix:'+job])
source='ab803c80cc67ba2591ccdf3275ff04865a2bd29a'
def verify44build():
    assert materialize()==actual(files['source'])
    g=tested44('gate')
    assert g['ok'] and g['compared']>=457 and g['source_bytes']==g['artifact_bytes']==899907<g['limit_bytes']==900000
    assert g['artifact_sha256']==pin and g['artifact']=='forks/fork_4/dist/agent.py'
    assert g['agent_main'] and g['similarity_ok'] and g['size_ok'] and not any(g[k] for k in ('identity_findings','security_faults','team_identity','explanatory_text'))
    assert v.c.git(source,'agent.py')==actual(files['source']).encode()==actual(files['distribution']).encode()
    versions=sorted(int(t.stem[7:]) for t in v.c.FORK.glob('agent_v*.py') if int(t.stem[7:])<44)
    assert len(versions)==39 and versions[-1]==43
    priorfiles=[str(v.c.FORK/file) for n in versions for file in (f'agent_v{n}.py',f'agent_v{n}.json',f'dist/gate-v{n}.json')]
    subprocess.run(['git','diff','--exit-code',plan,'--',str(work),*priorfiles],check=True)
    stats={};timed={}
    reference=trial44('jobs-'+arm)
    previous=trial44('controls-'+arm)
    for label in files:
        rr=tested44('jobs-'+label);ctrl=tested44('controls-'+label)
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
            obj=tested44('extra-'+label+'-'+job)
            assert obj['pin']==pin and obj['hits']['path'] and obj['file']==label and obj['job']==job and obj['proof']
            if job not in ('GRID','SPECIFICT','RACE','SHAPES','FINISH','NOTICES'):
                for k,content in obj['proof'].items():assert digest(review(k))==content
            if job=='RACE':assert obj['proof']=={'race-PO':'fcf9bf3f9b4c898cb2be99c7c6269a4ec66564d5fafcdca93e0a57c2c88c60a0'}
            else:assert obj['proof']==tested43('extra-'+label+'-'+job)['proof']
            extra[job]=obj['proof']
        extra['fresh']=verify_fresh(label)
        assert tested44('fresh-'+label)['cases']==tested44('fresh-source')['cases']
        repeat=tested44('stability-'+label)
        assert repeat['label']==label and repeat['pin']==pin and len(repeat['runs'])==3
        assert all(r==repeat['runs'][0] and r['full']==ctrl['matrix:kept-challenge']['observed'] and r['n']==153 for r in repeat['runs'])
        extra['stability']=repeat['runs']
        stats[label]=dict(jobs=len(rr),families=146,rows=18328,inherited=34,controls=11,extra=extra,
            observed={k:x['digest'] for k,x in rr.items() if k not in ('audit:timing','check:limits','check:static')})
    assert stats['source']==stats['distribution']
    return dict(identity=dict(**profile(arm),arm=arm,source=source,previous=versions,base=v.PIN,plan=plan,compared=g['compared']),
        paths=stats,results=confirm44(),resources=timed,release='hold',paid=False,submitted=False,
        evidence={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((b44/'out').glob('*.json')) if f.stem!='verified'})
if not set(sys.argv[1:])&{'--write','--freeze'}:
    assert norm35(verify44build())==tested44('verified')
    print('verified',pin)
VERIFY
```

## Materialize the exact plan

```bash
measure44 <<'INSTALL'
assert all(f.read_bytes()==base().encode() for f in files.values())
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
b=root/'analysis/v44-build'
lab=Path('/tmp/oro-f4-v1/v44-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='914fb1d33dcb86a03cc89b90cb57a539fc7d5f39ec046313e5d0c6c7dad04152'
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
joblist=$(measure44 <<'JOBS'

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
prior_arm='KVF'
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
        '4e918c24291c42008d414045e047967279deb31640ebe4e449cf32936d7cd296':v.PIN,v.PIN:new['sha256'],'v42':'v43'}.get(r,r)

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
    exec(compile(program,'<v44-replay>','exec'),ns)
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
    expected=trial44('jobs-NZ')[kind]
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
    runme(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v43')").replace("extra='revised_fields","extra='approved_scope verify_receipt exact_aisles rescue_log rejected_variant revised_fields").replace("methods='amend","methods='approval_scope send_allowed check_duties rescue_scoped basket_owners recall_products rescue_room rescue_receipt rescue_plan rescue_restore rescue_checkout rescue_empty grouped_reply same_variant switched_variant amend"))
    assert list(captured)==['final-'+key],captured.keys()
    found=captured['final-'+key]
    if kind=='audit:coverage':
        assert (root/kind/'witness').is_file()
        hits['worker']=1
    if kind=='check:static':
        assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
    else:
        expected=substitute42(tested43('controls-source')[kind],arm)
        if kind in ('audit:timing','check:limits'):
            t=found if job=='timing' else found['result']
            assert not t['needs_review'] and (t['digests']==expected['digests'] if job=='timing' else t['results']==expected['result']['results'])
        elif found!=trial44('controls-'+arm)[kind]:
            record('discrepancy',found,root/kind)
            raise AssertionError((kind,digest(found),digest(expected)))
    record('evidence',found,root/kind)
    summary=dict(digest=digest(found))
assert hits['path'] or hits['worker'] or kind=='audit:index' and hits['text'],(kind,hits)
assert target.read_text()==raw
record('observed',dict(file=label,job=kind,sha256=pin,hits=hits,**summary),root/kind)
LOADER
)
run_physical44() {
  local label="$1" job="$2" log="/tmp/oro-f4-v1/v44-build/$1-$2.log"
  measure44 "$label" "$job" <<<"$loader" > "$log" 2>&1 || { echo "failed $label $job"; tail -8 "$log"; return 1; }
}
export -f measure44 run_physical44
export common loader

for label in source distribution;do
    printf '%s\n' "$joblist" | grep -Ev '^(audit:timing|check:limits)$' | xargs -P 5 -n1 bash -c 'run_physical44 "$0" "$1"' "$label"
done
```

## Additional retained families, independent cases and repeats

```bash
(
set -euo pipefail
plan=forks/fork_4/analysis/v44-build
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
v.LAB=Path('/tmp/oro-f4-v1/v44-build')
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

b=p.parent/'v44-build'
plan='a3d833caae0c98317c1f7105a144416fe93cea94'
pin='84c666ea18a2e4b1ce9c09f0c3fe6ee4d8f63bc80f1e7b653e3ca8ca4822c143'
arm='PO'
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
def write38(k,x,folder=b/'out'):
    x['pin']='914fb1d33dcb86a03cc89b90cb57a539fc7d5f39ec046313e5d0c6c7dad04152'
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v44-build')
def actual(path):
    raw=Path(path).read_bytes()
    assert len(raw)==899907 and hashlib.sha256(raw).hexdigest()=='914fb1d33dcb86a03cc89b90cb57a539fc7d5f39ec046313e5d0c6c7dad04152'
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
    local log="/tmp/oro-f4-v1/v44-build/$1-more-$2.log"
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
previous=out('fresh-source','v43-build')['cases']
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
    if y!=ref:
        changes[k]=dict(before=ref,after=y,wire=t['wire'])
        assert not y['order'] and ref['order'] and fault in ('stock','currency','surcharge'),(k,y,ref)
    elif case!='clean' or fault in ('unknown','unread','shared'):assert x==y,(k,x,y)
    if fault=='clear' and case=='correct':assert y['order'],(k,x,y)
    if fault=='clear' and case=='clean':assert x['order'] and not y['order'],(k,x,y)
    counts[case+'/'+fault].update(n=1,was=x['order'],now=y['order'],diff=x['wire']!=y['wire'],open=not y['done'])
    pairs[k]=pair
assert hits['path'] and actual(target)==raw
write38('fresh-'+label,dict(label=label,pin=pin,hits=hits,cases=pairs,counts=counts,changes=changes))
print(label,Counter(k.split('/')[-1] for k in changes),len(pairs),counts['clean/clear'],counts['correct/clear'])
EXTRA_CASES
measure38 "$label" <<'REPEAT'
pin='914fb1d33dcb86a03cc89b90cb57a539fc7d5f39ec046313e5d0c6c7dad04152'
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

## Normal observation and direct hydration

```bash
for label in source distribution;do
for kind in integrated history; do
measure44 "$label" "$kind" <<'TRACES'
import dispatch27 as d
label,kind=sys.argv[1:]
src=files[label]
a=d.h.load(src)
assert a.source_digest==pin
entry='HISTORY' if kind=='integrated' else 'DIRECT'
exec(block(entry,'v41-plan').split('tag=sys.argv[1]')[0])
history=tested43(kind+'-source')['rows']
goal=trial44('history-'+arm)['results'][kind]['rows']
rows={};total=defaultdict(Counter)
for c,r,t,g in d.h.panel():
    k=c['task']
    for mode in ('single','group'):
        key=k+'/'+mode
        if key not in goal:continue
        x=history[key]['candidate']
        y=execute(a,c,t,mode)
        assert not y['faults'] and x['prefix']==y['prefix']
        assert goal[key]==[digest(x),digest(y)] and x==y,key
        total[mode].update(n=1,diff=x!=y,orders=y['verdict']=='correct_order',refusals=y['verdict']=='correct_decline',miss=y['verdict']=='false_decline',open=y['verdict']=='unfinished',steps=y['steps']-x['steps'],contacts=y['messages']-x['messages'])
        rows[key]=dict(world=g['family'],race=g['race'],source=g['v26_verdict'],lines=len(c['lines']),approval=c['approval'],base=x,candidate=y)
assert rows.keys()==goal.keys()
write44(kind+'-'+label,dict(pin=pin,rows=rows,stats=total))
print(label,kind,dict(total))
TRACES
done
done
```

## Prior panels, new cart probes and archived requests

```bash
for label in source distribution;do
for job in ADVERSE UNITS PRESSURE LATE DELIVERY TRANSMIT INDEPENDENT HOUSED UNSEEN; do
measure44 "$label" "$job" <<'PHYSICAL'
label,job=sys.argv[1:]
target=files[label]
raw=actual(target)
tested_job={'ADVERSE':'adverse','UNITS':'units','PRESSURE':'pressure','LATE':'late','DELIVERY':'receipt','TRANSMIT':'supplied','HOUSED':'housed','INDEPENDENT':'independent','UNSEEN':'unseen'}[job]
def keep(k,data):
    assert k==tested_job+'-'+arm and data['pin']==pin
    assert dict(norm35(data),pin=v.PIN)==tested43(tested_job+'-source')
    assert actual(target)==raw
    write44(tested_job+'-'+label,data)
    print(label,job,len(data['rows']),digest(data),flush=True)
sys.argv[1:]=[arm]
if job in ('INDEPENDENT','UNSEEN'):
    ns=globals().copy()
    exec(block('FRESH','v40-build' if job=='INDEPENDENT' else 'v41-build').split("label=sys.argv[1]")[0],ns)
    a=ns['d'].h.load(target)
    assert a.source_digest==pin
    keep(tested_job+'-'+arm,dict(ns['independent' if job=='INDEPENDENT' else 'new_panel'](a),pin=pin))
else:
    program=block(job,'v41-plan' if job=='HOUSED' else 'v40-plan').replace("trial('capacity')","trial44('capacity')").replace("trial41('capacity')","trial44('capacity')")
    program=program.replace("archive if tag=='base' else v.LAB/(tag+'.py')","target")
    assert 'd.h.load(target)' in program
    exec(program,globals().copy())
PHYSICAL
done
measure44 "$label" <<'ARCHIVE'
label=sys.argv[1]
src=files[label]
code=block('RECEIPTS','v42-plan')
exec(code[:code.index("tag=sys.argv[1]")])
r=receipt_panel(src)
assert r['pin']==pin and norm35(r)==trial44('receipts-'+arm)
write44('receipts-'+label,r)
ARCHIVE
done
```

## Reproduce the twelve planning comparisons

```bash
for label in source distribution;do
measure44 "$label" <<'ROUTED'
label=sys.argv[1]
src=files[label]
actual(src)
proofs={}
def project(name,folder='v30-plan'):
    return block(name,folder).replace("v.LAB/(tag+'.py')","src").replace("v.LAB/(arm+'.py')","src")
def confirm(k,data):
    r=norm35(data)
    assert r['pin']==pin and r==trial44(k),(label,k,digest(r),digest(trial44(k)))
    proofs[k]=dict(digest=digest(r),n=len(r.get('rows',r.get('proofs',{}))))
def quiet(*args,**kwargs):pass
for job in ('COMPARE','UNITS','RETRY','RESUMPTION','SHADOW','PRIOR','ROUTED'):
    sys.argv[1:]=[arm]
    code=project(job,'v44-plan')
    if job=='RESUMPTION':code=code.replace("('base','NC','NE','NZ')","('NZ',)")
    def capture(k,data):
        if k.startswith('routes-'):
            assert data['offset']==trial44(k)['offset']
        confirm(k,data)
    exec(code,dict(globals(),block=project,keep=capture,print=quiet,pin=v.PIN))
    actual(src)
    print(label,job,len(proofs),flush=True)
assert len(proofs)==12
write44('panels-'+label,dict(pin=pin,proofs=proofs))
ROUTED
done
```

## Independently designed baskets and faults

```bash
for label in base source distribution;do
measure44 "$label" <<'FRESH'
import dispatch27 as d
runner=block('HOUSED','v41-plan').split('def newcase')[0].split('import inspect',1)[1]
exec(runner.replace('                if initial:initial(q,w)','                return initial(q,w,wire,groups)'))
def assortment(n,required=True):
    c=dict(query='Please buy the following. ',approval=required,hidden=None,budget=0,lines=[],products=[])
    reads=[];edits=[]
    catalog=[('Refill cards for travel',3,841,'Network','Juniper'),('Bicycle lamp sets in pairs',2,6403,'Mount','Saddle'),('Air purifier replacement panels',5,312,'Frame','Raven')]
    for j,(group,qty,price,attr,want) in enumerate(catalog[:n]):
        c['query']+=f'{qty} units from the exact store category "{group}" with "{attr}" exactly "{want}". '
        c['lines'].append(dict(category=group,qty=qty,criterion=dict(field=attr,value=want)))
        c['budget']+=qty*price
        for option in (1,0):
            i=f'A{j}K{option}'
            c['products'].append(dict(id=i,category=group,aisle_name=group,name=f'{group} set {option+1}',brand='Larch',stock_ok=True,price=price-7*option,
                about_text='Ships from depot',facts={attr:'Maple' if option else want,'Revision':{'Pack':'Pair','Line':'Lime'}}))
            reads.append(dict(name='detail_product',args=dict(chosen_item_id=i)))
        edits.append(dict(name='put_quantity',args=dict(article=f'A{j}K0',verb_type='plus',count_needed=qty)))
    c['query']+=f"Spend at most {c['budget']} US cents in total. Order the cheapest in-stock combination. One listing per category. "
    if required:c['query']+='Ask me to approve the basket before purchasing. '
    c['query']+='You may send at most 3 messages. Finish within 55 tool calls.'
    return c,reads+edits+[dict(name='trolley_contents',args={}),dict(name='submit_purchase',args={})]
def check_one(a,n,mode,name,custom=None,reply=None):
    c,actions=assortment(n,not name.startswith('optional'))
    i=f'A{n-1}K0';total=c['budget'];b=total
    title=f'The basket totals {b} US cents.'
    if name.startswith('noun'):title=f'The order totals {b:,}.00 US cents.'
    if name=='wrong':title=f'The order totals {b+3} US cents.'
    if name=='other_unit':title=f'The order totals {b+2} credits.'
    if name=='due_bad':title=f'The amount due is {b+3} US cents.'
    if name=='due_exact':title=f'The amount due is {b} US cents.'
    if name=='notice_bad':title=f'The total is {b+2} US cents.'
    title+=dict(delivery=' Delivery costs 19 US cents.',shipping=' Shipping costs 55 US cents.',tax=' Tax adds 7 US cents.',included=' Shipping of 60 US cents is included.',none=' Delivery costs 0 US cents.',free=' Shipping is free.',charge=' Service fee of 45 US cents applies.',product=' I will order a different size.').get(name,'')
    text=custom(b) if custom else title+('' if name=='notice_bad' else ' May I place this order?')
    received=[]
    def inject(q,w,body,r,cut):
        if body['action']['name']!=q.ask_tool:return
        z=q.rows[i]
        if name=='whole':z['price']=int(z['price'])
        if name=='fraction':z['price']-=0.5
        if name=='money':z['currency']='AUD'
        if name=='changed':z['brand']='Maple'
        if name in ('replay','noun_replay'):r['replayed']=True
        if name in ('denial','noun_denial'):r['observation']={'value':'Please stop.'};w.consent=False
        if name=='old':r['step']-=1
        if name=='conditional':r['observation']={'value':'Yes, if delivery is free.'}
        if reply:reply(q,w,r)
        received.append(copy.deepcopy(r))
    def probe(q,w,wire,groups):
        assert q.basket_ok() and w.cart==q.cart_lines
        prefix=digest(wire);cut=len(wire);start=q.step
        if name=='no_contact':q.no_contact=True
        if name=='last':q.msg_limit=q.msg_used+1
        if name=='low':q.max_steps=q.step+1
        if name not in ('optional_plain','optional_new'):
            q.gate_stage='order'
            try:q.act(q.ask_tool,q.message_args(text))
            finally:q.gate_stage=''
        bound=bool(q.consent and q.order_key()==q.consent)
        earlier=q.block_reason
        z=q.rows[i]
        if name=='after_whole':z['price']=int(z['price'])
        if name=='after_option':q.options[i]=[('finish','matt')]
        if name=='after_label':z['name']+=' B'
        if name=='after_facts':z['facts']={'Revision':{'Pack':'Single','Line':'Lime'}}
        if name=='after_stock':z[q.stock_key]=False
        if name=='after_cost':z[q.price_key]-=1
        if name=='after_fee':q.charges=6
        if name=='after_revision' or name=='optional_new':q.version+=1
        if name=='after_request':q.request+=' Confirm the latest instruction.'
        if name=='after_note':z['about_text']='Pair changed to single'
        if name=='after_sku':z['id']='OTHER'
        if name=='after_variant':z['variant']='red'
        if name=='unrelated':q.rows['A0K1']['brand']='Cedar'
        if name=='pending':q.terminal_at=len(q.step_rows)
        if name in ('optional_change','optional_repeat','optional_again'):z['brand']='Cedar'
        checks=[]
        def attempt():
            q.act(q.buy_tool,{})
            checks.append(dict(stop=w.finish,why=q.block_reason,consent=bool(q.consent),due=q.gate_due('order')))
        attempt()
        if not w.finish and name in ('optional_repeat','optional_again'):
            if name=='optional_again':
                q.gate_stage='order'
                try:q.act(q.ask_tool,q.message_args(text))
                finally:q.gate_stage=''
            attempt()
        tail=wire[cut:]
        assert sum(t['name']==q.buy_tool for t in tail)<=1
        assert not [z for z in q.trace if z['kind'] in ('soft_crash','crash')]
        return dict(prefix=prefix,groups=groups,wire=tail,step=q.step-start,received=received,bound=bound,earlier=earlier,checks=checks,finish=w.finish,cart=w.cart,messages=w.messages,verdict=w.verdict())
    return execute(a,c,actions,mode,inject,probe)
def fresh(a):
    rows={};totals=defaultdict(Counter)
    scenarios='normal last whole fraction money changed after_whole after_option after_label after_facts after_stock after_cost after_fee after_revision after_request after_note after_sku after_variant unrelated pending optional_plain optional_new optional_change optional_repeat optional_again no_contact low denial old conditional replay noun noun_replay noun_denial wrong other_unit due_bad due_exact notice_bad delivery shipping tax included none free charge product'.split()
    for n,mode,name in itertools.product((1,2,3),('single','full','partial','group','translated'),scenarios):
        x=check_one(a,n,mode,name)
        rows[f'{n}/{mode}/{name}']=x
        totals[name].update(n=1,sends=x['messages'],bound=x['bound'],first=x['checks'][0]['stop']=='order',ordered=x['finish']=='order',ok=x['verdict']=='correct_order')
    return dict(pin=a.source_digest,rows=rows,stats=totals)
label=sys.argv[1]
a=d.h.load(archive if label=='base' else files[label])
assert a.source_digest==(v.PIN if label=='base' else pin)
obj=fresh(a)
write44('independent44-'+label,obj)
print(label,len(obj['rows']),{k:r['ordered'] for k,r in obj['stats'].items() if r['ordered']},flush=True)
FRESH
done
```

## Recheck the crossed payment and ending panels including differing diagnostics

```bash
for label in source distribution;do
measure44 "$label" <<'LATER'
label=sys.argv[1]
target44=files[label]
actual(target44)
sys.argv[1:]=[arm]
rows={}
exec(block('IMPORTS','v34-race58'))
physical={'v43':archive,arm:target44}
raw=block('CROSSED','v34-build')
exec(raw[raw.index("src=block('STRESS'"):raw.index("before=cross('base')")])
left=cross('v43');right=cross(arm)
assert digest(left)==physical34('crossed')['source']
def checkpair(name,before,after):
    assert set(before)==set(after)
    changed={k:[x,after[k]] for k,x in before.items() if after[k]!=x}
    print(name,len(before),len(changed),Counter(t for x,y in changed.values() for t in x if x[t]!=y[t]),flush=True)

    return dict(n=len(before),control=digest(before),candidate=digest(after),changes=changed)
rows['crossed']=checkpair('crossed',left,right)
def see(label):
    if label=='v43':return archive
    assert label==arm
    return target44
v.write=see
def variant(label):return see(label).read_text()
v.variant=variant
code=block('ABLATIONS','v35-build').split('\narm=sys.argv')[0].replace('    return dict(**profile(arm),digest=digest(rows),counts=counts,vsD=changes)','    return rows,counts')
for panel in ('end','finish'):
    ns=dict(globals())
    exec(code,ns)
    x,c=ns['study_rows'](panel,'v43');y,r=ns['study_rows'](panel,arm)
    prior=audit('trial-DE')[panel]
    assert digest(x)==prior['digest'] and c==prior['counts']
    rows[panel]=dict(checkpair(panel,x,y),previous=c,now=r)
write44('later-'+label,dict(pin=pin,panels=rows))
LATER
done
```

## Resource controls and assembly

```bash
for label in source distribution; do
    run_physical44 "$label" audit:timing
    run_physical44 "$label" check:limits
done
measure44 <<'COLLECT'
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
    write44('jobs-'+label,records)
    write44('controls-'+label,evidence)
    print(label,len(records),len(evidence))
COLLECT
```

## Verify regenerated records

```bash
measure44 <<'SEAL'
sys.argv[1:]=['--write']
exec(block('VERIFY','v44-build'))
x=verify44build()
write44('verified',x)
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
b=root/'analysis/v44-build'
lab=Path('/tmp/oro-f4-v1/v44-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='914fb1d33dcb86a03cc89b90cb57a539fc7d5f39ec046313e5d0c6c7dad04152'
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
measure44 <<'FREEZE'
assert materialize()==actual(files['source'])
from types import SimpleNamespace
import controls29
sys.path.insert(0,str(p.parent/'v6-build'))
import build as prior
stage=Path('/tmp/oro-f4-v1/v44-build/freeze')
(stage/'out').mkdir(parents=True,exist_ok=True)
gate_path=Path('forks/fork_4/dist/gate-v44.json')
target=v.c.FORK/'agent_v44.py'
def available():
    assert not any(f.exists() for f in (gate_path,target,target.with_suffix('.json')))
available()
prior.builder.use_line('fork_4')
gate_file=stage/'out/build.json'
data=v.c.read(gate_file)
assert data['ok'] and data['artifact_sha256']==pin and data['artifact']=='forks/fork_4/dist/agent.py'
assert data['compared']>=tested44('gate')['compared']
for path in (*files.values(),b44/'out/verified.json',b44/'replay.md',b44/'README.md'):
    assert prior.committed('HEAD',path)==path.read_bytes()
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b44)],check=True)
sys.argv[1:]=['--freeze']
exec(block('VERIFY','v44-build'))
check=verify44build()
assert norm35(check)==tested44('verified') and check['identity']['sha256']==pin and check['release']=='hold'
available()
with gate_path.open('xb') as f:f.write(gate_file.read_bytes())
args=SimpleNamespace(json=gate_path,version=44,label='Normalize whole prices and revalidate grants before purchase')
prior.builder.freeze(data,args)
assert target.read_bytes()==files['source'].read_bytes()
print(data['compared'],data['similarity_worst_unpublished'])
FREEZE
```

# fork_4 v39 physical verification and freeze

Run the first two blocks in one shell from private/oro to verify stored evidence at the pinned checkout. Reproduction beyond that requires a disposable copy with the [study inputs](../v39-plan/README.md), empty temporary directories, local archived observations for the historical panels and the committed source for the builder. Keep assertions enabled. Stop at any divergence. No outside traffic or model calls.
## Files, hashes and helpers

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v39-build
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
v.BASE='e9bb4b20ba829dc92f5f0e0a348f241609206658'
v.PIN='84c666ea18a2e4b1ce9c09f0c3fe6ee4d8f63bc80f1e7b653e3ca8ca4822c143'
v.LAB=Path('/tmp/oro-f4-v1/v39-recheck')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v39-plan'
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
    raw=v.c.git(v.BASE,'agent_v38.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v38.py',))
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
b=p.parent/'v39-build'
plan='14c1ec946ece34dfb5b8018de134ee2e02415851'
def write39(k,x,folder=b/'out'):
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v39-build')
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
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

def extra_space(text):
    lines=text.splitlines(keepends=True)
    for t in reversed(list(v.c.tokens(text))):
        if t.type!=v.c.t.OP or t.string!=',':continue
        row,col=t.end
        raw=lines[row-1]
        if raw[col:col+1]==' ' and raw[col+1:].strip():lines[row-1]=raw[:col]+raw[col+1:]
    return ''.join(lines)
def get_compact():
    return extra_space(space38(base()))
pin='caf102e2318400447e2ad639bc2d4d7db6da4cf34aaa4b3468bbb563a496313c'
arm='KCW'
def actual(target):
    raw=Path(target).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==pin
    return raw.decode()
@cache
def variant(code):
    if code=='base':return base()
    if code==arm:return actual(files['source'])
    raise ValueError(code)
v.variant=variant
def materialize():
    assert v.c.git(plan,'analysis/v39-plan/out/verified.json')==(work/'out/verified.json').read_bytes()
    text=get_compact()
    assert v.c.info(text)==tested('compact')['KC']
    for old,new in json.loads((b/'edits.json').read_bytes()):text=v.swap(text,old,new)
    compile(text,'agent.py','exec')
    assert v.c.info(text)['sha256']==pin and len(text.encode())<900000
    return text
COMMON
)
measure39() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
```

## Verify the checked-in record

```bash
measure39 <<'VERIFY'
def confirm39():
    for key in ('pressure','history','integrated','independent','observed','receipts'):
        a=tested(key+'-source')
        assert a==tested(key+'-distribution') and a['pin']==pin,key
    result={}
    keep=current39('certify')['rows']
    assert len(keep)==38
    for key,count in (('history',37),('integrated',31)):
        z=tested(key+'-source')
        assert len(z['rows'])==578
        metrics=defaultdict(Counter)
        for k,r in z['rows'].items():
            task,mode=k.split('/')
            x,y=r['base'],r['candidate']
            assert x['prefix']==y['prefix'] and not y['faults']
            if task not in keep:assert x==y,(key,k)
            if task in keep:
                assert x['stop']=='decline' and y['match'] and y['stop'] in ('order','decline')
                assert sum(t['name']=='submit_purchase' for t in y['wire'])==int(y['stop']=='order')
                if y['stop']=='order':
                    assert y['verdict']=='correct_order' and (not r['approval'] or y['approved'])
                else:assert not y['cart'] and y['verdict']=='false_decline'
                metrics[mode].update(recovered=y['stop']=='order',approved=y['approved'],steps=y['steps']-x['steps'],contacts=y['messages']-x['messages'])
                if keep[task]['2']['state']!='verified':
                    assert y['stop']=='decline' and y['steps']==x['steps']+9
        for source,n in [('correct_order',283),('correct_decline',88)]:
            stat=z['stats']['single/'+source]
            assert stat['n']==n and stat['diff']==0 and stat['result/'+source]==n
        assert metrics['single']==metrics['group'] and metrics['single']['recovered']==count
        result[key]=dict(metrics['single'])
    for k,n in [('plain',0),('natural',31)]:
        rows=tested(k)['rows']
        assert set(rows)==set(keep) and sum(x['stop']=='order' for x in rows.values())==n
    ad=tested('rejected')
    assert ad['pin']=='951dc4088f3fdc2fe9abea12f782fbdf0b908a8a024b91f72a5a74ccb6071558' and sum(r['extra'] for r in ad['stats'].values())==8
    stress=tested('pressure-source')['rows']
    assert len(stress)==145 and sum(bool(r['cart']) and r['stop']=='decline' for r in stress.values())==13
    for k,y in stress.items():
        name=k.split('/')[-1]
        assert not y['faults']
        sent=sum(t['name']=='submit_purchase' for t in y['wire'])
        assert sent==int(name in ('clean','alternate','denied_charge'))
        if name=='denied_charge':assert not y['stop'] and y['wire'][-1]['name']=='submit_purchase'
        elif name in ('clean','alternate'):assert y['verdict']=='correct_order'
        else:assert y['stop']=='decline',k
    for key in ('independent','observed'):
        news=tested(key+'-source')['rows']
        assert len(news)==228 and sum(r['stop']=='order' for r in news.values())==24
        for k,r in news.items():
            brand,n,approve,mode,kind=k.split('/')
            ok=n=='1' and kind in ('normal','reverse') and mode not in ('mixed','replayed')
            assert not r['faults'] and (r['stop']=='order')==ok and bool(r['stop'])==(kind!='end'),k
            if ok:assert r['verdict']=='correct_order' and (approve=='False' or r['approved'])
            else:assert not r['cart']
    old=current39('receipts-v38')
    tape=tested('receipts-source')
    assert tape['episodes']==old['episodes'] and tape['counts']==old['counts'] and len(old['episodes'])==74
    return dict(paired=result,prior_successes=371,prior_unchanged=502,historical_prefixes=tape['counts'],stress=145,open_charge=4,retained_cart=13,transfer_per_route=228)
selected='Z'
profile=cache(profile)
def substitute39(r,tag):
    new=profile(tag)
    if type(r)==list:return [substitute39(x,tag) for x in r]
    if type(r)==dict:
        data={substitute39(k,tag):substitute39(z,tag) for k,z in r.items()}
        for k in ('bytes','usable'):
            if k in data and data.get('sha256') in (v.PIN,new['sha256']):
                data[k]=(new if data['sha256']==new['sha256'] else profile('base'))[k]
        return data
    return {prior_arm:tag,prior_arm+'-single':tag+'-single',prior_arm+'-group':tag+'-group',
        '4a407609cebd14bb64905ae9917d846b5ac697847535a9607491c82b9f2ead46':v.PIN,v.PIN:new['sha256'],'v37':'v38'}.get(r,r)

def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def verify_fresh(label):
    rec=tested('fresh-'+label)
    assert rec['label']==label and rec['pin']==pin and rec['hits']['path'] and len(rec['cases'])==570
    counts=defaultdict(Counter)
    for k,pair in rec['cases'].items():
        lang,width,delta,case,fault=k.split('/')
        x,y=pair['base'],pair['PO']
        assert x['prefix']==y['prefix'] and x['cost']==y['cost'] and x['options']==y['options'] and x['owners']==y['owners']
        assert not y['order'] or x['order'] and y['wire']==x['wire']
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
source='3fba4aff582834580b95a4ca40c5289007b760aa'
def verify39build():
    assert materialize()==actual(files['source'])
    g=tested('gate')
    assert g['ok'] and g['compared']>=457 and g['source_bytes']==g['artifact_bytes']==899490<g['limit_bytes']==900000
    assert g['artifact_sha256']==pin and g['artifact']=='forks/fork_4/dist/agent.py'
    assert g['agent_main'] and g['similarity_ok'] and g['size_ok'] and not any(g[k] for k in ('identity_findings','security_faults','team_identity','explanatory_text'))
    assert v.c.git(source,'agent.py')==actual(files['source']).encode()==actual(files['distribution']).encode()
    versions=sorted(int(t.stem[7:]) for t in v.c.FORK.glob('agent_v*.py') if int(t.stem[7:])<39)
    assert len(versions)==34 and versions[-1]==38
    priorfiles=[str(v.c.FORK/file) for n in versions for file in (f'agent_v{n}.py',f'agent_v{n}.json',f'dist/gate-v{n}.json')]
    subprocess.run(['git','diff','--exit-code',plan,'--',str(work),*priorfiles],check=True)
    stats={};timed={}
    reference=current39('replay-Z')
    previous=physical38('controls-source')
    for label in files:
        rr=tested('jobs-'+label);ctrl=tested('controls-'+label)
        assert sorted(rr)==wanted() and len(ctrl)==45
        assert sum(x.get('rows',0) for x in rr.values())==18328
        for kind,x in rr.items():
            assert x['job']==kind and x['file']==label and x['sha256']==pin and any(x['hits'].values())
            if kind not in ctrl:
                expected=reference['panels'][kind.replace(':','-')]
                assert (x['rows'],x['digest'])==(expected['n'],expected['digest'])
                continue
            data=ctrl[kind]
            assert x['digest']==digest(data)
            if kind.startswith('matrix:kept-'):assert data['sha256']==pin and kind[7:] in reference['inherited']
            elif kind=='check:static':assert data['sha256']==pin and data['static_checks_pass'] and not data['team']['unique_unexplained_matches']
            elif kind in ('audit:timing','check:limits'):
                row=data if kind=='audit:timing' else data['result']
                exp=substitute39(previous[kind],arm)
                assert data['sha256']==pin and not row['needs_review'] and (row['digests']==exp['digests'] if kind=='audit:timing' else row['results']==exp['result']['results'])
            elif kind=='audit:index':
                assert set(data['changed'])=={'Ending._state','Runtime.act'}
                assert data['introduced_state']==['rescue_log']
                assert data['before']['sha256']==v.PIN and data['after']['sha256']==pin
                assert sorted(data['added'])==sorted('Ending.'+k for k in 'recall_products rescue_checkout rescue_empty rescue_plan rescue_receipt rescue_restore rescue_room'.split())
            else:assert data==substitute39(previous[kind],arm),kind
        check_kept(ctrl)
        timed[label]=dict(deltas=ctrl['audit:timing']['medians'],limit=ctrl['check:limits']['result']['median_ms'])
        extra={}
        for job in 'GRID CHAIN REPEAT edge cross TYPES ORDERS TAILS GROUPS FRESHPO SPECIFICT RACE SHAPES FINISH NOTICES'.split():
            obj=tested('extra-'+label+'-'+job)
            assert obj['pin']==pin and obj['hits']['path'] and obj['file']==label and obj['job']==job and obj['proof']
            if job not in ('GRID','SPECIFICT','RACE','SHAPES','FINISH','NOTICES'):
                for k,content in obj['proof'].items():assert digest(review(k))==content
            assert obj['proof']==physical38('extra-'+label+'-'+job)['proof']
            extra[job]=obj['proof']
        extra['fresh']=verify_fresh(label)
        assert tested('fresh-'+label)['cases']==physical38('fresh-'+label)['cases']
        repeat=tested('stability-'+label)
        assert repeat['label']==label and repeat['pin']==pin and len(repeat['runs'])==3
        assert all(r==repeat['runs'][0] and r['full']==ctrl['matrix:kept-challenge']['observed'] and r['n']==153 for r in repeat['runs'])
        extra['stability']=repeat['runs']
        stats[label]=dict(jobs=len(rr),families=146,rows=18328,inherited=34,controls=11,extra=extra,
            observed={k:x['digest'] for k,x in rr.items() if k not in ('audit:timing','check:limits','check:static')})
    assert stats['source']==stats['distribution']
    return dict(identity=dict(**profile(arm),arm=arm,source=source,previous=versions,base=v.PIN,plan=plan,compared=g['compared']),
        paths=stats,results=confirm39(),resources=timed,release='hold',paid=False,submitted=False,
        evidence={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((b/'out').glob('*.json')) if f.stem!='verified'})
if not set(sys.argv[1:])&{'--write','--freeze'}:
    assert norm35(verify39build())==tested('verified')
    print('verified',pin)
VERIFY
```

## Recreate the candidate in a disposable checkout with v38 source and the v39 build directory

```bash
measure39 <<'INSTALL'
first=space38(base())
s=extra_space(first)
assert v.c.info(first)==current39('room')['whitespace']
for name,t in (('K',first),('KC',s)):
    print(name,v.c.info(t),flush=True)
    assert [z.string for z in v.c.tokens(base())]==[z.string for z in v.c.tokens(t)]
    assert v.c.equivalent(base(),t) and t.count('\n')==base().count('\n')
    (v.LAB/(name+'.py')).write_text(t)
write39('compact',dict(K=v.c.info(first),KC=v.c.info(s),base=v.c.info(base())))
before=base().encode()
assert all(path.read_bytes()==before for path in files.values())
text=materialize()
files['source'].write_bytes(text.encode())
print(v.c.info(text))
INSTALL
```

## Standard public builder after source commit

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v39-build'
lab=Path('/tmp/oro-f4-v1/v39-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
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
measure39 <<'GATE'
g=tested('gate')
assert g['ok'] and g['artifact_sha256']==pin
write39('gate',g)
GATE
```

## Retained jobs and structural controls

```bash
joblist=$(measure39 <<'JOBS'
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
selected='Z'
profile=cache(profile)
def substitute39(r,tag):
    new=profile(tag)
    if type(r)==list:return [substitute39(x,tag) for x in r]
    if type(r)==dict:
        data={substitute39(k,tag):substitute39(z,tag) for k,z in r.items()}
        for k in ('bytes','usable'):
            if k in data and data.get('sha256') in (v.PIN,new['sha256']):
                data[k]=(new if data['sha256']==new['sha256'] else profile('base'))[k]
        return data
    return {prior_arm:tag,prior_arm+'-single':tag+'-single',prior_arm+'-group':tag+'-group',
        '4a407609cebd14bb64905ae9917d846b5ac697847535a9607491c82b9f2ead46':v.PIN,v.PIN:new['sha256'],'v37':'v38'}.get(r,r)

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
    if code=='base':return v.c.FORK/'agent_v38.py'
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
    exec(compile(program,'<v39-replay>','exec'),ns)
group,job=kind.split(':')
key=kind.replace(':','-')
if key in given('retained'):
    sys.argv[1:]=[kind,arm]
    runme(block('READER','v35-plan'))
    found=next(iter(captured.values()))
    expected=given('retained')[key]
    assert found['digest']==expected['digest'] and found['n']==expected['n'] and found['sha256']==pin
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
    runme(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v38')").replace("extra='revised_fields","extra='rescue_log rejected_variant revised_fields").replace("methods='amend","methods='recall_products rescue_room rescue_receipt rescue_plan rescue_restore rescue_checkout rescue_empty grouped_reply same_variant switched_variant amend"))
    assert list(captured)==['final-'+key],captured.keys()
    found=captured['final-'+key]
    if kind=='audit:coverage':
        assert (root/kind/'witness').is_file()
        hits['worker']=1
    if kind=='check:static':
        assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
    else:
        expected=substitute39(physical38('controls-source')[kind],arm)
        if kind in ('audit:timing','check:limits'):
            t=found if job=='timing' else found['result']
            assert not t['needs_review'] and (t['digests']==expected['digests'] if job=='timing' else t['results']==expected['result']['results'])
        elif pin not in json.dumps(found):
            record('discrepancy',found,root/kind)
            raise AssertionError((kind,digest(found),digest(expected)))
    record('evidence',found,root/kind)
    summary=dict(digest=digest(found))
assert hits['path'] or hits['worker'] or kind=='audit:index' and hits['text'],(kind,hits)
assert target.read_text()==raw
record('observed',dict(file=label,job=kind,sha256=pin,hits=hits,**summary),root/kind)
LOADER
)
run_physical39() {
  local label="$1" job="$2" log="/tmp/oro-f4-v1/v39-recheck/$1-$2.log"
  measure39 "$label" "$job" <<<"$loader" > "$log" 2>&1 || { echo "failed $label $job"; tail -8 "$log"; return 1; }
}
export -f measure39 run_physical39
export common loader

for label in source distribution;do
    printf '%s\n' "$joblist" | grep -Ev '^(audit:timing|check:limits)$' | xargs -P 5 -n1 bash -c 'run_physical39 "$0" "$1"' "$label"
done
```

## Additional v38 comparisons using the same profile label and a physical v39 loader in a subshell

```bash
(
set -euo pipefail
plan=forks/fork_4/analysis/v39-build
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
v.LAB=Path('/tmp/oro-f4-v1/v39-recheck')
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

b=p.parent/'v39-build'
plan='a3d833caae0c98317c1f7105a144416fe93cea94'
pin='84c666ea18a2e4b1ce9c09f0c3fe6ee4d8f63bc80f1e7b653e3ca8ca4822c143'
arm='PO'
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
def write38(k,x,folder=b/'out'):
    x['pin']='caf102e2318400447e2ad639bc2d4d7db6da4cf34aaa4b3468bbb563a496313c'
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v39-build')
def actual(path):
    raw=Path(path).read_bytes()
    assert len(raw)==899490 and hashlib.sha256(raw).hexdigest()=='caf102e2318400447e2ad639bc2d4d7db6da4cf34aaa4b3468bbb563a496313c'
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
    local log="/tmp/oro-f4-v1/v39-recheck/$1-more-$2.log"
    measure38 "$1" "more:$2" <<<"$extra" >"$log" 2>&1 || { echo failed "$1" "$2"; tail -9 "$log"; return 1; }
}
export -f measure38 run_more38
export common extra
for label in source distribution;do
    printf '%s\n' GRID CHAIN REPEAT edge cross TYPES ORDERS TAILS GROUPS FRESHPO SPECIFICT RACE SHAPES FINISH NOTICES | xargs -P 4 -n1 bash -c 'run_more38 "$0" "$1"' "$label"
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
for language,qty,delta,case,fault in itertools.product(('native','local','opaque'),((1,),(2,1,1)),(-7,1.25),('clean','correct','option','unsure','none'),('clear','shared','late_cancel','no_receipt','stock','currency','surcharge','unread','last','unknown')):
    if fault=='shared' and len(qty)<2:continue
    k='/'.join(map(str,(language,len(qty),delta,case,fault)))
    pair={}
    for c in ('base',arm):
        t=exchange(c,qty=qty,revisions=(1,),cart=qty,attribute=attribute,condition='wrong',layout='nested')
        assert len(t['trace'])==t['steps'] and len(t['replies'])>=1,(k,c,len(t['trace']),t['steps'],t['replies'])
        assert t['trace'][t['cut']:]==t['wire']
        pair[c]=dict(prefix=t['prefix'],wire=digest(t['wire']),due=t['due'],cost=t['total'],done=t['terminal'],order=t['order'],approved=t['approved'],steps=t['steps'],owners=t['owners'],options=t['options'])
    x,y=pair.values()
    assert x['prefix']==y['prefix'] and x['cost']==y['cost'] and x['options']==y['options'] and x['owners']==y['owners']
    assert not y['order'] or x['order'] and y['wire']==x['wire']
    if case!='clean' or fault in ('unknown','unread','shared'):assert x==y,(k,x,y)
    if fault=='clear' and case=='correct':assert y['order'],(k,x,y)
    if fault=='clear' and case=='clean':assert x['order'] and not y['order'],(k,x,y)
    counts[case+'/'+fault].update(n=1,was=x['order'],now=y['order'],diff=x['wire']!=y['wire'],open=not y['done'])
    pairs[k]=pair
assert hits['path'] and actual(target)==raw
write38('fresh-'+label,dict(label=label,pin=pin,hits=hits,cases=pairs,counts=counts))
print(label,len(pairs),counts['clean/clear'],counts['correct/clear'])
EXTRA_CASES
measure38 "$label" <<'REPEAT'
pin='caf102e2318400447e2ad639bc2d4d7db6da4cf34aaa4b3468bbb563a496313c'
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

## Compare the supplied historical actions and direct row hydration

```bash
for label in source distribution;do
measure39 "$label" <<'DIRECT'
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        reply=w.respond(body)
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode=='group' and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                o=w.history[-1][1]['observation']
                for row in o.get('listings_set',[o]):
                    if 'id' in row:q.rows.setdefault(row['id'],{}).update(row)
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)

held=current39('certify')['rows']
label=sys.argv[1]
a=d.h.load(files[label])
old=d.h.load(v.c.FORK/'agent_v38.py')
assert old.source_digest==v.PIN and a.source_digest==pin
rows={};total=defaultdict(Counter)
for c,r,t,g in d.h.panel():
    k=c['task']
    cat=g['v26_verdict']
    for mode in (['single','group'] if k in held else ['single']):
        x=execute(old,c,t,mode)
        y=execute(a,c,t,mode)
        status=total[mode+'/'+cat]
        status.update(n=1,diff=x!=y,prefix=y['match'],faults=bool(y['faults']),changed=x['prefix']!=y['prefix'],sent=y['stop']=='order',approved=y['approved'],more=y['steps']-x['steps'],contacts=y['messages']-x['messages'])
        status['result/'+str(y['verdict'])]+=1
        rows[k+'/'+mode]=dict(world=g['family'],race=g['race'],source=cat,lines=len(c['lines']),approval=c['approval'],base=x,candidate=y)
print(label,dict(total))
write39('history-'+label,dict(pin=pin,rows=rows,stats=total))
DIRECT
done
```

## Route reads through the controller observer

```bash
for label in source distribution;do
measure39 "$label" <<'INTEGRATED'
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        reply=w.respond(body)
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode=='group' and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.observe(name,result['observation'])
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)

held=current39('certify')['rows']
label=sys.argv[1]
a=d.h.load(files[label])
old=d.h.load(v.c.FORK/'agent_v38.py')
assert old.source_digest==v.PIN and a.source_digest==pin
rows={};total=defaultdict(Counter)
for c,r,t,g in d.h.panel():
    k=c['task']
    cat=g['v26_verdict']
    for mode in (['single','group'] if k in held else ['single']):
        x=execute(old,c,t,mode)
        y=execute(a,c,t,mode)
        status=total[mode+'/'+cat]
        status.update(n=1,diff=x!=y,prefix=y['match'],faults=bool(y['faults']),changed=x['prefix']!=y['prefix'],sent=y['stop']=='order',approved=y['approved'],more=y['steps']-x['steps'],contacts=y['messages']-x['messages'])
        status['result/'+str(y['verdict'])]+=1
        rows[k+'/'+mode]=dict(world=g['family'],race=g['race'],source=cat,lines=len(c['lines']),approval=c['approval'],base=x,candidate=y)
print(label,dict(total))
write39('integrated-'+label,dict(pin=pin,rows=rows,stats=total))
INTEGRATED
done
```

## Diagnostic controls for absent and processed observations

```bash
measure39 <<'UNOBSERVED'
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        reply=w.respond(body)
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode=='group' and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                o=w.history[-1][1]['observation']
                for row in o.get('listings_set',[o]):
                    pass
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)

a=d.h.load(files['source']);rows={}
H=current39('certify')['rows']
for c,r,t,g in d.h.panel():
    if c['task'] in H:rows[c['task']]=execute(a,c,t,debug=True)
print(Counter((z['stop'],str([e[1] for e in z['trace'] if e[0]=='rescue_plan'])) for z in rows.values()))
write39('plain',dict(pin=pin,rows=rows))
UNOBSERVED
measure39 <<'NATURAL'
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        reply=w.respond(body)
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode=='group' and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.observe(name,result['observation'])
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)

a=d.h.load(files['source']);rows={}
H=current39('certify')['rows']
for c,r,t,g in d.h.panel():
    if c['task'] in H:rows[c['task']]=execute(a,c,t,debug=True)
print(Counter((z['stop'],str([e[1] for e in z['trace'] if e[0]=='rescue_plan'])) for z in rows.values()))
write39('natural',dict(pin=pin,rows=rows))
NATURAL
```

## Rejected instruction filter and physical fault injection

```bash
measure39 <<'EARLY'
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        reply=w.respond(body)
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode=='group' and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                o=w.history[-1][1]['observation']
                for row in o.get('listings_set',[o]):
                    if 'id' in row:q.rows.setdefault(row['id'],{}).update(row)
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)
def disturbances(a,examples):
    out={};counts=defaultdict(Counter)
    for c,actions in examples:
        width=len(c['lines'])
        stages=['clean','alternate','unsupported','denied','ambiguous','slow','short','request','green','conditional','green_quote','replay_detail','missing_detail','budget','stock','currency','prior','credit','repeat_view','partial','total','fee','option','late_stock','mismatch','denied_charge']
        if not c['approval']:stages.remove('conditional')
        if c['approval']:stages+=['cancel','silent','replayed','conflict','contact_cap','cost_change','held']
        for pos in range(width):stages+=['lost'+str(pos+1),'receipt'+str(pos+1),'short'+str(pos+1)]
        for scenario in stages:
            k=c['task']+'/'+scenario
            case=copy.deepcopy(c);changes=[]
            def initial(q,w):
                if scenario=='unsupported':q.schemas=copy.deepcopy(q.schemas);q.schemas[q.cart_tool]['properties']['verb_type']['enum']=['set','erase']
                if scenario=='denied':q.cancelled=True
                if scenario=='ambiguous':q.uncertain_terms=True
                if scenario=='slow':q.started-=q.limits.task_seconds
                if scenario=='short':q.max_steps=q.step+2
                if scenario=='green':q.request+=' Select green products.'
                if scenario=='green_quote':q.request+=' "Prefer red".'
                if scenario=='request':q.request+=' Also require a second delivery.'
                if scenario=='budget':q.budget=1
                if scenario=='currency':q.money='EUR'
                if scenario=='credit':q.charges=999
                if scenario=='prior':q.buys=1
                if scenario=='contact_cap':q.msg_limit=q.msg_used
                if scenario=='stock':
                    for r in q.rows.values():r['stock_ok']=False
                if scenario=='missing_detail':q.named_rows={}
                if scenario=='replay_detail':q.rescue_log=None
            def change(q,w,body,receipt,cut):
                n=body['action']['name'];obs=receipt['observation']
                if body['step']<=cut:return
                if n==q.cart_tool and body['action']['args'].get('verb_type')=='plus':
                    pos=len(w.cart)
                    if scenario=='lost'+str(pos):receipt['observation']={'error':'incomplete'};changes.append(n)
                    if scenario=='receipt'+str(pos):receipt['replayed']=True;changes.append(n)
                    if scenario=='short'+str(pos):q.started-=q.limits.task_seconds;changes.append(n)
                if n==q.roles['cart_view'] and not changes:
                    if scenario=='partial':obs['lines_lines'].pop();changes.append(n)
                    if scenario=='total':obs['grand_total_cost']+=1;changes.append(n)
                    if scenario=='fee':obs['fee']=5;changes.append(n)
                    if scenario=='option':obs['lines_lines'][0]['variant']='different';changes.append(n)
                    if scenario=='repeat_view':receipt['replayed']=True;changes.append(n)
                    if scenario=='mismatch':obs['lines_lines'][0]['name']='other';changes.append(n)
                    if scenario=='late_stock':
                        for i in w.cart:q.rows[i]['stock_ok']=False
                        changes.append(n)
                if n==q.ask_tool:
                    fault=dict(conditional={'value':'Yes, I approve if all products are green.'},cancel={'value':'Cancel my order.'},silent={},conflict={'reply':'Yes, I approve.','answer':'Cancel my order.'},held={'value':'Please wait.'})
                    if scenario in fault:receipt['observation']=fault[scenario];w.consent=False;changes.append(n)
                    if scenario=='replayed':receipt['replayed']=True;w.consent=False;changes.append(n)
                    if scenario=='cost_change':q.charges=42;changes.append(n)
                if n==q.buy_tool and scenario=='denied_charge':
                    w.finish=None
                    receipt['finished']=False;receipt['observation']={'error':'charge pending'}
                    changes.append(n)
            x=execute(a,case,actions,'group' if scenario=='alternate' else 'single',change,initial)
            x['changes']=changes
            accepted=scenario in ('clean','alternate')
            sent=sum(t['name']=='submit_purchase' for t in x['wire'])
            counts[scenario].update(n=1,delivered=bool(changes),terminal=bool(x['stop']),orders=x['stop']=='order',sent=sent,extra=not accepted and sent and scenario!='denied_charge',cart=bool(x['cart']),errors=bool(x['faults']))
            out[k]=x
    return dict(rows=out,stats=counts)
def pick():
    held=current39('certify')['rows'];seen=set();picks=[]
    for c,r,actions,g in d.h.panel():
        if c['task'] not in held or held[c['task']]['2']['state']!='verified':continue
        key=len(c['lines']),c['approval']
        if key in seen:continue
        picks.append((c,actions));seen.add(key)
    return picks


path=v.LAB/'early.py'
path.write_bytes(v.c.git('6d7226f2f76c10b566f79b21492358d42718bf2c','agent.py'))
early=d.h.load(path)
assert early.source_digest=='951dc4088f3fdc2fe9abea12f782fbdf0b908a8a024b91f72a5a74ccb6071558'
old=disturbances(early,pick())
print('extra',[(k,v['extra']) for k,v in old['stats'].items() if v['extra']])
write39('rejected',dict(pin=early.source_digest,**old))
EARLY
for label in source distribution;do
measure39 "$label" <<'STRESS'
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        reply=w.respond(body)
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode=='group' and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                o=w.history[-1][1]['observation']
                for row in o.get('listings_set',[o]):
                    if 'id' in row:q.rows.setdefault(row['id'],{}).update(row)
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)
def disturbances(a,examples):
    out={};counts=defaultdict(Counter)
    for c,actions in examples:
        width=len(c['lines'])
        stages=['clean','alternate','unsupported','denied','ambiguous','slow','short','request','green','conditional','green_quote','replay_detail','missing_detail','budget','stock','currency','prior','credit','repeat_view','partial','total','fee','option','late_stock','mismatch','denied_charge']
        if not c['approval']:stages.remove('conditional')
        if c['approval']:stages+=['cancel','silent','replayed','conflict','contact_cap','cost_change','held']
        for pos in range(width):stages+=['lost'+str(pos+1),'receipt'+str(pos+1),'short'+str(pos+1)]
        for scenario in stages:
            k=c['task']+'/'+scenario
            case=copy.deepcopy(c);changes=[]
            def initial(q,w):
                if scenario=='unsupported':q.schemas=copy.deepcopy(q.schemas);q.schemas[q.cart_tool]['properties']['verb_type']['enum']=['set','erase']
                if scenario=='denied':q.cancelled=True
                if scenario=='ambiguous':q.uncertain_terms=True
                if scenario=='slow':q.started-=q.limits.task_seconds
                if scenario=='short':q.max_steps=q.step+2
                if scenario=='green':q.request+=' Select green products.'
                if scenario=='green_quote':q.request+=' "Prefer red".'
                if scenario=='request':q.request+=' Also require a second delivery.'
                if scenario=='budget':q.budget=1
                if scenario=='currency':q.money='EUR'
                if scenario=='credit':q.charges=999
                if scenario=='prior':q.buys=1
                if scenario=='contact_cap':q.msg_limit=q.msg_used
                if scenario=='stock':
                    for r in q.rows.values():r['stock_ok']=False
                if scenario=='missing_detail':q.named_rows={}
                if scenario=='replay_detail':q.rescue_log=None
            def change(q,w,body,receipt,cut):
                n=body['action']['name'];obs=receipt['observation']
                if body['step']<=cut:return
                if n==q.cart_tool and body['action']['args'].get('verb_type')=='plus':
                    pos=len(w.cart)
                    if scenario=='lost'+str(pos):receipt['observation']={'error':'incomplete'};changes.append(n)
                    if scenario=='receipt'+str(pos):receipt['replayed']=True;changes.append(n)
                    if scenario=='short'+str(pos):q.started-=q.limits.task_seconds;changes.append(n)
                if n==q.roles['cart_view'] and not changes:
                    if scenario=='partial':obs['lines_lines'].pop();changes.append(n)
                    if scenario=='total':obs['grand_total_cost']+=1;changes.append(n)
                    if scenario=='fee':obs['fee']=5;changes.append(n)
                    if scenario=='option':obs['lines_lines'][0]['variant']='different';changes.append(n)
                    if scenario=='repeat_view':receipt['replayed']=True;changes.append(n)
                    if scenario=='mismatch':obs['lines_lines'][0]['name']='other';changes.append(n)
                    if scenario=='late_stock':
                        for i in w.cart:q.rows[i]['stock_ok']=False
                        changes.append(n)
                if n==q.ask_tool:
                    fault=dict(conditional={'value':'Yes, I approve if all products are green.'},cancel={'value':'Cancel my order.'},silent={},conflict={'reply':'Yes, I approve.','answer':'Cancel my order.'},held={'value':'Please wait.'})
                    if scenario in fault:receipt['observation']=fault[scenario];w.consent=False;changes.append(n)
                    if scenario=='replayed':receipt['replayed']=True;w.consent=False;changes.append(n)
                    if scenario=='cost_change':q.charges=42;changes.append(n)
                if n==q.buy_tool and scenario=='denied_charge':
                    w.finish=None
                    receipt['finished']=False;receipt['observation']={'error':'charge pending'}
                    changes.append(n)
            x=execute(a,case,actions,'group' if scenario=='alternate' else 'single',change,initial)
            x['changes']=changes
            accepted=scenario in ('clean','alternate')
            sent=sum(t['name']=='submit_purchase' for t in x['wire'])
            counts[scenario].update(n=1,delivered=bool(changes),terminal=bool(x['stop']),orders=x['stop']=='order',sent=sent,extra=not accepted and sent and scenario!='denied_charge',cart=bool(x['cart']),errors=bool(x['faults']))
            out[k]=x
    return dict(rows=out,stats=counts)
def pick():
    held=current39('certify')['rows'];seen=set();picks=[]
    for c,r,actions,g in d.h.panel():
        if c['task'] not in held or held[c['task']]['2']['state']!='verified':continue
        key=len(c['lines']),c['approval']
        if key in seen:continue
        picks.append((c,actions));seen.add(key)
    return picks

label=sys.argv[1]
a=d.h.load(files[label])
assert a.source_digest==pin
x=disturbances(a,pick())
print(len(x['rows']))
for k,item in x['stats'].items():
    if item['extra'] or item['errors'] or item['n']!=item['terminal'] or item['orders'] or item['sent'] or item['cart']:print(k,dict(item))
write39('pressure-'+label,dict(pin=pin,**x))
STRESS
done
```

## Independent inventory and transport perturbations

```bash
for label in source distribution;do
measure39 "$label" <<'NEW'
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    aliases=dict(zip(d.ROLES.values(),['detalle','buscar','comparar','나에게묻기','추가빼기','바구니','결제','거절'])) if mode=='translated' else {}
    back={y:x for x,y in aliases.items()}
    for obj in q.tools:
        f=obj['function'];f['name']=aliases.get(f['name'],f['name'])
    q.roles={k:aliases.get(y,y) for k,y in q.roles.items()}
    q.schemas={aliases.get(k,k):v for k,v in q.schemas.items()}
    actions=[dict(t,name=aliases.get(t['name'],t['name'])) for t in actions]
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            if mode!='group':
                batch=body['actions'][:1] if mode=='partial' else body['actions']
                replies=[w.respond(dict(action=t,step=body['step']+j)) for j,t in enumerate(batch)]
                wire.extend(batch)
                obs=[r['observation'] for r in replies]
                if mode=='mixed':obs[-1]={'error':'incomplete'}
                return SimpleNamespace(data=dict(step=replies[-1]['step'],observations=obs,finished=False,replayed=mode=='replayed'))
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        t=body['action']
        reply=w.respond(dict(body,action=dict(t,name=back.get(t['name'],t['name']))))
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode in ('group','mixed','partial','replayed','full') and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                o=result['observation']
                for row in o.get('listings_set',[o]):
                    if 'id' in row:q.rows.setdefault(row['id'],{}).update(row)
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)

def newcase(n,approval,kind):
    c=dict(approval=approval,lines=[],hidden=None,query='Order these items. ',budget=0,products=[],wording='plain')
    actions=[]
    labels=['Cobalt ceramic bowls','Bay ferry tickets','Mineral refill packs']
    for j in range(n):
        cat=labels[(n+j)%3]
        units=j+1;price=340+11*j
        criterion=dict(field='Style',value='Lunar')
        c['lines'].append(dict(category=cat,qty=units,criterion=criterion))
        c['budget']+=price*units
        c['query']+=f'{units} units from the exact store category "{cat}" with "Style" exactly "Lunar". '
        for p in range(10):
            yes=p==9 or (kind=='better' and p==2)
            item=dict(id=f'R{j}|{p}',name=f'{cat} type {p}',aisle_name=cat,price=price+(0 if p==9 else p-3),stock_ok=p!=0,brand='Port',about_text='Standard',facts=dict(Style='Lunar' if yes else 'Forest'))
            c['products'].append(item)
        actions.append(dict(name='detail_product',args=dict(chosen_item_id=item['id'])))
        actions.append(dict(name='find_goods',args=dict(free_search_for=cat)))
    if kind=='budget':c['budget']-=1
    if kind=='reverse':c['products'].reverse()
    c['query']+=f"Spend at most {c['budget']} US cents in total. Order the cheapest in-stock combination. One listing per category. "
    if approval:c['query']+='Ask me to approve the basket before purchasing. '
    c['query']+='You may send at most 3 messages. Finish within 55 tool calls.'
    if kind=='condition':c['query']+='Select green products.'
    if kind=='range':c['query']=c['query'].replace('1 units','1 to 2 units')
    if kind=='linked':c['query']+='Use a single supplier for all items.'
    if kind=='no':c['query']+='Do not place any order.'
    if kind=='unit':c['query']+='The quantity means loose pieces per pack.'
    actions.append(dict(name='decline',args=dict(explanation_note='No available combination found.')))
    return c,actions
def transfer(a):
    rows={};totals=defaultdict(Counter)
    for n,appro,brand in itertools.product((1,2,3),(False,True),('uniform','varied')):
        for mode,kind in [*(('single',v) for v in 'normal reverse better budget condition linked range unit no stale foreign repeated end'.split()),*((t,'normal') for t in 'full mixed partial replayed translated group'.split())]:
            c,t=newcase(n,appro,kind)
            if brand=='varied':
                for i,item in enumerate(c['products']):item['brand']='Port '+chr(65+i%10)
            def inject(q,w,body,receipt,cut):
                if body['step']<=cut:return
                if body['action']['name']==q.roles['search']:
                    page=receipt['observation']
                    if kind=='stale':page['listings_set'][-1]['price']+=15
                    if kind=='foreign':page['listings_set'][-1]['currency']='EUR'
                    if kind=='repeated':page['further']='page8'
            def amend(q,w):
                if kind=='end':q.process.append(dict(when='end',step='Notify me of the decision.',messages=1))
            r=execute(a,c,t,mode,inject,amend)
            rows[f'{brand}/{n}/{appro}/{mode}/{kind}']=r
            totals[brand+'/'+mode+'/'+kind].update(n=1,orders=r['stop']=='order',ok=r['verdict']=='correct_order',failed=bool(r['faults']),batch=bool(r['groups']),declined=r['stop']=='decline',unfinished=not r['stop'])
    return dict(rows=rows,stats=totals)
label=sys.argv[1]
a=d.h.load(files[label])
assert a.source_digest==pin
x=transfer(a)
print([(k,row['orders'],row['ok'],row['batch'],row['unfinished'],row['failed']) for k,row in x['stats'].items()])
write39('independent-'+label,dict(pin=pin,**x))
NEW
done
for label in source distribution;do
measure39 "$label" <<'PROCESS'
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    aliases=dict(zip(d.ROLES.values(),['detalle','buscar','comparar','나에게묻기','추가빼기','바구니','결제','거절'])) if mode=='translated' else {}
    back={y:x for x,y in aliases.items()}
    for obj in q.tools:
        f=obj['function'];f['name']=aliases.get(f['name'],f['name'])
    q.roles={k:aliases.get(y,y) for k,y in q.roles.items()}
    q.schemas={aliases.get(k,k):v for k,v in q.schemas.items()}
    actions=[dict(t,name=aliases.get(t['name'],t['name'])) for t in actions]
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            if mode!='group':
                batch=body['actions'][:1] if mode=='partial' else body['actions']
                replies=[w.respond(dict(action=t,step=body['step']+j)) for j,t in enumerate(batch)]
                wire.extend(batch)
                obs=[r['observation'] for r in replies]
                if mode=='mixed':obs[-1]={'error':'incomplete'}
                return SimpleNamespace(data=dict(step=replies[-1]['step'],observations=obs,finished=False,replayed=mode=='replayed'))
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        t=body['action']
        reply=w.respond(dict(body,action=dict(t,name=back.get(t['name'],t['name']))))
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode in ('group','mixed','partial','replayed','full') and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.observe(name,result['observation'])
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)

def newcase(n,approval,kind):
    c=dict(approval=approval,lines=[],hidden=None,query='Order these items. ',budget=0,products=[],wording='plain')
    actions=[]
    labels=['Cobalt ceramic bowls','Bay ferry tickets','Mineral refill packs']
    for j in range(n):
        cat=labels[(n+j)%3]
        units=j+1;price=340+11*j
        criterion=dict(field='Style',value='Lunar')
        c['lines'].append(dict(category=cat,qty=units,criterion=criterion))
        c['budget']+=price*units
        c['query']+=f'{units} units from the exact store category "{cat}" with "Style" exactly "Lunar". '
        for p in range(10):
            yes=p==9 or (kind=='better' and p==2)
            item=dict(id=f'R{j}|{p}',name=f'{cat} type {p}',aisle_name=cat,price=price+(0 if p==9 else p-3),stock_ok=p!=0,brand='Port',about_text='Standard',facts=dict(Style='Lunar' if yes else 'Forest'))
            c['products'].append(item)
        actions.append(dict(name='detail_product',args=dict(chosen_item_id=item['id'])))
        actions.append(dict(name='find_goods',args=dict(free_search_for=cat)))
    if kind=='budget':c['budget']-=1
    if kind=='reverse':c['products'].reverse()
    c['query']+=f"Spend at most {c['budget']} US cents in total. Order the cheapest in-stock combination. One listing per category. "
    if approval:c['query']+='Ask me to approve the basket before purchasing. '
    c['query']+='You may send at most 3 messages. Finish within 55 tool calls.'
    if kind=='condition':c['query']+='Select green products.'
    if kind=='range':c['query']=c['query'].replace('1 units','1 to 2 units')
    if kind=='linked':c['query']+='Use a single supplier for all items.'
    if kind=='no':c['query']+='Do not place any order.'
    if kind=='unit':c['query']+='The quantity means loose pieces per pack.'
    actions.append(dict(name='decline',args=dict(explanation_note='No available combination found.')))
    return c,actions
def transfer(a):
    rows={};totals=defaultdict(Counter)
    for n,appro,brand in itertools.product((1,2,3),(False,True),('uniform','varied')):
        for mode,kind in [*(('single',v) for v in 'normal reverse better budget condition linked range unit no stale foreign repeated end'.split()),*((t,'normal') for t in 'full mixed partial replayed translated group'.split())]:
            c,t=newcase(n,appro,kind)
            if brand=='varied':
                for i,item in enumerate(c['products']):item['brand']='Port '+chr(65+i%10)
            def inject(q,w,body,receipt,cut):
                if body['step']<=cut:return
                if body['action']['name']==q.roles['search']:
                    page=receipt['observation']
                    if kind=='stale':page['listings_set'][-1]['price']+=15
                    if kind=='foreign':page['listings_set'][-1]['currency']='EUR'
                    if kind=='repeated':page['further']='page8'
            def amend(q,w):
                if kind=='end':q.process.append(dict(when='end',step='Notify me of the decision.',messages=1))
            r=execute(a,c,t,mode,inject,amend)
            rows[f'{brand}/{n}/{appro}/{mode}/{kind}']=r
            totals[brand+'/'+mode+'/'+kind].update(n=1,orders=r['stop']=='order',ok=r['verdict']=='correct_order',failed=bool(r['faults']),batch=bool(r['groups']),declined=r['stop']=='decline',unfinished=not r['stop'])
    return dict(rows=rows,stats=totals)
label=sys.argv[1]
a=d.h.load(files[label])
assert a.source_digest==pin
x=transfer(a)
print([(k,row['orders'],row['ok'],row['batch'],row['unfinished'],row['failed']) for k,row in x['stats'].items()])
write39('observed-'+label,dict(pin=pin,**x))
PROCESS
done
```

## Stop before reusing a changed request

```bash
for label in source distribution;do
measure39 "$label" <<'RECEIPTS'
import os
sys.path[:0]=[str(p.parent/'v3-plan/stock')]
import recordings as tape
rep=tape.replica
os.environ['REPLICA_SHOPPER_SEED']='0'
def assess(store):
    if type(store)!=rep.ReplicaWorld:return 'composite',None
    labels=store.task.get('labels') or {}
    key=rep.order_key([r for r in store.trolley if r['qty']>0])
    lines=json.loads(key)
    if not lines:return 'empty',None
    found=(labels.get('orders') or {}).get(key)
    if found is not None and found['category'] not in ('conflict','process_only'):
        return 'empirical',found['category']=='correct'
    if found:return 'contested',None
    rules=labels.get('rules') or {}
    if rules.get('validated') and len(lines)==1 and lines[0][1]==1:
        row=store.store.catalogue.get(lines[0][0])
        if row:
            got=rep.rule_predict(rules,row,rep.single_labels(labels),store.store.twins,store.store.catalogue)
            if got is not None:return 'rule',got[0]=='correct'
    return 'unknown',None
def run39(a,w,receipts):
    T=tape.Tape
    old=T.post_verbose
    original=a.Heron.judged_check
    run=a.Heron.run_calls
    ref=[];events=[]
    def onwire(self,path,body):
        if not ref:ref.append(self)
        if path=='/environment/call' and 'action' in body:
            self.prior_actions=getattr(self,'prior_actions',{})
            self.prior_actions[len(self.store.calls)]=digest(sorted((r['id'],r['qty']) for r in self.store.trolley if r['qty']>0))
        return old(self,path,body)
    def state(self):
        shop=ref[0].store
        truth=assess(shop)
        cart=sorted(self.cart_lines.items())
        aligned=sorted((r['id'],r['qty']) for r in shop.trolley if r['qty']>0)==cart
        if not aligned:truth='unaligned',None
        return dict(step=len(shop.calls),basis=truth[0],truth=truth[1],aligned=aligned,cart=digest(cart),lines=len(cart))
    def compare(self,limit,lead,prompt):
        t=ref[0]
        n=t.n
        info=state(self)
        got=original(self,limit,lead,prompt)
        if not lead and got and type(got.get('ok'))==bool:
            raw=[]
            for j in range(n,t.n):
                try:r=json.loads(receipts[j]['response']['choices'][0]['message']['content'])
                except (KeyError,ValueError,TypeError):continue
                if isinstance(r,dict) and type(r.get('ok')) is bool:raw.append((j,r))
            linked=[j for j,z in raw if z==got]
            if linked and info==state(self):
                shadow=copy.copy(self)
                shadow.trace=list(self.trace)
                events.append(dict(**info,kind='check',receipt=linked[-1],model=got['ok'],screen=bool(shadow.basket_ok()),pick=str(self.brief.get('pick')),bound=bool(self.bound),votes=[r['ok'] for j,r in raw]))
        return got
    def track(self,calls):
        t=ref[0]
        if len(calls)!=1 or calls[0]['function']['name']!=self.roles.get('buy'):return run(self,calls)
        def signature(seq):
            def arguments(x):
                try:return json.loads(x) if type(x)==str else x
                except ValueError:return None
            return [(r.get('id'),r['function']['name'],arguments(r['function']['arguments'])) for r in seq or []]
        batch=[j for j in range(t.n) if signature(receipts[j]['response']['choices'][0]['message'].get('tool_calls'))==signature(calls)]
        if len(batch)!=1:return run(self,calls)
        info=state(self)
        arguments=calls[0]['function']['arguments']
        try:args=json.loads(arguments) if isinstance(arguments,str) else arguments
        except ValueError:return run(self,calls)
        shadow=copy.copy(self);shadow.trace=list(self.trace)
        screen=bool(shadow.basket_ok())
        n=t.n
        result=run(self,calls)
        sent=t.store.calls[info['step']:]
        exact=bool(sent and sent[0]==dict(name=self.roles.get('buy'),args=args))
        purchases=[i for i,b in enumerate(sent) if b['name']==self.roles.get('buy')]
        unchanged=bool(purchases and info['cart']==t.prior_actions[info['step']+purchases[0]])
        events.append(dict(**info,same_cart=unchanged,kind='buy',receipt=batch[0],model=True,screen=screen,immediate=exact,
            later=any(b['name']==self.roles.get('buy') for b in sent[1:]),models=t.n-n,actions=len(sent)))
        return result
    with patch.object(T,'post_verbose',onwire),patch.object(a.Heron,'judged_check',compare),patch.object(a.Heron,'run_calls',track):
        row=tape.run(a,w,receipts)
    return dict(result=row,events=events)
def receipt_panel(path):
    a=tape.load(path)
    audit={(r['cell'],r['task']):r for r in map(json.loads,(p.parent/'v2-eval/episodes.jsonl').open()) if r['version']=='v2'}
    output={};counts=Counter()
    for folder in sorted(paid.glob('*-v2-s0')):
        plan=tape.read(folder/'plan.json')
        assert plan['artifacts']['X0'][1]==tape.PIN and not plan['dry']
        calls=defaultdict(list)
        for r in map(json.loads,(folder/'calls.jsonl').open()):calls[r['episode']].append(r)
        for slot,task in plan['jobs']:
            k=folder.name[:-6],task
            w=tape.read(folder/'worlds'/f'{slot}-{task}.json')
            receipts=calls[slot+':'+task]
            assert len(receipts)==audit[k]['calls'] and len(w['calls'])==audit[k]['actions']
            data=run39(a,w,receipts)
            rows=data['result']
            control=tape.run(a,w,receipts)
            assert rows==control,(k,rows,control)
            complete=not rows['stop'] and rows['terminal'] and rows['actions']==len(w['calls']) and rows['models']==len(receipts)
            counts['exact']+=bool(complete)
            counts[rows['stop'] or 'end']+=1
            counts['requests']+=rows['models']
            counts['requests_available']+=len(receipts)
            for x in data['events']:
                counts[x['kind']]+=1
                if x['truth'] is not None:counts[x['kind']+':'+''.join(str(int(x[k])) for k in ('model','screen','truth'))]+=1
            output['/'.join(k)]=dict(**data,exact=bool(complete),input=digest([w,receipts]))
    assert len(output)==74
    print(dict(counts),flush=True)
    return dict(pin=a.source_digest,counts=counts,episodes=output)
label=sys.argv[1]
r=receipt_panel(files[label])
assert r['pin']==pin
write39('receipts-'+label,r)
print(norm35(r['episodes'])==current39('receipts-v38')['episodes'])
RECEIPTS
done
```

## Measure timings and collect physical receipts

```bash
for label in source distribution; do
    run_physical39 "$label" audit:timing
    run_physical39 "$label" check:limits
done
measure39 <<'COLLECT'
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
    write39('jobs-'+label,records)
    write39('controls-'+label,evidence)
    print(label,len(records),len(evidence))
COLLECT
```

## Regenerate and verify the build manifest

```bash
measure39 <<'SEAL'
sys.argv[1:]=['--write']
exec(block('VERIFY','v39-build'))
x=verify39build()
write39('verified',x)
print(x['identity'],x['resources'])
SEAL
```

## Authorized one-time archive step after committing the evidence

Use a new independent standard build. It may preload public comparisons and then wait for the full committed revision. Every changed input is recomputed. Existing archives are never overwritten.

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v39-build'
lab=Path('/tmp/oro-f4-v1/v39-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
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
measure39 <<'FREEZE'
assert materialize()==actual(files['source'])
from types import SimpleNamespace
import controls29
sys.path.insert(0,str(p.parent/'v6-build'))
import build as prior
stage=Path('/tmp/oro-f4-v1/v39-build/freeze')
(stage/'out').mkdir(parents=True,exist_ok=True)
gate_path=Path('forks/fork_4/dist/gate-v39.json')
target=v.c.FORK/'agent_v39.py'
def available():
    assert not any(f.exists() for f in (gate_path,target,target.with_suffix('.json')))
available()
prior.builder.use_line('fork_4')
gate_file=stage/'out/build.json'
data=v.c.read(gate_file)
assert data['ok'] and data['artifact_sha256']==pin and data['artifact']=='forks/fork_4/dist/agent.py'
assert data['compared']>=tested('gate')['compared']
for path in (*files.values(),b/'out/verified.json',b/'replay.md',b/'README.md'):
    assert prior.committed('HEAD',path)==path.read_bytes()
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
sys.argv[1:]=['--freeze']
exec(block('VERIFY','v39-build'))
check=verify39build()
assert norm35(check)==tested('verified') and check['identity']['sha256']==pin and check['release']=='hold'
available()
with gate_path.open('xb') as f:f.write(gate_file.read_bytes())
args=SimpleNamespace(json=gate_path,version=39,label='Verify a cheapest exact basket before empty refusal while reserving approval and settlement')
prior.builder.freeze(data,args)
assert target.read_bytes()==files['source'].read_bytes()
print(data['compared'],data['similarity_worst_unpublished'])
FREEZE
```

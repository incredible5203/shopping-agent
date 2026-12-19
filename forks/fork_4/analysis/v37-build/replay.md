# fork_4 v37 build and freeze evidence

Run the first two Bash blocks in one shell from private/oro at the final v37 revision to verify stored evidence. Use a disposable checkout with a fresh lab for the other blocks. Follow the [planning study](../v37-plan/README.md) for historical dependencies. Keep Python assertions enabled. Check every exit status and log. Investigate any divergence before rerunning a fixture. The historical data path is read-only. No external service or paid run is part of this procedure.
## Definitions and source pins

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v37-build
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
v.BASE='e1dd4c6a3353d4b429d4db3a95f596b2353f7601'
v.PIN='debbb44331b9c4aa0e0a606f1240e9175db417bdc5ee453951774944afbf88c5'
v.LAB=Path('/tmp/oro-f4-v1/v37-rechecked')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v37-plan'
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
    raw=v.c.git(v.BASE,'agent_v36.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v36.py',))
    return raw.decode()
v.base=base
edits=json.loads((work/'trials.json').read_text())
@cache
def compact37(text):
    if text==base() and Path('/tmp/oro-f4-v1/v37-plan/C.py').exists():
        check=Path('/tmp/oro-f4-v1/v37-plan/C.py').read_bytes()
        if hashlib.sha256(check).hexdigest()=='cb52134e711a328dcf8413d545865cd67977221bb2c170a1c50ea5775261d2de':return check.decode()
    return space37(text)
def space37(text):
    lines=text.splitlines(keepends=True)
    for token in reversed(list(v.c.tokens(text))):
        op=token.string
        if token.type!=v.c.t.OP or op not in ('==','!=','>=','<=','>','<'):continue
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
            if a=="C":s=compact37(s);continue
            for old,new in edits[a]:
                if a=='T' and 'C' not in arm:old=old.replace('name==self.ask_tool','name == self.ask_tool')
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

b=p.parent/'v37-build'
plan='ffefa2b31c9c3de70f5e54eac21a0551a96478fc'
pin='4a407609cebd14bb64905ae9917d846b5ac697847535a9607491c82b9f2ead46'
arm='CVLGEJRTH'
edits.update(json.loads((b/'trials.json').read_bytes()))
planned=arm
arm+='ABU'
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
def write37(k,x,folder=b/'out'):
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v37-build')
def actual(path):
    raw=Path(path).read_bytes()
    assert len(raw)==899616 and hashlib.sha256(raw).hexdigest()==pin and raw==variant(arm).encode()
    return raw.decode()
def pinned():
    assert profile(planned)==study('verified')['candidate'] and profile(arm)['sha256']==pin
    assert all(v.c.git(plan,'analysis/v37-plan/'+f)==(work/f).read_bytes() for f in ('trials.json','replay.md','out/verified.json'))
    assert v.c.git(plan,'agent_v36.py')==base().encode()
COMMON
)
measure37() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
```

## Verify the checked-in evidence without regenerating results

```bash
measure37 <<'VERIFY'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
original=study('verified')['candidate']['sha256']
def adapt(r):
    if isinstance(r,list):return [adapt(x) for x in r]
    if isinstance(r,dict):
        t={adapt(k):adapt(vv) for k,vv in r.items()}
        if t.get('sha256')==pin:
            for k in ('bytes','usable'):
                if k in t:t[k]=profile(arm)[k]
        return t
    return {planned:arm,planned+'-single':arm+'-single',planned+'-group':arm+'-group',original:pin}.get(r,r)
def compare_index(item):
    ref=study('replay-'+planned)['controls']['audit:index']
    assert item['before']==ref['before'] and item['after']['sha256']==pin and item['introduced_state']==ref['introduced_state']==['rejected_variant']
    assert item['changed']==ref['changed'] and set(item['added'])==set(ref['added'])|{'CartGate.grouped_reply'} and item['unchanged']==ref['unchanged']
def grade_repair():
    r=tested('repair')
    assert all(profile(t)==obj for t,obj in r['versions'].items())
    assert len(r['cases'])==162
    stats=defaultdict(Counter)
    for k,pair in r['cases'].items():
        stage,mode,reading,qty=k.split('/')
        assert set(pair)==set(r['versions']) and len({x['prefix'] for x in pair.values()})==1
        for c,x in pair.items():
            a=c[len(planned):] if c!='base' else ''
            recognized=reading!='group' or 'A' in a
            correct=mode in ('restore','punctuated') or mode in ('answer','response') and 'B' in a
            expected=c=='base' or recognized and (correct or mode=='again_dot' and 'U' not in a)
            assert bool(x['order'])==expected,(k,c)
            stats[mode+'/'+reading].update({c:int(x['order'])})
    assert stats==r['counts']
    return dict(cases=162,valid=72,blocked=90,first_pass_lost=48,first_pass_wrong=12,digest=digest(r))
def grade_cross(label):
    x=tested('cross-'+label)
    assert x['label']==label and x['pin']==pin and x['hits']['path']
    left=x['pairs']['base'];right=x['pairs'][arm]
    assert len(left)==660 and set(left)==set(right)
    stats=defaultdict(Counter)
    for k,before in left.items():
        y=right[k]
        series,prop,width,layout,field,delta,state,spelling,tail=k.split('/')
        assert before['prefix']==y['prefix']
        changed=state=='copy' and spelling in ('plain','stop') and field=='reply' and layout=='nested' and int(delta)==0
        if changed:assert before['order'] and not y['order'] and y['rejected']==[1]
        else:assert y['wire']==before['wire'] and y['order']==before['order']
        stats[series+'/'+layout+'/'+state].update(n=1,previous=before['order'],selected=y['order'],veto=bool(y['rejected']))
    assert stats==x['counts']
    return dict(n=len(left),digest=digest(x['pairs']),stats=stats)
def grade_fresh(label):
    summary={}
    for job,n in [('independent',288),('persistent',24)]:
        data=tested(job+'-'+label)
        assert data['pin']==pin and data['label']==label and data['hits']['path'] and len(data['cases'])==n
        stats=defaultdict(Counter)
        for k,pair in data['cases'].items():
            _,stage,mode,reading,qty=k.split('/')
            a,x=pair['base'],pair[arm]
            assert x['prefix']==a['prefix'] and x['cart']==a['cart']
            assert x['trace'][x['cut']:]==x['wire'] and x['terminal']
            allow=mode in ('case','answer','response','restore')
            fresh=mode=='late_stock' and job=='independent' and len(x['cart'])>1
            assert bool(x['order'])==(allow or fresh),(label,k,x['order'])
            if x['order']:assert (x['approved'] or fresh) and x['trace']==a['trace'] and x['total']==a['total'] and x['replies'][-1]=='Yes!' and [y['name'] for y in x['wire'][-2:]]==['contact_customer','submit_purchase']
            if fresh:assert not x['ready'] and x['wire'][0]['name']=='detail_product'
            stats[mode].update(n=1,control=a['order'],orders=x['order'],groups=x['grouped'],rejected=bool(x['rejected']),terminal=bool(x['terminal']))
        assert stats==data['counts']
        summary[job]=dict(n=n,digest=digest(data['cases']),stats=stats)
    return summary
def check_kept(data):
    s=block('RETAINED','v35-plan')
    ns=dict(globals())
    exec(s[s.index('def substitute'):s.index('m.read=')]+s[s.index('def compare_retained'):s.index("save('legacy-")],ns)
    prior=report('chosen-legacy')
    assert len(prior)==34
    for job,x in prior.items():
        ns['compare_retained'](job,x,data['matrix:'+job])
source='7f92fe38efc30ae282f3ac96b166f88356f3ff72'
def verify37build():
    pinned()
    assert v.c.git('894ef4c8f528f443e8da4538942b9343635e2d03','agent.py')==variant(planned).encode()
    g=tested('gate')
    assert g['ok'] and g['compared']>=451 and g['source_bytes']==g['artifact_bytes']==899616<g['limit_bytes']==900000
    assert g['artifact_sha256']==pin and g['artifact']=='forks/fork_4/dist/agent.py'
    assert g['agent_main'] and g['similarity_ok'] and g['size_ok'] and not any(g[k] for k in ('identity_findings','security_faults','team_identity','explanatory_text'))
    assert v.c.git(source,'agent.py')==actual(files['source']).encode()==actual(files['distribution']).encode()
    versions=sorted(int(t.stem[7:]) for t in v.c.FORK.glob('agent_v*.py') if int(t.stem[7:])<37)
    assert len(versions)==32 and versions[-1]==36
    priorfiles=[str(v.c.FORK/file) for n in versions for file in (f'agent_v{n}.py',f'agent_v{n}.json',f'dist/gate-v{n}.json')]
    subprocess.run(['git','diff','--exit-code',plan,'--',str(work),*priorfiles],check=True)
    stats={};timed={}
    reference=study('replay-'+planned)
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
            elif kind=='audit:index':compare_index(data)
            elif kind in ('audit:timing','check:limits'):
                row=data if kind=='audit:timing' else data['result']
                exp=adapt(reference['controls'][kind])
                assert data['sha256']==pin and not row['needs_review'] and (row['digests']==exp['digests'] if kind=='audit:timing' else row['results']==exp['result']['results'])
            else:assert data==adapt(reference['controls'][kind]),kind
        check_kept(ctrl)
        timed[label]=dict(deltas=ctrl['audit:timing']['medians'],limit=ctrl['check:limits']['result']['median_ms'])
        extra={}
        for job in 'GROUPS LIVE BOUNDARIES LENGTHS_T JOINTT TAILS DIRECT SPECIFICT ORDER_T INTERVAL RACE SHAPES FINISH NOTICES'.split():
            obj=tested('extras-'+label+'-'+job)
            assert obj['pin']==pin and obj['hits']['path'] and obj['file']==label and obj['job']==job and obj['proof']
            for k,content in obj['proof'].items():assert digest(study(k))==content
            extra[job]=obj['proof']
        extra.update(grade_fresh(label))
        extra["cross"]=grade_cross(label)
        faults=tested('faults-'+label)
        assert faults['pin']==pin and faults['hits']['path'] and faults['label']==label
        assert len(faults['cases'])==198
        counts=defaultdict(Counter)
        for k,r in faults['cases'].items():
            mode=k.split('/')[-1]
            assert bool(r['order'])==(mode=='clean') and r['terminal']
            if mode!='clean':assert r['rejected']==[1] and not r['approved']
            counts[mode].update(n=1,order=r['order'],active=bool(r['rejected']),terminal=bool(r['terminal']))
        assert counts==faults['counts'] and len(counts)==11
        extra['faults']=dict(n=198,digest=digest(faults['cases']))
        stats[label]=dict(jobs=len(rr),families=146,rows=18328,inherited=34,controls=11,extra=extra,
            observed={k:x['digest'] for k,x in rr.items() if k not in ('audit:timing','check:limits','check:static')})
    assert stats['source']==stats['distribution']
    return dict(identity=dict(**profile(arm),arm=arm,source=source,previous=versions,base=v.PIN,plan=plan,compared=g['compared']),
        repair=grade_repair(),paths=stats,resources=timed,release='hold',paid=False,submitted=False,
        evidence={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in [b/'trials.json',*sorted((b/'out').glob('*.json'))] if f.stem!='verified'})
if not set(sys.argv[1:])&{'--write','--freeze'}:
    assert norm35(verify37build())==tested('verified')
    print('verified',pin)
VERIFY
```

## Reproduce the intermediate source failure and isolate A, B and U

```bash
measure37 <<'REPAIR'
s=block('LIVE','v37-plan').split('exec(s)\nscored={}')[0]
exec(s)
s=s.replace("            q.gate_stage='order' if not snapshots else 'choose'", """            if snapshots and reading!='none':
                ids=[goods[0]['id'],'Alt'+goods[0]['id']]
                calls=[dict(name=q.roles['open'],args={'chosen_item_id':i}) for i in ids]
                if reading=='group':q.env.ahead=copy.deepcopy(calls)
                for call in calls:q.act(call['name'],call['args'])
            q.gate_stage='order' if not snapshots else 'choose'""")
s=s.replace("        return dict(rejected=","        return dict(offset=getattr(q.env,'read_extra',0),grouped=q.env.grouped,rejected=")
s=s.replace("if correction=='repeat':","""if correction=='punctuated':value+='.'
                    if correction in ('answer','response'):value={correction:value}
                    if correction=='conflict2':value={'reply':value,'answer':'Please wait.'}
                    if correction=='again_dot':value='switch '+goods[0]['name']+' to '+updated_value+'.'
                    if correction=='extended':obj['extra']=False
                    if correction=='repeat':""")
exec(s)
inventory=['Painter gloves','Steel rulers','Fan guards']
attribute='lining';original_value='felt';updated_value='silk'
table={};stats=defaultdict(Counter)
options=('restore','repeat','cached','punctuated','answer','response','again_dot','conflict2','extended')
for stage,correction,reading,qty in itertools.product(('before','moved'),options,('none','separate','group'),((1,),(2,1),(3,1,1))):
    k='/'.join([stage,correction,reading,str(qty)])
    table[k]=pair={code:norm35(exchange(code,qty=qty,revisions=(1,1),cart=qty,attribute=attribute,condition='wrong',layout='nested')) for code in ('base',planned,planned+'A',planned+'B',planned+'U',arm)}
    assert len({str(t['prefix']) for t in pair.values()})==1
    stats[correction+'/'+reading].update({c:int(t['order']) for c,t in pair.items()})
print({k:list(z.values()) for k,z in stats.items()})
write37('repair',dict(cases=table,counts=stats,versions={c:profile(c) for c in pair}))
REPAIR
```

## Install in a disposable checkout at the prior or intermediate source revision only

Place both studies in that checkout. Skip this block at the corrected revision. The comparison with the same edits on uncompressed code checks syntax and compiled behavior.

```bash
measure37 <<'INSTALL'
pinned()
assert space37(base())==variant('C')
assert profile(planned)==study('verified')['candidate']
assert v.c.equivalent(variant(planned),variant('VLGEJRTH'))
assert v.c.equivalent(variant(arm),variant('VLGEJRTHABU'))
src=files['source']
assert src.read_bytes() in (base().encode(),variant(planned).encode())
src.write_bytes(variant(arm).encode())
print(profile(arm))
INSTALL
```

## Run the standard builder at the corrected source commit

```bash
measure37 <<'BUILD'
assert v.c.git('7f92fe38efc30ae282f3ac96b166f88356f3ff72','agent.py')==actual(files['source']).encode()
pinned()
import controls29
sys.path.insert(0,str(p.parent/'v6-build'))
import build as prior
stage=v.LAB/'gate'
(stage/'out').mkdir(parents=True,exist_ok=True)
with patch.multiple(prior,HERE=stage,PIN=pin,actual=actual,fingerprint=controls29.stable_peer):
    prior.run()
assert actual(files['source'])==actual(files['distribution'])
check=json.loads((stage/'out/build.json').read_bytes())
assert check['ok'] and check['artifact_sha256']==pin
write37('gate',check)
print(check['ok'],check['compared'],check['similarity_worst_unpublished'])
BUILD
```

## Compare both physical paths with retained controls

```bash
joblist=$(measure37 <<'JOBS'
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
original=study('verified')['candidate']['sha256']
def adapt(r):
    if isinstance(r,list):return [adapt(x) for x in r]
    if isinstance(r,dict):
        t={adapt(k):adapt(vv) for k,vv in r.items()}
        if t.get('sha256')==pin:
            for k in ('bytes','usable'):
                if k in t:t[k]=profile(arm)[k]
        return t
    return {planned:arm,planned+'-single':arm+'-single',planned+'-group':arm+'-group',original:pin}.get(r,r)
def compare_index(item):
    ref=study('replay-'+planned)['controls']['audit:index']
    assert item['before']==ref['before'] and item['after']['sha256']==pin and item['introduced_state']==ref['introduced_state']==['rejected_variant']
    assert item['changed']==ref['changed'] and set(item['added'])==set(ref['added'])|{'CartGate.grouped_reply'} and item['unchanged']==ref['unchanged']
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
    if code=='base':return v.c.FORK/'agent_v36.py'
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
    exec(compile(program,'<v37-replay>','exec'),ns)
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
    runme(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v36')").replace("extra='revised_fields","extra='rejected_variant revised_fields").replace("methods='amend","methods='grouped_reply same_variant switched_variant amend"))
    assert list(captured)==['final-'+key],captured.keys()
    found=captured['final-'+key]
    if kind=='audit:coverage':
        assert (root/kind/'witness').is_file()
        hits['worker']=1
    if kind=='check:static':
        assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
    else:
        expected=adapt(study('replay-'+planned)['controls'][kind])
        if kind=='audit:index':compare_index(found)
        elif kind in ('audit:timing','check:limits'):
            t=found if job=='timing' else found['result']
            assert not t['needs_review'] and (t['digests']==expected['digests'] if job=='timing' else t['results']==expected['result']['results'])
        elif found!=expected:
            record('discrepancy',found,root/kind)
            raise AssertionError((kind,digest(found),digest(expected)))
    record('evidence',found,root/kind)
    summary=dict(digest=digest(found))
assert hits['path'] or hits['worker'] or kind=='audit:index' and hits['text'],(kind,hits)
assert target.read_text()==raw
record('observed',dict(file=label,job=kind,sha256=pin,hits=hits,**summary),root/kind)
LOADER
)
run_physical37() {
  local label="$1" job="$2" log="/tmp/oro-f4-v1/v37-rechecked/$1-$2.log"
  measure37 "$label" "$job" <<<"$loader" > "$log" 2>&1 || { echo "failed $label $job"; tail -8 "$log"; return 1; }
}
export -f measure37 run_physical37
export common loader

for label in source distribution;do
    printf '%s\n' "$joblist" | grep -Ev '^(audit:timing|check:limits)$' | xargs -P 5 -n1 bash -c 'run_physical37 "$0" "$1"' "$label"
done
```

## Reproduce the planned probes with the corrected files

CVLGEJRTH inside a historical probe names its selected slot. The loader maps that slot to the actual path and records the physical SHA-256 separately. Historical payload hashes retain their original labels and profile fields.

```bash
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
    if code=='base':return v.c.FORK/'agent_v36.py'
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
    exec(compile(program,'<v37-replay>','exec'),ns)
group,job=kind.split(':')
key=kind.replace(':','-')
arm=planned
sys.argv[1:]=[arm]
if job in ('NOTICES','SHAPES','FINISH','RACE'):
    src=block(job,'v36-plan').replace('KNM',arm).replace("arm='KN'","arm='"+arm+"'").replace("keep('race',","keep('race-'+arm,")
    if job=='RACE':src=block('RACE','v35-plan').replace("arm='D'","arm='"+arm+"'").replace("keep('race',","keep('race-'+arm,")
else:src=block(job,'v37-plan')
scope=dict(globals(),keep=save,dump=save,backup=given)
exec(compile(src,'<extra37>','exec'),scope)
arm=planned+'ABU'
assert hits['path'] and captured and actual(target)==raw
outcomes={}
for key,entry in captured.items():
    expected=study(key)
    assert entry==expected,(job,key,digest(entry),digest(expected))
    outcomes[key]=digest(entry)
write37('extras-'+label+'-'+job,dict(file=label,job=job,pin=pin,hits=hits,proof=outcomes))
print(label,job,outcomes.keys())
EXTRA
)
run_more37() {
    local log="/tmp/oro-f4-v1/v37-rechecked/$1-more-$2.log"
    measure37 "$1" "more:$2" <<<"$extra" >"$log" 2>&1 || { echo failed "$1" "$2"; tail -9 "$log"; return 1; }
}
export -f measure37 run_more37
export common extra
for label in source distribution;do
    printf '%s\n' GROUPS LIVE BOUNDARIES LENGTHS_T JOINTT TAILS DIRECT SPECIFICT ORDER_T INTERVAL RACE SHAPES FINISH NOTICES | xargs -P 4 -n1 bash -c 'run_more37 "$0" "$1"' "$label"
done
```

## Exercise fresh products and revisions, including temporary and persistent stock changes

```bash
for label in source distribution;do
measure37 "$label" new:independent <<'NEW'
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
    if code=='base':return v.c.FORK/'agent_v36.py'
    return write0(code,folder)
def measure(code):
    if code==arm:
        hits['text']+=1
        return target.read_text()
    return variant(code)
v.write,v.variant=choose,measure
s=block('LIVE','v37-plan').split('exec(s)\nscored={}')[0]
exec(s)
s=s.replace("            q.gate_stage='order' if not snapshots else 'choose'", """            if snapshots and reading!='none':
                ids=[goods[0]['id'],'Alt'+goods[0]['id']]
                calls=[dict(name=q.roles['open'],args={'chosen_item_id':i}) for i in ids]
                if reading=='group':q.env.ahead=copy.deepcopy(calls)
                for call in calls:q.act(call['name'],call['args'])
            q.gate_stage='order' if not snapshots else 'choose'""")
s=s.replace("        return dict(rejected=","        return dict(offset=getattr(q.env,'read_extra',0),grouped=q.env.grouped,rejected=")
s=s.replace("if correction=='repeat':","""if correction=='punctuated':value+='.'
                    if correction in ('answer','response'):value={correction:value}
                    if correction=='conflict2':value={'reply':value,'answer':'Please wait.'}
                    if correction=='again_dot':value='switch '+goods[0]['name']+' to '+updated_value+'.'
                    if correction=='extended':obj['extra']=False
                    if correction=='repeat':""")
s=s.replace("                    if correction=='punctuated':", """                    if correction=='case':value=value.upper()+'.'
                    if correction=='same_case':value=('switch '+goods[0]['name']+' to '+updated_value).upper()+'.'
                    if correction=='expired':obj['replayed']=True;value={'response':value}
                    if correction=='ambiguous':value={'response':value,'answer':'Wait.'}
                    if correction=='unmarked':obj.pop('replayed')
                    if correction=='punctuated':""")
s=s.replace("        if condition=='unknown':","""        if correction=='late_fee':q.charges=999
        if correction=='late_stock':q.rows[key]['stock_ok']=False
        if correction=='short':q.msg_limit=q.msg_used
        if condition=='unknown':""")
s=s.replace('return dict(offset=',"return dict(trace=actions,offset=")
exec(s)
table={};stats=defaultdict(Counter)
normal=('case','answer','response','restore')
options=(*normal,'same_case','expired','ambiguous','unmarked','late_fee','late_stock','short','repeat')
goods_cases=[(['Jute bags','Bike stands','Cable ends'],'weave','braided','open mesh'),(['Tea tins','Travel cups','Pencil sets'],'seal','screw top','snap')]
for (inventory,attribute,original_value,updated_value),stage,correction,reading,qty in itertools.product(goods_cases,('before','moved'),options,('group','separate'),((1,),(1,3),(2,1,3))):
    k='/'.join([inventory[0],stage,correction,reading,str(qty)])
    table[k]=pair={code:norm35(exchange(code,qty=qty,revisions=(1,1),cart=qty,attribute=attribute,condition='wrong',layout='nested')) for code in ('base',arm)}
    a,x=pair.values()
    assert a['prefix']==x['prefix'] and a['cart']==x['cart']
    stats[correction].update(n=1,control=a['order'],orders=x['order'],groups=x['grouped'],rejected=bool(x['rejected']),terminal=bool(x['terminal']))
print(stats)
assert actual(target)==raw and hits['path']
write37('independent-'+label,dict(label=label,pin=pin,hits=hits,cases=table,counts=stats))
NEW
done
for label in source distribution; do
measure37 "$label" new:persistent <<'STOCK'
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
    if code=='base':return v.c.FORK/'agent_v36.py'
    return write0(code,folder)
def measure(code):
    if code==arm:
        hits['text']+=1
        return target.read_text()
    return variant(code)
v.write,v.variant=choose,measure
s=block('LIVE','v37-plan').split('exec(s)\nscored={}')[0]
exec(s)
s=s.replace("            q.gate_stage='order' if not snapshots else 'choose'", """            if snapshots and reading!='none':
                ids=[goods[0]['id'],'Alt'+goods[0]['id']]
                calls=[dict(name=q.roles['open'],args={'chosen_item_id':i}) for i in ids]
                if reading=='group':q.env.ahead=copy.deepcopy(calls)
                for call in calls:q.act(call['name'],call['args'])
            q.gate_stage='order' if not snapshots else 'choose'""")
s=s.replace("        return dict(rejected=","        return dict(offset=getattr(q.env,'read_extra',0),grouped=q.env.grouped,rejected=")
s=s.replace("if correction=='repeat':","""if correction=='punctuated':value+='.'
                    if correction in ('answer','response'):value={correction:value}
                    if correction=='conflict2':value={'reply':value,'answer':'Please wait.'}
                    if correction=='again_dot':value='switch '+goods[0]['name']+' to '+updated_value+'.'
                    if correction=='extended':obj['extra']=False
                    if correction=='repeat':""")
s=s.replace("                    if correction=='punctuated':", """                    if correction=='case':value=value.upper()+'.'
                    if correction=='same_case':value=('switch '+goods[0]['name']+' to '+updated_value).upper()+'.'
                    if correction=='expired':obj['replayed']=True;value={'response':value}
                    if correction=='ambiguous':value={'response':value,'answer':'Wait.'}
                    if correction=='unmarked':obj.pop('replayed')
                    if correction=='punctuated':""")
s=s.replace("        if condition=='unknown':","""        if correction=='late_fee':q.charges=999
        if correction=='late_stock':q.rows[key]['stock_ok']=False;w.by_id[key]['stock_ok']=False
        if correction=='short':q.msg_limit=q.msg_used
        if condition=='unknown':""")
s=s.replace('return dict(offset=',"return dict(trace=actions,offset=")
exec(s)
table={};stats=defaultdict(Counter)
normal=('case','answer','response','restore')
options=(*normal,'same_case','expired','ambiguous','unmarked','late_fee','late_stock','short','repeat')
goods_cases=[(['Jute bags','Bike stands','Cable ends'],'weave','braided','open mesh'),(['Tea tins','Travel cups','Pencil sets'],'seal','screw top','snap')]
options=('late_stock',)
for (inventory,attribute,original_value,updated_value),stage,correction,reading,qty in itertools.product(goods_cases,('before','moved'),options,('group','separate'),((1,),(1,3),(2,1,3))):
    k='/'.join([inventory[0],stage,correction,reading,str(qty)])
    table[k]=pair={code:norm35(exchange(code,qty=qty,revisions=(1,1),cart=qty,attribute=attribute,condition='wrong',layout='nested')) for code in ('base',arm)}
    a,x=pair.values()
    assert a['prefix']==x['prefix'] and a['cart']==x['cart']
    stats[correction].update(n=1,control=a['order'],orders=x['order'],groups=x['grouped'],rejected=bool(x['rejected']),terminal=bool(x['terminal']))
print(stats)
assert actual(target)==raw and hits['path']
assert all(not t['order'] for pair in table.values() for t in pair.values())
write37('persistent-'+label,dict(label=label,pin=pin,hits=hits,cases=table,counts=stats))
STOCK
done
```

## Cross price, reply and representation boundaries

```bash
for label in source distribution;do
measure37 "$label" new:comparison <<'CROSS'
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
    if code=='base':return v.c.FORK/'agent_v36.py'
    return write0(code,folder)
def measure(code):
    if code==arm:
        hits['text']+=1
        return target.read_text()
    return variant(code)
v.write,v.variant=choose,measure
s=block('ALTERNATE','v35-plan').split('\nrows={}\nfor (inventory,attribute,')[0]
s=s.replace("                if condition=='stale':","""                if spelling=='stop':value+='.'
                if spelling=='exclaim':value+='!'
                if spelling=='ask':value+='?'
                if spelling=='compound':value+=' and keep the rest'
                if spelling=='ambiguous':value={'reply':value,'answer':'Do not change.'}
                if spelling=='cached':obj['replayed']=True
                if spelling=='nomarker':obj.pop('replayed')
                if spelling=='other':value={field:value,'ok':True}
                if isinstance(value,str):value={field:value}
                if condition=='stale':""")
s=s.replace("    w.case['products']=products;","""    first,clone,alternative=products[:3]
    if state=='good':
        if layout=='nested':clone['facts'][attribute]=updated_value
        else:clone[attribute]=updated_value
    if state=='higher_proof':alternative['price']+=2
    if state=='extra_key':clone['edition']='second'
    if state=='absent':products.remove(alternative)
    if state=='ambiguous':products.append(dict(first,id='Side',facts={attribute:original_value,'profile':updated_value}))
    if state=='foreign':alternative['category']='Other'
    if state=='mixed':products.append(dict(first,id='Side',category='Drill stands',name='Drill stands',aisle_name='Drill stands',facts={'mount':'rack'}))
    if state=='fractions':clone['price']+=0.25
    if state=='unsupported':clone['price']={'value':19-delta}
    elif delta:clone['price']+=delta
    w.case['products']=products;""")
s=s.replace("        if condition=='unknown':","""        if state=='over':q.charges=999
        if state=='late_stock':q.rows[key]['stock_ok']=False;w.by_id[key]['stock_ok']=False
        if state=='deny':q.no_contact=True
        if state=='short':q.msg_limit=q.msg_used
        if state=='end':q.process.append(dict(when='end',step='Before declining, send me a message.',messages=1,reply=False))
        if condition=='unknown':""")
s=s.replace("        return dict(stop=stop,","        return dict(rejected=list(getattr(q,'rejected_variant',{})),stop=stop,")
exec(s)
def scenarios():
    families=[(['Glazed pots','Walking sticks','Index cards'],'texture','rough','smooth'),(['Floor mats','Drawing pens','Cooling fans'],'weave','solid','open mesh')]
    for family,qty,layout,field,delta,state in itertools.product(families,((1,),(1,3),(2,1,3)),('nested','catalog','infer'),('reply','answer','response'),(0,-4,4),('good','copy')):
        yield ('basic',family,qty,layout,field,delta,state,'plain',6)
    for family,qty,state,spelling,delta in itertools.product(families,((1,),(1,3),(2,1,3)),('copy','good'),('stop','exclaim','ask','compound','ambiguous','cached','nomarker','other'),(0,-4)):
        yield ('word',family,qty,'nested','reply',delta,state,spelling,6)
    for family,qty,layout,state in itertools.product(families,((1,),(1,3),(2,1,3)),('nested','catalog'),('higher_proof','extra_key','absent','ambiguous','foreign','mixed','fractions','over','late_stock','deny','short','end')):
        yield ('edge',family,qty,layout,'reply',-4,state,'plain',6)
def observe38(tag):
    rows={}
    global inventory,attribute,original_value,updated_value,field,delta,state,spelling
    for series,(inventory,attribute,original_value,updated_value),qty,layout,field,delta,state,spelling,tail in scenarios():
        key='/'.join(map(str,(series,attribute,len(qty),layout,field,delta,state,spelling,tail)))
        assert key not in rows
        rows[key]=norm35(exchange(tag,qty=qty,revisions=(1,),cart=qty,attribute=attribute,condition='wrong',layout=layout,tail=tail))
    return rows
pairs={k:observe38(k) for k in ('base',arm)}
by_kind=defaultdict(Counter)
for key,x in pairs['base'].items():
    y=pairs[arm][key]
    ser,prop,width,layout,field,delta,state,spelling,tail=key.split('/')
    assert y['prefix']==x['prefix'] and (not y['order'] or x['order'])
    if state=='good' and x['order']:assert y['order'] and y['wire']==x['wire']
    by_kind[ser+'/'+layout+'/'+state].update(n=1,previous=x['order'],selected=y['order'],veto=bool(y['rejected']))
print(len(pairs['base']),{k:dict(u) for k,u in by_kind.items() if k.startswith('basic')},flush=True)
assert hits['path'] and actual(target)==raw
write37('cross-'+label,dict(label=label,pin=pin,hits=hits,pairs=pairs,counts=by_kind))
CROSS
done
```

## Challenge grouped corrections with malformed or stale inputs

```bash
for label in source distribution;do
measure37 "$label" new:guard <<'FAULTS'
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
    if code=='base':return v.c.FORK/'agent_v36.py'
    return write0(code,folder)
def measure(code):
    if code==arm:
        hits['text']+=1
        return target.read_text()
    return variant(code)
v.write,v.variant=choose,measure
s=block('LIVE','v37-plan').split('exec(s)\nscored={}')[0]
exec(s)
s=s.replace("            q.gate_stage='order' if not snapshots else 'choose'", """            if snapshots and reading!='none':
                ids=[goods[0]['id'],'Alt'+goods[0]['id']]
                calls=[dict(name=q.roles['open'],args={'chosen_item_id':i}) for i in ids]
                if reading=='group':q.env.ahead=copy.deepcopy(calls)
                for call in calls:q.act(call['name'],call['args'])
            q.gate_stage='order' if not snapshots else 'choose'""")
s=s.replace("        return dict(rejected=","        return dict(offset=getattr(q.env,'read_extra',0),grouped=q.env.grouped,rejected=")
s=s.replace("if correction=='repeat':","""if correction=='punctuated':value+='.'
                    if correction in ('answer','response'):value={correction:value}
                    if correction=='conflict2':value={'reply':value,'answer':'Please wait.'}
                    if correction=='again_dot':value='switch '+goods[0]['name']+' to '+updated_value+'.'
                    if correction=='extended':obj['extra']=False
                    if correction=='repeat':""")
s=s.replace("            return SimpleNamespace(data=dict(observations=", """            if mode=='partial_group':parts[-1]['observation']={}
            if mode=='bad_id':parts[-1]['observation']['id']='different'
            if mode=='cached_group':return SimpleNamespace(data=dict(observations=[r['observation'] for r in parts],step=body['step']+len(parts)-1,finished=False,replayed=True))
            if mode=='extra_group':return SimpleNamespace(data=dict(observations=[r['observation'] for r in parts],step=body['step']+len(parts)-1,finished=False,replayed=False,extra=True))
            return SimpleNamespace(data=dict(observations=""")
s=s.replace("                    if correction=='punctuated':","""                    if mode=='fraction':obj['step']=float(obj['step'])
                    if mode=='gap':q.env.read_extra=7
                    if mode=='unused':q.env.unused=1
                    if mode=='flagged':obj['replayed']=1
                    if mode=='ambiguous':value={'reply':value,'answer':'Wait.'}
                    if mode=='unmarked':obj.pop('replayed')
                    if correction=='punctuated':""")
exec(s)
inventory=['Weaving looms','Canvas bags','Boat brushes']
attribute='material';original_value='ash';updated_value='oak'
reading='group';table={};stats=defaultdict(Counter)
for stage,qty,correction,mode in itertools.product(('moved','before'),((1,),(1,3),(2,1,3)),('restore','answer','response'),'clean partial_group bad_id cached_group extra_group fraction gap unused flagged ambiguous unmarked'.split()):
    k='/'.join([stage,str(qty),correction,mode])
    x=table[k]=norm35(exchange(arm,qty=qty,revisions=(1,1),cart=qty,attribute=attribute,condition='wrong',layout='nested'))
    stats[mode].update(n=1,order=x['order'],active=bool(x['rejected']),terminal=bool(x['terminal']))
print({k:list(x.values()) for k,x in stats.items()})
assert actual(target)==raw and hits['path']
write37('faults-'+label,dict(pin=pin,label=label,hits=hits,cases=table,counts=stats))
FAULTS
done
```

## Run timing and limit checks then collect all 191 jobs per path

```bash
for label in source distribution; do
    run_physical37 "$label" audit:timing
    run_physical37 "$label" check:limits
done
measure37 <<'COLLECT'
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
    write37('jobs-'+label,records)
    write37('controls-'+label,evidence)
    print(label,len(records),len(evidence))
COLLECT
```

## Regenerate the build manifest

```bash
measure37 <<'SEAL'
sys.argv[1:]=['--write']
exec(block('VERIFY','v37-build'))
x=verify37build()
write37('verified',x)
print(x['identity'],x['resources'])
SEAL
```

## One-time authorized freeze only

Requires the committed verified build. Refuses existing versions. The builder may preload peer comparisons before reading the committed revision and will recompute changed inputs.

```bash
measure37 <<'FREEZE'
pinned()
from types import SimpleNamespace
import controls29
sys.path.insert(0,str(p.parent/'v6-build'))
import build as prior
stage=v.LAB/'freeze'
(stage/'out').mkdir(parents=True,exist_ok=True)
gate_path=Path('forks/fork_4/dist/gate-v37.json')
target=v.c.FORK/'agent_v37.py'
def available():
    assert not any(f.exists() for f in (gate_path,target,target.with_suffix('.json')))
available()
with patch.multiple(prior,HERE=stage,PIN=pin,actual=actual,fingerprint=controls29.stable_peer):
    prior.run()
gate_file=stage/'out/build.json'
data=v.c.read(gate_file)
assert data['ok'] and data['artifact_sha256']==pin and data['artifact']=='forks/fork_4/dist/agent.py'
assert data['compared']>=tested('gate')['compared']
for path in (*files.values(),b/'out/verified.json',b/'replay.md',b/'README.md',b/'trials.json'):
    assert prior.committed('HEAD',path)==path.read_bytes()
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
sys.argv[1:]=['--freeze']
exec(block('VERIFY','v37-build'))
check=verify37build()
assert norm35(check)==tested('verified') and check['identity']['sha256']==pin and check['release']=='hold'
available()
with gate_path.open('xb') as f:f.write(gate_file.read_bytes())
args=SimpleNamespace(json=gate_path,version=37,label='Reject repeated copies of switched variants and verify decline notices after grouped reads')
prior.builder.freeze(data,args)
assert target.read_bytes()==files['source'].read_bytes()
print(data['compared'],data['similarity_worst_unpublished'])
FREEZE
```

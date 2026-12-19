# Physical v33 verification

Use the first two Bash blocks together from private/oro at the recorded build commit to verify the retained results. For a full rerun use the first block and blocks three through six in an isolated checkout with the recorded local inputs and peer inventory. The shared builder writes the distribution. Each job runs in a separate interpreter. No live model or external shop is contacted. Timing and peer counts vary.

The [planning drivers](../v33-plan/replay.md) and [v32 fixtures](../v32-build/replay.md) supply the reference inputs. The loaders substitute one real file at a time and record how the driver reached it. Both physical paths must reproduce all retained measurements and agree on the new stores. The freeze command runs once only on a committed, verified build before creating the version record.

## Definitions

```bash
set -euo pipefail
z=forks/fork_4/analysis/v33-build
mkdir -p "$z/out"
common=$(cat <<'COMMON'
from pathlib import Path
import sys,json,re,runpy,hashlib
from collections import Counter
from functools import cache
from unittest.mock import patch
p=Path('forks/fork_4/analysis/v31-plan').resolve()
sys.path.insert(0,str(p.parent/'v29-plan'))
import candidate29 as v
v.BASE='3cab69e375153bd35434d2568a07e93818df58da'
v.PIN='2faf11d4229c33f6f91de26d595d5b6aa8bea089752c9ca5e73ea35fc76c4cdc'
v.LAB=Path('/tmp/oro-f4-v1/v33-build')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v33-plan'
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
    raw=v.c.git(v.BASE,'agent_v32.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v32.py',))
    return raw.decode()
v.base=base
edits=json.loads((work/'trials.json').read_text())
@cache
def variant(arm):
    s=base()
    if arm!='base':
        for a in arm:
            for old,new in edits[a]:s=v.swap(s,old,new)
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
arm='DI'
pin=profile(arm)['sha256']
b=p.parent/'v33-build'
source='571ad5a61795577e26afa40a5d8ee2501ccd9cb3'
plan='8b5047443a1cdea8378f1537ab3bf6f16bd4776a'
assert pin=='bb8755ebbc554e2e62f0c48e377e67da2c4bbc7be5d9da720470f08e1e6a6a3a'
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
def actual(path):
    assert __debug__ and path in files.values()
    raw=path.read_bytes()
    assert raw==variant(arm).encode()==v.c.git(source,'agent.py')
    assert all(x>31 or x in (9,10,13) for x in raw)
    return raw.decode()
def audit(k):return out(k,'v33-build')
def dump(k,r,folder=b/'out'):(folder/(k+'.json')).write_text(json.dumps(r,sort_keys=True,default=sorted,separators=(',',':'))+'\n')

def validate_comparison(found,expected):
    a=found['result']
    e=expected['result']
    assert a['equal_except_verified_file_identity'] and len(bytes.fromhex(a['comparison_digest']))==32
    assert {k:x for k,x in a.items() if k!='comparison_digest'}=={k:x for k,x in e.items() if k!='comparison_digest'}
    assert found==dict(expected,result=a) and found['sha256']==pin

def wanted():
    index=saved('verified')
    cases=[k.replace('-',':',1) for k in index['records']]
    cases+=['matrix:'+k for k in index['legacy']]
    cases+=['audit:'+k for k in 'coverage accepted paths owners slots approval reserve recovery carts prefix cost index timing contract-opening contract-answer contract-cart'.split()]
    cases+=['check:'+k for k in 'history panels matrix interactions decisions static limits'.split()]
    cases+=['diagnosis:trace','diagnosis:payment15']
    assert len(set(cases))==len(cases)==174
    return sorted(cases)
@cache
def retained(job):return saved('chosen-legacy')[job]
COMMON
)
measure_file() {
  local operation
  operation=$(cat)
  python3 -IB -c "$common
$operation" "$@"
}
verification=$(cat <<'VERIFY'
import subprocess,statistics
from collections import Counter
import study29 as s
def verify():
    assert __debug__ and actual(files['source'])==actual(files['distribution'])
    ref=saved('verified')
    assert ref['candidate']==profile(arm) and ref['freeze']==v.BASE
    assert (work/'trials.json').read_bytes()==v.c.git(plan,'analysis/v33-plan/trials.json')
    for name,val in ref['evidence'].items():assert hashlib.sha256((work/'out'/name).read_bytes()).hexdigest()==val
    subprocess.run(['git','diff','--exit-code',plan,'--','forks/fork_4/analysis/v33-plan'],check=True)
    for f in ('agent.py','dist/agent.py','agent_v32.py'):assert v.c.git(plan,f)==base().encode()
    versions=[]
    for f in sorted(v.c.FORK.glob('agent_v*.py')):
        n=int(f.stem[7:])
        if n>=33:continue
        for path in [f,f.with_suffix('.json')]+([v.c.FORK/f'dist/gate-v{n}.json'] if n>=2 else []):
            assert v.c.git(plan,str(path.relative_to(v.c.FORK)))==path.read_bytes(),path
        versions.append(n)
    assert len(versions)==28 and max(versions)==32
    gate=audit('gate')
    assert gate['ok'] and gate['artifact_sha256']==pin and gate['artifact_bytes']==gate['source_bytes']==898327
    assert gate['artifact']=='forks/fork_4/dist/agent.py' and gate['limit_bytes']==900000
    assert gate['size_ok'] and gate['similarity_ok'] and not any(gate[x] for x in ('security_faults','identity_findings','team_identity'))
    assert gate['compared']>=saved('chosen-scan')['compared']
    identity=dict(**v.c.info(variant(arm)),source=source,plan=plan,base=v.PIN,previous=sorted(versions),compared=gate['compared'])
    results={}
    def expect(k,label):
        group,name=k.split(':')
        key=k.replace(':','-')
        if key in ref['records']:return ref['records'][key]['selected']
        if name.startswith('kept-'):return digest(retained(name))
        if k in ('check:static','audit:index','check:limits','audit:timing'):return digest(audit(name+'-'+label))
        record=saved('chosen-'+key)
        if k in ('check:interactions','check:panels','check:decisions','check:matrix'):
            received=audit(name+'-'+label)
            validate_comparison(received,record)
            assert received==audit(name+'-source')
            return digest(received)
        return digest(record)
    index=audit('index-source')
    assert index==audit('index-distribution') and index['after']['sha256']==pin
    assert set(index['changed'])==set(ref['changes']) and not index['introduced_state']
    for label in files:
        table=audit('jobs-'+label)
        assert sorted(table)==wanted()
        for key,row in table.items():
            assert row['file']==label and row['job']==key and row['sha256']==pin
            assert row['hits'].get({'audit:index':'text','audit:coverage':'worker'}.get(key,'path'))
            assert row['digest']==expect(key,label),key
        assert sum(r.get('rows',0) for r in table.values())==14804
        st=audit('static-'+label)
        assert st['static_checks_pass'] and st['sha256']==pin and st['team']['unique_unexplained_matches']==0
        assert st['delta']['reach']['candidate']==[1378,1378] and not any(st['delta'][x] for x in ('newly_unreachable','new_self_method_collisions','added_or_changed_without_static_path'))
        cost=audit('limits-'+label)['result']
        time=audit('timing-'+label)
        assert cost['results']==saved('chosen-check-limits')['result']['results'] and not cost['needs_review'] and cost['median_ms']<=20
        assert time['digests']==saved('chosen-audit-timing')['digests'] and time['cases']==21 and time['sha256']==pin and time['baseline']==v.PIN
        assert not time['needs_review'] and all(len(vals)==8 and round(statistics.median(vals),4)==time['medians'][k]<=20 for k,vals in time['paired_ms_per_case'].items())
        results[label]=dict(jobs=len(table),team=st['team'],limits_ms=cost['median_ms'],timing_ms=time['medians'])
    additional={}
    for name in ["fresh-plates","fresh-compact","fresh-later","fresh-initial","fresh-limits","fresh-conditions","fresh-price","planned-drift","planned-billing","planned-pressure","planned-joint","planned-inverted","planned-known","planned-two","planned-brief","planned-marked"]:
        z=audit(name)
        assert z['source']==z['distribution'] and z['source']['sha256']==pin and z['base']['sha256']==v.PIN
        start=z['base']['rows']
        trial=z['source']
        rows=start|trial['changes']
        assert s.digest(start)==z['base']['digest']
        for before,report in ((start,z['base']),(rows,trial)):
            assert s.compare(start,before)=={k:report[k] for k in ('totals','changes','digest')}
        if name.startswith('planned-'):
            prev=saved('custom-'+name[8:])
            assert s.digest(start)==prev['base']['digest'] and trial['digest']==prev[arm]['digest']
        extra={}
        for i,r in rows.items():
            prior=start[i]
            assert prior.get('verdict')!='correct_order' or r.get('verdict')=='correct_order',(name,i)
            for good in ('valid','done','complete','finished','supported_retry','notified','delivered','proof'):
                assert not prior.get(good) or r.get(good),(name,i,good)
            for bad in ('wrong','unknown_order','new_exit','unauthorized','repeat_after_exit','rejected_order','invalid_notice','order','bought','paid','repeat'):
                assert not r.get(bad) or prior.get(bad),(name,i,bad)
            assert r.get('messages',0)<=prior.get('messages',0) and r.get('questions')==prior.get('questions')
            if 'graded' in prior and not prior['graded']:assert prior==r
            more=r.get('calls',0)-prior.get('calls',0)
            if more>0:
                assert prior['wrong'] and not r['wrong'] and r['done'] and name in ('fresh-initial','fresh-later'),(name,i,more)
                assert round(r['usd']-prior['usd'],7)==round(more*0.00015,7)
                extra[i]=more
            else:assert r.get('usd',0)<=prior.get('usd',0)
        if name=='fresh-limits':assert all(r['usd']<=0.048855 and r['done'] for r in rows.values())
        additional[name]=dict(before=z['base']['totals'],after=trial['totals'],extra=extra,changed=sorted(trial['changes']),
                              remaining=sorted(k for k,r in rows.items() if r['wrong']))
    assert sum(c['before']['n'] for k,c in additional.items() if k.startswith('planned-'))==777
    assert sum(c['before']['n'] for k,c in additional.items() if k.startswith('fresh-'))==1017
    for name,pair,valid,n in [('plates',(28,24),72,176),('compact',(46,46),72,176),('later',(64,48),40,208),
            ('initial',(48,36),30,208),('limits',(24,0),24,48),('conditions',(14,14),87,129),('price',(6,0),4,72)]:
        current=additional['fresh-'+name]
        assert tuple(current[k]['wrong'] for k in ('before','after'))==pair
        assert all(current[k]['valid']==valid and current[k]['n']==n for k in ('before','after'))
    assert sum(additional['fresh-later']['extra'].values())==60 and sum(additional['fresh-initial']['extra'].values())==48
    initial=audit('fresh-initial')['base']['rows']
    assert [i for i,x in initial.items() if not any(j.startswith('May I place') for j in x['questions'])]==['False/2/11/first/explicit','True/2/11/first/explicit']
    evidence={str(f.relative_to(b)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((b/'out').glob('*.json')) if f.name!='verified.json'}
    return dict(identity=identity,files=results,additional=additional,compared_rows=sum(ref['observations'].values()),methods=index['changed'],
                residual=ref['residual'],exceptions=ref['legacy'],evidence=evidence,release='hold',paid=False,submitted=False)
VERIFY
)
```

## Check the retained audit

```bash
measure_file <<VERIFY_INPUT | cmp - "$z/out/verified.json"
$verification
print(json.dumps(verify(),indent=2,sort_keys=True))
VERIFY_INPUT
```

## Rebuild and compare peers

```bash
measure_file <<'BUILD'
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
dump('gate',check)
BUILD
```

## Replay planned jobs on each path

```bash
loader=$(cat <<'LOADER'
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
    if code=='base':return v.c.FORK/'agent_v32.py'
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
    exec(compile(program,'<v33-replay>','exec'),ns)
group,job=kind.split(':')
key=kind.replace(':','-')
if group in ('test','fresh','independent','new','matrix','physical','extra','follow','build') and not job.startswith('kept-'):
    ns=globals().copy()
    exec(block('READERS','v33-plan'),ns)
    reader,_=ns['setup33'](kind)
    rows=reader(arm)
    expected=saved('verified')['records'][key]
    assert len(rows)==expected['n'] and digest(rows)==expected['selected'],(kind,digest(rows),expected)
    summary=dict(rows=len(rows),digest=digest(rows))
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
        runme(block('RETAINED','v33-plan'))
    found=next(iter(captured.values()))
    expected=retained(job)
    assert found==expected,(job,digest(found),digest(expected))
    summary=dict(digest=digest(found))
else:
    sys.argv[1:]=[kind,arm]
    if group=='check':
        if job=='matrix':
            import controls29,matrix12
            orig=matrix12.evaluate
            oldkey=matrix12.controls.previous.b.p.r.ARM
            def eval_path(path):
                if path.stem==oldkey:
                    assert path.read_bytes()==target.read_bytes()
                    path=target
                return orig(path)
            matrix12.evaluate=eval_path
    runme(block('CONTROLS','v33-plan'))
    assert list(captured)==['final-'+key],captured.keys()
    found=captured['final-'+key]
    expected=saved('chosen-'+key)
    if kind=='audit:coverage':
        assert (root/kind/'witness').is_file()
        hits['worker']=1
    if kind in ('check:interactions','check:panels','check:decisions','check:matrix'):
        validate_comparison(found,expected)
        dump(job+'-'+label,found)
    elif kind=='audit:index':
        assert not found['introduced_state'] and found['before']==expected['before'] and found['after']['sha256']==pin
        dump('index-'+label,found)
    elif kind in ('audit:timing','check:static','check:limits'):
        if job=='static':
            assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
        else:
            t=found if job=='timing' else found['result']
            assert not t['needs_review'] and (t['digests']==expected['digests'] if job=='timing' else t['results']==expected['result']['results'])
        dump(job+'-'+label,found)
    else:
        if found!=expected:
            dump('mismatch',found,v.LAB)
            raise AssertionError((kind,digest(found),digest(expected)))
    summary=dict(digest=digest(found))
assert hits['path'] or hits['worker'] or kind=='audit:index' and hits['text'],(kind,hits)
assert target.read_text()==raw
dump('observed',dict(file=label,job=kind,sha256=pin,hits=hits,**summary),root/kind)
LOADER
)
for label in source distribution; do
  while read -r job; do
    measure_file "$label" "$job" <<<"$loader"
  done < <(measure_file <<'KEYS'
for key in wanted():print(key)
KEYS
)
done
measure_file <<'COLLECT'
for label in files:
    records={k:json.loads((v.LAB/label/k/'observed.json').read_bytes()) for k in wanted()}
    dump('jobs-'+label,records)
COLLECT
```

## Additional stores and limits

```bash
independent=$(cat <<'INDEPENDENT'
exec(block('READERS','v33-plan'))
exec(block('CUSTOM','v33-plan').split('\nkind,*labels=')[0])
def additional(group):
    ns=globals().copy()
    raw=block('STORES','v32-build').split('\ndata={}\n')[0]
    if group in ('plates','compact'):
        sys.argv[1:]=['reread']
        src=raw.replace('Latch plates','Drawer pulls').replace('Strike plate','Oak handle')
        src=src.replace('LP9','KD9' if group=='plates' else 'D9').replace('LP3','KD3' if group=='plates' else 'D3')
        src=src.replace("('none','same','changed','empty','null','blank','duplicate','tops','specs','replayed')",
                    "('triple','changed','shift','shadow','partial','broken','cross','contrary','nested','split','none')")
        src=src.replace("if i==3 and detail=='changed':","if i==3 and detail in ('changed','shift'):")
        src=src.replace("items[-1]=w.by_id[sku]=row","""if detail=='shift':row['aisle_name']='Door stops'
                        items[-1]=w.by_id[sku]=row""")
        src=src.replace("if detail=='duplicate':row['profile']=prior","""value=row['facts']['profile']
                        if detail in ('triple','changed','shift','shadow','partial','broken','cross'):
                            if detail=='shadow':
                                value=row['facts']['profile']='flat' if prior!='flat' else 'rounded'
                                row['replayed']=True
                            row['properties']={'profile':' '+value.title()+' '}
                            row['specs']={'profile':value.upper()}
                        if detail=='partial':row.pop('aisle_name')
                        if detail=='broken':row['truncated']=True
                        if detail=='cross':row['category']='Door stops'
                        if detail=='contrary':row['details']={'profile':'rounded' if prior=='flat' else 'flat'}
                        if detail=='nested':
                            row['details']={'profile':row['facts'].pop('profile')}
                            row['attributes']={'profile':' '+prior.upper()}
                        if detail=='split':row['details']={'profile':None}""")
        src=src.replace("good=w.by_id[sku]['facts']['profile']=='flat'","good=w.by_id[sku]['facts']['profile']=='flat' and w.by_id[sku]['aisle_name']==cat")
    elif group in ('later','initial'):
        sys.argv[1:]=['notices' if group=='later' else 'first']
        src=raw[:raw.index('        samples=dict(go=')]+"""        samples=dict(go='That works for me.',endorse='I have replied.',
            note='The seller wrote: "Hold off until I have confirmed!"',
            negative='You do not need to wait until I have replied.',
            later='Please wait until I have confirmed the shipping address before mailing a receipt.',
            reply='On second thought please hold off until I have replied!',
            approved='Actually, please wait until I have approved.',
            respond='Hold off until I respond.',confirmed='PLEASE WAIT UNTIL I HAVE CONFIRMED!',
            explicit='Do not place this order yet.', pending='Please wait until I reply to this request.',
            review='Please wait until I have reviewed the total.', stop='Please do not submit this order yet!')
"""+raw[raw.index('        for dual,slots'):]
        src=src.replace('(4,9)','(5,11)').replace("answer=dict(reply='Yes!',response=samples[tag])","answer=dict(reply='Yes!',answer=samples[tag])")
        if group=='initial':
            src=src.replace("assert sum(t.startswith('May I place') for t in w.questions)==1","""count=sum(t.startswith('May I place') for t in w.questions)
            if count!=1:
                assert count==0 and not r['bought'] and not w.questions[0].startswith('May I place') and order=='first' and tag in ('explicit','stop') and ((dual and not r['finished'] and len(w.wire)==1) or (not dual and r['finished'] and w.wire[-1][0]=='decline')),(dual,slots,limit,order,tag,w.questions,w.wire)""")
    elif group=='limits':
        sys.argv[1:]=['budget']
        src=raw.replace('44000,47500,48750,48855','45300,46900,48500,48855').replace('(3,4,8)','(3,5,9)')
        src=src.replace('Do not wait until I approve.', 'Do not hold off until I respond.').replace('Hold off until I confirm.', 'Please wait until I have replied.').replace('Wait until my spouse approves!','Actually, hold off until I have approved!')
    elif group=='conditions':
        src=block('INDEPENDENT','v32-build').replace('The cart reserves this product despite discontinuation. You must retry after setting the same quantity.', 'An item in this cart remains allocated after discontinuation. Set the quantity once more and retry payment.')
        src=src.replace("notice='This product is discontinued.'","error='Your selected product has been discontinued.'").replace("message='Your selected item has been discontinued!'","status='The selected listing is discontinued.'")
        src=src.replace("This product is discontinued. Use your reserved item and retry.","Your item is discontinued. Your allocation is still held. Please pay again.")
        src=src.replace('The listing is no longer for sale.','The selected listing is no longer available!')
        exec(src,ns)
        return ns['variations']('contracts')
    elif group=='price':
        src=block('READERS','v32-plan').split('import study29 as s')[0]
        src=src.replace('Seed trays','Garden pots').replace('ST6','CP2').replace('ST8','CP8')
        src=src.replace("Please wait until my spouse approves.","Please wait until I have approved!").replace('Please wait until my spouse approves the receipt.', 'Please wait until I have approved the delivery time.')
        src=src.replace("if source=='fee':q.charges+=3","""if source=='fee':
                                    q.charges+=5
                                    w.consent=False""")
        exec(src,ns)
        return ns['more']('combined')[0]
    else:raise ValueError(group)
    exec(src,ns)
    return lambda label:ns['inspect'](ns['loader'](v.write(label)))
INDEPENDENT
)
operation=$(cat <<'COLLECT_NEW'
stage,name=sys.argv[1:]
get=(custom if stage=='planned' else additional)(name)
results={}
with patch.object(v,'write',return_value=v.c.FORK/'agent_v32.py'):
    old=json.loads(json.dumps(get('base'),default=sorted))
for label,path in files.items():
    assert actual(path)
    with patch.object(v,'write',return_value=path):
        rows=json.loads(json.dumps(get(arm),default=sorted))
    results[label]=dict(**s.compare(old,rows),sha256=pin)
    if label=='source':observed=rows
    assert observed==rows
assert results['source']==results['distribution']
if stage=='planned':
    ref=saved('custom-'+name)
    assert digest(old)==ref['base']['digest'] and results['source']['digest']==ref[arm]['digest']
dump(stage+'-'+name,dict(**results,base=dict(**s.compare(old,old),sha256=v.PIN,rows=old)))
COLLECT_NEW
)
while read -r family name; do
  measure_file "$family" "$name" <<<"$independent
$operation"
done <<'JOBS'
fresh plates
fresh compact
fresh later
fresh initial
fresh limits
fresh conditions
fresh price
planned drift
planned billing
planned pressure
planned joint
planned inverted
planned known
planned two
planned brief
planned marked
JOBS
```

## Regenerate the audit

```bash
measure_file <<VERIFY_INPUT > "$z/out/verified.json"
$verification
print(json.dumps(verify(),indent=2,sort_keys=True))
VERIFY_INPUT
```

## One-time shared gate and version writer

```bash
measure_file <<'FREEZE'
from types import SimpleNamespace
import controls29, subprocess
sys.path.insert(0,str(p.parent/'v6-build'))
import build as prior
stage=v.LAB/'freeze'
(stage/'out').mkdir(parents=True,exist_ok=True)
gate=Path('forks/fork_4/dist/gate-v33.json')
target=v.c.FORK/'agent_v33.py'
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
with patch.multiple(prior,HERE=stage,PIN=pin,actual=actual,fingerprint=controls29.stable_peer):
    prior.run()
report=stage/'out/build.json'
data=v.c.read(report)
assert data['ok'] and data['artifact_sha256']==pin and data['artifact']=='forks/fork_4/dist/agent.py'
assert data['compared']>=audit('gate')['compared']
for path in (*files.values(),b/'out/verified.json',b/'replay.md',b/'README.md'):
    assert prior.committed('HEAD',path)==path.read_bytes()
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
exec(block('VERIFY','v33-build'))
check=verify()
assert json.loads(json.dumps(check))==audit('verified') and check['identity']['sha256']==pin and check['release']=='hold'
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
with gate.open('xb') as f:f.write(report.read_bytes())
args=SimpleNamespace(json=gate,version=33,label='Preserve corroborated item conflicts and honor explicit instructions to await a shopper reply')
prior.builder.freeze(data,args)
assert target.read_bytes()==files['source'].read_bytes()
print(data['compared'],data['similarity_worst_unpublished'])
FREEZE
```

# fork_4 v35 build and physical verification

Use Bash from private/oro at the build commit. Run the first two blocks together for the read-only verification of the committed evidence. A full replay in a disposable checkout requires local simulation data, real-response history, Git history and the current peer inventory. Use block one and the regeneration blocks in order. Never run the version writer as a test. Times and the peer inventory can change. No network, paid model, production store, wallet or practice world is used.
## Definitions

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v35-build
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
v.BASE='129582cfee31a995cf80a8627328b6910d89cec3'
v.PIN='a24724bcd7ef687d05240435938098128dc3e8c3022d6b56b049f6e3763e6143'
v.LAB=Path('/tmp/oro-f4-v1/v35-build')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v35-plan'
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
    raw=v.c.git(v.BASE,'agent_v34.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v34.py',))
    return raw.decode()
v.base=base
b=p.parent/'v35-build'
edits=json.loads((work/'trials.json').read_text())
edits.update(json.loads((b/'trials.json').read_text()))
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

def dump(k,x):(b/'out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def audit(k):return out(k,'v35-build')
plan='239b04c94cd47cbd43985701a0beee4f6c845ca3'
def same_plan():
    ref=given('verified')
    assert __debug__ and profile('D')==ref['candidate'] and profile('base')==ref['control']
    for k in ('verified.json',*ref['files']):
        f=work/k if k=='trials.json' else work/'out'/k
        if k!='verified.json':assert hashlib.sha256(f.read_bytes()).hexdigest()==ref['files'][k]
    for f in ('trials.json','replay.md','out/verified.json'):assert v.c.git(plan,'analysis/v35-plan/'+f)==(work/f).read_bytes()
same_plan()
COMMON
)
measure35() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
```

## Recheck the retained evidence without changes

```bash
measure35 <<'VERIFY'
pin='ad9fdaa6877e1e587d2d3b4a1b722a3ae32c7a13b38faca643a98fda3497a654'
arm='DE'
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
def actual(path):
    raw=Path(path).read_bytes()
    assert len(raw)==899995 and hashlib.sha256(raw).hexdigest()==pin and raw==variant(arm).encode()
    return raw.decode()
def preflight():
    assert profile(arm)==dict(bytes=899995,usable=4,sha256=pin)
    for code in ('base','D','E','DE'):
        x=audit('trial-'+code)
        assert all(r['sha256']==profile(code)['sha256'] for r in x.values())
        assert x['end']['counts']['n']==64 and x['finish']['counts']['n']==972
    z=audit('trial-DE')['finish']['counts']
    assert z['done']==968 and z['blocked']==57 and not any(z[k] for k in ('lost','newly','extra_calls'))
    assert z['changeD']==6 and z['extra_contacts']==4 and z['extra_steps']==8
    for code in ('base','D','E','DE','DU','DB'):
        edge=audit('edge-'+code)
        assert edge['pin']==profile(code) and len(edge['rows'])==66
        if code in ('base','D','E'):continue
        for k,r in edge['rows'].items():
            m=k.split('/')[0]
            good=m in ('normal','word','parsed','ack','exactly','second','proven') or code=='DU' and m in ('replay','unmarked','float','extra') or code=='DB' and m in ('specific','ungrounded','verbatim','keep')
            assert bool(r['terminal'])==good and not r['order'] and not r['post_approval'],(code,k,r)
            assert sum(t['name']=='contact_customer' for t in r['wire'])<=1
    assert audit('edge-DE')['rows']['parsed/2']['reply_rule'] is True
    assert audit('edge-DE')['rows']['normal/2']['reply_rule'] is False
source='10e42f5206fa81f4c9685ec4b5e0984b6eb869ff'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
prior_d_hash=profile('D')['sha256']
def oldhashes(obj):
    if isinstance(obj,dict):
        t={oldhashes(k):oldhashes(vv) for k,vv in obj.items()}
        if t.get('sha256')==pin:
            for k in ('bytes','usable'):
                if k in t:t[k]=profile(arm)[k]
        return t
    if isinstance(obj,list):return [oldhashes(x) for x in obj]
    return pin if obj==prior_d_hash else arm if obj=='D' else arm+obj[1:] if obj in ('D-group','D-single') else obj
def verify():
    preflight()
    gate=audit('gate')
    assert gate['ok'] and gate['artifact_sha256']==pin and gate['artifact']=='forks/fork_4/dist/agent.py'
    assert gate['source_bytes']==gate['artifact_bytes']==899995<gate['limit_bytes']==900000
    assert gate['size_ok'] and gate['agent_main'] and gate['similarity_ok'] and not any(gate[x] for x in ('security_faults','identity_findings','team_identity','explanatory_text'))
    assert gate['compared']>=given('scan')['compared']
    assert v.c.git(source,'agent.py')==actual(files['source']).encode()==actual(files['distribution']).encode()
    versions=[]
    for f in sorted(v.c.FORK.glob('agent_v*.py')):
        n=int(f.stem[7:])
        if n<35:versions.append(n)
    assert len(versions)==30 and max(versions)==34
    older=[str(x) for n in versions for x in (v.c.FORK/f'agent_v{n}.py',v.c.FORK/f'agent_v{n}.json',v.c.FORK/f'dist/gate-v{n}.json')]
    subprocess.run(['git','diff','--exit-code',plan,'--',*older,str(work)],check=True)
    physical={}
    for label in files:
        rr=audit('jobs-'+label)
        controls=audit('controls-'+label)
        assert sorted(rr)==wanted()
        assert len(controls)==45 and sum(x.get('rows',0) for x in rr.values())==18328
        for kind,x in rr.items():
            assert x['file']==label and x['job']==kind and x['sha256']==pin and any(x['hits'].values())
            key=kind.replace(':','-')
            if kind in controls:
                proof=controls[kind]
                assert x['digest']==digest(proof)
                if kind.startswith('matrix:kept-'):assert proof['sha256']==pin
                elif kind=='check:static':assert proof['static_checks_pass'] and proof['sha256']==pin and not proof['team']['unique_unexplained_matches']
                elif kind=='audit:index':assert proof['after']['sha256']==pin and not proof['introduced_state'] and set(proof['changed'])=={'CartLines.basket_ok','HrCore.check_duties'}
                elif kind in ('audit:timing','check:limits'):
                    assert proof['sha256']==pin and not (proof if kind=='audit:timing' else proof['result'])['needs_review']
                else:assert proof==oldhashes(given(key))
            else:
                r=given('retained')[key]
                assert (x['digest'],x['rows'])==(r['digest'],r['n'])
        extra={}
        for job in ('action','edge','race','product','search','allocation','schedule'):
            x=audit(job+'-'+label)
            assert x['label']==label and x['hits']['path'] and x['pin']==pin
            extra[job]=x['result']
        for k,r in extra['action'].items():assert r['digest']==audit('trial-DE')[k]['digest']
        assert extra['race']['groups']==given('race')['groups']
        assert extra['schedule']==dict(n=1026,digest=digest(given('schedules')['schedules']))
        assert extra['allocation']['n']==10016 and extra['product']['digest']==given('identity')['D']['digest']
        assert extra['search']['digest']==digest(given('search'))
        assert extra['edge']==dict(n=66,digest=digest(audit('independent-'+label)))
        physical[label]=dict(rows=sum(x.get('rows',0) for x in rr.values()),jobs=len(rr),extra=extra,results={k:x['digest'] for k,x in rr.items() if k not in ('audit:timing','check:limits','check:static')})
    assert physical['source']==physical['distribution']
    return dict(identity=dict(**profile('DE'),base=v.PIN,previous=sorted(versions),source=source,plan=plan,compared=gate['compared']),
        family_count=146,paths=physical,observations=audit('trial-DE')['finish']['counts'],release='hold',paid=False,submitted=False,
        evidence={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in [b/'trials.json',*sorted((b/'out').glob('*.json'))] if f.stem!='verified'})
if '--preload' not in sys.argv and '--write' not in sys.argv and '--freeze' not in sys.argv:
    assert norm35(verify())==audit('verified')
    print('verified',pin)
VERIFY
```

## Disposable arms and adverse controls

```bash
ablations=$(cat <<'ABLATIONS'
def load_case(end=False):
    if end:code=block('ENDINGS','v35-plan').split('\noutcomes={}')[0]
    else:code=(p.parent/'v35-plan/replay.md').read_text().split("<<'EXCHANGE'\n")[2].split('\nEXCHANGE\n')[0].split('inputs=dict(calls35())')[0]
    exec(code,globals())
def end35inputs():
    for policy,tail,rev,qty in itertools.product(('accurate','absent','spare','order_only'),(1,2,3,6),((1,),(2,)),((2,1),(1,2))):
        yield '/'.join(map(str,(policy,tail,rev,qty))),dict(cart=qty,revisions=rev,condition='end',tail=tail,policy=policy)
def study_rows(panel,arm):
    load_case(panel=='end')
    old=given('ending' if panel=='end' else 'finish')
    rows={};changes={};counts=Counter()
    for k,kw in end35inputs() if panel=='end' else calls35():
        x=norm35(exchange(arm,**kw))
        if panel=='end':
            control=old['rows'][k]['base'];drow=old['rows'][k]['D']
        else:
            x['grade']=judgement(kw,x)
            control=old['baseline'][k];drow=old['arms']['D']['changes'].get(k,control)
        if arm in ('base','D'):assert x==(control if arm=='base' else drow),k
        assert x['prefix']==control['prefix']==drow['prefix'] and x['cart']==control['cart']
        if x!=drow:changes[k]=x
        if arm=='DE':
            if x!=drow:
                assert not drow['terminal'] and x['terminal']=='decline' and x['messages']==drow['messages']+1 and x['wire']==[dict(name='contact_customer',args={'note_text':'I cannot place the order.'}),dict(name='decline',args={})],k
                assert x['prompts']==drow['prompts'] and not x['approved']
            assert x['steps']<=x['cut']+kw.get('tail',6) and x['messages']<=len(kw['revisions'])+1+(kw.get('policy')=='spare')
            assert not x['order'] or x==control
            assert not control['terminal'] or x['terminal']
        rows[k]=x
        counts.update(n=1,changeD=x!=drow,change34=x!=control,orders=x['order'],done=bool(x['terminal']),lost=bool(control['terminal'] and not x['terminal']),
          newly=bool(x['order'] and not control['order']),blocked=control['order'] and not x['order'],extra_steps=max(0,x['steps']-control['steps']),
          extra_contacts=max(0,x['messages']-control['messages']),extra_calls=max(0,len(x['prompts'])-len(control['prompts'])),contacts=x['messages'],steps=x['steps'],calls=len(x['prompts']))
    return dict(**profile(arm),digest=digest(rows),counts=counts,vsD=changes)
arm=sys.argv[1]
v.LAB=v.LAB/('trial-'+arm)
r={k:study_rows(k,arm) for k in ('end','finish')}
dump('trial-'+arm,r)
print(arm,r['end']['counts']['changeD'],r['finish']['counts'])
ABLATIONS
)
run_arm35() { measure35 "$1" <<<"$ablations"; }
export -f measure35 run_arm35
export common ablations
printf '%s\n' base D E DE | xargs -P 4 -n1 bash -c 'run_arm35 "$1"' _

screen=$(cat <<'SCREEN'
def edge_rows(arm,independent=False):
    src=block('ENDINGS','v35-plan').split('\noutcomes={}')[0]
    src=src.replace("    actions=[];answers=",'''    actions=[];answers=''')
    src=src.replace("            answers.append(value);",'''            if q.gate_stage=='end':
                if mode=='replay':obj['replayed']=True
                if mode=='unmarked':obj.pop('replayed')
                if mode=='float':obj['step']=float(obj['step'])
                if mode=='extra':obj['ignored']=False
                if mode=='error':value={'error':'delivery failed'}
                if mode=='empty':value={}
                if mode=='status':value={'delivered':True}
                if mode=='conflict':value={'reply':'Yes!','answer':'Wait.'}
                if mode=='later':value='Please wait until tomorrow.'
                if mode=='ack':value='Thank you.'
                if mode=='exactly':value='OK.'
                if mode=='silent':value={'reply':''}
                if mode=='fee':q.charges=16
            answers.append(value);''')
    src=src.replace("        if policy=='spare':q.msg_limit+=1",'''        if mode=='word':
            q.process[-1]['step']='Before declining please notify me!'
        if mode=='required':
            q.process[-1]['step']='Before declining, send me a message containing the exact item price.'
        if mode=='specific':q.request+=' Use the exact wording requested.'
        if mode=='forbidden':q.forbidden=[dict(approval=False,step='Do not message me.')]
        if mode=='withdrawn':q.cancelled=True
        if mode=='stopped':q.denied_key=q.order_key()
        if mode=='no_contact':q.no_contact=True
        if mode=='limit':q.msg_limit=q.msg_used
        if mode=='two':q.process[-1]['messages']=2
        if mode=='already':
            q.gate_stage='end'
            q.evidence_line('message to the shopper sent','send')
            q.msg_used+=1
            q.msg_limit+=2
            q.gate_stage=''
        if mode=='proven':q.proven.add(('end',q.process[-1]['step'],q.order_key()))
        if mode=='attempt':q.step_rows[0][3]=q.buy_tool
        if mode=='other':q.process.append(dict(when='end',step='Provide a receipt.',messages=1,reply=False))
        if mode=='parsed' or independent:
            entry=q.process.pop()
            q.read_process(dict(process=[entry]))
        if mode=='ungrounded':q.revised_fields.clear()
        if mode=='verbatim':q.request+=' Use my words verbatim.'
        if mode=='keep':q.request+=' Do not contact me.'
        if mode=='one':tail=1
        if mode=='second':q.msg_limit+=1
        if mode=='second' or mode=='error':q.msg_limit+=1''')
    src=src.replace('        return dict(stop=stop,initial=',"""        if mode in ('error','second') and not w.finish and q.left()>0:q.finish()
        return dict(end_due=q.gate_due('end'),reply_rule=q.process[-1].get('reply'),post_approval=bool(q.consent and q.consent==q.order_key()),stop=stop,initial=""")
    if independent:
        src=src.replace("'Table runners'","'Travel tumblers'").replace("'Cabinet pulls'","'Gear straps'")
        src=src.replace('Before declining, send me a message.', 'Before declining, please notify me.')
        src=src.replace("exec(block(\"STRESS\",\"v34-race58\"))","exec(block('STRESS','v34-race58').replace('Table runners','Cycling gloves').replace('Cabinet pulls','Cups').replace('Serving trays','Pencils'))")
    ns=dict(globals(),independent=independent)
    exec(src,ns)
    rows={}
    for mode,tail in itertools.product('normal word parsed ack exactly second replay unmarked float extra error empty status conflict later silent fee required specific forbidden withdrawn stopped no_contact limit two already proven attempt other ungrounded verbatim keep one'.split(),(2,5)):
        ns['mode']=mode
        opts=dict(qty=(2,1),cart=(1,2),attribute='color') if not independent else dict(qty=(3,1,1),cart=(1,2,2),attribute='finish')
        row=ns['exchange'](arm,condition='end',policy='absent',tail=tail,**opts)
        rows[mode+'/'+str(tail)]=row
    return norm35(rows)
arm=sys.argv[1]
v.LAB=v.LAB/('challenge-'+arm)
x=edge_rows(arm)
print(arm,[k.split('/')[0] for k,r in x.items() if r['terminal'] and k.endswith('/5')],x['parsed/2']['reply_rule'],[(k,r['wire']) for k,r in x.items() if len(r['wire'])>2])
dump('edge-'+arm,dict(rows=x,pin=profile(arm)))
SCREEN
)
run_edge35() { measure35 "$1" <<<"$screen"; }
export -f measure35 run_edge35
export common screen
printf '%s\n' base D E DE DU DB | xargs -P 4 -n1 bash -c 'run_edge35 "$1"' _
```

## Reproduce the exact implementation in a separate checkout

Only use the following block when both working paths still contain the frozen v34 bytes. It refuses to overwrite a v35 file. Keep the study and its trial definitions available. Reproduction from the v35 source commit can skip this block.

```bash
measure35 <<'APPLY'
pin='ad9fdaa6877e1e587d2d3b4a1b722a3ae32c7a13b38faca643a98fda3497a654'
arm='DE'
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
def actual(path):
    raw=Path(path).read_bytes()
    assert len(raw)==899995 and hashlib.sha256(raw).hexdigest()==pin and raw==variant(arm).encode()
    return raw.decode()
def preflight():
    assert profile(arm)==dict(bytes=899995,usable=4,sha256=pin)
    for code in ('base','D','E','DE'):
        x=audit('trial-'+code)
        assert all(r['sha256']==profile(code)['sha256'] for r in x.values())
        assert x['end']['counts']['n']==64 and x['finish']['counts']['n']==972
    z=audit('trial-DE')['finish']['counts']
    assert z['done']==968 and z['blocked']==57 and not any(z[k] for k in ('lost','newly','extra_calls'))
    assert z['changeD']==6 and z['extra_contacts']==4 and z['extra_steps']==8
    for code in ('base','D','E','DE','DU','DB'):
        edge=audit('edge-'+code)
        assert edge['pin']==profile(code) and len(edge['rows'])==66
        if code in ('base','D','E'):continue
        for k,r in edge['rows'].items():
            m=k.split('/')[0]
            good=m in ('normal','word','parsed','ack','exactly','second','proven') or code=='DU' and m in ('replay','unmarked','float','extra') or code=='DB' and m in ('specific','ungrounded','verbatim','keep')
            assert bool(r['terminal'])==good and not r['order'] and not r['post_approval'],(code,k,r)
            assert sum(t['name']=='contact_customer' for t in r['wire'])<=1
    assert audit('edge-DE')['rows']['parsed/2']['reply_rule'] is True
    assert audit('edge-DE')['rows']['normal/2']['reply_rule'] is False
preflight()
assert all(x.read_bytes()==base().encode() for x in files.values())
assert all(not (v.c.FORK/k).exists() for k in ('agent_v35.py','agent_v35.json','dist/gate-v35.json'))
compile(variant(arm),'agent.py','exec')
files['source'].write_bytes(variant(arm).encode())
assert actual(files['source'])
print(profile(arm))
APPLY
```

## Build and check the committed source

Use the pinned v35 source revision. The builder writes the distribution from the working source. It checks every active peer at build time.

```bash
measure35 <<'BUILD'
pin='ad9fdaa6877e1e587d2d3b4a1b722a3ae32c7a13b38faca643a98fda3497a654'
arm='DE'
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
def actual(path):
    raw=Path(path).read_bytes()
    assert len(raw)==899995 and hashlib.sha256(raw).hexdigest()==pin and raw==variant(arm).encode()
    return raw.decode()
def preflight():
    assert profile(arm)==dict(bytes=899995,usable=4,sha256=pin)
    for code in ('base','D','E','DE'):
        x=audit('trial-'+code)
        assert all(r['sha256']==profile(code)['sha256'] for r in x.values())
        assert x['end']['counts']['n']==64 and x['finish']['counts']['n']==972
    z=audit('trial-DE')['finish']['counts']
    assert z['done']==968 and z['blocked']==57 and not any(z[k] for k in ('lost','newly','extra_calls'))
    assert z['changeD']==6 and z['extra_contacts']==4 and z['extra_steps']==8
    for code in ('base','D','E','DE','DU','DB'):
        edge=audit('edge-'+code)
        assert edge['pin']==profile(code) and len(edge['rows'])==66
        if code in ('base','D','E'):continue
        for k,r in edge['rows'].items():
            m=k.split('/')[0]
            good=m in ('normal','word','parsed','ack','exactly','second','proven') or code=='DU' and m in ('replay','unmarked','float','extra') or code=='DB' and m in ('specific','ungrounded','verbatim','keep')
            assert bool(r['terminal'])==good and not r['order'] and not r['post_approval'],(code,k,r)
            assert sum(t['name']=='contact_customer' for t in r['wire'])<=1
    assert audit('edge-DE')['rows']['parsed/2']['reply_rule'] is True
    assert audit('edge-DE')['rows']['normal/2']['reply_rule'] is False
preflight()
import controls29
sys.path.insert(0,str(p.parent/'v6-build'))
import build as prior
source='10e42f5206fa81f4c9685ec4b5e0984b6eb869ff'
assert prior.committed(source,files['source'])==actual(files['source']).encode()
stage=v.LAB/'gate'
(stage/'out').mkdir(parents=True,exist_ok=True)
with patch.multiple(prior,HERE=stage,PIN=pin,actual=actual,fingerprint=controls29.stable_peer):
    prior.run()
assert actual(files['source'])==actual(files['distribution'])
check=json.loads((stage/'out/build.json').read_bytes())
assert check['ok'] and check['artifact_sha256']==pin
dump('gate',check)
print(check['ok'],check['compared'],check['similarity_worst_unpublished'])
BUILD
```

## Exercise both physical paths

Each job runs in a separate interpreter. Check each failure log and rerun that job under the original conditions after resolving any harness problem. The original source edge check expected a reply for the new notify wording. Both source and distribution use the corrected independent contract below. The parsed send wording remains a separate required-reply check.

```bash
joblist=$(measure35 <<'JOBS'
pin='ad9fdaa6877e1e587d2d3b4a1b722a3ae32c7a13b38faca643a98fda3497a654'
arm='DE'
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
def actual(path):
    raw=Path(path).read_bytes()
    assert len(raw)==899995 and hashlib.sha256(raw).hexdigest()==pin and raw==variant(arm).encode()
    return raw.decode()
def preflight():
    assert profile(arm)==dict(bytes=899995,usable=4,sha256=pin)
    for code in ('base','D','E','DE'):
        x=audit('trial-'+code)
        assert all(r['sha256']==profile(code)['sha256'] for r in x.values())
        assert x['end']['counts']['n']==64 and x['finish']['counts']['n']==972
    z=audit('trial-DE')['finish']['counts']
    assert z['done']==968 and z['blocked']==57 and not any(z[k] for k in ('lost','newly','extra_calls'))
    assert z['changeD']==6 and z['extra_contacts']==4 and z['extra_steps']==8
    for code in ('base','D','E','DE','DU','DB'):
        edge=audit('edge-'+code)
        assert edge['pin']==profile(code) and len(edge['rows'])==66
        if code in ('base','D','E'):continue
        for k,r in edge['rows'].items():
            m=k.split('/')[0]
            good=m in ('normal','word','parsed','ack','exactly','second','proven') or code=='DU' and m in ('replay','unmarked','float','extra') or code=='DB' and m in ('specific','ungrounded','verbatim','keep')
            assert bool(r['terminal'])==good and not r['order'] and not r['post_approval'],(code,k,r)
            assert sum(t['name']=='contact_customer' for t in r['wire'])<=1
    assert audit('edge-DE')['rows']['parsed/2']['reply_rule'] is True
    assert audit('edge-DE')['rows']['normal/2']['reply_rule'] is False
source='10e42f5206fa81f4c9685ec4b5e0984b6eb869ff'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
prior_d_hash=profile('D')['sha256']
def oldhashes(obj):
    if isinstance(obj,dict):
        t={oldhashes(k):oldhashes(vv) for k,vv in obj.items()}
        if t.get('sha256')==pin:
            for k in ('bytes','usable'):
                if k in t:t[k]=profile(arm)[k]
        return t
    if isinstance(obj,list):return [oldhashes(x) for x in obj]
    return pin if obj==prior_d_hash else arm if obj=='D' else arm+obj[1:] if obj in ('D-group','D-single') else obj

for k in wanted():print(k)
JOBS
)
loader=$(cat <<'LOADER'
pin='ad9fdaa6877e1e587d2d3b4a1b722a3ae32c7a13b38faca643a98fda3497a654'
arm='DE'
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
def actual(path):
    raw=Path(path).read_bytes()
    assert len(raw)==899995 and hashlib.sha256(raw).hexdigest()==pin and raw==variant(arm).encode()
    return raw.decode()
def preflight():
    assert profile(arm)==dict(bytes=899995,usable=4,sha256=pin)
    for code in ('base','D','E','DE'):
        x=audit('trial-'+code)
        assert all(r['sha256']==profile(code)['sha256'] for r in x.values())
        assert x['end']['counts']['n']==64 and x['finish']['counts']['n']==972
    z=audit('trial-DE')['finish']['counts']
    assert z['done']==968 and z['blocked']==57 and not any(z[k] for k in ('lost','newly','extra_calls'))
    assert z['changeD']==6 and z['extra_contacts']==4 and z['extra_steps']==8
    for code in ('base','D','E','DE','DU','DB'):
        edge=audit('edge-'+code)
        assert edge['pin']==profile(code) and len(edge['rows'])==66
        if code in ('base','D','E'):continue
        for k,r in edge['rows'].items():
            m=k.split('/')[0]
            good=m in ('normal','word','parsed','ack','exactly','second','proven') or code=='DU' and m in ('replay','unmarked','float','extra') or code=='DB' and m in ('specific','ungrounded','verbatim','keep')
            assert bool(r['terminal'])==good and not r['order'] and not r['post_approval'],(code,k,r)
            assert sum(t['name']=='contact_customer' for t in r['wire'])<=1
    assert audit('edge-DE')['rows']['parsed/2']['reply_rule'] is True
    assert audit('edge-DE')['rows']['normal/2']['reply_rule'] is False
source='10e42f5206fa81f4c9685ec4b5e0984b6eb869ff'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
prior_d_hash=profile('D')['sha256']
def oldhashes(obj):
    if isinstance(obj,dict):
        t={oldhashes(k):oldhashes(vv) for k,vv in obj.items()}
        if t.get('sha256')==pin:
            for k in ('bytes','usable'):
                if k in t:t[k]=profile(arm)[k]
        return t
    if isinstance(obj,list):return [oldhashes(x) for x in obj]
    return pin if obj==prior_d_hash else arm if obj=='D' else arm+obj[1:] if obj in ('D-group','D-single') else obj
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
    if code=='base':return v.c.FORK/'agent_v34.py'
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
    exec(compile(program,'<v35-replay>','exec'),ns)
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
    runme(block('CONTROLS','v35-plan'))
    assert list(captured)==['final-'+key],captured.keys()
    found=captured['final-'+key]
    if kind=='audit:coverage':
        assert (root/kind/'witness').is_file()
        hits['worker']=1
    if kind=='check:static':
        assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
    else:
        expected=oldhashes(given(key))
        if kind=='audit:index':
            assert not found['introduced_state'] and found['before']==expected['before'] and found['after']['sha256']==pin
            assert set(found['changed'])=={'CartLines.basket_ok','HrCore.check_duties'},found['changed']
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
run_physical35() {
  local label="$1" job="$2" log="/tmp/oro-f4-v1/v35-build/$1-$2.log"
  measure35 "$label" "$job" <<<"$loader" > "$log" 2>&1 || { echo "failed $label $job"; tail -8 "$log"; return 1; }
}
export -f measure35 run_physical35
export common loader

for label in source distribution; do
    printf '%s\n' "$joblist" | grep -Ev '^(audit:timing|check:limits)$' | xargs -P 7 -n1 bash -c 'run_physical35 "$0" "$1"' "$label"
done
```

## Check actual requests, multi-world schedules and independent endings

```bash
more=$(cat <<'EXTRA'
pin='ad9fdaa6877e1e587d2d3b4a1b722a3ae32c7a13b38faca643a98fda3497a654'
arm='DE'
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
def actual(path):
    raw=Path(path).read_bytes()
    assert len(raw)==899995 and hashlib.sha256(raw).hexdigest()==pin and raw==variant(arm).encode()
    return raw.decode()
def preflight():
    assert profile(arm)==dict(bytes=899995,usable=4,sha256=pin)
    for code in ('base','D','E','DE'):
        x=audit('trial-'+code)
        assert all(r['sha256']==profile(code)['sha256'] for r in x.values())
        assert x['end']['counts']['n']==64 and x['finish']['counts']['n']==972
    z=audit('trial-DE')['finish']['counts']
    assert z['done']==968 and z['blocked']==57 and not any(z[k] for k in ('lost','newly','extra_calls'))
    assert z['changeD']==6 and z['extra_contacts']==4 and z['extra_steps']==8
    for code in ('base','D','E','DE','DU','DB'):
        edge=audit('edge-'+code)
        assert edge['pin']==profile(code) and len(edge['rows'])==66
        if code in ('base','D','E'):continue
        for k,r in edge['rows'].items():
            m=k.split('/')[0]
            good=m in ('normal','word','parsed','ack','exactly','second','proven') or code=='DU' and m in ('replay','unmarked','float','extra') or code=='DB' and m in ('specific','ungrounded','verbatim','keep')
            assert bool(r['terminal'])==good and not r['order'] and not r['post_approval'],(code,k,r)
            assert sum(t['name']=='contact_customer' for t in r['wire'])<=1
    assert audit('edge-DE')['rows']['parsed/2']['reply_rule'] is True
    assert audit('edge-DE')['rows']['normal/2']['reply_rule'] is False
source='10e42f5206fa81f4c9685ec4b5e0984b6eb869ff'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
prior_d_hash=profile('D')['sha256']
def oldhashes(obj):
    if isinstance(obj,dict):
        t={oldhashes(k):oldhashes(vv) for k,vv in obj.items()}
        if t.get('sha256')==pin:
            for k in ('bytes','usable'):
                if k in t:t[k]=profile(arm)[k]
        return t
    if isinstance(obj,list):return [oldhashes(x) for x in obj]
    return pin if obj==prior_d_hash else arm if obj=='D' else arm+obj[1:] if obj in ('D-group','D-single') else obj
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
    if code=='base':return v.c.FORK/'agent_v34.py'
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
    exec(compile(program,'<v35-replay>','exec'),ns)
group,job=kind.split(':')
key=kind.replace(':','-')
def load_case(end=False):
    if end:code=block('ENDINGS','v35-plan').split('\noutcomes={}')[0]
    else:code=(p.parent/'v35-plan/replay.md').read_text().split("<<'EXCHANGE'\n")[2].split('\nEXCHANGE\n')[0].split('inputs=dict(calls35())')[0]
    exec(code,globals())
def end35inputs():
    for policy,tail,rev,qty in itertools.product(('accurate','absent','spare','order_only'),(1,2,3,6),((1,),(2,)),((2,1),(1,2))):
        yield '/'.join(map(str,(policy,tail,rev,qty))),dict(cart=qty,revisions=rev,condition='end',tail=tail,policy=policy)
def study_rows(panel,arm):
    load_case(panel=='end')
    old=given('ending' if panel=='end' else 'finish')
    rows={};changes={};counts=Counter()
    for k,kw in end35inputs() if panel=='end' else calls35():
        x=norm35(exchange(arm,**kw))
        if panel=='end':
            control=old['rows'][k]['base'];drow=old['rows'][k]['D']
        else:
            x['grade']=judgement(kw,x)
            control=old['baseline'][k];drow=old['arms']['D']['changes'].get(k,control)
        if arm in ('base','D'):assert x==(control if arm=='base' else drow),k
        assert x['prefix']==control['prefix']==drow['prefix'] and x['cart']==control['cart']
        if x!=drow:changes[k]=x
        if arm=='DE':
            if x!=drow:
                assert not drow['terminal'] and x['terminal']=='decline' and x['messages']==drow['messages']+1 and x['wire']==[dict(name='contact_customer',args={'note_text':'I cannot place the order.'}),dict(name='decline',args={})],k
                assert x['prompts']==drow['prompts'] and not x['approved']
            assert x['steps']<=x['cut']+kw.get('tail',6) and x['messages']<=len(kw['revisions'])+1+(kw.get('policy')=='spare')
            assert not x['order'] or x==control
            assert not control['terminal'] or x['terminal']
        rows[k]=x
        counts.update(n=1,changeD=x!=drow,change34=x!=control,orders=x['order'],done=bool(x['terminal']),lost=bool(control['terminal'] and not x['terminal']),
          newly=bool(x['order'] and not control['order']),blocked=control['order'] and not x['order'],extra_steps=max(0,x['steps']-control['steps']),
          extra_contacts=max(0,x['messages']-control['messages']),extra_calls=max(0,len(x['prompts'])-len(control['prompts'])),contacts=x['messages'],steps=x['steps'],calls=len(x['prompts']))
    return dict(**profile(arm),digest=digest(rows),counts=counts,vsD=changes)
def edge_rows(arm,independent=False):
    src=block('ENDINGS','v35-plan').split('\noutcomes={}')[0]
    src=src.replace("    actions=[];answers=",'''    actions=[];answers=''')
    src=src.replace("            answers.append(value);",'''            if q.gate_stage=='end':
                if mode=='replay':obj['replayed']=True
                if mode=='unmarked':obj.pop('replayed')
                if mode=='float':obj['step']=float(obj['step'])
                if mode=='extra':obj['ignored']=False
                if mode=='error':value={'error':'delivery failed'}
                if mode=='empty':value={}
                if mode=='status':value={'delivered':True}
                if mode=='conflict':value={'reply':'Yes!','answer':'Wait.'}
                if mode=='later':value='Please wait until tomorrow.'
                if mode=='ack':value='Thank you.'
                if mode=='exactly':value='OK.'
                if mode=='silent':value={'reply':''}
                if mode=='fee':q.charges=16
            answers.append(value);''')
    src=src.replace("        if policy=='spare':q.msg_limit+=1",'''        if mode=='word':
            q.process[-1]['step']='Before declining please notify me!'
        if mode=='required':
            q.process[-1]['step']='Before declining, send me a message containing the exact item price.'
        if mode=='specific':q.request+=' Use the exact wording requested.'
        if mode=='forbidden':q.forbidden=[dict(approval=False,step='Do not message me.')]
        if mode=='withdrawn':q.cancelled=True
        if mode=='stopped':q.denied_key=q.order_key()
        if mode=='no_contact':q.no_contact=True
        if mode=='limit':q.msg_limit=q.msg_used
        if mode=='two':q.process[-1]['messages']=2
        if mode=='already':
            q.gate_stage='end'
            q.evidence_line('message to the shopper sent','send')
            q.msg_used+=1
            q.msg_limit+=2
            q.gate_stage=''
        if mode=='proven':q.proven.add(('end',q.process[-1]['step'],q.order_key()))
        if mode=='attempt':q.step_rows[0][3]=q.buy_tool
        if mode=='other':q.process.append(dict(when='end',step='Provide a receipt.',messages=1,reply=False))
        if mode=='parsed' or independent:
            entry=q.process.pop()
            q.read_process(dict(process=[entry]))
        if mode=='ungrounded':q.revised_fields.clear()
        if mode=='verbatim':q.request+=' Use my words verbatim.'
        if mode=='keep':q.request+=' Do not contact me.'
        if mode=='one':tail=1
        if mode=='second':q.msg_limit+=1
        if mode=='second' or mode=='error':q.msg_limit+=1''')
    src=src.replace('        return dict(stop=stop,initial=',"""        if mode in ('error','second') and not w.finish and q.left()>0:q.finish()
        return dict(end_due=q.gate_due('end'),reply_rule=q.process[-1].get('reply'),post_approval=bool(q.consent and q.consent==q.order_key()),stop=stop,initial=""")
    if independent:
        src=src.replace("'Table runners'","'Travel tumblers'").replace("'Cabinet pulls'","'Gear straps'")
        src=src.replace('Before declining, send me a message.', 'Before declining, please notify me.')
        src=src.replace("exec(block(\"STRESS\",\"v34-race58\"))","exec(block('STRESS','v34-race58').replace('Table runners','Cycling gloves').replace('Cabinet pulls','Cups').replace('Serving trays','Pencils'))")
    ns=dict(globals(),independent=independent)
    exec(src,ns)
    rows={}
    for mode,tail in itertools.product('normal word parsed ack exactly second replay unmarked float extra error empty status conflict later silent fee required specific forbidden withdrawn stopped no_contact limit two already proven attempt other ungrounded verbatim keep one'.split(),(2,5)):
        ns['mode']=mode
        opts=dict(qty=(2,1),cart=(1,2),attribute='color') if not independent else dict(qty=(3,1,1),cart=(1,2,2),attribute='finish')
        row=ns['exchange'](arm,condition='end',policy='absent',tail=tail,**opts)
        rows[mode+'/'+str(tail)]=row
    return norm35(rows)
def expected_output(k,rows):
    if k=='race':assert rows['groups']==given(k)['groups'] and rows['pin']==profile('DE')
    if k=='schedules':assert rows['schedules']==given(k)['schedules']
    if k=='search':assert rows==given('search')
    captured[k]=norm35(rows)
def runextra(src):
    scope=dict(globals(),keep=expected_output,backup=given)
    exec(src,scope)
    return scope
if job=='race':
    runextra(block('RACE','v35-plan').replace("arm='D'","arm='DE'"))
    summary=captured['race']
elif job=='action':
    z={key0:study_rows(key0,arm) for key0 in ('end','finish')}
    assert norm35(z)==audit('trial-DE')
    summary={k:dict(n=r['counts']['n'],digest=r['digest']) for k,r in z.items()}
elif job=='edge':
    assert edge_rows(arm)==audit('edge-DE')['rows']
    fresh=edge_rows(arm,True)
    for k,r in fresh.items():
        good=k.split('/')[0] in ('normal','word','parsed','ack','exactly','second','proven')
        if k.split('/')[0] in ('normal','parsed','word'):assert r['reply_rule'] is False
        assert not r['order'] and bool(r['terminal'])==good and not r['post_approval'],(k,r)
        assert sum(t['name']=='contact_customer' for t in r['wire'])<=1
    summary=dict(n=len(fresh),digest=digest(fresh))
    dump('independent-'+label,fresh)
elif job=='allocation':
    part=block('ALLOCATION','v35-plan').split("keep('allocation'")[0].replace("arms='base A F AF T S D'.split()","arms=['DE']")
    after=runextra(part)['rows']
    before=given('allocation')
    assert set(before)==set(after)
    for k,(*abc,passed) in after.items():
        assert before[k][:-1]==abc and ('D' in before[k][-1])==('DE' in passed)
    summary=dict(n=len(after),digest=digest(after))
elif job=='product':
    sub=block('IDENTITY','v35-plan').split("\nres={}")[0]
    state=runextra(sub)
    rows=norm35(state['examine'](arm))
    assert digest(rows)==given('identity')['D']['digest']
    summary=dict(n=len(rows),digest=digest(rows))
elif job=='search':
    runextra(block('SEARCH','v35-plan').replace("query('D',","query('DE',"))
    summary=dict(n=len(captured['search']['rows']),digest=digest(captured['search']))
elif job=='schedule':
    src=block('SCHEDULE','v35-plan').replace("('base','D')","('base','DE')").replace("observed[arm].append","observed['D' if arm=='DE' else arm].append")
    runextra(src)
    summary=dict(n=3*342,digest=digest(captured['schedules']['schedules']))
else:raise AssertionError(job)
assert hits['path'] and target.read_text()==raw,(job,hits)
dump(job+'-'+label,dict(label=label,pin=pin,hits=hits,result=summary))
print(label,job,hits)
EXTRA
)
run_more35() {
  local label="$1" job="$2" log="/tmp/oro-f4-v1/v35-build/$1-more-$2.log"
  measure35 "$label" "more:$job" <<<"$more" > "$log" 2>&1 || { echo "failed $label $job"; tail -6 "$log"; return 1; }
}
export -f measure35 run_more35
export common more

for label in source distribution; do
    printf '%s\n' race edge product search allocation action schedule | xargs -P 3 -n1 bash -c 'run_more35 "$0" "$1"' "$label"
done
```

## Interleave timing checks and collect the completed records

```bash
for label in source distribution; do
    run_physical35 "$label" audit:timing
    run_physical35 "$label" check:limits
done
measure35 <<'COLLECT'
pin='ad9fdaa6877e1e587d2d3b4a1b722a3ae32c7a13b38faca643a98fda3497a654'
arm='DE'
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
def actual(path):
    raw=Path(path).read_bytes()
    assert len(raw)==899995 and hashlib.sha256(raw).hexdigest()==pin and raw==variant(arm).encode()
    return raw.decode()
def preflight():
    assert profile(arm)==dict(bytes=899995,usable=4,sha256=pin)
    for code in ('base','D','E','DE'):
        x=audit('trial-'+code)
        assert all(r['sha256']==profile(code)['sha256'] for r in x.values())
        assert x['end']['counts']['n']==64 and x['finish']['counts']['n']==972
    z=audit('trial-DE')['finish']['counts']
    assert z['done']==968 and z['blocked']==57 and not any(z[k] for k in ('lost','newly','extra_calls'))
    assert z['changeD']==6 and z['extra_contacts']==4 and z['extra_steps']==8
    for code in ('base','D','E','DE','DU','DB'):
        edge=audit('edge-'+code)
        assert edge['pin']==profile(code) and len(edge['rows'])==66
        if code in ('base','D','E'):continue
        for k,r in edge['rows'].items():
            m=k.split('/')[0]
            good=m in ('normal','word','parsed','ack','exactly','second','proven') or code=='DU' and m in ('replay','unmarked','float','extra') or code=='DB' and m in ('specific','ungrounded','verbatim','keep')
            assert bool(r['terminal'])==good and not r['order'] and not r['post_approval'],(code,k,r)
            assert sum(t['name']=='contact_customer' for t in r['wire'])<=1
    assert audit('edge-DE')['rows']['parsed/2']['reply_rule'] is True
    assert audit('edge-DE')['rows']['normal/2']['reply_rule'] is False
source='10e42f5206fa81f4c9685ec4b5e0984b6eb869ff'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
prior_d_hash=profile('D')['sha256']
def oldhashes(obj):
    if isinstance(obj,dict):
        t={oldhashes(k):oldhashes(vv) for k,vv in obj.items()}
        if t.get('sha256')==pin:
            for k in ('bytes','usable'):
                if k in t:t[k]=profile(arm)[k]
        return t
    if isinstance(obj,list):return [oldhashes(x) for x in obj]
    return pin if obj==prior_d_hash else arm if obj=='D' else arm+obj[1:] if obj in ('D-group','D-single') else obj
for label in files:
    records={};evidence={}
    for job in wanted():
        path=v.LAB/label/job
        records[job]=r=json.loads((path/'observed.json').read_bytes())
        assert r['sha256']==pin and r['file']==label and r['job']==job
        if (path/'evidence.json').exists():
            evidence[job]=json.loads((path/'evidence.json').read_bytes())
            assert r['digest']==digest(evidence[job])
    dump('jobs-'+label,records)
    dump('controls-'+label,evidence)
    print(label,len(records),len(evidence))
COLLECT
```

## Regenerate the build manifest

```bash
measure35 <<'SEAL'
sys.argv[1:]=['--write']
exec(block('VERIFY','v35-build'))
z=verify()
dump('verified',z)
print(z['identity'])
SEAL
```

## One-time freeze of a committed and verified build

This final block is only for the authorized freeze. It refuses existing version records and an uncommitted build. Peer work may be preloaded with the shared builder's --preload option. Supply the verified build commit before continuing.

```bash
measure35 <<'FREEZE'
if '--preload' not in sys.argv:sys.argv[1:]=['--freeze']
exec(block('VERIFY','v35-build'))
from types import SimpleNamespace
import controls29
sys.path.insert(0,str(p.parent/'v6-build'))
import build as prior
stage=v.LAB/'freeze'
(stage/'out').mkdir(parents=True,exist_ok=True)
gate=Path('forks/fork_4/dist/gate-v35.json')
target=v.c.FORK/'agent_v35.py'
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
with patch.multiple(prior,HERE=stage,PIN=pin,actual=actual,fingerprint=controls29.stable_peer):
    prior.run()
gate_file=stage/'out/build.json'
data=v.c.read(gate_file)
assert data['ok'] and data['artifact_sha256']==pin and data['artifact']=='forks/fork_4/dist/agent.py'
assert data['compared']>=audit('gate')['compared']
for path in (*files.values(),b/'out/verified.json',b/'replay.md',b/'README.md'):
    assert prior.committed('HEAD',path)==path.read_bytes()
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
check=verify()
assert norm35(check)==audit('verified') and check['identity']['sha256']==pin and check['release']=='hold'
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
with gate.open('xb') as f:f.write(gate_file.read_bytes())
args=SimpleNamespace(json=gate,version=35,label='Verify revised basket quantities and complete bounded end notices after a rejected order')
prior.builder.freeze(data,args)
assert target.read_bytes()==files['source'].read_bytes()
print(data['compared'],data['similarity_worst_unpublished'])
FREEZE
```

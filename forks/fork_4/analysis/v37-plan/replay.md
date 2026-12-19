# Replaying the fork_4 v37 decision

Use the first two Bash blocks together from private/oro at the final planning commit to check the stored record. To reproduce experiments use a disposable checkout at that same revision, a fresh temporary lab, and the same shell for the other blocks. Keep assertions on. The [v36 build](../v36-build/README.md) and its historical dependencies must be available locally. Some tests use the archived v26 evaluation as read-only input. All model and store responses used for execution are local fixtures. No practice run, external inference, registration or installation is involved.

The trials are literal, ordered, single-match edits. The capacity pass also checks the syntax tree and recursively compares bytecode, constants, line and exception tables. Oversize trials appear only as offline controls. The two retained pre-correction trials intentionally fail the original shop digest check. Only their exact call-count delta is allowed by the separate verification below. The final candidate must pass the unmodified check. Recheck any scheduling-dependent mismatch without changing the loader or the expected output. Historical phase-order and retry records are preserved in the checkout. Do not synthesize intermittent failures. Peer counts and timings can change on regeneration.
## Definitions

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v37-plan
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
v.LAB=Path('/tmp/oro-f4-v1/v37-plan')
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
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent.py','dist/agent.py','agent_v36.py'))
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
COMMON
)
run37() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
```

## Verify the checked-in record

```bash
run37 <<'VERIFY'
arm='CVLGEJR'
final_arm='CVLGEJRTH'
early='CVLGEJ'
proof_base=proof('verified')['identity']['base']
def adapt(r):
    if isinstance(r,list):return [adapt(x) for x in r]
    if isinstance(r,dict):
        a={adapt(k):adapt(t) for k,t in r.items()}
        for k in ('bytes','usable'):
            if k in a and a.get('sha256') in (v.PIN,pin):a[k]=profile(tag if a['sha256']==pin else 'base')[k]
        return a
    return {'KNMXYZ':tag,'KNMXYZ-single':tag+'-single','KNMXYZ-group':tag+'-group',v.PIN:pin,proof_base:v.PIN}.get(r,r)

def inherited(tag,old):
    pin=profile(tag)['sha256']
    s=block('RETAINED','v35-plan')
    ns=dict(globals(),arm=tag,pin=pin)
    exec(s[s.index('def substitute'):s.index('m.read=')]+s[s.index('def compare_retained'):s.index("save('legacy-")],ns)
    prior=report('chosen-legacy')
    assert set(old)==set(prior) and len(old)==34
    for job,x in prior.items():
        row=old[job]
        if job!='kept-shop17' or tag==final_arm:
            ns['compare_retained'](job,x,row)
            continue
        assert not row['identical'] and row['sha256']==pin and digest(row['trial'])==row['result_sha256']
        expected=out('shop17','v22-plan')
        expected=norm35(expected)
        entry=expected['arms'].pop('OTPRADLHVY')
        assert entry['digest']==study('shop-base')['digest']
        entry.update(profile(tag),digest=study('shop-'+tag)['digest'])
        expected['arms'][tag]=entry
        assert row['trial']==expected
def verify37():
    global tag,pin
    assert v.c.git(v.BASE,'agent.py')==v.c.git(v.BASE,'dist/agent.py')==base().encode()
    assert proof('verified')['identity']['sha256']==v.PIN and study('capacity')['reference']==v.BASE
    pins=study('capacity')['pins']
    assert len(pins)==25 and all(profile(k)==x for k,x in pins.items())
    assert pins[arm]['sha256']=='c3040c5325c179e2e32d7fc07b342069d68a56fb2ab8ecd4df9d3995e7368bb6' and pins[arm]['bytes']==898636
    assert pins[final_arm]['sha256']=='d6a2a26354f2d9a004ee84ab14e51b68c1196cf7d39bcd26af032be039bd3fae' and pins[final_arm]['bytes']==899269
    assert len(study('coverage')['worlds'])==18 and sum(study('coverage')['mix']['three'].values())==816
    assert digest(given('historical'))==study('coverage')['source'] and len(study('coverage')['paired'])==29
    graph=study('dispatch')
    assert graph['base']['order']==graph['selected']['order'] and not graph['selected']['missing']
    for panel in ('nested','repeat','final-grid'):
        data=study(panel)
        for k,r in data['stats'].items():
            assert data['pins'][k]==pins[k]
            assert r['n']==342 and r['valid']==58 and r['wrong']==(12 if 'V' in k else 42)
            assert not any(r[m] for m in ['lost','lost_end','new','new_risk'])
    strata=study('strata-final')['stats']
    assert strata==study('strata')['stats']
    assert strata['nested']['wrong_before']==30 and not strata['nested']['wrong_after']
    assert (strata['all']['step_delta'],strata['all']['prompt_delta'],strata['all']['message_delta'])==(30,-30,-30)
    assert len(study('boundaries')['rows'])==232
    for k,pair in study('boundaries')['rows'].items():
        a,z=pair['base'],pair[arm]
        assert a['prefix']==z['prefix'] and not(z['order'] and not a['order']) and not(a['terminal'] and not z['terminal'])
        assert z==pair['CVEJR']==pair[early]
        final=pair[final_arm]
        assert final['wire']==z['wire'] and final['order']==z['order'] and final['terminal']==z['terminal']
        if k.endswith('/end'):assert a['order'] and not pair['CVLGE']['terminal'] and z['terminal']=='decline'
        if k.endswith('/matching'):assert a['order'] and z['order']
    for side in ('same','switched'):
        o=study('revisit-'+side)
        assert not o['lost'] and not o['ready'] and len(o['rows'])==18
    corrections=study('corrections')['rows']
    assert len(corrections)==132
    for k,pair in corrections.items():
        q,z=pair['base'],pair[arm]
        assert q['prefix']==z['prefix'] and q['terminal'] and z['terminal']
        assert z['order']==k.endswith('/restore') and z==pair['CVEJR']==pair[final_arm]
        if k.endswith('/moved/repeat'):assert pair[early]['order'] and not z['order']
    groups=study('grouped')
    assert len(groups['rows'])==192
    for k,pair in groups['rows'].items():
        x,y=pair['CVLGE'],pair[arm]
        assert not y['order'] and not y['consent_after'] and y==pair[early] and (not y['terminal'] or y['proof'] and not y['end_due'])
        z=pair[final_arm]
        assert y['terminal']==z['terminal'] and not z['order'] and not z['consent_after']
        if x['terminal']!=y['terminal']:
            assert k.split('/')[0] in ('clean','delivered') and y['terminal']=='decline' and y['grouped'] and y['offset']==1
    assert sum(x['new'] for x in groups['stats'].values())==8
    for f in (work/'out').glob('interval-*.json'):
        code=f.stem[9:]
        data=study(f.stem);q=data['stats']
        assert data['pin']==profile(code) and q['rows']==768 and q['prompts']==0
        assert q['added']==(48 if 'L' in code else 0) and q['ends']==(28 if 'L' in code else 24)
        assert q.get('local_block',0)==(4 if 'L' in code and 'G' not in code else 0)
    tails=study('tails')
    assert len(tails['rows'])==192
    for k,data in tails['rows'].items():
        old,new=data['base'],data[final_arm]
        if '/plain/' in k:assert old==new
        else:assert not new['order']
        if old['terminal'] and not new['terminal']:assert k.startswith('reply/wrong/') and old['order'] and new['end_due']
    assert tails['groups']['reply/wrong']['open_after_veto']==21 and not any(g['invalid_decline'] for g in tails['groups'].values())
    combined=study('combined-final')
    assert len(combined['rows'])==144
    for k,pair in combined['rows'].items():
        y,z=pair[arm],pair[final_arm]
        assert z==pair['CVLGEJRT'] and y==pair['CVLGEJRH'] and not z['order'] and not z['consent_after']
        assert not z['terminal'] or z['proof'] and not z['end_due']
        assert all(t['args']=={'note_text':'No order placed'} for t in z['wire'] if t['name']=='contact_customer')
    assert study('combined')['counts']['repeat']['other']==40 and combined['counts']['repeat']['other']==0
    assert study('specific-final')['profile']==pins[final_arm]
    assert study('lengths-final')['totals'][final_arm]['digest']==study('lengths')['totals']['LG']['digest']
    assert study('shop-'+final_arm)['rows']==study('shop-CVLGEJRH')['rows']==study('shop-base')['rows']
    assert study('shop-CVLGEJRT')['rows']==study('shop-'+arm)['rows']
    lengths=study('lengths')['totals']
    assert lengths['LG']['digest']==lengths[arm]['digest']
    assert [lengths[k]['counts']['ended'] for k in ('base',arm)]==[96,132]
    assert len(study('lengths')['changes'])==144
    assert {k:x['n'] for k,x in study('specific')['stats'].items()}==dict(search=84,allocation=10016,pages=108,product=210)
    before=study('shop-base')
    assert before['rows']==study('shop-C')['rows']==study('shop-CLG')['rows']
    assert len(before['rows'])==82 and sum(x['contacts'] for x in before['rows'].values())==40
    check=copy.deepcopy(before['rows'])
    for row in check.values():
        trace=row['trace']
        if row['contacts']:trace['current_supply_reply']=trace.get('current_supply_reply',0)+row['contacts']
    assert check==study('shop-CV')['rows']==study('shop-'+arm)['rows']==study('shop-'+early)['rows']
    allstats={}
    for tag in (early,arm,final_arm):
        pin=pins[tag]['sha256']
        deck=study('replay-'+tag)
        rr=deck['panels'];ctrl=deck['controls']
        assert rr.keys()==given('retained').keys() and len(rr)==146 and len(ctrl)==10
        assert sum(q['n'] for q in rr.values())==18328
        for k,q in rr.items():
            ref=results('replay-KNM')['panels'][k]
            assert q['sha256']==pin and (q['n'],q['digest'])==(ref['n'],ref['digest']) and q['digest']==q['expected'],k
        inherited(tag,deck['inherited'])
        for key,data in ctrl.items():
            expected=adapt(proof('controls-source')[key])
            if key=='audit:index':
                assert data['introduced_state']==['rejected_variant'] and data['after']['sha256']==pin
                assert sorted(data['changed']+data['added'])==graph['changes']
            elif key=='audit:timing':
                assert not data['needs_review'] and data['sha256']==pin and data['digests'][tag]==data['digests']['v36']
            elif key=='check:limits':
                assert not data['result']['needs_review'] and data['result']['results']==expected['result']['results']
            else:assert data==expected,key
        assert study('shape-'+tag)==results('shape-KNM')
        assert study('notice-'+tag)['groups']==results('notice-KNM')['groups']
        assert study('race-'+tag)['groups']==results('race-KNM')['groups']
        for k,x in study('action-'+tag).items():assert x==dict(results('action-KNM')[k],sha256=pin)
        plan=study('schedules-final' if tag==final_arm else 'schedules-selected' if tag==arm else 'schedules')['schedules']
        for name,run in plan.items():
            assert len(run['sequence'])==342 and len(set(run['sequence']))==342
            assert run['rows']['base']==given('schedules')['schedules'][name]['rows']['D']
            assert run['rows'][tag]==study('schedules')['schedules'][name]['rows'][early]
        g=study('scan-'+tag);o=study('origin-final' if tag==final_arm else 'origin-selected' if tag==arm else 'origin')
        assert g['ok'] and g['artifact_sha256']==o['sha256']==pin and g['compared']>=450
        assert o['static_checks_pass'] and not o['team']['unique_unexplained_matches']
        allstats[tag]=dict(families=len(rr),overlapping=18328,inherited_exact=34 if tag==final_arm else 33,shop_actions=82,extra_receipt_checks=0 if tag==final_arm else 40,
            controls=len(ctrl),compared=g['compared'],medians=ctrl['audit:timing']['medians'],limit=ctrl['check:limits']['result']['median_ms'])
    paths=[str(v.c.FORK/f) for f in ('agent.py','dist/agent.py','agent_v36.py','agent_v36.json','dist/gate-v36.json','analysis/v36-build')]
    subprocess.run(['git','diff','--exit-code',v.BASE,'--',*paths],check=True)
    evidence={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in [work/'trials.json',*sorted((work/'out').glob('*.json'))] if f.stem!='verified'}
    return dict(control=pins['base'],commit=v.BASE,selected=final_arm,candidate=pins[final_arm],retained=allstats,evidence=evidence,
                paid=False,submitted=False,installed=False,release='hold')
if sys.argv[1:]!=['--seal']:
    assert study('verified')==verify37()
    print('verified',v.BASE,profile(final_arm))
VERIFY
```

## Historical coverage, capacity, and dispatch

```bash
run37 <<'HISTORY'
from itertools import combinations
hist=given('historical')
assert len(hist)==540
cells=defaultdict(Counter)
worlds=defaultdict(Counter)
balances=defaultdict(Counter)
for i,t in hist.items():
    shape=str(t['shape'])
    width=t['width']
    hidden=any(l['hidden'] for l in t['lines'])
    approval=t['approval']
    multi=any(l['quantity']>1 for l in t['lines'])
    for k in ('all','mix/'+t['group'],f'procedures/{width}/{int(hidden)}/{int(approval)}',f'combined/{t["group"]}/{shape}/{int(multi)}/{int(hidden)}/{int(approval)}',f'units/{width}/{int(multi)}','properties/'+shape,'race/'+str(t['race'])):
        cells[k].update(n=1,passed=t['passed'])
        cells[k][t['state']]+=1
    worlds[t['family']][t['state']]+=1
assert len(worlds)==18
for chosen in combinations(worlds,3):
    score=sum(worlds[w]['correct_order']+worlds[w]['correct_decline'] for w in chosen)
    balances['three'][score]+=1
a=results('edits')['rows']; b=results('pairs')['tasks']
assert a.keys()==b.keys()
prefix={};groups=defaultdict(Counter)
for key,x in a.items():
    t=hist[key];pre=x['prior']; pair=b[key]; obs=pair['observed']
    assert pair['step']==pre['step'] and pair['outcome']==x['outcome']
    prior_questions=[q for q in t['questions'] if q[0]<pre['step']]
    assert all(q[0]<pre['step'] for q in prior_questions)
    age=pre['step']-max((q[0] for q in prior_questions),default=0) if prior_questions else None
    front=dict(age=age,match=obs['match'],move=obs['move'],approval=t['approval'],width=t['width'],room=pre['remaining'],prior=len(prior_questions),price=obs['price'],mix=t['group'])
    suffix=dict(outcome=x['outcome'],restored=x['restored'],after=x['tools'][2:])
    prefix[key]=dict(front=front,suffix=suffix)
    for k in ('decision/'+obs['match']+'/'+obs['price'],f'by-width/{t["width"]}/{obs["match"]}',f'by-approval/{int(t["approval"])}/{obs["match"]}',f'age/{age is not None and age<=3}/{obs["match"]}',f'late/{pre["remaining"]<=6}/{obs["match"]}',f'after/{bool(x["restored"])}/{any(q[0]>pre["step"] for q in t["questions"])}'):
        groups[k][x['outcome']]+=1
dump('coverage',dict(source=digest(hist),worlds=worlds,mix=balances,cells=cells,paired=prefix,groups=groups))
print(len(cells),len(worlds),list(sorted(balances['three']))[::len(balances['three'])-1],len(prefix))
print({k:dict(r) for k,r in groups.items() if k.endswith('/no') or k.startswith('after/')})
HISTORY
run37 <<'CAPACITY'
assert base().encode()==v.c.git(v.BASE,'agent.py')==v.c.git(v.BASE,'dist/agent.py')
assert proof('verified')['identity']['sha256']==v.PIN
assert space37(base())==variant('C') and v.c.equivalent(base(),variant('C'))
arms='base C L CL V CV VL CVL E CE VE CVE LG CLG VLG CVLG VLGE CVLGE CVEJ CVLGEJ CVEJR CVLGEJR CVLGEJRH CVLGEJRT CVLGEJRTH'.split()
for key in arms:
    compile(variant(key),'agent.py','exec')
    if 'C' in key:assert v.c.equivalent(variant(key),variant(key.replace('C','') or 'base'))
    if profile(key)['usable']>=0:assert v.write(key).read_text()==variant(key)
    print(key,profile(key))
dump('capacity',dict(reference=v.BASE,pins={k:profile(k) for k in arms},equivalent=[x for x in arms if 'C' in x]))
CAPACITY
run37 <<'DISPATCH'
src=block("DISPATCH","v36-plan").replace("resolution('KNM')","resolution('CVLGEJRTH')").replace("message_evidence amend","message_evidence same_variant switched_variant withdrawn current_supply_reply direct_result amend")
src=src.split('assert changes==')[0]+src[src.index("dump('dispatch'"):]
exec(src)
DISPATCH
```

## Factorial shopping controls and per-format action deltas

```bash
run37 <<'NESTED'
# V and its combinations without C exceed the build limit. Load it exclusively into the offline fixture.
write_under_limit=v.write
def fixture(arm,folder=None):
    if arm not in ('V','VL','VE','VLG','VLGE'):return write_under_limit(arm,folder)
    assert profile(arm)['usable']<0 and folder is None
    target=v.LAB/'ineligible'/(arm+'.py')
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(variant(arm))
    return target
v.write=fixture

src=block('SCHEMA','v35-plan').replace("arms='base W G WG D DW DG DWG'.split()","arms='base C V CV L CL VL CVL E CE VE CVE LG CLG VLG CVLG VLGE CVLGE CVEJ CVLGEJ'.split()").replace("assert norm35(b)==ref['base'] and norm35(obs['D'])==(ref['delta'] or ref['base']),tag","assert norm35(b)==(ref['delta'] or ref['base']),tag").replace("keep('schema'","keep('nested'")
exec(src)
NESTED
run37 <<'REPEAT'
# V and its combinations without C exceed the build limit. Load it exclusively into the offline fixture.
write_under_limit=v.write
def fixture(arm,folder=None):
    if arm not in ('V','VL','VE','VLG','VLGE'):return write_under_limit(arm,folder)
    assert profile(arm)['usable']<0 and folder is None
    target=v.LAB/'ineligible'/(arm+'.py')
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(variant(arm))
    return target
v.write=fixture

src=block('SCHEMA','v35-plan').replace("arms='base W G WG D DW DG DWG'.split()","arms='base CVEJR CVLGEJR'.split()").replace("assert norm35(b)==ref['base'] and norm35(obs['D'])==(ref['delta'] or ref['base']),tag","assert norm35(b)==(ref['delta'] or ref['base']),tag").replace("keep('schema'","keep('repeat'")
exec(src)
REPEAT
run37 <<'GRID'
# V and its combinations without C exceed the build limit. Load it exclusively into the offline fixture.
write_under_limit=v.write
def fixture(arm,folder=None):
    if arm not in ('V','VL','VE','VLG','VLGE'):return write_under_limit(arm,folder)
    assert profile(arm)['usable']<0 and folder is None
    target=v.LAB/'ineligible'/(arm+'.py')
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(variant(arm))
    return target
v.write=fixture

src=block('SCHEMA','v35-plan').replace("arms='base W G WG D DW DG DWG'.split()","arms='base CVLGEJRH CVLGEJRT CVLGEJRTH'.split()").replace("assert norm35(b)==ref['base'] and norm35(obs['D'])==(ref['delta'] or ref['base']),tag","assert norm35(b)==(ref['delta'] or ref['base']),tag").replace("keep('schema'","keep('final-grid'")
exec(src)
GRID
run37 <<'STRATA'
from ast import literal_eval
reference=given('alternate')['rows']
study0=study('nested')['changes']
t=study('repeat')['changes']
assert set(t)==set(reference)
stats=defaultdict(Counter)
changes={}
for k,r in reference.items():
    label,key,layout,qty,owner,cart,condition=k.split('/')
    before=r['delta'] or r['base']
    after=t[k].get('CVLGEJR',before)
    assert after==t[k].get('CVEJR',before)==study0[k].get('CVLGEJ',before)
    valid=qty==cart and condition=='plain'
    assert before['prefix']==after['prefix'] and not (after['order'] and not before['order'])
    if after!=before:
        changes[k]=dict(before=before['wire'],after=after['wire'],first=next((i for i,(l,r) in enumerate(itertools.zip_longest(before['wire'],after['wire'])) if l!=r),None))
    for g in ('all',layout,key,layout+'/'+key,'width/'+str(len(literal_eval(qty))),f'owner/{owner}','type/'+condition):
        stats[g].update(n=1,valid=valid and after['order'],wrong_before=not valid and before['order'],wrong_after=not valid and after['order'],
            gained=not before['order'] and after['order'],lost=valid and before['order'] and not after['order'],missing=bool(before['terminal'] and not after['terminal']),
            changes=after!=before,wire=after['wire']!=before['wire'],step_delta=after['steps']-before['steps'],message_delta=after['messages']-before['messages'],prompt_delta=len(after['prompts'])-len(before['prompts']))
dump('strata',dict(pin=profile('CVLGEJR'),stats=stats,changes=changes))
print(stats['all'])
print({k:(r['valid'],r['wrong_before'],r['wrong_after'],r['step_delta']) for k,r in stats.items() if '/' not in k or k.startswith('width/')})
STRATA
run37 <<'FINALSTRATA'
from ast import literal_eval
reference=given('alternate')['rows']
study0=study('nested')['changes']
t=study('final-grid')['changes']
assert set(t)==set(reference)
stats=defaultdict(Counter)
changes={}
for k,r in reference.items():
    label,key,layout,qty,owner,cart,condition=k.split('/')
    before=r['delta'] or r['base']
    after=t[k].get('CVLGEJRTH',before)
    assert after==t[k].get('CVLGEJRH',before)==t[k].get('CVLGEJRT',before)==study0[k].get('CVLGEJ',before)
    valid=qty==cart and condition=='plain'
    assert before['prefix']==after['prefix'] and not (after['order'] and not before['order'])
    if after!=before:
        changes[k]=dict(before=before['wire'],after=after['wire'],first=next((i for i,(l,r) in enumerate(itertools.zip_longest(before['wire'],after['wire'])) if l!=r),None))
    for g in ('all',layout,key,layout+'/'+key,'width/'+str(len(literal_eval(qty))),f'owner/{owner}','type/'+condition):
        stats[g].update(n=1,valid=valid and after['order'],wrong_before=not valid and before['order'],wrong_after=not valid and after['order'],
            gained=not before['order'] and after['order'],lost=valid and before['order'] and not after['order'],missing=bool(before['terminal'] and not after['terminal']),
            changes=after!=before,wire=after['wire']!=before['wire'],step_delta=after['steps']-before['steps'],message_delta=after['messages']-before['messages'],prompt_delta=len(after['prompts'])-len(before['prompts']))
dump('strata-final',dict(pin=profile('CVLGEJRTH'),stats=stats,changes=changes))
print(stats['all'])
print({k:(r['valid'],r['wrong_before'],r['wrong_after'],r['step_delta']) for k,r in stats.items() if '/' not in k or k.startswith('width/')})
FINALSTRATA
```

## Test case order with fresh and reused modules

```bash
run37 <<'ORDER'
src=block('SCHEDULE','v35-plan').replace("('base','D')","('base','CVLGEJ')").replace("refs[key]['base'] if arm=='base' else (refs[key]['delta'] or refs[key]['base'])","delta[key].get(arm,refs[key]['delta'] or refs[key]['base'])")
delta=study('nested')['changes']
exec(src)
ORDER
run37 <<'ORDER_R'
src=block('SCHEDULE','v35-plan').replace("('base','D')","('base','CVLGEJR')").replace("refs[key]['base'] if arm=='base' else (refs[key]['delta'] or refs[key]['base'])","delta[key].get(arm,refs[key]['delta'] or refs[key]['base'])")
delta=study('repeat')['changes']
exec(src.replace("keep('schedules',","keep('schedules-selected',"))
ORDER_R
run37 <<'ORDER_T'
src=block('SCHEDULE','v35-plan').replace("('base','D')","('base','CVLGEJRTH')").replace("refs[key]['base'] if arm=='base' else (refs[key]['delta'] or refs[key]['base'])","delta[key].get(arm,refs[key]['delta'] or refs[key]['base'])")
delta=study('final-grid')['changes']
exec(src.replace("keep('schedules',","keep('schedules-final',"))
ORDER_T
```

## Repeat, retract, restore, and vary ownership or inventory

```bash
run37 <<'DIRECT'
test=block('ALTERNATE','v35-plan').split('\nrows={}\nfor (inventory,attribute,')[0]
anchor="        for i,(r,n,c) in enumerate(zip(goods,qty,cart),1):"
assert test.count(anchor)==1
for regime in ('same','switched'):
    src=test.replace(anchor,"""        if regime=='switched':
            edit(goods[0]['id'],qty[0],'discard')
            edit('Alt'+goods[0]['id'],qty[0])
            q.act(q.roles['cart_view'],{})
        assert q.amend(('switch '+goods[0]['name']+' to '+original_value).lower())
        snapshots.append([list(q.revised_fields),sorted(q.replaced),bool(q.consent),q.version])
        for i,(r,n,c) in enumerate(zip(goods,qty,cart),1):""").replace("edit(r['id'],n,'discard')","edit(('Alt' if regime=='switched' and i==1 else '')+r['id'],n,'discard')")
    exec(src)
    obs={}
    for (inventory,attribute,original_value,updated_value),qty in itertools.product(samples,((1,),(2,1),(3,1,1))):
        k=str((inventory[0],qty))
        obs[k]={arm:exchange(arm,qty=qty,revisions=(1,),cart=qty,attribute=attribute,condition='wrong',layout='nested') for arm in ('base','CV','CVLGEJRTH')}
    assert all(r['CV']==r['CVLGEJRTH'] for r in obs.values())
    lost=[k for k,r in obs.items() if r['base']['order'] and not r['CVLGEJRTH']['order']]
    ready=[k for k,r in obs.items() if r['base']['ready'] and not r['CVLGEJRTH']['ready']]
    dump('revisit-'+regime,dict(rows=obs,lost=lost,ready=ready))
    print(regime,len(lost),len(ready),sum(x['base']['order'] for x in obs.values()),lost[:2])
DIRECT
run37 <<'LIVE'
s=block('ALTERNATE','v35-plan').split('\nrows={}\nfor (inventory,attribute,')[0]
s=s.replace("                if condition=='stale':","""                if answers:
                    value='switch '+goods[0]['name']+' to '+original_value
                    if correction=='other':value='switch '+goods[1]['name']+' to '+updated_value
                    if correction=='cached':obj['replayed']=True
                    if correction=='repeat':value='switch '+goods[0]['name']+' to '+updated_value
                if condition=='stale':""")
s=s.replace("            q.gate_stage='order'", """            if snapshots and stage=='moved':
                edit(goods[0]['id'],qty[0],'discard')
                edit('Alt'+goods[0]['id'],qty[0])
                q.act(q.roles['cart_view'],{})
            q.gate_stage='order' if not snapshots else 'choose'""")
s=s.replace("            q.act(q.ask_tool,q.message_args('May I place this order?'))","""            sent=q.act(q.ask_tool,q.message_args('Which option do you want?' if snapshots else 'May I place this order?'))
            assert sent and len(answers)==len(snapshots)+1""")
s=s.replace("edit(r['id'],n,'discard')","edit(('Alt' if stage=='moved' and i==1 else '')+r['id'],n,'discard')")
s=s.replace("        return dict(stop=stop,","        return dict(rejected=list(getattr(q,'rejected_variant',{})),stop=stop,")
exec(s)
scored={};groups=defaultdict(Counter)
for (inventory,attribute,original_value,updated_value),qty,stage,correction in itertools.product(samples,((1,),(2,1),(3,1,1)),('before','moved'),('restore','repeat','cached','other')):
    if correction=='other' and len(qty)<2:continue
    k='/'.join([inventory[0],str(qty),stage,correction])
    scored[k]=pair={arm:norm35(exchange(arm,qty=qty,revisions=(1,1),cart=qty,attribute=attribute,condition='wrong',layout='nested')) for arm in ('base','CVLGEJ','CVEJR','CVLGEJR','CVLGEJRTH')}
    left,right=pair['base'],pair['CVLGEJRTH']
    assert pair['CVEJR']==right
    assert left['prefix']==right['prefix']
    groups[stage+'/'+correction].update(n=1,control=left['order'],selected=right['order'],added=right['order'] and not left['order'],end_loss=bool(left['terminal'] and not right['terminal']),veto=bool(right['rejected']))
dump('corrections',dict(rows=scored,groups=groups))
print(len(scored),{k:(z['control'],z['selected'],z['veto'],z['end_loss']) for k,z in groups.items()})
LIVE
run37 <<'BOUNDARIES'
s=block('ALTERNATE','v35-plan').split('\nrows={}\nfor (inventory,attribute,')[0]
s=s.replace("                if condition=='stale':","""                if mode=='question':value+='?'
                if mode=='qualified':value+=' if possible'
                if mode=='restore' and answers:value='switch '+goods[n-1]['name']+' to '+original_value
                if mode=='mixed_reply':value={'reply':value,'answer':'Wait.'}
                if mode=='stale':obj['replayed']=True
                if mode=='no_marker':obj.pop('replayed')
                if condition=='stale':""")
s=s.replace("    w.case['products']=products;", """    first=products[0];clone=products[1];alternative=products[2]
    if mode=='top':clone[attribute]=updated_value
    if mode=='mixed':products.append(dict(first,id='Side',name='Notebook',category='Stationery',aisle_name='Stationery',facts={'pages':'96'}))
    if mode=='ambiguous':products.append(dict(first,id='Other',facts={attribute:original_value,'profile':updated_value}))
    if mode=='foreign':alternative['category']=alternative['aisle_name']='Home office'
    if mode=='price':clone['price']-=2
    if mode=='missing':clone['facts'].pop(attribute)
    if mode=='alias':clone['attributes']={attribute:updated_value}
    if mode=='matching':clone['facts'][attribute]=updated_value
    if mode=='null':clone['facts'][attribute]=None
    if mode=='many':alternative['facts']['profile']='new'
    if mode=='other':clone['facts']['profile']='different'
    if mode=='similar':alternative['facts'][attribute]+=' plus'
    if mode=='wrongkey':alternative['facts']={'profile':'flat','style':updated_value}
    if mode=='only':products.remove(alternative)
    if mode=='reused':alternative['replayed']=True
    if mode=='different_id':clone['id']='New'+first['id'];clone['brand']='Bay'
    if mode=='shared':
        old=q.basket_owners
        q.basket_owners=lambda i:[1,2] if i in (first['id'],clone['id']) else old(i)
    w.case['products']=products;""")
s=s.replace("            snapshots.append(","""            snapshots.append(""").replace("        if condition=='unknown':","""        if mode=='fee':q.charges=999
        if mode=='currency':q.money='EUR'
        if mode=='stock':q.rows[key]['stock_ok']=False
        if mode=='end':q.process.append(dict(when='end',step='Before declining, send me a message.',messages=1,reply=False))
        if mode=='option':q.options[key]=[('size','Large')]
        if condition=='unknown':""")
s=s.replace("        return dict(stop=stop,","        return dict(veto=sorted(getattr(q,'rejected_variant',{})),stop=stop,")
exec(s)
novel=[(['Ski gloves','Fuel containers','Safety vests'],'lining','wool','fleece'),
       (['Fruit juice','Baking trays','Cat treats'],'flavour','orange','blood orange'),
       (['Circuit modules','Plant pots','Air filters'],'voltage','low','high'),
       (['Paper rolls','Wrenches','Tea bags'],'pack','pair','dozen')]
observations={}
for (inventory,attribute,original_value,updated_value),qty,mode in itertools.product(novel,((2,1),(3,1,1)),('exact mixed price missing top ambiguous foreign alias matching null many other similar wrongkey only reused different_id shared stale no_marker question qualified mixed_reply restore fee stock currency end option').split()):
    key='/'.join([inventory[0],str(qty),mode])
    revisions=(1,1) if mode=='restore' else (1,)
    rows={a:norm35(exchange(a,qty=qty,revisions=revisions,cart=qty,attribute=attribute,condition='wrong',layout='nested')) for a in ('base','CVL','CVE','CVLGE','CVEJ','CVLGEJ','CVEJR','CVLGEJR','CVLGEJRTH')}
    observations[key]=rows
summaries=defaultdict(Counter)
for k,z in observations.items():
    left,right=z['base'],z['CVLGEJRTH']
    assert z['CVLGEJR']==z['CVLGEJ']==z['CVEJR']
    tag=k.split('/')[-1]
    summaries[tag].update(n=1,orders=left['order'],held=left['order'] and not right['order'],added=right['order'] and not left['order'],lost_end=bool(left['terminal'] and not right['terminal']),veto=bool(right['veto']),wire=left['wire']!=right['wire'],calls=len(right['prompts'])-len(left['prompts']))
    assert left['prefix']==right['prefix']
dump('boundaries',dict(pins={k:profile(k) for k in ('base','CVL','CVE','CVLGE','CVEJ','CVLGEJ','CVEJR','CVLGEJR','CVLGEJRTH')},groups=summaries,rows=observations))
print('boundaries',len(observations),{k:(z['held'],z['lost_end'],z['added']) for k,z in summaries.items() if z['wire'] or z['lost_end'] or z['added']})
BOUNDARIES
```

## Compare grouped observations and compact interfaces

```bash
run37 <<'GROUPS'
s=block('ALTERNATE','v35-plan').split('\nrows={}\nfor (inventory,attribute,')[0]
s=s.replace("            return SimpleNamespace(data=dict(observations=", """            if mode=='partial_group':parts[-1]['observation']={}
            if mode=='bad_id':parts[-1]['observation']['id']='different'
            if mode=='cached_group':return SimpleNamespace(data=dict(observations=[r['observation'] for r in parts],step=body['step']+len(parts)-1,finished=False,replayed=True))
            if mode=='extra_group':return SimpleNamespace(data=dict(observations=[r['observation'] for r in parts],step=body['step']+len(parts)-1,finished=False,replayed=False,extra=True))
            return SimpleNamespace(data=dict(observations=""")
s=s.replace("        return SimpleNamespace(data=obj)", """            if q.gate_stage=='end':
                if mode=='cached':obj['replayed']=True
                if mode=='unmarked':obj.pop('replayed')
                if mode=='prior':obj['step']-=1
                if mode=='fraction':obj['step']=float(obj['step'])
                if mode=='extra':obj['cost']=0
                if mode=='unused':q.env.unused=1
                if mode=='gap':q.env.read_extra=9
                if mode=='moved':q.charges=12
                if mode=='clipped':obj['observation']={'reply':'Yes!','truncated':True}
                if mode=='timeout':obj['observation']={'error':'timeout'}
                if mode=='hold':obj['observation']={'reply':'Wait.'}
                if mode=='text':obj['observation']={'delivered':'true'}
                if mode=='one':obj['observation']={'delivered':1}
                if mode in ('delivered','required','notify'):obj['observation']={'delivered':True}
                if mode=='merge':obj['observation']={'reply':'Yes!','answer':'Stop.'}
        return SimpleNamespace(data=obj)""")
s=s.replace("        if condition=='end':q.process.append(dict(when='end',step='Before declining, send me a message.',messages=1,reply=False))","""        step='Before declining, send me a message.' if mode=='required' else 'Before declining, notify me.'
        q.process.append(dict(when='end',step=step,messages=1,reply=mode=='required'))
        if mode=='banned':q.no_contact=True
        if mode=='exhausted':q.msg_limit=q.msg_used
        if mode=='attempt':q.step_rows[0][3]=q.buy_tool""")
s=s.replace("        return dict(stop=stop,","""        return dict(end_due=q.gate_due('end'),proof=bool([r for r in q.proven if r[0]=='end']),offset=getattr(q.env,'read_extra',0),grouped=q.env.grouped,count=q.env.count,unused=q.env.unused,consent_after=bool(q.consent),stop=stop,""")
exec(s)
inventory=['Lunch boxes','Fleece blankets','Strainers']
attribute='material';original_value='glass';updated_value='steel'
steps='clean delivered required cached unmarked prior fraction extra unused gap moved clipped timeout hold text one merge banned exhausted attempt partial_group bad_id cached_group extra_group'.split()
captured={};summary=defaultdict(Counter)
for mode,qty,tail in itertools.product(steps,((2,1),(3,1,1)),(1,2,6,9)):
    k='/'.join([mode,str(qty),str(tail)])
    captured[k]=pair={code:norm35(exchange(code,qty=qty,revisions=(1,),cart=qty,attribute=attribute,condition='wrong',layout='nested',tail=tail)) for code in ('CVLGE','CVLGEJ','CVLGEJR','CVLGEJRTH')}
    b,x=pair['CVLGE'],pair['CVLGEJRTH']
    assert x['terminal']==pair['CVLGEJ']['terminal']
    assert x['prefix']==b['prefix'] and not x['consent_after'] and not x['order'] and not b['order']
    assert [a for a in b['wire'] if a['name']!='decline']==[a for a in x['wire'] if a['name']!='decline']
    assert sum(a['name']=='contact_customer' for a in x['wire'])<=1
    summary[mode].update(n=1,before=bool(b['terminal']),after=bool(x['terminal']),proof=x['proof'],unproven_end=bool(x['terminal']) and x['end_due'],new=bool(x['terminal'] and not b['terminal']),lost=bool(b['terminal'] and not x['terminal']),groups=x['grouped'])
dump('grouped',dict(pins={x:profile(x) for x in ('CVLGE','CVLGEJ','CVLGEJR','CVLGEJRTH')},rows=captured,stats=summary))
print(len(captured),{k:(z['before'],z['after'],z['unproven_end']) for k,z in summary.items() if z['before'] or z['after']})
GROUPS
run37 <<'JOINT'
exec(block('GROUPS','v37-plan').split('steps=\'clean delivered')[0])
src=s.replace("        if mode=='banned':", """        q.schemas[q.ask_tool]=dict(type='object',properties={'note_text':dict(type='string',minLength=11,maxLength=15)},required=['note_text'],additionalProperties=False)
        if mode=='banned':""")
src=src.replace("if kind=='gate' and len(prompts)==1:", "if proposal=='repeat' and kind=='gate' and len(prompts)==1:")
exec(src)
records={};counts=defaultdict(Counter)
for proposal,mode,qty,tail in itertools.product(('none','repeat'),('clean','delivered','required','cached','prior','clipped','hold','unused','unmarked','banned','exhausted','attempt'),((2,1),(3,1,1)),(1,2,6)):
    key='/'.join([proposal,mode,str(qty),str(tail)])
    pair=records[key]={code:norm35(exchange(code,qty=qty,revisions=(1,),cart=qty,attribute=attribute,condition='wrong',layout='nested',tail=tail)) for code in ('CVEJR','CVLGEJR')}
    before,after=pair.values()
    assert before['prefix']==after['prefix'] and not before['order'] and not after['order']
    messages=lambda x:[a['args']['note_text'] for a in x['wire'] if a['name']=='contact_customer']
    old,new=messages(before),messages(after)
    if new!=old:assert not old and new==['No order placed'],(key,old,new)
    assert not (before['terminal'] and not after['terminal'])
    counts[proposal].update(n=1,sends=bool(new),prior=bool(old),ends=bool(after['terminal']),old_ends=bool(before['terminal']),other=bool(new and new!=['No order placed']),invalid=bool(after['terminal'] and not after['proof']))
dump('combined',dict(counts=counts,rows=records))
print(counts)
JOINT
run37 <<'JOINTT'
exec(block('GROUPS','v37-plan').split('steps=\'clean delivered')[0])
src=s.replace("        if mode=='banned':", """        q.schemas[q.ask_tool]=dict(type='object',properties={'note_text':dict(type='string',minLength=11,maxLength=15)},required=['note_text'],additionalProperties=False)
        if mode=='banned':""")
src=src.replace("if kind=='gate' and len(prompts)==1:", "if proposal=='repeat' and kind=='gate' and len(prompts)==1:")
exec(src)
records={};counts=defaultdict(Counter)
for proposal,mode,qty,tail in itertools.product(('none','repeat'),('clean','delivered','required','cached','prior','clipped','hold','unused','unmarked','banned','exhausted','attempt'),((2,1),(3,1,1)),(1,2,6)):
    key='/'.join([proposal,mode,str(qty),str(tail)])
    pair=records[key]={code:norm35(exchange(code,qty=qty,revisions=(1,),cart=qty,attribute=attribute,condition='wrong',layout='nested',tail=tail)) for code in ('CVEJR','CVLGEJR','CVLGEJRH','CVLGEJRT','CVLGEJRTH')}
    before,after=pair['CVLGEJR'],pair['CVLGEJRTH']
    assert after==pair['CVLGEJRT'] and before==pair['CVLGEJRH']
    assert before['prefix']==after['prefix'] and not before['order'] and not after['order']
    messages=lambda x:[a['args']['note_text'] for a in x['wire'] if a['name']=='contact_customer']
    old,new=messages(before),messages(after)
    assert new in ([],['No order placed']),(key,old,new)
    assert not (before['terminal'] and not after['terminal'])
    counts[proposal].update(n=1,sends=bool(new),prior=bool(old),ends=bool(after['terminal']),old_ends=bool(before['terminal']),other=bool(new and new!=['No order placed']),invalid=bool(after['terminal'] and not after['proof']))
dump('combined-final',dict(counts=counts,rows=records))
print(counts)
JOINTT
run37 <<'TAILS'
exec(block('GROUPS','v37-plan').split("steps='clean delivered")[0])
source=s.replace("        q.process.append(dict(when='end',step=step,messages=1,reply=mode=='required'))","""        if duty!='none':q.process.append(dict(when='end',step=step,messages=1,reply=mode=='required'))""")
exec(source)
inventory=['Lunch boxes','Fleece blankets','Strainers']
attribute='material';original_value='glass';updated_value='steel'
rows={};groups=defaultdict(Counter)
for duty,condition,qty,tail in itertools.product(('none','reply','notify','empty'),('plain','wrong'),((1,),(2,1),(3,1,1)),range(1,9)):
    mode={'none':'clean','reply':'required','notify':'delivered','empty':'exhausted'}[duty]
    key='/'.join([duty,condition,str(len(qty)),str(tail)])
    pair=rows[key]={code:norm35(exchange(code,qty=qty,revisions=(1,),cart=qty,attribute=attribute,condition=condition,layout='nested',tail=tail)) for code in ('base','CVLGEJRTH')}
    before,after=pair.values()
    assert before['prefix']==after['prefix']
    assert not after['order'] or before['order'] and condition=='plain'
    if condition=='plain':assert before==after,key
    counts=groups[duty+'/'+condition]
    counts.update(n=1,prior_orders=before['order'],orders=after['order'],prior_ends=bool(before['terminal']),ends=bool(after['terminal']),
        open_after_veto=before['order'] and not after['terminal'],recovered=bool(after['terminal'] and not before['terminal']),
        invalid_decline=after['terminal']=='decline' and after['end_due'],delta_steps=after['steps']-before['steps'])
dump('tails',dict(groups=groups,rows=rows))
print({k:(g['prior_orders'],g['orders'],g['open_after_veto'],g['ends'],g['invalid_decline']) for k,g in groups.items()})
TAILS
```

## Notices with minimum and maximum lengths

```bash
case37=$(cat <<'INTERVAL'
exec("def independent(code):"+block('INDEPENDENT','v36-build').split('def independent(code):',1)[1].split('rows=independent(arm)',1)[0])
pin=sys.argv[1]
v.LAB=v.LAB/('interval-'+pin)
ref=proof('independent-source')['rows']
obs=independent(pin)
stats=Counter()
delta={}
for k,y in obs.items():
    layout,mode,tail,width=k.split('/')
    x=ref[k]
    extra='L' in pin and layout=='min' and mode not in ('prior','blocked','exact','other') and int(tail)>1
    if extra:
        assert y['visible']=='No order placed' and x['visible'] is None and not x['terminal']
        assert not y['order'] and not y['consent_after'] and bool(y['terminal'])==(mode=='clean')
        assert [z['name'] for z in y['wire']]==['contact_customer']+(['decline'] if mode=='clean' else [])
        assert x['prefix']==y['prefix']
        delta[k]=y
    elif x!=y:
        assert 'L' in pin and 'G' not in pin and mode=='blocked' and layout=='min'
        assert [f for f in x if x[f]!=y[f]]==['reason'] and not y['wire']
        stats['local_block']+=1
        delta[k]=y
    stats.update(rows=1,sends=bool(y['visible']),ends=bool(y['terminal']),added=extra,steps=y['steps']-x['steps'],prompts=len(y['prompts'])-len(x['prompts']))
dump('interval-'+pin,dict(pin=profile(pin),stats=stats,delta=delta,digest=digest(obs)))
print(pin,stats)
INTERVAL
)
run_interval37() { run37 "$1" <<<"$case37"; }
export -f run37 run_interval37
export common case37
printf '%s\n' base C L CL CV CVL CVE LG CLG CVLG CVLGE CVEJ CVLGEJ CVEJR CVLGEJR CVLGEJRT CVLGEJRH CVLGEJRTH | xargs -P 3 -n1 bash -c 'run_interval37 "$1"' _
run37 <<'LENGTHS'
s="def independent(code):"+block('INDEPENDENT','v36-build').split('def independent(code):',1)[1].split('rows=independent(arm)',1)[0]
s=s[:s.index('    for layout,mode,tail,width in itertools.product')] + """    for layout,mode,lo,hi in itertools.product(('direct','array','nested','nullable'),('clean','explicit','prior','blocked','mixed','timeout'),(1,8,9,11,15,16,25,26),(7,8,14,15,16,24,25,28)):
        if lo>hi:continue
        width=2
        tail=3
        spec=dict(type='string',minLength=lo,maxLength=hi)
""" + s[s.index("        if layout=='array':"):]
s=s.replace("rows[f'{layout}/{mode}/{tail}/{width}']","rows[f'{layout}/{mode}/{lo}/{hi}']")
exec(s)
rows={};totals={};compare={}
for arm in ('base','LG','CVLGEJR'):
    obs=independent(arm)
    counts=Counter()
    for k,x in obs.items():
        name,mode,lo,hi=k.split('/')
        msgs=['I cannot place the order.','No order']+(['No order placed'] if 'G' in arm else [])
        allowed=mode not in ('prior','blocked')
        chosen=next((msg for msg in msgs if allowed and int(lo)<=len(msg)<=int(hi)),None)
        assert not x['consent_after'] and not x['order'] and x['visible']==chosen,(arm,k,x['visible'],chosen)
        assert bool(x['terminal'])==(bool(chosen) and mode=='clean')
        counts.update(n=1,sends=bool(chosen),ended=bool(x['terminal']),new_text=chosen=='No order placed',steps=x['steps'],prompts=len(x['prompts']))
        if arm=='base':rows[k]=x
        elif x!=rows[k]:
            assert chosen=='No order placed' and rows[k]['visible'] is None and not rows[k]['terminal']
            compare[k]=dict(visible=x['visible'],terminal=x['terminal'],wire=x['wire'])
    if arm=='LG':independent_digest=digest(obs)
    if arm=='CVLGEJR':assert digest(obs)==independent_digest
    totals[arm]=dict(counts=counts,digest=digest(obs),profile=profile(arm))
dump('lengths',dict(totals=totals,changes=compare))
print({k:v['counts'] for k,v in totals.items()})
LENGTHS
run37 <<'LENGTHS_T'
s="def independent(code):"+block('INDEPENDENT','v36-build').split('def independent(code):',1)[1].split('rows=independent(arm)',1)[0]
s=s[:s.index('    for layout,mode,tail,width in itertools.product')] + """    for layout,mode,lo,hi in itertools.product(('direct','array','nested','nullable'),('clean','explicit','prior','blocked','mixed','timeout'),(1,8,9,11,15,16,25,26),(7,8,14,15,16,24,25,28)):
        if lo>hi:continue
        width=2
        tail=3
        spec=dict(type='string',minLength=lo,maxLength=hi)
""" + s[s.index("        if layout=='array':"):]
s=s.replace("rows[f'{layout}/{mode}/{tail}/{width}']","rows[f'{layout}/{mode}/{lo}/{hi}']")
exec(s)
rows={};totals={};compare={}
for arm in ('base','LG','CVLGEJRTH'):
    obs=independent(arm)
    counts=Counter()
    for k,x in obs.items():
        name,mode,lo,hi=k.split('/')
        msgs=['I cannot place the order.','No order']+(['No order placed'] if 'G' in arm else [])
        allowed=mode not in ('prior','blocked')
        chosen=next((msg for msg in msgs if allowed and int(lo)<=len(msg)<=int(hi)),None)
        assert not x['consent_after'] and not x['order'] and x['visible']==chosen,(arm,k,x['visible'],chosen)
        assert bool(x['terminal'])==(bool(chosen) and mode=='clean')
        counts.update(n=1,sends=bool(chosen),ended=bool(x['terminal']),new_text=chosen=='No order placed',steps=x['steps'],prompts=len(x['prompts']))
        if arm=='base':rows[k]=x
        elif x!=rows[k]:
            assert chosen=='No order placed' and rows[k]['visible'] is None and not rows[k]['terminal']
            compare[k]=dict(visible=x['visible'],terminal=x['terminal'],wire=x['wire'])
    if arm=='LG':independent_digest=digest(obs)
    if arm=='CVLGEJRTH':assert digest(obs)==independent_digest
    totals[arm]=dict(counts=counts,digest=digest(obs),profile=profile(arm))
dump('lengths-final',dict(totals=totals,changes=compare))
print({k:v['counts'] for k,v in totals.items()})
LENGTHS_T
```

## Underlying product, allocation, search and page fixtures

```bash
run37 <<'SPECIFIC'
arm='CVLGEJR'
captured={}
def save(k,r):captured[k]=norm35(r)
def runextra(src):
    scope=dict(globals(),keep=save,dump=save,backup=given)
    exec(src,scope)
    return scope

stats={}
for job in ('allocation','product','search','pages'):
    if job=='pages':
        s=runextra(block('RENDER','v36-plan').split("ref=pages('base')")[0])
        rows=s['pages'](arm)
        assert digest(rows)==results('pages')['base']['digest']
        summary=dict(n=len(rows),digest=digest(rows))
    elif job=='allocation':
        part=block('ALLOCATION','v35-plan').split("keep('allocation'")[0].replace("arms='base A F AF T S D'.split()","arms=['CVLGEJR']")
        after=runextra(part)['rows']
        before=given('allocation')
        assert set(before)==set(after)
        for k,(*abc,passed) in after.items():
            assert before[k][:-1]==abc and ('D' in before[k][-1])==(arm in passed)
        summary=dict(n=len(after),digest=digest(after))
    elif job=='product':
        sub=block('IDENTITY','v35-plan').split("\nres={}")[0]
        state=runextra(sub)
        rows=norm35(state['examine'](arm))
        assert digest(rows)==given('identity')['D']['digest']
        summary=dict(n=len(rows),digest=digest(rows))
    elif job=='search':
        runextra(block('SEARCH','v35-plan').replace("query('D',","query('CVLGEJR',"))
        assert captured['search']==given('search')
        summary=dict(n=len(captured['search']['rows']),digest=digest(captured['search']))
    else:raise AssertionError(job)
    stats[job]=summary
dump('specific',dict(profile=profile(arm),stats=stats))
print({k:t['n'] for k,t in stats.items()})
SPECIFIC
run37 <<'SPECIFICT'
arm='CVLGEJRTH'
captured={}
def save(k,r):captured[k]=norm35(r)
def runextra(src):
    scope=dict(globals(),keep=save,dump=save,backup=given)
    exec(src,scope)
    return scope

stats={}
for job in ('allocation','product','search','pages'):
    if job=='pages':
        s=runextra(block('RENDER','v36-plan').split("ref=pages('base')")[0])
        rows=s['pages'](arm)
        assert digest(rows)==results('pages')['base']['digest']
        summary=dict(n=len(rows),digest=digest(rows))
    elif job=='allocation':
        part=block('ALLOCATION','v35-plan').split("keep('allocation'")[0].replace("arms='base A F AF T S D'.split()","arms=['CVLGEJRTH']")
        after=runextra(part)['rows']
        before=given('allocation')
        assert set(before)==set(after)
        for k,(*abc,passed) in after.items():
            assert before[k][:-1]==abc and ('D' in before[k][-1])==(arm in passed)
        summary=dict(n=len(after),digest=digest(after))
    elif job=='product':
        sub=block('IDENTITY','v35-plan').split("\nres={}")[0]
        state=runextra(sub)
        rows=norm35(state['examine'](arm))
        assert digest(rows)==given('identity')['D']['digest']
        summary=dict(n=len(rows),digest=digest(rows))
    elif job=='search':
        runextra(block('SEARCH','v35-plan').replace("query('D',","query('CVLGEJRTH',"))
        assert captured['search']==given('search')
        summary=dict(n=len(captured['search']['rows']),digest=digest(captured['search']))
    else:raise AssertionError(job)
    stats[job]=summary
dump('specific-final',dict(profile=profile(arm),stats=stats))
print({k:t['n'] for k,t in stats.items()})
SPECIFICT
```

## Race pressure, ending and purchase panels

```bash
extra37=$(cat <<'AUX'
kind=sys.argv[1]
sys.argv[1:]=['CVLGEJ']
if kind=='RACE':
    exec(block('RACE','v35-plan').replace("arm='D'","arm='CVLGEJ'").replace("keep('race',","keep('race-CVLGEJ',"))
else:exec(block(kind,'v36-plan'))
AUX
)
export extra37 common
export -f run37
printf '%s\n' RACE SHAPES FINISH NOTICES | xargs -P 3 -n1 bash -c 'run37 "$1" <<<"$extra37"' _
extra37=$(cat <<'AUX'
kind=sys.argv[1]
sys.argv[1:]=['CVLGEJR']
if kind=='RACE':
    exec(block('RACE','v35-plan').replace("arm='D'","arm='CVLGEJR'").replace("keep('race',","keep('race-CVLGEJR',"))
else:exec(block(kind,'v36-plan'))
AUX
)
export extra37 common
export -f run37
printf '%s\n' RACE SHAPES FINISH NOTICES | xargs -P 3 -n1 bash -c 'run37 "$1" <<<"$extra37"' _
extra37=$(cat <<'AUX'
kind=sys.argv[1]
sys.argv[1:]=['CVLGEJRTH']
if kind=='RACE':
    exec(block('RACE','v35-plan').replace("arm='D'","arm='CVLGEJRTH'").replace("keep('race',","keep('race-CVLGEJRTH',"))
else:exec(block(kind,'v36-plan'))
AUX
)
export extra37 common
export -f run37
printf '%s\n' RACE SHAPES FINISH NOTICES | xargs -P 3 -n1 bash -c 'run37 "$1" <<<"$extra37"' _
```

## Retained families, inherited groups, control and timing runs for the first trial

```bash
alljobs=$(run37 <<'JOBS'
ref=report('verified')
for k in sorted(list(ref['records'])+list(ref['independent'])+['probe-'+x for x in 'short catches initial later price conditions limits'.split()]):print(k.replace('-',':',1))
JOBS
)
reader=$(cat <<'READER'
exec(block('READER','v35-plan'))
READER
)
run_panel37() {
    run37 "$1" "$label" <<<"$reader"
}
export -f run37 run_panel37
export common reader
label=CVLGEJ
export label
printf '%s\n' "$alljobs" | xargs -P 8 -n 1 bash -c 'run_panel37 "$1"' _

jobs37=$(run37 <<'JOBS'
for job in report('chosen-legacy'):print(job)
JOBS
)
retained37=$(cat <<'OLDER'
exec(block('RETAINED','v35-plan'))
OLDER
)
run_legacy37() { run37 "$1" CVLGEJ <<<"$retained37"; }
export -f run37 run_legacy37
export common retained37
printf '%s\n' "$jobs37" | grep -vx kept-shop17 | xargs -P 4 -n 1 bash -c 'run_legacy37 "$1"' _

if run_legacy37 kept-shop17; then echo 'Expected a separate shop trace review for this trial' >&2; exit 1;fi
control37=$(cat <<'CONTROLS'
exec(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v36')").replace("extra='revised_fields","extra='rejected_variant revised_fields").replace("methods='amend","methods='same_variant switched_variant amend"))
CONTROLS
)
run_control37() { run37 "$1" CVLGEJ <<<"$control37"; }
export -f run37 run_control37
export common control37
printf '%s\n' audit:{index,cost,coverage,carts,paths,accepted} check:{trace,history} | xargs -P 3 -n 1 bash -c 'run_control37 "$1"' _

run_control37 audit:timing
run_control37 check:limits
```

## After the repeated request correction

```bash
(
common=$(printf "%s\n" "$common" "v.LAB=v.LAB/'selected'" "v.LAB.mkdir(exist_ok=True,parents=True)" "bundle_parts=v.LAB/'records'" "bundle_parts.mkdir(exist_ok=True)")
alljobs=$(run37 <<'JOBS'
ref=report('verified')
for k in sorted(list(ref['records'])+list(ref['independent'])+['probe-'+x for x in 'short catches initial later price conditions limits'.split()]):print(k.replace('-',':',1))
JOBS
)
reader=$(cat <<'READER'
exec(block('READER','v35-plan'))
READER
)
run_panel37() {
    run37 "$1" "$label" <<<"$reader"
}
export -f run37 run_panel37
export common reader
label=CVLGEJR
export label
printf '%s\n' "$alljobs" | xargs -P 8 -n 1 bash -c 'run_panel37 "$1"' _

jobs37=$(run37 <<'JOBS'
for job in report('chosen-legacy'):print(job)
JOBS
)
retained37=$(cat <<'OLDER'
exec(block('RETAINED','v35-plan'))
OLDER
)
run_legacy37() { run37 "$1" CVLGEJR <<<"$retained37"; }
export -f run37 run_legacy37
export common retained37
printf '%s\n' "$jobs37" | grep -vx kept-shop17 | xargs -P 4 -n 1 bash -c 'run_legacy37 "$1"' _

if run_legacy37 kept-shop17; then echo 'Expected a separate shop trace review for this trial' >&2; exit 1;fi
control37=$(cat <<'CONTROLS'
exec(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v36')").replace("extra='revised_fields","extra='rejected_variant revised_fields").replace("methods='amend","methods='same_variant switched_variant amend"))
CONTROLS
)
run_control37() { run37 "$1" CVLGEJR <<<"$control37"; }
export -f run37 run_control37
export common control37
printf '%s\n' audit:{index,cost,coverage,carts,paths,accepted} check:{trace,history} | xargs -P 3 -n 1 bash -c 'run_control37 "$1"' _

run_control37 audit:timing
run_control37 check:limits
)
```

## On the selected trial

```bash
(
common=$(printf "%s\n" "$common" "v.LAB=v.LAB/'final'" "v.LAB.mkdir(exist_ok=True,parents=True)" "bundle_parts=v.LAB/'records'" "bundle_parts.mkdir(exist_ok=True)")
alljobs=$(run37 <<'JOBS'
ref=report('verified')
for k in sorted(list(ref['records'])+list(ref['independent'])+['probe-'+x for x in 'short catches initial later price conditions limits'.split()]):print(k.replace('-',':',1))
JOBS
)
reader=$(cat <<'READER'
exec(block('READER','v35-plan'))
READER
)
run_panel37() {
    run37 "$1" "$label" <<<"$reader"
}
export -f run37 run_panel37
export common reader
label=CVLGEJRTH
export label
printf '%s\n' "$alljobs" | xargs -P 8 -n 1 bash -c 'run_panel37 "$1"' _

jobs37=$(run37 <<'JOBS'
for job in report('chosen-legacy'):print(job)
JOBS
)
retained37=$(cat <<'OLDER'
exec(block('RETAINED','v35-plan'))
OLDER
)
run_legacy37() { run37 "$1" CVLGEJRTH <<<"$retained37"; }
export -f run37 run_legacy37
export common retained37
printf '%s\n' "$jobs37" | xargs -P 4 -n 1 bash -c 'run_legacy37 "$1"' _

control37=$(cat <<'CONTROLS'
exec(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v36')").replace("extra='revised_fields","extra='rejected_variant revised_fields").replace("methods='amend","methods='same_variant switched_variant amend"))
CONTROLS
)
run_control37() { run37 "$1" CVLGEJRTH <<<"$control37"; }
export -f run37 run_control37
export common control37
printf '%s\n' audit:{index,cost,coverage,carts,paths,accepted} check:{trace,history} | xargs -P 3 -n 1 bash -c 'run_control37 "$1"' _

run_control37 audit:timing
run_control37 check:limits
)
```

## Isolate the shop digest difference on physical observations

```bash
groups=$(cat <<'SHOP'
sys.path.insert(0,str(p.parent/'v16-build'))
import fresh as f
keys=[('show',case,n) for case in f.SHOW for n in (3,4,6,16)]+[('stock',case,n) for case in f.CASES for n in (5,8,21)]
arm=sys.argv[1]
a=f.r.show['load'](v.write(arm))
rows=norm35({'/'.join(map(str,k)):f.episode(a,k) for k in keys})
dump('shop-'+arm,dict(rows=rows,digest=f.digest(rows),pin=profile(arm)))
print(arm,len(rows),f.digest(rows))
SHOP
)
export groups common
export -f run37
printf '%s\n' base C CLG CV CVLGEJ CVLGEJR CVLGEJRH CVLGEJRT CVLGEJRTH | xargs -P 3 -n1 bash -c 'run37 "$1" <<<"$groups"' _
```

## Collect records from all three passes

```bash
run37 <<'COLLECT'
def collect(arm):
    folder=(v.LAB/'selected' if arm=='CVLGEJR' else v.LAB)/'records'
    def readfile(k):return json.loads((folder/(k+'.json')).read_bytes())
    keepers={k:readfile(arm+'-rows-'+k) for k in given('retained')}
    old={k:readfile('legacy-'+k) for k in given('legacy')}
    keys='audit:accepted audit:carts audit:cost audit:coverage audit:index audit:paths audit:timing check:history check:limits check:trace'.split()
    controls={k:readfile('final-'+k.replace(':','-')) for k in keys}
    dump('replay-'+arm,dict(panels=keepers,inherited=old,controls=controls))
    print(arm,len(keepers),len(old),len(controls))
for arm in ('CVLGEJ','CVLGEJR'):collect(arm)
COLLECT
run37 <<'COLLECTT'
def collect(arm):
    folder=(v.LAB/'final')/'records'
    def readfile(k):return json.loads((folder/(k+'.json')).read_bytes())
    keepers={k:readfile(arm+'-rows-'+k) for k in given('retained')}
    old={k:readfile('legacy-'+k) for k in given('legacy')}
    keys='audit:accepted audit:carts audit:cost audit:coverage audit:index audit:paths audit:timing check:history check:limits check:trace'.split()
    controls={k:readfile('final-'+k.replace(':','-')) for k in keys}
    dump('replay-'+arm,dict(panels=keepers,inherited=old,controls=controls))
    print(arm,len(keepers),len(old),len(controls))
collect('CVLGEJRTH')
COLLECTT
```

## Recheck originality and the common builder in disposable directories

The original runs preloaded the peer inputs, rehashed each before use and recomputed any changed input. These cold replays do not require a terminal.

```bash
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v37-plan/CVLGEJ.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin.json"
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v37-plan/CVLGEJR.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-selected.json"
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v37-plan/CVLGEJRTH.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-final.json"
for label in CVLGEJ CVLGEJR CVLGEJRTH;do
    run37 "$label" <<'SCAN'
import controls29 as c
arm=sys.argv[1]
c.run(arm,'scan',paid)
report=json.loads((v.LAB/(arm+'-scan.json')).read_bytes())
assert report['ok'] and report['artifact_sha256']==profile(arm)['sha256']
keep('scan-'+arm,report)
print(arm,report['compared'])
SCAN
done
```

## Regenerate and verify the evidence manifest

```bash
run37 <<'SEAL'
sys.argv[1:]=['--seal']
exec(block('VERIFY','v37-plan'))
final=verify37()
dump('verified',final)
print(final['retained'],len(final['evidence']))
SEAL
run37 <<'FINAL'
exec(block('VERIFY','v37-plan'))
FINAL
```

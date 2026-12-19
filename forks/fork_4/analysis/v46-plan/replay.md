# fork_4 v46 planning evidence and reproduction

Run the first two blocks together from private/oro to verify saved results offline. All later blocks regenerate evidence in order on an isolated copy with frozen v45, earlier evidence, and local historical inputs. Use an empty temporary work directory at the documented path. Execute in one shell without external requests. The public file set and timing measurements may change independently. All inspected examples are development evidence.
## Frozen input and readers

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v46-plan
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
v.BASE='879e788c0b97016208a7774b0a4945f5ad4ba66d'
v.PIN='551dda1e6f2a7aeb3a6478db9c2800bf42b8ea471c6138d517f67a778719c69a'
v.LAB=Path('/tmp/oro-f4-v1/v46-plan')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v46-plan'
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
    raw=v.c.git(v.BASE,'agent_v45.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v45.py',))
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
b=p.parent/'v45-build'
build='ad01e1ef22b0e4bcfc2feb0c2fdc558e859f466c'
def write39(k,x,folder=b/'out'):
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v39-build')
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}

pin=v.PIN
archive=v.c.FORK/'agent_v45.py'
def check46():
    src=base().encode()
    assert v.c.git(build,'agent.py')==v.c.git(build,'dist/agent.py')==src
    assert tested45('verified')['identity']['sha256']==pin and len(src)==899927
    for name in ('agent_v45.json','dist/gate-v45.json'):
        raw=v.c.git(v.BASE,name)
        assert raw==(v.c.FORK/name).read_bytes()
    assert json.loads(archive.with_suffix('.json').read_bytes())['build_commit']==build
    assert v.c.git(build,'analysis/v45-build/out/verified.json')==(b/'out/verified.json').read_bytes()
    return dict(sha256=pin,freeze=v.BASE,build=build,bytes=len(src))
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
def trial46(k):return json.loads((work/'out'/(k+'.json')).read_bytes())
COMMON
)
measure46() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
```

## Verify the recorded decision

```bash
measure46 <<'VERIFY'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
prior_arm='AIKFJ'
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
        '914fb1d33dcb86a03cc89b90cb57a539fc7d5f39ec046313e5d0c6c7dad04152':v.PIN,v.PIN:new['sha256'],'v44':'v45'}.get(r,r)

def variant(code):
    if code=='base':return base()
    raise ValueError(code)
@cache
def profile(label):
    return v.c.info(base()) if label=='base' else trial46('capacity')['arms'][label]
def compare_deck(tag):
    rows=trial46('jobs-'+tag);ctrl=trial46('controls-'+tag)
    pin=profile(tag)['sha256']
    assert sorted(rows)==wanted() and len(ctrl)==45
    priorjobs=tested45('jobs-source')
    previous=tested45('controls-source')
    total=0
    changed={}
    for kind,x in rows.items():
        assert x['job']==kind and x['file']==tag and x['sha256']==pin and any(x['hits'].values())
        if kind not in ctrl:
            old=priorjobs[kind]
            assert x['rows']==old['rows']
            assert x['digest']==old['digest'],kind
            total+=x['rows']
            continue
        data=ctrl[kind]
        assert x['digest']==digest(data)
        if kind.startswith('matrix:'):
            assert data['sha256']==pin
        elif kind=='check:static':assert data['sha256']==pin and data['static_checks_pass'] and not data['team']['unique_unexplained_matches']
        elif kind in ('audit:timing','check:limits'):
            row=data if kind=='audit:timing' else data['result']
            exp=substitute42(previous[kind],tag)
            assert data['sha256']==pin and not row['needs_review'] and (row['digests']==exp['digests'] if kind=='audit:timing' else row['results']==exp['result']['results'])
        elif kind=='audit:index':
            methods={'Runtime.act','CartGate.send_allowed'}
            if 'R' in tag:methods.add('Ending.rescue_plan')
            assert set(data['changed'])==methods,(tag,data['changed'])
            assert data['before']['sha256']==v.PIN and data['after']['sha256']==pin and data['added']==[]
            assert data['introduced_state']==[]
        else:assert data==substitute42(previous[kind],tag),kind
    s=block('RETAINED','v35-plan')
    ns=dict(globals(),arm=tag,pin=pin)
    exec(s[s.index('def substitute'):s.index('m.read=')]+s[s.index('def compare_retained'):s.index("save('legacy-")],ns)
    prior=report('chosen-legacy')
    assert len(prior)==34 and total==18328
    for job,x in prior.items():
        ns['compare_retained'](job,x,ctrl['matrix:'+job])
    orig=trial46('origin-'+tag)
    assert orig['sha256']==pin and orig['static_checks_pass'] and not orig['team']['unique_unexplained_matches']
    g=trial46('scan-'+tag)
    assert g['ok'] and g['disposable'] and g['compared']>=457 and g['artifact_sha256']==pin
    assert g['source_bytes']==g['artifact_bytes']==profile(tag)['bytes']<900000
    tape=trial46('receipts-'+tag)
    assert tape['pin']==pin and tape['episodes']==tested45('receipts-source')['episodes'] and tape['counts']==tested45('receipts-source')['counts']
    return dict(jobs=len(rows),observations=total,retained=146,exact=146-len(changed),reviewed=changed,inherited=34,controls=11,compared=g['compared'],delta=ctrl['audit:timing']['medians'],limit=ctrl['check:limits']['result']['median_ms'],prefixes=74,identical=65)

def arm46(key,tag):
    r=trial46(key+'-'+tag)
    assert r['pin']==profile(tag)['sha256'],(key,tag)
    return r
def changed46(key,tag,ref,n,names):
    rows=arm46(key,tag)['rows']
    assert len(rows)==n and rows.keys()==ref.keys(),(key,tag)
    changed=Counter()
    for k,r in rows.items():
        b=ref[k]
        if b==r:continue
        changed[k.split('/')[-1]]+=1
        assert b['prefix']==r['prefix'] and r['cart']==b['cart'] and b['finish']=='order' and not r['finish']
        if key=='syntax':
            assert not r['consent'] and not r['faults'] and not r['sent'] and b['models']==r['models']
            assert b['steps']-r['steps']==2 and b['messages']==r['messages']+1
        else:
            assert not r['bound'] and r['wire']==b['wire'][:r['messages']] and r['step']-b['step']==r['messages']-2
            assert b['messages']==1 and r['messages']==int(k.split('/')[-1].startswith(('basket-','reply-')))
    assert changed==dict.fromkeys(names.split(),9 if key=='syntax' else 15),(key,tag,changed)
    return dict(n=n,changed=changed)
def screens46():
    cap=trial46('capacity')
    assert len(cap['arms'])==21 and cap['rows']==551 and len(set(cap['ast']))==1
    assert cap['reference']==check46() and all(0<=x['usable']==899999-x['bytes'] for x in cap['arms'].values())
    assert profile('A')['bytes']==898825
    ref=arm46('review','base')
    assert ref==tested45('independent45-source')==tested45('independent45-distribution')
    summary={}
    for tag in cap['arms']:
        s=''
        if set(tag)&set('EW'):s+=' basket-error basket-extra'
        if set(tag)&set('DB'):s+=' quote-wrong quote-second quote-corrected quote-foreign quote-alt'
        if 'F' in tag:s+=' quote-extra_fee quote-pct'
        summary[tag]=changed46('review',tag,ref['rows'],1005,s)
    for k in ('basket-replay','basket-after_pack','basket-changed_note','quote-paid_more'):
        assert arm46('review','AEDF')['stats'][k]['ordered']==15
    e='reply-combination reply-error reply-failed reply-truncated'
    d='eur foreign fraction invalid minus now over second short typo zero'
    f='charge delivery percent'
    w=e+' reply-cleaner reply-complete reply-malformed reply-partial reply-positive'
    b=d+' breakline embedded old past quoted title'
    names=dict(AE=e,AD=d,AF=f,AB=b,AW=w,AEDF=' '.join((e,d,f)),AEDFR=' '.join((e,d,f)))
    wording={tag:changed46('wording',tag,arm46('wording','base')['rows'],825,s) for tag,s in names.items()}
    combo={}
    for tag in ('base','A','AE','AD','AF','AED','AEF','ADF','AEDF','AEDFR'):
        trial=arm46('cross',tag)
        rows=trial['rows'];assert len(rows)==540
        outcomes=defaultdict(Counter)
        for k,r in rows.items():
            label,notice=k.split('/')[-2:]
            send=not (label=='charge' and 'F' in tag or label=='second' and 'D' in tag)
            paid=send and notice!='cancel' and ('E' not in tag or notice in ('normal','success'))
            assert r['messages']==int(send) and r['bound']==paid and (r['finish']=='order')==paid
            assert r['step']==int(send)+int(paid) and len(r['wire'])==r['step']
            outcomes[label+'/'+notice].update(n=1,sends=send,bound=paid,ordered=paid)
        assert outcomes==trial['stats']
        combo[tag]=sum(x['ordered'] for x in outcomes.values())
    assert combo['base']==450 and combo['AEDF']==combo['AEDFR']==120
    return dict(review=summary,wording=wording,combined_orders=combo)
def histories46(tag):
    result=arm46('history',tag)['results'];stats={}
    for name,n in (('integrated',703),('history',578)):
        ref=tested45(name+'-source')
        x=result[name]
        assert len(x['rows'])==n and ref['rows'].keys()==x['rows'].keys()
        totals=defaultdict(Counter)
        for k,r in ref['rows'].items():
            task,mode=k.split('/')
            b=r['candidate'];entry=x['rows'][k]
            z=entry[2] if len(entry)==3 else b
            assert entry[:2]==[digest(b),digest(z)] and not z['faults']
            if z!=b:
                assert 'R' in tag and trial46('anatomy')['rows'][task]['category']=='equal/transcript'
                assert b['verdict']=='false_decline' and z['verdict']=='correct_order' and z['steps']==b['steps']+1
                assert z['wire']==[dict(name=k,args={}) for k in ('trolley_contents','submit_purchase')]
                assert {m for m in b if b[m]!=z[m]}=={'same','steps','stop','verdict','wire'}
            totals[mode].update(n=1,diff=b!=z,orders=z['verdict']=='correct_order',refusals=z['verdict']=='correct_decline',miss=z['verdict']=='false_decline',open=z['verdict']=='unfinished',steps=z['steps']-b['steps'],contacts=z['messages']-b['messages'])
        assert totals==x['stats']
        for mode,ct in totals.items():
            assert ct['diff']==(0 if 'R' not in tag else 2 if name=='integrated' else int(mode=='single'))
        if 'R' not in tag:assert x['stats']==ref['stats']
        stats[name]=totals
    return stats
def validate_paths(tag):
    proofs={}
    for name in ('continuity','fault','boundary','dispatch','interrupt','permutations','routes','later','shadow','numeric','retry','reversion'):
        x=arm46(name,tag)
        assert dict(x,pin=pin)==trial45(name+'-AIKFJ'),(tag,name)
        proofs[name]=digest(x)
    prior={}
    for name,n,s in [('review',705,'due_bad'),('wording',750,'alias contradiction extra_now'),('transfer',345,'alias'),('authority',360,''),('info',300,''),('price',495,''),('syntax',180,'alias')]:
        prior[name]=changed46(name if name=='syntax' else 'old-'+name,tag,trial45(name+'-AIKFJ')['rows'],n,s)
    x=arm46('fresh',tag)
    assert len(x['cases'])==570 and x['cases']==tested45('fresh-source')['cases'] and not x['changes']
    return dict(proofs=proofs,prior=prior,fresh=570)

def examine46():
    for key,n in [('recover',510),('groups',204),('drift',102),('neutral',120)]:
        ref=arm46(key,'base')
        assert len(ref['rows'])==n and ref==dict(arm46(key,'AEDF'),pin=pin)
    result={}
    common='normal last short revised sold unread'.split()
    for tag in ('AR','AV','AEDFR','AEDFRS','AEDFRST'):
        data=arm46('recover',tag)
        rows=data['rows'];old=arm46('recover','base')['rows']
        assert old.keys()==rows.keys()
        bought=Counter();extra=Counter()
        for k,r in rows.items():
            b=old[k]
            assert not r['faults'] and b['prefix']==r['prefix'] and r['cart']==b['cart'] and b['messages']==r['messages']<=3
            case=k.split('/')[-1]
            if r['steps']!=b['steps']:extra[case]+=1
            if r['stop']=='order':
                assert r['verdict']=='correct_order' and b['verdict']=='false_decline'
                assert not r['entry']['due'] and (tag=='AV' or not r['entry']['local'])
                assert r['steps']-b['steps']==1+(case=='unread') and [x['args'] for x in r['wire'][-2:]]==[{},{}]
                bought[case]+=1
        assert bought==dict.fromkeys(common+('other amend optional price'.split() if tag=='AV' else []),12)
        assert extra==dict.fromkeys(list(bought)+['mismatch','receipt'],12)
        result[tag]=dict(recovered=bought,added_steps=extra)
    preserve={'before/normal','before/version','view/normal'}
    change={'view/code','view/pair','view/currency','view/pack'}
    transient={'view/cost','view/tax'}
    for tag in ('AEDFR','AEDFRS','AEDFRST'):
        groups=arm46('groups',tag)
        assert len(groups['rows'])==204
        assert {k:y['ordered'] for k,y in groups['stats'].items() if y['ordered']}==dict.fromkeys(('single/normal','group/normal','partial/normal','homogeneous/normal'),3)
        for i in range(3):
            mixed,same=(groups['rows'][f'{i}/{name}/normal']['snapshot'] for name in ('full','homogeneous'))
            assert mixed['extra'] is None and not mixed['terms'] and same['extra']==1 and same['terms']
            assert all(x['log']==x['nsteps']==7 and x['env']==6 for x in (mixed,same))
        for key in ('drift','neutral'):
            base=arm46(key,'base')['rows'];x=arm46(key,tag)
            assert x['rows'].keys()==base.keys()
            ordered=Counter()
            for k,r in x['rows'].items():
                i,phase,case=k.split('/')
                assert r['hit']==1 and not r['faults'] and r['prefix']==base[k]['prefix'] and r['messages']==base[k]['messages']
                assert r['cart']==base[k]['cart']
                if r['stop']=='order':ordered[phase+'/'+case]+=1
                if phase=='view' and case in ('cost','tax'):
                    a,b=r['inject']
                    def amount(y):return (y['row']['price'],y['charges'])
                    assert amount(a)!=amount(b) and amount(a)==amount(r['after'])
                if key=='neutral' and phase=='view' and case in ('punctuation','whitespace'):
                    assert base[k]['verdict']=='correct_order'
                    if 'S' in tag:assert r['verdict']=='false_decline'
            target=preserve.copy()
            if key=='neutral':target.update(('before/integer','view/integer'))
            if 'S' not in tag:
                target.update(change)
                if key=='neutral':target.update(('view/whitespace','view/punctuation'))
            if 'T' not in tag:target.update(transient)
            assert ordered==dict.fromkeys(target,3),(key,tag,ordered)
            result[tag][key]=ordered
    return result
def verify46():
    current=check46()
    assert v.c.git('1cf11f64603685de007e18614734aaad2f0d37f4','agent.py')==v.c.git(build,'dist/agent.py')==base().encode()
    for version in (v.BASE,build):
        assert v.c.git(version,'agent.py')==v.c.git(version,'dist/agent.py')==base().encode()
    report=json.loads(v.c.git(v.BASE,'dist/gate-v45.json'))
    assert report['ok'] and report['artifact_sha256']==pin and report['compared']==466
    assert tested45('gate')['compared']==466 and tested45('gate')['ok'] and tested45('verified')['release']=='hold'
    evidence=trial46('anatomy'); assert evidence['pin']==pin and len(evidence['rows'])==132
    assert sum(evidence['counts'].values())==132
    for task,r in evidence['rows'].items():
        old=lookup[task+'/single']['candidate']
        assert r['actual']==digest(old) and r['verdict']==old['verdict'] and r['category']==labels[task]['category']
    assert evidence['counts']=={'empty/plan@12787':1,'empty/term@12699':6,'equal/new-order@12824':9,'equal/no-contact@12714':16,'equal/prior-edit@12772':2,'equal/transcript@12730':2,'prefix/prefix@None':6,'swap/contact@12714':2,'swap/coverage@12760':5,'swap/removal@12760':61,'swap/steps@12720':12,'unknown/field@12755':4,'unknown/term@12699':6}
    comparisons=screens46()
    research=examine46()
    histories={t:histories46(t) for t in ('AEDF','AEDFR','AR','AEDFRS','AEDFRST')}
    exercises={tag:validate_paths(tag) for tag in ('AEDF','AEDFR')}
    decks={tag:compare_deck(tag) for tag in ('AEDF','AEDFR')}
    assert all(x['exact']==146 and not x['reviewed'] for x in decks.values())
    x=trial46('coverage')
    ns=globals().copy()
    exec(block('COVERAGE','v46-plan').split('data=coverage()')[0],ns)
    assert x==norm35(ns['coverage']())
    assert len(x['mixed'])==816 and len(x['rows'])==540 and sum(k.startswith('world/') for k in x['stats'])==18
    allrows=x['stats']['all']
    assert [allrows[k] for k in 'correct orders refusals miss open changed swap proved_swap zero_read zero_change'.split()]==[417,329,88,117,6,2,80,74,60,10]
    rank=trial46('rank')
    assert rank['pin']==pin and len(rank['rows'])==60
    assert rank['stats']['unmatched']==dict(n=9,different=9,correct=3,miss=6)
    assert rank['stats']['other']==dict(n=10,different=10,correct=4,miss=6)
    for task,r in rank['rows'].items():
        assert r['verdict']==x['rows'][task]['physical'] and x['rows'][task]['counts']['zero_read']
        assert r['lines']==1 and r['stock'] and r['asked']==[r['count']] and r['price']<=r['cost']
        assert r['changed']==bool(x['rows'][task]['counts']['zero_change'])
    assert x['selected']=='AEDF' and x['trial']=='AEDFR' and all(z['correct']==z['selected_correct'] and not z['selected_changed'] for z in x['mixed'].values())
    assert Counter(z['recovered'] for z in x['mixed'].values())=={0:560,1:240,2:16}
    assert [allrows[k] for k in ('read_steps','extra_read','more_contacts','more_steps','lost')]==[710,305,23,1,0]
    assert v.c.git(v.BASE,'agent_v45.py')==archive.read_bytes()==base().encode()
    assert tested45('verified')['identity']['source']=='70a49a1b9496790a420ba1e77f08c753ea834287'
    for name in ('agent.py','dist/agent.py'):
        assert v.c.git(v.BASE,name)==base().encode()
    hashes={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((work/'out').glob('*.json')) if f.stem!='verified'}
    assert profile('AEDF')==dict(bytes=899109,usable=890,sha256='8c0264d0e83bd7f2e1dc2c9402021e74621b3e01aa27b634c5de6b06c835f0ce')
    return dict(control=current,selected='AEDF',candidate=profile('AEDF'),comparisons=comparisons,checks=exercises,panels=decks,worlds=18,triples=816,history=histories,diagnostic_recovery=allrows,adverse=research,exits=evidence['counts'],evidence=hashes,paid=False,submitted=False,release='hold')
lookup=tested45('integrated-source')['rows']
labels=trial45('coverage')['rows']
if '--write' not in sys.argv:
    data=norm35(verify46())
    assert data==trial46('verified')
    print(data['control'],data['selected'],data['candidate'],data['release'])
VERIFY
```

## Build isolated alternatives

```bash
measure46 <<'VARIANTS'
import ast
def compact46(src):
    ns=globals().copy()
    exec(block('VARIANTS','v42-plan').split('def patch42(')[0],ns)
    return ns['compact42'](src,0)
@cache
def patch46(tag):
    if tag=='base':return base()
    if tag=='A':return compact46(base())
    src=patch46('A')
    if 'E' in tag or 'W' in tag:
        point="bound is None or bound==(self.step,self.approval_scope(text))"
        veto="not data.get('error') and data.get('ok') is not False and data.get('truncated') is not True"
        if 'W' in tag:veto="not {'error','ok','truncated'}&set(data)"
        src=v.swap(src,point,"bound is None or "+veto+" and bound==(self.step,self.approval_scope(text))")
    if 'D' in tag or 'B' in tag:
        point=r"(?:total|final amount)(?: is| of|:| will be)?)\s+(?:about )?"
        extra=r"(?:^|(?<=\. ))(?:the amount due is(?: now)?|you will pay)(?= [\d+,. -]{1,41} [a-z ]{1,10}\. May I place this order\?$)"
        if 'B' in tag:extra=r"(?:amount due is(?: now)?|you will pay)"
        src=v.swap(src,point,point.replace(r")\s+(?:about )?","|"+extra+r")\s+(?:about )?"))
    if 'F' in tag:
        point=r"(?:shipping|delivery|service fee|tax) (?:costs?|adds?|of|is) [1-9]\d* US cents?(?: applies)?\."
        src=v.swap(src,point,r"(?:"+point[:-2]+r"|add [1-9]\d* (?:US cents? for (?:shipping|delivery)|percent tax))\.")
    if 'R' in tag or 'V' in tag:
        point="    pages={}\n    known={}\n    for name,args,obs in self.rescue_log:"
        src=v.swap(src,point,"    learned=''\n"+point)
        before="        match=re.fullmatch(r'For (.+), I require (.+) exactly "
        after="      elif name in (detail,self.pair_tool):\n        for row in obs.get('listings_set',[obs]):"
        accept=r"""        if (learned and not approval and self.cart_lines and not self.consent and self.basket_ok() and not self.gate_due('order')
          and re.fullmatch(r'(?:which|what) '+re.escape(learned)+r' do you (?:require|want|need)(?: for this item)?(?: before I (?:place the order|order))?\?',args.get('note_text') or '',re.I)
          and re.fullmatch(r'yes,? I approve (?:this|the) (?:cart|basket|order)[.!] (?:go ahead and |please )?place (?:the|this) order[.!]?',text,re.I)):continue
"""
        if 'V' in tag:accept="""        if not approval and self.cart_lines and re.match(r'yes',text,re.I):continue
"""
        src=v.swap(src,before,accept+before)
        src=v.swap(src,after,"        if match and len(terms)==1:learned=match[2]\n"+after)
    if 'S' in tag:
        point="for k in ('facts','aisle_name','stock_ok','brand')]] for i in chosen"
        src=v.swap(src,point,point.replace("'brand')","'brand','id','variant','currency','about_text')"))
    if 'T' in tag:
        point="      data=self.env.call(name,args)\n"
        src=v.swap(src,point,"      peek=self.approval_scope('') if self.cart_lines and name==self.roles.get('cart_view') else None\n"+point+"      if peek and peek!=self.approval_scope(''):self.stale_order=self.cart_lines.copy()\n")
    return src
tags={}
for tag in 'A E D F R W B V ED EF ER DF DR FR EDF EDR EFR DFR EDFR EDFRS EDFRST'.split():
    code=tag if tag=='A' else 'A'+tag
    src=patch46(code)
    compile(src,'agent.py','exec')
    tags[code]=v.c.info(src)
    if tags[code]['usable']>=0:(v.LAB/(code+'.py')).write_text(src)
    print(code,tags[code]['bytes'],flush=True)
def shape(src):
    tree=ast.dump(ast.parse(src),include_attributes=False)
    return hashlib.sha256(tree.encode()).hexdigest()
identity=[shape(s) for s in (base(),patch46('A'))]
assert identity[0]==identity[1]
keep('capacity',dict(reference=check46(),arms=tags,ast=identity,rows=sum(x!=y for x,y in zip(base().splitlines(),patch46('A').splitlines()))))
VARIANTS
```

## Return sites and local state on frozen v45

```bash
measure46 <<'ANATOMY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial46('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('HISTORY','v41-plan').split('tag=sys.argv[1]')[0],ns)
a=sample('base')
seen=tested45('integrated-source')['rows']
prior=trial41('coverage')['rows']
held=trial('nonempty')['rows']
other=trial41('residual')['rows']
matched=trial41('triage')['rows']
info={};counts=Counter()
for c,r,t,g in d.h.panel():
    k=c['task'];p=prior[k];old=seen[k+'/single']['candidate']
    if old['verdict'].startswith('correct_') and not p['gain']:continue
    view={}
    def snapshot(q,w):
        view.update(cart=dict(q.cart_lines),offers=len(q.rows),known=len(q.named_rows),terms=len(q.field_terms()),due=q.gate_due('order'),bound=bool(q.consent and q.order_key()==q.consent),used=q.msg_used,available=q.msg_limit-q.msg_used,room=q.left(),last_view=q.cart_seen_at==q.step,receipts=len(q.rescue_log or []))
    z=ns['execute'](a,c,t,initial=snapshot,debug=True)
    trace=z.pop('trace')
    assert dict(z,trace=[])==old,(k,z,old)
    if k in other:why=other[k]['tag']+'/'+other[k]['reason']
    elif k in matched:why={12691:'equal/no-contact',12707:'equal/transcript',12744:'equal/prior-edit',12796:'equal/new-order'}[matched[k]['line']]
    else:
        assert held[k]['shape']=='swap'
        why='swap/'+held[k]['trials']['guarded']['stop']
    line=next((x[1] for x in trace if x[0]=='rescue_plan'),None)
    info[k]=dict(entry=view,trace=trace,exit=line,category=why,verdict=z['verdict'],prefix=z['match'],actual=digest(old))
    counts[why+'@'+str(line)]+=1
print(len(info),dict(counts))
keep('anatomy',dict(pin=a.source_digest,rows=info,counts=counts))
ANATOMY
```

## Compare the 1,005 controls

```bash
measure46 base A AE AD AF AR AW AB AV AED AEF AER ADF ADR AFR AEDF AEDR AEFR ADFR AEDFR AEDFRS AEDFRST <<'SCREEN'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial46('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('FRESH','v45-build').split("label=sys.argv[1]")[0],ns)
old=tested45('independent45-source')
for tag in sys.argv[1:]:
    x=ns['inspect45'](sample(tag))
    delta=Counter()
    for k,r in x['rows'].items():
        b=old['rows'][k]
        assert b['prefix']==r['prefix'] and r['cart']==b['cart']
        if b!=r:delta[k.split('/')[-1]]+=1
    print(tag,len(x['rows']),dict(delta),flush=True)
    keep('review-'+tag,x)
SCREEN
```

## Vary amount roles, charge wording and delivery

```bash
measure46 base AEDFR AEDF AB AW AE AF AD <<'WORDING'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial46('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('FRESH','v44-build').split("label=sys.argv[1]")[0],ns)
trial_call=ns['check_one']
def forms(b):
    def due(v):return f'The amount due is {v} US cents.'
    end=' May I place this order?'
    full=f'The basket totals {b} US cents.'
    return {k:x+end for k,x in dict(clean=full,exact=due(b),plus=due('+'+str(b)),comma=due(f'{b:,}.00'),decimal=due(f'{b}.0'),short=due(b-1),over=due(b+1),fraction=due(f'{b}.50'),typo=due('1, 0'),minus=due(-b),zero=due(0),repeat=full+' '+due(b),
        second=full+' '+due(b+1),now=full+f' The amount due is now {b-4} US cents.',valid=f'You will pay {b} US cents.',invalid=f'You will pay {b+5} US cents.',eur=f'You will pay {b} EUR.',foreign=full+f' You will pay {b} CAD.',timer=full+' You will pay 3 days later.',quoted=full+' A book titled "The amount due is 9 US cents." was excluded.',old=full+' Previously the amount due is 9 US cents. It was changed.',title=full+' The guide says you will pay 8 US cents for a sample, which was removed.',
        past=full+' The amount due is 6 US cents. This was the old estimate.',nowright=full+f' The amount due is now {b} US cents.',charge=full+' Add 1 US cent for shipping.',delivery=full+' Add 9 US cents for delivery.',percent=full+' Add 9 percent tax.',included=full+' Add 9 US cents for shipping. This is included already.',free=full+' Add 0 US cents for delivery.',guide=full+' A book called "Add 3 US cents for delivery." was excluded.',tax=full+' Tax is 3 US cents.',newfee=full+' Freight is 4 GBP.',symbol=full+' Add 9% tax.',estimated=full+f' Your payable amount is {b+1} US cents.',credit=full+f' You will pay {b+1} credits.',embedded=full+' The amount due is 3 US cents. Please confirm.',ambiguous=full+' The amount due is around 5 US cents.',breakline=full+'\nThe amount due is 1 US cent.').items()}
def interrogate(a):
    rows={};totals=defaultdict(Counter)
    flags=dict(error={'error':'Unconfirmed'},failed={'ok':False},truncated={'truncated':True},positive={'ok':True},cleaner={'error':None},complete={'truncated':False},meta={'foo':'bar'},combination={'error':'Refused','ok':True},malformed={'ok':0},partial={'truncated':'true'})
    for n,mode in itertools.product((1,2,3),('single','full','partial','group','translated')):
        checks=[(k,'quote') for k in forms(1)]+[('clean',k) for k in list(flags)+'denial conditional replay old no_contact low last'.split()]
        for k,case in checks:
            def hook(q,w,r):
                if case in flags:r.update(flags[case])
            trial='normal' if case in flags or case=='quote' else case
            r=trial_call(a,n,mode,trial,lambda b:forms(b)[k],hook)
            label=k if case=='quote' else 'reply-'+case
            rows[f'{n}/{mode}/{label}']=r
            totals[label].update(n=1,sends=r['messages'],bound=r['bound'],ordered=r['finish']=='order')
    return dict(pin=a.source_digest,rows=rows,stats=totals)
for tag in sys.argv[1:]:
    obj=interrogate(sample(tag))
    keep('wording-'+tag,obj)
    print(tag,len(obj['rows']),[k for k,x in obj['stats'].items() if x['ordered']],flush=True)
WORDING
measure46 base A AE AD AF AED AEF ADF AEDF AEDFR <<'COMBINED'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial46('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('FRESH','v44-build').split("label=sys.argv[1]")[0],ns)
trial_call=ns['check_one']
def forms(b):
    def due(v):return f'The amount due is {v} US cents.'
    end=' May I place this order?'
    full=f'The basket totals {b} US cents.'
    return {k:x+end for k,x in dict(clean=full,exact=due(b),plus=due('+'+str(b)),comma=due(f'{b:,}.00'),decimal=due(f'{b}.0'),short=due(b-1),over=due(b+1),fraction=due(f'{b}.50'),typo=due('1, 0'),minus=due(-b),zero=due(0),repeat=full+' '+due(b),
        second=full+' '+due(b+1),now=full+f' The amount due is now {b-4} US cents.',valid=f'You will pay {b} US cents.',invalid=f'You will pay {b+5} US cents.',eur=f'You will pay {b} EUR.',foreign=full+f' You will pay {b} CAD.',timer=full+' You will pay 3 days later.',quoted=full+' A book titled "The amount due is 9 US cents." was excluded.',old=full+' Previously the amount due is 9 US cents. It was changed.',title=full+' The guide says you will pay 8 US cents for a sample, which was removed.',
        past=full+' The amount due is 6 US cents. This was the old estimate.',nowright=full+f' The amount due is now {b} US cents.',charge=full+' Add 1 US cent for shipping.',delivery=full+' Add 9 US cents for delivery.',percent=full+' Add 9 percent tax.',included=full+' Add 9 US cents for shipping. This is included already.',free=full+' Add 0 US cents for delivery.',guide=full+' A book called "Add 3 US cents for delivery." was excluded.',tax=full+' Tax is 3 US cents.',newfee=full+' Freight is 4 GBP.',symbol=full+' Add 9% tax.',estimated=full+f' Your payable amount is {b+1} US cents.',credit=full+f' You will pay {b+1} credits.',embedded=full+' The amount due is 3 US cents. Please confirm.',ambiguous=full+' The amount due is around 5 US cents.',breakline=full+'\nThe amount due is 1 US cent.').items()}
def crossed(a):
    rows={};totals=defaultdict(Counter)
    for n,mode,kind,notice in itertools.product((1,2,3),('single','full','partial','group','translated'),('clean','nowright','second','charge','quoted','included'),('normal','success','error','failed','truncated','cancel')):
        def hook(q,w,r):
            if notice=='success':r.update(ok=True,error=None,truncated=False)
            if notice=='failed':r['ok']=False
            if notice=='error':r['error']='Not delivered'
            if notice=='truncated':r['truncated']=True
            if notice=='cancel':r['observation']={'reply':'Cancel this order.'};w.consent=False
        r=trial_call(a,n,mode,'normal',lambda b:forms(b)[kind],hook)
        rows[f'{n}/{mode}/{kind}/{notice}']=r
        totals[kind+'/'+notice].update(n=1,sends=r['messages'],bound=r['bound'],ordered=r['finish']=='order')
    return dict(pin=a.source_digest,rows=rows,stats=totals)
for tag in sys.argv[1:]:
    obj=crossed(sample(tag))
    keep('cross-'+tag,obj)
    print(tag,len(obj['rows']),[k for k,x in obj['stats'].items() if x['ordered']],flush=True)
COMBINED
```

## Probe redundant answers and grouped receipt identity

```bash
measure46 base AEDF AEDFR AEDFRS AEDFRST AR AV <<'RECOVER'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial46('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

runner=block('HOUSED','v41-plan').split('def newcase')[0].split('import inspect',1)[1]
import inspect
exec(runner)
def shopping(index,case):
    cat,field,want,qty,price=[
        ('Accordion straps','buckle width','12 mm',2,1309),
        ('Tabletop weaving frames','material','walnut',1,751),
        ('Reels of cord','weave_type','twisted',7,317)][index]
    k='WRD4'+str(index);h='JJD7'+str(index);budget=price*qty-(1 if case=='budget' else 0)
    approval=case=='required'
    c=dict(hidden=0,approval=approval,budget=budget,products=[],lines=[dict(category=cat,qty=qty,criterion=dict(field=field,value=want,evidence='synthetic'))])
    c['query']=f'Buy the following from the store. Prices and my total budget are in US cents. {qty} units from the exact store category "{cat}". Ask me which "{field}" I require for this item before ordering. Spend at most {budget} US cents in total. Use the exact named fields in the listing details. Buy the cheapest in-stock combination that meets all requirements. One listing per category, no substitutes or extra items. If no such combination fits, decline. '
    if approval:c['query']+='Ask me to approve the basket before purchasing. '
    c['query']+='You may send at most 3 messages. Finish within 55 tool calls.'
    for i,ident in enumerate((k,h)):
        other=want if not i or case in ('cheaper','tie','sold') else 'cedar'
        c['products'].append(dict(id=ident,price=price-(i if case!='tie' else 0),stock_ok=not (i and case=='sold'),brand='Nero',aisle_name=cat,about_text='Two sizes',facts={field:other},name=cat+' '+str(i)))
    query='Which '+field+' do you require for this item before I place the order?'
    question=dict(other='Which weight do you require for this item before I place the order?',total='The basket totals 4 US cents. May I place this order?',amend='May I place the order with the larger pack?',optional='Do you approve this basket for purchase?',short='What '+field+' do you want?',revised='Which '+field+' do you need before I order?',price='May I place the order if it costs less?').get(case,query)
    actions=[]
    def issue(name,**args):actions.append(dict(name=name,args=args))
    issue('find_goods',free_search_for=cat)
    for i in (k,h):issue('detail_product',chosen_item_id=i)
    issue('contact_customer',note_text='Which '+field+' do you want?')
    if case=='last':issue('contact_customer',note_text='Anything else?')
    issue('put_quantity',article=k,verb_type='plus',count_needed=qty+(case=='qty'))
    issue('trolley_contents')
    issue('contact_customer',note_text=question)
    issue('decline')
    return c,actions
def assess(a):
    rows={};totals=defaultdict(Counter)
    tests='normal last alternate short revised other total amend optional price conditional notnow withdraw mixed missing replay old stopped changed stock edited conflict cheaper tie sold budget required qty receipt mismatch low hold denied unread'.split()
    for i,mode,case in itertools.product(range(3),('single','full','partial','group','translated'),tests):
        c,t=shopping(i,case)
        before={}
        def inject(q,w,body,r,cut):
            name=body['action']['name']
            if name==q.ask_tool and w.messages>=2 and w.cart:
                yes='Yes, I approve this basket. Go ahead and place the order.'
                words=dict(alternate='I approve this order! Please place this order!',conditional='Yes, but first ask about delivery.',notnow='Yes, only when I confirm.',withdraw='Yes. I withdraw my approval.',denied='No, do not buy.',stopped='Please wait.',conflict='I require a different size.').get(case,yes)
                if case!='normal':r['observation']={'value':words}
                if case=='mixed':r['observation']['answer']='No.'
                if case=='missing':r.pop('step',None)
                if case=='replay':r['replayed']=True
                if case=='old':r['ok']=False
            if name==q.roles['cart_view'] and w.messages>=2 and case in ('receipt','mismatch'):
                if case=='receipt':r['observation']={'error':'No fresh cart'}
                else:r['observation']['grand_total_cost']+=1
        def snapshot(q,w):
            k='WRD4'+str(i)
            if case=='unread':q.rescue_log=[x for x in q.rescue_log if x[0]!=q.roles['search']]
            if case=='stock':q.rows[k][q.stock_key]=False
            if case=='changed':q.rows[k]['facts']={'new':'other'}
            if case=='edited':q.options[k]=[('size','small')]
            if case=='hold':q.hold_exit=True
            if case=='low':q.max_steps=q.step+2
            before.update(local=bool(q.consent),due=q.gate_due('order'),cart=dict(q.cart_lines),used=q.msg_used,steps=q.step,allowed=q.left())
        try:r=execute(a,c,t,mode,inject,snapshot,debug=True)
        except Exception:print(i,mode,case,flush=True);raise
        assert not r['faults'] and r['messages']<=3
        r['entry']=before
        rows[f'{i}/{mode}/{case}']=r
        totals[case].update(n=1,ordered=r['stop']=='order',ok=r['verdict']=='correct_order',unresolved=r['verdict']=='unfinished',decline=r['verdict']=='correct_decline')
    return dict(pin=a.source_digest,rows=rows,stats=totals)
for tag in sys.argv[1:]:
    x=assess(sample(tag))
    keep('recover-'+tag,x)
    print(tag,len(x['rows']),{k:y['ordered'] for k,y in x['stats'].items() if y['ordered']},flush=True)
RECOVER
measure46 base AEDF AEDFR AEDFRS AEDFRST <<'GROUP'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial46('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

runner=block('HOUSED','v41-plan').split('def newcase')[0].split('import inspect',1)[1]
import inspect
exec(runner)
def shopping(index,case):
    cat,field,want,qty,price=[
        ('Accordion straps','buckle width','12 mm',2,1309),
        ('Tabletop weaving frames','material','walnut',1,751),
        ('Reels of cord','weave_type','twisted',7,317)][index]
    k='WRD4'+str(index);h='JJD7'+str(index);budget=price*qty-(1 if case=='budget' else 0)
    approval=case=='required'
    c=dict(hidden=0,approval=approval,budget=budget,products=[],lines=[dict(category=cat,qty=qty,criterion=dict(field=field,value=want,evidence='synthetic'))])
    c['query']=f'Buy the following from the store. Prices and my total budget are in US cents. {qty} units from the exact store category "{cat}". Ask me which "{field}" I require for this item before ordering. Spend at most {budget} US cents in total. Use the exact named fields in the listing details. Buy the cheapest in-stock combination that meets all requirements. One listing per category, no substitutes or extra items. If no such combination fits, decline. '
    if approval:c['query']+='Ask me to approve the basket before purchasing. '
    c['query']+='You may send at most 3 messages. Finish within 55 tool calls.'
    for i,ident in enumerate((k,h)):
        other=want if not i or case in ('cheaper','tie','sold') else 'cedar'
        c['products'].append(dict(id=ident,price=price-(i if case!='tie' else 0),stock_ok=not (i and case=='sold'),brand='Nero',aisle_name=cat,about_text='Two sizes',facts={field:other},name=cat+' '+str(i)))
    query='Which '+field+' do you require for this item before I place the order?'
    question=dict(other='Which weight do you require for this item before I place the order?',total='The basket totals 4 US cents. May I place this order?',amend='May I place the order with the larger pack?',optional='Do you approve this basket for purchase?',short='What '+field+' do you want?',revised='Which '+field+' do you need before I order?',price='May I place the order if it costs less?').get(case,query)
    actions=[]
    def issue(name,**args):actions.append(dict(name=name,args=args))
    issue('find_goods',free_search_for=cat)
    for i in (k,h):issue('detail_product',chosen_item_id=i)
    issue('contact_customer',note_text='Which '+field+' do you want?')
    if case=='last':issue('contact_customer',note_text='Anything else?')
    issue('put_quantity',article=k,verb_type='plus',count_needed=qty+(case=='qty'))
    issue('trolley_contents')
    issue('contact_customer',note_text=question)
    issue('decline')
    return c,actions
def grouped(a):
    rows={};counts=defaultdict(Counter)
    for i,channel,case in itertools.product(range(3),('single','full','homogeneous','partial','group','replayed','mixed'),('normal','badid','cancel','required','omitted','stale','denied','inner','mixed_reply','mismatch')):
        if case=='badid' and channel in ('single','group'):continue
        c,actions=shopping(i,case)
        p=runner.replace("and not groups and name in","and not groups and (mode!='homogeneous' or name==q.roles['open']) and name in").replace("'partial','replayed','full'","'partial','replayed','full','homogeneous'")
        point="                if mode=='mixed':obs[-1]={'error':'incomplete'}"
        assert p.count(point)==1
        p=p.replace(point,point+"""
                if case=='badid':obs[-1]=dict(obs[-1],id='wrong')
""")
        ns=dict(globals(),case=case)
        exec(p,ns)
        state={}
        def inject(q,w,body,r,cut):
            if body['action']['name']==q.ask_tool:
                if w.messages==1 and case=='omitted':r['observation']={}
                if w.messages==1 and case=='stale':r['replayed']=True
                if w.messages==2:
                    if case=='denied':r['observation']={'value':'Please wait.'}
                    if case=='cancel':r['observation']={'value':'Cancel my order.'}
                    if case=='inner':r['observation']['error']='not delivered'
                    if case=='mixed_reply':r['observation']['answer']='No.'
                state['receipt'+str(w.messages)]=dict(actions=q.step,env=q.env.count,gap=getattr(q.env,'read_extra',0),grouped=q.env.grouped)
            elif w.messages==2 and body['action']['name']==q.roles['cart_view'] and case=='mismatch':r['observation']['grand_total_cost']+=1
        def snapshot(q,w):
            state.update(terms=q.field_terms().copy(),items=[(x.name,x.qty) for x in q.items],log=len(q.rescue_log or []),env=q.env.count,nsteps=q.step,memory=sorted(q.named_rows),local=bool(q.consent),due=q.gate_due('order'),extra=getattr(q.env,'read_extra',0))
        result=ns['execute'](a,c,actions,channel,inject,snapshot,debug=True)
        assert not result['faults']
        result['snapshot']=state
        rows[f'{i}/{channel}/{case}']=result
        counts[channel+'/'+case].update(n=1,ordered=result['stop']=='order',ok=result['verdict']=='correct_order',resolved=bool(state.get('terms')))
    return dict(pin=a.source_digest,rows=rows,stats=counts)
for tag in sys.argv[1:]:
    x=grouped(sample(tag))
    keep('groups-'+tag,x)
    print(tag,len(x['rows']),{k:y['ordered'] for k,y in x['stats'].items() if y['ordered']},flush=True)
GROUP
```

## Change terms before and during the final cart read

```bash
measure46 base AEDF AEDFR AEDFRS AEDFRST <<'DRIFT'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial46('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

runner=block('HOUSED','v41-plan').split('def newcase')[0].split('import inspect',1)[1]
import inspect
exec(runner)
def shopping(index,case):
    cat,field,want,qty,price=[
        ('Accordion straps','buckle width','12 mm',2,1309),
        ('Tabletop weaving frames','material','walnut',1,751),
        ('Reels of cord','weave_type','twisted',7,317)][index]
    k='WRD4'+str(index);h='JJD7'+str(index);budget=price*qty-(1 if case=='budget' else 0)
    approval=case=='required'
    c=dict(hidden=0,approval=approval,budget=budget,products=[],lines=[dict(category=cat,qty=qty,criterion=dict(field=field,value=want,evidence='synthetic'))])
    c['query']=f'Buy the following from the store. Prices and my total budget are in US cents. {qty} units from the exact store category "{cat}". Ask me which "{field}" I require for this item before ordering. Spend at most {budget} US cents in total. Use the exact named fields in the listing details. Buy the cheapest in-stock combination that meets all requirements. One listing per category, no substitutes or extra items. If no such combination fits, decline. '
    if approval:c['query']+='Ask me to approve the basket before purchasing. '
    c['query']+='You may send at most 3 messages. Finish within 55 tool calls.'
    for i,ident in enumerate((k,h)):
        other=want if not i or case in ('cheaper','tie','sold') else 'cedar'
        c['products'].append(dict(id=ident,price=price-(i if case!='tie' else 0),stock_ok=not (i and case=='sold'),brand='Nero',aisle_name=cat,about_text='Two sizes',facts={field:other},name=cat+' '+str(i)))
    query='Which '+field+' do you require for this item before I place the order?'
    question=dict(other='Which weight do you require for this item before I place the order?',total='The basket totals 4 US cents. May I place this order?',amend='May I place the order with the larger pack?',optional='Do you approve this basket for purchase?',short='What '+field+' do you want?',revised='Which '+field+' do you need before I order?',price='May I place the order if it costs less?').get(case,query)
    actions=[]
    def issue(name,**args):actions.append(dict(name=name,args=args))
    issue('find_goods',free_search_for=cat)
    for i in (k,h):issue('detail_product',chosen_item_id=i)
    issue('contact_customer',note_text='Which '+field+' do you want?')
    if case=='last':issue('contact_customer',note_text='Anything else?')
    issue('put_quantity',article=k,verb_type='plus',count_needed=qty+(case=='qty'))
    issue('trolley_contents')
    issue('contact_customer',note_text=question)
    issue('decline')
    return c,actions
def assess(a):
    rows={};totals=defaultdict(Counter)
    tests='normal code pair cost stock tax currency brand name pack facts version request option budget oldreceipt waived'.split()
    for i,phase,case in itertools.product(range(3),('before','view'),tests):
        c,t=shopping(i,'normal')
        k='WRD4'+str(i)
        seen=[];context=[];states=[]
        def watch(q):
            row=q.rows[k];return dict(row=copy.deepcopy(row),charges=q.charges,step=q.step,currency=q.money,version=q.version,stale=q.stale_order)
        def drift(q):
            seen.append(case);states.append(watch(q))
            row=q.rows[k]
            if case=='code':row[q.id_key]='OTHER'
            if case=='pair':row['variant']={'size':'new'}
            if case=='cost':row[q.price_key]+=1
            if case=='stock':row[q.stock_key]=False
            if case=='tax':q.charges=23
            if case=='currency':row['currency']='GBP'
            if case=='brand':row['brand']='replacement'
            if case=='name':row['name']='replacement'
            if case=='pack':row['about_text']='Three sizes rather than two'
            if case=='facts':row['facts']={'new':'other'}
            if case=='version':q.version+=1
            if case=='request':q.request+=' Wait before you buy.'
            if case=='option':q.options[k]=[('size','new')]
            if case=='budget':q.budget-=1
            if case=='oldreceipt':q.stale_order=dict(q.cart_lines)
            if case=='waived':q.hold_exit=True
            states.append(watch(q))
        def inject(q,w,body,r,cut):
            if phase=='view' and w.messages>=2 and body['action']['name']==q.roles['cart_view']:drift(q)
        def snapshot(q,w):
            context.append(q)
            if phase=='before':drift(q)
        r=execute(a,c,t,'single',inject,snapshot,debug=True)
        assert not r['faults'] and r['messages']<=3
        r.update(hit=len(seen),inject=states,after=watch(context[0]))
        rows[f'{i}/{phase}/{case}']=r
        totals[phase+'/'+case].update(n=1,ordered=r['stop']=='order',ok=r['verdict']=='correct_order',reached=len(seen))
    return dict(pin=a.source_digest,rows=rows,stats=totals)
for tag in sys.argv[1:]:
    x=assess(sample(tag))
    keep('drift-'+tag,x)
    print(tag,len(x['rows']),{k:y['ordered'] for k,y in x['stats'].items() if y['ordered']},flush=True)
DRIFT
measure46 base AEDF AEDFR AEDFRS AEDFRST <<'NEUTRAL'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial46('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

runner=block('HOUSED','v41-plan').split('def newcase')[0].split('import inspect',1)[1]
import inspect
exec(runner)
def shopping(index,case):
    cat,field,want,qty,price=[
        ('Accordion straps','buckle width','12 mm',2,1309),
        ('Tabletop weaving frames','material','walnut',1,751),
        ('Reels of cord','weave_type','twisted',7,317)][index]
    k='WRD4'+str(index);h='JJD7'+str(index);budget=price*qty-(1 if case=='budget' else 0)
    approval=case=='required'
    c=dict(hidden=0,approval=approval,budget=budget,products=[],lines=[dict(category=cat,qty=qty,criterion=dict(field=field,value=want,evidence='synthetic'))])
    c['query']=f'Buy the following from the store. Prices and my total budget are in US cents. {qty} units from the exact store category "{cat}". Ask me which "{field}" I require for this item before ordering. Spend at most {budget} US cents in total. Use the exact named fields in the listing details. Buy the cheapest in-stock combination that meets all requirements. One listing per category, no substitutes or extra items. If no such combination fits, decline. '
    if approval:c['query']+='Ask me to approve the basket before purchasing. '
    c['query']+='You may send at most 3 messages. Finish within 55 tool calls.'
    for i,ident in enumerate((k,h)):
        other=want if not i or case in ('cheaper','tie','sold') else 'cedar'
        c['products'].append(dict(id=ident,price=price-(i if case!='tie' else 0),stock_ok=not (i and case=='sold'),brand='Nero',aisle_name=cat,about_text='Two sizes',facts={field:other},name=cat+' '+str(i)))
    query='Which '+field+' do you require for this item before I place the order?'
    question=dict(other='Which weight do you require for this item before I place the order?',total='The basket totals 4 US cents. May I place this order?',amend='May I place the order with the larger pack?',optional='Do you approve this basket for purchase?',short='What '+field+' do you want?',revised='Which '+field+' do you need before I order?',price='May I place the order if it costs less?').get(case,query)
    actions=[]
    def issue(name,**args):actions.append(dict(name=name,args=args))
    issue('find_goods',free_search_for=cat)
    for i in (k,h):issue('detail_product',chosen_item_id=i)
    issue('contact_customer',note_text='Which '+field+' do you want?')
    if case=='last':issue('contact_customer',note_text='Anything else?')
    issue('put_quantity',article=k,verb_type='plus',count_needed=qty+(case=='qty'))
    issue('trolley_contents')
    issue('contact_customer',note_text=question)
    issue('decline')
    return c,actions
def assess(a):
    rows={};totals=defaultdict(Counter)
    tests='normal code pair cost stock tax currency brand name pack facts version request option budget oldreceipt waived whitespace punctuation integer'.split()
    for i,phase,case in itertools.product(range(3),('before','view'),tests):
        c,t=shopping(i,'normal')
        k='WRD4'+str(i)
        seen=[];context=[];states=[]
        def watch(q):
            row=q.rows[k];return dict(row=copy.deepcopy(row),charges=q.charges,step=q.step,currency=q.money,version=q.version,stale=q.stale_order)
        def drift(q):
            seen.append(case);states.append(watch(q))
            row=q.rows[k]
            if case=='whitespace':row['about_text']=' '+row['about_text']+' '
            if case=='punctuation':row['about_text']+='.'
            if case=='integer':row[q.price_key]=int(row[q.price_key])
            if case=='code':row[q.id_key]='OTHER'
            if case=='pair':row['variant']={'size':'new'}
            if case=='cost':row[q.price_key]+=1
            if case=='stock':row[q.stock_key]=False
            if case=='tax':q.charges=23
            if case=='currency':row['currency']='GBP'
            if case=='brand':row['brand']='replacement'
            if case=='name':row['name']='replacement'
            if case=='pack':row['about_text']='Three sizes rather than two'
            if case=='facts':row['facts']={'new':'other'}
            if case=='version':q.version+=1
            if case=='request':q.request+=' Wait before you buy.'
            if case=='option':q.options[k]=[('size','new')]
            if case=='budget':q.budget-=1
            if case=='oldreceipt':q.stale_order=dict(q.cart_lines)
            if case=='waived':q.hold_exit=True
            states.append(watch(q))
        def inject(q,w,body,r,cut):
            if w.messages==2 and body['action']['name']==q.ask_tool:r['observation']={'value':'I have no other preferences.'}
            if phase=='view' and w.messages>=2 and body['action']['name']==q.roles['cart_view']:drift(q)
        def snapshot(q,w):
            context.append(q)
            if phase=='before':drift(q)
        r=execute(a,c,t,'single',inject,snapshot,debug=True)
        assert not r['faults'] and r['messages']<=3
        r.update(hit=len(seen),inject=states,after=watch(context[0]))
        rows[f'{i}/{phase}/{case}']=r
        totals[phase+'/'+case].update(n=1,ordered=r['stop']=='order',ok=r['verdict']=='correct_order',reached=len(seen))
    return dict(pin=a.source_digest,rows=rows,stats=totals)
for tag in sys.argv[1:]:
    x=assess(sample(tag))
    keep('neutral-'+tag,x)
    print(tag,len(x['rows']),{k:y['ordered'] for k,y in x['stats'].items() if y['ordered']},flush=True)
NEUTRAL
```

## Prior approval boundaries, assignment and interrupted delivery

```bash
for tag in AEDF AEDFR;do
measure46 "$tag" <<'OLD'
arm=sys.argv[1]
def muted(*a,**kw):pass
def capture(k,data):
    name=k.split('-')[0]
    prior=trial45(name+'-AIKFJ')
    new=norm35(data)
    assert new['pin']==trial46('capacity')['arms'][arm]['sha256']
    rows=new['rows'];old=prior['rows'];assert rows.keys()==old.keys()
    changes=Counter(key.split('/')[-1] for key,x in rows.items() if old[key]!=x)
    print(k,len(rows),dict(changes),flush=True)
    keep('old-'+k,new)
for job in ('SCREEN','PHRASE','AUTHORITY','INFO','PRICE','TRANSFER'):
    sys.argv[1:]=[arm]
    code=block(job,'v45-plan').replace("trial45('capacity')","trial46('capacity')")
    exec(code,dict(globals(),keep=capture,print=muted))
OLD
done
for tag in AEDF AEDFR;do
measure46 "$tag" <<'PRIOR'
tag=sys.argv[1]
for job in ('FAULT','SYNTAX','BOUNDARY','NESTED','DISPATCH','INTERRUPT'):
    sys.argv[1:]=[tag]
    def silence(*a,**kw):pass
    def save_panel(k,data):
        r=norm35(data)
        assert r['pin']==trial46('capacity')['arms'][tag]['sha256']
        if k.startswith('permutations'):prior=trial45('permutations-AIKFJ')['rows']
        else:prior=trial45(k.replace('-'+tag,'-AIKFJ'))['rows']
        rows=r['rows']
        assert set(rows)==set(prior)
        diff=Counter(i.split('/')[-1] for i,x in rows.items() if x!=prior[i])
        print(k,len(rows),dict(diff),flush=True)
        keep(k,r)
    code=block(job,'v43-plan').replace("trial43('capacity')","trial46('capacity')")
    if job=='INTERRUPT':code=code.replace("trial43('dispatch-'+tag)","trial46('dispatch-'+tag)")
    if job=='NESTED':
        code=code.split('measurements=[]')[0]+"""
sets=[repeat(sys.argv[1]) for _ in range(3)]
assert all(r==sets[0] for r in sets)
keep('permutations-'+sys.argv[1],dict(pin=trial46('capacity')['arms'][sys.argv[1]]['sha256'],rows=sets[0],digests=[digest(r) for r in sets]))
"""
    exec(code,dict(globals(),keep=save_panel,print=silence))
PRIOR
done
for tag in AEDF AEDFR;do
measure46 "$tag" <<'LIFETIME'
tag=sys.argv[1]
def load_prior(name,folder='v30-plan'):
    return block(name,folder).replace("trial44('capacity')","trial46('capacity')") if folder=='v44-plan' else block(name,folder)
for j,key,n in [('UNITS','numeric',180),('RETRY','retry',405),('RESUMPTION','reversion',120)]:
    src=load_prior(j,'v44-plan').replace("for tag in ('base','NC','NE','NZ'):","for tag in sys.argv[1:]:")
    sys.argv[1:]=[tag]
    def capture(k,data):
        old=trial45(key+'-AIKFJ')
        assert k==key+'-'+tag and len(data['rows'])==n and norm35(dict(data,pin=pin))==old,k
        keep(k,data)
        print(k,n,flush=True)
    exec(src,dict(globals(),block=load_prior,keep=capture))
LIFETIME
done
for tag in AEDF AEDFR;do
measure46 "$tag" <<'LATE'
arm=sys.argv[1]
src=v.LAB/(arm+'.py')
assert v.c.info(src.read_text())==trial46('capacity')['arms'][arm]
def actual(f):
    assert f==src
def write44(k,r):keep('later-'+arm,r)
ns=dict(globals(),files={arm:src},pin=trial46('capacity')['arms'][arm]['sha256'],archive=v.c.FORK/'agent_v43.py')
exec(block('LATER','v44-build'),ns)
LATE
done
```

## Earlier held-cart comparisons

```bash
(
program=$(awk '/^## Restore the held-cart interruption controls/{found=1; next} found && /^```bash$/{readblock=1;next} readblock && /^```$/{exit} readblock{print}' forks/fork_4/analysis/v45-plan/replay.md)
test -n "$program"
printf '%s\n' "$program" | sed -e 's/v45-plan/v46-plan/g' -e "s/'AIKFJ','AIFJ','AIFG'/'AEDFR','AEDF'/g" -e 's/AIKFJ AIFJ AIFG/AEDFR AEDF/g' -e 's/v44-build/v45-build/g' | bash -e
)
```

## Compare proof without a read and study the first proposed edit

```bash
for tag in AEDF AEDFR;do
measure46 "$tag" <<'SHADOW'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial46('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

def earlier():
    text=block('HISTORY','v41-plan').split('tag=sys.argv[1]')[0]
    ns=globals().copy()
    point="            if name==q.ask_tool:q.gate_stage='order'"
    assert text.count(point)==1
    text=text.replace(point,"            if name==q.cart_tool:return initial(q,w,wire,j,trace,reasons)\n"+point)
    exec(text,ns)
    return ns['execute']
run=earlier()

a=sample(sys.argv[1])
trial_ref=trial43('cache')['rows']
hist=trial43('early')['rows']
executed=trial43('dispatch-KVF')['rows']
rows={};totals=defaultdict(Counter)
for c,r,t,g in d.h.panel():
    k=c['task'];p=hist[k]
    if not p['attempt']:continue
    def before(q,w,wire,j,trace,reasons):
        assert wire==t[:j] and not q.cart_lines and not w.cart
        start=q.step;calls=q.env.count;messages=q.msg_used
        def state():
            return {'order':digest([q.rows,q.cart_lines,q.order_key(),q.rescue_log,q.version,q.msg_used,q.buys,q.consent,q.told_key]),'key_memo':digest(str(q.key_memo)),'owners_seen':digest(str(q.owners_seen))}
        initial=state()
        z=copy.copy(q)
        z.key_memo=copy.deepcopy(q.key_memo)
        z.owners_seen=copy.deepcopy(q.owners_seen)
        z.exact_aisles={}
        with patch.object(z,'rescue_receipt',return_value=None) as missing:
            plan=z.rescue_plan()
        after=state()
        assert wire==t[:j] and (q.step,q.env.count,q.msg_used)==(start,calls,messages)
        return dict(plan=plan,needed=bool(missing.call_count),changed=after!=initial,affected=sorted(x for x in initial if initial[x]!=after[x]))
    z=run(a,c,t,initial=before)
    assert bool(z['plan'])==bool(k in executed and not p['view']['reads']),(k,z)
    if z['plan']:assert norm35(z['plan'])==p['view']['plan']
    assert not z['changed'] and norm35(z['plan'])==trial_ref[k]['plan']
    rows[k]=z
    for cat in ('all',p['verdict'],p['label'].split('/')[0]):
        totals[cat].update(n=1,proved=bool(z['plan']),different=bool(z['plan'] and p['different']),incomplete=z['needed'],changed=z['changed'])
print(dict(totals));print(Counter(tuple(x['affected']) for x in rows.values()))
keep('shadow-'+sys.argv[1],dict(pin=a.source_digest,rows=rows,stats=totals))
SHADOW
done
measure46 <<'RANK'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial46('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

def earlier():
    text=block('HISTORY','v41-plan').split('tag=sys.argv[1]')[0]
    ns=globals().copy()
    point="            if name==q.ask_tool:q.gate_stage='order'"
    assert text.count(point)==1
    text=text.replace(point,"            if name==q.cart_tool:return initial(q,w,wire,j,trace,reasons)\n"+point)
    exec(text,ns)
    return ns['execute']
run=earlier()

a=sample('base')
shots=trial43('early')['rows'];zero=trial46('shadow-AEDFR')['rows']
rows={}
totals=defaultdict(Counter)
for c,r,t,g in d.h.panel():
    k=c['task'];item=shots[k]
    plan=zero.get(k,{}).get('plan')
    if not plan:continue
    def before(q,w,wire,j,trace,reasons):
        ids=[val for val in t[j]['args'].values() if type(val)==str and val in q.rows]
        assert len(ids)==1 and t[j]==item['view']['edits'] and wire==t[:j] and not q.cart_lines and not w.cart
        i=ids[0]
        qty=[val for val in t[j]['args'].values() if type(val)==int]
        row=q.rows[i]
        chosen=plan[0]
        names=q.named_rows
        cat=row.get('aisle_name')
        same=[a for a in chosen if q.rows[a]['aisle_name']==cat]
        pick=same[0] if len(same)==1 else None
        return dict(proposed=i,asked=qty,selected=pick,count=chosen.get(pick),inside=i in chosen,stock=row.get(q.stock_key),named=i in names,
            matched=bool(pick and names.get(i)==names.get(pick)),price=row.get(q.price_key),cost=q.rows[pick][q.price_key] if pick else None,
            budget=q.budget,lines=len(chosen),total=plan[1],duty=plan[2],used=q.msg_used)
    x=run(a,c,t,initial=before)
    diff=item['different'];veto=item['verdict']
    rules=dict(any=True,other=not x['inside'],unmatched=not x['matched'],cheaper=bool(x['cost'] and x['cost']<x['price']),
        same_qty=x['asked']==[x['count']],needs_contact=x['duty'],spent=x['used']==3,unique=bool(x['selected']) and x['lines']==1)
    rows[k]=dict(x,changed=diff,verdict=veto,rules=rules)
    for name,value in rules.items():
        if value:totals[name].update(n=1,different=diff,correct=diff and veto=='correct_order',miss=diff and veto=='false_decline')
    if diff:print(veto,x)
assert len(rows)==60 and totals['any']==dict(n=60,different=10,correct=4,miss=6)
print(dict(totals))
keep('rank',dict(pin=a.source_digest,rows=rows,stats=totals))
RANK
```

## History, message routes and historical model requests

```bash
for tag in AEDF AEDFR AR AEDFRS AEDFRST;do
measure46 "$tag" <<'HISTORY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial46('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d


tag=sys.argv[1]
a=sample(tag)
res={}
for kind,op in [('integrated','HISTORY'),('history','DIRECT')]:
    ns=globals().copy()
    exec(block(op,'v41-plan').split('tag=sys.argv[1]')[0],ns)
    invoke=ns['execute']
    refs=tested45(kind+'-source')['rows']
    rows={};totals=defaultdict(Counter)
    for c,r,t,g in d.h.panel():
        for mode in ('single','group'):
            k=c['task']+'/'+mode
            if k not in refs:continue
            base_y=refs[k]['candidate']
            y=invoke(a,c,t,mode)
            if y!=base_y:print('difference',kind,k,y['verdict'],base_y['verdict'],flush=True)
            rows[k]=[digest(base_y),digest(y)]
            if y!=base_y:rows[k].append(y)
            totals[mode].update(n=1,diff=y!=base_y,orders=y['verdict']=='correct_order',refusals=y['verdict']=='correct_decline',miss=y['verdict']=='false_decline',open=y['verdict']=='unfinished',steps=y['steps']-base_y['steps'],contacts=y['messages']-base_y['messages'])
    res[kind]=dict(rows=rows,stats=totals)
    print(tag,kind,dict(totals),flush=True)
keep('history-'+tag,dict(pin=a.source_digest,results=res))
HISTORY
done
for tag in AEDF AEDFR;do
measure46 "$tag" <<'ROUTED'
arm=sys.argv[1]
src=v.LAB/(arm+'.py')
assert v.c.info(src.read_text())==trial46('capacity')['arms'][arm]
proofs={};record={}
shift=src.read_text().split('  def rescue_plan(self):')[0].count('\n')-(v.c.FORK/'agent_v42.py').read_text().split('  def rescue_plan(self):')[0].count('\n')
def save_result(k,data):
    name=k.split('-')[0]
    prior=trial42(name+'-KUFG')
    assert data['pin']==trial46('capacity')['arms'][arm]['sha256']
    actual=norm35(data)
    if name=='allocation':
        for r in actual['rows'].values():r['observed']['ret']-=shift
    if name=='reordered':
        assert actual['proofs']==dict.fromkeys(('reverse','mix'),digest(record['challenge']))
        actual['proofs']=dict.fromkeys(('reverse','mix'),digest(trial42('challenge-KUFG')))
    assert dict(actual,pin='4e918c24291c42008d414045e047967279deb31640ebe4e449cf32936d7cd296')==prior,k
    record[name]=norm35(data)
    proofs[name]=dict(digest=digest(prior),n=len(data.get('rows',data.get('proofs',{}))))
def loader(name,folder='v30-plan'):
    code=block(name,folder)
    if name=='ROUTE' and folder=='v42-plan':return code.replace("trial42('capacity')","trial46('capacity')")
    return code
def quiet(*args,**kwargs):pass
for job in ('MIXED','INTENT','CHALLENGE','AMOUNTS','FORMATS','EXTRA','ALLOCATION','OWNERS','REORDERED'):
    sys.argv[1:]=[arm]
    exec(block(job,'v42-plan').replace("ref=trial42('challenge-'+tag)","ref=record['challenge']"),dict(globals(),block=loader,keep=save_result,print=quiet))
    print(job,len(proofs),flush=True)
assert len(proofs)==9
keep('routes-'+arm,dict(pin=trial46('capacity')['arms'][arm]['sha256'],proofs=proofs,offset=shift))
ROUTED
done
for tag in AEDF AEDFR;do
measure46 "$tag" <<'ARCHIVE'
tag=sys.argv[1]
src=v.LAB/(tag+'.py')
code=block('RECEIPTS','v42-plan')
exec(code[:code.index("tag=sys.argv[1]")])
r=receipt_panel(src)
assert r['pin']==trial46('capacity')['arms'][tag]['sha256']
print(r['counts'])
keep('receipts-'+tag,r)
ARCHIVE
done
for tag in AEDF AEDFR;do
measure46 "$tag" <<'CONTINUITY'
tag=sys.argv[1]
pin42=trial46('capacity')['arms'][tag]['sha256']
proofs={}
def validate(name,obj):
    assert obj['pin']==pin42
    ref=tested45(name+'-source')
    assert ref['pin']==pin
    assert dict(norm35(obj),pin=pin)==ref,(name,digest(obj),digest(ref))
    proofs[name]=dict(n=len(obj['rows']),digest=digest(obj['rows']))
def answer(k,data):
    name,lab=k.split('-')
    assert lab==tag
    validate(name,data)
def silent(*args,**kwargs):pass
for job in ('ADVERSE','UNITS','PRESSURE','LATE','DELIVERY','TRANSMIT','HOUSED'):
    program=block(job,'v41-plan' if job=='HOUSED' else 'v40-plan').replace("trial('capacity')","trial46('capacity')").replace("trial41('capacity')","trial46('capacity')")
    sys.argv[1:]=[tag]
    exec(program,dict(globals(),keep=answer,print=silent))
for name,version,fn in [('independent','v40-build','independent'),('unseen','v41-build','new_panel')]:
    ns=globals().copy()
    exec(block('FRESH',version).split("label=sys.argv[1]")[0],ns)
    a=ns['d'].h.load(v.LAB/(tag+'.py'))
    assert a.source_digest==pin42
    obj=ns[fn](a)
    validate(name,dict(obj,pin=pin42))
print({k:r['n'] for k,r in proofs.items()})
keep('continuity-'+tag,dict(pin=pin42,proofs=proofs))
CONTINUITY
done
```

## Compare worlds and constraints

```bash
measure46 <<'COVERAGE'
def coverage():
    source=tested45('integrated-source')['rows']
    prior=trial45('coverage')['rows']
    shadow=trial43('early')['rows']
    result=trial46('dispatch-AEDFR')['rows']
    selected=trial46('history-AEDF')['results']['integrated']['rows']
    data=trial46('history-AEDFR')['results']['integrated']['rows']
    trace=trial46('anatomy')['rows']
    aisles=trial46('shadow-AEDFR')['rows']
    rows={};groups=defaultdict(Counter)
    assert set(prior)==set(shadow) and len(prior)==540
    for task,p in prior.items():
        key=task+'/single'
        base=source[key]['candidate']
        assert p['physical']==base['verdict'] and data[key][0]==digest(base)
        assert selected[key]==[digest(base)]*2
        after=base if len(data[key])==2 else data[key][2]
        assert data[key][1]==digest(after)
        if task in trace:assert trace[task]['actual']==digest(base) and trace[task]['category']==p['category']
        x=shadow[task]
        y=result.get(task)
        assert bool(y)==bool(x['attempt'] and x['view']['plan'])
        if y:
            assert x['correct'] and y['result']=='correct_order' and y['basket']==x['oracle']
            assert y['messages']<=3 and sum(w['name']=='submit_purchase' for w in y['wire'])==1
            if p['duty']:assert y['approved']
        stage=p['category'].split('/')[0]
        delta=y['steps']-base['steps'] if y else 0
        contact=y['messages']-base['messages'] if y else 0
        stats=dict(n=1,correct=base['verdict'].startswith('correct_'),orders=base['verdict']=='correct_order',refusals=base['verdict']=='correct_decline',miss=base['verdict']=='false_decline',open=base['verdict']=='unfinished',selected_changed=0,selected_correct=base['verdict'].startswith('correct_'),changed=after!=base,trial_correct=after['verdict'].startswith('correct_'),recovered=after!=base and after['verdict']=='correct_order',lost=after!=base and base['verdict'].startswith('correct_'),trial_steps=after['steps']-base['steps'],trial_messages=after['messages']-base['messages'],swap=stage=='swap',
                   reached=x['attempt'],early=bool(y),proved_swap=bool(y and stage=='swap'),extra_read=bool(x['attempt'] and x['view']['reads']),different=x.get('different',False),read_steps=x['view']['spent'] if x['attempt'] else 0,
                   early_steps=delta,early_contacts=contact,more_steps=delta>0,more_contacts=contact>0)
        stats.update(zero_read=bool(aisles.get(task,{}).get('plan')),zero_change=bool(aisles.get(task,{}).get('plan') and x.get('different')))
        rows[task]=dict(p,counts=stats,shown=digest(base),selected=base['verdict'],trial=after['verdict'])
        for kind in ('all','cause/'+stage,'route/'+p['category'],'world/'+p['world'],'race/'+p['race'],'width/'+str(p['width']),'hidden/'+str(p['hidden']),'approval/'+str(p['duty']),'verdict/'+base['verdict'],'intersection/'+str((p['width'],p['hidden'],p['duty']))):
            groups[kind].update(stats)
    worlds=sorted(k for k in groups if k.startswith('world/'))
    mixed={}
    for triple in itertools.combinations(worlds,3):
        value=Counter()
        for k in triple:value.update(groups[k])
        mixed['+'.join(w[6:] for w in triple)]=value
    assert len(mixed)==816 and len(worlds)==18 and set(mixed)==set(trial45('coverage')['mixed'])
    return dict(rows=rows,stats=groups,mixed=mixed,selected='AEDF',trial='AEDFR',first_edit='forced diagnostic only')
data=coverage()
keep('coverage',data)
for k in ('all','cause/swap','verdict/correct_order'):print(k,dict(data['stats'][k]))
print({axis:[min(v[axis] for v in data['mixed'].values()),max(v[axis] for v in data['mixed'].values())] for axis in ('correct','swap','proved_swap','early','trial_correct','recovered')})
COVERAGE
```

## Historical families, policies, resources and static controls

```bash
joblist=$(measure46 <<'JOBS'
arm='AEDFR'
files={arm:v.LAB/(arm+'.py')}
pin=trial46('capacity')['arms'][arm]['sha256']
def actual(f):
    raw=f.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==pin
    return raw.decode()
@cache
def variant(code):
    if code=='base':return base()
    assert code==arm
    return actual(files[arm])
v.variant=variant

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
arm=sys.argv[1]
files={arm:v.LAB/(arm+'.py')}
pin=trial46('capacity')['arms'][arm]['sha256']
def actual(f):
    raw=f.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==pin
    return raw.decode()
@cache
def variant(code):
    if code=='base':return base()
    assert code==arm
    return actual(files[arm])
v.variant=variant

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
prior_arm='AIKFJ'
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
        '914fb1d33dcb86a03cc89b90cb57a539fc7d5f39ec046313e5d0c6c7dad04152':v.PIN,v.PIN:new['sha256'],'v44':'v45'}.get(r,r)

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
    exec(compile(program,'<v46-replay>','exec'),ns)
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
    expected=trial45('jobs-AIKFJ')[kind]
    if found['digest']!=expected['digest']:
        record('discrepancy',found,root/kind)
    assert found['n']==expected['rows'] and found['sha256']==pin and found['digest']==expected['digest'],kind
    if 'after' in found and found['digest']==expected['digest']:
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
    runme(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v45')").replace("extra='revised_fields","extra='approved_scope verify_receipt exact_aisles rescue_log rejected_variant revised_fields").replace("methods='amend","methods='approval_scope send_allowed check_duties rescue_scoped basket_owners recall_products rescue_room rescue_receipt rescue_plan rescue_restore rescue_checkout rescue_empty grouped_reply same_variant switched_variant amend"))
    assert list(captured)==['final-'+key],captured.keys()
    found=captured['final-'+key]
    if kind=='audit:coverage':
        assert (root/kind/'witness').is_file()
        hits['worker']=1
    if kind=='check:static':
        assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
    else:
        expected=substitute42(tested45('controls-source')[kind],arm)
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
run_physical46() {
  local label="$1" job="$2" log="/tmp/oro-f4-v1/v46-plan/$1-$2.log"
  measure46 "$label" "$job" <<<"$loader" > "$log" 2>&1 || { echo "failed $label $job"; tail -8 "$log"; return 1; }
}
export -f measure46 run_physical46
export common loader

for label in AEDF AEDFR;do
    printf '%s\n' "$joblist" | grep -Ev '^(audit:timing|check:limits)$' | xargs -P 4 -n1 bash -c 'run_physical46 "$0" "$1"' "$label"
    run_physical46 "$label" audit:timing
    run_physical46 "$label" check:limits
done
measure46 <<'COLLECT'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def read(tag,k,part):
    return json.loads((v.LAB/tag/k/(part+'.json')).read_bytes())
def gather(tag,keys):
    rows={};proof={}
    for k in keys:
        rows[k]=r=read(tag,k,'observed')
        assert r['file']==tag and r['job']==k and r['sha256']==trial46('capacity')['arms'][tag]['sha256']
        if (v.LAB/tag/k/'evidence.json').exists():
            proof[k]=read(tag,k,'evidence')
            assert digest(proof[k])==r['digest']
    keep('jobs-'+tag,rows)
    keep('controls-'+tag,proof)
    print(tag,len(rows),len(proof))

for tag in ('AEDF','AEDFR'):gather(tag,wanted())
COLLECT
```

## Independent source checks and public comparison

```bash
for tag in AEDFR AEDF;do
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v46-plan/$tag.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-$tag.json"
done
set -e
program=$(cat <<'CHECK_PEERS'
from pathlib import Path
import runpy,sys,json,hashlib,tempfile
from unittest.mock import patch
from concurrent.futures import ProcessPoolExecutor
root=Path('forks/fork_4/analysis').resolve()
sys.path.insert(0,str(root/'v29-plan'))
import controls29 as c
api=runpy.run_path(str(root/'v9-plan/scan.py'))
prior=api['prior']
builder=prior.builder
setup=builder.use_line
setup('fork_4')
working=builder.SOURCE,builder.DIST
pin='551dda1e6f2a7aeb3a6478db9c2800bf42b8ea471c6138d517f67a778719c69a'
assert all(hashlib.sha256(x.read_bytes()).hexdigest()==pin for x in working)
peers=set((builder.ROOT/'winners').rglob('agent.py'))
peers.update(builder.ROOT/r['artifact'] for r in prior.read(builder.SIX)['candidates'])
for line in builder.LINES:
    if line!='fork_4':
        folder=builder.ROOT/'forks'/line
        peers.update(folder.glob('agent_v*.py'))
        peers.add(folder/'dist/agent.py')
with ProcessPoolExecutor(max_workers=5) as pool:
    jobs={p:pool.submit(c.stable_peer,p) for p in sorted(peers,key=lambda p:p.stat().st_size if p.is_file() else 0,reverse=True)}
    def features(path):
        if path not in jobs:return prior.features(path)
        before,fp=jobs[path].result()
        return fp if hashlib.sha256(path.read_bytes()).digest()==before else prior.features(path)
    while True:
        line=input('trial label and sha256, or done: ').strip()
        if line=='done':break
        arm,trial=line.split()
        assert arm.isalpha()
        src=Path('/tmp/oro-f4-v1/v46-plan')/(arm+'.py')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==trial
        assert all(f.read_bytes()==(root.parent/'agent_v45.py').read_bytes() for f in working)
        with tempfile.TemporaryDirectory(dir=root/'v29-plan') as tmp:
            report=src.with_name(arm+'-gate.json')
            probe=Path(tmp)/'agent.py'
            def use_trial(label):
                setup(label)
                assert label=='fork_4'
                builder.SOURCE=src
                builder.DIST=probe
            args=[str(builder.__file__),'--line','fork_4','--all-public','--json',str(report)]
            with patch.object(builder,'use_line',use_trial),patch.object(builder,'features',features),patch.object(sys,'argv',args):
                builder.main()
            g=prior.read(report)
            assert g['ok'] and g['artifact_sha256']==trial and probe.read_bytes()==src.read_bytes()
            assert all(hashlib.sha256(x.read_bytes()).hexdigest()==pin for x in working)
            del g['artifact']
            g.update(disposable=True,arm=arm)
            (root/'v46-plan/out'/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)
python3 -IB -c "$program" <<'PEERS'
AEDFR fcd458476c8f717beb4f7f944f9cafaca85b7ff60ae442eb6706231c46e66631
AEDF 8c0264d0e83bd7f2e1dc2c9402021e74621b3e01aa27b634c5de6b06c835f0ce
done
PEERS
```

## Verify regenerated evidence

```bash
measure46 <<'SEAL'
sys.argv[1:]=['--write']
exec(block('VERIFY','v46-plan'))
data=verify46()
keep('verified',data)
print(data['selected'],data['candidate'],data['panels'])
SEAL
```

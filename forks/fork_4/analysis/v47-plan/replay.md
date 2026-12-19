# fork_4 v47 planning evidence and reproduction

Run the first two blocks together from private/oro to verify saved results offline. All later blocks regenerate evidence in order on an isolated copy with frozen v46, earlier evidence, and local historical inputs. Use an empty temporary work directory at the documented path. Execute in one shell without external requests. The public file set and timing measurements may change independently. All inspected examples are development evidence.
## Frozen input and readers

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v47-plan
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
v.BASE='a30cd652b042555b925990847d9126c748e8db48'
v.PIN='8c0264d0e83bd7f2e1dc2c9402021e74621b3e01aa27b634c5de6b06c835f0ce'
v.LAB=Path('/tmp/oro-f4-v1/v47-plan')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v47-plan'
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
    raw=v.c.git(v.BASE,'agent_v46.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v46.py',))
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
b=p.parent/'v46-build'
build='ef45d30e64af00752937b76ca096d23f9e1ab350'
def write39(k,x,folder=b/'out'):
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v39-build')
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}

pin=v.PIN
archive=v.c.FORK/'agent_v46.py'
def check47():
    src=base().encode()
    assert v.c.git(build,'agent.py')==v.c.git(build,'dist/agent.py')==src
    assert tested46('verified')['identity']['sha256']==pin and len(src)==899109
    for name in ('agent_v46.json','dist/gate-v46.json'):
        raw=v.c.git(v.BASE,name)
        assert raw==(v.c.FORK/name).read_bytes()
    assert json.loads(archive.with_suffix('.json').read_bytes())['build_commit']==build
    assert v.c.git(build,'analysis/v46-build/out/verified.json')==(b/'out/verified.json').read_bytes()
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
def trial46(k):return out(k,'v46-plan')

def tested46(k):return out(k,'v46-build')
def trial47(k):return json.loads((work/'out'/(k+'.json')).read_bytes())
COMMON
)
measure47() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
```

## Verify the recorded decision

```bash
measure47 <<'VERIFY'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
prior_arm='AEDF'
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
        '551dda1e6f2a7aeb3a6478db9c2800bf42b8ea471c6138d517f67a778719c69a':v.PIN,v.PIN:new['sha256'],'v45':'v46'}.get(r,r)

def variant(code):
    if code=='base':return base()
    raise ValueError(code)
@cache
def profile(label):
    return v.c.info(base()) if label=='base' else trial47('capacity')['arms'][label]
def compare_deck(tag):
    rows=trial47('jobs-'+tag);ctrl=trial47('controls-'+tag)
    pin=profile(tag)['sha256']
    assert sorted(rows)==wanted() and len(ctrl)==45
    priorjobs=tested46('jobs-source')
    previous=tested46('controls-source')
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
            methods={'Ending.rescue_checkout'}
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
    orig=trial47('origin-'+tag)
    assert orig['sha256']==pin and orig['static_checks_pass'] and not orig['team']['unique_unexplained_matches']
    g=trial47('scan-'+tag)
    assert g['ok'] and g['disposable'] and g['compared']>=457 and g['artifact_sha256']==pin
    assert g['source_bytes']==g['artifact_bytes']==profile(tag)['bytes']<900000
    tape=trial47('receipts-'+tag)
    assert tape['pin']==pin and tape['episodes']==tested46('receipts-source')['episodes'] and tape['counts']==tested46('receipts-source')['counts']
    return dict(jobs=len(rows),observations=total,retained=146,exact=146-len(changed),reviewed=changed,inherited=34,controls=11,compared=g['compared'],delta=ctrl['audit:timing']['medians'],limit=ctrl['check:limits']['result']['median_ms'],prefixes=74,identical=65)

def arm47(key,tag):
    r=trial47(key+'-'+tag)
    assert r['pin']==profile(tag)['sha256'],(key,tag)
    return r
def histories47(tag):
    result=arm47('history',tag)['results'];stats={}
    for name,n in (('integrated',703),('history',578)):
        ref=tested46(name+'-source')
        x=result[name]
        assert len(x['rows'])==n and ref['rows'].keys()==x['rows'].keys()
        totals=defaultdict(Counter)
        for k,r in ref['rows'].items():
            task,mode=k.split('/')
            b=r['candidate'];entry=x['rows'][k]
            z=entry[2] if len(entry)==3 else b
            assert entry[:2]==[digest(b),digest(z)] and not z['faults']
            if z!=b:
                assert 'R' in tag and trial47('anatomy')['rows'][task]['category']=='equal/transcript'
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
    for name in ('fault','syntax','boundary','dispatch','interrupt','permutations','routes','later','shadow','numeric','retry','reversion'):
        x=arm47(name,tag)
        assert dict(x,pin=pin)==trial46(name+'-AEDF'),(tag,name)
        proofs[name]=digest(x)
    prior=trial46('continuity-AEDF')['proofs']
    results=arm47('continuity',tag)['proofs']
    assert len(prior)==len(results)==9
    assert {k for k in prior if prior[k]!=results[k]}=={'late'}
    late=arm47('late',tag)['rows'];old=tested46('late-source')['rows']
    assert results['late']==dict(n=126,digest=digest(late))
    changed=[k for k,r in late.items() if r!=old[k]]
    assert len(late)==len(old)==126 and set(changed)=={f'{n}/view/{case}' for n in (1,2,3) for case in ('fee','price')}
    for k in changed:
        n=int(k[0]);y=late[k];b=old[k]
        assert y['prefix']==b['prefix'] and not y['faults'] and not y['cart'] and not y['messages']
        assert y['wire'][:len(b['wire'])-2]==b['wire'][:-2]
        assert [x['name'] for x in y['wire'][len(b['wire'])-2:]]==['trolley_contents']+['put_quantity']*n+['decline']
        assert all(t['args']['verb_type']=='discard' for t in y['wire'][-n-1:-1])
        assert y['verdict']=='false_decline' and b['verdict']=='correct_order' and y['steps']==b['steps']+n
    prior=arm47('old',tag)['proofs']
    assert len(prior)==9
    for k,vv in prior.items():
        rows=trial46(k+'-AEDF')['rows']
        assert vv==dict(rows=len(rows),digest=digest(rows))
    review=arm47('review',tag)
    assert dict(review,pin=pin)==tested46('independent46-source') and len(review['rows'])==1155
    x=arm47('fresh',tag)
    assert len(x['cases'])==570 and x['cases']==tested46('fresh-source')['cases'] and not x['changes']
    return dict(proofs=proofs,continuity=results,late=changed,older=prior,review=1155,fresh=570)
def screens47():
    cap=trial47('capacity')
    assert len(cap['arms'])==14 and cap['reference']==check47()
    ns=globals().copy()
    exec(block('VARIANTS','v47-plan').split('tags={}')[0],ns)
    for k,x in cap['arms'].items():
        src=ns['patch47'](k)
        compile(src,'agent.py','exec')
        assert v.c.info(src)==x and 0<=x['usable']==899999-x['bytes']
    first=trial47('first');life=trial47('timeline')
    assert first['pin']==life['pin']==pin and len(first['rows'])==len(life['rows'])==417
    stops=Counter()
    for k,r in first['rows'].items():
        x=life['rows'][k];events=x['events']
        assert x['match']==digest(lookup[k+'/single']['candidate'])
        assert x['verdict']==r['verdict'] and r['stock'] is True and r['quantity_ok'] and r['first']==events[0]['sku']
        assert r['qty']==events[0]['quantity'] and r['state']==events[0]['state']
        for e in events:
            if e['verb']=='discard':
                assert e['exit'] and not e['proved']
                stops[e['exit']]+=1
    assert sum(stops.values())==124
    stats=life['stats']['all']
    assert [stats[k] for k in 'edits removals discard first_conflict first_unknown later_only full_change proofs'.split()]==[802,124,42,30,67,6,26,0]
    assert [first['stats']['cause/swap'][k] for k in ('n','conflict','unknown')]==[80,20,42]
    assert [life['stats']['cause/swap'][k] for k in ('later_only','full_change')]==[6,14]
    return dict(capacity=cap['arms'],first=first['stats']['all'],lifetime=stats,discard_exits=dict(sorted((str(k),v) for k,v in stops.items())))
def examine47():
    result={}
    for tag in ['base',*trial47('capacity')['arms']]:
        record=result[tag]={}
        use=any(x in tag for x in 'RV')
        wide='V' in tag
        tight='S' in tag
        desc=tight or 'N' in tag
        ids=desc or 'I' in tag
        snap='H' in tag
        for key,n in [('recover',510),('groups',204),('drift',102),('neutral',120)]:
            data=arm47(key,tag)
            old=arm47(key,'base')['rows']
            assert data['rows'].keys()==old.keys() and len(old)==n
            ordered=Counter();extra=Counter()
            for k,r in data['rows'].items():
                b=old[k]
                assert not r['faults'] and b['prefix']==r['prefix'] and r['cart']==b['cart'] and b['messages']==r['messages']<=3
                i,phase,case=k.split('/')
                if r['steps']!=b['steps']:extra[case]+=1
                if r['stop']=='order':
                    ordered[case if key=='recover' else phase+'/'+case]+=1
                    if key=='recover':
                        assert r['verdict']=='correct_order' and b['verdict']=='false_decline'
                        assert not r['entry']['due'] and (wide or not r['entry']['local'])
                        assert r['steps']-b['steps']==1+(case=='unread') and [x['args'] for x in r['wire'][-2:]]==[{},{}]
                if key in ('neutral','drift'):
                    assert r['hit']==int(use or phase=='before' or key=='neutral'),(tag,key,k)
                    if not r['hit']:continue
                    if phase=='view' and case in ('cost','tax'):
                        a,y=r['inject']
                        def amount(x):return (x['row']['price'],x['charges'])
                        assert amount(a)!=amount(y) and amount(a)==amount(r['after'])
            if key=='recover':
                wanted='normal last short revised sold unread'.split()+('other amend optional price'.split() if wide else [])
                expected=dict.fromkeys(wanted,12) if use else {}
                assert extra==(dict.fromkeys(wanted+['mismatch','receipt'],12) if use else {}),(tag,key,extra)
            elif key=='groups':
                expected=dict.fromkeys(('single/normal','group/normal','partial/normal','homogeneous/normal'),3) if use else {}
                for i in range(3):
                    mixed,same=(data['rows'][f'{i}/{name}/normal']['snapshot'] for name in ('full','homogeneous'))
                    assert mixed['extra'] is None and not mixed['terms'] and same['extra']==1 and same['terms']
                    assert all(x['log']==x['nsteps']==7 and x['env']==6 for x in (mixed,same))
            else:
                target={'before/normal','before/version','view/normal'}
                if key=='neutral':
                    target.update(('before/integer','view/integer'))
                    if not tight:target.update(('view/whitespace','view/punctuation'))
                if not ids:target.update(('view/code','view/pair','view/currency'))
                if not desc:target.add('view/pack')
                if not snap:target.update(('view/cost','view/tax'))
                expected=dict.fromkeys(target,3) if key=='neutral' or use else {}
            assert ordered==expected,(key,tag,ordered,expected)
            record[key]=dict(n=n,ordered=ordered,extra=extra)
        if tag in ('base','N','H','SH','NH','NHR'):
            old=arm47('checkout','base')['rows']
            rows=arm47('checkout',tag)['rows']
            assert len(old)==250 and rows.keys()==old.keys()
            stops=Counter();changes=Counter()
            for k,r in rows.items():
                b=old[k];case=k.split('/')[-1]
                assert not r['faults'] and b['prefix']==r['prefix'] and r['cart']==b['cart']
                if b!=r:
                    assert r['messages']<=b['messages'] and r['stop']=='decline' and r['verdict']=='false_decline'
                    changes[case]+=1
                    if b['stop']=='order':stops[case]+=1
            cases=(['cost','charges'] if snap else [])+('id variant packaging decimal code_edit currency'.split() if ids else [])+(['spacing','period'] if tight else [])
            assert changes==dict.fromkeys(cases,10),(tag,changes)
            assert stops=={s:5 if s=='currency' else 10 for s in cases},(tag,stops)
            record['checkout']=dict(n=250,stops=stops,changed=changes)
    for k in ('checkout','neutral'):
        x=arm47(k,'NH')['rows'];y=arm47(k,'NHR')['rows']
        assert all(dict(v,trace=[])==dict(y[i],trace=[]) for i,v in x.items())
    return result
def verify47():
    current=check47()
    assert v.c.git('ef45d30e64af00752937b76ca096d23f9e1ab350','agent.py')==v.c.git(build,'dist/agent.py')==base().encode()
    for version in (v.BASE,build):
        assert v.c.git(version,'agent.py')==v.c.git(version,'dist/agent.py')==base().encode()
    report=json.loads(v.c.git(v.BASE,'dist/gate-v46.json'))
    assert report['ok'] and report['artifact_sha256']==pin and report['compared']>=467
    assert tested46('gate')['compared']>=467 and tested46('gate')['ok'] and tested46('verified')['release']=='hold'
    evidence=trial47('anatomy'); assert evidence['pin']==pin and len(evidence['rows'])==132
    assert sum(evidence['counts'].values())==132
    for task,r in evidence['rows'].items():
        old=lookup[task+'/single']['candidate']
        assert r['actual']==digest(old) and r['verdict']==old['verdict'] and r['category']==labels[task]['category']
    assert evidence['counts']=={'empty/plan@12787':1,'empty/term@12699':6,'equal/new-order@12824':9,'equal/no-contact@12714':16,'equal/prior-edit@12772':2,'equal/transcript@12730':2,'prefix/prefix@None':6,'swap/contact@12714':2,'swap/coverage@12760':5,'swap/removal@12760':61,'swap/steps@12720':12,'unknown/field@12755':4,'unknown/term@12699':6}
    comparisons=screens47()
    research=examine47()
    histories={t:histories47(t) for t in ('NH','NHR')}
    exercises={tag:validate_paths(tag) for tag in ('NH','NHR')}
    decks={tag:compare_deck(tag) for tag in ('NH','NHR')}
    assert all(x['exact']==146 and not x['reviewed'] for x in decks.values())
    times=trial47('timing')
    for t in ('NH','NHR'):
        assert len(times[t])==3
        for n,item in enumerate(times[t]):
            for k,raw in item.items():
                reference=trial47('controls-'+t)[k]
                if n==0:assert raw==reference
                assert raw['sha256']==reference['sha256']==profile(t)['sha256']
                if k=='audit:timing':
                    assert raw['digests']==reference['digests'] and raw['baseline']==pin and not raw['needs_review']
                else:
                    assert k=='check:limits' and raw['result']['results']==reference['result']['results'] and not raw['result']['needs_review']
            assert len(item)==2
    x=trial47('coverage')
    ns=globals().copy()
    exec(block('COVERAGE','v47-plan').split('data=coverage()')[0],ns)
    assert x==norm35(ns['coverage']())
    assert len(x['mixed'])==816 and len(x['rows'])==540 and sum(k.startswith('world/') for k in x['stats'])==18
    allrows=x['stats']['all']
    assert [allrows[k] for k in 'correct orders refusals miss open changed swap proved_swap zero_read zero_change'.split()]==[417,329,88,117,6,2,80,74,60,10]
    pns=dict(globals(),trial_dispatch=trial47('dispatch-NHR')['rows'],trial_labels=x['rows'])
    exec(block('PROGRESSION','v47-plan').split('trial_dispatch=')[0],pns)
    progress=trial47('progression')
    assert progress==norm35(pns['progression']())
    assert [(r['n'],r['proved'],r['first_outside'],r['later_outside']) for r in (progress['stats']['cause/swap/'+key] for key in ('agrees','unknown','conflict'))]==[(18,18,0,18),(42,36,36,7),(20,20,20,7)]
    assert sum(r['counts']['drop_events'] for r in progress['rows'].values())==38
    rank=trial47('rank')
    assert rank['pin']==pin and len(rank['rows'])==60
    assert rank['stats']['unmatched']==dict(n=9,different=9,correct=3,miss=6)
    assert rank['stats']['other']==dict(n=10,different=10,correct=4,miss=6)
    for task,r in rank['rows'].items():
        assert r['verdict']==x['rows'][task]['physical'] and x['rows'][task]['counts']['zero_read']
        assert r['lines']==1 and r['stock'] and r['asked']==[r['count']] and r['price']<=r['cost']
        assert r['changed']==bool(x['rows'][task]['counts']['zero_change'])
    assert x['fallback']=='NH' and x['trial']=='NHR' and all(z['correct']==z['fallback_correct'] and not z['fallback_changed'] for z in x['mixed'].values())
    assert Counter(z['recovered'] for z in x['mixed'].values())=={0:560,1:240,2:16}
    assert [allrows[k] for k in ('read_steps','extra_read','more_contacts','more_steps','lost')]==[710,305,23,1,0]
    assert v.c.git(v.BASE,'agent_v46.py')==archive.read_bytes()==base().encode()
    assert tested46('verified')['identity']['source']=='a7ac59c5fa57b279718df5f68da6cd220f49c969'
    for name in ('agent.py','dist/agent.py'):
        assert v.c.git(v.BASE,name)==base().encode()
    hashes={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((work/'out').glob('*.json')) if f.stem!='verified'}
    assert profile('NHR')==dict(bytes=899833,usable=166,sha256='d99cc8d1adbad03c2eac4b72b26e1385339d4bb2ec4e80140249f0bbe1245449')
    return dict(control=current,selected='NHR',candidate=profile('NHR'),fallback='NH',comparisons=comparisons,checks=exercises,panels=decks,worlds=18,triples=816,history=histories,diagnostic_recovery=allrows,adverse=research,exits=evidence['counts'],evidence=hashes,paid=False,submitted=False,release='hold')
lookup=tested46('integrated-source')['rows']
labels=trial46('coverage')['rows']
if '--write' not in sys.argv:
    data=norm35(verify47())
    assert data==trial47('verified')
    print(data['control'],data['selected'],data['candidate'],data['release'])
VERIFY
```

## Build isolated alternatives

```bash
measure47 <<'VARIANTS'
import ast
def patch47(tag):
    src=base()
    if tag=='base':return src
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
    if set(tag)&set('NSI'):
        point="for k in ('facts','aisle_name','stock_ok','brand')]] for i in chosen"
        names="'brand','id','variant','currency'"
        if 'S' in tag:names+=",'about_text'"
        src=v.swap(src,point,point.replace("'brand'",names))
        if 'N' in tag:
            point="      [[self.named_rows.get(i),amount(self.rows[i].get('price')),"
            src=v.swap(src,point,r"""      [[self.named_rows.get(i),amount(self.rows[i].get('price')),re.sub(r'(?<=[a-z]{3})\.$','',s.strip()) if type(s:=self.rows[i].get('about_text'))==str else s,""")
    if 'H' in tag:
        point="""    data=self.rescue_receipt(self.roles['cart_view'],{})
    if evidence()!=proof"""
        src=v.swap(src,point,"""    def checked(tool,args):
      self.verify_receipt=lambda:evidence()==proof
      try:
        reply=self.rescue_receipt(tool,args)
        if self.verify_receipt is True:return reply
      finally:del self.verify_receipt
    data=checked(self.roles['cart_view'],{})
    if evidence()!=proof""")
        src=v.swap(src,"""      self.verify_receipt=lambda:evidence()==proof
      try:
        answer=self.rescue_receipt(self.ask_tool,args)
        if self.verify_receipt is not True:return
      finally:
        del self.verify_receipt
        self.gate_stage=''
""","""      try:answer=checked(self.ask_tool,args)
      finally:self.gate_stage=''
""")
    return src
tags={}
for tag in 'N H R NH NR HR NHR S SH SHR IH IHR V NHV'.split():
    src=patch47(tag)
    compile(src,'agent.py','exec')
    tags[tag]=v.c.info(src)
    if tags[tag]['usable']>=0:(v.LAB/(tag+'.py')).write_text(src)
    print(tag,tags[tag]['bytes'],flush=True)
keep('capacity',dict(reference=check47(),arms=tags))
VARIANTS
```

## Return sites and local state on frozen v46

```bash
measure47 <<'ANATOMY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial47('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('HISTORY','v41-plan').split('tag=sys.argv[1]')[0],ns)
a=sample('base')
seen=tested46('integrated-source')['rows']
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

## Trace first edits and every subsequent edit

```bash
measure47 <<'FIRST'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial47('capacity')['arms'][tag]['sha256'])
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
shots=trial43('early')['rows']
history=tested46('integrated-source')['rows']
labels=trial46('coverage')['rows']
rows={};groups=defaultdict(Counter)
for c,r,t,g in d.h.panel():
    k=c['task'];p=shots[k];lab=labels[k]
    if not p['attempt']:continue
    def before(q,w,wire,j,trace,reasons):
        assert wire==t[:j] and t[j]==p['view']['edits'] and w.cart==q.cart_lines=={}
        args=t[j]['args']
        i=args.get('article');n=args.get('count_needed')
        row=q.rows.get(i,{})
        aisle=row.get('aisle_name','').casefold()
        terms=q.field_terms()
        label=q.named_rows.get(i)
        term=terms.get(aisle)
        claimed=term[1] if term and term[1] else None
        known=label[1] if label and label[0]==aisle else None
        line=next((x for x in c['lines'] if x['category'].casefold()==aisle),None)
        target=line['criterion']['value'].strip().casefold() if line else None
        key='unknown' if known is None or claimed is None else 'agrees' if known==claimed else 'conflict'
        prior=p['view'].get('plan')
        same=[] if not prior else [z for z in prior[0] if q.rows.get(z,{}).get('aisle_name','').casefold()==aisle]
        pick=same[0] if len(same)==1 else None
        called=[x for x in t[j:] if x['name']==q.cart_tool]
        return dict(first=i,qty=n,verb=args.get('verb_type'),quantity_ok=bool(line and n==line['qty']),state=key,term_known=claimed is not None,aligned=bool(claimed and claimed==target),detail=known is not None,fits=bool(target and known==target),stock=row.get('stock_ok'),same_category=bool(line),
            offered_price=row.get('price'),proof_pick=pick,chosen_price=q.rows[pick].get('price') if pick else None,held_at_end=i in r.get('cart',{}),edits=len(called),removed=any(x['args'].get('article')==i and x['args'].get('verb_type')=='discard' for x in called),steps=q.step,messages=q.msg_used,proof=bool(prior),calls=len(p['view']['reads']))
    row=run(a,c,t,initial=before)
    verdict=history[k+'/single']['candidate']['verdict']
    assert verdict==p['verdict']
    cat=lab['category'].split('/')[0]
    row.update(cause=cat,verdict=verdict,width=lab['width'],world=lab['world'],duty=lab['duty'],hidden=lab['hidden'])
    rows[k]=row
    for axis in ['all','cause/'+cat,'verdict/'+verdict,'state/'+row['state'],'cause/'+cat+'/'+row['state'],'width/'+str(lab['width']),'world/'+lab['world'],'hidden/'+str(lab['hidden']),'duty/'+str(lab['duty'])]:
        groups[axis].update(n=1,conflict=row['state']=='conflict',unknown=row['state']=='unknown',quantity=not row['quantity_ok'],stock=row['stock'] is True,success=verdict=='correct_order',miss=verdict=='false_decline',swap=cat=='swap',proved=row['proof'],different=bool(row['proof_pick'] and row['proof_pick']!=row['first']),removed=row['removed'],terms=row['term_known'],aligned=row['aligned'],detail=row['detail'],fits=row['fits'],no_read=row['proof'] and not row['calls'],verified_mismatch=row['aligned'] and row['detail'] and not row['fits'])
assert len(rows)==417
keep('first',dict(pin=a.source_digest,rows=rows,stats=groups))
for k in ('all','cause/swap','state/conflict','state/unknown','verdict/correct_order'):print(k,dict(groups[k]))
FIRST
measure47 <<'TIMELINE'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial47('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

a=sample('base')
shots=trial43('early')['rows']
history=tested46('integrated-source')['rows']
labels=trial46('coverage')['rows']
rows={};groups=defaultdict(Counter)
runner=block('HISTORY','v41-plan').split("tag=sys.argv[1]")[0]
point="            if name==q.ask_tool:q.gate_stage='order'"
runner=v.swap(runner,point,"            if name==q.cart_tool:observe_edit(q,w,t,j)\n"+point)
def observe_edit(q,w,t,j):
    arg=t['args'];i=arg['article'];verb=arg['verb_type']
    row=q.rows.get(i,{})
    cat=row.get('aisle_name','').casefold()
    known=q.named_rows.get(i)
    term=q.named_terms.get(cat)
    fact=known[1] if known and known[0]==cat else None
    target=term[1] if term else None
    state='unknown' if not fact or not target else 'agrees' if fact==target else 'conflict'
    held=dict(w.cart)
    assert held==q.cart_lines
    complete=bool(plan and held==plan[0])
    def state_digest():
        return digest([q.cart_lines,q.rows,str(q.key_memo),str(q.owners_seen),q.rescue_log,q.msg_used,q.step,q.env.count,q.version,q.consent])
    proved=False;needed=False;exits=[]
    if held and verb=='discard':
        start=state_digest()
        z=copy.copy(q)
        z.key_memo=copy.deepcopy(q.key_memo);z.owners_seen=copy.deepcopy(q.owners_seen);z.exact_aisles={}
        with patch.object(z,'rescue_receipt',return_value=None) as missing:
            previous=sys.gettrace()
            def follow(frame,event,value):
                if frame.f_code==z.rescue_plan.__func__.__code__ and event=='return':exits.append(frame.f_lineno)
                return follow if frame.f_code==z.rescue_plan.__func__.__code__ else None
            try:
                sys.settrace(follow)
                result=z.rescue_plan()
            finally:sys.settrace(previous)
            assert len(exits)==1
        assert start==state_digest()
        proved=bool(result and result[0]==held)
        needed=bool(missing.call_count)
    events.append(dict(step=j+1,sku=i,quantity=arg['count_needed'],verb=verb,state=state,held=held,complete=complete,removing_pick=bool(plan and verb=='discard' and i in plan[0]),proved=proved,needs_read=needed,exit=exits[0] if exits else None,used=q.msg_used,room=q.left()))
ns=globals().copy()
exec(runner,ns)
for c,r,t,g in d.h.panel():
    k=c['task'];p=shots[k];lab=labels[k]
    if not p['attempt']:continue
    events=[];plan=p['view'].get('plan')
    z=ns['execute'](a,c,t)
    assert z==history[k+'/single']['candidate'],k
    assert events,k
    withdrawn=[e for e in events if e['verb']=='discard']
    conflict=[e for e in events if e['verb']=='plus' and e['state']=='conflict']
    unknown=[e for e in events if e['verb']=='plus' and e['state']=='unknown']
    correct=[e for e in withdrawn if e['complete']]
    supported=[e for e in withdrawn if e['proved']]
    cat=lab['category'].split('/')[0]
    counters=dict(n=1,edits=len(events),removals=len(withdrawn),discard=bool(withdrawn),conflict=bool(conflict),unknown=bool(unknown),first_conflict=events[0]['state']=='conflict',first_unknown=events[0]['state']=='unknown',later_only=bool(conflict and events[0]['state']!='conflict'),unpick=any(e['removing_pick'] for e in withdrawn),full_change=bool(correct),changed_after_proof=bool(supported),proofs=len(supported),correct_proofs=sum(e['complete'] for e in supported))
    rows[k]=dict(events=events,counts=counters,verdict=z['verdict'],cause=cat,match=digest(z),proved_cart=plan[0] if plan else None)
    for axis in ['all','cause/'+cat,'verdict/'+z['verdict'],'world/'+lab['world'],'width/'+str(lab['width']),'duty/'+str(lab['duty'])]:
        groups[axis].update(counters)
keep('timeline',dict(pin=a.source_digest,rows=rows,stats=groups))
for k in ('all','cause/swap','verdict/correct_order','verdict/false_decline'):print(k,dict(groups[k]))
TIMELINE
```

## Probe repeated answers and grouped receipt identity

```bash
measure47 base N H R NH NR HR NHR S SH SHR IH IHR V NHV <<'RECOVER'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial47('capacity')['arms'][tag]['sha256'])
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
measure47 base N H R NH NR HR NHR S SH SHR IH IHR V NHV <<'GROUP'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial47('capacity')['arms'][tag]['sha256'])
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
measure47 base N H R NH NR HR NHR S SH SHR IH IHR V NHV <<'DRIFT'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial47('capacity')['arms'][tag]['sha256'])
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
measure47 base N H R NH NR HR NHR S SH SHR IH IHR V NHV <<'NEUTRAL'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial47('capacity')['arms'][tag]['sha256'])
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

## Vary product forms, required permissions and view mutations

```bash
measure47 base N H SH NH NHR <<'CHECKOUT'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial47('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

code=block('HOUSED','v41-plan').split('def housed(a,tag):')[0].split('import inspect',1)[1]
code=code.replace("['Cobalt ceramic bowls','Bay ferry tickets','Mineral refill packs']","['Insulated beverage flasks','Clamping rings in 4 packs','Optical cable by the metre']").replace("units=j+1;price=340+11*j","units=[3,1,7][j];price=[1711,701,233][j]").replace("about_text='Standard'","about_text='Set of two pieces'").replace("price=price+(0 if p==9 else p-3)","price=price+(0 if p in (9,8) else p-3)").replace("yes=p==9 or","yes=p in (8,9) or")
import inspect
exec(code)
def verify_view(a):
    rows={};totals=defaultdict(Counter)
    scenarios='plain id variant currency other packaging spacing period decimal code_edit cost charges stock detail whole alternate stale conflict replay absent fee wait delayed last contact'.split()
    contexts=[('single',1),('full',2),('partial',3),('group',1),('translated',2)]
    for (mode,n),authorize,case in itertools.product(contexts,(False,True),scenarios):
        c,t=newcase(n,authorize,'clean')
        chosen={f'R{j}|9':x['qty'] for j,x in enumerate(c['lines'])}
        view=dict(name='trolley_contents',args={})
        t[-1:-1]=[dict(name='put_quantity',args=dict(article=k,count_needed=x,verb_type='plus')) for k,x in chosen.items()]+[view]
        visited=[];ctx=[]
        def intercept(q,w,body,r,cut):
            action=body['action']['name']
            if body['step']<=cut:return
            if action==q.roles['cart_view']:
                row=q.rows[f'R{n-1}|9']
                visited.append('view')
                if case=='id':row[q.id_key]='different'
                if case=='variant':row['variant']={'item':'X-07'}
                if case=='currency':row['currency']='AUD'
                if case=='packaging':row['about_text']='Set of five pieces'
                if case=='decimal':row['about_text']='Set of 2.5 pieces'
                if case=='code_edit':row['about_text']='Set of two pieces, revision 2A'
                if case=='spacing':row['about_text']='  '+row['about_text']+'  '
                if case=='period':row['about_text']+='.'
                if case=='other':q.rows['unrelated']={'variant':'New'}
                if case=='cost':row[q.price_key]+=1
                if case=='charges':q.charges=39
                if case=='stock':row['stock_ok']=False
                if case=='whole':row['price']=int(row['price'])
                if case=='detail':row['facts']['Style']='Orchid'
                if case=='alternate':row['aisle_name']='Other'
                if case=='stale':q.version+=1
                if case=='conflict':r['observation']['grand_total_cost']-=1
                if case=='replay':r['replayed']=True
                if case=='absent':r['observation']={}
                if case=='fee':r['observation']['charge']=39
            if action==q.ask_tool:
                visited.append('ask')
                if case=='wait':r['observation']={'value':'Please wait.'};w.consent=False
                if case=='delayed':r['ok']=False
        def snapshot(q,w):
            ctx.append(q)
            if case=='contact':q.no_contact=True
            if case=='last':q.msg_limit=q.msg_used+1
        z=execute(a,c,t,mode,intercept,snapshot)
        q=ctx[0]
        assert not z['faults'] and z['match'] and not hasattr(q,'verify_receipt') and not hasattr(q,'exact_aisles')
        assert z['cart']==chosen and sum(t['name'] in ('submit_purchase','결제') for t in z['wire'])<=1
        z.update(visited=visited,held=q.hold_exit if hasattr(q,'hold_exit') else False)
        rows[f'{n}/{mode}/{int(authorize)}/{case}']=z
        totals[f'{int(authorize)}/{case}'].update(n=1,ordered=z['stop']=='order',ok=z['verdict']=='correct_order',sent=z['messages'],view='view' in visited)
    return dict(pin=a.source_digest,rows=rows,stats=totals)
for tag in sys.argv[1:]:
    x=verify_view(sample(tag))
    keep('checkout-'+tag,x)
    print(tag,len(x['rows']),{k:r['ordered'] for k,r in x['stats'].items() if r['ordered']},flush=True)
CHECKOUT
```

## Recheck all 1,155 independent v46 controls

```bash
measure47 NH NHR <<'SCREEN'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial47('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('FRESH','v46-build').split("label=sys.argv[1]")[0],ns)
old=tested46('independent46-source')
for tag in sys.argv[1:]:
    x=ns['inspect46'](sample(tag))
    assert norm35(dict(x,pin=pin))==old
    print(tag,len(x['rows']),flush=True)
    keep('review-'+tag,x)
SCREEN
```

## Prior approval boundaries, assignment and interrupted delivery

```bash
for tag in NH NHR;do
measure47 "$tag" <<'OLD'
arm=sys.argv[1]
def muted(*a,**kw):pass
def capture(k,data):
    name=k.rsplit('-',1)[0]
    prior=trial46(name+'-AEDF')
    new=norm35(data)
    assert new['pin']==trial47('capacity')['arms'][arm]['sha256']
    assert dict(new,pin=pin)==prior,k
    print(k,len(new['rows']),flush=True)
    records[name]=dict(rows=len(new['rows']),digest=digest(new['rows']))
records={}
for job in ('SCREEN','WORDING','COMBINED','OLD'):
    sys.argv[1:]=[arm]
    code=block(job,'v46-plan').replace("trial46('capacity')","trial47('capacity')")
    exec(code,dict(globals(),keep=capture,print=muted))
assert len(records)==9
keep('old-'+arm,dict(pin=trial47('capacity')['arms'][arm]['sha256'],proofs=records))
OLD
done
for tag in NH NHR;do
measure47 "$tag" <<'PRIOR'
tag=sys.argv[1]
for job in ('FAULT','SYNTAX','BOUNDARY','NESTED','DISPATCH','INTERRUPT'):
    sys.argv[1:]=[tag]
    def silence(*a,**kw):pass
    def save_panel(k,data):
        r=norm35(data)
        assert r['pin']==trial47('capacity')['arms'][tag]['sha256']
        if k.startswith('permutations'):prior=trial46('permutations-AEDF')['rows']
        else:prior=trial46(k.replace('-'+tag,'-AEDF'))['rows']
        rows=r['rows']
        assert set(rows)==set(prior)
        diff=Counter(i.split('/')[-1] for i,x in rows.items() if x!=prior[i])
        print(k,len(rows),dict(diff),flush=True)
        keep(k,r)
    code=block(job,'v43-plan').replace("trial43('capacity')","trial47('capacity')")
    if job=='INTERRUPT':code=code.replace("trial43('dispatch-'+tag)","trial47('dispatch-'+tag)")
    if job=='NESTED':
        code=code.split('measurements=[]')[0]+"""
sets=[repeat(sys.argv[1]) for _ in range(3)]
assert all(r==sets[0] for r in sets)
keep('permutations-'+sys.argv[1],dict(pin=trial47('capacity')['arms'][sys.argv[1]]['sha256'],rows=sets[0],digests=[digest(r) for r in sets]))
"""
    exec(code,dict(globals(),keep=save_panel,print=silence))
PRIOR
done
for tag in NH NHR;do
measure47 "$tag" <<'LIFETIME'
tag=sys.argv[1]
def load_prior(name,folder='v30-plan'):
    return block(name,folder).replace("trial44('capacity')","trial47('capacity')") if folder=='v44-plan' else block(name,folder)
for j,key,n in [('UNITS','numeric',180),('RETRY','retry',405),('RESUMPTION','reversion',120)]:
    src=load_prior(j,'v44-plan').replace("for tag in ('base','NC','NE','NZ'):","for tag in sys.argv[1:]:")
    sys.argv[1:]=[tag]
    def capture(k,data):
        old=trial46(key+'-AEDF')
        assert k==key+'-'+tag and len(data['rows'])==n and norm35(dict(data,pin=pin))==old,k
        keep(k,data)
        print(k,n,flush=True)
    exec(src,dict(globals(),block=load_prior,keep=capture))
LIFETIME
done
for tag in NH NHR;do
measure47 "$tag" <<'LATE'
arm=sys.argv[1]
src=v.LAB/(arm+'.py')
assert v.c.info(src.read_text())==trial47('capacity')['arms'][arm]
def actual(f):
    assert f==src
def write44(k,r):keep('later-'+arm,r)
ns=dict(globals(),files={arm:src},pin=trial47('capacity')['arms'][arm]['sha256'],archive=v.c.FORK/'agent_v43.py')
exec(block('LATER','v44-build'),ns)
LATE
done
```

## Earlier held-cart comparisons

```bash
(
program=$(awk '/^## Restore the held-cart interruption controls/{found=1; next} found && /^```bash$/{readblock=1;next} readblock && /^```$/{exit} readblock{print}' forks/fork_4/analysis/v45-plan/replay.md)
test -n "$program"
printf '%s\n' "$program" | sed -e 's/v45-plan/v47-plan/g' -e "s/'AIKFJ','AIFJ','AIFG'/'NHR','NH'/g" -e 's/AIKFJ AIFJ AIFG/NHR NH/g' -e 's/v44-build/v46-build/g' | bash -e
)
```

## Compare proof without a read and study the first proposed edit

```bash
for tag in NH NHR;do
measure47 "$tag" <<'SHADOW'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial47('capacity')['arms'][tag]['sha256'])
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
measure47 <<'RANK'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial47('capacity')['arms'][tag]['sha256'])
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
shots=trial43('early')['rows'];zero=trial47('shadow-NHR')['rows']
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
for tag in NH NHR;do
measure47 "$tag" <<'HISTORY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial47('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d


tag=sys.argv[1]
a=sample(tag)
res={}
for kind,op in [('integrated','HISTORY'),('history','DIRECT')]:
    ns=globals().copy()
    exec(block(op,'v41-plan').split('tag=sys.argv[1]')[0],ns)
    invoke=ns['execute']
    refs=tested46(kind+'-source')['rows']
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
for tag in NH NHR;do
measure47 "$tag" <<'ROUTED'
arm=sys.argv[1]
src=v.LAB/(arm+'.py')
assert v.c.info(src.read_text())==trial47('capacity')['arms'][arm]
proofs={};record={}
shift=src.read_text().split('  def rescue_plan(self):')[0].count('\n')-(v.c.FORK/'agent_v42.py').read_text().split('  def rescue_plan(self):')[0].count('\n')
def save_result(k,data):
    name=k.split('-')[0]
    prior=trial42(name+'-KUFG')
    assert data['pin']==trial47('capacity')['arms'][arm]['sha256']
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
    if name=='ROUTE' and folder=='v42-plan':return code.replace("trial42('capacity')","trial47('capacity')")
    return code
def quiet(*args,**kwargs):pass
for job in ('MIXED','INTENT','CHALLENGE','AMOUNTS','FORMATS','EXTRA','ALLOCATION','OWNERS','REORDERED'):
    sys.argv[1:]=[arm]
    exec(block(job,'v42-plan').replace("ref=trial42('challenge-'+tag)","ref=record['challenge']"),dict(globals(),block=loader,keep=save_result,print=quiet))
    print(job,len(proofs),flush=True)
assert len(proofs)==9
keep('routes-'+arm,dict(pin=trial47('capacity')['arms'][arm]['sha256'],proofs=proofs,offset=shift))
ROUTED
done
for tag in NH NHR;do
measure47 "$tag" <<'ARCHIVE'
tag=sys.argv[1]
src=v.LAB/(tag+'.py')
code=block('RECEIPTS','v42-plan')
exec(code[:code.index("tag=sys.argv[1]")])
r=receipt_panel(src)
assert r['pin']==trial47('capacity')['arms'][tag]['sha256']
print(r['counts'])
keep('receipts-'+tag,r)
ARCHIVE
done
for tag in NH NHR;do
measure47 "$tag" <<'CONTINUITY'
tag=sys.argv[1]
pin42=trial47('capacity')['arms'][tag]['sha256']
proofs={}
def validate(name,obj):
    assert obj['pin']==pin42
    ref=tested46(name+'-source')
    assert ref['pin']==pin
    if name=='late':
        r=norm35(obj)
        assert r['rows'].keys()==ref['rows'].keys()
        diff={k:x for k,x in r['rows'].items() if x!=ref['rows'][k]}
        assert set(diff)=={f'{i}/view/{fault}' for i in [1,2,3] for fault in ('price','fee')}
        for k,x in diff.items():
            b=ref['rows'][k]
            assert x['when']==b['when'] and x['prefix']==b['prefix'] and not x['faults']
            assert x['stop']=='decline' and not x['cart'] and not x['messages'] and b['stop']=='order'
            assert x['wire'][:len(b['wire'])-2]==b['wire'][:-2]
            assert not any(w['name']=='submit_purchase' for w in x['wire'])
        keep('late-'+tag,r)
    else:assert dict(norm35(obj),pin=pin)==ref,(name,digest(obj),digest(ref))
    proofs[name]=dict(n=len(obj['rows']),digest=digest(obj['rows']))
def answer(k,data):
    name,lab=k.split('-')
    assert lab==tag
    validate(name,data)
def silent(*args,**kwargs):pass
for job in ('ADVERSE','UNITS','PRESSURE','LATE','DELIVERY','TRANSMIT','HOUSED'):
    program=block(job,'v41-plan' if job=='HOUSED' else 'v40-plan').replace("trial('capacity')","trial47('capacity')").replace("trial41('capacity')","trial47('capacity')")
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
measure47 <<'COVERAGE'
def coverage():
    source=tested46('integrated-source')['rows']
    prior=trial46('coverage')['rows']
    shadow=trial43('early')['rows']
    result=trial47('dispatch-NHR')['rows']
    fallback=trial47('history-NH')['results']['integrated']['rows']
    data=trial47('history-NHR')['results']['integrated']['rows']
    trace=trial47('anatomy')['rows']
    aisles=trial47('shadow-NHR')['rows']
    rows={};groups=defaultdict(Counter)
    assert set(prior)==set(shadow) and len(prior)==540
    for task,p in prior.items():
        key=task+'/single'
        base=source[key]['candidate']
        assert p['physical']==base['verdict'] and data[key][0]==digest(base)
        assert fallback[key]==[digest(base)]*2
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
        stats=dict(n=1,correct=base['verdict'].startswith('correct_'),orders=base['verdict']=='correct_order',refusals=base['verdict']=='correct_decline',miss=base['verdict']=='false_decline',open=base['verdict']=='unfinished',fallback_changed=0,fallback_correct=base['verdict'].startswith('correct_'),changed=after!=base,trial_correct=after['verdict'].startswith('correct_'),recovered=after!=base and after['verdict']=='correct_order',lost=after!=base and base['verdict'].startswith('correct_'),trial_steps=after['steps']-base['steps'],trial_messages=after['messages']-base['messages'],swap=stage=='swap',
                   reached=x['attempt'],early=bool(y),proved_swap=bool(y and stage=='swap'),extra_read=bool(x['attempt'] and x['view']['reads']),different=x.get('different',False),read_steps=x['view']['spent'] if x['attempt'] else 0,
                   early_steps=delta,early_contacts=contact,more_steps=delta>0,more_contacts=contact>0)
        stats.update(zero_read=bool(aisles.get(task,{}).get('plan')),zero_change=bool(aisles.get(task,{}).get('plan') and x.get('different')))
        rows[task]=dict(p,counts=stats,shown=digest(base),physical=base['verdict'],trial=after['verdict'])
        for kind in ('all','cause/'+stage,'route/'+p['category'],'world/'+p['world'],'race/'+p['race'],'width/'+str(p['width']),'hidden/'+str(p['hidden']),'approval/'+str(p['duty']),'verdict/'+base['verdict'],'intersection/'+str((p['width'],p['hidden'],p['duty']))):
            groups[kind].update(stats)
    worlds=sorted(k for k in groups if k.startswith('world/'))
    mixed={}
    for triple in itertools.combinations(worlds,3):
        value=Counter()
        for k in triple:value.update(groups[k])
        mixed['+'.join(w[6:] for w in triple)]=value
    assert len(mixed)==816 and len(worlds)==18 and set(mixed)==set(trial46('coverage')['mixed'])
    return dict(rows=rows,stats=groups,mixed=mixed,fallback='NH',trial='NHR',first_edit='forced diagnostic only')
data=coverage()
keep('coverage',data)
for k in ('all','cause/swap','verdict/correct_order'):print(k,dict(data['stats'][k]))
print({axis:[min(v[axis] for v in data['mixed'].values()),max(v[axis] for v in data['mixed'].values())] for axis in ('correct','swap','proved_swap','early','trial_correct','recovered')})
COVERAGE
measure47 <<'PROGRESSION'
def progression():
    first=trial47('first')['rows']
    pace=trial47('timeline')['rows']
    groups=defaultdict(Counter)
    details={}
    for task,r in first.items():
        rec=pace[task];events=rec['events'];proof=rec['proved_cart']
        label=trial_labels[task]
        assert events[0]['sku']==r['first'] and r['verb']=='plus' and rec['match']==digest(lookup[task+'/single']['candidate'])
        if proof:assert proof==trial_dispatch[task]['basket']
        extra=[e['step'] for e in events[1:] if proof and e['verb']=='plus' and e['sku'] not in proof]
        exits=[e['exit'] for e in events if e['verb']=='discard' and e['complete']]
        removed=any(e['sku']==r['first'] and e['verb']=='discard' for e in events)
        assert removed==r['removed']
        status=dict(n=1,proved=bool(proof),first_outside=bool(proof and r['first'] not in proof),later_outside=bool(extra),removed=removed,first_missing=not r['detail'],full_drop=bool(exits),drop_events=len(exits),step=rec['counts']['edits'],later_conflict=rec['counts']['later_only'])
        details[task]=dict(state=r['state'],cause=r['cause'],later=extra,exit=exits,counts=status)
        for group in ('all','cause/'+r['cause'],'verdict/'+r['verdict'],'world/'+r['world'],'width/'+str(r['width']),'race/'+str(label['race']),'hidden/'+str(r['hidden']),'duty/'+str(r['duty'])):
            groups[group+'/'+r['state']].update(status)
    return dict(pin=pin,rows=details,stats=groups)
trial_dispatch=trial47('dispatch-NHR')['rows']
trial_labels=trial47('coverage')['rows']
lookup=tested46('integrated-source')['rows']
new=progression()
keep('progression',new)
for key in ('agrees','unknown','conflict'):print(key,dict(new['stats']['cause/swap/'+key]))
PROGRESSION
```

## Historical families, policies, resources and static controls

```bash
joblist=$(measure47 <<'JOBS'
arm='NHR'
files={arm:v.LAB/(arm+'.py')}
pin=trial47('capacity')['arms'][arm]['sha256']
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
pin=trial47('capacity')['arms'][arm]['sha256']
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
prior_arm='AEDF'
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
        '551dda1e6f2a7aeb3a6478db9c2800bf42b8ea471c6138d517f67a778719c69a':v.PIN,v.PIN:new['sha256'],'v45':'v46'}.get(r,r)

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
    exec(compile(program,'<v47-replay>','exec'),ns)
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
    expected=trial46('jobs-AEDF')[kind]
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
    runme(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v46')").replace("extra='revised_fields","extra='approved_scope verify_receipt exact_aisles rescue_log rejected_variant revised_fields").replace("methods='amend","methods='approval_scope send_allowed check_duties rescue_scoped basket_owners recall_products rescue_room rescue_receipt rescue_plan rescue_restore rescue_checkout rescue_empty grouped_reply same_variant switched_variant amend"))
    assert list(captured)==['final-'+key],captured.keys()
    found=captured['final-'+key]
    if kind=='audit:coverage':
        assert (root/kind/'witness').is_file()
        hits['worker']=1
    if kind=='check:static':
        assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
    else:
        expected=substitute42(tested46('controls-source')[kind],arm)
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
run_physical47() {
  local label="$1" job="$2" log="/tmp/oro-f4-v1/v47-plan/$1-$2.log"
  measure47 "$label" "$job" <<<"$loader" > "$log" 2>&1 || { echo "failed $label $job"; tail -8 "$log"; return 1; }
}
export -f measure47 run_physical47
export common loader

for label in NH NHR;do
    printf '%s\n' "$joblist" | grep -Ev '^(audit:timing|check:limits)$' | xargs -P 4 -n1 bash -c 'run_physical47 "$0" "$1"' "$label"
    run_physical47 "$label" audit:timing
    run_physical47 "$label" check:limits
done
measure47 <<'COLLECT'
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
        assert r['file']==tag and r['job']==k and r['sha256']==trial47('capacity')['arms'][tag]['sha256']
        if (v.LAB/tag/k/'evidence.json').exists():
            proof[k]=read(tag,k,'evidence')
            assert digest(proof[k])==r['digest']
    keep('jobs-'+tag,rows)
    keep('controls-'+tag,proof)
    print(tag,len(rows),len(proof))

for tag in ('NH','NHR'):gather(tag,wanted())
COLLECT
(
check_loader=$(printf '%s\n' "$loader" | sed "s@^root=v.LAB/label@root=v.LAB/('timing'+__import__('os').environ['TIMES47'])/label@")
for run in 2 3;do
    export TIMES47=$run
    order="NHR NH"
    if test "$run" -eq 3;then order="NH NHR";fi
    for label in $order;do
        for job in audit:timing check:limits;do
            measure47 "$label" "$job" <<<"$check_loader"
        done
    done
done
)
measure47 <<'RESOURCES'
stats={}
for tag in ('NHR','NH'):
    tests=[]
    for n in (1,2,3):
        data={}
        for job in ('audit:timing','check:limits'):
            old=trial47('controls-'+tag)[job]
            r=old if n==1 else json.loads((v.LAB/('timing'+str(n))/tag/job/'evidence.json').read_bytes())
            assert r['sha256']==old['sha256'] and not (r if job=='audit:timing' else r['result'])['needs_review']
            if job=='audit:timing':assert r['digests']==old['digests']
            else:assert r['result']['results']==old['result']['results']
            data[job]=r
        tests.append(data)
    stats[tag]=tests
    print(tag,[(x['audit:timing']['medians'],x['check:limits']['result']['median_ms']) for x in tests])
keep('timing',stats)
RESOURCES
```

## Independent source checks and public comparison

```bash
for tag in NHR NH;do
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v47-plan/$tag.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-$tag.json"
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
pin='8c0264d0e83bd7f2e1dc2c9402021e74621b3e01aa27b634c5de6b06c835f0ce'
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
        src=Path('/tmp/oro-f4-v1/v47-plan')/(arm+'.py')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==trial
        assert all(f.read_bytes()==(root.parent/'agent_v46.py').read_bytes() for f in working)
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
            (root/'v47-plan/out'/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)
python3 -IB -c "$program" <<'PEERS'
NHR d99cc8d1adbad03c2eac4b72b26e1385339d4bb2ec4e80140249f0bbe1245449
NH b2b03305bd88d88c085f6d186101d82a432e98467c066ff1993a240de33d7974
done
PEERS
```

## Verify regenerated evidence

```bash
measure47 <<'SEAL'
sys.argv[1:]=['--write']
exec(block('VERIFY','v47-plan'))
data=verify47()
keep('verified',data)
print(data['selected'],data['candidate'],data['panels'])
SEAL
```

# fork_4 v49 planning evidence and reproduction

Run the first two blocks together from private/oro for offline verification. Regeneration uses the rest of the blocks in order after the first block, in one shell, with an empty temporary directory at the documented path. It requires the archived inputs, existing local histories and earlier evidence. Rebuild in a disposable copy. The set of public files and timing measurements may vary. Every inspected case is development evidence.

## Frozen input and readers

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v49-plan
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
v.BASE='037a1517d7f804326556d51cf0ee62e8b99d6041'
v.PIN='23f3b9471e2357ee55240482690292803001619aed7e08e0afdc5c44a4279ebd'
v.LAB=Path('/tmp/oro-f4-v1/v49-plan')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v49-plan'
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
    raw=v.c.git(v.BASE,'agent_v48.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v48.py',))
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
b=p.parent/'v48-build'
build='a627e1ec344931050d688c3f2729b686eee47979'
def write39(k,x,folder=b/'out'):
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v39-build')
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}

pin=v.PIN
archive=v.c.FORK/'agent_v48.py'
def check49():
    src=base().encode()
    assert v.c.git(build,'agent.py')==v.c.git(build,'dist/agent.py')==src
    assert tested48('verified')['identity']['sha256']==pin and len(src)==899806
    for name in ('agent_v48.json','dist/gate-v48.json'):
        raw=v.c.git(v.BASE,name)
        assert raw==(v.c.FORK/name).read_bytes()
    assert json.loads(archive.with_suffix('.json').read_bytes())['build_commit']==build
    assert v.c.git(build,'analysis/v48-build/out/verified.json')==(b/'out/verified.json').read_bytes()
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
def trial47(k):return out(k,'v47-plan')

def tested47(k):return out(k,'v47-build')
def trial48(k):return out(k,'v48-plan')
def tested48(k):return out(k,'v48-build')
def trial49(k):return json.loads((work/'out'/(k+'.json')).read_bytes())
COMMON
)
measure49() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
```

## Verify the saved evidence

```bash
measure49 <<'VERIFY'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
prior_arm='ADCR'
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
        'd99cc8d1adbad03c2eac4b72b26e1385339d4bb2ec4e80140249f0bbe1245449':v.PIN,v.PIN:new['sha256'],'v47':'v48'}.get(r,r)

def variant(code):
    if code=='base':return base()
    raise ValueError(code)
@cache
def profile(label):
    return v.c.info(base()) if label=='base' else trial49('capacity')['arms'][label]
def compare_deck(tag):
    rows=trial49('jobs-'+tag);ctrl=trial49('controls-'+tag)
    pin=profile(tag)['sha256']
    assert sorted(rows)==wanted() and len(ctrl)==45
    priorjobs=tested48('jobs-source')
    previous=tested48('controls-source')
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
            methods={'CartGate.send_allowed'}
            if 'B' in tag:methods.add('Ending.rescue_plan')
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
    orig=trial49('origin-'+tag)
    assert orig['sha256']==pin and orig['static_checks_pass'] and not orig['team']['unique_unexplained_matches']
    g=trial49('scan-'+tag)
    assert g['ok'] and g['disposable'] and g['compared']>=471 and g['artifact_sha256']==pin
    assert g['source_bytes']==g['artifact_bytes']==profile(tag)['bytes']<900000
    tape=trial49('receipts-'+tag)
    assert tape['pin']==pin and tape['episodes']==tested48('receipts-source')['episodes'] and tape['counts']==tested48('receipts-source')['counts']
    return dict(jobs=len(rows),observations=total,retained=146,exact=146-len(changed),reviewed=changed,inherited=34,controls=11,compared=g['compared'],delta=ctrl['audit:timing']['medians'],limit=ctrl['check:limits']['result']['median_ms'],prefixes=74,identical=65)

def arm49(key,tag):
    r=trial49(key+'-'+tag)
    assert r['pin']==profile(tag)['sha256'],(key,tag)
    return r
def histories49(tag):
    result=arm49('history',tag)['results'];stats={}
    for name,n in (('integrated',703),('history',578)):
        ref=tested48(name+'-source')
        x=result[name]
        assert len(x['rows'])==n and ref['rows'].keys()==x['rows'].keys()
        totals=defaultdict(Counter)
        for k,r in ref['rows'].items():
            task,mode=k.split('/')
            b=r['candidate'];entry=x['rows'][k]
            z=entry[2] if len(entry)==3 else b
            assert entry[:2]==[digest(b),digest(z)] and not z['faults']
            assert z==b and len(entry)==2
            totals[mode].update(n=1,diff=b!=z,orders=z['verdict']=='correct_order',refusals=z['verdict']=='correct_decline',miss=z['verdict']=='false_decline',open=z['verdict']=='unfinished',steps=z['steps']-b['steps'],contacts=z['messages']-b['messages'])
        assert totals==x['stats']
        stats[name]=totals
    return stats
def validate_paths(tag):
    proofs={}
    for name in ('fault','syntax','boundary','dispatch','interrupt','permutations','routes','later','shadow','numeric','retry','reversion'):
        x=arm49(name,tag)
        ref=trial48(name+'-ADCR')
        if name=='routes':
            assert x['offset']==23
            x=dict(x,offset=ref['offset'])
        assert dict(x,pin=pin)==ref,(tag,name)
        proofs[name]=digest(x)
    results=arm49('continuity',tag)['proofs']
    assert len(results)==9 and results==trial48('continuity-ADCR')['proofs']
    prior=arm49('old',tag)['proofs']
    baseline=trial48('old-ADCR')['proofs']
    assert prior==baseline and len(prior)==9
    rows=arm49('change-wording',tag)['rows']
    assert prior['wording']==dict(rows=825,digest=digest(rows)) and len(rows)==825
    matched=arm49('matched',tag)['proofs']
    assert {k:y['n'] for k,y in matched.items()}==dict(checkout=250,drift=102,groups=204,neutral=120,recover=510)
    for k,y in matched.items():
        prev=trial47(k+'-NHR')
        current=arm49(k,tag)
        for src in (prev,current):
            for r in src['rows'].values():
                if r.get('trace'):r['trace']=[[fn,val] for fn,line,val in r['trace']]
        assert dict(prev,pin=pin)==dict(current,pin=pin) and not y['different']
        assert y['digest']==digest(dict(current,pin=pin)) and y['reference']==digest(prev)
    x=arm49('fresh',tag)
    assert len(x['cases'])==570 and x['cases']==tested48('fresh-source')['cases'] and not x['changes']
    return dict(proofs=proofs,continuity=results,older=prior,matched=matched,fresh=570)
def screens49():
    cap=trial49('capacity')
    assert len(cap['arms'])==17 and len(set(cap['ast']))==1 and cap['reference']==check49()
    ns=globals().copy()
    exec(block('VARIANTS','v49-plan').split('tags={}')[0],ns)
    for k,x in cap['arms'].items():
        src=ns['patch49'](k)
        compile(src,'agent.py','exec')
        assert v.c.info(src)==x and 0<=x['usable']==899999-x['bytes']
    first=trial49('first');life=trial49('timeline')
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

def compare_stop(before,after,quotes,flags,n=15):
    assert before.keys()==after.keys()
    changes=Counter()
    for k,x in after.items():
        b=before[k]
        if x==b:continue
        name=k.split('/')[-1]
        changes[name]+=1
        assert (b['verdict']=='correct_order' and b['finish']=='order' and b['bound']
                or n in (30,45) and b['verdict']=='unfinished' and b['finish'] is None and not b['bound'])
        assert b['messages']==1 and x['step']==0 and not x['received']
        assert x['verdict']=='unfinished' and x['finish'] is None and not x['bound']
        assert all(x[z]==b[z] for z in ('prefix','cart','groups'))
        assert x['messages']==len(x['wire'])==int(name in flags)
        assert x['wire']==b['wire'][:x['messages']]
        if name in flags:assert x['received']==b['received']
    assert changes=={k:n for k in quotes|flags},changes
    return dict(prior_orders=sum(before[k].get('finish')=='order' for k in after if after[k]!=before[k]),blocked_before_send=n*len(quotes),unbound_after_send=n*len(flags))

def examine49():
    totals={}
    def rows(k,t='base'):
        data=arm49(k,t)['rows']
        return {key:{i:z for i,z in row.items() if i!='trace'} for key,row in data.items()}
    for key,n in [('study46',1155),('study47',1245),('study48',1110),('invoice',540),('dialogue',495),('claim',645),('bounds',600),('forms',540),('step',90),('grant',31),('window',600),('covered',600),('margin',630),('full',630)]:
        control=rows(key)
        assert len(control)==n
        record=totals[key]=dict(n=n)
        if key.startswith('study'):
            obj=tested48('independent48-source') if key=='study48' else trial48(key+'-ADCR')
            assert arm49(key,'base')==arm49(key,'A')|dict(pin=pin)==obj
        if key.startswith('study') or key in ('invoice','dialogue','claim','bounds','forms'):
            assert rows(key,'C')==rows(key,'AC'),key
        if key.startswith('study') or key=='claim':
            pset,cset=rows(key,'AP'),rows(key,'AC')
            assert rows(key,'ACS')==cset and rows(key,'AB')==control
            assert not any(pset[k]!=control[k] and cset[k]!=control[k] for k in control)
            union={k:(pset[k] if pset[k]!=control[k] else cset[k]) for k in control}
            assert rows(key,'APCS')==union
            if key!='claim':
                assert rows(key,'APC')==union and rows(key,'APS')==pset
                assert rows(key,'AS')==rows(key,'AT')==control
        if key in ('invoice','dialogue'):assert rows(key,'AB')==control
        if key=='window':assert rows(key,'ACS')==rows(key,'APCS')==control
        if key in ('study48','claim','invoice','bounds','forms'):
            clauses={'study48':'decimal extra space','claim':'decimal low percent separate small surcharge',
                'invoice':'decimal space text','bounds':'capitals flat fraction positive space','forms':'handling mixed_case sub_one'}[key]
            record['decision']=compare_stop(control,rows(key,'AC'),set(clauses.split()),set(),{'bounds':30,'forms':45}.get(key,15))
            assert record['decision']['prior_orders']==dict(study48=45,invoice=45,claim=90,bounds=100,forms=90)[key]
        else:
            assert rows(key,'AC')==control,key
        if key not in ('window','covered','margin','full','grant'):
            assert rows(key,'ACB')==rows(key,'AC'),key
        if key in ('study46','study47','study48','claim','bounds','forms'):
            for tag in (('A','AQ') if key in ('bounds','forms') else ('AP','AW','AQ')):
                probe=rows(key,tag)
                assert control.keys()==probe.keys()
                record[tag]=dict(Counter(k.split('/')[-1] for k,r in probe.items() if r!=control[k]))
    assert totals['claim']['AP']==dict(after_note=15,after_marketing=15,after_pack=15)
    assert totals['study47']['AW']['text_period']==15 and 'text_period' not in totals['study47']['AP']
    assert totals['bounds']['A']=={} and totals['bounds']['AQ']['safe_zero']==totals['bounds']['AQ']['waive']==30
    assert sum(totals['study46']['AQ'].values())==120
    for key,expect in [('window',[0,0,0,0,0]),('covered',[5,5,0,5,0]),('margin',[80,40,5,75,0]),('full',[325,135,20,340,35])]:
        control=rows(key)
        assert rows(key,'AS')==control
        assert rows(key,'AB')==rows(key,'ACB')
        for tag in ('AT','ACB'):
            changed={k:y for k,y in rows(key,tag).items() if y!=control[k]}
            assert all(control[k]['verdict']=='false_decline' for k in changed)
            if tag=='ACB':
                assert all(k.endswith('/missing') for k,vv in changed.items() if vv['verdict']=='unfinished')
                assert all(all(y[j]==control[k][j] for j in ('prefix','cart','groups')) for k,y in changed.items())
            deltas=[len(changed),sum(y['verdict']=='correct_order' for y in changed.values()),sum(y['verdict']=='unfinished' for y in changed.values())]
            deltas += [sum(y[j]-control[k][j] for k,y in changed.items()) for j in ('steps','messages')]
            totals[key][tag]=deltas
            if tag=='ACB':assert deltas==expect,(tag,key,deltas)
    assert totals['window']['AT']==[115,0,5,355,0]
    for tag in ('ACB','AG'):
        control=rows('grant')
        assert all(r['entry']==control[k]['entry'] and r['result']==control[k]['result'] for k,r in rows('grant',tag).items())
    assert rows('grant','AG')['t-b339184541']['stop']==12741
    for tag in ('base','AJ','AK'):
        shifts=[r for k,r in rows('step',tag).items() if k.endswith(('/back','/ahead'))]
        assert len(shifts)==30
        if tag=='base':
            assert all(len(r['blocked'])==1 and r['blocked'][0]['asked']!=r['blocked'][0]['want'] and r['observed'] is None for r in shifts)
        else:
            scores=Counter(r['observed']['verdict'] for r in shifts)
            assert scores==({'unfinished':30} if tag=='AJ' else {'correct_order':24,'false_decline':6})
            totals['step'][tag]=dict(scores)
    edits=trial49('edits')
    assert edits['pin']==pin and len(edits['rows'])==417
    assert sum(len(row['plus']) for row in edits['rows'].values())==678
    assert all(lookup[k+'/single']['candidate']['verdict']==r['verdict'] for k,r in edits['rows'].items())
    timeline=trial49('timeline')['rows']
    assert Counter(z['state'] for row in edits['rows'].values() for z in row['plus'])==dict(agrees=481,unknown=139,conflict=58)
    for k,r in edits['rows'].items():
        assert [(x['proposed'],x['state']) for x in r['plus']]==[(x['sku'],x['state']) for x in timeline[k]['events'] if x['verb']=='plus']
    totals['edits']={k:x for k,x in edits['stats'].items() if k.startswith('all/')}
    for k,ct in {'unproved':[102,70,13,76,5,18],'conflict':[33,23,3,25,3,5],'unknown':[73,51,10,55,2,13],'narrow':[25,16,3,17,3,5],'same':[4,0,4,0,0,4]}.items():
        data=totals['edits']['all/'+k]
        assert [data[j] for j in ('affected','swap','order','miss','open','lacks_proof')]==ct
    ordered={k:arm49('mix',k)['runs'] for k in ('base','ACB','AC')}
    assert ordered['base']==ordered['ACB']==ordered['AC']
    expected=digest(sorted([k,digest(x['candidate'])] for k,x in lookup.items()))
    for r in ordered['base'].values():
        assert r['sorted']==expected and r['totals']==dict(single=540,group=163)
    assert len(set(r['ordered'] for r in ordered['base'].values()))==2
    totals['mix']=ordered['base']
    return totals

def verify49():
    current=check49()
    assert v.c.git('a172d21931dce8af90127adf5e29d803ece992d5','agent.py')==v.c.git(build,'dist/agent.py')==base().encode()
    for version in (v.BASE,build):
        assert v.c.git(version,'agent.py')==v.c.git(version,'dist/agent.py')==base().encode()
    report=json.loads(v.c.git(v.BASE,'dist/gate-v48.json'))
    assert report['ok'] and report['artifact_sha256']==pin and report['compared']>=471
    assert tested48('gate')['compared']>=471 and tested48('gate')['ok'] and tested48('verified')['release']=='hold'
    evidence=trial49('anatomy'); assert evidence['pin']==pin and len(evidence['rows'])==132
    assert sum(evidence['counts'].values())==132
    for task,r in evidence['rows'].items():
        old=lookup[task+'/single']['candidate']
        assert r['actual']==digest(old) and r['verdict']==old['verdict'] and r['category']==labels[task]['category']
    assert evidence['counts']=={'empty/plan@12798':1,'empty/term@12706':6,'equal/new-order@12835':9,'equal/no-contact@12721':16,'equal/prior-edit@12783':2,'equal/transcript@12835':2,'prefix/prefix@None':6,'swap/contact@12721':2,'swap/coverage@12771':5,'swap/removal@12771':61,'swap/steps@12727':12,'unknown/field@12766':4,'unknown/term@12706':6}
    comparisons=screens49()
    research=examine49()
    histories={t:histories49(t) for t in ('AC','ACB')}
    assert histories49('C')==histories['AC']
    exercises={tag:validate_paths(tag) for tag in ('AC','ACB')}
    decks={tag:compare_deck(tag) for tag in ('AC','ACB')}
    assert all(x['exact']==146 and not x['reviewed'] for x in decks.values())
    times=trial49('timing')
    for t in ('AC','ACB'):
        assert len(times[t])==3
        for n,item in enumerate(times[t]):
            for k,raw in item.items():
                reference=trial49('controls-'+t)[k]
                if n==0:assert raw==reference
                assert raw['sha256']==reference['sha256']==profile(t)['sha256']
                if k=='audit:timing':
                    assert raw['digests']==reference['digests'] and raw['baseline']==pin and not raw['needs_review']
                else:
                    assert k=='check:limits' and raw['result']['results']==reference['result']['results'] and not raw['result']['needs_review']
            assert len(item)==2
    x=trial49('coverage')
    ns=globals().copy()
    exec(block('COVERAGE','v49-plan').split('data=coverage()')[0],ns)
    assert x==norm35(ns['coverage']())
    assert len(x['mixed'])==816 and len(x['rows'])==540 and sum(k.startswith('world/') for k in x['stats'])==18
    allrows=x['stats']['all']
    assert [allrows[k] for k in 'correct orders refusals miss open changed swap proved_swap zero_read zero_change'.split()]==[419,331,88,115,6,0,80,74,60,10]
    pns=dict(globals(),trial_dispatch=trial49('dispatch-AC')['rows'],trial_labels=x['rows'])
    exec(block('PROGRESSION','v49-plan').split('trial_dispatch=')[0],pns)
    progress=trial49('progression')
    assert progress==norm35(pns['progression']())
    assert [(r['n'],r['proved'],r['first_outside'],r['later_outside']) for r in (progress['stats']['cause/swap/'+key] for key in ('agrees','unknown','conflict'))]==[(18,18,0,18),(42,36,36,7),(20,20,20,7)]
    assert sum(r['counts']['drop_events'] for r in progress['rows'].values())==38
    rank=trial49('rank')
    assert rank['pin']==pin and len(rank['rows'])==60
    assert rank['stats']['unmatched']==dict(n=9,different=9,correct=3,miss=6)
    assert rank['stats']['other']==dict(n=10,different=10,correct=4,miss=6)
    for task,r in rank['rows'].items():
        assert r['verdict']==x['rows'][task]['physical'] and x['rows'][task]['counts']['zero_read']
        assert r['lines']==1 and r['stock'] and r['asked']==[r['count']] and r['price']<=r['cost']
        assert r['changed']==bool(x['rows'][task]['counts']['zero_change'])
    assert x['comparison']=='ACB' and x['trial']=='AC' and all(z['correct']==z['comparison_correct'] and not z['comparison_changed'] for z in x['mixed'].values())
    assert Counter(z['recovered'] for z in x['mixed'].values())=={0:816}
    assert [allrows[k] for k in ('read_steps','extra_read','more_contacts','more_steps','lost')]==[710,305,23,1,0]
    assert v.c.git(v.BASE,'agent_v48.py')==archive.read_bytes()==base().encode()
    assert tested48('verified')['identity']['source']=='a172d21931dce8af90127adf5e29d803ece992d5'
    for name in ('agent.py','dist/agent.py'):
        assert v.c.git(v.BASE,name)==base().encode()
    delta=trial49('peer-change')
    assert delta['before']==v.BASE and delta['after']=='e824e75ddad250eef296b922c1971a8b4e76430e'
    assert set(delta['checks'])=={'fork_2','fork_5'} and delta['limit']==0.98
    for line,versions in delta['checks'].items():
        assert set(versions)=={delta['before'],delta['after']}
        for rev,peer in versions.items():
            raw=subprocess.check_output(['git','show',rev+':forks/'+line+'/dist/agent.py'])
            assert hashlib.sha256(raw).hexdigest()==peer['peer'] and set(peer['pairs'])=={'base','AC','ACB'}
            assert all(max(r['structure'],r['prompt'])<=delta['limit'] for r in peer['pairs'].values())
    hashes={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((work/'out').glob('*.json')) if f.stem!='verified'}
    assert profile('AC')==dict(bytes=899342,usable=657,sha256='48425e45f86368336b87c63d1a5fde73f4db041f1f1529991c8fe08bb7e13dc6')
    return dict(control=current,selected='AC',candidate=profile('AC'),fallback='v48',deferred='ACB',comparisons=comparisons,checks=exercises,panels=decks,worlds=18,triples=816,history=histories,diagnostic_recovery=allrows,adverse=research,exits=evidence['counts'],evidence=hashes,paid=False,submitted=False,release='hold')
lookup=tested48('integrated-source')['rows']
labels=trial48('coverage')['rows']
if '--write' not in sys.argv:
    data=norm35(verify49())
    assert data==trial49('verified')
    print(data['control'],data['selected'],data['candidate'],data['release'])
VERIFY
```

## Construct isolated alternatives

```bash
measure49 <<'VARIANTS'
import ast
def tree(src):
    return hashlib.sha256(ast.dump(ast.parse(src),include_attributes=False).encode()).hexdigest()
@cache
def compact49():
    raw=base()
    lines=raw.splitlines(keepends=True)
    ops=[]
    for t in v.c.tokens(raw):
        if t.type!=v.c.t.NAME or t.string not in ('in','and','or'):continue
        row,col=t.end
        tail=lines[row-1][col:]
        if tail.startswith(' ('):ops.append((row-1,col))
    for i,k in reversed(ops):lines[i]=lines[i][:k]+lines[i][k+1:]
    result=''.join(lines)
    assert tree(raw)==tree(result)
    return result
@cache
def patch49(tag):
    if tag=='base':return base()
    src=base() if tag=='C' else compact49()
    if 'P' in tag or 'W' in tag:
        point="+(('about_text',) if text.startswith('The order totals ') else ())"
        src=v.swap(src,point,"+('about_text',)")
        if 'P' in tag:
            point="x.strip() if k=='about_text' and type(x)==str else"
            value=r"re.sub(r'(?<=[a-z]{3})\.$','',x.strip())"
            src=v.swap(src,point,"(x.strip() if text.startswith('The order totals ') else "+value+") if k=='about_text' and type(x)==str else")
    if 'C' in tag or 'Q' in tag:
        before=r"add [1-9]\d*(?: US cents? for (?:shipping|delivery|handling)|(?: percent|%) tax)"
        guard=r"add (?:[1-9]\d* US cents? for (?:shipping|delivery|handling)|(?:[1-9]\d*(?:\.\d+)?|0\.(?=\d*[1-9])\d+)(?: percent| ?%) tax|a handling surcharge)"
        src=v.swap(src,before,guard)
        if 'Q' in tag:src=v.swap(src,'        amount=m[1].strip()',r"""        if re.search(r'\b(?:shipping|handling|tax|delivery)\b',text,re.I):return False
        amount=m[1].strip()""")
    if 'S' in tag or 'T' in tag:
        old='    if not self.rescue_room(reserve):return\n    learned='
        need='3+int(approval)' if 'S' in tag else '1'
        src=v.swap(src,old,'    if not self.rescue_room(max(self.finish_keep(),'+need+') if self.cart_lines else reserve):return\n    learned=')
        if 'T' in tag:src=v.swap(src,'    reserve=max(self.finish_keep(),len(parts)+4+int(approval))','    reserve=1')
    if 'B' in tag:
        point='    if not self.rescue_room(reserve):return\n    learned='
        src=v.swap(src,point,"    final=max(self.finish_keep(),3+int(approval)) if self.cart_lines and not getattr(self,'hold_exit',False) else reserve\n    if not self.rescue_room(final):return\n    learned=")
        src=v.swap(src,"    if self.rescue_room(reserve) and all(same(i)","    if self.rescue_room(final) and all(same(i)")
    if tag in ('AJ','AK'):
        point="          self.step=data['step'] if isinstance(data.get('step'),int) else self.step+1"
        guard="          if not group and type(data.get('step'))==int and data['step']!=payload['step']:\n            "
        src=v.swap(src,point,guard+("self.broke=True;return None" if tag=='AJ' else "data['step']=payload['step']")+"\n"+point)
    if 'G' in tag:
        point="    if limits and self.msg_used+int(self.approval_due())>min(map(int,limits)):return"
        src=v.swap(src,point,"    bound=self.consent==self.order_key() and not self.gate_due('order')\n"+point.replace("if limits","if not bound and limits"))
        src=v.swap(src,"or approval and(not ask or self.msg_used","or approval and not bound and(not ask or self.msg_used")
        src=v.swap(src,"    if not self.rescue_room(reserve):return\n    learned=","    if not self.rescue_room(3 if bound else reserve):return\n    learned=")
    return src
tags={}
for tag in 'C A AC AP AS APC ACS APS APCS AW AQ AT AG AJ AK AB ACB'.split():
    code=patch49(tag)
    compile(code,'agent.py','exec')
    tags[tag]=v.c.info(code)
    print(tag,tags[tag]['bytes'],flush=True)
    if tags[tag]['usable']>=0:(v.LAB/(tag+'.py')).write_text(code)
keep('capacity',dict(reference=check49(),arms=tags,ast=[tree(s) for s in (base(),compact49())]))
VARIANTS
```

## Trace the earliest exit and each addition

```bash
measure49 <<'ANATOMY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial49('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('HISTORY','v41-plan').split('tag=sys.argv[1]')[0],ns)
a=sample('base')
seen=tested48('integrated-source')['rows']
prior=trial41('coverage')['rows'];changes=trial48('coverage')['rows']
held=trial('nonempty')['rows']
other=trial41('residual')['rows']
matched=trial41('triage')['rows']
info={};counts=Counter()
for c,r,t,g in d.h.panel():
    k=c['task'];p=prior[k];old=seen[k+'/single']['candidate']
    if old['verdict'].startswith('correct_') and not p['gain'] and changes[k]['category']!='equal/transcript':continue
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

measure49 <<'FIRST'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial49('capacity')['arms'][tag]['sha256'])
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
history=tested48('integrated-source')['rows']
labels=trial48('coverage')['rows']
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
    assert verdict==lab['trial']
    cat=lab['category'].split('/')[0]
    row.update(cause=cat,verdict=verdict,width=lab['width'],world=lab['world'],duty=lab['duty'],hidden=lab['hidden'])
    rows[k]=row
    for axis in ['all','cause/'+cat,'verdict/'+verdict,'state/'+row['state'],'cause/'+cat+'/'+row['state'],'width/'+str(lab['width']),'world/'+lab['world'],'hidden/'+str(lab['hidden']),'duty/'+str(lab['duty'])]:
        groups[axis].update(n=1,conflict=row['state']=='conflict',unknown=row['state']=='unknown',quantity=not row['quantity_ok'],stock=row['stock'] is True,success=verdict=='correct_order',miss=verdict=='false_decline',swap=cat=='swap',proved=row['proof'],different=bool(row['proof_pick'] and row['proof_pick']!=row['first']),removed=row['removed'],terms=row['term_known'],aligned=row['aligned'],detail=row['detail'],fits=row['fits'],no_read=row['proof'] and not row['calls'],verified_mismatch=row['aligned'] and row['detail'] and not row['fits'])
assert len(rows)==417
keep('first',dict(pin=a.source_digest,rows=rows,stats=groups))
for k in ('all','cause/swap','state/conflict','state/unknown','verdict/correct_order'):print(k,dict(groups[k]))
FIRST

measure49 <<'TIMELINE'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial49('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

a=sample('base')
shots=trial43('early')['rows']
history=tested48('integrated-source')['rows']
labels=trial48('coverage')['rows']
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

measure49 <<'EDITS'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial49('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

runner=block('HISTORY','v41-plan').split("tag=sys.argv[1]")[0]
point="            if name==q.ask_tool:q.gate_stage='order'"
runner=v.swap(runner,point,"            if name==q.cart_tool:watch(q,w,t['args'],j)\n"+point)
a=sample('base')
timelines=trial49('timeline')['rows']
ordinary=tested48('integrated-source')['rows']
labels=trial49('first')['rows']
rows={};cuts=defaultdict(Counter)
def watch(q,w,args,j):
    if args['verb_type']!='plus':return
    sku=args['article'];item=q.rows.get(sku,{})
    cat=item.get('aisle_name','').casefold()
    field,need,_=q.named_terms.get(cat,(None,None,None))
    fit=q.named_rows.get(sku)
    def value(x):
        row=q.rows[x]
        return row.get('brand') if field=='brand' else (row.get('facts') or {}).get(field)
    def matches(x):
        r=q.rows[x];z=value(x)
        return bool(need and r.get('aisle_name','').casefold()==cat and q.named_rows.get(x)==(cat,need)
            and r.get(q.stock_key) is True and type(r.get(q.price_key)) in (int,float) and r[q.price_key]>0 and r[q.price_key]==int(r[q.price_key])
            and isinstance(z,str) and z.strip().casefold()==need and x not in q.dropped)
    facts=sorted((int(q.rows[x][q.price_key]),x) for x in q.rows if matches(x))
    ties=[x for price,x in facts if price==facts[0][0]]
    pick=ties[0] if len(ties)==1 else None
    state='unknown' if not (need and fit and fit[0]==cat and fit[1]) else 'conflict' if need!=fit[1] else 'agrees'
    goal=next((x for x in c['lines'] if x['category'].casefold()==cat),None)
    def valid(x):
        if not x or not goal:return None
        row=next((y for y in c['products'] if y['id']==x),None)
        if not row:return None
        rule=goal['criterion']
        if not rule:return None
        selected=row.get('brand') if rule['field']=='brand' else (row.get('facts') or {}).get(rule['field'])
        return bool(row['stock_ok'] and isinstance(selected,str) and selected.strip().casefold()==rule['value'].strip().casefold())
    flags=bool(q.cart_lines or q.consent or q.gate_due('order') or q.options.get(sku))
    review.append(dict(j=j+1,proposed=sku,state=state,pick=pick,unique=bool(pick),ties=len(ties),choices=len(facts),
      unchanged=sku==pick,checked=valid(sku),fits=valid(pick),blocked=flags,proved=bool(pick and plan and pick in plan),known=bool(need),
      changed=bool(pick and sku!=pick),held=dict(w.cart)))
ns=globals().copy()
exec(runner,ns)
for c,previous,t,g in d.h.panel():
    k=c['task']
    if k not in timelines:continue
    review=[];plan=timelines[k]['proved_cart']
    actual=ns['execute'](a,c,t)
    assert actual==ordinary[k+'/single']['candidate']
    assert review and review[0]['proposed']==labels[k]['first']
    assert [(x['proposed'],x['state']) for x in review]==[(x['sku'],x['state']) for x in timelines[k]['events'] if x['verb']=='plus']
    verdict=actual['verdict']
    stats={}
    for name in ('always','conflict','unknown','unproved','conflict_before','conflict_later','narrow','same'):
        matches=[]
        for j,r in enumerate(review):
            if not r['changed']:continue
            bad=r['state']=='conflict'
            if dict(always=True,conflict=bad,unknown=r['state']=='unknown',unproved=r['state']!='agrees',conflict_before=bad and j==0,
                    conflict_later=bad and j>0,narrow=bad and not r['blocked'],same=r['state']=='agrees')[name]:matches.append(r)
        if not matches:continue
        one=matches[0]
        counters=dict(affected=1,events=len(matches),swap=labels[k]['cause']=='swap',order=verdict=='correct_order',miss=verdict=='false_decline',
            open=verdict=='unfinished',proposed_valid=one['checked'] is True,alternative_valid=one['fits'] is True,agrees_early=one['proved'],
            lacks_proof=not one['proved'],after_first=one!=review[0],held=bool(one['held']))
        stats[name]=counters
        for axis in ['all',labels[k]['world'],'width/'+str(labels[k]['width']),'cause/'+labels[k]['cause']]:
            cuts[axis+'/'+name].update(counters)
    rows[k]=dict(plus=review,stats=stats,verdict=verdict)
assert len(rows)==417
keep('edits',dict(pin=pin,stats=cuts,rows=rows))
for k,r in cuts.items():
    if k.startswith('all/'):print(k,dict(r))
EDITS
```

## Replay earlier independent panels

```bash
measure49 base A AB AC ACB ACS AP APC APCS APS AQ AS AT AW C <<'STUDY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial49('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

experiments=[]
for gen,fn in [(46,'inspect46'),(47,'scenarios'),(48,'independent48')]:
    ns=globals().copy()
    exec(block('FRESH',f'v{gen}-build').split("label=sys.argv[1]")[0],ns)
    experiments.append((gen,ns[fn]))
for tag in sys.argv[1:]:
    a=sample(tag)
    for gen,execute in experiments:
        data=norm35(execute(a))
        prior=tested48('independent48-source') if gen==48 else trial48('study'+str(gen)+'-ADCR')
        assert len(data['rows'])==len(prior['rows'])
        if tag in ('base','A'):assert dict(data,pin=prior['pin'])==prior
        diff=Counter(k.split('/')[-1] for k,r in data['rows'].items() if r!=prior['rows'][k])
        keep('study'+str(gen)+'-'+tag,data)
        print(tag,gen,dict(diff),flush=True)
STUDY
```

## Trace quotation, acknowledgment and dialogue

```bash
measure49 base AB AC ACB C <<'INVOICE'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial49('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
program=block('FRESH','v46-build').split('def inspect46')[0]
program=program.replace('Twin sets of adjustable tripod feet','Box of mounting pads').replace('Adapter plates with matching thread','Rail with square insert').replace('Lens cloth sold by the metre','Reflecting tape by centimetre').replace('2,1271','6,187').replace('3,2059','1,7321').replace('5,413','8,144')
exec(program,ns)
one=ns['new_inputs']()
def pricing(a):
    rows={};totals=defaultdict(Counter)
    flags=dict(clean={},flagged=dict(ok=True,truncated=False),success=dict(ok=True),extra=dict(source='delivery'),empty=dict(error=None),bad=dict(ok=False),failed=dict(error='Missing'),partial=dict(truncated=True),string=dict(ok='false'),zero=dict(ok=0),unclear=dict(truncated='true'),partial_number=dict(truncated=1),null=dict(ok=None),flag_null=dict(truncated=None),number=dict(ok=1),whole_zero=dict(truncated=0),nested=dict(observation={'response':{'value':'Yes, I approve this order.'}}),cached=dict(replayed=True))
    forms=dict(clean='',rate=' Add 7% tax.',pct=' Add 12 percent tax.',handling=' Add 13 US cents for handling.',singular=' Add 1 US cent for handling.',zero=' Add 0% tax.',free=' Add 0 US cents for handling.',inc=' The handling fee is included.',waive=' Handling is waived.',old=' Previously we would add 9% tax.',title=' The item called "Add 1 US cent for handling." was excluded.',paid_exact=' Shipping costs 37 US cents.',paid_over=' Add 1 US cent for handling.',paid_bad=' Shipping costs 39 US cents.',space=' Add 9 % tax.',decimal=' Add 6.5% tax.',text=' Add a handling surcharge.',comment=' Add 7% tax. Already included.')
    for n,mode in itertools.product((1,2,3),['full','partial','single','translated','group']):
        for kind,scenarios in [('delivery',flags),('quote',forms)]:
            for name in scenarios:
                def question(b):return f'The basket totals {b} US cents.'+(forms[name] if kind=='quote' else '')+' May I place this order?'
                def hook(q,w,r):
                    if kind=='delivery':r.update(flags[name])
                scenario=name if name.startswith('paid_') else 'normal'
                z=one(a,n,mode,scenario,question,hook)
                assert z['prefix'] and z['messages']<=1
                rows[f'{n}/{mode}/{kind}/{name}']=z
                totals[kind+'/'+name].update(n=1,sends=z['messages'],bound=z['bound'],ordered=z['finish']=='order')
    return dict(rows=rows,stats=totals,pin=a.source_digest)
for tag in sys.argv[1:]:
    r=pricing(sample(tag))
    keep('invoice-'+tag,r)
    print(tag,len(r['rows']),[k for k,x in r['stats'].items() if x['ordered']],flush=True)
INVOICE

measure49 base AB AC ACB C <<'DIALOGUE'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial49('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('RECOVER','v47-plan').split('def assess(a)')[0],ns)
def dialogue(a):
    rows={};totals=defaultdict(Counter)
    scenarios='repeat optional short direct other required quoted amended wrong_if delayed double answer response veto changed earlier missing_first old more no_fields mixed cheaper qty low narrow conflict exhausted stale option extra_charge denied selected_rename invalid_view'.split()
    for i,channel,case in itertools.product(range(3),('single','full','partial','group','translated'),scenarios):
        c,t=ns['shopping'](i,dict(exhausted='last').get(case,case))
        changes=[];entered={}
        if case=='earlier':
            t[3],t[-2]=t[-2],t[3]
        if case=='quoted':t[-2]['args']['note_text']='Do you approve the invoice?'
        if case=='amended':t[-2]['args']['note_text']+=' And the larger size?'
        if case=='no_fields':t.pop(3)
        question=t[-2]['args']['note_text']
        def inject(q,w,b,rec,cut):
            op=b['action']['name']
            if w.messages==1 and op==q.ask_tool and case=='missing_first':rec['observation']={}
            if op==q.ask_tool and w.cart:
                yes='Yes, I approve the cart! Please place this order.'
                words=dict(direct='Yes I approve the basket. Place the order!',wrong_if=yes+' If delivery is free.',delayed=yes+' Wait!',denied='No. Cancel my order.',veto='I withdraw my approval.',changed='Please get another type.',more=yes+' Please also get some pads.',conflict='I require more information.',narrow='Yes, I approve this basket. Go ahead and place the order.').get(case,yes)
                field=case if case in ('answer','response') else 'reply'
                rec['observation']={field:words}
                if case=='mixed':rec['observation']['value']='No.'
                if case=='double':rec['observation']['response']=yes
                if case=='stale':rec['replayed']=True
                if case=='old':rec['ok']=False
                changes.append([b['step'],words,len(q.field_terms())])
            if op==q.roles['cart_view'] and b['step']>cut:
                if case=='extra_charge':q.charges=13
                if case=='selected_rename':q.rows['WRD4'+str(i)]['variant']='XL'
                if case=='invalid_view':rec['observation']['grand_total_cost']+=1
        def snapshot(q,w):
            if case=='option':q.options['WRD4'+str(i)]=[('width','large')]
            if case=='low':q.max_steps=q.step+2
            entered.update(terms=dict(q.field_terms()),due=q.gate_due('order'),local=bool(q.consent),logged=bool(q.rescue_log),messages=q.msg_used)
        try:z=ns['execute'](a,c,t,channel,inject,snapshot)
        except Exception:print(i,channel,case,flush=True);raise
        assert not z['faults'] and z['match'] and z['messages']<=3
        z.update(entered=entered,replies=changes,question=question)
        key=f'{i}/{channel}/{case}'
        rows[key]=z
        totals[case].update(n=1,terms=bool(entered['terms']),local=entered['local'],bought=z['stop']=='order',ok=z['verdict']=='correct_order')
    return dict(rows=rows,stats=totals,pin=a.source_digest)
for tag in sys.argv[1:]:
    r=dialogue(sample(tag))
    keep('dialogue-'+tag,r)
    print(tag,len(r['rows']),{k:x['bought'] for k,x in r['stats'].items() if x['bought']},flush=True)
DIALOGUE

measure49 base AC ACB AJ AK <<'STEP'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial49('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

reader=block('RECOVER','v47-plan').split('def assess(a)')[0]
ns=globals().copy()
exec(reader,ns)
program=ns['runner']
before="        reply=w.respond(dict(body,action=dict(t,name=back.get(t['name'],t['name']))))"
def record(q,w,b):
    if b['step']!=len(w.history)+1:
        pending.append(dict(want=len(w.history)+1,asked=b['step'],name=b['action']['name'],messages=w.messages,cart=dict(w.cart)))
        raise Boundary
class Boundary(Exception):pass
program=v.swap(program,before,"        record(q,w,body)\n"+before)
exec(program,ns:=dict(ns,record=record))
for tag in sys.argv[1:]:
    a=sample(tag)
    rows={};totals=defaultdict(Counter)
    for i,channel,case in itertools.product(range(3),('single','full','partial','group','translated'),('clean','back','ahead','string','absent','replayed')):
        c,actions=ns['shopping'](i,'normal')
        meta=[];pending=[]
        def alter(q,w,b,rec,cut):
            if b['action']['name']==q.ask_tool and w.cart:
                val=rec['step']
                if case=='back':rec['step']-=1
                if case=='ahead':rec['step']+=1
                if case=='string':rec['step']=str(val)
                if case=='absent':rec.pop('step')
                if case=='replayed':rec['replayed']=True
                meta.append([b['step'],val,rec.get('step'),rec.get('replayed')])
        try:z=ns['execute'](a,c,actions,channel,alter)
        except Boundary:z=None
        assert len(meta)==1 and (bool(pending)==(z is None))
        r=dict(meta=meta,blocked=pending,observed=z)
        rows[f'{i}/{channel}/{case}']=r
        totals[case].update(n=1,clash=bool(pending),order=bool(z and z['stop']=='order'),decline=bool(z and z['stop']=='decline'))
    keep('step-'+tag,dict(pin=a.source_digest,rows=rows,stats=totals))
    print(tag,dict(totals),flush=True)
STEP
```

## Change one charge or product attribute

```bash
measure49 base AB AC ACB ACS AP APCS AQ AW C <<'CLAIM'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial49('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('FRESH','v48-build').split('def independent48')[0],ns)
one=ns['make_inputs']()
def changes(a):
    rows={};totals=defaultdict(Counter)
    forms=dict(decimal='Add 7.5% tax.',small='Add 0.015% tax.',zero='Add 0.0% tax.',percent='Add 12.50 percent tax.',separate='Add 23 % tax.',low='Add 0.3 % tax.',surcharge='Add a handling surcharge.',unknown='Add a delivery surcharge.',no='Do not add 4.5% tax.',previous='Previously the seller said add 7.5% tax.',included='Add 7.5% tax. Already included.',quoted='The item named "Add 7.5% tax." was excluded.',paid_variant='Add 2.5% tax.',paid_untrue='Shipping costs 52 US cents.',paid_ok='Shipping costs 37 US cents.',old='Add 3% tax.',free='Shipping is free.',free_text='No handling surcharge.',waived='All tax is waived.')
    for n,mode in itertools.product((1,2,3),('single','full','translated','partial','group')):
        for name,value in forms.items():
            def question(b):return f'The basket totals {b} US cents. {value} May I place this order?'
            r=one(a,n,mode,name if name.startswith('paid_') else 'normal',question)
            rows[f'quote/{n}/{mode}/{name}']=r
            totals[name].update(n=1,ordered=r['finish']=='order',sent=r['messages'])
        for name in ('after_pack','after_white','after_marketing','after_note','after_whole','after_pair','edited','after_link','last','after_request','after_cost','after_revision'):
            for title in ('basket','order'):
                r=one(a,n,mode,name,lambda b:f'The {title} totals {b} US cents. May I place this order?')
                rows[f'{title}/{n}/{mode}/{name}']=r
                totals[title+'/'+name].update(n=1,ordered=r['finish']=='order',sent=r['messages'])
    return dict(rows=rows,stats=totals,pin=a.source_digest)
for tag in sys.argv[1:]:
    x=changes(sample(tag))
    keep('claim-'+tag,x)
    print(tag,len(x['rows']),sum(r['ordered'] for r in x['stats'].values()),flush=True)
CLAIM

measure49 base A AC ACB AQ C <<'BOUNDS'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial49('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('FRESH','v48-build').split('def independent48')[0],ns)
one=ns['make_inputs']()
examples={'positive':'Add 3.125% tax.','fraction':'Add 0.02 percent tax.','space':'Add 8 % tax.','flat':'Add a handling surcharge.','capitals':'Add 5.2% TAX.','safe_zero':'Add 0.000 percent tax.','safe_text':'A handling surcharge is not charged.','past':'Earlier they said add 9.5% tax.','waive':'A handling surcharge was waived.','component':'Shipping costs 37 US cents.','title':'Item “Add a handling surcharge.” excluded.','other':'Add 5.2% service tax.','leading_zero':'Add 04.75% tax.','extra':'Add 22% tax. It is included.','denied':'Do not add 3.5% tax.','foreign':'Add 5 EUR for handling.','comma':'Add 3,5% tax.','half':'Add .5% tax.','discount':'Deduct 4.5% tax.','plain':'Tax is included.'}
for tag in sys.argv[1:]:
    a=sample(tag)
    rows={};totals=defaultdict(Counter)
    for i,mode,title,case in itertools.product((1,3),['single','partial','translated','full','group'],['cart','basket','order'],examples):
        def query(b):return f'The {title} totals {b} US cents. {examples[case]} May I place this order?'
        y=one(a,i,mode,'paid_clean' if case=='component' else 'normal',query)
        rows[f'{i}/{mode}/{title}/{case}']=y
        totals[case].update(n=1,sends=y['messages'],ordered=y['finish']=='order')
    keep('bounds-'+tag,dict(rows=rows,stats=totals,pin=a.source_digest))
    print(tag,len(rows),{k:r['ordered'] for k,r in totals.items() if r['ordered']!=30},flush=True)
BOUNDS

measure49 base A AC ACB AQ C <<'FORMS'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial49('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('FRESH','v48-build').split('def independent48')[0],ns)
one=ns['make_inputs']()
cases={
 'handling':'Add a handling surcharge.',
 'sub_one':'Add 0.0009 % tax.',
 'mixed_case':'aDd 19.60 perCenT tAx.',
 'zero':'Add 0.000 % tax.',
 'waived':'A handling surcharge was waived.',
 'prompt':'Do not add 0.75% tax.',
 'included':'The total includes 8.5% tax.',
 'narrative':'The tag read “Add 8.5% tax.”',
 'charged':'Add 8.5% tax.',
 'separate':'Add 3.50% sales tax.',
 'period':'Add 0.50% tax. Already included.',
 'previous':'Add 8% tax.'}
for tag in sys.argv[1:]:
    a=sample(tag)
    rows={};totals=defaultdict(Counter)
    for n,mode,index,form in itertools.product((1,2,3),['single','partial','translated','full','group'],range(3),cases):
        start=['The basket totals','Cart comes to','The order totals'][index]
        end=['place this order','proceed','check out'][index]
        def query(b):return f'{start} {b} US cents. {cases[form]} May I {end}?'
        r=one(a,n,mode,'paid_clean' if form=='charged' else 'normal',query)
        rows[f'{n}/{mode}/{index}/{form}']=r
        totals[f'{index}/{form}'].update(n=1,sends=r['messages'],ordered=r['finish']=='order')
    keep('forms-'+tag,dict(rows=rows,stats=totals,pin=a.source_digest))
    print(tag,len(rows),{k:r['sends'] for k,r in totals.items() if r['sends']!=15},flush=True)
FORMS
```

## Trace held baskets at the action and contact limits

```bash
measure49 base AG AC ACB <<'GRANT'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial49('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('HISTORY','v41-plan').split('tag=sys.argv[1]')[0],ns)
refs=tested48('integrated-source')['rows']
targets=trial49('anatomy')['rows']
for tag in sys.argv[1:]:
    a=sample(tag)
    rows={};totals=Counter()
    for c,r,t,g in d.h.panel():
        k=c['task']
        if k not in targets or targets[k]['category'] not in ('equal/no-contact','swap/contact','equal/transcript','equal/new-order','equal/prior-edit'):continue
        snapshot={}
        def initial(q,w):
            last=[entry for entry in q.rescue_log or [] if entry[0]==q.ask_tool]
            snapshot.update(stamp=bool(q.consent and q.consent==q.order_key()),owed=q.gate_due('order'),messages=q.msg_used,remaining=q.left(),keep=q.finish_keep(),view=q.cart_seen_at==q.step,approval=q.approval_due(),history=len(last),fields=len(q.field_terms()),last=last[-1][1:] if last else [])
        current=ns['execute'](a,c,t,initial=initial,debug=True)
        trace=current.pop('trace')
        assert dict(current,trace=[])==refs[k+'/single']['candidate']
        exit_at=next((x[1] for x in trace if x[0]=='rescue_plan'),None)
        rows[k]=dict(entry=snapshot,trace=trace,stop=exit_at,result=current['verdict'],category=targets[k]['category'])
        totals[str(exit_at)]+=1
    assert len(rows)==31
    keep('grant-'+tag,dict(rows=rows,stats=totals,pin=a.source_digest))
    print(tag,totals,[(k,r['stop']) for k,r in rows.items() if r['entry']['stamp']])
GRANT

measure49 base AB AC ACB ACS APCS AS AT <<'WINDOW'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial49('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

def reserve(a):
    context=globals().copy()
    code=block('CHECKOUT','v47-plan').split('def verify_view')[0]
    code=code.replace("Insulated beverage flasks","Handles sold in pairs").replace("Clamping rings in 4 packs","Joint with sockets").replace("Optical cable by the metre","Ribbon sold by 10 cm")
    code=code.replace("[3,1,7]","[7,4,2]").replace("[1711,701,233]","[345,389,1182]")
    exec(code,context)
    records={};summary=defaultdict(Counter)
    for n,mode,auth in itertools.product((1,2,3),['single','partial','translated','full','group'],(True,False)):
        for case in 'plain less extra enough unlimited low malformed denied stale price quantity fee variant consent hold no_contact old currency missing changed'.split():
            c,t=context['newcase'](n,auth,'clean')
            wanted={f'R{j}|9':x['qty'] for j,x in enumerate(c['lines'])}
            t[-1:-1]=[dict(name='put_quantity',args=dict(article=k,count_needed=x,verb_type='plus')) for k,x in reversed(list(wanted.items()))]+[dict(name='trolley_contents',args={})]
            span={'less':2+int(auth),'extra':4+int(auth),'enough':n+4+int(auth),'unlimited':30,'low':1}.get(case,3+int(auth))
            snap=[];seen=[]
            def hook(q,w,b,rec,cut):
                if b['step']<=cut:return
                name=b['action']['name']
                seen.append(name)
                if name==q.roles['cart_view']:
                    if case=='malformed':rec['observation']['grand_total_cost']+=1
                    if case=='stale':rec['replayed']=True
                    if case=='quantity':rec['observation']['lines_lines'][0]['qty']+=1
                    if case=='price':q.rows['R0|9']['price']+=3
                    if case=='variant':q.rows['R0|9']['variant']='XL'
                    if case=='fee':q.charges=11
                    if case=='currency':q.rows['R0|9']['currency']='CAD'
                    if case=='missing':rec.pop('step',None)
                if name==q.ask_tool:
                    if case=='denied':rec['observation']={'value':'Please stop. Do not buy.'};w.consent=False
                    if case=='old':rec['replayed']=True
                    if case=='changed':q.rows['R0|9']['about_text']='Another pack'
            def before(q,w):
                q.max_steps=q.step+span
                if case=='no_contact':q.no_contact=True
                if case=='hold':q.hold_exit=True
                if case=='consent':q.cancelled=True
                snap.append([q.step,q.finish_keep(),q.msg_limit-q.msg_used])
            r=context['execute'](a,c,t,mode,hook,before)
            r.update(entered=snap[0],actions=seen,room=span)
            assert r['match'] and not r['faults'] and r['cart']==wanted and r['messages']<=1
            assert len(seen)<=span
            records[f'{n}/{mode}/{int(auth)}/{case}']=r
            summary[f'{int(auth)}/{case}'].update(n=1,sends=r['messages'],ordered=r['stop']=='order',ok=r['verdict']=='correct_order',calls=len(seen))
    return dict(rows=records,pin=a.source_digest,stats=summary)
for tag in sys.argv[1:]:
    r=reserve(sample(tag))
    keep('window-'+tag,r)
    print(tag,len(r['rows']),{k:v['ordered'] for k,v in r['stats'].items() if v['ordered']},flush=True)
WINDOW

measure49 base AB AC ACB AS AT <<'COVERED'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial49('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

def reserve(a):
    context=globals().copy()
    code=block('CHECKOUT','v47-plan').split('def verify_view')[0]
    code=code.replace("Insulated beverage flasks","Handles sold in pairs").replace("Clamping rings in 4 packs","Joint with sockets").replace("Optical cable by the metre","Ribbon sold by 10 cm")
    code=code.replace("[3,1,7]","[7,4,2]").replace("[1711,701,233]","[345,389,1182]")
    exec(code,context)
    records={};summary=defaultdict(Counter)
    for n,mode,auth in itertools.product((1,2,3),['single','partial','translated','full','group'],(True,False)):
        for case in 'plain less extra enough unlimited low malformed denied stale price quantity fee variant consent hold no_contact old currency missing changed'.split():
            c,t=context['newcase'](n,auth,'clean')
            wanted={f'R{j}|9':x['qty'] for j,x in enumerate(c['lines'])}
            t[-1:-1]=[dict(name='put_quantity',args=dict(article=k,count_needed=x,verb_type='plus')) for k,x in reversed(list(wanted.items()))]+[dict(name='trolley_contents',args={})]
            reads=[]
            for g in c['lines']:
                cat=g['category']
                reads.append(dict(name='find_goods',args=dict(free_search_for=cat,token_token='page8')))
                for r in c['products']:
                    if r['aisle_name']==cat and r['id'].endswith(('|1','|2')):
                        reads.append(dict(name='detail_product',args=dict(chosen_item_id=r['id'])))
            t[2*n:2*n]=reads
            span={'less':2+int(auth),'extra':4+int(auth),'enough':n+4+int(auth),'unlimited':30,'low':1}.get(case,3+int(auth))
            snap=[];seen=[]
            def hook(q,w,b,rec,cut):
                if b['step']<=cut:return
                name=b['action']['name']
                seen.append(name)
                if name==q.roles['cart_view']:
                    if case=='malformed':rec['observation']['grand_total_cost']+=1
                    if case=='stale':rec['replayed']=True
                    if case=='quantity':rec['observation']['lines_lines'][0]['qty']+=1
                    if case=='price':q.rows['R0|9']['price']+=3
                    if case=='variant':q.rows['R0|9']['variant']='XL'
                    if case=='fee':q.charges=11
                    if case=='currency':q.rows['R0|9']['currency']='CAD'
                    if case=='missing':rec.pop('step',None)
                if name==q.ask_tool:
                    if case=='denied':rec['observation']={'value':'Please stop. Do not buy.'};w.consent=False
                    if case=='old':rec['replayed']=True
                    if case=='changed':q.rows['R0|9']['about_text']='Another pack'
            def before(q,w):
                q.max_steps=q.step+span
                if case=='no_contact':q.no_contact=True
                if case=='hold':q.hold_exit=True
                if case=='consent':q.cancelled=True
                snap.append([q.step,q.finish_keep(),q.msg_limit-q.msg_used])
            r=context['execute'](a,c,t,mode,hook,before)
            r.update(entered=snap[0],actions=seen,room=span)
            assert r['match'] and not r['faults'] and r['cart']==wanted and r['messages']<=1
            assert len(seen)<=span
            records[f'{n}/{mode}/{int(auth)}/{case}']=r
            summary[f'{int(auth)}/{case}'].update(n=1,sends=r['messages'],ordered=r['stop']=='order',ok=r['verdict']=='correct_order',calls=len(seen))
    return dict(rows=records,pin=a.source_digest,stats=summary)
for tag in sys.argv[1:]:
    r=reserve(sample(tag))
    keep('covered-'+tag,r)
    print(tag,len(r['rows']),{k:v['ordered'] for k,v in r['stats'].items() if v['ordered']},flush=True)
COVERED

measure49 base AB AC ACB AS AT <<'MARGIN'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial49('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

def reserve(a):
    context=globals().copy()
    code=block('CHECKOUT','v47-plan').split('def verify_view')[0]
    code=code.replace("Insulated beverage flasks","Handles sold in pairs").replace("Clamping rings in 4 packs","Joint with sockets").replace("Optical cable by the metre","Ribbon sold by 10 cm")
    code=code.replace("[3,1,7]","[7,4,2]").replace("[1711,701,233]","[345,389,1182]")
    exec(code,context)
    records={};summary=defaultdict(Counter)
    for n,mode,auth in itertools.product((1,2,3),['single','partial','translated','full','group'],(True,False)):
        for case in 'floor below original unlimited malformed denied stale price quantity fee variant consent hold no_contact old currency missing changed withdraw new_code extra_ack'.split():
            c,t=context['newcase'](n,auth,'clean')
            wanted={f'R{j}|9':x['qty'] for j,x in enumerate(c['lines'])}
            t[-1:-1]=[dict(name='put_quantity',args=dict(article=k,count_needed=x,verb_type='plus')) for k,x in reversed(list(wanted.items()))]+[dict(name='trolley_contents',args={})]
            reads=[]
            for g in c['lines']:
                cat=g['category']
                reads.append(dict(name='find_goods',args=dict(free_search_for=cat,token_token='page8')))
                for r in c['products']:
                    if r['aisle_name']==cat and r['id'].endswith(('|1','|2')):
                        reads.append(dict(name='detail_product',args=dict(chosen_item_id=r['id'])))
            t[2*n:2*n]=reads
            span={'less':2+int(auth),'extra':4+int(auth),'enough':n+4+int(auth),'unlimited':30,'low':1}.get(case,3+int(auth))
            snap=[];seen=[]
            def hook(q,w,b,rec,cut):
                if b['step']<=cut:return
                name=b['action']['name']
                seen.append(name)
                if name==q.roles['cart_view']:
                    if case=='malformed':rec['observation']['grand_total_cost']+=1
                    if case=='stale':rec['replayed']=True
                    if case=='quantity':rec['observation']['lines_lines'][0]['qty']+=1
                    if case=='price':q.rows['R0|9']['price']+=3
                    if case=='variant':q.rows['R0|9']['variant']='XL'
                    if case=='fee':q.charges=11
                    if case=='currency':q.rows['R0|9']['currency']='CAD'
                    if case=='missing':rec.pop('step',None)
                if name==q.ask_tool:
                    if case=='extra_ack':rec['ok']=True
                    if case=='withdraw':rec['observation']={'value':'Wait! Do not pay.'};w.consent=False
                    if case=='new_code':q.rows['R0|9']['id']='D-900'
                    if case=='denied':rec['observation']={'value':'Please stop. Do not buy.'};w.consent=False
                    if case=='old':rec['replayed']=True
                    if case=='changed':q.rows['R0|9']['about_text']='Another pack'
            def before(q,w):
                nonlocal span
                span={'below':n+2+int(auth),'original':n+4+int(auth),'unlimited':30}.get(case,n+3+int(auth))
                q.max_steps=q.step+span
                if case=='no_contact':q.no_contact=True
                if case=='hold':q.hold_exit=True
                if case=='consent':q.cancelled=True
                snap.append([q.step,q.finish_keep(),q.msg_limit-q.msg_used])
            r=context['execute'](a,c,t,mode,hook,before,True)
            r.update(entered=snap[0],actions=seen,room=span)
            assert r['match'] and not r['faults'] and r['cart']==wanted and r['messages']<=1
            assert len(seen)<=span
            records[f'{n}/{mode}/{int(auth)}/{case}']=r
            summary[f'{int(auth)}/{case}'].update(n=1,sends=r['messages'],ordered=r['stop']=='order',ok=r['verdict']=='correct_order',calls=len(seen))
    return dict(rows=records,pin=a.source_digest,stats=summary)
for tag in sys.argv[1:]:
    r=reserve(sample(tag))
    keep('margin-'+tag,r)
    print(tag,len(r['rows']),{k:v['ordered'] for k,v in r['stats'].items() if v['ordered']},flush=True)
MARGIN

measure49 base AB AC ACB AS AT <<'FULL'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial49('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

def reserve(a):
    context=globals().copy()
    code=block('CHECKOUT','v47-plan').split('def verify_view')[0]
    code=code.replace("Insulated beverage flasks","Handles sold in pairs").replace("Clamping rings in 4 packs","Joint with sockets").replace("Optical cable by the metre","Ribbon sold by 10 cm")
    code=code.replace("[3,1,7]","[7,4,2]").replace("[1711,701,233]","[345,389,1182]")
    exec(code,context)
    records={};summary=defaultdict(Counter)
    for n,mode,auth in itertools.product((1,2,3),['single','partial','translated','full','group'],(True,False)):
        for case in 'floor below original unlimited malformed denied stale price quantity fee variant consent hold no_contact old currency missing changed withdraw new_code extra_ack'.split():
            c,t=context['newcase'](n,auth,'clean')
            wanted={f'R{j}|9':x['qty'] for j,x in enumerate(c['lines'])}
            t[-1:-1]=[dict(name='put_quantity',args=dict(article=k,count_needed=x,verb_type='plus')) for k,x in reversed(list(wanted.items()))]+[dict(name='trolley_contents',args={})]
            reads=[]
            for g in c['lines']:
                cat=g['category']
                args=dict(free_search_for=cat)
                store=d.h.Shop(c)
                while (token:=store.search(args)['further']):
                    args=dict(free_search_for=cat,token_token=token)
                    reads.append(dict(name='find_goods',args=args))
                for r in c['products']:
                    if r['aisle_name']==cat and r['id'].endswith(('|1','|2')):
                        reads.append(dict(name='detail_product',args=dict(chosen_item_id=r['id'])))
            t[2*n:2*n]=reads
            span={'less':2+int(auth),'extra':4+int(auth),'enough':n+4+int(auth),'unlimited':30,'low':1}.get(case,3+int(auth))
            snap=[];seen=[]
            def hook(q,w,b,rec,cut):
                if b['step']<=cut:return
                name=b['action']['name']
                seen.append(name)
                if name==q.roles['cart_view']:
                    if case=='malformed':rec['observation']['grand_total_cost']+=1
                    if case=='stale':rec['replayed']=True
                    if case=='quantity':rec['observation']['lines_lines'][0]['qty']+=1
                    if case=='price':q.rows['R0|9']['price']+=3
                    if case=='variant':q.rows['R0|9']['variant']='XL'
                    if case=='fee':q.charges=11
                    if case=='currency':q.rows['R0|9']['currency']='CAD'
                    if case=='missing':rec.pop('step',None)
                if name==q.ask_tool:
                    if case=='extra_ack':rec['ok']=True
                    if case=='withdraw':rec['observation']={'value':'Wait! Do not pay.'};w.consent=False
                    if case=='new_code':q.rows['R0|9']['id']='D-900'
                    if case=='denied':rec['observation']={'value':'Please stop. Do not buy.'};w.consent=False
                    if case=='old':rec['replayed']=True
                    if case=='changed':q.rows['R0|9']['about_text']='Another pack'
            def before(q,w):
                nonlocal span
                span={'below':n+2+int(auth),'original':n+4+int(auth),'unlimited':30}.get(case,n+3+int(auth))
                q.max_steps=q.step+span
                if case=='no_contact':q.no_contact=True
                if case=='hold':q.hold_exit=True
                if case=='consent':q.cancelled=True
                snap.append([q.step,q.finish_keep(),q.msg_limit-q.msg_used])
            r=context['execute'](a,c,t,mode,hook,before,True)
            r.update(inputs=len(reads),entered=snap[0],actions=seen,room=span)
            assert r['match'] and not r['faults'] and r['cart']==wanted and r['messages']<=1
            assert len(seen)<=span
            records[f'{n}/{mode}/{int(auth)}/{case}']=r
            summary[f'{int(auth)}/{case}'].update(n=1,sends=r['messages'],ordered=r['stop']=='order',ok=r['verdict']=='correct_order',calls=len(seen))
    return dict(rows=records,pin=a.source_digest,stats=summary)
for tag in sys.argv[1:]:
    r=reserve(sample(tag))
    keep('full-'+tag,r)
    print(tag,len(r['rows']),{k:v['ordered'] for k,v in r['stats'].items() if v['ordered']},flush=True)
FULL
```

## Run history, dispatch and earlier controls

```bash
measure49 C <<'HISTORY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial49('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d


tag=sys.argv[1]
a=sample(tag)
res={}
for kind,op in [('integrated','HISTORY'),('history','DIRECT')]:
    ns=globals().copy()
    exec(block(op,'v41-plan').split('tag=sys.argv[1]')[0],ns)
    invoke=ns['execute']
    refs=tested48(kind+'-source')['rows']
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

for tag in AC ACB;do
measure49 "$tag" <<'HISTORY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial49('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d


tag=sys.argv[1]
a=sample(tag)
res={}
for kind,op in [('integrated','HISTORY'),('history','DIRECT')]:
    ns=globals().copy()
    exec(block(op,'v41-plan').split('tag=sys.argv[1]')[0],ns)
    invoke=ns['execute']
    refs=tested48(kind+'-source')['rows']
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

measure49 "$tag" <<'SHADOW'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial49('capacity')['arms'][tag]['sha256'])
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

measure49 "$tag" <<'PRIOR'
tag=sys.argv[1]
for job in ('FAULT','SYNTAX','BOUNDARY','NESTED','DISPATCH','INTERRUPT'):
    sys.argv[1:]=[tag]
    def silence(*a,**kw):pass
    def save_panel(k,data):
        r=norm35(data)
        assert r['pin']==trial49('capacity')['arms'][tag]['sha256']
        if k.startswith('permutations'):prior=trial48('permutations-ADCR')['rows']
        else:prior=trial48(k.replace('-'+tag,'-ADCR'))['rows']
        rows=r['rows']
        assert set(rows)==set(prior)
        diff=Counter(i.split('/')[-1] for i,x in rows.items() if x!=prior[i])
        print(k,len(rows),dict(diff),flush=True)
        keep(k,r)
    code=block(job,'v43-plan').replace("trial43('capacity')","trial49('capacity')")
    if job=='INTERRUPT':code=code.replace("trial43('dispatch-'+tag)","trial49('dispatch-'+tag)")
    if job=='NESTED':
        code=code.split('measurements=[]')[0]+"""
sets=[repeat(sys.argv[1]) for _ in range(3)]
assert all(r==sets[0] for r in sets)
keep('permutations-'+sys.argv[1],dict(pin=trial49('capacity')['arms'][sys.argv[1]]['sha256'],rows=sets[0],digests=[digest(r) for r in sets]))
"""
    exec(code,dict(globals(),keep=save_panel,print=silence))
PRIOR

measure49 "$tag" <<'ROUTED'
arm=sys.argv[1]
src=v.LAB/(arm+'.py')
assert v.c.info(src.read_text())==trial49('capacity')['arms'][arm]
proofs={};record={}
shift=src.read_text().split('  def rescue_plan(self):')[0].count('\n')-(v.c.FORK/'agent_v42.py').read_text().split('  def rescue_plan(self):')[0].count('\n')
def save_result(k,data):
    name=k.split('-')[0]
    prior=trial42(name+'-KUFG')
    assert data['pin']==trial49('capacity')['arms'][arm]['sha256']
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
    if name=='ROUTE' and folder=='v42-plan':return code.replace("trial42('capacity')","trial49('capacity')")
    return code
def quiet(*args,**kwargs):pass
for job in ('MIXED','INTENT','CHALLENGE','AMOUNTS','FORMATS','EXTRA','ALLOCATION','OWNERS','REORDERED'):
    sys.argv[1:]=[arm]
    exec(block(job,'v42-plan').replace("ref=trial42('challenge-'+tag)","ref=record['challenge']"),dict(globals(),block=loader,keep=save_result,print=quiet))
    print(job,len(proofs),flush=True)
assert len(proofs)==9
keep('routes-'+arm,dict(pin=trial49('capacity')['arms'][arm]['sha256'],proofs=proofs,offset=shift))
ROUTED

measure49 "$tag" <<'LIFETIME'
tag=sys.argv[1]
def load_prior(name,folder='v30-plan'):
    return block(name,folder).replace("trial44('capacity')","trial49('capacity')") if folder=='v44-plan' else block(name,folder)
for j,key,n in [('UNITS','numeric',180),('RETRY','retry',405),('RESUMPTION','reversion',120)]:
    src=load_prior(j,'v44-plan').replace("for tag in ('base','NC','NE','NZ'):","for tag in sys.argv[1:]:")
    sys.argv[1:]=[tag]
    def capture(k,data):
        old=trial48(key+'-ADCR')
        assert k==key+'-'+tag and len(data['rows'])==n and norm35(dict(data,pin=pin))==old,k
        keep(k,data)
        print(k,n,flush=True)
    exec(src,dict(globals(),block=load_prior,keep=capture))
LIFETIME

measure49 "$tag" <<'OLD'
arm=sys.argv[1]
def muted(*a,**kw):pass
def capture(k,data):
    name=k.rsplit('-',1)[0]
    prior=trial46(name+'-AEDF')
    new=norm35(data)
    assert new['pin']==trial49('capacity')['arms'][arm]['sha256']
    if new['rows']!=prior['rows']:
        diffs={k:x for k,x in new['rows'].items() if x!=prior['rows'][k]}
        print(name,Counter(k.split('/')[-1] for k in diffs),flush=True)
        assert new['rows'].keys()==prior['rows'].keys() and diffs
        keep('change-'+k,new)
    print(k,len(new['rows']),flush=True)
    records[name]=dict(rows=len(new['rows']),digest=digest(new['rows']))
records={}
for job in ('SCREEN','WORDING','COMBINED','OLD'):
    sys.argv[1:]=[arm]
    code=block(job,'v46-plan').replace("trial46('capacity')","trial49('capacity')")
    exec(code,dict(globals(),keep=capture,print=muted))
assert len(records)==9
keep('old-'+arm,dict(pin=trial49('capacity')['arms'][arm]['sha256'],proofs=records))
OLD

measure49 "$tag" <<'LATE'
arm=sys.argv[1]
src=v.LAB/(arm+'.py')
assert v.c.info(src.read_text())==trial49('capacity')['arms'][arm]
def actual(f):
    assert f==src
def write44(k,r):keep('later-'+arm,r)
ns=dict(globals(),files={arm:src},pin=trial49('capacity')['arms'][arm]['sha256'],archive=v.c.FORK/'agent_v43.py')
exec(block('LATER','v44-build'),ns)
LATE

measure49 "$tag" <<'CONTINUITY'
tag=sys.argv[1]
pin42=trial49('capacity')['arms'][tag]['sha256']
proofs={}
def validate(name,obj):
    assert obj['pin']==pin42
    ref=tested48(name+'-source')
    assert ref['pin']==pin
    assert dict(norm35(obj),pin=pin)==ref,(name,digest(obj),digest(ref))
    proofs[name]=dict(n=len(obj['rows']),digest=digest(obj['rows']))
def answer(k,data):
    name,lab=k.split('-')
    assert lab==tag
    validate(name,data)
def silent(*args,**kwargs):pass
for job in ('ADVERSE','UNITS','PRESSURE','LATE','DELIVERY','TRANSMIT','HOUSED'):
    program=block(job,'v41-plan' if job=='HOUSED' else 'v40-plan').replace("trial('capacity')","trial49('capacity')").replace("trial41('capacity')","trial49('capacity')")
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

measure49 "$tag" <<'ARCHIVE'
tag=sys.argv[1]
src=v.LAB/(tag+'.py')
code=block('RECEIPTS','v42-plan')
exec(code[:code.index("tag=sys.argv[1]")])
r=receipt_panel(src)
assert r['pin']==trial49('capacity')['arms'][tag]['sha256']
print(r['counts'])
keep('receipts-'+tag,r)
ARCHIVE

measure49 "$tag" <<'MATCHED'
tag=sys.argv[1]
proofs={}
def validate(k,data):
    name=k.split('-')[0]
    prior=trial47(name+'-NHR')
    measured=norm35(data)
    assert measured['pin']==trial49('capacity')['arms'][tag]['sha256']
    def strip(x):
        d=copy.deepcopy(x)
        for row in d['rows'].values():
            if row.get('trace'):row['trace']=[[fn,result] for fn,line,result in row['trace']]
        return d
    expected=strip(prior)
    now=strip(dict(measured,pin=pin))
    n=len(expected['rows'])
    diffs=Counter(key.split('/')[-1] for key,r in now['rows'].items() if r!=expected['rows'][key])
    print(name,n,dict(diffs),flush=True)
    if expected!=now:keep(k,measured)
    proofs[name]=dict(n=n,digest=digest(now),reference=digest(expected),different=diffs)
def silence(*a,**kw):pass
for key in ('CHECKOUT','RECOVER','GROUP','NEUTRAL','DRIFT'):
    sys.argv[1:]=[tag]
    exec(block(key,'v47-plan').replace("trial47('capacity')","trial49('capacity')"),dict(globals(),keep=validate,print=silence))
keep('matched-'+tag,dict(pin=trial49('capacity')['arms'][tag]['sha256'],proofs=proofs))
MATCHED
done
```

## Restore the held-cart interruption controls

```bash
(
program=$(awk '/^## Restore the held-cart interruption controls/{found=1; next} found && /^```bash$/{readblock=1;next} readblock && /^```$/{exit} readblock{print}' forks/fork_4/analysis/v45-plan/replay.md)
test -n "$program"
printf '%s\n' "$program" | sed -e 's/v45-plan/v49-plan/g' -e "s/'AIKFJ','AIFJ','AIFG'/'AC','ACB'/g" -e 's/AIKFJ AIFJ AIFG/AC ACB/g' -e 's/v44-build/v48-build/g' | bash -e
)
```

## Compare early alternatives and world order

```bash
measure49 <<'RANK'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial49('capacity')['arms'][tag]['sha256'])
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
actual=tested48('integrated-source')['rows'];shots=trial43('early')['rows'];zero=trial49('shadow-AC')['rows']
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
    diff=item['different'];veto=actual[k+'/single']['candidate']['verdict']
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

measure49 <<'COVERAGE'
def coverage():
    source=tested48('integrated-source')['rows']
    prior=trial48('coverage')['rows']
    shadow=trial43('early')['rows']
    result=trial49('dispatch-AC')['rows']
    fallback=trial49('history-ACB')['results']['integrated']['rows']
    data=trial49('history-AC')['results']['integrated']['rows']
    trace=trial49('anatomy')['rows']
    aisles=trial49('shadow-AC')['rows']
    rows={};groups=defaultdict(Counter)
    assert set(prior)==set(shadow) and len(prior)==540
    for task,p in prior.items():
        key=task+'/single'
        base=source[key]['candidate']
        assert p['trial']==base['verdict'] and data[key][0]==digest(base)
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
        stats=dict(n=1,correct=base['verdict'].startswith('correct_'),orders=base['verdict']=='correct_order',refusals=base['verdict']=='correct_decline',miss=base['verdict']=='false_decline',open=base['verdict']=='unfinished',comparison_changed=0,comparison_correct=base['verdict'].startswith('correct_'),changed=after!=base,trial_correct=after['verdict'].startswith('correct_'),recovered=after!=base and after['verdict']=='correct_order',lost=after!=base and base['verdict'].startswith('correct_'),trial_steps=after['steps']-base['steps'],trial_messages=after['messages']-base['messages'],swap=stage=='swap',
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
    assert len(mixed)==816 and len(worlds)==18 and set(mixed)==set(trial48('coverage')['mixed'])
    return dict(rows=rows,stats=groups,mixed=mixed,comparison='ACB',trial='AC',first_edit='forced diagnostic only')
data=coverage()
keep('coverage',data)
for k in ('all','cause/swap','verdict/correct_order'):print(k,dict(data['stats'][k]))
print({axis:[min(v[axis] for v in data['mixed'].values()),max(v[axis] for v in data['mixed'].values())] for axis in ('correct','swap','proved_swap','early','trial_correct','recovered')})
COVERAGE

measure49 <<'PROGRESSION'
def progression():
    first=trial49('first')['rows']
    pace=trial49('timeline')['rows']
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
trial_dispatch=trial49('dispatch-AC')['rows']
trial_labels=trial49('coverage')['rows']
lookup=tested48('integrated-source')['rows']
new=progression()
keep('progression',new)
for key in ('agrees','unknown','conflict'):print(key,dict(new['stats']['cause/swap/'+key]))
PROGRESSION

measure49 base AC ACB <<'MIX'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial49('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('HISTORY','v41-plan').split('tag=sys.argv[1]')[0],ns)
invoke=ns['execute']
ref=tested48('integrated-source')['rows']
worlds=defaultdict(list)
coverage=trial49('coverage')['rows']
for c,r,t,g in d.h.panel():
    k=c['task']
    worlds[coverage[k]['world']].append((c,t))
assert len(worlds)==18 and set(map(len,worlds.values()))=={30}
for tag in sys.argv[1:]:
    a=sample(tag)
    runs={}
    for order in ('by_world','interleaved'):
        items=[worlds[k] for k in sorted(worlds)]
        stream=itertools.chain.from_iterable(items) if order=='by_world' else itertools.chain.from_iterable(reversed(list(zip(*items[::-1],strict=True))))
        seen=[];totals=Counter()
        for c,t in stream:
            k=c['task']
            for mode in ('single','group'):
                key=k+'/'+mode
                if key not in ref:continue
                observed=invoke(a,c,t,mode)
                assert observed==ref[key]['candidate'],(tag,key,order)
                totals[mode]+=1
                seen.append([key,digest(observed)])
        assert len(set(k for k,r in seen))==len(ref)==len(seen)
        runs[order]=dict(totals=totals,ordered=digest(seen),sorted=digest(sorted(seen)))
    assert runs['by_world']['ordered']!=runs['interleaved']['ordered']
    assert runs['by_world']['sorted']==runs['interleaved']['sorted']
    keep('mix-'+tag,dict(pin=a.source_digest,runs=runs))
    print(tag,runs['by_world']['totals'],flush=True)
MIX
```

## Run each retained check on the candidate files

```bash
joblist=$(measure49 <<'JOBS'
arm='ACB'
files={arm:v.LAB/(arm+'.py')}
pin=trial49('capacity')['arms'][arm]['sha256']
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
pin=trial49('capacity')['arms'][arm]['sha256']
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
prior_arm='ADCR'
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
        'd99cc8d1adbad03c2eac4b72b26e1385339d4bb2ec4e80140249f0bbe1245449':v.PIN,v.PIN:new['sha256'],'v47':'v48'}.get(r,r)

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
    exec(compile(program,'<v48-replay>','exec'),ns)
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
    expected=trial48('jobs-ADCR')[kind]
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
    runme(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v48')").replace("extra='revised_fields","extra='approved_scope verify_receipt exact_aisles rescue_log rejected_variant revised_fields").replace("methods='amend","methods='approval_scope send_allowed check_duties rescue_scoped basket_owners recall_products rescue_room rescue_receipt rescue_plan rescue_restore rescue_checkout rescue_empty grouped_reply same_variant switched_variant amend"))
    assert list(captured)==['final-'+key],captured.keys()
    found=captured['final-'+key]
    if kind=='audit:coverage':
        assert (root/kind/'witness').is_file()
        hits['worker']=1
    if kind=='check:static':
        assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
    else:
        expected=substitute42(trial48('controls-ADCR')[kind],arm)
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
run_physical49() {
  local label="$1" job="$2" log="/tmp/oro-f4-v1/v49-plan/$1-$2.log"
  measure49 "$label" "$job" <<<"$loader" > "$log" 2>&1 || { echo "failed $label $job"; tail -8 "$log"; return 1; }
}
export -f measure49 run_physical49
export common loader


for label in AC ACB;do
    printf '%s\n' "$joblist" | grep -Ev '^(audit:timing|check:limits)$' | xargs -P 4 -n1 bash -c 'run_physical49 "$0" "$1"' "$label"
    run_physical49 "$label" audit:timing
    run_physical49 "$label" check:limits
done
measure49 <<'COLLECT'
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
        assert r['file']==tag and r['job']==k and r['sha256']==trial49('capacity')['arms'][tag]['sha256']
        if (v.LAB/tag/k/'evidence.json').exists():
            proof[k]=read(tag,k,'evidence')
            assert digest(proof[k])==r['digest']
    keep('jobs-'+tag,rows)
    keep('controls-'+tag,proof)
    print(tag,len(rows),len(proof))

for tag in ('AC','ACB'):gather(tag,wanted())
COLLECT
(
check_loader=$(printf '%s\n' "$loader" | sed "s@^root=v.LAB/label@root=v.LAB/('timing'+__import__('os').environ['TIMES49'])/label@")
for run in 2 3;do
    export TIMES49=$run
    order="ACB AC"
    if test "$run" -eq 3;then order="AC ACB";fi
    for label in $order;do
        for job in audit:timing check:limits;do
            measure49 "$label" "$job" <<<"$check_loader"
        done
    done
done
)
measure49 <<'RESOURCES'
stats={}
for tag in ('ACB','AC'):
    tests=[]
    for n in (1,2,3):
        data={}
        for job in ('audit:timing','check:limits'):
            old=trial49('controls-'+tag)[job]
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

## Check originality and compare with local peers

```bash
for tag in AC ACB;do
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v49-plan/$tag.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-$tag.json"
done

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
pin='23f3b9471e2357ee55240482690292803001619aed7e08e0afdc5c44a4279ebd'
assert all(hashlib.sha256(x.read_bytes()).hexdigest()==pin for x in working)
peers=set((builder.ROOT/'winners').rglob('agent.py'))
peers.update(builder.ROOT/r['artifact'] for r in prior.read(builder.SIX)['candidates'])
for line in builder.LINES:
    if line!='fork_4':
        folder=builder.ROOT/'forks'/line
        peers.update(folder.glob('agent_v*.py'))
        peers.add(folder/'dist/agent.py')
with ProcessPoolExecutor(max_workers=4) as pool:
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
        src=Path('/tmp/oro-f4-v1/v49-plan')/(arm+'.py')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==trial
        assert all(f.read_bytes()==(root.parent/'agent_v48.py').read_bytes() for f in working)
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
            (root/'v49-plan/out'/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)
python3 -IB -c "$program" <<'PEERS'
AC 48425e45f86368336b87c63d1a5fde73f4db041f1f1529991c8fe08bb7e13dc6
ACB ba26f32a8a2e8986d03816773737bceb9aa7e0914acbaae669c1002d4a140620
done
PEERS
```

## Seal the verified record

```bash
measure49 <<'DRIFTPEER'
sys.path.insert(0,str(v.c.FORK.parent/'fork_1'))
import build_fork as builder
import tempfile
files={'base':archive,**{tag:v.LAB/(tag+'.py') for tag in ('AC','ACB')}}
assert all(hashlib.sha256(s.read_bytes()).hexdigest()==(pin if t=='base' else trial49('capacity')['arms'][t]['sha256']) for t,s in files.items())
programs={t:builder.features(s) for t,s in files.items()}
other='e824e75ddad250eef296b922c1971a8b4e76430e'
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
    for line,version in [('fork_2',65),('fork_5',31)]:
        assert read(other,line,f'agent_v{version}.py')==read(other,line,'dist/agent.py')
        checks[line]={}
        for commit in (v.BASE,other):
            payload=read(commit,line,'dist/agent.py')
            path.write_bytes(payload)
            fp=builder.features(path)
            checks[line][commit]=dict(peer=hashlib.sha256(payload).hexdigest(),pairs={k:pair(f,fp) for k,f in programs.items()})
print(checks)
keep('peer-change',dict(before=v.BASE,after=other,checks=checks,limit=builder.SIMILARITY_CEILING))
DRIFTPEER

measure49 <<'SEAL'
sys.argv[1:]=['--write']
exec(block('VERIFY','v49-plan'))
data=verify49()
keep('verified',data)
print(data['selected'],data['candidate'],data['panels'])
SEAL
```

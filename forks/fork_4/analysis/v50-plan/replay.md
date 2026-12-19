# fork_4 v50 planning evidence and reproduction

Run the first two blocks together from private/oro for offline verification. For regeneration use a disposable checkout, a fresh scratch directory at the documented path and the archived inputs and local histories. Run the first block then all blocks after the verifier in one shell, in order. The DF comparison intentionally records failed preconditions and changed observations. The job summary requires every missing record to have an assertion failure. F must complete all jobs. Timings and public files may change. These local programs use no external model or sealed practice.

## Frozen input and readers

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v50-plan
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
v.BASE='e578363fcac724174c429219dd5b415bebfa7092'
v.PIN='48425e45f86368336b87c63d1a5fde73f4db041f1f1529991c8fe08bb7e13dc6'
v.LAB=Path('/tmp/oro-f4-v1/v50-plan')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v50-plan'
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
    raw=v.c.git(v.BASE,'agent_v49.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v49.py',))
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
b=p.parent/'v49-build'
build='2c30c53d37b610c62069302fecd0816199f2f7f9'
def write39(k,x,folder=b/'out'):
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v39-build')
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}

pin=v.PIN
archive=v.c.FORK/'agent_v49.py'
def check50():
    src=base().encode()
    assert v.c.git(build,'agent.py')==v.c.git(build,'dist/agent.py')==src
    assert tested49('verified')['identity']['sha256']==pin and len(src)==899342
    for name in ('agent_v49.json','dist/gate-v49.json'):
        raw=v.c.git(v.BASE,name)
        assert raw==(v.c.FORK/name).read_bytes()
    assert json.loads(archive.with_suffix('.json').read_bytes())['build_commit']==build
    assert v.c.git(build,'analysis/v49-build/out/verified.json')==(b/'out/verified.json').read_bytes()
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
def trial49(k):return out(k,'v49-plan')
def tested49(k):return out(k,'v49-build')
def trial50(k):return json.loads((work/'out'/(k+'.json')).read_bytes())
COMMON
)
measure50() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
```

## Verify the saved evidence

```bash
measure50 <<'VERIFY'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
prior_arm='AC'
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
        '23f3b9471e2357ee55240482690292803001619aed7e08e0afdc5c44a4279ebd':v.PIN,v.PIN:new['sha256'],'v48':'v49'}.get(r,r)

def variant(code):
    if code=='base':return base()
    raise ValueError(code)
@cache
def profile(label):
    return v.c.info(base()) if label=='base' else trial50('capacity')['arms'][label]
def compare_deck(tag):
    rows=trial50('jobs-'+tag);ctrl=trial50('controls-'+tag)
    pin=profile(tag)['sha256']
    assert sorted(rows)==wanted() and len(ctrl)==45
    priorjobs=tested49('jobs-source')
    previous=tested49('controls-source')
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
            assert tag=='F'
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
    orig=trial50('origin-'+tag)
    assert orig['sha256']==pin and orig['static_checks_pass'] and not orig['team']['unique_unexplained_matches']
    g=trial50('scan-'+tag)
    assert g['ok'] and g['disposable'] and g['compared']>=473 and g['artifact_sha256']==pin
    assert g['source_bytes']==g['artifact_bytes']==profile(tag)['bytes']<900000
    tape=trial50('receipts-'+tag)
    assert tape['pin']==pin and tape['episodes']==tested49('receipts-source')['episodes'] and tape['counts']==tested49('receipts-source')['counts']
    return dict(jobs=len(rows),observations=total,retained=146,exact=146-len(changed),reviewed=changed,inherited=34,controls=11,compared=g['compared'],delta=ctrl['audit:timing']['medians'],limit=ctrl['check:limits']['result']['median_ms'],prefixes=74,identical=65)

def arm50(key,tag):
    r=trial50(key+'-'+tag)
    assert r['pin']==profile(tag)['sha256'],(key,tag)
    return r
def histories50(tag):
    result=arm50('history',tag)['results'];stats={}
    for name,n in (('integrated',703),('history',578)):
        ref=tested49(name+'-source')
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
        x=arm50(name,tag)
        ref=trial49(name+'-AC')
        if name=='routes':
            assert x['offset']==ref['offset']
            x=dict(x,offset=ref['offset'])
        assert dict(x,pin=pin)==ref,(tag,name)
        proofs[name]=digest(x)
    results=arm50('continuity',tag)['proofs']
    assert len(results)==9 and results==trial49('continuity-AC')['proofs']
    prior=arm50('old',tag)['proofs']
    baseline=trial49('old-AC')['proofs']
    assert prior==baseline and len(prior)==9
    rows=arm50('change-wording',tag)['rows']
    assert prior['wording']==dict(rows=825,digest=digest(rows)) and len(rows)==825
    matched=arm50('matched',tag)['proofs']
    assert {k:y['n'] for k,y in matched.items()}==dict(checkout=250,drift=102,groups=204,neutral=120,recover=510)
    for k,y in matched.items():
        prev=trial47(k+'-NHR')
        current=arm50(k,tag)
        for src in (prev,current):
            for r in src['rows'].values():
                if r.get('trace'):r['trace']=[[fn,val] for fn,line,val in r['trace']]
        assert dict(prev,pin=pin)==dict(current,pin=pin) and not y['different']
        assert y['digest']==digest(dict(current,pin=pin)) and y['reference']==digest(prev)
    x=arm50('fresh',tag)
    assert len(x['cases'])==570 and x['cases']==tested49('fresh-source')['cases'] and not x['changes']
    return dict(proofs=proofs,continuity=results,older=prior,matched=matched,fresh=570)
def screens50():
    cap=trial50('capacity')
    assert len(cap['arms'])==17 and cap['reference']==check50()
    ns=globals().copy()
    exec(block('VARIANTS','v50-plan').split('tags={}')[0],ns)
    for k,x in cap['arms'].items():
        src=ns['patch50'](k)
        compile(src,'agent.py','exec')
        assert v.c.info(src)==x and 0<=x['usable']==899999-x['bytes']
    first=trial50('first');life=trial50('timeline')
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

def examine50():
    totals={}
    def rows(name,k):
        return arm50(name,k)['rows']
    def differences(name,k):
        old=rows(name,'base');new=rows(name,k)
        assert old.keys()==new.keys()
        return {key:(a,new[key]) for key,a in old.items() if new[key]!=a}
    def check_questions(name,n,modes,count,scored):
        assert len(rows(name,'base'))==n
        change=differences(name,'F')
        assert len(change)==count and set(i.split('/')[-1] for i in change)==set(modes.split())
        assert sum(a['verdict']=='correct_order' for a,b in change.values())==scored
        for key,(a,b) in change.items():
            assert a['messages']==1 and b['messages']==0 and not b['received'] and not b['wire']
            assert a['prefix']==b['prefix'] and a['cart']==b['cart'] and a['groups']==b['groups']
            assert not b['bound'] and b['verdict']=='unfinished' and b['finish'] is None and b['step']<a['step']
        totals[name]=dict(observations=n,stopped=count,lost_credit=scored,identical=n-count)
    check_questions('extension',390,'delivery left omit padded service shipping small zero_before',120,120)
    check_questions('study49',1275,'other prefixed unclear',135,90)
    check_questions('claim',645,'unknown',15,15)
    check_questions('bounds',600,'half leading_zero',60,40)
    for name in ('invoice','step','forms','delivery','dialogue','undo'):
        assert not differences(name,'F'),name
        totals[name]=dict(identical=len(rows(name,'F')))
    assert not differences('extension','D') and not differences('claim','D')
    for name in ('extension','claim','bounds','forms','step'):
        assert rows(name,'F')==rows(name,'DF')
    for gen in range(46,50):
        key='study'+str(gen)
        assert rows(key,'base')==(tested49('independent49-source') if gen==49 else trial49(key+'-AC'))['rows']
        if gen<49:assert not differences(key,'F')
        assert not differences(key,'H') and rows(key,'DFH')==rows(key,'DF')
        d=differences(key,'D');f=differences(key,'F')
        assert not d.keys()&f.keys() and differences(key,'DF')==dict(d,**f)
        assert len(d)==[60,45,15,45][gen-46]
        totals[key+'-delivery']=dict(diff=len(d),scored=sum(a['verdict']=='correct_order' for a,b in d.values()))
    first='cached clock_null missing null_replay numeric replay string text_replay'.split()
    nested=['nested','pair','wrapped']
    for k,modes in dict(S='clock_null missing string'.split(),D=first,E=first+['direct'],DF=first,N=nested,DN=first+nested,DNF=first+nested).items():
        diff=differences('delivery',k)
        assert Counter(i.split('/')[-1] for i in diff)==dict.fromkeys(modes,15)
        for key,(a,b) in diff.items():
            assert a['messages']==b['messages']==1 and a['received']==b['received'] and a['prefix']==b['prefix']
            assert a['finish']=='order' and not b['finish'] and not b['bound']
        totals['delivery-'+k]=dict(removed=len(diff),missing_approval=sum(a['verdict']=='approval_missing' for a,b in diff.values()))
    for k in ('base','S','D','F','DF'):
        entries=rows('cache',k)
        assert len(entries)==45
        for key,r in entries.items():
            z=r['episode'];event=key.split('/')[-1]
            if event=='identical':
                y=entries[key.rsplit('/',1)[0]+'/unverified']['audit']
                assert y==dict(r['audit'],approved=False) and r['audit']['approved']
            verdict='unfinished' if k in ('D','DF') and event!='new' else 'approval_missing' if event=='unverified' else 'correct_order'
            assert z['messages']==1 and z['verdict']==verdict
        totals['cache-'+k]=Counter(r['episode']['verdict'] for r in entries.values())
    assert not differences('cache','F')
    bought={'before','clean','earlier','duplicate'}
    for k in ('H','T','DFH'):
        x=rows('undo',k)
        assert len(x)==360 and all(not r['faults'] and r['messages']==0 for r in x.values())
        cases=bought|({'boolean','extra','missing_qty','partial','wrong_id'} if k=='T' else set())
        assert Counter(i.split('/')[-1] for i,r in x.items() if r['verdict']=='correct_order')==dict.fromkeys(cases,15)
        assert Counter(i.split('/')[-1] for i,r in x.items() if r['verdict']=='unfinished')==dict(hold=15,missing_step=15)
        before=rows('undo','base')
        assert all(r['prefix']==before[i]['prefix'] and r['entry']==before[i]['entry'] for i,r in x.items())
        extra=sum(r['steps']-before[i]['steps'] for i,r in x.items())
        assert extra==75+15*len(cases)
        totals['undo-'+k]=dict(recovered=15*len(cases),extra=extra,new_open=15)
    rescued={'t-43992b3f1a','t-d2e51af3c6'}
    for k in ('F','DF','H','G','V','T','DH','DFH'):
        g=rows('grant',k)
        assert len(g)==31
        hits={i for i,r in g.items() if r['outcome']!=rows('grant','base')[i]['outcome']}
        assert hits==(set() if k in ('G','F','DF') else rescued)
        assert all(g[i]['result']=='correct_order' for i in hits)
        stamp=g['t-b339184541']
        assert stamp['entry']['stamp'] and stamp['stop']==dict(G=12785,V=12804).get(k,12721)
    for k in ('H','DFH'):
        for name,run in arm50('history',k)['results'].items():
            hits={i:x[2] for i,x in run['rows'].items() if len(x)==3}
            assert {i.split('/')[0] for i in hits}==rescued
            assert len(hits)==(4 if name=='integrated' else 2)
            for i,z in hits.items():
                prev=tested49(name+'-source')['rows'][i]['candidate']
                assert prev['verdict']=='false_decline' and z['verdict']=='correct_order' and not z['faults']
                assert z['steps']-prev['steps']==(1 if i.startswith('t-43992') else 2) and z['messages']==prev['messages']
            totals[k+'-'+name]=run['stats']

    for name in ('extension','claim','bounds','study46','study47','study48','study49'):
        left=differences(name,'L');right=differences(name,'P')
        assert not left.keys() & right.keys()
        assert dict(left,**right)==differences(name,'F')
        greedy=differences(name,'J')
        totals['parts-'+name]=dict(rates=len(left),fees=len(right),broad=len(greedy))
    assert totals['parts-extension']==dict(rates=75,fees=45,broad=315)
    for k in ('zero','zeroes','plain','past','negative','titled','discount','waive'):
        ok=[x for i,x in differences('extension','J').items() if i.split('/')[-1]==k]
        assert len(ok)==15 and all(a['verdict']=='correct_order' and not b['messages'] for a,b in ok)
    rejected=arm50('adverse-deck','DF')
    observed,stops=rejected['records'],rejected['stops']
    assert not observed.keys()&stops.keys()
    assert set(observed)|set(stops)==set(wanted())-{'audit:index','audit:timing','check:limits'}
    assert len(observed)==173
    assert Counter(z['reason'] for z in stops.values())=={'receipt precondition':5,'different rows':6,'comparison assertion':4}
    for k,item in observed.items():
        assert item['file']=='DF' and item['job']==k and item['sha256']==rejected['pin']
        if 'rows' in item:assert item['digest']==trial49('jobs-AC')[k]['digest']
    totals['DF-stops']=stops

    for name in ('fresh-holds','fresh-coupled','matrix-extra-grants'):
        a=rows('delta-'+name,'F');b=rows('delta-'+name,'DF')
        assert set(a)==set(b) and digest(a)==trial49('jobs-AC')[name.replace('-',':',1)]['digest']
        different=[i for i in a if b[i]!=a[i]]
        assert len(different)=={'fresh-holds':6,'fresh-coupled':12,'matrix-extra-grants':4}[name]
        assert all('stale' in i and not b[i]['wrong'] and not a[i]['valid'] for i in different)
        totals[name]=dict(diff=len(different),wrong_removed=sum(a[i]['wrong'] for i in different))
    for name in ('old-price','old-review','review','wording'):
        a=trial49('change-wording-AC')['rows'] if name=='wording' else trial46(name+'-AEDF')['rows']
        b=rows('change-'+name,'DF')
        assert set(a)==set(b) and arm50('old','DF')['proofs'][name]==dict(rows=len(b),digest=digest(b))
        diff=[i for i in a if b[i]!=a[i]]
        assert len(diff)==15 and all('replay' in i and a[i]['verdict']=='correct_order' and b[i]['verdict']=='unfinished' for i in diff)
        totals['review-'+name]=len(diff)
    for name in ('fault','syntax'):
        a=rows(name,'F');b=rows(name,'DF')
        assert set(a)==set(b)
        diff=[i for i in a if b[i]!=a[i]]
        assert len(diff)==(54 if name=='fault' else 0)
        totals['DF-'+name]=len(diff)
    for name in ('matrix-physical-authorization','matrix-physical-duties','physical-notices'):
        a=rows('delta-'+name,'F');b=rows('delta-'+name,'DF')
        k=name.replace('-',':',1)
        assert set(a)==set(b) and digest(a)==trial49('jobs-AC')[k]['digest']
        different=[i for i in a if b[i]!=a[i]]
        assert digest(b)==totals['DF-stops'][k]['observed']
        auth=name.endswith('-authorization')
        assert len(different)==16 and all(not b[i]['wrong'] and not a[i]['valid'] for i in different)
        assert sum(a[i]['wrong'] for i in different)==(4 if auth else 16)
        assert sum(not b[i]['done'] for i in different)==(0 if auth else 9)
        totals[name]=dict(diff=16,wrong_removed=4 if auth else 16,open=0 if auth else 9)

    edits=trial50('edits')
    assert edits['pin']==pin and len(edits['rows'])==417
    assert sum(len(row['plus']) for row in edits['rows'].values())==678
    assert all(lookup[k+'/single']['candidate']['verdict']==r['verdict'] for k,r in edits['rows'].items())
    timeline=trial50('timeline')['rows']
    assert Counter(z['state'] for row in edits['rows'].values() for z in row['plus'])==dict(agrees=481,unknown=139,conflict=58)
    for k,r in edits['rows'].items():
        assert [(x['proposed'],x['state']) for x in r['plus']]==[(x['sku'],x['state']) for x in timeline[k]['events'] if x['verb']=='plus']
    totals['edits']={k:x for k,x in edits['stats'].items() if k.startswith('all/')}
    for k,ct in {'unproved':[102,70,13,76,5,18],'conflict':[33,23,3,25,3,5],'unknown':[73,51,10,55,2,13],'narrow':[25,16,3,17,3,5],'same':[4,0,4,0,0,4]}.items():
        data=totals['edits']['all/'+k]
        assert [data[j] for j in ('affected','swap','order','miss','open','lacks_proof')]==ct
    ordered={k:arm50('mix',k)['runs'] for k in ('base','DF','F')}
    assert ordered['base']==ordered['DF']==ordered['F']
    expected=digest(sorted([k,digest(x['candidate'])] for k,x in lookup.items()))
    for r in ordered['base'].values():
        assert r['sorted']==expected and r['totals']==dict(single=540,group=163)
    assert len(set(r['ordered'] for r in ordered['base'].values()))==2
    totals['mix']=ordered['base']
    return totals

def verify50():
    current=check50()
    assert v.c.git('be493ceb521bdc0c1a2564c6a4a9779b624ff8c4','agent.py')==v.c.git(build,'dist/agent.py')==base().encode()
    for version in (v.BASE,build):
        assert v.c.git(version,'agent.py')==v.c.git(version,'dist/agent.py')==base().encode()
    report=json.loads(v.c.git(v.BASE,'dist/gate-v49.json'))
    assert report['ok'] and report['artifact_sha256']==pin and report['compared']>=473
    assert tested49('gate')['compared']>=473 and tested49('gate')['ok'] and tested49('verified')['release']=='hold'
    evidence=trial50('anatomy'); assert evidence['pin']==pin and len(evidence['rows'])==132
    assert sum(evidence['counts'].values())==132
    for task,r in evidence['rows'].items():
        old=lookup[task+'/single']['candidate']
        assert r['actual']==digest(old) and r['verdict']==old['verdict'] and r['category']==labels[task]['category']
    assert evidence['counts']=={'empty/plan@12798':1,'empty/term@12706':6,'equal/new-order@12835':9,'equal/no-contact@12721':16,'equal/prior-edit@12783':2,'equal/transcript@12835':2,'prefix/prefix@None':6,'swap/contact@12721':2,'swap/coverage@12771':5,'swap/removal@12771':61,'swap/steps@12727':12,'unknown/field@12766':4,'unknown/term@12706':6}
    comparisons=screens50()
    research=examine50()
    histories={t:histories50(t) for t in ('F',)}
    assert histories50('D')==histories50('DF')==histories['F']
    exercises={tag:validate_paths(tag) for tag in ('F',)}
    decks={tag:compare_deck(tag) for tag in ('F',)}
    assert all(x['exact']==146 and not x['reviewed'] for x in decks.values())
    times=trial50('timing')
    for t in ('F',):
        assert len(times[t])==3
        for n,item in enumerate(times[t]):
            for k,raw in item.items():
                reference=trial50('controls-'+t)[k]
                if n==0:assert raw==reference
                assert raw['sha256']==reference['sha256']==profile(t)['sha256']
                if k=='audit:timing':
                    assert raw['digests']==reference['digests'] and raw['baseline']==pin and not raw['needs_review']
                else:
                    assert k=='check:limits' and raw['result']['results']==reference['result']['results'] and not raw['result']['needs_review']
            assert len(item)==2
    x=trial50('coverage')
    ns=globals().copy()
    exec(block('COVERAGE','v50-plan').split('data=coverage()')[0],ns)
    assert x==norm35(ns['coverage']())
    assert len(x['mixed'])==816 and len(x['rows'])==540 and sum(k.startswith('world/') for k in x['stats'])==18
    allrows=x['stats']['all']
    assert [allrows[k] for k in 'correct orders refusals miss open changed swap proved_swap zero_read zero_change'.split()]==[419,331,88,115,6,0,80,74,60,10]
    pns=dict(globals(),trial_dispatch=trial50('dispatch-F')['rows'],trial_labels=x['rows'])
    exec(block('PROGRESSION','v50-plan').split('trial_dispatch=')[0],pns)
    progress=trial50('progression')
    assert progress==norm35(pns['progression']())
    assert [(r['n'],r['proved'],r['first_outside'],r['later_outside']) for r in (progress['stats']['cause/swap/'+key] for key in ('agrees','unknown','conflict'))]==[(18,18,0,18),(42,36,36,7),(20,20,20,7)]
    assert sum(r['counts']['drop_events'] for r in progress['rows'].values())==38
    rank=trial50('rank')
    assert rank['pin']==pin and len(rank['rows'])==60
    assert rank['stats']['unmatched']==dict(n=9,different=9,correct=3,miss=6)
    assert rank['stats']['other']==dict(n=10,different=10,correct=4,miss=6)
    for task,r in rank['rows'].items():
        assert r['verdict']==x['rows'][task]['physical'] and x['rows'][task]['counts']['zero_read']
        assert r['lines']==1 and r['stock'] and r['asked']==[r['count']] and r['price']<=r['cost']
        assert r['changed']==bool(x['rows'][task]['counts']['zero_change'])
    assert x['comparison']=='DF' and x['trial']=='F' and all(z['correct']==z['comparison_correct'] and not z['comparison_changed'] for z in x['mixed'].values())
    assert Counter(z['recovered'] for z in x['mixed'].values())=={0:816}
    assert [allrows[k] for k in ('read_steps','extra_read','more_contacts','more_steps','lost')]==[710,305,23,1,0]
    assert v.c.git(v.BASE,'agent_v49.py')==archive.read_bytes()==base().encode()
    assert tested49('verified')['identity']['source']=='be493ceb521bdc0c1a2564c6a4a9779b624ff8c4'
    for name in ('agent.py','dist/agent.py'):
        assert v.c.git(v.BASE,name)==base().encode()
    rejected=arm50('adverse-deck','DF')
    g=trial50('scan-DF');o=trial50('origin-DF')
    assert g['ok'] and g['disposable'] and g['artifact_sha256']==o['sha256']==rejected['pin']
    assert g['compared']>=473 and o['static_checks_pass'] and not o['team']['unique_unexplained_matches']
    delta=trial50('peer-change')
    assert delta['before']==v.BASE and delta['after']=='af67b91af98be5f06d34d87064b3c60e9589ebb2'
    assert set(delta['checks'])=={'fork_2'} and delta['limit']==0.98
    for line,versions in delta['checks'].items():
        assert set(versions)=={delta['before'],delta['after']}
        for rev,peer in versions.items():
            raw=subprocess.check_output(['git','show',rev+':forks/'+line+'/dist/agent.py'])
            assert hashlib.sha256(raw).hexdigest()==peer['peer'] and set(peer['pairs'])=={'base','F','DF'}
            assert all(max(r['structure'],r['prompt'])<=delta['limit'] for r in peer['pairs'].values())
    hashes={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((work/'out').glob('*.json')) if f.stem!='verified'}
    assert profile('F')==dict(bytes=899375,usable=624,sha256='dd41ddcf1c337be03a408489e02f98d976d9fdd1544e735e1d36794aa3c6cd10')
    return dict(control=current,selected='F',candidate=profile('F'),fallback='v49',deferred='DF',comparisons=comparisons,checks=exercises,panels=decks,worlds=18,triples=816,history=histories,diagnostic_recovery=allrows,adverse=research,exits=evidence['counts'],evidence=hashes,paid=False,submitted=False,release='hold')
lookup=tested49('integrated-source')['rows']
labels=trial49('coverage')['rows']
if '--write' not in sys.argv:
    data=norm35(verify50())
    assert data==trial50('verified')
    print(data['control'],data['selected'],data['candidate'],data['release'])
VERIFY
```

## Construct isolated alternatives

```bash
measure50 <<'VARIANTS'
import ast
def tree(src):
    return hashlib.sha256(ast.dump(ast.parse(src),include_attributes=False).encode()).hexdigest()
@cache
def patch50(tag):
    src=base()
    if tag=='base':return src
    if 'D' in tag or 'E' in tag or 'S' in tag:
        pos="bound is None or not data.get('error')"
        guard="type(data.get('step')) is int and data.get('replayed',False) is False and "
        if 'E' in tag:guard=guard.replace("'replayed',False","'replayed'")
        if 'S' in tag:guard=guard.split(" and ")[0]+" and "
        src=v.swap(src,pos,"bound is None or "+guard+"not data.get('error')")
    if 'N' in tag:
        pos="bound is None or "
        guard="not (isinstance((obj:=data.get('observation')),dict) and any(isinstance(obj.get(k),(dict,list)) for k in ('reply','value','response','answer'))) and "
        src=v.swap(src,pos,pos+guard)
    if 'F' in tag or tag=='L':
        src=v.swap(src,r"(?:[1-9]\d*(?:\.\d+)?|0\.(?=\d*[1-9])\d+)",r"(?:0*[1-9]\d*(?:\.\d+)?|0*\.(?=\d*[1-9])\d+)")
    if 'F' in tag or tag=='P':
        src=v.swap(src,"|a handling surcharge)",r"|a (?:handling|delivery|service|shipping) surcharge)")
    if tag=='J':
        point="      for m in re.finditer(r'\\b(?:(?:basket|cart|order)"
        src=v.swap(src,point,"      if re.search(r'%|percent|surcharge',text,re.I):return False\n"+point)
    if 'H' in tag or 'T' in tag or 'V' in tag:
        old="        if (type(n)!=int or i not in chosen or i in held or args!={'article':i,'count_needed':n,'verb_type':'plus'}"
        new="""        if (not approval and not self.consent and i in held and type(n)==int and n==held[i]
        and args=={'article':i,'count_needed':n,'verb_type':'discard'} and obs=={'id':i,'qty':0} and type(obs['qty'])==int):
          del held[i]
          continue
        if (type(n)!=int or n<1 or i not in known or (approval or self.consent) and i not in chosen or i in held or args!={'article':i,'count_needed':n,'verb_type':'plus'}"""
        if 'T' in tag:new=new.replace(" and type(n)==int and n==held[i]","").replace(" and obs=={'id':i,'qty':0} and type(obs['qty'])==int","")
        if 'V' in tag:new=new.replace('not approval and not self.consent and ','').replace('(approval or self.consent) and i not in chosen or ','')
        src=v.swap(src,old,new)
    if 'G' in tag or 'V' in tag:
        point="    if limits and self.msg_used+int(self.approval_due())>min(map(int,limits)):return"
        src=v.swap(src,point,"    bound=self.consent==self.order_key() and not self.gate_due('order')\n"+point.replace("if limits","if not bound and limits"))
        src=v.swap(src,"or approval and(not ask or self.msg_used","or approval and not bound and(not ask or self.msg_used")
        src=v.swap(src,"    if not self.rescue_room(reserve):return\n    learned=","    if not self.rescue_room(3 if bound else reserve):return\n    learned=")
        src=v.swap(src,"        if (learned and not approval", "        if bound and self.order_question(args.get('note_text','')):continue\n        if (learned and not approval")
        src=v.swap(src,"    if self.rescue_room(reserve) and all(same(i)","    if self.rescue_room(3 if bound else reserve) and all(same(i)")
        src=v.swap(src,"      return chosen,total,approval","      return chosen,total,approval and not bound")
    return src
tags={}
for tag in 'D S E N F DN DF DNF H T DH DFH G V L P J'.split():
    code=patch50(tag)
    compile(code,'agent.py','exec')
    tags[tag]=v.c.info(code)
    print(tag,tags[tag]['bytes'],flush=True)
    file=v.LAB/(tag+'.py')
    if file.exists():assert file.read_text()==code
    else:file.write_text(code)
keep('capacity',dict(reference=check50(),arms=tags))
VARIANTS
```

## Trace choices and edits

```bash
measure50 <<'ANATOMY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial50('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('HISTORY','v41-plan').split('tag=sys.argv[1]')[0],ns)
a=sample('base')
seen=tested49('integrated-source')['rows']
prior=trial41('coverage')['rows'];changes=trial49('coverage')['rows']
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

measure50 <<'FIRST'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial50('capacity')['arms'][tag]['sha256'])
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
history=tested49('integrated-source')['rows']
labels=trial49('coverage')['rows']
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

measure50 <<'TIMELINE'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial50('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

a=sample('base')
shots=trial43('early')['rows']
history=tested49('integrated-source')['rows']
labels=trial49('coverage')['rows']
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

measure50 <<'EDITS'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial50('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

runner=block('HISTORY','v41-plan').split("tag=sys.argv[1]")[0]
point="            if name==q.ask_tool:q.gate_stage='order'"
runner=v.swap(runner,point,"            if name==q.cart_tool:watch(q,w,t['args'],j)\n"+point)
a=sample('base')
timelines=trial50('timeline')['rows']
ordinary=tested49('integrated-source')['rows']
labels=trial50('first')['rows']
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

## Vary charge language and approval evidence

```bash
measure50 base D DF F DNF L P J <<'EXTENSION'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial50('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('FRESH','v49-build').split('def independent49')[0],ns)
one=ns['inputs49']()
clauses={'omit':'Add .175% tax.','small':'Add .00001 percent tax.','padded':'Add 001.3 % tax.','left':'Add 008% tax.','zero':'Add .000% tax.','zeroes':'Add 00.00 percent tax.','plain':'Add 0% tax.','delivery':'Add a delivery surcharge.','service':'Add a service surcharge.','shipping':'Add a shipping surcharge.','free':'Delivery is free.','negative':'Do not add a delivery surcharge.','titled':'A product named “Add a shipping surcharge.” is excluded.','past':'Earlier they said add .125% tax.','extra':'Add a service surcharge. It is included.','waive':'The service surcharge is waived.','discount':'Discount of .50% applies.','paid_equal':'Shipping costs 37 US cents.','paid_wrong':'Shipping costs 38 US cents.','paid_add':'Add 0.05% tax.','paid_small':'Handling costs 3 US cents.','comma':'Add 0,7% tax.','zero_before':'Add 00.0003 percent tax.','malformed':'Add ...3% tax.','other':'Add a remote area surcharge.','integer':'Add 4 percent tax.'}
for tag in sys.argv[1:]:
    a=sample(tag)
    rows={};stats=defaultdict(Counter)
    for n,mode,name in itertools.product((1,3,2),['single','translated','partial','group','full'],clauses):
        def text(b):return f'The basket totals {b:,}.00 US cents. {clauses[name]} May I proceed?'
        r=one(a,n,mode,name if name.startswith('paid_') else 'normal',text)
        rows[f'{n}/{mode}/{name}']=r
        stats[name].update(n=1,ordered=r['finish']=='order',sends=r['messages'])
    keep('extension-'+tag,dict(rows=rows,stats=stats,pin=a.source_digest))
    print(tag,len(rows),{k:r['sends'] for k,r in stats.items() if not r['sends']},flush=True)
EXTENSION

measure50 base D DF F N DN DNF S E <<'DELIVERY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial50('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('FRESH','v49-build').split('def independent49')[0],ns)
one=ns['inputs49']()
def receipt_test(a):
    rows={};totals=defaultdict(Counter)
    for n,mode in itertools.product((1,2,3),['single','translated','partial','group','full']):
        for name in 'ok direct confirmed clock_null string missing fresh_flag replay explicit_false numeric text_replay null_replay nested wrapped pair cached wrapped_negative refusal double cancel failed wrong_unit last_message first_contact receipt product'.split():
            def text(b):
                if name=='receipt':return f'The basket totals {b} US cents. May I email you the receipt?'
                if name=='product':return 'Which size do you prefer?'
                return f'The cart totals {b} US cents. May I place this order?'
            def inject(q,w,r):
                if name=='direct':r.pop('replayed',None)
                if name=='confirmed':r.update(ok=True,error=None,truncated=False)
                if name=='clock_null':r['step']=None
                if name=='string':r['step']=str(r['step'])
                if name=='missing':r.pop('step',None)
                if name=='fresh_flag':r.update(ok=True,replayed=False)
                if name=='replay':r['replayed']=True
                if name=='explicit_false':r['replayed']=False
                if name=='numeric':r['replayed']=0
                if name=='text_replay':r['replayed']='false'
                if name=='null_replay':r['replayed']=None
                if name=='cached':r.update(ok=True,replayed=True)
                if name=='nested':r['observation']={'value':{'answer':'Yes, I approve the order.'}}
                if name=='wrapped':r['observation']={'reply':{'response':'Yes, I approve the order.'}}
                if name=='wrapped_negative':r['observation']={'reply':{'value':'Please stop.'}};w.consent=False
                if name=='pair':r['observation']={'value':'Yes, I approve the order.','answer':{'value':'No.'}};w.consent=False
                if name=='refusal':r['observation']={'response':'No, do not place this order.'};w.consent=False
                if name=='double':r['observation']={'reply':'Yes, I approve the order.','answer':'No, do not place the order.'};w.consent=False
                if name=='cancel':r['observation']={'reply':'Cancel this order.'};r['replayed']=True;w.consent=False
                if name=='failed':r.update(ok=False)
                if name=='wrong_unit':q.money='EUR'
            r=one(a,n,mode,'last' if name=='last_message' else 'normal',text,inject)
            rows[f'{n}/{mode}/{name}']=r
            totals[name].update(n=1,sends=r['messages'],bound=r['bound'],orders=r['finish']=='order',ok=r['verdict']=='correct_order')
    return dict(rows=rows,stats=totals,pin=a.source_digest)
for tag in sys.argv[1:]:
    r=receipt_test(sample(tag))
    keep('delivery-'+tag,r)
    print(tag,len(r['rows']),{k:v['orders'] for k,v in r['stats'].items() if v['orders']},flush=True)
DELIVERY

measure50 base DF D S F <<'CACHE'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial50('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

import copy,textwrap
from types import SimpleNamespace
path=Path('tests/r20_replica_world.py')
fragment=path.read_text().split('    def respond(self, envelope):\n',1)[1].split('        assert not self.finished',1)[0]
assert 'a reused step must carry the identical action' in fragment and '"replayed": True' in fragment
exec('def duplicate(self,envelope):\n'+textwrap.indent(textwrap.dedent(fragment),'    '))
ns=globals().copy()
exec(block('FRESH','v49-build').split('def independent49')[0].replace('return raw\n','return v.swap(raw,"if reply:reply(q,w,r)","if reply:reply(q,w,r,body)")\n'),ns)
one=ns['inputs49']()
for tag in sys.argv[1:]:
    a=sample(tag)
    rows={}
    for n,mode in itertools.product((1,2,3),'single translated partial group full'.split()):
        for event in ('identical','unverified','new'):
            audit=[]
            def inject(q,w,r,body):
                assert w.consent and r['step']==body['step']
                original=copy.deepcopy(r)
                server=SimpleNamespace(envelopes=[None]*(r['step']-1)+[copy.deepcopy(body)],results=[None]*(r['step']-1)+[original])
                mismatched=dict(body,action=dict(body['action'],args={}))
                try:duplicate(server,mismatched)
                except AssertionError:pass
                else:raise AssertionError('unmatched action')
                if event=='identical':r.update(duplicate(server,copy.deepcopy(body)))
                if event=='unverified':r.update(replayed=True);w.consent=False
                audit.append(dict(request=body,response=copy.deepcopy(r),approved=w.consent))
            x=one(a,n,mode,'normal',lambda b:f'The cart totals {b} US cents. May I place this order?',inject)
            assert len(audit)==1 and x['messages']==1
            rows[f'{n}/{mode}/{event}']=dict(episode=x,audit=audit[0])
    keep('cache-'+tag,dict(rows=rows,pin=a.source_digest,replica=digest(fragment)))
    print(tag,Counter((k.split('/')[-1],x['episode']['verdict']) for k,x in rows.items()),flush=True)
CACHE

measure50 base DF DNF H DFH D N F L P J <<'STUDY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial50('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

experiments=[]
for gen,fn in [(46,'inspect46'),(47,'scenarios'),(48,'independent48'),(49,'independent49')]:
    ns=globals().copy()
    exec(block('FRESH',f'v{gen}-build').split("label=sys.argv[1]")[0],ns)
    experiments.append((gen,ns[fn]))
for tag in sys.argv[1:]:
    a=sample(tag)
    for gen,execute in experiments:
        data=norm35(execute(a))
        prior=tested49('independent49-source') if gen==49 else trial49('study'+str(gen)+'-AC')
        assert len(data['rows'])==len(prior['rows'])
        if tag=='base':assert dict(data,pin=prior['pin'])==prior
        diff=Counter(k.split('/')[-1] for k,r in data['rows'].items() if r!=prior['rows'][k])
        keep('study'+str(gen)+'-'+tag,data)
        print(tag,gen,dict(diff),flush=True)
STUDY
```

## Check one product fact or amount at a time

```bash
measure50 base D F DF L P J <<'CLAIM'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial50('capacity')['arms'][tag]['sha256'])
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

measure50 base F DF L P J <<'BOUNDS'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial50('capacity')['arms'][tag]['sha256'])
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

measure50 base F DF <<'FORMS'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial50('capacity')['arms'][tag]['sha256'])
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

measure50 base F DF <<'INVOICE'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial50('capacity')['arms'][tag]['sha256'])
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

measure50 base DF F <<'DIALOGUE'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial50('capacity')['arms'][tag]['sha256'])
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

measure50 base F DF <<'STEP'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial50('capacity')['arms'][tag]['sha256'])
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

## Reconstruct earlier removals and terminal approvals

```bash
measure50 base H G V T DH DFH DF F <<'GRANT'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial50('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('HISTORY','v41-plan').split('tag=sys.argv[1]')[0],ns)
refs=tested49('integrated-source')['rows']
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
        old=refs[k+'/single']['candidate']
        if tag=='base':assert dict(current,trace=[])==old
        exit_at=next((x[1] for x in trace if x[0]=='rescue_plan'),None)
        rows[k]=dict(entry=snapshot,trace=trace,original=old['verdict'],outcome=dict(current,trace=[]),stop=exit_at,result=current['verdict'],category=targets[k]['category'])
        totals[str(exit_at)]+=1
    assert len(rows)==31
    keep('grant-'+tag,dict(rows=rows,stats=totals,pin=a.source_digest))
    print(tag,totals,[(k,r['stop'],r['result']) for k,r in rows.items() if r['entry']['stamp'] or r['category']=='equal/prior-edit'],flush=True)
GRANT

measure50 base H T DFH DF F <<'UNDO'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial50('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

def reserve(a):
    context=globals().copy()
    code=block('CHECKOUT','v47-plan').split('def verify_view')[0]
    code=code.replace("Insulated beverage flasks","Handles sold in pairs").replace("Clamping rings in 4 packs","Joint with sockets").replace("Optical cable by the metre","Ribbon sold by 10 cm")
    code=code.replace("[3,1,7]","[7,4,2]").replace("[1711,701,233]","[345,389,1182]")
    exec(code,context)
    records={};summary=defaultdict(Counter)
    for n,mode in itertools.product((1,2,3),['single','partial','translated','full','group']):
        for case in 'clean duplicate before earlier wrong_id boolean missing_qty partial extra unlisted old_id prior_view final_view missing_step stale_step later_price currency cheaper insufficient approval cancelled hold late_fee pre_ack'.split():
            auth=case=='approval'
            c,t=context['newcase'](n,auth,'better' if case=='cheaper' else 'clean')
            wanted={f'R{j}|9':x['qty'] for j,x in enumerate(c['lines'])}
            seen=[];entry={}
            def put(k,x,verb='plus'):return dict(name='put_quantity',args=dict(article=k,count_needed=x,verb_type=verb))
            view=dict(name='trolley_contents',args={})
            bad='R0|1'
            qty=c['lines'][0]['qty']
            initial=[put(bad,qty),view,put(bad,qty,'discard')]
            selected=[put(k,x) for k,x in reversed(list(wanted.items()))]
            prefix=initial+selected
            if case=='duplicate':prefix+=initial
            if case=='before':prefix=selected+initial
            if case=='earlier':prefix=[put(bad,qty),put(bad,qty,'discard')]+selected
            t[-1:-1]=prefix+[view]
            reads=[]
            for g in c['lines']:
                cat=g['category'];args=dict(free_search_for=cat);store=d.h.Shop(c)
                while (token:=store.search(args)['further']):
                    args=dict(free_search_for=cat,token_token=token)
                    reads.append(dict(name='find_goods',args=args))
                for r in c['products']:
                    if r['aisle_name']==cat and r['id'].endswith(('|1','|2')):
                        reads.append(dict(name='detail_product',args=dict(chosen_item_id=r['id'])))
            t[2*n:2*n]=reads
            def hook(q,w,b,rec,cut):
                act=b['action'];name=act['name']
                if name==q.cart_tool and act['args'].get('verb_type')=='discard':
                    ob=rec['observation']
                    if case=='wrong_id':ob['id']='invalid'
                    if case=='boolean':ob['qty']=False
                    if case=='missing_qty':ob.pop('qty',None)
                    if case=='partial':ob['qty']=1
                    if case=='extra':ob['pending']=True
                    if case=='old_id':rec['replayed']=True
                    if case=='pre_ack':rec['ok']=False
                if b['step']<=cut:
                    if case=='prior_view' and name==q.roles['cart_view'] and bad in w.cart:rec['observation']['grand_total_cost']+=1
                    return
                seen.append(name)
                if name==q.roles['cart_view']:
                    if case=='final_view':rec['observation']['grand_total_cost']+=1
                    if case=='missing_step':rec.pop('step',None)
                    if case=='stale_step':rec['replayed']=True
                    if case=='later_price':q.rows['R0|9']['price']+=2
                    if case=='currency':q.rows['R0|9']['currency']='AUD'
                    if case=='late_fee':q.charges=5
            def before(q,w):
                if case=='unlisted' and q.rescue_log:
                    q.rescue_log=copy.deepcopy(q.rescue_log)
                    for name,args,ob in q.rescue_log:
                        if name==q.cart_tool and args.get('verb_type')=='discard':args['article']='not-present'
                if case=='insufficient':q.max_steps=q.step+2
                if case=='cancelled':q.cancelled=True
                if case=='hold':q.hold_exit=True
                entry.update(cart=dict(w.cart),log=len(q.rescue_log or []),steps=q.step,msg=q.msg_used)
            r=context['execute'](a,c,t,mode,hook,before,True)
            assert not r['faults'] and r['match'] and r['cart']==wanted and r['messages']<=1,(case,n,mode,r)
            assert not any(x['args'].get('verb_type') for x in r['wire'])
            r.update(entry=entry,actions=seen)
            records[f'{n}/{mode}/{case}']=r
            summary[case].update(n=1,sends=r['messages'],ordered=r['stop']=='order',ok=r['verdict']=='correct_order',calls=len(seen),unfinished=r['verdict']=='unfinished')
    return dict(rows=records,pin=a.source_digest,stats=summary)
for tag in sys.argv[1:]:
    r=reserve(sample(tag))
    keep('undo-'+tag,r)
    print(tag,len(r['rows']),{k:[v['ordered'],v['unfinished']] for k,v in r['stats'].items() if v['ordered'] or v['unfinished']},flush=True)
UNDO
```

## Run history, dispatch and earlier controls

```bash
measure50 D <<'HISTORY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial50('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d


tag=sys.argv[1]
a=sample(tag)
res={}
for kind,op in [('integrated','HISTORY'),('history','DIRECT')]:
    ns=globals().copy()
    exec(block(op,'v41-plan').split('tag=sys.argv[1]')[0],ns)
    invoke=ns['execute']
    refs=tested49(kind+'-source')['rows']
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

measure50 H <<'HISTORY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial50('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d


tag=sys.argv[1]
a=sample(tag)
res={}
for kind,op in [('integrated','HISTORY'),('history','DIRECT')]:
    ns=globals().copy()
    exec(block(op,'v41-plan').split('tag=sys.argv[1]')[0],ns)
    invoke=ns['execute']
    refs=tested49(kind+'-source')['rows']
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

measure50 DFH <<'HISTORY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial50('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d


tag=sys.argv[1]
a=sample(tag)
res={}
for kind,op in [('integrated','HISTORY'),('history','DIRECT')]:
    ns=globals().copy()
    exec(block(op,'v41-plan').split('tag=sys.argv[1]')[0],ns)
    invoke=ns['execute']
    refs=tested49(kind+'-source')['rows']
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

for tag in DF F;do
measure50 "$tag" <<'HISTORY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial50('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d


tag=sys.argv[1]
a=sample(tag)
res={}
for kind,op in [('integrated','HISTORY'),('history','DIRECT')]:
    ns=globals().copy()
    exec(block(op,'v41-plan').split('tag=sys.argv[1]')[0],ns)
    invoke=ns['execute']
    refs=tested49(kind+'-source')['rows']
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

measure50 "$tag" <<'SHADOW'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial50('capacity')['arms'][tag]['sha256'])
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

measure50 "$tag" <<'PRIOR'
tag=sys.argv[1]
for job in ('FAULT','SYNTAX','BOUNDARY','NESTED','DISPATCH','INTERRUPT'):
    sys.argv[1:]=[tag]
    def silence(*a,**kw):pass
    def save_panel(k,data):
        r=norm35(data)
        assert r['pin']==trial50('capacity')['arms'][tag]['sha256']
        if k.startswith('permutations'):prior=trial49('permutations-AC')['rows']
        else:prior=trial49(k.replace('-'+tag,'-AC'))['rows']
        rows=r['rows']
        assert set(rows)==set(prior)
        diff=Counter(i.split('/')[-1] for i,x in rows.items() if x!=prior[i])
        print(k,len(rows),dict(diff),flush=True)
        keep(k,r)
    code=block(job,'v43-plan').replace("trial43('capacity')","trial50('capacity')")
    if job=='INTERRUPT':code=code.replace("trial43('dispatch-'+tag)","trial50('dispatch-'+tag)")
    if job=='NESTED':
        code=code.split('measurements=[]')[0]+"""
sets=[repeat(sys.argv[1]) for _ in range(3)]
assert all(r==sets[0] for r in sets)
keep('permutations-'+sys.argv[1],dict(pin=trial50('capacity')['arms'][sys.argv[1]]['sha256'],rows=sets[0],digests=[digest(r) for r in sets]))
"""
    exec(code,dict(globals(),keep=save_panel,print=silence))
PRIOR

measure50 "$tag" <<'ROUTED'
arm=sys.argv[1]
src=v.LAB/(arm+'.py')
assert v.c.info(src.read_text())==trial50('capacity')['arms'][arm]
proofs={};record={}
shift=src.read_text().split('  def rescue_plan(self):')[0].count('\n')-(v.c.FORK/'agent_v42.py').read_text().split('  def rescue_plan(self):')[0].count('\n')
def save_result(k,data):
    name=k.split('-')[0]
    prior=trial42(name+'-KUFG')
    assert data['pin']==trial50('capacity')['arms'][arm]['sha256']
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
    if name=='ROUTE' and folder=='v42-plan':return code.replace("trial42('capacity')","trial50('capacity')")
    return code
def quiet(*args,**kwargs):pass
for job in ('MIXED','INTENT','CHALLENGE','AMOUNTS','FORMATS','EXTRA','ALLOCATION','OWNERS','REORDERED'):
    sys.argv[1:]=[arm]
    exec(block(job,'v42-plan').replace("ref=trial42('challenge-'+tag)","ref=record['challenge']"),dict(globals(),block=loader,keep=save_result,print=quiet))
    print(job,len(proofs),flush=True)
assert len(proofs)==9
keep('routes-'+arm,dict(pin=trial50('capacity')['arms'][arm]['sha256'],proofs=proofs,offset=shift))
ROUTED

measure50 "$tag" <<'LIFETIME'
tag=sys.argv[1]
def load_prior(name,folder='v30-plan'):
    return block(name,folder).replace("trial44('capacity')","trial50('capacity')") if folder=='v44-plan' else block(name,folder)
for j,key,n in [('UNITS','numeric',180),('RETRY','retry',405),('RESUMPTION','reversion',120)]:
    src=load_prior(j,'v44-plan').replace("for tag in ('base','NC','NE','NZ'):","for tag in sys.argv[1:]:")
    sys.argv[1:]=[tag]
    def capture(k,data):
        old=trial49(key+'-AC')
        assert k==key+'-'+tag and len(data['rows'])==n and norm35(dict(data,pin=pin))==old,k
        keep(k,data)
        print(k,n,flush=True)
    exec(src,dict(globals(),block=load_prior,keep=capture))
LIFETIME

measure50 "$tag" <<'OLD'
arm=sys.argv[1]
def muted(*a,**kw):pass
def capture(k,data):
    name=k.rsplit('-',1)[0]
    prior=trial46(name+'-AEDF')
    new=norm35(data)
    assert new['pin']==trial50('capacity')['arms'][arm]['sha256']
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
    code=block(job,'v46-plan').replace("trial46('capacity')","trial50('capacity')")
    exec(code,dict(globals(),keep=capture,print=muted))
assert len(records)==9
keep('old-'+arm,dict(pin=trial50('capacity')['arms'][arm]['sha256'],proofs=records))
OLD

measure50 "$tag" <<'LATE'
arm=sys.argv[1]
src=v.LAB/(arm+'.py')
assert v.c.info(src.read_text())==trial50('capacity')['arms'][arm]
def actual(f):
    assert f==src
def write44(k,r):keep('later-'+arm,r)
ns=dict(globals(),files={arm:src},pin=trial50('capacity')['arms'][arm]['sha256'],archive=v.c.FORK/'agent_v43.py')
exec(block('LATER','v44-build'),ns)
LATE

measure50 "$tag" <<'CONTINUITY'
tag=sys.argv[1]
pin42=trial50('capacity')['arms'][tag]['sha256']
proofs={}
def validate(name,obj):
    assert obj['pin']==pin42
    ref=tested49(name+'-source')
    assert ref['pin']==pin
    assert dict(norm35(obj),pin=pin)==ref,(name,digest(obj),digest(ref))
    proofs[name]=dict(n=len(obj['rows']),digest=digest(obj['rows']))
def answer(k,data):
    name,lab=k.split('-')
    assert lab==tag
    validate(name,data)
def silent(*args,**kwargs):pass
for job in ('ADVERSE','UNITS','PRESSURE','LATE','DELIVERY','TRANSMIT','HOUSED'):
    program=block(job,'v41-plan' if job=='HOUSED' else 'v40-plan').replace("trial('capacity')","trial50('capacity')").replace("trial41('capacity')","trial50('capacity')")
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

measure50 "$tag" <<'ARCHIVE'
tag=sys.argv[1]
src=v.LAB/(tag+'.py')
code=block('RECEIPTS','v42-plan')
exec(code[:code.index("tag=sys.argv[1]")])
r=receipt_panel(src)
assert r['pin']==trial50('capacity')['arms'][tag]['sha256']
print(r['counts'])
keep('receipts-'+tag,r)
ARCHIVE

measure50 "$tag" <<'MATCHED'
tag=sys.argv[1]
proofs={}
def validate(k,data):
    name=k.split('-')[0]
    prior=trial47(name+'-NHR')
    measured=norm35(data)
    assert measured['pin']==trial50('capacity')['arms'][tag]['sha256']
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
    exec(block(key,'v47-plan').replace("trial47('capacity')","trial50('capacity')"),dict(globals(),keep=validate,print=silence))
keep('matched-'+tag,dict(pin=trial50('capacity')['arms'][tag]['sha256'],proofs=proofs))
MATCHED
done
```

## Restore the held-cart interruption controls

```bash
(
program=$(awk '/^## Restore the held-cart interruption controls/{found=1; next} found && /^```bash$/{readblock=1;next} readblock && /^```$/{exit} readblock{print}' forks/fork_4/analysis/v45-plan/replay.md)
test -n "$program"
printf '%s\n' "$program" | sed -e 's/v45-plan/v50-plan/g' -e "s/'AIKFJ','AIFJ','AIFG'/'DF','F'/g" -e 's/AIKFJ AIFJ AIFG/DF F/g' -e 's/v44-build/v49-build/g' | bash -e
)
```

## Compare alternatives across worlds

```bash
measure50 <<'RANK'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial50('capacity')['arms'][tag]['sha256'])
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
actual=tested49('integrated-source')['rows'];shots=trial43('early')['rows'];zero=trial50('shadow-F')['rows']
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

measure50 <<'COVERAGE'
def coverage():
    source=tested49('integrated-source')['rows']
    prior=trial49('coverage')['rows']
    shadow=trial43('early')['rows']
    result=trial50('dispatch-F')['rows']
    fallback=trial50('history-DF')['results']['integrated']['rows']
    data=trial50('history-F')['results']['integrated']['rows']
    trace=trial50('anatomy')['rows']
    aisles=trial50('shadow-F')['rows']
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
    assert len(mixed)==816 and len(worlds)==18 and set(mixed)==set(trial49('coverage')['mixed'])
    return dict(rows=rows,stats=groups,mixed=mixed,comparison='DF',trial='F',first_edit='forced diagnostic only')
data=coverage()
keep('coverage',data)
for k in ('all','cause/swap','verdict/correct_order'):print(k,dict(data['stats'][k]))
print({axis:[min(v[axis] for v in data['mixed'].values()),max(v[axis] for v in data['mixed'].values())] for axis in ('correct','swap','proved_swap','early','trial_correct','recovered')})
COVERAGE

measure50 <<'PROGRESSION'
def progression():
    first=trial50('first')['rows']
    pace=trial50('timeline')['rows']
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
trial_dispatch=trial50('dispatch-F')['rows']
trial_labels=trial50('coverage')['rows']
lookup=tested49('integrated-source')['rows']
new=progression()
keep('progression',new)
for key in ('agrees','unknown','conflict'):print(key,dict(new['stats']['cause/swap/'+key]))
PROGRESSION

measure50 base DF F <<'MIX'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial50('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('HISTORY','v41-plan').split('tag=sys.argv[1]')[0],ns)
invoke=ns['execute']
ref=tested49('integrated-source')['rows']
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

## Reproduce changed approval decisions

```bash
joblist=$(measure50 <<'JOBS'
arm='DF'
files={arm:v.LAB/(arm+'.py')}
pin=trial50('capacity')['arms'][arm]['sha256']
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
pin=trial50('capacity')['arms'][arm]['sha256']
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
prior_arm='AC'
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
        '23f3b9471e2357ee55240482690292803001619aed7e08e0afdc5c44a4279ebd':v.PIN,v.PIN:new['sha256'],'v48':'v49'}.get(r,r)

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
    exec(compile(program,'<v49-replay>','exec'),ns)
group,job=kind.split(':')
key=kind.replace(':','-')
if key in given('retained'):
    sys.argv[1:]=[kind,arm]
    reader=block('READER','v35-plan')
    program=reader.split('if digest(after)!=expected:')[0]+"""
summary['after']=after
save(key,summary)
"""
    runme(program)
    found=next(iter(captured.values()))
    expected=trial49('jobs-AC')[kind]
    if found['digest']!=expected['digest']:assert arm=='DF'
    keep('delta-'+key+'-'+arm,dict(rows=found['after'],pin=pin))
    if arm=='DF':
        assert digest(found['after'])!=expected['digest']
        sys.exit(0)
    assert found['n']==expected['rows'] and found['sha256']==pin and found['digest']==expected['digest'],kind
    if False:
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
    runme(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v49')").replace("extra='revised_fields","extra='approved_scope verify_receipt exact_aisles rescue_log rejected_variant revised_fields").replace("methods='amend","methods='approval_scope send_allowed check_duties rescue_scoped basket_owners recall_products rescue_room rescue_receipt rescue_plan rescue_restore rescue_checkout rescue_empty grouped_reply same_variant switched_variant amend"))
    assert list(captured)==['final-'+key],captured.keys()
    found=captured['final-'+key]
    if kind=='audit:coverage':
        assert (root/kind/'witness').is_file()
        hits['worker']=1
    if kind=='check:static':
        assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
    else:
        expected=substitute42(trial49('controls-AC')[kind],arm)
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
run_physical50() {
  local label="$1" job="$2" log="/tmp/oro-f4-v1/v50-plan/probe-$1-$2.log"
  measure50 "$label" "$job" <<<"$loader" > "$log" 2>&1 || { echo "failed $label $job"; tail -8 "$log"; return 1; }
}
export -f measure50 run_physical50
export common loader


for tag in DF F;do for kind in fresh:holds fresh:coupled matrix:extra-grants matrix:physical-authorization matrix:physical-duties physical:notices;do run_physical50 "$tag" "$kind";done;done
```

## Check the retained families and record adverse results

```bash
joblist=$(measure50 <<'JOBS'
arm='DF'
files={arm:v.LAB/(arm+'.py')}
pin=trial50('capacity')['arms'][arm]['sha256']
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
pin=trial50('capacity')['arms'][arm]['sha256']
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
prior_arm='AC'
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
        '23f3b9471e2357ee55240482690292803001619aed7e08e0afdc5c44a4279ebd':v.PIN,v.PIN:new['sha256'],'v48':'v49'}.get(r,r)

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
    exec(compile(program,'<v49-replay>','exec'),ns)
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
    expected=trial49('jobs-AC')[kind]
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
    runme(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v49')").replace("extra='revised_fields","extra='approved_scope verify_receipt exact_aisles rescue_log rejected_variant revised_fields").replace("methods='amend","methods='approval_scope send_allowed check_duties rescue_scoped basket_owners recall_products rescue_room rescue_receipt rescue_plan rescue_restore rescue_checkout rescue_empty grouped_reply same_variant switched_variant amend"))
    assert list(captured)==['final-'+key],captured.keys()
    found=captured['final-'+key]
    if kind=='audit:coverage':
        assert (root/kind/'witness').is_file()
        hits['worker']=1
    if kind=='check:static':
        assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
    else:
        expected=substitute42(trial49('controls-AC')[kind],arm)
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
run_physical50() {
  local label="$1" job="$2" log="/tmp/oro-f4-v1/v50-plan/$1-$2.log"
  measure50 "$label" "$job" <<<"$loader" > "$log" 2>&1 || { echo "failed $label $job"; tail -8 "$log"; return 1; }
}
export -f measure50 run_physical50
export common loader


for label in F DF;do
    printf '%s\n' "$joblist" |grep -Ev '^(audit:index|audit:timing|check:limits)$' |xargs -P 4 -n1 bash -c 'run_physical50 "$0" "$1"' "$label" || test "$label" = DF
done
measure50 <<'ADVERSE'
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
result={};failures={}
for k in wanted():
    if k in ('audit:index','audit:timing','check:limits'):continue
    tag='DF'
    target=v.LAB/tag/k
    if (target/'observed.json').is_file():
        row=read(tag,k,'observed')
        assert row['file']==tag and row['job']==k and row['sha256']==trial50('capacity')['arms'][tag]['sha256']
        result[k]=row
        continue
    error=(v.LAB/('DF-'+k+'.log')).read_text()
    assert 'AssertionError' in error,k
    reason='receipt precondition' if 'checkout20.py' in error else 'comparison assertion'
    evidence={}
    if (target/'discrepancy.json').exists():
        data=read(tag,k,'discrepancy')
        previous=trial49('jobs-AC')[k]
        assert digest(data['after'])==data['digest']!=previous['digest']
        evidence=dict(observed=data['digest'],reference=previous['digest'],rows=data['n'])
        reason='different rows'
    failures[k]=dict(reason=reason,**evidence)
assert len(result)+len(failures)==188 and failures
keep('adverse-deck-DF',dict(pin=trial50('capacity')['arms']['DF']['sha256'],records=result,stops=failures))
print(len(result),len(failures),Counter(x['reason'] for x in failures.values()))
ADVERSE
for job in audit:index audit:timing check:limits;do run_physical50 F "$job";done
(
check_loader=$(printf '%s\n' "$loader" | sed "s@^root=v.LAB/label@root=v.LAB/('timing'+__import__('os').environ['TIMES50'])/label@")
for run in 2 3;do
    export TIMES50=$run
    order="F"
    if test "$run" -eq 3;then order="F";fi
    for label in $order;do
        for job in audit:timing check:limits;do
            measure50 "$label" "$job" <<<"$check_loader"
        done
    done
done
)

measure50 <<'COLLECT'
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
        assert r['file']==tag and r['job']==k and r['sha256']==trial50('capacity')['arms'][tag]['sha256']
        if (v.LAB/tag/k/'evidence.json').exists():
            proof[k]=read(tag,k,'evidence')
            assert digest(proof[k])==r['digest']
    keep('jobs-'+tag,rows)
    keep('controls-'+tag,proof)
    print(tag,len(rows),len(proof))

for tag in ('F',):gather(tag,wanted())
COLLECT
measure50 <<'RESOURCES'
stats={}
for tag in ('F',):
    tests=[]
    for n in (1,2,3):
        data={}
        for job in ('audit:timing','check:limits'):
            old=trial50('controls-'+tag)[job]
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
for tag in DF F;do
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v50-plan/$tag.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-$tag.json"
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
pin='48425e45f86368336b87c63d1a5fde73f4db041f1f1529991c8fe08bb7e13dc6'
assert all(hashlib.sha256(x.read_bytes()).hexdigest()==pin for x in working)
peers=set((builder.ROOT/'winners').rglob('agent.py'))
peers.update(builder.ROOT/r['artifact'] for r in prior.read(builder.SIX)['candidates'])
for line in builder.LINES:
    if line!='fork_4':
        folder=builder.ROOT/'forks'/line
        peers.update(folder.glob('agent_v*.py'))
        peers.add(folder/'dist/agent.py')
with ProcessPoolExecutor(max_workers=12) as pool:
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
        src=Path('/tmp/oro-f4-v1/v50-plan')/(arm+'.py')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==trial
        assert all(f.read_bytes()==(root.parent/'agent_v49.py').read_bytes() for f in working)
        with tempfile.TemporaryDirectory(dir=root/'v50-plan',prefix='current-scan-') as tmp:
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
            (root/'v50-plan/out'/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)
python3 -IB -c "$program" <<'PEERS'
F dd41ddcf1c337be03a408489e02f98d976d9fdd1544e735e1d36794aa3c6cd10
DF d7b169f0d5203307f664a810cfe4307065d065d5ab8edb1d863f9930443601bc
done
PEERS
```

## Seal the verified record

```bash
measure50 <<'DRIFTPEER'
sys.path.insert(0,str(v.c.FORK.parent/'fork_1'))
import build_fork as builder
import tempfile
files={'base':archive,**{tag:v.LAB/(tag+'.py') for tag in ('F','DF')}}
assert all(hashlib.sha256(s.read_bytes()).hexdigest()==(pin if t=='base' else trial50('capacity')['arms'][t]['sha256']) for t,s in files.items())
programs={t:builder.features(s) for t,s in files.items()}
other='af67b91af98be5f06d34d87064b3c60e9589ebb2'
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
        assert read(other,line,'dist/agent.py')!=read(v.BASE,line,'dist/agent.py')
        checks[line]={}
        for commit in (v.BASE,other):
            payload=read(commit,line,'dist/agent.py')
            path.write_bytes(payload)
            fp=builder.features(path)
            checks[line][commit]=dict(peer=hashlib.sha256(payload).hexdigest(),pairs={k:pair(f,fp) for k,f in programs.items()})
print(checks)
keep('peer-change',dict(before=v.BASE,after=other,checks=checks,limit=builder.SIMILARITY_CEILING))
DRIFTPEER

measure50 <<'SEAL'
sys.argv[1:]=['--write']
exec(block('VERIFY','v50-plan'))
data=verify50()
keep('verified',data)
print(data['selected'],data['candidate'],data['panels'])
SEAL
```

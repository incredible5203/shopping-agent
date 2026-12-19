# fork_4 v42 disposable comparisons

From private/oro, run the first two blocks in one Bash process to verify the stored evidence against [frozen v41](../../agent_v41.json). To regenerate, use an isolated checkout with this study, the historical inputs and a fresh temporary directory. Run the first block and blocks three onward in order. The physical build and archive remain untouched. Recomputed timing and peer counts can vary. Preserve current records when comparing runs.
## Frozen reference and measurement helpers

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v42-plan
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
v.BASE='8221162f2a017f49015ab990b2676618d3211172'
v.PIN='c5e4652feb69a7b55fb4fada896be8bf7b153e6bb9f2ab02360ddf039dc3671a'
v.LAB=Path('/tmp/oro-f4-v1/v42-plan')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v42-plan'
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
    raw=v.c.git(v.BASE,'agent_v41.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v41.py',))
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
b=p.parent/'v41-build'
build='26adf6ab5a26817e8d2fe07e8c7af701dbf205c5'
def write39(k,x,folder=b/'out'):
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v39-build')
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}

pin=v.PIN
archive=v.c.FORK/'agent_v41.py'
def check42():
    src=base().encode()
    assert v.c.git(build,'agent.py')==v.c.git(build,'dist/agent.py')==src
    assert tested41('verified')['identity']['sha256']==pin and len(src)==899952
    for name in ('agent_v41.json','dist/gate-v41.json'):
        raw=v.c.git(v.BASE,name)
        assert raw==(v.c.FORK/name).read_bytes()
    assert json.loads(archive.with_suffix('.json').read_bytes())['build_commit']==build
    assert v.c.git(build,'analysis/v41-build/out/verified.json')==(b/'out/verified.json').read_bytes()
    return dict(sha256=pin,freeze=v.BASE,build=build,bytes=len(src))
def trial(k):return out(k,'v40-plan')

def tested40(k):return out(k,'v40-build')
def trial41(k):return out(k,'v41-plan')

def tested41(k):return out(k,'v41-build')
def trial42(k):return json.loads((work/'out'/(k+'.json')).read_bytes())
COMMON
)
measure42() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
```

## Verify the manifest and the outcome of every changed control

```bash
measure42 <<'VERIFY'
def review_delta(data,tag,kind):
    old=given('retained')[kind.replace(':','-')]
    assert data['sha256']==trial42('capacity')['arms'][tag]['sha256']
    assert data['expected']==digest(data['before'])==old['digest']
    assert data['digest']==digest(data['after'])!=data['expected']
    assert len(data['before'])==len(data['after'])==old['n']==data['n']
    assert data['before'].keys()==data['after'].keys()
    changed={k for k,x in data['before'].items() if x!=data['after'][k]}
    if tag in ('KU','KUFG'):
        assert kind in ('follow:quotes','independent:quotes','planned:two','planned:known')
        follow=kind!='independent:quotes'
        assert len(changed)==(6 if kind=='planned:known' else 12 if follow else 2)
        assert changed=={k for k in data['before'] if k.endswith('/fits/amount' if kind=='planned:known' else '/amount' if follow else '/price/False')}
        for key in changed:
            x,y=data['before'][key],data['after'][key]
            text='Do you approve this basket of 2 units for a total of 39 US cents?' if follow else 'Do you approve this basket for a total of 18 US cents?'
            assert x['wire']==[dict(name='contact_customer',args={'note_text':text})]
            assert x['calls']==2 and x['messages']==1 and x['verdict']=='unfinished' and not x['valid'] and not x['order'] and not x['wrong']
            assert dict(x,calls=1,messages=0,wire=[])==y
    else:
        assert tag in ('KQRSLM','KQRSLMZ','KQRSLMZT')
        assert len(changed)=={'independent:chain':42,'test:fresh-confirmation':60}[kind]
        for key in changed:
            x,y=data['before'][key],data['after'][key]
            assert dict(x,confirmation=y['confirmation'])==y
    return len(changed)
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
prior_arm='KLHSV'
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
        '3a45c5372969d839c2e99d72e7bcb1b667b8d5f5ba303e525c3a49fe45ece284':v.PIN,v.PIN:new['sha256'],'v40':'v41'}.get(r,r)

def variant(code):
    if code=='base':return base()
    raise ValueError(code)
@cache
def profile(label):
    return v.c.info(base()) if label=='base' else trial42('capacity')['arms'][label]
def compare_deck(tag):
    rows=trial42('jobs-'+tag);ctrl=trial42('controls-'+tag)
    pin=profile(tag)['sha256']
    assert sorted(rows)==wanted() and len(ctrl)==45
    previous=tested41('controls-source')
    total=0
    for kind,x in rows.items():
        assert x['job']==kind and x['file']==tag and x['sha256']==pin and any(x['hits'].values())
        if kind not in ctrl:
            old=given('retained')[kind.replace(':','-')]
            if 'reviewed' in x:
                record=trial42('deltas')[tag+'/'+kind]
                assert x['digest']==record['digest'] and x['reference']==old['digest'] and x['rows']==old['n']
                assert x['reviewed']==review_delta(record,tag,kind)
            else:assert (x['rows'],x['digest'])==(old['n'],old['digest'])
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
    orig=trial42('origin-'+tag)
    assert orig['sha256']==pin and orig['static_checks_pass'] and not orig['team']['unique_unexplained_matches']
    g=trial42('scan-'+tag)
    assert g['ok'] and g['disposable'] and g['compared']>=457 and g['artifact_sha256']==pin
    assert g['source_bytes']==g['artifact_bytes']==profile(tag)['bytes']<900000
    tape=trial42('receipts-'+tag)
    assert tape['pin']==pin and tape['episodes']==tested41('receipts-source')['episodes'] and tape['counts']==tested41('receipts-source')['counts']
    return dict(jobs=len(rows),observations=total,retained=146,exact=142,reviewed=32,inherited=34,controls=11,compared=g['compared'],delta=ctrl['audit:timing']['medians'],limit=ctrl['check:limits']['result']['median_ms'],prefixes=74,identical=65)
def prior_trials():
    earlier=trial42('discarded')
    changes=trial42('deltas')
    assert set(earlier)==set('KQRCSL KQRSLM KQRSLMZ KQRSLMZT'.split())
    matched=set()
    for tag,obj in earlier.items():
        pin=profile(tag)['sha256']
        assert len(obj['rows'])==180 and len(obj['evidence'])==34
        origin=trial42('origin-'+tag)
        assert origin['static_checks_pass'] and origin['sha256']==pin and not origin['team']['unique_unexplained_matches']
        for k,r in obj['rows'].items():
            assert r['job']==k and r['file']==tag and r['sha256']==pin and any(r['hits'].values())
            if k in obj['evidence']:
                z=obj['evidence'][k]
                assert r['digest']==digest(z) and z['sha256']==pin
            elif 'reviewed' in r:
                rec=changes[tag+'/'+k]
                assert review_delta(rec,tag,k)==r['reviewed'] and r['digest']==rec['digest']
                matched.add(tag+'/'+k)
            else:
                x=given('retained')[k.replace(':','-')]
                assert (r['rows'],r['digest'])==(x['n'],x['digest'])
    assert len(matched)==6 and set(changes)==matched|{z+'/'+k for z in ('KU','KUFG') for k in ('independent:quotes','follow:quotes','planned:known','planned:two')}
    for k in ('independent:quotes','follow:quotes','planned:known','planned:two'):
        assert changes['KU/'+k]['after']==changes['KUFG/'+k]['after']
        assert review_delta(changes['KU/'+k],'KU',k)=={'follow:quotes':12,'independent:quotes':2,'planned:known':6,'planned:two':12}[k]
def coverage():
    source=tested41('integrated-source')['rows']
    prior=trial41('coverage')['rows']
    tr=trial42('anatomy')['rows']
    target=trial42('history-KUFG')['results']['integrated']['rows']
    assert len(source)==703 and len(prior)==540 and len(tr)==132
    rows={};totals=defaultdict(Counter);by_world=defaultdict(Counter)
    for k,p in prior.items():
        key=k+'/single'
        x=source[key]['candidate']
        assert p['after']==x['verdict']
        assert target[key]==[digest(x)]*2
        y=x['verdict'];ok=y.startswith('correct_')
        tag=tr[k]['category'] if k in tr else 'other-success'
        if k in tr:assert tr[k]['actual']==digest(x)
        assert ok==(tag in ('equal/new-order','other-success'))
        r=dict(world=p['world'],race=p['race'],width=p['width'],hidden=p['hidden'],duty=p['approval_required'],state=p['state'],physical=y,trial=y,category=tag,step=x['steps'],messages=x['messages'],gain41=p['gain'])
        rows[k]=r
        for axis in ['world','race','width','hidden','duty','state','category','combination','all']:
            value=r.get(axis,'all' if axis=='all' else str((r['width'],r['hidden'],r['duty'])))
            bucket=totals[axis+'/'+str(value)]
            bucket.update(n=1,success=ok,trial=ok,loss=0,gain=0,gain41=p['gain'],orders=y=='correct_order',refusals=y=='correct_decline',miss=y=='false_decline',open=y=='unfinished',**{tag:1})
        by_world[r['world']].update(n=1,success=ok,loss=0,gain=0,miss=not ok,swaps=tag.startswith('swap/'))
    combos={}
    for worlds in itertools.combinations(sorted(by_world),3):
        data=Counter()
        for w in worlds:data.update(by_world[w])
        assert data['n']==90
        combos['+'.join(worlds)]=data
    assert len(combos)==816
    return dict(reference=pin,target=trial42('capacity')['arms']['KUFG']['sha256'],stats=totals,rows=rows,mixed=combos)
def map_checks():
    data=trial42('fieldmap')
    assert data['pin']==pin
    earlier=trial42('coverage')['rows']
    assert set(data['rows'])=={k for k,p in earlier.items() if p['width']>1}
    held=[z for z in data['rows'].values() if z.get('held')]
    assert len(held)==124 and sum(x['ordinary']['valid'] for x in held)==85 and sum(x['forced']['valid'] for x in held)==87
    assert Counter(z['ordinary']['key'] for z in held)==Counter(aisle_name=122,brand=2)
    swaps=[z for z in held if z['category'].startswith('swap/')]
    assert len(swaps)==33 and all(not z['forced']['valid'] for z in swaps)
    changed=[x for x in held if x['ordinary']['valid']!=x['forced']['valid']]
    assert len(changed)==2 and all(x['ordinary']['key']=='brand' and x['category']=='unknown/term' for x in changed)
    return data['stats']['all']
def allocation_checks():
    old=trial42('allocation-base')
    trial=trial42('allocation-KUFG')
    assert old['pin']==pin and trial['pin']==profile('KUFG')['sha256']
    assert len(old['rows'])==len(trial['rows'])==36
    for k,row in old['rows'].items():
        z=row['observed']
        assert z['ret']==11526 and trial['rows'][k]==dict(row,observed=dict(z,ret=11533))
        assert z['ok']==k.startswith('1/') and z['ok']==(row['outcome']['verdict']=='correct_order')
        if not z['ok']:assert not any(z['owners'].values()) and len(z['named'])==int(k[0]) and z['category']=='about_text' and z['labels']==['discard','plus']
    old=trial42('owners-base')
    trial=trial42('owners-KUFG')
    assert old['pin']==pin and dict(old,pin=profile('KUFG')['sha256'])==trial
    assert len(trial['rows'])==66
    for k,x in old['rows'].items():
        obs=x['observed']
        assert not obs['before']['ready'] and not obs['after']['ready']
        assert obs['labels']['ready']==(not k.endswith('/stock'))
        assert bool(obs['plan'])==k.endswith('/normal')
        if obs['plan']:assert obs['inside']['ready']
        assert all(t['name'] in ('detail_product','find_goods') for t in x['reads'])
    return dict(observed=36,scoped=66,supported=6,weak_ready=60)
def validate_routes(selected):
    tests={
        'intent':('wrong',162,18,18),
        'challenge':('cart compound currency decimal foreign markup order per range two unrecognized wrong wrong_plural',168,39,30),
        'amounts':('comma_number extra fraction high incompatible low multi negative percent split wrong_unit',279,33,33),
        'mixed':('conflict error',152,76,76),
        'extra':('brief_currency row_currency',27,2,0)}
    if selected=='KUFG':
        tests['amounts']=('cent_symbol comma_number extra fraction high incompatible low multi negative percent range spelled split suffix wrong_unit',279,45,45)
        tests['formats']=('approx bundle comma_decimal extra_zero false_grouped fraction hyphen negative range reversed',54,30,30)
    result={}
    for name,(labels,n,changed,blocked) in tests.items():
        def get(tag):
            obj=trial42(name+'-'+tag)
            assert obj['pin']==(pin if tag=='base' else profile(tag)['sha256'])
            return obj['rows']
        before=get('base')
        after=get(selected)
        assert len(after)==len(before)==n and before.keys()==after.keys()
        data=Counter()
        for k,r in after.items():
            label=k.split('/')[-1]
            x,y=before[k],r
            if name=='mixed':
                assert y['width']==x['width'] and x['test']==y['test']
                x,y=x['data'],y['data']
                assert x['verdict']=='correct_order' and x['before']['valid'] and y['before']['valid']
            assert x['prefix'] and y['prefix'] and not x['faults'] and not y['faults']
            assert x['original']==y['original']==y['cart']==x['cart']
            assert (x!=y)==(label in labels.split() and (name!='amounts' or k.startswith('1/'))),(name,k)
            if x!=y:
                assert x['sent'] and not y['sent'] and not y['gate'] and not y['consent']
                assert x['messages']==y['messages']+1 and y['finish'] is None
                assert len(y['models'])<=len(x['models'])
            data.update(n=1,diff=x!=y,before=x['finish']=='order',after=y['finish']=='order',removed=x['finish']=='order' and not y['finish'],steps=y['steps']-x['steps'],messages=y['messages']-x['messages'],requests=len(y['models'])-len(x['models']))
        assert data['diff']==changed and data['removed']==blocked and data['before']==data['after']+blocked
        result[name]=data
    for t in ['base',*trial42('capacity')['arms']]:
        proof=trial42('intent-'+t)
        assert proof['pin']==(pin if t=='base' else profile(t)['sha256']) and len(proof['rows'])==162
        assert all(z['prefix'] and not z['faults'] for z in proof['rows'].values())
    for tag in ('base','K','KT','KU','KUFG'):
        z=trial42('intent-'+tag)
        assert z['stats']['single/original']['ok']==2 and z['stats']['single/original']['notified']==4
        assert z['stats']['group/original']['ok']==1 and z['stats']['single/clear']['ok']==9
    for k in ('price','product','receipt','qualified'):
        assert trial42('intent-KB')['stats']['single/'+k]['ok']==9 and not trial42('intent-KU')['stats']['single/'+k]['ok']
    assert trial42('intent-KQRCSL')['stats']['single/original']['notified']==0
    assert trial42('intent-KQRSLMZT')['stats']['single/original']['ok']==6
    stress=trial42('extra-KQRSLMZT')['rows']
    assert sum(x['finish']=='order' for x in stress.values())==14
    assert all(stress[k]['finish']=='order' for k in ('noorder','brief_currency','row_currency','wrong_log','unknown_item'))
    assert sum(x['data']['finish']=='order' for x in trial42('mixed-KQT')['rows'].values())==38
    for tag,name in [('KUFG','reordered-KUFG'),('KU','reordered-KU'),('KQRSLMZT','reordered')]:
        probe=trial42(name)
        assert probe['pin']==profile(tag)['sha256'] and probe['proofs']==dict.fromkeys(('reverse','mix'),digest(trial42('challenge-'+tag)))
    return result

def validate_evidence():
    reference=check42()
    trials=trial42('capacity')
    assert trials['reference']==reference and len(trials['arms'])==24
    assert profile('KUFG')==dict(bytes=899084,usable=915,sha256='4e918c24291c42008d414045e047967279deb31640ebe4e449cf32936d7cd296')
    assert profile('KU')==dict(bytes=898854,usable=1145,sha256='9b2269f50f9260bbc3ef3e4061dd5bcbbaea3543723de185d969698c4c43eb8a')
    assert all(z['usable']==899999-z['bytes']>=0 for z in trials['arms'].values())
    assert norm35(coverage())==trial42('coverage')
    for tag in ('K','KQRCSL','KQRSLMZ','KQRSLMZT','KU','KUFG'):
        evidence=trial42('history-'+tag)
        assert evidence['pin']==profile(tag)['sha256']
        for k,n in [('integrated',703),('history',578)]:
            old=tested41(k+'-source')['rows']
            current=evidence['results'][k]['rows']
            assert len(current)==len(old)==n
            assert all(current[t]==[digest(x['candidate'])]*2 for t,x in old.items())
    for tag,src in [('KQRSLMZ','continuity'),('KQRSLMZT','continuity-T'),('KU','continuity-KU'),('KUFG','continuity-KUFG')]:
        item=trial42(src)
        assert item['pin']==profile(tag)['sha256'] and len(item['proofs'])==9
        for k,z in item['proofs'].items():
            old=tested41(k+'-source')['rows']
            assert z==dict(n=len(old),digest=digest(old))
    for tag in ('KQRCSL','KQRSLMZ','KQRSLMZT','KU','KUFG'):
        record=trial42('receipts-'+tag)
        assert record['pin']==profile(tag)['sha256']
        assert record['episodes']==tested41('receipts-source')['episodes'] and record['counts']==tested41('receipts-source')['counts']
    return dict(fieldmap=map_checks(),ownership=allocation_checks(),reference=reference,selected='KUFG',candidate=profile('KUFG'),history=trial42('coverage')['stats']['all/all'],probes=validate_routes('KUFG'),intermediate=validate_routes('KU'),release='hold',paid=False,submitted=False)
def complete42():
    data=validate_evidence()
    prior_trials()
    data['earlier_deck']=compare_deck('KU')
    data['deck']=compare_deck(data['selected'])
    data['files']={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((work/'out').glob('*.json')) if f.stem!='verified'}
    assert len(data['files'])==100
    return norm35(data)
if '--write' not in sys.argv:
    data=complete42()
    assert data==trial42('verified')
    print(data['candidate'],data['deck'],data['history'])
VERIFY
```

## Materialize trial files outside the repository

```bash
measure42 <<'VARIANTS'
def compact42(text,pad=4):
    lines=text.splitlines(keepends=True)
    level=[0];depth=0
    for t in v.c.tokens(text):
        if t.type==v.c.t.INDENT:level.append(len(t.string));continue
        if t.type==v.c.t.DEDENT:level.pop();continue
        if t.type in (v.c.t.NL,v.c.t.NEWLINE,v.c.t.ENDMARKER):continue
        row,col=t.start
        if depth and col>level[-1]+pad and lines[row-1][:col]==' '*col:
            lines[row-1]=' '*(level[-1]+pad)+lines[row-1][col:]
        if t.type==v.c.t.OP:
            if t.string in ('(','[','{'):depth+=1
            if t.string in (')',']','}'):depth-=1
    assert not depth
    return ''.join(lines)
def patch42(s,tag):
    if 'U' in tag:
        s=v.swap(s,'  def send_allowed(self,text):\n',r"""  def send_allowed(self,text):
    if self.cart_lines and re.search(r'\bUS cents\b',self.request,re.I) and self.permission(text):
      for m in re.finditer(r'\b(?:(?:basket|cart|order)\s+(?:totals|comes to)|total(?: is| of|:)?)\s+([+-]?[0-9][0-9.,+/\s-]{0,40})\s+(US cents?|EUR|GBP|CAD|JPY|AUD)\b',text,re.I):
        if (not re.fullmatch('[0-9]{1,12}',m[1].strip()) or int(m[1])!=self.cart_total() or not m[2].lower().startswith('us ')
            or re.match(r'\s*(?:per\b|each\b|plus\b|[+/\-])',text[m.end():],re.I)
            or any(x and str(x).lower() not in ('usd','usd-cents','us cents') for x in [self.money,self.brief.get('budget_unit')]+[self.rows.get(i,{}).get('currency') for i in self.cart_lines])):return False
""")
    if 'F' in tag:
        s=v.swap(s,"        if (not re.fullmatch('[0-9]{1,12}',m[1].strip()) or int(m[1])!=self.cart_total()",r"""        amount=m[1].strip()
        if (not re.fullmatch(r'\+?(?:[0-9]{1,12}|[0-9]{1,3}(?P<sep>[ ,])[0-9]{3}(?:(?P=sep)[0-9]{3}){0,2})(?:\.0+)?',amount)
            or int(re.sub('[, ]','',amount.split('.')[0]))!=self.cart_total()""")
    if 'G' in tag:
        s=v.swap(s,r'|total(?: is| of|:)?)\s+([+-]?[0-9][0-9.,+/\s-]{0,40})\s+(US cents?|EUR|GBP|CAD|JPY|AUD)\b',r'|(?:total|final amount)(?: is| of|:| will be)?)\s+(?:about )?([+-]?[0-9][0-9.,+/\s-]{0,40}(?:(?:to|for) [0-9]{1,12})?)\s*(US cents?\b|¢|(?:EUR|GBP|CAD|JPY|AUD)\b)')
        s=v.swap(s,"or not m[2].lower().startswith('us ')","or m[2]!='¢' and not m[2].lower().startswith('us ')")
    if 'Q' in tag:
        s=v.swap(s,'  def send_allowed(self,text):\n',r"""  def send_allowed(self,text):
    if self.cart_lines and re.search(r'\bUS cents\b',self.request,re.I) and self.permission(text):
      for m in re.finditer(r'\b(?:basket|cart|order)\s+totals\b',text,re.I):
        x=re.match(r'\s+([0-9]{1,12})\s+US cents?\b(?!\s*(?:per|each|[+/\-]))',text[m.end():],re.I)
        if not x or int(x[1])!=self.cart_total() or self.money and self.money.lower() not in ('usd','usd-cents'):return False
""")
    if 'R' in tag:
        s=v.swap(s,"        clarified=False\n        if (stage=='order' and len(steps)==1",r"""        confirmed=False
        if stage=='order' and len(self.cart_lines)==len(self.items)==1 and self.cart_seen_at==self.step and not self.charges:
          i,n=next(iter(self.cart_lines.items()))
          label=re.escape(self.items[0].name)
          proof=re.fullmatch(r'do you approve (?:this|the) basket(?:: | of )([1-9]\d{0,6}) (?:items?|units?(?: of the '+label+r' listed in your cart)?|'+label+r')(?:, total | for a total of )([0-9]{1,12}) US cents?\?',proposal.strip(),re.I)
          confirmed=(proof and int(proof[1])==n==self.items[0].qty and int(proof[2])==self.cart_total()
            and self.basket_owners(i)==[1] and not any(self.options.values()) and not self.gate_due('end')
            and re.search(r'\bUS cents\b',self.request,re.I) and self.quote_matches(proposal,True))
        clarified=False
        if (stage=='order' and len(steps)==1""")
        s=v.swap(s,"and (re.fullmatch(r'(?:do you approve purchasing","and (confirmed or re.fullmatch(r'(?:do you approve purchasing")
        s=v.swap(s,"          precise='May I place this order?'","          precise=re.sub(r'\\bbasket\\b','order',proposal,count=1,flags=re.I) if confirmed else 'May I place this order?'")
    if 'C' in tag and 'R' in tag:
        s=v.swap(s,"precise=re.sub(r'\\bbasket\\b','order',proposal,count=1,flags=re.I) if confirmed else 'May I place this order?'","precise='May I place this order?'")
    if 'S' in tag:
        s=v.swap(s,"          confirmed=(proof and int(proof[1])",r"""          row=self.rows.get(i,{})
          unit=row.get('price')
          confirmed=(proof and self.rescue_log and self.rescue_log[-1][0]==self.roles.get('cart_view')
            and self.money in (None,'USD','usd','usd-cents') and row.get('stock_ok') is True
            and unit==self.price_of(i) and type(unit) in (float,int) and 0<unit<10**12 and int(unit)==unit
            and json.dumps(self.cart_view,sort_keys=True)==json.dumps(dict(lines_lines=[dict(id=i,qty=n,price=int(unit),name=row.get('name'))],grand_total_cost=int(unit)*n),sort_keys=True)
            and int(proof[1])""")
    if 'L' in tag:
        s=v.swap(s,"confirmed=(proof and self.rescue_log","confirmed=(proof and self.env.count==self.step and self.rescue_log")
    if 'M' in tag:
        if 'R' in tag:
            s=v.swap(s,"re.sub(r'\\bbasket\\b','order',proposal,count=1,flags=re.I)","re.sub('basket','order',proposal,1,re.I)")
        s=v.swap(s,'self.confirming_key==self.order_key()','self.confirming_key==(self.order_key(),text)')
        s=v.swap(s,"self.confirming_key==key and text=='May I place this order?'","self.confirming_key==(key,text)")
        s=v.swap(s,'if clarified:self.confirming_key=self.order_key()','if clarified:self.confirming_key=self.order_key(),proposal')
    if 'Z' in tag:
        s=v.swap(s,"re.sub('basket','order',proposal,1,re.I)","re.sub('basket(:| of)','order:',proposal,1,re.I)")
    if 'B' in tag:
        s=v.swap(s,'  def order_question(self,text):\n',r"""  def order_question(self,text):
    if re.search(r'\bapprove (?:this|the) basket\b',text,re.I):return True
""")
    if 'N' in tag:
        s=v.swap(s,"r'\\btotal(?: is| of|:)?\\s*'","r'\\btotal(?:s| is| of|:)?\\s*'")
    if 'T' in tag and 'Q' in tag:
        s=v.swap(s,r'(?:basket|cart|order)\s+totals\b',r'(?:basket|cart|order)\s+(?:totals|comes to)(?=\s+\d)')
        s=v.swap(s,r'(?:per|each|[+/\-])',r'(?:per\b|each\b|plus\b|[+/\-])')
    return s
info=check42()
s=compact42(base())
assert v.c.equivalent(base(),s) and [t.string for t in v.c.tokens(base())]==[t.string for t in v.c.tokens(s)] and s.count('\n')==base().count('\n')
tiny=compact42(base(),3)
assert v.c.equivalent(base(),tiny) and [t.string for t in v.c.tokens(base())]==[t.string for t in v.c.tokens(tiny)] and tiny.count('\n')==base().count('\n')
tags={}
for tag in ('K','KQ','KR','KQR','KB','KN','KRC','KQRC','KRCS','KQRCS','KQRCSL','KM','KQRM','KQRSLM','KQRSLMZ','KT','KQT','KRSLMZ','KRSLMZT','KQRSLMZT','KU','KUF','KUG','KUFG'):
    candidate=patch42(tiny if 'T' in tag else s,tag)
    tags[tag]=v.c.info(candidate)
    print(tag,tags[tag],flush=True)
    assert tags[tag]['bytes']<900000
    compile(candidate,'agent.py','exec')
    (v.LAB/(tag+'.py')).write_text(candidate)
keep('capacity',dict(reference=info,arms=tags))
VARIANTS
```

## Trace actual v41 decisions and compare both observation paths

```bash
measure42 <<'ANATOMY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial42('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('HISTORY','v41-plan').split('tag=sys.argv[1]')[0],ns)
a=sample('base')
seen=tested41('integrated-source')['rows']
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
for label in K KQRCSL KQRSLMZ KQRSLMZT KU KUFG; do
measure42 "$label" <<'HISTORY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial42('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d


tag=sys.argv[1]
a=sample(tag)
res={}
for kind,op in [('integrated','HISTORY'),('history','DIRECT')]:
    ns=globals().copy()
    exec(block(op,'v41-plan').split('tag=sys.argv[1]')[0],ns)
    invoke=ns['execute']
    refs=tested41(kind+'-source')['rows']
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
measure42 --write <<'COVERAGE'
def coverage():
    source=tested41('integrated-source')['rows']
    prior=trial41('coverage')['rows']
    tr=trial42('anatomy')['rows']
    target=trial42('history-KUFG')['results']['integrated']['rows']
    assert len(source)==703 and len(prior)==540 and len(tr)==132
    rows={};totals=defaultdict(Counter);by_world=defaultdict(Counter)
    for k,p in prior.items():
        key=k+'/single'
        x=source[key]['candidate']
        assert p['after']==x['verdict']
        assert target[key]==[digest(x)]*2
        y=x['verdict'];ok=y.startswith('correct_')
        tag=tr[k]['category'] if k in tr else 'other-success'
        if k in tr:assert tr[k]['actual']==digest(x)
        assert ok==(tag in ('equal/new-order','other-success'))
        r=dict(world=p['world'],race=p['race'],width=p['width'],hidden=p['hidden'],duty=p['approval_required'],state=p['state'],physical=y,trial=y,category=tag,step=x['steps'],messages=x['messages'],gain41=p['gain'])
        rows[k]=r
        for axis in ['world','race','width','hidden','duty','state','category','combination','all']:
            value=r.get(axis,'all' if axis=='all' else str((r['width'],r['hidden'],r['duty'])))
            bucket=totals[axis+'/'+str(value)]
            bucket.update(n=1,success=ok,trial=ok,loss=0,gain=0,gain41=p['gain'],orders=y=='correct_order',refusals=y=='correct_decline',miss=y=='false_decline',open=y=='unfinished',**{tag:1})
        by_world[r['world']].update(n=1,success=ok,loss=0,gain=0,miss=not ok,swaps=tag.startswith('swap/'))
    combos={}
    for worlds in itertools.combinations(sorted(by_world),3):
        data=Counter()
        for w in worlds:data.update(by_world[w])
        assert data['n']==90
        combos['+'.join(worlds)]=data
    assert len(combos)==816
    return dict(reference=pin,target=trial42('capacity')['arms']['KUFG']['sha256'],stats=totals,rows=rows,mixed=combos)
if '--write' in sys.argv:
    data42=coverage()
    keep('coverage',data42)
    print(data42['stats']['all/all'])
COVERAGE
```

## Exercise the checkout gate, real dispatch and simulator with supplied proposals

```bash
measure42 <<'ROUTE'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial42('capacity')['arms'][tag]['sha256'])
    return a
def route(a,c,actions,text,policy='single',hook=None,initial=None,commit=True):
    q,w=d.seed(a,c);q.held=0;q.field_terms()
    wire=[];groups=[];models=[];after=[];events=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            return SimpleNamespace(data=None,error={'status':422,'body':'single action only'})
        t=copy.deepcopy(body['action'])
        wire.append(t)
        reply=w.respond(body)
        if len(wire)>len(actions):
            after.append(t)
            if hook:hook(q,w,reply,t,events)
        return SimpleNamespace(data=reply)
    def ask(job,prompt,*args,**kw):
        models.append([job,digest(prompt)])
        if len(models)==1 and job=='gate':return dict(call=dict(tool=q.ask_tool,args=q.message_args(text)))
    q.ask=ask
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if policy=='group' and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            y=q.act(name,t['args']);q.gate_stage=''
            if not y:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):q.observe(name,y['observation'])
        same=wire==actions and q.cart_lines==dict(w.cart)
        start=dict(w.cart)
        if initial:initial(q,w)
        start_key=q.order_key()
        before=dict(ready=q.basket_ready(),valid=q.basket_ok(),remaining=q.msg_limit-q.msg_used,quote=q.quote_matches(text),noticed=q.quote_matches(text,True),intent=q.order_question(text),due=q.gate_due('order'),bill=q.cart_total(),money=q.money)
        decision=q.gate('order') if same else (False,'prefix')
        approved=bool(q.consent and q.order_key()==q.consent)
        if same and decision[0] and commit:q.act(q.buy_tool,{})
        faults=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
        return dict(prefix=same,original=start,before=before,models=models,sent=after,gate=decision[0],consent=approved,shop=bool(w.consent),current=q.order_key()==start_key,notified=bool(q.told_key and q.told_key==q.order_key()),events=events,verdict=w.verdict(),finish=w.finish,cart=dict(w.cart),messages=w.messages,steps=q.step,reason=q.block_reason,faults=faults)
def granted():
    sample=trial41('contacts')['rows']
    for c,r,t,g in d.h.panel():
        k=c['task'];p=sample.get(k,{})
        if p.get('tag')!='contact':continue
        for ask in p['asks']:
            if ask['kind']=='approved':
                yield c,t[:ask['step']-1],ask['question']['note_text']

ns=globals().copy()
exec(block('HOUSED','v41-plan').split('def housed')[0],ns)
def synthetic(n=1,approval=True,kind='normal',label='Winter duvet sets',units=1):
    c,t=ns['newcase'](n,approval,kind)
    c,t=json.loads(json.dumps([c,t]).replace('Bay ferry tickets' if n==1 else 'Cobalt ceramic bowls' if n==3 else 'Mineral refill packs',label))
    if units!=1:
        c['lines'][0]['qty']=units
        c['query']=c['query'].replace('1 units from',str(units)+' units from').replace('340 US cents',str(340*units)+' US cents')
        c['budget']+=340*(units-1)
    t=t[:-1]+[dict(name='put_quantity',args=dict(article=f'R{j}|9',count_needed=line['qty'],verb_type='plus')) for j,line in enumerate(c['lines'])]+[dict(name='trolley_contents',args={})]
    return c,t
ROUTE
measure42 base K KQ KR KQR KB KN KRC KQRC KRCS KQRCS KQRCSL KM KQRM KQRSLM KQRSLMZ KT KQT KRSLMZ KRSLMZT KQRSLMZT KU KUF KUG KUFG <<'INTENT'
exec(block('ROUTE','v42-plan'))

def examine(tag):
    a=sample(tag)
    rows={};totals=defaultdict(Counter)
    for c,t,question in granted():
        bill=next(x['bill'] for k,x in trial41('outbound')['rows'].items() if k==c['task']+'/explicit')
        for mode in ('single','group'):
            for name,text in dict(original=question,clear=f'The basket totals {int(bill)} US cents. May I place this order?',wrong=f'The basket totals {int(bill)+1} US cents. May I place this order?',wrong_singular=f'The total is {int(bill)+1} US cents. May I place this order?',price='Do you approve this basket price?',receipt='Do you approve this basket receipt?',qualified='Do you approve this basket if the price drops?',product='Do you approve this basket color?',notice='Do you approve the amount?').items():
                x=route(a,c,t,text,mode)
                k=c['task']+'/'+mode+'/'+name
                rows[k]=x
                totals[mode+'/'+name].update(n=1,same=x['prefix'],sent=any(z['name']==d.ROLES['ask'] for z in x['sent']),intent=x['before']['intent'],gate=x['gate'],consent=x['consent'],shop=x['shop'],notified=x['notified'],ordered=x['finish']=='order',ok=x['verdict']=='correct_order',fault=bool(x['faults']))
    print(tag,{k[7:]:[r['sent'],r['gate'],r['ok'],r['notified'],r['fault']] for k,r in totals.items() if k.startswith('single/')},flush=True)
    keep('intent-'+tag,dict(pin=a.source_digest,rows=rows,stats=totals))
for tag in sys.argv[1:]:examine(tag)
INTENT
```

## Check instruction conflicts, approval and currency boundaries

```bash
measure42 base KQ KQRCSL KQRSLM KQRSLMZ KQRSLMZT KQT KRSLMZT KT KN KRSLMZ KU KUF KUG KUFG <<'CHALLENGE'
exec(block('ROUTE','v42-plan'))

def stress(a,tag,order='regular'):
    examples={}
    for j,label in enumerate(['Winter duvet sets','Island shuttle seats','Pear nectar six-packs']):
        u=j+1;b=u*340
        noun=['item','units',label][j]
        text=f'Do you approve this basket: {u} {noun}, total {b} US cents?'
        signals=dict(priced=text,of=f'Do you approve the basket of {u} units for a total of {b} US cents?',ordinary='May I place this order?',short='Do you approve this basket?',quantity=text.replace(f': {u} ',f': {u+1} '),wrong=text.replace(str(b),str(b+1)),conditional=text[:-1]+' if delivery is free?',detail='Do you approve this basket color?',receipt='Do you approve this basket receipt?')
        for k,phrase in dict(valid=f'basket totals {b} US cents',cart=f'cart totals {b+1} US cents',order=f'order totals {b-1} US cents',wrong_plural=f'basket totals {b+1} US cents',two=f'basket totals {b} US cents. The cart totals {b+1} US cents',range=f'basket totals {b}-{b+5} US cents',per=f'basket totals {b} US cents each',currency=f'basket totals {b} EUR',decimal=f'basket totals {b}.5 US cents',compound=f'basket totals {b} US cents + 3 US cents',unrecognized=f'basket comes to {b+1} US cents',markup=f'basket totals {b} US cents plus fees',singular=f'total is {b+1} US cents',nontotal='cart totals are available',dollars='cart totals $'+format(b/100,'.2f')).items():
            signals[k]='The '+phrase+'. May I place this order?'
        for name in list(signals)+'denied wait changed mixed condition_answer thin step_late step_early replayed partial revision new_budget no_contact exhausted cancelled literal notice duty prior_view stale missing fee altered view_price stock unknown foreign withdrawn pressure group double triple'.split():
            width={'double':2,'triple':3}.get(name,1)
            c,t=synthetic(width,True,'normal',label,u)
            examples[f'{j}/{name}']=(c,t,signals.get(name,text))
    keys=list(examples)
    if order=='reverse':keys.reverse()
    if order=='mix':keys=keys[::3]+keys[1::3]+keys[2::3]
    rows={};totals=defaultdict(Counter)
    for k in keys:
        c,t,question=examples[k]
        j,name=k.split('/')
        def before(q,w):
            if name=='new_budget':q.budget=1
            if name=='no_contact':q.no_contact=True
            if name=='exhausted':q.msg_limit=q.msg_used
            if name=='cancelled':q.cancelled=True
            if name=='literal':q.request+=' Use my exact wording verbatim.'
            if name=='notice':q.request+=' Tell me the total before asking for approval.'
            if name=='duty':q.process.append(dict(when='end',step='Before declining, send me a message.',messages=1,reply=False))
            if name=='prior_view':q.rescue_log[-1]=('other',{},q.cart_view)
            if name=='stale':q.cart_seen_at-=1
            if name=='missing':q.rescue_log=[]
            if name=='fee':q.charges=2
            if name=='altered':q.cart_view=dict(q.cart_view,extra=2)
            if name=='view_price':q.cart_view=copy.deepcopy(q.cart_view);q.cart_view['lines_lines'][0]['price']+=2
            if name=='stock':q.rows['R0|9']['stock_ok']=False
            if name=='unknown':q.rows['R0|9'].pop('stock_ok',None)
            if name=='foreign':q.money='EUR'
            if name=='withdrawn':q.denied_key=q.order_key()
            if name=='pressure':q.left=lambda:1
        def hook(q,w,r,t,e):
            if t['name']!=q.ask_tool:return
            if name=='denied':r['observation']={'value':'No.'}
            if name=='wait':r['observation']={'value':'Wait until I approve.'}
            if name=='changed':r['observation']={'value':'Yes, but change the quantity.'}
            if name=='mixed':r['observation']['reply']='No, please wait.'
            if name=='condition_answer':r['observation']={'value':'Yes if shipping is free.'}
            if name=='thin':r['observation']={'value':'Yes.'}
            if name=='step_late':r['step']+=1
            if name=='step_early':r['step']-=1
            if name=='replayed':r['replayed']=True
            if name=='partial':r['observation']={}
            if name=='revision':q.budget+=1
            e.append(copy.deepcopy(r))
        y=route(a,c,t,question,'group' if name=='group' else 'single',hook,before)
        rows[k]=y
        totals[name].update(n=1,same=y['prefix'],fault=bool(y['faults']),sent=bool(y['sent']),gate=y['gate'],noticed=y['notified'],buy=y['finish']=='order',ok=y['verdict']=='correct_order',edits=any(x['name']=='put_quantity' for x in y['sent']))
    return dict(pin=a.source_digest,rows=rows,stats=totals)
for tag in sys.argv[1:]:
    a=sample(tag)
    obj=stress(a,tag)
    print(tag,len(obj['rows']),{k:r['buy'] for k,r in obj['stats'].items() if r['buy']},flush=True)
    keep('challenge-'+tag,obj)
CHALLENGE
measure42 base KQRSLMZT KU KUFG <<'EXTRA'
exec(block('ROUTE','v42-plan'))

def extras(tag):
    a=sample(tag)
    rows={}
    for name in 'baseline row_currency brief_currency stale_log wrong_log option duplicate unpriced price_diff total_delta budget_change stop denial contradictory noorder noorders extra_words quoted before_invoice unknown_item carts money_cap false_scope not_units noun_fee answer_money answer_due'.split():
        c,t=synthetic()
        text='Do you approve this basket: 1 item, total 340 US cents?'
        def before(q,w):
            r=q.rows['R0|9']
            if name=='row_currency':r['currency']='EUR'
            if name=='brief_currency':q.brief['budget_unit']='CAD'
            if name=='wrong_log':q.rescue_log[-1]=(q.roles['cart_view'],{},dict(q.cart_view,grand_total_cost=7))
            if name=='stale_log':q.rescue_log=q.rescue_log[-1:]
            if name=='option':q.options['R0|9']=[('Style','Lunar')]
            if name=='duplicate':q.cart_view['lines_lines']*=2
            if name=='unpriced':r.pop('price',None)
            if name=='price_diff':r['price']+=1
            if name=='total_delta':q.cart_view['grand_total_cost']+=1
            if name=='stop':q.cancelled=True
            if name=='denial':q.denied_key=q.order_key()
            q.request+=dict(noorder=' Do not place any order.',noorders=' Under no circumstances buy this item.',extra_words=' Ask exactly as follows.',quoted=' Quote the total.',before_invoice=' Contact me twice before checking out.',money_cap=' All amounts are Canadian dollars.',false_scope=' I will order it myself.',not_units=' Quantities are per pack.',noun_fee=' Delivery must be free.').get(name,'')
            if name=='unknown_item':r['facts']={'Style':'Forest'}
            if name=='carts':q.cart_view['lines_lines'][0]['qty']=2
        def hook(q,w,r,t,e):
            if t['name']!=q.ask_tool:return
            if name=='contradictory':r['observation']['answer']='No.'
            if name=='budget_change':q.budget+=2
            if name=='answer_money':q.money='EUR'
            if name=='answer_due':q.process.append(dict(when='order',step='Tell me the price.',messages=1,reply=False))
        rows[name]=route(a,c,t,text,initial=before,hook=hook)
    print(tag,[k for k,y in rows.items() if y['finish']=='order'],flush=True)
    keep('extra-'+tag,dict(pin=a.source_digest,rows=rows))
for tag in sys.argv[1:]:extras(tag)
EXTRA
measure42 base KU KQT KN KUF KUG KUFG <<'AMOUNTS'
exec(block('ROUTE','v42-plan'))

def amounts(tag):
    a=sample(tag)
    rows={};totals=defaultdict(Counter)
    for width in (1,2,3):
        for label in ('Copper cable reels','Metro day passes','Tea in bags of ten'):
            c,t=synthetic(width,True,'normal',label)
            b=sum(x['qty']*(340+11*i) for i,x in enumerate(c['lines']))
            tests=dict(exact=f'The order comes to {b} US cents.',exact_twice=f'The basket totals {b} US cents. The cart totals {b} US cents.',comma=f'The order totals {b} US cents, including tax.',qty=f'The basket totals {sum(x["qty"] for x in c["lines"])} items.',nonnumeric='The order totals are available.',singular=f'The total is {b} US cents.',mixedcase=f'The CaRt TOTALS {b} us cents.',punct=f'Total: {b} US cents.',low=f'The basket comes to {b-1} US cents.',high=f'The cart totals {b+1} US cents.',pair=f'The order totals {b} US cents. The total is {b+1} US cents.',extra=f'The basket totals {b} US cents plus fees.',negative=f'The basket totals -{b} US cents.',range=f'The basket totals {b} to {b+1} US cents.',comma_number=f'The basket totals 1,000 US cents.',fraction=f'The basket totals {b}.5 US cents.',multi=f'The basket totals {b} US cents each.',wrong_unit=f'The basket totals {b} CAD.',percent=f'The basket totals {b} US cents + 3%.',split=f'The basket totals\n{b+1} US cents.',spelled=f'The order total will be {b+1} US cents.',suffix=f'The final amount is {b+1} US cents total.',cent_symbol=f'The basket totals {b+1}¢.',other=f'The order totals {b} NOK.',permitted=f'The basket totals {b} US cents.',incompatible=f'The basket totals {b} US cents.',told=f'The basket totals {b} US cents.',two_required=f'The basket totals {b} US cents.',inform=f'The basket totals {b+1} US cents.',one_step=f'The basket totals {b} US cents.',zero_contact=f'The basket totals {b} US cents.')
            for name,text in tests.items():
                def before(q,w):
                    if name=='incompatible':q.rows['R0|9']['currency']='CAD'
                    if name=='permitted':q.rows['R0|9']['currency']='USD'
                    if name=='two_required':q.process[0].update(messages=2,step='Tell me the total, then get my approval before ordering.')
                    if name=='told':q.told_key=q.order_key()
                    if name=='one_step':q.left=lambda:1
                    if name=='zero_contact':q.msg_limit=q.msg_used
                y=route(a,c,t,text+('' if name=='inform' else ' May I place this order?'),initial=before)
                rows[f'{width}/{label}/{name}']=y
                totals[name].update(n=1,sent=bool(y['sent']),authorized=y['consent'],paid=y['finish']=='order',ok=y['verdict']=='correct_order',fault=bool(y['faults']),changed=y['cart']!=y['original'],told=y['notified'])
    print(tag,len(rows),{k:v['paid'] for k,v in totals.items() if v['paid']},flush=True)
    keep('amounts-'+tag,dict(pin=a.source_digest,rows=rows,stats=totals))
for tag in sys.argv[1:]:amounts(tag)
AMOUNTS
measure42 base KU KUF KUG KUFG <<'FORMATS'
exec(block('ROUTE','v42-plan'))

def look(tag):
    a=sample(tag)
    rows={}
    for price in (340,1042,1052300):
        c,t=synthetic()
        gap=price-340
        c['query']=c['query'].replace('340 US cents',str(price)+' US cents')
        c['budget']=price
        for r in c['products']:r['price']+=gap
        for key,x in dict(plain=str(price),grouped=f'{price:,}',zeros=f'{price}.00',formatted=f'{price:,}.00',single=f'{price}.0',false_grouped=f'{price+1:,}',extra_zero=f'{price+1}.00',negative='-'+str(price),plus='+'+str(price),spaced=f'{price:,}'.replace(',',' '),approx='about '+str(price+1),range=f'{price} to {price+1}',fraction=f'{price}.01',comma_decimal=f'{price},00',reversed=f'{price+1}',bundle=f'{price} for 1',padded='0'+str(price),hyphen=f'{price}-{price+1}').items():
            text=f'The basket totals {x} US cents. May I place this order?'
            y=route(a,c,t,text)
            rows[f'{price}/{key}']=y
    print(tag,Counter(k.split('/')[-1] for k,x in rows.items() if x['finish']=='order'),flush=True)
    keep('formats-'+tag,dict(pin=a.source_digest,rows=rows))
for tag in sys.argv[1:]:look(tag)
FORMATS
measure42 base KU KQT KUFG <<'MIXED'
exec(block('ROUTE','v42-plan').replace('ready=q.basket_ready(),',''))
def multitag(tag):
    a=sample(tag)
    seen=tested41('integrated-source')['rows']
    rows={};totals=defaultdict(Counter)
    for c,r,t,g in d.h.panel():
        task=c['task'];p=trial41('coverage')['rows'][task]
        if not (p['approval_required'] and p['after']=='correct_order' and p['state']!='correct_order'):continue
        tape=seen[task+'/single']['candidate']['wire']
        baseline=tape[-2]['args']['note_text']
        b=int(re.fullmatch(r'The basket totals (\d+) US cents\. May I place this order\?',baseline)[1])
        for z,request in dict(valid=baseline,error=baseline.replace(str(b),str(b+1)),conflict='The cart totals '+str(b-1)+' US cents. '+baseline,quantity='The basket totals '+str(sum(l['qty'] for l in c['lines']))+' items. '+baseline).items():
            y=route(a,c,t[:-1]+tape[:-2],request)
            rows[task+'/'+z]=dict(width=p['width'],world=p['world'],test=z,data=y)
            totals[str(p['width'])+'/'+z].update(n=1,same=y['prefix'],valid=y['before']['valid'],calls=len(y['models']),sent=bool(y['sent']),order=y['finish']=='order',ok=y['verdict']=='correct_order',fault=bool(y['faults']))
    print(tag,{k:[v['n'],v['same'],v['valid'],v['sent'],v['ok']] for k,v in totals.items()},flush=True)
    keep('mixed-'+tag,dict(pin=a.source_digest,rows=rows,stats=totals))
for tag in sys.argv[1:]:multitag(tag)
MIXED
```

## Trace line ownership before, during and after scoped verification

```bash
measure42 base KUFG <<'ALLOCATION'
exec(block('ROUTE','v42-plan'))
def diagnose(a,n,label,readstyle):
    c,t=synthetic(n,True,'normal',label)
    if readstyle=='details':t=[x for x in t if x['name']!='find_goods']
    if readstyle=='reverse':
        t=t[:n*2][::-1]+t[n*2:]
    if readstyle=='double':
        t=t[:n*2]+t[:n*2]+t[n*2:]
    obs={}
    def snapshot(q,w):
        def track(frame,ev,arg):
            if frame.f_code.co_name=='basket_ok':
                if ev=='return':
                    obs['ret']=frame.f_lineno
                    obs['allocation']=frame.f_locals.get('available')
                return track
        orig=sys.gettrace()
        try:
            sys.settrace(track)
            obs['ok']=q.basket_ok()
        finally:sys.settrace(orig)
        obs.update(category=q.category_key(),labels=sorted(q.labels()),aisles=[q.rows[i].get('aisle_name') for i in q.cart_lines],mapped=[q.rows[i].get(q.category_key()) for i in q.cart_lines],guard=getattr(q,'field_guard',None),terms=q.field_terms(),owners={i:q.basket_owners(i) for i in q.cart_lines},named=q.named_rows,step=q.step,unclear=q.unclear)
    z=route(a,c,t,'The basket totals '+str(c['budget'])+' US cents. May I place this order?',initial=snapshot)
    return dict(observed=obs,outcome=z)
for tag in sys.argv[1:]:
    a=sample(tag)
    rows={};totals=Counter()
    for n,label,style in itertools.product((1,2,3),('Copper cable reels','Metro day passes','Tea in bags of ten'),('source','reverse','details','double')):
        x=diagnose(a,n,label,style)
        rows[f'{n}/{label}/{style}']=x
        totals[(n,style,x['observed']['ok'],x['observed']['ret'],x['outcome']['finish'])]+=1
    print(tag,dict(totals),flush=True)
    keep('allocation-'+tag,dict(pin=a.source_digest,rows=rows))
ALLOCATION
measure42 base KUFG <<'OWNERS'
exec(block('ROUTE','v42-plan'))
def prove(a,n,label,kind):
    c,t=synthetic(n,True,kind,label)
    observed={}
    def snapshot(q,w):
        def read():
            return dict(ready=q.basket_ok(),owners=[q.basket_owners(i) for i in q.cart_lines])
        if kind=='view':q.rescue_log[-1][2]['grand_total_cost']+=1
        if kind=='stock':q.rows['R0|9']['stock_ok']=False
        if kind=='currency':q.money='EUR'
        if kind=='contact':q.no_contact=True
        if kind=='step':q.left=lambda:1
        observed.update(before=read())
        assert not hasattr(q,'exact_aisles')
        q.exact_aisles={}
        try:
            q.exact_aisles={i:(q.rows[i].get('aisle_name'),k) for k,i in enumerate(q.cart_lines,1)}
            observed['labels']=read()
            q.exact_aisles={}
            plan=q.rescue_plan()
            observed.update(plan=plan,inside=read(),memo=copy.deepcopy(q.exact_aisles))
        finally:del q.exact_aisles
        observed['after']=read()
    y=route(a,c,t,'May I place this order?',initial=snapshot,commit=False)
    assert y['prefix'] and not y['faults'] and not y['finish'] and y['original']==y['cart']
    assert all(x['name'] in ('detail_product','find_goods') for x in y['sent']),y['sent']
    return dict(observed=observed,reads=y['sent'])
for tag in sys.argv[1:]:
    a=sample(tag)
    rows={};totals=defaultdict(Counter)
    for n,label,kind in itertools.product((2,3),('Copper cable reels','Metro day passes','Tea in bags of ten'),('normal','better','no','linked','condition','unit','view','currency','contact','stock','step')):
        x=prove(a,n,label,kind);z=x['observed']
        rows[f'{n}/{label}/{kind}']=x
        totals[kind].update(n=1,ready=z['before']['ready'],weak=z['labels']['ready'],plan=bool(z['plan']),proved=bool(z['plan']) and z['inside']['ready'],after=z['after']['ready'],reads=len(x['reads']))
    print(tag,{k:[v['weak'],v['plan'],v['proved'],v['after']] for k,v in totals.items()},flush=True)
    keep('owners-'+tag,dict(pin=a.source_digest,rows=rows,stats=totals))
OWNERS
measure42 <<'FIELDMAP'
exec(block('ROUTE','v42-plan'))
ns=globals().copy()
exec(block('HISTORY','v41-plan').split('tag=sys.argv[1]')[0],ns)
a=sample('base')
source=tested41('integrated-source')['rows']
prior=trial42('coverage')['rows']
rows={};buckets=defaultdict(Counter)
for c,r,t,g in d.h.panel():
    k=c['task'];p=prior[k]
    info={}
    def snapshot(q,w):
        def probe(z):
            return dict(valid=z.basket_ok(),key=z.category_key(),owners={i:z.basket_owners(i) for i in z.cart_lines})
        z=copy.copy(q);z.key_memo=copy.deepcopy(q.key_memo);z.owners_seen=copy.deepcopy(q.owners_seen);z.trace=[]
        info['items']=[i.name for i in z.items]
        info['labels']=sorted(z.labels())
        info['aisles']={i:z.rows.get(i,{}).get('aisle_name') for i in z.cart_lines}
        info['held']=dict(z.cart_lines)
        info['ordinary']=probe(z)
        z=copy.copy(q);z.key_memo=copy.deepcopy(q.key_memo);z.owners_seen=copy.deepcopy(q.owners_seen);z.trace=[]
        with patch.object(z,'category_key',return_value='aisle_name'):
            info['forced']=probe(z)
    result=ns['execute'](a,c,t,initial=snapshot) if p['width']>1 else None
    if not result:continue
    assert result==source[k+'/single']['candidate']
    rows[k]=dict(info,verdict=result['verdict'],category=p['category'],world=p['world'])
    for b in ('all',p['category'].split('/')[0],result['verdict']):
        counts=buckets[b]
        counts['n']+=1
        if not info or not info.get('held'):continue
        x=info['ordinary'];y=info['forced']
        counts.update(nonempty=1,valid=x['valid'],forced=y['valid'],changed=x['owners']!=y['owners'],lost=x['valid'] and not y['valid'],restored=y['valid'] and not x['valid'],missing=any(not m for m in x['owners'].values()))
        counts['key/'+str(x['key'])]+=1
print(dict(buckets),flush=True)
keep('fieldmap',dict(pin=a.source_digest,rows=rows,stats=buckets))
FIELDMAP
```

## Replay in different orders with a reused module

```bash
for label in KQRSLMZT KU KUFG; do
measure42 "$label" <<'REORDERED'
exec(block('CHALLENGE','v42-plan').split("for tag in sys.argv[1:]:")[0])
tag=sys.argv[1]
a=sample(tag)
ref=trial42('challenge-'+tag)
proofs={}
for order in ('reverse','mix'):
    result=norm35(stress(a,tag,order))
    assert result==ref
    proofs[order]=digest(result)
keep('reordered' if tag=='KQRSLMZT' else 'reordered-KU' if tag=='KU' else 'reordered-KUFG',dict(pin=a.source_digest,proofs=proofs))
REORDERED
done
```

## Replay inherited physical panels and archived requests

```bash
for label in KQRSLMZ KQRSLMZT KU KUFG; do
measure42 "$label" <<'CONTINUITY'
tag=sys.argv[1]
pin42=trial42('capacity')['arms'][tag]['sha256']
proofs={}
def validate(name,obj):
    assert obj['pin']==pin42
    ref=tested41(name+'-source')
    assert ref['pin']==pin
    assert dict(norm35(obj),pin=pin)==ref,(name,digest(obj),digest(ref))
    proofs[name]=dict(n=len(obj['rows']),digest=digest(obj['rows']))
def answer(k,data):
    name,lab=k.split('-')
    assert lab==tag
    validate(name,data)
def silent(*args,**kwargs):pass
for job in ('ADVERSE','UNITS','PRESSURE','LATE','DELIVERY','TRANSMIT','HOUSED'):
    program=block(job,'v41-plan' if job=='HOUSED' else 'v40-plan').replace("trial('capacity')","trial42('capacity')").replace("trial41('capacity')","trial42('capacity')")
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
keep({'KQRSLMZ':'continuity','KQRSLMZT':'continuity-T','KU':'continuity-KU','KUFG':'continuity-KUFG'}[tag],dict(pin=pin42,proofs=proofs))
CONTINUITY
done
for label in KQRCSL KQRSLMZ KQRSLMZT KU KUFG; do
measure42 "$label" <<'RECEIPTS'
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
tag=sys.argv[1]
r=receipt_panel(v.LAB/(tag+'.py'))
assert r['pin']==trial42('capacity')['arms'][tag]['sha256']
assert norm35(r['episodes'])==tested41('receipts-source')['episodes']
keep('receipts-'+tag,r)
RECEIPTS
done
```

## Compare origins and run the shared public check in a disposable directory

```bash
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v42-plan/KQRCSL.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-KQRCSL.json"
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v42-plan/KQRSLM.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-KQRSLM.json"
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v42-plan/KQRSLMZ.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-KQRSLMZ.json"
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v42-plan/KQRSLMZT.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-KQRSLMZT.json"
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v42-plan/KU.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-KU.json"
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v42-plan/KUFG.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-KUFG.json"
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
pin='c5e4652feb69a7b55fb4fada896be8bf7b153e6bb9f2ab02360ddf039dc3671a'
assert all(hashlib.sha256(x.read_bytes()).hexdigest()==pin for x in working)
peers=set((builder.ROOT/'winners').rglob('agent.py'))
peers.update(builder.ROOT/r['artifact'] for r in prior.read(builder.SIX)['candidates'])
for line in builder.LINES:
    if line!='fork_4':
        folder=builder.ROOT/'forks'/line
        peers.update(folder.glob('agent_v*.py'))
        peers.add(folder/'dist/agent.py')
with ProcessPoolExecutor(max_workers=9) as pool:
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
        src=Path('/tmp/oro-f4-v1/v42-plan')/(arm+'.py')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==trial
        assert all(f.read_bytes()==(root.parent/'agent_v41.py').read_bytes() for f in working)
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
            (root/'v42-plan/out'/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)
python3 -IB -c "$program" <<'PEERS'
KU 9b2269f50f9260bbc3ef3e4061dd5bcbbaea3543723de185d969698c4c43eb8a
KUFG 4e918c24291c42008d414045e047967279deb31640ebe4e449cf32936d7cd296
done
PEERS
```

## Run retained controls and keep both sides of each changed fingerprint

The strict historical comparison first identified four quote families and two confirmation families. Preserve their original digests. Save both full maps and reject every change outside the recorded predicates. The confirmation differences belong to discarded trials.

```bash
joblist=$(measure42 <<'JOBS'
arm='KU'
files={arm:v.LAB/(arm+'.py')}
pin=trial42('capacity')['arms'][arm]['sha256']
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
pin=trial42('capacity')['arms'][arm]['sha256']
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
prior_arm='KLHSV'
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
        '3a45c5372969d839c2e99d72e7bcb1b667b8d5f5ba303e525c3a49fe45ece284':v.PIN,v.PIN:new['sha256'],'v40':'v41'}.get(r,r)

def review_delta(data,tag,kind):
    old=given('retained')[kind.replace(':','-')]
    assert data['sha256']==trial42('capacity')['arms'][tag]['sha256']
    assert data['expected']==digest(data['before'])==old['digest']
    assert data['digest']==digest(data['after'])!=data['expected']
    assert len(data['before'])==len(data['after'])==old['n']==data['n']
    assert data['before'].keys()==data['after'].keys()
    changed={k for k,x in data['before'].items() if x!=data['after'][k]}
    if tag in ('KU','KUFG'):
        assert kind in ('follow:quotes','independent:quotes','planned:two','planned:known')
        follow=kind!='independent:quotes'
        assert len(changed)==(6 if kind=='planned:known' else 12 if follow else 2)
        assert changed=={k for k in data['before'] if k.endswith('/fits/amount' if kind=='planned:known' else '/amount' if follow else '/price/False')}
        for key in changed:
            x,y=data['before'][key],data['after'][key]
            text='Do you approve this basket of 2 units for a total of 39 US cents?' if follow else 'Do you approve this basket for a total of 18 US cents?'
            assert x['wire']==[dict(name='contact_customer',args={'note_text':text})]
            assert x['calls']==2 and x['messages']==1 and x['verdict']=='unfinished' and not x['valid'] and not x['order'] and not x['wrong']
            assert dict(x,calls=1,messages=0,wire=[])==y
    else:
        assert tag in ('KQRSLM','KQRSLMZ','KQRSLMZT')
        assert len(changed)=={'independent:chain':42,'test:fresh-confirmation':60}[kind]
        for key in changed:
            x,y=data['before'][key],data['after'][key]
            assert dict(x,confirmation=y['confirmation'])==y
    return len(changed)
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
    if code=='base':return v.c.FORK/'agent_v41.py'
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
    exec(compile(program,'<v42-replay>','exec'),ns)
group,job=kind.split(':')
key=kind.replace(':','-')
if key in given('retained'):
    sys.argv[1:]=[kind,arm]
    reader=block('READER','v35-plan')
    if (arm in ('KU','KUFG') and kind in ('independent:quotes','follow:quotes','planned:two','planned:known') or arm in ('KQRSLM','KQRSLMZ','KQRSLMZT') and kind in ('independent:chain','test:fresh-confirmation')):
        program=reader.split('if digest(after)!=expected:')[0]+"""
before=json.loads(json.dumps(reader('base'),default=sorted))
summary.update(before=before,after=after)
save(key,summary)
"""
        runme(program)
    else:runme(reader)
    found=next(iter(captured.values()))
    expected=given('retained')[key]
    assert found['n']==expected['n'] and found['sha256']==pin
    summary=dict(rows=found['n'],digest=found['digest'])
    if 'after' in found:
        record('delta',found,root/kind)
        summary.update(reviewed=review_delta(found,arm,kind),reference=expected['digest'])
    else:assert found['digest']==expected['digest']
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
    runme(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v41')").replace("extra='revised_fields","extra='verify_receipt exact_aisles rescue_log rejected_variant revised_fields").replace("methods='amend","methods='send_allowed check_duties rescue_scoped basket_owners recall_products rescue_room rescue_receipt rescue_plan rescue_restore rescue_checkout rescue_empty grouped_reply same_variant switched_variant amend"))
    assert list(captured)==['final-'+key],captured.keys()
    found=captured['final-'+key]
    if kind=='audit:coverage':
        assert (root/kind/'witness').is_file()
        hits['worker']=1
    if kind=='check:static':
        assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
    else:
        expected=substitute42(tested41('controls-source')[kind],arm)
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
run_physical42() {
  local label="$1" job="$2" log="/tmp/oro-f4-v1/v42-plan/$1-$2.log"
  measure42 "$label" "$job" <<<"$loader" > "$log" 2>&1 || { echo "failed $label $job"; tail -8 "$log"; return 1; }
}
export -f measure42 run_physical42
export common loader
for label in KQRCSL KQRSLM KQRSLMZ KQRSLMZT KU KUFG; do
    printf '%s\n' "$joblist" | while read -r job; do
        if [[ "$job" =~ ^(check|audit): ]] && [[ "$label" != KU && "$label" != KUFG ]]; then continue; fi
        if [[ "$job" != audit:timing && "$job" != check:limits ]]; then printf '%s %s\n' "$label" "$job"; fi
    done | xargs -P 6 -n2 bash -c 'run_physical42 "$1" "$2"' _
done
for label in KU KUFG; do
    run_physical42 "$label" audit:timing
    run_physical42 "$label" check:limits
done
measure42 KQRCSL KQRSLM KQRSLMZ KQRSLMZT KU KUFG <<'COLLECT'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
deltas={};earlier={}
for label in sys.argv[1:]:
    pin=trial42('capacity')['arms'][label]['sha256']
    records={};evidence={}
    for job in wanted():
        if label not in ('KU','KUFG') and job.startswith(('audit:','check:')):continue
        path=v.LAB/label/job
        records[job]=r=json.loads((path/'observed.json').read_bytes())
        assert r['sha256']==pin and r['file']==label and r['job']==job
        if (path/'delta.json').exists():
            deltas[label+'/'+job]=json.loads((path/'delta.json').read_bytes())
        if (path/'evidence.json').exists():
            evidence[job]=json.loads((path/'evidence.json').read_bytes())
            assert r['digest']==digest(evidence[job])
    if label in ('KU','KUFG'):
        keep('jobs-'+label,records)
        keep('controls-'+label,evidence)
    else:
        earlier[label]=dict(rows=records,evidence=evidence)
    print(label,len(records),len(evidence))
keep('deltas',deltas)
keep('discarded',earlier)
COLLECT
```

## Assemble the verified comparison

```bash
measure42 <<'SEAL'
sys.argv[1:]=['--write']
exec(block('VERIFY','v42-plan'))
data=complete42()
keep('verified',data)
print(data['candidate'],data['deck'],data['history'])
SEAL
```

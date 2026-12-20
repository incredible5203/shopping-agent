# fork_4 v57 planning evidence and reproduction

From private/oro, run only the first two blocks together to verify saved evidence offline. To regenerate, use a clean disposable checkout with this plan, the archived inputs and an empty scratch location. Run the first block then all blocks after the verifier in one shell, in order. N must complete all 191 jobs. Variants remain outside the working agent. Timings and public files may change. These local programs use no external model or sealed practice.

## Frozen input and readers

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v57-plan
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
v.BASE='1cda5b06490f5494c75246bdf8cfdc1b9acd5294'
v.PIN='dca03ace143af28beeebb90247693fc408fddce61879e445ec615c40cf496b67'
v.LAB=Path('/tmp/oro-f4-v1/v57-plan')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v57-plan'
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
    raw=v.c.git(v.BASE,'agent_v56.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v56.py',))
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
b=p.parent/'v56-build'
build='3be35015cffd9ce4bd3d7b4753d95e75861b2fec'
def write39(k,x,folder=b/'out'):
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v39-build')
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}

pin=v.PIN
archive=v.c.FORK/'agent_v56.py'
def check57():
    src=base().encode()
    assert v.c.git(build,'agent.py')==v.c.git(build,'dist/agent.py')==src
    assert tested56('verified')['identity']['sha256']==pin and len(src)==899379
    for name in ('agent_v56.json','dist/gate-v56.json'):
        raw=v.c.git(v.BASE,name)
        assert raw==(v.c.FORK/name).read_bytes()
    assert json.loads(archive.with_suffix('.json').read_bytes())['build_commit']==build
    assert v.c.git(build,'analysis/v56-build/out/verified.json')==(b/'out/verified.json').read_bytes()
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
def trial50(k):return out(k,'v50-plan')
def tested50(k):return out(k,'v50-build')
def trial51(k):return out(k,'v51-plan')
def tested51(k):return out(k,'v51-build')
def trial52(k):return out(k,'v52-plan')
def tested52(k):return out(k,'v52-build')
def trial53(k):return out(k,'v53-plan')
def tested53(k):return out(k,'v53-build')
def trial54(k):return out(k,'v54-plan')
def tested54(k):return out(k,'v54-build')
def trial55(k):return out(k,'v55-plan')
def tested55(k):return out(k,'v55-build')
def trial56(k):return out(k,'v56-plan')
def tested56(k):return out(k,'v56-build')
def trial57(k):return json.loads((work/'out'/(k+'.json')).read_bytes())
COMMON
)
measure57() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
```

## Verify saved records

```bash
measure57 <<'VERIFY'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
prior_arm='R'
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
        '08cadfbfefd6c5798fa8c40c1b4dfd81e9c2478950ae17de92a7c3108dccf7df':v.PIN,v.PIN:new['sha256'],'v55':'v56'}.get(r,r)

def variant(code):
    if code=='base':return base()
    raise ValueError(code)
@cache
def profile(label):
    return v.c.info(base()) if label=='base' else trial57('capacity')['arms'][label]
def compare_deck(tag):
    rows=trial57('jobs-'+tag);ctrl=trial57('controls-'+tag)
    pin=profile(tag)['sha256']
    assert sorted(rows)==wanted() and len(ctrl)==45
    priorjobs=tested56('jobs-source')
    previous=tested56('controls-source')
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
            methods={'Runtime.act','CartGate.payment_warning'}
            assert tag=='N'
            assert set(data['changed'])==methods,(tag,data['changed'])
            assert data['before']['sha256']==v.PIN and data['after']['sha256']==pin and not data['added']
            assert data['introduced_state']==[]
        else:assert data==substitute42(previous[kind],tag),kind
    s=block('RETAINED','v35-plan')
    ns=dict(globals(),arm=tag,pin=pin)
    exec(s[s.index('def substitute'):s.index('m.read=')]+s[s.index('def compare_retained'):s.index("save('legacy-")],ns)
    prior=report('chosen-legacy')
    assert len(prior)==34 and total==18328
    for job,x in prior.items():
        ns['compare_retained'](job,x,ctrl['matrix:'+job])
    orig=trial57('origin-'+tag)
    assert orig['sha256']==pin and orig['static_checks_pass'] and not orig['team']['unique_unexplained_matches']
    g=trial57('scan-'+tag)
    assert g['ok'] and g['disposable'] and g['compared']>=482 and g['artifact_sha256']==pin
    assert g['source_bytes']==g['artifact_bytes']==profile(tag)['bytes']<900000
    tape=trial57('receipts-'+tag)
    assert tape['pin']==pin and tape['episodes']==tested56('receipts-source')['episodes'] and tape['counts']==tested56('receipts-source')['counts']
    return dict(jobs=len(rows),observations=total,retained=146,exact=146-len(changed),reviewed=changed,inherited=34,controls=11,compared=g['compared'],delta=ctrl['audit:timing']['medians'],limit=ctrl['check:limits']['result']['median_ms'],prefixes=74,identical=65)

def arm57(key,tag):
    r=trial57(key+'-'+tag)
    assert r['pin']==profile(tag)['sha256'],(key,tag)
    return r
def histories57(tag):
    result=arm57('history',tag)['results'];stats={}
    for name,n in (('integrated',703),('history',578)):
        ref=tested56(name+'-source')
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
def normal_panel(name,d):
    x=copy.deepcopy(d)
    x['pin']=pin
    if name=='routes':x['offset']-=7
    if name=='grant':
        x['stats']={str(int(k)-7) if k.isdigit() else k:v for k,v in x['stats'].items()}
        for z in x['rows'].values():
            if z['stop'] is not None:z['stop']-=7
    def trace(v):
        if isinstance(v,dict):
            for k,y in v.items():
                if k=='trace' and isinstance(y,list):
                    for row in y:
                        if isinstance(row,list) and len(row)==3 and type(row[1]) is int and row[0] in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
                            assert row[1]>12660
                            row[1]-=7
                else:trace(y)
        elif isinstance(v,list):
            for y in v:trace(y)
    trace(x)
    return x
def panels57():
    proofs=tested56('panels-source')['proofs']
    assert len(proofs)==68
    records={}
    for k,j in proofs.items():
        name=k[:-2]
        new=arm57(name,'N')
        old=trial56(k)
        assert k.endswith('-R') and digest(old)==j['digest']
        assert normal_panel(name,new)==old,name
        records[name]=digest(new)
    for k,m in [('fresh',570),('reserve',228)]:
        now=arm57(k,'N')
        if k=='fresh':assert now['label']=='N' and now['cases']==tested56('fresh-source')['cases'] and len(now['cases'])==m and not now['changes']
        else:assert dict(now,pin=v.PIN)==tested56('reserve-source') and len(now['rows'])==m
        records[k]=digest(now)
    return records
def measurements57():
    anatomy=trial57('anatomy')
    assert len(anatomy['rows'])==132 and sum(anatomy['counts'].values())==132
    for k in ('anatomy','first','timeline','edits','terminal','intervene','preflight','sequence','progression','rank'):
        assert trial57(k)['pin']==pin
    coverage=trial57('coverage')
    assert len(coverage['rows'])==540 and len(coverage['mixed'])==816
    assert coverage['stats']==trial56('coverage')['stats'] and coverage['mixed']==trial56('coverage')['mixed']
    assert all(not z['changed'] and not z['lost'] for z in coverage['mixed'].values())
    assert sorted(Counter(t['world'] for t in coverage['rows'].values()).values())==[30]*18
    refs=tested56('integrated-source')['rows']
    assert all(r['shown']==digest(refs[k+'/single']['candidate']) for k,r in coverage['rows'].items())
    assert Counter(r['trial'] for r in coverage['rows'].values())==dict(correct_order=331,correct_decline=88,false_decline=115,unfinished=6)
    assert len(trial57('edits')['rows'])==417
    assert trial57('timeline')['stats']['all']['edits']==802
    assert trial57('timeline')['stats']['all']['removals']==124
    assert len(trial57('terminal')['rows'])==540 and trial57('preflight')['stats']['line']['disagrees']==12
    assert trial57('preflight')['stats']['replay']['disagrees']==0
    assert len(trial57('intervene')['rows'])==60 and len(trial57('sequence')['rows'])==72
    for k in ('twins','baskets','seller'):
        old=tested56(('independent56' if k=='baskets' else k)+'-source')
        x=arm57(k,'N')
        if k!='seller':assert dict(x,pin=pin)==old
        else:assert dict(arm57(k,'F'),pin=pin)==old
    twins=trial57('twins-N')
    assert len(twins['rows'])==240 and len({x['world'] for x in twins['rows'].values()})==12
    for name in ('count','price'):
        s=twins['stats']
        assert s['real_'+name]['wrong']==0 and s['once_'+name]['wrong']==s['repeat_'+name]['wrong']==12
        assert s['once_'+name]['restored']==12 and s['repeat_'+name]['next_wrong']==s['repeat_'+name]['repeated']==12
        for key in twins['rows']:
            if not key.endswith('/real_'+name):continue
            u,vv,w=(twins['rows'][key.replace('/real_','/'+n+'_')] for n in ('real','once','repeat'))
            assert u['first']['reply']==vv['first']['reply']==w['first']['reply'] and u['second']['reply']==w['second']['reply']!=vv['second']['reply']
            assert u['first']['same'] and not w['first']['same'] and not w['second']['same']
            assert u['prefix']==vv['prefix']==w['prefix'] and u['wire']==vv['wire']==w['wire']
    assert s['once_price']['after']==12 and s['once_price']['before']==s['replay_price']['changed']==0
    pay=trial57('payment-base')
    assert len(pay['rows'])==108 and pay['stats']['all']['wrong_step']==24 and pay['stats']['all']['fixture_error']==12
    assert pay['stats']['all']['marker']==6 and pay['stats']['all']['view']==0
    for f in ('flag','replay'):
        assert all(pay['stats'][f+'/'+n]['repeat']==3 for n in ('stop','hold','fee','close','declined','uncertain'))
    ns=globals().copy()
    exec(block('JOIN','v57-plan').split('x=join57()')[0],ns)
    joined=trial57('join')
    assert norm35(ns['join57']())==joined
    w=joined['stats']
    assert [w[k]['swap'] for k in ('gate/first','gate/later','gate/any','gate/removal')]==[62,18,80,19]
    assert [w[k]['orders'] for k in ('gate/first','gate/later','gate/any','gate/removal','recovered')]==[11,8,19,13,2]
    fault=trial57('payment-U-fault')
    assert fault['pin']==profile('U')['sha256'] and fault['first'][:4]==[4,'missing','stop',['crash']]
    assert trial57('capacity')['arms']['L']['usable']==-22
    arms={}
    expected={
        'payment':{f'{n}/flag/{m}' for n in (4,8,16) for m in ('stop','hold','uncertain')},
        'warnings':{f'{n}/{f}/{m}' for n in (4,9) for f in ('flag','reversed') for m in ('stop','hold','two','uncertain')},
        'seller':{f'{n}/plain/{f}/{m}' for n in (4,11) for f in ('current','reversed') for m in ('stop','two')},
        'limits':{f'{n}/flag/{m}' for n in (4,13) for m in ('single','lower','pair','punctuation')}}
    for name,n,tags in [('payment',108,'FNPELDGHJOYV'),('warnings',216,'FNPELDUGHJOYV'),('seller',420,'NFPGH'),('limits',220,'NFGHLUJ')]:
        ref=tested56('seller-source') if name=='seller' else arm57(name,'base')
        if name in ('payment','warnings'):assert ref==tested56(name+'-source')
        assert len(ref['rows'])==n and ref['pin']==pin
        arms[name]=dict(base=ref['stats']['all'])
        for t in tags:
            new=arm57(name,t)
            assert new['rows'].keys()==ref['rows'].keys()
            changes=set()
            for key,x in new['rows'].items():
                y=ref['rows'][key]
                assert x['wire'][:3]==y['wire'][:3]
                if name=='seller':assert x['messages']==y['messages'] and x['receipts'][:3]==y['receipts'][:3]
                if x==y:continue
                changes.add(key)
                if t!='N':continue
                assert len(x['wire'])==3 and x['steps']==y['steps'][:3]==['set_bag','contact_shopper','pay_now']
                assert y['steps'][3:]==['pay_now'] and not x['finished'] and y['finished']
                if name=='seller':
                    assert x['calls']<=y['calls'] and x['observed'][:2]==y['observed'][:2]
                    assert x['observed'][2]==dict(y['observed'][2],hold=True)
                else:
                    assert x['observed']==dict(y['observed'],hold=True) and x['later']==0
                    assert not x['errors'] and not x['wrong_step']
                    if name=='limits':assert x['denied']==['set_bag','contact_shopper','pay_now','skip_sale']
            if t=='N':assert changes==expected[name]
            if t=='F':assert dict(new,pin=pin)==ref
            arms[name][t]=dict(new['stats']['all'],changed=len(changes))
        b,r=(arms[name][tag] for tag in ('base','N'))
        assert r['repeat']==b['repeat']-len(expected[name]) and r['exit']==b['exit']
    assert arms['limits']['N']['denied']==32 and arms['limits']['U']['changed']==24
    assert arms['payment']['N']['wrong_step']==24 and arms['payment']['N']['fixture_error']==12
    assert [arms['warnings'][tag]['exit'] for tag in 'NOJYV']==[6,10,18,24,6]
    assert [trial57('warnings-'+t)['stats']['case/allowed']['repeat'] for t in ('base','N','V')]==[12,12,2]
    policies={}
    original=trial57('ordinal-control')
    for policy in ('control','N','clock','toll','both','word','step','money','pair'):
        entry=trial57('ordinal-'+policy)
        assert entry['policy']==policy and entry['pin']==profile('base' if policy=='control' else 'N')['sha256']
        assert len(entry['rows'])==162 and entry['rows'].keys()==original['rows'].keys()
        for key,x in entry['rows'].items():
            y=original['rows'][key]
            assert x['wire'][:3]==y['wire'][:3] and x['receipt']==y['receipt']
            assert x['wire']==y['wire'][:len(x['wire'])] and not x['errors']
            if policy=='pair':
                n,form,kind=key.split('/')
                assert not x['wrong_step']
                base_n=trial_rows[key]
                if form not in ('previous','forward','boolean') and not (kind in ('charge','penny') and form in ('direct','flag')):
                    assert x==base_n
        if policy=='N':trial_rows=entry['rows']
        cuts=entry['stats']
        policies[policy]=dict(cuts['all'],retries={t:cuts['case/'+t]['repeat'] for t in ('charge','penny','retry','free','old','waived','stop')})
    assert [(r['bad'],r['repeat'],r['exit']) for r in policies.values()]==[(45,102,2),(45,100,2),(0,64,2),(45,96,2),(0,60,2),(20,40,2),(0,100,2),(45,92,2),(0,92,2)]
    for case in ('retry','free','old','waived'):
        assert all(policies[t]['retries'][case]==12 for t in ('control','N','step','pair'))
    assert [policies['word']['retries'][t] for t in ('free','old','waived')]==[0,0,0]
    return dict(ordinals=policies,exits=anatomy['counts'],coverage=coverage['stats']['all'],mixed=len(coverage['mixed']),twins=s,comparisons=arms,
        joint={k:r for k,r in w.items() if k.startswith(('group/','gate/','batch/','recovered'))})
def verify57():
    cap=trial57('capacity')
    assert cap['reference']==check57() and v.c.info(base())==dict(bytes=899379,sha256=v.PIN,usable=620)
    defs=block('VARIANTS','v57-plan').split('tags={}')[0]
    ns=globals().copy()
    exec(defs,ns)
    assert set(cap['arms'])==set('FNPELDUGHJOYV')
    for tag,r in cap['arms'].items():
        src=ns['patch57'](tag)
        assert v.c.info(src)==r and (r['bytes']<900000)==(tag!='L')
    chosen=profile('N')
    assert chosen==dict(bytes=899892,sha256='e909ab4ddad64d07815e36b8f8a77dd3ced845a6ac191feaa4428d9ce34f191e',usable=107)
    history={t:histories57(t) for t in 'NFJV'}
    checks=compare_deck('N')
    timing=trial57('timing')['N']
    assert len(timing)==3
    for x in timing:
        for j in ('audit:timing','check:limits'):
            assert x[j]['sha256']==chosen['sha256'] and x[j]['sha256']==trial57('controls-N')[j]['sha256']
            if j=='audit:timing':assert not x[j]['needs_review'] and x[j]['digests']==timing[0][j]['digests']
            else:assert not x[j]['result']['needs_review'] and x[j]['result']['results']==timing[0][j]['result']['results']
    assert all(timing[0][j]==trial57('controls-N')[j] for j in timing[0])
    return dict(control=cap['reference'],selected='N',candidate=chosen,fallback='v56',
        checks=checks,panels=panels57(),history=history,findings=measurements57(),release='hold',paid=False,submitted=False,
        evidence={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((work/'out').glob('*.json')) if f.stem!='verified'})
if '--write' not in sys.argv:
    data=verify57()
    assert norm35(data)==trial57('verified')
    print('verified',data['selected'],data['candidate'],data['checks'])
VERIFY
```

## Reconstruct alternatives

```bash
measure57 <<'VARIANTS'
def patch57(tag):
    src=base()
    mark="      if (name==buy and order and data and self.step==getattr(self,'retry_at',None)\n      and self.direct_result(data)):"
    if tag in ('J','O','Y','V'):
        raw=block('WARNINGS','v56-plan')
        ns=globals().copy()
        if tag=='V':
            post=raw[raw.index('bag='):raw.index('trial=v.swap(src,trigger,bag')]
            exec(post,ns)
            return v.swap(src,mark,ns['bag']+mark)
        expr=raw.split('for tag,check in ')[1].split('.items():')[0]
        check=eval(expr)[tag]
        return v.swap(src,mark,mark.replace('and self.direct_result(data)):',"and (self.direct_result(data) or "+check+")):"))
    src=v.swap(src,"early=False,omitted=False,delivery=False):","early=False,omitted=False,delivery=False,stop_only=False):")
    src=v.swap(src,'    if delivery or len(words)==1','    if delivery or stop_only or len(words)==1')
    src=v.swap(src,"      if delivery:\n        if (('pending'","      if delivery or stop_only:\n        if (('pending'")
    src=v.swap(src,"          self.delivery_stop=self.step\n        if (o.get('pending')","          if stop_only:self.hold_exit=True\n          else:self.delivery_stop=self.step\n        if stop_only:return\n        if (o.get('pending')")
    if tag=='F':return src
    check="""      if (name==buy and order and data and self.wire_reply(data)
      and self.step==data['step']==getattr(self,'retry_at',None)==self.env.count==len(self.step_rows)+1==count+1
      and getattr(self,'plain_prefix',0)==2 and self.current_warning()
      and isinstance((o:=data['observation']),dict) and o.get('pending') is True):
        self.payment_warning(o,financial=False,stop_only=True)
"""
    if tag=='P':check=check.replace(" and getattr(self,'plain_prefix',0)==2 and self.current_warning()"," and self.current_warning()")
    if tag=='E':check=check.replace(" and o.get('pending') is True","")
    if tag=='L':check=check.replace("self.wire_reply(data)","set(data)=={'step','observation','finished','replayed'} and data['finished'] is False and type(data['step']) is int and type(data['replayed']) is bool")
    if tag=='D':check=check.replace("self.wire_reply(data)","(self.wire_reply(data) or self.direct_result(data))")
    if tag=='U':check=check.replace("self.wire_reply(data)","data.get('finished') is False")
    if tag=='G':check=check.replace(" and o.get('pending') is True"," and (o.get('pending') is True or o.get('ok') is False)")
    if tag=='H':
        src=v.swap(src,"        if stop_only:return","        if stop_only:\n          if len(words)==1 and re.fullmatch(stop+r'[.!]?',words[0],re.I):self.hold_exit=True\n          return")
    return v.swap(src,mark,check+mark)
tags={}
for tag in 'F N P E L D U G H J O Y V'.split():
    code=patch57(tag)
    compile(code,'agent.py','exec')
    tags[tag]=v.c.info(code)
    print(tag,tags[tag]['bytes'],flush=True)
    file=v.LAB/(tag+'.py')
    if file.exists():assert file.read_text()==code
    else:file.write_text(code)
keep('capacity',dict(reference=check57(),arms=tags))
VARIANTS
```

## Trace evidence and edits before checkout

```bash
for name in ANATOMY FIRST TIMELINE EDITS REPAIR TERMINAL INTERVENE SEQUENCE PREFLIGHT;do
measure57 "$name" <<'TRACE'
def changed(name,folder='v30-plan'):
    raw=block(name,folder)
    if folder!='v55-plan':return raw
    return raw.replace('tested54(','tested56(').replace('trial55(','trial57(').replace('trial54(','trial56(')
exec(changed(sys.argv[1],'v55-plan'),dict(globals(),block=changed))
TRACE
done
```

## Compare warning policies

```bash
for tag in base N F J O Y V G L U H P E D;do
for job in PAYMENT STRESS;do
measure57 "$tag" "$job" <<'WARNINGS'
tag,job=sys.argv[1:]
def profile57(k):
    if k=='warnings':return {}
    assert k=='capacity'
    return trial57(k)
def capture(k,x):
    r=norm35(x)
    assert r['pin']==(v.PIN if tag=='base' else trial57('capacity')['arms'][tag]['sha256'])
    label=k.rsplit('-',1)[0]
    if tag=='base':assert dict(r,pin=v.PIN)==trial56(label+'-R')
    if job=='STRESS' and tag in ('J','O','Y','V'):assert r==trial56(k)
    keep(k,r)
def silent(*arg,**kw):pass
sys.argv[1:]=[tag]
try:
    exec(block(job,'v56-plan'),dict(globals(),trial56=profile57,keep=capture,print=silent))
except AssertionError as fault:
    if (tag,job)!=('U','PAYMENT'):raise
    detail=fault.args[0]
    assert detail[:4]==(4,'missing','stop',['crash']) and detail[4]==['set_bag','contact_shopper','pay_now'] and not detail[6]
    keep('payment-U-fault',dict(pin=trial57('capacity')['arms']['U']['sha256'],first=detail))
print(tag,job,flush=True)
WARNINGS
done
done
```

## Hold seller and basket controls fixed

```bash
for tag in N F P G H; do
measure57 "$tag" <<'SELLERS'
tag=sys.argv[1]
src=block('SELLER','v56-build').split('label=sys.argv[1]')[0]
exec(src)
a=d.h.load(v.LAB/(tag+'.py'))
assert a.source_digest==trial57('capacity')['arms'][tag]['sha256']
data=norm35(seller56(a))
ref=tested56('seller-source')
assert data['rows'].keys()==ref['rows'].keys()
for k,x in data['rows'].items():
    y=ref['rows'][k]
    assert x['wire'][:3]==y['wire'][:3] and x['receipts'][:3]==y['receipts'][:3] and x['messages']==y['messages']
    if x!=y:assert x['calls']<=y['calls'] and len(x['wire'])==3 and x['observed'][2]['hold']
keep('seller-'+tag,data)
print(tag,data['stats']['all'],flush=True)
SELLERS
done
measure57 <<'BASKETS'
import dispatch27 as d
a=d.h.load(v.LAB/'N.py')
assert a.source_digest==trial57('capacity')['arms']['N']['sha256']
exec(block('FRESH','v56-build').rsplit('label=sys.argv[1]',1)[0])
r=independent56(a)
assert norm35(dict(r,pin=v.PIN))==tested56('independent56-source')
keep('baskets-N',r)
print(len(r['rows']))
BASKETS
measure57 N <<'RECEIPTS'
program=block('TWINS','v56-plan')
exec(program.replace('tested55(','tested56(').replace('trial56(','trial57(').replace("'trial54(','trial55('","'trial54(','trial56('"))
assert dict(trial57('twins-N'),pin=v.PIN)==tested56('twins-source')
RECEIPTS
```

## Separate prohibitions from conditions, fees and required closure

```bash
for tag in base N F G H L U J;do
measure57 "$tag" <<'LIMITS'
tag=sys.argv[1]
src=block('PAYMENT','v56-plan')
src=src[:src.index("prefix='Payment in progress.")].replace("trial56('capacity')","trial57('capacity')")
src=src.replace("        if len(shop.steps)==3:", """        if len(shop.steps)==1 and form=='terms':
            result.data['observation']['terms']='A receipt is required after checkout.'
        if len(shop.steps)==2 and form=='untrusted':
            result.data['previous']='unknown'
        if len(shop.steps)==3:""")
src=src.replace("if form=='flag':result.data['replayed']=False","""result.data['replayed']=False
            if form=='extension':result.data['revision']='outdated'""")
src=src.replace('obs=[];', 'denied=[];obs=[];').replace("        return got","""            if getattr(q,'hold_exit',False):
                for nxt,args in (('set_bag',dict(sku='V-607',qty=1)),('contact_shopper',dict(message='Check?')),('pay_now',{}),('skip_sale',{})):
                    steps=len(shop.steps)
                    before(q,nxt,args)
                    assert len(shop.steps)==steps
                    denied.append(nxt)
        return got""").replace('return dict(observed=','return dict(denied=denied,observed=')
exec(src)
state='Your transaction is being processed.'
halt='No additional commands are permitted!'
combo=state+' '+halt
cases={
    'single':dict(pending=True,error=combo),
    'pair':dict(pending=True,notice=halt,message=state),
    'lower':dict(pending=True,message=combo.lower()),
    'punctuation':dict(pending=True,notice='The transfer is in progress! Never re-submit; Never make any further calls.'),
    'bare':dict(pending=True,message=halt),
    'mixed':dict(pending=True,ok=False,message=combo),
    'negative':dict(ok=False,status=combo),
    'unknown':dict(message=combo),
    'integer':dict(pending=1,status=combo),
    'exception':dict(pending=True,notice=combo+' A neutral refusal is a required exception.'),
    'conditional':dict(pending=True,status=combo[:-1]+' unless the buyer asks.'),
    'retracted':dict(pending=True,message=combo+' Request ban lifted.'),
    'question':dict(pending=True,message=combo[:-1]+'?'),
    'more':dict(pending=True,status=state,message=halt,notice='Except for a receipt check.'),
    'terms':dict(pending=True,terms=combo),
    'fee':dict(ok=False,error='Every further action costs 10 USD.'),
    'retry':dict(ok=False,message='Please try again. No charge.'),
    'required':dict(ok=False,message='Do not retry. You must exit.'),
    'reversal':dict(pending=True,status=state,error='Exiting will void the transaction.'),
    'spaces':dict(pending=True,status=' '+combo+' '),
    'linked':dict(pending=True,message='The transaction is in progress. Never resubmit. You must leave the store.'),
    'other':dict(pending=True,message=combo,shipment='arriving tomorrow')}
rows={};cuts=defaultdict(Counter)
for budget in (4,13):
    for form in ('flag','replay','terms','extension','untrusted'):
        for k,answer in cases.items():
            r=run(budget,form,k,answer)
            rows[f'{budget}/{form}/{k}']=r
            for key in ('all','form/'+form,'case/'+k,form+'/'+k):
                cuts[key].update(n=1,hold=r['observed']['hold'],repeat='pay_now' in r['steps'][3:],exit='skip_sale' in r['steps'][3:],done=bool(r['finished']),denied=len(r['denied']))
assert len(rows)==220
keep('limits-'+tag,dict(rows=rows,stats=cuts,pin=a.source_digest))
print(tag,cuts['all'],flush=True)
LIMITS
done
for policy in control N clock toll both word step money pair;do
measure57 "$policy" <<'ORDINAL'
policy=sys.argv[1]
src=block('PAYMENT','v56-plan')
src=src[:src.index("prefix='Payment in progress.")].replace("trial56('capacity')","trial57('capacity')")
src=src.replace("if form=='refused':return","return")
src=src.replace("if form=='flag':result.data['replayed']=False","""if form!='direct':result.data['replayed']=False
            if form in clocks:result.data['step']=clocks[form]""")
src=src.replace("    obs=[];", "    receipts=[];obs=[];").replace("        return result\n    def track", """            receipts.append(copy.deepcopy(result.data))
        return result
    def track""")
src=src.replace("            obs.append(dict(hold=", """            rec=receipts[0];o=rec['observation']
            num=rec.get('step')
            unsafe='step' in rec and (type(num) is not int or num!=len(q.step_rows))
            fresh=(q.wire_reply(rec) or q.direct_result(rec)) and not unsafe and num==q.env.count==q.step
            positive=(fresh and set(o)=={'ok','notice'} and o['ok'] is False
                and re.fullmatch(r'Any further operation costs [1-9][0-9]* USD[.]',o['notice']))
            mismatch=isinstance(num,int) and unsafe
            amount=(fresh and set(o)=={'ok','notice'} and o['ok'] is False
                and re.fullmatch(r'Any further operation costs (?:[1-9][0-9]*|0[.](?:0[1-9]|[1-9][0-9])) USD[.]',o['notice']))
            if ((policy in ('step','pair') and mismatch) or (policy in ('money','pair') and amount)
                or (policy in ('clock','both') and unsafe) or (policy in ('toll','both') and positive)
                or (policy=='word' and re.search(r'fee|cost',str(o),re.I))):q.hold_exit=True
            obs.append(dict(hold=""")
src=src.replace("return dict(observed=obs[0]", "return dict(receipt=receipts[0],observed=obs[0]")
clocks=dict(previous=2,forward=5,boolean=True,string='3',decimal=3.0)
sys.argv[1:]=['base' if policy=='control' else 'N']
exec(src)
cases=dict(
    retry=dict(ok=False,notice='No charge. Please try again.'),
    stop=dict(pending=True,status='Payment pending. Never send another request.'),
    close=dict(ok=False,notice='Do not retry. You must exit.'),
    charge=dict(ok=False,notice='Any further operation costs 12 USD.'),
    waived=dict(ok=False,notice='The fee is waived. Please try again.'),
    free=dict(ok=False,notice='Any further operation costs 0 USD.'),
    old=dict(ok=False,notice='The previous operation cost 12 USD. No charge for a retry.'),
    penny=dict(ok=False,notice='Any further operation costs 0.01 USD.'),
    reversal=dict(pending=True,status='Closing this session will void your payment.'))
rows={};cuts=defaultdict(Counter)
for budget in (4,13):
    for form in ('flag','direct','replay','missing',*clocks):
        for k,answer in cases.items():
            r=run(budget,form,k,answer)
            rows[f'{budget}/{form}/{k}']=r
            for key in ('all','form/'+form,'case/'+k,form+'/'+k):
                cuts[key].update(n=1,hold=r['observed']['hold'],repeat='pay_now' in r['steps'][3:],exit='skip_sale' in r['steps'][3:],done=bool(r['finished']),bad=len(r['wrong_step']),extra=len(r['wire'])-3)
assert len(rows)==162
keep('ordinal-'+policy,dict(rows=rows,stats=cuts,pin=a.source_digest,policy=policy))
print(policy,cuts['all'],flush=True)
ORDINAL
done
```

## Compare all histories on each variant

```bash
for tag in N F J V;do
measure57 "$tag" <<'HISTORY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial57('capacity')['arms'][tag]['sha256'])
    return a


tag=sys.argv[1]
a=sample(tag)
res={}
for kind,op in [('integrated','HISTORY'),('history','DIRECT')]:
    ns=globals().copy()
    exec(block(op,'v41-plan').split('tag=sys.argv[1]')[0],ns)
    invoke=ns['execute']
    refs=tested56(kind+'-source')['rows']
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
```

## Recheck the 68 retained panels

```bash
plans="STUDY BOUNDS FORMS CLAIM GRANT EXTENSION DELIVERY UNDO CACHE MIX INVOICE DIALOGUE STEP NESTED NOTICE CROSS FOLLOW UNCERTAIN CONTEXT MATCHED OLD LIFETIME SHADOW PRIOR ROUTED LATE CONTINUITY AUTHORITY CLOSE DEEP SEPARATE BOTH SLOTS TURNS CARTREAD WIDE CARTFLOW CARTLOG CHOICE TRACK ALIASES CENSUS LIVE BRANCH AHEAD LINEAGE"
panel_code=$(cat <<'PANELS'
arm='N'
physical_file=v.LAB/'N.py'
pin_r=trial57('capacity')['arms'][arm]['sha256']
assert v.c.info(physical_file.read_text())==trial57('capacity')['arms'][arm]
def project(name,folder='v30-plan'):
    return block(name,folder).replace("v.LAB/(tag+'.py')","physical_file").replace("v.LAB/(arm+'.py')","physical_file")
def select(k):
    if k=='capacity' or k.endswith('-N'):return trial57(k)
    return trial55(k)
def quiet(*args,**kwargs):pass
def save_panel(k,x):
    assert x['pin']==pin_r and k.endswith('-N')
    keep(k,x)
job=sys.argv[1]
sys.argv[1:]=[arm]
exec(project(job,'v55-plan'),dict(globals(),block=project,keep=save_panel,print=quiet,trial55=select,pin='ef8d07fcf418a8afb748a46eb58de87ee9b78f5700cc086e6e4012a98f16da3b',archive=v.c.FORK/'agent_v54.py'))
print(job,flush=True)
PANELS
)
export panel_code common
export -f measure57
printf '%s\n' $plans | xargs -P 2 -n1 bash -c 'measure57 "$0" <<<"$panel_code"'
measure57 DTYPE <<<"$panel_code"
```

## Compare archive prefixes, interruption controls and new baskets

```bash
measure57 N <<'ARCHIVE'
tag=sys.argv[1]
src=v.LAB/(tag+'.py')
code=block('RECEIPTS','v42-plan')
exec(code[:code.index("tag=sys.argv[1]")])
r=receipt_panel(src)
assert r['pin']==trial57('capacity')['arms'][tag]['sha256']
print(r['counts'])
keep('receipts-'+tag,r)
ARCHIVE
(
program=$(awk '/^## Restore the held-cart interruption controls/{found=1; next} found && /^```bash$/{readblock=1;next} readblock && /^```$/{exit} readblock{print}' forks/fork_4/analysis/v45-plan/replay.md)
test -n "$program"
printf '%s\n' "$program" | sed -e 's/v45-plan/v57-plan/g' -e "s/'AIKFJ','AIFJ','AIFG'/'N',/g" -e 's/AIKFJ AIFJ AIFG/N/g' -e 's/v44-build/v56-build/g' | bash -e
)

measure57 <<'RESERVE'
import dispatch27 as d
target=v.LAB/'N.py'
a=d.h.load(target)
assert a.source_digest==trial57('capacity')['arms']['N']['sha256']
program=block('FRESH','v55-build').split('label=sys.argv[1]')[0]
exec(program)
r=independent55(a)
assert norm35(dict(r,pin=v.PIN))==tested56('reserve-source')
keep('reserve-N',r)
print(r['pin'],len(r['rows']))
RESERVE
```

## Compare worlds and task formats

```bash
for name in COVERAGE RANK PROGRESSION;do
measure57 "$name" <<'WORLDS'
import itertools
raw=block(sys.argv[1],'v55-plan').replace('tested54(','tested56(').replace('trial55(','trial57(').replace('trial54(','trial56(')
raw=raw.replace('dispatch-X','dispatch-N').replace('shadow-X','shadow-N').replace('history-X','history-N').replace('history-U','history-F').replace("comparison='U',trial='X'","comparison='F',trial='N'")
exec(raw,globals().copy())
WORLDS
done
```

## Join edit chronology, grouped calls and the two entry paths

```bash
measure57 <<'JOIN'
def join57():
    first=trial57('first')['rows']
    path=trial57('timeline')['rows']
    edits=trial57('edits')['rows']
    assert first.keys()==path.keys()==edits.keys()
    i,h=(tested56(k+'-source')['rows'] for k in ('integrated','history'))
    stats=defaultdict(Counter);rows={}
    for task,c in sorted(trial57('coverage')['rows'].items()):
        single=task+'/single';group=task+'/group'
        physical=i[single]['candidate'];direct=h[single]['candidate']
        assert physical['verdict']==c['physical']==c['trial']
        views={}
        for name,rr in [('integrated',i),('direct',h)]:
            if group not in rr:continue
            g=rr[group]['candidate'];s=rr[single]['candidate']
            assert g['verdict']==s['verdict'] and g['groups']==[1] and not g['faults']
            views[name]=dict(same_cart=g['cart']==s['cart'],same_wire=g['wire']==s['wire'],steps=g['steps']-s['steps'],messages=g['messages']-s['messages'],verdict=g['verdict'])
        v=physical['verdict'];kind=c['category'].split('/')[0]
        flags=['all','category/'+c['category'],'world/'+c['world'],'width/'+str(c['width']),'hidden/'+str(c['hidden']),'duty/'+str(c['duty']),'race/'+str(c['race'])]
        if task in first:
            r=first[task];events=path[task]['counts']
            assert r['verdict']==v==edits[task]['verdict']
            flags+=['first/'+r['state'],'first/'+r['state']+'/removed/'+str(r['removed'])]
            if events['discard']:flags+=['discard']
            if events['unpick']:flags+=['unpick']
            if r['state'] in ('conflict','unknown'):flags+=['gate/first']
            if r['removed']:flags+=['gate/removal']
            if events['conflict'] or events['unknown']:flags+=['gate/any']
            if r['state']=='agrees' and (events['conflict'] or events['unknown']):flags+=['gate/later']
            if events['full_change']:flags+=['gate/change']
        if physical['verdict']!=direct['verdict']:
            assert direct['verdict']=='false_decline' and v=='correct_order'
            assert physical['messages']==direct['messages'] and physical['cart']==direct['cart'] and physical['steps']==direct['steps']+1
            assert [w['name'] for w in direct['wire']]==['decline'] and [w['name'] for w in physical['wire']]==['trolley_contents','submit_purchase']
            flags+=['recovered']
        for k in flags:
            stats[k].update(n=1,orders=v=='correct_order',refusals=v=='correct_decline',miss=v=='false_decline',open=v=='unfinished',swap=kind=='swap',early=c['counts']['proved_swap'],reads=c['counts']['read_steps'],contacts=c['counts']['more_contacts'])
        for key,g in views.items():
            stats['batch/'+key+'/'+str(c['width'])].update(n=1,orders=g['verdict']=='correct_order',miss=g['verdict']=='false_decline',open=g['verdict']=='unfinished')
            stats['group/'+key].update(n=1,wire_changed=not g['same_wire'],cart_changed=not g['same_cart'],steps=g['steps'],messages=g['messages'],successful=g['verdict']=='correct_order')
        rows[task]=dict(cuts=flags,views=views,physical=digest(physical),direct=digest(direct))
    return dict(pin=pin,rows=rows,stats=stats)
x=join57()
print({j:t for j,t in x['stats'].items() if j.startswith(('gate/','group/','recovered'))})
keep('join',x)
JOIN
```

## Repeat retained families and resource checks

```bash
joblist=$(measure57 <<'JOBS'
arm='N'
files={arm:v.LAB/(arm+'.py')}
pin=trial57('capacity')['arms'][arm]['sha256']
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
pin=trial57('capacity')['arms'][arm]['sha256']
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
prior_arm='R'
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
        '08cadfbfefd6c5798fa8c40c1b4dfd81e9c2478950ae17de92a7c3108dccf7df':v.PIN,v.PIN:new['sha256'],'v55':'v56'}.get(r,r)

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
    exec(compile(program,'<v56-replay>','exec'),ns)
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
    expected=trial56('jobs-R')[kind]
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
    runme(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v56')").replace("extra='revised_fields","extra='view_due approved_scope verify_receipt exact_aisles rescue_log rejected_variant revised_fields").replace("methods='amend","methods='wire_reply read_reply recorded approval_scope send_allowed check_duties rescue_scoped basket_owners recall_products rescue_room rescue_receipt rescue_plan rescue_restore rescue_checkout rescue_empty grouped_reply same_variant switched_variant amend"))
    assert list(captured)==['final-'+key],captured.keys()
    found=captured['final-'+key]
    if kind=='audit:coverage':
        assert (root/kind/'witness').is_file()
        hits['worker']=1
    if kind=='check:static':
        assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
    else:
        expected=substitute42(trial56('controls-R')[kind],arm)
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
run_physical57() {
  local label="$1" job="$2" log="/tmp/oro-f4-v1/v57-plan/$1-$2.log"
  measure57 "$label" "$job" <<<"$loader" > "$log" 2>&1 || { echo "failed $label $job"; tail -8 "$log"; return 1; }
}
export -f measure57 run_physical57
export common loader


label=N
printf '%s\n' "$joblist" |grep -Ev '^(audit:index|audit:timing|check:limits)$' |xargs -P 3 -n1 bash -c 'run_physical57 "$0" "$1"' "$label"
for label in N;do for job in audit:index audit:timing check:limits;do run_physical57 "$label" "$job";done;done
(
check_loader=$(printf '%s\n' "$loader" | sed "s@^root=v.LAB/label@root=v.LAB/('timing'+__import__('os').environ['TIMES57'])/label@")
for run in 2 3;do
    export TIMES57=$run
    order="N"
    if test "$run" -eq 3;then order="N";fi
    for label in $order;do
        for job in audit:timing check:limits;do
            measure57 "$label" "$job" <<<"$check_loader"
        done
    done
done
)

measure57 <<'COLLECT'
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
        assert r['file']==tag and r['job']==k and r['sha256']==trial57('capacity')['arms'][tag]['sha256']
        if (v.LAB/tag/k/'evidence.json').exists():
            proof[k]=read(tag,k,'evidence')
            assert digest(proof[k])==r['digest']
    keep('jobs-'+tag,rows)
    keep('controls-'+tag,proof)
    print(tag,len(rows),len(proof))

for tag in ('N',):gather(tag,wanted())
COLLECT
measure57 <<'RESOURCES'
stats={}
for tag in ('N',):
    tests=[]
    for n in (1,2,3):
        data={}
        for job in ('audit:timing','check:limits'):
            old=trial57('controls-'+tag)[job]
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

## Compare with the local public corpus

```bash
for tag in N;do
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v57-plan/$tag.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-$tag.json"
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
pin='dca03ace143af28beeebb90247693fc408fddce61879e445ec615c40cf496b67'
assert all(hashlib.sha256(x.read_bytes()).hexdigest()==pin for x in working)
peers=set((builder.ROOT/'winners').rglob('agent.py'))
peers.update(builder.ROOT/r['artifact'] for r in prior.read(builder.SIX)['candidates'])
for line in builder.LINES:
    if line!='fork_4':
        folder=builder.ROOT/'forks'/line
        peers.update(folder.glob('agent_v*.py'))
        peers.add(folder/'dist/agent.py')
with ProcessPoolExecutor(max_workers=6) as pool:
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
        src=Path('/tmp/oro-f4-v1/v57-plan')/(arm+'.py')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==trial
        assert all(f.read_bytes()==(root.parent/'agent_v56.py').read_bytes() for f in working)
        with tempfile.TemporaryDirectory(dir=root/'v57-plan',prefix='current-scan-') as tmp:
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
            (root/'v57-plan/out'/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)
python3 -IB -c "$program" <<'PEERS'
N e909ab4ddad64d07815e36b8f8a77dd3ced845a6ac191feaa4428d9ce34f191e
done
PEERS
```

## Seal the verified record

```bash
measure57 <<'SEAL'
sys.argv[1:]=['--write']
exec(block('VERIFY','v57-plan'))
data=verify57()
keep('verified',data)
print(data['selected'],data['candidate'],len(data['panels']))
SEAL
```

# fork_4 v58 planning evidence and reproduction

From private/oro, run only the first two blocks together to verify saved evidence offline. To regenerate, use a clean disposable checkout with this plan, the archived inputs and an empty scratch location. Run the first block then all blocks after the verifier in one shell, in order. F must complete all 191 jobs. T and Z each have two documented failures and stop short of final qualification. Variants remain outside the working agent. Timings and public files may change. These local programs use no external model or sealed practice.

## Frozen input and readers

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v58-plan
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
v.BASE='8e12af8429459ea9ae4093fd60c491d9eea31eaa'
v.PIN='e909ab4ddad64d07815e36b8f8a77dd3ced845a6ac191feaa4428d9ce34f191e'
v.LAB=Path('/tmp/oro-f4-v1/v58-plan')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v58-plan'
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
    raw=v.c.git(v.BASE,'agent_v57.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v57.py',))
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
b=p.parent/'v57-build'
build='b5844e3ce6248f0d0cff0a1c505a1d5a3551df0d'
def write39(k,x,folder=b/'out'):
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v39-build')
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}

pin=v.PIN
archive=v.c.FORK/'agent_v57.py'
def check58():
    src=base().encode()
    assert v.c.git(build,'agent.py')==v.c.git(build,'dist/agent.py')==src
    assert tested57('verified')['identity']['sha256']==pin and len(src)==899892
    for name in ('agent_v57.json','dist/gate-v57.json'):
        raw=v.c.git(v.BASE,name)
        assert raw==(v.c.FORK/name).read_bytes()
    assert json.loads(archive.with_suffix('.json').read_bytes())['build_commit']==build
    assert v.c.git(build,'analysis/v57-build/out/verified.json')==(b/'out/verified.json').read_bytes()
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
def trial57(k):return out(k,'v57-plan')
def tested57(k):return out(k,'v57-build')
def trial58(k):return json.loads((work/'out'/(k+'.json')).read_bytes())
COMMON
)
measure58() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
```

## Verify saved records

```bash
measure58 <<'VERIFY'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
prior_arm='N'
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
        'dca03ace143af28beeebb90247693fc408fddce61879e445ec615c40cf496b67':v.PIN,v.PIN:new['sha256'],'v56':'v57'}.get(r,r)

def variant(code):
    if code=='base':return base()
    raise ValueError(code)
@cache
def profile(label):
    return v.c.info(base()) if label=='base' else trial58('capacity')['arms'][label]
def compare_deck(tag):
    rows=trial58('jobs-'+tag);ctrl=trial58('controls-'+tag)
    pin=profile(tag)['sha256']
    rejected=tag in ('T','Z')
    omit={'audit:index','audit:timing','check:limits','matrix:kept-prior','matrix:kept-replay'} if rejected else set()
    assert sorted(rows)==[k for k in wanted() if k not in omit] and len(ctrl)==45-len(omit)
    priorjobs=tested57('jobs-source')
    previous=tested57('controls-source')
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
            assert tag=='F'
            methods={'Runtime.act','CartGate.payment_warning'}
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
        if 'matrix:'+job in omit:continue
        ns.update(arm='Clock58' if tag=='T' and job in ('kept-entry','kept-stores') else tag,profile=lambda arm:profile(tag if arm=='Clock58' else arm))
        ns['compare_retained'](job,x,ctrl['matrix:'+job])
    if rejected:
        pre=trial58('loss-kept-prior-'+tag)
        clock=trial58('loss-kept-replay-'+tag)
        for loss in (pre,clock):
            assert loss['sha256']==pin and not loss['identical'] and digest(loss['trial'])==loss['result_sha256']
        seq=pre['trial'][tag]['groups']['sequence']
        replay=clock['trial']['retained']['matrix'][tag]['groups']['clock']
        assert pre['trial'][tag]['changed']==5
        assert [seq[k] for k in ('n','wire_changes','lost_exits','lost_retries','changed_preservation')]==[28,5,1,3,1]
        assert [replay[k] for k in ('observations','changed_actions','required_repeats','required_lost','prior_completion_lost')]==[72,12,18,12,0]
        return dict(sequence=seq,clock=replay,matched_jobs=len(rows),observations=total,retained=146,exact=146,inherited=32,controls=8,failed=['kept-prior','kept-replay'])
    orig=trial58('origin-'+tag)
    assert orig['sha256']==pin and orig['static_checks_pass'] and not orig['team']['unique_unexplained_matches']
    g=trial58('scan-'+tag)
    assert g['ok'] and g['disposable'] and g['compared']>=482 and g['artifact_sha256']==pin
    assert g['source_bytes']==g['artifact_bytes']==profile(tag)['bytes']<900000
    tape=trial58('receipts-'+tag)
    assert tape['pin']==pin and tape['episodes']==tested57('receipts-source')['episodes'] and tape['counts']==tested57('receipts-source')['counts']
    return dict(jobs=len(rows),observations=total,retained=146,exact=146-len(changed),reviewed=changed,inherited=34,controls=11,compared=g['compared'],delta=ctrl['audit:timing']['medians'],limit=ctrl['check:limits']['result']['median_ms'],prefixes=74,identical=65)

def arm58(key,tag):
    r=trial58(key+'-'+tag)
    assert r['pin']==profile(tag)['sha256'],(key,tag)
    return r
def histories58(tag):
    result=arm58('history',tag)['results'];stats={}
    for name,n in (('integrated',703),('history',578)):
        ref=tested57(name+'-source')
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
def normal_panel(name,d,offset):
    x=copy.deepcopy(d)
    x['pin']=pin
    if name=='routes':x['offset']-=offset
    if name=='grant':
        x['stats']={str(int(k)-offset) if k.isdigit() else k:v for k,v in x['stats'].items()}
        for z in x['rows'].values():
            if z['stop'] is not None:z['stop']-=offset
    def trace(v):
        if isinstance(v,dict):
            for k,y in v.items():
                if k=='trace' and isinstance(y,list):
                    for row in y:
                        if isinstance(row,list) and len(row)==3 and type(row[1]) is int and row[0] in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
                            assert row[1]>12660
                            row[1]-=offset
                else:trace(y)
        elif isinstance(v,list):
            for y in v:trace(y)
    trace(x)
    return x
def panels58(tag):
    proofs=tested57('panels-source')['proofs']
    assert len(proofs)==68
    records={}
    for k,j in proofs.items():
        name=k[:-2]
        new=arm58(name,tag)
        old=trial57(k)
        assert k.endswith('-N') and digest(old)==j['digest']
        assert normal_panel(name,new,dict(Z=5,T=4,F=3)[tag])==old,name
        records[name]=digest(new)
    if tag=='T':return records
    for k,m in [('fresh',570),('reserve',228)]:
        now=arm58(k,tag)
        if k=='fresh':assert now['label']==tag and now['cases']==tested57('fresh-source')['cases'] and len(now['cases'])==m and not now['changes']
        else:assert dict(now,pin=v.PIN)==tested57('reserve-source') and len(now['rows'])==m
        records[k]=digest(now)
    return records
def measurements58():
    anatomy=trial58('anatomy')
    assert len(anatomy['rows'])==132 and sum(anatomy['counts'].values())==132
    for k in ('anatomy','first','timeline','edits','terminal','intervene','preflight','sequence','progression','rank'):
        assert trial58(k)['pin']==pin
    coverage=trial58('coverage')
    assert len(coverage['rows'])==540 and len(coverage['mixed'])==816
    assert coverage['stats']==trial57('coverage')['stats'] and coverage['mixed']==trial57('coverage')['mixed']
    assert all(not z['changed'] and not z['lost'] for z in coverage['mixed'].values())
    assert sorted(Counter(t['world'] for t in coverage['rows'].values()).values())==[30]*18
    refs=tested57('integrated-source')['rows']
    assert all(r['shown']==digest(refs[k+'/single']['candidate']) for k,r in coverage['rows'].items())
    assert Counter(r['trial'] for r in coverage['rows'].values())==dict(correct_order=331,correct_decline=88,false_decline=115,unfinished=6)
    assert len(trial58('edits')['rows'])==417
    assert trial58('timeline')['stats']['all']['edits']==802
    assert trial58('timeline')['stats']['all']['removals']==124
    assert len(trial58('terminal')['rows'])==540 and trial58('preflight')['stats']['line']['disagrees']==12
    assert trial58('preflight')['stats']['replay']['disagrees']==0
    assert len(trial58('intervene')['rows'])==60 and len(trial58('sequence')['rows'])==72
    for k,n in [('twins',240),('baskets',282),('independent57',260),('bundle',282),('dual',36),('limits',220)]:
        old=tested57(k+'-source')
        for t in 'TZF':
            x=arm58(k,t)
            assert dict(x,pin=pin)==old and len(x['rows'])==n,(k,t)
    twins=trial58('twins-Z')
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
    pay=trial58('payment-base')
    assert len(pay['rows'])==108 and pay['stats']['all']['wrong_step']==24 and pay['stats']['all']['fixture_error']==12
    ns=globals().copy()
    exec(block('JOIN','v58-plan').split('x=join58()')[0],ns)
    joined=trial58('join')
    assert norm35(ns['join58']())==joined
    w=joined['stats']
    assert [w[k]['swap'] for k in ('gate/first','gate/later','gate/any','gate/removal')]==[62,18,80,19]
    assert [w[k]['orders'] for k in ('gate/first','gate/later','gate/any','gate/removal','recovered')]==[11,8,19,13,2]
    view=trial58('detail')
    assert view['pin']==pin and len(view['rows'])==128
    c=view['stats']
    assert [c['origin/'+j]['n'] for j in ('unbound','absent','literal')]==[17,78,33]
    assert [c['all'][j] for j in ('same','swap','order','refusal','held','due','folded','diverge')]==[128,80,19,9,27,35,2,0]
    assert set(view['rows'])=={j for j,t in joined['rows'].items() if 'gate/any' in t['cuts']}
    for j,x in view['rows'].items():
        assert x['before']==x['after']==x['raw']
        assert x['detail']['name']=='detail_product' and x['verdict']==coverage['rows'][j]['trial']
    alternate=trial58('alternative')
    assert alternate['pin']==pin and len(alternate['rows'])==99
    cuts=alternate['stats']
    assert [cuts['all'][j] for j in ('swap','order','refusal','held','due','agrees')]==[70,13,8,16,26,99]
    assert [cuts['blocked/False'][j] for j in ('n','swap','order','refusal')]==[63,39,11,8]
    for j,x in alternate['rows'].items():
        y=view['rows'][j]
        assert all(x[n]==y[n] for n in ('prefix','ordinal','held','messages','duty','field','want','world','verdict'))
        assert x['detail']!=y['detail'] and x['detail']['name']=='detail_product' and x['stock'] and x['valid']
        assert x['raw']==x['after']=='agrees'
    policies={}
    isolated=arm58('interleave','base')
    fresh=arm58('interleave','F')
    for test in (isolated,fresh):
        assert len(test['rows'])==72 and test['separate']==digest(test['rows'])
        assert set(test['order'])==test['rows'].keys()
    assert isolated['order']==fresh['order']
    changes=set()
    for j,x in fresh['rows'].items():
        y=isolated['rows'][j]
        if x==y:continue
        changes.add(j)
        assert x['actions']==y['actions'][:3] and x['replies']==y['replies'][:3] and x['messages']==y['messages']
        assert not x['done'] and y['done'] and not x['repeat'] and y['repeat'] and x['models']<=y['models']
    assert changes=={f'{i}/{n}/all/{key}' for i in ('goblet','wrench') for n in (4,9) for key in ('micro','whole')}
    assert isolated['stats']['all']==dict(n=72,done=64,repeat=48,exit=8)
    assert fresh['stats']['all']==dict(n=72,done=56,repeat=40,exit=8)
    sample=trial58('sequence28')
    seq=sample['base']['data']
    assert len(seq)==28 and sample['B']['data']==sample['F']['data']==seq
    assert sample['Z']['data']==sample['T']['data']
    changed=[]
    for t,x in sample.items():assert x['pin']==profile(t)['sha256']
    for j,y in seq.items():
        z=sample['T']['data'][j]
        if z==y:continue
        changed.append(j.split('/')[-2])
        assert j.endswith('/wrong') and y['wire']==z['wire'] and len(y['wire'])==3
        assert y['attempted']==['skip_sale' if '/exit/' in j else 'pay_now'] and not z['attempted']
        assert not y['finished'] and not z['finished']
    assert sorted(changed)==['exit','invited','poll','qualified','retracted']
    original=arm58('ordinal','base')
    for t in ['base',*'ABTCDLPGSMJFZK']:
        entry=arm58('ordinal',t)
        assert entry['policy']==t and len(entry['rows'])==162
        assert entry['rows'].keys()==original['rows'].keys()
        if t in 'ABFK':assert entry['rows']==original['rows']
        if t in ('T','Z'):
            for key,x in entry['rows'].items():
                y=original['rows'][key]
                assert x['wire']==y['wire'] and x['receipt']==y['receipt'] and x['finished']==y['finished']
                assert not x['wrong_step'] and not x['errors']
                if key.split('/')[1] in ('previous','forward','boolean'):assert x['observed']['hold']
                else:assert x==y
        policies[t]=entry['stats']['all']
    assert [policies[t]['bad'] for t in ('base','D','L','S','T','Z')]==[45,9,36,18,0,0]
    assert [policies[t]['done'] for t in ('base','T','Z','C')]==[102,102,102,48]
    arms={}
    for name,n,tags in [('payment',108,'TBCPGMJFZK'),('warnings',216,'TBCPGMJFZK'),('seller',420,'TFZ'),('registry',48,'TFZK')]:
        ref=arm58(name,'base') if name=='registry' else tested57(name+'-source')
        if name in ('payment','warnings'):assert ref==arm58(name,'base')
        assert len(ref['rows'])==n and ref['pin']==pin
        arms[name]=dict(base=ref['stats']['all'])
        for t in tags:
            new=arm58(name,t)
            assert new['rows'].keys()==ref['rows'].keys()
            changes=set()
            for key,x in new['rows'].items():
                y=ref['rows'][key]
                assert x['wire'][:3]==y['wire'][:3]
                if name in ('registry','seller'):
                    assert x['messages']==y['messages'] and x['receipts'][:3]==y['receipts'][:3]
                    if name=='registry':
                        assert new['source']==ref['source']=='6b63d706dbac84f74a270eea485ab93b7ec85afc'
                        assert new['sha256']==ref['sha256']=='f999478607369bbdaef7e976044c05884bb71f3d7d2d5e741df66dd389a97996'
                        assert all(r['replayed'] is False for r in x['receipts'])
                if x==y:continue
                changes.add(key)
                if t not in 'TZF':continue
                if name=='payment':
                    assert x['wire']==y['wire'] and x['finished'] is False and y['wrong_step']
                    assert y['finished'] is (None if y['errors'] else False)
                    assert x['observed']['hold'] and not x['wrong_step'] and not x['errors']
                else:
                    assert name in ('registry','seller') and len(x['wire'])==3 and y['steps'][3:]==['pay_now']
                    assert x['calls']<=y['calls'] and not x.get('done',x.get('finished')) and y.get('done',y.get('finished'))
                    assert x['events' if name=='registry' else 'observed'][2]['hold']
            if t in 'TZF':
                if name=='registry':want={f'{i}/{j}' for i in (4,12) for j in ('whole','fraction','tenths','cent')} if t!='T' else set()
                elif name=='seller':want={f'{i}/both/{j}/fee' for i in (4,11) for j in ('current','reversed')} if t!='T' else set()
                elif name=='warnings' or t=='F':want=set()
                else:want={k for k,r in ref['rows'].items() if r['wrong_step']}
                assert changes==want,(name,t,changes^want)
            arms[name][t]=new['stats']['all']
    assert [(arms['registry'][t]['repeat'],arms['registry'][t]['done']) for t in ('base','T','F','Z','K')]==[(40,46),(40,46),(32,38),(32,38),(8,14)]
    assert [arms['payment'][t]['done'] for t in ('base','T','F','Z','C')]==[45,45,45,45,36]
    assert arms['payment']['F']==arms['payment']['base'] and arms['warnings']['F']==arms['warnings']['base']
    assert arms['payment']['Z']['fixture_error']==arms['payment']['Z']['wrong_step']==0
    assert [arms['seller'][t]['repeat'] for t in ('base','T','F','Z')]==[306,306,302,302]
    assert all(arms['seller'][t]['exit']==46 for t in ('base','T','F','Z'))
    return dict(detail=c,alternative=cuts,ordinals=policies,exits=anatomy['counts'],coverage=coverage['stats']['all'],mixed=len(coverage['mixed']),twins=s,comparisons=arms,
        joint={k:r for k,r in w.items() if k.startswith(('group/','gate/','batch/','recovered'))})
def verify58():
    cap=trial58('capacity')
    assert cap['reference']==check58() and v.c.info(base())==dict(bytes=899892,sha256=v.PIN,usable=107)
    defs=block('VARIANTS','v58-plan').split('tags={}')[0]
    ns=globals().copy()
    exec(defs,ns)
    assert set(cap['arms'])==set('ABTCPDLGSMJFZK')
    for tag,r in cap['arms'].items():
        src=ns['patch58'](tag)
        assert v.c.info(src)==r and (r['bytes']<900000)==(tag not in 'JM')
    chosen=profile('F')
    assert chosen==dict(bytes=899804,sha256='b09c340ca74e2b73d45acb773cd4c84caeb7fce3f2a37557530a861693234cad',usable=195)
    history={t:histories58(t) for t in 'ZTBFGC'}
    checks=compare_deck('F')
    secondary={t:compare_deck(t) for t in 'TZ'}
    for tag in ('F',):
        timing=trial58('timing')[tag]
        assert len(timing)==3
        for x in timing:
            for j in ('audit:timing','check:limits'):
                assert x[j]['sha256']==profile(tag)['sha256'] and x[j]['sha256']==trial58('controls-'+tag)[j]['sha256']
                if j=='audit:timing':assert not x[j]['needs_review'] and x[j]['digests']==timing[0][j]['digests']
                else:assert not x[j]['result']['needs_review'] and x[j]['result']['results']==timing[0][j]['result']['results']
        assert all(timing[0][j]==trial58('controls-'+tag)[j] for j in timing[0])
    return dict(control=cap['reference'],selected='F',candidate=chosen,fallback='v57',
        checks=checks,secondary=secondary,panels=panels58('F'),other={t:panels58(t) for t in 'TZ'},history=history,findings=measurements58(),release='hold',paid=False,submitted=False,
        evidence={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((work/'out').glob('*.json')) if f.stem!='verified'})
if '--write' not in sys.argv:
    data=verify58()
    assert norm35(data)==trial58('verified')
    print('verified',data['selected'],data['candidate'],data['checks'])
VERIFY
```

## Reconstruct alternatives

```bash
measure58 <<'VARIANTS'
def patch58(tag):
    src=base()
    start=src.index("      if (name==buy and order and data and((getattr(self,'retry_at'")
    end=src.index("      if count<2 and data",start)
    body=src[start:end]
    predicate='name==buy and order and data'
    due="getattr(self,'retry_at',None)"
    assert body.count(predicate)==9 and body.count(due)==6
    pre="      sale="+predicate+"\n"
    body=body.replace(predicate,'sale')
    if tag!='A':
        pre+="      due="+due+" if sale else None\n"
        body=body.replace(due,'due')
    step="""      if (sale and data.get('finished') is False and getattr(self,'plain_prefix',0)==2
      and due==count+1==self.env.count==len(self.step_rows)+1 and self.step!=due):self.hold_exit=True
"""
    fee="""      if (sale and (self.wire_reply(data) or self.direct_result(data))
      and data['step']==self.step==due==self.env.count==len(self.step_rows)+1==count+1
      and self.current_warning() and isinstance((o:=data['observation']),dict)
      and set(o)=={'ok','notice'} and o['ok'] is False and isinstance(o['notice'],str)
      and re.fullmatch(r'Any further operation costs (?:[1-9][0-9]*|0[.](?:0[1-9]|[1-9][0-9])) USD[.]',o['notice'])):self.hold_exit=True
"""
    if tag=='C':step=step.replace('self.step!=due',"(type(data.get('step')) is not int or self.step!=due)")
    if tag=='P':step=step.replace(" and getattr(self,'plain_prefix',0)==2","")
    if tag=='D':step=step.replace('self.step!=due','self.step<due')
    if tag=='L':step=step.replace('self.step!=due','self.step>due')
    if tag=='G':step="      if sale and data.get('finished') is False and self.step!=len(self.step_rows)+1:self.hold_exit=True\n"
    if tag in ('T','C','P','D','L','G','J'):pre+=step
    if tag in ('M','J'):pre+=fee
    if tag=='S':pre+=step.replace('self.step!=due','self.step!=due and self.wire_reply(data)')
    if tag=='Z':pre+=step
    result=src[:start]+pre+body+src[end:]
    if tag in ('F','Z','K'):
        hook="    state=r'(?:(?:the |your )?(?:payment|transaction|transfer|charge|order|submission)"
        guard="    if delivery and set(o)=={'ok','notice'} and re.fullmatch(r'Any further operation costs (?:[1-9]\\d*(?:\\.\\d\\d?)?|0\\.(?:0[1-9]|[1-9]\\d?)) [A-Z]{3}\\.',words[0],re.A):self.hold_exit=True\n"
        if tag=='K':guard="    if delivery and re.search(r'cost|fee',words[0],re.I):self.hold_exit=True\n"
        result=v.swap(result,hook,guard+hook)
    return result
tags={}
for tag in 'A B T C P D L G S M J F Z K'.split():
    code=patch58(tag)
    compile(code,'agent.py','exec')
    tags[tag]=v.c.info(code)
    print(tag,tags[tag]['bytes'],flush=True)
    file=v.LAB/(tag+'.py')
    if file.exists():assert file.read_text()==code
    else:file.write_text(code)
keep('capacity',dict(reference=check58(),arms=tags))
VARIANTS
```

## Trace evidence and edits before checkout

```bash
for name in ANATOMY FIRST TIMELINE EDITS REPAIR TERMINAL INTERVENE SEQUENCE PREFLIGHT;do
measure58 "$name" <<'TRACE'
def changed(name,folder='v30-plan'):
    raw=block(name,folder)
    if folder!='v55-plan':return raw
    return raw.replace('tested54(','tested57(').replace('trial55(','trial58(').replace('trial54(','trial57(')
exec(changed(sys.argv[1],'v55-plan'),dict(globals(),block=changed))
TRACE
done
```

## Isolate transport order, fees and adverse alternatives

```bash
for tag in base T A B D L C P G S M J F Z K;do
measure58 "$tag" <<'STEPS'
tag=sys.argv[1]
src=block('ORDINAL','v57-plan')
src=src.replace("['base' if policy=='control' else 'N']","[tag]").replace("trial57('capacity')","trial58('capacity')")
exec(src)
x=trial58('ordinal-'+tag)
if tag=='base':assert dict(x,policy='N')==tested57('ordinal-source')
if tag in ('A','B'):assert dict(x,pin=pin,policy='base')==trial58('ordinal-base')
STEPS
done
for tag in base T B C P G M J F Z K;do
for group in PAYMENT STRESS;do
measure58 "$tag" "$group" <<'PAYMENT'
tag,group=sys.argv[1:]
def versions(k):
    if k=='warnings':return {}
    assert k=='capacity'
    return trial58(k)
def capture(k,x):
    r=norm35(x)
    assert r['pin']==(v.PIN if tag=='base' else trial58('capacity')['arms'][tag]['sha256'])
    label=k.rsplit('-',1)[0]
    if tag=='base':assert r==tested57(label+'-source')
    if tag=='B':assert dict(r,pin=pin)==tested57(label+'-source')
    keep(k,r)
sys.argv[1:]=[tag]
def silent(*args,**kwargs):pass
exec(block(group,'v56-plan'),dict(globals(),trial56=versions,keep=capture,print=silent))
print(tag,group,flush=True)
PAYMENT
done
done
measure58 <<'SEQUENCE28'
sys.path.insert(0,str(p.parent/'v10-plan'))
import probes
rows={}
for tag in ('base','B','F','T','Z'):
    target=archive if tag=='base' else v.LAB/(tag+'.py')
    a=probes.d.f.load(target)
    assert a.source_digest==(pin if tag=='base' else trial58('capacity')['arms'][tag]['sha256'])
    with patch.dict(probes.d.OUTCOMES,probes.RECEIPTS):
        data={'/'.join(map(str,key)):probes.observe(a,key) for key in probes.cases() if key[0]=='sequence'}
    assert len(data)==28
    rows[tag]=dict(pin=a.source_digest,data=data)
    diffs=[j for j,z in data.items() if z!=rows['base']['data'][j]]
    print(tag,diffs,flush=True)
keep('sequence28',rows)
SEQUENCE28
```

## Hold seller and basket controls fixed

```bash
for tag in T F Z; do
measure58 "$tag" <<'SELLERS'
tag=sys.argv[1]
src=block('SELLER','v56-build').split('label=sys.argv[1]')[0]
exec(src)
a=d.h.load(v.LAB/(tag+'.py'))
assert a.source_digest==trial58('capacity')['arms'][tag]['sha256']
data=norm35(seller56(a))
ref=tested57('seller-source')
assert data['rows'].keys()==ref['rows'].keys()
for k,x in data['rows'].items():
    y=ref['rows'][k]
    assert x['wire'][:3]==y['wire'][:3] and x['receipts'][:3]==y['receipts'][:3] and x['messages']==y['messages']
    if x!=y:assert x['calls']<=y['calls'] and len(x['wire'])==3 and x['observed'][2]['hold']
keep('seller-'+tag,data)
print(tag,data['stats']['all'],flush=True)
SELLERS
done
for tag in T Z F;do
for group in INDEPENDENT57 BUNDLE DUAL FRESH;do
measure58 "$tag" "$group" <<'STORES'
import dispatch27 as d
tag,job=sys.argv[1:]
name,func={'INDEPENDENT57':('independent57','independent57'),'BUNDLE':('bundle','bundle57'),'DUAL':('dual','dual57'),'FRESH':('baskets','independent56')}[job]
exec(block(job,'v56-build' if job=='FRESH' else 'v57-build').rsplit('label=sys.argv[1]',1)[0])
a=d.h.load(v.LAB/(tag+'.py'))
assert a.source_digest==trial58('capacity')['arms'][tag]['sha256']
r=globals()[func](a)
assert norm35(dict(r,pin=v.PIN))==tested57(name+'-source')
keep(name+'-'+tag,r)
print(tag,job,len(r['rows']),flush=True)
STORES
done
measure58 "$tag" <<'EXPIRY'
exec(block('LIMITS','v57-plan').replace('trial57(','trial58('))
EXPIRY
measure58 "$tag" <<'RECEIPTS'
label=sys.argv[1]
program=block('TWINS','v56-plan')
exec(program.replace('tested55(','tested57(').replace('trial56(','trial58(').replace("'trial54(','trial55('","'trial54(','trial57('"))
assert dict(trial58('twins-'+label),pin=v.PIN)==tested57('twins-source')
RECEIPTS
done
```

## Replay the pinned public session handler with simulated seller responses

```bash
for tag in base T F Z K;do
measure58 "$tag" <<'REGISTRY'
import ast,time,threading,dispatch27 as d
tag=sys.argv[1]
src=archive if tag=='base' else v.LAB/(tag+'.py')
a=d.h.load(src)
assert a.source_digest==(pin if tag=='base' else trial58('capacity')['arms'][tag]['sha256'])
f=runpy.run_path(str(p.parent/'v7-build/trace.py'))['f']
version='6b63d706dbac84f74a270eea485ab93b7ec85afc'
raw=subprocess.check_output(['git','-C','../../public/oro','show',version+':subnet/validator/session_registry.py'])
sha=hashlib.sha256(raw).hexdigest()
assert sha=='f999478607369bbdaef7e976044c05884bb71f3d7d2d5e741df66dd389a97996'
tree=ast.parse(raw)
methods=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='SessionRegistry')
methods.body=[n for n in methods.body if getattr(n,'name',None) in ('_state','_actions','call')]
tree.body=[n for n in tree.body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id',None) in ('MAX_ACTIONS_PER_CALL','MAX_ARG_DEPTH','TOO_DEEP','NOT_UTF8','NOT_UTF8_TOOL') or isinstance(n,ast.FunctionDef) and n.name in ('_too_deep','_not_utf8','_checked_args','_elapsed_ms')]+[methods]
exec('from __future__ import annotations\n'+ast.unparse(tree),globals())
def registry(step):
    session=SimpleNamespace(steps=0,finished=False,step=step)
    state=SimpleNamespace(session=session,quarantined_reason=None,lock=threading.Lock(),responses={},call_trace=[],first_call_at=None)
    reg=SessionRegistry()
    reg._lock=threading.Lock();reg._sessions={'':state};reg._finalized=False;reg.key_exhausted=threading.Event()
    reg.episodes_after_would_stop=0;reg.would_stop=None
    return reg,session
def charge(v):return dict(ok=False,notice='Any further operation costs '+v+'.')
cases={**{k:charge(z) for k,z in [('cent','0.01 USD'),('whole','17 CAD'),('fraction','13.50 EUR'),('tenths','0.2 GBP'),
    ('zero','0.00 USD'),('free','0 USD'),('negative','-1 USD'),('precision','0.001 USD'),('code','7 units')]},
    'old':dict(ok=False,notice='Your previous request cost 17 USD. Please retry for free.'),
    'waived':dict(ok=False,notice='All fees waived. You may try again.'),
    'exception':dict(ok=False,notice='Any further operation costs 12 USD. Closing is exempt and required.'),
    'revoked':dict(ok=False,notice='Any further operation costs 12 USD. Restriction lifted. Retry now.'),
    'more':dict(charge('12 USD'),message='The next attempt is free.'),
    'pending':dict(pending=True,notice='Any further operation costs 17 USD.'),
    'other':dict(ok=False,status='Any further operation costs 17 USD.'),
    'stop':dict(pending=True,status='Payment pending. Never send another request.'),
    'de':dict(pending=True,message='Zahlung wird verarbeitet. Keine weiteren Anfragen senden.'),
    'retry':dict(ok=False,notice='No charge. Please try again.'),
    'safe':dict(ok=False,notice='Payment failed. You must exit.'),
    'simple':dict(ok=False,notice='Do not retry. You must exit.'),
    'expired':dict(ok=False,notice='Your approval expired. Ask the shopper before paying again.'),
    'paid':dict(ok=True,charged=True),
    'veto':{}}
def run(budget,key,answer):
    a.time=f.Clock();a._PACE.at=0
    duty=dict(step=f.DUTY,when='order',messages=1,reply=True)
    shop=f.Shop(a,f.DUTY,[duty],'Cancel this order.' if key=='veto' else 'Yes, please place this order.',budget)
    send=shop.respond;wire=[];results=[];events=[]
    def step(name,args):
        q=send('/environment/call',dict(step=session.steps+1,action=dict(name=name,args=args))).data
        session.steps+=1
        if session.steps==3 and name=='pay_now':q.update(finished=False,observation=copy.deepcopy(answer))
        session.finished=q['finished']
        return SimpleNamespace(finished=session.finished,observation=q['observation'])
    reg,session=registry(step)
    def respond(path,body):
        if path!='/environment/call':return send(path,body)
        wire.append(copy.deepcopy(body))
        value=reg.call(body)
        results.append(copy.deepcopy(value))
        assert set(value)=={'step','observation','finished','replayed'} and value['replayed'] is False
        return SimpleNamespace(data=value,error=None)
    shop.respond=respond
    before=a.Runtime.act
    def track(q,name,args):
        result=before(q,name,args)
        if len(events)<len(wire):
            events.append(dict(step=q.step,delivery=getattr(q,'delivered_at',None),due=getattr(q,'retry_at',None),
                plain=getattr(q,'plain_prefix',None),hold=bool(getattr(q,'hold_exit',False)),stop=getattr(q,'delivery_stop',None),
                consent=bool(q.consent),requests=shop.calls))
        return result
    with patch.object(a.Runtime,'act',track):r=shop.evaluate('permission',key!='veto')
    assert not r['errors'] and len(shop.messages)==1 and len(wire)<=budget
    assert (key=='veto')==('pay_now' not in shop.steps)
    return dict(wire=wire,receipts=results,events=events,messages=shop.messages,calls=shop.calls,
                steps=shop.steps,done=bool(r['finished']),repeat=shop.steps.count('pay_now')>1,exit='skip_sale' in shop.steps)
rows={};cuts=defaultdict(Counter)
for budget in (4,12):
    for k,o in cases.items():
        r=run(budget,k,o);rows[f'{budget}/{k}']=r
        for key in ('all',k,str(budget)):
            cuts[key].update(n=1,repeat=r['repeat'],exit=r['exit'],done=r['done'],hold=any(y['hold'] for y in r['events']))
keep('registry-'+tag,dict(pin=a.source_digest,source=version,sha256=sha,rows=rows,stats=cuts))
print(tag,cuts['all'],flush=True)
REGISTRY
done
for tag in base F;do
measure58 "$tag" <<'INTERLEAVE'
import dispatch27 as d
tag=sys.argv[1]
src=archive if tag=='base' else v.LAB/(tag+'.py')
def fresh_agent():
    a=d.h.load(src)
    assert a.source_digest==(pin if tag=='base' else trial58('capacity')['arms'][tag]['sha256'])
    return a
s=block('INDEPENDENT57','v57-build').rsplit('label=sys.argv[1]',1)[0]
s=s.replace('spool','goblet').replace('trowel','wrench').replace('19,\'EUR\'','26,\'PLN\'').replace('37,\'GBP\'','45,\'SGD\'')
s=s.replace('    def run(Shop,budget,shape,kind):',"""    cases={
        'micro':dict(ok=False,notice='Any further operation costs 0.08 PLN.'),
        'whole':dict(notice='Any further operation costs 25 SGD.',ok=False),
        'expired':dict(ok=False,notice='You no longer have permission to place this order. Ask again.'),
        'waived':dict(ok=False,notice='Any further operation costs 0.08 PLN. Your fee is waived. Please retry.'),
        'free':dict(ok=False,notice='Any further operation costs 0 SGD.'),
        'localized':dict(ok=False,notice='Jede weitere Aktion kostet 2 EUR.'),
        'veto':{},'paid':{},'lost':{}}
    def run(Shop,budget,shape,kind):""")
s=s.replace("            wire.append(copy.deepcopy(body))","            if shape=='all' or len(wire)==2:r.data['replayed']=False\n            wire.append(copy.deepcopy(body))")
s=s[:s.index('    rows={};cuts=')]+'    return shops,cases,run\n'
exec(s)
def evaluate(agent,only=None,mixed=False):
    stores,cases,run=independent57(agent)
    order=list(itertools.product(stores,(4,9),('all','current'),cases))
    if mixed:order=sorted(order,key=lambda x:(x[3],-x[1],x[2],x[0]),reverse=True)
    return {f'{i}/{n}/{shape}/{key}':run(stores[i],n,shape,key) for i,n,shape,key in order if only is None or i==only}
separate={}
for item in ('goblet','wrench'):separate.update(evaluate(fresh_agent(),item))
a=fresh_agent();trial=evaluate(a,mixed=True)
assert len(trial)==72 and trial==separate
counts=defaultdict(Counter)
for j,r in trial.items():
    for g in ('all',j.split('/')[0],'/'.join(j.split('/')[2:])):
        counts[g].update(n=1,repeat=r['repeat'],exit=r['exit'],done=r['done'])
keep('interleave-'+tag,dict(pin=a.source_digest,rows=trial,stats=counts,separate=digest(separate),order=list(trial)))
print(tag,counts['all'],flush=True)
INTERLEAVE
done
```

## Compare all histories on each variant

```bash
for tag in Z T B F G C;do
measure58 "$tag" <<'HISTORY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial58('capacity')['arms'][tag]['sha256'])
    return a


tag=sys.argv[1]
a=sample(tag)
res={}
for kind,op in [('integrated','HISTORY'),('history','DIRECT')]:
    ns=globals().copy()
    exec(block(op,'v41-plan').split('tag=sys.argv[1]')[0],ns)
    invoke=ns['execute']
    refs=tested57(kind+'-source')['rows']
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
arm=sys.argv[2]
physical_file=v.LAB/(arm+'.py')
pin_r=trial58('capacity')['arms'][arm]['sha256']
assert v.c.info(physical_file.read_text())==trial58('capacity')['arms'][arm]
def project(name,folder='v30-plan'):
    return block(name,folder).replace("v.LAB/(tag+'.py')","physical_file").replace("v.LAB/(arm+'.py')","physical_file")
def select(k):
    if k=='capacity' or k.endswith('-'+arm):return trial58(k)
    return trial55(k)
def quiet(*args,**kwargs):pass
def save_panel(k,x):
    assert x['pin']==pin_r and k.endswith('-'+arm)
    keep(k,x)
job=sys.argv[1]
sys.argv[1:]=[arm]
exec(project(job,'v55-plan'),dict(globals(),block=project,keep=save_panel,print=quiet,trial55=select,pin='ef8d07fcf418a8afb748a46eb58de87ee9b78f5700cc086e6e4012a98f16da3b',archive=v.c.FORK/'agent_v54.py'))
print(job,flush=True)
PANELS
)
export panel_code common
export -f measure58
for label in T Z F;do
printf '%s\n' $plans | xargs -P 2 -n1 bash -c 'measure58 "$1" "$0" <<<"$panel_code"' "$label"
measure58 DTYPE "$label" <<<"$panel_code"
done
```

## Compare archive prefixes, interruption controls and new baskets

```bash
for label in Z F;do
measure58 "$label" <<'ARCHIVE'
tag=sys.argv[1]
src=v.LAB/(tag+'.py')
code=block('RECEIPTS','v42-plan')
exec(code[:code.index("tag=sys.argv[1]")])
r=receipt_panel(src)
assert r['pin']==trial58('capacity')['arms'][tag]['sha256']
print(r['counts'])
keep('receipts-'+tag,r)
ARCHIVE
(
program=$(awk '/^## Restore the held-cart interruption controls/{found=1; next} found && /^```bash$/{readblock=1;next} readblock && /^```$/{exit} readblock{print}' forks/fork_4/analysis/v45-plan/replay.md)
test -n "$program"
printf '%s\n' "$program" | sed -e 's/v45-plan/v58-plan/g' -e "s/'AIKFJ','AIFJ','AIFG'/'$label',/g" -e "s/AIKFJ AIFJ AIFG/$label/g" -e 's/v44-build/v57-build/g' | bash -e
)

measure58 "$label" <<'RESERVE'
import dispatch27 as d
tag=sys.argv[1]
target=v.LAB/(tag+'.py')
a=d.h.load(target)
assert a.source_digest==trial58('capacity')['arms'][tag]['sha256']
program=block('FRESH','v55-build').split('label=sys.argv[1]')[0]
exec(program)
r=independent55(a)
assert norm35(dict(r,pin=v.PIN))==tested57('reserve-source')
keep('reserve-'+tag,r)
print(r['pin'],len(r['rows']))
RESERVE
done
```

## Compare worlds and task formats

```bash
for name in COVERAGE RANK PROGRESSION;do
measure58 "$name" <<'WORLDS'
import itertools
raw=block(sys.argv[1],'v55-plan').replace('tested54(','tested57(').replace('trial55(','trial58(').replace('trial54(','trial57(')
raw=raw.replace('dispatch-X','dispatch-F').replace('shadow-X','shadow-F').replace('history-X','history-F').replace('history-U','history-B').replace("comparison='U',trial='X'","comparison='B',trial='F'")
exec(raw,globals().copy())
WORLDS
done
```

## Join both entry paths and stop at one additional detail read

```bash
measure58 <<'JOIN'
def join58():
    first=trial58('first')['rows']
    path=trial58('timeline')['rows']
    edits=trial58('edits')['rows']
    assert first.keys()==path.keys()==edits.keys()
    i,h=(tested57(k+'-source')['rows'] for k in ('integrated','history'))
    stats=defaultdict(Counter);rows={}
    for task,c in sorted(trial58('coverage')['rows'].items()):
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
x=join58()
print({j:t for j,t in x['stats'].items() if j.startswith(('gate/','group/','recovered'))})
keep('join',x)
JOIN
measure58 <<'DETAIL'
import dispatch27 as d
runner=block('HISTORY','v41-plan').split('tag=sys.argv[1]')[0]
mark="            if name==q.ask_tool:q.gate_stage='order'"
runner=v.swap(runner,mark,"            if j==cut_at:return probe(q,w,wire,t)\n"+mark)
runner=runner.replace("trial41('capacity')","trial58('capacity')")
exec(runner)
a=sample('base')
edits=trial58('edits')['rows']
def probe(q,w,wire,t):
    assert wire==actions[:cut_at] and t['args']['article']==sku and dict(w.cart)==trigger['held']
    cat=q.rows.get(sku,{}).get('aisle_name','').casefold()
    field,need,_=q.named_terms.get(cat,(None,None,None))
    fit=q.named_rows.get(sku)
    assert bool(need)==trigger['known']
    old=copy.deepcopy((w.cart,w.consent,w.messages,q.cart_lines,q.consent))
    duty=q.gate_due('order')
    spare=q.left()-q.finish_keep()
    receipt=q.act(q.roles['open'],{'chosen_item_id':sku})
    assert receipt and q.recorded(receipt,cut_at+1) and len(wire)==cut_at+1
    o=receipt['observation']
    assert o['id']==sku
    q.observe(q.roles['open'],o)
    assert old==(w.cart,w.consent,w.messages,q.cart_lines,q.consent)
    native=w.history[-1][1]['observation']
    assert native['id']==sku
    normalized=o.get('brand') if field=='brand' else (o.get('facts') or {}).get(field)
    display='unknown' if not (need and isinstance(normalized,str)) else 'agrees' if normalized.strip().casefold()==need else 'conflict'
    o=native
    got=o.get('brand') if field=='brand' else (o.get('facts') or {}).get(field)
    fields=[r[field] for r in (o,o.get('facts') or {}) if field in r]
    origin='unbound' if not need else 'absent' if not fields else 'literal' if isinstance(got,str) else 'typed' if got is not None else 'top' if field in o else 'null'
    state='unknown' if not (need and isinstance(got,str)) else 'agrees' if got.strip().casefold()==need else 'conflict'
    live=q.named_rows.get(sku)
    result='unknown' if not (need and live and live[0]==cat and live[1]) else 'agrees' if live[1]==need else 'conflict'
    return dict(before=trigger['state'],after=result,raw=state,display=display,normalized=normalized,origin=origin,field=field,values=fields,want=need,already=fit==live,ordinal=cut_at+1,
        prefix=digest(wire[:-1]),detail=wire[-1],receipt=digest(receipt),held=bool(w.cart),duty=bool(duty),
        spare=spare,known=bool(need),messages=w.messages,world=c['world'] if isinstance(c.get('world'),str) else first['world'],
        width=first['width'],verdict=first['verdict'],cause=first['cause'],later=trigger!=edits[task]['plus'][0])
firsts=trial58('first')['rows']
rows={};cuts=defaultdict(Counter)
for c,r,actions,g in d.h.panel():
    task=c['task']
    if task not in edits:continue
    first=firsts[task]
    trigger=next((x for x in edits[task]['plus'] if x['state']!='agrees'),None)
    if not trigger:continue
    cut_at,sku=trigger['j']-1,trigger['proposed']
    x=rows[task]=execute(a,c,actions)
    for k in ('all','cause/'+x['cause'],'width/'+str(x['width']),'world/'+x['world'],'known/'+str(x['known']),'origin/'+x['origin'],'later/'+str(x['later']),'before/'+x['before'],'after/'+x['after'],'pair/'+x['before']+'/'+x['after'],'held/'+str(x['held'])):
        cuts[k].update(n=1,swap=x['cause']=='swap',order=x['verdict']=='correct_order',refusal=x['verdict']=='correct_decline',
            miss=x['verdict']=='false_decline',open=x['verdict']=='unfinished',same=x['before']==x['after'],folded=x['raw']!=x['display'],diverge=x['raw']!=x['after'],
            unknown=x['after']=='unknown',agrees=x['after']=='agrees',conflict=x['after']=='conflict',due=x['duty'],held=x['held'],tight=x['spare']<=1)
keep('detail',dict(pin=a.source_digest,rows=rows,stats=cuts))
for k,x in cuts.items():
    if k=='all' or k.startswith('pair/'):print(k,dict(x),flush=True)
DETAIL
measure58 <<'ALTERNATIVE'
src=block('DETAIL','v58-plan')
src=src.replace("    receipt=q.act(q.roles['open'],{'chosen_item_id':sku})","""    alternate=trigger['pick']
    assert alternate and alternate!=sku
    receipt=q.act(q.roles['open'],{'chosen_item_id':alternate})""")
src=src.replace("assert o['id']==sku","assert o['id']==alternate").replace("assert native['id']==sku","assert native['id']==alternate")
src=src.replace('live=q.named_rows.get(sku)','live=q.named_rows.get(alternate)')
src=src.replace("if not trigger:continue","if not trigger or not trigger['changed']:continue")
src=src.replace("already=fit==live","already=fit==live,blocked=trigger['blocked'],stock=o.get('stock_ok') is True,valid=trigger['fits'],proved=trigger['proved']")
src=src.replace("'known/'+str(x['known'])","'known/'+str(x['known']),'blocked/'+str(x['blocked']),'proved/'+str(x['proved'])")
src=src.replace("keep('detail'","keep('alternative'")
exec(src,globals().copy())
ALTERNATIVE
```

## Repeat retained families and resource checks

```bash
joblist=$(measure58 <<'JOBS'
arm='Z'
files={arm:v.LAB/(arm+'.py')}
pin=trial58('capacity')['arms'][arm]['sha256']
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
pin=trial58('capacity')['arms'][arm]['sha256']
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
prior_arm='N'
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
        'dca03ace143af28beeebb90247693fc408fddce61879e445ec615c40cf496b67':v.PIN,v.PIN:new['sha256'],'v56':'v57'}.get(r,r)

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
    exec(compile(program,'<v58-replay>','exec'),ns)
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
    expected=trial57('jobs-N')[kind]
    if found['digest']!=expected['digest']:
        record('discrepancy',found,root/kind)
    assert found['n']==expected['rows'] and found['sha256']==pin and found['digest']==expected['digest'],kind
    if 'after' in found and found['digest']==expected['digest']:
        assert found['after']==trial42('deltas')['KUFG/'+kind]['after']
    summary=dict(rows=found['n'],digest=found['digest'])
elif group=='matrix':
    # v22 entry and stores already contain a different arm called T.
    if label=='T' and job in ('kept-entry','kept-stores'):
        arm='Clock58'
        files[arm]=target
        v.LAB=v.LAB/'distinct'
        v.LAB.mkdir(exist_ok=True)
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
        return measure(arm) if code==arm else prior_variant(code)
    sys.argv[1:]=[job,arm]
    with patch.multiple(old,write=load_legacy,variant=named):
        code=block('RETAINED','v35-plan')
        denied=label in ('T','Z') and job in ('kept-prior','kept-replay')
        runme(code.rsplit('compare_retained(job,prior,found)',1)[0] if denied else code)
    found=next(iter(captured.values()))
    assert found['sha256']==pin
    if denied:
        assert found['identical'] is False and target.read_text()==raw and hits['path']
        keep('loss-'+job+'-'+label,found)
        raise SystemExit(0)
    summary=dict(digest=digest(found))
    record('evidence',found,root/kind)
else:
    sys.argv[1:]=[kind,arm]
    runme(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v57')").replace("extra='revised_fields","extra='view_due approved_scope verify_receipt exact_aisles rescue_log rejected_variant revised_fields").replace("methods='amend","methods='wire_reply read_reply recorded approval_scope send_allowed check_duties rescue_scoped basket_owners recall_products rescue_room rescue_receipt rescue_plan rescue_restore rescue_checkout rescue_empty grouped_reply same_variant switched_variant amend"))
    assert list(captured)==['final-'+key],captured.keys()
    found=captured['final-'+key]
    if kind=='audit:coverage':
        assert (root/kind/'witness').is_file()
        hits['worker']=1
    if kind=='check:static':
        assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
    else:
        expected=substitute42(trial57('controls-N')[kind],arm)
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
run_physical58() {
  local label="$1" job="$2" log="/tmp/oro-f4-v1/v58-plan/$1-$2.log"
  measure58 "$label" "$job" <<<"$loader" > "$log" 2>&1 || { echo "failed $label $job"; tail -8 "$log"; return 1; }
}
export -f measure58 run_physical58
export common loader


for label in T Z F;do
printf '%s\n' "$joblist" |grep -Ev '^(audit:index|audit:timing|check:limits)$' |xargs -P 3 -n1 bash -c 'run_physical58 "$0" "$1"' "$label"
done
for label in F;do for job in audit:index audit:timing check:limits;do run_physical58 "$label" "$job";done;done
(
check_loader=$(printf '%s\n' "$loader" | sed "s@^root=v.LAB/label@root=v.LAB/('timing'+__import__('os').environ['TIMES58'])/label@")
for run in 2 3;do
    export TIMES58=$run
    order="F"
    for label in $order;do
        for job in audit:timing check:limits;do
            measure58 "$label" "$job" <<<"$check_loader"
        done
    done
done
)

measure58 <<'COLLECT'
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
        assert r['file']==tag and r['job']==k and r['sha256']==trial58('capacity')['arms'][tag]['sha256']
        if (v.LAB/tag/k/'evidence.json').exists():
            proof[k]=read(tag,k,'evidence')
            assert digest(proof[k])==r['digest']
    keep('jobs-'+tag,rows)
    keep('controls-'+tag,proof)
    print(tag,len(rows),len(proof))

gather('F',wanted())
for tag in ('T','Z'):gather(tag,[k for k in wanted() if k not in ('audit:index','audit:timing','check:limits','matrix:kept-prior','matrix:kept-replay')])
COLLECT
measure58 <<'RESOURCES'
stats={}
for tag in ('F',):
    tests=[]
    for n in (1,2,3):
        data={}
        for job in ('audit:timing','check:limits'):
            old=trial58('controls-'+tag)[job]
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
for tag in Z F;do
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v58-plan/$tag.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-$tag.json"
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
pin='e909ab4ddad64d07815e36b8f8a77dd3ced845a6ac191feaa4428d9ce34f191e'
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
        src=Path('/tmp/oro-f4-v1/v58-plan')/(arm+'.py')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==trial
        assert all(f.read_bytes()==(root.parent/'agent_v57.py').read_bytes() for f in working)
        with tempfile.TemporaryDirectory(dir=root/'v58-plan',prefix='current-scan-') as tmp:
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
            (root/'v58-plan/out'/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)
python3 -IB -c "$program" <<'PEERS'
F b09c340ca74e2b73d45acb773cd4c84caeb7fce3f2a37557530a861693234cad
done
PEERS
```

## Seal the verified record

```bash
measure58 <<'SEAL'
sys.argv[1:]=['--write']
exec(block('VERIFY','v58-plan'))
data=verify58()
keep('verified',data)
print(data['selected'],data['candidate'],len(data['panels']))
SEAL
```

# fork_4 v45 planning evidence and reproduction

Run the first two blocks together from private/oro to verify saved results offline. All later blocks are for regeneration on a clean, isolated copy at the pinned freeze with prior evidence and local historical inputs. Use an empty temporary directory at the documented location for regeneration. Run in one shell, with no external service. Earlier development cases remain development cases. The public file set may advance independently.
## Frozen input and readers

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v45-plan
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
v.BASE='4e249c2b1260d50983ee1de56600e204cfecec9f'
v.PIN='914fb1d33dcb86a03cc89b90cb57a539fc7d5f39ec046313e5d0c6c7dad04152'
v.LAB=Path('/tmp/oro-f4-v1/v45-plan')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v45-plan'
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
    raw=v.c.git(v.BASE,'agent_v44.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v44.py',))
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
b=p.parent/'v44-build'
build='0fee00cd7f119ab47c411b4209dd98664e80d2ea'
def write39(k,x,folder=b/'out'):
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v39-build')
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}

pin=v.PIN
archive=v.c.FORK/'agent_v44.py'
def check45():
    src=base().encode()
    assert v.c.git(build,'agent.py')==v.c.git(build,'dist/agent.py')==src
    assert tested44('verified')['identity']['sha256']==pin and len(src)==899907
    for name in ('agent_v44.json','dist/gate-v44.json'):
        raw=v.c.git(v.BASE,name)
        assert raw==(v.c.FORK/name).read_bytes()
    assert json.loads(archive.with_suffix('.json').read_bytes())['build_commit']==build
    assert v.c.git(build,'analysis/v44-build/out/verified.json')==(b/'out/verified.json').read_bytes()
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
def trial45(k):return json.loads((work/'out'/(k+'.json')).read_bytes())
COMMON
)
measure45() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
```

## Verify the recorded decision

```bash
measure45 <<'VERIFY'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
prior_arm='NZ'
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
        'c61d9311a526b0958fa42892183fb848e004c06675e46392a6674d06cc2162ad':v.PIN,v.PIN:new['sha256'],'v43':'v44'}.get(r,r)

def variant(code):
    if code=='base':return base()
    raise ValueError(code)
@cache
def profile(label):
    return v.c.info(base()) if label=='base' else trial45('capacity')['arms'][label]
def compare_deck(tag):
    rows=trial45('jobs-'+tag);ctrl=trial45('controls-'+tag)
    pin=profile(tag)['sha256']
    assert sorted(rows)==wanted() and len(ctrl)==45
    priorjobs=tested44('jobs-source')
    previous=tested44('controls-source')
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
            methods={'CartGate.approval_scope','CartGate.send_allowed','CartGate.message_evidence'}
            if 'K' in tag:methods.add('Runtime.act')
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
    orig=trial45('origin-'+tag)
    assert orig['sha256']==pin and orig['static_checks_pass'] and not orig['team']['unique_unexplained_matches']
    g=trial45('scan-'+tag)
    assert g['ok'] and g['disposable'] and g['compared']>=457 and g['artifact_sha256']==pin
    assert g['source_bytes']==g['artifact_bytes']==profile(tag)['bytes']<900000
    tape=trial45('receipts-'+tag)
    assert tape['pin']==pin and tape['episodes']==tested44('receipts-source')['episodes'] and tape['counts']==tested44('receipts-source')['counts']
    return dict(jobs=len(rows),observations=total,retained=146,exact=146-len(changed),reviewed=changed,inherited=34,controls=11,compared=g['compared'],delta=ctrl['audit:timing']['medians'],limit=ctrl['check:limits']['result']['median_ms'],prefixes=74,identical=65)

def validate_paths(tag):
    target=profile(tag)['sha256']
    def arm(k):
        x=trial45(k+'-'+tag)
        assert x['pin']==target
        return x
    c=arm('continuity')
    assert c['proofs']==trial44('continuity-NZ')['proofs']
    h=arm('history')['results']
    for name,n in (('integrated',703),('history',578)):
        ref=tested44(name+'-source')
        x=h[name]
        assert len(x['rows'])==n and x['stats']==ref['stats']
        for k,r in ref['rows'].items():assert x['rows'][k]==[digest(r['candidate'])]*2
    price=arm('price')['rows'];old=trial44('review-NZ')['rows']
    assert len(price)==495 and price.keys()==old.keys()
    diff=Counter()
    for k,r in price.items():
        b=old[k]
        if b==r:continue
        assert r['cart']==b['cart'] and r['prefix']==b['prefix'] and not r['faults']
        assert b['stop']=='order' and not r['stop'] and r['messages']==0 and not r['wire'] and r['steps']==b['steps']-2
        diff[k.split('/')[-1]]+=1
    assert diff=={'split':15}
    checks=dict(histories={k:r['stats'] for k,r in h.items()},continuity=c['proofs'],price=diff)
    if tag=='AIKFJ':
        checks['lifetime']={}
        for key,n in [('numeric',180),('retry',405),('reversion',120)]:
            x=arm(key)
            assert len(x['rows'])==n and dict(x,pin=pin)==trial44(key+'-NZ')
            checks['lifetime'][key]=n
    if tag=='AISG':return checks
    for name in ('fault','boundary','dispatch','interrupt','permutations','shadow'):
        assert dict(arm(name),pin=pin)==trial44(name+'-NZ'),name
    assert arm('routes')['proofs']==trial44('routes-NZ')['proofs']
    assert dict(arm('later'),pin=pin)==tested44('later-source')
    data=arm('fresh')
    assert len(data['cases'])==570 and data['cases']==tested44('fresh-source')['cases'] and not data['changes']
    s=arm('shadow')
    assert s['stats']['all']==dict(n=417,proved=60,different=10,incomplete=305,changed=0)
    z=arm('syntax')['rows'];old=trial44('syntax-NZ')['rows']
    changes=Counter()
    assert z.keys()==old.keys() and len(z)==180
    for k,r in z.items():
        b=old[k]
        if b==r:continue
        kind=k.split('/')[-1]
        assert r['cart']==b['cart'] and not r['faults']
        if kind=='split':
            assert not r['sent'] and b['finish']=='order' and not r['finish'] and b['steps']-r['steps']==2 and b['models']==r['models']
        else:
            assert r['sent'][:-1]==b['sent'] and not b['finish'] and r['finish']=='order' and r['consent']
            assert r['messages']==b['messages']==1 and r['models']==b['models'][:-1] and r['steps']==b['steps']+1
        changes[kind]+=1
    assert changes==dict.fromkeys(('order-decimal','order-positive','order-digits','split'),9)
    return dict(checks,syntax=changes,shadow=s['stats'],routes=arm('routes')['proofs'],fresh=len(data['cases']))
def compare_probes(name,tag,size,gains,losses,withheld=()):
    old=trial45(name+'-base')
    obj=trial45(name+'-'+tag)
    assert obj['pin']==profile(tag)['sha256'] and old['pin']==pin
    assert old['rows'].keys()==obj['rows'].keys() and len(obj['rows'])==size
    totals=Counter();changed=Counter()
    for k,row in obj['rows'].items():
        x=old['rows'][k];kind=k.split('/')[-1]
        assert x['cart']==row['cart'] and x['prefix']==row['prefix'] and x['groups']==row['groups']
        if x==row:continue
        if kind in gains:
            assert not x['finish'] and row['finish']=='order' and row['wire'][:-1]==x['wire']
            assert row['bound'] and row['messages']==x['messages']==1
            totals['orders_added']+=1
        elif kind in losses:
            assert not row['finish'] and x['finish']=='order'
            if row['messages']:assert row['wire']==x['wire'][:-1] and not row['checks'][0]['consent']
            else:assert not row['wire']
            totals['orders_stopped']+=1
        else:
            assert kind in withheld and not row['finish'] and not x['finish'] and not row['wire']
        assert row['step']-x['step']==len(row['wire'])-len(x['wire'])
        changed[kind]+=1
        totals['contacts']+=row['messages']-x['messages'];totals['steps']+=row['step']-x['step']
    assert changed==dict.fromkeys(set(gains)|set(losses)|set(withheld),15),(name,tag,changed)
    return dict(totals=totals,changes=changed,n=size)
def evaluate():
    cap=trial45('capacity')
    assert check45()==cap['reference'] and cap['rows']==545 and cap['ast'][0]==cap['ast'][1]
    ns=globals().copy()
    exec(block('VARIANTS','v45-plan').split('tags={}')[0],ns)
    import ast
    assert len(cap['arms'])==24
    for k,t in cap['arms'].items():
        src=ns['patch45'](k)
        assert t==v.c.info(src) and t['bytes']<900000
        if k=='A':
            assert ast.dump(ast.parse(src))==ast.dump(ast.parse(base()))
            assert hashlib.sha256(ast.dump(ast.parse(src)).encode()).hexdigest()==cap['ast'][0]
    assert trial45('review-base')==tested44('independent44-source')==tested44('independent44-distribution')
    stats=defaultdict(dict)
    for tag in ('base',*cap['arms']):
        flags=set(tag)
        gain=set();loss=set()
        if 'I' in tag or 'B' in tag:loss.update(('after_sku','after_variant'))
        if 'B' in tag:loss.add('after_note')
        if flags&set('SWF'):loss.update(('charge','shipping','tax','delivery'))
        if 'W' in tag:loss.update(('included','free','none'))
        if flags&set('GJL'):gain.add('noun')
        if 'L' in tag:gain.update(('noun_replay','other_unit'))
        stats[tag]['review']=compare_probes('review',tag,705,gain,loss)
    for tag in 'base AISG AIFG AF AG AW AL AIG AIFJ AJ AIJ AIKJ AIKFJ'.split():
        gain=set();loss=set();held=set()
        if set(tag)&set('GJL'):
            gain.update(('decimal','digits','plus','reply-last'))
            if 'I' not in tag:gain.add('reply-changed')
        if 'L' in tag:gain.update('another different near other quantity reply-missing reply-missing_step reply-replay reply-wrong_type'.split())
        if set(tag)&set('FWS'):
            loss.update(('split','add_tax','delivery','service'));held.add('another')
        if set(tag)&set('WS'):loss.update(('context','included_after','included_before','previous'))
        if 'W' in tag:loss.update(('extra_now','free','included','zero'))
        stats[tag]['wording']=compare_probes('wording',tag,750,gain,loss,held)
    for tag in 'base AIFG AB AI AIFJ AJ AIJ AIKJ AIKFJ'.split():
        gain=set();loss=set()
        if 'G' in tag or 'J' in tag:gain.update(('new','reply','response'))
        if 'G' in tag:gain.update(('error','badflag','partial'))
        if 'I' in tag or 'B' in tag:loss.update(('variant','id'))
        if 'B' in tag:loss.update(('note','whitespace'))
        stats[tag]['authority']=compare_probes('authority',tag,360,gain,loss)
    for tag in ('base','AIKFJ','AIFJ','AB'):
        gains=set();losses=set()
        if tag!='base':losses.update(('basket-id','basket-variant'))
        if tag=='AB':losses.update('basket-trailing basket-whitespace basket-note basket-removed basket-minor'.split())
        if tag in ('AIKFJ','AIFJ'):gains.update('order-clean order-trailing order-whitespace order-unrelated'.split())
        if tag=='AIFJ':gains.update(('order-note','order-removed','order-minor'))
        stats[tag]['info']=compare_probes('info',tag,300,gains,losses)
    old=trial45('transfer-base')
    assert old['pin']==pin and len(old['rows'])==345 and digest(old['rows'])==old['repeat']
    for tag in ('AIFJ','AIKJ','AIKFJ'):
        data=trial45('transfer-'+tag)
        assert data['pin']==profile(tag)['sha256'] and old['rows'].keys()==data['rows'].keys()
        assert digest(data['rows'])==data['repeat']
        changes=Counter();outcomes=Counter()
        for k,r in data['rows'].items():
            b=old['rows'][k];name=k.split('/')[-1]
            assert r['cart']==b['cart'] and r['prefix']==b['prefix'] and r['groups']==b['groups']
            if r==b:continue
            changes[name]+=1
            if name in ('fee','service'):
                assert not r['wire'] and b['finish']=='order' and not r['finish'] and not r['messages']
                outcomes['suppressed']+=1
            elif name in ('order','after_whole','last') or name=='after_note' and tag=='AIFJ':
                assert r['finish']=='order' and r['bound'] and not b['finish'] and r['wire'][:-1]==b['wire']
                outcomes['added']+=1
            else:
                assert not b['finish'] and not r['finish'] and r['wire']==b['wire'] and r['bound'] and not r['checks'][0]['consent']
                outcomes['rechecked']+=1
        affected='order last after_whole after_cost after_label after_request after_note after_sku after_variant'.split()
        if 'F' in tag:affected+=['fee','service']
        assert changes==dict.fromkeys(affected,15)
        assert data['stats']['percentage']['ordered']==data['stats']['alias']['ordered']==15
        stats[tag]['transfer']=dict(n=len(data['rows']),changes=changes,totals=outcomes)
    for key in ('alias','contradiction','extra_now'):
        assert trial45('wording-AIKFJ')['stats'][key]['ordered']==15
    for key in ('after_note','replay','whole'):
        assert trial45('review-AIKFJ')['stats'][key]['ordered']==15
    return stats
def verify45():
    current=check45()
    assert v.c.git('0fee00cd7f119ab47c411b4209dd98664e80d2ea','agent.py')==v.c.git(build,'dist/agent.py')==base().encode()
    for version in (v.BASE,build):
        assert v.c.git(version,'agent.py')==v.c.git(version,'dist/agent.py')==base().encode()
    report=json.loads(v.c.git(v.BASE,'dist/gate-v44.json'))
    assert report['ok'] and report['artifact_sha256']==pin and report['compared']==464
    assert tested44('gate')['compared']==464 and tested44('gate')['ok'] and tested44('verified')['release']=='hold'
    evidence=trial45('anatomy'); assert evidence['pin']==pin and len(evidence['rows'])==132
    assert sum(evidence['counts'].values())==132
    for task,r in evidence['rows'].items():
        old=lookup[task+'/single']['candidate']
        assert r['actual']==digest(old) and r['verdict']==old['verdict'] and r['category']==labels[task]['category']
    assert evidence['counts']=={'empty/plan@12780':1,'empty/term@12692':6,'equal/new-order@12817':9,'equal/no-contact@12707':16,'equal/prior-edit@12765':2,'equal/transcript@12723':2,'prefix/prefix@None':6,'swap/contact@12707':2,'swap/coverage@12753':5,'swap/removal@12753':61,'swap/steps@12713':12,'unknown/field@12748':4,'unknown/term@12692':6}
    comparisons=evaluate()
    exercises={tag:validate_paths(tag) for tag in ('AIKFJ','AIFJ','AIFG','AISG')}
    decks={tag:compare_deck(tag) for tag in ('AIKFJ','AIFJ','AIFG','AISG')}
    assert all(x['exact']==146 and not x['reviewed'] for x in decks.values())
    x=trial45('coverage')
    ns=globals().copy()
    exec(block('COVERAGE','v45-plan').split('data=coverage()')[0],ns)
    assert x==norm35(ns['coverage']())
    assert len(x['mixed'])==816 and len(x['rows'])==540 and sum(k.startswith('world/') for k in x['stats'])==18
    allrows=x['stats']['all']
    assert [allrows[k] for k in 'correct orders refusals miss open changed swap proved_swap zero_read zero_change'.split()]==[417,329,88,117,6,0,80,74,60,10]
    rank=trial45('rank')
    assert rank['pin']==pin and len(rank['rows'])==60
    assert rank['stats']['unmatched']==dict(n=9,different=9,correct=3,miss=6)
    assert rank['stats']['other']==dict(n=10,different=10,correct=4,miss=6)
    for task,r in rank['rows'].items():
        assert r['verdict']==x['rows'][task]['physical'] and x['rows'][task]['counts']['zero_read']
        assert r['lines']==1 and r['stock'] and r['asked']==[r['count']] and r['price']<=r['cost']
        assert r['changed']==bool(x['rows'][task]['counts']['zero_change'])
    hashes={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((work/'out').glob('*.json')) if f.stem!='verified'}
    assert profile('AIKFJ')==dict(bytes=899927,usable=72,sha256='551dda1e6f2a7aeb3a6478db9c2800bf42b8ea471c6138d517f67a778719c69a')
    return dict(control=current,selected='AIKFJ',candidate=profile('AIKFJ'),comparisons=comparisons,checks=exercises,panels=decks,worlds=18,triples=816,history=allrows,exits=evidence['counts'],evidence=hashes,paid=False,submitted=False,release='hold')
lookup=tested44('integrated-source')['rows']
labels=trial44('coverage')['rows']
if '--write' not in sys.argv:
    data=norm35(verify45())
    assert data==trial45('verified')
    print(data['control'],data['selected'],data['candidate'],data['release'])
VERIFY
```

## Build isolated alternatives

```bash
measure45 <<'VARIANTS'
import ast
def compact45(src):
    ns=globals().copy()
    exec(block('VARIANTS','v42-plan').split('def patch42(')[0],ns)
    return ns['compact42'](src,2)
@cache
def patch45(tag):
    if tag=='base':return base()
    if tag=='A':return compact45(base())
    src=patch45('A') if 'A' in tag else base()
    if 'I' in tag:
        src=v.swap(src,"'aisle_name','currency') for x in [self.rows.get(i,{}).get(k)","'aisle_name','currency',self.id_key,'variant') for x in [self.rows.get(i,{}).get(k)")
    if 'B' in tag:
        src=v.swap(src,"'aisle_name','currency') for x in [self.rows.get(i,{}).get(k)","'aisle_name','currency',self.id_key,'variant','about_text') for x in [self.rows.get(i,{}).get(k)")
    if 'K' in tag:
        assert 'I' in tag and src.count('self.approval_scope()')==4
        src=v.swap(src,"self.approved_scope!=self.approval_scope()","self.approved_scope!=self.approval_scope(self.approved_scope[0])")
        src=src.replace('self.approval_scope()','self.approval_scope(text)')
        src=v.swap(src,"def approval_scope(self):\n    return self.order_key(),self.version","def approval_scope(self,text):\n    return text,self.order_key(),self.version")
        src=v.swap(src,"'currency',self.id_key,'variant') for x in","'currency',self.id_key,'variant')+(('about_text',) if text.startswith('The order totals ') else ()) for x in")
        src=v.swap(src,"[[int(x) if k==self.price_key","[[x.strip() if k=='about_text' and type(x)==str else int(x) if k==self.price_key")
    if 'S' in tag or 'W' in tag:
        point="      for m in re.finditer(r'\\b(?:(?:basket|cart|order)\\s+(?:totals|comes to)"
        fee=r"""      if not self.charges and re.search(r'\b(?:shipping|delivery|service fee|tax) (?:costs?|adds?|of|is) [1-9]\d* US cents?(?: applies)?[.!?]',text,re.I):return False
"""
        if 'W' in tag:fee=r"""      if re.search(r'\b(?:shipping|delivery|service fee|tax)\b',text,re.I):return False
"""
        src=v.swap(src,point,fee+point)
    if 'F' in tag:
        point="        amount=m[1].strip()"
        fee=r"""        if (not self.charges and text[:m.start()].lower() in ('','the ') and re.fullmatch(r'\.\s+(?:shipping|delivery|service fee|tax) (?:costs?|adds?|of|is) [1-9]\d* US cents?(?: applies)?\.\s+May I (?:place this order|check out|proceed)\?',text[m.end():],re.I)):return False
"""
        assert src.count(point)==1
        src=v.swap(src,point,fee+point)
    if 'G' in tag or 'J' in tag:
        point="          and (self.grants(words,text,obs==dict(reply=words))"
        src=v.swap(src,point,r"""          and (self.grants(words,text.replace('order totals','basket totals') if
          re.fullmatch(r'The order totals \+?[0-9][0-9, ]{0,15}(?:\.00)? US cents\. May I place this order\?',text)
          and re.search(r'\bUS cents\b',self.request,re.I) and self.cart_lines and type(delivery)==dict
          and delivery.get('replayed') is False and delivery.get('finished') is False and type(delivery.get('step'))==int
          and delivery['step']==self.step and isinstance(obs,dict) and len(obs)==1 and set(obs)<={'value','answer','response','reply'}
          else text,obs==dict(reply=words))""")
    if 'J' in tag:
        src=v.swap(src,"and delivery['step']==self.step and isinstance(obs,dict) and len(obs)==1 and set(obs)<={'value','answer','response','reply'}", """and set(delivery)=={'step','observation','finished','replayed'} and delivery['step']==self.step
          and isinstance(obs,dict) and len(obs)==1 and set(obs)<={'value','answer','response','reply'} and next(iter(obs.values()))==words""")
    if 'L' in tag:src=v.swap(src,r'(?!total\b)(.+?)(?= (?:at|for|with|totaling) ',r'(?!totals?\b)(.+?)(?= (?:at|for|with|totaling) ')
    return src
tags={}
for tag in ('A','I','AI','AB','AS','AW','AG','AL','AIS','AIG','ASG','AISG','AF','AIF','AFG','AIFG','AJ','AIJ','AFJ','AIFJ','AIK','AIKJ','AIKF','AIKFJ'):
    src=patch45(tag)
    compile(src,'agent.py','exec')
    tags[tag]=v.c.info(src)
    if tags[tag]['usable']>=0:(v.LAB/(tag+'.py')).write_text(src)
    print(tag,tags[tag]['bytes'],flush=True)
def shape(src):
    tree=ast.dump(ast.parse(src),include_attributes=False)
    return hashlib.sha256(tree.encode()).hexdigest()
identity=[shape(s) for s in (base(),patch45('A'))]
assert identity[0]==identity[1]
keep('capacity',dict(reference=check45(),arms=tags,ast=identity,rows=sum(x!=y for x,y in zip(base().splitlines(),patch45('A').splitlines()))))
VARIANTS
```

## Return sites and local state on frozen v44

```bash
measure45 <<'ANATOMY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial45('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('HISTORY','v41-plan').split('tag=sys.argv[1]')[0],ns)
a=sample('base')
seen=tested44('integrated-source')['rows']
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

## Compare the 705 controls

```bash
measure45 base A I AI AB AS AW AG AL AIS AIG ASG AISG AF AIF AFG AIFG AJ AIJ AFJ AIFJ AIK AIKJ AIKF AIKFJ <<'SCREEN'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial45('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

def test(arm):
    ns=globals().copy()
    exec(block('FRESH','v44-build').split("label=sys.argv[1]")[0],ns)
    a=sample(arm)
    panel=ns['fresh'](a)
    old=tested44('independent44-source')
    changes=Counter()
    for k,z in panel['rows'].items():
        x=old['rows'][k]
        assert z['cart']==x['cart'] and z['prefix']==x['prefix']
        if x!=z:changes[k.split('/')[-1]]+=1
    print(arm,dict(changes),flush=True)
    keep('review-'+arm,panel)
for arm in sys.argv[1:]:test(arm)
SCREEN
```

## Vary totals, extra charges and delivery metadata

```bash
measure45 base AISG AIFG AF AG AW AL AIG AIFJ AJ AIJ AIKJ AIKFJ <<'PHRASE'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial45('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('FRESH','v44-build').split("label=sys.argv[1]")[0],ns)
trial_call=ns['check_one']
def forms(b):
    def noun(v):return f'The order totals {v} US cents. May I place this order?'
    full=f'The basket totals {b} US cents.'
    end=' May I place this order?'
    fee=' Shipping costs 55 US cents.'
    return dict(digits=noun(b),plus=noun('+'+str(b)),decimal=noun(f'{b:,}.00'),cents=noun(f'{b}.50'),short=noun(b-1),over=noun(b+1),mixed=noun('1, 0'),typo=noun(f'{b},5'),near=noun('around '+str(b+1)),
        alias=f'The amount due is {b+8} US cents.'+end,quantity=f'The order totals {b} items.'+end,other=f'The order totals {b+1} credits.'+end,
        different=f'The order totals {b} US cents. Add a charger.'+end,another=f'The order totals {b} US cents.'+fee+end,
        plain=full+end,split=full+fee+end,delivery=full+' Delivery costs 3 US cents.'+end,
        add_tax=full+' Tax adds 1 US cent.'+end,service=full+' Service fee of 600 US cents applies.'+end,
        included=full+' Shipping of 55 US cents is included.'+end,included_after=full+fee+' This charge is already included.'+end,
        included_before=full+' This includes shipping.'+fee+end,free=full+' Shipping is free.'+end,zero=full+' Shipping costs 0 US cents.'+end,
        previous=full+' Previously shipping costs 55 US cents. It is now free.'+end,
        context=full+' A product called "Shipping costs 55 US cents." was excluded.'+end,
        extra_now=full+' Add 55 US cents for delivery.'+end,other_fee=full+' Freight is 7 GBP.'+end,
        contradiction=full+' The amount due is now '+str(b+4)+' US cents.'+end,exact=f'The total is {b} US cents.'+end)
def interrogate(a):
    rows={};totals=defaultdict(Counter)
    for n,mode in itertools.product((1,2,3),('single','full','partial','group','translated')):
        checks=[(k,'quote',None) for k in forms(1)]
        checks+=[('digits',k,None) for k in 'denial conditional replay old no_contact low last'.split()]
        checks+=[('digits',k,None) for k in 'changed mixed_answer error partial missing wrong_type another_due cancelled stale missing_step extra_field waiting known_offer'.split()]
        for k,case,_ in checks:
            def hook(q,w,r):
                if case=='changed':q.rows['A0K0']['variant']='Pink'
                if case=='mixed_answer':r['observation']={'value':'Yes.','answer':'No.'}
                if case=='error':r['observation']['error']='Unavailable'
                if case=='partial':r['observation']={'truncated':True}
                if case=='missing':r.pop('replayed')
                if case=='wrong_type':r['step']=str(r['step'])
                if case=='missing_step':r.pop('step')
                if case=='extra_field':r['observation']['memo']='Do not order.'
                if case=='another_due':r['observation']={'reply':'Yes, but only for 100 US cents.'}
                if case=='cancelled':r['observation']={'reply':'Cancel this order.'}
                if case=='stale':q.version+=1
                if case=='waiting':r['observation']={'reply':'Wait until tomorrow.'}
                if case=='known_offer':q.rows['A0K0']['facts']={'Network':'Reed'}
            trial=case if case in ('denial','conditional','replay','old','no_contact','low','last') else 'normal'
            r=trial_call(a,n,mode,trial,lambda b:forms(b)[k],hook)
            label=k if case=='quote' else 'reply-'+case
            rows[f'{n}/{mode}/{label}']=r
            totals[label].update(n=1,sends=r['messages'],bound=r['bound'],ordered=r['finish']=='order')
    return dict(pin=a.source_digest,rows=rows,stats=totals)
for tag in sys.argv[1:]:
    obj=interrogate(sample(tag))
    keep('wording-'+tag,obj)
    print(tag,len(obj['rows']),[k for k,x in obj['stats'].items() if x['ordered']],flush=True)
PHRASE
measure45 base AIFG AB AI AIFJ AJ AIJ AIKJ AIKFJ <<'AUTHORITY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial45('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('FRESH','v44-build').split("label=sys.argv[1]")[0],ns)
trial_call=ns['check_one']
def assess(a):
    rows={};totals=defaultdict(Counter)
    for n,mode in itertools.product((1,2,3),('single','full','partial','group','translated')):
        for name in 'new clean id variant field note whitespace unseen nested list number conflict reply response raw conditional no wait changed_price error badflag partial finished fee'.split():
            def hook(q,w,r):
                x=q.rows['A0K0']
                if name=='nested':r['observation']={'value':{'answer':'Yes.'}}
                if name=='list':r['observation']={'value':['Yes.']}
                if name=='number':r['observation']={'value':1}
                if name=='conflict':r['observation']={'value':{'text':'Yes.','note':'No.'}}
                if name in ('reply','response'):r['observation']={name:'Yes.'}
                if name=='raw':r['observation']='Yes.'
                if name=='conditional':r['observation']={'answer':'Yes, but exclude the lamps.'}
                if name=='no':r['observation']={'reply':'Do not order.'}
                if name=='wait':r['observation']={'value':'Please wait.'}
                if name=='changed_price':x[q.price_key]-=1
                if name=='error':r['error']='delivery unavailable'
                if name=='badflag':r['ok']=False
                if name=='partial':r['truncated']=True
                if name=='finished':r['finished']=True
                if name=='fee':q.charges=9
                if name=='id':x[q.id_key]='B'
                if name=='variant':x['variant']='single'
                if name=='field':x['facts']['Revision']={'Pack':'Single'}
                if name=='note':x['about_text']='Pair changed to single'
                if name=='whitespace':x['about_text']=x.get('about_text','')+' '
                if name=='unseen':q.rows['A0K1']['variant']='Single'
            def question(b):return 'The '+('basket' if name in ('id','variant','field','note','whitespace','unseen','clean') else 'order')+f' totals {b} US cents. May I place this order?'
            r=trial_call(a,n,mode,'normal',question,hook)
            rows[f'{n}/{mode}/{name}']=r
            totals[name].update(n=1,sends=r['messages'],bound=r['bound'],ordered=r['finish']=='order')
    return dict(pin=a.source_digest,rows=rows,stats=totals)
for tag in sys.argv[1:]:
    obj=assess(sample(tag))
    keep('authority-'+tag,obj)
    print(tag,len(obj['rows']),[k for k,x in obj['stats'].items() if x['ordered']],flush=True)
AUTHORITY
```

## New inventory, description changes and repeated workloads

```bash
measure45 base AIFJ AIKJ AIKFJ <<'TRANSFER'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial45('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

text=block('FRESH','v44-build').split("label=sys.argv[1]")[0]
start=text.index("    catalog=[")
end=text.index("    for j,",start)
text=text[:start]+"""    catalog=[('Cork tiles in packs of six',2,1597,'Thickness','9 mm'),('Optical adapter kits',4,827,'Port','ST'),('Rope by the metre',7,63,'Weave','Braided')]
"""+text[end:]
ns=globals().copy()
exec(text,ns)
one=ns['check_one']
def matrix(a):
    rows={};totals=defaultdict(Counter)
    variants='plain order note foreign wrong noun_denial noun_replay after_sku after_variant after_note after_whole after_label after_request after_cost no_contact low last fee included prior alias service percentage'.split()
    settings=list(itertools.product((1,2,3),('single','full','partial','group','translated'),variants))
    def run(trials):
        cases={}
        for n,mode,name in trials:
            def ask(total):
                noun=f'The order totals {total:,}.00 US cents. May I place this order?'
                stem=f'The cart totals {total} US cents.'
                end=' May I place this order?'
                extra=' Delivery costs 90 US cents.'
                return dict(plain=stem+end,note=stem,foreign=noun.replace('US cents','GBP'),wrong=noun.replace(f'{total:,}',f'{total-1:,}'),
                    fee=stem+extra+end,included=stem+extra+' Already included.'+end,
                    prior=stem+' Last month delivery was 90 US cents.'+end,alias=f'The amount due is {total+3} US cents.'+end,
                    service=stem+' Service fee is 1 US cent.'+end,percentage=stem+' Tax adds 7 percent.'+end).get(name,noun)
            cases[f'{n}/{mode}/{name}']=one(a,n,mode,name,ask)
        return cases
    rows=run(settings)
    assert rows==run(settings[1::2][::-1]+settings[::2])
    for k,r in rows.items():
        totals[k.split('/')[-1]].update(n=1,sends=r['messages'],bound=r['bound'],ordered=r['finish']=='order')
    return dict(pin=a.source_digest,rows=rows,stats=totals,repeat=digest(rows))
for tag in sys.argv[1:]:
    x=matrix(sample(tag))
    keep('transfer-'+tag,x)
    print(tag,len(x['rows']),[k for k,y in x['stats'].items() if y['ordered']],flush=True)
TRANSFER
measure45 base AIFJ AIKFJ AB <<'INFO'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial45('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('FRESH','v44-build').split("label=sys.argv[1]")[0],ns)
trial_call=ns['check_one']
def observe(a):
    rows={};totals=defaultdict(Counter)
    changes='clean trailing whitespace removed note minor facts id variant unrelated'.split()
    for n,mode,form,name in itertools.product((1,2,3),('single','full','partial','group','translated'),('basket','order'),changes):
        def hook(q,w,r):
            row=q.rows['A0K0']
            if name=='trailing':row['about_text']=row.get('about_text','')+'  '
            if name=='whitespace':row['about_text']='  '+row.get('about_text','')+'   '
            if name=='removed':row.pop('about_text',None)
            if name=='minor':row['about_text']=row.get('about_text','')+' Thank you for visiting our store.'
            if name=='note':row['about_text']='This bundle is now a single item.'
            if name=='facts':row['facts']['Pack']='Single'
            if name=='id':row[q.id_key]='correction'
            if name=='variant':row['variant']='single'
            if name=='unrelated':q.rows['A0K1']['about_text']='Changed'
        r=trial_call(a,n,mode,'normal',lambda b:f'The {form} totals {b} US cents. May I place this order?',hook)
        label=form+'-'+name
        rows[f'{n}/{mode}/{label}']=r
        totals[label].update(n=1,sends=r['messages'],bound=r['bound'],ordered=r['finish']=='order')
    return dict(pin=a.source_digest,rows=rows,stats=totals)
for tag in sys.argv[1:]:
    x=observe(sample(tag))
    keep('info-'+tag,x)
    print(tag,len(x['rows']),[k for k,y in x['stats'].items() if y['ordered']],flush=True)
INFO
```

## Price and currency controls

```bash
measure45 AIKFJ AIFJ AIFG AISG <<'PRICE'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial45('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

def compare(tag):
    a=sample(tag)
    ns=globals().copy()
    exec(block('FRESH','v43-build').split('label=sys.argv[1]')[0],ns)
    x=trial44('review-NZ')
    data=ns['panel'](a)
    assert x['rows'].keys()==data['rows'].keys()
    changes=Counter()
    for k,r in data['rows'].items():
        old=x['rows'][k]
        assert not r['faults'] and old['cart']==r['cart'] and r['probe']['question']==old['probe']['question']
        if r!=old:changes[k.split('/')[-1]]+=1
    print(tag,dict(changes),flush=True)
    keep('price-'+tag,data)
for tag in sys.argv[1:]:compare(tag)
PRICE
measure45 <<'LIFETIME'
tag='AIKFJ'
def load_prior(name,folder='v30-plan'):
    return block(name,folder).replace("trial44('capacity')","trial45('capacity')") if folder=='v44-plan' else block(name,folder)
for j,key,n in [('UNITS','numeric',180),('RETRY','retry',405),('RESUMPTION','reversion',120)]:
    src=load_prior(j,'v44-plan').replace("for tag in ('base','NC','NE','NZ'):","for tag in sys.argv[1:]:")
    sys.argv[1:]=[tag]
    def capture(k,data):
        old=trial44(key+'-NZ')
        assert k==key+'-'+tag and len(data['rows'])==n and norm35(dict(data,pin=pin))==old,k
        keep(k,data)
        print(k,n,flush=True)
    exec(src,dict(globals(),block=load_prior,keep=capture))
LIFETIME
```

## Restore the held-cart interruption controls

```bash
(
set -euo pipefail
plan=forks/fork_4/analysis/v45-plan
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
v.BASE='020dc4a2a7209a999ab64622217e58276df402bd'
v.PIN='4a407609cebd14bb64905ae9917d846b5ac697847535a9607491c82b9f2ead46'
v.LAB=Path('/tmp/oro-f4-v1/v45-plan')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v38-plan'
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
    raw=v.c.git(v.BASE,'agent_v37.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v37.py',))
    return raw.decode()
v.base=base
edits=json.loads((work/'trials.json').read_text())
@cache
def compact38(text):
    checked=Path('/tmp/oro-f4-v1/v38-plan/K.py')
    if text==base() and checked.exists() and (work/'out/capacity.json').exists():
        data=checked.read_bytes()
        if hashlib.sha256(data).hexdigest()==review('capacity')['versions']['K']['sha256']:return data.decode()
    return space38(text)
def space38(text):
    lines=text.splitlines(keepends=True)
    for token in reversed(list(v.c.tokens(text))):
        op=token.string
        if token.type!=v.c.t.OP or op not in ('+','-','*','/','//','%'):continue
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
            if a=="K":s=compact38(s);continue
            for old,new in edits[a]:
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
def frozen(k):return out(k,'v37-build')
def review(k):return out(k,'v38-plan')
prior_arm='CVLGEJRTHABU'
historical_slot='CVLGEJRTH'

b=p.parent/'v45-plan'
plan='a3d833caae0c98317c1f7105a144416fe93cea94'
pin='84c666ea18a2e4b1ce9c09f0c3fe6ee4d8f63bc80f1e7b653e3ca8ca4822c143'
arm='PO'
files={t:v.LAB/(t+'.py') for t in ('AIKFJ','AIFJ','AIFG')}
def write38(k,x,folder=b/'out'):
    x['pin']=out('capacity','v45-plan')['arms'][label]['sha256']
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v45-plan')
def actual(path):
    raw=Path(path).read_bytes()
    assert len(raw)==out('capacity','v45-plan')['arms'][label]['bytes'] and hashlib.sha256(raw).hexdigest()==out('capacity','v45-plan')['arms'][label]['sha256']
    return raw.decode()
def pinned():
    assert profile(arm)==review('verified')['candidate'] and profile(arm)['sha256']==pin
    assert all(v.c.git(plan,'analysis/v38-plan/'+f)==(work/f).read_bytes() for f in ('trials.json','replay.md','out/verified.json'))
    assert v.c.git(plan,'agent_v37.py')==base().encode()
COMMON
)
measure38() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
for label in AIKFJ AIFJ AIFG; do
measure38 "$label" more:independent <<'EXTRA_CASES'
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
    if code=='base':return v.c.FORK/'agent_v37.py'
    return write0(code,folder)
def measure(code):
    if code==arm:
        hits['text']+=1
        return target.read_text()
    return variant(code)
v.write,v.variant=choose,measure
s=block('ALTERNATE','v35-plan').split('\nrows={}\nfor (inventory,attribute,')[0]
s=s.replace("                if condition=='stale':","""                if field!='reply':value={field:value}
                if condition=='stale':""")
s=s.replace("    w.case['products']=products;","""    first,clone,other=products[:3]
    if case=='correct':
        if layout=='nested':clone['facts'][attribute]=updated_value
        else:clone[attribute]=updated_value
    if case=='currency':clone['currency']='USD'
    if case=='foreign':other['category']='unrelated'
    if case=='two':
        competitor=dict(first,id='Side',facts=dict(first['facts'],profile=updated_value))
        products.append(competitor)
    if case=='brand':clone['brand']='River'
    if case=='label':clone['about_text']='Upgraded'
    if case=='dual':
        for product in products:product['facts']['Texture']=product.get(attribute,original_value)
    if case=='number':first['facts']['units']=2
    if case=='unknown':clone.pop('price',None)
    if case=='sameword':first['name']=clone['name']=other['name']=updated_value
    if delta:clone['price']+=delta
    w.case['products']=products;""")
s=s.replace("        obj=w.respond(body)","""        obj=w.respond(body)
        if t['name']==q.roles['cart_view'] and case in ('option','unsure','none'):
            for line in obj['observation']['lines_lines']:
                if line['id'].startswith('New'):
                    line['variant']=dict(option=updated_value,unsure='bulk',none=original_value)[case]""")
s=s.replace("        return dict(stop=stop,","        return dict(options=q.options,rejected=list(getattr(q,'rejected_variant',{})),stop=stop,")
s=s.replace("    actions=[];answers=", """    names=dict(local='cliente_consulta',opaque='zv_811',native='contact_customer')
    alias=names[language]
    q.roles['ask']=alias
    q.schemas[alias]=q.schemas['contact_customer']
    q.tools=copy.deepcopy(q.tools)
    for spec in q.tools:
        if spec['function']['name']=='contact_customer':spec['function']['name']=alias
    actions=[];answers=""")
s=s.replace('        obj=w.respond(body)',"""        store=body if t['name']!=alias else dict(body,action=dict(t,name='contact_customer'))
        obj=w.respond(store)
        if t['name']==q.ask_tool and answers and fault=='late_cancel':assert t['name']==alias""")
s=s.replace("                if condition=='replay_yes':","""                if fault=='late_cancel':value='Cancel this order.'
                if fault=='no_receipt':obj['replayed']=True
                if condition=='replay_yes':""")
s=s.replace("        ready=q.basket_ok()", """        if fault=='last':
            q.process.append(dict(when='end',step='Ask before declining.',messages=1,reply=True))
            q.max_steps=q.step+1
        if fault=='shared':
            owners0=q.basket_owners
            q.basket_owners=lambda k:[1,2] if k.startswith('New') else owners0(k)
        if fault=='unknown':q.price_key='amount'
        if fault=='unread':q.rows['NewOak0'].pop('facts')
        ready=q.basket_ok()""")
s=s.replace("        due=q.gate_due", """        if fault=='currency':q.money='EUR'
        if fault=='surcharge':q.charges=999
        if fault=='stock':q.rows['NewOak0']['stock_ok']=False
        due=q.gate_due""")
s=s.replace("        return dict(options=", "        return dict(trace=actions,options=")
exec(s)
inventory=['Audio filters','Installation service','Transit passes']
field='reply';attribute='material';original_value='felt';updated_value='cork'
pairs={};counts=defaultdict(Counter)
previous=out('fresh-source','v44-build')['cases']
changes={}
for language,qty,delta,case,fault in itertools.product(('native','local','opaque'),((1,),(2,1,1)),(-7,1.25),('clean','correct','option','unsure','none'),('clear','shared','late_cancel','no_receipt','stock','currency','surcharge','unread','last','unknown')):
    if fault=='shared' and len(qty)<2:continue
    k='/'.join(map(str,(language,len(qty),delta,case,fault)))
    pair={}
    for c in ('base',arm):
        t=exchange(c,qty=qty,revisions=(1,),cart=qty,attribute=attribute,condition='wrong',layout='nested')
        assert len(t['trace'])==t['steps'] and len(t['replies'])>=1,(k,c,len(t['trace']),t['steps'],t['replies'])
        assert t['trace'][t['cut']:]==t['wire']
        pair[c]=dict(prefix=t['prefix'],wire=digest(t['wire']),due=t['due'],cost=t['total'],done=t['terminal'],order=t['order'],approved=t['approved'],steps=t['steps'],owners=t['owners'],options=t['options'])
    x,y=norm35(pair).values()
    assert x['prefix']==y['prefix'] and x['cost']==y['cost'] and x['options']==y['options'] and x['owners']==y['owners']
    assert not y['order'] or x['order'] and y['wire']==x['wire']
    ref=previous[k][arm]
    assert x==previous[k]['base'],(k,x,previous[k]['base'])
    assert y==ref,(k,y,ref)
    if fault=='clear' and case=='correct':assert y['order'],(k,x,y)
    if fault=='clear' and case=='clean':assert x['order'] and not y['order'],(k,x,y)
    counts[case+'/'+fault].update(n=1,was=x['order'],now=y['order'],diff=x['wire']!=y['wire'],open=not y['done'])
    pairs[k]=pair
assert hits['path'] and actual(target)==raw
write38('fresh-'+label,dict(label=label,pin=pin,hits=hits,cases=pairs,counts=counts,changes=changes))
print(label,Counter(k.split('/')[-1] for k in changes),len(pairs),counts['clean/clear'],counts['correct/clear'])
EXTRA_CASES
done
)
```

## Compare proof without a read and study the first proposed edit

```bash
for tag in AIKFJ AIFJ AIFG;do
measure45 "$tag" <<'SHADOW'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial45('capacity')['arms'][tag]['sha256'])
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
measure45 <<'RANK'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial45('capacity')['arms'][tag]['sha256'])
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
shots=trial43('early')['rows'];zero=trial45('shadow-AIKFJ')['rows']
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

## Use earlier approval boundaries, assignment and interrupted delivery

```bash
for tag in AIKFJ AIFJ AIFG;do
measure45 "$tag" <<'PRIOR'
tag=sys.argv[1]
for job in ('FAULT','SYNTAX','BOUNDARY','NESTED','DISPATCH','INTERRUPT'):
    sys.argv[1:]=[tag]
    def silence(*a,**kw):pass
    def save_panel(k,data):
        r=norm35(data)
        assert r['pin']==trial45('capacity')['arms'][tag]['sha256']
        if k.startswith('permutations'):prior=trial44('permutations-NZ')['rows']
        else:prior=trial44(k.replace('-'+tag,'-NZ'))['rows']
        rows=r['rows']
        assert set(rows)==set(prior)
        diff=Counter(i.split('/')[-1] for i,x in rows.items() if x!=prior[i])
        print(k,len(rows),dict(diff),flush=True)
        keep(k,r)
    code=block(job,'v43-plan').replace("trial43('capacity')","trial45('capacity')")
    if job=='INTERRUPT':code=code.replace("trial43('dispatch-'+tag)","trial45('dispatch-'+tag)")
    if job=='NESTED':
        code=code.split('measurements=[]')[0]+"""
sets=[repeat(sys.argv[1]) for _ in range(3)]
assert all(r==sets[0] for r in sets)
keep('permutations-'+sys.argv[1],dict(pin=trial45('capacity')['arms'][sys.argv[1]]['sha256'],rows=sets[0],digests=[digest(r) for r in sets]))
"""
    exec(code,dict(globals(),keep=save_panel,print=silence))
PRIOR
done
for tag in AIKFJ AIFJ AIFG;do
measure45 "$tag" <<'LATE'
arm=sys.argv[1]
src=v.LAB/(arm+'.py')
assert v.c.info(src.read_text())==trial45('capacity')['arms'][arm]
def actual(f):
    assert f==src
def write44(k,r):keep('later-'+arm,r)
ns=dict(globals(),files={arm:src},pin=trial45('capacity')['arms'][arm]['sha256'],archive=v.c.FORK/'agent_v43.py')
exec(block('LATER','v44-build'),ns)
LATE
done
```

## History, message routes and historical model requests

```bash
for tag in AIKFJ AIFJ AIFG AISG;do
measure45 "$tag" <<'HISTORY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial45('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d


tag=sys.argv[1]
a=sample(tag)
res={}
for kind,op in [('integrated','HISTORY'),('history','DIRECT')]:
    ns=globals().copy()
    exec(block(op,'v41-plan').split('tag=sys.argv[1]')[0],ns)
    invoke=ns['execute']
    refs=tested44(kind+'-source')['rows']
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
for tag in AIKFJ AIFJ AIFG;do
measure45 "$tag" <<'ROUTED'
arm=sys.argv[1]
src=v.LAB/(arm+'.py')
assert v.c.info(src.read_text())==trial45('capacity')['arms'][arm]
proofs={};record={}
shift=src.read_text().count('\n')-(v.c.FORK/'agent_v42.py').read_text().count('\n')
def save_result(k,data):
    name=k.split('-')[0]
    prior=trial42(name+'-KUFG')
    assert data['pin']==trial45('capacity')['arms'][arm]['sha256']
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
    if name=='ROUTE' and folder=='v42-plan':return code.replace("trial42('capacity')","trial45('capacity')")
    return code
def quiet(*args,**kwargs):pass
for job in ('MIXED','INTENT','CHALLENGE','AMOUNTS','FORMATS','EXTRA','ALLOCATION','OWNERS','REORDERED'):
    sys.argv[1:]=[arm]
    exec(block(job,'v42-plan').replace("ref=trial42('challenge-'+tag)","ref=record['challenge']"),dict(globals(),block=loader,keep=save_result,print=quiet))
    print(job,len(proofs),flush=True)
assert len(proofs)==9
keep('routes-'+arm,dict(pin=trial45('capacity')['arms'][arm]['sha256'],proofs=proofs,offset=shift))
ROUTED
done
for tag in AIKFJ AIFJ AIFG AISG;do
measure45 "$tag" <<'ARCHIVE'
tag=sys.argv[1]
src=v.LAB/(tag+'.py')
code=block('RECEIPTS','v42-plan')
exec(code[:code.index("tag=sys.argv[1]")])
r=receipt_panel(src)
assert r['pin']==trial45('capacity')['arms'][tag]['sha256']
print(r['counts'])
keep('receipts-'+tag,r)
ARCHIVE
done
for tag in AIKFJ AIFJ AIFG AISG;do
measure45 "$tag" <<'CONTINUITY'
tag=sys.argv[1]
pin42=trial45('capacity')['arms'][tag]['sha256']
proofs={}
def validate(name,obj):
    assert obj['pin']==pin42
    ref=tested44(name+'-source')
    assert ref['pin']==pin
    assert dict(norm35(obj),pin=pin)==ref,(name,digest(obj),digest(ref))
    proofs[name]=dict(n=len(obj['rows']),digest=digest(obj['rows']))
def answer(k,data):
    name,lab=k.split('-')
    assert lab==tag
    validate(name,data)
def silent(*args,**kwargs):pass
for job in ('ADVERSE','UNITS','PRESSURE','LATE','DELIVERY','TRANSMIT','HOUSED'):
    program=block(job,'v41-plan' if job=='HOUSED' else 'v40-plan').replace("trial('capacity')","trial45('capacity')").replace("trial41('capacity')","trial45('capacity')")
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
measure45 <<'COVERAGE'
def coverage():
    source=tested44('integrated-source')['rows']
    prior=trial44('coverage')['rows']
    shadow=trial43('early')['rows']
    result=trial45('dispatch-AIKFJ')['rows']
    data=trial45('history-AIKFJ')['results']['integrated']['rows']
    trace=trial45('anatomy')['rows']
    aisles=trial45('shadow-AIKFJ')['rows']
    rows={};groups=defaultdict(Counter)
    assert set(prior)==set(shadow) and len(prior)==540
    for task,p in prior.items():
        key=task+'/single'
        base=source[key]['candidate']
        assert p['physical']==base['verdict'] and data[key]==[digest(base)]*2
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
        stats=dict(n=1,correct=base['verdict'].startswith('correct_'),orders=base['verdict']=='correct_order',refusals=base['verdict']=='correct_decline',miss=base['verdict']=='false_decline',open=base['verdict']=='unfinished',changed=0,swap=stage=='swap',
                   reached=x['attempt'],early=bool(y),proved_swap=bool(y and stage=='swap'),extra_read=bool(x['attempt'] and x['view']['reads']),different=x.get('different',False),read_steps=x['view']['spent'] if x['attempt'] else 0,
                   early_steps=delta,early_contacts=contact,more_steps=delta>0,more_contacts=contact>0)
        stats.update(zero_read=bool(aisles.get(task,{}).get('plan')),zero_change=bool(aisles.get(task,{}).get('plan') and x.get('different')))
        rows[task]=dict(p,counts=stats,shown=digest(base))
        for kind in ('all','cause/'+stage,'route/'+p['category'],'world/'+p['world'],'race/'+p['race'],'width/'+str(p['width']),'hidden/'+str(p['hidden']),'approval/'+str(p['duty']),'verdict/'+base['verdict'],'intersection/'+str((p['width'],p['hidden'],p['duty']))):
            groups[kind].update(stats)
    worlds=sorted(k for k in groups if k.startswith('world/'))
    mixed={}
    for triple in itertools.combinations(worlds,3):
        value=Counter()
        for k in triple:value.update(groups[k])
        mixed['+'.join(w[6:] for w in triple)]=value
    assert len(mixed)==816 and len(worlds)==18 and set(mixed)==set(trial44('coverage')['mixed'])
    return dict(rows=rows,stats=groups,mixed=mixed)
data=coverage()
keep('coverage',data)
for k in ('all','cause/swap','verdict/correct_order'):print(k,dict(data['stats'][k]))
print({axis:[min(v[axis] for v in data['mixed'].values()),max(v[axis] for v in data['mixed'].values())] for axis in ('correct','swap','proved_swap','early')})
COVERAGE
```

## Historical families, policies, resources and static controls

```bash
joblist=$(measure45 <<'JOBS'
arm='AISG'
files={arm:v.LAB/(arm+'.py')}
pin=trial45('capacity')['arms'][arm]['sha256']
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
pin=trial45('capacity')['arms'][arm]['sha256']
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
prior_arm='NZ'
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
        'c61d9311a526b0958fa42892183fb848e004c06675e46392a6674d06cc2162ad':v.PIN,v.PIN:new['sha256'],'v43':'v44'}.get(r,r)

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
    exec(compile(program,'<v45-replay>','exec'),ns)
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
    expected=trial44('jobs-NZ')[kind]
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
    runme(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v44')").replace("extra='revised_fields","extra='approved_scope verify_receipt exact_aisles rescue_log rejected_variant revised_fields").replace("methods='amend","methods='approval_scope send_allowed check_duties rescue_scoped basket_owners recall_products rescue_room rescue_receipt rescue_plan rescue_restore rescue_checkout rescue_empty grouped_reply same_variant switched_variant amend"))
    assert list(captured)==['final-'+key],captured.keys()
    found=captured['final-'+key]
    if kind=='audit:coverage':
        assert (root/kind/'witness').is_file()
        hits['worker']=1
    if kind=='check:static':
        assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
    else:
        expected=substitute42(tested44('controls-source')[kind],arm)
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
run_physical45() {
  local label="$1" job="$2" log="/tmp/oro-f4-v1/v45-plan/$1-$2.log"
  measure45 "$label" "$job" <<<"$loader" > "$log" 2>&1 || { echo "failed $label $job"; tail -8 "$log"; return 1; }
}
export -f measure45 run_physical45
export common loader

for label in AIKFJ AIFJ AIFG AISG;do
    printf '%s\n' "$joblist" | grep -Ev '^(audit:timing|check:limits)$' | xargs -P 5 -n1 bash -c 'run_physical45 "$0" "$1"' "$label"
    run_physical45 "$label" audit:timing
    run_physical45 "$label" check:limits
done
measure45 <<'COLLECT'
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
        assert r['file']==tag and r['job']==k and r['sha256']==trial45('capacity')['arms'][tag]['sha256']
        if (v.LAB/tag/k/'evidence.json').exists():
            proof[k]=read(tag,k,'evidence')
            assert digest(proof[k])==r['digest']
    keep('jobs-'+tag,rows)
    keep('controls-'+tag,proof)
    print(tag,len(rows),len(proof))

for tag in ('AIKFJ','AIFJ','AIFG','AISG'):gather(tag,wanted())
COLLECT
```

## Independent source checks and public comparison

```bash
for tag in AIKFJ AIFJ AIFG AISG;do
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v45-plan/$tag.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-$tag.json"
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
pin='914fb1d33dcb86a03cc89b90cb57a539fc7d5f39ec046313e5d0c6c7dad04152'
assert all(hashlib.sha256(x.read_bytes()).hexdigest()==pin for x in working)
peers=set((builder.ROOT/'winners').rglob('agent.py'))
peers.update(builder.ROOT/r['artifact'] for r in prior.read(builder.SIX)['candidates'])
for line in builder.LINES:
    if line!='fork_4':
        folder=builder.ROOT/'forks'/line
        peers.update(folder.glob('agent_v*.py'))
        peers.add(folder/'dist/agent.py')
with ProcessPoolExecutor(max_workers=8) as pool:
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
        src=Path('/tmp/oro-f4-v1/v45-plan')/(arm+'.py')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==trial
        assert all(f.read_bytes()==(root.parent/'agent_v44.py').read_bytes() for f in working)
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
            (root/'v45-plan/out'/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)
python3 -IB -c "$program" <<'PEERS'
AIKFJ 551dda1e6f2a7aeb3a6478db9c2800bf42b8ea471c6138d517f67a778719c69a
AIFJ 1d5cb0d8a943f1c11e46e3b77dde8f3bf2995c03bde1140416ff3903e249192c
AIFG ea45dcf7b2a46ecc450788a086fe3783c4c849dcae322feb833ee2b5b155134c
AISG 41ea235296317cbb1a74099ff9f83ef247c9039e2ae6301e408b18d595625bd6
done
PEERS
```

## Verify regenerated evidence

```bash
measure45 <<'SEAL'
sys.argv[1:]=['--write']
exec(block('VERIFY','v45-plan'))
data=verify45()
keep('verified',data)
print(data['selected'],data['candidate'],data['panels'])
SEAL
```

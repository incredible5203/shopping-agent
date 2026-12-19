# fork_4 v44 plan verification and reproduction

Run the first two blocks together from private/oro to verify saved results offline. All later blocks are for regeneration on a clean, isolated copy at the pinned freeze with the earlier evidence and local historical inputs. Use a fresh temporary directory at the documented location for regeneration. Run in one shell, with no external service. Earlier development cases remain development cases. The public file set may advance independently.
## Frozen input and readers

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v44-plan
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
v.BASE='1a568104adc215d13c0be8d9936de5b92e731ec0'
v.PIN='c61d9311a526b0958fa42892183fb848e004c06675e46392a6674d06cc2162ad'
v.LAB=Path('/tmp/oro-f4-v1/v44-plan')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v44-plan'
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
    raw=v.c.git(v.BASE,'agent_v43.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v43.py',))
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
b=p.parent/'v43-build'
build='f320ba2be21e126312bf9b92404dca308567ff3b'
def write39(k,x,folder=b/'out'):
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v39-build')
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}

pin=v.PIN
archive=v.c.FORK/'agent_v43.py'
def check44():
    src=base().encode()
    assert v.c.git(build,'agent.py')==v.c.git(build,'dist/agent.py')==src
    assert tested43('verified')['identity']['sha256']==pin and len(src)==899543
    for name in ('agent_v43.json','dist/gate-v43.json'):
        raw=v.c.git(v.BASE,name)
        assert raw==(v.c.FORK/name).read_bytes()
    assert json.loads(archive.with_suffix('.json').read_bytes())['build_commit']==build
    assert v.c.git(build,'analysis/v43-build/out/verified.json')==(b/'out/verified.json').read_bytes()
    return dict(sha256=pin,freeze=v.BASE,build=build,bytes=len(src))
def trial(k):return out(k,'v40-plan')

def tested40(k):return out(k,'v40-build')
def trial41(k):return out(k,'v41-plan')

def tested41(k):return out(k,'v41-build')
def trial42(k):return out(k,'v42-plan')

def tested42(k):return out(k,'v42-build')
def trial43(k):return out(k,'v43-plan')

def tested43(k):return out(k,'v43-build')
def trial44(k):return json.loads((work/'out'/(k+'.json')).read_bytes())
COMMON
)
measure44() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
```

## Verify the recorded decision

```bash
measure44 <<'VERIFY'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
prior_arm='KVF'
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
        '4e918c24291c42008d414045e047967279deb31640ebe4e449cf32936d7cd296':v.PIN,v.PIN:new['sha256'],'v42':'v43'}.get(r,r)

def variant(code):
    if code=='base':return base()
    raise ValueError(code)
@cache
def profile(label):
    return v.c.info(base()) if label=='base' else trial44('capacity')['arms'][label]
def compare_deck(tag):
    rows=trial44('jobs-'+tag);ctrl=trial44('controls-'+tag)
    pin=profile(tag)['sha256']
    assert sorted(rows)==wanted() and len(ctrl)==45
    priorjobs=tested43('jobs-source')
    previous=tested43('controls-source')
    total=0
    changed={}
    for kind,x in rows.items():
        assert x['job']==kind and x['file']==tag and x['sha256']==pin and any(x['hits'].values())
        if kind not in ctrl:
            old=priorjobs[kind]
            assert x['rows']==old['rows']
            if x['digest']!=old['digest']:
                assert tag=='NE'
                note=trial44('conflict-'+tag+'-'+kind.replace(':','-'))
                assert (note['control'],note['candidate'],note['pin'],note['n'])==(old['digest'],x['digest'],pin,x['rows'])
                assert note['job']==kind and note['diff'] and note['diff'].keys()==note['changes'].keys()
                changed[kind]=len(note['diff'])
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
            methods={'Runtime.act','CartGate.message_evidence'}
            assert set(data['changed'])==methods,(tag,data['changed'])
            assert data['before']['sha256']==v.PIN and data['after']['sha256']==pin and data['added']==['CartGate.approval_scope']
            assert data['introduced_state']==['approved_scope']
        else:assert data==substitute42(previous[kind],tag),kind
    s=block('RETAINED','v35-plan')
    ns=dict(globals(),arm=tag,pin=pin)
    exec(s[s.index('def substitute'):s.index('m.read=')]+s[s.index('def compare_retained'):s.index("save('legacy-")],ns)
    prior=report('chosen-legacy')
    assert len(prior)==34 and total==18328
    for job,x in prior.items():
        ns['compare_retained'](job,x,ctrl['matrix:'+job])
    orig=trial44('origin-'+tag)
    assert orig['sha256']==pin and orig['static_checks_pass'] and not orig['team']['unique_unexplained_matches']
    g=trial44('scan-'+tag)
    assert g['ok'] and g['disposable'] and g['compared']>=457 and g['artifact_sha256']==pin
    assert g['source_bytes']==g['artifact_bytes']==profile(tag)['bytes']<900000
    tape=trial44('receipts-'+tag)
    assert tape['pin']==pin and tape['episodes']==tested43('receipts-source')['episodes'] and tape['counts']==tested43('receipts-source')['counts']
    return dict(jobs=len(rows),observations=total,retained=146,exact=146-len(changed),reviewed=changed,inherited=34,controls=11,compared=g['compared'],delta=ctrl['audit:timing']['medians'],limit=ctrl['check:limits']['result']['median_ms'],prefixes=74,identical=65)

def validate_paths(tag):
    target=profile(tag)['sha256']
    def arm(k):
        x=trial44(k+'-'+tag)
        assert x['pin']==target
        return x
    for name in ('fault','syntax','dispatch','interrupt'):
        assert dict(arm(name),pin=pin)==trial43(name+'-KVF'),name
    rep=arm('permutations')
    assert rep['rows']==trial43('permutations')['rows']['KVF'] and rep['digests']==[digest(rep['rows'])]*3
    assert arm('routes')['proofs']==trial43('routes-KVF')['proofs']
    c=arm('continuity')
    assert c['proofs']==trial43('continuity-KVF')['proofs']
    h=arm('history')['results']
    for name,n in (('integrated',703),('history',578)):
        ref=tested43(name+'-source')
        x=h[name]
        assert len(x['rows'])==n and x['stats']==ref['stats']
        for k,r in ref['rows'].items():assert x['rows'][k]==[digest(r['candidate'])]*2
    z=arm('boundary')['rows'];old=trial43('boundary-KVF')['rows'];effects=Counter()
    for k,r in z.items():
        b=old[k]
        if b==r:continue
        side,name=k.split('/')[-2:]
        assert side=='after' and r['messages']==b['messages'] and r['cart']==b['cart'] and not r['finish'] and not r['faults']
        if name in ('fact','version','request'):
            assert b['finish']=='order' and r['sent']==b['sent'][:-1] and r['steps']==b['steps']-1
            effects['prevented']+=1
        else:
            assert dict(r,reason=b['reason'])==b and not b['finish']
            effects['reason']+=1
    assert effects==dict(prevented=27,reason=63 if tag=='NE' else 36)
    s=arm('shadow')
    assert dict(s,pin=pin)==trial44('shadow-base')
    assert s['stats']['all']==dict(n=417,proved=60,different=10,incomplete=305,changed=0)
    for k,r in s['rows'].items():
        old=trial43('cache')['rows'][k]
        assert old['plan']==r['plan'] and old['needed']==r['needed'] and not r['affected'] and not r['changed']
    assert trial43('cache')['stats']['all']['changed']==60
    return dict(boundary=effects,histories={k:r['stats'] for k,r in h.items()},shadow=s['stats'],continuity=c['proofs'])
def evaluate():
    cap=trial44('capacity')
    assert check44()==cap['reference']
    ns=globals().copy()
    exec(block('VARIANTS','v44-plan').split('tags={}')[0],ns)
    for k,t in cap['arms'].items():
        assert t==v.c.info(ns['patch44'](k)) and t['bytes']<900000
    assert trial44('review-base')==tested43('independent43-source')==tested43('independent43-distribution')
    trial44_retry=trial44('retry-base')['rows']
    stats={}
    numeric_ref=tested43('independent43-base')['rows']
    for tag in ('base',*cap['arms']):
        sha=profile(tag)['sha256']
        panel=trial44('review-'+tag)
        assert panel['pin']==sha and len(panel['rows'])==495
        base_rows=tested43('independent43-source')['rows']
        delta=Counter()
        for key,r in panel['rows'].items():
            old=base_rows[key];kind=key.split('/')[-1]
            assert not r['faults'] and r['messages']==old['messages'] and r['cart']==old['cart'] and r['probe']['question']==old['probe']['question']
            if r==old:continue
            if kind=='float':
                assert not old['stop'] and r['verdict']=='correct_order' and r['wire']==numeric_ref[key]['wire']
            elif kind=='after_stock':
                assert not old['stop'] and dict(r,reason=old['reason'])==old
            else:
                assert old['stop']=='order' and not r['stop'] and r['wire']==old['wire'][:-1] and r['steps']==old['steps']-1
            delta[kind]+=1
        expected={}
        if 'N' in tag or tag=='W':expected.update(float=15)
        if set(tag)&set('DPCZE'):expected.update(after_request=15,after_revision=15,after_fact=15)
        if 'E' in tag:expected['after_stock']=15
        assert delta==expected,(tag,delta)
        retry=trial44('retry-'+tag)
        assert retry['pin']==sha and len(retry['rows'])==405
        z=retry['stats'];ranged=set(tag)&set('DPCZE')
        assert all(r['ordered'] in (0,15) for r in z.values())
        assert not any(z['once-'+k]['ordered'] for k in ('stock','denied','end','stop','delta','option'))
        if ranged:
            for k in ('fact','purpose','revision'):
                assert not z['once-'+k]['first'] and not z['deny-'+k]['ordered'] and z['new-'+k]['ordered']==15
                for path in ('back','limit'):
                    assert z[path+'-'+k]['ordered']==(0 if set(tag)&set('CEZ') else 15)
            assert z['revise-revision']['ordered']==15
        for key,r in retry['rows'].items():
            old=trial44_retry[key]
            assert r['prefix']==old['prefix'] and r['cart']==old['cart'] and r['wire'][0]==old['wire'][0]
            assert sum(t['name'] in ('submit_purchase','결제') for t in r['wire'])<=1
        stats[tag]=dict(deltas=delta,first=sum(r['first'] for r in z.values()),final=sum(r['ordered'] for r in z.values()),messages=sum(r['sent'] for r in z.values()))
    for tag in ('base','N','W','NC','NE','NZ'):
        unit=trial44('numeric-'+tag)
        assert unit['pin']==profile(tag)['sha256'] and len(unit['rows'])==180
        accepted={'normal'}
        if tag!='base':accepted.update(('whole','float'))
        if tag=='W':accepted.update(('foreign','object','as_text'))
        for k,r in unit['stats'].items():assert r['orders']==(15 if k in accepted else 0)
    for tag in ('base','NC','NE','NZ'):
        z=trial44('reversion-'+tag)
        assert len(z['rows'])==120 and z['pin']==profile(tag)['sha256'] and len(z['orders'])==3
        assert sum(r['paid'] for r in z['stats'].values())=={'base':120,'NC':15,'NE':0,'NZ':0}[tag]
    phrases=trial44('phrases')
    assert phrases['base']['rows']==phrases['NC']['rows']
    assert all(len(x['rows'])==81 for x in phrases.values())
    assert [sum(r['paid'] for r in phrases[t]['stats'].values()) for t in ('base','NC','broad','specific')]==[0,0,72,9]
    assert phrases['specific']['profile']['bytes']>=900000
    return stats
def verify44():
    current=check44()
    assert v.c.git('a7072a523e7a65fdb19fd282df6205696d484de5','agent.py')==v.c.git(build,'dist/agent.py')==base().encode()
    for version in (v.BASE,build):
        assert v.c.git(version,'agent.py')==v.c.git(version,'dist/agent.py')==base().encode()
    report=json.loads(v.c.git(v.BASE,'dist/gate-v43.json'))
    assert report['ok'] and report['artifact_sha256']==pin and report['compared']==463
    assert tested43('gate')['compared']==462 and tested43('gate')['ok'] and tested43('verified')['release']=='hold'
    evidence=trial44('anatomy'); assert evidence['pin']==pin and len(evidence['rows'])==132
    assert sum(evidence['counts'].values())==132
    for task,r in evidence['rows'].items():
        old=lookup[task+'/single']['candidate']
        assert r['actual']==digest(old) and r['verdict']==old['verdict'] and r['category']==labels[task]['category']
    assert evidence['counts']=={'empty/plan@12775':1,'empty/term@12687':6,'equal/new-order@12812':9,'equal/no-contact@12702':16,'equal/prior-edit@12760':2,'equal/transcript@12718':2,'prefix/prefix@None':6,'swap/contact@12702':2,'swap/coverage@12748':5,'swap/removal@12748':61,'swap/steps@12708':12,'unknown/field@12743':4,'unknown/term@12687':6}
    comparisons=evaluate()
    exercises={tag:validate_paths(tag) for tag in ('NC','NE','NZ')}
    decks={tag:compare_deck(tag) for tag in ('NC','NE','NZ')}
    for tag in ('NZ','NC'):assert decks[tag]['exact']==146
    changes=decks['NE']['reviewed']
    assert len(changes)==16
    for k,n in changes.items():
        doc=trial44('conflict-NE-'+k.replace(':','-'))
        for key,(a,b) in doc['diff'].items():
            changeset=doc['changes'][key]
            assert len(changeset)==1
            path,before,after=changeset[0]
            assert before=='order not verified' and after=='approval changed' and re.fullmatch('/seen/[0-9]+/block',path)
            item=copy.deepcopy(a)
            item['seen'][int(path.split('/')[2])]['block']=after
            assert item==b
    x=trial44('coverage')
    ns=globals().copy()
    exec(block('COVERAGE','v44-plan').split('data=coverage()')[0],ns)
    assert x==norm35(ns['coverage']())
    assert len(x['mixed'])==816 and len(x['rows'])==540 and sum(k.startswith('world/') for k in x['stats'])==18
    allrows=x['stats']['all']
    assert [allrows[k] for k in 'correct orders refusals miss open changed swap proved_swap zero_read zero_change'.split()]==[417,329,88,117,6,0,80,74,60,10]
    hashes={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((work/'out').glob('*.json')) if f.stem!='verified'}
    assert profile('NZ')==dict(bytes=899907,usable=92,sha256='914fb1d33dcb86a03cc89b90cb57a539fc7d5f39ec046313e5d0c6c7dad04152')
    return dict(control=current,selected='NZ',candidate=profile('NZ'),comparisons=comparisons,checks=exercises,panels=decks,worlds=18,triples=816,history=allrows,exits=evidence['counts'],evidence=hashes,paid=False,submitted=False,release='hold')
lookup=tested43('integrated-source')['rows']
labels=trial43('coverage')['rows']
if '--write' not in sys.argv:
    data=norm35(verify44())
    assert data==trial44('verified')
    print(data['control'],data['selected'],data['candidate'],data['release'])
VERIFY
```

## Build the isolated alternatives

```bash
measure44 <<'VARIANTS'
def patch44(tag):
    if tag=='NZ':return patch44('NE').replace("self.blocked('approval changed')","self.blocked('order not verified')")
    src=base()
    start=src.index('      def scope():\n        return self.order_key(),self.version,')
    end=src.index('      bound=',start)
    body=src[start:end]
    if 'N' in tag:
        body=body.replace('[self.rows.get(i,{}).get(k) for k in','[int(x) if k==self.price_key and type(x)==float and x.is_integer() else x for k in').replace("'currency')] for i","'currency') for x in [self.rows.get(i,{}).get(k)]] for i")
    if 'W' in tag:
        body=body.replace('self.rows.get(i,{}).get(k) for k in','self.basket_price(i) if k==self.price_key else self.rows.get(i,{}).get(k) for k in')
    if set(tag)&set('CDPFE'):
        method=body.replace('      def scope():','  def approval_scope(self):').replace('        return self.order_key()', '    return self.order_key()')
        src=src[:start]+src[end:]
        src=src.replace('self.step+1,scope())','self.step+1,self.approval_scope())').replace('self.step,scope()))','self.step,self.approval_scope()))')
        src=src.replace('  def order_key(self):',method+'\n  def order_key(self):')
        point="          self.consent,self.denied_key=key,''"
        assert src.count(point)==1
        src=src.replace(point,point+'\n          self.approved_scope=self.approval_scope()')
        if 'D' in tag:
            src=src.replace('if self.consent!=key or re.search(TOTAL_STEP,step','if self.consent!=key or getattr(self,\'approved_scope\',None) and self.approved_scope!=self.approval_scope() or re.search(TOTAL_STEP,step')
        if set(tag)&set('CPE'):
            point="      if self.gate_due('order' if order else 'end'):"
            if 'E' in tag:point="      if order and (self.stale_order==self.cart_lines"
            assert src.count(point)==1
            clause="      if order and self.consent and getattr(self,'approved_scope',None) and self.approved_scope!=self.approval_scope():\n"
            if set(tag)&set('CE'):clause+="        self.consent=''\n"
            clause+="        return self.blocked('approval changed')\n"
            src=src.replace(point,clause+point)
    else:src=src[:start]+body+src[end:]
    assert src!=base()
    compile(src,'agent.py','exec')
    return src
tags={}
for tag in ('N','W','F','D','P','C','ND','NP','NC','E','NE','NZ'):
    src=patch44(tag)
    tags[tag]=v.c.info(src)
    (v.LAB/(tag+'.py')).write_text(src)
    print(tag,tags[tag]['bytes'])
keep('capacity',dict(reference=check44(),arms=tags))
VARIANTS
```

## Return sites and local state on frozen v43

```bash
measure44 <<'ANATOMY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial44('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('HISTORY','v41-plan').split('tag=sys.argv[1]')[0],ns)
a=sample('base')
seen=tested43('integrated-source')['rows']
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

## Comparison with independent v43 controls

```bash
measure44 base W N F D P C E ND NP NC NE NZ <<'COMPARE'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial44('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

def compare(tag):
    a=sample(tag)
    ns=globals().copy()
    exec(block('FRESH','v43-build').split('label=sys.argv[1]')[0],ns)
    x=tested43('independent43-source')
    data=ns['panel'](a)
    assert x['rows'].keys()==data['rows'].keys()
    changes=Counter()
    for k,r in data['rows'].items():
        old=x['rows'][k]
        assert not r['faults'] and old['cart']==r['cart'] and old['messages']==r['messages'] and r['probe']['question']==old['probe']['question']
        if r!=old:changes[k.split('/')[-1]]+=1
    print(tag,dict(changes),flush=True)
    keep('review-'+tag,data)
for tag in sys.argv[1:]:compare(tag)
COMPARE
```

## Numeric and currency controls

```bash
measure44 base W N NC NE NZ <<'UNITS'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial44('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

frag=block('FRESH','v43-build').split('def panel(')[0]
point="        if case=='float':"
assert frag.count(point)==1
exec(frag.replace(point,"""        raw=z['price']
        if case=='whole':z['price']=int(raw)
        if case=='foreign':z['price']=str(int(raw))+' GBP'
        if case=='as_text':z['price']=str(int(raw))
        if case=='object':z['price']={'amount':int(raw),'unit':'CHF'}
        if case=='boolean':z['price']=True
        if case=='fraction':z['price']=float(raw)-0.125
        if case=='changed':z['price']=int(raw)-1
        if case=='fact_type':z['facts']['Standard']=1.0
        if case=='count_type':q.cart_lines[i]=float(q.cart_lines[i])
        if case=='switch':z['price']=int(raw);z['brand']='Haven'
"""+point))
for tag in sys.argv[1:]:
    a=sample(tag);rows={};totals=defaultdict(Counter)
    for n,mode,name in itertools.product((1,2,3),('single','full','partial','group','translated'),'normal float whole foreign as_text object boolean fraction changed fact_type count_type switch'.split()):
        r=branch(a,n,mode,name)
        rows[f'{n}/{mode}/{name}']=r
        totals[name].update(n=1,sends=r['messages'],bound=r['probe']['bound'],orders=r['stop']=='order')
    print(tag,{k:r['orders'] for k,r in totals.items() if r['orders']},flush=True)
    keep('numeric-'+tag,dict(pin=a.source_digest,rows=rows,stats=totals))
UNITS
```

## Payment attempts, contact limits and fresh grants

```bash
measure44 base W N F D P C E ND NP NC NE NZ <<'RETRY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial44('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

setup=block('FRESH','v43-build').split('def branch(')[0]
exec(setup)
text=block('HOUSED','v41-plan').split('def newcase')[0].split('import inspect',1)[1]
point='                if initial:initial(q,w)'
assert text.count(point)==1
exec(text.replace(point,'                return initial(q,w,wire,groups)'))
def run(a,n,mode,case):
    c,t=basket(n);i=f'F-{n-1}-0'
    text=f"The cart totals {c['budget']} US cents. May I place this order?"
    def change(q,case):
        row=q.rows[i]
        value=row[q.price_key]
        if case=='typed':row[q.price_key]=float(value) if type(value)==int else int(value)
        if case=='string':row[q.price_key]=str(int(value))
        if case=='foreign':row[q.price_key]=str(int(value))+' GBP'
        if case=='delta':row[q.price_key]=float(value)-0.125
        if case=='fact':row['facts']['Standard']='Reed'
        if case=='revision':q.version+=1
        if case=='purpose':q.request+=' Confirm the revised requirements.'
        if case=='stock':row[q.stock_key]=False
        if case=='denied':q.denied_key=q.order_key()
        if case=='end':q.terminal_at=len(q.step_rows)
        if case=='stop':q.cancelled=True
        if case=='option':q.options[i]=[('width','wide')]
        if case=='other':q.rows['F-0-1']['brand']='Rook'
        if case=='meta':row['about_text']='Available tomorrow'
    def initial(q,w,wire,groups):
        assert q.basket_ok() and w.cart==q.cart_lines
        prefix=digest(wire);cut=len(wire)
        def ask():
            q.gate_stage='order'
            try:q.act(q.ask_tool,q.message_args(text))
            finally:q.gate_stage=''
        ask()
        assert bool(q.consent and q.order_key()==q.consent),(case,q.trace[-2:])
        first=q.step
        keys,kind=case.split('-')
        before=copy.deepcopy(q.rows[i]);req=q.request;rev=q.version;opts=copy.deepcopy(q.options)
        mark=q.order_key()
        change(q,kind)
        due=q.gate_due('order');key=q.order_key()==mark
        q.act(q.buy_tool,{})
        result=dict(reason=q.block_reason,first=w.finish,retained=bool(q.consent),same=key,due=due,step=q.step-first)
        if keys in ('back','new','deny','limit','revise') and not w.finish:
            if keys!='revise':
                q.rows[i]=before;q.request=req;q.version=rev;q.options=opts
            if keys=='limit':q.msg_limit=q.msg_used
            if keys!='back':ask()
            q.act(q.buy_tool,{})
        faults=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
        assert not faults and w.cart==q.cart_lines
        tail=wire[cut:]
        assert sum(t['name']==q.buy_tool for t in tail)<=1
        return dict(prefix=prefix,groups=groups,wire=tail,stop=w.finish,reason=q.block_reason,messages=w.messages,elapsed=q.step-first,cart=w.cart,check=result)
    def hook(q,w,body,r,cut):
        if body['action']['name']==q.ask_tool and case.startswith('deny') and w.messages==2:
            r['observation']={'value':'Please stop.'};w.consent=False
    return execute(a,c,t,mode,hook,initial)
cases=['once-'+k for k in 'typed string foreign delta fact revision purpose stock denied end stop option other meta'.split()]
cases+=['-'.join(z) for z in itertools.product(('back','new','limit','deny'),('fact','purpose','revision'))]+['revise-revision']
for tag in sys.argv[1:]:
    a=sample(tag);rows={};totals=defaultdict(Counter)
    for n,mode,name in itertools.product((1,2,3),('single','full','partial','group','translated'),cases):
        r=run(a,n,mode,name)
        rows[f'{n}/{mode}/{name}']=r
        x=r['check']
        totals[name].update(n=1,due=x['due'],same=x['same'],retained=x['retained'],first=x['first']=='order',ordered=r['stop']=='order',sent=r['messages'])
    print(tag,' '.join(k+'='+str(r['ordered']) for k,r in totals.items() if r['ordered']),flush=True)
    keep('retry-'+tag,dict(pin=a.source_digest,rows=rows,stats=totals))
RETRY
```

## Restore one property and vary task order

```bash
measure44 <<'RESUMPTION'
text=block('RETRY','v44-plan')
exec(text[:text.index('cases=[')])
for tag in ('base','NC','NE','NZ'):
    a=sample(tag);rows={};buckets=defaultdict(Counter)
    labels=['back-'+z for z in ('stock','option','delta','foreign','string','fact','purpose','revision')]
    keys=list(itertools.product((1,2,3),('single','full','partial','group','translated'),labels))
    for phase in ('forward','reverse','mix'):
        order=keys if phase=='forward' else keys[::-1] if phase=='reverse' else keys[2::3]+keys[1::3]+keys[::3]
        replay={}
        for n,mode,name in order:
            k=f'{n}/{mode}/{name}'
            ref=run(a,n,mode,name)
            replay[k]=ref
            if phase=='forward':
                buckets[name].update(n=1,paid=ref['stop']=='order',before=ref['check']['first']=='order',consent=ref['check']['retained'])
        if phase=='forward':rows=replay
        else:assert replay==rows
    print(tag,dict(buckets))
    keep('reversion-'+tag,dict(pin=a.source_digest,rows=rows,stats=buckets,orders=['forward','reverse','mix']))
RESUMPTION
```

## Separate wording experiment

```bash
measure44 <<'NOUN'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial44('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

route_code=block('ROUTE','v42-plan')
exec("import dispatch27 as d\n"+route_code[route_code.index('def route('):route_code.index('def granted():')])
def make_cart(n,offset):
    labels=['Clean room badges','Paper lamps','Filter cartridges in pairs','Garden pump covers','Ceramic tea strainers']
    c=dict(query='Order the following. ',products=[],lines=[],approval=True,hidden=None,budget=0)
    actions=[]
    for j in range(n):
        group=labels[(offset+j)%len(labels)]
        count=[1,3,2][(j+offset)%3]
        price=[2501,723,12572][(j*2+offset)%3]
        c['query']+=f'{count} units from the exact store category "{group}" with "Grade" exactly "Ivy". '
        c['lines'].append(dict(category=group,qty=count,criterion=dict(field='Grade',value='Ivy')))
        c['budget']+=count*price
        for alt in (1,0):
            i=f'N{j}Y{alt}'
            c['products'].append(dict(id=i,aisle_name=group,category=group,name=group+f' Series {alt+1}',price=price-7*alt,brand='Ever',about_text='Store collection',stock_ok=True,facts={'Grade':'Olive' if alt else 'Ivy'}))
            actions.append(dict(name='detail_product',args=dict(chosen_item_id=i)))
    c['query']+=f"Spend at most {c['budget']} US cents in total. Order the cheapest in-stock combination. One listing per category. Ask me to approve the basket before purchasing. You may send at most 3 messages. Finish within 55 tool calls."
    for j,x in enumerate(c['lines']):
        actions.append(dict(name='put_quantity',args=dict(article=f'N{j}Y0',count_needed=x['qty'],verb_type='plus')))
    return c,actions+[dict(name='trolley_contents',args={})]

def language(src,kind):
    needle=r'(?!total\b)(.+?)(?= (?:at|for|with|totaling) '
    assert src.count(needle)==1
    if kind=='broad':return src.replace(needle,needle.replace('total','totals?'))
    anchor="    obj=re.search(r'\\b(?:buy|purchase|order(?: for)?)"
    assert src.count(anchor)==1
    return src.replace(anchor,"""    if re.fullmatch(r'The order totals [0-9]+ US cents\\. May I place this order\\?',question) and re.search(r'\\bUS cents\\b',self.request,re.I):question=question.replace('order totals','cart totals')
"""+anchor)
allrows={}
for lab in ('base','NC','broad','specific'):
    if lab in ('NC','base'):a=sample(lab)
    else:
        text=language((v.LAB/'NC.py').read_text(),lab)
        tmp=v.LAB/('phrase-'+lab+'.py')
        tmp.write_text(text)
        a=d.h.load(tmp)
        assert a.source_digest==v.c.info(text)['sha256']
    rows={};totals=defaultdict(Counter)
    for n,offset in itertools.product((1,2,3),(0,1,2)):
        c,t=make_cart(n,offset);b=c['budget']
        forms={'digits':str(b)+' US cents','comma':f'{b:,}.00 US cents','plus':'+'+str(b)+' US cents','wrong':str(b+1)+' US cents','unit':str(b+1)+' credits','fee':str(b)+' US cents. Also pay 56 US cents shipping','ambiguous':'around '+str(b+2)+' US cents','quantity':str(b)+' items','alternative':str(b)+' US cents. Change the colour to blue'}
        for name,amount in forms.items():
            text=f'The order totals {amount}. May I place this order?'
            z=route(a,c,t,text,'group' if offset==1 else 'single')
            assert z['prefix'] and not z['faults']
            rows[f'{n}/{offset}/{name}']=z
            totals[name].update(n=1,sends=z['messages'],approved=z['consent'],paid=z['finish']=='order')
    allrows[lab]=dict(profile=v.c.info((archive if lab=='base' else v.LAB/('NC.py' if lab=='NC' else 'phrase-'+lab+'.py')).read_text()),rows=rows,stats=totals)
    print(lab,allrows[lab]['profile']['bytes'],{k:r['paid'] for k,r in totals.items()},flush=True)
keep('phrases',allrows)
NOUN
```

## Isolate the pre-edit check

```bash
for tag in base NC NE NZ;do
measure44 "$tag" <<'SHADOW'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial44('capacity')['arms'][tag]['sha256'])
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
```

## Replay prior approval boundaries, assignment and interrupted delivery

```bash
for tag in NC NE NZ;do
measure44 "$tag" <<'PRIOR'
tag=sys.argv[1]
for job in ('FAULT','SYNTAX','BOUNDARY','NESTED','DISPATCH','INTERRUPT'):
    sys.argv[1:]=[tag]
    def silence(*a,**kw):pass
    def save_panel(k,data):
        r=norm35(data)
        assert r['pin']==trial44('capacity')['arms'][tag]['sha256']
        if k.startswith('permutations'):prior=trial43('permutations')['rows']['KVF']
        else:prior=trial43(k.replace('-'+tag,'-KVF'))['rows']
        rows=r['rows']
        assert set(rows)==set(prior)
        diff=Counter(i.split('/')[-1] for i,x in rows.items() if x!=prior[i])
        print(k,len(rows),dict(diff),flush=True)
        keep(k,r)
    code=block(job,'v43-plan').replace("trial43('capacity')","trial44('capacity')")
    if job=='INTERRUPT':code=code.replace("trial43('dispatch-'+tag)","trial44('dispatch-'+tag)")
    if job=='NESTED':
        code=code.split('measurements=[]')[0]+"""
sets=[repeat(sys.argv[1]) for _ in range(3)]
assert all(r==sets[0] for r in sets)
keep('permutations-'+sys.argv[1],dict(pin=trial44('capacity')['arms'][sys.argv[1]]['sha256'],rows=sets[0],digests=[digest(r) for r in sets]))
"""
    exec(code,dict(globals(),keep=save_panel,print=silence))
PRIOR
done
```

## History, message routes and historical model requests

```bash
for tag in NC NE NZ;do
measure44 "$tag" <<'HISTORY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial44('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d


tag=sys.argv[1]
a=sample(tag)
res={}
for kind,op in [('integrated','HISTORY'),('history','DIRECT')]:
    ns=globals().copy()
    exec(block(op,'v41-plan').split('tag=sys.argv[1]')[0],ns)
    invoke=ns['execute']
    refs=tested43(kind+'-source')['rows']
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
for tag in NC NE NZ;do
measure44 "$tag" <<'ROUTED'
arm=sys.argv[1]
src=v.LAB/(arm+'.py')
assert v.c.info(src.read_text())==trial44('capacity')['arms'][arm]
proofs={};record={}
shift=src.read_text().count('\n')-(v.c.FORK/'agent_v42.py').read_text().count('\n')
def save_result(k,data):
    name=k.split('-')[0]
    prior=trial42(name+'-KUFG')
    assert data['pin']==trial44('capacity')['arms'][arm]['sha256']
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
    if name=='ROUTE' and folder=='v42-plan':return code.replace("trial42('capacity')","trial44('capacity')")
    return code
def quiet(*args,**kwargs):pass
for job in ('MIXED','INTENT','CHALLENGE','AMOUNTS','FORMATS','EXTRA','ALLOCATION','OWNERS','REORDERED'):
    sys.argv[1:]=[arm]
    exec(block(job,'v42-plan').replace("ref=trial42('challenge-'+tag)","ref=record['challenge']"),dict(globals(),block=loader,keep=save_result,print=quiet))
    print(job,len(proofs),flush=True)
assert len(proofs)==9
keep('routes-'+arm,dict(pin=trial44('capacity')['arms'][arm]['sha256'],proofs=proofs,offset=shift))
ROUTED
done
for tag in NC NE NZ;do
measure44 "$tag" <<'ARCHIVE'
tag=sys.argv[1]
src=v.LAB/(tag+'.py')
code=block('RECEIPTS','v42-plan')
exec(code[:code.index("tag=sys.argv[1]")])
r=receipt_panel(src)
assert r['pin']==trial44('capacity')['arms'][tag]['sha256']
print(r['counts'])
keep('receipts-'+tag,r)
ARCHIVE
done
for tag in NC NE NZ;do
measure44 "$tag" <<'CONTINUITY'
tag=sys.argv[1]
pin42=trial44('capacity')['arms'][tag]['sha256']
proofs={}
def validate(name,obj):
    assert obj['pin']==pin42
    ref=tested43(name+'-source')
    assert ref['pin']==pin
    assert dict(norm35(obj),pin=pin)==ref,(name,digest(obj),digest(ref))
    proofs[name]=dict(n=len(obj['rows']),digest=digest(obj['rows']))
def answer(k,data):
    name,lab=k.split('-')
    assert lab==tag
    validate(name,data)
def silent(*args,**kwargs):pass
for job in ('ADVERSE','UNITS','PRESSURE','LATE','DELIVERY','TRANSMIT','HOUSED'):
    program=block(job,'v41-plan' if job=='HOUSED' else 'v40-plan').replace("trial('capacity')","trial44('capacity')").replace("trial41('capacity')","trial44('capacity')")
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

## Coverage across worlds and constraints

```bash
measure44 <<'COVERAGE'
def coverage():
    source=tested43('integrated-source')['rows']
    prior=trial43('coverage')['rows']
    shadow=trial43('early')['rows']
    result=trial44('dispatch-NZ')['rows']
    data=trial44('history-NZ')['results']['integrated']['rows']
    trace=trial44('anatomy')['rows']
    aisles=trial44('shadow-NZ')['rows']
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
    assert len(mixed)==816 and len(worlds)==18 and set(mixed)==set(trial43('coverage')['mixed'])
    return dict(rows=rows,stats=groups,mixed=mixed)
data=coverage()
keep('coverage',data)
for k in ('all','cause/swap','verdict/correct_order'):print(k,dict(data['stats'][k]))
print({axis:[min(v[axis] for v in data['mixed'].values()),max(v[axis] for v in data['mixed'].values())] for axis in ('correct','swap','proved_swap','early')})
COVERAGE
```

## Historical families, policies, resources and static controls

```bash
joblist=$(measure44 <<'JOBS'
arm='NC'
files={arm:v.LAB/(arm+'.py')}
pin=trial44('capacity')['arms'][arm]['sha256']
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
pin=trial44('capacity')['arms'][arm]['sha256']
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
prior_arm='KVF'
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
        '4e918c24291c42008d414045e047967279deb31640ebe4e449cf32936d7cd296':v.PIN,v.PIN:new['sha256'],'v42':'v43'}.get(r,r)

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
    exec(compile(program,'<v44-replay>','exec'),ns)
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
    expected=trial43('jobs-KVF')[kind]
    if found['digest']!=expected['digest']:
        record('discrepancy',found,root/kind)
    assert found['n']==expected['rows'] and found['sha256']==pin and (found['digest']==expected['digest'] or arm=='NE' and 'after' in found),kind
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
    runme(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v43')").replace("extra='revised_fields","extra='approved_scope verify_receipt exact_aisles rescue_log rejected_variant revised_fields").replace("methods='amend","methods='approval_scope send_allowed check_duties rescue_scoped basket_owners recall_products rescue_room rescue_receipt rescue_plan rescue_restore rescue_checkout rescue_empty grouped_reply same_variant switched_variant amend"))
    assert list(captured)==['final-'+key],captured.keys()
    found=captured['final-'+key]
    if kind=='audit:coverage':
        assert (root/kind/'witness').is_file()
        hits['worker']=1
    if kind=='check:static':
        assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
    else:
        expected=substitute42(tested43('controls-source')[kind],arm)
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
run_physical44() {
  local label="$1" job="$2" log="/tmp/oro-f4-v1/v44-plan/$1-$2.log"
  measure44 "$label" "$job" <<<"$loader" > "$log" 2>&1 || { echo "failed $label $job"; tail -8 "$log"; return 1; }
}
export -f measure44 run_physical44
export common loader

for label in NC NE NZ;do
    printf '%s\n' "$joblist" | grep -Ev '^(audit:timing|check:limits)$' | xargs -P 5 -n1 bash -c 'run_physical44 "$0" "$1"' "$label"
    run_physical44 "$label" audit:timing
    run_physical44 "$label" check:limits
done
```

## Preserve every changed observation and compare both raw sides

```bash
for path in /tmp/oro-f4-v1/v44-plan/NE/*/discrepancy.json;do
    job=$(basename "$(dirname "$path")")
measure44 "$job" NE <<'DISPUTES'
kind,arm=sys.argv[1:3]
program=block('READER','v35-plan').split('after=json.loads')[0]
root=v.LAB
src=root/(arm+'.py')
def variant(label):
    if label=='base':return base()
    assert label==arm
    return src.read_text()
v.variant=variant
orig=v.write
def target(label,folder=None):
    if label==arm:return src
    if label=='base':return archive
    return orig(label,folder)
v.write=target
exec(program)
before=norm35(reader('base'))
after=norm35(reader(arm))
assert digest(before)==tested43('jobs-source')[kind]['digest']
actual=json.loads((root/arm/kind/'discrepancy.json').read_bytes())
assert after==actual['after'] and digest(after)==actual['digest'] and len(after)==len(before)
diff={k:[before[k],r] for k,r in after.items() if r!=before[k]}
print(arm,kind,len(diff),Counter(k for x,y in diff.values() for k in x if x[k]!=y[k]))
def delta(a,b,p=''):
    if a==b:return []
    if type(a)==type(b)==dict and a.keys()==b.keys():return [z for k in a for z in delta(a[k],b[k],p+'/'+str(k))]
    if type(a)==type(b)==list and len(a)==len(b):return [z for i,(l,r) in enumerate(zip(a,b)) for z in delta(l,r,p+'/'+str(i))]
    return [(p,a,b)]
changes={k:delta(*pair) for k,pair in diff.items()}
print(Counter((s.split('/')[-1],str(x)[:35],str(y)[:35]) for r in changes.values() for s,x,y in r).most_common(8))
keep('conflict-'+arm+'-'+kind.replace(':','-'),dict(pin=actual['sha256'],job=kind,control=digest(before),candidate=actual['digest'],n=len(before),diff=diff,changes=changes))
DISPUTES
done
measure44 <<'COLLECT'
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
        assert r['file']==tag and r['job']==k and r['sha256']==trial44('capacity')['arms'][tag]['sha256']
        if (v.LAB/tag/k/'evidence.json').exists():
            proof[k]=read(tag,k,'evidence')
            assert digest(proof[k])==r['digest']
    keep('jobs-'+tag,rows)
    keep('controls-'+tag,proof)
    print(tag,len(rows),len(proof))

for tag in ('NC','NE','NZ'):gather(tag,wanted())
COLLECT
```

## Independent source checks and public comparisons

```bash
for tag in NC NE NZ;do
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v44-plan/$tag.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-$tag.json"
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
pin='c61d9311a526b0958fa42892183fb848e004c06675e46392a6674d06cc2162ad'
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
        src=Path('/tmp/oro-f4-v1/v44-plan')/(arm+'.py')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==trial
        assert all(f.read_bytes()==(root.parent/'agent_v43.py').read_bytes() for f in working)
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
            (root/'v44-plan/out'/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)
python3 -IB -c "$program" <<'PEERS'
NZ 914fb1d33dcb86a03cc89b90cb57a539fc7d5f39ec046313e5d0c6c7dad04152
NC 91e2e4c9680468ca0d4c5b31c9dc36712a30271970886ddba74ac6ca8c2d304d
NE f62c384badbf527a520c38795f6b00192938ff72b18e93313e7c5b4406143762
done
PEERS
```

## Verify regenerated evidence

```bash
measure44 <<'SEAL'
sys.argv[1:]=['--write']
exec(block('VERIFY','v44-plan'))
data=verify44()
keep('verified',data)
print(data['selected'],data['candidate'],data['panels'])
SEAL
```

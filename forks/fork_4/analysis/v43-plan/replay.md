# fork_4 v43 disposable comparisons after v42

Use the first two blocks together in a fresh shell in private/oro to verify the evidence. Regeneration uses the first block and then blocks three onward in an isolated copy with the recorded local inputs and a fresh temporary directory. The working version remains v42. The comparisons use no new model requests or external services. Public peer counts and timings may move.
## Frozen input and readers

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v43-plan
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
v.BASE='84bc42e081e3ea0f65e220a50d4d8a16cd84fbe5'
v.PIN='4e918c24291c42008d414045e047967279deb31640ebe4e449cf32936d7cd296'
v.LAB=Path('/tmp/oro-f4-v1/v43-plan')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v43-plan'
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
    raw=v.c.git(v.BASE,'agent_v42.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v42.py',))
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
b=p.parent/'v42-build'
build='3c242506941bdb366b6a4a42a177a0c678695ce3'
def write39(k,x,folder=b/'out'):
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v39-build')
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}

pin=v.PIN
archive=v.c.FORK/'agent_v42.py'
def check43():
    src=base().encode()
    assert v.c.git(build,'agent.py')==v.c.git(build,'dist/agent.py')==src
    assert tested42('verified')['identity']['sha256']==pin and len(src)==899084
    for name in ('agent_v42.json','dist/gate-v42.json'):
        raw=v.c.git(v.BASE,name)
        assert raw==(v.c.FORK/name).read_bytes()
    assert json.loads(archive.with_suffix('.json').read_bytes())['build_commit']==build
    assert v.c.git(build,'analysis/v42-build/out/verified.json')==(b/'out/verified.json').read_bytes()
    return dict(sha256=pin,freeze=v.BASE,build=build,bytes=len(src))
def trial(k):return out(k,'v40-plan')

def tested40(k):return out(k,'v40-build')
def trial41(k):return out(k,'v41-plan')

def tested41(k):return out(k,'v41-build')
def trial42(k):return out(k,'v42-plan')

def tested42(k):return out(k,'v42-build')
def trial43(k):return json.loads((work/'out'/(k+'.json')).read_bytes())
COMMON
)
measure43() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
```

## Verify the saved maps

```bash
measure43 <<'VERIFY'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
prior_arm='KUFG'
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
        'c5e4652feb69a7b55fb4fada896be8bf7b153e6bb9f2ab02360ddf039dc3671a':v.PIN,v.PIN:new['sha256'],'v41':'v42'}.get(r,r)

def variant(code):
    if code=='base':return base()
    raise ValueError(code)
@cache
def profile(label):
    return v.c.info(base()) if label=='base' else trial43('capacity')['arms'][label]
def compare_deck(tag):
    rows=trial43('jobs-'+tag);ctrl=trial43('controls-'+tag)
    pin=profile(tag)['sha256']
    assert sorted(rows)==wanted() and len(ctrl)==45
    priorjobs=tested42('jobs-source')
    previous=tested42('controls-source')
    total=0
    for kind,x in rows.items():
        assert x['job']==kind and x['file']==tag and x['sha256']==pin and any(x['hits'].values())
        if kind not in ctrl:
            old=priorjobs[kind]
            assert (x['rows'],x['digest'])==(old['rows'],old['digest'])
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
            methods={'Runtime.act'}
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
    orig=trial43('origin-'+tag)
    assert orig['sha256']==pin and orig['static_checks_pass'] and not orig['team']['unique_unexplained_matches']
    g=trial43('scan-'+tag)
    assert g['ok'] and g['disposable'] and g['compared']>=457 and g['artifact_sha256']==pin
    assert g['source_bytes']==g['artifact_bytes']==profile(tag)['bytes']<900000
    tape=trial43('receipts-'+tag)
    assert tape['pin']==pin and tape['episodes']==tested42('receipts-source')['episodes'] and tape['counts']==tested42('receipts-source')['counts']
    return dict(jobs=len(rows),observations=total,retained=146,exact=146,reviewed=0,inherited=34,controls=11,compared=g['compared'],delta=ctrl['audit:timing']['medians'],limit=ctrl['check:limits']['result']['median_ms'],prefixes=74,identical=65)

def score_disputes():
    full=trial43('disputed')
    records=trial43('jobs-RSKVB')
    expected=tested42('jobs-source')
    wide=trial43('capacity')['arms']['RSKVB']['sha256']
    assert len(records)==164 and len(full)==14
    assert set(records).isdisjoint(full) and set(records)|set(full)|{'matrix:kept-prior','matrix:kept-interface'}=={k for k in expected if not k.startswith(('audit:','check:'))}
    for k,item in records.items():
        assert item['sha256']==wide and item['job']==k and any(item['hits'].values())
        if 'rows' in item:assert item['digest']==expected[k]['digest']
        else:assert item['digest']==digest(trial43('controls-RSKVB')[k])
    counts=Counter()
    for name,x in full.items():
        assert x['sha256']==wide and digest(x['before'])==expected[name]['digest'] and digest(x['after'])==x['digest']
        assert x['before'].keys()==x['after'].keys() and len(x['after'])==expected[name]['rows']
        for k,y in x['after'].items():
            b=x['before'][k]
            if b==y:continue
            counts.update(rows=1,valid=bool(b.get('valid') and not y.get('valid')),unknown=bool(b.get('unknown_order')),wrong=bool(b.get('wrong') and not y.get('wrong')),added=bool(y.get('wrong') and not b.get('wrong')),done=bool(b.get('done') and not y.get('done')),calls=y['calls']-b['calls'],extra=y['calls']>b['calls'])
    assert counts==dict(rows=235,valid=48,unknown=2,wrong=73,added=0,done=18,calls=797,extra=193)
    legacy=trial43('legacy')
    for section,n,delta in (('interface',216,54),('prior',406,8)):
        for tag in ('KVF','KVB','RSKVB'):
            d=legacy[section+'/'+tag]
            assert d['counts']['n']==n and len(d['changes'])==(delta if tag=='RSKVB' else 0)
            assert (d['before']==d['after'])==(tag!='RSKVB')
    return counts

def fault_results(arms):
    ref=trial43('fault-base')
    counts={}
    for tag in ['base',*arms]:
        z=trial43('fault-'+tag)
        assert z['pin']==profile(tag)['sha256'] and len(z['rows'])==396
        assert set(z['rows'])==set(ref['rows'])
        for k,y in z['rows'].items():
            x=ref['rows'][k]
            assert not y['faults'] and y['prefix'] and y['before']==x['before'] and x['cart']==y['cart'] and x['messages']==y['messages'],(tag,k)
            if y['finish']=='order':assert x==y,(tag,k)
            if k.split('/')[-1] in 'clean plain last prior end pure'.split():assert x==y and y['finish']=='order'
        counts[tag]=dict(grants=sum(z['consent'] for z in z['rows'].values()),orders=sum(z['finish']=='order' for z in z['rows'].values()))
        if tag=='KVF':
            keys={k.split('/')[-1] for k,y in z['rows'].items() if ref['rows'][k]['finish']=='order' and y['finish']!='order'}
            assert keys==set('cap currency end_cap fact option price renamed request version'.split())
    assert counts['base']==dict(grants=270,orders=171) and counts['KVF']==dict(grants=135,orders=90)
    boundary=trial43('boundary-base')['rows']
    for tag in ('base','KVB','KVF','RSKVB'):
        z=trial43('syntax-'+tag)
        assert z['pin']==profile(tag)['sha256'] and len(z['rows'])==180 and z['rows']==trial43('syntax-base')['rows']
        rows=tested42('freshquote-source')['rows']
        assert digest(rows)==z['prior'] and digest(rows|z['changes'])==z['current']
        assert len(z['changes'])==dict(base=0,KVB=9,KVF=9,RSKVB=18)[tag]
        for k,y in z['changes'].items():
            assert k.split('/')[-1] in ('revision','marked') and rows[k]['finish']=='order' and not y['finish']
        if tag=='RSKVB':continue
        d=trial43('boundary-'+tag)
        assert d['pin']==profile(tag)['sha256'] and len(d['rows'])==252
        for k,r in d['rows'].items():
            x=boundary[k]
            if '/after/' in k:assert r==x
            elif k.endswith(('/metadata','/reorder')):
                assert (r['finish']=='order')==(tag!='KVB')
            elif k.endswith(('/normal','/unrelated')):assert r==x and r['finish']=='order'
            elif tag=='KVF':assert not r['consent'] and not r['finish']
    return counts
def confirm_paths(tag):
    identity=profile(tag)['sha256']
    history=trial43('history-'+tag)
    assert history['pin']==identity
    totals={}
    for mode,n in [('integrated',703),('history',578)]:
        expected=tested42(mode+'-source')['rows']
        current=history['results'][mode]
        assert len(expected)==n and current['rows'].keys()==expected.keys()
        for k,r in expected.items():assert current['rows'][k]==[digest(r['candidate'])]*2
        totals[mode]=current['stats']
        assert current['stats']==tested42(mode+'-source')['stats']
    c=trial43('continuity-'+tag)
    assert c['pin']==identity and len(c['proofs'])==9
    for name,pf in c['proofs'].items():
        rows=tested42(name+'-source')['rows']
        assert pf==dict(n=len(rows),digest=digest(rows))
    receipts=trial43('receipts-'+tag)
    assert receipts['pin']==identity and dict(receipts,pin=pin)==tested42('receipts-source')
    if tag!='RSKVB':
        routed=trial43('routes-'+tag)
        assert routed['pin']==identity and len(routed['proofs'])==9
        assert routed['offset']==patch43(tag).count('\n')-base().count('\n')
        for k,j in routed['proofs'].items():assert j==tested42('routes-source')['proofs'][k+'-KUFG']
    dispatch=trial43('dispatch-'+tag)
    assert dispatch['pin']==identity and dict(dispatch,pin=pin)==trial43('dispatch-base')
    assert len(dispatch['rows'])==365
    return totals
def confirm_all():
    recipe=block('VARIANTS','v43-plan')
    exec(recipe[:recipe.index('tags={}')],globals())
    cap=trial43('capacity')
    assert check43()==cap['reference']
    for path in files.values():assert path.read_bytes()==archive.read_bytes()
    for tag,obj in cap['arms'].items():assert v.c.info(patch43(tag))==obj and obj['bytes']<900000
    chosen='KVF'
    assert profile(chosen)['bytes']==899543 and profile(chosen)['sha256']=='c61d9311a526b0958fa42892183fb848e004c06675e46392a6674d06cc2162ad'
    identify=trial43('anatomy')
    assert len(identify['rows'])==132 and identify['pin']==pin
    old=trial42('anatomy')['rows']
    assert set(identify['rows'])==set(old)
    for k,z in identify['rows'].items():
        x=old[k]
        assert z['actual']==x['actual'] and z['entry']==x['entry'] and z['category']==x['category']
        assert z['exit']==(None if x['exit'] is None else x['exit']+7)
    assert trial43('early')['pin']==pin
    cache_rows=trial43('cache')
    assert cache_rows['pin']==profile(chosen)['sha256'] and len(cache_rows['rows'])==417
    assert Counter(tuple(x['affected']) for x in cache_rows['rows'].values())=={():357,('key_memo','owners_seen'):60}
    assert cache_rows['stats']['swap']==dict(n=80,proved=6,different=6,incomplete=68,changed=6)
    pair=trial43('permutations')
    assert pair['pin']==profile(chosen)['sha256'] and pair['digests']==[digest(pair['rows'])]*3
    assert len(pair['rows']['base'])==len(pair['rows'][chosen])==63
    for k,x in pair['rows']['base'].items():
        y=pair['rows'][chosen][k]
        assert x['finish']=='order' and not x['faults'] and not y['faults'] and x['messages']==y['messages']==1
        if k.endswith(('/last_fact','/nested_change')):assert not y['consent'] and not y['finish'] and y['sent']==x['sent'][:1]
        else:assert y==x,k
    cov=trial43('coverage')
    ns=globals().copy()
    exec(block('COVERAGE','v43-plan').split('\ndata=coverage()')[0],ns)
    assert norm35(ns['coverage']())==cov
    paths={tag:confirm_paths(tag) for tag in ('KVF','KVB','RSKVB')}
    panels={tag:compare_deck(tag) for tag in ('KVB','KVF')}
    faults=fault_results(cap['arms'])
    wide=score_disputes()
    interrupt=trial43('interrupt-KVF')
    assert interrupt['pin']==profile(chosen)['sha256'] and len(interrupt['rows'])==200
    assert dict(interrupt,pin=profile('KVB')['sha256'])==trial43('interrupt-KVB')
    for k,r in interrupt['rows'].items():
        kind=k.split('/')[-1]
        assert sum(t['name']=='submit_purchase' for t in r['wire'])==int(kind in ('unchanged','charged','pending'))
        if kind in ('charged','pending'):assert r['held'] and r['wire'][-1]['name']=='submit_purchase'
        if kind=='read':assert not r['log'] and not r['basket']
    return dict(reference=cap['reference'],selected=chosen,candidate=profile(chosen),release='hold',paid=False,submitted=False,
        disputed=wide,panels=panels,paths=paths,approvals=faults,coverage=cov['stats']['all'],interrupt=interrupt['stats'],
        files={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((work/'out').glob('*.json')) if f.stem!='verified'})
verified=norm35(confirm_all())
if sys.argv[1:]==['--record']:keep('verified',verified)
else:assert verified==trial43('verified')
print(verified['selected'],verified['candidate'],verified['panels']['KVF'],verified['disputed'])
VERIFY
```

## Build isolated candidates

```bash
measure43 <<'VARIANTS'
def patch43(tag):
    src=base()
    mark="      sent=(self.step+1,self.order_key()) if self.msg_used"
    before="""sent is None or data.get('replayed',False) is False and type(data.get('step')) is int
            and data['step']==self.step and sent==(self.step,self.order_key())"""
    assert src.count(mark)==src.count(before)==1
    key='self.order_key()'
    if 'V' in tag:key+=',self.version'
    if 'B' in tag:key+=",_dump([self.request,self.charges,self.money,[self.rows.get(i) for i in self.cart_lines]])"
    if 'F' in tag:
        key+=",json.dumps([self.request,self.charges,self.money,[[self.rows.get(i,{}).get(k) for k in (self.stock_key,self.price_key,'name','title','facts','brand','aisle_name','currency')] for i in sorted(self.cart_lines)]],sort_keys=True,default=str)"
    if 'K' in tag:
        bind=f"""      def scope():
        return {key}
      bound=(self.step+1,scope()) if self.cart_lines and self.order_question(text) else None
"""
    else:bind="""      bound=self.step+1 if self.cart_lines and self.order_question(text) else None
"""
    terms=[]
    if 'R' in tag:terms.append("data.get('replayed',False) is False")
    if 'S' in tag:
        terms+=["data.get('finished') is False","type(data.get('step')) is int and data['step']==self.step","self.env.count==count+1"]
    if 'L' in tag:
        terms+=["data.get('finished',False) is False","type(data.get('step',self.step)) is int and data.get('step',self.step)==self.step","self.env.count==count+1"]
    if 'K' in tag:terms.append("bound==(self.step,scope())")
    elif 'S' in tag:terms.append("bound==self.step")
    after='('+before+')\n            and (bound is None or '+('\n            and '.join(terms))+')'
    ans=src.replace(mark,bind+mark).replace(before,after)
    compile(ans,'agent.py','exec')
    return ans
tags={}
for tag in ('R','K','KVB','KVF','RS','RSK','RSKV','RLKVB','RSKVB'):
    src=patch43(tag)
    tags[tag]=v.c.info(src)
    (v.LAB/(tag+'.py')).write_text(src)
    print(tag,tags[tag]['bytes'])
keep('capacity',dict(reference=check43(),arms=tags))
VARIANTS
```

## Record returns in the physical program

```bash
measure43 <<'ANATOMY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial43('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('HISTORY','v41-plan').split('tag=sys.argv[1]')[0],ns)
a=sample('base')
seen=tested42('integrated-source')['rows']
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

## Exercise first, repeated and final-duty replies

```bash
for tag in base R K RS RSK RSKV RLKVB RSKVB KVB KVF;do
measure43 "$tag" <<'FAULT'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial43('capacity')['arms'][tag]['sha256'])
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

def fault_panel(a):
    rows={};totals=defaultdict(Counter)
    for n,offset in itertools.product((1,2,3),(0,1,2)):
        c,t=make_cart(n,offset)
        b=c['budget']
        cases='clean plain legacy no_step no_end bad_step old future bool_step replay marker numeric final count cap version stock price fact renamed request fee currency option units denied later mixed conflict condition error no_contact no_room last prior prior_replay prior_cap end end_replay end_cap pure amount notice notice_replay'.split()
        for name in cases:
            text=f'The basket totals {b} US cents. May I place this order?'
            if name=='amount':text=f'The basket totals {b+1} US cents. May I place this order?'
            if name=='pure':text='May I place this order?'
            if name.startswith('notice'):text=f'Do you approve this basket for a total of {b} US cents?'
            def initial(q,w):
                if name=='no_contact':q.no_contact=True
                if name=='no_room':q.msg_limit=q.msg_used
                if name=='last':q.msg_limit=q.msg_used+1
                if name.startswith(('prior','end')):q.msg_used+=1
                if name.startswith('end'):q.process.append(dict(when='end',step='Notify the shopper before finishing.'))
            def change(q,w,r,t,e):
                if t['name']!=q.ask_tool:return
                key='N0Y0'
                if name=='plain':r.pop('replayed')
                if name=='legacy':r.clear();r['observation']={'value':'Yes.'}
                if name=='no_step':r.pop('step')
                if name=='no_end':r.pop('finished')
                if name=='bad_step':r['step']=str(r['step'])
                if name=='bool_step':r['step']=True
                if name=='old':r['step']-=1
                if name=='future':r['step']+=1
                if name.endswith('replay'):r['replayed']=True
                if name=='marker':r['replayed']='false'
                if name=='numeric':r['replayed']=0
                if name=='final':r['finished']=True
                if name=='count':q.env.count+=1
                if name.endswith('cap'):q.budget=b+1
                if name=='version':q.version+=1
                if name=='request':q.request+=' Confirm suitability before proceeding.'
                if name=='fee':q.charges+=1
                if name=='stock':q.rows[key][q.stock_key]=False
                if name=='currency':q.rows[key]['currency']='GBP'
                if name=='price':q.rows[key]['price']-=1
                if name=='fact':q.rows[key]['facts']['Grade']='Olive'
                if name=='renamed':q.rows[key]['name']='Not the quoted item'
                if name=='option':q.options[key]=[('color','Slate')]
                if name=='units':q.cart_lines[key]+=1
                if name=='denied':r['observation']={'value':'No.'}
                if name=='later':r['observation']={'reply':'Wait until tomorrow.'}
                if name=='mixed':r['observation']={'reply':'Yes.','answer':'No.'}
                if name=='conflict':r['observation']={'reply':'Yes.','value':'Please stop.'}
                if name=='condition':r['observation']={'reply':'Yes, only if the total drops.'}
                if name=='error':r['observation']['error']='not delivered'
                e.append(copy.deepcopy(r))
            commit=name not in ('old','future','bool_step','bad_step','legacy','no_step','no_end','count','final','units')
            z=route(a,c,t,text,'group' if offset==1 else 'single',change,initial,commit)
            assert z['prefix'] and not z['faults'],(name,z)
            rows[f'{n}/{offset}/{name}']=dict(z,commit=commit)
            totals[name].update(n=1,sent=bool(z['sent']),consent=z['consent'],passed=z['gate'],order=z['finish']=='order',told=z['notified'])
    return dict(pin=a.source_digest,rows=rows,stats=totals)
tag=sys.argv[1]
a=sample(tag)
data=fault_panel(a)
keep('fault-'+tag,data)
print(tag,len(data['rows']),{k:[x['consent'],x['order']] for k,x in data['stats'].items() if x['consent'] or x['order']},flush=True)
FAULT
done
```

## Separate message meaning and approval freshness

```bash
for tag in base KVB RSKVB KVF;do
measure43 "$tag" <<'SYNTAX'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial43('capacity')['arms'][tag]['sha256'])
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

tag=sys.argv[1]
a=sample(tag)
rows={};tally=defaultdict(Counter)
for n,offset in itertools.product((1,2,3),(0,1,2)):
    c,t=make_cart(n,offset);b=c['budget']
    examples={x+'-'+k:f'The {x} totals {amt} US cents.' for x in ('order','basket','cart') for k,amt in (('digits',str(b)),('decimal',f'{b:,}.00'),('positive','+'+str(b)),('wrong',str(b+1)))}
    examples.update(unit=f'The basket totals {b+1} credits.',foreign=f'El total de la cesta es {b+1} centavos.',split=f'The basket totals {b} US cents. Shipping costs 55 US cents.',approx=f'The basket totals around {b+1} US cents.',notice=f'The basket totals {b+1} US cents.',purpose=f'The cart holds {b+1} items.',exact=f'The total is {b} US cents.',alias=f'The amount due is {b+1} US cents.')
    for name,prefix in examples.items():
        text=prefix+('' if name=='notice' else ' May I place this order?')
        def change(q,w,r,t,e):
            if t['name']==q.ask_tool:
                reply=r['observation']['value']
                e.append(dict(reply=reply,grants=q.grants(reply,text),basket=q.grants(reply,text.replace('The order totals','The basket totals')),quote=q.quote_matches(text),exact=q.quote_matches(text,True)))
        z=route(a,c,t,text,'group' if offset==1 else 'single',change)
        assert not z['faults'] and z['prefix']
        rows[f'{n}/{offset}/{name}']=z
        tally[name].update(n=1,sends=bool(z['sent']),grant=z['consent'],paid=z['finish']=='order',told=z['notified'],renamed=sum(e['basket']!=e['grants'] for e in z['events']))
exec(block('FRESH','v42-build').split('label=sys.argv[1]')[0])
fresh=unseen42(a)
ref=tested42('freshquote-source')
changes={k:v for k,v in fresh['rows'].items() if v!=ref['rows'][k]}
print(tag,len(changes),{k:[x['sends'],x['paid'],x['renamed']] for k,x in tally.items()})
keep('syntax-'+tag,dict(pin=a.source_digest,rows=rows,stats=tally,prior=digest(ref['rows']),current=digest(fresh['rows']),changes=changes))
SYNTAX
done
for tag in base KVB KVF;do
measure43 "$tag" <<'BOUNDARY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial43('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d
route_code=block('ROUTE','v42-plan')
route_code=route_code.replace("        if same and decision[0] and commit:q.act(q.buy_tool,{})","        if same and decision[0] and commit:\n            after_gate(q)\n            q.act(q.buy_tool,{})")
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

tag=sys.argv[1]
a=sample(tag)
rows={};tally=defaultdict(Counter)
for n,offset in itertools.product((1,2,3),(0,1,2)):
    c,t=make_cart(n,offset);b=c['budget']
    text=f'The basket totals {b} US cents. May I place this order?'
    for mode in ('before','after'):
        for scenario in 'normal stock fact version price cap currency quantity request option metadata reorder unrelated charge'.split():
            def shift(q):
                key='N0Y0';z=q.rows[key]
                if scenario=='stock':z[q.stock_key]=False
                if scenario=='fact':z['facts']['Grade']='Olive'
                if scenario=='version':q.version+=1
                if scenario=='price':z['price']-=1
                if scenario=='cap':q.budget+=1
                if scenario=='currency':z['currency']='GBP'
                if scenario=='quantity':q.cart_lines[key]+=1
                if scenario=='request':q.request+=' Confirm suitability before proceeding.'
                if scenario=='option':q.options[key]=[('color','Slate')]
                if scenario=='metadata':z['about_text']='Another store introduction'
                if scenario=='reorder':q.rows[key]=dict(reversed(list(z.items())))
                if scenario=='unrelated':q.rows['N0Y1']['about_text']='Unrelated offer'
                if scenario=='charge':q.charges+=1
            def change(q,w,r,t,e):
                if mode=='before' and t['name']==q.ask_tool:shift(q)
            def after_gate(q):
                if mode=='after':shift(q)
            z=route(a,c,t,text,'group' if offset==1 else 'single',change)
            assert z['prefix'] and not z['faults']
            rows[f'{n}/{offset}/{mode}/{scenario}']=z
            tally[mode+'/'+scenario].update(n=1,sends=bool(z['sent']),grant=z['consent'],paid=z['finish']=='order')
print(tag,{k:v['paid'] for k,v in tally.items() if v['paid']})
keep('boundary-'+tag,dict(pin=a.source_digest,rows=rows,stats=tally))
BOUNDARY
done
measure43 <<'NESTED'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial43('capacity')['arms'][tag]['sha256'])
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

def repeat(tag):
    a=sample(tag);rows={}
    for n,offset in itertools.product((1,2,3),(0,1,2)):
        c,t=make_cart(n,offset);b=c['budget']
        text=f'The basket totals {b} US cents. May I place this order?'
        for name in 'normal nested nested_change description other last_fact first_quote'.split():
            def initial(q,w):
                q.rows['N0Y0']['facts']['Details']={'Series':'P','Port':'A'}
                if name=='first_quote':q.msg_limit=q.msg_used+1
            def change(q,w,r,t,e):
                if t['name']!=q.ask_tool:return
                if name=='nested':q.rows['N0Y0']['facts']['Details']={'Port':'A','Series':'P'}
                if name=='nested_change':q.rows['N0Y0']['facts']['Details']['Port']='B'
                if name=='description':q.rows['N0Y0']['about_text']='Another introduction'
                if name=='other':q.rows['N0Y1']['facts']['Grade']='Rose'
                if name=='last_fact':q.rows[f'N{n-1}Y0']['facts']['Grade']='Rose'
            z=route(a,c,t,text,'group' if offset==1 else 'single',change,initial)
            rows[f'{n}/{offset}/{name}']=z
    return rows
measurements=[]
for phase in (('base','KVF'),('KVF','base'),('base','KVF')):
    pair={}
    for tag in phase:pair[tag]=repeat(tag)
    measurements.append(pair)
    assert pair==measurements[0]
for k,x in pair['base'].items():
    y=pair['KVF'][k]
    assert x['finish']=='order' and not x['faults'] and not y['faults'] and x['messages']==y['messages']==1
    if k.endswith(('/last_fact','/nested_change')):assert not y['consent'] and not y['finish'] and y['sent']==x['sent'][:1]
    else:assert y==x,k
keep('permutations',dict(rows=pair,digests=[digest(p) for p in measurements],pin=trial43('capacity')['arms']['KVF']['sha256']))
print(len(pair['KVF']),len(measurements))
NESTED
```

## Replay ordinary and direct store histories

```bash
for tag in RSKVB KVB KVF;do
measure43 "$tag" <<'HISTORY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial43('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d


tag=sys.argv[1]
a=sample(tag)
res={}
for kind,op in [('integrated','HISTORY'),('history','DIRECT')]:
    ns=globals().copy()
    exec(block(op,'v41-plan').split('tag=sys.argv[1]')[0],ns)
    invoke=ns['execute']
    refs=tested42(kind+'-source')['rows']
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

## Stop archived requests at divergence and compare previous panels

```bash
for tag in RSKVB KVB KVF;do
measure43 "$tag" <<'ARCHIVE'
tag=sys.argv[1]
src=v.LAB/(tag+'.py')
code=block('RECEIPTS','v42-plan')
exec(code[:code.index("tag=sys.argv[1]")])
r=receipt_panel(src)
assert r['pin']==trial43('capacity')['arms'][tag]['sha256']
print(r['counts'])
keep('receipts-'+tag,r)
ARCHIVE
done
for tag in RSKVB KVB KVF;do
measure43 "$tag" <<'CONTINUITY'
tag=sys.argv[1]
pin42=trial43('capacity')['arms'][tag]['sha256']
proofs={}
def validate(name,obj):
    assert obj['pin']==pin42
    ref=tested42(name+'-source')
    assert ref['pin']==pin
    assert dict(norm35(obj),pin=pin)==ref,(name,digest(obj),digest(ref))
    proofs[name]=dict(n=len(obj['rows']),digest=digest(obj['rows']))
def answer(k,data):
    name,lab=k.split('-')
    assert lab==tag
    validate(name,data)
def silent(*args,**kwargs):pass
for job in ('ADVERSE','UNITS','PRESSURE','LATE','DELIVERY','TRANSMIT','HOUSED'):
    program=block(job,'v41-plan' if job=='HOUSED' else 'v40-plan').replace("trial('capacity')","trial43('capacity')").replace("trial41('capacity')","trial43('capacity')")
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
for tag in KVB KVF;do
measure43 "$tag" <<'ROUTES'
arm=sys.argv[1]
src=v.LAB/(arm+'.py')
assert v.c.info(src.read_text())==trial43('capacity')['arms'][arm]
proofs={};record={}
shift=src.read_text().count('\n')-base().count('\n')
def save_result(k,data):
    name=k.split('-')[0]
    prior=trial42(name+'-KUFG')
    assert data['pin']==trial43('capacity')['arms'][arm]['sha256']
    actual=norm35(data)
    if name=='allocation':
        for r in actual['rows'].values():r['observed']['ret']-=shift
    if name=='reordered':
        assert actual['proofs']==dict.fromkeys(('reverse','mix'),digest(record['challenge']))
        actual['proofs']=dict.fromkeys(('reverse','mix'),digest(trial42('challenge-KUFG')))
    assert dict(actual,pin=pin)==prior,k
    record[name]=norm35(data)
    proofs[name]=dict(digest=digest(prior),n=len(data.get('rows',data.get('proofs',{}))))
def loader(name,folder='v30-plan'):
    code=block(name,folder)
    if name=='ROUTE' and folder=='v42-plan':return code.replace("trial42('capacity')","trial43('capacity')")
    return code
def quiet(*args,**kwargs):pass
for job in ('MIXED','INTENT','CHALLENGE','AMOUNTS','FORMATS','EXTRA','ALLOCATION','OWNERS','REORDERED'):
    sys.argv[1:]=[arm]
    exec(block(job,'v42-plan').replace("ref=trial42('challenge-'+tag)","ref=record['challenge']"),dict(globals(),block=loader,keep=save_result,print=quiet))
    print(job,len(proofs),flush=True)
assert len(proofs)==9
keep('routes-'+arm,dict(pin=trial43('capacity')['arms'][arm]['sha256'],proofs=proofs,offset=shift))
ROUTES
done
```

## Inspect the prefix before any change, then branch in a separate shop

```bash
measure43 <<'EARLY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial43('capacity')['arms'][tag]['sha256'])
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
buckets=defaultdict(Counter)
rows={}
refs=trial42('coverage')['rows']
for c,r,t,g in d.h.panel():
    k=c['task'];p=refs[k]
    if not any(z['name']=='put_quantity' for z in t):
        rows[k]=dict(label=p['category'],world=p['world'],width=p['width'],verdict=p['physical'],attempt=False)
        continue
    def before(q,w,wire,j,trace,reasons):
        assert wire==t[:j] and not q.cart_lines and not w.cart
        note=dict(prefix=digest(wire),step=q.step,room=q.left(),contacts=q.msg_used,edits=t[j],entry=len(q.rescue_log or []))
        q.exact_aisles={}
        try:
            sys.settrace(trace)
            plan=q.rescue_plan()
        finally:
            sys.settrace(None)
            del q.exact_aisles
        suffix=wire[j:]
        assert all(z['name'] in (q.roles['open'],q.roles['search']) for z in suffix)
        assert not q.cart_lines and not w.cart and q.msg_used==note['contacts']
        return dict(note,plan=plan,exit=reasons[-1][1],reads=suffix,spent=q.step-note['step'],left=q.left())
    x=run(a,c,t,initial=before)
    if 'plan' not in x:
        rows[k]=dict(label=p['category'],world=p['world'],width=p['width'],verdict=p['physical'],attempt=False,blocked=x)
        continue
    plan=x['plan'];args=x['edits']['args']
    disagree=bool(plan and (args.get('verb_type')!='plus' or plan[0].get(args['article'])!=args['count_needed']))
    gold={z['id']:z for z in c['products']}
    right={}
    for line in c['lines']:
        key=line['criterion']
        options=[(z['price'],i) for i,z in gold.items() if z['aisle_name']==line['category'] and z['stock_ok'] and (key is None or isinstance(value:=z.get('brand') if key['field']=='brand' else z.get('facts',{}).get(key['field']),str) and value.strip().casefold()==key['value'].strip().casefold())]
        if options:right[min(options)[1]]=line['qty']
    fits=len(right)==len(c['lines']) and sum(n*gold[i]['price'] for i,n in right.items())<=c['budget']
    ok=bool(plan and plan[0]==right and fits)
    rows[k]=dict(label=p['category'],world=p['world'],width=p['width'],verdict=p['physical'],attempt=True,view=x,oracle=right,fits=fits,correct=ok,different=disagree)
for k,z in rows.items():
    for key in ('all',z['label'].split('/')[0],z['verdict'],'lines'+str(z['width'])):
        b=buckets[key];b['n']+=1
        if z['attempt']:
            x=z['view']
            b.update(attempt=1,proof=bool(x['plan']),right=z['correct'],disagree=z['different'],read=bool(x['reads']),steps=x['spent'],missing=not x['plan'] and z['fits'])
            b['return/'+str(x['exit'])]+=1
print(len(rows),{k:dict(buckets[k]) for k in ('swap','all','correct_order')})
keep('early',dict(pin=a.source_digest,rows=rows,stats=buckets))
EARLY
for tag in base RSKVB KVB KVF;do
measure43 "$tag" <<'DISPATCH'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial43('capacity')['arms'][tag]['sha256'])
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

tag=sys.argv[1]
a=sample(tag)
rows={};buckets=defaultdict(Counter)
history=trial43('early')['rows']
previous=tested42('integrated-source')['rows']
start_steps={k:previous[k+'/single']['candidate']['steps'] for k in history}
prior_messages={k:previous[k+'/single']['candidate']['messages'] for k in history}
for c,r,t,g in d.h.panel():
    k=c['task'];p=history[k]
    if not p['attempt'] or not p['view']['plan']:continue
    def before(q,w,wire,j,trace,reasons):
        assert wire==t[:j] and not q.cart_lines and not w.cart
        start=q.step
        with patch.object(q,'rescue_checkout',wraps=q.rescue_checkout) as checkout:
            q.rescue_empty()
            args=checkout.call_args.args if checkout.call_args else ()
        assert norm35(args)==p['view']['plan'] and wire[j:j+len(p['view']['reads'])]==p['view']['reads']
        actions=wire[j:]
        return dict(start=start,finish=w.finish,result=w.verdict(),wire=actions,basket=dict(w.cart),messages=w.messages,steps=q.step,approved=w.consent,faults=[z for z in q.trace if z['kind'] in ('crash','soft_crash')])
    y=run(a,c,t,initial=before)
    assert 'result' in y and not y['faults']
    rows[k]=y
    for cat in (p['label'].split('/')[0],p['verdict'],'all','width-'+str(p['width']),'different-'+str(p['different']),'extra-'+str(bool(p['view']['reads']))):
        counts=buckets[cat]
        counts.update(n=1,order=y['finish']=='order',ok=y['result']=='correct_order',wrong=y['result']=='wrong_order',open=not y['finish'],held=not y['finish'] and bool(y['basket']),steps=y['steps']-start_steps[k],messages=y['messages']-prior_messages[k])
print(tag,{k:dict(buckets[k]) for k in ('swap','all','correct_order')})
keep('dispatch-'+tag,dict(pin=a.source_digest,rows=rows,stats=buckets))
DISPATCH
done
measure43 <<'CACHE'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial43('capacity')['arms'][tag]['sha256'])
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

a=sample('KVF')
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
        q.exact_aisles={}
        try:
            with patch.object(q,'rescue_receipt',return_value=None) as missing:
                plan=q.rescue_plan()
        finally:del q.exact_aisles
        after=state()
        assert wire==t[:j] and (q.step,q.env.count,q.msg_used)==(start,calls,messages)
        return dict(plan=plan,needed=bool(missing.call_count),changed=after!=initial,affected=sorted(x for x in initial if initial[x]!=after[x]))
    z=run(a,c,t,initial=before)
    assert bool(z['plan'])==bool(k in executed and not p['view']['reads']),(k,z)
    if z['plan']:assert norm35(z['plan'])==p['view']['plan']
    rows[k]=z
    for cat in ('all',p['verdict'],p['label'].split('/')[0]):
        totals[cat].update(n=1,proved=bool(z['plan']),different=bool(z['plan'] and p['different']),incomplete=z['needed'],changed=z['changed'])
print(dict(totals));print(Counter(tuple(x['affected']) for x in rows.values()))
keep('cache',dict(pin=a.source_digest,rows=rows,stats=totals))
CACHE
for tag in KVB KVF;do
measure43 "$tag" <<'INTERRUPT'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial43('capacity')['arms'][tag]['sha256'])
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

tag=sys.argv[1]
a=sample(tag)
test=trial43('early')['rows']
clean=trial43('dispatch-'+tag)['rows']
buckets=defaultdict(Counter)
rows={}
quota=Counter()
for c,r,t,g in d.h.panel():
    k=c['task'];p=test[k]
    if k not in clean or not p['view']['reads']:continue
    group=(p['width'],p['verdict']=='correct_order')
    if quota[group]>=5:continue
    quota[group]+=1
    for case in 'unchanged read view edit grant decline charged pending'.split():
        def before(q,w,wire,j,trace,reasons):
            assert wire==t[:j] and not q.cart_lines and not w.cart
            old=q.rescue_log.copy()
            q.rescue_empty()
            return dict(fired=len(injected),finish=w.finish,result=w.verdict(),wire=wire[j:],basket=dict(w.cart),messages=w.messages,steps=q.step,approved=w.consent,left=q.left(),held=bool(getattr(q,'hold_exit',False)),log=bool(q.rescue_log),original_log=len(old))
        injected=[]
        def alter(q,w,body,resp,cut):
            if len(w.history)<=p['view']['step'] or injected:return
            op=body['action']['name']
            if (case=='read' and op in ('detail_product','find_goods') or case=='edit' and op=='put_quantity'
                or case=='view' and op=='trolley_contents' or case=='grant' and op=='contact_customer'):
                resp['replayed']=True
            elif case=='decline' and op=='contact_customer':resp['observation']={'value':'Please stop.'}
            elif case in ('charged','pending') and op=='submit_purchase':
                resp.update(finished=False,observation={'payment_status':'settled'} if case=='charged' else {'pending':True,'status':'Payment pending.'})
                w.finish=None
            else:return
            injected.append(op)
        z=run(a,c,t,hook=alter,initial=before)
        if case=='unchanged':assert z['wire']==clean[k]['wire'] and z['result']=='correct_order'
        if not z['fired'] and case!='unchanged':continue
        ops=[op['name'] for op in z['wire']]
        assert ops.count('submit_purchase')<=1
        counts=buckets[case]
        counts.update(n=1,paid=ops.count('submit_purchase'),removed=sum(op['name']=='put_quantity' and op['args'].get('verb_type')=='discard' for op in z['wire']),open=not z['finish'],held=z['held'],cart=bool(z['basket']),lost_log=not z['log'])
        rows[k+'/'+case]=z
print(tag,dict(buckets))
keep('interrupt-'+tag,dict(pin=a.source_digest,rows=rows,stats=buckets))
INTERRUPT
done
```

## Recount worlds, mixtures and overlapping probes

```bash
measure43 <<'COVERAGE'
def coverage():
    source=tested42('integrated-source')['rows']
    prior=trial42('coverage')['rows']
    shadow=trial43('early')['rows']
    result=trial43('dispatch-KVF')['rows']
    data=trial43('history-KVF')['results']['integrated']['rows']
    trace=trial43('anatomy')['rows']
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
        rows[task]=dict(**p,counts=stats,shown=digest(base))
        for kind in ('all','cause/'+stage,'route/'+p['category'],'world/'+p['world'],'race/'+p['race'],'width/'+str(p['width']),'hidden/'+str(p['hidden']),'approval/'+str(p['duty']),'verdict/'+base['verdict'],'intersection/'+str((p['width'],p['hidden'],p['duty']))):
            groups[kind].update(stats)
    worlds=sorted(k for k in groups if k.startswith('world/'))
    mixed={}
    for triple in itertools.combinations(worlds,3):
        value=Counter()
        for k in triple:value.update(groups[k])
        mixed['+'.join(w[6:] for w in triple)]=value
    assert len(mixed)==816 and len(worlds)==18 and set(mixed)==set(trial42('coverage')['mixed'])
    return dict(rows=rows,stats=groups,mixed=mixed)
data=coverage()
keep('coverage',data)
for k in ('all','cause/swap','verdict/correct_order'):print(k,dict(data['stats'][k]))
print({axis:[min(v[axis] for v in data['mixed'].values()),max(v[axis] for v in data['mixed'].values())] for axis in ('correct','swap','proved_swap','early')})
COVERAGE
```

## Repeat the original readers, including the rejected strict candidate

```bash
joblist=$(measure43 <<'JOBS'
arm='KVF'
files={arm:v.LAB/(arm+'.py')}
pin=trial43('capacity')['arms'][arm]['sha256']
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
pin=trial43('capacity')['arms'][arm]['sha256']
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
prior_arm='KUFG'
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
        'c5e4652feb69a7b55fb4fada896be8bf7b153e6bb9f2ab02360ddf039dc3671a':v.PIN,v.PIN:new['sha256'],'v41':'v42'}.get(r,r)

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
    exec(compile(program,'<v43-replay>','exec'),ns)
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
    expected=trial42('jobs-KUFG')[kind]
    if found['digest']!=expected['digest']:
        record('discrepancy',found,root/kind)
    assert found['n']==expected['rows'] and found['sha256']==pin and found['digest']==expected['digest'],kind
    if 'after' in found:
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
    runme(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v42')").replace("extra='revised_fields","extra='verify_receipt exact_aisles rescue_log rejected_variant revised_fields").replace("methods='amend","methods='send_allowed check_duties rescue_scoped basket_owners recall_products rescue_room rescue_receipt rescue_plan rescue_restore rescue_checkout rescue_empty grouped_reply same_variant switched_variant amend"))
    assert list(captured)==['final-'+key],captured.keys()
    found=captured['final-'+key]
    if kind=='audit:coverage':
        assert (root/kind/'witness').is_file()
        hits['worker']=1
    if kind=='check:static':
        assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
    else:
        expected=substitute42(tested42('controls-source')[kind],arm)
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
run_physical43() {
  local label="$1" job="$2" log="/tmp/oro-f4-v1/v43-plan/$1-$2.log"
  measure43 "$label" "$job" <<<"$loader" > "$log" 2>&1 || { echo "failed $label $job"; tail -8 "$log"; return 1; }
}
export -f measure43 run_physical43
export common loader

for label in KVF KVB;do
    printf '%s\n' "$joblist" |grep -Ev '^(audit:timing|check:limits)$' | xargs -P 5 -n1 bash -c 'run_physical43 "$0" "$1"' "$label"
    run_physical43 "$label" audit:timing
    run_physical43 "$label" check:limits
done
# This branch is a negative control. Keep the unmodified reader failures observable.
printf '%s\n' "$joblist" |grep -Ev '^(audit|check):' | xargs -P 5 -n1 bash -c 'run_physical43 "$0" "$1"' RSKVB || test "$?" -eq 123
failed=$(while read -r job; do
    if [[ ! -s /tmp/oro-f4-v1/v43-plan/RSKVB/"$job"/observed.json ]]; then echo "$job";fi
done < <(printf '%s\n' "$joblist" |grep -Ev '^(audit|check):'))
test "$failed" = "$(printf '%s\n' "$joblist" |grep -E '^(fresh:coupled|fresh:holds|independent:contracts|matrix:extra-grants|matrix:final-charge|matrix:final-checkout|matrix:final-new-payments|matrix:final-payment|matrix:new-prices|matrix:physical-authorization|matrix:physical-duties|physical:notices|test:cross|test:new-settle)$|^matrix:kept-(interface|prior)$')"
```

## Inspect the fourteen differing families and two previous suites

The alternate reader records a payment that was never reached. It runs only in the diagnostic process. First require a complete match to the frozen control. The original failures and changed valid labels block selection of the strict candidate.

```bash
joblist=$(measure43 <<'JOBS'
arm='RSKVB'
files={arm:v.LAB/(arm+'.py')}
pin=trial43('capacity')['arms'][arm]['sha256']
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
pin=trial43('capacity')['arms'][arm]['sha256']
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
prior_arm='KUFG'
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
        'c5e4652feb69a7b55fb4fada896be8bf7b153e6bb9f2ab02360ddf039dc3671a':v.PIN,v.PIN:new['sha256'],'v41':'v42'}.get(r,r)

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
    exec(compile(program,'<v43-replay>','exec'),ns)
group,job=kind.split(':')
key=kind.replace(':','-')
if key in given('retained'):
    sys.argv[1:]=[kind,arm]
    reader=block('READER','v35-plan')
    program=reader.split('if digest(after)!=expected:')[0]+"""
before=json.loads(json.dumps(reader('base'),default=sorted))
assert digest(before)==expected
summary.update(before=before,after=after)
save(key,summary)
"""
    if kind!='test:cross':
        import inspect, linecache
        sys.path.insert(0,str(p.parent/'v28-plan'))
        import study28 as lib
        x=lib.x
        file='<v43-checkout-review>'
        guard="""    if 'pay_now' not in actions:
        assert actions[:2]==['set_bag','contact_shopper'] and 'pay_now' not in actions
        return dict(grade=grade,repeat=False,complete=r['finished'],wire=r['wire'],calls=r['calls'],seen=seen,unreached=True)
"""
        text=inspect.getsource(x.episode)
        target_line="    assert actions[:3]=="
        assert text.count(target_line)==1
        text=text.replace(target_line,guard+target_line)
        linecache.cache[file]=(len(text),None,text.splitlines(True),file)
        exec(compile(text,file,'exec'),vars(x))
        sys.path.insert(0,str(p.parent/'v27-plan'))
    runme(program)
    found=next(iter(captured.values()))
    expected=trial42('jobs-KUFG')[kind]
    record('compare',found,root/kind)
    print(kind,len(found['after']),sum(v!=found['before'][k] for k,v in found['after'].items()))
    sys.exit(0)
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
    runme(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v42')").replace("extra='revised_fields","extra='verify_receipt exact_aisles rescue_log rejected_variant revised_fields").replace("methods='amend","methods='send_allowed check_duties rescue_scoped basket_owners recall_products rescue_room rescue_receipt rescue_plan rescue_restore rescue_checkout rescue_empty grouped_reply same_variant switched_variant amend"))
    assert list(captured)==['final-'+key],captured.keys()
    found=captured['final-'+key]
    if kind=='audit:coverage':
        assert (root/kind/'witness').is_file()
        hits['worker']=1
    if kind=='check:static':
        assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
    else:
        expected=substitute42(tested42('controls-source')[kind],arm)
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
run_physical43() {
  local label="$1" job="$2" log="/tmp/oro-f4-v1/v43-plan/$1-$2-compare.log"
  measure43 "$label" "$job" <<<"$loader" > "$log" 2>&1 || { echo "failed $label $job"; tail -8 "$log"; return 1; }
}
export -f measure43 run_physical43
export common loader

printf '%s\n' "$joblist" |grep -E '^(fresh:coupled|fresh:holds|independent:contracts|matrix:extra-grants|matrix:final-charge|matrix:final-checkout|matrix:final-new-payments|matrix:final-payment|matrix:new-prices|matrix:physical-authorization|matrix:physical-duties|physical:notices|test:cross|test:new-settle)$' | xargs -P 4 -n1 bash -c 'run_physical43 "$0" "$1"' RSKVB
measure43 <<'LEGACY'
import inspect
sys.path.insert(0,str(p.parent/'v13-plan'))
import interface13 as interface
sys.path.insert(0,str(p.parent/'v10-plan'))
import probes
def observe(src,mode):
    if mode=='interface':return interface.matrix(src)
    a=probes.d.f.load(src)
    with patch.dict(probes.d.OUTCOMES,probes.RECEIPTS):
        return {key:probes.observe(a,key) for key in probes.cases()}
record={}
for mode in ('interface','prior'):
    ref=observe(archive,mode)
    for tag in ('KVF','KVB','RSKVB'):
        src=v.LAB/(tag+'.py')
        assert v.c.info(src.read_text())==trial43('capacity')['arms'][tag]
        x=observe(src,mode)
        assert ref.keys()==x.keys()
        changed={};counts=Counter(n=len(ref))
        for key,z in ref.items():
            w=x[key]
            if z==w:continue
            before,after=([y['name'] for y in item['wire']] for item in (z,w))
            assert z['wire'][:2]==w['wire'][:2]
            counts.update(changes=1,removed=before.count('pay_now')-after.count('pay_now'),first='pay_now' in before and 'pay_now' not in after,requested=bool(set(key)&{'invited','poll'}) and before.count('pay_now')>after.count('pay_now'),lost=z['finished'] and not w['finished'],extra=w['calls']-z['calls'])
            changed['/'.join(map(str,key))]=[z,w]
        record[mode+'/'+tag]=dict(counts=counts,changes=changed,before=digest(list(ref.values())),after=digest(list(x.values())))
        print(mode,tag,dict(counts),flush=True)
keep('legacy',record)
LEGACY
measure43 <<'COLLECT'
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
        assert r['file']==tag and r['job']==k and r['sha256']==trial43('capacity')['arms'][tag]['sha256']
        if (v.LAB/tag/k/'evidence.json').exists():
            proof[k]=read(tag,k,'evidence')
            assert digest(proof[k])==r['digest']
    keep('jobs-'+tag,rows)
    keep('controls-'+tag,proof)
    print(tag,len(rows),len(proof))
for tag in ('KVB','KVF'):gather(tag,wanted())
wide='RSKVB'
failed={'matrix:kept-prior','matrix:kept-interface'}
diff={}
for k in wanted():
    if (v.LAB/wide/k/'compare.json').exists():
        item=read(wide,k,'compare')
        assert item['expected']==digest(item['before'])==tested42('jobs-source')[k]['digest']
        assert item['digest']==digest(item['after']) and item['sha256']==trial43('capacity')['arms'][wide]['sha256']
        diff[k]=item
assert len(diff)==14
keep('disputed',diff)
gather(wide,[k for k in wanted() if not k.startswith(('audit:','check:')) and k not in failed and k not in diff])
COLLECT
```

## Independent source and public comparison

```bash
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v43-plan/KVB.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-KVB.json"
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v43-plan/KVF.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-KVF.json"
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
pin='4e918c24291c42008d414045e047967279deb31640ebe4e449cf32936d7cd296'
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
        src=Path('/tmp/oro-f4-v1/v43-plan')/(arm+'.py')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==trial
        assert all(f.read_bytes()==(root.parent/'agent_v42.py').read_bytes() for f in working)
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
            (root/'v43-plan/out'/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)
python3 -IB -c "$program" <<'PEERS'
KVB 9bf841a2fa5aec12b6534e9f91d585d951855ceeef9596cc1ffaa46562a1229c
KVF c61d9311a526b0958fa42892183fb848e004c06675e46392a6674d06cc2162ad
done
PEERS
```

## Seal observations in the isolated copy

```bash
measure43 <<'SEAL'
sys.argv[1:]=['--record']
exec(block('VERIFY','v43-plan'))
SEAL
```

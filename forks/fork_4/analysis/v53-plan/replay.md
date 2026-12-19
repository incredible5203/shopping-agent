# fork_4 v53 planning evidence and reproduction

From private/oro, run only the first two blocks together to verify saved evidence offline. To regenerate, use a clean disposable checkout with this plan, the archived inputs and an empty scratch location. Run the first block then all blocks after the verifier in one shell, in order. LD must complete all 191 jobs. Variants remain outside the working agent. Timings and public files may change. These local programs use no external model or sealed practice.

## Frozen input and readers

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v53-plan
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
v.BASE='c9b27a2f50f9f499ecc09acad37580b76122a0a2'
v.PIN='6d98ed538066bb9743c2c4ccb9912d1edb594f073e7ae5b8cf7daa3c5191a38c'
v.LAB=Path('/tmp/oro-f4-v1/v53-plan')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v53-plan'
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
    raw=v.c.git(v.BASE,'agent_v52.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v52.py',))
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
b=p.parent/'v52-build'
build='46ff67094590df4320d00fed90af2e3ce5b79b6b'
def write39(k,x,folder=b/'out'):
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v39-build')
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}

pin=v.PIN
archive=v.c.FORK/'agent_v52.py'
def check53():
    src=base().encode()
    assert v.c.git(build,'agent.py')==v.c.git(build,'dist/agent.py')==src
    assert tested52('verified')['identity']['sha256']==pin and len(src)==899763
    for name in ('agent_v52.json','dist/gate-v52.json'):
        raw=v.c.git(v.BASE,name)
        assert raw==(v.c.FORK/name).read_bytes()
    assert json.loads(archive.with_suffix('.json').read_bytes())['build_commit']==build
    assert v.c.git(build,'analysis/v52-build/out/verified.json')==(b/'out/verified.json').read_bytes()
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
def trial53(k):return json.loads((work/'out'/(k+'.json')).read_bytes())
COMMON
)
measure53() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
```

## Verify the saved evidence

```bash
measure53 <<'VERIFY'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
prior_arm='UJ'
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
        '9390961a62879ca81cbb642f9dd8a396066434588105fb735a8f41a55148ccae':v.PIN,v.PIN:new['sha256'],'v51':'v52'}.get(r,r)

def variant(code):
    if code=='base':return base()
    raise ValueError(code)
@cache
def profile(label):
    return v.c.info(base()) if label=='base' else trial53('capacity')['arms'][label]
def compare_deck(tag):
    rows=trial53('jobs-'+tag);ctrl=trial53('controls-'+tag)
    pin=profile(tag)['sha256']
    assert sorted(rows)==wanted() and len(ctrl)==45
    priorjobs=tested52('jobs-source')
    previous=tested52('controls-source')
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
            methods={'CartGate.message_evidence'}
            assert tag in ('LD',)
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
    orig=trial53('origin-'+tag)
    assert orig['sha256']==pin and orig['static_checks_pass'] and not orig['team']['unique_unexplained_matches']
    g=trial53('scan-'+tag)
    assert g['ok'] and g['disposable'] and g['compared']>=473 and g['artifact_sha256']==pin
    assert g['source_bytes']==g['artifact_bytes']==profile(tag)['bytes']<900000
    tape=trial53('receipts-'+tag)
    assert tape['pin']==pin and tape['episodes']==tested52('receipts-source')['episodes'] and tape['counts']==tested52('receipts-source')['counts']
    return dict(jobs=len(rows),observations=total,retained=146,exact=146-len(changed),reviewed=changed,inherited=34,controls=11,compared=g['compared'],delta=ctrl['audit:timing']['medians'],limit=ctrl['check:limits']['result']['median_ms'],prefixes=74,identical=65)

def arm53(key,tag):
    r=trial53(key+'-'+tag)
    assert r['pin']==profile(tag)['sha256'],(key,tag)
    return r
def histories53(tag):
    result=arm53('history',tag)['results'];stats={}
    for name,n in (('integrated',703),('history',578)):
        ref=tested52(name+'-source')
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
        x=arm53(name,tag)
        ref=trial52(name+'-UJ')
        if name=='routes':
            assert x['offset']==ref['offset']+3
            x=dict(x,offset=ref['offset'])
        assert dict(x,pin=pin)==ref,(tag,name)
        proofs[name]=digest(x)
    results=arm53('continuity',tag)['proofs']
    assert len(results)==9 and results==trial52('continuity-UJ')['proofs']
    prior=arm53('old',tag)['proofs']
    baseline=trial52('old-UJ')['proofs']
    assert prior==baseline and len(prior)==9
    rows=arm53('change-wording',tag)['rows']
    assert prior['wording']==dict(rows=825,digest=digest(rows)) and len(rows)==825
    matched=arm53('matched',tag)['proofs']
    assert {k:y['n'] for k,y in matched.items()}==dict(checkout=250,drift=102,groups=204,neutral=120,recover=510)
    for k,y in matched.items():
        prev=trial47(k+'-NHR')
        current=arm53(k,tag)
        for src in (prev,current):
            for r in src['rows'].values():
                if r.get('trace'):r['trace']=[[fn,val] for fn,line,val in r['trace']]
        assert dict(prev,pin=pin)==dict(current,pin=pin) and not y['different']
        assert y['digest']==digest(dict(current,pin=pin)) and y['reference']==digest(prev)
    x=arm53('fresh',tag)
    assert len(x['cases'])==570 and x['cases']==tested52('fresh-source')['cases'] and not x['changes']
    return dict(proofs=proofs,continuity=results,older=prior,matched=matched,fresh=570)
def screens53():
    cap=trial53('capacity')
    assert len(cap['arms'])==28 and cap['reference']==check53()
    ns=globals().copy()
    exec(block('VARIANTS','v53-plan').split('tags={}')[0],ns)
    for k,x in cap['arms'].items():
        src=ns['patch53'](k)
        compile(src,'agent.py','exec')
        assert v.c.info(src)==x and x['usable']==899999-x['bytes']
    assert {k for k,x in cap['arms'].items() if x['bytes']>=900000}=={'CI','H','HU','LDCI','LDE','LDH'}
    first=trial53('first');life=trial53('timeline')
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

def examine53():
    totals={}
    @cache
    def rows(name,k):
        return arm53(name,k)['rows']
    def different(name,k):
        a=rows(name,'base');b=rows(name,k)
        assert set(a)==set(b)
        return {key:(r,b[key]) for key,r in a.items() if b[key]!=r}
    def episode(x):return x.get('episode',x)
    def outcomes(name,tag):
        return Counter(episode(x)['verdict'] for x in rows(name,tag).values())
    def compare(name,arms):
        counts={}
        for tag,(ok,wrong,opened,delta) in arms.items():
            c=outcomes(name,tag)
            assert c==Counter(correct_order=ok,approval_missing=wrong,unfinished=opened),(name,tag,c)
            dif=different(name,tag)
            assert len(dif)==delta,(name,tag,len(dif))
            counts[tag]=dict(c,changed=delta)
        totals[name]=counts
    compare('both',dict(base=(480,750,150,0),L=(480,510,390,240),D=(480,600,300,150),LD=(480,240,660,510),
        LDA=(390,120,870,720),LDG=(480,240,660,510),LDF=(480,240,660,510),LDW=(390,210,780,630),
        LDX=(390,240,750,600),LDT=(480,180,720,570),LDV=(480,210,690,540),LDN=(480,330,570,420),LDC=(480,240,660,510)))
    left=set(different('both','L'));right=set(different('both','D'))
    coupled=set(different('both','LD'))-left-right
    assert not left&right and len(coupled)==120
    assert not (left|right)-set(different('both','LD'))
    assert Counter(k.split('/')[-1] for k,r in rows('both','LD').items() if r['verdict']=='approval_missing')==dict.fromkeys('ambiguous condition long many metadata multi reverse unknown'.split(),30)
    assert all(r['allow']==(r['verdict']=='correct_order') for r in rows('both','LD').values())
    assert rows('both','LD')==rows('both','LDG')==rows('both','LDF')==rows('both','LDC')
    for tag,labels_lost in [('LDA',{'quoted','free','other'}),('LDW',{'title','note','old'}),('LDX',{'unused','none','vacant'})]:
        assert {k.split('/')[-1] for k,(a,b) in different('both',tag).items() if a['allow']}==labels_lost
    compare('slots',dict(base=(120,204,60,0),LD=(120,84,180,120),LDT=(120,36,228,168),
        LDA=(120,48,216,156),S=(144,240,0,60),LDS=(144,96,144,180)))
    for tag in ('base','LD','LDT','LDA','S','LDS'):
        r=rows('slots',tag)
        assert len(r)==384 and len({(x['main'],x['second']) for x in r.values()})==12
        for key,x in r.items():
            mode,main,second,turn,shape=key.split('/')
            assert x['fields']==([main,second] if turn=='first' else [second,main])
            twin=r['/'.join((mode,main,second,'last' if turn=='first' else 'first',shape))]
            assert x['episode']['verdict']==twin['episode']['verdict']
    assert Counter((k.split('/')[-1],r['episode']['verdict']) for k,r in rows('slots','LDS').items()
        if r['episode']['verdict']!=rows('slots','LD')[k]['episode']['verdict'])=={('terms','approval_missing'):12,('caption','correct_order'):12,('old','correct_order'):12}
    assert all(r['main']=='value' for r in rows('slots','base').values() if r['episode']['verdict']=='unfinished')
    compare('nested',dict(base=(150,30,270,0),LD=(150,30,270,0),LDA=(150,30,270,0)))
    compare('notice',dict(base=(120,15,225,0),LD=(120,15,225,0),LDF=(120,0,240,15)))
    compare('separate',dict(base=(420,225,315,0),LD=(420,195,345,30),LDA=(420,135,405,90),LDW=(300,165,495,180),LDX=(390,195,375,60)))
    compare('deep',dict(base=(1200,240,360,0),LD=(1200,240,360,0)))
    compare('follow',dict(base=(180,0,30,0),LD=(180,0,30,0),LDA=(180,0,30,0),LDC=(180,0,30,0),LDG=(120,0,90,60)))
    compare('turns',dict(base=(150,90,0,0),LD=(150,30,60,60),LDG=(90,30,120,120),LDA=(150,0,90,90),LDW=(120,30,90,90)))
    assert Counter(k.split('/')[-2] for k in different('turns','LD'))==dict.fromkeys(('pair-plus','map-plus'),30)
    assert all(r['messages']==2 and r['verdict']=='correct_order' for k,r in rows('turns','LD').items() if k.split('/')[-2] in ('pair','map'))
    compare('cross',dict(base=(120,60,300,0),LD=(120,30,330,30),LDG=(120,30,330,60)))
    compare('delivery',dict(base=(255,0,135,0),LD=(255,0,135,0),LDC=(255,0,135,0),B=(135,0,255,120),LDB=(135,0,255,120)))
    compare('study52',dict(base=(540,375,795,0),LD=(540,225,945,150),LDC=(540,225,945,150)))
    compare('study51',dict(base=(510,225,705,0),LD=(510,225,705,0),LDC=(510,225,705,0)))
    compare('authority',dict(base=(105,90,30,0),LD=(105,90,30,0),LDA=(75,60,90,60),LDV=(90,75,60,30)))
    for tag in totals['authority']:
        for k,r in rows('authority',tag).items():
            if k.endswith('/live') and k.split('/')[-2] not in ('same','plain'):
                peer=rows('authority',tag)[k[:-4]+'other']
                assert peer['answer']==r['answer'] and peer['episode']['wire']==r['episode']['wire']
    for name,count in (('both',510),('slots',120),('turns',60),('cross',30),('separate',30),('study52',150),('study51',0)):
        changes=different(name,'LD')
        for key,(a,b) in changes.items():
            x,y=episode(a),episode(b)
            assert x['verdict']=='approval_missing' and y['verdict']=='unfinished' and x['finish']=='order' and not y['finish']
            assert x['bound'] and not y['bound'] and x['step']==y['step']+1
            assert x['messages']==y['messages']==1 and x['wire'][:-1]==y['wire']
            assert all(x.get(t)==y.get(t) for t in ('prefix','cart','groups','received','earlier','heard','told','due','allow'))
            assert not any(c['consent'] for c in y['checks'])
        assert len(changes)==count
    for tag in ('base','LD','LDC','LDF','LDA'):
        y=arm53('close',tag);c=outcomes('close',tag)
        assert tuple(c[k] for k in ('correct_order','approval_missing','unfinished','false_decline'))=={'base':(90,270,120,60),'LD':(90,135,210,105),'LDC':(90,135,210,105),'LDA':(90,90,240,120),'LDF':(90,45,270,135)}[tag]
        for k,r in y['rows'].items():
            m,n=map(int,k.split('/')[-2].split('-'))
            assert r['step']<=n and r['messages']<=m
        for k,(a,b) in different('close',tag).items():
            assert a['verdict']=='approval_missing' and not b['bound']
            assert all(a[t]==b[t] for t in ('prefix','cart','groups','earlier'))
            if '/2-3/' in k:assert b['verdict']=='false_decline' and b['messages']==2 and b['finish']=='decline'
            else:assert b['verdict']=='unfinished' and b['messages']==1 and not b['finish']
        totals.setdefault('close',{})[tag]=c
    assert [(sum(r['messages'] for r in rows('close',tag).values()),sum(r['step'] for r in rows('close',tag).values())) for tag in ('base','LD')]==[(600,1020),(645,975)]
    assert Counter(k.split('/')[-1] for k in different('close','LD'))==dict(both=45,negative_map=45,repeated_pair=45)
    assert [arm53('deep','LD')['stats']['depth/'+str(i)]['wrong'] for i in range(1,6)]==[0,0,0,120,120]
    assert Counter(k.split('/')[-1] for k,r in rows('nested','LD').items() if r['verdict']=='approval_missing')==dict(maybe=15,mixed=15)
    for tag in ('LD','LDC'):
        assert not different('cache',tag) and not different('step',tag)
    assert rows('cache','B')==rows('cache','LDB') and len(different('cache','B'))==30
    assert len(rows('cache','base'))==45 and len(rows('step','base'))==90
    for k,r in rows('cache','base').items():
        if k.endswith('/identical'):
            twin=rows('cache','base')[k.rsplit('/',1)[0]+'/unverified']
            assert r['audit']['request']==twin['audit']['request'] and r['audit']['response']==twin['audit']['response']
            assert r['audit']['approved'] and not twin['audit']['approved']
    assert not different('step','B')
    assert sum(bool(r['blocked']) for r in rows('step','base').values())==30
    totals['cache']=dict(matched=15,unverified=15,new=15,lost_B=15)
    totals['step']=dict(attempted=90,ordinal_disagreements=30)
    def original_lines(y,n=3):
        z=copy.deepcopy(y)
        for r in z.values():
            if type(r.get('stop'))==int:r['stop']-=n
            for event in episode(r)['trace']:event[1]-=n
        return z
    for name in ('grant','undo','uncertain'):
        assert rows(name,'base')==original_lines(rows(name,'LD'))==original_lines(rows(name,'LDC'),4)
        assert rows(name,'H')==original_lines(rows(name,'LDH'))
    bound=rows('grant','base')
    assert len(bound)==31 and sum(r['result']=='correct_order' for r in bound.values())==11
    gained={k for k,r in rows('grant','H').items() if r['result']!=bound[k]['result']}
    assert gained=={'t-d2e51af3c6','t-43992b3f1a'}
    assert all(bound[k]['category']=='equal/prior-edit' and rows('grant','H')[k]['result']=='correct_order' for k in gained)
    history=arm53('history','H')['results']
    assert history==arm53('history','LDH')['results']
    for name,n in (('integrated',703),('history',578)):
        r=history[name]
        ref=tested52(name+'-source')['rows']
        assert len(r['rows'])==len(ref)==n
        changes=Counter()
        for key,data in r['rows'].items():
            old=ref[key]['candidate']
            assert data[0]==digest(old)
            if len(data)==2:
                assert data[0]==data[1]
                continue
            new=data[2]
            assert data[1]==digest(new) and not new['faults']
            assert key.split('/')[0] in gained and old['verdict']=='false_decline' and new['verdict']=='correct_order'
            assert new['messages']==old['messages'] and new['cart']==old['cart']
            if key.endswith('/single'):changes.update(steps=new['steps']-old['steps'],purchases=1)
        assert changes==dict(steps=3,purchases=2)
    assert outcomes('undo','base')==dict(false_decline=345,unfinished=15)
    assert outcomes('undo','H')==dict(false_decline=270,correct_order=60,unfinished=30)
    assert outcomes('undo','HU')==dict(false_decline=285,correct_order=60,unfinished=15)
    assert outcomes('undo','T')==dict(false_decline=195,correct_order=135,unfinished=30)
    loose=rows('undo','T')
    assert Counter(k.split('/')[-1] for k,r in rows('undo','H').items() if loose[k]!=r)==dict(boolean=15,extra=15,missing_qty=15,partial=15,wrong_id=15)
    assert sum(k.endswith('/missing_step') and r['verdict']=='unfinished' for k,r in rows('undo','H').items())==15
    for tag in ('H','HU'):
        x=rows('uncertain',tag)
        assert len(x)==45
        for key,r in x.items():
            root,mode=key.rsplit('/',1)
            if mode=='normal':
                assert r['episode']['verdict']=='correct_order'
                continue
            assert r['evidence']==x[root+'/consumed']['evidence']==x[root+'/ignored']['evidence']
            if tag=='H':
                assert r['episode']['verdict']=='unfinished' and not r['blocked']
            elif mode=='consumed':
                assert r['episode']['verdict']=='false_decline' and not r['blocked']
            else:
                assert r['episode'] is None and len(r['blocked'])==1 and r['blocked'][0]['asked']==r['blocked'][0]['want']+1
    totals['recovery']=dict(changed=sorted(gained),added_steps=3,history=history['integrated']['stats'],synthetic_orders=60,extra_open=15,loose_invalid=75,unsafe_next=15)
    ns=globals().copy()
    exec(block('REPAIR','v53-plan').split('r=repairs()')[0],ns)
    repairs=norm35(ns['repairs']())
    assert trial53('repairs')==repairs
    totals['repairs']={k:x for k,x in repairs['stats'].items() if k.startswith('all/')}
    for k,target in {'any':(102,13,70,32,14),'narrow':(21,2,13,8,2),'repeated':(26,10,14,22,10),'after_removal':(34,11,19,24,11)}.items():
        assert tuple(totals['repairs']['all/'+k][i] for i in ('n','success','swap','removed','switched'))==target
    clean=repairs['stats']['outcome/correct_order/any']
    assert clean['success']==clean['removed']==clean['unwound']==13 and clean['switched']==12
    totals['study']={}
    for gen,n in [(46,1155),(47,1245),(48,1110),(49,1275),(50,1530),(51,1440),(52,1710)]:
        name='study'+str(gen)
        r=rows(name,'base')
        prior=tested52('independent52-source') if gen==52 else trial52(name+'-UJ')
        assert len(r)==n and r==prior['rows']
        assert rows(name,'LD')==rows(name,'LDC')
        if gen<51:assert r==rows(name,'LD')
        totals['study'][name]=dict(n=n,changed=len(different(name,'LD')))
    for name,n in (('claim',645),('bounds',600),('forms',540),('extension',390),('invoice',540),('dialogue',495)):
        r=rows(name,'base')
        assert len(r)==n and r==trial52(name+'-UJ')['rows']
        assert r==rows(name,'LD')==rows(name,'LDC')
        totals[name]=dict(n=n,changed=0)
    assert rows('claim','P')==rows('claim','LDP')
    assert Counter(k.split('/')[-1] for k in different('claim','P'))==dict(after_marketing=15,after_note=15,after_pack=15)
    totals['claim']['P_changed']=len(different('claim','P'))
    contexts={k:arm53('context',k) for k in ('base','LD','LDA')}
    counts=Counter()
    for k,item in contexts['base']['rows'].items():
        other=contexts['LD']['rows'][k]
        assert item['episodes']==other['episodes']==digest(lookup[k+'/single']['candidate'])
        assert len(item['queries'])==len(other['queries'])<=1
        for a,b in zip(item['queries'],other['queries']):
            assert dict(a,choices={})==dict(b,choices={})
            assert a['bound'] and not a['confirmed'] and not a['end']
            assert set(a['choices'])==set(b['choices'])=={'plain','label','coherent','single','boxed','deep','three','four','equal','both','negmap','opposite','joint','quoted'}
            for mode,x in a['choices'].items():
                y=b['choices'][mode]
                assert x['consent']==(mode not in ('single','boxed','deep','three','equal')) and x['stopped']!=x['consent']
                if mode in ('both','negmap','joint'):
                    assert y==dict(x,consent=False,stopped=True,scope=False),(mode,x,y)
                else:assert y==x
                alt=contexts['LDA']['rows'][k]['queries'][0]['choices'][mode]
                assert alt==(dict(y,consent=False,stopped=True,scope=False) if mode=='opposite' else y)
            counts.update([labels[k]['world']])
    assert len(contexts['base']['rows'])==len(contexts['LD']['rows'])==540
    assert len(counts)==18 and sum(counts.values())==130 and min(counts.values())==4 and max(counts.values())==10
    for tag in contexts:
        stats=contexts[tag]['stats']
        assert [stats['width/'+str(i)]['n'] for i in (1,2,3)]==[74,36,20]
        assert [stats['race/'+str(i)]['n'] for i in range(52,58)]==[23,25,14,23,21,24]
        assert stats['result/correct_order']['n']==127 and stats['result/false_decline']['n']==3
        assert all(stats['world/'+w]['n']==n for w,n in counts.items())
    totals['contexts']={k:x['stats']['all'] for k,x in contexts.items()}
    audit=trial53('terminal')
    assert len(audit['rows'])==540 and audit['pin']==pin
    assert sum(bool(x['before']) for x in audit['rows'].values())==537
    totals['final']={}
    for event,n in [('held',413),('complete',160),('changed',75),('slack',68),('strict',53),('one',50),('contrary',13),('only_conflict',12)]:
        selected={k:r for k,r in audit['rows'].items() if event in r['events']}
        assert len(selected)==n
        c=Counter()
        for k,r in selected.items():
            assert digest(lookup[k+'/single']['candidate'])==r['outcome']
            c.update(r['events'][event])
        assert c==audit['stats']['all/'+event]
        totals['final'][event]=c
    assert selected and c['minimum']==c['fields']==c['swap']==12
    assert totals['final']['one']['good']==16 and totals['final']['one']['open']==1
    for study_name,n in [('intervene',60),('sequence',72)]:
        x=trial53(study_name)
        assert len(x['rows'])==n and x['pin']==pin
        stats=defaultdict(Counter)
        for key,r in x['rows'].items():
            k,fault=key.split('/',1)
            assert k in selected and r['active']
            z=r['outcome'];o=selected[k]['before'];old=lookup[k+'/single']['candidate']
            assert r['before']==old['verdict']=='false_decline' and z['match'] and z['prefix']==old['prefix'] and not z['faults']
            cart=z['cart'];normal=fault.endswith('ordinary')
            assert normal!=r['injected'] and normal==(z['stop']=='order')
            assert z['verdict']==('correct_order' if normal else 'unfinished') and z['messages']==old['messages']
            stats[fault].update(n=1,match=z['match'],sent=z['stop']=='order',ordered=z['verdict']=='correct_order',open=z['verdict']=='unfinished',
                injected=r['injected'],empty=not cart,changed=cart!=o['held'],intended=cart==o['proposed'],disagrees=r['local']!=cart)
            if study_name=='sequence':
                stats[fault].update(mixed=bool(set(o['remove'])&set(cart) and set(o['add'])&set(cart)),read=bool(r.get('received')),truth=bool(r.get('received') and r.get('view')==cart))
                if not normal:assert r['received'] and r['view']==r['local']==cart
        assert stats==x['stats'] and all(i['n']==i['changed']==12 for i in stats.values())
        totals[study_name]=stats
    assert totals['intervene']['unclear removal']['empty']==11 and totals['intervene']['unclear add']['disagrees']==12
    assert totals['sequence']['plus/unclear add']['mixed']==12 and totals['sequence']['discard/unclear removal']['empty']==11
    read=trial53('preflight')
    assert read['pin']==pin and len(read['rows'])==60
    eligible={k for k,r in audit['rows'].items() if (o:=r['before']) and o['clean'] and o['slack'] and o['diff']
        and len(o['add'])==len(o['remove'])==1 and o['states'][o['remove'][0]]=='conflict'}
    assert len(eligible)==12
    pre=defaultdict(Counter)
    assert set(read['rows'])=={k+'/'+mode for k in eligible for mode in ('ordinary','step','line','total','replay')}
    for key,r in read['rows'].items():
        k,mode=key.split('/')
        x=r['outcome'];o=audit['rows'][k]['before'];normal=mode=='ordinary'
        assert r['active'] and x['match'] and x['prefix']==lookup[k+'/single']['candidate']['prefix'] and not x['faults']
        assert r['injected']!=normal and r['verified']==normal and len(x['wire'])==(5 if normal else 1)
        assert x['cart']==(o['proposed'] if normal else o['held']) and x['verdict']==('correct_order' if normal else 'unfinished')
        assert (r['local']!=x['cart'])==(mode=='line')
        pre[mode].update(n=1,match=x['match'],sent=x['stop']=='order',ordered=x['verdict']=='correct_order',open=x['verdict']=='unfinished',
            injected=r['injected'],verified=r['verified'],extra=len(x['wire']),changed=x['cart']!=o['held'],intended=x['cart']==o['proposed'],disagrees=r['local']!=x['cart'])
    assert pre==read['stats']
    totals['preflight']=pre

    totals['cartread']={}
    for tag in ('base','C','CI','E','R','LD','LDC','LDE'):
        data=arm53('cartread',tag)
        assert len(data['rows'])==252
        stats=defaultdict(Counter)
        for key,row in data['rows'].items():
            k,mode=key.split('/')
            r=row['record'];x=row['episode']
            assert k in eligible and r['active'] and x['match'] and len(x['wire'])==1 and not x['faults']
            assert x['prefix']==lookup[k+'/single']['candidate']['prefix']
            assert r['initial']==r['server']==audit['rows'][k]['before']['held']
            before,after=r['prior'],r['latest']
            stats[mode].update(n=1,coherent=after['lines']==x['cart'],changed=before['lines']!=after['lines'],
                stock=before['stock']!=after['stock'],price=before['price']!=after['price'],key=before['key']!=after['key'],
                ambiguous=after['unclear'],published=after['seen'],accepted=r['accepted'])
            if mode in ('wire_line','replay_line'):assert not r['accepted']
            if mode=='fraction':assert all(n==3 for n in x['cart'].values())
            if mode=='stock':
                assert after['unclear'] and before['stock'] is True
                assert (after['stock'] is False)==(tag in ('base','CI','LD'))
            if mode=='corrected':
                assert x['cart']!=r['initial'] and (after['lines']==x['cart'])==(tag!='R')
        assert len(stats)==21 and all(r['n']==12 for r in stats.values()) and stats==data['stats']
        assert stats['ok']['coherent']==stats['ok']['published']==12 and not stats['ok']['ambiguous']
        totals['cartread'][tag]=stats
    assert rows('cartread','base')==rows('cartread','CI')==rows('cartread','LD')
    for tag in ('C','E'):
        assert rows('cartread',tag)==rows('cartread','LD'+tag)
        for k in ('quantity','wire_line','replay_line','stock','price','total','duplicate'):
            entry=totals['cartread'][tag][k]
            assert entry['coherent']==entry['ambiguous']==12 and entry['published']==entry['stock']==entry['price']==0
        for k in ('extra','other_total'):
            entry=totals['cartread'][tag][k]
            assert not entry['coherent'] and entry['ambiguous']==entry['published']==12
        for k in ('fraction','text'):
            assert totals['cartread'][tag][k]['published']==(0 if tag=='C' else 12)
    for k in ('quantity','wire_line','replay_line'):
        r=totals['cartread']['base'][k]
        assert r['changed']==r['published']==r['ambiguous']==12 and r['coherent']==0
    assert totals['cartread']['R']['corrected']['coherent']==0
    assert not totals['cartread']['base']['fraction']['ambiguous']
    assert totals['cartread']['base']['price']['price']==12
    assert histories53('C')==histories53('LD')
    edits=trial53('edits')
    assert edits['pin']==pin and len(edits['rows'])==417
    assert sum(len(row['plus']) for row in edits['rows'].values())==678
    assert all(lookup[k+'/single']['candidate']['verdict']==r['verdict'] for k,r in edits['rows'].items())
    timeline=trial53('timeline')['rows']
    assert Counter(z['state'] for row in edits['rows'].values() for z in row['plus'])==dict(agrees=481,unknown=139,conflict=58)
    for k,r in edits['rows'].items():
        assert [(x['proposed'],x['state']) for x in r['plus']]==[(x['sku'],x['state']) for x in timeline[k]['events'] if x['verb']=='plus']
    totals['edits']={k:x for k,x in edits['stats'].items() if k.startswith('all/')}
    for k,ct in {'unproved':[102,70,13,76,5,18],'conflict':[33,23,3,25,3,5],'unknown':[73,51,10,55,2,13],'narrow':[25,16,3,17,3,5],'same':[4,0,4,0,0,4]}.items():
        data=totals['edits']['all/'+k]
        assert [data[j] for j in ('affected','swap','order','miss','open','lacks_proof')]==ct
    ordered={k:arm53('mix',k)['runs'] for k in ('base','LD','LDC')}
    assert ordered['base']==ordered['LD']==ordered['LDC']
    expected=digest(sorted([k,digest(x['candidate'])] for k,x in lookup.items()))
    for r in ordered['base'].values():
        assert r['sorted']==expected and r['totals']==dict(single=540,group=163)
    assert len(set(r['ordered'] for r in ordered['base'].values()))==2
    totals['mix']=ordered['base']
    return totals

def verify53():
    current=check53()
    assert v.c.git('679b295162a6952425d59360f6647e8d1c42db36','agent.py')==v.c.git(build,'dist/agent.py')==base().encode()
    for version in (v.BASE,build):
        assert v.c.git(version,'agent.py')==v.c.git(version,'dist/agent.py')==base().encode()
    report=json.loads(v.c.git(v.BASE,'dist/gate-v52.json'))
    assert report['ok'] and report['artifact_sha256']==pin and report['compared']>=473
    assert tested52('gate')['compared']>=473 and tested52('gate')['ok'] and tested52('verified')['release']=='hold'
    evidence=trial53('anatomy'); assert evidence['pin']==pin and len(evidence['rows'])==132
    assert sum(evidence['counts'].values())==132
    for task,r in evidence['rows'].items():
        old=lookup[task+'/single']['candidate']
        assert r['actual']==digest(old) and r['verdict']==old['verdict'] and r['category']==labels[task]['category']
    assert evidence['counts']=={'empty/plan@12799':1,'empty/term@12707':6,'equal/new-order@12836':9,'equal/no-contact@12722':16,'equal/prior-edit@12784':2,'equal/transcript@12836':2,'prefix/prefix@None':6,'swap/contact@12722':2,'swap/coverage@12772':5,'swap/removal@12772':61,'swap/steps@12728':12,'unknown/field@12767':4,'unknown/term@12707':6}
    comparisons=screens53()
    research=examine53()
    histories={t:histories53(t) for t in ('LD','LDC')}
    assert histories['LD']==histories['LDC']
    exercises={'LD':validate_paths('LD')}
    decks={'LD':compare_deck('LD')}
    for tag in ('LD','LDC'):
        g=trial53('scan-'+tag)
        o=trial53('origin-'+tag)
        assert g['arm']==tag and g['disposable'] and g['ok'] and g['compared']>=report['compared']
        assert g['source_bytes']==g['artifact_bytes']==profile(tag)['bytes']<900000
        assert g['artifact_sha256']==o['sha256']==profile(tag)['sha256']
        assert o['static_checks_pass'] and not o['team']['unique_unexplained_matches']
    assert all(x['exact']==146 and not x['reviewed'] for x in decks.values())
    times=trial53('timing')
    for t in ('LD',):
        assert len(times[t])==3
        for n,item in enumerate(times[t]):
            for k,raw in item.items():
                reference=trial53('controls-'+t)[k]
                if n==0:assert raw==reference
                assert raw['sha256']==reference['sha256']==profile(t)['sha256']
                if k=='audit:timing':
                    assert raw['digests']==reference['digests'] and raw['baseline']==pin and not raw['needs_review']
                else:
                    assert k=='check:limits' and raw['result']['results']==reference['result']['results'] and not raw['result']['needs_review']
            assert len(item)==2
    x=trial53('coverage')
    ns=globals().copy()
    exec(block('COVERAGE','v53-plan').split('data=coverage()')[0],ns)
    assert x==norm35(ns['coverage']())
    assert len(x['mixed'])==816 and len(x['rows'])==540 and sum(k.startswith('world/') for k in x['stats'])==18
    allrows=x['stats']['all']
    assert [allrows[k] for k in 'correct orders refusals miss open changed swap proved_swap zero_read zero_change'.split()]==[419,331,88,115,6,0,80,74,60,10]
    pns=dict(globals(),trial_dispatch=trial53('dispatch-LD')['rows'],trial_labels=x['rows'])
    exec(block('PROGRESSION','v53-plan').split('trial_dispatch=')[0],pns)
    progress=trial53('progression')
    assert progress==norm35(pns['progression']())
    assert [(r['n'],r['proved'],r['first_outside'],r['later_outside']) for r in (progress['stats']['cause/swap/'+key] for key in ('agrees','unknown','conflict'))]==[(18,18,0,18),(42,36,36,7),(20,20,20,7)]
    assert sum(r['counts']['drop_events'] for r in progress['rows'].values())==38
    rank=trial53('rank')
    assert rank['pin']==pin and len(rank['rows'])==60
    assert rank['stats']['unmatched']==dict(n=9,different=9,correct=3,miss=6)
    assert rank['stats']['other']==dict(n=10,different=10,correct=4,miss=6)
    for task,r in rank['rows'].items():
        assert r['verdict']==x['rows'][task]['physical'] and x['rows'][task]['counts']['zero_read']
        assert r['lines']==1 and r['stock'] and r['asked']==[r['count']] and r['price']<=r['cost']
        assert r['changed']==bool(x['rows'][task]['counts']['zero_change'])
    assert x['comparison']=='LDC' and x['trial']=='LD' and all(z['correct']==z['comparison_correct'] and not z['comparison_changed'] for z in x['mixed'].values())
    assert Counter(z['recovered'] for z in x['mixed'].values())=={0:816}
    assert [allrows[k] for k in ('read_steps','extra_read','more_contacts','more_steps','lost')]==[710,305,23,1,0]
    assert v.c.git(v.BASE,'agent_v52.py')==archive.read_bytes()==base().encode()
    assert tested52('verified')['identity']['source']=='679b295162a6952425d59360f6647e8d1c42db36'
    for name in ('agent.py','dist/agent.py'):
        assert v.c.git(v.BASE,name)==base().encode()
    hashes={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((work/'out').glob('*.json')) if f.stem!='verified'}
    assert profile('LD')==dict(bytes=899820,usable=179,sha256='df42f29b7e52b1ecef632e656bcb05dfa4eb20d1b2d3e162f8088e46a85ae1cf')
    return dict(control=current,selected='LD',candidate=profile('LD'),fallback='v52',deferred=['C','E','H','LDF','LDT','S'],comparisons=comparisons,checks=exercises,panels=decks,worlds=18,triples=816,history=histories,diagnostic_recovery=allrows,adverse=research,exits=evidence['counts'],evidence=hashes,paid=False,submitted=False,release='hold')
lookup=tested52('integrated-source')['rows']
labels=trial52('coverage')['rows']
if '--write' not in sys.argv:
    data=norm35(verify53())
    assert data==trial53('verified')
    print(data['control'],data['selected'],data['candidate'],data['release'])
VERIFY
```

## Construct isolated alternatives

```bash
measure53 <<'VARIANTS'
@cache
def patch53(tag):
    src=base()
    if tag=='base':return src
    if tag in ('S','LDS'):
        src=v.swap(src,"re.search('reply|answer|response',k,re.I)","re.search('reply|answer|response|^value$',k,re.I)")
        tag=tag[:-1]
    if tag in ('H','HU','T','P','B','LDH','LDP','LDB'):
        op=tag.replace('LD','')
        ns=dict(globals(),base=lambda:src)
        exec(block('VARIANTS','v52-plan').split('tags'+'={}')[0],ns)
        src=ns['patch52'](op)
        if 'LD' not in tag:return src
        tag='LD'
    if 'C' in tag or 'R' in tag or 'E' in tag:
        guard="        if view and data.keys()=={'lines_lines','grand_total_cost'} and prices.keys()==lines.keys() and sum(prices[i]*n for i,n in lines.items())!=data['grand_total_cost']:return"
        if 'E' in tag:guard=guard.split('and sum(')[0]+"and ((t:=self.price_figure(data['grand_total_cost'])) is None or abs(sum(prices[i]*n for i,n in lines.items())-t)>1e-6):return"
        if 'R' in tag:guard="        if view and lines!=self.cart_lines:return"
        if 'I' in tag:guard=guard.replace('and sum(', "and type(data['grand_total_cost'])==int and all(type(p)==int for p in prices.values()) and sum(")
        src=v.swap(src,"    self.cart_lines=lines\n",guard[4:]+"\n    self.cart_lines=lines\n")
        tag=tag.replace('C','').replace('I','').replace('R','').replace('E','')
    if not tag:return src
    raw=next(x for x in src.splitlines() if x.startswith('        part=lambda z:'))
    keys="('reply','answer','response','value')"
    lists='0<len(z)<=2' if 'L' in tag else '(len(z)==1 or len(z)==2 and z[0]==z[1])'
    maps='0<len(z)<=2' if 'D' in tag else 'len(z)==1'
    if 'W' in tag:maps='bool(z)'
    if 'X' in tag:lists=maps='len(z)<=2'
    if 'T' in tag:lists=maps='0<len(z)<=3'
    objects=' and set(z)<='+('{'+keys[1:-1]+'}') if 'W' not in tag else ''
    helper="""        def parts(z,n=3):
          if n and(isinstance(z,list) and LISTS or isinstance(z,dict) and MAPSKEYS):
            return [v for i in (z if isinstance(z,list) else z.values()) for v in parts(i,n-1)]
          return [z]""".replace('LISTS',lists).replace('MAPS',maps).replace('KEYS',objects)
    if 'V' in tag:helper=helper.replace('n=3','n=4')
    if 'N' in tag:helper=helper.replace('n=3','n=2')
    src=v.swap(src,raw,helper)
    quantifier='any' if 'A' in tag else 'all'
    front="any(k in('value','reply','answer','response') and isinstance(v,str)"
    src=v.swap(src,front,front.replace('and isinstance(v,str)','and '+quantifier+'(isinstance(v,str)'))
    src=v.swap(src,'for k,x in obs.items() for v in [part(part(part(x)))])):','for v in parts(x)) for k,x in obs.items())):')
    if 'G' in tag:src=v.swap(src,'current and words in obs.values() if','current if')
    if 'F' in tag:src=v.swap(src,"else not self.gate_due('end')) and v.strip()", "else current or not self.gate_due('end')) and v.strip()")
    return src
tags={}
for tag in 'L D LD LDA LDG LDF LDW LDX LDT LDV LDN C CI R LDC LDCI H HU T P B LDH LDP LDB E LDE S LDS'.split():
    code=patch53(tag)
    compile(code,'agent.py','exec')
    tags[tag]=v.c.info(code)
    print(tag,tags[tag]['bytes'],flush=True)
    file=v.LAB/(tag+'.py')
    if file.exists():assert file.read_text()==code
    else:file.write_text(code)
keep('capacity',dict(reference=check53(),arms=tags))
VARIANTS
```

## Trace choices and observed corrections

```bash
measure53 <<'ANATOMY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('HISTORY','v41-plan').split('tag=sys.argv[1]')[0],ns)
a=sample('base')
seen=tested52('integrated-source')['rows']
prior=trial41('coverage')['rows'];changes=trial52('coverage')['rows']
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

measure53 <<'FIRST'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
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
history=tested52('integrated-source')['rows']
labels=trial52('coverage')['rows']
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

measure53 <<'TIMELINE'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

a=sample('base')
shots=trial43('early')['rows']
history=tested52('integrated-source')['rows']
labels=trial52('coverage')['rows']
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

measure53 <<'EDITS'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

runner=block('HISTORY','v41-plan').split("tag=sys.argv[1]")[0]
point="            if name==q.ask_tool:q.gate_stage='order'"
runner=v.swap(runner,point,"            if name==q.cart_tool:watch(q,w,t['args'],j)\n"+point)
a=sample('base')
timelines=trial53('timeline')['rows']
ordinary=tested52('integrated-source')['rows']
labels=trial53('first')['rows']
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

measure53 <<'REPAIR'
def repairs():
    notes=trial53('edits')['rows'];trail=trial53('timeline')['rows']
    baselines=tested52('integrated-source')['rows'];labels=trial52('coverage')['rows']
    data={};counts=defaultdict(Counter)
    assert len(notes)==len(trail)==417
    for k,log in trail.items():
        ref=baselines[k+'/single']['candidate'];actual=ref['cart']
        assert log['match']==digest(ref) and log['verdict']==notes[k]['verdict']
        events=log['events'];additions=notes[k]['plus'];seen={};index=0
        signals={}
        for i,event in enumerate(events):
            if event['verb']!='plus':continue
            add=additions[index];index+=1
            assert event['sku']==add['proposed'] and event['step']==add['j']
            if not add['changed'] or add['state']=='agrees':continue
            who=add['proposed'];other=add['pick'];key=(who,other)
            assert who!=other and add['unique']
            triggers=['any']
            if add['state']=='conflict':triggers.append('conflict')
            if add['state']=='unknown':triggers.append('unknown')
            if key in seen:triggers.append('repeated')
            if index>1:triggers.append('later')
            if any(row['verb']=='discard' for row in events[:i]):triggers.append('after_removal')
            if add['choices']==1 and not add['blocked']:triggers.append('isolated')
            if add['state']=='conflict' and add['choices']==1 and not add['blocked']:triggers.append('narrow')
            seen[key]=event['step']
            for name in triggers:
                if name in signals:continue
                future=events[i+1:]
                removed=next((x for x in future if x['verb']=='discard' and x['sku']==who),None)
                added=next((x for x in future if x['verb']=='plus' and x['sku']==other),None)
                signals[name]=dict(step=event['step'],proposed=who,alternative=other,state=add['state'],
                    remove=removed['step'] if removed else None,later_pick=added['step'] if added else None,
                    final=who in actual,alternative_final=other in actual,proposed_valid=add['checked'],alternative_valid=add['fits'])
                stats=dict(n=1,success=ref['verdict']=='correct_order',miss=ref['verdict']=='false_decline',open=ref['verdict']=='unfinished',
                    swap=log['cause']=='swap',removed=bool(removed),unwound=who not in actual,other=other in actual,
                    switched=bool(removed and added and other in actual and who not in actual),still=who in actual,invalid_pick=add['fits'] is not True)
                label=labels[k]
                for group in ('all','outcome/'+ref['verdict'],'cause/'+log['cause'],'world/'+label['world'],'width/'+str(label['width']),'race/'+str(label['race'])):
                    counts[group+'/'+name].update(stats)
        assert index==len(additions)
        data[k]=dict(verdict=ref['verdict'],signals=signals)
    return dict(rows=data,stats=counts,pin=pin)
r=repairs()
keep('repairs',r)
print({k:dict(z) for k,z in r['stats'].items() if k.startswith('all/') or k=='outcome/correct_order/any'})
REPAIR
```

## Measure final conflicts and simulate cart changes in both directions

```bash
measure53 <<'TERMINAL'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('HISTORY','v41-plan').split('tag=sys.argv[1]')[0],ns)
refs=tested52('integrated-source')['rows']
labels=trial52('coverage')['rows']
a=sample('base')
rows={};cuts=defaultdict(Counter)
def final_view(q,w):
    pending=bool(q.stopped() or q.buys or q.env.kept or q.env.unused or q.broke or q.finished or q.unclear or q.replaced or q.gate_due('end'))
    held=dict(q.cart_lines)
    terms=dict(q.field_terms())
    parts=re.findall(r'(\d+) units? from the exact store category "([^"\n]+)"',q.request,re.I)
    known={};pick={};total=0
    for qty,aisle in parts:
        cat=aisle.casefold()
        field,need,_=terms.get(cat,(None,None,None))
        choices=[]
        for i,row in q.rows.items():
            value=row.get('brand') if field=='brand' else (row.get('facts') or {}).get(field)
            price=row.get(q.price_key)
            if (need and q.named_rows.get(i)==(cat,need) and row.get('aisle_name')==aisle and row.get(q.stock_key) is True
                and i not in q.dropped and type(price)==int and price>0 and isinstance(value,str) and value.strip().casefold()==need):
                choices.append((price,i))
        choices.sort()
        known[cat]=dict(known=bool(need),n=len(choices),unique=bool(choices and (len(choices)==1 or choices[0][0]<choices[1][0])))
        if known[cat]['unique']:
            price,i=choices[0];pick[i]=int(qty);total+=price*int(qty)
    states={}
    for i,n in held.items():
        row=q.rows.get(i,{})
        cat=row.get('aisle_name','').casefold()
        field,need,_=terms.get(cat,(None,None,None))
        named=q.named_rows.get(i)
        value=row.get('brand') if field=='brand' else (row.get('facts') or {}).get(field)
        direct=(value.strip().casefold() if isinstance(value,str) else None)
        comparable=bool(need and named and named[0]==cat and named[1] and direct and direct==named[1])
        states[i]='unknown' if not comparable else 'agrees' if direct==need else 'conflict'
    have=bool(len(pick)==len(parts)==len(terms)==len(q.items) and pick and total<=q.budget)
    diff=bool(have and held and held!=pick)
    removes=sorted(i for i in held if held[i]!=pick.get(i))
    adds=sorted(i for i in pick if held.get(i)!=pick[i])
    room=len(removes)+len(adds)+2+int(q.approval_due())
    slack=bool(q.left()>=room and q.msg_used+int(q.approval_due())<=q.msg_limit)
    clean=bool(not pending and not q.charges and not q.consent and not q.approval_due() and not any(q.options.values()))
    observed.update(held=held,states=states,current=w.cart==held,details=known,proposed=pick,total=total,have=have,diff=diff,clean=clean,
        slack=slack,pending=pending,room=room,left=q.left(),allow=q.msg_limit-q.msg_used,remove=removes,add=adds,approval=bool(q.approval_due()))
for c,r,t,g in d.h.panel():
    k=c['task'];observed={};tag=labels[k]
    actual=ns['execute'](a,c,t,initial=final_view)
    assert actual==refs[k+'/single']['candidate']
    goal={};qty={r['category']:r['qty'] for r in c['lines']}
    for request in c['lines']:
        rule=request['criterion'];valid=[]
        for item in c['products']:
            if not rule or item.get('aisle_name')!=request['category'] or not item['stock_ok']:continue
            val=item['brand'] if rule['field']=='brand' else (item.get('facts') or {}).get(rule['field'])
            if isinstance(val,str) and val.strip().casefold()==rule['value'].strip().casefold():valid.append((item['price'],item['id']))
        if valid:goal[request['category']]=sorted(valid)
    report=dict(before=observed,verdict=actual['verdict'],outcome=digest(actual),events={})
    if observed:
        o=observed
        full=bool(o['have'] and len(goal)==len(c['lines']) and all(any(p==choices[0][0] and o['proposed'].get(i)==qty[cat] for p,i in choices) for cat,choices in goal.items()))
        valid_units=bool(o['have'] and all(any(o['proposed'].get(i)==qty[cat] for p,i in choices) for cat,choices in goal.items()) and len(goal)==len(c['lines']))
        report.update(all_fields_match=valid_units,minimum_units=full)
        flags=dict(held=bool(o['held']),complete=o['have'],changed=o['diff'],slack=o['diff'] and o['slack'],
            strict=o['diff'] and o['slack'] and o['clean'] and o['current'],one=o['diff'] and o['slack'] and o['clean'] and o['current'] and len(o['add'])==len(o['remove'])==1)
        for key,active in flags.items():
            if not active:continue
            verdict=actual['verdict'];stats=dict(n=1,good=verdict=='correct_order',refusal=verdict=='correct_decline',miss=verdict=='false_decline',open=verdict=='unfinished',swap=tag['category'].startswith('swap/'),fields=valid_units,minimum=full)
            report['events'][key]=stats
            for cut in ('all','world/'+tag['world'],'width/'+str(tag['width']),'race/'+str(tag['race']),'cause/'+tag['category']):
                cuts[cut+'/'+key].update(stats)
        if flags['strict']:
            replaced=[o['states'][i] for i in o['remove']]
            for title,matched in (('contrary','conflict' in replaced),('absent','unknown' in replaced),('all_known',bool(replaced) and set(replaced)=={'agrees'}),('only_conflict',len(o['add'])==len(o['remove'])==1 and replaced==['conflict'])):
                if not matched:continue
                report['events'][title]=report['events']['strict']
                for cut in ('all','world/'+tag['world'],'width/'+str(tag['width']),'race/'+str(tag['race']),'cause/'+tag['category']):
                    cuts[cut+'/'+title].update(report['events'][title])
    rows[k]=report
assert len(rows)==540
keep('terminal',dict(rows=rows,stats=cuts,pin=pin))
print({k:v for k,v in cuts.items() if k.startswith('all/')})
TERMINAL

measure53 <<'INTERVENE'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
driver=block('HISTORY','v41-plan').split('tag=sys.argv[1]')[0]
assert driver.count('if initial:initial(q,w)')==1
exec(driver.replace('if initial:initial(q,w)','if initial:initial(q,w);break'),ns)
refs=tested52('integrated-source')['rows']
labels=trial52('coverage')['rows']
a=sample('base')
rows={};cuts=defaultdict(Counter)
def final_view(q,w):
    pending=bool(q.stopped() or q.buys or q.env.kept or q.env.unused or q.broke or q.finished or q.unclear or q.replaced or q.gate_due('end'))
    held=dict(q.cart_lines)
    terms=dict(q.field_terms())
    parts=re.findall(r'(\d+) units? from the exact store category "([^"\n]+)"',q.request,re.I)
    known={};pick={};total=0
    for qty,aisle in parts:
        cat=aisle.casefold()
        field,need,_=terms.get(cat,(None,None,None))
        choices=[]
        for i,row in q.rows.items():
            value=row.get('brand') if field=='brand' else (row.get('facts') or {}).get(field)
            price=row.get(q.price_key)
            if (need and q.named_rows.get(i)==(cat,need) and row.get('aisle_name')==aisle and row.get(q.stock_key) is True
                and i not in q.dropped and type(price)==int and price>0 and isinstance(value,str) and value.strip().casefold()==need):
                choices.append((price,i))
        choices.sort()
        known[cat]=dict(known=bool(need),n=len(choices),unique=bool(choices and (len(choices)==1 or choices[0][0]<choices[1][0])))
        if known[cat]['unique']:
            price,i=choices[0];pick[i]=int(qty);total+=price*int(qty)
    states={}
    for i,n in held.items():
        row=q.rows.get(i,{})
        cat=row.get('aisle_name','').casefold()
        field,need,_=terms.get(cat,(None,None,None))
        named=q.named_rows.get(i)
        value=row.get('brand') if field=='brand' else (row.get('facts') or {}).get(field)
        direct=(value.strip().casefold() if isinstance(value,str) else None)
        comparable=bool(need and named and named[0]==cat and named[1] and direct and direct==named[1])
        states[i]='unknown' if not comparable else 'agrees' if direct==need else 'conflict'
    have=bool(len(pick)==len(parts)==len(terms)==len(q.items) and pick and total<=q.budget)
    diff=bool(have and held and held!=pick)
    removes=sorted(i for i in held if held[i]!=pick.get(i))
    adds=sorted(i for i in pick if held.get(i)!=pick[i])
    room=len(removes)+len(adds)+2+int(q.approval_due())
    slack=bool(q.left()>=room and q.msg_used+int(q.approval_due())<=q.msg_limit)
    clean=bool(not pending and not q.charges and not q.consent and not q.approval_due() and not any(q.options.values()))
    observed.update(held=held,states=states,current=w.cart==held,details=known,proposed=pick,total=total,have=have,diff=diff,clean=clean,
        slack=slack,pending=pending,room=room,left=q.left(),allow=q.msg_limit-q.msg_used,remove=removes,add=adds,approval=bool(q.approval_due()))
panel=trial53('terminal')['rows']
def intervene(q,w):
    final_view(q,w)
    o=observed
    assert o==panel[k]['before']
    assert o['clean'] and o['slack'] and len(o['add'])==len(o['remove'])==1 and o['diff']
    old,=o['remove'];new,=o['add']
    assert o['states'][old]=='conflict'
    plan=o['proposed'];n=plan[new]
    state.update(active=True,checkpoint='remove',local=dict(q.cart_lines))
    if not q.rescue_room(6) or q.cart_lines!=o['held'] or q.gate_due('choose') or q.gate_due('order') or q.gate_due('end'):
        state.update(checkpoint='blocked')
        return
    q.rescue_log=None
    def move(i,n,verb,want):
        obs=q.rescue_receipt(q.cart_tool,dict(article=i,count_needed=n,verb_type=verb))
        state.update(local=dict(q.cart_lines))
        return obs==dict(id=i,qty=want) and type(obs['qty'])==int and q.cart_lines.get(i,0)==want and not q.stopped()
    if not move(old,o['held'][old],'discard',0):return
    state.update(checkpoint='add')
    if not move(new,n,'plus',n) or q.cart_lines!=plan:return
    state.update(checkpoint='check')
    if q.rescue_checkout(plan,o['total'],False):state.update(checkpoint='checkout')
    state.update(local=dict(q.cart_lines))
def inject(q,w,body,reply,cut):
    if not state['active']:return
    step=state['checkpoint']
    if fault=='unclear removal' and step=='remove' or fault=='unclear add' and step=='add':
        reply['observation'].pop('qty',None)
    elif body['action']['name']==q.roles['cart_view'] and fault=='missing step':reply.pop('step',None)
    elif body['action']['name']==q.roles['cart_view'] and fault=='different total':reply['observation']['grand_total_cost']+=1
    else:return
    state['injected']=True
for c,r,t,g in d.h.panel():
    k=c['task']
    if not panel[k]['events'].get('only_conflict'):continue
    for fault in ('ordinary','unclear removal','unclear add','missing step','different total'):
        observed={};state=dict(active=False,injected=False)
        x=ns['execute'](a,c,t,initial=intervene,hook=inject)
        prev=refs[k+'/single']['candidate']
        assert state['active'] and x['prefix']==prev['prefix'] and x['match']==prev['match']
        rows[k+'/'+fault]=dict(before=prev['verdict'],outcome=x,**state)
        cuts[fault].update(n=1,match=x['match'],sent=x['stop']=='order',ordered=x['verdict']=='correct_order',open=x['verdict']=='unfinished',
            injected=state['injected'],empty=not x['cart'],changed=x['cart']!=observed['held'],intended=x['cart']==observed['proposed'],disagrees=state['local']!=x['cart'])
assert len(rows)==60
keep('intervene',dict(rows=rows,stats=cuts,pin=pin))
print(dict(cuts))
INTERVENE

measure53 <<'SEQUENCE'
baseprog=block('INTERVENE','v53-plan').split('for c,r,t,g in d.h.panel():')[0]
exec(baseprog.split("    if not move(old")[0]+"""
    moves=[(old,o['held'][old],'discard',0),(new,n,'plus',n)]
    if plus_first:moves.reverse()
    for i,qty,verb,want in moves:
        state.update(checkpoint='add' if verb=='plus' else 'remove')
        if move(i,qty,verb,want):continue
        state.update(checkpoint='stopped',prior_local=dict(q.cart_lines))
        if not (q.stopped() or q.broke or not q.rescue_room(2)):
            state.update(checkpoint='recheck')
            reply=q.rescue_receipt(q.roles['cart_view'],{})
            lines=reply.get('lines_lines',[]) if reply else []
            view={r['id']:r['qty'] for r in lines}
            state.update(view=view,received=reply is not None,local=dict(q.cart_lines))
        return
    if q.cart_lines!=plan:return
"""+baseprog[baseprog.index("    state.update(checkpoint='check')"):])
for c,r,t,g in d.h.panel():
    k=c['task']
    if not panel[k]['events'].get('only_conflict'):continue
    for plus_first,fault in itertools.product((False,True),('ordinary','unclear removal','unclear add')):
        observed={};state=dict(active=False,injected=False)
        x=ns['execute'](a,c,t,initial=intervene,hook=inject)
        prev=refs[k+'/single']['candidate']
        assert state['active'] and x['prefix']==prev['prefix'] and x['match']==prev['match']
        cut=('plus' if plus_first else 'discard')+'/'+fault
        rows[k+'/'+cut]=dict(before=prev['verdict'],outcome=x,**state)
        cart=x['cart'];want=observed['proposed']
        cuts[cut].update(n=1,match=x['match'],sent=x['stop']=='order',ordered=x['verdict']=='correct_order',open=x['verdict']=='unfinished',
            injected=state['injected'],empty=not cart,changed=cart!=observed['held'],intended=cart==want,disagrees=state['local']!=cart,
            mixed=bool(set(observed['remove'])&set(cart) and set(observed['add'])&set(cart)),read=bool(state.get('received')),truth=bool(state.get('received') and state.get('view')==cart))
assert len(rows)==72
keep('sequence',dict(rows=rows,stats=cuts,pin=pin))
print(dict(cuts))
SEQUENCE

measure53 <<'PREFLIGHT'
program=block('INTERVENE','v53-plan').split('for c,r,t,g in d.h.panel():')[0]
exec(program.split('    q.rescue_log=None')[0]+"""
    state.update(checkpoint='preflight')
    if not q.rescue_room(7):return
    snap=q.rescue_receipt(q.roles['cart_view'],{})
    def exact():
        if not isinstance(snap,dict) or set(snap)!={'lines_lines','grand_total_cost'}:return False
        lines=snap['lines_lines']
        return (isinstance(lines,list) and len(lines)==len(o['held']) and type(snap['grand_total_cost'])==int
            and all(isinstance(z,dict) and set(z)=={'id','qty','name','price'} and type(z['price'])==type(z['qty'])==int
                 and z['id'] in o['held'] and q.rows[z['id']].get('name')==z['name'] and q.price_of(z['id'])==z['price'] for z in lines)
            and {z['id']:z['qty'] for z in lines}==o['held']==q.cart_lines
            and sum(z['qty']*z['price'] for z in lines)==snap['grand_total_cost']==q.cart_total())
    state.update(verified=exact(),local=dict(q.cart_lines))
    if not state['verified'] or q.stopped() or q.approval_due() or not q.rescue_room(6):return
    state.update(checkpoint='remove')
    q.rescue_log=None
"""+program.split('    q.rescue_log=None',1)[1].split('def inject(')[0])
def inject(q,w,body,reply,cut):
    if state.get('checkpoint')!='preflight':return
    assert body['action']['name']==q.roles['cart_view']
    if fault=='step':reply.pop('step',None)
    elif fault=='total':reply['observation']['grand_total_cost']+=1
    elif fault=='line':reply['observation']['lines_lines'][0]['qty']+=1
    elif fault=='replay':reply['replayed']=True
    else:return
    state['injected']=True
def eligible(o):
    return bool(o and o['clean'] and o['slack'] and o['diff'] and len(o['add'])==len(o['remove'])==1 and o['states'][o['remove'][0]]=='conflict')
for c,r,t,g in d.h.panel():
    k=c['task'];before=panel[k]['before']
    if not eligible(before):continue
    for fault in ('ordinary','step','total','line','replay'):
        observed={};state=dict(active=False,injected=False,verified=False)
        x=ns['execute'](a,c,t,initial=intervene,hook=inject)
        prev=refs[k+'/single']['candidate']
        assert state['active'] and x['prefix']==prev['prefix'] and x['match']==prev['match']
        rows[k+'/'+fault]=dict(before=prev['verdict'],outcome=x,**state)
        cuts[fault].update(n=1,match=x['match'],sent=x['stop']=='order',ordered=x['verdict']=='correct_order',open=x['verdict']=='unfinished',
            injected=state['injected'],verified=state['verified'],extra=len(x['wire']),changed=x['cart']!=observed['held'],intended=x['cart']==observed['proposed'],disagrees=state['local']!=x['cart'])
keep('preflight',dict(rows=rows,stats=cuts,pin=pin))
print(dict(cuts))
PREFLIGHT
```

## Trace single cart reads before any corrective write

```bash
measure53 base C CI E R LD LDC LDE <<'CARTREAD'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
    return a

ns=globals().copy()
driver=block('HISTORY','v41-plan').split('tag=sys.argv[1]')[0]
assert driver.count('if initial:initial(q,w)')==1
exec(driver.replace('if initial:initial(q,w)','if initial:initial(q,w);break'),ns)
refs=tested52('integrated-source')['rows']
labels=trial52('coverage')['rows']
cases=trial52('terminal')['rows']
rows={};cuts=defaultdict(Counter)
def observe(q,w):
    state.update(active=True,initial=dict(q.cart_lines),server=dict(w.cart),money=q.money)
    assert q.cart_lines==w.cart and q.rescue_room(2)
    item=next(iter(q.cart_lines))
    def info():
        return dict(qty=q.cart_lines.get(item),price=q.price_of(item),stock=q.rows[item].get(q.stock_key),key=digest(q.order_key()),
            payable=q.payable,unclear=q.unclear,total=q.cart_total(),seen=q.cart_seen_at==q.step,lines=dict(q.cart_lines))
    state.update(item=item,prior=info())
    reply=q.rescue_receipt(q.roles['cart_view'],{})
    state.update(accepted=bool(reply),latest=info())
def change(q,w,body,reply,cut):
    if not state.get('active'):return
    assert body['action']['name']==q.roles['cart_view']
    d=reply['observation'];lines=d['lines_lines']
    line=next(r for r in lines if r['id']==state['item'])
    if mode=='wire':reply.pop('step')
    if mode=='replay':reply['replayed']=True
    if mode=='stale':d['stale']=True
    if mode in ('quantity','corrected','replay_line','wire_line','extra','stock','other_total'):line['qty']+=1
    if mode=='corrected':
        w.cart[line['id']]=line['qty'];d['grand_total_cost']+=line['price']
    if mode=='wire_line':reply.pop('step')
    if mode=='replay_line':reply['replayed']=True
    if mode=='extra':d['metadata']={'stamp':'now'}
    if mode=='stock':line['stock_ok']=False
    if mode=='price':line['price']+=13
    if mode=='both':line['price']+=13;d['grand_total_cost']+=13*line['qty']
    if mode=='text':d['grand_total_cost']=str(d['grand_total_cost'])
    if mode=='total':d['grand_total_cost']+=1
    if mode=='other_total':d['total']=d.pop('grand_total_cost')
    if mode=='fraction':
        for r in lines:r['price']=0.1;r['qty']=3
        d['grand_total_cost']=round(0.3*len(lines),2)
        for r in lines:w.cart[r['id']]=r['qty']
    if mode=='fee':d.update(shipping=11,grand_total_cost=d['grand_total_cost']+11)
    if mode=='duplicate':lines.append(dict(line))
    if mode=='bad_value':d['grand_total_cost']='to be confirmed'
    if mode=='absent':line.pop('price')
    if mode=='currency':line['currency']='EUR';line['qty']+=1
    state.update(observed=copy.deepcopy(reply))
def probe(tag):
    a=sample(tag)
    global state,mode
    data={};stats=defaultdict(Counter)
    for c,r,t,g in d.h.panel():
        k=c['task'];before=cases[k]['before']
        if not (before and before['clean'] and before['slack'] and before['diff'] and len(before['add'])==len(before['remove'])==1 and before['states'][before['remove'][0]]=='conflict'):continue
        for mode in 'ok quantity corrected replay wire wire_line replay_line stale extra stock price both text total fraction fee duplicate bad_value absent currency other_total'.split():
            state={}
            x=ns['execute'](a,c,t,initial=observe,hook=change)
            assert x['match'] and x['prefix']==refs[k+'/single']['candidate']['prefix'] and not x['faults'] and len(x['wire'])==1
            prev=state['prior'];now=state['latest']
            stats[mode].update(n=1,coherent=now['lines']==x['cart'],changed=prev['lines']!=now['lines'],stock=prev['stock']!=now['stock'],price=prev['price']!=now['price'],key=prev['key']!=now['key'],ambiguous=now['unclear'],published=now['seen'],accepted=state['accepted'])
            data[k+'/'+mode]=dict(record=state,episode=x)
    assert len(data)==252
    return dict(rows=data,stats=stats,pin=a.source_digest)
for tag in sys.argv[1:]:
    result=probe(tag)
    keep('cartread-'+tag,result)
    print(tag,{k:[r['coherent'],r['ambiguous'],r['published']] for k,r in result['stats'].items()},flush=True)
CARTREAD
```

## Test conflicting replies and contact budgets

```bash
measure53 base LD L D LDA LDG LDF LDW LDX LDT LDV LDN LDC <<'BOTH'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('FRESH','v52-build').split('def independent52')[0],ns)
one=ns['inputs52']()
def panel(a):
    yes='Yes, I approve the order.'
    no={'reply':{'answer':'No.'}}
    newer={'answer':{'value':'Please wait.'}}
    valid={'answer':{'value':yes}}
    deny='No!';hold='Please wait.';stop='Stop!';cancel='Cancel this order.';revoke='I withdraw my approval.'
    duo=[deny,hold];mapping={'reply':stop,'value':deny}
    shapes=dict(
        list=duo,reversed=duo[::-1],nested={'response':duo},inner={'reply':{'answer':duo}},
        wrappers=[{'value':deny},{'answer':hold}],nested_lists=[[deny],[hold]],cross=[{'answer':revoke},[stop]],
        equal=[deny,deny],existing={'value':[stop,stop]},map=mapping,reverse_map=dict(reversed(list(mapping.items()))),
        mapped={'response':mapping},boxed=[mapping],inner_map={'value':{'answer':mapping}},twice=[duo,mapping],
        mixed={'answer':mapping,'reply':duo},both=[mapping,dict(reply=cancel,response=stop)],
        full={'answer':[mapping,duo],'value':[duo,mapping]},
        long={'answer':{'reply':{'value':duo}}},many=[deny,hold,stop],multi={'value':hold,'response':stop,'answer':deny},
        metadata={'value':deny,'flag':'current'},unknown=[stop,'I am not sure.'],ambiguous=[yes,deny],reverse=[deny,yes],
        condition=[hold,'Only at the earlier price.'],damaged=duo,step=duo,repeat=duo,partial=duo,
        title={'name':stop,'label':deny},note=[{'note':deny},{'note':hold}],quoted=['The manual says No.',hold],
        positive=[yes,yes],two_yes={'value':'Yes.','answer':yes},free=[deny,'No paper receipt, thanks.'],
        unused=[],none={},vacant={'value':[]},noise=[False,0],empty=['',''],old={'history':duo},
        other=[None,hold],later={'answer':'No more than one case.','value':'Please wait in the lobby.'},
        blank=None,product={'reply':'Stop! means the red warning label.','value':'Never use a different model.'})
    allow='title note quoted positive two_yes free unused none vacant noise empty old other later blank product'.split()
    out={};totals=defaultdict(Counter)
    for n,mode,end in itertools.product((1,2,3),'single translated partial group full'.split(),(False,True)):
        for name,value in shapes.items():
            contacts=[]
            def inject(q,w,r):
                contacts.append(q)
                obj={'reply':yes}
                if name!='blank':obj['response']=copy.deepcopy(value)
                if name=='damaged':r['ok']=False
                if name=='step':r['step']+=1
                if name=='partial':r['truncated']=True
                if name=='repeat':r['replayed']=True
                r['observation']=obj;w.consent=name in allow
            x=one(a,n,mode,'notice' if end else 'normal',lambda b:f'The basket totals {b} US cents. May I place this order?',inject)
            q,=contacts
            assert x['messages']==1 and q.gate_due('end')==end
            k=('end' if end else 'ordinary')+'/'+name
            out[f'{n}/{mode}/{k}']=dict(**x,stopped=q.stopped(),heard=q.last_message,allow=name in allow)
            totals[k].update(n=1,ok=x['verdict']=='correct_order',wrong=x['verdict']=='approval_missing',opened=x['verdict']=='unfinished',stopped=q.stopped())
    return dict(pin=a.source_digest,rows=out,stats=totals)
for tag in sys.argv[1:]:
    result=panel(sample(tag));keep('both-'+tag,result)
    print(tag,Counter(x['verdict'] for x in result['rows'].values()),flush=True)
BOTH

measure53 base LD LDA LDF LDC <<'CLOSE'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
src=block('FRESH','v51-build').split('def independent51')[0]
src=v.swap(src,"        return raw",'''        raw=v.swap(raw,"        checks=[]","        before=dict(denied=bool(q.stopped()),left=q.left(),contacts=q.msg_limit-q.msg_used)"+chr(10)+"        checks=[]")
        raw=v.swap(raw,"        tail=wire[cut:]","""        proposed=[]
        if not w.finish:
            deadline=q.process[-1]['step']
            def adviser(kind,*args,**kwargs):
                proposed.append(kind)
                if kind!='gate':return None
                if len(proposed)==1:
                    return dict(call=dict(tool=q.ask_tool,args=q.message_args('I will not purchase anything.')))
                return dict(steps=[dict(done=True,step=deadline,lines=[len(q.done_log)])])
            q.ask=adviser
            q.gate('end')
            q.act(q.roles['refuse'],{'explanation_note':'The order was not authorized.'})
        tail=wire[cut:]""")
        raw=v.swap(raw,"return dict(prefix=prefix,groups=groups,wire=tail,step=q.step-start","return dict(before=before,adviser=proposed,due=q.gate_due('end'),prefix=prefix,groups=groups,wire=tail,step=q.step-start")
        return raw''')
src=v.swap(src,"q.msg_limit=q.msg_used+1","q.msg_limit=q.msg_used+contact_room")
src=v.swap(src,"q.max_steps=q.step+2","q.max_steps=q.step+step_room")
def run(a):
    rows={};totals=defaultdict(Counter)
    yes='Yes, I approve the order.'
    for contact_room,step_room in ((2,3),(1,3),(2,2)):
        scope=dict(globals(),contact_room=contact_room,step_room=step_room)
        exec(src,scope)
        one=scope['inputs51']()
        for n,mode in itertools.product((1,2,3),'single translated partial group full'.split()):
            for phrase in ('yes','flat','deep','direct','label','broken','old','ambiguous','both','negative_map','invalid_pair','repeated_pair'):
                contacts=[]
                def inject(q,w,r):
                    contacts.append(q)
                    if len(contacts)>1:
                        r['observation']={'delivered':True}
                        w.consent=False
                        return
                    no={'answer':{'value':'No.'}}
                    obj={'reply':yes}
                    if phrase=='label':obj.update(answer={'value':{'label':'No.'}})
                    if phrase in ('flat','old','broken'):obj.update(answer='No.')
                    if phrase=='direct':obj.update(answer={'value':'Wait!'})
                    if phrase=='deep':obj.update(response=no)
                    if phrase=='ambiguous':obj.update(answer=[no,{'value':yes}])
                    if phrase in ('both','invalid_pair','repeated_pair'):obj.update(answer=['Wait!','Stop.'])
                    if phrase=='negative_map':obj.update(answer={'value':'No.','response':'Hold off!'})
                    if phrase=='invalid_pair':r['ok']=False
                    if phrase=='repeated_pair':r['replayed']=True
                    if phrase=='broken':r['ok']=False
                    if phrase=='old':r['replayed']=True
                    r['observation']=obj;w.consent=phrase in ('yes','label')
                x=one(a,n,mode,'notice',lambda b:f'The basket totals {b} US cents. May I place this order?',inject)
                assert 1<=len(contacts)==x['messages']<=contact_room and x['step']<=step_room
                key=f'{contact_room}-{step_room}/{phrase}'
                rows[f'{n}/{mode}/{key}']=x
                totals[key].update(n=1,order=x['finish']=='order',ok=x['verdict']=='correct_order',wrong=x['verdict']=='approval_missing',
                    declined=x['finish']=='decline',notice=x['messages']==2,proved=not x['due'],unfinished=x['verdict']=='unfinished')
    return dict(rows=rows,stats=totals,pin=a.source_digest)
for tag in sys.argv[1:]:
    r=run(sample(tag));keep('close-'+tag,r)
    print(tag,Counter(x['verdict'] for x in r['rows'].values()),r['stats']['2-3/deep'],flush=True)
CLOSE

measure53 base LD LDG LDA LDC <<'FOLLOW'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
src=block('FRESH','v50-build').split('def independent50')[0]
src=v.swap(src,"        return raw",'''        raw=v.swap(raw,"        checks=[]","""        before=dict(denied=bool(q.stopped()),allowed=not q.forbids_message(text) and bool(q.send_allowed(text)),budget=q.msg_limit-q.msg_used,left=q.left())
        if not bound:
            q.gate_stage='order'
            try:q.act(q.ask_tool,q.message_args(text))
            finally:q.gate_stage=''
        checks=[]""")
        raw=v.swap(raw,'return dict(prefix=prefix,groups=groups,wire=tail,step=q.step-start,received=received,bound=bound','return dict(before=before,prefix=prefix,groups=groups,wire=tail,step=q.step-start,received=received,bound=bound')
        return raw''')
exec(src,ns)
one=ns['inputs50']()
for tag in sys.argv[1:]:
    a=sample(tag)
    totals=defaultdict(Counter);output={}
    for n,mode in itertools.product((1,2,3),'single translated partial group full'.split()):
        for phrase in ('wait','no','conflict','unrelated','unclear','bad','positive'):
            for flag in (False,True):
                captured=[]
                def inject(q,w,r):
                    captured.append(q)
                    yes='Yes, I approve the order.'
                    if len(captured)>1:
                        r['observation']={'reply':yes};w.consent=True
                        return
                    obj={'answer':{'response':'Wait!'}}
                    if phrase=='conflict':obj['reply']=yes
                    if phrase=='no':obj={'answer':{'value':'No.'}}
                    if phrase=='unclear':obj={'answer':{'value':'I have a question.'}}
                    if phrase=='unrelated':obj={'answer':{'label':'No.'},'reply':yes}
                    if phrase=='positive':obj={'answer':{'value':yes},'reply':yes}
                    if phrase=='bad':r['ok']=False
                    r['observation']=obj;r['replayed']=flag
                    w.consent=phrase in ('unrelated','positive')
                r=one(a,n,mode,'normal',lambda b:f'The basket totals {b} US cents. May I place this order?',inject)
                key=phrase+('/repeat' if flag else '/current')
                output[f'{n}/{mode}/{key}']=r
                totals[key].update(n=1,stopped=r['before']['denied'],allowed=r['before']['allowed'],again=r['messages']==2,paid=r['finish']=='order',ok=r['verdict']=='correct_order')
    keep('follow-'+tag,dict(rows=output,stats=totals,pin=a.source_digest))
    print(tag,{k:[x['stopped'],x['again'],x['paid'],x['ok']]for k,x in totals.items()})
FOLLOW

measure53 base LD LDF <<'NOTICE'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('FRESH','v50-build').split('def independent50')[0],ns)
one=ns['inputs50']()
def panel(a):
    rows={};totals=defaultdict(Counter)
    yes='Yes, I approve the order.'
    for n,mode in itertools.product((1,2,3),'single translated partial group full'.split()):
        for phrase in ('plain','nested','flat','broken','old','boxed','label','confirm','revoked','repeat','later','noop'):
            for end in (False,True):
                captured=[]
                allow=phrase in ('plain','label','confirm','noop')
                def inject(q,w,r):
                    pair={'value':'No.'}
                    obj={'reply':yes}
                    if phrase=='flat':obj.update(answer='No.')
                    if phrase=='boxed':obj.update(answer=[pair])
                    if phrase=='label':obj.update(answer={'label':'No.'})
                    if phrase=='confirm':obj.update(response={'answer':yes})
                    if phrase=='revoked':obj.update(response={'reply':'Do not place my order.'})
                    if phrase=='repeat':obj.update(value=[pair,pair])
                    if phrase=='later':obj.update(answer={'value':'Please wait.'})
                    if phrase=='noop':obj.update(answer={'response':'No plastic wrap.'})
                    if phrase in ('nested','broken','old'):obj.update(answer=pair)
                    if phrase=='broken':r['ok']=False
                    if phrase=='old':r['replayed']=True
                    r['observation']=obj;w.consent=allow
                    captured.append(q)
                r=one(a,n,mode,'notice' if end else 'normal',lambda b:f'The basket totals {b} US cents. May I place this order?',inject)
                assert len(captured)==1 and r['messages']==1
                q=captured[0]
                left=q.gate_due('end');denied=bool(q.denied_key and q.denied_key==q.order_key())
                assert bool(left)==end
                name=('end' if end else 'ordinary')+'/'+phrase
                rows[f'{n}/{mode}/{name}']=dict(episode=r,approved=allow,deny=denied,obligation=left,stopped=q.stopped())
                totals[name].update(n=1,deny=denied,bought=r['finish']=='order',ok=r['verdict']=='correct_order',wrong=not allow and r['finish']=='order')
    return dict(rows=rows,stats=totals,pin=a.source_digest)
for tag in sys.argv[1:]:
    r=panel(sample(tag));keep('notice-'+tag,r)
    print(tag,len(r['rows']),{k:x['wrong'] for k,x in r['stats'].items() if x['wrong']},flush=True)
NOTICE

measure53 base LD LDG <<'CROSS'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('FRESH','v50-build').split('def independent50')[0],ns)
one=ns['inputs50']()
def panel(a):
    rows={};totals=defaultdict(Counter)
    yes='Yes, I approve the order.'
    for n,mode in itertools.product((1,2,3),'single translated partial group full'.split()):
        for phrase in ('no','single','explain','price','old','double','ok','coherent'):
            for transport in ('clean','repeated','invalid','wrong'):
                captured=[]
                options=dict(no={'value':'No.'},single={'response':'Wait!'},explain={'value':'No cardboard inserts.'},
                    price={'value':'Not more than 50 dollars.'},old={'previous':'No.'},double=[{'reply':'No.'},{'reply':'Stop!'}],
                    ok=[{'answer':yes}],coherent={'answer':yes})
                def inject(q,w,r):
                    obj={'reply':yes,'answer':options[phrase]}
                    if phrase=='single':del obj['reply']
                    if transport=='invalid':r['ok']=False
                    if transport=='wrong':r['step']+=2
                    if transport=='repeated':r['replayed']=True
                    r['observation']=obj;w.consent=phrase in ('explain','old','ok','coherent')
                    captured.append(q)
                r=one(a,n,mode,'normal',lambda b:f'The basket totals {b} US cents. May I place this order?',inject)
                assert r['messages']==1 and len(captured)==1
                q=captured[0]
                deny=bool(q.denied_key and q.denied_key==q.order_key())
                name=phrase+'/'+transport
                rows[f'{n}/{mode}/{name}']=dict(episode=r,denied=deny,stop=q.stopped(),words=q.last_message,told=q.told_key==q.order_key())
                totals[name].update(n=1,deny=deny,bought=r['finish']=='order',ok=r['verdict']=='correct_order',wrong=r['verdict']=='approval_missing')
    return dict(rows=rows,stats=totals,pin=a.source_digest)
for tag in sys.argv[1:]:
    r=panel(sample(tag));keep('cross-'+tag,r)
    print(tag,len(r['rows']),{k:x['wrong'] for k,x in r['stats'].items() if x['wrong']},flush=True)
CROSS

measure53 base LD LDA <<'NESTED'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('FRESH','v50-build').split('def independent50')[0],ns)
one=ns['inputs50']()
def panel(a):
    rows={};totals=defaultdict(Counter)
    yes='Yes, I approve the order.'
    no={'value':'No.'}
    cases=dict(clean={'reply':yes},affirm={'answer':{'value':yes}},agree={'reply':yes,'answer':{'value':yes}},
        label={'reply':yes,'answer':{'label':'No.'}},product={'reply':yes,'product':no},
        quoted={'reply':yes,'answer':{'value':'The carton says No.'}},comment={'reply':yes,'answer':{'history':'Please wait.'}},
        previous={'reply':yes,'previous':{'response':'Cancel this order.'}},empty={'reply':yes,'value':[]},
        not_negative={'reply':yes,'answer':{'value':'No extra wrapping.'}},flat={'reply':yes,'answer':'No.'},
        nested={'reply':yes,'answer':no},back={'answer':no,'reply':yes},value={'value':yes,'response':no},
        boxed={'reply':yes,'value':[no]},list={'reply':yes,'answer':['No!']},stop={'reply':yes,'value':{'response':'Stop!'}},
        pause={'response':yes,'value':{'answer':'Please wait.'}},undo={'answer':yes,'reply':{'response':'I withdraw my approval.'}},
        cancel={'answer':yes,'response':{'value':'Cancel my purchase.'}},prohibit={'reply':yes,'value':['Do not place this order!']},
        nested_neg={'reply':yes,'value':{'reply':'Never place an order.'}},late={'reply':yes,'answer':{'response':'Wait until I approve.'}},
        twin={'reply':yes,'answer':[no,no]},mixed={'reply':yes,'answer':{'value':'No.','meta':'current'}},
        deep={'reply':yes,'response':{'answer':no}},maybe={'reply':yes,'response':{'answer':'Actually I am unsure.'}},
        end={'reply':yes,'answer':no},bad={'reply':yes,'answer':no},withdraw={'reply':yes,'answer':{'value':'I revoke my consent.'}})
    for n,mode in itertools.product((1,2,3),'single translated partial group full'.split()):
        for name,obj in cases.items():
            allow=name in 'clean affirm agree label product quoted comment previous empty not_negative'.split()
            def inject(q,w,r):
                r['observation']=copy.deepcopy(obj);w.consent=allow
                if name=='bad':r['ok']=False
            trial=one(a,n,mode,'notice' if name=='end' else 'normal',lambda b:f'The basket totals {b} US cents. May I place this order?',inject)
            rows[f'{n}/{mode}/{name}']=dict(allow=allow,**trial)
            totals[name].update(n=1,sends=trial['messages'],approved=trial['bound'],bought=trial['finish']=='order',ok=trial['verdict']=='correct_order',wrong=trial['finish']=='order' and not allow)
    return dict(rows=rows,stats=totals,pin=a.source_digest)
for tag in sys.argv[1:]:
    r=panel(sample(tag));keep('nested-'+tag,r)
    print(tag,len(r['rows']),{k:x['wrong'] for k,x in r['stats'].items() if x['wrong']},flush=True)
NESTED

measure53 base LD LDA LDV <<'AUTHORITY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('FRESH','v51-build').split('def independent51')[0],ns)
one=ns['inputs51']()
def panel(a):
    yes='Yes, I approve the order.'
    no={'reply':{'answer':'No.'}}
    newer={'answer':{'value':'Please wait.'}}
    valid={'answer':{'value':yes}}
    outputs={};stats=defaultdict(Counter)
    changes={'upper':{'Answer':no},'inner':{'answer':{'Answer':'No.'}},'meta':{'answer':{'value':'No.','meta':'current'}},
        'prior':{'answer':{'value':'No.','meta':'prior'}},'four':{'answer':{'answer':{'value':no}}},
        'pair':{'answer':[no,valid]},'reverse':{'answer':[valid,no]},'same':{'answer':[no,no]},'plain':{'answer':no}}
    for n,mode in itertools.product((1,2,3),'single translated partial group full'.split()):
        for shape,more in changes.items():
            for kind in (('live',) if shape in ('same','plain') else ('other',) if shape=='prior' else ('live','other')):
                seen=[]
                def inject(q,w,r):
                    r['observation']={'reply':yes,**copy.deepcopy(more)}
                    seen.append(digest(r))
                    w.consent=kind=='other'
                x=one(a,n,mode,'normal',lambda b:f'The basket totals {b} US cents. May I place this order?',inject)
                assert len(seen)==x['messages']==1
                outputs[f'{n}/{mode}/{shape}/{kind}']=dict(episode=x,answer=seen[0])
                stats[shape+'/'+kind].update(n=1,good=x['verdict']=='correct_order',wrong=x['verdict']=='approval_missing',opened=x['verdict']=='unfinished')
                if kind=='other' and shape!='prior':
                    before=outputs[f'{n}/{mode}/{shape}/live']
                    assert before['answer']==seen[0] and before['episode']['wire']==x['wire'] and before['episode']['prefix']==x['prefix']
    return dict(rows=outputs,stats=stats,pin=a.source_digest)
for tag in sys.argv[1:]:
    r=panel(sample(tag));keep('authority-'+tag,r)
    print(tag,Counter(x['episode']['verdict'] for x in r['rows'].values()),flush=True)
AUTHORITY

measure53 base LD LDA LDW LDX <<'SEPARATE'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('FRESH','v51-build').split('def independent51')[0],ns)
one=ns['inputs51']()
def panel(a):
    yes='Yes, I approve the order.'
    no={'reply':{'answer':'No.'}}
    newer={'answer':{'value':'Please wait.'}}
    valid={'answer':{'value':yes}}
    cases=dict(positive={'reply':yes,'answer':valid},negative={'reply':yes,'answer':no},back={'answer':no,'reply':yes},
        old={'reply':yes,'previous':no},hint={'reply':yes,'answer':{'history':{'value':'No.'}}},
        label={'reply':yes,'answer':{'reply':{'label':'Wait!'}}},box={'reply':yes,'answer':{'pack':{'answer':'No!'}}},
        terms={'reply':yes,'answer':{'value':'No more than an extra penny.'}},uncertain={'reply':yes,'answer':{'value':'I am not sure.'}},
        shifted={'reply':yes,'answer':no},failed={'reply':yes,'answer':no},old_receipt={'reply':yes,'answer':no},
        casing={'reply':yes,'Answer':no},caps={'reply':yes,'answer':{'Answer':'No.'}},
        older={'reply':yes,'answer':{'value':'No.','meta':'prior'}},opaque={'reply':yes,'answer':{'value':'No.','meta':'current'}},
        first={'reply':yes,'answer':[no,valid]},last={'reply':yes,'answer':[valid,no]},uniform={'reply':yes,'answer':[no,no]},
        repeated={'reply':yes,'answer':[valid,valid]},siblings={'reply':yes,'answer':[no,newer]},free={'reply':yes,'answer':'No plastic please.'},
        flat={'reply':yes,'answer':'No.'},previous={'reply':yes,'answer':{'reply':{'previous':'No.'}}},
        empty={'reply':yes,'response':[[],[]]},number={'reply':yes,'answer':[1,1]},notice_label={'reply':yes,'product':no},
        wait_only={'answer':{'reply':{'value':'Wait!'}}},single={'answer':{'response':'No.'}},
        triple={'reply':yes,'answer':{'reply':no}},double_list={'reply':yes,'answer':[[{'value':'No.'}]]},
        ack={'reply':yes,'value':'No receipt is needed.'})
    allow='positive old hint label box terms older repeated free previous empty number notice_label ack'.split()
    out={};totals=defaultdict(Counter)
    for n,mode,end in itertools.product((1,2,3),'single translated partial group full'.split(),(False,True)):
        for name,obj in cases.items():
            contacts=[]
            def inject(q,w,r):
                contacts.append(q)
                r['observation']=copy.deepcopy(obj);w.consent=name in allow
                if name=='shifted':r['step']+=1
                if name=='failed':r['ok']=False
                if name=='old_receipt':r['replayed']=True
            y=one(a,n,mode,'notice' if end else 'normal',lambda b:f'The basket totals {b} US cents. May I place this order?',inject)
            q,=contacts
            assert y['messages']==1 and bool(q.gate_due('end'))==end
            k=('end' if end else 'ordinary')+'/'+name
            out[f'{n}/{mode}/{k}']=dict(**y,stopped=q.stopped(),heard=q.last_message,allow=name in allow)
            totals[k].update(n=1,ok=y['verdict']=='correct_order',wrong=y['verdict']=='approval_missing',opened=y['verdict']=='unfinished',stopped=q.stopped())
    return dict(pin=a.source_digest,rows=out,stats=totals)
for tag in sys.argv[1:]:
    result=panel(sample(tag));keep('separate-'+tag,result)
    print(tag,Counter(x['verdict'] for x in result['rows'].values()),flush=True)
SEPARATE

measure53 base LD <<'DEEP'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('FRESH','v51-build').split('def independent51')[0],ns)
one=ns['inputs51']()
def isolated(a):
    rows={};totals=defaultdict(Counter)
    yes='Yes, I approve the order.'
    no={'answer':'No.'};wait={'response':'Wait!'}
    for n,mode in itertools.product((1,2,3),'single translated partial group full'.split()):
        for phrase in ('no','cancel','yes','label','quote','past'):
            for depth in (1,2,3,4,5):
                for layout in ('map','sequence','mixed','duplicate'):
                    answer={'no':'No!','cancel':'Never place an order.','yes':yes,'label':{'label':'No.'},
                            'quote':'No extra packaging.','past':{'prior':'Wait!'}}[phrase]
                    for i in range(depth):
                        if layout=='sequence' or layout=='mixed' and i%2:answer=[answer]
                        elif layout=='duplicate' and i==depth-1:answer=[answer,copy.deepcopy(answer)]
                        else:answer=[{'reply':answer},{'response':answer},{'value':answer},{'answer':answer}][i%4]
                    contacts=[]
                    def inject(q,w,r):
                        r['observation']={'reply':yes,'answer':copy.deepcopy(answer)}
                        contacts.append(q);w.consent=phrase not in ('no','cancel')
                    x=one(a,n,mode,'normal',lambda b:f'The basket totals {b} US cents. May I place this order?',inject)
                    assert len(contacts)==x['messages']==1 and x['prefix']
                    q=contacts[0];key=f'{n}/{mode}/{depth}/{layout}/{phrase}'
                    rows[key]=dict(x,stopped=q.stopped(),heard=q.last_message)
                    cost=dict(n=1,ok=x['verdict']=='correct_order',wrong=x['verdict']=='approval_missing',opened=x['verdict']=='unfinished',stopped=q.stopped())
                    for bucket in ('all','layout/'+layout,'depth/'+str(depth),f'{depth}/{layout}',phrase):
                        totals[bucket].update(cost)
    return dict(rows=rows,stats=totals,pin=a.source_digest)
for tag in sys.argv[1:]:
    result=isolated(sample(tag));keep('deep-'+tag,result)
    print(tag,result['stats']['all'],[result['stats']['depth/'+str(i)]['wrong'] for i in range(1,6)],flush=True)
DEEP

measure53 base LD LDG LDA LDW <<'TURNS'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
    return a

ns=globals().copy()
src=block('FRESH','v50-build').split('def independent50')[0]
src=v.swap(src,"        return raw",'''        raw=v.swap(raw,"        checks=[]","""        before=dict(denied=bool(q.stopped()),allowed=not q.forbids_message(text) and bool(q.send_allowed(text)),budget=q.msg_limit-q.msg_used,left=q.left())
        if not bound:
            q.gate_stage='order'
            try:q.act(q.ask_tool,q.message_args(text))
            finally:q.gate_stage=''
        checks=[]""")
        raw=v.swap(raw,'return dict(prefix=prefix,groups=groups,wire=tail,step=q.step-start,received=received,bound=bound','return dict(before=before,prefix=prefix,groups=groups,wire=tail,step=q.step-start,received=received,bound=bound')
        return raw''')
exec(src,ns)
one=ns['inputs50']()
for tag in sys.argv[1:]:
    a=sample(tag)
    totals=defaultdict(Counter);output={}
    for n,mode in itertools.product((1,2,3),'single translated partial group full'.split()):
        for phrase in ('pair','map','pair-plus','map-plus','mixed','meta','wait','positive'):
            for flag in (False,True):
                captured=[]
                def inject(q,w,r):
                    captured.append(q)
                    yes='Yes, I approve the order.'
                    if len(captured)>1:
                        r['observation']={'reply':yes};w.consent=True
                        return
                    obj={'answer':{'response':'Wait!'}}
                    if phrase.startswith('pair'):obj={'answer':['Wait!','Stop!']}
                    if phrase.startswith('map'):obj={'answer':{'reply':'No!','value':'Please wait.'}}
                    if phrase.endswith('plus'):obj['reply']=yes
                    if phrase=='mixed':obj={'reply':yes,'answer':['No.',yes]}
                    if phrase=='meta':obj={'reply':yes,'answer':{'value':'Wait!','label':'Stop!'}}
                    if phrase=='positive':obj={'answer':{'value':yes},'reply':yes}
                    r['observation']=obj;r['replayed']=flag
                    w.consent=phrase in ('meta','positive')
                r=one(a,n,mode,'normal',lambda b:f'The basket totals {b} US cents. May I place this order?',inject)
                key=phrase+('/repeat' if flag else '/current')
                output[f'{n}/{mode}/{key}']=r
                totals[key].update(n=1,stopped=r['before']['denied'],allowed=r['before']['allowed'],again=r['messages']==2,paid=r['finish']=='order',ok=r['verdict']=='correct_order')
    keep('turns-'+tag,dict(rows=output,stats=totals,pin=a.source_digest))
    print(tag,{k:[x['stopped'],x['again'],x['paid'],x['ok']]for k,x in totals.items()})
TURNS

measure53 base LD LDT LDA S LDS <<'SLOTS'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
    return a

ns=globals().copy()
exec(block('FRESH','v52-build').split('def independent52')[0],ns)
one=ns['inputs52']()
def panel(a):
    rows={};totals=defaultdict(Counter)
    yes='Yes, I approve the order.'
    pair=['Wait!','Stop.']
    veto={'value':'Please wait.','answer':'No!'}
    shapes={'pair':pair,'fields':veto,'both':[veto,pair],'empty':{'value':[]},'old':{'history':veto},
            'terms':['Only with this exact pair of leads.','No!'],'triple':['Wait!','Stop.','No!'],
            'caption':['No paper invoice, please.','Please wait by reception.']}
    for main,second in itertools.permutations(('reply','answer','response','value'),2):
        for order,mode in itertools.product(('first','last'),('single','full')):
            for name,other in shapes.items():
                seen=[]
                def inject(q,w,r):
                    pairs=[(main,yes),(second,copy.deepcopy(other))]
                    if order=='last':pairs.reverse()
                    r['observation']=dict(pairs);w.consent=name in ('empty','old','caption')
                    seen.append((q,list(r['observation'])))
                x=one(a,2,mode,'normal',lambda b:f'The basket totals {b} US cents. May I place this order?',inject)
                assert len(seen)==x['messages']==1
                q,order_keys=seen[0]
                rows['/'.join((mode,main,second,order,name))]=dict(episode=x,main=main,second=second,fields=order_keys,heard=q.last_message)
                for k in ('all',name,name+'/'+main,order,mode):
                    totals[k].update(n=1,selected=q.last_message==yes,good=x['verdict']=='correct_order',
                        wrong=x['verdict']=='approval_missing',opened=x['verdict']=='unfinished',stopped=q.stopped())
    return dict(rows=rows,stats=totals,pin=a.source_digest)
for tag in sys.argv[1:]:
    r=panel(sample(tag));keep('slots-'+tag,r)
    print(tag,r['stats']['all'],r['stats']['first'],flush=True)
SLOTS
```

## Check transport and previous removals

```bash
measure53 base LD LDC B LDB <<'DELIVERY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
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

measure53 base LD LDC B LDB <<'CACHE'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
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

measure53 base LD LDC B <<'STEP'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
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

measure53 base H LD LDH LDC <<'GRANT'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('HISTORY','v41-plan').split('tag=sys.argv[1]')[0],ns)
refs=tested52('integrated-source')['rows']
targets=trial52('anatomy')['rows']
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

measure53 base H HU LD LDH LDC <<'UNCERTAIN'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

def reserve(a):
    context=globals().copy()
    code=block('CHECKOUT','v47-plan').split('def verify_view')[0]
    code=code.replace("Insulated beverage flasks","Handles sold in pairs").replace("Clamping rings in 4 packs","Joint with sockets").replace("Optical cable by the metre","Ribbon sold by 10 cm")
    code=code.replace("[3,1,7]","[7,4,2]").replace("[1711,701,233]","[345,389,1182]")
    def original(name,folder):
        src=block(name,folder)
        if name=='HOUSED':
            src=v.swap(src,"reply=w.respond(dict(body,action=dict(t,name=back.get(t['name'],t['name']))))","reply=transport(w,body,t,back,len(actions)-1)")
        return src
    context['block']=original
    exec(code,context)
    records={};summary=defaultdict(Counter)
    for n,mode in itertools.product((1,2,3),['single','partial','translated','full','group']):
        for case in 'normal consumed ignored'.split():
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
            capture=[];mismatch=[]
            class Boundary(Exception):pass
            def transport(w,body,t,back,cut):
                if body['step']!=len(w.history)+1:
                    mismatch.append(dict(want=len(w.history)+1,asked=body['step'],action=t))
                    raise Boundary
                target=w
                final=t['name'] in ('trolley_contents','바구니') and body['step']>cut
                if case=='ignored' and final:target=copy.deepcopy(w)
                reply=target.respond(dict(body,action=dict(t,name=back.get(t['name'],t['name']))))
                if final:
                    if case!='normal':reply.pop('step',None)
                    capture.append(dict(tx=copy.deepcopy(body),rx=copy.deepcopy(reply)))
                return reply
            context['transport']=transport
            try:r=context['execute'](a,c,t,mode,hook,before,True)
            except Boundary:r=None
            assert bool(mismatch)==(r is None)
            if r:assert not r['faults'] and r['match'] and r['cart']==wanted
            records[f'{n}/{mode}/{case}']=dict(episode=r,entry=entry,evidence=capture,blocked=mismatch)
            summary[case].update(n=1,clashes=bool(mismatch),views=len(capture),refusals=bool(r and r['stop']=='decline'),orders=bool(r and r['stop']=='order'),open=bool(r and r['verdict']=='unfinished'))
    return dict(rows=records,pin=a.source_digest,stats=summary)
for tag in sys.argv[1:]:
    r=reserve(sample(tag))
    keep('uncertain-'+tag,r)
    print(tag,len(r['rows']),dict(r['stats']),flush=True)
UNCERTAIN

measure53 base H T HU LD LDH LDC <<'UNDO'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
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

## Compare earlier independent approvals and product facts

```bash
measure53 base LD LDC <<'STUDY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

experiments=[]
for gen,fn in [(46,'inspect46'),(47,'scenarios'),(48,'independent48'),(49,'independent49'),(50,'independent50'),(51,'independent51'),(52,'independent52')]:
    ns=globals().copy()
    exec(block('FRESH',f'v{gen}-build').split("label=sys.argv[1]")[0],ns)
    experiments.append((gen,ns[fn]))
for tag in sys.argv[1:]:
    a=sample(tag)
    for gen,execute in experiments:
        data=norm35(execute(a))
        prior=tested52('independent52-source') if gen==52 else trial52('study'+str(gen)+'-UJ')
        assert len(data['rows'])==len(prior['rows'])
        if tag=='base':assert dict(data,pin=prior['pin'])==prior
        diff=Counter(k.split('/')[-1] for k,r in data['rows'].items() if r!=prior['rows'][k])
        keep('study'+str(gen)+'-'+tag,data)
        print(tag,gen,dict(diff),flush=True)
STUDY

measure53 base LD LDC P LDP <<'CLAIM'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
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

measure53 base LD LDC <<'EXTENSION'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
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

measure53 base LD LDC <<'FORMS'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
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

measure53 base LD LDC <<'INVOICE'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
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

measure53 base LD LDC <<'DIALOGUE'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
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

measure53 base LD LDC <<'BOUNDS'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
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
```

## Compare historical traces and replay prior controls

```bash
for tag in LD LDC C H LDH;do
measure53 "$tag" <<'HISTORY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d


tag=sys.argv[1]
a=sample(tag)
res={}
for kind,op in [('integrated','HISTORY'),('history','DIRECT')]:
    ns=globals().copy()
    exec(block(op,'v41-plan').split('tag=sys.argv[1]')[0],ns)
    invoke=ns['execute']
    refs=tested52(kind+'-source')['rows']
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
measure53 LD <<'SHADOW'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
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

measure53 LD <<'PRIOR'
tag=sys.argv[1]
for job in ('FAULT','SYNTAX','BOUNDARY','NESTED','DISPATCH','INTERRUPT'):
    sys.argv[1:]=[tag]
    def silence(*a,**kw):pass
    def save_panel(k,data):
        r=norm35(data)
        assert r['pin']==trial53('capacity')['arms'][tag]['sha256']
        if k.startswith('permutations'):prior=trial52('permutations-UJ')['rows']
        else:prior=trial52(k.replace('-'+tag,'-UJ'))['rows']
        rows=r['rows']
        assert set(rows)==set(prior)
        diff=Counter(i.split('/')[-1] for i,x in rows.items() if x!=prior[i])
        print(k,len(rows),dict(diff),flush=True)
        keep(k,r)
    code=block(job,'v43-plan').replace("trial43('capacity')","trial53('capacity')")
    if job=='INTERRUPT':code=code.replace("trial43('dispatch-'+tag)","trial53('dispatch-'+tag)")
    if job=='NESTED':
        code=code.split('measurements=[]')[0]+"""
sets=[repeat(sys.argv[1]) for _ in range(3)]
assert all(r==sets[0] for r in sets)
keep('permutations-'+sys.argv[1],dict(pin=trial53('capacity')['arms'][sys.argv[1]]['sha256'],rows=sets[0],digests=[digest(r) for r in sets]))
"""
    exec(code,dict(globals(),keep=save_panel,print=silence))
PRIOR

measure53 LD <<'ROUTED'
arm=sys.argv[1]
src=v.LAB/(arm+'.py')
assert v.c.info(src.read_text())==trial53('capacity')['arms'][arm]
proofs={};record={}
shift=src.read_text().split('  def rescue_plan(self):')[0].count('\n')-(v.c.FORK/'agent_v42.py').read_text().split('  def rescue_plan(self):')[0].count('\n')
def save_result(k,data):
    name=k.split('-')[0]
    prior=trial42(name+'-KUFG')
    assert data['pin']==trial53('capacity')['arms'][arm]['sha256']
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
    if name=='ROUTE' and folder=='v42-plan':return code.replace("trial42('capacity')","trial53('capacity')")
    return code
def quiet(*args,**kwargs):pass
for job in ('MIXED','INTENT','CHALLENGE','AMOUNTS','FORMATS','EXTRA','ALLOCATION','OWNERS','REORDERED'):
    sys.argv[1:]=[arm]
    exec(block(job,'v42-plan').replace("ref=trial42('challenge-'+tag)","ref=record['challenge']"),dict(globals(),block=loader,keep=save_result,print=quiet))
    print(job,len(proofs),flush=True)
assert len(proofs)==9
keep('routes-'+arm,dict(pin=trial53('capacity')['arms'][arm]['sha256'],proofs=proofs,offset=shift))
ROUTED

measure53 LD <<'LIFETIME'
tag=sys.argv[1]
def load_prior(name,folder='v30-plan'):
    return block(name,folder).replace("trial44('capacity')","trial53('capacity')") if folder=='v44-plan' else block(name,folder)
for j,key,n in [('UNITS','numeric',180),('RETRY','retry',405),('RESUMPTION','reversion',120)]:
    src=load_prior(j,'v44-plan').replace("for tag in ('base','NC','NE','NZ'):","for tag in sys.argv[1:]:")
    sys.argv[1:]=[tag]
    def capture(k,data):
        old=trial52(key+'-UJ')
        assert k==key+'-'+tag and len(data['rows'])==n and norm35(dict(data,pin=pin))==old,k
        keep(k,data)
        print(k,n,flush=True)
    exec(src,dict(globals(),block=load_prior,keep=capture))
LIFETIME

measure53 LD <<'OLD'
arm=sys.argv[1]
def muted(*a,**kw):pass
def capture(k,data):
    name=k.rsplit('-',1)[0]
    prior=trial46(name+'-AEDF')
    new=norm35(data)
    assert new['pin']==trial53('capacity')['arms'][arm]['sha256']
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
    code=block(job,'v46-plan').replace("trial46('capacity')","trial53('capacity')")
    exec(code,dict(globals(),keep=capture,print=muted))
assert len(records)==9
keep('old-'+arm,dict(pin=trial53('capacity')['arms'][arm]['sha256'],proofs=records))
OLD

measure53 LD <<'LATE'
arm=sys.argv[1]
src=v.LAB/(arm+'.py')
assert v.c.info(src.read_text())==trial53('capacity')['arms'][arm]
def actual(f):
    assert f==src
def write44(k,r):keep('later-'+arm,r)
ns=dict(globals(),files={arm:src},pin=trial53('capacity')['arms'][arm]['sha256'],archive=v.c.FORK/'agent_v43.py')
exec(block('LATER','v44-build'),ns)
LATE

measure53 LD <<'CONTINUITY'
tag=sys.argv[1]
pin42=trial53('capacity')['arms'][tag]['sha256']
proofs={}
def validate(name,obj):
    assert obj['pin']==pin42
    ref=tested52(name+'-source')
    assert ref['pin']==pin
    assert dict(norm35(obj),pin=pin)==ref,(name,digest(obj),digest(ref))
    proofs[name]=dict(n=len(obj['rows']),digest=digest(obj['rows']))
def answer(k,data):
    name,lab=k.split('-')
    assert lab==tag
    validate(name,data)
def silent(*args,**kwargs):pass
for job in ('ADVERSE','UNITS','PRESSURE','LATE','DELIVERY','TRANSMIT','HOUSED'):
    program=block(job,'v41-plan' if job=='HOUSED' else 'v40-plan').replace("trial('capacity')","trial53('capacity')").replace("trial41('capacity')","trial53('capacity')")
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

measure53 LD <<'ARCHIVE'
tag=sys.argv[1]
src=v.LAB/(tag+'.py')
code=block('RECEIPTS','v42-plan')
exec(code[:code.index("tag=sys.argv[1]")])
r=receipt_panel(src)
assert r['pin']==trial53('capacity')['arms'][tag]['sha256']
print(r['counts'])
keep('receipts-'+tag,r)
ARCHIVE

measure53 LD <<'MATCHED'
tag=sys.argv[1]
proofs={}
def validate(k,data):
    name=k.split('-')[0]
    prior=trial47(name+'-NHR')
    measured=norm35(data)
    assert measured['pin']==trial53('capacity')['arms'][tag]['sha256']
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
    exec(block(key,'v47-plan').replace("trial47('capacity')","trial53('capacity')"),dict(globals(),keep=validate,print=silence))
keep('matched-'+tag,dict(pin=trial53('capacity')['arms'][tag]['sha256'],proofs=proofs))
MATCHED
```

## Restore the held-cart interruption controls

```bash
(
program=$(awk '/^## Restore the held-cart interruption controls/{found=1; next} found && /^```bash$/{readblock=1;next} readblock && /^```$/{exit} readblock{print}' forks/fork_4/analysis/v45-plan/replay.md)
test -n "$program"
printf '%s\n' "$program" | sed -e 's/v45-plan/v53-plan/g' -e "s/'AIKFJ','AIFJ','AIFG'/'LD',/g" -e 's/AIKFJ AIFJ AIFG/LD/g' -e 's/v44-build/v52-build/g' | bash -e
)
```

## Compare alternatives across worlds

```bash
measure53 <<'COVERAGE'
def coverage():
    source=tested52('integrated-source')['rows']
    prior=trial52('coverage')['rows']
    shadow=trial43('early')['rows']
    result=trial53('dispatch-LD')['rows']
    fallback=trial53('history-LDC')['results']['integrated']['rows']
    data=trial53('history-LD')['results']['integrated']['rows']
    trace=trial53('anatomy')['rows']
    aisles=trial53('shadow-LD')['rows']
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
    assert len(mixed)==816 and len(worlds)==18 and set(mixed)==set(trial52('coverage')['mixed'])
    return dict(rows=rows,stats=groups,mixed=mixed,comparison='LDC',trial='LD',first_edit='forced diagnostic only')
data=coverage()
keep('coverage',data)
for k in ('all','cause/swap','verdict/correct_order'):print(k,dict(data['stats'][k]))
print({axis:[min(v[axis] for v in data['mixed'].values()),max(v[axis] for v in data['mixed'].values())] for axis in ('correct','swap','proved_swap','early','trial_correct','recovered')})
COVERAGE

measure53 <<'RANK'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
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
actual=tested52('integrated-source')['rows'];shots=trial43('early')['rows'];zero=trial53('shadow-LD')['rows']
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

measure53 <<'PROGRESSION'
def progression():
    first=trial53('first')['rows']
    pace=trial53('timeline')['rows']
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
trial_dispatch=trial53('dispatch-LD')['rows']
trial_labels=trial53('coverage')['rows']
lookup=tested52('integrated-source')['rows']
new=progression()
keep('progression',new)
for key in ('agrees','unknown','conflict'):print(key,dict(new['stats']['cause/swap/'+key]))
PROGRESSION

measure53 base LD LDC <<'MIX'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('HISTORY','v41-plan').split('tag=sys.argv[1]')[0],ns)
invoke=ns['execute']
ref=tested52('integrated-source')['rows']
worlds=defaultdict(list)
coverage=trial52('coverage')['rows']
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

measure53 base LD LDA <<'CONTEXT'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial53('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d

ns=globals().copy()
exec(block('HISTORY','v41-plan').split('tag=sys.argv[1]')[0],ns)
refs=tested52('integrated-source')['rows']
labels=trial52('coverage')['rows']
for tag in sys.argv[1:]:
    a=sample(tag)
    original=a.Heron.message_evidence
    rows={};totals=defaultdict(Counter)
    def inspect(q,text,obs,direct=False,current=True,delivery=False):
        if q.cart_lines and q.order_question(text):
            snap=dict(ordinal=q.step,calls=q.msg_used,stage=q.gate_stage,required=q.approval_due(),bound=current,
                      end=q.gate_due('end'),confirmed=hasattr(q,'confirming_key'),question=digest(text),receipt=digest(obs),choices={})
            for name,other in [('plain',None),('label',{'label':'No.'}),('coherent',{'value':'Yes, I approve the order.'}),
                    ('single',{'value':'No.'}),('boxed',[{'value':'Please wait.'}]),('deep',{'answer':{'value':'No.'}}),('three',{'reply':{'answer':{'value':'No.'}}}),('four',{'response':{'reply':{'answer':{'value':'No.'}}}}),('equal',[{'reply':'No.'},{'reply':'No.'}]),('both',[{'reply':'No.'},{'reply':'Stop!'}]),('negmap',{'value':'Wait!','response':'No!'}),('opposite',['Wait!','Yes, please.']),('joint',{'value':['Wait.','Stop!'],'reply':{'response':'No.','value':'Nope.'}}),('quoted',{'answer':{'label':'No.'}})]:
                shadow=object.__new__(type(q))
                shadow.__dict__=dict(q.__dict__)
                for field in ('done_log','duty_lines','trace','cart_lines','rows','process','items','step_rows','charges','options'):
                    shadow.__dict__[field]=copy.deepcopy(q.__dict__[field],{id(q):shadow,id(q.env):q.env})
                payload={'reply':'Yes, I approve the order.'}
                if other is not None:payload['answer']=other
                carrier=dict(delivery,observation=payload) if isinstance(delivery,dict) else delivery
                original(shadow,text,payload,direct,current,carrier)
                snap['choices'][name]=dict(consent=bool(shadow.consent and shadow.consent==shadow.order_key()),stopped=bool(shadow.stopped()),
                    scope=bool(getattr(shadow,'approved_scope',None)),contact=shadow.msg_used,step=shadow.step,cart=digest(shadow.cart_lines),words=digest(shadow.last_message))
            saved.append(snap)
        return original(q,text,obs,direct,current,delivery)
    with patch.object(a.Heron,'message_evidence',inspect):
        for c,r,t,g in d.h.panel():
            k=c['task'];saved=[]
            x=ns['execute'](a,c,t)
            assert x==refs[k+'/single']['candidate'],k
            rows[k]=dict(episodes=digest(x),queries=saved)
            for record in saved:
                label=labels[k];z=record['choices']
                counts=dict(n=1,current=bool(record['bound']),end=bool(record['end']),eligible=z['plain']['consent'],
                    label=z['label']['consent'],coherent=z['coherent']['consent'],single=z['single']['consent'],
                    boxed=z['boxed']['consent'],deep=z['deep']['consent'],control=bool(record['confirmed']))
                for bucket in ['all','race/'+str(label['race']),'world/'+label['world'],'width/'+str(label['width']),'result/'+x['verdict']]:
                    totals[bucket].update(counts)
    keep('context-'+tag,dict(rows=rows,stats=totals,pin=a.source_digest))
    print(tag,len(rows),sum(bool(x['queries']) for x in rows.values()),len([k for k in totals if k.startswith('world/')]),totals['all'],flush=True)
CONTEXT
```

## Repeat the retained families and resource checks

```bash
joblist=$(measure53 <<'JOBS'
arm='LD'
files={arm:v.LAB/(arm+'.py')}
pin=trial53('capacity')['arms'][arm]['sha256']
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
pin=trial53('capacity')['arms'][arm]['sha256']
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
prior_arm='UJ'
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
        '9390961a62879ca81cbb642f9dd8a396066434588105fb735a8f41a55148ccae':v.PIN,v.PIN:new['sha256'],'v51':'v52'}.get(r,r)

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
    exec(compile(program,'<v52-replay>','exec'),ns)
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
    expected=trial52('jobs-UJ')[kind]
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
    runme(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v52')").replace("extra='revised_fields","extra='approved_scope verify_receipt exact_aisles rescue_log rejected_variant revised_fields").replace("methods='amend","methods='approval_scope send_allowed check_duties rescue_scoped basket_owners recall_products rescue_room rescue_receipt rescue_plan rescue_restore rescue_checkout rescue_empty grouped_reply same_variant switched_variant amend"))
    assert list(captured)==['final-'+key],captured.keys()
    found=captured['final-'+key]
    if kind=='audit:coverage':
        assert (root/kind/'witness').is_file()
        hits['worker']=1
    if kind=='check:static':
        assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
    else:
        expected=substitute42(trial52('controls-UJ')[kind],arm)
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
run_physical53() {
  local label="$1" job="$2" log="/tmp/oro-f4-v1/v53-plan/$1-$2.log"
  measure53 "$label" "$job" <<<"$loader" > "$log" 2>&1 || { echo "failed $label $job"; tail -8 "$log"; return 1; }
}
export -f measure53 run_physical53
export common loader


label=LD
printf '%s\n' "$joblist" |grep -Ev '^(audit:index|audit:timing|check:limits)$' |xargs -P 3 -n1 bash -c 'run_physical53 "$0" "$1"' "$label"
for label in LD;do for job in audit:index audit:timing check:limits;do run_physical53 "$label" "$job";done;done
(
check_loader=$(printf '%s\n' "$loader" | sed "s@^root=v.LAB/label@root=v.LAB/('timing'+__import__('os').environ['TIMES53'])/label@")
for run in 2 3;do
    export TIMES53=$run
    order="LD"
    if test "$run" -eq 3;then order="LD";fi
    for label in $order;do
        for job in audit:timing check:limits;do
            measure53 "$label" "$job" <<<"$check_loader"
        done
    done
done
)

measure53 <<'COLLECT'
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
        assert r['file']==tag and r['job']==k and r['sha256']==trial53('capacity')['arms'][tag]['sha256']
        if (v.LAB/tag/k/'evidence.json').exists():
            proof[k]=read(tag,k,'evidence')
            assert digest(proof[k])==r['digest']
    keep('jobs-'+tag,rows)
    keep('controls-'+tag,proof)
    print(tag,len(rows),len(proof))

for tag in ('LD',):gather(tag,wanted())
COLLECT
measure53 <<'RESOURCES'
stats={}
for tag in ('LD',):
    tests=[]
    for n in (1,2,3):
        data={}
        for job in ('audit:timing','check:limits'):
            old=trial53('controls-'+tag)[job]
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
for tag in LD LDC;do
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v53-plan/$tag.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-$tag.json"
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
pin='6d98ed538066bb9743c2c4ccb9912d1edb594f073e7ae5b8cf7daa3c5191a38c'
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
        src=Path('/tmp/oro-f4-v1/v53-plan')/(arm+'.py')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==trial
        assert all(f.read_bytes()==(root.parent/'agent_v52.py').read_bytes() for f in working)
        with tempfile.TemporaryDirectory(dir=root/'v53-plan',prefix='current-scan-') as tmp:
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
            (root/'v53-plan/out'/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)
python3 -IB -c "$program" <<'PEERS'
LD df42f29b7e52b1ecef632e656bcb05dfa4eb20d1b2d3e162f8088e46a85ae1cf
LDC 08c2f50327a540b3fe30c964b086f3e98ec4cece07e95e4595782037312ae5e8
done
PEERS
```

## Seal the verified record

```bash
measure53 <<'SEAL'
sys.argv[1:]=['--write']
exec(block('VERIFY','v53-plan'))
data=verify53()
keep('verified',data)
print(data['selected'],data['candidate'],data['panels'])
SEAL
```

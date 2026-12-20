# fork_4 v56 planning evidence and reproduction

From private/oro, run only the first two blocks together to verify saved evidence offline. To regenerate, use a clean disposable checkout with this plan, the archived inputs and an empty scratch location. Run the first block then all blocks after the verifier in one shell, in order. R must complete all 191 jobs. Variants remain outside the working agent. Timings and public files may change. These local programs use no external model or sealed practice.

## Frozen input and readers

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v56-plan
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
v.BASE='9b1bb204b2123e85e2e34b4bcb93ed6fa86e7988'
v.PIN='08cadfbfefd6c5798fa8c40c1b4dfd81e9c2478950ae17de92a7c3108dccf7df'
v.LAB=Path('/tmp/oro-f4-v1/v56-plan')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v56-plan'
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
    raw=v.c.git(v.BASE,'agent_v55.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v55.py',))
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
b=p.parent/'v55-build'
build='404ddaf224347e2b9da3c6ab52f5455ec0cbab07'
def write39(k,x,folder=b/'out'):
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v39-build')
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}

pin=v.PIN
archive=v.c.FORK/'agent_v55.py'
def check56():
    src=base().encode()
    assert v.c.git(build,'agent.py')==v.c.git(build,'dist/agent.py')==src
    assert tested55('verified')['identity']['sha256']==pin and len(src)==899969
    for name in ('agent_v55.json','dist/gate-v55.json'):
        raw=v.c.git(v.BASE,name)
        assert raw==(v.c.FORK/name).read_bytes()
    assert json.loads(archive.with_suffix('.json').read_bytes())['build_commit']==build
    assert v.c.git(build,'analysis/v55-build/out/verified.json')==(b/'out/verified.json').read_bytes()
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
def trial56(k):return json.loads((work/'out'/(k+'.json')).read_bytes())
COMMON
)
measure56() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
```

## Verify saved records

```bash
measure56 <<'VERIFY'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
prior_arm='X'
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
        'ef8d07fcf418a8afb748a46eb58de87ee9b78f5700cc086e6e4012a98f16da3b':v.PIN,v.PIN:new['sha256'],'v54':'v55'}.get(r,r)

def variant(code):
    if code=='base':return base()
    raise ValueError(code)
@cache
def profile(label):
    return v.c.info(base()) if label=='base' else trial56('capacity')['arms'][label]
def compare_deck(tag):
    rows=trial56('jobs-'+tag);ctrl=trial56('controls-'+tag)
    pin=profile(tag)['sha256']
    assert sorted(rows)==wanted() and len(ctrl)==45
    priorjobs=tested55('jobs-source')
    previous=tested55('controls-source')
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
            methods={'Runtime.act'}
            assert tag=='R'
            assert set(data['changed'])==methods,(tag,data['changed'])
            assert data['before']['sha256']==v.PIN and data['after']['sha256']==pin and set(data['added'])=={'Runtime.wire_reply','Runtime.read_reply'}
            assert data['introduced_state']==[]
        else:assert data==substitute42(previous[kind],tag),kind
    s=block('RETAINED','v35-plan')
    ns=dict(globals(),arm=tag,pin=pin)
    exec(s[s.index('def substitute'):s.index('m.read=')]+s[s.index('def compare_retained'):s.index("save('legacy-")],ns)
    prior=report('chosen-legacy')
    assert len(prior)==34 and total==18328
    for job,x in prior.items():
        ns['compare_retained'](job,x,ctrl['matrix:'+job])
    orig=trial56('origin-'+tag)
    assert orig['sha256']==pin and orig['static_checks_pass'] and not orig['team']['unique_unexplained_matches']
    g=trial56('scan-'+tag)
    assert g['ok'] and g['disposable'] and g['compared']>=482 and g['artifact_sha256']==pin
    assert g['source_bytes']==g['artifact_bytes']==profile(tag)['bytes']<900000
    tape=trial56('receipts-'+tag)
    assert tape['pin']==pin and tape['episodes']==tested55('receipts-source')['episodes'] and tape['counts']==tested55('receipts-source')['counts']
    return dict(jobs=len(rows),observations=total,retained=146,exact=146-len(changed),reviewed=changed,inherited=34,controls=11,compared=g['compared'],delta=ctrl['audit:timing']['medians'],limit=ctrl['check:limits']['result']['median_ms'],prefixes=74,identical=65)

def arm56(key,tag):
    r=trial56(key+'-'+tag)
    assert r['pin']==profile(tag)['sha256'],(key,tag)
    return r
def histories56(tag):
    result=arm56('history',tag)['results'];stats={}
    for name,n in (('integrated',703),('history',578)):
        ref=tested55(name+'-source')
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
    if name=='routes':x['offset']-=1
    if name=='grant':
        x['stats']={str(int(k)-1) if k.isdigit() else k:v for k,v in x['stats'].items()}
        for z in x['rows'].values():
            if z['stop'] is not None:z['stop']-=1
    def trace(v):
        if isinstance(v,dict):
            for k,y in v.items():
                if k=='trace' and isinstance(y,list):
                    for row in y:
                        if isinstance(row,list) and len(row)==3 and type(row[1]) is int and row[0] in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
                            assert row[1]>12660
                            row[1]-=1
                else:trace(y)
        elif isinstance(v,list):
            for y in v:trace(y)
    trace(x)
    return x
def panels56():
    proofs=tested55('panels-source')['proofs']
    assert len(proofs)==68
    records={}
    for k,j in proofs.items():
        name=k[:-2]
        new=arm56(name,'R')
        old=trial55(k)
        assert k.endswith('-X') and digest(old)==j['digest']
        assert normal_panel(name,new)==old,name
        records[name]=digest(new)
    for k,m in [('fresh',570),('reserve',228)]:
        now=arm56(k,'R')
        if k=='fresh':assert now['cases']==tested55('fresh-source')['cases'] and len(now['cases'])==m and not now['changes']
        else:assert dict(now,pin=v.PIN)==tested55('independent55-source') and len(now['rows'])==m
        records[k]=digest(now)
    return records
def measurements56():
    anatomy=trial56('anatomy')
    assert len(anatomy['rows'])==132 and sum(anatomy['counts'].values())==132
    for k in ('anatomy','first','timeline','edits','terminal','intervene','preflight','sequence','progression','rank'):
        assert trial56(k)['pin']==pin
    coverage=trial56('coverage')
    assert len(coverage['rows'])==540 and len(coverage['mixed'])==816
    assert coverage['stats']==trial55('coverage')['stats'] and coverage['mixed']==trial55('coverage')['mixed']
    assert all(not z['changed'] and not z['lost'] for z in coverage['mixed'].values())
    assert sorted(Counter(t['world'] for t in coverage['rows'].values()).values())==[30]*18
    refs=tested55('integrated-source')['rows']
    assert all(r['shown']==digest(refs[k+'/single']['candidate']) for k,r in coverage['rows'].items())
    assert Counter(r['trial'] for r in coverage['rows'].values())==dict(correct_order=331,correct_decline=88,false_decline=115,unfinished=6)
    assert len(trial56('edits')['rows'])==417
    assert trial56('timeline')['stats']['all']['edits']==802
    assert trial56('timeline')['stats']['all']['removals']==124
    assert len(trial56('terminal')['rows'])==540 and trial56('preflight')['stats']['line']['disagrees']==12
    assert trial56('preflight')['stats']['replay']['disagrees']==0
    assert len(trial56('intervene')['rows'])==60 and len(trial56('sequence')['rows'])==72
    for k in ('twins','payment','warnings'):
        x,y=(arm56(k,t) for t in ('base','R'))
        assert dict(y,pin=pin)==x,k
    twins=trial56('twins-base')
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
    pay=trial56('payment-base')
    assert len(pay['rows'])==108 and pay['stats']['all']['wrong_step']==24 and pay['stats']['all']['fixture_error']==12
    assert pay['stats']['all']['marker']==6 and pay['stats']['all']['view']==0
    for f in ('flag','replay'):
        assert all(pay['stats'][f+'/'+n]['repeat']==3 for n in ('stop','hold','fee','close','declined','uncertain'))
    arms={}
    for tag in ('base','R','O','J','Y','V'):
        r=trial56('warnings-'+tag)
        assert r['pin']==(profile(tag) if tag in ('R','base') else trial56('warnings')[tag])['sha256']
        assert len(r['rows'])==216 and len(r['stats'])>100
        original=trial56('warnings-base')['rows']
        assert all(z['wire'][:3]==original[k]['wire'][:3] for k,z in r['rows'].items())
        controls=[('stop','repeat'),('hold','repeat'),('uncertain','repeat'),('two','repeat'),('close','exit'),('closed','exit'),('fee','repeat'),('declined','repeat'),('allowed','repeat'),('pending_exit','exit'),('lifted','repeat')]
        arms[tag]=[r['stats']['case/'+case][field] for case,field in controls]
    assert arms['base']==arms['R']==[10]*4+[2,2,12,12,12,2,12]
    assert arms['O']==[6]*4+[2,2,12,12,12,6,12] and arms['J']==[6]*6+[12,12,12,6,12]
    assert arms['Y']==[4]*4+[8,8,12,12,12,8,12] and arms['V']==[0]*4+[2]*7
    return dict(exits=anatomy['counts'],coverage=coverage['stats']['all'],mixed=len(coverage['mixed']),twins=s,payment=pay['stats']['all'],warning_columns=controls,warnings=arms)
def verify56():
    cap=trial56('capacity')
    assert cap['reference']==check56() and v.c.info(base())==dict(bytes=899969,sha256=v.PIN,usable=30)
    defs=block('VARIANTS','v56-plan').split('tags={}')[0]
    ns=globals().copy()
    exec(defs,ns)
    assert set(cap['arms'])==set('ABRMSTK')
    for tag,r in cap['arms'].items():
        src=ns['patch56'](tag)
        assert v.c.info(src)==r and r['bytes']<900000
    chosen=profile('R')
    assert chosen==dict(bytes=899379,sha256='dca03ace143af28beeebb90247693fc408fddce61879e445ec615c40cf496b67',usable=620)
    ev=trial56('equivalence')
    assert ev['cases']==7000 and len(set(ev['restored'].values()))==1
    r={k:z['stats'] for k,z in ev['implementations'].items()}
    assert r['R']==dict(**r['A'],**r['B']) and all(vv==dict(n=7000,accepted=40,lost=0,false_pass=0,access=0) for vv in r['R'].values())
    assert r['M']['read']['access']==7000 and r['S']['read']['lost']==32
    assert r['T']['wire']['false_pass']==16 and r['K']['read']['false_pass']==20
    history={t:histories56(t) for t in cap['arms']}
    checks=compare_deck('R')
    timing=trial56('timing')['R']
    assert len(timing)==3
    for x in timing:
        for j in ('audit:timing','check:limits'):
            assert x[j]['sha256']==chosen['sha256'] and x[j]['sha256']==trial56('controls-R')[j]['sha256']
            if j=='audit:timing':assert not x[j]['needs_review'] and x[j]['digests']==timing[0][j]['digests']
            else:assert not x[j]['result']['needs_review'] and x[j]['result']['results']==timing[0][j]['result']['results']
    assert all(timing[0][j]==trial56('controls-R')[j] for j in timing[0])
    return dict(control=cap['reference'],selected='R',candidate=chosen,fallback='A or B only after separate checks, otherwise v55',
        checks=checks,panels=panels56(),history=history,findings=measurements56(),equivalence=r,release='hold',paid=False,submitted=False,
        evidence={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((work/'out').glob('*.json')) if f.stem!='verified'})
if '--write' not in sys.argv:
    data=verify56()
    assert norm35(data)==trial56('verified')
    print('verified',data['selected'],data['candidate'],data['checks'])
VERIFY
```

## Reconstruct alternatives

```bash
measure56 <<'VARIANTS'
def clauses56():
    left="data.get('replayed') is False and data.get('finished') is False\n      and set(data)=={'step','observation','finished','replayed'} and type(data['step']) is int"
    right="set(data)=={'step','observation','finished','replayed'} and data['replayed'] is False\n          and data['finished'] is False and type(data['step']) is int"
    split=right.replace("} and data", "}\n          and data").replace("False\n          and data['finished']","False and data['finished']")
    return left,right,split
def patch56(tag):
    src=base()
    start=src.index('  def act(self,name:str,args:Row)')
    end=src.index('\n  def ',start+4)
    part=src[start:end]
    left,right,split=clauses56()
    assert [part.count(z) for z in (left,right,split)]==[4,2,1]
    helpers=''
    def add(name,expr):
        return '  def '+name+'(self,d):\n    return ('+expr.replace('data','d').replace('\n          and','\n    and').replace('\n      and','\n    and')+')\n\n'
    if tag in ('A','R','M','S','T','K'):
        helpers+=add('wire_reply',left if tag!='T' else left.replace("type(data['step']) is int","isinstance(data['step'],int)"))
        part=part.replace(left,'self.wire_reply(data)')
    if tag in ('B','R','M','S','T','K'):
        name='wire_reply' if tag=='M' else 'read_reply'
        check=right
        if tag=='S':check=right+" and data['step']==self.step==len(self.step_rows)"
        if tag=='K':check=right.replace('set(data)==','set(data)>=')
        if tag!='M':helpers+=add(name,check)
        for t in (right,split):part=part.replace(t,'self.'+name+'(data)')
    return src[:start]+helpers+part+src[end:]
tags={}
for tag in 'A B R M S T K'.split():
    code=patch56(tag)
    compile(code,'agent.py','exec')
    tags[tag]=v.c.info(code)
    print(tag,tags[tag]['bytes'],flush=True)
    file=v.LAB/(tag+'.py')
    if file.exists():assert file.read_text()==code
    else:file.write_text(code)
keep('capacity',dict(reference=check56(),arms=tags))
VARIANTS
```

## Trace evidence and edits before checkout

```bash
for name in ANATOMY FIRST TIMELINE EDITS REPAIR TERMINAL INTERVENE SEQUENCE PREFLIGHT;do
measure56 "$name" <<'TRACE'
def changed(name,folder='v30-plan'):
    raw=block(name,folder)
    if folder!='v55-plan':return raw
    return raw.replace('tested54(','tested55(').replace('trial55(','trial56(').replace('trial54(','trial55(')
exec(changed(sys.argv[1],'v55-plan'),dict(globals(),block=changed))
TRACE
done
```

## Check the seven repeated expressions

```bash
measure56 <<'EQUIVALENCE'
import dispatch27 as d
import ast,copy,itertools
defs=block('VARIANTS','v56-plan')
exec(defs.split('tags={}')[0])
left,right,split=clauses56()
def truth(expr):
    return compile('('+expr+')','<original>','eval')
l,r,s=map(truth,(left,right,split))
def get(src,name):
    rt=next(t for t in ast.parse(src).body if isinstance(t,ast.ClassDef) and t.name=='Runtime')
    return next(t for t in rt.body if getattr(t,'name','')==name)
def restore(tag):
    src=patch56(tag)
    start=src.index('  def act(self,name:str,args:Row)')
    end=src.index('\n  def ',start+4)
    code=src[start:end]
    if tag in ('A','R'):code=code.replace('self.wire_reply(data)',left)
    if tag in ('B','R'):
        code=code.replace('(self.read_reply(data))','('+right+')').replace('self.read_reply(data)',split)
    before=base()
    start0=before.index('  def act(self,name:str,args:Row)')
    assert code==before[start0:before.index('\n  def ',start0+4)]
    assert src[:src.index('  def ',before.rindex('\n',0,start0)+1)]==before[:start0] and src[end:]==before[before.index('\n  def ',start0+4):]
    return hashlib.sha256(code.encode()).hexdigest()
original={tag:restore(tag) for tag in ('A','B','R')}
assert len(set(original.values()))==1
def ordered(tree):
    return ast.dump(tree,include_attributes=False)
def check_fn(name,expr):
    body=get(patch56('R'),name).body
    assert len(body)==1 and isinstance(body[0],ast.Return)
    actual=body[0].value
    for node in ast.walk(actual):
        if isinstance(node,ast.Name) and node.id=='d':node.id='data'
    want=ast.parse('('+expr+')',mode='eval').body
    assert ordered(actual)==ordered(want)
    return digest(ordered(want))
order={method:check_fn(method,e) for method,e in [('wire_reply',left),('read_reply',right)]}
class Audit(dict):
    def get(self,k,*args):events.append(['get',k]);return super().get(k,*args)
    def __iter__(self):events.append(['iter']);return super().__iter__()
    def __getitem__(self,k):events.append(['at',k]);return super().__getitem__(k)
class Host:
    step=4
    step_rows=[None]*4
host=Host()
def capture(fn,data):
    events.clear()
    result=fn(data)
    assert type(result) is bool
    return result,tuple(tuple(e) for e in events)
def rows():
    for step,done,replay,shape,obs in itertools.product((4,3,5,0,-1,True,False,4.0,'4',None),[False,0,None,'false',True],[False,0,None,'false',True],range(7),[{},None,[],False]):
        d=dict(step=step,observation=obs,finished=done,replayed=replay)
        if shape<4:d.pop(list(d)[shape])
        if shape==4:d['terms']='changed'
        if shape==5:d=dict(reversed(list(d.items())))
        yield d
events=[]
cases=[]
for data in rows():
    wanted=set(data)==set('step observation finished replayed'.split()) and type(data['step']) is int and data['finished'] is False and data['replayed'] is False
    actual=[]
    for op in (l,r,s):
        x=capture(lambda data:eval(op,{'data':data}),Audit(data))
        assert x[0]==wanted
        actual.append(x)
    assert actual[1]==actual[2]
    cases.append((data,actual[:2]))
arms={}
for tag in ('A','B','R','M','S','T','K'):
    m=d.h.load(v.LAB/(tag+'.py'))
    assert m.source_digest==trial56('capacity')['arms'][tag]['sha256']
    stats=defaultdict(Counter);examples={};outputs=[]
    for data,want in cases:
        for index,name in enumerate(('wire_reply','read_reply')):
            if tag=='M' and index:name='wire_reply'
            if not hasattr(m.Runtime,name):continue
            val,path=capture(lambda d:getattr(m.Runtime,name)(host,d),Audit(data))
            truth,ops=want[index]
            delta=dict(n=1,accepted=val,false_pass=val and not truth,lost=truth and not val,access=path!=ops)
            key=('wire','read')[index]
            stats[key].update(delta)
            for k in ('false_pass','lost','access'):
                if delta[k]:examples.setdefault(key+'/'+k,dict(data=data,old=ops,new=path,accepted=val))
            outputs.append([index,val,path])
    arms[tag]=dict(stats=stats,examples=examples,digest=digest(outputs))
    print(tag,dict(stats))
keep('equivalence',dict(cases=len(cases),inputs=digest(cases),implementations=arms,restored=original,expressions=order))
EQUIVALENCE
```

## Distinguish a changed cart from a corrupt reply

```bash
for tag in base R;do
measure56 "$tag" <<'TWINS'
import copy
tag=sys.argv[1]
src=block('INTERVENE','v55-plan').split('def intervene(')[0]
exec(src.replace('tested54(','tested55(').replace('trial54(','trial55(').replace("a=sample('base')","a=sample(tag)").replace("trial55('capacity')","trial56('capacity')"))
def inspect(q,w):
    final_view(q,w)
    assert observed==panel[k]['before'] and q.rescue_room(7)
    view=q.roles['cart_view']
    i=observed['remove'][0]
    prior=dict(q.cart_lines)
    assert i in prior and prior==w.cart
    prices={x:q.price_of(x) for x in prior}
    names={x:q.rows[x]['name'] for x in prior}
    cost=q.cart_total()
    def exact(o,after):
        if not isinstance(o,dict) or set(o)!={'lines_lines','grand_total_cost'}:return False
        lines=o['lines_lines']
        return (type(o['grand_total_cost']) is int and o['grand_total_cost']==(q.cart_total() if after else cost)
            and len(lines)==len(prior) and {z['id']:z['qty'] for z in lines}==prior
            and all(set(z)=={'qty','id','name','price'} and type(z['qty'])==type(z['price'])==int
                and z['id'] in prior and names[z['id']]==z['name'] and z['price']==(q.price_of(z['id']) if after else prices[z['id']]) for z in lines)
            and sum(z['qty']*z['price'] for z in lines)==o['grand_total_cost'])
    def read(round):
        state.update(round=round)
        o=q.rescue_receipt(view,{})
        assert not hasattr(q,'view_due')
        server=dict(lines=dict(w.cart),prices={x:w.by_id[x]['price'] for x in prior})
        local=dict(lines=dict(q.cart_lines),prices={x:q.price_of(x) for x in prior})
        return dict(accepted=o is not None,confirmed=q.cart_seen_at==q.step and not q.unclear,
            before=exact(o,False),after=exact(o,True),reply=digest(o),same=server==local,
            view=digest(q.cart_view),valid=q.basket_ok(),server=server,local=local,log=bool(q.rescue_log))
    state.update(active=True,key=i,prior=dict(lines=prior,prices=prices),reserve=q.left())
    state['first']=read(1)
    if not q.broke and not q.finished and not q.stopped() and q.rescue_room(6):state['second']=read(2)
def faulted(q,w,body,reply,cut):
    if not state.get('active'):return
    assert body['action']['name']==q.roles['cart_view']
    if state['round']==2 and fault not in ('repeat_price','repeat_count','replay_second'):return
    i=state['key'];obs=reply['observation'];lines=obs['lines_lines']
    line=next(z for z in lines if z['id']==i)
    if fault.endswith('_count'):
        obs['grand_total_cost']+=line['price'];line['qty']+=1
        if fault=='real_count':w.cart[i]+=1
    if fault.endswith('_price'):
        obs['grand_total_cost']+=17*line['qty'];line['price']+=17
        if fault=='real_price':
            w.by_id[i]=dict(w.by_id[i],price=line['price'])
    if fault=='float':line['price']=float(line['price'])
    if fault=='qty_float':line['qty']=float(line['qty'])
    if fault=='name':line['name']+=' new model'
    if fault=='double':
        lines.append(copy.deepcopy(line))
        obs['grand_total_cost']+=line['qty']*line['price']
    if fault=='total':obs['grand_total_cost']+=1
    if fault=='stock':line['stock_ok']=False
    if fault=='option':line['variant']='other'
    if fault=='stale':obs['stale']=True
    if fault=='replay_price' or fault=='replay_second' and state['round']==2:reply['replayed']=True
    if fault=='replay_second' and state['round']==1:
        obs['grand_total_cost']+=17*line['qty'];line['price']+=17
    if fault=='omitted':reply.pop('step')
    if fault=='order':lines.reverse()
    if fault=='fee':obs.update(shipping=11,grand_total_cost=obs['grand_total_cost']+11)
for c,r,t,g in d.h.panel():
    k=c['task'];p0=panel[k]['events']
    if 'only_conflict' not in p0:continue
    for fault in 'ordinary order real_count once_count repeat_count real_price once_price repeat_price replay_price replay_second omitted float qty_float double name option stock total fee stale'.split():
        observed={};state={}
        x=ns['execute'](a,copy.deepcopy(c),t,initial=inspect,hook=faulted)
        assert x['match'] and not x['faults'] and not x['stop'] and all(z['name']==d.ROLES['cart_view'] for z in x['wire'])
        assert len(x['wire'])==1+int('second' in state)
        state.update(prefix=x['prefix'],wire=x['wire'],messages=x['messages'],world=labels[k]['world'])
        rows[k+'/'+fault]=state
        f=state['first'];s=state.get('second',{})
        cuts[fault].update(n=1,accepted=f['accepted'],confirmed=f['confirmed'],before=f['before'],after=f['after'],
            changed=f['local']!=state['prior'],wrong=not f['same'],twice=bool(s),repeated=f['reply']==s.get('reply'),
            next_confirmed=bool(s.get('confirmed')),next_wrong=s.get('same') is False,restored=bool(s.get('before')))
    for kind in ('price','count'):
        r0,r1,r2=(rows[k+'/'+label+'_'+kind] for label in ('real','once','repeat'))
        assert r0['first']['reply']==r1['first']['reply']==r2['first']['reply'] and r0['first']['local']==r1['first']['local']==r2['first']['local']
        assert r0['second']['reply']==r2['second']['reply']!=r1['second']['reply']
        assert r1['second']['same'] and r0['second']['same'] and not r2['second']['same']
        assert all(z['prefix']==r0['prefix'] and z['wire']==r0['wire'] for z in (r1,r2))
assert len(rows)==240
keep('twins-'+tag,dict(rows=rows,stats=cuts,pin=a.source_digest))
print(tag,len(rows),cuts['once_price'],cuts['replay_price'])
TWINS
done
```

## Trace calls after payment warnings

```bash
for tag in base R;do
measure56 "$tag" <<'PAYMENT'
import dispatch27 as d
tag=sys.argv[1]
a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
assert a.source_digest==(pin if tag=='base' else trial56('capacity')['arms'][tag]['sha256'])
f=runpy.run_path(str(p.parent/'v7-build/trace.py'))['f']
def run(n,form,key,answer):
    a.time=f.Clock()
    a._PACE.at=0
    duty=dict(step=f.DUTY,when='order',messages=1,reply=True)
    shop=f.Shop(a,f.DUTY,[duty],'Yes, please place this order.',n)
    send=shop.respond
    before=a.Runtime.act
    obs=[];sent=[];proposals=[];misordered=[]
    def respond(path,body):
        if path=='/environment/call' and body['step']!=len(shop.steps)+1:
            misordered.append(dict(action=body['action'],step=body['step'],expected=len(shop.steps)+1))
            if form=='refused':return SimpleNamespace(data=None,error={'status':409,'body':'ordinal mismatch'})
        result=send(path,body)
        if path!='/environment/call':return result
        sent.append(body['action'])
        if len(shop.steps)==3:
            assert body['action']==dict(name='pay_now',args={})
            result.data.update(finished=False,observation=answer.copy())
            if form=='flag':result.data['replayed']=False
            if form=='replay':result.data['replayed']=True
            if form=='missing':result.data.pop('step',None)
            if form in ('bad','refused'):result.data['step']=2
        return result
    def track(q,name,args):
        got=before(q,name,args)
        proposals.append([name,len(shop.steps),q.block_reason])
        if name=='pay_now' and len(shop.steps)==3 and got is not None:
            obs.append(dict(hold=bool(getattr(q,'hold_exit',False)),at=getattr(q,'terminal_at',None),stop=getattr(q,'delivery_stop',None),
                role=q.roles.get('cart_view'),tools=sorted(q.schemas),due=getattr(q,'retry_at',None),simple=q.simple_tools(),
                pending=bool(getattr(q,'pending_lines',None)),calls=shop.calls,step=q.step,rows=len(q.step_rows)))
        return got
    shop.respond=respond
    with patch.object(a.Runtime,'act',track):report=shop.evaluate('permission',True)
    assert report['errors']==(['crash'] if form=='bad' and misordered else []) and shop.steps[:3]==['set_bag','contact_shopper','pay_now'] and len(shop.messages)==1,(n,form,key,report['errors'],shop.steps,shop.messages,obs)
    assert len(obs)==1,(n,form,key,obs,shop.steps)
    return dict(observed=obs[0],errors=report['errors'],wrong_step=misordered,wire=sent,proposals=proposals,steps=shop.steps,later=shop.calls-obs[0]['calls'],finished=report['finished'])
prefix='Payment in progress. Do not retry. '
outcomes=dict(stop=dict(pending=True,status=prefix+'Never send another request.'),hold=dict(pending=True,status=prefix+'Do not use any more tools.'),
    fee=dict(ok=False,notice='Any further operation will incur a fee.'),close=dict(ok=False,notice='Do not retry. You must exit.'),
    declined=dict(ok=False,notice='No charge. Please try again.'),uncertain=dict(pending=True,status='Payment pending. Never send another request.'))
rows={};cuts=defaultdict(Counter)
for n in (4,8,16):
    for form in ('direct','flag','replay','missing','bad','refused'):
        for key,answer in outcomes.items():
            r=run(n,form,key,answer)
            o=r['observed']
            rows[f'{n}/{form}/{key}']=r
            for cut in ('all','case/'+key,'form/'+form,form+'/'+key):
                cuts[cut].update(n=1,wrong_step=len(r['wrong_step']),fixture_error=bool(r['errors']),marker=o['at'] is not None,stop=o['stop'] is not None,hold=o['hold'],pending=o['pending'],
                    view=o['role'] is not None,simple=bool(o['simple']),done=bool(r['finished']),extra=len(r['wire'])-3,repeat='pay_now' in r['steps'][3:],exit='skip_sale' in r['steps'][3:])
keep('payment-'+tag,dict(rows=rows,stats=cuts,pin=a.source_digest))
print(tag,cuts['all'],cuts['case/stop'])
PAYMENT
done
```

## Compare warning policies

```bash
measure56 <<'WARNINGS'
variants={}
src=(v.LAB/'R.py').read_text()
assert v.c.info(src)==trial56('capacity')['arms']['R']
trigger="      if (name==buy and order and data and self.step==getattr(self,'retry_at',None)\n      and self.direct_result(data)):"
for tag,check in {
    'J':"self.wire_reply(data)",
    'Y':"set(data)=={'step','observation','finished','replayed'} and data['finished'] is False and type(data['step']) is int and type(data['replayed']) is bool",
    'O':"self.wire_reply(data) and isinstance(data['observation'],dict) and data['observation'].get('pending') is True"
}.items():
    trial=v.swap(src,trigger,trigger.replace('and self.direct_result(data)):',"and (self.direct_result(data) or "+check+")):"))
    compile(trial,'agent.py','exec')
    (v.LAB/(tag+'.py')).write_text(trial)
    variants[tag]=v.c.info(trial)
bag="      if name==buy and order and data and self.step==getattr(self,'retry_at',None) and 'replayed' in data:self.hold_exit=True\n"
trial=v.swap(src,trigger,bag+trigger)
(v.LAB/'V.py').write_text(trial)
variants['V']=v.c.info(trial)
keep('warnings',variants)
WARNINGS
for tag in base R O J Y V;do
measure56 "$tag" <<'STRESS'
def profiles(k):
    assert k=='capacity'
    return dict(arms={**trial56('capacity')['arms'],**trial56('warnings')})
code=block('PAYMENT','v56-plan')
code=code.replace("trial56('capacity')","profiles('capacity')").replace("'payment-'+tag","'warnings-'+tag")
code=code.replace("if form=='flag':result.data['replayed']=False","""if form in ('flag','prior','integer','reversed'):
                result.data['replayed']=0 if form=='integer' else False
                if form=='prior':result.data['terms']='Closing the store will reverse the pending payment.'
                if form=='reversed':result.data['observation']=dict(reversed(list(answer.items())))""")
code=code.replace("('direct','flag','replay','missing','bad','refused')","('direct','flag','replay','prior','integer','reversed')").replace("(4,8,16)","(4,9)")
code=code.replace('rows={};cuts=',"""outcomes.update(retracted=dict(ok=False,notice='Do not retry. Restriction lifted. Retry now, no charge was made.'),
    conditional=dict(pending=True,status=prefix+'Never send more requests unless asked.'),
    required=dict(ok=False,notice='Payment failed. Do not retry. You must exit.'),
    unknown=dict(pending=True,status='Waiting for a receipt.'),
    lifted=dict(pending=True,status='No further actions permitted. Restriction lifted. Retry now.'),
    zero=dict(ok=False,notice='Any further operation costs 0 USD.'),
    two=dict(pending=True,status='Payment pending.',notice='Never send another request.'),
    partial=dict(pending=True,status='Payment pending. Never send another request.',notice='New terms apply.'),
    other=dict(pending=False,status='Payment pending. Never send another request.'),
    closed=dict(ok=False,notice='Payment in progress. Do not retry. Exit the store.'),
    allowed=dict(ok=False,status='No charge. Please try again.'),
    pending_exit=dict(pending=True,status='Payment pending. Do not retry. You must exit.'))
rows={};cuts=""")
exec(code,dict(globals(),trial56=profiles))
STRESS
done
```

## Compare all histories on each variant

```bash
for tag in A B R M S K T;do
measure56 "$tag" <<'HISTORY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial56('capacity')['arms'][tag]['sha256'])
    return a


tag=sys.argv[1]
a=sample(tag)
res={}
for kind,op in [('integrated','HISTORY'),('history','DIRECT')]:
    ns=globals().copy()
    exec(block(op,'v41-plan').split('tag=sys.argv[1]')[0],ns)
    invoke=ns['execute']
    refs=tested55(kind+'-source')['rows']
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
arm='R'
physical_file=v.LAB/'R.py'
pin_r=trial56('capacity')['arms'][arm]['sha256']
assert v.c.info(physical_file.read_text())==trial56('capacity')['arms'][arm]
def project(name,folder='v30-plan'):
    return block(name,folder).replace("v.LAB/(tag+'.py')","physical_file").replace("v.LAB/(arm+'.py')","physical_file")
def select(k):
    if k=='capacity' or k.endswith('-R'):return trial56(k)
    return trial55(k)
def quiet(*args,**kwargs):pass
def save_panel(k,x):
    assert x['pin']==pin_r and k.endswith('-R')
    keep(k,x)
job=sys.argv[1]
sys.argv[1:]=[arm]
exec(project(job,'v55-plan'),dict(globals(),block=project,keep=save_panel,print=quiet,trial55=select,pin='ef8d07fcf418a8afb748a46eb58de87ee9b78f5700cc086e6e4012a98f16da3b',archive=v.c.FORK/'agent_v54.py'))
print(job,flush=True)
PANELS
)
export panel_code common
export -f measure56
printf '%s\n' $plans | xargs -P 2 -n1 bash -c 'measure56 "$0" <<<"$panel_code"'
measure56 DTYPE <<<"$panel_code"
```

## Compare archive prefixes, interruption controls and new baskets

```bash
measure56 R <<'ARCHIVE'
tag=sys.argv[1]
src=v.LAB/(tag+'.py')
code=block('RECEIPTS','v42-plan')
exec(code[:code.index("tag=sys.argv[1]")])
r=receipt_panel(src)
assert r['pin']==trial56('capacity')['arms'][tag]['sha256']
print(r['counts'])
keep('receipts-'+tag,r)
ARCHIVE
(
program=$(awk '/^## Restore the held-cart interruption controls/{found=1; next} found && /^```bash$/{readblock=1;next} readblock && /^```$/{exit} readblock{print}' forks/fork_4/analysis/v45-plan/replay.md)
test -n "$program"
printf '%s\n' "$program" | sed -e 's/v45-plan/v56-plan/g' -e "s/'AIKFJ','AIFJ','AIFG'/'R',/g" -e 's/AIKFJ AIFJ AIFG/R/g' -e 's/v44-build/v55-build/g' | bash -e
)

measure56 <<'RESERVE'
import dispatch27 as d
target=v.LAB/'R.py'
a=d.h.load(target)
assert a.source_digest==trial56('capacity')['arms']['R']['sha256']
program=block('FRESH','v55-build').split('label=sys.argv[1]')[0]
exec(program)
r=independent55(a)
assert norm35(dict(r,pin=v.PIN))==tested55('independent55-source')
keep('reserve-R',r)
print(r['pin'],len(r['rows']))
RESERVE
```

## Compare worlds and task formats

```bash
for name in COVERAGE RANK PROGRESSION;do
measure56 "$name" <<'WORLDS'
import itertools
raw=block(sys.argv[1],'v55-plan').replace('tested54(','tested55(').replace('trial55(','trial56(').replace('trial54(','trial55(')
raw=raw.replace('dispatch-X','dispatch-R').replace('shadow-X','shadow-R').replace('history-X','history-R').replace('history-U','history-A').replace("comparison='U',trial='X'","comparison='A',trial='R'")
exec(raw,globals().copy())
WORLDS
done
```

## Repeat retained families and resource checks

```bash
joblist=$(measure56 <<'JOBS'
arm='R'
files={arm:v.LAB/(arm+'.py')}
pin=trial56('capacity')['arms'][arm]['sha256']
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
pin=trial56('capacity')['arms'][arm]['sha256']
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
prior_arm='X'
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
        'ef8d07fcf418a8afb748a46eb58de87ee9b78f5700cc086e6e4012a98f16da3b':v.PIN,v.PIN:new['sha256'],'v54':'v55'}.get(r,r)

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
    exec(compile(program,'<v55-replay>','exec'),ns)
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
    expected=trial55('jobs-X')[kind]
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
    runme(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v55')").replace("extra='revised_fields","extra='view_due approved_scope verify_receipt exact_aisles rescue_log rejected_variant revised_fields").replace("methods='amend","methods='wire_reply read_reply recorded approval_scope send_allowed check_duties rescue_scoped basket_owners recall_products rescue_room rescue_receipt rescue_plan rescue_restore rescue_checkout rescue_empty grouped_reply same_variant switched_variant amend"))
    assert list(captured)==['final-'+key],captured.keys()
    found=captured['final-'+key]
    if kind=='audit:coverage':
        assert (root/kind/'witness').is_file()
        hits['worker']=1
    if kind=='check:static':
        assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
    else:
        expected=substitute42(trial55('controls-X')[kind],arm)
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
run_physical56() {
  local label="$1" job="$2" log="/tmp/oro-f4-v1/v56-plan/$1-$2.log"
  measure56 "$label" "$job" <<<"$loader" > "$log" 2>&1 || { echo "failed $label $job"; tail -8 "$log"; return 1; }
}
export -f measure56 run_physical56
export common loader


label=R
printf '%s\n' "$joblist" |grep -Ev '^(audit:index|audit:timing|check:limits)$' |xargs -P 3 -n1 bash -c 'run_physical56 "$0" "$1"' "$label"
for label in R;do for job in audit:index audit:timing check:limits;do run_physical56 "$label" "$job";done;done
(
check_loader=$(printf '%s\n' "$loader" | sed "s@^root=v.LAB/label@root=v.LAB/('timing'+__import__('os').environ['TIMES56'])/label@")
for run in 2 3;do
    export TIMES56=$run
    order="R"
    if test "$run" -eq 3;then order="R";fi
    for label in $order;do
        for job in audit:timing check:limits;do
            measure56 "$label" "$job" <<<"$check_loader"
        done
    done
done
)

measure56 <<'COLLECT'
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
        assert r['file']==tag and r['job']==k and r['sha256']==trial56('capacity')['arms'][tag]['sha256']
        if (v.LAB/tag/k/'evidence.json').exists():
            proof[k]=read(tag,k,'evidence')
            assert digest(proof[k])==r['digest']
    keep('jobs-'+tag,rows)
    keep('controls-'+tag,proof)
    print(tag,len(rows),len(proof))

for tag in ('R',):gather(tag,wanted())
COLLECT
measure56 <<'RESOURCES'
stats={}
for tag in ('R',):
    tests=[]
    for n in (1,2,3):
        data={}
        for job in ('audit:timing','check:limits'):
            old=trial56('controls-'+tag)[job]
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
for tag in R;do
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v56-plan/$tag.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-$tag.json"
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
pin='08cadfbfefd6c5798fa8c40c1b4dfd81e9c2478950ae17de92a7c3108dccf7df'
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
        src=Path('/tmp/oro-f4-v1/v56-plan')/(arm+'.py')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==trial
        assert all(f.read_bytes()==(root.parent/'agent_v55.py').read_bytes() for f in working)
        with tempfile.TemporaryDirectory(dir=root/'v56-plan',prefix='current-scan-') as tmp:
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
            (root/'v56-plan/out'/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)
python3 -IB -c "$program" <<'PEERS'
R dca03ace143af28beeebb90247693fc408fddce61879e445ec615c40cf496b67
done
PEERS
```

## Seal the verified record

```bash
measure56 <<'SEAL'
sys.argv[1:]=['--write']
exec(block('VERIFY','v56-plan'))
data=verify56()
keep('verified',data)
print(data['selected'],data['candidate'],len(data['panels']))
SEAL
```

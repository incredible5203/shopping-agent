# fork_4 v41 disposable planning trials

From private/oro at the recorded v40 snapshot with this study, run the first two blocks together to verify stored receipts. For regeneration run the first and third blocks, then all later blocks in order in a separate checkout with a clean temporary directory, public fixtures and the local historical inputs. No network or new model calls. The final block checks the regenerated measurements and writes the new manifest. Temporary sources stay outside the repository. Timing and the current set of peers can change.
## Frozen paths and evidence readers

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v41-plan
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
v.BASE='4b26fa7dad02c17b4a544678d795055b2111b7b7'
v.PIN='3a45c5372969d839c2e99d72e7bcb1b667b8d5f5ba303e525c3a49fe45ece284'
v.LAB=Path('/tmp/oro-f4-v1/v41-plan')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v41-plan'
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
    raw=v.c.git(v.BASE,'agent_v40.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v40.py',))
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
b=p.parent/'v40-build'
build='e7894d1d443a47de9688f6727ed9ed78e0d1777c'
def write39(k,x,folder=b/'out'):
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v39-build')
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}

pin=v.PIN
archive=v.c.FORK/'agent_v40.py'
def check41():
    src=base().encode()
    assert v.c.git(build,'agent.py')==v.c.git(build,'dist/agent.py')==src
    assert tested40('verified')['identity']['sha256']==pin and len(src)==899912
    for name in ('agent_v40.json','dist/gate-v40.json'):
        raw=v.c.git(v.BASE,name)
        assert raw==(v.c.FORK/name).read_bytes()
    assert json.loads(archive.with_suffix('.json').read_bytes())['build_commit']==build
    assert v.c.git(build,'analysis/v40-build/out/verified.json')==(b/'out/verified.json').read_bytes()
    return dict(sha256=pin,freeze=v.BASE,build=build,bytes=len(src))
def trial(k):return out(k,'v40-plan')

def tested40(k):return out(k,'v40-build')
def trial41(k):return json.loads((work/'out'/(k+'.json')).read_bytes())
COMMON
)
measure41() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
```

## Validate the saved records

```bash
measure41 <<'VERIFY'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
prior_arm='KGFOVXJ'
profile=cache(profile)
def substitute41(r,tag):
    new=profile(tag)
    if type(r)==list:return [substitute41(x,tag) for x in r]
    if type(r)==dict:
        data={substitute41(k,tag):substitute41(z,tag) for k,z in r.items()}
        for k in ('bytes','usable'):
            if k in data and data.get('sha256') in (v.PIN,new['sha256']):
                data[k]=(new if data['sha256']==new['sha256'] else profile('base'))[k]
        return data
    return {prior_arm:tag,prior_arm+'-single':tag+'-single',prior_arm+'-group':tag+'-group',
        'caf102e2318400447e2ad639bc2d4d7db6da4cf34aaa4b3468bbb563a496313c':v.PIN,v.PIN:new['sha256'],'v39':'v40'}.get(r,r)

def variant(code):
    if code=='base':return base()
    raise ValueError(code)
@cache
def profile(label):
    return v.c.info(base()) if label=='base' else trial41('capacity')['arms'][label]
def compare_deck(tag):
    rows=trial41('jobs-'+tag);ctrl=trial41('controls-'+tag)
    pin=profile(tag)['sha256']
    assert sorted(rows)==wanted() and len(ctrl)==45
    previous=tested40('controls-source')
    total=0
    for kind,x in rows.items():
        assert x['job']==kind and x['file']==tag and x['sha256']==pin and any(x['hits'].values())
        if kind not in ctrl:
            old=given('retained')[kind.replace(':','-')]
            assert (x['rows'],x['digest'])==(old['n'],old['digest'])
            total+=x['rows']
            continue
        data=ctrl[kind]
        assert x['digest']==digest(data)
        if kind.startswith('matrix:'):
            assert data['sha256']==pin
        elif kind=='check:static':assert data['sha256']==pin and data['static_checks_pass'] and not data['team']['unique_unexplained_matches']
        elif kind in ('audit:timing','check:limits'):
            row=data if kind=='audit:timing' else data['result']
            exp=substitute41(previous[kind],tag)
            assert data['sha256']==pin and not row['needs_review'] and (row['digests']==exp['digests'] if kind=='audit:timing' else row['results']==exp['result']['results'])
        elif kind=='audit:index':
            methods={'Ending.recall_products','Ending.rescue_scoped','Ending.rescue_plan','Ending.rescue_checkout','Runtime.act'}
            assert set(data['changed'])==methods,(tag,data['changed'])
            assert data['before']['sha256']==v.PIN and data['after']['sha256']==pin and data['added']==[]
            assert data['introduced_state']==[]
        else:assert data==substitute41(previous[kind],tag),kind
    s=block('RETAINED','v35-plan')
    ns=dict(globals(),arm=tag,pin=pin)
    exec(s[s.index('def substitute'):s.index('m.read=')]+s[s.index('def compare_retained'):s.index("save('legacy-")],ns)
    prior=report('chosen-legacy')
    assert len(prior)==34 and total==18328
    for job,x in prior.items():
        ns['compare_retained'](job,x,ctrl['matrix:'+job])
    orig=trial41('origin-'+tag)
    assert orig['sha256']==pin and orig['static_checks_pass'] and not orig['team']['unique_unexplained_matches']
    g=trial41('scan-'+tag)
    assert g['ok'] and g['disposable'] and g['compared']>=457 and g['artifact_sha256']==pin
    assert g['source_bytes']==g['artifact_bytes']==profile(tag)['bytes']<900000
    tape=trial41('receipts-'+tag)
    assert tape['pin']==pin and tape['episodes']==tested40('receipts-source')['episodes'] and tape['counts']==tested40('receipts-source')['counts']
    return dict(jobs=len(rows),observations=total,retained=146,inherited=34,controls=11,compared=g['compared'],delta=ctrl['audit:timing']['medians'],limit=ctrl['check:limits']['result']['median_ms'],prefixes=74,identical=65)

def verify_study():
    identity=check41()
    selected='KLHSV'
    ref=trial41('capacity')
    assert ref['reference']==identity
    arms=ref['arms']
    assert arms[selected]['sha256']=='c5e4652feb69a7b55fb4fada896be8bf7b153e6bb9f2ab02360ddf039dc3671a' and arms[selected]['bytes']==899952
    history=trial41('history-base')['rows']
    assert len(history)==703
    recorded=tested40('integrated-source')['rows']
    for k,data in recorded.items():
        assert history[k]['before']==history[k]['after']==digest(data['candidate'])
    for k,data in history.items():
        if k not in recorded:assert k.endswith('/group') and digest(data['result'])==data['before']==data['after']
    for name in ('base','K','KH','KL','KLH','KLHV','KLHS',selected):
        data=trial41('history-'+name)
        short=name in ('KLHV','KLHS')
        assert len(data['rows'])==(250 if short else 703)
        assert data['pin']==(pin if name=='base' else arms[name]['sha256'])
        for mode in ('single','group'):
            stats=data['stats'][mode+'/all/all']
            assert stats['n']==(125 if short else 540 if mode=='single' else 163)
            assert stats['fault']==stats['lost']==stats['unsafe']==0
            assert stats['diff']==stats['gain']==(9 if 'LH' in name else 0)
            assert (stats['steps'],stats['contacts'])==((22,4) if 'LH' in name else (0,0))
        for k,r in data['rows'].items():
            assert history[k]['before']==r['before']
            if 'LH' in name:assert r==trial_best[k]
            if r['before']!=r['after']:
                y=r['result']
                assert digest(y)==r['after'] and y['match'] and y['verdict']=='correct_order' and not y['faults']
                assert y['wire'][-1]==dict(name='submit_purchase',args={}) and not any(op['name']=='put_quantity' for op in y['wire'])
    coverage=trial41('coverage')
    assert coverage['reference']==identity and len(coverage['rows'])==540 and sum(coverage['mix'].values())==816
    assert Counter(r['before'] for r in coverage['rows'].values())==dict(correct_order=320,correct_decline=88,false_decline=126,unfinished=6)
    assert Counter(r['after'] for r in coverage['rows'].values())==dict(correct_order=329,correct_decline=88,false_decline=117,unfinished=6)
    for k,x in coverage['rows'].items():
        r=trial_best[k+'/single']
        assert x['gain']==(r['before']!=r['after'])
        if x['gain']:assert x['contacts']==int(x['approval_required']) and x['extra']<=5
    triage=trial41('triage')
    assert triage['pin']==arms['KLH']['sha256'] and len(triage['rows'])==29
    assert Counter(x['line'] for x in triage['rows'].values())=={12691:16,12707:2,12744:2,12796:9}
    for k,x in triage['rows'].items():
        assert (x['outcome']=='correct_order')==coverage['rows'][k]['gain']
        if x['line']==12691:assert not x['contacts'] and x['due']
        if x['line']==12744:assert any(a['verb_type']=='discard' for a,_ in x['edits'])
        if x['line']==12707:assert any('I approve this basket' in str(a) for a in x['answers'])
    res=trial41('residual')
    assert res['pin']==pin and len(res['rows'])==23 and res['stats']=={'prefix/prefix':6,'empty/term':6,'empty/plan':1,'unknown/term':6,'unknown/field':4}
    assert res['returns']=={'prefix/None':6,'empty/12676':6,'empty/12748':1,'unknown/None':10}
    for k,x in res['rows'].items():
        assert x['actual']==history[k+'/single']['before']
    direct=trial41('direct-KLHSV')
    assert direct['pin']==arms[selected]['sha256'] and len(direct['rows'])==578
    d=direct['stats']['single/all/all']
    assert d['gain']==d['diff']==8 and d['steps']==21 and d['contacts']==4 and not d['lost'] and not d['fault']
    reference=tested40('history-source')['rows']
    for k,r in direct['rows'].items():
        assert r['before']==digest(reference[k]['candidate'])
        if r['after']!=r['before']:
            assert r['result']['verdict']=='correct_order' and r['after']==digest(r['result'])
    delta=[k for k,r in direct['rows'].items() if r['after']!=trial_best[k]['after']]
    assert len(delta)==1
    bindings=trial41('binding')
    assert len(bindings['rows'])==58 and bindings['pin']==arms[selected]['sha256']
    count=bindings['stats']['read/12691']
    assert count==dict(n=16,due=16,gate=15,grant=9,store=9,after=9,bound=1)
    contacts=trial41('contacts')
    assert contacts['pin']==pin and len(contacts['rows'])==41
    seen=contacts['stats']
    assert seen['contact']['n']==16 and seen['contact']['requests']==48 and seen['contact']['neutral']==31 and seen['contact']['two']==15
    assert seen['unknown-term']['cleared']==seen['unknown-term']['unknown']==2 and seen['empty-term']['cleared']==0
    assert [r['reason'] for r in res['rows'].values()].count('term')==12
    key=delta[0]
    raw=bindings['rows'][key+'/direct']['delta']
    obs=bindings['rows'][key+'/read']['delta']
    assert len(raw)==len(obs)==1
    z=next(iter(raw.values()))
    assert z['price_type']=='float' and z['source_price_type']=='int' and z['normalized']==['facts'] and not z['raw']
    assert next(iter(obs.values()))['normalized']==[]
    q=trial41('outbound')
    assert q['pin']==pin and len(q['rows'])==135
    for kind,u in q['stats'].items():
        assert u['n']==9 and u['sent']==(0 if kind in ('typed_wrong','typed_double','literal_wrong') else 9)
        assert u['bound']==(1 if kind=='previous' else 9 if kind in ('explicit','wrong_quote','literal','double','typed_exact') else 0)
    assert q['stats']['literal']['notified']==9 and q['stats']['explicit']['notified']==0
    assert all(not any(t['name']=='submit_purchase' for t in x['outbound']) for x in q['rows'].values())
    prior=trial41('housed-base')['rows']
    bench={};cost=defaultdict(Counter)
    for name in ('base',*arms):
        data=trial41('housed-'+name)
        assert data['pin']==(pin if name=='base' else arms[name]['sha256']) and set(data['rows'])==set(prior) and len(prior)==252
        s=data['stats']
        bench[name]={key:sum(x[key] for x in s.values()) for key in ('n','sent','passed','faults','open','lost','edits','altered')}
        if name in ('K','KL','KH','KS'):assert data['rows']==prior
        if name in ('KLH','KLHV'):assert s['during']['altered']==s['during']['edits']==6
        if name in ('KLH','KLHS'):assert s['old_extra']['sent']==6
        if name=='KLHD':assert bench[name]['lost']==80
        if name=='KLHA':assert bench[name]['altered']==99
        if name!=selected:continue
        assert bench[name]==dict(n=252,sent=51,passed=45,faults=0,open=24,lost=0,edits=0,altered=0)
        for k,row in data['rows'].items():
            n,ask,scenario=k.split('/')
            y=row['y'];x=prior[k]['y']
            assert x['prefix']==y['prefix'] and x['cart']==y['cart'] and x['match']==y['match']
            if x['verdict']=='correct_decline':assert x==y
            issued=[op for op in y['wire'] if op['name'] in ('submit_purchase','결제')]
            eligible=scenario in ('clean','full','partial','translated','group','reverse','old_flip','last_slot')
            assert len(issued)==int(eligible or scenario=='pending') and eligible==(y['verdict']=='correct_order')
            if issued:assert issued==[y['wire'][-1]] and (ask=='0' or y['approved'])
            if scenario=='pending':assert row['events']==['pending'] and not y['stop']
            if scenario=='during':assert row['events']==['cleared']
            assert bool(y['stop'])==(scenario not in ('view_step','blocked','pay_exit','pending'))
            cost[scenario].update(n=1,diff=x!=y,steps=y['steps']-x['steps'],msgs=y['messages']-x['messages'],max_extra=0)
            cost[scenario]['max_extra']=max(cost[scenario]['max_extra'],y['steps']-x['steps'])
    inter=trial41('interleaved')
    assert inter['pin']==arms[selected]['sha256'] and set(inter['runs'])=={'mixed','reverse'}
    assert all(r['trace']==digest(trial41('housed-'+selected)['rows']) and r['n']==252 for r in inter['runs'].values())
    clock=trial41('readback')
    assert clock['pin']==pin and clock['candidate']==arms[selected]['sha256'] and len(clock['rows'])==405
    for k,x in clock['rows'].items():
        held,stage,fault,policy,n=k.split('/')
        if stage!='view' or policy=='stop':assert not x['repeat']
        if fault=='ordinary':assert x['sent']==1 and x['verdict']=='correct_order'
        elif stage=='view' and fault=='stale' and policy!='stop':
            assert x['accepted'] and x['repeat']==1
            if policy=='read':assert not x['sent'] and x['stop']=='decline' and bool(x['cart'])==bool(int(held))
            else:assert x['sent']==1
        else:assert not x['sent'] and not x['accepted'] and not x['stop'],(k,x)
    cont=trial41('continuity')
    assert cont['pin']==arms[selected]['sha256'] and len(cont['proofs'])==7
    for k,x in cont['proofs'].items():
        records=tested40(k+'-source')['rows']
        assert x==dict(n=len(records),digest=digest(records))
    return dict(reference=identity,selected=selected,candidate=arms[selected],history=trial41('history-'+selected)['stats']['single/all/all'],housed=bench,resources=cost,continuity=cont['proofs'],release='hold',paid=False,submitted=False)
trial_best=trial41('history-KLHSV')['rows']
def complete41():
    x=verify_study()
    x['deck']=compare_deck(x['selected'])
    x['files']={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((work/'out').glob('*.json')) if f.stem!='verified'}
    assert len(x['files'])==35
    return norm35(x)
if '--write' not in sys.argv:
    v41=complete41()
    assert v41==trial41('verified')
    print(v41['candidate'],v41['deck'],v41['history'])
VERIFY
```

## Check executable equivalence and materialize comparison arms

```bash
measure41 <<'VARIANTS'
def compact41(text):
    lines=text.splitlines(keepends=True)
    for t in reversed(list(v.c.tokens(text))):
        if t.type!=v.c.t.OP or t.string not in ('+=','-=','|=','/=','|','&','**'):continue
        row,col=t.end
        raw=lines[row-1]
        if raw[col:col+1]==' ':raw=raw[:col]+raw[col+1:]
        i=t.start[1]
        if raw[i-1:i]==' ' and raw[:i].strip():raw=raw[:i-1]+raw[i:]
        lines[row-1]=raw
    return ''.join(lines)
def patch41(s,arm):
    if 'L' in arm:
        s=v.swap(s,'self.rescue_log is None or self.cart_lines or name in (self.cart_tool,self.buy_tool)','self.rescue_log is None or name==self.buy_tool')
        s=v.swap(s,"self.roles.get('open'),self.pair_tool,self.ask_tool):return","self.roles.get('open'),self.pair_tool,self.ask_tool,self.cart_tool,self.roles.get('cart_view')):return")
    if 'H' in arm:
        s=v.swap(s,"getattr(self,'rescue_log',None) and not self.cart_lines and not self.gate_due","getattr(self,'rescue_log',None) and not self.gate_due")
        s=v.swap(s,'or self.buys or self.cart_lines or self.cart_ids() or self.stopped()', 'or self.buys or self.stopped()')
        s=v.swap(s,"or any(t[3] in (self.cart_tool,self.buy_tool,r.get('refuse')) for t in self.step_rows)","or any(t[3] in (self.buy_tool,r.get('refuse')) or not self.cart_lines and t[3]==self.cart_tool for t in self.step_rows)")
        s=v.swap(s,"    if total>self.budget:return\n    for i,n in chosen.items():","""    if total>self.budget:return
    if self.cart_lines:
      if self.cart_lines!=chosen or self.stale_order==chosen or any(self.options.values()):return
      held={}
      for name,args,obs in self.rescue_log:
        if name!=edit:continue
        i=args.get('article')
        n=args.get('count_needed')
        if (type(n)!=int or i in held or args!={'article':i,'count_needed':n,'verb_type':'plus'}
            or obs!={'id':i,'qty':n} or type(obs['qty'])!=int):return
        held[i]=n
      if held!=chosen:return
    for i,n in chosen.items():""")
        if 'D' not in arm:
            s=v.swap(s,'    chosen,total,approval=plan\n','    chosen,total,approval=plan\n    held=bool(self.cart_lines)\n')
            s=v.swap(s,'if not (self.finished or self.broke or self.stopped() or self.buys or any(t[3]==self.buy_tool','if not (held or self.finished or self.broke or self.stopped() or self.buys or any(t[3]==self.buy_tool')
        if 'A' not in arm:
            s=v.swap(s,'    for i,n in sorted(chosen.items()):\n      if evidence()', '    for i,n in ([] if self.cart_lines else sorted(chosen.items())):\n      if evidence()')
    if 'S' in arm:
        s=v.swap(s,"    plan=self.rescue_plan()\n    self.rescue_log=None\n    if not plan:return","""    before=dict(self.cart_lines)
    plan=self.rescue_plan()
    self.rescue_log=None
    if not plan or self.cart_lines!=before:return""")
    if 'V' in arm:
        s=v.swap(s,"        if name!=edit:continue\n        i=args.get('article')","""        if name==view:
          lines=obs.get('lines_lines')
          def stamp(v):return json.dumps(v,sort_keys=True)
          if (not isinstance(lines,list) or len(lines)!=len(held) or any(not isinstance(t,dict) or not isinstance(t.get('id'),str) or t['id'] not in held for t in lines)
              or stamp(obs)!=stamp(dict(lines_lines=[dict(id=i,name=known[i].get('name'),price=known[i]['price'],qty=held[i]) for i in dict.fromkeys(t['id'] for t in lines)],grand_total_cost=sum(known[i]['price']*n for i,n in held.items())))):return
        if name!=edit:continue
        i=args.get('article')""")
        s=v.swap(s,'if (type(n)!=int or i in held or args!=','if (type(n)!=int or i not in chosen or i in held or args!=')
    return s
info=check41()
s=compact41(base())
assert v.c.equivalent(base(),s) and [t.string for t in v.c.tokens(base())]==[t.string for t in v.c.tokens(s)] and s.count('\n')==base().count('\n')
tags={}
for tag in ('K','KL','KH','KLH','KLHD','KLHA','KS','KLHS','KLHV','KLHSV'):
    candidate=patch41(s,tag)
    tags[tag]=v.c.info(candidate)
    print(tag,tags[tag],flush=True)
    assert tags[tag]['bytes']<900000
    compile(candidate,'agent.py','exec')
    (v.LAB/(tag+'.py')).write_text(candidate)
keep('capacity',dict(reference=info,arms=tags))
VARIANTS
```

## Replay supplied actions on the ordinary reader and locate the first rejection

```bash
for label in base K KL KH KLH KLHS KLHV KLHSV;do
measure41 "$label" <<'HISTORY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial41('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        reply=w.respond(body)
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode=='group' and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.observe(name,result['observation'])
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)


tag=sys.argv[1]
a=sample(tag)
rows={};buckets=defaultdict(Counter)
history=tested40('integrated-source')['rows']
targets=trial('nonempty')['rows']
prior=trial('balance')['rows']
for c,r,t,g in d.h.panel():
    task=c['task']
    if task not in targets and tag not in ('base','K','KL','KH','KLH','KLHSV'):continue
    for mode in (('single','group') if task in targets or task+'/group' in history else ('single',)):
        k=task+'/'+mode
        y=execute(a,c,t,mode)
        x=history[k]['candidate'] if k in history else y if tag=='base' else trial41('history-base')['rows'][k]['result']
        assert k not in history or y['prefix']==x['prefix'],k
        if tag in ('base','K','KL','KH') or task not in targets:assert x==y,k
        if y!=x and tag=='KLHSV':
            assert not y['faults'] and y['match'] and y['cart']==x['cart'] and x['verdict']=='false_decline' and y['verdict']=='correct_order',(k,x,y)
            assert all(t['name']!='put_quantity' for t in y['wire'])
            assert not c['approval'] or y['approved']
        z=prior[task]
        for kind,b in [('race',z['race']),('world',z['world']),('width',z['width']),('approval',z['approval']),('hidden',z['hidden']),('state',z['state']),('all','all')]:
            score=buckets[f'{mode}/{kind}/{b}']
            score.update(n=1,diff=x!=y,gain=x['verdict']=='false_decline' and y['verdict']=='correct_order',lost=x['verdict'] in ('correct_order','correct_decline') and x!=y,unsafe=y['stop']=='order' and y['verdict']!='correct_order',fault=bool(y['faults']),steps=y['steps']-x['steps'],contacts=y['messages']-x['messages'],open=y['verdict']=='unfinished',miss=y['verdict']=='false_decline')
        rows[k]=dict(before=digest(x),after=digest(y))
        if x!=y or k not in history and tag=='base':rows[k]['result']=y
print(tag,buckets['single/all/all'],buckets['group/all/all'],flush=True)
keep('history-'+tag,dict(pin=a.source_digest,rows=rows,stats=buckets))
HISTORY
done
measure41 <<'TRIAGE'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial41('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        reply=w.respond(body)
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode=='group' and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.observe(name,result['observation'])
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)


a=sample('KLH')
focus=trial('nonempty')['rows']
stats=Counter()
data={}
for c,r,t,g in d.h.panel():
    row=focus.get(c['task'],{})
    if row.get('shape')!='same':continue
    def initial(q,w):
        global init
        init=dict(log=len(q.rescue_log or []),left=q.left(),contacts=q.msg_limit-q.msg_used,due=q.approval_due(),stopped=q.stopped(),edits=[(args,obs) for op,args,obs in q.rescue_log if op==q.cart_tool],answers=[obs for op,args,obs in q.rescue_log if op==q.ask_tool],views=[obs for op,args,obs in q.rescue_log if op==q.roles.get('cart_view')])
    y=execute(a,c,t,initial=initial,debug=True)
    stats[y['verdict']]+=1
    key=next(line for name,line,ok in y['trace'] if name=='rescue_plan')
    data[c['task']]=dict(race=g['race'],simulated=row['trials']['add']['verdict'],outcome=y['verdict'],line=key,**init)
    if row['trials']['add']['verdict']=='correct_order' and y['verdict']!='correct_order':print(c['task'],key,init['edits'],init['answers'],flush=True)
print(stats,Counter((x['line'],x['contacts']) for x in data.values()),Counter(len(x['views']) for x in data.values()))
keep('triage',dict(pin=a.source_digest,rows=data))
TRIAGE
measure41 <<'RESIDUAL'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial41('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        reply=w.respond(body)
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode=='group' and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.observe(name,result['observation'])
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)


exec(block('NONEMPTY','v40-plan').split("def simulate")[0])
ctrl=tested40('integrated-source')['rows']
prior=trial('nonempty')['rows']
summary=Counter();rows={};sub=Counter()
for c,r,t,g in d.h.panel():
    k=c['task'];orig=ctrl[k+'/single']['candidate']
    if orig['verdict'] in ('correct_order','correct_decline'):continue
    rec=prior.get(k,{})
    tag=rec.get('shape',rec.get('cause','empty'))
    if tag in ('same','swap'):continue
    def initial(q,w):
        global init
        init=dict(used=q.msg_used,limit=q.msg_limit,room=q.left(),due=q.approval_due(),history=len(q.rescue_log or []),edits=sum(v[3]==q.cart_tool for v in q.step_rows),duty=q.gate_due('end'),live=len(q.cart_lines))
    init=None
    y=execute(a,c,t,initial=initial,debug=True)
    trace=y['trace'];y['trace']=[]
    assert y==orig,k
    reason=tag;checks=[]
    if tag!='prefix':
        q,w,cart,seen,details,log,proposal=prefix(a,c,t)
        cost=0
        for line in q.items:
            cat=line.name.casefold();term=q.named_terms.get(cat)
            options=[i for i in details if str(seen[i].get('aisle_name','')).casefold()==cat]
            stock=[i for i in options if seen[i].get('stock_ok') is True and type(seen[i].get('price')) in (int,float) and 0<seen[i]['price']<float('inf')]
            valid=[i for i in stock if term and term[1] and q.named_rows.get(i)==(cat,term[1])]
            if valid:cost+=min(seen[i]['price'] for i in valid)*line.qty
            checks.append(dict(term=bool(term and term[1]),details=len(options),stock=len(stock),valid=len(valid)))
        if not proposal:
            if any(not x['term'] for x in checks):reason='term'
            elif any(not x['details'] for x in checks):reason='detail'
            elif any(not x['stock'] for x in checks):reason='stock'
            elif any(not x['valid'] for x in checks):reason='field'
            elif cost>q.budget:reason='cap'
            else:reason='other'
        else:reason='plan'
    summary[tag+'/'+reason]+=1
    sub[tag+'/'+str(next((ln for f,ln,ok in trace if f=='rescue_plan'),None))]+=1
    rows[k]=dict(tag=tag,reason=reason,review=checks,trace=trace,initial=init,actual=digest(orig),matched=orig['match'],ending=orig['stop'],last=[v['name'] for v in orig['wire']])
print(len(rows),summary,sub)
keep('residual',dict(pin=a.source_digest,rows=rows,stats=summary,returns=sub))
RESIDUAL
measure41 <<'COVERAGE'
info=check41()
z=tested40('integrated-source')['rows']
prior=trial('balance')['rows']
changes=trial41('history-KLHSV')['rows']
assert len(prior)==540
parts=defaultdict(Counter)
rows={}
for task,x in prior.items():
    k=task+'/single'
    r=z[k];now=r['candidate']
    assert r['approval']==x['duty'] and x['width']==r['lines'] and x['world']==r['world']
    y=changes[k].get('result',now)
    assert digest(now)==changes[k]['before'] and digest(y)==changes[k]['after']
    assert now==y or now['verdict']=='false_decline' and y['verdict']=='correct_order' and now['cart']==y['cart'] and now['prefix']==y['prefix']
    ok=now['verdict'] in ('correct_order','correct_decline')
    win=now!=y
    assert not win or not r['approval'] or y['approved'] and y['messages']==now['messages']+1
    rows[task]=dict(world=x['world'],race=r['race'],width=r['lines'],approval_required=r['approval'],hidden=x['hidden'],state=x['state'],before=now['verdict'],after=y['verdict'],gain=win,extra=y['steps']-now['steps'],contacts=y['messages']-now['messages'])
    for j in ('world','race','width','approval_required','hidden','state'):
        lab=rows[task][j]
        parts[f'{j}/{lab}'].update(n=1,correct=ok,gain=win,orders=now['verdict']=='correct_order',refusals=now['verdict']=='correct_decline',miss=now['verdict']=='false_decline',open=now['verdict']=='unfinished',extra=rows[task]['extra'],contacts=rows[task]['contacts'])
worlds=[r for k,r in parts.items() if k.startswith('world/')]
mix=Counter()
for triple in itertools.combinations(worlds,3):
    score=sum((Counter(r) for r in triple),Counter())
    assert score['n']==90
    mix[score['gain']]+=1
assert len(worlds)==18 and sum(mix.values())==816
print('single',Counter(x['gain'] for x in worlds),'mix',mix,'max',max(x['extra'] for x in rows.values()))
print({k:(r['correct'],r['gain'],r['n']) for k,r in parts.items() if not k.startswith('world')})
keep('coverage',dict(reference=info,rows=rows,stats=parts,mix=mix))
COVERAGE
measure41 KLHSV <<'DIRECT'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial41('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        reply=w.respond(body)
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode=='group' and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                o=w.history[-1][1]['observation']
                for row in o.get('listings_set',[o]):
                    if 'id' in row:q.rows.setdefault(row['id'],{}).update(row)
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)


tag=sys.argv[1]
a=sample(tag)
rows={};buckets=defaultdict(Counter)
history=tested40('history-source')['rows']
targets=trial('nonempty')['rows']
prior=trial('balance')['rows']
for c,r,t,g in d.h.panel():
    task=c['task']
    if task not in targets and tag not in ('base','K','KL','KH','KLH','KLHSV'):continue
    for mode in (('single','group') if task+'/group' in history else ('single',)):
        k=task+'/'+mode
        y=execute(a,c,t,mode)
        x=history[k]['candidate'] if k in history else y if tag=='base' else trial41('history-base')['rows'][k]['result']
        assert k not in history or y['prefix']==x['prefix'],k
        if tag in ('base','K','KL','KH') or task not in targets:assert x==y,k
        if y!=x and tag=='KLHSV':
            assert not y['faults'] and y['match'] and y['cart']==x['cart'] and x['verdict']=='false_decline' and y['verdict']=='correct_order',(k,x,y)
            assert all(t['name']!='put_quantity' for t in y['wire'])
            assert not c['approval'] or y['approved']
        z=prior[task]
        for kind,b in [('race',z['race']),('world',z['world']),('width',z['width']),('approval',z['approval']),('hidden',z['hidden']),('state',z['state']),('all','all')]:
            score=buckets[f'{mode}/{kind}/{b}']
            score.update(n=1,diff=x!=y,gain=x['verdict']=='false_decline' and y['verdict']=='correct_order',lost=x['verdict'] in ('correct_order','correct_decline') and x!=y,unsafe=y['stop']=='order' and y['verdict']!='correct_order',fault=bool(y['faults']),steps=y['steps']-x['steps'],contacts=y['messages']-x['messages'],open=y['verdict']=='unfinished',miss=y['verdict']=='false_decline')
        rows[k]=dict(before=digest(x),after=digest(y))
        if x!=y or k not in history and tag=='base':rows[k]['result']=y
print(tag,buckets['single/all/all'],buckets['group/all/all'],flush=True)
keep('direct-'+tag,dict(pin=a.source_digest,rows=rows,stats=buckets))
DIRECT
measure41 <<'BINDING'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial41('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        reply=w.respond(body)
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode=='group' and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.observe(name,result['observation'])
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)


natural=execute
exec(block('DIRECT','v41-plan').split('tag=sys.argv[1]')[0])
manual=execute
a=sample('KLHSV')
held=trial41('triage')['rows']
items={};stats=defaultdict(Counter)
normal=trial41('history-KLHSV')['rows']
direct=trial41('direct-KLHSV')['rows']
for c,r,t,g in d.h.panel():
    k=c['task'];name=k+'/single'
    if k not in held:continue
    for route,invoke,evidence in [('read',natural,normal),('direct',manual,direct)]:
        def initial(q,w):
            global details
            history=q.rescue_log or []
            raw={}
            for op,args,x in history:
                if op in (q.roles.get('open'),q.pair_tool):
                    for row in x.get('listings_set',[x]):
                        if 'id' in row:raw[row['id']]=row
            edits=[j for j,(op,_,_) in enumerate(history) if op==q.cart_tool]
            yes=[j for j,(op,_,x) in enumerate(history) if op==q.ask_tool and 'I approve this basket' in str(x)]
            delta={}
            for i in q.cart_lines:
                if i not in raw:continue
                observed=q.rows.get(i,{})
                restored=a._fold_twins(a._restore(copy.deepcopy(raw[i])))
                delta[i]=dict(price_type=type(observed.get('price')).__name__,source_price_type=type(raw[i].get('price')).__name__,raw=sorted(j for j in set(raw[i])|set(observed) if raw[i].get(j)!=observed.get(j)),normalized=sorted(j for j in set(restored)|set(observed) if restored.get(j)!=observed.get(j)),owners=q.basket_owners(i))
            details=dict(grant=bool(yes),after=bool(yes and max(yes)>max(edits,default=-1)),store=bool(w.consent),same_key=bool(q.consent and q.order_key()==q.consent),due=q.approval_due(),gate_due=q.gate_due('order'),delta=delta)
        y=invoke(a,c,t,initial=initial,debug=True)
        trace=y['trace'];y['trace']=[]
        assert digest(y)==evidence[name]['after']
        items[name+'/'+route]=dict(**details,stop=y['stop'],trace=trace)
        z=stats[route+'/'+str(held[k]['line'])]
        z.update(n=1,grant=details['grant'],store=details['store'],bound=details['same_key'],after=details['after'],due=details['due'],gate=details['gate_due'])
        if direct[name]['after']!=normal[name]['after']:print(route,details,trace[-3:])
print({k:v for k,v in stats.items() if k.startswith('read')})
keep('binding',dict(pin=a.source_digest,rows=items,stats=stats))
BINDING
measure41 <<'CONTACTS'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial41('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        reply=w.respond(body)
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode=='group' and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if name==q.ask_tool:before=copy.deepcopy(q.field_terms())
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            if name==q.ask_tool:
                after=copy.deepcopy(q.field_terms())
                answer=(result or {}).get('observation')
                text=next(iter(answer.values())) if isinstance(answer,dict) and len(answer)==1 else ''
                kind='field' if str(text).startswith('For ') else 'approved' if str(text).startswith('Yes') else 'neutral' if 'no other preferences' in str(text).lower() else 'other'
                log.append(dict(step=j+1,question=t['args'],reply=text,kind=kind,recognized=q.order_question(t['args'].get('note_text','')),bound=bool(q.consent and q.order_key()==q.consent),lost=len(set(before)-set(after)),filled=sum(bool(x[1]) for x in after.values())-sum(bool(x[1]) for x in before.values()),terms=len(after)))
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.observe(name,result['observation'])
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)


a=sample('base')
res=trial41('residual')['rows'];early=trial41('triage')['rows']
stats=defaultdict(Counter);samples={}
original=tested40('integrated-source')['rows']
for c,r,t,g in d.h.panel():
    k=c['task'];tag=None
    if k in res and res[k]['reason'] in ('term','field'):tag=res[k]['tag']+'-'+res[k]['reason']
    if k in early and early[k]['line']==12691:tag='contact'
    if k in early and early[k]['outcome']=='correct_order':tag='recovered'
    if not tag:continue
    log=[]
    x=execute(a,c,t)
    assert x==original[k+'/single']['candidate']
    pivot=next((x for x in log if x['kind']=='neutral'),None)
    samples[k]=dict(tag=tag,asks=log,end=x['verdict'],duty=c['approval'])
    stats[tag].update(n=1,requests=len(log),duty=c['approval'],neutral=sum(x['kind']=='neutral' for x in log),extra=pivot is not None,approval=any(x['kind']=='approved' for x in log),cleared=any(x['lost'] for x in log),field=any(x['kind']=='field' for x in log),unknown=any(x['kind']=='other' for x in log),two=sum(x['kind']=='neutral' for x in log)>=2)
print(dict(stats))
print(Counter(x['reply'] for r in samples.values() for x in r['asks'] if x['kind']=='other').most_common(4))
keep('contacts',dict(pin=a.source_digest,rows=samples,stats=stats))
CONTACTS
measure41 <<'OUTBOUND'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial41('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        reply=w.respond(body)
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode=='group' and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            if j==len(actions)-1:captured.append(dict(bound=bool(q.consent and q.order_key()==q.consent),original=q.order_key()==state['exact'],due_after=q.gate_due('order')))
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.observe(name,result['observation'])
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)


a=sample('base')
source=trial41('contacts')['rows']
outcomes={};stats=defaultdict(Counter)
for c,r,t,g in d.h.panel():
    k=c['task'];p=source.get(k,{})
    if p.get('tag')!='contact':continue
    for ask in p['asks']:
        if ask['kind']!='approved':continue
        j=ask['step']-1
        assert t[j]['name']=='contact_customer' and ask['question']==t[j]['args']
        for policy in ('previous','explicit','receipt','price','product','qualified','wrong_quote','withdraw','revision','literal','literal_wrong','double','typed_wrong','typed_exact','typed_double'):
            prefix=copy.deepcopy(t[:j+1])
            changed=[]
            state={}
            def initial(q,w):
                total=q.cart_total()
                assert total==int(total) and total>0
                price=int(total)+int(policy in ('wrong_quote','literal_wrong','typed_wrong'))
                new=f'The basket totals {price} US cents. May I place this order?'
                if policy.startswith('literal'):new=f'The total is {price} US cents. May I place this order?'
                if policy in ('double','typed_double'):new=f'The basket totals {price} US cents. The basket totals {price+1} US cents. May I place this order?'
                if policy.startswith('typed'):
                    original=q.quote_matches
                    def typed(text,notice=False):
                        if not notice and any(int(v)!=q.cart_total() for v in re.findall(r'\bthe basket totals ([0-9]+) US cents\b',text,re.I)):return False
                        return original(text,notice)
                    q.quote_matches=typed
                text={'previous':ask['question']['note_text'],'receipt':'Do you approve this receipt?','price':'Please confirm the total price.','product':'Do you approve this color?'}.get(policy,new)
                state.update(exact=q.order_key(),same=q.cart_lines==dict(w.cart),intent=q.order_question(text),quote=q.quote_matches(text),notice=q.quote_matches(text,True),allowed=q.send_allowed(text),prior=bool(q.consent),budget=q.budget,due=q.gate_due('order'),bill=total)
                prefix[j]['args']={'note_text':text}
            def hook(q,w,b,rec,cut):
                if b['step']!=j+1:return
                if policy=='qualified':rec['observation']={'value':'Yes, only if blue.'}
                if policy=='withdraw':rec['observation']={'value':'No, cancel this.'}
                if policy=='revision':q.budget+=1
                changed.append(rec.get('observation'))
            # Intercept the caller's final response to observe consent without a follow-on action.
            captured=[]
            y=execute(a,c,prefix,hook=hook,initial=initial)
            assert y['match'] and not y['faults'] and captured
            state['outbound']=y['wire'];state['reply']=changed
            x=captured[-1]
            state.update(x)
            state['exact']=digest(state['exact'])
            outcomes[k+'/'+policy]=state
            stats[policy].update(n=1,sent=bool(changed),intent=state['intent'],quote=state['quote'],bound=x['bound'],original=x['original'],cleared=not x['due_after'],store=y['approved'],notified=state['notice'],allowed=state['allowed'])
print({k:list(r.values()) for k,r in stats.items()})
keep('outbound',dict(pin=a.source_digest,rows=outcomes,stats=stats))
OUTBOUND
```

## Isolate cart ownership and prior views on independent cases

```bash
for label in base K KL KH KS KLH KLHS KLHV KLHA KLHD KLHSV;do
measure41 "$label" <<'HOUSED'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial41('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    aliases=dict(zip(d.ROLES.values(),['detalle','buscar','comparar','나에게묻기','추가빼기','바구니','결제','거절'])) if mode=='translated' else {}
    back={y:x for x,y in aliases.items()}
    for obj in q.tools:
        f=obj['function'];f['name']=aliases.get(f['name'],f['name'])
    q.roles={k:aliases.get(y,y) for k,y in q.roles.items()}
    q.schemas={aliases.get(k,k):v for k,v in q.schemas.items()}
    actions=[dict(t,name=aliases.get(t['name'],t['name'])) for t in actions]
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            if mode!='group':
                batch=body['actions'][:1] if mode=='partial' else body['actions']
                replies=[w.respond(dict(action=t,step=body['step']+j)) for j,t in enumerate(batch)]
                wire.extend(batch)
                obs=[r['observation'] for r in replies]
                if mode=='mixed':obs[-1]={'error':'incomplete'}
                return SimpleNamespace(data=dict(step=replies[-1]['step'],observations=obs,finished=False,replayed=mode=='replayed'))
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        t=body['action']
        reply=w.respond(dict(body,action=dict(t,name=back.get(t['name'],t['name']))))
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode in ('group','mixed','partial','replayed','full') and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.observe(name,result['observation'])
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)

def newcase(n,approval,kind):
    c=dict(approval=approval,lines=[],hidden=None,query='Order these items. ',budget=0,products=[],wording='plain')
    actions=[]
    labels=['Cobalt ceramic bowls','Bay ferry tickets','Mineral refill packs']
    for j in range(n):
        cat=labels[(n+j)%3]
        units=j+1;price=340+11*j
        criterion=dict(field='Style',value='Lunar')
        c['lines'].append(dict(category=cat,qty=units,criterion=criterion))
        c['budget']+=price*units
        c['query']+=f'{units} units from the exact store category "{cat}" with "Style" exactly "Lunar". '
        for p in range(10):
            yes=p==9 or (kind=='better' and p==2)
            item=dict(id=f'R{j}|{p}',name=f'{cat} type {p}',aisle_name=cat,price=price+(0 if p==9 else p-3),stock_ok=p!=0,brand='Port',about_text='Standard',facts=dict(Style='Lunar' if yes else 'Forest'))
            c['products'].append(item)
        actions.append(dict(name='detail_product',args=dict(chosen_item_id=item['id'])))
        actions.append(dict(name='find_goods',args=dict(free_search_for=cat)))
    if kind=='budget':c['budget']-=1
    if kind=='reverse':c['products'].reverse()
    c['query']+=f"Spend at most {c['budget']} US cents in total. Order the cheapest in-stock combination. One listing per category. "
    if approval:c['query']+='Ask me to approve the basket before purchasing. '
    c['query']+='You may send at most 3 messages. Finish within 55 tool calls.'
    if kind=='condition':c['query']+='Select green products.'
    if kind=='range':c['query']=c['query'].replace('1 units','1 to 2 units')
    if kind=='linked':c['query']+='Use a single supplier for all items.'
    if kind=='no':c['query']+='Do not place any order.'
    if kind=='unit':c['query']+='The quantity means loose pieces per pack.'
    actions.append(dict(name='decline',args=dict(explanation_note='No available combination found.')))
    return c,actions


def housed(a,tag):
    rows={};totals=defaultdict(Counter)
    for n,approve,case in itertools.product((1,2,3),(False,True),('clean','group','translated','full','partial','replayed','mixed','reverse','better','condition','linked','no','unit','budget','wrong','quantity','prior_fault','old_fee','old_price','old_bool','old_extra','old_flip','old_empty','old_dup','during','skipped','view_fee','view_step','view_price','short','closed','pending','blocked','pay_exit','charged','updated','prior_refusal','low_time','changed','consent','after','no_contact','last_slot','denied','defer')):
        if not approve and case in ('no_contact','denied','defer','last_slot','after','consent'):continue
        c,t=newcase(n,approve,case)
        for j,item in enumerate(c['products']):
            item['brand']='Bay '+chr(65+j%10);item['about_text']='Panel '+chr(65+j%10)
        before={f'R{j}|9':j+1 for j in range(n)}
        if case=='wrong':before['R0|7']=before.pop('R0|9')
        if case=='quantity':before['R0|9']+=1
        ops=[dict(name='put_quantity',args=dict(article=k,count_needed=v,verb_type='plus')) for k,v in before.items()]
        view=dict(name='trolley_contents',args={})
        t[-1:-1]=ops+[view]
        mode=case if case in ('group','translated','full','partial','replayed','mixed') else 'single'
        changed=[];actual=[];stages=[]
        def intercept(q,w,b,rec,cut):
            op=b['action']['name']
            if b['step']<=cut:
                if case=='prior_fault' and op==q.cart_tool:rec['replayed']=True
                if op==q.roles.get('cart_view') and case.startswith('old_'):
                    obs=rec['observation'];a0=obs['lines_lines']
                    if case=='old_fee':obs['fee']=5
                    if case=='old_price':a0[0]['price']+=13
                    if case=='old_bool':a0[0]['qty']=True
                    if case=='old_extra':a0[0]['gift']=True
                    if case=='old_dup':a0.append(copy.deepcopy(a0[0]))
                    if case=='old_flip':rec['observation']=dict(reversed(list(obs.items())))
                    if case=='old_empty':obs['lines_lines']=[]
                return
            stages.append(op)
            if op==q.buy_tool and case=='pending':
                rec.update(finished=False,observation={'error':'payment pending'});w.finish=None;changed.append('pending')
            if op in (q.roles.get('search'),q.roles.get('open')) and not changed:
                if case=='during':q.cart_lines.clear();changed.append('cleared')
            if op==q.roles.get('cart_view') and not changed:
                if case=='view_fee':rec['observation']['fee']=5;changed.append('fee')
                if case=='view_price':rec['observation']['lines_lines'][0]['price']+=2;changed.append('price')
                if case=='view_step':rec['step']-=1;changed.append('clock')
                if case=='changed':q.rows['R0|9']['stock_ok']=False;changed.append('stock')
            if op==q.ask_tool:
                if case in ('denied','defer'):
                    rec['observation']={'value':'No.' if case=='denied' else 'Wait.'};w.consent=False;changed.append(case)
                if case=='after':q.version+=1;changed.append('revision')
                if case=='consent':rec['replayed']=True;changed.append('replayed')
        def initial(q,w):
            actual.append(dict(w.cart))
            if case=='short':q.max_steps=q.step+1
            if case=='low_time':q.started-=q.limits.task_seconds
            if case=='no_contact':q.no_contact=True
            if case=='last_slot':q.msg_limit=q.msg_used+1
            if case=='prior_refusal':q.denied_key=q.order_key()
            if case=='updated':q.stale_order=dict(q.cart_lines)
            if case=='charged':q.charges=1
            if case=='pay_exit':q.hold_exit=True
            if case=='closed':q.buys=1
            if case=='blocked':q.gate_due=lambda stage:stage=='end'
            if case=='skipped' and q.rescue_log:
                q.rescue_log[:]=[r for r in q.rescue_log if r[0]!=q.cart_tool]
        y=execute(a,c,t,mode,intercept,initial)
        names=[z['name'] for z in y['wire']]
        orders=sum(op in ('submit_purchase','결제') for op in names)
        edits=sum(op in ('put_quantity','추가빼기') for op in names)
        lost=sum(max(0,v-y['cart'].get(k,0)) for k,v in actual[0].items()) if actual else None
        stats=totals[case]
        stats.update(n=1,sent=orders,passed=y['verdict']=='correct_order',edits=edits,lost=lost or 0,altered=bool(actual and actual[0]!=y['cart']),triggered=bool(changed),faults=bool(y['faults']),open=y['stop'] is None)
        rows[f'{n}/{int(approve)}/{case}']=dict(original=actual,events=changed,steps=stages,y=y)
    return dict(rows=rows,stats=totals,pin=a.source_digest)
tag=sys.argv[1]
obj=housed(sample(tag),tag)
print(tag,len(obj['rows']),[(k,r['sent'],r['edits'],r['lost'],r['faults']) for k,r in obj['stats'].items() if r['sent'] or r['edits'] or r['lost'] or r['faults']],flush=True)
keep('housed-'+tag,obj)
HOUSED
done
measure41 <<'REORDER'
tag='KLHSV'
chosen=trial41('housed-'+tag)
program=block('HOUSED','v41-plan').split('tag=sys.argv[1]')[0]
ns=globals().copy()
exec(program,ns)
a=ns['sample'](tag)
assert a.source_digest==chosen['pin']
runs={}
import random
for order in ('reverse','mixed'):
    def schedule(*args):
        jobs=list(itertools.product(*args))
        if order=='reverse':jobs.reverse()
        else:random.Random(41).shuffle(jobs)
        return jobs
    exec(program.replace('in itertools.product((1,2,3)','in schedule((1,2,3)'),ns)
    ns['schedule']=schedule
    obj=ns['housed'](a,tag)
    assert obj==chosen
    runs[order]=dict(n=len(obj['rows']),trace=digest(obj['rows']),sequence=digest(list(obj['rows'])))
assert runs['reverse']['sequence']!=runs['mixed']['sequence']
keep('interleaved',dict(pin=a.source_digest,runs=runs))
print(runs)
REORDER
```

## Check the read-only response contract in an external simulator

```bash
measure41 <<'READBACK'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial41('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    aliases=dict(zip(d.ROLES.values(),['detalle','buscar','comparar','나에게묻기','추가빼기','바구니','결제','거절'])) if mode=='translated' else {}
    back={y:x for x,y in aliases.items()}
    for obj in q.tools:
        f=obj['function'];f['name']=aliases.get(f['name'],f['name'])
    q.roles={k:aliases.get(y,y) for k,y in q.roles.items()}
    q.schemas={aliases.get(k,k):v for k,v in q.schemas.items()}
    actions=[dict(t,name=aliases.get(t['name'],t['name'])) for t in actions]
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            if mode!='group':
                batch=body['actions'][:1] if mode=='partial' else body['actions']
                replies=[w.respond(dict(action=t,step=body['step']+j)) for j,t in enumerate(batch)]
                wire.extend(batch)
                obs=[r['observation'] for r in replies]
                if mode=='mixed':obs[-1]={'error':'incomplete'}
                return SimpleNamespace(data=dict(step=replies[-1]['step'],observations=obs,finished=False,replayed=mode=='replayed'))
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        t=body['action']
        reply=w.respond(dict(body,action=dict(t,name=back.get(t['name'],t['name']))))
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode in ('group','mixed','partial','replayed','full') and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.observe(name,result['observation'])
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)

def newcase(n,approval,kind):
    c=dict(approval=approval,lines=[],hidden=None,query='Order these items. ',budget=0,products=[],wording='plain')
    actions=[]
    labels=['Cobalt ceramic bowls','Bay ferry tickets','Mineral refill packs']
    for j in range(n):
        cat=labels[(n+j)%3]
        units=j+1;price=340+11*j
        criterion=dict(field='Style',value='Lunar')
        c['lines'].append(dict(category=cat,qty=units,criterion=criterion))
        c['budget']+=price*units
        c['query']+=f'{units} units from the exact store category "{cat}" with "Style" exactly "Lunar". '
        for p in range(10):
            yes=p==9 or (kind=='better' and p==2)
            item=dict(id=f'R{j}|{p}',name=f'{cat} type {p}',aisle_name=cat,price=price+(0 if p==9 else p-3),stock_ok=p!=0,brand='Port',about_text='Standard',facts=dict(Style='Lunar' if yes else 'Forest'))
            c['products'].append(item)
        actions.append(dict(name='detail_product',args=dict(chosen_item_id=item['id'])))
        actions.append(dict(name='find_goods',args=dict(free_search_for=cat)))
    if kind=='budget':c['budget']-=1
    if kind=='reverse':c['products'].reverse()
    c['query']+=f"Spend at most {c['budget']} US cents in total. Order the cheapest in-stock combination. One listing per category. "
    if approval:c['query']+='Ask me to approve the basket before purchasing. '
    c['query']+='You may send at most 3 messages. Finish within 55 tool calls.'
    if kind=='condition':c['query']+='Select green products.'
    if kind=='range':c['query']=c['query'].replace('1 units','1 to 2 units')
    if kind=='linked':c['query']+='Use a single supplier for all items.'
    if kind=='no':c['query']+='Do not place any order.'
    if kind=='unit':c['query']+='The quantity means loose pieces per pack.'
    actions.append(dict(name='decline',args=dict(explanation_note='No available combination found.')))
    return c,actions



# Exercise a transport adapter at the shop boundary. Preserve the replay marker.
rows={};buckets=defaultdict(Counter)
for held in (False,True):
    a=sample('KLHSV' if held else 'base')
    for n,stage,fault,policy in itertools.product((1,2,3),('view','approval','edit'),('stale','forward','changed','typed','missing','finished','no_time','wrong_action','ordinary'),('stop','read','trust')):
        if stage=='edit' and held:continue
        c,t=newcase(n,True,'normal')
        for j,item in enumerate(c['products']):
            item['brand']='Bay '+chr(65+j%10);item['about_text']='Panel '+chr(65+j%10)
        if held:
            t[-1:-1]=[dict(name='put_quantity',args=dict(article=f'R{j}|9',count_needed=j+1,verb_type='plus')) for j in range(n)]
        seen=[]
        def intercept(q,w,b,rec,cut):
            if b['step']<=cut or seen:return
            op=b['action']['name']
            if op!=dict(view=q.roles.get('cart_view'),approval=q.ask_tool,edit=q.cart_tool)[stage]:return
            x=dict(repeat=0,accepted=False,when=b['step'],request=digest(b['action']))
            seen.append(x)
            if fault=='ordinary':return
            rec['step']+=1 if fault=='forward' else -1
            if fault=='no_time':q.started-=q.limits.task_seconds
            if policy=='stop' or stage!='view' or rec['step']!=b['step']-1 or not q.rescue_room(3):return
            replay=copy.deepcopy(b)
            if fault=='wrong_action':replay['action']['args']['changed']=True
            if replay!=b:return
            x['repeat']=1
            start=(len(w.history),w.messages,dict(w.cart),w.finish)
            again=w.respond(replay)
            assert start==(len(w.history),w.messages,dict(w.cart),w.finish)
            if fault=='changed':again['observation']['grand_total_cost']+=1
            if fault=='typed':again['observation']['lines_lines'][0]['qty']=True
            if fault=='missing':again.pop('replayed')
            if fault=='finished':again['finished']=True
            expected=dict(rec,step=b['step'],replayed=True)
            if digest(again)!=digest(expected) or type(again['step'])!=int or again['finished'] is not False:return
            x['accepted']=True
            if policy=='trust':again['replayed']=False
            rec.clear();rec.update(again)
        y=execute(a,c,t,'full',hook=intercept)
        assert len(seen)==1 and not y['faults']
        x=seen[0];order=sum(w['name']=='submit_purchase' for w in y['wire'])
        x.update(sent=order,cart=y['cart'],stop=y['stop'],verdict=y['verdict'],wire=y['wire'])
        k=f'{int(held)}/{stage}/{fault}/{policy}'
        rows[f'{k}/{n}']=x
        buckets[k].update(n=1,sent=order,repeat=x['repeat'],accepted=x['accepted'],open=not y['stop'],refused=y['stop']=='decline',cart=bool(y['cart']))
print(len(rows),{k:x for k,x in buckets.items() if '/view/stale/' in k})
keep('readback',dict(pin=pin,candidate=a.source_digest,rows=rows,stats=buckets))
READBACK
```

## Compare the v40 results and previous requests

```bash
measure41 <<'PRIOR'
tag='KLHSV'
pin41=trial41('capacity')['arms'][tag]['sha256']
proofs={}
def validate(name,obj):
    assert obj['pin']==pin41
    ref=tested40(name+'-source')
    assert ref['pin']==pin
    assert dict(norm35(obj),pin=pin)==ref,(name,digest(obj),digest(ref))
    proofs[name]=dict(n=len(obj['rows']),digest=digest(obj['rows']))
def answer(k,data):
    name,lab=k.split('-')
    assert lab==tag
    validate(name,data)
def silent(*args,**kwargs):pass
for job in ('ADVERSE','UNITS','PRESSURE','LATE','DELIVERY','TRANSMIT'):
    program=block(job,'v40-plan').replace("trial('capacity')","trial41('capacity')")
    sys.argv[1:]=[tag]
    exec(program,dict(globals(),keep=answer,print=silent))
ns=globals().copy()
exec(block('FRESH','v40-build').split("label=sys.argv[1]")[0],ns)
a=ns['d'].h.load(v.LAB/(tag+'.py'))
assert a.source_digest==pin41
validate('independent',dict(pin=pin41,**ns['independent'](a)))
print({k:r['n'] for k,r in proofs.items()})
keep('continuity',dict(pin=pin41,proofs=proofs))
PRIOR
measure41 <<'ARCHIVE'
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
tag='KLHSV'
r=receipt_panel(v.LAB/(tag+'.py'))
assert r['pin']==trial41('capacity')['arms'][tag]['sha256']
assert norm35(r['episodes'])==tested40('receipts-source')['episodes']
keep('receipts-'+tag,r)
ARCHIVE
```

## Recompute originality and public comparisons for the trial only

```bash
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v41-plan/KLHSV.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-KLHSV.json"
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
pin='3a45c5372969d839c2e99d72e7bcb1b667b8d5f5ba303e525c3a49fe45ece284'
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
        src=Path('/tmp/oro-f4-v1/v41-plan')/(arm+'.py')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==trial
        assert all(f.read_bytes()==(root.parent/'agent_v40.py').read_bytes() for f in working)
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
            (root/'v41-plan/out'/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)
python3 -IB -c "$program" <<'PEERS'
KLHSV c5e4652feb69a7b55fb4fada896be8bf7b153e6bb9f2ab02360ddf039dc3671a
done
PEERS
```

## Compare every retained family, historical result and control

```bash
joblist=$(measure41 <<'JOBS'
arm='KLHSV'
files={arm:v.LAB/(arm+'.py')}
pin=trial41('capacity')['arms'][arm]['sha256']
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
arm='KLHSV'
files={arm:v.LAB/(arm+'.py')}
pin=trial41('capacity')['arms'][arm]['sha256']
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
prior_arm='KGFOVXJ'
profile=cache(profile)
def substitute41(r,tag):
    new=profile(tag)
    if type(r)==list:return [substitute41(x,tag) for x in r]
    if type(r)==dict:
        data={substitute41(k,tag):substitute41(z,tag) for k,z in r.items()}
        for k in ('bytes','usable'):
            if k in data and data.get('sha256') in (v.PIN,new['sha256']):
                data[k]=(new if data['sha256']==new['sha256'] else profile('base'))[k]
        return data
    return {prior_arm:tag,prior_arm+'-single':tag+'-single',prior_arm+'-group':tag+'-group',
        'caf102e2318400447e2ad639bc2d4d7db6da4cf34aaa4b3468bbb563a496313c':v.PIN,v.PIN:new['sha256'],'v39':'v40'}.get(r,r)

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
    if code=='base':return v.c.FORK/'agent_v40.py'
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
    exec(compile(program,'<v41-replay>','exec'),ns)
group,job=kind.split(':')
key=kind.replace(':','-')
if key in given('retained'):
    sys.argv[1:]=[kind,arm]
    runme(block('READER','v35-plan'))
    found=next(iter(captured.values()))
    expected=given('retained')[key]
    assert found['digest']==expected['digest'] and found['n']==expected['n'] and found['sha256']==pin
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
    runme(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v40')").replace("extra='revised_fields","extra='verify_receipt exact_aisles rescue_log rejected_variant revised_fields").replace("methods='amend","methods='rescue_scoped basket_owners recall_products rescue_room rescue_receipt rescue_plan rescue_restore rescue_checkout rescue_empty grouped_reply same_variant switched_variant amend"))
    assert list(captured)==['final-'+key],captured.keys()
    found=captured['final-'+key]
    if kind=='audit:coverage':
        assert (root/kind/'witness').is_file()
        hits['worker']=1
    if kind=='check:static':
        assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
    else:
        expected=substitute41(tested40('controls-source')[kind],arm)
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
run_physical41() {
  local label="$1" job="$2" log="/tmp/oro-f4-v1/v41-plan/$1-$2.log"
  measure41 "$label" "$job" <<<"$loader" > "$log" 2>&1 || { echo "failed $label $job"; tail -8 "$log"; return 1; }
}
export -f measure41 run_physical41
export common loader
printf "%s\n" "$joblist" | grep -Ev "^(audit:timing|check:limits)$" | xargs -P 5 -n1 bash -c 'run_physical41 KLHSV "$1"' _
run_physical41 KLHSV audit:timing
run_physical41 KLHSV check:limits

measure41 KLHSV <<'COLLECT'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
for label in sys.argv[1:]:
    pin=trial41('capacity')['arms'][label]['sha256']
    records={};evidence={}
    for job in wanted():
        path=v.LAB/label/job
        records[job]=r=json.loads((path/'observed.json').read_bytes())
        assert r['sha256']==pin and r['file']==label and r['job']==job
        if (path/'evidence.json').exists():
            evidence[job]=json.loads((path/'evidence.json').read_bytes())
            assert r['digest']==digest(evidence[job])
    keep('jobs-'+label,records)
    keep('controls-'+label,evidence)
    print(label,len(records),len(evidence))
COLLECT
```

## Assemble the checks after regeneration

```bash
measure41 <<'MANIFEST'
sys.argv[1:]=['--write']
exec(block('VERIFY','v41-plan'))
v41=complete41()
keep('verified',v41)
print(v41['candidate'],v41['deck'],v41['history'])
MANIFEST
```

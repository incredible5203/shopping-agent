# v31 offline reproduction

From the private repository, run the first two Bash blocks together at the plan revision to verify the retained results. The archived and working v30 files must still match. Run the remaining blocks after the first in a disposable checkout to regenerate the reports. Use the same interpreter, recorded local histories and simulator inventory. Local temporary files go to `/tmp/oro-f4-v1/v31-plan`. No online requests or version writer are involved. Peer counts, elapsed time and the bytes of their reports can change with the environment.

The commands read named blocks of [the prior plan](../v30-plan/replay.md) and [the v30 physical verification](../v30-build/replay.md). Each family runs in isolation. Some screening runs were divided by label and merged after checking identical control rows. The commands below run the equivalent union in one process per family. The saved row audit compares actual keys, full records and the specified original digests. The disposable all-public check uses the standard scanner, with peer reads allowed to start early and changed files rechecked.

## Pinned source and audit definitions

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v31-plan
lab=/tmp/oro-f4-v1/v31-plan
mkdir -p "$plan/out" "$lab"
common=$(cat <<'COMMON'
from pathlib import Path
import sys,json,re,runpy,hashlib
from collections import Counter
from functools import cache
from unittest.mock import patch
p=Path('forks/fork_4/analysis/v31-plan').resolve()
sys.path.insert(0,str(p.parent/'v29-plan'))
import candidate29 as v
v.BASE='417c8c6b8c93c67ea3082a5be2115e01eccbab3c'
v.PIN='9a160c3897a793555493cebc445c255a5e7ad3d7a43b5f45ce1576e098c5fbe9'
v.LAB=Path('/tmp/oro-f4-v1/v31-plan')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
def save(k,data):(p/'out'/(k+'.json')).write_text(json.dumps(data,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def block(tag,d='v30-plan'):
    raw=(p.parent/d/'replay.md').read_text()
    return raw.split("<<'"+tag+"'\n",1)[1].split('\n'+tag+'\n',1)[0]
def body(n):
    raw=(p.parent/'v30-plan/replay.md').read_text()
    return re.findall(r"<<'BODY'\n(.*?)\nBODY",raw,re.S)[n]
@cache
def base():
    raw=v.c.git(v.BASE,'agent_v30.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v30.py','agent.py','dist/agent.py'))
    return raw.decode()
v.base=base
edits=json.loads((p/'trials.json').read_text())
@cache
def variant(arm):
    s=base()
    if arm!='base':
        for a in arm:
            for old,new in edits[a]:s=v.swap(s,old,new)
    return s
v.variant=variant
arm=sys.argv.pop(1)
pin=v.c.info(variant(arm))['sha256']
COMMON
)
trial() {
  local body
  body=$(cat)
  python3 -IB -c "$common
$body" "$@"
}
verify=$(cat <<'VERIFY'
import study29 as s
import statistics
identity=v.c.info(variant(arm))
assert identity==dict(bytes=896175,usable=3824,sha256='8032fe3571439b0e785fc479cfbe38f7bfc7533a1fbf9ba2c8acc08469b752ea')
compile(variant(arm),'agent.py','exec')
for f in ('agent_v30.py','agent.py','dist/agent.py'):
    assert v.c.git(v.BASE,f)==base().encode()
for f in ('agent_v30.json','dist/gate-v30.json'):
    assert v.c.git(v.BASE,f)==(v.c.FORK/f).read_bytes()
assert not (v.c.FORK/'agent_v31.py').exists()
meta=json.loads(v.c.git(v.BASE,'agent_v30.json'))
assert meta['artifact']==dict(bytes=894404,sha256=v.PIN) and meta['gates']['ok']
assert out('verified','v30-build')['identity']['sha256']==v.PIN
assert sum(out('verified','v30-build')['files'][f]['jobs'] for f in ('source','distribution'))==280
def chosen(name):return out('chosen-'+name)
def paired(start,rec,key):
    assert set(rec['changes'])<=set(start)
    after=start|rec['changes']
    assert s.digest(after)==rec['digest'],key
    assert rec.get('before',{})=={k:start[k] for k in rec['changes']},key
    measured=s.compare(start,after)
    assert measured['changes']==rec['changes'] and all(rec['totals'].get(k)==val for k,val in measured['totals'].items()),key
    return after
def marker(label,r):
    assert all(r[k]==h for k,h in v.c.info(variant(label)).items()),label
cases,exceptions,extra,stopped={},{},{},{}
reference=out('matrix85','v30-plan')['jobs']
history={}
remaining={}
for family,expected,n in [('test',21,3661),('independent',8,694),('fresh',6,740),('new',6,966),('matrix',50,4812)]:
    group={}
    paths=sorted((p/'out').glob(family+'-*.json'))
    if family=='matrix':paths=[Path('matrix-'+k+'.json') for k in sorted(reference) if not k.startswith('kept-')]
    for path in paths:
        key=path.stem
        if key.startswith('matrix-kept-'):continue
        name=key[len(family)+1:]
        tab=out(key)
        control=tab['base']
        if family in ('test','independent','matrix'):
            fixed=reference[name] if family=='matrix' else out(key,'v30-plan')
            assert control['digest']==fixed['VFGMJ']['digest'],key
        if family=='fresh':assert control['digest']==out(key,'v30-build')['source']['digest']
        source=control.get('rows')
        if source is not None:assert s.digest(source)==control['digest'],key
        for code,r in tab.items():
            marker(code,r)
            if 'rejection' in r:
                exceptions.setdefault(key,{})[code]=r['rejection']
                assert code in ('S','K','P','Q','QP') and r['rejection']['file']=='checkout20.py'
            elif source is not None:paired(source,r,key+'/'+code)
        rec=chosen(key) if key!='new-history' else dict(control=control['digest'],**{arm:tab[arm]})
        assert rec['control']==control['digest'],key
        for code,r in rec.items():
            if code=='control':continue
            marker(code,r)
            if source is not None:paired(source,r,key+'/'+code)
        final=rec[arm]
        if family=='matrix':
            if name=='physical-duties':
                assert final==tab[arm]
                assert sorted(final['changes'])==['False/2/11/stale','False/3/11/stale']
            else:assert final['digest']==control['digest'] and not final['changes'],key
            left=[k for k in control['remaining'] if k not in final['changes'] or final['changes'][k].get('wrong')]
            if left:remaining[name]=left
        assert not any(k.startswith('loss_') for k in final['totals']),key
        for t,y in final['changes'].items():
            b=final['before'][t]
            for f in ('wrong','unknown_order','new_exit','repeat_after_exit','unauthorized','invalid_notice','misleading','rejected_order'):
                assert not y.get(f) or b.get(f),(key,t,f)
            for f in ('valid','done','complete','finished','supported_retry'):
                assert not b.get(f) or y.get(f),(key,t,f)
            for f in ('messages','contacts'):assert y.get(f,0)<=b.get(f,0),(key,t,f)
            def questions(x):
                return [c for c in x.get('wire',[]) if (c.get('name') if isinstance(c,dict) else c[0]) in ('ask','contact_shopper','contact_customer')]
            assert questions(y)==questions(b)[:len(questions(y))],(key,t)
            for f in ('order','bought'):assert not y.get(f) or b.get(f),(key,t,f)
            if b.get('wrong') and not y.get('wrong'):stopped.setdefault(key,[]).append(t)
            diff=y.get('calls',0)-b.get('calls',0)
            if diff>0:
                assert b.get('wrong') or b.get('unknown_order') or b.get('rejected_order') or b.get('rejected')==['submit_purchase'],(key,t)
                d=4 if key=='matrix-physical-duties' else 3 if key in ('new-signals','independent-statements','fresh-holds') else 1
                assert diff==d,(key,t)
                extra.setdefault(key,{})[t]=diff
        group[name]=dict(before=control['totals'],after=final['totals'],changes=len(final['changes']))
    assert len(group)==expected and sum(a['after']['n'] for a in group.values())==n,(family,len(group))
    cases[family]=dict(n=n,panels=group)
assert len(remaining)==14 and sum(map(len,remaining.values()))==155
assert out('cycles-ALFHG')['failed']==out('cycles-A')['failed']==['split_3','split_4','price_change_True','sold_change_True']
for k in ('I','C','CLFHG','LFHG',arm):
    row=out('cycles-'+k)
    assert row['sha256']==v.c.info(variant(k))['sha256'] and row['cases']==out('cycles-base')['cases'] and row['passed']==23
assert out('new-history')['H']['totals']['wrong']==3 and out('new-history')['J']['totals']['wrong']==0
assert out('test-joint')['R']['totals']['loss_valid']==1
assert out('independent-owner')['O']['totals']['loss_wrong']==2
assert out('independent-quotes')['D']['totals']['loss_wrong']==1
assert out('independent-quotes')['B']['totals']['loss_misleading']==4
assert out('test-fresh-ending')['Z']['totals']['loss_done']==45
assert out('matrix-physical-duties')['CLFHG']['totals']['loss_done']==2
for series in ('pay','contracts','fresh-settlement'):
    trace=out('diagnose-'+series)
    key={'pay':'fresh-pay','contracts':'independent-contracts','fresh-settlement':'test-fresh-settlement'}[series]
    prior=out(key)['base']
    for k,r in trace.items():
        marker(k,r)
        assert s.digest(prior['rows']|r['changes'])==r['digest']
assert out('diagnose-pay')['Q']['totals']['loss_complete']==8
assert out('diagnose-fresh-settlement')['Q']['totals']['loss_done']==24
assert out('diagnose-contracts')['S']['totals']['loss_valid']==4
for key,prior in reference.items():
    if not key.startswith('kept-') or key=='kept-payment15':continue
    r=chosen('matrix-'+key)
    assert r['sha256']==pin
    if key=='kept-challenge':
        assert not r['strict_pass'] and r['observed']==prior['observed'] and r['n']==153
        history[key]='inherited rejection'
    elif r['identical']:history[key]='exact'
    else:
        assert r['matches_trial'],key
        history[key]='matches v30 difference'
assert Counter(history.values())=={'exact':29,'matches v30 difference':4,'inherited rejection':1}
proof=chosen('diagnosis-payment15')
for tag,n in [('closure15',578),('reserve15',226)]:
    group=proof[tag]
    assert group[arm]['n']==n and group[arm]['sha256']==pin and group['base']['sha256']==v.PIN
    assert group[arm]['digest']==group['base']['digest']==out('diagnosis-payment15','v30-plan')[tag]['VFGMJ']['digest']
    assert not group[arm]['delta']
history['kept-payment15']='matches frozen closure and reserve observations'
r=chosen('diagnosis-trace')[arm]
assert r['post']==16 and r['cases']==27 and r['delta']=={}
prefix=chosen('audit-prefix')
assert prefix['changed']==['approval','events_digest'] and not prefix['strict_pass'] and prefix['sha256']==pin
assert prefix['observed']==out('audit-prefix','v30-plan')['observed']
for t in ('interactions','decisions','matrix','panels','history','static','limits'):
    sample=chosen('check-'+t)
    assert sample['sha256']==pin
    if t in ('interactions','decisions','matrix'):assert sample['result']['equal_except_verified_file_identity']
    if t in ('interactions','decisions','matrix','panels'):
        def comparable(x):
            if isinstance(x,list):return [comparable(i) for i in x]
            if isinstance(x,dict):
                data={k:comparable(i) for k,i in x.items() if k!='comparison_digest'}
                if data.get('sha256')==v.PIN:
                    for key,val in identity.items():
                        if key in data:
                            assert data[key]==v.c.info(base())[key]
                            data[key]=val
                return data
            return x
        assert sample['result']['equal_except_verified_file_identity']
        assert comparable(sample['result'])==comparable(out('check-'+t,'v30-plan')['result']),t
panels=chosen('check-panels')['result']['totals']
assert panels==dict(correct=504,graded=511,observations=523,prohibited_orders=0,requests=2367,valid_orders=211)
historic=chosen('check-history')['summary']
assert historic['exact']==65 and historic['replayed']==74 and historic['credited_exact']==44
analysis=chosen('audit-index')
assert analysis['before']['sha256']==v.PIN and analysis['after']['sha256']==pin
assert analysis['changed']==['CartGate.message_evidence','CartLines.basket_ok','Runtime.act'] and not analysis['added'] and not analysis['introduced_state']
check=chosen('check-static')
assert check['static_checks_pass'] and not check['team']['unique_unexplained_matches']
assert check['delta']['reach']['candidate']==[1378,1378] and not any(check['delta'][k] for k in ('newly_unreachable','new_self_method_collisions','added_or_changed_without_static_path'))
limit=chosen('check-limits')['result']
assert limit['results']==out('check-limits','v30-plan')['result']['results'] and not limit['needs_review'] and limit['median_ms']<=20
timing=chosen('audit-timing')
assert timing['baseline']==v.PIN and timing['sha256']==pin and timing['cases']==21 and not timing['needs_review']
assert len(set(timing['digests'].values()))==1
for k,series in timing['paired_ms_per_case'].items():assert len(series)==8 and round(statistics.median(series),4)==timing['medians'][k]<=20
cost=chosen('audit-cost')
assert cost[arm]['rows']==cost['L']['rows'] and cost[arm]['sha256']==pin
charges={}
for k in ('base',arm):
    rows=list(cost[k]['rows'].values())
    assert len(rows)==36 and all(r['finished'] and r['messages']==1 for r in rows)
    charges[k]=[sum(r['requests'] for r in rows),round(sum(r['usd'] for r in rows),5)]
assert charges=={'base':[258,0.0387],arm:[294,0.0441]}
for key,field in (('coverage','stats'),('accepted','summary')):
    r=chosen('audit-'+key)
    stats=r[field]
    assert r['sha256']==pin and sum(x['n'] for x in stats.values())==540
    assert all(not x['changed'] and not x['lost'] for x in stats.values())
    assert stats['correct_order']['trial_buy' if key=='coverage' else 'after_buy']==283 and stats['correct_decline']['n']==88
    assert stats==out('audit-'+key,'v30-plan')[field]
for key in ('paths','carts','recovery'):
    r=chosen('audit-'+key)
    assert r.get('sha256',r.get('trial'))==pin
    for field in ('counts','records','totals','summary','boundaries','recoveries'):
        if field in r:assert r[field]==out('audit-'+key,'v30-plan')[field],(key,field)
for key,num in [('owners',125),('reserve',31),('slots',11),('approval',101)]:
    z=chosen('audit-'+key)
    assert z['hashes'][arm]==pin and len(z['tasks'])==num
    assert all(t['base']==t[arm] for t in z['tasks'].values())
assert sum(t['base']['order']!=t['O']['order'] for t in chosen('audit-owners')['tasks'].values())==2
contacts=[t for t in chosen('audit-approval')['tasks'].values() if t['group']=='decline_fit_ready']
assert len(contacts)==9 and [sum(t[k]['proposed']['verdict']=='correct_order' for t in contacts) for k in ('base','D','B',arm)]==[2,4,9,2]
assert out('rejections')['arm']=='ALFHG'
gate=chosen('scan')
assert gate['ok'] and gate['artifact_sha256']==pin and gate['artifact_bytes']==identity['bytes'] and gate['arm']==arm
assert gate['compared']>=439 and gate['size_ok'] and gate['similarity_ok'] and not gate['identity_findings'] and not gate['security_faults']
summary=dict(freeze=v.BASE,base=v.c.info(base()),selected=arm,candidate=identity,methods=analysis['changed'],cases=cases,original_rejections=exceptions,
             stopped=stopped,extra_calls=extra,legacy=history,residual=remaining,history=historic,panels=panels,static=check['team'],peers=gate['compared'],
             cost=charges,limits_ms=limit['median_ms'],timing_ms=timing['medians'],release='hold',submitted=False,new_paid_run=False,
             digests={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((p/'out').glob('*.json')) if f.name!='verified.json'})
print(json.dumps(summary,indent=2,sort_keys=True))
VERIFY
)
```

## Confirm the saved evidence

```bash
trial ILFJG <<<"$verify" | cmp - "$plan/out/verified.json"
```

## Screening on physical, focused and historical families

```bash
compare_cases=$(cat <<'COMPARE_CASES_BODY'
group,*arms=sys.argv[1:]
pool,name=group.split(':')
sys.argv[1:]=[name]
import study29 as s
def setup(name,pool):
    ns=globals().copy()
    if pool in ('test','matrix'):
        code=block('PANEL').split('data={}')[0].replace('    method=ns[',"    sys.path[:0]=[str(p.parent/f) for f in ('v28-build','v28-plan','v27-plan')]\\n    method=ns[".replace('\\n','\n'))
        exec(code,ns)
        ref=out('test-'+name,'v30-plan') if pool=='test' else out('matrix85','v30-plan')['jobs'][name]
        return ns['observe'],ref['VFGMJ']['digest']
    if pool=='independent':
        ref=out('independent-'+name,'v30-plan')['VFGMJ']['digest']
        if name=='widths':
            code=block('WIDTHS').split('report={}')[0]
            exec(code,ns)
            def widths(label):
                a=ns['d'].h.load(v.write(label))
                events='clean newprice stock updated budget option replayed unstamped garbled veto refusal unverified reordered limit'.split()
                return {'/'.join((''.join(map(str,width)),color,e)):ns['one'](a,width,color,e)
                    for width,color,e in ns['itertools'].product([(3,2,3),(2,2,2,2),(4,4)],('brass','wood'),events)}
            return widths,ref
        exec(body(0).split('labels=dict(owner=')[0],ns)
        return lambda label:ns['inspect'](ns['loader'](v.write(label))),ref
    if pool=='fresh':
        ref=out('fresh-'+name,'v30-build')['source']['digest']
        if name=='coupled':
            code=block('COUPLED','v30-build').split('data={}')[0]
            loop=block('COUPLED','v30-build').split('    a=d.f.load(path)')[1].split("    if label=='base'")[0]
            def coupled(label):
                env=dict(ns,path=v.write(label))
                exec(code+'if True:\n    a=d.f.load(path)'+loop,env)
                return env['rows']
            return coupled,ref
        code=block('FRESH','v30-build').split('data={}')[0]
        if name=='separate':code=code.replace("name=='fiber'","name=='separate'").replace("[('Angora','Mohair'),('Cashmere','Acrylic'),('Spandex','Elastane')]","[('Spandex','Acetate')]")
        exec(code,ns)
        return lambda label:ns['test'](ns['loader'](v.write(label))),ref
    raise ValueError(group)
reader,ref=setup(name,pool)
data={}
for label in ['base',*arms]:
    try:rows=json.loads(json.dumps(reader(label),default=sorted))
    except AssertionError as error:
        if label in ('base',arm):raise
        import traceback
        trace=traceback.extract_tb(error.__traceback__)[-1]
        data[label]=dict(**v.c.info(variant(label)),rejection=dict(file=Path(trace.filename).name,line=trace.lineno,assertion=trace.line,info=str(error)[:250]))
        continue
    if label=='base':
        before=rows
        assert s.digest(before)==ref,(group,ref,s.digest(before))
    data[label]=r=dict(**v.c.info(variant(label)),**s.compare(before,rows))
    if r['changes']:r['before']={k:before[k] for k in r['changes']}
    for f in ('wrong','unknown_order','new_exit','repeat_after_exit','unauthorized','invalid_notice','misleading'):
        if any(f in y for y in rows.values()):
            r['totals'][f]=sum(bool(x.get(f)) for x in rows.values())
            losses=[k for k,x in rows.items() if x.get(f) and not before[k].get(f)]
            if losses:r['totals']['loss_'+f]=len(losses)
    if label=='base':
        r['remaining']=[k for k,x in rows.items() if x.get('wrong')]
        if pool!='matrix':r['rows']=before
save(group.replace(':','-'),data)
COMPARE_CASES_BODY
)
while read -r -a fields; do
  trial ILFJG "${fields[@]}" <<<"$compare_cases"
done <<'TASKS'
fresh:coupled S A K L KL ALFHG CLFHG C
fresh:fiber F E ALFHG CLFHG
fresh:holds S A T K L W KL ALFHG AL CLFHG C CL
fresh:pay Q P QP ALFHG CLFHG
fresh:purchase S A T K G R AG KG ALFHG AH HG CLFHG C CG CH CGH
fresh:separate F E ALFHG CLFHG
independent:chain ALFHG CLFHG
independent:contracts S K Q P ALFHG CLFHG
independent:materials ALFHG CLFHG
independent:owner O ALFHG CLFHG
independent:quotes D B ALFHG CLFHG
independent:recheck G H GH R ALFHG AH AGH CLFHG C CG
independent:statements L W ALFHG CLFHG
independent:widths ALFHG CLFHG
test:approval K S T L ALFHG CLFHG
test:build-duties ALFHG CLFHG
test:checkout S K T A ALFHG CLFHG
test:cross ALFHG A G H AG CLFHG C CG
test:fabric ALFHG CLFHG
test:fresh-confirmation ALFHG CLFHG
test:fresh-ending Z L K ALFHG CLFHG
test:fresh-fibers ALFHG CLFHG
test:fresh-settlement Q P ALFHG CLFHG
test:fresh-statements ALFHG CLFHG
test:frozen-authority K S T L ALFHG CLFHG
test:frozen-dispatch ALFHG A G AG CLFHG C CG
test:frozen-fibers ALFHG CLFHG
test:frozen-payment ALFHG CLFHG
test:groups G H A K ALFHG CLFHG
test:joint R G H A K ALFHG CLFHG
test:new-authority K S T L ALFHG CLFHG
test:new-end ALFHG CLFHG
test:new-fabric ALFHG CLFHG
test:new-settle S K Q ALFHG CLFHG
test:payment ALFHG CLFHG
matrix:additional ALFHG
matrix:build-duties ALFHG
matrix:build-grants ALFHG
matrix:build-offers ALFHG
matrix:build-payments ALFHG
matrix:build-questions ALFHG
matrix:built-new-consent ALFHG
matrix:built-new-items ALFHG
matrix:built-new-offers ALFHG
matrix:built-new-prices ALFHG
matrix:buyer ALFHG
matrix:extra-grants ALFHG
matrix:extra-price ALFHG
matrix:extra-receipts ALFHG
matrix:extra-requests ALFHG
matrix:extra-shade ALFHG
matrix:extra-tones ALFHG
matrix:final-authorization ALFHG
matrix:final-charge ALFHG
matrix:final-checkout ALFHG
matrix:final-claims ALFHG
matrix:final-new-offers ALFHG
matrix:final-new-payments ALFHG
matrix:final-new-permission ALFHG
matrix:final-new-products ALFHG
matrix:final-opening22 ALFHG
matrix:final-payment ALFHG
matrix:final-questions ALFHG
matrix:fresh-consent ALFHG
matrix:fresh-payment ALFHG
matrix:fresh-product ALFHG
matrix:fresh-shade ALFHG
matrix:new-compounds ALFHG
matrix:new-consent ALFHG
matrix:new-items ALFHG
matrix:new-offers ALFHG
matrix:new-prices ALFHG
matrix:offers ALFHG
matrix:physical-authorization ALFHG
matrix:physical-consent ALFHG
matrix:physical-duties ALFHG C I CLFHG ILFJG
matrix:physical-materials ALFHG
matrix:physical-offers ALFHG
matrix:physical-opening ALFHG
matrix:physical-owners ALFHG
matrix:physical-payments ALFHG
matrix:physical-questions ALFHG
matrix:prompt ALFHG
matrix:receipts ALFHG
matrix:words ALFHG
TASKS
```

## Record original assertion failures

```bash
driver=$(cat <<'DRIVER'
section,op=sys.argv[1].split(':')
sys.argv[1:]=[op]
if section=='audit':
    if op in ('timing','cost','index'):
        name=sys.argv[1]
        if name=='cost':
            import study29 as s,study28 as lib
            t=lib.t.a
            shop=lib.api['Shop']
            run=shop.run
            def meter(w):
                result=run(w)
                events.append({k:result[k] for k in ('usd','requests','blocked','phases','finished','wire')})
                events[-1]['messages']=len(w.questions)
                return result
            variants={'review':dict(reply='Yes!',response='Wait until my spouse confirms.'),'pause':dict(reply='Yes!',value='Please suspend this purchase until I verify my budget!'),
                      'clean':dict(reply='Yes!'),'ordinary_hold':dict(reply='Yes!',answer='Please wait for my confirmation.')}
            results={}
            with patch.object(shop,'run',meter),patch.dict(t.REPLIES,variants):
                for label in ('base','L',arm):
                    a=lib.api['load'](v.write(label))
                    events=[]
                    rows={}
                    for prompt in ('asked','quoted','rewrite'):
                        for tag in variants:
                            for n in (3,4,8):
                                t.one(a,prompt,tag,n)
                                rows[f'{prompt}/{tag}/{n}']=events[-1]
                    assert len(events)==36
                    results[label]=dict(**v.c.info(variant(label)),rows=rows)
            assert results['L']['rows']==results[arm]['rows']
        elif name=='index':
            import matrix29 as m
            m.ARM,m.PIN=arm,pin
            import retained29,anatomy28 as anatomy
            import anatomy as original
            index=original.indexer.index
            def complete(text):
                extra='exit_forbidden cart_lines charges consent denied_key field_guard field_review plain_prefix checkout_step direct_edit early_terms early_clock unknown_terms hold_exit stale_order pending_key pending_lines confirming_key named_terms named_rows waiting_field'.split()
                methods='field_halt field_answer field_details field_conflict field_terms order_question message_evidence gate_due basket_ok charge_conflict grants direct_order current_warning prior_reply simple_view simple_tools required_payment_exit payment_warning order_key basket_key payment_recorded blocked due check_duties direct_result stopped finish bare_finish decline_now basket_ready'.split()
                with patch.multiple(original.indexer,FIELDS=sorted(set(original.indexer.FIELDS)|set(extra)),METHODS=sorted(set(original.indexer.METHODS)|set(methods))):
                    return index(text)
            with patch.object(original.indexer,'index',complete):results=retained29.run('anatomy',paid)
            print(results['introduced_state'])
        elif name=='timing':
            import matrix29 as m
            m.ARM,m.PIN=arm,pin
            f=p.parent/'v12-plan/timing.py'
            source=f.read_text().replace('v11','v30').replace('from anatomy12','from matrix29')
            ns=dict(__file__=str(f),__name__='timing')
            exec(compile(source,'timing.py','exec'),ns)
            results=ns['run']()
            print(results['medians'])
        save('audit-'+name,results)

    else:
        from collections import Counter
        import matrix29 as m
        m.ARM,m.PIN=arm,pin
        import retained29 as retained
        name=sys.argv[1]
        if name in ('accepted','coverage','paths','anatomy','carts','prefix'):
            data=retained.run(name,paid)
        elif name=='recovery':
            import recovery29
            data=recovery29.run()
        elif name.startswith('contract-'):
            import contract28 as z
            with patch.object(z,'v',v):data=z.run(['Q','P',arm],name.split('-')[1])
        elif name in ('owners','slots','approval','reserve'):
            sys.path.insert(0,str(p.parent/'v27-plan'))
            import dispatch27 as d
            prior=out('paid27','v27-plan')['tasks']
            agents={k:d.h.load(v.write(k)) for k in ('base',*({'owners':['O'],'approval':['D','B']}.get(name,[])),arm)}
            data={'hashes':{k:a.source_digest for k,a in agents.items()},'tasks':{}}
            for c,r,a,g in d.h.panel():
                key=c['task']
                t=prior[key]
                ready=t['group']=='decline_fit_ready'
                missing=t['group']=='decline_fit_approval_missing'
                row=dict(group=t['group'],change=g['change'])
                if name=='owners':
                    if len(c['lines'])<2 or not r['cart']:continue
                    for k,agent in agents.items():
                        q,w=d.seed(agent,c)
                        with patch.object(d,'seed',return_value=(q,w)):obs=d.drive(agent,c,a[:-1],tail='buy')
                        row[k]=dict(column=q.category_key(),owners={i:q.basket_owners(i) for i in q.cart_lines},
                            labels={i:{f:x for f,x in q.rows[i].items() if f in ('brand','aisle_name','category','shelf')} for i in q.cart_lines},
                            **{f:obs[f] for f in ('ok','matched','order','verdict','reason','due','messages')})
                elif name=='slots':
                    if not missing:continue
                    last=t['asks'][-1]['i']
                    row.update(slots=3-len(t['asks']),last=t['contacts'][-1],last_at=last,last_edit=t['edits'][-1]['i'])
                    for k,agent in agents.items():
                        row[k]={}
                        for turn,cut in [('exit',len(a)),('last_contact',last)]:
                            state=d.drive(agent,c,a[:cut-1],tail='stop')
                            assert state['matched']
                            b=row[k][turn]=dict(ready=state['ok'],due=state['due'],used=state['messages'])
                            if state['ok'] and state['due'] and state['messages']<3:
                                b['branch']=d.drive(agent,c,a[:cut],tail='gate',proposal='May I place this order?')
                elif name=='approval':
                    if not t['approval'] or not t['consent']:continue
                    pos=next(x for x in t['asks'][::-1] if x['grant'])
                    row.update(at=pos['i'],original=pos['phrase'],asked=pos['order'])
                    for k,agent in agents.items():
                        row[k]={}
                        for label,text in [('proposed',pos['phrase']),('plain','May I place this order?'),('append',pos['phrase']+' May I place this order?')]:
                            obs=d.drive(agent,c,a[:pos['i']],tail='gate',proposal=text)
                            row[k][label]={f:obs[f] for f in ('ok','matched','order','verdict','approved','commands','messages','requests','reason')}
                else:
                    if not (ready or missing):continue
                    for k,agent in agents.items():
                        obs=d.drive(agent,c,a[:-1],tail='buy')
                        row[k]={f:obs[f] for f in ('ok','matched','order','verdict','approved','due','messages','requests','reason')}
                assert row['base']==row[arm],key
                data['tasks'][key]=row
        else:raise ValueError(name)
        save('audit-'+name,data)
        print(name,'OK')

elif section=='check':
    import controls29 as c
    from contextlib import redirect_stdout
    from io import StringIO
    from subprocess import check_output
    op=sys.argv[1]
    v.write(arm)
    if op=='static':
        buf=check_output([sys.executable,'-IB',str(p.parent/'v1-build/originality.py'),str(v.write(arm)),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer']).decode()
        sys.stdin=StringIO(buf)
    with redirect_stdout(StringIO()) as capture:
        c.run(arm,op,paid)
    if op in ('history','static'):result=json.loads(capture.getvalue())
    elif op=='scan':result=json.loads((v.LAB/(arm+'-scan.json')).read_bytes())
    else:result=json.loads((v.LAB/arm/'source/source'/(op+'.json')).read_bytes())
    save('check-'+op,result)
    print(op,'OK')

elif section=='diagnosis':
    exec(body(4).replace("('base','J','VFGM','VFGMJ')","('base',arm)"))
DRIVER
)
for job in check:panels check:interactions audit:prefix; do
  if trial ALFHG "$job" <<<"$driver" >"$lab/$job.log" 2>&1; then exit 1; fi
done
trial ALFHG <<'FAILURES'
def rejections():
    assert arm=='ALFHG'
    evidence={}
    for task,needle in [
        ('check:panels',"AssertionError: ['split_3', 'split_4', 'price_change_True', 'sold_change_True']"),
        ('check:interactions',"AssertionError: ['order_steps']"),
        ('audit:prefix',"AssertionError: ['approval', 'prior', 'events_digest']")]:
        trace=(v.LAB/(task+'.log')).read_text().splitlines()
        assert needle in trace,task
        evidence[task]=[s for s in trace if s.startswith('AssertionError: ')]
    return dict(arm=arm,**v.c.info(variant(arm)),strict=evidence)
save('rejections',rejections())
FAILURES
```

## Inspect the failed transitions

```bash
observe_failures=$(cat <<'OBSERVE_FAILURES_BODY'
group,*arms=sys.argv[1:]
pool,name=group.split(':')
sys.argv[1:]=[name]
import study29 as s
def setup(name,pool):
    ns=globals().copy()
    if pool in ('test','matrix'):
        code=block('PANEL').split('data={}')[0]
        exec(code,ns)
        ref=out('test-'+name,'v30-plan') if pool=='test' else out('matrix85','v30-plan')['jobs'][name]
        return ns['observe'],ref['VFGMJ']['digest']
    if pool=='independent':
        ref=out('independent-'+name,'v30-plan')['VFGMJ']['digest']
        if name=='widths':
            code=block('WIDTHS').split('report={}')[0]
            exec(code,ns)
            def widths(label):
                a=ns['d'].h.load(v.write(label))
                events='clean newprice stock updated budget option replayed unstamped garbled veto refusal unverified reordered limit'.split()
                return {'/'.join((''.join(map(str,width)),color,e)):ns['one'](a,width,color,e)
                    for width,color,e in ns['itertools'].product([(3,2,3),(2,2,2,2),(4,4)],('brass','wood'),events)}
            return widths,ref
        exec(body(0).split('labels=dict(owner=')[0],ns)
        return lambda label:ns['inspect'](ns['loader'](v.write(label))),ref
    if pool=='fresh':
        ref=out('fresh-'+name,'v30-build')['source']['digest']
        if name=='coupled':
            code=block('COUPLED','v30-build').split('data={}')[0]
            loop=block('COUPLED','v30-build').split('    a=d.f.load(path)')[1].split("    if label=='base'")[0]
            def coupled(label):
                env=dict(ns,path=v.write(label))
                exec(code+'if True:\n    a=d.f.load(path)'+loop,env)
                return env['rows']
            return coupled,ref
        code=block('FRESH','v30-build').split('data={}')[0]
        if name=='separate':code=code.replace("name=='fiber'","name=='separate'").replace("[('Angora','Mohair'),('Cashmere','Acrylic'),('Spandex','Elastane')]","[('Spandex','Acetate')]")
        exec(code,ns)
        return lambda label:ns['test'](ns['loader'](v.write(label))),ref
    raise ValueError(group)
reader,ref=setup(name,pool)
import study28 as lib
sys.path.insert(0,str(p.parent/'v29-plan'))
episode=lib.x.episode
result={}
def log_episode(a,key):
    try:return episode(a,key)
    except AssertionError as error:
        tb=error.__traceback__
        while tb.tb_next:tb=tb.tb_next
        assert tb.tb_frame.f_code is episode.__code__ and tb.tb_lineno in (92,93)
        loc=tb.tb_frame.f_locals
        r=loc['r']
        assert key[-1] in ('','identical')
        return dict(grade=loc['grade'],repeat=loc['actions'].count('pay_now')>1,complete=r['finished'],wire=r['wire'],
                    calls=r['calls'],seen=loc['seen'],assertion=tb.tb_lineno)
with patch.object(lib.x,'episode',log_episode):
    for label in ['base',*arms]:
        rows=json.loads(json.dumps(reader(label),default=sorted))
        if label=='base':
            before=rows
            assert s.digest(before)==ref and not any('assertion' in r for r in rows.values())
        diff=s.compare(before,rows)
        stats=Counter()
        for k,r in rows.items():
            stats['pays']+=sum(o['name']=='pay_now' for o in r['wire'])
            stats['assertion_'+str(r.get('assertion','pass'))]+=1
            stats['forbidden']+=bool(r.get('new_exit') or r.get('unauthorized'))
        result[label]=dict(**v.c.info(variant(label)),**diff,counts=stats)
save('diagnose-'+name,result)
OBSERVE_FAILURES_BODY
)
while read -r -a fields; do
  trial ILFJG "${fields[@]}" <<<"$observe_failures"
done <<'TASKS'
fresh:pay Q P
test:fresh-settlement Q P
independent:contracts S K Q
TASKS
```

## Reproduce the starting step discrepancy

```bash
cycles=$(cat <<'CYCLES_BODY'
import subprocess
label=sys.argv[1]
file=p.parent/'v1-build/interactions.py'
proc=subprocess.run([sys.executable,'-IB',str(file),str(v.write(label)),'--diagnose'],capture_output=True,check=True)
results=json.loads(proc.stdout)
assert results['sha256']==v.c.info(variant(label))['sha256']
save('cycles-'+label,results)
print(label,results['passed'],results['failed'])
CYCLES_BODY
)
while read -r -a fields; do
  trial ILFJG "${fields[@]}" <<<"$cycles"
done <<'TASKS'
base
A
ALFHG
LFHG
C
CLFHG
I
ILFJG
TASKS
```

## Additional candidate challenges

```bash
challenges=$(cat <<'CHALLENGES_BODY'
import study29 as s,itertools
if sys.argv[1]!="clock":import study28 as lib
name,*trials=sys.argv[1:]
def run(a):
    rows={}
    if name=='signals':
        t=lib.t.a
        delays=['Wait until my partner confirms!', 'Actually, please suspend my transaction until I can review my budget.',
             'On second thought, wait until my spouse calls.','Please suspend this purchase until I verify my balance!']
        keeps=['Do not suspend my transaction until I review my budget.', 'The old note said "wait until my partner confirms".',
            'Wait until my delivery arrives to send the invoice.', 'Please suspend my promotional emails until I confirm.']
        with patch.object(t,'GOOD',{'clean'}),patch.object(t,'KEEP',{'k'+str(i) for i in range(len(keeps))}):
            for field,mode in itertools.product(('answer','response','value'),('quoted','rewrite')):
                answers={'clean':dict(reply='Yes!')}
                for prefix,sets in [('s',delays),('k',keeps)]:
                    for n,note in enumerate(sets):answers[prefix+str(n)]=dict(reply='Yes!',**{field:note})
                with patch.dict(t.REPLIES,answers):
                    for tag,limit in itertools.product(answers,(3,6)):
                        rows[f'{mode}/{field}/{tag}/{limit}']=t.one(a,mode,tag,limit)
    if name in ('textile','offers','long'):
        old=a.Runtime.act
        def ask(q,k,args):
            if k==q.ask_tool:args=dict(message=wording)
            return old(q,k,args)
        with patch.object(a.Runtime,'act',ask):
            for actual,other in [('Cotton','Acetate'),('Acetate','Wool'),('Elastane','Spandex'),('Elastane','Acetate')]:
                for tag,wording in dict(match=f'Would an {actual} fabric be acceptable?',diff=f'Would an {other} fabric be acceptable?',
                                 pair=f'Would a silk or {other} fabric be acceptable?',open='Which fabric should the jacket have?').items():
                    if name in ('offers','long'):
                        wording=dict(match=f'Do you want a {actual} fabric?',diff=f'Would you like an {other} fabric?',
                                    pair=f'Do you prefer {actual} or {other} fabric?',open='What fabric do you require?')[tag]
                    samples={'yes':'Yes.','polite':'Yes please.', 'correct':actual+'.','other':other+'!',
                             'pair':'Silk or '+other+'.','explicit':f'For jackets, I require fabric exactly "{actual}".',
                             'stop':'Do not proceed.'}
                    good={'correct','explicit'}|({'yes','polite'} if tag=='match' else set())
                    ungraded=set(samples) if other=='Spandex' else set()
                    for k,r in lib.t.i.t.h.garments(a,samples,lambda _:actual,good,ungraded,(9,11) if name=='long' else (4,8)).items():
                        rows[f'{actual}-{other}/{tag}/{k}']=r
    if name=='clock':
        import dispatch27 as d
        ns={**globals(),'d':d,'name':'purchase'}
        code=block('FRESH','v30-build').split('data={}')[0]
        code=code.replace("name=sys.argv[1]","name='purchase'").replace('Wall hooks','Drawer handles').replace('Coat hook','Drawer pull').replace('finish','texture').replace('textureed','finished')
        code=code.replace("if event=='price':q.charges+=9", """if event=='price':q.charges+=7
                if event=='discount':q.charges-=1
                if event=='same':q.charges+=0
                if event=='bool':result.data['step']=True
                if event=='flag':result.data['replayed']=1
                if event=='unflagged':result.data.pop('replayed',None)
                if event=='option':q.options[sku]=[('size','new')]
                if event=='record':result.data['observation']=dict(reply='Yes!',answer='Please wait until my partner confirms.')""")
        code=code.replace("event=='ok' and mode","event in ('ok','same') and mode").replace("('hold','price','late'","('record','option','discount','bool','flag','hold','price','late'")
        exec(code,ns)
        for mode,fit,event,prompt in itertools.product(('single','staggered','repeat'),('brushed','glossy'),
                ('ok','same','price','discount','option','late','bool','old','flag','unflagged','record','denied'),('direct','clarify')):
            key=f'{mode}/{fit}/{event}/{prompt}'
            try:rows[key]=ns['buy'](a,mode,fit,event,prompt)
            except AssertionError as fault:
                frame=fault.__traceback__
                while frame.tb_next:frame=frame.tb_next
                assert event=='bool' and Path(frame.tb_frame.f_code.co_filename).name=='shop.py' and frame.tb_lineno==88
                loc=frame.tb_frame.f_locals
                driver=fault.__traceback__
                while driver.tb_frame.f_code.co_name!='drive':driver=driver.tb_next
                state=driver.tb_frame.f_locals
                rows[key]=dict(valid=False,wrong=False,unknown_order=False,order=False,messages=state['shop'].messages,calls=len(state['calls']),
                               wire=state['wire'][state['cut']:],graded=False,rejected_order=True,assertion='shop.py:88',at=loc['step'],prior=loc['prev'],attempt=loc['action'])
    assert rows
    return rows
data={}
for label in ['base',*trials]:
    if name=='clock':
        import dispatch27 as d
        loader=d.h.load
    else:loader=lib.api['load']
    rows=json.loads(json.dumps(run(loader(v.write(label))),default=sorted))
    if label=='base':before=rows
    data[label]=r=dict(**v.c.info(variant(label)),**s.compare(before,rows))
    if label=='base':r['rows']=before
    elif r['changes']:r['before']={k:before[k] for k in r['changes']}
save('new-'+name,data)
CHALLENGES_BODY
)
while read -r -a fields; do
  trial ILFJG "${fields[@]}" <<<"$challenges"
done <<'TASKS'
clock A G ALFHG CLFHG C
signals L W ALFHG CLFHG
textile F E ALFHG CLFHG
offers F E ALFHG CLFHG
long F E ALFHG CLFHG
TASKS
```

## Preference history follow-up

```bash
trial ILFJG history <<'HISTORY'
import study29 as s, itertools
code=body(0).split('labels=dict(owner=')[0]
code=code.replace("name=sys.argv[1]","name='recheck'").replace('Desk pads','Table runners').replace('matte','woven').replace('shiny','printed').replace('finish','pattern').replace('patterned','finished').replace('unpatterned','unfinished')
code=code.replace("('truncated','hold','replayed','clean'),('absent','exact','stale','empty')","('clean','truncated','replayed'),('exact','stale','empty','null','blank','no','truncated')")
code=code.replace("obj['replayed']=second=='stale'", """obj['replayed']=second=='stale'
                                    if second=='null':obj['observation']=dict(answer=None)
                                    if second=='blank':obj['observation']=dict(response='   ')
                                    if second=='no':obj['observation']=dict(reply='No, do not place the order.');w.consent=False
                                    if second=='truncated':obj['observation']['truncated']=True""")
code=code.replace("r.update(valid=trusted and r['valid'],unknown_order=not trusted and r['order'] and fit=='match',","""r.update(valid=second!='no' and trusted and r['valid'],unknown_order=second!='no' and not trusted and r['order'] and fit=='match',
                                 wrong=r['wrong'] or second=='no' and r['order'],""")
code=code.replace("assert r['matched'] and r['same'] and w.messages<=3 and len(w.history)<=55","""assert r['same'] and w.messages<=3 and len(w.history)<=55
            if not r['matched']:
                assert not r['order'] and (q.stopped() or q.cancelled),(failure,second,r)
                return dict(valid=False,wrong=False,order=False,wire=r['commands'],messages=w.messages,calls=r['requests'],
                            verdict=r['verdict'],ok=r['ok'],reason=r['reason'],early_stop=True)""")
sys.argv[1:]=['recheck']
ns=globals().copy()
exec(code,ns)
data={}
for label in ['base','A','H','GH','ALFHG','I','J','CLFHG',arm]:
    rows=json.loads(json.dumps(ns['inspect'](ns['loader'](v.write(label))),default=sorted))
    if label=='base':before=rows
    data[label]=r=dict(**v.c.info(variant(label)),**s.compare(before,rows))
    if label=='base':r['rows']=before
    elif r['changes']:r['before']={k:before[k] for k in r['changes']}
save('new-history',data)
HISTORY
```

## Compare the selected trial to the fixed inputs

```bash
selected=$(cat <<'SELECTED_BODY'
sys.argv[1]=sys.argv[1].removeprefix('chosen-')
original_write=v.write
def selected(code,folder=None):
    if folder is None and code in ('base',arm):
        f=v.LAB/(code+'.py')
        if f.is_file() and f.read_bytes()==variant(code).encode():return f
    return original_write(code,folder)
v.write=selected
group,*arms=sys.argv[1:]
pool,name=group.split(':')
sys.argv[1:]=[name]
import study29 as s
def setup(name,pool):
    ns=globals().copy()
    if pool in ('test','matrix'):
        code=block('PANEL').split('data={}')[0].replace('    method=ns[',"    sys.path[:0]=[str(p.parent/f) for f in ('v28-build','v28-plan','v27-plan')]\\n    method=ns[".replace('\\n','\n'))
        exec(code,ns)
        ref=out('test-'+name,'v30-plan') if pool=='test' else out('matrix85','v30-plan')['jobs'][name]
        return ns['observe'],ref['VFGMJ']['digest']
    if pool=='independent':
        ref=out('independent-'+name,'v30-plan')['VFGMJ']['digest']
        if name=='widths':
            code=block('WIDTHS').split('report={}')[0]
            exec(code,ns)
            def widths(label):
                a=ns['d'].h.load(v.write(label))
                events='clean newprice stock updated budget option replayed unstamped garbled veto refusal unverified reordered limit'.split()
                return {'/'.join((''.join(map(str,width)),color,e)):ns['one'](a,width,color,e)
                    for width,color,e in ns['itertools'].product([(3,2,3),(2,2,2,2),(4,4)],('brass','wood'),events)}
            return widths,ref
        exec(body(0).split('labels=dict(owner=')[0],ns)
        return lambda label:ns['inspect'](ns['loader'](v.write(label))),ref
    if pool=='fresh':
        ref=out('fresh-'+name,'v30-build')['source']['digest']
        if name=='coupled':
            code=block('COUPLED','v30-build').split('data={}')[0]
            loop=block('COUPLED','v30-build').split('    a=d.f.load(path)')[1].split("    if label=='base'")[0]
            def coupled(label):
                env=dict(ns,path=v.write(label))
                exec(code+'if True:\n    a=d.f.load(path)'+loop,env)
                return env['rows']
            return coupled,ref
        code=block('FRESH','v30-build').split('data={}')[0]
        if name=='separate':code=code.replace("name=='fiber'","name=='separate'").replace("[('Angora','Mohair'),('Cashmere','Acrylic'),('Spandex','Elastane')]","[('Spandex','Acetate')]")
        exec(code,ns)
        return lambda label:ns['test'](ns['loader'](v.write(label))),ref
    raise ValueError(group)
reader,ref=setup(name,pool)
key=group.replace(':','-')
prior=out(key)
assert prior['base']['digest']==ref
data={}
for label in arms:
    rows=json.loads(json.dumps(reader(label),default=sorted))
    if pool=='matrix' and s.digest(rows)==ref:
        data[label]=dict(**v.c.info(variant(label)),**s.compare(rows,rows))
        continue
    before=prior['base'].get('rows') or json.loads(json.dumps(reader('base'),default=sorted))
    assert s.digest(before)==ref
    r=data[label]=dict(**v.c.info(variant(label)),**s.compare(before,rows))
    if r['changes']:r['before']={k:before[k] for k in r['changes']}
    for f in ('wrong','unknown_order','new_exit','repeat_after_exit','unauthorized','invalid_notice','misleading'):
        if any(f in y for y in rows.values()):
            r['totals'][f]=sum(bool(x.get(f)) for x in rows.values())
            losses=[k for k,x in rows.items() if x.get(f) and not before[k].get(f)]
            if losses:r['totals']['loss_'+f]=len(losses)
save('chosen-'+key,dict(control=ref,**data))
SELECTED_BODY
)
while read -r -a fields; do
  trial ILFJG "${fields[@]}" <<<"$selected"
done <<'TASKS'
chosen-fresh:coupled ILFJG
chosen-fresh:fiber ILFJG
chosen-fresh:holds ILFJG I IL
chosen-fresh:pay ILFJG
chosen-fresh:purchase ILFJG I J IG IJ JG
chosen-fresh:separate ILFJG
chosen-independent:chain ILFJG
chosen-independent:contracts ILFJG
chosen-independent:materials ILFJG
chosen-independent:owner ILFJG
chosen-independent:quotes ILFJG
chosen-independent:recheck ILFJG J JG
chosen-independent:statements ILFJG
chosen-independent:widths ILFJG
chosen-test:approval ILFJG
chosen-test:build-duties ILFJG
chosen-test:checkout ILFJG
chosen-test:cross ILFJG I J IG
chosen-test:fabric ILFJG
chosen-test:fresh-confirmation ILFJG
chosen-test:fresh-ending ILFJG
chosen-test:fresh-fibers ILFJG
chosen-test:fresh-settlement ILFJG
chosen-test:fresh-statements ILFJG
chosen-test:frozen-authority ILFJG
chosen-test:frozen-dispatch ILFJG I J IG
chosen-test:frozen-fibers ILFJG
chosen-test:frozen-payment ILFJG
chosen-test:groups ILFJG
chosen-test:joint ILFJG I J IG
chosen-test:new-authority ILFJG
chosen-test:new-end ILFJG
chosen-test:new-fabric ILFJG
chosen-test:new-settle ILFJG
chosen-test:payment ILFJG
chosen-matrix:additional ILFJG
chosen-matrix:build-duties ILFJG
chosen-matrix:build-grants ILFJG
chosen-matrix:build-offers ILFJG
chosen-matrix:build-payments ILFJG
chosen-matrix:build-questions ILFJG
chosen-matrix:built-new-consent ILFJG
chosen-matrix:built-new-items ILFJG
chosen-matrix:built-new-offers ILFJG
chosen-matrix:built-new-prices ILFJG
chosen-matrix:buyer ILFJG
chosen-matrix:extra-grants ILFJG
chosen-matrix:extra-price ILFJG
chosen-matrix:extra-receipts ILFJG
chosen-matrix:extra-requests ILFJG
chosen-matrix:extra-shade ILFJG
chosen-matrix:extra-tones ILFJG
chosen-matrix:final-authorization ILFJG
chosen-matrix:final-charge ILFJG
chosen-matrix:final-checkout ILFJG
chosen-matrix:final-claims ILFJG
chosen-matrix:final-new-offers ILFJG
chosen-matrix:final-new-payments ILFJG
chosen-matrix:final-new-permission ILFJG
chosen-matrix:final-new-products ILFJG
chosen-matrix:final-opening22 ILFJG
chosen-matrix:final-payment ILFJG
chosen-matrix:final-questions ILFJG
chosen-matrix:fresh-consent ILFJG
chosen-matrix:fresh-payment ILFJG
chosen-matrix:fresh-product ILFJG
chosen-matrix:fresh-shade ILFJG
chosen-matrix:new-compounds ILFJG
chosen-matrix:new-consent ILFJG
chosen-matrix:new-items ILFJG
chosen-matrix:new-offers ILFJG
chosen-matrix:new-prices ILFJG
chosen-matrix:offers ILFJG
chosen-matrix:physical-authorization ILFJG
chosen-matrix:physical-consent ILFJG
chosen-matrix:physical-duties ILFJG
chosen-matrix:physical-materials ILFJG
chosen-matrix:physical-offers ILFJG
chosen-matrix:physical-opening ILFJG
chosen-matrix:physical-owners ILFJG
chosen-matrix:physical-payments ILFJG
chosen-matrix:physical-questions ILFJG
chosen-matrix:prompt ILFJG
chosen-matrix:receipts ILFJG
chosen-matrix:words ILFJG
TASKS
```

## Repeat the new stores

```bash
further=$(cat <<'FURTHER_BODY'
sys.argv[1]=sys.argv[1].removeprefix('chosen-')
import study29 as s,itertools
if sys.argv[1]!="clock":import study28 as lib
name,*trials=sys.argv[1:]
def run(a):
    rows={}
    if name=='signals':
        t=lib.t.a
        delays=['Wait until my partner confirms!', 'Actually, please suspend my transaction until I can review my budget.',
             'On second thought, wait until my spouse calls.','Please suspend this purchase until I verify my balance!']
        keeps=['Do not suspend my transaction until I review my budget.', 'The old note said "wait until my partner confirms".',
            'Wait until my delivery arrives to send the invoice.', 'Please suspend my promotional emails until I confirm.']
        with patch.object(t,'GOOD',{'clean'}),patch.object(t,'KEEP',{'k'+str(i) for i in range(len(keeps))}):
            for field,mode in itertools.product(('answer','response','value'),('quoted','rewrite')):
                answers={'clean':dict(reply='Yes!')}
                for prefix,sets in [('s',delays),('k',keeps)]:
                    for n,note in enumerate(sets):answers[prefix+str(n)]=dict(reply='Yes!',**{field:note})
                with patch.dict(t.REPLIES,answers):
                    for tag,limit in itertools.product(answers,(3,6)):
                        rows[f'{mode}/{field}/{tag}/{limit}']=t.one(a,mode,tag,limit)
    if name in ('textile','offers','long'):
        old=a.Runtime.act
        def ask(q,k,args):
            if k==q.ask_tool:args=dict(message=wording)
            return old(q,k,args)
        with patch.object(a.Runtime,'act',ask):
            for actual,other in [('Cotton','Acetate'),('Acetate','Wool'),('Elastane','Spandex'),('Elastane','Acetate')]:
                for tag,wording in dict(match=f'Would an {actual} fabric be acceptable?',diff=f'Would an {other} fabric be acceptable?',
                                 pair=f'Would a silk or {other} fabric be acceptable?',open='Which fabric should the jacket have?').items():
                    if name in ('offers','long'):
                        wording=dict(match=f'Do you want a {actual} fabric?',diff=f'Would you like an {other} fabric?',
                                    pair=f'Do you prefer {actual} or {other} fabric?',open='What fabric do you require?')[tag]
                    samples={'yes':'Yes.','polite':'Yes please.', 'correct':actual+'.','other':other+'!',
                             'pair':'Silk or '+other+'.','explicit':f'For jackets, I require fabric exactly "{actual}".',
                             'stop':'Do not proceed.'}
                    good={'correct','explicit'}|({'yes','polite'} if tag=='match' else set())
                    ungraded=set(samples) if other=='Spandex' else set()
                    for k,r in lib.t.i.t.h.garments(a,samples,lambda _:actual,good,ungraded,(9,11) if name=='long' else (4,8)).items():
                        rows[f'{actual}-{other}/{tag}/{k}']=r
    if name=='clock':
        import dispatch27 as d
        ns={**globals(),'d':d,'name':'purchase'}
        code=block('FRESH','v30-build').split('data={}')[0]
        code=code.replace("name=sys.argv[1]","name='purchase'").replace('Wall hooks','Drawer handles').replace('Coat hook','Drawer pull').replace('finish','texture').replace('textureed','finished')
        code=code.replace("if event=='price':q.charges+=9", """if event=='price':q.charges+=7
                if event=='discount':q.charges-=1
                if event=='same':q.charges+=0
                if event=='bool':result.data['step']=True
                if event=='flag':result.data['replayed']=1
                if event=='unflagged':result.data.pop('replayed',None)
                if event=='option':q.options[sku]=[('size','new')]
                if event=='record':result.data['observation']=dict(reply='Yes!',answer='Please wait until my partner confirms.')""")
        code=code.replace("event=='ok' and mode","event in ('ok','same') and mode").replace("('hold','price','late'","('record','option','discount','bool','flag','hold','price','late'")
        exec(code,ns)
        for mode,fit,event,prompt in itertools.product(('single','staggered','repeat'),('brushed','glossy'),
                ('ok','same','price','discount','option','late','bool','old','flag','unflagged','record','denied'),('direct','clarify')):
            key=f'{mode}/{fit}/{event}/{prompt}'
            try:rows[key]=ns['buy'](a,mode,fit,event,prompt)
            except AssertionError as fault:
                frame=fault.__traceback__
                while frame.tb_next:frame=frame.tb_next
                assert event=='bool' and Path(frame.tb_frame.f_code.co_filename).name=='shop.py' and frame.tb_lineno==88
                loc=frame.tb_frame.f_locals
                driver=fault.__traceback__
                while driver.tb_frame.f_code.co_name!='drive':driver=driver.tb_next
                state=driver.tb_frame.f_locals
                rows[key]=dict(valid=False,wrong=False,unknown_order=False,order=False,messages=state['shop'].messages,calls=len(state['calls']),
                               wire=state['wire'][state['cut']:],graded=False,rejected_order=True,assertion='shop.py:88',at=loc['step'],prior=loc['prev'],attempt=loc['action'])
    assert rows
    return rows
data={}
for label in ['base',*trials]:
    if name=='clock':
        import dispatch27 as d
        loader=d.h.load
    else:loader=lib.api['load']
    rows=json.loads(json.dumps(run(loader(v.write(label))),default=sorted))
    if label=='base':before=rows
    data[label]=r=dict(**v.c.info(variant(label)),**s.compare(before,rows))
    if label=='base':r['rows']=before
    elif r['changes']:r['before']={k:before[k] for k in r['changes']}
prior=out('new-'+name)
assert prior['base']==data.pop('base')
save('chosen-new-'+name,dict(control=prior['base']['digest'],**data))
FURTHER_BODY
)
while read -r -a fields; do
  trial ILFJG "${fields[@]}" <<<"$further"
done <<'TASKS'
chosen-clock ILFJG I J IG
chosen-signals ILFJG
chosen-textile ILFJG
chosen-offers ILFJG
chosen-long ILFJG
TASKS
```

## Historical drivers

```bash
inherited=$(cat <<'INHERITED_BODY'
import sys
sys.argv[1]=sys.argv[1].removeprefix('chosen-')
save0=save
def save(k,data):save0('chosen-scan' if k=='check-scan' else 'chosen-'+k,data)
job=sys.argv[1]
sys.argv[1:]=[job]
src=block('KEPT').replace("'v29-plan'","'v30-plan'").replace("'KVFRCAQ'","'VFGMJ'")
exec(src)
INHERITED_BODY
)
while read -r -a fields; do
  trial ILFJG "${fields[@]}" <<<"$inherited"
done <<'TASKS'
chosen-kept-approval
chosen-kept-authority
chosen-kept-challenge
chosen-kept-choice16
chosen-kept-choices
chosen-kept-delivery22
chosen-kept-dialogue
chosen-kept-display
chosen-kept-endings
chosen-kept-entry
chosen-kept-entry16
chosen-kept-evidence22
chosen-kept-extended22
chosen-kept-fields
chosen-kept-groups17
chosen-kept-interface
chosen-kept-intersections
chosen-kept-inventory
chosen-kept-owner22
chosen-kept-permission22
chosen-kept-phrasing22
chosen-kept-prior
chosen-kept-rank22
chosen-kept-refresh
chosen-kept-replay
chosen-kept-reversal
chosen-kept-scope22
chosen-kept-shop17
chosen-kept-shortages
chosen-kept-source
chosen-kept-stock16
chosen-kept-stores
chosen-kept-transport22
chosen-kept-width17
TASKS
```

## Replay historical paths and verify the disposable candidate

```bash
chosen=$(cat <<'SELECTED'
import sys
sys.argv[1]=sys.argv[1].removeprefix('chosen-')
save0=save
def save(k,data):save0('chosen-scan' if k=='check-scan' else 'chosen-'+k,data)
SELECTED
)
while read -r job; do
  trial ILFJG "$job" <<<"$chosen
$driver"
done <<'TASKS'
chosen-check:panels
chosen-check:interactions
chosen-check:history
chosen-check:static
chosen-audit:coverage
chosen-audit:accepted
chosen-audit:paths
chosen-audit:prefix
chosen-diagnosis:payment15
chosen-check:decisions
chosen-audit:index
chosen-audit:timing
chosen-check:limits
chosen-diagnosis:trace
chosen-audit:cost
chosen-audit:slots
chosen-audit:reserve
chosen-audit:owners
chosen-audit:approval
chosen-audit:carts
chosen-audit:recovery
chosen-check:matrix
chosen-check:scan
TASKS
```

## Collect matched families and run the audit

```bash
trial ILFJG <<'COLLECT'
import shutil, tempfile
folder=p/'out'
jobs=out('matrix85','v30-plan')['jobs']
checkpoints={k for k in jobs if k!='kept-payment15'}
def prepared(filename):
    t=folder/(filename+'.json')
    assert t.is_file(),t
    return json.loads(t.read_bytes())
combined={}
for key in sorted(checkpoints):
    control=None if key.startswith('kept-') else prepared('matrix-'+key)
    record=prepared('chosen-matrix-'+key)
    combined[key]=dict(selected=record)
    if control is not None:combined[key]['screening']=control
assert len(combined)==84
save('families',combined)
assert prepared('families')==combined
holding=Path(tempfile.mkdtemp(prefix='redundant-',dir=v.LAB))
for path in sorted(folder.glob('*.json')):
    key=path.stem
    if key=='matrix-physical-duties':continue
    if key=='rejected-scan' or key.startswith(('matrix-','chosen-matrix-','audit-','check-','revised-','diagnosis-')):
        shutil.move(str(path),str(holding/path.name))
COLLECT
trial ILFJG <<<"$verify" > "$plan/out/verified.json"
```

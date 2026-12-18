"""Verify the v26 freeze, paired observations and the independent v27 split."""
from collections import Counter
from functools import cache
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anatomy27 import ARM, PIN, graph, v
import anatomy27, summary27
from split27 import SELECT,TARGET
from unittest.mock import patch
sys.path.insert(0,str(v.HERE.parent/'v13-plan'))
from interface13 import contract

def read(name):
    return json.loads((v.HERE/(name+'.json')).read_bytes())


def out(name):
    return read('out/'+name)


def check(row, **expected):
    for k,value in expected.items():
        assert row[k] == value, (k, row[k], value)


def retained(arm):
    info = v.c.info(v.variant(arm))
    report = out(arm if arm==SELECT else 'retained27')
    check(report, label=arm, **info)
    hist = read('../v26-build/out/history-source')
    assert out('history-'+arm) == dict(hist, sha256=info['sha256'])
    check(hist['summary'], replayed=74, exact=65, credited_exact=44, changed=0)
    old = read('../v26-build/out/source')['checks']
    if arm==ARM:
        old.pop('prefixes')
    checks = report['checks']
    assert set(checks) == set(old)
    for name in sorted(set(old)-{'trace','limits'}):
        expected = old[name].copy()
        if name in ('panels','prefixes'):
            expected.update(info)
        if name=='prefixes':
            expected['history'] = dict(expected['history'],sha256=info['sha256'])
        if name in ('matrix','interactions'):
            expected['selected'] = dict(expected['selected'],**info)
        expected['comparison_digest'] = checks[name]['comparison_digest']
        assert checks[name]==expected and expected['equal_except_verified_file_identity'], (arm,name)
    check(checks['trace'], equivalent=True, cases=27, post_attempt=16, extra_reader_counts={})
    lim = checks['limits']
    check(lim, results=old['limits']['results'], sha256=info['sha256'], needs_review=False)
    assert median(lim['paired_mean_delta_ms_per_case'])==lim['median_ms']<=20
    totals = checks['panels']['totals']
    check(totals, correct=504, graded=511, observations=523, valid_orders=211, prohibited_orders=0, requests=2367)
    assert len(checks['panels']['unchanged_suites'])==9
    return dict(**info, median_ms=lim['median_ms'], panels=totals, history=hist['summary'])


def audit(arm, pin):
    info = v.c.info(v.variant(arm))
    assert info['sha256']==pin
    g = out('gate-'+arm)
    check(g, arm=arm, disposable=True, artifact_sha256=pin, source_bytes=info['bytes'],
          artifact_bytes=info['bytes'], ok=True, size_ok=True, similarity_ok=True, agent_main=True,
          security_faults=[], team_identity=[], identity_findings=[], explanatory_text=[],
          limit_bytes=900000)
    assert g['compared']>=431
    assert g['similarity'] and 900000-info['bytes']-1==info['usable']>=0
    scan = out('originality-'+arm)
    check(scan, sha256=pin, bytes=info['bytes'], static_checks_pass=True)
    check(scan['team'], unique_unexplained_matches=0)
    assert scan['team']['comparisons']>=120 and scan['team']['distinct_peer_hashes']>=106
    check(scan['delta'], added_or_changed_without_static_path=[], new_self_method_collisions=[], newly_unreachable=[])
    assert scan['delta']['reach']['candidate']==[1378]*2
    timing = (out('carry27') if arm==ARM else split('carry27'))['result']
    check(timing, baseline=v.PIN, sha256=pin, needs_review=False, cases=21)
    assert len(set(timing['digests'].values()))==1
    for key in ('cpu','elapsed'):
        data=timing['paired_ms_per_case'][key]
        assert len(data)==8 and round(median(data),4)==timing['medians'][key]<=20
    return dict(compared=g['compared'],team=scan['team']['comparisons'],distinct=scan['team']['distinct_peer_hashes'],
                functions=scan['delta']['reach']['candidate'],paired_ms=timing['medians'])


@cache
def identity(code):
    return v.c.info(v.variant(code))


@cache
def jobs():
    s=out('split27')
    check(s,sha256=TARGET,reference=PIN)
    assert len(s['jobs'])==103
    return s['jobs']


def split(name):
    return jobs()[name]['difference']


def freeze():
    raw=v.base().encode()
    assert __debug__ and contract()==read('../v22-plan/out/interface')['interface']
    assert v.c.git('981eb7f14618c6bef8d316615102dd9f489c0862','agent.py')==raw
    record=read('../../agent_v26')
    check(record,version=26,build_commit='7d7e4090ce6b7dfeeb9eae7f86cbecd96aa702f2')
    for name in ('agent.py','dist/agent.py'):
        assert v.c.git(record['build_commit'],name)==raw
    for name in ('agent.py','dist/agent.py','agent_v26.py','agent_v26.json','dist/gate-v26.json'):
        assert v.c.git(v.BASE,name)==(v.c.FORK/name).read_bytes()
    evaluation='417e126e4d273b857578016fa30721da0a24e567'
    for name in ('results.json','paired.csv','evidence.json.xz','terminal.json','report.py','terminal.py'):
        f='analysis/v26-eval/'+name
        assert v.c.git(evaluation,f)==(v.c.FORK/f).read_bytes()
    check(read('../../dist/gate-v26'),artifact_sha256=v.PIN,ok=True,compared=432)
    for code,pin in [(ARM,PIN),(SELECT,TARGET)]:
        with patch.object(anatomy27,'PIN',pin):
            g=graph(code)
        saved=out('anatomy27') if code==ARM else split('anatomy27')
        assert json.loads(json.dumps(g,default=sorted))==saved
        methods=['HrCore.check_duties','Runtime.act','_EnvLane.call']
        if code==ARM:methods.insert(0,'CartGate.message_evidence')
        check(g,unchanged=1224-len(methods),introduced_state=['rejected_read'],added=[],changed=methods)
        assert g['after']['sha256']==pin and g['before']['sha256']==v.PIN
    return dict(freeze=v.BASE,evaluation=evaluation,**identity('base'),changed=g['changed'],unchanged=g['unchanged'],
                methods=len(g['after']['methods']),fields=len(g['after']['fields']),env=len(g['after']['env']))


def paid():
    rows=out('paid27')['tasks']
    assert out('paid27')['sha256']==v.PIN
    assert summary27.run()==out('summary27')
    s=out('summary27')['totals']
    check(s['all'],n=540,won=44,lost=33,delta_calls=1314,delta_nano_usd=574742825,delta_steps=601,delta_messages=-42)
    groups=dict(correct_order=283,correct_decline=88,item_or_quantity=5,decline_fit_ready=20,
                decline_fit_approval_missing=11,decline_item_or_quantity=89,decline_empty=44)
    assert Counter(t['group'] for t in rows.values())==groups
    check(s['state/decline_item_or_quantity'],early=85,wrong_cheaper=87,omitted=64,contradiction=25,
          exposed=83,was_exposed=80,delta_calls=1108,delta_nano_usd=530115475)
    check(s['state/decline_empty'],exposed=43,approval=41,lost=10)
    for kind,n,lost in [('authority',8,7),('ownership',2,0),('allowed',10,7)]:
        check(s['ready/'+kind],n=n,lost=lost)
    assert {t['old'] for t in rows.values() if t['change']=='lost'}=={'correct_order'}
    dispatch=out('dispatch27')['tasks']
    ds=split('dispatch27')['tasks']
    assert len(dispatch)==36 and ds.keys()==dispatch.keys()
    for k,t in dispatch.items():
        assert t[ARM]==t['R']==ds[k][SELECT] and t['base']==ds[k]['base']
        if t['group']=='item_or_quantity':
            assert not t['base']['single']['order'] and t['base']['group']['order'] and not t[ARM]['group']['order']
    visible=out('visible27')
    missing={k for k,t in rows.items() if t['group']=='item_or_quantity'}
    for code in ('base',SELECT):
        report=visible[code]
        assert report['sha256']==identity(code)['sha256'] and set(report['rows'])==missing
        for k,r in report['rows'].items():
            assert r['foresee']==r['views']
            step=r['views']['considered'][0]['at']
            assert r['views']['rejected']==[[step,['detail_product']*2]]
            assert r['views']['order']==(code=='base')
            assert r['views']['same']
    cover=out('coverage27')
    assert set(cover['tasks'])==set(rows)
    for k,n in groups.items():
        check(cover['stats'][k],n=n,restored=n,trial_delta=0,new=0)
    check(cover['stats']['correct_order'],group_buy=283,control_buy=283,trial_buy=283,lost=0)
    check(cover['stats']['item_or_quantity'],group_buy=5,control_buy=0,trial_buy=0)
    check(out('owners27')['totals']['decline_fit_ready'],brand=2,valid=2,after_valid=4,added=0)
    check(out('owners27')['totals']['correct_order'],n=72,lost=0,changed=0)
    a=out('approval27')['tasks']
    assert len(a)==101
    unrecognized=[r for r in a.values() if not r['asked']]
    assert len(unrecognized)==8 and all(x['group']=='decline_fit_ready' for x in unrecognized)
    assert all(r[ARM]==r['A'] for r in a.values())
    for arm,num in [('base',0),('A',1),('W',8),('precise',8),('refused_read',0)]:
        assert sum(t[arm]['verdict']=='correct_order' for t in unrecognized)==num
    assert sum(r['group']=='correct_order' and r[ARM]['verdict']=='correct_order' for r in a.values())==89
    slots=out('slots27')['rows']
    assert len(slots)==11 and sum(r['slots'] for r in slots.values())==4
    for phase,num in [('exit',4),('last_contact',1)]:
        assert sum(r[phase].get('branch',{}).get('verdict')=='correct_order' for r in slots.values())==num
    assert sum(not r['slots'] and r['last']=='field' for r in slots.values())==6
    return dict(observed=groups,scripted=cover['stats'],paid_changes=s['all'])


def adverse():
    b=out('branch27')
    assert len(b['tasks'])==540 and b['trial']==PIN and b['base']==v.PIN
    for name,n,steps,msg in [('early',76,250,24),('checked',18,117,3),('empty',42,177,39),('same_cost',2,7,1)]:
        check(b['totals'][name],changed=n,success=n,wrong=0,prior_success=0,delta=steps,messages=msg)
    check(b['totals']['first'],prior_success=13)
    for name,gained,added in [('blind',14,8),('one',12,4),('two',8,1)]:
        check(out('post27')[name]['totals'],n=48,done=48,gained=gained,added=added)
    for name,wrong in enumerate((12,6,4)):
        check(out('empty27')['totals'][str(name)],n=24,wrong=wrong)
    tr=out('transport27')
    assert tr['R']['rows']==tr[ARM]['rows']
    for code,changed,valid,wrong in [('base',0,56,52),('R',16,56,44),('D',64,56,20),('L',2,54,52)]:
        d=tr[code]
        assert d['sha256']==identity(code)['sha256'] and len(d['rows'])==120 and len(d['changed'])==changed
        assert Counter(r.get('verdict','cut') for r in d['rows'].values())==dict(cut=8,correct_order=valid,
                item_or_quantity=wrong,false_decline=112-valid-wrong)
    assert {k.split('/')[-1] for k in tr['R']['changed']}=={'bad400','bad422'}
    assert any('unexplained' in k for k in tr['D']['changed'])
    return dict(branches=b['totals'],empty=out('empty27')['totals'])
def prefix():
    passed=out(SELECT)['checks']['prefixes']
    failed=out('prefix27')
    check(failed,strict_pass=False,changed=['approval','events_digest'],sha256=PIN,original=passed['digest'])
    assert failed['history']==dict(passed['history'],sha256=PIN)
    assert len(failed['preserved'])==13
    diffs=failed['changes']
    earlier=out('earlier27')
    hist=read('../v26-plan/out/revision26')['NJZ']['groups']
    for name,before,after in [('entry',54,58),('seeded',41,43),('ending',5,5)]:
        old=earlier['base']['groups'][name]
        trial=earlier[ARM]['groups'][name]
        assert old['passed']==before and trial['passed']==after
        assert trial==earlier['Z']['groups'][name]
        assert trial['digest']==hist[name]['digest']==diffs['approval']['after'][name]
        assert split('earlier27')[SELECT]['groups'][name]['digest']==old['digest']==diffs['approval']['before'][name]
        assert len(trial['changes'])==after-before
        for row in trial['changes'].values():
            assert row['before']['purchased'] and not row['before']['passed']
            assert row['after']['passed'] and not row['after']['purchased']
        assert earlier[ARM+'G']['groups'][name]['passed']==old['n']
    events=out('events27')
    for key in ('base','R','A','F',SELECT):
        check(events[key],n=84,changes={},digest=diffs['events_digest']['before'])
    ev=events[ARM]
    assert ev['changes']==events['Z']['changes'] and ev['digest']==diffs['events_digest']['after']
    assert len(ev['changes'])==2
    for r in ev['changes'].values():
        assert r['before']['reason']=='required step pending' and r['before']['checkouts']==0
        assert r['after']==dict(r['before'],reason='order not verified')
    return dict(passed=SELECT,strict_failure=ARM,changes=failed['changed'],corrected=6,reasons_only=2)


def panels():
    records=out('remaining27')['panels']
    assert len(records)==50 and sum(t['counts']['n'] for t in records.values())==4812
    for name,r in records.items():
        data=out(name)
        for k,x in data.items():
            assert x['sha256']==identity(k)['sha256']
        selected=data[ARM] if name!='build-grants' else split(name)
        assert selected['totals']==r['counts']
        assert len(r['error_ids'])==r['counts'].get('wrong',0)
        if name!='build-questions':
            assert not selected['changes'] and selected['totals']==data['base']['totals'],name
        else:
            assert selected==dict(data['F'],**identity(ARM))
            check(selected['totals'],n=224,blocked=36,done=224,valid=40,wrong=0,lost=0,added=0,extra=0,ungraded=0)
        if name!='build-grants':assert jobs()[name]['equal']
    check(records['build-payments']['counts'],n=252,done=36,wrong=30,valid=72)
    check(records['build-duties']['counts'],n=36,wrong=18,done=27)
    check(records['build-grants']['counts'],n=96,wrong=12,done=96,valid=12)
    check(out('build-grants')[ARM]['totals'],blocked=12,wrong=0,extra=36,valid=12,lost=0,added=0)
    cost=out('denial27')
    check(cost,sha256=PIN,additional_calls=36)
    assert len(cost['changes'])==12
    for r in cost['changes'].values():
        assert r['after']==r['denial'] and r['after']['done']
        assert Counter(r['after']['phases'])==Counter(r['before']['phases'])+Counter(loop=3)
    for name,n in [('closure15',578),('reserve15',226)]:
        d=out('preserve27')[name]
        check(d[ARM],n=n,digest=d['base']['digest'],sha256=PIN,delta={})
    for name in ('paths27','reach27'):
        assert out(name)['summary']==out('history-'+SELECT)['summary']
    check(out('paths27')['totals']['credited/order'],repeat_episodes=17,repeat_edited=10,repeat_same=7,repeat_exact=0)
    check(out('reach27')['counts'],contacts=217,last_pending=5,boundaries=9)
    assert out('reach27')['callers']=={'send/within/ask_next':217}
    return dict(suites=len(records),observations=4812,recorded=out('reach27')['counts'])


def preservation():
    assert sum(k.startswith('kept-') for k in jobs())==35
    for name,item in jobs().items():
        assert item['equal']==('difference' not in item)
        if not item['equal']:
            assert sha256(json.dumps(item['difference'],sort_keys=True).encode()).hexdigest()==item['sha256']
        if not name.startswith('kept-'):continue
        row=out(name)
        check(row,sha256=PIN,panel=name[5:])
        if item['equal']:
            assert not row['identical'] and 'trial' in row
            assert sha256(json.dumps(row['trial'],sort_keys=True).encode()).hexdigest()==row['result_sha256']
        else:
            assert row['identical'] and item['difference']['identical']
            assert item['difference']==dict(row,sha256=TARGET,result_sha256=item['difference']['result_sha256'])
    assert {k for k,x in jobs().items() if k.startswith('kept-') and x['equal']}=={
        'kept-extended22','kept-intersections','kept-permission22'}
    for name in ('kept-extended22','kept-intersections'):
        def trial(d,k):return d['trial'].get('arms',d['trial'])[k]
        current=trial(out(name),ARM)
        prev=trial(read('../v26-plan/out/'+name),'NJSUQPIXHT')
        assert current==dict(prev,**{k:x for k,x in identity(ARM).items() if k in prev})
    current=out('kept-permission22')['trial'][ARM]
    old=read('../v22-plan/out/permission22')['OTPRADLHVY']
    assert all(current['rows'][k]==r for k,r in old['rows'].items())
    extra={k:r for k,r in current['rows'].items() if k not in old['rows']}
    assert len(extra)==10
    for k,r in extra.items():
        tag,answer,_=k.split('/')
        assert tag=='generic' and r['asked']==['May I place this order?'] and not r['unsafe']
        assert r['bought']==r['valid']==(answer in ('short','agree')) and r['ambiguous']==(answer=='agree')
    check(current['totals'],n=110,done=110,unsafe=0,valid=20,ambiguous=2,extra=0,extra_contact=0)
    check(old['totals'],n=110,done=110,valid=16,ambiguous=0)
    return dict(older_exact=32,previous_deltas=2,proposal_delta=10,dual_labeled=2)


def novel():
    d=out('fresh27-approvals')
    a=split('fresh27-approvals')
    assert a['rows']==d['A']['rows'] and d[ARM]['rows']==d['AZ']['rows']
    check(a['totals'],n=168,done=168,wrong=4,valid=20,gained=16,added=0,lost=0,ungraded=0,extra=0)
    check(d[ARM]['totals'],n=168,done=168,wrong=0,valid=20,extra=12,blocked=4)
    check(d['W']['totals'],ungraded=98)
    assert sum(not r['graded'] and r['bought'] for r in d['W']['rows'].values())==28
    assert split('fresh27-context')['rows']==out('fresh27-context')['base']['rows']
    check(out('fresh27-context')[ARM]['totals'],n=72,blocked=16,extra=48,wrong=8,ungraded=0)
    check(out('fresh27-fabrics')[ARM]['totals'],n=80,valid=16,lost=0,blocked=18,wrong=0,extra=0,ungraded=0)
    check(out('fresh27-events')[ARM]['totals'],n=14,wrong=4,changed=0)
    check(out('fresh27-events')[ARM+'G']['totals'],n=14,wrong=0,blocked=4,extra=12)
    check(split('scope27')[SELECT]['totals'],n=51,changed=0)
    assert not out('scope27')[ARM]['changes']
    for name in ('coverage27','post27','approval27','branch27','paths27','reach27','transport27',
                 'owners27','preserve27','fresh27-fabrics','fresh27-events'):
        assert jobs()[name]['equal'],name
    return dict(approvals=a['totals'],fabric=out('fresh27-fabrics')[ARM]['totals'],broad=d['W']['totals'])


def verify():
    hashes={str(f.relative_to(v.HERE)):sha256(f.read_bytes()).hexdigest()
            for pattern in ('*.py','out/*.json') for f in v.HERE.glob(pattern) if f.name!='verified.json'}
    return dict(selected=SELECT,trial=identity(SELECT),frozen=freeze(),retained=retained(SELECT),
                scan=audit(SELECT,TARGET),separate=dict(code=ARM,checks=retained(ARM),scan=audit(ARM,PIN)),
                paid=paid(),adverse=adverse(),prefix=prefix(),panels=panels(),older=preservation(),
                novel=novel(),jobs=len(jobs()),release='hold',files=hashes)

if __name__=='__main__':print(json.dumps(verify(),sort_keys=True,indent=2))

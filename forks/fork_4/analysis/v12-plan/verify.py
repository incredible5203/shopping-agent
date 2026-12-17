"""Verify the frozen baseline, trial identities, rejection evidence and preservation gates."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anatomy12 import ARM, FREEZE, PIN, graph, v

SOURCE = '9d7825549c6f119b48d1af4eb922d79c1977d7fa'


def read(name):
    return v.c.read(v.HERE/(name+'.json'))


def check(row, **values):
    for k, expected in values.items():
        assert row[k] == expected, (k, row[k], expected)


def identity():
    base = v.base().encode()
    assert v.c.git(SOURCE,'agent.py') == base == v.c.git(FREEZE,'agent_v11.py')
    for path in ('agent.py','dist/agent.py'):
        assert v.c.git(FREEZE,path) == base == v.c.git('5cc2794cb2665d91fdb53fc29f2acbb8caddb561',path)
    for path in ('agent_v11.py','agent_v11.json','dist/gate-v11.json'):
        assert v.c.git(FREEZE,path) == (v.c.FORK/path).read_bytes()
    record = read('../../agent_v11')
    check(record, version=11, build_commit='5cc2794cb2665d91fdb53fc29f2acbb8caddb561', paid_evaluations=[], submissions=[])
    check(record['source'], sha256=v.PIN, same_bytes_as_artifact=True)
    check(record['artifact'], sha256=v.PIN, bytes=len(base))
    gate = read('../../dist/gate-v11')
    assert gate == read('../v11-build/out/build')
    check(gate, compared=406, ok=True, artifact_sha256=v.PIN)
    assert json.loads(json.dumps(graph(),default=sorted)) == read('out/dependencies')
    arm = ARM
    info = v.c.info(v.variant(arm))
    g = read('out/gate-'+arm)
    check(g, arm=arm, disposable=True, artifact_sha256=info['sha256'], source_bytes=info['bytes'],
          artifact_bytes=info['bytes'], ok=True, size_ok=True, similarity_ok=True, agent_main=True,
          security_faults=[], team_identity=[], identity_findings=[], explanatory_text=[])
    assert g['similarity'] and g['compared'] == 407
    scan = read('out/originality-'+arm)
    check(scan, sha256=info['sha256'], bytes=info['bytes'], static_checks_pass=True)
    check(scan['team'], unique_unexplained_matches=0)
    check(scan['delta'], added_or_changed_without_static_path=[], new_self_method_collisions=[], newly_unreachable=[])
    check(scan['team'], comparisons=97, distinct_peer_hashes=83)
    assert scan['delta']['reach']['candidate']==[1360,1360]
    return dict(control=v.PIN, freeze=FREEZE, **info, shared=g['compared'], peer_records=scan['team']['comparisons'])


def retained():
    old = read('../v11-build/out/source')
    history = read('../v11-build/out/history-source')
    arm = ARM
    report = read('out/'+arm)
    info = v.c.info(v.variant(arm))
    check(report, label=arm, **info)
    assert read('out/history-'+arm)==dict(history,sha256=info['sha256'])
    checks = report['checks']
    assert set(checks)==set(old['checks'])
    for name in ('panels','prefixes','matrix','interactions','decisions'):
        expected = old['checks'][name].copy()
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
    check(lim, results=old['checks']['limits']['results'], sha256=info['sha256'], needs_review=False)
    assert median(lim['paired_mean_delta_ms_per_case'])==lim['median_ms']<=20
    timing = read('out/timing')
    check(timing, baseline=v.PIN, sha256=PIN, needs_review=False, cases=21)
    for key in ('cpu','elapsed'):
        data=timing['paired_ms_per_case'][key]
        assert len(data)==8 and round(median(data),4)==timing['medians'][key]<=20
    totals=checks['panels']['totals']
    check(totals, correct=504, graded=511, observations=523, valid_orders=211, prohibited_orders=0, requests=2367)
    assert len(checks['panels']['unchanged_suites'])==9
    reach = read('out/reach')
    check(reach, sha256=PIN, summary=history['summary'])
    check(reach['summary'], replayed=74, exact=65, credited_exact=44, changed=0)
    assert 'current_warning' in reach['hits'] and not any(reach['hits'].values())
    for name,n in [('all',82),('nonterminal',26)]:
        check(reach[name],attempts=n)
        check(reach[name]['satisfied'],marker=0,four_tools=0,edit_then_ask=0)
    return dict(panels=totals, history=reach['summary'], payments=82, marker=0,
                median_ms=lim['median_ms'], paired_ms=timing['medians'])


def local():
    report=read('out/legacy')
    prior=read('../v11-plan/out/legacy')['PAEDV']
    for arm in ('base','PD','H','UBR','PDH',ARM):
        row=report[arm]
        check(row,**v.c.info(v.variant(arm)),digest=prior['digest'],changed=0)
        totals=Counter()
        for g in row['groups'].values():
            totals.update(g)
        check(totals, n=406, required_retries=99, required_exits=16, requests=3417, bad_repeats=12)
        assert not any(totals[k] for k in ('lost_retries','lost_exits','missed_exits','more_requests',
            'changed_preservation','unsafe_exits','new_repeats','new_unsafe_exits','lost_terminal'))
    cross=read('out/overlap')
    assert cross['base']['digest']==read('../v11-plan/out/overlap')['PAEDV']['digest']
    for arm in ('base','P','D','H','PD','PH','DH','PDH','UBR',ARM):
        row=cross[arm]
        check(row,**v.c.info(v.variant(arm)))
        check(row['totals'],n=153,requests=1363,permitted_probes=41,permitted_attempts=41,
              protected=149,extra_calls=0,added_open=0)
        targets={'capture/missing','accepted/missing','identifier/missing'} if 'P' in arm else set()
        if 'D' in arm:
            targets.add('gone/missing')
        assert len(row['residual'])==14-len(targets)
        assert {r['probe'] for r in row['changes']}==targets
        for change in row['changes']:
            check(change,before=['pay_now'],after=['skip_sale'],finished=True,prior=True)
    replay=read('out/replay')
    previous=read('../v11-plan/out/replay')
    assert replay['sha256']==PIN and replay['new']==previous['new']
    check(replay['new'],episodes=90,held=36,finished=54,later_calls_held=0)
    old=previous['retained']
    current=replay['retained']
    for group in ('schedule','matrix','late'):
        ref=old[group]['PAEDV']
        for who,pin in [('base',v.PIN),(ARM,PIN)]:
            check(current[group][who],sha256=pin,digest=ref['digest'])
    assert current['matrix']['base']['groups']==current['matrix'][ARM]['groups']
    check(current['late'][ARM],n=48,stopped=[],lost_guards=[])
    check(current['schedule'][ARM],episodes=96,pending=dict(priced_once=True,reserved_after=0))
    check(current['schedule'][ARM]['totals'],more_requests=0,calls=720,missed_end=0,unsafe_end=0)
    assert current['previous_holds']==dict(old['previous_holds'],sha256=PIN)
    return dict(legacy=totals,intersections=row['totals'],remaining=row['residual'],
                billing_episodes=replay['new']['episodes'],prior_holds=current['previous_holds']['episodes'])


def independent():
    d=read('independent/aggregate')
    assert d['terms_generator_sha256']==sha256((v.HERE/'independent/terms12.py').read_bytes()).hexdigest()
    a=d['arms']
    for arm in ('H','PDH','T','M','P','PDM','PDT',ARM):
        check(a[arm],sha256=v.c.info(v.variant(arm))['sha256'])
    x=a[ARM]
    check(x['prior'],observations=6831,preservation_changes=6,changed=6,changed_panels={'x':6})
    check(a['H']['prior'],changed=0,preservation_changes=0)
    check(x['transfer'],observations=618,original_repeats=10,remaining_repeats=0,recovery_labels=76)
    check(x['fresh'],observations=548,original_repeats=136,remaining_repeats=40,forbidden_exits=6,
          recovery_labels=68,changed=104,over_limit=2,new_over_limit=0,extra_edits=8)
    check(x['state'],observations=208,remaining_repeats=9,recovery_labels=48)
    check(x['mechanism'],observations=36,remaining_repeats=18)
    for k in ('prior','fresh','state','transfer','diagnostic','mechanism'):
        check(x[k],faults=0,lost_recoveries=0,additional_payments=0,contact_changes=0,
              cost_changes=0,new_open=0,request_sequence_changes=0)
    check(a['broad']['fresh'],lost_recoveries=12,preservation_changes=54)
    check(a['unclocked']['fresh'],preservation_changes=10)
    check(a['T']['fresh'],preservation_changes=2)
    check(a['M']['state'],faults=2)
    return {k:x[k] for k in ('prior','fresh','transfer','state')}


def approval():
    d=read('approval/approval')
    assert d['transform_sha256']==sha256((v.HERE/'approval/clock12.py').read_bytes()).hexdigest()
    arms=d['arms']
    for arm in ('base','P','D','PD',ARM):
        check(arms[arm],sha256=v.c.info(v.variant(arm))['sha256'])
    for k,counts,n,requests in [('challenge',(12,4,8),360,2992),('fresh12',(28,8,20),840,6878)]:
        row=arms[ARM]['panels'][k]
        assert row==arms['PD']['panels'][k]['all']
        for arm,left in zip(('base','P','D'),counts,strict=True):
            obs=arms[arm]['panels'][k]
            check(obs.get('all',obs),prohibited_repeat=left)
        check(row,records=n,prohibited_repeat=0,newly_open=0,added_requests=0,model_requests=requests,
              errors=0,overrun=0,initial_attempt_changed=0,protected_changes=0,previously_valid_lost=0)
    check(row,poll_completed=144,ack_completed=32,purchase_completed=24)
    boundary=read('approval/boundaries')['arms'][ARM]
    check(boundary,sha256=PIN,matched_end_records=108,prefix_only=60,prefix_changes=0,lost_poll=0)
    history=read('approval/replay')['arms'][ARM]
    check(history,unchanged=25)
    check(history['late'],sha256=PIN,records=48,stopped=0,lost_guards=0)
    return dict(retained=history['unchanged'],fresh=row,unresolved_prefixes=boundary['prefix_only'])


def receipt():
    report=read('receipt/comparison')
    assert report['transform_sha256']==sha256((v.HERE/'receipt/exit12.py').read_bytes()).hexdigest()
    a=report['arms']
    for label,arm in [('S','S'),('B','B'),('U','U'),('W','R'),('UBW','UBR'),('SBW','SBR'),(ARM,ARM)]:
        check(a[label],sha256=v.c.info(v.variant(arm))['sha256'])
    x=a[ARM]
    for k,n,good,ends,harm,more_open in (('prior',3735,1213,340,61,97),('novel',288,90,42,6,22),
                                        ('continuation',228,48,18,0,33),('once',140,60,18,6,33)):
        check(x[k],n=n,supported_results=good,relevant_exits=ends,harmful_exits=harm,newly_open=more_open,
              additional_requests=0,new_harmful_exits=0,lost_supported_results=0,lost_relevant_exits=0,
              changed_before_first_payment=0,changed_contacts=0,preserved_class_changes=0)
    check(x['prior'],fewer_payment_calls=74,avoided_harmful_exits=69,open=1001,saved_requests=190)
    check(x['once'],edits_sent=180,unchanged_edit_counts=140,requests=1442)
    check(a['F']['novel'],lost_supported_results=6,lost_relevant_exits=6)
    check(a['SBW']['continuation'],preserved_class_changes=4)
    adverse=Counter()
    for g in a['L']['groups'].values():
        adverse.update({k:v for k,v in g.items() if isinstance(v,int)})
    check(adverse,n=408,new_harmful_exits=3,additional_requests=276,gained_supported_results=35)
    return dict(prior=x['prior'],avoided_new=x['novel']['avoided_harmful_exits']+x['continuation']['avoided_harmful_exits'])


def selection():
    rank=read('out/reversal')
    supply=read('out/supply')
    for test in (rank,supply):
        check(test['base'],**v.c.info(v.base()))
        assert test[ARM]==dict(test['base'],**v.c.info(v.variant(ARM)))
    for k,g,l,bad,stops in [('base',0,0,0,0),('both',4,2,6,1),('either',6,8,6,2),('positive',4,2,0,0)]:
        row=rank[k]
        assert len(row['adverse'])==12 and sum(bool(x['held']) for x in row['adverse'].values())==bad
        assert sum(len(x['gains']) for x in row['groups'].values())==g
        assert sum(len(x['losses']) for x in row['groups'].values())==l
        assert sum(x['record']['stop']=='model' for x in row['episodes'].values())==stops
    for k,g,l in [('base',0,0),('broad',8,10),('narrow',2,4)]:
        row=supply[k]
        assert len(row['rows'])==22 and (len(row['gains']),len(row['losses']))==(g,l)
        check(row['focus']['observed'],first=97,open=12,compare=2,records=17,identical_fields=17)
        if k!='base':
            check(row['focus']['replay'],actions=111,terminal=None,stop='model_end')
    return dict(price_controls=50,negative_review_controls=12,anonymous_stock=22,
                price_recoveries_proved=0,stock_recoveries_proved=0)


if __name__=='__main__':
    assert __debug__
    print(json.dumps(dict(identity=identity(),retained=retained(),receipts=receipt(),approval=approval(),
          transfer=independent(),local=local(),selection=selection()),sort_keys=True,indent=2))

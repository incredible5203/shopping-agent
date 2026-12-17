"""Verify the frozen baseline, trial identities, rejection evidence and preservation gates."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anatomy10 import ARM, FREEZE, PIN, graph, v

SOURCE = '42d86e1ba7613c560e6e1b694b6da38a084643c7'


def read(name):
    return v.c.read(v.HERE/(name+'.json'))


def check(row, **values):
    for k, expected in values.items():
        assert row[k] == expected, (k, row[k], expected)


def identity():
    base = v.base().encode()
    assert v.c.git(SOURCE,'agent.py') == base == v.c.git(FREEZE,'agent_v9.py')
    for path in ('agent.py','dist/agent.py'):
        assert v.c.git(FREEZE,path) == base
    for path in ('agent_v9.py','agent_v9.json','dist/gate-v9.json'):
        assert v.c.git(FREEZE,path) == (v.c.FORK/path).read_bytes()
    record = read('../../agent_v9')
    check(record, version=9, build_commit=v.BASE, paid_evaluations=[], submissions=[])
    check(record['source'], sha256=v.PIN, same_bytes_as_artifact=True)
    check(record['artifact'], sha256=v.PIN, bytes=len(base))
    gate = read('../../dist/gate-v9')
    assert gate == read('../v9-build/out/build')
    check(gate, compared=406, ok=True, artifact_sha256=v.PIN)
    assert json.loads(json.dumps(graph(),default=sorted)) == read('out/dependencies')
    for arm in ('VNSA','VNFA',ARM):
        info = v.c.info(v.variant(arm))
        g = read('out/gate-'+arm)
        check(g, arm=arm, disposable=True, artifact_sha256=info['sha256'], source_bytes=info['bytes'],
              artifact_bytes=info['bytes'], ok=True, size_ok=True, similarity_ok=True, agent_main=True,
              security_faults=[], team_identity=[], identity_findings=[], explanatory_text=[])
        assert g['similarity'] and g['compared'] >= 406
        scan = read('out/originality-'+arm)
        check(scan, sha256=info['sha256'], bytes=info['bytes'], static_checks_pass=True)
        check(scan['team'], unique_unexplained_matches=0)
        check(scan['delta'], added_or_changed_without_static_path=[], new_self_method_collisions=[], newly_unreachable=[])
    check(scan['team'], comparisons=96, distinct_peer_hashes=83)
    assert scan['delta']['reach']['candidate']==[1357,1357]
    return dict(control=v.PIN, freeze=FREEZE, **info, shared=g['compared'], peer_records=scan['team']['comparisons'])


def local():
    groups = {'clock':'M V J Y', 'scope':'N R A VN RA VNRA', 'global-hold':'MNRA',
              'shared-tools':'T S SA VNS VNSA', 'untyped':'F FA VNF VNFA', 'typed':'K KN NFA KNFA'}
    baseline = read('out/typed')['base']
    totals = {}
    for name, arms in groups.items():
        report = read('out/'+name)
        assert set(report)==set(arms.split()+['base']) and report['base']==baseline
        for arm, row in report.items():
            check(row, **v.c.info(v.variant(arm)))
            s = Counter()
            for group in row['groups'].values():
                s.update(group)
            check(s, n=406, required_exits=16, required_retries=99)
            totals[arm] = s
    check(totals['base'], requests=3490, bad_repeats=89, missed_exits=9)
    check(totals['J'], lost_retries=25, changed_preservation=9)
    check(totals['Y'], changed_preservation=6)
    for arm, repeats in dict(K=65, N=71, F=80, A=82, FA=64, KN=47, NFA=46, KNFA=22).items():
        check(totals[arm], bad_repeats=repeats, new_repeats=0, new_unsafe_exits=0, changed_preservation=0,
              lost_exits=0, lost_retries=0, more_requests=0)
    check(totals[ARM], missed_exits=0, unsafe_exits=0, requests=3417, wire_changes=76, lost_terminal=23)
    changes = read('out/changes')
    assert changes['sha256']==PIN and sum(changes['additional_open'].values())==23
    assert sum(changes['changes'].values())==sum(changes['modes'].values())==76
    return dict(before=totals['base'], after=totals[ARM], changed_by_mode=changes['modes'])


def retained():
    old = read('../v9-build/out/source')
    history = read('../v9-build/out/history-source')
    for arm in ('MNRA','VNSA','VNFA',ARM):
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
    assert reach['hits']==dict.fromkeys(['simple_sale','payment_warning','stale_checkout','declared_risk'],0)
    for name,n in [('all',82),('nonterminal',26)]:
        assert reach[name]['attempts']==n
        check(reach[name]['satisfied'], marker=0, four_tools=0, consent=0, one_contact_budget=0, two_prior_actions=0)
    return dict(panel=totals, history=history['confirmed_before_stop'], marked=reach['all']['satisfied']['marker'],
                paired_medians_ms=timing['medians'], legacy_median_ms=lim['median_ms'])


def regression():
    d=read('out/replay')
    assert d['sha256']==PIN
    new, old=d['new'],d['retained']
    check(new, episodes=90, held=36, finished=54, later_calls_held=0)
    assert len(new['bills'])==6 and all(x==dict(priced_once=True,reserved_after=0) for x in new['bills'].values())
    ref=read('../v9-build/out/execution-source')
    for key in ('digest','episodes','pending','totals'):
        assert old['schedule'][key]==ref['schedule'][key]
    for key in ('digest','episodes','held','finished','bills'):
        assert old['previous_holds'][key]==ref['holds'][key]
    for arm,pin in [('base',v.PIN),(ARM,PIN)]:
        check(old['late'][arm], n=48, digest=ref['late']['UPWCGH']['digest'], sha256=pin, lost_guards=[], stopped=[])
        assert old['matrix'][arm]['sha256']==pin
    assert old['matrix']['base']['digest']==ref['matrix']['UPWCGH']['digest']
    for key,n,retries,saved in [('entry',270,16,0),('refresh',96,33,6),('clock',72,18,0)]:
        row=old['matrix'][ARM]['groups'][key]
        check(row, observations=n, required_repeats=retries, prevented=saved, adverse_repeat=0,
              required_lost=0, invited_lost=0, new_adverse_repeat=0, new_initial_payment=0,
              prior_completion_lost=0, prior_payment_prefix_changes=0, requests_increased=0,
              requests=old['matrix']['base']['groups'][key]['requests'])
    return dict(prevented_in_refresh=6, late_preserved=48, held=36, new_bills=len(new['bills']))


def approval():
    a=read('approval/approval')
    check(a, v9_commit=v.BASE, transform_sha256=sha256((v.HERE/'approval/approval10.py').read_bytes()).hexdigest())
    check(a['selected'], sha256=PIN, bytes=838145)
    assert a['arms'][ARM]==a['selected']
    check(a['schema'], expected_allows=84, expected_denials=240, mismatches=0)
    for name,n,opened in [('previous_cases',264,42),('receipts',294,128),('timing',192,32),
                          ('obligations',96,24),('typed',96,8)]:
        row=a[name][ARM]
        check(row, records=n, open=opened, preservation_changed=0, errors=0, limits=0)
        assert not any(row.get(k) for k in ('prohibited','prior_completed_lost','completed_lost',
                       'new_prohibitions_violated','remaining_prohibited','forbidden_repeats'))
        assert row['requests']<=a[name]['v9']['requests']
    check(a['previous_cases'][ARM], prior_valid_retained=22, mandatory_acks=40)
    check(a['receipts'][ARM]['poll'], completed=52, lost=0)
    check(a['obligations'][ARM], ack_completed=16, unchanged_poll=24)
    check(a['typed'][ARM], ack_completed=4, unchanged_poll=12)
    assert a['obligations']['VNFA']['preservation_changed']==2 and a['typed']['VNFA']['preservation_changed']==4
    check(a['typed']['NFA'], forbidden_repeats=12)
    check(a['receipts']['state_only']['poll'], lost=28)
    check(a['receipts']['state_only']['ack'], lost=16)
    gaps=read('approval/gaps')['arms']
    check(gaps[ARM], sha256=PIN, result_sha256=gaps['v9']['result_sha256'])
    check(gaps['no_reserve']['full'], missed_ack=2)
    check(gaps['assume_excluded']['full'], service_violations=2)
    check(gaps['retain_across_read']['seeded'], prohibited_same_key=18, missed_ack=2)
    prior=read('approval/replay')
    check(prior['arms'][ARM], sha256=PIN, normalized_objects=15, changed=0)
    check(prior['late_step'][ARM], sha256=PIN, records=48, stopped=0, lost_guards=0)
    return dict(previous=a['previous_cases'][ARM], acknowledgement_panels=[16,4], unchanged_objects=15, remaining_vs_v0=7)


def receipt():
    report=read('receipt/comparison')
    check(report, reference_commit=v.BASE, transform_sha256=sha256((v.HERE/'receipt/receipt10.py').read_bytes()).hexdigest())
    assert all(report['checks'].values())
    arms=report['arms']
    check(arms[ARM], sha256=PIN, bytes=838145)
    test=arms[ARM]['totals']
    assert test==arms['strict']['totals']
    check(test, n=2904, lost_supported_results=0, lost_relevant_exits=0, new_harmful_exits=0,
          additional_requests=0, added_repeats=0, increased_cost=0, changed_before_first_payment=0,
          changed_customer_contacts=0, suppressed_repeats=40, avoided_harmful_exits=16, harmful_exits=191,
          settled_or_polled=878, relevant_exits=266, saved_requests=78, fewer_finished=16)
    for arm,lost in [('scoped',24),('VNSA',48),('shared',48),('declared',18)]:
        check(arms[arm]['totals'], lost_supported_results=lost)
    follow=report['state_followup']
    check(follow['terminal'], lost_supported_results=18)
    check(follow[ARM], n=24, changed=0, recovered_after_local_veto=18)
    return test


def independent():
    d=read('independent/aggregate')
    assert d['v9_commit']==v.BASE
    trial=d['stages'][ARM]
    check(trial, sha256=PIN, bytes=838145)
    for name, n, saved, opened, requests in [('new_totals',1451,79,15,11272),('prior_totals',4070,6,0,32892)]:
        check(trial[name], observations=n, calls_withheld=saved, new_open=opened, scripted_calls=requests,
              changed_contact=0, faults=0, more_calls=0, new_second_calls=0, changed=saved)
    check(d['typed_followup'][ARM], observations=60, changed=9, calls_withheld=9, flags={}, new_open=0)
    totals=Counter()
    for row in trial['fresh'].values():
        assert not row['flags']
        totals.update({k:v for k,v in row.items() if isinstance(v,int)})
    check(totals, entry=904, forced=352, graded_recovery=280, unchanged_uncertain=436, required_exits_preserved=17,
          remaining_prohibited_repeats=317, remaining_forbidden_exits=2, new_neutral_exits=31, lost_existing_ack=0)
    check(totals, **trial['new_totals'])
    for arm,flag,losses in [('J','lost-recovery',66),('M','protected',2),('Y','protected',18)]:
        assert sum(t['flags'].get(flag,0) for t in d['stages'][arm]['fresh'].values())==losses
    assert {k:t['changed_grade'] for k,t in trial['prior'].items() if t['changed']}=={
        'implementation':{'stop':2}, 'primary':{'stop':4}}
    causes=d['prior_causes']
    check(causes['entry']['stop'], count=174, repeated=156)
    check(causes['dispatch']['stop'], count=258, repeated=51, positive_consent=51, changed_key=16)
    check(causes['dispatch']['retry'], count=42, repeated=42, positive_consent=42, changed_key=16)
    for name in ('entry','dispatch'):
        assert trial['prior'][name]['changed']==0
    return dict(prior=trial['prior_totals'], fresh=totals, typed=60)


def run():
    assert __debug__
    return dict(identity=identity(), local=local(), retained=retained(), regression=regression(),
                approval=approval(), receipt=receipt(), independent=independent())


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))

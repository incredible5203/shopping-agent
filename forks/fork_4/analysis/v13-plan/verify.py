"""Verify the frozen baseline, isolated trials, trial combinations and stored comparisons."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anatomy13 import ARM, FINAL, FINAL_PIN, PIN, graph, v
from interface13 import contract

REJECTED = 'CNQELGRKJ'
TRIAL = ARM+'T'


def read(name):
    return json.loads((v.HERE/(name+'.json')).read_bytes())


def out(name):
    return read('out/'+name)


def digest(name):
    return sha256((v.HERE/name).read_bytes()).hexdigest()


def check(row, **expected):
    for k,value in expected.items():
        assert row[k] == value, (k, row[k], value)


def baseline():
    assert __debug__
    raw = v.base().encode()
    for path in ('agent_v12.py','agent_v12.json','dist/gate-v12.json'):
        assert v.c.git(v.BASE,path) == (v.c.FORK/path).read_bytes()
    record = read('../../agent_v12')
    check(record, version=12, paid_evaluations=[], submissions=[])
    check(record['source'], sha256=v.PIN, same_bytes_as_artifact=True)
    check(record['artifact'], sha256=v.PIN, bytes=len(raw))
    for path in ('agent.py','dist/agent.py'):
        for commit in (record['build_commit'],'d1b7a4c167f286c5e9e0d97275990d2ec5b3d18c'):
            assert raw == v.c.git(commit,path)
    check(read('../../dist/gate-v12'), compared=408, ok=True, artifact_sha256=v.PIN)
    index = graph()
    assert json.loads(json.dumps(index, default=sorted)) == out('anatomy13')
    assert index['unchanged'] == 1200
    assert contract() == out('interface')['interface']
    return dict(commit=v.BASE, sha256=v.PIN, changed=index['changed'], added=index['added'],
                fields=index['introduced_state'], public_revision=contract()['revision'])


def retained(arm):
    info = v.c.info(v.variant(arm))
    report = out(arm)
    check(report, label=arm, **info)
    hist = read('../v12-build/out/history-source')
    assert out('history-'+arm) == dict(hist, sha256=info['sha256'])
    check(hist['summary'], replayed=74, exact=65, credited_exact=44, changed=0)
    old = read('../v12-build/out/source')['checks']
    checks = report['checks']
    assert set(checks) == set(old)
    for name in ('panels','prefixes','matrix','interactions','decisions'):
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


def audit(arm, pin, prefix):
    info = v.c.info(v.variant(arm))
    assert info['sha256']==pin
    g = out('gate-'+arm)
    check(g, arm=arm, disposable=True, artifact_sha256=pin, source_bytes=info['bytes'],
          artifact_bytes=info['bytes'], ok=True, size_ok=True, similarity_ok=True, agent_main=True,
          security_faults=[], team_identity=[], identity_findings=[], explanatory_text=[],
          compared=408, limit_bytes=900000)
    assert g['similarity'] and 900000-info['bytes']-1==info['usable']>=0
    scan = out('originality-'+arm)
    check(scan, sha256=pin, bytes=info['bytes'], static_checks_pass=True)
    check(scan['team'], unique_unexplained_matches=0, comparisons=98, distinct_peer_hashes=84)
    check(scan['delta'], added_or_changed_without_static_path=[], new_self_method_collisions=[], newly_unreachable=[])
    assert scan['delta']['reach']['candidate']==[1362,1362]
    timing = out(prefix+'timing')
    check(timing, baseline=v.PIN, sha256=pin, needs_review=False, cases=21)
    assert timing['digests'][arm]==timing['digests']['v12']
    for key in ('cpu','elapsed'):
        data=timing['paired_ms_per_case'][key]
        assert len(data)==8 and round(median(data),4)==timing['medians'][key]<=20
    prior=read('../v12-plan/out/legacy')['PDHUBR']
    for name,row in out(prefix+'prior').items():
        check(row, **v.c.info(v.variant(name)), digest=prior['digest'], changed=0)
        totals=Counter()
        for group in row['groups'].values():
            totals.update(group)
        check(totals, n=406, required_retries=99, required_exits=16, requests=3417, bad_repeats=12)
    cross=out(prefix+'intersections')
    assert cross[arm]['digest']==cross['base']['digest'] and not cross[arm]['changes']
    check(cross[arm]['totals'], n=153, attempted=41, permitted=41, extra_calls=0, added_open=0)
    assert len(cross[arm]['residual'])==10
    replay=out(prefix+'replay')
    earlier=read('../v12-plan/out/replay')
    assert replay['sha256']==pin and replay['new']==earlier['new']
    check(replay['new'], episodes=90, held=36, finished=54, later_calls_held=0)
    old=earlier['retained']
    current=replay['retained']
    for group in ('schedule','matrix','late'):
        ref=old[group]['PDHUBR']
        for who,h in [('base',v.PIN),(arm,pin)]:
            check(current[group][who], sha256=h, digest=ref['digest'])
    assert current['matrix']['base']['groups']==current['matrix'][arm]['groups']
    check(current['late'][arm], n=48, stopped=[], lost_guards=[])
    check(current['schedule'][arm], episodes=96, pending=dict(priced_once=True,reserved_after=0))
    check(current['schedule'][arm]['totals'], more_requests=0, calls=720, missed_end=0, unsafe_end=0)
    readers=out('readers13')
    check(readers['base'], counts={'ordinary':48}, episodes=48, sha256=v.PIN)
    check(readers[arm], digest=readers['base']['digest'], sha256=pin, episodes=48,
          counts=dict(ordinary=48, receipt=6, receipt_contract=6, receipt_match=0))
    held=old['previous_holds']
    assert held['hits']['CartGate.simple_sale']==48
    hits=dict(held['hits'], **{'CartGate.simple_sale':54})
    assert current['previous_holds']==dict(held,sha256=pin,hits=hits)
    return dict(shared=g['compared'], peer_records=scan['team']['comparisons'], paired_ms=timing['medians'],
                prior=totals, intersections=cross[arm]['totals'], residual=cross[arm]['residual'])


def independent():
    approval=read('approval/approval')
    trial=read('approval/alternatives')['arms']
    warning=read('receipt/comparison')
    clock=read('independent/aggregate')
    assert approval['transform_sha256']==digest('approval/receipt13.py')
    assert approval['charge_transform_sha256']==digest('approval/charge13.py')
    assert warning['transform_sha256']==digest('receipt/exit13.py')
    assert all(warning['checks'].values())
    for name,h in clock['generator_sha256'].items():
        assert digest('independent/'+name)==h
    for report in (approval,warning,clock):
        check(report['arms'][ARM], sha256=PIN, bytes=848113)
        check(report['arms'][REJECTED], sha256=out(REJECTED)['sha256'])
    a=approval['arms'][ARM]['panels']
    for name,row in a.items():
        before=approval['arms']['v12']['panels'][name]
        check(row, lost=0, new_orders=0, cost_increases=0, errors=0, new_repeats=0,
              initial_changes=0, newly_open=0, prohibited_repeats=0, unapproved=before['unapproved'],
              complete=before['complete'], requests=before['requests'], timing_changes=0, model_changes=0)
    check(approval['arms']['v12']['panels']['new'], prohibited_repeats=48)
    check(a['new'], records=468, complete=102, polls=84, sales=18, requests=3828)
    check(a['first'], records=174, unapproved=6)
    check(a['explicit'], records=120, unapproved=24)
    check(a['currency'], preservation_deltas=32)
    check(a['independent'], preservation_deltas=12)
    check(trial['stop_all']['panels']['new'], complete=42)
    check(trial['blanket']['panels']['new'], complete=66)
    check(trial['shared']['panels']['scope'], new_orders=30)
    check(trial['charge']['panels']['stress'], records=240, preservation_deltas=52)
    w=warning['arms'][ARM]['panels']
    for name,row in w.items():
        check(row, lost_supported_results=0, new_harmful_exits=0, lost_relevant_exits=0,
              additional_requests=0, additional_microdollars=0, unauthorized_attempts=0,
              changed_before_first_payment=0, changed_contacts=0, changed_other_than_ending=0)
        assert row['newly_open']==row['avoided_harmful_exits']
    check(w['prior'], n=3735, supported_results=1213, relevant_exits=340, harmful_exits=49, newly_open=12)
    check(w['review'], n=372, harmful_exits=29, newly_open=15)
    check(w['continuity'], n=336, harmful_exits=32, newly_open=24)
    check(warning['arms'][REJECTED]['panels']['review'], lost_supported_results=3, lost_relevant_exits=6)
    t=clock['arms'][ARM]
    check(t['prior'], observations=6831, panels=22, scripted_requests=54306, changed_panels={},
          actual_manifest_sha256=t['prior']['v12_manifest_sha256'])
    for name in ('fresh','build','transfer','state','live13','typed13'):
        check(t[name], recoveries_lost=0, extra_payments=0, contact_changes=0, cost_increases=0,
              changed_preservation_at_valid_budget=0, requests_before_limit_changed=0)
    check(t['live13'], observations=746, prohibited_repeats=0, prohibited_exits=0, new_open=20,
          count_over_limit=12, recoveries_observed=92)
    check(t['typed13'], observations=522, prohibited_repeats=2, prohibited_exits=0, count_over_limit=20,
          recoveries_observed=120)
    check(t['transfer'], observations=618, changed=0)
    check(clock['arms'][REJECTED]['transfer'], recoveries_lost=4)
    return dict(approval_preservation_changes={k:a[k]['preservation_deltas'] for k in ('currency','independent')},
                harmful_exits={k:w[k]['harmful_exits'] for k in w}, remaining_over_limit=t['live13']['count_over_limit'],
                clock_open_increase=t['live13']['new_open'], prior=t['prior']['observations'])


def delivery():
    main=out('interface')['arms']
    final=out('final-interface')
    for arm in (TRIAL,FINAL):
        check(final['matrix'][arm], n=216, digest=main[TRIAL]['digest'], **v.c.info(v.variant(arm)))
    for name,row in main[TRIAL]['groups'].items():
        check(row, n=36, changed=6 if name=='false' else 0, contacts_changed=0, added_payments=0,
              requested_lost=0, first_prefix_change=0, extra_calls=0)
    reach=out('reach')
    check(reach, sha256=PIN, summary=out('history-'+ARM)['summary'])
    assert not any(reach['hits'].values())
    h=final['historical']
    assert h['summary']==reach['summary'] and h['shapes']=={'single/first':2590}
    check(h['attempts'], orders=82, canonical=82, four_tools=0, delivered=0, nonterminal=26)
    a=read('approval/delivery')
    e=read('receipt/delivery')
    f=read('independent/envelope')
    check(a, transform_sha256=digest('delivery13.py'))
    check(e, parent_report_sha256=digest('receipt/comparison.json'))
    for report in (a,e,f):
        for arm in (ARM,TRIAL,FINAL):
            check(report['arms'][arm], sha256=out(arm)['sha256'], bytes=out(arm)['bytes'])
    for k,row in read('approval/approval')['arms'][ARM]['panels'].items():
        check(a['unchanged_core_checks'][k], records=row['records'], changes=0, trace_sha256=row['trace_sha256'])
    x=a['arms'][FINAL]['panels']
    assert x==a['arms'][TRIAL]['panels']
    for name in ('bare','cached','numeric'):
        assert x[name]==a['arms'][ARM]['panels'][name]
    for name in ('v12',ARM):
        check(a['arms'][name]['panels']['wire'], records=276, prohibited_repeats=32, payments=268,
              paid=168, polls=40, sales=12, ack=4, complete=56, requests=2236, open=52)
    check(x['wire'], records=276, prohibited_repeats=8, affirmative_repeats=0, inventory_repeats=8,
          blanket_violation=8, payments=244, paid=168, polls=40, sales=12, ack=4, complete=56,
          initial_changes=0, cost_increases=0, requests=2236, open=52, missed_ack=4, lost=0)
    arm=e['arms'][FINAL]
    check(arm, observations=566, groups=e['arms'][TRIAL]['groups'])
    for item in arm['groups'].values():
        check(item, new_harms=0, lost_results=0, lost_relevant_exits=0, additional_cost=0,
              first_payment_prefix_changes=0, contacts_changed=0, extra_requests=0)
    check(arm['groups']['normal_fresh'], n=126, paid=38, harmful_exits=27, relevant_exits=10,
          payment_calls=222, fewer_payment_calls=2, requests=1328)
    check(e['arms']['wide']['groups']['normal_fresh'], lost_results=20, lost_relevant_exits=4, open=64)
    check(arm['post_receipt'], n=66, no_edit_repeats=0, echo_repeats=12, lost_results=0)
    for k in ('review','continuity'):
        check(e[k], matches_verified_core=True)
    check(f['arms']['base'], remaining_prohibited=58)
    check(f['arms'][FINAL], observations=312, changed=10, remaining_prohibited=48, first_payment_changes=0,
          trace_sha256=f['arms'][TRIAL]['trace_sha256'], preserved_qualified_recoveries=94,
          preserved_controls=160, completed=214, prescribed_follow_up_changed=0,
          no_contact_cost_or_completion_deltas=True)
    for panel in ('live13','typed13'):
        row=f['prior'][FINAL][panel]
        check(row, other_changes=0, order_only=int(panel=='live13'),
              original_sha256=read('independent/aggregate')['arms'][ARM][panel]['trace_sha256'])
        if row['order_only']:
            assert len(row['repeat_sha256'])==64
        else:
            assert row['actual_sha256']==row['original_sha256']
    return dict(historical=h['attempts'], approval_repeats=[32,8], transfer_repeats=[58,48],
                harmful_exits=[27,27], post_edit_repeats=12, blanket_stop_violations=8)


def alternatives():
    a=out('authority')
    check(a['TWI'], graded_recoveries=7, missed_endings=5, unproved_service_exclusions=2, unsupported_after_read=3)
    check(a['T'], graded_recoveries=4, missed_endings=4)
    check(a[ARM], graded_recoveries=0, missed_endings=0)
    check(out('final-cases'), sha256=FINAL_PIN, money=a[ARM]['currency']['digest'])
    other=read('approval/replay')['counterfactuals'][ARM]
    check(other['read']['result'], seeded_prohibited=18, seeded_missed=2)
    check(other['gift']['result'], service_violations=2)
    check(other['reserve']['result'], missed_ack=2)
    s=out('selection')
    stress=out('stress13')
    for name,n in (('limited',4),('evidence',6)):
        r=s['supply'][name]
        assert len(r['gains'])==n and not r['losses'] and len(stress['stock'][name]['harms'])==6
        before=s['supply'][ARM]['focus']
        assert r['focus']==dict(before,observed=dict(before['observed'],carried=0,first_read_eligible=1))
    for name,pair in (('approved',[14,2]),('enum_only',[4,2]),('declared',[2,0])):
        for episode,ref in s['reversal'][ARM]['episodes'].items():
            assert s['reversal'][name]['episodes'][episode]['record']==ref['record']
        groups=s['reversal'][name]['groups']
        assert [sum(len(x[k]) for x in groups.values()) for k in ('gains','losses')]==pair
    assert len(stress['price']['declared']['harms'])==6
    return dict(unrecovered=7, reserve_closures_lost=5, changed_inspections=3,
                stock_stress_losses=6, price_stress_losses=6)


def run():
    report=dict(baseline=baseline(), selected=FINAL, implementation=False,
                trials={arm:retained(arm) for arm in (REJECTED,ARM,TRIAL,FINAL)},
                core=audit(ARM,PIN,''), final=audit(FINAL,FINAL_PIN,'final-'),
                independent=independent(), first_delivery=delivery(), deferred=alternatives())
    report['evidence']={str(path.relative_to(v.HERE)):sha256(path.read_bytes()).hexdigest()
                        for pattern in ('*.json','*.py') for path in v.HERE.rglob(pattern)
                        if path!=v.HERE/'out/verified.json'}
    return report


if __name__=='__main__':
    print(json.dumps(run(), sort_keys=True, indent=2))

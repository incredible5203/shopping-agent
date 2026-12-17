"""Cross-check the real v9 build, its retained tests and the independent aggregate reports."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from controls import HERE, FILES, CONTROL, builder, plan, v

PLANNED = 'f912efdf5a0f081585d9adbd4eb84f8b14bbf762'
SOURCE = builder.SOURCE
PIN = plan.PIN


def read(name, folder=HERE):
    return v.c.read(folder/(name+'.json'))


def previous(name):
    return read(name, v.HERE)


def digest(name):
    return sha256((v.HERE/(name+'.json')).read_bytes()).hexdigest()


def check(row, **expected):
    for key, value in expected.items():
        assert row[key] == value, (key, row[key], value)


def identity():
    plan_summary = runpy.run_path(str(v.HERE/'verify.py'))['run']()
    assert plan_summary == previous('out/verified')
    assert v.c.git(PLANNED, 'agent.py') == CONTROL.read_bytes() == v.c.git(PLANNED, 'dist/agent.py')
    for path in FILES.values():
        assert builder.actual(path).encode() == v.c.git(SOURCE, 'agent.py')
    gate = read('out/build')
    check(gate, ok=True, size_ok=True, similarity_ok=True, compared=406, agent_main=True,
          source_bytes=837091, artifact_bytes=837091, artifact_sha256=PIN, security_faults=[],
          identity_findings=[], team_identity=[], explanatory_text=[])
    scan = read('out/originality-source')
    assert scan == read('out/originality-distribution')
    check(scan, sha256=PIN, bytes=837091, static_checks_pass=True)
    check(scan['team'], comparisons=96, distinct_peer_hashes=82, unique_unexplained_matches=0)
    assert scan['delta'] == previous('out/selected-originality')['delta']
    check(scan['delta'], added_or_changed_without_static_path=[], new_self_method_collisions=[], newly_unreachable=[])
    return dict(**v.c.info(FILES['source'].read_text()), shared_comparisons=gate['compared'],
                peer_records=scan['team']['comparisons'], static_reach=scan['delta']['reach']['candidate'])


def retained():
    expected = previous('out/'+plan.ARM)
    for label in FILES:
        observed = read('out/'+label)
        limits = observed['checks']['limits']
        assert not limits['needs_review'] and limits['median_ms'] <= 20
        assert limits['results'] == expected['checks']['limits']['results']
        observed['checks']['limits'] = expected['checks']['limits']
        assert observed == dict(expected, label=label)
        assert read('out/history-'+label) == previous('out/history-'+plan.ARM)
    results = read('out/legacy')
    selected = results['source']
    assert selected == results['distribution']
    old = read('../v8-build/out/execution')['checkout']['source']
    for label, row in results.items():
        check(row, digest=old['digest'], episodes=90, requests=781,
              sha256=v.PIN if label=='base' else PIN)
        assert len(row['next_operation']) == 12
    for key, op in results['base']['next_operation'].items():
        change = key.split('/')[0] != 'permitted' and not key.endswith('/3')
        assert op == ('skip_sale' if key.endswith('/3') and not key.startswith('permitted') else 'pay_now')
        assert selected['next_operation'][key] == ('held' if change else op)
    return expected['checks']['panels']['totals']


def execution():
    records = []
    for label, path in FILES.items():
        row = read('out/execution-'+label)
        assert row.pop('path') == str(path.relative_to(v.c.ROOT))
        assert row['sha256'] == PIN
        for group, source, keys in [('matrix','corrected',('base',plan.ARM)),
                                    ('late','late',('base','TPWCGH',plan.ARM))]:
            ref = previous('out/'+source)
            for key in keys:
                assert row[group][key] == {k:v for k,v in ref[key].items() if k not in ('example','examples')}
        assert row['holds'] == previous('out/holds')
        check(row['schedule'], sha256=PIN, episodes=96, pending=dict(priced_once=True,reserved_after=0),
              digest=read('../v8-build/out/execution')['scheduling']['source']['digest'])
        records.append(row)
    assert records[0] == records[1]
    result = records[0]
    split = read('out/isolation')
    assert len(split['changes']) == 12 and len(split['protected']) == 10
    assert split['arms']['source'] == split['arms']['distribution']
    for label, count in dict(base=0, W=1, C=1, WC=2, U=1, P=1, D=2, K=1, G=3, H=1,
                             UPWC=6, UPWCG=11, source=12, distribution=12).items():
        assert split['arms'][label]['changed_dispatches'] == count
        if label in FILES:
            assert split['arms'][label]['sha256'] == PIN
        elif label != 'K':
            check(split['arms'][label], **v.c.info(v.variant(label)))
    time = read('out/timing')
    check(time, needs_review=False, cases_per_round=22,
          hashes=dict(base=v.PIN, source=PIN, distribution=PIN))
    for label in FILES:
        for clock in ('cpu','elapsed'):
            sample = time['paired_ms_per_case'][label][clock]
            assert len(sample) == 9 and median(sample) == time['medians'][label][clock] <= 20
    return dict(prevented={k:s['prevented'] for k,s in result['matrix'][plan.ARM]['groups'].items()},
                late_guards_lost=len(result['late'][plan.ARM]['lost_guards']),
                held=result['holds']['held'], pending_bill_checks=len(result['holds']['bills']),
                prior_scheduling_cases=result['schedule']['episodes'], preserved=len(split['protected']))


def approval():
    a = read('independent/approval/replay')
    check(a, source_commit=SOURCE, plan_commit=PLANNED, frozen_controls=v.BASE,
          plan_sha256=digest('approval/correction'), normalized_result_objects=15)
    assert all(a['matches_plan'].values())
    ref = previous('approval/correction')
    assert a['normalized_sha256']['source_and_distribution'] == ref['identical_normalized_sha256']
    for label in FILES:
        check(a['files'][label], bytes=837091, sha256=PIN)
        assert a['late_step'][label] == ref['late_probe'][plan.ARM]
    assert a['files']['v8']['sha256'] == v.PIN
    assert a['unchanged_from_v8']['counts']['gaps'] == 7
    fresh = read('independent/approval/schedule')
    check(fresh['lock'], target=PIN, base=v.PIN, n=264)
    assert fresh['records_sha256']['source'] == fresh['records_sha256']['distribution']
    check(fresh, ambiguous_or_preservation_changes=0, limited_holds_added=32, neutral_end_instead_of_repeat=4)
    check(fresh['all'], losses=0, changed=36, n=264, preserve_only=60, preserve_only_changed=0)
    after = fresh['all']['source_and_distribution']
    for row in (fresh['all']['v8'],after):
        check(row, ack_ok=40, ack_required=40, valid=22, approved_retries=4, limits=0, error=0, bad_initial=0)
    check(after, illegal_repeat=4, bad_followup=4, open=38, requests=2346)
    return dict(fresh=264, valid_sales=22, acknowledgments=40, unsafe_exits_prevented=32,
                unsafe_repeats_prevented=4, additional_open=32, remaining_vs_v0=7)


def receipt():
    report = read('independent/receipt/comparison')
    check(report, reference_commit=v.BASE, source_commit=SOURCE, observations_per_artifact=2376,
          planned_comparison=digest('receipt/comparison'), planned_verification=digest('receipt/correction'))
    assert all(report['checks'].values())
    files = report['artifacts']
    selected = files['source']
    assert selected == files['distribution'] and selected['sha256'] == PIN and files['base']['sha256'] == v.PIN
    assert selected['inherited'] == previous('out/verified')['receipt']
    fresh = selected['fresh']
    check(fresh, n=200, suppressed_repeats=16, avoided_harmful_exits=12, harmful_exits=48, saved_requests=44,
          harmful_exits_irregular_clock=48, settled_or_polled=100, relevant_exits=40, changed_customer_contacts=0,
          new_harmful_exits=0, added_repeats=0, lost_supported_results=0, lost_relevant_exits=0,
          additional_requests=0, unchanged_until_first_submission=200)
    return dict(inherited=2176, fresh=200, fresh_repeat_reduction=16, fresh_exits_prevented=12,
                harmful_exits_remaining=selected['inherited']['harmful_exits']+fresh['harmful_exits'])


def transfer():
    report = read('independent/transfer/aggregate')
    check(report, source_commit=SOURCE, v8_commit=v.BASE, prior_sha256=digest('independent/aggregate'))
    stages = report['stages']
    assert stages['source'] == stages['distribution']
    plan_data = previous('independent/aggregate')
    assert stages['v8']['sha256'] == v.PIN
    check(stages['v8']['overall'], n=584, successful_retries=68, open_ended=32, scripted_calls=4984)
    check(plan_data['totals']['base'], observations=3486, scripted_calls=28254)
    ref = plan_data['stages'][plan.ARM]
    panels = {**ref['earlier'], **{k:ref[k] for k in ('primary','scope','late_response')}}
    for label in FILES:
        row = stages[label]
        assert row['sha256'] == ref['sha256'] == PIN
        assert row['prior']['overall'] == plan_data['totals'][plan.ARM]
        assert row['prior']['trace_sha256'] == {k:i['trace_sha256'] for k,i in panels.items()}
    new = stages['source']
    check(new['late_same_stamp'], changed=0, n=16, successful_retries=8)
    assert stages['vetoed']['late_same_stamp']['protected_flags']['extra-payment'] == 8
    check(new['overall'], n=584, changed=156, forced=248, new_open=52, changed_messages=0,
          lost_retries=0, successful_retries=68, more_calls=0, scripted_calls=4822, protected_flags={})
    assert new['overall']['changed_outcomes'] == {'forbidden-exit to open':16,'repeat to ack':76,'repeat to open':64}
    check(new['extra'], remaining_graded_repeats=4, previous_invalid_closures_removed=52)
    return dict(inherited=3486, fresh=584, fresh_repeats_prevented=140, fresh_exits_prevented=16,
                additional_open=52, retries_retained=68, graded_repeat_failures=4)


def run():
    if not __debug__:
        raise RuntimeError('Assertions must be enabled.')
    return dict(source_commit=SOURCE, plan_commit=PLANNED, frozen_v8=v.PIN, artifact=identity(),
                retained=retained(), execution=execution(), approval=approval(), receipt=receipt(),
                transfer=transfer(), live_gain_measured=False, release='hold')


if __name__ == '__main__':
    print(json.dumps(run(), sort_keys=True, indent=2))

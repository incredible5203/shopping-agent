"""Verify the frozen baseline, reproduce the selected source and cross-check stored evidence."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import anatomy9 as anatomy
import v9_arms as v

FROZEN = 'ce53f27b6db5948753d9ff5e1bd9ec35982ae4ea'
SOURCE = 'b32ebe23801326409039d9f8a505e4facd3e85bf'
ARM, PIN = anatomy.ARM, anatomy.PIN
REJECT = 'TPWCGH'


def read(name):
    return v.c.read(HERE / (name + '.json'))


def expect(record, **values):
    for k, value in values.items():
        assert record[k] == value, (k, record[k], value)


def digest(name):
    return sha256((HERE / name).read_bytes()).hexdigest()


def frozen():
    raw = v.base().encode()
    assert v.c.git(SOURCE, 'agent.py') == raw
    for name in ('agent.py', 'dist/agent.py', 'agent_v8.py'):
        assert v.c.git(FROZEN, name) == raw
    for name in ('agent_v8.py', 'agent_v8.json', 'dist/gate-v8.json'):
        assert (v.c.FORK / name).read_bytes() == v.c.git(FROZEN, name)
    meta = v.c.read(v.c.FORK / 'agent_v8.json')
    expect(meta, version=8, build_commit=v.BASE)
    expect(meta['artifact'], bytes=len(raw), sha256=v.PIN)
    expect(v.c.read(v.c.FORK / 'dist/gate-v8.json'), ok=True, compared=405, artifact_sha256=v.PIN)
    return dict(commit=FROZEN, **v.c.info(raw.decode()))


def retained():
    result = read('out/' + ARM)
    identity = v.c.info(v.variant(ARM))
    expect(result, label=ARM, **identity)
    checks = result['checks']
    control = read('../v8-build/out/source')['checks']
    assert checks.keys() == control.keys()
    for name in ('panels', 'prefixes', 'matrix', 'interactions', 'decisions'):
        current, previous = checks[name].copy(), control[name].copy()
        assert current['equal_except_verified_file_identity']
        # The comparison reports include a digest of the candidate's file identity.
        for record in (current, previous):
            record.pop('comparison_digest')
        if name in ('panels', 'prefixes'):
            previous.update(identity)
        if name == 'prefixes':
            previous['history'] = dict(previous['history'], sha256=PIN)
        if name in ('matrix', 'interactions'):
            previous['selected'] = dict(previous['selected'], **identity)
        assert current == previous, name
    expect(checks['limits'], sha256=PIN, needs_review=False, results=control['limits']['results'])
    assert checks['limits']['median_ms'] <= 20
    trace = checks['trace']
    expect(trace, equivalent=True, cases=27, post_attempt=16)
    readers = trace['extra_reader_counts']
    assert set(readers) == {'ordinary/4', 'ordinary/8'}
    for counts in readers.values():
        assert counts == {'CartGate.simple_view': 1, 'CartGate.direct_result': 4,
                          'CartGate.message_evidence': 1, 'Runtime.act': 3}
    history = read('out/history-' + ARM)
    assert history == dict(read('../v8-build/out/history-source'), sha256=PIN)
    expect(history['summary'], replayed=74, exact=65, credited_exact=44, changed=0)
    totals = checks['panels']['totals']
    expect(totals, correct=504, graded=511, observations=523, valid_orders=211,
           prohibited_orders=0, requests=2367)
    return totals


def probes():
    baseline = read('out/corrected')['base']
    for name in ('probe', 'follow', 'trial', 'corrected'):
        report = read('out/' + name)
        assert report['base'] == baseline
        for arm, obs in report.items():
            expect(obs, **v.c.info(v.variant(arm)))
    rejected = read('out/probe')
    expect(rejected['L']['groups']['refresh'], required_lost=3, ungraded_changes=13)
    expect(rejected['A']['groups']['refresh'], ungraded_changes=4)
    groups = read('out/corrected')[ARM]['groups']
    for name, n, gain, left, required in [('entry', 270, 36, 0, 16), ('refresh', 96, 18, 6, 33),
                                          ('clock', 72, 54, 0, 18)]:
        expect(groups[name], observations=n, prevented=gain, adverse_repeat=left,
               required_repeats=required, invited_lost=0, prior_completion_lost=0,
               required_lost=0, new_adverse_repeat=0, requests_increased=0,
               new_initial_payment=0, prior_payment_prefix_changes=0)
        expect(baseline['groups'][name], adverse_repeat=left + gain)
    assert groups['refresh']['ungraded_changes'] == 0
    late = read('out/late')
    assert len(late[REJECT]['lost_guards']) == 8
    for arm, row in late.items():
        expect(row, n=48, sha256=v.c.info(v.variant(arm))['sha256'])
    assert not late[ARM]['lost_guards'] and len(late[ARM]['stopped']) == 8
    holds = read('out/holds')
    expect(holds, sha256=PIN, episodes=48, held=24, finished=24)
    assert set(holds['bills']) == {'direct', 'contract', 'limited', 'misnumbered'}
    for bill in holds['bills'].values():
        expect(bill, priced_once=True, reserved_after=0)
    return dict(probes=sum(g['observations'] for g in groups.values()), late=48,
                lost_v8_guards=0, rejected_guard_losses=8, holds=holds['held'])


def reviews():
    receipt, approval = read('receipt/correction'), read('approval/correction')
    for label, arm in (('selected', ARM), ('rejected', REJECT)):
        ident = v.c.info(v.variant(arm))
        for report in (approval, receipt):
            expect(report[label], sha256=ident['sha256'], bytes=ident['bytes'])
        probe = read('out/late')[arm]
        expect(approval['late_probe'][arm], results_sha256=probe['digest'], records=probe['n'],
               sha256=probe['sha256'], lost_guards=len(probe['lost_guards']), stopped=len(probe['stopped']))
    expect(approval, control_commit=v.BASE, differing_normalized_panels=0, trace_objects_equal=True,
           unchanged_legacy_grades_and_auxiliaries=True, ordinary_prohibited_retries=16,
           ordinary_requests=1192, ordinary_valid_purchases=28, ordinary_pending=52,
           late_runner_sha256=digest('late.py'))
    assert len(approval['identical_normalized_sha256']) == 15
    for name, pin in approval['prior_reports'].items():
        assert digest('approval/' + name + '.json') == pin
    expect(receipt, original_report_sha256=digest('receipt/comparison.json'),
           all_behavior_digests_equal=True, observations=2176, reference=v.BASE)
    comparison = read('receipt/comparison')
    refs = comparison['arms'][REJECT]['refs']
    assert len(refs) == 15 and refs.keys() == receipt['panels'].keys()
    totals = Counter()
    for name, ref in refs.items():
        row = comparison['groups'][ref]
        expect(receipt['panels'][name], changed_records=0, prior_summary=ref, n=row['n'], digest=row['sha256'])
        totals.update({k: value for k, value in row.items() if type(value) is int})
    expect(dict(totals), n=2176, suppressed_repeats=220, avoided_harmful_exits=100, harmful_exits=43,
           relevant_exits=164, settled_or_polled=602, finished=1603, fewer_finished=100, more_finished=10,
           changed_customer_contacts=0, lost_supported_results=0, changed_supported_results=0,
           new_harmful_exits=0, added_repeats=0, lost_relevant_exits=0, additional_requests=0, requests=18488)
    return dict(totals)


def independent():
    audit = read('independent/aggregate')
    assert audit['v8_commit'] == v.BASE
    expect(audit['combined_checks'], corrected_vs_vetoed_equal_panel_digests=11, fresh_mix_rows=818,
           overlap=0, unexpected_differences=0)
    selected, prior = audit['stages'][ARM], audit['stages']['base']
    assert selected['sha256'] == PIN and prior['sha256'] == v.PIN
    assert selected == dict(audit['stages'][REJECT], sha256=PIN)
    overall = audit['totals'][ARM]
    expect(overall, observations=3486, changed=92, changed_completion=52, changed_messages=0,
           more_calls=0, faults=0, scripted_calls=28070)
    assert audit['totals']['base']['scripted_calls'] == 28254
    panels = [*selected['earlier'].values(), selected['primary'], selected['late_response'], selected['scope']]
    for key in overall:
        assert sum(row[key] for row in panels) == overall[key], key
    expect(selected['primary'], observations=578, valid_retries=74, confirmation_only=12,
           changed_ambiguous=0, lost_valid_ending=0, initial_flags={'lost-completion': 28}, mandatory_holds=4)
    for result, n in [(prior, 290), (selected, 242)]:
        assert sum(result['primary']['remaining_repeats'].values()) == n
    for key in ('late_response', 'scope'):
        expect(selected[key], lost_earlier_ack=0, lost_earlier_confirmation=0, new_forbidden_exits=0,
               new_missed_ack=0, changed_ambiguous=0)
    late, scope = selected['late_response']['changes'], selected['scope']['changes']
    earlier = selected['earlier']
    assert earlier['transfer']['changed'] == 18 and earlier['fresh']['changed'] == 2
    prevented = sum(selected['primary']['prevented_by_axis'].values()) + 18 + 2
    prevented += late['repeated to acknowledged'] + late['repeated to hold']
    exits = late['forbidden-exit to hold'] + scope['forbidden-exit to hold']
    assert (prevented, exits) == (82, 10)
    return dict(overall, repeats_prevented=prevented, exits_prevented=exits)


def run():
    assert __debug__
    identity = v.c.info(v.variant(ARM))
    assert json.loads(json.dumps(anatomy.graph(), default=sorted)) == read('out/dependencies')
    gate = read('out/selected-gate')
    expect(gate, arm=ARM, disposable=True, artifact_sha256=PIN, artifact_bytes=identity['bytes'],
           ok=True, compared=405, size_ok=True, similarity_ok=True, security_faults=[], identity_findings=[])
    scan = read('out/selected-originality')
    expect(scan, sha256=PIN, bytes=identity['bytes'], static_checks_pass=True)
    expect(scan['team'], comparisons=95, distinct_peer_hashes=82, unique_unexplained_matches=0)
    expect(scan['delta'], added_or_changed_without_static_path=[], new_self_method_collisions=[], newly_unreachable=[])
    assert scan['delta']['reach']['candidate'] == [1357, 1357]
    return dict(baseline=frozen(), trial=dict(arm=ARM, **identity), retained=retained(),
                local=probes(), receipt=reviews(), independent=independent(), release='hold')


if __name__ == '__main__':
    print(json.dumps(run(), sort_keys=True, indent=2))

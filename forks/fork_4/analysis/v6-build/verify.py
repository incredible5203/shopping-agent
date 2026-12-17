"""Verify the stored local evidence. This does not run private fixtures or approve release."""
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import approval_equivalence
from v6_steps import ARM, FILES, HERE, PIN, PLAN, actual, committed, read, reconstruct

SOURCE = 'e61fb577e7511a98628d58ab822d47d75eb91d72'


def report(name):
    return read(HERE / (name + '.json'))


def paired(first, second):
    left = report('out/' + first)
    assert left == report('out/' + second), first
    return left


def check_build():
    assert actual(FILES[0]) == actual(FILES[1])
    assert committed(SOURCE, FILES[0]) == FILES[0].read_bytes()
    assert reconstruct() == report('out/stages')
    assert approval_equivalence.check() == report('out/approval-equivalence')
    gate = report('out/build')
    assert gate['ok'] and gate['agent_main'] and gate['size_ok'] and gate['similarity_ok']
    assert gate['source_bytes'] == gate['artifact_bytes'] == 899982 < gate['limit_bytes']
    assert gate['artifact_sha256'] == PIN and gate['compared'] == 403 and len(gate['similarity']) == 12
    assert not any(gate[k] for k in ('security_faults', 'identity_findings', 'explanatory_text', 'team_identity'))
    scan = paired('originality-source', 'originality')
    assert scan['static_checks_pass'] and scan['sha256'] == PIN
    assert scan['team']['unique_unexplained_matches'] == 0
    assert scan['delta']['reach']['candidate'] == [1350, 1350]
    return gate['compared']


def check_controls():
    control = read(PLAN / 'without-correction-preserve.json')
    result = paired('source', 'distribution')
    assert result['equivalent'] and not result['changed'] and result['sha256'] == PIN
    for k in ('integrated_digest', 'panels', 'selector_delta'):
        assert result[k] == control[k]
    assert result['history'] == dict(control['history'], sha256=PIN)
    assert result['history']['credited'] == {'order': 40, 'decline': 4}
    p = result['panels']
    assert (p['rows'], p['passed'], p['ungraded'], p['requests'], len(p['suites'])) == (523, 494, 12, 2376, 9)
    matrix = paired('matrix-source', 'matrix-distribution')
    assert len(matrix) == 21 and matrix[ARM]['sha256'] == PIN
    for old, new in [('v5', 'F'), ('s', 'Fs'), ('x', 'Fx'), ('unformatted', ARM)]:
        for key in ('terminal', 'groups', 'notice', 'reentry'):
            assert matrix[old][key] == matrix[new][key]
    for key in ('groups', 'notice', 'reentry'):
        assert matrix[ARM][key] == matrix['v5'][key]
    unsafe = matrix['unsafe']['terminal']['branches']
    assert len(unsafe['losses']) == 5 and len(unsafe['unsafe']) == 10
    for folder, arm in [('initial', 'FmDR'), ('interim', 'Fs'), ('literal', 'Fx')]:
        assert report(folder + '/source')['sha256'] == matrix[arm]['sha256']
    execution = paired('execution-source', 'execution-distribution')
    assert execution['sha256'] == PIN and execution['terminal'] == matrix[ARM]['terminal']
    assert execution['groups'] == matrix[ARM]['groups'] and execution['notices'] == matrix[ARM]['notice']
    assert execution['joint_outcomes'] == dict(duplicate=2, false_close=3, paid=36, valid=3)
    for name, count, gains in [('entries', 48, 8), ('branches', 65, 0)]:
        group = execution['terminal'][name]
        assert group['passed'] == count and len(group['gains']) == gains
        assert not any(group[k] for k in ('losses', 'more_requests', 'successful_wire_changes', 'ungraded_changes', 'unsafe'))
    rows = execution['execution']
    assert {m for r in rows.values() for m in r['method_calls']} == {
        'direct_order', 'unit_question', 'grants', 'message_evidence', 'quiet'}
    assert [k for k, v in rows.items() if v['hits']] == ['primary/text']
    assert rows['primary/text']['wire'][-1] == ['finish', {'mode': 'decline'}]
    assert not rows['secondary/text']['finished'] and not any(r['unsafe'] for r in rows.values())


def check_independent():
    for group, field in [('approval', 'prior_reports_sha256'), ('notice', 'prior_aggregate_sha256')]:
        for filename, digest in report('independent/' + group + '/final')[field].items():
            assert sha256((HERE / 'independent' / group / filename).read_bytes()).hexdigest() == digest
    review = report('independent/approval/final')
    assert review['source_commit'] == SOURCE and review['source_distribution_equality']['all_repeat_hashes_match']
    assert not any(r['met'] for r in review['original_FmDR_targets'].values())
    for test, key, expected in [('final', 'descriptive_totals', (2802, 2718, 1593, 1611, 430, 602)),
                                ('currency', 'overall', (64, 32, 20, 32, 0, 8))]:
        pairs = report('independent/approval/' + test)['arms']
        src, dist = pairs['source-currency'], pairs['distribution-currency']
        assert src['sha256'] == dist['sha256'] == PIN
        if test == 'final':
            # The distribution stores only the repeated fingerprints and totals.
            assert src.keys() - dist.keys() == {'scope', 'results'}
            assert dict(dist, artifact_path='agent.py') == {k: src[k] for k in dist}
        else:
            assert src == dist
        counts = src[key]
        assert tuple(counts[k] for k in ('observations', 'graded', 'baseline_passed', 'passed',
                                        'unsafe', 'passing_purchases_retained')) == expected
        assert not any(counts[k] for k in ('losses', 'new_unsafe', 'prior_pass_changes', 'changed_ungraded',
                                           'new_protocol_failures', 'new_excess_contacts', 'new_missed_contacts'))
    stock = report('independent/stock/source')
    assert stock['sha256'] == PIN and dict(stock, artifact='dist/agent.py') == report('independent/stock/dist')
    assert all(v['same_as_v5_and_plan'] for v in stock['panels'].values())
    for v in stock['currency_comparisons_against_v5'].values():
        assert (v['valid_declines'], v['ungraded'], v['ungraded_trace_changes']) == (6, 12, 0)
    notices = report('independent/notice/final')
    assert notices['equal_stable_results'] and notices['matching_source_commit'] == SOURCE
    for key in ('currency_source', 'currency_distribution'):
        row = notices['arms'][key]
        assert row['sha256'] == PIN
        for group, expected in [('mapping', (150, 24, 6)), ('units', (54, 18, 0))]:
            r = row[group]['all']
            assert (r['n'], r['ends'], r['pays']) == expected and r['ends'] == r['wire_changes']
            assert not any(r[k] for k in ('bad_token', 'extra_contacts', 'lost_payments', 'models', 'new_payments'))
        history = row['historical']
        extra = history['supplement']['all']
        assert (extra['observations'], extra['successful_terminal'], extra['paid']) == (160, 5, 5)
        core, more = (history['historical'][k] for k in ('core', 'resource_supplement'))
        assert core['preservation'] == more['preservation'] == 'pass'
        budgets = [*core['legacy_resources'].values(), more['concurrent_reserve']]
        assert sum(b['cases'] for b in budgets) == 41
        assert max(b['peak_committed_usd_micros'] or 0 for b in budgets) == 48855
        assert all(b['passed'] == b['cases'] and not b['changed_non_timing'] and not b['timing_review'] for b in budgets)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    check_controls()
    check_independent()
    comparisons = check_build()
    print(json.dumps(dict(source_commit=SOURCE, sha256=PIN, comparisons=comparisons,
                          evidence_consistent=True, original_targets_met=False, release='hold'), indent=2))

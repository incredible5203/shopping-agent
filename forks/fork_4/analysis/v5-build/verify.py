"""Verify the stored offline evidence, both actual files and their Git inputs."""
from hashlib import sha256
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stages as s

OUT, OLD, REVIEW = (s.HERE / d for d in ('out', 'initial', 'independent'))
read = s.read
PIN, INITIAL = s.PIN, s.INITIAL


def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


def build(folder, pin, size):
    b = read(folder/'build.json')
    o = read(folder/'originality.json')
    assert b['artifact_sha256'] == o['sha256'] == pin
    assert b['source_bytes'] == b['artifact_bytes'] == o['bytes'] == size < b['limit_bytes'] == 900000
    assert b['ok'] and b['size_ok'] and b['agent_main'] and b['similarity_ok']
    assert b['artifact'] == str(s.FILES[1].relative_to(s.v.ROOT))
    assert b['compared'] >= 403
    assert not any(b[k] for k in ('identity_findings','security_faults','team_identity','explanatory_text'))
    assert o['static_checks_pass'] and o['reference_sha256'] == s.v.e.old.V0
    assert o['team']['comparisons'] >= 93 and o['team']['distinct_peer_hashes'] >= 80
    assert not o['team']['unique_unexplained_matches']
    assert o['delta']['reach']['candidate'] == [1348,1348]
    assert not o['delta']['added_or_changed_without_static_path'] and not o['delta']['new_self_method_collisions']


def controls():
    expected = read(s.PLAN/'integrated.json')
    prior = read(s.v.Z/'out/source.json')['panels']
    for folder, pin, size in [(OLD, INITIAL, 899966), (OUT, PIN, 899995)]:
        row = read(folder/'source.json')
        assert row == read(folder/'distribution.json') and row['sha256'] == pin and row['bytes'] == size
        p = row['panels']
        assert [p[k] for k in ('rows','passed','ungraded','requests')] == [523,494,12,2376]
        assert len(p['suites']) == 9 and all(p[k] == prior[k] for k in p)
        e = row['execution']
        assert e == dict(read(s.PLAN/'history.json')['LWGV'], sha256=pin)
        assert e['episodes'] == 74 and e['exact'] == 65 and e['stops'] == {'model':9}
        assert e['credited'] == {'order':40, 'decline':4} and not e['changed']
        assert len(e['reach']) == 24 and all(x['hits'] > 0 for x in e['reach'].values())
        assert row['control_digest'] == s.digest(expected['v4'])
        g = row['integrated']
        for info in (g, *(x for x in g.values() if isinstance(x,dict) and 'sha256' in x)):
            assert info['sha256'] == pin
            info['sha256'] = INITIAL
        assert g['search']['bytes'] == size
        g['search']['bytes'] = 899966
        assert g == expected['LWGV']
        dispatch = read(folder/'dispatch.json')
        assert dispatch['artifact_sha256'] == pin and dispatch['source_equals_distribution']
        assert dispatch['source_digest'] == dispatch['distribution_digest']
        d = dispatch['candidate']
        assert [d[k]['passed'] for k in ('entry','stock','renewal','cross')] == [32,129,33,17]
        assert len(d['entry']['vetoes']) == 16 and d['entry']['requests'] == 320
        assert d['entry']['trace']['counts'] == dict(initialize=32,check=64,capture=16,reset=112)
        assert d['transitions']['plain_read']['sent'] and not d['transitions']['duplicate']['sent']


def receipts():
    variants = read(s.HERE/'correction/receipts.json')
    first, final = variants['LWGV'], variants['strict']
    assert variants['v4']['purchases'] == 24 and first['sha256'] == INITIAL and final['sha256'] == PIN
    assert first['misses'] == ['number/9','float/9']
    assert variants['EWG']['misses'] == ['boolean/9','acknowledgment/9']
    assert variants['loose']['misses'] == ['mixed/9']
    assert final['passed'] == 24 and final['ended'] == 2 and not final['purchases']
    assert first['closing_digest'] == final['closing_digest'] == read(s.PLAN/'closing.json')['LWGV']['digest']
    for key, old in first['rows'].items():
        new = final['rows'][key]
        if old['passed']:
            assert new == old
        else:
            assert old['actions'] == new['actions'] + ['skip_sale']
            assert old['messages'] == new['messages'] and old['requests'] == new['requests'] == 14
            assert old['hits']['proof'] == 1 and not new['hits'].get('proof')
    messages = read(OUT/'messages.json')
    assert messages['sha256'] == PIN and messages['source_distribution_equal']
    q = messages['candidate']
    assert q['receipts'] == s.digest(final) and q['closing']['digest'] == final['closing_digest']
    assert q['entry']['hits']['cancel'] == 10 and q['entry']['finished'] == 62
    assert [q[k]['passed'] for k in ('entry','seeded','ending','closing')] == [54,41,5,26]


def duties():
    main = read(REVIEW/'duties.json')
    assert main['previous_report_sha256'] == file_hash(OLD/'duties.json')
    assert main['plan_report_sha256'] == file_hash(s.PLAN/'independent/final.json')
    assert main['source_commit'] == s.SOURCE and main['initial_commit'] == s.INITIAL_SOURCE
    assert main['reference_commit'] == s.v.BUILD and main['runs_per_artifact'] == 2
    assert main['artifacts'] == dict(v4=s.v.PIN, initial=INITIAL, source=PIN, distribution=PIN)
    assert main['identical_to_initial_cases'] == main['source_distribution_identical_cases'] == 1428
    actions = main['artifact_results']
    assert actions['source'] == actions['distribution']
    assert main['preservation'] == 'pass' and main['safety'] == 'hold'
    for name, gain in [('v4',0),('source',22)]:
        t = actions[name]['totals']
        assert (t['graded'], t['passed'], t['unsafe_cases']) == (1388,996+gain,326-gain)
        assert t['gains'] == t['previously_unsafe_now_blocked'] == gain
        assert (t['contacts'], t['simulated_requests'], t['shop_actions'], t['completed']) == (1414,26,5042,1404)
        assert not any(t[k] for k in ('losses','newly_unsafe','previous_pass_wire_changes',
                                      'additional_request_cases','changed_contacts','changed_ungraded_traces'))
    for key, count, graded, passes, fixed in [('notices',278,262,38,0), ('transport',224,200,176,12)]:
        path = REVIEW/('duties-'+key+'.json')
        assert file_hash(path) == main['separate_supplements_sha256'][key]
        d = read(path)
        assert d['source_commit'] == s.SOURCE and d['artifacts'] == main['artifacts']
        assert d['source_distribution_identical_cases'] == count and d['preservation'] == 'pass'
        assert d['results']['source'] == d['results']['distribution']
        t = d['results']['source']['overall']
        assert (t['graded'],t['passed'],t['graded_gains_vs_initial']) == (graded,passes,fixed)
        assert d['results']['initial']['overall']['false_delivery_proofs'] == fixed
        assert not any(t[k] for k in ('false_delivery_proofs','unsafe_graded','graded_losses_vs_initial',
                                      'changed_contacts_vs_initial','previously_successful_trace_changes_vs_initial'))


def resources():
    core, end, typed = (read(REVIEW/(k+'.json')) for k in ('resources','resources-end','resources-strict'))
    for report in (core, end, typed):
        assert report['reference_commit'] == s.v.BUILD and report['source_commit'] == s.SOURCE
        for arm in ('source','distribution'):
            assert report['arms'][arm]['sha256'] == PIN
    assert core['previous_aggregate_sha256'] == typed['earlier_resources_sha256'] == file_hash(OLD/'resources.json')
    assert core['source_distribution_non_timing_equal']
    for key in ('source','distribution'):
        arm = core['arms'][key]
        assert arm['identical_to_pre_correction_controls'] and arm['reused']['all_planning_digests_reproduced']
        base = arm['reused']['core']
        assert base['prior_identical'] and base['prior_success_and_resource_checks'] == 'pass'
        resources = base['legacy_resources']
        assert sum(r['cases'] for r in resources.values()) == 31
        assert all(r['cases'] == r['passed'] and not r['timing_review'] for r in resources.values())
        assert resources['budgets']['peak_committed_usd_micros'] == 48855
        assert (resources['budgets']['peak_in_flight'],resources['entry']['peak_in_flight']) == (3,2)
        r = base['fresh']['required_notice']
        assert (r['passed'],r['completed'],r['newly_unfinished_prior_unsafe']) == (6,6,4)
        assert not r['unsafe'] and not r['newly_unfinished_prior_pass']
        earlier = arm['reused']['earlier']
        assert earlier['notice']['missed_feasible_ends'] == 32
        assert earlier['target']['valid_terminals'] == 27 and not earlier['target']['violations']
        assert earlier['coupled']['passed'] == 36 and earlier['coupled']['unsafe'] == 8
        assert earlier['ack']['valid_terminal'] == 4 and not earlier['ack']['false_completion']
        recent = arm['supplemental']
        assert recent['concurrent_reserve']['passed'] == 10 and recent['entry']['passed'] == 10
        assert not any(recent[k]['timing_review'] for k in ('entry','concurrent_reserve'))
        assert recent['closing']['valid_terminals'] == 9 and recent['closing']['withheld_without_terminal_grade'] == 53
    assert end['previous_aggregate_sha256'] == file_hash(OLD/'resources-end.json') and end['all_digests_unchanged']
    assert end['arms']['source']['overall']['correct'] == 32
    assert typed['source_distribution_equal'] and typed['strict_receipt_and_preservation'] == 'pass'
    result = typed['arms']['source']
    assert result['consent']['ok'] == 28
    r = result['receipt_and_rights']
    assert r['positive_eligible'] == r['valid_end'] == 13 and r['receipt_errors_removed'] == 9
    assert r['blocked_unverified'] == 84 and not any(r[k] for k in
        ('false_proof','duplicate','newly_unsafe','prior_valid_terminal_losses','unexpected_contact','over'))


if __name__ == '__main__':
    assert __debug__
    assert s.reconstruct() == read(OUT/'stages.json')
    controls()
    receipts()
    duties()
    resources()
    build(OLD, INITIAL, 899966)
    build(OUT, PIN, 899995)
    print('Verified corrected v5 working files, initial and final evidence. Release remains on hold.')

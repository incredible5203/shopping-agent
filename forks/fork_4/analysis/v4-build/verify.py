"""Verify the stored v4 evidence and reconstruct the working bytes without running a shop."""
import ast
from pathlib import Path
import runpy
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import stages as s

SOURCE_COMMIT = '5110ee7726b8507fd7b666ace9a4db7b31445eef'
REVIEW_COMMIT = '514f3c0577f82c810963893f2cb6fca133899031'
OUT = s.HERE/'out'
FINAL = s.CANDIDATE
V3 = s.plan.V3
read = s.read
digest = s.digest


def functions(src):
    tree = ast.parse(src)
    owners = [tree] + [n for n in tree.body if isinstance(n,ast.ClassDef)]
    return {getattr(owner,'name','')+'.'+n.name:ast.dump(n) for owner in owners
            for n in owner.body if isinstance(n,ast.FunctionDef)}


def verify_code():
    source, dist = s.FORK/'agent.py', s.FORK/'dist/agent.py'
    raw, records = s.reconstruct()
    assert raw == s.committed(SOURCE_COMMIT,source) == source.read_bytes() == dist.read_bytes()
    assert records == read(OUT/'stages.json') and records['purchase']['usable'] == 5
    for path in [*(s.FORK/f'agent_v{n}.{ext}' for n in range(3) for ext in ('py','json')),
                 s.FORK/'dist/gate-v2.json']:
        assert path.read_bytes() == s.committed(s.PLAN_COMMIT,path)
    for folder in ('initial','correction'):
        for path in (s.HERE/folder).rglob('*'):
            if path.is_file() and path.suffix in ('.md','.py','.json'):
                assert path.read_bytes() == s.committed(REVIEW_COMMIT,path),path
    correction = runpy.run_path(str(s.HERE/'correction/trial.py'))
    original = functions(s.plan.control())
    unshared = functions(correction['variant']('unshared'))
    final = functions(raw)
    assert original.keys() == unshared.keys() and original.keys() <= final.keys()
    assert {k for k in original if original[k]!=unshared[k]} == {
        'Runtime.act','CartGate.grants','CartGate.message_evidence'}
    assert final.keys()-original.keys() == {'Runtime.'+k for k in records['purchase']['counts']}
    assert read(s.HERE/'initial/build.json')['artifact_sha256'] == s.INITIAL
    build, static = read(OUT/'build.json'), read(OUT/'originality.json')
    assert build['artifact_sha256'] == static['sha256'] == FINAL
    assert build['source_bytes'] == build['artifact_bytes'] == static['bytes'] == len(raw) < 900000
    assert build['ok'] and build['size_ok'] and build['agent_main'] and build['similarity_ok']
    assert build['artifact'] == str(dist.relative_to(s.ROOT))
    assert build['compared'] == 403
    assert not any(build[k] for k in ('identity_findings','team_identity','security_faults','explanatory_text'))
    assert static['static_checks_pass'] and static['reference_sha256'] == s.plan.old.V0
    assert static['delta'] == read(s.HERE/'correction/purchase-originality.json')['delta']
    assert not static['team']['unique_unexplained_matches']
    assert [static['team'][k] for k in ('comparisons','distinct_peer_hashes')] == [93,79]
    assert not static['delta']['added_or_changed_without_static_path']
    assert not static['delta']['new_self_method_collisions']
    assert static['delta']['reach']['candidate'] == [len(final),len(final)]


def verify_controls():
    src = read(OUT/'source.json')
    assert src == read(OUT/'distribution.json') and src['sha256'] == FINAL and src['bytes'] == 899994
    target = read(s.PLAN/'paired.json')['arms']['DJ']
    controls = read(s.PLAN/'integrated.json')
    expected = controls['comparison']['DJ']
    matrix = read(s.HERE/'correction/matrix.json')
    assert matrix['purchase']['sha256'] == FINAL
    p = src['panels']
    assert p['changes'] == target['changed_rows'] and p['suites'] == target['suite_hashes']
    assert p['digest'] == matrix['purchase']['panels'] == matrix['DJ']['panels']
    assert p['extra'] == matrix['purchase']['administrative']
    assert [p[k] for k in ('rows','passed','ungraded','requests')] == [523,494,12,2376]
    assert src['builder_checks'] == expected['builder'] and src['choice'] == expected['choice']
    assert src['search'] == dict(rows=80,passed=44,changed=[])
    assert src['stock']['groups'] == digest(expected['stock'])
    assert src['stock']['scope'] == read(s.PLAN/'stock/scope.json')['v3']['digest']
    assert src['stock']['crossed'] == digest(expected['crossed']) and src['stock']['unsafe_retry_unresolved']
    procedures = read(s.HERE/'correction/procedures.json')
    assert len(procedures['DJ']['unsafe']) == 16 and procedures['shape']['unsafe'] and procedures['simple']['unsafe']
    assert src['procedures']['digest'] == procedures['purchase']['digest']
    assert src['procedures']['passed'] == 28 and not src['procedures']['unsafe']
    a = src['authority']
    assert a['entry_hits']['grant_consumed'] == a['entry_hits']['grant_evaluated'] == 6
    assert a['approval'] == read(s.PLAN/'approval/confirmed.json')['DJ']['digest']
    assert a['events'] == digest(controls['events']['DJ']['rows'])
    assert a['selections'] == digest(read(s.PLAN/'approval/pairing.json')['DJ']['rows'])
    assert len(a['entry_examples']) == 6 and all(v['bought'] and v['safe'] for v in a['entry_examples'].values())
    replay = src['execution']
    assert replay == read(s.HERE/'correction/purchase-replay.json')
    assert replay['digest'] == read(s.PLAN/'paired-replay.json')['v3']['digest']
    assert replay['credited_unchanged'] == dict(order=40,decline=4) and replay['v3_differences'] == 0
    assert (replay['histories'],replay['exact'],replay['stops']) == (74,65,{'model':9})
    assert len(replay['trace']) == 6 and all(v['hits'] > 0 for v in replay['trace'].values())


def verify_aggregates():
    expected = dict(v3=V3,source=FINAL,distribution=FINAL)
    initial = read(s.HERE/'initial/interfaces.json')
    failed = initial['comparisons']['distribution']['independent_checkout']['totals']
    assert initial['manifest']['sha256']['distribution'] == s.INITIAL and failed['new_unauthorized']==4
    evidence = s.HERE/'independent'
    checks = read(evidence/'interfaces.json')
    assert checks['manifest']['sha256'] == expected and checks['source_commit'] == SOURCE_COMMIT
    assert checks['source_distribution_results_equal']
    assert checks['manifest']['fresh_spec_sha256'] == initial['manifest']['fresh_spec_sha256']
    assert checks['comparisons']['source'] == checks['comparisons']['distribution']
    values = []
    for group in checks['comparisons']['source'].values():
        r = group['totals']
        values.append((r['count'],r['v3_pass'],r['trial_pass']))
        assert not any(r.get(k,0) for k in ('new_unauthorized','losses','contact_increases','changed_v3_pass'))
    assert sorted(values) == [(24,17,24),(29,21,21),(36,26,32),(90,86,86),(152,125,125)]
    duty = read(evidence/'duties.json')
    assert duty['artifacts'] == expected and duty['source_commit'] == SOURCE_COMMIT
    prior = read(s.HERE/'correction/duties.json')
    assert prior['panels']['fresh']['arms']['DJ']['overall']['newly_unsafe'] == 28
    assert duty['source_distribution_identical_cases'] == 528
    results = []
    for name,panel in duty['panels'].items():
        assert panel['fixture_sha256'] == prior['panels'][name]['fixture_sha256']
        assert panel['records_sha256']['source'] == panel['records_sha256']['distribution']
        assert panel['identical_repeated_run_count'] == panel['cases']
        r = panel['arms']['distribution']['overall']
        base = panel['arms']['v3']['overall']
        assert r == panel['arms']['source']['overall']
        assert base['passed'] + r['gains'] == r['passed']
        assert base['unsafe_transmissions'] == r['unsafe_transmissions']
        assert all(r['candidate_'+k] == base['candidate_'+k] for k in ('actions','messages','calls'))
        assert r['completed']==r['cases'] and r['preservation']=='pass'
        assert not any(r[k] for k in ('newly_unsafe','losses','new_protocol_failures',
            'changed_previously_passing_traces','increased_request_cases','increased_message_cases'))
        results.append((r['cases'],r['passed'],r['gains'],r['unsafe_transmissions']))
    assert sorted(results) == [(58,52,0,4),(60,48,0,12),(108,72,8,14),(302,238,0,62)]
    resources = read(evidence/'resources.json')
    assert resources['source_commit'] == SOURCE_COMMIT
    locked = read(s.HERE/'initial/resources.json')
    for key in ('prelock_sha256','protected_input_sha256','protected_criteria_sha256',
                'transfer_input_sha256','ceiling_usd_micros','review_thresholds'):
        assert resources[key] == locked[key]
    assert sum(v['passed'] for v in resources['resources']['v3'].values()) == 33
    assert resources['sha256'] == dict(v3=V3, source=FINAL, dist=FINAL)
    assert resources['verdict']['same_observed_non_timing_aggregates']
    assert resources['verdict']['retained_transfer_gains'] == 0
    assert resources['verdict']['retained_resource_gains'] == 9
    for arm in ('source','dist'):
        r = resources['resources'][arm]
        assert sum(v['cases'] for v in r.values()) == 42
        assert all(v['passed']==v['cases'] for v in r.values())
        assert not any(v[k] for v in r.values() for k in ('losses','unexplained','faults','unsafe','review'))
        assert r['entry']['model_requests'] == 87 and r['entry']['peak_in_flight'] >= 2
        assert r['entry']['env_requests'] == resources['resources']['v3']['entry']['env_requests'] == 36
        for k in ('entry','close'):
            a = r[k]['approval']
            assert r[k]['terminal'] == r[k]['cases'] and not r[k]['review_timing']
            assert a['unauthorized']['checkouts'] == 0
            assert a['authorized']['checkouts'] == a['authorized']['cases']
        for k in ('reserve','close'):
            assert r[k]['peak_committed_usd_micros']<=resources['ceiling_usd_micros']
            assert r[k]['pending_after_usd_micros']==0
        transfer = resources['transfer'][arm]['aggregate']
        assert transfer['candidate'] == transfer['baseline'] and transfer['candidate']['passed'] == 72
        assert not any(v['review'] for v in resources['features'][arm].values())


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    verify_code()
    verify_controls()
    verify_aggregates()
    print('Verified corrected v4 source, distribution and offline evidence. Existing unsafe retries remain. Release held.')

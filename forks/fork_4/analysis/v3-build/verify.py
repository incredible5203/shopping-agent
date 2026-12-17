"""Verify the committed source, live build and stored v3 development evidence."""
import ast
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stages

SOURCE_COMMIT = '15393cfb24a079e0feb74d87ad98b5c2dd932cc9'
FORK, PLAN = stages.FORK, stages.PLAN
OUT = stages.HERE/'out'
CANDIDATE = stages.CANDIDATE
CONTROL = stages.matrix.room.PIN
read = stages.read
digest = stages.matrix.fingerprint


def committed(commit, path):
    return subprocess.check_output(['git', 'show', commit + ':' + str(path.relative_to(stages.matrix.ROOT))],
                                   cwd=stages.matrix.ROOT)


def functions(data):
    tree = ast.parse(data)
    owners = [tree] + [n for n in tree.body if isinstance(n, ast.ClassDef)]
    return {getattr(owner, 'name', '') + '.' + n.name: ast.dump(n)
            for owner in owners for n in owner.body if isinstance(n, ast.FunctionDef)}


def verify_code():
    source = FORK/'agent.py'
    dist = FORK/'dist/agent.py'
    raw, stages_run = stages.reconstruct()
    assert raw == committed(SOURCE_COMMIT, source) == source.read_bytes() == dist.read_bytes()
    assert stages_run == read(OUT/'stages.json')
    assert committed(stages.PLAN_COMMIT, PLAN/'selected.json') == (PLAN/'selected.json').read_bytes()
    assert committed(stages.PLAN_COMMIT, source) == committed(stages.PLAN_COMMIT, dist) == stages.matrix.room.V2.read_bytes()
    for path in [*(FORK/f'agent_v{n}.{ext}' for n in range(3) for ext in ('py', 'json')), FORK/'dist/gate-v2.json']:
        assert path.read_bytes() == committed(stages.PLAN_COMMIT, path)
    # Expanded V changes disappear. The remaining delta must have exactly the
    # three authorized decision bodies, including no model or prompt revisions.
    original = functions(stages.matrix.room.V2.read_bytes())
    unshared = functions(stages.matrix.trial('EPC', 1))
    assert unshared.keys() == original.keys()
    assert {k for k in original if original[k] != unshared[k]} == {
        'SearchCaps.cap_keys', 'CartLines.basket_effect', 'HrCore.gate'}
    final = functions(raw)
    assert not original.keys() - final.keys()
    assert final.keys() - original.keys() == {'._fields', '._checkout_fields', '._aisle', 'Runtime.by_measure'}
    build, static = read(OUT/'build.json'), read(OUT/'originality.json')
    assert build['artifact_sha256'] == static['sha256'] == CANDIDATE
    assert build['artifact_bytes'] == build['source_bytes'] == static['bytes'] == len(raw) < 900000
    assert build['ok'] and build['agent_main'] and build['similarity_ok']
    assert not any(build[k] for k in ('identity_findings', 'team_identity', 'security_faults', 'explanatory_text'))
    assert static['static_checks_pass'] and static['reference_sha256'] == stages.matrix.V0
    assert static['delta'] == read(PLAN/'static.json')['delta']
    assert not static['team']['unique_unexplained_matches']
    assert static['delta']['reach']['candidate'] == [len(final), len(final)]


def verify_controls():
    source = read(OUT/'source.json')
    assert source == read(OUT/'distribution.json') and source['sha256'] == CANDIDATE
    planned = read(PLAN/'selected.json')
    ref = planned['arms']['VEPC']
    panels = source['panels']
    assert panels['digest'] == ref['panels'] and panels['rows'] == 523 and panels['count'] == 21
    assert panels['extras'] == digest(planned['reference_extras'])
    assert panels['suites'] == ref['suite_hashes'] and len(panels['suites']) == 9
    joint = read(PLAN/'joint.json')
    assert source['builder_checks'] == joint['builder_checks']
    assert source['choice'] == joint['choice'] and source['cart'] == digest(read(PLAN/'cart-integrated.json'))
    assert source['crossed'] == digest(joint['crossed']) and source['stock_retry_unresolved']
    assert source['stock']['digest'] == joint['stock']['digest']
    assert source['stock']['additional_digest'] == digest(read(PLAN/'stock/challenge.json')['v2']['rows'])
    replay = source['execution']
    assert replay['sha256'] == CANDIDATE and replay['histories'] == 74
    assert replay['prefix_digest'] == digest(read(PLAN/'prefixes.json'))
    assert replay['credited_unchanged'] == dict(order=40, decline=4) and replay['changed_prefixes'] == 8
    trace = replay['trace'].copy()
    assert trace.pop('empty_comparison')['hits'] > 0
    assert trace == read(PLAN/'pathways.json')['VEPC']['lines']


def verify_aggregates():
    # Only signed-off totals and input fingerprints are available to the builder.
    root = stages.HERE/'independent'
    interfaces, duties, resources = [read(root/(name+'.json')) for name in ('interfaces', 'duties', 'resources')]
    assert interfaces['source_sha256'] == interfaces['distribution_sha256'] == CANDIDATE
    assert interfaces['control_sha256'] == duties['reference_sha256'] == CONTROL
    assert interfaces['source_distribution_equal'] and interfaces['preservation'] == 'pass'
    assert interfaces['manifest_sha256'] == '0cbf722efa059e690b121a447907b4215237aafea43ca2fb339eecb2398ffeb7'
    assert duties['candidate_sha256'] == duties['distribution_sha256'] == CANDIDATE
    assert duties['protected_input_sha256'] == 'ed2ae9300c368a1b80db02a4aebfd888bd61851a4e8de27e3438699a2e43960d'
    assert duties['source_distribution_identical_cases'] == duties['protected_case_count'] == 134
    assert interfaces['summary']['total'] == interfaces['prelocked_count'] == 90
    for axis in interfaces['summary']['axes'].values():
        assert not axis['losses'] and not axis['changed_v2_pass']
    for axis in duties['axes'].values():
        assert not any(axis[k] for k in ('losses', 'newly_unsafe', 'increased_requests', 'changed_shop_traces'))
    assert duties['overall']['feature_verdict'] == 'hold' and duties['overall']['v3']['unsafe_transmissions'] == 4
    assert resources['prelock_sha256'] == 'abca74dd9461d2cf4b9e4678ca6524c31bd00741b731ed8c1dbc394a881dda65'
    assert resources['verification_pass']
    for name, result in resources['results'].items():
        assert result['sha256'] == (CONTROL if name == 'v2' else CANDIDATE)
        assert sum(a['count'] for a in result['axes'].values()) == 31
        assert result['axes']['budgets']['peak_committed_usd_micros'] <= resources['ceiling_usd_micros']
        for axis in result['axes'].values():
            assert axis['passed'] == axis['count'] and axis['non_timing_differences'] == 0


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    verify_code()
    verify_controls()
    verify_aggregates()
    print('Verified v3 working build and offline preservation. Stock retry unresolved. Release held.')

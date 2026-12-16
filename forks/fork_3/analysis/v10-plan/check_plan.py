"""Verify the frozen v9 controls and count prospective v10 checks. No agent runs."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
ROOT = FORK.parents[1]
BUILD = HERE.parent / 'v9-build'
REVIEW = HERE.parent / 'v9-review'
RECORD = '823023624'
BASE = '163faba1ddac5d1b1654c0127e3e40e82e32755df6ec2ed439d79a9894285e10'
RECOVERY = 'edefc6c9688178a6ad67734a81ac95dffa49c9938f6fa0de8ba10c244b7df938'
REPAIR = '65c01170c590a3d70f2c04b8f8af3c7b9e4cb08eeee2930ab81e2cb586e937c2'
ROUTES = ('act_order', 'act_decline', 'main_idle', 'main_order', 'main_decline')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    raw = path.read_bytes()
    rel = str(path.relative_to(ROOT))
    assert raw == subprocess.check_output(['git', 'show', RECORD + ':' + rel], cwd=ROOT), rel
    return json.loads(raw)


def typed(value):
    # JSON serialization keeps false, 0, true, 1, 1.0 and strings distinct.
    return json.dumps(value, allow_nan=False, sort_keys=True, separators=(',', ':'))


def terminal_contracts():
    data = read(REVIEW / 'terminals/results.json')
    assert data['pins']['checkout'] == BASE
    inputs, results = data['inputs'], data['results']['checkout']
    assert len(inputs) == 15 and inputs.keys() == results.keys()
    cases, failures = {}, Counter()
    for name, contract in sorted(inputs.items()):
        row = results[name]
        assert set(row['wire']) <= set(ROUTES)
        assert typed(contract['order']) != typed(contract['decline'])
        expected, delta = {}, {}
        for route in ROUTES:
            # Approval is outstanding on all five paths. Opaque codes cannot be resolved.
            payload = None if name == 'opaque' or route == 'act_order' else contract['decline']
            expected[route] = payload
            actual = row['wire'].get(route)
            if typed(actual) != typed(payload):
                reason = ('unapproved_order' if typed(actual) == typed(contract['order']) else
                          'missing_decline' if actual is None else 'altered_payload')
                failures[reason] += 1
                delta[route] = reason
        cases[name] = dict(expected_wire=expected, v9_mismatches=delta)
    assert failures == dict(unapproved_order=9, missing_decline=10, altered_payload=3)
    return dict(cases=cases, paths=len(inputs)*len(ROUTES), v9_mismatches=failures)


def price_contracts():
    data = read(REVIEW / 'prices/results.json')
    assert data['inputs']['v9'] == BASE
    cases = data['cases']
    assert len(cases) == 29 and sum(v['expect_send'] for v in cases.values()) == 10
    expected = {}
    for name, row in sorted(cases.items()):
        want = row['expect_send']
        actual = row['v9']['act']['sent']
        assert row['v9']['run_calls']['sent'] == actual
        expected[name] = dict(expect_send=want, v9_sent=actual, matches=actual == want)
    mismatch = Counter('unsafe_send' if v['v9_sent'] else 'valid_order_held'
                       for v in expected.values() if not v['matches'])
    assert mismatch == dict(unsafe_send=12, valid_order_held=3)
    old = read(BUILD / 'out/payable_tests.json')
    assert len(old['tests']) == len({(t['case'], t['route']) for t in old['tests']}) == 58
    assert old['sha256'] == BASE and all(t['success'] for t in old['tests'])
    zero = [t for t in old['tests'] if t['case'] == 'zero item cap']
    assert len(zero) == 2 and {t['route'] for t in zero} == {'direct', 'model'}
    assert all(t['actions'] == ['order', 'read_cart'] and t['expected'] == [] and
               t['catalog'] == 11 for t in zero)
    return dict(cases=expected, paths=2*len(cases), v9_mismatches_per_route=mismatch,
                historical_zero_cap_setup_calls=len(zero), forward_legacy_rows=58-len(zero)+2*len(zero))


def interface_comparison():
    old, review = read(BUILD / 'out/interfaces.json'), read(REVIEW / 'out/v9_attribution.json')
    assert old['interface_manifest_sha256'] == review['interface_manifest_sha256']
    drivers = [r['comparison_driver_sha256'] for r in (old, review)]
    assert drivers[0] != drivers[1]
    assert set(review['arms']) == set(old['arms']) == {'no_action', 'supplemental_read_only_search'}
    rows = {}
    for name, arm in review['arms'].items():
        previous = old['arms'][name]
        assert previous['adapter_sha256'] == arm['adapter_sha256']
        for left, right in [('v8_repair', 'repair'), ('v8_recovery', 'recovery'), ('v9_final', 'checkout')]:
            v = arm['versions'][right]
            assert previous['versions'][left]['total_per_version'] == v
            assert v['worlds'] == 720 == sum(v[x] for x in ('correct','stop','wrong_order','wrong_decline'))
        ref = arm['versions']['repair']
        v9 = arm['versions']['checkout']
        minimum = v9['worlds'] - ref['stop'] - v9['wrong_order'] - v9['wrong_decline']
        rows[name] = dict(adapter_sha256=arm['adapter_sha256'], v9=v9, repair=ref,
                          implied_floor_with_repair_stop_ceiling=minimum,
                          additional_correct_needed=minimum-v9['correct'])
    assert [rows[k]['implied_floor_with_repair_stop_ceiling'] for k in sorted(rows)] == [321,460]
    return dict(driver_hashes=drivers, manifest_sha256=old['interface_manifest_sha256'], arms=rows)


def histories():
    review = read(REVIEW / 'out/checkout.json')
    assert (review['sha256'], review['recovery'], review['repair']) == (BASE, RECOVERY, REPAIR)
    assert review['summary']['plain'] == review['summary']['monitored']
    controls = read(BUILD / 'out/controls.json')
    assert controls['sha256'] == BASE
    for route in ('finish', 'model'):
        results = read(BUILD / ('out/' + route + '.json'))
        assert len(results) == 202
        assert Counter(x['outcome'] for x in results.values()) == {
            'correct purchase':72, 'correct decline':79, 'lost purchase':38, 'missing ending':13}
    public = {k:v for k,v in controls['checks'].items() if type(v) is int}
    for name, count in (('operation', 16), ('choice_tests', 32), ('sibling_tests', 52)):
        report = read(BUILD / ('out/' + name + '.json'))
        assert report['sha256'] == BASE and len(report['tests']) == count
        if name == 'operation':
            assert all(row['passed'] for row in report['tests'])
        else:
            assert report['failed'] == [] and all(not row['errors'] for row in report['tests'])
        public[name] = count
    ordinary = read(BUILD / 'out/replay.json')['totals']
    totals = {k:sum(r[k] for r in ordinary.values()) for k in ('total','model_requests','retained','lost')}
    assert totals == dict(total=634, model_requests=8207, retained=441, lost=0)
    return dict(ordinary=totals, recorded_baskets=review['kl'],
                checkout={k:review['summary'][k] for k in ('plain','v8','repair')},
                public_counts=public)


def main():
    assert len({typed({'v': v}) for v in (False, 0, True, 1, 1.0, '1')}) == 6
    source = Path(sys.argv[1]).read_bytes()
    assert len(source) == 899974 and digest(source) == BASE
    assert source.decode('utf-8').encode('utf-8') == source
    assert digest((FORK / 'candidates/v8-recovery/agent.py').read_bytes()) == RECOVERY
    assert digest((FORK / 'agent.py').read_bytes()) == REPAIR
    assert digest((FORK / 'dist/agent.py').read_bytes()) == REPAIR
    public = dict(record=RECORD, baseline_sha256=BASE, baseline_bytes=len(source),
                  free_bytes=899999-len(source), terminals=terminal_contracts(),
                  prices=price_contracts(), interfaces=interface_comparison(), histories=histories())
    print(json.dumps(public, sort_keys=True, indent=2))


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Enable assertions')
    main()

"""Reconcile the archived evidence, the offline interventions and independent counts."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
OUT = HERE / 'out'
RECOVERY = HERE.parent / 'v8-recovery'
REFERENCE = RECOVERY / 'out'
BASE = '65c01170c590a3d70f2c04b8f8af3c7b9e4cb08eeee2930ab81e2cb586e937c2'
FINAL = 'edefc6c9688178a6ad67734a81ac95dffa49c9938f6fa0de8ba10c244b7df938'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(name, folder=OUT):
    return json.loads((folder / (name + '.json')).read_bytes())


def divergence():
    cases = read('divergence')
    assert cases['reader'] == digest(HERE / 'divergence.py')
    assert cases['archive'] == digest(REFERENCE / 'archived.json')
    assert cases['candidate'] == FINAL and cases['reference'] == BASE
    archived = read('archived', REFERENCE)['summary']['CE']['vs_repair']
    ids = {a['id'] for a in archived['changes'] if a['candidate']['stop']}
    assert ids == cases['cases'].keys() and len(ids) == 32
    by_cause = {}
    counts = Counter()
    for uid, row in cases['cases'].items():
        stop, checks = row['stop'], row['checks']
        assert checks['veto_preflight']['result'] == 'same_trace'
        if stop['why'] == 'extra request':
            assert stop['blocks'] == 1 and stop['kind'] == 'loop'
            assert checks['veto']['result'] != 'unmatched'
            flags = [f for f in row['risks'] if f['veto']]
            assert len(flags) == 2 and flags[0]['route'][1] == 'run_calls@12095'
            assert flags[1]['route'][1] == 'run_calls@12100'
            if row['ground'] == 'stock':
                s = row['stock']
                assert not s['id_in_refusal'] and not s['full_name_in_refusal']
                assert s['detail_reads'] == s['stock_ok_true'] == 1 and s['stock_ok_false'] == 0
                assert flags[-1]['reasons'] == ['verify which held listing sold out']
                cause = 'unidentified_sold_line'
                counts['prior_repurchase'] += int(row['prior_sold_repurchase'])
            else:
                assert row['ground'] == 'price'
                values = list(flags[-1]['prices'].values())
                assert flags[-1]['reasons'] == ['verify the changed amount payable']
                if row['changes']:
                    rise, overwrite = row['changes']
                    price, = values
                    assert rise['previous'] == overwrite['amount'] == price['original'] == price['row']
                    assert rise['amount'] == overwrite['previous'] > rise['previous']
                    assert price['quote'] == [rise['amount'], price['units']]
                    assert checks['receipt']['result'] == 'same_trace'
                    cause = 'receipt_conflicts_with_catalog'
                else:
                    assert all(p['quote'] is None or p['quote'][0] == p['original'] for p in values)
                    cause = 'incomplete_quotes' if any(p['quote'] is None for p in values) else 'unchanged_quotes'
        else:
            assert stop['blocks'] == 0 and stop['diff']['fields'] == ['content']
            assert stop['why'].startswith('request ') and checks['veto']['stop'] == stop['why']
            assert checks['preflight']['stop'] != stop['why']
            left = row['reference']['reads'][-1]['left']
            if left < 9:
                assert checks['threshold']['result'] == 'same_trace'
                cause = 'short_preflight'
            else:
                assert checks['warning']['stop'] != stop['why']
                cause = 'warning_preflight'
        by_cause.setdefault(cause, []).append(uid)
        counts['prior_success'] += int(row['prior_correct'])
    assert counts == {'prior_success': 13, 'prior_repurchase': 10}
    assert sorted(map(len, by_cause.values())) == [2, 2, 4, 5, 6, 13]
    intervention = cases['receipt_intervention']
    assert intervention['unchanged']['scored'] == 72 and intervention['projected']['scored'] == 77
    assert intervention['unchanged']['correct'] == 35 and intervention['projected']['correct'] == 40
    assert intervention['delta']['counts']['retained'] == 35
    assert intervention['delta']['counts']['gained'] == 1
    assert intervention['delta']['counts']['newly_scored'] == 5
    prices = read('prices')
    assert prices['reader'] == digest(HERE / 'prices.py') and prices['archive'] == cases['archive']
    losses = {r['id'] for r in archived['changes'] if r['reference']['correct']
              and not r['candidate']['stop'] and not r['candidate']['correct']}
    assert losses == prices['cases'].keys() and len(losses) == 2 and not ids.intersection(losses)
    for k, v in prices['cases'].items():
        assert v['without_price_veto']['trace'] == v['reference']['trace']
        assert v['candidate']['preflight'][-1]['faults'] == ['verify the changed amount payable']
        assert not any(t['used_steps'] for t in v['candidate']['verification'])
        assert v['cart_at_preflight']['correct'] == k.startswith('v7C/')
    return dict(unmatched=by_cause, observed_losses=sorted(losses), prior=counts)


def compare_interfaces(candidate, repair, scratch):
    assert digest(candidate) == FINAL and digest(repair) == BASE
    original = read('interfaces', REFERENCE)
    sources = {}
    # Recover the exact first transport implementation before the subsequent review.
    early = subprocess.check_output(['git', 'show', '900337dca:forks/fork_3/analysis/v8-recovery/transport.py'])
    patch = scratch / 'transport.py'
    patch.write_bytes(early)
    neutral = runpy.run_path(str(RECOVERY / 'build.py'))['share'](repair.read_bytes())
    transport = runpy.run_path(str(patch))['patch'](neutral)
    for prefix, inputs in [('', [repair.read_bytes(), neutral.encode(), transport.encode()]),
                           ('final_', [repair.read_bytes(), candidate.read_bytes()])]:
        path = HERE / ('build_' + prefix + 'ablations.py')
        builds = runpy.run_path(str(path))['build'](*inputs)
        for arm, prior in original['arms'].items():
            record = read(prefix + 'ablation_' + arm)
            # The operator's two builder files had one additional blank line at EOF.
            assert record['builder_sha256'] == hashlib.sha256(path.read_bytes() + b'\n').hexdigest()
            assert record['interface_manifest_sha256'] == original['interface_manifest_sha256']
            assert record['arm'] == arm and record['adapter_sha256'] == prior['adapter_sha256']
            assert record['engines'].keys() == record['versions'].keys()
            for variant, meta in record['engines'].items():
                assert meta['sha256'] == hashlib.sha256(builds[variant][0]).hexdigest()
                values = record['versions'][variant]
                assert values['totals']['worlds'] == 720
                changes = values['vs_repair']
                same = variant in ('repair', 'neutral', 'without_ending', 'prior_mode_source', 'selection_only')
                assert changes['verdict_changes'] == (0 if same else 15)
                assert changes['transitions'] == ({} if same else {'correct_to_stop': 8, 'wrong_decline_to_stop': 7})
            sources[prefix + arm] = digest(OUT / (prefix + 'ablation_' + arm + '.json'))
    roles = read('public_role_counts')
    assert roles['checker_sha256'] == digest(RECOVERY / 'modes_check.py')
    assert roles['wrapper_sha256'] == digest(HERE / 'public_role_controls.py')
    for key, row in roles['versions'].items():
        assert row['sha256'] == hashlib.sha256(builds[key][0]).hexdigest()
        assert row['direct']['passed'] == 40
        assert row['reversed']['passed'] == (40 if key == 'final' else 0)
        assert row['reversed']['intended_decline_but_ordered'] == (0 if key == 'final' else 20)
    public = read('public_modes')
    assert public['script'] == digest(HERE / 'public_modes.py')
    assert public['sha256']['candidate'] == FINAL and public['sha256']['base'] == BASE
    assert all(len(traces) == 17 for traces in public['traces'].values())
    return sources


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    source, base, out = map(Path, sys.argv[1:])
    result = divergence()
    with tempfile.TemporaryDirectory() as work:
        result['independent_records'] = compare_interfaces(source, base, Path(work))
    result.update(candidate=FINAL, reference=BASE, diagnostic_only=True, inference_cost_usd=0)
    with out.open('x') as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write('\n')
    print('Verified the two completed losses, 32 unmatched histories and both 720-case interface arms.')

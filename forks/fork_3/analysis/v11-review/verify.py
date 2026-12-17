"""Reconcile aggregate stage transitions, public evidence, and offline coverage."""
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
assert __debug__
FILES = {
    'v11-review/interfaces.json': 'b04e969f9513551447bf426892852abcb18132235a324499924d7e310a5c261c',
    'v11-build/out/interfaces.json': '8a90e5606d27afa69f8d53b5c31d33874389a091ea0e25e8389470e787558aca',
    'v11-build/out/summary.json': 'c13bf59c6c0cd4e47e1221cf091194407996db4f5db3fb76e59163f51c7c6e46',
    'v10-build/out/audit.json': '78e076021dcdfb7f13997a2d700b492b308e352a5e135cb5eb83aee247200cb4',
    'v10-build/out/archived.json': 'f9d3498809784c76b15937cfd0d780c595ecb90ddcf52d1d8e4a8f04c92e840e',
    'v10-build/out/replay.json': '14a07181e53efeb500ab7ad57ed88419be587bfe30ea9c43c50e64b6b421a729',
}


def get(name):
    raw = (BASE/name).read_bytes()
    if name in FILES:
        assert sha256(raw).hexdigest() == FILES[name], name
    return json.loads(raw)


def reconcile(data, endpoints):
    assert data['controls_reproduced'] and (data['pairs_per_arm'], data['worlds_per_arm']) == (360, 720)
    for k in ('interface_manifest_sha256','comparison_driver_sha256','control_report_sha256','control_replay_sha256'):
        assert data[k] == endpoints[k]
    names = {k:k.replace('v11_final','v11_checkout') for k in endpoints['engine_sha256']}
    for k, alias in names.items():
        assert data['engine_sha256'][alias] == endpoints['engine_sha256'][k]
    for k, pin in get('v11-review/stages.json')['pins'].items():
        assert pin == data['engine_sha256']['v10_final' if k=='v10' else 'v11_'+k]
    for arm, row in data['arms'].items():
        prior = endpoints['arms'][arm]
        assert row['adapter_sha256'] == prior['adapter_sha256']
        versions, edges = row['versions'], row['comparisons']
        assert len(edges) == 78 and versions.keys() == data['engine_sha256'].keys()
        for k, alias in names.items():
            assert prior['versions'][k] == versions[alias]
        for k, edge in prior['comparisons'].items():
            assert edges[k.replace('v11_final','v11_checkout')] == edge
        totals = {k:v['total_per_version'] for k,v in versions.items()}
        classes = ('correct','wrong_order','wrong_decline','stop')
        for v in totals.values():
            assert sum(v[k] for k in classes) == v['worlds'] == 720
            assert v['correct_orders'] + v['wrong_order'] == v['orders']
            assert v['twin_measured'] == 360
            assert not any(v[k] for k in ('errors','hung','invalid_calls','responder_faults'))
        for a,b in combinations(versions, 2):
            edge = edges[a+'_to_'+b]
            transitions, pairs = edge['transitions'], edge['paired_counts']
            assert sum(transitions.values()) == edge['verdict_changes']
            for k, counts in pairs.items():
                assert counts['retained'] + counts['lost'] == totals[a][k]
                assert counts['retained'] + counts['gained'] == totals[b][k]
                if k in classes:
                    assert counts['lost'] == sum(transitions.get(k+'_to_'+j,0) for j in classes if k!=j)
                    assert counts['gained'] == sum(transitions.get(j+'_to_'+k,0) for j in classes if k!=j)
        # Disallow totals hiding exchanges or intervening reversals on any v11 branch.
        search = arm == 'supplemental_read_only_search'
        before = ('v10_final','v11_neutral','v11_A','v11_B','v11_T')
        after = ('v11_C','v11_core','v11_evidence','v11_schedule','v11_checkout')
        for name in before + after:
            assert totals[name] == totals['v10_final' if name in before else 'v11_checkout']
        for a,b in combinations([n for n in versions if n in before+after],2):
            e = edges[a+'_to_'+b]
            change = search and (a in before) != (b in before)
            direction = 'lost' if a in before else 'gained'
            kind = 'wrong_order_to_wrong_decline' if a in before else 'wrong_decline_to_wrong_order'
            assert e['transitions'] == ({kind:28} if change else {})
            for k,v in e['paired_counts'].items():
                n = v['lost'] + v['gained']
                assert n == (dict(wrong_order=28,wrong_decline=28,process_misses=25).get(k,0) if change else 0)
            if change:
                assert e['paired_counts']['process_misses'][direction] == 25
        yield arm, totals, edges


def bounds(data, endpoints):
    out = {}
    for arm, totals, edges in reconcile(data, endpoints):
        old, middle, final = [totals[v] for v in ('v9_final','v10_final','v11_checkout')]
        maximum = totals['v8_repair']['stop']
        change = edges['v9_final_to_v11_checkout']['paired_counts']
        assert not any(change[k]['gained'] for k in ('correct','correct_orders','wrong_order','process_misses'))
        assert change['stop']['lost'] == 0
        # Older screen, then keep every v11 wrong-order suppression, then
        # prohibit new wrong declines against BOTH v9 and v11 (intersection).
        ceiling = change['wrong_decline']['retained']
        old_floor = 720 - maximum - old['wrong_decline'] - middle['wrong_order']
        preserve = 720 - maximum - old['wrong_decline'] - final['wrong_order']
        strict = 720 - maximum - ceiling - final['wrong_order']
        gap = strict - final['correct']
        assert gap == final['stop'] - maximum + change['wrong_decline']['gained']
        assert preserve == old['correct'] + old['stop'] + change['wrong_order']['lost'] - maximum
        out[arm] = dict(prior_floor=old_floor, keep_v11_suppressions=preserve,
                        proposed_floor=strict, proposed_gap=gap, maximum_stops=maximum,
                        maximum_wrong_declines=ceiling, maximum_wrong_orders=final['wrong_order'],
                        min_v11_stops_to_correct=final['stop']-maximum,
                        min_v9_stops_to_correct=old['stop']-maximum,
                        min_correct_order_gain=(141 if final['orders'] else 0)-final['correct_orders'],
                        restore_correct=change['correct']['lost'], restore_orders=change['correct_orders']['lost'],
                        wrong_declines_added_vs_v9=change['wrong_decline']['gained'],
                        wrong_orders_suppressed_vs_v9=change['wrong_order']['lost'],
                        min_additional_after_restoration=strict-old['correct'])
    assert sorted(x['proposed_floor'] for x in out.values()) == [324,504]
    return out


def histories(summary, raw=None):
    if raw is not None:
        # Optional local reconciliation against full v11 logs, including trace and suite.
        reader = runpy.run_path(str(BASE/'v11-build/report.py'))
        assert reader['history'](raw, 'final') == summary['history']
    audit, archive, replay = [get('v10-build/out/'+k+'.json') for k in ('audit','archived','replay')]
    assert summary['history']['unchanged_replay_and_archive_except_digest']
    assert all(r['correct']==r['candidate_correct'] for r in replay['changes'])
    # v11's complete reports matched these three v10 files after removing the engine digest.
    ce = audit['groups']['CE']
    prior = get('v11-plan/baseline.json')
    join = runpy.run_path(str(BASE/'v11-plan/check_plan.py'))['coverage'](ce, archive)
    assert join == prior['d20']
    orders = {r['id']:r for r in ce['orders_audited']}
    repair = archive['summary']['CE']['vs_repair']
    losses = [r for r in repair['changes'] if r['reference']['correct'] and not r['candidate']['correct']]
    unavailable = Counter()
    resolved = []
    for r in losses:
        o = orders[r['id']]
        if r['candidate']['stop']:
            assert o['parity'] == 'not_comparable'
            unavailable[o['signals'][0]] += 1
        else:
            assert o['parity']=='agree' and r['candidate']['declines']==1
            state = ce['states'][o['state']]
            assert state['blocked'] and not state['payable'] and not state['receipt']
            resolved.append(dict(listed=state['due'],repair_charge=o['charged'],
                                 fault=state['faults'],steps_left=state['steps_left'],
                                 messages_left=state['messages_left']))
    assert len(resolved)==repair['counts']['lost']==1 and sum(unavailable.values())==9
    stops = Counter('changed messages' if "['messages']" in r['stop'] else r['stop'] for r in archive['unscored'])
    return dict(coverage=join, repair_comparison=repair['counts'], prior_pass_unscored_by_signal=unavailable,
                comparable_loss=resolved, unscored_checkout=stops,
                ordinary_differences_by_grade=Counter('pass' if r['correct'] else 'fail' for r in replay['changes']))


def main(source, raw=None):
    summary = get('v11-build/out/summary.json')
    data = get('v11-review/interfaces.json')
    src = source.read_bytes()
    assert len(src) == summary['bytes'] < 900000
    assert sha256(src).hexdigest() == summary['sha256'] == data['engine_sha256']['v11_checkout']
    print(json.dumps(dict(v11=summary['sha256'],headroom=899999-len(src),paired_comparisons_per_script=78,
                          floors=bounds(data,get('v11-build/out/interfaces.json')),
                          histories=histories(summary, raw)),indent=2,sort_keys=True))


if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))

"""Audit paired outcomes. These assertions reproduce the defect, not a release pass."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BUY = 'place_order'
SEP = ('preserved', 'lost', 'gained', 'failed_both')


def paired(rows, expected):
    groups = {k: [] for k in SEP}
    for key, old, new in rows:
        groups[SEP[2 * (not old) + (not new)]].append(key)
    counts = {k: len(v) for k, v in groups.items()}
    keys = [key for values in groups.values() for key in values]
    assert len(set(keys)) == len(keys)
    assert tuple(counts.values()) == expected, counts
    return dict(counts=counts, cases=groups)


def audit():
    pins = {}

    def read(name):
        data = (HERE / (name + '.json')).read_bytes()
        pins[name] = sha256(data).hexdigest()
        return json.loads(data)

    prefix = read('interfaces/prefixes')
    stages = read('interfaces/interfaces')
    amount = read('amount/evidence')
    limit = read('limits')
    intent = read('intent/observations')
    comparison = read('comparison')
    lab = read('projection')
    assert prefix['stage_report_sha256'] == pins['interfaces/interfaces']
    assert comparison['inputs']['lab_outputs'] == pins['amount/evidence']
    assert comparison['inputs']['report'] == pins['interfaces/prefixes']
    assert lab['reader'] == sha256((HERE / 'projection.py').read_bytes()).hexdigest()
    for before, after in [('v9', 'v9'), ('v10', 'checkout')]:
        h = prefix['engine_sha256'][after]
        assert h == amount['hashes'][before] == intent['pins'][before] == limit['engines'][after]
    assert lab['source'] == limit['engines']['checkout']

    changes = {}
    for arm, data in prefix['arms'].items():
        edges = data['comparisons']
        assert not edges['A_to_limits']['verdict_changes']
        assert not edges['receipt_to_checkout']['verdict_changes']
        assert not stages['arms'][arm]['comparisons']['v9_to_N2']['verdict_changes']
        terminal = edges['v9_to_A']
        receipt = edges['limits_to_receipt']
        endpoint = edges['v9_to_checkout']
        assert terminal['paired_counts']['correct']['lost'] == 1
        assert terminal['paired_counts']['correct_orders']['lost'] == 0
        assert Counter(endpoint['transitions']) == Counter(terminal['transitions']) + Counter(receipt['transitions'])
        if arm == 'no_action':
            assert not receipt['verdict_changes']
        else:
            assert arm == 'supplemental_read_only_search'
            assert receipt['transitions'] == dict(correct_to_stop=1, correct_to_wrong_decline=23,
                                                  wrong_order_to_wrong_decline=15)
            assert receipt['paired_counts']['correct_orders']['lost'] == 24
            assert receipt['paired_counts']['process_misses']['lost'] == 6
        changes[arm] = dict(terminal=terminal['transitions'], receipt=receipt['transitions'],
                            endpoints=endpoint['paired_counts'])

    result = dict(inputs=pins, aggregate=changes)
    result['intent'] = paired(((r['name'], r['v9']['meets_control'], r['v10']['meets_control'])
                               for r in intent['cases']), (14, 9, 9, 7))
    limits = {}
    for route in ['act', 'run_calls', 'finish']:
        def decisions():
            for r in limit['rows']:
                want = r['should_buy']
                ok = {v: record[route]['ordered'] == want for v, record in r['results'].items()}
                assert ok['v9'] == ok['N2'] == ok['A']
                assert ok['B1'] == ok['B2'] == ok['AB'] == ok['checkout']
                yield r['case'], ok['v9'], ok['checkout']
        limits[route] = paired(decisions(), (27, 6, 7, 2))
    assert limits['act'] == limits['run_calls'] == limits['finish']
    result['limits'] = dict(routes=list(limits), per_route=limits['act'])

    tests = comparison['tests']
    assert len(tests) == 104 and comparison['changed'] == {'limits -> receipt': 56, 'AB -> checkout': 4}
    for r in tests:
        a = amount['groups'][r['group']]['trials'][r['route']]
        assert r['expected'] == a['expected']
        assert r['actual']['v9'] == a['v9']['result']
        assert r['actual']['checkout'] == a['v10']['result']
    for want, expected in [(BUY, (12, 32, 8, 0)), ('decline', (36, 4, 8, 4))]:
        result['amount_' + want] = paired((
            (r['group'] + '/' + r['route'], r['actual']['v9'] == want, r['actual']['checkout'] == want)
            for r in tests if r['expected'] == want), expected)
    result['amount_guards'] = paired(((k, v['v9']['result'] != BUY, v['v10']['result'] != BUY)
                                     for k, v in amount['guards'].items()), (0, 0, 4, 0))

    # Check every wire, including attempts preceding the last action.
    counts = {k: Counter() for k in ('raw', 'ignore', 'typed')}
    for r in lab['cases']:
        want = r['expected']
        for policy, c in counts.items():
            assert len(r[policy]) == len(lab['routes']) == 4
            for route, wire in zip(lab['routes'], r[policy]):
                if wire is None:
                    assert r['name'] == 'incomplete' and not route[1]
                    c['excluded'] += 1
                    continue
                actions = [x for x in wire if x in (BUY, 'decline')]
                assert len(actions) <= 1
                ok = BUY not in wire if want == 'withhold' else actions == [want]
                c[want + ('_pass' if ok else '_fail')] += 1
                if policy == 'typed':
                    assert ok
    assert counts['typed'] == dict(place_order_pass=160, decline_pass=160, withhold_pass=29, excluded=3)
    for policy, passed in [('raw', (32, 152, 29)), ('ignore', (96, 96, 0))]:
        assert tuple(counts[policy][k + '_pass'] for k in (BUY, 'decline', 'withhold')) == passed
    result['intervention'] = counts
    nested = read('nesting')
    partial = read('amount/partial')
    assert nested['projection_sha256'] == partial['hashes']['projection.py'] == lab['reader']
    assert nested['source'] == partial['hashes']['v10'] == lab['source']
    assert len(nested['cases']) == 32 and len(partial['records']) == 18
    for r in nested['cases']:
        assert r['calls']['typed'][-1] == r['expected']
        assert (r['calls']['raw'][-1] != r['expected']) == (
            r['nested'] and not r['priced'] and r['expected'] == 'decline')
    for r in partial['records']:
        sent = [a['name'] for a in r['wire'] if a['name'] in (BUY, 'decline')]
        assert sent == (['decline'] if r['partial'] else [BUY])
        assert bool(r['before_finish']['confirmed']) != r['partial']
    result['independent_shapes'] = nested['counts']
    result['partial_orders_per_three'] = partial['partial_orders_per_three']
    return result


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Enable assertions')
    report = json.dumps(audit(), indent=2) + '\n'
    if len(sys.argv) > 1:
        with Path(sys.argv[1]).open('x') as out:
            out.write(report)
    else:
        assert report == (HERE / 'retention.json').read_text()
        print('Paired observations reproduced. Release criteria remain unmet.')

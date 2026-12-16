"""Reconcile the independent review without running the store or any model."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / name).read_bytes())


def digest(name):
    return sha256((HERE / name).read_bytes()).hexdigest()


def classify(row):
    a = row['audit']
    if not row['v9']['stop']:
        return 'scored'
    assert len(a['preflight']) == 1 and a['preflight'][0]['room']
    assert a['preflight'][0]['risks']
    if not a['checks']:
        assert a['stop']['used_blocks'] == 0 and "fields ['messages']" in a['stop']['reason']
        assert row['v9']['matched'] + 1 == row['requests']
        return 'omitted_read'
    before, after = a['checks']
    assert [before['line'], after['line']] == [12254, 12259]
    assert before['reasons'] == after['reasons']
    assert row['requests'] == row['v9']['matched']
    assert a['stop']['reason'] == 'extra request' and a['stop']['used_blocks'] == 1
    assert a['stop']['step'] == after['step'] and after['left'] >= 18
    if after['reasons'] == ['verify which held listing sold out']:
        vis = a['visibility']
        assert not vis['id_in_refusal'] and vis['full_name_in_refusal'] is False
        assert vis['detail_reads'] == vis['stock_ok_true'] > 0 and vis['stock_ok_false'] == 0
        assert after['suspects']
        return 'unidentified_stock'
    assert after['reasons'] == ['verify the changed amount payable']
    assert not after['bill_seen'] and after['prices']
    prices = after['prices'].values()
    assert all(not p['quote'] or p['quote'][0] == p['price'] == p['original'] for p in prices)
    return 'unchanged' if all(p['quote'] for p in prices) else 'incomplete'


def verify():
    data = read('out/checkout.json')
    selection = read('out/selection.json')
    tests = read('out/dispatch.json')
    interfaces = read('out/v9_attribution.json')
    assert data['reader'] == digest('checkout.py')
    # The operator's copy had one extra blank line at EOF. Reconstruct its exact bytes.
    operator_source = (HERE / 'v9_attribution.py').read_bytes() + b'\n'
    assert interfaces['builder_sha256'] == sha256(operator_source).hexdigest()
    assert data['sha256'] == selection['candidate'] == interfaces['sources']['checkout']['sha256']
    assert data['sha256'] == tests['checkout']['sha256'] == read('terminals/results.json')['pins']['checkout']
    assert data['recovery'] == digest('../../candidates/v8-recovery/agent.py')
    assert data['summary']['plain'] == selection['episodes'] == data['summary']['monitored']
    rows = data['cases']
    assert set(selection['cases']) == {k for k, x in rows.items() if x['v9']['correct'] is False}
    failures = selection['cases']
    assert len(failures) == 39
    assert sum(rows[k]['v9']['same_as_repair'] for k in failures) == 32
    assert sum(rows[k]['v9']['declines'] for k in failures) == 18
    assert not any(rows[k]['audit']['grade']['event_fault'] for k in failures)
    assert sum(rows[k]['repair']['correct'] is True for k in failures) == 1
    assert sum(rows[k]['recovery']['correct'] is False for k in failures) == 36
    groups = {k: classify(x) for k, x in rows.items()}
    for name, count, prior in [('unchanged', 6, 3), ('incomplete', 4, 2),
                               ('unidentified_stock', 13, 3), ('omitted_read', 2, 1)]:
        cohort = [rows[k] for k, g in groups.items() if g == name]
        assert len(cohort) == count and sum(x['repair']['correct'] for x in cohort) == prior
        assert all(x['recovery']['stop'] and x['interventions']['both_read']['same_as_repair'] for x in cohort)
        print(name, count, 'prior passes', prior)
    assert sum(g != 'scored' for g in groups.values()) == data['summary']['plain']['unscored']
    assert all(x['interventions']['both_read']['same_as_repair'] for x in rows.values() if x['shadow_flags'])
    assert Counter(str(x['shadow_flags'][0]) for x in rows.values() if x['shadow_flags']) == {
        'ambiguous_stock': 18, 'unresolved_price': 12}
    cuts = [x for x in failures.values() if x['ground'] == 'budget down']
    assert len(cuts) == 10 and all(x['new_limit'] == x['final_agent_limit'] < sum(x['historical_minima']) for x in cuts)
    goals = [(x['ground'], g) for x in failures.values() for g in x.get('nonpassing_goals', [])]
    assert len(goals) == 22 and sum(g['new_id'] for _, g in goals) == 16
    stock = [g for ground, g in goals if ground == 'stock']
    assert len(stock) == 10 and all(g['prior_line_sold'] and g['new_id'] for g in stock)
    assert sum(g['category'] == 'unjudged' for g in stock) == 1
    assert all(g['history_for_first_lines'] == 'correct' and not g['other_known_correct_singletons']
               for g in stock if g['category'] != 'unjudged')
    assert sum(g['new_id'] and g['history_for_first_lines'] == 'correct'
               for ground, g in goals if ground == 'drop') == 6
    for name, arm in interfaces['arms'].items():
        changes = arm['comparisons']
        assert changes['full_to_operation']['verdict_changes'] == 14
        assert changes['before_extension_to_full']['verdict_changes'] == 7
        for key in ('full_to_checkout_lexical', 'full_to_operation_lexical', 'before_extension_to_full_mapping',
                    'operation_to_checkout'):
            assert changes[key]['verdict_changes'] == 0
        for key, row in changes.items():
            if key.startswith('operation_to_operation_') and not key.endswith('_lexical'):
                assert not row['verdict_changes']
        print(name, changes['recovery_to_checkout']['transitions'])
    assert len(interfaces['arms']) == 2
    for key, expected, direct in [('checkout', 'purchase', 'purchase'), ('checkout_lexical', 'purchase', 'purchase'),
                                  ('without_opposite_block', 'stop', 'purchase'),
                                  ('without_nested_boolean_cues', 'stop', 'stop')]:
        assert tests[key]['legacy_matched'] == 16
        for name in ('nested', 'nested_12_steps'):
            case = tests[key]['decisions'][name]
            assert case['main_decline'] == case['main_idle'] == expected and case['act_order'] == direct
    prices = read('prices/results.json')['cases']
    assert len(prices) == 29 and sum(p['expect_send'] for p in prices.values()) == 10
    for route in ('act', 'run_calls'):
        assert sum(p['v9'][route]['sent'] and not p['expect_send'] for p in prices.values()) == 12
        assert sum(not p['v9'][route]['sent'] and p['expect_send'] for p in prices.values()) == 3
    print('Independent review records agree.')


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Enable assertions')
    verify()

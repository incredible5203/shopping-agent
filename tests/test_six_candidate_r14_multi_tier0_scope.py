"""Validated first-tier atoms preserve normal work without releasing loss debt."""
import copy
import importlib.util
from pathlib import Path

import pytest
from test_multi_r11_remediation import target
from test_multi_r4_remediation import h


def module(name, path):
    specification = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(result)
    return result


def native_case(target, mode):
    base = Path(__file__).resolve().parents[1] / 'notes/review-evidence/kevin-probes/r11-7a65782/M1'
    harness = module('r14_tier0_local_harness', base / 'harness.py')
    fixture = module('r14_tier0_local_fixture', base / 'tf6_contract.py')
    policy = harness.policy('TF6-recovery-200000.json')
    request = fixture.tf6_contract()
    truth = copy.deepcopy(request)
    query = policy['query']
    if mode == 'reserve':
        query += ' Ask for my approval before ordering.'
        request['duties'] = [{'key': 'approve', 'kind': 'approval',
            'quote': 'Ask for my approval before ordering',
            'action': {'tool': 'message', 'args': {'content': 'May I order?'}},
            'depends_on': [], 'repeat_on_change': True}]
    elif mode == 'missing_route' and target.name in ('alternate.py', 'agent_v1.py'):
        request['actions'][1]['records']['variants']['price'] = ['current_price']
    elif mode == 'wrong_item':
        request['fallbacks'][0]['item'] = 'another_request'
    elif mode == 'missing_atom':
        request['fallbacks'][0]['tiers'][0]['conditions'] = ['color']
    elif mode == 'invalid_atom':
        request['fallbacks'][0]['tiers'][1]['conditions'] = ['not_a_predicate']
    elif mode == 'wrong_quote':
        request['fallbacks'][0]['quote'] = 'red BL22B'
    elif mode == 'unrelated_command':
        request['fallbacks'][0]['quote'] = 'keep the budget and stock requirement firm'
    elif mode == 'wrong_value':
        request['predicates'][0]['value'] = 'QX9'
    elif mode == 'unconditional_atom':
        request['eligibility_by_item'] = {'1': {'atom': 'model'}}
    elif mode == 'otherwise':
        query += ' Otherwise, do not buy anything.'
    world = harness.TFWorld(policy, fixture.TF6_PRODUCTS, query=query,
        max_steps=11 if mode == 'reserve' else None,
        replies=['Yes.'] if mode == 'reserve' else ['No preference.'] * 4,
        stockout_on_add=['s-red'] if mode == 'loss' else ())

    def brain(purpose, context, _):
        if purpose == 'compile':
            return copy.deepcopy(request)
        if purpose == 'relate':
            result = harness.ideal_relate(context)
            raw = context['observation']
            # M0 needs exact child membership/value witnesses. This is the
            # existing native witness protocol, not a parent-ID shortcut.
            for variant in raw.get('variants', []):
                child = harness.ideal_relate({**context, 'observation': {**raw, **variant}})
                for key in ('meanings', 'values'):
                    result[key].extend(child[key])
            binding = context.get('record_binding_request')
            if binding:
                records = copy.deepcopy(binding['records'])
                actual = next(action for action in truth['actions']
                              if action['role'] == binding['role'])['records']
                for route in binding['missing']:
                    if route[0] == 'variants':
                        records['variants'][route[-1]] = copy.deepcopy(actual['variants'][route[-1]])
                    else:
                        records[route[-1]] = copy.deepcopy(actual[route[-1]])
                result['record_binding'] = {'source': context['source'],
                    'tool': binding['tool'], 'role': binding['role'], 'records': records}
            return result
        text = h.reply_text(context['reply'])
        if context.get('kind') == 'preference':
            return {'reply': {'answer': 'unknown', 'quote': text},
                'clarification': {'status': 'no_preference', 'quote': text},
                'revisions': [], 'unresolved': []}
        return {'reply': {'answer': 'yes', 'quote': text},
            'revisions': [], 'unresolved': [], 'clauses': []}

    proxy, events, history = harness.run(h.load(target), world, brain)
    return world, events, proxy, history


@pytest.mark.parametrize('mode', ['normal', 'reserve', 'missing_route'])
def test_valid_tier_zero_owns_preferred_atoms_and_preserves_real_work(target, mode):
    world, events, _, _ = native_case(target, mode)
    assert world.finished and [order['sku'] for order in world.orders] == ['s-red']
    assert all(order['in_stock'] and order['in_cart'] for order in world.orders)
    assert len(world.calls) <= (11 if mode == 'reserve' else 12)
    if mode == 'reserve':
        assert len(world.messages) == 1 and 'May I' in world.messages[0]
    if mode == 'missing_route' and target.name in ('alternate.py', 'agent_v1.py'):
        assert any(event['event'] == 'record_routes_repaired' for event in events)


def test_valid_tier_zero_does_not_authorize_lower_work_after_actual_loss(target):
    world, _, _, _ = native_case(target, 'loss')
    assert not world.finished and not world.orders
    assert any(call['name'] == 'add_to_cart' and call['args'].get('sku') == 's-red'
               for call in world.calls)
    assert world.variant('p_red', 's-red')[1]['in_stock'] is False


@pytest.mark.parametrize('mode', ['wrong_item', 'missing_atom', 'invalid_atom',
    'wrong_quote', 'unrelated_command', 'wrong_value', 'unconditional_atom', 'otherwise'])
def test_tier_label_or_partial_quote_cannot_own_independent_source_scope(target, mode):
    world, _, _, _ = native_case(target, mode)
    assert not world.orders and not world.calls

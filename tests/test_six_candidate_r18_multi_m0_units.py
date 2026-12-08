"""R18 M0 unit witnesses for the native source-row reconciliation (not frozen; M0 only).

Behaviour-level checks live in the frozen ``test_six_candidate_r18_multi_acceptance.py``
and the shared ``test_six_candidate_r18_real_output_replay.py``. These witnesses pin
the constraint table's own row helpers so a later edit cannot silently widen them.
"""
from __future__ import annotations

import copy

import pytest

import r16_live_worlds as L
import r18_real_output as R
import test_six_candidate_r16_multi_live_acceptance as T16

M = R.load_engine('M0')
ROUTER = L.LiveWorld('t-0040fbe66b')


def honest():
    return T16.honest_contract(ROUTER, 'M0')


def test_budget_row_is_recovered_from_the_spending_sentence():
    row = M.source_budget_row(ROUTER.query, {k: v for k, v in honest().items() if k != 'budget'})
    assert row['value'] == 1500 and row['unit'] == 'US cents' and row['strict'] is False
    assert 'I can spend 1500 US cents' in row['quote']


@pytest.mark.parametrize('query', ['Buy one widget. At least 500 PHP; at most 10 TOKENS.',
                                   'Buy one widget. Use at most 2 messages.',
                                   'Buy one widget under 100 credits; at most 10 TOKENS.'])
def test_non_spending_or_ambiguous_comparisons_never_become_a_budget(query):
    assert M.source_budget_row(query, {}) is None


ROW = {'key': 'v', 'item': '1', 'field': 'input_voltage', 'op': 'eq', 'value': '5V', 'unit': '', 'hard': True,
       'quote': 'the input voltage has to read 5V'}


@pytest.mark.parametrize('change,expected', [({}, None), ({'value': '12V'}, 'value'), ({'op': 'ne'}, 'polarity'),
                                             ({'value': '5', 'unit': 'A'}, 'any'), ({'value': 5, 'unit': 'V'}, None),
                                             ({'value': 5, 'unit': 'A'}, 'unit'), ({'unit': '+/-', 'value': '5'}, 'any')])
def test_requirement_row_is_reconciled_with_its_quote(change, expected):
    found = M.requirement_row_mismatch({**ROW, **change}, False, ROUTER.query)
    assert found is not None if expected == 'any' else found == expected


def test_exclusion_rows_keep_their_negative_quote():
    row = {'key': 'n', 'item': '1', 'field': 'color', 'op': 'ne', 'value': 'black', 'unit': '', 'quote': 'Cross off anything with color black'}
    assert M.requirement_row_mismatch(row) is None
    assert M.requirement_row_mismatch({**row, 'op': 'eq'}) == 'polarity'


def test_a_literal_named_elsewhere_in_the_request_and_a_boolean_property_are_sourced():
    row = {'key': 'm', 'item': '1', 'field': 'model', 'op': 'eq', 'value': 'BL22B', 'unit': '',
           'quote': 'try another color of the same model before changing models'}
    assert M.requirement_row_mismatch(row, False, 'I strongly prefer the red BL22B. ' + row['quote']) is None
    assert M.requirement_row_mismatch(row, False, row['quote']) == 'value'
    vegan = {'key': 'g', 'item': '1', 'field': 'vegan', 'op': 'eq', 'value': 'yes', 'unit': '', 'quote': "Make sure they're vegan"}
    assert M.requirement_row_mismatch(vegan) is None


@pytest.mark.parametrize('text', ["That one's perfect, buy it.", 'Alright, you can order that one.', 'Go ahead with that, please.',
                                  "Yes — I'm happy, place the order.", 'Beautiful. Please order that one.', 'Brill, yes, purchase it.'])
def test_act_only_approvals(text):
    assert M.approval_act_only(text)


@pytest.mark.parametrize('text', ['Pewter — please order that one.', 'Pewter it is, go ahead.', 'Okay, the mustard one.',
                                  "Buy it — only if it's nickel-free.", 'Yes, but the cedar one.', 'Nope, not buying that.',
                                  'Yes. I also need it to be gift-boxed.', 'Go ahead, as long as shipping is free.'])
def test_replies_with_any_condition_or_value_are_not_act_only(text):
    assert not M.approval_act_only(text)


def test_benign_shapes_are_normalised_and_meaning_is_kept():
    row = honest()
    row['budget']['unit'] = 'US_cents'
    row['items'][0]['quantity'] = {'value': 1, 'unit': 'unit'}
    for action in row['actions']:
        action.setdefault('slots', {}).update({'sku': [], 'lines': None})
        if action['role'] == 'cart_view':
            action['cart'] = {'rows': ['lines_lines'], 'id': ['id'], 'sku': [], 'quantity': ['how_many'], 'mode': 'variant_membership',
                              'quote': 'Show the current trolley lines and grand_total_cost.'}
    out = M.normalize_contract_shapes(copy.deepcopy(row), ROUTER.query, ROUTER.tools)
    assert out['budget']['unit'] == 'US cents' and out['items'][0]['quantity'] == 1
    assert all('sku' not in a.get('slots', {}) and 'lines' not in a.get('slots', {}) for a in out['actions'])
    assert 'mode' not in next(a for a in out['actions'] if a['role'] == 'cart_view')['cart']
    two = copy.deepcopy(row)
    two['items'][0]['quantity'] = {'value': 1, 'unit': 'kg'}
    assert M.normalize_contract_shapes(two, ROUTER.query, ROUTER.tools)['items'][0]['quantity'] == {'value': 1, 'unit': 'kg'}


@pytest.mark.parametrize('sentence,count', [("There's a 38-step limit on this.", 38), ('Keep to a limit of 20 steps.', 20)])
def test_named_step_limits_are_inclusive(sentence, count):
    rows = [r for r in M.source_count_limits(sentence) if r['kind'] == 'steps']
    assert len(rows) == 1 and rows[0]['allowed'] == count and rows[0]['strict'] is False


def test_unstated_quantity_above_one_is_not_stated():
    assert M.stated_count({'quantity': 2, 'quote': 'widget'}, 'Buy one widget.') is False
    assert M.stated_count({'quantity': 2, 'quote': 'widgets'}, 'Buy two widgets.') is True

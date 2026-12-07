"""R17 round-2 M1 (alternate.py) regressions from the release adjudication.

1. An exclusion wording that a compiled money bound or Pareto objective already owns
   (same operand and literal unit, nothing else excluded; or the Pareto dominance
   definition) is represented: honest compiles complete again. Untargeted or
   mislabelled-context exclusions and residual excluded content still refuse.
2. A label the raw reply contradicts ("Neither steel nor aluminium." labelled
   one_of [steel, aluminium]) stays unresolved and nothing is bought on it; the
   genuine disjunction twin still buys.

Scripted inference only; development evidence, not a held-out evaluation.
"""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT.parents[1] / 'public' / 'oro'))
sys.path.insert(0, str(ROOT / 'notes/review-evidence/wesley-probes/round7-5447b8e/multi'))

import h7 as h  # noqa: E402
import r15_multi_worlds as V  # noqa: E402
import test_six_candidate_r15_multi_acceptance as R15  # noqa: E402

M1 = ROOT / 'implementations/multi_optimizer/alternate.py'


def module():
    spec = importlib.util.spec_from_file_location('r17_m1_round2', M1)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


M = module()


def ledger(budget=None, bounds=(), objective=None):
    state = M.FrontierLedger.__new__(M.FrontierLedger)
    state.budget, state.money_bounds, state.plan = budget, list(bounds), {}
    state.objective = objective or {'mode': 'none'}
    return state


PARETO = ('Price and weight both matter to me: skip any chair that another suitable one beats on both, '
          'being cheaper and lighter at once')


def test_owned_money_and_pareto_exclusions_are_represented():
    assert ledger(budget={'value': 500, 'unit': 'PHP', 'quote': 'Anything over 500 PHP is a no-go'}).exclusion_owner(
        'Anything over 500 PHP is a no-go')
    lower = [{'unit': 'PHP', 'quote': 'Anything under 500 PHP is a no-go', 'lower': {'value': '500', 'strict': False}}]
    assert ledger(bounds=lower).exclusion_owner('Anything under 500 PHP is a no-go')
    skip = [{'unit': 'PHP', 'quote': 'Skip anything under 500 PHP', 'lower': {'value': '500', 'strict': False}}]
    assert ledger(bounds=skip).exclusion_owner('Skip anything under 500 PHP')
    pareto = {'mode': 'pareto', 'scope': 'item', 'quote': PARETO,
              'criteria': [{'field': '@price', 'direction': 'min'}, {'field': 'weight', 'direction': 'min'}]}
    assert ledger(objective=pareto).exclusion_owner(PARETO)


@pytest.mark.parametrize('owner,sentence', [
    (dict(), 'Skip anything black'),
    (dict(budget={'value': 500, 'unit': 'PHP', 'quote': 'Anything black over 500 PHP is a no-go'}), 'Anything black over 500 PHP is a no-go'),
    (dict(budget={'value': 400, 'unit': 'PHP', 'quote': 'Anything over 500 PHP is a no-go'}), 'Anything over 500 PHP is a no-go'),
    (dict(budget={'value': 500, 'unit': 'credits', 'quote': 'Anything over 500 PHP is a no-go'}), 'Anything over 500 PHP is a no-go'),
    (dict(objective={'mode': 'lexicographic', 'criteria': [{'field': '@price', 'direction': 'min'}], 'quote': 'Skip anything black, cheapest wins'}),
     'Skip anything black, cheapest wins'),
    (dict(objective={'mode': 'pareto', 'criteria': [1, 2], 'quote': 'Skip anything black and pick the cheapest'}),
     'Skip anything black and pick the cheapest'),
])
def test_unowned_exclusion_content_still_needs_a_hard_negative_rule(owner, sentence):
    assert not ledger(**owner).exclusion_owner(sentence)


def money_world(clause, products):
    return h.World([h.product(pid, title, price, currency='PHP') for pid, title, price in products],
                   'Buy one widget. ' + clause + '.', shopper=lambda q, w: 'Yes.')


def test_honest_upper_money_no_go_compiles_and_buys_within_the_cap():
    clause = 'Anything over 500 PHP is a no-go'
    world = money_world(clause, [('a', 'Widget A', 300), ('b', 'Widget B', 600)])
    contract = h.contract(items=[h.item('1', 'widget')], budget={'value': 500, 'unit': 'PHP', 'quote': clause, 'strict': False})
    h.run(M1, world, contract, fake_clock=True)
    assert world.purchases == [{'product_id': 'a', 'quantity': 1}], world.calls


def test_honest_lower_money_no_go_compiles_and_never_buys_below_the_floor():
    clause = 'Anything under 500 PHP is a no-go'
    world = money_world(clause, [('a', 'Widget A', 300), ('b', 'Widget B', 600)])
    contract = h.contract(items=[h.item('1', 'widget')])
    contract['money_bounds'] = [{'scope': 'basket', 'basis': 'basket_payable', 'unit': 'PHP', 'quote': clause,
                                 'lower': {'value': '500', 'strict': False}}]
    h.run(M1, world, contract, fake_clock=True)
    assert {'product_id': 'a', 'quantity': 1} not in world.purchases, world.calls
    assert world.purchases == [{'product_id': 'b', 'quantity': 1}], world.calls


@pytest.mark.parametrize('reply', ['Neither steel nor aluminium.', 'Not steel or aluminium.'])
def test_label_contradicted_by_the_raw_reply_buys_nothing(reply):
    world, request = R15.logical_world(reply, {'op': 'one_of', 'value': ['steel', 'aluminium']},
                                       'The material must be steel or aluminium.')
    V.run(M1, world, request)
    assert world.bought() is None, (world.messages, world.replies)


def test_genuine_disjunction_twin_still_buys():
    world, request = R15.logical_world('Either steel or aluminium.', {'op': 'one_of', 'value': ['steel', 'aluminium']},
                                       'The material must be steel or aluminium.')
    V.run(M1, world, request)
    assert world.bought() == ['sb'], (world.messages, world.replies)


@pytest.mark.parametrize('text,op,value,conflict', [
    ('Neither steel nor aluminium.', 'one_of', ['steel', 'aluminium'], True),
    ('Not steel or aluminium.', 'one_of', ['steel', 'aluminium'], True),
    ('Either steel or aluminium.', 'one_of', ['steel', 'aluminium'], False),
    ('Aluminium or steel, nothing else.', 'one_of', ['aluminium', 'steel'], False),
    ('Anything but plastic.', 'ne', 'plastic', False),
    ('It must be red.', 'ne', 'red', True),
    ('No, it has to be steel.', 'eq', 'steel', False),
    ('It has to be steel, not plastic.', 'eq', 'steel', False),
    ('Not that one \u2014 the steel version is what I need.', 'eq', 'steel', False),
    ('Hmm, no plastic please - steel only.', 'eq', 'steel', False),
])
def test_raw_reply_polarity_against_the_label(text, op, value, conflict):
    assert M.reply_label_conflict(text, op, value) is conflict

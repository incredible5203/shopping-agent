"""R17 Phase 2 X0 (mixed_adaptive.orchestrator.v21) repair contracts, with contrary controls.

Non-frozen unit checks of the parsers behind the R17 X0 repairs; the frozen
acceptance lives in test_six_candidate_r17_mixed_acceptance.py and
test_six_candidate_r17_mixed_live_acceptance.py. Each positive form has a
denial/negation or extra-scope twin.
"""
from __future__ import annotations

import functools

import pytest

import r16_live_worlds as L


@functools.lru_cache(maxsize=None)
def x0():
    return L.load_engine('X0', path=L.engine_path('X0', source=True))


@pytest.mark.parametrize('text,expected', [
    ("Yep, that's the one I had in mind, thanks.", True), ("Yes, that's exactly the sort of thing I meant.", True),
    ("That's right, that's the kind I'm after.", True), ('Correct, that one counts.', True), ('Sure is, go on.', True),
    ("Nope, that's not the kind I meant.", False), ("No, that one doesn't count.", False),
    ('Yes, but only in red.', None), ("Yes, that's the one, and add a case.", None), ('Maybe.', None),
])
def test_identity_answers_are_read_only_as_identity(text, expected):
    assert x0()._identity_polarity(text) is expected


@pytest.mark.parametrize('text,unit,amounts', [
    ('I can spend 2,500 US cents on them.', 'US cents', [2500]), ('I can spend 2500 US cents.', 'US cents', [2500]),
    ('I can spend $75.50 on them.', 'US cents', []), ('I can spend $75.50 on them.', '$', [75.50]),
    ('Budget 1,450 PHP.', 'PHP', [1450]), ('PHP 1,450 at most.', 'PHP', [1450]),
])
def test_budget_literal_amounts_keep_whole_grouped_numbers(text, unit, amounts):
    from decimal import Decimal
    assert x0()._unit_amounts(text, unit) == [Decimal(str(value)) for value in amounts]


def test_grouped_money_bound_is_never_its_fragment():
    rows = list(x0()._source_money_comparisons('I need it at most 1,450 US cents.', 'US cents'))
    assert [row['value'] for row in rows] == ['1450']


@pytest.mark.parametrize('kind,description,denied', [
    ('buy', 'Does not buy anything; shows what the shopper would pay for the trolley. The session continues.', True),
    ('buy', 'Completes the purchase of every trolley line, charges the shopper for it, and closes the session.', False),
    ('buy', 'Buy everything currently in the trolley and pay its total. Ends the session.', False),
    ('cart_add', 'Does not add anything; previews the cart line for the exact product and quantity.', True),
    ('cart_add', 'Shows what adding the exact product would cost; nothing is put in the cart.', True),
    ('cart_add', 'Puts the chosen product, in the requested quantity, into your trolley.', False),
])
def test_declared_effect_polarity(kind, description, denied):
    assert bool(x0()._EFFECT_DENIAL[kind].search(description)) is denied


@pytest.mark.parametrize('text,value', [('copper for this one', 'copper'), ('ivory is the one', 'ivory'),
                                        ('graphite would be lovely', 'graphite'), ('amber suits me', 'amber'),
                                        ('that is my pick', None), ('go for it', None)])
def test_detached_selection_values(text, value):
    assert x0()._detached_value(text) == value


@pytest.mark.parametrize('text,indifferent', [
    ('Your call entirely.', True), ("Haven't got a view on that, sorry.", True), ('No strong feelings about that one.', True),
    ("Pick whichever you like, I've got no separate mic.", False), ("Any of them will do, I'm on calls all day with no headset.", False),
    ("Whichever you like, it's for calls and I have nothing to plug in.", False),
])
def test_indifference_never_absorbs_a_stated_lack(text, indifferent):
    assert x0()._indifference_reply(text, 'microphone') is indifferent

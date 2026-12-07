"""R17 phase-2 M0 (agent.py) unit witnesses for new source-reading helpers (not frozen).

Each helper is checked in both directions: the form it must own, and the
nearby form it must leave unowned/unknown (the conservative direction). The
end-to-end behaviour is covered by the frozen R17 MULTI acceptance files.
"""
from __future__ import annotations

from decimal import Decimal

import pytest

import r16_live_worlds as L

m = L.load_engine('M0')


@pytest.mark.parametrize('text,kind,allowed', [
    ("Wrap up inside 38 steps, otherwise it doesn't count.", 'steps', 38),
    ('Use no more than 12 steps in total.', 'steps', 12),
    ('Keep it to fewer than 12 steps.', 'steps', 11),
    ('Finish in under 12 steps.', 'steps', 11),
    ('Finish within 25 tool calls.', 'steps', 25),
    ('Total of 3 messages from your side, no more.', 'messages', 3),
    ('You may message me at most 2 times.', 'messages', 2),
    ("Don't send me more than 2 messages.", 'messages', 2),
    ('Send me fewer than 1 messages.', 'messages', 0),
])
def test_owned_count_limit_reads_count_and_strictness(text, kind, allowed):
    rows = m.source_count_limits(text)
    assert [(row['kind'], row['allowed']) for row in rows] == [(kind, allowed)]


@pytest.mark.parametrize('text', ['The shop is 5 steps from my door.', 'I need at least 3 steps of the ladder.',
                                  'Ask me at least 2 questions.', 'I walked 3 more steps.', 'It took 2 times longer.'])
def test_lower_bare_or_unrelated_counts_are_not_limits(text):
    assert m.source_count_limits(text) == []


def test_malformed_grouping_never_yields_a_fragment_operand():
    assert m.bound_strictness('I can spend 1,50 US cents, and not a cent over that.', 150, 'US cents', {}) is None
    assert m.bound_strictness('I can spend 1,50 US cents, and not a cent over that.', 50, 'US cents', {}) is None


@pytest.mark.parametrize('value,declared,declaration,expected', [
    ('1,450', 'US cents', '', (Decimal('1450'), 'US cents')),
    ('1,450 US cents', '', '', (Decimal('1450'), 'US cents')),
    ('1,450 cents', 'US currency', '', (Decimal('1450'), 'US cents')),
    ('USD 14.50', 'USD', 'Amounts carry their currency code. 1 USD equals 100 US cents.', (Decimal('1450.00'), 'US cents')),
    (14.5, 'USD', 'Prices and totals are in USD. 1 USD equals 100 US cents.', (Decimal('1450.0'), 'US cents')),
])
def test_price_literal_binds_declared_units(value, declared, declaration, expected):
    amount, unit = m.price_literal(value, declared, declaration)
    assert (amount, unit) == expected


@pytest.mark.parametrize('value,declared,declaration', [
    ('$14.50', '', ''), ('14.5', 'USD', 'Prices and totals are in USD.'), ('1,450 US cents', 'USD', ''),
    ('1,45', 'US cents', ''), ('12 34', 'US cents', ''),
])
def test_price_literal_keeps_unbound_or_conflicting_units_unknown(value, declared, declaration):
    amount, unit = m.price_literal(value, declared, declaration)
    assert unit != 'US cents'


@pytest.mark.parametrize('sentence,state', [
    ('Buy one widget. My neighbour only ever buys the cheapest. Budget 100 credits.', 'inactive'),
    ('Buy one widget. The cheapest usually falls apart, so don\'t skimp. Budget 100 credits.', 'inactive'),
])
def test_superlative_governor_third_party_and_descriptive(sentence, state):
    assert m.superlative_governor(sentence, sentence.index('cheapest')) == state


def test_superlative_governor_first_person_standing_choice_is_not_inactive():
    sentence = 'Buy one widget. The cheapest one usually suits me fine. Budget 100 credits.'
    assert m.superlative_governor(sentence, sentence.index('cheapest')) != 'inactive'


@pytest.mark.parametrize('text', ["Make sure they're vegan.", 'They should be machine washable.', 'Only ones with a padded collar, please.',
                                  'Skip anything black', 'Black is a no-go', 'Ping me first so I can name a brand, then go looking.'])
def test_binding_sentences(text):
    assert m.source_binding(text)


@pytest.mark.parametrize('text', ['I had to bin the old pair after the rain.', 'My brother reckons these must have gone up in price.',
                                  "I've got to say the old ones were comfy.", "Before shopping I always ask my sister, but you needn't."])
def test_narrative_sentences(text):
    assert not m.source_binding(text)


@pytest.mark.parametrize('clause,indifferent', [
    ('Honestly, any of them will do for me', True), ('Up to you, really', True), ('No strong feelings, go with whatever', True),
    ("Any width is fine, just make sure it's a roomy fit", False), ('Either is fine, ideally the one with more room', False),
    ('Happy with whatever, just nothing that pinches', False),
])
def test_indifference_cannot_absorb_a_co_occurring_need(clause, indifferent):
    assert m.indifferent_clause(clause, set()) is indifferent

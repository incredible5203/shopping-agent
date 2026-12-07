"""R17 M1 (basket frontier, alternate.py) development regressions for its new source readers.

Non-frozen companions of the frozen R17 MULTI acceptance files. They pin the
boundaries of the R17 repairs that the frozen worlds exercise only indirectly:
owned step/message ceilings (strict, inclusive and negated forms), scoped money
literals (grounded versus ungrounded), binding versus narrative source shapes,
coverage versus continuation-only declarations, and conservative membership
transfer. Development evidence only; not a held-out evaluation.
"""
import importlib.util
from decimal import Decimal
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parents[1] / 'public' / 'oro'))


def load():
    spec = importlib.util.spec_from_file_location('r17_m1_source_operands', ROOT / 'implementations/multi_optimizer/alternate.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


M = load()


@pytest.mark.parametrize('sentence,kind,allowed', [
    ("Wrap up inside 25 steps, otherwise it doesn't count.", 'steps', 25),
    ("Don't take more than 25 steps on this.", 'steps', 25),
    ('Keep it under 25 steps, please.', 'steps', 24),
    ('Finish within 25 tool calls.', 'steps', 25),
    ('Use no more than 12 steps in total.', 'steps', 12),
    ('Finish in under 12 steps.', 'steps', 11),
    ('You may message me at most 2 times.', 'messages', 2),
    ("Don't send me more than 2 messages.", 'messages', 2),
    ('Send me fewer than 1 messages.', 'messages', 0),
])
def test_owned_ceiling_reads_count_and_strictness_from_the_sentence(sentence, kind, allowed):
    rows = M.source_count_limits(sentence)
    assert [(row['kind'], row['allowed']) for row in rows] == [(kind, allowed)]


@pytest.mark.parametrize('sentence', ['Do not use at most 3 questions.', 'I need at least 3 steps.', 'It took 5 steps last time.',
                                      'Use no fewer than 4 steps.', 'Take more than 5 steps.'])
def test_negated_lower_or_unrelated_counts_are_not_ceilings(sentence):
    assert M.source_count_limits(sentence) == []


SCOPE = ' Every price and total in this result is a number of US cents (grouping commas are thousands separators).'


@pytest.mark.parametrize('value,unit,description,expected', [
    ('1,450 US cents', '', '', (Decimal('1450'), 'US cents')),
    ('1,450 cents', 'US currency', ' Amounts are in US currency.', (Decimal('1450'), 'US cents')),
    ('1,450', 'US cents', SCOPE, (Decimal('1450'), 'US cents')),
    (14.5, 'USD', ' Prices and totals are in USD. 1 USD equals 100 US cents.', (Decimal('1450.0'), 'US cents')),
])
def test_grounded_money_literal_is_read_whole(value, unit, description, expected):
    assert M.listed_money(value, unit, description) == expected


@pytest.mark.parametrize('value,unit,description', [
    ('1,450', 'US cents', ''),                                  # grouping not declared: never a fragment, never a guess
    ('$14.50', '', ''),                                          # a dollar sign keeps its own literal
    (1450, 'US currency', ' Prices are whole numbers in US currency.'),   # scale unknown
    ('USD 14.50', '', ' Amounts carry their currency code.'),    # no supplied basis
    ('1,450 cents', '', ''),                                     # bare cents with no scoped currency
])
def test_ungrounded_money_literal_never_becomes_us_cents(value, unit, description):
    amount, literal = M.listed_money(value, unit, description)
    assert literal != 'US cents' or amount is None


@pytest.mark.parametrize('sentence', [" Make sure they're vegan.", ' They have to be waterproof.', ' Only ones with a padded collar, please.',
                                      'Skip anything black', 'No black ones for me', 'Black is a no-go'])
def test_binding_shapes(sentence):
    assert M.binding_shape(sentence)


@pytest.mark.parametrize('sentence', [' I had to bin the old pair after the rain.', ' My brother reckons these must have gone up in price.',
                                      " I've got to say the old ones were comfy.", ' Nothing else in my wardrobe is this colour anyway.',
                                      " Before shopping I always ask my sister, but you needn't.",
                                      "Ask me what you need and I'll answer plainly, because I'd rather do the sums than guess.",
                                      "I haven't worked out which part this shirt should play."])
def test_narrative_shapes_do_not_bind(sentence):
    assert not M.binding_shape(sentence) and not M.pre_search_contact(sentence)


@pytest.mark.parametrize('text', ['Search the shop listings by free text. Returns a few matching listings; pass further as token to see more results.',
                                  'Looks up goods by words. If further is present there may be more results: send it back as token.',
                                  'Search the shop listings by free text. Results come in pages; ask for another page with page_no.',
                                  'Look up goods.', 'Full-text search the catalog. Returns up to 10 products.'])
def test_continuation_only_wording_is_not_coverage(text):
    assert not M.coverage_promise(text)


@pytest.mark.parametrize('text', ['Searches the entire catalogue: the pages together contain every listing that matches all of the words in q, none left out.',
                                  'Exhaustive word search: listings matching every word of q are all returned across the pages, nothing is omitted.',
                                  'Lists every listing in one aisle, exactly as the store shelves it. Nothing in the aisle is omitted.'])
def test_equivalent_completeness_wording_is_coverage(text):
    assert M.coverage_promise(text)


def test_self_declared_unit_compares_only_with_the_identical_literal():
    assert M.measured('9.5 kg') == (Decimal('9.5'), 'kg')
    assert M.measured('9800 g')[1] == 'g'
    assert M.measured('heavy') == (None, '')


GENUINE_INDIFFERENCE = ["Doesn't matter to me one bit.", 'Honestly, any of them will do for me.',
                        "Honestly I haven't got a view on that, you choose.", "I'm not bothered either way, you choose.",
                        "I'm open on that, so pick from whatever's on the shelf.",
                        'Makes no odds to me, go with whatever you think works.', 'No strong feelings, go with whatever.',
                        'Up to you, really.', "Whatever's simplest, I'm easy about it, thanks.", "Whichever, it's all the same to me.",
                        "No opinion from me on that one, shame; I'm happy with whatever turns up.",
                        "Pick whichever you like, I won't be fussed."]
NEED_BESIDE_INDIFFERENCE = ["Any is fine as long as it's a summery cut.", 'Any is fine, but my arms must be covered.',
                            'Any is fine, just keep the sleeves above the elbow.', 'Whatever, only full-length sleeves.',
                            'Whatever you think, but it has to be summery.', "Whatever you think, so long as it's broad across the toes.",
                            'Happy with whatever, just nothing that pinches.', 'Either is fine, ideally a summery cut.',
                            'Happy with whatever, just no bare arms.', "Any width is fine, just make sure it's a roomy fit."]


def ledger():
    state = M.FrontierLedger.__new__(M.FrontierLedger)
    state.offers = {}
    return state


@pytest.mark.parametrize('reply', GENUINE_INDIFFERENCE)
def test_genuine_indifference_forms_stay_indifference(reply):
    assert ledger().scoped_indifference(reply.rstrip('.'))


@pytest.mark.parametrize('reply', NEED_BESIDE_INDIFFERENCE)
def test_an_indifference_cue_never_absorbs_a_co_occurring_need(reply):
    assert not ledger().scoped_indifference(reply.rstrip('.'))

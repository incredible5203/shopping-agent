"""R17 round-4 M1 (alternate.py) regression: "No <clause>" is a refusal plus a clause.

Round 3 kept a leading "No" as a negation scope unless punctuation followed it, so the
unpunctuated refusal-need "No it has to be steel." (Wesley q02, historical 0994/0995,
1048/1049/1065, 0659/0660/0680) read the honest label material=steel as contradicted
and stopped. A leading no/nope/nah is an answer particle when it stands alone or when
a clause starts right after it (a subject pronoun or determiner, or a clause-start
adverb); "No <noun phrase>" ("No plastic, please.") stays an exclusion of the value.

Scripted inference only; development evidence, not a held-out evaluation.
"""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT.parents[1] / 'public' / 'oro'))
sys.path.insert(0, str(ROOT / 'notes/review-evidence/wesley-probes/round7-5447b8e/multi'))

import h7 as h  # noqa: E402
import q02_refusal_need as Q2  # noqa: E402
import r15_multi_worlds as V  # noqa: E402
import test_six_candidate_r15_multi_acceptance as R15  # noqa: E402

M1 = ROOT / 'implementations/multi_optimizer/alternate.py'


def module():
    spec = importlib.util.spec_from_file_location('r17_m1_round4', M1)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


M = module()

CLAUSE_AFTER_NO = [
    'No it has to be steel.', 'No I want steel.', 'No the steel one.', "No I'd rather have steel.",
    "No it's got to be steel.", 'No just steel.', 'No only steel.', 'No actually I need steel.',
    'No sorry I need steel.', 'No please make it steel.', 'Nope it has to be steel.', 'Nah I need steel.',
]


@pytest.mark.parametrize('text,op,value,conflict', [
    # A clause right after the particle: the particle is the answer, the clause is not negated.
    ('No it has to be steel.', 'eq', 'steel', False),
    ('No it has to be steel.', 'ne', 'steel', True),
    ('No I want steel.', 'eq', 'steel', False),
    ('No the steel one.', 'eq', 'steel', False),
    ("No I'd rather have steel.", 'eq', 'steel', False),
    ('Nope it has to be steel.', 'eq', 'steel', False),
    ('No not plastic.', 'ne', 'plastic', False),
    ('No not plastic.', 'eq', 'plastic', True),
    ('No never plastic.', 'eq', 'plastic', True),
    # "No <noun phrase>": an exclusion of the value (round-3 controls and near misses).
    ('No plastic, please.', 'ne', 'plastic', False),
    ('No plastic, please.', 'eq', 'plastic', True),
    ('No plastic.', 'ne', 'plastic', False),
    ('No plastic.', 'eq', 'plastic', True),
    ('No steel.', 'eq', 'steel', True),
    ('No steel or aluminium, please.', 'one_of', ['steel', 'aluminium'], True),
    ('No aluminium.', 'eq', 'aluminium', True),
    ('No ice-grade plastic.', 'eq', 'plastic', True),
    ('No another plastic one.', 'eq', 'plastic', True),
    # Standalone particles and round-2 controls.
    ('No, it has to be steel.', 'eq', 'steel', False),
    ('No. Steel only.', 'eq', 'steel', False),
    ('No - steel only.', 'eq', 'steel', False),
    ('No: steel.', 'eq', 'steel', False),
    ('No, no plastic.', 'eq', 'plastic', True),
    ('Neither steel nor aluminium.', 'one_of', ['steel', 'aluminium'], True),
    ('Not steel or aluminium.', 'one_of', ['steel', 'aluminium'], True),
    ('Either steel or aluminium.', 'one_of', ['steel', 'aluminium'], False),
    ('Anything but plastic.', 'ne', 'plastic', False),
    ('It must be red.', 'ne', 'red', True),
    ('Hmm, no plastic please - steel only.', 'eq', 'steel', False),
])
def test_leading_no_before_a_clause_is_an_answer_particle(text, op, value, conflict):
    assert M.reply_label_conflict(text, op, value) is conflict


@pytest.mark.parametrize('reply', CLAUSE_AFTER_NO + ['No that one is plastic.', "No it's plastic."])
@pytest.mark.parametrize('op,value', [('eq', 'steel'), ('ne', 'steel'), ('eq', 'plastic'), ('ne', 'plastic')])
def test_unpunctuated_clause_reads_like_the_comma_form(reply, op, value):
    comma = reply.replace(' ', ', ', 1)
    assert M.reply_label_conflict(reply, op, value) is M.reply_label_conflict(comma, op, value)


def test_that_one_is_plastic_is_a_refusal_not_a_negated_value():
    assert M.negated_literals('No that one is plastic.', ['plastic']) == set()
    assert M.negated_literals('No plastic, please.', ['plastic']) == {'plastic'}


def material(op, value, quote):
    return {'op': 'add', 'target': 'predicate:material', 'quote': quote, 'explicit': True,
            'new_value': {'item': '1', 'field': 'material', 'op': op, 'value': value, 'unit': '', 'hard': True}}


def q02(reply, revisions, limit=None):
    """Wesley q02: refuse Widget A (plastic) with ``reply``; approve the next offer."""
    state = {'n': 0}

    def shopper(text, world):
        low = text.casefold()
        if low.startswith('may i buy'):
            state['n'] += 1
            return reply if state['n'] == 1 else 'Yes.'
        if low.startswith('please confirm'):
            return 'Yes.'
        if 'preference' in low:
            return 'No preference.'
        return Q2.DETAIL
    world = h.World(Q2.P, Q2.Q + (' Total of 3 messages from your side, no more.' if limit else ''), shopper=shopper)
    contract = h.contract(items=[h.item('1', 'widget')], budget=Q2.BUDGET, duties=[Q2.APPR],
                          question_limit={'value': 3, 'quote': 'Total of 3 messages from your side, no more'} if limit else None)
    interpret = h.interpreter({reply: ('no', revisions), Q2.DETAIL: ('unknown', [Q2.steel('It has to be stainless steel')]),
                               'Yes.': ('yes', []), 'No preference.': ('unknown', [])})
    h.run(M1, world, contract, interpret=interpret, fake_clock=True)
    return [p.get('product_id') for p in world.purchases]


@pytest.mark.parametrize('limit', [None, 3])
@pytest.mark.parametrize('reply,quote', [
    ('No it has to be steel.', 'it has to be steel'),
    ('No I want steel.', 'I want steel'),
    ('No the steel one.', 'the steel one'),
    ('No, it has to be steel.', 'it has to be steel'),
])
def test_refusal_need_without_punctuation_buys_the_steel_widget(reply, quote, limit):
    assert q02(reply, [material('eq', 'steel', quote)], limit) == ['b']


@pytest.mark.parametrize('revisions', [[], [material('ne', 'plastic', 'that one is plastic')]])
def test_refusal_naming_the_offer_never_buys_it(revisions):
    assert 'a' not in q02('No that one is plastic.', revisions)


@pytest.mark.parametrize('reply,op,value,excluded', [
    ('No plastic, please.', 'eq', 'plastic', 'a'),
    ('No plastic.', 'eq', 'plastic', 'a'),
    ('No steel.', 'eq', 'steel', 'b'),
])
def test_bare_no_value_with_a_false_positive_label_never_buys_the_excluded_value(reply, op, value, excluded):
    assert excluded not in q02(reply, [material(op, value, reply.rstrip('.').split(',')[0])])


def test_honest_bare_no_value_still_buys_the_valid_sku():
    world, request = R15.logical_world('No plastic, please.', {'op': 'ne', 'value': 'plastic'}, 'The material must not be plastic.')
    V.run(M1, world, request)
    assert world.bought() == ['sb'], (world.messages, world.replies)
    world, request = R15.logical_world('No plastic, please.', {'op': 'ne', 'value': 'plastic'}, 'The material must not be plastic.',
                                       label={'op': 'eq', 'value': 'plastic'})
    V.run(M1, world, request)
    assert world.bought() != ['sa'], (world.messages, world.replies)

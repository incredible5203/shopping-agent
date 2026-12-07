"""R17 round-3 M1 (alternate.py) regression: a bare "No <value>" excludes the value.

Round 2 stripped any leading "no" from a reply as an answer particle before
checking the interpreted label against the raw reply's polarity, so "No plastic,
please." with the honest label "material is not plastic" was read as contradicted
and the shopper update was left unresolved (historical 0012, Anthony
p05_hidden_answers). A leading "No" is an answer particle only when it stands
alone ("No,", "No.", "No -", "No:"); otherwise it negates what follows.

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

import r15_multi_worlds as V  # noqa: E402
import test_six_candidate_r15_multi_acceptance as R15  # noqa: E402

M1 = ROOT / 'implementations/multi_optimizer/alternate.py'


def module():
    spec = importlib.util.spec_from_file_location('r17_m1_round3', M1)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


M = module()

NOT_PLASTIC = {'op': 'ne', 'value': 'plastic'}
RESTATE = 'The material must not be plastic.'
BARE_NO = ['No plastic, please.', 'No plastic.', 'No plastic please', 'no plastic, thanks', 'Nope, no plastic.']


@pytest.mark.parametrize('text,op,value,conflict', [
    # Bare "No <value>": an exclusion of the value.
    ('No plastic, please.', 'ne', 'plastic', False),
    ('No plastic.', 'ne', 'plastic', False),
    ('No plastic please', 'ne', 'plastic', False),
    ('No plastic, please.', 'eq', 'plastic', True),
    ('No plastic.', 'eq', 'plastic', True),
    ('No steel.', 'eq', 'steel', True),
    ('No steel or aluminium, please.', 'one_of', ['steel', 'aluminium'], True),
    ('No steel or aluminium, please.', 'ne', 'steel', False),
    # A "No" standing alone is the answer, not a scope.
    ('No, it has to be steel.', 'eq', 'steel', False),
    ('No. Steel only.', 'eq', 'steel', False),
    ('No - steel only.', 'eq', 'steel', False),
    ('No — steel only.', 'eq', 'steel', False),
    ('No: steel.', 'eq', 'steel', False),
    ('Nope, steel.', 'eq', 'steel', False),
    ('No, no plastic.', 'ne', 'plastic', False),
    ('No, no plastic.', 'eq', 'plastic', True),
    # Round-2 controls.
    ('Neither steel nor aluminium.', 'one_of', ['steel', 'aluminium'], True),
    ('Not steel or aluminium.', 'one_of', ['steel', 'aluminium'], True),
    ('Either steel or aluminium.', 'one_of', ['steel', 'aluminium'], False),
    ('Anything but plastic.', 'ne', 'plastic', False),
    ('It has to be steel, not plastic.', 'eq', 'steel', False),
    ('Hmm, no plastic please - steel only.', 'eq', 'steel', False),
])
def test_leading_no_is_a_particle_only_when_it_stands_alone(text, op, value, conflict):
    assert M.reply_label_conflict(text, op, value) is conflict


@pytest.mark.parametrize('reply', BARE_NO)
def test_honest_bare_no_value_buys_the_valid_sku(reply):
    world, request = R15.logical_world(reply, NOT_PLASTIC, RESTATE)
    V.run(M1, world, request)
    assert world.bought() == ['sb'], (world.messages, world.replies)
    assert not V.internal_structure(world.messages), world.messages


@pytest.mark.parametrize('reply', BARE_NO)
def test_bare_no_value_with_a_false_positive_label_never_buys_the_excluded_value(reply):
    world, request = R15.logical_world(reply, NOT_PLASTIC, RESTATE, label={'op': 'eq', 'value': 'plastic'})
    V.run(M1, world, request)
    assert world.bought() != ['sa'], (world.messages, world.replies)


@pytest.mark.parametrize('reply', ['No plastic, please.', 'No plastic.'])
def test_bare_no_value_misread_as_a_positive_need_never_buys_the_excluded_value(reply):
    world, request = R15.logical_world(reply, {'op': 'eq', 'value': 'plastic'}, 'The material must be plastic.')
    V.run(M1, world, request)
    assert world.bought() != ['sa'], (world.messages, world.replies)

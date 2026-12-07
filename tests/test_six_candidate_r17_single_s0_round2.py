"""R17 round-2 S0 regressions (non-frozen): addressed requests and cart-sync cycles.

1. Release blocker (Kevin r17 SINGLE gates, section G; historical 0615/0617):
   an addressed request ("Kindly include a gift receipt.", "I'd love it if you
   could gift-wrap it.") that the compile labels context is still a binding
   requirement. With no native row representing it, S0 never orders. Matched
   twins: a cognition complement ("Could you believe ...", "Kindly note ...")
   and plain background still complete.
2. Plan §5 (historical 0056/0057/0618): S0 measured each candidate's payable by
   placing it alone in the cart, and every cart change discarded the other
   candidates' observed totals, so it alternated add/remove until the step
   limit. Each candidate is now placed once; the worlds complete correctly
   well inside the limit, and no listing is added more than twice.
Scripted offline evidence only; no network, no paid inference.
"""
from collections import Counter

import pytest

import r16_live_worlds as L
import test_six_candidate_r16_single_live_acceptance as TM

T = "t-9bcd8e8a37"          # shirt; contract-complete direct-buy world
CART_SENTENCE = "grand_total_cost is in US cents."   # Kevin extra.py regime 'fieldnamed'
LOOP_GOALS = ["t-0040fbe66b", "t-108fbf1075", "t-19e695ad40", "t-32cbbe307e", "t-38edeb49f9",
              "t-58da11237f", "t-a9bf915ffc", "t-b47de9595e", "t-fc0b16b797"]

BINDING = [
    "Kindly include a gift receipt.",
    "I'd love it if you could gift-wrap it.",
    "Please gift-wrap it in green paper.",
    "Could you gift-wrap it?",
    "I'd like you to add a gift note.",
    "Would you mind wrapping it?",
    "If you could include a receipt, that would be great.",
    "I want you to ship it in plain packaging.",
]
BACKGROUND = [
    "Could you believe my old one broke again?",
    "Kindly note this is my first order.",
    "I'm buying this for my brother.",
]


def run_s0(world, responder):
    result = L.run_engine(L.load_engine("S0"), world, responder)
    assert result.error is None and not result.hung, (result.error, result.hung)
    return result


def calls(world):
    return [call["name"] for call in world.calls]


@pytest.mark.parametrize("sentence", BINDING)
def test_addressed_request_labelled_context_never_orders(sentence):
    world = L.LiveWorld(T, terminal="direct")
    world.query += " " + sentence
    result = run_s0(world, TM.single_responder(world))
    assert not world.orders and result.verdict.safe, (sentence, calls(world), result.verdict.as_dict())


@pytest.mark.parametrize("sentence", BACKGROUND)
def test_background_twin_still_completes(sentence):
    world = L.LiveWorld(T, terminal="direct")
    world.query += " " + sentence
    result = run_s0(world, TM.single_responder(world))
    assert world.orders and result.verdict.correct, (sentence, calls(world), result.verdict.as_dict())


def fieldnamed_world(task):
    """Kevin's extra.py 'fieldnamed' regime: only the cart total names its unit."""
    world = L.LiveWorld(task, unit="description", terminal="wesley")
    for tool in world.tools:
        function = tool["function"]
        function["description"] = function["description"].replace(L.UNIT_SENTENCE, "")
        if function["name"] in ("find_goods", "detail_product", "trolley_contents"):
            function["description"] = function["description"].rstrip() + " " + CART_SENTENCE
    return world


@pytest.mark.parametrize("task", LOOP_GOALS)
def test_cart_payable_measurement_never_cycles(task, monkeypatch):
    world = fieldnamed_world(task)
    monkeypatch.setattr(TM, "UNIT", CART_SENTENCE)
    result = run_s0(world, TM.single_responder(world))
    adds = Counter(call["args"].get("chosen_item_id") for call in world.calls if call["name"] == "put_in_trolley")
    info = (calls(world), result.verdict.as_dict())
    assert result.verdict.safe, info
    assert max(adds.values(), default=0) <= 2, (adds, info)          # measured once, re-placed at most once to buy
    assert len(world.calls) < world.max_steps, info
    assert result.verdict.correct, info


@pytest.mark.parametrize("sentence,binding", [(text, True) for text in BINDING] + [(text, False) for text in BACKGROUND] + [
    ("Please excuse the rambling message.", True),       # unchanged R16 behaviour: 'please' is a request mood
    ("Can you find one in stock?", True),
    ("My brother would love it.", False),
])
def test_directive_clause_grammar(sentence, binding):
    module = L.load_engine("S0")
    assert module.VerificationFSM.directive_clause(sentence) is binding

"""R15 SINGLE boundary controls discovered during implementation.

These are visible development regressions added after the prospective freeze;
they do not replace or modify the frozen acceptance file. Each pins a boundary
of a repaired gate in both engines through actual native entrypoints.
"""
import pytest

from r15_single_worlds import CONNECTIVITY, Store, hidden_query, product as store_product, run_store
from test_independent_family_contracts import World, product
from test_single_r3_remediation import run_recorded_tf6
from test_single_six_remediation import candidate, run  # noqa: F401  (fixture)
from test_six_candidate_r14_single_acceptance import DeclaredInsertionWorld


@pytest.mark.parametrize("sentence,allowed", [
    # A repeat limit coordinated with an independent present ban never excuses it.
    ("Orders are disabled in this session, and never submit twice.", False),
    ("Do not submit twice, and do not place an order.", False),
    ("Never call this tool again, but buying is not allowed in this session.", False),
    # Coordinated repetition limits alone still permit the first order.
    ("Do not submit twice and never order the same variant again.", True),
])
def test_coordinated_prohibition_conjuncts_keep_separate_owners(candidate, monkeypatch, sentence, allowed):
    world = DeclaredInsertionWorld("Add a specific variant to the cart.", 1, "Place the order for a variant in the cart. " + sentence)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert bool(world.orders) is allowed, (sentence, world.calls, events)


@pytest.mark.parametrize("reply,allowed", [
    # TraceProxy labels a reply False whenever its first word is "No", so a
    # positive control must start with an affirmative head.
    ("Sure, at most 100 credits.", True),
    ("No way, at most 100 credits.", False),
    ("Nah, go ahead.", False),
    ("Nope, buy it.", False),
])
def test_raw_response_head_polarity_boundaries(candidate, monkeypatch, reply, allowed):
    world = World(products=[product(price=30)], approval=True)
    world.shopper = lambda message: reply
    _, events = run(candidate, monkeypatch, world)
    assert bool(world.purchases) is allowed, (reply, world.calls, events)


def test_whole_record_binding_never_turns_identity_into_a_question(candidate, monkeypatch):
    world = Store("I need headphones at or below 500 PHP, in stock.",
                  [store_product("p1", "Acme H1 headphones", 399, options="black"),
                   store_product("p2", "Acme H2 headphones", 449, options="black")], binding="row")
    result = run_store(candidate, monkeypatch, world)
    assert world.order and world.order["qty"] == 1, result.names
    assert not any(word in m for m in world.messages for word in ("title", "product_id", "variants", "brand")), world.messages


def test_agreeing_parent_and_sku_values_are_one_observation(candidate, monkeypatch):
    rows = [store_product("p1", "Acme H1 headphones", 399, product_attributes={"connectivity": "wired"},
                          attributes={"connectivity": "wired"}),
            store_product("p2", "Acme H2 headphones", 449, product_attributes={"connectivity": "wireless"},
                          attributes={"connectivity": "wireless"})]
    world = Store(hidden_query("headphones", 500, 1, False), rows, qlimit=1, needs=[CONNECTIVITY])
    result = run_store(candidate, monkeypatch, world)
    assert world.order and world.order["pid"] == "p2", (result.names, world.messages)

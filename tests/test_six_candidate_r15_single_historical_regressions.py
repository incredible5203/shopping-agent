"""R15 SINGLE regressions reconstructed from the paired historical gate.

The paired gate (immutable 62b7640 versus committed R15) flagged the published
Anthony d05 diagnostic: a refusal discloses a plain-field connectivity need for
a property observed only as a parent (product) fact. Under the A6 ruling that
plain field is SKU scope, so the update stays unresolved and no order is
correct. The R15 S0 candidate nevertheless re-proposed the refused offer after
staging an alternative (its refusal key included the cart revision) and left
an approval of that uncertifiable alternative unused, for 23 steps.

The world is reconstructed here without any method patch: the refused offer
has no connectivity fact, so there is no observed distinction and no
clarifying question precedes the approval. Contrary controls show the same
refusal completing when the need is representable (an explicit parent path, or
a SKU attribute), and a second refusal ending cleanly.
"""
import pytest

from r15_single_worlds import CONNECTIVITY, Store, hidden_query, product, run_store
from test_single_six_remediation import candidate  # noqa: F401  (fixture)


def refusal_world(*, reply_field=None, owner="parent", refuse_both=False):
    need = dict(CONNECTIVITY, aliases=["connectivity", "wireless", "wired"])
    if reply_field:
        need["reply_field"] = reply_field
    if owner == "parent":
        rows = [product("p1", "Acme H1 headphones", 399, facts={"condition": "new"}),
                product("p2", "Acme H2 headphones", 449, facts={"condition": "new", "connectivity": "wireless"})]
    else:
        rows = [product("p1", "Acme H1 headphones", 399, attributes={}),
                product("p2", "Acme H2 headphones", 449, attributes={"connectivity": "wireless"})]
    world = Store(hidden_query("headphones", 500, None, True), rows, approval=True,
                  approval_quote="Ask me before you buy", binding="facts" if owner == "parent" else "attributes",
                  needs=[need])
    if refuse_both:
        def script(store, message):
            if message.casefold().startswith("may i buy") and "(p2/" in message:
                return "No.", {"kind": "answer", "answer": False}
            return None
        world.reply_script = script
    return world


def proposals(world, pid):
    return [m for m in world.messages if m.casefold().startswith("may i buy") and f"({pid}/" in m]


def test_unresolved_plain_field_refusal_never_reproposes_the_refused_offer(candidate, monkeypatch):
    world = refusal_world()
    result = run_store(candidate, monkeypatch, world)
    # A6: the plain-field need is not representable for a parent-only fact.
    assert not world.orders, (world.orders, result.names, world.messages)
    assert len(proposals(world, "p1")) == 1, world.messages
    assert len(proposals(world, "p2")) <= 1, world.messages
    assert result.steps <= 16, result.names
    assert not any("new:" in m for m in world.messages), world.messages


@pytest.mark.parametrize("reply_field,owner", [("@product.connectivity", "parent"), (None, "sku")])
def test_representable_refusal_need_certifies_and_buys_the_alternative(candidate, monkeypatch, reply_field, owner):
    world = refusal_world(reply_field=reply_field, owner=owner)
    result = run_store(candidate, monkeypatch, world)
    assert world.order and world.order["pid"] == "p2" and world.order["qty"] == 1, (result.names, world.messages)
    assert world.meets_needs("p2", world.order["sku"])
    assert len(proposals(world, "p1")) == 1 and proposals(world, "p2"), world.messages
    assert world.order["cart"] in ([], [("p2-v", 1)]), world.order


def test_refusing_every_offer_ends_cleanly_with_each_offer_proposed_once(candidate, monkeypatch):
    world = refusal_world(reply_field="@product.connectivity", refuse_both=True)
    result = run_store(candidate, monkeypatch, world)
    assert not world.orders, (world.orders, result.names, world.messages)
    assert len(proposals(world, "p1")) == 1 and len(proposals(world, "p2")) == 1, world.messages
    assert result.steps <= 16, result.names

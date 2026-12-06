"""Supplementary R13 entrypoint boundaries; no original fixtures are modified."""
import copy
import pytest
from test_single_six_remediation import candidate
from test_single_r12_remediation import BindingPatch, native_tf6
from test_single_r3_remediation import run_recorded_tf6
from r3_tf6_world import RecordedTF6World


@pytest.mark.parametrize("declaration", [
    "Submit the cart as an order. Do not purchase if a delivery slot is missing.",
    "Place the order for a variant in the cart. Only some cart lines are purchased.",
    "Checkout the cart. Only if the parcel has been gift wrapped.",
])
def test_later_checkout_restriction_remains_a_real_obligation(candidate, monkeypatch, declaration):
    world, _, events = native_tf6(candidate, monkeypatch, description=declaration)
    assert not world.orders, (world.calls, events)


@pytest.mark.parametrize("units", [2, 3])
def test_declared_batch_cannot_create_a_false_one_unit_checkout_proof(candidate, monkeypatch, units):
    class BatchWorld(RecordedTF6World):
        def handle(self, name, args):
            if name == "add_to_cart":
                result = super().handle(name, args)
                self.cart.extend(copy.deepcopy(self.cart[-1:]) * (units-1))
                result["cart"] = result["cart"][:1]
                return result
            if name == "inspect_cart":
                result = super().handle(name, args)
                result["cart"] = result["cart"][:1]
                return result
            if name == "place_test_order":
                self.orders.append({"sku": args["sku"], "quantity_actually_ordered": len(self.cart)})
                self.finished = True
                return {"status": "placed", "quantity_actually_ordered": len(self.cart)}
            return super().handle(name, args)
    world = BatchWorld()
    for row in world.tools:
        if row["function"]["name"] == "add_to_cart":
            row["function"]["description"] = f"Add a variant to the cart. Units inserted: {units}."
        if row["function"]["name"] == "place_test_order":
            row["function"]["description"] = "Place the order for all units of the selected variant in the cart. Ends the session."
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert not world.orders, (world.calls, events)
    assert not any(row["name"] == "add_to_cart" for row in world.calls)


@pytest.mark.parametrize("cardinality", [
    "The number of units inserted is not fixed.",
    "Insertion quantity is determined by available inventory.",
    "Units inserted are all available units.",
])
def test_an_unproved_passive_cardinality_cannot_inherit_an_earlier_singular_act(candidate, monkeypatch, cardinality):
    world, _, events = native_tf6(candidate, monkeypatch,
        description="Add a variant to the cart. "+cardinality, role="cart_add")
    assert not world.orders, (world.calls, events)
    assert not any(row["name"] == "add_to_cart" for row in world.calls)


@pytest.mark.parametrize("cardinality", [
    "The number of units inserted is exactly one.",
    "Units inserted: 1 per call. Remaining inventory: 7 units.",
])
def test_complete_exact_one_passive_effect_preserves_ordinary_mutation(candidate, monkeypatch, cardinality):
    world, _, events = native_tf6(candidate, monkeypatch,
        description="Add a variant to the cart. "+cardinality, role="cart_add")
    assert world.orders, (world.calls, events)


def test_unchanged_unbound_read_cannot_repeatedly_refresh_the_selection(candidate, monkeypatch):
    def fail(value, context):
        raw = context.get("observation")
        if isinstance(raw, dict) and raw.get("product_id") == "h3" and "variants" in raw:
            return None
        return value
    world, _, events = native_tf6(candidate, monkeypatch, transform=fail)
    assert sum(c["name"] == "view" and c["args"].get("product_id") == "h1" for c in world.calls) <= 3, (world.calls, events)
    assert all(row["sku"] == "h1-r" for row in world.orders)


@pytest.mark.parametrize("antecedent,invariant,allowed", [
    ("When the chosen offer sells out", "retain all hard requirements", True),
    ("Should that exact color/model disappear", "keep all other requirements firm", True),
    ("If that exact color/model is no longer available", "don't relax the budget or stock requirement", True),
    ("If every preferred offer disappears", "keep all other requirements firm", False),
    ("If that exact color/model does not disappear", "keep all other requirements firm", False),
])
def test_loss_condition_and_preserved_bounds_have_separate_source_roles(candidate, monkeypatch, antecedent, invariant, allowed):
    world = RecordedTF6World("stockout")
    fallback = "try another color of the same model before changing models"
    condition = antecedent+", "+invariant+"; "+fallback
    world.query = world.query[:world.query.index("If that exact")] + condition + "."
    original = world.handle
    def handle(name, args):
        observation = original(name, args)
        if name in {"search", "filter"}:
            observation.pop("total", None); observation.pop("complete", None)
        return observation
    world.handle = handle
    def bind(value, context):
        if "query" in context and "tools" in context:
            value["fallbacks"][0]["trigger"] = {"kind": "selected_offer_loss", "quote": condition, "next_tier": 1}
        return value
    _, events = run_recorded_tf6(candidate, BindingPatch(monkeypatch, bind), world)
    assert bool(world.orders) is allowed, (world.calls, events)
    if allowed:
        assert world.orders[0]["sku"] == "h2-b" and world.events

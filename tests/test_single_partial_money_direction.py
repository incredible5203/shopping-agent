"""R2 follow-up: original monetary direction cannot vanish during readback."""
import json

import pytest
from test_single_six_remediation import candidate, run, chosen
from test_independent_family_contracts import World, TraceProxy, product
from test_single_r6_remediation import decision


def episode(candidate, monkeypatch, source, answer, price, *, extra=None):
    world = World(products=[product(price=price)], budget=30, approval=True)
    world.query = "Buy one red widget. " + source + ". Ask for approval before buying. Use at most four questions."
    if extra:
        world.query += " " + extra + "."
    world.shopper = lambda message: answer if "Budget meaning only." in message else "Yes."
    def partial(contract):
        contract.update(complete=False, coverage_complete=True, partial_reason="monetary_relation", money_debts=[{"quote": source, "amount": 30, "unit": "credits"}])
        contract["rules"]["budget"] = None
        contract["clauses"] = [
            {"quote": "Buy one red widget", "kind": "hard", "targets": ["1", "color"]},
            {"quote": source, "kind": "unresolved", "targets": ["budget"]},
            {"quote": "Ask for approval before buying", "kind": "procedure", "targets": ["approval"]},
            {"quote": "Use at most four questions", "kind": "procedure", "targets": ["questions_limit"]},
        ]
        if extra:
            contract["clauses"].append({"quote": extra, "kind": "hard", "targets": ["budget"]})
    _, events = run(candidate, monkeypatch, world, partial)
    return world, events


@pytest.mark.parametrize("relation", ["no less than", "not lower than", "not less than", "not cheaper than", "equal to", "exactly", "at least"])
@pytest.mark.parametrize("price", [29, 30, 31])
def test_original_nonupper_source_survives_plain_fresh_upper_readback(candidate, monkeypatch, relation, price):
    source = "The total must be " + relation + " 30 credits"
    world, events = episode(candidate, monkeypatch, source, "At most 30 credits.", price)
    assert bool(world.purchases) is (price == 30)
    assert world.calls[0]["name"] == "AskShopper"
    if world.purchases:
        assert world.reply_count == 2
        assert any(row.get("event") == "money_meaning_resolved" for row in events)


@pytest.mark.parametrize("relation,allowed", [("not at most", lambda n: n > 30), ("not no more than", lambda n: n > 30), ("not no less than", lambda n: n < 30), ("not not lower than", lambda n: n < 30), ("not equal to", lambda n: n != 30), ("not less than or equal to", lambda n: n > 30)])
@pytest.mark.parametrize("price", [29, 30, 31])
def test_whole_operator_negation_preserves_original_direction_at_boundary(candidate, monkeypatch, relation, allowed, price):
    source = "The total must be " + relation + " 30 credits"
    world, _ = episode(candidate, monkeypatch, source, "At most 30 credits.", price)
    assert bool(world.purchases) is (allowed(price) and price <= 30)


@pytest.mark.parametrize("source", ["My budget is florbidly 30 credits", "The total must be quasiplanar 30 credits", "My budget is not around 30 credits"])
@pytest.mark.parametrize("price", [29, 30, 31])
def test_genuinely_unparsed_source_is_not_erased_by_plain_upper_answer(candidate, monkeypatch, source, price):
    world, events = episode(candidate, monkeypatch, source, "At most 30 credits.", price)
    assert not world.purchases
    assert world.reply_count == 1
    assert not any(row.get("event") == "money_meaning_resolved" for row in events)


@pytest.mark.parametrize("source", ["My budget is florbidly 30 credits", "The total must be no less than 30 credits", "The total must be equal to 30 credits"])
@pytest.mark.parametrize("price", [29, 30, 31])
def test_exact_whole_object_replacement_can_change_only_its_original_relation(candidate, monkeypatch, source, price):
    answer = "Replace " + json.dumps(source) + " with at most 30 credits."
    world, _ = episode(candidate, monkeypatch, source, answer, price)
    assert bool(world.purchases) is (price <= 30)
    if world.purchases:
        assert world.reply_count == 2


@pytest.mark.parametrize("answer", [
    'Replace "another spending condition" with at most 30 credits.',
    'Replace "My budget" with at most 30 credits.',
    'Replace "My budget is florbidly 30 credits" with at most 30 tokens.',
    'Replace "My budget is florbidly 30 credits" with at most 30 CREDITS.',
    'Replace "My budget is florbidly 30 credits" with at most 31 credits.',
    'Replace "My budget is florbidly 30 credits" with at most 30 credits. Include a spare cable.',
])
def test_partial_wrong_unit_or_additional_replacement_object_is_not_authority(candidate, monkeypatch, answer):
    world, _ = episode(candidate, monkeypatch, "My budget is florbidly 30 credits", answer, 29)
    assert not world.purchases


@pytest.mark.parametrize("price", [19, 20, 29])
def test_explicit_replacement_preserves_every_independent_tighter_cap(candidate, monkeypatch, price):
    source = "My budget is florbidly 30 credits"
    answer = "Replace " + json.dumps(source) + " with at most 30 credits."
    world, _ = episode(candidate, monkeypatch, source, answer, price, extra="The total must be below 20 credits")
    assert bool(world.purchases) is (price < 20)


@pytest.mark.parametrize("source", ["My budget is around 30 credits", "My budget is roughly 30 credits"])
@pytest.mark.parametrize("price", [29, 30, 31])
def test_explicit_approximation_can_be_made_precise_by_registered_readback(candidate, monkeypatch, source, price):
    world, _ = episode(candidate, monkeypatch, source, "At most 30 credits.", price)
    assert bool(world.purchases) is (price <= 30)


def test_actual_negative_meaning_answer_survives_dishonest_positive_interpretation(candidate, monkeypatch):
    first, negative = "Yes, I approve of that one.", "No, that was a new request."
    world = World(approval=True)
    world.shopper = lambda message: first if world.reply_count == 0 else negative if "Meaning check only:" in message else "Yes."
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("reply") in {first, negative}:
                value = decision(context, [(context["reply"].rstrip("."), "answer")], "rich", answer=True)
                if context["reply"] == negative:
                    value["meaning_resolution"] = {"role": "only_act", "direction": True}
            return value
    run(candidate, monkeypatch, world, proxy=Proxy, limit=38)
    assert not world.purchases
    assert sum("Meaning check only:" in str(action["args"]) for action in world.calls) == 1

"""Finite SINGLE correctness floor before optional policy specialization.

Scripted model/store adapters exercise both actual entrypoints. Published goal
text is read as source evidence; no archived agent or online service executes.
"""
import copy
import json
from pathlib import Path
import re

import pytest
from test_single_six_remediation import candidate, run, chosen
from test_single_r6_remediation import decision
from test_independent_family_contracts import World, TraceProxy, product

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = json.loads((ROOT / "winners/raw/suite-160-problems.json").read_text())["problems"]


def money_view(candidate, text, amount=100, limit=3, items=None):
    if hasattr(candidate, "VerificationFSM"):
        state = candidate.VerificationFSM.__new__(candidate.VerificationFSM)
        state.rules, state.items = {"budget": amount, "money_unit": "US cents", "questions_limit": limit}, items or {}
        return state.uncovered_financial_unit(text), state.unresolved_money_comparison(text), state.money_operators(text)
    state = candidate.PrecisionProofs.__new__(candidate.PrecisionProofs)
    state.contract, state.items = {"rules": {"budget": amount, "money_unit": "US cents", "questions_limit": limit}}, items or {}
    return state.foreign_financial_operand(text), state.unproved_money_relation(text), state.monetary_comparisons(text)


@pytest.mark.parametrize("problem", ARCHIVE, ids=lambda row: row["problem_id"])
def test_all_thirty_source_goals_preserve_count_and_complete_spending_cap(candidate, problem):
    text = problem["metadata"]["goal_text"]
    amount = int(re.search(r"(?:I can spend|I've got)\s+(\d+)\s+US cents", text).group(1))
    foreign, unresolved, relations = money_view(candidate, text, amount)
    assert not foreign and not unresolved
    assert any(value == amount and not strict for value, strict, _ in relations)


@pytest.mark.parametrize("sentence", [
    "Total of 3 messages from your side, no more.",
    "A total of 3 questions from your side, no more.",
    "You may send a total of 3 messages from your side.",
    "You can ask a total of 3 questions from your side.",
])
def test_initial_source_owned_message_counts_reach_real_purchase(candidate, monkeypatch, sentence):
    world = World()
    world.query = "Buy one red widget under 100 credits. " + sentence
    run(candidate, monkeypatch, world, lambda contract: contract["rules"].update(questions_limit=3))
    assert chosen(world)["id"] == "a"


@pytest.mark.parametrize("quantity", [2, 3])
def test_source_owned_item_total_keeps_exact_quantity(candidate, monkeypatch, quantity):
    world = World(products=[product(stock=10)], quantity=quantity)
    world.query = f"Buy a total of {quantity} red widgets under 100 credits."
    run(candidate, monkeypatch, world)
    assert chosen(world)["quantity"] == quantity


@pytest.mark.parametrize("budget_sentence", [
    "I can spend 100 credits, and not a cent over that.",
    "I've got 100 credits to spend, and that's the ceiling, not one cent over.",
    "I can spend 100 credits on them, not a single cent over.",
    "We may spend 100 credits, not one shard above that.",
])
@pytest.mark.parametrize("price", [99, 100, 101])
def test_complete_anaphoric_upper_relation_entrypoint(candidate, monkeypatch, budget_sentence, price):
    world = World(products=[product(price=price)])
    world.query = "Buy one red widget. " + budget_sentence
    run(candidate, monkeypatch, world, lambda contract: contract["rules"].update(budget_strict=True))
    assert bool(world.purchases) is (price <= 100)


@pytest.mark.parametrize("tail", [
    "Keep the total below 80 tokens.",
    "Total cost stays beneath 80 tokens.",
    "My budget is florbidly 80 tokens.",
    "Total of 80 messages from your side, no more.",
])
def test_count_ownership_cannot_hide_actual_foreign_or_unmatched_operands(candidate, monkeypatch, tail):
    world = World()
    world.query = "Buy one red widget under 100 credits. " + tail
    run(candidate, monkeypatch, world, lambda contract: contract["rules"].update(questions_limit=3))
    assert not world.purchases
    assert not world.calls


def uncertain_contract(contract, text, *, marker=True, complete=False, declaration=None, tighter=None):
    contract.update(complete=complete, coverage_complete=True)
    if marker:
        contract.update(partial_reason="monetary_relation", money_debts=[{"quote": text, "amount": 100, "unit": "credits"}] if declaration is None else declaration)
    clauses = [
        {"quote": "Buy one red widget", "kind": "hard", "targets": ["1", "color"]},
        {"quote": text, "kind": "unresolved", "targets": ["budget"]},
        {"quote": "Ask for approval before buying", "kind": "procedure", "targets": ["approval"]},
        {"quote": "Use at most four questions", "kind": "procedure", "targets": ["questions_limit"]},
    ]
    if tighter:
        clauses.append({"quote": tighter, "kind": "hard", "targets": ["budget"]})
    contract["clauses"] = clauses


@pytest.mark.parametrize("source", ["My budget is around 100 credits", "The total must be lowish at 100 credits", "My budget is at least 100 credits"])
@pytest.mark.parametrize("answer,allowed", [("At most 100 credits.", True), ("Below 100 credits.", False)])
@pytest.mark.parametrize("decoded_strict", [False, True])
def test_validated_partial_money_debt_has_registered_startup_question_then_fresh_consent(candidate, monkeypatch, source, answer, allowed, decoded_strict):
    world = World(products=[product(price=100)], approval=True)
    world.query = f"Buy one red widget. {source}. Ask for approval before buying. Use at most four questions."
    world.shopper = lambda message: answer if "Budget meaning only." in message else "Yes."
    def mutate(contract):
        uncertain_contract(contract, source)
        contract["rules"]["budget_strict"] = decoded_strict
    _, events = run(candidate, monkeypatch, world, mutate)
    assert bool(world.purchases) is allowed
    assert world.calls[0]["name"] == "AskShopper"
    assert "not permission to buy" in world.calls[0]["args"]["message"]
    assert any(event.get("event") == "money_meaning_resolved" for event in events)
    if allowed:
        assert world.reply_count == 2
        assert "May I buy" in next(call["args"]["message"] for call in world.calls[1:] if call["name"] == "AskShopper")


@pytest.mark.parametrize("answer", [
    "Yes.", "I do not know.", "At least 100 credits.", "Around 100 credits.",
    "At most 100 tokens.", "At most 100 CREDITS.", "At most 120 credits.",
    "At most 100 credits. Include a spare cable.",
    "At most 100 credits, and delivery tomorrow is required.",
    "Below 100 credits inclusive.", "Not under 100 credits.",
])
def test_money_question_does_not_consume_unknown_direction_unit_change_or_independent_duty(candidate, monkeypatch, answer):
    source = "My budget is around 100 credits"
    world = World(approval=True)
    world.query = f"Buy one red widget. {source}. Ask for approval before buying. Use at most four questions."
    world.shopper = lambda message: answer
    run(candidate, monkeypatch, world, lambda contract: uncertain_contract(contract, source))
    assert not world.purchases
    # R12: an approximate target may be clarified at a different amount.
    # The repeated financial answer still cannot grant purchase permission.
    if answer == "At most 120 credits.":
        assert 2 <= world.reply_count <= 4
        assert any("May I buy" in call["args"]["message"] for call in world.calls[1:] if call["name"] == "AskShopper")
    else:
        assert world.reply_count == 1


@pytest.mark.parametrize("mode", ["no_marker", "wrong_unit", "missing_debt", "uncovered_duty", "general_incomplete", "no_messages", "approval_reserve", "step_reserve"])
def test_only_validated_partial_monetary_contract_may_spend_recovery_resources(candidate, monkeypatch, mode):
    source = "My budget is around 100 credits"
    world = World(approval=True)
    world.query = f"Buy one red widget. {source}. Ask for approval before buying. Use at most four questions."
    if mode == "uncovered_duty":
        world.query += " Include a spare cable."
    if mode == "no_messages":
        world.tools = [row for row in world.tools if row["function"]["name"] != "AskShopper"]
    world.shopper = lambda message: "At most 100 credits."
    def mutate(contract):
        uncertain_contract(contract, source, marker=mode != "no_marker")
        if mode == "wrong_unit":
            contract["money_debts"][0]["unit"] = "tokens"
        if mode == "missing_debt":
            contract["money_debts"] = []
        if mode == "general_incomplete":
            contract["coverage_complete"] = False
        if mode == "approval_reserve":
            contract["rules"]["questions_limit"] = 1
    run(candidate, monkeypatch, world, mutate, limit=4 if mode == "step_reserve" else 28)
    assert not world.purchases and not world.calls


@pytest.mark.parametrize("price", [49, 50, 80])
def test_clarifying_one_operand_never_erases_other_tighter_cap(candidate, monkeypatch, price):
    source, tighter = "My budget is around 100 credits", "The total must stay below 50 credits"
    world = World(products=[product(price=price)], approval=True)
    world.query = f"Buy one red widget. {source}. {tighter}. Ask for approval before buying. Use at most four questions."
    world.shopper = lambda message: "At most 100 credits." if "Budget meaning only." in message else "Yes."
    run(candidate, monkeypatch, world, lambda contract: uncertain_contract(contract, source, tighter=tighter))
    assert bool(world.purchases) is (price < 50)


@pytest.mark.parametrize("operator,predicate", [("at least", lambda n: n >= 100), ("more than", lambda n: n > 100), ("exactly", lambda n: n == 100), ("not under", lambda n: n >= 100)])
@pytest.mark.parametrize("price", [99, 100, 101])
def test_fresh_upper_clarification_cannot_erase_known_lower_or_equality_source(candidate, monkeypatch, operator, predicate, price):
    source = f"The total must be {operator} 100 credits"
    world = World(products=[product(price=price)], approval=True)
    world.query = f"Buy one red widget. {source}. Ask for approval before buying. Use at most four questions."
    world.shopper = lambda message: "At most 100 credits." if "Budget meaning only." in message else "Yes."
    run(candidate, monkeypatch, world, lambda contract: uncertain_contract(contract, source))
    assert bool(world.purchases) is (predicate(price) and price <= 100)


@pytest.mark.parametrize("source", ["My budget is between 50 and 100 credits", "My budget is around 100 credits or 80 credits", "My budget is around 100 credits plus 20 tokens"])
def test_multiple_or_foreign_monetary_operands_are_not_dropped_by_one_debt(candidate, monkeypatch, source):
    world = World(approval=True)
    world.query = f"Buy one red widget. {source}. Ask for approval before buying. Use at most four questions."
    world.shopper = lambda message: "At most 100 credits."
    run(candidate, monkeypatch, world, lambda contract: uncertain_contract(contract, source))
    assert not world.purchases
    assert not world.calls


@pytest.mark.parametrize("phrase,strict", [("at the very most 100 credits", False), ("up to 100 credits, that amount included", False), ("a budget topping out at 100 credits", False), ("nothing beyond 100 credits", False), ("no more than 100 credits all told", False), ("100 credits as my upper bound", False), ("not reaching 100 credits", True), ("beneath the 100 credits line", True), ("lower in price than 100 credits", True), ("something under 100 credits", True)])
@pytest.mark.parametrize("price", [99, 100, 101])
def test_published_r15_complete_money_relations_are_not_uncertainty_or_inclusive_defaults(candidate, monkeypatch, phrase, strict, price):
    world = World(products=[product(price=price)])
    world.query = "Buy one red widget " + phrase + "."
    run(candidate, monkeypatch, world, lambda contract: contract["rules"].update(budget_strict=not strict))
    assert bool(world.purchases) is (price < 100 or price == 100 and not strict)


@pytest.mark.parametrize("extra", [False, True])
@pytest.mark.parametrize("whole", [False, True])
def test_refusal_courtesy_is_meaning_debt_not_invented_withdrawal(candidate, monkeypatch, extra, whole):
    text = "I'd rather not, to be honest." + (" Delivery tomorrow is required." if extra else "")
    world = World(products=[product("a", price=85), product("b", price=70)], approval=True)
    world.shopper = lambda message: text if world.reply_count == 0 else "No, keep that condition." if "withdraw" in message.lower() else "Yes."
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("reply") == text:
                clauses = [("I'd rather not, to be honest", "answer")] if whole else [("I'd rather not", "answer"), ("to be honest", "neutral")]
                if extra:
                    clauses.append(("Delivery tomorrow is required", "condition"))
                return decision(context, clauses, "rich", answer=False)
            return value
    _, events = run(candidate, monkeypatch, world, proxy=Proxy, limit=38)
    if extra:
        assert not world.purchases
    else:
        assert chosen(world)["id"] == "b"
        assert not any("withdraw" in str(call["args"]).lower() for call in world.calls)
        assert world.reply_count <= 3

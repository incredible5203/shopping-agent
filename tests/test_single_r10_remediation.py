"""R10 SINGLE native monetary-diagnostic and scoped reply-recovery contracts.

Adapters describe actual source roles; they never choose tool actions. Current
source/artifact selection is inherited from the ordinary six-candidate loader.
"""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest
from test_single_six_remediation import candidate, run, chosen
from test_independent_family_contracts import World, TraceProxy, product

ROOT = Path(__file__).resolve().parents[1]
CONTROL = "91307180f1887677429de67a94ae1bb53b814b59"
CONTROL_HASHES = {"agent.py": "b2f7bc3b6e6ef881e88ac466a0709546ee28133bdfae7a8d55b959dbef58cba9", "alternate.py": "12292353c70194d518d1e6a947eb0a605c9f1a86a139a927cd1de906abf2a752"}


def load_control(candidate, directory):
    filename = "agent.py" if hasattr(candidate, "VerificationFSM") else "alternate.py"
    raw = subprocess.check_output(["git", "show", CONTROL+":implementations/single_precision/"+filename], cwd=ROOT)
    assert hashlib.sha256(raw).hexdigest() == CONTROL_HASHES[filename]
    path = directory/filename
    path.write_bytes(raw)
    name = "single_r10_control_"+filename.replace(".", "_")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def money_case(module, monkeypatch, *, source="100 credits is my limit", price=100, strict=False, repair="valid", response=None, limit=4, tail=""):
    world = World(products=[product(price=price)], approval=True)
    world.query = "Buy one red widget. "+source+". Ask for approval before buying. Use at most four questions."+tail
    answer = response or "Replace "+json.dumps(source)+" with "+("Below" if strict else "At most")+" 100 credits."
    world.shopper = lambda message: answer if "Budget meaning only." in message else "Yes."
    def mutate(contract):
        contract.update(complete=True, coverage_complete=True)
        contract["rules"].update(budget=100, budget_strict=False, questions_limit=limit)
        contract["clauses"] = [
            {"quote": "Buy one red widget", "kind": "hard", "targets": ["1", "color"]},
            {"quote": source, "kind": "hard", "targets": ["budget"]},
            {"quote": "Ask for approval before buying", "kind": "procedure", "targets": ["approval"]},
            {"quote": "Use at most four questions", "kind": "procedure", "targets": ["questions_limit"]}]
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            diagnostic = context.get("validation_error", {})
            if isinstance(diagnostic, dict) and diagnostic.get("reason") == "monetary_relation_verification" and repair != "unchanged":
                value.update(complete=False, coverage_complete=True, partial_reason="monetary_relation", money_debts=copy.deepcopy(diagnostic["money_debts"]))
                value["clauses"][1]["kind"] = "unresolved"
                if repair == "amount": value["money_debts"][0]["amount"] = 101
                if repair == "unit": value["money_debts"][0]["unit"] = "tokens"
                if repair == "missing": value.pop("money_debts")
            return value
    client, events = run(module, monkeypatch, world, mutate, Proxy)
    return world, client, events


@pytest.mark.parametrize("source", ["100 credits is my limit", "A maximum spend of 100 credits", "A 100 credits ceiling", "My budget is around 100 credits"])
@pytest.mark.parametrize("price", [99, 100, 101])
@pytest.mark.parametrize("strict", [False, True])
def test_ordinary_contract_native_diagnostic_reaches_validated_partial_money_then_fresh_consent(candidate, monkeypatch, source, price, strict):
    world, client, events = money_case(candidate, monkeypatch, source=source, price=price, strict=strict)
    assert bool(world.purchases) is (price < 100 if strict else price <= 100)
    assert world.calls[0]["name"] == "AskShopper"
    assert "not permission to buy" in world.calls[0]["args"]["message"]
    contexts = [json.loads(payload["messages"][-1]["content"]) for payload in client.requests]
    assert sum(isinstance(ctx.get("validation_error"), dict) and ctx["validation_error"].get("reason") == "monetary_relation_verification" for ctx in contexts) == 1
    assert any(event.get("event") == "money_meaning_resolved" for event in events)
    if world.purchases:
        assert world.reply_count == 2
        assert "May I buy" in [c["args"]["message"] for c in world.calls if c["name"] == "AskShopper"][-1]


@pytest.mark.parametrize("repair", ["unchanged", "amount", "unit", "missing"])
def test_fixed_fake_complete_and_invalid_repair_records_make_no_environment_calls(candidate, monkeypatch, repair):
    world, _, _ = money_case(candidate, monkeypatch, repair=repair)
    assert not world.calls and not world.purchases


@pytest.mark.parametrize("response", ["Yes.", "At most 100 credits.", 'Replace "100 credits is my limit" with At most 101 credits.', 'Replace "100 credits is my limit" with At most 100 tokens.', 'Replace "100 credits is my limit" with At most 100 credits. Include a spare cable.'])
def test_diagnostic_money_recovery_cannot_invent_direction_amount_unit_or_own_new_duty(candidate, monkeypatch, response):
    world, _, _ = money_case(candidate, monkeypatch, response=response)
    assert bool(world.purchases) is (response == "At most 100 credits.")
    assert world.reply_count == (2 if response == "At most 100 credits." else 1)


@pytest.mark.parametrize("mode", ["uncovered", "approval_reserve"])
def test_nonmonetary_coverage_and_real_finishing_reserve_precede_money_question(candidate, monkeypatch, mode):
    world, _, _ = money_case(candidate, monkeypatch, limit=1 if mode == "approval_reserve" else 4, tail=" Include a spare cable." if mode == "uncovered" else "")
    assert not world.calls and not world.purchases


def dialogue_case(module, monkeypatch, *, kind="permission", text="Sure, you're good to go.", follow="Yes.", rich=False, questions=3, field="grade", ownership="actual"):
    rows = [product("a"), product("b", price=40)]
    for row, value in zip(rows, ["basic", "premium"] if kind == "explanation" else ["basic", "basic"]): row["attributes"][field] = value
    world = World(products=rows, approval=True)
    if kind == "explanation":
        world.query += " Ask about "+field+"."
    def shopper(message):
        if "Meaning check only:" in message: return follow
        if "Do you withdraw" in message: return follow
        if "observed property "+field in message: return text
        return text if kind == "permission" and world.reply_count == 0 else "Yes."
    world.shopper = shopper
    def mutate(contract):
        contract["rules"]["questions_limit"] = questions
        if kind == "explanation": contract["clarifications"] = [{"item": "1", "field": field, "hint_quote": field}]
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("reply") == text:
                question = context["question"]
                if kind == "explanation":
                    target = "new:1:"+field
                    value = {"answers": [], "changes": [{"action": "add", "target": target, "field": field, "op": "eq", "value": "premium", "unit": "", "hard": True, "quote": "Premium"}], "conditions": [], "conditions_accounted": True}
                    if rich:
                        value["source_clauses"] = [{"quote": "Premium", "kind": "change", "owner": {"question_id": question["id"], "role": "change", "target": target}}, {"quote": text.split(", ", 1)[1].rstrip("."), "kind": "neutral", "owner": {"question_id": question["id"], "role": "explanation", "target": target}}]
                        if ownership == "question": value["source_clauses"][1]["owner"]["question_id"] = "unasked:sibling"
                        if ownership == "target": value["source_clauses"][1]["owner"]["target"] = "new:1:unrequested"
                else:
                    value = {"answers": [{"id": question["id"], "answer": True, "quote": text}], "changes": [], "conditions": [], "conditions_accounted": True, "source_clauses": [{"quote": text.rstrip("."), "kind": "answer", "targets": [question["id"]]}]}
            return value
    client, events = run(module, monkeypatch, world, mutate, Proxy, limit=38)
    return world, client, events


@pytest.mark.parametrize("text", ["Sure, you're good to go.", "You are ready to proceed.", "Okay, you are welcome to go."])
@pytest.mark.parametrize("follow", ["Yes.", "No, that was a new request."])
def test_agent_addressed_permission_role_gets_registered_meaning_then_separate_fresh_purchase_consent(candidate, monkeypatch, text, follow):
    world, _, events = dialogue_case(candidate, monkeypatch, text=text, follow=follow)
    assert bool(world.purchases) is (follow == "Yes.")
    messages = [row["args"]["message"] for row in world.calls if row["name"] == "AskShopper"]
    assert any("Meaning check only:" in message and "not permission to buy" in message for message in messages)
    if world.purchases:
        assert world.reply_count == 3 and "May I buy" in messages[-1]


@pytest.mark.parametrize("tail", [" Include a spare cable.", " Delivery tomorrow is required.", " Two widgets, please.", " Keep it under 15 credits including fees."])
def test_permission_meaning_does_not_consume_independent_tail_under_positive_labels(candidate, monkeypatch, tail):
    world, _, _ = dialogue_case(candidate, monkeypatch, text="Sure, you're good to go."+tail, follow="No, keep that condition.", questions=4)
    assert not world.purchases


@pytest.mark.parametrize("rich", [False, True])
@pytest.mark.parametrize("field,context", [("grade", "as we work from home"), ("finish", "since I study at the office")])
def test_causal_explanation_preserves_committed_value_via_source_owner_or_bounded_meaning(candidate, monkeypatch, rich, field, context):
    world, _, _ = dialogue_case(candidate, monkeypatch, kind="explanation", text="Premium, "+context+".", rich=rich, field=field)
    assert chosen(world)["id"] == "b"
    assert world.reply_count == (2 if rich else 3)
    assert not any("Do you withdraw" in row["args"].get("message", "") for row in world.calls)


@pytest.mark.parametrize("tail", [" with a spare cable", " and include a cable", " and delivery tomorrow is required", " and keep the total below 15 credits", " if it includes a cable", " and two widgets, please"])
def test_rich_explanation_owner_does_not_consume_independent_causal_tail(candidate, monkeypatch, tail):
    world, _, _ = dialogue_case(candidate, monkeypatch, kind="explanation", text="Premium, as we work from home"+tail+".", rich=True, follow="No, keep that condition.", questions=4)
    assert not world.purchases


@pytest.mark.parametrize("rich", [False, True])
def test_unowned_context_requires_actual_positive_meaning_but_grounded_context_does_not_consume_vote(candidate, monkeypatch, rich):
    world, _, _ = dialogue_case(candidate, monkeypatch, kind="explanation", text="Premium, as we work from home.", rich=rich, follow="No, that was a new request.")
    assert bool(world.purchases) is rich


@pytest.mark.parametrize("ownership", ["question", "target"])
def test_rich_context_requires_actual_question_and_already_committed_target(candidate, monkeypatch, ownership):
    world, _, _ = dialogue_case(candidate, monkeypatch, kind="explanation", text="Premium, as we work from home.", rich=True, ownership=ownership, follow="No, keep that condition.", questions=4)
    assert not world.purchases


@pytest.mark.parametrize("follow", ["Yes, withdraw it — that was just context.", "Please withdraw that; it is only an explanation.", "No, keep that condition.", "Yes, withdraw it. Include a spare cable."])
def test_exact_registered_withdrawal_owns_only_its_act_and_explanatory_tail(candidate, monkeypatch, follow):
    # A deliberately opaque legacy rationale cannot be cleared as context
    # merely by a decoder label. Its actual withdrawal has separate authority.
    world, _, _ = dialogue_case(candidate, monkeypatch, kind="explanation", text="Premium, personal context.", follow=follow)
    assert bool(world.purchases) is (follow in {"Yes, withdraw it — that was just context.", "Please withdraw that; it is only an explanation."})
    if world.purchases:
        assert chosen(world)["id"] == "b" and world.reply_count == 3


def test_r10_positive_effect_is_native_against_exact_delivered_control(candidate, monkeypatch, tmp_path):
    control = load_control(candidate, tmp_path)
    before, _, _ = money_case(control, monkeypatch)
    after, _, _ = money_case(candidate, monkeypatch)
    assert not before.purchases and after.purchases


def test_fresh_rich_explanation_has_same_real_input_in_exact_delivered_control(candidate, monkeypatch, tmp_path):
    control = load_control(candidate, tmp_path)
    before, _, _ = dialogue_case(control, monkeypatch, kind="explanation", text="Premium, as we work from home.", rich=True)
    after, _, _ = dialogue_case(candidate, monkeypatch, kind="explanation", text="Premium, as we work from home.", rich=True)
    assert chosen(before)["id"] == chosen(after)["id"] == "b"
    assert before.reply_count == 3 and after.reply_count == 2

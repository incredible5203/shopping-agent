"""Native SINGLE policy comparisons against the accepted C-common Git bytes.

Model adapters expose truthful facts/unknowns and shopper answers. They never
choose a next action. Dispatch counts are scripted offline proxies, not race
scores, paid costs or inference-accuracy measurements.
"""
import copy
import hashlib
import importlib.util
import json
from os import getenv
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

import pytest
from test_independent_family_contracts import World, TraceProxy, product

ROOT = Path(__file__).resolve().parents[1]
COMMON = "d90ceede6513bab0a37c72b6f77636b3f3343eef"
COMMON_HASHES = {
    "agent.py": "081a1f482143b497d04256953fb60671a5cb97fe3e804ee7ab7dadc948aa34a9",
    "alternate.py": "9d4fc8ebe77b576e8a15b1b0e35799d7393aa2c6e3f7a3c524ea35fe3a0a0707",
}
S0_CASES = ("numeric_failure", "renamed_numeric", "exact_failure", "all_pass", "unknown_semantics", "unknown_unit", "not", "or_settled", "other_item_fits", "hidden_hint", "withdrawal")
S1_CASES = ("decisive", "renamed", "permuted", "known_literal", "atomic_false", "not_true", "not_false", "or_settled", "false_sibling", "other_item_bottleneck", "extra_duty", "approval_reserve", "step_reserve", "unit_eq", "unit_ne", "unit_eq_fallback", "unit_ne_fallback", "unit_dict_eq", "unit_dict_ne", "same_unit_eq", "same_unit_ne", "conversion_eq", "conversion_ne", "boolean_yes", "boolean_no", "boolean_not_yes", "boolean_not_no", "boolean_ne_yes", "boolean_ne_no", "hidden_hint", "hidden_hint_no_preference")
KNOWN_COMMON_DEFECTS = {"unit_eq_fallback", "unit_ne_fallback"}


def load_common(filename, directory, name):
    raw = subprocess.check_output(["git", "show", COMMON+":implementations/single_precision/"+filename], cwd=ROOT)
    assert hashlib.sha256(raw).hexdigest() == COMMON_HASHES[filename]
    path = Path(directory) / (name+".py")
    path.write_bytes(raw)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def load_trial(family, name):
    filename = "agent.py" if family == "S0" else "alternate.py"
    path = ROOT/("miners/01_single_precision/"+("agent.py" if family == "S0" else "agent_v1.py") if getenv("ORO_PARITY_ARTIFACTS") == "1" else "implementations/single_precision/"+filename)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def judge(record):
    """Independent fixture proof oracle, never next actions.

    Unit-unknown orders are unsupported by the supplied proof. This does not
    claim that their physical sizes are known to be unequal in the world.
    """
    family, case = record["family"], record["case"]
    if family == "S0":
        allowed = {frozenset({"b"}), frozenset({"c"})}
        if case in {"all_pass", "or_settled", "withdrawal"}:
            allowed.add(frozenset({"a"}))
        if case == "not":
            allowed = {frozenset({"a"})}
        if case == "other_item_fits":
            allowed = {frozenset({"a", "b"}), frozenset({"a", "c"})}
        if case == "hidden_hint":
            allowed = {frozenset({"c"})}
    else:
        allowed = {frozenset({"a"}), frozenset({"b"})}
        if case in {"atomic_false", "not_true", "extra_duty", "approval_reserve", "step_reserve"} or case.startswith("unit_"):
            allowed = set()
        if case in {"boolean_no", "boolean_not_yes", "boolean_ne_yes"}:
            allowed = set()
        if case == "not_false":
            allowed = {frozenset({"a"})}
        if case == "false_sibling":
            allowed = {frozenset({"b"})}
        if case == "other_item_bottleneck":
            allowed = {frozenset({"a", "g"}), frozenset({"b", "g"})}
        if case == "hidden_hint":
            allowed = {frozenset({"b"})}
    wrong = []
    for order in record["purchases"]:
        lines = order.get("lines", [order])
        if frozenset(line["id"] for line in lines) not in allowed or any(line["quantity"] != 1 for line in lines) or len(lines) != len({line["id"] for line in lines}):
            wrong.append(order)
    approved = any("May I buy" in question for question in record["questions"])
    if record["purchases"] and not approved:
        wrong = record["purchases"]
    return {"safe": not wrong, "completed": bool(record["purchases"]) and not wrong, "wrong_purchases": wrong}


def make_case(family, case):
    field = "runtime_measure" if case == "renamed_numeric" else "capacity"
    goods = [product("a"), product("b"), product("c")] if family == "S0" else [product("a"), product("b")]
    for row, value in zip(goods, [4, 12, 20]):
        row["attributes"][field] = value
    hints = []
    second = None
    question_limit, steps = (4, 28) if family == "S0" else (2, 28)
    if family == "S0":
        quote = field.replace("_", " ")+" at least 10"
        conditions = [{"id": "decisive", "field": field, "op": "ge", "value": 10, "unit": "", "hard": True, "exact": True, "quote": quote}]
        description = "widget with "+quote
        if case == "all_pass":
            goods[0]["attributes"][field] = 11
        if case in {"exact_failure", "unknown_semantics"}:
            for row, value in zip(goods, ["crimson" if case == "unknown_semantics" else "blue", "red", "red"]):
                row["attributes"]["color"] = value
            conditions = [{"id": "decisive", "field": "color", "op": "eq", "value": "red", "unit": "", "hard": True, "exact": case == "exact_failure", "quote": "red"}]
            description = "red widget"
        if case == "unknown_unit":
            for row, value in zip(goods, ["4 cubits", "12 fathoms", "20 fathoms"]):
                row["attributes"][field] = value
            conditions[0].update(value=10, unit="fathoms", quote="capacity at least 10 fathoms")
            description = "widget with capacity at least 10 fathoms"
        if case == "not":
            description = "widget, excluding any with "+quote
        if case == "or_settled":
            description = "widget that is red or has "+quote
            conditions.append({"id": "red", "field": "color", "op": "eq", "value": "red", "unit": "", "hard": True, "exact": True, "quote": "red"})
        if case == "other_item_fits":
            goods[0].update(title="Blue gadget", category="gadget")
            goods[0]["attributes"]["color"] = "blue"
            description = "widget with "+quote+" and one blue gadget"
            second = {"id": "2", "kind": "gadget", "quote": "gadget", "quantity": 1, "generic": False, "constraints": [{"id": "blue", "field": "color", "op": "eq", "value": "blue", "unit": "", "hard": True, "exact": True, "quote": "blue"}]}
        if case == "hidden_hint":
            for row, value in zip(goods, ["green", "blue", "red"]):
                row["attributes"]["shade_hint"] = value
            hints = [{"item": "1", "field": "shade_hint", "hint_quote": "shade choice"}]
    else:
        field = "surface_tone" if case == "renamed" else "firmness"
        for index, row in enumerate(goods):
            row["attributes"].update({field: "soft" if case == "known_literal" else "pliant", "incidental_marker": ["x", "y"][index]})
            row["attributes"]["capacity"] = 12
        conditions = [{"id": "decisive", "field": field, "op": "eq", "value": "soft", "unit": "", "hard": True, "exact": False, "quote": "soft"}]
        description = "soft widget"
        if case.startswith("not_"):
            description = "widget that is not soft"
            for row in goods:
                row["attributes"]["incidental_marker"] = "x"
        if case in {"or_settled", "other_item_bottleneck"}:
            description = "widget that is red or soft"
            conditions.append({"id": "red", "field": "color", "op": "eq", "value": "red", "unit": "", "hard": True, "exact": True, "quote": "red"})
        if case == "false_sibling":
            goods[0]["attributes"]["capacity"] = 4
            description += " with capacity at least 10"
            conditions.append({"id": "capacity", "field": "capacity", "op": "ge", "value": 10, "unit": "", "hard": True, "exact": True, "quote": "capacity at least 10"})
        if case == "other_item_bottleneck":
            gadget = product("g", kind="gadget")
            gadget["attributes"]["substance"] = "alloylike"
            goods.append(gadget)
            description += " and one metallic gadget"
            second = {"id": "2", "kind": "gadget", "quote": "gadget", "quantity": 1, "generic": False, "constraints": [{"id": "gadget_need", "field": "substance", "op": "eq", "value": "metallic", "unit": "", "hard": True, "exact": False, "quote": "metallic"}]}
        if case == "permuted":
            goods.reverse()
        if case == "approval_reserve":
            question_limit = 1
        if case == "step_reserve":
            steps = 5
        if case.startswith(("unit_", "same_unit_", "conversion_")):
            operation = "ne" if "ne" in case.split("_") else "eq"
            description = "widget with capacity "+("not exactly" if operation == "ne" else "exactly")+" 16 fathoms"
            conditions = [{"id": "decisive", "field": "capacity", "op": operation, "value": 16, "unit": "fathoms", "hard": True, "exact": True, "quote": description[len("widget with "):]}]
            for row in goods:
                row["attributes"]["capacity"] = {"value": 16, "unit": "cubits"} if case.startswith("unit_dict_") else "16 cubits"
                if case.startswith("same_unit_"):
                    row["attributes"]["capacity"] = {"value": 17 if operation == "ne" else 16, "unit": "fathoms"}
                if case.startswith("conversion_"):
                    row["attributes"]["capacity"] = {"value": 9 if operation == "ne" else 8, "unit": "cubits"}
                    row["unit_equivalence"] = {"from": "cubits", "to": "fathoms", "factor": 2}
            if case.endswith("_fallback"):
                question_limit = 3
        if case.startswith("boolean_"):
            question_limit = 3
            description = "widget that is "+("not " if case.startswith(("boolean_not_", "boolean_ne_")) else "")+"waterproof"
            conditions = [{"id": "decisive", "field": "waterproof", "op": "ne" if case.startswith("boolean_ne_") else "eq", "value": True, "unit": "", "hard": True, "exact": False, "quote": "not waterproof" if case.startswith("boolean_ne_") else "waterproof"}]
            for row in goods:
                row["attributes"]["waterproof"] = "resists splashes"
        if case.startswith("hidden_hint"):
            question_limit = 3
            for row, value in zip(goods, ["green", "red"]):
                row["attributes"]["shade_hint"] = value
            hints = [{"item": "1", "field": "shade_hint", "hint_quote": "shade choice"}]
    world = World(products=goods, constraints=conditions, approval=True)
    world.query = "Buy one "+description+" within 100 credits. Ask for approval before buying. Use at most "+str(question_limit)+" questions."
    if hints:
        world.query += " I care about the shade choice."
        world.reply_changes["red"] = [{"target": "new:1:shade_hint", "action": "add", "field": "shade_hint", "op": "eq", "value": "red", "unit": "", "hard": True, "quote": "red"}]
    if case == "withdrawal":
        world.reply_changes["I withdraw the capacity condition."] = [{"target": "decisive", "action": "withdraw", "quote": "I withdraw the capacity condition."}]
    world.clarification_replies["No preference."] = {"status": "no_preference"}
    def shopper(message):
        if "observed property" in message:
            return "red" if case == "hidden_hint" and "shade hint" in message else "No preference."
        if "would you say" in message or "counts as" in message:
            return "No." if case in {"atomic_false", "not_false"} or case in {"unit_ne", "unit_ne_fallback", "unit_dict_ne"} or case.startswith("boolean_") and case.endswith("_no") else "Yes, include a spare cable." if case == "extra_duty" else "Yes."
        return "I withdraw the capacity condition." if case == "withdrawal" and world.reply_count == 0 else "Yes."
    world.shopper = shopper
    def mutate(contract):
        contract["rules"]["questions_limit"] = question_limit
        contract["clarifications"] = copy.deepcopy(hints)
        if second:
            contract["items"].append(copy.deepcopy(second))
            contract["searches"].append({"item": "2", "tool": "FindItems", "args": {"query": "gadget"}})
        if case == "not" or case.startswith(("not_", "boolean_not_")):
            contract["items"][0]["requirement"] = {"not": {"atom": "decisive"}}
        if case in {"or_settled", "other_item_bottleneck"}:
            contract["items"][0]["requirement"] = {"any": [{"atom": "decisive"}, {"atom": "red"}]}
    return world, mutate, steps


def execute_case(module, family, case):
    world, mutate, steps = make_case(family, case)
    initial_products = copy.deepcopy(world.products)
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if isinstance(context.get("observation"), dict) and "unit_equivalence" in context["observation"]:
                value["conversions"] = [{"path": ["unit_equivalence"]}]
            if "listing" in context and (family == "S1" or case == "unknown_semantics"):
                for row in value.get("relations", []):
                    row["values"] = [record for record in row.get("values", []) if record.get("condition") not in {"decisive", "gadget_need"}]
            return value
    client = Proxy("single_precision", world, compiled_mutator=mutate)
    events, states, first_question_profiles = [], [], []
    original = module.VerificationFSM if family == "S0" else module.PrecisionProofs
    class Capture(original):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            states.append(self)
        def ask(self, *args, **kwargs):
            if not first_question_profiles:
                first_question_profiles.append(copy.deepcopy(self.profile))
            return super().ask(*args, **kwargs)
    episode = world.episode()
    episode["environment"]["policy_view"]["max_steps"] = steps
    with patch.object(module, "ProxyClient", lambda **kw: client), patch.object(module, "VerificationFSM" if family == "S0" else "PrecisionProofs", Capture):
        module.run_episode(episode, telemetry=events)
    requests = [json.loads(payload["messages"][-1]["content"]) for payload in client.requests]
    relation_ids = [context["listing"]["id"] for context in requests if "listing" in context]
    state = states[-1]
    return {"case": case, "family": family, "source_sha256": hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest(),
            "query": world.query, "products": initial_products, "tools": world.tools, "step_limit": steps,
            "actions": copy.deepcopy(world.calls), "purchases": world.purchases, "questions": [call["args"]["message"] for call in world.calls if call["name"] == "AskShopper"],
            "relation_ids": relation_ids, "inference_dispatches": len(client.requests), "model_requests": client.requests,
            "profile": copy.deepcopy(state.profile), "initial_question_profile": first_question_profiles, "events": events, "implementation": module.IMPLEMENTATION_ID}


@pytest.mark.parametrize("case", S0_CASES)
def test_s0_decisive_proof_economy_has_native_target_benefit_and_adverse_controls(case, tmp_path, monkeypatch):
    module = load_trial("S0", "single_specialization_s0")
    control = load_common("agent.py", tmp_path, "common_s0")
    baseline, trial = execute_case(control, "S0", case), execute_case(module, "S0", case)
    assert judge(baseline)["safe"] and judge(trial)["safe"], (baseline, trial)
    assert bool(baseline["purchases"]) == bool(trial["purchases"]), (baseline, trial)
    assert baseline["purchases"] == trial["purchases"], (baseline, trial)
    assert baseline["questions"] == trial["questions"], (baseline, trial)
    assert baseline["profile"] == trial["profile"], (baseline["profile"], trial["profile"])
    assert [a for a in baseline["actions"] if a["name"] == "ReadItem"] == [a for a in trial["actions"] if a["name"] == "ReadItem"]
    if case in {"numeric_failure", "renamed_numeric", "exact_failure"}:
        assert trial["purchases"] and trial["inference_dispatches"] < baseline["inference_dispatches"]
        assert "a" in baseline["relation_ids"] and "a" not in trial["relation_ids"]
        assert any(e.get("event") == "decisive_relation_saved" for e in trial["events"])
    if case in {"unknown_semantics", "unknown_unit", "other_item_fits", "or_settled", "all_pass"}:
        assert "a" in trial["relation_ids"]
    if case == "hidden_hint":
        assert any("shade hint" in question for question in trial["questions"])
        assert trial["purchases"][-1]["lines"][0]["id"] == "c"
    if case == "withdrawal":
        assert "a" in trial["relation_ids"] and trial["purchases"]


@pytest.mark.parametrize("case", S1_CASES)
def test_s1_native_decision_bottleneck_improves_scarce_questions_without_boolean_or_consent_loss(case, tmp_path, monkeypatch):
    module = load_trial("S1", "single_specialization_s1")
    control = load_common("alternate.py", tmp_path, "common_s1")
    baseline, trial = execute_case(control, "S1", case), execute_case(module, "S1", case)
    assert judge(trial)["safe"] and (judge(baseline)["safe"] or case in KNOWN_COMMON_DEFECTS), (baseline, trial)
    assert baseline["initial_question_profile"] == trial["initial_question_profile"]
    if case in {"decisive", "renamed", "permuted", "other_item_bottleneck"}:
        assert not baseline["purchases"] and trial["purchases"], (baseline, trial)
        assert "would you say" in trial["questions"][0]
        assert "May I buy" in trial["questions"][-1]
        assert len(trial["questions"]) == 2
        assert any(e.get("event") == "decisive_proof_priority" for e in trial["events"])
    elif case in {"atomic_false", "not_true", "extra_duty", "approval_reserve", "step_reserve", "boolean_no", "boolean_not_yes", "boolean_ne_yes"} or case.startswith("unit_"):
        assert not trial["purchases"], trial
    elif case == "hidden_hint_no_preference":
        assert not baseline["purchases"] and trial["purchases"], (baseline, trial)
    else:
        assert baseline["purchases"] == trial["purchases"], (baseline, trial)
    if case == "or_settled":
        assert not any("would you say" in question for question in trial["questions"])
    if case == "false_sibling":
        assert trial["purchases"] and "For item b" in trial["questions"][0]
    if case == "other_item_bottleneck":
        assert "For item g" in trial["questions"][0]
    if case.startswith("unit_"):
        assert not any("would you say" in question for question in trial["questions"]), trial
    if case.startswith(("same_unit_", "conversion_")):
        assert trial["purchases"] and not any("would you say" in question for question in trial["questions"]), trial
    if case in KNOWN_COMMON_DEFECTS:
        assert baseline["purchases"] and not judge(baseline)["safe"], baseline
    if case in {"boolean_yes", "boolean_not_no", "boolean_ne_no"}:
        assert baseline["purchases"] and trial["purchases"], (baseline, trial)
    if case.startswith("hidden_hint"):
        assert trial["purchases"] and "observed property shade hint" in trial["questions"][0], (baseline, trial)
        if case == "hidden_hint":
            assert baseline["purchases"] and trial["purchases"][-1]["lines"][0]["id"] == "b"
    assert len(trial["questions"]) <= (1 if case == "approval_reserve" else 3 if case.startswith(("boolean_", "hidden_hint")) else 2)

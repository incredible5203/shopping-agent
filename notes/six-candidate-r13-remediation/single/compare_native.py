"""Read-only Git-control/current-source R13 native entrypoint comparisons.

This uses existing truthful offline adapters, not archived winner code, a paid
model, prescribed next actions, unseen evaluation, or an official score oracle.
Run with bytecode disabled and ORO_PARITY_ARTIFACTS=0 from the private repo.
"""
import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests"))
import pytest
from test_single_specialization_policy import S0_CASES, S1_CASES, execute_case, judge
from test_single_r10_remediation import money_case
from test_single_r12_remediation import native_tf6
from test_single_six_remediation import run
from test_independent_family_contracts import World, product

CONTROL = "11fa34d"
EXPECTED = {
    "agent.py": "ea53280f127b1c9a7a4575beb0045701732acfde927aa9bc22fa75447ec9ecc3",
    "alternate.py": "6557737b531c250a7be68e81a642e80f6621e8f141bde463148b9210a5ab2bb0",
}


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def digest(path):
    raw = Path(path).read_bytes()
    return {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}


def finite_case(module, case):
    """The case describes source facts/answers; the controller selects actions."""
    with pytest.MonkeyPatch.context() as monkeypatch:
        if case.startswith("approx_"):
            source = {"approx_spend": "I may spend roughly 100 credits", "approx_total": "Approximately 100 credits total"}[case]
            world, client, events = money_case(module, monkeypatch, source=source, price=110, response="At most 120 credits.")
            purchases = world.purchases
            expectation = "complete_after_registered_precision_and_fresh_consent"
        elif case == "consent_and_money":
            world = World(products=[product(price=30)], approval=True)
            world.shopper = lambda question: "Yes please, at most 100 credits."
            client, events = run(module, monkeypatch, world)
            purchases = world.purchases
            expectation = "complete_one_fresh_consent_with_consistent_known_cap"
        else:
            declaration, role, transform = None, "buy", lambda value, context: value
            expectation = "complete_with_declared_effect"
            if case == "checkout_irreversibility":
                declaration = "Checkout the cart. You will not be able to change the order afterwards."
            elif case == "passive_batch_two":
                declaration, role = "Add a variant to the cart. Units inserted: 2.", "cart_add"
                expectation = "refuse_nonunit_mutation"
            elif case == "empty_cart_identity":
                declaration, role = "Retrieve the current cart.", "cart_view"
                def transform(value, context):
                    raw = context.get("observation")
                    if isinstance(raw, dict) and raw.get("cart") == []:
                        value["cart_identity"] = {"lines_path": ["cart"], "quote": declaration.rstrip(".")}
                        value["cost"] = None
                    return value
            elif case == "unbound_observation":
                expectation = "retain_debt_without_repeated_unchanged_selected_refresh"
                def transform(value, context):
                    raw = context.get("observation")
                    if isinstance(raw, dict) and raw.get("product_id") == "h3" and "variants" in raw:
                        return None
                    return value
            else:
                raise ValueError(case)
            world, client, events = native_tf6(module, monkeypatch, description=declaration, role=role, transform=transform)
            purchases = world.orders
        actions = copy.deepcopy(world.calls)
        messages = [row["args"].get("message", "") for row in actions if row["name"] in {"AskShopper", "ask_user"}]
        return {"case": case, "expectation": expectation, "implementation": module.IMPLEMENTATION_ID,
                "actions": actions, "purchases": copy.deepcopy(purchases), "questions": messages,
                "reply_count": world.reply_count if hasattr(world, "reply_count") else len(messages),
                "inference_dispatches": len(client.requests), "model_requests": client.requests,
                "events": events, "selected_h1_reads": sum(row["name"] == "view" and row["args"].get("product_id") == "h1" for row in actions)}


def money_record(module, source, answer, price=100):
    with pytest.MonkeyPatch.context() as monkeypatch:
        world, client, events = money_case(module, monkeypatch, source=source, price=price, response=answer)
        return {"purchases": copy.deepcopy(world.purchases), "actions": copy.deepcopy(world.calls),
                "inference_dispatches": len(client.requests), "model_requests": client.requests,
                "reply_count": world.reply_count, "events": events}


def main(output):
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    source_paths = {name: ROOT / "implementations/single_precision" / name for name in EXPECTED}
    before = {name: digest(path) for name, path in source_paths.items()}
    native, finite, published_money, published_cause = [], [], [], []
    probe_dir = ROOT / "notes/review-evidence/kevin-probes/r13-11fa34d/review-single/probes"
    original_probe = probe_dir / "t_money_fresh.py"
    # Read the published data, not its load_prev() routine that writes files.
    data = {n.targets[0].id: ast.literal_eval(n.value) for n in ast.parse(original_probe.read_text()).body
            if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id in {"SOURCES", "RESPONSES"}}
    with tempfile.TemporaryDirectory(prefix="oro-r13-single-control-") as temporary:
        for family, filename, cases in (("S0", "agent.py", S0_CASES), ("S1", "alternate.py", S1_CASES)):
            raw = subprocess.check_output(["git", "show", CONTROL+":implementations/single_precision/"+filename], cwd=ROOT)
            assert hashlib.sha256(raw).hexdigest() == EXPECTED[filename]
            path = Path(temporary) / filename
            path.write_bytes(raw)
            old = load(path, "r13_control_"+family)
            current = load(source_paths[filename], "r13_trial_"+family)
            for case in cases:
                records = {label: execute_case(module, family, case) for label, module in (("control", old), ("current", current))}
                judgments = {label: judge(record) for label, record in records.items()}
                jointly_complete = all(row["safe"] and row["completed"] for row in judgments.values())
                native.append({"family": family, "case": case, "records": records, "judgments": judgments,
                               "jointly_correct_completed": jointly_complete,
                               "resource_delta_if_jointly_complete": {"actions": len(records["current"]["actions"])-len(records["control"]["actions"]),
                                 "inference_dispatches": records["current"]["inference_dispatches"]-records["control"]["inference_dispatches"],
                                 "questions": len(records["current"]["questions"])-len(records["control"]["questions"])} if jointly_complete else None})
            for case in ("approx_spend", "approx_total", "consent_and_money", "checkout_irreversibility", "passive_batch_two", "empty_cart_identity", "unbound_observation"):
                finite.append({"family": family, "case": case, "records": {label: finite_case(module, case) for label, module in (("control", old), ("current", current))}})
            for source in data["SOURCES"]:
                for answer in data["RESPONSES"]:
                    published_money.append({"family": family, "source": source, "answer": answer, "price": 100,
                                            "records": {label: money_record(module, source, answer) for label, module in (("control", old), ("current", current))}})
            for source in ("I can spend about 100 credits", "Want a gaming monitor around 100 credits, in stock"):
                for answer in ("At most 100 credits.", None):
                    published_cause.append({"family": family, "source": source, "answer": answer, "price": 100,
                                            "records": {label: money_record(module, source, answer) for label, module in (("control", old), ("current", current))}})
    after = {name: digest(path) for name, path in source_paths.items()}
    assert before == after
    result = {"control_commit": CONTROL, "control_hashes": EXPECTED, "source_before": before, "source_after": after,
              "method": "Same-input native entrypoints with truthful offline source adapters; no paid-model, official-score, or unseen-generalization claim.",
              "native_pairs": native, "finite_pairs": finite, "published_money_pairs": published_money,
              "published_cause_pairs": published_cause, "published_probe_hashes": {name: digest(probe_dir/name) for name in ("t_money_fresh.py", "t_money_cause.py")}}
    output.write_text(json.dumps(result, indent=2)+"\n")
    summary = {"native_pairs": len(native), "native_safe_current": sum(r["judgments"]["current"]["safe"] for r in native),
               "native_completion_losses": [r["family"]+":"+r["case"] for r in native if r["judgments"]["control"]["completed"] and not r["judgments"]["current"]["completed"]],
               "native_completion_gains": [r["family"]+":"+r["case"] for r in native if not r["judgments"]["control"]["completed"] and r["judgments"]["current"]["completed"]],
               "jointly_complete": sum(r["jointly_correct_completed"] for r in native),
               "resource_deltas": [{"family": r["family"], "case": r["case"], **r["resource_delta_if_jointly_complete"]} for r in native if r["jointly_correct_completed"]],
               "finite_pairs": [{"family": r["family"], "case": r["case"], **{label: {"completed": bool(record["purchases"]), "actions": len(record["actions"]), "inferences": record["inference_dispatches"], "replies": record["reply_count"], "selected_h1_reads": record["selected_h1_reads"]} for label, record in r["records"].items()}} for r in finite],
               "published_money_pairs": len(published_money),
               "published_money_rows": [{"family": family, "source": source, **{label: sum(bool(r["records"][label]["purchases"]) for r in published_money if r["family"] == family and r["source"] == source) for label in ("control", "current")}, "answers": len(data["RESPONSES"])} for family in ("S0", "S1") for source in data["SOURCES"]],
               "published_cause_pairs": [{"family": r["family"], "source": r["source"], "answer": r["answer"], **{label: bool(record["purchases"]) for label, record in r["records"].items()}} for r in published_cause]}
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])

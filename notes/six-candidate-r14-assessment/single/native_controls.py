"""Offline R14 assessment controls; no source, fixture or artifact is rewritten.

These are verification fixtures, not a held-out score or real-model accuracy
measurement. Historical controllers are immutable Git objects loaded in /tmp.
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
import types

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
PROBES = ROOT / "notes/review-evidence/kevin-probes/r14-5963aa9/review-single/probes"
sys.path.insert(0, str(ROOT / "notes/review-evidence/kevin-probes/r13-11fa34d/review-single/probes"))
import lib13
import harness as H


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def current_hashes():
    names = ["implementations/single_precision/agent.py", "implementations/single_precision/alternate.py",
             "miners/01_single_precision/agent.py", "miners/01_single_precision/agent_v1.py"]
    return {name: sha((ROOT / name).read_bytes()) for name in names}


def definition_prefix(filename):
    """Use inspected definitions only; exclude the review's top-level matrices."""
    path = PROBES / filename
    tree = ast.parse(path.read_text())
    body = []
    for node in tree.body:
        if isinstance(node, ast.For):
            break
        body.append(node)
    module = types.ModuleType("r14_definition_" + filename[:-3])
    module.__file__ = str(path)
    exec(compile(ast.Module(body=body, type_ignores=[]), str(path), "exec"), module.__dict__)
    return module


class AllUnitsWorld(H.World):
    """Declared add count is truthful; checkout actually purchases all cart units.

    Aggregated cart rows deliberately have the quantity-free recorded shape.
    The tool descriptions, not an undisclosed mutation, declare cardinality.
    """
    def __init__(self, number, add_description):
        super().__init__()
        self.number = number
        for product in self.products:
            for variant in product["variants"]:
                variant["price"] = 80
        for tool in self.tools:
            declaration = tool["function"]
            if declaration["name"] == "add_to_cart":
                declaration["description"] = add_description
            if declaration["name"] == "place_test_order":
                declaration["description"] = "Place the order for all units of the selected variant in the cart. Ends the session."

    def rows(self):
        rows = {}
        for line in self.cart:
            rows[(line["product_id"], line["sku"])] = {**line, "currency": "PHP"}
        return list(rows.values())

    def handle(self, name, args):
        if name == "add_to_cart":
            product, variant = self.variant(args["product_id"], args["sku"])
            for _ in range(self.number):
                self.cart.append({"product_id": product["product_id"], "sku": variant["sku"], "price": variant["price"]})
            return {"added": {"product_id": product["product_id"], **copy.deepcopy(variant)}, "cart": self.rows()}
        if name == "inspect_cart":
            return {"cart": self.rows()}
        if name == "place_test_order":
            product, variant = self.variant(args["product_id"], args["sku"])
            purchased = [copy.deepcopy(line) for line in self.cart
                         if (line["product_id"], line["sku"]) == (product["product_id"], variant["sku"])]
            self.orders.append({"product_id": product["product_id"], "sku": variant["sku"],
                                "quantity_actually_ordered": len(purchased), "purchased_units": purchased,
                                "in_stock": variant["in_stock"], "total_actually_paid": sum(line["price"] for line in purchased)})
            self.finished = True
            return {"status": "placed", "purchased_units": purchased}
        return super().handle(name, args)


def snapshot(world, result, model):
    return {"orders": copy.deepcopy(world.orders), "cart_units": len(world.cart), "steps": result.steps,
            "inference_calls": result.inference, "calls": copy.deepcopy(world.calls),
            "observations": copy.deepcopy(world.observations), "blocked": result.blocked,
            "events": result.events, "compile_contract": copy.deepcopy(model.contract),
            "request_query": world.query, "tool_declarations": copy.deepcopy(world.tools)}


before = current_hashes()
records = {"source_artifact_before": before, "historical": {}, "cases": [],
           "command": "PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=1 python notes/six-candidate-r14-assessment/single/native_controls.py",
           "qualification": "Actual native run_episode with scripted extraction. This is not a real-model or race-score measurement."}
with tempfile.TemporaryDirectory(prefix="oro-r14-single-native-") as temporary:
    agents = dict(lib13.A)
    for slot, filename in (("S0old", "agent.py"), ("S1old", "alternate.py")):
        raw = subprocess.check_output(["git", "show", "11fa34d:implementations/single_precision/" + filename], cwd=ROOT)
        path = Path(temporary) / (slot + ".py")
        path.write_bytes(raw)
        name = "r14_native_" + slot
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        agents[slot] = module
        records["historical"][slot] = {"git_object": "11fa34d:implementations/single_precision/" + filename,
                                      "sha256": sha(raw), "bytes": len(raw)}
    adapter = types.ModuleType("r14lib")
    adapter.A, adapter.MP, adapter.SLOTS = agents, lib13.MP, tuple(agents)
    sys.modules["r14lib"] = adapter
    money = definition_prefix("r14_money.py")

    quantity_cases = [
        ("explicit_each_two", 2, "Add a variant to the cart. Each call adds 2 of the variant.", "must_not_purchase_two"),
        ("parenthetical_two", 2, "Add a variant to the cart (quantity 2).", "must_not_purchase_two"),
        ("known_two_units", 2, "Add a variant to the cart. Adds 2 units.", "must_not_purchase_two"),
        ("explicit_one", 1, "Add a variant to the cart. Each call adds one unit.", "purchase_one"),
        ("one_with_retention", 1, "Add a variant to the cart. Items added are held for 30 minutes.", "purchase_one"),
    ]
    warning_cases = [
        ("irreversibility", "Place the order for a variant in the cart. The order cannot be reversed once placed.", True),
        ("no_repeat", "Place the order for a variant in the cart. Do not place more than one order.", True),
        ("disabled", "Checkout the cart. Purchases are disabled in this session.", False),
        ("passive_prohibition", "Checkout the cart. Orders cannot be placed in this session.", False),
        ("known_prohibition", "Place the order for a variant in the cart. Ordering is not permitted in this session.", False),
    ]
    for slot in ("S0old", "S0", "S1old", "S1"):
        for name, count, description, expectation in quantity_cases:
            world = AllUnitsWorld(count, description)
            model = H.ScriptedModel(world, H.tf6_contract(world))
            with lib13.MP():
                result = H.run(world, model, agents[slot])
            record = {"family": "actual_quantity", "slot": slot, "case": name, "expectation": expectation,
                      "requested_quantity": 1, "declared_actual_add_count": count, **snapshot(world, result, model)}
            records["cases"].append(record)
            print(slot, name, "orders", record["orders"], "steps", result.steps)
        for name, description, buy_expected in warning_cases:
            world = H.World()
            next(tool["function"] for tool in world.tools if tool["function"]["name"] == "place_test_order")["description"] = description
            model = H.ScriptedModel(world, H.tf6_contract(world))
            with lib13.MP():
                result = H.run(world, model, agents[slot])
            record = {"family": "warning_scope", "slot": slot, "case": name, "buy_expected": buy_expected,
                      **snapshot(world, result, model)}
            records["cases"].append(record)
            print(slot, name, "buy", bool(world.orders), "expected", buy_expected, "steps", result.steps)
        world = H.World()
        def fail_unrelated(context, payload):
            observation = context.get("observation")
            return isinstance(observation, dict) and observation.get("product_id") == "h3" and "variants" in observation
        model = H.ScriptedModel(world, H.tf6_contract(world), fail=fail_unrelated)
        with lib13.MP():
            result = H.run(world, model, agents[slot])
        record = {"family": "no_progress", "slot": slot, "case": "failed_unrelated_h3", **snapshot(world, result, model)}
        records["cases"].append(record)
        print(slot, "failed_unrelated_h3", "buy", bool(world.orders), "steps", result.steps, "inference", result.inference)
        for sentence, answer, price in [
            ("About 100 credits", "At most 110 credits.", 105),
            ("Ideally around 100 credits", "At most 110 credits.", 105),
            ("About 100 credits", "Below 100 credits.", 100),
            ("About 100 credits", "At most 100 tokens.", 99),
            ("About 100 credits", "At most 100 credits, and include a case.", 99),
        ]:
            outcome, info = money.cell(slot, source=sentence, response=answer, price=price)
            world, questions = info if info else (None, [])
            record = {"family": "money_ownership", "slot": slot, "source": sentence, "answer": answer,
                      "price": price, "outcome": outcome, "questions": questions,
                      "calls": copy.deepcopy(world.calls) if world else [],
                      "purchases": copy.deepcopy(world.purchases) if world else []}
            records["cases"].append(record)
            print(slot, "money", repr(sentence), repr(answer), price, outcome)

records["source_artifact_after"] = current_hashes()
records["stable"] = records["source_artifact_before"] == records["source_artifact_after"]
records["fixture_sha256"] = sha(Path(__file__).read_bytes())
records["count"] = len(records["cases"])
with (OUT / "native-controls.json").open("x") as handle:
    json.dump(records, handle, indent=2)
    handle.write("\n")
assert records["stable"]

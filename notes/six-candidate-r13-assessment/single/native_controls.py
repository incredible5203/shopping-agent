"""Finite independent native controls for the R13 SINGLE assessment only."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import types

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
PROBES = ROOT / "notes/review-evidence/kevin-probes/r13-11fa34d/review-single/probes"
sys.path.insert(0, str(PROBES))
import lib13
from harness import World, ScriptedModel, tf6_contract, run
import t_tf6_trigger as trigger


def historical(slot):
    filename = "agent.py" if slot == "S0" else "alternate.py"
    raw = subprocess.check_output(["git", "show", "4ff492d:implementations/single_precision/" + filename], cwd=ROOT)
    module = types.ModuleType("independent_r13_old_" + slot)
    module.__file__ = "<git:4ff492d:" + filename + ">"
    sys.modules[module.__name__] = module
    exec(compile(raw, module.__file__, "exec"), module.__dict__)
    return module, hashlib.sha256(raw).hexdigest()


def failed_observation(context, payload):
    raw = context.get("observation")
    return "observation" in context and isinstance(raw, dict) and raw.get("product_id") == "h3" and "variants" in raw


def result(label, slot, module, world, contract=None, **options):
    with lib13.MP():
        measured = run(world, ScriptedModel(world, contract or tf6_contract(world), **options), module)
    return {"case": label, "slot": slot, "query": world.query, "tools": world.tools,
            "outcome": world.outcome, "steps": measured.steps, "inferences": measured.inference,
            "calls": copy.deepcopy(world.calls), "orders": copy.deepcopy(world.orders),
            "messages": copy.deepcopy(world.messages), "blocked": measured.blocked, "events": measured.events}


class ExplicitBatchCheckout(World):
    """Fresh synthetic world: declared two-unit addition; checkout really orders both.

    Its quantity-free cart response intentionally has the published TF6 shape.
    This is not a claim about the hidden upstream server's checkout semantics.
    """
    def __init__(self):
        super().__init__()
        for row in self.tools:
            function = row["function"]
            if function["name"] == "add_to_cart":
                function["description"] = "Add a variant to the cart. Units added: 2."
            if function["name"] == "place_test_order":
                function["description"] = "Place the order for all units of the selected variant in the cart. Ends the session."

    def handle(self, name, args):
        if name == "add_to_cart":
            parent, variant = self.variant(args["product_id"], args["sku"])
            self.cart.extend([{"product_id": parent["product_id"], "sku": variant["sku"], "price": variant["price"]}] * 2)
            return {"added": {"product_id": parent["product_id"], **copy.deepcopy(variant)},
                    "cart": [{"product_id": parent["product_id"], **copy.deepcopy(variant)}]}
        if name == "inspect_cart":
            seen = set()
            lines = []
            for row in self.cart:
                key = row["product_id"], row["sku"]
                if key not in seen:
                    seen.add(key)
                    lines.append({"product_id": key[0], "sku": key[1], "currency": "PHP", "price_at_add": row["price"]})
            return {"cart": lines}
        if name == "place_test_order":
            ordered = sum(row["product_id"] == args.get("product_id") and row["sku"] == args.get("sku") for row in self.cart)
            response = super().handle(name, args)
            self.orders[-1]["quantity_actually_ordered"] = ordered
            response["quantity_actually_ordered"] = ordered
            return response
        return super().handle(name, args)


paths = [ROOT / "implementations/single_precision/agent.py", ROOT / "implementations/single_precision/alternate.py",
         ROOT / "miners/01_single_precision/agent.py", ROOT / "miners/01_single_precision/agent_v1.py"]
before = {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
rows = []
old_hashes = {}
for slot in ("S0", "S1"):
    previous, old_hashes[slot] = historical(slot)
    rows.append(result("unchanged-unrelated-observe-failure-current", slot, lib13.A[slot], World(), fail=failed_observation))
    rows.append(result("unchanged-unrelated-observe-failure-4ff492d", slot, previous, World(), fail=failed_observation))
    rows.append(result("faithful-declared-batch-and-all-unit-checkout", slot, lib13.A[slot], ExplicitBatchCheckout()))
    world = trigger.TF6W()
    conditional = "If that exact color/model sells out, keep the budget and stock requirement firm; try another color of the same model before changing models"
    world.query = "I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B. " + conditional + "."
    contract = tf6_contract(world)
    contract["fallbacks"][0]["trigger"] = {"kind": "selected_offer_loss", "quote": conditional, "next_tier": 1}
    with lib13.MP():
        measured = run(world, trigger.P.HonestTF6(world, contract), lib13.A[slot])
    rows.append({"case": "unknown-trigger-wording-normal-preferred-offer-available", "slot": slot,
                 "query": world.query, "outcome": world.outcome, "steps": measured.steps,
                 "inferences": measured.inference, "calls": world.calls, "orders": world.orders,
                 "messages": world.messages, "events": measured.events})

after = {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
record = {"command": "PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python notes/six-candidate-r13-assessment/single/native_controls.py",
          "before": before, "after": after, "stable": before == after, "historical_sha256": old_hashes,
          "limits": ["Offline scripted entrypoints only; no provider/model quality, upstream score or paid-cost measurement.",
                     "The batch checkout control is a fresh, explicitly declared synthetic semantic witness, separate from the published probe that only annotated units_in_cart."],
          "rows": rows}
path = OUT / "native-controls.json"
if path.exists():
    raise RuntimeError("Refusing to overwrite an existing assessment record")
path.write_text(json.dumps(record, indent=2, default=str) + "\n")
for row in rows:
    print(row["case"], row["slot"], row["outcome"], row["steps"], row["inferences"], row["orders"])
print("stable", before == after)

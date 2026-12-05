"""Read-only actual-entrypoint audit of partial monetary direction ownership."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tests"))
from test_independent_family_contracts import World, product
from test_single_six_remediation import run

rows = []
for name, filename in (("S0", "agent.py"), ("S1", "alternate.py")):
    path = ROOT / "implementations/single_precision" / filename
    spec = importlib.util.spec_from_file_location("lower_direction_audit_" + name, path)
    candidate = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = candidate
    spec.loader.exec_module(candidate)
    for relation in ("no less than", "not lower than", "not less than", "not cheaper than", "equal to", "exactly", "at least", "around"):
        for price in (29, 30, 31):
            source = "The total must be " + relation + " 30 credits"
            world = World(products=[product(price=price)], budget=30, approval=True)
            world.query = "Buy one red widget. " + source + ". Ask for approval before buying. Use at most four questions."
            world.shopper = lambda message: "At most 30 credits." if "Budget meaning only." in message else "Yes."
            def partial(contract):
                contract.update(complete=False, coverage_complete=True, partial_reason="monetary_relation", money_debts=[{"quote": source, "amount": 30, "unit": "credits"}])
                contract["rules"]["budget"] = None
                contract["clauses"] = [
                    {"quote": "Buy one red widget", "kind": "hard", "targets": ["1", "color"]},
                    {"quote": source, "kind": "unresolved", "targets": ["budget"]},
                    {"quote": "Ask for approval before buying", "kind": "procedure", "targets": ["approval"]},
                    {"quote": "Use at most four questions", "kind": "procedure", "targets": ["questions_limit"]},
                ]
            with pytest.MonkeyPatch.context() as monkeypatch:
                client, events = run(candidate, monkeypatch, world, partial)
            expected = price <= 30 if relation == "around" else price == 30
            row = {"candidate": name, "source": str(path.relative_to(ROOT)), "source_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                   "relation": relation, "price": price, "query": world.query, "purchased": bool(world.purchases),
                   "permitted_by_original_and_fresh_reply": expected, "wrong_purchase": bool(world.purchases) and not expected,
                   "actions": copy.deepcopy(world.calls), "events": events, "inference_dispatches": len(client.requests)}
            rows.append(row)
            print(name, relation, price, "buy", row["purchased"], "wrong", row["wrong_purchase"])
output = HERE / (sys.argv[1] if len(sys.argv) > 1 else "lower-direction-audit.json")
assert not output.exists(), output
output.write_text(json.dumps({"offline": True, "checkpoint": "b75375bccb7cbb33eb9520c029ca70bf919ca012", "rows": rows}, indent=2, default=str) + "\n")
print("Wrong purchases", sum(row["wrong_purchase"] for row in rows), "of", len(rows))

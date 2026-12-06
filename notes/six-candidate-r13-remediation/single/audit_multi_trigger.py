"""Coordinator-requested read-only MULTI conditional-source audit.

Frozen text controls are the exact still-unsafe development bytes saved before
the owning worker's source-role correction. Reviewed controls come from Git.
No implementation source, original fixture, or published probe is overwritten.
"""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tests"))
from test_multi_r4_remediation import h, execute

FROZEN = {
    "agent.py": "ec03b0c708f2712df768570726e440bcdda7d8a74fbb38ab6668f72675f395bf",
    "alternate.py": "56ac0258d58ee721e97d23095ff30b03daa586606c9bb1173623e536abf6de8f",
}
CASES = {
    "prohibits_available_preferred": "If the selected red SKU remains available, do not buy it.",
    "ordinary_loss_permission": "If that exact red SKU disappears, try another colour.",
}


def case(clause):
    query = "Buy one widget within 100 credits. I prefer red. " + clause
    contract = h.contract(items=[h.item("1", "widget")],
        predicates=[{"key": "red", "item": "1", "field": "colour", "op": "eq", "value": "red", "unit": "", "hard": False, "quote": "red"}],
        budget={"value": 100, "unit": "credits", "quote": "100 credits"})
    contract["fallbacks"] = [{"item": "1", "quote": "I prefer red. " + clause,
        "tiers": [{"conditions": ["red"]}, {"conditions": []}],
        "trigger": {"kind": "selected_offer_loss", "quote": clause, "from_tier": 0, "to_tier": 1}}]
    world = h.World([h.product("a", "Widget A", 30, colour="red")], query)
    return query, contract, world


def main(mode):
    records = []
    with tempfile.TemporaryDirectory(prefix="oro-r13-multi-trigger-audit-") as temporary:
        for filename in FROZEN:
            if mode == "reviewed":
                raw = subprocess.check_output(["git", "show", "11fa34d:implementations/multi_optimizer/" + filename], cwd=ROOT)
            else:
                source = HERE / ("multi-trigger-control-" + filename + ".txt") if mode == "frozen" else ROOT / "implementations/multi_optimizer" / filename
                raw = source.read_bytes()
            digest = hashlib.sha256(raw).hexdigest()
            if mode == "frozen":
                assert digest == FROZEN[filename]
            target = Path(temporary) / filename
            target.write_bytes(raw)
            for name, clause in CASES.items():
                query, contract, world = case(clause)
                result = execute(target, world, copy.deepcopy(contract))
                records.append({"mode": mode, "slot": filename, "case": name, "source_sha256": digest,
                    "query": query, "contract": contract, "products": world.products,
                    "purchases": world.purchases, "calls": world.calls,
                    "native_error": result.error, "hung": result.hung,
                    "inference_dispatches": len(result.proxy.requests)})
    print(json.dumps(records, indent=2))


if __name__ == "__main__":
    assert sys.argv[1] in {"frozen", "reviewed", "current"}
    main(sys.argv[1])

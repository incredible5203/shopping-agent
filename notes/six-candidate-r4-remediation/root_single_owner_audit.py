"""Read-only actual-entrypoint localization of five historical owner regressions."""
import copy
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests"), str((ROOT / "../../public/oro").resolve()), str(ROOT)]
import pytest
import test_single_round4_remediation as contracts

CASES = [
    ("test_unresolved_membership_of_one_listing_does_not_block_known_alternative", ()),
    ("test_unitless_budget_change_gets_explicit_current_currency_confirmation", ()),
    ("test_conditional_suspicion_requires_whole_reply_recheck", (True, True)),
    ("test_yes_have_a_requirement_gets_value_followup", ()),
    ("test_new_semantic_value_is_reinterpreted_but_literal_exactness_is_retained", (False, True)),
]
results = []
for name, arguments in CASES:
    patch = pytest.MonkeyPatch()
    module = contracts.agent.__wrapped__(patch)
    source = Path(module.__file__).read_bytes()
    trace = []
    residual = module.VerificationFSM.residual_conditions
    def capture(self, text, applied, **kwargs):
        value = residual(self, text, applied, **kwargs)
        trace.append(copy.deepcopy({"text": text, "applied": applied, "context": kwargs, "missing": value}))
        return value
    patch.setattr(module.VerificationFSM, "residual_conditions", capture)
    execute = contracts.execute
    state = {}
    def observe(agent, monkeypatch, world, *args, **kwargs):
        state["world"] = world
        outcome = execute(agent, monkeypatch, world, *args, **kwargs)
        state["events"] = outcome[2]
        return outcome
    patch.setattr(contracts, "execute", observe)
    error = None
    try:
        getattr(contracts, name)(module, patch, *arguments)
    except Exception as exc:
        error = type(exc).__name__ + ": " + str(exc)
    world = state.get("world")
    results.append({"case": name, "source_sha256": hashlib.sha256(source).hexdigest(),
                    "source_unchanged_during_execution": source == Path(module.__file__).read_bytes(),
                    "error": error, "residuals": trace,
                    "actions": getattr(world, "calls", []), "events": state.get("events", [])})
    patch.undo()
destination = Path(__file__).with_name("root-single-owner-audit.json")
destination.write_text(json.dumps(results, indent=2, default=str) + "\n")
for row in results:
    print(json.dumps({"case": row["case"], "error": row["error"],
                      "residuals": [{"text": t["text"], "question": t["context"].get("question"),
                                     "applied": t["applied"], "missing": t["missing"]} for t in row["residuals"]]}))

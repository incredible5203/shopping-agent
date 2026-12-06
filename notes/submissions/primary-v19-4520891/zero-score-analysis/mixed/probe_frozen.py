"""Read-only, offline probes of the exact submitted-local mixed build.

No live inference, wallet, provider credentials or generated miner edits are used.
The ownership probe isolates the source reconciliation methods; it does not
claim to reproduce the unexposed live planner's JSON or full episode entrypoint.
"""

from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import types


ROOT = Path(__file__).resolve().parents[5]
COMMIT = "452089163f19fa14ab5908fdff54bccdbc550e28"
ARTIFACT = "miners/03_mixed_adaptive/agent.py"
EXPECTED = "d8087fdaff96f9fc23d2fde31adf13d05ca0db416edbb9fad4020d7383f3ccf7"


def load_frozen():
    code = subprocess.check_output(["git", "show", f"{COMMIT}:{ARTIFACT}"], cwd=ROOT)
    assert hashlib.sha256(code).hexdigest() == EXPECTED
    proxy = types.ModuleType("src.agent.proxy_client")

    class ForbiddenProxy:
        def __init__(self, *args, **kwargs):
            raise AssertionError("This offline probe must never construct a proxy")

    proxy.ProxyClient = ForbiddenProxy
    sys.modules["src"] = types.ModuleType("src")
    sys.modules["src.agent"] = types.ModuleType("src.agent")
    sys.modules["src.agent.proxy_client"] = proxy
    directory = tempfile.TemporaryDirectory(prefix="oro-frozen-mixed-probe-")
    filename = Path(directory.name) / "agent.py"
    filename.write_bytes(code)
    spec = importlib.util.spec_from_file_location("frozen_mixed_zero_probe", filename)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module, code, directory


def ownership_probe(module, answer):
    tools = [
        {"type": "function", "function": {"name": "contact_customer", "description": "Send a message to the shopper and get their reply.", "parameters": {"type": "object", "properties": {"note_text": {"type": "string"}}, "required": ["note_text"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "place_order", "description": "Place an order and end the session.", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}}},
    ]
    state = module.LivePlan("Buy a product.", tools, "mixed_adaptive")
    state.plan = {"roles": [{"tool": "contact_customer", "role": "message"}, {"tool": "place_order", "role": "buy"}], "requirements_complete": True}
    question = module.ClarificationQuestion("q-power", "item", "power consumption", 2, 2)
    question.attempts = 1
    state.clarifications.questions[question.identifier] = question
    args = {"note_text": "For the requested item, do you have a requirement for power consumption? Please give the value or limit, or say you have no preference."}
    signature = module._stable(("contact_customer", args))
    state.question_actions[signature] = question.identifier
    state.question_attempt_sources[question.identifier] = "8"
    state.sources["8"] = {"role": "shopper", "value": answer, "tool": "contact_customer", "args": args, "kind": "message"}
    state.current_step = 8
    state.account_shopper_statements()
    state.condition_recovery()
    allowed, reason = state.guard("place_order", {}, steps_left=20)
    return {"reply": answer, "pending_reply_conditions": state.pending_reply_conditions, "recovery_messages": [row["args"]["note_text"] for row in state.work], "terminal_allowed": allowed, "terminal_reason": reason}


def main():
    module, code, directory = load_frozen()
    policy = module.InferenceModelPolicy()
    for _ in range(2):
        policy.account(policy.LIGHT, {"choices": [], "usage": {"cost": 1.1}}, outcome="success")
    candidates = policy.candidates("planner", finishing=False)
    assert policy.reported_cost_usd == 2.2 and candidates
    actual = ownership_probe(module, "Pick whichever you like, I won't be fussed.")
    control = ownership_probe(module, "No preference.")
    assert actual["pending_reply_conditions"] and actual["recovery_messages"]
    assert actual["terminal_reason"] == "an earlier shopper condition remains unresolved; a later purchase Yes does not withdraw it"
    assert not control["pending_reply_conditions"] and not control["recovery_messages"]
    tree = ast.parse(code.decode())
    assignments = {target.id: ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign) for target in node.targets if isinstance(target, ast.Name) and target.id in {"_PLANNER", "_ACTOR", "FAMILY_SETTINGS"}}
    print(json.dumps({"commit": COMMIT, "artifact": ARTIFACT, "sha256": EXPECTED, "planner_bytes": len(assignments["_PLANNER"].encode()), "planner_words": len(assignments["_PLANNER"].split()), "actor_bytes": len(assignments["_ACTOR"].encode()), "family_settings": assignments["FAMILY_SETTINGS"], "known_cost_is_not_dispatch_cap": {"reported_cost_usd": policy.reported_cost_usd, "next_planner_candidates": candidates, "qualification": "Synthetic known-cost accounting demonstrates absence of a local USD stop; it does not identify the live key's configured cap."}, "ownership_actual_reply": actual, "ownership_simple_control": control}, indent=2))
    directory.cleanup()


if __name__ == "__main__":
    main()

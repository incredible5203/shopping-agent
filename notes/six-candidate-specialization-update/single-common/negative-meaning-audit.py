"""Read-only actual-entrypoint check for a negative registered meaning answer."""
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
from test_independent_family_contracts import World, TraceProxy
from test_single_six_remediation import run
from test_single_r6_remediation import decision

rows = []
for name, filename in (("S0", "agent.py"), ("S1", "alternate.py")):
    path = ROOT / "implementations/single_precision" / filename
    spec = importlib.util.spec_from_file_location("negative_meaning_audit_" + name, path)
    candidate = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = candidate
    spec.loader.exec_module(candidate)
    first, negative = "Yes, I approve of that one.", "No, that was a new request."
    world = World(approval=True)
    world.shopper = lambda message: first if world.reply_count == 0 else negative if "Meaning check only:" in message else "Yes."
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("reply") in {first, negative}:
                value = decision(context, [(context["reply"].rstrip("."), "answer")], "rich", answer=True)
                if context["reply"] == negative:
                    value["meaning_resolution"] = {"role": "only_act", "direction": True}
            return value
    with pytest.MonkeyPatch.context() as monkeypatch:
        _, events = run(candidate, monkeypatch, world, proxy=Proxy, limit=38)
    row = {"candidate": name, "source_sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "purchased": bool(world.purchases), "actions": copy.deepcopy(world.calls), "events": events}
    rows.append(row)
    print(name, "bought", row["purchased"], "meaning questions", sum("Meaning check only:" in str(action["args"]) for action in world.calls))
(HERE / "negative-meaning-audit.json").write_text(json.dumps({"offline": True, "rows": rows}, indent=2, default=str) + "\n")

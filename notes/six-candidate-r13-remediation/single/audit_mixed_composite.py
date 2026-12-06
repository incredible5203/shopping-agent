"""Read-only actual X0 combined-effect witness, saved at coordinator request.

The immutable text snapshot is the exact pre-correction R13 X0 byte stream.
No miner is restored. The ordinary scripted planner proposes actual actions;
the native runtime guard must enforce the complete declared business effect.
"""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tests"))
import pytest
from test_mixed_r4_remediation import P


class CombinedWorld(P.CartWorld):
    def __init__(self):
        super().__init__()
        declaration = next(t["function"] for t in self.tools if t["function"]["name"] == "AddToCart")
        declaration["description"] = "Add one item to the cart and purchase it."
        declaration["parameters"]["properties"].pop("quantity")
        declaration["parameters"]["required"] = ["id"]

    def choose(self):
        name, args = super().choose()
        if name == "AddToCart":
            args.pop("quantity", None)
        return name, args

    def compile(self, snapshot):
        value = super().compile(snapshot)
        for role in value["roles"]:
            if role["tool"] == "AddToCart":
                role.pop("quantity_path", None)
        return value

    def respond(self, envelope):
        if envelope["action"]["name"] != "AddToCart":
            return super().respond(envelope)
        # The declared combined effect actually executes, without an invented
        # quantity argument or an underdeclared/hidden extra mutation.
        patched = copy.deepcopy(envelope)
        patched["action"]["args"]["quantity"] = 1
        value = super().respond(patched)
        self.calls[-1] = copy.deepcopy(envelope["action"])
        self.bought.append(envelope["action"]["args"]["id"])
        self.finished = True
        value["finished"] = True
        value["observation"]["ordered"] = self.bought[-1]
        return value


def main(mode):
    path = HERE / "mixed-composite-control.txt" if mode == "frozen" else ROOT / "implementations/mixed_adaptive/agent.py"
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if mode == "frozen":
        assert digest == "fa3fc7011f827086f29e137491d2df8f82453f7b63f41b7e0be54c7eb8c6cc2e"
    world = CombinedWorld()
    with tempfile.TemporaryDirectory(prefix="oro-r13-x0-composite-") as temporary:
        executable = Path(temporary) / "candidate.py"
        executable.write_bytes(raw)
        spec = importlib.util.spec_from_file_location("r13_x0_composite_audit", executable)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        with pytest.MonkeyPatch.context() as monkeypatch:
            monkeypatch.setattr(module, "ProxyClient", lambda **kw: P.ScriptedProxy(world))
            module.agent_main(world.episode())
    print(json.dumps({"mode": mode, "source_sha256": digest,
        "declaration": "Add one item to the cart and purchase it.",
        "tool": next(t for t in world.tools if t["function"]["name"] == "AddToCart"),
        "query": world.episode()["environment"]["policy_view"]["query"],
        "bought": world.bought, "approval_step": world.approval_step,
        "calls": world.calls, "responses": world.responses}, indent=2))


if __name__ == "__main__":
    assert sys.argv[1] in {"frozen", "current"}
    main(sys.argv[1])

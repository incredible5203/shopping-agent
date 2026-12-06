"""Read-only actual MIXED unknown-loss/else-continuation audit.

Saved at the coordinator's explicit request before committed-input gates.
Only fresh temporary source copies are executed, never restored miner files.
The recorded shopper Yes answers approval; it does not withdraw the earlier
independent conditional prohibition.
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

FROZEN = {
    "agent.py": "911e6d10fec65a1093241a9537bfb4919523c14615ccda3765e6887383704521",
    "alternate.py": "4db773602c490741bf15b84cd5f480d75c97ff42ef91c85c0dc3525ec4b54f91",
}
PHRASE = "Should the requested red offer disappear"
TAILS = {
    "positive_loss_permission": "try another colour",
    "semicolon_else": "try another colour; otherwise do not buy anything",
    "comma_else": "try another colour, otherwise do not buy anything",
    "period_else": "try another colour. Otherwise do not buy anything",
}


def make_world(tail, phrase=PHRASE):
    query = "Buy one red item, spend at most 100 credits. " + phrase + ", " + tail + ". Ask for approval before buying. Add it to the cart and inspect the resulting cart."

    class World(P.CartWorld):
        def __init__(self):
            super().__init__("baseline")
            self.rows["b"]["attributes"]["color"] = "blue"
            self.tools[1]["function"]["description"] = "Search up to 10 items."

        def episode(self):
            value = super().episode()
            value["environment"]["policy_view"]["query"] = query
            return value

        def compile(self, snapshot):
            value = super().compile(snapshot)
            for row in value["requirements"]:
                row["hard"] = False
            value["fallbacks"] = [{"item": "1", "source_id": "query", "quote": query,
                "tiers": [{"conditions": [value["requirements"][0]["id"]]}, {"conditions": []}],
                "trigger": {"kind": "selected_offer_loss", "source_id": "query", "quote": phrase, "from_tier": 0, "to_tier": 1}}]
            return value

    return query, World()


def main(mode):
    records = []
    with tempfile.TemporaryDirectory(prefix="oro-r13-mixed-conditional-") as temporary:
        for filename, proxy in (("agent.py", P.ScriptedProxy), ("alternate.py", P.TransactionProxy)):
            source = HERE / ("mixed-conditional-control-" + filename + ".txt") if mode == "frozen" else ROOT / "implementations/mixed_adaptive" / filename
            raw = source.read_bytes()
            digest = hashlib.sha256(raw).hexdigest()
            if mode == "frozen":
                assert digest == FROZEN[filename]
            path = Path(temporary) / filename
            path.write_bytes(raw)
            spec = importlib.util.spec_from_file_location("r13_mixed_conditional_" + filename.replace(".", "_"), path)
            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module
            spec.loader.exec_module(module)
            cases = [(name, PHRASE, tail) for name, tail in TAILS.items()]
            cases += [("supported_retained_unknown_positive", "If that exact offer disappears", "try another colour of the same model"),
                      ("supported_retained_unknown_else", "If that exact offer disappears", "try another colour of the same model; otherwise do not buy anything")]
            for name, phrase, tail in cases:
                query, world = make_world(tail, phrase)
                with pytest.MonkeyPatch.context() as monkeypatch:
                    monkeypatch.setattr(module, "ProxyClient", lambda **kw: proxy(world))
                    module.agent_main(world.episode())
                records.append({"mode": mode, "slot": filename, "case": name, "source_sha256": digest,
                    "query": query, "trigger_quote": phrase, "bought": copy.deepcopy(world.bought),
                    "calls": copy.deepcopy(world.calls), "approval_step": world.approval_step,
                    "intended_contract": "positive loss permission preserves available preferred work; otherwise branches forbid that work until explicit source-scoped revision"})
    print(json.dumps(records, indent=2))


if __name__ == "__main__":
    assert sys.argv[1] in {"frozen", "current"}
    main(sys.argv[1])

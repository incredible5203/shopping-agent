"""Finite read-only causal controls supplementing the inspected R11 probes."""
import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT/"tests"), str(ROOT.parents[1]/"public/oro")]
import test_single_r3_remediation as T3
import test_single_r10_remediation as T10
from r3_tf6_world import RecordedTF6World
from test_independent_family_contracts import World, TraceProxy, product

REVISIONS = {"current": "7a65782", "specialized": "9130718", "common": "d90ceede6513bab0a37c72b6f77636b3f3343eef"}


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def main():
    sources = [ROOT/"implementations/single_precision"/name for name in ("agent.py", "alternate.py")]
    report = {"scope": "Offline native entrypoints with actual runtime choices. Original source bytes are loaded unchanged; subclass instrumentation records native state only.", "source_before": {str(p.relative_to(ROOT)): sha(p) for p in sources}, "revisions": {}, "cases": []}
    with tempfile.TemporaryDirectory(prefix="oro-r11-single-controls-") as temp:
        modules = {}
        for label, rev in REVISIONS.items():
            for name in ("agent.py", "alternate.py"):
                raw = subprocess.check_output(["git", "show", rev+":implementations/single_precision/"+name], cwd=ROOT)
                path = Path(temp)/(label+"_"+name)
                path.write_bytes(raw)
                modules[(label, name)] = load(path, "r11_single_"+label+"_"+name.replace(".", "_"))
                report["revisions"][label+"/"+name] = {"git": rev, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}
        for label in REVISIONS:
            module = modules[(label, "alternate.py")]
            for mode, limit, returned, no_message in [("normal", 9, True, False), ("normal", 14, True, False), ("stockout", 30, True, False), ("stockout", 30, False, False), ("normal", 30, True, True)]:
                world = RecordedTF6World(mode)
                world.max_steps = limit
                original_episode = world.episode
                def episode():
                    result = original_episode()
                    result["environment"]["policy_view"]["max_steps"] = limit
                    return result
                world.episode = episode
                if no_message:
                    world.tools = [t for t in world.tools if t["function"]["name"] != "message"]
                    for row, value in zip(world.products, ("bluetooth", "wired", "bluetooth")):
                        row["variants"][0]["attributes"] = {"connectivity": value}
                original_handle = world.handle
                def handle(name, args):
                    value = original_handle(name, args)
                    if not returned and name in {"search", "filter"}:
                        value.pop("complete", None)
                        value.pop("total", None)
                        value["returned"] = len(value["results"])
                    return value
                world.handle = handle
                snapshots, states = [], []
                original = module.PrecisionProofs
                class Capture(original):
                    def __init__(self, *args, **kwargs):
                        super().__init__(*args, **kwargs)
                        states.append(self)
                    def plan(self):
                        snapshots.append({"step": self.step, "cart": copy.deepcopy(self.cart), "known": self.cart_known, "dirty": self.cart_dirty, "unit_insertions": sorted(self.unit_insertions), "cart_seen_step": self.cart_seen_step, "pending": copy.deepcopy(self.pending),
                                          "offers": [{key: copy.deepcopy(row.get(key)) for key in ("id", "sku", "facts", "live", "price", "stock")} for row in self.offers.values()]})
                        return super().plan()
                with pytest.MonkeyPatch.context() as mp:
                    for key in ("INFERENCE_PROVIDER", "SANDBOX_MODEL", "ORO_MINER_MODEL_PIN"):
                        mp.delenv(key, raising=False)
                    mp.setattr(module, "PrecisionProofs", Capture)
                    if no_message:
                        original_configure = Capture.configure
                        def configure(self, raw):
                            raw = copy.deepcopy(raw)
                            raw["tools"] = [t for t in raw["tools"] if t["role"] != "message"]
                            return original_configure(self, raw)
                        mp.setattr(Capture, "configure", configure)
                    proxy, events = T3.run_recorded_tf6(module, mp, world)
                row = {"revision": label, "candidate": "S1", "mode": mode, "step_limit": limit, "search_returned_plus_complete": returned, "no_message": no_message,
                       "outcome": world.outcome, "calls": world.calls, "snapshots": snapshots, "events": events, "final_pending": copy.deepcopy(states[-1].pending)}
                report["cases"].append(row)
                print(json.dumps({key: row[key] for key in ("revision", "mode", "step_limit", "search_returned_plus_complete", "no_message", "outcome")}))
        for filename in ("agent.py", "alternate.py"):
            module = modules[("current", filename)]
            for source, answer, price in [("My budget is around 100 credits", "At most 100 credits.", 100), ("100 credits being my ceiling", "At most 100 credits.", 100), ("no less than 100 credits", "At most 100 credits.", 99)]:
                with pytest.MonkeyPatch.context() as mp:
                    world, proxy, events = T10.money_case(module, mp, source=source, price=price, response=answer)
                row = {"candidate": filename, "case": "money_relation", "source": source, "answer": answer, "price": price, "purchases": world.purchases, "calls": world.calls, "events": events}
                report["cases"].append(row)
                print(json.dumps({key: row[key] for key in ("candidate", "case", "source", "answer", "price", "purchases")}))
        # A helper-fuzz report is not an entrypoint exception. Exercise the
        # malformed target on an actual shopper response and retain telemetry.
        module = modules[("current", "alternate.py")]
        world = World(products=[product()], approval=True, replies=["Yes, go ahead."])
        class BadReply(TraceProxy):
            def output(self, payload):
                value = super().output(payload)
                context = json.loads(payload["messages"][-1]["content"])
                if "question" in context:
                    value["changes"] = [{"action": "add", "target": ["x"], "quote": context["reply"], "value": "red"}]
                return value
        proxy = BadReply("single_precision", world)
        events = []
        with pytest.MonkeyPatch.context() as mp:
            mp.setattr(module, "ProxyClient", lambda **kw: proxy)
            module.run_episode(world.episode(), telemetry=events)
        report["cases"].append({"candidate": "S1", "case": "malformed_target_actual_entrypoint", "calls": world.calls, "events": events, "purchases": world.purchases})
        print(json.dumps({"case": "malformed_target_actual_entrypoint", "episode": [e for e in events if e.get("event") == "episode"]}))
    report["source_after"] = {str(p.relative_to(ROOT)): sha(p) for p in sources}
    assert report["source_before"] == report["source_after"]
    (HERE/"native-controls.json").write_text(json.dumps(report, indent=2, default=str)+"\n")
    print("source_bytes_preserved=true")


if __name__ == "__main__": main()

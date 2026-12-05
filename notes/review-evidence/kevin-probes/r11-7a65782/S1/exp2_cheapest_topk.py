"""'Cheapest' request in the TF6 tool world, search in the real top-k shape.
Scripted model output = team TF6 adapter, but contract objective = min @price."""
import copy, importlib.util, sys, json
from pathlib import Path
PRIV = Path("/work/_tensor/oro/private/oro")
sys.path[:0] = [str(PRIV / "tests"), "/work/_tensor/oro/public/oro"]
import pytest
from r3_tf6_world import RecordedTF6World
import test_single_r3_remediation as t3
from test_independent_family_contracts import TraceProxy

def load():
    spec = importlib.util.spec_from_file_location("s1_agent", PRIV / "miners/01_single_precision/agent_v1.py")
    m = importlib.util.module_from_spec(spec); sys.modules[spec.name] = m; spec.loader.exec_module(m); return m

def run(global_flag, nproducts, real=True):
    agent = load()
    world = RecordedTF6World("normal")
    world.query = "I need the cheapest headphones at or below 459 PHP, in stock."
    base = world.products[0]
    world.products = []
    for i in range(nproducts):
        p = copy.deepcopy(base); p["product_id"] = f"p{i}"; p["title"] = f"Brand{i} headphones"
        p["variants"][0].update(sku=f"p{i}-a", price=300 + 7 * i, options="black")
        world.products.append(p)
    orig = world.handle
    def handle(name, args):
        v = orig(name, args)
        if real and name in {"search", "filter"}:
            for k in ("returned", "total", "complete"): v.pop(k, None)
        return v
    world.handle = handle
    # wrap the adapter's Proxy by patching TraceProxy.output through subclass hook
    original_run = t3.run_recorded_tf6
    class Hook:
        pass
    mp = pytest.MonkeyPatch()
    real_init = agent.PrecisionProofs.configure
    def configure(self, raw):
        raw = copy.deepcopy(raw)
        raw["items"][0]["constraints"] = []
        raw["fallbacks"] = []
        raw["objective"] = {"mode": "lexicographic", "scope": "item", "criteria": [{"field": "@price", "direction": "min"}], "quote": "cheapest", **({} if global_flag is None else {"global": global_flag})}
        return real_init(self, raw)
    mp.setattr(agent.PrecisionProofs, "configure", configure)
    proxy, events = t3.run_recorded_tf6(agent, mp, world)
    mp.undo()
    keys = [e.get("key") for e in events if e["event"] == "obligation"]
    print(f"global={global_flag!s:5s} products={nproducts:2d} real_topk={real!s:5s} outcome={world.outcome:12s} steps={len(world.calls)} infer={len(proxy.requests)} last_obligations={keys[-3:]}")

for g in [None, False]:
    for n in [3, 10]:
        run(g, n, real=False)
        run(g, n, real=True)

"""TF6 public request/tools; search observation in the REAL recorded shape
(results only, no complete/returned/total), everything else = team harness."""
import copy, importlib.util, sys, json
from pathlib import Path
PRIV = Path("/work/_tensor/oro/private/oro")
sys.path[:0] = [str(PRIV / "tests"), "/work/_tensor/oro/public/oro"]
import pytest
from r3_tf6_world import RecordedTF6World
import test_single_r3_remediation as t3

def load():
    spec = importlib.util.spec_from_file_location("s1_agent", PRIV / "miners/01_single_precision/agent_v1.py")
    m = importlib.util.module_from_spec(spec); sys.modules[spec.name] = m; spec.loader.exec_module(m); return m

for mode in ["normal", "stockout", "different_model"]:
    for real in [False, True]:
        agent = load()
        world = RecordedTF6World(mode)
        if real:
            orig = world.handle
            def handle(name, args, orig=orig):
                v = orig(name, args)
                if name in {"search", "filter"}:
                    for k in ("returned", "total", "complete"):
                        v.pop(k, None)
                return v
            world.handle = handle
        mp = pytest.MonkeyPatch()
        for k in ("INFERENCE_PROVIDER", "SANDBOX_MODEL", "ORO_MINER_MODEL_PIN"):
            mp.delenv(k, raising=False)
        proxy, events = t3.run_recorded_tf6(agent, mp, world)
        mp.undo()
        last = [e for e in events if e.get("event") in ("obligation", "episode", "blocked")][-3:]
        print(f"mode={mode:16s} real_search_shape={real!s:5s} outcome={world.outcome:12s} steps={len(world.calls)} infer={len(proxy.requests)} calls={[c['name'] for c in world.calls]}")
        print("    tail events:", json.dumps(last)[:400])

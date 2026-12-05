import importlib.util, sys, json
from pathlib import Path
PRIV = Path("/work/_tensor/oro/private/oro")
sys.path[:0] = [str(PRIV / "tests"), "/work/_tensor/oro/public/oro"]
import pytest
from r3_tf6_world import RecordedTF6World
import test_single_r3_remediation as t3
spec = importlib.util.spec_from_file_location("s1_agent", PRIV / "miners/01_single_precision/agent_v1.py")
agent = importlib.util.module_from_spec(spec); sys.modules[spec.name] = agent; spec.loader.exec_module(agent)
world = RecordedTF6World("stockout")
orig = world.handle
def handle(name, args):
    v = orig(name, args)
    if name in {"search", "filter"}:
        for k in ("returned", "total", "complete"): v.pop(k, None)
    return v
world.handle = handle
mp = pytest.MonkeyPatch()
proxy, events = t3.run_recorded_tf6(agent, mp, world)
for e in events:
    if e["event"] in ("obligation", "episode", "blocked"):
        print(e["step"], e["event"], e.get("key") or e.get("reason") or e.get("outcome"))
print("calls:", [(c["name"], c["args"].get("sku")) for c in world.calls])
print("outcome:", world.outcome)

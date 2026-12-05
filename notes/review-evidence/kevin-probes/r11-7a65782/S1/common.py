import copy, importlib.util, sys, json
from pathlib import Path
from types import SimpleNamespace
PRIV = Path("/work/_tensor/oro/private/oro")
sys.path[:0] = [str(PRIV / "tests"), "/work/_tensor/oro/public/oro"]
import pytest
from r3_tf6_world import RecordedTF6World
import test_single_r3_remediation as t3

def load():
    spec = importlib.util.spec_from_file_location("s1_agent", PRIV / "miners/01_single_precision/agent_v1.py")
    m = importlib.util.module_from_spec(spec); sys.modules[spec.name] = m; spec.loader.exec_module(m); return m

def run_tf6(mode="normal", agent=None, patch_proxy=None, world=None):
    """Team TF6 adapter; patch_proxy(proxy) may wrap post_verbose / output."""
    agent = agent or load()
    world = world or RecordedTF6World(mode)
    mp = pytest.MonkeyPatch()
    for k in ("INFERENCE_PROVIDER", "SANDBOX_MODEL", "ORO_MINER_MODEL_PIN"):
        mp.delenv(k, raising=False)
    if patch_proxy:
        real_setattr = mp.setattr
        def setattr_hook(target, name, value, *a, **kw):
            if name == "ProxyClient":
                proxy = value()
                patch_proxy(proxy)
                return real_setattr(target, name, lambda **kw2: proxy)
            return real_setattr(target, name, value, *a, **kw)
        mp.setattr = setattr_hook
    try:
        proxy, events = t3.run_recorded_tf6(agent, mp, world)
    finally:
        mp.undo()
    return world, proxy, events

def summary(label, world, proxy, events):
    tail = [(e.get("event"), e.get("key") or e.get("reason") or e.get("outcome") or e.get("error_class")) for e in events if e.get("event") in ("obligation", "episode", "blocked", "inference")][-6:]
    print(f"{label}: outcome={world.outcome} steps={len(world.calls)} inference_requests={len(proxy.requests)} calls={[c['name'] for c in world.calls]}")
    print("   tail:", tail)

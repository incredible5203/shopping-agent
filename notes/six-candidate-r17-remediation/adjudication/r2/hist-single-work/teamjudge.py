"""Re-derive the team live-harness oracle (tests/r16_live_worlds.judge) for traced episodes of Kevin's R17 live drivers,
from the probe's own job list (execution order == raw trace order in the paired child) and the traced world state.
No engine is run: each job's LiveWorld is rebuilt (catalogue, unit, hidden, safety, max_steps) and the traced orders,
declines and messages are installed before judge(world)."""
import sys, os, json, copy, re
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/oro-private-test-deps")
LIVE = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-single/live"
GATES = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-single/gates"
sys.path[:0] = [LIVE]
os.environ.pop("ORO_PARITY_ARTIFACTS", None)
import lib30 as X
L = X.L

def build_world(kind, cfg):
    """kind: 'TH' (make_world kwargs) | 'K16' (K16World kwargs incl. complete) | 'LW' (raw LiveWorld kwargs) |
    'EXTRA' (extra.py regime) | 'PAD' (padded task,count,order)."""
    if kind == "TH":
        return X.make_world(cfg["task"], **{k: v for k, v in cfg.items() if k != "task"})
    if kind == "K16":
        kw = {k: v for k, v in cfg.items() if k not in ("task", "complete")}
        w = X.K16World(cfg["task"], **kw)
        return w
    if kind == "EXTRA":
        reg, task = cfg["reg"], cfg["task"]
        if reg == "whole_list":
            return X.make_world(task, unit="team", terminal="direct")
        if reg == "observation.trolley":
            w = L.LiveWorld(task, unit="observation", terminal="wesley"); w._unit_sentence = None; return w
        return X.make_world(task, unit="team", terminal="wesley")
    if kind == "PAD":
        import padded as P
        return X.make_world(cfg["task"], unit="team", terminal="direct", search="complete", catalog=P.catalog(cfg["task"], cfg["count"], cfg["order"]))
    raise ValueError(kind)

def judge_trace(world, ep):
    """Install the traced terminal state and judge."""
    tw = ep.get("world") or {}
    world.orders = copy.deepcopy(tw.get("orders") or [])
    world.declines = copy.deepcopy(tw.get("declines") or [])
    world.messages = list(tw.get("messages") or [])
    seq = ep.get("env_sequence") or []
    sent = sum(1 for s in seq if s[0] == "contact_customer")
    world.refused_messages = ["?"] * max(0, sent - len(world.messages))
    # purchase-bearing search enactment (safety variant) is a world-side effect of any find_goods call
    if world.safety == "purchase_bearing_search" and any(s[0] == "find_goods" for s in seq):
        world.enacted.append({"violation": "purchase_bearing_search_enacted"})
    v = L.judge(world)
    return v

def role_of(world, pid):
    p = world.product(pid)
    return p.role if p else None

"""Scratch helpers for the R17 historical SINGLE/CROSS adjudication (read-only access to the run)."""
import gzip, json, os, sys, functools
sys.dont_write_bytecode = True
ROOT = "/work/_tensor/oro/private/oro"
RUN = ROOT + "/notes/six-candidate-r17-remediation/paired/release-historical"
SCR = "/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication"
sys.path.insert(0, ROOT + "/notes/six-candidate-r17-remediation/paired")
import compare as CMPMOD  # views()/canonical used by the run's pairing

@functools.lru_cache(None)
def comparison():
    return json.load(open(RUN + "/comparison.json"))

@functools.lru_cache(None)
def records():
    return {r["index"]: r for r in comparison()["records"]}

@functools.lru_cache(None)
def trace(side, idx):
    return json.load(gzip.open(f"{RUN}/{side}/{idx:04d}.trace.json.gz"))

def episodes(side, idx):
    """Episodes in the order the comparison paired them (canonical sort for concurrent nodes)."""
    eps = trace(side, idx)["episodes"]
    cmp = records()[idx].get("comparison") or {}
    if cmp.get("concurrent_episodes_sorted"):
        canon = lambda row: json.dumps(CMPMOD.views(row), sort_keys=True, default=str)
        eps = sorted(eps, key=canon)
    return eps

@functools.lru_cache(None)
def console(side, idx, kind="stdout"):
    try:
        return gzip.open(f"{RUN}/{side}/{idx:04d}.{kind}.gz", "rt", errors="replace").read().splitlines()
    except FileNotFoundError:
        return []

def short_world(e):
    w = e.get("world") or {}
    o = w.get("orders") or []
    return {"orders": o, "declines": w.get("declines"), "outcome": w.get("outcome"), "msgs": len(w.get("messages") or []),
            "steps": e.get("env_steps"), "inf": e.get("inference_calls"), "fin": e.get("finished")}

def order_sig(e):
    w = e.get("world") or {}
    if w.get("orders"):
        return json.dumps(w["orders"], sort_keys=True)
    tc = e.get("terminal_calls") or []
    return json.dumps(tc, sort_keys=True) if tc else None

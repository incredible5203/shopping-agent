"""Pytest plugin (scratch, R17): record the live-harness oracle verdict of every engine run.

Wraps r16_live_worlds.run_engine and r17_live_worlds.run_engine (both looked up as module attributes at
call time). An R17 run goes through the R17 wrapper only (the nested R16 call is not recorded twice).
One JSON line per run: node id, harness, engine identity/file, verdict, orders, declines, steps.
No test outcome, argument or result is changed."""
import json
import os

_OUT = os.environ["R17_VERDICT_OUT"]
_state = {"node": None, "depth": 0}


def pytest_runtest_setup(item):
    _state["node"] = item.nodeid


def _record(harness, module, world, result):
    try:
        row = {"node": _state["node"], "harness": harness, "identity": getattr(module, "IMPLEMENTATION_ID", None),
               "file": getattr(module, "__file__", None), "world": type(world).__name__,
               "verdict": result.verdict.as_dict() if getattr(result, "verdict", None) else None,
               "orders": getattr(world, "orders", None), "declines": getattr(world, "declines", None),
               "steps": len(getattr(world, "calls", []) or [])}
    except Exception as exc:  # never affect the test
        row = {"node": _state["node"], "capture_error": repr(exc)}
    with open(_OUT, "a") as handle:
        handle.write(json.dumps(row, default=str) + "\n")


def pytest_configure(config):
    import r16_live_worlds as L
    import r17_live_worlds as R
    o16, o17 = L.run_engine, R.run_engine

    def w16(module, world, responder, *args, **kwargs):
        _state["depth"] += 1
        try:
            result = o16(module, world, responder, *args, **kwargs)
        finally:
            _state["depth"] -= 1
        if _state["depth"] == 0:
            _record("r16", module, world, result)
        return result

    def w17(module, world, responder, *args, **kwargs):
        _state["depth"] += 1
        try:
            result = o17(module, world, responder, *args, **kwargs)
        finally:
            _state["depth"] -= 1
        if _state["depth"] == 0:
            _record("r17", module, world, result)
        return result

    L.run_engine = w16
    R.run_engine = w17

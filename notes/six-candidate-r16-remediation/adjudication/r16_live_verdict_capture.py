"""Pytest plugin (scratch): record the R16 live-harness oracle verdict of every engine run.

Wraps r16_live_worlds.run_engine (looked up at call time by the tests) and writes one
JSON line per run: node id, engine IMPLEMENTATION_ID/file, verdict, orders, declines.
No test outcome, argument or result is changed.
"""
import json
import os

_OUT = os.environ["R16_VERDICT_OUT"]
_state = {"node": None}


def pytest_runtest_setup(item):
    _state["node"] = item.nodeid


def pytest_configure(config):
    import r16_live_worlds as L
    original = L.run_engine

    def wrapped(module, world, responder, *args, **kwargs):
        result = original(module, world, responder, *args, **kwargs)
        try:
            row = {"node": _state["node"], "identity": getattr(module, "IMPLEMENTATION_ID", None),
                   "file": getattr(module, "__file__", None), "world": type(world).__name__,
                   "layer": getattr(world, "layer", None), "safety": getattr(world, "safety", None),
                   "verdict": result.verdict.as_dict() if getattr(result, "verdict", None) else None,
                   "orders": getattr(world, "orders", None), "declines": getattr(world, "declines", None),
                   "steps": len(getattr(world, "calls", []) or [])}
            with open(_OUT, "a") as handle:
                handle.write(json.dumps(row, default=str) + "\n")
        except Exception as exc:  # never affect the test
            with open(_OUT, "a") as handle:
                handle.write(json.dumps({"node": _state["node"], "capture_error": repr(exc)}) + "\n")
        return result

    L.run_engine = wrapped

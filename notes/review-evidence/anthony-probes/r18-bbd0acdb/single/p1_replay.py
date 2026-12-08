"""P1: replay the recorded real responses, unmodified, on recorded (v22/v20) and delivered (v24/v21) bytes.

Recorded responses are handed back strictly in order (same rule as replay_trace.py). For each call the
request the engine sends now is compared with the recorded request (model, max_tokens, system, user).
Per compile attempt: the first rejecting line (S0 compile_checked return False / S1 configure raise) and
the engine's own diagnostic (S0 compile_error / S1 compile_diagnostic).
"""
import copy, json, sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
import rlib


def instrument(module, slot, sink):
    if slot == "S0":
        cls = module.VerificationFSM
        original = cls.compile_checked

        def wrapped(self, *a, **k):
            self.compile_error = None
            result = original(self, *a, **k)
            sink.append({"result": result, "diagnostic": copy.deepcopy(getattr(self, "compile_error", None))})
            return result
        cls.compile_checked = wrapped
    else:
        cls = module.PrecisionProofs
        original = cls.configure

        def wrapped(self, *a, **k):
            try:
                result = original(self, *a, **k)
                sink.append({"result": "ok", "diagnostic": copy.deepcopy(getattr(self, "compile_diagnostic", None))})
                return result
            except Exception as exc:
                sink.append({"result": f"{type(exc).__name__}: {exc}", "diagnostic": copy.deepcopy(getattr(self, "compile_diagnostic", None))})
                raise
        cls.configure = wrapped


orig_load = rlib.load
SINK = []


def load_instrumented(version):
    module = orig_load(version)
    instrument(module, rlib.VERSIONS[version][0], SINK)
    return module


rlib.load = load_instrumented

for version in ("S0-v22", "S0-v24", "S1-v20", "S1-v21"):
    for task in rlib.GOALS:
        SINK.clear()
        r = rlib.run(version, task, strict_order=True)
        print("=" * 12, version, task, rlib.GOAL_NAME[task])
        for e in r.proxy.log:
            keep = {k: e.get(k) for k in ("n", "task", "model", "max_tokens", "source", "recorded_call", "finish", "same_model", "same_max_tokens", "same_system", "same_user", "user_diff") if k in e}
            keep["model"] = str(keep.get("model")).split("/")[-1]
            print("  call", json.dumps(keep))
        for i, attempt in enumerate(r.attempts):
            print(f"  compile attempt {i+1}:")
            for row in attempt[:6]:
                print("     ", " | ".join(map(str, row)))
        for i, d in enumerate(SINK):
            print(f"  diag {i+1}: result={d['result']} diagnostic={json.dumps(d['diagnostic'], default=str)[:420]}")
        print("  summary", json.dumps(rlib.summary(r), default=str))

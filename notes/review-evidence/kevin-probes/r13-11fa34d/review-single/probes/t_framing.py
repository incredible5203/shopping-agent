"""R13: inference responses without usable choices (provider error JSON / empty choices / null message),
first N inference requests only, TF6 3-product world. v15/v13 vs v16/v14."""
import copy, json
from types import SimpleNamespace
import lib13
from lib13 import A, MP
from harness import World, ScriptedModel, tf6_contract, run
A.update(lib13.load_prev())
SHAPES = {
    "error-json no choices": lambda p: {"error": {"code": 429, "message": "rate limited"}, "model": p["model"]},
    "choices=[]": lambda p: {"model": p["model"], "choices": [], "usage": {"cost": 0.0001, "prompt_tokens": 10, "completion_tokens": 0}},
    "message=null": lambda p: {"model": p["model"], "choices": [{"finish_reason": "stop", "message": None}], "usage": {"cost": 0.0001, "prompt_tokens": 10, "completion_tokens": 0}},
    "finish=error, no message": lambda p: {"model": p["model"], "choices": [{"finish_reason": "error"}], "usage": {"cost": 0.0001}},
}
class Bad(ScriptedModel):
    def __init__(self, *a, shape=None, n=1, **k):
        super().__init__(*a, **k); self.shape, self.n, self.bad = shape, n, 0
    def post(self, path, json_data=None):
        if path != "/environment/call" and self.bad < self.n:
            self.bad += 1; self.requests.append(copy.deepcopy(json_data)); return self.shape(json_data)
        return super().post(path, json_data)
for label, shape in SHAPES.items():
    for n in (1, 2, 3):
        row = []
        for slot in ("S0p", "S0", "S1p", "S1"):
            w = World()
            with MP():
                try:
                    r = run(w, Bad(w, tf6_contract(w), shape=shape, n=n), A[slot]); row.append(f"{slot}:{'B' if w.orders else '-'}{r.steps}/{r.inference}")
                except Exception as e:
                    row.append(f"{slot}:X({type(e).__name__})")
        print(f"{label:26} n={n} " + "  ".join(row))

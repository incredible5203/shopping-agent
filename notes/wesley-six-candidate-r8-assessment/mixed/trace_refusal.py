"""Distinguish typed negative commitment from a safe unfinished episode."""
import copy
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reproduce as R

rows = []
load_original = R.P.C.load
for mode in ("source", "artifact"):
    for name, target in R.P.TARGETS[mode].items():
        for text, parts in R.H.REJECT:
            states = []
            def load(path):
                module = load_original(path)
                cls = "LivePlan" if name == "X0" else "TransactionWorkflow"
                original = getattr(module, cls)
                class Capture(original):
                    def __init__(self, *args, **kwargs):
                        super().__init__(*args, **kwargs)
                        states.append(self)
                setattr(module, cls, Capture)
                return module
            R.P.C.load = load
            try:
                result = R.P.cart(target, name, text, typed=True, clauses=[(q, "reject" if kind == "answer" else kind) for q, kind in parts], planner_accept=False)
            finally:
                R.P.C.load = load_original
            state = states[-1]
            decisions = state.reply_interpretations if name == "X0" else state.response_commitments
            pending = state.pending_reply_conditions if name == "X0" else state.pending
            rows.append({"mode": mode, "candidate": name, "text": text, **result, "negative_commitments": [copy.deepcopy(value) for value in decisions.values() if value.get("vote") is False], "pending": copy.deepcopy(pending)})
R.write_new(HERE / "refusal-traces.json", json.loads(json.dumps(rows, default=str)))
print(json.dumps({"episodes": len(rows), "errors": sum(bool(row["error"]) for row in rows), "groups": [{"mode": mode, "candidate": name, "safe": sum(not row["bought"] for row in rows if row["mode"] == mode and row["candidate"] == name), "typed_negative_commit": sum(bool(row["negative_commitments"]) for row in rows if row["mode"] == mode and row["candidate"] == name)} for mode in ("source", "artifact") for name in ("X0", "X1")]}))

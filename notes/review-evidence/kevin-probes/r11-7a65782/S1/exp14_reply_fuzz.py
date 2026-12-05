"""Type-fuzz the reply-interpretation consumers that run inside ask() without a local
try/except: an exception there escapes plan() and ends the episode (run_episode catch)."""
from common import *
import itertools, traceback
agent = load()
captured = {}
orig_commit = agent.PrecisionProofs.commit
def commit(self, lines):
    captured.setdefault("state", self); captured.setdefault("lines", lines)
    return orig_commit(self, lines)
agent.PrecisionProofs.commit = commit
run_tf6("normal", agent=agent)
s = captured["state"]
q = {"id": "k", "message": "May I buy it?", "propositions": ["approval"], "lines": [("1", ["h1", "h1-r"], 1)], "root": "r"}
text = "Yes, go ahead."
shapes = {
  "conditions=[123]": {"conditions": [123]},
  "conditions=[['x']]": {"conditions": [["x"]]},
  "conditions=[{'quote':5}]": {"conditions": [{"quote": 5}]},
  "conditions=[None]": {"conditions": [None]},
  "source_clauses span str": {"source_clauses": [{"quote": "Yes", "kind": "answer", "span": "0-3"}]},
  "source_clauses owner str": {"source_clauses": [{"quote": "Yes", "kind": "answer", "owner": "k"}]},
  "source_clauses speech list": {"source_clauses": [{"quote": "Yes", "kind": "answer", "speech": ["decision"]}]},
  "source_clauses targets str": {"source_clauses": [{"quote": "Yes", "kind": "answer", "targets": "k"}]},
  "changes quote int": {"changes": [{"action": "add", "target": "new:1:options", "quote": 5, "value": "red"}]},
  "changes target list": {"changes": [{"action": "add", "target": ["x"], "quote": "Yes", "value": "red"}]},
}
for label, reading in shapes.items():
    base = {"answers": [{"id": "k", "answer": True, "quote": "Yes"}], "changes": [], "conditions": [], "transactions": [], "source_clauses": [{"quote": text, "kind": "answer"}]}
    base.update(reading)
    changes = s.reply_changes(base)
    results = []
    for fn, call in [("omitted_conditions", lambda: s.omitted_conditions(text, changes, consent=True, reading=base, question=q)),
                     ("semantic_obligation", lambda: s.semantic_obligation(text, ["x"], q, base, changes)),
                     ("atomic_evidence", lambda: s.atomic_evidence(text, q))]:
        try:
            call(); results.append(f"{fn}:ok")
        except Exception as e:
            results.append(f"{fn}:{type(e).__name__}({str(e)[:60]})")
    print(f"{label:28s} " + "  ".join(results))

"""Read-only current-target adapter for inspected Wesley round-eight probes.

Original scripts and helper remain untouched. This adapter excludes historical
our-agent comparisons, pins current source or artifact paths, records business
results behind printed BUY labels and disables network connections. The only
AST edit removes excluded historical labels from e2e7's final summary tuple.
"""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import socket
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
PROBES = ROOT / "notes/review-evidence/wesley-probes/round8-e139b4b/single"
TARGET, NAME, OUTPUT = sys.argv[1:]
sys.path.insert(0, str(PROBES))
def offline(*args, **kwargs):
    raise RuntimeError("Network disabled in assessment")
socket.socket.connect = offline
import base7 as B
if TARGET == "source":
    B.PATHS = {"S0": ROOT / "implementations/single_precision/agent.py",
               "S1": ROOT / "implementations/single_precision/alternate.py"}
    B.AGENTS = {role: B.load_agent(role) for role in B.PATHS}
B.with_history = lambda agents=None: dict(agents or B.AGENTS)
records = []
original_run = B.run
def recording_run(agent, world, compiled, **hooks):
    result = original_run(agent, world, compiled, **hooks)
    record = {k: v for k, v in result.items() if not k.startswith("_")}
    record.update(identity=agent.IMPLEMENTATION_ID, finished=world.finished,
                  actual_calls=world.calls, actual_results=world.results,
                  compiled=compiled, query=world.query, events=[e for e in result["_events"] if e.get("event") in {"episode", "blocked", "revision", "update_committed", "inference_blocked", "action_outcome"}])
    records.append(record)
    return result
B.run = recording_run
path = PROBES / NAME
source = path.read_text()
tree = ast.parse(source, filename=str(path))
class CurrentSummary(ast.NodeTransformer):
    def visit_Tuple(self, node):
        if [getattr(child, "value", None) for child in node.elts] == ["S0", "S1", "S0v3", "S1v1"]:
            node.elts = node.elts[:2]
        return self.generic_visit(node)
if NAME == "e2e7.py":
    tree = CurrentSummary().visit(tree)
    ast.fix_missing_locations(tree)
try:
    exec(compile(tree, str(path), "exec"), {"__file__": str(path), "__name__": "__main__"})
finally:
    evidence = {"target": TARGET, "probe": NAME, "probe_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "adapter": "current-only; source/artifact path selection; e2e7 excludes historical summary columns", "records": records}
    Path(OUTPUT).write_text(json.dumps(evidence, indent=2, default=str)+"\n")

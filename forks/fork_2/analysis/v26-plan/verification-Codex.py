"""Verify the scratch source and summarize the existing suites, excluding machine-specific timings."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
G = HERE.parent / "v25-build"
BUILDER = runpy.run_path("forks/fork_1/build_fork.py")
BUILDER["use_line"]("fork_2")
PIN = "3bcd9f4e0fd144fd3905eb4f9d7ab0b03c2ea121a1b11d8d34faf9422ff02df3"


def read(path):
    return json.loads(path.read_bytes())


def normalize(d, pin):
    if isinstance(d, list):
        return [normalize(v, pin) for v in d]
    if isinstance(d, dict):
        return {k: normalize(v, pin) for k,v in d.items() if k not in ("median_us", "max_us", "peak_bytes")}
    return PIN if d == pin else d


def verify(source, prefix):
    raw = source.read_bytes()
    text = raw.decode("utf-8")
    tree = ast.parse(text)
    pin = sha256(raw).hexdigest()
    assert len(raw) < 900000
    assert any(isinstance(n, ast.FunctionDef) and n.name == "agent_main" for n in tree.body)
    for check, arg in [("security",tree), ("dunder_strings",tree), ("explanatory_text",text), ("identities",text)]:
        assert not BUILDER[check](arg), check
    assert not BUILDER["new_identity"](tree)[0]
    def data(test):
        return read(prefix.with_name(prefix.name + "-" + test + ".json"))
    c = data("checks")
    assert c["source"] == pin
    active = [r for r in c["checks"] if not r["historical"]]
    assert len(active) == 49 and not any(r["exit"] or r["reported"] for r in active)
    def historical(summary):
        return {r["name"]: [r["exit"], r["last_line"]] for r in summary["checks"] if r["historical"]}
    history = historical(c)
    assert len(history) == 5 and history == historical(read(G / "checks-Codex.json"))
    for name, old in [("duties","duties"), ("holds","local-holds"), ("ind","independent")]:
        result = data(name)
        assert (result["independent"]["frozen"] if name=="ind" else result["source"]) == pin
        assert normalize(result, pin) == normalize(read(G / (old + "-Codex.json")), PIN), name
    return dict(sha256=pin, bytes=len(raw), room=899999-len(raw), static_findings=[],
                current_passed=len(active), historical=history, duties=data("duties")["passed"],
                holds=data("holds")["passed"], independent_equal=True,
                recovery=data("ind")["recovery"], pages=data("ind")["pages"][1]["cases"],
                resource_scenarios=len(data("ind")["resources"]["cases"]))


if __name__ == "__main__":
    print(json.dumps(verify(*map(Path,sys.argv[1:])), indent=2))

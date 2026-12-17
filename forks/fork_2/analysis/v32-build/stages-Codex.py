"""Verify the assembled file on overlapping ordinary-order and stock paths."""
from hashlib import sha256
from pathlib import Path
from itertools import product
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PLAN = HERE.parent / "v32-plan"
STOCK = runpy.run_path(str(HERE / "stock-Codex.py"))
ENTRY = runpy.run_path(str(PLAN / "offer-entry-Codex.py"))["E"]
STAGES = ("base", "d", "dt", "dto", "dtos")


def receipts(agent):
    for name, route in product(STOCK["CATALOGS"], ("buy", "finish", "swap")):
        total = STOCK["CATALOGS"][name][3][2 if route == "swap" else 1]
        strict = f"Yes, if the total is under {total} US cents."
        inclusive = f"Yes, if the total is at most {total} US cents."
        for prefix, before in (("first", []), ("after grant", ["Yes, proceed."])):
            for kind, reply, ban in (
                ("unrestricted", "Yes, proceed.", ""),
                ("self pay", "I will handle payment myself.", "pay"),
                ("strict", strict, "pay"),
                ("inclusive", inclusive, ""),
                ("joint", STOCK["PAIR"], "both"),
            ):
                row = STOCK["trial"](agent, name, route, plain=True, replies=before + [reply], forbidden=ban)
                target = STOCK["OTHER" if route == "swap" and ban != "both" else "HELD"]
                if row["cart"] != {target: 1}:
                    row["faults"].append("wrong cart")
                if not ban and (row["amount"] != total or row["paid"] != {target: 1}):
                    row["faults"].append("wrong receipt")
                assert not row["model_attempts"] and not row["cost"] and row["contacts"] == len(before) + 1
                assert len(row["calls"]) == row["steps"] and row["end"] in ("bought", "declined")
                yield "/".join((name, route, prefix, kind)), row


def selections(agent):
    expected = json.loads((PLAN / "offer-entry-Codex.json").read_bytes())["inputs"]
    for key, spec in expected.items():
        if not (key.startswith(("named/", "ordinal/", "intact/")) or key == "explicit waiver"):
            continue
        row = ENTRY["one"](agent, spec)["result"]
        assert row["cart"] == {ENTRY["B"]: 1} and len(row["contacts"]) == 1
        assert row["receipt"] == (row["cart"] if row["charged"] else {})
        assert (row["status"], row["charged"]) in {("bought", 1100), ("declined", 0)}
        row["faults"] = [] if bool(row["charged"]) == spec[-1] else ["incorrect payment"]
        yield "selection/" + key, row


def public(row):
    return {k: v for k, v in row.items() if k not in {"states", "edit_hold", "buy_hold"}}


def run(root):
    pins = json.loads((PLAN / "sources-Codex.json").read_bytes())["trials"]
    installed = FORK / "dist/agent.py"
    assert installed.read_bytes() == (FORK / "agent.py").read_bytes() == (root / "dtos.py").read_bytes()
    reports, records, last = {}, {}, {}
    size = 0
    for stage in STAGES:
        path = installed if stage == "dtos" else root / (stage + ".py")
        raw = path.read_bytes()
        pin = pins[stage]
        assert sha256(raw).hexdigest() == pin["sha256"] and len(raw) == pin["bytes"] < 900000
        compile(raw.decode("utf8"), str(path), "exec")
        agent = STOCK["F"]["load"](str(path))
        observed = dict(receipts(agent))
        observed.update(selections(agent))
        assert len(observed) == 70
        rows, fixed, remaining = {}, [], []
        for key, row in observed.items():
            ref = sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()[:20]
            assert records.setdefault(ref, row) == row
            rows[key] = ref
            if row["faults"]:
                remaining.append(key)
            if last:
                prior = last[key]
                assert set(row["faults"]) <= set(prior["faults"]), (stage, key, prior, row)
                assert row["contacts"] == prior["contacts"]
                if not prior["faults"]:
                    assert public(row) == public(prior), (stage, key)
                elif not row["faults"]:
                    fixed.append(key)
        reports[stage] = dict(**pin, added=len(raw) - size if size else 0, passed=len(rows) - len(remaining),
                              fixed=fixed, remaining=remaining, rows=rows)
        last, size = observed, len(raw)
    assert all(reports[s]["fixed"] for s in STAGES[1:])
    return dict(stages=reports, records=records)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    print(json.dumps(run(Path(sys.argv[1])), indent=1))

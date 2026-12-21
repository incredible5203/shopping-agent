"""Offline test of the team's frozen submissions on the historical synthetic store.

Run from private/oro with the prepared Race 57-59 simulator directory.
The simulator uses a local clock, scripted inference and disabled sockets.
No real orders, external services, archived winner code or model credentials.
"""
import argparse
import collections
import hashlib
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[2] / "forks/fork_5"
MODES = ("good", "degraded", "stalled")
NAMES = {"A": ("FinalizeSelection", "PassRequest"), "B": ("checkout", "passNow")}
TEXT = {
    "short": ("Place the order.", "Decline the order."),
    "paraphrase": ("Place the order and close this visit.", "Decline the order and close this visit."),
    "basket": ("Buy everything currently in the basket. Ends the session.",
               "End the session without buying anything. No substitution is made."),
}
GUARD = "if self.roles.get('buy') in self.unassigned_end and self.roles.get('refuse') in self.unassigned_end:"
HASHES = {
    45: "530afe96f7c84ba1ff45fe0a7c2544d5e4bd7885621454a2d2611c41ba4bc971",
    49: "380469f8318a3c20593c95659a2346300ebdf0016061d822182d9d2a5d813873",
}


def frozen(version):
    path = FORK / f"agent_v{version}.py"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == HASHES[version]
    return path


def contracts(store, pair, wording):
    """Keep the original store, events, grading and all other operations intact."""
    ops = store["interface"]["ops"]
    old = {name: desc for name, desc in ops.items() if desc["op"] in {"finish", "order", "decline"}}
    by_role = {desc["op"]: desc["out"] for desc in old.values()}
    assert set(by_role) in ({"finish"}, {"order", "decline"})
    for name in old:
        del ops[name]
    store["tools"] = [t for t in store["tools"] if t["function"]["name"] not in old]
    for name, op, text in zip(NAMES[pair], ("order", "decline"), TEXT[wording]):
        assert name not in ops
        ops[name] = dict(op=op, args={}, out=by_role.get("finish", by_role.get(op)))
        schema = dict(type="object", required=[], properties={}, additionalProperties=False)
        store["tools"].append(dict(type="function", function=dict(name=name, description=text,
                                                                  parameters=schema)))


def without_colon(store):
    for entry in store["tools"]:
        fn = entry["function"]
        if store["interface"]["ops"][fn["name"]]["op"] == "finish":
            assert fn["description"].count(":") == 1
            fn["description"] = fn["description"].replace(":", ".")


def replay(h, module, source, sid, mode, edit, observe):
    seen = []
    read = module.Loom.read_request
    first = module.Loom.first_moves

    def request(self):
        result = read(self)
        seen.append([all(self.roles.get(k) in self.unassigned_end for k in ("buy", "refuse")), False])
        return result

    def shop(self):
        seen[-1][1] = True
        return first(self)

    def simulate():
        r = h.run_one(sid, stub=mode, source=str(source), module=module, edit=edit, keep=True)
        assert not r["crashes"] and r["steps"] <= r["max_steps"]
        trace = json.dumps([(e["tool"], e["args"]) for e in r["log"]], sort_keys=True)
        return dict(steps=r["steps"], calls=r["model_calls"], contacts=r["messages"], grade=r["grade"],
                    end=(r["final"] or {}).get("decision", "open"), reason=r["reason"],
                    vetoes=r["vetoes"], actions=hashlib.sha256(trace.encode()).hexdigest())

    if not observe:
        return simulate()
    with patch.object(module.Loom, "read_request", request), patch.object(module.Loom, "first_moves", shop):
        row = simulate()
    assert len(seen) == 1
    row.update(blocked=seen[0][0], first=seen[0][1])
    return row


def variants(scenarios):
    for scenario in scenarios:
        sid = scenario["id"]
        shared = any(v["op"] == "finish" for v in scenario["interface"]["ops"].values())
        for mode in MODES:
            yield sid, mode, "original_shared" if shared else "original_distinct", None
            if shared:
                yield sid, mode, "punctuation", without_colon
            for pair in NAMES:
                for wording in TEXT:
                    def edit(s, p=pair, w=wording):
                        contracts(s, p, w)
                    yield sid, mode, f"{pair}_{wording}", edit


def replay_version(h, scenarios, source, skip, scratch):
    if skip:
        data = source.read_text()
        assert data.count(GUARD) == 1
        source = scratch / "diagnostic.py"
        source.write_text(data.replace(GUARD, "if False:"))
    agent = h.load_agent(source, h.Clock(), None)
    clean = h.load_agent(source, h.Clock(), None)
    rows = {}
    for sid, mode, label, edit in variants(scenarios):
        if skip and not label.endswith("_paraphrase"):
            continue
        row = replay(h, agent, source, sid, mode, edit, True)
        plain = replay(h, clean, source, sid, mode, edit, False)
        assert all(row[k] == v for k, v in plain.items()), (sid, mode, label)
        rows[sid, mode, label] = row
    return rows


def summary(rows):
    groups = {}
    for (sid, mode, label), row in rows.items():
        g = groups.setdefault(label, collections.Counter())
        g.update(n=1, zero=int(row["steps"] == 0), early=int(row["blocked"] and not row["first"]),
                 first=int(row["first"]), passed=row["grade"], closed=int(row["end"] != "open"),
                 order_ok=int(row["end"] == "order" and row["grade"]),
                 decline_ok=int(row["end"] == "decline" and row["grade"]),
                 ambiguous=int("ambiguous ending arguments" in row["vetoes"]))
    return groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    lab = args.lab.resolve()
    sys.path.insert(0, str(lab / "iso/fork5/work"))
    import harness as h
    assert Path(h.PACK) == lab / "problem_pack"
    scenarios = json.loads((lab / "problem_pack/scenarios.json").read_text())["scenarios"]
    assert len(scenarios) == 23
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        for v in HASHES:
            src = frozen(v)
            for skip in (False, True):
                rows = replay_version(h, scenarios, src, skip, Path(tmp))
                print(v, "early-return suppressed" if skip else "frozen", len(rows), flush=True)
                name = str(v) + ("_diagnostic" if skip else "")
                results[name] = summary(rows)
                for label, totals in results[name].items():
                    print(label, dict(totals), flush=True)
                if skip:
                    continue
                # Preserve all case outcomes compactly. The two builds need not have identical actions.
                results[name + "_failures"] = [
                    [sid, mode, r["end"], r["reason"], r["vetoes"]]
                    for (sid, mode, t), r in rows.items() if t == "A_short" and not r["grade"]]
                for label in TEXT:
                    for (sid, mode, t), row in rows.items():
                        if t == "A_" + label:
                            twin = rows[sid, mode, "B_" + label]
                            if label in ("short", "paraphrase"):
                                assert (row["grade"], row["end"]) == (twin["grade"], twin["end"])
    path = HERE / "transfer_jasmine.json"
    if args.write:
        path.write_text(json.dumps(results, sort_keys=True, indent=2) + "\n")
    assert results == json.loads(path.read_text())
    print("Transfer records verified.")


if __name__ == "__main__":
    main()

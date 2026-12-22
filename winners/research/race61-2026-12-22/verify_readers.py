"""Check isolated attribute readers against the pinned fork snapshots and race catalog.
Run this file with Python 3 from any directory. No agent entrypoint or external service is used.
"""
import __future__
import ast
import csv
import hashlib
import json
import lzma
import re
from collections import Counter
from pathlib import Path

base = Path(__file__).resolve().parent
repo = base.parents[2]
targets = {
    "train": (
        "forks/fork_2/agent_v97.py",
        "3564abb71e5964875887035e4e04e236b4f1ca60675567e527b0ef6266700288",
    ),
    "kite": (
        "forks/fork_4/agent_v83.py",
        "36baa0aa845d46ae12480a3dea3e8c262cc13f2b0c27ecc8b279e39ed6ae23a6",
    ),
}


def readers(src, sha):
    """Load just the named, checksum-pinned pure functions without agent imports."""
    data = (repo / src).read_bytes()
    assert hashlib.sha256(data).hexdigest() == sha
    body = ast.parse(data).body
    only = {
        "_amounts", "_note_words", "_add_stem", "_prefix_apart", "_same_amount",
        "_near_within", "_limits", "_scalar", "_fact_block",
    }
    parts = [n for n in body if isinstance(n, ast.FunctionDef) and n.name in only]
    env = {
        "_ia": isinstance, "_n": len, "_i": re.I,
        "_sub": re.sub, "_rxall": re.findall, "re": re,
    }
    for node in body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in ("NOTE_STOP", "LIMIT", "NUMBER"):
                env[name] = ast.literal_eval(node.value)
    code = compile(ast.Module(parts, []), src, "exec", flags=__future__.annotations.compiler_flag)
    exec(code, env)
    return env


def verify_results():
    with lzma.open(base / "results.csv.xz", "rt", encoding="utf-8", newline="") as file:
        field = {r["episode_id"]: r for r in csv.DictReader(file)}
    assert len(field) == 22860
    assert len({r["version_id"] for r in field.values()}) == 127
    attempts = Counter(r["task"] for r in field.values())
    passes = Counter(r["task"] for r in field.values() if r["paid_reward"] == "1")
    assert set(attempts.values()) == {254} and sum(passes.values()) == 2971
    with (base / "episodes.csv").open(encoding="utf-8-sig", newline="") as file:
        episodes = list(csv.DictReader(file))
    assert len({r["url"] for r in episodes}) == len(episodes) == 843
    by_run = {}
    for entry in episodes:
        row = field[entry["url"].split("/")[-2]]
        assert row["task"] == entry["task"] and row["validator"] == entry["validator"]
        assert bool(int(row["paid_reward"])) == (entry["verdict"] == "passed")
        run = entry["run"]
        if run in ("T1", "T2", "K1", "K2"):
            assert (row["name"], row["version"]) == (("train", "10") if run[0] == "T" else ("kite", "2"))
            by_run[entry["task"], run] = entry
    assert len(by_run) == 360
    with (base / "tasks.csv").open(encoding="utf-8-sig", newline="") as file:
        tasks = list(csv.DictReader(file))
    assert len(tasks) == len(attempts) == 90
    assert sum(bool(t["source"]) for t in tasks) == 50
    for t in tasks:
        key = t["task"]
        assert passes[key] == int(t["field_passes"])
        for agent, letter in (("train", "T"), ("kite", "K")):
            runs = [by_run[key, letter + n] for n in "12"]
            assert sum(r["verdict"] == "passed" for r in runs) == int(t[agent + "_passes"])
            for r in runs:
                assert t[r["run"]] == r["verdict"] + " / " + r["end"]
    assert sum(t["train_passes"] == t["kite_passes"] == "0" for t in tasks) == 72
    print("Verified 90 tasks, 843 feedback projections and 22,860 field results.")


CASES = [
    ("same", "0.032 gb", "32 mb", True),
    ("same", "0.128 gb", "128 mb", True),
    ("same", "1500 ml", "1.5 liters", True),
    ("same", "30.48 cm", "12 inches", True),
    ("same", "30 cm", "30 meters", False),
    ("same", "200 mb/s", "200 mb", False),
    ("same", "5v", "5 w", False),
    ("same", "35mm", "35 mm", True),
    ("same", "32gb", "32 gb", True),
    ("same", "7.98 kg", "7980 g", True),
    ("same", "3 pieces", "3pcs", True),
    ("limit", "at most 0.032 gb", "32 mb", True),
    ("limit", "at most 0.032 gb", "64MB", False),
    ("limit", "at least 0.128 gb", "32 mb", False),
    ("limit", "at least 10 m", "30 meters", True),
    ("limit", "at least 10 m", "30 cm", False),
    ("limit", "at most 35 mm", "35mm", True),
    ("limit", "at most 32 gb", "2 gb", True),
    ("limit", "at most 12 v", "1.5", True),
    ("limit", "at most 10 m", "30 meters", False),
    ("limit", "at least 4 gb", "2 gb", False),
]


def probe():
    with lzma.open(base / "products.jsonl.xz", "rt", encoding="utf-8") as file:
        products = [json.loads(line)["product"] for line in file]
    assert len(products) == 1928 and sum(len(o["item_attributes"]) for o in products) == 20674
    result = []
    for agent, version in targets.items():
        funcs = readers(*version)
        dropped = [o for o in products if funcs["_fact_block"](o) != o["item_attributes"]]
        assert len(dropped) == 8 and all(len(o["item_attributes"]) == 1 for o in dropped)
        print(agent, "single-field omissions", [o["id"] for o in dropped])
        for kind, a, b, expected in CASES:
            if kind == "same":
                left, right = (funcs["_amounts"](v)[0] for v in (a, b))
                got = funcs["_same_amount"](left, right)
            else:
                got = funcs["_near_within"](a, b)
            outcome = "unknown" if got is None else "match" if got == expected else "mismatch"
            result.append((agent, kind, a, b, str(expected), str(got), outcome))
    assert [r[1:] for r in result[:len(CASES)]] == [r[1:] for r in result[len(CASES):]]
    return result


if __name__ == "__main__":
    verify_results()
    rows = probe()
    with (base / "probe_results.csv").open("r", encoding="utf-8-sig", newline="") as file:
        assert list(csv.reader(file))[1:] == [list(r) for r in rows]
    print("Verified", len(rows), "isolated helper outcomes.")

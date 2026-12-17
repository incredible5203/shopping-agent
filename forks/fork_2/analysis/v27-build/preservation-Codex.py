"""Replay the five original v26 checks and compare both artifacts on both seed sets.

Run with Python -IB, a source path, a fresh scratch directory and the v25 paid
archive. Pass --reuse to audit existing output from the five original runners.
No requests are sent to a model or store service.
"""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PREV = runpy.run_path(str(HERE.parent / "v27-followup/preservation-Codex.py"))
OLD, FROZEN, G, V = (PREV[k] for k in ("OLD", "FROZEN", "G", "V"))
read, digest = PREV["read"], PREV["digest"]
CHECKS = ("guards", "decisions", "actions", "refusal", "variants")


def run_checks(source, scratch, paid):
    scratch.mkdir(parents=True, exist_ok=False)

    def launch(name):
        script = OLD / (name + "-Codex.py")
        with (scratch / (name + ".json")).open("xb") as file:
            subprocess.run([sys.executable, "-IB", script, source, paid], check=True,
                           stdout=file, env=dict(os.environ, TMPDIR=str(scratch)))

    with ThreadPoolExecutor(max_workers=len(CHECKS)) as pool:
        list(pool.map(launch, CHECKS))


def compare(source, scratch, paid, reuse=False):
    pins = read(HERE / "source-Codex.json")
    base, trial = pins["control"], pins["trials"]["actual"]
    paths = [(FROZEN, base), (source, trial)]
    for path, meta in paths:
        assert sha256(path.read_bytes()).hexdigest() == meta["sha256"]
        assert path.stat().st_size == meta["bytes"] < 900000
    if not reuse:
        run_checks(source, scratch, paid)
    matched, seeds = {}, []
    for family in CHECKS:
        old, new = read(OLD / (family + "-Codex.json")), read(scratch / (family + ".json"))
        for row, (path, meta) in zip((old, new), paths, strict=True):
            if family == "refusal":
                assert row.pop("candidate") == meta["sha256"]
                text = path.read_text()
                switch = "recover = self.advised_turn!=self.loop_calls"
                assert text.count(switch) == 1
                inverse = text.replace(switch, "recover = True")
                assert row.pop("ordinary_recovery") == sha256(inverse.encode()).hexdigest()
            else:
                assert row.pop("source") == meta["sha256"]
            if family == "variants":
                own = [int(meta["sha256"][:12], 16) + k for k in range(12)]
                assert own == row["synthetic_state_seeds"] and row["cases"] == list(V["CASES"])
                seeds.extend(own)
        if family == "variants":
            reports = old, new
            continue
        assert old == new, family
        if family == "guards":
            assert new["passed"] == new["cases"] == 184
            count = new["passed"]
        elif family == "decisions":
            assert new["legacy_equal"]
            assert new["baseline"] == sha256(PREV["D"]["BASE"].read_bytes()).hexdigest()
            historical = PREV["legacy"](source, old)
            historical["order"] = ["v26", "actual"]
            assert historical["original_all_equal_assertion_passes"] and not historical["changed"]
            endpoints = [dict(cell=s["cell"], identical=True, boundaries=s["boundaries"],
                              raw_controls=s["restrictions"], digest=digest(s)) for s in new["states"]]
            count = sum(r["boundaries"] for r in endpoints)
            assert count == 38 and sum(r["raw_controls"] for r in endpoints) == 60
        else:
            count = len(new["cases" if family == "refusal" else "results"])
        matched[family] = dict(identical=True, cases=count, digest=digest(new))

    seeds = sorted(set(seeds))
    assert len(seeds) == 24
    variants = []
    for index, info in enumerate(G["STATES"]):
        def play(path, report):
            module, captured = G["capture"](path, paid, info)
            pairs = {(s, case): V["experiment"](module, captured, s, case)
                     for s in seeds for case in V["CASES"]}
            own = [result for (s, _), result in pairs.items() if s in report["synthetic_state_seeds"]]
            assert report["states"][index] == dict(cell=info[0], trials=len(own),
                positions=sorted({x[0] for x in own}), comparisons=sum(x[1] for x in own),
                notes=sum(x[2] for x in own))
            assert report["trials"] == len(own) * len(G["STATES"]) == 264
            return list(pairs.values())

        before, after = play(FROZEN, reports[0]), play(source, reports[1])
        assert before == after, info[0]
        variants.append(dict(cell=info[0], identical=True, cases=len(before), digest=digest(before),
                             positions=sorted({x[0] for x in before}), comparisons=sum(x[1] for x in before),
                             notes=sum(x[2] for x in before)))
    total = sum(r["cases"] for r in variants)
    assert total == 528 and sha256(source.read_bytes()).hexdigest() == trial["sha256"]
    return dict(control=base, tested=trial, matched=matched, legacy=historical, decision_states=endpoints,
                identical_variant_pairs=total, seeds=seeds, variants=variants)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("source", "scratch", "paid"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--reuse", action="store_true")
    args = parser.parse_args()
    print(json.dumps(compare(args.source.resolve(), args.scratch.resolve(), args.paid.resolve(), args.reuse), indent=2))

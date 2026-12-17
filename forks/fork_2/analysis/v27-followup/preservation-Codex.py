"""From private/oro, pass a trial path, its check directory and the v25 paid root.

Compare v26's original fixtures directly. Keep the legacy all-equal failure
visible and run the original decision and restriction functions independently.
No test functions, assertions, expected outcomes or source files are replaced.
"""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "v26-build"
V = runpy.run_path(str(OLD / "variants-Codex.py"))
D = runpy.run_path(str(OLD / "decisions-Codex.py"))
G = V["G"]
FROZEN = HERE.parents[1] / "agent_v26.py"


def read(path):
    return json.loads(path.read_bytes())


def digest(rows):
    return sha256(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def legacy(source, reference):
    prior = D["legacy"](D["BASE"])
    old = D["legacy"](FROZEN)
    new = D["legacy"](source)
    assert old == prior and reference["legacy_equal"]
    assert old["untimed"] == reference["untimed_omissions"]
    assert old["independent"] == reference["independent"] == new["independent"]
    assert not new["independent"]["unsafe_writes"] and not new["independent"]["unverified_contacts"]
    stats = {}
    for family, expected in reference["legacy"].items():
        rows = old[family]
        stats[family] = dict(cases=len(rows), passed=sum(r["passed"] for r in rows),
                             unchanged_failures=[r["case"] for r in rows if not r["passed"]])
        assert stats[family] == expected and rows == new[family], family
    pairs = []
    for a, b in zip(old["untimed"], new["untimed"], strict=True):
        assert a["instruction"] == b["instruction"]
        pairs.append(dict(instruction=a["instruction"], changed=a != b,
                         choice_due=[a["due"], b["due"]], cart_writes=[a["writes"], b["writes"]],
                         endings=[a["outcome"], b["outcome"]]))
    return dict(original_all_equal_assertion_passes=(prior == new), unchanged=stats, independent=new["independent"],
                order=["v26", source.stem], omitted_controls=pairs, changed=sum(r["changed"] for r in pairs),
                purchases=[sum(r["endings"][i]=="bought" for r in pairs) for i in (0,1)],
                writes=[sum(r["cart_writes"][i] for r in pairs) for i in (0,1)])


def compare(source, directory, recorded):
    pins = read(HERE / "arms-Codex.json")
    assert source.stem in ("final", "selected", "guarded", "last", "quoted")
    base, trial = pins["control"], pins["arms"][source.stem]
    for path, meta in ((FROZEN, base), (source, trial)):
        assert sha256(path.read_bytes()).hexdigest() == meta["sha256"]
        assert path.stat().st_size == meta["bytes"] < 900000
    matched = {}
    for family in ("guards", "refusal", "actions"):
        original = read(OLD / (family+"-Codex.json"))
        tested = read(directory / (family+".json"))
        for row, path, meta in ((original, FROZEN, base), (tested, source, trial)):
            if family == "refusal":
                assert row.pop("candidate") == meta["sha256"]
                text = path.read_text()
                switch = "recover = self.advised_turn!=self.loop_calls"
                assert text.count(switch)==1
                inverse = text.replace(switch, "recover = True")
                assert row.pop("ordinary_recovery") == sha256(inverse.encode()).hexdigest()
            else:
                assert row.pop("source") == meta["sha256"]
        assert original == tested, family
        if family == "guards":
            assert tested["passed"] == tested["cases"] == 184
            count = tested["passed"]
        else:
            count = len(tested["cases" if family == "refusal" else "results"])
        matched[family] = dict(identical=True, cases=count, digest=digest(tested))

    expected = read(OLD / "decisions-Codex.json")
    assert expected["source"] == base["sha256"] and expected["baseline"] == sha256(D["BASE"].read_bytes()).hexdigest()
    changes = legacy(source, expected)
    batches = [read(OLD / "variants-Codex.json"), read(directory / "variants.json")]
    for report, meta in zip(batches, (base, trial), strict=True):
        assert report["source"] == meta["sha256"] and report["cases"] == list(V["CASES"])
        assert report["synthetic_state_seeds"] == [int(meta["sha256"][:12],16)+k for k in range(12)]
    seeds = sorted({s for r in batches for s in r["synthetic_state_seeds"]})
    assert len(seeds) == 24
    endpoints, variants = [], []
    for info, known in zip(G["STATES"], expected["states"], strict=True):
        assert info[0] == known["cell"]
        def play(path):
            module, captured = G["capture"](path, recorded, info)
            cases = [D["decision"](module, captured, row["test"]) for row in known["results"]]
            controls = D["raw_controls"](module, captured)
            assert dict(cell=info[0], boundaries=len(cases), restrictions=controls, results=cases) == known
            return [V["experiment"](module, captured, seed, case) for seed in seeds for case in V["CASES"]]
        before, after = play(FROZEN), play(source)
        assert before == after, info[0]
        endpoints.append(dict(cell=info[0], identical=True, boundaries=known["boundaries"],
                              raw_controls=known["restrictions"], digest=digest(known)))
        variants.append(dict(cell=info[0], identical=True, cases=len(before), digest=digest(before),
                             positions=sorted({x[0] for x in before}), comparisons=sum(x[1] for x in before),
                             notes=sum(x[2] for x in before)))
    return dict(control=base, tested=trial, matched=matched, legacy=changes, decision_states=endpoints,
                identical_variant_pairs=sum(r["cases"] for r in variants), seeds=seeds, variants=variants)


if __name__ == "__main__":
    print(json.dumps(compare(*(Path(p).resolve() for p in sys.argv[1:])), indent=2))

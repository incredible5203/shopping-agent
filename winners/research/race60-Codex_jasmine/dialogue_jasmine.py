"""Replay both team builds against the historical scripted dialogue designs.

Run from private/oro in the review commit, with the prepared simulator path.
The v50 study's imports intentionally check the then-current working v49 bytes.
"""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from transfer_jasmine import FORK, frozen


def main():
    directory = Path(sys.argv[1]).resolve()
    sys.path.insert(0, str(FORK / "analysis/v50-plan"))
    import shop50
    shop50.init(directory)
    harness = shop50.shop.f.store.h
    reference = shop50.packed("base-B.json.xz")
    proposal = shop50.packed("base-EF.json.xz")
    assert set(reference) == set(proposal) and len(reference) == 560
    results = {}
    for version in (45, 49):
        module = harness.load_agent(frozen(version), harness.Clock(), None)
        rows = {}
        for case, args in shop50.designs():
            reply = shop50.one(module, args)
            if version == 49:
                assert json.loads(json.dumps(reply)) == reference[case], case
            rows[case] = reply["result"]
        assert rows.keys() == reference.keys()
        results[version] = rows
    results["EF"] = {case: r["result"] for case, r in proposal.items()}
    for panel in ("normal", "short", "new"):
        keys = [k for k in reference if k.startswith(panel + "/")]
        pairs = Counter(tuple(results[v][k]["grade"] for v in results) for k in keys)
        print(panel, "merchandise (v45, v49, EF)", pairs)
        for v, rows in results.items():
            short = [rows[k] for k in keys if rows[k]["steps_allowed"] == 10]
            if short:
                assert len(short) == 64 and sum(r["grade"] for r in short) == 32
                assert all(r["contacts"] == 0 and r["end"] == "order" for r in short)
            print(v, "hits", sum(rows[k]["grade"] for k in keys), "contacts",
                  Counter(rows[k]["contacts"] for k in keys), "10-step cases", len(short))
    for k in ("normal/1/0/1/low/conflict/30/4/0", "normal/0/0/0/low/conflict/30/4/0"):
        print(k)
        for v, rows in results.items():
            print(v, {key: rows[k][key] for key in ("answer1", "answer2", "grade", "amount")})


if __name__ == "__main__":
    main()

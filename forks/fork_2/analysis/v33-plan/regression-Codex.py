"""Recheck the three comparison sets or the retained final set, including adverse histories."""
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "v32-plan"
FILES = "grid past compare endpoints reserve matrix paired gates build".split()
PLANS = dict(co=("sources",""), cop=("extended","-ext"), reop=("revised","-final"))


def read(name, folder=HERE):
    return json.loads((folder / (name+"-Codex.json")).read_bytes())


def check(arm, docs):
    name, suffix = PLANS[arm]
    pins = read(name)["trials"]
    pos = pins[arm]
    hashes = {k:v["sha256"] for k,v in pins.items()}
    keys = set(pins)
    grid = docs["grid"]
    trials = keys - (set(read("sources")["trials"]) if arm == "cop" else {"base"})
    assert grid["trials"] == {k:hashes[k] for k in trials}
    assert docs["past"]["trials"] == {arm:hashes[arm]}
    for group in ("grid", "past"):
        record = docs[group]
        assert record["control"] == hashes["base"]
        prior = read(group, OLD)["results"]
        assert record["results"].keys() == prior.keys()
        for v, result in record["results"].items():
            assert len(result["rows_sha256"]) == 64
            assert not any(e["changes"] or e["win"] for e in result["exceptions"])
            assert len(result["exceptions"]) == {"v24":6,"v25":2}.get(v,0)
            for table, ref in [(result["totals"],prior[v]["totals"])] + [
                    (row,prior[v]["groups"][k]) for k,row in result["groups"].items()]:
                assert set(table) == {"control"} | set(record["trials"])
                assert all(row == ref["dtos"] for row in table.values())
    live = grid["results"]["v29"]["totals"]["control"]
    assert [live[k] for k in ("complete","wins","changed","requests","actions","contacts")] == [74,51,0,1392,2569,204]
    older = docs["past"]["results"].values()
    total = {k:sum(r["totals"][arm][k] for r in older) for k in
             ("cases","complete","wins","repeated_wins","changed","changed_wins")}
    assert list(total.values()) == [296,288,201,68,0,0]
    matrix = docs["matrix"]
    assert all(matrix["v%d_reproduced"%v] for v in range(29,33))
    assert matrix["arms"].keys() == keys
    base = matrix["arms"]["base"]["groups"]
    assert len(base) == 49
    assert [sum(g[k] for g in base.values()) for k in ("cases","before","after")] == [4156,3159,3159]
    cmp, end, res = (docs[k]["arms"] for k in ("compare","endpoints","reserve"))
    assert docs["compare"]["pins"] == docs["endpoints"]["pins"] == hashes
    assert set(cmp) == set(end) == keys
    common = set(cmp[arm])
    assert cmp["base"].keys() - common == {"mixed","compound"}
    assert [sum(cmp[arm][k][f] for k in common) for f in ("cases","passed")] == [469,252]
    assert [sum(g[k] for g in end[arm].values()) for k in ("cases","after")] == [372,239]
    assert end[arm]["targeted"]["after"] == 112
    for key, pin in hashes.items():
        row = matrix["arms"][key]
        assert row["sha256"] == pin and row["groups"] == base and not any(row["flags"].values())
        assert end[key] == end["base"]
        if key != "base":
            assert cmp[key] == {n:cmp["base"][n] for n in common}
        assert res[key] == dict(res["base"], sha256=pin)
        assert (res[key]["cases"],res[key]["orders"]) == (192,50)
    paired = docs["paired"]
    assert paired["working"] == hashes["base"] and paired["prior"]["tested"] == hashes[arm]
    assert paired["prior"]["results"] == read("paired-dtos", OLD)["prior"]["results"]
    assert len(paired["seeds"]) == len(set(paired["seeds"])) == 36
    assert sum(p["identical"] for p in paired["paired"].values()) == 792
    b,g = docs["build"], docs["gates"]
    assert b["artifact_sha256"] == g["sha256"] == hashes[arm]
    assert b["source_bytes"] == b["artifact_bytes"] == g["bytes"] == pos["bytes"] < 900000
    assert b["ok"] and b["similarity_ok"] and b["size_ok"] and b["agent_main"]
    assert not any(b[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))
    old = read("gates-dtos", OLD)
    assert g == dict(old, team=g["team"], **pos)
    assert g["team"][0].startswith("artifact "+hashes[arm]+" ") and g["team"][-1] == "worst 0"
    assert (g["current_passed"],g["duties"],g["holds"]) == (49,67,56)
    assert g["independent_equal"] and g["transport_equal"] and not g["static_findings"]
    r = g["recovery"]
    assert r["cases"] == 672 and r["orders"] == 156 and not any(r[k] for k in (
        "invalid_or_unfinished","changed_call_traces","new_orders","lost_orders","switched_orders"))
    return dict(selected=pos, sources=len(pins), v29_trials=sorted(trials), v29=live, older=total,
                matching_groups=len(base), common_cases=469, endpoints=372, reserves=192, paired=792,
                comparisons=b["compared"], worst=b["similarity_worst_unpublished"], team=g["team"])


def report(arm, work=None):
    suffix = PLANS[arm][1]
    paths = {f:(work/(f+suffix+".json") if work else HERE/(f+"-final-Codex.json")) for f in FILES}
    data = {k:p.read_bytes() for k,p in paths.items()}
    return dict(check(arm, {k:json.loads(v) for k,v in data.items()}),
                files={k:sha256(v).hexdigest() for k,v in data.items()})


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    if len(sys.argv) > 1:
        results = {arm:report(arm,Path(sys.argv[1])) for arm in PLANS}
    else:
        results = read("regression")
        assert results["reop"] == report("reop")
    print(json.dumps(results,indent=1))

"""Verify the stored evidence against the exact staged or installed files."""
from hashlib import sha256
from pathlib import Path
import json,sys

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
def read(name,root=HERE):
    return json.loads((root/(name+"-Codex.json")).read_bytes())


def check(path,pin):
    data=path.read_bytes()
    assert len(data)==pin["bytes"] and sha256(data).hexdigest()==pin["sha256"],path
    assert pin["room"]==899999-len(data)


def audit(work,installed):
    src=read("source")
    pins=src["trials"]
    roles=("base","lean","odank","compact","combined")
    for k in roles:
        check(work/(k+".py"),pins[k])
    check(FORK/"agent_v27.py",src["frozen"])
    active="combined" if installed else "base"
    for file in ("agent.py","dist/agent.py"):
        check(FORK/file,pins[active])
    if installed:
        build=read("build")
        assert build["ok"] and build["artifact_sha256"]==pins[active]["sha256"]
        assert build["source_bytes"]==build["artifact_bytes"]==pins[active]["bytes"]
    common=sum(r["saved"] for r in src["common"].values())
    assert common==pins["base"]["bytes"]-pins["lean"]["bytes"]==9293
    assert src["checkout_saved"]+common==src["saved_from_expanded"]==9611
    assert src["net_from_base"]==6373 and len(src["identical"])==4
    first,final=read("independent-reductions"),read("independent")
    for k in roles:
        assert final["sources"][k]["sha256"]==pins[k]["sha256"]
        assert final["sources"][k]["functions"]==1243 and final["offline"][k]["cases"]==112
        if k!="combined":
            for section in ("sources","offline"):
                assert first[section][k]==final[section][k]
    for a,b in (("base","lean"),("compact","combined")):
        for field in ("ast","bytecode","code_objects"):
            assert final["sources"][a][field]==final["sources"][b][field]
    for k in ("combined","lean"):
        failure=read("rejected")[k]
        assert len(failure["units"])==20 and failure["accepted_sha256"]==pins[k]["sha256"]
        gate=read(k+"-gates")
        assert gate["sha256"]==pins[k]["sha256"] and gate["bytes"]==pins[k]["bytes"]
        assert gate["team"][-1]=="worst 0" and gate["team"][0].startswith("artifact "+gate["sha256"]+" ")
        reference=read("verification",HERE.parent/"v28-build")
        for field in ("static_findings","current_passed","historical","duties","holds","independent_equal",
                      "recovery","pages","resource_scenarios","transport_equal"):
            assert gate[field]==reference[field],(k,field)
    compact=read("compact-authority-check")
    assert compact["expanded"]==pins["odank"]["sha256"] and compact["compact"]==pins["compact"]["sha256"]
    assert compact["differences"]==0 and all(r["negative_changes"] for r in compact["probes"].values())
    assert sum(r["rows"] for r in compact["probes"].values())==7193
    assert sum(r["rows"] for r in compact["comparisons"].values())==970
    wider=read("endpoints")
    assert wider["candidate"]==pins["combined"]["sha256"] and wider["control"]==pins["base"]["sha256"]
    assert wider["groups"].keys()==compact["comparisons"].keys()
    for k,item in wider["groups"].items():
        assert item["after_digest"]==compact["comparisons"][k]["sha256"]
        assert item["after"]==compact["comparisons"][k]["passed"]
        assert not item["losses"] and not item["changed_success"] and not item["increases"]
    study=read("interactions")
    assert study["pins"]=={k:pins[k]["sha256"] for k in roles}
    runtime=read("runtime")
    assert runtime["pins"]==study["pins"]
    expected=read("reserve",HERE.parent/"v28-followup")["runtime"]
    expected.pop("timing")
    assert runtime["limits"]==expected
    routes=read("routes")
    assert routes["base"]==routes["lean"]
    assert routes["odank"]==routes["compact"]==routes["combined"]
    assert routes["base"]["preserved"]==routes["combined"]["preserved"]
    for group in runtime["groups"].values():
        for field in ("steps","edits","purchases"):
            assert group["base"][field]==group["lean"][field]
            assert group["odank"][field]==group["compact"][field]==group["combined"][field]
    for group in (("base","lean"),("odank","compact","combined")):
        for field in (study["full_digests"],{k:final["offline"][k]["trace_sha256"] for k in roles}):
            assert len({field[k] for k in group})==1
    assert sum(study["prior"].values())==698 and len(study["fixed"])==13 and study["dispatch_equal"]
    assert sum(g["before"]["cases"] for g in study["groups"].values())==1225
    for name,row in study["groups"].items():
        a,b=row["before"],row["after"]
        assert b["passed"]>=a["passed"] and a["valid_units"]==b["valid_units"]
        assert b["unauthorized"]<=a["unauthorized"] and b["prohibited_edits"]<=a["prohibited_edits"]
        assert all(b[k]<=a[k] for k in ("contacts","steps","attempts","edits","cents"))
        assert not any(b.get(k,0) for k in ("loss","changed_success"))
        assert b.get("contact_difference",0)==int(name=="extra_initial")
    change,=study["contact_changes"]
    assert change["case"]=="roles/ask/finish" and change["after"]["calls"]==["end_without_buying"]
    assert change["before"]["calls"]==["message p-c00002","checkout 0"] and change["after"]["correct"]
    for name,a,b in (("threshold",62,124),("full_loop",25,32),("live",7,9)):
        row=study[name]
        assert (row["before"],row["after"])==(a,b) and not row["changed_success"] and not row["increases"]
    pair=read("paired")
    assert pair["working"]==pins["base"]["sha256"] and pair["prior"]["tested"]==pins["combined"]["sha256"]
    assert pair["prior"]["results"]==read("preservation",HERE.parent/"v28-build")["results"]
    assert len(pair["seeds"])==36 and sum(r["identical"] for r in pair["paired"].values())==792
    replay=read("replay")
    assert replay["trials"]==study["pins"] and replay["control"]==src["frozen"]["sha256"]
    ref=read("replay",HERE.parent/"v28-authority")
    assert set(replay["results"])==set(ref["results"])=={"v24","v25","v26","v27"}
    for version,row in replay["results"].items():
        expected=ref["results"][version]
        assert row["exceptions"]==expected["exceptions"] and row["rows_sha256"]==expected["rows_sha256"],version
        for label in ("control",*roles):
            assert row["totals"][label]==expected["totals"]["control"]
            for key,cell in row["groups"].items():
                assert cell[label]==expected["groups"][key]["control"]
    totals={k:sum(r["totals"]["combined"][k] for r in replay["results"].values())
            for k in ("cases","complete","wins","repeated_wins","requests","actions","credited_positions","changed")}
    assert (totals["cases"],totals["complete"],totals["wins"],totals["changed"])==(296,288,201,0)
    primary={n:[study["groups"][n][s]["unauthorized"] for s in ("before","after")] for n in ("independent","revision")}
    assert primary=={"independent":[58,12],"revision":[72,12]}
    return dict(verified="installed" if installed else "before installation",candidate=pins["combined"],
                baseline_saved=common,checkout_saved=src["checkout_saved"],actions=totals,unauthorized=primary,
                residual_interviews=study["live"]["cases"]-study["live"]["after"],
                remaining_expectation_misses=sum(r["rows"]-r["passed"] for r in compact["comparisons"].values()),
                historical_suites=list(reference["historical"]),release_ready=False)


if __name__=="__main__":
    if not __debug__ or len(sys.argv)!=3 or sys.argv[2] not in ("staged","installed"):
        raise SystemExit("Use python3 -IB audit-Codex.py <scratch sources> staged|installed")
    print(json.dumps(audit(Path(sys.argv[1]),sys.argv[2]=="installed"),indent=2))

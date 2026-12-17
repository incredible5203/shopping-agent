"""Reconstruct the exact trials, verify their boundaries and audit the committed results."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json,runpy,sys

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"sources-Codex.py"))
PIN,FORK=S["PIN"],S["FORK"]
FINAL="1c3083ead580864f935b212d412f9844e9e4aa63297c94bc016b30492e8ece4c"
read=lambda k:json.loads((HERE/(k+"-Codex.json")).read_bytes())


def sources():
    manifest=read("sources")
    pins=manifest["trials"]
    assert len(pins)==16 and pins["dtos"]==dict(bytes=899817,sha256=FINAL,room=182)
    assert pins["base"]["sha256"]==PIN==read("../v31-build/history")["installed"]
    frozen=json.loads((FORK/"agent_v30.json").read_bytes())["artifact"]["sha256"]
    assert frozen==S["SOURCE"]["FROZEN"]==sha256((FORK/"agent_v30.py").read_bytes()).hexdigest()
    if "--current" in sys.argv:
        for path in ("agent.py","dist/agent.py"):
            assert sha256((FORK/path).read_bytes()).hexdigest()==PIN
    with TemporaryDirectory() as work:
        root=Path(work)/"trials"
        assert manifest==S["generate"](root)
        assert read("screen")==S["generate"](Path(work)/"screen",screen=True)
        structure=runpy.run_path(str(HERE/"structure-Codex.py"))["main"](root)
        assert json.loads(json.dumps(structure))==read("structure")
    return pins


def outcomes():
    original=runpy.run_path(str(HERE.parent/"v30-plan/audit-Codex.py"))["history"]()
    singles=read("singles")
    assert len(singles["episodes"])==60 and singles["classes"]["correct"]==46
    assert singles["stock"]["credited"]["alternative_seen"]==8
    assert singles["stock"]["missed"]["ruled_out_only_positive"]==6
    probe=read("decisions")
    assert probe["dtos"]==FINAL and probe["control"]==PIN and len(probe["episodes"])==12
    traces={(r["cell"],r["task"]):r["decisions"] for r in probe["episodes"]}
    bad=[r for r in singles["episodes"] if r["grade"]=="not_the_best_option"]
    assert len(bad)==4
    for r in bad:
        rows=traces[r["cell"],r["task"]]
        assert rows[-1]["objective"]=="cheapest" and rows[-1]["action"]=="submit_purchase"
        if r["event"]=="stock":assert r["paid"]==rows[-1]["lowest"]
        else:
            assert r["paid"]==4290 and rows[-1]["lowest"]==2290
            assert rows[-3]["step"]==35 and rows[-3]["lines"][0]["proof"]
    history=read("history")
    assert history["dtos"]==FINAL and history["control"]==PIN and history["exact"]==74
    assert history["counts"]==dict(fresh_offer=3,verified_selection_gate=1,restriction_restored=0,
        delivered_reply=204,instruction_read=204,condition_parse=0,condition_set=0,new_hold=0,stock_stop=0)
    assert history["totals"]==read("../v31-build/history")["totals"]
    return original


def check(g):
    assert not any(g.get(k) for k in ("losses","changed_success","contacts","charged_more","edits",
                    "changed_wins","different_messages","invalid_edit","changed_cart","increased"))
    assert set(g.get("more",[]))<=set(g["gains"])


def receipts(pins):
    table={}
    groups={
        "panels":{"denial":(128,100,120),"amount":(104,92,100),"entry":(18,16,18)},
        "prior":{"denial":(106,94,102),"terms":(288,268,284),"prior":(46,44,46),"loops":(15,15,15),
                 "late":(14,14,14),"properties":(152,116,128),"entry":(24,24,24),"units":(12,12,12)},
        "interaction":{"joint":(64,58,60),"combined":(28,16,26),"receipts":(144,128,128),
                       "amounts":(46,44,46),"authority":(68,60,60)}}
    for report,expect in groups.items():
        raw=read(report)["arms"]
        assert raw.keys()==(set(pins) if report!="prior" else {"base","dto","dtos"})
        for arm,tests in raw.items():
            for n,g in tests.items():
                check(g)
                assert g["passed"]==raw["base"][n]["passed"]+len(g["gains"])
        for n,counts in expect.items():
            assert counts==(raw["dtos"][n]["cases"],raw["base"][n]["passed"],raw["dtos"][n]["passed"])
        if report=="interaction":
            extra=set(raw["dtos"])-set(expect)
            assert sum(raw["dtos"][n]["cases"] for n in extra)==404
            assert all(raw["base"][n]==raw["dtos"][n] for n in extra)
        if report=="panels":
            for arm,tests in raw.items():
                assert tests["denial"]["passed"]==100+16*("d" in arm)+4*("t" in arm)
                assert tests["amount"]["passed"]==92+4*("o" in arm)+4*("t" in arm)
                assert tests["entry"]["passed"]==16+("d" in arm)+("t" in arm)
        table[report]=expect
    for name,counts in {"intake":(268,148,252),"intake-entry":(28,16,28),"offer-store":(196,108,184),
                        "offer-entry":(28,24,28),"offer-tight":(15,9,15)}.items():
        raw=read(name)
        arms=raw["arms"]
        assert (arms["dtos"]["cases"],arms["base"]["passed"],arms["dtos"]["passed"])==counts
        for arm in set(arms)&{"d","t","trial","dt","dto","dtos"}:check(arms[arm])
        table[name]=counts
        if name=="intake":
            assert [len(arms[a]["unsafe"]) for a in ("base","d","t","dtos")]==[120,72,64,16]
            assert len(arms["stop"]["lost_edits"])==52 and len(arms["unscoped"]["losses"])==44
            for arm in ("base","d","t","dt","dto","dtos"):
                assert arms[arm]["pin"]==pins[arm]["sha256"]
                rows=[raw["legend"][key] for key in arms[arm]["rows"].values()]
                assert sum(r["steps"] for r in rows)==1154 and sum(len(r["contacts"]) for r in rows)==460
                assert sum(r["correct"] and r["authorized"] for r in rows)==140
        if name=="intake-entry":
            assert len(raw["swaps"])==3 and len(arms["dtos"]["more"])==8
        if name=="offer-store":
            assert len(arms["broad"]["losses"])==8 and len(arms["sticky"]["losses"])==24
            assert len(arms["dtos"]["unsafe"])==12 and len(raw["revision"]["dtos"])==12
            assert sum(raw["legend"][k]["correct"] for k in raw["revision"]["dtos"].values())==8
    context=read("context")["arms"]
    for stage in ("screen","sources"):
        for n in ("base","d","t","dt","dto","dtos"):
            r=context[stage+"/"+n]
            assert r["pin"]==read(stage)["trials"][n]["sha256"]
            if stage=="sources":check(r)
    assert len(context["screen/dtos"]["losses"])==32
    assert [context[k]["passed"] for k in ("sources/base","screen/dtos","sources/dtos")]==[34,24,48]
    table["context"]=(56,34,48)
    return table


def checks(pins):
    assert runpy.run_path(str(HERE/"basket-check-Codex.py"))["check"]()==read("basket-check")
    basket=read("basket-stores")["trial"]
    assert len(basket["won"])==len(basket["lost"])==4
    budget=read("basket-limit")
    assert [(budget[k]["passed"],budget[k]["unsafe"]) for k in ("base","tight","broad","retained")]==[
        (40,6),(42,10),(30,20),(44,8)]
    final=read("basket-final")
    for n,r in final.items():
        assert r["sha256"]==pins[n]["sha256"] and r["observed"]==final["base"]["observed"]
        assert r["current"]==final["base"]["current"] and r["over_limit"]==6
        assert list(r["overcharge"].values())==[2401,2401]
    stock=read("stock-joint")
    for label,repairs,left in (("prior",4,4),("fresh",54,51)):
        item=stock[label]
        assert not item["interactions"] and item["pins"]["dtos"]["sha256"]==FINAL
        stats=item["stats"]
        assert stats["base"]==stats["dto"] and stats["s"]==stats["dtos"]
        r=stats["dtos"]
        assert (r["fixed"],r["unresolved"])==(repairs,left)
        assert not any(r[k] for k in ("added","lost","max_extra_steps","max_extra_contacts"))
    assert len(read("stock-history")["rows"])==16
    return dict(basket=read("basket-check")["first_edit_grades"],budget_over_limit=6,
                stock_fixed=[4,54],stock_remaining=[4,51])


def regression(pins):
    grid=read("grid")
    totals=grid["results"]["v29"]["totals"]
    assert set(totals)=={"control"}|set(pins)-{"base"}
    assert all(v==totals["control"] for v in totals.values())
    assert [totals["control"][k] for k in ("complete","wins","changed","contacts","requests","actions")]==[74,51,0,204,1392,2569]
    past=read("past")["results"]
    for v in past.values():
        assert v["totals"]["dtos"]==v["totals"]["control"]==v["totals"]["dto"]
        assert not any(x["changes"] or x["win"] for x in v["exceptions"])
    assert [sum(r["totals"]["dtos"][k] for r in past.values()) for k in ("cases","complete","wins","repeated_wins","changed")]==[296,288,201,68,0]
    matrix=read("matrix")
    base=matrix["arms"]["base"]["groups"]
    assert matrix["v29_reproduced"] and matrix["v30_reproduced"] and matrix["v31_reproduced"] and len(base)==49
    assert [sum(g[k] for g in matrix["arms"]["dtos"]["groups"].values()) for k in ("cases","before","after")]==[4156,3135,3159]
    cmp,end,res=[read(stem)["arms"] for stem in ("compare","endpoints","reserve")]
    common=cmp["dtos"].keys()
    assert cmp["base"].keys()-common=={"mixed","compound"}
    assert sum(cmp["base"][k]["cases"] for k in common)==469
    assert [sum(cmp[arm][k]["passed"] for k in common) for arm in ("base","dtos")]==[252,252]
    for k,p in pins.items():
        row=matrix["arms"][k]
        assert row["sha256"]==p["sha256"] and row["flags"]==dict(gains=24*int("d" in k),losses=0,
                    changed_success=0,increases=0,changed_contacts=0)
        if k!="base":assert grid["trials"][k]==p["sha256"]
        assert end[k]==end["base"]
        assert sum(len(v["gain"]) for v in cmp[k].values())==0
        assert all(not any(v[j] for j in ("loss","changed_valid_order","more","contact_change","invalid"))
                   for v in cmp[k].values())
        assert res[k]["orders"]==50 and res[k]["cases"]==192 and res[k]["signature"]==res["base"]["signature"]
    assert end["dtos"]["targeted"]["after"]==112
    paired=read("paired-dtos")
    assert paired["working"]==PIN and sum(r["identical"] for r in paired["paired"].values())==792
    gates,build=read("gates-dtos"),read("build-dtos")
    assert build["artifact_sha256"]==FINAL==gates["sha256"]==paired["prior"]["tested"]
    assert build["ok"] and build["similarity_ok"] and not gates["static_findings"] and gates["independent_equal"]
    assert (gates["current_passed"],gates["duties"],gates["holds"])==(49,67,56)
    assert gates["historical"]==read("../v31-plan/gates")["historical"] and gates["transport_equal"]
    r=gates["recovery"]
    assert r["cases"]==672 and r["orders"]==156 and not any(r[k] for k in
        ("invalid_or_unfinished","changed_call_traces","new_orders","lost_orders","switched_orders"))
    return totals["dtos"]


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    pins=sources()
    reports=dict(control=PIN,trial=pins["dtos"],outcomes=outcomes(),panels_cases_before_after=receipts(pins),
                 stores=checks(pins),archive=regression(pins))
    records={p.stem:sha256(p.read_bytes()).hexdigest() for p in sorted(HERE.glob("*-Codex.json")) if p.name!="audit-Codex.json"}
    print(json.dumps(dict(**reports,records=records,scope="Revised DTOS for development only. Release blocked."),indent=1))

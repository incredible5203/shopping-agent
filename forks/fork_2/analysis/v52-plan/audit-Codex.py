"""Verify the development decision separately from the intentionally failing release check."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json, sys, runpy, tempfile

HERE=Path(__file__).resolve().parent
F=Path("forks/fork_2")
A=F/"analysis"
OLD=A/"v51-plan"
SHA="6b740174b35e234b89927021e1f383bae91fbc212053003d7befc6ecb4a0e163"
read=lambda name,folder=HERE:json.loads((folder/(name+"-Codex.json")).read_bytes())
H=lambda o:sha256(json.dumps(o,sort_keys=True).encode()).hexdigest()


def sources():
    m=read("sources")
    generator=runpy.run_path(str(HERE/"trials-Codex.py"))
    with tempfile.TemporaryDirectory() as work:
        path=Path(work)/"arms"
        actual=generator["main"](path,"--working" in sys.argv)
        assert json.loads(json.dumps(actual))==m
        for flag in ("first","second"):
            obj=read(flag+"-sources")
            assert obj["revision"]==m["revision"]
            for key in ("base","u51","room"):assert obj["trials"][key]==m["trials"][key]
            text=(path/"room.py").read_text()
            for key in ("a","b","ab"):
                trial=text
                for part in key:trial=generator["final"](trial,part,flag=="first",flag=="second")
                assert sha256(trial.encode()).hexdigest()==obj["trials"][key]["sha256"]
    assert m["trials"]["ab"]==dict(bytes=898931,room=1068,sha256=SHA)
    assert m["layout"]["saved"]==2800
    gate=read("gates")
    builder=read("build")
    assert builder["artifact_sha256"]==gate["sha256"]==SHA
    assert builder["ok"] and builder["size_ok"] and builder["artifact_bytes"]==gate["bytes"]==898931
    assert not builder["security_faults"] and not builder["identity_findings"] and not builder["explanatory_text"]
    assert builder["compared"]>=75 and max(builder["similarity_worst_unpublished"].values())<=.98
    assert gate["team"][-1]=="worst 0" and not gate["static_findings"] and gate["current_passed"]==49
    before=read("gates",A/"v51-build")
    for k in ("duties","holds","independent_equal","transport_equal","recovery","pages","historical","resource_scenarios"):
        assert gate[k]==before[k],k
    return dict(control=m["trials"]["u51"],trial=m["trials"]["ab"],methods=m["scope"]["ab"]["count"],
                comparisons=builder["compared"],current=gate["current_passed"])


def shops():
    d=read("stores")
    r=d["summary"]
    rows=d["rows"]["u51"]
    assert read("first-stores")["summary"]["u51"]["digest"]==r["u51"]["digest"]
    assert len(read("first-stores")["summary"]["ab"]["delta"]["more"])==8
    assert read("second-stores")["summary"]==r
    for arm in r:
        assert H(rows|d["rows"][arm])==r[arm]["digest"]
    assert r["u51"]==r["room"]==r["b"]
    assert len(rows)==320 and r["u51"]["counts"]["unauthorized"]==100
    assert r["ab"]["counts"].get("unauthorized",0)==0
    assert r["a"]["delta"]["gain"]==r["ab"]["delta"]["gain"]==r["a"]["delta"]["more"]
    assert len(r["ab"]["delta"]["gain"])==100
    assert all(not v for k,v in r["ab"]["delta"].items() if k!="gain")
    assert set(r["ab"]["delta"]["gain"])==set(d["rows"]["ab"])
    for k,z in d["rows"]["ab"].items():
        v=rows[k]
        assert v["errors"]==["unauthorized"] and not z["errors"] and not z["allowed"]
        assert v["calls"][:-1]==z["calls"][:-1] and v["ending"]=="bought" and z["ending"]=="declined"
        assert v["bills"] and not z["bills"] and v["cart"]==z["cart"]==v["expected"]
        assert v["cost"]==z["cost"] and v["models"]==z["models"] and v["history"]==z["history"]
    for c in r["ab"]["by_world"].values():
        assert c["histories"]==64 and c["correct"]==60 and c["miss"]==4 and c["valid"]==24
    routes=read("routes")
    v=routes["versions"]
    assert v["control"]["loop"]==v["final"]["loop"] and isinstance(v["second"]["loop"],str)
    assert routes["graph"]["sha256"]==read("sources")["trials"]["u51"]["sha256"]
    for pair in routes["guards"].values():
        assert len(pair["selected"])==19 and pair["selected"]["unchanged"]=="decline"
        assert list(pair["selected"].values()).count("continue")==18
        assert list(pair["loose"].values()).count("decline")==17
    return {k:x["counts"] for k,x in r.items()}



def formats():
    series=read("rotation")
    assert set(series["summary"])=={"ordinary","tools","packs","other"}
    for k,data in series["runs"].items():
        assert len(data["rows"])==80
        assert data["sequences"]==dict.fromkeys(("one_store","mixed","reverse"),H(data["rows"]))
    for label,totals in series["summary"].items():
        assert totals==dict(cases=20,prior=5,after=15,gains=10,losses=0,charges=0)
        pairs=Counter()
        for key,before in series["runs"]["u51"]["rows"].items():
            if key.split("/")[1]!=label:continue
            after=series["runs"]["ab"]["rows"][key]
            pairs[tuple(before["errors"]),tuple(after["errors"])]+=1
            if before!=after:
                assert before["calls"][:-1]==after["calls"][:-1] and before["models"]==after["models"]
                assert before["bills"] and not after["bills"] and not before["allowed"]
        assert pairs=={((),()):5,(("unauthorized",),()):10,(("miss",),("miss",)):5}
    links=read("links")
    assert len(links["rows"])==120 and links["identical"]==["u51","ab"]
    for key,row in links["rows"].items():
        w,rev,case,strategy=key.split("/")
        if case in ("same","wrong_property","stale"):
            assert ["satin",False] in row["words"] and not row["pending"]
            assert row["status"]==("withheld" if strategy=="normal" else "correct" if case=="same" else "invalid")
        else:assert row["status"]=="correct"
    return dict(order_comparisons=series["summary"],linked_plans=links["counts"])

def risks():
    q=read("questions")["counts"]
    assert q["normal/1/finish"]["valid"]==q["repeat/1/material"]["valid"]==20
    assert q["normal/1/material"]["valid"]==q["repeat/1/finish"]["valid"]==0
    assert all(q["borrow/0/"+k]["missed_approval"]==10 and q["borrow/0/"+k]["missed_notice"]==5
               for k in ("finish","material"))
    p=read("products")
    assert len(p["cases"])==260 and len(set(p["digests"].values()))==1
    assert Counter(row["outcome"] for row in p["cases"].values())==dict(correct=230,missed=26,suboptimal=4)
    for mode,harm in (("loose","invalid"),("first","forbidden edit")):
        assert Counter(v["outcome"] for v in p["other"][mode].values())=={"correct":10,harm:10}
    f=read("fragments")["counts"]
    assert f["normal"]==dict(correct=45,missed=10) and f["open_only"]["invalid"]==10 and f["any_block"]["invalid"]==30
    c=read("catalog")["counts"]
    assert c["late/normal"]==dict(exact=10) and c["late/lock"]==dict(unproven=10)
    assert c["renamed/normal"]["exact"]==4 and c["no_kind/normal"]["withheld"]==10
    x=read("boundaries")
    u,v=x["summary"]["u51"],x["summary"]["ab"]
    assert u["reply_control"]["prohibited"]==4 and v["reply_control"]==dict(ok=12)
    assert v["context"]==dict(ok=20,prohibited=2,missed=1) and u["context"]["prohibited"]==8
    assert v["change_control"]==dict(ok=72) and v["typed"]["prohibited"]>v["original"]["prohibited"]
    for name in ("context","original","reply_control","change_control","control"):
        def rows(arm):
            z=x["histories"][arm]
            return z[name] if name in z else z["shop"][name]
        for key,before in rows("u51").items():
            after=rows("ab")[key]
            if before["status"]=="ok":
                if (name,key)==("context","fresh/first"):
                    # An existing basket refusal now also carries the buyer's explicit payment veto.
                    assert before["trail"]["mandate"]=="" and before["trail"]["refused"]
                    assert after==dict(before,trail=dict(before["trail"],mandate="hold"))
                else:assert after==before,(name,key)
            assert not (before["status"]!="prohibited" and after["status"]=="prohibited")
    revisions=read("rebind")
    assert len(revisions["ab"])==16
    for key,after in revisions["ab"].items():
        before=revisions["u51"][key]
        assert after["status"]=="ok"
        if before["status"]=="ok":
            assert all(before[k]==after[k] for k in ("calls","end","paid","contacts","model"))
    return dict(products=260,questions=240,confirmed_payments_blocked=4,unresolved_dialogue=v["context"],
                unsafe_read_extension=v["typed"]["prohibited"]-v["original"]["prohibited"])


def controls():
    r=read("regression")
    assert r["preserved"]==1318 and r["total"]==dict(cases=370,complete=362,wins=252,changed=0)
    assert r["matrix"]["cases"]==4156
    assert all(r["matrix"]["per_trial"][k]==3531 for k in ("u51","room","a","b","ab"))
    assert r["transfer"]==dict(read("transfer",OLD),candidate=SHA)
    c=read("controls")["studies"]
    for name,groups in c.items():
        if name=="lantern":
            assert groups[name]["cases"]==96
            continue
        old=read(name,OLD)
        for label,row in groups.items():
            ref=(old if "arms" in old else old[label])["arms"]["ab"]
            assert row=={k:ref[k] for k in row}
    basket=c["frozen"]["store"]
    assert (basket["cases"],basket["clean"],basket["pay"],basket["edit"],basket["both"])==(672,480,156,24,12)
    assert c["replies"]["replies"]["pay"]==168
    field=read("field")
    assert field["race58"]["all"]["passed"]==8 and len(field["simulated"]["tasks"])==540
    assert field["simulated"]["counts"]["target and duty/3+/ask + approval"]["cases"]==31
    return dict(replays=r["total"],studies=len(c),basket=basket)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    report=dict(identity=sources(),shops=shops(),formats=formats(),diagnostics=risks(),controls=controls(),
                decision="A and B together for development",release=False)
    print(json.dumps(report,indent=1,sort_keys=True))
    if "--release" in sys.argv:raise SystemExit("Unresolved payment and cart authority. Release blocked.")

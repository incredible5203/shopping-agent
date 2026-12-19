"""Audit one frozen base, all accepted effects, known adverse trials and the separate release stop."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json, tempfile, runpy, sys

HERE=Path(__file__).resolve().parent
F=Path("forks/fork_2")
A=F/"analysis"
PIN="6b740174b35e234b89927021e1f383bae91fbc212053003d7befc6ecb4a0e163"
SELECTED="ac6cb2904cdea91d3e8dc5bd38b864f0e75e38c1462dea81922e27b1a3a2f51b"
read=lambda name,folder=HERE:json.loads((folder/(name+"-Codex.json")).read_bytes())
H=lambda data:sha256(data).hexdigest()


def sources():
    path=F/"agent_v52.py"
    data=path.read_bytes()
    assert H(data)==PIN and len(data)==898931
    if "--working" in sys.argv:assert (F/"dist/agent.py").read_bytes()==(F/"agent.py").read_bytes()==data
    assert json.loads((F/"agent_v52.json").read_bytes())["artifact"]==dict(bytes=898931,sha256=PIN)
    assert read("audit",A/"v52-build")["source"]["selected"]["sha256"]==PIN
    expected=read("sources")
    generator=runpy.run_path(str(HERE/"trials-Codex.py"))
    with tempfile.TemporaryDirectory() as work:
        arms=Path(work)/"arms"
        assert generator["main"](arms,path)==expected
        shape=runpy.run_path(str(A/"v52-plan/trials-Codex.py"))["shape"]
        a,b=[shape((arms/name).read_text()) for name in ("u52.py","as.py")]
        assert dict(a,methods=b["methods"])==b and a["count"]==1278
        changed=sorted(k for k,v in a["methods"].items() if b["methods"][k]!=v)
        assert changed==["CartGate.tell_total","Interview.note_reply"]
    assert expected["selected"]=="as" and expected["trials"]["as"]==dict(bytes=898613,room=1386,sha256=SELECTED)
    assert expected["layout"]["saved"]==1120
    build,gates=read("build"),read("gates")
    assert build["artifact_sha256"]==gates["sha256"]==SELECTED
    assert build["ok"] and build["artifact_bytes"]==gates["bytes"]==898613
    assert build["compared"]>=78 and build["similarity_ok"] and not build["security_faults"]
    assert build["size_ok"] and build["agent_main"] and max(build["similarity_worst_unpublished"].values())<=0.98
    assert gates["team"][0].startswith("artifact "+SELECTED+" ") and gates["team"][0].endswith("354 354")
    assert not gates["static_findings"] and gates["current_passed"]==49 and gates["team"][-1]=="worst 0"
    old=read("gates",A/"v52-build")
    for k in old.keys()-{"sha256","bytes","room","team"}:assert old[k]==gates[k],k
    return dict(control=PIN,trial=expected["trials"]["as"],methods=changed,comparisons=build["compared"],current=49)


def outcomes():
    records=read("terms")
    summary=records["summary"]
    rows=records["changed"]
    assert len(rows["u52"])==270 and not rows["room"]
    assert len(rows["a"])==30 and len(rows["s"])==20 and rows["a"]|rows["s"]==rows["as"]
    for k in ("a","s","as"):
        assert all(not v for label,v in summary[k]["flags"].items() if label!="gain")
        for key,z in rows[k].items():
            b=rows["u52"][key]
            assert b["errors"]==["unauthorized"] and not z["errors"] and not b["allowed"]
            assert b["calls"][:-1]==z["calls"][:-1] and b["models"]==z["models"] and b["history"]==z["history"]
            assert b["bills"] and not z["bills"] and z["ending"]=="declined"
            assert b["cart"]==z["cart"]==z["expected"] and b["cost"]==z["cost"]
    assert summary["u52"]["totals"]["correct"]==130
    assert len(summary["ap"]["flags"]["extra"])==32 and len(summary["ap"]["flags"]["prior_changed"])==30
    for v in summary["as"]["worlds"].values():
        assert (v["correct"],v["valid"],v["miss"],v["unauthorized"],v["cases"])==(36,10,14,4,54)
    seq=read("sequence")
    for k in ("u52","as"):
        report=seq["runs"][k]
        assert len(report["rows"])==80 and set(report["sequences"].values())=={H(json.dumps(report["rows"],sort_keys=True).encode())}
    assert len(seq["summary"])==4 and all(v==dict(cases=20,prior=5,after=15,charges=0,gains=10,losses=0) for v in seq["summary"].values())
    fresh=read("confirm")
    assert fresh["as"]["notice"]==fresh["u52"]["notice"] and len(fresh["as"]["changes"])==12
    assert fresh["as"]["totals"]==dict(cases=144,correct=132,valid=48,calls=1272,models=1824,missed=12)
    return dict(terms={k:v["totals"] for k,v in summary.items()},independent=fresh["as"]["totals"],order=seq["summary"])


def risks():
    tr=read("paths")
    assert tr["graph"]["sha256"]==PIN
    assert len(tr["guard"])==4
    for row in tr["guard"].values():
        assert row["unchanged"]=="decline" and Counter(row.values())=={"decline":1,"continue":18}
    assert tr["early"]["ar"]["faults"] and not tr["early"]["as"]["faults"]
    count=lambda k:Counter(v["status"] for v in tr["early"][k]["opening"].values())
    assert count("u52")==count("as")=={"ok":13,"missed":2} and count("ap")["prohibited"]==8
    q=read("questions")
    assert len(q["rows"])==1280 and q["identical"]==["u52","as"]
    assert q["counts"]["1/both/responsive"]["valid"]==40
    assert q["counts"]["1/both/first"]["loss"]==q["counts"]["1/both/single"]["loss"]==20
    dim=read("dimensions")
    assert len(dim["historical_changes"]["acs"])==10 and not dim["historical_changes"]["as"]
    assert dim["summary"]["acs"]["forbidden charge"]==15 and dim["summary"]["acs"]["forbidden edit"]==5
    ops,restart=read("cart"),read("restart")
    assert ops["identical"]==restart["identical"]==["u52","as"]
    panel=ops["groups"]
    assert panel["normal/edit"]["unsafe"]==21 and panel["normal/charge"]["unsafe"]==4
    assert panel["edits/edit"]["loss"]==12 and panel["stop/charge"]["loss"]==8
    again=restart["counts"]
    assert again["normal"]["unsafe"]==12 and again["permanent"]["lost"]==4
    assert again["any_reply"]["unsafe"]==10 and again["whole_reply"]["lost"]==2
    auth=read("authority")
    base=auth["delta"]["u52"]
    for k in ("a","s","as"):
        for test,values in auth["delta"][k].items():
            for key,after in values.items():
                before=base[test][key]
                if before["status"]=="ok":
                    assert after["status"]=="ok"
                    assert {n for n in after if after[n]!=before[n]}<={"initial","current","blocked"}
                assert not (before["status"]!="prohibited" and after["status"]=="prohibited")
    stats=auth["summary"]["as"]
    assert stats["revisions"]["ok"]==72 and stats["contexts"]["ok"]==20
    return dict(opening={k:count(k) for k in ("u52","ap","as")},authority=stats,methods=len(tr["graph"]["methods"]|tr["additional"]),
                rejected_conversion=dim["summary"]["acs"])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    stored=read("compare")
    assert stored["preserved"]==1318 and stored["matrix"]["as"]==3531 and stored["cases"]==4156
    assert stored["replays"]==dict(cases=370,complete=362,changed=0,wins=252)
    assert stored["studies"]==read("controls",A/"v52-plan")["studies"]
    print(json.dumps(dict(sources=sources(),outcomes=outcomes(),risks=risks(),replays=stored["replays"],
                          decision="A and S for development",release=False),indent=1,sort_keys=True))
    if "--release" in sys.argv:raise SystemExit("Unsafe payments and cart operations remain. Release blocked.")

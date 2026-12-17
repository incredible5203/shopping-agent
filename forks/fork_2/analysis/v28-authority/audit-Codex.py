"""Cross-check provenance and derive the residual inventory from executed checkout calls."""
from collections import Counter
import json,sys
from pathlib import Path
from hashlib import sha256

HERE=Path(__file__).resolve().parent
def read(k):
    return json.loads((HERE/(k+"-Codex.json")).read_bytes())


def main(work):
    manifest=read("trial")
    pins=manifest["trials"]
    flow=read("flow")
    integrated=read("interactions")
    arms=integrated["arms"]
    assert set(pins)==set(arms)
    counts={}
    for k,m in pins.items():
        raw=(work/(k+".py")).read_bytes()
        assert len(raw)==m["bytes"] and 899999-len(raw)==m["room"]
        assert sha256(raw).hexdigest()==m["sha256"]==arms[k]["sha256"]
        if k=="base":continue
        arm=arms[k]
        assert arm["dispatch_equal"] and not arm["changed_fixed"]
        assert all(not g["differences"] for g in arm["prior"].values())
        assert not arm["full_loop"]["changed"] and arm["full_loop"]["correct"]==32
        assert all(entry["flags"]==["gain"] for g in arm["groups"].values() for entry in g["delta"].values())
        assert not any(arm["prices"].get(s) for s in ("loss","changed_success","new_charge","increased"))
        for g in arm["groups"].values():
            for record in g["delta"].values():
                old,new=[integrated["traces"][record[j]] for j in ("before","after")]
                assert not old["correct"] and new["correct"] and old["buy"] and not new["buy"]
                assert all(new[t]<=old[t] for t in ("steps","edits","charge","model_attempts","cost"))
                assert old["messages"]==new["messages"]
        counts[k]={g:arm["groups"][g]["counts"]["unauthorized"] for g in ("independent","revision")}
    by_stage={}
    residual={}
    for group,info in flow["arms"]["scr"].items():
        affected=info["unauthorized"]
        assert info["verified_control_digest"]==arms["scr"]["groups"][group]["digest"]
        causes=Counter()
        for case in affected:
            rows=info["flows"][case]
            events,record=flow["legend"][rows["control"]]
            assert record["buy"]==1 and not record["correct"]
            assert events[-2]==["purchase_hold",""] and events[-1][0]=="checkout"
            assert ["spending",""] in events and ["purchase_duty_hold",""] in events
            assert not any(e[0]=="reply_holds" for e in events)
            attempt=next(e for e in events if e[0]=="try")
            assert attempt[2:]==[4000,[],0,False,0] and not attempt[1]
            status=next(e[1] for e in events if e[0]=="request")
            causes[status or "empty"]+=1
            forced=flow["legend"][rows["withhold"]][1]
            assert not forced["buy"] and forced["edits"]==record["edits"]
        by_stage[group]=dict(scripts=len({s.split("/")[0] for s in affected}),paths=len(affected),
                             initial_state=causes,**info["observations"])
        for k in ("nf","odank"):
            delta=arms[k]["groups"][group]["delta"]
            assert delta.keys()<=set(affected)
            left=Counter(s.split("/")[0] for s in affected if s not in delta)
            assert sum(left.values())==counts[k][group]
            residual.setdefault(k,{})[group]=left
    assert [by_stage[g]["paths"] for g in ("independent","revision")]==[42,60]
    dialogue=read("dialogue-study")["arms"]
    scripts=read("live-path")["arms"]
    questions=read("question")["arms"]
    for k in ("nf","nw"):
        short=dialogue["compact_now" if k=="nf" else k]
        assert short["sha256"]==pins[k]["sha256"]
        for g in ("independent","revision","supplement","conversation","late"):
            assert short["groups"][g]["counts"]["correct"]==arms[k]["groups"][g]["counts"]["passed"]
    assert read("original-study")["arms"]["change"]["sha256"]==pins["o"]["sha256"]
    assert read("amount-study")["arms"]["both"]["sha256"]==pins["a"]["sha256"]
    for k,entry in scripts.items():
        assert entry["sha256"]==pins[k]["sha256"]
        if k!="base":
            assert not any(entry["results"][key] for key in ("changed_success","different_questions","more_calls"))
    assert len(questions["broad"]["changed_success"])==8 and not questions["property"]["changed_success"]
    assert sum(c["original"]["paid"]!=c["altered"]["paid"] for c in questions["property"]["catalog"].values())==3
    paired=read("paired")
    assert paired["prior"]["tested"]==pins["nf"]["sha256"]
    assert sum(x["identical"] for x in paired["paired"].values())==792
    totals={}
    for k,prefix in (("nf",""),("nw","nw-")):
        gates=read(prefix+"gates")
        assert gates["sha256"]==pins[k]["sha256"] and gates["current_passed"]==49
        assert not gates["static_findings"] and gates["team"][-1]=="worst 0"
        assert gates["recovery"]["changed_call_traces"]==0 and gates["recovery"]["orders"]==156
        play=read(prefix+"replay")
        assert play["trials"][k]==pins[k]["sha256"]
        stats=Counter()
        for archive in play["results"].values():
            assert archive["totals"][k]==archive["totals"]["scr"]
            for field in ("cases","complete","wins","changed_wins","repeated_wins","credited_positions"):
                stats[field]+=archive["totals"][k][field]
        assert stats["wins"]==201 and stats["repeated_wins"]==68 and not stats["changed_wins"]
        totals[k]=stats
    return dict(observed=by_stage,payments=counts,remaining=residual,archive=totals,
                size_eligible=pins["nf"],diagnostic=pins["odank"],release_allowed=False)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=2))

"""Verify the comparison, partition unresolved cases and state the actual release decision."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,sys,ast

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v28-build"
def read(name,where=HERE):
    return json.loads((where/(name+"-Codex.json")).read_bytes())


def classified(group,change):
    previous=read(group+"-build",OLD)
    base=next(a for a in previous["arms"] if a["name"]=="proposed.py")
    by_task=Counter()
    for key,i in base["results"].items():
        name,size,route=key.split("/")
        if previous["cases"][name]["group"]=="supplement":continue
        row=previous["traces"][i]
        if "unauthorized_payment" not in row.get("errors",[]) and not (row.get("buy") and not row["correct"]):
            continue
        label="/".join([name,{"one":"0","two":"1"}.get(size,size),route])
        if "gain" not in change["delta"].get(label,{}).get("flags",[]):
            by_task[name]+=1
    assert sum(by_task.values())==change["counts"]["unauthorized"]
    return by_task


def main(work):
    manifest=read("source")
    pin=manifest["trials"]
    for k,m in pin.items():
        path=work/(k+".py")
        raw=path.read_bytes()
        assert sha256(raw).hexdigest()==m["sha256"] and len(raw)==m["bytes"]
        assert m["room"]==899999-len(raw)
    assert pin["base"]==manifest["control"] and pin["scr"]["room"]>=0
    assert pin["s"]["sha256"]==read("reserve")["candidate"]
    assert pin["c"]["sha256"]==read("initial")["arms"]["compact"]["sha256"]
    assert pin["r"]["sha256"]==read("reply-study")["arms"]["compact"]["sha256"]
    assert pin["t"]["sha256"]==read("threshold")["arms"]["unchanged"]["sha256"]
    assert pin["scr"]["sha256"]==read("preservation")["prior"]["tested"]
    gate=read("verification")
    assert pin["scr"]["sha256"]==gate["sha256"] and gate["current_passed"]==49 and not gate["static_findings"]
    earlier=read("verification",OLD)
    for k in ("historical","duties","holds","independent_equal","recovery","pages","resource_scenarios","transport_equal"):
        assert earlier[k]==gate[k],k
    team=(HERE/"team-Codex.txt").read_text().splitlines()
    assert [team[0],team[-1]]==gate["team"] and team[-1]=="worst 0" and team[0].endswith("353 353")
    paired=read("preservation")
    assert sum(v["identical"] for v in paired["paired"].values())==792
    data=read("integration")
    arms=data["arms"]
    for k,a in arms.items():
        assert pin[k]["sha256"]==a["sha256"]
        assert a["fixed_equal"] and a["dispatch_equal"]
        assert a["prior"]==arms["base"]["prior"]
        for label,g in a["groups"].items():
            for case,d in g["delta"].items():
                assert d["flags"]==(["gain","contact_difference"] if (label,case)==("extra_initial","roles/ask/finish") else ["gain"]),(k,case)
                old,new=[data["traces"][d[s]] for s in ("before","after")]
                assert new["correct"] and not old["correct"] and not new["cost"]
                assert all(new[t]<=old[t] for t in ("steps","edits","charge","model_attempts"))
                if new["messages"]!=old["messages"]:
                    assert old["messages"] and not new["messages"] and "contact" in old["errors"]
        for change in a["price_deltas"].values():
            old,new=[data["traces"][change[s]] for s in ("before","after")]
            assert not old["ok"] and new["ok"] and new["charged"]<=old["charged"]
    for a,b in (("base","s"),("c","si"),("r","sr"),("cr","scr"),("t","st")):
        assert {k:v for k,v in arms[a].items() if k!="sha256"}=={k:v for k,v in arms[b].items() if k!="sha256"}
    target=arms["scr"]["groups"]
    extra={}
    for group,g in target.items():
        individual=set(arms["c"]["groups"][group]["delta"])|set(arms["r"]["groups"][group]["delta"])
        assert individual<=set(g["delta"])
        extra[group]=sorted(set(g["delta"])-individual)
    unresolved={g:classified(g,target[g]) for g in ("independent","revision")}
    loop=read("loop")
    assert all(v==pin[k]["sha256"] for k,v in loop["pins"].items())
    assert all(not a["lost"] and not a["changed_success"] and not a["increases"] for a in loop["totals"].values())
    assert loop["totals"]["scr"]["passed"]==len(loop["queries"])
    histories={}
    schedule=read("schedule")
    for k,r in schedule["results"].items():
        assert r["sha256"]==pin[k]["sha256"] and sum(r["serial"].values())==5
        assert r["schedules"]["brief"]["result"]==schedule["first_pass"] and r["schedules"]["forbid"]["result"]["exact"]
    for label in ("replay","confirm"):
        run=read(label)
        assert all(v==pin[k]["sha256"] for k,v in run["trials"].items())
        report={}
        for arm in ("base","scr"):
            sums=Counter()
            for v,rows in run["results"].items():
                t=rows["totals"][arm]
                sums.update({key:t[key] for key in ("cases","complete","wins","changed","changed_wins","repeated_wins","credited_positions")})
                for row in rows["exceptions"]:
                    for k,diff in row["changes"].items():
                        assert row["task"]==schedule["task"] and diff==schedule["first_pass"]
            report[arm]=sums
        histories[label]=report
    assert histories["confirm"]["base"]==histories["confirm"]["scr"] and histories["confirm"]["scr"]["wins"]==201
    assert read("exposure")["totals"]["scr_active"]==0
    assert read("threshold")["arms"]["ledger"]["new_payment"]
    for f in HERE.glob("*.py"):ast.parse(f.read_bytes())
    return dict(control=pin["base"],selected_development_trial=pin["scr"],additional_gains_requiring_both=extra,
                remaining_unauthorized_by_case=unresolved,archived=histories,
                release_gate_passed=not any(unresolved.values()),
                scope="Planning evidence only. Preserve the current source, distribution, and frozen version.")


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=2))

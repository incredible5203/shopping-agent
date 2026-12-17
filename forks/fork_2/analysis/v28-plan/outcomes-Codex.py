"""Reconcile five matched local groups without a new inference or a reconstructed grade."""
from collections import Counter
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path


BASE = Path(__file__).resolve().parents[1]
NOW, OLD = (BASE / (v + "-paid") for v in ("v27", "v26"))
SOURCES = {}


def load(path):
    data = path.read_bytes()
    SOURCES[str(path.relative_to(BASE.parent))] = sha256(data).hexdigest()
    return list(map(json.loads, data.splitlines())) if path.suffix==".jsonl" else json.loads(data)


def index(rows):
    by_task = {(r["cell"],r["task"]):r for r in rows}
    assert len(rows)==len(by_task)==74
    return by_task


def group(r, d, events):
    if r["correct"]:
        return "correct "+r["ending"]
    if r["ending"]=="declined":
        if not d["attempts"]:
            if events.get("choice_no_dispatch"):
                assert not d["contacts"]
                return "choice held"
            assert len(d["last_cart"])<len(d["grades"]) and len(d["grades"])>1
            return "missing positions"
        assert d["attempts"]==1 and d["event"] in ("stock","budget down")
        return "after "+d["event"]
    assert r["ending"]=="ordered" and d["attempts"]
    if len(d["grades"])>1:
        assert len(d["last_cart"])==len(d["grades"]) and r["result"]=="incomplete"
        return "partial basket"
    if r["result"]=="not_the_best_option":
        assert d["event"]=="stock" and d["attempts"]>1
        return "replacement ranking"
    assert r["result"]=="request_not_met"
    return "single request mismatch"


def main():
    report=load(NOW/"results-Codex.json")
    detail=load(NOW/"details-Codex.json")
    old,now=(index(load(p/"episodes-Codex.jsonl")) for p in (OLD,NOW))
    choices=index(load(NOW/"impact-Codex.json")["episodes"])
    checks=index(detail["episodes"])
    assert old.keys()==now.keys()==choices.keys()==checks.keys()
    for v in ("v26","v27"):
        prior=load(OLD/"results-Codex.json") if v=="v26" else report
        pin=load(BASE.parent/("agent_"+v+".json"))["artifact"]["sha256"]
        assert pin==prior["manifest"]["hashes"][v]
        assert prior["totals"]["all"][v]==report["totals"]["all"][v]
        assert sha256((BASE.parent/("agent_"+v+".py")).read_bytes()).hexdigest()==pin
    rows=[]
    for key in sorted(now):
        a,b,d,i=old[key],now[key],checks[key],choices[key]
        z=i["native"]
        assert z["exact"] and i["cross"]["exact"] and i["contacts"]==d["contacts"]
        assert i["v26_credit"]==a["correct"] and i["credited"]==b["correct"]==d["correct"]
        assert d["ending"]==[a["ending"],b["ending"]] and d["event"]==b["checkout"].get("ground","none")
        assert d["difference"]=="answer on same request" and not d["issues"]
        assert not any(b[k] for k in ("sold_out_purchased","spending_faults","unknown_spending"))
        assert d["cents"]==[a["charged_cents"],b["charged_cents"]]
        for k,r in (("previous_grades",a),("grades",b)):
            assert d[k]==[r["goals"][t] for t in r["task"].split("+")]
        ev=z["events"]
        labels=Counter(d["grades"])
        rev=z["vetoes"].get("the current cart check found a problem",0)
        refresh=z["vetoes"].get("the store has not refreshed the affected cart lines",0)
        assert rev+refresh==ev.get("checkout_vetoes",0)
        cap=[]
        if d["event"]=="budget down" and not b["correct"]:
            cap=[d["activity"][1]["attempts"][0]["cart_cents"],b["checkout"]["limit"]]
            assert cap[0]>cap[1]
        rows.append(dict(cell=key[0],task=key[1],outcome=group(b,d,ev),
            pair=str(int(a["correct"]))+str(int(b["correct"])),ending=d["ending"],event=d["event"],
            attempts=d["attempts"],contacts=d["contacts"],choice=ev.get("choice_no_dispatch",0),
            review=rev,refresh=refresh,last=ev.get("last_step_vetoes",0),range_checks=ev.get("short_range_calls",0),
            gap_checks=ev.get("threshold_checks",0),fallback_reads=b["fallbacks"],missing_details=b["unrecorded_details"],
            positions=len(d["grades"]),held=d["last_cart"],items=[d["previous_grades"].count("correct"),labels["correct"]],
            misses={j:k for j,k in enumerate(d["grades"],1) if k!="correct"},cents=d["cents"],cart_and_cap=cap,
            gained=d["positions"]["gained"],lost=d["positions"]["lost"],
            steps=b["actions"],calls=b["calls"],usd=b["usd"]))
    wins=[r for r in rows if r["pair"][1]=="1"]
    losses=[r for r in rows if r not in wins]
    changes=Counter(r["pair"] for r in rows)
    assert changes=={"00":20,"01":4,"10":2,"11":48}
    assert sum(r["choice"] for r in rows)==60 and sum(r["review"]+r["refresh"] for r in rows)==27
    assert len(wins)==52 and len(losses)==22
    baskets=[r for r in rows if r["positions"]>1]
    assert len({t for r in rows for t in r["task"].split("+")})==30
    groups={}
    for name in sorted(report["cells"]):
        population=[r for r in rows if r["cell"]==name]
        for j,version in enumerate(("v26","v27")):
            s=report["cells"][name][version]
            assert len(population)==s["episodes"]
            assert sum(int(r["pair"][j]) for r in population)==s["exact"]
            assert sum(r["items"][j] for r in population)==s["goals"]["correct"]
        groups[name]=Counter(r["pair"] for r in population)
    for name,population in (("all",rows),("baskets",baskets)):
        for j,version in enumerate(("v26","v27")):
            s=report["totals"][name][version]
            assert len(population)==s["episodes"]
            assert sum(int(r["pair"][j]) for r in population)==s["credited"]
            assert sum(r["items"][j] for r in population)==s["items"]
            assert sum(r["ending"][j]=="ordered" for r in population)==s["orders"]
        groups[name]=Counter(r["pair"] for r in population)
        assert s["calls"]==sum(r["calls"] for r in population)
        assert s["actions"]==sum(r["steps"] for r in population)
        assert Decimal(s["cost_usd"])==sum(Decimal(r["usd"]) for r in population)
    def risk(population):
        return dict(total=len(population),endings=Counter(r["ending"][1] for r in population),
                    contact_counts=Counter(r["contacts"] for r in population),attempt_counts=Counter(r["attempts"] for r in population),
                    events=Counter(r["event"] for r in population),fallback_or_missing=sum(bool(r["fallback_reads"] or r["missing_details"]) for r in population),
                    touched={k:sum(bool(r[k]) for r in population) for k in ("choice","review","refresh","range_checks","gap_checks")})
    transitions={}
    for ending in sorted({tuple(r["ending"]) for r in baskets}):
        matched=[r for r in baskets if tuple(r["ending"])==ending]
        transitions[" to ".join(ending)]=dict(records=len(matched),credits=[sum(r["items"][j] for r in matched) for j in (0,1)])
    return dict(sources=SOURCES,pair_counts=groups,basket_transitions=transitions,by_failure=Counter(r["outcome"] for r in losses),
                exposure=dict(wins=risk(wins),misses=risk(losses)),columns=list(rows[0]),rows=[list(r.values()) for r in losses+wins])


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    report=main()
    rows=report.pop("rows")
    print(json.dumps(report,indent=2)[:-2]+',\n  "rows": [')
    print(",\n".join("    "+json.dumps(row,separators=(",",":")) for row in rows))
    print("  ]\n}")

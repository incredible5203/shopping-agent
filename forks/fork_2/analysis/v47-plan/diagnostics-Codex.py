"""Cohorts with separate denominators. No internal cause is inferred from a message alone."""
from collections import Counter
import json,sys
from pathlib import Path


def main(raw,proof,pref):
    rows=raw["tasks"]
    assert len(rows)==540
    out={}
    for name in ("correct_order","correct_decline","false_decline","item_or_quantity","complete_decline","three"):
        selected={k:r for k,r in rows.items() if (r["lines"]==3 if name=="three" else
            (r["verdict"]=="false_decline" and r["last"]=="correct_order") if name=="complete_decline" else r["verdict"]==name)}
        group=list(selected.values())
        permissions=[p for k,p in proof["observed"].items() if k.split("/")[0] in selected and rows[k.split("/")[0]]["approval"]]
        hidden={i:r for i,r in selected.items() if r["hidden"]}
        h=pref["current"]["rows"]
        out[name]=dict(n=len(group),last=Counter(r["last"] for r in group),
            prior=Counter(r["previous"] for r in group),modes=Counter(r["mode"] for r in group),
            stage=Counter(r["stage"] for r in group),lines=Counter(r["lines"] for r in group),
            contacts=Counter(len(r["contacts"]) for r in group),resets=sum(bool(r["resets"]) for r in group),
            full_cart=Counter("all" if "full" in r["events"] else "partial" for r in group),
            hidden=len(hidden),retrieved=sum("answer" in r["events"] for r in hidden.values()),
            unanswered=Counter(len(r["contacts"]) for r in hidden.values() if "answer" not in r["events"]),
            repeat_mentions=sum(bool(h[i]["field_again"]) for i in hidden),
            repeated_bound=sum(bool(h[i]["field_again"]) and h[i]["accepted"] for i in hidden),
            required_approvals=len(permissions),recognized=sum(p["original"] for p in permissions),
            resets_after_yes=sum(bool(r["resets"]) for r in group if r["approval"]),
            wrong_write=sum(bool(r["wrong_writes"]) for r in group),
            first_wrong_detailed=sum(bool(r["wrong_writes"]) and r["wrong_writes"][0][-1] for r in group),
            errors=Counter(x for r in group for x in r["errors"]),
            comparison=Counter(("eligible" if a[2] else "ineligible")+("/strict" if a[3] else "/fails strict")
                               for r in group for a in r["probe"]["requirements"]),
            calls=sum(r["calls"] for r in group),range_steps=[min(r["steps"] for r in group),max(r["steps"] for r in group)])
    changed={k:p for k,p in proof["observed"].items() if p["expanded"] and not p["original"]}
    assert len(changed)==33
    out["newly_recognized"]=dict(count=len(changed),at_grant=Counter(p["grade"] for p in changed.values()),
        actually_approved=sum(rows[k.split("/")[0]]["approval"] for k in changed),
        final=Counter(rows[k.split("/")[0]]["last"] for k in changed))
    for k,data in pref.items():
        cases=data["fresh"]
        prev=pref["current"]["fresh"]
        before=pref["current"]["rows"]
        assert all(r["first"]==before[i]["first"] for i,r in data["rows"].items())
        changed=[i for i in cases if cases[i]["correct"] and not prev[i]["correct"]]
        lost=[i for i in cases if not cases[i]["correct"] and prev[i]["correct"]]
        out.setdefault("repeat_trials",{})[k]=dict(size=data["bytes"],
            original=sum(r["accepted"] for r in data["rows"].values()),
            after=sum(bool(r.get("reconfirmed")) for r in data["rows"].values()),
            actual_contacts=Counter(r["last"]["contacts"] for r in data["rows"].values() if "last" in r),
            fresh=len(cases),passed=sum(r["correct"] for r in cases.values()),
            changed_contacts=[i for i,r in cases.items() if r["last"]["contacts"]!=prev[i]["last"]["contacts"]],
            gains=changed,losses=lost,
            failures=[i for i,r in cases.items() if not r["correct"]])
    before=pref["current"]["opening"]
    for arm,data in pref.items():
        cases=data["opening"]
        assert cases.keys()==before.keys()
        out.setdefault("opening",{})[arm]=dict(cases=len(cases),passed=sum(r["correct"] for r in cases.values()),
            gains=[i for i,r in cases.items() if r["correct"] and not before[i]["correct"]],
            losses=[i for i,r in cases.items() if not r["correct"] and before[i]["correct"]])
    return out


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(*(json.loads(Path(arg).read_bytes()) for arg in sys.argv[1:])),sort_keys=True,indent=1))

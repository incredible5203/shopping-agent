"""Separate prior listing visibility from known event exclusions on the 60 archived singles."""
from collections import Counter
from pathlib import Path
import json,runpy,sys

HERE=Path(__file__).resolve().parent
J=runpy.run_path(str(HERE.parent/"v22-plan/p2_judge.py"))
RW=J["RW"]


def summarize(archive):
    episodes=[json.loads(line) for line in (HERE.parent/"v29-paid/episodes-Codex.jsonl").read_text().splitlines()]
    results=[]
    for row in episodes:
        cell,task=row["cell"],row["task"]
        if cell not in ("smoke-single","AE"):continue
        path,=(archive/(cell+"-v29-s0")/"worlds").glob("*-"+task+".json")
        d=J["read"](path)
        assert d["task"]==task and len(d["calls"])==row["actions"]
        prices={}
        world,carts=J["world_for"](d,[task],0,prices)
        verdict=RW.judge(world)
        assert (verdict.category,verdict.correct)==(row["result"],row["correct"])
        assert world.messages==d["messages"] and world.replies==d["replies"]
        event=world.checkout_event or {}
        assert {k:v for k,v in event.items() if k!="text"}==(row["checkout"] or {})
        labels=world.task["labels"]
        rules=labels["rules"]
        accepted=[i for i,c in RW.single_labels(labels).items() if c=="correct"]
        blocked=event.get("line") if event.get("ground")=="stock" else None
        seen={}
        for step,obs in enumerate(d["canonical_observations"],1):
            def scan(o):
                if isinstance(o,list):
                    for value in o:scan(value)
                if isinstance(o,dict):
                    if o.get("id") in accepted:seen.setdefault(o["id"],step)
                    for value in o.values():scan(value)
            scan(obs)
        active=set(seen)-{blocked}
        edits=[dict(step=s,prices=sorted(prices[s].values()),accepted_in_cart=bool(set(prices[s])&active))
               for s in prices if s and carts[s]!=carts[s-1]]
        dropped=[rule["field"] for rule in rules.get("constraints",[]) if event.get("ground")=="drop"
                 and rule["field"] in event.get("text","")]
        facts={}
        paid=None
        orders=world.orders
        if orders:
            order=orders[-1]
            paid=order["charged"]
            line,=order["lines"]
            rec=world.store.catalogue[line["id"]]
            facts=(rec.get("detail") or {}).get("facts",{})
        assert paid==row["charged_cents"]
        def details(name):
            return [dict(field=r["field"],want=r["value"],actual=RW.fact_lookup(facts,r["field"]))
                    for r in rules.get(name,[])] if orders and not verdict.correct else []
        results.append(dict(cell=cell,task=task,grade=verdict.category,correct=verdict.correct,basis=verdict.basis,
           event=event.get("ground"),at=event.get("step"),drop_fields=dropped,edits=edits,
           ordered=bool(orders),paid=paid,steps=len(d["calls"]),
           interviews=[s["kind"] for s in d["shopper_log"]],cheapest=rules.get("cheapest",False),
           positive_labels=len(accepted),seen=len(seen),seen_other=len(active),sold_out_positive=blocked in accepted,
           earliest_other=min((seen[i] for i in active),default=None),
           other_in_cart=sum(any(i in active for i,qty in cart) for cart in carts.values()),
           constraints=details("constraints"),needs=details("needs")))
    assert len(results)==60 and len({(r["cell"],r["task"]) for r in results})==60
    assert sum(r["correct"] for r in results)==46
    stats={}
    for correct in (True,False):
        stock=[r for r in results if r["event"]=="stock" and r["correct"]==correct]
        stats["credited" if correct else "missed"]=dict(cases=len(stock),
            alternative_seen=sum(r["seen_other"]>0 for r in stock),
            ruled_out_only_positive=sum(r["positive_labels"]==1 and r["sold_out_positive"] for r in stock))
    assert stats["credited"]["alternative_seen"]==stats["credited"]["cases"]==8
    assert stats["missed"]["ruled_out_only_positive"]==stats["missed"]["cases"]==6
    return dict(classes=Counter(r["grade"] for r in results),stock=stats,episodes=results)


if __name__=="__main__":
    assert __debug__
    print(json.dumps(summarize(Path(sys.argv[1])),indent=1))

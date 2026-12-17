"""Attach routed questions to judged positions in the exactly replayed v29 baskets.

Only use the evaluator's assignment of messages here. Never infer that a routed
message conveys a requirement. Never pass an evaluator label to the agent.
"""
from pathlib import Path
from collections import Counter
import json,sys,runpy

HERE=Path(__file__).resolve().parent
G=runpy.run_path(str(HERE.parent/"v30-plan/basket-history-Codex.py"))
R=G["R"]
read=lambda k:json.loads((HERE/(k+"-Codex.json")).read_text())


def main(archive):
    grid=read("grid")["results"]["v29"]
    assert all(x==grid["totals"]["control"] for x in grid["totals"].values())
    assert grid["totals"]["dpt"]["complete"]==74
    tasks=[]
    positions=Counter()
    for cell in ("smoke-basket","K6","KE6"):
        for _,ep,disk,_ in R["records"]("v29",archive,cell):
            task=ep["task"]
            old=G["LABELS"][cell,task]
            verdict=disk["basket_verdict"]
            owners=verdict["tasks"]
            assert set(owners)==set(task.split("+")) and len(owners)==len(set(owners))
            calls=disk["canonical_calls"]
            ask=[i for i,c in enumerate(calls,1) if c["name"]=="contact_customer"]
            first=next((i for i,c in enumerate(calls,1) if c["name"]=="put_quantity"),None)
            assert len(ask)==len(disk["shopper_log"])==len(disk["messages"])==len(disk["routed"])
            messages=[dict(at=i,owner=t,kind=l["kind"],before_write=first is None or i<first)
                      for i,t,l in zip(ask,disk["routed"],disk["shopper_log"],strict=True)]
            assert all(m["owner"] in owners for m in messages)
            grade={r["task"]:r["category"] for r in verdict["parts"]}
            assert (grade==old["goals"] and set(grade)==set(owners)) if verdict["ordered"] else not grade
            detail=[]
            for item in owners:
                routed=[m for m in messages if m["owner"]==item]
                category=grade.get(item,"declined")
                key="hit" if category=="correct" else "decline" if not grade else "miss"
                mark="uncontacted" if not routed else "recorded or hidden_need" if any(
                    m["kind"] in ("hidden_need","recorded") for m in routed) else "other type"
                positions[key,mark]+=1
                detail.append(dict(task=item,grade=category,contact=mark))
            tasks.append(dict(cell=cell,task=task,correct=old["correct"],ordered=verdict["ordered"],
                      charged=old["charged_cents"],limit=disk["message_limit"],first_write=first,
                      distinct=len(set(disk["routed"])),messages=messages,positions=detail))
    assert len(tasks)==14
    def totals(rows):
        return dict(episodes=len(rows),positions=sum(len(x["positions"]) for x in rows),
               messages=sum(len(x["messages"]) for x in rows),distinct=sum(x["distinct"] for x in rows),
               before_write=sum(m["before_write"] for x in rows for m in x["messages"]),
               kinds=Counter(m["kind"] for x in rows for m in x["messages"]),
               exhausted=sum(len(x["messages"])==x["limit"] for x in rows),
               would_block=sum(x["distinct"]<len(x["positions"]) for x in rows))
    groups={k:totals([x for x in tasks if (x["correct"],x["ordered"])==v])
            for k,v in {"full":(True,True),"partial":(False,True),"decline":(False,False)}.items()}
    assert [groups[k]["positions"] for k in ("full","partial","decline")]==[22,26,24]
    return dict(groups=groups,positions={k+" / "+j:positions[k,j] for k,j in sorted(positions)},tasks=tasks)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=1))

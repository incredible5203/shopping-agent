"""Replay old receipt and public-entry panels without changing their oracles."""
from pathlib import Path
import json
import runpy

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v35-plan"
P=runpy.run_path(str(OLD/"choice-panel-Codex.py"))
O=runpy.run_path(str(OLD/"choice-owners-Codex.py"))

def replay(file):
    _,groups=P["evaluate"](("trial",file))
    pinned=json.loads((OLD/"choice-joint-Codex.json").read_bytes())["arms"]["qasec"]["panels"]
    results={name:P["W"]["score"](rows,rows) for name,rows in groups.items()}
    assert groups.keys()==pinned.keys()
    for name,panel in results.items():
        assert panel["observations"]==pinned[name]["observations"],name
    data=json.loads((OLD/"choice-owners-joint-Codex.json").read_bytes())
    wanted=data["arms"]["qasec"]["rows"]
    agent=O["F"]["load"](str(file))
    owners={layout+"/"+key+"/"+route:O["play"](agent,spec,route,reverse=layout=="opposed")
            for layout in ("same","opposed") for key,spec in O["cases"]().items() for route in ("direct","finish")}
    assert json.loads(json.dumps(owners))=={k:data["records"][v] for k,v in wanted.items()}
    return dict(panels=results,owners=dict(paths=len(owners),correct=sum(row["correct"] for row in owners.values()),
              receipts=sum(bool(r["public"]["paid"]) for r in owners.values()),
              actions=sum(r["public"]["steps"] for r in owners.values()),
              contacts=sum(len(r["public"]["messages"]) for r in owners.values())))

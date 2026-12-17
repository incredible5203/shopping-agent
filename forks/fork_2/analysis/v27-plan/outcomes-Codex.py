"""Summarize version-paired outcomes and cross-check safety diagnostics on the proposed source."""
from collections import Counter
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
PAID = HERE.parent/"v26-paid"


def read(path):
    return json.loads(path.read_bytes())


def rows(path):
    return {(r["cell"],r["task"]):r for r in map(json.loads,path.read_text().splitlines())}


def evidence():
    prior = rows(HERE.parent/"v25-paid/episodes-Codex.jsonl")
    data = rows(PAID/"episodes-Codex.jsonl")
    assert len(data)==len(prior)==74 and data.keys()==prior.keys()
    events = read(PAID/"impact-Codex.json")
    details = read(PAID/"details-Codex.json")
    assert not details["order_safety_flags"]
    assert sha256((PAID/"episodes-Codex.jsonl").read_bytes()).hexdigest()==details["episodes_sha256"]["v26"]
    groups, failures, flips = {}, [], []
    for key,b in sorted(data.items()):
        a=prior[key]
        cell,task=key
        label = "gain" if b["correct"] else "loss"
        if b["correct"]!=a["correct"]:
            flips.append([cell,task,label,a["result"],b["result"]])
        event = b["checkout"].get("ground","none")
        if not b["correct"]:
            failures.append([cell,task,b["ending"],event,b["result"],list(b["goals"].values()),
                             b["charged_cents"],b["actions"],b["calls"],b["usd"]])
        counts = groups.setdefault(cell,Counter())
        counts["tasks"]+=1
        counts["wins"]+=b["correct"]
        counts[label]+=b["correct"]!=a["correct"]
        counts["positions_gained"]+=sum(x=="correct" and a["goals"][k]!=x for k,x in b["goals"].items())
        counts["positions_lost"]+=sum(x!="correct" and a["goals"][k]=="correct" for k,x in b["goals"].items())
        counts["unjudged"]+=sum(x=="unjudged" for x in b["goals"].values())
        assert not b["spending_faults"] and not b["unknown_spending"] and not b["sold_out_purchased"]
    assert len(failures)==24 and len(flips)==9
    blocks = []
    for r in events["selected"]:
        veto = sum(r["vetoes"].values())
        choices = r["events"].get("choice_no_dispatch",0)
        if veto or choices:
            blocks.append([r["cell"],r["task"],r["recorded"]["correct"],r["vetoes"],choices])
    assert sum(sum(row[3].values()) for row in blocks)==27 and sum(row[4] for row in blocks)==8
    triggered = {}
    for (cell,tag),row in data.items():
        if cell!="AE":
            continue
        event = row["checkout"].get("ground","none")
        stat = triggered.setdefault(event,Counter())
        stat["tasks"]+=1
        stat[row["result"]]+=1
        stat[row["ending"]]+=1
    return dict(cells=groups, changed_vs_v25=flips, order_event_single=triggered,
                failure_columns="cell, task, ending, event, result, ordered goal labels, charge in cents, actions, calls, USD",
                misses=failures, hold_columns="cell, task, full credit, checkout veto counts, choice holds", holds=blocks,
                agent_spend_usd=str(sum(Decimal(r["usd"]) for r in data.values())))


def diagnostic(path):
    authority = runpy.run_path(str(HERE/"authority-Codex.py"))
    ranges = runpy.run_path(str(HERE/"ranges-Codex.py"))
    pin = sha256(path.read_bytes()).hexdigest()
    a = read(HERE/"authority-Codex.json")
    b = read(HERE/"ranges-Codex.json")
    assert pin==read(HERE/"space-Codex.json")["arms"]["selected"]["sha256"]
    assert ranges["study"](path)==dict(b,frozen=pin)
    agent=authority["F"]["load"](str(path))
    reference=a["results"]["frozen"]
    cases=list(authority["cases"]())
    for test, ref in zip(cases, reference["actual"], strict=True):
        row=authority["exercise"](agent,test)
        assert row.pop("case")==test["case"]
        assert row==a["traces"][ref],test["case"]
    return dict(tested_sha256=pin, identical_ranges=b["cases"], unchanged_revisions=len(b["revisions"]),
                identical_authority=len(cases), inherited_unauthorized=len(reference["unauthorized_checkouts"]),
                new_unauthorized=0, lost_valid=0)


if __name__=="__main__":
    print(json.dumps(dict(observed=evidence(), safety=diagnostic(Path(sys.argv[1]))),indent=2))

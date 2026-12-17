"""Locate differences between the two independent paid recordings on identical assignments."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


HERE = Path(__file__).resolve().parent
DETAIL = runpy.run_path(str(HERE / "details-Codex.py"))


def read(path):
    return json.loads(path.read_bytes())


def extract(folder, recorded):
    calls = defaultdict(list)
    file = folder / "calls.jsonl"
    assert sha256(file.read_bytes()).hexdigest() == recorded["calls.jsonl"]
    with file.open() as stream:
        for line in stream:
            row = json.loads(line)
            # Ignore provider response ids, token counts, and reasoning. Compare only the visible
            # text and actual tool names and arguments, preserving order and exact argument text.
            answer = row["response"]["choices"][0]["message"]
            actions = [c.get("function") for c in answer.get("tool_calls") or []]
            calls[row["episode"]].append((row["request"], (answer.get("content"), actions)))
    return calls


def divergence(old, new):
    for n, ((left, a), (right, b)) in enumerate(zip(old, new), 1):
        if left != right:
            return dict(first=n, difference="request")
        if a != b:
            return dict(first=n, difference="answer on same request")
    return dict(first=min(len(old),len(new))+1 if len(old)!=len(new) else None,
                difference="length" if len(old)!=len(new) else "none")


def unjudged(root, row):
    """Keep unknown labels separate from explicit failures, including repeat sightings."""
    tasks = row["task"].split("+")
    disk = read(root / (row["cell"]+"-v26-s0") / "worlds" / ("X0-"+row["task"]+".json"))
    world, _ = DETAIL["JUDGE"].world_for(disk, tasks, 0, {})
    _, first, only, missing = DETAIL["search_evidence"](disk)
    grades = {p["task"]: p for p in disk["basket_verdict"]["parts"]}
    for task, grade in row["goals"].items():
        if grade != "unjudged":
            continue
        assert grades[task]["category"] == grade
        listings = [line["id"] for line in disk["orders"][0]["lines"]
                    if DETAIL["owner"](world, tasks, line["id"]) == task]
        for ident in listings:
            yield dict(cell=row["cell"], first_task=tasks[0], task=task, position=tasks.index(task)+1,
                       aisle=world.aisles[tasks.index(task)], listing=ident, basis=grades[task]["basis"],
                       fallback_first=ident in first, fallback_only=ident in only, unrecorded_detail=ident in missing)


def main(previous, current):
    summary = read(HERE / "results-Codex.json")
    versions = ("v25", "v26")
    table = {}
    for version in versions:
        file = HERE.parent / (version+"-paid") / "episodes-Codex.jsonl"
        table[version] = {(r["cell"], r["task"]): r for r in map(json.loads, file.read_text().splitlines())}
    assert len(table["v26"]) == 74 and table["v25"].keys() == table["v26"].keys()
    rows = []
    for name in summary["cells"]:
        old, new = [extract(root / f"{name}-{v}-s0", summary["cells"][name][v]["records_sha256"])
                    for root, v in zip((previous, current), versions, strict=True)]
        assert old.keys() == new.keys()
        for ep in sorted(old):
            key = name, ep.removeprefix("X0:")
            a, b = [table[v][key] for v in versions]
            assert a["calls"] == len(old[ep]) and b["calls"] == len(new[ep])
            delta = sum(g=="correct" for g in b["goals"].values()) - sum(g=="correct" for g in a["goals"].values())
            rows.append(dict(cell=name, task=key[1], **divergence(old[ep], new[ep]),
                             outcome=[a["result"], b["result"]], full_credit_delta=int(b["correct"])-int(a["correct"]),
                             position_delta=delta, ending=[a["ending"], b["ending"]],
                             actions=[a["actions"], b["actions"]], calls=[a["calls"], b["calls"]]))
    basket = [r for r in rows if "+" in r["task"]]
    flips = [r for r in rows if r["full_credit_delta"]]
    assert len(rows)==74 and len(basket)==14
    transitions = {}
    for x, y in sorted(set(tuple(r["ending"]) for r in basket)):
        cells = [r for r in basket if r["ending"] == [x,y]]
        transitions[x+" to "+y] = dict(episodes=len(cells), item_change=sum(r["position_delta"] for r in cells),
                                      complete_change=sum(r["full_credit_delta"] for r in cells))
    return dict(versions=versions, first_difference=Counter(r["difference"] for r in rows),
                changed_full_credit=Counter(r["difference"] for r in flips),
                basket_transitions=transitions,
                unjudged_lines=[line for r in table["v26"].values()
                                if "+" in r["task"] and "unjudged" in r["goals"].values()
                                for line in unjudged(current, r)],
                selected=[r for r in rows if r in flips or r in basket])


if __name__ == "__main__":
    print(json.dumps(main(*map(Path,sys.argv[1:])), indent=2))

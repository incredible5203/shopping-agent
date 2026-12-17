"""Trace v24 and v25 in their own paid histories without contacting a provider.

Run in private/oro with the two paid directories. Model suggestions and store
dispatches come from disk. Internal counters require a completely matched replay.
"""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from decimal import Decimal
import json
import os
from pathlib import Path
import runpy
import sys

FORK = Path("forks/fork_2").resolve()
OLD = runpy.run_path(str(FORK / "analysis/v24-paid/diagnose-Codex.py"))
LIB, JUDGE, CELLS = OLD["LIB"], OLD["judge"], OLD["PLAN"]["CELLS"]
CHECK = OLD["require"]
DETAIL = "detail_product"
EDIT = "put_quantity"
BUY = "submit_purchase"


def trace(version, ep, disk, rows, provider, *, compare=False):
    path = FORK / f"agent_v{version}.py"
    if provider:
        helper = LIB["timed_helper"]({version: path})
        end = rows[-1]
        helper["run"].__globals__["completed_at"] = [
            ep["wall_seconds"] - end["elapsed"] + r["elapsed"]
            - (end["response"]["created"] - r["response"]["created"]) for r in rows]
    else:
        helper = runpy.run_path(str(LIB["HELPER"]))
        helper["PATHS"][version] = path
    LIB["offline"].configure_world(helper, disk)
    if compare:
        # Feed a recorded reply to v24 only if v24 first produced the exact
        # corresponding request. A changed next request has no known answer.
        result, actions = LIB["replay"](helper, version, rows, ep)
        return dict(same=bool(result.get("same")) and actions == disk["calls"],
                    matched=result["matched_calls"], recorded=len(rows),
                    first_change=result.get("first_change"),
                    same_actions=actions == disk["calls"])
    engine = helper["module_for"](version)
    helper["run"].__globals__["module_for"] = lambda _: engine
    cls = engine.Loom
    act, run, calls, turn = cls.act, cls.run, cls.run_calls, cls.answer_turn
    agents, holds = [], Counter()
    last = disk["max_steps"] - 1

    def watch(self, name, args):
        attempted = name == self.roles.get("cart") and not self.pending_write and bool(self.chosen or self.choice_due())
        failed, sent = self.failed_edits, self.env.count
        result = act(self, name, args)
        if attempted and result is None and self.failed_edits > failed and self.env.count == sent:
            holds["choice_no_dispatch"] += 1
            if sys._getframe(1).f_code.co_name == "carry_out":
                holds["direct_choice"] += 1
                if not getattr(self, "edit_hold", "") and not self.checkout_blocked:
                    holds["choice_as_network"] += 1
        return result

    def batch(self, entries):
        replies = calls(self, entries)
        editing = {c["id"] for c in entries if c["function"]["name"] == self.roles.get("cart")}
        holds["batch_edit_skips"] += sum(cid in editing and text.startswith("Not run: a previous cart change")
                                         for cid, text in replies)
        return replies

    def response(self, content, entries):
        if self.step == last:
            holds["last_step_tool_turns"] += 1
        return turn(self, content, entries)

    def start(self):
        agents.append(self)
        return run(self)

    cls.act, cls.run, cls.run_calls, cls.answer_turn = watch, start, batch, response
    result, actions = LIB["replay"](helper, version, rows, ep)
    if not result.get("same") or actions != disk["calls"]:
        return None
    agent, = agents
    vetoes = [event for event in agent.trace if event["kind"] == "checkout_blocked"]
    holds["checkout_vetoes"] = len(vetoes)
    holds["last_step_vetoes"] = sum(event["step"] == last for event in vetoes)
    return dict(clock="provider" if provider else "scaled", counts=+holds,
                veto_reasons=Counter(event["why"] for event in vetoes))


def episode(version, ep, disk, rows):
    task = ep["task"]
    parts = task.split("+")
    CHECK(ep["inference_calls"] == len(rows) and ep["orders"] == disk["orders"], task)
    style = disk["contract_style"]
    edit = JUDGE.RW.RACE48_STYLES[style][EDIT][0] if style else EDIT
    proposals = [obj for row in rows for obj in
                 ((row.get("response") or {}).get("choices") or [{}])[0].get("message", {}).get("tool_calls") or []
                 if obj.get("function", {}).get("name") == edit]
    proposal_ids = {t["id"] for t in proposals}
    deferred = {t.get("tool_call_id") for r in rows for t in r["request"]["messages"]
                if t.get("role") == "tool" and t.get("tool_call_id") in proposal_ids
                and "the shopper is asked first" in str(t.get("content"))}
    actions = [c["name"] for c in disk["canonical_calls"]]
    detail = actions[actions.index(BUY)+1:].count(DETAIL) if BUY in actions else 0
    grades = JUDGE.goal_outcomes(ep, parts, next(iter(ep["orders"]), None))
    counts = dict(proposed_edits=len(proposals), observed_deferrals=len(deferred),
                  store_edits=actions.count(EDIT), store_checkouts=actions.count(BUY),
                  details_after_first_checkout=detail, messages=len(disk["messages"]), model_calls=len(rows))
    run = dict(correct=ep["verdict"]["correct"], result=ep["verdict"]["category"],
               ordered=bool(ep["orders"]), item_grades=list(grades.values()),
               routed=[parts.index(t)+1 if t in parts else None for t in disk.get("routed", [])],
               counts=counts, usd=str(sum(Decimal(str(r["cost"])) for r in rows)) if all(r.get("cost_reported") for r in rows) else None)
    if rows and all(r.get("response") and r.get("status") == 200 for r in rows):
        run["replay"] = trace(version, ep, disk, rows, False) or trace(version, ep, disk, rows, True)
        if version == 25 and run["replay"]:
            run["v24_on_v25"] = trace(24, ep, disk, rows, run["replay"]["clock"] == "provider", compare=True)
    return run


def cell(job):
    version, base, name = job
    os.environ["REPLICA_SHOPPER_SEED"] = "0"
    file = FORK / f"agent_v{version}.py"
    sha = LIB["digest"](file)
    CHECK(sha == JUDGE.read(file.with_suffix(".json"))["artifact"]["sha256"], file)
    folder = base / f"{name}-v{version}-s0"
    _, episodes = JUDGE.load_run(folder, sha, CELLS[name][1])
    grouped = defaultdict(list)
    with (folder / "calls.jsonl").open() as stream:
        for record in map(json.loads, stream):
            grouped[record["episode"]].append(record)
    output = {}
    for ep in sorted(episodes, key=lambda e: e["task"]):
        disk = JUDGE.read(folder / "worlds" / f"X0-{ep['task']}.json")
        output[(name, ep["task"])] = episode(version, ep, disk, grouped[ep["episode"]])
    return f"v{version}", output


def study(paths):
    jobs = [(version, root, name) for version, root in enumerate(paths, 24) for name in CELLS]
    all_rows = defaultdict(dict)
    with ProcessPoolExecutor(max_workers=4) as pool:
        for version, dataset in pool.map(cell, jobs):
            all_rows[version].update(dataset)
    keys = all_rows["v24"].keys()
    CHECK(len(keys) == 74 and all(rows.keys() == keys for rows in all_rows.values()), "unpaired tasks")
    old = JUDGE.read(FORK / "analysis/v24-paid/causes-Codex.json")["cases"]
    selected = {(e["cell"], e["task"]) for e in old}
    for k in keys:
        before, after = all_rows["v24"][k], all_rows["v25"][k]
        if (before["correct"] != after["correct"] or before["item_grades"] != after["item_grades"]
                or not after.get("v24_on_v25", {}).get("same")):
            selected.add(k)
    blocked = {(e["cell"], e["task"]) for e in old if e.get("proposed_edits")}
    CHECK(len(blocked) == 3, "v24 choice subset")
    totals = {}
    for version, dataset in all_rows.items():
        events = Counter(dict.fromkeys(("choice_no_dispatch", "direct_choice", "choice_as_network",
                                        "batch_edit_skips", "checkout_vetoes", "last_step_vetoes",
                                        "last_step_tool_turns"), 0))
        records = Counter()
        for key, row in dataset.items():
            records.update(row["counts"])
            if row.get("replay"):
                stats = row["replay"]["counts"]
                events.update(stats)
                if stats["choice_no_dispatch"] or stats["checkout_vetoes"]:
                    selected.add(key)
            else:
                selected.add(key)
        totals[version] = dict(records=records, clocks=Counter(
            (row.get("replay") or {}).get("clock", "unmatched") for row in dataset.values()),
            complete_replays_only=events)
        prior = [dataset[k] for k in sorted(blocked)]
        totals[version]["prior_choice_cases"] = dict(episodes=len(prior), orders=sum(e["ordered"] for e in prior),
            credited=sum(e["correct"] for e in prior), items=sum(e["item_grades"].count("correct") for e in prior),
            counts={field: sum(e["counts"][field] for e in prior) for field in records})
    comparisons = Counter("unmatched" if "v24_on_v25" not in row else
                          "same" if row["v24_on_v25"]["same"] else "different"
                          for row in all_rows["v25"].values())
    totals["v25"]["v24_on_v25"] = comparisons
    check = totals["v24"]["complete_replays_only"]
    CHECK(check["choice_as_network"] == 89 and check["batch_edit_skips"] >= 38, "v24 baseline")
    return dict(episodes=74, totals=totals, cases=[
        dict(cell=k[0], task=k[1], **{ver: rows[k] for ver, rows in all_rows.items()}) for k in sorted(selected)])


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Pass the v24 and v25 paid roots")
    print(json.dumps(study(list(map(Path, sys.argv[1:]))), indent=2))

"""Diagnose fork_2 v24 using the archived paid recordings. No provider or submission calls."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from decimal import Decimal
from pathlib import Path
import hashlib
import json
import os
import runpy
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PLAN = runpy.run_path(str(HERE / "replicas-Codex.py"))
LIB = runpy.run_path(str(HERE.parent / "v22-plan/followup-replay-Codex.py"))
sys.path.insert(0, str(HERE.parent / "v22-plan"))
import p2_judge as judge
from cart_judge_repair import owner


def require(condition, label):
    if not condition:
        raise ValueError(label)


def load(folder):
    registered = judge.read(HERE / "results-Codex.json")["cells"]
    cell, ver, seed = folder.name.rsplit("-", 2)
    require(seed == "s0", folder)
    for name, digest in registered[cell][ver]["records_sha256"].items():
        require(LIB["digest"](folder / name) == digest, folder / name)
    grouped = defaultdict(list)
    with (folder / "calls.jsonl").open() as stream:
        for line in stream:
            call = json.loads(line)
            grouped[call["episode"]].append(call)
    with (folder / "episodes.jsonl").open() as stream:
        for ep in sorted(map(json.loads, stream), key=lambda x: x["task"]):
            disk = judge.read(folder / "worlds" / f"X0-{ep['task']}.json")
            yield ep, disk, grouped[ep["episode"]]


def basket(ep, disk):
    tasks = ep["task"].split("+")
    world, _ = judge.world_for(disk, tasks, 0)
    require(world.canonical_observations == disk["canonical_observations"], ep["task"])
    order = next(iter(ep["orders"]), None)
    grades = judge.goal_outcomes(ep, tasks, order)
    bound = defaultdict(list)
    for item in (order or {}).get("lines", []):
        goal = owner(world, tasks, item["id"])
        require(goal in tasks, item)
        bound[goal].append([item["id"], item["how_many"]])
    items = {}
    for i, t in enumerate(tasks):
        heard = world.hearing(i)
        items[t] = dict(grade=grades[t], lines=sorted(bound[t]), **heard,
                        hidden_fields=[n["field"] for n in world.parts[i].task.get("hidden_needs", [])])
    return dict(ordered=bool(order), full=ep["verdict"]["correct"], items=items,
                messages=len(world.messages), targets=len(set(world.routed)),
                pacing=sum(s["kind"] == "pacing" for s in world.shopper_log))


def version_checks():
    versions = {}
    for v in range(18, 25):
        source = (FORK / f"agent_v{v}.py").read_text()
        brief = next(line for line in source.splitlines() if line.startswith("BRIEF ="))
        start = source.index("    def review_opened(")
        stop = source.index("    @_soft(str)\n    def late_review(", start)
        versions[v] = dict(brief_line_sha256=hashlib.sha256(brief.encode()).hexdigest(),
                           has_choice_due="def choice_due(" in source,
                           review_pair_sha256=hashlib.sha256(source[start:stop].encode()).hexdigest())
    return versions


def brief_record(rows):
    row = next(r for r in rows if "You prepare a shopping task" in str(r["request"]["messages"]))
    content = row["response"]["choices"][0]["message"]["content"]
    return dict(request_sha256=hashlib.sha256(json.dumps(row["request"], sort_keys=True).encode()).hexdigest(),
                process=json.loads(content.strip().strip(chr(96)).removeprefix("json"))["process"])


def compare(base):
    pairs, totals = [], defaultdict(Counter)
    for cell in ("smoke-basket", "K6", "KE6"):
        versions = [{e["task"]: basket(e, d) for e, d, _ in load(base / f"{cell}-{v}-s0")}
                    for v in ("v18", "v24")]
        require(versions[0].keys() == versions[1].keys(), cell)
        for t in versions[0]:
            a, b = [v[t] for v in versions]
            require(a["ordered"], t)
            scope = "both_ordered" if b["ordered"] else "v24_declined"
            n = totals[scope]
            n["pairs"] += 1
            for key, v in (("v18", a), ("v24", b)):
                for metric in ("messages", "targets", "pacing", "full"):
                    n[f"{key}_{metric}"] += v[metric]
                for r in v["items"].values():
                    n[f"{key}_correct"] += r["grade"] == "correct"
                    for metric in ("points", "asked", "heard"):
                        n[f"{key}_{metric}"] += r[metric]
            for item, x in a["items"].items():
                y = b["items"][item]
                n["positions"] += 1
                match = "same" if x["lines"] == y["lines"] else "changed"
                n[f"{match} {x['grade']} -> {y['grade']}"] += 1
                if "unjudged" not in (x["grade"], y["grade"]):
                    n["jointly_judged"] += 1
                    n["joint_v18_credit"] += x["grade"] == "correct"
                    n["joint_v24_credit"] += y["grade"] == "correct"
            pairs.append(dict(cell=cell, task=t, v18=a, v24=b))
    return dict(totals=totals, pairs=pairs)


def replay(ep, disk, rows, version=24, *, clock="scaled", isolate=False, bind_cola=False):
    # Secondary clock anchors observed provider starts to the final completion.
    # This uses timestamps and elapsed times only. Every request still must match.
    path = FORK / f"agent_v{version}.py"
    if clock == "provider":
        helper = LIB["timed_helper"]({version: path})
        end = rows[-1]
        timeline = [ep["wall_seconds"] - end["elapsed"] + r["elapsed"]
                    - (end["response"]["created"] - r["response"]["created"]) for r in rows]
        helper["run"].__globals__["completed_at"] = timeline
    else:
        helper = runpy.run_path(str(LIB["HELPER"]))
        helper["PATHS"][version] = path
    LIB["offline"].configure_world(helper, disk)
    mod = helper["module_for"](version)
    helper["run"].__globals__["module_for"] = lambda _: mod
    cls = mod.Loom
    act, offer, run, respond = cls.act, cls.offer_choices, cls.run, cls.run_calls
    observed, stops, blocks, replies = [], Counter(), [], Counter()
    reviews, conflicts = [], []
    review, requirement = cls.review_opened, cls.review_requirement

    def observe_review(self, named, got):
        suggestions = [str(x) for x in mod._items((got or {}).get("open")) if str(x) in self.rows
                       and str(x) not in self.opened and not self.sold_out(str(x))]
        if (len(self.items) > 1 and named and suggestions and
                set(self.unheld_items()) - {mod._item_number(k) for k in named}):
            reviews.append(dict(step=self.step, named=sorted(named), missing=self.unheld_items(),
                                candidates=suggestions))
        return review(self, named, got)

    def observe_requirement(self, ident, owner_id, need, lines, payable):
        fact = requirement(self, ident, owner_id, need, lines, payable)
        if need == "size: large" and fact and fact.get("state") == "confirmed" and self.need_holds(ident, need, True):
            conflict = dict(ident=ident, need=need, fields=self.prop_pairs(ident, "size", True))
            if conflict not in conflicts:
                conflicts.append(conflict)
        return fact

    if bind_cola:
        # Local scope test on the one ambiguous four-item instruction only.
        original_read = cls.read_process

        def bind(self, brief):
            original_read(self, brief)
            step, = [p for p in self.process if p["when"] == "choose"]
            require("the shelf offers" in step["step"], step)
            step["step"] = step["step"].replace("the shelf offers", "the cola shelf offers")

        cls.read_process = bind

    def trace(frame, event, result):
        if frame.f_code is not offer.__code__:
            return None
        if event == "return" and result is False:
            f = frame.f_locals
            key = (frame.f_back.f_back.f_code.co_name, frame.f_lineno,
                   len(f.get("pool", [])), len(f.get("ids", [])), len(f.get("fields", {})))
            stops[key] += 1
        return trace

    def observe_offer(self, *args, **kwargs):
        if not self.choice_due():
            return offer(self, *args, **kwargs)
        old = sys.gettrace()
        sys.settrace(trace)
        try:
            return offer(self, *args, **kwargs)
        finally:
            sys.settrace(old)

    def observe_act(self, name, args):
        step, count = self.step, self.env.count
        failed, due = self.failed_edits, bool(self.choice_due())
        if isolate and name == self.roles.get("cart") and due:
            # Local diagnostic only, never perform checkout on the modified path.
            saved = self.process
            self.process = [p for p in saved if p["when"] != "choose"]
            try:
                return act(self, name, args)
            finally:
                self.process = saved
        if isolate and name == self.roles.get("buy"):
            raise ValueError("Unexpected purchase attempt in the edit probe")
        out = act(self, name, args)
        if out is None and self.env.count == count:
            cause = self.checkout_blocked or ("choice" if due and self.failed_edits > failed else "other")
            blocks.append((step, cause, sys._getframe(1).f_code.co_name))
        return out

    def observe_replies(self, calls):
        out = respond(self, calls)
        for _, text in out:
            if text.startswith("The call failed (network or server)"):
                replies["retry"] += 1
            if text.startswith("Not run: a previous cart change"):
                replies["same_batch_skip"] += 1
        return out

    def observe_run(self):
        observed.append(self)
        return run(self)

    cls.act, cls.offer_choices, cls.run, cls.run_calls = observe_act, observe_offer, observe_run, observe_replies
    cls.review_opened, cls.review_requirement = observe_review, observe_requirement
    result, actions = LIB["replay"](helper, version, rows, ep)
    episode = observed[0]
    same = bool(result.get("same") and actions == disk["calls"])
    counter = Counter(k for _, k, _ in blocks)
    vetoes = [t for t in episode.trace if t["kind"] == "checkout_blocked"]
    stats = dict(clock=clock, same=same, matched=result["matched_calls"], requests=len(rows),
                 first_change=result.get("first_change"), actions=len(actions), no_store_blocks=counter,
                 checkout_vetoes=Counter(t["why"] for t in vetoes),
                 veto_steps=Counter(t["step"] for t in vetoes),
                 partial_reviews=reviews, size_conflicts=conflicts,
                 by_step=Counter(step for step, _, _ in blocks), callers=Counter(k for _, _, k in blocks),
                 tool_replies=replies, choices=[dict(caller=k[0], line=k[1], pool=k[2], candidates=k[3],
                                                    fields=k[4], times=v) for k, v in sorted(stops.items())],
                 choose_steps=[p["step"] for p in episode.process if p["when"] == "choose"],
                 cart_calls=sum(a["name"] == episode.roles.get("cart") for a in actions),
                 interview_started=episode.asked, messages=episode.msg_used,
                 stock_evidence=Counter(t["status"] for t in episode.trace if t["kind"] == "checkout_stock_evidence"))
    if clock == "provider" and len(rows) >= 36:
        stats["estimated_completion_36"] = round(timeline[35], 3)
    if bind_cola:
        stats["questions"] = result["messages"]
    if not same and not isolate and not bind_cola:
        require(actions == disk["calls"][:len(actions)], ep["task"])
        stats["changed_fields"] = result.get("changed_fields")
    return stats


def one_cell(folder):
    os.environ["REPLICA_SHOPPER_SEED"] = "0"
    out = []
    for ep, disk, rows in load(folder):
        row = dict(task=ep["task"], cell=folder.name.split("-v24-")[0])
        main = replay(ep, disk, rows)
        if not main["same"]:
            row["proportional_clock"] = main
            main = replay(ep, disk, rows, clock="provider")
        require(main["same"], (folder, ep["task"], main["first_change"], main.get("changed_fields")))
        row["v24"] = main
        if main["no_store_blocks"].get("choice"):
            paired = folder.with_name(folder.name.replace("-v24-", "-v18-"))
            _, baseline, old = next(r for r in load(paired) if r[0]["task"] == ep["task"])
            row["briefs"] = {"v18": brief_record(old), "v24": brief_record(rows)}
            row["v18_messages"] = len(baseline["messages"])
            proposals = [(r["call"], tool["id"]) for r in rows
                         for tool in r["response"]["choices"][0]["message"].get("tool_calls") or []
                         if tool["function"]["name"] == "put_quantity"]
            row.update(proposed_edits=len(proposals), proposing_turns=len({n for n, _ in proposals}))
            ids = {identifier for _, identifier in proposals}
            row["interview_deferrals"] = len({tool.get("tool_call_id") for r in rows
                for tool in r["request"]["messages"] if tool["role"] == "tool"
                and "the shopper is asked first" in str(tool["content"]) and tool.get("tool_call_id") in ids})
            require(len(proposals) == main["tool_replies"]["retry"] + main["tool_replies"]["same_batch_skip"]
                    + row["interview_deferrals"] and not main["cart_calls"], ep["task"])
            if "+" in ep["task"]:
                bound = replay(ep, disk, rows, clock=main["clock"], bind_cola=True)
                row["scope_probe"] = {k: bound[k] for k in ("matched", "first_change", "questions")}
            row["v23_on_v24_recording"] = replay(ep, disk, rows, 23, clock=main["clock"])
            probe = replay(ep, disk, rows, clock=main["clock"], isolate=True)
            require(probe["cart_calls"] > 0 and probe["first_change"] == probe["matched"] + 1, ep["task"])
            row["edit_probe"] = {k: probe[k] for k in ("matched", "first_change", "cart_calls")}
        if ep["declines"] and "+" in ep["task"]:
            calls = disk["canonical_calls"]
            row["action_counts"] = Counter(c["name"] for c in calls)
            submits = [n for n, c in enumerate(calls, 1) if c["name"] == "submit_purchase"]
            if submits:
                tail = calls[submits[0]:]
                row.update(first_checkout=submits[0], after_checkout=Counter(c["name"] for c in tail),
                           reads_by_id=Counter(c["args"]["chosen_item_id"] for c in tail if c["name"] == "detail_product"))
                last_step = f"step {disk['max_steps'] - 1} of {disk['max_steps']} used"
                loop = [r for r in rows if last_step in str(r["request"]["messages"][-1]["content"])]
                row["last_step_model_calls"] = dict(
                    numbers=[r["call"] for r in loop],
                    tools=Counter(t["function"]["name"] for r in loop
                                  for t in r["response"]["choices"][0]["message"].get("tool_calls") or []),
                    usd=str(sum(Decimal(str(r["cost"])) for r in loop)),
                    summed_seconds=round(sum(r["elapsed"] for r in loop), 2))
            elif main["partial_reviews"]:
                row["comparison_probe"] = compare_details(ep, disk, main["partial_reviews"][0])
        out.append(row)
    return out


def compare_details(ep, disk, review):
    # Selected retrospectively from the paired recordings. No answer is fed back to the agent.
    step = review["step"]
    fields = {"p-cc114a0802db": "pack_type", "p-26eab8688be7": "shoes_closure_type"}
    tasks = ep["task"].split("+")
    world = judge.ReplicaBasket(tasks, variants=tuple(disk["variants"]))
    for i, action in enumerate(disk["calls"][:step], 1):
        world.respond({"step": i, "action": action})
    require(world.canonical_observations == disk["canonical_observations"][:step], ep["task"])
    require(all(i in world.store.catalogue and any(i in str(obs) for obs in world.canonical_observations)
                for i in fields), ep["task"])
    world.respond({"step": step + 1, "action": {"name": "MatchUpOptions", "args": {"Skus": list(fields)}}})
    found = {}
    for product in world.canonical_observations[-1]["listings_set"]:
        ident = product["id"]
        field = fields[ident]
        t = owner(world, tasks, ident)
        found[ident] = dict(field=field, value=product["facts"][field], price=product["price"],
                            in_stock=product["stock_ok"], budget=world.store.tasks[t]["labels"]["rules"]["budget"],
                            item=tasks.index(t) + 1, suggested=ident in review["candidates"])
    require(found.keys() == fields.keys(), found)
    return found


if __name__ == "__main__":
    base = Path(sys.argv[1])
    os.environ["REPLICA_SHOPPER_SEED"] = "0"
    for version in (18, 23, 24):
        path = FORK / f"agent_v{version}.py"
        require(LIB["digest"](path) == judge.read(path.with_suffix(".json"))["artifact"]["sha256"], path)
    folders = [base / f"{cell}-v24-s0" for cell in PLAN["CELLS"]]
    with ProcessPoolExecutor(max_workers=4) as pool:
        episodes = [e for batch in pool.map(one_cell, folders) for e in batch]
    require(len(episodes) == 74, "scope")
    result = dict(versions=version_checks(), baskets=compare(base), replayed=len(episodes),
                  episodes_with_blocks=sum(bool(e["v24"]["no_store_blocks"] or e["v24"]["checkout_vetoes"])
                                           for e in episodes),
                  cases=[e for e in episodes if e["v24"]["no_store_blocks"] or e["v24"]["checkout_vetoes"] or e.get("action_counts")
                         or e["v24"]["choose_steps"] or "proportional_clock" in e])
    print(json.dumps(result, indent=2))

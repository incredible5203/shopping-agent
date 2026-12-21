"""Recompute the two review tables from the released scores and traces. Offline only."""
import csv
import hashlib
import io
import json
import lzma
import re
import sys
from collections import Counter
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
RACE = "05a46bda-6def-42c7-b19f-dfd7c6bbfde5"
COMMON = "5FRa6"
A, B = "w-9e21f67f70e9", "w-c64a9248c480"
VERSIONS = {
    "train": (9, "06b28192-064b-748c-8000-9342aec7f79c"),
    "jasmine": (3, "06b2818f-d1dd-796f-8000-39a04826feb4"),
    "kite": (1, "06b280a4-e8c6-7f6b-8000-13890219d62f"),
    "Marklatte": (14, "06b22c03-a082-7fd5-8000-7c5c8fb2e232"),
}
SOURCES = {
    "fork_2/agent_v81.py": "638a5d367ebd9fde9faaea157508779150d3daa8a462087429cb7fc3777cbd94",
    "fork_5/agent_v45.py": "530afe96f7c84ba1ff45fe0a7c2544d5e4bd7885621454a2d2611c41ba4bc971",
    "fork_4/agent_v63.py": "b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284",
}
DIGESTS = {
    "../race60-Codex_train/field-Codex_train.jsonl.xz": "b8a56bb500b8cae666dc27b2cdc38d58a7fe82a60a1636b74a69356030d89f63",
    "../race60-Codex_train/feedback-Codex_train.jsonl.xz": "d6a57e00275b075d41090d571ed272dbce3f92869054156535fa8f733cf8c4e3",
    "qualification_jasmine.json.xz": "7e45137b844804bbe59cc4ea708856f59e2031ea1e2593356be56490bd999604",
    "qualifying_traces_jasmine.jsonl.xz": "e2be50d36c1eec6dbaa827e13c1857434da58dce4f4dfa37bdddc486faccb70f",
}


def snapshot(file):
    path = HERE / file
    assert hashlib.sha256(path.read_bytes()).hexdigest() == DIGESTS[file]
    with lzma.open(path) as src:
        for line in src:
            yield json.loads(line)


def table(name, rows):
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    path = HERE / (name + "_jasmine.csv")
    if "--write" in sys.argv:
        path.write_text(out.getvalue(), encoding="utf-8")
    assert out.getvalue().encode() == path.read_bytes(), name


def field():
    race, history, *rest = snapshot("../race60-Codex_train/field-Codex_train.jsonl.xz")
    assert race["race"]["race_id"] == history["races"][0]["race_id"] == RACE
    roster = {x["agent_version_id"]: x for x in race["qualifiers"]}
    assert len(roster) == race["race"]["scored_count"] == 121
    assert history["races"][0]["qualifier_count"] == 130
    top = sorted((x["race_score"] for x in roster.values()), reverse=True)[:61]
    assert abs(sum(top) / 61 - history["races"][0]["top50_mean"]) < 1e-10
    assert {s["agent_name"] for s in rest[:4]} == set(VERSIONS)
    for status in rest[:4]:
        name = status["agent_name"]
        vid = status["agent_version_id"]
        row = roster[vid]
        assert (status["version_number"], vid) == VERSIONS[name]
        assert (row["agent_name"], row["version_number"]) == (name, status["version_number"])
        if name != "Marklatte":
            assert row["eliminated_at"] and status["eliminated_in_race_number"] == 60
    scores, items, runs, validators, zeros = {}, {}, set(), set(), Counter()
    for data in rest[4:]:
        vid = data["agent_version_id"]
        name = roster[vid]["agent_name"]
        if name in VERSIONS:
            assert vid == VERSIONS[name][1]
        groups = data["generated_results"]
        assert vid not in scores and len(groups) == 2
        assert len({g["identity"]["validator_hotkey"] for g in groups}) == 2
        assert len(data["problems"]) == 90 and all(p["race_id"] == RACE for p in data["problems"])
        assert abs(sum(g["identity"]["score"] for g in groups)/2 - roster[vid]["race_score"]) < .000051
        scores[vid] = Counter()
        for g in groups:
            meta, records = g["identity"], g["items"]
            run = meta["eval_run_id"]
            assert run not in runs and records["eval_run_id"] == run
            runs.add(run)
            validators.add(meta["validator_hotkey"])
            assert meta["status"] == "SUCCESS" and meta["agent_version_id"] == vid
            env = meta["environment"]
            assert (env["catalog_epoch"], env["runtime_version"], env["contract_version"]) == (
                "cw-b55c08b9d312", "4.1.0", "oro.world.contract.8")
            group = records["items"]
            assert len(group) == records["persisted_item_count"] == records["expected_item_count"] == 90
            assert len({x["item_id"] for x in group}) == 90
            assert abs(sum(x["paid_reward"] for x in group)/90 - meta["score"]) < .000051
            for x in group:
                eid = x["episode_result_id"]
                assert x["validator_hotkey"] == meta["validator_hotkey"] and x["eval_run_id"] == run
                assert eid not in items and x["status"] == "completed" and x["paid_reward"] in (0, 1)
                items[eid] = (name, x)
                scores[vid][x["family"], x["item_id"]] += int(x["paid_reward"])
                zeros[vid] += x["step_count"] == 0
        assert sum(scores[vid].values()) == round(roster[vid]["race_score"] * 180)
    assert len(runs) == 242 and len(items) == 21780 and len(validators) == 6
    assert scores.keys() == roster.keys()
    tasks = set(next(iter(scores.values())))
    assert all(set(s) == tasks for s in scores.values())
    assert Counter(w for w, t in tasks) == {A: 45, B: 45}
    old = (HERE.parent / "race57-59-claude-review/sections/A_inventory.md").read_text()
    old_tasks = set(re.findall(r"t-[a-f0-9]{10}", old))
    assert len(old_tasks) == 270 and old_tasks.isdisjoint(t for w, t in tasks)
    assert A not in old and B not in old
    assert sorted(zeros.values(), reverse=True)[:6] == [180, 34, 11, 11, 7, 0]
    keep = [v for v, r in roster.items() if not r["eliminated_at"]]
    normal = [v for v in keep if roster[v]["qualification_type"] != "INCUMBENT"]
    print("retained, non-incumbent, min passes, max eliminated, n at 58", len(keep), len(normal),
          min(sum(scores[v].values()) for v in normal),
          max(sum(s.values()) for v, s in scores.items() if v not in keep),
          sum(sum(s.values()) == 58 for s in scores.values()))
    returned = [r["window"] for r in roster.values() if not r["window"][1]["is_seed"]]
    assert all(w[1]["race_number"] == 59 for w in returned)
    gains = [round(w[0]["raw_score"]*180) - round(w[1]["raw_score"]*180) for w in returned]
    print("returning, min/median/max gain", len(gains), min(gains), median(gains), max(gains))
    for world in (A, B):
        counts = {v: sum(n for (w, _), n in s.items() if w == world) for v, s in scores.items()}
        print(world, "median all/retained", median(counts.values()), median(counts[v] for v in keep))
    qualification, = snapshot("qualification_jasmine.json.xz")
    assert qualification["agent_version_id"] == VERSIONS["jasmine"][1]
    q = [g for g in qualification["generated_results"] if len(g["items"]["items"]) == 30]
    assert len(q) == 2 and any(g["identity"]["validator_hotkey"].startswith(COMMON) for g in q)
    assert len({x["item_id"] for g in q for x in g["items"]["items"]}) == 30
    for g in q:
        assert g["identity"]["environment"]["runtime_version"] == "4.0.0"
        assert sum(x["paid_reward"] for x in g["items"]["items"]) == 25
        assert all(x["step_count"] > 0 for x in g["items"]["items"])
    return scores, items, tasks


def episode(x, item, name, labels, used):
    assert x["phase"] == "RACE" and x["query"] is None
    assert (x["task_id"], x["family"], x["step_count"], x["paid_reward"]) == (
        item["item_id"], item["family"], item["step_count"], item["paid_reward"])
    assert x["passed"] == bool(x["paid_reward"]) == (x["failure_category"] is None)
    if name == "jasmine":
        assert not x["interaction"] and x["end_reason"] == "agent_stopped"
        assert x["failure_category"] == "did_not_finish" and x["termination_code"] == "unknown"
    calls = [c for turn in x["interaction"] for c in turn["calls"]]
    assert len(calls) == x["tool_call_count"] == x["step_count"] and x["search_call_count"] == 0
    task, world = x["task_id"], x["family"]
    row = dict(agent=name, world=world, task=task, validator=item["validator_hotkey"][:5],
               episode=x["episode_result_id"], outcome=x["failure_category"] or "pass",
               end=x["termination_code"], steps=len(calls), searches=0, asks=0, adds=0, drops=0,
               notice=False, refusal="", next_action="", reply_group="", final_visible_skus="",
               common_winner_visibility="", matched_cart="", model_query=False)
    found, detail, snapshots, last = set(), set(), set(), None
    for i, c in enumerate(calls):
        tool, args, raw = c["tool_name"], c["args"], c["observation"]
        o = raw.get("nozupu", raw.get("fefobu", raw))
        if raw.keys() & {"zuze", "nujiti", "refusal"}:
            row["notice"] = True
        if raw.get("refusal"):
            assert not row["refusal"]
            row["refusal"] = tool
            row["next_action"] = calls[i+1]["tool_name"] if i+1 < len(calls) else "stop"
        if tool in {"checkout", "FinalizeSelection", "passNow", "PassRequest"}:
            assert args == {}
        if tool in {"SayBuyer", "askBuyer"}:
            row["asks"] += 1
        if tool in {"SearchListings", "browseDepartment", "locateItems"}:
            row["searches"] += 1
            query = " ".join(str(a) for a in args.values())
            marker = "ROT" if world == A else "LUV"
            if re.search(r"\b" + marker + r"\s*\d{4}\b", query, re.I):
                row["model_query"] = True
            for product in o.get("found_items_list", o.get("search_matches", [])):
                found.add(product.get("id") or product.get("pid_ref"))
        if tool in {"InspectPage", "describe"}:
            detail.add(o.get("id") or o.get("pid_ref"))
        if tool == "LineUpListings":
            detail.update(p["id"] for p in o.get("found_items_list", []))
        if tool in {"HoldSelection", "holdToCart"}:
            add = args["NumberWanted"] > 0 if tool == "HoldSelection" else args["stepKind"] == "place"
            row["adds" if add else "drops"] += 1
            last = None  # An edit invalidates an older observed total, even on the last step.
        if tool in {"BagList", "holdToCart"}:
            lines = tuple(sorted((p.get("id") or p.get("pid_ref"), p.get("units", p.get("item_pieces")))
                                 for p in o.get("bag_items", o.get("selection", []))))
            last = (lines, o.get("amount_due", o.get("order_amount_due")))
            if lines and last[1] is not None:
                snapshots.add(last)
    if last:
        row["final_visible_skus"] = len(last[0])
    if name in {"kite", "train"} and row["end"] == "placed_order" and row["outcome"] in {
            "pass", "process_requirement_missed"}:
        texts = [s["shopper_message"] for s in x["interaction"] if s.get("shopper_message")]
        assert len(texts) == row["asks"] == (2 if world == A else 3)
        used.update(texts)
        tags = {labels[t] for t in texts}
        row["reply_group"] = "specific" if "specific" in tags else "+".join(sorted(tags))
    return row, (found, detail, snapshots, last)


def main():
    for source, digest in SOURCES.items():
        assert hashlib.sha256((REPO / "forks" / source).read_bytes()).hexdigest() == digest
    scores, items, tasks = field()
    labels = json.loads((HERE / "replies_jasmine.json").read_text())["text_labels"]
    rows, evidence, used = {}, {}, Counter()
    for x in snapshot("../race60-Codex_train/feedback-Codex_train.jsonl.xz"):
        agent, item = items[x["episode_result_id"]]
        key = agent, item["validator_hotkey"][:5], item["item_id"]
        assert key not in rows and agent in VERSIONS
        rows[key], evidence[key] = episode(x, item, agent, labels, used)
    assert len(rows) == 720 and set(used) == set(labels) and sum(used.values()) == 364
    for w, task in tasks:
        winner = "Marklatte", COMMON, task
        win = rows[winner]
        cart = evidence[winner][-1]
        for name in ("train", "kite"):
            key = name, COMMON, task
            r = rows[key]
            if win["outcome"] != "pass" or win["end"] != "placed_order" or not cart or not cart[0]:
                continue
            ids = {p for p, qty in cart[0]}
            found, detail, snapshots, last = evidence[key]
            r["common_winner_visibility"] = (
                "detail" if ids <= detail else "search" if ids <= found | detail else "missing")
            r["matched_cart"] = cart in snapshots
    data = [rows[k] for k in sorted(rows)]
    assert sum(r["steps"] for r in data) == 21000
    assert sum(bool(r["reply_group"]) for r in data) == 152
    for name in ("train", "kite"):
        assert sum(bool(r["common_winner_visibility"]) for r in data if r["agent"] == name) == 33
    table("episodes", data)
    by_task = []
    for world, task in sorted(tasks):
        counts = {name: scores[v][world, task] for name, (_, v) in VERSIONS.items()}
        for name in counts:
            results = [r for r in data if r["agent"] == name and r["task"] == task]
            assert len(results) == 2 and sum(r["outcome"] == "pass" for r in results) == counts[name]
        model = {r["agent"] for r in data if r["task"] == task and r["model_query"]}
        by_task.append(dict(world=world, task=task, field_passes=sum(s[world, task] for s in scores.values()),
                            model_consensus=len(model) == 3, **counts))
    table("tasks", by_task)
    for world in (A, B):
        t = [r for r in by_task if r["world"] == world]
        y = [r["field_passes"] for r in t]
        m = [r for r in t if r["model_consensus"]]
        live = [r for r in data if r["world"] == world]
        print(world, "total/zero/50%/80%/median", sum(y), y.count(0), sum(x >= 121 for x in y),
              sum(x >= 194 for x in y), median(y), "model group", len(m), sum(r["field_passes"] for r in m),
              "searches", sum(r["searches"] for r in live), "direct refusal",
              len({r["task"] for r in live if r["refusal"]}), sum(bool(r["refusal"]) for r in live),
              sum(r["outcome"] == "pass" for r in live if r["refusal"]))
    for name in VERSIONS:
        d = [r for r in data if r["agent"] == name]
        main = [r for r in d if r["validator"] == COMMON]
        def winner_pass(r):
            return rows["Marklatte", COMMON, r["task"]]["outcome"] == "pass"
        lost = [r for r in main if winner_pass(r) and r["outcome"] != "pass"]
        decline = [r for r in d if r["end"] == "declined" and r["outcome"] != "pass"]
        print(name, "A/B, >=50%, both/one/neither",
              [sum(r[name] for r in by_task if r["world"] == w) for w in (A, B)],
              sum(r[name] for r in by_task if r["field_passes"] >= 121), Counter(r[name] for r in by_task))
        print("  outcomes", Counter((r["end"], r["outcome"]) for r in d))
        print("  bad declines: total, added, dropped, no notice", len(decline),
              *(sum(bool(r[k]) for r in decline) for k in ("adds", "drops")), sum(not r["notice"] for r in decline))
        print("  paired", Counter((r["outcome"] == "pass", winner_pass(r)) for r in main),
              "losses", Counter(r["outcome"] for r in lost))
        print("  visibility in losses", Counter(r["common_winner_visibility"] for r in lost),
              "exact observed matches", [r["task"] for r in lost if r["matched_cart"]])
        print("  dialogue", Counter((r["outcome"], r["reply_group"]) for r in d if r["reply_group"]))
        print("  ordered", Counter((str(r["final_visible_skus"] or "?"), r["outcome"])
                                   for r in d if r["end"] == "placed_order"))
        print("  direct refusal", Counter((r["refusal"], r["outcome"] == "pass") for r in d if r["refusal"]))
    qualification, = snapshot("qualification_jasmine.json.xz")
    qualifying_ids = {x["episode_result_id"] for g in qualification["generated_results"]
                      if len(g["items"]["items"]) == 30 for x in g["items"]["items"]}
    assert len(qualifying_ids) == 60
    assert qualifying_ids == {x["episode_result_id"] for x in snapshot("qualifying_traces_jasmine.jsonl.xz")}
    for path in HERE.glob("*.md"):
        episodes = set(re.findall(r"/episode-results/([0-9a-f-]+)/feedback", path.read_text()))
        allowed = {r["episode"] for r in data}
        if path.name == "generalization_jasmine.md":
            allowed.update(qualifying_ids)
        assert episodes <= allowed
        for target in re.findall(r"\]\(([^)]+)\)", path.read_text()):
            if not target.startswith(("https://", "#")):
                assert (HERE / target.split("#")[0]).exists(), target
    print("Verified 121 versions, 242 runs, 21,780 results, 720 traces and 364 coded replies.")


if __name__ == "__main__":
    main()

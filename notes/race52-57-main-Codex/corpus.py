"""Verify the frozen public feedback and export shopper-reply examples offline."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
BASE = "https://api.oroagents.com/v1/public/"
RACES = range(52, 58)
# Names observed in these 18 worlds, for browsing the archive only.
RETRIEVAL = set("""
shelf_narrow listings_query ItemsQuery query_listings sift_inventory
SeekListings seekItems hunt_items list_range list SeekItems itemsHunt
locate_listings explore_aisle browse_range query_items RangeBrowse ListingsSeek
seekListings LookupListings SearchListings items_query RangeSift ListingsQuery
LookupItems ExploreRange
""".split())


def require(test, context):
    if not test:
        raise ValueError(f"Inconsistent public data at {context}")


def encode(row):
    return (json.dumps(row, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n").encode()


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check_roster(source, race):
    """Match two validators by task and family. Problem UUID order has no task mapping."""
    doc = source["body"]
    vid, rid = doc["agent_version_id"], race["race_id"]
    require(source["url"] == f"{BASE}agent-versions/{vid}/problems?race_id={rid}", vid)
    require(doc["suite_id"] == 160 and doc["qualifying_tasks"] == [], vid)
    problems = doc["problems"]
    ids = {p["problem_id"] for p in problems}
    require(len(problems) == len(ids) == 90 and all(
        p["phase"] == "RACE" and p["race_id"] == rid for p in problems), vid)
    counts = Counter(p["category"] for p in problems)
    require(sorted(counts.values()) == [30, 30, 30], rid)
    groups = doc["generated_results"]
    require(len(groups) == len({g["identity"]["validator_hotkey"] for g in groups}) == 2, vid)
    tasks, environments, episodes = [], [], {}
    for group in groups:
        run, batch = group["identity"], group["items"]
        run_id = run["eval_run_id"]
        require(run["suite_id"] == 160 and run["agent_version_id"] == vid
                and run["status"] == "SUCCESS" and run["detail_released"] is True
                and batch["detail_released"] is True and batch["eval_run_id"] == run_id
                and batch["execution_kind"] == run["execution_kind"] == "envpack"
                and batch["expected_item_count"] == batch["persisted_item_count"]
                == len(batch["items"]) == 90, run_id)
        environments.append(run["environment"])
        tasks.append({it["item_id"]: it["family"] for it in batch["items"]})
        require(Counter(tasks[-1].values()) == counts, run_id)
        for item in batch["items"]:
            eid = item["episode_result_id"]
            require(eid and eid not in episodes and item["eval_run_id"] == run_id
                    and item["validator_hotkey"] == run["validator_hotkey"]
                    and item["item_kind"] == "envpack_episode", eid)
            episodes[eid] = item
    require(tasks[0] == tasks[1] and environments[0] == environments[1], vid)
    return (ids, tasks[0], environments[0]), episodes


def episode_row(envelope, line, expected):
    body = envelope["body"]
    eid = body["episode_result_id"]
    require(eid in expected and envelope["url"] == f"{BASE}episode-results/{eid}/feedback", eid)
    it = expected.pop(eid)
    steps = body["interaction"]
    require(body["phase"] == "RACE" and body["schema_version"] == "oro.episode_feedback.v1"
            and body["family"] == it["family"] and body["task_id"] == it["item_id"]
            and body["query"] is None and body["outcome"] == it["status"]
            and body["paid_reward"] == it["paid_reward"]
            and it["verdict_status"] == ("passed" if body["passed"] else "failed")
            and len(steps) == body["step_count"] == it["step_count"]
            and sum(len(s["calls"]) for s in steps) == body["tool_call_count"], eid)
    dialogue, examples = [], []
    for pos, step in enumerate(steps, 1):
        require(pos == step["step_index"] and step["turn"] is None, eid)
        question, reply = step["message"], step["shopper_message"]
        if question is not None or reply is not None:
            require(isinstance(question, str) and isinstance(reply, str) and question and reply, eid)
            dialogue.append(dict(step=pos, agent=question, shopper=reply))
        for call in step["calls"]:
            if len(examples) < 2 and call["tool_name"] in RETRIEVAL:
                examples.append(dict(step=pos, tool=call["tool_name"], args=call["args"]))
    return dict(episode_result_id=eid, line=line, retrieval_examples=examples, dialogue=dialogue)


def derive():
    folder = ROOT / "source"
    source = folder / "rosters.json.xz"
    with lzma.open(source) as handle:
        data = json.load(handle)
    exclusion = data["qualifying_exclusion"]
    qids, qtasks = set(exclusion["problem_ids"]), set(exclusion["task_ids"])
    require(len(qids) == len(qtasks) == 30 and exclusion["url"] == BASE + "suites/160/problems", "suite")
    require([x["race"]["race_number"] for x in data["races"]] == list(RACES), "race numbers")
    rows, reports, seen = [], [], set()
    for entry in data["races"]:
        race = entry["race"]
        n, rid = race["race_number"], race["race_id"]
        require(race["status"] == "RACE_COMPLETE" and race["suite_id"] == 160
                and entry["url"] == BASE + "races/" + rid, n)
        primary, other = entry["rosters"]
        winner, peer = (x["body"]["agent_version_id"] for x in (primary, other))
        require(winner == race["winner_agent_version_id"] and winner != peer
                and peer in entry["listed_version_ids"], n)
        identity, expected = check_roster(primary, race)
        comparison, extra = check_roster(other, race)
        require(identity == comparison and expected.keys().isdisjoint(extra), n)
        ids, tasks, environment = identity
        require(qids.isdisjoint(ids) and qtasks.isdisjoint(tasks)
                and seen.isdisjoint(expected) and seen.isdisjoint(extra), n)
        seen.update(expected)
        seen.update(extra)
        by_task = defaultdict(list)
        archive = folder / f"race{n}.jsonl.xz"
        with lzma.open(archive) as handle:
            for line, raw in enumerate(handle, 1):
                envelope = json.loads(raw)
                row = episode_row(envelope, line, expected)
                by_task[envelope["body"]["task_id"]].append(row)
        require(not expected and by_task.keys() == tasks.keys(), n)
        for tid, family in sorted(tasks.items()):
            pair = sorted(by_task[tid], key=lambda x: x["episode_result_id"])
            require(len(pair) == 2 and any(e["dialogue"] for e in pair), tid)
            rows.append(dict(race_number=n, phase="RACE", task_id=tid, family=family,
                             initial_request=None, episodes=pair))
        episodes = [e for pair in by_task.values() for e in pair]
        reports.append(dict(race_number=n, race_url=entry["url"], completed_at=race["race_completed_at"],
                            environment=environment, primary=race["winner_agent_name"],
                            primary_listed=winner in entry["listed_version_ids"],
                            primary_url=primary["url"], comparison_url=other["url"],
                            tasks=len(tasks), by_family=dict(sorted(Counter(tasks.values()).items())),
                            episodes=len(episodes), exchanges=sum(len(e["dialogue"]) for e in episodes),
                            episodes_without_dialogue=sum(not e["dialogue"] for e in episodes),
                            archive=str(archive.relative_to(ROOT)), sha256=digest(archive)))
    require(len({r["task_id"] for r in rows}) == len(rows) == 540, "distinct public tasks")
    index = b"".join(map(encode, rows))
    report = dict(suite_id=160, phase="RACE", tasks=len(rows), initial_requests=0,
                  official_replay_available=False, qualifying_overlap=0,
                  episodes=sum(r["episodes"] for r in reports), exchanges=sum(r["exchanges"] for r in reports),
                  rosters_sha256=digest(source), tasks_sha256=sha256(index).hexdigest(), races=reports)
    return index, (json.dumps(report, indent=2) + "\n").encode()


def samples(index, races, count, seed):
    """One real first exchange per selected task. Keep linkage outside the model input."""
    groups = defaultdict(list)
    for line in index.splitlines():
        task = json.loads(line)
        if task["race_number"] in races:
            groups[task["race_number"], task["family"]].append(task)
    for (n, family), group in sorted(groups.items()):
        def rank(task):
            return sha256(f"{seed}/{n}/{task['task_id']}".encode()).digest()

        for task in sorted(group, key=rank)[:count]:
            ep = next(e for e in task["episodes"] if e["dialogue"])
            turn = ep["dialogue"][0]
            yield dict(race_number=n, family=family, task_id=task["task_id"],
                       episode_result_id=ep["episode_result_id"], step=turn["step"],
                       input={"agent_question": turn["agent"], "shopper_reply": turn["shopper"]})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("verify", help="rebuild both files in memory and compare every byte")
    sub.add_parser("index", help="write a new index and manifest from the included archives")
    export = sub.add_parser("export", help="emit historical dialogue examples as JSONL")
    export.add_argument("--race", action="append", type=int, choices=RACES)
    export.add_argument("--per-family", type=int, choices=range(1, 31), default=30)
    export.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    path, manifest = ROOT / "tasks.jsonl", ROOT / "manifest.json"
    if args.action == "export":
        index = path.read_bytes()
        require(sha256(index).hexdigest() == json.loads(manifest.read_bytes())["tasks_sha256"], path)
        for sample in samples(index, args.race or RACES, args.per_family, args.seed):
            sys.stdout.buffer.write(encode(sample))
        return
    index, report = derive()
    if args.action == "index":
        require(not path.exists() and not manifest.exists(), "output already exists")
        path.write_bytes(index)
        manifest.write_bytes(report)
    else:
        require(path.read_bytes() == index and manifest.read_bytes() == report, "index or manifest")
    info = json.loads(report)
    print(f"{info['tasks']} tasks, {info['episodes']} episodes, {info['exchanges']} exchanges")


if __name__ == "__main__":
    main()

"""Rebuild the race comparison from public responses. Run from private/oro with -IB."""
import csv
import hashlib
import io
import json
import lzma
from collections import Counter, defaultdict
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
RID = "f43c8185-a78c-445d-b3ae-15bd51aa6666"
BASE = "https://api.oroagents.com/v1/public/"
NAMES = ("fork4", "train", "jasmine", "SPAIN")
WORLDS = ("w-1db6ba0f3b01", "w-85262b6e066f", "w-e5163ac589ba")
BUCKETS = ("all", *WORLDS)
EXTRA = ("baby-v4", "Sonata", "MAGIC")
MESSAGES = ("nadohe", "najina", "pekovu")
CARTS = ("stash_selection", "addItem", "holdItem")
FINISH = {"buy_item", "refuse_request", "concludeOrder", "orderSelection", "passOrder"}


def read(name):
    with lzma.open(HERE / (name + ".jsonl.xz"), "rt", encoding="utf-8") as file:
        for line in file:
            yield json.loads(line)


def pretty(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def csv_text(rows):
    out = io.StringIO()
    writer = csv.DictWriter(out, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def calls(body):
    return [c for step in body["interaction"] for c in step["calls"]]


def qualify(race, people):
    assert race["race_id"] == RID and race["race_number"] == 58 and race["suite_id"] == 160
    assert race["status"] == "RACE_COMPLETE" and race["scored_count"] == len(people) == 142
    assert sum(bool(p["eliminated_at"]) for p in people) == 91
    for p in people:
        win = p["window"][0]
        assert win["race_id"] == RID and win["raw_score"] == p["race_score"]
        assert win["rank"] == 1 + sum(z["race_score"] > p["race_score"] for z in people)
    for name in NAMES + EXTRA:
        assert sum(p["agent_name"] == name for p in people) == 1
    for label in ("fork4-v11", "fork2-v48", "fork5-v14"):
        path, = Path("notes/submissions").glob(label + "-*/receipt.json")
        data = json.loads(path.read_text())
        record = data.get("qualifier", data)
        source = data.get("local_artifact", {})
        agent = Path(source.get("path") or data["agent_file"]).read_bytes()
        assert hashlib.sha256(agent).hexdigest() == (source.get("sha256") or data["local_sha256"])
        target, = [p for p in people if p["agent_version_id"] == record["agent_version_id"]]
        assert all(target[k] == record[k] for k in ("miner_hotkey", "agent_name"))
        assert target["eliminated_at"] and not target["is_discarded"]


def field():
    src = read("field")
    detail = next(src)
    race, people = detail["race"], detail["qualifiers"]
    qualify(race, people)
    lookup = {p["agent_version_id"]: p for p in people}
    assert len(lookup) == len(people)
    rosters, episodes, scores = {}, {}, {}
    labels, problems, env = {}, set(), {}
    for body in src:
        vid = body["agent_version_id"]
        p = lookup[vid]
        assert vid not in rosters and body["suite_id"] == 160 and not body["qualifying_tasks"]
        ids = {x["problem_id"] for x in body["problems"]}
        assert len(ids) == len(body["problems"]) == 90
        assert all(x["race_id"] == RID and x["phase"] == "RACE" for x in body["problems"])
        assert Counter(x["category"] for x in body["problems"]) == dict.fromkeys(WORLDS, 30)
        problems = problems or ids
        assert ids == problems
        runs = body["generated_results"]
        assert len(runs) == len({g["identity"]["validator_hotkey"] for g in runs}) == 2
        items = []
        for g in runs:
            r, batch = g["identity"], g["items"]
            assert r["agent_version_id"] == vid and r["status"] == "SUCCESS"
            assert r["detail_released"] and batch["detail_released"]
            assert r["eval_run_id"] == batch["eval_run_id"]
            env = env or r["environment"]
            assert env == r["environment"]
            rows = batch["items"]
            assert batch["expected_item_count"] == batch["persisted_item_count"] == len(rows) == 90
            tasks = {i["item_id"]: i["family"] for i in rows}
            labels = labels or tasks
            assert tasks == labels and Counter(tasks.values()) == dict.fromkeys(WORLDS, 30)
            for i in rows:
                assert i["eval_run_id"] == r["eval_run_id"] and i["validator_hotkey"] == r["validator_hotkey"]
                eid = i["episode_result_id"]
                assert eid and eid not in episodes
                assert i["paid_reward"] in (0, 1) and i["status"] == "completed"
                assert i["verdict_status"] == ("passed" if i["paid_reward"] else "failed")
                episodes[eid] = (p["agent_name"], i)
            assert abs(sum(i["paid_reward"] for i in rows) / 90 - r["score"]) <= .000051
            items.extend(rows)
        assert abs(sum(g["identity"]["score"] for g in runs) / 2 - p["race_score"]) < .000051
        rosters[vid] = items
        scores[vid] = Counter(i["item_id"] for i in items if i["paid_reward"])
    assert lookup.keys() == rosters.keys()
    return people, labels, scores, episodes, env, rosters


def signature(cart):
    return tuple(sorted((k, v) for k, v in cart.items() if v > 0))


def extract(name, body, item):
    eid = item["episode_result_id"]
    assert body["episode_result_id"] == eid and body["task_id"] == item["item_id"]
    assert body["phase"] == "RACE" and body["query"] is None and body["family"] == item["family"]
    assert body["passed"] == bool(item["paid_reward"]) and body["paid_reward"] == item["paid_reward"]
    assert body["step_count"] == len(body["interaction"]) == item["step_count"]
    assert bool(body["failure_category"]) != body["passed"]
    cart, seen = {}, set()
    tool_counts = Counter()
    changes, refs = [], []
    for c in calls(body):
        tool, obs = c["tool_name"], c["observation"]
        tool_counts[tool] += 1
        if not isinstance(obs, dict):
            continue
        for key in MESSAGES:
            if key in obs:
                changes.extend(obs[key])
        for key in ("nigeva", "gedo", "novu"):
            if key in obs:
                obs = obs[key]
                break
        if not isinstance(obs, dict):
            continue
        for entry in [obs] + [e for k in ("page_listings", "matches", "found_items_list")
                              for e in obs.get(k, []) if isinstance(e, dict)]:
            for key in ("memo_section", "annotations", "remarks_section"):
                note = str(entry.get(key)).lower()
                if "should be taken from" in note or "not from this item" in note:
                    refs.append(note)
        if tool == "stash_selection":
            cart = {x["product_id_code"]: x["qty_total"] for x in obs["current_selection"]}
        elif tool in ("addItem", "bagList"):
            cart = {x.get("ref", x.get("catalog_pid")): x.get("line_count", x.get("qty_total"))
                    for x in obs["selection_items"]}
        elif tool == "holdItem":
            cart[obs["catalog_pid"]] = obs["qty_total"]
        else:
            continue
        if signature(cart):
            seen.add(signature(cart))
    messages = [t["message"] for t in body["interaction"] if t["message"]]
    result = body["termination_code"]
    if result == "placed_order":
        assert signature(cart)
    return dict(agent=name, world=body["family"], task=body["task_id"], validator=item["validator_hotkey"],
                result=result, verdict=body["failure_category"] or "passed", end=body["end_reason"],
                steps=body["step_count"], messages=len(messages), writes=sum(tool_counts[k] for k in CARTS),
                terminal_calls=sum(tool_counts[k] for k in FINISH), notices=len(changes), references=len(refs),
                cart=signature(cart), seen=seen, amount_messages=[m for m in messages if "order total is" in m.lower()],
                url=BASE + "episode-results/" + eid + "/feedback")


def witnesses(people, roster):
    """Choose one pass per version, up to two different versions per solvable-in-sample task."""
    ranked = sorted(people, key=lambda p: (p["window"][0]["rank"], p["agent_version_id"]))
    seen = defaultdict(set)
    picked = set()
    for person in ranked:
        vid = person["agent_version_id"]
        for i in sorted(roster[vid], key=lambda it: it["episode_result_id"]):
            s = seen[i["item_id"]]
            if i["paid_reward"] and len(s) < 2 and vid not in s:
                s.add(vid)
                picked.add(i["episode_result_id"])
    return picked


def totals(rows):
    passed = Counter(r["task"] for r in rows if r["verdict"] == "passed")
    orders = [r for r in rows if r["result"] == "placed_order"]
    multi = [r for r in orders if len(r["cart"]) > 1]
    return dict(n=len(rows), passed=sum(passed.values()), passed_twice=sum(x == 2 for x in passed.values()),
                passed_once=sum(x == 1 for x in passed.values()), outcomes=Counter(r["result"] for r in rows),
                failures_and_passes=Counter(r["verdict"] for r in rows),
                order_verdicts=Counter(r["verdict"] for r in orders),
                multi_order_verdicts=Counter(r["verdict"] for r in multi),
                without_order_after_nonempty_cart=sum(bool(r["seen"]) for r in rows if r["result"] != "placed_order"),
                zero_steps=sum(r["steps"] == 0 for r in rows), steps=sum(r["steps"] for r in rows),
                ends=Counter(r["end"] for r in rows), terminal_calls=sum(r["terminal_calls"] for r in rows),
                messages=Counter(r["messages"] for r in rows), writes=sum(r["writes"] for r in rows),
                amount_then_decline=sum(bool(r["amount_messages"]) and r["result"] == "declined" for r in rows),
                with_writes=sum(bool(r["writes"]) for r in rows),
                with_cart=sum(bool(r["seen"]) for r in rows),
                with_notice_tasks=len({r["task"] for r in rows if r["notices"]}),
                with_reference_tasks=len({r["task"] for r in rows if r["references"]}),
                other_success_same_cart_ever=Counter(r["result"] for r in rows if r["same_ever"]),
                other_success_same_cart_last=Counter(r["result"] for r in rows if r["same_last"]),
                same_last_misses=Counter(r["verdict"] for r in rows if r["same_last"] and r["verdict"] != "passed"),
                other_pass_on_task=Counter(r["result"] for r in rows if r["other_pass"]),
                other_pass_on_task_verdicts=Counter(r["verdict"] for r in rows if r["other_pass"]))


def analyze():
    people, labels, scores, episodes, env, rosters = field()
    compare = witnesses(people, rosters)
    expected = compare | {eid for eid, (name, _) in episodes.items() if name in NAMES}
    rows, train_calls, seen = [], [], set()
    for body in read("feedback"):
        eid = body["episode_result_id"]
        assert eid in expected and eid not in seen
        name, item = episodes[eid]
        row = extract(name, body, item)
        row["witness"] = eid in compare
        if name == "train":
            for c in calls(body):
                if c["tool_name"] == "addItem":
                    assert row["world"] == WORLDS[1]
                    train_calls.append(c)
        rows.append(row)
        seen.add(eid)
    assert seen == expected
    passed = defaultdict(list)
    for r in rows:
        if r["verdict"] == "passed":
            passed[r["task"]].append(r)
    task_rows, summary = [], {}
    for task, world in sorted(labels.items(), key=lambda pair: pair[::-1]):
        f = {vid: s[task] for vid, s in scores.items()}
        wins = sum(f.values())
        assert (wins > 0) == bool(passed.get(task))
        our = {p["agent_name"]: f[p["agent_version_id"]] for p in people if p["agent_name"] in NAMES + EXTRA}
        task_rows.append(dict(world=world, task=task, field_passes=wins,
                              survivor_passes=sum(f[p["agent_version_id"]] for p in people if not p["eliminated_at"]),
                              field_versions=sum(x > 0 for x in f.values()),
                              **{k: our[k] for k in NAMES + EXTRA},
                              witness_urls=" ".join(r["url"] for r in passed.get(task, []) if r["witness"])))
    assert len(compare) == 72 and len(rows) == 792 and len(passed) == 38
    assert all(r["result"] == "placed_order" for group in passed.values() for r in group)
    for r in rows:
        others = [o for o in passed[r["task"]] if o["agent"] != r["agent"] and o["result"] == "placed_order"]
        r["other_pass"] = bool(others)
        r["same_ever"] = any(o["cart"] in r["seen"] for o in others)
        r["same_last"] = any(o["cart"] == r["cart"] for o in others)
    matched = {}
    winner = {(o["task"], o["validator"]): o for o in rows if o["agent"] == "SPAIN" and o["verdict"] == "passed"}
    for name in NAMES[:3]:
        pairs = [(r, winner[key]) for r in rows if r["agent"] == name
                 and (key := (r["task"], r["validator"])) in winner]
        matched[name] = dict(pairs=len(pairs), outcomes=Counter(r["result"] for r, _ in pairs),
                             verdicts=Counter(r["verdict"] for r, _ in pairs),
                             same_cart=Counter(r["result"] for r, o in pairs if r["cart"] == o["cart"]))
    summary["same_task_validator_as_SPAIN_pass"] = matched
    for w in BUCKETS:
        t = [d for d in task_rows if w == "all" or d["world"] == w]
        local = [r for r in rows if w == "all" or r["world"] == w]
        alive = [p for p in people if not p["eliminated_at"]]
        group = dict(tasks=len(t), runs=2 * len(t) * len(people),
                     passes=sum(d["field_passes"] for d in t),
                     zero_pass_tasks=sum(not d["field_passes"] for d in t),
                     with_at_least_one_pass_in_team=sum(any(d[k] for k in NAMES[:3]) for d in t),
                     overlap_train_fork4=sum(bool(d["train"] and d["fork4"]) for d in t),
                     all_zero_steps_versions=sum(all(not i["step_count"] for i in items
                                                     if w == "all" or i["family"] == w) for items in rosters.values()),
                     survivor_passes=sum(scores[p["agent_version_id"]][d["task"]] for p in alive for d in t),
                     survivors=len(alive), selected_passes=Counter(r["result"] for r in local if r["witness"]),
                     by_version={name: sum(d[name] for d in t) for name in NAMES + EXTRA})
        frequent = [d for d in t if d["field_passes"] >= .60 * 2 * len(people)]
        group["at_least_60_percent"] = dict(tasks=len(frequent), field_passes=sum(d["field_passes"] for d in frequent),
                                           survivor_passes=sum(d["survivor_passes"] for d in frequent),
                                           by_version={name: sum(d[name] for d in frequent) for name in NAMES + EXTRA})
        summary[w] = dict(field=group, **{n: totals([r for r in local if r["agent"] == n]) for n in NAMES})
    for r in rows:
        r["seen"] = sorted(r["seen"])
        for key in ("seen", "cart", "amount_messages"):
            r[key] = json.dumps(r[key], ensure_ascii=False, separators=(",", ":"))
    probe = runpy.run_path(str(HERE / "train_probe.py"))["probe"]
    train = probe(train_calls)
    assert train == probe(train_calls, 50)
    split = Counter()
    for r in rows:
        if r["world"] == WORLDS[2] and r["agent"] == "fork4":
            msgs = json.loads(r["amount_messages"])
            unit = "none" if not msgs else ("usd-cents" if "usd-cents" in str(msgs).lower() else "other")
            split[unit + "/" + r["result"]] += 1
    summary["fork4_total_e516"] = split
    assert len(train_calls) == 160
    assert train["results"]["observed"] == {"empty_basket": 5, "quote_unverified": 155}
    assert train["results"]["renamed_total"] == {"empty_basket": 5, "reached_dispatch": 155}
    assert train["results"]["renamed_plus_one"] == train["results"]["observed"]
    summary["train_receipts_8526"] = train
    summary["source"] = dict(phase="RACE", environment=env, responses=len(rows), field_items=len(episodes),
                             versions=len(scores), witnesses=len(compare), url=BASE + "races/" + RID,
                             urls=[BASE + "agent-versions/" + vid + "/problems?race_id=" + RID for vid in sorted(scores)],
                             distribution=Counter(f"{p['race_score']:.4f}/" + ("out" if p["eliminated_at"] else "in")
                                                  for p in people),
                             sha256={f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in HERE.glob("*.jsonl.xz")})
    return {"summary.json": pretty(summary), "tasks.csv": csv_text(task_rows), "episodes.csv": csv_text(rows)}


if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] not in ([], ["--index"]):
        raise SystemExit("Run python3 -IB winners/research/race58-2026-12-19/analyze.py [--index]")
    for name, result in analyze().items():
        target = HERE / name
        if sys.argv[1:]:
            with target.open("x", encoding="utf-8") as file:
                file.write(result)
        else:
            assert target.read_bytes() == result.encode(), name
        print(name, hashlib.sha256(result.encode()).hexdigest())

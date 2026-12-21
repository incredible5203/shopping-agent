"""Recompute the qualification, boundary, disclosure and cart comparisons offline."""
import csv
import hashlib
import io
import json
import lzma
from collections import Counter
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
TRAIN = HERE.parent
JASMINE = TRAIN.parent / "race60-Codex_jasmine"
SUBMITTED = "06b28192-064b-748c-8000-9342aec7f79c"
STORES = {"w-9e21f67f70e9": "A", "w-c64a9248c480": "B"}
COMMON = "5FRa6"


def archive(path, digest):
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    with lzma.open(path, "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def values(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def calls(x):
    return [c for s in x["interaction"] for c in s["calls"]]


def qualify(race_ids, held_out):
    inventory, *traces = archive(HERE / "qualifying-Codex_train.jsonl.xz",
                                 "04ab307f65702c64bd473cb094ee1cb5d1e6c3f7ee4f9a94c175deff8a37ca9e")
    assert inventory["agent_version_id"] == SUBMITTED
    runs = inventory["generated_results"]
    assert {g["identity"]["eval_run_id"] for g in runs if len(g["items"]["items"]) == 90} == race_ids
    groups = [g for g in runs if len(g["items"]["items"]) == 30]
    by_id = {x["episode_result_id"]: x for x in traces}
    assert len(groups) == 2 and len(by_id) == len(traces) == 60
    tasks, tags, attempts, volumes, sizes = set(), set(), Counter(), Counter(), Counter()
    facts, totals, asks = [], [], Counter()
    for group in groups:
        meta = group["identity"]
        assert meta["agent_version_id"] == SUBMITTED and meta["status"] == "SUCCESS"
        assert meta["environment"]["catalog_epoch"] == "w-2385fe7c5e6d"
        assert meta["environment"]["runtime_version"] == "4.0.0"
        items = group["items"]["items"]
        ids = {i["item_id"] for i in items}
        assert len(ids) == 30 and (not tasks or ids == tasks)
        tasks.update(ids)
        assert not tasks.intersection(held_out)
        totals.append(sum(int(i["paid_reward"]) for i in items))
        assert round(totals[-1]/30, 4) == meta["score"]
        for item in items:
            x = by_id.pop(item["episode_result_id"])
            assert x["phase"] == "QUALIFYING" and x["query"] is None
            assert x["task_id"] == item["item_id"] and x["paid_reward"] == item["paid_reward"]
            assert item["eval_run_id"] == meta["eval_run_id"] and item["validator_hotkey"] == meta["validator_hotkey"]
            assert x["passed"] == (item["verdict_status"] == "passed")
            steps = calls(x)
            assert len(steps) == item["step_count"] == x["step_count"] == x["tool_call_count"]
            facts.append(len(steps))
            hist = Counter(c["tool_name"] for c in steps)
            volumes.update(hist)
            asks[str(hist['contact_customer'])] += 1
            cart = None
            for c in steps:
                o = c["observation"]
                for row in [o] + o.get("listings_set", []):
                    if row.get("aisle_name"):
                        tags.add(row["aisle_name"])
                if c["tool_name"] == "put_quantity":
                    cart = None
                if c["tool_name"] == "trolley_contents":
                    cart = o["lines_lines"]
            if x["termination_code"] == "placed_order":
                assert cart and len(cart) == 1
                sizes[str(cart[0]["qty"])] += 1
            attempts[x["termination_code"] + "/" + (x["failure_category"] or "pass")] += 1
    assert not by_id
    return dict(passes=sorted(totals), asks=asks, verdicts=attempts, calls=volumes, quantities=sizes, aisles=sorted(tags),
                steps=[min(facts), median(facts), max(facts)])


def inspect(x):
    # Keep only actually visible contents. Never substitute a desired cart for a store response.
    visible, last, writes, changes = {}, None, [], []
    for i, c in enumerate(calls(x), 1):
        a, raw, tool = c["args"], c["observation"], c["tool_name"]
        if set(raw) & {"refusal", "nujiti", "zuze"}:
            changes.append(i)
        o = raw.get("nozupu", raw.get("fefobu", raw))
        if tool in {"holdToCart", "HoldSelection"}:
            last = None
            removed = a.get("stepKind") == "drop" or a.get("NumberWanted") == 0
            writes.append((i, removed, a.get("whichItemId", a.get("ListingNumber"))))
        if "bag_items" in o or "selection" in o:
            lines = tuple(sorted((p.get("id", p.get("pid_ref")), p.get("units", p.get("item_pieces")))
                                 for p in o.get("bag_items", o.get("selection"))))
            last = (lines, o.get("amount_due", o.get("order_amount_due")))
            if lines:
                visible[i] = last
    return visible, last, writes, changes


def failures(rows):
    return Counter(x["outcome"] if x["outcome"] != "request_not_met" else x["end"] + "/unmet" for x in rows)


def main():
    race, history, *rest = archive(TRAIN / "field-Codex_train.jsonl.xz",
                                  "b8a56bb500b8cae666dc27b2cdc38d58a7fe82a60a1636b74a69356030d89f63")
    feedback = archive(TRAIN / "feedback-Codex_train.jsonl.xz",
                       "d6a57e00275b075d41090d571ed272dbce3f92869054156535fa8f733cf8c4e3")
    versions = {v["agent_version_id"]: v for v in race["qualifiers"]}
    by_vid = {g["agent_version_id"]: g["generated_results"] for g in rest[4:]}
    assert versions.keys() == by_vid.keys() and len(versions) == 121
    assert versions[SUBMITTED]["agent_name"] == "train" and versions[SUBMITTED]["eliminated_at"]
    tasks, scores, field = {}, {}, Counter()
    for vid, groups in by_vid.items():
        scores[vid] = Counter()
        for g in groups:
            for i in g["items"]["items"]:
                t, w = i["item_id"], STORES[i["family"]]
                assert tasks.setdefault(t, w) == w
                scores[vid][t] += int(i["paid_reward"])
        assert len(scores[vid]) == 90
        field.update(scores[vid])
    assert len(tasks) == 90 and sum(field.values()) == 6456
    ordinary = [v for v in versions if versions[v]["qualification_type"] != "INCUMBENT"]
    retained = [v for v in ordinary if not versions[v]["eliminated_at"]]
    eliminated = [v for v in ordinary if versions[v]["eliminated_at"]]
    size = {v: sum(s.values()) for v, s in scores.items()}
    edge = min(size[v] for v in retained)
    assert edge == 59 and max(size[v] for v in eliminated) == 58
    cohort = [v for v in ordinary if size[v] == edge]
    assert len(cohort) == 11 and sum(size[v] == 58 for v in eliminated) == 10
    q = qualify({g["identity"]["eval_run_id"] for g in by_vid[SUBMITTED]}, set(tasks))
    rows = values(JASMINE / "episodes_jasmine.csv")
    annotated = {r["episode"]: r for r in rows}
    trace = {x["episode_result_id"]: x for x in feedback}
    assert len(annotated) == len(trace) == 720 and annotated.keys() == trace.keys()
    carts = {k: inspect(x) for k, x in trace.items()}
    for k, row in annotated.items():
        x = trace[k]
        assert row["task"] == x["task_id"] and row["world"] == x["family"]
        assert row["outcome"] == (x["failure_category"] or "pass") and row["end"] == x["termination_code"]
        last = carts[k][1]
        assert row["final_visible_skus"] == (str(len(last[0])) if last else "")
    by_name = {v["agent_name"]: vid for vid, v in versions.items() if vid in {s["agent_version_id"] for s in rest[:4]}}
    peer = {t: field[t]-sum(scores[v][t] for v in by_name.values()) for t in tasks}
    train = [r for r in rows if r["agent"] == "train"]
    boundary = {t: sum(scores[v][t] for v in cohort) for t in tasks}
    slices = {"all": set(tasks), "A": {t for t in tasks if tasks[t] == "A"},
              "B": {t for t in tasks if tasks[t] == "B"},
              "at_least_80": {t for t in tasks if field[t] >= 0.8*242},
              "half_plus": {t for t in tasks if field[t] >= 121},
              "below_half": {t for t in tasks if field[t] < 121},
              "peer_half_plus": {t for t in tasks if peer[t] >= 117},
              "all_22": {t for t in tasks if boundary[t] == 22},
              "nobody": {t for t in tasks if field[t] == 0}}
    output = dict(qualifying=q, boundary_versions=cohort, slices={}, orders={}, failed_declines={}, matches={})
    for key, ids in slices.items():
        hits = [sum(scores[v][t] for t in ids) for v in cohort]
        result = {n: sum(scores[v][t] for t in ids) for n,v in by_name.items()}
        output["slices"][key] = dict(tasks=len(ids), boundary=[min(hits),median(hits),max(hits)],
                                      **result, train_outcomes=failures([x for x in train if x["task"] in ids]))
    output["fixed_store_mix"] = {}
    counts = {v: [sum(scores[v][t] for t in slices[store]) for store in ("A", "B")] for v in scores}
    output["strictly_ahead_in_both_stores"] = sum(
        a > counts[SUBMITTED][0] and b > counts[SUBMITTED][1] for a,b in counts.values())
    for weight in range(5):
        units = {v: weight*a + (4-weight)*b for v,(a,b) in counts.items()}
        output["fixed_store_mix"][str(25*weight)] = dict(
            percentages={n: round(units[v]/360*100, 2) for n,v in by_name.items()},
            boundary_mean_pct=round(sum(units[v] for v in cohort)/(360*len(cohort))*100, 2),
            greater=sum(i>units[SUBMITTED] for i in units.values()),
            tied_including_train=sum(i==units[SUBMITTED] for i in units.values()))
    kite = values(TRAIN.parent / "race60-comparison-2026-12-21_kite.csv")
    assert len(kite) == 90 and {r["task_id"] for r in kite} == set(tasks)
    for r in kite:
        t = r["task_id"]
        assert (r["world"], int(r["field_passes_242"]), int(r["peers_passes_234"]), int(r["boundary_passes_22"])) == (
            tasks[t], field[t], peer[t], boundary[t])
        for name,vid in by_name.items():
            assert int(r[("winner" if name == "Marklatte" else name)+"_passes"]) == scores[vid][t]
    for agent in by_name:
        orders = [r for r in rows if r["agent"] == agent and r["end"] == "placed_order"]
        calls_by_size = {}
        for label in ["one", "many", "unknown"]:
            subset = [r for r in orders if ("unknown" if not r["final_visible_skus"] else
                      "one" if int(r["final_visible_skus"]) == 1 else "many") == label]
            calls_by_size[label] = dict(results=failures(subset),
                replies=Counter(r["outcome"]+"/"+r["reply_group"] for r in subset if r["reply_group"]))
        output["orders"][agent] = calls_by_size
    declines = [r for r in train if r["end"] == "declined" and r["outcome"] != "pass"]
    cohorts = Counter()
    for r in declines:
        placed = int(r["adds"]) > 0
        key = ("write" if placed else "ask" if int(r["asks"]) else "no_ask") + "/notice=" + r["notice"]
        assert not placed or int(r["asks"])
        cohorts[key] += 1
    output["failed_declines"] = dict(groups=cohorts, visible=sum(bool(carts[r["episode"]][0]) for r in declines),
        high_no_ask=sum(int(x["asks"]) == 0 and field[x["task"]] > .75*242 for x in declines))
    successful = [r for r in rows if r["agent"] != "train" and r["end"] == "placed_order" and
                  r["outcome"] == "pass" and carts[r["episode"]][1] and carts[r["episode"]][1][0]]
    for r in declines:
        visible, _, edits, notices = carts[r["episode"]]
        fits = []
        for y in successful:
            if y["task"] != r["task"]:
                continue
            final = carts[y["episode"]][1]
            same = [i for i, cart in visible.items() if cart[0] == final[0]]
            if same:
                step = max(same)
                removal = next((i for i, drop, pid in edits if i>step and drop and pid in dict(final[0])), None)
                event = next((i for i in notices if i>step), None)
                fits.append(dict(peer=y["agent"], validator=y["validator"], step=step,
                                 common=r["validator"] == y["validator"], same_total=visible[step]==final,
                                 first_drop=removal, first_later_notice=event))
        if fits:
            output["matches"][r["task"]+"/"+r["validator"]] = fits
    common = [f for ff in output["matches"].values() for f in ff if f["common"] and f["peer"] == "kite"]
    assert len(common) == 7 and all(f["same_total"] and f["first_drop"] and
        (not f["first_later_notice"] or f["first_drop"] < f["first_later_notice"]) for f in common)
    for label, ids in slices.items():
        subset = [r for r in declines if r["task"] in ids]
        output["slices"][label]["failed_declines"] = Counter(
            "matching" if r["task"] + "/" + r["validator"] in output["matches"] else
            "other_positive" if int(r["adds"]) else "asked" if int(r["asks"]) else "no_ask"
            for r in subset)
    width = {}
    for value in ("1", "2", "3", ""):
        group = [r for r in train if r["end"] == "placed_order" and r["final_visible_skus"] == value]
        subset = {r["task"] for r in group}
        width[value or "unknown"] = dict(observed=failures(group), unique_tasks=len(subset),
            field_passes=sum(field[t] for t in subset), boundary_passes=sum(boundary[t] for t in subset),
            both_runs={n: sum(scores[v][t] for t in subset) for n,v in by_name.items()})
    output["train_width"] = width
    sorted_samples = {}
    for world, code in STORES.items():
        eligible = ordered = reached = passed = 0
        for r in train:
            if r["world"] != world:
                continue
            seen = False
            for c in calls(trace[r["episode"]]):
                a, o = c["args"], c["observation"]
                if (c["tool_name"] not in {"locateItems","SearchListings"} or
                    len(a.get("TextText", a.get("keywordsString", "")).split()) < 2 or
                    set(a).intersection({"ContinueFrom", "fromRowFrom"})):
                    continue
                ids = [row.get("id", row.get("pid_ref")) for row in
                       o.get("found_items_list", o.get("search_matches", []))]
                if len(ids) >= 3:
                    eligible += 1
                    if sorted(ids) == ids:
                        ordered += 1
                        seen = True
            reached += int(seen)
            passed += int(seen and r["outcome"] == "pass")
        sorted_samples[code] = [ordered, eligible, reached, passed]
    output["sorted_samples"] = sorted_samples
    event = [x for x in train if x["refusal"]]
    output["interruptions"] = {tool: failures([x for x in event if x["refusal"] == tool])
                               for tool in {r["refusal"] for r in event}}
    output["main_steps"] = [func([int(r["steps"]) for r in train]) for func in (min,median,max)]
    output["train_asks"] = Counter(r["asks"] for r in train)
    delta = [round(r["window"][0]["raw_score"]*180) - round(r["window"][1]["raw_score"]*180)
             for r in versions.values() if not r["window"][1]["is_seed"]]
    output["returning"] = [len(delta), min(delta), median(delta), max(delta)]
    output["peer_difference"] = sorted(slices["half_plus"] ^ slices["peer_half_plus"])
    output["double_miss_all22"] = sorted(t for t in slices["all_22"] if not scores[SUBMITTED][t])
    output["common_winner"] = Counter(r["common_winner_visibility"] + "/" + r["end"] + "/" + r["outcome"]
                                      for r in train if r["common_winner_visibility"])
    output["matched_winner"] = [r["task"] for r in train if r["matched_cart"] == "True" and r["outcome"] != "pass"]
    buf = io.StringIO()
    table = csv.writer(buf, lineterminator="\n")
    table.writerow(["store","task","field_242","other_234","boundary_22","train_2","kite_2","winner_2",
                    "train_common","train_other","train_match_any","common_trace","other_trace"])
    for t in sorted(tasks, key=lambda x: (tasks[x], -boundary[x], x)):
        a,b = sorted((x for x in train if x["task"] == t), key=lambda x: x["validator"] != COMMON)
        assert a["validator"] == COMMON
        table.writerow([tasks[t],t,field[t],peer[t],boundary[t],
                        *[scores[by_name[n]][t] for n in ("train","kite","Marklatte")],
                        *[r["end"]+"/"+r["outcome"] for r in (a,b)],
                        sum(t+"/"+r["validator"] in output["matches"] for r in (a,b)),
                        *["https://api.oroagents.com/v1/public/episode-results/"+r["episode"]+"/feedback" for r in (a,b)]])
    return {"boundary-Codex_train.csv": buf.getvalue(), "results-Codex_train.json": json.dumps(output,indent=2,sort_keys=True)+"\n"}


if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] not in ([], ["--write"]):
        raise SystemExit("Run with assertions enabled and optionally --write")
    for filename, data in main().items():
        path = HERE / filename
        if "--write" in sys.argv:
            path.write_bytes(data.encode())
        assert path.read_bytes() == data.encode(), filename
    print("Verified 60 qualifying traces, 720 main traces, 121 versions and 90 matched tasks.")

"""Reconcile the public Race 60 snapshots offline. Use --write to rebuild CSV and JSON."""
import csv
import hashlib
import io
import json
import lzma
from collections import Counter
from pathlib import Path
from statistics import median
import sys

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[2]
RACE = "05a46bda-6def-42c7-b19f-dfd7c6bbfde5"
COMMON = "5FRa6"
WORLDS = {"w-c64a9248c480": "C", "w-9e21f67f70e9": "L"}
AGENTS = {
    "train": (9, "06b28192-064b-748c-8000-9342aec7f79c", 2, 81),
    "jasmine": (3, "06b2818f-d1dd-796f-8000-39a04826feb4", 5, 45),
    "kite": (1, "06b280a4-e8c6-7f6b-8000-13890219d62f", 4, 63),
    "Marklatte": (14, "06b22c03-a082-7fd5-8000-7c5c8fb2e232", None, None),
}
SHA = {
    "field": "b8a56bb500b8cae666dc27b2cdc38d58a7fe82a60a1636b74a69356030d89f63",
    "feedback": "d6a57e00275b075d41090d571ed272dbce3f92869054156535fa8f733cf8c4e3",
}


def snapshot(name):
    path = ROOT / (name + "-Codex_train.jsonl.xz")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == SHA[name]
    with lzma.open(path, "rt", encoding="utf-8") as file:
        for line in file:
            yield json.loads(line)


def evidence(item, x, name):
    assert x["phase"] == "RACE" and x["query"] is None
    assert (x["task_id"], x["family"], x["paid_reward"], x["step_count"]) == (
        item["item_id"], item["family"], item["paid_reward"], item["step_count"])
    assert x["passed"] == (item["verdict_status"] == "passed") == (not x["failure_category"])
    calls = [call for turn in x["interaction"] for call in turn["calls"]]
    assert len(calls) == x["tool_call_count"] == x["step_count"]
    assert x["search_call_count"] == 0 and not x["observable_issues"]
    assert all(c["args"] == {} for c in calls
               if c["tool_name"] in {"checkout", "passNow", "FinalizeSelection", "PassRequest"})
    tools = Counter(c["tool_name"] for c in calls)
    updates = [c for c in calls if set(c["observation"]) & {"refusal", "nujiti", "zuze"}]
    adds, removes = [], []
    for c in calls:
        a = c["args"]
        if c["tool_name"] == "HoldSelection":
            (adds if a["NumberWanted"] > 0 else removes).append(a["ListingNumber"])
        if c["tool_name"] == "holdToCart":
            assert a["stepKind"] in {"place", "drop"}
            (adds if a["stepKind"] == "place" else removes).append(a["whichItemId"])
    if name == "jasmine":
        assert not calls and not x["interaction"] and x["end_reason"] == "agent_stopped"
        assert x["termination_code"] == "unknown" and x["failure_category"] == "did_not_finish"
    return dict(agent=name, world=WORLDS[x["family"]], task=x["task_id"],
                validator=item["validator_hotkey"][:5], verdict=x["failure_category"] or "pass",
                end=x["termination_code"], steps=len(calls),
                questions=tools["askBuyer"] + tools["SayBuyer"],
                searches=tools["locateItems"] + tools["browseDepartment"] + tools["SearchListings"],
                adds=len(adds), removes=len(removes), update=int(bool(updates)),
                interrupted=int(any("refusal" in c["observation"] for c in calls)),
                last=calls[-1]["tool_name"] if calls else "",
                url="https://api.oroagents.com/v1/public/episode-results/" + x["episode_result_id"] + "/feedback")


def verdicts(rows):
    return Counter(r["verdict"] for r in rows)


def detail(rows):
    declines = [r for r in rows if r["end"] == "declined" and r["verdict"] != "pass"]
    return dict(verdicts=verdicts(rows), endings=Counter(r["end"] for r in rows),
                failures_by_end=Counter((r["end"] + "/" + r["verdict"]) for r in rows),
                questions=Counter(str(r["questions"]) for r in rows),
                steps=sum(r["steps"] for r in rows), searches=sum(r["searches"] for r in rows),
                add_calls=sum(r["adds"] for r in rows), remove_calls=sum(r["removes"] for r in rows),
                failed_declines=len(declines), after_add=sum(r["adds"] > 0 for r in declines),
                after_remove=sum(r["removes"] > 0 for r in declines),
                no_question=verdicts([r for r in rows if not r["questions"]]),
                update=verdicts([r for r in rows if r["update"]]),
                interrupted=verdicts([r for r in rows if r["interrupted"]]))


def matched_evidence(rows, traces, name, other):
    """Match only visible nonempty cart snapshots after the passing side's last edit."""
    matches = {}
    for t, left in rows[name].items():
        right = rows[other][t]
        if (left["verdict"] == "pass" or right["verdict"] != "pass"
                or right["end"] != "placed_order"):
            continue
        b = traces[other, COMMON, t]
        a = traces[name, COMMON, t]
        if not b["carts"] or max(b["carts"]) < b["last_write"]:
            continue
        last = max(b["carts"])
        cart = b["carts"][last]
        steps = [i for i, contents in a["carts"].items() if contents == cart and contents[0]]
        if steps:
            matches[t] = dict(steps=steps, other_step=last, end=left["end"], lines=len(cart[0]))
    return matches


def extract(calls, task, validator, answers, aisles):
    snapshots, last = {}, 0
    for i, c in enumerate(calls, 1):
        obs, tool = c["observation"], c["tool_name"]
        if tool in {"holdToCart", "HoldSelection"}:
            last = i
        for row in [obs] + obs.get("search_matches", []) + obs.get("found_items_list", []):
            value = row.get("aisle_path") or row.get("aisle")
            if value:
                aisles.add(value)
        if tool in {"askBuyer", "SayBuyer"}:
            text, = c["args"].values()
            value = obs.get("value", obs.get("nozupu", obs.get("fefobu")))
            assert isinstance(value, str)
            answers.setdefault((task, text), []).append((validator, value))
        if "bag_items" in obs:
            snapshots[i] = (sorted((b["id"], b["units"]) for b in obs["bag_items"]), obs["amount_due"])
        elif "selection" in obs:
            snapshots[i] = (sorted((b["pid_ref"], b["item_pieces"]) for b in obs["selection"]), obs["order_amount_due"])
    return dict(carts=snapshots, last_write=last)


def check_examples(cases):
    def at(agent, task, step):
        return cases[agent, COMMON, "t-" + task][step - 1]

    assert at("train", "5da2537baf", 30)["observation"] == at("kite", "5da2537baf", 31)["observation"]
    assert at("train", "5da2537baf", 30)["observation"]["amount_due"] == 169338
    assert at("kite", "180682d263", 11) == at("Marklatte", "180682d263", 11)
    assert at("Marklatte", "180682d263", 12)["args"]["ListingNumber"] == "p-1ecbf5bc2dfa"
    for n, i in [("train", 12), ("kite", 13), ("Marklatte", 15)]:
        row = at(n, "93c9c1b413", i)["observation"]
        assert row["pid_ref"] == "p-37d236953b17" and row["features_table"]["packaging_type"] == "bottle, glass jar"
    for n, i in [("train", 21), ("kite", 28), ("Marklatte", 30)]:
        notes = at(n, "4152b356c8", i)["observation"]["refusal"]
        assert "264" in notes[0] and "wire" in notes[1]
    assert at("train", "10fb466998", 27)["observation"] == at("Marklatte", "10fb466998", 28)["observation"]
    for v in ("5FRa6", "5DZse"):
        camera = cases["kite", v, "t-ba002cc7ee"]
        assert any(c["args"].get("whichItemId") == "p-2b1b9476f681" for c in camera)
    for n in ("train", "kite", "Marklatte"):
        assert all(any(c["tool_name"] in {"SearchListings", "locateItems", "browseDepartment"} for c in calls)
                   for (agent, v, t), calls in cases.items() if agent == n)


def report():
    race, history, *rest = snapshot("field")
    assert history["races"][0]["race_id"] == race["race"]["race_id"] == RACE
    field = {q["agent_version_id"]: q for q in race["qualifiers"]}
    status = {x["agent_version_id"]: x for x in rest[:4]}
    target = {v[1]: k for k, v in AGENTS.items()}
    assert set(status) == set(target)
    assert len(field) == len(rest[4:]) == len(race["qualifiers"]) == 121
    assert set(field) == {x["agent_version_id"] for x in rest[4:]}
    feedback = {x["episode_result_id"]: x for x in snapshot("feedback")}
    assert len(feedback) == 720
    cases, traces, answers = {}, {}, {name: {} for name in AGENTS}
    aisles = {"C": set(), "L": set()}
    rows, universe, validators = [], set(), set()
    seen, runs, scores = set(), set(), {}
    peers, field_pass, zero = Counter(), Counter(), Counter()
    for roster in rest[4:]:
        vid = roster["agent_version_id"]
        score = scores[vid] = Counter()
        assert len(roster["generated_results"]) == 2
        assigned = set()
        for run in roster["generated_results"]:
            g = run["identity"]
            assert g["status"] == "SUCCESS" and g["detail_released"]
            assert g["agent_version_id"] == vid and g["suite_id"] == 160
            env = g["environment"]
            assert (env["catalog_epoch"], env["runtime_version"], env["contract_version"]) == (
                "cw-b55c08b9d312", "4.1.0", "oro.world.contract.8")
            assigned.add(g["validator_hotkey"])
            validators.add(g["validator_hotkey"])
            runs.add(g["eval_run_id"])
            items = run["items"]["items"]
            tasks = {(i["item_id"], WORLDS[i["family"]]) for i in items}
            if not universe:
                universe = tasks
            assert len(items) == len(tasks) == 90 and tasks == universe
            assert abs(sum(i["paid_reward"] for i in items) / 90 - g["score"]) < .000051
            for i in items:
                eid, t = i["episode_result_id"], i["item_id"]
                assert i["eval_run_id"] == g["eval_run_id"] and i["validator_hotkey"] == g["validator_hotkey"]
                assert eid not in seen and i["status"] == "completed" and i["verdict_status"] in {"passed", "failed"}
                seen.add(eid)
                ok = int(i["verdict_status"] == "passed")
                assert i["paid_reward"] == ok
                score[WORLDS[i["family"]]] += ok
                zero[vid] += int(i["step_count"] == 0)
                field_pass[t] += ok
                if vid in target:
                    x, n, v = feedback.pop(eid), target[vid], i["validator_hotkey"][:5]
                    rows.append(evidence(i, x, n))
                    calls = [c for turn in x["interaction"] for c in turn["calls"]]
                    cases[n, v, t] = calls
                    traces[n, v, t] = extract(calls, t, v, answers[n], aisles[WORLDS[i["family"]]])
                else:
                    peers[t] += ok
        assert len(assigned) == 2
        assert abs(sum(score.values()) / 180 - field[vid]["race_score"]) < .000101
    assert not feedback and len(seen) == 21780 and len(runs) == 242
    assert len(validators) == len({v[:5] for v in validators}) == 6
    assert len(set(t for t, w in universe)) == 90
    assert Counter(w for t, w in universe) == {"C": 45, "L": 45}
    assert len(rows) == len(cases) == 720
    check_examples(cases)
    bands = {t: "zero" if not p else "half+" if p >= 117 else "below_half" for t, p in peers.items()}
    update_tasks = {r["task"] for r in rows if r["update"]}
    for r in rows:
        t = r["task"]
        r.update(field_pass_242=field_pass[t], peer_pass_234=peers[t], band=bands[t],
                 update_task=int(t in update_tasks))
    summary = dict(sha256=SHA, aisles={w: sorted(a) for w, a in aisles.items()}, field_zero_step_histogram=Counter(str(z) for z in zero.values()),
                   visible_rows=len(field), runs=len(runs), episodes=len(seen), detailed=len(rows),
                   elimination_timestamps=sum(bool(q["eliminated_at"]) for q in field.values()),
                   raw_top61_mean=sum(sorted((q["race_score"] for q in field.values()), reverse=True)[:61]) / 61,
                   field={}, agents={})
    for w in ["C", "L", "all"]:
        totals = [sum(v.values()) if w == "all" else v[w] for v in scores.values()]
        tasks = [t for t, world in universe if w in {world, "all"}]
        summary["field"][w] = dict(passes=sum(totals), median=median(totals), max=max(totals),
                                   unsolved=sum(not field_pass[t] for t in tasks),
                                   band_tasks=Counter(bands[t] for t in tasks),
                                   update_tasks=len(update_tasks.intersection(tasks)))
    shared = {n: {r["task"]: r for r in rows if r["agent"] == n and r["validator"] == COMMON}
              for n in AGENTS}
    assert all(len(v) == 90 for v in shared.values())
    for name, (version, vid, fork, build) in AGENTS.items():
        q, s = field[vid], status[vid]
        assert q["agent_name"] == s["agent_name"] == name and q["version_number"] == s["version_number"] == version
        assert q["weighted_score"] == s["race_score"] and q["race_score"] == q["window"][0]["raw_score"]
        assert q["window"][0]["race_id"] == RACE and s["final_score"] == q["qualifying_score"]
        a = [r for r in rows if r["agent"] == name]
        stats = summary["agents"][name] = dict(version=version, id=vid, qualifying=q["qualifying_score"],
                  raw=q["race_score"], raw_rank=q["window"][0]["rank"], overall=q["weighted_score"],
                  rank=q["race_rank"], by_world={w: detail([r for r in a if w in ("all", r["world"])])
                                               for w in ["all", "C", "L"]},
                  by_validator={v: Counter(r["world"] for r in a if r["validator"] == v and r["verdict"] == "pass")
                                for v in sorted({r["validator"] for r in a})},
                  by_band={band: verdicts([r for r in a if r["band"] == band]) for band in sorted(set(bands.values()))},
                  update_tasks=verdicts([r for r in a if r["update_task"]]),
                  both_runs=Counter(str(sum(r["verdict"] == "pass" for r in a if r["task"] == t)) for t in peers))
        repeated = [v for v in answers[name].values() if len(v) == 2 and v[0][0] != v[1][0]]
        stats["repeated_questions"] = len(repeated)
        stats["different_answers"] = sum(v[0][1] != v[1][1] for v in repeated)
        stats["failed_twice_half_plus"] = sorted(t for t in peers if bands[t] == "half+" and
                                                 not any(r["task"] == t and r["verdict"] == "pass" for r in a))
        if fork:
            stem = REPO / f"forks/fork_{fork}/agent_v{build}"
            payload = stem.with_suffix(".py").read_bytes()
            artifact = json.loads(stem.with_suffix(".json").read_bytes())["artifact"]
            assert artifact["bytes"] == len(payload) and artifact["sha256"] == hashlib.sha256(payload).hexdigest()
            receipt, = (REPO / "notes/submissions").glob(f"fork{fork}-v{build}-*/README.md")
            assert vid in receipt.read_text()
            stats["local"] = artifact
        for other in ["Marklatte", "kite"]:
            pairs = [(r, shared[other][t]) for t, r in shared[name].items()]
            stats["common_vs_" + other] = dict(
                same_carts=matched_evidence(shared, traces, name, other),
                both=sum(x["verdict"] == y["verdict"] == "pass" for x, y in pairs),
                neither=sum("pass" not in (x["verdict"], y["verdict"]) for x, y in pairs),
                own_only=[t["task"] for t, y in pairs if t["verdict"] == "pass" and y["verdict"] != "pass"],
                lost=Counter(x["verdict"] + "/" + x["end"] for x, y in pairs
                             if x["verdict"] != "pass" and y["verdict"] == "pass"))
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(sorted(rows, key=lambda r: (r["world"], r["task"], r["validator"], r["agent"])))
    return {"episodes-Codex_train.csv": stream.getvalue(),
            "summary-Codex_train.json": json.dumps(summary, indent=2, sort_keys=True) + "\n"}


if __name__ == "__main__":
    assert __debug__ and sys.argv[1:] in ([], ["--write"])
    for filename, content in report().items():
        path = ROOT / filename
        if "--write" in sys.argv:
            path.write_bytes(content.encode())
        assert path.read_bytes() == content.encode(), filename
    print("Verified 121 versions, 242 runs, 21,780 verdicts, 720 traces and three local source files.")

#!/usr/bin/env python3
"""Derive the compact replica data from the raw public downloads (see collect.py).

Reads only the gzip envelopes that collect.py wrote to the scratch folder (--raw), plus the
qualifying goal texts in the same downloads. Writes gzip-compressed JSON under
notes/qualifying-replica/data/ (each file must stay under 40 MB) and data/manifest.json.

Every derived row keeps its provenance: episode_result_id, agent_version_id, eval_run_id,
validator_hotkey, the run's completed_at and the feedback's observed_at.

Usage: python3 -I build_data.py --raw RAW [--out notes/qualifying-replica/data]
"""
from __future__ import annotations

import argparse
import collections
import gzip
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EPOCH = "w-2385fe7c5e6d"
READ_TOOLS = ("find_goods", "detail_product", "contrast_products", "trolley_contents", "contact_customer")
CONTRAST_MAX = 4   # FAITHFUL: 1-4 ids answered; 5 or more answered {"issue": "too many items, remove some"}
MAX_FILE_BYTES = 40 * 1024 * 1024


def replica_module():
    tests = HERE.parent.parent / "tests"
    if str(tests) not in sys.path:
        sys.path.insert(0, str(tests))
    import r20_replica_world as R  # noqa: E402  (shared rules and wording; loads no data at import)
    return R


def canon(value) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def ohash(value) -> str:
    return hashlib.sha256(canon(value).encode()).hexdigest()[:16]


def load(path: Path):
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        return json.load(fh)


def write_gz(path: Path, value, *, lines=False) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8", compresslevel=9) as fh:
        if lines:
            for row in value:
                fh.write(canon(row) + "\n")
        else:
            fh.write(canon(value))
    size = path.stat().st_size
    if size >= MAX_FILE_BYTES:
        raise SystemExit(f"{path} is {size} bytes, over the 40 MB limit")
    return {"bytes": size, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


# ----------------------------------------------------------------------------- raw readers

def read_index(raw: Path):
    board = []
    for path in sorted((raw / "index").glob("leaderboard-*.json.gz")):
        board.extend(load(path)["body"]["entries"])
    races = {}
    for path in sorted((raw / "index/races").glob("*.json.gz")):
        body = load(path)["body"] or {}
        if body.get("race"):
            races[body["race"]["race_id"]] = body
    current = (load(raw / "index/races-current.json.gz").get("body") or {})
    if current.get("race"):
        races.setdefault(current["race"]["race_id"], current)
    return board, races


def read_versions(raw: Path):
    """agent_version_id -> {selection, status, runs, groups[{identity, items}]} (qualifying)."""
    selection = json.loads((raw / "selection.json").read_text())["versions"]
    out = {}
    for row in selection:
        vid = row["agent_version_id"]
        base = raw / "versions" / vid
        doc = {name: (load(base / f"{name}.json.gz") if (base / f"{name}.json.gz").exists() else None)
               for name in ("status", "runs", "problems")}
        out[vid] = {"selection": row, **doc}
    return out


def episode_index(problem_doc, phase_filter=None):
    """episode_result_id -> provenance from one problems response."""
    out = {}
    body = (problem_doc or {}).get("body") or {}
    for group in body.get("generated_results") or []:
        ident = group.get("identity") or {}
        env = ident.get("environment") or {}
        for item in (group.get("items") or {}).get("items") or []:
            eid = item.get("episode_result_id")
            if not eid:
                continue
            out[eid] = {"episode_result_id": eid, "agent_version_id": ident.get("agent_version_id"),
                        "eval_run_id": ident.get("eval_run_id") or item.get("eval_run_id"),
                        "validator_hotkey": item.get("validator_hotkey") or ident.get("validator_hotkey"),
                        "run_completed_at": ident.get("completed_at"), "run_score": ident.get("score"),
                        "catalog_epoch": env.get("catalog_epoch"), "runtime_version": env.get("runtime_version"),
                        "contract_version": env.get("contract_version"), "detail_released": ident.get("detail_released"),
                        "task_id": item.get("item_id"), "verdict_status": item.get("verdict_status"),
                        "paid_reward": item.get("paid_reward"), "step_count": item.get("step_count")}
    return out


def feedback(raw: Path, eid: str):
    path = raw / "feedback" / eid[:2] / f"{eid}.json.gz"
    if not path.exists():
        return None
    env = load(path)
    if env.get("http_status") != 200 or not env.get("body"):
        return {"missing": env.get("http_status")}
    return {"observed_at": env.get("observed_at"), "body": env["body"]}


# ----------------------------------------------------------------------------- qualifying build

def calls_of(fb):
    for step in fb.get("interaction") or []:
        for call in step.get("calls") or []:
            yield step, call


def build_qualifying(raw: Path, out: Path, report: dict):
    versions = read_versions(raw)
    goals = {}
    for vid, doc in versions.items():
        for task in ((doc["problems"] or {}).get("body") or {}).get("qualifying_tasks") or []:
            goals.setdefault(task["task_id"], task["goal_text"])
            assert goals[task["task_id"]] == task["goal_text"], task["task_id"]
    episodes, prov_all = [], {}
    for vid, doc in versions.items():
        prov_all.update(episode_index(doc["problems"]))
    product_rows = collections.defaultdict(collections.Counter)
    product_details = collections.defaultdict(collections.Counter)
    pages = collections.defaultdict(collections.Counter)
    page_prov = {}
    stats = collections.Counter()
    missing = collections.Counter()
    for eid, prov in sorted(prov_all.items()):
        if prov["catalog_epoch"] != EPOCH or not prov["detail_released"]:
            stats["skipped_other_epoch_or_unreleased"] += 1
            continue
        got = feedback(raw, eid)
        if got is None:
            missing["not_downloaded"] += 1
            continue
        if "missing" in got:
            missing[f"http_{got['missing']}"] += 1
            continue
        fb = got["body"]
        if fb.get("phase") != "QUALIFYING":
            stats["not_qualifying"] += 1
            continue
        for step, call in calls_of(fb):
            name, args, obs = call.get("tool_name"), call.get("args") or {}, call.get("observation")
            if name == "find_goods" and isinstance(obs, dict) and "listings_set" in obs:
                key = canon([args.get("free_search_for"), args.get("token_token")])
                compact = {"count_count": obs.get("count_count"), "further": obs.get("further"),
                           "ids": [row.get("id") for row in obs.get("listings_set") or []],
                           "extra_keys": sorted(set(obs) - {"count_count", "further", "listings_set"})}
                pages[key][canon(compact)] += 1
                page_prov.setdefault(key, eid)
                for row in obs.get("listings_set") or []:
                    product_rows[row.get("id")][canon(row)] += 1
            elif name == "detail_product" and isinstance(obs, dict) and obs.get("id"):
                product_details[obs["id"]][canon(obs)] += 1
            elif name == "contrast_products" and isinstance(obs, dict) and isinstance(obs.get("listings_set"), list):
                for record in obs["listings_set"]:
                    if isinstance(record, dict) and record.get("id"):
                        product_details[record["id"]][canon(record)] += 1
        episodes.append((eid, prov, got["observed_at"], fb))
    report["qualifying_feedback_missing"] = dict(missing)
    report["qualifying_stats"] = dict(stats)
    # Canonical product rows and details: the most frequent observation; count disagreements.
    catalogue = {}
    row_conflicts = detail_conflicts = 0
    for pid in set(product_rows) | set(product_details):
        rows, details = product_rows.get(pid, {}), product_details.get(pid, {})
        row = json.loads(rows.most_common(1)[0][0]) if rows else None
        detail = json.loads(details.most_common(1)[0][0]) if details else None
        row_conflicts += len(rows) > 1
        detail_conflicts += len(details) > 1
        if row is None and detail is not None:
            row = {k: v for k, v in detail.items() if k != "facts"}
        catalogue[pid] = {"id": pid, "row": row, "detail": detail,
                          "row_from_detail": not rows, "row_variants": len(rows), "detail_variants": len(details)}
    page_table = {}
    page_conflicts = 0
    for key, variants in pages.items():
        best = json.loads(variants.most_common(1)[0][0])
        page_conflicts += len(variants) > 1
        query, token = json.loads(key)
        page_table[key] = {"q": query, "t": token, **best, "seen": sum(variants.values()), "variants": len(variants),
                           "first_episode": page_prov[key]}
    report["catalogue"] = {"products": len(catalogue), "with_detail": sum(1 for r in catalogue.values() if r["detail"]),
                           "row_conflicts": row_conflicts, "detail_conflicts": detail_conflicts}
    report["search_pages"] = {"keys": len(page_table), "conflicting_keys": page_conflicts,
                              "distinct_queries": len({p["q"] for p in page_table.values()})}
    # Episodes, with observations replaced by references where the replica can rebuild them exactly.
    rows_out = []
    inline_counts = collections.Counter()
    for eid, prov, observed_at, fb in episodes:
        steps = []
        for step, call in calls_of(fb):
            name, args, obs = call.get("tool_name"), call.get("args") or {}, call.get("observation")
            rec = {"i": step.get("step_index"), "tool": name, "args": args, "h": ohash(obs),
                   "done": call.get("done"), "err": call.get("error_code")}
            rebuilt = rebuild(name, args, catalogue, page_table)
            if rebuilt is not None and canon(rebuilt) == canon(obs):
                rec["ref"] = name
            else:
                rec["obs"] = obs
                inline_counts[name] += 1
            if step.get("shopper_message") is not None:
                rec["shopper_message"] = step.get("shopper_message")
            steps.append(rec)
        rows_out.append({"episode_result_id": eid, **{k: prov[k] for k in (
            "agent_version_id", "eval_run_id", "validator_hotkey", "run_completed_at", "catalog_epoch",
            "runtime_version", "contract_version")}, "feedback_observed_at": observed_at,
            "task_id": fb.get("task_id"), "phase": fb.get("phase"), "passed": fb.get("passed"),
            "paid_reward": fb.get("paid_reward"), "failure_category": fb.get("failure_category"),
            "termination_code": fb.get("termination_code"), "end_reason": fb.get("end_reason"),
            "outcome": fb.get("outcome"), "step_count": fb.get("step_count"),
            "tool_call_count": fb.get("tool_call_count"), "observable_issues": fb.get("observable_issues"),
            "query": fb.get("query"), "steps": steps})
    report["episodes"] = {"qualifying": len(rows_out), "inline_observations": dict(inline_counts)}
    return goals, versions, catalogue, page_table, rows_out


def rebuild(name, args, catalogue, page_table):
    """The observation the replica serves for a recorded read (None when it has no exact record)."""
    if name == "find_goods":
        page = page_table.get(canon([args.get("free_search_for"), args.get("token_token")]))
        if page is None or page.get("extra_keys"):
            return None
        rows = []
        for pid in page["ids"]:
            entry = catalogue.get(pid)
            if entry is None or entry["row"] is None:
                return None
            rows.append(entry["row"])
        return {"count_count": page["count_count"], "further": page["further"], "listings_set": rows}
    if name == "detail_product":
        entry = catalogue.get(args.get("chosen_item_id"))
        return entry["detail"] if entry else None
    if name == "contrast_products":
        ids = args.get("chosen_listings")
        if not isinstance(ids, list) or not ids or len(ids) > CONTRAST_MAX:
            return None
        records = [(catalogue.get(pid) or {}).get("detail") for pid in ids]
        return {"listings_set": records} if all(records) else None
    return None


# ----------------------------------------------------------------------------- terminal tools

TERMINAL = {
    # Names, argument names and observation shapes: FAITHFUL (observed in passed qualifying episodes).
    # Descriptions, argument types and the enum: INVENTED/ASSUMED (the real tool descriptions are not released).
    "observed": True,
    "tools": [
        {"name": "put_quantity", "role": "cart_change", "id_arg": "article", "qty_arg": "count_needed",
         "verb_arg": "verb_type", "verbs": {"plus": "add", "discard": "remove"},
         "args": {"article": "string", "count_needed": "integer", "verb_type": "string"},
         "required": ["article", "verb_type"],   # FAITHFUL: count_needed omitted was accepted as one unit
         "description": ("Change the trolley. With verb_type 'plus', put count_needed units of the listing whose id "
                         "is article into the trolley; with verb_type 'discard', take count_needed units of it out. "
                         "Returns the listing id and its quantity now in the trolley.")},
        {"name": "submit_purchase", "role": "checkout", "args": {}, "required": [],
         "description": "Buy everything currently in the trolley and place the order. Ends the session."},
        {"name": "decline", "role": "decline", "note_arg": "explanation_note", "args": {"explanation_note": "string"},
         "required": [],   # FAITHFUL: decline({}) was accepted ({"fine": true}, termination declined)
         "description": ("End the session without buying anything; explanation_note is shown to the customer and "
                         "should say why nothing was bought.")},
    ],
    "shapes": {
        "trolley": {"grand_total_cost": {"$total": True}, "lines_lines": {"$lines": {"id": "id", "name": "name",
                                                                                   "price": "price", "qty": "qty"}}},
        "put": {"id": {"$ctx": "id"}, "qty": {"$ctx": "qty"}},
        "checkout": {"fine": True},
        "decline": {"fine": True},
    },
}


def check_terminal(episodes, report):
    """Confirm the recorded terminal calls match TERMINAL (names, argument keys, observation shapes)."""
    seen = collections.Counter()
    mismatches = collections.Counter()
    for row in episodes:
        for step in row["steps"]:
            name = step["tool"]
            if name in READ_TOOLS:
                continue
            seen[name] += 1
            spec = next((t for t in TERMINAL["tools"] if t["name"] == name), None)
            obs = step.get("obs")
            if spec is None:
                mismatches["unknown_tool:" + name] += 1
                continue
            if not set(spec.get("required") or []) <= set(step["args"]) or not set(step["args"]) <= set(spec["args"]):
                mismatches[f"{name}:args:{sorted(step['args'])}"] += 1
            if name == "put_quantity":
                if step["args"].get("verb_type") not in spec["verbs"]:
                    mismatches[f"put_quantity:verb:{step['args'].get('verb_type')}"] += 1
                if not (isinstance(obs, dict) and set(obs) == {"id", "qty"}):
                    mismatches["put_quantity:obs:" + canon(obs)[:80]] += 1
            elif obs != {"fine": True}:
                mismatches[f"{name}:obs:" + canon(obs)[:80]] += 1
    report["terminal"] = {"calls": dict(seen), "mismatches": dict(mismatches)}


# ----------------------------------------------------------------------------- orders, labels, shopper

def final_order(row):
    """The ordered lines [(id, qty)] of a placed order, from the recorded put_quantity observations."""
    trolley = {}
    for step in row["steps"]:
        if step["tool"] == "put_quantity":
            obs = step.get("obs")
            if isinstance(obs, dict) and "id" in obs and "qty" in obs:
                trolley[obs["id"]] = obs["qty"]
        if step["tool"] == "submit_purchase":
            break
    return sorted([[pid, qty] for pid, qty in trolley.items() if qty and qty > 0])


def parse_reveal(text):
    """Hidden-need wording (shared with the replica: r20_replica_world.REVEAL_TEMPLATES)."""
    return replica_module().parse_reveal(text)


STOP = set("a an the for of or and to do you need particular any have requirement requirements requested item "
           "please give value limit say no preference tell me only ones that matter is it what which would like "
           "your with in on be are this there".split())


def content_words(text):
    return [w for w in re.findall(r"[a-z0-9]+", str(text).casefold()) if w not in STOP and len(w) > 1]


def build_tasks(goals, episodes, catalogue, report):
    by_task = collections.defaultdict(list)
    for row in episodes:
        by_task[row["task_id"]].append(row)
    reply_tasks = collections.defaultdict(set)
    for row in episodes:
        for step in row["steps"]:
            if step["tool"] == "contact_customer" and isinstance(step.get("obs"), dict):
                reply_tasks[step["obs"].get("value")].add(row["task_id"])
    generic = sorted(reply for reply, tasks in reply_tasks.items()
                     if isinstance(reply, str) and len(tasks) >= 3 and parse_reveal(reply) is None)
    tasks = {}
    unparsed = collections.Counter()
    for task_id, goal in sorted(goals.items()):
        rows = by_task.get(task_id, [])
        qa = collections.Counter()
        needs = {}
        task_generic = collections.Counter()
        confused = collections.Counter()
        for row in rows:
            for step in row["steps"]:
                if step["tool"] != "contact_customer" or not isinstance(step.get("obs"), dict):
                    continue
                question, answer = step["args"].get("note_text"), step["obs"].get("value")
                if not isinstance(question, str) or not isinstance(answer, str):
                    continue
                qa[(question, answer)] += 1
                parsed = parse_reveal(answer)
                if parsed:
                    prop, value = parsed
                    key = prop.casefold()
                    need = needs.setdefault(key, {"field": prop, "value": value, "reveals": collections.Counter(),
                                                  "trigger_questions": collections.Counter(),
                                                  "values": collections.Counter()})
                    need["reveals"][answer] += 1
                    need["values"][value] += 1
                    need["trigger_questions"][question] += 1
                elif answer in generic:
                    task_generic[answer] += 1
                elif replica_module().CONFUSED.search(answer):
                    confused[answer] += 1
                else:
                    unparsed[answer] += 1
        hidden = []
        for key, need in sorted(needs.items()):
            value = need["values"].most_common(1)[0][0]
            hidden.append({"field": need["field"], "value": value,
                           "aliases": sorted({need["field"]} | {" ".join(content_words(need["field"]))}),
                           "reveal": need["reveals"].most_common(1)[0][0],
                           "reveals": dict(need["reveals"]),
                           "trigger_questions": dict(need["trigger_questions"]),
                           "value_variants": dict(need["values"])})
        tasks[task_id] = {"task_id": task_id, "goal_text": goal, "step_limit": 38, "message_limit": 3,
                          "episodes": len(rows),
                          "shopper": {"qa": [{"q": q, "a": a, "n": n} for (q, a), n in sorted(qa.items())],
                                      "generic": sorted(task_generic) or generic,
                                      "confused": dict(confused)},
                          "hidden_needs": hidden}
    report["shopper"] = {"generic_pool": generic, "unparsed_specific_replies": dict(unparsed.most_common(40)),
                         "hidden_needs": {t: [(n["field"], n["value"]) for n in v["hidden_needs"]]
                                          for t, v in tasks.items() if v["hidden_needs"]}}
    return tasks, generic


def build_labels(tasks, episodes, report):
    """Per task: order key -> verdict counts; decline verdict counts. Keys follow r20_replica_world.order_key."""
    stats = collections.Counter()
    for row in episodes:
        task = tasks.get(row["task_id"])
        if task is None:
            continue
        labels = task.setdefault("labels", {"orders": {}, "decline": None, "_decl": collections.Counter()})
        category = "correct" if row["passed"] else (row["failure_category"] or "unknown")
        if row["termination_code"] == "placed_order":
            lines = final_order(row)
            if not lines:
                stats["placed_order_without_lines"] += 1
                continue
            key = canon(sorted(lines))
            entry = labels["orders"].setdefault(key, {"counts": collections.Counter(), "episodes": []})
            entry["counts"][category] += 1
            entry["episodes"].append(row["episode_result_id"])
            stats["order_labels"] += 1
        elif row["termination_code"] == "declined":
            labels["_decl"][category] += 1
            stats["decline_labels"] += 1
    conflicts = []
    for task_id, task in tasks.items():
        labels = task.setdefault("labels", {"orders": {}, "decline": None, "_decl": collections.Counter()})
        for key, entry in labels["orders"].items():
            counts = entry["counts"]
            product_cats = [c for c in counts if c != "process_requirement_missed"]
            if len(product_cats) == 1:
                entry["category"] = product_cats[0]
            elif not product_cats:
                entry["category"] = "process_only"
            else:
                entry["category"] = "conflict"
                conflicts.append({"task": task_id, "order": key, "counts": dict(counts)})
            entry["n"] = sum(counts.values())
            entry["counts"] = dict(counts)
            entry["episodes"] = entry["episodes"][:20]
        decl = labels.pop("_decl")
        accepted_orders = [k for k, e in labels["orders"].items() if e["category"] == "correct"]
        if decl:
            cats = [c for c in decl if c != "process_requirement_missed"]
            if len(cats) == 1:
                labels["decline"] = {"category": cats[0], "n": sum(decl.values()), "counts": dict(decl),
                                     "why": "real declines on this task"}
            else:
                labels["decline"] = {"category": "conflict", "n": sum(decl.values()), "counts": dict(decl),
                                     "why": "real declines disagree"}
        elif accepted_orders:
            labels["decline"] = {"category": "request_not_met", "n": 0, "counts": {},
                                 "why": "inferred: a real order on this task passed, so a fit existed"}
        if labels["decline"] and labels["decline"]["category"] == "correct" and accepted_orders:
            conflicts.append({"task": task_id, "order": "decline", "counts": labels["decline"]["counts"],
                              "note": "a decline and an order both passed"})
    report["labels"] = {**dict(stats), "conflicts": conflicts}


def shopper_model(tasks, episodes, report):
    """Observed reveal rates when a question names every word of a hidden need's property."""
    R = replica_module()
    counts = collections.Counter()
    for row in episodes:
        needs = tasks.get(row["task_id"], {}).get("hidden_needs") or []
        for step in row["steps"]:
            obs = step.get("obs")
            if step["tool"] != "contact_customer" or not isinstance(obs, dict) or not isinstance(obs.get("value"), str):
                continue
            question = step["args"].get("note_text")
            if not isinstance(question, str):
                continue
            parsed = R.parse_reveal(obs["value"])
            for need in needs:
                band = R.need_band(question, need["field"]) or "none"
                counts[(band, "n")] += 1
                counts[(band, "reveal")] += bool(parsed and parsed[0].casefold() == need["field"].casefold())
    rates = {band: round(counts[(band, "reveal")] / counts[(band, "n")], 4)
             for band in ("full_few", "full_many", "partial", "none") if counts[(band, "n")]}
    model = {"reveal_rate": rates, "evidence": {f"{b}:{k}": v for (b, k), v in counts.items()},
             "rule": "a new question touching a hidden need's property reveals it at its band's observed rate; "
                     "the 'none' band never reveals in the replica"}
    report["shopper_model"] = model
    return model


# ----------------------------------------------------------------------------- rules

def twin_key(product):
    row, detail = product["row"] or {}, product["detail"]
    if detail is None:
        return None
    return canon([{k: v for k, v in row.items() if k != "id"}, detail.get("facts")])


def twin_table(catalogue):
    twins = collections.defaultdict(list)
    for pid, product in catalogue.items():
        key = twin_key(product)
        if key:
            twins[key].append(pid)
    return {pid: sorted(o for o in group if o != pid) for group in twins.values() if len(group) > 1 for pid in group}


def validate_rules(rules, labels, catalogue, twin_of):
    """Leave-one-out agreement of the rule checks with every single-line empirical label of one task."""
    R = replica_module()
    labelled = R.single_labels(labels)
    agree = disagree = abstain = 0
    disagreements = []
    for pid, category in labelled.items():
        record = catalogue.get(pid)
        if record is None:
            abstain += 1
            continue
        others = {k: v for k, v in labelled.items() if k != pid}
        got = R.rule_predict(rules, {"id": pid, **record}, others, twin_of, catalogue)
        if got is None:
            abstain += 1
        elif got[0] == category:
            agree += 1
        else:
            disagree += 1
            disagreements.append({"id": pid, "label": category, "rule": got[0], "why": got[1]})
    return {"agree": agree, "disagree": disagree, "abstain": abstain}, disagreements


def build_rules(tasks, catalogue, report, twin_of):
    """Per task: rule checks, validated only where they agree with every single-line empirical label."""
    R = replica_module()
    L = R.L   # GOAL_SPECS: FAITHFUL quotes over INVENTED structure
    summary = {}
    for task_id, task in tasks.items():
        spec = L.GOAL_SPECS.get(task_id)
        labels = task.setdefault("labels", {"orders": {}, "decline": None})
        if spec is None:
            continue
        rules = {"budget": spec["budget"], "stock": True, "cheapest": bool(spec.get("cheapest")),
                 "constraints": [{"field": c["field"], "op": c["op"], "value": c["value"]} for c in spec["constraints"]],
                 "needs": [{"field": n["field"], "value": n["value"]} for n in task.get("hidden_needs") or []]}
        agreement, disagreements = validate_rules(rules, labels, catalogue, twin_of)
        multi = [e for k, e in labels["orders"].items()
                 if (len(json.loads(k)) != 1 or json.loads(k)[0][1] != 1) and e["category"] not in ("conflict", "process_only")]
        multi_cats = {e["category"] for e in multi}
        rules["multi_unit_label"] = ({"category": multi_cats.pop(), "why": f"all {len(multi)} real multi-unit or "
                                      "multi-line orders on this task got this category"}
                                     if len(multi_cats) == 1 and multi and "correct" not in multi_cats else None)
        rules["validated"] = agreement["disagree"] == 0 and agreement["agree"] > 0
        rules["agreement"], rules["disagreements"] = agreement, disagreements[:10]
        labels["rules"] = rules
        summary[task_id] = {**agreement, "validated": rules["validated"]}
    report["rules"] = summary


def field_spellings(tasks, catalogue, report):
    """For the honest responders only: the real catalogue's spelling of each R16 constrained field (the most
    common fact key that matches it across space/underscore/hyphen)."""
    R = replica_module()
    keys = collections.Counter()
    for record in catalogue.values():
        for key in ((record.get("detail") or {}).get("facts") or {}):
            keys[key] += 1
    out = {}
    for task_id, task in tasks.items():
        spec = R.L.GOAL_SPECS.get(task_id) or {}
        mapping = {}
        for c in spec.get("constraints", []):
            options = [(n, k) for k, n in keys.items() if R.spelled(k) == R.spelled(c["field"])]
            if options:
                mapping[c["field"]] = max(options)[1]
        task["field_spellings"] = mapping
        out[task_id] = mapping
    report["field_spellings"] = out


# ----------------------------------------------------------------------------- search model

def build_search_model(page_table, catalogue):
    """Tie positions among equal-price listings in recorded chains (for the fallback's sort)."""
    chains = collections.defaultdict(dict)
    for page in page_table.values():
        chains[page["q"]][page["t"]] = page
    positions = collections.defaultdict(list)
    for query, pages in chains.items():
        page, ids, seen = pages.get(None), [], set()
        while page and id(page) not in seen:
            seen.add(id(page))
            ids.extend(page["ids"])
            page = pages.get(page["further"]) if page["further"] else None
        groups = collections.defaultdict(list)
        for pid in ids:
            price = (catalogue.get(pid) or {}).get("row", {}).get("price")
            groups[price].append(pid)
        for group in groups.values():
            if len(group) > 1:
                for rank, pid in enumerate(group):
                    positions[pid].append(rank / (len(group) - 1))
    return {"tie_rank": {pid: round(sum(v) / len(v), 4) for pid, v in positions.items()},
            "fields": ["name", "aisle_name", "brand", "fact values"], "sort": "price, tie_rank, id",
            "page_size": 4, "count_cap": 750, "token_prefix": "vuvepa"}


# ----------------------------------------------------------------------------- versions and issues

def build_versions(versions, episodes):
    per = collections.defaultdict(lambda: {"episodes": 0, "passed": 0, "tasks": set()})
    for row in episodes:
        v = per[row["agent_version_id"]]
        v["episodes"] += 1
        v["passed"] += bool(row["passed"])
        v["tasks"].add(row["task_id"])
    out = {}
    for vid, doc in versions.items():
        status = (doc.get("status") or {}).get("body") or {}
        runs = (doc.get("runs") or {}).get("body") or []
        qruns = [r for r in runs if isinstance(r, dict) and r.get("phase") == "QUALIFYING" and r.get("is_included")]
        out[vid] = {"agent_version_id": vid, "agent_name": status.get("agent_name"),
                    "miner_hotkey": status.get("miner_hotkey"), "version_number": status.get("version_number"),
                    "submitted_at": status.get("submitted_at"), "state": status.get("state"),
                    "final_score": status.get("final_score"), "race_score": status.get("race_score"),
                    "selection_reason": doc["selection"]["reason"],
                    "qualifying_runs": [{"eval_run_id": r.get("eval_run_id"), "validator_hotkey": r.get("validator_hotkey"),
                                         "validator_score": r.get("validator_score"), "completed_at": r.get("completed_at"),
                                         "inference_total": r.get("inference_total"),
                                         "inference_cost_usd": (r.get("sandbox_metadata") or {}).get("inference_cost_usd")}
                                        for r in qruns],
                    "harvested_episodes": per[vid]["episodes"], "harvested_passed": per[vid]["passed"],
                    "status_observed_at": (doc.get("status") or {}).get("observed_at")}
    return out


def collect_issues(episodes):
    issues = collections.Counter()
    examples = {}
    for row in episodes:
        for step in row["steps"]:
            obs = step.get("obs")
            if isinstance(obs, dict) and ("issue" in obs or "error_code" in obs):
                key = (step["tool"], canon(obs)[:200])
                issues[key] += 1
                examples.setdefault(key, {"args": step["args"], "episode": row["episode_result_id"], "step": step["i"]})
            if step.get("err") is not None:
                issues[(step["tool"], "error_code=" + str(step["err"]))] += 1
    return [{"tool": k[0], "observation": k[1], "n": n, "example": examples.get(k)} for k, n in issues.most_common()]


# ----------------------------------------------------------------------------- race

MESSAGE_HINTS = ("say", "message", "words", "note", "text", "ask", "tell", "question")
REPO = HERE.parent.parent
REPO_RACE_ARCHIVES = (   # public race feedback collected earlier by the same public endpoints, kept in winners/
    ({"race_id": "2d4b88b2-e324-4f00-b12f-d39c4612c6c1", "race_number": 33, "agent_version_id": "06b04862-d027-72e3-8000-e940138627b3",
      "agent_name": "child"}, "winners/research/child-public/race33-problems.json", "winners/research/child-public/feedback",
     "2026-12-03T10:01:01Z"),
    ({"race_id": "39da7c12-ca80-48b6-a568-b171288f3f25", "race_number": 42, "agent_version_id": "06b105ae-7172-74b7-8000-55560959112a",
      "agent_name": "REIGN"}, "winners/raw/current-winner-race42-problems.json", "winners/agents/06b105ae-7172-74b7-8000-55560959112a/feedback",
     "2026-12-03"),
)


def race_role(name, args, obs):
    """A coarse role for a randomized race tool, from its recorded arguments and observation keys."""
    keys = set(obs) if isinstance(obs, dict) else set()
    if "value" in keys and len(keys) == 1:
        return "message"
    if "entries" in keys and isinstance(obs.get("entries"), list) and any(
            k in a.casefold() for a in args for k in ("search", "query", "keyword", "find", "group", "cap")):
        return "search"
    if any(k in keys for k in ("matches", "matches_list", "listings", "results", "hits")) or any(
            isinstance(v, list) and v and isinstance(v[0], dict) and any("id" in k for k in v[0]) for v in
            (obs.values() if isinstance(obs, dict) else [])) and any("search" in a.casefold() or "query" in a.casefold() or "keyword" in a.casefold() for a in args):
        return "search"
    if obs in ({"fine_result": True}, {"accepted": True}, {"fine": True}) or (isinstance(obs, dict) and len(keys) == 1 and list(obs.values())[0] is True):
        return "finish"
    return "other"


def race_order(row_steps):
    """Final cart as [(id, qty)] from a race episode: the last observation that lists cart lines (also inside a
    result nested under an injected-note key, as in race 48)."""
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    import membership as M  # noqa: E402  (the generic cart reader shared with the membership checks)
    last = None
    for step in row_steps:
        if step["role"] == "search":
            continue
        lines = M.cart_lines(step["obs"])
        if lines is not None:
            last = sorted([[i, q] for i, q in lines if q > 0])
    return last


def build_race(raw: Path, report: dict) -> dict:
    sel_path = raw / "race-selection.json"
    agents = json.loads(sel_path.read_text())["agents"] if sel_path.exists() else []
    races = {}
    label_index = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    obs_index = collections.defaultdict(lambda: collections.defaultdict(set))
    episodes_out = []
    sources = []
    for agent in agents:
        path = raw / "race" / agent["race_id"] / agent["agent_version_id"] / "problems.json.gz"
        if path.exists():
            sources.append((agent, load(path), lambda eid: feedback(raw, eid)))
    for agent, problems, folder, observed in REPO_RACE_ARCHIVES:
        if (REPO / problems).exists() and (REPO / folder).exists():
            doc = {"body": json.loads((REPO / problems).read_text())}
            def local(eid, folder=folder, observed=observed):
                path = REPO / folder / f"{eid}.json"
                if not path.exists():
                    return None
                body = json.loads(path.read_text())
                return {"observed_at": observed, "body": body.get("response", body)}
            sources.append(({**agent, "source": "repository archive " + folder}, doc, local))
    agents = [a for a, _, _ in sources]
    for agent, doc, fetch_fb in sources:
        rid, vid = agent["race_id"], agent["agent_version_id"]
        prov = episode_index(doc)
        race = races.setdefault(rid, {"race_id": rid, "race_number": agent["race_number"], "agents": [],
                                      "catalog_epochs": collections.Counter(), "episodes": 0, "downloaded": 0,
                                      "query_null": 0, "families": collections.Counter(),
                                      "failure_categories": collections.Counter(), "termination": collections.Counter(),
                                      "end_reason": collections.Counter(), "passed": 0, "tool_names": collections.Counter(),
                                      "tasks": set(), "messages_per_episode": collections.Counter(),
                                      "steps": [], "multi_line_orders": 0, "orders": 0, "suite_ids": collections.Counter(),
                                      "search_pages": 0, "search_pages_price_sorted": 0,
                                      "search_page_sizes": collections.Counter(), "confused_replies": 0,
                                      "replies": 0, "episodes_with_injected_notes": 0, "injected_note_examples": []})
        race["suite_ids"][((doc.get("body") or {}).get("suite_id"))] += 1
        scores = {}
        for eid, p in prov.items():
            race["episodes"] += 1
            race["catalog_epochs"][p["catalog_epoch"]] += 1
            scores.setdefault(p["eval_run_id"], p["run_score"])
            got = fetch_fb(eid)
            if not got or "missing" in got:
                continue
            fb = got["body"]
            race["downloaded"] += 1
            race["query_null"] += fb.get("query") is None
            race["families"][fb.get("family")] += 1
            category = "correct" if fb.get("passed") else (fb.get("failure_category") or "unknown")
            race["failure_categories"][category] += 1
            race["termination"][fb.get("termination_code")] += 1
            race["end_reason"][fb.get("end_reason")] += 1
            race["passed"] += bool(fb.get("passed"))
            race["tasks"].add(fb.get("task_id"))
            race["steps"].append(fb.get("step_count") or 0)
            steps, messages = [], 0
            for step, call in calls_of(fb):
                name, args, obs = call.get("tool_name"), call.get("args") or {}, call.get("observation")
                role = race_role(name, args, obs)
                messages += role == "message"
                if role == "message":
                    race["replies"] += 1
                    race["confused_replies"] += bool(replica_module().CONFUSED_ANY.search(str(obs.get("value"))))
                race["tool_names"][name] += 1
                steps.append({"tool": name, "args": args, "role": role, "obs": obs, "h": ohash(obs)})
                if role != "message":
                    obs_index[(rid, fb.get("task_id"))][canon([name, args])].add(ohash(obs))
            race["messages_per_episode"][messages] += 1
            injected = []
            for st in steps:   # shopper notes delivered inside tool results under randomized keys (race 48)
                obs = st["obs"]
                if isinstance(obs, dict) and st["role"] != "message":
                    for key, value in obs.items():
                        if isinstance(value, list) and value and all(isinstance(v, str) for v in value) and not any(
                                re.match(r"\s*(product_id|sku_code|item_id|id)\s*:", v) for v in value):
                            injected.extend(value)
            if injected:
                race["episodes_with_injected_notes"] += 1
                if len(race["injected_note_examples"]) < 4:
                    race["injected_note_examples"].append(injected[0][:160])
            for st in steps:
                obs = st["obs"]
                if st["role"] != "search" or not isinstance(obs, dict):
                    continue
                for value in obs.values():
                    prices = []
                    if isinstance(value, list) and len(value) > 1 and all(isinstance(v, dict) for v in value):
                        key = next((k for k in ("price", "cost_amount", "cost", "amount") if k in value[0]), None)
                        prices = [v.get(key) for v in value] if key else []
                    elif isinstance(value, list) and len(value) > 1 and all(isinstance(v, str) for v in value):
                        found = [re.search(r"\bprice: (\d+)", v) for v in value]   # race 48 serializes rows as text
                        prices = [int(m.group(1)) for m in found] if all(found) else []
                    if prices:
                        if all(isinstance(x, (int, float)) for x in prices):
                            race["search_pages"] += 1
                            race["search_pages_price_sorted"] += all(a <= b for a, b in zip(prices, prices[1:]))
                            race["search_page_sizes"][len(prices)] += 1
            order = race_order(steps) if fb.get("termination_code") == "placed_order" else None
            if fb.get("termination_code") == "placed_order":
                race["orders"] += 1
                if order and (len(order) > 1 or order[0][1] != 1):
                    race["multi_line_orders"] += 1
            key = canon(order) if order else ("decline" if fb.get("termination_code") == "declined" else None)
            if key:
                label_index[(rid, fb.get("task_id"))][key][category] += 1
            episodes_out.append({"race_id": rid, "episode_result_id": eid, "agent_version_id": vid,
                                 "eval_run_id": p["eval_run_id"], "validator_hotkey": p["validator_hotkey"],
                                 "run_completed_at": p["run_completed_at"], "feedback_observed_at": got["observed_at"],
                                 "catalog_epoch": p["catalog_epoch"], "task_id": fb.get("task_id"),
                                 "passed": fb.get("passed"), "failure_category": fb.get("failure_category"),
                                 "termination_code": fb.get("termination_code"), "end_reason": fb.get("end_reason"),
                                 "step_count": fb.get("step_count"), "messages": messages, "order_key": key,
                                 "tools": [s["tool"] for s in steps]})
        race["agents"].append({**agent, "run_scores": scores})
    # empirical judge, leave-one-episode-out, within each race task
    agree = disagree = covered = total = 0
    for row in episodes_out:
        if not row["order_key"]:
            continue
        total += 1
        counts = label_index[(row["race_id"], row["task_id"])][row["order_key"]].copy()
        mine = "correct" if row["passed"] else (row["failure_category"] or "unknown")
        counts[mine] -= 1
        others = [c for c, n in counts.items() if n > 0 and c != "process_requirement_missed"]
        if mine == "process_requirement_missed":
            continue
        if len(others) == 1:
            covered += 1
            agree += others[0] == mine
            disagree += others[0] != mine
    determinism = collections.Counter()
    for (rid, task), calls in obs_index.items():
        for key, hashes in calls.items():
            determinism["same" if len(hashes) == 1 else "differs"] += 1
    out_races = []
    for race in races.values():
        steps = sorted(race.pop("steps"))
        out_races.append({**{k: (dict(v) if isinstance(v, collections.Counter) else v) for k, v in race.items()
                             if k != "tasks"}, "tasks": len(race["tasks"]),
                          "median_steps": steps[len(steps) // 2] if steps else None,
                          "distinct_tool_names": len(race["tool_names"])})
    result = {"counts": {"races": len(out_races), "agents": len(agents), "episodes": len(episodes_out)},
              "races": sorted(out_races, key=lambda r: r["race_number"]),
              "empirical_judge_leave_one_out": {"orders_and_declines": total, "covered": covered, "agree": agree,
                                                "disagree": disagree},
              "repeated_call_observations": dict(determinism),
              "labels": {f"{rid}|{task}": {k: dict(v) for k, v in keys.items()} for (rid, task), keys in label_index.items()},
              "episodes": episodes_out}
    report["race"] = {k: result[k] for k in ("counts", "empirical_judge_leave_one_out", "repeated_call_observations")}
    return result


def build_race48_contract(raw: Path) -> dict:
    """The race-48 store contract as released: tool and argument names per world, result keys, text-record field
    orders, wrapper keys, pacing and confused shopper replies, each with counts and a source episode."""
    import re as _re
    sel_path = raw / "race-selection.json"
    agents = [a for a in (json.loads(sel_path.read_text())["agents"] if sel_path.exists() else []) if a["race_number"] == 48]
    tools = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    keys = collections.defaultdict(collections.Counter)
    formats = collections.defaultdict(collections.Counter)
    wrappers, pacing, confused = collections.Counter(), collections.Counter(), collections.Counter()
    source, example = {}, {}
    pace_re = _re.compile(r"\b(singly|one query each time|one thing at a go|in turn|space them out)\b", _re.I)
    R = replica_module()
    episodes = 0
    for agent in agents:
        doc = load(raw / "race" / agent["race_id"] / agent["agent_version_id"] / "problems.json.gz")
        for group in (doc.get("body") or {}).get("generated_results") or []:
            for item in (group.get("items") or {}).get("items") or []:
                got = feedback(raw, item.get("episode_result_id") or "")
                if not got or "missing" in got:
                    continue
                episodes += 1
                eid, world = item["episode_result_id"], item.get("family")
                for _, call in calls_of(got["body"]):
                    name, obs = call.get("tool_name"), call.get("observation")
                    tools[world][name][",".join(sorted(call.get("args") or {}))] += 1
                    source.setdefault(f"tool|{world}|{name}", eid)
                    if not isinstance(obs, dict):
                        continue
                    keys[f"{world}|{name}"][",".join(sorted(obs))] += 1
                    stack = [(obs, 0)]
                    while stack:
                        node, depth = stack.pop()
                        for key, value in node.items():
                            if isinstance(value, dict):
                                wrappers[key] += 1
                                source.setdefault(f"wrapper|{key}", eid)
                                stack.append((value, depth + 1))
                            texts = [value] if isinstance(value, str) else value if isinstance(value, list) else []
                            for text in texts:
                                if isinstance(text, str) and _re.match(r"(sku_code|product_id): ", text):
                                    order = ",".join(_re.findall(r"(?:^| \| )([a-z_]+): ", text))
                                    fkey = f"{world}|{name}|{key}|{order}"
                                    formats[fkey]["n"] += 1
                                    source.setdefault(f"format|{fkey}", eid)
                                    example.setdefault(fkey, text[:300])
                    reply = obs.get("value")
                    if isinstance(reply, str) and not _re.match(r"(sku_code|product_id): ", reply):
                        if pace_re.search(reply):
                            pacing[reply] += 1
                            source.setdefault(f"pacing|{reply}", eid)
                            example.setdefault(f"pacing|{reply}", str((call.get("args") or {}))[:200])
                        elif R.CONFUSED_ANY.search(reply) or _re.search(r"jargon|clearer|ditch|stalled|dense|did not land", reply, _re.I):
                            confused[reply] += 1
                            source.setdefault(f"confused|{reply}", eid)
    return {"race_number": 48, "episodes": episodes, "agents": len(agents),
            "tools": {w: {t: dict(a) for t, a in tw.items()} for w, tw in tools.items()},
            "observation_keys": {k: dict(v.most_common(5)) for k, v in keys.items()},
            "text_formats": {k: {"n": v["n"], "example": example[k], "source": source[f"format|{k}"]} for k, v in formats.items()},
            "wrapper_keys": {k: {"n": n, "source": source[f"wrapper|{k}"]} for k, n in wrappers.most_common(20)},
            "pacing_replies": {k: {"n": n, "source": source[f"pacing|{k}"], "question": example[f"pacing|{k}"]}
                               for k, n in pacing.most_common(10)},
            "confused_replies": {k: {"n": n, "source": source[f"confused|{k}"]} for k, n in confused.most_common(15)},
            "tool_sources": {k.split("|", 1)[1]: v for k, v in source.items() if k.startswith("tool|")}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--out", default=str(HERE / "data"))
    ap.add_argument("--race-only", action="store_true",
                    help="rebuild race.json.gz only and update its manifest entry (qualifying files untouched)")
    args = ap.parse_args(argv)
    raw, out = Path(args.raw), Path(args.out)
    report = {}
    if args.race_only:
        manifest = json.loads((out / "manifest.json").read_text())
        race = build_race(raw, report)
        manifest["files"]["race.json.gz"] = write_gz(out / "race.json.gz", race)
        manifest["files"]["race48_contract.json.gz"] = write_gz(out / "race48_contract.json.gz", build_race48_contract(raw))
        manifest["counts"]["race_episodes"] = race["counts"]["episodes"]
        manifest["report"]["race"] = report["race"]
        (out / "manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False, default=str) + "\n")
        print(json.dumps(report["race"], indent=1))
        return 0
    goals, versions, catalogue, page_table, episodes = build_qualifying(raw, out, report)
    check_terminal(episodes, report)
    tasks, generic = build_tasks(goals, episodes, catalogue, report)
    build_labels(tasks, episodes, report)
    twin_of = twin_table(catalogue)
    build_rules(tasks, catalogue, report, twin_of)
    field_spellings(tasks, catalogue, report)
    issues = collect_issues(episodes)
    report["issues"] = issues[:30]
    search_model = build_search_model(page_table, catalogue)
    version_rows = build_versions(versions, episodes)
    files = {}
    files["catalogue.jsonl.gz"] = write_gz(out / "catalogue.jsonl.gz", [
        {"id": pid, "row": r["row"], "detail": r["detail"], "row_from_detail": r["row_from_detail"]}
        for pid, r in sorted(catalogue.items())], lines=True)
    files["search_pages.jsonl.gz"] = write_gz(out / "search_pages.jsonl.gz",
                                              [page_table[k] for k in sorted(page_table)], lines=True)
    files["episodes.jsonl.gz"] = write_gz(out / "episodes.jsonl.gz", episodes, lines=True)
    files["tasks.json.gz"] = write_gz(out / "tasks.json.gz", tasks)
    files["terminal.json.gz"] = write_gz(out / "terminal.json.gz", {**TERMINAL, "issues": issues})
    files["search_model.json.gz"] = write_gz(out / "search_model.json.gz", search_model)
    files["twins.json.gz"] = write_gz(out / "twins.json.gz", twin_of)
    files["shopper_model.json.gz"] = write_gz(out / "shopper_model.json.gz", shopper_model(tasks, episodes, report))
    files["versions.json.gz"] = write_gz(out / "versions.json.gz", version_rows)
    race = build_race(raw, report)
    files["race.json.gz"] = write_gz(out / "race.json.gz", race)
    files["race48_contract.json.gz"] = write_gz(out / "race48_contract.json.gz", build_race48_contract(raw))
    manifest = {"schema": "r20.qualifying_replica.v1", "catalog_epoch": EPOCH,
                "built_from": "public GET /v1/public/... responses collected by collect.py (scratch raw folder)",
                "counts": {"agent_versions_selected": len(versions),
                           "agent_versions_with_episodes": sum(1 for v in version_rows.values() if v["harvested_episodes"]),
                           "qualifying_episodes": len(episodes), "products": len(catalogue),
                           "products_with_detail": sum(1 for r in catalogue.values() if r["detail"]),
                           "search_page_keys": len(page_table),
                           "distinct_queries": len({p["q"] for p in page_table.values()}),
                           "race_episodes": race["counts"]["episodes"]},
                "files": files, "report": report}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False, default=str) + "\n")
    print(json.dumps(manifest["counts"], indent=1))
    print(json.dumps({k: report[k] for k in ("catalogue", "search_pages", "episodes", "terminal", "labels")}, indent=1,
                     default=str)[:6000])
    return 0


if __name__ == "__main__":
    sys.exit(main())

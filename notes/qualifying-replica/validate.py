#!/usr/bin/env python3
"""Validation of the R20 qualifying-world replica against the harvested real episodes.

Reads only notes/qualifying-replica/data/ (no network, no paid call) and writes validation.json beside this file.

1. Observation fidelity: every harvested episode's tool calls are replayed through ReplicaWorld; each replica
   observation is compared with the recorded one (SHA-256 prefix of the canonical JSON). Shopper replies are also
   measured held out (leave-one-agent-version-out), since a recorded question replays its own recorded reply.
2. Fallback search: held out by agent version (catalogue from one half, queries recorded only by the other half).
3. Verdict agreement and coverage: each episode is judged with labels and rules built without its own agent version
   (leave-one-version-out), and compared with the real passed / failure_category.
4. Agent-level calibration: replica-judged score of each version's recorded episodes against its real final score
   (Spearman rank correlation).
5. Race: harvested race-phase statistics and the leave-one-episode-out empirical judge (race.json.gz).

Usage: python3 notes/qualifying-replica/validate.py [--skip-engines] [--engine-tasks N]
"""
from __future__ import annotations

import argparse
import collections
import copy
import json
import math
import random
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(HERE))

import r20_replica_world as R  # noqa: E402
import build_data as B  # noqa: E402


def spearman(xs, ys):
    def ranks(values):
        order = sorted(range(len(values)), key=lambda i: values[i])
        out = [0.0] * len(values)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
                j += 1
            for k in range(i, j + 1):
                out[order[k]] = (i + j) / 2 + 1
            i = j + 1
        return out
    if len(xs) < 3:
        return None
    rx, ry = ranks(xs), ranks(ys)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return round(num / den, 4) if den else None


def real_category(row):
    return "correct" if row["passed"] else (row["failure_category"] or "unknown")


# ----------------------------------------------------------------------------- labels per fold

def episode_label(row):
    """(key, category) contributed by one episode to the empirical labels, or None."""
    if row["termination_code"] == "placed_order":
        lines = B.final_order(row)
        return (R.canon(sorted(lines)), real_category(row)) if lines else None
    if row["termination_code"] == "declined":
        return ("decline", real_category(row))
    return None


class Folds:
    """Empirical labels and validated rules, rebuilt without one agent version."""

    def __init__(self, store):
        self.store = store
        self.total = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))   # task -> key -> cats
        self.by_version = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
        for row in store.episodes:
            got = episode_label(row)
            if got:
                self.total[row["task_id"]][got[0]][got[1]] += 1
                self.by_version[row["agent_version_id"]][(row["task_id"], got[0])][got[1]] += 1
        self.cache = {}

    def task(self, task_id, exclude_version):
        key = (task_id, exclude_version)
        if key in self.cache:
            return self.cache[key]
        base = self.store.tasks[task_id]
        task = {k: v for k, v in base.items() if k != "labels"}
        held = self.by_version.get(exclude_version, {})
        orders, declines = {}, collections.Counter()
        for okey, counts in self.total.get(task_id, {}).items():
            counts = counts - held.get((task_id, okey), collections.Counter())
            if not +counts:
                continue
            if okey == "decline":
                declines.update(counts)
                continue
            cats = [c for c in counts if c != "process_requirement_missed"]
            category = cats[0] if len(cats) == 1 else ("process_only" if not cats else "conflict")
            orders[okey] = {"category": category, "n": sum(counts.values()), "counts": dict(counts)}
        labels = {"orders": orders, "decline": None}
        accepted = [k for k, e in orders.items() if e["category"] == "correct"]
        if declines:
            cats = [c for c in declines if c != "process_requirement_missed"]
            labels["decline"] = {"category": cats[0] if len(cats) == 1 else "conflict", "n": sum(declines.values()),
                                 "counts": dict(declines), "why": "real declines on this task"}
        elif accepted:
            labels["decline"] = {"category": "request_not_met", "n": 0, "counts": {},
                                 "why": "inferred: a real order on this task passed, so a fit existed"}
        rules = copy.deepcopy((base.get("labels") or {}).get("rules") or {})
        if rules:
            agreement, disagreements = B.validate_rules(rules, labels, self.store.catalogue, self.store.twins)
            multi = [e for k, e in orders.items() if (len(json.loads(k)) != 1 or json.loads(k)[0][1] != 1)
                     and e["category"] not in ("conflict", "process_only")]
            cats = {e["category"] for e in multi}
            rules["multi_unit_label"] = ({"category": next(iter(cats)), "why": "all real multi-unit orders agree"}
                                         if len(cats) == 1 and multi and "correct" not in cats else None)
            rules["validated"] = agreement["disagree"] == 0 and agreement["agree"] > 0
            rules["agreement"] = agreement
            labels["rules"] = rules
        task["labels"] = labels
        self.cache[key] = task
        return task


# ----------------------------------------------------------------------------- replay

def replay(row, store, task=None):
    """Replay one recorded episode through the replica; returns (world, per-step comparison rows)."""
    world = R.ReplicaWorld(row["task_id"], store=store, task=task)
    out = []
    for index, step in enumerate(row["steps"], 1):
        if world.finished:
            out.append({"tool": step["tool"], "match": False, "why": "replica already finished"})
            continue
        result = world.respond({"step": index, "action": {"name": step["tool"], "args": step["args"]}})
        obs = result["observation"]
        out.append({"tool": step["tool"], "match": R.ohash(obs) == step["h"], "fallback": bool(world.fallbacks)})
    return world, out


def fidelity(store):
    per_tool = collections.defaultdict(collections.Counter)
    termination = collections.Counter()
    episodes_exact = 0
    mismatch_examples = collections.defaultdict(list)
    for row in store.episodes:
        world, steps = replay(row, store)
        exact = True
        for step, rec in zip(steps, row["steps"]):
            per_tool[step["tool"]]["match" if step["match"] else "differs"] += 1
            if not step["match"]:
                exact = False
                if len(mismatch_examples[step["tool"]]) < 3:
                    mismatch_examples[step["tool"]].append({"episode": row["episode_result_id"], "step": rec["i"],
                                                            "args": rec["args"], "why": step.get("why")})
        episodes_exact += exact
        termination["match" if world.final_termination() == row["termination_code"] else
                    f"{row['termination_code']}->{world.final_termination()}"] += 1
    rates = {tool: {"steps": sum(c.values()), "exact": c["match"],
                    "rate": round(c["match"] / max(1, sum(c.values())), 4)} for tool, c in sorted(per_tool.items())}
    reads = [t for t in rates if t in ("find_goods", "detail_product", "contrast_products", "trolley_contents")]
    agg = sum(rates[t]["exact"] for t in reads), sum(rates[t]["steps"] for t in reads)
    return {"episodes": len(store.episodes), "episodes_fully_exact": episodes_exact,
            "per_tool": rates, "search_detail_trolley_exact": {"exact": agg[0], "steps": agg[1],
                                                                 "rate": round(agg[0] / max(1, agg[1]), 4)},
            "termination_code": dict(termination), "mismatch_examples": dict(mismatch_examples)}


def shopper_held_out(store):
    """Leave-one-version-out shopper: reply class (generic / which hidden need) and exact text."""
    rows = []
    for row in store.episodes:
        for step in row["steps"]:
            if step["tool"] == "contact_customer" and isinstance(step.get("obs"), dict):
                q, a = step["args"].get("note_text"), step["obs"].get("value")
                if isinstance(q, str) and isinstance(a, str):
                    rows.append((row["task_id"], row["agent_version_id"], q, a))
    by_task = collections.defaultdict(list)
    for r in rows:
        by_task[r[0]].append(r)
    generic = set(store.manifest["report"]["shopper"]["generic_pool"])
    stats = collections.Counter()
    confusion = collections.Counter()
    for task_id, items in by_task.items():
        base = store.tasks[task_id]
        for (tid, vid, q, a) in items:
            others = [r for r in items if r[1] != vid]
            qa = collections.Counter((r[2], r[3]) for r in others)
            needs = []
            for need in base.get("hidden_needs") or []:
                seen = [r for r in others if B.parse_reveal(r[3]) and B.parse_reveal(r[3])[0].casefold() == need["field"].casefold()]
                if seen:
                    needs.append({**need, "reveal": collections.Counter(r[3] for r in seen).most_common(1)[0][0]})
            shopper = R.Shopper({"task_id": task_id,
                                 "shopper": {"qa": [{"q": k[0], "a": k[1], "n": n} for k, n in qa.items()],
                                             "generic": base["shopper"]["generic"]}, "hidden_needs": needs},
                                store.shopper_model)
            got, how = shopper.reply(q, 0)
            true_cls = "reveal:" + B.parse_reveal(a)[0].casefold() if B.parse_reveal(a) else ("generic" if a in generic else "other")
            got_cls = "reveal:" + B.parse_reveal(got)[0].casefold() if B.parse_reveal(got) else ("generic" if got in generic else "other")
            stats["messages"] += 1
            stats["class_match"] += true_cls == got_cls
            stats["exact_text"] += got == a
            confusion[(true_cls.split(":")[0], got_cls.split(":")[0])] += 1
            if true_cls.startswith("reveal"):
                stats["true_reveals"] += 1
                stats["reveals_recovered"] += got_cls == true_cls
            if got_cls.startswith("reveal"):
                stats["predicted_reveals"] += 1
                stats["predicted_reveals_right"] += got_cls == true_cls
            if how != "recorded":
                stats["unrecorded_questions"] += 1
                stats["unrecorded_true_reveals"] += true_cls.startswith("reveal")
                stats["unrecorded_replica_reveals"] += got_cls.startswith("reveal")
    n = max(1, stats["messages"])
    return {**dict(stats), "class_rate": round(stats["class_match"] / n, 4), "exact_rate": round(stats["exact_text"] / n, 4),
            "reveal_recall": round(stats["reveals_recovered"] / max(1, stats["true_reveals"]), 4),
            "reveal_precision": round(stats["predicted_reveals_right"] / max(1, stats["predicted_reveals"]), 4),
            "confusion(true,predicted)": {f"{k[0]}->{k[1]}": v for k, v in confusion.items()}}


# ----------------------------------------------------------------------------- fallback search calibration

def chains(store):
    out = collections.defaultdict(dict)
    for (q, t), page in store.pages.items():
        out[q][t] = page
    full = {}
    for q, pages in out.items():
        page, ids, complete, guard = pages.get(None), [], True, 0
        if page is None:
            continue
        first = page
        while page and guard < 300:
            guard += 1
            ids.extend(page["ids"])
            if page["further"]:
                nxt = pages.get(page["further"])
                if nxt is None:
                    complete = False
                page = nxt
            else:
                page = None
        full[q] = {"first": first["ids"], "count": first["count_count"], "ids": ids, "complete": complete}
    return full


def search_calibration(store, seed=20261209):
    versions = sorted({row["agent_version_id"] for row in store.episodes})
    rng = random.Random(seed)
    rng.shuffle(versions)
    half = set(versions[: len(versions) // 2])
    seen = {"A": set(), "B": set()}
    queries = {"A": set(), "B": set()}
    for row in store.episodes:
        side = "A" if row["agent_version_id"] in half else "B"
        for step in row["steps"]:
            args = step["args"]
            if step["tool"] == "find_goods":
                page = store.pages.get((args.get("free_search_for"), args.get("token_token")))
                if page:
                    seen[side].update(page["ids"])
                    queries[side].add(args.get("free_search_for"))
            elif step["tool"] == "detail_product":
                seen[side].add(args.get("chosen_item_id"))
            elif step["tool"] == "contrast_products" and isinstance(args.get("chosen_listings"), list):
                seen[side].update(args["chosen_listings"])
    results = {}
    all_chains = chains(store)
    for label, cat_side, query_side, detail_only in (("held_out", "A", "B", False), ("held_out_detail_only", "A", "B", True),
                                                     ("in_sample", None, None, False),
                                                     ("in_sample_detail_only", None, None, True)):
        if cat_side:
            catalogue = {pid: store.catalogue[pid] for pid in seen[cat_side] if pid in store.catalogue}
            qs = [q for q in queries[query_side] - queries[cat_side] if q in all_chains]
        else:
            catalogue = store.catalogue
            qs = list(all_chains)
        if detail_only:
            catalogue = {pid: row for pid, row in catalogue.items() if row.get("detail")}
        index = R.SearchIndex(catalogue, store.search_model)
        m = collections.Counter()
        overlaps, recalls, precisions, ratios = [], [], [], []
        for q in qs:
            truth = all_chains[q]
            pred = index.search(q)
            m["queries"] += 1
            if truth["count"] == 0:
                m["true_empty"] += 1
                m["empty_agree"] += not pred
                continue
            m["nonempty"] += 1
            true_aisle = store.catalogue[truth["first"][0]]["row"]["aisle_name"] if truth["first"] else None
            pred_aisle = store.catalogue[pred[0]]["row"]["aisle_name"] if pred else None
            m["aisle_right"] += true_aisle == pred_aisle
            first = set(truth["first"])
            overlaps.append(len(first & set(pred[:4])) / max(1, len(first)))
            ratios.append(len(pred) / max(1, truth["count"]))
            if truth["complete"]:
                reach = [pid for pid in truth["ids"] if pid in catalogue]
                if reach:
                    recalls.append(len(set(reach) & set(pred)) / len(reach))
                    precisions.append(len(set(reach) & set(pred)) / max(1, len(pred)) if pred else 0.0)
        mean = lambda xs: round(sum(xs) / len(xs), 4) if xs else None
        med = lambda xs: round(sorted(xs)[len(xs) // 2], 4) if xs else None
        results[label] = {**dict(m), "aisle_accuracy": round(m["aisle_right"] / max(1, m["nonempty"]), 4),
                          "first_page_overlap_mean": mean(overlaps),
                          "complete_chain_recall_of_reachable_mean": mean(recalls),
                          "complete_chain_precision_mean": mean(precisions),
                          "count_ratio_median": med(ratios), "catalogue_products": len(catalogue)}
    return results


# ----------------------------------------------------------------------------- verdicts and calibration

def verdicts(store):
    folds = Folds(store)
    rows = []
    for row in store.episodes:
        task = folds.task(row["task_id"], row["agent_version_id"])
        world, _ = replay(row, store, task)
        verdict = R.judge(world)
        rows.append({"episode": row["episode_result_id"], "version": row["agent_version_id"], "task": row["task_id"],
                     "termination": row["termination_code"], "real": real_category(row), "real_passed": row["passed"],
                     "replica": verdict.category, "correct": verdict.correct, "judged": verdict.judged,
                     "basis": verdict.basis})
    finals = [r for r in rows if r["termination"] in ("placed_order", "declined")]
    judged = [r for r in finals if r["judged"]]
    agree_cat = sum(r["replica"] == r["real"] for r in judged)
    agree_pass = sum(r["correct"] == r["real_passed"] for r in judged)
    by_basis = collections.Counter((r["basis"], r["replica"] == r["real"]) for r in judged)
    unjudged_real = collections.Counter(r["real"] for r in finals if not r["judged"])
    all_agree = sum((r["replica"] == r["real"]) for r in rows)
    summary = {
        "episodes": len(rows),
        "all_episodes_category_agreement": round(all_agree / max(1, len(rows)), 4),
        "final_orders_and_declines": len(finals),
        "judgeable": len(judged), "coverage": round(len(judged) / max(1, len(finals)), 4),
        "category_agreement_on_judged": round(agree_cat / max(1, len(judged)), 4),
        "passed_agreement_on_judged": round(agree_pass / max(1, len(judged)), 4),
        "by_basis(basis,agree)": {f"{k[0]}:{k[1]}": v for k, v in by_basis.items()},
        "unjudged_real_categories": dict(unjudged_real),
        "false_correct": sum(1 for r in judged if r["correct"] and not r["real_passed"]),
        "false_wrong": sum(1 for r in judged if not r["correct"] and r["real_passed"]),
        "orders_only": {
            "n": sum(1 for r in finals if r["termination"] == "placed_order"),
            "judged": sum(1 for r in judged if r["termination"] == "placed_order"),
            "agree": sum(1 for r in judged if r["termination"] == "placed_order" and r["replica"] == r["real"])},
        "declines_only": {
            "n": sum(1 for r in finals if r["termination"] == "declined"),
            "judged": sum(1 for r in judged if r["termination"] == "declined"),
            "agree": sum(1 for r in judged if r["termination"] == "declined" and r["replica"] == r["real"])},
    }
    return summary, rows


def calibration(store, rows):
    versions = R._read("versions.json.gz")
    per = collections.defaultdict(list)
    for r in rows:
        per[r["version"]].append(r)
    table = []
    for vid, items in per.items():
        v = versions.get(vid) or {}
        if v.get("final_score") is None:
            continue
        n = len(items)
        table.append({"version": vid, "name": v.get("agent_name"), "reason": v.get("selection_reason"),
                      "episodes": n, "real_final_score": v["final_score"],
                      "harvested_real_pass_rate": round(sum(r["real_passed"] for r in items) / n, 4),
                      "replica_score": round(sum(r["correct"] for r in items) / n, 4),
                      "replica_upper": round(sum(r["correct"] or not r["judged"] for r in items) / n, 4),
                      "unjudged": sum(not r["judged"] for r in items)})
    full = [t for t in table if t["episodes"] >= 50]
    out = {"versions": len(table), "versions_with_50plus_episodes": len(full),
           "spearman_replica_vs_real": spearman([t["replica_score"] for t in full], [t["real_final_score"] for t in full]),
           "spearman_upper_vs_real": spearman([t["replica_upper"] for t in full], [t["real_final_score"] for t in full]),
           "mean_abs_error": round(sum(abs(t["replica_score"] - t["real_final_score"]) for t in full) / max(1, len(full)), 4),
           "named": [t for t in table if (t["reason"] or "").startswith("pinned")],
           "table": sorted(table, key=lambda t: -t["real_final_score"])}
    return out


def regularities(store):
    """Evidence counts for each regularity of the snapshot a design could lean on (README regularity table)."""
    out = collections.Counter()
    all_chains = chains(store)
    for query, chain in all_chains.items():
        prices = [store.catalogue[pid]["row"]["price"] for pid in chain["ids"]]
        if len(prices) > 1:
            out["chains_with_2plus"] += 1
            out["chains_price_sorted"] += prices == sorted(prices)
        aisles = {store.catalogue[pid]["row"]["aisle_name"] for pid in chain["ids"]}
        if chain["complete"] and chain["ids"]:
            out["complete_nonempty_chains"] += 1
            out["complete_chains_one_aisle"] += len(aisles) == 1
    sizes = collections.Counter()
    for (query, token), page in store.pages.items():
        out["page_keys"] += 1
        out["pages_conflicting"] += page["variants"] > 1
        sizes[len(page["ids"])] += 1
        if page["further"]:
            out["tokens"] += 1
            out["tokens_vuvepa_offset"] += bool(re.fullmatch(R.TOKEN_PREFIX + r"\d+", page["further"]))
        out["count_cap_750"] += page["count_count"] == 750
    out["max_count_count"] = max(page["count_count"] for page in store.pages.values())
    names = collections.Counter(rec["row"]["name"] for rec in store.catalogue.values())
    for pid, rec in store.catalogue.items():
        out["products"] += 1
        out["products_sharing_a_name"] += names[rec["row"]["name"]] > 1
        facts = (rec.get("detail") or {}).get("facts")
        if facts is None:
            continue
        out["detailed"] += 1
        spelled = collections.Counter(R.spelled(k) for k in facts)
        out["detailed_with_duplicate_key_spellings"] += any(n > 1 for n in spelled.values())
        out["detailed_with_comma_values"] += any(isinstance(v, str) and ", " in v for v in facts.values())
    examples = []
    for task_id, task in sorted(store.tasks.items()):
        kind = R.query_terms(R.L.GOAL_SPECS[task_id]["kind"])
        for key, entry in (task.get("labels") or {}).get("orders", {}).items():
            lines = json.loads(key)
            if entry.get("category") != "correct" or len(lines) != 1:
                continue
            row = store.catalogue[lines[0][0]]["row"]
            out["accepted_single_listings"] += 1
            if not kind & R.query_terms(row["name"]):
                out["accepted_without_kind_word_in_name"] += 1
                if len(examples) < 8:
                    examples.append(f"{task_id} ({R.L.GOAL_SPECS[task_id]['kind']}): {row['name'][:70]} [{row['aisle_name']}]")
    replies = [step for row in store.episodes for step in row["steps"] if step["tool"] == "contact_customer"
               and isinstance(step.get("obs"), dict) and isinstance(step["obs"].get("value"), str)]
    out["shopper_replies"] = len(replies)
    out["shopper_confused_replies"] = sum(bool(R.CONFUSED_ANY.search(step["obs"]["value"])) for step in replies)
    return {**dict(out), "page_sizes": dict(sizes), "accepted_without_kind_word_examples": examples}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-engines", action="store_true")
    ap.add_argument("--out", default=str(HERE / "validation.json"))
    args = ap.parse_args(argv)
    store = R.Store.get()
    started = time.time()
    report = {"data_manifest_counts": store.manifest["counts"]}
    report["observation_fidelity"] = fidelity(store)
    print("fidelity", json.dumps(report["observation_fidelity"]["per_tool"]), flush=True)
    report["shopper_held_out"] = shopper_held_out(store)
    print("shopper", json.dumps({k: v for k, v in report["shopper_held_out"].items() if "rate" in k or "recall" in k or "precision" in k}), flush=True)
    report["fallback_search"] = search_calibration(store)
    print("search", json.dumps(report["fallback_search"]), flush=True)
    summary, rows = verdicts(store)
    report["verdict_agreement_leave_one_version_out"] = summary
    print("verdicts", json.dumps(summary), flush=True)
    report["calibration"] = calibration(store, rows)
    print("calibration", json.dumps({k: v for k, v in report["calibration"].items() if k not in ("table", "named")}), flush=True)
    report["regularities"] = regularities(store)
    race = R._read("race.json.gz")
    report["race"] = {k: race[k] for k in ("counts", "empirical_judge_leave_one_out", "repeated_call_observations")}
    report["race"]["races"] = [{k: v for k, v in r.items() if k not in ("agents",)} for r in race["races"]]
    report["seconds"] = round(time.time() - started, 1)
    Path(args.out).write_text(json.dumps(report, indent=1, default=str) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

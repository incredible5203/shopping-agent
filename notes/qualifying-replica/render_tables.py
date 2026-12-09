#!/usr/bin/env python3
"""Fill the generated tables of README.md from validation.json, data/manifest.json and the engine results.

Each table sits between ``<!-- BEGIN NAME -->`` and ``<!-- END NAME -->`` (or replaces a bare ``<!-- NAME -->``), so the
script can be re-run after a rebuild. Prose outside the markers is not touched.

Usage: python3 notes/qualifying-replica/render_tables.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(name):
    path = HERE / name
    return json.loads(path.read_text()) if path.exists() else None


def pct(a, b):
    return f"{a}/{b} ({100 * a / b:.1f} %)" if b else f"{a}/0"


def table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    out += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(out)


def counts_table(manifest):
    c = manifest["counts"]
    files = manifest["files"]
    rows = [("Agent versions selected / with harvested episodes", f"{c['agent_versions_selected']} / {c['agent_versions_with_episodes']}"),
            ("Qualifying episodes harvested (full interaction)", c["qualifying_episodes"]),
            ("Products (exact search row) / with exact detail record", f"{c['products']} / {c['products_with_detail']}"),
            ("Recorded search pages (query, token) / distinct query strings", f"{c['search_page_keys']} / {c['distinct_queries']}"),
            ("Race episodes (races 47 and 48 harvested; 33 and 42 from repository archives)", c["race_episodes"]),
            ("Derived data, all files", f"{sum(f['bytes'] for f in files.values()) / 1e6:.1f} MB; largest "
             f"{max(f['bytes'] for f in files.values()) / 1e6:.1f} MB (limit 40 MB)")]
    return table(["Item", "Count"], rows)


def validation_tables(v):
    f = v["observation_fidelity"]
    rows = [(tool, r["steps"], f"{100 * r['rate']:.2f} %") for tool, r in f["per_tool"].items()]
    agg = f["search_detail_trolley_exact"]
    out = ["**Observation fidelity** (every harvested episode's calls replayed through the replica; an observation "
           "matches when its canonical JSON hash equals the recorded one):", "",
           table(["Tool", "Steps replayed", "Exact"], rows), "",
           f"Search, detail, comparison and trolley observations together: {pct(agg['exact'], agg['steps'])} exact. "
           f"Episodes fully exact including shopper replies: {pct(f['episodes_fully_exact'], f['episodes'])}. "
           f"Termination code reproduced: {f['termination_code'].get('match', 0)}/{f['episodes']}. "
           "Shopper replies differ only where the real shopper gave the same question different replies in different "
           "episodes: the replica returns the most frequent one, so its exact rate equals the ceiling any deterministic "
           "replay can reach on these recordings.", ""]
    s = v["shopper_held_out"]
    out += ["**Shopper, held out by agent version** (each reply predicted from the other versions' data only):", "",
            table(["Measure", "Value"], [
                ("Messages", s["messages"]),
                ("Reply class (no-preference / reveal of which need) matches", f"{100 * s['class_rate']:.1f} %"),
                ("Exact reply text matches", f"{100 * s['exact_rate']:.1f} %"),
                ("Real reveals the replica also reveals (recall)", f"{100 * s['reveal_recall']:.1f} %"),
                ("Replica reveals that were real reveals (precision)", f"{100 * s['reveal_precision']:.1f} %"),
                ("Reveals on questions no other version asked: real / replica",
                 f"{s.get('unrecorded_true_reveals')} / {s.get('unrecorded_replica_reveals')} of {s.get('unrecorded_questions')}")]), ""]
    rows = []
    for label, r in v["fallback_search"].items():
        rows.append((label, r["queries"], f"{100 * r['aisle_accuracy']:.1f} %", f"{r['empty_agree']}/{r['true_empty']}",
                     r["first_page_overlap_mean"], r["complete_chain_recall_of_reachable_mean"],
                     r["complete_chain_precision_mean"], r["count_ratio_median"], r["catalogue_products"]))
    out += ["**Fallback search calibration** (recorded queries re-run through the fallback; `held_out`: catalogue "
            "from half of the versions, queries only the other half recorded):", "",
            table(["Set", "Queries", "Aisle right", "Empty agrees", "First-page overlap (top 4)",
                   "Complete-chain recall of reachable", "Precision", "Count ratio (median)", "Catalogue"], rows), ""]
    a = v["verdict_agreement_leave_one_version_out"]
    out += ["**Verdict agreement, leave one agent version out** (labels and rules rebuilt without the episode's own "
            "version, both runs):", "",
            table(["Measure", "Value"], [
                ("Episodes", a["episodes"]),
                ("Real final orders and declines", a["final_orders_and_declines"]),
                ("Judgeable (coverage)", f"{a['judgeable']} ({100 * a['coverage']:.1f} %)"),
                ("Category agrees with the real failure category, on judged", f"{100 * a['category_agreement_on_judged']:.2f} %"),
                ("Passed / not passed agrees, on judged", f"{100 * a['passed_agreement_on_judged']:.2f} %"),
                ("Replica correct but real failed / replica wrong but real passed", f"{a['false_correct']} / {a['false_wrong']}"),
                ("Orders: judged / agree", f"{a['orders_only']['judged']}/{a['orders_only']['n']} / {a['orders_only']['agree']}"),
                ("Declines: judged / agree", f"{a['declines_only']['judged']}/{a['declines_only']['n']} / {a['declines_only']['agree']}"),
                ("All episodes, category agrees (did_not_finish included; unjudged counts as disagreement)",
                 f"{100 * a['all_episodes_category_agreement']:.1f} %"),
                ("Unjudged real finishes by real category", a["unjudged_real_categories"]),
                ("Judged by basis (basis:agrees)", a["by_basis(basis,agree)"])]), ""]
    c = v["calibration"]
    rows = [(t["name"], t["version"][:8], t["reason"], t["episodes"], t["real_final_score"], t["replica_score"],
             t["replica_upper"], t["unjudged"]) for t in c["named"]]
    out += ["**Agent-level calibration** (replica-judged score of each version's recorded episodes, leave one version "
            "out, against its real qualifying score; `upper` counts unjudged as correct):", "",
            f"Versions with 50+ harvested episodes: {c['versions_with_50plus_episodes']}. Spearman rank correlation "
            f"replica vs real: **{c['spearman_replica_vs_real']}** (upper: {c['spearman_upper_vs_real']}); mean absolute "
            f"error {c['mean_abs_error']}.", "",
            table(["Agent", "Version", "Why selected", "Episodes", "Real score", "Replica", "Replica upper", "Unjudged"], rows),
            "", "All versions: `validation.json` `calibration.table`."]
    return "\n".join(out)


def engines_tables():
    out = []
    rows = []
    for name, label in (("engines-offline.json", "default (observed descriptions)"),
                        ("engines-offline-oracle.json", "oracle_pick (diagnostic)"),
                        ("engines-offline-verb-optional.json", "verb_optional"),
                        ("engines-offline-r16-descriptions.json", "complete_search (R16 descriptions)")):
        d = load(name)
        if not d:
            continue
        for slot, s in d["summary"].items():
            rows.append((label, slot, s["episodes"], s["finished"], s["orders"], s["declines"], s["correct"],
                         s["unjudged"], s["wrong_orders"], s["wrong_declines"], s["mean_steps"], s.get("mean_messages", ""),
                         "; ".join(f"{k} {v}" for k, v in (s.get("stop_events") or {}).items()), s["with_fallback"]))
    if rows:
        out += [table(["Run", "Engine", "Episodes", "Finished", "Orders", "Declines", "Correct", "Unjudged",
                       "Wrong orders", "Wrong declines", "Mean steps", "Mean messages", "Stop reported by the engine",
                       "With fallback"], rows), ""]
        guards = []
        for name, label in (("engines-offline.json", "default"), ("engines-offline-oracle.json", "oracle_pick")):
            d = load(name)
            if d and d["summary"].get("X0", {}).get("last_guard"):
                guards.append(f"{label}: " + "; ".join(f"\"{k}\" {v}" for k, v in
                                                     sorted(d["summary"]["X0"]["last_guard"].items(), key=lambda kv: -kv[1])))
        if guards:
            out += ["X0's last withheld action per episode (its own guard feedback): " + " | ".join(guards) + ".", ""]
    d = load("engines-offline-store-variants.json")
    if d:
        rows = []
        for variant, by in sorted(d["by_store_variant"].items()):
            for slot in ("X0", "X2"):
                s = by.get(slot)
                if s:
                    rows.append((variant, slot, s["finished"], s["correct"], s["unjudged"], s["wrong_orders"],
                                 s["wrong_declines"], s["mean_steps"]))
        out += ["Store variants (each variant on all 30 tasks):", "",
                table(["Store variant", "Engine", "Finished", "Correct", "Unjudged", "Wrong orders", "Wrong declines",
                       "Mean steps"], rows)]
    return "\n".join(out)


def race_table(v):
    r = v["race"]
    rows = []
    for race in r["races"]:
        cats = race.get("failure_categories") or {}
        n = race.get("downloaded") or 0
        rows.append((race["race_number"], ", ".join(race.get("catalog_epochs") or {}), race.get("tasks"), n,
                     race.get("passed"), cats.get("process_requirement_missed", 0), cats.get("request_not_met", 0),
                     cats.get("not_the_best_option", 0), cats.get("needs_not_found", 0), cats.get("did_not_finish", 0),
                     race.get("query_null"), race.get("multi_line_orders"), race.get("orders"),
                     f"{race.get('search_pages_price_sorted', 0)}/{race.get('search_pages', 0)}",
                     f"{race.get('confused_replies', 0)}/{race.get('replies', 0)}", race.get("distinct_tool_names"),
                     race.get("episodes_with_injected_notes", 0), ", ".join(f"{k}: {v}" for k, v in (race.get("families") or {}).items())))
    j = r["empirical_judge_leave_one_out"]
    out = [table(["Race", "Catalogue epoch", "Tasks seen", "Episodes", "Passed", "Process missed", "Request not met",
                  "Not best option", "Needs not found", "Did not finish", "Goal text null", "Multi-unit or multi-line orders",
                  "Orders", "Search pages price-sorted", "Confused replies", "Tool names",
                  "Episodes with notes injected in tool results", "Task families"], rows), "",
           f"Empirical race judge, leave one episode out within each race task: {j['covered']} of "
           f"{j['orders_and_declines']} race finishes had another episode with the same order on the same task; "
           f"{j['agree']} agree, {j['disagree']} disagree. Repeated identical non-message calls within a race task "
           f"returned the same observation {r['repeated_call_observations'].get('same', 0)} times and a different one "
           f"{r['repeated_call_observations'].get('differs', 0)} times. Race 42's search pages use a shape the counter does "
           "not parse (0/0)."]
    return "\n".join(out)


def regularity_table(v):
    g = v["regularities"]
    r = {race["race_number"]: race for race in v["race"]["races"]}
    r33 = r.get(33, {})
    rows = [
        ("Search results sorted by price ascending", f"{g['chains_price_sorted']}/{g['chains_with_2plus']} recorded chains",
         "Declared in qualifying: find_goods says \"cheapest first\" (echoed description). Not in race: race 33 pages "
         f"price-sorted {r33.get('search_pages_price_sorted', 0)}/{r33.get('search_pages', 0)}",
         "shuffled_order, relevance_order, accessories_first, drifting_repeats"),
        ("Four listings per page", "listings per recorded page: " + ", ".join(
            f"{k}: {v}" for k, v in sorted(g["page_sizes"].items(), key=lambda kv: -kv[1])),
         "Declared (\"4 results per call\"); race pages hold 8 "
         "(race 33) or 10 (race 47)", "page_size_3, page_size_8"),
        ("Continuation token `vuvepa<offset>`", f"{g['tokens_vuvepa_offset']}/{g['tokens']} tokens",
         "Only observed (description: \"pass returned cursor for more\"); race tokens differ (`galo8`, `rowFirst`)", "opaque_tokens"),
        ("Same query and token, same page", f"{g['pages_conflicting']} conflicting of {g['page_keys']} keys", "Only observed",
         "drifting_repeats"),
        ("A query returns one aisle; all query words must match name, aisle, brand or fact values",
         f"{g['complete_chains_one_aisle']}/{g['complete_nonempty_chains']} complete chains one aisle", "Only observed",
         "not varied as a set (the fallback is a different engine); order varied by the search variants"),
        ("`count_count` capped at 750", f"{g['count_cap_750']} pages at 750, max {g['max_count_count']}", "Only observed",
         "search variants report the servable list length"),
        ("Accessories and near-duplicates share the aisle; duplicates sit together in price order",
         f"{g['products_sharing_a_name']}/{g['products']} products share a name with another", "Only observed (store content)",
         "accessories_first"),
        ("Fact keys in two spellings (`input voltage` and `input_voltage`); multi-values as comma strings",
         f"{g['detailed_with_duplicate_key_spellings']}/{g['detailed']} detailed products with duplicate spellings; "
         f"{g['detailed_with_comma_values']} with comma values", "Only observed", "fact_spellings"),
        ("Shopper is never confused; persona no-preference replies; reveal wording fixed",
         f"{g['shopper_confused_replies']}/{g['shopper_replies']} confused replies in qualifying",
         f"Only observed; race 33 shoppers were confused in {r33.get('confused_replies', 0)}/{r33.get('replies', 0)} replies",
         "confused_shopper"),
        ("Shopper may reveal a need named anywhere in a multi-property question", "see shopper model rates", "Only observed",
         "one_at_a_time_shopper"),
        ("The judge accepts any listing of the requested aisle that meets the stated facts as the requested kind",
         f"{g.get('accepted_without_kind_word_in_name', 0)}/{g.get('accepted_single_listings', 0)} accepted listings lack the "
         "kind's word in their name; some are the kind under another name (\"Thums up Cold Drink\" as cola), others are "
         "not the kind (a charger-plate tray as a dining room set, a blouse as a cardigan; see Verdicts above)",
         "Only observed (judge behaviour; nothing in the goal or tools says the aisle defines the kind)",
         "not varied: the replica's judge is empirical and inherits it; a design must not rest on it"),
        ("Tool names, argument names, result keys and order fixed (`find_goods`, `put_quantity`, ...)", "all qualifying episodes",
         "Declared by the policy view; race 48 renamed them per world (`locate_listings`, `LookupItems{Words,PagenoNum}`, "
         "`SetToCart{ChosenListingId,AmountTotal}`, `ConcludeTask{KindType}`)", "renamed_contract (race-48 styles A and B)"),
        ("Listings and details are JSON objects with fixed keys", "all qualifying observations",
         "Only observed; race 48 serialised them as text ('sku_code: … | price: 68 | … | details: a=b; c=d')", "text_records"),
        ("Observations arrive unwrapped", "all qualifying observations",
         "Only observed; race 48 nested results under random keys (`pefe`, `tido`, `tebafu`, `kapu`)", "wrapped_observations"),
        ("Shopper answers a question that lists several properties", "qualifying replies",
         "Only observed; race-48 shoppers asked for one question at a time (\"Ask me singly, please, …\")",
         "pacing_shopper, one_at_a_time_shopper"),
        ("No price unit in the tools; budget in US cents in the goal", "observed descriptions", "Goal declares the budget unit; "
         "no tool declares a price unit", "not varied here: `r17_live_worlds` money variants"),
        ("No mid-episode changes: prices, stock and the shopper's needs stay fixed", "no extra keys in any qualifying "
         "observation", "Only observed; every race injects price moves, budget revisions and dropped requirements "
         "into tool results", "not varied: a change would alter the truth the empirical judge relies on"),
        ("Single item, quantity one; 3 messages; 38 steps", "all 30 goals", "Declared by the goal text", "not varied (declared)"),
    ]
    return table(["Regularity", "Evidence", "Declared or only observed", "Variant that breaks it"], rows)


def hidden_needs(manifest):
    needs = manifest["report"]["shopper"]["hidden_needs"]
    model = manifest["report"].get("shopper_model", {})
    parts = [f"`{task}`: " + "; ".join(f"{field} = {value}" for field, value in rows) for task, rows in sorted(needs.items())]
    rates = model.get("reveal_rate", {})
    return ("Hidden needs revealed in harvested dialogues (" + str(len(needs)) + " of 30 tasks): " + ", ".join(parts) +
            ". Observed reveal rates when a question touches the property: " +
            ", ".join(f"{k} {v}" for k, v in rates.items()) + " (`none`: no property word shared).")


def fmt(counts):
    return ", ".join(f"{k} {v}" for k, v in sorted(counts.items(), key=lambda kv: -kv[1])) if counts else "none"


def membership_tables(m):
    rows = []
    worlds = [m["qualifying"]] + m["races"] + ([m["practice"]] if m.get("practice") else [])
    for w in worlds:
        c, f = w.get("counts", {}), w.get("category_field", {})
        rejected = ", ".join(x["field"] for x in f.get("partitioning_fields", []) if x["field"] != f.get("chosen"))
        if w["world"].startswith("practice"):
            a = f"{c.get('lita_one_category', 0)}/{c.get('lita_sets', 0)} accepted sets and {c.get('reza_one_category', 0)}/" \
                f"{c.get('reza_sets', 0)} stated-requirement sets lie in one category ({c.get('lita_empty', 0)} empty: decline is correct)"
            b = f"{c.get('b_outside_named_like_category', 0)} (task, listing) pairs outside the category carry the requested " \
                f"kind's words; {c.get('b_outside_named_like_category_accepted', 0)} accepted"
            cc = f"accepted in-category listings without the kind's words {c.get('c_inside_accepted_unnamed', 0)} " \
                 f"(with: {c.get('c_inside_accepted_named', 0)}); in-category listings with the words but not accepted " \
                 f"{c.get('c_inside_not_accepted_named', 0)}"
            tasks = f"{w.get('tasks')} tasks"
        else:
            fails = {k[len('b_outside_failed_'):]: v for k, v in c.items() if k.startswith("b_outside_failed_") and v}
            inside_fail = {k[len('c_inside_failed_'):]: v for k, v in c.items() if k.startswith("c_inside_failed_") and v}
            tasks = (f"{c.get('tasks_with_accepted_order', 0)} with an accepted order ({c.get('tasks_with_2plus_accepted_orders', 0)} "
                     f"with 2+), {c.get('tasks_without_accepted_order', 0)} without")
            a = (f"{c.get('a_tasks_one_category', 0)} one category, {c.get('a_tasks_same_multi_category_set', 0)} the same "
                 f"multi-category set, {c.get('a_tasks_with_differing_category_sets', 0)} differing")
            b = (f"{c.get('b_orders_outside', 0)} orders with a line outside: {c.get('b_outside_passed', 0)} passed; failed: "
                 f"{fmt(fails)}; {c.get('b_outside_lines_named_like_the_kind', 0)} of those lines named like the kind")
            cc = (f"{c.get('c_orders_inside', 0)} orders inside: {c.get('c_inside_passed', 0)} passed; failed: {fmt(inside_fail)}; "
                  f"accepted lines without the kind's words {c.get('c_lines_passed_unnamed', 0)} (with: "
                  f"{c.get('c_lines_passed_named', 0)}); failed lines with them {c.get('c_lines_failed_named', 0)}")
        rows.append((w["world"], f"`{f.get('chosen')}`" + (f" (rejected: {rejected})" if rejected else ""), tasks, a, b, cc))
    out = [table(["World", "Category field found (other partitioning fields)", "Tasks", "(a) accepted orders",
                  "(b) outside the accepted categories", "(c) inside: do names decide?"], rows), ""]
    examples = []
    for w in worlds:
        for row in (w.get("b_examples_named_like_kind_but_outside") or [])[:4]:
            examples.append(f"{w['world']}, {row['task']}: \"{row['name']}\" in {row['category']} (accepted: "
                            f"{', '.join(map(str, row['accepted_categories']))}) {'passed' if row['passed'] else 'failed: ' + str(row['failure'])}")
        for row in (w.get("b_examples_named_like_category_but_outside") or [])[:2]:
            examples.append(f"{w['world']}, {row['task']}: \"{row['title']}\" in {row['category']} (accepted category "
                            f"{row['accepted_category']}) not accepted")
    if examples:
        out += ["Out-of-category listings whose names look like the kind:", ""] + [f"- {e}" for e in examples] + [""]
    counter = [f"{w['world']}: {json.dumps(w.get('counterexamples_a_or_b') or w.get('a_counterexamples'))}"
               for w in worlds if (w.get("counterexamples_a_or_b") or w.get("a_counterexamples"))]
    out += ["Counterexamples to (a) or (b): " + ("; ".join(counter) if counter else "none in any world.")]
    return "\n".join(out)


def contract_table(d):
    rows = []
    for key, v in d["by_variant"].items():
        variant, engine = key.split("|")
        rows.append((variant, "fork R4.6 (recorded responses)" if engine == "fork_replay" else "X0 v33 (scripted)",
                     v["episodes"], v["harness_errors"], v["engine_errors"], v["hung"], v["finished"], v["correct"],
                     fmt(v["categories"]), v["recording_ran_out"] if engine == "fork_replay" else "-", v["mean_steps"],
                     fmt(v["contract_styles"])))
    snap = d.get("snapshot_replay_matches_paid_run") or {}
    out = [table(["Variant", "Engine", "Episodes", "Harness errors", "Engine errors", "Hung", "Finished", "Correct",
                  "Categories", "Recording ran out", "Mean steps", "Contract style"], rows), "",
           f"On the snapshot the replay reproduces the paid run's verdict in {snap.get('same_category')} of "
           f"{snap.get('episodes')} episodes."]
    return "\n".join(out)


def replace_block(text, name, body):
    begin, end = f"<!-- BEGIN {name} -->", f"<!-- END {name} -->"
    block = f"{begin}\n{body}\n{end}"
    if begin in text:
        return re.sub(re.escape(begin) + r".*?" + re.escape(end), lambda m: block, text, flags=re.S)
    return text.replace(f"<!-- {name} -->", block)


def main():
    readme = HERE / "README.md"
    text = readme.read_text()
    v = load("validation.json")
    manifest = json.loads((HERE / "data/manifest.json").read_text())
    text = replace_block(text, "COUNTS", counts_table(manifest))
    text = replace_block(text, "HIDDEN", hidden_needs(manifest))
    if v:
        text = replace_block(text, "VALIDATION", validation_tables(v))
        text = replace_block(text, "RACETABLE", race_table(v))
        text = replace_block(text, "REGULARITIES", regularity_table(v))
    text = replace_block(text, "ENGINETABLE", engines_tables())
    dc = load("dry-check-contracts.json")
    if dc:
        text = replace_block(text, "CONTRACTCHECK", contract_table(dc))
    m = load("membership.json")
    if m:
        text = replace_block(text, "MEMBERSHIP", membership_tables(m))
    readme.write_text(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())

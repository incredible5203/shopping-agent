"""Recount E2 proxy outcomes and test whether the same accepted-line rule predicts observed outcomes.

Run from the repository root with the three harvest raw paths, oldest first.
The checkout labels for the v12 arm come from tracked review outputs.
"""
import ast
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
ENGINE = ROOT / Path("notes/review-fork2-v12-2026-12-12/evidence_KevinClaude/e2-veto")
sys.path.insert(0, str(ENGINE.resolve()))
import engine51 as engine


def episodes(raw):
    with (raw / "race-selection.json").open() as stream:
        selected = json.load(stream)["agents"]
    for agent in selected:
        path = raw / "race" / agent["race_id"] / agent["agent_version_id"] / "problems.json.gz"
        with gzip.open(path) as stream:
            doc = json.load(stream)["body"]
        for index, group in enumerate(doc.get("generated_results") or doc.get("validator_results")):
            for item in group["items"]["items"]:
                eid = item["episode_result_id"]
                with gzip.open(raw / "feedback" / eid[:2] / (eid + ".json.gz")) as stream:
                    body = json.load(stream)["body"]
                yield agent["agent_name"], index, body


def summarize(race, raw):
    passed_carts = defaultdict(set)
    passed_ids = defaultdict(set)
    passing_agents = defaultdict(set)
    accepted_by = defaultdict(set)
    observed_passes = []
    failed = []
    decline_pass = set()
    recovered = Counter()
    for agent, run, body in episodes(raw):
        task = body["task_id"]
        if body["termination_code"] != "placed_order":
            if body["passed"]:
                decline_pass.add(task)
            continue
        recovered["placed"] += 1
        calls = engine.calls_of(body)
        i = engine.final_buy(calls)
        if i is None:
            continue
        cart = engine.cart_at(calls, i)
        if not cart:
            continue
        recovered["rebuilt"] += 1
        line_set = frozenset(cart.items())
        if body["passed"]:
            passed_carts[task].add(line_set)
            passed_ids[task].update(cart)
            passing_agents[task].add(agent)
            for sku in cart:
                accepted_by[task, sku].add(agent)
            observed_passes.append((agent, task, cart))
        else:
            failed.append((task, line_set, body.get("failure_category")))
    print("race", race, dict(recovered))
    comparable = [(a, t, cart) for a, t, cart in observed_passes if len(passing_agents[t]) > 1]
    unseen = [(a, t, cart) for a, t, cart in comparable if any(len(accepted_by[t, sku]) == 1 for sku in cart)]
    print("known passes with a passing peer", len(comparable), "outside other agents' accepted union",
          len(unseen), "on tasks", len({t for a, t, cart in unseen}))
    line_hits = [(task, cart, category) for task, cart, category in failed
                 if all(i in passed_ids[task] for i, qty in cart)]
    exact = [category for task, cart, category in line_hits if cart in passed_carts[task]]
    print("observed failed orders", len(failed), "all IDs accepted", len(line_hits),
          "exact passed quantities and basket", len(exact), dict(Counter(exact)))
    rows = (ENGINE / f"field_own{race}.out").read_text().splitlines()
    clauses = {}
    for line in (ENGINE / "clauses_all.out").read_text().splitlines():
        if "t-" not in line:
            continue
        prefix, _, data = line.strip().partition(") ")
        key = ast.literal_eval(prefix + ")")
        (clause, need), reason = ast.literal_eval(data)
        clauses[key] = (("missing" if "KEY-ABSENT" in clause else "own"), reason)
    passing_clauses = Counter()
    for row in rows:
        if not row.strip().startswith("PASS "):
            continue
        task, agent, run, left, lines = ast.literal_eval(row.split(" | ")[2])
        kinds = set()
        for i, reason, _ in lines:
            clause, expected = clauses[(race, task, i)]
            assert expected == reason
            kinds.add(clause)
        passing_clauses[tuple(sorted(kinds))] += 1
    print("passing orders per clause set", dict(passing_clauses))
    for scenario in (0, 1):
        losses = Counter()
        agents = Counter()
        counts = Counter()
        for row in rows:
            if not row.strip().startswith(("FAIL ", "PASS ")):
                continue
            result, spacious, details = row.strip().split(" | ")
            decision = [result[5:], spacious][scenario]
            task, agent, run, left, lines = ast.literal_eval(details)
            declined = "declined" in decision
            if result.startswith("PASS"):
                if declined or "not all accepted" in decision:
                    losses[task] += 1
                    counts["decline" if declined else "replacement outside accepted union"] += 1
                    agents[agent] += 1
            elif declined and task in decline_pass:
                counts["decline rescue"] += 1
            elif decision.endswith("-> all accepted"):
                counts["replacement rescue"] += 1
        print("20 steps" if scenario else "inferred", dict(counts),
              "losses per task", sorted(losses.values(), reverse=True),
              "train", agents["train"], "sasu", agents["sasu_v8"])


if __name__ == "__main__":
    for race, raw in enumerate(sys.argv[1:], 49):
        summarize(race, Path(raw))

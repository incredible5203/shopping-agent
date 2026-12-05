"""Independent compiler/count/budget controls on exact current artifacts.

No live tools or inference: the published offline proxy is installed before
either actual run_episode entrypoint. Archived winner source is never loaded.
"""
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
PRIVATE = HERE.parents[2]
PROBES = PRIVATE / "notes/review-evidence/wesley-probes/round15-5ae4be8/single"
sys.path.insert(0, str(PROBES))
import base7 as B
import e2e_src as E

def visible(result):
    return {key: value for key, value in result.items() if not key.startswith("_")}

def semantic_view(agent, query, budget=100, unit="credits", items=None):
    if hasattr(agent, "VerificationFSM"):
        obj = agent.VerificationFSM.__new__(agent.VerificationFSM)
        obj.rules, obj.items = {"budget": budget, "money_unit": unit}, items or {}
        return {"foreign_operand": obj.uncovered_financial_unit(query),
                "relations": obj.money_operators(query),
                "unresolved": obj.unresolved_money_comparison(query)}
    obj = agent.PrecisionProofs.__new__(agent.PrecisionProofs)
    obj.contract, obj.items = {"rules": {"budget": budget, "money_unit": unit}}, items or {}
    return {"foreign_operand": obj.foreign_financial_operand(query),
            "relations": obj.monetary_comparisons(query),
            "unresolved": obj.unproved_money_relation(query)}

artifacts = []
for key, agent in B.AGENTS.items():
    source = B.PATHS[key]
    content = source.read_bytes()
    artifacts.append({"key": key, "path": str(source.relative_to(PRIVATE)),
                      "bytes": len(content), "sha256": hashlib.sha256(content).hexdigest(),
                      "implementation": agent.IMPLEMENTATION_ID})

results = []
counts = [
    ("message_total_prefix", "Buy one red widget under 100 credits. Total of 3 messages from your side, no more.", 1, 100, 3),
    ("message_total_postfix", "Buy one red widget under 100 credits. 3 messages in total from your side, no more.", 1, 100, 3),
    ("message_at_most", "Buy one red widget under 100 credits. You may send me at most 3 messages.", 1, 100, 3),
    ("item_total_prefix", "Buy a total of 2 red widgets under 200 credits.", 2, 200, None),
    ("item_plain_count", "Buy 2 red widgets under 200 credits.", 2, 200, None),
    ("foreign_budget_negative", "Buy one red widget under 100 credits. My budget is below 80 tokens.", 1, 100, None),
]
for label, query, quantity, budget, limit in counts:
    for key, agent in B.AGENTS.items():
        world = B.World([B.product("w1", "Red widget", 85, color="red", stock=5)], query)
        contract = B.contract(world, budget=budget, questions_limit=limit)
        contract["items"][0]["quantity"] = quantity
        result = B.run(agent, world, contract)
        results.append({"label": label, "agent": key, "query": query,
                        "semantic": semantic_view(agent, query, budget),
                        "result": visible(result), "events": result["_events"],
                        "actions": world.calls})

original_message = "Total of 3 messages from your side, no more."
control_message = "3 messages in total from your side, no more."
original_budget = "I can spend 1500 US cents, and not a cent over that."
control_budget = "My budget is at most 1500 US cents."
for label, replacements in [
    ("suite_original", []),
    ("suite_message_only_reworded", [(original_message, control_message)]),
    ("suite_budget_only_reworded", [(original_budget, control_budget)]),
    ("suite_both_reworded", [(original_message, control_message), (original_budget, control_budget)]),
]:
    query = E.BASE
    contract = E.compiled(query, cheapest=False)
    for old, new in replacements:
        query = query.replace(old, new)
        for clause in contract.get("clauses", []):
            clause["quote"] = clause["quote"].replace(old, new)
    for clause in contract.get("clauses", []):
        start = query.index(clause["quote"])
        clause["span"] = [start, start + len(clause["quote"])]
    for key, agent in B.AGENTS.items():
        world = B.World(E.catalog(), query, max_steps=38,
                        shopper=E.make_shopper("wifi_standard", "Wi-Fi 6"))
        result = B.run(agent, world, copy.deepcopy(contract), observe_hook=E.observe,
                       relation_hook=E.relation, reply_hook=E.make_reply("wifi_standard", "Wi-Fi 6"))
        results.append({"label": label, "agent": key, "query": query,
                        "semantic": semantic_view(agent, query, 1500, "US cents"),
                        "result": visible(result), "events": result["_events"],
                        "actions": world.calls})

archive = PRIVATE / "winners/raw/suite-160-problems.json"
data = json.loads(archive.read_text())
inventory = []
for row in data["problems"]:
    query = row["metadata"]["goal_text"]
    match = re.search(r"(?:I can spend|I've got)\s+(\d+)\s+US cents", query)
    amount = int(match.group(1)) if match else None
    item = {"problem_id": row["problem_id"], "message_sentence_exact": original_message in query,
            "budget": amount, "budget_clause": re.search(r"[^.!?]*(?:I can spend|I've got)[^.!?]*", query).group().strip()}
    for key, agent in B.AGENTS.items():
        item[key] = semantic_view(agent, query, amount, "US cents")
        item[key+"_reworded_message"] = semantic_view(agent, query.replace(original_message, control_message), amount, "US cents")
    inventory.append(item)

record = {"reviewed_commit": "68e8b5df79bb6b1613fbd349a50e6bb058d1e877", "artifacts": artifacts,
          "entrypoint_cases": results,
          "archive": {"path": str(archive.relative_to(PRIVATE)), "sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
                      "problem_count": len(inventory), "rows": inventory}}
(HERE / "independent-results.json").write_text(json.dumps(record, indent=2, default=str) + "\n")
for row in results:
    print(row["label"], row["agent"], row["result"]["outcome"], "steps", row["result"]["steps"],
          "messages", row["result"]["questions"], "foreign", row["semantic"]["foreign_operand"],
          "unresolved", row["semantic"]["unresolved"])
print("archive problems", len(inventory), "exact message sentences", sum(row["message_sentence_exact"] for row in inventory))
for key in B.AGENTS:
    print(key, "original foreign", sum(row[key]["foreign_operand"] for row in inventory),
          "original unresolved", sum(row[key]["unresolved"] for row in inventory),
          "reworded foreign", sum(row[key+"_reworded_message"]["foreign_operand"] for row in inventory),
          "reworded unresolved", sum(row[key+"_reworded_message"]["unresolved"] for row in inventory))

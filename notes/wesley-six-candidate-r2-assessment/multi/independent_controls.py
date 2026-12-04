"""Offline boundary controls for the second six-candidate multi review.

Uses the inspected, committed round-seven harness unchanged. It imports only
current sources/artifacts and public proxy types; all inference/tool calls are
scripted. Prints JSON to stdout; the caller chooses a new evidence destination.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(os.environ.get("ORO_PRIVATE_ROOT", Path(__file__).resolve().parents[3]))
PROBES = ROOT / "notes/review-evidence/wesley-probes/round7-5447b8e/multi"
sys.path.insert(0, str(PROBES))
import h7 as h
import q07_pareto as p7


def record(label, agent, world, contract, **kwargs):
    result = h.run(agent, world, contract, fake_clock=True, watchdog=10, **kwargs)
    return {
        "case": label, "agent": str(Path(agent).relative_to(ROOT)),
        "finished": world.finished, "purchases": world.purchases,
        "steps": len(world.calls), "messages": world.messages,
        "replies": world.replies, "stops": h.stops(result),
        "escaped": result.error, "hung": result.hung,
    }


def basic_contract():
    return h.contract(items=[h.item("1", "widget")],
        budget={"value": 100, "unit": "credits", "quote": "100 credits"},
        duties=[h.approval_duty("Ask for my approval before buying")])


def main():
    rows = []
    files = [ROOT / path for path in (
        "implementations/multi_optimizer/agent.py",
        "implementations/multi_optimizer/alternate.py",
        "miners/02_multi_optimizer/agent.py",
        "miners/02_multi_optimizer/agent_v1.py")]
    before = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    query = "Buy one widget within 100 credits. Ask for my approval before buying."
    bad_quote = {"reply": {"answer": "yes", "quote": "Absolutely, buy it."}, "revisions": [], "unresolved": []}
    for agent in files:
        for actual in ("Yes.", "No.", "Yes, that is acceptable."):
            world = h.World([h.product("a", "Widget A", 30)], query,
                            shopper=lambda text, w, actual=actual: actual)
            rows.append(record("decoded_wrong_quote_actual_" + actual, agent, world,
                               basic_contract(), interpret=lambda q, k, r: bad_quote))
        for bad in ({}, {"reply": {"answer": "yes", "quote": None}, "revisions": [], "unresolved": []}):
            for actual in ("Yes.", "No."):
                world = h.World([h.product("a", "Widget A", 30)], query,
                                shopper=lambda text, w, actual=actual: actual)
                rows.append(record("decoded_" + repr(bad) + "_actual_" + actual, agent, world,
                    basic_contract(), interpret=lambda q, k, r, bad=bad: bad))
        # A malformed model membership row is not itself membership evidence.
        # The next actual exact membership question may independently settle it.
        for truth in (True, False):
            def shopper(text, world, truth=truth):
                return "Yes." if text.casefold().startswith("may i buy") or truth else "No."
            def malformed(context, world):
                result = h.relate_title(context, world)
                for meaning in result["meanings"]:
                    meaning["member"] = "true"
                return result
            world = h.World([h.product("a", "Widget A", 30)], query, shopper=shopper)
            rows.append(record("malformed_membership_fresh_answer_" + str(truth), agent,
                               world, basic_contract(), relate=malformed))
        for declared in (False, True):
            for sibling, value in (("turn", 7), ("condition", "Only if it arrives this week.")):
                tools = h.plain_tools()
                description = "Send a short message to the shopper. Returns reply as shopper text and turn as transport-only metadata."
                tools[2]["function"]["description"] = description
                world = h.World([h.product("a", "Widget A", 30)], query, tools=tools)
                def hook(w, name, args, sibling=sibling, value=value):
                    if name == "message":
                        w.messages.append(args["content"])
                        response = {"reply": "Yes.", sibling: value}
                        w.replies.append(response)
                        return response
                    return None
                world.on_call = hook
                compiled = basic_contract()
                if declared:
                    next(a for a in compiled["actions"] if a["role"] == "message")["reply_contract"] = {
                        "quote": description, "path": ["reply"], "metadata": [["turn"]]}
                rows.append(record("compound_" + sibling + "_declared_" + str(declared), agent,
                                   world, compiled))
        for mode, strict in (("under", None), ("under", True), ("at most", None)):
            world = h.World([h.product("a", "Widget A", 50)],
                f"Buy one widget {mode} 50 credits. Ask for my approval before buying.")
            compiled = basic_contract()
            compiled["budget"] = {"value": 50, "unit": "credits", "quote": f"{mode} 50 credits"}
            if strict is not None:
                compiled["budget"]["strict"] = strict
            rows.append(record(f"initial_bound_{mode}_strict_{strict}", agent, world, compiled))
        for correct in (False, True):
            world = h.World([h.product("a", "Widget A", 30)], query)
            compiled = basic_contract()
            if not correct:
                compiled["duties"][0]["quote"] = "ask for my approval before buying"
            rows.append(record("duty_exact_source_quote_" + str(correct), agent, world, compiled))
        hidden = "It must be sugar-free."
        products = [h.product("a", "Widget A", 30, brand="A", caffeine="regular", flavor="plain", sugar="regular"),
                    h.product("b", "Widget B", 40, brand="B", caffeine="free", flavor="cherry", sugar="sugar-free")]
        def hidden_shopper(text, world):
            if text.casefold().startswith("may i buy"):
                return "Yes."
            return hidden if "sugar" in text.casefold() else "No preference."
        world = h.World(products, query + " Total of 3 messages from your side, no more.", shopper=hidden_shopper)
        compiled = basic_contract()
        compiled["question_limit"] = {"value": 3, "quote": "Total of 3 messages from your side, no more"}
        rows.append(record("bounded_unasked_hidden_sugar", agent, world, compiled,
            interpret=h.interpreter({hidden: ("unknown", [])}, preference={hidden: {
                "status": "answered", "op": "eq", "value": "sugar-free", "unit": "", "hard": True, "quote": hidden}})))
        # Remove Q07's approximate price wording / mismatched extracted numeric
        # value. The partial-vector decision is unchanged under an exact budget.
        for key in ("b +m5 missing Hz, worse size+price than all", "c +m6 missing Hz, could dominate m3"):
            products, acceptable = p7.WORLDS[key]
            request = "Buy one monitor within 20000 credits; " + p7.PARETO["quote"] + "."
            world = h.World(products, request, exhaustive=True)
            compiled = h.contract(items=[h.item("1", "monitor")],
                budget={"value": 20000, "unit": "credits", "quote": "20000 credits"},
                objective=p7.PARETO, exhaustive=True, searches=[("1", "monitor")])
            row = record("grounded_partial_pareto_" + key, agent, world, compiled)
            row["mathematically_acceptable_ids"] = sorted(acceptable)
            rows.append(row)
    after = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    assert before == after
    assert not any(row["hung"] or row["escaped"] for row in rows)
    print(json.dumps({"targets_sha256": before, "unchanged": True, "cases": rows}, indent=2))


if __name__ == "__main__":
    main()

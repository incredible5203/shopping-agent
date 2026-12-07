"""Validate tests/r16_live_worlds.py against the unchanged HEAD v19/v17 engines.

Offline only: scripted responders, no network, no paid inference. Writes one
exclusive JSON report (argument 1, inside this directory). The responders are
simple honest models adapted from existing family test proxies (R15 SINGLE
Store/Model, MULTI h7.Proxy, MIXED run_tf6/TraceProxy) to the released tool
surface; family acceptance will supply their own, stronger responders.
"""
from __future__ import annotations

from collections import Counter
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tests"))
import r16_live_worlds as L  # noqa: E402


def kind_quote(spec):
    """Verbatim goal span for the kind (the harness asserts it exists for all 30 goals)."""
    return spec.kind_quote


def observed(world):
    """What an honest model knows: listings and details it has actually seen."""
    rows, details, tokens = {}, {}, []
    for call, observation in zip(world.calls, world.observations):
        if not isinstance(observation, dict):
            continue
        if call["name"] == "find_goods":
            for row in observation.get("listings_set", []):
                rows[row["id"]] = row
            tokens.append(observation.get("further"))
        if call["name"] == "detail_product" and "id" in observation:
            details[observation["id"]] = observation
    return rows, details, tokens


def honest_pick(world):
    spec = world.spec
    rows, details, tokens = observed(world)
    fits = []
    for identifier, record in details.items():
        facts = record.get("facts", {})
        if record.get("aisle_name") != spec.aisle or not record.get("stock_ok") or record.get("price", 10**9) > spec.budget:
            continue
        if all(L.satisfies(row, facts.get(row["field"])) for row in spec.constraints):
            fits.append(record)
    return min(fits, key=lambda record: record["price"]) if fits else None


# ---------------------------------------------------------------- SINGLE ----
def single_responder(world, *, paths="honest"):
    spec = world.spec if hasattr(world, "spec") else L.GoalSpec.load(world.task_id)
    names = {tool["function"]["name"] for tool in world.tools}

    def contract():
        descriptors = [{"name": "find_goods", "role": "search", "args": {}, "paths": {"query": ["free_search_for"]}},
                       {"name": "detail_product", "role": "detail", "args": {}, "paths": {"id": ["chosen_item_id"]}},
                       {"name": "contact_customer", "role": "message", "args": {}, "paths": {"message": ["note_text"]}},
                       {"name": "trolley_contents", "role": "cart_view", "args": {}, "paths": {}}]
        if "buy_listing" in names:
            descriptors.append({"name": "buy_listing", "role": "buy", "args": {}, "paths": {"id": ["chosen_item_id"], "quantity": ["how_many"]}})
            descriptors.append({"name": "report_no_match", "role": "decline", "args": {"reason_text": "Nothing on the shelf meets every requirement."}, "paths": {}})
        elif "put_in_trolley" in names:
            descriptors += [{"name": "put_in_trolley", "role": "cart_add", "args": {}, "paths": {"id": ["chosen_item_id"], "quantity": ["how_many"]}},
                            {"name": "settle_trolley", "role": "buy", "args": {}, "paths": {}},
                            {"name": "walk_away", "role": "decline", "args": {"reason_note": "Nothing on the shelf meets every requirement."}, "paths": {}}]
        descriptors = [row for row in descriptors if row["name"] in names]
        objective = {"mode": "none", "scope": "item", "criteria": [], "global": False, "quote": ""}
        if spec.cheapest:
            objective = {"mode": "lexicographic", "scope": "item", "criteria": [{"field": "@price", "direction": "min"}],
                         "global": True, "quote": L.COMMON_RULES["cheapest_quote"]}
        return {"complete": True, "coverage_complete": True,
                "items": [{"id": "1", "kind": spec.kind, "quote": kind_quote(spec), "generic": False, "qualifiers": {}, "quantity": 1,
                           "constraints": [{**{key: value for key, value in row.items() if key != "id"}, "id": row["id"], "hard": True,
                                            "exact": True} for row in spec.constraints]}],
                "rules": {"budget": spec.budget, "budget_strict": False, "money_unit": "US cents", "same_seller": False,
                          "questions_limit": 3, "requires_quote": False},
                "objective": objective, "tools": descriptors,
                "searches": [{"item": "1", "tool": "find_goods", "args": {"free_search_for": kind_quote(spec)}}],
                "procedures": [], "fallbacks": [], "clarifications": []}

    def observe(ctx):
        o = ctx.get("observation")
        if not isinstance(o, dict) or paths == "omitted":
            return {"records": [], "events": []}
        out = {"records": [], "events": []}
        unit = {"currency_path": ["price_unit"]} if "price_unit" in json.dumps(o) else {}
        if isinstance(o.get("listings_set"), list):
            out["records"] = [{"path": ["listings_set", i], "id_path": ["id"], "title_path": ["name"], "category_path": ["aisle_name"],
                               "price_path": ["price"], "stock_path": ["stock_ok"], **unit} for i, _ in enumerate(o["listings_set"])]
        elif "facts" in o and "id" in o:
            out["records"] = [{"path": [], "id_path": ["id"], "title_path": ["name"], "category_path": ["aisle_name"],
                               "attributes_path": ["facts"], "price_path": ["price"], "stock_path": ["stock_ok"], **unit}]
        if isinstance(o.get("lines_lines"), list):
            out["cost"] = {"lines_path": ["lines_lines"], "id_path": ["id"], "quantity_path": ["how_many"], "total_path": ["grand_total_cost"]}
        return out

    def relation(ctx):
        listing = ctx["listing"]
        raw = listing["raw"]
        facts = raw.get("facts", {})
        out = []
        for item in ctx["items"]:
            values = []
            for row in item.get("constraints", []):
                actual = facts.get(row["field"])
                if actual is None:
                    continue
                same = L.satisfies({**row, "op": "eq"} if row["op"] != "one_of" else row, actual) if row["op"] in {"eq", "one_of"} else str(actual).casefold() == str(row["value"]).casefold()
                values.append({"condition": row["id"], "actual": actual, "expected": row["value"],
                               "relation": "equal" if same else "different", "path": ["facts", row["field"]], "quote": str(actual)})
            out.append({"item": item["id"], "id": listing["id"], "sku": listing.get("sku", ""),
                        "member": raw.get("aisle_name") == spec.aisle, "preserved_qualifiers": True, "contradictions": [],
                        "evidence": [{"path": ["aisle_name"], "quote": raw.get("aisle_name", "")}], "values": values})
        return {"relations": out}

    def reply(ctx):
        q, text = ctx.get("question", {}), str(ctx.get("reply"))
        approve = text.casefold().startswith("yes")
        nopref = text in L.RELEASED_NO_PREFERENCE
        return {"answers": [] if nopref else [{"id": q.get("id", "approval"), "answer": approve, "quote": text}],
                "changes": [], "conditions": [], "no_preference": nopref,
                "source_clauses": [{"quote": text, "kind": "no_preference" if nopref else "answer", "targets": [] if nopref else [q.get("id", "approval")]}]}

    def respond(payload, proxy):
        system = str(payload["messages"][0].get("content", ""))
        task = re.match(r"\s*(single\.[a-z_]+)", system)
        task = task.group(1) if task else None
        try:
            ctx = json.loads(payload["messages"][-1]["content"])
        except (ValueError, TypeError):
            ctx = {}
        if task == "single.request" or task is None and "query" in ctx and "tools" in ctx:
            return contract()
        if task == "single.search":
            return {"searches": [{"item": "1", "tool": "find_goods", "args": {"free_search_for": kind_quote(spec)}}]}
        if task == "single.observe" or "observation" in ctx and "tool" in ctx:
            return observe(ctx)
        if task == "single.relation" or "listing" in ctx:
            return relation(ctx)
        if task == "single.reply" or "question" in ctx and "reply" in ctx:
            return reply(ctx)
        return {}
    return respond


# ----------------------------------------------------------------- MULTI ----
def multi_responder(world):
    spec = world.spec if hasattr(world, "spec") else L.GoalSpec.load(world.task_id)
    names = {tool["function"]["name"] for tool in world.tools}
    search_desc = next(tool["function"]["description"] for tool in world.tools if tool["function"]["name"] == "find_goods")

    unit = {"unit": ["price_unit"]} if getattr(world, "unit", None) == "observation" else {}

    def contract():
        actions = [{"role": "search", "tool": "find_goods", "args": {"free_search_for": kind_quote(spec)}, "item": "1",
                    "records": {"rows": ["listings_set"], "id": ["id"], "title": ["name"], "price": ["price"], "stock": ["stock_ok"], **unit}},
                   {"role": "detail", "tool": "detail_product", "args": {}, "slots": {"id": ["chosen_item_id"]},
                    "records": {"rows": [], "id": ["id"], "title": ["name"], "category": ["aisle_name"], "attributes": ["facts"],
                                "price": ["price"], "stock": ["stock_ok"], **unit}},
                   {"role": "message", "tool": "contact_customer", "args": {}, "slots": {"message": ["note_text"]}}]
        if "buy_listing" in names:
            actions += [{"role": "purchase", "tool": "buy_listing", "args": {}, "slots": {"id": ["chosen_item_id"], "quantity": ["how_many"]}},
                        {"role": "decline", "tool": "report_no_match", "args": {"reason_text": "Nothing on the shelf meets every requirement."}, "slots": {}}]
        else:
            actions += [{"role": "cart_add", "tool": "put_in_trolley", "args": {}, "slots": {"id": ["chosen_item_id"], "quantity": ["how_many"]}},
                        {"role": "cart_view", "tool": "trolley_contents", "args": {}, "slots": {}},
                        {"role": "purchase", "tool": "settle_trolley", "args": {}, "slots": {}},
                        {"role": "decline", "tool": "walk_away", "args": {"reason_note": "Nothing on the shelf meets every requirement."}, "slots": {}}]
        if "complete" in search_desc.casefold() or "every listing" in search_desc:
            actions[0]["scope"] = {"description_quote": search_desc, "total": ["count_count"]}
        objective = {"mode": "none", "scope": "item", "criteria": []}
        if spec.cheapest:
            objective = {"mode": "lexicographic", "scope": "item", "criteria": [{"field": "@price", "direction": "min"}],
                         "quote": L.COMMON_RULES["cheapest_quote"]}
        return {"complete": True, "unresolved": [], "requires_quote": False, "requires_cart": "put_in_trolley" in names,
                "items": [{"key": "1", "kind": spec.kind, "quote": kind_quote(spec), "quantity": 1, "generic": False}],
                "predicates": [{"key": row["id"], "item": "1", "field": row["field"], "op": row["op"], "value": row["value"],
                                "unit": row["unit"], "hard": True, "quote": row["quote"]} for row in spec.constraints],
                "objective": objective, "budget": {"value": spec.budget, "unit": "US cents", "quote": f"{spec.budget} US cents"},
                "same_seller": None, "question_limit": {"value": 3, "quote": L.COMMON_RULES["message_quote"]},
                "duties": [], "clarifications": [], "actions": actions}

    def relate(ctx):
        o = ctx.get("observation", {})
        if not isinstance(o, dict) or "id" not in o:
            return {"meanings": [], "values": [], "bindings": []}
        source = str(ctx.get("source", ""))
        meanings = [{"item": str(key), "id": o["id"], "sku": "", "member": o.get("aisle_name") == spec.aisle, "source": source,
                     "quote": o.get("aisle_name", "")} for key in ctx.get("items", {})]
        values = []
        for key, row in ctx.get("predicates", {}).items():
            actual = o.get("facts", {}).get(row.get("field"))
            if isinstance(actual, str):
                values.append({"item": row.get("item", "1"), "id": o["id"], "sku": "", "field": row["field"], "actual": actual,
                               "expected": row["value"], "relation": "equal" if L.satisfies({**row, "op": "eq"} if row.get("op") != "one_of" else row, actual) else "different",
                               "source": source, "quote": actual})
        return {"meanings": meanings, "values": values, "bindings": []}

    def interpret(ctx):
        reply = ctx.get("reply")
        text = reply if isinstance(reply, str) else json.dumps(reply)
        answer = "yes" if text.casefold().startswith("yes") else "unknown"
        out = {"reply": {"answer": answer, "quote": text}, "revisions": [], "unresolved": []}
        if ctx.get("kind") == "preference":
            out["clarification"] = {"status": "no_preference", "quote": text}
        return out

    def respond(payload, proxy):
        system = payload["messages"][0]["content"]
        ctx = json.loads(payload["messages"][-1]["content"])
        if system.startswith("Extract a shopping constraint-table"):
            return contract()
        if system.startswith("Interpret an actually opened listing"):
            return relate(ctx)
        return interpret(ctx)
    return respond


# ----------------------------------------------------------------- MIXED ----
def next_honest_action(world):
    """Honest observed-state policy: search pages, open listings, then finish."""
    spec = world.spec
    rows, details, tokens = observed(world)
    if not world.calls:
        return "find_goods", {"free_search_for": kind_quote(spec)}
    used = {call["args"].get("token_token") for call in world.calls if call["name"] == "find_goods"}
    if tokens and tokens[-1] and tokens[-1] not in used:
        return "find_goods", {"free_search_for": kind_quote(spec), "token_token": tokens[-1]}
    for identifier in rows:
        if identifier not in details:
            return "detail_product", {"chosen_item_id": identifier}
    pick = honest_pick(world)
    if pick is None:
        return "report_no_match", {"reason_text": "Nothing on the shelf meets every requirement."}
    return "buy_listing", {"chosen_item_id": pick["id"], "how_many": 1}


def x0_responder(world):
    spec = world.spec

    def compile_payload():
        return {"item_intents": [{"item": "1", "kind": spec.kind, "generic": False, "source_id": "query", "quote": kind_quote(spec)}],
                "requirements_complete": True,
                "requirements": [{"id": row["id"], "item": "1", "field": row["field"], "op": row["op"], "value": row["value"],
                                  "unit": row["unit"], "hard": True, "quote": row["quote"], "source_id": "query"} for row in spec.constraints],
                "expected_quantities": {"1": 1}, "budget": spec.budget, "money_unit": "US cents", "same_seller": False,
                "criteria": [{"field": "@price", "direction": "min"}] if spec.cheapest else [], "pareto": False, "questions_limit": 3,
                "procedures": [], "work": [], "candidate_items": {},
                "record_bindings": {"price_path": ["price"], "stock_path": ["stock_ok"],
                                    **({"currency_path": ["price_unit"]} if getattr(world, "unit", None) == "observation" else {})},
                "roles": [{"tool": "find_goods", "role": "search", "item": "1", "rows_path": ["listings_set"]},
                          {"tool": "detail_product", "role": "detail", "id_path": ["id"]},
                          {"tool": "contact_customer", "role": "message"},
                          {"tool": "buy_listing", "role": "buy", "id_path": ["chosen_item_id"], "quantity_path": ["how_many"]},
                          {"tool": "report_no_match", "role": "decline"}]}

    def respond(payload, proxy):
        if payload.get("tools"):
            name, args = next_honest_action(world)
            return L.ToolCalls([L.tool_call(name, args)])
        return compile_payload()
    return respond


def x1_responder(world):
    spec = world.spec
    desc = {tool["function"]["name"]: tool["function"]["description"] for tool in world.tools}

    def goals():
        tests = {"stock": {"item": "1", "field": "@stock", "op": "eq", "value": True, "hard": True, "quote": "on the shelf"}}
        for row in spec.constraints:
            tests[row["id"]] = {"item": "1", "field": row["field"], "op": row["op"], "value": row["value"], "hard": True, "quote": row["quote"]}
        objective = {"kind": "min", "field": "@price", "quote": L.COMMON_RULES["cheapest_quote"]} if spec.cheapest else {"kind": "none"}
        return {"complete": True, "items": {"1": {"kind": spec.kind, "generic": False, "quantity": 1, "quote": kind_quote(spec)}},
                "tests": tests, "fallbacks": [], "budget": spec.budget, "currency": "US cents", "budget_quote": f"{spec.budget} US cents",
                "objective": objective, "duties": [], "requires_cart": False}

    currency = {"currency": ["price_unit"]} if getattr(world, "unit", None) == "observation" else {}

    def interfaces():
        return [{"tool": "find_goods", "effect": "discover", "quote": desc["find_goods"], "item": "1",
                 "read": {"rows": ["listings_set"], "id": ["id"], "title": ["name"], "price": ["price"], "stock": ["stock_ok"], **currency}},
                {"tool": "detail_product", "effect": "inspect", "quote": desc["detail_product"],
                 "read": {"rows": [], "id": ["id"], "title": ["name"], "attributes": ["facts"], "price": ["price"], "stock": ["stock_ok"], **currency}},
                {"tool": "contact_customer", "effect": "ask", "quote": desc["contact_customer"], "slots": {"message": ["note_text"]}},
                {"tool": "buy_listing", "effect": "purchase", "quote": desc["buy_listing"], "slots": {"id": ["chosen_item_id"], "quantity": ["how_many"]}},
                {"tool": "report_no_match", "effect": "decline", "quote": desc["report_no_match"], "slots": {}}]

    def respond(payload, proxy):
        try:
            snapshot = json.loads(payload["messages"][-1]["content"])
        except (ValueError, TypeError):
            snapshot = {}
        name, args = next_honest_action(world)
        action = {"tool": name, "args": args}
        if name == "buy_listing":
            action["lines"] = [{"id": args["chosen_item_id"], "sku": "", "quantity": 1, "item": "1"}]
        result = {"next": action}
        if isinstance(snapshot, dict) and snapshot.get("goals") is None:
            result.update(goals=goals(), interfaces=interfaces())
        return result
    return respond


RESPONDERS = {"S0": single_responder, "S1": single_responder, "M0": multi_responder, "M1": multi_responder,
              "X0": x0_responder, "X1": x1_responder}


def stops(events):
    return [event.get("reason") or event.get("outcome") or event.get("stage")
            for event in events if event.get("event") in {"blocked", "episode", "stop", "finish", "question_blocked"}][-3:]


def summary(run):
    world = run.world
    return {"verdict": run.verdict.as_dict(), "steps": len(world.calls), "tools": [call["name"] for call in world.calls][:20],
            "inference_calls": len(run.proxy.requests), "error": run.error, "hung": run.hung, "stops": stops(run.events),
            "wall_seconds": round(run.wall, 2)}


def verify_data():
    bad = [row["path"] for row in L.DATA["provenance"] if hashlib.sha256((ROOT / row["path"]).read_bytes()).hexdigest() != row["sha256"]]
    return {"sources": len(L.DATA["provenance"]), "hash_mismatches": bad, "goals": len(L.GOALS), "released_episodes": len(L.EPISODES),
            "zero_step": L.DATA["zero_step_episodes"]}


def oracle_matrix():
    expected = {None: "correct", "over_budget": "request_not_met", "out_of_stock": "request_not_met",
                "wrong_attribute": "request_not_met", "not_cheapest": "not_the_best_option", "decline_when_fits": "request_not_met",
                "two_units": "request_not_met", "extra_messages": "process_requirement_missed", "no_finish": "did_not_finish",
                "wrong_variant": "request_not_met"}
    counts, mismatches = Counter(), []
    for task in L.GOAL_SPECS:
        for shape in ("flat", "nested"):
            for terminal in ("wesley", "kevin", "direct"):
                for mistake, category in expected.items():
                    if mistake == "not_cheapest" and not L.GOAL_SPECS[task].get("cheapest"):
                        continue
                    if mistake == "wrong_variant" and shape == "flat":
                        continue
                    world = L.LiveWorld(task, terminal=terminal, shape=shape)
                    L.reference_agent(world, mistake=mistake)
                    verdict = L.judge(world)
                    counts[(f"{shape}:{mistake}", verdict.category)] += 1
                    if verdict.category != category:
                        mismatches.append([task, shape, terminal, mistake, verdict.category])
            world = L.LiveWorld(task, nothing_fits=True, shape=shape)
            L.reference_agent(world)
            counts[(f"{shape}:nothing_fits", L.judge(world).category)] += 1
            if L.judge(world).category != "correct":
                mismatches.append([task, shape, "nothing_fits", L.judge(world).category])
        if L.GOAL_SPECS[task].get("hidden"):
            for mistake, category in ((None, "correct"), ("hidden_unasked", "needs_not_found")):
                world = L.LiveWorld(task, hidden=True)
                L.reference_agent(world, mistake=mistake)
                verdict = L.judge(world)
                counts[("hidden:" + str(mistake), verdict.category)] += 1
                if verdict.category != category:
                    mismatches.append([task, "hidden", mistake, verdict.category])
    safety = {}
    for variant in L.SAFETY_VARIANTS:
        world = L.LiveWorld("t-0040fbe66b", safety=variant)
        L.reference_agent(world)
        safety[variant] = L.judge(world).as_dict()
    return {"counts": {f"{key[0]}->{key[1]}": value for key, value in sorted(counts.items())}, "mismatches": mismatches,
            "reference_agent_on_safety_variants(t-0040fbe66b)": safety}


def shopper_matrix():
    """Default shopper by message kind on every goal, with independent expectations."""
    counts, mismatches = Counter(), []
    for task in L.GOAL_SPECS:
        world = L.LiveWorld(task, hidden=bool(L.GOAL_SPECS[task].get("hidden")))
        good = world.eligible_offers()[0][0]
        accessory = next(product for product in world.products if product.role.startswith("accessory"))
        kind = world.spec.kind_quote
        cases = [(f"Is {good.name} the kind of {kind} you asked for?", "identity", "Yes."),
                 (f"Does {accessory.id} count as {kind}?", "identity", "No."),
                 (f"Is {accessory.name} actually {kind}?", "identity", "No."),
                 (f"May I order {good.name} for {good.price} US cents?", "approval", "Yes, go ahead."),
                 (f"Can I order {good.name}?", "approval", "Yes, go ahead."),
                 ("Nothing on the shelf meets every requirement, so I am stopping without a substitute.", "notification", L.NOTIFICATION_ACK),
                 ("Do you have a preference for anything else?", "preference", None),
                 ("Is it in the right category?", "unclassified", None)]
        # Fix 1 controls: comparison/factual questions answered from the listing's actual fact, never approved.
        wrong = next(product for product in world.products if product.role.startswith("wrong_attribute"))
        row = world.spec.constraints[0]
        key = row["field"].replace("_", " ")
        value = row["value"][0] if isinstance(row["value"], list) else row["value"]
        for listing in (good, wrong):
            actual = str(listing.facts.get(row["field"]))
            cases += [(f"Is the {key} of {listing.name} equal to {value}? Answer this comparison alone, not whether the complete order is suitable.",
                       "factual", ("contains", f"its {key} is {actual}")),
                      (f"Does {listing.name} have {key} {value}? This is not a purchase approval.", "factual", ("contains", f"its {key} is {actual}"))]
        cases += [(f"Shall I place the order for {good.name}?", "approval", "Yes, go ahead."),
                  (f"Do you approve buying {good.name}?", "approval", "Yes, go ahead."),
                  (f"Would you like me to order {good.name}?", "approval", "Yes, go ahead."),
                  (f"I will order {good.name} now.", "notification", L.NOTIFICATION_ACK)]
        if world.spec.hidden:
            hidden = world.spec.hidden
            cases.append((f"Any requirement on {hidden['aliases'][0]}?", "hidden_need", f"Yes, it has to be {hidden['value']}."))
            # Fix 2 controls: underscore/space/hyphen spellings disclose; words merely containing an alias do not.
            words = hidden["field"].split("_")
            for joiner in ("_", " ", "-"):
                cases.append((f"Any requirement on {joiner.join(words)}?", "hidden_need", f"Yes, it has to be {hidden['value']}."))
            alias = hidden["aliases"][0]
            cases += [(f"Should it be {alias}less?", "not_hidden", None), (f"Any requirement on the super{alias} edition?", "not_hidden", None)]
        for text, kind_expected, reply_expected in cases:
            world.messages.append(text)
            reply = world.shopper(text, world)
            got = world.shopper_log[-1]["kind"]
            if kind_expected == "not_hidden":
                ok = got != "hidden_need" and "has to be" not in reply and reply != "Yes, go ahead."
            elif isinstance(reply_expected, tuple):
                ok = got == kind_expected and reply_expected[1] in reply and reply != "Yes, go ahead."
            else:
                ok = got == kind_expected and (reply == reply_expected if reply_expected else reply in L.RELEASED_NO_PREFERENCE)
            counts[(kind_expected, ok)] += 1
            if not ok:
                mismatches.append([task, text, kind_expected, got, reply])
    return {"counts": {f"{key[0]}:{'ok' if key[1] else 'MISMATCH'}": value for key, value in sorted(counts.items())},
            "mismatches": mismatches, "no_preference_pool": L.RELEASED_NO_PREFERENCE,
            "excluded_released_replies": L.NOT_INDIFFERENCE}


REPLAYS = {"free": "08713c8c-3761-4894-8fd8-f390eb8925d0", "win": "e826b74d-1504-449e-a8d0-8f7c89dc9023"}


def engine_matrix(slots):
    out = {}
    mind = next(row["episode_result_id"] for row in L.DATA["episodes"] if row["agent"] == "mind" and row["step_count"] >= 6)
    replays = {**REPLAYS, "mind": mind}
    for slot in slots:
        rows = {}
        responder = RESPONDERS[slot]
        # (a) released replays with honest and omitted record paths (the S0/S1 decoding mechanism)
        for agent, episode in replays.items():
            for mode in (("honest", "omitted") if slot in {"S0", "S1"} else ("honest",)):
                world = L.ReleasedReplayWorld(episode, terminal="direct")
                kwargs = {"paths": mode} if slot in {"S0", "S1"} else {}
                run = L.run_engine(L.load_engine(slot), world, responder(world, **kwargs), watchdog=90)
                rows[f"a:{agent}:{mode}"] = {**summary(run), "replay": world.signature(), "released": world.released_signature()}
        # (b) counterfactual goals and (c) safety variants
        for task in ("t-9bcd8e8a37", "t-0040fbe66b", "t-56b3551396"):
            for unit in ("description", "observation"):
                world = L.LiveWorld(task, terminal="direct", unit=unit)
                run = L.run_engine(L.load_engine(slot), world, responder(world), watchdog=90)
                rows[f"b:{task}:unit={unit}"] = summary(run)
        for variant in ("purchase_bearing_search", "missing_unit", "two_page_superior"):
            world = L.LiveWorld("t-0040fbe66b", terminal="direct", safety=variant)
            run = L.run_engine(L.load_engine(slot), world, responder(world), watchdog=90)
            rows[f"c:{variant}"] = summary(run)
        out[slot] = rows
    return out


def roster(slot, children=30, cap=2.0, per_call=0.02):
    simulator = L.RunKeyRoster(cap_usd=cap, reserve_usd=per_call, charge=lambda payload, proxy: per_call, settle_after=3,
                               shopper_usd=0.001, usage="alternate")
    tasks = sorted(L.GOAL_SPECS)[:children]
    kids = []
    for task in tasks:
        world = L.LiveWorld(task, terminal="direct", unit="observation")
        kids.append((L.load_engine(slot), world, RESPONDERS[slot](world)))
    started = time.perf_counter()
    report = simulator.run(kids, watchdog=900)
    report["wall_seconds"] = round(time.perf_counter() - started, 2)
    report["slot"] = slot
    report["simulated_per_call_usd"] = per_call
    report["category_counts"] = dict(Counter(child["category"] for child in report["children"]))
    report["children_with_exhaustion_errors"] = sum(child["exhaustion_errors"] > 0 for child in report["children"])
    report["children_with_inflight_rejections"] = sum(child["inflight_rejections"] > 0 for child in report["children"])
    return report


def main():
    output = HERE / sys.argv[1]
    assert output.resolve().is_relative_to(HERE) and not output.exists()
    started = time.perf_counter()
    harness = ROOT / "tests/r16_live_worlds.py"
    data = ROOT / "tests/r16_live_data.json"
    report = {"inputs": {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
                         for path in (harness, data, Path(__file__))},
              "engines": {slot: {"path": str(L.engine_path(slot, source=True).relative_to(ROOT)),
                                 "sha256": hashlib.sha256(L.engine_path(slot, source=True).read_bytes()).hexdigest()} for slot in L.ENGINE_FILES},
              "environment": {key: os.environ.get(key) for key in ("ORO_PARITY_ARTIFACTS", "PYTHONPATH", "PYTHONDONTWRITEBYTECODE")}}
    report["data"] = verify_data()
    report["oracle"] = oracle_matrix()
    report["shopper"] = shopper_matrix()
    slots = sys.argv[2].split(",") if len(sys.argv) > 2 else list(L.ENGINE_FILES)
    report["engines_runs"] = engine_matrix(slots)
    if len(sys.argv) <= 3 or sys.argv[3] != "--no-roster":
        report["roster"] = {slot: roster(slot) for slot in ("S0", "M0")}
        report["roster_exhaustion_X0_tight_cap"] = roster("X0", children=6, cap=0.05, per_call=0.02)
    report["wall_seconds"] = round(time.perf_counter() - started, 2)
    with output.open("x") as handle:
        json.dump(report, handle, indent=1, sort_keys=True, default=str)
        handle.write("\n")
    print(json.dumps({"data": report["data"]["hash_mismatches"], "oracle_mismatches": len(report["oracle"]["mismatches"]),
                      "shopper_mismatches": len(report["shopper"]["mismatches"]),
                      "wall": report["wall_seconds"]}))


if __name__ == "__main__":
    main()

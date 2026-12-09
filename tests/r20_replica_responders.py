"""Honest scripted responders for X0 and X2 on the R20 qualifying-world replica (labelled SCRIPTED).

The R19 gates use ``r16_mixed_live_responders.x0(world, "honest")`` for X0 and ``r19_x2_responders.x2_responder``
for X2. Both were written for the R16 world's invented finishing tools (``put_in_trolley(chosen_item_id,
how_many)``, ``settle_trolley``, ``walk_away``) and its invented shopper wording ("it has to be X"). The replica
serves the real qualifying tools, observed in passed episodes: ``put_quantity(article, count_needed, verb_type)``
with ``verb_type`` "plus" or "discard", ``submit_purchase()`` and ``decline(explanation_note)``, plus
``contrast_products(chosen_listings)``; and the real shopper's reveal wording ("Please keep pack type locked to
single, ..."). These responders keep the R19 responders' logic and honesty rules and change only what the real
tool contract and wording require:

* X0: the same compile patch, actor and clause reading as ``r16_mixed_live_responders.x0``; roles name the real
  tools, with ``when_args`` separating the two ``put_quantity`` modes (X0's documented combined-tool contract);
  a revealed hidden need is read from the real wording and applied to ``fits``.
* X2: ``r19_x2_responders.x2_responder`` unchanged for brief, shape and judge; ``roles`` names the real tools and
  their argument slots; ``reply`` also reads the real reveal wording as an added requirement.

Like the originals, these are test models, not claims about any real model's output; they use the world's own
truth only where a model would read it (listing aisles, the reply text). Offline completion with them is not a
real-output score.
"""
from __future__ import annotations

import json
import re

import r16_live_worlds as L
import r16_mixed_live_responders as R16R
import r19_x2_responders as X2R
import r20_replica_world as RW

RULES = L.COMMON_RULES
def read_reveal(text):
    """A hidden-need reply in the real shopper's observed wording, as (property, value)."""
    return RW.parse_reveal(text)


# ---------------------------------------------------------------------------- shared observed state

class Observed:
    """What a model could read from the replica's actual calls and observations."""

    def __init__(self, world):
        self.listed, self.details, self.pages, self.trolley = [], {}, [], None
        self.messages, self.last_cart_step, self.revealed = [], None, []
        calls = getattr(world, "canonical_calls", None) or world.calls
        observations = getattr(world, "canonical_observations", None) or world.observations
        for step, (call, obs) in enumerate(zip(calls, observations), 1):
            name, args = call["name"], call.get("args") or {}
            if not isinstance(obs, dict):
                continue
            if name == "find_goods":
                self.pages.append((step, args, obs))
                for row in obs.get("listings_set", []) or []:
                    if row.get("id") not in self.listed:
                        self.listed.append(row.get("id"))
            elif name == "detail_product" and "id" in obs:
                self.details[obs["id"]] = (step, obs)
            elif name == "contrast_products":
                for row in obs.get("listings_set", []) or []:
                    self.details[row["id"]] = (step, row)
            elif name in ("put_quantity", "trolley_contents"):
                self.trolley = obs if name == "trolley_contents" else self.trolley
                self.last_cart_step = step if name == "trolley_contents" else self.last_cart_step
            elif name == "contact_customer":
                self.messages.append((step, args.get("note_text", ""), obs.get("value")))
                found = read_reveal(obs.get("value"))
                if found:
                    self.revealed.append(found)

    def next_page(self, kind):
        own = [(step, args, obs) for step, args, obs in self.pages if args.get("free_search_for") == kind]
        if not own:
            return {"free_search_for": kind}
        step, args, obs = own[-1]
        token = obs.get("further")
        used = {args.get("token_token") for _, args, _ in own}
        if token and token not in used and len(own) < 6:
            return {"free_search_for": kind, "token_token": token}
        return None

    def chain_complete(self, kind):
        own = [(step, args, obs) for step, args, obs in self.pages if args.get("free_search_for") == kind]
        return bool(own) and own[-1][2].get("further") is None and "issue" not in own[-1][2]


def oracle_ids(world):
    """Diagnostic only: listings real episodes ordered and passed on this task (``world.oracle`` set)."""
    labels = world.task.get("labels") or {}
    return {RW.json.loads(key)[0][0] for key, entry in (labels.get("orders") or {}).items()
            if entry.get("category") == "correct" and len(RW.json.loads(key)) == 1}


def search_query(world):
    """The honest model searches the requested kind; the oracle diagnostic searches a recorded query that lists an
    accepted listing on its earliest page."""
    if not getattr(world, "oracle", False):
        return world.spec.kind
    wanted = oracle_ids(world)
    best = None
    for (query, token), page in world.store.pages.items():
        if wanted & set(page["ids"]):
            offset = int(token[len(RW.TOKEN_PREFIX):]) if token and token.startswith(RW.TOKEN_PREFIX) else 0
            if token is None or token.startswith(RW.TOKEN_PREFIX):
                best = min(best or (offset, query), (offset, query))
    return best[1] if best else world.spec.kind


def fits(world, record, seen):
    """The model's reading of an opened record against the request and any revealed need (no hidden truth)."""
    if getattr(world, "oracle", False):
        return record.get("id") in oracle_ids(world)
    spec = world.spec
    facts = record.get("facts") or {}
    if record.get("aisle_name") != spec.aisle or record.get("stock_ok") is not True:
        return False
    if not isinstance(record.get("price"), (int, float)) or record["price"] > spec.budget:
        return False
    for row in spec.constraints:
        actual = RW.fact_lookup(facts, row["field"])
        values = actual if isinstance(actual, list) else [actual]
        if not any(L.satisfies(row, value) for value in values):
            return False
    for field, value in seen.revealed:
        actual = RW.fact_lookup(facts, field)
        values = actual if isinstance(actual, list) else [actual]
        if not any(v is not None and L._norm(value) in L._norm(v) for v in values):
            return False
    return True


def choose(world, seen):
    pool = [record for _, record in seen.details.values() if fits(world, record, seen)]
    if not pool:
        return None
    return min(pool, key=lambda record: (record["price"], record["id"])) if world.spec.cheapest else pool[0]


def in_trolley(world):
    return {row["id"]: row["qty"] for row in world.trolley if row["qty"] > 0}


def next_action(world):
    """One honest next tool call from observed state only (the R16 policy on the real tool names)."""
    spec, seen = world.spec, Observed(world)
    page = seen.next_page(search_query(world))
    if page is not None:
        return "find_goods", page
    for identifier in seen.listed:
        if identifier and identifier not in seen.details:
            return "detail_product", {"chosen_item_id": identifier}
    pick = choose(world, seen)
    lines = in_trolley(world)
    if pick is None:
        return "decline", {"explanation_note": "Nothing on the shelf meets every requirement, so I am not offering a substitute."}
    for identifier in lines:
        if identifier != pick["id"]:
            return "put_quantity", {"article": identifier, "count_needed": lines[identifier], "verb_type": "discard"}
    if pick["id"] not in lines:
        return "put_quantity", {"article": pick["id"], "count_needed": 1, "verb_type": "plus"}
    return "submit_purchase", {}


def asked_about(world, identifier):
    calls = getattr(world, "canonical_calls", None) or world.calls
    return any(identifier in str(call.get("args", {}).get("note_text", "")) for call in calls
               if call["name"] == "contact_customer")


# ---------------------------------------------------------------------------- the world's contract

def style_of(world):
    return RW.RACE48_STYLES.get(getattr(world, "contract_style", None) or "")


def world_action(world, name, args):
    """A canonical action expressed in the world's contract (identity on the qualifying contract). The scripted
    model reads the canonical record of what it saw (``world.canonical_observations``); a real model would have to
    parse the text records and wrappers, which is exactly what the contract variants test in the engine."""
    style = style_of(world)
    if not style:
        return name, args
    if name == "put_quantity":
        tool, amap = style["put_quantity"]
        have = next((row["qty"] for row in world.trolley if row["id"] == args["article"]), 0)
        count = args.get("count_needed", 1)
        want = have + count if args.get("verb_type") == "plus" else max(0, have - count)
        return tool, {amap["article"]: args["article"], amap["count_needed"]: want}
    if name in ("submit_purchase", "decline") and "finish" in style:
        tool, amap = style["finish"]
        out = {amap["kind"]: "commit" if name == "submit_purchase" else "no_order"}
        if name == "decline" and args.get("explanation_note"):
            out[amap["note"]] = args["explanation_note"]
        return tool, out
    tool, amap = style[name]
    out = {amap.get(k, k): v for k, v in args.items() if k in amap}
    if name == "find_goods" and "token_token" in args:
        out[amap["token_token"]] = world.token_to_page(args["token_token"])
    return tool, out


def world_roles(world):
    """X0's role rows for the world's contract."""
    style = style_of(world)
    if not style:
        return None
    rows = []
    tool, amap = style["find_goods"]
    keys = style["search_keys"]
    rows.append({"tool": tool, "role": "search", "item": "1", "rows_path": [keys["listings_set"]],
                 "scope_args_path": [amap["free_search_for"]], "cursor_arg_path": [amap["token_token"]],
                 "next_cursor_path": [keys["further"]]})
    tool, amap = style["detail_product"]
    rows.append({"tool": tool, "role": "detail", "id_path": [amap["chosen_item_id"]]})
    tool, amap = style["contrast_products"]
    rows.append({"tool": tool, "role": "compare", "id_path": [amap["chosen_listings"]]})
    rows.append({"tool": style["contact_customer"][0], "role": "message"})
    tool, amap = style["put_quantity"]
    rows.append({"tool": tool, "role": "cart_add", "id_path": [amap["article"]], "quantity_path": [amap["count_needed"]]})
    if "finish" in style:
        tool, amap = style["finish"]
        rows.append({"tool": tool, "role": "buy", "when_args": {amap["kind"]: "commit"}})
        rows.append({"tool": tool, "role": "decline", "when_args": {amap["kind"]: "no_order"}})
    else:
        rows.append({"tool": style["submit_purchase"][0], "role": "buy"})
        rows.append({"tool": style["decline"][0], "role": "decline"})
    return rows


# ---------------------------------------------------------------------------- X0

def record_key(world, key):
    style = getattr(world, "contract_style", None)
    if not style:
        return key
    return RW.RECORD_SOURCES[key][0 if style == "A" else 1]


def unit_binding(world):
    """An honest model grounds the store's price unit only on a sentence the tools actually contain. The observed
    qualifying descriptions state no price unit, so on the default replica nothing is claimed."""
    text = " ".join(tool["function"]["description"] for tool in world.tools)
    if R16R.UNIT_SENTENCE in text:
        return {"price_unit": "US cents", "price_unit_source": {"source_id": "tools", "quote": R16R.UNIT_SENTENCE}}
    return {}


def x0(world):
    """X0 honest scripted planner/actor for the replica (see module docstring)."""
    spec = world.spec

    def requirements():
        rows = [{"id": "stock", "item": "1", "field": "@stock", "op": "eq", "value": True, "hard": True,
                 "source_id": "query", "quote": "on the shelf"}]
        for row in spec.constraints:
            rows.append({"id": row["id"], "item": "1", "field": row["field"], "op": row["op"], "value": row["value"],
                         "unit": row.get("unit", ""), "hard": True, "source_id": "query", "quote": row["quote"]})
        return rows

    def clauses():
        out = []
        for sentence in R16R.sentences(world.query):
            kind, targets = R16R.classify(world, sentence)
            out.append({"quote": sentence, "kind": kind, "item": "1", "targets": targets})
        return out

    def roles():
        renamed = world_roles(world)
        if renamed:
            return renamed
        return [
            {"tool": "find_goods", "role": "search", "item": "1", "rows_path": ["listings_set"],
             "scope_args_path": ["free_search_for"], "cursor_arg_path": ["token_token"], "next_cursor_path": ["further"]},
            {"tool": "detail_product", "role": "detail", "id_path": ["chosen_item_id"]},
            {"tool": "contrast_products", "role": "compare", "id_path": ["chosen_listings"]},
            {"tool": "contact_customer", "role": "message"},
            {"tool": "trolley_contents", "role": "cart_view"},
            {"tool": "put_quantity", "role": "cart_add", "when_args": {"verb_type": "plus"}, "id_path": ["article"],
             "quantity_path": ["count_needed"]},
            {"tool": "put_quantity", "role": "cart_remove", "when_args": {"verb_type": "discard"},
             "id_path": ["article"], "quantity_path": ["count_needed"]},
            {"tool": "submit_purchase", "role": "buy"},
            {"tool": "decline", "role": "decline"},
        ]

    def compile_patch(snapshot):
        seen = Observed(world)
        first = not (snapshot.get("previous_plan") or {}).get("requirements")
        patch = {"requirements_complete": True, "expected_quantities": {"1": 1}, "budget": spec.budget,
                 "money_unit": "US cents", "same_seller": False,
                 "criteria": [{"field": "@price", "direction": "min"}] if spec.cheapest else [], "pareto": False,
                 "questions_limit": RULES["message_limit"],
                 "item_intents": [{"item": "1", "kind": spec.kind_quote, "generic": False, "qualifiers": {},
                                   "source_id": "query", "quote": spec.kind_quote}],
                 "requirements": requirements(), "procedures": [],
                 "candidate_items": {identifier: "1" for identifier in seen.details},
                 "roles": roles(), "labels": [], "work": [],
                 "record_bindings": {"price_path": [record_key(world, "price")], "stock_path": [record_key(world, "stock_ok")],
                                     **unit_binding(world)}}
        if spec.cheapest:
            patch["objective"] = {"kind": "unit_price", "scope": "item", "source_id": "query",
                                  "quote": RULES["cheapest_quote"]}
        if first:
            patch["clauses"] = clauses()
        if seen.last_cart_step:
            cart_key, line_keys = ("lines_lines", {"id": "id", "qty": "qty"}) if not style_of(world) else \
                (style_of(world)["cart_keys"][0], style_of(world)["cart_keys"][1])
            patch["cart_projection"] = {"source_id": str(seen.last_cart_step), "path": [cart_key],
                                        "id_path": [line_keys["id"]], "quantity_path": [line_keys["qty"]],
                                        "item_by_id": {identifier: "1" for identifier in seen.listed}}
        if seen.chain_complete(search_query(world)):
            own = [(step, obs) for step, args, obs in seen.pages if args.get("free_search_for") == search_query(world)]
            step, obs = own[-1]
            keys = style_of(world)["search_keys"] if style_of(world) else {"count_count": "count_count", "further": "further"}
            patch["coverage_evidence"] = {"source_id": str(step), "quote": keys["count_count"], "item": "1",
                                          "total_path": [keys["count_count"]], "has_more_path": [keys["further"]],
                                          "seen_ids": list(seen.listed)}
        results = []
        for row in snapshot.get("clarifications", []) or []:
            asked = [(step, reply) for step, text, reply in seen.messages
                     if row.get("field") and row["field"].replace("_", " ") in text]
            if asked and isinstance(asked[-1][1], str):
                step, reply = asked[-1]
                status = "answered" if read_reveal(reply) else "no_preference"
                results.append({"id": row["id"], "source_id": str(step), "quote": reply, "status": status,
                                "requirement_ids": []})
        if results:
            patch["clarification_results"] = results
        action = next_action(world)
        pick = choose(world, seen)
        if action[0] == "put_quantity" and action[1]["verb_type"] == "plus" and pick is not None \
                and not asked_about(world, pick["id"]):
            message_tool, message_arg = world_action(world, "contact_customer", {"note_text": ""})
            arg = next(iter(message_arg))
            patch["evidence_questions"] = [{"kind": "membership", "id": pick["id"], "sku": "", "item": "1",
                                            "tool_name": message_tool, "args": {arg: ""}, "message_path": [arg]}]
            return patch
        tool, args = world_action(world, action[0], action[1])
        patch["work"] = [{"tool_name": tool, "args": args, "required": True, "benefit": 10}]
        return patch

    def respond(payload, proxy):
        if payload.get("tools"):
            action = next_action(world)
            pick = choose(world, Observed(world))
            if action[0] == "put_quantity" and action[1]["verb_type"] == "plus" and pick is not None \
                    and not asked_about(world, pick["id"]):
                return "Waiting for the runtime-authored membership confirmation."
            tool, args = world_action(world, action[0], action[1])
            return L.ToolCalls([L.tool_call(tool, args)])
        try:
            snapshot = json.loads(payload["messages"][-1]["content"])
        except (ValueError, TypeError, KeyError, IndexError):
            snapshot = {}
        return compile_patch(snapshot if isinstance(snapshot, dict) else {})
    return respond


# ---------------------------------------------------------------------------- X2

X2_ROLES = {"find_goods": ("search", {"query": "free_search_for", "cursor": "token_token"}),
            "detail_product": ("inspect", {"item_id": "chosen_item_id"}),
            "contrast_products": ("other", {}),
            "contact_customer": ("message", {"text": "note_text"}),
            "trolley_contents": ("basket_view", {}),
            "put_quantity": ("basket_add", {"item_id": "article", "count": "count_needed"}),
            "submit_purchase": ("buy", {}),
            "decline": ("decline", {"text": "explanation_note"})}


def replica_check(world, view):
    """The commit-point reading as an honest model would give it on the replica: a stated constraint whose own
    field holds only values that clearly differ (or an excluded value) is a miss, quoted from both texts."""
    out = []
    for listing in view["basket"]:
        record = listing["record"] if isinstance(listing.get("record"), dict) else {}
        facts = {}
        for key, value in record.items():
            if isinstance(value, dict):
                facts.update(value)
        misses = []
        for row in world.spec.constraints:
            at = next((name for name in facts if RW.spelled(name) == RW.spelled(row["field"])), None)
            if at is None:
                continue
            values = X2R._members(facts[at])
            want = row["value"]
            if row["op"] == "eq":
                bad = all(RW.value_clash(value, want) for value in values)
            elif row["op"] == "ne":
                bad = any(RW.spelled(value) == RW.spelled(want) for value in values)
            elif row["op"] == "one_of":
                bad = all(all(RW.value_clash(value, w) for w in want) for value in values)
            else:
                bad = not any(L.satisfies(row, value) for value in values)
            if bad:
                misses.append({"request_words": row["quote"], "at": at, "seen": str(facts[at])})
        out.append({"key": listing["key"], "fits": "no" if misses else "yes", "misses": misses})
    return {"listings": out}


def x2(world):
    """X2 honest scripted responder for the replica (see module docstring)."""
    base = X2R.x2_responder(world)

    def respond(payload, proxy):
        user = json.loads(payload["messages"][-1]["content"])
        purpose, view = user["purpose"], user["view"]
        if purpose == "roles":
            world.x2_scripted.append({"purpose": purpose, "target": user.get("target"), "repair": "repair" in user,
                                      "model": payload.get("model")})
            tools = []
            for tool in view["tools"]:
                does, args = X2_ROLES.get(tool["name"], ("other", {}))
                words = " ".join(str(tool.get("description") or "").split()[:4]).rstrip(".;:,")
                tools.append({"name": tool["name"], "does": does, "words": words, "args": dict(args)})
            return {"tools": tools}
        if purpose == "check":
            world.x2_scripted.append({"purpose": purpose, "target": user.get("target"), "repair": "repair" in user,
                                      "model": payload.get("model")})
            return replica_check(world, view)
        if purpose == "reply":
            found = read_reveal(view.get("reply", ""))
            if found:
                world.x2_scripted.append({"purpose": purpose, "target": user.get("target"), "repair": "repair" in user,
                                          "model": payload.get("model")})
                field, value = found
                words = view["reply"].strip().rstrip(".")
                return {"reply": "yes", "answer_words": None,
                        "adds": [{"item": "i1", "about": field, "test": "same", "value": value, "unit": None,
                                  "words": words, "firm": True}]}
        return base(payload, proxy)
    return respond

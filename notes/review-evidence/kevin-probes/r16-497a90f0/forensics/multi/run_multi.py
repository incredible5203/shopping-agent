"""Offline scripted runs of the submitted MULTI agent (no network, no paid inference).

The responder returns HONEST, schema-faithful outputs that a careful non-thinking
model following MULTI's own _COMPILE/_RELATE/_INTERPRET prompts could emit for the
real goal text.  Tool descriptions / unseen tools are INVENTED (see ../scripts/harness.py).
"""
from __future__ import annotations

import copy
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/forensics/scripts")
import harness as h  # noqa: E402

OUT = Path("/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/forensics/multi")

LISTING_RECORDS = {"rows": ["listings_set"], "id": ["id"], "title": ["name"], "category": ["aisle_name"],
                   "price": ["price"], "stock": ["stock_ok"], "seller": ["brand"]}
DETAIL_RECORDS = {"rows": [], "id": ["id"], "title": ["name"], "category": ["aisle_name"], "attributes": ["facts"],
                  "price": ["price"], "stock": ["stock_ok"], "seller": ["brand"]}


def actions(variant, search_phrase, item, *, omit=()):
    unit = {"unit_literal": "US cents", "unit_quote": "Prices are in US cents."} if variant == "unit" else {}
    rows = [
        {"role": "search", "tool": "find_goods", "args": {"free_search_for": search_phrase}, "item": item,
         "slots": {}, "records": {**LISTING_RECORDS, **unit},
         "scope": {"description_quote": None, "total": ["count_count"], "has_more": ["further"], "next": ["further"]}},
        {"role": "detail", "tool": "detail_product", "args": {}, "item": item, "slots": {"id": ["chosen_item_id"]},
         "records": {**DETAIL_RECORDS, **unit}},
        {"role": "message", "tool": "contact_customer", "args": {}, "slots": {"message": ["note_text"]}},
        {"role": "cart_add", "tool": "put_in_trolley", "args": {}, "item": item,
         "slots": {"id": ["chosen_item_id"], "quantity": ["how_many"]}},
        {"role": "cart_view", "tool": "trolley_contents", "args": {}, "cart": {"rows": ["lines_lines"]}},
        {"role": "purchase", "tool": "settle_up", "args": {}},
        {"role": "decline", "tool": "walk_away", "args": {}, "slots": {"message": ["why_text"]}},
    ]
    return [r for r in rows if r["role"] not in omit]


def compile_dining(variant="neutral", unit="US cents", limits=True, omit=(), complete=True, budget_quote=None):
    q = h.GOALS["t-38edeb49f9"]
    c = {
        "complete": complete, "unresolved": [] if complete else ["shopper narrative not representable"],
        "items": [{"key": "set", "kind": "Dining room sets", "quote": "Dining room sets for me", "quantity": 1,
                   "generic": False, "qualifiers": {}}],
        "predicates": [
            {"key": "material", "item": "set", "field": "material", "op": "eq", "value": "plastic", "unit": "",
             "hard": True, "quote": "the material's got to be plastic, nothing else"},
            {"key": "in_stock", "item": "set", "field": "@stock", "op": "eq", "value": True, "unit": "", "hard": True,
             "quote": "Only what's on the shelf"},
        ],
        "budget": {"value": 5100, "unit": unit, "quote": budget_quote or "I can spend 5100 US cents, not a cent over",
                   "strict": False},
        "same_seller": None,
        "question_limit": {"value": 3, "quote": "Total of 3 messages from your side, no more"} if limits else None,
        "objective": {"mode": "lexicographic", "scope": "item", "criteria": [{"field": "@price", "direction": "min"}],
                      "quote": "the cheapest one gets the lead role"},
        "requires_quote": False, "duties": [], "clarifications": [],
        "actions": actions(variant, "dining room sets plastic", "set", omit=omit),
    }
    assert all(p["quote"] in q for p in c["predicates"]) and c["budget"]["quote"] in q
    return c


def variant_compile(name):
    c = compile_dining("unit")
    q = h.GOALS["t-38edeb49f9"]
    if name == "complete_true_but_unresolved_listed":
        c["unresolved"] = ["Wrap up inside 38 steps, otherwise it doesn't count"]
    elif name == "steps_and_no_substitute_unrepresentable":
        c["complete"] = False
        c["unresolved"] = ["Wrap up inside 38 steps, otherwise it doesn't count",
                           "Nothing found? Just say so, and don't offer a substitute"]
    elif name == "decline_duty_no_args":
        c["duties"] = [{"key": "say_nothing_found", "kind": "message", "quote": "Nothing found? Just say so",
                        "action": {"tool": "contact_customer", "args": {}}, "applies_to": "decline", "depends_on": []}]
    elif name == "decline_duty_with_text":
        c["duties"] = [{"key": "say_nothing_found", "kind": "message", "quote": "Nothing found? Just say so",
                        "action": {"tool": "contact_customer", "args": {"note_text": "Nothing found."}},
                        "applies_to": "decline", "depends_on": []}]
    elif name == "budget_quote_full_sentence":
        c["budget"]["quote"] = "I can spend 5100 US cents, not a cent over, so that's the ceiling on the price"
    elif name == "budget_quote_amount_only":
        c["budget"]["quote"] = "5100 US cents"
    elif name == "kind_singular":
        c["items"][0]["kind"] = "dining room set"
    elif name == "kind_not_in_quote":
        c["items"][0]["kind"] = "dining set"
    elif name == "predicate_quote_paraphrase":
        c["predicates"][0]["quote"] = "material must be plastic"
    elif name == "no_stock_predicate":
        c["predicates"] = c["predicates"][:1]
    elif name == "objective_none":
        c["objective"] = {"mode": "none", "scope": "item", "criteria": [], "quote": ""}
    elif name == "question_limit_quote_trimmed":
        c["question_limit"]["quote"] = "Total of 3 messages from your side."
    elif name == "records_missing":
        for a in c["actions"]:
            a.pop("records", None)
    elif name == "records_rows_results":
        for a in c["actions"]:
            if a["role"] == "search":
                a["records"]["rows"] = ["results"]
    elif name == "search_records_no_rows_key":
        for a in c["actions"]:
            if a["role"] == "search":
                a["records"] = {"id": ["id"], "title": ["name"], "price": ["price"], "stock": ["stock_ok"]}
    elif name == "no_purchase_role":
        c["actions"] = [a for a in c["actions"] if a["role"] != "purchase"]
    elif name in ("clauses_full", "clauses_gap"):
        sentences = [m.group(0) for m in re.finditer(r"[^.?!]+[.?!]", q)]
        clauses = []
        for snt in sentences:
            snt = snt.strip()
            if name == "clauses_gap" and snt.startswith("Every Friday"):
                continue
            kind, targets = "context", []
            if "Dining room sets" in snt: kind, targets = "item", ["set", "material"]
            elif "US cents" in snt: kind, targets = "condition", ["budget"]
            elif "shelf" in snt: kind, targets = "condition", ["in_stock"]
            elif "cheapest" in snt: kind, targets = "objective", ["objective"]
            elif "messages" in snt: kind, targets = "condition", ["question_limit"]
            clauses.append({"quote": snt, "kind": kind, "targets": targets})
        c["clauses"] = clauses
        c["coverage_complete"] = True
    return c


def compile_router(variant="neutral", unit="US cents", limits=True, omit=()):
    q = h.GOALS["t-0040fbe66b"]
    c = {
        "complete": True, "unresolved": [],
        "items": [{"key": "router", "kind": "Routers", "quote": "Routers are what I'm after", "quantity": 1,
                   "generic": False, "qualifiers": {}}],
        "predicates": [
            {"key": "volt", "item": "router", "field": "input voltage", "op": "eq", "value": "5V", "unit": "",
             "hard": True, "quote": "the input voltage has to read 5V, nothing else will do"},
            {"key": "in_stock", "item": "router", "field": "@stock", "op": "eq", "value": True, "unit": "",
             "hard": True, "quote": "Only show me what's actually on the shelf"},
        ],
        "budget": {"value": 1500, "unit": unit, "quote": "I can spend 1500 US cents, and not a cent over that",
                   "strict": False},
        "same_seller": None,
        "question_limit": {"value": 3, "quote": "Total of 3 messages from your side, no more"} if limits else None,
        "objective": {"mode": "lexicographic", "scope": "item", "criteria": [{"field": "@price", "direction": "min"}],
                      "quote": "the cheapest one gets the lead role"},
        "requires_quote": False, "duties": [], "clarifications": [],
        "actions": actions(variant, "router", "router", omit=omit),
    }
    assert all(p["quote"] in q for p in c["predicates"]) and c["budget"]["quote"] in q
    return c


class Responder:
    def __init__(self, compile_outputs, per_call_cost=0.000835):
        self.compile_outputs = list(compile_outputs)
        self.calls = []
        self.cost = per_call_cost

    def __call__(self, body):
        system = body["messages"][0]["content"]
        user = json.loads(body["messages"][-1]["content"])
        if system.startswith("Extract a shopping constraint-table"):
            purpose = "compile"
            out = self.compile_outputs.pop(0) if len(self.compile_outputs) > 1 else self.compile_outputs[0]
            if "repair" in user:
                self.calls.append({"purpose": purpose, "repair": user["repair"]})
            else:
                self.calls.append({"purpose": purpose})
        elif system.startswith("Interpret an actually opened listing"):
            purpose = "relate"
            out = self.relate(user)
            self.calls.append({"purpose": purpose, "keys": sorted(user)})
        else:
            purpose = "interpret"
            out = self.interpret(user)
            self.calls.append({"purpose": purpose, "keys": sorted(user)})
        return h.completion(json.dumps(out), body["model"], cost=self.cost)

    def relate(self, user):
        # Honest relate: judge membership of the opened record(s) from the title, as a careful model would.
        obs = user.get("observation")
        source = str(user.get("source"))
        rows = obs.get("listings_set") if isinstance(obs, dict) and isinstance(obs.get("listings_set"), list) else [obs]
        meanings, values = [], []
        for item_key, item in (user.get("items") or {}).items():
            for raw in rows:
                if not isinstance(raw, dict) or "id" not in raw:
                    continue
                member = honest_member(item.get("kind", ""), raw.get("name", ""))
                meanings.append({"item": item_key, "id": raw["id"], "sku": "", "member": member, "source": source,
                                 "quote": raw.get("name", "")})
        return {"meanings": meanings, "values": values, "bindings": []}

    def interpret(self, user):
        reply = user.get("reply")
        if isinstance(reply, dict) and len(reply) == 1:
            reply = next(iter(reply.values()))
        text = reply if isinstance(reply, str) else json.dumps(reply)
        q = str(user.get("question", ""))
        kind = user.get("kind")
        low = text.lower()
        if kind == "preference" or "preference" in q.lower():
            if re.search(r"whichever|any of them|anything|no opinion|open on that|surprise me|not fussed|no preference", low):
                return {"reply": {"answer": "unknown", "quote": text}, "revisions": [], "unresolved": [],
                        "clarification": {"status": "no_preference", "quote": text}}
        if low.startswith("yes"):
            return {"reply": {"answer": "yes", "quote": text}, "revisions": [], "unresolved": []}
        if low.startswith("no"):
            return {"reply": {"answer": "no", "quote": text}, "revisions": [], "unresolved": []}
        return {"reply": {"answer": "unknown", "quote": text}, "revisions": [], "unresolved": []}


def honest_member(kind, name):
    k, n = kind.lower(), name.lower()
    if "dining" in k:
        return "dining" in n and bool(re.search(r"\bset\b|chairs|seater", n)) and not re.search(r"plates|tray|bookend", n)
    if "router" in k:
        return "router" in n and not re.search(r"mount|antenna|repeater|extender", n)
    return k.rstrip("s") in n


class HonestWorld(h.World):
    """Shopper replies honestly by question type (membership / preference / approval).
    Search: observed query results (case-insensitive) else all-words match over name+aisle+about+facts,
    price-ascending, 4 per page (mirrors the observed price-sorted pages)."""
    def _search(self, args):
        q = str(args.get("free_search_for", ""))
        tok = args.get("token_token")
        key = json.dumps({k: (v.lower() if k == "free_search_for" else v) for k, v in args.items()}, sort_keys=True)
        if key in self.searches:
            return copy.deepcopy(self.searches[key])
        words = [w[:-1] if w.endswith("s") and len(w) > 3 else w for w in re.findall(r"[a-z0-9]+", q.lower())]
        def text(r):
            d = self.details.get(r["id"], {})
            return " ".join([r["name"], r["aisle_name"], r.get("about_text") or "", json.dumps(d.get("facts", {}))]).lower()
        rows = [r for r in self.listings.values() if words and all(w in text(r) for w in words)]
        rows.sort(key=lambda r: (r["price"], r["id"]))
        start = int(tok[6:]) if isinstance(tok, str) and tok.startswith("vuvepa") and tok[6:].isdigit() else 0
        page = rows[start:start + 4]
        further = "vuvepa%d" % (start + 4) if start + 4 < len(rows) else None
        return {"count_count": len(rows), "further": further, "listings_set": copy.deepcopy(page)}

    def call(self, envelope):
        action = envelope["action"]
        if action["name"] == "contact_customer":
            note = str(action.get("args", {}).get("note_text", ""))
            m = re.search(r"Is (.+?) \((p-[0-9a-f]+)\) the requested (.+?)\?", note)
            if m:
                name = self.listings.get(m.group(2), {}).get("name", m.group(1))
                yes = honest_member(m.group(3), name)
                self.replies = ["Yes, that is one." if yes else "No, that is not what I asked for."]
            elif re.search(r"\b(?:may i|shall i|can i|ok to|okay to|go ahead|approve|confirm)\b.*\b(?:order|buy|purchase|place)", note, re.I):
                self.replies = ["Yes, go ahead."]
            else:
                self.replies = ["Pick whichever you like, I won't be fussed."]
        return super().call(envelope)


def run(module, task, compile_outputs, variant="neutral", label=""):
    h.ROUTER.world = HonestWorld(task)
    responder = Responder(compile_outputs)
    h.ROUTER.responder = responder
    h.ROUTER.inference = []
    telemetry = []
    started = time.monotonic()
    dialogue = module.run_episode(h.problem(task, variant), telemetry=telemetry)
    world = h.ROUTER.world
    blocked = [e for e in telemetry if e.get("event") in {"blocked", "episode"}]
    errors = [e for e in telemetry if e.get("event") == "inference" and e.get("outcome") != "successful"]
    return {
        "label": label, "task": task, "variant": variant,
        "inference_calls": len(responder.calls), "calls": responder.calls,
        "world_steps": world.steps, "world_calls": world.calls, "outcome": world.outcome,
        "blocked": blocked[-3:], "repairs": [c.get("repair") for c in responder.calls if c.get("repair")],
        "seconds": round(time.monotonic() - started, 2),
    }


def main(path, tag):
    module = h.load_agent(path, "multi_" + tag)
    results = []
    cases = [
        ("dining_honest_neutral", "t-38edeb49f9", [compile_dining("neutral")], "neutral"),
        ("dining_honest_unitdesc", "t-38edeb49f9", [compile_dining("unit")], "unit"),
        ("dining_unit_cents", "t-38edeb49f9", [compile_dining("neutral", unit="cents")], "neutral"),
        ("dining_unit_USD", "t-38edeb49f9", [compile_dining("neutral", unit="USD")], "neutral"),
        ("dining_no_limits", "t-38edeb49f9", [compile_dining("neutral", limits=False)], "neutral"),
        ("dining_complete_false", "t-38edeb49f9", [compile_dining("neutral", complete=False)], "neutral"),
        ("dining_omit_detail_message", "t-38edeb49f9", [compile_dining("neutral", omit=("detail", "message"))], "neutral"),
        ("router_honest_neutral", "t-0040fbe66b", [compile_router("neutral")], "neutral"),
        ("router_honest_unitdesc", "t-0040fbe66b", [compile_router("unit")], "unit"),
    ]
    for name in ["complete_true_but_unresolved_listed", "steps_and_no_substitute_unrepresentable", "decline_duty_no_args",
                 "decline_duty_with_text", "budget_quote_full_sentence", "budget_quote_amount_only", "kind_singular",
                 "kind_not_in_quote", "predicate_quote_paraphrase", "no_stock_predicate", "objective_none",
                 "question_limit_quote_trimmed", "records_missing", "records_rows_results", "search_records_no_rows_key",
                 "no_purchase_role", "clauses_full", "clauses_gap"]:
        cases.append(("v_" + name, "t-38edeb49f9", [variant_compile(name)], "unit"))
    for label, task, outs, variant in cases:
        try:
            results.append(run(module, task, outs, variant, label))
        except Exception as e:  # report harness/agent crash
            results.append({"label": label, "crash": repr(e)})
    (OUT / f"results_{tag}.json").write_text(json.dumps(results, indent=1, default=str))
    for r in results:
        print(r["label"], "| calls", r.get("inference_calls"), "| steps", r.get("world_steps"), "| outcome", r.get("outcome"),
              "|", [b.get("reason") or b.get("reason_code") or b.get("error_class") for b in r.get("blocked", [])], r.get("crash", ""))
        for rep in r.get("repairs", [])[:2]:
            print("    repair:", rep.get("error_class"), rep.get("detail", "")[:200])
        print("    tools:", [(c["name"], c["args"]) for c in r.get("world_calls", [])][:14])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

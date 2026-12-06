"""End-to-end offline run of submitted SINGLE with an honest scripted model.

The scripted model answers each SINGLE extraction task (single.request / observe /
relation / reply / search) the way a careful, non-thinking model that follows the
agent's own protocol text would, using verbatim quotes from the real goal and
true paths into the actual observation shapes.  Tool descriptions and the
add-to-cart / checkout / decline tools are INVENTED (see ../scripts/harness.py).

Variants (CLI arg, comma-separated):
  neutral|unit        tool descriptions without / with "Prices are in US cents."
  noclauses           omit the optional clause ledger
  cheapest_local      objective.global=false (violates the agent's own protocol)
  noq                 omit rules.questions_limit
  unit_cents|unit_empty  money_unit "cents" / "" instead of "US cents"
  q_plastic           initial search = observed live query "dining room set plastic" (page 1 holds the plastic set at 3212)
  noobjective         drop the cheapest objective (isolation control only; violates the goal)
  nocartview          do not bind trolley_contents as cart_view (isolation control)
  obs_collection      observe answer binds the collection ['listings_set'] instead of each element
  live_dining         kind "dining room set", first search "dining room sets" (the live free trace's queries)
  ctxdecline          label the "Nothing found?" sentence as context (else procedure->decline duty attempt)
"""
import copy, json, re, sys, time
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/forensics/scripts")
import harness as h

ART = sys.argv[1]
TASK = sys.argv[2]
FLAGS = set(sys.argv[3].split(",")) if len(sys.argv) > 3 else set()
OUT = sys.argv[4] if len(sys.argv) > 4 else None
VARIANT = "unit" if "unit" in FLAGS else "neutral"
goal = h.GOALS[TASK]

SPEC = {
    "t-38edeb49f9": {"kind": "Dining room sets", "iquote": "Dining room sets for me", "search": "Dining room sets",
                     "constraints": [{"id": "c1", "field": "material", "op": "eq", "value": "plastic", "unit": "", "hard": True,
                                      "quote": "the material's got to be plastic, nothing else", "exact": False}],
                     "cheapest": "Among those that fit, the cheapest one gets the lead role"},
    "t-0040fbe66b": {"kind": "Routers", "iquote": "Routers are what I'm after", "search": "Routers",
                     "constraints": [{"id": "c1", "field": "input voltage", "op": "eq", "value": "5V", "unit": "", "hard": True,
                                      "quote": "the input voltage has to read 5V, nothing else will do", "exact": False}],
                     "cheapest": "Among those that fit, the cheapest one gets the lead role"},
    "t-fc0b16b797": {"kind": "prescription glasses", "iquote": "I want a pair of prescription glasses", "search": "prescription glasses",
                     "constraints": [{"id": "c1", "field": "power range", "op": "eq", "value": "+/- 6.00", "unit": "", "hard": True,
                                      "quote": "the power lenses go up to +/- 6.00", "exact": False},
                                     {"id": "c2", "field": "lens color", "op": "one_of", "value": ["clear", "multicolor"], "unit": "", "hard": True,
                                      "quote": "On lens color, it's clear or multicolor, nothing else", "exact": False}],
                     "cheapest": "Among those that fit, the cheapest one gets the lead role"},
    "t-6d9462687c": {"kind": "dining room sets", "iquote": "I want something from dining room sets where the table base is solid", "search": "dining room sets",
                     "constraints": [{"id": "c1", "field": "table base", "op": "eq", "value": "solid", "unit": "", "hard": True,
                                      "quote": "the table base is solid", "exact": False}],
                     "cheapest": None},
}[TASK]


def sentences(text):
    return [s for s in re.split(r"(?<=[.!?])\s+", text) if s]


def clause_for(s):
    low = s.lower()
    if "us cents" in low:
        return {"quote": s, "kind": "hard", "targets": ["budget"]}
    if "messages from your side" in low:
        return {"quote": s, "kind": "procedure", "targets": ["questions_limit"]}
    if "steps" in low:
        return {"quote": s, "kind": "procedure", "targets": ["steps"]}
    if "shelf" in low or "stock" in low:
        return {"quote": s, "kind": "hard", "targets": ["stock"]}
    if "cheapest" in low:
        return {"quote": s, "kind": "objective", "targets": ["objective"]}
    if "nothing found" in low:
        # Honest reading: a declining procedure.  Representing it needs a duty id.
        return {"quote": s, "kind": "context" if "ctxdecline" in FLAGS else "procedure", "targets": [] if "ctxdecline" in FLAGS else ["d1"]}
    if SPEC["iquote"].split()[0].lower() in low and any(c["quote"] in s for c in SPEC["constraints"]) or SPEC["iquote"] in s:
        return {"quote": s, "kind": "hard", "targets": ["i1"] + [c["id"] for c in SPEC["constraints"] if c["quote"] in s]}
    if any(c["quote"] in s for c in SPEC["constraints"]):
        return {"quote": s, "kind": "hard", "targets": [c["id"] for c in SPEC["constraints"] if c["quote"] in s]}
    return {"quote": s, "kind": "context", "targets": []}


def compile_contract(data):
    budget = int(re.search(r"(\d+) US cents", goal).group(1))
    unit = "cents" if "unit_cents" in FLAGS else "" if "unit_empty" in FLAGS else "US cents"
    rules = {"budget": budget, "budget_strict": False, "money_unit": unit, "same_seller": False, "requires_quote": False}
    if "noq" not in FLAGS:
        rules["questions_limit"] = 3
    contract = {
        "complete": True,
        "items": [{"id": "i1", "kind": ("dining room set" if "live_dining" in FLAGS else SPEC["kind"]), "quote": SPEC["iquote"], "generic": False, "qualifiers": {}, "quantity": 1,
                   "constraints": copy.deepcopy(SPEC["constraints"])}],
        "rules": rules,
        "objective": ({"mode": "lexicographic", "scope": "item", "criteria": [{"field": "@price", "direction": "min", "order": []}],
                       "global": "cheapest_local" not in FLAGS, "entire_frontier": False, "quote": SPEC["cheapest"]}
                      if SPEC["cheapest"] and "noobjective" not in FLAGS else {"mode": "none"}),
        "tools": [
            {"name": "find_goods", "role": "search", "args": {}, "selectors": {}, "paths": {"query": ["free_search_for"], "cursor": ["token_token"]}},
            {"name": "detail_product", "role": "detail", "args": {}, "selectors": {}, "paths": {"id": ["chosen_item_id"]}},
            {"name": "contact_customer", "role": "message", "args": {}, "selectors": {}, "paths": {"message": ["note_text"]}},
            *([] if "nocartview" in FLAGS else [{"name": "trolley_contents", "role": "cart_view", "args": {}, "selectors": {}, "paths": {}}]),
            {"name": "put_in_trolley", "role": "cart_add", "args": {}, "selectors": {}, "paths": {"id": ["chosen_item_id"], "quantity": ["how_many"]}},
            {"name": "settle_up", "role": "buy", "args": {}, "selectors": {}, "paths": {}},
            {"name": "walk_away", "role": "decline", "args": {}, "selectors": {}, "paths": {"message": ["why_text"]}},
        ],
        "searches": [{"item": "i1", "tool": "find_goods", "args": {"free_search_for": ("dining room set plastic" if "q_plastic" in FLAGS else "dining room sets" if "live_dining" in FLAGS else SPEC["search"])}}],
        "procedures": [],
        "clarifications": [],
    }
    nf = next(s for s in sentences(goal) if s.startswith("Nothing found"))
    if "ctxdecline" not in FLAGS:
        contract["procedures"] = [{"id": "d1", "tool": "walk_away", "args": {"why_text": "Nothing found."}, "when": "before_decline",
                                   "dependencies": [], "quote": "Nothing found? Just say so", "expects_reply": False,
                                   "approval": False, "fixed": False, "repeat_on_change": False}]
    if "noclauses" not in FLAGS:
        contract["clauses"] = [clause_for(s) for s in sentences(goal)]
    return contract


def observe(data):
    obs = data["observation"]
    tool = data["tool"]["name"]
    cur = {"currency_semantics": {"unit": "US cents", "quote": "Prices are in US cents."}} if VARIANT == "unit" else {}
    if isinstance(obs, dict) and "listings_set" in obs and "obs_collection" in FLAGS:
        return {"records": [{"path": ["listings_set"], "id_path": ["id"], "title_path": ["name"], "category_path": ["aisle_name"], "price_path": ["price"], "stock_path": ["stock_ok"], **cur}], "events": [], "conversions": [], "number_formats": []}
    if isinstance(obs, dict) and "listings_set" in obs:
        recs = [{"path": ["listings_set", i], "id_path": ["id"], "title_path": ["name"], "category_path": ["aisle_name"],
                 "price_path": ["price"], "stock_path": ["stock_ok"], **cur} for i in range(len(obs["listings_set"]))]
        return {"records": recs, "events": [], "conversions": [], "number_formats": [],
                "coverage": {"item": "i1", "total_path": ["count_count"], "has_more_path": ["further"], "ids_path": ["listings_set"], "id_path": ["id"], "next_path": ["further"]}}
    if isinstance(obs, dict) and "facts" in obs:
        return {"records": [{"path": [], "id_path": ["id"], "title_path": ["name"], "category_path": ["aisle_name"], "attributes_path": ["facts"],
                             "price_path": ["price"], "stock_path": ["stock_ok"], **cur}], "events": [], "conversions": [], "number_formats": []}
    if isinstance(obs, dict) and "lines_lines" in obs:
        return {"records": [], "events": [], "conversions": [], "number_formats": [],
                "cost": {"lines_path": ["lines_lines"], "id_path": ["chosen_item_id"], "quantity_path": ["how_many"], "total_path": ["grand_total_cost"]},
                "cart_identity": {"lines_path": ["lines_lines"], "quote": h.tools(VARIANT)[3]["function"]["description"]}}
    return {"records": [], "events": [], "conversions": [], "number_formats": []}


def relation(data):
    l = data["listing"]
    raw = l["raw"]
    out = []
    for item in data["items"]:
        cat = str(raw.get("aisle_name", ""))
        kind = item["kind"].lower().rstrip("s")
        member = kind in cat.lower() or kind in str(raw.get("name", "")).lower()
        values = []
        for c in item.get("constraints", []):
            facts = raw.get("facts", {}) or {}
            if c["field"] in facts:
                a = facts[c["field"]]
                values.append({"condition": c["id"], "actual": a, "expected": c["value"],
                               "relation": "equal" if str(c["value"]).lower() in str(a).lower() else "different",
                               "path": ["facts", c["field"]], "quote": str(a)})
        out.append({"item": item["id"], "id": l["id"], "sku": l["sku"], "member": member, "preserved_qualifiers": True, "contradictions": [],
                    "evidence": [{"path": ["aisle_name"], "quote": cat}] if cat else [{"path": ["name"], "quote": raw.get("name", "")}],
                    "values": values, "bindings": []})
    return {"relations": out}


def reply(data):
    text = json.dumps(data)
    m = re.search(r'"(?:reply|response|answer|text)": "([^"]+)"', text)
    q = m.group(1) if m else "Pick whichever you like, I won't be fussed."
    return {"answers": [], "changes": [], "conditions": [], "no_preference": True, "transactions": [],
            "source_clauses": [{"quote": q, "kind": "no_preference", "targets": []}], "conditions_accounted": True}


def search_task(data):
    return {"searches": [{"item": "i1", "tool": "find_goods", "args": {"free_search_for": SPEC["kind"]}, "quote": SPEC["kind"], "source": "query", "path": []}]}


LOG = []


def responder(body):
    sys_msg = body["messages"][0]["content"]
    task = sys_msg.split("\n", 1)[0]
    data = json.loads(body["messages"][1]["content"])
    fn = {"single.request": compile_contract, "single.observe": observe, "single.relation": relation,
          "single.reply": reply, "single.search": search_task}.get(task)
    value = fn(data) if fn else {}
    LOG.append({"task": task, "model": body["model"], "request_chars": len(json.dumps(body["messages"])),
                "validation_error": data.get("validation_error")})
    return h.completion(json.dumps(value), body["model"], cost=0.0)


mod = h.load_agent(ART, "single_run")
h.ROUTER.world = h.World(TASK)
h.ROUTER.responder = responder
telemetry = []
started = time.monotonic()
dialogue = mod.run_episode(h.problem(TASK, VARIANT), telemetry=telemetry)
w = h.ROUTER.world
blocked = [e for e in telemetry if e.get("event") in ("blocked", "episode", "inference_blocked")]
result = {"artifact": ART, "task": TASK, "flags": sorted(FLAGS), "variant": VARIANT,
          "steps": w.steps, "world_calls": [(c["name"], c["args"]) for c in w.calls], "outcome": w.outcome,
          "inference_calls": len(LOG), "by_task": {t: sum(1 for x in LOG if x["task"] == t) for t in sorted({x["task"] for x in LOG})},
          "by_model": {m: sum(1 for x in LOG if x["model"] == m) for m in sorted({x["model"] for x in LOG})},
          "request_chars": [(x["task"], x["model"], x["request_chars"]) for x in LOG],
          "compile_errors": [x["validation_error"] for x in LOG if x["validation_error"]],
          "blocked_events": [{k: v for k, v in e.items() if k not in ("family",)} for e in blocked][:40],
          "seconds": round(time.monotonic() - started, 2),
          "telemetry": [{k: v for k, v in e.items() if k not in ("family",)} for e in telemetry if e.get("event") not in ("context_budget",)]}
if OUT:
    json.dump(result, open(OUT, "w"), indent=1, default=str)
print(json.dumps({k: result[k] for k in ("task", "flags", "steps", "world_calls", "outcome", "inference_calls", "by_task", "by_model")}, default=str))
print("compile_errors:", json.dumps(result["compile_errors"], default=str)[:1500])
print("blocked:", json.dumps(result["blocked_events"][-8:], default=str)[:2500])

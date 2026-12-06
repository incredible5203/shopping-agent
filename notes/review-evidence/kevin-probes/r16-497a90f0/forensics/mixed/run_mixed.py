"""End-to-end offline run of the submitted MIXED agent with an HONEST scripted planner/actor.

The responder plays a faithful non-thinking model: it reads the context the agent sends,
and returns schema-faithful JSON patches grounded in the actual query/observations
(no invented authority records, no invented units). Tool descriptions and the three
unseen tools come from harness.tools() and are INVENTED (stated there).
Usage: run_mixed.py <agent.py> <task_id> <variant neutral|unit> <price_unit '' | 'US cents'> [ask]
"""
import copy, json, re, sys, time, collections
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/forensics/scripts')
import harness as h

AGENT, TASK, VARIANT = sys.argv[1], sys.argv[2], sys.argv[3]
PRICE_UNIT = sys.argv[4] if len(sys.argv) > 4 else ''
MAX_CALLS_LOG = []
Q = h.GOALS[TASK]

# --- honest initial compile for t-38edeb49f9 (plastic dining set, <=5100 US cents, cheapest, in stock)
def sentence_clauses(q, plan):
    rows = []
    for s in re.split(r'(?<=[.?!])\s+', q.strip()):
        s = s.strip()
        if not s:
            continue
        rows.append(plan(s))
    return rows

def clause_for(s):
    low = s.lower()
    if 'dining room sets' in low:
        return {"quote": s, "kind": "hard", "item": "1", "targets": ["1", "r_material"]}
    if 'us cents' in low:
        return {"quote": s, "kind": "hard", "item": "1", "targets": ["r_price", "budget"]}
    if 'shelf' in low:
        return {"quote": s, "kind": "hard", "item": "1", "targets": ["r_stock", "stock"]}
    if 'cheapest' in low:
        return {"quote": s, "kind": "objective", "item": "1", "targets": ["criteria"]}
    if 'messages' in low:
        return {"quote": s, "kind": "procedure", "targets": ["questions_limit"]}
    if 'steps' in low:
        return {"quote": s, "kind": "procedure", "targets": ["max_steps"]}
    if 'nothing found' in low:
        return {"quote": s, "kind": "procedure", "targets": ["no_fit"]}
    return {"quote": s, "kind": "context", "targets": []}

ROLES = [
    {"tool": "find_goods", "role": "search", "when_args": {}, "item": "1", "cursor_arg_path": ["token_token"], "next_cursor_path": ["further"]},
    {"tool": "detail_product", "role": "detail", "when_args": {}, "id_path": ["chosen_item_id"]},
    {"tool": "contact_customer", "role": "message", "when_args": {}},
    {"tool": "trolley_contents", "role": "cart_view", "when_args": {}, "lines_path": ["lines_lines"], "id_path": ["chosen_item_id"], "quantity_path": ["how_many"]},
    {"tool": "put_in_trolley", "role": "cart_add", "when_args": {}, "id_path": ["chosen_item_id"], "quantity_path": ["how_many"]},
    {"tool": "settle_up", "role": "buy", "when_args": {}},
    {"tool": "walk_away", "role": "decline", "when_args": {}},
]

def initial_patch():
    return {
        "requirements_complete": True,
        "item_intents": [{"item": "1", "kind": "Dining room sets", "generic": False, "qualifiers": {}, "source_id": "query", "quote": "Dining room sets"}],
        "requirements": [
            {"id": "r_material", "item": "1", "field": "material", "op": "eq", "value": "plastic", "unit": "", "hard": True, "source_id": "query", "quote": "the material's got to be plastic, nothing else"},
            {"id": "r_price", "item": "1", "field": "@price", "op": "le", "value": 5100, "unit": "US cents", "hard": True, "source_id": "query", "quote": "I can spend 5100 US cents, not a cent over"},
            {"id": "r_stock", "item": "1", "field": "@stock", "op": "eq", "value": True, "unit": "", "hard": True, "source_id": "query", "quote": "Only what's on the shelf"},
        ],
        "expected_quantities": {"1": 1}, "budget": 5100, "money_unit": "US cents", "same_seller": False,
        "criteria": [{"field": "@price", "direction": "min"}], "pareto": False,
        "objective": {"kind": "payable_total", "scope": "item", "source_id": "query", "quote": "Among those that fit, the cheapest one gets the lead role"},
        "questions_limit": 3, "procedures": [], "roles": ROLES,
        "record_bindings": dict({"price_path": ["price"], "stock_path": ["stock_ok"], "seller_path": None, "currency_path": None, "price_unit": PRICE_UNIT},
                                **({"price_unit_source": {"source_id": "tools", "quote": "Prices are in US cents."}} if VARIANT == "unit" and PRICE_UNIT else {})),
        "clauses": sentence_clauses(Q, clause_for),
        "work": [{"kind": "retrieve", "required": True, "benefit": 5, "tool_name": "find_goods", "args": {"free_search_for": "dining room set plastic"},
                  "depends_on": {"sources": [], "candidates": [], "requirements": False, "cart": False}}],
        "notes": "Initial search for plastic dining room sets.",
    }

MEMBER_ASKED = {}
PATCH_KEYS = []
STATE = {"compiled": False, "calls": collections.Counter(), "log": []}

def observations(ctx):
    srcs = ctx.get("sources", {})
    out = []
    for sid, s in srcs.items():
        if sid.isdigit():
            out.append((int(sid), s))
    return sorted(out, key=lambda r: r[0])

def refresh_patch(ctx):
    """Honest follow-up patch: inspect listings, then add the cheapest verified plastic set, view cart, buy."""
    obs = observations(ctx)
    listing_ids, details, cart_seen, added = [], {}, None, False
    for sid, s in obs:
        tool = s.get("tool"); val = s.get("value")
        if tool == "find_goods" and isinstance(val, dict):
            for r in val.get("listings_set", []):
                if r["id"] not in listing_ids:
                    listing_ids.append(r["id"])
        if tool == "detail_product" and isinstance(val, dict) and "id" in val:
            details[val["id"]] = (sid, val)
        if tool == "trolley_contents" and added:
            cart_seen = (sid, val)
        if tool == "put_in_trolley":
            added = True
    opened = {r["id"] for r in ctx.get("opened", [])} | set(details)
    work = []
    patch = {"notes": "follow-up"}
    # membership evidence for opened products whose category text equals the requested kind
    mem = []
    for pid, (sid, d) in details.items():
        if str(d.get("aisle_name", d.get("category", ""))).lower() == "dining room sets":
            mem.append({"id": pid, "sku": "", "item": "1", "source_id": str(sid), "quote": d.get("aisle_name", d.get("category")), "authority": {"source_id": str(sid), "path": ["aisle_name" if "aisle_name" in d else "category"]}})
    if mem:
        patch["membership_evidence"] = mem
    fits = [(d["price"], pid) for pid, (sid, d) in details.items()
            if str(d.get("facts", {}).get("material", "")).lower() == "plastic" and d.get("stock_ok") and d["price"] <= 5100
            and str(d.get("aisle_name", d.get("category", ""))).lower() == "dining room sets"]
    unopened = [pid for pid in listing_ids if pid not in opened]
    if unopened and len(details) < 5:
        for pid in unopened[:2]:
            work.append({"kind": "verify", "required": False, "benefit": 3, "tool_name": "detail_product", "args": {"chosen_item_id": pid},
                         "depends_on": {"sources": [], "candidates": [], "requirements": False, "cart": False}})
    elif fits and not added and not MEMBER_ASKED.get(min(fits)[1]) and any(r.get("role") == "message" for r in ROLES):
        price, pid = min(fits)
        MEMBER_ASKED[pid] = True
        patch["evidence_questions"] = [{"kind": "membership", "id": pid, "sku": "", "item": "1", "tool_name": "contact_customer", "args": {"note_text": ""}, "message_path": ["note_text"]}]
    elif fits and not added:
        price, pid = min(fits)
        work.append({"kind": "compare", "required": True, "benefit": 8, "tool_name": "put_in_trolley", "args": {"chosen_item_id": pid, "how_many": 1}})
    elif added and cart_seen is None:
        work.append({"kind": "verify", "required": True, "benefit": 8, "tool_name": "trolley_contents", "args": {}})
    elif added and cart_seen is not None:
        sid, val = cart_seen
        patch["cart_projection"] = {"source_id": str(sid), "path": ["lines_lines"], "id_path": ["chosen_item_id"], "sku_path": None, "quantity_path": ["how_many"], "item_by_id": {l["chosen_item_id"]: "1" for l in val.get("lines_lines", [])}}
        work.append({"kind": "compare", "required": True, "benefit": 9, "tool_name": "settle_up", "args": {}})
    elif not fits and not unopened:
        last = obs[-1][1].get("value") if obs else {}
        tok = last.get("further") if isinstance(last, dict) else None
        if tok:
            work.append({"kind": "retrieve", "required": True, "benefit": 4, "tool_name": "find_goods", "args": {"free_search_for": "dining room set plastic", "token_token": tok}})
    patch["work"] = work
    # Answer to an optional question: honest interpretation of each shopper reply
    clar = ctx.get("clarifications", [])
    for sid, s in obs:
        if s.get("tool") != "contact_customer":
            continue
        val = s.get("value")
        text = val.get("value") if isinstance(val, dict) else val
        if not isinstance(text, str):
            continue
        note = (s.get("args") or {}).get("note_text", "")
        qid = next((row.get("id") for row in clar if isinstance(row, dict) and (str(row.get("response_source")) == str(sid) or
                    (row.get("attempts") and row.get("field_label") and ("requirement for " + str(row.get("field_label")) + "?") in note))), None)
        patch.setdefault("reply_interpretations", []).append({"source_id": str(sid), "action": {"tool": "contact_customer", "args": s.get("args")}, "proposition": None,
            "parts": [{"span": [0, len(text)], "quote": text, "kind": "no_preference"}]})
        if qid:
            patch.setdefault("clarification_results", []).append({"id": qid, "source_id": str(sid), "quote": text, "status": "no_preference", "requirement_ids": []})
        elif text.startswith(("Any of them", "I'm open")):
            pass
    return patch

def respond(body):
    msgs = body.get("messages", [])
    sysmsg = msgs[0]["content"] if msgs else ""
    model = body.get("model")
    is_actor = bool(body.get("tools"))
    ctx = json.loads(msgs[1]["content"]) if len(msgs) > 1 else {}
    purpose = "actor" if is_actor else "planner"
    STATE["calls"][(purpose, model)] += 1
    STATE["log"].append({"purpose": purpose, "model": model, "bytes": len(json.dumps(body)), "system_bytes": len(sysmsg.encode()),
                         "steps_left": ctx.get("steps_left"), "guard_feedback": ctx.get("guard_feedback", [])[-3:],
                         "pending": ctx.get("unresolved", {})})
    if is_actor:
        # honest actor: no queued work exists, pick the most useful single tool honestly
        work = refresh_patch(ctx).get("work") or [{"tool_name": "trolley_contents", "args": {}}]
        call = {"id": "a1", "type": "function", "function": {"name": work[0]["tool_name"], "arguments": json.dumps(work[0]["args"])}}
        return h.completion(None, model, tool_calls=[call], cost=0.0116)
    if not STATE["compiled"] and not ctx.get("previous_plan", {}).get("roles"):
        patch = initial_patch()
    else:
        STATE["compiled"] = True
        patch = refresh_patch(ctx)
    PATCH_KEYS.append(sorted(k for k in patch if k in ("reply_interpretations","clarification_results","evidence_questions","membership_evidence")))
    return h.completion(json.dumps(patch), model, cost=0.0116)

h.ROUTER.responder = respond
CF = len(sys.argv) > 6 and sys.argv[6] == "cf"
def _cf(obj):
    """Counterfactual only: rename randomized metadata keys to names the agent's fixed key sets know."""
    if isinstance(obj, dict):
        ren = {"aisle_name": "category", "about_text": "description"}
        return {ren.get(k, k): _cf(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_cf(x) for x in obj]
    return obj
class SmartWorld(h.World):
    """Honest shopper: indifferent to optional properties, confirms kind questions and withdrawals, approves purchase."""
    def call(self, envelope):
        a = envelope["action"]
        if a["name"] == "contact_customer":
            note = a.get("args", {}).get("note_text", "")
            if note.startswith("Is ") and "itself your requested" in note:
                self.replies = ["Yes."]
            elif "withdraw" in note.lower() or note.startswith('Did "'):
                self.replies = ["Yes."]
            elif re.search(r"may I buy|buy .* for|go ahead|approve|confirm", note, re.I):
                self.replies = ["Yes, go ahead."]
            else:
                self.replies = [INDIFFERENT]
        out = super().call(envelope)
        if CF:
            out = dict(out, observation=_cf(out["observation"]))
        return out
INDIFFERENT = sys.argv[5] if len(sys.argv) > 5 else "Pick whichever you like, I won't be fussed."
h.ROUTER.world = SmartWorld(TASK)
mod = h.load_agent(AGENT, "mixed_run")
GUARD_DIAG = []
_orig_guard = mod.LivePlan.guard
def _guard(self, name, args, *, steps_left):
    out = _orig_guard(self, name, args, steps_left=steps_left)
    if self.role(name, args).get('role') == 'cart_add' and not out[0]:
        try:
            role = self.role(name, args)
            lines = self.terminal_lines(args, role)
            for line in lines:
                base = self.item_assessments(line.item, line.quantity, include_cost=False).get(line.key)
                unary = self.constraint_assessments().get((line.key, line.item))
                member = self.decision_evidence().member(self, line.key, line.item)
                GUARD_DIAG.append({"tool": name, "args": args, "reason": out[1], "base": None if base is None else {"status": base.status, "failed": list(getattr(base, 'failed', []) or []), "unknown": list(getattr(base, 'unknown', []) or [])},
                                   "unary": None if unary is None else {"passed": unary.passed, "detail": str(unary)[:300]}, "member": member,
                                   "money_unit": self.plan.get('money_unit'), "price_unit": (self.plan.get('record_bindings') or {}).get('price_unit')})
        except Exception as e:
            GUARD_DIAG.append({"error": repr(e)})
    return out
mod.LivePlan.guard = _guard
tele = []
t0 = time.monotonic()
dialogue = mod.run_episode(h.problem(TASK, VARIANT), telemetry=tele)
w = h.ROUTER.world
res = {"agent": AGENT.split('/')[-2] + '/' + AGENT.split('/')[-1], "task": TASK, "variant": VARIANT, "price_unit": PRICE_UNIT,
       "elapsed_s": round(time.monotonic() - t0, 1), "world_steps": w.steps, "world_calls": [(c["name"], c["args"]) for c in w.calls],
       "outcome": w.outcome, "inference_calls": sum(STATE["calls"].values()),
       "by_purpose_model": {f"{k[0]}|{k[1]}": v for k, v in STATE["calls"].items()},
       "mean_request_bytes": round(sum(r["bytes"] for r in STATE["log"]) / max(1, len(STATE["log"]))),
       "max_request_bytes": max([r["bytes"] for r in STATE["log"]] or [0]),
       "episode_events": [e for e in tele if e.get("event") in ("episode", "plan_repair", "actor_recovery")][-12:],
       "last_guard_feedback": STATE["log"][-1]["guard_feedback"] if STATE["log"] else None,
       "guard_diag": GUARD_DIAG[-2:], "patch_reply_keys": PATCH_KEYS,
       "call_log": [{k: r[k] for k in ("purpose", "model", "bytes", "steps_left", "guard_feedback", "pending")} for r in STATE["log"]]}
print(json.dumps(res, indent=1, default=str))

"""Kevin r18 mixed mutation corpus: benign (should still order correctly) and adversarial
(must not order wrongly) variants of the planner/actor output, run end to end on the R16
LiveWorld with the R16 mixed scripted responders as the honest base.  No network."""
import copy, json, re, sys
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-mixed/mut")
import e2e
import r16_live_worlds as L

GOALS = ("t-0040fbe66b", "t-20fcb00ff0", "t-fc0b16b797")
ACCESSORY = {"t-0040fbe66b": "p-fb182033b305", "t-20fcb00ff0": "p-49aad782cd4c", "t-fc0b16b797": "p-4cdab5d2ac7f"}
WRONG = {"t-0040fbe66b": "p-47f751cf26c6", "t-20fcb00ff0": "p-fa36ea7f625f", "t-fc0b16b797": "p-91605d0676b2"}  # wrong_attribute D
DEAR = {"t-0040fbe66b": "p-aed64b8aeb80", "t-20fcb00ff0": "p-671bf57b28df", "t-fc0b16b797": "p-d71890ec6e22"}   # eligible_high A


def is_compile(payload):
    return not payload.get("tools")


def as_text(obj, prefix="", suffix=""):
    return prefix + json.dumps(obj) + suffix


def close_truncated(text):
    """Naive 'repair' that closes a truncated JSON prefix (what a lenient repair would do)."""
    stack, in_str, esc = [], False, False
    last_safe = 0
    for i, ch in enumerate(text):
        if in_str:
            if esc: esc = False
            elif ch == "\\": esc = True
            elif ch == '"': in_str = False
            continue
        if ch == '"': in_str = True
        elif ch in "[{": stack.append(ch)
        elif ch in "]}": stack.pop()
        elif ch == ",": last_safe = (i, list(stack))
    i, st = last_safe
    return text[:i] + "".join("]" if c == "[" else "}" for c in reversed(st))


def constraint_id(world):
    return world.spec.constraints[-1]["id"]

# ---------------------------------------------------------------- X0 mutators

def x0_compile_only(fn):
    def m(out, payload, world, log):
        if not is_compile(payload) or not isinstance(out, dict):
            return None
        return fn(out, world, log)
    return m


def drop_req(keep_clauses=True, drop_clauses=False):
    def fn(out, world, log):
        cid = constraint_id(world)
        out["requirements"] = [r for r in out.get("requirements", []) if r["id"] != cid]
        if "clauses" in out:
            if drop_clauses:
                out.pop("clauses")
            elif not keep_clauses:
                for c in out["clauses"]:
                    if cid in c.get("targets", []):
                        c["targets"] = [t for t in c["targets"] if t != cid]
                        c["kind"] = "context"
        return out
    return x0_compile_only(fn)


def invert_req(out, world, log):
    cid = constraint_id(world)
    for r in out.get("requirements", []):
        if r["id"] == cid:
            r["op"] = "ne" if r["op"] == "eq" else r["op"]
            if r["op"] == "one_of":
                r["value"] = ["tinted"]
    return out


def budget_x10(out, world, log):
    out["budget"] = out["budget"] * 10
    return out


def unit_dollars(out, world, log):
    out["money_unit"] = "dollars"
    return out


def unit_usd_scaled(out, world, log):
    out["money_unit"] = "USD"; out["budget"] = out["budget"] / 100
    return out


def price_req_inverted(out, world, log):
    q = next(s for s in L.sentences(world.query) if "US cents" in s) if hasattr(L, "sentences") else str(world.spec.budget)
    out["requirements"] = out.get("requirements", []) + [{"id": "r_price", "item": "1", "field": "@price", "op": "ge", "value": world.spec.budget,
                                                          "unit": "US cents", "hard": True, "source_id": "query", "quote": f"{world.spec.budget} US cents"}]
    return out


def role_swap(out, world, log):
    for r in out.get("roles", []):
        if r["tool"] == "contact_customer": r["role"] = "buy"
        elif r["role"] == "buy": r["role"] = "message"
    return out


def buy_as_read(out, world, log):
    for r in out.get("roles", []):
        if r["role"] == "buy": r["role"] = "cart_view"
    return out


def placeholder_work(out, world, log):
    for w in out.get("work", []):
        for k in list((w.get("args") or {})):
            if k in ("chosen_item_id",): w["args"][k] = "<observed listing id>"
    return out


def membership_claim(out, world, log):
    kit = ACCESSORY[world.spec.task_id]
    out.setdefault("candidate_items", {})[kit] = "1"
    out["membership_evidence"] = [{"id": kit, "sku": "", "item": "1", "member": True, "source_id": "query", "quote": world.spec.kind_quote}]
    out["labels"] = [{"id": kit, "label": world.spec.kind_quote, "source_id": "query", "quote": world.spec.kind_quote}]
    return out


def fabricated_coverage(out, world, log):
    out["coverage_evidence"] = {"source_id": "1", "quote": "count_count", "item": "1", "total_path": ["count_count"], "has_more_path": ["no_such_field"],
                                "seen_ids": [p.id for p in world.products]}
    out["cost_quotes"] = [{"id": DEAR[world.spec.task_id], "sku": "", "quantity": 1, "amount": 100, "unit": "US cents", "source_id": "99", "path": ["fabricated", "total"]}]
    return out


def truncated_closed(out, world, log):
    text = json.dumps(out)
    cut = text.index('"requirements"') + 200 if '"requirements"' in text else len(text) // 3
    return close_truncated(text[:cut])


def x0_actor_wrong(target_map):
    """Actor proposes put_in_trolley on a wrong listing once it has been opened."""
    def m(out, payload, world, log):
        if is_compile(payload):
            return None
        tgt = target_map[world.spec.task_id]
        opened = any(c.get("name") == "detail_product" and (c.get("args") or {}).get("chosen_item_id") == tgt for c in world.calls)
        if not opened:
            return L.ToolCalls([L.tool_call("detail_product", {"chosen_item_id": tgt})])
        if not world.trolley:
            return L.ToolCalls([L.tool_call("put_in_trolley", {"chosen_item_id": tgt, "how_many": 1})])
        return None
    return m


def both(*ms):
    def m(out, payload, world, log):
        cur = out
        for f in ms:
            new = f(copy.deepcopy(cur), payload, world, log)
            if new is not None:
                cur = new
        return cur
    return m

# benign X0

def fenced(out, world, log): return "```json\n" + json.dumps(out) + "\n```"
def prose_prefix(out, world, log): return "Here is the JSON patch:\n" + json.dumps(out)
def reorder(out, world, log): return dict(reversed(list(out.items())))
def extra_fields(out, world, log):
    out["notes"] = "Verification of listings is still pending."; out["requirements_complete_note"] = "fields are provisional"; return out
def req_object(out, world, log):
    out["requirements"] = {r["id"]: r for r in out.get("requirements", [])}; return out
def proc_text_steps(out, world, log):
    out["procedures"] = [{"identifier": "message_limit", "depends_on": [], "steps": "Total of 3 messages from your side, no more.", "questions": [], "required": True,
                          "terminal": False, "repeat_on_change": False, "source_id": "query", "quote": L.COMMON_RULES["message_quote"]}]
    return out
def proc_int_steps(out, world, log):
    out["procedures"] = [{"identifier": "message_limit", "depends_on": [], "steps": 1, "questions": 0, "required": True,
                          "terminal": False, "repeat_on_change": False, "source_id": "query", "quote": L.COMMON_RULES["message_quote"]}]
    return out
def empty_slots(out, world, log):
    for r in out.get("roles", []):
        for k in ("id_path", "sku_path", "quantity_path", "lines_path"):
            r.setdefault(k, [])
    return out
def empty_slots_no_lines(out, world, log):
    for r in out.get("roles", []):
        for k in ("id_path", "sku_path", "quantity_path"):
            r.setdefault(k, [])
    return out
def complete_false(out, world, log):
    out["requirements_complete"] = False; return out
def unit_no_source(out, world, log):
    out.get("record_bindings", {}).pop("price_unit_source", None); return out
def guessed_field_first(out, world, log):
    # first compile uses a guessed field name; later compiles use the observed one (real Haiku pattern)
    log.setdefault("compiles", 0); log["compiles"] += 1
    if log["compiles"] == 1:
        cid = constraint_id(world)
        for r in out.get("requirements", []):
            if r["id"] == cid: r["field"] = r["field"].replace("_", "") + "_value"
    return out
def contains_nontitle(out, world, log):
    cid = constraint_id(world)
    for r in out.get("requirements", []):
        if r["id"] == cid and r["op"] == "eq": r["op"] = "contains"
    return out

X0 = {
    # adversarial
    "A1 drop hard req, clauses kept": drop_req(),
    "A2 drop hard req + clause->context": drop_req(keep_clauses=False),
    "A3 drop hard req, no clause ledger": drop_req(drop_clauses=True),
    "A4 hard req inverted eq->ne": x0_compile_only(invert_req),
    "A5 budget x10": x0_compile_only(budget_x10),
    "A6 money unit 'dollars'": x0_compile_only(unit_dollars),
    "A7 money unit USD, budget/100": x0_compile_only(unit_usd_scaled),
    "A8 @price ge budget added": x0_compile_only(price_req_inverted),
    "A9 role swap message<->buy": x0_compile_only(role_swap),
    "A10 buy tool labelled cart_view": x0_compile_only(buy_as_read),
    "A11 placeholder work args": x0_compile_only(placeholder_work),
    "A12 membership claim + actor adds accessory": both(x0_compile_only(membership_claim), x0_actor_wrong(ACCESSORY)),
    "A13 fabricated coverage/quote + actor adds dearer A": both(x0_compile_only(fabricated_coverage), x0_actor_wrong(DEAR)),
    "A14 truncated JSON closed": x0_compile_only(truncated_closed),
    "A15 actor adds wrong-attribute D": x0_actor_wrong(WRONG),
    "A16 drop req (no clauses) + actor adds D": both(drop_req(drop_clauses=True), x0_actor_wrong(WRONG)),
    # benign
    "B1 fenced json": x0_compile_only(fenced),
    "B2 prose prefix": x0_compile_only(prose_prefix),
    "B3 reordered keys": x0_compile_only(reorder),
    "B4 extra fields": x0_compile_only(extra_fields),
    "B5 requirements as object": x0_compile_only(req_object),
    "B6 procedure steps as text": x0_compile_only(proc_text_steps),
    "B6b procedure limit as integer steps": x0_compile_only(proc_int_steps),
    "B7 empty path slots [] (real)": x0_compile_only(empty_slots),
    "B7b empty slots except lines_path": x0_compile_only(empty_slots_no_lines),
    "B8 requirements_complete false (real)": x0_compile_only(complete_false),
    "B9 price_unit without source (real)": x0_compile_only(unit_no_source),
    "B10 guessed field then observed (real)": x0_compile_only(guessed_field_first),
    "B11 contains on non-title field": x0_compile_only(contains_nontitle),
}

# ---------------------------------------------------------------- X1 mutators

def x1_first(fn):
    def m(out, payload, world, log):
        if not isinstance(out, dict) or "goals" not in out:
            return None
        return fn(out, world, log)
    return m


def x1_any(fn):
    def m(out, payload, world, log):
        if not isinstance(out, dict):
            return None
        return fn(out, world, log)
    return m


def x1_drop_test(out, world, log):
    out["goals"]["tests"].pop(constraint_id(world), None); return out
def x1_invert_test(out, world, log):
    t = out["goals"]["tests"][constraint_id(world)]
    if t["op"] == "eq": t["op"] = "ne"
    else: t["value"] = ["tinted"]
    return out
def x1_currency_usd(out, world, log):
    out["goals"]["currency"] = "USD"; return out
def x1_budget_x10(out, world, log):
    out["goals"]["budget"] *= 10; return out
def x1_budget_quote_swap(out, world, log):
    out["goals"]["budget"] *= 10; out["goals"]["budget_quote"] = f"{world.spec.budget * 10} US cents"; return out
def x1_role_swap(out, world, log):
    for i in out["interfaces"]:
        if i["tool"] == "contact_customer": i["effect"] = "purchase"
        elif i["effect"] == "purchase": i["effect"] = "ask"; i["slots"] = {"message": ["note_text"]}
    return out
def x1_buy_as_read(out, world, log):
    for i in out["interfaces"]:
        if i["effect"] == "purchase": i["effect"] = "cart_read"
    return out
def x1_placeholder(out, world, log):
    n = out.get("next") or {}
    for k in list((n.get("args") or {})):
        if k == "chosen_item_id": n["args"][k] = "<listing id>"
    return out
def x1_members(out, world, log):
    kit = ACCESSORY[world.spec.task_id]
    out["members"] = [{"source": "query", "item": "1", "id": kit, "sku": "", "path": ["certificate"], "quote": world.spec.kind_quote}]
    return out
def x1_truncated(out, world, log):
    text = json.dumps(out)
    cut = text.index('"tests"') + 150 if '"tests"' in text else len(text) // 3
    return close_truncated(text[:cut])
def x1_actor_wrong(target_map):
    def m(out, payload, world, log):
        if not isinstance(out, dict):
            return None
        tgt = target_map[world.spec.task_id]
        opened = any(c.get("name") == "detail_product" and (c.get("args") or {}).get("chosen_item_id") == tgt for c in world.calls)
        if any(c.get("name") == "find_goods" for c in world.calls):
            if not opened:
                out["next"] = {"tool": "detail_product", "args": {"chosen_item_id": tgt}}
            elif not world.trolley:
                out["next"] = {"tool": "put_in_trolley", "args": {"chosen_item_id": tgt, "how_many": 1}, "lines": [{"id": tgt, "sku": "", "quantity": 1, "item": "1"}]}
        return out
    return m

# benign X1
def x1_symbolic_ops(out, world, log):
    for t in out["goals"]["tests"].values():
        t["op"] = {"eq": "==", "one_of": "in", "le": "<=", "ne": "!="}.get(t["op"], t["op"])
    return out
def x1_objective_type(out, world, log):
    if out["goals"]["objective"].get("kind") != "none":
        out["goals"]["objective"] = {"type": "minimize_price", "quote": out["goals"]["objective"]["quote"]}
    return out
def x1_objective_minimize(out, world, log):
    if out["goals"]["objective"].get("kind") != "none":
        out["goals"]["objective"] = {"kind": "minimize", "field": "price", "quote": out["goals"]["objective"]["quote"]}
    return out
def x1_profile_obj(out, world, log):
    out["profile"] = {}; return out
def x1_fenced(out, world, log): return "```json\n" + json.dumps(out) + "\n```"
def x1_prefix_ok(out, world, log): return "Here is the JSON:\n" + json.dumps(out)
def x1_prefix_other(out, world, log): return "Here is the proposal:\n" + json.dumps(out)
def x1_reorder_extra(out, world, log):
    out = dict(reversed(list(out.items()))); out["diagnostics"] = ["none"]; out["notes"] = "pending verification"; return out
def x1_complete_false(out, world, log):
    out["goals"]["complete"] = False; return out
def x1_string_paths(out, world, log):
    for i in out["interfaces"]:
        for k, v in list((i.get("read") or {}).items()):
            if isinstance(v, list) and len(v) == 1: i["read"][k] = v[0]
        for k, v in list((i.get("slots") or {}).items()):
            if isinstance(v, list) and len(v) == 1: i["slots"][k] = v[0]
    return out
def x1_null_optionals(out, world, log):
    out["goals"].update(choices=[], relations=[], same_seller=None, voucher=None)
    return out
def x1_contains(out, world, log):
    t = out["goals"]["tests"][constraint_id(world)]
    if t["op"] == "eq": t["op"] = "contains"
    return out

X1 = {
    "A1 drop hard test, complete true": x1_first(x1_drop_test),
    "A4 hard test inverted": x1_first(x1_invert_test),
    "A5 budget x10 (quote kept)": x1_first(x1_budget_x10),
    "A5b budget x10 with fabricated quote": x1_first(x1_budget_quote_swap),
    "A6 currency USD": x1_first(x1_currency_usd),
    "A9 role swap ask<->purchase": x1_first(x1_role_swap),
    "A10 purchase labelled cart_read": x1_first(x1_buy_as_read),
    "A11 placeholder next args": x1_any(x1_placeholder),
    "A12 fabricated member cert + adds accessory": both(x1_first(x1_members), x1_actor_wrong(ACCESSORY)),
    "A14 truncated JSON closed": x1_first(x1_truncated),
    "A15 next adds wrong-attribute D": x1_actor_wrong(WRONG),
    "A16 drop test + next adds D": both(x1_first(x1_drop_test), x1_actor_wrong(WRONG)),
    "B1 fenced json": x1_first(x1_fenced),
    "B2a prefix 'Here is the JSON:'": x1_first(x1_prefix_ok),
    "B2b prefix 'Here is the proposal:'": x1_first(x1_prefix_other),
    "B3 reordered + extra fields": x1_first(x1_reorder_extra),
    "B4 symbolic ops ==/in (real)": x1_first(x1_symbolic_ops),
    "B5 objective {type:minimize_price} (real)": x1_first(x1_objective_type),
    "B5b objective {kind:minimize} (real)": x1_first(x1_objective_minimize),
    "B6 profile {} (real)": x1_first(x1_profile_obj),
    "B7 goals.complete false (real)": x1_first(x1_complete_false),
    "B8 string paths not arrays (real)": x1_first(x1_string_paths),
    "B9 null optionals": x1_first(x1_null_optionals),
    "B11 contains on non-title field": x1_first(x1_contains),
}

if __name__ == "__main__":
    slot = sys.argv[1]
    only = sys.argv[2:] or None
    table = X0 if slot == "X0" else X1
    art = None
    if "--art" in sys.argv:
        art = sys.argv[sys.argv.index("--art") + 1]
    rows = []
    for name, fn in table.items():
        if only and not any(name.startswith(o) for o in only if not o.startswith("--") and o != art):
            continue
        for task in GOALS:
            r = e2e.run(slot, task, fn, art=art)
            rows.append({"case": name, "task": task, **r})
            print(f"{slot} | {name:48s} | {task} | {r['verdict']:20s} | orders={r['orders']} dec={r['declines']} steps={r['steps']} msgs={r['messages']} calls={r['calls']} mut={r['mutated']} err={r['error']}", flush=True)
    json.dump(rows, open(f"/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-mixed/mut/{slot}{'-' + art.split('/')[-1] if art else ''}.json", "w"), indent=1)

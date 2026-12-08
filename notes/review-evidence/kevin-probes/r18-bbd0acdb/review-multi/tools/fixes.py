import copy, json, re, glob
FX = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-multi/fixtures/"
def load(name):
    return json.load(open(glob.glob(FX + name + "*")[0]))
PH = re.compile(r"^\s*(<[^>]*>|\$\w+|\{\{.*\}\})\s*$")
def is_ph(v):
    return v is None or v == "" or (isinstance(v, str) and bool(PH.match(v)))
def f_notes(c):
    c = copy.deepcopy(c); c["notes"] = c.get("unresolved", []); c["unresolved"] = []; c["complete"] = True; return c
def f_kind(c, kind):
    c = copy.deepcopy(c)
    for it in c["items"]: it["kind"] = kind
    return c
def f_qty(c):
    c = copy.deepcopy(c)
    for it in c["items"]:
        q = it.get("quantity")
        if isinstance(q, dict) and type(q.get("value")) is int: it["quantity"] = q["value"]
    return c
def f_ph(c):
    c = copy.deepcopy(c)
    for a in c.get("actions", []):
        a["args"] = {k: v for k, v in (a.get("args") or {}).items() if not is_ph(v)}
    for d in c.get("duties", []) or []:
        act = d.get("action") or {}
        act["args"] = {k: v for k, v in (act.get("args") or {}).items() if not is_ph(v)}
    return c
def f_role(c, tool="settle_trolley", add_tool="put_in_trolley", id_arg="chosen_item_id", qty_arg="how_many"):
    c = copy.deepcopy(c)
    for a in c["actions"]:
        if a["tool"] == tool: a["role"] = "purchase"
    if not any(a["role"] == "cart_add" for a in c["actions"]):
        c["actions"].append({"role": "cart_add", "tool": add_tool, "args": {}, "item": c["items"][0]["key"],
                             "slots": {"id": [id_arg], "sku": [], "quantity": [qty_arg], "lines": [], "message": []}})
    return c
def add_terminal(c, id_arg="chosen_item_id", qty_arg="how_many"):
    """Add purchase+cart_add actions with proper slots (as the honest contract lists them)."""
    c = copy.deepcopy(c)
    item = c["items"][0]["key"]
    have = {a["role"] for a in c["actions"]}
    if "cart_add" not in have:
        c["actions"].append({"role": "cart_add", "tool": "put_in_trolley", "args": {}, "item": item, "slots": {"id": [id_arg], "sku": [], "quantity": [qty_arg], "lines": [], "message": []}})
    if "purchase" not in have:
        c["actions"].append({"role": "purchase", "tool": "settle_trolley", "args": {}, "item": item, "slots": {"id": [], "sku": [], "quantity": [], "lines": [], "message": []}})
    if "decline" not in have:
        c["actions"].append({"role": "decline", "tool": "walk_away", "args": {"reason_note": "Nothing on the shelf meets every requirement."}, "item": item, "slots": {}})
    return c
def f_money_dup(c):
    """Drop money_bounds rows whose quote equals the budget quote (redundant with budget)."""
    c = copy.deepcopy(c)
    bq = (c.get("budget") or {}).get("quote")
    if isinstance(c.get("money_bounds"), list):
        c["money_bounds"] = [r for r in c["money_bounds"] if r.get("quote") != bq]
    return c
def f_basket_pred(c):
    c = copy.deepcopy(c)
    keys = {i["key"] for i in c["items"]}
    c["predicates"] = [p for p in c["predicates"] if p.get("item") in keys]
    return c
def f_plusminus(c, field="power lenses"):
    """Represent the +/- clause as the literal label (catalog-style) instead of numeric bounds with invented unit."""
    c = copy.deepcopy(c)
    item = c["items"][0]["key"]
    c["predicates"] = [p for p in c["predicates"] if "power" not in str(p.get("field")) and "lens_power" not in str(p.get("field"))]
    c["predicates"].append({"key": "power", "item": item, "field": field, "op": "eq", "value": "+/- 6.00", "unit": "", "hard": True,
                            "quote": "the power lenses go up to +/- 6.00"})
    return c
def f_no_cartmode(c):
    c = copy.deepcopy(c)
    for a in c["actions"]:
        if isinstance(a.get("cart"), dict): a["cart"].pop("mode", None); a["cart"].pop("quote", None)
    return c
def f_drop_duties(c, pred=lambda d: True):
    c = copy.deepcopy(c); c["duties"] = [d for d in (c.get("duties") or []) if not pred(d)]; return c
def f_coverage_true(c):
    c = copy.deepcopy(c); c["coverage_complete"] = True; return c
def f_set(c, path, value):
    c = copy.deepcopy(c); cur = c
    for k in path[:-1]: cur = cur[k]
    cur[path[-1]] = value; return c
def f_unit(c, unit="US cents"):
    c = copy.deepcopy(c)
    if isinstance(c.get("budget"), dict): c["budget"]["unit"] = unit
    for a in c.get("actions", []):
        rec = a.get("records")
        if isinstance(rec, dict) and rec.get("unit_literal"): rec["unit_literal"] = unit
    for r in c.get("money_bounds") or []:
        if "unit" in r: r["unit"] = unit
    return c
def f_cart_null(c):
    c = copy.deepcopy(c)
    for a in c.get("actions", []):
        for k in ("cart", "scope", "payable", "records", "slots"):
            if k in a and a[k] is None: a.pop(k)
    return c
def f_drop(c, key):
    c = copy.deepcopy(c); c.pop(key, None); return c

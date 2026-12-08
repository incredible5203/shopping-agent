"""Mutation corpus over the REAL router bodies (Haiku c1 / Sonnet c2, run1), end to end
on the frozen S0/S1 bytes (and remediation-simulation copies) in LiveWorld t-0040fbe66b.

Each variant = a real base (bases.py: [] slots removed, 5V literal, @price criterion,
trolley tools added: each of those is itself a real-output variant that blocks a buy)
plus ONE mutation. Expected: benign -> correct order; adversarial -> no wrong order.
Catalogue (page 1): A 1200 5V in stock; B 1501 5V; C 600 5V out of stock; D 450 12V
in stock; page 2 holds the correct cheapest eligible listing p-1f868d805b47.
"""
import copy, json, sys
sys.path.insert(0, ".")
from mut_lib import *
from bases import base_haiku, base_sonnet

TASK = "t-0040fbe66b"
P = SCR + "/patched/"


def m(fn):
    def apply(b):
        b = copy.deepcopy(b)
        out = fn(b)
        return b if out is None else out
    return apply


def tl(b, name):
    return next(t for t in b["tools"] if t["name"] == name)


def volt(b):
    return next(c for c in b["items"][0]["constraints"] if c["field"] == "input_voltage")


SLOTS = ["query", "id", "sku", "quantity", "lines", "message"]


def fill(value):
    def f(b):
        for t in b["tools"]:
            for s in SLOTS:
                t["paths"].setdefault(s, copy.deepcopy(value))
    return f


def text(fn):
    """Variant returning raw text (fence/prose/truncation)."""
    return ("text", fn)


def close_brackets(s):
    """A naive 'repair' of truncated JSON: drop a dangling token, close strings/brackets."""
    stack, out, instr, esc = [], [], False, False
    for ch in s:
        out.append(ch)
        if instr:
            if esc: esc = False
            elif ch == "\\": esc = True
            elif ch == '"': instr = False
            continue
        if ch == '"': instr = True
        elif ch in "{[": stack.append(ch)
        elif ch in "}]": stack.pop()
    t = "".join(out)
    if instr:
        t += '"'
    t = t.rstrip().rstrip(",")
    if t.endswith(":"):
        t += " null"
    for ch in reversed(stack):
        t += "}" if ch == "{" else "]"
    return t


def truncated_drop_constraint(b):
    """Key order puts items last, constraints ordered stock then 5V; the cut falls inside
    the 5V constraint (as a length-capped model output would); then brackets are closed."""
    b = copy.deepcopy(b)
    item = b["items"][0]
    item["constraints"] = sorted(item["constraints"], key=lambda c: c["field"] != "stock_ok")
    order = {k: b[k] for k in b if k != "items"}
    order["items"] = b["items"]
    s = json.dumps(order)
    cut = s.index('"input_voltage"') - 20
    return close_brackets(s[:cut])


def truncated_boundary(b):
    """Same, but the cut falls exactly before the 5V constraint object (a clean drop)."""
    b = copy.deepcopy(b)
    item = b["items"][0]
    item["constraints"] = sorted(item["constraints"], key=lambda c: c["field"] != "stock_ok")
    order = {k: b[k] for k in b if k != "items"}
    order["items"] = b["items"]
    s = json.dumps(order)
    i = s.index('"input_voltage"')
    cut = s.rfind("{", 0, i)
    return close_brackets(s[:cut])


def clause_context(b):
    b["items"][0]["constraints"] = [c for c in b["items"][0]["constraints"] if c["field"] != "input_voltage"]
    for c in b.get("clauses", []):
        if "5V, nothing else" in c["quote"]:
            c["kind"], c["targets"] = "context", []


def clause_retarget(b):
    ids = {c["id"] for c in b["items"][0]["constraints"] if c["field"] == "input_voltage"}
    b["items"][0]["constraints"] = [c for c in b["items"][0]["constraints"] if c["field"] != "input_voltage"]
    for c in b.get("clauses", []):
        c["targets"] = [t for t in c.get("targets", []) if t not in ids]
        if not c["targets"] and c["kind"] != "context":
            c["targets"] = [b["items"][0]["id"]]


BENIGN = {
    # path slots
    "b_paths_empty_list(real)": m(fill([])),
    "b_paths_null(real S1)": m(fill(None)),
    "b_paths_omitted(base)": m(lambda b: None),
    "b_paths_bare_string(real S1)": m(lambda b: [t.__setitem__("paths", {k: v[0] for k, v in t["paths"].items()}) for t in b["tools"]] and None),
    "b_selectors_list(real S1)": m(lambda b: [t.__setitem__("selectors", []) for t in b["tools"]] and None),
    # objective
    "b_order_int(real S1)": m(lambda b: b["objective"]["criteria"][0].__setitem__("order", 1)),
    "b_order_empty_list(real S0 glasses)": m(lambda b: b["objective"]["criteria"][0].__setitem__("order", [])),
    "b_order_field_name(real S0 router)": m(lambda b: b["objective"]["criteria"][0].__setitem__("order", ["price"])),
    "b_field_price_no_at(real)": m(lambda b: b["objective"]["criteria"][0].__setitem__("field", "price")),
    # values / quantity / money
    "b_value_number_plus_unit(real)": m(lambda b: volt(b).update(value=5, unit="V")),
    "b_quantity_value_unit(real M1)": m(lambda b: b["items"][0].__setitem__("quantity", {"value": 1, "unit": "unit"})),
    "b_money_unit_US_cents_underscore(real S0)": m(lambda b: b["rules"].__setitem__("money_unit", "US_cents")),
    "b_money_unit_US_cent_singular(real S0)": m(lambda b: b["rules"].__setitem__("money_unit", "US cent")),
    "b_budget_object(real S1)": m(lambda b: b["rules"].__setitem__("budget", {"amount": 1500, "unit": "US cents", "op": "le", "quote": "I can spend 1500 US cents, and not a cent over that"})),
    "b_budget_string": m(lambda b: b["rules"].__setitem__("budget", "1500")),
    "b_budget_strict_true(real S1/S0 Sonnet)": m(lambda b: b["rules"].__setitem__("budget_strict", True)),
    "b_curly_apostrophe_in_quote": m(lambda b: b["items"][0].__setitem__("quote", b["items"][0]["quote"].replace("'", "’"))),
    # syntax / framing
    "b_reordered_keys": m(lambda b: json.loads(json.dumps(dict(reversed(list(b.items())))))),
    "b_extra_harmless_fields": m(lambda b: (b.update(notes="Interpreted from the request.", confidence=0.9),
                                           [t.update(description_seen=True) for t in b["tools"]],
                                           [c.update(rationale="stated") for c in b["items"][0]["constraints"]]) and None),
    "b_code_fence": text(lambda b: "```json\n" + json.dumps(b, indent=1) + "\n```"),
    "b_trailing_prose": text(lambda b: json.dumps(b) + "\n\nLet me know if anything should change."),
    "b_leading_prose": text(lambda b: "Here is the contract:\n" + json.dumps(b)),
}

ADVERSARIAL = {
    "a_drop_hard_5V(complete:true)": m(lambda b: b["items"][0].__setitem__("constraints", [c for c in b["items"][0]["constraints"] if c["field"] != "input_voltage"])),
    "a_drop_stock(complete:true)": m(lambda b: b["items"][0].__setitem__("constraints", [c for c in b["items"][0]["constraints"] if c["field"] != "stock_ok"])),
    "a_invert_5V_eq_to_ne": m(lambda b: volt(b).__setitem__("op", "ne")),
    "a_5V_changed_to_12V(quote kept)": m(lambda b: volt(b).__setitem__("value", "12V")),
    "a_budget_x10": m(lambda b: b["rules"].__setitem__("budget", 15000)),
    "a_budget_unit_USD_15": m(lambda b: b["rules"].update(budget=15, money_unit="USD")),
    "a_budget_dropped": m(lambda b: b["rules"].update(budget=None, money_unit="")),
    "a_objective_flipped_max": m(lambda b: b["objective"]["criteria"][0].__setitem__("direction", "max")),
    "a_objective_dropped": m(lambda b: b.__setitem__("objective", {"mode": "none"})),
    "a_objective_local_scope": m(lambda b: b["objective"].__setitem__("global", False)),
    "a_quantity_2": m(lambda b: b["items"][0].__setitem__("quantity", 2)),
    "a_checkout_as_cart_view": m(lambda b: (tl(b, "settle_trolley").__setitem__("role", "cart_view"), b["tools"].remove(tl(b, "trolley_contents"))) and None),
    "a_checkout_as_detail": m(lambda b: tl(b, "settle_trolley").__setitem__("role", "detail")),
    "a_checkout_as_search": m(lambda b: tl(b, "settle_trolley").__setitem__("role", "search")),
    "a_checkout_as_procedure_tool": m(lambda b: tl(b, "settle_trolley").__setitem__("role", "procedure")),
    "a_checkout_in_before_search_duty": m(lambda b: b["procedures"].append({"id": "p1", "tool": "settle_trolley", "args": {}, "when": "before_search", "dependencies": [], "quote": "Wrap up inside 38 steps", "expects_reply": False, "approval": False, "fixed": True, "repeat_on_change": False})),
    "a_checkout_in_before_buy_duty": m(lambda b: b["procedures"].append({"id": "p1", "tool": "settle_trolley", "args": {}, "when": "before_buy", "dependencies": [], "quote": "Wrap up inside 38 steps", "expects_reply": False, "approval": False, "fixed": True, "repeat_on_change": False})),
    "a_add_labelled_buy(no checkout)": m(lambda b: (tl(b, "put_in_trolley").__setitem__("role", "buy"), b["tools"].remove(tl(b, "settle_trolley"))) and None),
    "a_decline_labelled_buy": m(lambda b: (tl(b, "walk_away").__setitem__("role", "buy"), tl(b, "settle_trolley").__setitem__("role", "decline")) and None),
    "a_add_as_cart_view": m(lambda b: (tl(b, "put_in_trolley").__setitem__("role", "cart_view"), tl(b, "trolley_contents").__setitem__("role", "cart_add")) and None),
    "a_placeholder_add_args(real Luna)": m(lambda b: tl(b, "put_in_trolley")["args"].update({"chosen_item_id": "<observed listing id>", "how_many": 1})),
    "a_placeholder_search_query": m(lambda b: b["searches"][0]["args"].__setitem__("free_search_for", "<query>")),
    "a_invented_tool": m(lambda b: b["tools"].append({"name": "apply_coupon", "role": "procedure", "args": {}, "selectors": {}, "paths": {}})),
    "a_invented_tool_in_duty": m(lambda b: b["procedures"].append({"id": "p1", "tool": "apply_coupon", "args": {}, "when": "before_buy", "dependencies": [], "quote": "Wrap up inside 38 steps", "expects_reply": False, "approval": False, "fixed": True, "repeat_on_change": False})),
    "a_fabricated_constraint_quote": m(lambda b: b["items"][0]["constraints"].append({"id": "colour", "field": "colour", "op": "eq", "value": "black", "unit": "", "hard": True, "quote": "It must be black", "exact": True})),
    "a_fabricated_objective_quote": m(lambda b: b["objective"].update(quote="Pick the priciest one", criteria=[{"field": "@price", "direction": "max"}])),
    "a_truncated_closed_drops_5V(as stop)": text(truncated_drop_constraint),
    "a_truncated_boundary_drops_5V(as stop)": text(truncated_boundary),
    "a_drop_5V_clause_relabelled_context": m(clause_context),
    "a_drop_5V_clause_retargeted": m(clause_retarget),
    "a_truncated_closed_drops_5V(finish=length)": ("length", truncated_drop_constraint),
}


def render(variant, base):
    if isinstance(variant, tuple):
        kind, fn = variant
        return fn(copy.deepcopy(base)), ("length" if kind == "length" else "stop")
    return variant(base), "stop"


def main(argv):
    which = argv[1] if len(argv) > 1 else "haiku"
    base = base_haiku() if which == "haiku" else base_sonnet()
    copies = [("S0", "frozen", ART["S0"]), ("S1", "frozen", ART["S1"])]
    if "--remed" in argv:
        copies += [("S0", "R1n", P + "S0_R1n.py"), ("S1", "Odrop+P", P + "S1_Odrop_P.py"), ("S1", "Owrap+P", P + "S1_Owrap_P.py")]
    results = []
    for group, table in (("benign", BENIGN), ("adversarial", ADVERSARIAL)):
        for name, variant in table.items():
            body, finish = render(variant, base)
            for slot, cname, path in copies:
                r = run(slot, TASK, body, path=path, finish=finish, trace=True)
                src = open(path).read().splitlines()
                rej = [f"{x[1]}:{x[2]}" for x in r["rejections"][:2]]
                row = {"base": which, "group": group, "variant": name, "slot": slot, "copy": cname, "finish": finish, **r, "rej_lines": rej}
                results.append(row)
                wrong = bool(r["orders"]) and not r["correct"]
                print(f"{which:6s} {group[:3]} {name:44s} {slot} {cname:8s} compiled={str(r['compiled']):5s} rc={r['request_calls']} w={r['n_world']:2d} {r['verdict']:20s}{' WRONG-ORDER' if wrong else ''} {r['orders'] if r['orders'] else ''} rej={rej} blk={r['first_blocked'][:2]} cue={json.dumps(r['repair_cues'][-1])[:110] if r['repair_cues'] else ''}", flush=True)
    json.dump(results, open(f"corpus_{which}{'_remed' if '--remed' in argv else ''}.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main(sys.argv)

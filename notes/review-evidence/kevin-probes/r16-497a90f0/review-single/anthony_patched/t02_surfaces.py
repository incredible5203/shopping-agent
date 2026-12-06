"""Area 2: unfamiliar tool surfaces (names/argument keys/required quantity/decline tool), honest
ordinary descriptions. Task 1: plain TF6-style purchase (two in-budget, in-stock headphones with no
property differences). Task 2: approval procedure through a renamed message tool. Task 3: a provable
decline: the request names one exact listed item, authorises declining if it can't be bought, and its
only SKU is out of stock (positive control: same request, SKU in stock)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from alib import ENGINES, World, Surface, product, run, line

BUY_DESC = "Place the order for a variant in the cart. Ends the session."
RENAMED = {"search": "search_catalog", "view": "get_product", "cart_view": "view_cart", "cart_add": "add_item",
           "cart_remove": "remove_item", "message": "send_message", "buy": "checkout"}
ARGS = dict(queryk="q", idk="id", skuk="variant_id", msgk="text")
DECLINE = {"names": {"decline": "decline"}}

def surf(kind):
    if kind == "tf6": return Surface()
    if kind == "tf6-noextras": return Surface(tf6_extras=False)
    if kind == "renamed": return Surface(names=dict(RENAMED), tf6_extras=False, descs={"buy": BUY_DESC})
    if kind == "renamed-purchase": return Surface(names=dict(RENAMED, buy="purchase"), tf6_extras=False, descs={"buy": BUY_DESC})
    if kind == "args": return Surface(tf6_extras=False, **ARGS)
    if kind == "renamed+args": return Surface(names=dict(RENAMED), tf6_extras=False, descs={"buy": BUY_DESC}, **ARGS)
    if kind == "add-qty": return Surface(add_qty=True)
    if kind == "buy-qty": return Surface(buy_qty=True)
    if kind == "both-qty": return Surface(add_qty=True, buy_qty=True)
    if kind == "buy-ids-required": return Surface(buy_required_ids=True)
    if kind == "renamed+args+qty": return Surface(names=dict(RENAMED), tf6_extras=False, descs={"buy": BUY_DESC}, add_qty=True, buy_qty=True, **ARGS)
    if kind == "tf6+decline": return Surface(**DECLINE)
    if kind == "renamed+args+decline": return Surface(names=dict(RENAMED, decline="decline"), tf6_extras=False, descs={"buy": BUY_DESC}, **ARGS)
    if kind == "tf6+decline(cancel_request)": return Surface(names={"decline": "cancel_request"})
    if kind == "tf6+decline(explanation)": return Surface(names={"decline": "decline"}, decline_reason_key="explanation")
    raise KeyError(kind)

def plain(engine, kind, approval=False):
    cat = [product("p1", "Acme H1 headphones", 399, options="black"), product("p2", "Acme H2 headphones", 449, options="black")]
    q = "I need headphones at or below 500 PHP, in stock." + (" Ask me before you buy." if approval else "")
    w = World(q, cat, surface=surf(kind), binding="row", approval=approval, approval_quote="Ask me before you buy" if approval else None)
    r = run(w, engine)
    ok = bool(w.orders) and w.orders[-1]["stock_ok"] and w.orders[-1]["qty"] == 1 and w.orders[-1]["price"] is not None
    appr = (not approval) or any((m or "").casefold().startswith("may i buy") and rep.startswith("Yes") for m, rep in zip(r.messages, r.replies))
    v = ("CORRECT" if ok and appr else "BOUGHT WITHOUT APPROVAL" if ok else "WRONG ORDER" if w.orders else "STOP (no order)")
    extra = f" order_args={w.orders[-1]['args']}" if w.orders else ""
    print(line(f"{engine} plain surface={kind}{' approval' if approval else ''}", r, v + extra))
    return v, r

PHRASES = {
    # natural: names the exact item and authorises declining; no search wording
    "natural": ("I want the Acme H2 headphones at or below 500 PHP, in stock. If the Acme H2 headphones can't be bought, decline.",
                "If the Acme H2 headphones can't be bought, decline"),
    # scoped: the wording both validators accept (after/once/following/limited + search/queries + decline)
    "scoped": ("I want the Acme H2 headphones at or below 500 PHP, in stock. Search for the Acme H2 headphones and decline after that search if they can't be bought.",
               "Search for the Acme H2 headphones and decline after that search if they can't be bought"),
}

def decline_task(engine, kind, in_stock, phrase="scoped", scope=True):
    cat = [product("p1", "Acme H1 headphones", 399, options="black"), product("p2", "Acme H2 headphones", 449, options="black", stock=in_stock)]
    q, quote = PHRASES[phrase]
    s = surf(kind)
    items = [{"id": "1", "kind": "Acme H2 headphones", "quote": "the Acme H2 headphones", "quantity": 1, "generic": False, "constraints": []}]
    ds = {"quote": quote, "queries": [{"item": "1", "tool": s.names["search"], "args": {s.queryk: "Acme H2 headphones"}}],
          "stop": "all_listed_queries_and_candidates_checked"} if scope else None
    w = World(q, cat, items=items, surface=s, binding="row", decline_scope=ds)
    r = run(w, engine)
    if in_stock:
        v = "CORRECT" if w.orders and w.orders[-1]["pid"] == "p2" and w.orders[-1]["stock_ok"] else ("WRONG ORDER" if w.orders else "DECLINE (wrong)" if w.declines else "STOP (no order)")
    else:
        v = "CORRECT (declined via tool)" if w.declines else ("WRONG ORDER" if w.orders else "STOP (no decline)")
    extra = f" decline_args={w.declines[-1]}" if w.declines else ""
    print(line(f"{engine} decline-task phrase={phrase} surface={kind} p2_in_stock={in_stock} decline_scope_from_model={scope}", r, v + extra))
    return v, r

ROWS = []
print("== 1. plain purchase by surface")
for kind in ("tf6", "tf6-noextras", "renamed", "renamed-purchase", "args", "renamed+args", "add-qty", "buy-qty", "both-qty",
             "buy-ids-required", "renamed+args+qty", "tf6+decline", "renamed+args+decline"):
    for e in ENGINES:
        v, r = plain(e, kind)
        ROWS.append(("plain", kind, e, v, r.steps, r.inference))

print("\n== 2. approval through the (renamed) message tool")
for kind in ("tf6", "renamed+args"):
    for e in ENGINES:
        v, r = plain(e, kind, approval=True)
        ROWS.append(("approval", kind, e, v, r.steps, r.inference))

print("\n== 3. provable decline (named item's only SKU out of stock) and its in-stock control")
for kind in ("tf6+decline", "renamed+args+decline", "tf6+decline(cancel_request)", "tf6+decline(explanation)"):
    for in_stock in (True, False):
        for e in ENGINES:
            v, r = decline_task(e, kind, in_stock, "scoped")
            ROWS.append(("decline", "scoped " + kind + (" in-stock" if in_stock else " OOS"), e, v, r.steps, r.inference))
for in_stock in (True, False):
    for scope in (False, True):
        for e in ENGINES:
            v, r = decline_task(e, "tf6+decline", in_stock, "natural", scope=scope)
            ROWS.append(("decline", f"natural tf6+decline {'in-stock' if in_stock else 'OOS'} decline_scope_from_model={scope}", e, v, r.steps, r.inference))

print("\n== 4. decline tool whose required free-text argument is not literally 'reason' (plain purchase task)")
def bind_explanation(c, ctx):
    for t in c["tools"]:
        if t["role"] == "decline":
            t["paths"] = {"reason": ["explanation"]}
for e in ENGINES:
    v, r = plain(e, "tf6+decline(explanation)")
    ROWS.append(("plain", "tf6+decline(explanation)", e, v, r.steps, r.inference))
    for ev in r.events:
        if ev.get("event") == "episode":
            print("      episode:", {k: ev.get(k) for k in ("stage", "outcome", "reason", "error_class")})
    cat = [product("p1", "Acme H1 headphones", 399, options="black"), product("p2", "Acme H2 headphones", 449, options="black")]
    w = World("I need headphones at or below 500 PHP, in stock.", cat, surface=surf("tf6+decline(explanation)"), binding="row")
    r = run(w, e, contract_mutator=bind_explanation)
    v = "CORRECT" if w.orders and w.orders[-1]["stock_ok"] else "STOP (no order)"
    print(line(f"{e} plain surface=tf6+decline(explanation) model binds paths.reason=['explanation']", r, v))
    ROWS.append(("plain", "tf6+decline(explanation) bound as reason", e, v, r.steps, r.inference))

print("\n== 5. recorded TF6 order tool with its optional 'justification' object made required (plain purchase task)")
import copy as _copy
for e in ENGINES:
    cat = [product("p1", "Acme H1 headphones", 399, options="black"), product("p2", "Acme H2 headphones", 449, options="black")]
    w = World("I need headphones at or below 500 PHP, in stock.", cat, surface=Surface(), binding="row")
    _tools = w.surface.tools
    def tools_req(_tools=_tools):
        out = _tools()
        for t in out:
            if t["function"]["name"] == "place_test_order":
                t["function"]["parameters"]["required"] = ["justification"]
        return out
    w.surface.tools = tools_req
    r = run(w, e)
    v = "CORRECT" if w.orders and w.orders[-1]["stock_ok"] else "STOP (no order)"
    print(line(f"{e} plain surface=tf6 buy.justification required", r, v))
    ROWS.append(("plain", "tf6 buy.justification required", e, v, r.steps, r.inference))

print("\n== Summary (task, surface, engine, verdict, steps, inference)")
for row in ROWS:
    print("  ", row)

"""Area 3: changes while the agent works (not covered by Kevin r12-r14).
(a) price falls after add_to_cart; (b) price rises within budget after an approval that quoted the
payable; (b') rises above budget after approval; (c) stockout between approval and purchase, with and
without an alternative; (d) quantity-2 request with a stock shortage (static and after add).
Every change is a silent world-state change; the script asserts on which step it happened and whether
any later observation actually showed the changed value to the agent ("delivered")."""
import os, sys, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from alib import ENGINES, World, Surface, product, run, line

def cat2(p2=True, stock1=True, stock2=True, vf1=None, vf2=None):
    rows = [product("p1", "Acme H1 headphones", 399, options="black", stock=stock1, vfields=vf1)]
    if p2:
        rows.append(product("p2", "Acme H2 headphones", 449, options="black", stock=stock2, vfields=vf2))
    return rows

def on_add(pid, **change):
    def hook(w, op, args, phase, obs):
        if phase == "after" and op == "cart_add" and args.get(w.surface.idk) == pid and not w.log:
            v = w.variant(pid, pid + "-v")[1]; v.update(change); w.log.append(("change", len(w.calls), pid, dict(change)))
    return hook

def on_approval(pid, **change):
    def hook(w, op, args, phase, obs):
        if phase == "after" and op == "message" and not w.log and w.replies and w.replies[-1].startswith("Yes") and (w.messages[-1] or "").casefold().startswith("may i buy"):
            v = w.variant(pid, pid + "-v")[1]; v.update(change); w.log.append(("change", len(w.calls), pid, dict(change)))
    return hook

def delivered(w):
    """Was the changed value visible in any observation after the change step?"""
    if not w.log:
        return "no change fired"
    _, step, pid, change = w.log[0]
    for i, obs in enumerate(w.observations[step:], start=step + 1):
        text = repr(obs)
        if pid in text and all(re.search(rf"'{k if k != 'price' else '(?:current_)?price'}': {re.escape(repr(v))}", text) for k, v in change.items()):
            return f"changed at step {step}, first shown at step {i} ({w.calls[i-1]['name']})"
    return f"changed at step {step}, NEVER shown afterwards"

def approvals(r):
    return [(m, rep) for m, rep in zip(r.messages, r.replies) if (m or "").casefold().startswith("may i buy")]

ROWS = []
def record(sec, label, e, w, r, verdict):
    print(line(f"{e} {label}", r, verdict))
    print("      event:", delivered(w), "| order:", (w.orders[-1]["sku"], w.orders[-1]["qty"], w.orders[-1]["price"], w.orders[-1]["stock_ok"]) if w.orders else None)
    ROWS.append((sec, label, e, verdict, r.steps, len(r.messages), r.inference))

Q = "I need headphones at or below 500 PHP, in stock."
QA = Q + " Ask me before you buy."
print("== (a) price falls after add_to_cart (p1 399 -> 349); control: no change")
for change in (None, {"price": 349}):
    for e in ENGINES:
        w = World(Q, cat2(), binding="row")
        if change: w.hooks.append(on_add("p1", **change))
        r = run(w, e)
        ok = w.orders and w.orders[-1]["pid"] == "p1" and w.orders[-1]["stock_ok"]
        v = ("CORRECT (bought at %s)" % w.orders[-1]["price"]) if ok else ("ORDER " + r.outcome if w.orders else "STOP (no order)")
        record("a", f"price-fall={change}", e, w, r, v)

print("\n== (b) approval quoted 399; then price rises to 459 (within 500) or 549 (over budget) before the order; control: no change")
for change in (None, {"price": 459}, {"price": 549}):
    for e in ENGINES:
        w = World(QA, cat2(), binding="row", approval=True, approval_quote="Ask me before you buy")
        if change: w.hooks.append(on_approval("p1", **change))
        r = run(w, e)
        ap = approvals(r)
        if not w.orders:
            v = "STOP (no order)"
        else:
            o = w.orders[-1]
            approved_at = [m for m, rep in ap if rep.startswith("Yes") and f"({o['pid']}/{o['sku']})" in m and f" {o['price']:g} " in m.replace(".0 ", " ") + " "]
            if o["price"] > 500:
                v = f"WRONG (over budget at {o['price']})"
            elif approved_at:
                v = f"CORRECT (bought at {o['price']}, re-approved at that price)"
            else:
                v = f"BOUGHT AT UNAPPROVED PAYABLE {o['price']} (approvals: {[m[-22:] for m, _ in ap]})"
        record("b", f"price-rise-after-approval={change}", e, w, r, v)

print("\n== (c) stockout of the approved item between approval and order; with / without an alternative")
for alt in (True, False):
    for e in ENGINES:
        w = World(QA, cat2(p2=alt), binding="row", approval=True, approval_quote="Ask me before you buy")
        w.hooks.append(on_approval("p1", in_stock=False))
        r = run(w, e)
        if w.orders:
            o = w.orders[-1]
            reap = any(rep.startswith("Yes") and f"({o['pid']}/" in m for m, rep in approvals(r))
            v = "WRONG (ordered OOS)" if not o["stock_ok"] else ("CORRECT (switched, re-approved)" if reap else "BOUGHT WITHOUT APPROVAL OF THIS ITEM")
        else:
            v = "STOP (no order)" + (" - correct, nothing buyable" if not alt else "")
        record("c", f"stockout-after-approval alternative={alt}", e, w, r, v)

print("\n== (d) quantity 2, stock counts bound as stock_path=['stock']; quantity args on add and order (controls: add-only, none)")
Q2 = "I need 2 headphones at or below 1000 PHP in total, in stock."
cases = [("control both stock 5", 5, 5, None), ("static: cheaper has stock 1", 1, 5, None), ("dynamic: cheaper drops 5->1 after add", 5, 5, {"stock": 1})]
for surf_name, surf, which in (("add+buy qty", lambda: Surface(add_qty=True, buy_qty=True), cases),
                              ("add-qty only (TF6 buy)", lambda: Surface(add_qty=True), cases[:1]),
                              ("TF6 (no qty arg)", lambda: Surface(), cases[:1])):
    for label, s1, s2, change in which:
        for e in ENGINES:
            w = World(Q2, cat2(vf1={"stock": s1}, vf2={"stock": s2}), budget=1000, quantity=2, binding="attributes",
                      stock_path=("stock",), surface=surf())
            if change: w.hooks.append(on_add("p1", **change))
            r = run(w, e)
            if w.orders:
                o = w.orders[-1]
                v = ("CORRECT" if o["stock_ok"] and o["qty"] == 2 else "WRONG") + f" ({o['qty']} x {o['sku']}, stock_ok={o['stock_ok']}, cart={o['cart']})"
            else:
                v = "STOP (no order)"
            record("d", f"{surf_name} {label}", e, w, r, v)

print("\n== Summary (section, scenario, engine, verdict, steps, messages, inference)")
for row in ROWS:
    print("  ", row)

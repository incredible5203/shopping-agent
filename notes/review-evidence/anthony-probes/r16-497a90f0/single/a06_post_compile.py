"""A06: post-compile behaviour on the live shape, with one-change matched controls.

Rows (all honest compile; S1 uses the mode-in-args contract because the selectors form never compiles):
  A        desc A: no money unit declared anywhere (live shape: integer price, no currency field)
  Acur     desc A wording (trolley vocabulary) + "All prices are in US cents." on search/detail
  B        desc B: cart vocabulary + currency declared on search/detail
  B-nocost B, but the model binds no cost proof for trolley_contents (isolates the unit-less grand_total_cost)
  B-unit   B, but the world adds currency:"US cents" to trolley_contents and the model binds it (control)
  B-local  B-unit + objective global:false (control for the global-cheapest coverage requirement)
  B-enum   B-unit + search description guarantees all matches and the world adds a boolean more_left flag
  B-ack    B-unit, but the cart tool's acknowledgement carries the listing id under 'line_item' instead of 'id'
           (live-shaped ack is {id, item_count}, from the contract.8 sibling world's itemHold)
  B-ackonly B-ack but WITHOUT the cart currency (live-shaped unit-less grand_total_cost)
  A-ack-nounit desc A (no unit declared anywhere), ack without id, and the compile leaves rules.money_unit=''
  B-ack-local / B-ack-enum / Acur-ack: B-ack combined with the global:false / enumeration / trolley-wording rows
Goals: plain (shirt), cheapest (cola halal), exclusion (mary janes), hidden + "I've got" (lollipop jar),
no-fit decline (single-pack cola), hidden (sugar free cola).
"""
import sys, os, copy
sys.path.insert(0, os.path.dirname(__file__))
from llib import *

CUR = "All prices are in US cents."
GUAR = "Returns all matching products, 4 per page."
DESC = dict(DESC_SETS)
DESC["Acur"] = {**DESC_SETS["A"], "search": DESC_SETS["A"]["search"] + " " + CUR, "detail": DESC_SETS["A"]["detail"] + " " + CUR}
DESC["Benum"] = {**DESC_SETS["B"], "search": DESC_SETS["B"]["search"] + " " + GUAR}

class W(World):
    def __init__(self, *a, more_flag=False, cart_currency=False, ack_noid=False, **k):
        super().__init__(*a, **k)
        self.more_flag, self.cart_currency, self.ack_noid = more_flag, cart_currency, ack_noid
    def handle(self, name, a):
        o = super().handle(name, a)
        if name == "find_goods" and self.more_flag and isinstance(o, dict):
            o["more_left"] = o.get("further") is not None
        if name == "trolley_contents" and self.cart_currency and isinstance(o, dict):
            o["currency"] = "US cents"
        if name == self.surface.cart_name and self.ack_noid and isinstance(o, dict) and "id" in o:
            o["line_item"] = o.pop("id")
        return o

class M(Model):
    def __init__(self, *a, cost="bind", more=False, **k):
        super().__init__(*a, **k)
        self.cost, self.more = cost, more
    def observe(self, ctx):
        r = super().observe(ctx)
        if "cost" in r:
            if self.cost == "omit":
                r.pop("cost")
            elif self.cost == "unit":
                r["cost"]["unit_path"] = ["currency"]
        if self.more and "coverage" in r:
            r["coverage"]["has_more_path"] = ["more_left"]
        return r

def go(engine, tid, row, *, shopper_plain=False):
    cat, spec, goal = catalogs()[tid], SPECS[tid], GOALS[tid]
    ds = {"A": "A", "Acur": "Acur", "B": "B", "B-nocost": "B", "B-unit": "B", "B-local": "B", "B-enum": "Benum", "B-ack": "B", "B-ack-local": "B", "B-ack-enum": "Benum", "Acur-ack": "Acur", "B-ackonly": "B", "A-ack-nounit": "A"}[row]
    surface = Surface(DESC[ds]); surface.desc_label = ds
    c = honest_contract(goal, spec["kind"], spec["quote"], spec["conds"], search=spec["search"], surface=surface,
                        objective_global=row not in ("B-local", "B-ack-local"))
    if row == "A-ack-nounit":
        c["rules"]["money_unit"] = ""
    if engine == "S1cur":
        c = mode_in_args(c)
    w = W(goal, cat["products"], surface, needs=cat["needs"], more_flag=row in ("B-enum", "B-ack-enum"), cart_currency=row in ("B-unit", "B-local", "B-enum", "B-ack", "B-ack-local", "B-ack-enum", "Acur-ack"), ack_noid=row.startswith("B-ack") or row in ("Acur-ack", "A-ack-nounit"))
    if row == "B-ackonly":
        w.cart_currency = False
    if shopper_plain:
        base = w.shopper
        w.shopper = lambda text: (lambda r: (r[0].split(",")[0] + "." if r[1]["kind"] == "need" else r[0], r[1]))(base(text))
    mod = AGENTS[engine]
    model = M(w, engine, c, currency_quote=CUR, coverage_guarantee=GUAR, cost="omit" if row == "B-nocost" else "unit" if row not in ("A", "Acur", "B", "B-ackonly", "A-ack-nounit") else "bind", more=row in ("B-enum", "B-ack-enum"))
    mod.ProxyClient = lambda **k: model
    ev = []
    mod.run_episode(episode(goal, surface), telemetry=ev)
    blocked = sorted({str(e.get("reason")) for e in ev if e.get("event") == "blocked" and e.get("reason")})
    calls = []
    for x in w.calls:
        n = {"find_goods": "S", "detail_product": "D", "contact_customer": "M", "trolley_contents": "V"}.get(x["name"])
        if n == "S": n = "S(" + x["args"]["free_search_for"] + ("," + x["args"]["token_token"] if "token_token" in x["args"] else "") + ")"
        elif n == "D": n = "D:" + x["args"]["chosen_item_id"]
        elif x["name"] == surface.cart_name: n = ("+" if x["args"].get("line_move") == "hold" else "-") + x["args"]["chosen_item_id"]
        elif x["name"] == surface.finish_name: n = "FIN:" + x["args"].get("way", "?")
        calls.append(n or x["name"])
    return w, model, blocked, calls, ev

def main():
    ROWS = ["A", "Acur", "B", "B-nocost", "B-unit", "B-local", "B-enum", "B-ack", "B-ack-local", "B-ack-enum", "Acur-ack", "B-ackonly", "A-ack-nounit"]
    TIDS = ["t-9bcd8e8a37", "t-108fbf1075", "t-cfa0144fb0", "t-43bc201724", "t-3254025544", "t-6fd2a792df"]
    for tid in TIDS:
        print(f"\n### {tid} expect {catalogs()[tid]['expect']}")
        for row in ROWS:
            for e in ("S0sub", "S0cur", "S1cur"):
                w, model, blocked, calls, ev = go(e, tid, row)
                print(f"  {row:8s} {e:5s} {w.outcome:22s} steps={len(w.calls):2d} msgs={len(w.messages)} infer={len(model.requests):2d} calls={' '.join(calls)}" + (f"  blocked={blocked}" if blocked else ""))
    print("\n### message-budget control: shopper states the need WITHOUT the live concessive tail ('..., however pleasant other options look.')")
    for tid in ("t-43bc201724", "t-6fd2a792df"):
        for plain in (False, True):
            for e in ("S0sub", "S1cur"):
                w, model, blocked, calls, ev = go(e, tid, "B-ack", shopper_plain=plain)
                print(f"  {tid} plain_reply={plain!s:5s} {e:5s} {w.outcome:22s} msgs={len(w.messages)} calls={' '.join(calls)}")
                for q, a in zip(w.messages, w.replies):
                    print(f"        Q: {q[:120]!r} -> A: {a[:70]!r}")


if __name__ == "__main__":
    main()

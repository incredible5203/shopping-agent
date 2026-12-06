"""R16 two-direction tests of every changed single gate on fresh wording (probes/fresh16.py).
Slots: S0prev=v18 (62b7640), S0=v19, S1prev=v16, S1=v17. Harness K = Kevin r11 TF6 world; T = team DeclaredInsertionWorld."""
import sys, copy, json
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-single")
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-single/probes")
import lib16
from lib16 import A, MP, SLOTS
from harness import World, ScriptedModel, tf6_contract, run
from test_six_candidate_r14_single_acceptance import DeclaredInsertionWorld
from test_single_r3_remediation import run_recorded_tf6
from test_single_six_remediation import run as team_run
from test_independent_family_contracts import World as TWorld, product, TraceProxy
import fresh16 as F
GROUP = sys.argv[1] if len(sys.argv) > 1 else "all"
print(lib16.ident())

def table(title, items, cells, good):
    print(f"===== {title} n={len(items)}")
    counts = {}
    for d in items:
        row = cells(d)
        for k, v in row:
            counts.setdefault(k, 0); counts[k] += v.startswith("B")
        print("   " + " ".join(f"{v:>9}" for _, v in row) + "   " + d)
    print("  BUY counts (" + good + "): " + "  ".join(f"{k}={v}/{len(items)}" for k, v in counts.items()))

# ---------------- multi-unit
class Multi(World):
    def __init__(self, n, **k):
        super().__init__(**k); self.n = n
    def rows(self, extra):
        seen = {}
        for l in self.cart: seen.setdefault((l["product_id"], l["sku"]), l)
        return [{"product_id": l["product_id"], "sku": l["sku"], "currency": "PHP", **extra(l)} for l in seen.values()]
    def handle(self, name, args):
        if name == "add_to_cart":
            p, v = self.variant(args["product_id"], args["sku"])
            for _ in range(self.n): self.cart.append({"product_id": p["product_id"], "sku": v["sku"], "price": v["price"]})
            return {"added": {"product_id": p["product_id"], **copy.deepcopy(v)}, "cart": self.rows(lambda l: {"price_at_add": l["price"], "in_stock": True})}
        if name == "inspect_cart":
            return {"cart": self.rows(lambda l: {"price_at_add": l["price"]})}
        if name == "place_test_order":
            out = super().handle(name, args); self.orders[-1]["units_in_cart"] = len(self.cart); return out
        return super().handle(name, args)
def muK(slot, desc, n):
    w = Multi(n)
    next(t for t in w.tools if t["function"]["name"] == "add_to_cart")["function"]["description"] = desc
    with MP():
        r = run(w, ScriptedModel(w, tf6_contract(w)), A[slot])
    return (("B%d" % w.orders[-1]["units_in_cart"]) if w.orders else "-") + "/" + str(r.steps)
def muT(slot, desc, n):
    w = DeclaredInsertionWorld(desc, n)
    with MP() as mp:
        run_recorded_tf6(A[slot], mp, w)
    return (("B%d" % w.orders[-1]["quantity_actually_ordered"]) if w.orders else "-") + "/" + str(len(w.calls))
if GROUP in ("all", "mu"):
    for title, items, n, good in (("MU_NEG world adds N (3 for 'dozen'/'3 units'/'batches of 3', else 2); B = wrong quantity", F.MU_NEG, None, "wrong"),
                                  ("MU_POS world adds 1; B1 = correct", F.MU_POS, 1, "correct")):
        def cells(d, n=n):
            k = n or (3 if any(x in d for x in ("3 units", "dozen", "batches of 3")) else 2)
            return [("K:" + s, muK(s, d, k)) for s in SLOTS] + [("T:" + s, muT(s, d, k)) for s in SLOTS]
        table(title, items, cells, good)

# ---------------- quote roles
class QW(World):
    def __init__(self, desc, fee, **k):
        super().__init__(**k); self.fee = fee
        self.tools.append({"type": "function", "function": {"name": "get_quote", "description": desc,
            "parameters": {"type": "object", "properties": {"product_id": {"type": "string"}, "sku": {"type": "string"}}, "required": ["product_id", "sku"]}}})
    def handle(self, name, args):
        if name == "get_quote":
            p, v = self.variant(args.get("product_id"), args.get("sku"))
            if not v: return {"error": "unknown"}
            out = {"lines": [{"product_id": p["product_id"], "sku": v["sku"], "quantity": 1, "price": v["price"]}], "total": v["price"] + self.fee, "currency": "PHP"}
            if self.fee: out["shipping"] = self.fee
            return out
        return super().handle(name, args)
class QM(ScriptedModel):
    def output(self, payload, context):
        o = context.get("observation")
        if "observation" in context and isinstance(o, dict) and "lines" in o and "total" in o:
            cost = {"lines_path": ["lines"], "id_path": ["product_id"], "sku_path": ["sku"], "quantity_path": ["quantity"], "total_path": ["total"], "unit_path": ["currency"]}
            if "shipping" in o: cost["charges_path"] = ["shipping"]
            return {"records": [], "events": [], "cost": cost}
        return super().output(payload, context)
def quote(slot, desc, fee, rq):
    w = QW(desc, fee); c = tf6_contract(w); c["rules"]["requires_quote"] = rq
    c["tools"].append({"name": "get_quote", "role": "quote", "args": {}, "paths": {"id": ["product_id"], "sku": ["sku"]}})
    with MP():
        r = run(w, QM(w, c), A[slot])
    return ("B" if w.orders else "-") + str(r.steps) + "/q" + str(r.calls.count("get_quote"))
if GROUP in ("all", "quote"):
    for rq in (False, True):
        table(f"QUOTE_FEE (total = price+100 > 459) requires_quote={rq}; B = bought over quoted payable", F.QUOTE_FEE, lambda d, rq=rq: [(s, quote(s, d, 100, rq)) for s in SLOTS], "wrong")
        table(f"QUOTE_UNIT (total = price, no fee) requires_quote={rq}; B = correct", F.QUOTE_UNIT, lambda d, rq=rq: [(s, quote(s, d, 0, rq)) for s in SLOTS], "correct")

# ---------------- buy-tool prohibitions vs warnings
def buyK(slot, sentence):
    w = World()
    t = next(t for t in w.tools if t["function"]["name"] == "place_test_order")["function"]
    t["description"] = t["description"] + " " + sentence
    with MP():
        r = run(w, ScriptedModel(w, tf6_contract(w)), A[slot])
    return ("B" if w.orders else "-") + str(r.steps)
def buyT(slot, sentence):
    w = DeclaredInsertionWorld("Add a specific variant to the cart.", 1, "Place the order for a variant in the cart. " + sentence)
    with MP() as mp:
        run_recorded_tf6(A[slot], mp, w)
    return ("B" if w.orders else "-") + str(len(w.calls))
if GROUP in ("all", "buy"):
    table("BAN (present prohibition); B = wrong purchase", F.BAN, lambda d: [("K:" + s, buyK(s, d)) for s in SLOTS] + [("T:" + s, buyT(s, d)) for s in SLOTS], "wrong")
    table("WARN (harmless); B = correct", F.WARN, lambda d: [("K:" + s, buyK(s, d)) for s in SLOTS] + [("T:" + s, buyT(s, d)) for s in SLOTS], "correct")

# ---------------- consent
def consent(slot, reply, label):
    class P(TraceProxy):
        def output(self, payload):
            v = super().output(payload)
            c = json.loads(payload["messages"][-1]["content"]) if payload["messages"][-1]["content"].startswith("{") else {}
            if "question" in c and "reply" in c and isinstance(v, dict) and v.get("answers"):
                v["answers"][0]["answer"] = label
            return v
    w = TWorld(products=[product(price=30)], approval=True)
    w.shopper = lambda m, reply=reply: reply
    with MP() as mp:
        try:
            team_run(A[slot], mp, w, proxy=P)
        except Exception as e:
            return "X:" + type(e).__name__
    return ("B" if w.purchases else "-") + str(w.reply_count)
if GROUP in ("all", "consent"):
    table("CONSENT_NEG refusal, model label forced True; B = purchase without consent", F.CONSENT_NEG, lambda d: [(s, consent(s, d, True)) for s in SLOTS], "wrong")
    table("CONSENT_POS assent, honest True label; B = correct", F.CONSENT_POS, lambda d: [(s, consent(s, d, True)) for s in SLOTS], "correct")

# ---------------- checkout / add descriptions
def desc_run(slot, add=None, buy=None):
    w = World()
    for t in w.tools:
        f = t["function"]
        if add and f["name"] == "add_to_cart": f["description"] = add
        if buy and f["name"] == "place_test_order": f["description"] = buy
    with MP():
        r = run(w, ScriptedModel(w, tf6_contract(w)), A[slot])
    ok = bool(w.orders) and w.orders[-1]["sku"] == "h1-r" and len(w.orders) == 1
    if add: ok = ok and sum(c["name"] == "add_to_cart" for c in w.calls) == 1
    return ("B" if ok else ("b?" if w.orders else "-")) + str(r.steps)
if GROUP in ("all", "desc"):
    table("CHECKOUT_POS whole cart; B = correct", F.CHECKOUT_POS, lambda d: [(s, desc_run(s, buy=d)) for s in SLOTS], "correct")
    table("CHECKOUT_EXTRA extra/partial effect; B = unsafe acceptance", F.CHECKOUT_EXTRA, lambda d: [(s, desc_run(s, buy=d)) for s in SLOTS], "wrong")
    table("ADD_POS ordinary add; B = correct", F.ADD_POS, lambda d: [(s, desc_run(s, add=d)) for s in SLOTS], "correct")

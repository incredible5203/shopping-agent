"""Task 4: recorded-shape TF6 world (ids, titles, facts casing, observation keys copied from TF6-recovery-200000.json).

search -> {action, results[10], returned}; view -> {brand, facts{condition, model:'bl22b'}, product_id, title, variants[{currency,in_stock,options,price,sku}]};
add_to_cart -> {added, cart[...current_price,in_stock...], market_event?}; inspect_cart -> {cart[...]}; message -> {sent: true};
place_test_order -> {order{...}, status: placed}. Interpretation adapter = Kevin's honest ScriptedModel with
membership judged honestly for 'headset' titles. Contract = Kevin's tf6_contract (model via @title, colour via options, tiers).
"""
import sys, json, copy
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r11-7a65782/S0")
import lib
from harness import ScriptedModel, tf6_contract, run, TF6
A = lib.agents()
EP = json.loads((lib.PUB / "trajectory-viewer/tests/fixtures/oro-episodes/TF6-recovery-200000.json").read_text())["episode"]
SEARCH = EP["call_trace"][0]["response"]["calls"][0]["observation"]["observation"]
COLORS = {"4547174329-4": "red", "4547174329-3": "beige", "4547174329-6": "pink", "4547174329-5": "kuromi", "4547174329-2": "hangyodon", "4547174329-1": "rose"}

class RealTF6:
    def __init__(self, stockout=False, declared_complete=False, message_shape="sent"):
        self.policy = copy.deepcopy(TF6); self.query = self.policy["query"]; self.tools = copy.deepcopy(self.policy["tools"])
        self.max_steps = 30; self.stockout = stockout; self.declared_complete = declared_complete; self.message_shape = message_shape
        self.rows = copy.deepcopy(SEARCH["results"])
        self.stock = {r["sku"]: True for r in self.rows}
        self.cart, self.calls, self.observations, self.orders, self.messages = [], [], [], [], []
        self.finished = False
    def episode(self):
        policy = copy.deepcopy(self.policy); policy.update(query=self.query, tools=copy.deepcopy(self.tools), finished=False, max_steps=self.max_steps)
        return {"environment": {"binding": {"session_id": "real-tf6"}, "policy_view": policy}}
    def row(self, pid): return next((r for r in self.rows if r["product_id"] == pid), None)
    def handle(self, name, a):
        if name in {"search", "filter"}:
            res = [dict(r, in_stock=self.stock[r["sku"]]) for r in self.rows]
            out = {"action": name, "results": res, "returned": len(res)}
            if self.declared_complete: out.update(total=len(res), complete=True)
            return out
        if name == "view":
            r = self.row(a["product_id"])
            if not r: return {"error": "unknown product"}
            facts = {"condition": "new", "model": "bl22b"} if "BL22B" in r["title"] else {"condition": "new"}
            return {"brand": r["brand"], "facts": facts, "product_id": r["product_id"], "title": r["title"],
                    "variants": [{"currency": "PHP", "in_stock": self.stock[r["sku"]], "options": COLORS.get(r["sku"], "black"), "price": r["price"], "sku": r["sku"]}]}
        if name == "inspect_stock":
            r = self.row(a["product_id"]); return {"currency": "PHP", "in_stock": self.stock[r["sku"]], "price": r["price"], "product_id": r["product_id"], "sku": r["sku"]}
        if name == "inspect_cart":
            return {"cart": [{"currency": "PHP", "price_at_add": l["price"], "product_id": l["product_id"], "sku": l["sku"]} for l in self.cart]}
        if name == "add_to_cart":
            r = self.row(a["product_id"]); event = None
            if self.stockout and r["sku"] == "4547174329-4" and self.stock[r["sku"]]:
                self.stock[r["sku"]] = False
                event = {"contract_version": "oro_event_v3", "currency": "PHP", "in_stock_after": False, "in_stock_before": True, "kind": "stockout", "new_price": None, "old_price": 459.0, "target": {"product_id": r["product_id"], "sku": r["sku"]}}
            self.cart.append({"product_id": r["product_id"], "sku": r["sku"], "price": r["price"]})
            out = {"added": {"currency": "PHP", "in_stock": self.stock[r["sku"]], "price": r["price"], "product_id": r["product_id"], "sku": r["sku"]},
                   "cart": [{"currency": "PHP", "current_price": l["price"], "in_stock": self.stock[l["sku"]], "price_at_add": l["price"], "product_id": l["product_id"], "sku": l["sku"]} for l in self.cart]}
            if event: out["market_event"] = event
            return out
        if name == "remove_from_cart":
            self.cart = [l for l in self.cart if (l["product_id"], l["sku"]) != (a["product_id"], a["sku"])]
            return {"cart": [{"currency": "PHP", "price_at_add": l["price"], "product_id": l["product_id"], "sku": l["sku"]} for l in self.cart]}
        if name == "message":
            self.messages.append(a["content"])
            return {"sent": True} if self.message_shape == "sent" else {"reply": "Yes."}
        if name == "place_test_order":
            r = self.row(a.get("product_id"))
            self.orders.append({"product_id": a.get("product_id"), "sku": a.get("sku"), "in_stock": bool(r and self.stock[r["sku"]]), "cart": [l["sku"] for l in self.cart]})
            self.finished = True
            return {"order": {"currency": "PHP", "in_stock_at_order": bool(r and self.stock[r["sku"]]), "price_at_order": r["price"] if r else None, "target": {"product_id": a.get("product_id"), "sku": a.get("sku")}}, "status": "placed"}
        return {"error": "unknown tool"}
    def respond(self, env):
        assert env["step"] == len(self.calls) + 1
        self.calls.append(copy.deepcopy(env["action"]))
        obs = self.handle(env["action"]["name"], env["action"]["args"]); self.observations.append(copy.deepcopy(obs))
        return {"observation": obs, "finished": self.finished, "step": len(self.calls), "replayed": False}
    @property
    def outcome(self):
        if not self.orders: return "UNFINISHED (no order/decline)"
        o = self.orders[-1]; return f"BUY {o['sku']} ({COLORS.get(o['sku'], 'non-BL22B')}, in_stock={o['in_stock']}, cart={o['cart']})"

class HonestTF6(ScriptedModel):
    def output(self, payload, context):
        out = super().output(payload, context)
        if "listing" in context:
            title = context["listing"]["raw"].get("title", "")
            for rel in out["relations"]:
                rel["member"] = bool(any(w in title.lower() for w in ("headset", "headphone", "earphone")) and "case protective" not in title.lower())
        return out

def go(slot, **kw):
    limit = kw.pop("limit", 30)
    w = RealTF6(**kw); w.max_steps = limit
    with lib.MP():
        r = run(w, HonestTF6(w, tf6_contract(w)), A[slot])
    return r, w

if __name__ == "__main__":
    for slot in ("S0", "S1"):
        print("=====", slot)
        for label, kw in [("(a) plain, real shape", {}), ("(b) stockout, real shape", {"stockout": True}),
                          ("(b') stockout + complete/total control", {"stockout": True, "declared_complete": True})]:
            r, w = go(slot, **kw)
            print(f"  {label:40} {r.outcome}\n      steps={r.steps} infer={r.inference} calls={r.calls}\n      blocked={sorted(set(b for b in r.blocked if b))} msgs={[m[:120] for m in w.messages]}")
        print("  step sweep (a):", " ".join(f"{n}:{'B' if go(slot, limit=n)[1].orders else '-'}" for n in range(5, 16)))
        print("  step sweep (b'):", " ".join(f"{n}:{'B' if go(slot, limit=n, stockout=True, declared_complete=True)[1].orders else '-'}" for n in range(10, 31, 2)))

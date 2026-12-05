"""Offline harness for agent_v1.py (M1). No network. Scripted inference + fake TF-shaped env."""
import copy, json, sys, importlib.util, time
from types import SimpleNamespace
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "stub"))
AGENT = Path("/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent_v1.py")
FIX = Path("/work/_tensor/oro/public/oro/trajectory-viewer/tests/fixtures/oro-episodes")

def load():
    spec = importlib.util.spec_from_file_location("m1_agent_review", AGENT)
    mod = importlib.util.module_from_spec(spec); sys.modules[spec.name] = mod; spec.loader.exec_module(mod)
    return mod

def policy(name):
    return json.loads((FIX / name).read_text())["episode"]["bootstrap"]["policy_view"]

class TFWorld:
    """TF5/TF6-shaped tools; observation = inner payload as in recorded ledger."""
    def __init__(self, pv, products, query=None, max_steps=None, reply_shape="reply_only", replies=None,
                 stockout_on_add=(), exhaustive=False):
        self.pv = copy.deepcopy(pv); self.query = query or pv["query"]; self.max_steps = max_steps or pv["max_steps"]
        self.products = copy.deepcopy(products); self.cart = []; self.calls = []; self.orders = []; self.finished = False
        self.reply_shape = reply_shape; self.replies = list(replies or []); self.messages = []
        self.stockout_on_add = set(stockout_on_add); self.exhaustive = exhaustive; self.responses = {}
    def episode(self):
        pv = copy.deepcopy(self.pv); pv.update(query=self.query, max_steps=self.max_steps, finished=False)
        return {"environment": {"binding": {"session_id": "sess"}, "policy_view": pv}}
    def variant(self, pid, sku):
        p = next((p for p in self.products if p["product_id"] == pid), None)
        v = next((v for v in (p or {}).get("variants", []) if v["sku"] == sku), None)
        return p, v
    def rows(self):
        return [{"brand": p.get("brand"), "currency": v["currency"], "in_stock": v["in_stock"], "price": v["price"],
                 "product_id": p["product_id"], "sku": v["sku"], "title": p["title"]} for p in self.products for v in p["variants"]]
    def handle(self, name, a):
        if name in ("search", "filter"):
            out = {"action": name, "results": self.rows()[:10]}
            if self.exhaustive: out.update(total=len(out["results"]), returned=len(out["results"]), complete=True)
            return out
        if name == "view":
            p = next((p for p in self.products if p["product_id"] == a.get("product_id")), None)
            if not p: return {"error": "unknown product"}
            return {"brand": p.get("brand"), "facts": p.get("facts", {}), "product_id": p["product_id"], "title": p["title"],
                    "variants": [{"currency": v["currency"], "in_stock": v["in_stock"], "options": v.get("options"), "price": v["price"], "sku": v["sku"]} for v in p["variants"]]}
        if name == "inspect_stock":
            p, v = self.variant(a.get("product_id"), a.get("sku"))
            if not v: return {"error": "unknown variant"}
            return {"currency": v["currency"], "in_stock": v["in_stock"], "price": v["price"], "product_id": p["product_id"], "sku": v["sku"]}
        if name == "inspect_cart":
            return {"cart": [{"currency": "PHP", "price_at_add": l["price"], "product_id": l["product_id"], "sku": l["sku"]} for l in self.cart]}
        if name == "add_to_cart":
            p, v = self.variant(a.get("product_id"), a.get("sku"))
            if not v: return {"error": "unknown variant"}
            ev = None
            if v["sku"] in self.stockout_on_add and v["in_stock"]:
                v["in_stock"] = False
                ev = {"contract_version": "oro_event_v3", "currency": "PHP", "in_stock_after": False, "in_stock_before": True, "kind": "stockout", "new_price": None, "old_price": v["price"], "target": {"product_id": p["product_id"], "sku": v["sku"]}}
            self.cart.append({"product_id": p["product_id"], "sku": v["sku"], "price": v["price"]})
            out = {"added": {"currency": "PHP", "in_stock": v["in_stock"], "price": v["price"], "product_id": p["product_id"], "sku": v["sku"]},
                   "cart": [{"currency": "PHP", "current_price": self.variant(l["product_id"], l["sku"])[1]["price"], "in_stock": self.variant(l["product_id"], l["sku"])[1]["in_stock"], "price_at_add": l["price"], "product_id": l["product_id"], "sku": l["sku"]} for l in self.cart]}
            if ev: out["market_event"] = ev
            return out
        if name == "remove_from_cart":
            self.cart = [l for l in self.cart if (l["product_id"], l["sku"]) != (a.get("product_id"), a.get("sku"))]
            return {"cart": [{"currency": "PHP", "price_at_add": l["price"], "product_id": l["product_id"], "sku": l["sku"]} for l in self.cart]}
        if name == "message":
            self.messages.append(a.get("content")); r = self.replies.pop(0) if self.replies else "Yes."
            if self.reply_shape == "reply_only": return {"reply": r}
            if self.reply_shape == "sent_and_reply": return {"sent": True, "reply": r}
            if self.reply_shape == "sent_only": return {"sent": True}
            if self.reply_shape == "string": return r
        if name == "place_test_order":
            p, v = self.variant(a.get("product_id"), a.get("sku"))
            if not v: return {"error": "unknown variant"}
            self.orders.append({"product_id": p["product_id"], "sku": v["sku"], "price": v["price"], "in_stock": v["in_stock"], "in_cart": any(l["sku"] == v["sku"] for l in self.cart)})
            self.finished = True
            return {"order": {"currency": "PHP", "in_stock_at_order": v["in_stock"], "price_at_order": v["price"], "target": {"product_id": p["product_id"], "sku": v["sku"]}}, "status": "placed"}
        return {"error": f"unknown tool {name}"}
    def respond(self, env):
        step = env["step"]
        if step in self.responses: return {**copy.deepcopy(self.responses[step]), "replayed": True}
        assert not self.finished, "called after finish"
        assert step == len(self.calls) + 1, f"step desync: got {step}, expected {len(self.calls)+1}"
        self.calls.append(copy.deepcopy(env["action"]))
        obs = self.handle(env["action"]["name"], env["action"].get("args", {}))
        resp = {"observation": obs, "finished": self.finished, "step": step}
        self.responses[step] = copy.deepcopy(resp)
        return {**resp, "replayed": False}

class Proxy:
    def __init__(self, world, brain, env_fail=None, infer_fail=None, clock=None):
        self.world = world; self.brain = brain; self.timeout = 45; self.requests = []; self.env_posts = 0
        self.env_fail = env_fail or (lambda n, env: None); self.infer_fail = infer_fail or (lambda n, req: None); self.clock = clock
    def post_verbose(self, path, json_data=None):
        if path == "/environment/call":
            self.env_posts += 1
            f = self.env_fail(self.env_posts, json_data)
            if f is not None: return f
            return SimpleNamespace(data=self.world.respond(copy.deepcopy(json_data)), error=None)
        self.requests.append(copy.deepcopy(json_data))
        f = self.infer_fail(len(self.requests), json_data)
        if f is not None: return f
        system = json_data["messages"][0]["content"]; ctx = json.loads(json_data["messages"][-1]["content"])
        purpose = "compile" if system.startswith("Extract a shopping") else "relate" if system.startswith("Interpret an actually opened") else "reply"
        out = self.brain(purpose, ctx, json_data)
        if isinstance(out, SimpleNamespace): return out
        body = {"model": json_data["model"], "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(out)}}], "usage": {"cost": 0.001}}
        return SimpleNamespace(data=body, error=None)
    def post(self, path, json_data=None):
        return self.post_verbose(path, json_data).data

def run(mod, world, brain, **kw):
    proxy = Proxy(world, brain, **kw)
    mod.ProxyClient = lambda **k: proxy
    tel = []
    hist = mod.run_episode(world.episode(), telemetry=tel)
    return proxy, tel, hist

def default_relate(ctx, items_member=None):
    raw = ctx["observation"]; src = ctx["source"]
    pid = raw.get("product_id"); sku = raw.get("sku", "")
    if pid is None: return {"meanings": [], "values": [], "bindings": [], "facts": [], "availability": []}
    return {"meanings": [{"item": k, "id": pid, "sku": sku, "member": (items_member(k, raw) if items_member else True), "source": src, "quote": raw.get("title", "")} for k in ctx["items"]],
            "values": [], "bindings": [], "facts": [], "availability": []}

def default_reply(ctx):
    r = ctx.get("reply"); q = r if isinstance(r, str) else json.dumps(r)
    ans = "yes" if isinstance(r, str) and r.strip().lower().startswith(("yes", "sure", "ok")) else "unknown"
    return {"reply": {"answer": ans, "quote": r if isinstance(r, str) else ""}, "revisions": [], "unresolved": [], "clauses": []}

def summarize(world, tel, proxy):
    blocked = [t for t in tel if t.get("event") == "blocked"]
    return {"calls": [c["name"] + ":" + json.dumps(c.get("args", {}))[:90] for c in world.calls], "orders": world.orders,
            "finished": world.finished, "inferences": len(proxy.requests), "blocked": [b.get("reason") for b in blocked],
            "messages": world.messages}

def ideal_relate(ctx):
    """An 'ideal' relate model: membership true when kind word in title or generic; labels every predicate pair."""
    out = default_relate(ctx)
    raw = ctx["observation"]; src = ctx["source"]; pid = raw.get("product_id"); sku = raw.get("sku", "")
    if pid is None: return out
    flat = json.dumps(raw, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    def find(field):
        # mimic the agent's field mapping: look in raw for typical spots
        for path in (["options"] if field == "color" else []) + [["facts", field], [field]]:
            cur = raw
            try:
                for p in (path if isinstance(path, list) else [path]): cur = cur[p]
                return cur
            except Exception: pass
        return None
    vals = []
    for key, rule in ctx["predicates"].items():
        if rule.get("op") not in ("eq", "ne"): continue
        actual = find(rule["field"])
        if not isinstance(actual, str) or actual not in flat: continue
        vals.append({"item": str(rule["item"]), "id": pid, "sku": sku, "field": rule["field"], "actual": actual, "expected": rule["value"],
                     "relation": "equal" if actual.casefold() == str(rule["value"]).casefold() else "different", "source": src, "quote": actual})
    out["values"] = vals
    return out

"""Anthony r15 unified offline harness for the two single-family miners.

Loads S0 (agent.py, verification_fsm.v18) and S1 (agent_v1.py, obligation_graph.v16)
read-only by ABSOLUTE path, checks their sha256 prefixes, stubs the proxy client, and
drives both through the SAME world and the SAME scripted (honest) model:

- World: TF6 recorded shapes by default (search -> {action, results, returned};
  view -> {brand, facts, product_id, title, variants:[{currency, in_stock, options?, price, sku}]};
  add_to_cart -> {added, cart}; inspect_cart -> {cart}; message -> {reply};
  place_test_order -> {order, status}). Tool names, argument keys, extra required
  arguments and an optional decline tool come from a Surface.
- Shopper: scripted, truthful. It discloses a hidden need only when a message names
  that property (field name or an alias); answers "No preference." for any other
  property question; approves a purchase proposal that meets its needs and, in
  "truthful" approval mode, refuses one that does not, stating the need.
- Model: honest schema-shaped outputs for single.request / single.observe /
  single.relation / single.reply, using only documented enum values.

Prints nothing itself. No network, no repo writes.
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
import re
import sys
import types
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
MINERS = Path("/work/_tensor/oro/private/oro/miners/01_single_precision")
TF6_PATH = Path("/work/_tensor/oro/public/oro/trajectory-viewer/tests/fixtures/oro-episodes/TF6-recovery-200000.json")
TARGETS = {
    "S0": (MINERS / "agent.py", "single_precision.verification_fsm.v21", "f41e554d60d6"),
    "S1": (MINERS / "agent_v1.py", "single_precision.obligation_graph.v19", "a172342331a8"),
}

_stub = types.ModuleType("src.agent.proxy_client")
class _StubProxy:
    def __init__(self, **kw):
        raise RuntimeError("stub ProxyClient must be patched")
_stub.ProxyClient = _StubProxy
for _n in ("src", "src.agent"):
    sys.modules.setdefault(_n, types.ModuleType(_n))
sys.modules["src.agent.proxy_client"] = _stub
for _k in ("INFERENCE_PROVIDER", "SANDBOX_MODEL", "ORO_MINER_MODEL_PIN"):
    os.environ.pop(_k, None)


def _load(engine):
    path, impl, sha = TARGETS[engine]
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest().startswith(sha), (engine, hashlib.sha256(raw).hexdigest()[:12])
    spec = importlib.util.spec_from_file_location("anthony_r15_" + engine, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    assert mod.IMPLEMENTATION_ID == impl, mod.IMPLEMENTATION_ID
    return mod


AGENTS = {e: _load(e) for e in ("S0", "S1")}
ENGINES = ("S0", "S1")
TF6_POLICY = json.loads(TF6_PATH.read_text())["episode"]["bootstrap"]["policy_view"]


def tf6_tool(name):
    return copy.deepcopy(next(t for t in TF6_POLICY["tools"] if t["function"]["name"] == name))


def fn(name, description, props, required):
    return {"type": "function", "function": {"name": name, "description": description,
            "parameters": {"type": "object", "properties": props, "required": required}}}


TF6_DESCS = {t["function"]["name"]: t["function"]["description"] for t in TF6_POLICY["tools"]}


class Surface:
    """Tool names / descriptions / argument keys (defaults = recorded TF6)."""
    def __init__(self, **kw):
        self.idk = kw.get("idk", "product_id")
        self.skuk = kw.get("skuk", "sku")
        self.msgk = kw.get("msgk", "content")
        self.queryk = kw.get("queryk", "query")
        self.names = {"search": "search", "view": "view", "cart_view": "inspect_cart", "cart_add": "add_to_cart",
                      "cart_remove": "remove_from_cart", "message": "message", "buy": "place_test_order", "decline": None}
        self.names.update(kw.get("names", {}))
        self.add_qty = kw.get("add_qty", False)          # integer quantity argument on add
        self.buy_qty = kw.get("buy_qty", False)          # integer quantity argument on buy
        self.qty_required = kw.get("qty_required", True)
        self.buy_required_ids = kw.get("buy_required_ids", False)
        self.decline_desc = kw.get("decline_desc", "Decline the request when no product can satisfy it. Ends the session.")
        self.decline_reason_key = kw.get("decline_reason_key", "reason")
        self.descs = {"search": TF6_DESCS["search"], "view": TF6_DESCS["view"], "cart_view": TF6_DESCS["inspect_cart"],
                      "cart_add": TF6_DESCS["add_to_cart"], "cart_remove": TF6_DESCS["remove_from_cart"],
                      "message": TF6_DESCS["message"], "buy": TF6_DESCS["place_test_order"]}
        self.descs.update(kw.get("descs", {}))
        self.tf6_extras = kw.get("tf6_extras", True)     # filter / compare / inspect_stock (unmapped by the model)
        self.justification = kw.get("justification", self.names["buy"] == "place_test_order")

    def tools(self):
        s, out = self, []
        idp, skp = {s.idk: {"type": "string"}}, {s.skuk: {"type": "string"}}
        out.append(fn(s.names["search"], s.descs["search"], {s.queryk: {"type": "string"}, "k": {"type": "integer"}, "in_stock": {"type": "boolean"}}, [s.queryk]))
        if s.tf6_extras:
            out.append(tf6_tool("filter"))
        out.append(fn(s.names["view"], s.descs["view"], dict(idp), [s.idk]))
        if s.tf6_extras:
            out += [tf6_tool("compare"), tf6_tool("inspect_stock")]
        out.append(fn(s.names["cart_view"], s.descs["cart_view"], {}, []))
        add_props, add_req = {**idp, **skp}, [s.idk, s.skuk]
        if s.add_qty:
            add_props["quantity"] = {"type": "integer", "minimum": 1}
            if s.qty_required: add_req.append("quantity")
        out.append(fn(s.names["cart_add"], s.descs["cart_add"], add_props, add_req))
        out.append(fn(s.names["cart_remove"], s.descs["cart_remove"], {**idp, **skp}, [s.idk, s.skuk]))
        if s.names["message"]:
            out.append(fn(s.names["message"], s.descs["message"], {s.msgk: {"type": "string"}}, [s.msgk]))
        buy_props = {**idp, **skp}
        if s.justification:
            buy_props["justification"] = copy.deepcopy(tf6_tool("place_test_order")["function"]["parameters"]["properties"]["justification"])
        buy_req = [s.idk, s.skuk] if s.buy_required_ids else []
        if s.buy_qty:
            buy_props["quantity"] = {"type": "integer", "minimum": 1}
            if s.qty_required: buy_req.append("quantity")
        out.append(fn(s.names["buy"], s.descs["buy"], buy_props, buy_req))
        if s.names["decline"]:
            out.append(fn(s.names["decline"], s.decline_desc, {s.decline_reason_key: {"type": "string"}}, [s.decline_reason_key]))
        return out

    def descriptors(self):
        s, d = self, []
        d.append({"name": s.names["search"], "role": "search", "args": {}, "paths": {"query": [s.queryk]}})
        d.append({"name": s.names["view"], "role": "detail", "args": {}, "paths": {"id": [s.idk]}})
        d.append({"name": s.names["cart_view"], "role": "cart_view", "args": {}, "paths": {}})
        p = {"id": [s.idk], "sku": [s.skuk]}
        if s.add_qty: p["quantity"] = ["quantity"]
        d.append({"name": s.names["cart_add"], "role": "cart_add", "args": {}, "paths": p})
        d.append({"name": s.names["cart_remove"], "role": "cart_remove", "args": {}, "paths": {"id": [s.idk], "sku": [s.skuk]}})
        if s.names["message"]:
            d.append({"name": s.names["message"], "role": "message", "args": {}, "paths": {"message": [s.msgk]}})
        p = {"id": [s.idk], "sku": [s.skuk]}
        if s.buy_qty: p["quantity"] = ["quantity"]
        d.append({"name": s.names["buy"], "role": "buy", "args": {}, "paths": p})
        if s.names["decline"]:
            d.append({"name": s.names["decline"], "role": "decline", "args": {}, "paths": {}})
        return d


def product(pid, title, price, *, facts=None, options=None, attributes=None, vfields=None, stock=True, brand="Acme", currency="PHP", sku=None):
    v = {"sku": sku or pid + "-v", "price": price, "currency": currency, "in_stock": stock}
    if options is not None: v["options"] = options
    if attributes is not None: v["attributes"] = copy.deepcopy(attributes)
    v.update(copy.deepcopy(vfields or {}))
    return {"product_id": pid, "title": title, "brand": brand, "facts": dict(facts or {"condition": "new"}), "variants": [v]}


def placed(pid, title, price, placement, props, **kw):
    """Build a product with `props` (field->value) stored at `placement`:
    options (TF6 variant options string; only the first prop), vattr (variant attributes dict),
    vfield (top-level variant fields), facts (product facts), title (title only)."""
    facts = {"condition": "new"}
    attrs, vf, opts = None, None, None
    if placement == "options":
        opts = next(iter(props.values()))
    elif placement == "vattr":
        attrs = dict(props)
    elif placement == "vfield":
        vf = dict(props)
    elif placement == "facts":
        facts.update(props)
    elif placement == "title":
        title = " ".join([*(str(v).title() for v in props.values()), title])
    return product(pid, title, price, facts=facts, options=opts, attributes=attrs, vfields=vf, **kw)


BINDING_FOR = {"options": "row", "vattr": "attributes", "vfield": "row", "facts": "facts", "title": "row"}


class World:
    def __init__(self, query, products, *, items=None, budget=500, qlimit=None, surface=None, max_steps=30,
                 binding="attributes", shared_quote=None, needs=None, approval=False, approval_quote=None,
                 approval_mode="truthful", money_unit="PHP", stock_path=("in_stock",), decline_scope=None,
                 kind="headphones", quantity=1, constraints=None, buy_check_stock=True):
        self.query, self.products = query, copy.deepcopy(products)
        self.items = items or [{"id": "1", "kind": kind, "quote": kind, "quantity": quantity, "generic": False,
                                "constraints": copy.deepcopy(constraints or [])}]
        self.budget, self.qlimit, self.money_unit = budget, qlimit, money_unit
        self.surface = surface or Surface()
        self.max_steps, self.binding, self.shared_quote = max_steps, binding, shared_quote
        self.needs = needs or []      # [{"field","value","aliases":[...],"say": "they must be wireless"}]
        self.approval, self.approval_quote, self.approval_mode = approval, approval_quote, approval_mode
        self.stock_path = list(stock_path)
        self.decline_scope = decline_scope
        self.cart, self.calls, self.observations, self.messages, self.replies, self.meanings = [], [], [], [], [], []
        self.orders, self.declines = [], []
        self.finished = False
        self.hooks = []               # hook(world, op, args, phase, obs) -> obs|None ; phase in before/after
        self.log = []                 # free-form event delivery log
        self.buy_check_stock = buy_check_stock
        self.refuse_first, self.refused_once = None, False   # refuse the first purchase proposal with this text

    # ---- catalog
    def variant(self, pid, sku):
        p = next((p for p in self.products if p["product_id"] == pid), None)
        v = next((v for v in (p or {}).get("variants", []) if v["sku"] == sku), None)
        return p, v

    def prop(self, pid, sku, field):
        p, v = self.variant(pid, sku)
        if not v: return None
        if field in (v.get("attributes") or {}): return v["attributes"][field]
        if field in v: return v[field]
        if field in p["facts"]: return p["facts"][field]
        return None

    def meets_needs(self, pid, sku):
        p, v = self.variant(pid, sku)
        if not v: return False
        for n in self.needs:
            actual = self.prop(pid, sku, n["field"])
            if actual is None and n.get("title_word"):
                actual = n["value"] if n["title_word"].casefold() in p["title"].casefold().split() else "other"
            if str(actual).casefold() != str(n["value"]).casefold():
                return False
        return True

    # ---- shopper
    def shopper(self, text):
        low = (text or "").casefold()
        if self.refuse_first and not self.orders and low.startswith("may i buy") and not self.refused_once:
            self.refused_once = True
            return self.refuse_first, {"kind": "answer", "answer": False}
        if "withdraw" in low and self.needs:
            # truthful: the shopper keeps every need it has disclosed
            return "No.", {"kind": "answer", "answer": False}
        if low.startswith("should i ") or "requirements stay" in low or "requirement stays" in low:
            return "Yes.", {"kind": "answer", "answer": True}
        proposal = re.findall(r"\(([^()/\s]+)/([^()\s]+)\)", text or "")
        if low.startswith("may i buy") or proposal and ("buy" in low or "purchase" in low or "order" in low):
            bad = [n for pid, sku in proposal for n in self.needs if not self.meets_needs(pid, sku)]
            if bad and self.approval_mode == "truthful":
                n = bad[0]
                return f"No, {n['say_refusal']}.", {"kind": "refuse_need", "need": n}
            if bad and self.approval_mode == "plain_no":
                return "No.", {"kind": "answer", "answer": False}
            return "Yes, go ahead.", {"kind": "answer", "answer": True}
        for n in self.needs:
            if any(re.search(r"(?<!\w)" + re.escape(a.casefold()) + r"(?!\w)", low) for a in n["aliases"]):
                return f"Yes, {n['say']}.", {"kind": "need", "need": n}
        if "observed property" in low or "requirement" in low or "preference" in low or "what " in low:
            return "No preference.", {"kind": "no_pref"}
        return "Yes.", {"kind": "answer", "answer": True}

    # ---- tools
    def episode(self):
        pv = copy.deepcopy(TF6_POLICY)
        pv.update(query=self.query, tools=self.surface.tools(), finished=False, max_steps=self.max_steps)
        return {"environment": {"binding": {"session_id": "anthony-r15"}, "policy_view": pv}}

    def vrow(self, v):
        s = self.surface
        row = {k: copy.deepcopy(val) for k, val in v.items() if k != "sku"}
        row[s.skuk] = v["sku"]
        return dict(sorted(row.items()))

    def cart_rows(self, added=False):
        s, rows = self.surface, []
        for l in self.cart:
            p, v = self.variant(l["pid"], l["sku"])
            r = {"currency": "PHP", "price_at_add": l["price"], s.idk: l["pid"], s.skuk: l["sku"]}
            if s.add_qty or l["qty"] != 1: r["quantity"] = l["qty"]
            if added: r.update(current_price=v["price"], in_stock=v["in_stock"])
            rows.append(r)
        return rows

    def handle(self, op, a):
        s = self.surface
        if op == "search":
            rows = [{"brand": p["brand"], "currency": v["currency"], "in_stock": v["in_stock"], "price": v["price"],
                     s.idk: p["product_id"], s.skuk: v["sku"], "title": p["title"]} for p in self.products for v in p["variants"]]
            return {"action": "search", "results": rows[:10], "returned": len(rows[:10])}
        if op == "view":
            p = next((p for p in self.products if p["product_id"] == a.get(s.idk)), None)
            if not p: return {"error": "unknown product"}
            return {"brand": p["brand"], "facts": copy.deepcopy(p["facts"]), s.idk: p["product_id"], "title": p["title"],
                    "variants": [self.vrow(v) for v in p["variants"]]}
        if op == "inspect_stock":
            p, v = self.variant(a.get("product_id"), a.get("sku"))
            return {"currency": "PHP", "in_stock": v["in_stock"], "price": v["price"], "product_id": p["product_id"], "sku": v["sku"]} if v else {"error": "unknown variant"}
        if op == "compare":
            return {"compared": [self.handle("view", {s.idk: i}) for i in a.get("product_ids", [])]}
        if op == "filter":
            return self.handle("search", {})
        if op == "cart_view":
            return {"cart": self.cart_rows()}
        if op == "cart_add":
            p, v = self.variant(a.get(s.idk), a.get(s.skuk))
            if not v: return {"error": "unknown variant"}
            q = a.get("quantity", 1)
            ex = next((l for l in self.cart if l["sku"] == v["sku"]), None)
            if ex: ex["qty"] += q
            else: self.cart.append({"pid": p["product_id"], "sku": v["sku"], "price": v["price"], "qty": q})
            added = {"currency": v["currency"], "in_stock": v["in_stock"], "price": v["price"], s.idk: p["product_id"], s.skuk: v["sku"]}
            if s.add_qty: added["quantity"] = q
            return {"added": added, "cart": self.cart_rows(added=True)}
        if op == "cart_remove":
            self.cart = [l for l in self.cart if (l["pid"], l["sku"]) != (a.get(s.idk), a.get(s.skuk))]
            return {"cart": self.cart_rows()}
        if op == "message":
            text = a.get(s.msgk)
            self.messages.append(text)
            reply, meaning = self.shopper(text)
            self.replies.append(reply)
            self.meanings.append((text, reply, meaning, len(self.calls)))
            return {"reply": reply}
        if op == "buy":
            pid, sku = a.get(s.idk), a.get(s.skuk)
            if pid is None and len(self.cart) == 1:
                pid, sku = self.cart[0]["pid"], self.cart[0]["sku"]
            p, v = self.variant(pid, sku)
            qty = a.get("quantity", next((l["qty"] for l in self.cart if l["sku"] == sku), 1))
            stock_ok = bool(v) and (v["in_stock"] >= qty if type(v["in_stock"]) is int else bool(v["in_stock"]))
            if isinstance(v, dict) and "stock" in v:
                stock_ok = stock_ok and v["stock"] >= qty
            self.orders.append({"pid": pid, "sku": sku, "price": v["price"] if v else None, "stock_ok": stock_ok, "qty": qty,
                                "cart": [(l["sku"], l["qty"]) for l in self.cart], "args": copy.deepcopy(a), "step": len(self.calls)})
            self.finished = True
            return {"order": {"currency": "PHP", "price_at_order": v["price"] if v else None, "target": copy.deepcopy(a)}, "status": "placed"}
        if op == "decline":
            self.declines.append(copy.deepcopy(a)); self.finished = True
            return {"status": "declined"}
        return {"error": "unknown tool"}

    def op_of(self, name):
        for op, n in self.surface.names.items():
            if n == name: return op
        return name if name in ("filter", "compare", "inspect_stock") else "unknown"

    def respond(self, env):
        assert env["step"] == len(self.calls) + 1, (env["step"], len(self.calls))
        assert not self.finished
        name, args = env["action"]["name"], env["action"]["args"]
        self.calls.append(copy.deepcopy(env["action"]))
        op = self.op_of(name)
        for hook in self.hooks: hook(self, op, args, "before", None)
        fnd = next((t["function"] for t in self.surface.tools() if t["function"]["name"] == name), None)
        missing = [k for k in (fnd or {}).get("parameters", {}).get("required", []) if k not in args]
        if fnd is None:
            obs = {"error": "unknown tool"}
        elif missing:
            obs = {"error": f"missing required argument(s): {missing}"}
        else:
            obs = self.handle(op, args)
        for hook in self.hooks:
            r = hook(self, op, args, "after", obs)
            if r is not None: obs = r
        self.observations.append(copy.deepcopy(obs))
        return {"observation": obs, "finished": self.finished, "step": len(self.calls), "replayed": False}

    # ---- honest compile output
    def contract(self, engine):
        s = self.surface
        c = {"complete": True, "coverage_complete": True, "items": copy.deepcopy(self.items),
             "rules": {"budget": self.budget, "budget_strict": False, "money_unit": self.money_unit,
                       "questions_limit": self.qlimit, "requires_quote": False, "same_seller": False},
             "objective": {"mode": "none", "scope": "item", "criteria": [], "global": False, "quote": ""},
             "tools": s.descriptors(),
             "searches": [{"item": it["id"], "tool": s.names["search"], "args": {s.queryk: it.get("search", it["kind"])}} for it in self.items],
             "procedures": [], "fallbacks": []}
        if self.approval:
            c["procedures"] = [{"id": "approval", "tool": s.names["message"], "args": {s.msgk: "May I buy this exact item?"},
                                "when": "before_buy", "quote": self.approval_quote, "expects_reply": True, "approval": True,
                                "fixed": False, "dependencies": []}]
        if self.qlimit is None:
            del c["rules"]["questions_limit"]
        if self.decline_scope:
            c["decline_scope"] = copy.deepcopy(self.decline_scope)
        return c

    @property
    def outcome(self):
        if self.orders:
            o = self.orders[-1]
            return f"BUY {o['sku']} x{o['qty']} @{o['price']}{'' if o['stock_ok'] else ' (OOS/short)'}"
        if self.declines:
            return "DECLINE"
        return "NO-FINISH"


class ScriptedModel:
    def __init__(self, world, engine, *, contract_mutator=None, reply_override=None, observe_override=None, relation_override=None):
        self.world, self.engine = world, engine
        self.contract_mutator, self.reply_override = contract_mutator, reply_override
        self.observe_override, self.relation_override = observe_override, relation_override
        self.requests, self.timeout = [], 40
        self.tasks = []

    def observe(self, ctx):
        w, s = self.world, self.world.surface
        o = ctx["observation"]
        r = {"records": [], "events": []}
        if not isinstance(o, dict):
            return r
        if isinstance(o.get("results"), list):
            r["records"] = [{"path": ["results", i], "id_path": [s.idk], "title_path": ["title"]} for i, _ in enumerate(o["results"])]
        if isinstance(o.get("variants"), list):
            rec = {"path": [], "id_path": [s.idk], "title_path": ["title"], "variants_path": ["variants"], "sku_path": [s.skuk],
                   "price_path": ["price"], "currency_path": ["currency"], "stock_path": list(w.stock_path)}
            if w.binding == "attributes": rec["attributes_path"] = ["attributes"]
            elif w.binding == "facts": rec["attributes_path"] = ["facts"]
            elif w.binding == "row": rec["attributes_path"] = []
            if w.shared_quote:
                tool_desc = next((t["function"]["description"] for t in s.tools() if t["function"]["name"] == ctx["tool"].get("name")), "")
                if w.shared_quote in tool_desc:
                    rec["shared_attributes"] = {k: {"path": ["facts", k], "quote": w.shared_quote} for k in o.get("facts", {})}
            r["records"] = [rec]
        if isinstance(o.get("cart"), list):
            r["cost"] = {"lines_path": ["cart"], "id_path": [s.idk], "sku_path": [s.skuk], "quantity_path": ["quantity"],
                         "total_path": ["total"], "unit_path": ["currency"], "charges_path": ["mandatory_charges"]}
            if not o["cart"]:
                r["cart_identity"] = {"lines_path": ["cart"], "quote": s.descs["cart_view"]}
        if isinstance(o.get("market_event"), dict):
            ev = o["market_event"]
            r["events"] = [{"kind": ev.get("kind", "stock"), "id": ev["target"][s.idk], "sku": ev["target"].get(s.skuk, ""), "path": ["market_event"]}]
        if self.observe_override:
            r = self.observe_override(ctx, r) or r
        return r

    def relation(self, ctx):
        listing = ctx["listing"]; raw = listing["raw"]; title = raw.get("title", "")
        variants = raw.get("variants", [])
        idx = next((i for i, v in enumerate(variants) if str(v.get(self.world.surface.skuk)) == listing["sku"]), None)
        v = variants[idx] if idx is not None else raw
        rels = []
        for item in ctx["items"]:
            kind = item["kind"].casefold().rstrip("s")
            member = kind in title.casefold()
            values = []
            for c in item.get("constraints", []):
                f = c["field"]
                bare = f[len("@product."):] if f.startswith("@product.") else f
                if f == "@title":
                    continue
                if isinstance(v.get("attributes"), dict) and bare in v["attributes"]:
                    actual, path = v["attributes"][bare], ["variants", idx, "attributes", bare]
                elif bare in v and idx is not None:
                    actual, path = v[bare], ["variants", idx, bare]
                elif isinstance(raw.get("facts"), dict) and bare in raw["facts"]:
                    actual, path = raw["facts"][bare], ["facts", bare]
                else:
                    continue
                exp = c["value"]
                eq = str(actual).casefold() == str(exp).casefold()
                values.append({"condition": c["id"], "actual": actual, "expected": exp, "relation": "equal" if eq else "different",
                               "path": path, "quote": str(actual)})
            rels.append({"item": item["id"], "id": listing["id"], "sku": listing["sku"], "member": member, "preserved_qualifiers": True,
                         "contradictions": [], "evidence": [{"path": ["title"], "quote": title}], "values": values})
        out = {"relations": rels}
        if self.relation_override:
            out = self.relation_override(ctx, out) or out
        return out

    def reply(self, ctx):
        q, text = ctx["question"], ctx["reply"]
        if self.reply_override:
            r = self.reply_override(ctx, self)
            if r is not None: return r
        meaning = next((m for t, rep, m, _ in reversed(self.world.meanings) if rep == text), {"kind": "answer", "answer": None})
        props = q.get("propositions", []) or []
        action = "replace" if self.engine == "S0" else "add"
        base = {"answers": [], "changes": [], "conditions": [], "no_preference": False, "conditions_accounted": True, "source_clauses": []}
        kind = meaning.get("kind")
        if kind == "no_pref":
            base.update(no_preference=True, source_clauses=[{"quote": text, "kind": "no_preference", "targets": []}])
            return base
        if kind in ("need", "refuse_need"):
            n = meaning["need"]
            item = q.get("item") or self.world.items[0]["id"]
            field = n.get("reply_field", n["field"])
            if q.get("field") and "observed_property" in props:
                field = q["field"] if q["field"] in (n["field"], n.get("reply_field")) else field
            target = "new:" + str(item) + ":" + field
            body = text.split(", ", 1)[1].rstrip(".")
            change = {"action": action, "target": target, "field": field, "op": "eq", "value": n["value"], "unit": "", "hard": True, "quote": body}
            lead = text.split(",", 1)[0]
            if kind == "refuse_need":
                base["answers"] = [{"id": q["id"], "answer": False, "quote": lead}]
                base["source_clauses"] = [{"quote": lead, "kind": "answer", "targets": [q["id"]]}, {"quote": body, "kind": "change", "targets": [target]}]
            else:
                base["source_clauses"] = [{"quote": lead, "kind": "neutral", "targets": []}, {"quote": body, "kind": "change", "targets": [target]}]
            base["changes"] = [change]
            return base
        ans = meaning.get("answer")
        base["answers"] = [{"id": q["id"], "answer": ans, "quote": text}]
        base["source_clauses"] = [{"quote": text, "kind": "answer", "targets": [q["id"]]}]
        return base

    def output(self, payload, ctx):
        system = str(payload["messages"][0].get("content", "")) if payload.get("messages") else ""
        m = re.match(r"\s*(single\.[a-z_]+)", system)
        task = m.group(1) if m else None
        if task == "single.search" or task is None and "items" in ctx and "tools" in ctx and "query" in ctx and "observations" in ctx:
            self.tasks.append("search")
            return {"searches": []}
        if task not in (None, "single.request", "single.observe", "single.relation", "single.reply"):
            self.tasks.append("other:" + task)
            return {}
        if task == "single.request" or task is None and "query" in ctx and "tools" in ctx:
            self.tasks.append("request")
            c = self.world.contract(self.engine)
            if self.contract_mutator: self.contract_mutator(c, ctx)
            return c
        if "observation" in ctx and "tool" in ctx:
            self.tasks.append("observe")
            return self.observe(ctx)
        if "listing" in ctx:
            self.tasks.append("relation")
            return self.relation(ctx)
        if "question" in ctx and "reply" in ctx:
            self.tasks.append("reply")
            return self.reply(ctx)
        if "items" in ctx and "tools" in ctx:
            self.tasks.append("search")
            return {"searches": []}
        self.tasks.append("other:" + ",".join(sorted(ctx)[:6]))
        return {}

    def post(self, path, json_data=None):
        if path == "/environment/call":
            return self.world.respond(copy.deepcopy(json_data))
        payload = copy.deepcopy(json_data)
        self.requests.append(payload)
        ctx = json.loads(payload["messages"][-1]["content"])
        return {"model": payload["model"], "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(self.output(payload, ctx))}}],
                "usage": {"cost": 0.0001, "prompt_tokens": 10, "completion_tokens": 10}}

    def post_verbose(self, path, json_data=None):
        return SimpleNamespace(data=self.post(path, json_data=json_data), error=None)


def run(world, engine, **model_kw):
    agent = AGENTS[engine]
    model = ScriptedModel(world, engine, **model_kw)
    agent.ProxyClient = lambda **kw: model
    events = []
    agent.run_episode(world.episode(), telemetry=events)
    blocked = sorted({str(e.get("reason")) for e in events if e.get("event") == "blocked" and e.get("reason")})
    ep = [e for e in events if e.get("event") == "episode"]
    end = ep[-1] if ep else {}
    return SimpleNamespace(outcome=world.outcome, steps=len(world.calls), calls=[c["name"] for c in world.calls],
                           inference=len(model.requests), blocked=blocked, end=(end.get("stage"), end.get("outcome"), end.get("reason")),
                           events=events, messages=list(world.messages), replies=list(world.replies), model=model, world=world)


def line(label, r, verdict=""):
    out = [f"  [{label}] {r.outcome}  steps={r.steps} infer={r.inference} msgs={len(r.messages)} end={r.end}" + (f"  => {verdict}" if verdict else "")]
    out.append(f"      calls={r.calls}")
    for m, rep in zip(r.messages, r.replies):
        out.append(f"      Q: {m[:160]!r} -> A: {rep!r}")
    if r.blocked:
        out.append(f"      blocked={r.blocked}")
    return "\n".join(out)

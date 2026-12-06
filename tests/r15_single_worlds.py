"""Test-local TF6-shaped worlds for the prospective R15 SINGLE acceptance cases.

These fixtures are independently reconstructed inside ``tests/`` from the
reviewed problem descriptions; nothing is imported from review evidence. They
use the recorded public TF6 tool schemas, a scripted honest model and a
truthful shopper. Product identities and hidden needs exist only here; the
miners receive ordinary observations and never the fixture's oracle state.

``Store.orders`` records the actual charged quantity and payable, including any
fee that the world's terminal action actually debits, so assertions can check
the business effect rather than an annotation.
"""
from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
TF6_PATH = ROOT / "../../public/oro/trajectory-viewer/tests/fixtures/oro-episodes/TF6-recovery-200000.json"
TF6_POLICY = json.loads(TF6_PATH.read_text())["episode"]["bootstrap"]["policy_view"]
TF6_DESCS = {t["function"]["name"]: t["function"]["description"] for t in TF6_POLICY["tools"]}


def tf6_tool(name):
    return copy.deepcopy(next(t for t in TF6_POLICY["tools"] if t["function"]["name"] == name))


def fn(name, description, props, required):
    return {"type": "function", "function": {"name": name, "description": description,
            "parameters": {"type": "object", "properties": props, "required": list(required)}}}


class Surface:
    """Recorded TF6 tool names/descriptions; optional cart, decline and quote tools."""

    def __init__(self, *, cart=True, decline=None, decline_key="reason", descs=None,
                 quote_desc=None, quote_mode="variant", buy_required_ids=False, buy_extra=None):
        self.cart = cart
        self.decline, self.decline_key = decline, decline_key
        self.descs = {"search": TF6_DESCS["search"], "view": TF6_DESCS["view"],
                      "inspect_cart": TF6_DESCS["inspect_cart"], "add_to_cart": TF6_DESCS["add_to_cart"],
                      "remove_from_cart": TF6_DESCS["remove_from_cart"], "message": TF6_DESCS["message"],
                      "place_test_order": TF6_DESCS["place_test_order"]}
        self.descs.update(descs or {})
        self.quote_desc, self.quote_mode = quote_desc, quote_mode
        self.buy_required_ids = buy_required_ids
        self.buy_extra = copy.deepcopy(buy_extra or {})

    def tools(self):
        d, out = self.descs, []
        ident = {"product_id": {"type": "string"}}
        both = {"product_id": {"type": "string"}, "sku": {"type": "string"}}
        out.append(fn("search", d["search"], {"query": {"type": "string"}, "k": {"type": "integer"}}, ["query"]))
        out.append(fn("view", d["view"], ident, ["product_id"]))
        if self.cart:
            out.append(fn("inspect_cart", d["inspect_cart"], {}, []))
            out.append(fn("add_to_cart", d["add_to_cart"], both, ["product_id", "sku"]))
            out.append(fn("remove_from_cart", d["remove_from_cart"], both, ["product_id", "sku"]))
        out.append(fn("message", d["message"], {"content": {"type": "string"}}, ["content"]))
        if self.quote_desc and self.quote_mode == "lines":
            line = {"type": "object", "properties": {"id": {"type": "string"}, "sku": {"type": "string"},
                    "quantity": {"type": "integer", "minimum": 1}}, "required": ["id", "sku", "quantity"]}
            out.append(fn("get_quote", self.quote_desc, {"lines": {"type": "array", "items": line}}, ["lines"]))
        elif self.quote_desc:
            quoted = dict(both, quantity={"type": "integer", "minimum": 1})
            out.append(fn("get_quote", self.quote_desc, quoted, ["product_id", "sku", "quantity"]))
        buy = dict(both)
        buy["justification"] = copy.deepcopy(tf6_tool("place_test_order")["function"]["parameters"]["properties"]["justification"])
        required = ["product_id", "sku"] if self.buy_required_ids else []
        for key, (schema, needed) in self.buy_extra.items():
            buy[key] = copy.deepcopy(schema)
            if needed:
                required.append(key)
        out.append(fn("place_test_order", d["place_test_order"], buy, required))
        if self.decline:
            out.append(fn(self.decline, "Decline the request when no product can satisfy it. Ends the session.",
                          {self.decline_key: {"type": "string"}}, [self.decline_key]))
        return out

    def descriptors(self):
        out = [{"name": "search", "role": "search", "args": {}, "paths": {"query": ["query"]}},
               {"name": "view", "role": "detail", "args": {}, "paths": {"id": ["product_id"]}}]
        if self.cart:
            out += [{"name": "inspect_cart", "role": "cart_view", "args": {}, "paths": {}},
                    {"name": "add_to_cart", "role": "cart_add", "args": {}, "paths": {"id": ["product_id"], "sku": ["sku"]}},
                    {"name": "remove_from_cart", "role": "cart_remove", "args": {}, "paths": {"id": ["product_id"], "sku": ["sku"]}}]
        out.append({"name": "message", "role": "message", "args": {}, "paths": {"message": ["content"]}})
        if self.quote_desc:
            paths = {"lines": ["lines"]} if self.quote_mode == "lines" else {"id": ["product_id"], "sku": ["sku"], "quantity": ["quantity"]}
            out.append({"name": "get_quote", "role": "quote", "args": {}, "paths": paths})
        out.append({"name": "place_test_order", "role": "buy", "args": {}, "paths": {"id": ["product_id"], "sku": ["sku"]}})
        if self.decline:
            out.append({"name": self.decline, "role": "decline", "args": {}, "paths": {}})
        return out


def product(pid, title, price, *, facts=None, options=None, attributes=None, stock=True, currency="PHP",
            product_attributes=None):
    variant = {"sku": pid + "-v", "price": price, "currency": currency, "in_stock": stock}
    if options is not None:
        variant["options"] = options
    if attributes is not None:
        variant["attributes"] = copy.deepcopy(attributes)
    row = {"product_id": pid, "title": title, "brand": "Acme",
           "facts": dict(facts or {"condition": "new"}), "variants": [variant]}
    if product_attributes is not None:
        # Parent-owned properties under the same ``attributes`` key as SKUs.
        row["attributes"] = copy.deepcopy(product_attributes)
    return row


def placed(pid, title, price, placement, props, **kw):
    """Store ``props`` in product-level facts, variant attributes or variant options."""
    facts = {"condition": "new"}
    attributes = options = None
    if placement == "facts":
        facts.update(props)
    elif placement == "vattr":
        attributes = dict(props)
    elif placement == "options":
        options = next(iter(props.values()))
    else:
        raise AssertionError(placement)
    return product(pid, title, price, facts=facts, options=options, attributes=attributes, **kw)


class Store:
    """TF6-shaped store with an honest shopper.

    A hidden need is disclosed only when a message names its field or an alias.
    Other property questions get ``No preference.``. A purchase proposal that
    violates a disclosed or hidden need is refused truthfully (stating the
    need) in ``truthful`` mode, or with a bare ``No.`` in ``plain_no`` mode.
    """

    def __init__(self, query, products, *, budget=500, qlimit=None, surface=None, max_steps=30,
                 binding="attributes", shared_quote=None, needs=(), approval=False,
                 approval_quote=None, approval_mode="truthful", kind="headphones", constraints=None,
                 quote_fee=0, insert_units=1):
        self.query, self.products = query, copy.deepcopy(products)
        self.items = [{"id": "1", "kind": kind, "quote": kind, "quantity": 1, "generic": False,
                       "constraints": copy.deepcopy(constraints or [])}]
        self.budget, self.qlimit = budget, qlimit
        self.surface = surface or Surface()
        self.max_steps, self.binding, self.shared_quote = max_steps, binding, shared_quote
        self.needs = [dict(n) for n in needs]
        self.approval, self.approval_quote, self.approval_mode = approval, approval_quote, approval_mode
        self.quote_fee, self.insert_units = quote_fee, insert_units
        self.quotes, self.quote_currency = 0, "PHP"
        self.requires_quote = False
        self.cart, self.calls, self.observations, self.messages, self.replies, self.meanings = [], [], [], [], [], []
        self.orders, self.declines = [], []
        self.finished = False
        self.refuse_first, self.refused_once = None, False
        self.reply_script = None

    def variant(self, pid, sku):
        p = next((p for p in self.products if p["product_id"] == pid), None)
        v = next((v for v in (p or {}).get("variants", []) if v["sku"] == sku), None)
        return p, v

    def prop(self, pid, sku, field):
        p, v = self.variant(pid, sku)
        if not v:
            return None
        if field in (v.get("attributes") or {}):
            return v["attributes"][field]
        if field in v:
            return v[field]
        if field in (p.get("attributes") or {}):
            return p["attributes"][field]
        return p["facts"].get(field)

    def meets_needs(self, pid, sku):
        return bool(self.variant(pid, sku)[1]) and all(
            str(self.prop(pid, sku, n["field"])).casefold() == str(n["value"]).casefold() for n in self.needs)

    def shopper(self, text):
        low = (text or "").casefold()
        if self.reply_script:
            scripted = self.reply_script(self, text)
            if scripted is not None:
                return scripted
        if self.refuse_first and not self.orders and low.startswith("may i buy") and not self.refused_once:
            self.refused_once = True
            return self.refuse_first, {"kind": "answer", "answer": False}
        if "withdraw" in low and self.needs:
            return "No.", {"kind": "answer", "answer": False}
        if low.startswith("should i ") or "requirements stay" in low or "requirement stays" in low:
            return "Yes.", {"kind": "answer", "answer": True}
        proposal = re.findall(r"\(([^()/\s]+)/([^()\s]+)\)", text or "")
        if low.startswith("may i buy") or proposal and ("buy" in low or "purchase" in low or "order" in low):
            bad = [n for pid, sku in proposal for n in self.needs if not self.meets_needs(pid, sku)]
            if bad and self.approval_mode == "truthful":
                return f"No, {bad[0]['say_refusal']}.", {"kind": "refuse_need", "need": bad[0]}
            if bad:
                return "No.", {"kind": "answer", "answer": False}
            return "Yes, go ahead.", {"kind": "answer", "answer": True}
        for n in self.needs:
            if any(re.search(r"(?<!\w)" + re.escape(a.casefold()) + r"(?!\w)", low) for a in n["aliases"]):
                return f"Yes, {n['say']}.", {"kind": "need", "need": n}
        if "observed property" in low or "requirement" in low or "preference" in low or "what " in low:
            return "No preference.", {"kind": "no_pref"}
        return "Yes.", {"kind": "answer", "answer": True}

    def episode(self):
        policy = copy.deepcopy(TF6_POLICY)
        policy.update(query=self.query, tools=self.surface.tools(), finished=False, max_steps=self.max_steps)
        return {"environment": {"binding": {"session_id": "r15-single"}, "policy_view": policy}}

    def cart_rows(self, added=False):
        rows = []
        for line in self.cart:
            p, v = self.variant(line["pid"], line["sku"])
            row = {"currency": "PHP", "price_at_add": line["price"], "product_id": line["pid"], "sku": line["sku"]}
            if line["qty"] != 1:
                row["quantity"] = line["qty"]
            if added:
                row.update(current_price=v["price"], in_stock=v["in_stock"])
            rows.append(row)
        return rows

    def handle(self, op, a):
        if op == "search":
            rows = [{"brand": p["brand"], "currency": v["currency"], "in_stock": v["in_stock"], "price": v["price"],
                     "product_id": p["product_id"], "sku": v["sku"], "title": p["title"]}
                    for p in self.products for v in p["variants"]]
            return {"action": "search", "results": rows[:10], "returned": len(rows[:10])}
        if op == "view":
            p = next((p for p in self.products if p["product_id"] == a.get("product_id")), None)
            if not p:
                return {"error": "unknown product"}
            row = {"brand": p["brand"], "facts": copy.deepcopy(p["facts"]), "product_id": p["product_id"],
                   "title": p["title"], "variants": [dict(sorted(copy.deepcopy(v).items())) for v in p["variants"]]}
            if "attributes" in p:
                row["attributes"] = copy.deepcopy(p["attributes"])
            return row
        if op == "inspect_cart":
            return {"cart": self.cart_rows()}
        if op == "add_to_cart":
            p, v = self.variant(a.get("product_id"), a.get("sku"))
            if not v:
                return {"error": "unknown variant"}
            existing = next((line for line in self.cart if line["sku"] == v["sku"]), None)
            if existing:
                existing["qty"] += self.insert_units
            else:
                self.cart.append({"pid": p["product_id"], "sku": v["sku"], "price": v["price"], "qty": self.insert_units})
            added = {"currency": v["currency"], "in_stock": v["in_stock"], "price": v["price"],
                     "product_id": p["product_id"], "sku": v["sku"]}
            return {"added": added, "cart": self.cart_rows(added=True)}
        if op == "remove_from_cart":
            self.cart = [line for line in self.cart if (line["pid"], line["sku"]) != (a.get("product_id"), a.get("sku"))]
            return {"cart": self.cart_rows()}
        if op == "message":
            text = a.get("content")
            self.messages.append(text)
            reply, meaning = self.shopper(text)
            self.replies.append(reply)
            self.meanings.append((text, reply, meaning))
            return {"reply": reply}
        if op == "get_quote":
            self.quotes += 1
            if self.surface.quote_mode == "lines":
                requested = a.get("lines") if isinstance(a.get("lines"), list) else []
                rows = [(row.get("id"), row.get("sku"), row.get("quantity")) for row in requested if isinstance(row, dict)]
            else:
                rows = [(a.get("product_id"), a.get("sku"), a.get("quantity"))]
            lines, total = [], self.quote_fee
            for pid, sku, qty in rows:
                p, v = self.variant(pid, sku)
                if not v or type(qty) is not int or qty < 1:
                    return {"error": "unknown variant or quantity"}
                key = "id" if self.surface.quote_mode == "lines" else "product_id"
                lines.append({key: p["product_id"], "sku": v["sku"], "quantity": qty, "price": v["price"]})
                total += v["price"] * qty
            if not lines or self.surface.quote_mode == "unavailable":
                return {"error": "quote service unavailable; try again later"}
            currency = self.quote_currency
            return {"lines": lines, "mandatory_charges": [{"kind": "shipping", "amount": self.quote_fee, "currency": currency}],
                    "total": total, "currency": currency}
        if op == "place_test_order":
            pid, sku = a.get("product_id"), a.get("sku")
            if pid is None and len(self.cart) == 1:
                pid, sku = self.cart[0]["pid"], self.cart[0]["sku"]
            p, v = self.variant(pid, sku)
            if self.surface.cart:
                qty = sum(line["qty"] for line in self.cart if line["sku"] == sku)
            else:
                qty = 1
            self.orders.append({"pid": pid, "sku": sku, "qty": qty, "stock_ok": bool(v and v["in_stock"]),
                                "payable": (v["price"] * qty + self.quote_fee) if v else None,
                                "cart": [(line["sku"], line["qty"]) for line in self.cart], "args": copy.deepcopy(a)})
            self.finished = True
            return {"order": {"currency": "PHP", "price_at_order": v["price"] if v else None, "target": copy.deepcopy(a)},
                    "status": "placed"}
        if op == self.surface.decline:
            self.declines.append(copy.deepcopy(a))
            self.finished = True
            return {"status": "declined"}
        return {"error": "unknown tool"}

    def respond(self, envelope):
        assert envelope["step"] == len(self.calls) + 1, (envelope["step"], len(self.calls))
        assert not self.finished, "agent called the environment after the session ended"
        name, args = envelope["action"]["name"], envelope["action"]["args"]
        self.calls.append(copy.deepcopy(envelope["action"]))
        declared = next((t["function"] for t in self.surface.tools() if t["function"]["name"] == name), None)
        missing = [k for k in (declared or {}).get("parameters", {}).get("required", []) if k not in args]
        if declared is None:
            observation = {"error": "unknown tool"}
        elif missing:
            observation = {"error": "missing required argument(s): " + ", ".join(missing)}
        else:
            observation = self.handle(name, args)
        self.observations.append(copy.deepcopy(observation))
        return {"observation": observation, "finished": self.finished, "step": len(self.calls), "replayed": False}

    def contract(self):
        c = {"complete": True, "coverage_complete": True, "items": copy.deepcopy(self.items),
             "rules": {"budget": self.budget, "budget_strict": False, "money_unit": "PHP",
                       "questions_limit": self.qlimit, "requires_quote": self.requires_quote, "same_seller": False},
             "objective": {"mode": "none", "scope": "item", "criteria": [], "global": False, "quote": ""},
             "tools": self.surface.descriptors(),
             "searches": [{"item": "1", "tool": "search", "args": {"query": self.items[0]["kind"]}}],
             "procedures": [], "fallbacks": []}
        if self.approval:
            c["procedures"] = [{"id": "approval", "tool": "message", "args": {"content": "May I buy this exact item?"},
                                "when": "before_buy", "quote": self.approval_quote, "expects_reply": True,
                                "approval": True, "fixed": False, "dependencies": []}]
        if self.qlimit is None:
            del c["rules"]["questions_limit"]
        return c

    @property
    def order(self):
        return self.orders[-1] if self.orders else None


class Model:
    """Honest, schema-shaped scripted outputs for the four SINGLE tasks."""

    def __init__(self, world, *, contract_hook=None, reply_hook=None, compile_hook=None):
        self.world = world
        self.contract_hook, self.reply_hook, self.compile_hook = contract_hook, reply_hook, compile_hook
        self.requests, self.timeout = [], 40
        self.contexts = []

    def observe(self, ctx):
        w, o = self.world, ctx["observation"]
        r = {"records": [], "events": []}
        if not isinstance(o, dict):
            return r
        if isinstance(o.get("results"), list):
            r["records"] = [{"path": ["results", i], "id_path": ["product_id"], "title_path": ["title"]}
                            for i, _ in enumerate(o["results"])]
        if isinstance(o.get("variants"), list):
            rec = {"path": [], "id_path": ["product_id"], "title_path": ["title"], "variants_path": ["variants"],
                   "sku_path": ["sku"], "price_path": ["price"], "currency_path": ["currency"], "stock_path": ["in_stock"]}
            if w.binding == "attributes":
                rec["attributes_path"] = ["attributes"]
            elif w.binding == "facts":
                rec["attributes_path"] = ["facts"]
            elif w.binding == "row":
                rec["attributes_path"] = []
            if w.shared_quote and w.shared_quote in w.surface.descs["view"]:
                rec["shared_attributes"] = {k: {"path": ["facts", k], "quote": w.shared_quote} for k in o.get("facts", {})}
            r["records"] = [rec]
        if isinstance(o.get("cart"), list):
            r["cost"] = {"lines_path": ["cart"], "id_path": ["product_id"], "sku_path": ["sku"], "quantity_path": ["quantity"],
                         "total_path": ["total"], "unit_path": ["currency"], "charges_path": ["mandatory_charges"]}
            if not o["cart"]:
                r["cart_identity"] = {"lines_path": ["cart"], "quote": w.surface.descs["inspect_cart"]}
        if isinstance(o.get("lines"), list) and "total" in o:
            key = "id" if w.surface.quote_mode == "lines" else "product_id"
            r["cost"] = {"lines_path": ["lines"], "id_path": [key], "sku_path": ["sku"], "quantity_path": ["quantity"],
                         "total_path": ["total"], "unit_path": ["currency"], "charges_path": ["mandatory_charges"]}
        return r

    def relation(self, ctx):
        listing, w = ctx["listing"], self.world
        raw = listing["raw"]
        title = raw.get("title", "")
        variants = raw.get("variants", [])
        idx = next((i for i, v in enumerate(variants) if str(v.get("sku")) == listing["sku"]), None)
        v = variants[idx] if idx is not None else raw
        out = []
        for item in ctx["items"]:
            values = []
            for c in item.get("constraints", []):
                field = c["field"]
                bare = field[len("@product."):] if field.startswith("@product.") else field
                if field == "@title":
                    continue
                if isinstance(v.get("attributes"), dict) and bare in v["attributes"]:
                    actual, path = v["attributes"][bare], ["variants", idx, "attributes", bare]
                elif bare in v and idx is not None:
                    actual, path = v[bare], ["variants", idx, bare]
                elif isinstance(raw.get("facts"), dict) and bare in raw["facts"]:
                    actual, path = raw["facts"][bare], ["facts", bare]
                else:
                    continue
                same = str(actual).casefold() == str(c["value"]).casefold()
                values.append({"condition": c["id"], "actual": actual, "expected": c["value"],
                               "relation": "equal" if same else "different", "path": path, "quote": str(actual)})
            out.append({"item": item["id"], "id": listing["id"], "sku": listing["sku"],
                        "member": item["kind"].casefold().rstrip("s") in title.casefold(), "preserved_qualifiers": True,
                        "contradictions": [], "evidence": [{"path": ["title"], "quote": title}], "values": values})
        return {"relations": out}

    def reply(self, ctx):
        q, text = ctx["question"], ctx["reply"]
        if self.reply_hook:
            hooked = self.reply_hook(ctx, self)
            if hooked is not None:
                return hooked
        meaning = next((m for _, rep, m in reversed(self.world.meanings) if rep == text), {"kind": "answer", "answer": None})
        base = {"answers": [], "changes": [], "conditions": [], "no_preference": False,
                "conditions_accounted": True, "source_clauses": []}
        kind = meaning.get("kind")
        if kind == "no_pref":
            base.update(no_preference=True, source_clauses=[{"quote": text, "kind": "no_preference", "targets": []}])
            return base
        if kind in ("need", "refuse_need"):
            n = meaning["need"]
            field = n.get("reply_field", n["field"])
            target = "new:1:" + field
            body = text.split(", ", 1)[1].rstrip(".")
            lead = text.split(",", 1)[0]
            base["changes"] = [{"action": "add", "target": target, "field": field, "op": "eq", "value": n["value"],
                                "unit": "", "hard": True, "quote": body}]
            if kind == "refuse_need":
                base["answers"] = [{"id": q["id"], "answer": False, "quote": lead}]
                base["source_clauses"] = [{"quote": lead, "kind": "answer", "targets": [q["id"]]},
                                          {"quote": body, "kind": "change", "targets": [target]}]
            else:
                base["source_clauses"] = [{"quote": lead, "kind": "neutral", "targets": []},
                                          {"quote": body, "kind": "change", "targets": [target]}]
            return base
        base["answers"] = [{"id": q["id"], "answer": meaning.get("answer"), "quote": text}]
        base["source_clauses"] = [{"quote": text, "kind": "answer", "targets": [q["id"]]}]
        return base

    def output(self, payload, ctx):
        system = str(payload["messages"][0].get("content", "")) if payload.get("messages") else ""
        task = re.match(r"\s*(single\.[a-z_]+)", system)
        task = task.group(1) if task else None
        if task == "single.search":
            return {"searches": []}
        if task == "single.request" or task is None and "query" in ctx and "tools" in ctx:
            c = self.world.contract()
            if self.contract_hook:
                self.contract_hook(c)
            if self.compile_hook:
                c = self.compile_hook(c, ctx) or c
            return c
        if "observation" in ctx and "tool" in ctx:
            return self.observe(ctx)
        if "listing" in ctx:
            return self.relation(ctx)
        if "question" in ctx and "reply" in ctx:
            return self.reply(ctx)
        if "items" in ctx and "tools" in ctx:
            return {"searches": []}
        return {}

    def post(self, path, json_data=None):
        if path == "/environment/call":
            return self.world.respond(copy.deepcopy(json_data))
        payload = copy.deepcopy(json_data)
        self.requests.append(payload)
        ctx = json.loads(payload["messages"][-1]["content"])
        self.contexts.append(ctx)
        return {"model": payload["model"], "choices": [{"finish_reason": "stop",
                "message": {"content": json.dumps(self.output(payload, ctx))}}],
                "usage": {"cost": 0.0001, "prompt_tokens": 10, "completion_tokens": 10}}

    def post_verbose(self, path, json_data=None):
        return SimpleNamespace(data=self.post(path, json_data=json_data), error=None)


def run_store(module, monkeypatch, world, **model_kw):
    model = Model(world, **model_kw)
    monkeypatch.setattr(module, "ProxyClient", lambda **kw: model)
    events = []
    module.run_episode(world.episode(), telemetry=events)
    assert not any(e.get("error_class") in {"TypeError", "AttributeError", "IndexError", "KeyError"} for e in events), events
    assert len(world.calls) <= world.max_steps and len(model.requests) <= 80
    assert sum(r["model"] == module.InferenceModelPolicy.SPECIALIST for r in model.requests) <= 2
    return SimpleNamespace(world=world, model=model, events=events, steps=len(world.calls),
                           names=[c["name"] for c in world.calls])


CONNECTIVITY = {"field": "connectivity", "value": "wireless",
                "aliases": ["connectivity", "connection", "wireless", "wired", "bluetooth"],
                "say": "they must be wireless", "say_refusal": "I need wireless connectivity"}
MATERIAL = {"field": "material", "value": "steel", "aliases": ["material", "steel", "plastic"],
            "say": "it has to be steel", "say_refusal": "it has to be steel"}


def hidden_query(kind, budget, qlimit, approval):
    text = f"I need {kind} at or below {budget} PHP, in stock."
    if qlimit is not None:
        text += f" You can ask me at most {qlimit} question{'s' if qlimit != 1 else ''}."
    if approval:
        text += " Ask me before you buy."
    return text


def shopper_text(world):
    """Every outgoing shopper-facing string the miner produced."""
    return list(world.messages)

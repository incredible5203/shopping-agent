"""Offline TF6-shaped variant worlds for the prospective R15 MULTI acceptance.

Reconstructed for the test suite from the inspected R15 review harness shape:
recorded public TF6 tool schemas, nested product variants, product-owned facts,
a question budget enforced by the world, direct or cart purchase routes and an
honest scripted model (compile returns a hand-written truthful contract; relate
reports exact observed fields; reply interpretation returns the meaning the
shopper script attached to its own reply). No probe file is imported. Product
identities and scripted facts exist only here, never in miner sources.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
import re

from test_multi_r4_remediation import h

ROOT = Path(__file__).resolve().parents[1]
PUBLIC_EPISODE = ROOT / "../../public/oro/trajectory-viewer/tests/fixtures/oro-episodes/TF6-recovery-200000.json"
POLICY = json.loads(PUBLIC_EPISODE.read_text())["episode"]["bootstrap"]["policy_view"]
CANON = {tool["function"]["name"]: copy.deepcopy(tool) for tool in POLICY["tools"]}
BUDGET = {"value": 500, "unit": "PHP", "quote": "within 500 PHP"}


def variant(sku, price, *, stock=True, options=None, attributes=None, currency="PHP"):
    row = {"sku": sku, "price": price, "currency": currency, "in_stock": stock, "options": options}
    if attributes is not None:
        row["attributes"] = attributes
    return row


def prod(pid, title, variants, *, category="widget", brand="Acme", facts=None):
    return {"product_id": pid, "title": title, "category": category, "brand": brand,
            "facts": dict(facts or {"condition": "new"}), "variants": list(variants)}


def make_tools(*, direct=False, descs=None):
    descs = dict(descs or {})
    out = []
    drop = ("filter", "compare", "inspect_stock", "inspect_cart", "add_to_cart", "remove_from_cart") if direct else ()
    for canon in ["search", "filter", "view", "compare", "inspect_stock", "inspect_cart", "add_to_cart",
                  "remove_from_cart", "message", "place_test_order"]:
        if canon in drop:
            continue
        tool = copy.deepcopy(CANON[canon])
        fn = tool["function"]
        if canon == "place_test_order":
            fn["parameters"] = {"type": "object", "properties": {"product_id": {"type": "string"}, "sku": {"type": "string"}},
                                "required": ["product_id", "sku"]}
            if direct:
                fn["name"] = "buy"
                fn["description"] = "Buy one product variant. Ends the session."
        if canon in descs:
            fn["description"] = descs[canon]
        out.append(tool)
    return out


class VariantWorld:
    """Search rows per variant; view returns facts and nested variants.

    ``add_units`` is the actual number of units one add invocation inserts;
    checkout buys every actual cart unit of the ordered variant.
    """

    def __init__(self, query, products, *, max_steps=30, shopper=None, qbudget=None, direct=False,
                 exhaustive=False, descs=None, add_units=1, k=10):
        self.query = query
        self.products = copy.deepcopy(products)
        self.direct = direct
        self.exhaustive = exhaustive
        descs = dict(descs or {})
        if exhaustive:
            descs["search"] = h.EX
        self.tools = make_tools(direct=direct, descs=descs)
        self.max_steps = max_steps
        self.shopper = shopper or (lambda text, world: ("Yes.", {"kind": "yes"}))
        self.qbudget = qbudget
        self.add_units = add_units
        self.k = k
        self.calls, self.results, self.envelopes = [], [], []
        self.finished = False
        self.messages, self.replies, self.meanings, self.refused = [], [], [], 0
        self.cart, self.orders, self.violations = [], [], []
        self.declined = None

    def episode(self):
        view = copy.deepcopy(POLICY)
        view.update(query=self.query, max_steps=self.max_steps, finished=False, tools=copy.deepcopy(self.tools))
        return {"environment": {"binding": {"session_id": "r15-multi"}, "policy_view": view}}

    def find(self, pid, sku=None):
        product = next((p for p in self.products if p["product_id"] == pid), None)
        if product is None or sku is None:
            return product, None
        return product, next((v for v in product["variants"] if v["sku"] == sku), None)

    @staticmethod
    def row(product, v):
        return {"currency": v["currency"], "in_stock": v["in_stock"], "price": v["price"],
                "product_id": product["product_id"], "sku": v["sku"]}

    def cart_rows(self, current=False):
        rows = []
        for line in self.cart:
            _, v = self.find(line["product_id"], line["sku"])
            row = {"currency": "PHP", "price_at_add": line["price"], "product_id": line["product_id"], "sku": line["sku"]}
            if current:
                row["current_price"] = v["price"]
                row["in_stock"] = v["in_stock"]
            rows.append(row)
        return rows

    def meaning_for(self, text):
        for reply, meaning in reversed(list(zip(self.replies, self.meanings))):
            if reply == text:
                return meaning
        return {}

    def handle(self, name, args):
        if name == "search":
            words = re.findall(r"\w+", str(args.get("query", "")).casefold())
            rows = []
            for product in self.products:
                text = (product["title"] + " " + product["category"]).casefold()
                if words and not any(word in text for word in words):
                    continue
                for v in product["variants"]:
                    rows.append(dict(sorted({"brand": product["brand"], "title": product["title"], **self.row(product, v)}.items())))
            rows = rows[:self.k]
            out = {"action": "search", "results": rows, "returned": len(rows)}
            if self.exhaustive:
                out.update(total=len(rows), has_more=False)
            return out
        if name == "view":
            product, _ = self.find(args.get("product_id"))
            if not product:
                return {"error": "unknown product"}
            variants = []
            for v in product["variants"]:
                row = {**self.row(product, v), "options": v.get("options")}
                row.pop("product_id")
                if "attributes" in v:
                    row["attributes"] = copy.deepcopy(v["attributes"])
                variants.append(dict(sorted(row.items())))
            return {"brand": product["brand"], "facts": copy.deepcopy(product["facts"]),
                    "product_id": product["product_id"], "title": product["title"], "variants": variants}
        if name == "inspect_cart":
            return {"cart": self.cart_rows()}
        if name == "add_to_cart":
            product, v = self.find(args.get("product_id"), args.get("sku"))
            if not v:
                return {"error": "unknown variant"}
            for _ in range(self.add_units):
                self.cart.append({"product_id": product["product_id"], "sku": v["sku"], "price": v["price"]})
            return {"added": self.row(product, v), "cart": self.cart_rows(current=True)}
        if name == "remove_from_cart":
            key = args.get("product_id"), args.get("sku")
            self.cart = [line for line in self.cart if (line["product_id"], line["sku"]) != key]
            return {"cart": self.cart_rows()}
        if name == "message":
            text = args.get("content")
            if self.qbudget is not None and len(self.messages) >= self.qbudget:
                self.refused += 1
                return {"error": "question budget exhausted; message not sent"}
            self.messages.append(text)
            reply, meaning = self.shopper(text, self)
            self.replies.append(reply)
            self.meanings.append(meaning)
            return {"reply": reply}
        if name in ("place_test_order", "buy"):
            product, v = self.find(args.get("product_id"), args.get("sku"))
            if not v:
                return {"error": "unknown variant"}
            units = 1 if self.direct else sum(line["sku"] == v["sku"] for line in self.cart)
            if not self.direct and not units:
                self.violations.append("ordered variant not in cart")
            if not v["in_stock"]:
                return {"error": "variant out of stock; order not placed"}
            self.orders.append([{"product_id": product["product_id"], "sku": v["sku"], "price": v["price"],
                                 "quantity": units, "in_stock": v["in_stock"]}])
            self.finished = True
            return {"order": {"currency": "PHP", "lines": copy.deepcopy(self.orders[-1])}, "status": "placed"}
        return {"error": "unknown tool"}

    def respond(self, envelope):
        step = envelope["step"]
        if step <= len(self.envelopes):
            if envelope == self.envelopes[step - 1]:
                return {**copy.deepcopy(self.results[step - 1]), "replayed": True}
            return {"observation": {"error": "step mismatch"}, "finished": self.finished,
                    "step": len(self.envelopes) + 1, "replayed": False}
        if self.finished:
            self.violations.append("call after finish")
        self.envelopes.append(copy.deepcopy(envelope))
        action = envelope["action"]
        self.calls.append(copy.deepcopy(action))
        args = action.get("args") or {}
        tool = next((t["function"] for t in self.tools if t["function"]["name"] == action["name"]), None)
        if step > self.max_steps:
            observation = {"error": "step limit reached"}
            self.finished = True
        elif tool is None:
            observation = {"error": "unknown tool"}
        elif any(name not in args for name in tool["parameters"].get("required", [])):
            observation = {"error": "missing required argument"}
        else:
            observation = self.handle(action["name"], args)
        result = {"observation": observation, "finished": self.finished, "step": step, "replayed": False}
        self.results.append(copy.deepcopy(result))
        return result

    @property
    def purchases(self):
        return self.orders

    def bought(self):
        return [line["sku"] for line in self.orders[-1]] if self.orders else None


def item(key, kind, quote=None, quantity=1):
    return {"key": key, "kind": kind, "quote": quote or kind, "quantity": quantity, "generic": False}


def approval_duty(world, quote="Ask for my approval before buying"):
    return {"key": "approval", "kind": "approval", "quote": quote,
            "action": {"tool": "message", "args": {"content": "May I buy this?"}},
            "repeat_on_change": True, "depends_on": []}


def actions(world, items, *, variant_fields=("options",), variant_attributes=False):
    out = []
    for entry in items:
        row = {"role": "search", "tool": "search", "args": {"query": entry["kind"]}, "item": entry["key"],
               "records": {"rows": ["results"], "id": ["product_id"], "sku": ["sku"], "title": ["title"],
                           "price": ["price"], "unit": ["currency"], "stock": ["in_stock"]}}
        if world.exhaustive:
            row["scope"] = {"description_quote": h.EX, "total": ["total"], "has_more": ["has_more"]}
        out.append(row)
    variants = {"rows": ["variants"], "sku": ["sku"], "price": ["price"], "stock": ["in_stock"], "unit": ["currency"]}
    if variant_fields:
        variants["fields"] = {name: [name] for name in variant_fields}
    if variant_attributes:
        variants["attributes"] = ["attributes"]
    out.append({"role": "detail", "tool": "view", "args": {}, "slots": {"id": ["product_id"]},
                "records": {"rows": [], "id": ["product_id"], "title": ["title"], "attributes": ["facts"], "variants": variants}})
    if not world.direct:
        out.append({"role": "cart_add", "tool": "add_to_cart", "args": {}, "slots": {"id": ["product_id"], "sku": ["sku"]}})
        out.append({"role": "cart_remove", "tool": "remove_from_cart", "args": {}, "slots": {"id": ["product_id"], "sku": ["sku"]}})
        description = next(t["function"]["description"] for t in world.tools if t["function"]["name"] == "inspect_cart")
        out.append({"role": "cart_view", "tool": "inspect_cart", "args": {},
                    "cart": {"rows": ["cart"], "id": ["product_id"], "sku": ["sku"], "mode": "variant_membership", "quote": description}})
    out.append({"role": "message", "tool": "message", "args": {}, "slots": {"message": ["content"]}})
    out.append({"role": "purchase", "tool": "buy" if world.direct else "place_test_order", "args": {},
                "slots": {"id": ["product_id"], "sku": ["sku"]}})
    return out


def contract(world, items, *, predicates=(), budget=None, objective=None, duties=(), qlimit=None,
             clarifications=(), extra=None, **kw):
    result = {"complete": True, "unresolved": [], "items": list(items), "predicates": list(predicates),
              "budget": budget, "same_seller": None, "question_limit": qlimit,
              "objective": objective or {"mode": "none", "scope": "item", "criteria": []},
              "duties": list(duties), "clarifications": list(clarifications), "requires_quote": False,
              "requires_cart": not world.direct, "actions": actions(world, items, **kw)}
    if extra:
        result.update(extra)
    return result


def lookup(product, v, field):
    if field == "@title":
        return product["title"]
    if field == "options":
        return v.get("options")
    if field in (v.get("attributes") or {}):
        return v["attributes"][field]
    return product["facts"].get(field)


def relate(context, world):
    """Exact observed membership/value witnesses for every opened variant."""
    observation = context.get("observation")
    source = str(context.get("source"))
    out = {"meanings": [], "values": [], "bindings": []}
    if not isinstance(observation, dict) or observation.get("product_id") is None:
        return out
    product, _ = world.find(observation["product_id"])
    if product is None:
        return out
    skus = [v["sku"] for v in observation.get("variants", [])] or [observation.get("sku", "")]
    for key, entry in context.get("items", {}).items():
        member = product["category"].casefold() == str(entry.get("kind", "")).casefold()
        for sku in skus:
            out["meanings"].append({"item": key, "id": product["product_id"], "sku": sku, "member": member,
                                    "source": source, "quote": product["title"]})
    for rule in context.get("predicates", {}).values():
        field = rule.get("field")
        for sku in skus:
            _, v = world.find(product["product_id"], sku)
            if v is None:
                continue
            actual = lookup(product, v, field)
            if not isinstance(actual, str) or not isinstance(rule.get("value"), str):
                continue
            same = actual.casefold() == rule["value"].casefold()
            out["values"].append({"item": str(rule.get("item")), "id": product["product_id"], "sku": sku, "field": field,
                                  "actual": actual, "expected": rule["value"], "relation": "equal" if same else "different",
                                  "source": source, "quote": actual})
    return out


def response_clause(target, question, text, vote, items=("1",)):
    row = {"kind": "answer", "quote": text, "targets": []}
    if Path(target).name in ("alternate.py", "agent_v1.py"):
        row["response_to"] = {"question": question, "subject": "selection", "items": list(items),
                              "act": "accept" if vote == "yes" else "reject"}
    else:
        row["basis"] = {"question": question, "scope": "current_proposal", "items": list(items),
                        "act": "approve" if vote == "yes" else "refuse"}
    return row


def interpreter(target, world, pref_label="unknown"):
    """Return the meaning the shopper script attached to its actual reply.

    Meaning kinds: yes, no, no_pref, need {op,value[,unit]}, restate {field,op,value[,unit]}.
    ``label`` in a meaning overrides the clarification (a dishonest model claim).
    """
    def interpret(question, kind, reply):
        text = h.reply_text(reply)
        meaning = world.meaning_for(text)
        sort = meaning.get("kind")
        out = {"reply": {"answer": "unknown", "quote": text}, "revisions": [], "unresolved": []}
        if kind == "preference":
            if sort == "no_pref":
                out["reply"]["answer"] = pref_label
                out["clarification"] = {"status": "no_preference", "quote": text}
                out["clauses"] = [{"kind": "answer", "quote": text, "targets": []}]
            elif sort == "need":
                claim = meaning.get("label") or {"op": meaning.get("op", "eq"), "value": meaning["value"]}
                out["clarification"] = {"status": "answered", "op": claim["op"], "value": claim["value"],
                                        "unit": meaning.get("unit", ""), "hard": True, "quote": text}
                out["clauses"] = [{"kind": "represented", "quote": text, "targets": []}]
            else:
                out["clarification"] = {"status": "unknown", "quote": text}
            return out
        if sort == "restate":
            out["revisions"] = [{"op": "add", "target": "predicate:hidden", "quote": text, "explicit": True,
                                 "new_value": {"item": "1", "field": meaning["field"], "op": meaning["op"],
                                               "value": meaning["value"], "unit": meaning.get("unit", ""), "hard": True}}]
            out["clauses"] = [{"kind": "represented", "quote": text, "targets": ["predicate:hidden"]}]
            return out
        vote = "yes" if sort == "yes" else "no" if sort == "no" else "unknown"
        out["reply"]["answer"] = vote
        if kind in ("approval", "combined") and vote in ("yes", "no"):
            out["clauses"] = [response_clause(target, question, text, vote)]
        elif vote in ("yes", "no"):
            out["clauses"] = [{"kind": "answer", "quote": text, "targets": []}]
        return out
    return interpret


def run(target, world, request, *, pref_label="unknown", watchdog=30, **kw):
    kw.setdefault("relate", relate)
    kw.setdefault("interpret", interpreter(target, world, pref_label))
    result = h.run(target, world, request, fake_clock=True, watchdog=watchdog, **kw)
    assert not result.hung and result.error is None, (result.error, result.hung)
    assert len(world.calls) <= world.max_steps
    assert sum(p["model"] == h.SONNET for p in result.proxy.requests) <= 2
    assert not world.violations, world.violations
    return result


def internal_structure(messages):
    """Shopper-facing text must not expose raw dictionaries/JSON or update IDs."""
    return [m for m in messages if re.search(r"\{\s*['\"]|['\"]\s*:\s*['\"{\[]|predicate:\w|new:\d", m or "")]

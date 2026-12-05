"""Independent harness for S0 (single_precision.verification_fsm.v14).

Real TF6/TF5 tool schemas and request text; a search tool that behaves like
the recorded worlds (top-k, no completeness flags); scripted, *reasonable*
model outputs. No network. Agent file is imported read-only.
"""
from __future__ import annotations

import copy
import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import types

PUBLIC = Path("/work/_tensor/oro/public/oro")
AGENT = Path("/work/_tensor/oro/private/oro/miners/01_single_precision/agent.py")
# Stub module: `requests` is not installed here and the harness replaces ProxyClient anyway.
_stub = types.ModuleType("src.agent.proxy_client")
class _StubProxy:  # never used for real I/O
    def __init__(self, **kw):
        raise RuntimeError("stub ProxyClient must be monkeypatched")
_stub.ProxyClient = _StubProxy
for _name in ("src", "src.agent"):
    sys.modules.setdefault(_name, types.ModuleType(_name))
sys.modules["src.agent.proxy_client"] = _stub
EP = PUBLIC / "trajectory-viewer/tests/fixtures/oro-episodes"
TF6 = json.loads((EP / "TF6-recovery-200000.json").read_text())["episode"]["bootstrap"]["policy_view"]
TF5 = json.loads((EP / "TF5-ranking-200000.json").read_text())["episode"]["bootstrap"]["policy_view"]


def load_agent():
    spec = importlib.util.spec_from_file_location("s0_agent_under_review", AGENT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class World:
    """TF6-shaped store. search returns top-k rows with NO total/complete flags
    (as in the recorded TF5/TF6 observations)."""

    def __init__(self, policy=TF6, query=None, products=None, stockout_sku=None, declared_complete=False):
        self.policy = copy.deepcopy(policy)
        self.query = query or self.policy["query"]
        self.tools = copy.deepcopy(self.policy["tools"])
        self.max_steps = self.policy["max_steps"]
        self.products = copy.deepcopy(products) if products else [
            {"product_id": "h1", "title": "BL22B headphones red", "brand": "Disney", "facts": {"model": "BL22B"},
             "variants": [{"sku": "h1-r", "price": 459, "currency": "PHP", "in_stock": True, "options": "red"}]},
            {"product_id": "h2", "title": "BL22B headphones beige", "brand": "Disney", "facts": {"model": "BL22B"},
             "variants": [{"sku": "h2-b", "price": 459, "currency": "PHP", "in_stock": True, "options": "beige"}]},
            {"product_id": "h3", "title": "QX9 headphones red", "brand": "Other", "facts": {"model": "QX9"},
             "variants": [{"sku": "h3-r", "price": 399, "currency": "PHP", "in_stock": True, "options": "red"}]},
        ]
        self.stockout_sku = stockout_sku
        self.declared_complete = declared_complete
        self.cart, self.calls, self.observations, self.orders, self.messages = [], [], [], [], []
        self.finished = False
        self.shopper = lambda text: "Yes."

    def episode(self):
        policy = copy.deepcopy(self.policy)
        policy.update(query=self.query, tools=copy.deepcopy(self.tools), finished=False, max_steps=self.max_steps)
        return {"environment": {"binding": {"session_id": "s0-review"}, "policy_view": policy}}

    def variant(self, pid, sku):
        p = next((p for p in self.products if p["product_id"] == pid), None)
        v = next((v for v in (p or {}).get("variants", []) if v["sku"] == sku), None)
        return p, v

    def handle(self, name, args):
        if name in {"search", "filter"}:
            rows = [{"product_id": p["product_id"], "title": p["title"], "brand": p["brand"], **v} for p in self.products for v in p["variants"]]
            out = {"action": name, "results": rows}
            if self.declared_complete:
                out.update(returned=len(rows), total=len(rows), complete=True)
            return out
        if name == "view":
            row = next((p for p in self.products if p["product_id"] == args["product_id"]), None)
            return copy.deepcopy(row) if row else {"error": "unknown product"}
        if name == "inspect_stock":
            p, v = self.variant(args["product_id"], args["sku"])
            return {"product_id": p["product_id"], **copy.deepcopy(v)}
        if name == "inspect_cart":
            return {"cart": [{"product_id": l["product_id"], "sku": l["sku"], "currency": "PHP", "price_at_add": l["price"]} for l in self.cart]}
        if name == "add_to_cart":
            p, v = self.variant(args["product_id"], args["sku"])
            event = None
            if self.stockout_sku == v["sku"] and v["in_stock"]:
                v["in_stock"] = False
                event = {"kind": "stockout", "contract_version": "oro_event_v3", "target": {"product_id": p["product_id"], "sku": v["sku"]},
                         "in_stock_before": True, "in_stock_after": False, "old_price": 459, "new_price": None, "currency": "PHP"}
            self.cart.append({"product_id": p["product_id"], "sku": v["sku"], "price": v["price"]})
            out = {"added": {"product_id": p["product_id"], **copy.deepcopy(v)},
                   "cart": [{**l, "currency": "PHP", "in_stock": self.variant(l["product_id"], l["sku"])[1]["in_stock"]} for l in self.cart]}
            if event:
                out["market_event"] = event
            return out
        if name == "remove_from_cart":
            self.cart = [l for l in self.cart if (l["product_id"], l["sku"]) != (args["product_id"], args["sku"])]
            return {"cart": [{"product_id": l["product_id"], "sku": l["sku"], "currency": "PHP", "price_at_add": l["price"]} for l in self.cart]}
        if name == "message":
            self.messages.append(args["content"])
            return {"reply": self.shopper(args["content"])}
        if name == "place_test_order":
            p, v = self.variant(args.get("product_id"), args.get("sku"))
            self.orders.append({"product_id": args.get("product_id"), "sku": args.get("sku"), "in_stock": bool(v and v["in_stock"])})
            self.finished = True
            return {"status": "placed"}
        return {"error": "unknown tool"}

    def respond(self, envelope):
        assert envelope["step"] == len(self.calls) + 1, (envelope["step"], len(self.calls))
        self.calls.append(copy.deepcopy(envelope["action"]))
        obs = self.handle(envelope["action"]["name"], envelope["action"]["args"])
        self.observations.append(copy.deepcopy(obs))
        return {"observation": obs, "finished": self.finished, "step": len(self.calls), "replayed": False}

    @property
    def outcome(self):
        return ("BUY " + self.orders[-1]["sku"]) if self.orders else "UNFINISHED (no order/decline)"


TF6_TOOLS = [
    {"name": "search", "role": "search", "args": {}, "paths": {"query": ["query"]}},
    {"name": "view", "role": "detail", "args": {}, "paths": {"id": ["product_id"]}},
    {"name": "inspect_cart", "role": "cart_view", "args": {}, "paths": {}},
    {"name": "add_to_cart", "role": "cart_add", "args": {}, "paths": {"id": ["product_id"], "sku": ["sku"]}},
    {"name": "remove_from_cart", "role": "cart_remove", "args": {}, "paths": {"id": ["product_id"], "sku": ["sku"]}},
    {"name": "message", "role": "message", "args": {}, "paths": {"message": ["content"]}},
    {"name": "place_test_order", "role": "buy", "args": {}, "paths": {"id": ["product_id"], "sku": ["sku"]}},
]


def tf6_contract(world):
    return {"complete": True, "coverage_complete": True,
            "items": [{"id": "1", "kind": "headphones", "quote": "headphones", "quantity": 1, "generic": False,
                       "constraints": [{"id": "model", "field": "@title", "op": "eq", "value": "BL22B", "unit": "", "hard": False, "quote": "BL22B"},
                                       {"id": "color", "field": "options", "op": "eq", "value": "red", "unit": "", "hard": False, "quote": "red"}]}],
            "rules": {"budget": 459, "budget_strict": False, "money_unit": "PHP", "questions_limit": 4, "requires_quote": False},
            "objective": {"mode": "none", "scope": "item", "criteria": [], "global": False, "quote": ""},
            "tools": copy.deepcopy(TF6_TOOLS),
            "searches": [{"item": "1", "tool": "search", "args": {"query": "headphones"}}],
            "procedures": [],
            "fallbacks": [{"item": "1", "quote": "try another color of the same model before changing models",
                           "tiers": [{"conditions": ["model", "color"]}, {"conditions": ["model"]}, {"conditions": []}]}]}


class ScriptedModel:
    """Reasonable, honest model outputs (mirrors the team's own TF6 adapter)."""

    def __init__(self, world, contract, *, empty_cart_cost=True, fail=None):
        self.world, self.contract = world, contract
        self.empty_cart_cost = empty_cart_cost
        self.fail = fail or (lambda context, payload: False)
        self.requests = []
        self.timeout = 40

    def output(self, payload, context):
        if "query" in context and "tools" in context:
            return copy.deepcopy(self.contract(context) if callable(self.contract) else self.contract)
        if "observation" in context and "tool" in context:
            o = context["observation"]
            r = {"records": [], "events": []}
            if isinstance(o, dict) and "results" in o:
                r["records"] = [{"path": ["results", i], "id_path": ["product_id"], "title_path": ["title"]} for i, _ in enumerate(o["results"])]
                if "complete" in o:
                    r["coverage"] = {"item": "1", "ids_path": ["results"], "id_path": ["product_id"], "total_path": ["total"], "returned_path": ["returned"], "complete_path": ["complete"]}
            if isinstance(o, dict) and "variants" in o:
                r["records"] = [{"path": [], "id_path": ["product_id"], "title_path": ["title"], "variants_path": ["variants"], "sku_path": ["sku"],
                                 "price_path": ["price"], "currency_path": ["currency"], "stock_path": ["in_stock"], "attributes_path": ["attributes"]}]
            if isinstance(o, dict) and "cart" in o and (o["cart"] or self.empty_cart_cost):
                r["cost"] = {"lines_path": ["cart"], "id_path": ["product_id"], "sku_path": ["sku"], "quantity_path": ["quantity"],
                             "total_path": ["total"], "unit_path": ["currency"], "charges_path": ["mandatory_charges"]}
            if isinstance(o, dict) and "market_event" in o:
                r["events"] = [{"kind": "stock", "path": ["market_event"], "id": o["market_event"]["target"]["product_id"]}]
            return r
        if "listing" in context:
            listing = context["listing"]; raw = listing["raw"]; title = raw.get("title", "")
            idx = next(i for i, v in enumerate(raw["variants"]) if v["sku"] == listing["sku"])
            v = raw["variants"][idx]
            return {"relations": [{"item": "1", "id": listing["id"], "sku": listing["sku"], "member": "headphones" in title,
                                   "preserved_qualifiers": True, "contradictions": [], "evidence": [{"path": ["title"], "quote": title}],
                                   "values": [{"condition": "model", "actual": title, "expected": "BL22B", "relation": "equal" if "BL22B" in title.split() else "different", "path": ["title"], "quote": title},
                                              {"condition": "color", "actual": v["options"], "expected": "red", "relation": "equal" if v["options"] == "red" else "different", "path": ["variants", idx, "options"], "quote": v["options"]}]}]}
        if "question" in context and "reply" in context:
            reply = context["reply"]
            return {"answers": [{"id": context["question"]["id"], "answer": True, "quote": reply}], "changes": [], "conditions": [],
                    "no_preference": False, "conditions_accounted": True, "source_clauses": [{"quote": reply, "kind": "answer"}]}
        if "items" in context and "tools" in context:
            return {"searches": []}
        return {}

    def post(self, path, json_data=None):
        if path == "/environment/call":
            return self.world.respond(copy.deepcopy(json_data))
        payload = copy.deepcopy(json_data)
        self.requests.append(payload)
        context = json.loads(payload["messages"][-1]["content"])
        if self.fail(context, payload):
            return None
        return {"model": payload["model"], "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(self.output(payload, context))}}],
                "usage": {"cost": 0.0001, "prompt_tokens": 10, "completion_tokens": 10}}

    def post_verbose(self, path, json_data=None):
        data = self.post(path, json_data=json_data)
        if data is None and path != "/environment/call":
            return SimpleNamespace(data=None, error={"kind": "network", "status": None, "body": "timeout"})
        return SimpleNamespace(data=data, error=None)


def run(world, model, agent=None):
    agent = agent or load_agent()
    agent.ProxyClient = lambda **kw: model
    events = []
    dialogue = agent.run_episode(world.episode(), telemetry=events)
    blocked = [e.get("reason") for e in events if e.get("event") == "blocked"]
    episode = [e for e in events if e.get("event") == "episode"]
    return SimpleNamespace(outcome=world.outcome, steps=len(world.calls), calls=[c["name"] for c in world.calls],
                           inference=len(model.requests), blocked=blocked, episode=episode, events=events, dialogue=dialogue)

"""Offline probe harness: loads a generated miner bundle with a stub ProxyClient."""
import copy
import importlib.util
import json
import sys
import types
from types import SimpleNamespace

import os as _os
from pathlib import Path as _Path
_HERE = _Path(__file__).resolve().parent
_REPO = next(p for p in _HERE.parents if (p / "prepare_miners.py").is_file())
# ORO_PRIVATE_ROOT may point at an extracted historical commit (see README.md).
PRIVATE = _Path(_os.environ.get("ORO_PRIVATE_ROOT") or _REPO)
PUBLIC = _Path(_os.environ.get("ORO_PUBLIC_ROOT") or _REPO.parents[1] / "public" / "oro")
ROOT = str(PRIVATE / 'miners')
BUNDLES = {
    'single_precision': ROOT + '/01_single_precision/agent.py',
    'multi_optimizer': ROOT + '/02_multi_optimizer/agent.py',
    'mixed_adaptive': ROOT + '/03_mixed_adaptive/agent.py',
}


def load(family='single_precision'):
    src = types.ModuleType('src'); agent = types.ModuleType('src.agent'); pc = types.ModuleType('src.agent.proxy_client')
    pc.ProxyClient = lambda **kw: None
    sys.modules.update({'src': src, 'src.agent': agent, 'src.agent.proxy_client': pc})
    spec = importlib.util.spec_from_file_location('bundle_' + family, BUNDLES[family])
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


QUERY = ("Buy one red item, spend at most 100 credits. "
         "Ask for approval before buying. Use at most three questions.")


def tool(name, description, properties=None, required=()):
    return {"type": "function", "function": {"name": name, "description": description, "parameters": {
        "type": "object", "properties": properties or {}, "required": list(required), "additionalProperties": False}}}


TOOLS = [
    tool("ReadItem", "Read one product's full attributes.", {"id": {"type": "string"}}, ["id"]),
    tool("FindItems", "Search products.", {"query": {"type": "string"}}, ["query"]),
    tool("AskShopper", "Send a question to the shopper.", {"message": {"type": "string"}}, ["message"]),
    tool("ReadCart", "View the current cart."),
    tool("SetCart", "Set the cart quantity.", {"id": {"type": "string"}, "quantity": {"type": "integer"}}, ["id", "quantity"]),
    tool("Finish", "End the episode by buying an item or declining.",
         {"id": {"type": "string"}, "sku": {"type": "string"}, "quantity": {"type": "integer"},
          "mode": {"type": "string", "enum": ["buy", "decline"]}}, ["mode"]),
]

ROLES = [
    {"tool": "ReadItem", "role": "detail"},
    {"tool": "FindItems", "role": "search"},
    {"tool": "AskShopper", "role": "message", "procedure_id": "approval"},
    {"tool": "SetCart", "role": "cart_add", "id_path": ["id"], "quantity_path": ["quantity"]},
    {"tool": "ReadCart", "role": "cart_view"},
    {"tool": "Finish", "role": "buy", "when_args": {"mode": "buy"}, "id_path": ["id"], "sku_path": ["sku"], "quantity_path": ["quantity"]},
    {"tool": "Finish", "role": "decline", "when_args": {"mode": "decline"}},
]


def requirement(**c):
    return {"id": "requested-color", "item": "1", "field": "color", "op": "eq", "value": "red", "hard": True,
            "source_id": "query", "quote": "red", **c}


def approval(**c):
    return {"identifier": "approval", "depends_on": [], "steps": 1, "questions": 1, "required": True,
            "repeat_on_change": True, "applies_to": "buy", "source_id": "query",
            "quote": "Ask for approval before buying", **c}


def plan(**c):
    return {"requirements_complete": True, "requirements": [requirement()], "expected_quantities": {"1": 1},
            "budget": 100, "money_unit": "credits", "same_seller": False, "criteria": [], "pareto": False,
            "questions_limit": 3, "procedures": [approval()], "candidate_items": {"a": "1"},
            "procedure_actions": [{"identifier": "approval", "tool_name": "AskShopper",
                                   "args": {"message": "May I buy this exact cart?"}}],
            "roles": ROLES,
            "record_bindings": {"price_path": ["price"], "stock_path": ["in_stock"], "seller_path": ["seller"],
                                "price_unit": "credits"},
            "work": [], **c}


def record(**c):
    return {"id": "a", "title": "Example item", "attributes": {"color": "red"}, "price": 90, "in_stock": True,
            "seller": "example seller", **c}


def observe(m, state, value, *, name="ReadItem", args=None, step=1, role=None):
    args = {"id": "a"} if args is None else args
    state.observe(value, name, args, step, role or state.role(name, args), state.catalog)


def projection(source_id):
    return {"source_id": str(source_id), "path": ["cart"], "id_path": ["id"], "quantity_path": ["quantity"],
            "item_by_id": {"a": "1"}}


def ready_cart(m, family='single_precision', **plan_changes):
    """Opened red item a in the cart at step 2, plan compiled; approval not yet asked."""
    state = m.LivePlan(QUERY, copy.deepcopy(TOOLS), family)
    state.apply(plan(**plan_changes), 0)
    observe(m, state, record(), step=1)
    state.apply({"requirements_complete": True, "roles": ROLES}, 1)
    observe(m, state, {"ok": True}, name="SetCart", args={"id": "a", "quantity": 1}, step=2)
    observe(m, state, {"cart": [{"id": "a", "quantity": 1}]}, name="ReadCart", args={}, step=3)
    state.apply({"requirements_complete": True, "roles": ROLES, "cart_projection": projection(3)}, 3)
    return state


def ask_approval(m, state, step=4, reply=None):
    state.apply({"requirements_complete": True, "roles": ROLES, "procedure_actions": [
        {"identifier": "approval", "tool_name": "AskShopper", "args": {"message": "May I buy this exact cart?"}}]}, step - 1)
    observe(m, state, reply if reply is not None else {"approved": True, "reply": "Yes, go ahead"},
            name="AskShopper", args={"message": "May I buy this exact cart?"}, step=step,
            role={"role": "message", "procedure_id": "approval"})


def completion(step=4):
    return {"identifier": "approval", "source_id": str(step), "path": ["approved"]}


class Clock:
    def __init__(self):
        self.now = 0.0

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class ScriptedProxy:
    def __init__(self, planner, environment, actor=None, planner_seconds=0.0, clock=None):
        self.planner, self.environment, self.actor = planner, environment, actor
        self.planners, self.actors, self.environment_calls = [], [], []
        self.timeout = 45
        self.timeouts = []
        self.planner_seconds, self.clock = planner_seconds, clock

    def post(self, path, *, json_data):
        self.timeouts.append((path, self.timeout))
        if path == "/environment/call":
            self.environment_calls.append(copy.deepcopy(json_data))
            return self.environment(len(self.environment_calls), json_data)
        context = json.loads(json_data["messages"][-1]["content"])
        if json_data.get("response_format"):
            self.planners.append(context)
            if self.clock:
                self.clock.now += self.planner_seconds
            answer = self.planner(len(self.planners), context)
            return {"choices": [{"message": {"content": answer if isinstance(answer, str) else json.dumps(answer)}}]}
        self.actors.append(context)
        return {"choices": [{"message": self.actor(len(self.actors), context) if self.actor else {"content": "no tool"}}]}


def install(m, proxy, clock=None):
    clock = clock or Clock()
    m.ProxyClient = lambda **kw: proxy
    m.time = SimpleNamespace(monotonic=clock.monotonic, sleep=clock.sleep)
    return clock


def episode(max_steps=12, query=QUERY, opening=None):
    return {"environment": {"binding": {"session_id": "offline"}, "policy_view": {
        "query": query, "tools": copy.deepcopy(TOOLS), "opening": opening, "max_steps": max_steps, "finished": False}}}

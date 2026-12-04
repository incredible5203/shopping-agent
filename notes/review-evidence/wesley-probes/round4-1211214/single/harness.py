"""Offline probe harness for implementations/single_precision/agent.py.

A realistic plain world (BM25 search, detail, ask, order, decline), a free-text
shopper callable and an "ideal" scripted model that emits correct, grounded
extractions for each typed task.  The goal is to see whether the FSM itself can
finish when the model behaves well.  No network, no real inference.
"""
from __future__ import annotations

import copy
import importlib.util
import json
import re
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import os as _os
from pathlib import Path as _Path
_HERE = _Path(__file__).resolve().parent
_REPO = next(p for p in _HERE.parents if (p / "prepare_miners.py").is_file())
# ORO_PRIVATE_ROOT may point at an extracted historical commit (see README.md).
PRIVATE = _Path(_os.environ.get("ORO_PRIVATE_ROOT") or _REPO)
PUBLIC = _Path(_os.environ.get("ORO_PUBLIC_ROOT") or _REPO.parents[1] / "public" / "oro")
sys.path.insert(0, str(PUBLIC))
SOURCE = PRIVATE / "implementations/single_precision/agent.py"


def load(name="single_probe_agent"):
    spec = importlib.util.spec_from_file_location(name, SOURCE)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def tool(name, description, properties=None, required=()):
    return {"type": "function", "function": {"name": name, "description": description,
            "parameters": {"type": "object", "properties": properties or {},
                           "required": list(required), "additionalProperties": False}}}


def plain_tools(message_limit=1000, decline_reason=False):
    rows = [
        tool("search", "Search the store catalog by keywords. Returns the top 10 most relevant products (BM25).",
             {"query": {"type": "string", "minLength": 1, "maxLength": 200}}, ["query"]),
        tool("view_item", "View one product's full details.", {"id": {"type": "string"}}, ["id"]),
        tool("ask_shopper", "Send a message to the shopper and get their reply.",
             {"message": {"type": "string", "minLength": 1, "maxLength": message_limit}}, ["message"]),
        tool("order", "Buy an item for the shopper. Ends the episode.",
             {"id": {"type": "string"}, "quantity": {"type": "integer", "minimum": 1}}, ["id", "quantity"]),
        tool("decline", "Decline the request when nothing fits. Ends the episode.",
             {"reason": {"type": "string", "maxLength": 300}} if decline_reason else {}, ["reason"] if decline_reason else []),
    ]
    return rows


def product(pid, title, price, *, color="red", stock=5, currency="credits", category="widgets", **attributes):
    row = {"id": pid, "title": title, "category": category, "price": price, "attributes": {"color": color, **attributes}}
    if currency is not None:
        row["currency"] = currency
    if stock is not None:
        row["stock"] = stock
    return row


class World:
    def __init__(self, products, query, *, max_steps=30, message_limit=1000, shopper=None, tools=None, search_k=10):
        self.products = copy.deepcopy(products)
        self.query = query
        self.max_steps = max_steps
        self.tools = tools or plain_tools(message_limit)
        self.shopper = shopper or (lambda message, world: "Yes.")
        self.calls, self.envelopes, self.results, self.observations = [], [], [], []
        self.finished = False
        self.search_k = search_k
        self.messages = []

    def episode(self):
        return {"environment": {"binding": {"session_id": "probe"}, "policy_view": {
            "query": self.query, "opening": None, "tools": copy.deepcopy(self.tools),
            "max_steps": self.max_steps, "finished": False}}}

    def bm25(self, query):
        words = set(re.findall(r"\w+", query.casefold()))
        scored = []
        for row in self.products:
            text = set(re.findall(r"\w+", (row["title"] + " " + row.get("category", "")).casefold()))
            score = len(words & text)
            if score:
                scored.append((-score, row["id"], row))
        scored.sort(key=lambda value: value[:2])
        return [value[2] for value in scored[: self.search_k]]

    def respond(self, envelope):
        step = envelope["step"]
        if step <= len(self.envelopes):
            if envelope["action"] != self.envelopes[step-1]["action"]:
                raise AssertionError("step reused with a different action")
            return {**copy.deepcopy(self.results[step-1]), "replayed": True}
        assert not self.finished, "called after finish"
        assert step == len(self.calls)+1, f"bad step {step} vs {len(self.calls)+1}"
        assert envelope["session_id"] == "probe"
        if step > self.max_steps:
            raise AssertionError("exceeded max_steps")
        action = copy.deepcopy(envelope["action"])
        self.envelopes.append(copy.deepcopy(envelope))
        self.calls.append(action)
        name, args = action["name"], action["args"]
        schema = next(row["function"]["parameters"] for row in self.tools if row["function"]["name"] == name)
        for key, spec in schema.get("properties", {}).items():
            if key in args and isinstance(args[key], str) and len(args[key]) > spec.get("maxLength", 10**9):
                observation = {"error": f"{key} exceeds maxLength"}
                break
        else:
            observation = self.handle(name, args)
        self.observations.append(copy.deepcopy(observation))
        result = {"observation": observation, "finished": self.finished, "step": step}
        self.results.append(copy.deepcopy(result))
        return {**result, "replayed": False}

    def handle(self, name, args):
        if name == "search":
            return {"results": [{"id": row["id"], "title": row["title"], "price": row["price"]} for row in self.bm25(args["query"])]}
        if name == "view_item":
            row = next((row for row in self.products if row["id"] == args["id"]), None)
            return copy.deepcopy(row) if row else {"error": "no such item"}
        if name == "ask_shopper":
            self.messages.append(args["message"])
            return self.shopper(args["message"], self)
        if name == "order":
            self.finished = True
            return {"status": "ordered", "id": args["id"], "quantity": args["quantity"]}
        if name == "decline":
            self.finished = True
            return {"status": "declined"}
        return {"error": "unknown tool"}

    @property
    def outcome(self):
        last = self.calls[-1] if self.calls else None
        if last and last["name"] == "order":
            return "BUY " + last["args"]["id"]
        if last and last["name"] == "decline":
            return "DECLINE"
        return "UNFINISHED"


def contract(world, *, kind="widget", quote="red widget", constraints=None, budget=100, unit="credits",
             questions_limit=None, approval=False, fixed=False, objective=None, extra_procedures=None, query="red widget", generic=False):
    procedures = []
    if approval:
        procedures.append({"id": "approval", "tool": "ask_shopper", "args": {"message": "May I place the order for this item?"},
                           "when": "before_buy", "dependencies": [], "quote": approval, "expects_reply": True,
                           "approval": True, "fixed": fixed, "repeat_on_change": True})
    procedures += extra_procedures or []
    return {
        "complete": True,
        "items": [{"id": "1", "kind": kind, "quote": quote, "generic": generic, "qualifiers": {}, "quantity": 1,
                   "constraints": constraints if constraints is not None else [
                       {"id": "c-color", "field": "color", "op": "eq", "value": "red", "unit": "", "hard": True, "quote": "red", "exact": False}]}],
        "rules": {"budget": budget, "money_unit": unit, "same_seller": False, "questions_limit": questions_limit, "requires_quote": False},
        "objective": objective or {"mode": "none"},
        "tools": [
            {"name": "search", "role": "search", "args": {}, "selectors": {}, "paths": {"query": ["query"]}},
            {"name": "view_item", "role": "detail", "args": {}, "selectors": {}, "paths": {"id": ["id"]}},
            {"name": "ask_shopper", "role": "message", "args": {}, "selectors": {}, "paths": {"message": ["message"]}},
            {"name": "order", "role": "buy", "args": {}, "selectors": {}, "paths": {"id": ["id"], "quantity": ["quantity"]}},
            {"name": "decline", "role": "decline", "args": {}, "selectors": {}, "paths": {}},
        ],
        "searches": [{"item": "1", "tool": "search", "args": {"query": query}}],
        "procedures": procedures,
        "clarifications": [],
    }


AFFIRM = re.compile(r"^\s*(yes|yeah|yep|sure|ok|okay|not a problem|go ahead|absolutely|please do|that's the one)\b", re.I)
NEG = re.compile(r"^\s*(no|nope|don't|do not)\b", re.I)


class Model:
    """Ideal scripted model; per-task hooks can override."""

    def __init__(self, world, compiled, *, reply_hook=None, observe_hook=None, relation_hook=None, record=None):
        self.world, self.compiled = world, compiled
        self.reply_hook, self.observe_hook, self.relation_hook = reply_hook, observe_hook, relation_hook
        self.requests = []
        self.tasks = Counter()
        self.timeout = 40
        self.fail = None  # callable(count, payload) -> response or None

    def answer(self, payload):
        system = payload["messages"][0]["content"]
        task = system.split("\n", 1)[0]
        context = json.loads(payload["messages"][-1]["content"])
        self.tasks[task] += 1
        if task == "single.request":
            return copy.deepcopy(self.compiled)
        if task == "single.observe":
            if self.observe_hook:
                value = self.observe_hook(context)
                if value is not None:
                    return value
            observation = context["observation"]
            if isinstance(observation, dict) and isinstance(observation.get("results"), list):
                return {"records": [{"path": ["results", i], "id_path": ["id"], "title_path": ["title"], "price_path": ["price"]}
                                    for i, _ in enumerate(observation["results"])]}
            if isinstance(observation, dict) and "id" in observation:
                record = {"path": [], "id_path": ["id"], "title_path": ["title"], "category_path": ["category"],
                          "attributes_path": ["attributes"], "price_path": ["price"], "stock_path": ["stock"]}
                if "currency" in observation:
                    record["currency_path"] = ["currency"]
                return {"records": [record]}
            return {"records": []}
        if task == "single.relation":
            if self.relation_hook:
                value = self.relation_hook(context)
                if value is not None:
                    return value
            raw = context["listing"]["raw"]
            relations = []
            for item in context["items"]:
                member = item["kind"].casefold() in raw.get("title", "").casefold()
                values = []
                for condition in item.get("constraints", []):
                    actual = raw.get("attributes", {}).get(condition["field"])
                    if isinstance(actual, str) and isinstance(condition.get("value"), str):
                        values.append({"condition": condition["id"], "actual": actual, "expected": condition["value"],
                                       "relation": "equal" if actual.casefold() == condition["value"].casefold() else "different",
                                       "path": ["attributes", condition["field"]], "quote": actual})
                relations.append({"item": item["id"], "id": context["listing"]["id"], "sku": context["listing"]["sku"],
                                  "member": member, "preserved_qualifiers": True, "contradictions": [],
                                  "evidence": [{"path": ["title"], "quote": raw["title"]}], "values": values, "bindings": []})
            return {"relations": relations}
        if task == "single.reply":
            if self.reply_hook:
                value = self.reply_hook(context)
                if value is not None:
                    return value
            text = context["reply"]
            qid = context["question"]["id"]
            answer = True if AFFIRM.search(text) else False if NEG.search(text) else None
            changes = []
            match = re.search(r"budget is now (\d+)(?:\s+(credits))?", text, re.I)
            if match and not re.search(r"do not|don't", text, re.I):
                changes.append({"target": "budget", "action": "replace", "value": int(match.group(1)), "unit": "credits", "quote": match.group(0)})
                answer = None
            return {"answers": [{"id": qid, "answer": answer, "quote": text}] if answer is not None else [],
                    "changes": changes, "conditions": [], "no_preference": bool(re.search(r"no preference|don't mind|doesn't matter", text, re.I))}
        raise AssertionError("unknown task " + task)

    def post(self, path, *, json_data):
        if path == "/environment/call":
            return self.world.respond(copy.deepcopy(json_data))
        payload = copy.deepcopy(json_data)
        self.requests.append(payload)
        if self.fail:
            response = self.fail(len(self.requests), payload)
            if response is not None:
                return response
        content = self.answer(payload)
        return {"model": payload["model"], "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(content)}}],
                "usage": {"cost": 0.0001, "prompt_tokens": 10, "completion_tokens": 5}}

    def post_verbose(self, path, *, json_data):
        result = self.post(path, json_data=json_data)
        if isinstance(result, SimpleNamespace):
            return result
        return SimpleNamespace(data=result, error=None)


def run(agent, world, compiled, *, telemetry=True, **hooks):
    model = Model(world, compiled, **hooks)
    agent.ProxyClient = lambda **kwargs: model
    events = []
    error = None
    try:
        agent.agent_main(world.episode()) if not telemetry else agent.run_episode(world.episode(), telemetry=events)
    except Exception as caught:  # noqa: BLE001
        error = repr(caught)
    blocked = [row.get("reason") for row in events if row.get("event") == "blocked"]
    final = next((row for row in reversed(events) if row.get("event") == "episode"), {})
    return {
        "outcome": world.outcome,
        "steps": len(world.calls),
        "questions": len(world.messages),
        "model_calls": len(model.requests),
        "models": dict(Counter(row["model"] for row in model.requests)),
        "tasks": dict(model.tasks),
        "calls": [row["name"] + ("(" + (row["args"].get("id") or row["args"].get("query") or "") + ")" if row["name"] != "ask_shopper" else "") for row in world.calls],
        "messages": world.messages,
        "blocked": sorted(set(filter(None, blocked))),
        "episode": {key: final.get(key) for key in ("outcome", "error_class") if key in final},
        "exception": error,
        "_events": events,
        "_model": model,
    }


def show(label, result):
    view = {key: value for key, value in result.items() if not key.startswith("_")}
    print("== " + label)
    print(json.dumps(view, indent=1, default=str))

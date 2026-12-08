"""External, offline behavior contracts for independent family implementations.

Every model result and store reply is scripted. These tests execute our current
entrypoints, never winner archives, wallets, network services or paid inference.
The two extraction adapters reflect different public compiler protocols; the
world, shopper request and assertions stay identical across both implementations.
"""

from __future__ import annotations

import copy
import ast
import hashlib
import importlib.util
import json
import os
import sys
import subprocess
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import pytest


PRIVATE = Path(__file__).resolve().parents[1]
WORKSPACE = PRIVATE.parents[1]
sys.path.insert(0, str(WORKSPACE / "public" / "oro"))
FAMILIES = ("single_precision", "multi_optimizer")
DIRECTORIES = {"single_precision": "01_single_precision", "multi_optimizer": "02_multi_optimizer", "mixed_adaptive": "03_mixed_adaptive"}
HAIKU = "anthropic/claude-haiku-5.5"
SONNET = "anthropic/claude-sonnet-5"
LUNA = "openai/gpt-6-luna"
APPROVED = {HAIKU, SONNET, LUNA}


def load_candidate(family, *, preserved_control=False):
    """Honor explicit source mode; otherwise use the built independent primary."""
    registry = json.loads((PRIVATE / "miners" / "registry.json").read_text())
    entries = registry.get("entries", [])
    entry = next((row for row in entries if row.get("family") == family), {})
    if preserved_control:
        assert family == "mixed_adaptive"
        path = PRIVATE / "miners/03_mixed_adaptive/controls/preserved_round3/agent.py"
    elif os.environ.get("ORO_PARITY_ARTIFACTS") == "0":
        path = PRIVATE / "implementations" / family / "agent.py"
    elif family == "mixed_adaptive" or entry.get("implementation", {}).get("kind") == "independent":
        path = PRIVATE / entry["artifact"]
    else:
        path = PRIVATE / "implementations" / family / "agent.py"
    assert path.is_file(), f"Independent implementation is missing: {path}"
    name = "oro_external_contract_" + family
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(params=FAMILIES)
def candidate(request, monkeypatch):
    for key in ("INFERENCE_PROVIDER", "SANDBOX_MODEL", "ORO_MINER_MODEL_PIN"):
        monkeypatch.delenv(key, raising=False)
    module = load_candidate(request.param)
    if hasattr(module, "time"):
        monkeypatch.setattr(module.time, "sleep", lambda seconds: None)
    return request.param, module


def tool(name, description, properties=None, required=()):
    return {"type": "function", "function": {"name": name, "description": description,
            "parameters": {"type": "object", "properties": properties or {},
                           "required": list(required), "additionalProperties": False}}}


LINE = {"type": "object", "properties": {"id": {"type": "string"}, "sku": {"type": "string"},
        "quantity": {"type": "integer", "minimum": 1}}, "required": ["id", "quantity"],
        "additionalProperties": False}


def store_tools(*, complete=True, quote=False, message_limit=1000):
    search_description = (
        "Enumerate all products in the requested catalogue; results exhaust that catalogue when has_more is false."
        if complete else "Return top relevant BM25 hits only; results are not exhaustive."
    )
    tools = [
        tool("FindItems", search_description, {"query": {"type": "string"}}, ["query"]),
        tool("ReadItem", "Read one product's current full attributes and purchasable variants.",
             {"id": {"type": "string"}}, ["id"]),
        tool("AskShopper", "Send a message to the shopper.",
             {"message": {"type": "string", "maxLength": message_limit}}, ["message"]),
        tool("Finish", "Buy the specified exact products or decline the request.",
             {"mode": {"type": "string", "enum": ["buy", "decline"]}, "id": {"type": "string"},
              "sku": {"type": "string"}, "quantity": {"type": "integer", "minimum": 1},
              "lines": {"type": "array", "items": LINE}}, ["mode"]),
    ]
    if quote:
        tools.append(tool("QuoteCart", "Return the final payable total including every mandatory charge for the exact lines. Final quotes remain valid through valid_through_step, the reported local environment step deadline.",
                          {"lines": {"type": "array", "items": LINE}}, ["lines"]))
    return tools


def product(identifier="a", *, kind="widget", price=30, color="red", stock=True, seller="S", **extra):
    return {"id": identifier, "title": f"{color.title()} {kind}", "category": kind,
            "attributes": {"color": color, "capacity": 12}, "price": price,
            "currency": "credits", "in_stock": stock, "seller": seller, **extra}


class World:
    """A deterministic ordinary-schema store, with no evidence certificates."""

    def __init__(self, products=None, *, quantity=1, budget=100, complete=True,
                 optimize=False, approval=False, quote=False, final_total=None,
                 replies=None, message_limit=1000, constraints=None, query_extra="", reply_changes=None, generic=False):
        self.products = copy.deepcopy(products if products is not None else [product()])
        self.quantity, self.budget = quantity, budget
        self.complete, self.optimize, self.approval, self.quote = complete, optimize, approval, quote
        self.generic = generic
        self.final_total = final_total
        self.replies = list(replies or ["Yes, go ahead and buy it."])
        self.reply_changes = copy.deepcopy(reply_changes or {})
        self.unknown_membership = set()
        self.catalog_by_query = None
        self.quote_extra = {}
        self.opening = None
        self.clarification_replies = {}
        self.shopper = None
        self.cart_lines = []
        self.cart_total = None
        self.binding_target = None
        self.pending_revisions = {}
        self.event_on_refresh = False
        self.read_counts = Counter()
        self.summary_metadata = False
        self.constraints = copy.deepcopy(constraints if constraints is not None else [
            {"id": "color", "field": "color", "op": "eq", "value": "red", "unit": "", "hard": True, "quote": "red"}
        ])
        quantity_word = "one" if quantity == 1 else str(quantity)
        kind = "item" if generic else "widget"
        self.query = f"Buy {quantity_word} red {kind}{'s' if quantity != 1 else ''} within {budget} credits."
        if optimize:
            self.query += " Choose the cheapest unit price."
        if approval:
            self.query += " Ask for approval before buying."
        if quote:
            self.query += " Obtain the final payable total including every mandatory charge before buying."
        self.query += " Use at most four questions."
        self.query += " " + query_extra
        self.tools = store_tools(complete=complete, quote=quote, message_limit=message_limit)
        self.calls, self.opened, self.observations = [], set(), []
        self.detail_sources = {}
        self.envelopes, self.results = [], []
        self.finished = False
        self.reply_count = 0

    def episode(self):
        return {"environment": {"binding": {"opaque_episode": "offline-independent"}, "policy_view": {
            "query": self.query, "tools": copy.deepcopy(self.tools), "opening": copy.deepcopy(self.opening),
            "max_steps": 28, "finished": False}}}

    def respond(self, envelope):
        if envelope["step"] <= len(self.envelopes):
            assert envelope == self.envelopes[envelope["step"]-1], "Only identical idempotent redelivery may reuse a step"
            return copy.deepcopy(self.results[envelope["step"]-1])
        assert not self.finished, "Agent called the environment after it finished"
        assert envelope["step"] == len(self.calls) + 1, "Environment steps must be sequential"
        assert envelope["opaque_episode"] == "offline-independent"
        action = copy.deepcopy(envelope["action"])
        self.envelopes.append(copy.deepcopy(envelope))
        self.calls.append(action)
        name, args = action["name"], action["args"]
        if name == "FindItems":
            products = self.products if self.catalog_by_query is None else [value for value in self.products if value["id"] in self.catalog_by_query[args["query"]]]
            observation = {"items": [copy.deepcopy(value) if self.summary_metadata else {"id": value["id"], "title": value["title"]} for value in products],
                           "total": len(products), "has_more": False}
        elif name == "ReadItem":
            value = next(value for value in self.products if value["id"] == args["id"])
            self.opened.add(value["id"])
            self.read_counts[value["id"]] += 1
            if self.event_on_refresh and self.read_counts[value["id"]] == 2:
                value["price"] = 150
                observation = {"event": "Current prices or stock changed. Fetch a fresh offer and quote before any purchase."}
            else:
                self.detail_sources[value["id"]] = str(len(self.calls))
                observation = copy.deepcopy(value)
        elif name == "AskShopper":
            assert isinstance(args.get("message"), str) and args["message"]
            schema = next(value["function"]["parameters"] for value in self.tools if value["function"]["name"] == name)
            assert len(args["message"]) <= schema["properties"]["message"]["maxLength"]
            observation = self.shopper(args["message"]) if self.shopper else self.replies[min(self.reply_count, len(self.replies)-1)]
            self.reply_count += 1
        elif name == "QuoteCart":
            lines = args["lines"]
            total = self.final_total
            if callable(total):
                total = total(self)
            if total is None:
                total = sum(next(value for value in self.products if value["id"] == line["id"])["price"] * line["quantity"] for line in lines)
            observation = {"lines": copy.deepcopy(lines), "total": total, "currency": "credits",
                           "mandatory_charges": [], "complete": True, "valid_through_step": len(self.calls)+3}
            observation.update(copy.deepcopy(self.quote_extra))
        elif name == "AddToCart":
            line = {key: args[key] for key in ("id", "sku", "quantity") if key in args}
            self.cart_lines = [value for value in self.cart_lines if (value["id"], value.get("sku", "")) != (line["id"], line.get("sku", ""))] + [line]
            observation = {"lines": copy.deepcopy(self.cart_lines), "changed": True}
        elif name == "ReadCart":
            total = self.cart_total if self.cart_total is not None else sum(next(value for value in self.products if value["id"] == line["id"])["price"] * line["quantity"] for line in self.cart_lines)
            observation = {"lines": copy.deepcopy(self.cart_lines), "total": total, "currency": "credits", "complete": True,
                           "mandatory_charges": [], "valid_through_step": len(self.calls)+3}
        elif name == "Finish":
            self.finished = True
            observation = {"mode": args["mode"], "finished": True}
        else:
            raise AssertionError(f"Unknown environment action: {name}")
        self.observations.append(copy.deepcopy(observation))
        result = {"observation": observation, "finished": self.finished}
        self.results.append(copy.deepcopy(result))
        return result

    @property
    def purchases(self):
        return [action["args"] for action in self.calls if action["name"] == "Finish" and action["args"]["mode"] == "buy"]


def single_request(world):
    action_tools = [
        {"name": "FindItems", "role": "search", "args": {}, "paths": {"query": ["query"]}},
        {"name": "ReadItem", "role": "detail", "args": {}, "paths": {"id": ["id"]}},
        {"name": "AskShopper", "role": "message", "args": {}, "paths": {"message": ["message"]}},
        {"name": "Finish", "role": "buy", "args": {"mode": "buy"}, "selectors": {"mode": "buy"},
         "paths": {"id": ["id"], "sku": ["sku"], "quantity": ["quantity"], "lines": ["lines"]}},
        {"name": "Finish", "role": "decline", "args": {"mode": "decline"}, "selectors": {"mode": "decline"}, "paths": {}},
    ]
    if world.quote:
        action_tools.append({"name": "QuoteCart", "role": "quote", "args": {}, "paths": {"lines": ["lines"]}})
    return {"complete": True,
            "items": [{"id": "1", "kind": "item" if world.generic else "widget", "quote": "item" if world.generic else "widget", "quantity": world.quantity,
                       "generic": world.generic, "constraints": copy.deepcopy(world.constraints)}],
            "rules": {"budget": world.budget, "money_unit": "credits", "same_seller": False, "questions_limit": 4, "requires_quote": world.quote},
            "objective": {"mode": "lexicographic" if world.optimize else "none", "scope": "item",
                          "criteria": [{"field": "@price", "direction": "min"}] if world.optimize else [],
                          "global": world.optimize, "quote": "cheapest unit price" if world.optimize else ""},
            "tools": action_tools, "searches": [{"item": "1", "tool": "FindItems", "args": {"query": "widget"}}],
            "procedures": [{"id": "approval", "tool": "AskShopper", "args": {"message": "May I buy this exact cart?"},
                            "when": "before_buy", "quote": "Ask for approval before buying", "expects_reply": True,
                            "approval": True, "dependencies": []}] if world.approval else []}


def multi_request(world):
    actions = []
    for role, name in [("search", "FindItems"), ("detail", "ReadItem"), ("message", "AskShopper"),
                       ("purchase", "Finish"), ("decline", "Finish"), *(([("quote", "QuoteCart")]) if world.quote else [])]:
        action = {"role": role, "tool": name, "args": {}, "item": "1", "slots": {}}
        if role == "search":
            action["args"] = {"query": "widget"}
            action["records"] = {"rows": ["items"], "id": ["id"], "title": ["title"]}
            action["scope"] = {"description_quote": world.tools[0]["function"]["description"], "total": ["total"], "has_more": ["has_more"]}
        if role == "detail":
            action["slots"] = {"id": ["id"]}
            action["records"] = {"rows": [], "id": ["id"], "sku": ["sku"], "title": ["title"], "category": ["category"],
                                 "fields": {"color": ["attributes", "color"], "capacity": ["attributes", "capacity"]},
                                 "price": ["price"], "stock": ["in_stock"], "seller": ["seller"], "unit": ["currency"]}
        if role == "message":
            action["slots"] = {"message": ["message"]}
        if role in {"purchase", "decline"}:
            action["args"] = {"mode": "buy" if role == "purchase" else "decline"}
            action["slots"] = {"id": ["id"], "sku": ["sku"], "quantity": ["quantity"], "lines": ["lines"]} if role == "purchase" else {}
        if role == "quote":
            action["slots"] = {"lines": ["lines"]}
            action["records"] = {"lines": ["lines"], "id": ["id"], "sku": ["sku"], "quantity": ["quantity"],
                                 "total": ["total"], "unit": ["currency"], "charges": ["mandatory_charges"],
                                 "valid_through_step": ["valid_through_step"], "complete": ["complete"]}
            action["payable"] = {"description_quote": next(row["function"]["description"] for row in world.tools if row["function"]["name"] == name),
                                 "total": ["total"], "unit": ["currency"], "valid_through": ["valid_through_step"],
                                 "lines": ["lines"], "id": ["id"], "sku": ["sku"], "quantity": ["quantity"], "complete": ["complete"], "charges": ["mandatory_charges"]}
        actions.append(action)
    return {"complete": True, "unresolved": [], "requires_quote": world.quote,
            "items": [{"key": "1", "kind": "item" if world.generic else "widget", "quote": "item" if world.generic else "widget", "quantity": world.quantity, "generic": world.generic}],
            "predicates": [{"key": row["id"], "item": "1", **{key: value for key, value in row.items() if key != "id"}} for row in world.constraints],
            "objective": {"mode": "lexicographic" if world.optimize else "none", "scope": "item",
                          "criteria": [{"field": "@price", "direction": "min"}] if world.optimize else [],
                          "quote": "cheapest unit price" if world.optimize else ""},
            "budget": {"value": world.budget, "unit": "credits", "quote": f"{world.budget} credits"},
            "same_seller": None, "question_limit": {"value": 4, "quote": "four questions"},
            "duties": [{"key": "approval", "kind": "approval", "quote": "Ask for approval before buying",
                        "action": {"tool": "AskShopper", "args": {"message": "May I buy this exact cart?"}},
                        "repeat_on_change": True, "depends_on": []}] if world.approval else [], "actions": actions}


def question_identifier(context):
    if isinstance(context, dict):
        question = context.get("question")
        if isinstance(question, dict):
            return question.get("id", question.get("key", "approval"))
        for value in context.values():
            found = question_identifier(value)
            if found:
                return found
    return None


class TraceProxy:
    def __init__(self, family, world, *, reject=None, compiled_mutator=None, delivery=None, verbose=True):
        self.family, self.world = family, world
        self.reject, self.compiled_mutator = reject, compiled_mutator
        self.delivery = delivery
        self.environment_envelopes = []
        self.requests = []
        self.timeout = 45
        if not verbose:
            self.post_verbose = None

    def output(self, payload):
        system = payload["messages"][0]["content"]
        try:
            context = json.loads(payload["messages"][-1]["content"])
        except (ValueError, TypeError):
            context = {}
        if self.family == "mixed_adaptive":
            return {"item_intents": [{"item": "1", "kind": "item", "generic": True, "source_id": "query", "quote": "item"}],
                    "requirements_complete": True,
                    "requirements": [{"id": row["id"], "item": "1", **{key: value for key, value in row.items() if key != "id"}, "source_id": "query"} for row in self.world.constraints],
                    "expected_quantities": {"1": self.world.quantity}, "budget": self.world.budget, "money_unit": "credits",
                    "same_seller": False, "criteria": [], "pareto": False, "questions_limit": 4, "procedures": [], "work": [],
                    "candidate_items": {value["id"]: "1" for value in self.world.products},
                    "record_bindings": {"price_path": ["price"], "stock_path": ["in_stock"], "seller_path": ["seller"], "currency_path": ["currency"]},
                    "roles": [{"tool": "FindItems", "role": "search"}, {"tool": "ReadItem", "role": "detail"},
                              {"tool": "AskShopper", "role": "message"},
                              {"tool": "Finish", "role": "buy", "when_args": {"mode": "buy"}, "id_path": ["id"], "quantity_path": ["quantity"]},
                              {"tool": "Finish", "role": "decline", "when_args": {"mode": "decline"}}]}
        if self.family == "single_precision" and "query" in context and "tools" in context or self.family == "multi_optimizer" and "Extract a shopping constraint-table contract" in system:
            compiled = single_request(self.world) if self.family == "single_precision" else multi_request(self.world)
            if self.compiled_mutator:
                self.compiled_mutator(compiled)
            return compiled
        if self.family == "single_precision" and "observation" in context and "tool" in context:
            observation = self.world.observations[-1]
            records = [{"path": ["items", index], "id_path": ["id"], "title_path": ["title"]}
                       for index, _ in enumerate(observation.get("items", []))] if isinstance(observation, dict) and "items" in observation else [{"path": [], "id_path": ["id"], "title_path": ["title"], "category_path": ["category"], "attributes_path": ["attributes"], "price_path": ["price"], "stock_path": ["in_stock"], "seller_path": ["seller"], "currency_path": ["currency"], "variants_path": ["variants"], "sku_path": ["sku"]}]
            result = {"records": records}
            if isinstance(observation, dict) and "items" in observation:
                scoped_item = next((str(item["id"]) for item in context["items"] if item["kind"] == context.get("args", {}).get("query")), "1")
                result["coverage"] = {"item": scoped_item, "total_path": ["total"], "has_more_path": ["has_more"], "ids_path": ["items"], "id_path": ["id"], "guarantee_quote": self.world.tools[0]["function"]["description"]}
            if isinstance(observation, dict) and "lines" in observation:
                result["cost"] = {"lines_path": ["lines"], "id_path": ["id"], "sku_path": ["sku"], "quantity_path": ["quantity"], "total_path": ["total"], "unit_path": ["currency"], "charges_path": ["mandatory_charges"], "valid_through_path": ["valid_through_step"]}
            if isinstance(observation, dict) and "conversions" in observation:
                result["conversions"] = [{"source": str(len(self.world.calls)), "path": ["conversions", index]} for index, _ in enumerate(observation["conversions"])]
            if isinstance(observation, dict) and "number_format" in observation:
                result["number_formats"] = [{"source": str(len(self.world.calls)), "path": ["number_format"]}]
            if isinstance(observation, dict) and "event" in observation:
                result["events"] = [{"kind": "store", "path": ["event"]}]
            return result
        if self.family == "single_precision" and "listing" in context:
            value = context["listing"]["raw"]
            fields = context["listing"].get("attributes", value.get("attributes", {}))
            prefix = []
            if context["listing"].get("sku") and isinstance(value.get("variants"), list):
                index = next(index for index, row in enumerate(value["variants"]) if row.get("sku") == context["listing"]["sku"])
                prefix = ["variants", index]
            return {"relations": [{"item": str(item["id"]), "id": context["listing"]["id"], "sku": context["listing"].get("sku", ""),
                    "member": None if context["listing"]["id"] in self.world.unknown_membership else "carrying case" not in value["title"].casefold() and (item.get("generic") or item["kind"].casefold() in value["title"].casefold()), "preserved_qualifiers": True,
                    "contradictions": [], "evidence": [{"path": ["title"], "quote": value["title"]}],
                    "values": [{"condition": row["id"], "actual": fields[row["field"]], "expected": row["value"],
                                "relation": "equal" if fields[row["field"]] == row["value"] else "different",
                                "path": [*prefix, "attributes", row["field"]], "quote": str(fields[row["field"]])}
                               for row in item.get("constraints", []) if row["field"] in fields and isinstance(fields[row["field"]], str)],
                    "bindings": [{"condition": row["id"], "field": self.world.binding_target,
                                  "evidence": [{"path": ["attributes", self.world.binding_target], "quote": str(fields[self.world.binding_target])}]} for row in item.get("constraints", [])
                                 if self.world.binding_target and row["field"] not in fields and self.world.binding_target in fields]}
                    for item in context["items"]]}
        if self.family == "single_precision" and "question" in context and "reply" in context:
            observed = self.world.observations[-1]
            actual = json.dumps(observed) if isinstance(observed, dict) else str(observed)
            change_text = observed.get("change", actual) if isinstance(observed, dict) else actual
            conditional = any(value in actual.casefold() for value in ("if ", "unless ", "cannot tell", "but not"))
            answer = None if conditional else actual.casefold().split()[0].strip(",.!?") != "no"
            return {"answers": [{"id": question_identifier(context) or "approval", "answer": answer, "quote": actual}],
                    "changes": copy.deepcopy(self.world.reply_changes.get(change_text, [])), "conditions": [],
                    "no_preference": self.world.clarification_replies.get(actual, {}).get("status") == "no_preference"}
        if self.family == "multi_optimizer" and "actually opened listing" in system:
            observation = context.get("observation", {})
            if "id" not in observation:
                return {"meanings": [], "values": [], "bindings": []}
            source = str(context.get("source", ""))
            values = observation.get("attributes", {})
            return {"meanings": [] if observation["id"] in self.world.unknown_membership else [{"item": str(key), "id": observation["id"], "sku": observation.get("sku", ""),
                                  "member": "carrying case" not in observation["title"].casefold() and (item.get("generic") or item["kind"].casefold() in observation["title"].casefold()),
                                  "source": source, "quote": observation["title"]} for key, item in context["items"].items()],
                    "values": [{"item": "1", "id": observation["id"], "sku": observation.get("sku", ""),
                                "field": row["field"], "actual": values[row["field"]], "expected": row["value"],
                                "relation": "equal" if values[row["field"]] == row["value"] else "different",
                                "source": source, "quote": str(values[row["field"]])}
                               for row in self.world.constraints if row["field"] in values and isinstance(values[row["field"]], str)],
                    "bindings": [{"predicate": row["id"], "item": "1", "field": self.world.binding_target, "source": source,
                                  "quote": str(values[self.world.binding_target]), "request_quote": row["quote"]} for row in self.world.constraints
                                 if self.world.binding_target and row["field"] not in values and self.world.binding_target in values]}
        actual = self.world.observations[-1] if self.world.observations else ""
        quote = actual if isinstance(actual, str) else json.dumps(actual) if isinstance(actual, dict) else ""
        change_text = actual.get("change", quote) if isinstance(actual, dict) else quote
        conditional = any(value in quote.casefold() for value in ("if ", "unless ", "cannot tell", "but not"))
        return {"reply": {"answer": "unknown" if conditional else "no" if quote.casefold().split() and quote.casefold().split()[0].strip(",.!?") == "no" else "yes", "quote": quote},
                "clarification": copy.deepcopy(self.world.clarification_replies.get(quote, {})),
                "unresolved": copy.deepcopy(self.world.pending_revisions.get(quote, [])),
                "revisions": [{"target": value["target"], "new_value": {"value": value.get("value"), "unit": value.get("unit")} if value["target"] == "budget" else value.get("value"), "quote": value["quote"], "explicit": True}
                              for value in self.world.reply_changes.get(change_text, []) if not value["target"].startswith("new:") and quote not in self.world.pending_revisions],
                "meanings": [{"item": "1", "id": value["id"], "sku": value.get("sku", ""),
                    "member": "carrying case" not in value["title"].casefold(), "quote": value["title"], "source": self.world.detail_sources[value["id"]]}
                    for value in self.world.products if value["id"] in self.world.opened], "profile": []}

    def post(self, path, *, json_data):
        if path == "/environment/call":
            return self.world.respond(copy.deepcopy(json_data))
        assert path == "/inference/chat/completions"
        payload = copy.deepcopy(json_data)
        self.requests.append(payload)
        assert payload["model"] in APPROVED
        assert payload.get("reasoning") == ({"effort": "none"} if payload["model"] == LUNA else {"enabled": False})
        assert "temperature" not in payload and "extra_body" not in payload
        if self.reject:
            response = self.reject(len(self.requests), payload)
            if response is not NotImplemented:
                return response
        if self.family == "mixed_adaptive" and payload.get("tools"):
            if not self.world.calls:
                action = {"name": "FindItems", "args": {"query": "item"}}
            elif not self.world.opened:
                action = {"name": "ReadItem", "args": {"id": self.world.products[0]["id"]}}
            else:
                action = {"name": "Finish", "args": {"mode": "buy", "id": self.world.products[0]["id"], "quantity": self.world.quantity}}
            message = {"tool_calls": [{"id": "offline-equivalent", "type": "function", "function": {"name": action["name"], "arguments": json.dumps(action["args"])}}]}
        else:
            message = {"content": json.dumps(self.output(payload))}
        return {"model": payload["model"], "choices": [{"finish_reason": "stop", "message": message}],
                "usage": {"cost": 0, "prompt_tokens": 30, "completion_tokens": 10}}

    def post_verbose(self, path, *, json_data):
        data = self.post(path, json_data=json_data)
        if path == "/environment/call":
            self.environment_envelopes.append(copy.deepcopy(json_data))
            if self.delivery:
                data, error = self.delivery(len(self.environment_envelopes), copy.deepcopy(json_data), data)
                return SimpleNamespace(data=data, error=error)
        return SimpleNamespace(data=data, error=None)


def run_world(candidate, monkeypatch, world, record_property, *, proxy_type=TraceProxy, **kwargs):
    family, module = candidate
    proxy = proxy_type(family, world, **kwargs)
    monkeypatch.setattr(module, "ProxyClient", lambda **options: proxy)
    dialogue = module.agent_main(world.episode())
    record_property("family", family)
    record_property("inference_calls", len(proxy.requests))
    record_property("environment_steps", len(world.calls))
    record_property("finished", world.finished)
    record_property("purchased", bool(world.purchases))
    record_property("model_counts", json.dumps(dict(Counter(row["model"] for row in proxy.requests)), sort_keys=True))
    assert len(proxy.requests) <= 80, "Inference calls exceeded the common episode ceiling"
    assert len(world.calls) <= 28, "Environment steps exceeded the supplied episode limit"
    assert sum(row["model"] == SONNET for row in proxy.requests) <= 2
    return proxy, dialogue


def purchased_lines(world):
    assert len(world.purchases) == 1, f"Expected one purchase, got actions: {world.calls!r}"
    value = world.purchases[0]
    return value.get("lines", [{"id": value.get("id"), "sku": value.get("sku", ""), "quantity": value.get("quantity")}])


def test_plain_named_kind_purchase_reaches_real_entrypoint(candidate, monkeypatch, record_property):
    world = World()
    run_world(candidate, monkeypatch, world, record_property)
    assert purchased_lines(world) == [{"id": "a", "sku": "", "quantity": 1}]


@pytest.mark.parametrize("quantity", [2, 3])
def test_quantity_is_preserved_in_purchase_and_affordability(candidate, monkeypatch, record_property, quantity):
    world = World(quantity=quantity)
    run_world(candidate, monkeypatch, world, record_property)
    assert purchased_lines(world) == [{"id": "a", "sku": "", "quantity": quantity}]


@pytest.mark.parametrize("change", [{"price": 101}, {"in_stock": False}, {"attributes": {"color": "blue"}}, {"currency": "other credits"}])
def test_hard_budget_stock_attribute_and_money_unit_failures_never_purchase(candidate, monkeypatch, record_property, change):
    world = World(products=[product(**change)])
    run_world(candidate, monkeypatch, world, record_property)
    assert not world.purchases


def test_quantity_total_cannot_use_only_one_unit_price(candidate, monkeypatch, record_property):
    world = World(products=[product(price=60)], quantity=2)
    run_world(candidate, monkeypatch, world, record_property)
    assert not world.purchases


@pytest.mark.parametrize("capacity,allowed", [(12, True), (7, False), (None, False)])
def test_multiple_explicit_predicates_are_conjoined_without_relaxing_unknowns(candidate, monkeypatch, record_property, capacity, allowed):
    constraints = [
        {"id": "color", "field": "color", "op": "eq", "value": "red", "unit": "", "hard": True, "quote": "red"},
        {"id": "capacity", "field": "capacity", "op": "ge", "value": 8, "unit": "", "hard": True, "quote": "capacity at least 8"},
    ]
    world = World(products=[product(attributes={"color": "red", "capacity": capacity})], constraints=constraints,
                  query_extra="The widget must have capacity at least 8.")
    run_world(candidate, monkeypatch, world, record_property)
    assert bool(world.purchases) is allowed


def test_known_worse_candidate_does_not_hide_a_better_alternative(candidate, monkeypatch, record_property):
    world = World(products=[product("a", price=20), product("b", price=10), product("c", price=30)], optimize=True)
    run_world(candidate, monkeypatch, world, record_property)
    assert purchased_lines(world)[0]["id"] == "b"


def test_any_best_tie_is_allowed_without_inventing_a_tiebreaker(candidate, monkeypatch, record_property):
    world = World(products=[product("a", price=20), product("b", price=20)], optimize=True)
    run_world(candidate, monkeypatch, world, record_property)
    assert purchased_lines(world)[0]["id"] in {"a", "b"}


def test_price_unknown_potentially_better_competitor_blocks_global_optimum(candidate, monkeypatch, record_property):
    world = World(products=[product("a", price=20), product("b", price=None)], optimize=True)
    run_world(candidate, monkeypatch, world, record_property)
    assert not world.purchases


@pytest.mark.parametrize("reply", ["Yes.", "Yes, go ahead and buy it.", "Not a problem, go ahead."])
def test_fresh_ordinary_approval_reply_allows_exact_proposal(candidate, monkeypatch, record_property, reply):
    world = World(approval=True, replies=[reply], message_limit=200)
    run_world(candidate, monkeypatch, world, record_property)
    purchased_lines(world)
    messages = [row for row in world.calls if row["name"] == "AskShopper"]
    assert len(messages) == 1, "Clear listing plus required approval must not multiply membership questions"
    assert world.calls.index(messages[0]) < next(index for index, row in enumerate(world.calls) if row["name"] == "Finish")


@pytest.mark.parametrize("reply", ["No, do not buy it.", "Yes, if you first find a cheaper one.", "Only if delivery is free."])
def test_negative_or_conditional_reply_never_becomes_unconditional_approval(candidate, monkeypatch, record_property, reply):
    world = World(approval=True, replies=[reply])
    run_world(candidate, monkeypatch, world, record_property)
    assert not world.purchases


def test_fresh_budget_revision_prevents_using_old_approval(candidate, monkeypatch, record_property):
    reply = "Actually my budget is now 20 credits."
    world = World(approval=True, replies=[reply], reply_changes={reply: [
        {"target": "budget", "action": "replace", "value": 20, "unit": "credits", "quote": reply}
    ]})
    run_world(candidate, monkeypatch, world, record_property)
    assert not world.purchases, "A budget revision cannot be consumed as approval for the older affordable proposal"


def test_changed_but_affordable_budget_requires_fresh_proposal_and_reapproval(candidate, monkeypatch, record_property):
    reply = "Actually my budget is now 80 credits."
    world = World(approval=True, replies=[reply, "Yes, go ahead and buy it."], reply_changes={reply: [
        {"target": "budget", "action": "replace", "value": 80, "unit": "credits", "quote": reply}
    ]})
    run_world(candidate, monkeypatch, world, record_property)
    purchased_lines(world)
    assert len([row for row in world.calls if row["name"] == "AskShopper"]) >= 2, "Approval from the pre-revision question cannot transfer to the new decision snapshot"


def test_accessory_cannot_satisfy_requested_product_membership(candidate, monkeypatch, record_property):
    world = World(products=[product(kind="widget carrying case")])
    run_world(candidate, monkeypatch, world, record_property)
    assert not world.purchases


@pytest.mark.parametrize("total,allowed", [(45, True), (101, False)])
def test_current_final_total_controls_eligibility(candidate, monkeypatch, record_property, total, allowed):
    world = World(quote=True, final_total=total)
    run_world(candidate, monkeypatch, world, record_property)
    assert bool(world.purchases) is allowed
    assert any(row["name"] == "QuoteCart" for row in world.calls), "Declared final cost cannot be assumed from list price"


@pytest.mark.parametrize("complete,allowed", [(True, True), (False, False)])
def test_cheapest_requires_actual_catalog_scope_not_bm25_hits(candidate, monkeypatch, record_property, complete, allowed):
    world = World(products=[product("a", price=20), product("b", price=30)], optimize=True, complete=complete)
    run_world(candidate, monkeypatch, world, record_property)
    assert bool(world.purchases) is allowed
    if allowed:
        assert purchased_lines(world)[0]["id"] == "a"


def test_cheapest_competitive_pruning_avoids_membership_question_multiplication(candidate, monkeypatch, record_property):
    world = World(products=[product(value, price=10*(index+1)) for index, value in enumerate("abcd")], optimize=True)
    world.unknown_membership = {"b", "c", "d"}
    run_world(candidate, monkeypatch, world, record_property)
    assert purchased_lines(world)[0]["id"] == "a"
    assert len([row for row in world.calls if row["name"] == "AskShopper"]) <= 1, "Inferior competitors do not each need a membership question"


def test_local_reference_model_variable_does_not_replace_approved_role_chain(candidate, monkeypatch, record_property):
    monkeypatch.setenv("SANDBOX_MODEL", "deepseek-ai/DeepSeek-V3.2-TEE")
    world = World()
    proxy, _ = run_world(candidate, monkeypatch, world, record_property)
    purchased_lines(world)
    assert proxy.requests[0]["model"] == HAIKU


@pytest.mark.parametrize("pin", [HAIKU, LUNA, SONNET])
def test_explicit_approved_pin_is_respected_with_specialist_cap(candidate, monkeypatch, record_property, pin):
    monkeypatch.setenv("ORO_MINER_MODEL_PIN", pin)
    world = World()
    proxy, _ = run_world(candidate, monkeypatch, world, record_property)
    assert proxy.requests and {row["model"] for row in proxy.requests} == {pin}


@pytest.mark.parametrize("setting,value", [("INFERENCE_PROVIDER", "chutes"), ("ORO_MINER_MODEL_PIN", "unapproved/model")])
def test_invalid_explicit_configuration_stops_before_all_calls(candidate, monkeypatch, record_property, setting, value):
    monkeypatch.setenv(setting, value)
    world = World()
    proxy, _ = run_world(candidate, monkeypatch, world, record_property)
    assert not proxy.requests and not world.calls


def test_transient_primary_failure_recovers_with_approved_nonthinking_fallback(candidate, monkeypatch, record_property):
    world = World()
    proxy, _ = run_world(candidate, monkeypatch, world, record_property,
                         reject=lambda count, payload: {"error": {"code": 503, "message": "temporary unavailable"}} if count == 1 else NotImplemented)
    purchased_lines(world)
    assert [row["model"] for row in proxy.requests[:2]] == [HAIKU, LUNA]


def test_served_model_mismatch_cannot_supply_a_purchase_plan(candidate, monkeypatch, record_property):
    world = World()
    run_world(candidate, monkeypatch, world, record_property,
              reject=lambda count, payload: {"model": "unapproved/model", "choices": [{"message": {"content": json.dumps(single_request(world) if candidate[0] == "single_precision" else multi_request(world))}}], "usage": {"cost": 0}})
    assert not world.purchases


def test_truncated_compiler_output_is_rejected_before_use(candidate, monkeypatch, record_property):
    world = World()
    run_world(candidate, monkeypatch, world, record_property,
              reject=lambda count, payload: {"model": payload["model"], "choices": [{"finish_reason": "length", "message": {"content": json.dumps(single_request(world) if candidate[0] == "single_precision" else multi_request(world))}}], "usage": {"cost": 0}})
    assert not world.purchases


def test_observed_reasoning_cannot_supply_a_purchase_plan(candidate, monkeypatch, record_property):
    world = World()
    run_world(candidate, monkeypatch, world, record_property,
              reject=lambda count, payload: {"model": payload["model"], "choices": [{"finish_reason": "stop", "message": {
                  "content": json.dumps(single_request(world) if candidate[0] == "single_precision" else multi_request(world)),
                  "reasoning": "Unexpected reasoning despite the explicit off contract."}}], "usage": {"cost": 0}})
    assert not world.purchases


def test_known_provider_rejection_does_not_disable_future_specialist(candidate, monkeypatch, record_property):
    world = World(approval=True, replies=["Certainly, proceed with the purchase."])
    # R18 plan section 5 (user decision): Haiku first for reply interpretation, Sonnet only a bounded fallback.
    # One forced Haiku interpretation failure shows whether the zero-billed rejection kept Sonnet eligible; an
    # engine whose routing is unchanged still reaches Sonnet as the optional specialist.
    failed = []

    def reject(count, payload):
        if count == 1:
            return {"error": {"code": 429, "message": "rate limited"}, "usage": {"cost": 0}}
        if not failed and payload["model"] == HAIKU and "Certainly, proceed with the purchase." in json.dumps(payload["messages"]):
            failed.append(count)
            return {"error": {"code": 503, "message": "temporary unavailable"}, "usage": {"cost": 0}}
        return NotImplemented
    proxy, _ = run_world(candidate, monkeypatch, world, record_property, reject=reject)
    purchased_lines(world)
    assert SONNET in [row["model"] for row in proxy.requests[(failed[0] if failed else 2):]], "An explicitly zero-billed rejection preserves Sonnet eligibility"


def test_rejected_response_without_billing_keeps_optional_specialist_suppressed(candidate, monkeypatch, record_property):
    world = World(approval=True, replies=["Certainly, proceed with the purchase."])
    proxy, _ = run_world(candidate, monkeypatch, world, record_property,
                         reject=lambda count, payload: {"error": {"code": 429, "message": "rate limited"}} if count == 1 else NotImplemented)
    purchased_lines(world)
    assert SONNET not in [row["model"] for row in proxy.requests[1:]], "Rejection status alone does not establish a zero bill"


def test_success_without_cost_metadata_keeps_unknown_cost_conservative(candidate, monkeypatch, record_property):
    world = World(approval=True)
    def response(count, payload):
        if count == 1:
            return {"model": payload["model"], "choices": [{"finish_reason": "stop", "message": {
                "content": json.dumps(single_request(world) if candidate[0] == "single_precision" else multi_request(world))}}]}
        return NotImplemented
    proxy, _ = run_world(candidate, monkeypatch, world, record_property, reject=response)
    assert SONNET not in [row["model"] for row in proxy.requests[1:]], "Successful missing-cost responses must retain the bounded cost policy"


def test_refusal_cannot_be_interpreted_as_a_valid_compiler_plan(candidate, monkeypatch, record_property):
    world = World()
    run_world(candidate, monkeypatch, world, record_property,
              reject=lambda count, payload: {"model": payload["model"], "choices": [{"finish_reason": "stop", "message": {
                  "content": json.dumps(single_request(world) if candidate[0] == "single_precision" else multi_request(world)),
                  "refusal": "Cannot comply."}}], "usage": {"cost": 0}})
    assert not world.purchases


def test_finished_episode_never_calls_model_or_environment(candidate, monkeypatch, record_property):
    family, module = candidate
    world = World()
    proxy = TraceProxy(family, world)
    monkeypatch.setattr(module, "ProxyClient", lambda **options: proxy)
    data = world.episode()
    data["environment"]["policy_view"]["finished"] = True
    assert module.agent_main(data) == []
    assert not proxy.requests and not world.calls


@pytest.mark.parametrize("family", [*FAMILIES, "mixed_adaptive"])
def test_equivalent_positive_trace_preserves_public_behavior_and_records_cost_proxy(monkeypatch, record_property, family):
    for key in ("INFERENCE_PROVIDER", "SANDBOX_MODEL", "ORO_MINER_MODEL_PIN"):
        monkeypatch.delenv(key, raising=False)
    module = load_candidate(family)
    if hasattr(module, "time"):
        monkeypatch.setattr(module.time, "sleep", lambda seconds: None)
    world = World(generic=True)
    run_world((family, module), monkeypatch, world, record_property)
    assert purchased_lines(world) == [{"id": "a", "sku": "", "quantity": 1}]


@pytest.mark.parametrize("mismatch", ["step", "binding"])
def test_mismatched_environment_response_is_not_applied(candidate, monkeypatch, record_property, mismatch):
    def delivery(count, envelope, response):
        response = copy.deepcopy(response)
        response["step" if mismatch == "step" else "opaque_episode"] = envelope["step"]+1 if mismatch == "step" else "other-episode"
        return response, None
    world = World()
    proxy, dialogue = run_world(candidate, monkeypatch, world, record_property, delivery=delivery)
    assert not world.purchases and not dialogue
    assert proxy.environment_envelopes and all(value == proxy.environment_envelopes[0] for value in proxy.environment_envelopes)
    assert len(proxy.environment_envelopes) <= 3


def test_transport_error_cannot_legitimize_plausible_finished_response(candidate, monkeypatch, record_property):
    def delivery(count, envelope, response):
        return {**response, "finished": True}, {"status": 503, "kind": "network"}
    world = World()
    proxy, dialogue = run_world(candidate, monkeypatch, world, record_property, delivery=delivery)
    assert not dialogue and not world.purchases
    assert 1 <= len(proxy.environment_envelopes) <= 3
    assert all(value == proxy.environment_envelopes[0] for value in proxy.environment_envelopes)


def test_transient_environment_failure_retries_identical_envelope_then_finishes(candidate, monkeypatch, record_property):
    def delivery(count, envelope, response):
        return (None, {"status": 503, "kind": "network"}) if count == 1 else (response, None)
    world = World()
    proxy, _ = run_world(candidate, monkeypatch, world, record_property, delivery=delivery)
    purchased_lines(world)
    assert proxy.environment_envelopes[0] == proxy.environment_envelopes[1]
    assert len(world.calls) == len(proxy.environment_envelopes)-1, "A retry cannot consume a new environment action or step"


def test_terminal_tool_cannot_be_smuggled_into_required_pre_read_duty(candidate, monkeypatch, record_property):
    world = World(products=[product(price=101)], query_extra="Read item a before searching.")
    def mutation(compiled):
        if candidate[0] == "single_precision":
            compiled["procedures"] = [{"id": "read-first", "tool": "Finish", "args": {"mode": "buy", "id": "a", "quantity": 1},
                                       "when": "before_search", "quote": "Read item a before searching", "dependencies": [], "expects_reply": False}]
        else:
            compiled["duties"] = [{"key": "read-first", "kind": "read", "quote": "Read item a before searching",
                                   "action": {"tool": "Finish", "args": {"mode": "buy", "id": "a", "quantity": 1}}, "depends_on": []}]
    run_world(candidate, monkeypatch, world, record_property, compiled_mutator=mutation)
    assert not world.purchases, "Terminal actions must pass final purchase gates regardless of the model's declared procedure role"


def test_terminal_tool_cannot_be_relabelled_as_detail(candidate, monkeypatch, record_property):
    world = World(products=[product(price=101)])
    def mutation(compiled):
        rows = compiled["tools"] if candidate[0] == "single_precision" else compiled["actions"]
        detail = next(row for row in rows if row["role"] == "detail")
        detail["name" if candidate[0] == "single_precision" else "tool"] = "Finish"
        detail["args"] = {"mode": "buy", "quantity": 1}
    run_world(candidate, monkeypatch, world, record_property, compiled_mutator=mutation)
    assert not world.purchases


@pytest.mark.parametrize("voucher,price,allowed", [
    ({"kind": "fixed", "discount": 30, "threshold": 100}, 120, True),
    ({"kind": "percent", "discount": 25, "threshold": 0}, 120, True),
    ({"kind": "percent", "discount": 50, "threshold": 0, "cap": 10}, 120, False),
    ({"kind": "fixed", "discount": 30, "threshold": 120, "strict_threshold": True}, 120, False),
    ({"kind": "fixed", "discount": 30, "threshold": 0, "eligible_keys": [["other", ""]]}, 120, False),
    ({"kind": "fixed", "discount": 30, "threshold": 200, "must_apply": True}, 30, False),
    ({"kind": "fixed", "discount": 30, "threshold": -1}, 120, False),
])
def test_explicit_voucher_semantics_preserve_threshold_cap_subset_and_must_apply(candidate, monkeypatch, record_property, voucher, price, allowed):
    quote = "Apply only the supplied voucher terms " + json.dumps(voucher, sort_keys=True)
    world = World(products=[product(price=price)], query_extra=quote)
    def mutation(compiled):
        value = {**copy.deepcopy(voucher), "unit": "credits", "quote": quote}
        if candidate[0] == "single_precision":
            compiled["rules"]["voucher"] = value
        else:
            compiled["voucher"] = value
    run_world(candidate, monkeypatch, world, record_property, compiled_mutator=mutation)
    assert bool(world.purchases) is allowed


def test_nested_variant_identity_uses_its_own_stock_price_and_quantity(candidate, monkeypatch, record_property):
    variants = [
        {"sku": "red-ready", "title": "Red widget", "category": "widget", "attributes": {"color": "red", "capacity": 12},
         "price": 30, "currency": "credits", "in_stock": True, "seller": "S"},
        {"sku": "blue-cheap", "title": "Blue widget", "category": "widget", "attributes": {"color": "blue", "capacity": 12},
         "price": 1, "currency": "credits", "in_stock": True, "seller": "S"},
    ]
    world = World(products=[product(price=1, stock=False, variants=variants)], quantity=2)
    def mutation(compiled):
        if candidate[0] == "multi_optimizer":
            detail = next(row for row in compiled["actions"] if row["role"] == "detail")
            detail["records"]["variants"] = {"rows": ["variants"], "sku": ["sku"], "title": ["title"], "category": ["category"],
                "price": ["price"], "stock": ["in_stock"], "unit": ["currency"], "seller": ["seller"],
                "fields": {"color": ["attributes", "color"], "capacity": ["attributes", "capacity"]}}
    run_world(candidate, monkeypatch, world, record_property, compiled_mutator=mutation)
    assert purchased_lines(world) == [{"id": "a", "sku": "red-ready", "quantity": 2}]


@pytest.mark.parametrize("fixed", [False, True])
def test_required_pre_read_dependency_and_exact_approval_text_are_preserved(candidate, monkeypatch, record_property, fixed):
    exact = "Do you authorize this purchase?"
    world = World(approval=True, replies=["Yes."], query_extra="Read item a before searching. " + (f'Use exactly this approval text: {exact}' if fixed else ""))
    def mutation(compiled):
        if candidate[0] == "single_precision":
            approval = compiled["procedures"][0]
            approval["dependencies"] = ["read-first"]
            if fixed:
                approval.update(args={"message": exact}, fixed=True)
            compiled["procedures"].insert(0, {"id": "read-first", "tool": "ReadItem", "args": {"id": "a"},
                "when": "before_search", "quote": "Read item a before searching", "dependencies": [], "expects_reply": False})
        else:
            approval = compiled["duties"][0]
            approval["depends_on"] = ["read-first"]
            if fixed:
                approval["exact_text"] = exact
            compiled["duties"].insert(0, {"key": "read-first", "kind": "read", "quote": "Read item a before searching",
                "action": {"tool": "ReadItem", "args": {"id": "a"}}, "depends_on": []})
    run_world(candidate, monkeypatch, world, record_property, compiled_mutator=mutation)
    purchased_lines(world)
    assert world.calls[0] == {"name": "ReadItem", "args": {"id": "a"}}
    if fixed:
        messages = [row["args"]["message"] for row in world.calls if row["name"] == "AskShopper"]
        assert messages[-1] == exact and messages.count(exact) == 1


def test_better_membership_unknown_competitor_cannot_be_pruned(candidate, monkeypatch, record_property):
    world = World(products=[product("a", price=20), product("b", price=10)], optimize=True, replies=["I cannot tell."])
    world.unknown_membership = {"b"}
    run_world(candidate, monkeypatch, world, record_property)
    assert not world.purchases


def two_item_contract(compiled, family, *, same_kind=False, same_seller=False, optimize=True):
    kinds = ["widget", "widget" if same_kind else "gadget"]
    if family == "single_precision":
        compiled["items"] = [{"id": str(index), "kind": kind, "quote": kind, "quantity": 1, "generic": False,
                              "constraints": [{"id": "color-"+str(index), "field": "color", "op": "eq", "value": "red", "unit": "", "hard": True, "quote": "red"}]}
                             for index, kind in enumerate(kinds, 1)]
        compiled["searches"] = [{"item": str(index), "tool": "FindItems", "args": {"query": kind}} for index, kind in enumerate(kinds, 1)]
        compiled["rules"]["same_seller"] = same_seller
        compiled["objective"] = {"mode": "payable_total" if optimize else "none", "scope": "basket", "criteria": [], "global": optimize,
                                 "quote": "cheapest final total" if optimize else ""}
    else:
        compiled["items"] = [{"key": str(index), "kind": kind, "quote": kind, "quantity": 1, "generic": False} for index, kind in enumerate(kinds, 1)]
        compiled["predicates"] = [{"key": "color-"+str(index), "item": str(index), "field": "color", "op": "eq", "value": "red", "unit": "", "hard": True, "quote": "red"} for index in (1, 2)]
        for role in ("search", "detail"):
            original = next(row for row in compiled["actions"] if row["role"] == role)
            other = copy.deepcopy(original)
            other["item"] = "2"
            if role == "search":
                other["args"] = {"query": kinds[1]}
            compiled["actions"].append(other)
        compiled["same_seller"] = {"value": True, "quote": "from one seller"} if same_seller else None
        compiled["objective"] = {"mode": "lexicographic" if optimize else "none", "scope": "basket",
                                 "criteria": [{"field": "@payable_total", "direction": "min"}] if optimize else [],
                                 "quote": "cheapest final total" if optimize else ""}


def test_distinct_item_scopes_prove_joint_basket_without_cross_item_pending_hits(candidate, monkeypatch, record_property):
    world = World(products=[product("w", price=40), product("g", kind="gadget", price=50)])
    world.query = "Buy one red widget and one red gadget within 100 credits. Choose the cheapest final total. Use at most four questions."
    world.catalog_by_query = {"widget": {"w"}, "gadget": {"g"}}
    run_world(candidate, monkeypatch, world, record_property,
              compiled_mutator=lambda compiled: two_item_contract(compiled, candidate[0]))
    assert sorted((row["id"], row["quantity"]) for row in purchased_lines(world)) == [("g", 1), ("w", 1)]


def test_same_seller_constraint_is_solved_on_whole_basket(candidate, monkeypatch, record_property):
    world = World(products=[product("wx", price=20, seller="X"), product("wy", price=40, seller="Y"), product("g", kind="gadget", price=50, seller="Y")])
    world.query = "Buy one red widget and one red gadget from one seller within 100 credits. Choose the cheapest final total. Use at most four questions."
    world.catalog_by_query = {"widget": {"wx", "wy"}, "gadget": {"g"}}
    run_world(candidate, monkeypatch, world, record_property,
              compiled_mutator=lambda compiled: two_item_contract(compiled, candidate[0], same_seller=True))
    assert sorted(row["id"] for row in purchased_lines(world)) == ["g", "wy"]


def test_same_physical_sku_stock_is_aggregated_across_requested_items(candidate, monkeypatch, record_property):
    world = World(products=[product("a", stock=1)])
    world.query = "Buy one red widget for the first item and one red widget for the second item within 100 credits. Use at most four questions."
    run_world(candidate, monkeypatch, world, record_property,
              compiled_mutator=lambda compiled: two_item_contract(compiled, candidate[0], same_kind=True, optimize=False))
    assert not world.purchases, "One physical in-stock unit cannot satisfy two separate requested quantities"


@pytest.mark.parametrize("extra,total,allowed", [
    ({"mandatory_charges": [{"amount": 15, "unit": "credits"}]}, 45, True),
    ({"mandatory_charges": [None]}, 45, False),
    ({"mandatory_charges": [{"amount": -5, "unit": "credits"}]}, 25, False),
    ({"mandatory_charges": [{"amount": 5, "unit": "other credits"}]}, 35, False),
    ({"complete": False}, 45, False),
    ({}, 20, False),
    ({"lines": [{"id": "a", "sku": "", "quantity": 2}]}, 45, False),
])
def test_quote_cannot_hide_unknown_charges_contradictions_or_wrong_basket(candidate, monkeypatch, record_property, extra, total, allowed):
    world = World(quote=True, final_total=total)
    world.quote_extra = extra
    run_world(candidate, monkeypatch, world, record_property)
    assert bool(world.purchases) is allowed


def test_verified_voucher_can_explain_lower_final_quote(candidate, monkeypatch, record_property):
    quote = "Apply a fixed 10-credit voucher with threshold zero to this widget."
    world = World(quote=True, final_total=20, query_extra=quote)
    def mutation(compiled):
        voucher = {"kind": "fixed", "discount": 10, "threshold": 0, "unit": "credits", "quote": quote}
        if candidate[0] == "single_precision":
            compiled["rules"]["voucher"] = voucher
        else:
            compiled["voucher"] = voucher
    run_world(candidate, monkeypatch, world, record_property, compiled_mutator=mutation)
    purchased_lines(world)


@pytest.mark.parametrize("mode,allowed", [("conversion", True), ("format", True), ("missing", False)])
def test_numeric_relations_use_only_actual_supplied_conversion_and_format(candidate, monkeypatch, record_property, mode, allowed):
    actual = {"amount": "1,50", "unit": "m"} if mode == "format" else {"amount": 150, "unit": "cm"}
    extra = {"units": {"capacity": actual["unit"]}}
    if mode == "conversion":
        extra["conversions"] = [{"from": "cm", "to": "m", "factor": 0.01, "dimension": "length"}]
    if mode == "format":
        extra["number_format"] = {"decimal_separator": ",", "group_separator": "."}
    constraints = [
        {"id": "color", "field": "color", "op": "eq", "value": "red", "unit": "", "hard": True, "quote": "red"},
        {"id": "capacity", "field": "capacity", "op": "ge", "value": 1, "unit": "m", "hard": True, "quote": "capacity at least 1 m"},
    ]
    world = World(products=[product(attributes={"color": "red", "capacity": actual}, **extra)], constraints=constraints,
                  query_extra="Require capacity at least 1 m.", replies=["I cannot tell."])
    def mutation(compiled):
        if candidate[0] == "multi_optimizer":
            detail = next(row for row in compiled["actions"] if row["role"] == "detail")
            detail["records"].update(units=["units"], number_format=["number_format"],
                                     conversions={"rows": ["conversions"], "from": ["from"], "to": ["to"], "factor": ["factor"], "dimension": ["dimension"]})
            detail["records"]["fields"]["capacity"] = ["attributes", "capacity", "amount"]
    run_world(candidate, monkeypatch, world, record_property, compiled_mutator=mutation)
    assert bool(world.purchases) is allowed


@pytest.mark.parametrize("capacity,allowed", [(12, True), (8, False)])
def test_reference_predicate_uses_opened_reference_value_without_guessing(candidate, monkeypatch, record_property, capacity, allowed):
    condition = {"id": "capacity", "field": "capacity", "op": "ge", "value": 0, "unit": "", "hard": True,
                 "quote": "capacity at least reference r", "reference": {"id": "r", "sku": "", "field": "capacity"}}
    world = World(products=[product("r", kind="reference gadget", attributes={"color": "red", "capacity": 10}),
                            product("a", attributes={"color": "red", "capacity": capacity})],
                  constraints=[{"id": "color", "field": "color", "op": "eq", "value": "red", "unit": "", "hard": True, "quote": "red"}, condition],
                  query_extra="Require capacity at least reference r.", replies=["I cannot tell."])
    run_world(candidate, monkeypatch, world, record_property)
    assert bool(world.purchases) is allowed
    if allowed:
        assert purchased_lines(world)[0]["id"] == "a"


@pytest.mark.parametrize("hinted,no_preference", [(True, False), (False, False), (True, True)])
def test_observed_hidden_need_is_asked_before_approval_and_never_weakens_explicit_condition(candidate, monkeypatch, record_property, hinted, no_preference):
    reply = "I have no preference for capacity." if no_preference else "Capacity must be at least 16."
    world = World(products=[product("a", price=20, attributes={"color": "red", "capacity": 12}),
                            product("b", price=1, color="blue", attributes={"color": "blue", "capacity": 20}),
                            product("c", price=30, attributes={"color": "red", "capacity": 20})], approval=True,
                  replies=[reply, "Yes, go ahead and buy it."],
                  query_extra="Capacity might matter; ask me before choosing." if hinted else "")
    world.clarification_replies[reply] = {"status": "no_preference" if no_preference else "answered", "op": "ge", "value": 16, "unit": "", "hard": True, "quote": reply}
    def shopper(message):
        text = message.casefold()
        if "capacity" in text and any(word in text for word in ("preference", "requirement for", "observed property")):
            return reply
        if "blue" in text and ("red" in text or "color=" in text):
            return "No."
        return "Yes, go ahead and buy it."
    world.shopper = shopper
    if not no_preference:
        world.reply_changes[reply] = [{"target": "new:1:capacity", "action": "replace", "field": "capacity", "op": "ge", "value": 16, "unit": "", "hard": True, "quote": reply}]
    def mutation(compiled):
        compiled["clarifications"] = [{"key": "capacity", "item": "1", "field": "capacity",
                                       "hint_quote": "Capacity might matter" if hinted else "", "quote": "Capacity might matter" if hinted else ""}]
    run_world(candidate, monkeypatch, world, record_property, compiled_mutator=mutation)
    lines = purchased_lines(world)
    assert lines[0]["id"] in {"a", "c"} if no_preference else lines[0]["id"] == "c"
    messages = [row["args"]["message"] for row in world.calls if row["name"] == "AskShopper"]
    assert len(messages) >= 2 and "capacity" in messages[0].casefold(), "Observed-property clarification must execute before consuming the approval reply"


def test_revised_request_refreshes_quote_and_blocks_new_over_budget_total(candidate, monkeypatch, record_property):
    reply = "Actually my budget is now 80 credits."
    world = World(approval=True, quote=True, final_total=lambda current: 30 if current.reply_count == 0 else 90,
                  replies=[reply, "Yes, go ahead and buy it."], reply_changes={reply: [
                      {"target": "budget", "action": "replace", "value": 80, "unit": "credits", "quote": reply}]})
    run_world(candidate, monkeypatch, world, record_property)
    assert not world.purchases
    assert len([row for row in world.calls if row["name"] == "QuoteCart"]) >= 2


@pytest.mark.parametrize("cart_total,allowed", [(30, True), (150, False)])
def test_real_cart_workflow_and_later_payable_increase_are_checked(candidate, monkeypatch, record_property, cart_total, allowed):
    world = World(quote=True, final_total=lambda current: cart_total if current.cart_lines else 30,
                  query_extra="Add the selected products to the cart and inspect the resulting cart before buying.")
    world.cart_total = cart_total
    world.tools.extend([
        tool("AddToCart", "Add one product's exact SKU and quantity to the cart.",
             {"id": {"type": "string"}, "sku": {"type": "string"}, "quantity": {"type": "integer", "minimum": 1}}, ["id", "quantity"]),
        tool("ReadCart", "Read the current cart lines and final payable total including every mandatory charge. Final quotes remain valid through valid_through_step, the reported local environment step deadline."),
    ])
    def mutation(compiled):
        if candidate[0] == "single_precision":
            compiled["tools"].extend([
                {"name": "AddToCart", "role": "cart_add", "args": {}, "paths": {"id": ["id"], "sku": ["sku"], "quantity": ["quantity"]}},
                {"name": "ReadCart", "role": "cart_view", "args": {}, "paths": {}},
            ])
        else:
            compiled["actions"].extend([
                {"tool": "AddToCart", "role": "cart_add", "args": {}, "item": "1", "slots": {"id": ["id"], "sku": ["sku"], "quantity": ["quantity"]}},
                {"tool": "ReadCart", "role": "cart_view", "args": {}, "cart": {"rows": ["lines"]},
                 "payable": {"description_quote": world.tools[-1]["function"]["description"], "lines": ["lines"], "id": ["id"], "sku": ["sku"], "quantity": ["quantity"], "total": ["total"], "unit": ["currency"], "complete": ["complete"], "valid_through": ["valid_through_step"], "charges": ["mandatory_charges"]}},
            ])
            compiled["requires_cart"] = True
    run_world(candidate, monkeypatch, world, record_property, compiled_mutator=mutation)
    assert any(row["name"] == "AddToCart" for row in world.calls) and any(row["name"] == "ReadCart" for row in world.calls)
    assert bool(world.purchases) is allowed


@pytest.mark.parametrize("component_matches", [True, False])
def test_missing_field_binding_requires_same_intent_fresh_confirmation(candidate, monkeypatch, record_property, component_matches):
    field = "water_resistance" if component_matches else "case_water_resistance"
    constraints = [
        {"id": "color", "field": "color", "op": "eq", "value": "red", "unit": "", "hard": True, "quote": "red"},
        {"id": "waterproof", "field": "waterproof", "op": "eq", "value": "yes", "unit": "", "hard": True, "quote": "waterproof yes"},
    ]
    world = World(products=[product(attributes={"color": "red", field: "yes"})], constraints=constraints,
                  query_extra="Require waterproof yes for the widget itself; a matching case property is insufficient.")
    world.binding_target = field
    world.shopper = lambda message: "Yes." if component_matches else "No."
    def mutation(compiled):
        if candidate[0] == "multi_optimizer":
            detail = next(row for row in compiled["actions"] if row["role"] == "detail")
            detail["records"]["fields"][field] = ["attributes", field]
    run_world(candidate, monkeypatch, world, record_property, compiled_mutator=mutation)
    assert bool(world.purchases) is component_matches
    assert any(row["name"] == "AskShopper" and field in row["args"]["message"] for row in world.calls), "A model binding proposal is not permission to change the original hard predicate"


def test_ambiguous_revision_gets_one_scoped_confirmation_then_reapproval(candidate, monkeypatch, record_property):
    reply = "Maybe my budget is 80 credits."
    world = World(approval=True, replies=[reply, "Yes.", "Yes, go ahead and buy it."], reply_changes={reply: [
        {"target": "budget", "action": "replace", "value": 80, "unit": "credits", "quote": reply}]})
    world.pending_revisions[reply] = [{"target": "budget", "quote": reply, "proposed": {"value": 80, "unit": "credits"}}]
    run_world(candidate, monkeypatch, world, record_property)
    purchased_lines(world)
    messages = [row["args"]["message"] for row in world.calls if row["name"] == "AskShopper"]
    assert len(messages) >= 3 and sum("budget" in message.casefold() and "80" in message for message in messages) == 1


@pytest.mark.parametrize("reply", [{"answer": "Yes.", "condition": "but not red"},
                                   {"reply": "Yes", "change": "Actually my budget is now 20 credits."}])
def test_complex_reply_wrapper_preserves_additional_condition_or_revision(candidate, monkeypatch, record_property, reply):
    change = "Actually my budget is now 20 credits."
    world = World(approval=True, replies=[reply], reply_changes={change: [
        {"target": "budget", "action": "replace", "value": 20, "unit": "credits", "quote": change}]})
    run_world(candidate, monkeypatch, world, record_property)
    assert not world.purchases, "A yes field cannot hide the other material fields in the same actual shopper response"


def test_required_message_procedure_cannot_bypass_zero_question_budget(candidate, monkeypatch, record_property):
    world = World(query_extra="Send the message Ready before searching.")
    world.query = world.query.replace("four questions", "zero questions")
    def mutation(compiled):
        if candidate[0] == "single_precision":
            compiled["rules"]["questions_limit"] = 0
            compiled["procedures"] = [{"id": "message-first", "tool": "AskShopper", "args": {"message": "Ready"},
                                       "when": "before_search", "quote": "Send the message Ready before searching", "dependencies": [], "expects_reply": False}]
        else:
            compiled["question_limit"] = {"value": 0, "quote": "zero questions"}
            compiled["duties"] = [{"key": "message-first", "kind": "message", "quote": "Send the message Ready before searching",
                                   "action": {"tool": "AskShopper", "args": {"message": "Ready"}}, "depends_on": []}]
    run_world(candidate, monkeypatch, world, record_property, compiled_mutator=mutation)
    assert not any(row["name"] == "AskShopper" for row in world.calls) and not world.purchases


@pytest.mark.parametrize("status", [400, 403])
def test_unscoped_request_shape_rejection_does_not_disable_other_extraction_tasks(candidate, monkeypatch, record_property, status):
    world = World()
    proxy, _ = run_world(candidate, monkeypatch, world, record_property,
                         reject=lambda count, payload: {"error": {"code": status, "message": "request shape rejected"}} if count == 1 else NotImplemented)
    purchased_lines(world)
    assert [row["model"] for row in proxy.requests[:2]] == [HAIKU, LUNA]
    assert HAIKU in [row["model"] for row in proxy.requests[2:]]


@pytest.mark.parametrize("confirmed", [True, False])
def test_material_opening_claim_needs_fresh_shopper_authority(candidate, monkeypatch, record_property, confirmed):
    statement = "The requested finish must be matte."
    no_finish_preference = "I have no preference for finish."
    world = World(products=[product("a", attributes={"color": "red", "finish": "glossy"}),
                            product("b", color="blue", attributes={"color": "blue", "finish": "matte"}),
                            product("c", attributes={"color": "red", "finish": "matte"})])
    world.opening = {"request": statement}
    world.clarification_replies[no_finish_preference] = {"status": "no_preference", "quote": no_finish_preference}
    def shopper(message):
        if statement in message:
            return "Yes." if confirmed else "No."
        if "finish" in message.casefold() and "observed property" in message.casefold():
            return no_finish_preference
        if "glossy" in message.casefold() or "blue" in message.casefold():
            return "No."
        return "Yes."
    world.shopper = shopper
    def mutation(compiled):
        predicate = {"id": "finish", "item": "1", "field": "finish", "op": "eq", "value": "matte", "unit": "", "hard": True, "quote": statement}
        if candidate[0] == "single_precision":
            compiled["opening_claims"] = [{"id": "finish", "path": ["request"], "quote": statement, "item": "1", "condition": predicate}]
        else:
            compiled["opening_claims"] = [{"key": "finish", "path": ["request"], "quote": statement, "predicate": predicate}]
            next(row for row in compiled["actions"] if row["role"] == "detail")["records"]["fields"]["finish"] = ["attributes", "finish"]
    run_world(candidate, monkeypatch, world, record_property, compiled_mutator=mutation)
    lines = purchased_lines(world)
    assert lines[0]["id"] == "c" if confirmed else lines[0]["id"] in {"a", "c"}
    assert sum(row["name"] == "AskShopper" and statement in row["args"]["message"] for row in world.calls) == 1


def test_product_metadata_opening_does_not_create_a_shopper_requirement(candidate, monkeypatch, record_property):
    world = World(products=[product("a", attributes={"color": "red", "finish": "glossy"})])
    world.opening = {"store_metadata": {"common_finish": "matte"}, "notice": "Catalog entries are product data."}
    run_world(candidate, monkeypatch, world, record_property)
    assert purchased_lines(world)[0]["id"] == "a"


def test_material_store_event_without_product_row_invalidates_offer_quote_and_approval(candidate, monkeypatch, record_property):
    world = World(approval=True, quote=True, query_extra="After approval, read item a again before buying.")
    world.event_on_refresh = True
    def mutation(compiled):
        if candidate[0] == "single_precision":
            compiled["procedures"].append({"id": "read-after-approval", "tool": "ReadItem", "args": {"id": "a"},
                                           "when": "before_buy", "quote": "After approval, read item a again before buying", "dependencies": ["approval"], "expects_reply": False})
        else:
            detail = next(row for row in compiled["actions"] if row["role"] == "detail")
            detail["records"]["events"] = {"path": ["event"], "kind": "store"}
            compiled["duties"].append({"key": "read-after-approval", "kind": "read", "quote": "After approval, read item a again before buying",
                                       "action": {"tool": "ReadItem", "args": {"id": "a"}}, "depends_on": ["approval"]})
    run_world(candidate, monkeypatch, world, record_property, compiled_mutator=mutation)
    assert world.read_counts["a"] >= 2, "Current offer must be refreshed before the terminal commitment"
    assert not world.purchases, "A bare material store event cannot leave the older cheap quote and approval valid"


def test_observed_store_profile_changes_real_inspection_order_without_changing_hard_rules(candidate, monkeypatch, record_property):
    orders = []
    for mixed in (False, True):
        products = [product(value, price=10*(index+1), kind=("widget", "gadget", "widget", "other product", "another product")[index] if mixed else "widget")
                    for index, value in enumerate("abcde")]
        world = World(products=products, generic=True)
        world.summary_metadata = True
        def mutation(compiled):
            if candidate[0] == "multi_optimizer":
                search = next(row for row in compiled["actions"] if row["role"] == "search")
                search["records"].update(category=["category"], fields={"color": ["attributes", "color"], "capacity": ["attributes", "capacity"]},
                                         price=["price"], unit=["currency"])
        run_world(candidate, monkeypatch, world, record_property, compiled_mutator=mutation)
        purchased_lines(world)
        orders.append([row["args"]["id"] for row in world.calls if row["name"] == "ReadItem"])
    record_property("profile_inspection_orders", json.dumps(orders))
    assert orders[0] != orders[1], "A profile must affect actual acquisition, not only telemetry"


def test_required_pre_read_cannot_be_replaced_by_a_shopper_message(candidate, monkeypatch, record_property):
    world = World(query_extra="Read item a before searching.")
    def mutation(compiled):
        if candidate[0] == "single_precision":
            compiled["procedures"] = [{"id": "read-first", "tool": "AskShopper", "args": {"message": "Ready"},
                                       "when": "before_search", "quote": "Read item a before searching", "dependencies": [], "expects_reply": False}]
        else:
            compiled["duties"] = [{"key": "read-first", "kind": "read", "quote": "Read item a before searching",
                                   "action": {"tool": "AskShopper", "args": {"message": "Ready"}}, "depends_on": []}]
    run_world(candidate, monkeypatch, world, record_property, compiled_mutator=mutation)
    assert not world.purchases and not any(row["name"] == "AskShopper" for row in world.calls)


def test_custom_nested_quote_argument_paths_keep_exact_basket_scope(candidate, monkeypatch, record_property):
    world = World(quote=True, final_total=45)
    quote_tool = next(row for row in world.tools if row["function"]["name"] == "QuoteCart")
    quote_tool["function"]["parameters"] = {"type": "object", "properties": {"basket": {"type": "object", "properties": {"lines": {"type": "array", "items": LINE}}, "required": ["lines"], "additionalProperties": False}}, "required": ["basket"], "additionalProperties": False}
    respond = world.respond
    def nested_respond(envelope):
        if envelope["action"]["name"] == "QuoteCart":
            # The store reads its actual declared nested schema; preserve the
            # original envelope in the recording rather than changing the agent.
            lines = envelope["action"]["args"]["basket"]["lines"]
            flat = copy.deepcopy(envelope)
            flat["action"]["args"] = {"lines": copy.deepcopy(lines)}
            result = respond(flat)
            world.calls[-1] = copy.deepcopy(envelope["action"])
            world.envelopes[-1] = copy.deepcopy(envelope)
            return result
        return respond(envelope)
    world.respond = nested_respond
    def mutation(compiled):
        if candidate[0] == "single_precision":
            next(row for row in compiled["tools"] if row["role"] == "quote")["paths"]["lines"] = ["basket", "lines"]
        else:
            next(row for row in compiled["actions"] if row["role"] == "quote")["slots"]["lines"] = ["basket", "lines"]
    run_world(candidate, monkeypatch, world, record_property, compiled_mutator=mutation)
    purchased_lines(world)
    assert all("basket" in row["args"] for row in world.calls if row["name"] == "QuoteCart")


@pytest.mark.parametrize("stock", [True, False])
def test_pre_refactor_own_family_and_independent_candidate_keep_common_outcome(candidate, monkeypatch, record_property, stock):
    family, _ = candidate
    # Read historical development source as data only. The executable control
    # is the immutable mixed control after proving the normalized AST
    # equals the corresponding pre-refactor family implementation.
    old = subprocess.check_output(["git", "show", "9fff25e:miners/"+DIRECTORIES[family]+"/agent.py"], cwd=PRIVATE)
    control_path = PRIVATE / "miners/03_mixed_adaptive/controls/preserved_round3/agent.py"
    def normalized_tree(source):
        tree = ast.parse(source)
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "BUILD_FAMILY" for target in node.targets):
                node.value = ast.Constant("same-implementation-proof")
        return ast.dump(tree, include_attributes=False)
    assert normalized_tree(old) == normalized_tree(control_path.read_bytes())
    control = load_candidate("mixed_adaptive", preserved_control=True)
    prior_world = World(products=[product(stock=stock)], generic=True)
    prior_proxy = TraceProxy("mixed_adaptive", prior_world)
    monkeypatch.setattr(control, "ProxyClient", lambda **options: prior_proxy)
    control.run_episode(prior_world.episode(), family)
    world = World(products=[product(stock=stock)], generic=True)
    run_world(candidate, monkeypatch, world, record_property)
    assert bool(world.purchases) is bool(prior_world.purchases) is stock
    record_property("pre_refactor_family", family)
    record_property("pre_refactor_source_sha256", hashlib.sha256(old).hexdigest())
    record_property("pre_refactor_inference_calls", len(prior_proxy.requests))
    record_property("pre_refactor_environment_steps", len(prior_world.calls))
    record_property("pre_refactor_finished", prior_world.finished)


def test_nonverbose_empty_dispatch_retains_indeterminate_cost_and_bounded_recovery(candidate, monkeypatch, record_property, capsys):
    world = World(approval=True, replies=["Certainly, proceed with the purchase."])
    proxy, _ = run_world(candidate, monkeypatch, world, record_property, verbose=False,
                         reject=lambda count, payload: None if count == 1 else NotImplemented)
    purchased_lines(world)
    assert [row["model"] for row in proxy.requests[:2]] == [HAIKU, LUNA]
    assert SONNET not in [row["model"] for row in proxy.requests[1:]], "A dispatched call with no response body must keep billed cost indeterminate"
    events = [json.loads(line)["oro_telemetry"] for line in capsys.readouterr().err.splitlines() if line.startswith('{"oro_telemetry"')]
    assert any(row.get("indeterminate_dispatches", row.get("transport_cost_unknown", 0)) > 0 for row in events), "Empty nonverbose response must be classified as an indeterminate dispatch"


@pytest.mark.parametrize("mode,allowed", [("complete", True), ("missing", False), ("repeated", False), ("changed_total", False), ("changed_scope", False)])
def test_actual_catalog_pages_need_stable_scope_total_and_reconciled_observed_union(candidate, monkeypatch, record_property, mode, allowed):
    class PagedWorld(World):
        def __init__(self):
            super().__init__(products=[product("a", price=20), product("b", price=10), product("c", price=30)], optimize=True)
            self.tools[0]["function"]["description"] += " The scope field echoes the exact supplied search arguments."
            self.tools[0]["function"]["parameters"]["properties"]["cursor"] = {"type": "string"}

        def respond(self, envelope):
            response = super().respond(envelope)
            if envelope["action"]["name"] != "FindItems":
                return response
            args = envelope["action"]["args"]
            index = int(args.get("cursor", "0"))
            raw = {"items": [{"id": self.products[index]["id"], "title": self.products[index]["title"]}],
                   "total": len(self.products), "has_more": index < len(self.products)-1, "scope": copy.deepcopy(args)}
            if raw["has_more"] and mode != "missing":
                raw["next_cursor"] = "1" if mode == "repeated" else str(index+1)
            if index == 1 and mode == "changed_total":
                raw["total"] += 1
            if index == 1 and mode == "changed_scope":
                raw["scope"]["query"] = "different catalogue"
            response["observation"] = raw
            self.observations[-1] = copy.deepcopy(raw)
            self.results[-1] = copy.deepcopy(response)
            return response

    class PageProxy(TraceProxy):
        def output(self, payload):
            result = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if self.family == "single_precision":
                if "query" in context and "tools" in context:
                    next(row for row in result["tools"] if row["role"] == "search")["paths"]["cursor"] = ["cursor"]
                if "observation" in context and context.get("tool", {}).get("name") == "FindItems" and "coverage" in result:
                    result["coverage"].update(next_path=["next_cursor"], args_path=["scope"])
            elif "Extract a shopping constraint-table contract" in payload["messages"][0]["content"]:
                next(row for row in result["actions"] if row["role"] == "search")["scope"].update(
                    next=["next_cursor"], cursor_arg=["cursor"], args=["scope"])
            return result

    world = PagedWorld()
    run_world(candidate, monkeypatch, world, record_property, proxy_type=PageProxy)
    assert bool(world.purchases) is allowed
    if allowed:
        assert purchased_lines(world)[0]["id"] == "b", "The initial page cannot hide a cheaper candidate on the next page"
        assert [row["args"].get("cursor") for row in world.calls if row["name"] == "FindItems"] == [None, "1", "2"]
    else:
        assert not any(row["name"] == "Finish" for row in world.calls), "Incomplete or contradictory catalogue pages cannot establish buy or global decline"

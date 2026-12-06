"""Offline live-shaped harness for the submitted ORO agents (no network, no paid inference).

Observed (from public feedback traces): tool names/arg names/result shapes of
find_goods, detail_product, contact_customer, trolley_contents; the 30 goal texts;
max_steps 38 (stated in every goal).
INVENTED (not in evidence): every tool *description* and JSON parameter schema,
and the three unseen tools put_in_trolley / settle_up / walk_away (add-to-cart,
checkout, decline).  Two description variants are offered: "neutral" (no price unit
stated anywhere, mirroring the bare-number observations) and "unit" (descriptions
state "Prices are in US cents").
"""
from __future__ import annotations

import copy
import importlib.util
import json
import re
import sys
import types
from pathlib import Path

ROOT = Path("/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/forensics")
RAW = Path("/work/_tensor/oro/private/oro/notes/submissions/primary-v19-4520891/zero-score-analysis/raw")
CATALOG = json.loads((ROOT / "out/observed_catalog.json").read_text())
GOALS = {t["task_id"]: t["goal_text"] for t in json.loads((RAW / "free/problems.json").read_text())["response"]["qualifying_tasks"]}


def tools(variant="neutral"):
    unit = " Prices are in US cents." if variant == "unit" else ""
    def fn(name, desc, props, req):
        return {"type": "function", "function": {"name": name, "description": desc,
                "parameters": {"type": "object", "properties": props, "required": req, "additionalProperties": False}}}
    return [
        fn("find_goods", "Search the shop catalogue with free text. Returns a page of matching listings (id, name, brand, aisle, price, stock) and a token for the next page." + unit,
           {"free_search_for": {"type": "string", "description": "Free-text search phrase."},
            "token_token": {"type": "string", "description": "Page token from a previous result's 'further' field."}}, ["free_search_for"]),
        fn("detail_product", "Show the full details of one listing, including its facts, current price and stock." + unit,
           {"chosen_item_id": {"type": "string", "description": "Listing id."}}, ["chosen_item_id"]),
        fn("contact_customer", "Send a message to the shopper. Their reply is returned.",
           {"note_text": {"type": "string", "description": "Message text."}}, ["note_text"]),
        fn("trolley_contents", "Show the current trolley lines and grand total." + unit, {}, []),
        # ---- INVENTED below (never observed) ----
        fn("put_in_trolley", "Add a listing to the trolley.",
           {"chosen_item_id": {"type": "string"}, "how_many": {"type": "integer", "minimum": 1}}, ["chosen_item_id", "how_many"]),
        fn("settle_up", "Place the order for everything in the trolley. This ends the task.", {}, []),
        fn("walk_away", "End the task without ordering, telling the shopper why.",
           {"why_text": {"type": "string"}}, ["why_text"]),
    ]


class World:
    """Simulated world seeded with observed listings/details for one task."""
    def __init__(self, task_id, max_steps=38, replies=None):
        self.task_id = task_id
        cat = CATALOG.get(task_id, {"searches": {}, "details": {}})
        self.searches = {k: v for k, v in cat["searches"].items()}
        self.details = dict(cat["details"])
        self.listings = {}
        for obs in self.searches.values():
            for row in obs.get("listings_set", []):
                self.listings[row["id"]] = row
        for pid, d in self.details.items():
            self.listings.setdefault(pid, {k: d[k] for k in ("about_text", "aisle_name", "brand", "id", "name", "price", "stock_ok")})
        self.max_steps = max_steps
        self.steps = 0
        self.finished = False
        self.trolley = {}
        self.calls = []
        self.replies = list(replies or ["Pick whichever you like, I won't be fussed."])
        self.outcome = None

    def _search(self, args):
        q = str(args.get("free_search_for", ""))
        tok = args.get("token_token")
        key = json.dumps({k: v for k, v in args.items()}, sort_keys=True)
        if key in self.searches:
            return copy.deepcopy(self.searches[key])
        words = [w.rstrip("s") for w in re.findall(r"[a-z0-9]+", q.lower())]
        rows = [r for r in self.listings.values()
                if words and all(w in (r["name"] + " " + r["aisle_name"]).lower() for w in words)]
        rows.sort(key=lambda r: (r["price"], r["id"]))
        start = int(tok[6:]) if isinstance(tok, str) and tok.startswith("vuvepa") and tok[6:].isdigit() else 0
        page = rows[start:start + 4]
        further = "vuvepa%d" % (start + 4) if start + 4 < len(rows) else None
        return {"count_count": len(rows), "further": further, "listings_set": copy.deepcopy(page)}

    def call(self, envelope):
        if self.finished:
            raise RuntimeError("the episode has finished")
        action = envelope["action"]
        name, args = action["name"], action.get("args", {})
        self.steps += 1
        assert envelope["step"] == self.steps, (envelope["step"], self.steps)
        if name == "find_goods":
            obs = self._search(args)
        elif name == "detail_product":
            pid = args.get("chosen_item_id")
            if pid in self.details:
                obs = copy.deepcopy(self.details[pid])
            elif pid in self.listings:
                obs = {**copy.deepcopy(self.listings[pid]), "facts": {}}
            else:
                obs = {"error": "unknown_item"}
        elif name == "contact_customer":
            obs = {"value": self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]}
        elif name == "trolley_contents":
            lines = [{"chosen_item_id": k, "how_many": q, "price": self.listings[k]["price"]} for k, q in self.trolley.items()]
            obs = {"grand_total_cost": sum(l["price"] * l["how_many"] for l in lines), "lines_lines": lines}
        elif name == "put_in_trolley":
            pid = args.get("chosen_item_id")
            if pid not in self.listings:
                obs = {"error": "unknown_item"}
            else:
                self.trolley[pid] = self.trolley.get(pid, 0) + int(args.get("how_many", 1))
                obs = {"ok": True, "lines_lines": [{"chosen_item_id": k, "how_many": q} for k, q in self.trolley.items()]}
        elif name == "settle_up":
            self.finished, self.outcome = True, ("order", dict(self.trolley))
            obs = {"placed": True, "grand_total_cost": sum(self.listings[k]["price"] * q for k, q in self.trolley.items())}
        elif name == "walk_away":
            self.finished, self.outcome = True, ("decline", args.get("why_text"))
            obs = {"ended": True}
        else:
            obs = {"error": "unknown_tool"}
        if self.steps >= self.max_steps:
            self.finished = True
        self.calls.append({"step": self.steps, "name": name, "args": copy.deepcopy(args), "obs_keys": sorted(obs) if isinstance(obs, dict) else None})
        return {"observation": obs, "finished": self.finished, "step": self.steps, "replayed": False}


class Router:
    """Routes the agent's ProxyClient traffic: inference -> responder, environment -> world."""
    def __init__(self):
        self.world = None
        self.responder = None
        self.inference = []

    def handle(self, path, body):
        if path.endswith("/environment/call"):
            return self.world.call(body)
        if "chat/completions" in path:
            reply = self.responder(body)
            self.inference.append({"model": body.get("model"), "chars_in": len(json.dumps(body.get("messages", []))),
                                   "system_head": (body.get("messages") or [{}])[0].get("content", "")[:60] if isinstance((body.get("messages") or [{}])[0].get("content", ""), str) else "",
                                   "tools": bool(body.get("tools")), "reply": reply})
            return reply
        raise AssertionError("unexpected proxy path " + path)


ROUTER = Router()


class FakeProxyClient:
    def __init__(self, *a, timeout=40, max_retries=1, **k):
        self.timeout = timeout
        self.headers = {}

    def post(self, path, json_data=None, **k):
        return ROUTER.handle(path, json_data)

    def post_verbose(self, path, json_data=None, **k):
        data = ROUTER.handle(path, json_data)
        return types.SimpleNamespace(data=data, error=None, status=200)


def install_fake_proxy():
    mod = types.ModuleType("src.agent.proxy_client")
    mod.ProxyClient = FakeProxyClient
    sys.modules["src"] = types.ModuleType("src")
    sys.modules["src.agent"] = types.ModuleType("src.agent")
    sys.modules["src.agent.proxy_client"] = mod


def load_agent(path, name):
    install_fake_proxy()
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def completion(content, model, *, cost=0.0, prompt_tokens=1000, completion_tokens=200, tool_calls=None):
    msg = {"role": "assistant", "content": content}
    if tool_calls:
        msg["tool_calls"] = tool_calls
    return {"id": "x", "model": model, "choices": [{"index": 0, "finish_reason": "stop", "message": msg}],
            "usage": {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens, "cost": cost,
                      "completion_tokens_details": {"reasoning_tokens": 0}}}


def problem(task_id, variant="neutral", max_steps=38):
    return {"environment": {"binding": {"session_id": "s-" + task_id},
                            "policy_view": {"query": GOALS[task_id], "opening": None, "tools": tools(variant),
                                            "max_steps": max_steps, "finished": False}}}

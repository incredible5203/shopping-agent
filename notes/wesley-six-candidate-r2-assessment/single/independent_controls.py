"""Independent, offline controls for the disputed single-family review claims.

Current source and generated entrypoints are exercised independently. The
published helper is reused only for its fake model and environment transport.
No source, original probe or historical evidence is changed.
"""
from __future__ import annotations

import copy
import importlib.util
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
PROBES = ROOT / "notes/review-evidence/wesley-probes/round7-5447b8e/single"
sys.path.insert(0, str(PROBES))
import base7 as b


def load(role, target):
    filename = "agent.py" if role == "S0" else "alternate.py"
    path = ROOT / "implementations/single_precision" / filename
    if target == "artifact":
        path = ROOT / "miners/01_single_precision" / ("agent.py" if role == "S0" else "agent_v1.py")
    name = "independent_single_" + target + role
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def exercise(module, world, contract, *, model_wrap=None, **hooks):
    model = b.H.Model(world, contract, **hooks)
    if model_wrap:
        model_wrap(model)
    module.ProxyClient = lambda **kwargs: model
    events = []
    module.run_episode(world.episode(), telemetry=events)
    inference = [e for e in events if e.get("event") == "inference"]
    return {"outcome": world.outcome, "steps": len(world.calls),
            "messages": world.messages, "calls": world.calls,
            "model_calls": len(model.requests),
            "routes": [{k: e.get(k) for k in ("task", "model", "outcome", "status")} for e in inference],
            "blocked": [e for e in events if e.get("event") == "blocked"],
            "episode": next((e for e in reversed(events) if e.get("event") == "episode"), {})}


def ordinary():
    q = "Buy one red widget under 100 credits. Ask me for approval before you buy."
    w = b.World([b.product("w1", "Red widget", 40)], q)
    return w, b.contract(w, approval="Ask me for approval before you buy")


def main():
    results = []
    for target in ("artifact", "source"):
        for role in ("S0", "S1"):
            module = load(role, target)
            def save(case, world, contract, **kwargs):
                result = exercise(module, world, contract, **kwargs)
                results.append({"target": target, "role": role, "case": case, **result})
                return result

            # The published q06 changes the actual request case while retaining
            # lowercase verbatim quotes. Correct source quotes isolate search.
            q = "Red widget, please. Ask me for approval before you buy."
            for corrected in (False, True):
                w = b.World([b.product("w1", "Red widget", 40)], q)
                c = b.contract(w, budget=None, approval="Ask me for approval before you buy")
                if corrected:
                    c["items"][0]["quote"] = "Red widget"
                    c["items"][0]["constraints"][0]["quote"] = "Red"
                save("capitalized_source_" + ("correct_quotes" if corrected else "invalid_lowercase_quotes"), w, c)

            # r09's generic World handler requires args.quantity even though
            # that scenario's actual tool schema deliberately has no such slot.
            class OneUnitWorld(b.World):
                def handle(self, name, args):
                    if name == "order":
                        self.finished = True
                        return {"status": "ordered", "id": args["id"], "quantity": 1}
                    return super().handle(name, args)
            tools = b.plain_tools()
            tools[3] = b.tool("order", "Buy 1 of the item for the shopper. Ends the episode.", {"id": {"type": "string"}}, ["id"])
            w = OneUnitWorld([b.product("w1", "Red widget", 40)], "Buy one red widget under 100 credits.", tools=tools)
            c = b.contract(w)
            next(d for d in c["tools"] if d["role"] == "buy")["paths"] = {"id": ["id"]}
            save("one_unit_quantityless_contract_correct", w, c)

            # A real reported physical change makes the refusal recovery path
            # materially different from q09's permanently contradictory reads.
            class StockRefusalWorld(b.World):
                def handle(self, name, args):
                    if name == "order" and args["id"] == "w1":
                        self.products[0]["stock"] = 0
                        return {"error": "Item is out of stock"}
                    return super().handle(name, args)
            tools = b.plain_tools()
            declaration = "An error field in the result means no order was placed."
            tools[3]["function"]["description"] += " " + declaration
            w = StockRefusalWorld([b.product("w1", "Red widget", 40), b.product("w2", "Red widget mini", 45)],
                                 "Buy one red widget under 100 credits. Ask me for approval before you buy.", tools=tools)
            c = b.contract(w, approval="Ask me for approval before you buy")
            next(d for d in c["tools"] if d["role"] == "buy")["result_contract"] = {"quote": declaration, "refusal_path": ["error"]}
            save("declared_refusal_physical_stockout", w, c)

            # One malformed compilation followed by actual typed repair is a
            # different contract from a model returning null forever.
            for field in ("opening_claims", "conversions", "clarifications", "money_unit"):
                w, c = ordinary()
                def wrap(model, field=field):
                    original = model.answer
                    count = 0
                    def answer(payload):
                        nonlocal count
                        result = original(payload)
                        if payload["messages"][0]["content"].startswith("single.request"):
                            count += 1
                            if count == 1:
                                result = copy.deepcopy(result)
                                (result["rules"] if field == "money_unit" else result)[field] = None
                        return result
                    model.answer = answer
                save("compile_one_shot_null_" + field, w, c, model_wrap=wrap)

            # Remove only the independently proved neutral-reply confounder.
            for status in (400, 429, 503, "fenced"):
                for cost in ((None, 0) if status == 429 else (None,)):
                    w, c = ordinary()
                    # This accepted neutral form still invokes reply inference,
                    # unlike bare Yes, so specialist billing gates are visible.
                    w.shopper = lambda message, world: "Sure, go ahead."
                    def wrap(model, status=status, cost=cost):
                        def failure(count, payload):
                            if count != 1:
                                return None
                            if status == "fenced":
                                return {"model": payload["model"], "choices": [{"finish_reason": "stop", "message": {"content": "```json\n{}\n```"}}], "usage": {"cost": 0.0001}}
                            if cost == 0:
                                return {"error": {"code": status}, "usage": {"cost": 0}}
                            return SimpleNamespace(data=None, error={"kind": "upstream", "status": status, "body": "x"})
                        model.fail = failure
                    save("routing_" + str(status) + "_cost_" + str(cost), w, c, model_wrap=wrap)

            # The review's 'only cues' proposal would lose these standalone
            # material statements; this is already a current unsafe path.
            for first in ("Sure, go ahead. It must arrive by Friday.",
                          "Absolutely, go ahead. It must arrive by Friday.",
                          "Yes, please.", "No, thanks."):
                q = "Buy one red widget under 100 credits. Ask me for approval before you buy."
                w = b.World([b.product("w1", "Red widget", 40), b.product("w2", "Red widget mini", 45)], q,
                            shopper=lambda m, w, first=first: first if len(w.messages) == 1 else "Yes.")
                def reply(ctx):
                    text = ctx["reply"]
                    return {"answers": [{"id": ctx["question"]["id"], "answer": not text.startswith("No"), "quote": text}],
                            "changes": [], "conditions": [], "no_preference": False, "conditions_accounted": True}
                save("actual_reply_" + first, w, b.contract(w, approval="Ask me for approval before you buy"), reply_hook=reply)

    path = Path(__file__).resolve().with_name("independent-controls.json")
    path.write_text(json.dumps(results, indent=2, default=str) + "\n")
    for r in results:
        print(r["target"], r["role"], r["case"], r["outcome"], "steps", r["steps"], "messages", len(r["messages"]))


if __name__ == "__main__":
    main()

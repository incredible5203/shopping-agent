#!/usr/bin/env python3
"""Offline cart-recovery assessment; never imports archived winner code.

Run with PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1.
The existing typed extraction fixtures supply interpreted facts. These traces
assess runtime control flow, not real model accuracy or production frequency.
"""
from __future__ import annotations

import contextlib
import copy
import hashlib
import io
import json
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests"))
import test_independent_family_contracts as fixtures

REVIEWED_ARTIFACTS = {
    "single_precision": "d4c6b2e66f922a80a68a66a89c6039067e6c19d868ad89083d1c203ed528e4be",
    "multi_optimizer": "787bf830b87d9d5567b54cfbe87a00073b32c0a3a75e71ff6f3f44299210dcdf",
}


class CartWorld(fixtures.World):
    def __init__(self, mode):
        quantity = 2 if mode == "cart_quantity_shortage" else 1
        rows = [fixtures.product("a", price=30, stock=quantity), fixtures.product("b", price=40, stock=5)]
        if mode == "no_alternative":
            rows = rows[:1]
        super().__init__(rows, quantity=quantity, approval=True, quote=True,
                         replies=["Yes."] * 4,
                         query_extra="Add the selected products to the cart and inspect the resulting cart before buying.")
        self.mode = mode
        self.triggered = False
        self.stockout_steps = []
        self.failed_orders = []
        self.successful_orders = []
        self.tools.extend([
            fixtures.tool("AddToCart", "Add one product's exact SKU and quantity to the cart.",
                          {"id": {"type": "string"}, "sku": {"type": "string"}, "quantity": {"type": "integer", "minimum": 1}}, ["id", "quantity"]),
            fixtures.tool("RemoveFromCart", "Remove the exact product and SKU from the cart.",
                          {"id": {"type": "string"}, "sku": {"type": "string"}}, ["id"]),
            fixtures.tool("ReadCart", "Read the current cart lines and final payable total including every mandatory charge. Final quotes remain valid through valid_through_step, the reported local environment step deadline."),
        ])

    def record_custom(self, envelope, observation):
        assert envelope["step"] == len(self.calls) + 1
        assert envelope["opaque_episode"] == "offline-independent"
        self.envelopes.append(copy.deepcopy(envelope))
        self.calls.append(copy.deepcopy(envelope["action"]))
        self.observations.append(copy.deepcopy(observation))
        result = {"observation": copy.deepcopy(observation), "finished": False}
        self.results.append(copy.deepcopy(result))
        return result

    def change_stock(self):
        old = self.products[0]["in_stock"]
        self.products[0]["in_stock"] = 1 if self.mode == "cart_quantity_shortage" else False
        self.triggered = True
        self.stockout_steps.append(len(self.calls))
        return {"kind": "stockout", "id": "a", "in_stock_before": old,
                "in_stock_after": self.products[0]["in_stock"]}

    def respond(self, envelope):
        if envelope["step"] <= len(self.envelopes):
            assert envelope == self.envelopes[envelope["step"] - 1]
            return copy.deepcopy(self.results[envelope["step"] - 1])
        action = envelope["action"]
        name, args = action["name"], action["args"]
        if name == "RemoveFromCart":
            self.cart_lines = [row for row in self.cart_lines if (row["id"], row.get("sku", "")) != (args["id"], args.get("sku", ""))]
            return self.record_custom(envelope, {"lines": copy.deepcopy(self.cart_lines), "changed": True})
        if name == "Finish" and args.get("mode") == "buy":
            lines = args.get("lines", [{"id": args.get("id"), "quantity": args.get("quantity", 1), "sku": args.get("sku", "")}])
            if self.mode == "purchase_rejection" and not self.triggered:
                self.change_stock()
            unavailable = []
            for line in lines:
                row = next(value for value in self.products if value["id"] == line["id"])
                stock = row["in_stock"]
                if stock is False or type(stock) is int and stock < line["quantity"]:
                    unavailable.append(line["id"])
            if unavailable:
                self.failed_orders.append({"step": envelope["step"], "ids": unavailable})
                return self.record_custom(envelope, {"error": {"code": "stockout", "ids": unavailable}, "recoverable": True})
            self.successful_orders.append(copy.deepcopy(lines))
        result = super().respond(envelope)
        if name == "AddToCart" and args["id"] == "a" and not self.triggered and self.mode in {"cart_stockout", "cart_quantity_shortage", "no_alternative"}:
            result["observation"]["market_event"] = self.change_stock()
            result["observation"]["lines"][0]["in_stock"] = self.products[0]["in_stock"]
            self.observations[-1] = copy.deepcopy(result["observation"])
            self.results[-1] = copy.deepcopy(result)
        if name == "AskShopper" and not self.triggered and self.mode == "after_approval" and "buy" in args["message"].casefold():
            self.change_stock()
        return result


def cart_contract(family, world, contract):
    if family == "single_precision":
        contract["tools"].extend([
            {"name": "AddToCart", "role": "cart_add", "args": {}, "paths": {"id": ["id"], "sku": ["sku"], "quantity": ["quantity"]}},
            {"name": "RemoveFromCart", "role": "cart_remove", "args": {}, "paths": {"id": ["id"], "sku": ["sku"]}},
            {"name": "ReadCart", "role": "cart_view", "args": {}, "paths": {}},
        ])
    else:
        contract["requires_cart"] = True
        contract["actions"].extend([
            {"tool": "AddToCart", "role": "cart_add", "args": {}, "item": "1", "slots": {"id": ["id"], "sku": ["sku"], "quantity": ["quantity"]}, "records": {"events": {"path": ["market_event"], "kind": "store"}}},
            {"tool": "RemoveFromCart", "role": "cart_remove", "args": {}, "item": "1", "slots": {"id": ["id"], "sku": ["sku"]}},
            {"tool": "ReadCart", "role": "cart_view", "args": {}, "cart": {"rows": ["lines"]},
             "payable": {"description_quote": world.tools[-1]["function"]["description"], "lines": ["lines"], "id": ["id"], "sku": ["sku"], "quantity": ["quantity"], "total": ["total"], "unit": ["currency"], "complete": ["complete"], "valid_through": ["valid_through_step"], "charges": ["mandatory_charges"]}},
        ])


class StockProxy(fixtures.TraceProxy):
    def output(self, payload):
        value = super().output(payload)
        context = json.loads(payload["messages"][-1]["content"])
        if self.family == "single_precision" and "observation" in context and "tool" in context:
            observation = self.world.observations[-1]
            if isinstance(observation, dict) and "market_event" in observation:
                value["events"] = [{"kind": "store", "path": ["market_event"]}]
        return value


def run_one(family, mode):
    world = CartWorld(mode)
    module = fixtures.load_candidate(family)
    proxy = StockProxy(family, world, compiled_mutator=lambda value: cart_contract(family, world, value))
    telemetry = io.StringIO()
    with pytest.MonkeyPatch.context() as patch:
        for key in ("INFERENCE_PROVIDER", "SANDBOX_MODEL", "ORO_MINER_MODEL_PIN"):
            patch.delenv(key, raising=False)
        patch.setattr(module, "ProxyClient", lambda **kwargs: proxy)
        with contextlib.redirect_stderr(telemetry):
            result = module.agent_main(world.episode())
    assert len(proxy.requests) <= 80 and len(world.calls) <= 28
    observed = {"family": family, "scenario": mode, "finished": world.finished,
                "stock_event_triggered": world.triggered, "stockout_steps": world.stockout_steps,
                "successful_orders": world.successful_orders, "failed_orders": world.failed_orders,
                "final_cart": world.cart_lines, "environment_steps": len(world.calls),
                "inference_calls": len(proxy.requests), "actions": world.calls,
                "dialogue_length": len(result), "telemetry": [json.loads(line).get("oro_telemetry") for line in telemetry.getvalue().splitlines() if line.startswith('{"oro_telemetry"')]}
    if mode == "baseline":
        assert world.finished and world.successful_orders, "Positive cart control must work before interpreting stockout results"
    return observed


def main():
    for family, expected in REVIEWED_ARTIFACTS.items():
        path = ROOT / "miners" / fixtures.DIRECTORIES[family] / "agent.py"
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError("Historical review probe requires the reviewed artifact; save later-version evidence separately")
    scenarios = ["baseline", "cart_stockout", "cart_quantity_shortage", "after_approval", "purchase_rejection", "no_alternative"]
    results = [run_one(family, scenario) for family in fixtures.FAMILIES for scenario in scenarios]
    sources = [ROOT / "tests/test_independent_family_contracts.py", Path(__file__)]
    sources += [ROOT / "miners" / fixtures.DIRECTORIES[family] / "agent.py" for family in fixtures.FAMILIES]
    output = {"scope": "Offline synthetic actual-entrypoint assessment. Controls assert the fixture can finish. Results document current behavior rather than asserting every recovery passes. No network, paid inference, real performance measurement or archived winner execution.",
              "source_sha256": {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in sources},
              "results": results}
    target = Path(__file__).with_name("stockout-results.json")
    target.write_text(json.dumps(output, indent=2) + "\n")
    for row in results:
        print(json.dumps({key: value for key, value in row.items() if key not in {"actions", "telemetry", "final_cart"}}))


if __name__ == "__main__":
    main()

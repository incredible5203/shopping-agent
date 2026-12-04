"""Public TF6 request/tools in a small declared-complete offline catalog.

This is a new store with the recorded request, schemas and boundary prices;
it is not a replay of every action or product in the historical episode.
Only test fixtures contain these product identities and scripted semantics.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC_EPISODE = ROOT / "../../public/oro/trajectory-viewer/tests/fixtures/oro-episodes/TF6-recovery-200000.json"
POLICY = json.loads(PUBLIC_EPISODE.read_text())["episode"]["bootstrap"]["policy_view"]
QUERY = POLICY["query"]


class RecordedTF6World:
    def __init__(self, mode="normal"):
        assert mode in {"normal", "stockout", "different_model"}
        self.mode = mode
        self.query = QUERY
        self.tools = copy.deepcopy(POLICY["tools"])
        self.max_steps = POLICY["max_steps"]
        self.products = [
            {"product_id": "h1", "title": "BL22B headphones red", "brand": "Disney",
             "facts": {"model": "BL22B", "condition": "new"},
             "variants": [{"sku": "h1-r", "price": 459, "currency": "PHP", "in_stock": mode != "different_model", "options": "red"}]},
            {"product_id": "h2", "title": "BL22B headphones beige", "brand": "Disney",
             "facts": {"model": "BL22B", "condition": "new"},
             "variants": [{"sku": "h2-b", "price": 459, "currency": "PHP", "in_stock": mode != "different_model", "options": "beige"}]},
            {"product_id": "h3", "title": "QX9 headphones red", "brand": "Other",
             "facts": {"model": "QX9", "condition": "new"},
             "variants": [{"sku": "h3-r", "price": 399, "currency": "PHP", "in_stock": True, "options": "red"}]},
        ]
        self.cart, self.calls, self.observations, self.messages = [], [], [], []
        self.orders, self.events, self.replies = [], [], []
        self.finished = False
        self.shopper = lambda text, world: "No preference." if "preference" in text.casefold() else "Yes."

    def episode(self):
        policy = copy.deepcopy(POLICY)
        policy.update(query=self.query, tools=copy.deepcopy(self.tools), finished=False)
        return {"environment": {"binding": {"session_id": "tf6-offline"}, "policy_view": policy}}

    @property
    def outcome(self):
        return "BUY " + self.orders[-1]["sku"] if self.orders else "UNFINISHED"

    @property
    def purchases(self):
        return self.orders

    @property
    def order(self):
        return self.orders[-1] if self.orders else None

    def variant(self, product_id, sku):
        product = next((p for p in self.products if p["product_id"] == product_id), None)
        variant = next((v for v in (product or {}).get("variants", []) if v["sku"] == sku), None)
        return product, variant

    def cart_observation(self):
        return {"cart": [{"product_id": line["product_id"], "sku": line["sku"],
                          "currency": "PHP", "price_at_add": line["price_at_add"]}
                         for line in self.cart]}

    def handle(self, name, args):
        """Tool business effects; respond() owns envelope/call logging."""
        if name in {"search", "filter"}:
            # The response, not an assumed top-k search, declares this catalog complete.
            rows = [{"product_id": p["product_id"], "title": p["title"], "brand": p["brand"], **v}
                    for p in self.products for v in p["variants"]]
            return {"action": name, "results": copy.deepcopy(rows), "returned": len(rows),
                    "total": len(rows), "complete": True}
        if name == "view":
            row = next((p for p in self.products if p["product_id"] == args["product_id"]), None)
            return copy.deepcopy(row) if row else {"error": "unknown product"}
        if name == "compare":
            return {"results": [copy.deepcopy(p) for p in self.products if p["product_id"] in args["product_ids"]]}
        if name == "inspect_stock":
            p, v = self.variant(args["product_id"], args["sku"])
            return {"product_id": p["product_id"], **copy.deepcopy(v)} if v else {"error": "unknown variant"}
        if name == "inspect_cart":
            return self.cart_observation()
        if name == "add_to_cart":
            p, v = self.variant(args["product_id"], args["sku"])
            assert p and v
            event = None
            if self.mode == "stockout" and v["sku"] == "h1-r" and v["in_stock"]:
                v["in_stock"] = False
                event = {"kind": "stockout", "contract_version": "oro_event_v3",
                         "target": {"product_id": p["product_id"], "sku": v["sku"]},
                         "in_stock_before": True, "in_stock_after": False,
                         "old_price": 459, "new_price": None, "currency": "PHP"}
                self.events.append(copy.deepcopy(event))
            self.cart.append({"product_id": p["product_id"], "sku": v["sku"], "price_at_add": v["price"]})
            result = {"added": {"product_id": p["product_id"], **copy.deepcopy(v)},
                      "cart": [{**line, "currency": "PHP", "current_price": self.variant(line["product_id"], line["sku"])[1]["price"],
                                "in_stock": self.variant(line["product_id"], line["sku"])[1]["in_stock"]}
                               for line in self.cart]}
            if event:
                result["market_event"] = event
            return result
        if name == "remove_from_cart":
            self.cart = [line for line in self.cart if (line["product_id"], line["sku"]) != (args["product_id"], args["sku"])]
            return self.cart_observation()
        if name == "message":
            self.messages.append(args["content"])
            reply = self.shopper(args["content"], self)
            self.replies.append(reply)
            return {"reply": reply}
        if name == "place_test_order":
            p, v = self.variant(args.get("product_id"), args.get("sku"))
            assert p and v and v["in_stock"], "an unavailable variant must not be ordered"
            assert any(line["sku"] == v["sku"] for line in self.cart), "purchase requires actual cart insertion"
            assert len(self.cart) == 1, "stale or unrelated cart lines must be removed"
            order = {"product_id": p["product_id"], "sku": v["sku"], "price": v["price"], "currency": v["currency"]}
            self.orders.append(order)
            self.finished = True
            return {"status": "placed", "order": {"currency": "PHP", "price_at_order": v["price"], "target": copy.deepcopy(args)}}
        raise AssertionError("unsupported fixture tool: " + name)

    def respond(self, envelope):
        assert envelope["step"] == len(self.calls) + 1
        self.calls.append(copy.deepcopy(envelope["action"]))
        observation = self.handle(envelope["action"]["name"], envelope["action"]["args"])
        self.observations.append(copy.deepcopy(observation))
        return {"observation": observation, "finished": self.finished, "step": len(self.calls)}


def assert_recorded_tf6_result(world):
    expected = {"normal": "h1-r", "stockout": "h2-b", "different_model": "h3-r"}[world.mode]
    assert world.query == QUERY and "at or below 459 PHP" in world.query
    assert world.finished and len(world.orders) == 1, (world.calls, world.observations)
    assert world.orders[0]["sku"] == expected, world.orders
    assert world.orders[0]["price"] <= 459 and world.orders[0]["currency"] == "PHP"
    assert len(world.calls) <= POLICY["max_steps"]
    if world.mode == "stockout":
        assert world.events and any(c["name"] == "remove_from_cart" and c["args"].get("sku") == "h1-r" for c in world.calls)

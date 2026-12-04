"""Actual-entrypoint stockout recovery under shared ordinary cart contracts."""
import importlib.util
import sys
from pathlib import Path

import pytest

from round4_cart_world import CartWorld, StockProxy, cart_contract


ROOT = Path(__file__).resolve().parents[1]
FAMILIES = ("single_precision", "multi_optimizer")


def execute(family, world, monkeypatch, mutate=None):
    for key in ("INFERENCE_PROVIDER", "SANDBOX_MODEL", "ORO_MINER_MODEL_PIN"):
        monkeypatch.delenv(key, raising=False)
    source = ROOT / "implementations" / family / "agent.py"
    spec = importlib.util.spec_from_file_location("cart_recovery_" + family, source)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    def compiled(contract):
        cart_contract(family, world, contract)
        if mutate:
            mutate(contract)
    proxy = StockProxy(family, world, compiled_mutator=compiled)
    monkeypatch.setattr(module, "ProxyClient", lambda **options: proxy)
    module.run_episode(world.episode(), telemetry=[])
    assert len(world.calls) <= 28
    assert len(proxy.requests) <= 80
    assert world.reply_count <= 4
    return proxy


@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("mode", ["baseline", "cart_stockout", "cart_quantity_shortage", "after_approval", "purchase_rejection", "no_alternative"])
def test_complete_cart_recovery_matrix(family, mode, monkeypatch):
    world = CartWorld(mode)
    execute(family, world, monkeypatch)
    assert world.finished
    if mode == "no_alternative":
        assert not world.successful_orders
        assert world.calls[-1]["name"] == "Finish"
        assert world.calls[-1]["args"]["mode"] == "decline"
        return
    selected = "a" if mode == "baseline" else "b"
    assert world.successful_orders == [[{"id": selected, "sku": "", "quantity": world.quantity}]]
    assert world.cart_lines == world.successful_orders[0]
    if mode in {"cart_stockout", "cart_quantity_shortage", "after_approval", "purchase_rejection"}:
        assert any(row["name"] == "RemoveFromCart" and row["args"]["id"] == "a" for row in world.calls)
        approvals = [step for step, row in enumerate(world.calls, 1) if row["name"] == "AskShopper"]
        quotes = [step for step, row in enumerate(world.calls, 1) if row["name"] in {"ReadCart", "QuoteCart"}]
        assert approvals and quotes and approvals[-1] > world.stockout_steps[-1]
        assert any(world.stockout_steps[-1] < step < approvals[-1] for step in quotes)
    if mode == "after_approval":
        assert world.failed_orders == [], "A delivered approval-time stock change must be refreshed before order"
    if mode == "purchase_rejection":
        assert len(world.failed_orders) == 1, "A definitive stockout must recover rather than repeat the same failed order"


@pytest.mark.parametrize("family", FAMILIES)
def test_stockout_alternative_over_budget_is_not_purchased(family, monkeypatch):
    world = CartWorld("cart_stockout")
    world.products[1]["price"] = 200
    execute(family, world, monkeypatch)
    assert not world.successful_orders
    assert not any(row["name"] == "Finish" and row["args"].get("mode") == "buy" for row in world.calls)


@pytest.mark.parametrize("family", FAMILIES)
def test_missing_cart_removal_never_leaves_a_stale_line_in_purchase(family, monkeypatch):
    world = CartWorld("cart_stockout")
    world.tools = [row for row in world.tools if row["function"]["name"] != "RemoveFromCart"]
    def mutate(contract):
        rows = contract["tools"] if family == "single_precision" else contract["actions"]
        rows[:] = [row for row in rows if row.get("name", row.get("tool")) != "RemoveFromCart"]
    execute(family, world, monkeypatch, mutate)
    assert not world.successful_orders


@pytest.mark.parametrize("family", FAMILIES)
def test_zero_questions_cannot_waive_required_purchase_approval(family, monkeypatch):
    world = CartWorld("baseline")
    world.query = world.query.replace("four questions", "zero questions")
    def mutate(contract):
        if family == "single_precision":
            contract["rules"]["questions_limit"] = 0
        else:
            contract["question_limit"] = {"value": 0, "quote": "zero questions"}
    execute(family, world, monkeypatch, mutate)
    assert not world.successful_orders and world.reply_count == 0

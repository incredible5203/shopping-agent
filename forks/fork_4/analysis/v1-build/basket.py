"""Prospective cart checks. Run offline with python3 -IB basket.py PATH_TO_AGENT."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
from offline import load, check

SKU, ALT, EXTRA = check.SKU, check.SKU + "7", "PL-7103"
SET, READ = "set_quantity", "get_bag"


class Store:
    def __init__(self):
        self.queue = []
        self.actions = []

    def respond(self, path, body):
        assert path == "/environment/call" and self.queue, body
        name, args, obs = self.queue.pop(0)
        assert body["action"] == dict(name=name, args=args), body
        self.actions.append(body["action"])
        return SimpleNamespace(error=None, data=dict(step=body["step"], finished=False, observation=obs))


def seeded(agent, wanted=1, approval=False):
    shop = Store()
    q = check.setup(agent, shop, 9, wanted, approval)
    q.roles["cart_view"] = READ
    q.schemas[READ] = check.tool(READ)["function"]["parameters"]
    q.rows[ALT] = dict(q.rows[SKU], sku=ALT, price=8)
    q.rows[EXTRA] = dict(sku=EXTRA, title="Plate", category="plates", stock=2, price=5)
    q.seen_order.extend([ALT, EXTRA])
    # Isolated stage B has no Runtime changes. The integrated candidate must own this hook.
    if "basket_effect" not in agent.Runtime.act.__code__.co_names:
        call = q.env.call

        def instrument(name, args):
            reply = call(name, args)
            q.basket_effect(name, args, reply)
            return reply

        q.env.call = instrument
    return q, shop


def run(agent):
    results = {}

    def expect(case, q, ready, lines):
        assert q.cart_lines == lines, (case, q.cart_lines)
        assert q.basket_ok() is ready, (case, q.cart_lines, q.basket_key(), q.trace)
        assert isinstance(q.basket_key(), str)
        results[case] = dict(valid=ready, lines=dict(q.cart_lines), total=q.cart_total())

    def effect(q, obs, args=None, tool=None):
        q.env.step += 1
        q.basket_effect(tool or (READ if args is None else SET), args or {},
                        dict(step=q.step, observation=obs) if obs is not None else None)

    def cart(*lines, **extra):
        return dict(cart=[dict(sku=i, qty=n) for i, n in lines], **extra)

    one = {SKU: 1}
    q, shop = seeded(agent)
    expect("exact", q, True, one)
    before, stamp = q.basket_key(), q.cart_at
    effect(q, cart((SKU, 1)), dict(sku=SKU, qty=1))
    assert q.basket_key() == before and q.cart_at == stamp
    expect("idempotent", q, True, one)
    effect(q, cart((SKU, 2)), dict(sku=SKU, qty=1))
    assert q.basket_key() != before
    expect("receipt_overrides_args", q, False, {SKU: 2})
    effect(q, cart((ALT, 1)))
    assert q.cart_ids() == [ALT]
    expect("exact_id_no_substring", q, True, {ALT: 1})
    effect(q, cart((SKU, 1), (EXTRA, 1)))
    expect("extra", q, False, {**one, EXTRA: 1})
    effect(q, cart((EXTRA, 1)))
    expect("wrong_item", q, False, {EXTRA: 1})
    effect(q, cart())
    expect("empty", q, False, {})

    q, shop = seeded(agent, 2)
    expect("under", q, False, one)
    effect(q, cart((SKU, 1), (SKU, 1)))
    expect("duplicate_lines_aggregate", q, True, {SKU: 2})
    effect(q, cart((SKU, 1), (ALT, 1)))
    expect("split", q, True, {**one, ALT: 1})
    q.items = [agent.Item("mug", "mugs", 1, []), agent.Item("second mug", "mugs", 1, [])]
    effect(q, cart((SKU, 1)))
    expect("no_double_allocation", q, False, one)
    effect(q, cart((SKU, 2)))
    expect("shared_sku", q, True, {SKU: 2})
    q.items[1] = agent.Item("plate", "plates", 1, [])
    expect("unfilled_second_goal", q, False, {SKU: 2})
    effect(q, cart((SKU, 1), (EXTRA, 1)))
    expect("two_goals", q, True, {**one, EXTRA: 1})

    q, shop = seeded(agent, 2)
    q.request = "Buy 2 to 3 mugs."
    q.rows[SKU]["stock"] = 4
    for units in (1, 2, 3, 4):
        effect(q, cart((SKU, units)))
        expect(f"range_{units}", q, 2 <= units <= 3, {SKU: units})
    q.request = "Buy exactly 2 mugs."
    q.rows[SKU]["stock"] = 1
    effect(q, cart((SKU, 2)))
    expect("insufficient_stock", q, False, {SKU: 2})

    q, shop = seeded(agent)
    q.budget = 10
    q.brief["budget_unit"] = "EUR"
    effect(q, cart((SKU, 1), shipping=2, currency="EUR", total=11))
    assert q.cart_total() == 11
    expect("shipping_exceeds_budget", q, False, one)
    effect(q, cart((SKU, 1), shipping=1, currency="EUR", total=10))
    expect("shipping_fits", q, True, one)
    quote = q.basket_key()
    effect(q, cart((SKU, 1), shipping=1, currency="USD", total=10))
    assert quote != q.basket_key()
    expect("wrong_currency", q, False, one)
    effect(q, cart((SKU, 1), shipping=1, currency="EUR", total=7))
    expect("contradictory_payable", q, False, one)
    effect(q, dict(bag_items=[dict(item_id=SKU, amount_held=1, unit_charge=8, size="L")], cart_total=8))
    assert q.cart_total() == 8
    expect("renamed_fields", q, True, one)
    quote = q.basket_key()
    effect(q, dict(cart=[dict(qty=1, sku=SKU, price=8, size="S")], total=8))
    assert quote != q.basket_key()
    expect("changed_option", q, True, one)
    quote = q.basket_key()
    effect(q, dict(sku=SKU, price=15), tool="open_product")
    assert quote != q.basket_key() and q.cart_total() == 15
    expect("changed_price", q, False, one)

    q, shop = seeded(agent, 2)
    write = "modify_bag"
    spec = check.tool(write, edit_kind="string", number="integer", product_id="string")["function"]["parameters"]
    spec["properties"]["edit_kind"]["enum"] = ["remove", "add"]
    q.schemas[write] = spec
    q.roles["cart"] = write
    add = dict(product_id=SKU, number=1, edit_kind="add")
    drop = dict(add, edit_kind="remove")
    shop.queue = [(write, add, dict(accepted=True)), (write, drop, dict(ok=False))]
    assert q.hr_cart_call(write, add)
    expect("enum_add_once", q, True, {SKU: 2})
    assert not q.hr_cart_call(write, drop)
    expect("rejected_removal", q, True, {SKU: 2})
    assert not shop.queue
    assert q.cart_calls({ALT: 1}, [SKU]) == [dict(drop, number=2), dict(add, product_id=ALT)]
    effect(q, dict(ok=True), drop, write)
    expect("enum_remove", q, False, one)
    effect(q, dict(ok=True), dict(sku=SKU, delta=1), "adjust_quantity")
    # Role changes are explicit, and the previous unrelated read must not mutate the basket.
    expect("unrelated_ack", q, False, one)
    q.roles["cart"] = "adjust_quantity"
    effect(q, dict(ok=True), dict(sku=SKU, delta=1), "adjust_quantity")
    expect("delta_once", q, True, {SKU: 2})
    q.roles["cart"] = "replace_basket"
    effect(q, dict(worked=True), dict(lines=[dict(sku=ALT, qty=2)]), "replace_basket")
    expect("replace_all", q, True, {ALT: 2})

    for name, obs in (("timeout", None), ("missing_ack", {}), ("missing_qty", dict(cart=[dict(sku=SKU)])),
                      ("malformed_qty", cart((SKU, True))), ("partial", dict(partial=True, **cart((SKU, 1))))):
        q, shop = seeded(agent)
        effect(q, obs, dict(sku=SKU, qty=1))
        assert not q.basket_ok(), name
        shop.queue = [(READ, {}, cart((SKU, 1)))]
        assert q.basket_ready() and q.basket_ready() and len(shop.actions) == 1, name
        expect("recover_" + name, q, True, one)
    q, shop = seeded(agent)
    effect(q, dict(ok=True), dict(sku=SKU, qty=2))
    expect("set_absolute", q, False, {SKU: 2})
    shop.queue = [(SET, dict(sku=SKU, qty=1), cart((SKU, 1)))]
    assert q.basket_ready() and not shop.queue
    expect("confirmed_correction", q, True, one)
    q, shop = seeded(agent, approval=True)
    q.reserve = 1
    q.env.step = q.max_steps - 3
    assert q.hr_do_swap(SKU, ALT, 1) == 0 and not shop.actions
    expect("no_space_for_renewal", q, True, one)

    q, shop = seeded(agent)
    shop.queue = [(SET, dict(sku=ALT, qty=1), cart((SKU, 1), (ALT, 1))),
                  (SET, dict(sku=SKU, qty=0), dict(ok=False))]
    assert q.hr_do_swap(SKU, ALT, 1) < 0 and not shop.queue
    expect("partial_swap", q, False, {**one, ALT: 1})
    q, shop = seeded(agent)
    shop.queue = [(SET, dict(sku=ALT, qty=1), cart((SKU, 1), (ALT, 1))),
                  (SET, dict(sku=SKU, qty=0), cart((ALT, 1)))]
    assert q.hr_do_swap(SKU, ALT, 1) == 2 and not shop.queue
    expect("successful_swap", q, True, {ALT: 1})
    print(json.dumps(dict(sha256=agent.source_digest, passed=len(results), cases=results), indent=2))


if __name__ == "__main__":
    run(load(sys.argv[1]))

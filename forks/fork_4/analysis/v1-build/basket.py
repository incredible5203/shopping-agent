"""Prospective cart checks. Run offline with python3 -IB basket.py PATH_TO_AGENT."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
from offline import load, check, HERE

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


def receipts(agent):
    """Isolate final-receipt parsing, providing only the already-known IDs."""
    sys.path.insert(0, str(HERE.parent / "v0-audit" / "public"))
    import extract as e
    matched = omitted = 0
    for race, location in e.PUBLIC.items():
        root = HERE.parents[3] / location
        entries = json.loads((root / "race-selection.json").read_bytes())["agents"]
        ref, = (r for r in entries if r["agent_version_id"] == e.HERO and int(r["race_number"]) == race)
        groups = e.read(root / "race" / ref["race_id"] / e.HERO / "problems.json.gz", [])["generated_results"]
        for group in groups:
            for pair in group["items"]["items"]:
                eid = pair["episode_result_id"]
                b = e.read(root / "feedback" / eid[:2] / (eid + ".json.gz"), [])
                assert b["episode_result_id"] == eid and b["task_id"] == pair["item_id"] and b["phase"] == "RACE"
                if not b["passed"] or b["termination_code"] != "placed_order":
                    continue
                row = e.extract(b)
                if not row["cart"]:
                    omitted += 1
                    continue
                _, views, key, *_ = e.RECEIPTS[b["family"]]
                obs = next(c["observation"] for i in reversed(b["interaction"]) for c in reversed(i["calls"])
                           if c["tool_name"] in views and key in c["observation"].get("observation", c["observation"]))
                q, _ = seeded(agent)
                q.rows = {i: {} for i, _ in row["cart"]}
                q.cart_lines = {}
                q.basket_effect(READ, {}, dict(observation=obs))
                assert q.cart_lines == dict(row["cart"]) and q.cart_total() == row["total"], eid
                matched += 1
    assert (matched, omitted) == (181, 11)
    return dict(matched=matched, no_comparable_receipt=omitted)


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
    q, shop = seeded(agent)
    q.rows = {SKU: dict(q.rows[SKU], height="4 inches")}
    assert q.category_key() == "height"
    expect("explicit_shelf_over_inferred_height", q, True, one)
    q.rows[SKU].update(category="plates", height="mugs")
    q.owners_seen.clear()
    expect("unrelated_shelf_even_if_height_matches", q, False, one)
    q, shop = seeded(agent)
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
    q.request = "Buy 2 identical mugs, both the same SKU."
    expect("split_prohibited", q, False, {**one, ALT: 1})
    q.request = "Buy one mug and another mug."
    q.items = [agent.Item("mug", "mugs", 1, []), agent.Item("second mug", "mugs", 1, [])]
    effect(q, cart((SKU, 1)))
    expect("no_double_allocation", q, False, one)
    effect(q, cart((SKU, 2)))
    expect("shared_sku", q, True, {SKU: 2})
    q.items[1] = agent.Item("plate", "plates", 1, [])
    expect("unfilled_second_goal", q, False, {SKU: 2})
    effect(q, cart((SKU, 1), (EXTRA, 1)))
    expect("two_goals", q, True, {**one, EXTRA: 1})
    q.items = [agent.Item("mug", "mugs", 1, []), agent.Item("red mug", "mugs", 1, ["color: red"]),
               agent.Item("blue mug", "mugs", 1, ["color: blue"])]
    q.request = "One red mug, one blue mug and any third mug."
    effect(q, dict(cart=[dict(sku=SKU, qty=1, color="red"), dict(sku=ALT, qty=2, color="blue")]))
    expect("shared_goals_reallocate", q, True, {SKU: 1, ALT: 2})
    effect(q, dict(cart=[dict(sku=SKU, qty=1, color="blue"), dict(sku=ALT, qty=2, color="blue")]))
    expect("shared_goals_conflict", q, False, {SKU: 1, ALT: 2})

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

    q, shop = seeded(agent)
    q.budget = 9
    q.brief.update(budget_unit="EUR")
    effect(q, dict(current_selection=[dict(number=1, amount=9, product_id=SKU)], amount_due=9))
    expect("amount_is_price", q, True, one)
    effect(q, dict(cart=[dict(sku=SKU, qty=1, price=9, currency="USD")]))
    expect("line_currency", q, False, one)
    q, shop = seeded(agent)
    effect(q, dict(cart=[dict(sku=SKU, qty=1, color="blue")]))
    q.items[0].musts = ["color: red"]
    expect("wrong_option", q, False, one)
    effect(q, dict(cart=[dict(sku=SKU, qty=1, color="red")]))
    expect("required_option", q, True, one)
    q.items[0].musts = []
    effect(q, dict(cart=[dict(sku=SKU, qty=1, stock=0)]))
    expect("stock_event", q, False, one)
    q, shop = seeded(agent)
    effect(q, dict(cart=[dict(sku=SKU, qty=1)], fees=1, total=10))
    quote = q.basket_key()
    effect(q, dict(ok=True), dict(sku=SKU, qty=1))
    assert quote == q.basket_key() and q.cart_total() == 10
    expect("ack_keeps_fees", q, True, one)
    effect(q, dict(price_change=dict(sku=SKU, new_price=13, currency="EUR")), tool="shop_event")
    assert quote != q.basket_key() and q.cart_total() == 14
    expect("nested_price_change", q, True, one)
    q, shop = seeded(agent)
    effect(q, dict(ok=True, cart=[dict(sku=SKU, qty=1)], stale=True), dict(sku=SKU, qty=1))
    expect("stale", q, False, one)
    q, shop = seeded(agent)
    q.roles["cart"] = "mysterious"
    effect(q, dict(ok=True), dict(sku=ALT, qty=1), "mysterious")
    expect("unknown_operation", q, False, one)
    q, shop = seeded(agent)
    effect(q, dict(ok=True), dict(sku=SKU, qty=0))
    expect("confirmed_removal", q, False, {})
    q, shop = seeded(agent)
    effect(q, dict(ok=True), dict(sku=ALT, qty=1, variant="purple"))
    key = q.basket_key()
    effect(q, dict(ok=True), dict(sku=ALT, qty=1, variant="blue"))
    assert key != q.basket_key()
    q, shop = seeded(agent)
    q.rows[SKU]["currency"] = "EUR"
    key = q.basket_key()
    q.rows[SKU]["currency"] = "USD"
    assert key != q.basket_key()
    q, shop = seeded(agent)
    q.rows[SKU]["currency"] = "USD"
    effect(q, dict(cart=[dict(sku=SKU, qty=1, price=9.0, currency="USD")]))
    key = q.basket_key()
    effect(q, dict(cart=[dict(sku=SKU, qty=1, price=9.0, currency="USD")]))
    assert q.basket_key() == key
    expect("receipt_currency_stable", q, True, one)
    q, shop = seeded(agent)
    effect(q, dict(cart=[dict(sku="unknown", note=SKU, qty=1)]))
    expect("note_not_identity", q, False, one)
    q, shop = seeded(agent)
    effect(q, dict(cart=[dict(sku=SKU, qty=1)], total=9.0))
    key = q.basket_key()
    effect(q, dict(cart=[dict(sku=SKU, qty=1)], total=9))
    assert key == q.basket_key()
    effect(q, dict(cart=[dict(sku=SKU, qty=1)], total=9), tool="checkout")
    expect("rejected_checkout_receipt", q, True, one)
    effect(q, dict(cart=[dict(sku=SKU, qty=2)], total=18), tool="checkout")
    expect("rejected_checkout_changed", q, False, {SKU: 2})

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
    shop.queue = [(SET, dict(sku=ALT, qty=1), cart((SKU, 1)))]
    assert q.hr_do_swap(SKU, ALT, 1) < 0 and not shop.queue
    expect("unconfirmed_add_keeps_old", q, True, one)
    q, shop = seeded(agent)
    shop.queue = [(SET, dict(sku=ALT, qty=1), cart((SKU, 1), (ALT, 1))),
                  (SET, dict(sku=SKU, qty=0), cart((ALT, 1)))]
    assert q.hr_do_swap(SKU, ALT, 1) == 2 and not shop.queue
    expect("successful_swap", q, True, {ALT: 1})
    out = dict(sha256=agent.source_digest, passed=len(results), cases=results)
    if "--receipts" in sys.argv:
        out["released_receipt_parser"] = receipts(agent)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    run(load(sys.argv[1]))

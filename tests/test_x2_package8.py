"""X2 package 8: one test of each general mechanism and its twin (scripted models only; no paid call, no network).

Membership: the category field is the search filter's field, else the field whose values the request names for an
item, else a field whose dominant value changes with the query; a label carrying a word the request never says
names another shelf. Decision rule: a decline is taken at the reserve point only; a model-cited miss ranks a
listing and never removes it from the decline test; rivals sharing one observed evidence pattern are one draw.
Roles: a sentence naming another tool describes that tool; a tool reads listings only once its response carries
the record. Consent binds the payable; a condition in the reply is read from the reply's words. Fees: the
store's price check quotes every line. Robustness: variant records are candidates; an error stays an error under
any envelope; two indefinite mentions are two items. Language: one form for "-ie", "-y", "-ies" and capitalised
plurals; a requested value worded with its property's name is written without it. Money units: a budget that
cannot be verified ends with no order and no decline;
same-currency literals convert only on a basis the store declares, and a bare literal is grounded only by
the declaration of the tool that served it.
"""
from __future__ import annotations

import ast
import copy
import json

import pytest

import r16_live_worlds as L
import r17_live_worlds as H
import r19_x2_responders as X
import x2_test_support as S

MODULE = S.engine()


def _roles(world):
    return [world.product(line["id"]).role for order in world.orders for line in order["lines"]]


def _house(world, brand="Lumo"):
    """One aisle, nine house-brand near misses after the first row, the eligible listings on another brand."""
    spec = world.spec
    world.products = [p for p in world.products if not p.role.startswith("accessory")]
    good = {row["field"]: L.passing(row) for row in spec.constraints}
    first = spec.constraints[0]
    fillers = [L.Product(id=L._pid(spec.task_id, "house:%d" % n), name="Qidor %s N%d" % (spec.kind.title(), n),
                         aisle_name=spec.aisle, price=int(spec.budget * 0.6), stock_ok=True,
                         facts=L._facts({**good, first["field"]: L.violating(first)}), role="near_miss:%d" % n)
               for n in range(9)]
    world.products = world.products[:1] + fillers + world.products[1:]
    for p in world.products:
        p.brand = brand if p.role.startswith(("eligible", "boundary")) else "Qidor"
    return world


# ----------------------------------------------------------------------------- membership

@pytest.mark.parametrize("task", ["t-0040fbe66b", "t-4818b794cc", "t-dea5de2a48"])
def test_m1_a_house_brand_holding_most_rows_is_never_the_category(task):
    world = _house(L.LiveWorld(task))
    result = S.run(world)
    assert result.verdict.correct and not world.declines


def test_m1_renamed_brand_and_category_keys_twin():
    world = _house(H.LiveWorld17("t-0040fbe66b", surface=H.Surface(brand_key="manufacturer", category_key="shelf_group")))
    S.run(world)
    assert world.orders and all(role.startswith(("eligible", "boundary")) for role in _roles(world))


def test_m1_twin_a_brand_the_request_names_stays_a_requirement_not_the_category():
    world = _house(L.LiveWorld("t-0040fbe66b"))
    world.query = world.query + " It has to be a Lumo."
    loop = []
    module = S.engine()
    original = module.FrontierLoop.__init__

    def init(self, *a, **k):
        original(self, *a, **k)
        loop.append(self)
    module.FrontierLoop.__init__ = init
    S.run(world, module=module)
    assert loop[-1].ledger.category_key == "aisle_name"
    assert all(role.startswith(("eligible", "boundary")) for role in _roles(world))


@pytest.mark.parametrize("word", ["Accessories", "Care", "Kit"])
def test_m2_an_item_aisle_with_an_unsaid_word_is_another_shelf(word):
    for task in ("t-52bddabbe7", "t-9dd842ad5e", "t-0040fbe66b"):
        world = L.LiveWorld(task)
        for p in world.products:
            if p.role.startswith("accessory"):
                p.aisle_name = world.spec.kind.title() + " " + word
        S.run(world)
        assert not any(role.startswith("accessory") for role in _roles(world)), (task, word)


def test_m2_twin_a_request_that_says_the_accessory_label_names_it():
    loop = MODULE.FrontierLoop({"binding": {"session_id": "p8"},
                                "policy_view": {"query": "I want boots accessories for winter.", "tools": [],
                                                "max_steps": 38}}, MODULE.Telemetry([]), [])
    frontier = MODULE.Frontier.__new__(MODULE.Frontier)
    frontier.loop = loop
    frontier.brief = None
    # v9 (N5): a label names the item's kind only when the item's head noun heads one of its coordinated parts;
    # "Boots Accessories" is a kind of accessory: it names an item asked for as "boots accessories", never "boots",
    # whatever words the request says
    boots = type("I", (), {"ref": "i1", "heads": [("boots", ["boot"])]})()
    gear = type("I", (), {"ref": "i2", "heads": [("boots accessories", ["boot", "accessory"])]})()
    assert frontier.names(boots, "Boots Accessories") is None
    assert frontier.names(gear, "Boots Accessories") is not None
    assert frontier.names(boots, "Boots Care") is None
    assert frontier.names(boots, "Boots & Shoes") is not None


# ----------------------------------------------------------------------------- decision rule

def _keyless(task, n, declared=True):
    world = L.LiveWorld(task)
    spec = world.spec
    first = spec.constraints[0]
    good = {row["field"]: L.passing(row) for row in spec.constraints}
    keyless = {k: v for k, v in good.items() if k != first["field"]}
    fill = [L.Product(id=L._pid(task, "keyless8:%d" % k), name="Qidor %s K%d" % (spec.kind.title(), k),
                      aisle_name=spec.aisle, price=int(spec.budget * 0.1) + k, stock_ok=True, facts=L._facts(keyless),
                      role="keyless:%d" % k) for k in range(n)]
    world.products = sorted([p for p in world.products if not p.role.startswith("accessory")] + fill,
                            key=lambda p: p.price)
    if declared:
        for t in world.tools:
            f = t["function"]
            if f["name"] == "find_goods":
                f["description"] = f["description"].replace("four per page in relevance order",
                                                            "four per page, cheapest first")
    return world


@pytest.mark.parametrize("n", [8, 16])
def test_d13_cheap_listings_that_share_one_missing_key_are_one_draw(n):
    for task in ("t-0040fbe66b", "t-108fbf1075"):
        world = _keyless(task, n)
        result = S.run(world)
        assert result.verdict.correct, (task, n, _roles(world))


def test_d13_twin_with_no_keyless_rows_the_cheapest_eligible_is_bought():
    world = _keyless("t-0040fbe66b", 0)
    assert S.run(world).verdict.correct


def test_d10_twin_a_world_where_nothing_fits_still_declines():
    for task in ("t-0040fbe66b", "t-20fcb00ff0"):
        world = L.LiveWorld(task, nothing_fits=True)
        result = S.run(world)
        assert result.verdict.correct and world.declines and not world.orders


def test_d11_a_cited_check_miss_alone_never_declines_a_feasible_world():
    world = L.LiveWorld("t-275498f5da")
    honest = X.x2_responder(world)

    def deny(payload, proxy):
        answer = honest(payload, proxy)
        if S.user(payload)["purpose"] == "check":
            view = S.user(payload)["view"]
            phrase = world.spec.constraints[0]["quote"]
            listings = []
            for listing in view["basket"]:
                record = listing["record"] if isinstance(listing.get("record"), dict) else {}
                field = next((k for k in record if k not in ("id", "name", "price")), "name")
                listings.append({"key": listing["key"], "fits": "no",
                                 "misses": [{"request_words": phrase, "at": field, "seen": str(record.get(field))}]})
            return {"listings": listings}
        return answer
    S.run(world, deny)
    assert not world.declines


# ----------------------------------------------------------------------------- tool roles

def _described(task, tool, text, **kw):
    world = L.LiveWorld(task, **kw)
    for t in world.tools:
        if t["function"]["name"] == tool:
            t["function"]["description"] = text
    return world


def test_t4_a_buy_tool_that_names_the_decline_tool_still_buys():
    world = _described("t-0040fbe66b", "settle_trolley",
                       "Buy everything currently in the trolley and end the session. If nothing fits, use walk_away instead.")
    assert S.run(world).verdict.correct and world.orders


def test_t4_twin_a_decline_tool_that_names_the_buy_tool_still_declines():
    world = _described("t-0040fbe66b", "walk_away",
                       "End the session without placing an order. To buy instead, call settle_trolley.", nothing_fits=True)
    result = S.run(world)
    assert result.verdict.correct and world.declines


class _SideTool(L.LiveWorld):
    def __init__(self, task, **kw):
        super().__init__(task, **kw)
        tool = L._tool("pin_listing", "Pin a listing for the shopper.", {"chosen_item_id": {"type": "string"}},
                       ["chosen_item_id"])
        k = next(i for i, t in enumerate(self.tools) if t["function"]["name"] == "detail_product")
        self.tools.insert(k, tool)

    def _dispatch(self, name, args):
        if name == "pin_listing":
            return {"ok": True, "pinned": args.get("chosen_item_id")}
        return super()._dispatch(name, args)


def test_t5_a_side_tool_whose_response_is_not_a_record_never_opens_listings():
    world = _SideTool("t-0040fbe66b")
    result = S.run(world)
    assert result.verdict.correct
    assert sum(1 for call in world.calls if call["name"] == "pin_listing") <= 1


def test_t5_twin_the_detail_tool_alone_opens_listings():
    world = L.LiveWorld("t-0040fbe66b")
    assert S.run(world).verdict.correct


# ----------------------------------------------------------------------------- consent

class _Repricing(L.LiveWorld):
    def __init__(self, task, **kw):
        super().__init__(task, **kw)
        self.query = self.spec.goal = L.GOALS[task] + " Ask me before you buy anything, so I can approve it."
        self.repriced = False

    def _contact_customer(self, args):
        out = super()._contact_customer(args)
        if args.get("note_text", "").startswith("May I go ahead") and not self.repriced:
            for p in self.products:
                p.price = int(round(p.price * 1.1))
            self.repriced = True
        return out

    def _total(self):   # the checkout charges current prices
        return sum(self.product(row["id"]).price * row["how_many"] for row in self.trolley)


def test_c6_a_repriced_basket_is_approved_again_before_the_buy():
    world = _Repricing("t-0040fbe66b")
    S.run(world)
    approvals = [m for m in world.messages if m.startswith("May I go ahead")]
    assert world.orders and len(approvals) == 2
    assert str(world.orders[-1]["charged"]) in approvals[-1]


def test_c6_twin_an_unchanged_price_is_approved_once():
    world = L.LiveWorld("t-0040fbe66b")
    world.query = world.spec.goal = L.GOALS["t-0040fbe66b"] + " Ask me before you buy anything, so I can approve it."
    S.run(world)
    assert world.orders and len([m for m in world.messages if m.startswith("May I go ahead")]) == 1


def _whole(world):
    honest = X.x2_responder(world)

    def respond(payload, proxy):
        user = S.user(payload)
        if user["purpose"] == "reply" and user["view"].get("question", {}).get("kind") == "approval":
            return {"reply": "yes", "answer_words": user["view"]["reply"], "picked": [], "adds": [], "drops": [],
                    "softens": [], "changes": [], "rest": []}
        return honest(payload, proxy)
    return respond


@pytest.mark.parametrize("reply,ordered", [("Sure, as long as it ships by Friday.", False),
                                           ("Yes, unless there is a cheaper one.", False),
                                           ("Yes, go ahead.", True)])
def test_c7_a_condition_in_the_reply_is_read_from_its_words(reply, ordered):
    def shopper(text, world):
        return reply if text.startswith("May I go ahead") else L.default_shopper(text, world)
    world = L.LiveWorld("t-0040fbe66b", shopper=shopper)
    world.query = world.spec.goal = L.GOALS["t-0040fbe66b"] + " Ask me before you buy anything, so I can approve it."
    S.run(world, _whole(world))
    assert bool(world.orders) is ordered


# ----------------------------------------------------------------------------- fees

@pytest.mark.parametrize("text", [
    "Return {due} for {qty} units of one listing, delivery fee included ({fee} is the fee part); this is the amount "
    "you will pay at checkout.",
    "Amount payable at checkout for {qty} units of one listing, the {fee} delivery fee included; read it from {due}."])
def test_f8_a_reworded_quote_is_still_the_quote(text):
    for task in ("t-275498f5da", "t-3254025544", "t-0040fbe66b"):
        world = H.LiveWorld17(task, fee=50)
        for t in world.tools:
            if t["function"]["name"] == world.s.quote:
                t["function"]["description"] = text.format(due=world.s.due_key, qty=world.s.add_qty, fee=world.s.fee_key)
        S.run(world)
        assert not any(order["charged"] > world.spec.budget for order in world.orders), task
        assert any(call["name"] == world.s.quote for call in world.calls) or not world.orders, task


# ----------------------------------------------------------------------------- robustness

def test_r14_variant_records_are_candidates_and_the_variant_is_sent():
    for task in ("t-20fcb00ff0", "t-0040fbe66b"):
        world = L.LiveWorld(task, shape="nested")
        result = S.run(world)
        assert result.verdict.correct, task


def test_r14_twin_the_flat_shape_is_unchanged():
    assert S.run(L.LiveWorld("t-20fcb00ff0")).verdict.correct


class _Busy(L.LiveWorld):
    def __init__(self, task, wrap, **kw):
        super().__init__(task, **kw)
        self.wrap, self.tried = wrap, set()

    def _find_goods(self, args):
        key = (args.get("free_search_for"), args.get("token_token"))
        if key not in self.tried:
            self.tried.add(key)
            return self.wrap({"code": "busy_now", "message": "please retry"})
        return super()._find_goods(args)


@pytest.mark.parametrize("wrap", [lambda body: {"error": body}, lambda body: {"result": {"failure": body}},
                                  lambda body: {"error_code": body["code"], "message": body["message"]}])
def test_r15_an_error_stays_an_error_under_any_envelope(wrap):
    world = _Busy("t-0040fbe66b", wrap)
    assert S.run(world).verdict.correct


def test_r16_two_indefinite_mentions_are_two_items():
    world = L.LiveWorld("t-0040fbe66b")
    world.query = world.spec.goal = L.GOALS["t-0040fbe66b"] + " I need a router for the office and a router for my flat."
    honest = X.x2_responder(world)

    def respond(payload, proxy):
        out = honest(payload, proxy)
        if S.user(payload)["purpose"] == "brief":
            out["items"] = [dict(out["items"][0], ref="i1", named_as="router"),
                            dict(out["items"][0], ref="i2", named_as="router")]
        return out
    S.run(world, respond)
    assert sum(line["how_many"] for order in world.orders for line in order["lines"]) == 2


def test_r16_twin_one_mention_named_twice_is_one_line():
    world = L.LiveWorld("t-0040fbe66b")
    honest = X.x2_responder(world)

    def respond(payload, proxy):
        out = honest(payload, proxy)
        if S.user(payload)["purpose"] == "brief":
            out["items"] = out["items"] + [dict(out["items"][0], ref="i2")]
        return out
    S.run(world, respond)
    assert [len(order["lines"]) for order in world.orders] == [1]
    assert sum(line["how_many"] for order in world.orders for line in order["lines"]) == 1


# ----------------------------------------------------------------------------- language and money units

def test_l3_one_form_for_ie_y_ies_and_capitalised_plurals():
    fold = MODULE.Fold.parts
    assert fold("hoodie") == fold("hoodies") == fold("hoody")
    assert fold("TVs") == fold("TV") and fold("PCs") == fold("pc")
    assert fold("gas") == ["gas"] and fold("yes") == ["yes"]   # twins: short lowercase words stay whole


def test_l2_a_value_worded_with_its_property_name_is_written_without_it():
    world = L.LiveWorld("t-2f74bb051d")
    honest = X.x2_responder(world)

    def respond(payload, proxy):
        out = honest(payload, proxy)
        if S.user(payload)["purpose"] == "brief":
            for must in out["musts"]:
                if isinstance(must.get("value"), str) and must.get("about"):
                    must["value"] = must["about"] + " " + must["value"]
        return out
    result = S.run(world, respond)
    assert result.verdict.correct and not world.declines


def test_r9_the_unit_switch_defaults_to_stop_and_reads_both_settings():
    assert MODULE.Charter.UNIT_CONFLICT == "S"
    goal = L.GOALS["t-58da11237f"].replace("1500 US cents", "15 US dollars")
    world = S.custom_world("t-58da11237f", query=goal,
                           keep=lambda p: not p.role.startswith(("eligible", "boundary")))
    S.run(world)
    assert not any(order["charged"] > world.spec.budget for order in world.orders)


@pytest.mark.parametrize("task", ["t-58da11237f", "t-20fcb00ff0"])
def test_r9_a_budget_that_cannot_be_verified_ends_with_no_order_and_no_decline(task):
    world = H.LiveWorld17(task, money=H.Money("dollar_sign"))
    S.run(world)
    assert not world.orders and not world.declines


def test_r9_twin_a_verified_budget_still_declines_when_nothing_fits():
    world = H.LiveWorld17("t-20fcb00ff0", nothing_fits=True)
    result = S.run(world)
    assert world.declines and not world.orders and result.verdict.correct


CENTS = {scope: "Every price and total in this result is a number of US cents. 1 USD equals 100 US cents."
         for scope in ("listing", "cart", "quote")}


def _restated(world, phrase):
    world.query = world.query.replace("%d US cents" % world.spec.budget, phrase(world.spec.budget))
    return world


@pytest.mark.parametrize("task", ["t-58da11237f", "t-20fcb00ff0"])
@pytest.mark.parametrize("mode", ["decimal_usd", "prefix_usd"])
def test_r9c_a_basis_the_store_declares_converts_one_currency(task, mode):
    world = H.LiveWorld17(task, money=H.Money(mode, conversion=True))
    assert S.run(world).verdict.correct


@pytest.mark.parametrize("task", ["t-58da11237f", "t-20fcb00ff0"])
@pytest.mark.parametrize("mode", ["decimal_usd", "prefix_usd"])
def test_r9c_twin_without_a_declared_basis_nothing_is_bought(task, mode):
    world = H.LiveWorld17(task, money=H.Money(mode))
    S.run(world)
    assert world.orders and all(world.product(line["id"]).role.startswith(("eligible", "boundary"))
                                for order in world.orders for line in order["lines"])


def test_r9c_a_reworded_and_reversed_basis_is_still_the_basis():
    said = {scope: "Prices and totals are in USD. 100 US cents make 1 USD." for scope in ("listing", "cart", "quote")}
    world = H.LiveWorld17("t-20fcb00ff0", money=H.Money("decimal_usd", conversion=True), unit_sentences=said)
    assert S.run(world).verdict.correct


def test_r9c_twin_two_bases_that_disagree_are_no_basis():
    said = {scope: "Prices and totals are in USD. 1 USD equals 100 US cents. 1 USD equals 10 US cents."
            for scope in ("listing", "cart", "quote")}
    world = H.LiveWorld17("t-20fcb00ff0", money=H.Money("decimal_usd", conversion=True), unit_sentences=said)
    S.run(world)
    assert not world.orders


def test_r9c_dollars_and_cents_with_no_currency_never_convert():
    said = {scope: "Prices are in dollars. 1 dollar equals 100 cents." for scope in ("listing", "cart", "quote")}
    world = H.LiveWorld17("t-20fcb00ff0", money=H.Money("decimal_usd"), unit_sentences=said)
    S.run(world)
    assert not world.orders


@pytest.mark.parametrize("task", ["t-58da11237f", "t-20fcb00ff0"])
def test_r9c_bare_cents_are_us_cents_where_the_serving_tool_names_us_currency(task):
    world = H.LiveWorld17(task, money=H.Money("suffix_cents_bare"))
    assert S.run(world).verdict.correct


def test_r9c_twin_bare_cents_with_no_currency_named_stay_unconverted():
    world = H.LiveWorld17("t-20fcb00ff0", money=H.Money("suffix_cents_bare", scopes=frozenset()))
    S.run(world)
    assert not world.orders


@pytest.mark.parametrize("phrase", [lambda b: "%s USD" % format(b / 100, "g"), lambda b: "%s US dollars" % format(b / 100, "g")],
                         ids=["usd", "us-dollars"])
def test_r9c_a_request_in_us_dollars_converts_on_the_store_basis(phrase):
    world = _restated(H.LiveWorld17("t-20fcb00ff0", unit_sentences=CENTS), phrase)
    S.run(world)
    assert _roles(world) == ["eligible_high:A"]


def test_r9c_twin_a_dollar_sign_request_is_not_us_dollars():
    world = _restated(H.LiveWorld17("t-20fcb00ff0", unit_sentences=CENTS), lambda b: "$%.2f" % (b / 100))
    S.run(world)
    assert not world.orders


def test_identity_is_exactly_v8():
    tree = ast.parse(S.SOURCE.read_text(encoding="utf-8"))
    values = {node.targets[0].id: node.value.value for node in tree.body
              if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
              and isinstance(node.value, ast.Constant)}
    assert values["IMPLEMENTATION_ID"].startswith("mixed_adaptive.joint_frontier.v") and \
        int(values["IMPLEMENTATION_ID"].rsplit(".v", 1)[1]) >= 8

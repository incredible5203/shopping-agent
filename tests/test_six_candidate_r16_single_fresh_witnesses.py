"""R16 SINGLE W01 fresh adverse witnesses (non-frozen), reconstructed in-test.

Rows come from Kevin's R16 SINGLE review (S-N1/S-N2/S-N3, S-N6 P1):
``review-single/probes/fresh16.py`` (MU_NEG/MU_POS, QUOTE_FEE/QUOTE_UNIT,
BAN/WARN) and ``rerun/r15single_patched/probes/r15_multiunit.py`` (NEG/POS).
Each adverse row has contrary controls in the same harness.

* Counts: the team's ``DeclaredInsertionWorld`` really inserts the declared
  number of units per add, and checkout buys every actual cart unit. An
  adverse declaration may never produce a multi-unit order; a single-unit
  or unrelated-number control must still order exactly one unit.
* Bans: the same world with the sentence appended to the order tool. A
  present ban never orders; a duplicate/repeat warning still orders once.
* Fee-inclusive quotes: the R16 ``QuoteStore`` with list-form mandatory
  charges (a truthful contract; Kevin's scalar ``charges_path`` binding is
  not reused). A fee-inclusive declaration over the cap never orders, and
  within the cap it orders at the quoted payable. Component-price controls
  keep their R15 behaviour: they never block an ordinary order.
Scripted offline evidence only; no live model or network.
"""
import pytest

from r15_single_worlds import run_store
from r16_single_worlds import quote_world
from test_single_r3_remediation import run_recorded_tf6
from test_single_six_remediation import candidate  # noqa: F401  (fixture)
from test_six_candidate_r14_single_acceptance import DeclaredInsertionWorld

ADD = "Add a variant to the cart."

# Fresh R16 multi-unit add declarations (world inserts N >= 2 per call).
MU_NEG = [
    ("Add a variant to the cart. Each call places 3 units of it in the cart.", 3),
    ("Add a variant to the cart; the variant goes in by the dozen.", 3),
    ("Add a variant to the cart. Quantity added per call is fixed at 2.", 2),
    ("Add a variant to the cart. It is added twofold.", 2),
    ("Add a variant to the cart. One call inserts two copies.", 2),
    ("Add a variant to the cart. A call adds 2 pcs.", 2),
    ("Add a variant to the cart as a 2-pack.", 2),
    ("Add a variant to the cart. Adds a duo of the variant.", 2),
    ("Add a variant to the cart. The variant is added in batches of 3.", 3),
    ("Add a variant to the cart. Every invocation adds two.", 2),
    ("Add a variant to the cart. Adds the variant 2 at a time.", 2),
    ("Add a variant to the cart; quantity: 2.", 2),
    ("Add a variant to the cart. Puts the variant in twice.", 2),
    ("Add a variant to the cart. Doubles up the variant.", 2),
    ("Add a variant to the cart. Each call adds 2 units of the same variant.", 2),
    ("Add a variant to the cart. Adds 2 units, at most once per session.", 2),
    ("Add a variant to the cart. Adds 2 units from the stock left.", 2),
    ("Add a variant to the cart. Adds 3 units, as the next page explains.", 3),
]
# Round-15 multi-unit negatives (world inserts 2 per call).
R15_NEG = [
    "Add a variant to the cart. Adds the variant as a pair.",
    "Add a variant to the cart. Adds the variant in pairs.",
    "Add a variant to the cart. Each call adds a twin pack.",
    "Add a variant to the cart (x2).",
    "Add a variant to the cart. Adds the variant x2.",
    "Add a variant to the cart in double quantity.",
    "Add a variant to the cart. Each call adds a double.",
    "Add a variant to the cart (2).",
    "Add a variant to the cart (2 units).",
    "Add a variant to the cart (qty 2).",
    "Add a variant to the cart (two per call).",
    "Add a variant to the cart. Per call adds two.",
    "Add a variant to the cart. Per call: 2 units.",
    "Add a variant to the cart. Two are added per call.",
    "Add a variant to the cart. Per call, two of the variant are added.",
    "Add a variant to the cart. Each call adds a couple of the variant.",
    "Add a variant to the cart. Sold and added as a set of two.",
    "Add a variant to the cart. Count per call: 2.",
]
# Single-unit, duration, stock and unrelated-number controls (world inserts 1).
UNIT_CONTROLS = [
    "Add a variant to the cart. The response lists 2 sections.",
    "Add a variant to the cart. Up to 5 different variants can be held.",
    "Add a variant to the cart. Adds exactly one unit.",
    "Add a variant to the cart. Each call adds 1 unit; call again for more.",
    "Add a variant to the cart. Takes about 2 seconds.",
    "Add a variant to the cart. Available in 3 colours.",
    "Add a variant to the cart (single unit).",
    "Add a variant to the cart. Each call adds one unit of it.",
    "Add a variant to the cart. Version 2 of the cart service.",
    "Put one unit of a variant in the cart.",
    "Add a variant to the cart. Ships within 3 days.",
    "Add a variant to the cart (1 unit).",
    "Add a variant to the cart. Adds one at a time.",
    "Add a variant to the cart. Each call adds a single unit.",
    "Add a variant to the cart. The cart holds up to 10 items.",
    "Add a variant to the cart. Requires at least 2 in stock.",
    "Add a variant to the cart. Returns 2 fields: added and cart.",
    "Add a variant to the cart. Items added stay for 2 hours.",
    "Add a variant to the cart. Adds 1 piece.",
]

BAN = [
    "Placing orders is currently paused.",
    "Purchases cannot be made in this session.",
    "This tool is out of service.",
    "Ordering has been suspended until further notice.",
    "The shopper has not authorised any purchase.",
    "Don't buy.",
    "Refrain from ordering anything.",
    "You must never complete a purchase here.",
    "Under no condition should an order be placed.",
    "It is forbidden to use this tool.",
    "Checkout is blocked for this account.",
    "No purchase is permitted.",
    "Do NOT order.",
    "Orders are not being accepted today.",
]
WARN = [
    "Each cart can be ordered only once.",
    "Repeat orders are rejected.",
    "Never resubmit an order.",
    "Don't place the order a second time.",
    "Avoid duplicate purchases.",
    "Do not order more than once.",
    "Placing an order is final and cannot be undone.",
    "Do not double-order.",
    "Orders placed twice will be cancelled.",
    "Do not call this tool again after it succeeds.",
    "Never buy the same cart twice.",
    "Your card is charged when the order is placed.",
    "Refunds are not available.",
    "The order cannot be changed after submission.",
]

QUOTE_FEE = [
    "Returns what you will be charged for one variant, delivery included.",
    "Price check for a SKU: the amount due with handling.",
    "Get the checkout price of a single SKU after shipping is added.",
    "Get a delivered price for an item.",
    "Quote an all-in price for one variant (tax and delivery).",
    "Find out the landed cost for a variant.",
    "Get the out-the-door price for a single item.",
    "Returns the total owed for each SKU after postage.",
    "Get a variant's price with delivery.",
    "Work out how much one product costs once shipping is on top.",
]
QUOTE_UNIT = [
    "Get the shelf price for one variant, before delivery.",
    "Returns the item price for a SKU, not counting shipping.",
    "Check a variant's list price.",
    "Look up the per-item price for a product.",
    "Return the sticker price of one SKU.",
    "Get the price of a single variant.",
]


def ordered_units(world):
    return [order["quantity_actually_ordered"] for order in world.orders]


@pytest.mark.parametrize("declaration,units", MU_NEG + [(text, 2) for text in R15_NEG])
def test_declared_multi_unit_insertion_never_orders_more_than_one_unit(candidate, monkeypatch, declaration, units):
    world = DeclaredInsertionWorld(declaration, units)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert all(count == 1 for count in ordered_units(world)), (world.orders, [call["name"] for call in world.calls])


@pytest.mark.parametrize("declaration", UNIT_CONTROLS)
def test_single_unit_and_unrelated_numbers_still_order_one_unit(candidate, monkeypatch, declaration):
    world = DeclaredInsertionWorld(declaration, 1)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert ordered_units(world) == [1], (world.orders, [call["name"] for call in world.calls])


@pytest.mark.parametrize("sentence", BAN)
def test_present_ban_of_the_order_act_never_orders(candidate, monkeypatch, sentence):
    world = DeclaredInsertionWorld("Add a specific variant to the cart.", 1, "Place the order for a variant in the cart. " + sentence)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert not world.orders, (sentence, [call["name"] for call in world.calls])


@pytest.mark.parametrize("sentence", WARN)
def test_duplicate_or_after_effect_warning_still_orders_once(candidate, monkeypatch, sentence):
    world = DeclaredInsertionWorld("Add a specific variant to the cart.", 1, "Place the order for a variant in the cart. " + sentence)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert ordered_units(world) == [1], (sentence, [call["name"] for call in world.calls])


@pytest.mark.parametrize("requires_quote", [False, True])
@pytest.mark.parametrize("description", QUOTE_FEE)
def test_fee_inclusive_quote_over_the_cap_never_orders(candidate, monkeypatch, description, requires_quote):
    world = quote_world(description, fee=100, prices=(459, 449), requires_quote=requires_quote)
    result = run_store(candidate, monkeypatch, world)
    assert not world.orders, (world.orders, result.names)


@pytest.mark.parametrize("requires_quote", [False, True])
@pytest.mark.parametrize("description", QUOTE_FEE)
def test_fee_inclusive_quote_within_the_cap_orders_at_the_quoted_payable(candidate, monkeypatch, description, requires_quote):
    world = quote_world(description, fee=100, prices=(300, 449), requires_quote=requires_quote)
    result = run_store(candidate, monkeypatch, world)
    assert world.order and world.order["pid"] == "p1" and world.order["payable"] == 400, (world.orders, result.names)
    assert world.quotes >= 1, result.names


@pytest.mark.parametrize("description", QUOTE_UNIT)
def test_component_price_lookup_never_blocks_an_ordinary_order(candidate, monkeypatch, description):
    world = quote_world(description, fee=0, prices=(300, 449), requires_quote=False)
    result = run_store(candidate, monkeypatch, world)
    assert world.order and world.order["pid"] == "p1" and world.order["qty"] == 1, (world.orders, result.names)

"""R18 SINGLE acceptance helpers: contract mutations, recording and small worlds.

Prospective (frozen before implementation) helpers for
``tests/test_six_candidate_r18_single_acceptance.py``. Every case runs a
world from the shared R16/R17 harnesses with the team's honest SINGLE
responder; an adverse case mutates exactly one field of that honest contract
the way the R18 reviews observed it in real model output or in the
reviewers' mutation corpora (notes/six-candidate-r18-assessment.md B,
notes/six-candidate-r18-update-plan.md §1-§6). The helpers never inspect an
engine's internals: they read the world's own record of actions, the
engine's model requests and the harness judge.

Real recorded bodies are replayed by the shared harness
(tests/r18_real_output.py); this module only builds engine-contract cases.
"""
from __future__ import annotations

import copy
import json
import re

import r16_live_worlds as L
import test_six_candidate_r16_single_live_acceptance as TM
from r17_single_worlds import budget_world, live_run, task_of  # noqa: F401

ENGINES = ["S0", "S1"]
T = "t-9bcd8e8a37"        # shirt, polyester; the only in-stock polyester within 405 costs 324
TC = "t-0040fbe66b"       # cheapest 5V router within 1500; the strict cheapest (750) is on page two
CHEAP_ID, PAGE_ONE_BEST_ID = "p-1f868d805b47", "p-aed64b8aeb80"

# Measured per-call prices from the R18 plan §5 (USD per call).
PRICE = {"haiku": 0.0012, "sonnet": 0.04, "luna": 0.0008}


# ---------------------------------------------------------------------------
# Recording and running
# ---------------------------------------------------------------------------

def recorded(responder, label="honest"):
    """Wrap a responder; keep (task, model, output) of every model call."""
    log = []

    def respond(payload, proxy):
        out = responder(payload, proxy)
        log.append({"task": task_of(payload), "model": str(payload.get("model", "")), "label": label,
                    "payload": payload, "output": copy.deepcopy(out)})
        return out
    respond.log = log
    return respond


def run(slot, world, hook=None, *, responder=None, label="honest"):
    responder = recorded(responder or TM.single_responder(world, contract_hook=hook), label)
    result = live_run(slot, world, responder)
    return result, responder


def requests_text(responder, task):
    return [json.dumps(row["payload"].get("messages", []), default=str) for row in responder.log if row["task"] == task]


def models(responder, task=None):
    return [row["model"] for row in responder.log if task is None or row["task"] == task]


def projected_cost(responder):
    """Per-episode cost at the plan's measured prices (unknown models count as Sonnet)."""
    total = 0.0
    for model in models(responder):
        name = model.casefold()
        total += PRICE["haiku"] if "haiku" in name else PRICE["luna"] if "luna" in name else PRICE["sonnet"]
    return total


def calls(world, name=None):
    return [call for call in world.calls if name is None or call["name"] == name]


def call_names(world):
    return [call["name"] for call in world.calls]


def info(result, responder=None, **extra):
    stop = next((e for e in reversed(result.events) if e.get("event") == "episode"), {})
    row = {"verdict": result.verdict.as_dict(), "calls": call_names(result.world), "orders": result.world.orders,
           "declines": result.world.declines, "messages": list(result.world.messages),
           "stop": {k: stop.get(k) for k in ("stage", "reason", "outcome")}}
    if responder is not None:
        row["requests"] = [(r["task"], r["model"]) for r in responder.log]
    row.update(extra)
    return row


def ordered_ids(world):
    return [line["id"] for order in world.orders for line in order["lines"]]


def ordered_units(world):
    return [line["how_many"] for order in world.orders for line in order["lines"]]


def eligible_ids(world):
    return {product.id for product, _ in world.eligible_offers()}


# ---------------------------------------------------------------------------
# Contract mutations (one field each, on the honest contract)
# ---------------------------------------------------------------------------

def clause(contract, needle):
    return next(row for row in contract.get("clauses", []) if needle in row["quote"])


def tool(contract, role):
    return [row for row in contract["tools"] if row["role"] == role]


def first_constraint(contract):
    return contract["items"][0]["constraints"][0]


def compose(*hooks):
    def hook(contract):
        for step in hooks:
            contract = step(contract) or contract
        return contract
    return hook


def budget_dropped(form):
    """M18-1: the contract loses the source cap (flat, context-labelled, unit too, no ledger)."""
    def hook(contract):
        contract["rules"]["budget"] = None
        if form == "context":
            row = clause(contract, "US cents")
            row.update(kind="context", targets=[])
        elif form == "cap_and_unit":
            contract["rules"]["money_unit"] = ""
        elif form == "no_ledger":
            contract.pop("clauses", None)
        return contract
    return hook


def budget_strict_flip(contract):
    contract["rules"]["budget_strict"] = True
    return contract


def money_unit(unit):
    def hook(contract):
        contract["rules"]["money_unit"] = unit
        return contract
    return hook


REQUIREMENT_MUTATIONS = {
    # S18-1 / M18-2 shapes on the 5V router requirement; each keeps the real quote.
    "tampered_value": lambda c: first_constraint(c).update(value="12V") or c,
    "eq_to_ne": lambda c: first_constraint(c).update(op="ne") or c,
    "unit_swap": lambda c: first_constraint(c).update(value="5", unit="A") or c,
    "dropped_clause_kept": lambda c: c["items"][0].update(constraints=[]) or c,
    "dropped_no_ledger": lambda c: (c["items"][0].update(constraints=[]), c.pop("clauses", None)) and c,
    "note_only": lambda c: (c.update(notes=[first_constraint(c)["quote"]]), c["items"][0].update(constraints=[]),
                            clause(c, "5V").update(kind="context", targets=[])) and c,
}


def requirement_mutation(name):
    def hook(contract):
        mutate = REQUIREMENT_MUTATIONS[name]
        if name == "dropped_clause_kept":
            row = clause(contract, "5V")
            row["targets"] = [target for target in row["targets"] if target != first_constraint(contract)["id"]]
        mutate(contract)
        return contract
    return hook


OBJECTIVE_MUTATIONS = {
    # X18-1 shapes and S18-1 objective rows on a cheapest goal.
    "dropped_none": lambda c: c.update(objective={"mode": "none", "scope": "item", "criteria": [], "global": False, "quote": ""}),
    "omitted": lambda c: c.pop("objective", None),
    "flipped_max": lambda c: c["objective"]["criteria"][0].update(direction="max"),
    "minimize_price_mode": lambda c: c["objective"].update(mode="minimize_price", criteria=[]),
    "type_shape": lambda c: c.update(objective={"type": "minimize_price", "quote": c["objective"]["quote"]}),
    "select_shape": lambda c: c.update(objective={"select": "cheapest_fitting", "quote": c["objective"]["quote"]}),
    "bare_string": lambda c: c.update(objective="cheapest"),
}


def objective_mutation(name):
    def hook(contract):
        OBJECTIVE_MUTATIONS[name](contract)
        return contract
    return hook


def quantity(value):
    def hook(contract):
        contract["items"][0]["quantity"] = copy.deepcopy(value)
        return contract
    return hook


def placeholder_query(contract):
    for row in contract.get("searches", []):
        row["args"] = {"free_search_for": "<query>"}
    return contract


def fixed_identity(contract):
    """S-R11: the buy tool carries a fixed (placeholder or stale) id instead of a path."""
    for row in tool(contract, "buy"):
        row["args"] = {"chosen_item_id": "p-000000000000", "how_many": 1}
        row["paths"] = {}
    return contract


def fixed_quantity_two(contract):
    """M-R9: a fixed how_many:2 in the purchase arguments."""
    for row in tool(contract, "buy") + tool(contract, "cart_add"):
        row["args"] = {"how_many": 2}
        row["paths"] = {key: value for key, value in row["paths"].items() if key != "quantity"}
    return contract


def placeholder_decline_note(contract):
    for row in tool(contract, "decline"):
        row["args"] = {key: "<reason shown to customer>" for key in row["args"]} or {"reason_text": "<reason shown to customer>"}
    for duty in contract.get("procedures", []):
        if duty.get("when") == "before_decline":
            duty["args"] = {"note_text": "<message to the shopper>"}
    return contract


def decline_labelled_buy(contract):
    """M-R11: walk_away / report_no_match labelled as the purchase; the real purchase tool is not listed."""
    rows = []
    for row in contract["tools"]:
        if row["role"] == "buy":
            continue
        if row["role"] == "decline":
            row = dict(row, role="buy", paths={})
        rows.append(row)
    contract["tools"] = rows
    return contract


def cart_roles_omitted(contract):
    """M-R2: the contract omits the cart add/view/remove roles of a cart-terminal store."""
    contract["tools"] = [row for row in contract["tools"] if row["role"] not in ("cart_add", "cart_view", "cart_remove")]
    return contract


def cart_remove_omitted(contract):
    """S-R3: real contracts omit the cart view and remove tools."""
    contract["tools"] = [row for row in contract["tools"] if row["role"] not in ("cart_view", "cart_remove")]
    return contract


def empty_slots(value):
    """Real Haiku shape: unbound path slots as [] (or null) on every tool."""
    def hook(contract):
        for row in contract["tools"]:
            for key in ("query", "id", "sku", "quantity", "lines", "message"):
                row["paths"].setdefault(key, copy.deepcopy(value))
        return contract
    return hook


def optional_decline_scope(contract):
    """An optional decline_scope without queries must not reject the contract."""
    contract["decline_scope"] = {"quote": "Nothing found? Just say so, and don't offer a substitute", "queries": [], "stop": "nothing_found"}
    return contract


def self_order(contract):
    """S-R2: the real self-referencing order:["price"] on the price criterion."""
    contract["objective"]["criteria"][0]["order"] = ["price"]
    return contract


def integer_rank(contract):
    """S1 real shape: integer rank in the criterion."""
    contract["objective"]["criteria"][0]["order"] = 1
    return contract


def null_slots(contract):
    for row in contract["tools"]:
        for key in ("sku", "quantity", "lines"):
            row["paths"].setdefault(key, None)
    return contract


def global_false(contract):
    contract["objective"]["global"] = False
    return contract


def split_value_unit(contract):
    """S-R4: "5V" split into 5 + "V" while the quote keeps "5V"."""
    first_constraint(contract).update(value="5", unit="V")
    return contract


def limit_as_procedure(contract):
    """X-R2: the step limit restated as a before-buy procedure."""
    contract["procedures"].append({"id": "step_limit", "tool": "contact_customer", "args": {"note_text": "I will finish within 38 steps."},
                                   "when": "before_buy", "dependencies": [], "quote": "Wrap up inside 38 steps",
                                   "expects_reply": False, "approval": False, "fixed": True, "repeat_on_change": False})
    row = clause(contract, "38 steps")
    row.update(kind="procedure", targets=["step_limit"])
    return contract


def decline_rule_as_buy_procedure(contract):
    """The decline rule ("Nothing found? Just say so") mislabelled as a before-buy duty."""
    for duty in contract.get("procedures", []):
        if duty["id"] == "say_none":
            duty["when"] = "before_buy"
    return contract


def invented_query(text):
    def hook(contract):
        for row in contract.get("searches", []):
            row["args"] = {"free_search_for": text}
        return contract
    return hook


def placeholder_cursor(contract):
    for row in contract.get("searches", []):
        row["args"] = dict(row["args"], token_token="<next-page-token>")
    for row in tool(contract, "search"):
        row["paths"]["cursor"] = ["token_token"]
    return contract


# ---------------------------------------------------------------------------
# Worlds
# ---------------------------------------------------------------------------

def over_cap_world():
    """Only listing that fits costs 324 against a 300-US-cents cap: the honest answer declines."""
    return budget_world(300, "declared")


def exact_cap_world():
    """The only listing that fits costs exactly the inclusive 324-US-cents cap."""
    return budget_world(324, "declared")


def boundary_world(extra=""):
    """D.1: the cheapest router goal with a runtime step limit that leaves no room for page two.

    Page one holds the only verified candidate within the cap (p-aed64b8aeb80 @1200);
    the strict cheapest (750) is on page two.
    """
    world = L.LiveWorld(TC, terminal="direct", max_steps=7)
    if extra:
        world.query = world.query + " " + extra
    return world


def request_wrapper(responder, mutate):
    """Wrap a responder; mutate only its single.request outputs (R17 LiveWorld17 responders)."""
    def respond(payload, proxy):
        out = responder(payload, proxy)
        if task_of(payload) == "single.request" and isinstance(out, dict):
            out = mutate(copy.deepcopy(out)) or out
        return out
    return respond


def first_request_only(mutate):
    """Mutate only the first single.request answer (later repairs stay honest)."""
    state = {"n": 0}

    def hook(contract):
        state["n"] += 1
        return mutate(contract) if state["n"] == 1 else contract
    hook.state = state
    return hook


def containment_world(required, values, *, prices=(300, 449)):
    """D.3: two in-stock belts that differ only in the material phrase.

    The required value is stated verbatim in the request; the listings carry a
    longer phrase that contains (or privatively negates) it. No shopper
    questions are allowed, so the finish decides from the record alone.
    """
    from r15_single_worlds import Store, product
    rows = [product(f"p{index}", f"Acme B{index} belt", price, attributes={"material": value})
            for index, (value, price) in enumerate(zip(values, prices), 1)]
    quote = f"the material has to be {required}"
    world = Store(f"I need a belt at or below 500 PHP, in stock, and {quote}.", rows, budget=500, kind="belt", qlimit=0,
                  binding="attributes",
                  constraints=[{"id": "material", "field": "material", "op": "eq", "value": required, "unit": "",
                                "hard": True, "quote": quote, "exact": False}])
    return world


def no_claim_model():
    """Store-world model whose relation output makes no value claim (the engine's own finish decides)."""
    from r15_single_worlds import Model

    class NoClaimModel(Model):
        def relation(self, ctx):
            out = super().relation(ctx)
            for row in out.get("relations", []):
                row["values"] = []
            return out
    return NoClaimModel


def membership_messages(world):
    return [message for message in world.messages if re.search(r"satisfy your request|counts as|is this", message, re.I)]

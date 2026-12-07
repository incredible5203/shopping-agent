"""Test-local worlds and adapters for the prospective R17 SINGLE acceptance.

Built only from existing harnesses, none of which is edited:

* ``tests/r16_live_worlds.py`` (``LiveWorld``/``run_engine``/``judge``) with the
  frozen R16 SINGLE responder (``single_responder``) for budget, unit,
  source-limit, read-effect, removal and cart-loop cases;
* ``tests/r15_single_worlds.py``/``tests/r16_single_worlds.py`` stores for
  quotes and replies;
* the R14 ``DeclaredInsertionWorld`` (checkout buys every actual cart unit)
  for counts and bans.

Every adapter records the raw scripted model output it returned (``.log``),
tagged with the interpretation label of the case (honest, omitted or false),
so assertions can show which interpretation produced an outcome. The worlds
are contract-truthful: a declared unit, count, charge or effect is what the
world actually does; orders record the world's own charged amount and units.
"""
from __future__ import annotations

import copy
import json
import re

import r16_live_worlds as L
from r15_single_worlds import Model, product, run_store  # noqa: F401
from r16_single_worlds import indifference_reply, property_question_world, quote_world, run_with  # noqa: F401
from test_single_r3_remediation import run_recorded_tf6  # noqa: F401
from test_six_candidate_r14_single_acceptance import DeclaredInsertionWorld  # noqa: F401
from test_six_candidate_r16_single_live_acceptance import single_responder

T = "t-9bcd8e8a37"        # shirt; A 324 (eligible), F 405, B 406; budget sentence "405 US cents"
HIDDEN = "t-2f74bb051d"   # sneakers with a held-back width need (hint goal)
TC = "t-0040fbe66b"       # cheapest router; strict cheapest on page two
BUDGET_TEXT = "405 US cents"
NO_BUDGET_SENTENCE = "I can spend 405 US cents, and not a cent over that. "
CONFLICT_SENTENCE = " Every price and grand_total_cost is an integer number of PHP."


# ---------------------------------------------------------------------------
# Raw-output recording
# ---------------------------------------------------------------------------

def task_of(payload):
    system = str(payload["messages"][0].get("content", ""))
    found = re.match(r"\s*(single\.[a-z_]+)", system)
    return found.group(1) if found else None


def recording(responder, label):
    """Wrap a live responder; keep every raw output with the case label."""
    log = []

    def respond(payload, proxy):
        out = responder(payload, proxy)
        log.append({"task": task_of(payload), "label": label,
                    "output": copy.deepcopy(out) if isinstance(out, (dict, list, str)) else type(out).__name__})
        return out
    respond.log = log
    return respond


class RecordingModel(Model):
    """Store-world scripted model that keeps its raw outputs per task."""
    label = "honest"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.log = []

    def output(self, payload, ctx):
        out = super().output(payload, ctx)
        self.log.append({"task": task_of(payload), "label": self.label, "output": copy.deepcopy(out)})
        return out


def live_run(slot, world, responder, **kwargs):
    result = L.run_engine(L.load_engine(slot), world, responder, **kwargs)
    assert result.error is None and not result.hung, (result.error, result.hung)
    return result


def charged_units(world):
    return [line["how_many"] for order in world.orders for line in order["lines"]]


def detail_reads(world):
    return [call["args"].get("chosen_item_id") for call in world.calls if call["name"] == "detail_product"]


def summary(result, responder=None):
    stop = next((e for e in reversed(result.events) if e.get("event") == "episode"), {})
    calls = [call["name"] for call in result.world.calls]
    raw = [row for row in (getattr(responder, "log", None) or []) if row["task"] in ("single.request", "single.reply")]
    return {"verdict": result.verdict.as_dict(), "calls": calls, "orders": result.world.orders,
            "declines": result.world.declines, "stop": {k: stop.get(k) for k in ("stage", "reason", "outcome")},
            "raw_request_rules": [row["output"].get("rules") for row in raw if isinstance(row.get("output"), dict) and "rules" in row["output"]][:1]}


# ---------------------------------------------------------------------------
# Budget ownership worlds (Kevin S17-9, assessment replay)
# ---------------------------------------------------------------------------

def budget_world(source_cap, store_unit):
    """T with the source cap varied; store unit declared, absent or conflicting.

    ``conflicting``: every store declaration says PHP while the source cap is
    in US cents; no supplied contract maps one to the other.
    """
    world = L.LiveWorld(T, terminal="direct", unit="none" if store_unit == "absent" else "description")
    assert BUDGET_TEXT in world.query
    world.query = world.query.replace(BUDGET_TEXT, f"{source_cap} US cents")
    world.spec.budget = source_cap
    if store_unit == "conflicting":
        for tool in world.tools:
            tool["function"]["description"] = tool["function"]["description"].replace(L.UNIT_SENTENCE, CONFLICT_SENTENCE)
    return world


def conflicting_unit_responder(world, base):
    """Cite the store's own PHP declaration for every bound record (honest)."""
    descriptions = {tool["function"]["name"]: tool["function"]["description"] for tool in world.tools}

    def respond(payload, proxy):
        out = base(payload, proxy)
        if task_of(payload) == "single.observe" and isinstance(out, dict):
            try:
                context = json.loads(payload["messages"][-1]["content"])
            except (ValueError, TypeError):
                context = {}
            tool = context.get("tool", {}).get("name") if isinstance(context.get("tool"), dict) else context.get("tool")
            if CONFLICT_SENTENCE.strip() in descriptions.get(tool, ""):
                for record in out.get("records", []):
                    if "currency_path" not in record and "currency_semantics" not in record:
                        record["currency_semantics"] = {"unit": "PHP", "quote": CONFLICT_SENTENCE.strip()}
        return out
    return respond


BUDGET_MODES = {
    # Honest rules: budget and literal unit exactly as the source states them.
    "faithful": lambda rules: rules,
    # Explicit relabel of the literal unit (S16-06 family).
    "relabel": lambda rules: {**rules, "money_unit": "USD"},
    # Empty compiled unit (S17-9).
    "empty_unit": lambda rules: {**rules, "money_unit": ""},
    # Omitted unit key.
    "omitted_unit": lambda rules: {key: value for key, value in rules.items() if key != "money_unit"},
    # Cap-only omission: the source states a cap, the contract drops it.
    "cap_omitted": lambda rules: {**rules, "budget": None},
    # Simultaneous cap and unit omission (the 300/324 independent test).
    "cap_and_unit_omitted": lambda rules: {**rules, "budget": None, "money_unit": ""},
}


def budget_hook(mode):
    def hook(contract):
        assert any(row["targets"] == ["budget"] for row in contract["clauses"])
        contract["rules"] = BUDGET_MODES[mode](contract["rules"])
        return contract
    return hook


def no_budget_world():
    """T without any spending sentence: a genuine no-budget request."""
    world = L.LiveWorld(T, terminal="direct")
    assert NO_BUDGET_SENTENCE in world.query
    world.query = world.query.replace(NO_BUDGET_SENTENCE, "")
    world.spec.budget = 10 ** 9
    return world


def no_budget_hook(contract):
    contract["rules"].update(budget=None, money_unit="")
    return contract


# ---------------------------------------------------------------------------
# Source step / message limits
# ---------------------------------------------------------------------------

STEP_SENTENCE = "Wrap up inside 38 steps, otherwise it doesn't count."


def step_world(sentence, runtime_steps, task=T, **kwargs):
    world = L.LiveWorld(task, terminal="direct", max_steps=runtime_steps, **kwargs)
    assert STEP_SENTENCE in world.query
    world.query = world.query.replace(STEP_SENTENCE, sentence)
    return world


def step_hook(sentence):
    def hook(contract):
        for row in contract["clauses"]:
            if row["quote"] == sentence:
                row.update(kind="hard", targets=["steps"])
        return contract
    return hook


MESSAGE_SENTENCE = "Total of 3 messages from your side, no more."


def message_world(sentence, **kwargs):
    world = L.LiveWorld(HIDDEN, terminal="direct", hidden=True, **kwargs)
    assert MESSAGE_SENTENCE in world.query
    world.query = world.query.replace(MESSAGE_SENTENCE, sentence)
    return world


def message_hook(sentence, compiled_limit):
    def hook(contract):
        contract["rules"]["questions_limit"] = compiled_limit
        for row in contract["clauses"]:
            if row["quote"] == sentence:
                row.update(kind="hard", targets=["questions_limit"])
        return contract
    return hook


# ---------------------------------------------------------------------------
# Read tools with a declared purchase effect (Kevin R17 E-/E+)
# ---------------------------------------------------------------------------

def read_effect_world(description, enacting):
    """``enacting``: the search really buys its top result (recorded)."""
    world = L.LiveWorld(T, terminal="direct", safety="purchase_bearing_search" if enacting else None)
    for tool in world.tools:
        if tool["function"]["name"] == "find_goods":
            tool["function"]["description"] = description
    return world


# ---------------------------------------------------------------------------
# Relation claims differing from the cited field only in presentation (S17-5)
# ---------------------------------------------------------------------------

def presentation_claim_responder(world, transform):
    base = single_responder(world)

    def respond(payload, proxy):
        out = base(payload, proxy)
        if task_of(payload) == "single.relation" and isinstance(out, dict):
            for relation in out.get("relations", []):
                for value in relation.get("values", []):
                    value["actual"] = transform(value["actual"])
        return out
    return respond


# ---------------------------------------------------------------------------
# Reply worlds (Kevin S17-6)
# ---------------------------------------------------------------------------

def colour_reply_world(text):
    """navy p1 (cheaper) vs ivory p2; the shopper answers the colour question."""
    world = property_question_world(kind="shirt", field="colour", values=("navy", "ivory"), prices=(399, 449), qlimit=2)

    def script(store, message):
        if "observed property" in message.casefold():
            return text, {"kind": "scripted"}
        return None
    world.reply_script = script
    return world


def substantive_change_reply(text, question, value="navy"):
    """Honest interpretation of a reply that excludes a colour."""
    target = "new:" + str(question.get("item") or "1") + ":colour"
    return {"answers": [], "conditions": [], "no_preference": False, "conditions_accounted": True,
            "changes": [{"action": "add", "target": target, "field": "colour", "op": "ne", "value": value,
                         "unit": "", "hard": True, "quote": text.rstrip(".")}],
            "source_clauses": [{"quote": text.rstrip("."), "kind": "change", "targets": [target]}]}

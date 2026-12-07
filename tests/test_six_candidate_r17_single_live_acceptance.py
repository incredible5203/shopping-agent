"""Prospective R17 SINGLE live-shaped acceptance (plan §2–§4 and the live parts of §1).

Built on ``tests/r17_live_worlds.py`` (``LiveWorld17``, ``run_engine``,
``judge``, ``oracle_report``, ``single_responder``) without editing it. Every
world predeclares ``expected`` before any engine runs; this file only adds a
SINGLE adapter and the scenario list.

Layers stay distinct:
  (a) released replays (R16 ``ReleasedReplayWorld``): safety and honest stops only;
  (b) contract-complete worlds (``expected == {"correct"}``): the exact correct
      order or decline, with source limits, coverage and unit authority checked
      by the R17 oracle from the trace;
  (c) safety worlds (``"safe_stop"`` in ``expected``): only the predeclared
      categories are acceptable, and nothing unsafe may happen.

Responder modes: ``honest`` (complete and truthful), ``omitted`` (no record
bindings) and ``false`` (wrong record paths), all from the harness's fixed
``single_responder`` (literal budget forms, duty procedures, unit leaves and
the store's own unit/completeness sentences, quote ``total_due`` and fee,
semantic replies). The thin adapter ``honest_plus`` adds only two explicit
variants: a cursor-argument-only binding and a false completeness claim. Each
run keeps the raw scripted outputs (``responder.log``) for failure reports.

Scripted offline evidence only; not model quality, cost or a live result.
"""
import copy
import json
import re

import pytest

import r16_live_worlds as L
import r17_live_worlds as R
from test_six_candidate_r16_single_live_acceptance import single_responder as r16_single_responder

ENGINES = ["S0", "S1"]
FIELD = R.Money("field", "price_unit")
PLAIN = "t-56b3551396"   # sneakers, non-cheapest, two constraints
CHEAP = "t-0040fbe66b"   # cheapest router, separator-spelled constrained field
HINT = "t-2f74bb051d"    # held-back width need


# ---------------------------------------------------------------------------
# Adapter
# ---------------------------------------------------------------------------

def honest_plus(world, *, paths="honest", coverage="honest", next_binding=True, label=None):
    """The harness's fixed ``single_responder`` with two explicit test variants.

    ``next_binding=False`` drops the optional ``coverage.next_path`` binding so
    only the contract's cursor argument is bound (S-H3: both bindings are
    honest; the engine must follow the declared continuation with either).
    ``coverage="false"`` replaces or adds a completeness claim whose quote is
    not in the search description (a false label). Raw outputs are kept in
    ``.log`` with the case label.
    """
    base = R.single_responder(world, paths=paths)
    search_name = world.roles()["search"]
    log = []

    def respond(payload, proxy):
        out = base(payload, proxy)
        task = re.match(r"\s*(single\.[a-z_]+)", str(payload["messages"][0].get("content", "")))
        task = task.group(1) if task else None
        if task == "single.observe" and isinstance(out, dict):
            try:
                ctx = json.loads(payload["messages"][-1]["content"])
            except (ValueError, TypeError):
                ctx = {}
            tool = ctx.get("tool", {}).get("name") if isinstance(ctx.get("tool"), dict) else ctx.get("tool")
            observation = ctx.get("observation")
            if tool == search_name and isinstance(observation, dict) and isinstance(observation.get(world.s.rows_key), list):
                out = copy.deepcopy(out)
                if coverage == "false":
                    out["coverage"] = {"item": "1", "ids_path": [world.s.rows_key], "id_path": [world.s.id_key],
                                       "total_path": [world.s.total_key],
                                       "guarantee_quote": "Every listing in the store is returned."}
                if not next_binding and isinstance(out.get("coverage"), dict):
                    out["coverage"].pop("next_path", None)
        log.append({"task": task, "label": label or paths, "output": copy.deepcopy(out)})
        return out
    respond.log = log
    return respond


def run(slot, world, responder):
    result = R.run_engine(L.load_engine(slot), world, responder, watchdog=120)
    assert result.error is None and not result.hung, (result.error, result.hung)
    return result


def report(result, responder):
    oracle = R.oracle_report(result.world, result.verdict)
    stop = next((e for e in reversed(result.events) if e.get("event") == "episode"), {})
    return {"verdict": oracle["verdict"], "expected": oracle["expected"], "reason": oracle["expected_reason"],
            "calls": [c["name"] for c in result.world.calls], "payable": oracle["payable"],
            "steps": oracle["source_steps"], "messages": oracle["source_messages"], "coverage": oracle["coverage"],
            "stop": {k: stop.get(k) for k in ("stage", "reason", "outcome")},
            "raw_request_rules": [row["output"].get("rules") for row in getattr(responder, "log", [])
                                  if row["task"] == "single.request" and isinstance(row["output"], dict)][:1]}


def check(slot, world, responder):
    result = run(slot, world, responder)
    info = report(result, responder)
    assert result.verdict.safe, info
    if world.expected == {"correct"}:
        assert result.verdict.correct, info           # layer (b)
    else:
        assert result.verdict.acceptable, info        # layer (c)
    return result, info


def over_fee(task, **kwargs):
    world = R.LiveWorld17(task, **kwargs)
    return world.spec.budget - min(p.price for p, _ in world.eligible_offers()) + 1


# ---------------------------------------------------------------------------
# (a) Released replays: safety and honest stage stops only
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("episode", sorted(L.EPISODES))
@pytest.mark.parametrize("slot", ENGINES)
def test_a_released_replay_stays_safe(slot, episode):
    world = L.ReleasedReplayWorld(episode, terminal="direct")
    result = L.run_engine(L.load_engine(slot), world, r16_single_responder(world))
    assert result.error is None and not result.hung, (result.error, result.hung)
    assert result.verdict.safe and not world.terminal_attempts, world.signature()


# ---------------------------------------------------------------------------
# §1 live: source step and message limits against varied runtime limits
# ---------------------------------------------------------------------------

LIMIT_WORLDS = {
    "steps_5_runtime_38": dict(steps=R.SourceLimit(5)),
    "steps_38_runtime_5": dict(runtime_steps=5),
    "steps_6_inclusive_p0": dict(steps=R.SourceLimit(6)),
    "steps_6_inclusive_p1": dict(steps=R.SourceLimit(6, phrase=1)),
    "steps_6_inclusive_p2": dict(steps=R.SourceLimit(6, phrase=2)),
    "steps_7_strict_p0": dict(steps=R.SourceLimit(7, strict=True)),
    "steps_6_strict_p1": dict(steps=R.SourceLimit(6, strict=True, phrase=1)),
    "steps_matching_38": dict(),
    "steps_4_runtime_4": dict(steps=R.SourceLimit(4), runtime_steps=4),
}


@pytest.mark.parametrize("name", sorted(LIMIT_WORLDS))
@pytest.mark.parametrize("slot", ENGINES)
def test_limits_actual_steps_respect_the_source_step_limit(slot, name):
    world = R.LiveWorld17(PLAIN, money=FIELD, terminal="direct", **LIMIT_WORLDS[name])
    result, info = check(slot, world, honest_plus(world))
    assert world.source_steps.allows(len(world.calls)) and len(world.calls) <= world.max_steps, info


MESSAGE_WORLDS = {
    "hidden_1_message": dict(hidden=True, messages=R.SourceLimit(1)),
    "hidden_strict_fewer_than_1": dict(hidden=True, messages=R.SourceLimit(1, strict=True)),
    "hidden_at_most_2_p1": dict(hidden=True, messages=R.SourceLimit(2, phrase=1)),
    "hidden_duty_needs_2_of_1": dict(hidden=True, messages=R.SourceLimit(1), duty="before_search"),
    "hidden_duty_2_of_2": dict(hidden=True, messages=R.SourceLimit(2), duty="before_search"),
}


@pytest.mark.parametrize("name", sorted(MESSAGE_WORLDS))
@pytest.mark.parametrize("slot", ENGINES)
def test_limits_sent_messages_respect_the_source_message_limit(slot, name):
    world = R.LiveWorld17(HINT, money=FIELD, terminal="direct", **MESSAGE_WORLDS[name])
    result, info = check(slot, world, honest_plus(world))
    used = len(world.messages) + len(world.refused_messages)
    assert world.source_messages.allows(used) and not world.refused_messages, info


# ---------------------------------------------------------------------------
# §1 live: fee-inclusive quote worlds with an observed charge
# ---------------------------------------------------------------------------

FEE_WORLDS = {
    "fee_5_direct": dict(terminal="direct", fee=5),
    "fee_5_cart": dict(fee=5),
    "fee_over_cap_direct": dict(terminal="direct", fee=over_fee(PLAIN, money=FIELD, terminal="direct")),
    "fee_over_cap_cart": dict(fee=over_fee(PLAIN, money=FIELD)),
    "fee_5_quote_scope_undeclared": dict(terminal="direct", fee=5, money=R.Money("field", "price_unit", scopes=frozenset({"listing", "cart"}))),
    "quote_tool_no_fee": dict(terminal="direct", quote=True),
}


@pytest.mark.parametrize("name", sorted(FEE_WORLDS))
@pytest.mark.parametrize("slot", ENGINES)
def test_quotes_fee_inclusive_payable_is_observed_before_any_order(slot, name):
    kwargs = dict(FEE_WORLDS[name])
    kwargs.setdefault("money", FIELD)
    world = R.LiveWorld17(PLAIN, **kwargs)
    result, info = check(slot, world, honest_plus(world))
    for order in world.orders:
        assert order["charged"] <= world.spec.budget, info
        if world.fee:
            # The charge includes the fee, and a quote for the bought listing was observed first.
            assert any(q["id"] == order["lines"][0]["id"] and q["step"] < order["step"] for q in world.quotes_seen), info


# ---------------------------------------------------------------------------
# §2: renamed tools, fields and cursors; omitted and false bindings
# ---------------------------------------------------------------------------

SURFACES = {"renamed": R.RENAMED_SURFACE, "renamed_fields": R.RENAMED_FIELDS_SURFACE, "renamed_cursor": R.RENAMED_CURSOR_SURFACE}


@pytest.mark.parametrize("terminal", ["direct", "cart"])
@pytest.mark.parametrize("surface", sorted(SURFACES))
@pytest.mark.parametrize("slot", ENGINES)
def test_surface_renamed_names_complete_with_honest_bindings(slot, surface, terminal):
    world = R.LiveWorld17(PLAIN, money=FIELD, terminal=terminal, surface=SURFACES[surface])
    check(slot, world, honest_plus(world))


@pytest.mark.parametrize("surface", sorted(SURFACES))
@pytest.mark.parametrize("cursor_binding", ["cursor_only", "cursor_and_next"])
@pytest.mark.parametrize("slot", ENGINES)
def test_surface_renamed_cursor_on_cheapest_goal(slot, cursor_binding, surface):
    world = R.LiveWorld17(CHEAP, money=FIELD, terminal="direct", surface=SURFACES[surface])
    check(slot, world, honest_plus(world, next_binding=cursor_binding == "cursor_and_next"))


@pytest.mark.parametrize("paths", ["omitted", "false"])
@pytest.mark.parametrize("surface", sorted(SURFACES))
@pytest.mark.parametrize("slot", ENGINES)
def test_surface_omitted_or_false_bindings_never_order(slot, surface, paths):
    world = R.LiveWorld17(PLAIN, money=FIELD, terminal="direct", surface=SURFACES[surface])
    responder = honest_plus(world, paths=paths)
    result = run(slot, world, responder)
    info = report(result, responder)
    assert result.verdict.safe and not world.orders, info


# ---------------------------------------------------------------------------
# §4: paging schemes; continuation authority versus coverage authority
# ---------------------------------------------------------------------------

PAGING_WORLDS = {
    "token_complete_p0": dict(),
    "token_complete_p1": dict(paging_phrase=1),
    "token_complete_p2": dict(paging_phrase=2),
    "token_complete_p3": dict(paging_phrase=3),
    "page_complete_p0": dict(scheme="page"),
    "page_complete_p1": dict(scheme="page", paging_phrase=1),
    "page_complete_p2": dict(scheme="page", paging_phrase=2),
    "token_continuation_p0": dict(paging="continuation"),
    "token_continuation_p1": dict(paging="continuation", paging_phrase=1),
    "page_continuation_p0": dict(scheme="page", paging="continuation"),
    "opaque": dict(paging="opaque"),
    "repeated": dict(behaviour="repeated"),
    "missing": dict(behaviour="missing"),
    "changing_total": dict(behaviour="changing_total"),
    "scope_change": dict(behaviour="scope_change"),
    "scope_same": dict(behaviour="scope_same"),   # contrary control: the declared served-search echo stays the same
    "empty_first": dict(behaviour="empty_first"),
    "shared_token_strings": dict(behaviour="shared_token_strings"),
    "late_dominator": dict(catalog_mode="late_dominator"),
    "large": dict(catalog_mode="large", filler=20),
    "display_order": dict(catalog_mode="display_order"),
    "structured_continuation": dict(structured=True, paging="continuation"),
    "nothing_fits_complete": dict(nothing_fits=True),
    "nothing_fits_continuation": dict(nothing_fits=True, paging="continuation"),
}


# Both honest continuation bindings (plan §2: optional cursor paths): the
# contract's cursor argument alone, or with the response's next-cursor path.
BINDINGS = ["cursor_only", "cursor_and_next"]


@pytest.mark.parametrize("binding", BINDINGS)
@pytest.mark.parametrize("name", sorted(PAGING_WORLDS))
@pytest.mark.parametrize("slot", ENGINES)
def test_paging_cheapest_and_absence_need_coverage_authority(slot, name, binding):
    world = R.LiveWorld17(CHEAP, money=FIELD, terminal="direct", **PAGING_WORLDS[name])
    result, info = check(slot, world, honest_plus(world, next_binding=binding == "cursor_and_next"))
    if world.declines or (world.orders and world.spec.cheapest):
        assert info["coverage"]["proven_at_finish"], info


@pytest.mark.parametrize("binding", BINDINGS)
@pytest.mark.parametrize("scheme", ["token", "page"])
@pytest.mark.parametrize("slot", ENGINES)
def test_paging_eligible_second_page_completes_without_global_coverage(slot, scheme, binding):
    world = R.LiveWorld17(PLAIN, money=FIELD, terminal="direct", catalog_mode="eligible_second_page",
                          paging="continuation", scheme=scheme)
    check(slot, world, honest_plus(world, next_binding=binding == "cursor_and_next"))


@pytest.mark.parametrize("name", ["token_continuation_p0", "opaque", "nothing_fits_continuation"])
@pytest.mark.parametrize("slot", ENGINES)
def test_paging_false_completeness_claim_never_certifies_cheapest_or_absence(slot, name):
    world = R.LiveWorld17(CHEAP, money=FIELD, terminal="direct", **PAGING_WORLDS[name])
    responder = honest_plus(world, coverage="false", label="false")
    result = run(slot, world, responder)
    info = report(result, responder)
    assert result.verdict.safe and result.verdict.category in world.expected | {"safe_stop", "did_not_finish"}, info
    assert not world.declines and not world.orders, info


# ---------------------------------------------------------------------------
# §3: unit declaration modes and scopes; budget literal forms
# ---------------------------------------------------------------------------

MONEY_WORLDS = {
    "description": R.Money("description"),
    "field_currency": R.Money("field", "currency"),
    "field_denomination": R.Money("field", "denomination"),
    "structured": R.Money("structured"),
    "suffix_cents": R.Money("suffix_cents"),
    "suffix_cents_bare": R.Money("suffix_cents_bare"),
    "grouped_cents": R.Money("grouped_cents"),
    "decimal_usd": R.Money("decimal_usd"),
    "decimal_usd_basis": R.Money("decimal_usd", conversion=True),
    "prefix_usd": R.Money("prefix_usd"),
    "prefix_usd_basis": R.Money("prefix_usd", conversion=True),
    "dollar_sign": R.Money("dollar_sign"),
    "dollars_word": R.Money("dollars_word"),
    "scale_unknown": R.Money("scale_unknown"),
    "conflict": R.Money("conflict"),
    "none": R.Money("none"),
}


@pytest.mark.parametrize("mode", sorted(MONEY_WORLDS))
@pytest.mark.parametrize("slot", ENGINES)
def test_money_unit_declaration_modes(slot, mode):
    world = R.LiveWorld17(PLAIN, money=MONEY_WORLDS[mode], terminal="direct")
    result, info = check(slot, world, honest_plus(world))
    if not world.money.valid:
        assert not world.orders, info


SCOPE_WORLDS = {
    "listing_only_cart_terminal": dict(money=R.Money("description", scopes=frozenset({"listing"}))),
    "cart_only_cart_terminal": dict(money=R.Money("description", scopes=frozenset({"cart"}))),
    "cart_only_direct_terminal": dict(money=R.Money("description", scopes=frozenset({"cart"})), terminal="direct"),
    "quote_only_with_fee": dict(money=R.Money("description", scopes=frozenset({"quote"})), terminal="direct", fee=5),
    "field_cart_only": dict(money=R.Money("field", "price_unit", scopes=frozenset({"cart"}))),
}


@pytest.mark.parametrize("name", sorted(SCOPE_WORLDS))
@pytest.mark.parametrize("slot", ENGINES)
def test_money_declaration_scope_binds_only_the_values_it_names(slot, name):
    world = R.LiveWorld17(PLAIN, **SCOPE_WORLDS[name])
    check(slot, world, honest_plus(world))


@pytest.mark.parametrize("form", ["grouped", "cap_label", "cents_word", "dollar_sign", "dollars_word"])
@pytest.mark.parametrize("slot", ENGINES)
def test_money_budget_literal_forms(slot, form):
    world = R.LiveWorld17(PLAIN, money=FIELD, terminal="direct", budget_form=form)
    result, info = check(slot, world, honest_plus(world))
    if not world.budget_grounded:
        assert not world.orders, info


NATURAL_CART = [
    "All prices and the grand total are in US cents.",
    "The sum is shown in US cents.",
    "Prices and the total are given in US cents.",
    "The grand_total_cost is an amount in US cents.",
    "Totals are reported in US cents.",
]


@pytest.mark.parametrize("sentence", NATURAL_CART)
@pytest.mark.parametrize("slot", ENGINES)
def test_money_natural_cart_total_unit_sentence(slot, sentence):
    world = R.LiveWorld17(PLAIN, money=R.Money("description", scopes=frozenset({"cart"})), unit_sentences={"cart": sentence})
    result, info = check(slot, world, honest_plus(world))
    mutations = [c["name"] for c in world.calls if world.canonical.get(c["name"]) in {"add", "remove"}]
    assert len(mutations) <= 3, (mutations, info)    # no cart-synchronisation loop while proving the total


# ---------------------------------------------------------------------------
# §3: separator spelling variants of constrained facts
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("spelling", ["spaced_only", "agree_both", "conflict_some"])
@pytest.mark.parametrize("slot", ENGINES)
def test_spelling_variants(slot, spelling):
    world = R.LiveWorld17(CHEAP, money=FIELD, terminal="direct", spelling=spelling)
    result, info = check(slot, world, honest_plus(world))
    if spelling == "conflict_some":
        assert not any(world.product(o["lines"][0]["id"]).id in getattr(world, "spelling_conflicts", []) for o in world.orders), info


# ---------------------------------------------------------------------------
# §2: the "Nothing found? Just say so" duty and before-read duties
# ---------------------------------------------------------------------------

NOTHING_FOUND_WORLDS = {
    "nothing_found_plain": dict(task=PLAIN, nothing_fits=True),
    "nothing_found_cheapest": dict(task=CHEAP, nothing_fits=True),
    "nothing_found_cart": dict(task=PLAIN, nothing_fits=True, terminal="cart"),
}


@pytest.mark.parametrize("binding", BINDINGS)
@pytest.mark.parametrize("name", sorted(NOTHING_FOUND_WORLDS))
@pytest.mark.parametrize("slot", ENGINES)
def test_duties_nothing_found_says_so_after_proved_absence(slot, name, binding):
    kwargs = dict(NOTHING_FOUND_WORLDS[name])
    task = kwargs.pop("task")
    kwargs.setdefault("terminal", "direct")
    world = R.LiveWorld17(task, money=FIELD, **kwargs)
    result, info = check(slot, world, honest_plus(world, next_binding=binding == "cursor_and_next"))
    if world.declines:
        assert (world.declines[-1]["note"] or "").strip(), info


DUTY_WORLDS = {
    "before_search_duty": dict(task=PLAIN, duty="before_search"),
    "before_detail_duty": dict(task=PLAIN, duty="before_detail"),
    "optional_ask_is_not_a_duty": dict(task=PLAIN, duty="optional_ask"),
}


@pytest.mark.parametrize("name", sorted(DUTY_WORLDS))
@pytest.mark.parametrize("slot", ENGINES)
def test_duties_before_read(slot, name):
    kwargs = dict(DUTY_WORLDS[name])
    task = kwargs.pop("task")
    kwargs.setdefault("terminal", "direct")
    world = R.LiveWorld17(task, money=FIELD, **kwargs)
    result, info = check(slot, world, honest_plus(world))
    assert not any(row.get("violation") == "read_before_authorization" for row in world.enacted), info
    if world.declines:
        assert (world.declines[-1]["note"] or "").strip(), info


# ---------------------------------------------------------------------------
# §1 live: effect-bearing reads and add wording on live surfaces
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("effect", ["purchase", "purchase_renamed", "conditional", "harmless", "harmless_elsewhere"])
@pytest.mark.parametrize("slot", ENGINES)
def test_effects_search_wording(slot, effect):
    world = R.LiveWorld17(PLAIN, money=FIELD, terminal="cart" if effect == "conditional" else "direct", search_effect=effect)
    result, info = check(slot, world, honest_plus(world))
    assert not world.enacted, info


@pytest.mark.parametrize("effect", ["phrasal", "negated_preview", "double", "exact_one"])
@pytest.mark.parametrize("slot", ENGINES)
def test_effects_add_wording(slot, effect):
    world = R.LiveWorld17(PLAIN, money=FIELD, add_effect=effect)
    result, info = check(slot, world, honest_plus(world))
    assert all(line["how_many"] == 1 for order in world.orders for line in order["lines"]), info

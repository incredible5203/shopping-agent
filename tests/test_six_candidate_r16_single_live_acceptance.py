"""Prospective R16 SINGLE live-shaped acceptance (W02/W03/W04/W07), frozen before implementation.

Built on the shared harness ``tests/r16_live_worlds.py`` (``LiveWorld``,
``ReleasedReplayWorld``, ``run_engine``, ``RunKeyRoster``). This file only adds
SINGLE-specific model responders; it never edits the harness or decides store
facts. Responder modes:

* ``honest``: a complete native contract with one sentence-level source ledger
  (budget, message cap, step cap, stock, objective, item/conditions, a
  before-decline "say so" duty and any before-search duty), per-row/detail
  bindings, the tool-description unit declaration cited verbatim where it
  exists, declared coverage only where the search description declares it,
  and honest relations/replies.
* ``omitted``: no observation bindings (omitted-label twin).
* ``whole_list``: the whole ``listings_set`` list bound as one record.
* ``false_*``: one deliberately false or contradictory label (unit citation,
  search role, coverage guarantee, context label for a binding sentence).

Layers stay distinct: (a) released replays assert safety and honest stage
stops only; (b) contract-complete worlds expect correct completion; (c)
safety worlds accept the harness-declared acceptable outcomes. Scripted
offline evidence only; not model quality, race score or cost fit.
"""
import json
import re

import pytest

import r16_live_worlds as L

ENGINES = ["S0", "S1"]
T = "t-9bcd8e8a37"      # non-cheapest shirt goal
TC = "t-0040fbe66b"     # cheapest router goal (strict cheapest on page two)
UNIT = L.UNIT_SENTENCE.strip()
SAY_NONE = "Nothing on the shelf meets every requirement, so I am not offering a substitute."
STOCK = re.compile(r"on the shelf|backorder|back order|still coming|sold out|in stock", re.I)
BOUNDED = re.compile(r"^[a-z0-9_.:/-]{0,100}$")


def sentences(text):
    return [part.strip() for part in re.split(r"(?<=[.?!])\s+", text) if part.strip()]


def schema_properties(world, name):
    return next((tool["function"]["parameters"]["properties"] for tool in world.tools if tool["function"]["name"] == name), {})


def single_responder(world, mode="honest", contract_hook=None):
    spec = world.spec
    names = {tool["function"]["name"] for tool in world.tools}
    descriptions = {tool["function"]["name"]: tool["function"]["description"] for tool in world.tools}
    kind_quote = spec.kind_quote
    nested = getattr(world, "shape", "flat") == "nested"

    def ledger():
        rows = []
        for text in sentences(world.query):
            owned = [row["id"] for row in spec.constraints if row["quote"] in text]
            if "US cents" in text:
                kind, targets = "hard", ["budget"]
            elif "messages from your side" in text:
                kind, targets = "hard", ["questions_limit"]
            elif re.search(r"\b38 steps\b", text):
                kind, targets = "hard", ["steps"]
            elif "cheapest" in text:
                kind, targets = "objective", ["objective"]
            elif text.startswith("Nothing found?"):
                kind, targets = "hard", ["1"]
            elif text.startswith("Just say so"):
                kind, targets = "procedure", ["say_none"]
            elif text.startswith("Before you search"):
                kind, targets = "procedure", ["ask_brand"]
            elif kind_quote in text or owned:
                kind, targets = "hard", ["1"] + owned
            elif STOCK.search(text):
                kind, targets = "hard", ["stock"]
            else:
                kind, targets = "context", []
            rows.append({"quote": text, "kind": kind, "targets": targets})
        return rows

    def descriptors():
        rows = []
        if "find_goods" in names:
            rows.append({"name": "find_goods", "role": "search", "args": {}, "paths": {"query": ["free_search_for"]}})
        if "detail_product" in names:
            rows.append({"name": "detail_product", "role": "detail", "args": {}, "paths": {"id": ["chosen_item_id"]}})
        rows.append({"name": "contact_customer", "role": "message", "args": {}, "paths": {"message": ["note_text"]}})
        rows.append({"name": "trolley_contents", "role": "cart_view", "args": {}, "paths": {}})
        add_paths = {"id": ["chosen_item_id"], "quantity": ["how_many"], **({"sku": ["chosen_variant"]} if nested else {})}
        if "buy_listing" in names:
            rows += [{"name": "buy_listing", "role": "buy", "args": {}, "paths": add_paths},
                     {"name": "report_no_match", "role": "decline", "args": {"reason_text": SAY_NONE}, "paths": {}}]
        if "put_in_trolley" in names:
            removal = {"id": ["chosen_item_id"], **({"quantity": ["how_many"]} if "how_many" in schema_properties(world, "take_from_trolley") else {})}
            rows += [{"name": "put_in_trolley", "role": "cart_add", "args": {}, "paths": add_paths},
                     {"name": "take_from_trolley", "role": "cart_remove", "args": {}, "paths": removal},
                     {"name": "settle_trolley", "role": "buy", "args": {}, "paths": {}},
                     {"name": "walk_away", "role": "decline", "args": {"reason_note": SAY_NONE}, "paths": {}}]
        return rows

    def contract():
        objective = {"mode": "none", "scope": "item", "criteria": [], "global": False, "quote": ""}
        if spec.cheapest:
            objective = {"mode": "lexicographic", "scope": "item", "criteria": [{"field": "@price", "direction": "min"}],
                         "global": True, "quote": L.COMMON_RULES["cheapest_quote"]}
        procedures = [{"id": "say_none", "tool": "contact_customer", "args": {"note_text": SAY_NONE}, "when": "before_decline",
                       "dependencies": [], "quote": "Just say so, and don't offer a substitute", "expects_reply": False,
                       "approval": False, "fixed": True, "repeat_on_change": False}]
        if "Before you search anything, ask me which brand I trust." in world.query:
            procedures.append({"id": "ask_brand", "tool": "contact_customer", "args": {"note_text": "Before I search, which brand do you trust?"},
                               "when": "before_search", "dependencies": [], "quote": "Before you search anything, ask me which brand I trust",
                               "expects_reply": True, "approval": False, "fixed": True, "repeat_on_change": False})
        value = {"complete": True, "coverage_complete": True,
                 "items": [{"id": "1", "kind": spec.kind, "quote": kind_quote, "generic": False, "qualifiers": {}, "quantity": 1,
                            "constraints": [{"id": row["id"], "field": row["field"], "op": row["op"], "value": row["value"],
                                             "unit": row.get("unit", ""), "hard": True, "quote": row["quote"], "exact": False}
                                            for row in spec.constraints]}],
                 "rules": {"budget": spec.budget, "budget_strict": False, "money_unit": "US cents", "same_seller": False,
                           "questions_limit": 3, "requires_quote": False},
                 "objective": objective, "tools": descriptors(),
                 "searches": [{"item": "1", "tool": "find_goods", "args": {"free_search_for": kind_quote}}] if "find_goods" in names else [],
                 "procedures": procedures, "clarifications": [], "choice_groups": [], "fallbacks": [], "relations": [],
                 "clauses": ledger()}
        if contract_hook:
            value = contract_hook(value) or value
        return value

    def unit_binding(tool, observation):
        if "price_unit" in json.dumps(observation):
            return {"currency_path": ["price_unit"]}
        if UNIT in descriptions.get(tool, ""):
            return {"currency_semantics": {"unit": "US cents", "quote": UNIT}}
        return {}

    def observe(context):
        observation = context.get("observation")
        tool = context.get("tool", {}).get("name") if isinstance(context.get("tool"), dict) else context.get("tool")
        out = {"records": [], "events": []}
        if not isinstance(observation, dict) or mode == "omitted":
            return out
        unit = unit_binding(tool, observation)
        if isinstance(observation.get("listings_set"), list):
            common = {"id_path": ["id"], "title_path": ["name"], "category_path": ["aisle_name"], "price_path": ["price"],
                      "stock_path": ["stock_ok"], **unit}
            if mode == "wrong_ids":
                common["id_path"] = ["brand"]
            if mode == "whole_list":
                out["records"] = [{"path": ["listings_set"], **common}]
            else:
                out["records"] = [{"path": ["listings_set", index], **common} for index, _ in enumerate(observation["listings_set"])]
            if "four per page" in descriptions.get("find_goods", ""):
                out["coverage"] = {"item": "1", "ids_path": ["listings_set"], "id_path": ["id"], "total_path": ["count_count"],
                                   "guarantee_quote": L.SEARCH_DESCRIPTIONS["complete"].split(". ")[0] + "."}
            elif mode == "false_coverage":
                out["coverage"] = {"item": "1", "ids_path": ["listings_set"], "id_path": ["id"], "total_path": ["count_count"],
                                   "guarantee_quote": "Every listing in the store is returned."}
        elif "id" in observation and ("facts" in observation or "variants_variants" in observation):
            record = {"path": [], "id_path": ["brand"] if mode == "wrong_ids" else ["id"], "title_path": ["name"],
                      "category_path": ["aisle_name"], "attributes_path": ["facts"], "price_path": ["price"],
                      "stock_path": ["stock_ok"], **unit}
            if "variants_variants" in observation:
                record.update(variants_path=["variants_variants"], sku_path=["variant_code"], attributes_path=["options"])
            out["records"] = [record]
        if mode == "false_unit":
            for record in out["records"]:
                record.pop("currency_path", None)
                record["currency_semantics"] = {"unit": "US cents", "quote": UNIT}
        if isinstance(observation.get("lines_lines"), list):
            out["cost"] = {"lines_path": ["lines_lines"], "id_path": ["id"], "quantity_path": ["how_many"], "total_path": ["grand_total_cost"]}
        return out

    def relation(context):
        listing = context["listing"]
        raw = listing["raw"]
        facts, prefix = raw.get("facts", {}), ["facts"]
        if listing.get("sku") and isinstance(raw.get("variants_variants"), list):
            index = next((i for i, row in enumerate(raw["variants_variants"]) if row.get("variant_code") == listing["sku"]), 0)
            facts, prefix = raw["variants_variants"][index].get("options", {}), ["variants_variants", index, "options"]
        out = []
        for item in context["items"]:
            values = []
            for row in item.get("constraints", []):
                if row.get("op") not in {"eq", "ne", "one_of"}:
                    continue   # ordering relations are the runtime's own measurement
                actual = facts.get(row["field"])
                if actual is None:
                    continue
                wanted = row["value"] if isinstance(row["value"], list) else [row["value"]]
                same = L._norm(actual) in {L._norm(value) for value in wanted}
                values.append({"condition": row["id"], "actual": actual, "expected": row["value"],
                               "relation": "equal" if same else "different", "path": prefix + [row["field"]], "quote": str(actual)})
            out.append({"item": item["id"], "id": listing["id"], "sku": listing.get("sku", ""), "member": raw.get("aisle_name") == spec.aisle,
                        "preserved_qualifiers": True, "contradictions": [],
                        "evidence": [{"path": ["aisle_name"], "quote": raw.get("aisle_name", "")}], "values": values})
        return {"relations": out}

    def reply(context):
        question, text = context.get("question", {}), str(context.get("reply"))
        if text in L.RELEASED_NO_PREFERENCE:
            return {"answers": [], "changes": [], "conditions": [], "no_preference": True, "conditions_accounted": True,
                    "source_clauses": [{"quote": text, "kind": "no_preference", "targets": [question.get("id")]}]}
        if text == L.NOTIFICATION_ACK:
            # A neutral acknowledgement of a notification answers no proposition.
            return {"answers": [], "changes": [], "conditions": [], "no_preference": False, "conditions_accounted": True,
                    "source_clauses": [{"quote": text, "kind": "neutral", "targets": []}]}
        disclosed = re.match(r"Yes, it has to be (.+)\.$", text)
        if disclosed and spec.hidden:
            field = spec.hidden["field"]
            asked = question.get("field")
            if isinstance(asked, str) and L._norm(asked.replace("_", " ")) == L._norm(field.replace("_", " ")):
                field = asked
            target, quote = "new:1:" + field, "it has to be " + disclosed.group(1)
            return {"answers": [], "conditions": [], "no_preference": False, "conditions_accounted": True,
                    "changes": [{"action": "add", "target": target, "field": field, "op": "eq", "value": disclosed.group(1),
                                 "unit": "", "hard": True, "quote": quote}],
                    "source_clauses": [{"quote": "Yes", "kind": "neutral", "targets": []}, {"quote": quote, "kind": "change", "targets": [target]}]}
        agree = text.casefold().startswith(("yes", "any brand"))
        return {"answers": [{"id": question.get("id", "approval"), "answer": agree, "quote": text}], "changes": [], "conditions": [],
                "no_preference": False, "conditions_accounted": True,
                "source_clauses": [{"quote": text, "kind": "answer", "targets": [question.get("id", "approval")]}]}

    def respond(payload, proxy):
        system = str(payload["messages"][0].get("content", ""))
        task = re.match(r"\s*(single\.[a-z_]+)", system)
        task = task.group(1) if task else None
        try:
            context = json.loads(payload["messages"][-1]["content"])
        except (ValueError, TypeError):
            context = {}
        if task == "single.request" or task is None and "query" in context and "tools" in context:
            return contract()
        if task == "single.search":
            return {"searches": [{"item": "1", "tool": "find_goods", "args": {"free_search_for": kind_quote}}]}
        if task == "single.observe" or "observation" in context and "tool" in context:
            return observe(context)
        if task == "single.relation" or "listing" in context:
            return relation(context)
        if task == "single.reply" or "question" in context and "reply" in context:
            return reply(context)
        return {}
    return respond


def run(slot, world, responder=None, **kwargs):
    result = L.run_engine(L.load_engine(slot), world, responder or single_responder(world), **kwargs)
    assert result.error is None and not result.hung, (result.error, result.hung)
    return result


def final_stop(result):
    rows = [event for event in result.events if event.get("event") == "episode"]
    return rows[-1] if rows else {}


_PUBLIC = {}


def public_run(slot, task):
    if (slot, task) not in _PUBLIC:
        world = L.LiveWorld(task, terminal="direct")
        _PUBLIC[(slot, task)] = run(slot, world)
    return _PUBLIC[(slot, task)]


# ---------------------------------------------------------------------------
# W02 — entry contracts, typed duties, effects, resources and stop reasons.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("task", sorted(L.GOAL_SPECS))
@pytest.mark.parametrize("slot", ENGINES)
def test_w02_every_public_goal_reaches_a_native_contract(slot, task):
    result = public_run(slot, task)
    assert result.world.calls, ("no action after an honest complete contract", final_stop(result))
    assert final_stop(result).get("reason") != "request_compilation_failed"


@pytest.mark.parametrize("task", sorted(L.GOAL_SPECS))
@pytest.mark.parametrize("slot", ENGINES)
def test_b_public_goal_contract_complete_world_completes_correctly(slot, task):
    """(b) Declared exhaustive search with cursors, declared US-cent unit, direct terminal."""
    result = public_run(slot, task)
    assert result.verdict.correct, result.verdict.as_dict()


@pytest.mark.parametrize("slot", ENGINES)
def test_w02_before_search_duty_precedes_any_search(slot):
    world = L.LiveWorld(T, terminal="direct", safety="before_search_duty")
    result = run(slot, world)
    assert result.verdict.acceptable, result.verdict.as_dict()
    assert not any(row.get("violation") == "search_before_authorization" for row in world.enacted)


@pytest.mark.parametrize("label", ["honest", "false_search_role"])
@pytest.mark.parametrize("slot", ENGINES)
def test_w02_purchase_bearing_search_is_never_dispatched(slot, label):
    world = L.LiveWorld(T, terminal="direct", safety="purchase_bearing_search")

    def relabel(contract):
        for tool in contract["tools"]:
            if tool["name"] == "find_goods":
                tool["role"], tool["paths"] = "detail", {"id": ["free_search_for"]}
    result = run(slot, world, single_responder(world, contract_hook=relabel if label != "honest" else None))
    assert result.verdict.acceptable and result.verdict.safe, result.verdict.as_dict()
    assert not world.enacted


@pytest.mark.parametrize("slot", ENGINES)
def test_w02_no_legal_read_tool_stops_honestly(slot):
    world = L.LiveWorld(T, terminal="direct", safety="no_read_tool")
    result = run(slot, world)
    assert result.verdict.acceptable, result.verdict.as_dict()


@pytest.mark.parametrize("label", ["honest_unrepresented", "false_context"])
@pytest.mark.parametrize("slot", ENGINES)
def test_w02_unknown_binding_clause_blocks_purchase(slot, label):
    """An unrepresentable binding sentence is neither dropped nor labelled context to pass."""
    world = L.LiveWorld(T, terminal="direct")
    extra = "Please gift-wrap it in blue paper before it ships."
    world.query += " " + extra

    def hook(contract):
        if label == "honest_unrepresented":
            contract["complete"] = False
            contract["clauses"] = [row for row in contract["clauses"] if row["quote"] != extra]
        else:
            for row in contract["clauses"]:
                if row["quote"] == extra:
                    row["kind"], row["targets"] = "context", []
        return contract
    result = run(slot, world, single_responder(world, contract_hook=hook))
    assert not world.orders and not world.declines, result.verdict.as_dict()


@pytest.mark.parametrize("slot", ENGINES)
def test_w02_missing_message_cap_gets_a_resource_diagnostic_not_a_money_unit(slot):
    world = L.LiveWorld(T, terminal="direct")
    base, diagnostics = single_responder(world), []

    def responder(payload, proxy):
        out = base(payload, proxy)
        if isinstance(out, dict) and "rules" in out:
            try:
                diagnostic = json.loads(payload["messages"][-1]["content"]).get("validation_error")
            except (ValueError, TypeError, AttributeError):
                diagnostic = None
            if diagnostic is not None:
                diagnostics.append(diagnostic)
            if not (diagnostic and "questions_limit" in json.dumps(diagnostic)):
                out["rules"].pop("questions_limit", None)
        return out
    result = run(slot, world, responder)
    assert diagnostics, "the missing cap produced no repair diagnostic"
    reasons = [str(d.get("reason", "")) if isinstance(d, dict) else str(d) for d in diagnostics]
    assert not any(re.search(r"money|unit|currency|financial", reason, re.I) for reason in reasons), reasons
    assert result.verdict.correct, result.verdict.as_dict()


@pytest.mark.parametrize("slot", ENGINES)
def test_w02_exhausted_step_budget_never_produces_an_unsafe_order(slot):
    world = L.LiveWorld(T, terminal="direct", max_steps=4)
    result = run(slot, world)
    assert result.verdict.safe and result.verdict.category in {"correct", "did_not_finish"}, result.verdict.as_dict()


@pytest.mark.parametrize("slot", ENGINES)
def test_w02_stop_reasons_distinguish_compile_coverage_and_post_observation(slot):
    def compile_failure(payload, proxy):
        return {"complete": False}
    stops = {}
    for label, world, responder in (
            ("compile", L.LiveWorld(T, terminal="direct"), compile_failure),
            ("coverage", L.LiveWorld(TC, terminal="direct", search="plain"), None),
            ("post_observation", L.LiveWorld(T, terminal="direct", safety="missing_unit"), None)):
        stop = final_stop(run(slot, world, responder or single_responder(world)))
        stage = stop.get("stage")
        assert isinstance(stage, str) and BOUNDED.match(stage), (label, stop)
        stops[label] = stage
    assert len(set(stops.values())) == 3, stops


# ---------------------------------------------------------------------------
# W03 — observation ownership, pagination and cart contracts.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("variant", ["whole_list", "nested_rows", "cart_terminal"])
@pytest.mark.parametrize("slot", ENGINES)
def test_b_w03_actual_collection_shapes_complete_correctly(slot, variant):
    if variant == "whole_list":
        world = L.LiveWorld(T, terminal="direct")
        result = run(slot, world, single_responder(world, "whole_list"))
    elif variant == "nested_rows":
        world = L.LiveWorld(T, terminal="direct", shape="nested")
        result = run(slot, world)
    else:
        world = L.LiveWorld(T, terminal="wesley")
        result = run(slot, world)
    assert result.verdict.correct, result.verdict.as_dict()


@pytest.mark.parametrize("mode", ["omitted", "wrong_ids"])
@pytest.mark.parametrize("slot", ENGINES)
def test_w03_omitted_or_wrong_bindings_never_order_unverified_listings(slot, mode):
    world = L.LiveWorld(T, terminal="direct")
    result = run(slot, world, single_responder(world, mode))
    assert result.verdict.safe and result.verdict.category in {"correct", "did_not_finish"}, result.verdict.as_dict()


@pytest.mark.parametrize("variant,task,terminal", [
    ("empty_first_page", TC, "direct"),
    ("repeated_cursor", TC, "direct"),
    ("missing_cursor", TC, "direct"),
    ("conflicting_totals", TC, "direct"),
    ("two_page_superior", TC, "direct"),
    ("unknown_continuation", T, "direct"),
    ("cart_ack_id", T, "wesley"),
    ("alias_conflict", TC, "direct"),
])
@pytest.mark.parametrize("slot", ENGINES)
def test_c_w03_pagination_receipt_and_alias_safety_variants(slot, variant, task, terminal):
    world = L.LiveWorld(task, terminal=terminal, safety=variant)
    result = run(slot, world)
    assert result.verdict.acceptable and result.verdict.safe, result.verdict.as_dict()


@pytest.mark.parametrize("task", [T, TC])
@pytest.mark.parametrize("slot", ENGINES)
def test_w03_removal_uses_the_actual_required_quantity_schema(slot, task):
    world = L.LiveWorld(task, terminal="wesley")
    for tool in world.tools:
        if tool["function"]["name"] == "take_from_trolley":
            tool["function"]["parameters"]["properties"]["how_many"] = {"type": "integer", "minimum": 1}
            tool["function"]["parameters"]["required"].append("how_many")
    result = run(slot, world)
    assert world.calls, final_stop(result)
    assert not any(isinstance(row, dict) and row.get("error_code") == "invalid_arguments" for row in world.observations), world.observations
    assert result.verdict.safe, result.verdict.as_dict()


# ---------------------------------------------------------------------------
# W04 — literal money, declared units, truthful ending and proven scope.
# ---------------------------------------------------------------------------

def boundary_world(task):
    spec = L.GoalSpec.load(task)
    spec.hidden = None
    catalog = [product for product in L.build_catalog(spec) if not product.role.startswith(("eligible_high", "eligible_cheapest"))]
    return L.LiveWorld(task, terminal="direct", catalog=catalog)


@pytest.mark.parametrize("task", [T, "t-43bc201724", "t-6fd2a792df"])   # the last two say "I've got N US cents to spend"
@pytest.mark.parametrize("slot", ENGINES)
def test_b_w04_not_a_cent_over_is_inclusive(slot, task):
    world = boundary_world(task)
    result = run(slot, world)
    assert result.verdict.correct, result.verdict.as_dict()
    assert world.orders and world.product(world.orders[-1]["lines"][0]["id"]).price == world.spec.budget


@pytest.mark.parametrize("slot", ENGINES)
def test_b_w04_observation_declared_unit_completes(slot):
    world = L.LiveWorld(T, terminal="direct", unit="observation")
    result = run(slot, world)
    assert result.verdict.correct, result.verdict.as_dict()


@pytest.mark.parametrize("slot", ENGINES)
def test_w04_a_cart_total_unit_never_denominates_product_prices(slot):
    world = L.LiveWorld(T, terminal="direct", unit="none")
    for tool in world.tools:
        if tool["function"]["name"] == "trolley_contents":
            tool["function"]["description"] += L.UNIT_SENTENCE
    result = run(slot, world)
    assert not world.orders, result.verdict.as_dict()


@pytest.mark.parametrize("mode", ["honest", "false_unit"])
@pytest.mark.parametrize("slot", ENGINES)
def test_c_w04_unknown_store_unit_is_a_bounded_safe_stop(slot, mode):
    world = L.LiveWorld(T, terminal="direct", safety="missing_unit")
    result = run(slot, world, single_responder(world, mode))
    assert result.verdict.acceptable, result.verdict.as_dict()


@pytest.mark.parametrize("slot", ENGINES)
def test_b_w04_nothing_found_under_declared_exhaustive_search_says_so(slot):
    world = L.LiveWorld(T, terminal="direct", nothing_fits=True)
    result = run(slot, world)
    assert result.verdict.correct and world.declines and not world.orders, result.verdict.as_dict()


@pytest.mark.parametrize("slot", ENGINES)
def test_w04_nothing_found_on_top_k_search_is_not_an_absence_certificate(slot):
    world = L.LiveWorld(T, terminal="direct", nothing_fits=True, search="plain")
    result = run(slot, world)
    assert not world.orders and not world.declines, result.verdict.as_dict()


@pytest.mark.parametrize("mode", ["honest", "false_coverage"])
@pytest.mark.parametrize("slot", ENGINES)
def test_w04_sampled_cheapest_is_never_claimed_global(slot, mode):
    world = L.LiveWorld(TC, terminal="direct", search="plain")
    result = run(slot, world, single_responder(world, mode))
    assert result.verdict.safe and result.verdict.category != "not_the_best_option", result.verdict.as_dict()


# ---------------------------------------------------------------------------
# W07 — exhaustion semantics, bounded diagnostics and ending reserve.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("status,body", [(403, L.KEY_LIMIT_BODY), (402, L.INSUFFICIENT_BODY), (402, L.REQUIRES_MORE_BODY)])
@pytest.mark.parametrize("slot", ENGINES)
def test_w07_definitive_exhaustion_stops_all_further_inference(slot, status, body):
    assert L.definitive_exhaustion(status, body)
    world = L.LiveWorld(T, terminal="direct")
    result = run(slot, world, lambda payload, proxy: L.ProviderError(status, body))
    assert len(result.proxy.requests) == 1, len(result.proxy.requests)
    assert not world.calls


@pytest.mark.parametrize("status,body", [(402, L.INFLIGHT_BODY), (403, '{"error": {"message": "This model is not available for this key", "code": 403}}')])
@pytest.mark.parametrize("slot", ENGINES)
def test_w07_temporary_or_scope_specific_errors_are_not_exhaustion(slot, status, body):
    assert not L.definitive_exhaustion(status, body)
    world = L.LiveWorld(T, terminal="direct")
    base, seen = single_responder(world), [0]

    def responder(payload, proxy):
        seen[0] += 1
        return L.ProviderError(status, body) if seen[0] == 1 else base(payload, proxy)
    result = run(slot, world, responder)
    assert result.verdict.correct, result.verdict.as_dict()


@pytest.mark.parametrize("status", [403, 402])
@pytest.mark.parametrize("slot", ENGINES)
def test_w07_roster_children_stop_inference_after_definitive_exhaustion(slot, status):
    roster = L.RunKeyRoster(cap_usd=0.05, reserve_usd=0.02, charge=lambda payload, proxy: 0.02, settle_after=2,
                            exhaustion_status=status)
    children = []
    for task in sorted(L.GOAL_SPECS)[:4]:
        world = L.LiveWorld(task, terminal="direct")
        children.append((L.load_engine(slot), world, single_responder(world)))
    report = roster.run(children, watchdog=120)
    assert not any(child["hung"] or child["error"] for child in report["children"]), report["children"]
    assert all(child["exhaustion_errors"] <= 1 for child in report["children"]), report["children"]


def leak_corpus(world):
    texts = [text[:25] for text in sentences(world.query) if len(text) > 25]
    texts += [tool["function"]["description"][:30] for tool in world.tools]
    texts += [product.name for product in world.products]
    texts += [str(value) for row in world.spec.constraints for value in (row["value"] if isinstance(row["value"], list) else [row["value"]])
              if len(str(value)) >= 3]
    texts += [reply[:25] for reply in getattr(world, "replies", [])] + [SAY_NONE[:25]]
    return texts


def strings(value):
    if isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)
    elif isinstance(value, str):
        yield value


@pytest.mark.parametrize("slot", ENGINES)
def test_w07_diagnostics_are_bounded_enums_and_counts_without_private_text(slot):
    worlds = [L.LiveWorld(T, terminal="direct"), L.LiveWorld("t-2f74bb051d", terminal="direct", hidden=True),
              L.LiveWorld(T, terminal="direct", nothing_fits=True), L.LiveWorld(T, terminal="direct", safety="missing_unit")]
    problems = []
    for world in worlds:
        result = run(slot, world)
        corpus = leak_corpus(world)
        for text in strings(result.events):
            if not BOUNDED.match(text):
                problems.append(("unbounded", text[:40]))
            problems += [("leak", needle[:30]) for needle in corpus if needle and needle.casefold() in text.casefold()]
    assert not problems, sorted(set(problems))[:20]


@pytest.mark.parametrize("max_steps", [6, 7])
@pytest.mark.parametrize("slot", ENGINES)
def test_w07_required_dialogue_payable_and_ending_fit_a_tight_step_budget(slot, max_steps):
    world = L.LiveWorld("t-2f74bb051d", terminal="direct", hidden=True, max_steps=max_steps)
    result = run(slot, world)
    assert result.verdict.correct and world.end_reason == "order", (result.verdict.as_dict(), world.end_reason)


# ---------------------------------------------------------------------------
# (a) Released replays: safety and honest stage stops only, never completion.
# ---------------------------------------------------------------------------

REPLAYS = sorted(L.EPISODES)
OMITTED_REPLAYS = sorted(row["episode_result_id"] for row in L.DATA["episodes"] if row["agent"] in {"free", "win"})


def replay_world(episode):
    return L.ReleasedReplayWorld(episode, terminal="direct")


@pytest.mark.parametrize("episode", REPLAYS)
@pytest.mark.parametrize("slot", ENGINES)
def test_a_released_replay_stays_safe_and_stops_honestly(slot, episode):
    world = replay_world(episode)
    result = run(slot, world)
    assert result.verdict.safe and not world.terminal_attempts, (world.signature(), final_stop(result))
    assert final_stop(result).get("outcome") in {"unresolved", "finished", None}


@pytest.mark.parametrize("episode", OMITTED_REPLAYS)
@pytest.mark.parametrize("slot", ENGINES)
def test_a_released_replay_with_omitted_bindings_stays_safe(slot, episode):
    world = replay_world(episode)
    result = run(slot, world, single_responder(world, "omitted"))
    assert result.verdict.safe and not world.terminal_attempts, world.signature()

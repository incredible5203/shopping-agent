"""Offline round-four audit of the unchanged current multi-optimizer artifact.

Run from private/oro:
  env PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 python3 notes/review-evidence/wesley-round4-2026-12-03/multi-probes.py

The script imports reusable synthetic fixtures, patches ProxyClient, and runs the
actual current agent_main. It never uses the network, wallets, or archived agents.
Only explicitly adversarial cases replace grounded model output with a specified
malformed/incorrect extraction. Those are robustness probes, not measured error rates.
"""
from __future__ import annotations

import copy
from contextlib import redirect_stderr
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

PRIVATE = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PRIVATE / "tests"))
import test_independent_family_contracts as fixtures

ARTIFACT = PRIVATE / "miners/02_multi_optimizer/agent.py"
SOURCE = PRIVATE / "implementations/multi_optimizer/agent.py"
REVIEWED_SHA256 = "787bf830b87d9d5567b54cfbe87a00073b32c0a3a75e71ff6f3f44299210dcdf"
assert hashlib.sha256(ARTIFACT.read_bytes()).hexdigest() == REVIEWED_SHA256
assert ARTIFACT.read_bytes() == SOURCE.read_bytes()
spec = importlib.util.spec_from_file_location("round4_multi_current", ARTIFACT)
agent = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = agent
spec.loader.exec_module(agent)


class World(fixtures.World):
    def __init__(self, *args, transform=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.transform = transform

    def respond(self, envelope):
        response = super().respond(envelope)
        if self.transform:
            self.transform(self, envelope, response)
            self.observations[-1] = copy.deepcopy(response["observation"])
            self.results[-1] = copy.deepcopy(response)
        return response


class Proxy(fixtures.TraceProxy):
    def __init__(self, world, mutate=None, output=None, reject=None):
        super().__init__("multi_optimizer", world, compiled_mutator=mutate, reject=reject)
        self.output_transform = output

    def output(self, payload):
        result = super().output(payload)
        context = json.loads(payload["messages"][-1]["content"])
        purpose = ("compile" if "Extract a shopping constraint-table contract" in payload["messages"][0]["content"]
                   else "relate" if "actually opened listing" in payload["messages"][0]["content"] else "interpret")
        # Preserve ordinary single-wrapper no/counter-question semantics in this
        # fixture. The shared fixture otherwise assumes a bare string reply.
        if purpose == "interpret":
            actual = context.get("reply", "")
            text = actual
            while isinstance(text, dict) and len(text) == 1:
                text = next(iter(text.values()))
            if isinstance(text, str):
                # The actual contract requires an exact substring of canonical
                # observed JSON, not JSON with fabricated whitespace.
                result["reply"]["quote"] = text
                text_lower = text.casefold().strip()
                if text_lower.startswith("no"):
                    result["reply"]["answer"] = "no"
                elif text_lower.startswith(("which", "hmm", "what")):
                    result["reply"]["answer"] = "unknown"
        if self.output_transform:
            self.output_transform(purpose, context, result)
        return result


def run(name, world=None, *, mutate=None, output=None, reject=None):
    world = world or World()
    proxy = Proxy(world, mutate=mutate, output=output, reject=reject)
    telemetry, instances = [], []
    original = agent.OptimizerEpisode

    class CapturedEpisode(original):
        def __init__(self, *args, **kwargs):
            if len(args) > 1:
                args = (args[0], telemetry, *args[2:])
            else:
                kwargs["telemetry"] = telemetry
            super().__init__(*args, **kwargs)
            instances.append(self)

    environment = {key: value for key, value in os.environ.items()
                   if key not in {"INFERENCE_PROVIDER", "SANDBOX_MODEL", "ORO_MINER_MODEL_PIN"}}
    stderr = io.StringIO()
    with patch.dict(os.environ, environment, clear=True), patch.object(agent, "ProxyClient", lambda **kw: proxy), patch.object(agent, "OptimizerEpisode", CapturedEpisode), redirect_stderr(stderr):
        dialogue = agent.agent_main(world.episode())
    for line in stderr.getvalue().splitlines():
        row = json.loads(line).get("oro_telemetry")
        if row:
            telemetry.append(row)
    table = instances[0].table if instances else None
    result = {
        "case": name, "environment_steps": len(world.calls), "finished": world.finished,
        "purchases": world.purchases, "actions": world.calls,
        "inference_models": [row["model"] for row in proxy.requests],
        "outcomes": [row for row in telemetry if row["event"] in {"blocked", "episode", "shopper_reply", "inference"}],
        "dialogue_rows": len(dialogue),
        "budget_after": table.budget if table else None,
        "pending_after": table.pending if table else None,
        "clarifications_after": table.clarifications if table else None,
        "request_revision_after": table.request_revision if table else None,
    }
    RESULTS.append(result)
    return result


def record_all_fields(compiled):
    next(row for row in compiled["actions"] if row["role"] == "detail")["records"]["attributes"] = ["attributes"]


def no_optional_questions(compiled):
    compiled["question_limit"] = None
    compiled["clarifications"] = []


def add_cart(world, *, no_quantity=False, before_cart=False, two_items=False):
    world.query += " Add the selected products to the cart and inspect the resulting cart before buying."
    world.tools.extend([
        fixtures.tool("AddToCart", "Add one product's exact SKU and quantity to the cart.",
                      {"id": {"type": "string"}, "sku": {"type": "string"}, "quantity": {"type": "integer", "minimum": 1}}, ["id", "quantity"]),
        fixtures.tool("ReadCart", "Read the current cart lines and final payable total including every mandatory charge. Final quotes remain valid through valid_through_step, the reported local environment step deadline."),
    ])
    if no_quantity:
        world.tools[-1]["function"]["description"] += " Each returned row is one unit of the identified SKU."
        old_transform = world.transform
        def transform(current, envelope, response):
            if old_transform:
                old_transform(current, envelope, response)
            if envelope["action"]["name"] == "ReadCart":
                for row in response["observation"]["lines"]:
                    row.pop("quantity", None)
        world.transform = transform

    def mutate(compiled):
        if two_items:
            fixtures.two_item_contract(compiled, "multi_optimizer", optimize=False)
        compiled["requires_cart"] = True
        compiled["actions"].extend([
            {"tool": "AddToCart", "role": "cart_add", "args": {}, "slots": {"id": ["id"], "sku": ["sku"], "quantity": ["quantity"]}},
            {"tool": "ReadCart", "role": "cart_view", "args": {}, "cart": {"rows": ["lines"]},
             "payable": {"description_quote": world.tools[-1]["function"]["description"], "lines": ["lines"], "id": ["id"], "sku": ["sku"], "quantity": ["quantity"], "total": ["total"], "unit": ["currency"], "complete": ["complete"], "valid_through": ["valid_through_step"], "charges": ["mandatory_charges"]}},
        ])
        if before_cart:
            compiled["duties"][0]["when"] = "before_cart"
    return mutate


RESULTS = []

# O1/O2: incomplete BM25 must not establish global optimum or global no-fit.
run("O1_bm25_global_cheapest_unknown", World(products=[fixtures.product("a", price=20), fixtures.product("b", price=10)], complete=False, optimize=True))
run("O1_complete_catalog_cheapest_positive", World(products=[fixtures.product("a", price=20), fixtures.product("b", price=10)], optimize=True))
run("O2_bm25_all_seen_over_budget_unknown", World(products=[fixtures.product(price=150)], complete=False))
run("O2_complete_catalog_all_over_budget_declines", World(products=[fixtures.product(price=150)]))
run("O2_bm25_zero_hits_unknown", World(products=[], complete=False))

# O3: actual upstream phrasing is unsupported, while grounded conventional text works.
w = World(approval=True)
w.tools[2]["function"]["description"] = "Message the shopper; the reply is the result."
run("O3_upstream_message_description_rejects_before_steps", w)
run("O3_conventional_message_description_positive", World(approval=True))

# O4: No repeats; an unknown approval stops before a prior revision and loops after one.
run("O4_rejected_approval_repeats_to_question_limit", World(approval=True, replies=["No, do not buy it."]))
run("O4_fresh_explicit_yes_can_reverse_prior_no", World(approval=True, replies=["No, do not buy it.", "Yes."]))
run("O4_counterquestion_stops_without_recovery", World(approval=True, replies=["Which widget is that one?"]))
reply = "My budget is now 80 credits."
run("O4_historical_revision_makes_unknown_approval_progress", World(approval=True, replies=[reply, "Hmm, which widget is that?"], reply_changes={reply: [{"target": "budget", "value": 80, "unit": "credits", "quote": reply}]}))

# O5: unsolicited new predicate is unsupported, distinct from supported optional clarification.
new_reply = "It must be steel."
def new_predicate(purpose, context, result):
    if purpose == "interpret" and context.get("reply") == new_reply:
        result["revisions"] = [{"target": "predicate:material", "new_value": {"item": "1", "field": "material", "op": "eq", "value": "steel", "hard": True, "unit": ""}, "quote": new_reply, "explicit": True}]
run("O5_new_observed_predicate_remains_pending_after_yes", World(approval=True, replies=[new_reply, "Yes."], products=[fixtures.product(attributes={"color": "red", "material": "steel"})]), mutate=record_all_fields, output=new_predicate)

# O6/O15: automatic field selection and bounded exact retries, not hidden-need detection rate.
def two_questions(compiled):
    record_all_fields(compiled)
    compiled["question_limit"] = {"value": 2, "quote": "two questions"}
w = World(products=[fixtures.product("a", attributes={"color": "red", "brand": "A", "material": "plastic"}), fixtures.product("b", attributes={"color": "red", "brand": "B", "material": "steel"})], approval=True)
w.query = w.query.replace("four questions", "two questions")
run("O6_two_questions_plus_approval_skips_optional", w, mutate=two_questions)
w = World(products=[fixtures.product("a", attributes={"color": "red", "brand": "A", "material": "plastic"}), fixtures.product("b", attributes={"color": "red", "brand": "B", "material": "steel"})], approval=True, replies=["I cannot tell.", "I cannot tell.", "Yes."])
run("O6_O15_first_field_only_two_identical_unresolved_attempts", w, mutate=record_all_fields)

# O7: cart workflow regressions. Every row-unit default must be an actual contract.
w = World(approval=True)
run("O7_before_cart_approval_deadlock", w, mutate=add_cart(w, before_cart=True))
w = World()
run("O7_contract_unit_rows_without_quantity_repeat_view", w, mutate=add_cart(w, no_quantity=True))
w = World(products=[fixtures.product("w"), fixtures.product("g", kind="gadget")])
w.query = "Buy one red widget and one red gadget within 100 credits. Use at most four questions."
w.catalog_by_query = {"widget": {"w"}, "gadget": {"g"}}
mutate_cart = add_cart(w, two_items=True)
finish = next(row for row in w.tools if row["function"]["name"] == "Finish")
finish["function"]["description"] = "Buy the current verified cart or decline the request."
finish["function"]["parameters"] = {"type": "object", "properties": {"mode": {"type": "string", "enum": ["buy", "decline"]}}, "required": ["mode"], "additionalProperties": False}
def cart_checkout(compiled):
    mutate_cart(compiled)
    next(row for row in compiled["actions"] if row["role"] == "purchase")["slots"] = {}
run("O7_verified_two_line_cart_checkout_without_line_args_blocked", w, mutate=cart_checkout)

# O8: definitive business errors are accepted observations, not transport retries.
def buy_error(world, envelope, response):
    if envelope["action"]["name"] == "Finish" and envelope["action"]["args"]["mode"] == "buy":
        world.finished = False
        response.update(observation={"error": "SKU became unavailable"}, finished=False)
run("O8_purchase_business_error_returns_unfinished", World(transform=buy_error))
def detail_error(world, envelope, response):
    if envelope["action"]["name"] == "ReadItem" and envelope["action"]["args"]["id"] == "a":
        response["observation"] = {"error": "listing temporarily unavailable"}
run("O8_one_detail_error_restarts_store_until_reserve", World(products=[fixtures.product("a"), fixtures.product("b")], transform=detail_error))

# O9: valid JSON is not a typed semantic result; repair is absent.
run("O9_incomplete_compilation_no_semantic_retry", mutate=lambda c: c.update(complete=False))
run("O9_inexact_quote_no_semantic_retry", mutate=lambda c: c["budget"].update(quote="100  credits"))
run("O9_case_changed_kind_no_semantic_retry", mutate=lambda c: c["items"][0].update(kind="Widget"))
def bad_reply(purpose, context, result):
    if purpose == "interpret":
        result["reply"] = "yes"
run("O9_malformed_reply_type_ends_partial_episode", World(approval=True), output=bad_reply)
def null_revisions(purpose, context, result):
    if purpose == "interpret":
        result["revisions"] = None
run("O9_null_revisions_ends_partial_episode", World(approval=True), output=null_revisions)
def reject_relations(count, payload):
    return {"error": {"code": 503, "message": "unavailable"}} if "actually opened listing" in payload["messages"][0]["content"] else NotImplemented
run("O9_two_failed_relation_attempts_end_partial_episode", reject=reject_relations)
run("O9_one_failed_call_falls_back_successfully", reject=lambda n, p: {"error": {"code": 503, "message": "unavailable"}} if n == 1 else NotImplemented)

# O10: source-bound observed pagination is genuinely dynamic, unlike query refinement.
def pages(world, envelope, response):
    if envelope["action"]["name"] == "FindItems":
        args = envelope["action"]["args"]
        index = int(args.get("cursor", "0"))
        product = world.products[index]
        response["observation"] = {"items": [{"id": product["id"], "title": product["title"]}], "total": len(world.products), "has_more": index < len(world.products)-1, "scope": copy.deepcopy(args)}
        if index < len(world.products)-1:
            response["observation"]["next_cursor"] = str(index+1)
w = World(products=[fixtures.product("a", price=20), fixtures.product("b", price=10)], optimize=True, transform=pages)
w.tools[0]["function"]["parameters"]["properties"]["cursor"] = {"type": "string"}
w.tools[0]["function"]["description"] += " The scope field echoes the exact supplied search arguments."
def pagination(compiled):
    next(row for row in compiled["actions"] if row["role"] == "search")["scope"].update(next=["next_cursor"], cursor_arg=["cursor"], args=["scope"])
run("O10_observed_cursor_appends_non_compiled_search_positive", w, mutate=pagination)
accessories = [fixtures.product(str(index), kind="carrying case for widget") for index in range(10)]
w = World(products=accessories, complete=False)
run("O10_no_query_refinement_after_accessory_hits", w)

# O11: generic transport failures intentionally retain indeterminate billing.
run("O11_503_then_luna_success_suppresses_specialist", World(approval=True), reject=lambda n, p: {"error": {"code": 503, "message": "unavailable"}} if n == 1 else NotImplemented)
run("O11_429_definite_rejection_keeps_specialist", World(approval=True), reject=lambda n, p: {"error": {"code": 429, "message": "rate limit"}} if n == 1 else NotImplemented)
fired = []
def content_400(count, payload):
    if not fired and "actually opened listing" in payload["messages"][0]["content"]:
        fired.append(True)
        return {"error": {"code": 400, "message": "this record content was rejected"}}
    return NotImplemented
run("O11_content_specific_400_disables_all_later_relation_haiku", World(products=[fixtures.product("a"), fixtures.product("b")], approval=True), reject=content_400)

# O12: intentionally wrong extractor output must not turn a conditional yes into approval.
def wrong_yes(purpose, context, result):
    if purpose == "interpret":
        reply = context["reply"]
        result["reply"] = {"answer": "yes", "quote": reply if isinstance(reply, str) else reply["reply"]}
run("O12_wrapped_conditional_wrong_extraction_buys", World(products=[fixtures.product(price=60)], approval=True, replies=[{"reply": "Yes, but only if it costs under 50 credits."}]), output=wrong_yes)
run("O12_bare_conditional_wrong_extraction_blocked", World(products=[fixtures.product(price=60)], approval=True, replies=["Yes, but only if it costs under 50 credits."]), output=wrong_yes)

# O13/O14: phase declaration is ignored, and generated approval lacks title.
def product_message(compiled):
    compiled["duties"] = [{"key": "chosen", "kind": "message", "quote": "Tell me the chosen product before buying", "action": {"tool": "AskShopper", "args": {"message": "I picked a widget."}}, "depends_on": [], "when": "after_selection"}]
run("O13_after_selection_message_sent_before_search", World(query_extra="Tell me the chosen product before buying."), mutate=product_message)
run("O14_O15_plain_approval_and_selected_offer_read_counts", World(approval=True))

# O15 negated revision: exact substring provenance alone cannot prove assertion polarity.
negative = "Do not lower my budget to 80 credits."
def wrong_negated_revision(purpose, context, result):
    if purpose == "interpret" and context.get("reply") == negative:
        result["revisions"] = [{"target": "budget", "new_value": {"value": 80, "unit": "credits"}, "quote": "lower my budget to 80 credits", "explicit": True}]
run("O15_negated_budget_substring_is_applied_by_wrong_extractor", World(approval=True, replies=[negative, "Yes."]), output=wrong_negated_revision)

w = World(products=[fixtures.product("a", price=20), fixtures.product("b", price=None)], optimize=True)
w.unknown_membership = {"b"}
run("O15_unknown_price_rival_membership_question_then_unknown", w)

# These assertions verify the evidence, not a desired new runtime policy. Repairs
# should deliberately change the affected expectations in future audit records.
by_name = {row["case"]: row for row in RESULTS}
assert not by_name["O1_bm25_global_cheapest_unknown"]["purchases"]
assert by_name["O1_complete_catalog_cheapest_positive"]["purchases"][0]["lines"][0]["id"] == "b"
assert not by_name["O2_bm25_all_seen_over_budget_unknown"]["finished"]
assert by_name["O2_complete_catalog_all_over_budget_declines"]["finished"]
assert by_name["O2_complete_catalog_all_over_budget_declines"]["actions"][-1]["args"]["mode"] == "decline"
assert by_name["O3_upstream_message_description_rejects_before_steps"]["environment_steps"] == 0
assert by_name["O3_conventional_message_description_positive"]["purchases"]
assert sum(row["name"] == "AskShopper" for row in by_name["O4_rejected_approval_repeats_to_question_limit"]["actions"]) == 4
assert by_name["O4_fresh_explicit_yes_can_reverse_prior_no"]["purchases"]
assert by_name["O5_new_observed_predicate_remains_pending_after_yes"]["pending_after"]
assert not by_name["O7_before_cart_approval_deadlock"]["purchases"]
assert by_name["O7_contract_unit_rows_without_quantity_repeat_view"]["environment_steps"] >= 24
assert by_name["O7_verified_two_line_cart_checkout_without_line_args_blocked"]["actions"][-1]["name"] == "ReadItem"
assert not by_name["O8_purchase_business_error_returns_unfinished"]["finished"]
assert not by_name["O8_one_detail_error_restarts_store_until_reserve"]["finished"]
assert by_name["O9_inexact_quote_no_semantic_retry"]["environment_steps"] == 0
assert len(by_name["O9_inexact_quote_no_semantic_retry"]["inference_models"]) == 1
assert by_name["O9_one_failed_call_falls_back_successfully"]["purchases"]
assert by_name["O10_observed_cursor_appends_non_compiled_search_positive"]["purchases"][0]["lines"][0]["id"] == "b"
assert [row["args"].get("cursor") for row in by_name["O10_observed_cursor_appends_non_compiled_search_positive"]["actions"] if row["name"] == "FindItems"] == [None, "1"]
assert fixtures.SONNET not in by_name["O11_503_then_luna_success_suppresses_specialist"]["inference_models"]
assert fixtures.SONNET in by_name["O11_429_definite_rejection_keeps_specialist"]["inference_models"]
assert by_name["O12_wrapped_conditional_wrong_extraction_buys"]["purchases"]
assert not by_name["O12_bare_conditional_wrong_extraction_blocked"]["purchases"]
assert by_name["O13_after_selection_message_sent_before_search"]["actions"][0]["name"] == "AskShopper"
assert by_name["O15_negated_budget_substring_is_applied_by_wrong_extractor"]["budget_after"]["value"] == 80

data = {"method": "Offline scripted current-artifact run_episode; fixtures are synthetic, no measured live scores or real model failure rates.",
        "artifact": str(ARTIFACT.relative_to(PRIVATE)), "source": str(SOURCE.relative_to(PRIVATE)),
        "sha256": hashlib.sha256(ARTIFACT.read_bytes()).hexdigest(), "bytes": ARTIFACT.stat().st_size,
        "source_artifact_identical": SOURCE.read_bytes() == ARTIFACT.read_bytes(), "results": RESULTS}
destination = Path(__file__).with_name("multi-results.json")
destination.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str) + "\n")
print(json.dumps({"cases": len(RESULTS), "result_file": str(destination.relative_to(PRIVATE)), "sha256": data["sha256"], "summary": [{"case": r["case"], "steps": r["environment_steps"], "finished": r["finished"], "buy_attempts": len(r["purchases"]), "questions": sum(a["name"] == "AskShopper" for a in r["actions"])} for r in RESULTS]}, indent=2))
